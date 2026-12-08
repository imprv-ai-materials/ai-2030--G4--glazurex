"""Graf powiązań kont i zapis tabeli `cechy_grafu` w glazurex.duckdb.

Zapytania leżą obok jako pliki SQL i wykonują się po kolei; każde zapisuje tabelę tymczasową `gr_<plik>`, z której
korzystają następne. Graf i cechy liczy `budowa.py`, opis każdej kolumny jest w `katalog.yaml`. Zapis od nowa podmienia
całą tabelę (ok. 1,3 mln zdarzeń; kilka minut). Budowa bazy od zera usuwa tabelę, więc po niej uruchamiasz z katalogu
głównego:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.graf.zapis
"""

from pathlib import Path

import duckdb
import pandas as pd
import yaml

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.graf.budowa import CECHY, DaneGrafu, policz_cechy, przygotuj

KATALOG = Path(__file__).resolve().parent
TABELA = "cechy_grafu"
# Kolejność ma znaczenie: każde zapytanie czyta tabele tymczasowe zapisane przez poprzednie.
ZAPYTANIA = ("konto_czlonka", "zdarzenia", "konta", "uzycia", "polecenia")


def opis_kolumn() -> dict[str, dict[str, str]]:
    return yaml.safe_load((KATALOG / "katalog.yaml").read_text(encoding="utf-8"))["kolumny"]


def zapytanie(nazwa: str) -> str:
    return (KATALOG / f"{nazwa}.sql").read_text(encoding="utf-8")


def przygotuj_tabele(con: duckdb.DuckDBPyConnection) -> None:
    """Zapisuje tabele tymczasowe `gr_*` (działa też na połączeniu tylko do odczytu)."""
    for nazwa in ZAPYTANIA:
        con.execute(f"CREATE OR REPLACE TEMP TABLE gr_{nazwa} AS {zapytanie(nazwa)}")


def wczytaj_dane(con: duckdb.DuckDBPyConnection) -> DaneGrafu:
    przygotuj_tabele(con)
    return przygotuj(
        con.execute("SELECT * FROM gr_zdarzenia").df(),
        con.execute("SELECT * FROM gr_uzycia").df(),
        con.execute("SELECT * FROM gr_polecenia").df(),
        con.execute("SELECT * FROM gr_konta").df(),
    )


def policz(con: duckdb.DuckDBPyConnection, co_ile_raport: int = 0) -> pd.DataFrame:
    """Cechy grafu każdego zdarzenia bez zapisu w bazie."""
    cechy = policz_cechy(wczytaj_dane(con), co_ile_raport=co_ile_raport)
    kolumny = tuple(opis_kolumn())
    if tuple(cechy.columns) != kolumny or set(CECHY) - set(kolumny):
        raise ValueError(f"Kolumny {tuple(cechy.columns)} nie zgadzają się z katalog.yaml {kolumny}")
    return cechy


def zapisz(con: duckdb.DuckDBPyConnection, cechy: pd.DataFrame, tabela: str = TABELA) -> int:
    con.execute("BEGIN TRANSACTION")
    try:
        con.register("_cechy_grafu", cechy)
        con.execute(f"CREATE OR REPLACE TABLE {tabela} AS SELECT * FROM _cechy_grafu")
        con.unregister("_cechy_grafu")
        con.execute(
            f"COMMENT ON TABLE {tabela} IS 'Cechy grafu powiązań kont (30 dni przed zdarzeniem, paczkomat 7 dni). "
            "Kod i opisy: api/api/ai/fraud_model/graf/ (katalog.yaml).'"
        )
        for nazwa, kolumna in opis_kolumn().items():
            komentarz = kolumna["opis"] + (f" Pusta, gdy {kolumna['pusta_gdy']}." if "pusta_gdy" in kolumna else "")
            con.execute(f"COMMENT ON COLUMN {tabela}.{nazwa} IS '{komentarz.replace(chr(39), chr(39) * 2)}'")
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]


def main() -> None:
    con = polacz()
    try:
        cechy = policz(con, co_ile_raport=100_000)
    finally:
        con.close()
    con = polacz(tylko_odczyt=False)
    try:
        print(f"{TABELA}: {zapisz(con, cechy)} zdarzeń")
    finally:
        con.close()


if __name__ == "__main__":
    main()
