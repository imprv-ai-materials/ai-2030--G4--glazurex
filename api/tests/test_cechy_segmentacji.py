import math
from datetime import date

import duckdb
import pytest

from api.ai.segmentacja.cechy import (
    CECHY_GRUPOWANIA,
    CECHY_OPISOWE,
    opis_kolumn,
    policz_cechy,
    wczytaj_cechy,
    zapisz_cechy,
)
from api.ai.segmentacja.rfm import policz_rfm

T0 = date(2026, 9, 30)


@pytest.fixture
def con():
    """Miniatura bazy: tylko kolumny, których używają cechy_segmentacji.sql i rfm.sql."""
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE club_czlonkowie AS SELECT * FROM (VALUES
            ('C1', 'salon', 'standard'),
            ('C2', 'kampania_social', 'wykonawca'),
            ('C3', 'polecenie', 'standard'),     -- kupował tylko przed oknem
            ('C4', 'salon', 'salonowa'),         -- konto techniczne
            ('C5', 'aplikacja', 'standard')
        ) t(id_czlonka, kanal_pozyskania, typ_karty)
    """)
    con.execute("CREATE TABLE konta_techniczne AS SELECT 'C4' AS id_czlonka")
    con.execute("""
        CREATE TABLE sprzedaz_transakcje AS SELECT * FROM (VALUES
            (1, 'C3', 'salon', TIMESTAMP '2024-01-15 10:00:00', 80.0, NULL),         -- przed oknem
            (2, 'C1', 'salon', TIMESTAMP '2024-09-30 23:59:59', 500.0, 'WIOSNA20'),  -- sekundę przed oknem
            (3, 'C1', 'salon', TIMESTAMP '2024-10-01 00:00:00', 100.0, 'LATO20'),    -- pierwsza chwila okna
            (4, 'C1', 'e-sklep', TIMESTAMP '2026-09-30 23:59:59', 300.0, NULL),      -- ostatnia chwila okna
            (5, 'C2', 'e-sklep', TIMESTAMP '2026-09-20 12:00:00', 400.0, 'MAIL-M25-046'),
            (6, 'C2', 'e-sklep', TIMESTAMP '2026-09-25 12:00:00', 100.0, NULL),
            (7, 'C4', 'salon', TIMESTAMP '2026-09-29 12:00:00', 900.0, NULL),
            (8, 'C5', 'salon', TIMESTAMP '2026-01-10 12:00:00', 200.0, NULL)
        ) t(id_transakcji, id_czlonka, kanal, data_czas, wartosc_netto, kod_promocji)
    """)
    con.execute("""
        CREATE TABLE sprzedaz_pozycje AS SELECT * FROM (VALUES
            (1, 'plytki_standard', 80.0),
            (2, 'plytki_standard', 500.0),
            (3, 'plytki_standard', 60.0),
            (3, 'chemia_kleje', 40.0),
            (4, 'plytki_premium', 150.0),
            (4, 'meble', 150.0),
            (5, 'armatura', 100.0),
            (5, 'ceramika_sanitarna', 300.0),
            (6, 'akcesoria', 100.0),
            (7, 'plytki_standard', 900.0),
            (8, 'meble', 200.0)
        ) t(id_transakcji, kategoria, wartosc_netto)
    """)
    con.execute("""
        CREATE TABLE zwroty AS SELECT * FROM (VALUES
            ('ZW1', 3, DATE '2024-10-05', 40.0),        -- zwrot zakupu z okna: liczymy
            ('ZW2', 2, DATE '2024-10-03', 500.0),       -- zwrot zakupu sprzed okna: nie liczymy
            ('ZW3', 5, DATE '2026-09-30', 100.0),       -- zgłoszony w dniu t0: liczymy
            ('ZW4', 5, DATE '2026-09-30', 20.0),        -- drugi zwrot tej samej transakcji
            ('ZW5', 6, DATE '2026-10-01', 100.0),       -- zgłoszony po t0: jeszcze nieznany
            ('ZW6', NULL, DATE '2026-09-10', 70.0)      -- zwrot zamówienia osoby spoza Club
        ) t(id_zwrotu, id_transakcji, data_zgloszenia, wartosc_netto)
    """)
    yield con
    con.close()


def wiersze(con, t0=T0) -> dict[str, dict]:
    return policz_cechy(con, t0).set_index("id_czlonka").to_dict("index")


def test_cechy_yaml_ma_12_cech_do_grupowania_i_2_opisowe():
    assert CECHY_GRUPOWANIA == (
        "log_r_dni",
        "log_f_transakcje",
        "log_m_netto_pln",
        "udzial_esklepu",
        "udzial_plytki_standard",
        "udzial_plytki_premium",
        "udzial_ceramika_sanitarna",
        "udzial_armatura",
        "udzial_chemia_kleje",
        "udzial_akcesoria",
        "stopa_zwrotow",
        "udzial_transakcji_z_promocja",
    )
    assert CECHY_OPISOWE == ("pozyskany_online", "karta_wykonawcy")
    assert all(kolumna["opis"].strip() for kolumna in opis_kolumn().values())


def test_cechy_yaml_opisuje_dokladnie_kolumny_tabeli(con):
    zapisz_cechy(con, T0)

    kolumny = [w[0] for w in con.execute("DESCRIBE cechy_segmentacji").fetchall()]
    assert kolumny == list(opis_kolumn())
    assert list(policz_cechy(con, T0).columns) == kolumny


def test_tylko_czlonkowie_z_zakupem_w_oknie_bez_kont_technicznych(con):
    assert set(wiersze(con)) == {"C1", "C2", "C5"}


def test_log_r_f_m_to_ln_1_plus_wartosci_z_rfm(con):
    cechy = wiersze(con)
    rfm = {w[1]: w for w in policz_rfm(con, T0)}

    for id_czlonka, c in cechy.items():
        _, _, r_dni, f_transakcje, m_netto_pln, *_ = rfm[id_czlonka]
        assert (c["r_dni"], c["f_transakcje"], c["m_netto_pln"]) == (r_dni, f_transakcje, m_netto_pln)
        assert c["log_r_dni"] == pytest.approx(math.log1p(r_dni))
        assert c["log_f_transakcje"] == pytest.approx(math.log1p(f_transakcje))
        assert c["log_m_netto_pln"] == pytest.approx(math.log1p(m_netto_pln))
    assert cechy["C1"]["log_r_dni"] == 0.0


def test_udzial_esklepu_liczy_wartosc_zakupow_przed_zwrotami(con):
    cechy = wiersze(con)

    assert cechy["C1"]["udzial_esklepu"] == pytest.approx(300.0 / 400.0)
    assert cechy["C2"]["udzial_esklepu"] == pytest.approx(1.0)
    assert cechy["C5"]["udzial_esklepu"] == 0.0


def test_udzialy_kategorii_pomijaja_meble_i_zakupy_spoza_okna(con):
    c1 = wiersze(con)["C1"]

    assert c1["udzial_plytki_standard"] == pytest.approx(60.0 / 400.0)
    assert c1["udzial_chemia_kleje"] == pytest.approx(40.0 / 400.0)
    assert c1["udzial_plytki_premium"] == pytest.approx(150.0 / 400.0)
    szesc = sum(
        c1[f"udzial_{k}"]
        for k in ("plytki_standard", "plytki_premium", "ceramika_sanitarna", "armatura", "chemia_kleje", "akcesoria")
    )
    assert 1 - szesc == pytest.approx(150.0 / 400.0)  # meble


def test_czlonek_kupujacy_same_meble_ma_zera_we_wszystkich_szesciu_udzialach(con):
    c5 = wiersze(con)["C5"]

    assert all(c5[cecha] == 0.0 for cecha in CECHY_GRUPOWANIA if cecha.startswith("udzial_"))


def test_udzial_jednej_kategorii_nie_przekracza_1_przez_zaokraglenia(con):
    # 0,1 + 0,2 w liczbach zmiennoprzecinkowych to 0,30000000000000004, czyli więcej niż wartość transakcji 0,3.
    con.execute("INSERT INTO club_czlonkowie VALUES ('C6', 'salon', 'standard')")
    con.execute("INSERT INTO sprzedaz_transakcje VALUES (9, 'C6', 'salon', TIMESTAMP '2026-05-05 12:00:00', 0.3, NULL)")
    con.execute("INSERT INTO sprzedaz_pozycje VALUES (9, 'armatura', 0.1), (9, 'armatura', 0.2)")

    c6 = wiersze(con)["C6"]

    assert 0.1 + 0.2 > 0.3
    assert c6["udzial_armatura"] == 1.0


def test_stopa_zwrotow_liczy_tylko_zwroty_zakupow_z_okna_zgloszone_do_t0(con):
    cechy = wiersze(con)

    assert cechy["C1"]["stopa_zwrotow"] == pytest.approx(40.0 / 400.0)
    assert cechy["C2"]["stopa_zwrotow"] == pytest.approx(120.0 / 500.0)
    assert cechy["C2"]["zwroty_netto_pln"] == pytest.approx(120.0)
    assert cechy["C5"]["stopa_zwrotow"] == 0.0


def test_udzial_transakcji_z_promocja_liczy_transakcje_a_nie_wartosc(con):
    cechy = wiersze(con)

    assert cechy["C1"]["udzial_transakcji_z_promocja"] == pytest.approx(1 / 2)
    assert cechy["C2"]["udzial_transakcji_z_promocja"] == pytest.approx(1 / 2)
    assert cechy["C5"]["udzial_transakcji_z_promocja"] == 0.0


def test_cechy_opisowe_z_kartoteki(con):
    cechy = wiersze(con)

    assert [(cechy[c]["pozyskany_online"], cechy[c]["karta_wykonawcy"]) for c in ("C1", "C2", "C5")] == [
        (False, False),
        (True, True),
        (True, False),
    ]


def test_wczesniejsze_t0_nie_widzi_pozniejszych_zakupow_ani_zwrotow(con):
    cechy = wiersze(con, date(2026, 9, 29))

    assert set(cechy) == {"C1", "C2", "C5"}
    assert cechy["C1"]["udzial_esklepu"] == 0.0
    assert cechy["C1"]["udzial_plytki_premium"] == 0.0
    assert cechy["C2"]["stopa_zwrotow"] == 0.0
    assert cechy["C2"]["r_dni"] == 4


def test_zapis_podmienia_tylko_wiersze_tego_samego_t0(con):
    zapisz_cechy(con, T0)
    zapisz_cechy(con, date(2026, 9, 29))
    zapisz_cechy(con, T0)

    liczby = con.execute("SELECT t0, count(*) FROM cechy_segmentacji GROUP BY t0 ORDER BY t0").fetchall()
    assert liczby == [(date(2026, 9, 29), 3), (T0, 3)]
    assert list(wczytaj_cechy(con, T0).index) == ["C1", "C2", "C5"]


def test_bez_tabeli_kont_technicznych_jest_blad(con):
    con.execute("DROP TABLE konta_techniczne")

    with pytest.raises(ValueError, match="konta_techniczne"):
        policz_cechy(con, T0)


def test_okno_zaczynajace_sie_przed_danymi_jest_bledem(con):
    with pytest.raises(ValueError, match="przed pierwszym dniem"):
        policz_cechy(con, date(2025, 12, 31))
