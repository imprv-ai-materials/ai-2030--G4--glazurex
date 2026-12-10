"""Synchronizacja stacji na sortowni z serwerem i Label Studio (`jakosc_bc/synchronizacja_sortowni.py`) na stacji
i Label Studio udawanych w pamięci, z bazą DuckDB w katalogu tymczasowym."""

import urllib.error

import duckdb
import pytest

from api.adapters.label_studio.klient import BladLabelStudio
from api.adapters.sortownia.klient import BrakPolaczenia
from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as sync


def wynik(i, decyzja="do_kontrolera", klasa="pekniecie"):
    return {
        "id": f"w{i}",
        "czas_przyjecia": f"2026-12-10T12:00:0{i}.000",
        "id_zdjecia": f"IMG-{i}",
        "linia": 3,
        "id_partii": "P-1",
        "klasa": klasa,
        "pewnosc": 0.9,
        "p_ok": 0.01 if decyzja == "do_kontrolera" else 0.95,
        "prawdopodobienstwa": {"ok": 0.01, klasa: 0.9, "plama_szkliwa": 0.09},
        "decyzja": decyzja,
        "klasa_gradcam": klasa if decyzja == "do_kontrolera" else None,
        "prog_p_ok": 0.05182,
        "prog_zatwierdzony": False,
        "wersja_modelu": "v4_onnx (fp32)",
        "sha256_modelu": "abc",
        "czas_ms": 12.0,
        "plik_zdjecia": f"zdjecia/2026-12-10/w{i}.jpg" if decyzja == "do_kontrolera" else None,
        "plik_gradcam": f"zdjecia/2026-12-10/w{i}_gradcam.png" if decyzja == "do_kontrolera" else None,
    }


class Stacja:
    def __init__(self, wyniki, nazwa="sortownia-l3", gubi_potwierdzenie=False):
        self.wyniki = {w["id"]: w for w in wyniki}
        self.potwierdzone: set[str] = set()
        self.nazwa = nazwa
        self.gubi_potwierdzenie = gubi_potwierdzenie
        self.pobrane_pliki = 0

    def zdrowie(self):
        return {"stacja": self.nazwa}

    def oczekujace(self, limit):
        return [dict(w) for i, w in self.wyniki.items() if i not in self.potwierdzone][:limit]

    def plik(self, id_wyniku, rodzaj):
        self.pobrane_pliki += 1
        return f"{'jpeg' if rodzaj == 'zdjecie' else 'png'} {id_wyniku}".encode()

    def potwierdz(self, ids):
        if self.gubi_potwierdzenie:
            self.gubi_potwierdzenie = False
            raise BrakPolaczenia("sieć zniknęła przed potwierdzeniem")
        nowe = set(ids) - self.potwierdzone
        self.potwierdzone |= nowe
        return len(nowe)


class BezSieci(Stacja):
    def zdrowie(self):
        raise BrakPolaczenia("brak sieci")


class LabelStudio:
    def __init__(self, bez_sieci=False):
        self.zadania, self.projekty_ = [], []
        self.bez_sieci = bez_sieci

    def projekty(self):
        if self.bez_sieci:
            raise BladLabelStudio("nie odpowiada") from urllib.error.URLError("brak sieci")
        return self.projekty_

    def utworz_projekt(self, pola):
        self.projekty_.append({"id": 7, **pola})
        return self.projekty_[-1]

    def magazyny_lokalne(self, id_projektu):
        return []

    def utworz_magazyn_lokalny(self, id_projektu, podkatalog, tytul):
        return {"path": f"/label-studio/files/{podkatalog}"}

    def importuj(self, id_projektu, zadania):
        self.zadania += zadania
        return list(range(100, 100 + len(zadania)))


@pytest.fixture
def baza(tmp_path):
    sciezka = tmp_path / "jakosc.duckdb"

    def polacz():
        con = duckdb.connect(str(sciezka))
        con.execute(sync.SCHEMAT)
        return con

    return polacz


def _ile(polacz, tabela):
    with polacz() as con:
        return con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]


