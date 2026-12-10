"""Wspólna część Liczenia palet v2: detektor YOLO26n z Ultralytics (docs/c4_detektor_v2.md).

Należy do wersji `versions/v2a_zespol`, `v2b_losowy` i `v2c_grupowy`. Wersje różnią się tylko zbiorem
(`zbiory_yolo.py`: ramki zespołu albo po poprawce v2, podział po nagraniu albo losowo po klatkach), a przepis uczenia
jest wspólny: wagi startowe `yolo26n.pt` (COCO, domyślny model wariantu n w Ultralytics 8.4), 640 px, 100 epok,
partia 16, ziarno 0, pozostałe ustawienia i augmentacja domyślne. Inny przepis to nowa wersja z własnym modułem.

Środowisko Ultralytics trzymam w `data_work/ultralytics/` (poza gitem): ustawienia (`YOLO_CONFIG_DIR`), wagi startowe
i przebiegi uczenia. Wyłączam synchronizację z Ultralytics i wbudowane logowanie do MLflow, ClearML, Comet, DVC
i Ray Tune: wbudowany zapis do MLflow bez ustawionego adresu założyłby bazę w bieżącym katalogu (CLAUDE.md,
Środowisko), a wersje zapisuje do MLflow `evals/zapis_mlflow.py` z plików wyników, jak w innych modelach.

Najlepszy model przebiegu (`best.pt`, najwyższe mAP50-95 na walidacji zbioru wersji) trafia do
`versions/<wersja>/artefakty/` (poza gitem) razem z `results.csv` i `args.yaml`, a opis z sumami SHA-256 do
`versions/<wersja>/artefakty.json` (w gicie). Ultralytics na MPS i CPU wyłącza AMP i pracuje bez procesów ładujących
(`workers = 0`); na MPS wynik może się różnić między uruchomieniami mimo stałego ziarna.
"""

import hashlib
import json
import os
import platform
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY

KATALOG_ULTRALYTICS = KATALOG_GLOWNY / "data_work" / "ultralytics"
os.environ.setdefault("YOLO_CONFIG_DIR", str(KATALOG_ULTRALYTICS / "ustawienia"))

import torch  # noqa: E402  (najpierw YOLO_CONFIG_DIR)
import ultralytics  # noqa: E402
from ultralytics import YOLO, settings  # noqa: E402

from api.ai.detektor_dok import zbiory_yolo  # noqa: E402
from api.ai.detektor_dok.base import KLASY, Ramka  # noqa: E402

settings.update(
    {
        "datasets_dir": str(zbiory_yolo.KATALOG_ZBIOROW),
        "weights_dir": str(KATALOG_ULTRALYTICS / "wagi"),
        "runs_dir": str(KATALOG_ULTRALYTICS / "przebiegi"),
        "sync": False,
        "clearml": False,
        "comet": False,
        "dvc": False,
        "mlflow": False,
        "raytune": False,
        "tensorboard": False,
        "wandb": False,
        "vscode_msg": False,
    }
)

KATALOG_MODELU = Path(__file__).resolve().parent
KATALOG_WERSJI = KATALOG_MODELU / "versions"
KATALOG_PRZEBIEGOW = KATALOG_ULTRALYTICS / "przebiegi"
WAGI_STARTOWE = KATALOG_ULTRALYTICS / "wagi" / "yolo26n.pt"
URZADZENIE = "mps" if torch.backends.mps.is_available() else "cpu"
PRZEPIS = {
    "epochs": 100,
    "imgsz": 640,
    "batch": 16,
    "seed": 0,
    "deterministic": True,
    "workers": 0,
    "patience": 100,
    "plots": True,
}
PLIKI_ARTEFAKTOW = ("best.pt", "results.csv", "args.yaml")


