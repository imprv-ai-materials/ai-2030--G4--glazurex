"""Eksport Wad płytek v4 (`v4_onnx`): `v3_al` (ziarno 0) do ONNX fp32 i statyczna kwantyzacja int8 w ONNX Runtime.

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, artefakty `v3_al`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v4_onnx.eksport

Przepis ustalony przed eksportem, bez strojenia:
- fp32: `torch.onnx.export` (eksporter dynamo, jeden plik bez danych zewnętrznych) sieci `v3_al` w trybie eval,
  wejście 1 × 3 × 320 × 320, wyjście: logity 7 klas;
- int8: `quant_pre_process` (wnioskowanie kształtów i optymalizacja grafu przed kwantyzacją), potem `quantize_static`:
  format QDQ, wagi i aktywacje QInt8, wagi per kanał, bez `reduce_range`, kalibracja MinMax. To ustawienia, które
  dokumentacja ONNX Runtime 1.32 (docstring `quantize_static`) zaleca dla procesorów ARM, a pomiary liczymy na Apple
  M4 (arm64). Per kanał, bo EfficientNet ma splot depthwise o bardzo różnych wagach w kanałach;
- kalibracja: 200 zdjęć części uczącej treningu (bez walidacji, na której wybieramy wariant, i bez zbiorów testowych),
  po `KALIBRACJA_NA_WARUNKI` z każdego oświetlenia (`warunki`: `L1_zimne` i `L23_cieple`), losowanie bez zwracania
  z ziarnem `ZIARNO`, przygotowane tak samo jak przy ocenie (`model.przygotuj`).
Wynik: `artefakty/model_fp32.onnx`, `artefakty/model_int8.onnx` i `artefakty.json` (sumy SHA-256, wersje bibliotek,
lista zdjęć kalibracji). Plik po `quant_pre_process` jest tylko krokiem pośrednim i nie zostaje w artefaktach.
"""

import json
import tempfile
from importlib.metadata import version
from pathlib import Path

import numpy as np
import onnx
import pandas as pd
import torch
from onnxruntime.quantization import (
    CalibrationDataReader,
    CalibrationMethod,
    QuantFormat,
    QuantType,
    quantize_static,
)
from onnxruntime.quantization.shape_inference import quant_pre_process

from api.adapters.db.polaczenie import polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import ROZMIAR_WEJSCIA
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG
from api.ai.wady_model.versions.v4_onnx.model import (
    KATALOG,
    KATALOG_ARTEFAKTOW,
    KLASY_WERSJI,
    NAZWA,
    OPIS,
    PLIKI,
    WEJSCIE,
    WYJSCIE,
    przygotuj,
    sha256,
)

WERSJA_ZRODLOWA = "v3_al"
ZIARNO_ZRODLOWE = 0
KALIBRACJA_NA_WARUNKI = 100
ZIARNO = 2026
KWANTYZACJA = {
    "format": "QDQ",
    "typ_aktywacji": "QInt8",
    "typ_wag": "QInt8",
    "wagi_per_kanal": True,
    "reduce_range": False,
    "metoda_kalibracji": "MinMax",
}


def wybierz_kalibracje(uczaca: pd.DataFrame, na_warunki: int = KALIBRACJA_NA_WARUNKI, ziarno: int = ZIARNO):
    """Po `na_warunki` zdjęć z każdego oświetlenia (`warunki`), losowanie bez zwracania, posortowane po id."""
    rng = np.random.default_rng(ziarno)
    czesci = []
    for warunki in sorted(uczaca["warunki"].unique()):
        grupa = uczaca[uczaca["warunki"] == warunki].sort_values("id_zdjecia")
        czesci.append(grupa.iloc[np.sort(rng.choice(len(grupa), size=na_warunki, replace=False))])
    return pd.concat(czesci).sort_values("id_zdjecia").reset_index(drop=True)


class Kalibracja(CalibrationDataReader):
    """Przygotowane zdjęcia kalibracji, po jednym (wejście 1 × 3 × 320 × 320)."""

    def __init__(self, wejscia: list[np.ndarray]) -> None:
        self.wejscia = wejscia
        self.i = 0

    def get_next(self) -> dict | None:
        if self.i >= len(self.wejscia):
            return None
        self.i += 1
        return {WEJSCIE: self.wejscia[self.i - 1][None]}

    def __len__(self) -> int:
        return len(self.wejscia)


