"""Cechy zdarzeń ryzyka (api/api/ai/fraud_model/cechy): okna, „tylko przed zdarzeniem”, kod 59 i konto zdarzenia.

Miniatura bazy ma tylko kolumny, których używają zapytania cech, oraz kolumny z decyzjami, żeby sprawdzić, że cechy
ich nie czytają. Styczeń 2024: czas lokalny = UTC + 1 h, więc `data_czas_utc` zdarzeń jest o godzinę wcześniejszy niż
czas lokalny w komentarzach.
"""

from datetime import date, datetime

import duckdb
import numpy as np
import pandas as pd
import pytest

from api.ai.fraud_model.cechy.zapis import KOLUMNY, opis_kolumn, policz_cechy, zapisz_cechy


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE esklep_konta AS SELECT * FROM (VALUES
            ('K1', DATE '2023-06-01', 'aktywne'),
            ('K2', DATE '2024-01-10', 'zablokowane'),
            ('K3', DATE '2024-01-15', 'zablokowane'),   -- w kartotece założone po pierwszym zamówieniu
            ('K4', DATE '2023-01-01', 'aktywne')
        ) t(id_konta, data_zalozenia, status)
    """)
    con.execute("""
        CREATE TABLE club_czlonkowie AS SELECT * FROM (VALUES
            ('C1', DATE '2020-05-05', 'aktywny', 100),
            ('C2', DATE '2024-02-01', 'aktywny', 0)      -- rejestracja po pierwszej operacji
        ) t(id_czlonka, data_rejestracji, status, punkty_saldo)
    """)
    con.execute("""
        CREATE TABLE esklep_adresy AS SELECT * FROM (VALUES
            ('A_DOM1', 'dom'), ('A_PACZ1', 'paczkomat'), ('A_PACZ2', 'paczkomat')
        ) t(id_adresu, typ)
    """)
    con.execute("""
        CREATE TABLE esklep_zamowienia AS SELECT * FROM (VALUES
            ('Z0', 'K1', TIMESTAMP '2023-11-01 12:00:00', 200.0, 'D1', 'A_DOM1', 'karta', 'zrealizowane'),
            ('Z9', 'K4', TIMESTAMP '2023-12-31 23:30:00', 90.0, 'D5', 'A_DOM1', 'karta', 'zrealizowane'),
            ('Z8', 'K4', TIMESTAMP '2024-01-01 00:10:00', 80.0, 'D5', 'A_DOM1', 'przelew', 'zrealizowane'),
            ('Z1', 'K1', TIMESTAMP '2024-01-10 10:00:00', 100.0, 'D1', 'A_DOM1', 'karta', 'zrealizowane'),
            ('Z2', 'K1', TIMESTAMP '2024-01-10 10:30:00', 300.0, 'D1', 'A_PACZ1', 'blik', 'zrealizowane'),
            ('Z3', 'K2', TIMESTAMP '2024-01-10 11:00:00', 2500.0, 'D1', 'A_PACZ2', 'karta', 'anulowane'),
            ('Z5', 'K1', TIMESTAMP '2024-01-10 11:30:00', 50.0, 'D1', NULL, 'karta', 'zrealizowane'),
            ('Z4', 'K1', TIMESTAMP '2024-01-11 10:00:01', 1000.0, 'D2', 'A_PACZ1', 'przelew', 'chargeback'),
            ('Z6', 'K3', TIMESTAMP '2024-01-12 09:00:00', 400.0, 'D4', 'A_DOM1', 'przelew', 'zrealizowane'),
            ('Z7', 'K3', TIMESTAMP '2024-01-14 09:00:00', 400.0, 'D4', 'A_PACZ2', 'przelew', 'zrealizowane')
        ) t(id_zamowienia, id_konta, data_czas, wartosc_brutto, id_urzadzenia, id_adresu_dostawy, metoda_platnosci,
            status_zamowienia)
    """)
    con.execute("""
        CREATE TABLE ryzyko_zdarzenia AS SELECT * REPLACE (data_czas_utc::TIMESTAMP AS data_czas_utc) FROM (VALUES
            ('E16', 'zamowienie', 'Z8', 'K4', NULL, '2023-12-31 23:10:00', 80.0, 'przelew', 'D5', 'A_DOM1'),
            ('E01', 'zamowienie', 'Z1', 'K1', 'C1', '2024-01-10 09:00:00', 100.0, 'karta', 'D1', 'A_DOM1'),
            ('E02', 'zamowienie', 'Z2', 'K1', 'C1', '2024-01-10 09:30:00', 300.0, 'blik', 'D1', 'A_PACZ1'),
            ('E03', 'zamowienie', 'Z3', 'K2', NULL, '2024-01-10 10:00:00', 2500.0, 'karta', 'D1', 'A_PACZ2'),
            ('E04', 'punkty', 'PK1', 'K1', 'C1', '2024-01-10 10:00:00', 50.0, NULL, 'D1', NULL),
            ('E06', 'zamowienie', 'Z5', 'K1', 'C1', '2024-01-10 10:30:00', 50.0, 'karta', 'D1', NULL),
            ('E08', 'punkty', 'PK2', 'K1', 'C1', '2024-01-10 19:00:00', 150.0, NULL, 'D3', NULL),
            ('E05', 'zamowienie', 'Z4', 'K1', 'C1', '2024-01-11 09:00:01', 1000.0, 'przelew', 'D2', 'A_PACZ1'),
            ('E07', 'zwrot', 'ZW1', 'K1', 'C1', '2024-01-12 12:00:00', 123.0, NULL, 'D1', NULL),
            ('E09', 'punkty', 'PK3', 'K1', 'C1', '2024-01-02 11:00:00', 50.0, NULL, 'D3', NULL),
            ('E12', 'punkty', 'PK6', 'K1', 'C1', '2024-01-03 11:00:00', 50.0, NULL, 'D3', NULL),
            ('E10', 'punkty', 'PK4', 'K1', 'C1', '2024-02-20 11:00:00', 100.0, NULL, 'D3', NULL),
            ('E11', 'punkty', 'PK5', 'K1', 'C1', '2024-03-05 11:00:00', 100.0, NULL, 'D3', NULL),
            ('E13', 'punkty', 'PK7', NULL, 'C2', '2024-01-20 11:00:00', 10.0, NULL, NULL, NULL),
            ('E14', 'zamowienie', 'Z6', 'K3', NULL, '2024-01-12 08:00:00', 400.0, 'przelew', 'D4', 'A_DOM1'),
            ('E15', 'zamowienie', 'Z7', 'K3', NULL, '2024-01-14 08:00:00', 400.0, 'przelew', 'D4', 'A_PACZ2')
        ) t(id_zdarzenia, typ_zdarzenia, id_zrodla, id_konta, id_czlonka, data_czas_utc, kwota_pln, metoda_platnosci,
            id_urzadzenia, id_adresu_dostawy)
    """)
    # decyzje o zdarzeniach: cechy nie mogą ich czytać (test_cechy_nie_zaleza_od_decyzji_o_zdarzeniach)
    con.execute("""
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN reguly_trafione VARCHAR;
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN decyzja_regul VARCHAR DEFAULT 'przepusc';
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN przegladniete BOOLEAN DEFAULT false;
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN decyzja_analityka VARCHAR DEFAULT 'brak';
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN id_analityka VARCHAR;
        ALTER TABLE ryzyko_zdarzenia ADD COLUMN czas_przegladu_min DOUBLE;
        UPDATE ryzyko_zdarzenia SET reguly_trafione = 'R02', decyzja_regul = 'kolejka' WHERE id_zdarzenia = 'E02';
        UPDATE ryzyko_zdarzenia SET reguly_trafione = 'R01', decyzja_regul = 'blokada' WHERE id_zdarzenia = 'E03';
        UPDATE ryzyko_zdarzenia SET reguly_trafione = 'R08', decyzja_regul = 'kolejka' WHERE id_zdarzenia = 'E07';
    """)
    con.execute("""
        CREATE TABLE club_punkty_operacje AS SELECT * FROM (VALUES
            ('PK8', 'C1', TIMESTAMP '2024-01-09 12:00:00', 'korekta', 25, NULL, NULL),   -- korekta nie jest zdarzeniem
            ('PK3', 'C1', TIMESTAMP '2024-01-02 12:00:00', 'polecenie', 1000, 501, 'D3'),
            ('PK6', 'C1', TIMESTAMP '2024-01-03 12:00:00', 'polecenie', 1000, NULL, 'D3'),
            ('PK1', 'C1', TIMESTAMP '2024-01-10 11:00:00', 'wymiana', -1000, NULL, 'D1'),
            ('PK2', 'C1', TIMESTAMP '2024-01-10 20:00:00', 'wymiana', -3000, NULL, 'D3'),
            ('PK7', 'C2', TIMESTAMP '2024-01-20 12:00:00', 'opinia', 200, NULL, NULL),
            ('PK4', 'C1', TIMESTAMP '2024-02-20 12:00:00', 'wymiana', -2000, NULL, 'D3'),
            ('PK5', 'C1', TIMESTAMP '2024-03-05 12:00:00', 'wymiana', -2000, NULL, 'D3')
        ) t(id_operacji, id_czlonka, data_czas, typ, punkty, id_zamowienia_weryfikujacego, id_urzadzenia)
    """)
    con.execute("""
        CREATE TABLE sprzedaz_transakcje AS SELECT * FROM (VALUES
            (501, 'C9', TIMESTAMP '2024-03-01 10:00:00', NULL)
        ) t(id_transakcji, id_czlonka, data_czas, id_zamowienia)
    """)
    con.execute("""
        CREATE TABLE zwroty AS SELECT * FROM (VALUES
            ('ZW0', NULL, 'Z0', 'e-sklep', DATE '2023-11-05', 50.0, DATE '2023-11-09', 'ok'),
            ('ZWS', 77, NULL, 'salon', DATE '2023-12-01', 500.0, DATE '2023-12-01', 'ok'),   -- zwrot w salonie
            ('ZW1', NULL, 'Z1', 'e-sklep', DATE '2024-01-12', 100.0, DATE '2024-01-15', 'ok')
        ) t(id_zwrotu, id_transakcji, id_zamowienia, kanal, data_zgloszenia, wartosc_netto, data_przyjecia,
            wynik_inspekcji)
    """)
    con.execute("""
        CREATE TABLE platnosci AS SELECT * FROM (VALUES
            ('PL0', 'Z1', 'X9', 'karta', TIMESTAMP '2024-01-10 09:58:00', 'odmowa', '05'),
            ('PL1', 'Z1', 'X1', 'karta', TIMESTAMP '2024-01-10 09:59:00', 'ok', NULL),
            ('PL2', 'Z2', NULL, 'blik', TIMESTAMP '2024-01-10 10:29:00', 'ok', NULL),
            ('PL3', 'Z3', 'X2', 'karta', TIMESTAMP '2024-01-10 10:58:00', 'odmowa', '51'),
            ('PL4', 'Z3', 'X3', 'karta', TIMESTAMP '2024-01-10 10:59:00', 'odmowa', '59'),   -- blokada reguł
            ('PL5', 'Z5', 'X5', 'karta', TIMESTAMP '2024-01-10 10:59:30', 'odmowa', '05'),   -- Z5 złożone 11:30
            ('PL6', 'Z5', 'X5', 'karta', TIMESTAMP '2024-01-10 11:29:00', 'ok', NULL)
        ) t(id_platnosci, id_zamowienia, id_karty, metoda, data_czas, wynik, kod_odmowy)
    """)
    yield con
    con.close()


def _python(wartosc):
    """Pusta wartość (None, NaN, pd.NA) -> None, typy numpy -> zwykłe typy Pythona, żeby porównania były proste."""
    if wartosc is None or (not isinstance(wartosc, str) and pd.isna(wartosc)):
        return None
    return wartosc.item() if isinstance(wartosc, np.generic) else wartosc


def cechy(con) -> dict[str, dict]:
    wiersze = policz_cechy(con).set_index("id_zdarzenia").to_dict("index")
    return {klucz: {k: _python(v) for k, v in wiersz.items()} for klucz, wiersz in wiersze.items()}


def test_kolumny_tabeli_w_kolejnosci_katalogu_a_kazda_ma_jednozdaniowy_opis():
    assert KOLUMNY == tuple(opis_kolumn())
    assert KOLUMNY[:2] == ("id_zdarzenia", "czas_lokalny")
    for nazwa, kolumna in opis_kolumn().items():
        opis = kolumna["opis"].strip()
        assert opis.endswith("."), nazwa
        assert opis.count(". ") == 0, f"{nazwa}: opis ma więcej niż jedno zdanie"
        assert kolumna["grupa"] in {"klucz", "zdarzenie", "predkosc", "historia_konta", "typ"}


def test_jeden_wiersz_na_zdarzenie_od_2024_w_czasie_lokalnym(con):
    df = policz_cechy(con)

    assert tuple(df.columns) == KOLUMNY
    assert df["id_zdarzenia"].is_unique
    assert len(df) == 16
    # 2023-12-31 23:10 UTC to 2024-01-01 00:10 czasu lokalnego, więc zdarzenie jest w tabeli
    e16 = df.set_index("id_zdarzenia").loc["E16"]
    assert e16["czas_lokalny"] == datetime(2024, 1, 1, 0, 10)
    assert e16["godzina_lokalna"] == 0


def test_pola_zdarzenia(con):
    c = cechy(con)

    assert c["E01"]["typ_zdarzenia"] == "zamowienie"
    assert c["E01"]["rodzaj_zdarzenia"] == "zamowienie"
    assert c["E04"]["rodzaj_zdarzenia"] == "wymiana"
    assert c["E09"]["rodzaj_zdarzenia"] == "polecenie"
    assert c["E13"]["rodzaj_zdarzenia"] == "opinia"
    assert c["E07"]["rodzaj_zdarzenia"] == "zwrot"
    assert c["E01"]["kwota_pln"] == 100.0
    assert c["E01"]["metoda_platnosci"] == "karta"
    assert c["E04"]["metoda_platnosci"] is None
    assert c["E01"]["godzina_lokalna"] == 10
    assert c["E08"]["godzina_lokalna"] == 20


def test_zamowienia_z_urzadzenia_licza_tylko_wczesniejsze_i_granica_okna_jest_wlaczna(con):
    c = cechy(con)

    # E03 o 11:00: Z1 dokładnie godzinę wcześniej (granica okna należy do okna) i Z2 o 10:30
    assert (c["E03"]["zamowienia_urzadzenia_1h"], c["E03"]["zamowienia_urzadzenia_24h"]) == (2, 2)
    # E04 o 11:00, w tej samej chwili co Z3: równoczesne zamówienie nie jest „przed”
    assert (c["E04"]["zamowienia_urzadzenia_1h"], c["E04"]["zamowienia_urzadzenia_24h"]) == (2, 2)
    # E06 o 11:30: w godzinie Z2 (10:30) i Z3; w 24 h także Z1
    assert (c["E06"]["zamowienia_urzadzenia_1h"], c["E06"]["zamowienia_urzadzenia_24h"]) == (2, 3)
    # samo zamówienie się nie liczy
    assert c["E01"]["zamowienia_urzadzenia_1h"] == 0
    # E16 o 00:10 1 stycznia 2024: zamówienie z 2023-12-31 23:30 (sprzed zdarzeń ryzyka) też się liczy
    assert c["E16"]["zamowienia_urzadzenia_1h"] == 1
    # bez urządzenia cecha jest pusta
    assert c["E13"]["zamowienia_urzadzenia_1h"] is None
    assert c["E13"]["zamowienia_urzadzenia_24h"] is None


def test_konta_na_urzadzeniu_licza_konto_zdarzenia_tylko_przy_zamowieniu_i_zwrocie(con):
    c = cechy(con)

    assert c["E01"]["konta_urzadzenia_7d"] == 1  # tylko własne konto
    assert c["E03"]["konta_urzadzenia_7d"] == 2  # K1 wcześniej i własne K2
    assert c["E04"]["konta_urzadzenia_7d"] == 1  # operacja punktowa: tylko K1; K2 w tej samej chwili się nie liczy
    assert c["E07"]["konta_urzadzenia_7d"] == 2  # zwrot: K1 i K2 z ostatnich 7 dni
    assert c["E08"]["konta_urzadzenia_7d"] == 0  # urządzenie bez zamówień i zwrotów
    assert c["E13"]["konta_urzadzenia_7d"] is None


def test_karty_na_koncie_licza_proby_zablokowane_i_samego_zamowienia_ale_nie_zamowien_pozniejszych(con):
    c = cechy(con)

    assert c["E01"]["karty_konta_24h"] == 2  # X9 i X1 z prób za samo zamówienie
    assert c["E02"]["karty_konta_24h"] == 2  # X9, X1; BLIK nie ma karty
    assert c["E03"]["karty_konta_24h"] == 2  # X2 i X3 z próby zablokowanej (kod 59): kartę podał klient
    assert c["E06"]["karty_konta_24h"] == 3  # X9, X1 i X5 z prób za samo zamówienie
    assert c["E05"]["karty_konta_24h"] == 1  # próby Z1 sprzed ponad 24 h wypadają z okna
    assert c["E07"]["karty_konta_24h"] == 0
    assert c["E04"]["karty_konta_24h"] is None  # operacja punktowa


def test_odmowy_banku_bez_kodu_59_i_bez_prob_za_zamowienia_zlozone_po_zdarzeniu(con):
    c = cechy(con)

    assert c["E01"]["odmowy_urzadzenia_60min"] == 1  # PL0 za samo zamówienie
    assert c["E02"]["odmowy_urzadzenia_60min"] == 1  # PL0 za wcześniejsze Z1
    # E03: PL3 (51) tak; PL4 to kod 59, czyli blokada reguł; PL5 płaci za Z5 złożone dopiero o 11:30
    assert c["E03"]["odmowy_urzadzenia_60min"] == 1
    # E04: Z3 złożone w tej samej chwili co E04, więc jego próby jeszcze nie należą do historii
    assert c["E04"]["odmowy_urzadzenia_60min"] == 0
    # E06: PL3 (Z3 złożone przed E06) i PL5 za samo zamówienie
    assert c["E06"]["odmowy_urzadzenia_60min"] == 2
    assert c["E13"]["odmowy_urzadzenia_60min"] is None


def test_wiek_konta_od_zalozenia_albo_od_pierwszej_aktywnosci_gdy_kartoteka_podaje_pozniejsza(con):
    c = cechy(con)

    assert c["E01"]["wiek_konta_dni"] == (date(2024, 1, 10) - date(2023, 6, 1)).days
    assert c["E03"]["wiek_konta_dni"] == 0
    # operacja punktowa: wiek członkostwa w Club
    assert c["E04"]["wiek_konta_dni"] == (date(2024, 1, 10) - date(2020, 5, 5)).days
    # K3 założone w kartotece 2024-01-15, a pierwsze zamówienie 2024-01-12
    assert c["E14"]["wiek_konta_dni"] == 0
    assert c["E15"]["wiek_konta_dni"] == 2
    # C2 zarejestrowany 2024-02-01, a pierwsza operacja 2024-01-20
    assert c["E13"]["wiek_konta_dni"] == 0


def test_historia_konta_e_sklepu_nie_miesza_sie_z_operacjami_punktowymi(con):
    c = cechy(con)

    assert c["E01"]["wczesniejsze_zdarzenia_konta"] == 2  # Z0 i zwrot ZW0 z 2023
    assert c["E05"]["wczesniejsze_zdarzenia_konta"] == 5  # Z0, ZW0, Z1, Z2, Z5; operacje C1 nie
    assert c["E07"]["wczesniejsze_zdarzenia_konta"] == 6
    assert c["E04"]["wczesniejsze_zdarzenia_konta"] == 2  # polecenia PK3 i PK6; korekta PK8 nie
    assert c["E03"]["wczesniejsze_zdarzenia_konta"] == 0


def test_kwota_do_mediany_wczesniejszych_zdarzen_tego_samego_rodzaju(con):
    c = cechy(con)

    assert c["E01"]["kwota_do_mediany_konta"] == pytest.approx(100 / 200)
    assert c["E02"]["kwota_do_mediany_konta"] == pytest.approx(300 / 150)
    assert c["E05"]["kwota_do_mediany_konta"] == pytest.approx(1000 / 150)  # mediana z 200, 100, 300, 50
    assert c["E07"]["kwota_do_mediany_konta"] == pytest.approx(123 / 61.5)  # zwrot wobec zwrotu z 2023 (50 netto)
    assert c["E08"]["kwota_do_mediany_konta"] == pytest.approx(150 / 50)  # wymiana wobec wymiany
    assert c["E12"]["kwota_do_mediany_konta"] == pytest.approx(1.0)
    assert c["E04"]["kwota_do_mediany_konta"] is None  # pierwsza wymiana członka
    assert c["E03"]["kwota_do_mediany_konta"] is None  # konto bez historii


def test_nowe_urzadzenie_konta(con):
    c = cechy(con)

    assert c["E01"]["nowe_urzadzenie_konta"] is False  # D1 z zamówienia Z0
    assert c["E05"]["nowe_urzadzenie_konta"] is True  # D2 pierwszy raz na K1
    assert c["E04"]["nowe_urzadzenie_konta"] is True  # członek C1 wcześniej tylko z D3
    assert c["E08"]["nowe_urzadzenie_konta"] is False
    assert c["E03"]["nowe_urzadzenie_konta"] is None  # konto bez historii
    assert c["E13"]["nowe_urzadzenie_konta"] is None  # bez urządzenia


def test_zmiana_adresu_na_paczkomat(con):
    c = cechy(con)

    assert c["E01"]["zmiana_adresu_na_paczkomat"] is False  # dom, jak wcześniej
    assert c["E02"]["zmiana_adresu_na_paczkomat"] is True  # pierwszy raz paczkomat A_PACZ1
    assert c["E05"]["zmiana_adresu_na_paczkomat"] is False  # A_PACZ1 już był
    assert c["E06"]["zmiana_adresu_na_paczkomat"] is False  # odbiór w salonie, bez adresu
    assert c["E15"]["zmiana_adresu_na_paczkomat"] is True
    assert c["E03"]["zmiana_adresu_na_paczkomat"] is None  # konto bez wcześniejszych dostaw
    assert c["E07"]["zmiana_adresu_na_paczkomat"] is None  # zwrot


def test_zwroty_konta_w_90_dniach(con):
    c = cechy(con)

    assert c["E01"]["zwroty_konta_90d"] == 1  # ZW0 z 2023-11-05
    assert c["E07"]["zwroty_konta_90d"] == 1  # sam zwrot się nie liczy
    assert c["E03"]["zwroty_konta_90d"] == 0
    assert c["E04"]["zwroty_konta_90d"] is None


def test_wymiany_punktow_czlonka_w_24h(con):
    c = cechy(con)

    assert c["E06"]["wymiany_punktow_czlonka_24h"] == 1  # zamówienie konta członka C1, PK1 o 11:00
    assert c["E08"]["wymiany_punktow_czlonka_24h"] == 1
    assert c["E07"]["wymiany_punktow_czlonka_24h"] == 0  # PK2 ponad 24 h wcześniej
    assert c["E02"]["wymiany_punktow_czlonka_24h"] == 0
    assert c["E03"]["wymiany_punktow_czlonka_24h"] is None  # konto bez członka Club


def test_polecenia_bez_weryfikacji_tylko_po_46_dniach_i_wedlug_stanu_w_chwili_zdarzenia(con):
    c = cechy(con)

    assert c["E01"]["polecenia_czlonka_bez_weryfikacji"] == 0  # polecenia za świeże
    assert c["E10"]["polecenia_czlonka_bez_weryfikacji"] == 2  # PK3 zweryfikowane dopiero 2024-03-01, PK6 wcale
    assert c["E11"]["polecenia_czlonka_bez_weryfikacji"] == 1  # PK3 już zweryfikowane
    assert c["E13"]["polecenia_czlonka_bez_weryfikacji"] == 0
    assert c["E03"]["polecenia_czlonka_bez_weryfikacji"] is None


def test_cechy_nie_zaleza_od_decyzji_o_zdarzeniach(con):
    przed = policz_cechy(con)
    con.execute("""
        UPDATE ryzyko_zdarzenia SET reguly_trafione = 'R99', decyzja_regul = 'blokada', przegladniete = true,
            decyzja_analityka = 'odrzuc', id_analityka = 'A1', czas_przegladu_min = 5;
        UPDATE platnosci SET wynik = 'ok', kod_odmowy = NULL WHERE kod_odmowy = '59';
        UPDATE esklep_zamowienia SET status_zamowienia = 'anulowane';
        UPDATE esklep_konta SET status = 'usuniete';
        UPDATE club_czlonkowie SET status = 'zablokowany', punkty_saldo = 0;
        UPDATE zwroty SET data_przyjecia = NULL, wynik_inspekcji = NULL;
    """)

    po = policz_cechy(con)

    assert przed.equals(po)


def test_zapis_tabeli_z_komentarzami_z_katalogu(con):
    liczba = zapisz_cechy(con)

    assert liczba == 16
    kolumny = con.execute(
        "SELECT column_name, comment FROM duckdb_columns() WHERE table_name = 'cechy_zdarzen' ORDER BY column_index"
    ).fetchall()
    assert tuple(k for k, _ in kolumny) == KOLUMNY
    assert all(komentarz for _, komentarz in kolumny)
    assert con.execute("SELECT comment FROM duckdb_tables() WHERE table_name = 'cechy_zdarzen'").fetchone()[0]
    # drugi zapis podmienia tabelę, a nie dopisuje wiersze
    assert zapisz_cechy(con) == 16
