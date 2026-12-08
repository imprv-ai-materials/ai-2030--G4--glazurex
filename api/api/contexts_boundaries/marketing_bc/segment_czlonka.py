"""Segment jednego członka Club z ostatniego przeliczenia, z nazwą i krótkim opisem z zatwierdzonej karty.

Ostatnie przeliczenie to najpóźniejszy dzień t0 w `segmenty_historia` (zapisuje go `przeliczenie_miesieczne.py`).
Numer segmentu jest w wersji modelu, która go przypisała (kolumna `wersja_modelu`). Nazwę i opis daje kontrakt
segmentacji (`ModelSegmentacji.opisy_segmentow`, przez `ai/segmentacja/aktywny.py`), więc ten kod nie zależy od
konkretnej wersji. Bazę czytamy tylko do odczytu.

Statusy:
- `przypisany`: członek ma segment. Nazwę i opis ma tylko segment z zatwierdzoną kartą.
- `szum`: członek ma dane zakupowe, ale model nie przypisał go do żadnego segmentu (segment −1).
- `nieaktywny`: członek nie ma danych do segmentacji na t0, bo nic nie kupił w 24 miesiącach przed t0.
- `konto_techniczne`: kasa salonu z tabeli `konta_techniczne`, a nie klient; poza segmentacją.
Numer, którego nie ma w `club_czlonkowie`, daje `NieznanyCzlonek`. Brak bazy, brak przeliczenia albo baza zajęta
przez zapis (DuckDB nie pozwala czytać, gdy inny proces pisze) dają `SegmentyNiedostepne`.
"""

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Callable, Mapping, TypeVar

import duckdb

from api.adapters.db.polaczenie import SCIEZKA_BAZY, polacz
from api.ai.segmentacja.aktywny import opisy_segmentow
from api.ai.segmentacja.base import SEGMENT_POZA, OpisSegmentu

PRZYPISANY, SZUM, NIEAKTYWNY, KONTO_TECHNICZNE = "przypisany", "szum", "nieaktywny", "konto_techniczne"
PONOW_PO_S = 60
T = TypeVar("T")


class NieznanyCzlonek(LookupError):
    """Numeru nie ma w `club_czlonkowie`."""


class SegmentyNiedostepne(RuntimeError):
    """Segmentów nie da się teraz odczytać; `ponow_po` (sekundy), gdy warto spróbować za chwilę."""

    def __init__(self, komunikat: str, ponow_po: int | None = None) -> None:
        super().__init__(komunikat)
        self.ponow_po = ponow_po


@dataclass(frozen=True)
class SegmentCzlonka:
    id_czlonka: str
    status: str
    segment: str | None
    nazwa: str | None
    opis: str | None
    karta_zatwierdzona: bool
    stan_na: date
    data_przypisania: datetime | None
    wersja_modelu: str | None
    status_w_club: str | None
    komunikat: str


@dataclass(frozen=True)
class ZrodloSegmentow:
    """Skąd czytamy: baza i opisy segmentów według wersji (testy podają własne)."""

    baza: Path = SCIEZKA_BAZY
    opisy: Callable[[str], Mapping[int, OpisSegmentu]] = opisy_segmentow

    def czlonek(self, id_czlonka: str) -> SegmentCzlonka:
        return segment_czlonka(id_czlonka, self.baza, self.opisy)


def czytaj(baza: Path, odczyt: Callable[[duckdb.DuckDBPyConnection], T]) -> T:
    """Odczyt z bazy tylko do odczytu; brak bazy i blokadę zapisu zamienia na `SegmentyNiedostepne`."""
    try:
        con = polacz(baza)
    except FileNotFoundError as blad:
        raise SegmentyNiedostepne("Brak bazy glazurex.duckdb, więc nie ma też segmentów.") from blad
    except duckdb.Error as blad:
        raise SegmentyNiedostepne(
            "Baza jest zajęta zapisem (np. trwa przeliczenie segmentów). Spróbuj za chwilę.", ponow_po=PONOW_PO_S
        ) from blad
    try:
        return odczyt(con)
    except duckdb.Error as blad:
        raise SegmentyNiedostepne("Nie udało się odczytać segmentów z bazy. Spróbuj za chwilę.", PONOW_PO_S) from blad
    finally:
        con.close()


