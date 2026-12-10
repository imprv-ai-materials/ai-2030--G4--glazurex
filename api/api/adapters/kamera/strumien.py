"""Obraz z kamery nad dokiem: strumień RTSP (albo HTTP) albo plik MP4, klatka po klatce, tylko odczyt.

- `rtsp://…`, `rtsps://…`, `http(s)://…`: dekoder FFmpeg w OpenCV czyta strumień na żywo, w tempie kamery.
- Ścieżka pliku (względna: względem katalogu głównego repozytorium). Plik spod `data/` musi leżeć w `data/wideo/`
  i nie może być prawdą do oceny końcowej (`wideo.sciezka_pliku` to sprawdza); plik spoza `data/` czytamy wprost.
  `tempo_rzeczywiste=True` odtwarza plik w tempie nagrania (symulacja kamery), inaczej tak szybko, jak się da.

Klatki wracają jako (numer od 0, obraz RGB uint8). Liczba wątków dekodera jest stała (domyślnie 1, jak w pomiarze
docs/c4_edge.md), żeby dekoder nie zabierał rdzeni detektorowi.
"""

import time
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo

PROTOKOLY = ("rtsp://", "rtsps://", "http://", "https://")


class BladStrumienia(OSError):
    """Nie da się otworzyć źródła obrazu."""


def czy_strumien(zrodlo: str) -> bool:
    return str(zrodlo).lower().startswith(PROTOKOLY)


def sciezka_pliku(zrodlo: str, katalog_glowny: Path = KATALOG_GLOWNY) -> Path:
    """Pełna ścieżka pliku źródła; pliki z `data/` tylko przez reguły adaptera wideo."""
    sciezka = Path(zrodlo)
    pelna = (sciezka if sciezka.is_absolute() else katalog_glowny / sciezka).resolve()
    if pelna.is_relative_to((katalog_glowny / "data").resolve()):
        return wideo.sciezka_pliku(str(pelna.relative_to(katalog_glowny.resolve())), katalog_glowny)
    if not pelna.exists():
        raise BladStrumienia(f"Nie ma pliku {zrodlo}")
    return pelna


class Strumien:
    """Źródło obrazu; `klatki()` oddaje kolejne klatki, `fps` i `rozmiar` są znane po otwarciu."""

    def __init__(
        self,
        zrodlo: str,
        tempo_rzeczywiste: bool = False,
        watki_dekodowania: int = 1,
        katalog_glowny: Path = KATALOG_GLOWNY,
    ) -> None:
        self.zrodlo = str(zrodlo)
        self.na_zywo = czy_strumien(self.zrodlo)
        adres = self.zrodlo if self.na_zywo else str(sciezka_pliku(self.zrodlo, katalog_glowny))
        self._wideo = cv2.VideoCapture(adres, cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, int(watki_dekodowania)])
        if not self._wideo.isOpened():
            raise BladStrumienia(f"Nie da się otworzyć źródła obrazu: {self.zrodlo}")
        fps = float(self._wideo.get(cv2.CAP_PROP_FPS) or 0.0)
        self.fps = fps if 0 < fps < 241 else 15.0
        self.rozmiar = (
            int(self._wideo.get(cv2.CAP_PROP_FRAME_WIDTH)),
            int(self._wideo.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        )
        self.tempo_rzeczywiste = bool(tempo_rzeczywiste) and not self.na_zywo
        self._zatrzymaj = False

    def zatrzymaj(self) -> None:
        """Kończy `klatki()` po bieżącej klatce (zamknięcie operacji przy strumieniu na żywo)."""
        self._zatrzymaj = True

    def klatki(self) -> Iterator[tuple[int, np.ndarray]]:
        start = time.perf_counter()
        nr = 0
        try:
            while not self._zatrzymaj:
                ok, bgr = self._wideo.read()
                if not ok:
                    break
                if self.tempo_rzeczywiste:
                    opoznienie = start + nr / self.fps - time.perf_counter()
                    if opoznienie > 0:
                        time.sleep(opoznienie)
                yield nr, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                nr += 1
        finally:
            self._wideo.release()
