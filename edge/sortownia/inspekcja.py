"""Ocena jednego zdjęcia płytki na stacji: normalizacja, model, próg P(ok), decyzja i Grad-CAM dla płytek do kontrolera.

- **Model**: wersja z `api/api/ai/wady_model/versions/<wersja>/` (domyślnie `v4_onnx`, wariant `WYBRANY`), wczytana
  z Grad-CAM (`Model.wczytaj(z_gradcam=True)`). Zdjęcie przechodzi normalizację kartą szarości z zapasem w kodzie
  wersji (`przygotuj`), a sieć liczy jednocześnie p klas i mapę cech warstwy `bn2`.
- **Próg**: `prog_kontrolera.prog_p_ok` z `jakosc_bc/zalozenia.yaml`. Płytka idzie do kontrolera, gdy P(ok) < próg,
  tak samo jak w docs/c3_prog.md. Próg jest wyznaczony dla modelu wskazanego we wpisie (`model`). Serwis nie wystartuje,
  jeśli model stacji nie pochodzi z tego samego modelu i ziarna (`artefakty.json`, `zrodlo`). Brak zatwierdzenia
  (`zatwierdzil: null`) nie zatrzymuje serwisu, ale każda odpowiedź ma `prog_zatwierdzony: false`.
- **Wynik**: klasa o najwyższym p, pewność (to p), P(ok), p wszystkich klas, decyzja `przepusc` albo `do_kontrolera`.
- **Grad-CAM** liczymy tylko dla płytek do kontrolera, dla najbardziej prawdopodobnej klasy wady (klasa ≠ `ok`). To
  nakładka PNG (zdjęcie i mapa w barwach od niebieskiej do czerwonej, pół na pół), w odpowiedzi jako base64.
- **Zapis**: każdy wynik trafia do SQLite, a zdjęcie płytki do kontrolera i jej Grad-CAM do katalogu (`magazyn.py`).
"""

import base64
import importlib
import io
import json
import threading
import time
import uuid
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml
from PIL import Image, UnidentifiedImageError

from edge.sortownia.magazyn import Magazyn
from edge.sortownia.ustawienia import Ustawienia

DECYZJE = ("przepusc", "do_kontrolera")
WAGA_ZDJECIA = 0.5  # nakładka jak `show_cam_on_image` w pytorch-grad-cam (image_weight = 0,5)
ROZSZERZENIA = {"JPEG": "jpg", "PNG": "png"}


class BladZdjecia(ValueError):
    """Treść żądania nie jest zdjęciem JPEG ani PNG."""


@dataclass(frozen=True)
class Prog:
    wartosc: float
    model: str
    zatwierdzony: bool
    stan: str


def wczytaj_prog(sciezka: Path) -> Prog:
    wpis = ((yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}).get("prog_kontrolera") or {}).get("prog_p_ok")
    if not wpis or wpis.get("wartosc") is None:
        raise ValueError(f"{sciezka}: brak prog_kontrolera.prog_p_ok.wartosc (próg P(ok) do kontrolera).")
    return Prog(
        wartosc=float(wpis["wartosc"]),
        model=str(wpis.get("model", "")),
        zatwierdzony=wpis.get("zatwierdzil") is not None,
        stan=" ".join(str(wpis.get("stan", "")).split()),
    )


def sprawdz_zgodnosc_progu(prog: Prog, opis_modelu: dict) -> None:
    """Próg z zalozenia.yaml musi dotyczyć modelu, z którego pochodzi model stacji (wersja i ziarno)."""
    zrodlo = opis_modelu.get("zrodlo", {})
    wersja, ziarno = zrodlo.get("wersja"), zrodlo.get("ziarno")
    if not wersja or not prog.model.startswith(f"{wersja}, ziarno {ziarno}"):
        raise ValueError(
            f"Próg z zalozenia.yaml dotyczy modelu „{prog.model}”, a model stacji pochodzi z {wersja}, ziarno {ziarno}."
        )


def dekoduj(tresc: bytes) -> tuple[np.ndarray, str]:
    """Zdjęcie RGB uint8 i rozszerzenie pliku (`jpg` albo `png`)."""
    try:
        with Image.open(io.BytesIO(tresc)) as obraz:
            format_ = obraz.format
            rgb = np.asarray(obraz.convert("RGB"))
    except (UnidentifiedImageError, OSError) as blad:
        raise BladZdjecia("Treść żądania nie jest zdjęciem JPEG ani PNG.") from blad
    if format_ not in ROZSZERZENIA:
        raise BladZdjecia(f"Format {format_} nieobsługiwany: tylko JPEG i PNG.")
    return rgb, ROZSZERZENIA[format_]


def barwy_jet(x: np.ndarray) -> np.ndarray:
    """Mapa barw od niebieskiej (0) do czerwonej (1), jak COLORMAP_JET; wynik (…, 3) w [0, 1]."""
    return np.clip(1.5 - np.abs(4 * x[..., None] - np.array([3.0, 2.0, 1.0])), 0, 1)


