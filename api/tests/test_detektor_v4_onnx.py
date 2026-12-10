"""Liczenie palet v4 (`ai/detektor_dok/versions/v4_onnx/model.py`): przygotowanie klatki i NMS jak w Ultralytics."""

import numpy as np
import pytest

from api.ai.detektor_dok.versions.v4_onnx import model as v4


def test_dopelnij_klatke_klipu_do_640_x_384():
    obraz = np.full((360, 640, 3), 200, dtype=np.uint8)
    tensor, r, pasek = v4.dopelnij(obraz)
    assert tensor.shape == (1, 3, 384, 640) and tensor.dtype == np.float32
    assert r == 1.0 and pasek == (0, 12)
    assert np.allclose(tensor[0, :, :12], 114 / 255) and np.allclose(tensor[0, :, -12:], 114 / 255)
    assert np.allclose(tensor[0, :, 12:372], 200 / 255)


def test_dopelnij_klatke_anotacji_1280_x_720():
    tensor, r, pasek = v4.dopelnij(np.zeros((720, 1280, 3), dtype=np.uint8))
    assert tensor.shape == (1, 3, 384, 640) and r == 0.5 and pasek == (0, 12)


def test_nms_zostawia_najpewniejsza_z_nakladajacych_sie():
    ramki = np.array([[0, 0, 10, 10], [1, 1, 11, 11], [20, 20, 30, 30]], dtype=float)
    assert v4.nms(ramki, np.array([0.6, 0.9, 0.5]), 0.5).tolist() == [1, 2]


def _wyjscie(kotwice: list[tuple[float, float, float, float, list[float]]]) -> np.ndarray:
    """Wyjście sieci 1 × 8 × n z listy (cx, cy, w, h, [wyniki 4 klas]) w pikselach wejścia 640 × 384."""
    return np.array([[cx, cy, w, h, *k] for cx, cy, w, h, k in kotwice], dtype=np.float32).T[None]


def test_ramki_z_wyjscia_nms_z_klasa_i_powrot_do_klatki():
    wyjscie = _wyjscie(
        [
            (100, 112, 40, 40, [0.9, 0.1, 0, 0]),  # paleta
            (102, 112, 40, 40, [0.7, 0.0, 0, 0]),  # ta sama paleta, słabsza: odpada
            (101, 112, 40, 40, [0.0, 0.8, 0, 0]),  # karton w tym samym miejscu: inna klasa, zostaje
            (300, 200, 20, 20, [0.04, 0.0, 0, 0]),  # poniżej progu
        ]
    )
    ramki = v4.ramki_z_wyjscia(wyjscie, 0.05, 1.0, (0, 12), (360, 640))
    assert ramki.shape == (2, 6)
    assert ramki[:, 5].tolist() == [0, 1] and np.allclose(ramki[:, 4], [0.9, 0.8])
    assert np.allclose(ramki[0, :4], [80, 80, 120, 120])  # y minus pasek 12


def test_ramki_z_wyjscia_jak_ultralytics():
    """Losowe wyjście sieci: te same ramki co `non_max_suppression` z Ultralytics (z przeskalowaniem do klatki)."""
    torch = pytest.importorskip("torch")
    from ultralytics.utils.nms import non_max_suppression

    rng = np.random.default_rng(0)
    n = 5040
    cx, cy = rng.uniform(0, 640, n), rng.uniform(12, 372, n)
    w, h = rng.uniform(10, 80, n), rng.uniform(10, 80, n)
    wyniki = rng.uniform(0, 1, (4, n)) ** 6
    wyjscie = np.vstack([cx, cy, w, h, wyniki]).astype(np.float32)[None]
    nasze = v4.ramki_z_wyjscia(wyjscie, 0.1, 1.0, (0, 12), (360, 640))
    ich = non_max_suppression(torch.from_numpy(wyjscie), 0.1, 0.5, max_det=300)[0].numpy()
    ich[:, [1, 3]] = np.clip(ich[:, [1, 3]] - 12, 0, 360)
    ich[:, [0, 2]] = np.clip(ich[:, [0, 2]], 0, 640)
    assert len(nasze) == len(ich) > 0
    assert np.allclose(nasze, ich, atol=1e-4)


@pytest.mark.skipif(not v4.SCIEZKA_MODELU.exists(), reason="brak artefaktu: versions/v4_onnx/eksport.py")
def test_detektor_onnx_na_pustej_klatce():
    d = v4.wczytaj(watki=1)
    assert d.wersja == "v4_onnx" and d.klasy == ["paleta", "karton", "wozek_widlowy", "osoba"]
    ramki, czasy = d.wykryj_tablica(np.full((360, 640, 3), 114, dtype=np.uint8), 0.5)
    assert ramki.shape[1] == 6 and set(czasy) == {"przygotowanie", "siec", "nms"}
