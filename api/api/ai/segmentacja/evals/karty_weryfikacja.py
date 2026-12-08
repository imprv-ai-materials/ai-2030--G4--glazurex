"""Weryfikacja kart segmentów na losowej próbce członków i poprawka kart (raport docs/c1_weryfikacja.md).

Uruchomienie z katalogu głównego repozytorium (baza i model jak w `ai/segmentacja/karty.py`), w tej kolejności:

    # 1. karty v1: weryfikacja na próbkach i na całych segmentach
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --karty docs/c1_karty_v1.json
    # 2. poprawka kart z wynikiem < 80% (wywołania modelu z informacją zwrotną z próbki 1) -> docs/c1_karty_v2.json
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.karty --popraw \
        api/api/ai/segmentacja/evals/wyniki_weryfikacja_karty_v1.json
    # 3. karty v2: ta sama weryfikacja
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --karty docs/c1_karty_v2.json
    # 4. tabele raportu z obu wyników -> evals/tabele_weryfikacja.md
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --tabele

Reguły z polecenia, zapisane 2026-12-08 przed pierwszym uruchomieniem:
- Próbka: z każdego z 10 segmentów 30 członków losowanych bez zwracania z listy członków segmentu posortowanej po
  `id_czlonka`; generator `numpy.random.default_rng([ziarno, numer segmentu])`. Próbka 1: ziarno `ZIARNO_1`.
- Twierdzenie jest prawdziwe, gdy jego warunek spełnia co najmniej 70% próbki (co najmniej 21 z 30). Członek bez
  wartości w kolumnie warunku liczy się jako niespełniający (wśród 213 916 członków takich nie ma, ale kod to liczy).
- Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń (np. 5 z 6). Karta poniżej 80% dostaje
  poprawkę: nowe wywołanie modelu z wynikami próbki 1 (`karty.popraw_karty`), a potem tę samą weryfikację.
- Oznaczenie: twierdzenie, którego warunek używa kolumny wypełnionej u mniej niż 50% członków. Wypełnienie liczymy
  w źródle kolumny (`ZRODLA_KOLUMN`): dla kolumn z kartoteki w `club_czlonkowie` (cała tabela, obok zbiór 213 916),
  dla cech zakupów w `cechy_segmentacji` dla t0, dla marży w `sprzedaz_transakcje` z okna.

Sprawdziany zapisane przed pierwszym uruchomieniem (próbka 30 członków to mało, a poprawka widzi wyniki próbki 1):
1. Hipoteza: próbka 30 członków daje ten sam werdykt co cały segment. Sprawdzian: werdykt twierdzenia (≥ 70%) na
   próbce 1 wobec werdyktu na wszystkich członkach segmentu, dla kart v1. Obala: werdykty różnią się dla ponad 10%
   twierdzeń.
2. Hipoteza: poprawione karty są prawdziwe nie tylko na próbce, której wyniki model dostał. Sprawdzian: te same reguły
   na próbce 2 (ziarno `ZIARNO_2`, model nie widział jej wyników) i na całym segmencie. Obala: którakolwiek poprawiona
   karta ma poniżej 80% prawdziwych twierdzeń na próbce 2 albo na całym segmencie.
3. Hipoteza: poprawka nie kupuje prawdziwości twierdzeniami, które pasują do wszystkich członków. Sprawdzian: odsetek
   twierdzeń z ilorazem pokrycia ≥ 1,5 (pokrycie w segmencie / pokrycie wśród pozostałych członków, na całej
   populacji, jak sprawdzian 4 w docs/c1_karty.md) w poprawionych kartach przed i po poprawce. Obala: odsetek po
   poprawce niższy niż przed.
4. Hipoteza: poprawione karty nadal spełniają format i zakazy polecenia. Sprawdzian: `karty.kontrola_formatu`
   (z zakazanymi tematami). Obala: którakolwiek poprawiona karta ma problem.
Decyzja o karcie, także tej, która przeszła bez poprawki: „przekazać marketingowi” tylko wtedy, gdy ma co najmniej 80%
prawdziwych twierdzeń na próbce 1, na próbce 2 i na całym segmencie; inaczej „nie przekazywać” z powodem.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.segmentacja import karty
from api.ai.segmentacja.evals.cechy_sprawdziany import pl, tabela_md
from api.ai.segmentacja.evals.karty_sprawdziany import pokrycia

KATALOG = Path(__file__).resolve().parent
TABELE = KATALOG / "tabele_weryfikacja.md"
ZIARNO_1 = 20261208
ZIARNO_2 = 20261209
WIELKOSC_PROBKI = 30
PROG_TWIERDZENIA = 70.0
PROG_KARTY = 80.0
PROG_WYPELNIENIA = 50.0
PROG_ILORAZU = 1.5
PROG_ZGODNOSCI_PROBKI = 10.0

# Skąd pochodzi każda kolumna warunków (tabela.kolumna); kolumna jest tak wypełniona, jak jej najrzadziej wypełnione
# źródło.
_Z_CECH = [k for k in karty.KOLUMNY_WARUNKOW if k in karty._Z_CECH and k not in ("pozyskany_online", "karta_wykonawcy")]
ZRODLA_KOLUMN: dict[str, list[str]] = {k: [f"cechy_segmentacji.{k}"] for k in _Z_CECH} | {
    "pozyskany_online": ["club_czlonkowie.kanal_pozyskania"],
    "karta_wykonawcy": ["club_czlonkowie.typ_karty"],
    "kanal_pozyskania": ["club_czlonkowie.kanal_pozyskania"],
    "udzial_meble": [f"cechy_segmentacji.udzial_{k}" for k in karty.KATEGORIE if k != "meble"],
    "aov_netto_pln": ["cechy_segmentacji.sprzedaz_netto_pln", "cechy_segmentacji.f_transakcje"],
    "udzial_marzy": ["sprzedaz_transakcje.marza_pln", "sprzedaz_transakcje.wartosc_netto"],
}


def plik_wynikow(wersja: str) -> Path:
    return KATALOG / f"wyniki_weryfikacja_{wersja}.json"


# --------------------------------------------------------------------------------------------------------------------
# Wypełnienie kolumn
# --------------------------------------------------------------------------------------------------------------------


def wypelnienie(con, t0) -> dict:
    """Odsetek niepustych wartości: każda kolumna `club_czlonkowie` (cała tabela i zbiór) i każde źródło z
    `ZRODLA_KOLUMN` spoza kartoteki."""
    kolumny = [
        r[0]
        for r in con.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'club_czlonkowie' "
            "ORDER BY ordinal_position"
        ).fetchall()
    ]
    liczby = ", ".join(f'count("{k}")' for k in kolumny)
    wszyscy = con.execute(f"SELECT count(*), {liczby} FROM club_czlonkowie").fetchone()
    liczby_c = ", ".join(f'count(c."{k}")' for k in kolumny)
    zbior = con.execute(
        f"SELECT count(*), {liczby_c} FROM club_czlonkowie c "
        "WHERE c.id_czlonka IN (SELECT id_czlonka FROM cechy_segmentacji WHERE t0 = $t0)",
        {"t0": t0},
    ).fetchone()
    club = {
        k: {
            "wypelnione_pct": 100 * wszyscy[i + 1] / wszyscy[0],
            "wypelnione_pct_zbior": 100 * zbior[i + 1] / zbior[0],
        }
        for i, k in enumerate(kolumny)
    }
    cechy = [z.split(".")[1] for zr in ZRODLA_KOLUMN.values() for z in zr if z.startswith("cechy_segmentacji.")]
    cechy = sorted(set(cechy))
    r = con.execute(
        f"SELECT count(*), {', '.join(f'count({k})' for k in cechy)} FROM cechy_segmentacji WHERE t0 = $t0",
        {"t0": t0},
    ).fetchone()
    inne = {f"cechy_segmentacji.{k}": 100 * r[i + 1] / r[0] for i, k in enumerate(cechy)}
    r = con.execute(
        "SELECT count(*), count(marza_pln), count(wartosc_netto) FROM sprzedaz_transakcje "
        "WHERE data_czas >= CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH "
        "AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY "
        "AND id_czlonka IN (SELECT id_czlonka FROM cechy_segmentacji WHERE t0 = $t0)",
        {"t0": t0},
    ).fetchone()
    inne["sprzedaz_transakcje.marza_pln"] = 100 * r[1] / r[0]
    inne["sprzedaz_transakcje.wartosc_netto"] = 100 * r[2] / r[0]
    zrodla = {f"club_czlonkowie.{k}": v["wypelnione_pct"] for k, v in club.items()} | inne
    kolumny_warunkow = {
        k: {"zrodla": zr, "wypelnione_pct": min(zrodla[z] for z in zr)} for k, zr in ZRODLA_KOLUMN.items()
    }
    return {"club_czlonkowie": club, "zrodla_spoza_kartoteki": inne, "kolumny_warunkow": kolumny_warunkow}


# --------------------------------------------------------------------------------------------------------------------
# Próbki i weryfikacja
# --------------------------------------------------------------------------------------------------------------------


def probka(t: pd.DataFrame, segment: int, ziarno: int, n: int = WIELKOSC_PROBKI) -> list[str]:
    """`n` członków segmentu losowanych bez zwracania; ta sama lista dla tego samego ziarna i segmentu."""
    czlonkowie = sorted(t.index[t["segment"] == segment])
    rng = np.random.default_rng([ziarno, segment])
    return sorted(czlonkowie[i] for i in rng.choice(len(czlonkowie), size=n, replace=False))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% przedział ufności Wilsona dla odsetka k/n, w procentach."""
    p = k / n
    srodek = (p + z * z / (2 * n)) / (1 + z * z / n)
    margines = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return 100 * (srodek - margines), 100 * (srodek + margines)


