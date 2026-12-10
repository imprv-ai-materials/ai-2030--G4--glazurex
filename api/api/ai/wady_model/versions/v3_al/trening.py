"""Douczanie Wad płytek v3_al: nowa klasa `naklucie_szkliwa` bez psucia starych (protokół docs/c3_nowa_wada.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, oceny z Label Studio w `jakosc_operacje.duckdb`
po rundach active learningu i rundach celowanych, artefakty `v3_aktywne_uczenie`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_al.trening --ziarno 0
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_al.trening --ziarno 1

Przepis (ustalony przed uczeniem, bez strojenia; docs/c3_nowa_wada.md, protokół, krok 6):
- start: `v3_aktywne_uczenie` z tym samym ziarnem; głowica 6 → 7 wyjść: sześć starych wierszy bez zmian, nowy wiersz
  z N(0; 0,01), wyraz wolny = średnia wyrazów wolnych pięciu starych wad;
- oceny Haliny (`al_anotacje`, odczytane z Label Studio), każde zdjęcie raz; zdjęcie z różnymi odpowiedziami odpada;
- nowa klasa: kandydaci, czyli `inna_wada` dla zdjęć z linii 3 od 2026-08-01 spoza partii test_nowa (także z partii
  test_B, bo test_B nie ma nakłuć);
- partie walidacyjne nakłucia: `UDZIAL_WALIDACJI` partii kandydatów (losowanie partii, ziarno `ZIARNO_PODZIALU`);
  wszystkie ocenione zdjęcia z tych partii są poza uczeniem i tworzą walidację nowej klasy;
- stare klasy: część ucząca treningu (1 870 zdjęć), oceny z `KLASY` z przebiegu active learningu tego ziarna
  (`entropia_ziarno_<n>`, jak w modelu startowym) i z rund celowanych i kontrolnych; z puli tylko zdjęcia spoza partii
  test_B i test_nowa (CLAUDE.md, zasada 1; polecenie: starych klas nie uczymy na partiach test_B);
- próbkowanie v2 (linia 1 to połowa każdej klasy), a nowa klasa dostaje łącznie tyle losowań, ile średnio jedna
  z pięciu starych wad; augmentacja v2; partia 32; entropia krzyżowa bez wag klas;
- faza 1: `EPOKI_GLOWICY` epok samej głowicy (reszta sieci zamrożona, tryb eval), AdamW lr `LR_GLOWICY`;
  faza 2: `EPOKI_CALOSCI` epok całej sieci, AdamW lr `LR_CALOSCI`; model po ostatniej epoce;
- po każdej epoce: walidacja wspólna (330 zdjęć, 6 klas) i walidacja nowej klasy (tylko do opisu, nie wybiera modelu).
"""

import argparse
import math
import time
from importlib.metadata import version

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, WeightedRandomSampler

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz, polacz_jakosc
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY
from api.ai.wady_model.dane import SCIEZKA_PODZIALU, wczytaj_podzial
from api.ai.wady_model.versions.v1_transfer import trening as v1
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG, sha256, urzadzenie_domyslne
from api.ai.wady_model.versions.v2_augmentacja import augmentacja as aug
from api.ai.wady_model.versions.v2_augmentacja import trening as v2t
from api.ai.wady_model.versions.v3_al.model import KATALOG, KLASY_WERSJI, NAZWA, NOWA_KLASA, OPIS, Model

WERSJA_STARTOWA = "v3_aktywne_uczenie"
LINIA_NOWEJ_WADY = 3
DATA_OD = "2026-08-01"
UDZIAL_WALIDACJI = 0.25
ZIARNO_PODZIALU = 2026
EPOKI_GLOWICY = 3
LR_GLOWICY = v1.LR_GLOWICY
EPOKI_CALOSCI = 3
LR_CALOSCI = v1.LR_CALOSCI
PRZEBIEGI_CELOWANE = ("celowane_l3_od_2026-08-01", "kontrola_l3_lipiec", "kontrola_l12_od_2026-08-01")


def ziarno_uczenia(ziarno: int) -> int:
    return 2026 + ziarno


# --------------------------------------------------------------------------------------------------------------------
# Dane
# --------------------------------------------------------------------------------------------------------------------


