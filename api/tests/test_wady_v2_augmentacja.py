"""Wady płytek v2 (`versions/v2_augmentacja`): normalizacja z zapasem, augmentacja i próbkowanie, bez data/."""

import albumentations as A
import numpy as np
import pytest
import torch

from api.ai.wady_model import kolor
from api.ai.wady_model.dane import ODCHYLENIE_IMAGENET, SREDNIA_IMAGENET
from api.ai.wady_model.maska import KARTA
from api.ai.wady_model.versions.v2_augmentacja import augmentacja as aug
from api.ai.wady_model.versions.v2_augmentacja import model as v2


def _zdjecie(karta=(92, 84, 73), tlo=(163, 141, 108), plytka=(220, 215, 200)) -> tuple[np.ndarray, np.ndarray]:
    obraz = np.zeros((320, 320, 3), np.uint8)
    obraz[:] = tlo
    obraz[60:220, 70:270] = plytka
    obraz[289:315, 5:30] = karta
    maska = np.zeros((320, 320), bool)
    maska[60:220, 70:270] = True
    return obraz, maska


def test_normalizacja_z_zapasem_bez_przycinania_jasnej_plytki():
    obraz, _ = _zdjecie(plytka=(250, 250, 250))
    norm = kolor.normalizuj_z_zapasem(obraz)
    assert kolor.kolor_karty(norm) == pytest.approx([59, 59, 59], abs=0.5)
    # kanał B: 250 · 118 / 73 / 2 ≈ 202 < 255, a zwykła normalizacja przycina go do 255
    assert norm[100, 100, 2] == round(250 * 118 / 73 / 2)
    assert kolor.normalizuj(obraz)[100, 100, 2] == 255


def test_tensor_z_zapasem_w_skali_karty_118():
    tensor = v2.na_tensor_z_zapasem(np.full((320, 320, 3), 59, np.uint8))
    oczekiwane = (59 * 2 / 255 - np.array(SREDNIA_IMAGENET)) / np.array(ODCHYLENIE_IMAGENET)
    assert tensor.shape == (3, 320, 320)
    assert tensor[:, 0, 0].numpy() == pytest.approx(oczekiwane, abs=1e-5)


def test_podmiana_tasmy_zostawia_plytke_i_karte():
    obraz, maska = _zdjecie()
    po, jasna = aug.podmien_tasme(obraz, maska, np.random.default_rng(0), jasna=False)
    assert jasna is False
    assert (po[70:210, 80:260] == obraz[70:210, 80:260]).all()
    assert (po[KARTA][2:-2, 2:-2] == obraz[KARTA][2:-2, 2:-2]).all()
    assert np.abs(po[:40].astype(int) - obraz[:40].astype(int)).mean() > 50  # ciemna faktura zamiast jasnej taśmy
    # za mała maska: bez podmiany
    bez, nic = aug.podmien_tasme(obraz, np.zeros_like(maska), np.random.default_rng(0))
    assert nic is None and (bez == obraz).all()


def test_faktura_domyslnie_losuje_jasnosc_tak_samo_jak_przed_zmiana():
    # wymuszenie jasności nie zmienia losowania, gdy jej nie podajemy
    a, jasna_a = aug.faktura_tasmy(np.random.default_rng(5), 32, 32)
    rng = np.random.default_rng(5)
    jasna = bool(rng.random() < 0.5)
    b, _ = aug.faktura_tasmy(np.random.default_rng(5), 32, 32, jasna=jasna)
    assert jasna_a == jasna and not (a == b).all()  # druga wersja nie zużyła liczby na losowanie jasności
    jasne, _ = aug.faktura_tasmy(np.random.default_rng(1), 64, 64, jasna=True)
    ciemne, _ = aug.faktura_tasmy(np.random.default_rng(1), 64, 64, jasna=False)
    assert jasne.mean() > ciemne.mean() + 20


def test_homografia_pochylenia():
    assert aug.homografia_pochylenia(320, 320, 0, 0, 320) == pytest.approx(np.eye(3))
    h = aug.homografia_pochylenia(320, 320, 5, -5, 320)
    srodek = h @ np.array([159.5, 159.5, 1.0])
    assert srodek[:2] / srodek[2] == pytest.approx([159.5, 159.5])
    rog = h @ np.array([0.0, 0.0, 1.0])
    assert 0 < np.abs(rog[:2] / rog[2]).max() < 20  # róg przesunięty o kilka-kilkanaście pikseli, nie o pół kadru


