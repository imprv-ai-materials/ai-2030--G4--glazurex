"""Sprawdziany i tabele raportu docs/c1_cechy.md: cechy segmentacji, ich rozkłady i macierz korelacji.

Uruchomienie z katalogu głównego repozytorium. W bazie muszą być `konta_techniczne` i `cechy_segmentacji` dla
2026-08-31 i 2026-09-30. Migawkę 2025-09-30 (sprawdzian 7) skrypt liczy tylko w pamięci i nie zapisuje jej w bazie.

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.cechy --t0 2026-08-31 --t0 2026-09-30
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.cechy_sprawdziany

Wynik trafia do `evals/cechy_sprawdziany.json` (wszystkie liczby) i `evals/cechy_tabele.md` (tabele raportu, które ten
kod generuje, więc liczby w raporcie pochodzą z ostatniego uruchomienia). Korelacja to współczynnik Pearsona na
wszystkich członkach tabeli dla danego t0, chyba że sprawdzian mówi inaczej.

Sprawdziany zapisane 2026-12-08 przed pierwszym policzeniem cech i korelacji na danych. Wcześniej znałem tylko strukturę
danych: pozycje sumują się do wartości transakcji, kategoria w pozycjach zgadza się z kartoteką, zwroty bez numeru
transakcji nie dotyczą członków Club, a z docs/c1_rfm.md (sprawdzian 5) wiem, że zwroty zgłasza się do 20 dni
po zakupie.
1. Hipoteza: tabela `cechy_segmentacji` liczy cechy zgodnie z definicją. Sprawdzian: niezależne przeliczenie w pandas
   z surowych tabel (okno filtrowane po dniu, a nie po chwili; udziały kategorii z pozycji złączonych w pandas), członek
   po członku, dla obu t0. Obala: inny zbiór członków albo choć jedna różnica: udział lub stopa ponad 1e-9, logarytm
   ponad 1e-6, kwota ponad 0,01 zł, R, F albo cecha opisowa w ogóle.
2. Hipoteza: log R, log F i log M to logarytmy dokładnie tych R, F i M, na których stały Segmentacje v1 i v2.
   Sprawdzian: porównanie z `rfm.sql` (`policz_rfm`) dla obu t0 po wyłączeniu kont technicznych. Obala: inny zbiór
   członków, choć jedna różnica R, F albo M, albo log różny od ln(1 + x) o więcej niż 1e-12.
3. Hipoteza: wartości mieszczą się w zakresie. Obala choć jedno naruszenie: udział albo stopa poza [0, 1], suma sześciu
   udziałów kategorii ponad 1 + 1e-9, konto techniczne w tabeli, liczba wierszy inna niż liczba członków spoza kont
   technicznych z zakupem w oknie, policzona osobnym zapytaniem.
4. Hipoteza: żadna para z 12 cech grupowania nie niesie prawie tej samej informacji (wtedy k-means liczyłby ją dwa
   razy). Sprawdzian: macierz korelacji, oba t0. Obala: |r| >= 0,7 dla którejkolwiek pary.
5. Hipoteza: 9 nowych cech zachowania nie wynika z R, F i M. Sprawdzian: R² regresji liniowej każdej z nich na log R,
   log F i log M, oba t0. Obala: R² >= 0,5 dla którejkolwiek cechy.
6. Hipoteza: macierz Pearsona nie jest zniekształcona przez długie ogony i nadmiar zer w udziałach. Sprawdzian: macierz
   korelacji rang Spearmana na tych samych danych, oba t0. Obala: |Pearson − Spearman| > 0,2 dla którejkolwiek pary.
7. Hipoteza: zależności między cechami nie są cechą jednej migawki. Sprawdzian: macierz dla 2026-08-31 wobec
   2026-09-30 (okna pokrywają się w 23 z 24 miesięcy, więc to słaby sprawdzian) i dla 2025-09-30 wobec 2026-09-30
   (okna pokrywają się w 12 miesiącach). Obala: różnica w którejkolwiek komórce ponad 0,05 dla miesiąca albo ponad 0,10
   dla roku.
8. Hipoteza (z polecenia): kartoteka mówi, kim klient jest, a nie jak kupuje, więc żadna z 2 cech opisowych nie
   zastępuje cechy zachowania. Sprawdzian: korelacja cechy opisowej (0/1) z każdą z 12 cech grupowania, oba t0.
   Obala: |r| >= 0,7 dla którejkolwiek pary.
Linia bazowa dla korelacji: najwyższe |r| poza przekątną po losowym przemieszaniu każdej cechy osobno, 20 razy.

Sprawdzian dopisany po pierwszym uruchomieniu, gdy sprawdzian 6 obalił (pary z rozjazdem to log F z udziałami i log M
ze stopą zwrotów), więc próg zapisałem, znając już wynik sprawdzianu 6:
9. Hipoteza: rozjazd Pearsona i Spearmana biorą się z dwóch grup: członków z jednym zakupem (udział e-sklepu
   i promocji może być u nich tylko 0 albo 1) i członków, którzy oddali wszystko (stopa zwrotów 1, log M = 0).
   Sprawdzian: obie macierze na członkach z F >= 2 i stopą zwrotów poniżej 1, oba t0. Obala: |Pearson − Spearman| > 0,2
   dla którejkolwiek pary także w tej grupie.
"""

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA, CECHY_OPISOWE, policz_cechy, wczytaj_cechy
from api.ai.segmentacja.rfm import policz_rfm

KATALOG = Path(__file__).resolve().parent
T0_GLOWNE = date(2026, 9, 30)
T0_MIESIAC = date(2026, 8, 31)
T0_ROK = date(2025, 9, 30)
MIESIACE_OKNA = 24
DNI_ZGLASZANIA_ZWROTU = 20

PROG_PARY = 0.7
PROG_R2 = 0.5
PROG_SPEARMAN = 0.2
PROG_MIESIAC = 0.05
PROG_ROK = 0.10
PROG_OPISOWE = 0.7
PERMUTACJE = 20
TOL_UDZIAL = 1e-9
TOL_LOG = 1e-6
TOL_PLN = 0.01 + 1e-9