def oceny_haliny() -> pd.DataFrame:
    """Oceny z Label Studio z metadanymi zdjęć: jedno zdjęcie raz (odpowiedź, lista przebiegów), bez sprzecznych."""
    con = polacz_jakosc(tylko_odczyt=True)
    if con is None:
        raise FileNotFoundError("Brak jakosc_operacje.duckdb: najpierw pętla active learningu i rundy celowane.")
    with con:
        oceny = con.execute("SELECT przebieg, id_zdjecia, werdykt FROM al_anotacje").df()
    meta = polacz().execute("""
        SELECT id_zdjecia, sciezka, linia, data_czas, id_partii, rodzina_kolekcji,
               id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_B') AS partia_test_b,
               id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_nowa') AS partia_test_nowa
        FROM metadane_zdjec WHERE zbior = 'pula'
        """).df()
    odpowiedzi = oceny.groupby("id_zdjecia")["werdykt"].nunique()
    sprzeczne = set(odpowiedzi[odpowiedzi > 1].index)
    jedno = (
        oceny[~oceny["id_zdjecia"].isin(sprzeczne)]
        .groupby("id_zdjecia")
        .agg(werdykt=("werdykt", "first"), przebiegi=("przebieg", lambda s: sorted(set(s))))
        .reset_index()
    )
    wynik = jedno.merge(meta, on="id_zdjecia", how="left", validate="one_to_one")
    wynik.attrs["sprzeczne"] = len(sprzeczne)
    return wynik


def kandydaci(oceny: pd.DataFrame) -> pd.Series:
    """Maska kandydatów na nową klasę: `inna_wada` z linii 3 od `DATA_OD`, spoza partii test_nowa."""
    return (
        (oceny["werdykt"] == "inna_wada")
        & (oceny["linia"] == LINIA_NOWEJ_WADY)
        & (oceny["data_czas"] >= pd.Timestamp(DATA_OD))
        & ~oceny["partia_test_nowa"]
    )


def partie_walidacyjne(oceny: pd.DataFrame) -> list[str]:
    """`UDZIAL_WALIDACJI` partii kandydatów, losowanie partii z ziarnem `ZIARNO_PODZIALU`."""
    partie = sorted(oceny.loc[kandydaci(oceny), "id_partii"].unique())
    ile = math.ceil(UDZIAL_WALIDACJI * len(partie))
    return sorted(np.random.default_rng(ZIARNO_PODZIALU).permutation(partie)[:ile].tolist())


def podzial(oceny: pd.DataFrame, ziarno: int) -> dict[str, pd.DataFrame]:
    """Zdjęcia puli do uczenia (stare klasy i nakłucia) i walidacja nowej klasy (oceny z partii walidacyjnych).

    Walidacja nowej klasy to wszystkie zdjęcia z partii walidacyjnych z odpowiedzią z `KLASY` albo kandydaci;
    `nie_wiem` i `inna_wada` spoza kandydatów nie mają klasy, więc odpadają.
    """
    walid = set(partie_walidacyjne(oceny))
    w_walidacji = oceny["id_partii"].isin(walid)
    nowe = oceny[kandydaci(oceny) & ~w_walidacji].assign(etykieta=NOWA_KLASA)
    zrodla = {f"entropia_ziarno_{ziarno}", *PRZEBIEGI_CELOWANE}
    z_przebiegu = oceny["przebiegi"].map(lambda p: bool(zrodla & set(p)))
    stare = oceny[
        oceny["werdykt"].isin(KLASY) & z_przebiegu & ~oceny["partia_test_b"] & ~oceny["partia_test_nowa"] & ~w_walidacji
    ].assign(etykieta=lambda d: d["werdykt"])
    z_klasa = oceny["werdykt"].isin(KLASY) | kandydaci(oceny)
    walidacja = oceny[w_walidacji & ~oceny["partia_test_nowa"] & z_klasa].assign(
        etykieta=lambda d: np.where(kandydaci(d), NOWA_KLASA, d["werdykt"])
    )
    return {"stare": stare, "nowe": nowe, "walidacja_nowej": walidacja, "partie_walidacyjne": sorted(walid)}


def wagi(etykiety: pd.Series, linie: pd.Series) -> np.ndarray:
    """Wagi v2 (linia 1 to połowa każdej klasy), a nowa klasa łącznie tyle, ile średnio jedna z pięciu starych wad."""
    w = np.array(aug.wagi_probkowania(etykiety, linie), dtype=float)  # kopia: wynik bywa tylko do odczytu
    e = etykiety.to_numpy()
    sumy = {k: w[e == k].sum() for k in KLASY[1:] if (e == k).any()}
    nowa = e == NOWA_KLASA
    if nowa.any():
        w[nowa] *= np.mean(list(sumy.values())) / w[nowa].sum()
    return w / w.sum()


class ZdjeciaV3al(v2t.ZdjeciaV2):
    """Zdjęcia jak w v2, z numerem klasy w `KLASY_WERSJI` (z nową klasą)."""

    def __init__(self, wiersze: pd.DataFrame, ziarno: int, augmentuj: bool, licz: bool = False) -> None:
        zastepcze = wiersze.assign(etykieta=wiersze["etykieta"].replace({NOWA_KLASA: "ok"}))
        super().__init__(zastepcze, ziarno, augmentuj, licz=licz)
        self.etykiety = wiersze["etykieta"].tolist()
        self.klasy = [KLASY_WERSJI.index(e) for e in self.etykiety]


