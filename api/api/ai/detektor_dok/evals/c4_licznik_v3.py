"""Liczenie palet v3 strojone na walidacji i ocena końcowa na 160 klipach testowych (raport `docs/c4_licznik_v3.md`).

Uruchomienie z katalogu głównego repozytorium, po kolei (ramki detektora v2c z każdej klatki są w
`data_work/liczenie/v2c_grupowy/nms_iou_0.50/`, zapisuje je `c4_liczenie.ramki_klipu`, dla klipów testowych też):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 strojenie
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 proba          # kod oceny na walidacji
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 ocena-koncowa  # raz, test
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 tabele         # tabele z plików wyników

**Strojenie (tylko 40 klipów walidacyjnych, `klipy_walidacja_gt`).** Siatka ByteTracka: bufor zgubionego toru
(`lost_track_buffer`, w klatkach przy 30 fps) 15, 30, 60, 90; próg nowego toru (`track_activation_threshold`) 0,4, 0,55,
0,7, 0,85; próg pewnej ramki (`high_conf_det_threshold`) 0,3, 0,45, 0,6, 0,75; minimalne IoU dopasowania
(`minimum_iou_threshold`) 0,1, 0,3; razem 128 ustawień. Do tego minimalna długość toru 4, 8, 12, 16 klatek. Pozostałe
ustawienia jak w `doki_bc/licznik.Ustawienia` (ramki od pewności 0,1, 2 kolejne klatki do potwierdzenia toru, 15 fps).
Każdy z trzech liczników torów dostaje własne ustawienia:
- unikalne ID: liczba torów o długości ≥ minimalnej,
- linia bez kierunku: liczba takich torów, które choć raz przecięły linię liczącą,
- linia z kierunkiem: saldo przejazdów (PZ do hali +1, WZ do naczepy +1, przeciwnie −1; jak v3b).
Kryterium: najmniejsza suma MAE palet i MAE kartonów na klip. Przy remisie: najmniej parametrów ByteTracka różnych od
wartości domyślnych `trackers` (30, 0,7, 0,6, 0,1), potem długość toru najbliższa 8, potem kolejność siatki. Wybór
trafia do `doki_bc/zalozenia.yaml` (sekcja `licznik_v3`, wyliczona z danych, niezatwierdzona). Naiwną sumę też stroję:
k = mediana ilorazu suma ramek / prawda na 40 klipach walidacyjnych (z prawdą > 0), osobno dla palet i kartonów.

**Ocena końcowa (raz, 160 klipów testowych).** `klipy_test_gt.parquet` otwiera tylko `ocena-koncowa`, przez
`wideo.prawda_klipow_test_do_oceny_koncowej(ocena_koncowa=True)`, i tylko wtedy, gdy nie ma jeszcze pliku
`wyniki_c4_licznik_v3_test.json` (drugie uruchomienie kończy się błędem). Klip = operacja (200 klipów, 200 numerów
operacji). Liczniki: suma ramek ze wszystkich klatek (pewność 0,25), suma / k, maksimum na klatce, unikalne ID, linia
bez kierunku, linia z kierunkiem (strojone) i linia z kierunkiem z ustawieniami domyślnymi (v3b z docs/c4_licznik.md);
punkty odniesienia: wpis magazyniera (`*_wpisane`) i dokument WMS. Miary na operację, osobno palety i kartony, osobno
dzień i noc (noc = `oswietlenie = noc`, dzień = `dzien`, `pod_slonce`, `mokra_posadzka`): MAE, odsetek dokładnych,
odsetek z błędem ≤ 1, średni błąd ze znakiem. Przedziały 95% z bootstrapu po operacjach (2 000 losowań, ziarno 2026).
`proba` liczy to samo na klipach walidacyjnych, żeby sprawdzić kod przed jedynym uruchomieniem na teście; jej wyniki
nie są oceną.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed strojeniem i przed otwarciem prawdy testowej. „Błąd
operacji” to |błąd palet| + |błąd kartonów|:
- S1. Strojenie pomaga na nowych operacjach. Sprawdzian: średni błąd operacji linii z kierunkiem strojonej − domyślnej
  (v3b), test. Próg obalenia: różnica ≥ 0.
- S2. Wynik walidacji nie jest zawyżony wyborem z siatki. Sprawdzian: średni błąd operacji linii z kierunkiem na
  teście wobec przedziału 95% z bootstrapu wybranego ustawienia na walidacji. Próg obalenia: wynik testu powyżej górnej
  granicy tego przedziału.
- S3. Kierunek pomaga. Sprawdzian: średni błąd operacji linii z kierunkiem − bez kierunku, test. Próg obalenia:
  różnica ≥ 0.
- S4. Linia pomaga wobec samych identyfikatorów. Sprawdzian: linia z kierunkiem − unikalne ID, test. Próg obalenia:
  różnica ≥ 0.
- S5. Licznik liczy nie gorzej niż magazynier. Sprawdzian: MAE linii z kierunkiem − MAE wpisu magazyniera, osobno
  palety i kartony, test. Próg obalenia: różnica > 0.
- S6. Licznik działa nocą tak samo jak w dzień. Sprawdzian: średni błąd operacji linii z kierunkiem noc − dzień, test,
  przedział 95% z bootstrapu w obu grupach. Próg obalenia: dolna granica przedziału > 0 (noc wyraźnie gorsza).
- S7. Tam, gdzie dokument WMS myli się w paletach, licznik jest bliżej prawdy. Sprawdzian: operacje testowe
  z `palety_wg_dokumentu` ≠ prawda; w ilu |linia z kierunkiem − prawda| < |dokument − prawda|. Próg obalenia: w mniej
  niż 3/4 z nich.

Wyniki: `wyniki_c4_licznik_v3_strojenie.json`, `wyniki_c4_licznik_v3_proba.json`, `wyniki_c4_licznik_v3_test.json`
i `tabele_c4_licznik_v3.md` obok.
"""

