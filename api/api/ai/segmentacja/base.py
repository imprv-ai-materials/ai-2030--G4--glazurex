"""Kontrakt modelu segmentacji członków Glazurex Club.

Od tego kontraktu zależy kontekst `marketing_bc`. Każda wersja w `versions/` go spełnia, a `current.yaml` wskazuje
wersję aktywną. Kontrakt ustaliliśmy razem z pierwszą wersją (Segmentacja v1, `versions/v1_rfm_surowe`).

Wejście: cechy członków na jeden dzień migawki t0, czyli DataFrame z indeksem `id_czlonka`, np. wiersze tabeli `rfm`
dla jednego t0. Wersja bierze z niego tylko kolumny wymienione w `KOLUMNY`. Wersja, która odkłada konta techniczne,
potrzebuje też kolumny `konto_techniczne` (bool, członek jest w tabeli `konta_techniczne`).
Wyjście: numer segmentu (int) dla każdego członka jako Series `segment` z tym samym indeksem. Segmenty to liczby od 0.
Członek odłożony poza segmentację (np. konto techniczne) dostaje `SEGMENT_POZA` (-1).
Wersja nie sięga sama do bazy: cechy podaje jej kod, który czyta bazę przez `adapters/`.

Rozszerzenie z 2026-12-08: `wczytaj()` zwraca model zapisany przez wersję (artefakty w `versions/<wersja>/artefakty/`)
bez uczenia. Wersja bez zapisanych artefaktów go nie nadpisuje i rzuca `NotImplementedError`. Przeliczenie miesięczne
w `marketing_bc` używa tylko wersji, które to umieją (`ai/segmentacja/aktywny.py`).

Rozszerzenie z 2026-12-08: `opisy_segmentow()` zwraca dla segmentów tej wersji nazwę i krótki opis z kart
zatwierdzonych przez marketing (`OpisSegmentu`), bez wczytywania modelu. Segment bez zatwierdzonej karty nie ma
wpisu, a wersja bez kart zostawia domyślny pusty słownik. Z tego korzysta `GET /segment/{id_czlonka}` w `main.py`.
"""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass

import pandas as pd

SEGMENT_POZA = -1
KOLUMNA_TECHNICZNA = "konto_techniczne"


@dataclass(frozen=True)
class OpisSegmentu:
    """Segment opisany dla ludzi: nazwa i krótki opis z karty zatwierdzonej przez marketing."""

    segment: int
    nazwa: str
    opis: str


def krotki_opis(opis: str) -> str:
    """Pierwsze zdanie opisu z karty: tekst do pierwszej kropki (albo ! lub ?), po której jest spacja lub koniec."""
    tekst = " ".join(opis.split())
    zdanie = re.match(r"(.+?[.!?])(?:\s|$)", tekst)
    return zdanie.group(1) if zdanie else tekst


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

    @classmethod
    def wczytaj(cls) -> "ModelSegmentacji":
        """Model zapisany przez wersję, gotowy do `przypisz` bez uczenia."""
        raise NotImplementedError(f"{cls.__module__} nie zapisuje modelu, więc nie da się go wczytać bez uczenia.")

    @classmethod
    def opisy_segmentow(cls) -> dict[int, OpisSegmentu]:
        """Numer segmentu -> nazwa i krótki opis z zatwierdzonej karty; bez wczytywania modelu. Domyślnie brak kart."""
        return {}
