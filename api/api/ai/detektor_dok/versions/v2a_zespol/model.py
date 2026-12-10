"""Liczenie palet v2a (`v2a_zespol`): model wersji przez kontrakt `base.Detektor` (wspólny kod w `yolo_v2.py`)."""

from api.ai.detektor_dok.yolo_v2 import DetektorYolo

WERSJA = "v2a_zespol"


def wczytaj() -> DetektorYolo:
    return DetektorYolo(WERSJA)
