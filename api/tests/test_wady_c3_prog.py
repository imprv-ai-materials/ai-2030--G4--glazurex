"""Próg P(ok) do kontrolera (`ai/wady_model/evals/c3_prog.py`) na małych danych, bez data/."""

import json

import numpy as np
import pandas as pd
import pytest

from api.ai.wady_model.evals import c3_prog as cp


def test_dozwolone_przepuszczenia_daja_recall_co_najmniej_wymagany():
    for n in range(1, 400):
        m = cp.dozwolone_przepuszczenia(n, 0.97)
        assert (n - m) / n >= 0.97 and (n - m - 1) / n < 0.97
    assert cp.dozwolone_przepuszczenia(61, 0.97) == 1 and cp.dozwolone_przepuszczenia(100, 0.97) == 3


def test_prog_w_polowie_miedzy_ostatnia_do_zlapania_a_pierwsza_do_przepuszczenia():
    p = [0.9, 0.3, 0.1] + [0.001] * 57  # n = 60, m = 1: wolno przepuścić 0,9, trzeba złapać 0,3
    w = cp.prog_z_walidacji(p, 0.97)
    assert w["dozwolone_przepuszczenia"] == 1 and w["prog"] == pytest.approx(0.6) and w["zlapane"] == 59


def test_prog_przy_remisie_lapie_wszystkie_rowne():
    p = [0.5, 0.5] + [0.01] * 58  # m = 1, ale dwie wady mają to samo P(ok): obie trzeba złapać
    w = cp.prog_z_walidacji(p, 0.97)
    assert w["prog"] > 0.5 and w["zlapane"] == 60 and w["p_ok_pierwszej_do_przepuszczenia"] is None


def test_prog_bez_dozwolonych_przepuszczen():
    w = cp.prog_z_walidacji([0.2, 0.1, 0.05], 0.97)
    assert w["dozwolone_przepuszczenia"] == 0 and w["prog"] == pytest.approx(0.2 + cp.DOPELNIENIE)
    assert w["zlapane"] == 3


def test_prog_budzetu_miesci_sie_w_pojemnosci():
    p = np.linspace(0, 1, 1000, endpoint=False)
    t = cp.prog_budzetu(p, 0.10)
    assert (p < t).mean() <= 0.10 and (p <= t).mean() > 0.10


def test_odsetki_przy_progach_jak_petla():
    p = np.random.default_rng(0).random(500)
    progi = np.array([0.0, 0.1, 0.5, 0.99, 1.0])
    assert np.allclose(cp.odsetki_przy_progach(p, progi), [(p < t).mean() for t in progi])


def test_odsetek_granice_obejmuja_wartosc():
    o = cp.odsetek(117, 120)
    assert o["dolna_95"] < o["wartosc"] < o["gorna_95"]
    assert cp.odsetek(0, 10)["dolna_95"] == 0.0 and cp.odsetek(10, 10)["gorna_95"] == 1.0


def test_potrzebne_wady_bez_pomylki():
    n = cp.potrzebne_wady(0.97)
    assert cp.odsetek(n, n)["dolna_95"] >= 0.97 > cp.odsetek(n - 1, n - 1)["dolna_95"]


def test_opis_z_etykietami_liczy_krytyczne_i_dobre():
    pred = pd.DataFrame(
        {
            "etykieta": ["pekniecie", "odprysk", "odprysk", "ok", "ok", "plama_szkliwa"],
            "p_ok": [0.01, 0.2, 0.9, 0.95, 0.1, 0.3],
            "linia": [1, 2, 2, 1, 2, 3],
        }
    )
    o = cp.opis_z_etykietami(pred, 0.5)
    assert o["krytyczne"]["trafione"] == 2 and o["krytyczne"]["zdjecia"] == 3
    assert o["odprysk"]["trafione"] == 1 and o["pekniecie"]["trafione"] == 1
    assert o["ok_do_kontrolera"]["trafione"] == 1 and o["wszystkie_do_kontrolera"]["trafione"] == 4
    assert o["linie"]["2"]["krytyczne"]["trafione"] == 1


def test_wartosc_wymaga_wlasciciela_i_daty():
    with pytest.raises(cp.BrakZalozenia):
        cp.wartosc({"kontroler": {"pojemnosc_kontrolera": {"wartosc": 0.1}}}, "kontroler", "pojemnosc_kontrolera")
    z = {"kontroler": {"pojemnosc_kontrolera": {"wartosc": 0.1, "podal": "Grzegorz Lis", "data": "2026-12-10"}}}
    assert cp.wartosc(z, "kontroler", "pojemnosc_kontrolera")["wartosc"] == 0.1


def test_zalozenia_yaml_ma_wartosci_wlasciciela_i_ten_sam_prog_co_wyniki():
    z = cp.wczytaj_zalozenia()
    assert cp.wartosc(z, "kontroler", "pojemnosc_kontrolera")["wartosc"] == 0.10
    assert cp.wartosc(z, "kontroler", "minimalny_recall_wad_krytycznych")["wartosc"] == 0.97
    if not cp.SCIEZKA_WYNIKOW.exists():
        pytest.skip("brak wyniki_c3_prog.json")
    wyniki = json.loads(cp.SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))
    assert cp.zgodnosc_z_zalozeniami(z, wyniki["przebiegi"]["0"]["prog"]["prog"])["zgodny"]
