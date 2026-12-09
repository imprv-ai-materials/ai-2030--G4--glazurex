"""Wady płytek v2, ablacja 4 (`v2_ablacja_4_balans`): normalizacja, podmiana taśmy, barwa i jasność, balans linii.

Wariant ablacji Wad płytek v2 (docs/c3_skrot.md, tabela ablacji): jak ablacja 3 i do tego próbkowanie z linią 1 w 50%
każdej klasy; od pełnej v2 różni się tylko brakiem odbicia, perspektywy i szumu. Sieć, schemat uczenia, wejście przy
ocenie (normalizacja kartą szarości z zapasem) i zapis artefaktów jak w `versions/v2_augmentacja`; uczenie: `trening.py`
obok. Artefakty: `artefakty/model.safetensors` (ziarno 0) i `artefakty/ziarno_1/` (ziarno 1), poza gitem.
"""

from pathlib import Path

import torch

from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG
from api.ai.wady_model.versions.v2_augmentacja import model as v2

NAZWA = "Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii"
OPIS = (
    "EfficientNet-B0, schemat uczenia v1 i wejście v2; jak ablacja 3 i do tego próbkowanie z linią 1 w 50% każdej "
    "klasy; od pełnej v2 różni się tylko brakiem odbicia, perspektywy i szumu."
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
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_4_balans.trening"
            )
        return super().wczytaj(katalog, sciezka_opisu, urzadzenie)