RFM_LOG = ("log_r_dni", "log_f_transakcje", "log_m_netto_pln")
CECHY_ZACHOWANIA = tuple(c for c in CECHY_GRUPOWANIA if c not in RFM_LOG)
KATEGORIE = ("plytki_standard", "plytki_premium", "ceramika_sanitarna", "armatura", "chemia_kleje", "akcesoria")
ONLINE = ("e-sklep", "kampania_social", "aplikacja")

SKROTY = {
    "log_r_dni": "log R",
    "log_f_transakcje": "log F",
    "log_m_netto_pln": "log M",
    "udzial_esklepu": "e-sklep",
    "udzial_plytki_standard": "pł. std",
    "udzial_plytki_premium": "pł. prem",
    "udzial_ceramika_sanitarna": "ceram.",
    "udzial_armatura": "armat.",
    "udzial_chemia_kleje": "chemia",
    "udzial_akcesoria": "akces.",
    "stopa_zwrotow": "zwroty",
    "udzial_transakcji_z_promocja": "promo",
    "pozyskany_online": "online",
    "karta_wykonawcy": "wykonawca",
}


# --------------------------------------------------------------------------------------------------------------------
# Sprawdzian 1: niezależne przeliczenie w pandas
# --------------------------------------------------------------------------------------------------------------------


def poczatek_okna(t0: date) -> pd.Timestamp:
    return pd.Timestamp(t0) + pd.Timedelta(days=1) - pd.DateOffset(months=MIESIACE_OKNA)


def przelicz_pandas(con, t0: date) -> pd.DataFrame:
    """Te same cechy policzone w pandas z surowych tabel, bez SQL z cechy_segmentacji.sql."""
    t0_ts = pd.Timestamp(t0)
    transakcje = con.execute(
        "SELECT id_transakcji, id_czlonka, kanal, data_czas, wartosc_netto, kod_promocji FROM sprzedaz_transakcje"
    ).df()
    dzien = transakcje["data_czas"].dt.normalize()
    techniczne = set(con.execute("SELECT id_czlonka FROM konta_techniczne").df()["id_czlonka"])
    transakcje = transakcje[
        (dzien >= poczatek_okna(t0)) & (dzien <= t0_ts) & ~transakcje["id_czlonka"].isin(techniczne)
    ].copy()

    zwroty = con.execute("SELECT id_transakcji, data_zgloszenia, wartosc_netto FROM zwroty").df()
    zwroty = zwroty[zwroty["id_transakcji"].notna() & (pd.to_datetime(zwroty["data_zgloszenia"]) <= t0_ts)]
    zwrot_transakcji = zwroty.groupby(zwroty["id_transakcji"].astype("int64"))["wartosc_netto"].sum()
    transakcje["zwrot"] = transakcje["id_transakcji"].map(zwrot_transakcji).fillna(0.0)
    transakcje["esklep"] = np.where(transakcje["kanal"] == "e-sklep", transakcje["wartosc_netto"], 0.0)
    transakcje["promocja"] = transakcje["kod_promocji"].notna().astype(int)

    czlonek = transakcje.groupby("id_czlonka").agg(
        ostatnia=("data_czas", "max"),
        f=("id_transakcji", "size"),
        sprzedaz=("wartosc_netto", "sum"),
        zwroty=("zwrot", "sum"),
        esklep=("esklep", "sum"),
        promocja=("promocja", "sum"),
    )

    pozycje = con.execute("SELECT id_transakcji, kategoria, wartosc_netto FROM sprzedaz_pozycje").df()
    pozycje = pozycje.merge(transakcje[["id_transakcji", "id_czlonka"]], on="id_transakcji")
    kategorie = pozycje.pivot_table(
        index="id_czlonka", columns="kategoria", values="wartosc_netto", aggfunc="sum", fill_value=0.0
    ).reindex(czlonek.index, fill_value=0.0)

    wynik = pd.DataFrame(index=czlonek.index)
    wynik["r_dni"] = (t0_ts - czlonek["ostatnia"].dt.normalize()).dt.days
    wynik["f_transakcje"] = czlonek["f"]
    wynik["m_netto_pln"] = (czlonek["sprzedaz"] - czlonek["zwroty"]).round(2)
    wynik["log_r_dni"] = np.log1p(wynik["r_dni"])
    wynik["log_f_transakcje"] = np.log1p(wynik["f_transakcje"])
    wynik["log_m_netto_pln"] = np.log1p(wynik["m_netto_pln"])
    wynik["udzial_esklepu"] = czlonek["esklep"] / czlonek["sprzedaz"]
    for kategoria in KATEGORIE:
        kolumna = kategorie[kategoria] if kategoria in kategorie.columns else 0.0
        wynik[f"udzial_{kategoria}"] = kolumna / czlonek["sprzedaz"]
    wynik["stopa_zwrotow"] = czlonek["zwroty"] / czlonek["sprzedaz"]
    wynik["udzial_transakcji_z_promocja"] = czlonek["promocja"] / czlonek["f"]
    wynik["sprzedaz_netto_pln"] = czlonek["sprzedaz"].round(2)
    wynik["zwroty_netto_pln"] = czlonek["zwroty"].round(2)

    club = con.execute("SELECT id_czlonka, kanal_pozyskania, typ_karty FROM club_czlonkowie").df()
    club = club.set_index("id_czlonka").reindex(wynik.index)
    wynik["pozyskany_online"] = club["kanal_pozyskania"].isin(ONLINE)
    wynik["karta_wykonawcy"] = club["typ_karty"] == "wykonawca"
    return wynik.sort_index()


