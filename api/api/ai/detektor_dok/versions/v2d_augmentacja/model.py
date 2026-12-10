"""Liczenie palet v2d (`v2d_augmentacja`): model wersji przez kontrakt `base.Detektor` (wspólny kod w `yolo_v2.py`)."""

from api.ai.detektor_dok.yolo_v2 import DetektorYolo

WERSJA = "v2d_augmentacja"


def wczytaj() -> DetektorYolo:
    return DetektorYolo(WERSJA)
