"""Kontrakt detektora przy doku: palety, kartony, wózki widłowe i osoby na klatce z kamery nad dokiem.

Od tego kontraktu zależą kontekst `doki_bc` i kod przy kamerze nad dokiem (`edge/dok/`). Każda wersja w `versions/`
go spełnia, a `current.yaml` wskazuje wersję aktywną. Kontrakt ustaliłem z pierwszą douczoną wersją (Liczenie palet v2,
docs/c4_detektor_v2.md): wejście to jedna klatka RGB, wyjście to ramki w pikselach tej klatki. Liczenie przejazdów przez
próg bramy (linia licząca z `klipy_metadane`) będzie osobnym krokiem na ramkach z kolejnych klatek klipu.
"""

from dataclasses import dataclass
from typing import Protocol

import numpy as np

# Klasy jak w instrukcji anotacji (data/docs/instrukcja_anotacji_doki_v1.md, v2: docs/c4_anotacje.md), w tej kolejności.
KLASY = ["paleta", "karton", "wozek_widlowy", "osoba"]


@dataclass(frozen=True)
class Ramka:
    """Wykryty obiekt: klasa z `KLASY`, pewność modelu 0-1 i ramka w pikselach obrazu wejściowego."""

    klasa: str
    pewnosc: float
    x0: float
    y0: float
    x1: float
    y1: float


class Detektor(Protocol):
    """Detektor obiektów na klatce z kamery nad dokiem."""

    wersja: str
    klasy: list[str]

    def wykryj(self, obraz_rgb: np.ndarray, prog_pewnosci: float = 0.25) -> list[Ramka]:
        """Ramki obiektów na obrazie (wysokość, szerokość, 3) uint8 w RGB, z pewnością co najmniej `prog_pewnosci`."""
        ...
