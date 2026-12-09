"""Adapter zdjęć płytek i statystyki raportu C3 (docs/c3_zbiory.md) na małych danych, bez data/."""

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from api.adapters.pliki import zdjecia
from api.ai.wady_model.evals.c3_zbiory import permutacje_etykiet, sprawdzian_k4, v_cramera


@pytest.fixture
def katalog(tmp_path):
    for zbior, nazwa, kolor in [("trening", "IMG-000001.jpg", (200, 10, 10)), ("pula", "IMG-000002.jpg", (0, 0, 0))]:
        (tmp_path / "data" / "obrazy" / zbior).mkdir(parents=True)
        Image.new("RGB", (320, 320), kolor).save(tmp_path / "data" / "obrazy" / zbior / nazwa, format="JPEG")
    return tmp_path


def test_pliki_na_dysku_zapisane_jak_kolumna_sciezka(katalog):
    assert zdjecia.pliki_na_dysku(katalog) == [
        "data/obrazy/pula/IMG-000002.jpg",
        "data/obrazy/trening/IMG-000001.jpg",
    ]


def test_opis_pliku_i_wczytanie(katalog):
    opis = zdjecia.opis_pliku("data/obrazy/trening/IMG-000001.jpg", katalog)
    assert (opis["format"], opis["szerokosc"], opis["wysokosc"], opis["tryb"]) == ("JPEG", 320, 320, "RGB")
    assert len(opis["md5"]) == 32
    obraz = zdjecia.wczytaj_rgb("data/obrazy/trening/IMG-000001.jpg", katalog)
    assert obraz.shape == (320, 320, 3) and obraz.dtype == np.uint8
    assert obraz[..., 0].mean() > 150


def test_sciezka_spoza_obrazow_odrzucona(katalog):
    with pytest.raises(ValueError):
        zdjecia.sciezka_pliku("data/obrazy/../README.md", katalog)


def test_v_cramera_skrajne_przypadki():
    x = np.array([0, 0, 1, 1, 2, 2] * 10)
    assert v_cramera(x, x) == pytest.approx(1.0)
    y = np.array([0, 1] * 30)
    assert v_cramera(np.repeat([0, 1], 30), y) == pytest.approx(0.0)


def test_permutacje_rozrozniaja_zwiazek_od_szumu():
    rng = np.random.default_rng(0)
    klasa = pd.Series(rng.choice(["ok", "wada"], size=400))
    zwiazana = klasa.map({"ok": "linia 2", "wada": "linia 1"})
    losowa = pd.Series(rng.choice(["A", "B", "C"], size=400))
    assert permutacje_etykiet(klasa, zwiazana, permutacje=200)["p"] < 0.01
    assert permutacje_etykiet(klasa, losowa, permutacje=200)["p"] > 0.01


def test_k4_regula_progu_na_jasnosci_karty():
    karta = pd.DataFrame(
        {
            "warunki": ["L1_zimne"] * 3 + ["L23_cieple"] * 3,
            "jasnosc": [117.0, 118.0, 116.0, 85.0, 84.0, 86.0],
            "r": 1.0,
            "g": 1.0,
            "b": 1.0,
            "odchylenie_jasnosci": 1.0,
        }
    )
    tabela, wynik = sprawdzian_k4(karta)
    assert wynik["trafnie_przypisane"] == 1.0 and not wynik["obalil"]
    assert set(tabela["warunki"]) == {"L1_zimne", "L23_cieple"}
