"""Liczenie palet v4: detektor `v2c_grupowy` w ONNX dla modułu przy doku (raport `docs/c4_edge.md`).

Uruchomienie z katalogu głównego repozytorium (po uczeniu `versions/v2c_grupowy`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v4_onnx.eksport
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v4_onnx.eksport --tensorrt   # tylko z GPU NVIDIA

Eksport robi Ultralytics (`YOLO.export`) z wag `v2c_grupowy/artefakty/best.pt`, bez zmian w sieci:
- wejście 1 × 3 × 384 × 640 (stały rozmiar). Klatka klipu ma 640 × 360, a Ultralytics przy przewidywaniu w PyTorch
  dopełnia ją szarym (114) paskiem do wielokrotności 32, czyli właśnie do 640 × 384. Ten sam rozmiar w ONNX daje więc
  tę samą sieć na tych samych pikselach i o 40% mniej pikseli niż kwadrat 640 × 640;
- głowica jeden do wielu, jak przy `predict` z NMS (`nms` nie jest `False`), wyjście 1 × 8 × 5040 (4 współrzędne
  środka i rozmiaru ramki + 4 klasy na każdą kotwicę). NMS (IoU 0,5, z uwzględnieniem klasy, najwyżej 300 ramek, jak
  w Ultralytics) liczy `model.py` w numpy, poza ONNX;
- bez `onnxslim` (`simplify=False`): Ultralytics doinstalowałby go poza Poetry, a ONNX Runtime i tak upraszcza graf
  przy wczytaniu (pełna optymalizacja grafu w `model.py`);
- fp32, bez kwantyzacji: int8 nie jest potrzebny, jeśli fp32 nadąża (docs/c4_edge.md), a przy modelu wad int8 popsuł
  wynik (docs/c3_edge.md).

TensorRT FP16 (`--tensorrt`): ten sam rozmiar wejścia, `format="engine"`, `half=True`, na GPU 0. Wymaga karty NVIDIA,
CUDA i pakietu `tensorrt`; na komputerze zespołu (Apple M4) tej ścieżki nie uruchomiono (docs/c4_edge.md).

Artefakty: `artefakty/model.onnx` (poza gitem), opis z sumą SHA-256 w `artefakty.json` (w gicie).
"""

import argparse
import json
import platform
import shutil

import onnx

from api.ai.detektor_dok import yolo_v2
from api.ai.detektor_dok.base import KLASY
from api.ai.detektor_dok.versions.v4_onnx.model import (
    IOU_NMS,
    KATALOG_ARTEFAKTOW,
    MAKS_RAMEK,
    ROZMIAR_WEJSCIA,
    SCIEZKA_MODELU,
    WERSJA,
)

ZRODLO = "v2c_grupowy"
OPIS = KATALOG_ARTEFAKTOW.parent / "artefakty.json"


def eksport_onnx() -> dict:
    zrodlo = yolo_v2.sciezka_modelu(ZRODLO)
    model = yolo_v2.YOLO(str(zrodlo))
    plik = model.export(
        format="onnx",
        imgsz=list(ROZMIAR_WEJSCIA),
        dynamic=False,
        simplify=False,
        half=False,
        batch=1,
        device="cpu",
    )
    KATALOG_ARTEFAKTOW.mkdir(parents=True, exist_ok=True)
    shutil.move(plik, SCIEZKA_MODELU)
    graf = onnx.load(str(SCIEZKA_MODELU))
    ksztalt = lambda t: [d.dim_value for d in t.type.tensor_type.shape.dim]  # noqa: E731
    opis = {
        "wersja": WERSJA,
        "nazwa": "Liczenie palet v4, detektor v2c w ONNX",
        "opis": "v2c_grupowy (YOLO26n, ziarno 0) wyeksportowany do ONNX przez Ultralytics bez zmian w sieci; "
        "przygotowanie klatki (dopełnienie do 640 × 384, /255) i NMS w numpy, poza ONNX",
        "klasy": KLASY,
        "zrodlo": {
            "wersja": ZRODLO,
            "plik": str(zrodlo.relative_to(yolo_v2.KATALOG_GLOWNY)),
            "sha256": yolo_v2.sha256(zrodlo),
        },
        "wejscie": {"nazwa": graf.graph.input[0].name, "ksztalt": ksztalt(graf.graph.input[0])},
        "wyjscie": {"nazwa": graf.graph.output[0].name, "ksztalt": ksztalt(graf.graph.output[0])},
        "nms": {"iou": IOU_NMS, "maks_ramek": MAKS_RAMEK, "z_klasa": True, "gdzie": "model.py, numpy"},
        "eksport": {
            "narzedzie": f"Ultralytics {yolo_v2.ultralytics.__version__}, YOLO.export(format='onnx')",
            "ustawienia": {"imgsz": list(ROZMIAR_WEJSCIA), "dynamic": False, "simplify": False, "half": False},
            "opset": [{"domena": o.domain or "ai.onnx", "wersja": o.version} for o in graf.opset_import],
        },
        "biblioteki": {
            "ultralytics": yolo_v2.ultralytics.__version__,
            "torch": yolo_v2.torch.__version__,
            "onnx": onnx.__version__,
            "python": platform.python_version(),
            "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        },
        "pliki": {SCIEZKA_MODELU.name: yolo_v2.sha256(SCIEZKA_MODELU)},
        "rozmiar_bajtow": {SCIEZKA_MODELU.name: SCIEZKA_MODELU.stat().st_size},
    }
    OPIS.write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return opis


def eksport_tensorrt() -> str:
    """TensorRT FP16 na GPU NVIDIA; plik `artefakty/model_fp16.engine` (nieuruchomione na komputerze zespołu)."""
    if not yolo_v2.torch.cuda.is_available():
        raise RuntimeError("Eksport TensorRT wymaga GPU NVIDIA z CUDA; tu jej nie ma (docs/c4_edge.md)")
    model = yolo_v2.YOLO(str(yolo_v2.sciezka_modelu(ZRODLO)))
    plik = model.export(format="engine", imgsz=list(ROZMIAR_WEJSCIA), half=True, dynamic=False, batch=1, device=0)
    cel = KATALOG_ARTEFAKTOW / "model_fp16.engine"
    shutil.move(plik, cel)
    return str(cel)


def main() -> None:
    parser = argparse.ArgumentParser(description="Eksport detektora v2c do ONNX (i TensorRT FP16 z GPU NVIDIA).")
    parser.add_argument("--tensorrt", action="store_true", help="TensorRT FP16 zamiast ONNX (GPU NVIDIA)")
    args = parser.parse_args()
    if args.tensorrt:
        print(eksport_tensorrt())
    else:
        print(json.dumps(eksport_onnx(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
