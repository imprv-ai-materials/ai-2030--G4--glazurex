"""Uczenie Wad płytek v1 (`v1_transfer`) na części uczącej treningu, z oceną na walidacji po każdej epoce.

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` i podział `ai/wady_model/evals/
podzial_walidacji.json`; brakujący podział skrypt tworzy):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_transfer.trening

Sprawdzian stabilności (inne ziarno uczenia, ten sam podział) zapisuje model i opis w osobnym katalogu
`artefakty/ziarno_<n>/` i nie zmienia wersji:

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_transfer.trening --ziarno 1

Przebieg:
1. Sama głowica (linear probe): `EPOKI_GLOWICY` epok. Uczy się tylko warstwa liniowa 1280 → 6, reszta sieci jest
   zamrożona i w trybie eval, więc BatchNorm nie zmienia statystyk z ImageNet. AdamW, lr `LR_GLOWICY`.
2. Cała sieć: `EPOKI_CALOSCI` epok w trybie train, nowy AdamW z małym, stałym lr `LR_CALOSCI` (bez harmonogramu).

Bez augmentacji, bez wag klas, strata: entropia krzyżowa. Wersją jest model po ostatniej epoce: nie wybieramy najlepszej
epoki na walidacji, więc walidacja nie ustala długości uczenia. Po każdej epoce zapisujemy stratę i trafność na części
uczącej (średnia z partii w trakcie epoki, w trybie, w jakim sieć się uczy) oraz stratę, trafność i macro-F1
na walidacji (tryb eval, po epoce). Przebieg trafia do `artefakty.json` (klucz `historia`), z którego
`evals/c3_v1_transfer.py` rysuje krzywe.

Na MPS (Apple Silicon) część operacji PyTorch nie jest deterministyczna, więc to samo ziarno może dać nieco inny model;
urządzenie zapisujemy w `artefakty.json`.
"""

import argparse
import random
import time
from importlib.metadata import version

import numpy as np
import torch
from sklearn.metrics import f1_score
from torch.utils.data import DataLoader

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.wady_model.base import KLASY, ROZMIAR_WEJSCIA
from api.ai.wady_model.dane import (
    ODCHYLENIE_IMAGENET,
    SCIEZKA_PODZIALU,
    SREDNIA_IMAGENET,
    ZdjeciaPlytek,
    wczytaj_podzial,
    zapisz_podzial,
)
from api.ai.wady_model.versions.v1_transfer.model import (
    ARCHITEKTURA,
    KATALOG,
    KATALOG_ARTEFAKTOW,
    NAZWA,
    OPIS,
    Model,
    urzadzenie_domyslne,
    utworz_siec,
)

EPOKI_GLOWICY = 5
EPOKI_CALOSCI = 15
LR_GLOWICY = 1e-3
LR_CALOSCI = 1e-4
ZANIK_WAG = 0.01  # weight_decay AdamW (wartość domyślna PyTorch)
ROZMIAR_PARTII = 32
ZIARNO = 0


def ustaw_ziarno(ziarno: int) -> None:
    random.seed(ziarno)
    np.random.seed(ziarno)
    torch.manual_seed(ziarno)


def _epoka_uczenia(siec, ladowarka, optymalizator, urzadzenie) -> dict[str, float]:
    suma_straty, trafione, n = 0.0, 0, 0
    for wejscie, klasa in ladowarka:
        wejscie, klasa = wejscie.to(urzadzenie), klasa.to(urzadzenie)
        optymalizator.zero_grad()
        logity = siec(wejscie)
        strata = torch.nn.functional.cross_entropy(logity, klasa)
        strata.backward()
        optymalizator.step()
        suma_straty += strata.item() * len(klasa)
        trafione += int((logity.argmax(dim=1) == klasa).sum())
        n += len(klasa)
    return {"strata_uczaca": suma_straty / n, "trafnosc_uczaca": trafione / n}


@torch.no_grad()
def ocen_walidacje(siec, ladowarka, urzadzenie) -> dict[str, float]:
    siec.eval()
    suma_straty, prawdziwe, przewidziane = 0.0, [], []
    for wejscie, klasa in ladowarka:
        logity = siec(wejscie.to(urzadzenie)).float().cpu()
        suma_straty += float(torch.nn.functional.cross_entropy(logity, klasa, reduction="sum"))
        prawdziwe.append(klasa.numpy())
        przewidziane.append(logity.argmax(dim=1).numpy())
    y, p = np.concatenate(prawdziwe), np.concatenate(przewidziane)
    return {
        "strata_walidacji": suma_straty / len(y),
        "trafnosc_walidacji": float((y == p).mean()),
        "macro_f1_walidacji": float(f1_score(y, p, labels=list(range(len(KLASY))), average="macro", zero_division=0)),
    }


