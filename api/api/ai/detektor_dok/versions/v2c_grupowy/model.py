"""Liczenie palet v2c (`v2c_grupowy`): model wersji przez kontrakt `base.Detektor` (wspólny kod w `yolo_v2.py`)."""

from api.ai.detektor_dok.yolo_v2 import DetektorYolo

WERSJA = "v2c_grupowy"


def wczytaj() -> DetektorYolo:
    return DetektorYolo(WERSJA)
