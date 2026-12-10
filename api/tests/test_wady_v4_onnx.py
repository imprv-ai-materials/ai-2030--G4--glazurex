"""Wady płytek v4 (`versions/v4_onnx`) i ocena `evals/c3_edge.py` na małych danych, bez data/ i bez artefaktów."""

import json

import numpy as np
import pandas as pd
import pytest

from api.ai.wady_model import dane
from api.ai.wady_model.evals import c3_edge
from api.ai.wady_model.versions.v2_augmentacja import model as v2
from api.ai.wady_model.versions.v3_al import model as v3_al
from api.ai.wady_model.versions.v4_onnx import eksport
from api.ai.wady_model.versions.v4_onnx import model as v4


@pytest.mark.parametrize("rozmiar", [320, 400])
def test_przygotowanie_w_numpy_jak_w_treningu(rozmiar):
    obraz = np.random.default_rng(0).integers(0, 256, size=(rozmiar, rozmiar, 3), dtype=np.uint8)
    x = v4.przygotuj(obraz)
    assert x.shape == (3, 320, 320) and x.dtype == np.float32
    assert np.allclose(x, v2.przygotuj(obraz).numpy(), atol=1e-5)


def test_stale_i_klasy_jak_w_zrodle():
    assert np.allclose(v4.SREDNIA_IMAGENET.ravel(), dane.SREDNIA_IMAGENET)
    assert np.allclose(v4.ODCHYLENIE_IMAGENET.ravel(), dane.ODCHYLENIE_IMAGENET)
    assert v4.KLASY_WERSJI == v3_al.KLASY_WERSJI and v4.Model.klasy == v3_al.Model.klasy


def test_softmax_sumuje_sie_do_jednego():
    p = v4.softmax(np.array([[1.0, 2.0, 3.0], [1000.0, 0.0, -1000.0]], dtype=np.float32))
    assert np.allclose(p.sum(axis=1), 1) and p[1, 0] == pytest.approx(1.0)


def test_kalibracja_po_rowno_z_kazdego_oswietlenia_i_powtarzalna():
    uczaca = pd.DataFrame(
        {
            "id_zdjecia": [f"IMG-{i:06d}" for i in range(500)],
            "warunki": ["L1_zimne"] * 300 + ["L23_cieple"] * 200,
            "etykieta": ["ok"] * 500,
        }
    )
    a, b = eksport.wybierz_kalibracje(uczaca, 100), eksport.wybierz_kalibracje(uczaca.sample(frac=1, random_state=1))
    assert a["warunki"].value_counts().to_dict() == {"L1_zimne": 100, "L23_cieple": 100}
    assert a["id_zdjecia"].is_unique and a["id_zdjecia"].tolist() == b["id_zdjecia"].tolist()


def test_czytnik_kalibracji_konczy_sie_none():
    czytnik = eksport.Kalibracja([np.zeros((3, 320, 320), dtype=np.float32)] * 3)
    wejscia = list(czytnik)
    assert len(wejscia) == 3 and wejscia[0][v4.WEJSCIE].shape == (1, 3, 320, 320) and czytnik.get_next() is None


def _pred(przewidziane):
    etykiety = ["pekniecie", "odprysk", "ok", "ok", "plama_szkliwa"]
    return pd.DataFrame(
        {
            "id_zdjecia": list("abcde"),
            "etykieta": etykiety,
            "linia": [1, 2, 3, 1, 2],
            "przewidziana": przewidziane,
            "p_ok": [0.1] * 5,
        }
    )


def test_regula_int8_wykrywa_zgubiona_wade_krytyczna():
    fp32 = _pred(["pekniecie", "odprysk", "ok", "ok", "plama_szkliwa"])
    int8 = _pred(["pekniecie", "ok", "ok", "ok", "plama_szkliwa"])
    w = c3_edge.porownaj_warianty(fp32, int8)
    assert w["zgubione_krytyczne"] == ["b"] and not w["int8_spelnia_regule"]
    assert w["spadek_accuracy_pp"] == pytest.approx(20.0)


def test_regula_int8_przepuszcza_identyczne_przewidywania():
    fp32 = _pred(["pekniecie", "odprysk", "ok", "plama_szkliwa", "plama_szkliwa"])
    w = c3_edge.porownaj_warianty(fp32, fp32.copy())
    assert w["int8_spelnia_regule"] and w["spadek_accuracy_pp"] == 0 and w["zmienione_klasy"] == 0


def test_wybrany_wariant_zgodny_z_decyzja_z_walidacji():
    if not c3_edge.SCIEZKA_WYNIKOW.exists():
        pytest.skip("brak wyniki_c3_edge.json")
    assert json.loads(c3_edge.SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))["decyzja"] == v4.WYBRANY
