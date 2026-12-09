"""Wady płytek v1 (`v1_transfer`): EfficientNet-B0 z wagami ImageNet, douczony na zdjęciach płytek.

Sieć: `efficientnet_b0.ra_in1k` z timm (wagi ImageNet-1k), nowa głowica liniowa na 6 klas z `KLASY` (`base.py`).
Wejście 320 × 320 po normalizacji ImageNet (`ai/wady_model/dane.py`), bez augmentacji. Uczenie: `trening.py` obok
(5 epok samej głowicy, potem 15 epok całej sieci z małym learning rate). Artefakty: `artefakty/model.safetensors`
(wagi, poza gitem, kopia w MLflow) i `artefakty.json` (ustawienia, przebieg uczenia, sumy SHA-256; w gicie).
"""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import timm
import torch
from safetensors.torch import load_file, save_file

from api.ai.wady_model.base import KLASY, ModelWad
from api.ai.wady_model.dane import na_tensor

NAZWA = "Wady płytek v1"
OPIS = (
    "EfficientNet-B0 (timm, wagi ImageNet efficientnet_b0.ra_in1k): 5 epok samej głowicy, potem 15 epok całej sieci"
    " z małym learning rate; wejście 320 × 320, normalizacja ImageNet, bez augmentacji."
)
ARCHITEKTURA = "efficientnet_b0.ra_in1k"
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"
PLIK_WAG = "model.safetensors"


def urzadzenie_domyslne() -> torch.device:
    """MPS na Macu z Apple Silicon, w innym razie CPU."""
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def utworz_siec(wagi_imagenet: bool = True) -> torch.nn.Module:
    """EfficientNet-B0 z głowicą na len(KLASY) klas; `wagi_imagenet=False` nie pobiera wag (do wczytania artefaktów)."""
    return timm.create_model(ARCHITEKTURA, pretrained=wagi_imagenet, num_classes=len(KLASY))


def sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


class Model(ModelWad):
    def __init__(self, siec: torch.nn.Module, urzadzenie: torch.device | None = None) -> None:
        self.urzadzenie = urzadzenie or urzadzenie_domyslne()
        self.siec = siec.to(self.urzadzenie)

    @torch.no_grad()
    def logity(self, wejscie: torch.Tensor) -> torch.Tensor:
        self.siec.eval()
        return self.siec(wejscie.to(self.urzadzenie)).float().cpu()

    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray], rozmiar_partii: int = 32) -> np.ndarray:
        wyniki = []
        for start in range(0, len(zdjecia), rozmiar_partii):
            partia = torch.stack([na_tensor(z) for z in zdjecia[start : start + rozmiar_partii]])
            wyniki.append(torch.softmax(self.logity(partia), dim=1).numpy())
        return np.concatenate(wyniki) if wyniki else np.zeros((0, len(KLASY)), dtype=np.float32)

    def zapisz(self, katalog: Path, opis: dict, sciezka_opisu: Path) -> dict:
        """Zapisuje wagi (`model.safetensors`) i opis z sumą SHA-256 w `sciezka_opisu`."""
        katalog.mkdir(parents=True, exist_ok=True)
        wagi = {k: v.detach().cpu().contiguous() for k, v in self.siec.state_dict().items()}
        save_file(wagi, str(katalog / PLIK_WAG))
        plik = katalog / PLIK_WAG
        opis = {
            **opis,
            "pliki": {PLIK_WAG: {"bajty": plik.stat().st_size, "sha256": sha256(plik)}},
        }
        sciezka_opisu.write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return opis

    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie: torch.device | None = None,
    ) -> "Model":
        plik = katalog / PLIK_WAG
        if not plik.exists():
            raise FileNotFoundError(
                f"Brak {plik}. Wytrenuj wersję z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_transfer.trening"
            )
        opis = json.loads(sciezka_opisu.read_text(encoding="utf-8"))
        if sha256(plik) != opis["pliki"][PLIK_WAG]["sha256"]:
            raise ValueError(f"{plik} ma inną sumę SHA-256 niż w {sciezka_opisu}: to nie jest zapisany model wersji.")
        siec = utworz_siec(wagi_imagenet=False)
        siec.load_state_dict(load_file(str(plik)))
        return cls(siec, urzadzenie)
