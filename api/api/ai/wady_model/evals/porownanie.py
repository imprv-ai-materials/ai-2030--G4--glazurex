"""Wady płytek: ocena wersji na zbiorach testowych i tabela `porownanie.md` obok (CLAUDE.md, zasady 1, 3 i 4).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, wersje z zapisanymi artefaktami):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba         # próba kodu na walidacji
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_A  # ocena wersji, raz
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v1_transfer
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie                 # tabele z pliku wyników

Zbiór testowy otwieramy raz dla każdej wersji (zasada 1). `--zbior` ocenia tylko te wersje z `WERSJE` (albo tylko
wskazane przez `--wersja`), które nie mają jeszcze wyniku na tym zbiorze w `wyniki_porownanie.json`, i niczego nie
stroi. T3 (para wersji) powstaje tylko wtedy, gdy obie wersje pary są oceniane w tym samym uruchomieniu. Tabele
(`porownanie.md` i `tabele_porownanie.md`) powstają z samego pliku wyników, bez ponownego czytania zdjęć i etykiet.
`--proba` przechodzi
całą ocenę na walidacji zamiast testu i zapisuje wyniki w katalogu tymczasowym: tak sprawdzamy kod, zanim dotknie
zbioru testowego. Przy ocenie na zbiorze testowym każda wersja jest oceniana tym samym kodem także na walidacji
(`evals/podzial_walidacji.json`), żeby porównać wynik testu z walidacją (T2). Przewidywania liczymy na CPU, więc ten sam
model daje zawsze te same liczby; przewidywania dla każdego zdjęcia: `predykcje/<wersja>_<zbiór>.csv`.

Miary; klasa zdjęcia to klasa o najwyższym p, bez progu:
- macierz pomyłek 6 × 6, czułość (recall), precyzja i F1 każdej klasy, macro-F1 (średnia F1 sześciu klas, każda klasa
  waży tyle samo), trafność (accuracy, odsetek zdjęć z właściwą klasą);
- recall wad krytycznych: odsetek zdjęć pęknięć i odprysków, które model nazwał dowolną wadą (czyli nie `ok`);
- odsetek do kontrolera: odsetek płytek dobrych (`ok`), które model oznaczył jako wadę, czyli odesłał do kontrolera
  bez potrzeby. Na taśmie dobre płytki to zdecydowana większość (MES: odrzuca się 3,46% płytek, docs/c3_zbiory.md,
  tabela 9b), więc ta liczba wyznacza, jaka część produkcji trafi do kontrolera. Odsetek wszystkich zdjęć testu
  oznaczonych jako wada zależy od sztucznych proporcji klas w zbiorze testowym i podajemy go tylko obok.
Przedziały 95%: bootstrap po zdjęciach (`LOSOWANIA` losowań ze zwracaniem, ziarno `ZIARNO`), percentyle 2,5 i 97,5.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je przed pierwszą oceną na test_A; wyniki walidacji v1
(docs/c3_v1_transfer.md) już wtedy znałem, wyników testu nie.
- T1. Wersja rozpoznaje klasy lepiej niż „zawsze `ok`”. Sprawdzian: macro-F1 na zbiorze testowym. Próg obalenia:
  macro-F1 wersji nie większe niż macro-F1 „zawsze `ok`” + 0,10.
- T2. Walidacja przewiduje wynik testu (test_A pochodzi z tego samego okresu co trening, docs/c3_zbiory.md, tabela 2).
  Sprawdzian: macro-F1 na zbiorze testowym wobec walidacji. Próg obalenia: różnica ponad 0,10 w którąkolwiek stronę.
- T3. Douczenie całej sieci (`v1_transfer`) daje więcej niż sama głowica (`v1_linear_probe`). Sprawdzian: bootstrap par
  (te same losowania zdjęć dla obu wersji). Próg obalenia: w ponad 5% losowań macro-F1 `v1_transfer` nie jest większe
  niż macro-F1 `v1_linear_probe`.
- T4. Wersja wykrywa wady tak samo pod ciepłym światłem (linie 2 i 3) jak pod zimnym (linia 1). Sprawdzian: odsetek
  zdjęć wad nazwanych dowolną wadą w każdym świetle. Próg obalenia: pod ciepłym o ponad 20 punktów procentowych mniej
  (jak W2b w docs/c3_v1_transfer.md).
- T5. Odsetek do kontrolera nie zależy od światła. Sprawdzian: odsetek płytek `ok` oznaczonych jako wada w każdym
  świetle. Próg obalenia: pod zimnym o ponad 10 punktów procentowych więcej niż pod ciepłym (jak W2c).
Gdy zbiór nie ma zdjęć wad (T4) albo zdjęć `ok` (T5) w jednym ze świateł, sprawdzianu nie da się policzyć w obrębie
zbioru i werdykt brzmi „nie dotyczy”. Tak jest na test_B, który ma tylko linie 2 i 3 (docs/c3_zbiory.md, tabela 7a).
Dla takiego zbioru dochodzą dwa sprawdziany, w których odniesieniem jest wynik tej samej wersji na test_A (klucz
`swiatla` w `wyniki_porownanie.json`). Zapisałem je 2026-12-09 przed pierwszą oceną na test_B; wyniki test_A
i walidacji już wtedy znałem, wyników test_B nie (docs/c3_skrot.md):
- T6. Pod ciepłym światłem wersja wykrywa wady tak samo jak pod zimnym. Sprawdzian: odsetek zdjęć wad nazwanych dowolną
  wadą na zbiorze (samo ciepłe światło) wobec odsetka pod zimnym światłem na test_A. Próg obalenia: na zbiorze o ponad
  20 punktów procentowych mniej (jak T4). Test_B ma 300 zdjęć wad spod ciepłego światła, test_A tylko 30, więc T6
  sprawdza T4 na dziesięć razy większej próbie, ale z innego okresu (wrzesień 2026).
- T7. Wynik pod ciepłym światłem nie zależy od okresu zdjęć, czyli test_A przewiduje zbiór późniejszy w tym samym
  świetle. Sprawdzian: odsetek wad nazwanych wadą i odsetek `ok` odesłanych do kontrolera pod ciepłym światłem na
  zbiorze wobec ciepłego światła na test_A. Próg obalenia: wady różnią się o ponad 20 pp albo odesłania o ponad 10 pp
  (w którąkolwiek stronę). Jeśli T6 obali, a T7 nie, spadek bierze się ze światła, a nie z okresu.
Recall wad krytycznych nie ma tu progu odbioru: ta tabela liczy klasę o najwyższym p, bez progu. Od 2026-12-10
`jakosc_bc/zalozenia.yaml` ma wymagania Grzegorza Lisa (recall pęknięć i odprysków ≥ 0,97 przy najwyżej 10% płytek
do kontrolera). Próg P(ok) pod te wymagania wyznacza i sprawdza `c3_prog.py` (docs/c3_prog.md), a nie ten skrypt.
Nowa wersja potrzebuje wpisu w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import json
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from api.adapters.db.polaczenie import polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model.base import KLASY, KRYTYCZNE, NOWE_KLASY, ModelWad
from api.ai.wady_model.dane import metadane_zbioru, wczytaj_podzial
from api.ai.wady_model.versions.v1_linear_probe import model as v1_linear_probe
from api.ai.wady_model.versions.v1_transfer import model as v1_transfer
from api.ai.wady_model.versions.v2_ablacja_1_normalizacja import model as v2_ablacja_1_normalizacja
from api.ai.wady_model.versions.v2_ablacja_2_tlo import model as v2_ablacja_2_tlo
from api.ai.wady_model.versions.v2_ablacja_3_barwa import model as v2_ablacja_3_barwa
from api.ai.wady_model.versions.v2_ablacja_4_balans import model as v2_ablacja_4_balans
from api.ai.wady_model.versions.v2_augmentacja import model as v2_augmentacja
from api.ai.wady_model.versions.v3_aktywne_uczenie import model as v3_aktywne_uczenie
from api.ai.wady_model.versions.v3_al import model as v3_al
from api.ai.wady_model.versions.v3_kontrola_losowa import model as v3_kontrola_losowa
from api.ai.wady_model.versions.v4_onnx import model as v4_onnx

KATALOG = Path(__file__).resolve().parent
ZBIORY_TESTOWE = ("test_A", "test_B", "test_nowa")
LOSOWANIA = 1000
ZIARNO = 2026
PROG_T1 = 0.10
PROG_T2 = 0.10
PROG_T3 = 0.05
PROG_T4_PP = 20.0
PROG_T5_PP = 10.0
PROG_T6_PP = 20.0
PROG_T7_WADY_PP = 20.0
PROG_T7_KONTROLER_PP = 10.0
ZBIOR_ODNIESIENIA = "test_A"
ZIMNE, CIEPLE = "zimne (linia 1)", "ciepłe (linie 2, 3)"
NIE_DOTYCZY = "nie dotyczy"
PARA_T3 = ("v1_transfer", "v1_linear_probe")
CPU = torch.device("cpu")


def _v1_transfer() -> ModelWad:
    return v1_transfer.Model.wczytaj(urzadzenie=CPU)


def _v1_linear_probe() -> ModelWad:
    return v1_linear_probe.Model.wczytaj(urzadzenie=CPU)


def _v2_augmentacja() -> ModelWad:
    return v2_augmentacja.Model.wczytaj(urzadzenie=CPU)


def _wczytanie(modul: ModuleType, ziarno: int = 0) -> Callable[[], ModelWad]:
    """Wczytanie modelu wersji na CPU; `ziarno` > 0: przebieg z `artefakty/ziarno_<n>/` (porównanie ziaren)."""
    if ziarno == 0:
        return lambda: modul.Model.wczytaj(urzadzenie=CPU)
    katalog = modul.KATALOG_ARTEFAKTOW / f"ziarno_{ziarno}"
    return lambda: modul.Model.wczytaj(katalog, katalog / "artefakty.json", urzadzenie=CPU)


# Warianty ablacji v2 (docs/c3_skrot.md, `evals/c3_ablacja.py`) i drugie przebiegi (ziarno 1) v1 i v2. Klucz
# `<wersja>_ziarno_1` to model z `versions/<wersja>/artefakty/ziarno_1/`: oceniany jak wersja, raz na zbiór.
ABLACJA = {
    "v2_ablacja_1_normalizacja": v2_ablacja_1_normalizacja,
    "v2_ablacja_2_tlo": v2_ablacja_2_tlo,
    "v2_ablacja_3_barwa": v2_ablacja_3_barwa,
    "v2_ablacja_4_balans": v2_ablacja_4_balans,
}
# Active learning (docs/c3_aktywne_uczenie.md, `evals/c3_aktywne_uczenie.py`): v3 i kontrola losowa, każda z ziarnem 0
# (wersja) i 1 (`artefakty/ziarno_1/`); modele po ostatniej rundzie pętli z `contexts_boundaries/jakosc_bc/`.
AKTYWNE_UCZENIE = {"v3_aktywne_uczenie": v3_aktywne_uczenie, "v3_kontrola_losowa": v3_kontrola_losowa}
# Nowa klasa naklucie_szkliwa (docs/c3_nowa_wada.md): v3_al z ziarnem 0 i 1, 7 klas (`model.klasy`).
NOWA_KLASA = {"v3_al": v3_al}
# v3_al w ONNX (docs/c3_edge.md): `v4_onnx` to wariant wybrany na walidacji (`v4_onnx.WYBRANY`), drugi wariant pod
# kluczem `v4_onnx_<wariant>`; oba oceniane raz, ONNX Runtime na CPU.
V4_DRUGI = next(w for w in v4_onnx.PLIKI if w != v4_onnx.WYBRANY)
ONNX = {
    "v4_onnx": (f"{v4_onnx.NAZWA} ({v4_onnx.WYBRANY})", lambda: v4_onnx.Model.wczytaj()),
    f"v4_onnx_{V4_DRUGI}": (f"{v4_onnx.NAZWA}, wariant {V4_DRUGI}", lambda: v4_onnx.Model.wczytaj(wariant=V4_DRUGI)),
}

# wersja (katalog z versions/) → (nazwa w porównaniu, wczytanie modelu na CPU)
WERSJE: dict[str, tuple[str, Callable[[], ModelWad]]] = {
    "v1_transfer": (v1_transfer.NAZWA, _v1_transfer),
    "v1_linear_probe": (v1_linear_probe.NAZWA, _v1_linear_probe),
    "v2_augmentacja": (v2_augmentacja.NAZWA, _v2_augmentacja),
    **{k: (m.NAZWA, _wczytanie(m)) for k, m in ABLACJA.items()},
    **{k: (m.NAZWA, _wczytanie(m)) for k, m in AKTYWNE_UCZENIE.items()},
    **{k: (m.NAZWA, _wczytanie(m)) for k, m in NOWA_KLASA.items()},
    **{
        f"{k}_ziarno_1": (f"{m.NAZWA}, ziarno 1", _wczytanie(m, 1))
        for k, m in {
            "v1_transfer": v1_transfer,
            "v2_augmentacja": v2_augmentacja,
            **ABLACJA,
            **AKTYWNE_UCZENIE,
            **NOWA_KLASA,
        }.items()
    },
    **ONNX,
}
ZAWSZE_OK = "zawsze_ok"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _swiatlo(linia: int) -> str:
    return ZIMNE if int(linia) == 1 else CIEPLE


# --------------------------------------------------------------------------------------------------------------------
# Przewidywania i miary
# --------------------------------------------------------------------------------------------------------------------


def przewidywania(model: ModelWad, wiersze: pd.DataFrame, obrazy: list[np.ndarray]) -> pd.DataFrame:
    """Klasa o najwyższym p i p każdej klasy modelu (`model.klasy`: `KLASY` albo `KLASY` z nowymi klasami)."""
    p = model.prawdopodobienstwa(obrazy)
    klasy = tuple(getattr(model, "klasy", KLASY))
    wynik = wiersze[["id_zdjecia", "etykieta", "linia", "id_partii"]].copy()
    wynik["przewidziana"] = [klasy[i] for i in p.argmax(axis=1)]
    for i, klasa in enumerate(klasy):
        wynik[f"p_{klasa}"] = p[:, i].round(6)
    return wynik


def zawsze_ok(wiersze: pd.DataFrame) -> pd.DataFrame:
    return wiersze[["id_zdjecia", "etykieta", "linia", "id_partii"]].assign(przewidziana="ok")


def _odsetek(trafione: int, wszystkie: int) -> dict:
    return {
        "trafione": int(trafione),
        "zdjecia": int(wszystkie),
        "wartosc": trafione / wszystkie if wszystkie else None,
    }


def miary_glowne(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    """Cztery miary z tabeli porównania (do bootstrapu)."""
    krytyczne, ok = np.isin(y, list(KRYTYCZNE)), y == "ok"
    return {
        "trafnosc": float((y == p).mean()),
        "macro_f1": float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
        "recall_krytycznych": float((p[krytyczne] != "ok").mean()) if krytyczne.any() else float("nan"),
        "odsetek_do_kontrolera": float((p[ok] != "ok").mean()) if ok.any() else float("nan"),
    }


def miary(pred: pd.DataFrame) -> dict:
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    precyzja, czulosc, f1, liczba = precision_recall_fscore_support(y, p, labels=list(KLASY), zero_division=0)
    krytyczne, ok, wady = np.isin(y, list(KRYTYCZNE)), y == "ok", y != "ok"
    swiatla = []
    for swiatlo, maska in [(s, pred["linia"].map(_swiatlo).to_numpy() == s) for s in (ZIMNE, CIEPLE)]:
        swiatla.append(
            {
                "swiatlo": swiatlo,
                "zdjecia": int(maska.sum()),
                "trafnosc": float((y[maska] == p[maska]).mean()) if maska.any() else None,
                "wady_nazwane_wada": _odsetek((p[maska & wady] != "ok").sum(), (maska & wady).sum()),
                "krytyczne_nazwane_wada": _odsetek((p[maska & krytyczne] != "ok").sum(), (maska & krytyczne).sum()),
                "ok_do_kontrolera": _odsetek((p[maska & ok] != "ok").sum(), (maska & ok).sum()),
            }
        )
    return {
        **miary_glowne(y, p),
        "zdjecia": len(y),
        "recall_krytycznych_liczby": _odsetek((p[krytyczne] != "ok").sum(), krytyczne.sum()),
        "odsetek_do_kontrolera_liczby": _odsetek((p[ok] != "ok").sum(), ok.sum()),
        "oznaczone_jako_wada_wszystkie": _odsetek((p != "ok").sum(), len(p)),
        "klasy": [
            {"klasa": k, "zdjecia": int(n), "czulosc": float(cz), "precyzja": float(pr), "f1": float(f)}
            for k, pr, cz, f, n in zip(KLASY, precyzja, czulosc, f1, liczba)
        ],
        "macierz_pomylek": confusion_matrix(y, p, labels=list(KLASY)).tolist(),
        "swiatla": swiatla,
    } | miary_nowych_klas(y, p)


def miary_nowych_klas(y: np.ndarray, p: np.ndarray) -> dict:
    """Klasy z `NOWE_KLASY` obecne w etykietach albo przewidywaniach: czułość, precyzja, F1, nazwane wadą, liczba
    przewidywań, i macierz pomyłek z tymi klasami. Macro-F1 i pozostałe miary zostają liczone na sześciu `KLASY`."""
    nowe = [k for k in NOWE_KLASY if (y == k).any() or (p == k).any()]
    if not nowe:
        return {}
    etykiety = [*KLASY, *nowe]
    precyzja, czulosc, f1, liczba = precision_recall_fscore_support(y, p, labels=etykiety, zero_division=0)
    return {
        "nowe_klasy": [
            {
                "klasa": k,
                "zdjecia": int(liczba[i]),
                "czulosc": float(czulosc[i]),
                "precyzja": float(precyzja[i]),
                "f1": float(f1[i]),
                "nazwane_wada": _odsetek((p[y == k] != "ok").sum(), (y == k).sum()),
                "przewidziane": int((p == k).sum()),
                "przewidziane_przy_ok": _odsetek((p[y == "ok"] == k).sum(), (y == "ok").sum()),
            }
            for i, k in enumerate(etykiety)
            if k in nowe
        ],
        "macierz_pomylek_pelna": {"etykiety": etykiety, "macierz": confusion_matrix(y, p, labels=etykiety).tolist()},
    }


def losowania(n: int, ziarno: int = ZIARNO, ile: int = LOSOWANIA) -> np.ndarray:
    return np.random.default_rng(ziarno).integers(0, n, size=(ile, n))


def przedzialy(pred: pd.DataFrame, indeksy: np.ndarray) -> dict[str, list[float]]:
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    probki = pd.DataFrame([miary_glowne(y[i], p[i]) for i in indeksy])
    return {k: [float(probki[k].quantile(0.025)), float(probki[k].quantile(0.975))] for k in probki.columns}


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def _roznica_pp(a: dict, b: dict) -> float | None:
    """a − b w punktach procentowych dla dwóch wyników `_odsetek`; None, gdy któregoś nie da się policzyć."""
    if a["wartosc"] is None or b["wartosc"] is None:
        return None
    return 100 * (a["wartosc"] - b["wartosc"])


def _sprawdzian_roznicy(roznica: float | None, prog: float, powod_braku: str) -> dict:
    if roznica is None:
        return {"roznica_pp": None, "werdykt": NIE_DOTYCZY, "powod": powod_braku}
    return {"roznica_pp": roznica, "werdykt": _werdykt(roznica > prog)}


def sprawdziany_okresu(m: dict, odniesienie: dict) -> dict:
    """T6 i T7: zbiór bez zdjęć wad spod zimnego światła wobec wyniku tej samej wersji na `ZBIOR_ODNIESIENIA`."""
    sw, ref = {s["swiatlo"]: s for s in m["swiatla"]}, {s["swiatlo"]: s for s in odniesienie["swiatla"]}
    if sw[ZIMNE]["wady_nazwane_wada"]["zdjecia"] > 0 or sw[CIEPLE]["wady_nazwane_wada"]["zdjecia"] == 0:
        return {}
    t6 = _roznica_pp(ref[ZIMNE]["wady_nazwane_wada"], sw[CIEPLE]["wady_nazwane_wada"])
    t7_wady = _roznica_pp(sw[CIEPLE]["wady_nazwane_wada"], ref[CIEPLE]["wady_nazwane_wada"])
    t7_kontroler = _roznica_pp(sw[CIEPLE]["ok_do_kontrolera"], ref[CIEPLE]["ok_do_kontrolera"])
    wynik = {
        "T6": {
            "zbior_odniesienia": ZBIOR_ODNIESIENIA,
            "wady_nazwane_wada_zbior_cieple": sw[CIEPLE]["wady_nazwane_wada"],
            "wady_nazwane_wada_odniesienie_zimne": ref[ZIMNE]["wady_nazwane_wada"],
            **_sprawdzian_roznicy(t6, PROG_T6_PP, f"{ZBIOR_ODNIESIENIA} nie ma zdjęć wad spod zimnego światła"),
        }
    }
    if t7_wady is None or t7_kontroler is None:
        wynik["T7"] = {"werdykt": NIE_DOTYCZY, "powod": "brak zdjęć wad albo `ok` spod ciepłego światła"}
    else:
        wynik["T7"] = {
            "zbior_odniesienia": ZBIOR_ODNIESIENIA,
            "wady_nazwane_wada_zbior_cieple": sw[CIEPLE]["wady_nazwane_wada"],
            "wady_nazwane_wada_odniesienie_cieple": ref[CIEPLE]["wady_nazwane_wada"],
            "ok_do_kontrolera_zbior_cieple": sw[CIEPLE]["ok_do_kontrolera"],
            "ok_do_kontrolera_odniesienie_cieple": ref[CIEPLE]["ok_do_kontrolera"],
            "roznica_wady_pp": t7_wady,
            "roznica_kontroler_pp": t7_kontroler,
            "werdykt": _werdykt(abs(t7_wady) > PROG_T7_WADY_PP or abs(t7_kontroler) > PROG_T7_KONTROLER_PP),
        }
    return wynik


def sprawdziany(
    test: dict,
    walidacja: dict,
    pred_test: dict[str, pd.DataFrame],
    indeksy: np.ndarray,
    odniesienie: dict[str, dict] | None = None,
    zbior_nowej_klasy: bool = False,
) -> dict:
    """T1-T5 dla ocenianych wersji; T6 i T7, gdy `odniesienie` (wyniki wersji na `ZBIOR_ODNIESIENIA`) ma wersję.

    Na zbiorze nowej klasy (etykiety z `NOWE_KLASY`, np. test_nowa: tylko `ok` i nakłucia) macro-F1 sześciu `KLASY`
    nic nie mierzy, więc T1, T2, T6 i T7 mają werdykt „nie dotyczy”; nową klasę oceniają sprawdziany z
    `evals/c3_nowa_wada.py`.
    """
    bazowa = test[ZAWSZE_OK]["macro_f1"]
    wynik: dict = {}
    powod = "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
    for wersja in pred_test:
        m, w = test[wersja], walidacja[wersja]
        sw = {s["swiatlo"]: s for s in m["swiatla"]}
        zimne, cieple = sw[ZIMNE], sw[CIEPLE]
        roznica_t4 = _roznica_pp(zimne["wady_nazwane_wada"], cieple["wady_nazwane_wada"])
        roznica_t5 = _roznica_pp(zimne["ok_do_kontrolera"], cieple["ok_do_kontrolera"])
        if zbior_nowej_klasy:
            wynik[wersja] = {
                "T1": {"werdykt": NIE_DOTYCZY, "powod": powod},
                "T2": {"werdykt": NIE_DOTYCZY, "powod": powod},
                "T4": _sprawdzian_roznicy(roznica_t4, PROG_T4_PP, "zbiór nie ma zdjęć wad w obu światłach"),
                "T5": _sprawdzian_roznicy(roznica_t5, PROG_T5_PP, "zbiór nie ma zdjęć `ok` w obu światłach"),
            }
            continue
        wynik[wersja] = {
            "T1": {
                "macro_f1": m["macro_f1"],
                "macro_f1_zawsze_ok": bazowa,
                "werdykt": _werdykt(m["macro_f1"] <= bazowa + PROG_T1),
            },
            "T2": {
                "macro_f1_test": m["macro_f1"],
                "macro_f1_walidacja": w["macro_f1"],
                "roznica": m["macro_f1"] - w["macro_f1"],
                "werdykt": _werdykt(abs(m["macro_f1"] - w["macro_f1"]) > PROG_T2),
            },
            "T4": _sprawdzian_roznicy(roznica_t4, PROG_T4_PP, "zbiór nie ma zdjęć wad w obu światłach"),
            "T5": _sprawdzian_roznicy(roznica_t5, PROG_T5_PP, "zbiór nie ma zdjęć `ok` w obu światłach"),
        }
        if odniesienie and wersja in odniesienie:
            wynik[wersja] |= sprawdziany_okresu(m, odniesienie[wersja])
    a, b = PARA_T3
    if a in pred_test and b in pred_test:
        ya, pa = pred_test[a]["etykieta"].to_numpy(), pred_test[a]["przewidziana"].to_numpy()
        pb = pred_test[b].set_index("id_zdjecia").loc[pred_test[a]["id_zdjecia"], "przewidziana"].to_numpy()
        roznice = np.array(
            [
                f1_score(ya[i], pa[i], labels=list(KLASY), average="macro", zero_division=0)
                - f1_score(ya[i], pb[i], labels=list(KLASY), average="macro", zero_division=0)
                for i in indeksy
            ]
        )
        nie_lepsza = float((roznice <= 0).mean())
        wynik["T3"] = {
            "wersje": [a, b],
            "roznica_macro_f1": test[a]["macro_f1"] - test[b]["macro_f1"],
            "roznica_przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
            "odsetek_losowan_bez_przewagi": nie_lepsza,
            "werdykt": _werdykt(nie_lepsza > PROG_T3),
        }
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Ocena zbioru
# --------------------------------------------------------------------------------------------------------------------


def _wczytaj_wyniki(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8")) if sciezka.exists() else {"zbiory": {}}


def ocen(zbior: str, katalog: Path = KATALOG, proba: bool = False, wersje: list[str] | None = None) -> dict:
    """Ocenia na `zbior` wersje (wszystkie z `WERSJE` albo `wersje`), które nie mają jeszcze na nim wyniku.

    `proba` bierze walidację zamiast testu.
    """
    nieznane_wersje = set(wersje or []) - set(WERSJE)
    if nieznane_wersje:
        raise KeyError(f"Nie znam wersji {sorted(nieznane_wersje)}. Znane: {', '.join(WERSJE)}")
    sciezka = katalog / "wyniki_porownanie.json"
    wyniki = _wczytaj_wyniki(sciezka)
    juz = set(wyniki["zbiory"].get(zbior, {}).get("wersje", {}))
    do_oceny = [w for w in WERSJE if w not in juz and (not wersje or w in wersje)]
    if not do_oceny:
        print(f"Wszystkie wersje mają już wynik na {zbior}; zbioru nie otwieram ponownie.")
        return wyniki

    con = polacz()
    _, walidacja = wczytaj_podzial(con)
    test = walidacja if proba else metadane_zbioru(con, zbior)
    nieznane = set(test["etykieta"]) - set(KLASY) - set(NOWE_KLASY)
    if nieznane:
        raise ValueError(f"Zbiór {zbior} ma klasy spoza KLASY i NOWE_KLASY ({sorted(nieznane)}).")
    zbior_nowej_klasy = bool(set(test["etykieta"]) & set(NOWE_KLASY))
    obrazy_testu = [zdjecia.wczytaj_rgb(s) for s in test["sciezka"]]
    obrazy_walidacji = [zdjecia.wczytaj_rgb(s) for s in walidacja["sciezka"]]
    (katalog / "predykcje").mkdir(parents=True, exist_ok=True)

    pred_test = {}
    wyniki_walidacji = wyniki.setdefault("walidacja", {})
    wyniki_testu = wyniki["zbiory"].setdefault(zbior, {"zdjecia": len(test), "wersje": {}})
    indeksy = losowania(len(test))
    for wersja in do_oceny:
        model = WERSJE[wersja][1]()
        pred_test[wersja] = przewidywania(model, test, obrazy_testu)
        pred_test[wersja].to_csv(katalog / "predykcje" / f"{wersja}_{zbior}.csv", index=False)
        wyniki_testu["wersje"][wersja] = miary(pred_test[wersja]) | {
            "przedzialy_95": przedzialy(pred_test[wersja], indeksy)
        }
        pred_walidacji = przewidywania(model, walidacja, obrazy_walidacji)
        pred_walidacji.to_csv(katalog / "predykcje" / f"{wersja}_walidacja.csv", index=False)
        wyniki_walidacji[wersja] = miary(pred_walidacji)
        print(f"{wersja}: {zbior} macro-F1 {wyniki_testu['wersje'][wersja]['macro_f1']:.3f}", flush=True)
    bazowa = zawsze_ok(test)
    wyniki_testu[ZAWSZE_OK] = miary(bazowa) | {"przedzialy_95": przedzialy(bazowa, indeksy)}
    wyniki_walidacji[ZAWSZE_OK] = miary(zawsze_ok(walidacja))
    odniesienie = None if zbior == ZBIOR_ODNIESIENIA else wyniki["zbiory"].get(ZBIOR_ODNIESIENIA, {}).get("wersje")
    if zbior_nowej_klasy:
        odniesienie = None
    wyniki_testu.setdefault("sprawdziany", {}).update(
        sprawdziany(
            wyniki_testu["wersje"] | {ZAWSZE_OK: wyniki_testu[ZAWSZE_OK]},
            wyniki_walidacji,
            pred_test,
            indeksy,
            odniesienie,
            zbior_nowej_klasy,
        )
    )
    sciezka.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return wyniki


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _l(x, miejsca: int = 3) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (int, np.integer)):
        return f"{int(x):,}".replace(",", " ")
    return f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _proc(x) -> str:
    return "–" if x is None else _l(100 * x, 1) + "%"


def _z_przedzialem(wartosc: float, przedzial: list[float] | None, procent: bool = False) -> str:
    f = _proc if procent else _l
    return f(wartosc) + (f" ({f(przedzial[0])}–{f(przedzial[1])})" if przedzial else "")


def _ulamek(o: dict) -> str:
    return f"{o['trafione']} z {o['zdjecia']} ({_proc(o['wartosc'])})"


def tabela_md(df: pd.DataFrame) -> str:
    wiersze = ["| " + " | ".join(str(w) for w in r) + " |" for r in df.astype(object).to_numpy()]
    return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns), *wiersze])


def _nazwa(wersja: str) -> str:
    return "linia bazowa: zawsze `ok`" if wersja == ZAWSZE_OK else f"{WERSJE[wersja][0]} (`{wersja}`)"


def tabela_porownania(wyniki: dict) -> pd.DataFrame:
    wiersze = []
    for zbior, z in wyniki["zbiory"].items():
        for wersja, m in [*z["wersje"].items(), (ZAWSZE_OK, z[ZAWSZE_OK])]:
            pr = m.get("przedzialy_95", {})
            wiersze.append(
                {
                    "Wersja": _nazwa(wersja),
                    "Zbiór testowy": f"{zbior} ({z['zdjecia']} zdjęć)",
                    "Accuracy": _z_przedzialem(m["trafnosc"], pr.get("trafnosc")),
                    "Macro-F1": _z_przedzialem(m["macro_f1"], pr.get("macro_f1")),
                    "Recall krytycznych": f"{m['recall_krytycznych_liczby']['trafione']} z"
                    f" {m['recall_krytycznych_liczby']['zdjecia']}: "
                    + _z_przedzialem(m["recall_krytycznych"], pr.get("recall_krytycznych"), procent=True),
                    "Odsetek do kontrolera": f"{m['odsetek_do_kontrolera_liczby']['trafione']} z"
                    f" {m['odsetek_do_kontrolera_liczby']['zdjecia']}: "
                    + _z_przedzialem(m["odsetek_do_kontrolera"], pr.get("odsetek_do_kontrolera"), procent=True),
                }
            )
    return pd.DataFrame(wiersze)


def tabele_szczegolowe(wyniki: dict) -> dict[str, pd.DataFrame]:
    tabele: dict[str, pd.DataFrame] = {}
    for zbior, z in wyniki["zbiory"].items():
        wersje = list(z["wersje"])
        tabele[f"{zbior}: klasy (czułość / F1)"] = pd.DataFrame(
            {
                "Klasa": list(KLASY),
                "Zdjęcia": [k["zdjecia"] for k in z["wersje"][wersje[0]]["klasy"]],
                **{f"{w}: czułość": [_l(k["czulosc"]) for k in z["wersje"][w]["klasy"]] for w in wersje},
                **{f"{w}: F1": [_l(k["f1"]) for k in z["wersje"][w]["klasy"]] for w in wersje},
            }
        )
        for w in wersje:
            macierz = pd.DataFrame(z["wersje"][w]["macierz_pomylek"], columns=[f"→ {k}" for k in KLASY])
            macierz.insert(0, "Prawdziwa klasa", list(KLASY))
            tabele[f"{zbior}: macierz pomyłek `{w}` (wiersz: prawdziwa klasa, kolumna: przewidziana)"] = macierz
        wiersze = []
        for w in wersje:
            for s in z["wersje"][w]["swiatla"]:
                wiersze.append(
                    {
                        "Wersja": w,
                        "Światło": s["swiatlo"],
                        "Zdjęcia": s["zdjecia"],
                        "Trafność (6 klas)": _proc(s["trafnosc"]),
                        "Wady nazwane wadą": _ulamek(s["wady_nazwane_wada"]),
                        "Krytyczne nazwane wadą": _ulamek(s["krytyczne_nazwane_wada"]),
                        "Ok do kontrolera": _ulamek(s["ok_do_kontrolera"]),
                    }
                )
        tabele[f"{zbior}: według światła"] = pd.DataFrame(wiersze)
        nowe = [(w, k) for w in wersje for k in z["wersje"][w].get("nowe_klasy", [])]
        if nowe:
            tabele[f"{zbior}: nowe klasy (NOWE_KLASY w base.py)"] = pd.DataFrame(
                [
                    {
                        "Wersja": w,
                        "Klasa": k["klasa"],
                        "Zdjęcia klasy": k["zdjecia"],
                        "Czułość": _l(k["czulosc"]),
                        "Precyzja": _l(k["precyzja"]),
                        "Nazwane wadą": _ulamek(k["nazwane_wada"]) if k["zdjecia"] else "–",
                        "Przewidziane jako ta klasa": k["przewidziane"],
                        "Dobre płytki nazwane tą klasą": _ulamek(k["przewidziane_przy_ok"]),
                    }
                    for w, k in nowe
                ]
            )
        tabele[f"{zbior}: test a walidacja (te same miary, ten sam kod)"] = pd.DataFrame(
            [
                {
                    "Wersja": _nazwa(w),
                    "Zbiór": nazwa_zbioru,
                    "Zdjęcia": m["zdjecia"],
                    "Accuracy": _l(m["trafnosc"]),
                    "Macro-F1": _l(m["macro_f1"]),
                    "Recall krytycznych": _ulamek(m["recall_krytycznych_liczby"]),
                    "Odsetek do kontrolera": _ulamek(m["odsetek_do_kontrolera_liczby"]),
                    "Oznaczone jako wada (wszystkie zdjęcia)": _ulamek(m["oznaczone_jako_wada_wszystkie"]),
                }
                for w in [*wersje, ZAWSZE_OK]
                for nazwa_zbioru, m in [
                    ("walidacja", wyniki["walidacja"][w]),
                    (zbior, z["wersje"][w] if w != ZAWSZE_OK else z[ZAWSZE_OK]),
                ]
            ]
        )
    return tabele


NAGLOWEK = """# Wady płytek: porównanie wersji na zbiorach testowych

