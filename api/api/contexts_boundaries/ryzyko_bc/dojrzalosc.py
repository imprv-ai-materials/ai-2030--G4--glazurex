"""Codzienny raport dojrzałości etykiet nadużyć (funkcja Inngest `naduzycia-dojrzalosc-etykiet`).

Etykiety nadużyć dochodzą z opóźnieniem (połowa etykiet BLIK po 6 dniach, rat po 74), więc obserwowana stopa
ostatnich miesięcy jest zaniżona. Raport mówi codziennie, ile nadużyć z każdego z 9 ostatnich miesięcy już znamy,
ile ich było według szacunku i jaką część etykiet każdego typu znamy po d dniach (krzywe dojrzałości, m.in. po
120 dniach, czyli w wieku, od którego zdarzenia wchodzą do comiesięcznego retreningu).

Metoda jest ta sama co w raporcie `docs/c2_dojrzalosc.md` (funkcja `szacuj` z
`ai/fraud_model/evals/c2_dojrzalosc.py`: krzywe z kohort bazowych, chain-ladder przy kompletności ≥ 0,5, inaczej
Bornhuetter-Ferguson, przedział 90% z 2 000 losowań), więc raport na dzień eksportu musi dać jej tabelę 4
(sprawdzian M1 w docs/c2_kolejka.md). Do tego liczba decyzji analityków z kolejki (`decyzje_analitykow`) w miesiącu
zdarzenia: te etykiety dochodzą bez opóźnienia.

Dzień odcięcia to wczoraj, ale nie później niż ostatni dzień danych (dziś: eksport 2026-09-30). Wyniki trafiają do
`ryzyko_operacje.duckdb`: `dojrzalosc_miesiace`, `dojrzalosc_typy`, `dojrzalosc_krzywe`; raport z tego samego dnia
zastępuje wcześniejszy.
"""

from datetime import date, timedelta

import pandas as pd

from api.adapters.db.polaczenie import polacz, polacz_operacje
from api.contexts_boundaries.ryzyko_bc.retrening import koniec_danych

SCHEMAT = """
CREATE TABLE IF NOT EXISTS dojrzalosc_miesiace (
    dzien_raportu DATE NOT NULL,
    odciecie DATE NOT NULL,
    miesiac VARCHAR NOT NULL,
    zdarzenia BIGINT,
    obserwowane BIGINT,
    szacunek DOUBLE,
    przedzial_od DOUBLE,
    przedzial_do DOUBLE,
    z_zalozenia DOUBLE,
    doszlo_pct DOUBLE,
    stopa_obserwowana_pct DOUBLE,
    stopa_szacowana_pct DOUBLE,
    stopa_od_pct DOUBLE,
    stopa_do_pct DOUBLE,
    decyzje_oszustwo BIGINT,
    decyzje_uczciwe BIGINT,
    utworzono TIMESTAMP,
    PRIMARY KEY (dzien_raportu, miesiac)
);
CREATE TABLE IF NOT EXISTS dojrzalosc_typy (
    dzien_raportu DATE NOT NULL,
    odciecie DATE NOT NULL,
    miesiac VARCHAR NOT NULL,
    typ VARCHAR NOT NULL,
    zdarzenia_typu BIGINT,
    obserwowane BIGINT,
    kompletnosc DOUBLE,
    metoda VARCHAR,
    szacunek DOUBLE,
    przedzial_od DOUBLE,
    przedzial_do DOUBLE,
    PRIMARY KEY (dzien_raportu, miesiac, typ)
);
CREATE TABLE IF NOT EXISTS dojrzalosc_krzywe (
    dzien_raportu DATE NOT NULL,
    odciecie DATE NOT NULL,
    typ VARCHAR NOT NULL,
    dni INTEGER NOT NULL,
    odsetek DOUBLE,
    etykiety_bazy BIGINT,
    PRIMARY KEY (dzien_raportu, typ, dni)
);
"""
TABELE = ("dojrzalosc_miesiace", "dojrzalosc_typy", "dojrzalosc_krzywe")
KOLUMNY_TYPOW = (
    "miesiac",
    "typ",
    "zdarzenia_typu",
    "obserwowane",
    "kompletnosc",
    "metoda",
    "szacunek",
    "przedzial_od",
    "przedzial_do",
)


