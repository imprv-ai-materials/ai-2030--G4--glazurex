"""Wady płytek v4, ONNX (`v4_onnx`): `v3_al` (ziarno 0) wyeksportowany do ONNX dla stacji wizyjnej na sortowni.

Sieć i wagi są te same co w `versions/v3_al`: EfficientNet-B0 z 7 klasami (`KLASY` i `naklucie_szkliwa`). W ONNX jest
tylko sieć (wejście `wejscie`: 1 × 3 × 320 × 320 float32, wyjście `logity`: 1 × 7). Przygotowanie zdjęcia zostaje
w kodzie przed modelem (`przygotuj`). To ta sama normalizacja co w treningu v2 i v3: rozmiar stacji, karta szarości
z zapasem (`kolor.normalizuj_z_zapasem`), skala karty 118, normalizacja ImageNet. Kod jest w numpy, bez PyTorch,
żeby stacja potrzebowała tylko numpy, Pillow i ONNX Runtime. Softmax liczymy w numpy.

Artefakty (`artefakty/`, poza gitem; sumy SHA-256 w `artefakty.json`) tworzy `eksport.py` obok:
- `model_fp32.onnx`: eksport sieci bez zmian;
- `model_int8.onnx`: statyczna kwantyzacja int8 w ONNX Runtime (QDQ, wagi per kanał), kalibrowana na 200 zdjęciach
  części uczącej treningu, po 100 z każdego oświetlenia.
`WYBRANY` to wariant, który idzie na linię, wybrany regułą z docs/c3_edge.md na walidacji: int8 tylko wtedy, gdy
traci najwyżej 1 pp accuracy wobec fp32 i nie gubi żadnej wady krytycznej. Drugi wariant zostaje w artefaktach do
porównania (`porownanie.py`, klucz `v4_onnx_<wariant>`).
"""

import hashlib
import json
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import onnxruntime as ort
from PIL import Image

from api.ai.wady_model import kolor
from api.ai.wady_model.base import KLASY, ROZMIAR_WEJSCIA, ModelWad

NAZWA = "Wady płytek v4, ONNX"
OPIS = (
    "v3_al (ziarno 0, 7 klas z nakłuciem szkliwa) wyeksportowany do ONNX; przygotowanie zdjęcia (karta szarości"
    " z zapasem, ImageNet) w numpy przed modelem; wariant fp32 albo statyczna kwantyzacja int8 w ONNX Runtime (QDQ,"
    " wagi per kanał, kalibracja na 200 zdjęciach części uczącej, po 100 z każdego oświetlenia)"
)
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"
KLASY_WERSJI: tuple[str, ...] = (*KLASY, "naklucie_szkliwa")
PLIKI = {"fp32": "model_fp32.onnx", "int8": "model_int8.onnx"}
# Decyzja z walidacji (docs/c3_edge.md, E2 obalił): int8 traci 36,06 pp accuracy i gubi 6 wad krytycznych, więc fp32.
WYBRANY = "fp32"
WATKI = 4
WEJSCIE, WYJSCIE = "wejscie", "logity"
# te same liczby co `dane.SREDNIA_IMAGENET` i `dane.ODCHYLENIE_IMAGENET` (sprawdza test), bez importu PyTorch
SREDNIA_IMAGENET = np.array([0.485, 0.456, 0.406], dtype=np.float32).reshape(3, 1, 1)
ODCHYLENIE_IMAGENET = np.array([0.229, 0.224, 0.225], dtype=np.float32).reshape(3, 1, 1)


def do_rozmiaru(obraz: np.ndarray) -> np.ndarray:
    """Zdjęcie w rozmiarze stacji (320 × 320), jak `v2_augmentacja.model.do_rozmiaru`."""
    if obraz.shape[:2] == (ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA):
        return obraz
    return np.asarray(Image.fromarray(obraz).resize((ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA), Image.Resampling.BILINEAR))


def przygotuj(obraz: np.ndarray) -> np.ndarray:
    """Wejście sieci (3 × 320 × 320 float32): to samo co `v2_augmentacja.model.przygotuj`, w numpy."""
    znormalizowane = kolor.normalizuj_z_zapasem(do_rozmiaru(obraz))
    x = znormalizowane.astype(np.float32).transpose(2, 0, 1) * np.float32(kolor.ZAPAS / 255.0)
    return (x - SREDNIA_IMAGENET) / ODCHYLENIE_IMAGENET


def softmax(logity: np.ndarray) -> np.ndarray:
    z = logity - logity.max(axis=1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=1, keepdims=True)


def sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def opcje_sesji(watki: int = WATKI) -> ort.SessionOptions:
    """Sesja na CPU: `watki` wątków w obrębie operatora, jeden między operatorami, pełna optymalizacja grafu."""
    opcje = ort.SessionOptions()
    opcje.intra_op_num_threads = watki
    opcje.inter_op_num_threads = 1
    opcje.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    opcje.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
    return opcje


class Model(ModelWad):
    klasy = KLASY_WERSJI

    def __init__(self, sesja: ort.InferenceSession, wariant: str) -> None:
        self.sesja = sesja
        self.wariant = wariant

    def logity(self, wejscie: np.ndarray) -> np.ndarray:
        """Logity dla jednego przygotowanego zdjęcia (3 × 320 × 320) albo partii (n × 3 × 320 × 320), po jednym."""
        x = wejscie[None] if wejscie.ndim == 3 else wejscie
        return np.concatenate([self.sesja.run([WYJSCIE], {WEJSCIE: x[i : i + 1]})[0] for i in range(len(x))])

    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray]) -> np.ndarray:
        if len(zdjecia) == 0:
            return np.zeros((0, len(self.klasy)), dtype=np.float32)
        return softmax(np.stack([self.logity(przygotuj(z))[0] for z in zdjecia]))

    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie=None,
        wariant: str = WYBRANY,
        watki: int = WATKI,
    ) -> "Model":
        """Wariant `wariant` z artefaktów, po sprawdzeniu sumy SHA-256 (`urzadzenie` ignorowane: zawsze CPU)."""
        plik = katalog / PLIKI[wariant]
        if not plik.exists():
            raise FileNotFoundError(
                f"Brak {plik}. Eksport z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v4_onnx.eksport"
            )
        opis = json.loads(sciezka_opisu.read_text(encoding="utf-8"))
        if sha256(plik) != opis["pliki"][PLIKI[wariant]]["sha256"]:
            raise ValueError(f"{plik} ma inną sumę SHA-256 niż w {sciezka_opisu}: to nie jest zapisany model wersji.")
        sesja = ort.InferenceSession(str(plik), sess_options=opcje_sesji(watki), providers=["CPUExecutionProvider"])
        return cls(sesja, wariant)