# --------------------------------------------------------------------------------------------------------------------
# Uczenie
# --------------------------------------------------------------------------------------------------------------------


def rozszerz_glowice(siec: torch.nn.Module, ziarno: int) -> torch.nn.Module:
    """Głowica 6 → 7 wyjść: stare wiersze bez zmian, nowy N(0; 0,01), wyraz wolny = średnia pięciu starych wad."""
    stara = siec.get_classifier()
    nowa = torch.nn.Linear(stara.in_features, len(KLASY_WERSJI))
    generator = torch.Generator().manual_seed(ziarno)
    with torch.no_grad():
        nowa.weight[: len(KLASY)] = stara.weight.detach().cpu()
        nowa.bias[: len(KLASY)] = stara.bias.detach().cpu()
        nowa.weight[len(KLASY) :] = torch.randn(1, stara.in_features, generator=generator) * 0.01
        nowa.bias[len(KLASY) :] = stara.bias.detach().cpu()[1 : len(KLASY)].mean()
    siec.classifier = nowa
    siec.num_classes = len(KLASY_WERSJI)
    return siec


@torch.no_grad()
def ocen_nowa_klase(siec: torch.nn.Module, ladowarka: DataLoader, urzadzenie: torch.device) -> dict:
    """Walidacja nowej klasy: recall nakłucia i odsetek pozostałych zdjęć nazwanych nakłuciem."""
    siec.eval()
    prawdziwe, przewidziane = [], []
    for wejscie, klasa in ladowarka:
        prawdziwe.append(klasa.numpy())
        przewidziane.append(siec(wejscie.to(urzadzenie)).float().cpu().argmax(dim=1).numpy())
    y, p = np.concatenate(prawdziwe), np.concatenate(przewidziane)
    nowa = KLASY_WERSJI.index(NOWA_KLASA)
    return {
        "nakluc": int((y == nowa).sum()),
        "recall_nowej": float((p[y == nowa] == nowa).mean()) if (y == nowa).any() else None,
        "nakluc_nazwanych_wada": float((p[y == nowa] != 0).mean()) if (y == nowa).any() else None,
        "pozostale": int((y != nowa).sum()),
        "pozostale_nazwane_nowa": float((p[y != nowa] == nowa).mean()) if (y != nowa).any() else None,
    }


