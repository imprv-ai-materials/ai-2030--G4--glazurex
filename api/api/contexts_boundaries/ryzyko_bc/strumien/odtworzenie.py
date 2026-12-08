"""Odtworzenie Q1 2026 przez strumień, po kolei: rozruch, graf w tle, konsument, producent, porównanie.

Uruchomienie z katalogu głównego (najpierw `poetry run pypyr start_strumien`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.odtworzenie --tempo 20000

Kroki:
1. temat `ryzyko.strumien` od nowa (pusty) i rozruch stanu cech w Redis z historii sprzed 2026-01-01 (`rozruch.py`;
   usuwa wcześniejszy stan `ryzyko:*`);
2. graf w tle (`graf_w_tle.py`) i konsument (`konsument.py`) jako osobne procesy, z nowymi grupami konsumentów;
3. producent (`producent.py`) wysyła Q1 2026 w tempie `--tempo`; konsument i graf kończą po wiadomości `koniec`;
4. porównanie cech online z tabelami (`zgodnosc.py`).
Czasy kroków trafiają do `wyniki_odtworzenia.json` obok.
"""

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.strumien import kafka
from api.adapters.strumien import redis_cechy as magazyn
from api.contexts_boundaries.ryzyko_bc.strumien import producent, rozruch, zgodnosc
from api.contexts_boundaries.ryzyko_bc.strumien.graf_w_tle import GOTOWY
from api.contexts_boundaries.ryzyko_bc.strumien.konsument import sprawdz_cechy_modelu
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import DO_Q1, OD_Q1, TEMAT

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_odtworzenia.json"
PAKIET = "api.contexts_boundaries.ryzyko_bc.strumien"


def proces(modul: str, *argumenty: str) -> subprocess.Popen:
    env = {"PYTHONPATH": str(KATALOG_GLOWNY / "api"), "PATH": "/usr/bin:/bin:/usr/local/bin"}
    return subprocess.Popen([sys.executable, "-m", f"{PAKIET}.{modul}", *argumenty], cwd=KATALOG_GLOWNY, env=env)


def main() -> None:
    parser = argparse.ArgumentParser(description="Odtworzenie Q1 2026 przez strumień i porównanie cech.")
    parser.add_argument("--tempo", type=float, default=20_000, help="ile razy szybciej niż w danych (0: bez czekania)")
    argumenty = parser.parse_args()
    kroki: dict[str, float] = {}
    start = time.monotonic()

    potrzebne = sprawdz_cechy_modelu()
    kafka.sprawdz()
    r = magazyn.polacz()
    kafka.utworz_temat_od_nowa(TEMAT)
    con = polacz()
    try:
        stan_rozruchu = rozruch.rozruch(con, r, OD_Q1, raport=True)
    finally:
        con.close()
    kroki["rozruch_cech_s"] = round(time.monotonic() - start, 1)
    print(f"odtworzenie: rozruch cech {stan_rozruchu}", flush=True)

    znacznik = time.strftime("%Y%m%d%H%M%S")
    graf = proces("graf_w_tle", "--poczatek", OD_Q1, "--grupa", f"ryzyko-graf-{znacznik}")
    konsument = proces("konsument", "--grupa", f"ryzyko-cechy-{znacznik}")
    try:
        con = polacz()
        try:
            t = time.monotonic()
            wiadomosci = producent.zbuduj(con, OD_Q1, DO_Q1)
            kroki["budowa_wiadomosci_s"] = round(time.monotonic() - t, 1)
        finally:
            con.close()
        t = time.monotonic()
        while not r.get(GOTOWY):
            if graf.poll() is not None:
                raise RuntimeError("Graf w tle zakończył się przed rozruchem.")
            time.sleep(0.5)
        kroki["czekanie_na_rozruch_grafu_s"] = round(time.monotonic() - t, 1)
        t = time.monotonic()
        wyslane = producent.odtworz(wiadomosci, argumenty.tempo)
        kroki["producent_s"] = round(time.monotonic() - t, 1)
        print(f"odtworzenie: producent {wyslane}", flush=True)
        for nazwa, p in (("konsument", konsument), ("graf", graf)):
            if p.wait(timeout=3_600) != 0:
                raise RuntimeError(f"{nazwa} zakończył się błędem {p.returncode}.")
        kroki["do_konca_konsumenta_s"] = round(time.monotonic() - t, 1)
    finally:
        for p in (konsument, graf):
            if p.poll() is None:
                p.terminate()

    t = time.monotonic()
    zgodnosc.main()
    kroki["porownanie_s"] = round(time.monotonic() - t, 1)
    kroki["razem_s"] = round(time.monotonic() - start, 1)
    wyniki = {
        "tempo": argumenty.tempo,
        "okres": {"od": OD_Q1, "do_wylacznie": DO_Q1},
        "cechy_modelu": list(potrzebne),
        "rozruch": stan_rozruchu,
        "producent": wyslane,
        "kroki": kroki,
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"odtworzenie: {kroki}", flush=True)


if __name__ == "__main__":
    main()
