"""Zdjęcia płytek ze stacji wizyjnej w `data/obrazy/`, tylko do odczytu.

Zdjęcie wskazuje kolumna `metadane_zdjec.sciezka` (np. `data/obrazy/trening/IMG-000002.jpg`, względem katalogu
głównego repozytorium). Moduł niczego nie zapisuje w `data/` (CLAUDE.md, zasada 1) i nie otwiera plików spoza
`data/obrazy/`.
"""

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image

from api.adapters.db.polaczenie import KATALOG_GLOWNY

# Podkatalogi `data/obrazy/`, w kolejności z data/README.md; nazwa podkatalogu = wartość `metadane_zdjec.zbior`.
ZBIORY = ("trening", "test_A", "test_B", "pula", "test_nowa")


def _katalog_obrazow(katalog_glowny: Path) -> Path:
    return (katalog_glowny / "data" / "obrazy").resolve()


def sciezka_pliku(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> Path:
    """Pełna ścieżka zdjęcia z wartości kolumny `sciezka`; błąd, gdy wskazuje poza `data/obrazy/`."""
    pelna = (katalog_glowny / sciezka).resolve()
    if not pelna.is_relative_to(_katalog_obrazow(katalog_glowny)):
        raise ValueError(f"Ścieżka poza data/obrazy/: {sciezka}")
    return pelna


def pliki_na_dysku(katalog_glowny: Path = KATALOG_GLOWNY) -> list[str]:
    """Wszystkie pliki JPEG w podkatalogach zbiorów, zapisane tak jak kolumna `sciezka` (względem katalogu głównego)."""
    katalog = _katalog_obrazow(katalog_glowny)
    pliki = (p for zbior in ZBIORY for p in (katalog / zbior).glob("*.jpg"))
    return sorted(p.relative_to(katalog_glowny.resolve()).as_posix() for p in pliki)


def opis_pliku(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> dict:
    """Format, wymiary, tryb kolorów i skrót MD5 zawartości pliku (do sprawdzania kompletności i duplikatów)."""
    pelna = sciezka_pliku(sciezka, katalog_glowny)
    md5 = hashlib.md5(pelna.read_bytes()).hexdigest()
    with Image.open(pelna) as obraz:
        return {
            "sciezka": sciezka,
            "format": obraz.format,
            "szerokosc": obraz.size[0],
            "wysokosc": obraz.size[1],
            "tryb": obraz.mode,
            "md5": md5,
        }


def wczytaj_rgb(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> np.ndarray:
    """Zdjęcie jako tablica (wysokość, szerokość, 3) uint8 w RGB."""
    with Image.open(sciezka_pliku(sciezka, katalog_glowny)) as obraz:
        return np.asarray(obraz.convert("RGB"))
