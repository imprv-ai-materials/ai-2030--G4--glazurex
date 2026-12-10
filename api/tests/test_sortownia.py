"""Stacja na sortowni (`edge/sortownia/`) i Grad-CAM z ONNX (`versions/v4_onnx/model.py`) na małym modelu ONNX
zbudowanym w teście, bez data/ i bez artefaktów modelu."""

import base64
import hashlib
import io
import json

import numpy as np
import pytest
from fastapi.testclient import TestClient
from onnx import TensorProto, helper, numpy_helper
from PIL import Image

from api.ai.wady_model.versions.v4_onnx import model as v4
from edge.sortownia import inspekcja
from edge.sortownia.aplikacja import utworz_aplikacje
from edge.sortownia.ustawienia import Ustawienia

KANALY = 8


def maly_model(katalog, zrodlo=("v3_al", 0), wyjscie_z_relu=False):
    """EfficientNet w miniaturze: splot 32 × 32 / 32 → SiLU → ReduceMean → Reshape → Gemm (7 klas), w pliku ONNX."""
    rng = np.random.default_rng(0)
    w = {
        "w1": rng.normal(0, 0.02, (KANALY, 3, 32, 32)).astype(np.float32),
        "b1": np.zeros(KANALY, np.float32),
        "osie": np.array([2, 3], np.int64),
        "ksztalt": np.array([1, KANALY], np.int64),
        "w2": rng.normal(0, 1, (7, KANALY)).astype(np.float32),
        "b2": np.array([2.0, 0, 0, 0, 0, 0, 0], np.float32),
    }
    wezly = [
        helper.make_node("Conv", ["wejscie", "w1", "b1"], ["c"], kernel_shape=[32, 32], strides=[32, 32]),
        helper.make_node("Sigmoid", ["c"], ["s"]),
        helper.make_node("Mul", ["c", "s"], ["silu"]),
        helper.make_node("ReduceMean", ["silu", "osie"], ["m"], keepdims=1),
        helper.make_node("Reshape", ["m", "ksztalt"], ["v"]),
        helper.make_node("Gemm", ["v", "w2", "b2"], ["g"], transB=1),
        helper.make_node("Relu" if wyjscie_z_relu else "Identity", ["g"], ["logity"]),
    ]
    if not wyjscie_z_relu:  # Gemm bezpośrednio na wyjściu, jak w eksporcie v4_onnx
        wezly = wezly[:-2] + [helper.make_node("Gemm", ["v", "w2", "b2"], ["logity"], transB=1)]
    graf = helper.make_graph(
        wezly,
        "maly",
        [helper.make_tensor_value_info("wejscie", TensorProto.FLOAT, [1, 3, 320, 320])],
        [helper.make_tensor_value_info("logity", TensorProto.FLOAT, [1, 7])],
        [numpy_helper.from_array(v, k) for k, v in w.items()],
    )
    proto = helper.make_model(graf, opset_imports=[helper.make_opsetid("", 18)])
    proto.ir_version = 9
    plik = katalog / v4.PLIKI["fp32"]
    plik.write_bytes(proto.SerializeToString())
    opis = {
        "zrodlo": {"wersja": zrodlo[0], "ziarno": zrodlo[1]},
        "pliki": {plik.name: {"sha256": hashlib.sha256(plik.read_bytes()).hexdigest()}},
    }
    (katalog / "artefakty.json").write_text(json.dumps(opis), encoding="utf-8")
    return w


def zdjecie(ziarno=1, format_="JPEG") -> bytes:
    obraz = np.random.default_rng(ziarno).integers(0, 256, size=(320, 320, 3), dtype=np.uint8)
    bufor = io.BytesIO()
    Image.fromarray(obraz).save(bufor, format=format_)
    return bufor.getvalue()


def zalozenia(sciezka, prog, model="v3_al, ziarno 0 (test)"):
    sciezka.write_text(
        f"prog_kontrolera:\n  prog_p_ok:\n    wartosc: {prog}\n    model: {model}\n    zatwierdzil: null\n"
        "    stan: test\n",
        encoding="utf-8",
    )
    return sciezka


@pytest.fixture
def artefakty(tmp_path):
    katalog = tmp_path / "artefakty"
    katalog.mkdir()
    return katalog, maly_model(katalog)


def ustawienia(tmp_path, katalog, prog, **kw):
    return Ustawienia(
        stacja="test",
        katalog_danych=tmp_path / "dane",
        katalog_artefaktow=katalog,
        zalozenia=zalozenia(tmp_path / "zalozenia.yaml", prog, **kw.pop("yaml", {})),
        watki=1,
        **kw,
    )


# ---- Grad-CAM z ONNX --------------------------------------------------------------------------------------------


