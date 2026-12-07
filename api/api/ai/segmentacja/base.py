"""Kontrakt modelu segmentacji członków Glazurex Club.

Od tego kontraktu zależy kontekst `marketing_bc`. Każda wersja w `versions/` go spełnia, a `current.yaml` wskazuje
wersję aktywną. Kontrakt ustaliliśmy razem z pierwszą wersją (Segmentacja v1, `versions/v1_rfm_surowe`).

Wejście: cechy członków na jeden dzień migawki t0, czyli DataFrame z indeksem `id_czlonka`, np. wiersze tabeli `rfm`
dla jednego t0. Wersja bierze z niego tylko kolumny wymienione w `KOLUMNY`.
Wyjście: numer segmentu (int) dla każdego członka jako Series `segment` z tym samym indeksem.
Wersja nie sięga sama do bazy: cechy podaje jej kod, który czyta bazę przez `adapters/`.
"""

from abc import ABC, abstractmethod

import pandas as pd


class ModelSegmentacji(ABC):
    """Model, który uczy się na cechach członków i przypisuje każdemu z nich segment."""

    KOLUMNY: tuple[str, ...]

    def __init__(self, ziarno: int = 0) -> None:
        self.ziarno = ziarno

    @abstractmethod
    def dopasuj(self, cechy: pd.DataFrame) -> "ModelSegmentacji":
        """Uczy model na cechach członków (indeks `id_czlonka`) i zwraca siebie."""

    @abstractmethod
    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        """Zwraca segment każdego członka: Series[int] o nazwie `segment` z indeksem `id_czlonka`."""