def wynik_na_probce(t: pd.DataFrame, warunek: str, ids: list[str]) -> dict:
    """Ilu członków próbki spełnia warunek; brak wartości w kolumnie warunku liczy się jako niespełniony."""
    kolumny = sorted({p.kolumna for p in karty.parsuj_warunek(warunek)})
    p = t.loc[ids]
    spelnia = karty.sprawdz_warunek(p, warunek)
    brak = p[kolumny].isna().any(axis=1)
    k, n = int((spelnia & ~brak).sum()), len(ids)
    return {
        "spelnia": k,
        "n": n,
        "brak_danych": int(brak.sum()),
        "pct": 100 * k / n,
        "ci95": list(wilson(k, n)),
        "prawdziwe": 100 * k / n >= PROG_TWIERDZENIA,
    }


def zweryfikuj(plik_kart: dict, t: pd.DataFrame, wyp: dict) -> dict:
    segmenty = [k["segment"] for k in plik_kart["karty"]]
    probki = {
        "probka_1": {s: probka(t, s, ZIARNO_1) for s in segmenty},
        "probka_2": {s: probka(t, s, ZIARNO_2) for s in segmenty},
    }
    wyniki = []
    for k in plik_kart["karty"]:
        s, karta = k["segment"], k["karta"]
        twierdzenia = []
        for tw in karta["twierdzenia"]:
            wpis = dict(tw)
            try:
                kolumny = sorted({p.kolumna for p in karty.parsuj_warunek(tw["warunek"])})
            except ValueError as e:
                wpis |= {"blad": str(e)} | {
                    nazwa: {"prawdziwe": False} for nazwa in ("probka_1", "probka_2", "caly_segment")
                }
                twierdzenia.append(wpis)
                continue
            wpis["kolumny_warunku"] = kolumny
            wpis["wypelnienie_pct"] = {c: wyp["kolumny_warunkow"][c]["wypelnione_pct"] for c in kolumny}
            wpis["oznaczone_rzadka_kolumna"] = any(v < PROG_WYPELNIENIA for v in wpis["wypelnienie_pct"].values())
            for nazwa, ids in probki.items():
                wpis[nazwa] = wynik_na_probce(t, tw["warunek"], ids[s])
            p = pokrycia(t, tw["warunek"], s, segmenty)
            wpis["caly_segment"] = {
                "pct": p["w_segmencie_pct"],
                "poza_segmentem_pct": p["poza_segmentem_pct"],
                "iloraz": p["iloraz"],
                "prawdziwe": p["w_segmencie_pct"] >= PROG_TWIERDZENIA,
            }
            twierdzenia.append(wpis)
        podsumowanie = {}
        for nazwa in ("probka_1", "probka_2", "caly_segment"):
            prawdziwe = sum(tw[nazwa]["prawdziwe"] for tw in twierdzenia)
            pct = 100 * prawdziwe / len(twierdzenia)
            podsumowanie[nazwa] = {"prawdziwe": prawdziwe, "pct": pct, "przechodzi": pct >= PROG_KARTY}
        powody = [
            f"poniżej {pl(PROG_KARTY, 0)}% prawdziwych twierdzeń: {opis}"
            for nazwa, opis in (("probka_1", "próbka 1"), ("probka_2", "próbka 2"), ("caly_segment", "cały segment"))
            if not podsumowanie[nazwa]["przechodzi"]
        ]
        wyniki.append(
            {
                "segment": s,
                "nazwa": karta["nazwa"],
                "zmiana": k.get("zmiana", "pierwsza wersja"),
                "twierdzenia": twierdzenia,
                "podsumowanie": podsumowanie,
                "do_poprawki": not podsumowanie["probka_1"]["przechodzi"],
                "decyzja": "przekazać marketingowi" if not powody else "nie przekazywać",
                "powody": powody,
                "kontrola_formatu": karty.kontrola_formatu(karta),
            }
        )
    wszystkie = [tw for w in wyniki for tw in w["twierdzenia"] if "blad" not in tw]
    zgodne = sum(tw["probka_1"]["prawdziwe"] == tw["caly_segment"]["prawdziwe"] for tw in wszystkie)
    return {
        "plik_kart": plik_kart.get("_sciezka"),
        "wersja_kart": plik_kart["wersja_polecenia"],
        "model": plik_kart["model"],
        "reguly": {
            "wielkosc_probki": WIELKOSC_PROBKI,
            "prog_twierdzenia_pct": PROG_TWIERDZENIA,
            "prog_karty_pct": PROG_KARTY,
            "prog_wypelnienia_pct": PROG_WYPELNIENIA,
            "ziarna": {"probka_1": ZIARNO_1, "probka_2": ZIARNO_2},
            "losowanie": "numpy.random.default_rng([ziarno, segment]).choice(członkowie segmentu po id_czlonka, 30, "
            "replace=False)",
        },
        "probki": {nazwa: {str(s): ids for s, ids in p.items()} for nazwa, p in probki.items()},
        "wypelnienie": wyp,
        "zgodnosc_probka_1_z_calym_segmentem": {
            "twierdzenia": len(wszystkie),
            "zgodne": zgodne,
            "rozne_pct": 100 * (len(wszystkie) - zgodne) / len(wszystkie),
        },
        "karty": wyniki,
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele raportu (obie wersje kart)
# --------------------------------------------------------------------------------------------------------------------


def _wynik(w: dict) -> str:
    return f"{w['spelnia']} z {w['n']} ({pl(w['pct'], 1)}%; 95%: {pl(w['ci95'][0], 0)}-{pl(w['ci95'][1], 0)}%)"


def _tak(x: bool) -> str:
    return "tak" if x else "nie"


def sprawdziany(v1: dict, v2: dict) -> dict:
    """Sprawdziany 1-4 z opisu modułu (v2: wynik weryfikacji kart po poprawce)."""
    zg = v1["zgodnosc_probka_1_z_calym_segmentem"]
    poprawione = [w for w in v2["karty"] if w["zmiana"] == "poprawka"]
    przed = {w["segment"]: w for w in v1["karty"]}

    def wyrozniajace(ws: list[dict]) -> tuple[int, int]:
        tw = [t for w in ws for t in w["twierdzenia"] if "blad" not in t]
        return sum(t["caly_segment"]["iloraz"] >= PROG_ILORAZU for t in tw), len(tw)

    w_przed = wyrozniajace([przed[w["segment"]] for w in poprawione])
    w_po = wyrozniajace(poprawione)
    nie_przeszly = [
        w["segment"]
        for w in poprawione
        if not (w["podsumowanie"]["probka_2"]["przechodzi"] and w["podsumowanie"]["caly_segment"]["przechodzi"])
    ]
    return {
        "1_probka_a_caly_segment": zg | {"obalil": zg["rozne_pct"] > PROG_ZGODNOSCI_PROBKI},
        "2_poprawka_poza_probka_1": {
            "poprawione": [w["segment"] for w in poprawione],
            "nie_przeszly": nie_przeszly,
            "obalil": bool(nie_przeszly),
        },
        "3_wyrozniajace": {
            "przed": list(w_przed),
            "po": list(w_po),
            "przed_pct": 100 * w_przed[0] / w_przed[1] if w_przed[1] else 0.0,
            "po_pct": 100 * w_po[0] / w_po[1] if w_po[1] else 0.0,
            "obalil": (w_po[0] / w_po[1] if w_po[1] else 0.0) < (w_przed[0] / w_przed[1] if w_przed[1] else 0.0),
        },
        "4_format": {
            "karty_z_problemem": [w["segment"] for w in poprawione if w["kontrola_formatu"]],
            "obalil": any(w["kontrola_formatu"] for w in poprawione),
        },
    }


def tabele(v1: dict, v2: dict, plik_v2: dict) -> str:
    s = sprawdziany(v1, v2)
    czesci = ["### Tabela 1. Sprawdziany", ""]
    s1, s2, s3, s4 = (s[k] for k in ("1_probka_a_caly_segment", "2_poprawka_poza_probka_1", "3_wyrozniajace",
                                     "4_format"))  # fmt: skip
    seg = ", ".join(f"S{x}" for x in s2["poprawione"]) or "brak"
    czesci.append(
        tabela_md(
            ["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"],
            [
                [1, "Próbka 30 członków daje ten sam werdykt co cały segment", "werdykt twierdzenia (≥ 70%) na "
                 "próbce 1 wobec wszystkich członków segmentu, karty v1", "różne werdykty dla > 10% twierdzeń",
                 f"różne dla {s1['twierdzenia'] - s1['zgodne']} z {s1['twierdzenia']} ({pl(s1['rozne_pct'], 2)}%)",
                 "obalił" if s1["obalil"] else "nie obalił"],
                [2, "Poprawione karty są prawdziwe poza próbką, którą model widział", f"poprawione karty ({seg}) na "
                 "próbce 2 i na całym segmencie", "którakolwiek < 80% prawdziwych twierdzeń",
                 "nie przeszły: " + (", ".join(f"S{x}" for x in s2["nie_przeszly"]) or "żadna"),
                 "obalił" if s2["obalil"] else "nie obalił"],
                [3, "Poprawka nie kupuje prawdziwości twierdzeniami pasującymi do wszystkich", "odsetek twierdzeń "
                 "poprawionych kart z ilorazem ≥ 1,5 (cała populacja) przed i po poprawce", "po < przed",
                 f"przed {s3['przed'][0]} z {s3['przed'][1]} ({pl(s3['przed_pct'], 2)}%), po {s3['po'][0]} z "
                 f"{s3['po'][1]} ({pl(s3['po_pct'], 2)}%)", "obalił" if s3["obalil"] else "nie obalił"],
                [4, "Poprawione karty spełniają format i zakazy polecenia", "`kontrola_formatu` z zakazanymi "
                 "tematami", "którakolwiek karta z problemem",
                 "z problemem: " + (", ".join(f"S{x}" for x in s4["karty_z_problemem"]) or "żadna"),
                 "obalił" if s4["obalil"] else "nie obalił"],
            ],
        )  # fmt: skip
    )
    czesci += ["", "### Tabela 1a. Obie wersje kart w liczbach", ""]
    wiersze = []
    for nazwa, w in (("karty v1", v1), ("karty v2 (po poprawce)", v2)):
        wiersz = [nazwa]
        for n in ("probka_1", "probka_2", "caly_segment"):
            tw = [t for k in w["karty"] for t in k["twierdzenia"]]
            wiersz.append(
                f"{sum(k['podsumowanie'][n]['przechodzi'] for k in w['karty'])} z {len(w['karty'])} kart; "
                f"{sum(t[n]['prawdziwe'] for t in tw)} z {len(tw)} twierdzeń"
            )
        wiersz.append(f"{sum(k['decyzja'] == 'przekazać marketingowi' for k in w['karty'])} z {len(w['karty'])}")
        wiersze.append(wiersz)
    czesci.append(
        tabela_md(
            ["Wersja", "Próbka 1: karty ≥ 80%; twierdzenia ≥ 70%", "Próbka 2", "Cały segment",
             "Decyzja „przekazać marketingowi”"],
            wiersze,
        )  # fmt: skip
    )
    czesci += ["", "### Tabela 2. Karty: wynik weryfikacji i decyzja", ""]
    wiersze = []
    for a, b in zip(v1["karty"], v2["karty"]):
        wiersze.append(
            [
                f"S{a['segment']}",
                a["nazwa"],
                f"{a['podsumowanie']['probka_1']['prawdziwe']} z {len(a['twierdzenia'])} "
                f"({pl(a['podsumowanie']['probka_1']['pct'], 1)}%)",
                "tak" if a["do_poprawki"] else "nie",
                b["nazwa"] if b["zmiana"] == "poprawka" else "–",
                *(
                    f"{b['podsumowanie'][n]['prawdziwe']} z {len(b['twierdzenia'])} "
                    f"({pl(b['podsumowanie'][n]['pct'], 1)}%)"
                    for n in ("probka_1", "probka_2", "caly_segment")
                ),
                b["decyzja"] + (f" ({'; '.join(b['powody'])})" if b["powody"] else ""),
            ]
        )
    czesci.append(
        tabela_md(
            ["Segment", "Karta v1", "v1: prawdziwe, próbka 1", "Poprawka", "Karta po poprawce",
             "Końcowa: próbka 1", "Końcowa: próbka 2", "Końcowa: cały segment", "Decyzja"],
            wiersze,
        )  # fmt: skip
    )
    czesci += [
        "",
        "Wersja końcowa to karta v1, gdy przeszła weryfikację na próbce 1, albo karta po poprawce "
        "(`docs/c1_karty_v2.json`).",
        "",
        "### Tabela 3. Twierdzenia kart v1 (karta, twierdzenie, wynik, decyzja)",
        "",
    ]
    czesci += _twierdzenia(v1, "v1")
    poprawione = [w for w in v2["karty"] if w["zmiana"] == "poprawka"]
    czesci += ["### Tabela 4. Twierdzenia kart po poprawce (karta, twierdzenie, wynik, decyzja)", ""]
    if poprawione:
        czesci += _twierdzenia({"karty": poprawione}, "v2")
        czesci += ["### Tabela 5. Informacja zwrotna wysłana do modelu", ""]
        zwrotne = {k["segment"]: k for k in plik_v2["karty"] if k.get("zmiana") == "poprawka"}
        for w in poprawione:
            czesci += [f"**S{w['segment']}**", "", "```text", zwrotne[w["segment"]]["informacja_zwrotna"], "```", ""]
    else:
        czesci += ["Żadna karta nie wymagała poprawki.", ""]
    czesci += ["### Tabela 6. Wypełnienie kolumn `club_czlonkowie`, % niepustych wartości", ""]
    uzywane = {z.split(".")[1] for zr in ZRODLA_KOLUMN.values() for z in zr if z.startswith("club_czlonkowie.")}
    czesci.append(
        tabela_md(
            ["Kolumna", "Wszyscy członkowie (380 000)", "Zbiór segmentacji (213 916)", "W warunkach kart"],
            [
                [f"`{k}`", pl(v["wypelnione_pct"], 2), pl(v["wypelnione_pct_zbior"], 2), _tak(k in uzywane)]
                for k, v in v1["wypelnienie"]["club_czlonkowie"].items()
            ],
        )
    )
    czesci += ["", "### Tabela 7. Wypełnienie kolumn, których używają warunki kart", ""]
    czesci.append(
        tabela_md(
            ["Kolumna warunku", "Źródło", "Wypełnione, %", "Oznaczenie (< 50%)"],
            [
                [f"`{k}`", ", ".join(f"`{z}`" for z in v["zrodla"]), pl(v["wypelnione_pct"], 2),
                 _tak(v["wypelnione_pct"] < PROG_WYPELNIENIA)]
                for k, v in v1["wypelnienie"]["kolumny_warunkow"].items()
            ],
        )  # fmt: skip
    )
    czesci += ["", "### Tabela 8. Obie wersje kart na sprawdzianach z docs/c1_karty.md (cała populacja)", ""]
    czesci.append(tabela_sprawdzianow_c1())
    return "\n".join(czesci) + "\n"


def tabela_sprawdzianow_c1() -> str:
    """Wyniki `karty_sprawdziany.py` dla kart v1 i v2 (pliki evals/wyniki_karty_v1.json i wyniki_karty_v2.json)."""
    wiersze = []
    for wersja in ("v1", "v2"):
        w = json.loads((KATALOG / f"wyniki_karty_{wersja}.json").read_text(encoding="utf-8"))
        s, m = w["sprawdziany"], w["metryka"]
        wiersze.append(
            [
                f"karty {wersja}",
                f"{m['twierdzenia'] - s['3_prawdziwe_w_segmencie']['obalone']} z {m['twierdzenia']}",
                f"{m['twierdzenia'] - s['4_wyrozniaja_segment']['obalone']} z {m['twierdzenia']}",
                f"{m['przeszly_3_i_4']} z {m['twierdzenia']} ({pl(m['przeszly_3_i_4_pct'], 2)}%)",
                f"{m['karty_rozpoznane']} z {s['5_rozpoznawalnosc']['karty']}",
                f"{s['6_liczby_ze_zrodla']['liczby_bez_zrodla']} z {s['6_liczby_ze_zrodla']['sprawdzone_liczby']}",
                f"{s['2_zakazane_tematy']['trafienia']}",
            ]
        )
    return tabela_md(
        ["Wersja", "Pokrycie w segmencie ≥ 50% (spr. 3)", "Iloraz ≥ 1,5 (spr. 4)", "Oba (3 i 4)",
         "Karty rozpoznane (spr. 5)", "Liczby bez źródła (spr. 6)", "Zakazane tematy (spr. 2)"],
        wiersze,
    )  # fmt: skip


def _twierdzenia(wynik: dict, wersja: str) -> list[str]:
    czesci = []
    for w in wynik["karty"]:
        pod = w["podsumowanie"]["probka_1"]
        czesci += [
            f"**S{w['segment']}: {w['nazwa']}** ({wersja}): prawdziwe na próbce 1 {pod['prawdziwe']} z "
            f"{len(w['twierdzenia'])} ({pl(pod['pct'], 1)}%), "
            + ("karta przechodzi." if pod["przechodzi"] else "karta poniżej 80%."),
            "",
        ]
        wiersze = []
        for i, tw in enumerate(w["twierdzenia"], start=1):
            if "blad" in tw:
                wiersze.append([i, tw["tresc"], f"`{tw['warunek']}`", "błąd warunku", "–", "–", "nieprawdziwe"])
                continue
            decyzja = "prawdziwe, zostaje" if tw["probka_1"]["prawdziwe"] else (
                "nieprawdziwe, do poprawki" if wersja == "v1" else "nieprawdziwe po poprawce"
            )  # fmt: skip
            if tw["probka_1"]["prawdziwe"] != tw["caly_segment"]["prawdziwe"]:
                decyzja += "; uwaga: na całym segmencie " + ("≥ 70%" if tw["caly_segment"]["prawdziwe"] else "< 70%")
            if tw["oznaczone_rzadka_kolumna"]:
                decyzja += "; kolumna wypełniona < 50%"
            wiersze.append(
                [
                    i,
                    tw["tresc"],
                    f"`{tw['warunek']}`",
                    _wynik(tw["probka_1"]),
                    _wynik(tw["probka_2"]),
                    f"{pl(tw['caly_segment']['pct'], 1)}% (iloraz {pl(tw['caly_segment']['iloraz'], 2)})",
                    decyzja,
                ]
            )
        czesci.append(
            tabela_md(
                ["#", "Twierdzenie", "Warunek", "Wynik: próbka 1", "Próbka 2", "Cały segment", "Decyzja"], wiersze
            )
        )
        czesci.append("")
    return czesci


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--karty", type=Path, help="plik kart do weryfikacji, np. docs/c1_karty_v1.json")
    parser.add_argument("--tabele", action="store_true", help="tabele raportu z wyników kart v1 i v2")
    a = parser.parse_args()
    if a.tabele:
        v1 = json.loads(plik_wynikow("karty_v1").read_text(encoding="utf-8"))
        v2 = json.loads(plik_wynikow("karty_v2").read_text(encoding="utf-8"))
        plik_v2 = json.loads((KATALOG_GLOWNY / "docs" / "c1_karty_v2.json").read_text(encoding="utf-8"))
        TABELE.write_text(tabele(v1, v2, plik_v2), encoding="utf-8")
        print(json.dumps(sprawdziany(v1, v2), ensure_ascii=False))
        return
    plik_kart = json.loads(a.karty.read_text(encoding="utf-8"))
    plik_kart["_sciezka"] = str(a.karty.resolve().relative_to(KATALOG_GLOWNY))
    con = polacz()
    try:
        t = karty.tabela_klientow(con)
        wyp = wypelnienie(con, karty.profil.T0)
    finally:
        con.close()
    wynik = zweryfikuj(plik_kart, t, wyp)
    plik_wynikow(plik_kart["wersja_polecenia"]).write_text(
        json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    for w in wynik["karty"]:
        p = w["podsumowanie"]
        print(
            f"S{w['segment']} {w['nazwa']}: próbka 1 {p['probka_1']['pct']:.1f}%, próbka 2 {p['probka_2']['pct']:.1f}%,"
            f" cały {p['caly_segment']['pct']:.1f}% -> {'do poprawki' if w['do_poprawki'] else 'przechodzi'}"
        )
    print(json.dumps(wynik["zgodnosc_probka_1_z_calym_segmentem"], ensure_ascii=False))


if __name__ == "__main__":
    main()
