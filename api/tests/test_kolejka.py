"""Testy kolejki analityka (`ryzyko_bc/kolejka.py`) i jej endpointów w API: wybór dnia z eksploracją, pola ukryte
przed ekranem, decyzje analityków w bazie operacyjnej, ochrona kolejki z decyzjami."""

import importlib
import json
from datetime import date, datetime

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.adapters.db.polaczenie import polacz_operacje
from api.contexts_boundaries.ryzyko_bc import kolejka as kol
from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji

DZIEN = date(2026, 9, 30)
POLA_UKRYTE = {"p", "oczekiwana_strata", "eksploracja", "miejsce_w_rankingu", "wynik_surowy", "oplaca_sie_przeglad"}


def parametry(kolejka: int = 5, eksploracja: int = 2) -> ParametryDecyzji:
    return ParametryDecyzji(
        k_pln=100.0,
        l_pln={"zamowienie": 900.0, "zwrot": 400.0, "punkty": 100.0},
        koszt_przegladu_pln=10.0,
        skutecznosc=0.5,
        kolejka_dziennie=kolejka,
        pojemnosc_dziennie=kolejka + eksploracja,
        eksploracja_dziennie=eksploracja,
    )


def zdarzenia_dnia(n: int = 40) -> pd.DataFrame:
    """n zamówień jednego dnia; E00 ma p ponad progiem blokady (K / (L + K) = 0,1), reszta malejące p."""
    p = [0.5] + [0.09 - 0.002 * i for i in range(n - 1)]
    return pd.DataFrame(
        {
            "id_zdarzenia": [f"E{i:02d}" for i in range(n)],
            "typ_zdarzenia": "zamowienie",
            "dzien": DZIEN,
            "czas_lokalny": [datetime(2026, 9, 30, 10, i % 60) for i in range(n)],
            "p": p,
            "wynik_surowy": p,
        }
    )


# ----------------------------------------------------------------------------- wybór dnia


def test_lista_dnia_to_ranking_po_p_razy_l_i_eksploracja_z_przepuszczonych_na_losowych_miejscach():
    lista = kol.wybierz(zdarzenia_dnia(), parametry(), DZIEN)

    assert list(lista["pozycja"]) == list(range(1, 8))
    assert "E00" not in set(lista["id_zdarzenia"])  # blokada nie zajmuje miejsca na liście
    ranking = lista[~lista["eksploracja"]]
    assert list(ranking["id_zdarzenia"]) == ["E01", "E02", "E03", "E04", "E05"]
    assert list(ranking["miejsce_w_rankingu"]) == [1, 2, 3, 4, 5]
    eksploracja = lista[lista["eksploracja"]]
    assert len(eksploracja) == 2 and (eksploracja["decyzja"] == "przepusc").all()
    assert set(eksploracja["id_zdarzenia"]).isdisjoint({"E00", "E01", "E02", "E03", "E04", "E05"})


def test_eksploracja_zalezy_tylko_od_dnia_wiec_da_sie_ja_odtworzyc():
    a = kol.wybierz(zdarzenia_dnia(), parametry(), DZIEN)
    b = kol.wybierz(zdarzenia_dnia().sample(frac=1, random_state=3), parametry(), DZIEN)

    assert list(a["id_zdarzenia"]) == list(b["id_zdarzenia"])
    assert kol.ziarno_dnia(DZIEN) == 20260930


def test_dzien_kolejki_to_wczoraj_ale_nie_po_koncu_danych():
    assert kol.dzien_kolejki(date(2026, 12, 9), date(2026, 9, 30)) == date(2026, 9, 30)
    assert kol.dzien_kolejki(date(2026, 9, 15), date(2026, 9, 30)) == date(2026, 9, 14)


# ----------------------------------------------------------------------------- baza operacyjna


def wiersz_kolejki(pozycja: int, id_zdarzenia: str, eksploracja: bool = False) -> dict:
    return {
        "dzien": DZIEN,
        "pozycja": pozycja,
        "id_zdarzenia": id_zdarzenia,
        "eksploracja": eksploracja,
        "miejsce_w_rankingu": None if eksploracja else pozycja,
        "p": 0.3,
        "oczekiwana_strata": 270.0,
        "wynik_surowy": 0.4,
        "oplaca_sie_przeglad": True,
        "typ_zdarzenia": "zamowienie",
        "rodzaj_zdarzenia": "zamowienie",
        "kwota_pln": 1234.5,
        "metoda_platnosci": "blik",
        "czas_lokalny": datetime(2026, 9, 30, 21, 15),
        "powody": json.dumps(["kwota 1 234,50 zł", "płatność BLIK-iem", "nowe urządzenie dla tego konta"]),
        "graf": json.dumps({"wezly": [], "krawedzie": [], "obciete": False}),
        "wersja_modelu": "v4_kalibracja_typow",
        "ziarno_eksploracji": 20260930,
        "zbudowano": datetime(2026, 12, 9, 0, 30),
    }


@pytest.fixture
def operacje(tmp_path):
    sciezka = tmp_path / "operacje.duckdb"
    with polacz_operacje(sciezka) as con:
        kol.utworz_tabele(con)
        df = pd.DataFrame([wiersz_kolejki(1, "E1"), wiersz_kolejki(2, "E2", eksploracja=True)])
        con.register("_k", df)
        con.execute("INSERT INTO kolejka_analityka BY NAME SELECT * FROM _k")
    return sciezka