def eksportuj_fp32(sciezka: Path) -> dict:
    model = wczytanie.wczytaj(WERSJA_ZRODLOWA, ZIARNO_ZRODLOWE, urzadzenie=torch.device("cpu"))
    siec = model.siec.eval()
    wejscie = torch.zeros(1, 3, ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA)
    with torch.no_grad():
        torch.onnx.export(
            siec, (wejscie,), str(sciezka), dynamo=True, external_data=False, input_names=[WEJSCIE],
            output_names=[WYJSCIE],
        )  # fmt: skip
    m = onnx.load(str(sciezka))
    onnx.checker.check_model(m)
    return {"opset": [{"domena": o.domain or "ai.onnx", "wersja": o.version} for o in m.opset_import]}


def main() -> None:
    KATALOG_ARTEFAKTOW.mkdir(parents=True, exist_ok=True)
    fp32, int8 = KATALOG_ARTEFAKTOW / PLIKI["fp32"], KATALOG_ARTEFAKTOW / PLIKI["int8"]
    opis_eksportu = eksportuj_fp32(fp32)
    uczaca, _ = wczytaj_podzial(polacz())
    kalibracja = wybierz_kalibracje(uczaca)
    wejscia = [przygotuj(zdjecia.wczytaj_rgb(s)) for s in kalibracja["sciezka"]]
    with tempfile.TemporaryDirectory(prefix="v4_onnx_") as tymczasowy:
        przygotowany = Path(tymczasowy) / "model_fp32_pre.onnx"
        quant_pre_process(str(fp32), str(przygotowany))
        quantize_static(
            str(przygotowany),
            str(int8),
            Kalibracja(wejscia),
            quant_format=QuantFormat.QDQ,
            per_channel=True,
            reduce_range=False,
            activation_type=QuantType.QInt8,
            weight_type=QuantType.QInt8,
            calibrate_method=CalibrationMethod.MinMax,
        )
    onnx.checker.check_model(onnx.load(str(int8)))
    zrodlo = wczytanie.katalog_artefaktow(WERSJA_ZRODLOWA, ZIARNO_ZRODLOWE)[0] / PLIK_WAG
    opis = {
        "wersja": KATALOG.name,
        "nazwa": NAZWA,
        "opis": OPIS,
        "klasy": list(KLASY_WERSJI),
        "zrodlo": {"wersja": WERSJA_ZRODLOWA, "ziarno": ZIARNO_ZRODLOWE, "sha256": sha256(zrodlo)},
        "wejscie": {
            "nazwa": WEJSCIE,
            "ksztalt": [1, 3, ROZMIAR_WEJSCIA, ROZMIAR_WEJSCIA],
            "przygotowanie": "model.przygotuj (numpy): rozmiar stacji, kolor.normalizuj_z_zapasem, × ZAPAS / 255,"
            " normalizacja ImageNet",
        },
        "wyjscie": {"nazwa": WYJSCIE, "ksztalt": [1, len(KLASY_WERSJI)], "softmax": "w numpy, poza ONNX"},
        "eksport": {"eksporter": "torch.onnx.export, dynamo=True, external_data=False", **opis_eksportu},
        "kwantyzacja": KWANTYZACJA,
        "kalibracja": {
            "zbior": "część ucząca treningu (evals/podzial_walidacji.json)",
            "na_warunki": KALIBRACJA_NA_WARUNKI,
            "ziarno": ZIARNO,
            "wg_warunkow": kalibracja["warunki"].value_counts().sort_index().to_dict(),
            "wg_klasy": kalibracja["etykieta"].value_counts().sort_index().to_dict(),
            "zdjecia": kalibracja["id_zdjecia"].tolist(),
        },
        "biblioteki": {b: version(b) for b in ("torch", "timm", "onnx", "onnxruntime", "onnxscript", "numpy")},
        "pliki": {p.name: {"bajty": p.stat().st_size, "sha256": sha256(p)} for p in (fp32, int8)},
    }
    (KATALOG / "artefakty.json").write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in opis.items() if k != "kalibracja"}, ensure_ascii=False, indent=1))
    print(f"Kalibracja: {opis['kalibracja']['wg_warunkow']}, {opis['kalibracja']['wg_klasy']}")


if __name__ == "__main__":
    main()
