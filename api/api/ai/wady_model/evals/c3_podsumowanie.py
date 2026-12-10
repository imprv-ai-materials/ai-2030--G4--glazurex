"""C3: podsumowanie Wad płytek: v1, v2, v3 (active learning) i v3 (losowe 300) na test_A, test_B i test_nowa średnio
z dwóch ziaren; odsetek wad w zdjęciach wybranych do oceny Haliny; koszt dogrania danych (docs/c3_koszt_danych.md).

Uruchomienie z katalogu głównego repozytorium, gdy każdy model jest oceniony raz na każdym zbiorze przez
`porownanie.py --zbior <zbiór> --wersja …` (klucze w `PRZEPISY`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_podsumowanie

Skrypt nie otwiera zdjęć testowych: czyta przewidywania zapisane przy jedynej ocenie każdego modelu
(`predykcje/<klucz>_<zbiór>.csv`), oceny Haliny odczytane z Label Studio (`al_anotacje` w `jakosc_operacje.duckdb`)
i `artefakty.json` wersji.

Przepisy (każdy z ziarnem 0 i 1; jeden trening to jedno losowanie, porównujemy średnie z dwóch ziaren):
- v1 (`v1_transfer`): EfficientNet-B0 bez augmentacji;
- v2 (`v2_augmentacja`): normalizacja kartą szarości, augmentacja, balans linii;
- v3 AL (`v3_aktywne_uczenie`): v2 douczona na 300 zdjęciach puli wybranych po entropii (3 rundy po 100);
- v3 losowe (`v3_kontrola_losowa`): to samo z 300 losowymi zdjęciami puli;
- dla odniesienia v3_al (`v3_al`, nowa klasa nakłucia), tylko tam, gdzie była oceniana (test_B, test_nowa).
Miary: na test_A i test_B macro-F1 sześciu klas, wady nazwane wadą, pęknięcia i odpryski nazwane wadą, dobre płytki do
kontrolera; na test_nowa (30 nakłuć, 30 dobrych płytek z linii 3) macro-F1 nic nie mówi, więc nakłucia nazwane wadą
(dowolną klasą poza `ok`) i dobre płytki do kontrolera. Odsetek wad wśród zdjęć wybranych do oceny: odpowiedzi Haliny
z pięciu klas wad i `inna_wada` wśród wszystkich jej odpowiedzi w zestawie (z `nie_wiem` w mianowniku).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed oceną nowych par model × zbiór (test_A:
v1 i v2 z ziarnem 1, v3 AL i v3 losowe; test_nowa: v1, v2, v3 losowe). Znałem wtedy wszystkie wyniki na test_B,
wyniki v1 i v2 z ziarnem 0 na test_A, wynik v3 AL na test_nowa (0 z 30 nakłuć nazwanych wadą w obu ziarnach) i liczby
odpowiedzi Haliny w każdym przebiegu (docs/c3_aktywne_uczenie.md, tabela 6; docs/c3_nowa_wada.md, tabela 2), więc W1
i W2 sprawdzają znane już liczności, a nie przewidują nowych. Bootstrap: 1000 losowań, ziarno 2026.
- C1. Douczanie na puli z lipca-września nie psuje wyniku na okresie treningu: macro-F1 na test_A, średnio z dwóch
  ziaren, v3 AL i v3 losowe (każde osobno) wobec v2. Próg obalenia: spadek o ponad 0,02.
- C2. Na test_A active learning daje wyższe macro-F1 niż losowe (powtórzenie A1 z docs/c3_aktywne_uczenie.md). Próg jak
  A1: średnia różnica nie większa niż rozrzut ziaren (większa z |AL_0 − AL_1| i |K_0 − K_1|) albo w którejkolwiek parze
  ziaren ponad 5% losowań bootstrapu par ≤ 0.
- C3. Żaden model bez nowej klasy nie zatrzymuje większości nakłuć: na test_nowa v1, v2, v3 AL i v3 losowe nazywają
  wadą mniej niż połowę 30 nakłuć (średnio z dwóch ziaren). Próg obalenia: co najmniej 50% w którejkolwiek wersji.
- Z1. Wynik na test_A nie zależy od ziarna: |ziarno 0 − ziarno 1| macro-F1 każdej wersji. Próg obalenia: ponad 0,05.
- W1. Active learning wybiera do oceny więcej wad niż losowanie: odsetek wad wśród 600 ocen z przebiegów entropii wobec
  600 z przebiegów losowych, jednostronny test Fishera. Próg obalenia: p ≥ 0,05.
- W2. Runda celowana (linia 3 z pojemnika „do decyzji” od 2026-08-01) daje więcej wad niż losowanie z puli: 500 ocen
  wobec 600 losowych, jednostronny test Fishera. Próg obalenia: p ≥ 0,05.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from sklearn.metrics import f1_score

from api.adapters.db.polaczenie import polacz, polacz_jakosc
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY, KRYTYCZNE
from api.ai.wady_model.evals import c3_skrot, porownanie
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md

PROG_C1 = 0.02
PROG_BOOTSTRAP = 0.05
PROG_C3 = 0.5
PROG_Z1 = 0.05
PROG_FISHER = 0.05

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_podsumowanie.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_podsumowanie.md"
ZIARNO = 2026
LOSOWANIA = 1000
ZIARNA = (0, 1)
ZBIORY = ("test_A", "test_B", "test_nowa")
NOWA = "naklucie_szkliwa"
# przepis → (wersja, nazwa)
PRZEPISY = {
    "v1": ("v1_transfer", "v1 (bez augmentacji)"),
    "v2": ("v2_augmentacja", "v2 (karta szarości, augmentacja)"),
    "v3_AL": ("v3_aktywne_uczenie", "v3: active learning, 300 ocen"),
    "v3_losowe": ("v3_kontrola_losowa", "v3: losowe 300 ocen"),
    "v3_al": ("v3_al", "v3_al: v3 AL + nakłucie (dla odniesienia)"),
}
GLOWNE = ("v1", "v2", "v3_AL", "v3_losowe")
# zestawy ocen Haliny: nazwa → przebiegi w al_anotacje
ZESTAWY = {
    "active learning (entropia)": ("entropia_ziarno_0", "entropia_ziarno_1"),
    "losowo z puli": ("losowo_ziarno_0", "losowo_ziarno_1"),
    "runda celowana: linia 3 z pojemnika od 2026-08-01": ("celowane_l3_od_2026-08-01",),
    "kontrola K1: linia 3, lipiec": ("kontrola_l3_lipiec",),
    "kontrola K2: linie 1 i 2 od 2026-08-01": ("kontrola_l12_od_2026-08-01",),
}
WADY = (*KLASY[1:], "inna_wada")


def klucz(przepis: str, ziarno: int) -> str:
    wersja = PRZEPISY[przepis][0]
    return wersja if ziarno == 0 else f"{wersja}_ziarno_{ziarno}"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Modele na zbiorach testowych
# --------------------------------------------------------------------------------------------------------------------


def _pred(k: str, zbior: str) -> pd.DataFrame | None:
    sciezka = KATALOG / "predykcje" / f"{k}_{zbior}.csv"
    return pd.read_csv(sciezka).sort_values("id_zdjecia").reset_index(drop=True) if sciezka.exists() else None


def miary(pred: pd.DataFrame, zbior: str) -> dict:
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    wady, ok = y != "ok", y == "ok"
    wynik = {
        "wady_nazwane_wada": float((p[wady] != "ok").mean()),
        "wady_liczby": [int((p[wady] != "ok").sum()), int(wady.sum())],
        "ok_do_kontrolera": float((p[ok] != "ok").mean()),
        "ok_liczby": [int((p[ok] != "ok").sum()), int(ok.sum())],
    }
    if zbior != "test_nowa":
        krytyczne = np.isin(y, list(KRYTYCZNE))
        wynik |= {
            "macro_f1": float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
            "krytyczne_nazwane_wada": float((p[krytyczne] != "ok").mean()),
            "krytyczne_liczby": [int((p[krytyczne] != "ok").sum()), int(krytyczne.sum())],
        }
    return wynik


def tabela_modeli() -> dict:
    """Miary każdego przepisu na każdym zbiorze: oba ziarna i średnia; brak oceny zapisany jako None."""
    wynik: dict = {}
    for przepis in PRZEPISY:
        wynik[przepis] = {}
        for zbior in ZBIORY:
            pred = {z: _pred(klucz(przepis, z), zbior) for z in ZIARNA}
            if any(p is None for p in pred.values()):
                wynik[przepis][zbior] = None
                continue
            m = {z: miary(pred[z], zbior) for z in ZIARNA}
            srednie = {k: float(np.mean([m[z][k] for z in ZIARNA])) for k in m[0] if not k.endswith("liczby")}
            wynik[przepis][zbior] = {"ziarna": m, "srednio": srednie}
    return wynik


def _bootstrap_macro_f1(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    y, pa, pb = a["etykieta"].to_numpy(), a["przewidziana"].to_numpy(), b["przewidziana"].to_numpy()

    def f(p, i):
        return f1_score(y[i], p[i], labels=list(KLASY), average="macro", zero_division=0)

    roznice = np.array([f(pa, i) - f(pb, i) for i in porownanie.losowania(len(y), ZIARNO, LOSOWANIA)])
    return {
        "roznica": float(f(pa, slice(None)) - f(pb, slice(None))),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def sprawdziany_modeli(t: dict) -> dict:
    s: dict = {}
    a = t["v2"]["test_A"]["srednio"]["macro_f1"]
    spadki = {p: a - t[p]["test_A"]["srednio"]["macro_f1"] for p in ("v3_AL", "v3_losowe")}
    s["C1"] = {"spadek_wobec_v2": spadki, "werdykt": _werdykt(any(v > PROG_C1 for v in spadki.values()))}
    pary = {
        z: _bootstrap_macro_f1(_pred(klucz("v3_AL", z), "test_A"), _pred(klucz("v3_losowe", z), "test_A"))
        for z in ZIARNA
    }
    rozrzut = max(
        abs(t[p]["test_A"]["ziarna"][0]["macro_f1"] - t[p]["test_A"]["ziarna"][1]["macro_f1"])
        for p in ("v3_AL", "v3_losowe")
    )
    srednia = float(np.mean([p["roznica"] for p in pary.values()]))
    s["C2"] = {
        "srednia_roznica": srednia,
        "rozrzut_ziaren": float(rozrzut),
        "pary": pary,
        "werdykt": _werdykt(
            srednia <= rozrzut or any(p["odsetek_losowan_bez_wzrostu"] > PROG_BOOTSTRAP for p in pary.values())
        ),
    }
    nazwane = {p: t[p]["test_nowa"]["srednio"]["wady_nazwane_wada"] for p in GLOWNE}
    s["C3"] = {"nakluc_nazwanych_wada": nazwane, "werdykt": _werdykt(any(v >= PROG_C3 for v in nazwane.values()))}
    roznice_z = {
        p: abs(t[p]["test_A"]["ziarna"][0]["macro_f1"] - t[p]["test_A"]["ziarna"][1]["macro_f1"]) for p in GLOWNE
    }
    s["Z1"] = {"roznica_ziaren": roznice_z, "werdykt": {p: _werdykt(v > PROG_Z1) for p, v in roznice_z.items()}}
    return s


# --------------------------------------------------------------------------------------------------------------------
# Oceny Haliny: odsetek wad i koszt
# --------------------------------------------------------------------------------------------------------------------


def _wilson(k: int, n: int) -> list[float]:
    z = 1.959963984540054
    srodek = (k + z * z / 2) / (n + z * z)
    pol = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return [srodek - pol, srodek + pol]


def oceny_haliny() -> pd.DataFrame:
    con = polacz_jakosc(tylko_odczyt=True)
    if con is None:
        raise FileNotFoundError("Brak jakosc_operacje.duckdb.")
    with con:
        return con.execute("SELECT przebieg, runda, id_zdjecia, werdykt, anotator FROM al_anotacje").df()


def zestawy(o: pd.DataFrame) -> list[dict]:
    wynik = []
    for nazwa, przebiegi in ZESTAWY.items():
        g = o[o["przebieg"].isin(przebiegi)]
        wady = int(g["werdykt"].isin(WADY).sum())
        wynik.append(
            {
                "zestaw": nazwa,
                "przebiegi": list(przebiegi),
                "rundy": int(g[["przebieg", "runda"]].drop_duplicates().shape[0]),
                "oceny": int(len(g)),
                "zdjecia": int(g["id_zdjecia"].nunique()),
                "wady_z_instrukcji": int(g["werdykt"].isin(KLASY[1:]).sum()),
                "inna_wada": int((g["werdykt"] == "inna_wada").sum()),
                "nie_wiem": int((g["werdykt"] == "nie_wiem").sum()),
                "ok": int((g["werdykt"] == "ok").sum()),
                "wady": wady,
                "odsetek_wad": wady / len(g) if len(g) else None,
                "przedzial_95": _wilson(wady, len(g)) if len(g) else None,
                "wg_przebiegu": {
                    p: {
                        "oceny": int((g["przebieg"] == p).sum()),
                        "wady": int(g.loc[g["przebieg"] == p, "werdykt"].isin(WADY).sum()),
                    }
                    for p in przebiegi
                },
            }
        )
    return wynik


def sprawdziany_wyboru(z: list[dict]) -> dict:
    po_nazwie = {r["zestaw"]: r for r in z}
    los = po_nazwie["losowo z puli"]

    def fisher(a: dict) -> float:
        return float(
            fisher_exact(
                [[a["wady"], a["oceny"] - a["wady"]], [los["wady"], los["oceny"] - los["wady"]]], alternative="greater"
            )[1]
        )

    w1 = fisher(po_nazwie["active learning (entropia)"])
    w2 = fisher(po_nazwie["runda celowana: linia 3 z pojemnika od 2026-08-01"])
    return {
        "W1": {"p": w1, "werdykt": _werdykt(w1 >= PROG_FISHER)},
        "W2": {"p": w2, "werdykt": _werdykt(w2 >= PROG_FISHER)},
    }


def koszt(o: pd.DataFrame) -> dict:
    """Ile ocen, rund i zdjęć kosztowało dogranie danych, w tym jeden przebieg active learningu."""
    return {
        "oceny": int(len(o)),
        "rundy": int(o[["przebieg", "runda"]].drop_duplicates().shape[0]),
        "zdjecia": int(o["id_zdjecia"].nunique()),
        "oceniajacy": sorted(o["anotator"].unique().tolist()),
        "jeden_przebieg_active_learningu": {
            "oceny": int((o["przebieg"] == "entropia_ziarno_0").sum()),
            "rundy": int(o.loc[o["przebieg"] == "entropia_ziarno_0", "runda"].nunique()),
        },
    }


def partie_test_nowa_w_douczaniu() -> dict:
    """Zdjęcia z partii test_nowa w douczaniu modeli v3 (pętla wykluczała tylko partie test_B)."""
    con = polacz()
    partie = {r[0] for r in con.execute("SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_nowa'").fetchall()}
    partia = dict(con.execute("SELECT id_zdjecia, id_partii FROM metadane_zdjec WHERE zbior = 'pula'").fetchall())
    wynik = {}
    for przepis in ("v3_AL", "v3_losowe"):
        for z in ZIARNA:
            opis = json.loads(wczytanie.katalog_artefaktow(PRZEPISY[przepis][0], z)[1].read_text(encoding="utf-8"))
            wynik[klucz(przepis, z)] = {
                "zdjecia_puli": len(opis["zdjecia_puli"]),
                "z_partii_test_nowa": sum(partia[i] in partie for i in opis["zdjecia_puli"]),
            }
    return wynik


def analiza() -> dict:
    t = tabela_modeli()
    brak = [f"{klucz(p, z)} {zb}" for p in GLOWNE for zb in ZBIORY for z in ZIARNA if t[p][zb] is None]
    if brak:
        raise FileNotFoundError(f"Brak ocen: {brak}. Najpierw porownanie.py --zbior … --wersja …")
    o = oceny_haliny()
    z = zestawy(o)
    return {
        "modele": t,
        "sprawdziany": sprawdziany_modeli(t) | sprawdziany_wyboru(z),
        "zestawy": z,
        "koszt": koszt(o),
        "partie_test_nowa_w_douczaniu": partie_test_nowa_w_douczaniu(),
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _komorka(t: dict, przepis: str, zbior: str, miara: str, f) -> str:
    w = t[przepis][zbior]
    if w is None or miara not in w["srednio"]:
        return "nie oceniono" if w is None else "–"
    return f"{f(w['srednio'][miara])} ({'; '.join(f(w['ziarna'][str(z)][miara]) for z in ZIARNA)})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t, s = w["modele"], w["sprawdziany"]
    wynik: dict[str, pd.DataFrame] = {}
    wynik["Porównanie średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)"] = pd.DataFrame(
        [
            {
                "Wersja": PRZEPISY[p][1],
                "test_A: macro-F1": _komorka(t, p, "test_A", "macro_f1", _l),
                "test_A: wady nazwane wadą": _komorka(t, p, "test_A", "wady_nazwane_wada", _proc),
                "test_A: dobre do kontrolera": _komorka(t, p, "test_A", "ok_do_kontrolera", _proc),
                "test_B: macro-F1": _komorka(t, p, "test_B", "macro_f1", _l),
                "test_B: wady nazwane wadą": _komorka(t, p, "test_B", "wady_nazwane_wada", _proc),
                "test_B: pęknięcia i odpryski nazwane wadą": _komorka(t, p, "test_B", "krytyczne_nazwane_wada", _proc),
                "test_B: dobre do kontrolera": _komorka(t, p, "test_B", "ok_do_kontrolera", _proc),
                "test_nowa: nakłucia nazwane wadą": _komorka(t, p, "test_nowa", "wady_nazwane_wada", _proc),
                "test_nowa: dobre do kontrolera": _komorka(t, p, "test_nowa", "ok_do_kontrolera", _proc),
            }
            for p in PRZEPISY
        ]
    )
    wynik["test_A: pęknięcia i odpryski nazwane wadą"] = pd.DataFrame(
        [
            {
                "Wersja": PRZEPISY[p][1],
                "Średnio (ziarno 0; ziarno 1)": _komorka(t, p, "test_A", "krytyczne_nazwane_wada", _proc),
            }
            for p in GLOWNE
        ]
    )
    wynik["Sprawdziany"] = pd.DataFrame(
        [
            {
                "#": "C1",
                "Wynik": "spadek macro-F1 na test_A wobec v2: "
                + "; ".join(f"{k} {_l(v)}" for k, v in s["C1"]["spadek_wobec_v2"].items()),
                "Werdykt": s["C1"]["werdykt"],
            },
            {
                "#": "C2",
                "Wynik": f"AL − losowe na test_A: średnio {_l(s['C2']['srednia_roznica'])},"
                + f" rozrzut ziaren {_l(s['C2']['rozrzut_ziaren'])}; "
                + "; ".join(
                    f"ziarno {z}: {_l(p['roznica'])}, {_proc(p['odsetek_losowan_bez_wzrostu'])} losowań ≤ 0"
                    for z, p in s["C2"]["pary"].items()
                ),
                "Werdykt": s["C2"]["werdykt"],
            },
            {
                "#": "C3",
                "Wynik": "nakłucia nazwane wadą: "
                + "; ".join(f"{k} {_proc(v)}" for k, v in s["C3"]["nakluc_nazwanych_wada"].items()),
                "Werdykt": s["C3"]["werdykt"],
            },
            *[
                {
                    "#": f"Z1 {p}",
                    "Wynik": f"różnica macro-F1 ziaren na test_A {_l(v)}",
                    "Werdykt": s["Z1"]["werdykt"][p],
                }
                for p, v in s["Z1"]["roznica_ziaren"].items()
            ],
            {
                "#": "W1",
                "Wynik": f"jednostronny test Fishera, p = {_l(s['W1']['p'], 4)}",
                "Werdykt": s["W1"]["werdykt"],
            },
            {
                "#": "W2",
                "Wynik": f"jednostronny test Fishera, p = {_l(s['W2']['p'], 4)}",
                "Werdykt": s["W2"]["werdykt"],
            },
        ]
    )
    wynik["Odsetek wad wśród zdjęć wybranych do oceny Haliny (oceny odczytane z Label Studio)"] = pd.DataFrame(
        [
            {
                "Zestaw": r["zestaw"],
                "Rundy": r["rundy"],
                "Oceny": r["oceny"],
                "Różne zdjęcia": r["zdjecia"],
                "Wady z instrukcji": r["wady_z_instrukcji"],
                "Inna wada": r["inna_wada"],
                "Nie wiem": r["nie_wiem"],
                "Wady razem": f"{r['wady']} ({_proc(r['odsetek_wad'])};"
                + (f" 95%: {_proc(r['przedzial_95'][0])}–{_proc(r['przedzial_95'][1])})" if r["przedzial_95"] else ")"),
                "Wg przebiegu (wady / oceny)": "; ".join(
                    f"{v['wady']} / {v['oceny']}" for v in r["wg_przebiegu"].values()
                ),
            }
            for r in w["zestawy"]
        ]
    )
    k = w["koszt"]
    wynik["Koszt dogrania danych"] = pd.DataFrame(
        [
            {"Co": "oceny Haliny w Label Studio (wszystkie rundy)", "Liczba": _l(k["oceny"])},
            {"Co": "rundy po 100 zdjęć", "Liczba": _l(k["rundy"])},
            {"Co": "różne ocenione zdjęcia", "Liczba": _l(k["zdjecia"])},
            {
                "Co": "jeden przebieg active learningu: oceny; rundy",
                "Liczba": f"{k['jeden_przebieg_active_learningu']['oceny']};"
                f" {k['jeden_przebieg_active_learningu']['rundy']}",
            },
        ]
    )
    wynik["Zdjęcia z partii test_nowa w douczaniu modeli v3"] = pd.DataFrame(
        [
            {"Model": m, "Zdjęcia puli w douczaniu": v["zdjecia_puli"], "Z partii test_nowa": v["z_partii_test_nowa"]}
            for m, v in w["partie_test_nowa_w_douczaniu"].items()
        ]
    )
    return wynik


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: podsumowanie Wad płytek (generuje api/api/ai/wady_model/evals/c3_podsumowanie.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    wyniki = c3_skrot._na_json(analiza())
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
