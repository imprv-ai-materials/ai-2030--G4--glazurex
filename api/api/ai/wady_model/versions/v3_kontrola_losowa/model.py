"""Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`): jak `v3_aktywne_uczenie`, ale zdjęcia do oceny losowane.

Wersja kontrolna active learningu: ta sama pętla, te same 3 rundy po 100 zdjęć, ta sama ocena w Label Studio
i to samo douczanie (`versions/v3_aktywne_uczenie/trening.py`); jedyna różnica to wybór zdjęć: 100 losowych spośród
zdjęć puli spoza partii test_B, jeszcze niewybranych w tym przebiegu (ziarno losowania: 2026, ziarno uczenia, runda).
Różnica między v3 a tą wersją mierzy więc sam wybór po entropii. Układ artefaktów jak w v3.
"""

from pathlib import Path

import torch

from api.ai.wady_model.versions.v2_augmentacja import model as v2
from api.ai.wady_model.versions.v3_aktywne_uczenie.model import POLECENIE

NAZWA = "Wady płytek v3, kontrola losowa"
OPIS = (
    "Kontrola active learningu: jak v3, ale w każdej z 3 rund 100 losowych zdjęć puli (spoza partii test_B) ocenia"
    " Halina Mazur w Label Studio; douczanie takie samo (3 epoki całej sieci na rundę, start od v2)."
)
STRATEGIA = "losowo"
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
        if not (katalog / "model.safetensors").exists():
            raise FileNotFoundError(
                f"Brak {katalog / 'model.safetensors'}. Model powstaje w pętli active learningu: "
                + POLECENIE.format(strategia=STRATEGIA, ziarno="0")
            )
        return super(v2.Model, cls).wczytaj(katalog, sciezka_opisu, urzadzenie)
