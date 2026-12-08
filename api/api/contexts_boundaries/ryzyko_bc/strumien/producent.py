"""Producent: odtwarza zdarzenia z wybranego okresu (domyślnie Q1 2026) w przyspieszonym tempie do Redpandy.

Uruchomienie z katalogu głównego (Redpanda: `poetry run pypyr start_strumien`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.producent --tempo 20000

Producent czyta z glazurex.duckdb wszystkie wiadomości okresu (`wiadomosci.py`: zdarzenia ryzyka z polami znanymi
w chwili decyzji, próby płatności, weryfikacje poleceń, użycia obiektów i etykiety dla grafu), układa je w kolejności
czasu i wysyła do tematu `ryzyko.strumien` tak, żeby odstęp między wiadomościami był `tempo` razy krótszy niż w danych
(tempo 20 000: doba w 4,3 s, kwartał w ok. 6,5 min; tempo 0: tak szybko, jak się da). Na końcu wysyła `koniec`.
"""

import argparse
import time

from api.adapters.db.polaczenie import polacz
from api.adapters.strumien import kafka
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import (
    DO_Q1,
    OD_Q1,
    TEMAT,
    US,
    dolacz_pola_grafu,
    przygotuj_tabele_cech,
    przygotuj_tabele_grafu,
    scal,
    us,
    wiadomosci_cech,
    wiadomosci_grafu,
)


def zbuduj(con, od: str = OD_Q1, do: str = DO_Q1) -> list[dict]:
    """Wszystkie wiadomości okresu [od, do) w kolejności strumienia."""
    przygotuj_tabele_cech(con)
    przygotuj_tabele_grafu(con)
    cechy = wiadomosci_cech(con, od, do)
    dolacz_pola_grafu(con, cechy["zdarzenie"], od, do)
    graf = wiadomosci_grafu(con, od, do)
    return list(scal(*cechy.values(), *graf.values()))


def odtworz(wiadomosci: list[dict], tempo: float, temat: str = TEMAT, do: str = DO_Q1) -> dict:
    """Wysyła wiadomości w tempie `tempo` (0: bez czekania) i wiadomość `koniec`; zwraca liczby i czas."""
    p = kafka.producent()
    start = time.monotonic()
    poczatek = wiadomosci[0]["czas"] if wiadomosci else 0
    rodzaje: dict[str, int] = {}
    for w in wiadomosci:
        if tempo > 0:
            zapas = (w["czas"] - poczatek) / US / tempo - (time.monotonic() - start)
            if zapas > 0.005:
                p.poll(0)
                time.sleep(zapas)
        kafka.wyslij(p, temat, w)
        rodzaje[w["wiadomosc"]] = rodzaje.get(w["wiadomosc"], 0) + 1
    kafka.wyslij(p, temat, {"wiadomosc": "koniec", "czas": us(do)})
    p.flush(60)
    return {"wiadomosci": rodzaje, "tempo": tempo, "sekundy": round(time.monotonic() - start, 1)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Producent: odtwarza zdarzenia ryzyka w przyspieszonym tempie.")
    parser.add_argument("--od", default=OD_Q1)
    parser.add_argument("--do", default=DO_Q1)
    parser.add_argument("--tempo", type=float, default=20_000, help="ile razy szybciej niż w danych (0: bez czekania)")
    argumenty = parser.parse_args()
    con = polacz()
    try:
        wiadomosci = zbuduj(con, argumenty.od, argumenty.do)
    finally:
        con.close()
    print(f"producent: {len(wiadomosci)} wiadomości do wysłania", flush=True)
    print(f"producent: {odtworz(wiadomosci, argumenty.tempo, do=argumenty.do)}", flush=True)


if __name__ == "__main__":
    main()
