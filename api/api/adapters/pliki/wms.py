"""Operacje WMS z `data/wms/wms_operacje.parquet` (tylko odczyt): dane, które moduł przy doku dostaje z WMS.

W zakładzie WMS przekazuje modułowi przy doku numer dokumentu, dok, typ operacji i liczby z dokumentu, gdy otwiera
operację. W symulacji moduł czyta je z lokalnej kopii eksportu WMS (`GLAZUREX_WMS_OPERACJE`, domyślnie plik z `data/`).
Moduł niczego tu nie zapisuje (CLAUDE.md, zasada 1). Zwracamy też wpis magazyniera (`palety_wpisane`,
`kartony_wpisane`), ale licznik porównujemy z dokumentem (`*_wg_dokumentu`).
"""

import os
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

from api.adapters.db.polaczenie import KATALOG_GLOWNY

PLIK = KATALOG_GLOWNY / "data" / "wms" / "wms_operacje.parquet"
KOLUMNY = (
    "nr_operacji",
    "nr_dokumentu",
    "typ",
    "id_doku",
    "id_przewoznika",
    "data_czas_start",
    "data_czas_koniec",
    "palety_wg_dokumentu",
    "kartony_wg_dokumentu",
    "palety_wpisane",
    "kartony_wpisane",
    "id_klipu",
)


def sciezka() -> Path:
    return Path(os.environ.get("GLAZUREX_WMS_OPERACJE") or PLIK)


def operacja(nr_operacji: str) -> dict | None:
    """Jedna operacja WMS (słownik kolumn `KOLUMNY`) albo None, gdy pliku albo operacji nie ma."""
    plik = sciezka()
    if not plik.exists():
        return None
    tabela = pq.read_table(plik, columns=list(KOLUMNY), filters=[("nr_operacji", "=", str(nr_operacji))])
    if tabela.num_rows == 0:
        return None
    wiersz = tabela.slice(0, 1).to_pylist()[0]
    for k in ("data_czas_start", "data_czas_koniec"):
        if wiersz.get(k) is not None:
            wiersz[k] = wiersz[k].isoformat()
    return wiersz


SPORY = KATALOG_GLOWNY / "data" / "wms" / "wms_spory.parquet"


def spory() -> pd.DataFrame:
    """Wszystkie spory z przewoźnikami (`wms_spory`, stan na eksport: spory w toku bez noty i daty rozstrzygnięcia)."""
    return pq.read_table(SPORY).to_pandas()
