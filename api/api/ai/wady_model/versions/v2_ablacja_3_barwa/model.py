"""Wady płytek v2, ablacja 3 (`v2_ablacja_3_barwa`): normalizacja, podmiana taśmy, barwa i jasność.

Wariant ablacji Wad płytek v2 (docs/c3_skrot.md, tabela ablacji): jak ablacja 2 i do tego temperatura barwowa i jasność
poza odchylka_odcienia, zwykłe tasowanie. Sieć, schemat uczenia, wejście przy ocenie (normalizacja kartą szarości z
zapasem) i zapis artefaktów jak w `versions/v2_augmentacja`; uczenie: `trening.py` obok. Artefakty:
`artefakty/model.safetensors` (ziarno 0) i `artefakty/ziarno_1/` (ziarno 1), poza gitem.
"""

from pathlib import Path

import torch

from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG
from api.ai.wady_model.versions.v2_augmentacja import model as v2

NAZWA = "Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność"
OPIS = (
    "EfficientNet-B0, schemat uczenia v1 i wejście v2; jak ablacja 2 i do tego temperatura barwowa i jasność poza "
    "odchylka_odcienia, zwykłe tasowanie."
)
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"


class Model(v2.Model):
    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie: torch.device | None = None,
    ) -> "Model":
        if not (katalog / PLIK_WAG).exists():
            raise FileNotFoundError(
                f"Brak {katalog / PLIK_WAG}. Wytrenuj wersję z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_3_barwa.trening"
            )
        return super().wczytaj(katalog, sciezka_opisu, urzadzenie)