def test_bez_koloru_dla_odchylki_odcienia():
    nazwy = lambda komp: [type(t).__name__ for t in komp.transforms]  # noqa: E731
    z_kolorem, bez = aug.kompozycja(True, 0), aug.kompozycja(False, 0)
    assert {"PlanckianJitter", "RandomBrightnessContrast"} <= set(nazwy(z_kolorem))
    assert not {"PlanckianJitter", "RandomBrightnessContrast"} & set(nazwy(bez))
    assert not any(isinstance(t, (A.RandomRotate90, A.Rotate, A.Transpose)) for t in z_kolorem.transforms)
    # dla odchylka_odcienia tylko geometria i szum: średni kolor płytki prawie bez zmian
    obraz, maska = _zdjecie()
    augmentacja = aug.Augmentacja(0)
    for _ in range(10):
        po = augmentacja(obraz, maska, aug.KLASA_BEZ_KOLORU)
        assert po[120:160, 150:190].reshape(-1, 3).mean(axis=0) == pytest.approx([220, 215, 200], abs=3)


def test_wagi_probkowania_po_polowie_linii_w_klasie():
    etykiety = ["ok"] * 10 + ["pekniecie"] * 5
    linie = [1, 1, 2, 2, 2, 2, 3, 3, 3, 3] + [1, 1, 1, 1, 2]
    wagi = aug.wagi_probkowania(etykiety, linie)
    assert wagi.sum() == pytest.approx(1.0)
    assert aug.udzial_linii_1(etykiety, linie, wagi) == pytest.approx({"ok": 0.5, "pekniecie": 0.5})
    assert wagi[:10].sum() == pytest.approx(10 / 15)  # udział klasy bez zmian
    # klasa tylko z jednego światła: wagi jak bez próbkowania
    w2 = aug.wagi_probkowania(["ok", "ok"], [2, 3])
    assert w2 == pytest.approx([0.5, 0.5])


def test_model_v2_normalizuje_wejscie():
    siec = torch.nn.Sequential(torch.nn.AdaptiveAvgPool2d(1), torch.nn.Flatten(), torch.nn.Linear(3, 6))
    model = v2.Model(siec, torch.device("cpu"))
    zimne, _ = _zdjecie(karta=(118, 118, 118), tlo=(58, 59, 63), plytka=(150, 150, 150))
    # to samo zdjęcie pod „ciepłym” światłem: każdy kanał przemnożony jak karta
    mnozniki = np.array([92, 84, 73]) / 118
    cieple = np.clip(np.rint(zimne * mnozniki), 0, 255).astype(np.uint8)
    p = model.prawdopodobienstwa([zimne, cieple])
    assert p.shape == (2, 6) and p.sum(axis=1) == pytest.approx([1, 1], abs=1e-5)
    assert p[0] == pytest.approx(p[1], abs=0.02)


def test_flagi_ablacji_wylaczaja_elementy():
    obraz, maska = _zdjecie()
    nic = aug.Augmentacja(0, tlo=False, barwa=False, geometria=False)
    assert all((nic(obraz, maska, k) == obraz).all() for k in ("ok", "pekniecie", aug.KLASA_BEZ_KOLORU))
    tylko_tlo = aug.Augmentacja(0, tlo=True, barwa=False, geometria=False)
    wyniki = [tylko_tlo(obraz, maska, "ok") for _ in range(20)]
    assert all((w[62:218, 72:268] == obraz[62:218, 72:268]).all() for w in wyniki)  # wnętrze płytki nietknięte
    assert any((w[:40] != obraz[:40]).any() for w in wyniki)  # taśma podmieniona (p 0,8)
    barwa = aug.Augmentacja(0, tlo=False, barwa=True, geometria=False)
    assert any(np.abs(barwa(obraz, maska, "ok").astype(int) - obraz).max() > 3 for _ in range(10))
    assert all((barwa(obraz, maska, aug.KLASA_BEZ_KOLORU) == obraz).all() for _ in range(5))


def test_konfiguracja_pelna_v2():
    from api.ai.wady_model.versions.v2_ablacja_1_normalizacja.trening import KONFIGURACJA as k1
    from api.ai.wady_model.versions.v2_ablacja_4_balans.trening import KONFIGURACJA as k4
    from api.ai.wady_model.versions.v2_augmentacja.trening import PELNA

    assert PELNA.tlo and PELNA.barwa and PELNA.balans and PELNA.geometria
    assert not k1.augmentuje and not k1.balans
    assert k4.tlo and k4.barwa and k4.balans and not k4.geometria
