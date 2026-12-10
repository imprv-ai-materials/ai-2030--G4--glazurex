"""Ustawienia stacji wizyjnej na sortowni ze zmiennych środowiskowych (Docker: `compose.yaml` obok).

| Zmienna | Domyślnie | Co znaczy |
|---|---|---|
| `GLAZUREX_STACJA` | `sortownia` | nazwa stacji w wynikach i na serwerze (np. `sortownia-l1`) |
| `GLAZUREX_SORTOWNIA_DANE` | `edge/sortownia/dane` | katalog na bazę SQLite i zdjęcia niepewne (w Dockerze `/dane`) |
| `GLAZUREX_WERSJA_WAD` | `v4_onnx` | wersja modelu z `api/api/ai/wady_model/versions/` (musi mieć ONNX i Grad-CAM) |
| `GLAZUREX_ARTEFAKTY_MODELU` | artefakty wersji | inny katalog z plikiem ONNX i `artefakty.json` (testy) |
| `GLAZUREX_ZALOZENIA_JAKOSCI` | `jakosc_bc/zalozenia.yaml` | plik z progiem P(ok) do kontrolera |
| `GLAZUREX_WATKI` | `4` | wątki ONNX Runtime na jedno zdjęcie |
| `GLAZUREX_SORTOWNIA_TOKEN` | brak | gdy ustawiony, `/sync/*` wymaga nagłówka `X-Token` z tą wartością |
| `GLAZUREX_SORTOWNIA_PORT` | `8104` | port serwisu |
"""

import os
from dataclasses import dataclass
from pathlib import Path

KATALOG_GLOWNY = Path(__file__).resolve().parents[2]
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "jakosc_bc" / "zalozenia.yaml"


@dataclass(frozen=True)
class Ustawienia:
    stacja: str = "sortownia"
    katalog_danych: Path = KATALOG_GLOWNY / "edge" / "sortownia" / "dane"
    wersja_modelu: str = "v4_onnx"
    katalog_artefaktow: Path | None = None
    zalozenia: Path = ZALOZENIA
    watki: int = 4
    token: str | None = None
    port: int = 8104

    @classmethod
    def ze_srodowiska(cls) -> "Ustawienia":
        e = os.environ
        artefakty = e.get("GLAZUREX_ARTEFAKTY_MODELU")
        return cls(
            stacja=e.get("GLAZUREX_STACJA", cls.stacja),
            katalog_danych=Path(e.get("GLAZUREX_SORTOWNIA_DANE", str(cls.katalog_danych))),
            wersja_modelu=e.get("GLAZUREX_WERSJA_WAD", cls.wersja_modelu),
            katalog_artefaktow=Path(artefakty) if artefakty else None,
            zalozenia=Path(e.get("GLAZUREX_ZALOZENIA_JAKOSCI", str(cls.zalozenia))),
            watki=int(e.get("GLAZUREX_WATKI", cls.watki)),
            token=e.get("GLAZUREX_SORTOWNIA_TOKEN") or None,
            port=int(e.get("GLAZUREX_SORTOWNIA_PORT", cls.port)),
        )
