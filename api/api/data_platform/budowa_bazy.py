"""Budowa `glazurex.duckdb`: jedna tabela na każdy plik Parquet z data/, o nazwie takiej jak plik.

Uruchomienie z katalogu głównego repozytorium:

    PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy
"""

from pathlib import Path

from api.adapters.db.polaczenie import KATALOG_DANYCH, SCIEZKA_BAZY, polacz

SCHEMAT_ZAMKNIETY = "zamkniete"

# Te pliki czyta się tylko w ściśle określonej sytuacji (data/README.md, zasada 1 w CLAUDE.md). Osobny schemat
# sprawia, że nie da się ich złączyć z resztą przez przypadek, bo każde zapytanie musi je nazwać `zamkniete.<tabela>`.
ZAMKNIETE = {
    "klipy_test_gt": "Ręcznie policzone palety i kartony klipów testowych. Otwierasz raz, do oceny końcowej.",
    "oceny_haliny_pula": "Oceny Haliny Mazur dla puli. Czytasz tylko zdjęcia wybrane w bieżącej rundzie active "
    "learningu (filtr po id_zdjecia w zapytaniu), nigdy całej tabeli.",
}

# Zdjęć i klipów nie kopiujemy do bazy. Tabela dostaje ścieżkę do pliku względem katalogu głównego repozytorium.
SCIEZKI_PLIKOW = {
    "metadane_zdjec": "'{dane}/' || plik",
    "klipy_metadane": "'{dane}/wideo/klipy/' || id_klipu || '.mp4'",
}
KOMENTARZ_SCIEZKI = "Ścieżka do pliku względem katalogu głównego repozytorium."

STAN_NA_EKSPORT = (
    "Wartość to stan na dzień eksportu (2026-09-30 23:59), a nie z dnia zdarzenia. Jako cecha przemyca przyszłość."
)
KOMENTARZE_KOLUMN = {
    ("ryzyko_zdarzenia", "data_czas_utc"): "Czas w UTC; reszta bazy jest w czasie lokalnym Europe/Warsaw. "
    "Czas lokalny: timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC').",
    ("esklep_zamowienia", "status_zamowienia"): STAN_NA_EKSPORT,
    ("esklep_konta", "status"): STAN_NA_EKSPORT,
    ("club_czlonkowie", "status"): STAN_NA_EKSPORT,
    ("club_czlonkowie", "zgoda_email"): STAN_NA_EKSPORT,
    ("club_czlonkowie", "data_zgody_email"): STAN_NA_EKSPORT,
    ("club_czlonkowie", "zgoda_sms"): STAN_NA_EKSPORT,
    ("club_czlonkowie", "punkty_saldo"): STAN_NA_EKSPORT,
    ("wms_spory", "wynik"): STAN_NA_EKSPORT + " Spory z ostatnich dni mają wynik w_toku.",
    ("wms_spory", "data_rozstrzygniecia"): STAN_NA_EKSPORT,
    ("wms_spory", "kwota_noty_pln"): STAN_NA_EKSPORT,
}


def zbuduj_baze(katalog_danych: Path, sciezka_bazy: Path) -> dict[str, int]:
    """Buduje bazę od zera i zwraca liczbę wierszy każdej tabeli. Katalog danych tylko czyta."""
    pliki = _pliki_parquet(katalog_danych)
    # Budujemy obok i podmieniamy na końcu, żeby przerwana budowa nie zostawiła połowy bazy pod właściwą nazwą.
    robocza = sciezka_bazy.with_name(sciezka_bazy.name + ".budowa")
    _usun_baze(robocza)
    wiersze = {}
    con = polacz(robocza, tylko_odczyt=False)
    try:
        con.execute(f"CREATE SCHEMA {SCHEMAT_ZAMKNIETY}")
        for nazwa, plik in pliki.items():
            tabela = f"{SCHEMAT_ZAMKNIETY}.{nazwa}" if nazwa in ZAMKNIETE else nazwa
            kolumny = "*"
            if nazwa in SCIEZKI_PLIKOW:
                kolumny += ", " + SCIEZKI_PLIKOW[nazwa].format(dane=katalog_danych.name) + " AS sciezka"
            con.execute(f"CREATE TABLE {tabela} AS SELECT {kolumny} FROM read_parquet({_tekst(str(plik))})")
            _skomentuj(con, nazwa, tabela, plik.relative_to(katalog_danych.parent))
            wiersze[tabela] = con.execute(f"SELECT count(*) FROM {tabela}").fetchone()[0]
    finally:
        con.close()
    # Stary plik WAL należy do starej bazy; zostawiony obok nowej zostałby do niej dopisany przy otwarciu.
    Path(f"{sciezka_bazy}.wal").unlink(missing_ok=True)
    robocza.replace(sciezka_bazy)
    return wiersze


def _pliki_parquet(katalog_danych: Path) -> dict[str, Path]:
    pliki: dict[str, Path] = {}
    for plik in sorted(katalog_danych.rglob("*.parquet")):
        if plik.stem in pliki:
            raise ValueError(f"Dwa pliki dają tabelę {plik.stem}: {pliki[plik.stem]} i {plik}")
        pliki[plik.stem] = plik
    return pliki


def _skomentuj(con, nazwa: str, tabela: str, zrodlo: Path) -> None:
    opis = f"Kopia {zrodlo.as_posix()} (eksport 2026-09-30)."
    if nazwa in ZAMKNIETE:
        opis += " " + ZAMKNIETE[nazwa]
    con.execute(f"COMMENT ON TABLE {tabela} IS {_tekst(opis)}")
    if nazwa in SCIEZKI_PLIKOW:
        con.execute(f"COMMENT ON COLUMN {tabela}.sciezka IS {_tekst(KOMENTARZ_SCIEZKI)}")
    for (tabela_komentarza, kolumna), komentarz in KOMENTARZE_KOLUMN.items():
        if tabela_komentarza == nazwa:
            con.execute(f"COMMENT ON COLUMN {tabela}.{kolumna} IS {_tekst(komentarz)}")


def _usun_baze(sciezka: Path) -> None:
    sciezka.unlink(missing_ok=True)
    Path(f"{sciezka}.wal").unlink(missing_ok=True)


def _tekst(wartosc: str) -> str:
    return "'" + wartosc.replace("'", "''") + "'"


if __name__ == "__main__":
    for tabela, liczba in zbuduj_baze(KATALOG_DANYCH, SCIEZKA_BAZY).items():
        print(f"{tabela}: {liczba} wierszy")
