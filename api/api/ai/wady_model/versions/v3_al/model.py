"""Wady płytek v3, nakłucie szkliwa (`v3_al`): v3 (`v3_aktywne_uczenie`) z nową, siódmą klasą `naklucie_szkliwa`.

Klasa dodana protokołem nowej klasy (docs/c3_nowa_wada.md) jako kandydat: definicja w `base.NOWE_KLASY`, czeka na
zatwierdzenie Grzegorza Lisa. Sieć, wejście (normalizacja kartą szarości z zapasem) i ocena jak w v2 i v3; inna jest
tylko głowica: 7 wyjść w kolejności `klasy` (`KLASY` i na końcu `naklucie_szkliwa`), więc `prawdopodobienstwa` zwraca
tablicę (n, 7). Przebieg z ziarnem 0 startuje od `v3_aktywne_uczenie` z ziarnem 0, z ziarnem 1 od ziarna 1
(`trening.py` obok). Artefakty: `artefakty/model.safetensors` z `artefakty.json` (w gicie), ziarno 1:
`artefakty/ziarno_1/`.
"""

import json
from pathlib import Path

import timm
import torch
from safetensors.torch import load_file

from api.ai.wady_model.base import KLASY
from api.ai.wady_model.versions.v1_transfer.model import ARCHITEKTURA, PLIK_WAG, sha256
from api.ai.wady_model.versions.v2_augmentacja import model as v2

NAZWA = "Wady płytek v3, nakłucie szkliwa"
OPIS = (
    "v3 (active learning, ziarno jak przebieg) z siódmą klasą naklucie_szkliwa (kandydat, czeka na zatwierdzenie):"
    " nowy wiersz głowicy, 3 epoki samej głowicy i 3 epoki całej sieci na części uczącej, ocenach z rund active"
    " learningu tego ziarna i ocenach z rund celowanych i kontrolnych (stare klasy bez partii test_B), nakłucia to"
    " `inna_wada` Haliny z linii 3 od 2026-08-01; bez partii test_nowa i partii walidacyjnych nakłucia."
)
NOWA_KLASA = "naklucie_szkliwa"
KLASY_WERSJI: tuple[str, ...] = (*KLASY, NOWA_KLASA)
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"


def utworz_siec() -> torch.nn.Module:
    """EfficientNet-B0 z głowicą na 7 klas, bez pobierania wag (do wczytania artefaktów)."""
    return timm.create_model(ARCHITEKTURA, pretrained=False, num_classes=len(KLASY_WERSJI))


class Model(v2.Model):
    klasy = KLASY_WERSJI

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
                f"Brak {plik}. Douczanie z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_al.trening --ziarno 0"
            )
        opis = json.loads(sciezka_opisu.read_text(encoding="utf-8"))
        if sha256(plik) != opis["pliki"][PLIK_WAG]["sha256"]:
            raise ValueError(f"{plik} ma inną sumę SHA-256 niż w {sciezka_opisu}: to nie jest zapisany model wersji.")
        siec = utworz_siec()
        siec.load_state_dict(load_file(str(plik)))
        return cls(siec, urzadzenie)
