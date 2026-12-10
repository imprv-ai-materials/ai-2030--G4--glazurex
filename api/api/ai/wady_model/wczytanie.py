"""Wczytanie zapisanego modelu wad dowolnej wersji, przebiegu uczenia (ziarno) i rundy douczania, przez kontrakt.

Kontekst `jakosc_bc` (pętla active learningu) potrzebuje modelu wskazanej wersji, a nie aktywnej z `current.yaml`, bo
ocenia pulę modelem z poprzedniej rundy. Ta funkcja zwraca go jako `ModelWad` z `base.py`, więc kontekst nie zależy od
kodu wersji. Układ artefaktów jak w `evals/porownanie.py`: ziarno 0 w `versions/<wersja>/artefakty/` z opisem
`versions/<wersja>/artefakty.json`, ziarno n w `artefakty/ziarno_<n>/`; runda r douczania (wersje v3) w podkatalogu
`runda_<r>/` z własnym `artefakty.json`.
"""

import importlib
from pathlib import Path

import torch

from api.ai.wady_model.base import ModelWad


def katalog_artefaktow(wersja: str, ziarno: int = 0, runda: int | None = None) -> tuple[Path, Path]:
    """Katalog modelu i ścieżka jego `artefakty.json`."""
    modul = importlib.import_module(f"api.ai.wady_model.versions.{wersja}.model")
    katalog = modul.KATALOG_ARTEFAKTOW if ziarno == 0 else modul.KATALOG_ARTEFAKTOW / f"ziarno_{ziarno}"
    if runda is not None:
        katalog = katalog / f"runda_{runda}"
        return katalog, katalog / "artefakty.json"
    return katalog, (modul.KATALOG / "artefakty.json" if ziarno == 0 else katalog / "artefakty.json")


def wczytaj(wersja: str, ziarno: int = 0, runda: int | None = None, urzadzenie: torch.device | None = None) -> ModelWad:
    modul = importlib.import_module(f"api.ai.wady_model.versions.{wersja}.model")
    katalog, opis = katalog_artefaktow(wersja, ziarno, runda)
    return modul.Model.wczytaj(katalog, opis, urzadzenie)
