"""Liczenie palet v2d (`v2d_augmentacja`): v2c (zbiór `c_v2_grupowy`) z augmentacją oświetlenia (`augmentacja.py`).

Uruchomienie z katalogu głównego repozytorium (najpierw `python -m api.ai.detektor_dok.zbiory_yolo`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2d_augmentacja.trening
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2d_augmentacja.trening --ziarno 1
"""

import argparse
import json

from api.ai.detektor_dok.versions.v2d_augmentacja import augmentacja
from api.ai.detektor_dok.yolo_v2 import ucz

WERSJA = "v2d_augmentacja"
ZBIOR = "c_v2_grupowy"
NAZWA = "Liczenie palet v2d"
OPIS = (
    "YOLO26n (COCO) douczony jak v2c (ramki v2, podział po nagraniu) z augmentacją oświetlenia Albumentations: "
    "jasność i kontrast, gamma, losowe cienie, prześwietlenie (rozbłysk w górnej połowie kadru) i odbicia na mokrej "
    "posadzce, obok domyślnego zestawu Ultralytics."
)


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Uczenie {NAZWA} ({WERSJA}).")
    parser.add_argument("--proba", type=int, help="tylko pomiar czasu: tyle epok, bez zapisu artefaktów")
    parser.add_argument("--ziarno", type=int, default=0, help="inne niż 0: drugi przebieg do artefakty/ziarno_<n>/")
    args = parser.parse_args()
    wynik = ucz(
        WERSJA,
        ZBIOR,
        NAZWA,
        OPIS,
        epoki=args.proba,
        proba=bool(args.proba),
        ziarno=args.ziarno,
        augmentacje=augmentacja.przeksztalcenia(),
        opis_augmentacji=augmentacja.opis(),
    )
    print(json.dumps({k: v for k, v in wynik.items() if k != "historia"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
