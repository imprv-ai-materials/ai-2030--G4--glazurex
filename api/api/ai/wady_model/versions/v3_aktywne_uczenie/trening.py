"""Douczanie Wad płytek v3 w jednej rundzie active learningu; wspólne dla `v3_aktywne_uczenie` i `v3_kontrola_losowa`.

Uruchamia je pętla `contexts_boundaries/jakosc_bc/aktywne_uczenie.py` w osobnym procesie, gdy wszystkie zdjęcia rundy
mają ocenę w Label Studio (z katalogu głównego repozytorium):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_aktywne_uczenie.trening \\
        --ziarno 0 --runda 1 --etykiety <CSV: id_zdjecia, etykieta, runda>
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_kontrola_losowa.trening ...

Przepis rundy r (ustalony przed pierwszym uruchomieniem, bez strojenia):
- start: model po rundzie r − 1 tej wersji i tego ziarna, a w rundzie 1 v2 (`v2_augmentacja`) z tym samym ziarnem
  (ziarno 0: `artefakty/`, ziarno 1: `artefakty/ziarno_1/`);
- dane: część ucząca treningu (1 870 zdjęć, `evals/podzial_walidacji.json`) i wszystkie zdjęcia puli ocenione w rundach
  1..r tego przebiegu, z odpowiedzią z `KLASY` (bez `inna_wada` i `nie_wiem`; plik `--etykiety` przygotowuje pętla);
- `EPOKI_RUNDY` epok całej sieci (tryb train), AdamW lr `LR_RUNDY` (jak faza całej sieci v2), partia 32, entropia
  krzyżowa bez wag klas; wejście, augmentacja i próbkowanie jak w v2 (linia 1 to połowa każdej klasy, zdjęcia puli
  liczą się tak samo jak treningu), tyle losowań na epokę, ile zdjęć w danych;
- ziarno rundy `1000 × ziarno + runda` (augmentacja, losowanie, inicjalizacja generatorów); uczenie na MPS nie jest
  w pełni powtarzalne, więc model odtwarzamy z artefaktów, nie z ponownego uczenia;
- walidacja (330 zdjęć, `evals/podzial_walidacji.json`) przed douczaniem i po każdej epoce, tylko do opisu: nie wybiera
  epoki ani modelu (zapisujemy model po ostatniej epoce).
Model rundy trafia do `artefakty/[ziarno_<n>/]runda_<r>/`, a po ostatniej rundzie (`RUNDY`) także jako model wersji.
"""

import argparse
import hashlib
import json
import time
from importlib.metadata import version
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY
from api.ai.wady_model.dane import SCIEZKA_PODZIALU, wczytaj_podzial
from api.ai.wady_model.versions.v1_transfer import trening as v1
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG, urzadzenie_domyslne
from api.ai.wady_model.versions.v2_augmentacja import augmentacja as aug
from api.ai.wady_model.versions.v2_augmentacja import trening as v2t

WERSJA_STARTOWA = "v2_augmentacja"
RUNDY = 3
EPOKI_RUNDY = 3
LR_RUNDY = v1.LR_CALOSCI


def ziarno_rundy(ziarno: int, runda: int) -> int:
    return 1000 * ziarno + runda


def _sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def etykiety_puli(sciezka: Path, con=None) -> pd.DataFrame:
    """Etykiety z pliku pętli z dołączoną ścieżką zdjęcia i linią z `metadane_zdjec` (tylko pula, tylko `KLASY`)."""
    etykiety = pd.read_csv(sciezka)
    zle = sorted(set(etykiety["etykieta"]) - set(KLASY))
    if zle:
        raise ValueError(f"{sciezka}: odpowiedzi spoza KLASY nie uczą modelu, a są w pliku: {zle}.")
    if etykiety["id_zdjecia"].duplicated().any():
        raise ValueError(f"{sciezka}: zdjęcie ocenione więcej niż raz.")
    con = con or polacz()
    meta = con.execute("SELECT id_zdjecia, sciezka, linia FROM metadane_zdjec WHERE zbior = 'pula'").df()
    wynik = etykiety.merge(meta, on="id_zdjecia", how="left", validate="one_to_one")
    if wynik["sciezka"].isna().any():
        raise ValueError(f"{sciezka}: zdjęcia spoza puli: {wynik.loc[wynik['sciezka'].isna(), 'id_zdjecia'].tolist()}")
    return wynik.sort_values("id_zdjecia").reset_index(drop=True)


