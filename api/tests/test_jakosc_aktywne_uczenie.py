"""Active learning wad płytek (`contexts_boundaries/jakosc_bc/`): wybór, stanowisko oceny, symulacja Haliny i przepływ
rundy na podróbkach Label Studio i modelu, bez data/ i bez Dockera."""

import math
import re

import duckdb
import numpy as np
import pandas as pd
import pytest

from api.ai.wady_model.base import KLASY
from api.contexts_boundaries.jakosc_bc import aktywne_uczenie as al
from api.contexts_boundaries.jakosc_bc import stanowisko_oceny as st
from api.contexts_boundaries.jakosc_bc import symulacja_haliny as sh


def _oceny(entropie: list[float]) -> pd.DataFrame:
    return pd.DataFrame({"id_zdjecia": [f"IMG-{i:06d}" for i in range(len(entropie))], "entropia": entropie})


def test_entropia():
    p = np.array([[1 / 6] * 6, [1.0, 0, 0, 0, 0, 0]])
    assert al.entropia(p) == pytest.approx([math.log(6), 0.0])


def test_wybierz_entropia_tylko_kandydaci_i_remis_po_id():
    oceny = _oceny([0.1, 1.5, 1.5, 1.7, 0.9])
    kandydaci = {"IMG-000000", "IMG-000001", "IMG-000002", "IMG-000004"}  # IMG-000003 już wybrane albo z partii test_B
    wynik = al.wybierz("entropia", oceny, kandydaci, ziarno=0, runda=1, n=3)
    assert wynik["id_zdjecia"].tolist() == ["IMG-000001", "IMG-000002", "IMG-000004"]
    assert wynik["pozycja"].tolist() == [1, 2, 3]


def test_wybierz_losowo_powtarzalnie_i_inaczej_w_rundach():
    oceny = _oceny(list(np.linspace(0, 1, 50)))
    kandydaci = set(oceny["id_zdjecia"][:40])
    a = al.wybierz("losowo", oceny, kandydaci, ziarno=0, runda=1, n=10)
    b = al.wybierz("losowo", oceny.sample(frac=1, random_state=3), kandydaci, ziarno=0, runda=1, n=10)
    c = al.wybierz("losowo", oceny, kandydaci, ziarno=0, runda=2, n=10)
    assert a["id_zdjecia"].tolist() == b["id_zdjecia"].tolist()  # kolejność wierszy nie ma znaczenia
    assert a["id_zdjecia"].tolist() != c["id_zdjecia"].tolist()
    assert set(a["id_zdjecia"]) <= kandydaci and a["id_zdjecia"].is_unique
    with pytest.raises(ValueError):
        al.wybierz("losowo", oceny, kandydaci, ziarno=0, runda=1, n=41)


def test_konfiguracja_ma_osiem_odpowiedzi_z_kodami():
    aliasy = re.findall(r'alias="([a-z_]+)"', st.KONFIGURACJA)
    assert tuple(aliasy) == st.WERDYKTY == (*KLASY, "inna_wada", "nie_wiem")


def test_zadanie_i_werdykt():
    p = {k: 0.0 for k in KLASY} | {"pekniecie": 0.7, "ok": 0.3}
    wiersz = {"id_zdjecia": "IMG-000007", "sciezka": "data/obrazy/pula/IMG-000007.jpg", "linia": 3, "strumien": "tasma"}
    z = st.zadanie(wiersz, p, "v2 (ziarno 0)", "entropia_ziarno_0", 1)
    assert z["data"]["obraz"] == "/data/local-files/?d=pula%2FIMG-000007.jpg"
    assert z["predictions"][0]["result"][0]["value"]["choices"] == ["pekniecie"]
    assert z["predictions"][0]["score"] == pytest.approx(0.7) and "pęknięcie 70%" in z["data"]["podpowiedz"]
    zadanie_ls = {
        "id": 5,
        "annotations": [
            {"id": 1, "updated_at": "2026-12-10T08:00", "was_cancelled": False, "result": st.wynik_wyboru("ok")},
            {"id": 2, "updated_at": "2026-12-10T09:00", "was_cancelled": False, "result": st.wynik_wyboru("nie_wiem")},
            {"id": 3, "updated_at": "2026-12-10T10:00", "was_cancelled": True, "result": []},
        ],
    }
    assert st.werdykt(zadanie_ls)["werdykt"] == "nie_wiem"
    assert st.werdykt({"id": 6, "annotations": []}) is None
    with pytest.raises(ValueError):
        st.wynik_wyboru("naklucie_szkliwa")


def _baza_haliny(liczba: int = 300) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute("CREATE SCHEMA zamkniete")
    odpowiedzi = list(st.WERDYKTY)
    con.execute(
        "CREATE TABLE zamkniete.oceny_haliny_pula AS SELECT * FROM (VALUES "
        + ", ".join(f"('IMG-{i:06d}', 'IMG-{i:06d}.jpg', '{odpowiedzi[i % 8]}')" for i in range(liczba))
        + ") t(id_zdjecia, plik, etykieta_haliny)"
    )
    return con


def test_oceny_haliny_tylko_dla_wskazanych_zdjec():
    con = _baza_haliny()
    oceny = sh.oceny_haliny(["IMG-000001", "IMG-000010"], con)
    assert oceny == {"IMG-000001": st.WERDYKTY[1], "IMG-000010": st.WERDYKTY[2]}
    with pytest.raises(ValueError):
        sh.oceny_haliny([], con)
    with pytest.raises(ValueError):
        sh.oceny_haliny([f"IMG-{i:06d}" for i in range(101)], con)  # więcej niż jedna runda
    with pytest.raises(ValueError):
        sh.oceny_haliny(["IMG-999999"], con)


