"""Rachunek efektu w PLN i miary porównania z dokumentem i magazynierem (`ai/detektor_dok/evals/c4_wms.py`)."""

import pandas as pd
import pytest

from api.ai.detektor_dok.evals.c4_wms import miary, rachunek


def test_rachunek_wariant_a_i_b():
    a = rachunek(n=100, nota=1000.0, p0=0.4, p1=0.1, q=1.0, minuty=60, stawka=100.0, sprzet=15000.0)
    assert a["w_tym_przegrane_dzis_pln"] == pytest.approx(40000)
    assert a["w_tym_przeglad_pln"] == pytest.approx(10000)
    assert a["korzysc_roczna_pln"] == pytest.approx(30000)  # 100 × (0,4 − 0,1) × 1000
    assert a["zwrot_miesiecy"] == pytest.approx(6.0)
    assert a["prog_oplacalnosci_przegranych_przy_dowodzie"] == pytest.approx(0.25)  # 0,4 − 15000 / 100 000
    b = rachunek(n=100, nota=1000.0, p0=0.4, p1=0.1, q=0.5, minuty=60, stawka=100.0, sprzet=15000.0)
    assert b["korzysc_roczna_pln"] == pytest.approx(15000)
    assert b["zwrot_miesiecy"] == pytest.approx(12.0)
    assert rachunek(n=100, nota=1000.0, p0=0.1, p1=0.1, q=1.0, minuty=0, stawka=0, sprzet=1)["zwrot_miesiecy"] is None


def _op(gt, licznik, dok, wpis, wynik):
    return {
        "palety_gt": gt[0], "kartony_gt": gt[1], "palety": licznik[0], "kartony": licznik[1],
        "palety_wg_dokumentu": dok[0], "kartony_wg_dokumentu": dok[1], "palety_wpisane": wpis[0],
        "kartony_wpisane": wpis[1], "wynik": wynik,
    }  # fmt: skip


def test_miary_zgloszen_i_magazyniera():
    d = pd.DataFrame(
        [
            _op((10, 5), (10, 5), (13, 5), (13, 5), "niezgodnosc_do_potwierdzenia"),  # prawdziwe; magazynier przepisał
            _op((10, 5), (8, 5), (10, 5), (10, 5), "niezgodnosc_do_potwierdzenia"),  # fałszywy alarm
            _op((10, 5), (10, 5), (11, 5), (10, 5), "zgodne"),  # dokument zły o 1, niezgłoszony
            _op((10, 5), (10, 5), (10, 5), (10, 4), "zgodne"),  # magazynier zły, licznik dobry
        ]
    )
    m = miary(d)
    assert (m["zgloszenia"], m["zgloszenia_prawdziwe"], m["falszywe_alarmy"]) == (2, 1, 1)
    assert (m["dokument_zly"], m["dokument_zly_o_2"], m["dokument_zly_o_2_zgloszone"]) == (2, 1, 1)
    assert (m["pominiete"], m["dokument_zly_o_1_niezgloszone"]) == (1, 1)
    assert (m["licznik_zly"], m["magazynier_zly"], m["magazynier_zly_przepisal_dokument"]) == (1, 2, 1)
    assert m["magazynier_zly_licznik_dobry"] == 2 and m["licznik_zly_magazynier_dobry"] == 1