def doucz(
    siec: torch.nn.Module,
    pula: pd.DataFrame,
    ziarno_uczenia: int,
    urzadzenie: torch.device,
    epoki: int = EPOKI_RUNDY,
    lr: float = LR_RUNDY,
) -> dict:
    """Douczanie sieci (w miejscu) na części uczącej treningu i zdjęciach `pula`; zwraca opis uczenia."""
    uczaca, walidacja = wczytaj_podzial(polacz())
    kolumny = ["id_zdjecia", "sciezka", "etykieta", "linia"]
    dane = pd.concat([uczaca[kolumny].assign(zrodlo="trening"), pula[kolumny].assign(zrodlo="pula")], ignore_index=True)
    v1.ustaw_ziarno(ziarno_uczenia)
    start = time.time()
    zbior = v2t.ZdjeciaV2(dane, ziarno_uczenia, augmentuj=True, licz=True)
    zbior_walidacji = v2t.ZdjeciaV2(walidacja, ziarno_uczenia, augmentuj=False)
    wagi = aug.wagi_probkowania(dane["etykieta"], dane["linia"])
    losowanie = WeightedRandomSampler(
        torch.as_tensor(np.array(wagi), dtype=torch.double),
        num_samples=len(dane),
        replacement=True,
        generator=torch.Generator().manual_seed(ziarno_uczenia),
    )
    ladowarka = DataLoader(zbior, batch_size=v1.ROZMIAR_PARTII, sampler=losowanie)
    ladowarka_walidacji = DataLoader(zbior_walidacji, batch_size=v1.ROZMIAR_PARTII, shuffle=False)
    siec.to(urzadzenie)
    for parametr in siec.parameters():
        parametr.requires_grad = True
    optymalizator = torch.optim.AdamW(siec.parameters(), lr=lr, weight_decay=v1.ZANIK_WAG)
    historia = [
        {"epoka": 0, "opis": "model startowy, przed douczaniem"}
        | v1.ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
    ]
    for epoka in range(1, epoki + 1):
        poczatek = time.time()
        siec.train()
        wynik = {"epoka": epoka, "lr": lr}
        wynik |= v1._epoka_uczenia(siec, ladowarka, optymalizator, urzadzenie)
        wynik |= v1.ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
        wynik["sekundy"] = round(time.time() - poczatek, 1)
        historia.append(wynik)
        print(
            f"  epoka {epoka}: strata {wynik['strata_uczaca']:.4f} / {wynik['strata_walidacji']:.4f},"
            f" macro-F1 walidacji {wynik['macro_f1_walidacji']:.3f}, {wynik['sekundy']} s",
            flush=True,
        )
    z_puli = pula.assign(swiatlo=[v2t._swiatlo(x) for x in pula["linia"]])
    return {
        "dane": {
            "trening_czesc_uczaca": int(len(uczaca)),
            "pula": int(len(pula)),
            "pula_wg_klasy": {k: int(n) for k, n in pula["etykieta"].value_counts().sort_index().items()},
            "pula_wg_swiatla": {k: int(n) for k, n in z_puli["swiatlo"].value_counts().sort_index().items()},
            "pula_wg_rundy": {int(k): int(n) for k, n in pula["runda"].value_counts().sort_index().items()},
            "oczekiwany_udzial_puli_w_losowaniu": float(np.array(wagi)[len(uczaca) :].sum()),
            "wylosowane": [
                {"klasa": k, "swiatlo": s, "losowania": int(n)} for (k, s), n in sorted(zbior.licznik.items())
            ],
        },
        "uczenie": {
            "epoki": epoki,
            "lr": lr,
            "optymalizator": "AdamW",
            "zanik_wag": v1.ZANIK_WAG,
            "rozmiar_partii": v1.ROZMIAR_PARTII,
            "strata": "entropia krzyżowa, bez wag klas",
            "probkowanie": "WeightedRandomSampler ze zwracaniem, augmentacja.wagi_probkowania na treningu i puli",
            "augmentacja": "jak v2 (Konfiguracja PELNA)",
            "ziarno_uczenia": ziarno_uczenia,
            "zapisany_model": "po ostatniej epoce",
            "urzadzenie": str(urzadzenie),
            "sekundy": round(time.time() - start, 1),
        },
        "historia": historia,
    }