def sprawdzian_1(con, t0: date, tabela: pd.DataFrame) -> dict:
    pandas = przelicz_pandas(con, t0)
    wspolni = tabela.index.intersection(pandas.index)
    roznice = {}
    for kolumna in pandas.columns:
        a, b = tabela.loc[wspolni, kolumna], pandas.loc[wspolni, kolumna]
        if kolumna in ("r_dni", "f_transakcje", "pozyskany_online", "karta_wykonawcy"):
            tolerancja, roznica = 0, (a.astype(float) - b.astype(float)).abs()
        else:
            tolerancja = TOL_PLN if kolumna.endswith("_pln") else TOL_LOG if kolumna.startswith("log_") else TOL_UDZIAL
            roznica = (a - b).abs()
        roznice[kolumna] = {"ponad_tolerancje": int((roznica > tolerancja).sum()), "najwieksza": float(roznica.max())}
    ponad = sum(r["ponad_tolerancje"] for r in roznice.values())
    return {
        "czlonkowie_tabela": len(tabela),
        "czlonkowie_pandas": len(pandas),
        "czlonkowie_wspolni": len(wspolni),
        "kolumny": roznice,
        "roznice_razem": ponad,
        "suma_sprzedazy_tabela": round(float(tabela["sprzedaz_netto_pln"].sum()), 2),
        "suma_sprzedazy_pandas": round(float(pandas["sprzedaz_netto_pln"].sum()), 2),
        "obalil": bool(ponad > 0 or len(wspolni) != len(tabela) or len(wspolni) != len(pandas)),
    }


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany 2 i 3: zgodność z rfm.sql i zakresy
# --------------------------------------------------------------------------------------------------------------------


def sprawdzian_2(con, t0: date, tabela: pd.DataFrame) -> dict:
    kolumny = ["t0", "id_czlonka", "r_dni", "f_transakcje", "m_netto_pln"]
    rfm = pd.DataFrame([w[:5] for w in policz_rfm(con, t0)], columns=kolumny).set_index("id_czlonka")
    techniczne = set(con.execute("SELECT id_czlonka FROM konta_techniczne").df()["id_czlonka"])
    rfm = rfm[~rfm.index.isin(techniczne)].sort_index()
    wspolni = tabela.index.intersection(rfm.index)
    t, r = tabela.loc[wspolni], rfm.loc[wspolni]
    wynik = {
        "czlonkowie_rfm_bez_technicznych": len(rfm),
        "czlonkowie_tabela": len(tabela),
        "czlonkowie_wspolni": len(wspolni),
        "techniczne_w_rfm": int(len(set(policz_rfm_id(con, t0)) & techniczne)),
        "rozne_r": int((t["r_dni"] != r["r_dni"]).sum()),
        "rozne_f": int((t["f_transakcje"] != r["f_transakcje"]).sum()),
        "rozne_m": int((t["m_netto_pln"] != r["m_netto_pln"]).sum()),
        "log_najwieksza_roznica": float(
            max(
                (t[f"log_{c}"] - np.log1p(t[c].astype(float))).abs().max()
                for c in ("r_dni", "f_transakcje", "m_netto_pln")
            )
        ),
    }
    wynik["obalil"] = bool(
        len(wspolni) != len(rfm)
        or len(wspolni) != len(tabela)
        or wynik["rozne_r"]
        or wynik["rozne_f"]
        or wynik["rozne_m"]
        or wynik["log_najwieksza_roznica"] > 1e-12
    )
    return wynik


def policz_rfm_id(con, t0: date) -> list[str]:
    return [w[1] for w in policz_rfm(con, t0)]


def sprawdzian_3(con, t0: date, tabela: pd.DataFrame) -> dict:
    udzialy = [c for c in CECHY_ZACHOWANIA]
    suma_kategorii = tabela[[f"udzial_{k}" for k in KATEGORIE]].sum(axis=1)
    poza_zakresem = {c: int(((tabela[c] < 0) | (tabela[c] > 1)).sum()) for c in udzialy}
    osobno = con.execute(
        """
        SELECT count(DISTINCT id_czlonka)
        FROM sprzedaz_transakcje
        WHERE data_czas::DATE BETWEEN (CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH)::DATE AND $t0
          AND id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
        """,
        {"t0": t0},
    ).fetchone()[0]
    techniczne_w_tabeli = con.execute(
        "SELECT count(*) FROM cechy_segmentacji c JOIN konta_techniczne k USING (id_czlonka) WHERE c.t0 = $t0",
        {"t0": t0},
    ).fetchone()[0]
    wynik = {
        "wiersze": len(tabela),
        "czlonkowie_z_zakupem_osobno": int(osobno),
        "poza_zakresem": poza_zakresem,
        "suma_kategorii_max": float(suma_kategorii.max()),
        "suma_kategorii_ponad_1": int((suma_kategorii > 1 + 1e-9).sum()),
        "udzial_mebli_min": float((1 - suma_kategorii).min()),
        "techniczne_w_tabeli": int(techniczne_w_tabeli),
        "braki": int(tabela.isna().sum().sum()),
    }
    wynik["obalil"] = bool(
        sum(poza_zakresem.values())
        or wynik["suma_kategorii_ponad_1"]
        or wynik["techniczne_w_tabeli"]
        or wynik["braki"]
        or wynik["wiersze"] != wynik["czlonkowie_z_zakupem_osobno"]
    )
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Korelacje: sprawdziany 4-8
# --------------------------------------------------------------------------------------------------------------------


def pary(macierz: pd.DataFrame) -> pd.Series:
    """Pary cech nad przekątną: (cecha_a, cecha_b) -> wartość."""
    nazwy = list(macierz.columns)
    return pd.Series(
        {(a, b): float(macierz.loc[a, b]) for i, a in enumerate(nazwy) for b in nazwy[i + 1 :]}, dtype=float
    )


def linia_bazowa_permutacji(x: pd.DataFrame) -> dict:
    najwyzsze = []
    for ziarno in range(PERMUTACJE):
        rng = np.random.default_rng(ziarno)
        przemieszane = pd.DataFrame({c: rng.permutation(x[c].to_numpy()) for c in x.columns})
        najwyzsze.append(float(pary(przemieszane.corr()).abs().max()))
    return {"najwyzsze_abs_r": max(najwyzsze), "najnizsze_z_najwyzszych": min(najwyzsze)}


