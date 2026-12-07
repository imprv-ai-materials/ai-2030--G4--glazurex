import duckdb
import pytest

from api.data_platform.konta_techniczne import zapisz_konta_techniczne


@pytest.fixture
def con():
    """Miniatura bazy: członkowie i ich transakcje, tylko kolumny używane w konta_techniczne.sql."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE club_czlonkowie AS SELECT * FROM (VALUES
            ('C1', 'salonowa', 'S01'),   -- karta salonowa, kupuje jak kasa
            ('C2', 'salonowa', 'S02'),   -- karta salonowa bez zakupów
            ('C3', 'standard', 'S01'),   -- zwykły klient
            ('C4', 'standard', 'S01'),   -- karta standard, ale 5 transakcji jednego dnia
            ('C5', 'wykonawca', 'S03')   -- 4 transakcje jednego dnia: jeszcze klient
        ) t(id_czlonka, typ_karty, id_salonu_macierzystego)
    """)
    con.execute("""
        CREATE TABLE sprzedaz_transakcje AS
        SELECT * FROM (VALUES
            (1, 'C1', 'salon', 'S01', TIMESTAMP '2026-09-01 10:00:00'),
            (2, 'C1', 'salon', 'S01', TIMESTAMP '2026-09-01 11:00:00'),
            (3, 'C3', 'e-sklep', NULL, TIMESTAMP '2026-09-02 12:00:00')
        ) t(id_transakcji, id_czlonka, kanal, id_salonu, data_czas)
        UNION ALL
        SELECT 100 + i, 'C4', 'salon', 'S01', TIMESTAMP '2026-09-03 09:00:00' + i * INTERVAL 1 HOUR FROM range(5) r(i)
        UNION ALL
        SELECT 200 + i, 'C5', 'salon', 'S03', TIMESTAMP '2026-09-04 09:00:00' + i * INTERVAL 1 HOUR FROM range(4) r(i)
    """)
    yield con
    con.close()


def test_konta_techniczne_to_karty_salonowe_i_konta_kupujace_jak_kasa(con):
    assert zapisz_konta_techniczne(con) == 3

    wiersze = con.execute("SELECT id_czlonka, powod, transakcje FROM konta_techniczne ORDER BY 1").fetchall()
    assert wiersze == [
        ("C1", "karta salonowa", 2),
        ("C2", "karta salonowa", 0),
        ("C4", "zachowanie kasy", 5),
    ]


def test_zapis_mozna_powtorzyc(con):
    zapisz_konta_techniczne(con)

    assert zapisz_konta_techniczne(con) == 3
