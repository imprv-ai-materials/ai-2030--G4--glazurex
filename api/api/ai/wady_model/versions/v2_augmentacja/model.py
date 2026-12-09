"""Wady płytek v2 (`v2_augmentacja`): EfficientNet-B0 jak v1, uczony na zdjęciach znormalizowanych kartą szarości,
z augmentacją i próbkowaniem wyrównującym udział linii 1 w każdej klasie.

Sieć, schemat uczenia i zapis artefaktów jak w `versions/v1_transfer` (5 epok samej głowicy, potem 15 epok całej
sieci; `trening.py` obok). Różni się wejście: zdjęcie najpierw przechodzi `kolor.normalizuj_z_zapasem` (każdy kanał R,
G, B przeskalowany tak, żeby karta szarości miała 118 / 2, bez przycinania jasnych płytek), a przy zamianie na tensor
wartości mnożymy przez `kolor.ZAPAS`, więc sieć widzi skalę „karta = 118” (jasne płytki pod ciepłym światłem powyżej
255). Potem normalizacja ImageNet jak w v1. Augmentację i próbkowanie opisuje `augmentacja.py`; przy ocenie jest tylko
normalizacja, bez augmentacji. Artefakty: `artefakty/model.safetensors` (poza gitem, kopia w MLflow) i `artefakty.json`.
"""

from collections.abc import Sequence
from pathlib import Path

import numpy as np
import torch
from PIL import Image

from api.ai.wady_model import kolor
from api.ai.wady_model.base import KLASY, ROZMIAR_WEJSCIA
from api.ai.wady_model.dane import ODCHYLENIE_IMAGENET, SREDNIA_IMAGENET
from api.ai.wady_model.versions.v1_transfer import model as v1_transfer

NAZWA = "Wady płytek v2"
OPIS = (
    "EfficientNet-B0 jak v1 (5 epok głowicy, 15 epok całej sieci), ale na zdjęciach znormalizowanych kartą szarości"
    " (bez przycinania do 255), z augmentacją (losowa taśma wokół płytki, temperatura barwowa i jasność poza klasą"
    " odchylka_odcienia, odbicie lewo-prawo, perspektywa ±5°, szum) i próbkowaniem: linia 1 to ok. 50% każdej klasy."
)
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"


def na_tensor_z_zapasem(obraz: np.ndarray) -> torch.Tensor:
    """Zdjęcie po `kolor.normalizuj_z_zapasem` jako tensor 3 × 320 × 320: skala karty 118, normalizacja ImageNet."""
    tensor = torch.from_numpy(np.array(obraz, dtype=np.uint8)).permute(2, 0, 1).float().mul_(kolor.ZAPAS / 255.0)
    srednia = torch.tensor(SREDNIA_IMAGENET).view(3, 1, 1)
    odchylenie = torch.tensor(ODCHYLENIE_IMAGENET).view(3, 1, 1)
    return (tensor - srednia) / odchylenie


def do_rozmiaru(obraz: np.ndarray) -> np.ndarray:
    """Zdjęcie w rozmiarze stacji (320 × 320), bo położenie karty szarości jest podane w pikselach tego kadru."""
    if obraz.shape[:2] == (ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA):
        return obraz
    return np.asarray(Image.fromarray(obraz).resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA), Image.Resampling.BILINEAR))


def przygotuj(obraz: np.ndarray) -> torch.Tensor:
    """Wejście sieci przy ocenie: rozmiar stacji, normalizacja kartą szarości z zapasem, tensor."""
    return na_tensor_z_zapasem(kolor.normalizuj_z_zapasem(do_rozmiaru(obraz)))


class Model(v1_transfer.Model):
    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray], rozmiar_partii: int = 32) -> np.ndarray:
        wyniki = []
        for start in range(0, len(zdjecia), rozmiar_partii):
            partia = torch.stack([przygotuj(z) for z in zdjecia[start : start + rozmiar_partii]])
            wyniki.append(torch.softmax(self.logity(partia), dim=1).numpy())
        return np.concatenate(wyniki) if wyniki else np.zeros((0, len(KLASY)), dtype=np.float32)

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
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_augmentacja.trening"
            )
        return super().wczytaj(katalog, sciezka_opisu, urzadzenie)