def sha256(sciezka: Path) -> str:
    h = hashlib.sha256()
    with open(sciezka, "rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            h.update(kawalek)
    return h.hexdigest()


def katalog_artefaktow(wersja: str, ziarno: int = 0) -> Path:
    """`versions/<wersja>/artefakty/`; drugi przebieg (sprawdzian stabilności) w `artefakty/ziarno_<n>/`."""
    katalog = KATALOG_WERSJI / wersja / "artefakty"
    return katalog / f"ziarno_{ziarno}" if ziarno else katalog


def sciezka_opisu(wersja: str, ziarno: int = 0) -> Path:
    """Opis wersji: `versions/<wersja>/artefakty.json` (w gicie); drugi przebieg: w jego katalogu artefaktów."""
    return (
        katalog_artefaktow(wersja, ziarno) / "artefakty.json" if ziarno else KATALOG_WERSJI / wersja / "artefakty.json"
    )


def sciezka_modelu(wersja: str, ziarno: int = 0) -> Path:
    return katalog_artefaktow(wersja, ziarno) / "best.pt"


def historia(results_csv: Path) -> list[dict]:
    """Przebieg uczenia z `results.csv` Ultralytics: jedna epoka na wiersz, nazwy kolumn po polsku."""
    df = pd.read_csv(results_csv)
    df.columns = [c.strip() for c in df.columns]
    nazwy = {
        "epoch": "epoka",
        "time": "sekundy_od_startu",
        "train/box_loss": "strata_ramek_uczaca",
        "train/cls_loss": "strata_klas_uczaca",
        "train/l1_loss": "strata_l1_uczaca",
        "metrics/precision(B)": "precyzja_walidacji",
        "metrics/recall(B)": "czulosc_walidacji",
        "metrics/mAP50(B)": "map50_walidacji",
        "metrics/mAP50-95(B)": "map50_95_walidacji",
        "val/box_loss": "strata_ramek_walidacji",
        "val/cls_loss": "strata_klas_walidacji",
        "val/l1_loss": "strata_l1_walidacji",
        "lr/pg0": "lr_pg0",
    }
    df = df[[c for c in nazwy if c in df.columns]].rename(columns=nazwy)
    return json.loads(df.to_json(orient="records"))


def ucz(
    wersja: str,
    zbior: str,
    nazwa: str,
    opis: str,
    epoki: int | None = None,
    proba: bool = False,
    ziarno: int = 0,
    augmentacje: list | None = None,
    opis_augmentacji: list | None = None,
) -> dict:
    """Uczy YOLO26n na zbiorze `zbior` i zapisuje artefakty wersji (przy `proba` tylko mierzy czas, bez zapisu).

    `ziarno` różne od 0 to drugi przebieg tej samej wersji do sprawdzianu stabilności (artefakty w
    `artefakty/ziarno_<n>/`). `augmentacje` to lista przekształceń Albumentations dla argumentu `augmentations`
    Ultralytics (zastępuje jego domyślny zestaw); `None` zostawia domyślny zestaw, jak w v2a-v2c.
    """
    if not WAGI_STARTOWE.exists():
        WAGI_STARTOWE.parent.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(WAGI_STARTOWE))  # pobiera yolo26n.pt z github.com/ultralytics/assets, gdy go nie ma
    przepis = PRZEPIS | ({"epochs": epoki} if epoki else {}) | {"seed": ziarno}
    nazwa_przebiegu = f"{wersja}_proba" if proba else (f"{wersja}_ziarno_{ziarno}" if ziarno else wersja)
    start = time.perf_counter()
    model.train(
        data=zbiory_yolo.sciezka_yaml(zbior),
        device=URZADZENIE,
        project=str(KATALOG_PRZEBIEGOW),
        name=nazwa_przebiegu,
        exist_ok=True,
        verbose=False,
        **przepis,
        **({"augmentations": augmentacje} if augmentacje else {}),
    )
    sekundy = time.perf_counter() - start
    przebieg = KATALOG_PRZEBIEGOW / nazwa_przebiegu
    if proba:
        return {"przebieg": str(przebieg), "sekundy": sekundy, "epoki": przepis["epochs"]}

    artefakty = katalog_artefaktow(wersja, ziarno)
    artefakty.mkdir(parents=True, exist_ok=True)
    for nazwa_pliku in PLIKI_ARTEFAKTOW:
        zrodlo = przebieg / "weights" / nazwa_pliku if nazwa_pliku.endswith(".pt") else przebieg / nazwa_pliku
        shutil.copy2(zrodlo, artefakty / nazwa_pliku)
    przebieg_uczenia = historia(artefakty / "results.csv")
    najlepsza = max(przebieg_uczenia, key=lambda e: (e["map50_95_walidacji"], -e["epoka"]))
    podzial = zbiory_yolo.wczytaj_podzial(zbior)
    licz = podzial.groupby("czesc").agg(nagrania=("nagranie", "nunique"), klatki=("klatka", "size"))
    cfg = zbiory_yolo.ZBIORY[zbior]
    opis_wersji = {
        "wersja": wersja,
        "ziarno": ziarno,
        "nazwa": nazwa,
        "opis": opis,
        "architektura": "YOLO26n (Ultralytics), detekcja ramek, 4 klasy",
        "wagi_startowe": {
            "plik": WAGI_STARTOWE.name,
            "zrodlo": "github.com/ultralytics/assets (uczone na COCO)",
            "sha256": sha256(WAGI_STARTOWE),
        },
        "klasy": KLASY,
        "zbior": {
            "nazwa": zbior,
            "ramki": cfg["ramki"],
            "podzial": cfg["podzial"],
            "plik": str(Path(zbiory_yolo.sciezka_yaml(zbior)).relative_to(KATALOG_GLOWNY)),
            "podzial_csv_sha256": sha256(zbiory_yolo.KATALOG_ZBIOROW / zbior / "podzial.csv"),
            "klatki": {c: int(licz.loc[c, "klatki"]) for c in zbiory_yolo.CZESCI},
            "nagrania": {c: int(licz.loc[c, "nagrania"]) for c in zbiory_yolo.CZESCI},
        },
        "uczenie": {
            **{k: v for k, v in przepis.items()},
            "urzadzenie": URZADZENIE,
            "optymalizator": "auto (Ultralytics)",
            "augmentacja": "domyślna Ultralytics (mozaika wyłączana w 10 ostatnich epokach, HSV, przesunięcie, skala, "
            "odbicie lewo-prawo)",
            "albumentations": opis_augmentacji or "domyślne Ultralytics (Blur, MedianBlur, ToGray, CLAHE, p = 0,01)",
            "wybor_modelu": "best.pt: najwyższe mAP50-95 na walidacji zbioru wersji",
            "najlepsza_epoka": int(najlepsza["epoka"]),
            "map50_95_walidacji_najlepszej": float(najlepsza["map50_95_walidacji"]),
            "map50_walidacji_najlepszej": float(najlepsza["map50_walidacji"]),
            "sekundy": round(sekundy, 1),
        },
        "biblioteki": {
            "ultralytics": ultralytics.__version__,
            "torch": torch.__version__,
            "numpy": np.__version__,
            "python": platform.python_version(),
            "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        },
        "pliki": {p: sha256(artefakty / p) for p in PLIKI_ARTEFAKTOW},
        "historia": przebieg_uczenia,
    }
    sciezka_opisu(wersja, ziarno).write_text(
        json.dumps(opis_wersji, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    return opis_wersji


class DetektorYolo:
    """Wersja v2 jako `base.Detektor`: model `best.pt` z `versions/<wersja>/artefakty/`."""

    def __init__(self, wersja: str, ziarno: int = 0):
        sciezka = sciezka_modelu(wersja, ziarno)
        if not sciezka.exists():
            raise FileNotFoundError(f"Brak modelu {sciezka}: uruchom versions/{wersja}/trening.py")
        self.wersja = wersja
        self.klasy = list(KLASY)
        self.model = YOLO(str(sciezka))

    def wykryj(self, obraz_rgb: np.ndarray, prog_pewnosci: float = 0.25) -> list[Ramka]:
        # Ultralytics przyjmuje tablice numpy w kolejności kanałów BGR (jak OpenCV).
        wynik = self.model.predict(
            np.ascontiguousarray(obraz_rgb[..., ::-1]),
            conf=prog_pewnosci,
            imgsz=PRZEPIS["imgsz"],
            device=URZADZENIE,
            verbose=False,
        )[0]
        ramki = wynik.boxes
        return [
            Ramka(self.klasy[int(k)], float(p), *(float(v) for v in xyxy))
            for k, p, xyxy in zip(ramki.cls.tolist(), ramki.conf.tolist(), ramki.xyxy.tolist())
        ]
