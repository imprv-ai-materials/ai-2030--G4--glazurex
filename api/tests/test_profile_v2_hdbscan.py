import numpy as np
import pandas as pd

from api.ai.segmentacja.evals.profile_v2_hdbscan import cechy_kont, medoidy, rozpietosci


def test_medoid_to_punkt_o_najmniejszej_sumie_odleglosci():
    x = np.array([[0.0], [1.0], [2.0], [3.0], [10.0]])

    numery, sumy = medoidy(x, ile=2, blok=2)

    assert numery.tolist() == [2, 1]
    assert sumy.tolist() == [12.0, 13.0]


def test_rozpietosc_liczy_miary_z_sum_segmentu():
    t = pd.DataFrame(
        {
            "sprzedaz_netto": [100.0, 300.0, 50.0],
            "transakcje": [1, 2, 1],
            "marza": [30.0, 60.0, 10.0],
            "esklep_netto": [0.0, 300.0, 0.0],
            "zwroty_netto": [0.0, 30.0, 5.0],
            "z_kodem": [1, 0, 0],
            "_pozyskany_online": [1.0, 0.0, 0.0],
            "_wykonawca": [0.0, 1.0, 1.0],
        }
    )

    r = rozpietosci(t, np.array([0, 0, 1]))

    assert r["aov_netto"] == 400 / 3 - 50
    assert r["online_pct"] == 75.0
    assert r["wykonawca_pct"] == 50.0


def test_sygnal_ryzyka_laczy_status_konto_urzadzenie_i_etykiete():
    t = pd.DataFrame(
        {
            "status_czlonka": ["aktywny", "zablokowany", "aktywny", "aktywny", "aktywny"],
            "ma_konto_esklep": [True, False, True, True, True],
            "status_konta_esklep": ["aktywne", None, "usuniete", "aktywne", "aktywne"],
            "email_jednorazowy": [False, False, False, True, False],
            "max_czlonkow_na_urzadzeniu": [1, 0, 1, 2, 1],
            "max_kont_na_urzadzeniu": [1, 0, 1, 1, 1],
            "polecenia": [0, 0, 0, 0, 3],
            "opinie": [0, 0, 0, 0, 0],
            "korekty": [0, 0, 0, 0, 0],
            "wymiany": [0, 0, 0, 0, 0],
            "etykiety": [0, 0, 0, 0, 1],
        }
    )

    k = cechy_kont(t)

    assert k["sygnal_ryzyka"].tolist() == [False, True, True, True, True]
    assert k["polecenie"].tolist() == [False, False, False, False, True]
