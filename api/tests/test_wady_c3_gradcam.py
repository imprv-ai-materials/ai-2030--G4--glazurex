"""Grad-CAM Wad płytek (`ai/wady_model/evals/c3_gradcam.py`) na małych danych, bez data/ i bez modeli."""

import numpy as np
import pandas as pd
import pytest
import torch

from api.ai.wady_model.evals import c3_gradcam


def _maska() -> np.ndarray:
    """Płytka 200 × 200 na środku kadru 320 × 320."""
    maska = np.zeros((320, 320), bool)
    maska[60:260, 60:260] = True
    return maska


def test_obszary_maski():
    o = c3_gradcam.obszary_maski(_maska())
    assert o["poza"].sum() == 320 * 320 - 200 * 200
    # piksel 32 px od płytki jeszcze nie jest „daleko”, piksel 40 px już tak; róg kadru też
    assert not o["daleko"][150, 60 - 32] and o["daleko"][150, 60 - 40] and o["daleko"][0, 0]
    assert o["karta"].sum() == 36 * 35  # cała strefa karty leży poza płytką
    assert not (o["karta"] & ~o["poza"]).any() and not (o["daleko"] & ~o["poza"]).any()


def test_udzialy_mapa_na_plytce_i_poza():
    o = c3_gradcam.obszary_maski(_maska())
    na_plytce = _maska().astype(np.float32)
    assert c3_gradcam.udzialy(na_plytce, o) == {"poza": 0.0, "daleko": 0.0, "karta": 0.0}
    w_karcie = np.zeros((320, 320), np.float32)
    w_karcie[300, 10] = 1.0
    assert c3_gradcam.udzialy(w_karcie, o) == {"poza": 1.0, "daleko": 1.0, "karta": 1.0}
    pol_na_pol = na_plytce * 3 + w_karcie * 3 * 200 * 200  # tyle samo masy na płytce i w karcie
    assert c3_gradcam.udzialy(pol_na_pol, o)["poza"] == pytest.approx(0.5)
    assert np.isnan(c3_gradcam.udzialy(np.zeros((320, 320), np.float32), o)["poza"])


def test_powierzchnia_to_odsetek_kadru():
    o = c3_gradcam.obszary_maski(_maska())
    assert c3_gradcam.powierzchnia(o)["poza"] == pytest.approx(1 - 200 * 200 / 320**2)


def test_bootstrap_par_kierunek():
    a, b = np.full(50, 0.4), np.full(50, 0.2)
    wynik = c3_gradcam.bootstrap_par(a, b)
    assert wynik["roznica"] == pytest.approx(0.2) and wynik["odsetek_losowan_bez_wzrostu"] == 0.0
    assert c3_gradcam.bootstrap_par(b, a)["odsetek_losowan_bez_wzrostu"] == 1.0


def test_bootstrap_grup_rozne_liczebnosci():
    wynik = c3_gradcam.bootstrap_grup(np.linspace(0.3, 0.5, 30), np.linspace(0.0, 0.2, 70))
    assert wynik["zdjecia_a"] == 30 and wynik["zdjecia_b"] == 70
    assert wynik["roznica"] == pytest.approx(0.3) and wynik["odsetek_losowan_bez_wzrostu"] == 0.0


def test_wybierz_przyklady_stale_i_warstwami():
    klasy = list(c3_gradcam.PRZYKLADY)
    wiersze = pd.DataFrame(
        {"id_zdjecia": [f"IMG-{i:06d}" for i in range(100)], "etykieta": [klasy[i % 5] for i in range(100)]}
    )
    a = c3_gradcam.wybierz_przyklady(wiersze)
    b = c3_gradcam.wybierz_przyklady(wiersze.sample(frac=1, random_state=1))  # kolejność wierszy nie ma znaczenia
    assert a["id_zdjecia"].tolist() == b["id_zdjecia"].tolist()
    assert len(a) == 12 and a["etykieta"].value_counts().to_dict() == c3_gradcam.PRZYKLADY


def test_przebieg_na_malej_sieci():
    """Grad-CAM z biblioteki na sieci z warstwą `bn2`: mapa 320 × 320 w 0-1 i pola 10 × 10."""

    class Siec(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.conv = torch.nn.Conv2d(3, 4, kernel_size=32, stride=32)
            self.bn2 = torch.nn.BatchNorm2d(4)
            self.glowica = torch.nn.Linear(4, 6)

        def forward(self, x):
            return self.glowica(torch.relu(self.bn2(self.conv(x))).mean(dim=(2, 3)))

    torch.manual_seed(0)
    obrazy = [np.random.default_rng(i).integers(0, 255, (320, 320, 3), dtype=np.uint8) for i in range(3)]
    wynik = c3_gradcam.przebieg(Siec(), obrazy, c3_gradcam.na_tensor, np.array([1, 2, 3]))
    assert wynik["pola"].shape == (3, 10, 10) and len(wynik["mapy"]) == 3
    assert wynik["mapy"][0].shape == (320, 320) and wynik["mapy"][0].min() >= 0 and wynik["mapy"][0].max() <= 1
