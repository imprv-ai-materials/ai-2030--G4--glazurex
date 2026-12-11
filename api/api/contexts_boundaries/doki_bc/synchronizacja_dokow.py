"""Synchronizacja modułów przy dokach z serwerem: liczenia do `liczenia_dok` w `glazurex.duckdb` (symulacja WMS).

Moduł (`edge/dok/`) liczy bez sieci i trzyma wyniki u siebie. Serwer (funkcja Inngest `doki-synchronizacja-liczen`
w `inngest_app.py`) łączy się z nim, gdy jest sieć. Każde uruchomienie można powtórzyć bez skutków ubocznych:

1. zabiera zamknięte liczenia bez potwierdzenia (`/sync/oczekujace`, porcjami);
2. pobiera kolaż i klatki dowodowe do katalogu centralnego (`GLAZUREX_DOKI_DOWODY`, domyślnie `doki_dowody/`
   w katalogu głównym: `<moduł>/<id liczenia>/kolaz.jpg` i `…/<klatka>.jpg`) i sprawdza ich SHA-256 z modułu.
   Liczenia z niezgodnym skrótem nie zapisuje ani nie potwierdza (wraca w `bledy`, moduł odda je przy następnym razie);
3. zapisuje liczenie w `liczenia_dok`, a przekroczenia w `liczenia_dok_przekroczenia` (już zapisane pomija);
4. dopiero wtedy potwierdza je modułowi (`/sync/potwierdz`);
5. zabiera korekty magazynierów z paczkami do dogrywania (`dogrywanie.synchronizuj_korekty`, `doki_operacje.duckdb`).

Moduł bez sieci to `stan: brak_polaczenia`, a nie błąd. `glazurex.duckdb` ma jednego piszącego, więc funkcja Inngest
działa w jednym egzemplarzu naraz. Uwaga: budowa `glazurex.duckdb` od zera usuwa te tabele razem z innymi pochodnymi
(docs/c4_dok_serwis.md, pytania).

Ręcznie (adresy modułów w `GLAZUREX_MODULY_DOKOW`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.synchronizacja_dokow
"""

import hashlib
import json
import os
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import KATALOG_GLOWNY, SCIEZKA_BAZY, polacz
from api.adapters.dok.klient import BrakPolaczenia, KlientModulu, adresy_modulow
from api.contexts_boundaries.doki_bc import dogrywanie
from api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni import POPRAWNA_STACJA, przygotuj_schemat

SCHEMAT = """
CREATE TABLE IF NOT EXISTS liczenia_dok (
    modul VARCHAR NOT NULL,
    id VARCHAR NOT NULL,
    nr_operacji VARCHAR NOT NULL,
    nr_dokumentu VARCHAR,
    id_doku INTEGER,
    typ VARCHAR,
    zrodlo VARCHAR,
    czas_poczatku TIMESTAMP,
    start TIMESTAMP,
    koniec TIMESTAMP,
    przerwane BOOLEAN,
    palety INTEGER,
    kartony INTEGER,
    palety_wg_dokumentu INTEGER,
    kartony_wg_dokumentu INTEGER,
    roznica_palet INTEGER,
    roznica_kartonow INTEGER,
    prog_niezgodnosci INTEGER,
    wynik VARCHAR,
    klatki INTEGER,
    fps DOUBLE,
    przekroczenia INTEGER,
    przekroczenia_zaliczone INTEGER,
    plik_kolazu_centralny VARCHAR,
    sha256_kolazu VARCHAR,
    wersja_modelu VARCHAR,
    sha256_modelu VARCHAR,
    ustawienia_licznika VARCHAR,
    zrodla_danych VARCHAR,
    odebrano TIMESTAMP,
    PRIMARY KEY (modul, id)
);
CREATE TABLE IF NOT EXISTS liczenia_dok_przekroczenia (
    modul VARCHAR NOT NULL,
    id_liczenia VARCHAR NOT NULL,
    id INTEGER NOT NULL,
    nr_operacji VARCHAR,
    klasa VARCHAR,
    id_toru INTEGER,
    kierunek INTEGER,
    nr_klatki INTEGER,
    czas TIMESTAMP,
    czas_w_nagraniu_s DOUBLE,
    x0 DOUBLE, y0 DOUBLE, x1 DOUBLE, y1 DOUBLE,
    zaliczone BOOLEAN,
    powod VARCHAR,
    sha256 VARCHAR,
    plik_centralny VARCHAR,
    PRIMARY KEY (modul, id_liczenia, id)
);
"""
POLA = (
    "nr_operacji",
    "nr_dokumentu",
    "id_doku",
    "typ",
    "zrodlo",
    "czas_poczatku",
    "start",
    "koniec",
    "przerwane",
    "palety",
    "kartony",
    "palety_wg_dokumentu",
    "kartony_wg_dokumentu",
    "roznica_palet",
    "roznica_kartonow",
    "prog_niezgodnosci",
    "wynik",
    "klatki",
    "fps",
    "sha256_kolazu",
    "wersja_modelu",
    "sha256_modelu",
)
POLA_PRZEKROCZEN = (
    "id",
    "klasa",
    "id_toru",
    "kierunek",
    "nr_klatki",
    "czas",
    "czas_w_nagraniu_s",
    "x0",
    "y0",
    "x1",
    "y1",
    "zaliczone",
    "powod",
    "sha256",
)


