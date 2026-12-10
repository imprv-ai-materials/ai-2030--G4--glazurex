"""Lokalny magazyn stacji: wyniki w SQLite i zdjęcia niepewne w katalogu, żeby stacja działała bez sieci.

Każde zdjęcie dostaje wiersz w `wyniki`. Zdjęcie niepewne (decyzja `do_kontrolera`) zostaje też jako plik w
`zdjecia/<dzień>/<id>.<jpg|png>` razem z nakładką Grad-CAM (`<id>_gradcam.png`). Serwer zabiera wiersze, których
jeszcze nie potwierdził (`oczekujace`), pobiera ich pliki, a po zapisaniu u siebie potwierdza (`potwierdz`). Wtedy
wiersz dostaje datę `zsynchronizowano` i przestaje być oczekujący. Wiersze i pliki zostają na stacji także po
synchronizacji (czas przechowywania to pytanie do działu jakości, docs/c3_sortownia.md).

SQLite w trybie WAL, osobne połączenie na każdą operację: zapis wyniku nie czeka na odczyt synchronizacji.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMAT = """
CREATE TABLE IF NOT EXISTS wyniki (
    id TEXT PRIMARY KEY,
    czas_przyjecia TEXT NOT NULL,
    stacja TEXT NOT NULL,
    id_zdjecia TEXT,
    linia INTEGER,
    id_partii TEXT,
    klasa TEXT NOT NULL,
    pewnosc REAL NOT NULL,
    p_ok REAL NOT NULL,
    prawdopodobienstwa TEXT NOT NULL,
    decyzja TEXT NOT NULL,
    klasa_gradcam TEXT,
    prog_p_ok REAL NOT NULL,
    prog_zatwierdzony INTEGER NOT NULL,
    wersja_modelu TEXT NOT NULL,
    sha256_modelu TEXT NOT NULL,
    czas_ms REAL NOT NULL,
    plik_zdjecia TEXT,
    plik_gradcam TEXT,
    zsynchronizowano TEXT
);
CREATE INDEX IF NOT EXISTS wyniki_oczekujace ON wyniki (zsynchronizowano, czas_przyjecia);
"""
KOLUMNY = (
    "id",
    "czas_przyjecia",
    "stacja",
    "id_zdjecia",
    "linia",
    "id_partii",
    "klasa",
    "pewnosc",
    "p_ok",
    "prawdopodobienstwa",
    "decyzja",
    "klasa_gradcam",
    "prog_p_ok",
    "prog_zatwierdzony",
    "wersja_modelu",
    "sha256_modelu",
    "czas_ms",
    "plik_zdjecia",
    "plik_gradcam",
)
RODZAJE_PLIKOW = {"zdjecie": "plik_zdjecia", "gradcam": "plik_gradcam"}


class Magazyn:
    def __init__(self, katalog: Path) -> None:
        self.katalog = Path(katalog)
        self.katalog_zdjec = self.katalog / "zdjecia"
        self.katalog_zdjec.mkdir(parents=True, exist_ok=True)
        self.baza = self.katalog / "sortownia.sqlite"
        with self._polacz() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(SCHEMAT)

    def _polacz(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.baza, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def zapisz_pliki(self, id_wyniku: str, zdjecie: bytes, rozszerzenie: str, gradcam_png: bytes | None) -> tuple:
        """Zdjęcie (bajty jak przyszły) i nakładka Grad-CAM; ścieżki względem katalogu danych."""
        dzien = datetime.now().strftime("%Y-%m-%d")
        katalog = self.katalog_zdjec / dzien
        katalog.mkdir(parents=True, exist_ok=True)
        plik_zdjecia = katalog / f"{id_wyniku}.{rozszerzenie}"
        plik_zdjecia.write_bytes(zdjecie)
        plik_gradcam = None
        if gradcam_png is not None:
            plik_gradcam = katalog / f"{id_wyniku}_gradcam.png"
            plik_gradcam.write_bytes(gradcam_png)
        wzgledna = lambda p: p.relative_to(self.katalog).as_posix() if p else None  # noqa: E731
        return wzgledna(plik_zdjecia), wzgledna(plik_gradcam)

    def zapisz(self, wynik: dict) -> None:
        wiersz = {k: wynik.get(k) for k in KOLUMNY}
        wiersz["prawdopodobienstwa"] = json.dumps(wynik["prawdopodobienstwa"])
        wiersz["prog_zatwierdzony"] = int(bool(wynik["prog_zatwierdzony"]))
        with self._polacz() as con:
            con.execute(
                f"INSERT INTO wyniki ({', '.join(KOLUMNY)}) VALUES ({', '.join('?' * len(KOLUMNY))})",
                [wiersz[k] for k in KOLUMNY],
            )

    def oczekujace(self, limit: int = 200) -> list[dict]:
        """Najstarsze wyniki bez potwierdzenia serwera."""
        with self._polacz() as con:
            wiersze = con.execute(
                f"SELECT {', '.join(KOLUMNY)} FROM wyniki WHERE zsynchronizowano IS NULL"
                " ORDER BY czas_przyjecia, id LIMIT ?",
                [int(limit)],
            ).fetchall()
        wynik = []
        for w in wiersze:
            d = dict(w)
            d["prawdopodobienstwa"] = json.loads(d["prawdopodobienstwa"])
            d["prog_zatwierdzony"] = bool(d["prog_zatwierdzony"])
            wynik.append(d)
        return wynik

    def potwierdz(self, ids: list[str]) -> int:
        """Oznacza wyniki jako zabrane przez serwer; zwraca, ile oznaczono (już potwierdzone się nie liczą)."""
        kiedy = datetime.now().isoformat(timespec="seconds")
        with self._polacz() as con:
            zmiany = con.executemany(
                "UPDATE wyniki SET zsynchronizowano = ? WHERE id = ? AND zsynchronizowano IS NULL",
                [(kiedy, i) for i in ids],
            )
            return zmiany.rowcount

    def plik(self, id_wyniku: str, rodzaj: str) -> Path | None:
        if rodzaj not in RODZAJE_PLIKOW:
            return None
        with self._polacz() as con:
            w = con.execute(f"SELECT {RODZAJE_PLIKOW[rodzaj]} FROM wyniki WHERE id = ?", [id_wyniku]).fetchone()
        if w is None or w[0] is None:
            return None
        sciezka = (self.katalog / w[0]).resolve()
        return sciezka if sciezka.is_relative_to(self.katalog.resolve()) and sciezka.exists() else None

    def liczniki(self) -> dict:
        with self._polacz() as con:
            w = con.execute(
                "SELECT count(*), count(*) FILTER (WHERE decyzja = 'do_kontrolera'),"
                " count(*) FILTER (WHERE zsynchronizowano IS NULL) FROM wyniki"
            ).fetchone()
        return {"wyniki": w[0], "do_kontrolera": w[1], "oczekujace_na_serwer": w[2]}