def nakladka_png(obraz: np.ndarray, mapa: np.ndarray) -> bytes:
    """Zdjęcie z mapą Grad-CAM (rozciągniętą dwuliniowo do rozmiaru zdjęcia) jako PNG."""
    wys, szer = obraz.shape[:2]
    duza = np.asarray(Image.fromarray(mapa.astype(np.float32)).resize((szer, wys), Image.Resampling.BILINEAR))
    mieszanka = WAGA_ZDJECIA * obraz / 255.0 + (1 - WAGA_ZDJECIA) * barwy_jet(np.clip(duza, 0, 1))
    bufor = io.BytesIO()
    Image.fromarray(np.rint(255 * mieszanka).astype(np.uint8)).save(bufor, format="PNG", compress_level=1)
    return bufor.getvalue()


def wczytaj_model(ustawienia: Ustawienia):
    """Model wersji z Grad-CAM i jej `artefakty.json` (z katalogu wersji albo `katalog_artefaktow`).

    Telemetria ONNX Runtime jest wyłączona: stacja działa bez sieci i niczego poza serwerem firmy nie wysyła.
    """
    import onnxruntime

    onnxruntime.disable_telemetry_events()
    modul = importlib.import_module(f"api.ai.wady_model.versions.{ustawienia.wersja_modelu}.model")
    katalog = ustawienia.katalog_artefaktow or modul.KATALOG_ARTEFAKTOW
    opis = katalog / "artefakty.json" if ustawienia.katalog_artefaktow else modul.KATALOG / "artefakty.json"
    model = modul.Model.wczytaj(katalog, opis, watki=ustawienia.watki, z_gradcam=True)
    return model, json.loads(opis.read_text(encoding="utf-8")), modul


class Inspektor:
    def __init__(self, ustawienia: Ustawienia) -> None:
        self.ustawienia = ustawienia
        self.model, opis, modul = wczytaj_model(ustawienia)
        self.prog = wczytaj_prog(ustawienia.zalozenia)
        sprawdz_zgodnosc_progu(self.prog, opis)
        plik = modul.PLIKI[self.model.wariant]
        self.wersja = f"{ustawienia.wersja_modelu} ({self.model.wariant})"
        self.sha256 = opis["pliki"][plik]["sha256"]
        self.magazyn = Magazyn(ustawienia.katalog_danych)
        self._blokada = threading.Lock()  # jedno zdjęcie naraz: wątki ONNX Runtime nie konkurują o rdzenie
        self.indeks_ok = list(self.model.klasy).index("ok")

    def rozgrzej(self) -> None:
        """Pierwszy przebieg sieci poza pomiarem (ONNX Runtime przygotowuje bufory przy pierwszym wywołaniu)."""
        obraz = np.full((320, 320, 3), 128, dtype=np.uint8)
        with self._blokada:
            _, cechy = self.model.ocen_z_cechami(obraz)
        nakladka_png(obraz, self.model.gradcam(cechy, self.model.klasy[1]))

    def ocen(self, tresc: bytes, metadane: dict, start: float | None = None) -> dict:
        """Wynik dla jednego zdjęcia; `start` = chwila przyjęcia żądania (`time.perf_counter()`)."""
        start = time.perf_counter() if start is None else start
        obraz, rozszerzenie = dekoduj(tresc)
        with self._blokada:
            p, cechy = self.model.ocen_z_cechami(obraz)
        klasy = list(self.model.klasy)
        k = int(np.argmax(p))
        p_ok = float(p[self.indeks_ok])
        decyzja = "do_kontrolera" if p_ok < self.prog.wartosc else "przepusc"
        id_wyniku = uuid.uuid4().hex
        gradcam, klasa_gradcam, png = None, None, None
        if decyzja == "do_kontrolera":
            klasa_gradcam = max((c for c in klasy if c != "ok"), key=lambda c: p[klasy.index(c)])
            png = nakladka_png(obraz, self.model.gradcam(cechy, klasa_gradcam))
            gradcam = {"klasa": klasa_gradcam, "png_base64": base64.b64encode(png).decode("ascii")}
        pliki = (None, None)
        if decyzja == "do_kontrolera":
            pliki = self.magazyn.zapisz_pliki(id_wyniku, tresc, rozszerzenie, png)
        wynik = {
            "id": id_wyniku,
            "czas_przyjecia": datetime.now().isoformat(timespec="milliseconds"),
            "stacja": self.ustawienia.stacja,
            "id_zdjecia": metadane.get("id_zdjecia"),
            "linia": metadane.get("linia"),
            "id_partii": metadane.get("id_partii"),
            "klasa": klasy[k],
            "pewnosc": round(float(p[k]), 6),
            "p_ok": round(p_ok, 6),
            "prawdopodobienstwa": {c: round(float(v), 6) for c, v in zip(klasy, p)},
            "decyzja": decyzja,
            "klasa_gradcam": klasa_gradcam,
            "prog_p_ok": self.prog.wartosc,
            "prog_zatwierdzony": self.prog.zatwierdzony,
            "wersja_modelu": self.wersja,
            "sha256_modelu": self.sha256,
            "plik_zdjecia": pliki[0],
            "plik_gradcam": pliki[1],
        }
        wynik["czas_ms"] = round(1000 * (time.perf_counter() - start), 3)
        self.magazyn.zapisz(wynik)
        return {k_: v for k_, v in wynik.items() if k_ not in ("plik_zdjecia", "plik_gradcam")} | {"gradcam": gradcam}
