"""Liczenie palet v4: detektor `v2c_grupowy` w ONNX Runtime, bez PyTorch i Ultralytics (raport `docs/c4_edge.md`).

Moduł przy doku potrzebuje tylko numpy, OpenCV i ONNX Runtime. Przygotowanie klatki i NMS odtwarzają to, co robi
Ultralytics 8.4 przy `predict` w PyTorch (`DetektorYolo.wykryj`, `c4_liczenie.ramki_klipu`):
- dopełnienie (letterbox): skala r = min(384 / wysokość, 640 / szerokość), zmiana rozmiaru tylko przy r ≠ 1
  (`cv2.INTER_LINEAR`), szary pasek 114 po równo z obu stron (zaokrąglenie jak w Ultralytics), RGB, /255;
- NMS: kandydat to kotwica, której najwyższy wynik klasy przekracza próg pewności; klasa = ta najwyższa; NMS
  z uwzględnieniem klasy (przesunięcie ramek o klasa × 7680 px, jak `max_wh` w Ultralytics), IoU 0,5, najwyżej
  30 000 kandydatów i 300 ramek;
- ramki wracają do pikseli wejściowej klatki (odjęcie paska, podzielenie przez r, przycięcie do kadru).

`wczytaj(watki=4)`: ONNX Runtime z `intra_op_num_threads = watki`, `inter_op_num_threads = 1`, pełna optymalizacja
grafu, wykonanie sekwencyjne, CPU. `DetektorOnnx.wykryj_z_czasami` zwraca też czas przygotowania, sieci i NMS.
"""

import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

from api.ai.detektor_dok.base import KLASY, Ramka

WERSJA = "v4_onnx"
KATALOG_ARTEFAKTOW = Path(__file__).resolve().parent / "artefakty"
SCIEZKA_MODELU = KATALOG_ARTEFAKTOW / "model.onnx"
ROZMIAR_WEJSCIA = (384, 640)  # wysokość, szerokość
IOU_NMS = 0.5
MAKS_RAMEK = 300
MAKS_KANDYDATOW = 30_000
PRZESUNIECIE_KLASY = 7680.0
SZARY = 114


def dopelnij(obraz_rgb: np.ndarray, rozmiar: tuple[int, int] = ROZMIAR_WEJSCIA) -> tuple[np.ndarray, float, tuple]:
    """Klatka RGB → tensor 1 × 3 × H × W float32 (0-1), skala r i pasek (lewo, góra) jak LetterBox w Ultralytics."""
    h0, w0 = obraz_rgb.shape[:2]
    h, w = rozmiar
    r = min(h / h0, w / w0)
    nowa_w, nowa_h = int(round(w0 * r)), int(round(h0 * r))
    if (nowa_w, nowa_h) != (w0, h0):
        obraz_rgb = cv2.resize(obraz_rgb, (nowa_w, nowa_h), interpolation=cv2.INTER_LINEAR)
    dw, dh = (w - nowa_w) / 2, (h - nowa_h) / 2
    gora, dol = int(round(dh - 0.1)), int(round(dh + 0.1))
    lewo, prawo = int(round(dw - 0.1)), int(round(dw + 0.1))
    if gora or dol or lewo or prawo:
        obraz_rgb = cv2.copyMakeBorder(
            obraz_rgb, gora, dol, lewo, prawo, cv2.BORDER_CONSTANT, value=(SZARY, SZARY, SZARY)
        )
    tensor = np.ascontiguousarray(obraz_rgb.transpose(2, 0, 1)[None], dtype=np.float32)
    tensor *= 1.0 / 255.0
    return tensor, r, (lewo, gora)


def nms(ramki: np.ndarray, wyniki: np.ndarray, iou: float) -> np.ndarray:
    """Zachłanny NMS (jak torchvision.ops.nms): indeksy zachowanych ramek xyxy w kolejności malejącej pewności."""
    kolejnosc = np.argsort(-wyniki, kind="stable")
    x0, y0, x1, y1 = ramki.T
    pola = (x1 - x0) * (y1 - y0)
    zostaja = []
    while kolejnosc.size:
        i = kolejnosc[0]
        zostaja.append(i)
        reszta = kolejnosc[1:]
        szer = np.clip(np.minimum(x1[i], x1[reszta]) - np.maximum(x0[i], x0[reszta]), 0, None)
        wys = np.clip(np.minimum(y1[i], y1[reszta]) - np.maximum(y0[i], y0[reszta]), 0, None)
        czesc = szer * wys
        kolejnosc = reszta[czesc / (pola[i] + pola[reszta] - czesc) <= iou]
    return np.array(zostaja, dtype=int)