def dane_etykiet(con) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Etykiety (z opóźnieniem) i liczba zdarzeń dnia w grupie: te same zapytania co w c2_dojrzalosc."""
    from api.ai.fraud_model.evals import c2_dojrzalosc as c2

    etykiety = con.execute(c2.ZAPYTANIA["etykiety"]).df()
    ekspozycja = con.execute(c2.ZAPYTANIA["ekspozycja"]).df()
    for df in (etykiety, ekspozycja):
        df["dzien"] = pd.to_datetime(df["dzien"]).dt.date
    etykiety["data_etykiety"] = pd.to_datetime(etykiety["data_etykiety"]).dt.date
    return etykiety, ekspozycja


def decyzje_w_miesiacach(operacje) -> pd.DataFrame:
    """Ostatnie decyzje analityków o zdarzeniach z kolejki, zliczone w miesiącu zdarzenia (czas lokalny)."""
    istnieja = {r[0] for r in operacje.execute("SELECT table_name FROM information_schema.tables").fetchall()} >= {
        "decyzje_analitykow",
        "kolejka_analityka",
    }
    if not istnieja:
        return pd.DataFrame(columns=["miesiac", "decyzje_oszustwo", "decyzje_uczciwe"])
    return operacje.execute("""
        WITH ostatnie AS (
            SELECT id_zdarzenia, decyzja
            FROM decyzje_analitykow
            QUALIFY row_number() OVER (PARTITION BY id_zdarzenia ORDER BY kiedy DESC, id_decyzji DESC) = 1
        ),
        zdarzenia AS (
            SELECT id_zdarzenia, min(czas_lokalny) AS czas_lokalny FROM kolejka_analityka GROUP BY 1
        )
        SELECT strftime(z.czas_lokalny, '%Y-%m') AS miesiac,
               count(*) FILTER (WHERE o.decyzja = 'oszustwo') AS decyzje_oszustwo,
               count(*) FILTER (WHERE o.decyzja = 'uczciwe') AS decyzje_uczciwe
        FROM ostatnie o JOIN zdarzenia z USING (id_zdarzenia)
        GROUP BY 1
        """).df()


def policz(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame, odciecie: date, decyzje: pd.DataFrame) -> dict:
    """Tabele raportu na dzień odcięcia (bez zapisu)."""
    from api.ai.fraud_model.evals import c2_dojrzalosc as c2

    wynik = c2.szacuj(etykiety, ekspozycja, odciecie)
    miesiace = wynik["miesiace"].merge(decyzje, on="miesiac", how="left")
    for k in ("decyzje_oszustwo", "decyzje_uczciwe"):
        miesiace[k] = miesiace[k].fillna(0).astype(int)
    typy = wynik["typy"].reindex(columns=list(KOLUMNY_TYPOW))
    krzywe = pd.DataFrame(
        [
            {"typ": typ, "dni": d, "odsetek": round(float(k["F"][d]), 4), "etykiety_bazy": k["etykiety_bazy"]}
            for typ, k in wynik["krzywe"].items()
            if k is not None
            for d in c2.PUNKTY_KRZYWEJ
        ]
    )
    return {"okna": wynik["okna"], "miesiace": miesiace, "typy": typy, "krzywe": krzywe}


def zapisz(operacje, dzien_raportu: date, odciecie: date, tabele: dict, utworzono) -> None:
    operacje.execute(SCHEMAT)
    operacje.execute("BEGIN TRANSACTION")
    try:
        for nazwa, klucz in zip(TABELE, ("miesiace", "typy", "krzywe")):
            df = tabele[klucz].assign(dzien_raportu=dzien_raportu, odciecie=odciecie)
            if nazwa == "dojrzalosc_miesiace":
                df = df.assign(utworzono=utworzono)
            kolumny = [r[0] for r in operacje.execute(f"DESCRIBE {nazwa}").fetchall()]
            operacje.execute(f"DELETE FROM {nazwa} WHERE dzien_raportu = $d", {"d": dzien_raportu})
            operacje.register("_raport", df[[k for k in kolumny if k in df.columns]])
            operacje.execute(f"INSERT INTO {nazwa} BY NAME SELECT * FROM _raport")
            operacje.unregister("_raport")
        operacje.execute("COMMIT")
    except Exception:
        operacje.execute("ROLLBACK")
        raise


def raport(dzis: date | None = None, odciecie: date | None = None, con=None, operacje=None) -> dict:
    """Liczy raport na wczoraj (nie później niż koniec danych), zapisuje go i zwraca podsumowanie."""
    from api.contexts_boundaries.ryzyko_bc.kolejka import teraz_lokalnie

    teraz = teraz_lokalnie()
    dzis = dzis or teraz.date()
    wlasne = con is None
    con = con or polacz()
    try:
        koniec = koniec_danych(con)
        odciecie = odciecie or min(dzis - timedelta(days=1), koniec)
        etykiety, ekspozycja = dane_etykiet(con)
    finally:
        if wlasne:
            con.close()
    wlasne_operacje = operacje is None
    operacje = operacje or polacz_operacje()
    try:
        tabele = policz(etykiety, ekspozycja, odciecie, decyzje_w_miesiacach(operacje))
        zapisz(operacje, dzis, odciecie, tabele, teraz)
    finally:
        if wlasne_operacje:
            operacje.close()
    m = tabele["miesiace"]
    krzywe = tabele["krzywe"]
    return {
        "dzien_raportu": str(dzis),
        "odciecie": str(odciecie),
        "koniec_danych": str(koniec),
        "ostatnie_miesiace": [
            {
                "miesiac": w.miesiac,
                "obserwowane": int(w.obserwowane),
                "szacunek": float(w.szacunek),
                "doszlo_pct": None if pd.isna(w.doszlo_pct) else float(w.doszlo_pct),
                "decyzje_oszustwo": int(w.decyzje_oszustwo),
            }
            for w in m.tail(3).itertuples()
        ],
        "po_120_dniach_pct": {w.typ: round(100 * w.odsetek, 1) for w in krzywe[krzywe["dni"] == 120].itertuples()},
    }


def main() -> None:
    import argparse
    import json

    parser = argparse.ArgumentParser(description="Raport dojrzałości etykiet (zapis w ryzyko_operacje.duckdb).")
    parser.add_argument("--odciecie", help="RRRR-MM-DD; domyślnie wczoraj, nie później niż koniec danych")
    argumenty = parser.parse_args()
    odciecie = date.fromisoformat(argumenty.odciecie) if argumenty.odciecie else None
    print(json.dumps(raport(odciecie=odciecie), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
