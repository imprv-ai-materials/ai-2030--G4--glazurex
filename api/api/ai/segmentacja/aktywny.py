"""Aktywna wersja segmentacji z `current.yaml` i jej zapisany model (bez uczenia).

Kontekst `marketing_bc` bierze model stąd, a nie z konkretnej wersji, więc awans albo wycofanie wersji to zmiana
jednej linii w `current.yaml`. Działa tylko wersja z zapisanymi artefaktami (`Model.wczytaj()` z kontraktu `base.py`).
"""

import importlib
from pathlib import Path

import yaml

from api.ai.segmentacja.base import ModelSegmentacji

KATALOG = Path(__file__).resolve().parent
SCIEZKA_AKTYWNEJ = KATALOG / "current.yaml"
KATALOG_WERSJI = KATALOG / "versions"


class BrakAktywnegoModelu(RuntimeError):
    """Nie ma aktywnej wersji albo aktywna wersja nie ma zapisanego modelu."""


def aktywna_wersja(sciezka: Path = SCIEZKA_AKTYWNEJ) -> str:
    wersja = (yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}).get("version")
    if not wersja:
        raise BrakAktywnegoModelu(f"{sciezka}: `version` jest puste, żadna wersja segmentacji nie jest aktywna.")
    if not (KATALOG_WERSJI / str(wersja) / "__init__.py").exists():
        raise BrakAktywnegoModelu(f"{sciezka}: wersji `{wersja}` nie ma w {KATALOG_WERSJI}.")
    return str(wersja)


def wczytaj_aktywny(sciezka: Path = SCIEZKA_AKTYWNEJ) -> tuple[str, ModelSegmentacji]:
    """Nazwa aktywnej wersji i jej zapisany model. Nigdy nie uczy modelu od nowa."""
    wersja = aktywna_wersja(sciezka)
    model_cls = importlib.import_module(f"api.ai.segmentacja.versions.{wersja}").Model
    try:
        return wersja, model_cls.wczytaj()
    except NotImplementedError as blad:
        raise BrakAktywnegoModelu(
            f"Aktywna wersja `{wersja}` nie ma zapisanego modelu; przeliczenie bez uczenia jej nie użyje."
        ) from blad
