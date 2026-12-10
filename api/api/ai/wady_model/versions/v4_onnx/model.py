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

Grad-CAM bez gradientów (`Model.wczytaj(z_gradcam=True)`, dla stacji `edge/sortownia/`). Po warstwie `bn2` sieć ma
już tylko uśrednienie po pikselach (`ReduceMean`) i klasyfikator liniowy (`Gemm`). Dlatego gradient wyniku klasy c
po mapie cech A to w każdym pikselu w_c / (wysokość × szerokość). Grad-CAM warstwy `bn2` (waga kanału k = średni
gradient, potem ReLU z sumy ważonej map) liczy się więc dokładnie z samej mapy cech i wag klasyfikatora. To ta sama
warstwa co w docs/c3_gradcam.md. Model z Grad-CAM czyta ten sam plik ONNX (ta sama suma SHA-256), ale sesja dostaje
mapę cech jako drugie wyjście. Domyślne wczytanie (bez Grad-CAM) się nie zmienia.
"""

import hashlib
import json
from collections.abc import Sequence
from dataclasses import dataclass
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


@dataclass(frozen=True)
class Glowica:
    """Ostatnia mapa cech przed uśrednianiem (warstwa `bn2`) i wagi klasyfikatora liniowego za nią."""

    tensor_cech: str
    wagi: np.ndarray  # (klasy, kanały)
    wyraz_wolny: np.ndarray  # (klasy,)


def znajdz_glowice(graf) -> Glowica:
    """Głowica z grafu ONNX: `Gemm` (transB = 1) liczący `WYJSCIE` ← spłaszczenie ← `ReduceMean` / `GlobalAveragePool`.

    Inny układ grafu to błąd, a nie cicha zgoda: wtedy Grad-CAM z samej mapy cech nie byłby dokładny.
    """
    from onnx import helper, numpy_helper

    wytworcy = {wyjscie: wezel for wezel in graf.node for wyjscie in wezel.output}
    inicjalizatory = {i.name: i for i in graf.initializer}
    gemm = wytworcy.get(WYJSCIE)
    atrybuty = {a.name: helper.get_attribute_value(a) for a in gemm.attribute} if gemm is not None else {}
    if gemm is None or gemm.op_type != "Gemm" or atrybuty.get("transB") != 1 or atrybuty.get("transA", 0) != 0:
        raise ValueError(f"Wyjście {WYJSCIE} nie pochodzi z Gemm(transB=1): Grad-CAM bez gradientów nie zadziała.")
    x = gemm.input[0]
    while x in wytworcy and wytworcy[x].op_type in ("Reshape", "Flatten", "Squeeze"):
        x = wytworcy[x].input[0]
    if x not in wytworcy or wytworcy[x].op_type not in ("ReduceMean", "GlobalAveragePool"):
        raise ValueError("Przed klasyfikatorem nie ma uśredniania po pikselach: Grad-CAM bez gradientów nie zadziała.")
    return Glowica(
        tensor_cech=wytworcy[x].input[0],
        wagi=numpy_helper.to_array(inicjalizatory[gemm.input[1]]).astype(np.float32),
        wyraz_wolny=numpy_helper.to_array(inicjalizatory[gemm.input[2]]).astype(np.float32),
    )


def mapa_gradcam(cechy: np.ndarray, wagi_klasy: np.ndarray) -> np.ndarray:
    """Grad-CAM jednej klasy z mapy cech (kanały × wys. × szer.), w [0, 1] jak `scale_cam_image` w pytorch-grad-cam.

    Waga kanału = średni gradient wyniku klasy po mapie = w_k / (wys. × szer.); mapa = ReLU(Σ_k waga_k · A_k), potem
    odjęcie minimum i podzielenie przez (maksimum + 1e-7). Rozmiar zostaje rozmiarem mapy cech (10 × 10 dla 320 px).
    """
    kanaly, wys, szer = cechy.shape
    mapa = np.maximum(np.tensordot(wagi_klasy / (wys * szer), cechy, axes=1), 0)
    mapa = mapa - mapa.min()
    return (mapa / (1e-7 + mapa.max())).astype(np.float32)


class Model(ModelWad):
    klasy = KLASY_WERSJI

    def __init__(self, sesja: ort.InferenceSession, wariant: str, glowica: Glowica | None = None) -> None:
        self.sesja = sesja
        self.wariant = wariant
        self.glowica = glowica

    def logity(self, wejscie: np.ndarray) -> np.ndarray:
        """Logity dla jednego przygotowanego zdjęcia (3 × 320 × 320) albo partii (n × 3 × 320 × 320), po jednym."""
        x = wejscie[None] if wejscie.ndim == 3 else wejscie
        return np.concatenate([self.sesja.run([WYJSCIE], {WEJSCIE: x[i : i + 1]})[0] for i in range(len(x))])

    def prawdopodobienstwa(self, zdjecia: Sequence[np.ndarray]) -> np.ndarray:
        if len(zdjecia) == 0:
            return np.zeros((0, len(self.klasy)), dtype=np.float32)
        return softmax(np.stack([self.logity(przygotuj(z))[0] for z in zdjecia]))

    def ocen_z_cechami(self, zdjecie: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """p klas (len(klasy),) i mapa cech `bn2` (kanały × wys. × szer.) jednego zdjęcia RGB, jednym przebiegiem."""
        if self.glowica is None:
            raise ValueError("Model wczytany bez Grad-CAM: użyj Model.wczytaj(z_gradcam=True).")
        logity, cechy = self.sesja.run([WYJSCIE, self.glowica.tensor_cech], {WEJSCIE: przygotuj(zdjecie)[None]})
        return softmax(logity)[0], cechy[0]

    def gradcam(self, cechy: np.ndarray, klasa: str) -> np.ndarray:
        """Grad-CAM warstwy `bn2` dla `klasa` (rozmiar mapy cech, wartości w [0, 1])."""
        return mapa_gradcam(cechy, self.glowica.wagi[self.klasy.index(klasa)])

    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie=None,
        wariant: str = WYBRANY,
        watki: int = WATKI,
        z_gradcam: bool = False,
    ) -> "Model":
        """Wariant `wariant` z artefaktów, po sprawdzeniu sumy SHA-256 (`urzadzenie` ignorowane: zawsze CPU).

        `z_gradcam=True`: ten sam plik, ale sesja ma drugie wyjście z mapą cech `bn2` (`ocen_z_cechami`, `gradcam`).
        """
        plik = katalog / PLIKI[wariant]
        if not plik.exists():
            raise FileNotFoundError(
                f"Brak {plik}. Eksport z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v4_onnx.eksport"
            )
        tresc = plik.read_bytes()
        opis = json.loads(sciezka_opisu.read_text(encoding="utf-8"))
        if hashlib.sha256(tresc).hexdigest() != opis["pliki"][PLIKI[wariant]]["sha256"]:
            raise ValueError(f"{plik} ma inną sumę SHA-256 niż w {sciezka_opisu}: to nie jest zapisany model wersji.")
        opcje, dostawcy = opcje_sesji(watki), ["CPUExecutionProvider"]
        if not z_gradcam:
            return cls(ort.InferenceSession(tresc, sess_options=opcje, providers=dostawcy), wariant)
        import onnx

        proto = onnx.load_model_from_string(tresc)
        glowica = znajdz_glowice(proto.graph)
        proto.graph.output.append(onnx.helper.make_tensor_value_info(glowica.tensor_cech, onnx.TensorProto.FLOAT, None))
        sesja = ort.InferenceSession(proto.SerializeToString(), sess_options=opcje, providers=dostawcy)
        return cls(sesja, wariant, glowica)
