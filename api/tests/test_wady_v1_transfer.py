"""Wady płytek v1: zbiór danych, podział walidacji, kontrakt modelu i pomocnicze funkcje oceny (bez data/ i bez MPS)."""

import json

import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image

from api.ai.wady_model.base import KLASY, KRYTYCZNE, ROZMIAR_WEJSCIA
from api.ai.wady_model.dane import (
    ODCHYLENIE_IMAGENET,
    SREDNIA_IMAGENET,
    ZdjeciaPlytek,
    na_tensor,
    numer_klasy,
    podzial_walidacji,
)
from api.ai.wady_model.evals.c3_v1_transfer import przemaluj, regula_linii, wada_ok
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG, Model, utworz_siec

CPU = torch.device("cpu")


def test_na_tensor_normalizacja_imagenet_i_rozmiar():
    bialy = np.full((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA, 3), 255, dtype=np.uint8)
    t = na_tensor(bialy)
    assert t.shape == (3, ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA)
    oczekiwane = [(1 - s) / o for s, o in zip(SREDNIA_IMAGENET, ODCHYLENIE_IMAGENET)]
    assert t[:, 0, 0].tolist() == pytest.approx(oczekiwane, abs=1e-5)
    assert na_tensor(np.zeros((100, 200, 3), dtype=np.uint8)).shape == (3, ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA)


def test_numer_klasy():
    assert numer_klasy("ok") == 0 and numer_klasy("wypaczenie") == len(KLASY) - 1
    assert numer_klasy(None) == -1 and numer_klasy(float("nan")) == -1
    with pytest.raises(ValueError):
        numer_klasy("naklucie_szkliwa")


def test_zbior_czyta_zdjecia_i_etykiety(tmp_path):
    (tmp_path / "data" / "obrazy" / "trening").mkdir(parents=True)
    Image.new("RGB", (320, 320), (10, 20, 30)).save(tmp_path / "data/obrazy/trening/IMG-000001.jpg")
    wiersze = pd.DataFrame({"sciezka": ["data/obrazy/trening/IMG-000001.jpg"], "etykieta": ["odprysk"]})
    zbior = ZdjeciaPlytek(wiersze, katalog_glowny=tmp_path, pamiec=True)
    x, y = zbior[0]
    assert len(zbior) == 1 and x.shape == (3, 320, 320) and y == KLASY.index("odprysk")
    assert zbior.obraz(0) is zbior.obraz(0)


def _trening_syntetyczny() -> pd.DataFrame:
    wiersze = []
    for i in range(600):
        wiersze.append({"id_zdjecia": f"IMG-{i:06d}", "etykieta": KLASY[i % 6], "linia": 1 + (i // 6) % 3})
    return pd.DataFrame(wiersze)


def test_podzial_warstwowy_powtarzalny():
    trening = _trening_syntetyczny()
    walidacja = podzial_walidacji(trening, udzial=0.15, ziarno=7)
    assert walidacja == podzial_walidacji(trening.sample(frac=1, random_state=1), udzial=0.15, ziarno=7)
    assert len(walidacja) == 90
    w = trening[trening["id_zdjecia"].isin(walidacja)]
    assert w.groupby(["etykieta", "linia"]).size().between(4, 6).all()
    assert podzial_walidacji(trening, udzial=0.15, ziarno=8) != walidacja


@pytest.fixture(scope="module")
def model():
    torch.manual_seed(0)
    return Model(utworz_siec(wagi_imagenet=False), CPU)


def test_kontrakt_prawdopodobienstwa_i_ocena(model):
    zdjecia = [np.random.default_rng(i).integers(0, 255, (320, 320, 3), dtype=np.uint8) for i in range(3)]
    p = model.prawdopodobienstwa(zdjecia)
    assert p.shape == (3, len(KLASY))
    assert p.sum(axis=1) == pytest.approx(np.ones(3), abs=1e-5)
    ocena = model.ocen(zdjecia[:1])[0]
    krytyczne = sum(ocena.prawdopodobienstwa[k] for k in KRYTYCZNE)
    assert ocena.p_krytycznej == pytest.approx(krytyczne)
    assert ocena.klasa == max(ocena.prawdopodobienstwa, key=ocena.prawdopodobienstwa.get)


def test_zapis_i_wczytanie_sprawdza_sha256(model, tmp_path):
    zdjecie = [np.full((320, 320, 3), 128, dtype=np.uint8)]
    opis = model.zapisz(tmp_path / "artefakty", {"wersja": "test"}, tmp_path / "artefakty.json")
    assert (
        json.loads((tmp_path / "artefakty.json").read_text())["pliki"][PLIK_WAG]["sha256"]
        == opis["pliki"][PLIK_WAG]["sha256"]
    )
    wczytany = Model.wczytaj(tmp_path / "artefakty", tmp_path / "artefakty.json", urzadzenie=CPU)
    assert wczytany.prawdopodobienstwa(zdjecie) == pytest.approx(model.prawdopodobienstwa(zdjecie), abs=1e-6)
    with open(tmp_path / "artefakty" / PLIK_WAG, "ab") as plik:
        plik.write(b"\0")
    with pytest.raises(ValueError):
        Model.wczytaj(tmp_path / "artefakty", tmp_path / "artefakty.json", urzadzenie=CPU)


def test_regula_linii_i_wada_ok():
    uczaca = pd.DataFrame({"etykieta": ["odprysk", "odprysk", "ok", "ok", "ok"], "linia": [1, 1, 1, 2, 3]})
    assert regula_linii(uczaca) == {1: True, 2: False, 3: False}
    pred = pd.DataFrame(
        {
            "etykieta": ["pekniecie", "ok", "ok", "odprysk"],
            "przewidziana": ["ok", "plama_szkliwa", "ok", "odprysk"],
            "linia": [1, 1, 2, 2],
        }
    )
    t = wada_ok(pred).set_index("swiatlo")
    assert t.loc["zimne (linia 1)", "krytyczne_uznane_za_ok"] == 1
    assert t.loc["zimne (linia 1)", "falszywe_alarmy"] == 1.0
    assert t.loc["ciepłe (linie 2, 3)", "czulosc_wad"] == 1.0
    assert t.loc["razem", "zdjecia"] == 4


def test_przemaluj_mnozy_kanaly_i_przycina():
    obraz = np.full((2, 2, 3), 200, dtype=np.uint8)
    wynik = przemaluj(obraz, np.array([0.5, 1.0, 2.0]))
    assert wynik[0, 0].tolist() == [100, 200, 255] and wynik.dtype == np.uint8