import argparse
import itertools
import json
import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok.base import Ramka
from api.contexts_boundaries.doki_bc.licznik import KLASY_LICZONE, ZALOZENIA, Licznik, Linia, Ustawienia

KATALOG = Path(__file__).resolve().parent
WYNIKI_STROJENIA = KATALOG / "wyniki_c4_licznik_v3_strojenie.json"
WYNIKI_PROBY = KATALOG / "wyniki_c4_licznik_v3_proba.json"
WYNIKI_TESTU = KATALOG / "wyniki_c4_licznik_v3_test.json"
TABELE = KATALOG / "tabele_c4_licznik_v3.md"
KATALOG_RAMEK = KATALOG_GLOWNY / "data_work" / "liczenie" / "v2c_grupowy" / "nms_iou_0.50"
PRAWDA_WALIDACJI = "data/wideo/klipy_walidacja_gt.parquet"
METADANE = "data/wideo/klipy_metadane.parquet"
WERSJA_DETEKTORA = "v2c_grupowy"

BUFORY = [15, 30, 60, 90]
PROGI_NOWEGO_TORU = [0.4, 0.55, 0.7, 0.85]
PROGI_PEWNEJ_RAMKI = [0.3, 0.45, 0.6, 0.75]
MIN_IOU = [0.1, 0.3]
DLUGOSCI = [4, 8, 12, 16]
DOMYSLNE_BYTETRACK = {
    "lost_track_buffer": 30,
    "track_activation_threshold": 0.7,
    "high_conf_det_threshold": 0.6,
    "minimum_iou_threshold": 0.1,
}
LICZNIKI_TOROW = ("unikalne_id", "linia_bez_kierunku", "linia_z_kierunkiem")
PROG_NAIWNY = 0.25
ZIARNO = 2026
LOSOWANIA = 2000
KOLUMNA_PRAWDY = {"paleta": "palety_gt", "karton": "kartony_gt"}
KOLUMNA_WPISANA = {"paleta": "palety_wpisane", "karton": "kartony_wpisane"}
KOLUMNA_DOKUMENTU = {"paleta": "palety_wg_dokumentu", "karton": "kartony_wg_dokumentu"}
NAZWY = {
    "suma": "suma ramek ze wszystkich klatek",
    "suma_k": "suma ramek / k (k z walidacji)",
    "maksimum": "maksimum na jednej klatce",
    "unikalne_id": "v3a strojony: unikalne ID",
    "linia_bez_kierunku": "v3c strojony: linia bez kierunku",
    "linia_z_kierunkiem": "v3b strojony: linia z kierunkiem",
    "linia_z_kierunkiem_domyslna": "v3b domyślny (docs/c4_licznik.md)",
    "wpisane": "wpis magazyniera (odniesienie)",
    "dokument": "dokument WMS (odniesienie)",
}
KOLEJNOSC = list(NAZWY)


# --------------------------------------------------------------------------------------------------------------------
# Dane: metadane klipów, ramki detektora, licznik na ramkach
# --------------------------------------------------------------------------------------------------------------------


def metadane() -> pd.DataFrame:
    m = wideo.wczytaj_parquet(METADANE)
    m["pora"] = np.where(m["oswietlenie"] == "noc", "noc", "dzien")
    return m


def klipy_walidacji() -> pd.DataFrame:
    prawda = wideo.wczytaj_parquet(PRAWDA_WALIDACJI)
    return prawda.merge(metadane(), on="id_klipu", validate="one_to_one").sort_values("id_klipu").reset_index(drop=True)


def id_klipow_testowych() -> list[str]:
    """Klipy bez prawdy walidacyjnej (bez otwierania `klipy_test_gt`)."""
    return sorted(set(metadane()["id_klipu"]) - set(wideo.wczytaj_parquet(PRAWDA_WALIDACJI)["id_klipu"]))


def ramki_klipu(id_klipu: str) -> tuple[pd.DataFrame, int]:
    plik, opis = KATALOG_RAMEK / f"{id_klipu}.parquet", KATALOG_RAMEK / f"{id_klipu}.json"
    if not plik.exists():
        raise FileNotFoundError(f"Brak {plik}: zapisz ramki przez c4_liczenie.ramki_klipu")
    return pd.read_parquet(plik), int(json.loads(opis.read_text(encoding="utf-8"))["klatek"])


def ramki_klatek(ramki: pd.DataFrame, klatek: int) -> list[list[Ramka]]:
    lista: list[list[Ramka]] = [[] for _ in range(klatek)]
    for nr, k, p, a, b, c, d in ramki[["nr_klatki", "klasa", "pewnosc", "x0", "y0", "x1", "y1"]].itertuples(
        index=False
    ):
        lista[int(nr)].append(Ramka(k, float(p), float(a), float(b), float(c), float(d)))
    return lista


def naiwne(ramki: pd.DataFrame, klatek: int) -> dict[str, float]:
    wynik = {}
    for kl in KLASY_LICZONE:
        d = ramki[(ramki["klasa"] == kl) & (ramki["pewnosc"] >= PROG_NAIWNY)]
        na_klatce = d.groupby("nr_klatki").size().reindex(range(klatek), fill_value=0)
        wynik[f"{kl}_suma"] = float(na_klatce.sum())
        wynik[f"{kl}_maksimum"] = float(na_klatce.max()) if klatek else 0.0
    return wynik


def licznik_klipu(klip: dict, klatki: list[list[Ramka]], ustawienia: Ustawienia) -> Licznik:
    licznik = Licznik(klip["typ"], Linia.z_metadanych(klip), float(klip["fps"]), ustawienia)
    for nr, lista in enumerate(klatki):
        licznik.krok(nr, lista)
    return licznik