Generuje `api/api/ai/wady_model/evals/porownanie.py` z `wyniki_porownanie.json` (nie edytować ręcznie). Każdą wersję
oceniamy na zbiorze testowym raz (CLAUDE.md, zasada 1). Klasa zdjęcia to klasa o najwyższym p, bez progu. W nawiasach
przedział 95% z bootstrapu po zdjęciach (1000 losowań, ziarno 2026).

- **Accuracy**: odsetek zdjęć z właściwą klasą (6 klas).
- **Macro-F1**: średnia F1 sześciu klas; każda klasa waży tyle samo.
- **Recall krytycznych**: ile zdjęć pęknięć i odprysków model nazwał dowolną wadą (nie `ok`).
- **Odsetek do kontrolera**: ile płytek dobrych (`ok`) model oznaczył jako wadę, czyli odesłał do kontrolera bez
  potrzeby. Na taśmie dobre płytki to zdecydowana większość, więc ta liczba wyznacza obciążenie kontrolera.

Accuracy, macro-F1 i recall krytycznych liczymy zawsze na sześciu klasach z instrukcji (`KLASY`), także dla wersji
z nową klasą (`v3_al`). Na test_nowa (linia 3: dobre płytki i nakłucia szkliwa) te miary nic nie mówią; nową klasę
opisują tabele szczegółowe i `docs/c3_nowa_wada.md`.