def ucz(ziarno: int) -> tuple[Model, dict]:
    urzadzenie = urzadzenie_domyslne()
    oceny = oceny_haliny()
    dane_puli = podzial(oceny, ziarno)
    uczaca, walidacja = wczytaj_podzial(polacz())
    kolumny = ["id_zdjecia", "sciezka", "etykieta", "linia"]
    dane = pd.concat(
        [
            uczaca[kolumny].assign(zrodlo="trening"),
            dane_puli["stare"][kolumny].assign(zrodlo="pula: stare klasy"),
            dane_puli["nowe"][kolumny].assign(zrodlo="pula: nowa klasa"),
        ],
        ignore_index=True,
    )
    ziarno_u = ziarno_uczenia(ziarno)
    v1.ustaw_ziarno(ziarno_u)
    start = time.time()
    zbior = ZdjeciaV3al(dane, ziarno_u, augmentuj=True, licz=True)
    zbior_walidacji = ZdjeciaV3al(walidacja, ziarno_u, augmentuj=False)
    zbior_nowej = ZdjeciaV3al(dane_puli["walidacja_nowej"], ziarno_u, augmentuj=False)
    w = wagi(dane["etykieta"], dane["linia"])
    losowanie = WeightedRandomSampler(
        torch.as_tensor(w, dtype=torch.double),
        num_samples=len(dane),
        replacement=True,
        generator=torch.Generator().manual_seed(ziarno_u),
    )
    ladowarka = DataLoader(zbior, batch_size=v1.ROZMIAR_PARTII, sampler=losowanie)
    ladowarka_walidacji = DataLoader(zbior_walidacji, batch_size=v1.ROZMIAR_PARTII, shuffle=False)
    ladowarka_nowej = DataLoader(zbior_nowej, batch_size=v1.ROZMIAR_PARTII, shuffle=False)

    model_startowy = wczytanie.wczytaj(WERSJA_STARTOWA, ziarno, urzadzenie=urzadzenie)
    plik_startowy = wczytanie.katalog_artefaktow(WERSJA_STARTOWA, ziarno)[0] / PLIK_WAG
    siec = rozszerz_glowice(model_startowy.siec.cpu(), ziarno_u).to(urzadzenie)
    historia = [
        {"epoka": 0, "faza": "start (nowy wiersz głowicy)"}
        | v1.ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
        | ocen_nowa_klase(siec, ladowarka_nowej, urzadzenie)
    ]
    epoka = 0
    for faza, epoki, lr in (("glowica", EPOKI_GLOWICY, LR_GLOWICY), ("cala_siec", EPOKI_CALOSCI, LR_CALOSCI)):
        tylko_glowica = faza == "glowica"
        for parametr in siec.parameters():
            parametr.requires_grad = not tylko_glowica
        for parametr in siec.get_classifier().parameters():
            parametr.requires_grad = True
        uczone = [p for p in siec.parameters() if p.requires_grad]
        optymalizator = torch.optim.AdamW(uczone, lr=lr, weight_decay=v1.ZANIK_WAG)
        for _ in range(epoki):
            epoka += 1
            poczatek = time.time()
            siec.eval() if tylko_glowica else siec.train()
            wynik = {"epoka": epoka, "faza": faza, "lr": lr}
            wynik |= v1._epoka_uczenia(siec, ladowarka, optymalizator, urzadzenie)
            wynik |= v1.ocen_walidacje(siec, ladowarka_walidacji, urzadzenie)
            wynik |= ocen_nowa_klase(siec, ladowarka_nowej, urzadzenie)
            wynik["sekundy"] = round(time.time() - poczatek, 1)
            historia.append(wynik)
            print(
                f"epoka {epoka} ({faza}): strata {wynik['strata_uczaca']:.4f}, macro-F1 walidacji"
                f" {wynik['macro_f1_walidacji']:.3f}, nakłucie na walidacji nowej klasy: recall"
                f" {wynik['recall_nowej']:.3f}, pozostałe nazwane nakłuciem {wynik['pozostale_nazwane_nowa']:.3f},"
                f" {wynik['sekundy']} s",
                flush=True,
            )
    z = pd.Series(w).groupby(dane["etykieta"].to_numpy()).sum()
    opis = {
        "wersja": KATALOG.name,
        "nazwa": NAZWA,
        "opis": OPIS,
        "klasy": list(KLASY_WERSJI),
        "nowa_klasa": NOWA_KLASA,
        "ziarno": ziarno,
        "model_startowy": {"wersja": WERSJA_STARTOWA, "ziarno": ziarno, "sha256": sha256(plik_startowy)},
        "dane": {
            "trening_czesc_uczaca": int(len(uczaca)),
            "pula_stare_klasy": int(len(dane_puli["stare"])),
            "pula_stare_wg_klasy": dane_puli["stare"]["etykieta"].value_counts().sort_index().to_dict(),
            "pula_nowa_klasa": int(len(dane_puli["nowe"])),
            "zdjecia_nowej_klasy": dane_puli["nowe"]["id_zdjecia"].tolist(),
            "partie_walidacyjne_nowej": dane_puli["partie_walidacyjne"],
            "walidacja_nowej_wg_klasy": dane_puli["walidacja_nowej"]["etykieta"].value_counts().sort_index().to_dict(),
            "sprzeczne_oceny_pominiete": int(oceny.attrs["sprzeczne"]),
            "oczekiwany_udzial_klas_w_losowaniu": {k: float(v) for k, v in z.items()},
            "wylosowane": [
                {"klasa": k, "swiatlo": s, "losowania": int(n)} for (k, s), n in sorted(zbior.licznik.items())
            ],
        },
        "uczenie": {
            "fazy": [
                {"faza": "glowica", "epoki": EPOKI_GLOWICY, "lr": LR_GLOWICY, "reszta_sieci": "zamrożona, tryb eval"},
                {"faza": "cala_siec", "epoki": EPOKI_CALOSCI, "lr": LR_CALOSCI},
            ],
            "optymalizator": "AdamW",
            "zanik_wag": v1.ZANIK_WAG,
            "rozmiar_partii": v1.ROZMIAR_PARTII,
            "strata": "entropia krzyżowa, bez wag klas",
            "ziarno_uczenia": ziarno_u,
            "zapisany_model": "po ostatniej epoce",
            "urzadzenie": str(urzadzenie),
            "sekundy": round(time.time() - start, 1),
        },
        "podzial": {"plik": SCIEZKA_PODZIALU.relative_to(KATALOG_GLOWNY).as_posix()},
        "historia": historia,
        "biblioteki": {b: version(b) for b in ("torch", "timm", "numpy", "safetensors", "albumentations")},
    }
    return Model(siec, urzadzenie), opis


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Douczanie: {NAZWA}.")
    parser.add_argument("--ziarno", type=int, default=0)
    argumenty = parser.parse_args()
    model, opis = ucz(argumenty.ziarno)
    katalog, sciezka_opisu = wczytanie.katalog_artefaktow(KATALOG.name, argumenty.ziarno)
    model.zapisz(katalog, opis, sciezka_opisu)
    print(f"Zapisano {katalog} i {sciezka_opisu}")


if __name__ == "__main__":
    main()
