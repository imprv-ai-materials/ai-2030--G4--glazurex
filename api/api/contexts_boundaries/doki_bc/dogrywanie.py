"""Korekty magazynierów z ekranu przy doku i kolejka dogrywania danych do anotacji (serwer).

Moduł przy doku (`edge/dok/`) zapisuje każdą korektę magazyniera razem z paczką do dogrywania (klip, surowe klatki,
ramki modelu jako podpowiedź, opis; `edge/dok/korekty.py`). Serwer:

1. `synchronizuj_korekty(klient, modul)`: zabiera korekty bez potwierdzenia (`/sync/korekty`), pobiera pliki paczki
   do `doki_dogrywanie/<moduł>/<id korekty>/` (`GLAZUREX_DOKI_DOGRYWANIE`) i sprawdza ich SHA-256 z modułu. Zapisuje
   korektę w `korekty_dok` (`doki_operacje.duckdb`) i dopiero wtedy potwierdza ją modułowi. Paczki z niezgodnym
   skrótem nie zapisuje ani nie potwierdza. Uruchamia to funkcja Inngest `doki-synchronizacja-liczen` razem
   z liczeniami (`synchronizacja_dokow.py`).
2. Widok `kolejka_dogrywania_dok`: ostatnia korekta każdego liczenia (obowiązuje ostatnia), z paczką i stanem eksportu.
3. `eksportuj()`: klatki i podpowiedzi modelu z korekt jeszcze nieeksportowanych, w układzie YOLO, w katalogu
   `doki_dogrywanie/eksport/<znacznik>/`: `images/` i `labels/` (nazwa: `<moduł>_<id korekty>_<klatka>`), `klasy.txt`
   i `manifest.csv` (skąd każda klatka, korekta, powód). Zespół anotacji poprawia ramki według instrukcji v2
   (docs/c4_anotacje_v2.md), a etykiet modelu nie traktujemy jak prawdy. Eksport zapisuje się w `eksport_dogrywania`.

Ręcznie, z katalogu głównego:

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.dogrywanie eksport
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz_doki
from api.adapters.dok.klient import KlientModulu
from api.ai.detektor_dok.base import KLASY
from api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni import przygotuj_schemat

SCHEMAT = """
CREATE TABLE IF NOT EXISTS korekty_dok (
    modul VARCHAR NOT NULL,
    id_korekty INTEGER NOT NULL,
    id_liczenia VARCHAR NOT NULL,
    nr_operacji VARCHAR NOT NULL,
    id_doku INTEGER,
    nr_dokumentu VARCHAR,
    typ VARCHAR,
    kto VARCHAR NOT NULL,
    kiedy TIMESTAMP NOT NULL,
    palety_licznik INTEGER,
    kartony_licznik INTEGER,
    palety INTEGER NOT NULL,
    kartony INTEGER NOT NULL,
    palety_wg_dokumentu INTEGER,
    kartony_wg_dokumentu INTEGER,
    powod VARCHAR NOT NULL,
    opis_powodu VARCHAR,
    katalog_paczki VARCHAR,
    klatki_paczki INTEGER,
    blad_paczki VARCHAR,
    odebrano TIMESTAMP NOT NULL,
    PRIMARY KEY (modul, id_korekty)
);
CREATE TABLE IF NOT EXISTS eksport_dogrywania (
    modul VARCHAR NOT NULL,
    id_korekty INTEGER NOT NULL,
    katalog_eksportu VARCHAR NOT NULL,
    klatki INTEGER NOT NULL,
    wyeksportowano TIMESTAMP NOT NULL,
    PRIMARY KEY (modul, id_korekty)
);
CREATE OR REPLACE VIEW kolejka_dogrywania_dok AS
SELECT k.*, e.katalog_eksportu, e.wyeksportowano
FROM (
    SELECT *, row_number() OVER (PARTITION BY modul, id_liczenia ORDER BY kiedy DESC, id_korekty DESC) AS kolejnosc,
           count(*) OVER (PARTITION BY modul, id_liczenia) AS liczba_korekt
    FROM korekty_dok
) k
LEFT JOIN eksport_dogrywania e USING (modul, id_korekty)
WHERE k.kolejnosc = 1;
"""
POLA = (
    "id_liczenia",
    "nr_operacji",
    "id_doku",
    "nr_dokumentu",
    "typ",
    "kto",
    "kiedy",
    "palety_licznik",
    "kartony_licznik",
    "palety",
    "kartony",
    "palety_wg_dokumentu",
    "kartony_wg_dokumentu",
    "powod",
    "opis_powodu",
    "klatki_paczki",
    "blad_paczki",
)


class NiezgodnySkrot(ValueError):
    """Plik paczki pobrany z modułu ma inny SHA-256 niż zapisany przy korekcie."""


def katalog_dogrywania() -> Path:
    return Path(os.environ.get("GLAZUREX_DOKI_DOGRYWANIE") or KATALOG_GLOWNY / "doki_dogrywanie")


def polacz() -> duckdb.DuckDBPyConnection:
    con = polacz_doki()
    przygotuj_schemat(con, SCHEMAT)
    return con


def zapisz_korekte(con: duckdb.DuckDBPyConnection, modul: str, korekta: dict, katalog_paczki: str | None) -> bool:
    if con.execute("SELECT 1 FROM korekty_dok WHERE modul = ? AND id_korekty = ?", [modul, korekta["id"]]).fetchone():
        return False
    con.execute(
        f"INSERT INTO korekty_dok (modul, id_korekty, {', '.join(POLA)}, katalog_paczki, odebrano)"
        f" VALUES (?, ?, {', '.join('?' * len(POLA))}, ?, ?)",
        [modul, korekta["id"], *[korekta.get(k) for k in POLA], katalog_paczki, datetime.now()],
    )
    return True


def synchronizuj_korekty(
    klient: KlientModulu,
    modul: str,
    polaczenie: Callable[[], duckdb.DuckDBPyConnection] = polacz,
    katalog: Path | None = None,
    porcja: int = 20,
    max_porcji: int = 50,
) -> dict:
    """Korekty i paczki z jednego modułu (`BrakPolaczenia` przechodzi wyżej, do `synchronizuj_modul`)."""
    katalog = katalog or katalog_dogrywania()
    wynik = {"pobrane": 0, "nowe": 0, "pliki": 0, "potwierdzone": 0, "bledy": []}
    pominiete: set[int] = set()
    for _ in range(max_porcji):
        korekty = [k for k in klient.korekty_oczekujace(porcja) if k["id"] not in pominiete]
        if not korekty:
            break
        gotowe = []
        for k in korekty:
            cel = katalog / modul / str(k["id"])
            try:
                for nazwa, sha in (k.get("pliki_paczki") or {}).items():
                    plik = (cel / nazwa).resolve()
                    if not plik.is_relative_to(cel.resolve()):
                        raise NiezgodnySkrot(f"{k['id']}/{nazwa}: ścieżka poza katalogiem paczki")
                    if plik.exists() and hashlib.sha256(plik.read_bytes()).hexdigest() == sha:
                        continue
                    tresc = klient.plik_paczki(k["id"], nazwa)
                    if hashlib.sha256(tresc).hexdigest() != sha:
                        raise NiezgodnySkrot(f"korekta {k['id']}/{nazwa}: SHA-256 inny niż zapisany na module")
                    plik.parent.mkdir(parents=True, exist_ok=True)
                    plik.write_bytes(tresc)
                    wynik["pliki"] += 1
            except NiezgodnySkrot as blad:
                wynik["bledy"].append(str(blad))
                pominiete.add(k["id"])
                continue
            gotowe.append((k, cel.relative_to(katalog).as_posix() if k.get("pliki_paczki") else None))
        with polaczenie() as con:
            wynik["nowe"] += sum(zapisz_korekte(con, modul, k, kat) for k, kat in gotowe)
        wynik["pobrane"] += len(gotowe)
        if gotowe:
            wynik["potwierdzone"] += klient.potwierdz_korekty([k["id"] for k, _ in gotowe])
        if len(korekty) < porcja:
            break
    return wynik


def eksportuj(polaczenie: Callable[[], duckdb.DuckDBPyConnection] = polacz, katalog: Path | None = None) -> dict:
    """Klatki i podpowiedzi modelu z nieeksportowanych korekt (ostatnia korekta liczenia) do nowego katalogu YOLO."""
    katalog = katalog or katalog_dogrywania()
    with polaczenie() as con:
        do_eksportu = con.execute(
            "SELECT modul, id_korekty, nr_operacji, id_doku, kto, kiedy, palety_licznik, kartony_licznik, palety,"
            " kartony, powod, opis_powodu, katalog_paczki FROM kolejka_dogrywania_dok"
            " WHERE katalog_paczki IS NOT NULL AND wyeksportowano IS NULL ORDER BY kiedy, modul, id_korekty"
        ).fetchall()
    if not do_eksportu:
        return {"korekty": 0, "klatki": 0, "katalog": None}
    znacznik = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    cel = katalog / "eksport" / znacznik
    (cel / "images").mkdir(parents=True)
    (cel / "labels").mkdir()
    (cel / "klasy.txt").write_text("\n".join(KLASY) + "\n", encoding="utf-8")
    wiersze, wyeksportowane = [], []
    for modul, id_k, nr, dok, kto, kiedy, pl, kl, p, k, powod, opis, kat in do_eksportu:
        paczka = katalog / kat
        klatki = sorted((paczka / "klatki").glob("*.jpg"))
        for klatka in klatki:
            nazwa = f"{modul}_{id_k}_{klatka.stem}"
            shutil.copy2(klatka, cel / "images" / f"{nazwa}.jpg")
            etykiety = paczka / "etykiety_modelu" / f"{klatka.stem}.txt"
            if etykiety.exists():
                shutil.copy2(etykiety, cel / "labels" / f"{nazwa}.txt")
            else:
                (cel / "labels" / f"{nazwa}.txt").write_text("")
            wiersze.append(
                [nazwa, modul, id_k, nr, dok, int(klatka.stem), kto, str(kiedy), pl, kl, p, k, powod, opis or ""]
            )
        wyeksportowane.append((modul, id_k, len(klatki)))
    with open(cel / "manifest.csv", "w", newline="", encoding="utf-8") as plik:
        csv.writer(plik).writerows(
            [["klatka", "modul", "id_korekty", "nr_operacji", "id_doku", "nr_klatki", "kto", "kiedy", "palety_licznik",
              "kartony_licznik", "palety_korekta", "kartony_korekta", "powod", "opis_powodu"], *wiersze]
        )  # fmt: skip
    (cel / "opis.json").write_text(
        json.dumps(
            {
                "zrodlo": "korekty magazynierów z ekranu przy doku (kolejka_dogrywania_dok)",
                "etykiety": "ramki detektora v4_onnx od pewności 0,25: podpowiedź do poprawienia według instrukcji v2",
                "korekty": len(wyeksportowane),
                "klatki": len(wiersze),
            },
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    teraz = datetime.now()
    with polaczenie() as con:
        for modul, id_k, n in wyeksportowane:
            con.execute(
                "INSERT OR IGNORE INTO eksport_dogrywania VALUES (?, ?, ?, ?, ?)",
                [modul, id_k, cel.relative_to(katalog).as_posix(), n, teraz],
            )
    return {"korekty": len(wyeksportowane), "klatki": len(wiersze), "katalog": str(cel)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Kolejka dogrywania danych z korekt przy dokach.")
    parser.add_argument("krok", choices=["eksport"])
    parser.parse_args()
    print(json.dumps(eksportuj(), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