Raporty: `docs/c3_test_a.md` (v1, test_A), `docs/c3_skrot.md` (v1, test_B), `docs/c3_v2_augmentacja.md` (v2),
`docs/c3_aktywne_uczenie.md` (v3 i kontrola losowa), `docs/c3_nowa_wada.md` (v3_al, test_nowa), `docs/c3_edge.md`
(v4_onnx: v3_al w ONNX fp32 i int8). Wiersze wszystkich produktów: `evals/porownanie.md` w katalogu głównym.
"""


def zapisz_tabele(wyniki: dict, katalog: Path = KATALOG) -> None:
    (katalog / "porownanie.md").write_text(NAGLOWEK + "\n" + tabela_md(tabela_porownania(wyniki)) + "\n", "utf-8")
    tekst = ["# Tabele szczegółowe porównania Wad płytek (generuje api/api/ai/wady_model/evals/porownanie.py)", ""]
    for tytul, df in tabele_szczegolowe(wyniki).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    for zbior, z in wyniki["zbiory"].items():
        tekst += [
            f"### {zbior}: sprawdziany",
            "",
            "```json",
            json.dumps(z["sprawdziany"], ensure_ascii=False, indent=1),
        ]
        tekst += ["```", ""]
    (katalog / "tabele_porownanie.md").write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena wersji Wad płytek na zbiorach testowych.")
    grupa = parser.add_mutually_exclusive_group()
    grupa.add_argument("--zbior", choices=ZBIORY_TESTOWE, help="oceń wersje bez wyniku na tym zbiorze (raz)")
    grupa.add_argument("--proba", action="store_true", help="cała ocena na walidacji, zapis do katalogu tymczasowego")
    parser.add_argument(
        "--wersja",
        action="append",
        choices=list(WERSJE),
        help="oceń tylko tę wersję (można powtórzyć); domyślnie wszystkie",
    )
    argumenty = parser.parse_args()
    if argumenty.proba:
        katalog = Path(tempfile.mkdtemp(prefix="wady_porownanie_proba_"))
        wyniki = ocen("proba_na_walidacji", katalog, proba=True, wersje=argumenty.wersja)
    elif argumenty.zbior:
        katalog = KATALOG
        wyniki = ocen(argumenty.zbior, wersje=argumenty.wersja)
    else:
        katalog = KATALOG
        wyniki = _wczytaj_wyniki(KATALOG / "wyniki_porownanie.json")
    zapisz_tabele(wyniki, katalog)
    print((katalog / "porownanie.md").read_text(encoding="utf-8"))
    print(f"Wyniki i tabele: {katalog}")


if __name__ == "__main__":
    main()
