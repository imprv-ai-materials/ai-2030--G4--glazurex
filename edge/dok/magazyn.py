"""Lokalny magazyn modułu przy doku: liczenia i przekroczenia w SQLite, klatki dowodowe i kolaże w katalogu.

- `liczenia`: jedno liczenie operacji (operację można policzyć ponownie, więc kluczem jest `id`, a nie numer operacji):
  skąd obraz, dane z WMS, wynik licznika na bieżąco i po zamknięciu, porównanie z dokumentem, kolaż i jego SHA-256.
- `przekroczenia`: każde przekroczenie linii przez tor (także to, które ostatecznie się nie liczy) z klatką dowodową
  (`dowody/<id liczenia>/…jpg`) i jej SHA-256. Po zamknięciu operacji `zaliczone` mówi, czy przekroczenie weszło
  do wyniku, a `powod`, dlaczego nie.
- `korekty`: poprawki magazyniera z ekranu przy doku (nowa liczba palet i kartonów, powód, kto, kiedy). Każda korekta
  to nowy wiersz; obowiązuje ostatnia. Do każdej moduł składa paczkę do dogrywania danych (`dogrywanie/<id>/`: klip,
  surowe klatki, ramki modelu jako podpowiedź do anotacji, opis; `korekty.py`).
- Przy strumieniu na żywo moduł zapisuje surowe nagranie operacji (`plik_nagrania`), bo do paczki potrzebny jest klip.

Serwer zabiera zamknięte liczenia bez potwierdzenia (`oczekujace`), pobiera kolaż i klatki dowodowe, a po zapisaniu
u siebie potwierdza (`potwierdz`). Wiersze i pliki zostają na module także po synchronizacji. SQLite w trybie WAL,
osobne połączenie na każdą operację, tak jak na stacji sortowni.
"""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

SCHEMAT = """
CREATE TABLE IF NOT EXISTS liczenia (
    id TEXT PRIMARY KEY,
    modul TEXT NOT NULL,
    nr_operacji TEXT NOT NULL,
    nr_dokumentu TEXT,
    id_doku INTEGER,
    typ TEXT NOT NULL,
    zrodlo TEXT NOT NULL,
    zrodla_danych TEXT NOT NULL,
    linia TEXT NOT NULL,
    czas_poczatku TEXT NOT NULL,
    start TEXT NOT NULL,
    koniec TEXT,
    stan TEXT NOT NULL,
    przerwane INTEGER NOT NULL DEFAULT 0,
    palety INTEGER,
    kartony INTEGER,
    palety_wg_dokumentu INTEGER,
    kartony_wg_dokumentu INTEGER,
    roznica_palet INTEGER,
    roznica_kartonow INTEGER,
    prog_niezgodnosci INTEGER,
    wynik TEXT,
    klatki INTEGER,
    sekundy REAL,
    fps REAL,
    plik_kolazu TEXT,
    sha256_kolazu TEXT,
    wersja_modelu TEXT NOT NULL,
    sha256_modelu TEXT NOT NULL,
    ustawienia_licznika TEXT NOT NULL,
    szczegoly TEXT,
    blad TEXT,
    zsynchronizowano TEXT
);
CREATE INDEX IF NOT EXISTS liczenia_operacja ON liczenia (nr_operacji, start);
CREATE TABLE IF NOT EXISTS przekroczenia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liczenia TEXT NOT NULL REFERENCES liczenia (id),
    klasa TEXT NOT NULL,
    id_toru INTEGER NOT NULL,
    kierunek INTEGER NOT NULL,
    nr_klatki INTEGER NOT NULL,
    czas TEXT NOT NULL,
    czas_w_nagraniu_s REAL NOT NULL,
    x0 REAL, y0 REAL, x1 REAL, y1 REAL,
    plik TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    zaliczone INTEGER,
    powod TEXT
);
CREATE INDEX IF NOT EXISTS przekroczenia_liczenia ON przekroczenia (id_liczenia, nr_klatki);
CREATE TABLE IF NOT EXISTS korekty (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    id_liczenia TEXT NOT NULL REFERENCES liczenia (id),
    nr_operacji TEXT NOT NULL,
    kto TEXT NOT NULL,
    kiedy TEXT NOT NULL,
    palety_licznik INTEGER NOT NULL,
    kartony_licznik INTEGER NOT NULL,
    palety INTEGER NOT NULL,
    kartony INTEGER NOT NULL,
    powod TEXT NOT NULL,
    opis_powodu TEXT,
    katalog_paczki TEXT,
    pliki_paczki TEXT,
    klatki_paczki INTEGER,
    blad_paczki TEXT,
    zsynchronizowano TEXT
);
CREATE INDEX IF NOT EXISTS korekty_liczenia ON korekty (id_liczenia, id);
"""
NOWE_KOLUMNY = {"liczenia": {"plik_nagrania": "TEXT"}}
POLA_JSON = ("zrodla_danych", "linia", "ustawienia_licznika", "szczegoly")