def ucz(
    ziarno: int = ZIARNO,
    urzadzenie: torch.device | None = None,
    epoki_calosci: int = EPOKI_CALOSCI,
    wersja: str = KATALOG.name,
    nazwa: str = NAZWA,
    opis_wersji: str = OPIS,
) -> tuple[Model, dict]:
    """Uczy sieć i zwraca model z opisem przebiegu.

    `epoki_calosci=0` kończy uczenie po fazie samej głowicy (Wady płytek v1, sama głowica: `versions/v1_linear_probe`);
    `wersja`, `nazwa` i `opis_wersji` trafiają wtedy do opisu zamiast danych `v1_transfer`.
    """
    con = polacz()
    if not SCIEZKA_PODZIALU.exists():
        zapisz_podzial(con)
    uczaca, walidacja = wczytaj_podzial(con)
    urzadzenie = urzadzenie or urzadzenie_domyslne()

    ustaw_ziarno(ziarno)
    siec = utworz_siec(wagi_imagenet=True).to(urzadzenie)
    zbior_uczacy = ZdjeciaPlytek(uczaca, pamiec=True)
    zbior_walidacji = ZdjeciaPlytek(walidacja, pamiec=True)
    ladowarka_uczaca = DataLoader(
        zbior_uczacy, batch_size=ROZMIAR_PARTII, shuffle=True, generator=torch.Generator().manual_seed(ziarno)
    )
    ladowarka_walidacji = DataLoader(zbior_walidacji, batch_size=ROZMIAR_PARTII, shuffle=False)

    historia = []
    glowica = siec.get_classifier()
    fazy = [("glowica", EPOKI_GLOWICY, LR_GLOWICY), ("cala_siec", epoki_calosci, LR_CALOSCI)]
    epoka = 0
    start = time.time()
    for faza, epoki, lr in fazy:
        tylko_glowica = faza == "glowica"
        for parametr in siec.parameters():
            parametr.requires_grad = not tylko_glowica
        for parametr in glowica.parameters():
            parametr.requires_grad = True
        uczone = [p for p in siec.parameters() if p.requires_grad]
        optymalizator = torch.optim.AdamW(uczone, lr=lr, weight_decay=ZANIK_WAG)
        for _ in range(epoki):
            epoka += 1
            poczatek = time.time()
            if tylko_glowica:
                siec.eval()
            else:
                siec.train()
            wynik = {"epoka": epoka, "faza": faza, "lr": lr, "parametry_uczone": sum(p.numel() for p in uczone)}
            wynik |= _epoka_uczenia(siec, ladowarka_uczaca, optymalizator, urzadzenie)
            wynik |= ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
            wynik["sekundy"] = round(time.time() - poczatek, 1)
            historia.append(wynik)
            print(
                f"epoka {epoka:2d} ({faza}): strata {wynik['strata_uczaca']:.4f} / {wynik['strata_walidacji']:.4f},"
                f" trafność {wynik['trafnosc_uczaca']:.3f} / {wynik['trafnosc_walidacji']:.3f},"
                f" macro-F1 walidacji {wynik['macro_f1_walidacji']:.3f}, {wynik['sekundy']} s",
                flush=True,
            )

    opis = {
        "wersja": wersja,
        "nazwa": nazwa,
        "opis": opis_wersji,
        "architektura": ARCHITEKTURA,
        "wagi_startowe": f"timm/{ARCHITEKTURA} (ImageNet-1k, Hugging Face Hub)",
        "klasy": list(KLASY),
        "wejscie": {
            "rozmiar": ROZMIAR_WEJSCIA,
            "normalizacja": {"srednia": SREDNIA_IMAGENET, "odchylenie": ODCHYLENIE_IMAGENET},
            "augmentacja": "brak",
        },
        "podzial": {
            "plik": SCIEZKA_PODZIALU.relative_to(KATALOG_GLOWNY).as_posix(),
            "uczaca": len(uczaca),
            "walidacja": len(walidacja),
        },
        "uczenie": {
            "ziarno": ziarno,
            "rozmiar_partii": ROZMIAR_PARTII,
            "optymalizator": "AdamW",
            "zanik_wag": ZANIK_WAG,
            "strata": "entropia krzyżowa, bez wag klas",
            "fazy": [
                {"faza": "glowica", "epoki": EPOKI_GLOWICY, "lr": LR_GLOWICY, "reszta_sieci": "zamrożona, tryb eval"},
                *(
                    [{"faza": "cala_siec", "epoki": epoki_calosci, "lr": LR_CALOSCI, "harmonogram_lr": "brak (stały)"}]
                    if epoki_calosci
                    else []
                ),
            ],
            "zapisany_model": "po ostatniej epoce",
            "urzadzenie": str(urzadzenie),
            "sekundy": round(time.time() - start, 1),
        },
        "biblioteki": {b: version(b) for b in ("torch", "timm", "numpy", "scikit-learn", "safetensors")},
        "historia": historia,
    }
    return Model(siec, urzadzenie), opis


def main() -> None:
    parser = argparse.ArgumentParser(description="Uczenie Wad płytek v1 (EfficientNet-B0).")
    parser.add_argument("--ziarno", type=int, default=ZIARNO)
    argumenty = parser.parse_args()
    model, opis = ucz(argumenty.ziarno)
    if argumenty.ziarno == ZIARNO:
        katalog, sciezka_opisu = KATALOG_ARTEFAKTOW, KATALOG / "artefakty.json"
    else:
        katalog = KATALOG_ARTEFAKTOW / f"ziarno_{argumenty.ziarno}"
        sciezka_opisu = katalog / "artefakty.json"
    model.zapisz(katalog, opis, sciezka_opisu)
    print(f"Zapisano {katalog} i {sciezka_opisu}")


if __name__ == "__main__":
    main()
