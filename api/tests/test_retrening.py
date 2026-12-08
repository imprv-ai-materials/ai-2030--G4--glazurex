"""Testy comiesięcznego retreningu (`versions/v4_retrening`, `ryzyko_bc/retrening.py`) i codziennego raportu
dojrzałości etykiet (`ryzyko_bc/dojrzalosc.py`) na małych bazach w pamięci; bez LightGBM i bez glazurex.duckdb."""

from datetime import date, datetime

import duckdb
import pandas as pd
import pytest

from api.adapters.db.polaczenie import polacz_operacje
from api.ai.fraud_model.versions.v4_retrening import model as retr
from api.contexts_boundaries.ryzyko_bc import dojrzalosc, kolejka, retrening

T = date(2026, 1, 1)


def test_okresy_retreningu_to_zdarzenia_starsze_niz_120_dni_a_kalibracja_ostatnie_92_dni_z_nich():
    o = retr.okresy(T)

    assert o["kalibracja"] == (date(2025, 6, 3), date(2025, 9, 3))
    assert o["uczenie"] == (date(2024, 1, 1), date(2025, 6, 3))
    assert (T - o["kalibracja"][1]).days == 120


def test_dzien_retreningu_to_1_dzien_miesiaca_nie_pozniej_niz_po_koncu_danych():
    koniec = date(2026, 9, 30)

    assert retrening.dzien_retreningu(date(2026, 12, 9), koniec) == date(2026, 10, 1)
    assert retrening.dzien_retreningu(date(2026, 8, 15), koniec) == date(2026, 8, 1)
    assert retrening.dzien_retreningu(date(2026, 12, 9), koniec, "2026-02") == date(2026, 2, 1)


def test_segmenty_ocen_dziela_okres_po_miesiacach():
    assert retr._segmenty(date(2026, 1, 15), date(2026, 3, 2)) == [
        (date(2026, 1, 15), date(2026, 2, 1)),
        (date(2026, 2, 1), date(2026, 3, 1)),
        (date(2026, 3, 1), date(2026, 3, 2)),
    ]


def test_model_z_retreningu_nie_wczyta_sie_dla_dnia_przed_pierwszym_retreningiem(monkeypatch):
    monkeypatch.setattr(retr, "opis_artefaktow", lambda: {"modele": {"2026-01-01": {}, "2026-02-01": {}}})

    with pytest.raises(retr.BrakModelu):
        retr.Model.wczytaj(date(2025, 12, 31))


def test_retrening_dzien_poza_1_dniem_miesiaca_to_blad():
    with pytest.raises(ValueError, match="1. dnia"):
        retr.retrenuj(date(2026, 1, 15))


# ----------------------------------------------------------------------------- etykiety z decyzji analityków


@pytest.fixture
def operacje(tmp_path):
    sciezka = tmp_path / "operacje.duckdb"
    with polacz_operacje(sciezka) as con:
        kolejka.utworz_tabele(con)
        con.execute("""
            INSERT INTO decyzje_analitykow (id_zdarzenia, dzien_kolejki, analityk, kiedy, decyzja, powod) VALUES
            ('E1', DATE '2025-05-01', 'A1', TIMESTAMP '2025-05-02 09:00', 'uczciwe', NULL),
            ('E1', DATE '2025-05-01', 'A2', TIMESTAMP '2025-05-02 10:00', 'oszustwo', 'ta sama karta'),
            ('E2', DATE '2025-05-01', 'A1', TIMESTAMP '2025-05-02 11:00', 'uczciwe', NULL),
            ('E3', DATE '2025-05-01', 'A1', TIMESTAMP '2026-01-01 00:00', 'oszustwo', 'po dniu retreningu')
            """)
    return sciezka


def test_retrening_bierze_ostatnia_decyzje_analityka_sprzed_dnia_retreningu(operacje):
    d = retr.decyzje_analitykow_przed(T, operacje)

    assert d[["id_zdarzenia", "decyzja"]].values.tolist() == [["E1", "oszustwo"], ["E2", "uczciwe"]]


def test_brak_bazy_operacyjnej_to_brak_decyzji(tmp_path):
    assert retr.decyzje_analitykow_przed(T, tmp_path / "nie_ma.duckdb").empty


