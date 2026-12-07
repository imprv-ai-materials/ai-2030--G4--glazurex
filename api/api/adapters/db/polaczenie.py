"""Połączenie z bazą `glazurex.duckdb` w katalogu głównym repozytorium."""

from pathlib import Path

import duckdb

KATALOG_GLOWNY = Path(__file__).resolve().parents[4]
KATALOG_DANYCH = KATALOG_GLOWNY / "data"
SCIEZKA_BAZY = KATALOG_GLOWNY / "glazurex.duckdb"


def polacz(sciezka_bazy: Path = SCIEZKA_BAZY, tylko_odczyt: bool = True) -> duckdb.DuckDBPyConnection:
    """Otwiera bazę; domyślnie tylko do odczytu, żeby analiza nie mogła zmienić tabel skopiowanych z data/."""
    if tylko_odczyt and not sciezka_bazy.exists():
        raise FileNotFoundError(
            f"Brak bazy {sciezka_bazy}. Zbuduj ją z katalogu głównego: "
            "PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy"
        )
    return duckdb.connect(str(sciezka_bazy), read_only=tylko_odczyt)
