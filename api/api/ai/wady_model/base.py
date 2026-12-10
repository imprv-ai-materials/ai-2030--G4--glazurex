"""Kontrakt modelu wad płytek ze zdjęć stacji wizyjnej.

Od tego kontraktu zależą kontekst `jakosc_bc` i kod stacji na sortowni (`edge/sortownia/`). Każda wersja w `versions/`
go spełnia, a `current.yaml` wskazuje wersję aktywną. Kontrakt ustaliliśmy 2026-12-09 razem z pierwszą wersją
(Wady płytek v1, `versions/v1_transfer`).

Wejście: zdjęcia płytek ze stacji wizyjnej jako tablice numpy (wysokość, szerokość, 3) typu uint8 w RGB, czyli
w postaci, w jakiej daje je `api.adapters.pliki.zdjecia.wczytaj_rgb`. Stacja robi zdjęcia 320 × 320 px
(`ROZMIAR_WEJSCIA`) z kartą szarości 18% w lewym dolnym rogu; zdjęcie innego rozmiaru wersja skaluje do swojego
wejścia. Wersja nie sięga sama do bazy ani do plików: zdjęcia podaje jej kod, który czyta je przez `adapters/`.

Wyjście: `prawdopodobienstwa(zdjecia)` zwraca tablicę (n, len(model.klasy)) z prawdopodobieństwami klas w kolejności
`model.klasy`; każdy wiersz sumuje się do 1. `model.klasy` to `KLASY` (wszystkie wersje do v3 włącznie) albo `KLASY`
z dopisanymi na końcu klasami z `NOWE_KLASY` (protokół nowej klasy, docs/c3_nowa_wada.md); pierwsze len(KLASY) kolumn
zawsze znaczą to samo. `ocen(zdjecia)` zamienia je na listę `Ocena`: klasa o najwyższym p, p każdej klasy
i p wady krytycznej (suma p klas z `KRYTYCZNE`). Próg decyzji (odrzut, klasa II, pojemnik „do decyzji”) nie należy
do modelu, tylko do kontekstu `jakosc_bc`, bo zależy od kosztów, które podaje właściciel (kierownik jakości).

Moduł wersji (`versions/<wersja>/model.py`) ma `NAZWA` (nazwa w `evals/porownanie.md`), `OPIS` (jedno-dwa zdania
do tabel i MLflow) i klasę `Model` dziedziczącą po `ModelWad`. `Model.wczytaj()` zwraca model zapisany przez wersję
w `versions/<wersja>/artefakty/` bez uczenia i sprawdza sumę SHA-256 z `versions/<wersja>/artefakty.json`.

Klasy to `ok` i pięć wad z instrukcji wad (`data/docs/instrukcja_wad_jakosc.md`). Wadę spoza instrukcji wersja bez
nowej klasy przypisze jednej z klas `KLASY`. Nową klasę dodaje protokół z docs/c3_nowa_wada.md: trafia do `NOWE_KLASY`
(nazwa, definicja, stan zatwierdzenia), a wersja, która ją rozpoznaje, dopisuje ją na końcu `klasy` (2026-12-10:
`naklucie_szkliwa`, wersja `v3_al`). Kod, który zna tylko `KLASY`, powinien brać nazwę klasy z `ocen` (`Ocena.klasa`)
albo z `model.klasy`, a nie z numeru kolumny. Nowa klasa nie jest krytyczna (`KRYTYCZNE`), dopóki nie zdecyduje
o tym właściciel instrukcji (kierownik jakości).
"""

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

KLASY: tuple[str, ...] = ("ok", "pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie")
KRYTYCZNE: frozenset[str] = frozenset({"pekniecie", "odprysk"})
# klasa → (definicja, stan zatwierdzenia); protokół: docs/c3_nowa_wada.md
NOWE_KLASY: dict[str, tuple[str, str]] = {
    "naklucie_szkliwa": (
        "nakłucie szkliwa: drobne, okrągłe, ciemne punkty rozsiane po całej powierzchni płytki (linia 3 od zmiany"
        " szkliwa 2026-08-01)",
        "kandydat od 2026-12-10: czeka na zatwierdzenie Grzegorza Lisa (definicja, kategoria, decyzja na sortowni)",
    ),
}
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
    """Model, który dla zdjęcia płytki daje prawdopodobieństwo każdej klasy z `klasy` (`KLASY` i ewentualnie nowe)."""

    klasy: tuple[str, ...] = KLASY

    @abstractmethod
    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray]) -> np.ndarray:
        """Tablica (n, len(self.klasy)): p klas w kolejności `self.klasy` dla każdego zdjęcia RGB uint8."""

    def ocen(self, zdjecia: Sequence[np.ndarray]) -> list[Ocena]:
        p = self.prawdopodobienstwa(zdjecia)
        krytyczne = [i for i, k in enumerate(self.klasy) if k in KRYTYCZNE]
        return [
            Ocena(
                klasa=self.klasy[int(np.argmax(wiersz))],
                prawdopodobienstwa={k: float(v) for k, v in zip(self.klasy, wiersz)},
                p_krytycznej=float(wiersz[krytyczne].sum()),
            )
            for wiersz in p
        ]

    @classmethod
    def wczytaj(cls) -> "ModelWad":
        """Model zapisany przez wersję (artefakty), bez uczenia."""
        raise NotImplementedError(f"{cls.__name__} nie zapisuje artefaktów.")
