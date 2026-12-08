"""Cechy zdarzeń ryzyka i zapis tabeli `cechy_zdarzen` w glazurex.duckdb.

Etykiet nadużyć jest bardzo mało (docs/c2_dane.md, tabela 14a), więc model zaczyna od tego, jak wygląda zwykłe
zdarzenie. Tabela daje każdemu
zdarzeniu z `ryzyko_zdarzenia` od 2024-01-01 (czas lokalny) cechy policzone tylko z danych sprzed jego chwili
i z pól samego zdarzenia znanych w chwili decyzji: prędkość na urządzeniu i koncie, odstępstwo od historii konta
i cechy typów nadużyć. Żadna cecha nie czyta decyzji o zdarzeniu (reguły, analityk, status zamówienia, etykiety),
a odmowy banku nie obejmują kodu 59, którym bramka zapisuje blokadę reguł.

Zapytania leżą obok jako pliki SQL i wykonują się po kolei; każde zapisuje tabelę tymczasową `cz_<plik>`, z której
korzystają następne. Opis każdej kolumny i jej kolejność są w `katalog.yaml`. Zapis od nowa podmienia całą tabelę.
Budowa bazy od zera usuwa tabelę, więc po niej uruchamiasz z katalogu głównego:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.cechy.zapis
"""

from pathlib import Path

import duckdb
import pandas as pd
import yaml

from api.adapters.db.polaczenie import polacz

KATALOG = Path(__file__).resolve().parent
SCIEZKA_KATALOGU = KATALOG / "katalog.yaml"
TABELA = "cechy_zdarzen"

# Kolejność ma znaczenie: każde zapytanie czyta tabele tymczasowe zapisane przez poprzednie.
ZAPYTANIA_POSREDNIE = ("zdarzenia", "dziennik", "proby_platnosci", "predkosc", "historia_konta", "typ")
ZAPYTANIE_KONCOWE = "cechy_zdarzen"


def opis_kolumn() -> dict[str, dict[str, str]]:
    """Kolumny z `katalog.yaml` w kolejności z pliku: nazwa -> {grupa, plik, opis, [pusta_gdy]}."""
    return yaml.safe_load(SCIEZKA_KATALOGU.read_text(encoding="utf-8"))["kolumny"]


KOLUMNY = tuple(opis_kolumn())


def zapytanie(nazwa: str) -> str:
    return (KATALOG / f"{nazwa}.sql").read_text(encoding="utf-8")


def przygotuj(con: duckdb.DuckDBPyConnection) -> None:
    """Zapisuje tabele tymczasowe `cz_*` z zapytań pośrednich (podmienia je, gdy już są w tym połączeniu)."""
    for nazwa in ZAPYTANIA_POSREDNIE:
        con.execute(f"CREATE OR REPLACE TEMP TABLE cz_{nazwa} AS {zapytanie(nazwa)}")


def policz_cechy(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Cechy bez zapisu w bazie: DataFrame z kolumnami jak w `cechy_zdarzen` (do testów i sprawdzianów)."""
    przygotuj(con)
    cechy = con.execute(zapytanie(ZAPYTANIE_KONCOWE)).df()
    _sprawdz_kolumny(tuple(cechy.columns))
    return cechy


def zapisz_cechy(con: duckdb.DuckDBPyConnection, tabela: str = TABELA) -> int:
    """Tworzy od nowa tabelę z cechami (domyślnie `cechy_zdarzen`) i zwraca liczbę zdarzeń."""
    przygotuj(con)
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(f"CREATE OR REPLACE TABLE {tabela} AS {zapytanie(ZAPYTANIE_KONCOWE)}")
        kolumny = tuple(r[0] for r in con.execute(f"DESCRIBE {tabela}").fetchall())
        _sprawdz_kolumny(kolumny)
        _skomentuj(con, tabela)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]


def wczytaj_cechy(con: duckdb.DuckDBPyConnection, od: str, do: str, tabela: str = TABELA) -> pd.DataFrame:
    """Zapisane cechy zdarzeń z czasem lokalnym w [od, do), z indeksem `id_zdarzenia` (wejście wersji modelu)."""
    jest = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = $tabela", {"tabela": tabela}
    ).fetchone()[0]
    if not jest:
        raise ValueError(f"Brak tabeli {tabela}. Zapisz ją: PYTHONPATH=api poetry run python -m {__name__}")
    cechy = con.execute(
        f"SELECT * FROM {tabela} WHERE czas_lokalny >= $od::TIMESTAMP AND czas_lokalny < $do::TIMESTAMP "
        "ORDER BY id_zdarzenia",
        {"od": od, "do": do},
    ).df()
    return cechy.set_index("id_zdarzenia")


def _sprawdz_kolumny(kolumny: tuple[str, ...]) -> None:
    if kolumny != KOLUMNY:
        raise ValueError(f"Kolumny cech {kolumny} nie zgadzają się z katalog.yaml {KOLUMNY}")


def _skomentuj(con: duckdb.DuckDBPyConnection, tabela: str) -> None:
    def tekst(t: str) -> str:
        return "'" + t.replace("'", "''") + "'"

    con.execute(
        f"COMMENT ON TABLE {tabela} IS "
        + tekst(
            "Cechy zdarzeń ryzyka od 2024-01-01 (czas lokalny), tylko z danych sprzed chwili zdarzenia i bez decyzji "
            "o nim. Zapytania i opisy: api/api/ai/fraud_model/cechy/ (katalog.yaml)."
        )
    )
    for nazwa, kolumna in opis_kolumn().items():
        komentarz = f"{kolumna['grupa']}: {kolumna['opis']}"
        if "pusta_gdy" in kolumna:
            komentarz += f" Pusta, gdy {kolumna['pusta_gdy']}."
        con.execute(f"COMMENT ON COLUMN {tabela}.{nazwa} IS {tekst(komentarz)}")


def main() -> None:
    con = polacz(tylko_odczyt=False)
    try:
        print(f"{TABELA}: {zapisz_cechy(con)} zdarzeń")
    finally:
        con.close()


if __name__ == "__main__":
    main()