def liczniki_torow(licznik: Licznik, min_dl: int) -> dict[str, float]:
    stan = licznik.stan(min_dlugosc_toru=min_dl)
    wynik = {}
    for kl in KLASY_LICZONE:
        wynik[f"{kl}_unikalne_id"] = float(stan[kl]["tory_dlugie"])
        wynik[f"{kl}_linia_bez_kierunku"] = float(stan[kl]["linia_bez_kierunku"])
        wynik[f"{kl}_linia_z_kierunkiem"] = float(stan[kl]["saldo"])
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Strojenie na walidacji
# --------------------------------------------------------------------------------------------------------------------


def siatka() -> list[dict]:
    return [
        {
            "lost_track_buffer": b,
            "track_activation_threshold": a,
            "high_conf_det_threshold": h,
            "minimum_iou_threshold": i,
        }
        for b, a, h, i in itertools.product(BUFORY, PROGI_NOWEGO_TORU, PROGI_PEWNEJ_RAMKI, MIN_IOU)
    ]


_KLIPY_WORKERA: list[tuple[dict, list[list[Ramka]]]] = []


def _wczytaj_klipy_workera(klipy: list[dict]) -> None:
    global _KLIPY_WORKERA
    _KLIPY_WORKERA = [(k, ramki_klatek(*ramki_klipu(k["id_klipu"]))) for k in klipy]


def _ocen_ustawienie(nr_i_konf: tuple[int, dict]) -> list[dict]:
    nr, konf = nr_i_konf
    wiersze = []
    for klip, klatki in _KLIPY_WORKERA:
        licznik = licznik_klipu(klip, klatki, replace(Ustawienia(), **konf))
        for dl in DLUGOSCI:
            wiersze.append(
                {"konfiguracja": nr, "min_dl": dl, "id_klipu": klip["id_klipu"], **liczniki_torow(licznik, dl)}
            )
    return wiersze


def blad_operacji(wartosci: pd.DataFrame, prawda: pd.DataFrame, licznik: str) -> pd.Series:
    """|błąd palet| + |błąd kartonów| na klip."""
    return sum((wartosci[f"{kl}_{licznik}"] - prawda[KOLUMNA_PRAWDY[kl]]).abs() for kl in KLASY_LICZONE)


def _zmienione(konf: dict) -> int:
    return sum(konf[k] != v for k, v in DOMYSLNE_BYTETRACK.items())


def _bootstrap_sredniej(bledy: np.ndarray) -> dict:
    rng = np.random.default_rng(ZIARNO)
    los = rng.integers(0, len(bledy), size=(LOSOWANIA, len(bledy)))
    srednie = bledy[los].mean(axis=1)
    return {
        "wartosc": float(bledy.mean()),
        "od": float(np.percentile(srednie, 2.5)),
        "do": float(np.percentile(srednie, 97.5)),
    }


def strojenie() -> dict:
    klipy = klipy_walidacji()
    konfiguracje = siatka()
    rekordy = klipy.to_dict(orient="records")
    procesy = min(8, os.cpu_count() or 1)
    with ProcessPoolExecutor(procesy, initializer=_wczytaj_klipy_workera, initargs=(rekordy,)) as pula:
        wiersze = [w for czesc in pula.map(_ocen_ustawienie, enumerate(konfiguracje)) for w in czesc]
    wyniki = pd.DataFrame(wiersze).merge(klipy[["id_klipu", *KOLUMNA_PRAWDY.values()]], on="id_klipu")

    tabela, wybor = [], {}
    for licznik in LICZNIKI_TOROW:
        for kl in KLASY_LICZONE:
            wyniki[f"blad_{licznik}_{kl}"] = (wyniki[f"{kl}_{licznik}"] - wyniki[KOLUMNA_PRAWDY[kl]]).abs()
        mae = (
            wyniki.groupby(["konfiguracja", "min_dl"])[[f"blad_{licznik}_{kl}" for kl in KLASY_LICZONE]]
            .mean()
            .rename(columns=lambda c: c.rsplit("_", 1)[-1])
            .reset_index()
        )
        mae["suma"] = mae["paleta"] + mae["karton"]
        mae["zmienione"] = [_zmienione(konfiguracje[n]) for n in mae["konfiguracja"]]
        mae["odl_dl"] = (mae["min_dl"] - 8).abs()
        mae = mae.sort_values(["suma", "zmienione", "odl_dl", "konfiguracja", "min_dl"]).reset_index(drop=True)
        najlepszy = mae.iloc[0]
        remisy = int(np.isclose(mae["suma"], najlepszy["suma"]).sum())
        konf = konfiguracje[int(najlepszy["konfiguracja"])]
        wiersze_wyboru = wyniki[
            (wyniki["konfiguracja"] == najlepszy["konfiguracja"]) & (wyniki["min_dl"] == najlepszy["min_dl"])
        ]
        domyslna = mae[(mae["konfiguracja"] == konfiguracje.index(DOMYSLNE_BYTETRACK)) & (mae["min_dl"] == 4)].iloc[0]
        wybor[licznik] = {
            "ustawienia": asdict(replace(Ustawienia(), **konf, min_dlugosc_toru=int(najlepszy["min_dl"]))),
            "mae_walidacji": {"paleta": float(najlepszy["paleta"]), "karton": float(najlepszy["karton"])},
            "blad_operacji_walidacji": _bootstrap_sredniej(
                blad_operacji(wiersze_wyboru.set_index("id_klipu"), klipy.set_index("id_klipu"), licznik)
                .reindex(klipy["id_klipu"])
                .to_numpy()
            ),
            "remisy_najlepszej_sumy": remisy,
            "ustawien_w_siatce": int(len(mae)),
            "domyslne_bytetrack_dl4": {"paleta": float(domyslna["paleta"]), "karton": float(domyslna["karton"])},
        }
        for _, r in mae.iterrows():
            tabela.append(
                {
                    "licznik": licznik,
                    **konfiguracje[int(r["konfiguracja"])],
                    "min_dl": int(r["min_dl"]),
                    "mae_paleta": float(r["paleta"]),
                    "mae_karton": float(r["karton"]),
                    "suma": float(r["suma"]),
                }
            )

    # naiwna suma / k: k z 40 klipów walidacyjnych
    k = {}
    sumy = pd.DataFrame([naiwne(*ramki_klipu(i)) for i in klipy["id_klipu"]])
    for kl in KLASY_LICZONE:
        iloraz = (sumy[f"{kl}_suma"] / klipy[KOLUMNA_PRAWDY[kl]]).where(klipy[KOLUMNA_PRAWDY[kl]] > 0)
        k[kl] = float(iloraz.median())
    w = {
        "data": date.today().isoformat(),
        "wersja_detektora": WERSJA_DETEKTORA,
        "klipy": int(len(klipy)),
        "siatka": {
            "lost_track_buffer": BUFORY,
            "track_activation_threshold": PROGI_NOWEGO_TORU,
            "high_conf_det_threshold": PROGI_PEWNEJ_RAMKI,
            "minimum_iou_threshold": MIN_IOU,
            "min_dlugosc_toru": DLUGOSCI,
        },
        "wybor": wybor,
        "k_sumy": k,
        "wszystkie": tabela,
    }
    WYNIKI_STROJENIA.write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_zalozenia(w)
    return w