def r2_na_rfm(x: pd.DataFrame) -> dict[str, float]:
    a = np.column_stack([np.ones(len(x))] + [x[c].to_numpy(dtype=float) for c in RFM_LOG])
    wynik = {}
    for cecha in CECHY_ZACHOWANIA:
        y = x[cecha].to_numpy(dtype=float)
        wsp, *_ = np.linalg.lstsq(a, y, rcond=None)
        reszty = y - a @ wsp
        wynik[cecha] = float(1 - (reszty @ reszty) / ((y - y.mean()) @ (y - y.mean())))
    return wynik


def korelacje(tabela: pd.DataFrame) -> dict:
    x = tabela[list(CECHY_GRUPOWANIA)].astype(float)
    pearson = x.corr()
    spearman = x.corr(method="spearman")
    p, s = pary(pearson), pary(spearman)
    roznica = (s - p).abs()
    opisowe = {
        d: {c: float(np.corrcoef(tabela[d].astype(float), x[c])[0, 1]) for c in CECHY_GRUPOWANIA} for d in CECHY_OPISOWE
    }
    return {
        "pearson": pearson,
        "spearman": spearman,
        "pary_abs_max": float(p.abs().max()),
        "para_max": list(p.abs().idxmax()),
        "pary_ponad_prog": [[a, b, v] for (a, b), v in p.items() if abs(v) >= PROG_PARY],
        "spearman_roznica_max": float(roznica.max()),
        "spearman_abs_max": float(s.abs().max()),
        "spearman_para_abs_max": list(s.abs().idxmax()),
        "spearman_para_max": list(roznica.idxmax()),
        "spearman_ponad_prog": [
            [a, b, p[(a, b)], s[(a, b)]] for (a, b) in roznica.index if roznica[(a, b)] > PROG_SPEARMAN
        ],
        "r2": r2_na_rfm(x),
        "permutacje": linia_bazowa_permutacji(x),
        "opisowe": opisowe,
        "opisowe_abs_max": float(max(abs(v) for d in opisowe.values() for v in d.values())),
    }


def sprawdzian_9(tabela: pd.DataFrame) -> dict:
    """Pearson a Spearman bez członków z jednym zakupem i bez tych, którzy oddali wszystko."""
    grupa = tabela[(tabela["f_transakcje"] >= 2) & (tabela["stopa_zwrotow"] < 1)]
    x = grupa[list(CECHY_GRUPOWANIA)].astype(float)
    p, s = pary(x.corr()), pary(x.corr(method="spearman"))
    roznica = (s - p).abs()
    para = roznica.idxmax()
    return {
        "czlonkowie": len(grupa),
        "proc_czlonkow": float(100 * len(grupa) / len(tabela)),
        "roznica_max": float(roznica.max()),
        "para": list(para),
        "pearson": p[para],
        "spearman": s[para],
        "ponad_prog": [[a, b, p[(a, b)], s[(a, b)]] for (a, b) in roznica.index if roznica[(a, b)] > PROG_SPEARMAN],
        "pary_ponad_0_1": int((roznica > 0.1).sum()),
        "obalil": bool(roznica.max() > PROG_SPEARMAN),
    }


def r_surowe_a_log(tabela: pd.DataFrame) -> dict[str, float]:
    """Korelacja R z log F i log M: R w dniach (jak w Segmentacji v2) i log R (jak w tej tabeli). To opis."""
    wynik = {}
    for r in ("r_dni", "log_r_dni"):
        for c in ("log_f_transakcje", "log_m_netto_pln"):
            wynik[f"{r}~{c}"] = float(np.corrcoef(tabela[r].astype(float), tabela[c])[0, 1])
    wynik["proc_r_ponizej_30"] = float(100 * (tabela["r_dni"] < 30).mean())
    return wynik


def roznica_macierzy(a: pd.DataFrame, b: pd.DataFrame) -> dict:
    roznica = (pary(a) - pary(b)).abs()
    para = roznica.idxmax()
    return {"max": float(roznica.max()), "para": list(para), "a": float(pary(a)[para]), "b": float(pary(b)[para])}


# --------------------------------------------------------------------------------------------------------------------
# Opis cech: rozkłady, cechy opisowe, ograniczenia
# --------------------------------------------------------------------------------------------------------------------


def rozklady(tabela: pd.DataFrame) -> dict:
    wynik = {}
    for c in CECHY_GRUPOWANIA + ("r_dni", "f_transakcje", "m_netto_pln"):
        s = tabela[c].astype(float)
        wynik[c] = {
            "min": float(s.min()),
            "p25": float(s.quantile(0.25)),
            "mediana": float(s.median()),
            "srednia": float(s.mean()),
            "p75": float(s.quantile(0.75)),
            "p99": float(s.quantile(0.99)),
            "max": float(s.max()),
            "proc_zer": float(100 * (s == 0).mean()),
            "proc_jedynek": float(100 * (s == 1).mean()),
        }
    for d in CECHY_OPISOWE:
        wynik[d] = {"proc_tak": float(100 * tabela[d].mean()), "tak": int(tabela[d].sum())}
    meble = 1 - tabela[[f"udzial_{k}" for k in KATEGORIE]].sum(axis=1)
    wynik["udzial_mebli"] = {"srednia": float(meble.mean()), "mediana": float(meble.median())}
    return wynik


def srednie_wg_opisowych(tabela: pd.DataFrame) -> dict:
    wynik = {}
    for d in CECHY_OPISOWE:
        grupy = tabela.groupby(d)
        wynik[d] = {
            "czlonkowie": {str(k): int(v) for k, v in grupy.size().items()},
            "srednie": {
                str(k): {c: float(v) for c, v in grupa[list(CECHY_GRUPOWANIA)].mean().items()} for k, grupa in grupy
            },
            "mediany_rfm": {
                str(k): {c: float(v) for c, v in grupa[["r_dni", "f_transakcje", "m_netto_pln"]].median().items()}
                for k, grupa in grupy
            },
            "proc_glownie_esklep": {str(k): float(100 * (grupa["udzial_esklepu"] > 0.5).mean()) for k, grupa in grupy},
        }
    return wynik