class FalszywyKlient:
    """Label Studio w pamięci: import zadań, anotacje, lista zadań i użytkowników."""

    def __init__(self):
        self.zadania_ls: dict[int, dict] = {}

    def importuj(self, id_projektu, zadania):
        numery = []
        for z in zadania:
            numer = len(self.zadania_ls) + 1
            self.zadania_ls[numer] = {
                "id": numer,
                "data": z["data"],
                "predictions": z["predictions"],
                "annotations": [],
            }
            numery.append(numer)
        return numery

    def zadania(self, id_projektu):
        return list(self.zadania_ls.values())

    def dodaj_anotacje(self, id_zadania, wynik, id_uzytkownika=None):
        a = self.zadania_ls[id_zadania]["annotations"]
        a.append({"id": 100 + id_zadania, "result": wynik, "completed_by": id_uzytkownika, "updated_at": "t"})

    def uzytkownicy(self):
        return [{"id": 2, "email": st.HALINA["email"]}]


class FalszywyModel:
    def prawdopodobienstwa(self, zdjecia):
        los = np.random.default_rng(len(zdjecia))
        p = los.dirichlet(np.ones(len(KLASY)), size=len(zdjecia))
        return p


def test_runda_od_wyboru_do_douczania(monkeypatch, tmp_path):
    monkeypatch.setenv("GLAZUREX_JAKOSC_OPERACJE", str(tmp_path / "jakosc.duckdb"))
    monkeypatch.setattr(al, "NA_RUNDE", 20)
    pula = pd.DataFrame(
        {
            "id_zdjecia": [f"IMG-{i:06d}" for i in range(300)],
            "sciezka": [f"data/obrazy/pula/IMG-{i:06d}.jpg" for i in range(300)],
            "linia": [1 + i % 3 for i in range(300)],
            "strumien": ["tasma"] * 300,
            "id_partii": ["P"] * 300,
            "partia_test_b": [i < 30 for i in range(300)],
        }
    )
    monkeypatch.setattr(al, "pula", lambda con=None: pula)
    monkeypatch.setattr(al.zdjecia, "wczytaj_rgb", lambda sciezka: np.zeros((4, 4, 3), np.uint8))
    monkeypatch.setattr(al.wczytanie, "wczytaj", lambda *a, **k: FalszywyModel())
    baza_haliny = _baza_haliny()
    monkeypatch.setattr(sh, "polacz", lambda: baza_haliny)
    douczone = []

    def falszywe_douczanie(strategia, ziarno, runda):
        with al.polacz_tabele() as con:
            n = con.execute(
                "SELECT count(*) FROM al_anotacje WHERE przebieg = ? AND list_contains(?, werdykt)",
                [al.nazwa_przebiegu(strategia, ziarno), list(KLASY)],
            ).fetchone()[0]
            con.execute(
                "INSERT INTO al_rundy VALUES (?, ?, 'v', ?, 0, 0, 0, now())",
                [al.nazwa_przebiegu(strategia, ziarno), runda, n],
            )
        douczone.append((runda, n))
        return {"historia": [{"macro_f1_walidacji": 0.5}]}

    monkeypatch.setattr(al, "krok_douczania", falszywe_douczanie)
    klient = FalszywyKlient()
    numery = {"projekt": 1, "halina": 2}

    # bez symulacji pętla czeka na oceny w Label Studio
    assert al.runda(klient, numery, "entropia", 0, 1, symulacja=False) == "czeka na ocenę"
    assert len(klient.zadania_ls) == 20 and not douczone
    # z symulacją Halina ocenia, a pętla czyta oceny z Label Studio i douczanie dostaje tylko odpowiedzi z KLASY
    assert al.runda(klient, numery, "entropia", 0, 1, symulacja=True) == "douczona"
    assert al.runda(klient, numery, "entropia", 0, 1, symulacja=True) == "gotowa"
    assert al.runda(klient, numery, "entropia", 0, 2, symulacja=True) == "douczona"
    assert len(klient.zadania_ls) == 40  # wznowienie nie zakłada zadań drugi raz
    with al.polacz_tabele() as con:
        wybrane = con.execute("SELECT id_zdjecia FROM al_wybrane").df()["id_zdjecia"]
        anotacje = con.execute("SELECT werdykt, anotator FROM al_anotacje").df()
    assert wybrane.is_unique and len(wybrane) == 40
    assert not set(wybrane) & set(pula.loc[pula["partia_test_b"], "id_zdjecia"])  # bez partii test_B
    assert (anotacje["anotator"] == st.HALINA["email"]).all()
    oczekiwane = (anotacje["werdykt"].isin(KLASY)).sum()
    assert douczone[-1] == (2, oczekiwane) and douczone[0][1] < oczekiwane


def test_zadania_label_studio_koncza_sie_na_total(monkeypatch):
    """Przy pełnej ostatniej stronie Label Studio zwraca 404 na kolejną: klient nie może o nią pytać."""
    from api.adapters.label_studio import klient as kl

    monkeypatch.setattr(kl, "ROZMIAR_STRONY", 2)
    k = kl.KlientLabelStudio(adres="http://x", token="t")
    strony = {1: [{"id": 1}, {"id": 2}], 2: [{"id": 3}, {"id": 4}]}

    def zapytanie(metoda, sciezka, dane=None, parametry=None):
        if parametry["page"] not in strony:
            raise kl.BladLabelStudio("GET /api/tasks: 404 Invalid page")
        return {"total": 4, "tasks": strony[parametry["page"]]}

    monkeypatch.setattr(k, "zapytanie", zapytanie)
    assert [z["id"] for z in k.zadania(1)] == [1, 2, 3, 4]
