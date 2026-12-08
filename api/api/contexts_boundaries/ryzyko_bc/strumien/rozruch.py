"""Rozruch stanu cech w Redis: wszystko, co działo się przed początkiem strumienia, z glazurex.duckdb.

Konsument liczy cechy z historii konta sięgającej 2023 roku (zamówienia i zwroty e-sklepu) i z okien do 90 dni, więc
przed pierwszą wiadomością strumienia stan musi już zawierać całą wcześniejszą historię. Rozruch czyta ją z hurtowni
(tabele tymczasowe `cz_*` z `ai/fraud_model/cechy`) i dopisuje tą samą funkcją `stan.aktualizuj`, której używa
konsument, więc stan po rozruchu jest taki sam, jaki dałby strumień od pierwszego dnia danych:
- dziennik aktywności kont (`cz_dziennik`) sprzed początku: zdarzenia ryzyka od 2024 roku i zamówienia oraz zwroty
  z 2023 roku; zbiory z oknem czasu tylko z ostatnich 91 dni (starsze i tak by wypadły);
- próby płatności z ostatnich 25 godzin (najdłuższe okno prób to 24 h);
- weryfikacje poleceń sprzed początku.

Uruchomienie z katalogu głównego (usuwa wcześniejszy stan `ryzyko:*` w Redis):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.rozruch --poczatek "2026-01-01"
"""

import argparse
import time

import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.adapters.strumien import redis_cechy as magazyn
from api.contexts_boundaries.ryzyko_bc.strumien import stan
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import (
    DZIEN_US,
    GODZINA_US,
    OD_Q1,
    ZAPYTANIE_HISTORII,
    ZAPYTANIE_PROB,
    ZAPYTANIE_WERYFIKACJI,
    _rekordy,
    chwila,
    przygotuj_tabele_cech,
    scal,
    us,
)

ROZRUCH_DO = "ryzyko:stan:rozruch_do"
NAJWCZESNIEJ = "1900-01-01 00:00:00"


def wiadomosci_rozruchu(con, poczatek: str) -> list[list[dict]]:
    """Historia, próby i weryfikacje sprzed `poczatek` jako wiadomości (każda lista osobno, nieposortowana)."""
    przygotuj_tabele_cech(con)
    t0 = us(pd.Timestamp(poczatek))
    od_prob = str(chwila(t0 - 25 * GODZINA_US))
    return [
        _rekordy(con.execute(ZAPYTANIE_HISTORII, {"od": NAJWCZESNIEJ, "do": poczatek}).df(), "historia"),
        _rekordy(con.execute(ZAPYTANIE_PROB, {"od": od_prob, "do": poczatek}).df(), "platnosc"),
        _rekordy(con.execute(ZAPYTANIE_WERYFIKACJI, {"od": NAJWCZESNIEJ, "do": poczatek}).df(), "weryfikacja"),
    ]


def rozruch(con, r, poczatek: str = OD_Q1, paczka: int = 20_000, raport: bool = False) -> dict:
    """Czyści stan `ryzyko:*` i wpisuje do Redis historię sprzed `poczatek`; zwraca liczby wiadomości."""
    start = time.monotonic()
    magazyn.wyczysc(r)
    listy = wiadomosci_rozruchu(con, poczatek)
    t0 = us(pd.Timestamp(poczatek))
    od_okien = t0 - stan.NAJDLUZSZE_OKNO - DZIEN_US
    p = r.pipeline(transaction=False)
    n = 0
    for w in scal(*listy):
        stan.aktualizuj(p, w, od_okien=od_okien)
        n += 1
        if n % paczka == 0:
            p.execute()
            if raport and n % 200_000 == 0:
                print(f"rozruch: {n} wiadomości, {time.monotonic() - start:.0f} s", flush=True)
    p.set(ROZRUCH_DO, t0)
    p.execute()
    return {
        "poczatek": poczatek,
        "historia": len(listy[0]),
        "platnosci": len(listy[1]),
        "weryfikacje": len(listy[2]),
        "sekundy": round(time.monotonic() - start, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Rozruch stanu cech w Redis z glazurex.duckdb.")
    parser.add_argument("--poczatek", default=OD_Q1, help="początek strumienia (czas lokalny)")
    argumenty = parser.parse_args()
    con = polacz()
    try:
        print(rozruch(con, magazyn.polacz(), argumenty.poczatek, raport=True), flush=True)
    finally:
        con.close()


if __name__ == "__main__":
    main()