class NiezgodnySkrot(ValueError):
    """Plik pobrany z modułu ma inny SHA-256 niż zapisany przy liczeniu."""


def katalog_dowodow() -> Path:
    return Path(os.environ.get("GLAZUREX_DOKI_DOWODY") or KATALOG_GLOWNY / "doki_dowody")


def sciezka_bazy() -> Path:
    return Path(os.environ.get("GLAZUREX_BAZA_LICZEN_DOK") or SCIEZKA_BAZY)


def polacz_baze() -> duckdb.DuckDBPyConnection:
    sciezka = sciezka_bazy()
    if not sciezka.exists():
        raise FileNotFoundError(f"Brak bazy {sciezka}: zbuduj ją (api.data_platform.budowa_bazy)")
    con = polacz(sciezka, tylko_odczyt=False)
    przygotuj_schemat(con, SCHEMAT)
    return con


def _pobierz(klient: KlientModulu, id_liczenia: str, rodzaj: str, cel: Path, sha256: str) -> None:
    """Plik z modułu do `cel` ze sprawdzeniem SHA-256; plik już pobrany i zgodny zostaje."""
    if cel.exists() and hashlib.sha256(cel.read_bytes()).hexdigest() == sha256:
        return
    tresc = klient.plik(id_liczenia, rodzaj)
    if hashlib.sha256(tresc).hexdigest() != sha256:
        raise NiezgodnySkrot(f"{id_liczenia}/{rodzaj}: SHA-256 pliku inny niż zapisany na module")
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_bytes(tresc)


def zapisz_liczenie(con: duckdb.DuckDBPyConnection, modul: str, liczenie: dict) -> bool:
    """Liczenie i jego przekroczenia w bazie; zwraca, czy było nowe."""
    if con.execute("SELECT 1 FROM liczenia_dok WHERE modul = ? AND id = ?", [modul, liczenie["id"]]).fetchone():
        return False
    przekroczenia = liczenie.get("przekroczenia") or []
    wartosci = [liczenie.get(k) for k in POLA]
    con.execute(
        f"INSERT INTO liczenia_dok (modul, id, {', '.join(POLA)}, przekroczenia, przekroczenia_zaliczone,"
        " plik_kolazu_centralny, ustawienia_licznika, zrodla_danych, odebrano)"
        f" VALUES (?, ?, {', '.join('?' * len(POLA))}, ?, ?, ?, ?, ?, ?)",
        [
            modul,
            liczenie["id"],
            *wartosci,
            len(przekroczenia),
            sum(1 for p in przekroczenia if p.get("zaliczone")),
            liczenie.get("plik_kolazu_centralny"),
            json.dumps(liczenie.get("ustawienia_licznika"), ensure_ascii=False),
            json.dumps(liczenie.get("zrodla_danych"), ensure_ascii=False),
            datetime.now(),
        ],
    )
    for p in przekroczenia:
        con.execute(
            f"INSERT OR IGNORE INTO liczenia_dok_przekroczenia (modul, id_liczenia, nr_operacji,"
            f" {', '.join(POLA_PRZEKROCZEN)}, plik_centralny)"
            f" VALUES (?, ?, ?, {', '.join('?' * len(POLA_PRZEKROCZEN))}, ?)",
            [
                modul,
                liczenie["id"],
                liczenie["nr_operacji"],
                *[(bool(p[k]) if k == "zaliczone" and p[k] is not None else p.get(k)) for k in POLA_PRZEKROCZEN],
                p.get("plik_centralny"),
            ],
        )
    return True


