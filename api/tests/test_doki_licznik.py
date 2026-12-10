"""Licznik przy doku (`doki_bc/licznik.py`) na sztucznych ramkach: ByteTrack, unikalne id, linia licząca, saldo."""

import numpy as np
import pytest

from api.ai.detektor_dok.base import Ramka
from api.contexts_boundaries.doki_bc.licznik import Licznik, Linia, Ustawienia

# Linia jak w klipy_metadane: próg bramy na y ≈ 165, x od 192 do 448, do hali = w dół kadru.
LINIA = Linia(192.0, 165.0, 448.0, 165.0, (0.0, 1.0))


def _ramka(klasa: str, x: float, y_dol: float, pewnosc: float = 0.9, szer: float = 60, wys: float = 50) -> Ramka:
    return Ramka(klasa, pewnosc, x - szer / 2, y_dol - wys, x + szer / 2, y_dol)


def _przejazd(licznik: Licznik, start: int, ys, x: float = 320.0, klasa: str = "paleta") -> int:
    for i, y in enumerate(ys):
        licznik.krok(start + i, [_ramka(klasa, x, y)])
    return start + len(ys)


def test_linia_normalna_i_strony():
    assert np.allclose(LINIA.normalna(), [0.0, 1.0])
    assert LINIA.strona(np.array([300.0, 200.0])) > 0  # hala
    assert LINIA.strona(np.array([300.0, 100.0])) < 0  # naczepa
    odwrotna = Linia(448.0, 165.0, 192.0, 165.0, (0.0, 1.0))
    assert np.allclose(odwrotna.normalna(), [0.0, 1.0])


def test_z_metadanych():
    linia = Linia.z_metadanych(
        {"linia_x1": 192, "linia_y1": 165.1, "linia_x2": 448, "linia_y2": 164.7, "kierunek_do_hali": "0,1"}
    )
    assert linia.kierunek_do_hali == (0.0, 1.0)
    assert linia.strona(np.array([320.0, 300.0])) > 0


@pytest.mark.parametrize("typ, saldo", [("PZ", 1), ("WZ", -1)])
def test_przejazd_do_hali_zalezy_od_typu(typ, saldo):
    licznik = Licznik(typ, LINIA, 15.0)
    _przejazd(licznik, 0, np.linspace(100, 260, 20))
    wynik = licznik.stan()["paleta"]
    assert wynik["unikalne_id"] == 1
    assert (wynik["do_hali"], wynik["do_naczepy"]) == (1, 0)
    assert wynik["saldo"] == saldo


def test_wz_do_naczepy_to_plus_jeden():
    licznik = Licznik("WZ", LINIA, 15.0)
    _przejazd(licznik, 0, np.linspace(260, 100, 20))
    assert licznik.stan()["paleta"]["saldo"] == 1


def test_drganie_na_linii_liczy_sie_raz():
    licznik = Licznik("PZ", LINIA, 15.0)
    ys = list(np.linspace(120, 160, 8)) + [168, 162, 170, 161, 171, 163, 175] + list(np.linspace(180, 260, 8))
    _przejazd(licznik, 0, ys)
    wynik = licznik.stan()["paleta"]
    assert wynik["saldo"] == 1 and wynik["do_hali"] == 1


def test_przejazd_obok_bramy_sie_nie_liczy():
    licznik = Licznik("PZ", LINIA, 15.0)
    _przejazd(licznik, 0, np.linspace(100, 260, 20), x=560.0)
    wynik = licznik.stan()["paleta"]
    assert wynik["unikalne_id"] == 1 and wynik["saldo"] == 0


def test_tam_i_z_powrotem_zeruje():
    licznik = Licznik("PZ", LINIA, 15.0)
    _przejazd(licznik, 0, list(np.linspace(100, 260, 15)) + list(np.linspace(250, 100, 15)))
    assert licznik.stan()["paleta"]["saldo"] == 0


def test_minimalna_dlugosc_toru():
    licznik = Licznik("PZ", LINIA, 15.0, Ustawienia(min_dlugosc_toru=10))
    _przejazd(licznik, 0, np.linspace(130, 200, 6))  # krótki tor: przekracza linię, ale ma mniej niż 10 klatek
    assert licznik.stan()["paleta"]["saldo"] == 0
    assert licznik.stan(min_dlugosc_toru=1)["paleta"]["saldo"] == 1


def test_stan_na_biezaco_zalezy_tylko_od_przeszlosci():
    licznik = Licznik("PZ", LINIA, 15.0, Ustawienia(min_dlugosc_toru=1))
    ys = np.linspace(100, 260, 20)
    _przejazd(licznik, 0, ys)
    przed = int(np.argmax(ys > 165)) - 1
    assert licznik.stan(do_klatki=przed)["paleta"]["saldo"] == 0
    assert licznik.stan(do_klatki=przed + 1)["paleta"]["saldo"] == 1