def uruchom(modul_wersji: ModuleType, ziarno: int, runda: int, sciezka_etykiet: Path) -> dict:
    wersja = modul_wersji.KATALOG.name
    urzadzenie = urzadzenie_domyslne()
    start = (WERSJA_STARTOWA, ziarno, None) if runda == 1 else (wersja, ziarno, runda - 1)
    model = wczytanie.wczytaj(*start, urzadzenie=urzadzenie)
    plik_startowy = wczytanie.katalog_artefaktow(*start)[0] / PLIK_WAG
    pula = etykiety_puli(sciezka_etykiet)
    if pula["runda"].max() > runda:
        raise ValueError(f"{sciezka_etykiet}: etykiety z rundy późniejszej niż {runda}.")
    print(f"{wersja}, ziarno {ziarno}, runda {runda}: {len(pula)} zdjęć puli z klasą", flush=True)
    uczenie = doucz(model.siec, pula, ziarno_rundy(ziarno, runda), urzadzenie)
    opis = {
        "wersja": wersja,
        "nazwa": modul_wersji.NAZWA,
        "opis": modul_wersji.OPIS,
        "strategia": modul_wersji.STRATEGIA,
        "ziarno": ziarno,
        "runda": runda,
        "rundy": RUNDY,
        "model_startowy": {
            "wersja": start[0],
            "ziarno": start[1],
            "runda": start[2],
            "sha256": _sha256(plik_startowy),
        },
        "zdjecia_puli": pula["id_zdjecia"].tolist(),
        "podzial": {"plik": SCIEZKA_PODZIALU.relative_to(KATALOG_GLOWNY).as_posix()},
        **uczenie,
        "biblioteki": {b: version(b) for b in ("torch", "timm", "numpy", "safetensors", "albumentations")},
    }
    katalog, sciezka_opisu = wczytanie.katalog_artefaktow(wersja, ziarno, runda)
    katalog.mkdir(parents=True, exist_ok=True)
    pula[["id_zdjecia", "etykieta", "runda"]].to_csv(katalog / "etykiety_puli.csv", index=False)
    model_v3 = modul_wersji.Model(model.siec, urzadzenie)
    opis = model_v3.zapisz(katalog, opis, sciezka_opisu)
    if runda == RUNDY:
        poprzednie = [
            json.loads(wczytanie.katalog_artefaktow(wersja, ziarno, r)[1].read_text(encoding="utf-8"))
            for r in range(1, RUNDY)
        ]
        przebieg = [
            {k: o[k] for k in ("runda", "model_startowy", "dane", "historia")}
            | {"sha256": o["pliki"][PLIK_WAG]["sha256"]}
            for o in [*poprzednie, opis]
        ]
        katalog_wersji, opis_wersji = wczytanie.katalog_artefaktow(wersja, ziarno, None)
        model_v3.zapisz(katalog_wersji, {**opis, "przebieg_rund": przebieg}, opis_wersji)
        print(f"Model wersji: {katalog_wersji} ({opis_wersji})", flush=True)
    return opis


def main(modul_wersji: ModuleType) -> None:
    parser = argparse.ArgumentParser(description=f"Douczanie w rundzie active learningu: {modul_wersji.NAZWA}.")
    parser.add_argument("--ziarno", type=int, required=True)
    parser.add_argument("--runda", type=int, required=True, choices=range(1, RUNDY + 1))
    parser.add_argument("--etykiety", type=Path, required=True, help="CSV z pętli: id_zdjecia, etykieta, runda")
    argumenty = parser.parse_args()
    opis = uruchom(modul_wersji, argumenty.ziarno, argumenty.runda, argumenty.etykiety)
    print(
        f"Zapisano rundę {opis['runda']}:"
        f" {wczytanie.katalog_artefaktow(opis['wersja'], opis['ziarno'], opis['runda'])[0]}"
    )


if __name__ == "__main__":
    from api.ai.wady_model.versions.v3_aktywne_uczenie import model as v3

    main(v3)
