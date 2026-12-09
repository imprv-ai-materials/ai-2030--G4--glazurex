"""Uczenie Wad płytek v2 (`v2_augmentacja`) na części uczącej treningu, z oceną na walidacji po każdej epoce.

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` i podział `ai/wady_model/evals/
podzial_walidacji.json`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_augmentacja.trening
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_augmentacja.trening --ziarno 1   # stabilność

Schemat uczenia jak w v1 (`versions/v1_transfer/trening.py`, te same stałe i funkcje): 5 epok samej głowicy (reszta
sieci zamrożona, tryb eval, AdamW lr 0,001), potem 15 epok całej sieci (AdamW lr 0,0001, stały), partia 32, entropia
krzyżowa bez wag klas, ziarno 0, model po ostatniej epoce (walidacja nie wybiera epoki). Inaczej niż w v1:
- wejście po normalizacji kartą szarości z zapasem (`model.przygotuj`; ocena walidacji po każdej epoce też);
- augmentacja w części uczącej (`augmentacja.Augmentacja`), w głównym procesie, ziarno = ziarno uczenia;
- zamiast tasowania losowanie ze zwracaniem z wagami `augmentacja.wagi_probkowania` (linia 1 to średnio 50% każdej
  klasy), 1 870 zdjęć na epokę; zapisujemy, ile razy wylosowano zdjęcia każdej klasy z każdego światła.
Drugi przebieg z `--ziarno 1` (sprawdzian stabilności) zapisuje model w `artefakty/ziarno_1/` i nie zmienia wersji.

Warianty ablacji (`versions/v2_ablacja_*`, docs/c3_skrot.md) uczą się tą samą funkcją `ucz` z inną `Konfiguracja`:
wyłączona podmiana taśmy, barwa, balans linii (wtedy zwykłe tasowanie jak w v1) albo geometria (odbicie, perspektywa,
szum). Pełna v2 to `PELNA` (wszystko włączone) i uczy się tak samo jak przed dodaniem konfiguracji.
"""

import argparse
import time
from collections import Counter
from dataclasses import asdict, dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import kolor
from api.ai.wady_model.base import KLASY, ROZMIAR_WEJSCIA
from api.ai.wady_model.dane import ODCHYLENIE_IMAGENET, SCIEZKA_PODZIALU, SREDNIA_IMAGENET, numer_klasy, wczytaj_podzial
from api.ai.wady_model.maska import maska_plytki
from api.ai.wady_model.versions.v1_transfer import trening as v1
from api.ai.wady_model.versions.v1_transfer.model import ARCHITEKTURA, urzadzenie_domyslne, utworz_siec
from api.ai.wady_model.versions.v2_augmentacja import augmentacja as aug
from api.ai.wady_model.versions.v2_augmentacja.model import (
    KATALOG,
    NAZWA,
    OPIS,
    Model,
    do_rozmiaru,
    na_tensor_z_zapasem,
)


@dataclass(frozen=True)
class Konfiguracja:
    """Które elementy v2 są włączone (warianty ablacji wyłączają część z nich)."""

    tlo: bool = True  # podmiana taśmy wokół płytki
    barwa: bool = True  # temperatura barwowa i jasność (poza odchylka_odcienia)
    balans: bool = True  # próbkowanie z linią 1 w 50% każdej klasy; bez niego zwykłe tasowanie jak w v1
    geometria: bool = True  # odbicie lewo-prawo, perspektywa ±5°, szum

    @property
    def augmentuje(self) -> bool:
        return self.tlo or self.barwa or self.geometria


PELNA = Konfiguracja()


def _swiatlo(linia: int) -> str:
    return "zimne (linia 1)" if int(linia) == 1 else "ciepłe (linie 2, 3)"


class ZdjeciaV2(Dataset):
    """Zdjęcia po normalizacji kartą szarości z zapasem, trzymane w pamięci; z augmentacją albo bez.

    Maskę płytki (`maska_plytki`, potrzebna do podmiany taśmy) liczymy raz, na zdjęciu przed normalizacją.
    `licznik` zlicza wylosowane zdjęcia w parach (klasa, światło).
    """

    def __init__(
        self,
        wiersze: pd.DataFrame,
        ziarno: int,
        augmentuj: bool,
        konfiguracja: Konfiguracja = PELNA,
        licz: bool = False,
    ) -> None:
        self.etykiety = wiersze["etykieta"].tolist()
        self.swiatla = [_swiatlo(x) for x in wiersze["linia"]]
        self.klasy = [numer_klasy(e) for e in self.etykiety]
        augmentuj = augmentuj and konfiguracja.augmentuje
        self.obrazy, self.maski = [], []
        for sciezka in wiersze["sciezka"]:
            obraz = do_rozmiaru(zdjecia.wczytaj_rgb(sciezka))
            self.obrazy.append(kolor.normalizuj_z_zapasem(obraz))
            self.maski.append(maska_plytki(obraz)["maska"] if augmentuj and konfiguracja.tlo else None)
        self.augmentacja = (
            aug.Augmentacja(ziarno, konfiguracja.tlo, konfiguracja.barwa, konfiguracja.geometria) if augmentuj else None
        )
        self.licz = augmentuj or licz
        self.licznik: Counter = Counter()

    def __len__(self) -> int:
        return len(self.obrazy)

    def __getitem__(self, i: int) -> tuple[torch.Tensor, int]:
        obraz = self.obrazy[i]
        if self.augmentacja is not None:
            obraz = self.augmentacja(obraz, self.maski[i], self.etykiety[i])
        if self.licz:
            self.licznik[(self.etykiety[i], self.swiatla[i])] += 1
        return na_tensor_z_zapasem(obraz), self.klasy[i]