def zapisz_zalozenia(w: dict) -> None:
    """Sekcja `licznik_v3` w `doki_bc/zalozenia.yaml`; reszta pliku (komentarze i inne sekcje) zostaje."""
    tekst = ZALOZENIA.read_text(encoding="utf-8")
    naglowek = []
    for linia in tekst.splitlines():
        if not linia.startswith("#"):
            break
        naglowek.append(linia)
    opis = [
        "#",
        "# Sekcja `licznik_v3` też nie pochodzi od właściciela: ustawienia ByteTracka i minimalną długość toru dla",
        "# trzech liczników torów dobrał api/api/ai/detektor_dok/evals/c4_licznik_v3.py na 40 klipach walidacyjnych",
        "# pod sumę MAE palet i kartonów (docs/c4_licznik_v3.md). Skrypt nadpisuje tylko tę sekcję; czeka na decyzję",
        "# kierownika centrum dystrybucyjnego. Licznik czyta ją przez `licznik.ustawienia_strojone(...)`.",
    ]
    if opis[1] not in naglowek:
        naglowek += opis
    dane = yaml.safe_load(tekst) or {}
    dane["licznik_v3"] = {
        licznik: {
            "ustawienia": wyb["ustawienia"],
            "kryterium": "najmniejsza suma MAE palet i kartonów na klip, 40 klipów walidacyjnych",
            "mae_walidacji": {kl: round(v, 4) for kl, v in wyb["mae_walidacji"].items()},
            "podal": f"wyliczone z danych {w['data']} (c4_licznik_v3.py), nie przez właściciela",
            "data": w["data"],
            "zatwierdzil": None,
            "stan": "Niezatwierdzone (docs/c4_licznik_v3.md)",
        }
        for licznik, wyb in w["wybor"].items()
    }
    ZALOZENIA.write_text(
        "\n".join(naglowek) + "\n" + yaml.safe_dump(dane, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


# --------------------------------------------------------------------------------------------------------------------
# Ocena (próba na walidacji albo ocena końcowa na teście)
# --------------------------------------------------------------------------------------------------------------------


def przewidywania(klipy: pd.DataFrame, strojenie_w: dict) -> pd.DataFrame:
    """Wszystkie liczniki na każdym klipie (bez prawdy)."""
    ust = {n: Ustawienia(**w["ustawienia"]) for n, w in strojenie_w["wybor"].items()}
    wiersze = []
    for klip in klipy.to_dict(orient="records"):
        ramki, klatek = ramki_klipu(klip["id_klipu"])
        klatki = ramki_klatek(ramki, klatek)
        w = {"id_klipu": klip["id_klipu"], "klatki": klatek, **naiwne(ramki, klatek)}
        for kl in KLASY_LICZONE:
            w[f"{kl}_suma_k"] = w[f"{kl}_suma"] / strojenie_w["k_sumy"][kl]
        policzone = {}
        for n, u in ust.items():
            klucz = tuple(sorted(asdict(replace(u, min_dlugosc_toru=0)).items()))
            if klucz not in policzone:
                policzone[klucz] = licznik_klipu(klip, klatki, u)
            wynik = liczniki_torow(policzone[klucz], u.min_dlugosc_toru)
            for kl in KLASY_LICZONE:
                w[f"{kl}_{n}"] = wynik[f"{kl}_{n}"]
        domyslny = licznik_klipu(klip, klatki, Ustawienia())
        for kl in KLASY_LICZONE:
            w[f"{kl}_linia_z_kierunkiem_domyslna"] = float(domyslny.stan()[kl]["saldo"])
        wiersze.append(w)
        print(f"{klip['id_klipu']}: " + ", ".join(f"{k}={w[k]:g}" for k in w if k.endswith("kierunkiem")), flush=True)
    return pd.DataFrame(wiersze)


def _miary(blad: pd.Series) -> dict:
    return {
        "n": int(len(blad)),
        "mae": float(blad.abs().mean()),
        "dokladnie": float((blad == 0).mean()),
        "blad_do_1": float((blad.abs() <= 1).mean()),
        "sredni_blad_ze_znakiem": float(blad.mean()),
    }


def _bootstrap_roznicy(a: np.ndarray, b: np.ndarray) -> dict:
    rng = np.random.default_rng(ZIARNO)
    los = rng.integers(0, len(a), size=(LOSOWANIA, len(a)))
    roznice = a[los].mean(axis=1) - b[los].mean(axis=1)
    return {
        "wartosc": float(a.mean() - b.mean()),
        "od": float(np.percentile(roznice, 2.5)),
        "do": float(np.percentile(roznice, 97.5)),
    }


def ocena(klipy: pd.DataFrame, przew: pd.DataFrame, strojenie_w: dict) -> dict:
    d = klipy.merge(przew, on="id_klipu", validate="one_to_one")
    for kl in KLASY_LICZONE:
        d[f"{kl}_wpisane"] = d[KOLUMNA_WPISANA[kl]].astype(float)
        d[f"{kl}_dokument"] = d[KOLUMNA_DOKUMENTU[kl]].astype(float)
    miary = []
    for licznik in KOLEJNOSC:
        for kl in KLASY_LICZONE:
            blad = d[f"{kl}_{licznik}"] - d[KOLUMNA_PRAWDY[kl]]
            for pora, maska in (
                ("wszystkie", d.index == d.index),
                ("dzien", d["pora"] == "dzien"),
                ("noc", d["pora"] == "noc"),
            ):
                miary.append({"licznik": licznik, "klasa": kl, "pora": pora, **_miary(blad[maska])})

    def bl(licznik: str) -> np.ndarray:
        return blad_operacji(d, d, licznik).to_numpy(dtype=float)

    s = {}
    r = _bootstrap_roznicy(bl("linia_z_kierunkiem"), bl("linia_z_kierunkiem_domyslna"))
    s["S1"] = {"roznica": r, "obalil": r["wartosc"] >= 0}
    przedzial_walidacji = strojenie_w["wybor"]["linia_z_kierunkiem"]["blad_operacji_walidacji"]
    wynik = float(bl("linia_z_kierunkiem").mean())
    s["S2"] = {"wynik": wynik, "przedzial_walidacji": przedzial_walidacji, "obalil": wynik > przedzial_walidacji["do"]}
    r = _bootstrap_roznicy(bl("linia_z_kierunkiem"), bl("linia_bez_kierunku"))
    s["S3"] = {"roznica": r, "obalil": r["wartosc"] >= 0}
    r = _bootstrap_roznicy(bl("linia_z_kierunkiem"), bl("unikalne_id"))
    s["S4"] = {"roznica": r, "obalil": r["wartosc"] >= 0}
    s["S5"] = {}
    for kl in KLASY_LICZONE:
        a = (d[f"{kl}_linia_z_kierunkiem"] - d[KOLUMNA_PRAWDY[kl]]).abs().to_numpy(dtype=float)
        b = (d[f"{kl}_wpisane"] - d[KOLUMNA_PRAWDY[kl]]).abs().to_numpy(dtype=float)
        r = _bootstrap_roznicy(a, b)
        s["S5"][kl] = {"roznica": r, "obalil": r["wartosc"] > 0}
    noc, dzien = bl("linia_z_kierunkiem")[d["pora"] == "noc"], bl("linia_z_kierunkiem")[d["pora"] == "dzien"]
    rng = np.random.default_rng(ZIARNO)
    roznice = [rng.choice(noc, len(noc)).mean() - rng.choice(dzien, len(dzien)).mean() for _ in range(LOSOWANIA)]
    r = {
        "wartosc": float(noc.mean() - dzien.mean()),
        "od": float(np.percentile(roznice, 2.5)),
        "do": float(np.percentile(roznice, 97.5)),
        "n_noc": int(len(noc)),
        "n_dzien": int(len(dzien)),
    }
    s["S6"] = {"roznica": r, "obalil": r["od"] > 0}
    sporne = d[d["palety_wg_dokumentu"] != d["palety_gt"]]
    blizej = int(
        (
            (sporne["paleta_linia_z_kierunkiem"] - sporne["palety_gt"]).abs()
            < (sporne["palety_wg_dokumentu"] - sporne["palety_gt"]).abs()
        ).sum()
    )
    s["S7"] = {
        "operacje": int(len(sporne)),
        "blizej": blizej,
        "obalil": bool(len(sporne)) and blizej < 0.75 * len(sporne),
    }
    for v in s.values():
        if "obalil" in v:
            v["obalil"] = bool(v["obalil"])
    for v in s["S5"].values():
        v["obalil"] = bool(v["obalil"])

    d["blad_operacji"] = blad_operacji(d, d, "linia_z_kierunkiem")
    d["blad_palet"] = (d["paleta_linia_z_kierunkiem"] - d["palety_gt"]).abs()
    najgorsze = d.sort_values(["blad_operacji", "blad_palet", "id_klipu"], ascending=[False, False, True]).head(5)
    kolumny = [
        "id_klipu",
        "nr_operacji",
        "typ",
        "oswietlenie",
        "pora",
        "klatek",
        "palety_gt",
        "kartony_gt",
        *[f"{kl}_{n}" for n in KOLEJNOSC for kl in KLASY_LICZONE],
        "blad_operacji",
    ]
    return {
        "miary": miary,
        "sprawdziany": s,
        "najgorsze": najgorsze[kolumny].to_dict(orient="records"),
        "operacje": d[kolumny].to_dict(orient="records"),
        "liczba_operacji": int(len(d)),
        "pory": {p: int(n) for p, n in d["pora"].value_counts().items()},
    }


def proba() -> dict:
    strojenie_w = json.loads(WYNIKI_STROJENIA.read_text(encoding="utf-8"))
    klipy = klipy_walidacji()
    w = {
        "data": date.today().isoformat(),
        "zbior": "walidacja (próba kodu, nie ocena)",
        **ocena(klipy, przewidywania(klipy, strojenie_w), strojenie_w),
    }
    WYNIKI_PROBY.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return w


def ocena_koncowa() -> dict:
    if WYNIKI_TESTU.exists():
        raise RuntimeError(f"Ocena końcowa już była ({WYNIKI_TESTU.name}); prawdę testową otwiera się raz")
    strojenie_w = json.loads(WYNIKI_STROJENIA.read_text(encoding="utf-8"))
    testowe = id_klipow_testowych()
    m = metadane()
    klipy_bez_prawdy = m[m["id_klipu"].isin(testowe)].sort_values("id_klipu").reset_index(drop=True)
    przew = przewidywania(klipy_bez_prawdy, strojenie_w)  # wszystkie liczniki policzone przed otwarciem prawdy
    prawda = wideo.prawda_klipow_test_do_oceny_koncowej(ocena_koncowa=True)
    # Zaraz po otwarciu: zapis prawdy i przewidywań (blokuje drugie otwarcie; awarię dalej da się dokończyć z pliku).
    WYNIKI_TESTU.write_text(
        json.dumps(
            {
                "stan": "prawda otwarta, ocena w toku",
                "prawda": prawda.to_dict(orient="records"),
                "przewidywania": przew.to_dict(orient="records"),
            },
            ensure_ascii=False,
            default=str,
        ),
        encoding="utf-8",
    )
    if sorted(prawda["id_klipu"]) != testowe:
        raise ValueError("Klipy w klipy_test_gt różnią się od klipów bez prawdy walidacyjnej")
    klipy = prawda.merge(m, on="id_klipu", validate="one_to_one").sort_values("id_klipu").reset_index(drop=True)
    w = {
        "data": date.today().isoformat(),
        "zbior": "test: 160 klipów, klipy_test_gt (otwarte raz)",
        **ocena(klipy, przew, strojenie_w),
    }
    WYNIKI_TESTU.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return w


# --------------------------------------------------------------------------------------------------------------------
# Przyczyny błędów na teście (po ocenie końcowej; prawda z pliku wyników, bez ponownego otwierania klipy_test_gt)
# --------------------------------------------------------------------------------------------------------------------

WYNIKI_PRZYCZYN = KATALOG / "wyniki_c4_licznik_v3_przyczyny.json"
ODLEGLOSC_ZA_LINIA = 100.0  # px klipu: tor zaczęty najwyżej tyle za linią, po stronie docelowej operacji
# Ilustracje do raportu: klatki wybrane po obejrzeniu nagrań 5 najgorszych operacji (opis w docs/c4_licznik_v3.md).
ILUSTRACJE = {
    "KL-075": (300, 421, 8, "4x4", "dwie palety piętrowo na jednym wózku (PZ, dzień)"),
    "KL-065": (661, 740, 8, "4x3", "palety piętrowo nocą, jedna ramka na stos (PZ, noc)"),
    "KL-181": (836, 875, 4, "3x4", "gęsto ułożone kartony na wózku platformowym (PZ, noc)"),
    "KL-041": (700, 879, 20, "3x3", "dwa wózki obok siebie i ruch w poprzek progu (PZ, dzień)"),
}
KATALOG_WIDEO_ROBOCZE = KATALOG_GLOWNY / "data_work" / "licznik_v3" / "wideo"
KATALOG_ILUSTRACJI = KATALOG_GLOWNY / "docs" / "img"


def tory_zaczete_za_linia(licznik: Licznik, min_dl: int) -> dict[str, int]:
    """Długie tory bez przejazdu, które zaczynają się tuż za linią po stronie docelowej (PZ hala, WZ naczepa)."""
    linia, kierunek = licznik.linia, 1 if licznik.typ == "PZ" else -1
    a, b = np.array([linia.x1, linia.y1]), np.array([linia.x2, linia.y2])
    wynik = {}
    for kl, tory in licznik.tory.items():
        n = 0
        for t in tory.values():
            if t.dlugosc() < min_dl or t.przekroczenia:
                continue
            p = np.array(t.punkty[0])
            u = float((p - a) @ (b - a) / ((b - a) @ (b - a)))
            odl = kierunek * linia.strona(p)
            n += int(0.0 <= u <= 1.0 and 0.0 < odl <= ODLEGLOSC_ZA_LINIA)
        wynik[kl] = n
    return wynik


def przyczyny() -> dict:
    test = json.loads(WYNIKI_TESTU.read_text(encoding="utf-8"))
    if "operacje" not in test:
        raise RuntimeError("Brak zakończonej oceny końcowej")
    ust = Ustawienia(
        **json.loads(WYNIKI_STROJENIA.read_text(encoding="utf-8"))["wybor"]["linia_z_kierunkiem"]["ustawienia"]
    )
    meta = metadane().set_index("id_klipu")
    wiersze = []
    for op in test["operacje"]:
        klip = {**meta.loc[op["id_klipu"]].to_dict(), "id_klipu": op["id_klipu"]}
        licznik = licznik_klipu(klip, ramki_klatek(*ramki_klipu(op["id_klipu"])), ust)
        za = tory_zaczete_za_linia(licznik, ust.min_dlugosc_toru)
        for kl in KLASY_LICZONE:
            wiersze.append(
                {
                    "id_klipu": op["id_klipu"],
                    "typ": op["typ"],
                    "pora": op["pora"],
                    "klasa": kl,
                    "blad": op[f"{kl}_linia_z_kierunkiem"] - op[KOLUMNA_PRAWDY[kl]],
                    "zaczete_za_linia": za[kl],
                }
            )
    d = pd.DataFrame(wiersze)
    d["grupa"] = np.select([d["blad"] < 0, d["blad"] > 0], ["zaniżone", "zawyżone"], "dokładne")
    podsumowanie = (
        d.groupby(["klasa", "grupa"])
        .agg(
            operacje=("blad", "size"),
            suma_bledu=("blad", "sum"),
            tory_za_linia=("zaczete_za_linia", "sum"),
            operacje_z_torem_za_linia=("zaczete_za_linia", lambda x: int((x > 0).sum())),
        )
        .reset_index()
    )
    wg_typu = (
        d.groupby(["klasa", "typ", "pora"])
        .agg(
            operacje=("blad", "size"),
            z_bledem=("blad", lambda x: int((x != 0).sum())),
            zanizone=("blad", lambda x: int((x < 0).sum())),
            mae=("blad", lambda x: float(x.abs().mean())),
        )
        .reset_index()
    )
    w = {
        "data": date.today().isoformat(),
        "odleglosc_za_linia_px": ODLEGLOSC_ZA_LINIA,
        "podsumowanie": podsumowanie.to_dict(orient="records"),
        "wg_typu": wg_typu.to_dict(orient="records"),
    }
    WYNIKI_PRZYCZYN.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    return w


def ilustracje() -> None:
    """Nagrania licznika (ustawienia strojone) i siatki klatek do docs/img/ dla operacji z ILUSTRACJE."""
    import subprocess

    from api.contexts_boundaries.doki_bc.licznik import policz_klip, wczytaj_detektor

    ust = Ustawienia(
        **json.loads(WYNIKI_STROJENIA.read_text(encoding="utf-8"))["wybor"]["linia_z_kierunkiem"]["ustawienia"]
    )
    detektor = wczytaj_detektor(WERSJA_DETEKTORA)
    KATALOG_ILUSTRACJI.mkdir(parents=True, exist_ok=True)
    for klip, (od, do, co, siatka_, _) in ILUSTRACJE.items():
        nagranie = KATALOG_WIDEO_ROBOCZE / f"{klip}.mp4"
        if not nagranie.exists():
            policz_klip(detektor, klip, ust, wideo_wyjscie=nagranie)
        filtr = f"select='between(n\\,{od}\\,{do})*not(mod(n-{od}\\,{co}))',scale=400:-1,tile={siatka_}"
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-i",
                str(nagranie),
                "-vf",
                filtr,
                "-frames:v",
                "1",
                "-vsync",
                "0",
                "-q:v",
                "4",
                str(KATALOG_ILUSTRACJI / f"c4_licznik_v3_{klip}.jpg"),
            ],
            check=True,
        )


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _l(x, miejsca: int = 2) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _p(x) -> str:
    return _l(100 * x, 1) + "%"


