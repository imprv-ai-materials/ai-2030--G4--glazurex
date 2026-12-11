"""Moduł przy doku (`edge/dok/`) i synchronizacja z serwerem na sztucznym klipie z udawanym detektorem."""

import hashlib
import time
from pathlib import Path

import cv2
import duckdb
import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.contexts_boundaries.doki_bc import synchronizacja_dokow as sync
from api.contexts_boundaries.doki_bc.licznik import Licznik, Linia, Ustawienia
from api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni import przygotuj_schemat
from edge.dok.aplikacja import utworz_aplikacje
from edge.dok.operacja import DaneOperacji, ocen_przekroczenia, porownaj
from edge.dok.ustawienia import Ustawienia as UstawieniaModulu

LINIA = {"x1": 192.0, "y1": 165.0, "x2": 448.0, "y2": 165.0, "kierunek_do_hali": "0,1"}
KLATKI = 40


class UdawanyDetektor:
    """Jedna paleta jedzie z góry kadru w dół (do hali) przez linię y = 165; klatki liczy sam."""

    wersja, sha256, klasy = "udawany", "0" * 64, ["paleta", "karton", "wozek_widlowy", "osoba"]

    def __init__(self, watki: int = 1) -> None:
        self.nr = 0

    def wykryj_tablica(self, rgb, prog=0.25):
        y = 80 + 6 * (self.nr % KLATKI)
        self.nr += 1
        return np.array([[290, y - 50, 350, y, 0.9, 0]], dtype=np.float32), {}


@pytest.fixture
def klip(tmp_path):
    sciezka = tmp_path / "klip.mp4"
    zapis = cv2.VideoWriter(str(sciezka), cv2.VideoWriter_fourcc(*"mp4v"), 15, (640, 360))
    for i in range(KLATKI):
        zapis.write(np.full((360, 640, 3), 40 + i, dtype=np.uint8))
    zapis.release()
    return sciezka


@pytest.fixture
def klient(tmp_path, monkeypatch):
    wms = tmp_path / "wms_operacje.parquet"
    pd.DataFrame(
        [
            {
                "nr_operacji": "OP-T1",
                "nr_dokumentu": "PZ/2026/T1",
                "typ": "PZ",
                "id_doku": 3,
                "id_przewoznika": "PR01",
                "data_czas_start": pd.Timestamp("2026-09-01 08:00"),
                "data_czas_koniec": pd.Timestamp("2026-09-01 08:20"),
                "palety_wg_dokumentu": 3,
                "kartony_wg_dokumentu": 0,
                "palety_wpisane": 3,
                "kartony_wpisane": 0,
                "id_klipu": None,
            }
        ]
    ).to_parquet(wms)
    monkeypatch.setenv("GLAZUREX_WMS_OPERACJE", str(wms))
    monkeypatch.setenv("GLAZUREX_DOKI_OPERACJE", str(tmp_path / "doki_operacje.duckdb"))
    monkeypatch.setenv("GLAZUREX_DOKI_DOGRYWANIE", str(tmp_path / "doki_dogrywanie"))
    app = utworz_aplikacje(UstawieniaModulu(modul="dok-test", katalog_danych=tmp_path / "dane"), UdawanyDetektor)
    with TestClient(app) as k:
        yield k


def _czekaj(klient, nr, stan="zamkniete", limit_s=30):
    koniec = time.time() + limit_s
    while time.time() < koniec:
        w = klient.get(f"/operacje/{nr}").json()
        if w["stan"] == stan:
            return w
        time.sleep(0.05)
    raise AssertionError(f"{nr}: brak stanu {stan}")