def test_dwie_palety_po_kolei_i_karton_osobno():
    licznik = Licznik("PZ", LINIA, 15.0)
    koniec = _przejazd(licznik, 0, np.linspace(100, 260, 20))
    koniec = _przejazd(licznik, koniec + 40, np.linspace(100, 260, 20))  # przerwa dłuższa niż bufor toru
    _przejazd(licznik, koniec + 5, np.linspace(100, 260, 20), klasa="karton")
    stan = licznik.stan()
    assert stan["paleta"]["unikalne_id"] == 2 and stan["paleta"]["saldo"] == 2
    assert stan["karton"]["unikalne_id"] == 1 and stan["karton"]["saldo"] == 1


def test_klatki_po_kolei_i_typ():
    licznik = Licznik("PZ", LINIA, 15.0)
    licznik.krok(3, [])
    with pytest.raises(ValueError):
        licznik.krok(3, [])
    with pytest.raises(ValueError):
        Licznik("XX", LINIA, 15.0)


def test_ramki_ponizej_progu_nie_tworza_torow():
    licznik = Licznik("PZ", LINIA, 15.0)
    for i, y in enumerate(np.linspace(100, 260, 20)):
        licznik.krok(i, [_ramka("paleta", 320.0, y, pewnosc=0.05), _ramka("wozek_widlowy", 320.0, y)])
    assert licznik.stan()["paleta"]["unikalne_id"] == 0


def test_linia_bez_kierunku_liczy_kazdy_tor_ktory_przecial_linie():
    licznik = Licznik("PZ", LINIA, 15.0)
    koniec = _przejazd(licznik, 0, list(np.linspace(100, 260, 15)) + list(np.linspace(250, 100, 15)))
    _przejazd(licznik, koniec + 40, np.linspace(260, 100, 20))  # PZ, ale w stronę naczepy
    wynik = licznik.stan()["paleta"]
    assert wynik["linia_bez_kierunku"] == 2
    assert wynik["saldo"] == -1


def test_ustawienia_strojone_nieznany_licznik():
    from api.contexts_boundaries.doki_bc.licznik import ustawienia_strojone

    with pytest.raises(ValueError):
        ustawienia_strojone("cos_innego")


# --- detekcja co 2. klatkę (docs/c4_edge.md) ---


def _przejazd_co_ile(licznik: Licznik, ys, co_ile: int, x: float = 320.0) -> None:
    for nr, y in enumerate(ys):
        if nr % co_ile == 0:
            licznik.krok(nr, [_ramka("paleta", x, y)])
        else:
            licznik.krok_bez_detekcji(nr)


@pytest.mark.parametrize("typ, saldo", [("PZ", 1), ("WZ", -1)])
def test_co_2_przejazd_liczy_sie_jak_przy_kazdej_klatce(typ, saldo):
    licznik = Licznik(typ, LINIA, 15.0, co_ile_detekcja=2)
    _przejazd_co_ile(licznik, np.linspace(100, 260, 30), 2)
    wynik = licznik.stan()["paleta"]
    assert wynik["unikalne_id"] == 1 and wynik["saldo"] == saldo


def test_co_2_klatki_bez_detekcji_dostaja_przewidziany_punkt():
    licznik = Licznik("PZ", LINIA, 15.0, co_ile_detekcja=2)
    ys = np.linspace(100, 260, 30)
    _przejazd_co_ile(licznik, ys, 2)
    tor = next(iter(licznik.tory["paleta"].values()))
    nieparzyste = [nr for nr in tor.klatki if nr % 2 == 1]
    assert nieparzyste, "tor powinien mieć punkty z klatek bez detekcji"
    # ruch jednostajny: punkt przewidziany leży blisko prawdziwego położenia w tej klatce
    for nr, (_, y) in zip(tor.klatki, tor.punkty):
        if nr % 2 == 1 and nr > 10:
            assert abs(y - ys[nr]) < 3.0


def test_bez_detekcji_przed_pierwsza_ramka_nic_nie_psuje():
    licznik = Licznik("PZ", LINIA, 15.0, co_ile_detekcja=2)
    assert len(licznik.krok_bez_detekcji(0)) == 0
    licznik.krok(1, [_ramka("paleta", 320, 100)])
    with pytest.raises(ValueError):
        licznik.krok_bez_detekcji(1)
    with pytest.raises(ValueError):
        Licznik("PZ", LINIA, 15.0, co_ile_detekcja=0)
