"""Wady płytek v1, sama głowica (`v1_linear_probe`): EfficientNet-B0 z wagami ImageNet, uczona tylko warstwa liniowa.

To pierwsza faza uczenia `v1_transfer` zapisana jako osobny model: te same zdjęcia, podział, ziarno i ustawienia, ale
tylko 5 epok samej głowicy (warstwa liniowa 1280 → 6), bez douczania reszty sieci. Reszta sieci ma wagi i statystyki
BatchNorm z ImageNet. Sieć, wejście i zapis artefaktów są takie same jak w `versions/v1_transfer/model.py`; uczenie:
`trening.py` obok.
"""

from pathlib import Path

import torch

from api.ai.wady_model.versions.v1_transfer import model as v1_transfer

NAZWA = "Wady płytek v1, sama głowica"
OPIS = (
    "EfficientNet-B0 (timm, wagi ImageNet efficientnet_b0.ra_in1k) z zamrożoną siecią: 5 epok samej głowicy, bez"
    " douczania reszty sieci; wejście 320 × 320, normalizacja ImageNet, bez augmentacji (pierwsza faza v1_transfer)."
)
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"


class Model(v1_transfer.Model):
    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie: torch.device | None = None,
    ) -> "Model":
        if not (katalog / v1_transfer.PLIK_WAG).exists():
            raise FileNotFoundError(
                f"Brak {katalog / v1_transfer.PLIK_WAG}. Wytrenuj wersję z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_linear_probe.trening"
            )
        return super().wczytaj(katalog, sciezka_opisu, urzadzenie)
