from datetime import date, datetime

import duckdb
import pytest

from api.ai.segmentacja.rfm import policz_rfm, zapisz_rfm

T0 = date(2026, 9, 30)


@pytest.fixture
def con():
    """Miniatura bazy: tylko kolumny sprzedaży i zwrotów, których używa rfm.sql."""
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE sprzedaz_transakcje (id_transakcji BIGINT, id_czlonka VARCHAR, data_czas TIMESTAMP,"
        " wartosc_netto DOUBLE)"
    )
    con.execute(
        "CREATE TABLE zwroty (id_zwrotu VARCHAR, id_transakcji BIGINT, id_zamowienia VARCHAR,"
        " data_zgloszenia DATE, wartosc_netto DOUBLE)"
    )
    con.execute("""
        INSERT INTO sprzedaz_transakcje VALUES
            (1, 'C1', TIMESTAMP '2024-01-15 10:00:00', 999.0),   -- pierwszy dzień danych, przed oknem
            (2, 'C1', TIMESTAMP '2024-09-30 23:59:59', 500.0),   -- sekundę przed oknem
            (3, 'C1', TIMESTAMP '2024-10-01 00:00:00', 100.0),   -- pierwsza chwila okna
            (4, 'C1', TIMESTAMP '2026-09-30 23:59:59', 200.0),   -- ostatnia chwila okna, R = 0
            (5, 'C2', TIMESTAMP '2026-09-20 12:00:00', 300.0),
            (6, 'C2', TIMESTAMP '2026-09-25 12:00:00', 50.0),
            (7, 'C3', TIMESTAMP '2024-06-01 12:00:00', 80.0)     -- C3 kupował tylko przed oknem
    """)
    con.execute("""
        INSERT INTO zwroty VALUES
            ('ZW1', 3, NULL, DATE '2024-10-05', 40.0),    -- zwrot zakupu z okna: odejmujemy
            ('ZW2', 2, NULL, DATE '2024-10-03', 500.0),   -- zwrot zakupu sprzed okna: nie odejmujemy
            ('ZW3', 5, NULL, DATE '2026-09-30', 100.0),   -- zgłoszony w dniu t0: odejmujemy
            ('ZW4', 5, NULL, DATE '2026-09-30', 20.0),    -- drugi zwrot tej samej transakcji
            ('ZW5', 6, NULL, DATE '2026-10-01', 50.0),    -- zgłoszony po t0: jeszcze nieznany
            ('ZW6', NULL, 'Z9', DATE '2026-09-10', 70.0)  -- zwrot zamówienia osoby spoza Club
    """)
    yield con
    con.close()


def wiersze(con, t0=T0) -> dict[str, dict]:
    kolumny = ["t0", "id_czlonka", "r_dni", "f_transakcje", "m_netto_pln"]
    return {w[1]: dict(zip(kolumny, w[:5])) for w in policz_rfm(con, t0)}


def test_rfm_liczy_tylko_czlonkow_z_transakcja_w_oknie(con):
    assert set(wiersze(con)) == {"C1", "C2"}


def test_okno_obejmuje_24_miesiace_konczace_sie_na_koncu_dnia_t0(con):
    c1 = wiersze(con)["C1"]

    assert c1["f_transakcje"] == 2
    assert c1["r_dni"] == 0


def test_m_odejmuje_zwroty_zakupow_z_okna_zgloszone_do_t0(con):
    rfm = wiersze(con)

    assert rfm["C1"]["m_netto_pln"] == pytest.approx(100.0 - 40.0 + 200.0)
    assert rfm["C2"]["m_netto_pln"] == pytest.approx(300.0 - 100.0 - 20.0 + 50.0)


def test_kilka_zwrotow_jednej_transakcji_nie_zwieksza_f(con):
    c2 = wiersze(con)["C2"]

    assert c2["f_transakcje"] == 2
    assert c2["r_dni"] == 5


def test_wczesniejsze_t0_przesuwa_okno_i_nie_widzi_pozniejszych_zwrotow(con):
    rfm = wiersze(con, date(2026, 9, 29))

    assert rfm["C2"]["r_dni"] == 4
    assert rfm["C2"]["m_netto_pln"] == pytest.approx(300.0 + 50.0)
    assert rfm["C1"]["f_transakcje"] == 2
    assert rfm["C1"]["m_netto_pln"] == pytest.approx(500.0 - 500.0 + 100.0 - 40.0)


def test_zapis_podmienia_tylko_wiersze_tego_samego_t0(con):
    zapisz_rfm(con, T0)
    zapisz_rfm(con, date(2026, 9, 29))
    zapisz_rfm(con, T0)

    liczby = con.execute("SELECT t0, count(*) FROM rfm GROUP BY t0 ORDER BY t0").fetchall()
    assert liczby == [(date(2026, 9, 29), 2), (T0, 2)]
    assert con.execute("SELECT max(ostatnia_transakcja) FROM rfm").fetchone()[0] == datetime(2026, 9, 30, 23, 59, 59)


def test_t0_po_koncu_danych_jest_bledem(con):
    with pytest.raises(ValueError, match="po ostatnim dniu"):
        policz_rfm(con, date(2026, 10, 1))


def test_okno_zaczynajace_sie_przed_danymi_jest_bledem(con):
    with pytest.raises(ValueError, match="przed pierwszym dniem"):
        policz_rfm(con, date(2025, 12, 31))
