"""Spójność anotacji zespołu (docs/c4_anotacje.md): geometria ramek, test permutacyjny i zamknięta część testowa."""

import json

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from api.adapters.pliki import wideo
from api.ai.detektor_dok.evals.c4_anotacje import (
    cechy_ramek,
    palety_z_kartonami,
    permutacja_nagran,
    udzial_pola,
    w_calosci,
    zgodnosc_yolo_coco,
)


@pytest.fixture
def katalog(tmp_path):
    w = tmp_path / "data" / "wideo" / "klatki_anotacja"
    (w / "labels_zespol").mkdir(parents=True)
    pq.write_table(
        pa.table({"id_klipu": ["KA-001", "KA-002", "KA-003"], "podzial": ["trening", "walidacja", "test"]}),
        w / "podzial_grupowy.parquet",
    )
    coco = {
        "images": [
            {"id": i, "file_name": f"{k}_f0001.jpg", "id_klipu": k, "oswietlenie": "dzien", "anotator": "A"}
            for i, k in enumerate(["KA-001", "KA-002", "KA-003"], start=1)
        ],
        "annotations": [
            {"id": i, "image_id": i, "category_id": 0, "bbox": [10, 10, 100, 100], "area": 1e4, "iscrowd": 0}
            for i in [1, 2, 3]
        ],
        "categories": [{"id": 0, "name": "paleta"}],
    }
    (w / "labels_zespol" / "zespol_coco.json").write_text(json.dumps(coco))
    return tmp_path


def test_coco_zespolu_bez_czesci_testowej(katalog):
    coco = wideo.coco_zespolu(katalog_glowny=katalog)
    assert [o["id_klipu"] for o in coco["images"]] == ["KA-001", "KA-002"]
    assert [o["podzial"] for o in coco["images"]] == ["trening", "walidacja"]
    assert [a["image_id"] for a in coco["annotations"]] == [1, 2]
    with pytest.raises(ValueError):
        wideo.coco_zespolu(("trening", "test"), katalog_glowny=katalog)


def test_udzial_pola_i_w_calosci():
    karton = np.array([[10.0, 10.0, 20.0, 20.0], [95.0, 10.0, 105.0, 20.0], [200.0, 200.0, 210.0, 210.0]])
    paleta = np.array([[0.0, 0.0, 100.0, 100.0]])
    assert udzial_pola(karton, paleta)[:, 0].tolist() == [1.0, 0.5, 0.0]
    assert w_calosci(karton, paleta)[:, 0].tolist() == [True, False, False]
    # Karton wystający o 1 px mieści się w tolerancji 2 px, a bez tolerancji nie.
    wystaje = np.array([[-1.0, 10.0, 20.0, 20.0]])
    assert not w_calosci(wystaje, paleta)[0, 0]
    assert w_calosci(wystaje, paleta, 2.0)[0, 0]


def _ramki(wiersze):
    df = pd.DataFrame(wiersze, columns=["klatka", "klasa", "x0", "y0", "x1", "y1", "anotator", "nagranie"])
    return df


def test_cechy_ramek_kartony_na_palecie_i_luzne():
    ramki = _ramki(
        [
            ("k1", "paleta", 100, 100, 300, 400, "B", "N1"),
            ("k1", "karton", 110, 110, 200, 200, "B", "N1"),  # w całości na palecie
            ("k1", "karton", 120, 120, 210, 210, "B", "N1"),  # na palecie, prawie cały w ramce poprzedniego
            ("k1", "karton", 500, 500, 560, 560, "B", "N1"),  # luźny
            ("k1", "osoba", 600, 100, 700, 400, "B", "N1"),
        ]
    )
    c = cechy_ramek(ramki).set_index(["klasa", "x0"])
    assert c.loc[("karton", 110), "w_calosci"] and c.loc[("karton", 110), "na_palecie"]
    assert c.loc[("karton", 500), "luzny"] and not c.loc[("karton", 500), "na_palecie"]
    assert c.loc[("karton", 120), "zakryty_przez_karton"] > 0.5
    assert c.loc[("paleta", 100), "kartonow_na_palecie"] == 2
    assert c.loc[("osoba", 600), "udzial_w_wozku"] == 0.0


def test_karton_na_palecie_pietrowanej_przypisany_raz():
    # Dwie nachodzące ramki palet (paleta piętrowana) i jeden karton w obu: leży „na” obu, ale liczy się raz,
    # przy palecie z największą częścią jego pola.
    ramki = _ramki(
        [
            ("k1", "paleta", 100, 100, 300, 400, "B", "N1"),
            ("k1", "paleta", 100, 50, 300, 330, "B", "N1"),
            ("k1", "karton", 150, 250, 250, 350, "B", "N1"),  # 100% pola w pierwszej, 80% w drugiej
        ]
    )
    c = cechy_ramek(ramki)
    palety = c[c["klasa"] == "paleta"].set_index("y0")
    assert palety["kartonow_na_palecie"].tolist() == [1, 1]
    assert palety.loc[100, "kartonow_przypisanych"] == 1 and palety.loc[50, "kartonow_przypisanych"] == 0


def test_palety_z_kartonami_wykrywa_nagranie_mieszane():
    ramki = _ramki(
        [
            ("k1", "paleta", 0, 0, 100, 100, "B", "N1"),
            ("k1", "karton", 10, 10, 50, 50, "B", "N1"),
            ("k2", "paleta", 0, 0, 100, 100, "B", "N1"),
            ("k3", "paleta", 0, 0, 100, 100, "A", "N2"),
            ("k4", "paleta", 0, 0, 100, 100, "A", "N2"),
        ]
    )
    _, a7 = palety_z_kartonami(cechy_ramek(ramki))
    assert a7["B"]["mieszane"] == 1 and a7["B"]["obalil"]
    assert a7["A"]["mieszane"] == 0 and not a7["A"]["obalil"]


def test_permutacja_wykrywa_roznice_anotatorow_i_nie_wykrywa_jej_bez_roznicy():
    rng = np.random.default_rng(0)
    nagrania = pd.DataFrame({"anotator": ["A"] * 30 + ["B"] * 20, "klatki": 5})
    nagrania["rozne"] = np.where(nagrania["anotator"] == "B", 40, 10) + rng.integers(0, 3, 50)
    nagrania["takie_same"] = rng.integers(8, 13, 50)
    t = permutacja_nagran(nagrania, "rozne", "klatki", n=2000)
    assert t["roznica"] > 5 and t["p"] < 0.01
    assert permutacja_nagran(nagrania, "takie_same", "klatki", n=2000)["p"] > 0.01
    # Gdy A nie ma ani jednego elementu mianownika, różnicy nie da się policzyć.
    nagrania["mian"] = np.where(nagrania["anotator"] == "B", 1, 0)
    assert np.isnan(permutacja_nagran(nagrania, "rozne", "mian", n=100)["p"])


def test_zgodnosc_yolo_coco():
    klatki = pd.DataFrame({"klatka": ["k1", "k2"]})
    coco = pd.DataFrame(
        {
            "klatka": ["k1", "k2"],
            "nr_klasy": [0, 1],
            "x0": [10.0, 10.0],
            "y0": [10.0] * 2,
            "x1": [50.0] * 2,
            "y1": [50.0] * 2,
        }
    )
    yolo = coco.copy()
    yolo.loc[1, "x0"] = 13.0  # 3 px różnicy w drugiej klatce
    wynik = zgodnosc_yolo_coco(klatki, coco, yolo).set_index("klatka")
    assert wynik.loc["k1", "zgodna"] and not wynik.loc["k2", "zgodna"]
