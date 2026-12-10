"""Ustawienia modułu przy doku ze zmiennych środowiskowych.

- `GLAZUREX_MODUL_DOKU` (domyślnie `dok-modul`): nazwa modułu w wynikach i na serwerze, znaki `[A-Za-z0-9_-]`.
- `GLAZUREX_DOK_DANE` (`edge/dok/dane`): katalog na bazę SQLite, klatki dowodowe i kolaże.
- `GLAZUREX_DOK_WATKI` (`2`): wątki ONNX Runtime na operację (moduł na 2 doki z 4 rdzeniami, docs/c4_edge.md).
- `GLAZUREX_DOK_ZALOZENIA` (`doki_bc/zalozenia.yaml`): ustawienia licznika (`licznik_v3.linia_z_kierunkiem`) i próg
  niezgodności (`niezgodnosc_z_dokumentem.prog_sztuk`).
- `GLAZUREX_DOK_LINIE` (brak): plik YAML z linią liczącą każdego doku (`<id_doku>: {x1, y1, x2, y2,
  kierunek_do_hali, rozmiar}`).
- `GLAZUREX_DOK_TOKEN` (brak): gdy ustawiony, `/sync/*` wymaga nagłówka `X-Token` z tą wartością.
- `GLAZUREX_DOK_PORT` (`8105`): port serwisu.
- `GLAZUREX_WMS_OPERACJE` (`data/wms/wms_operacje.parquet`): lokalna kopia operacji WMS (adapter `pliki/wms.py`).
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path

KATALOG_GLOWNY = Path(__file__).resolve().parents[2]
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"
POPRAWNA_NAZWA = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@dataclass(frozen=True)
class Ustawienia:
    modul: str = "dok-modul"
    katalog_danych: Path = KATALOG_GLOWNY / "edge" / "dok" / "dane"
    watki: int = 2
    zalozenia: Path = ZALOZENIA
    linie: Path | None = None
    token: str | None = None
    port: int = 8105

    def __post_init__(self) -> None:
        if not POPRAWNA_NAZWA.match(self.modul):
            raise ValueError(f"Nazwa modułu {self.modul!r} spoza [A-Za-z0-9_-]")

    @classmethod
    def ze_srodowiska(cls) -> "Ustawienia":
        e = os.environ
        linie = e.get("GLAZUREX_DOK_LINIE")
        return cls(
            modul=e.get("GLAZUREX_MODUL_DOKU", cls.modul),
            katalog_danych=Path(e.get("GLAZUREX_DOK_DANE", str(cls.katalog_danych))),
            watki=int(e.get("GLAZUREX_DOK_WATKI", cls.watki)),
            zalozenia=Path(e.get("GLAZUREX_DOK_ZALOZENIA", str(cls.zalozenia))),
            linie=Path(linie) if linie else None,
            token=e.get("GLAZUREX_DOK_TOKEN") or None,
            port=int(e.get("GLAZUREX_DOK_PORT", cls.port)),
        )