def ucz(
    ziarno: int = v1.ZIARNO,
    urzadzenie: torch.device | None = None,
    konfiguracja: Konfiguracja = PELNA,
    wersja: str = KATALOG.name,
    nazwa: str = NAZWA,
    opis_wersji: str = OPIS,
) -> tuple[Model, dict]:
    con = polacz()
    uczaca, walidacja = wczytaj_podzial(con)
    urzadzenie = urzadzenie or urzadzenie_domyslne()

    v1.ustaw_ziarno(ziarno)
    siec = utworz_siec(wagi_imagenet=True).to(urzadzenie)
    start = time.time()
    zbior_uczacy = ZdjeciaV2(uczaca, ziarno, augmentuj=True, konfiguracja=konfiguracja, licz=True)
    zbior_walidacji = ZdjeciaV2(walidacja, ziarno, augmentuj=False)
    print(f"Zdjęcia i maski w pamięci: {time.time() - start:.0f} s", flush=True)
    wagi = aug.wagi_probkowania(uczaca["etykieta"], uczaca["linia"])
    losowanie = WeightedRandomSampler(
        torch.as_tensor(np.array(wagi), dtype=torch.double),
        num_samples=len(uczaca),
        replacement=True,
        generator=torch.Generator().manual_seed(ziarno),
    )
    if konfiguracja.balans:
        ladowarka_uczaca = DataLoader(zbior_uczacy, batch_size=v1.ROZMIAR_PARTII, sampler=losowanie)
    else:  # zwykłe tasowanie jak w v1
        wagi = np.full(len(uczaca), 1.0 / len(uczaca))
        ladowarka_uczaca = DataLoader(
            zbior_uczacy,
            batch_size=v1.ROZMIAR_PARTII,
            shuffle=True,
            generator=torch.Generator().manual_seed(ziarno),
        )
    ladowarka_walidacji = DataLoader(zbior_walidacji, batch_size=v1.ROZMIAR_PARTII, shuffle=False)

    historia = []
    glowica = siec.get_classifier()
    fazy = [("glowica", v1.EPOKI_GLOWICY, v1.LR_GLOWICY), ("cala_siec", v1.EPOKI_CALOSCI, v1.LR_CALOSCI)]
    epoka = 0
    for faza, epoki, lr in fazy:
        tylko_glowica = faza == "glowica"
        for parametr in siec.parameters():
            parametr.requires_grad = not tylko_glowica
        for parametr in glowica.parameters():
            parametr.requires_grad = True
        uczone = [p for p in siec.parameters() if p.requires_grad]
        optymalizator = torch.optim.AdamW(uczone, lr=lr, weight_decay=v1.ZANIK_WAG)
        for _ in range(epoki):
            epoka += 1
            poczatek = time.time()
            if tylko_glowica:
                siec.eval()
            else:
                siec.train()
            wynik = {"epoka": epoka, "faza": faza, "lr": lr, "parametry_uczone": sum(p.numel() for p in uczone)}
            wynik |= v1._epoka_uczenia(siec, ladowarka_uczaca, optymalizator, urzadzenie)
            wynik |= v1.ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
            wynik["sekundy"] = round(time.time() - poczatek, 1)
            historia.append(wynik)
            print(
                f"epoka {epoka:2d} ({faza}): strata {wynik['strata_uczaca']:.4f} / {wynik['strata_walidacji']:.4f},"
                f" trafność {wynik['trafnosc_uczaca']:.3f} / {wynik['trafnosc_walidacji']:.3f},"
                f" macro-F1 walidacji {wynik['macro_f1_walidacji']:.3f}, {wynik['sekundy']} s",
                flush=True,
            )

    wylosowane = [{"klasa": k, "swiatlo": s, "losowania": int(n)} for (k, s), n in sorted(zbior_uczacy.licznik.items())]
    opis = {
        "wersja": wersja,
        "nazwa": nazwa,
        "opis": opis_wersji,
        "konfiguracja": asdict(konfiguracja),
        "architektura": ARCHITEKTURA,
        "wagi_startowe": f"timm/{ARCHITEKTURA} (ImageNet-1k, Hugging Face Hub)",
        "klasy": list(KLASY),
        "wejscie": {
            "rozmiar": ROZMIAR_WEJSCIA,
            "normalizacja_koloru": f"kolor.normalizuj_z_zapasem: karta szarości = {kolor.CEL_KARTY} / {kolor.ZAPAS},"
            f" wejście sieci × {kolor.ZAPAS} / 255 (skala karty 118, bez przycinania)",
            "normalizacja": {"srednia": SREDNIA_IMAGENET, "odchylenie": ODCHYLENIE_IMAGENET},
            "augmentacja": "podmiana taśmy (p 0,8, jasna/ciemna), PlanckianJitter CIE D 5000-9000 K (p 0,5) i jasność"
            " ×0,8-1,25 (p 0,5) poza odchylka_odcienia, odbicie lewo-prawo (p 0,5), perspektywa ±5° (p 0,5), szum"
            " Gaussa 0,004-0,016 (p 0,5); bez obrotów o 90°",
        },
        "augmentacja_parametry": {
            "p_tasmy": aug.P_TASMY,
            "poszerzenie_maski_px": aug.POSZERZENIE,
            "tasma_jasna": aug.TASMA_JASNA,
            "tasma_ciemna": aug.TASMA_CIEMNA,
            "odcien_tasmy": aug.ODCIEN_TASMY,
            "temperatura_K": aug.TEMPERATURA,
            "p_temperatury": aug.P_TEMPERATURY,
            "jasnosc_alfa_minus_1": aug.JASNOSC,
            "p_jasnosci": aug.P_JASNOSCI,
            "p_odbicia": aug.P_ODBICIA,
            "kat_perspektywy": aug.KAT_PERSPEKTYWY,
            "ogniskowa_px": aug.OGNISKOWA,
            "p_perspektywy": aug.P_PERSPEKTYWY,
            "szum": aug.SZUM,
            "p_szumu": aug.P_SZUMU,
            "klasa_bez_koloru": aug.KLASA_BEZ_KOLORU,
        },
        "probkowanie": {
            "metoda": (
                "WeightedRandomSampler ze zwracaniem, wagi augmentacja.wagi_probkowania"
                if konfiguracja.balans
                else "tasowanie bez zwracania jak w v1 (bez balansu linii)"
            ),
            "zdjecia_na_epoke": len(uczaca),
            "oczekiwany_udzial_linii_1": aug.udzial_linii_1(uczaca["etykieta"], uczaca["linia"], wagi),
            "wylosowane": wylosowane,
        },
        "podzial": {
            "plik": SCIEZKA_PODZIALU.relative_to(KATALOG_GLOWNY).as_posix(),
            "uczaca": len(uczaca),
            "walidacja": len(walidacja),
        },
        "uczenie": {
            "ziarno": ziarno,
            "rozmiar_partii": v1.ROZMIAR_PARTII,
            "optymalizator": "AdamW",
            "zanik_wag": v1.ZANIK_WAG,
            "strata": "entropia krzyżowa, bez wag klas",
            "fazy": [
                {
                    "faza": "glowica",
                    "epoki": v1.EPOKI_GLOWICY,
                    "lr": v1.LR_GLOWICY,
                    "reszta_sieci": "zamrożona, tryb eval",
                },
                {"faza": "cala_siec", "epoki": v1.EPOKI_CALOSCI, "lr": v1.LR_CALOSCI, "harmonogram_lr": "brak (stały)"},
            ],
            "zapisany_model": "po ostatniej epoce",
            "urzadzenie": str(urzadzenie),
            "sekundy": round(time.time() - start, 1),
        },
        "biblioteki": {
            b: version(b) for b in ("torch", "timm", "numpy", "scikit-learn", "safetensors", "albumentations")
        },
        "historia": historia,
    }
    return Model(siec, urzadzenie), opis


