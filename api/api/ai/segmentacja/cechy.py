"""Cechy członków Glazurex Club do segmentacji na dzień t0 i zapis tabeli `cechy_segmentacji` w glazurex.duckdb.

RFM mówi, ile klient jest wart, ale nie, czego chce. Tabela dokłada do log R, F i M cechy zachowania: gdzie członek
kupuje (udział e-sklepu), co kupuje (udziały sześciu kategorii), ile oddaje (stopa zwrotów) i czy kupuje z kodem
promocji. Razem to 12 cech do grupowania. Obok leżą 2 cechy opisowe z kartoteki (pozyskany online, karta wykonawcy),
które nie wchodzą do grupowania. Zapytanie leży w `cechy_segmentacji.sql` (parametr `$t0`), a rola i opis każdej
kolumny w `cechy.yaml`. Z tego pliku biorą się listy `CECHY_GRUPOWANIA` i `CECHY_OPISOWE` oraz komentarze kolumn
w bazie.

Tabela pomija konta techniczne, więc w bazie musi już być tabela `konta_techniczne`. Zapis dla danego t0 podmienia
tylko wiersze tego t0. Budowa bazy od zera usuwa obie tabele, więc po niej uruchamiasz z katalogu głównego:

    PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.cechy --t0 2026-08-31 --t0 2026-09-30
"""

import argparse
from datetime import date
from pathlib import Path

import duckdb
import pandas as pd
import yaml

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja.rfm import sprawdz_okno

KATALOG = Path(__file__).resolve().parent
SCIEZKA_ZAPYTANIA = KATALOG / "cechy_segmentacji.sql"
SCIEZKA_OPISU = KATALOG / "cechy.yaml"
DOMYSLNE_T0 = (date(2026, 8, 31), date(2026, 9, 30))

TABELA = """
CREATE TABLE IF NOT EXISTS cechy_segmentacji (
    t0 DATE NOT NULL,
    id_czlonka VARCHAR NOT NULL,
    log_r_dni DOUBLE NOT NULL,
    log_f_transakcje DOUBLE NOT NULL,
    log_m_netto_pln DOUBLE NOT NULL,
    udzial_esklepu DOUBLE NOT NULL,
    udzial_plytki_standard DOUBLE NOT NULL,
    udzial_plytki_premium DOUBLE NOT NULL,
    udzial_ceramika_sanitarna DOUBLE NOT NULL,
    udzial_armatura DOUBLE NOT NULL,
    udzial_chemia_kleje DOUBLE NOT NULL,
    udzial_akcesoria DOUBLE NOT NULL,
    stopa_zwrotow DOUBLE NOT NULL,
    udzial_transakcji_z_promocja DOUBLE NOT NULL,
    pozyskany_online BOOLEAN NOT NULL,
    karta_wykonawcy BOOLEAN NOT NULL,
    r_dni INTEGER NOT NULL,
    f_transakcje INTEGER NOT NULL,
    m_netto_pln DOUBLE NOT NULL,
    sprzedaz_netto_pln DOUBLE NOT NULL,
    zwroty_netto_pln DOUBLE NOT NULL,
    PRIMARY KEY (t0, id_czlonka)
)
"""


def opis_kolumn() -> dict[str, dict[str, str]]:
    """Kolumny z `cechy.yaml` w kolejności z pliku: nazwa -> {rola, opis}."""
    return yaml.safe_load(SCIEZKA_OPISU.read_text(encoding="utf-8"))["kolumny"]


def _kolumny_o_roli(rola: str) -> tuple[str, ...]:
    return tuple(nazwa for nazwa, kolumna in opis_kolumn().items() if kolumna["rola"] == rola)


CECHY_GRUPOWANIA = _kolumny_o_roli("grupowanie")
CECHY_OPISOWE = _kolumny_o_roli("opis")


def zapytanie_cech() -> str:
    return SCIEZKA_ZAPYTANIA.read_text(encoding="utf-8")


def policz_cechy(con: duckdb.DuckDBPyConnection, t0: date) -> pd.DataFrame:
    """Cechy dla t0 bez zapisu: DataFrame z kolumnami jak w tabeli `cechy_segmentacji`, posortowany po id_czlonka."""
    _sprawdz_wejscie(con, t0)
    return con.execute(f"SELECT * FROM ({zapytanie_cech()}) ORDER BY id_czlonka", {"t0": t0}).df()


def zapisz_cechy(con: duckdb.DuckDBPyConnection, t0: date) -> int:
    """Zapisuje migawkę cech dla t0 w tabeli `cechy_segmentacji` (podmienia wiersze tego t0), zwraca liczbę członków."""
    _sprawdz_wejscie(con, t0)
    con.execute("BEGIN TRANSACTION")
    try:
        con.execute(TABELA)
        _skomentuj(con)
        con.execute("DELETE FROM cechy_segmentacji WHERE t0 = $t0", {"t0": t0})
        con.execute(f"INSERT INTO cechy_segmentacji BY NAME SELECT * FROM ({zapytanie_cech()})", {"t0": t0})
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    return con.execute("SELECT count(*) FROM cechy_segmentacji WHERE t0 = $t0", {"t0": t0}).fetchone()[0]


def wczytaj_cechy(con: duckdb.DuckDBPyConnection, t0: date) -> pd.DataFrame:
    """Zapisane wiersze `cechy_segmentacji` dla t0 z indeksem `id_czlonka` (wejście dla wersji segmentacji)."""
    cechy = con.execute("SELECT * FROM cechy_segmentacji WHERE t0 = $t0 ORDER BY id_czlonka", {"t0": t0}).df()
    if cechy.empty:
        raise ValueError(f"Brak wierszy cechy_segmentacji dla t0 = {t0}. Zapisz je: python -m {__name__} --t0 {t0}")
    return cechy.set_index("id_czlonka")


def _sprawdz_wejscie(con: duckdb.DuckDBPyConnection, t0: date) -> None:
    sprawdz_okno(con, t0)
    jest = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = 'konta_techniczne'"
    ).fetchone()[0]
    if not jest:
        raise ValueError(
            "Brak tabeli konta_techniczne, a cechy pomijają konta techniczne. Zapisz ją najpierw: "
            "PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne"
        )


def _skomentuj(con: duckdb.DuckDBPyConnection) -> None:
    def tekst(t: str) -> str:
        return t.replace("'", "''")

    con.execute(
        "COMMENT ON TABLE cechy_segmentacji IS '"
        + tekst(
            f"Cechy członków Club do segmentacji na dzień t0, 24 miesiące wstecz, bez kont technicznych: "
            f"{len(CECHY_GRUPOWANIA)} do grupowania, {len(CECHY_OPISOWE)} opisowe. "
            "api/api/ai/segmentacja/cechy_segmentacji.sql, opisy w cechy.yaml."
        )
        + "'"
    )
    for nazwa, kolumna in opis_kolumn().items():
        con.execute(
            f"COMMENT ON COLUMN cechy_segmentacji.{nazwa} IS '{tekst(kolumna['rola'] + ': ' + kolumna['opis'])}'"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapisuje cechy segmentacji dla t0 w tabeli cechy_segmentacji.")
    parser.add_argument(
        "--t0", type=date.fromisoformat, action="append", help="dzień migawki RRRR-MM-DD; można podać kilka razy"
    )
    dni = parser.parse_args().t0 or list(DOMYSLNE_T0)
    con = polacz(tylko_odczyt=False)
    try:
        for t0 in dni:
            print(f"cechy_segmentacji, t0 = {t0}: {zapisz_cechy(con, t0)} członków")
    finally:
        con.close()


if __name__ == "__main__":
    main()
