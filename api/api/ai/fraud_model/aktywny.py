"""Aktywna wersja modelu nadużyć z `current.yaml` (kontrakt: `base.py`).

Kontekst `ryzyko_bc` bierze moduł wersji stąd, a nie z konkretnego katalogu w `versions/`, więc awans i wycofanie
wersji to zmiana jednej linii w `current.yaml`. Moduł wersji ładujemy dopiero na żądanie, bo LightGBM i PyTorch nie
mogą liczyć w jednym procesie (`ai/fraud_model/__init__.py`).
"""

import importlib
import re
from pathlib import Path
from types import ModuleType

import yaml

KATALOG = Path(__file__).resolve().parent
SCIEZKA_AKTYWNEJ = KATALOG / "current.yaml"
KATALOG_WERSJI = KATALOG / "versions"


class BrakAktywnegoModelu(RuntimeError):
    """Nie ma aktywnej wersji albo aktywna wersja nie nadaje się do tego użycia."""


def aktywna_wersja(sciezka: Path = SCIEZKA_AKTYWNEJ) -> str:
    """Nazwa katalogu aktywnej wersji z `current.yaml`; błąd, gdy pusta albo nie ma takiego katalogu."""
    wersja = (yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}).get("version")
    if not wersja:
        raise BrakAktywnegoModelu(f"{sciezka}: `version` jest puste, żadna wersja Nadużyć nie jest aktywna.")
    return _sprawdz_katalog(str(wersja))


def _sprawdz_katalog(wersja: str) -> str:
    if not re.fullmatch(r"[a-z0-9_]+", wersja) or not (KATALOG_WERSJI / wersja / "model.py").exists():
        raise BrakAktywnegoModelu(f"Wersji Nadużyć `{wersja}` nie ma w {KATALOG_WERSJI}.")
    return wersja


def modul_wersji(wersja: str | None = None) -> ModuleType:
    """Moduł `versions/<wersja>/model.py` (domyślnie aktywnej wersji) z `NAZWA`, `OPIS` i `priorytety`."""
    wersja = _sprawdz_katalog(wersja) if wersja else aktywna_wersja()
    modul = importlib.import_module(f"api.ai.fraud_model.versions.{wersja}.model")
    if getattr(modul, "NIE_WDRAZAC", False):
        raise BrakAktywnegoModelu(f"Wersja `{wersja}` ma przeciek (NIE_WDRAZAC); decyzje jej nie używają.")
    return modul


def daje_prawdopodobienstwo(modul: ModuleType) -> bool:
    """Czy `priorytet` wersji to skalibrowane prawdopodobieństwo nadużycia (`PRAWDOPODOBIENSTWO = True`, base.py)."""
    return getattr(modul, "PRAWDOPODOBIENSTWO", False) is True