def test_gradcam_z_mapy_cech_i_wag_klasyfikatora(artefakty):
    katalog, w = artefakty
    opis = katalog / "artefakty.json"
    zwykly = v4.Model.wczytaj(katalog, opis, watki=1)
    z_mapa = v4.Model.wczytaj(katalog, opis, watki=1, z_gradcam=True)
    assert z_mapa.glowica.tensor_cech == "silu" and z_mapa.glowica.wagi.shape == (7, KANALY)
    obraz = np.asarray(Image.open(io.BytesIO(zdjecie())).convert("RGB"))
    p, cechy = z_mapa.ocen_z_cechami(obraz)
    assert cechy.shape == (KANALY, 10, 10) and p.sum() == pytest.approx(1, abs=1e-6)
    assert np.allclose(p, zwykly.prawdopodobienstwa([obraz])[0], atol=1e-6)
    oczekiwana = np.maximum(np.tensordot(w["w2"][3] / 100, cechy, axes=1), 0)
    oczekiwana = (oczekiwana - oczekiwana.min()) / (oczekiwana - oczekiwana.min()).max()
    assert np.allclose(z_mapa.gradcam(cechy, v4.KLASY_WERSJI[3]), oczekiwana, atol=1e-5)


def test_gradcam_wymaga_klasyfikatora_liniowego_na_wyjsciu(tmp_path):
    maly_model(tmp_path, wyjscie_z_relu=True)
    with pytest.raises(ValueError, match="Gemm"):
        v4.Model.wczytaj(tmp_path, tmp_path / "artefakty.json", watki=1, z_gradcam=True)


def test_nakladka_to_png_w_rozmiarze_zdjecia():
    obraz = np.zeros((320, 320, 3), dtype=np.uint8)
    png = inspekcja.nakladka_png(obraz, np.eye(10, dtype=np.float32))
    assert Image.open(io.BytesIO(png)).size == (320, 320)
    assert np.allclose(inspekcja.barwy_jet(np.array([0.0, 1.0])), [[0, 0, 0.5], [0.5, 0, 0]])


# ---- serwis ------------------------------------------------------------------------------------------------------


def test_do_kontrolera_z_gradcam_i_zapisem_zdjecia(tmp_path, artefakty):
    with TestClient(utworz_aplikacje(ustawienia(tmp_path, artefakty[0], prog=0.99))) as klient:
        tresc = zdjecie()
        r = klient.post("/inspect?id_zdjecia=IMG-1&linia=3", content=tresc, headers={"Content-Type": "image/jpeg"})
        assert r.status_code == 200 and float(r.headers["X-Czas-Ms"]) > 0
        w = r.json()
        assert w["decyzja"] == "do_kontrolera" and w["p_ok"] < 0.99 and w["prog_zatwierdzony"] is False
        assert w["pewnosc"] == max(w["prawdopodobienstwa"].values()) and w["linia"] == 3
        assert w["gradcam"]["klasa"] != "ok"
        assert Image.open(io.BytesIO(base64.b64decode(w["gradcam"]["png_base64"]))).format == "PNG"
        zdrowie = klient.get("/health").json()
        assert zdrowie["do_kontrolera"] == 1 and zdrowie["oczekujace_na_serwer"] == 1
        oczekujace = klient.get("/sync/oczekujace").json()
        assert [o["id"] for o in oczekujace] == [w["id"]] and oczekujace[0]["plik_zdjecia"].endswith(".jpg")
        assert klient.get(f"/sync/plik/{w['id']}/zdjecie").content == tresc
        assert klient.get(f"/sync/plik/{w['id']}/gradcam").content[:4] == b"\x89PNG"
        assert klient.post("/sync/potwierdz", json={"id": [w["id"]]}).json() == {"potwierdzone": 1}
        assert klient.post("/sync/potwierdz", json={"id": [w["id"]]}).json() == {"potwierdzone": 0}
        assert klient.get("/sync/oczekujace").json() == []


def test_przepusc_bez_gradcam_i_bez_zdjecia(tmp_path, artefakty):
    with TestClient(utworz_aplikacje(ustawienia(tmp_path, artefakty[0], prog=0.01))) as klient:
        w = klient.post("/inspect", content=zdjecie(format_="PNG"), headers={"Content-Type": "image/png"}).json()
        assert w["decyzja"] == "przepusc" and w["gradcam"] is None
        o = klient.get("/sync/oczekujace").json()
        assert len(o) == 1 and o[0]["plik_zdjecia"] is None
        assert klient.get(f"/sync/plik/{w['id']}/zdjecie").status_code == 404


def test_zla_tresc_i_pusta_tresc(tmp_path, artefakty):
    with TestClient(utworz_aplikacje(ustawienia(tmp_path, artefakty[0], prog=0.5))) as klient:
        assert klient.post("/inspect", content=b"to nie jest zdjecie").status_code == 415
        assert klient.post("/inspect", content=b"").status_code == 400


def test_token_chroni_synchronizacje(tmp_path, artefakty):
    with TestClient(utworz_aplikacje(ustawienia(tmp_path, artefakty[0], prog=0.5, token="tajny"))) as klient:
        assert klient.get("/sync/oczekujace").status_code == 401
        assert klient.get("/sync/oczekujace", headers={"X-Token": "tajny"}).status_code == 200
        assert klient.post("/inspect", content=zdjecie(), headers={"Content-Type": "image/jpeg"}).status_code == 200


def test_prog_innego_modelu_zatrzymuje_start(tmp_path, artefakty):
    u = ustawienia(tmp_path, artefakty[0], prog=0.5, yaml={"model": "v2_augmentacja, ziarno 0"})
    with pytest.raises(ValueError, match="Próg"):
        with TestClient(utworz_aplikacje(u)):
            pass
