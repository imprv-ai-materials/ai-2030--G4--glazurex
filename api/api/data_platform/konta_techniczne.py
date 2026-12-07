"""Tabela `konta_techniczne` w glazurex.duckdb: karty, na których kupuje kasa salonu, a nie jeden klient.

Reguły są opisane w `konta_techniczne.sql` obok. Segmentacja odkłada te konta na bok (Segmentacja v2,
`ai/segmentacja/versions/v1_rfm_log`), a zespół ryzyka może z nich korzystać przy operacjach punktowych. Budowa bazy od
zera usuwa tabelę, więc po niej uruchamiasz to ponownie. Uruchomienie z katalogu głównego repozytorium:

    PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
"""

from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import polacz

SCIEZKA_ZAPYTANIA = Path(__file__).with_name("konta_techniczne.sql")

KOMENTARZE = {
    None: "Konta techniczne Club: karta salonowa albo zachowanie kasy (>= 5 transakcji jednego dnia albo zakupy "
    "w >= 365 dniach, cała historia sprzedaży). api/api/data_platform/konta_techniczne.sql",
    "powod": "Która reguła wskazała konto: karta salonowa, zachowanie kasy albo obie.",
    "transakcje": "Transakcje konta w całej historii sprzedaży (od 2023-01-01).",
    "dni_z_zakupem": "Liczba różnych dni z co najmniej jedną transakcją, cała historia.",
    "najwiecej_w_dniu": "Najwięcej transakcji konta jednego dnia, cała historia.",
    "salony": "Liczba różnych salonów, w których konto kupowało.",
    "zamowienia_esklep": "Liczba zamówień e-sklepu konta.",
}


def zapisz_konta_techniczne(con: duckdb.DuckDBPyConnection) -> int:
    """Tworzy od nowa tabelę `konta_techniczne` i zwraca liczbę kont."""
    zapytanie = SCIEZKA_ZAPYTANIA.read_text(encoding="utf-8")
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(f"CREATE OR REPLACE TABLE konta_techniczne AS {zapytanie}")
        for kolumna, komentarz in KOMENTARZE.items():
            cel = "TABLE konta_techniczne" if kolumna is None else f"COLUMN konta_techniczne.{kolumna}"
            con.execute(f"COMMENT ON {cel} IS '{komentarz.replace(chr(39), chr(39) * 2)}'")
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return con.execute("SELECT count(*) FROM konta_techniczne").fetchone()[0]


def main() -> None:
    con = polacz(tylko_odczyt=False)
    try:
        print(f"konta_techniczne: {zapisz_konta_techniczne(con)} kont")
    finally:
        con.close()


if __name__ == "__main__":
    main()
