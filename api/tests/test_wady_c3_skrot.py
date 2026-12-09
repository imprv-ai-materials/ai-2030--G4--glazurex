"""Sonda skrótu Wad płytek (`ai/wady_model/evals/c3_skrot.py`) na sztucznych zdjęciach, bez data/."""

import numpy as np
import pandas as pd
import pytest

import api.ai.wady_model.evals.c3_skrot as c3_skrot


def _zdjecie(tlo=(60, 60, 66), plytka=(66, 70, 72), ziarno: int = 0) -> np.ndarray:
    """Taśma z drobną fakturą, płytka 200 × 160 px i karta szarości w lewym dolnym rogu."""
    rng = np.random.default_rng(ziarno)
    obraz = np.clip(np.array(tlo, float) + rng.normal(0, 3, (320, 320, 3)), 0, 255)
    obraz[60:220, 70:270] = np.array(plytka, float) + rng.normal(0, 1, (160, 200, 3))
    obraz[289:315, 5:30] = 118
    return obraz.astype(np.uint8)


@pytest.mark.parametrize("plytka", [(66, 70, 72), (220, 220, 215)])
def test_maska_czworokat_a_tasma_bez_plytki_i_karty(plytka):
    # ciemna płytka na ciemnej taśmie (jak Grafit) i jasna płytka
    m = c3_skrot.maska_plytki(_zdjecie(plytka=plytka))
    assert len(m["wielokat"]) == 4
    assert m["maska"][70:210, 80:260].all() and not m["maska"][:40, :].any()
    assert not m["tasma"][60:220, 70:270].any(), "piksele płytki nie mogą trafić do taśmy"
    assert not m["tasma"][c3_skrot.STREFA_KARTY].any(), "karta szarości nie może trafić do taśmy"
    assert m["tasma"].sum() > 20000


def test_cechy_kolor_tasmy_i_karty():
    c = c3_skrot.cechy_zdjecia(_zdjecie(tlo=(160, 140, 108)))
    assert c["tasma_r"] == pytest.approx(160, abs=1) and c["tasma_b"] == pytest.approx(108, abs=1)
    assert c["karta_g"] == pytest.approx(118) and c["czworokat"] and c["dotyka_krawedzi"] == 0.0
    assert c["odchylenie_jasnosci_tasmy"] < 5


def test_sprawdzian_linii_progi():
    def linia(nr, wady, ok_kontroler):
        return {
            "linia": nr,
            "wady_nazwane_wada": {"trafione": wady, "zdjecia": 100, "wartosc": wady / 100},
            "ok_do_kontrolera": {"trafione": ok_kontroler, "zdjecia": 100, "wartosc": ok_kontroler / 100},
        }

    assert c3_skrot.sprawdzian_linii([linia(2, 40, 1), linia(3, 30, 0)])["werdykt"] == "nie obalił"
    assert c3_skrot.sprawdzian_linii([linia(2, 60, 1), linia(3, 30, 0)])["werdykt"] == "obalił"
    assert c3_skrot.sprawdzian_linii([linia(2, 40, 12), linia(3, 40, 0)])["werdykt"] == "obalił"
    assert c3_skrot.sprawdzian_linii([linia(2, 40, 1)])["werdykt"] == "nie dotyczy"


def test_permutacje_s1b_tasuja_tez_walidacje():
    # kolory w dwóch skupiskach, etykieta związana ze skupiskiem: S1 (tasowana tylko część ucząca) daje często AUC
    # daleko od 0,5, a S1b (tasowane obie części) wokół 0,5
    rng = np.random.default_rng(1)
    n = 400
    swiatlo = rng.integers(0, 2, n)
    wada = (rng.random(n) < np.where(swiatlo == 1, 0.8, 0.2)).astype(int)
    cechy = pd.DataFrame(
        {k: 60 + 100 * swiatlo + rng.normal(0, 1, n) for k in c3_skrot.KOLORY}
        | {"wada": wada, "czesc": np.where(np.arange(n) < 300, "uczaca", "walidacja")}
    )
    stare = c3_skrot.PERMUTACJE
    c3_skrot.PERMUTACJE = 40
    try:
        s1 = c3_skrot.permutacje_s1(cechy, c3_skrot.KOLORY)
        s1b = c3_skrot.permutacje_s1(cechy, c3_skrot.KOLORY, tasuj_walidacje=True)
    finally:
        c3_skrot.PERMUTACJE = stare
    assert np.abs(s1 - 0.5).mean() > 2 * np.abs(s1b - 0.5).mean()