def test_kolejka_do_ekranu_nie_wydaje_pol_ukrytych(operacje):
    with polacz_operacje(operacje) as con:
        k = kol.kolejka(DZIEN, con)

    assert [z["id_zdarzenia"] for z in k["zgloszenia"]] == ["E1", "E2"]
    for z in k["zgloszenia"]:
        assert set(z) == set(kol.POLA_EKRANU) | {"decyzja"}
        assert not set(z) & POLA_UKRYTE
    assert k["zgloszenia"][0]["powody"][1] == "płatność BLIK-iem"


def test_decyzja_analityka_trafia_do_bazy_a_obowiazuje_ostatnia(operacje):
    with polacz_operacje(operacje) as con:
        kol.zapisz_decyzje("E1", "A1", "oszustwo", "  karta z innego kraju ", {"A1", "A2"}, con)
        kol.zapisz_decyzje("E1", "A2", "uczciwe", None, {"A1", "A2"}, con)
        k = kol.kolejka(DZIEN, con)
        zapisane = con.execute(
            "SELECT analityk, decyzja, powod, dzien_kolejki FROM decyzje_analitykow ORDER BY 1"
        ).fetchall()
        dni = kol.dni(con)

    assert zapisane == [("A1", "oszustwo", "karta z innego kraju", DZIEN), ("A2", "uczciwe", None, DZIEN)]
    assert k["zgloszenia"][0]["decyzja"]["decyzja"] == "uczciwe" and k["zdecydowane"] == 1
    assert dni == [{"dzien": DZIEN, "zgloszenia": 2, "zdecydowane": 1}]  # dwie decyzje o E1 to jedno zgłoszenie


def test_decyzja_wymaga_znanego_analityka_dozwolonej_decyzji_i_zdarzenia_z_kolejki(operacje):
    with polacz_operacje(operacje) as con:
        with pytest.raises(ValueError, match="Nieznany analityk"):
            kol.zapisz_decyzje("E1", "A9", "oszustwo", None, {"A1"}, con)
        with pytest.raises(ValueError, match="Decyzja"):
            kol.zapisz_decyzje("E1", "A1", "moze", None, {"A1"}, con)
        with pytest.raises(kol.BrakKolejki):
            kol.zapisz_decyzje("E999", "A1", "oszustwo", None, {"A1"}, con)


def test_dzien_z_kolejka_zostaje_a_kolejki_z_decyzjami_nie_podmieniamy(operacje):
    with polacz_operacje(operacje) as con:
        assert kol.zbuduj(DZIEN, operacje=con)["pominieto"] is True
        kol.zapisz_decyzje("E1", "A1", "oszustwo", None, {"A1"}, con)
        assert kol.zbuduj(DZIEN, operacje=con)["powod"] == "kolejka z decyzjami analityków"
        with pytest.raises(ValueError, match="nie podmieniamy"):
            kol.zbuduj(DZIEN, operacje=con, nadpisz=True)


# ----------------------------------------------------------------------------- API


@pytest.fixture
def klient(monkeypatch, operacje):
    monkeypatch.setenv("INNGEST_DEV", "1")
    monkeypatch.setenv("GLAZUREX_SCORE_ROZGRZEJ", "0")
    import api.main as modul

    modul = importlib.reload(modul)
    zrodlo = kol.ZrodloKolejki(operacje, analitycy=[{"id_analityka": "A1", "imie": "Karolina"}])
    modul.app.dependency_overrides[modul.zrodlo_kolejki] = lambda: zrodlo
    yield TestClient(modul.app)
    modul.app.dependency_overrides.clear()


def test_api_kolejki_daje_zgloszenia_bez_pol_ukrytych_i_zapisuje_decyzje(klient):
    odp = klient.get("/kolejka")
    assert odp.status_code == 200
    d = odp.json()
    assert d["dzien"] == "2026-09-30" and d["analitycy"] == [{"id_analityka": "A1", "imie": "Karolina"}]
    assert all(not set(z) & POLA_UKRYTE for z in d["zgloszenia"])
    assert "eksploracja" not in odp.text and "oczekiwana_strata" not in odp.text and "wynik_surowy" not in odp.text

    zapis = klient.post("/kolejka/E2/decyzja", json={"analityk": "A1", "decyzja": "oszustwo", "powod": "x"})
    assert zapis.status_code == 201
    assert zapis.json()["decyzja"] == "oszustwo" and zapis.json()["dzien_kolejki"] == "2026-09-30"
    assert klient.get("/kolejka/dni").json() == [{"dzien": "2026-09-30", "zgloszenia": 2, "zdecydowane": 1}]


def test_api_kolejki_odrzuca_zle_decyzje_i_nieznane_zdarzenia(klient):
    assert klient.post("/kolejka/E1/decyzja", json={"analityk": "A1", "decyzja": "moze"}).status_code == 422
    assert klient.post("/kolejka/E1/decyzja", json={"analityk": "A9", "decyzja": "uczciwe"}).status_code == 422
    assert klient.post("/kolejka/E999/decyzja", json={"analityk": "A1", "decyzja": "uczciwe"}).status_code == 404
    assert klient.get("/kolejka", params={"dzien": "2026-01-01"}).status_code == 404