def _tabela(wiersze: list[dict]) -> str:
    if not wiersze:
        return "(brak)"
    kol = list(wiersze[0])
    return "\n".join(
        [
            "| " + " | ".join(kol) + " |",
            "|" + "---|" * len(kol),
            *("| " + " | ".join(str(w[k]) for k in kol) + " |" for w in wiersze),
        ]
    )


def _przedzial(r: dict) -> str:
    return f"{_l(r['wartosc'], 3)} (od {_l(r['od'], 3)} do {_l(r['do'], 3)})"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def tabele_oceny(w: dict, tytul: str) -> list[str]:
    cz = [f"\n## {tytul}: miary na operację ({w['liczba_operacji']} operacji; {w['pory']})\n"]
    for pora in ("wszystkie", "dzien", "noc"):
        cz.append(f"\n### {pora}\n")
        wiersze = []
        for licznik in KOLEJNOSC:
            r = {"Licznik": NAZWY[licznik]}
            for kl in KLASY_LICZONE:
                m = next(x for x in w["miary"] if x["licznik"] == licznik and x["klasa"] == kl and x["pora"] == pora)
                r[f"{kl}: MAE"] = _l(m["mae"], 3)
                r[f"{kl}: dokładnie"] = _p(m["dokladnie"])
                r[f"{kl}: błąd ≤ 1"] = _p(m["blad_do_1"])
                r[f"{kl}: błąd ze znakiem"] = _l(m["sredni_blad_ze_znakiem"], 3)
            r["n"] = m["n"]
            wiersze.append(r)
        cz.append(_tabela(wiersze))
    s = w["sprawdziany"]
    cz.append(f"\n## {tytul}: sprawdziany\n")
    cz.append(
        _tabela(
            [
                {
                    "Sprawdzian": "S1",
                    "Wynik": "błąd operacji v3b strojony − domyślny: " + _przedzial(s["S1"]["roznica"]),
                    "Próg obalenia": "≥ 0",
                    "Werdykt": _werdykt(s["S1"]["obalil"]),
                },
                {
                    "Sprawdzian": "S2",
                    "Wynik": f"błąd operacji v3b strojony {_l(s['S2']['wynik'])}; walidacja "
                    + _przedzial(s["S2"]["przedzial_walidacji"]),
                    "Próg obalenia": "powyżej górnej granicy walidacji",
                    "Werdykt": _werdykt(s["S2"]["obalil"]),
                },
                {
                    "Sprawdzian": "S3",
                    "Wynik": "z kierunkiem − bez kierunku: " + _przedzial(s["S3"]["roznica"]),
                    "Próg obalenia": "≥ 0",
                    "Werdykt": _werdykt(s["S3"]["obalil"]),
                },
                {
                    "Sprawdzian": "S4",
                    "Wynik": "z kierunkiem − unikalne ID: " + _przedzial(s["S4"]["roznica"]),
                    "Próg obalenia": "≥ 0",
                    "Werdykt": _werdykt(s["S4"]["obalil"]),
                },
                *(
                    {
                        "Sprawdzian": f"S5 {kl}",
                        "Wynik": "MAE v3b − MAE wpisu magazyniera: " + _przedzial(s["S5"][kl]["roznica"]),
                        "Próg obalenia": "> 0",
                        "Werdykt": _werdykt(s["S5"][kl]["obalil"]),
                    }
                    for kl in KLASY_LICZONE
                ),
                {
                    "Sprawdzian": "S6",
                    "Wynik": "błąd operacji noc − dzień: " + _przedzial(s["S6"]["roznica"]),
                    "Próg obalenia": "dolna granica > 0",
                    "Werdykt": _werdykt(s["S6"]["obalil"]),
                },
                {
                    "Sprawdzian": "S7",
                    "Wynik": f"v3b bliżej prawdy niż dokument w {s['S7']['blizej']} z {s['S7']['operacje']}",
                    "Próg obalenia": "mniej niż 3/4",
                    "Werdykt": _werdykt(s["S7"]["obalil"]),
                },
            ]
        )
    )
    cz.append(f"\n## {tytul}: 5 operacji z największym błędem v3b strojonego\n")
    cz.append(
        _tabela(
            [
                {
                    "Klip": r["id_klipu"],
                    "Operacja": r["nr_operacji"],
                    "Typ": r["typ"],
                    "Oświetlenie": r["oswietlenie"],
                    **{
                        f"{nazwa}: prawda / v3b / v3a / wpis / dok.": f"{r[KOLUMNA_PRAWDY[kl]]} / "
                        f"{r[kl + '_linia_z_kierunkiem']:g} / {r[kl + '_unikalne_id']:g} / "
                        f"{r[kl + '_wpisane']:g} / {r[kl + '_dokument']:g}"
                        for kl, nazwa in (("paleta", "Palety"), ("karton", "Kartony"))
                    },
                    "Błąd operacji": f"{r['blad_operacji']:g}",
                }
                for r in w["najgorsze"]
            ]
        )
    )
    return cz