def synchronizuj_modul(
    adres: str,
    klient: KlientModulu | None = None,
    polaczenie: Callable[[], duckdb.DuckDBPyConnection] = polacz_baze,
    katalog: Path | None = None,
    porcja: int = 20,
    max_porcji: int = 50,
    polaczenie_korekt: Callable[[], duckdb.DuckDBPyConnection] | None = None,
    katalog_korekt: Path | None = None,
) -> dict:
    klient = klient or KlientModulu(adres)
    katalog = katalog or katalog_dowodow()
    wynik = {"adres": adres, "modul": None, "pobrane": 0, "nowe": 0, "pliki": 0, "potwierdzone": 0, "bledy": []}
    try:
        modul = klient.zdrowie()["modul"]
        if not POPRAWNA_STACJA.match(modul):
            raise ValueError(f"Nazwa modułu {modul!r} spoza [A-Za-z0-9_-]: nie użyjemy jej jako katalogu.")
        wynik["modul"] = modul
        pominiete: set[str] = set()
        for _ in range(max_porcji):
            liczenia = [lc for lc in klient.oczekujace(porcja) if lc["id"] not in pominiete]
            if not liczenia:
                break
            gotowe = []
            for lc in liczenia:
                katalog_l = katalog / modul / lc["id"]
                try:
                    _pobierz(klient, lc["id"], "kolaz", katalog_l / "kolaz.jpg", lc["sha256_kolazu"])
                    for p in lc.get("przekroczenia") or []:
                        cel = katalog_l / Path(p["plik"]).name
                        _pobierz(klient, lc["id"], f"klatka-{p['id']}", cel, p["sha256"])
                        p["plik_centralny"] = cel.relative_to(katalog).as_posix()
                except NiezgodnySkrot as blad:
                    wynik["bledy"].append(str(blad))
                    pominiete.add(lc["id"])
                    continue
                lc["plik_kolazu_centralny"] = (katalog_l / "kolaz.jpg").relative_to(katalog).as_posix()
                wynik["pliki"] += 1 + len(lc.get("przekroczenia") or [])
                gotowe.append(lc)
            with polaczenie() as con:
                wynik["nowe"] += sum(zapisz_liczenie(con, modul, lc) for lc in gotowe)
            wynik["pobrane"] += len(gotowe)
            if gotowe:
                wynik["potwierdzone"] += klient.potwierdz([lc["id"] for lc in gotowe])
            if len(liczenia) < porcja:
                break
        # korekty magazynierów i paczki do dogrywania (doki_operacje.duckdb, doki_dogrywanie/)
        korekty = dogrywanie.synchronizuj_korekty(
            klient, modul, polaczenie_korekt or dogrywanie.polacz, katalog_korekt, porcja, max_porcji
        )
        wynik["korekty"] = {k: v for k, v in korekty.items() if k != "bledy"}
        wynik["bledy"] += korekty["bledy"]
    except BrakPolaczenia as blad:
        return wynik | {"stan": "brak_polaczenia", "blad": str(blad)}
    return wynik | {"stan": "ok" if not wynik["bledy"] else "ok_z_bledami"}


def synchronizuj_wszystkie() -> list[dict]:
    return [synchronizuj_modul(adres) for adres in adresy_modulow()]


if __name__ == "__main__":
    print(json.dumps(synchronizuj_wszystkie(), ensure_ascii=False, indent=1))
