from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

from api.ai.fraud_model.evals.c2_dojrzalosc import (
    PROG_KOMPLETNOSCI,
    kompletnosc,
    krzywa,
    okna,
    szacuj,
    szacunek_punktowy,
)


def test_krzywa_to_odsetek_opoznien_nie_dluzszych_niz_d():
    f = krzywa(np.array([1, 2, 2, 5]), horyzont=6)

    assert f.tolist() == [0.0, 0.25, 0.75, 0.75, 0.75, 1.0, 1.0]


def test_kompletnosc_wazy_dni_zdarzeniami_i_obcina_do_horyzontu():
    f = krzywa(np.array([1, 2, 2, 5]), horyzont=5)

    # Dni do odcięcia 0, 2 i 10 (ponad horyzont, więc F = 1); zdarzenia 1, 1, 2.
    pi = kompletnosc(np.array([0, 2, 10]), np.array([1, 1, 2]), f)

    assert pi == pytest.approx((0 + 0.75 + 2 * 1.0) / 4)
    assert kompletnosc(np.array([0, 2, 10]), np.array([1, 1, 2]), np.stack([f, f])).tolist() == pytest.approx([pi, pi])


def test_szacunek_z_etykiet_miesiaca_powyzej_progu_a_z_zalozenia_ponizej():
    assert szacunek_punktowy(8, 0.8, 0.01, 1_000) == (10.0, "z etykiet miesiąca")
    assert szacunek_punktowy(1, 0.2, 0.01, 1_000) == (pytest.approx(1 + 0.8 * 0.01 * 1_000), "z założenia")
    assert PROG_KOMPLETNOSCI == 0.5


def test_okna_dla_eksportu():
    o = okna(date(2026, 9, 30))

    assert (o.baza_od, o.baza_do, o.prior_od) == (date(2025, 4, 1), date(2026, 3, 31), date(2026, 1, 1))
    assert o.miesiace == tuple(f"2026-{m:02d}" for m in range(1, 10))


def test_szacuj_odtwarza_liczbe_naduzyc_przy_stalym_opoznieniu():
    # Każdego dnia 100 zamówień BLIK i jedno nadużycie, którego etykieta przychodzi po 10 dniach.
    dni = [date(2025, 1, 1) + timedelta(days=i) for i in range((date(2026, 9, 30) - date(2025, 1, 1)).days + 1)]
    ekspozycja = pd.DataFrame({"dzien": dni, "grupa": "blik", "zdarzenia": 100})
    etykiety = pd.DataFrame(
        {
            "typ_naduzycia": "blik",
            "dzien": dni,
            "data_etykiety": [d + timedelta(days=10) for d in dni],
            "dni": 10,
        }
    )

    s = szacuj(etykiety, ekspozycja, date(2026, 9, 30))
    wrzesien = s["typy"].set_index(["miesiac", "typ"]).loc[("2026-09", "blik")]

    # Do 2026-09-30 doszły etykiety zdarzeń z 1-20 września: 20 z 30, kompletność 2/3.
    assert wrzesien["obserwowane"] == 20
    assert wrzesien["kompletnosc"] == pytest.approx(20 / 30, abs=1e-4)
    assert wrzesien["metoda"] == "z etykiet miesiąca"
    assert wrzesien["szacunek"] == pytest.approx(30)
    # Pozostałe typy nie mają etykiet bazowych, więc nie mają krzywej.
    assert s["krzywe"]["karta"] is None
    assert s["miesiace"].set_index("miesiac").loc["2026-09", "szacunek"] == pytest.approx(30)