def test_wyniki_i_zdjecia_trafiaja_na_serwer_i_sa_potwierdzane(tmp_path, baza):
    stacja = Stacja([wynik(1), wynik(2, "przepusc", "ok"), wynik(3)])
    w = sync.synchronizuj_stacje("http://s", stacja, baza, tmp_path / "zdjecia", porcja=2)
    assert w["stan"] == "ok" and w["pobrane"] == 3 and w["nowe"] == 3 and w["zdjecia"] == 2 and w["potwierdzone"] == 3
    assert (tmp_path / "zdjecia" / "sortownia-l3" / "w1.jpg").read_bytes() == b"jpeg w1"
    assert (tmp_path / "zdjecia" / "sortownia-l3" / "w1_gradcam.png").read_bytes() == b"png w1"
    assert _ile(baza, "sortownia_wyniki") == 3 and stacja.oczekujace(10) == []
    with baza() as con:
        assert con.execute("SELECT plik_centralny FROM sortownia_wyniki WHERE id = 'w2'").fetchone()[0] is None
        assert con.execute("SELECT plik_gradcam_centralny FROM sortownia_wyniki WHERE id = 'w1'").fetchone()[0] == (
            "sortownia-l3/w1_gradcam.png"
        )
    assert sync.synchronizuj_stacje("http://s", stacja, baza, tmp_path / "zdjecia")["pobrane"] == 0


def test_zgubione_potwierdzenie_nie_dubluje_wynikow(tmp_path, baza):
    stacja = Stacja([wynik(1), wynik(2)], gubi_potwierdzenie=True)
    pierwsza = sync.synchronizuj_stacje("http://s", stacja, baza, tmp_path / "z")
    assert pierwsza["stan"] == "brak_polaczenia" and pierwsza["nowe"] == 2 and pierwsza["potwierdzone"] == 0
    druga = sync.synchronizuj_stacje("http://s", stacja, baza, tmp_path / "z")
    assert druga["stan"] == "ok" and druga["pobrane"] == 2 and druga["nowe"] == 0 and druga["potwierdzone"] == 2
    assert druga["zdjecia"] == 0 and _ile(baza, "sortownia_wyniki") == 2


def test_stacja_bez_sieci_to_nie_blad(tmp_path, baza):
    w = sync.synchronizuj_stacje("http://s", BezSieci([wynik(1)]), baza, tmp_path / "z")
    assert w["stan"] == "brak_polaczenia" and w["pobrane"] == 0


def test_nazwa_stacji_nie_moze_wyjsc_poza_katalog(tmp_path, baza):
    with pytest.raises(ValueError):
        sync.synchronizuj_stacje("http://s", Stacja([wynik(1)], nazwa="../poza"), baza, tmp_path / "z")


def test_zadania_label_studio_raz_dla_kazdego_zdjecia_do_kontrolera(tmp_path, baza):
    stacja = Stacja([wynik(1, klasa="naklucie_szkliwa"), wynik(2, "przepusc", "ok"), wynik(3)])
    sync.synchronizuj_stacje("http://s", stacja, baza, tmp_path / "z")
    ls = LabelStudio()
    assert sync.utworz_zadania_ls(ls, baza) == {"stan": "ok", "nowe_zadania": 2, "projekt": 7}
    assert sync.utworz_zadania_ls(ls, baza) == {"stan": "ok", "nowe_zadania": 0}
    zadanie = next(z for z in ls.zadania if z["data"]["id_wyniku"] == "w1")
    assert zadanie["data"]["obraz"] == "/data/local-files/?d=sortownia%2Fsortownia-l3%2Fw1.jpg"
    assert zadanie["predictions"][0]["result"][0]["value"]["choices"] == ["inna_wada"]
    assert "nakłucie szkliwa" in zadanie["data"]["podpowiedz"]
    assert ls.projekty_[0]["title"] == sync.TYTUL_PROJEKTU and _ile(baza, "sortownia_zadania_ls") == 2


def test_label_studio_bez_sieci_to_nie_blad(tmp_path, baza):
    sync.synchronizuj_stacje("http://s", Stacja([wynik(1)]), baza, tmp_path / "z")
    assert sync.utworz_zadania_ls(LabelStudio(bez_sieci=True), baza)["stan"] == "brak_polaczenia"
    assert _ile(baza, "sortownia_zadania_ls") == 0
