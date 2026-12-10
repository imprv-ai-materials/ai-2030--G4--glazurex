"""Adapter plików wideo i funkcje raportu C4 (docs/c4_dane.md) na małych danych, bez data/."""

import cv2
import numpy as np
import pandas as pd
import pytest
from PIL import Image

from api.adapters.pliki import wideo
from api.ai.detektor_dok.evals.c4_dane import _nagranie, sprawdz_klipy, sprawdzian_k1, sprawdzian_w13


@pytest.fixture
def katalog(tmp_path):
    w = tmp_path / "data" / "wideo"
    for podkatalog in ["klatki_v1", "klatki_anotacja/images", "test_noc/images", "test_noc/labels", "klipy"]:
        (w / podkatalog).mkdir(parents=True)
    Image.new("RGB", (1280, 720), (250, 250, 250)).save(w / "klatki_v1" / "V1-001.jpg", format="JPEG")
    Image.new("RGB", (1280, 720), (10, 10, 10)).save(w / "test_noc" / "images" / "KN-001_f0001.jpg", format="JPEG")
    (w / "test_noc" / "labels" / "KN-001_f0001.txt").write_text("0 0.5 0.5 0.1 0.1\n")
    (w / "test_noc" / "coco.json").write_text("{}")
    (w / "klipy_test_gt.parquet").write_bytes(b"")
    zapis = cv2.VideoWriter(str(w / "klipy" / "KL-001.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 15, (64, 36))
    for i in range(30):
        zapis.write(np.full((36, 64, 3), i * 8, dtype=np.uint8))
    zapis.release()
    return tmp_path


def test_prawda_do_oceny_koncowej_zamknieta(katalog):
    for sciezka in [
        "data/wideo/klipy_test_gt.parquet",
        "data/wideo/test_noc/coco.json",
        "data/wideo/test_noc/labels/KN-001_f0001.txt",
        "data/wideo/../../README.md",
    ]:
        with pytest.raises(ValueError):
            wideo.sciezka_pliku(sciezka, katalog)
    # Nazwy plików anotacji wolno wypisać, a nagłówek zdjęcia nocnego odczytać.
    assert wideo.pliki("test_noc/labels", "*.txt", katalog) == ["data/wideo/test_noc/labels/KN-001_f0001.txt"]
    opis = wideo.opis_jpeg("data/wideo/test_noc/images/KN-001_f0001.jpg", katalog)
    assert (opis["format"], opis["szerokosc"], opis["wysokosc"], opis["tryb"]) == ("JPEG", 1280, 720, "RGB")


def test_klip_naglowek_odczyt_i_klatka(katalog):
    sciezka = "data/wideo/klipy/KL-001.mp4"
    naglowek = wideo.naglowek_klipu(sciezka, katalog)
    assert (naglowek["szerokosc"], naglowek["wysokosc"], naglowek["fps"]) == (64, 36, 15.0)
    assert wideo.policz_klatki(sciezka, katalog) == 30
    numery = [nr for nr, _ in wideo.klatki_klipu(sciezka, 15, katalog)]
    assert numery == [0, 15]
    klatka = wideo.klatka_klipu(sciezka, 29, katalog)
    assert klatka.shape == (36, 64, 3)
    assert wideo.jasnosc(klatka) > wideo.jasnosc(wideo.klatka_klipu(sciezka, 0, katalog))
    with pytest.raises(IndexError):
        wideo.klatka_klipu(sciezka, 30, katalog)


def test_jasnosc_wagi_kanalow():
    assert wideo.jasnosc(np.full((2, 2, 3), 100, dtype=np.uint8)) == pytest.approx(100.0)
    assert wideo.jasnosc(np.array([[[255, 0, 0]]], dtype=np.uint8)) == pytest.approx(0.299 * 255)


def test_nagranie_z_nazwy_klatki():
    assert _nagranie("KA-001_f0035.jpg") == "KA-001"
    assert _nagranie("V1-001.jpg") == ""


def test_sprawdz_klipy_wykrywa_niezgodnosc():
    przeglad = pd.DataFrame(
        {
            "id_klipu": ["KL-001", "KL-002"],
            "w_metadanych": [True, True],
            "plik_istnieje": [True, True],
            "kodek": ["h264", "h264"],
            "szerokosc": [640, 640],
            "wysokosc": [360, 360],
            "fps": [15, 15],
            "fps_naglowek": [15.0, 15.0],
            "klatek": [1549, 900],
            "klatek_w_naglowku": [1549, 900],
            "klatek_odczytanych": [1549, 899],
            "czas_s": [103.3, 60.0],
        }
    )
    wynik = sprawdz_klipy(przeglad).set_index("id_klipu")
    assert wynik.loc["KL-001", "zgodny"]
    assert not wynik.loc["KL-002", "klatki_ok"] and not wynik.loc["KL-002", "zgodny"]


def test_k1_regula_progu_noc_dzien():
    df = pd.DataFrame(
        {
            "oswietlenie": ["dzien"] * 3 + ["noc"] * 3 + ["pod_slonce"],
            "jasnosc": [150.0, 152.0, 148.0, 70.0, 72.0, 71.0, 160.0],
        }
    )
    tabela, wynik = sprawdzian_k1({"proba": df})
    assert wynik["proba"]["trafnie"] == 1.0 and not wynik["proba"]["obalil"]
    assert wynik["proba"]["prog"] == pytest.approx((150.0 + 71.0) / 2)
    odwrocone = df.assign(oswietlenie=["noc"] * 3 + ["dzien"] * 3 + ["pod_slonce"])
    assert sprawdzian_k1({"proba": odwrocone})[1]["proba"]["obalil"]
    assert set(tabela["oswietlenie"]) == {"dzien", "noc", "pod_slonce", "mokra_posadzka"}


def test_w13_test_dwumianowy():
    cechy = pd.DataFrame(
        {
            "cecha": ["podobna", "inna"],
            "klipy": [200, 200],
            "klipy_z_cecha": [92, 25],
            "operacje": [10000, 10000],
            "operacje_z_cecha": [4600, 130],
        }
    )
    wynik = sprawdzian_w13(cechy).set_index("cecha")
    assert not wynik.loc["podobna", "obalil"]
    assert wynik.loc["inna", "obalil"]


def test_prawda_klipow_test_wymaga_jawnej_oceny_koncowej(katalog):
    with pytest.raises(ValueError):
        wideo.prawda_klipow_test_do_oceny_koncowej(katalog_glowny=katalog)


def test_klatki_klipu_zwraca_pominiete_bez_obrazu(katalog):
    sciezka = "data/wideo/klipy/KL-001.mp4"
    lista = list(wideo.klatki_klipu(sciezka, 2, katalog, zwracaj_pominiete=True, watki_dekodowania=1))
    assert [nr for nr, _ in lista] == list(range(30))
    assert all((obraz is None) == (nr % 2 == 1) for nr, obraz in lista)