def ramki_z_wyjscia(
    wyjscie: np.ndarray, prog: float, r: float, pasek: tuple, ksztalt: tuple[int, int], iou: float = IOU_NMS
) -> np.ndarray:
    """Wyjście sieci 1 × (4 + klasy) × kotwice → tablica n × 6 (x0, y0, x1, y1, pewność, klasa) w pikselach klatki."""
    p = wyjscie[0]
    wyniki_klas = p[4:]
    pewnosc = wyniki_klas.max(axis=0)
    kandydaci = np.nonzero(pewnosc > prog)[0]
    if kandydaci.size == 0:
        return np.zeros((0, 6), dtype=np.float32)
    pewnosc = pewnosc[kandydaci]
    klasa = wyniki_klas[:, kandydaci].argmax(axis=0)
    if kandydaci.size > MAKS_KANDYDATOW:
        najlepsze = np.argsort(-pewnosc, kind="stable")[:MAKS_KANDYDATOW]
        kandydaci, pewnosc, klasa = kandydaci[najlepsze], pewnosc[najlepsze], klasa[najlepsze]
    cx, cy, w, h = p[:4, kandydaci]
    xyxy = np.stack([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], axis=1)
    zostaja = nms(xyxy + (klasa * PRZESUNIECIE_KLASY)[:, None], pewnosc, iou)[:MAKS_RAMEK]
    xyxy, pewnosc, klasa = xyxy[zostaja], pewnosc[zostaja], klasa[zostaja]
    xyxy[:, [0, 2]] = np.clip((xyxy[:, [0, 2]] - pasek[0]) / r, 0, ksztalt[1])
    xyxy[:, [1, 3]] = np.clip((xyxy[:, [1, 3]] - pasek[1]) / r, 0, ksztalt[0])
    return np.column_stack([xyxy, pewnosc, klasa]).astype(np.float32)


class DetektorOnnx:
    """Liczenie palet v4 jako `base.Detektor`: `artefakty/model.onnx` w ONNX Runtime na CPU."""

    def __init__(self, sciezka: Path = SCIEZKA_MODELU, watki: int = 4):
        if not sciezka.exists():
            raise FileNotFoundError(f"Brak modelu {sciezka}: uruchom versions/{WERSJA}/eksport.py")
        opcje = ort.SessionOptions()
        opcje.intra_op_num_threads = watki
        opcje.inter_op_num_threads = 1
        opcje.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
        opcje.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.sesja = ort.InferenceSession(str(sciezka), opcje, providers=["CPUExecutionProvider"])
        self.wejscie = self.sesja.get_inputs()[0].name
        self.wersja = WERSJA
        self.klasy = list(KLASY)
        self.watki = watki

    def wykryj_tablica(self, obraz_rgb: np.ndarray, prog_pewnosci: float = 0.25) -> tuple[np.ndarray, dict]:
        """Ramki n × 6 (x0, y0, x1, y1, pewność, indeks klasy) i czasy etapów w sekundach."""
        t0 = time.perf_counter()
        tensor, r, pasek = dopelnij(obraz_rgb)
        t1 = time.perf_counter()
        wyjscie = self.sesja.run(None, {self.wejscie: tensor})[0]
        t2 = time.perf_counter()
        ramki = ramki_z_wyjscia(wyjscie, prog_pewnosci, r, pasek, obraz_rgb.shape[:2])
        t3 = time.perf_counter()
        return ramki, {"przygotowanie": t1 - t0, "siec": t2 - t1, "nms": t3 - t2}

    def wykryj(self, obraz_rgb: np.ndarray, prog_pewnosci: float = 0.25) -> list[Ramka]:
        ramki, _ = self.wykryj_tablica(obraz_rgb, prog_pewnosci)
        return [
            Ramka(self.klasy[int(k)], float(p), float(a), float(b), float(c), float(d)) for a, b, c, d, p, k in ramki
        ]


def wczytaj(watki: int = 4) -> DetektorOnnx:
    return DetektorOnnx(watki=watki)