def uruchom(
    konfiguracja: Konfiguracja = PELNA,
    katalog_wersji: Path = KATALOG,
    nazwa: str = NAZWA,
    opis_wersji: str = OPIS,
) -> None:
    """Uczenie z linii poleceń (`--ziarno`): model w `<wersja>/artefakty/` albo `artefakty/ziarno_<n>/`."""
    parser = argparse.ArgumentParser(description=f"Uczenie: {nazwa}.")
    parser.add_argument("--ziarno", type=int, default=v1.ZIARNO)
    argumenty = parser.parse_args()
    model, opis = ucz(argumenty.ziarno, None, konfiguracja, katalog_wersji.name, nazwa, opis_wersji)
    if argumenty.ziarno == v1.ZIARNO:
        katalog, sciezka_opisu = katalog_wersji / "artefakty", katalog_wersji / "artefakty.json"
    else:
        katalog = katalog_wersji / "artefakty" / f"ziarno_{argumenty.ziarno}"
        sciezka_opisu = katalog / "artefakty.json"
    model.zapisz(katalog, opis, sciezka_opisu)
    print(f"Zapisano {katalog} i {sciezka_opisu}")


def main() -> None:
    uruchom()


if __name__ == "__main__":
    np.set_printoptions(precision=3)
    main()