def test_operacja_z_pliku_klatka_dowodowa_kolaz_i_niezgodnosc(klient, klip):
    r = klient.post("/operacje", json={"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA})
    assert r.status_code == 202, r.text
    assert r.json()["zrodla_danych"] == {
        "nr_dokumentu": "wms",
        "id_doku": "wms",
        "typ": "wms",
        "palety_wg_dokumentu": "wms",
        "kartony_wg_dokumentu": "wms",
        "linia": "zadanie",
    }
    w = _czekaj(klient, "OP-T1")
    assert (w["palety"], w["kartony"], w["klatki"]) == (1, 0, KLATKI)
    assert (w["roznica_palet"], w["roznica_kartonow"], w["wynik"]) == (-2, 0, "niezgodnosc_do_potwierdzenia")
    assert w["szczegoly"]["przekroczenia_zgodne_z_wynikiem"] is True

    p = klient.get("/operacje/OP-T1/przekroczenia").json()
    assert len(p) == 1 and p[0]["zaliczone"] == 1 and p[0]["kierunek"] == 1 and p[0]["klasa"] == "paleta"
    klatka = klient.get(f"/operacje/OP-T1/przekroczenia/{p[0]['id']}/klatka")
    assert klatka.status_code == 200 and hashlib.sha256(klatka.content).hexdigest() == p[0]["sha256"]
    kolaz = klient.get("/operacje/OP-T1/kolaz")
    assert hashlib.sha256(kolaz.content).hexdigest() == w["sha256_kolazu"]
    assert cv2.imdecode(np.frombuffer(kolaz.content, np.uint8), cv2.IMREAD_COLOR) is not None


def test_dokument_z_zadania_zgodny_i_brak_danych(klient, klip):
    r = klient.post(
        "/operacje",
        json={"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA, "palety_wg_dokumentu": 2},
    )
    assert r.json()["zrodla_danych"]["palety_wg_dokumentu"] == "zadanie"
    assert _czekaj(klient, "OP-T1")["wynik"] == "zgodne"  # 1 wobec 2: różnica 1 < 2
    brak = klient.post("/operacje", json={"nr_operacji": "OP-BRAK", "zrodlo": str(klip), "linia": LINIA})
    assert brak.status_code == 422
    bez_linii = klient.post("/operacje", json={"nr_operacji": "OP-T1", "zrodlo": str(klip)})
    assert bez_linii.status_code == 422
    assert (
        klient.post("/operacje", json={"nr_operacji": "OP-T1", "zrodlo": "nie_ma.mp4", "linia": LINIA}).status_code
        == 400
    )


def test_zamkniecie_w_trakcie_i_drugi_start(klient, klip):
    zadanie = {"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA, "tempo_rzeczywiste": True}
    assert klient.post("/operacje", json=zadanie).status_code == 202
    assert klient.post("/operacje", json=zadanie).status_code == 409
    w = klient.post("/operacje/OP-T1/zamknij").json()
    assert w["stan"] == "zamkniete" and w["przerwane"] is True and w["klatki"] < KLATKI


def test_count_klatka_i_klip(klient, klip):
    ok, jpg = cv2.imencode(".jpg", np.zeros((360, 640, 3), np.uint8))
    r = klient.post("/count", content=jpg.tobytes(), headers={"content-type": "image/jpeg"}).json()
    assert r["rodzaj"] == "klatka" and r["liczby"]["paleta"] == 1
    r = klient.post(
        "/count", content=klip.read_bytes(), headers={"content-type": "video/mp4"}, params={**LINIA, "typ": "PZ"}
    ).json()
    assert (r["rodzaj"], r["palety"], r["kartony"], r["klatki"]) == ("klip", 1, 0, KLATKI)
    bez_linii = klient.post("/count", content=klip.read_bytes(), headers={"content-type": "video/mp4"}).json()
    assert bez_linii["palety"] is None and bez_linii["tory_palet"] == 1


class KlientTestowy:
    """Klient serwera (`KlientModulu`) rozmawiający z aplikacją przez TestClient."""

    def __init__(self, klient, psuj_kolaz=False):
        self.k, self.psuj_kolaz = klient, psuj_kolaz

    def zdrowie(self):
        return self.k.get("/health").json()

    def oczekujace(self, limit=20):
        return self.k.get("/sync/oczekujace", params={"limit": limit}).json()

    def plik(self, id_liczenia, rodzaj):
        tresc = self.k.get(f"/sync/plik/{id_liczenia}/{rodzaj}").content
        return tresc + b"x" if self.psuj_kolaz and rodzaj == "kolaz" else tresc

    def potwierdz(self, ids):
        return self.k.post("/sync/potwierdz", json={"id": ids}).json()["potwierdzone"]

    def korekty_oczekujace(self, limit=20):
        return self.k.get("/sync/korekty", params={"limit": limit}).json()

    def plik_paczki(self, id_korekty, nazwa):
        return self.k.get(f"/sync/paczka/{id_korekty}/{nazwa}").content

    def potwierdz_korekty(self, ids):
        return self.k.post("/sync/korekty/potwierdz", json={"id": ids}).json()["potwierdzone"]


def test_synchronizacja_do_liczenia_dok(klient, klip, tmp_path):
    klient.post("/operacje", json={"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA})
    _czekaj(klient, "OP-T1")
    baza = tmp_path / "glazurex.duckdb"

    def polaczenie():
        con = duckdb.connect(str(baza))
        przygotuj_schemat(con, sync.SCHEMAT)
        return con

    zepsuty = sync.synchronizuj_modul("x", KlientTestowy(klient, psuj_kolaz=True), polaczenie, tmp_path / "dowody")
    assert zepsuty["stan"] == "ok_z_bledami" and zepsuty["nowe"] == 0 and zepsuty["potwierdzone"] == 0

    wynik = sync.synchronizuj_modul("x", KlientTestowy(klient), polaczenie, tmp_path / "dowody")
    assert (wynik["stan"], wynik["nowe"], wynik["potwierdzone"], wynik["pliki"]) == ("ok", 1, 1, 2)
    assert klient.get("/sync/oczekujace").json() == []
    with duckdb.connect(str(baza)) as con:
        w = con.execute(
            "SELECT modul, nr_operacji, palety, wynik, przekroczenia_zaliczone FROM liczenia_dok"
        ).fetchall()
        n = con.execute("SELECT count(*) FROM liczenia_dok_przekroczenia WHERE zaliczone").fetchone()[0]
    assert w == [("dok-test", "OP-T1", 1, "niezgodnosc_do_potwierdzenia", 1)] and n == 1
    ponownie = sync.synchronizuj_modul("x", KlientTestowy(klient), polaczenie, tmp_path / "dowody")
    assert ponownie["pobrane"] == 0


def test_brak_sieci_to_brak_polaczenia(tmp_path):
    wynik = sync.synchronizuj_modul("http://127.0.0.1:9", katalog=tmp_path)
    assert wynik["stan"] == "brak_polaczenia"


def _licznik_z_ruchem(ys):
    linia = Linia.z_metadanych(
        {"linia_x1": 192, "linia_y1": 165, "linia_x2": 448, "linia_y2": 165, "kierunek_do_hali": "0,1"}
    )
    from api.ai.detektor_dok.base import Ramka

    licznik = Licznik("PZ", linia, 15.0, Ustawienia(min_dlugosc_toru=8))
    for nr, y in enumerate(ys):
        licznik.krok(nr, [Ramka("paleta", 0.9, 290, y - 50, 350, y)])
    return licznik


def test_ocena_przekroczen_tam_i_z_powrotem_znosi_sie():
    licznik = _licznik_z_ruchem(list(np.linspace(100, 220, 12)) + list(np.linspace(220, 100, 12)))
    tor = next(iter(licznik.tory["paleta"].values()))
    przekroczenia = [
        {"id": i, "klasa": "paleta", "id_toru": tor.identyfikator, "kierunek": k}
        for i, (_, k) in enumerate(tor.przekroczenia)
    ]
    assert len(przekroczenia) == 2
    assert [z for _, z, _ in ocen_przekroczenia(licznik, przekroczenia)] == [False, False]


def test_porownanie_z_dokumentem():
    dane = DaneOperacji("OP", "PZ", None, palety_wg_dokumentu=10, kartony_wg_dokumentu=5)
    assert porownaj(9, 5, dane, 2)["wynik"] == "zgodne"
    assert porownaj(8, 5, dane, 2)["wynik"] == "niezgodnosc_do_potwierdzenia"
    assert porownaj(10, 7, dane, 2)["roznica_kartonow"] == 2
    assert porownaj(1, 1, DaneOperacji("OP", "PZ", None), 2)["wynik"] == "brak_dokumentu"


# --- ekran przy doku: podgląd, korekta magazyniera, paczka do dogrywania ---

KOREKTA = {"palety": 2, "kartony": 0, "powod": "paleta_pietrowa", "kto": "MG05"}


def test_podglad_i_korekta_dopiero_po_zamknieciu(klient, klip):
    zadanie = {"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA, "tempo_rzeczywiste": True}
    assert klient.post("/operacje", json=zadanie).status_code == 202
    time.sleep(0.5)
    podglad = klient.get("/operacje/OP-T1/podglad")
    assert podglad.status_code == 200 and podglad.headers["content-type"] == "image/jpeg"
    assert cv2.imdecode(np.frombuffer(podglad.content, np.uint8), cv2.IMREAD_COLOR).shape == (360, 640, 3)
    assert klient.post("/operacje/OP-T1/korekta", json=KOREKTA).status_code == 409
    w = _czekaj(klient, "OP-T1")
    assert w["korekta"] is None and w["po_korekcie"]["zrodlo"] == "licznik"


def test_korekta_paczka_do_dogrywania_synchronizacja_i_eksport(klient, klip, tmp_path):
    from api.contexts_boundaries.doki_bc import dogrywanie

    klient.post("/operacje", json={"nr_operacji": "OP-T1", "zrodlo": str(klip), "linia": LINIA})
    _czekaj(klient, "OP-T1")
    zla = klient.post("/operacje/OP-T1/korekta", json=KOREKTA | {"powod": "inny"})
    assert zla.status_code == 422 and "opisz" in zla.json()["detail"]
    r = klient.post("/operacje/OP-T1/korekta", json=KOREKTA)
    assert r.status_code == 200, r.text
    w = r.json()
    k = w["zapisana_korekta"]
    assert (k["palety_licznik"], k["palety"], k["blad_paczki"]) == (1, 2, None)
    assert w["po_korekcie"] == {
        "palety": 2, "kartony": 0, "roznica_palet": -1, "roznica_kartonow": 0, "wynik": "zgodne", "zrodlo": "korekta"
    }  # fmt: skip
    # paczka: klip, surowe klatki co 15 + klatka przekroczenia, podpowiedzi modelu w YOLO, opis
    przekroczenie = klient.get("/operacje/OP-T1/przekroczenia").json()[0]["nr_klatki"]
    oczekiwane = sorted({0, 15, 30, przekroczenie})
    assert k["klatki_paczki"] == len(oczekiwane)
    assert {
        "klip.mp4",
        "opis.json",
        f"klatki/{oczekiwane[0]:06d}.jpg",
        f"etykiety_modelu/{oczekiwane[0]:06d}.txt",
    } <= set(k["pliki_paczki"])
    etykieta = klient.get(f"/sync/paczka/{k['id']}/etykiety_modelu/{przekroczenie:06d}.txt").text.split()
    assert etykieta[0] == "0" and len(etykieta) == 5  # paleta, środek i rozmiar w ułamkach klatki
    assert klient.get(f"/sync/paczka/{k['id']}/../dok.sqlite").status_code != 200  # nic spoza paczki

    def baza():
        con = duckdb.connect(str(tmp_path / "glazurex.duckdb"))
        przygotuj_schemat(con, sync.SCHEMAT)
        return con

    wynik = sync.synchronizuj_modul("x", KlientTestowy(klient), baza, tmp_path / "dowody")
    assert wynik["stan"] == "ok" and wynik["korekty"]["nowe"] == 1 and wynik["korekty"]["potwierdzone"] == 1
    assert klient.get("/sync/korekty").json() == []
    with dogrywanie.polacz() as con:
        assert con.execute("SELECT nr_operacji, palety, powod, kto FROM kolejka_dogrywania_dok").fetchall() == [
            ("OP-T1", 2, "paleta_pietrowa", "MG05")
        ]
    eksport = dogrywanie.eksportuj()
    assert (eksport["korekty"], eksport["klatki"]) == (1, len(oczekiwane))
    katalog = Path(eksport["katalog"])
    assert (
        len(list((katalog / "images").glob("*.jpg")))
        == len(list((katalog / "labels").glob("*.txt")))
        == len(oczekiwane)
    )
    assert (katalog / "klasy.txt").read_text().split() == ["paleta", "karton", "wozek_widlowy", "osoba"]
    assert dogrywanie.eksportuj()["korekty"] == 0  # drugi eksport nie powtarza tych samych korekt