def ograniczenia(con, t0: date, tabela: pd.DataFrame) -> dict:
    """Członkowie, u których cechy są grube albo jeszcze niepełne (to opis, nie sprawdzian)."""
    jedna = tabela["f_transakcje"] == 1
    swiezy = tabela["r_dni"] < DNI_ZGLASZANIA_ZWROTU
    promocje = con.execute(
        """
        SELECT count(*) AS transakcje,
               count(*) FILTER (WHERE kod_promocji IS NOT NULL) AS z_kodem,
               count(*) FILTER (WHERE kod_promocji LIKE 'MAIL-%') AS z_kodem_mailo,
               count(*) FILTER (WHERE kod_promocji IS NULL AND rabat_pct > 0) AS rabat_bez_kodu,
               count(DISTINCT kod_promocji) AS rozne_kody
        FROM sprzedaz_transakcje
        WHERE data_czas >= CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH
          AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
          AND id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
        """,
        {"t0": t0},
    ).fetchone()
    return {
        "czlonkowie": len(tabela),
        "jedna_transakcja": int(jedna.sum()),
        "jedna_transakcja_proc": float(100 * jedna.mean()),
        "esklep_0_albo_1_proc": float(100 * tabela["udzial_esklepu"].isin([0.0, 1.0]).mean()),
        "promo_0_albo_1_proc": float(100 * tabela["udzial_transakcji_z_promocja"].isin([0.0, 1.0]).mean()),
        "ostatni_zakup_ponizej_20_dni": int(swiezy.sum()),
        "ostatni_zakup_ponizej_20_dni_proc": float(100 * swiezy.mean()),
        "promocje": dict(zip(["transakcje", "z_kodem", "z_kodem_mailo", "rabat_bez_kodu", "rozne_kody"], promocje)),
    }


# --------------------------------------------------------------------------------------------------------------------
# Markdown
# --------------------------------------------------------------------------------------------------------------------


def pl(x: float, miejsca: int = 2) -> str:
    """Liczba po polsku: przecinek dziesiętny, spacja co trzy cyfry, znak minus."""
    tekst = f"{abs(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return ("−" if x < 0 and float(tekst.replace(" ", "").replace(",", ".")) != 0 else "") + tekst


def liczba_i_proc(liczba: float, proc: float) -> str:
    return f"{pl(liczba, 0)} ({pl(proc, 2)}%)"


def naukowo(x: float) -> str:
    """Bardzo mała liczba po polsku, np. 4,4e-16; zero jako 0."""
    return "0" if x == 0 else f"{x:.1e}".replace(".", ",")


def tabela_md(naglowki: list[str], wiersze: list[list]) -> str:
    def komorka(w) -> str:
        return str(w).replace("|", "\\|")

    linie = ["| " + " | ".join(map(komorka, naglowki)) + " |", "|" + "---|" * len(naglowki)]
    linie += ["| " + " | ".join(map(komorka, wiersz)) + " |" for wiersz in wiersze]
    return "\n".join(linie)


def macierz_md(macierz: pd.DataFrame) -> str:
    nazwy = list(macierz.columns)
    wiersze = [[f"{SKROTY[a]} (`{a}`)"] + [pl(macierz.loc[a, b], 2) for b in nazwy] for a in nazwy]
    return tabela_md(["Cecha"] + [SKROTY[n] for n in nazwy], wiersze)


