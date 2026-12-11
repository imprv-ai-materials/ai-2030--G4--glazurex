"""Połączenia z bazami DuckDB w katalogu głównym repozytorium.

- `glazurex.duckdb` (`polacz`): dane z `data/` i tabele pochodne; budowa od zera usuwa plik razem z tabelami pochodnymi.
- `ryzyko_operacje.duckdb` (`polacz_operacje`): dane, które powstają w pracy zespołu ryzyka i nie dają się odtworzyć
  z `data/`: kolejka analityka dnia, decyzje analityków (etykiety do retreningu) i raporty dojrzałości etykiet.
  Osobny plik, bo budowa `glazurex.duckdb` od zera nie może ich skasować, a zapis z API nie może blokować bazy
  analitycznej. Plik powstaje przy pierwszym połączeniu; jest poza gitem. `GLAZUREX_OPERACJE` wskazuje inny plik
  (np. kopię do próby panelu, żeby próbne decyzje nie trafiły do etykiet).
- `jakosc_operacje.duckdb` (`polacz_jakosc`): dane pracy działu jakości, których nie da się odtworzyć z `data/`:
  oceny puli zdjęć w kolejnych rundach active learningu, zdjęcia wysłane do oceny w Label Studio i oceny odczytane
  z Label Studio (etykiety do douczania modelu wad). Ten sam powód osobnego pliku co wyżej; `GLAZUREX_JAKOSC_OPERACJE`
  wskazuje inny plik (np. do testów).
- `doki_operacje.duckdb` (`polacz_doki`): dane pracy ludzi przy dokach, których nie da się odtworzyć z `data/`:
  korekty magazynierów z ekranu przy doku i kolejka dogrywania danych do anotacji. Ten sam powód osobnego pliku co
  wyżej; `GLAZUREX_DOKI_OPERACJE` wskazuje inny plik.
"""

import os
from pathlib import Path

import duckdb

KATALOG_GLOWNY = Path(__file__).resolve().parents[4]
KATALOG_DANYCH = KATALOG_GLOWNY / "data"
SCIEZKA_BAZY = KATALOG_GLOWNY / "glazurex.duckdb"
SCIEZKA_OPERACJI = Path(os.environ.get("GLAZUREX_OPERACJE") or KATALOG_GLOWNY / "ryzyko_operacje.duckdb")
SCIEZKA_JAKOSCI = Path(os.environ.get("GLAZUREX_JAKOSC_OPERACJE") or KATALOG_GLOWNY / "jakosc_operacje.duckdb")
SCIEZKA_DOKOW = KATALOG_GLOWNY / "doki_operacje.duckdb"


def polacz(sciezka_bazy: Path = SCIEZKA_BAZY, tylko_odczyt: bool = True) -> duckdb.DuckDBPyConnection:
    """Otwiera bazę; domyślnie tylko do odczytu, żeby analiza nie mogła zmienić tabel skopiowanych z data/."""
    if tylko_odczyt and not sciezka_bazy.exists():
        raise FileNotFoundError(
            f"Brak bazy {sciezka_bazy}. Zbuduj ją z katalogu głównego: "
            "PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy"
        )
    return duckdb.connect(str(sciezka_bazy), read_only=tylko_odczyt)


def polacz_operacje(sciezka: Path = SCIEZKA_OPERACJI, tylko_odczyt: bool = False) -> duckdb.DuckDBPyConnection:
    """Baza operacyjna zespołu ryzyka, domyślnie do zapisu.

    W jednym procesie połączenia z tym plikiem muszą mieć ten sam tryb, więc API i funkcje Inngest zawsze piszą.
    `tylko_odczyt=True` jest dla osobnego procesu, który tylko czyta (np. retrening); gdy pliku nie ma, zwraca None.
    """
    if tylko_odczyt:
        return duckdb.connect(str(sciezka), read_only=True) if Path(sciezka).exists() else None
    return duckdb.connect(str(sciezka), read_only=False)


def polacz_jakosc(sciezka: Path | None = None, tylko_odczyt: bool = False) -> duckdb.DuckDBPyConnection | None:
    """Baza operacyjna działu jakości, domyślnie do zapisu; `tylko_odczyt=True` jak w `polacz_operacje`.

    Ścieżkę czytamy przy każdym wywołaniu (`GLAZUREX_JAKOSC_OPERACJE`), żeby proces potomny (douczanie) i testy
    mogły wskazać inny plik.
    """
    sciezka = Path(sciezka or os.environ.get("GLAZUREX_JAKOSC_OPERACJE") or SCIEZKA_JAKOSCI)
    if tylko_odczyt:
        return duckdb.connect(str(sciezka), read_only=True) if sciezka.exists() else None
    return duckdb.connect(str(sciezka), read_only=False)


def polacz_doki(sciezka: Path | None = None, tylko_odczyt: bool = False) -> duckdb.DuckDBPyConnection | None:
    """Baza pracy ludzi przy dokach (korekty magazynierów, kolejka dogrywania), domyślnie do zapisu.

    Ścieżkę czytamy przy każdym wywołaniu (`GLAZUREX_DOKI_OPERACJE`), żeby testy mogły wskazać inny plik.
    """
    sciezka = Path(sciezka or os.environ.get("GLAZUREX_DOKI_OPERACJE") or SCIEZKA_DOKOW)
    if tylko_odczyt:
        return duckdb.connect(str(sciezka), read_only=True) if sciezka.exists() else None
    return duckdb.connect(str(sciezka), read_only=False)