class Magazyn:
    def __init__(self, katalog: Path) -> None:
        self.katalog = Path(katalog)
        self.katalog_dowodow = self.katalog / "dowody"
        self.katalog_dowodow.mkdir(parents=True, exist_ok=True)
        self.baza = self.katalog / "dok.sqlite"
        with self._polacz() as con:
            con.execute("PRAGMA journal_mode=WAL")
            con.executescript(SCHEMAT)
            for tabela, kolumny in NOWE_KOLUMNY.items():
                istniejace = {w[1] for w in con.execute(f"PRAGMA table_info({tabela})")}
                for kolumna, typ in kolumny.items():
                    if kolumna not in istniejace:
                        con.execute(f"ALTER TABLE {tabela} ADD COLUMN {kolumna} {typ}")

    def _polacz(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.baza, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def katalog_liczenia(self, id_liczenia: str) -> Path:
        katalog = self.katalog_dowodow / id_liczenia
        katalog.mkdir(parents=True, exist_ok=True)
        return katalog

    def wzgledna(self, sciezka: Path) -> str:
        return Path(sciezka).relative_to(self.katalog).as_posix()

    # --- liczenia ---

    def nowe_liczenie(self, wiersz: dict) -> None:
        w = {k: (json.dumps(v, ensure_ascii=False) if k in POLA_JSON else v) for k, v in wiersz.items()}
        with self._polacz() as con:
            con.execute(f"INSERT INTO liczenia ({', '.join(w)}) VALUES ({', '.join('?' * len(w))})", list(w.values()))

    def zmien_liczenie(self, id_liczenia: str, **pola) -> None:
        w = {k: (json.dumps(v, ensure_ascii=False) if k in POLA_JSON else v) for k, v in pola.items()}
        with self._polacz() as con:
            con.execute(
                f"UPDATE liczenia SET {', '.join(f'{k} = ?' for k in w)} WHERE id = ?", [*w.values(), id_liczenia]
            )

    @staticmethod
    def _slownik(wiersz: sqlite3.Row) -> dict:
        d = dict(wiersz)
        for k in POLA_JSON:
            if d.get(k) is not None:
                d[k] = json.loads(d[k])
        d["przerwane"] = bool(d.get("przerwane"))
        return d

    def liczenie(self, id_liczenia: str) -> dict | None:
        with self._polacz() as con:
            w = con.execute("SELECT * FROM liczenia WHERE id = ?", [id_liczenia]).fetchone()
        return self._slownik(w) if w else None

    def ostatnie_liczenie_operacji(self, nr_operacji: str) -> dict | None:
        with self._polacz() as con:
            w = con.execute(
                "SELECT * FROM liczenia WHERE nr_operacji = ? ORDER BY start DESC, rowid DESC LIMIT 1", [nr_operacji]
            ).fetchone()
        return self._slownik(w) if w else None

    def liczenia(self, limit: int = 50) -> list[dict]:
        with self._polacz() as con:
            wiersze = con.execute("SELECT * FROM liczenia ORDER BY start DESC, rowid DESC LIMIT ?", [limit]).fetchall()
        return [self._slownik(w) for w in wiersze]

    # --- przekroczenia ---

    def dodaj_przekroczenie(self, wiersz: dict) -> int:
        with self._polacz() as con:
            kursor = con.execute(
                f"INSERT INTO przekroczenia ({', '.join(wiersz)}) VALUES ({', '.join('?' * len(wiersz))})",
                list(wiersz.values()),
            )
            return int(kursor.lastrowid)

    def przekroczenia(self, id_liczenia: str) -> list[dict]:
        with self._polacz() as con:
            wiersze = con.execute(
                "SELECT * FROM przekroczenia WHERE id_liczenia = ? ORDER BY nr_klatki, id", [id_liczenia]
            ).fetchall()
        return [dict(w) for w in wiersze]

    def ocen_przekroczenia(self, oceny: list[tuple[int, bool, str | None]]) -> None:
        """(id przekroczenia, czy zaliczone, powód, gdy nie) dla wszystkich przekroczeń liczenia."""
        with self._polacz() as con:
            con.executemany(
                "UPDATE przekroczenia SET zaliczone = ?, powod = ? WHERE id = ?",
                [(int(z), p, i) for i, z, p in oceny],
            )

    # --- synchronizacja z serwerem ---

    def oczekujace(self, limit: int = 20) -> list[dict]:
        """Najstarsze zamknięte liczenia bez potwierdzenia serwera, każde z listą przekroczeń."""
        with self._polacz() as con:
            wiersze = con.execute(
                "SELECT * FROM liczenia WHERE stan = 'zamkniete' AND zsynchronizowano IS NULL"
                " ORDER BY koniec, id LIMIT ?",
                [int(limit)],
            ).fetchall()
        return [self._slownik(w) | {"przekroczenia": self.przekroczenia(w["id"])} for w in wiersze]

    def potwierdz(self, ids: list[str]) -> int:
        kiedy = datetime.now().isoformat(timespec="seconds")
        with self._polacz() as con:
            zmiany = con.executemany(
                "UPDATE liczenia SET zsynchronizowano = ? WHERE id = ? AND zsynchronizowano IS NULL",
                [(kiedy, i) for i in ids],
            )
            return zmiany.rowcount

    def plik(self, id_liczenia: str, rodzaj: str) -> Path | None:
        """`kolaz` albo `klatka-<id przekroczenia>` liczenia; ścieżka tylko w katalogu danych modułu."""
        with self._polacz() as con:
            if rodzaj == "kolaz":
                w = con.execute("SELECT plik_kolazu FROM liczenia WHERE id = ?", [id_liczenia]).fetchone()
            elif rodzaj.startswith("klatka-") and rodzaj[7:].isdigit():
                w = con.execute(
                    "SELECT plik FROM przekroczenia WHERE id = ? AND id_liczenia = ?", [int(rodzaj[7:]), id_liczenia]
                ).fetchone()
            else:
                return None
        if w is None or w[0] is None:
            return None
        sciezka = (self.katalog / w[0]).resolve()
        return sciezka if sciezka.is_relative_to(self.katalog.resolve()) and sciezka.exists() else None

    def liczniki(self) -> dict:
        with self._polacz() as con:
            w = con.execute(
                "SELECT count(*), count(*) FILTER (WHERE stan = 'zamkniete'),"
                " count(*) FILTER (WHERE wynik = 'niezgodnosc_do_potwierdzenia'),"
                " count(*) FILTER (WHERE stan = 'zamkniete' AND zsynchronizowano IS NULL) FROM liczenia"
            ).fetchone()
        return {"liczenia": w[0], "zamkniete": w[1], "niezgodnosci": w[2], "oczekujace_na_serwer": w[3]}

    # --- korekty magazyniera ---

    @staticmethod
    def _korekta(wiersz: sqlite3.Row) -> dict:
        d = dict(wiersz)
        d["pliki_paczki"] = json.loads(d["pliki_paczki"]) if d.get("pliki_paczki") else {}
        return d

    def dodaj_korekte(self, wiersz: dict) -> int:
        with self._polacz() as con:
            kursor = con.execute(
                f"INSERT INTO korekty ({', '.join(wiersz)}) VALUES ({', '.join('?' * len(wiersz))})",
                list(wiersz.values()),
            )
            return int(kursor.lastrowid)

    def zmien_korekte(self, id_korekty: int, **pola) -> None:
        if "pliki_paczki" in pola:
            pola["pliki_paczki"] = json.dumps(pola["pliki_paczki"], ensure_ascii=False)
        with self._polacz() as con:
            con.execute(
                f"UPDATE korekty SET {', '.join(f'{k} = ?' for k in pola)} WHERE id = ?", [*pola.values(), id_korekty]
            )

    def korekta(self, id_korekty: int) -> dict | None:
        with self._polacz() as con:
            w = con.execute("SELECT * FROM korekty WHERE id = ?", [id_korekty]).fetchone()
        return self._korekta(w) if w else None

    def korekty(self, id_liczenia: str) -> list[dict]:
        with self._polacz() as con:
            wiersze = con.execute("SELECT * FROM korekty WHERE id_liczenia = ? ORDER BY id", [id_liczenia]).fetchall()
        return [self._korekta(w) for w in wiersze]

    def korekty_oczekujace(self, limit: int = 20) -> list[dict]:
        """Korekty z gotową paczką, których serwer jeszcze nie potwierdził, z modułem i numerem liczenia."""
        with self._polacz() as con:
            wiersze = con.execute(
                "SELECT k.*, l.modul, l.id_doku, l.nr_dokumentu, l.typ, l.palety_wg_dokumentu, l.kartony_wg_dokumentu"
                " FROM korekty k JOIN liczenia l ON l.id = k.id_liczenia"
                " WHERE k.zsynchronizowano IS NULL AND k.katalog_paczki IS NOT NULL ORDER BY k.id LIMIT ?",
                [int(limit)],
            ).fetchall()
        return [self._korekta(w) for w in wiersze]

    def potwierdz_korekty(self, ids: list[int]) -> int:
        kiedy = datetime.now().isoformat(timespec="seconds")
        with self._polacz() as con:
            zmiany = con.executemany(
                "UPDATE korekty SET zsynchronizowano = ? WHERE id = ? AND zsynchronizowano IS NULL",
                [(kiedy, int(i)) for i in ids],
            )
            return zmiany.rowcount

    def plik_paczki(self, id_korekty: int, nazwa: str) -> Path | None:
        """Plik z paczki do dogrywania, tylko jeśli jest na liście plików paczki i w jej katalogu."""
        k = self.korekta(id_korekty)
        if k is None or not k.get("katalog_paczki") or nazwa not in k["pliki_paczki"]:
            return None
        katalog = (self.katalog / k["katalog_paczki"]).resolve()
        sciezka = (katalog / nazwa).resolve()
        return sciezka if sciezka.is_relative_to(katalog) and sciezka.exists() else None