def generuj_md(w: dict, korel: dict[date, dict]) -> str:
    g, m = str(T0_GLOWNE), str(T0_MIESIAC)
    czesci = []

    czesci.append("### Liczba członków\n")
    czesci.append(
        tabela_md(
            ["t0", "Członkowie w `cechy_segmentacji`", "Członkowie z zakupem w oknie (bez kont technicznych)"],
            [
                [t, pl(w["sprawdzian_3"][t]["wiersze"], 0), pl(w["sprawdzian_3"][t]["czlonkowie_z_zakupem_osobno"], 0)]
                for t in (m, g)
            ],
        )
    )

    czesci.append(f"\n### Rozkłady cech, t0 = {g}\n")
    r = w["rozklady"][g]
    wiersze = []
    for c in CECHY_GRUPOWANIA + ("r_dni", "f_transakcje", "m_netto_pln"):
        d = r[c]
        miejsca = 1 if c == "r_dni" else 2 if c in ("f_transakcje", "m_netto_pln") else 3
        jedynki = "–" if c in ("r_dni", "m_netto_pln") else pl(d["proc_jedynek"], 1)
        wiersze.append(
            [f"`{c}`"]
            + [pl(d[k], miejsca) for k in ("min", "p25", "mediana", "srednia", "p75", "p99", "max")]
            + [pl(d["proc_zer"], 1), jedynki]
        )
    czesci.append(
        tabela_md(
            ["Cecha", "Min.", "p25", "Mediana", "Średnia", "p75", "p99", "Maks.", "% równych 0", "% równych 1"], wiersze
        )
    )
    czesci.append(
        "\n"
        + tabela_md(
            ["Cecha opisowa", f"Tak, {m}", f"% tak, {m}", f"Tak, {g}", f"% tak, {g}"],
            [
                [
                    f"`{d}`",
                    pl(w["rozklady"][m][d]["tak"], 0),
                    pl(w["rozklady"][m][d]["proc_tak"], 2),
                    pl(w["rozklady"][g][d]["tak"], 0),
                    pl(w["rozklady"][g][d]["proc_tak"], 2),
                ]
                for d in CECHY_OPISOWE
            ],
        )
    )
    czesci.append(
        f"\nUdział mebli (1 minus suma sześciu udziałów), {g}: średnia {pl(r['udzial_mebli']['srednia'], 3)}, "
        f"mediana {pl(r['udzial_mebli']['mediana'], 3)}."
    )

    czesci.append(f"\n### Średnie cech: {m} wobec {g}\n")
    czesci.append(
        tabela_md(
            ["Cecha", f"Średnia {m}", f"Średnia {g}", f"Mediana {m}", f"Mediana {g}"],
            [
                [
                    f"`{c}`",
                    pl(w["rozklady"][m][c]["srednia"], 3),
                    pl(r[c]["srednia"], 3),
                    pl(w["rozklady"][m][c]["mediana"], 3),
                    pl(r[c]["mediana"], 3),
                ]
                for c in CECHY_GRUPOWANIA
            ],
        )
    )

    for t in (g, m):
        czesci.append(f"\n### Macierz korelacji Pearsona, t0 = {t}\n")
        czesci.append(macierz_md(korel[date.fromisoformat(t)]["pearson"]))

    czesci.append(f"\n### Pary cech z największym |r|, t0 = {g}\n")
    p = pary(korel[T0_GLOWNE]["pearson"])
    s = pary(korel[T0_GLOWNE]["spearman"])
    pm = pary(korel[T0_MIESIAC]["pearson"])
    najw = p.abs().sort_values(ascending=False).head(12).index
    czesci.append(
        tabela_md(
            ["Para", f"Pearson {g}", f"Spearman {g}", f"Pearson {m}"],
            [[f"{SKROTY[a]} – {SKROTY[b]}", pl(p[(a, b)], 3), pl(s[(a, b)], 3), pl(pm[(a, b)], 3)] for a, b in najw],
        )
    )

    czesci.append("\n### R² cech zachowania na log R, log F i log M\n")
    czesci.append(
        tabela_md(
            ["Cecha", f"R², {m}", f"R², {g}"],
            [[f"`{c}`", pl(korel[T0_MIESIAC]["r2"][c], 3), pl(korel[T0_GLOWNE]["r2"][c], 3)] for c in CECHY_ZACHOWANIA],
        )
    )

    czesci.append("\n### Pearson a Spearman: pary z największą różnicą\n")
    roz = (s - p).abs().sort_values(ascending=False).head(8).index
    czesci.append(
        tabela_md(
            ["Para", f"Pearson {g}", f"Spearman {g}", "Różnica"],
            [
                [f"{SKROTY[a]} – {SKROTY[b]}", pl(p[(a, b)], 3), pl(s[(a, b)], 3), pl(abs(s[(a, b)] - p[(a, b)]), 3)]
                for a, b in roz
            ],
        )
    )

    czesci.append(
        "\n"
        + tabela_md(
            ["t0", "Największa różnica |Pearson − Spearman|", "Para", "Najwyższe |r| Spearmana poza przekątną", "Para"],
            [
                [
                    t,
                    pl(korel[date.fromisoformat(t)]["spearman_roznica_max"], 3),
                    " – ".join(SKROTY[c] for c in korel[date.fromisoformat(t)]["spearman_para_max"]),
                    pl(korel[date.fromisoformat(t)]["spearman_abs_max"], 3),
                    " – ".join(SKROTY[c] for c in korel[date.fromisoformat(t)]["spearman_para_abs_max"]),
                ]
                for t in (m, g)
            ],
        )
    )

    czesci.append(
        "\n### Sprawdzian 9: Pearson a Spearman bez członków z jednym zakupem i bez tych, którzy oddali wszystko\n"
    )
    s9 = w["sprawdzian_9"]
    czesci.append(
        tabela_md(
            [
                "t0",
                "Członkowie z F ≥ 2 i stopą zwrotów < 1",
                "% członków",
                "Największa różnica",
                "Para",
                "Pearson",
                "Spearman",
                "Pary z różnicą > 0,2",
                "Pary z różnicą > 0,1",
            ],
            [
                [
                    t,
                    pl(s9[t]["czlonkowie"], 0),
                    pl(s9[t]["proc_czlonkow"], 2),
                    pl(s9[t]["roznica_max"], 3),
                    " – ".join(SKROTY[c] for c in s9[t]["para"]),
                    pl(s9[t]["pearson"], 3),
                    pl(s9[t]["spearman"], 3),
                    pl(len(s9[t]["ponad_prog"]), 0),
                    pl(s9[t]["pary_ponad_0_1"], 0),
                ]
                for t in (m, g)
            ],
        )
    )

    czesci.append("\n### Stabilność macierzy korelacji w czasie\n")
    st = w["stabilnosc"]
    czesci.append(
        tabela_md(
            ["Porównanie", "Największa różnica |Δr|", "Para", "r wcześniej", f"r {g}", "Próg obalenia"],
            [
                [
                    f"{m} wobec {g}",
                    pl(st["miesiac"]["max"], 3),
                    " – ".join(SKROTY[c] for c in st["miesiac"]["para"]),
                    pl(st["miesiac"]["b"], 3),
                    pl(st["miesiac"]["a"], 3),
                    pl(PROG_MIESIAC, 2),
                ],
                [
                    f"{T0_ROK} wobec {g}",
                    pl(st["rok"]["max"], 3),
                    " – ".join(SKROTY[c] for c in st["rok"]["para"]),
                    pl(st["rok"]["b"], 3),
                    pl(st["rok"]["a"], 3),
                    pl(PROG_ROK, 2),
                ],
            ],
        )
    )
    czesci.append(f"\nCzłonkowie w migawce {T0_ROK} (liczonej tylko w pamięci): {pl(w['czlonkowie_rok'], 0)}.")

    czesci.append("\n### R w dniach a log R: korelacja z log F i log M w trzech migawkach\n")
    rl = w["r_surowe_a_log"]
    czesci.append(
        tabela_md(
            ["t0", "r(R, log F)", "r(log R, log F)", "r(R, log M)", "r(log R, log M)", "% członków z R < 30 dni"],
            [
                [
                    t,
                    pl(rl[t]["r_dni~log_f_transakcje"], 3),
                    pl(rl[t]["log_r_dni~log_f_transakcje"], 3),
                    pl(rl[t]["r_dni~log_m_netto_pln"], 3),
                    pl(rl[t]["log_r_dni~log_m_netto_pln"], 3),
                    pl(rl[t]["proc_r_ponizej_30"], 2),
                ]
                for t in (str(T0_ROK), m, g)
            ],
        )
    )

    czesci.append("\n### Cechy opisowe a cechy zachowania: korelacja\n")
    czesci.append(
        tabela_md(
            ["Cecha opisowa"] + [SKROTY[c] for c in CECHY_GRUPOWANIA],
            [
                [f"`{d}`, {t}"] + [pl(korel[date.fromisoformat(t)]["opisowe"][d][c], 2) for c in CECHY_GRUPOWANIA]
                for d in CECHY_OPISOWE
                for t in (m, g)
            ],
        )
    )

    czesci.append(f"\n### Średnie cech według cech opisowych, t0 = {g}\n")
    sr = w["srednie_wg_opisowych"]
    wiersze = []
    for d in CECHY_OPISOWE:
        for k, etykieta in (("True", "tak"), ("False", "nie")):
            wiersze.append(
                [f"`{d}` = {etykieta}", pl(sr[d]["czlonkowie"][k], 0)]
                + [
                    pl(sr[d]["mediany_rfm"][k][c], 0 if c != "m_netto_pln" else 2)
                    for c in ("r_dni", "f_transakcje", "m_netto_pln")
                ]
                + [pl(sr[d]["srednie"][k][c], 3) for c in CECHY_ZACHOWANIA]
                + [pl(sr[d]["proc_glownie_esklep"][k], 1)]
            )
    czesci.append(
        tabela_md(
            ["Grupa", "Członkowie", "R mediana", "F mediana", "M mediana, zł"]
            + [SKROTY[c] for c in CECHY_ZACHOWANIA]
            + ["% z ponad połową wartości w e-sklepie"],
            wiersze,
        )
    )

    czesci.append("\n### Ograniczenia cech\n")
    o = w["ograniczenia"]
    czesci.append(
        tabela_md(
            ["Co", m, g],
            [
                [
                    "Członkowie z jednym zakupem w oknie (udziały e-sklepu i promocji mogą być tylko 0 albo 1)",
                    f"{pl(o[m]['jedna_transakcja'], 0)} ({pl(o[m]['jedna_transakcja_proc'], 2)}%)",
                    f"{pl(o[g]['jedna_transakcja'], 0)} ({pl(o[g]['jedna_transakcja_proc'], 2)}%)",
                ],
                [
                    "Członkowie z udziałem e-sklepu równym 0 albo 1, %",
                    pl(o[m]["esklep_0_albo_1_proc"], 2),
                    pl(o[g]["esklep_0_albo_1_proc"], 2),
                ],
                [
                    "Członkowie z udziałem transakcji z promocją równym 0 albo 1, %",
                    pl(o[m]["promo_0_albo_1_proc"], 2),
                    pl(o[g]["promo_0_albo_1_proc"], 2),
                ],
                [
                    f"Członkowie z ostatnim zakupem mniej niż {DNI_ZGLASZANIA_ZWROTU} dni przed t0 (stopa zwrotów może "
                    "jeszcze wzrosnąć)",
                    liczba_i_proc(o[m]["ostatni_zakup_ponizej_20_dni"], o[m]["ostatni_zakup_ponizej_20_dni_proc"]),
                    liczba_i_proc(o[g]["ostatni_zakup_ponizej_20_dni"], o[g]["ostatni_zakup_ponizej_20_dni_proc"]),
                ],
                [
                    "Transakcje w oknie (bez kont technicznych)",
                    pl(o[m]["promocje"]["transakcje"], 0),
                    pl(o[g]["promocje"]["transakcje"], 0),
                ],
                ["W tym z kodem promocji", pl(o[m]["promocje"]["z_kodem"], 0), pl(o[g]["promocje"]["z_kodem"], 0)],
                [
                    "W tym z kodem z maila Mailo (MAIL-…)",
                    pl(o[m]["promocje"]["z_kodem_mailo"], 0),
                    pl(o[g]["promocje"]["z_kodem_mailo"], 0),
                ],
                [
                    "Z rabatem, ale bez kodu promocji (nie liczą się do cechy)",
                    pl(o[m]["promocje"]["rabat_bez_kodu"], 0),
                    pl(o[g]["promocje"]["rabat_bez_kodu"], 0),
                ],
                ["Różne kody promocji", pl(o[m]["promocje"]["rozne_kody"], 0), pl(o[g]["promocje"]["rozne_kody"], 0)],
            ],
        )
    )

    czesci.append("\n### Sprawdziany 1-3: poprawność\n")
    wiersze = []
    for t in (m, g):
        s1, s2, s3 = w["sprawdzian_1"][t], w["sprawdzian_2"][t], w["sprawdzian_3"][t]
        najw_udzial = max(
            v["najwieksza"]
            for k, v in s1["kolumny"].items()
            if not k.endswith("_pln")
            and k not in ("r_dni", "f_transakcje", "pozyskany_online", "karta_wykonawcy")
            and not k.startswith("log_")
        )
        wiersze += [
            [
                t,
                "1",
                "członkowie: tabela / pandas / wspólni",
                " / ".join(pl(s1[k], 0) for k in ("czlonkowie_tabela", "czlonkowie_pandas", "czlonkowie_wspolni")),
            ],
            [t, "1", "różnice ponad tolerancję, wszystkie kolumny razem", pl(s1["roznice_razem"], 0)],
            [t, "1", "największa różnica udziału albo stopy", naukowo(najw_udzial)],
            [t, "1", "największa różnica logarytmu", naukowo(max(s1["kolumny"][c]["najwieksza"] for c in RFM_LOG))],
            [
                t,
                "1",
                "największa różnica kwoty, zł",
                pl(
                    max(
                        s1["kolumny"][c]["najwieksza"]
                        for c in ("m_netto_pln", "sprzedaz_netto_pln", "zwroty_netto_pln")
                    ),
                    2,
                ),
            ],
            [
                t,
                "1",
                "suma sprzedaży netto: tabela / pandas, zł",
                f"{pl(s1['suma_sprzedazy_tabela'], 2)} / {pl(s1['suma_sprzedazy_pandas'], 2)}",
            ],
            [
                t,
                "2",
                "członkowie: `rfm.sql` bez kont technicznych / tabela / wspólni",
                f"{pl(s2['czlonkowie_rfm_bez_technicznych'], 0)} / {pl(s2['czlonkowie_tabela'], 0)} / "
                f"{pl(s2['czlonkowie_wspolni'], 0)}",
            ],
            [
                t,
                "2",
                "konta techniczne z zakupem w oknie (są w `rfm`, nie ma ich w tabeli)",
                pl(s2["techniczne_w_rfm"], 0),
            ],
            [t, "2", "członkowie z innym R / F / M", f"{s2['rozne_r']} / {s2['rozne_f']} / {s2['rozne_m']}"],
            [t, "2", "największa różnica log od ln(1 + x)", naukowo(s2["log_najwieksza_roznica"])],
            [t, "3", "udziały i stopa poza [0, 1]", pl(sum(s3["poza_zakresem"].values()), 0)],
            [t, "3", "największa suma sześciu udziałów kategorii", pl(s3["suma_kategorii_max"], 6)],
            [t, "3", "konta techniczne w tabeli / braki danych", f"{s3['techniczne_w_tabeli']} / {s3['braki']}"],
        ]
    czesci.append(tabela_md(["t0", "Sprawdzian", "Co", "Wartość"], wiersze))

    czesci.append("\n### Linia bazowa korelacji: losowo przemieszane cechy\n")
    czesci.append(
        tabela_md(
            ["t0", "Najwyższe |r| poza przekątną, 20 permutacji", "Najwyższe |r| poza przekątną w danych"],
            [
                [
                    t,
                    pl(korel[date.fromisoformat(t)]["permutacje"]["najwyzsze_abs_r"], 4),
                    pl(korel[date.fromisoformat(t)]["pary_abs_max"], 3),
                ]
                for t in (m, g)
            ],
        )
    )
    return "\n".join(czesci) + "\n"


