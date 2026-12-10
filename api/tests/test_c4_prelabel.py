"""Szkic ramek Grounding DINO (docs/c4_prelabel.md): wybór klatek, frazy, YOLO i porównanie z zespołem, bez modelu."""

import numpy as np
import pandas as pd
import pytest
import torch

from api.ai.detektor_dok.prelabel import ocena, szkic


def test_frazy_tokenow_dziela_tekst_na_cztery_klasy():
    tokeny = ["[CLS]", "pal", "##let", ".", "cardboard", "box", ".", "fork", "##lift", ".", "person", ".", "[SEP]"]
    assert szkic.frazy_tokenow(tokeny) == [-1, 0, 0, -1, 1, 1, -1, 2, 2, -1, 3, -1, -1]
    with pytest.raises(ValueError):
        szkic.frazy_tokenow(["[CLS]", "pallet", ".", "[SEP]"])


def test_klasa_ramki_to_fraza_z_najwyzszym_wynikiem():
    frazy = [-1, 0, 0, -1, 1, 1, -1, 2, 2, -1, 3, -1, -1]
    logity = torch.full((3, 256), -10.0)
    logity[0, 1], logity[0, 4] = 2.0, 1.0  # paleta z kartonami: wygrywa „pallet”, druga „cardboard box”
    logity[1, 5] = 3.0  # karton
    logity[2, 10] = -2.0  # osoba z wynikiem poniżej progu CSV
    ramki = torch.tensor([[0.5, 0.5, 0.2, 0.2], [0.25, 0.25, 0.1, 0.1], [0.5, 0.5, 0.1, 0.1]])
    xyxy, wynik, klasa, druga, wynik_drugiej = szkic.ramki_z_wyjscia(logity, ramki, frazy, 100, 50)
    assert klasa.tolist() == [0, 1] and druga[0].item() == 1
    assert wynik[0].item() == pytest.approx(torch.sigmoid(torch.tensor(2.0)).item())
    assert wynik_drugiej[0].item() == pytest.approx(torch.sigmoid(torch.tensor(1.0)).item())
    assert xyxy[0].tolist() == pytest.approx([40.0, 20.0, 60.0, 30.0])


def test_linia_yolo_wzgledem_klatki():
    w = {"klasa": 2, "x0": 0.0, "y0": 360.0, "x1": 640.0, "y1": 720.0, "szerokosc_klatki": 1280, "wysokosc_klatki": 720}
    assert szkic.linia_yolo(w) == "2 0.250000 0.750000 0.500000 0.500000"


def test_wynikow_nie_wolno_zapisac_w_data(tmp_path):
    with pytest.raises(ValueError):
        szkic._katalog_wyjscia(szkic.KATALOG_DANYCH / "prelabel")
    assert (szkic._katalog_wyjscia(tmp_path / "prelabel") / "labels").is_dir()


def test_wybor_klatek_w_kolejnosci_pliku_bez_testu(monkeypatch):
    podzial = pd.DataFrame({"id_klipu": ["KA-002", "KA-001", "KA-003"], "podzial": ["walidacja", "test", "trening"]})
    monkeypatch.setattr(szkic.wideo, "wczytaj_parquet", lambda sciezka: podzial)
    pliki = [f"data/wideo/klatki_anotacja/images/KA-00{k}_f00{i}.jpg" for k in (1, 2, 3) for i in (2, 1)]
    monkeypatch.setattr(szkic.wideo, "pliki", lambda podkatalog, wzorzec: pliki)
    wybrane = szkic.wybierz_klatki(3)
    assert [w["klatka"] for w in wybrane] == ["KA-002_f001.jpg", "KA-002_f002.jpg", "KA-003_f001.jpg"]
    assert [w["podzial"] for w in wybrane] == ["walidacja", "walidacja", "trening"]


def test_dopasowanie_iou_i_liczby():
    klatki = pd.DataFrame({"klatka": ["a.jpg"], "podzial": ["trening"], "oswietlenie": ["dzien"]})
    zespol = pd.DataFrame(
        {"klatka": ["a.jpg"] * 3, "klasa": [1, 1, 3], "x0": [0, 100, 0], "y0": [0, 0, 0], "x1": [50, 150, 10],
         "y1": [50, 50, 10]}
    )  # fmt: skip
    det = pd.DataFrame(
        {"klatka": ["a.jpg"] * 2, "klasa": [1, 1], "wynik": [0.9, 0.8], "x0": [0, 0], "y0": [0, 0], "x1": [50, 50],
         "y1": [50, 50]}
    )  # fmt: skip
    dop = ocena.dopasowanie(det, zespol).set_index("klasa")
    # Dwie ramki detektora na tym samym kartonie: trafia jedna, druga jest nadmiarowa.
    assert dop.loc["karton", "trafione"] == 1
    assert dop.loc["karton", "recall"] == pytest.approx(0.5) and dop.loc["karton", "precision"] == pytest.approx(0.5)
    assert dop.loc["osoba", "recall"] == 0
    lz = ocena.liczby(klatki, det, zespol)
    karton = lz[lz["klasa"] == 1].iloc[0]
    assert (karton["detektor"], karton["zespol"]) == (2, 2)
    m = ocena.miary_liczby(lz).set_index("klasa")
    assert m.loc["osoba", "mae"] == 1.0 and m.loc["razem", "mae"] == 1.0


def test_iou():
    a = np.array([[0, 0, 10, 10]], dtype=float)
    b = np.array([[0, 0, 10, 10], [5, 0, 15, 10], [20, 20, 30, 30]], dtype=float)
    assert ocena.iou(a, b)[0].tolist() == pytest.approx([1.0, 1 / 3, 0.0])
