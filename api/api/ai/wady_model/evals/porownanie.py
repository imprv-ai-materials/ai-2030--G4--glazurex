"""Wady płytek: ocena wersji na zbiorach testowych i tabela `porownanie.md` obok (CLAUDE.md, zasady 1, 3 i 4).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, wersje z zapisanymi artefaktami):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba         # próba kodu na walidacji
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_A  # ocena wersji, raz
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie                 # tabele z pliku wyników

Zbiór testowy otwieramy raz dla każdej wersji (zasada 1). `--zbior` ocenia tylko te wersje z `WERSJE`, które nie mają
jeszcze wyniku na tym zbiorze w `wyniki_porownanie.json`, i niczego nie stroi. Tabele (`porownanie.md`
i `tabele_porownanie.md`) powstają z samego pliku wyników, bez ponownego czytania zdjęć i etykiet. `--proba` przechodzi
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
Recall wad krytycznych nie ma progu odbioru: do niego potrzebny jest koszt przepuszczonej wady krytycznej i koszt
niepotrzebnego odesłania do kontrolera od kierownika jakości, a `jakosc_bc/zalozenia.yaml` jest pusty. Ocenę „recall
wystarcza” podpisujemy więc „niesprawdzony”.
Nowa wersja potrzebuje wpisu w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix, f1_score, precision_recall_fscore_support

from api.adapters.db.polaczenie import polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model.base import KLASY, KRYTYCZNE, ModelWad
from api.ai.wady_model.dane import metadane_zbioru, wczytaj_podzial
from api.ai.wady_model.versions.v1_linear_probe import model as v1_linear_probe
from api.ai.wady_model.versions.v1_transfer import model as v1_transfer

KATALOG = Path(__file__).resolve().parent
ZBIORY_TESTOWE = ("test_A", "test_B")
LOSOWANIA = 1000
ZIARNO = 2026
PROG_T1 = 0.10
PROG_T2 = 0.10
PROG_T3 = 0.05
PROG_T4_PP = 20.0
PROG_T5_PP = 10.0
PARA_T3 = ("v1_transfer", "v1_linear_probe")
CPU = torch.device("cpu")


def _v1_transfer() -> ModelWad:
    return v1_transfer.Model.wczytaj(urzadzenie=CPU)


def _v1_linear_probe() -> ModelWad:
    return v1_linear_probe.Model.wczytaj(urzadzenie=CPU)


# wersja (katalog z versions/) → (nazwa w porównaniu, wczytanie modelu na CPU)
WERSJE: dict[str, tuple[str, Callable[[], ModelWad]]] = {
    "v1_transfer": (v1_transfer.NAZWA, _v1_transfer),
    "v1_linear_probe": (v1_linear_probe.NAZWA, _v1_linear_probe),
}
ZAWSZE_OK = "zawsze_ok"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _swiatlo(linia: int) -> str:
    return "zimne (linia 1)" if int(linia) == 1 else "ciepłe (linie 2, 3)"


# --------------------------------------------------------------------------------------------------------------------
# Przewidywania i miary
# --------------------------------------------------------------------------------------------------------------------


def przewidywania(model: ModelWad, wiersze: pd.DataFrame, obrazy: list[np.ndarray]) -> pd.DataFrame:
    p = model.prawdopodobienstwa(obrazy)
    wynik = wiersze[["id_zdjecia", "etykieta", "linia", "id_partii"]].copy()
    wynik["przewidziana"] = [KLASY[i] for i in p.argmax(axis=1)]
    for i, klasa in enumerate(KLASY):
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
    for swiatlo, maska in [
        (s, pred["linia"].map(_swiatlo).to_numpy() == s) for s in ("zimne (linia 1)", "ciepłe (linie 2, 3)")
    ]:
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


def sprawdziany(test: dict, walidacja: dict, pred_test: dict[str, pd.DataFrame], indeksy: np.ndarray) -> dict:
    bazowa = test[ZAWSZE_OK]["macro_f1"]
    wynik: dict = {}
    for wersja in pred_test:
        m, w = test[wersja], walidacja[wersja]
        sw = {s["swiatlo"]: s for s in m["swiatla"]}
        zimne, cieple = sw["zimne (linia 1)"], sw["ciepłe (linie 2, 3)"]
        roznica_t4 = 100 * (zimne["wady_nazwane_wada"]["wartosc"] - cieple["wady_nazwane_wada"]["wartosc"])
        roznica_t5 = 100 * (zimne["ok_do_kontrolera"]["wartosc"] - cieple["ok_do_kontrolera"]["wartosc"])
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
            "T4": {"roznica_pp": roznica_t4, "werdykt": _werdykt(roznica_t4 > PROG_T4_PP)},
            "T5": {"roznica_pp": roznica_t5, "werdykt": _werdykt(roznica_t5 > PROG_T5_PP)},
        }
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


def ocen(zbior: str, katalog: Path = KATALOG, proba: bool = False) -> dict:
    """Ocenia na `zbior` wersje, które nie mają jeszcze na nim wyniku; `proba` bierze walidację zamiast testu."""
    sciezka = katalog / "wyniki_porownanie.json"
    wyniki = _wczytaj_wyniki(sciezka)
    juz = set(wyniki["zbiory"].get(zbior, {}).get("wersje", {}))
    do_oceny = [w for w in WERSJE if w not in juz]
    if not do_oceny:
        print(f"Wszystkie wersje mają już wynik na {zbior}; zbioru nie otwieram ponownie.")
        return wyniki

    con = polacz()
    _, walidacja = wczytaj_podzial(con)
    test = walidacja if proba else metadane_zbioru(con, zbior)
    nieznane = set(test["etykieta"]) - set(KLASY)
    if nieznane:
        raise ValueError(f"Zbiór {zbior} ma klasy spoza KLASY ({sorted(nieznane)}); ta ocena ich nie obsługuje.")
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
    wyniki_testu.setdefault("sprawdziany", {}).update(
        sprawdziany(wyniki_testu["wersje"] | {ZAWSZE_OK: wyniki_testu[ZAWSZE_OK]}, wyniki_walidacji, pred_test, indeksy)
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

Raporty: `docs/c3_test_a.md` (test_A). Wiersze wszystkich produktów: `evals/porownanie.md` w katalogu głównym.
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
    argumenty = parser.parse_args()
    if argumenty.proba:
        katalog = Path(tempfile.mkdtemp(prefix="wady_porownanie_proba_"))
        wyniki = ocen("proba_na_walidacji", katalog, proba=True)
    else:
        katalog = KATALOG
        wyniki = ocen(argumenty.zbior) if argumenty.zbior else _wczytaj_wyniki(KATALOG / "wyniki_porownanie.json")
    zapisz_tabele(wyniki, katalog)
    print((katalog / "porownanie.md").read_text(encoding="utf-8"))
    print(f"Wyniki i tabele: {katalog}")


if __name__ == "__main__":
    main()
