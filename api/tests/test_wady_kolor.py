"""Normalizacja kolorów do karty szarości i CIELAB (`ai/wady_model/kolor.py`) na sztucznych zdjęciach."""

import cv2
import numpy as np
import pytest

from api.ai.wady_model import kolor


def _zdjecie(karta=(92, 84, 73), tlo=(163, 141, 108)) -> np.ndarray:
    obraz = np.zeros((320, 320, 3), np.uint8)
    obraz[:] = tlo
    obraz[289:315, 5:30] = karta
    return obraz


def test_normalizacja_ustawia_karte_na_118():
    obraz = _zdjecie()
    po = kolor.normalizuj(obraz)
    assert kolor.kolor_karty(po) == pytest.approx([118, 118, 118], abs=0.5)
    # tło mnożone tym samym mnożnikiem co karta w każdym kanale, przycięte do 255
    assert po[0, 0].tolist() == [round(163 * 118 / 92), round(141 * 118 / 84), round(108 * 118 / 73)]
    assert po.dtype == np.uint8
    assert kolor.normalizuj(_zdjecie(tlo=(250, 250, 250)))[0, 0].tolist() == [255, 255, 255]


def test_zdjecie_spod_zimnego_swiatla_prawie_bez_zmian():
    po = kolor.normalizuj(_zdjecie(karta=(118, 118, 118), tlo=(58, 59, 63)))
    assert po[0, 0].tolist() == [58, 59, 63]


def test_lab_biel_szarosc_i_zgodnosc_z_opencv():
    assert kolor.na_lab(np.array([255, 255, 255])) == pytest.approx([100, 0, 0], abs=0.01)
    assert kolor.na_lab(np.array([0, 0, 0])) == pytest.approx([0, 0, 0], abs=1e-6)
    rng = np.random.default_rng(0)
    rgb = rng.integers(0, 256, (50, 3))
    opencv = cv2.cvtColor(rgb.reshape(1, -1, 3).astype(np.float32) / 255, cv2.COLOR_RGB2LAB).reshape(-1, 3)
    assert np.abs(kolor.na_lab(rgb) - opencv).max() < 0.5


def test_delta_e76():
    assert kolor.delta_e76([50, 0, 0], [53, 4, 0]) == pytest.approx(5.0)
    assert kolor.delta_e76(np.zeros((4, 3)), np.ones((4, 3))).shape == (4,)
