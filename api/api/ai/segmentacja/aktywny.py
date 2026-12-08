"""Wersje segmentacji przez kontrakt `base.py`: aktywna wersja z `current.yaml`, jej zapisany model i opisy segmentów.

Kontekst `marketing_bc` bierze model i opisy stąd, a nie z konkretnej wersji, więc awans albo wycofanie wersji to
zmiana jednej linii w `current.yaml`. Przeliczenie działa tylko na wersji z zapisanymi artefaktami (`Model.wczytaj()`).
Opisy segmentów (`Model.opisy_segmentow()`) nie wczytują modelu; czytamy je raz na wersję i trzymamy w pamięci
procesu, więc nowe karty widać po restarcie API.
"""

import functools
import importlib
import re
from pathlib import Path

import yaml

from api.ai.segmentacja.base import ModelSegmentacji, OpisSegmentu

KATALOG = Path(__file__).resolve().parent
SCIEZKA_AKTYWNEJ = KATALOG / "current.yaml"
KATALOG_WERSJI = KATALOG / "versions"


class BrakAktywnegoModelu(RuntimeError):
    """Nie ma aktywnej wersji albo aktywna wersja nie ma zapisanego modelu."""


def _klasa_wersji(wersja: str) -> type[ModelSegmentacji]:
    """Klasa `Model` wersji z `versions/`; nazwa musi być nazwą katalogu wersji."""
    if not re.fullmatch(r"[a-z0-9_]+", str(wersja)) or not (KATALOG_WERSJI / str(wersja) / "__init__.py").exists():
        raise BrakAktywnegoModelu(f"Wersji segmentacji `{wersja}` nie ma w {KATALOG_WERSJI}.")
    return importlib.import_module(f"api.ai.segmentacja.versions.{wersja}").Model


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
    try:
        return wersja, _klasa_wersji(wersja).wczytaj()
    except NotImplementedError as blad:
        raise BrakAktywnegoModelu(
            f"Aktywna wersja `{wersja}` nie ma zapisanego modelu; przeliczenie bez uczenia jej nie użyje."
        ) from blad


@functools.lru_cache(maxsize=None)
def _opisy(wersja: str) -> tuple[OpisSegmentu, ...]:
    return tuple(_klasa_wersji(wersja).opisy_segmentow().values())


def opisy_segmentow(wersja: str) -> dict[int, OpisSegmentu]:
    """Numer segmentu -> nazwa i krótki opis z zatwierdzonej karty dla wersji `wersja` (bez wczytywania modelu)."""
    return {o.segment: o for o in _opisy(wersja)}