def _tabela_istnieje(con, tabela: str) -> bool:
    zapytanie = "SELECT count(*) FROM information_schema.tables WHERE table_name = $t"
    return bool(con.execute(zapytanie, {"t": tabela}).fetchone()[0])


def _odczytaj(con, id_czlonka: str) -> dict:
    if not _tabela_istnieje(con, "segmenty_historia"):
        raise SegmentyNiedostepne("Segmenty nie zostały jeszcze przeliczone (brak tabeli segmenty_historia).")
    t0 = con.execute("SELECT max(t0) FROM segmenty_historia").fetchone()[0]
    if t0 is None:
        raise SegmentyNiedostepne("Segmenty nie zostały jeszcze przeliczone (segmenty_historia jest pusta).")
    wiersz = con.execute(
        "SELECT segment, wersja_modelu, przeliczono FROM segmenty_historia WHERE t0 = $t0 AND id_czlonka = $id",
        {"t0": t0, "id": id_czlonka},
    ).fetchone()
    status = con.execute("SELECT status FROM club_czlonkowie WHERE id_czlonka = $id", {"id": id_czlonka}).fetchone()
    techniczne = _tabela_istnieje(con, "konta_techniczne") and bool(
        con.execute("SELECT count(*) FROM konta_techniczne WHERE id_czlonka = $id", {"id": id_czlonka}).fetchone()[0]
    )
    return {"t0": t0, "wiersz": wiersz, "status_w_club": status[0] if status else None, "techniczne": techniczne}


def segment_czlonka(
    id_czlonka: str,
    baza: Path = SCIEZKA_BAZY,
    opisy: Callable[[str], Mapping[int, OpisSegmentu]] = opisy_segmentow,
) -> SegmentCzlonka:
    dane = czytaj(baza, lambda con: _odczytaj(con, id_czlonka))

    t0, wiersz, status_w_club = dane["t0"], dane["wiersz"], dane["status_w_club"]
    if wiersz is None and status_w_club is None:
        raise NieznanyCzlonek(f"Nie ma członka Glazurex Club o numerze {id_czlonka}.")
    wspolne = {"id_czlonka": id_czlonka, "stan_na": t0, "status_w_club": status_w_club}
    dopisek = (
        f" Konto w Club ma status „{status_w_club}” (stan w dniu eksportu danych)."
        if status_w_club not in (None, "aktywny")
        else ""
    )

    if wiersz is None:
        status = KONTO_TECHNICZNE if dane["techniczne"] else NIEAKTYWNY
        komunikat = (
            "To konto techniczne (kasa salonu), a nie klient, więc nie ma segmentu."
            if dane["techniczne"]
            else f"Członek nie ma segmentu na {t0}: nic nie kupił w 24 miesiącach przed tym dniem, więc nie ma danych "
            "do segmentacji."
        )
        return SegmentCzlonka(
            status=status,
            segment=None,
            nazwa=None,
            opis=None,
            karta_zatwierdzona=False,
            data_przypisania=None,
            wersja_modelu=None,
            komunikat=komunikat + dopisek,
            **wspolne,
        )

    numer, wersja, przeliczono = int(wiersz[0]), str(wiersz[1]), wiersz[2]
    if numer == SEGMENT_POZA:
        return SegmentCzlonka(
            status=SZUM,
            segment=None,
            nazwa=None,
            opis=None,
            karta_zatwierdzona=False,
            data_przypisania=przeliczono,
            wersja_modelu=wersja,
            komunikat=f"Członek nie ma segmentu: w przeliczeniu na {t0} jego zakupy nie pasują do żadnej grupy (szum)."
            + dopisek,
            **wspolne,
        )

    opis = opisy(wersja).get(numer)
    kod = f"S{numer}"
    komunikat = (
        f"Segment {kod} „{opis.nazwa}” według przeliczenia na {t0}."
        if opis
        else f"Członek jest w segmencie {kod} według przeliczenia na {t0}, ale ten segment nie ma zatwierdzonej karty, "
        "więc nie ma nazwy ani opisu."
    )
    return SegmentCzlonka(
        status=PRZYPISANY,
        segment=kod,
        nazwa=opis.nazwa if opis else None,
        opis=opis.opis if opis else None,
        karta_zatwierdzona=opis is not None,
        data_przypisania=przeliczono,
        wersja_modelu=wersja,
        komunikat=komunikat + dopisek,
        **wspolne,
    )