# --------------------------------------------------------------------------------------------------------------------


def main() -> None:
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    con = polacz()
    try:
        tabele = {t0: wczytaj_cechy(con, t0) for t0 in (T0_MIESIAC, T0_GLOWNE)}
        rok = policz_cechy(con, T0_ROK).set_index("id_czlonka")
        korel = {t0: korelacje(t) for t0, t in tabele.items()}
        korel_rok = korelacje(rok)
        w = {
            "sprawdzian_1": {str(t0): sprawdzian_1(con, t0, t) for t0, t in tabele.items()},
            "sprawdzian_2": {str(t0): sprawdzian_2(con, t0, t) for t0, t in tabele.items()},
            "sprawdzian_3": {str(t0): sprawdzian_3(con, t0, t) for t0, t in tabele.items()},
            "rozklady": {str(t0): rozklady(t) for t0, t in tabele.items()},
            "srednie_wg_opisowych": srednie_wg_opisowych(tabele[T0_GLOWNE]),
            "ograniczenia": {str(t0): ograniczenia(con, t0, t) for t0, t in tabele.items()},
            "czlonkowie_rok": len(rok),
            "r_surowe_a_log": {str(t0): r_surowe_a_log(t) for t0, t in list(tabele.items()) + [(T0_ROK, rok)]},
            "sprawdzian_9": {str(t0): sprawdzian_9(t) for t0, t in tabele.items()},
            "stabilnosc": {
                "miesiac": roznica_macierzy(korel[T0_GLOWNE]["pearson"], korel[T0_MIESIAC]["pearson"]),
                "rok": roznica_macierzy(korel[T0_GLOWNE]["pearson"], korel_rok["pearson"]),
            },
        }
    finally:
        con.close()

    w["stabilnosc"]["miesiac"]["obalil"] = w["stabilnosc"]["miesiac"]["max"] > PROG_MIESIAC
    w["stabilnosc"]["rok"]["obalil"] = w["stabilnosc"]["rok"]["max"] > PROG_ROK
    w["korelacje"] = {
        str(t0): {
            **{k: v for k, v in k_.items() if k not in ("pearson", "spearman")},
            "pearson": k_["pearson"].round(6).to_dict(),
            "spearman": k_["spearman"].round(6).to_dict(),
        }
        for t0, k_ in list(korel.items()) + [(T0_ROK, korel_rok)]
    }
    w["werdykty"] = {
        "1": any(w["sprawdzian_1"][t]["obalil"] for t in w["sprawdzian_1"]),
        "2": any(w["sprawdzian_2"][t]["obalil"] for t in w["sprawdzian_2"]),
        "3": any(w["sprawdzian_3"][t]["obalil"] for t in w["sprawdzian_3"]),
        "4": any(korel[t]["pary_abs_max"] >= PROG_PARY for t in korel),
        "5": any(max(korel[t]["r2"].values()) >= PROG_R2 for t in korel),
        "6": any(korel[t]["spearman_roznica_max"] > PROG_SPEARMAN for t in korel),
        "7": w["stabilnosc"]["miesiac"]["obalil"] or w["stabilnosc"]["rok"]["obalil"],
        "8": any(korel[t]["opisowe_abs_max"] >= PROG_OPISOWE for t in korel),
        "9": any(w["sprawdzian_9"][t]["obalil"] for t in w["sprawdzian_9"]),
    }
    w["werdykty"] = {k: "obalił" if v else "nie obalił" for k, v in w["werdykty"].items()}

    (KATALOG / "cechy_sprawdziany.json").write_text(
        json.dumps(w, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )
    (KATALOG / "cechy_tabele.md").write_text(
        "# Tabele raportu docs/c1_cechy.md\n\nWygenerowane przez "
        "`api/api/ai/segmentacja/evals/cechy_sprawdziany.py`. Nie edytuj ręcznie.\n\n" + generuj_md(w, korel),
        encoding="utf-8",
    )
    print(json.dumps(w["werdykty"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
