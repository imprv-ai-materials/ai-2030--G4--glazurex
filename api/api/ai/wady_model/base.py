"""Kontrakt modelu wad płytek ze zdjęć stacji wizyjnej.

Od tego kontraktu zależą kontekst `jakosc_bc` i kod stacji na sortowni (`edge/sortownia/`). Każda wersja w `versions/`
go spełnia, a `current.yaml` wskazuje wersję aktywną. Kontrakt ustaliliśmy 2026-12-09 razem z pierwszą wersją
(Wady płytek v1, `versions/v1_transfer`).

Wejście: zdjęcia płytek ze stacji wizyjnej jako tablice numpy (wysokość, szerokość, 3) typu uint8 w RGB, czyli
w postaci, w jakiej daje je `api.adapters.pliki.zdjecia.wczytaj_rgb`. Stacja robi zdjęcia 320 × 320 px
(`ROZMIAR_WEJSCIA`) z kartą szarości 18% w lewym dolnym rogu; zdjęcie innego rozmiaru wersja skaluje do swojego
wejścia. Wersja nie sięga sama do bazy ani do plików: zdjęcia podaje jej kod, który czyta je przez `adapters/`.

Wyjście: `prawdopodobienstwa(zdjecia)` zwraca tablicę (n, len(KLASY)) z prawdopodobieństwami klas w kolejności `KLASY`;
każdy wiersz sumuje się do 1. `ocen(zdjecia)` zamienia je na listę `Ocena`: klasa o najwyższym p, p każdej klasy
i p wady krytycznej (suma p klas z `KRYTYCZNE`). Próg decyzji (odrzut, klasa II, pojemnik „do decyzji”) nie należy
do modelu, tylko do kontekstu `jakosc_bc`, bo zależy od kosztów, które podaje właściciel (kierownik jakości).

Moduł wersji (`versions/<wersja>/model.py`) ma `NAZWA` (nazwa w `evals/porownanie.md`), `OPIS` (jedno-dwa zdania
do tabel i MLflow) i klasę `Model` dziedziczącą po `ModelWad`. `Model.wczytaj()` zwraca model zapisany przez wersję
w `versions/<wersja>/artefakty/` bez uczenia i sprawdza sumę SHA-256 z `versions/<wersja>/artefakty.json`.

Klasy to `ok` i pięć wad z instrukcji wad (`data/docs/instrukcja_wad_jakosc.md`). Wady spoza instrukcji (np.
`naklucie_szkliwa` w zbiorze `test_nowa`, docs/c3_zbiory.md) kontrakt nie ma: wersja przypisze takiemu zdjęciu jedną
z klas `KLASY`.
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

KLASY: tuple[str, ...] = ("ok", "pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie")
KRYTYCZNE: frozenset[str] = frozenset({"pekniecie", "odprysk"})
ROZMIAR_WEJSCIA = 320


@dataclass(frozen=True)
class Ocena:
    """Ocena jednego zdjęcia: klasa o najwyższym p, p każdej klasy i p, że płytka ma wadę krytyczną."""

    klasa: str
    prawdopodobienstwa: dict[str, float]
    p_krytycznej: float

    @property
    def krytyczna(self) -> bool:
        return self.klasa in KRYTYCZNE


class ModelWad(ABC):
    """Model, który dla zdjęcia płytki daje prawdopodobieństwo każdej klasy z `KLASY`."""

    @abstractmethod
    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray]) -> np.ndarray:
        """Tablica (n, len(KLASY)): p klas w kolejności `KLASY` dla każdego zdjęcia RGB uint8 (wys., szer., 3)."""

    def ocen(self, zdjecia: Sequence[np.ndarray]) -> list[Ocena]:
        p = self.prawdopodobienstwa(zdjecia)
        krytyczne = [i for i, k in enumerate(KLASY) if k in KRYTYCZNE]
        return [
            Ocena(
                klasa=KLASY[int(np.argmax(wiersz))],
                prawdopodobienstwa={k: float(v) for k, v in zip(KLASY, wiersz)},
                p_krytycznej=float(wiersz[krytyczne].sum()),
            )
            for wiersz in p
        ]

    @classmethod
    def wczytaj(cls) -> "ModelWad":
        """Model zapisany przez wersję (artefakty), bez uczenia."""
        raise NotImplementedError(f"{cls.__name__} nie zapisuje artefaktów.")