def baza_zdarzen() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE ryzyko_zdarzenia AS SELECT * FROM (VALUES
            ('E1', TIMESTAMP '2025-05-01 10:00'), ('E2', TIMESTAMP '2025-05-01 11:00'),
            ('E3', TIMESTAMP '2025-05-01 12:00'), ('E4', TIMESTAMP '2025-05-01 13:00')
        ) t(id_zdarzenia, data_czas_utc);
        CREATE TABLE ryzyko_etykiety AS SELECT * FROM (VALUES
            ('E2', DATE '2025-06-01'), ('E4', DATE '2026-02-01')
        ) t(id_zdarzenia, data_etykiety);
        """)
    return con


def test_etykieta_to_etykieta_sprzed_T_albo_decyzja_oszustwo_a_uczciwe_nie_kasuje_etykiety(operacje):
    decyzje = retr.decyzje_analitykow_przed(T, operacje)
    y, opis = retr.etykiety_retreningu(baza_zdarzen(), date(2025, 5, 1), date(2025, 5, 2), T, decyzje)

    # E1: decyzja „oszustwo” sprzed T; E2: etykieta sprzed T mimo decyzji „uczciwe”;
    # E3: decyzja po T się nie liczy; E4: etykieta po T się nie liczy.
    assert y.to_dict() == {"E1": 1, "E2": 1, "E3": 0, "E4": 0}
    assert opis == {
        "z_ryzyko_etykiety": 1,
        "decyzje_oszustwo": 1,
        "decyzje_oszustwo_bez_etykiety": 1,
        "decyzje_uczciwe": 1,
        "decyzje_uczciwe_wbrew_etykiecie": 1,
        "razem": 2,
    }


def test_kontekst_uruchamia_retrening_wersji_w_osobnym_procesie(monkeypatch):
    wywolania = []

    class Wynik:
        stdout = 'log\n{"T": "2026-10-01", "pominieto": false}\n'

    monkeypatch.setattr(retrening.subprocess, "run", lambda polecenie, **_: wywolania.append(polecenie) or Wynik())

    assert retrening.retrenuj(date(2026, 10, 1)) == {"T": "2026-10-01", "pominieto": False}
    assert wywolania[0][1:] == ["-m", retrening.MODUL, "--miesiac", "2026-10"]


# ----------------------------------------------------------------------------- raport dojrzałości


def test_decyzje_analitykow_licza_sie_w_miesiacu_zdarzenia_raz_na_zdarzenie(tmp_path):
    with polacz_operacje(tmp_path / "o.duckdb") as con:
        kolejka.utworz_tabele(con)
        con.execute("""
            INSERT INTO kolejka_analityka (dzien, pozycja, id_zdarzenia, eksploracja, czas_lokalny) VALUES
            (DATE '2026-08-31', 1, 'E1', false, TIMESTAMP '2026-08-31 23:50'),
            (DATE '2026-09-01', 1, 'E2', true, TIMESTAMP '2026-09-01 08:00');
            INSERT INTO decyzje_analitykow (id_zdarzenia, dzien_kolejki, analityk, kiedy, decyzja) VALUES
            ('E1', DATE '2026-08-31', 'A1', TIMESTAMP '2026-09-01 09:00', 'uczciwe'),
            ('E1', DATE '2026-08-31', 'A2', TIMESTAMP '2026-09-01 10:00', 'oszustwo'),
            ('E2', DATE '2026-09-01', 'A1', TIMESTAMP '2026-09-02 09:00', 'uczciwe');
            """)
        d = dojrzalosc.decyzje_w_miesiacach(con).sort_values("miesiac")

    assert d.values.tolist() == [["2026-08", 1, 0], ["2026-09", 0, 1]]


def test_raport_z_tego_samego_dnia_zastepuje_wczesniejszy(tmp_path):
    tabele = {
        "miesiace": pd.DataFrame([{"miesiac": "2026-09", "obserwowane": 24, "szacunek": 86.2}]),
        "typy": pd.DataFrame([{"miesiac": "2026-09", "typ": "blik", "obserwowane": 10}]),
        "krzywe": pd.DataFrame([{"typ": "blik", "dni": 120, "odsetek": 1.0, "etykiety_bazy": 300}]),
    }
    dzien, odciecie = date(2026, 12, 9), date(2026, 9, 30)
    with polacz_operacje(tmp_path / "o.duckdb") as con:
        dojrzalosc.zapisz(con, dzien, odciecie, tabele, datetime(2026, 12, 9, 6))
        tabele["miesiace"].loc[0, "obserwowane"] = 25
        dojrzalosc.zapisz(con, dzien, odciecie, tabele, datetime(2026, 12, 9, 7))
        wiersze = con.execute("SELECT miesiac, obserwowane, utworzono FROM dojrzalosc_miesiace").fetchall()

    assert wiersze == [("2026-09", 25, datetime(2026, 12, 9, 7))]
