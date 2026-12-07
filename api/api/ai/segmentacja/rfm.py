"""RFM członków Glazurex Club na dzień migawki t0 i zapis tabeli `rfm` w glazurex.duckdb.

Zapytanie leży w `rfm.sql` obok (parametr `$t0`). Tabela `rfm` trzyma migawki dla wielu dni: zapis dla danego t0
podmienia tylko wiersze tego t0. Budowa bazy od zera (`budowa_bazy`) usuwa tabelę, więc po niej uruchamiasz to ponownie.

Uruchomienie z katalogu głównego repozytorium:

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.rfm --t0 2026-09-30
"""

import argparse
from datetime import date
from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import polacz

SCIEZKA_ZAPYTANIA = Path(__file__).with_name("rfm.sql")
MIESIACE_OKNA = 24

TABELA = """
CREATE TABLE IF NOT EXISTS rfm (
    t0 DATE NOT NULL,
    id_czlonka VARCHAR NOT NULL,
    r_dni INTEGER NOT NULL,
    f_transakcje INTEGER NOT NULL,
    m_netto_pln DOUBLE NOT NULL,
    ostatnia_transakcja TIMESTAMP NOT NULL,
    sprzedaz_netto_pln DOUBLE NOT NULL,
    zwroty_netto_pln DOUBLE NOT NULL,
    liczba_zwrotow INTEGER NOT NULL,
    PRIMARY KEY (t0, id_czlonka)
)
"""

KOMENTARZE = {
    None: "RFM członków Club z co najmniej jedną transakcją w 24 miesiącach kończących się w dniu t0 "
    "(api/api/ai/segmentacja/rfm.sql). Jeden wiersz na t0 i członka.",
    "t0": "Dzień migawki; migawka obejmuje cały ten dzień.",
    "r_dni": "Recency: dni od dnia ostatniej transakcji do t0 (0 = transakcja w dniu t0).",
    "f_transakcje": "Frequency: liczba transakcji w oknie (paragony z kartą Club i zamówienia e-sklepu), "
    "także zwróconych.",
    "m_netto_pln": "Monetary: wartość netto transakcji z okna minus zwroty tych transakcji zgłoszone do t0, PLN.",
    "ostatnia_transakcja": "Data i godzina ostatniej transakcji w oknie (czas lokalny).",
    "sprzedaz_netto_pln": "Wartość netto transakcji z okna przed odjęciem zwrotów, PLN.",
    "zwroty_netto_pln": "Wartość netto zwrotów transakcji z okna zgłoszonych do t0, PLN.",
    "liczba_zwrotow": "Liczba zwrotów transakcji z okna zgłoszonych do t0.",
}


def zapytanie_rfm() -> str:
    return SCIEZKA_ZAPYTANIA.read_text(encoding="utf-8")


def policz_rfm(con: duckdb.DuckDBPyConnection, t0: date) -> list[tuple]:
    """Zwraca wiersze RFM dla t0 bez zapisu (kolumny jak w tabeli `rfm`)."""
    sprawdz_okno(con, t0)
    return con.execute(zapytanie_rfm(), {"t0": t0}).fetchall()


def zapisz_rfm(con: duckdb.DuckDBPyConnection, t0: date) -> int:
    """Zapisuje migawkę RFM dla t0 w tabeli `rfm` (podmienia wiersze tego t0) i zwraca liczbę członków."""
    sprawdz_okno(con, t0)
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(TABELA)
        _skomentuj(con)
        con.execute("DELETE FROM rfm WHERE t0 = $t0", {"t0": t0})
        con.execute(f"INSERT INTO rfm BY NAME SELECT * FROM ({zapytanie_rfm()})", {"t0": t0})
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return con.execute("SELECT count(*) FROM rfm WHERE t0 = $t0", {"t0": t0}).fetchone()[0]


def sprawdz_okno(con: duckdb.DuckDBPyConnection, t0: date) -> None:
    """Okno 24 miesięcy musi leżeć w całości w okresie danych sprzedaży, inaczej R, F i M wyjdą zaniżone."""
    pierwszy, ostatni = con.execute(
        "SELECT min(data_czas)::DATE, max(data_czas)::DATE FROM sprzedaz_transakcje"
    ).fetchone()
    poczatek_okna = con.execute(
        f"SELECT (CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL {MIESIACE_OKNA} MONTH)::DATE", {"t0": t0}
    ).fetchone()[0]
    if t0 > ostatni:
        raise ValueError(f"t0 = {t0} jest po ostatnim dniu danych sprzedaży ({ostatni}).")
    if poczatek_okna < pierwszy:
        raise ValueError(
            f"Okno dla t0 = {t0} zaczyna się {poczatek_okna}, przed pierwszym dniem danych sprzedaży ({pierwszy})."
        )


def _skomentuj(con: duckdb.DuckDBPyConnection) -> None:
    for kolumna, komentarz in KOMENTARZE.items():
        cel = "TABLE rfm" if kolumna is None else f"COLUMN rfm.{kolumna}"
        con.execute(f"COMMENT ON {cel} IS '{komentarz.replace(chr(39), chr(39) * 2)}'")


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapisuje migawkę RFM dla t0 w tabeli rfm w glazurex.duckdb.")
    parser.add_argument("--t0", type=date.fromisoformat, default=date(2026, 9, 30), help="dzień migawki RRRR-MM-DD")
    t0 = parser.parse_args().t0
    con = polacz(tylko_odczyt=False)
    try:
        print(f"rfm, t0 = {t0}: {zapisz_rfm(con, t0)} członków")
    finally:
        con.close()


if __name__ == "__main__":
    main()
