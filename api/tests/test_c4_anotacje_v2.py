"""Ramki według instrukcji v2 (docs/c4_anotacje_v2.md): reguła kartonu na palecie, zbiór YOLO, dostęp do testu."""

import json

import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import yaml

from api.adapters.pliki import wideo
from api.ai.detektor_dok import anotacje_v2 as v2
from api.ai.detektor_dok.evals.c4_anotacje_v2 import _etykieta_ultralytics


def test_ramka_z_wiersza_w_pikselach():
    klasa, ramka = v2.ramka_z_wiersza("1 0.5 0.5 0.25 0.5")
    assert klasa == 1
    assert ramka.tolist() == [480.0, 180.0, 800.0, 540.0]


def test_karton_wystajacy_kilka_pikseli_jest_na_palecie():
    paleta = [100, 100, 300, 400]
    klasy = np.array([v2.PALETA, v2.KARTON, v2.KARTON, v2.KARTON, 3])
    ramki = np.array(
        [
            paleta,
            [110, 110, 200, 200],  # w całości na palecie
            [250, 300, 305, 405],  # wystaje o 5 px w prawo i w dół, ponad 90% pola w palecie
            [290, 120, 380, 200],  # styka się z paletą, ok. 11% pola w palecie: luźny
            [500, 100, 600, 400],  # osoba: bez oceny
        ],
        dtype=float,
    )
    c = v2.kartony_na_paletach(klasy, ramki)
    assert c["na_palecie"].tolist() == [False, True, True, False, False]
    assert c.loc[1, "wysuniecie_px"] == 0.0
    assert c.loc[2, "wysuniecie_px"] == pytest.approx(5.0)
    assert 0 < c.loc[3, "udzial_w_palecie"] < v2.PROG_NA_PALECIE
    assert np.isnan(c.loc[4, "udzial_w_palecie"]) and np.isnan(c.loc[0, "udzial_w_palecie"])


def test_karton_bez_palety_na_klatce_jest_luzny():
    c = v2.kartony_na_paletach(np.array([v2.KARTON]), np.array([[10, 10, 50, 50]], dtype=float))
    assert c.loc[0, "udzial_w_palecie"] == 0.0 and not c.loc[0, "na_palecie"]


def test_wynik_tylko_w_data_work(tmp_path):
    with pytest.raises(ValueError):
        v2._czysc_katalog(tmp_path / "gdzies")
    with pytest.raises(ValueError):
        v2._czysc_katalog(v2.KATALOG_GLOWNY / "data" / "wideo")


def test_dataset_yaml_bez_path_i_z_klasami_instrukcji():
    import pandas as pd

    klatki = pd.DataFrame(
        {
            "klatka": ["KA-001_f1.jpg", "KA-002_f1.jpg", "KA-003_f1.jpg"],
            "nagranie": ["KA-001", "KA-002", "KA-003"],
            "podzial": ["trening", "walidacja", "test"],
        }
    )
    konfiguracja = yaml.safe_load(v2.tekst_yaml(klatki))
    assert "path" not in konfiguracja
    assert konfiguracja["train"] == "images/trening" and konfiguracja["val"] == "images/walidacja"
    assert konfiguracja["test"] == "images/test"
    assert konfiguracja["names"] == {0: "paleta", 1: "karton", 2: "wozek_widlowy", 3: "osoba"}


def test_regula_ultralytics_dla_dowiazania():
    zdjecie = "/repo/data_work/labels_v2/images/trening/KA-001_f0035.jpg"
    assert _etykieta_ultralytics(zdjecie) == "/repo/data_work/labels_v2/labels/trening/KA-001_f0035.txt"


@pytest.fixture
def katalog(tmp_path):
    w = tmp_path / "data" / "wideo" / "klatki_anotacja"
    (w / "labels_zespol").mkdir(parents=True)
    pq.write_table(
        pa.table({"id_klipu": ["KA-001", "KA-003"], "podzial": ["trening", "test"]}), w / "podzial_grupowy.parquet"
    )
    coco = {
        "images": [
            {"id": 1, "file_name": "KA-001_f0001.jpg", "id_klipu": "KA-001", "anotator": "A"},
            {"id": 3, "file_name": "KA-003_f0001.jpg", "id_klipu": "KA-003", "anotator": "B"},
        ],
        "annotations": [{"id": i, "image_id": i, "category_id": 0, "bbox": [0, 0, 10, 10]} for i in [1, 3]],
        "categories": [{"id": 0, "name": "paleta"}],
    }
    (w / "labels_zespol" / "zespol_coco.json").write_text(json.dumps(coco))
    return tmp_path


def test_czesc_testowa_tylko_jawnie_do_przeniesienia(katalog):
    with pytest.raises(ValueError):
        wideo.coco_zespolu(("trening", "test"), katalog_glowny=katalog)
    coco = wideo.coco_zespolu(("trening", "test"), katalog_glowny=katalog, przenosze_test_do_nowej_instrukcji=True)
    assert [o["podzial"] for o in coco["images"]] == ["trening", "test"]
    assert [a["image_id"] for a in coco["annotations"]] == [1, 3]
