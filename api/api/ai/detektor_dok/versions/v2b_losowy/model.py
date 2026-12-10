"""Liczenie palet v2b (`v2b_losowy`): model wersji przez kontrakt `base.Detektor` (wspólny kod w `yolo_v2.py`)."""

from api.ai.detektor_dok.yolo_v2 import DetektorYolo

WERSJA = "v2b_losowy"


def wczytaj() -> DetektorYolo:
    return DetektorYolo(WERSJA)
