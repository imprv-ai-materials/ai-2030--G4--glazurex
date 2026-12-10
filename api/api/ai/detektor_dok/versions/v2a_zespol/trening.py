"""Liczenie palet v2a (`v2a_zespol`): uczenie YOLO26n na zbiorze `a_zespol_grupowy` (przepis w `yolo_v2.py`).

Uruchomienie z katalogu głównego repozytorium (najpierw `python -m api.ai.detektor_dok.zbiory_yolo`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2a_zespol.trening
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2a_zespol.trening --proba 2  # 2 epoki, czas

YOLO26n (COCO) douczony na ramkach zespołu anotacji według instrukcji v1 (labels_zespol: anotator B rysuje kartony na
paletach, A nie), podział po nagraniu z podzial_grupowy (84 / 18 / 18 nagrań).
"""

import argparse
import json

from api.ai.detektor_dok.yolo_v2 import ucz

WERSJA = "v2a_zespol"
ZBIOR = "a_zespol_grupowy"
NAZWA = "Liczenie palet v2a"
OPIS = (
    "YOLO26n (COCO) douczony na ramkach zespołu anotacji według instrukcji v1 (labels_zespol: anotator B rysuje "
    "kartony na paletach, A nie), podział po nagraniu z podzial_grupowy (84 / 18 / 18 nagrań)."
)


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Uczenie {NAZWA} ({WERSJA}).")
    parser.add_argument("--proba", type=int, help="tylko pomiar czasu: tyle epok, bez zapisu artefaktów")
    parser.add_argument("--ziarno", type=int, default=0, help="inne niż 0: drugi przebieg do artefakty/ziarno_<n>/")
    args = parser.parse_args()
    wynik = ucz(WERSJA, ZBIOR, NAZWA, OPIS, epoki=args.proba, proba=bool(args.proba), ziarno=args.ziarno)
    print(json.dumps({k: v for k, v in wynik.items() if k != "historia"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