def tabele() -> None:
    cz = ["# Tabele do docs/c4_licznik_v3.md (generuje c4_licznik_v3.py)\n"]
    st = json.loads(WYNIKI_STROJENIA.read_text(encoding="utf-8"))
    cz.append("## Strojenie na 40 klipach walidacyjnych: wybór\n")
    cz.append(
        _tabela(
            [
                {
                    "Licznik": NAZWY[n],
                    "Bufor": w["ustawienia"]["lost_track_buffer"],
                    "Próg nowego toru": _l(w["ustawienia"]["track_activation_threshold"]),
                    "Próg pewnej ramki": _l(w["ustawienia"]["high_conf_det_threshold"]),
                    "Min. IoU": _l(w["ustawienia"]["minimum_iou_threshold"]),
                    "Min. długość toru": w["ustawienia"]["min_dlugosc_toru"],
                    "MAE palety / kartony": f"{_l(w['mae_walidacji']['paleta'], 3)} / "
                    f"{_l(w['mae_walidacji']['karton'], 3)}",
                    "Domyślny ByteTrack, tor ≥ 4: MAE": f"{_l(w['domyslne_bytetrack_dl4']['paleta'], 3)} / "
                    f"{_l(w['domyslne_bytetrack_dl4']['karton'], 3)}",
                    "Ustawień z tą samą najlepszą sumą": f"{w['remisy_najlepszej_sumy']} z {w['ustawien_w_siatce']}",
                    "Błąd operacji (95%)": _przedzial(w["blad_operacji_walidacji"]),
                }
                for n, w in st["wybor"].items()
            ]
        )
    )
    cz.append(
        f"\nk sumy (ramek na obiekt, mediana z walidacji): paleta {_l(st['k_sumy']['paleta'])}, "
        f"karton {_l(st['k_sumy']['karton'])}\n"
    )
    df = pd.DataFrame(st["wszystkie"])
    cz.append("\n## Strojenie: wrażliwość (najlepsza suma MAE przy każdej wartości parametru, linia z kierunkiem)\n")
    lz = df[df["licznik"] == "linia_z_kierunkiem"]
    wiersze = []
    for par in [
        "lost_track_buffer",
        "track_activation_threshold",
        "high_conf_det_threshold",
        "minimum_iou_threshold",
        "min_dl",
    ]:
        for wart, g in lz.groupby(par):
            wiersze.append(
                {
                    "Parametr": par,
                    "Wartość": f"{wart:g}",
                    "Najlepsza suma MAE": _l(g["suma"].min(), 3),
                    "Mediana sumy MAE": _l(g["suma"].median(), 3),
                }
            )
    cz.append(_tabela(wiersze))
    if WYNIKI_PROBY.exists():
        cz += tabele_oceny(json.loads(WYNIKI_PROBY.read_text(encoding="utf-8")), "Próba kodu na walidacji")
    if WYNIKI_TESTU.exists():
        cz += tabele_oceny(json.loads(WYNIKI_TESTU.read_text(encoding="utf-8")), "Ocena końcowa na teście")
    if WYNIKI_PRZYCZYN.exists():
        pr = json.loads(WYNIKI_PRZYCZYN.read_text(encoding="utf-8"))
        cz.append("\n## Przyczyny na teście: błąd v3b strojonego wg typu operacji i pory\n")
        cz.append(
            _tabela(
                [
                    {
                        "Klasa": r["klasa"],
                        "Typ": r["typ"],
                        "Pora": r["pora"],
                        "Operacje": r["operacje"],
                        "Z błędem": r["z_bledem"],
                        "Zaniżone": r["zanizone"],
                        "MAE": _l(r["mae"], 3),
                    }
                    for r in pr["wg_typu"]
                ]
            )
        )
        cz.append(
            f"\n## Przyczyny na teście: tory bez przejazdu zaczęte do {pr['odleglosc_za_linia_px']:g} px za linią\n"
        )
        cz.append(
            _tabela(
                [
                    {
                        "Klasa": r["klasa"],
                        "Operacje v3b": r["grupa"],
                        "Liczba operacji": r["operacje"],
                        "Suma błędu": f"{r['suma_bledu']:g}",
                        "Tory zaczęte za linią": r["tory_za_linia"],
                        "Operacje z takim torem": r["operacje_z_torem_za_linia"],
                    }
                    for r in pr["podsumowanie"]
                ]
            )
        )
    TABELE.write_text("\n".join(cz) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Liczenie palet v3: strojenie na walidacji i ocena końcowa.")
    parser.add_argument("krok", choices=["strojenie", "proba", "ocena-koncowa", "przyczyny", "ilustracje", "tabele"])
    krok = parser.parse_args().krok
    if krok == "strojenie":
        strojenie()
    elif krok == "proba":
        proba()
    elif krok == "ocena-koncowa":
        ocena_koncowa()
    elif krok == "przyczyny":
        przyczyny()
    elif krok == "ilustracje":
        ilustracje()
    tabele()
    print(TABELE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
