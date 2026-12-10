"""Liczenie palet v2b (`v2b_losowy`): uczenie YOLO26n na zbiorze `b_v2_losowy` (przepis w `yolo_v2.py`).

Uruchomienie z katalogu głównego repozytorium (najpierw `python -m api.ai.detektor_dok.zbiory_yolo`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2b_losowy.trening
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2b_losowy.trening --proba 2  # 2 epoki, czas

YOLO26n (COCO) douczony na ramkach po poprawce v2 (labels_v2), podział losowy po klatkach (420 / 90 / 90, ziarno
2026): klatki tego samego nagrania są w treningu i w teście. Wersja pokazowa, nie do wdrożenia.
"""

import argparse
import json

from api.ai.detektor_dok.yolo_v2 import ucz

WERSJA = "v2b_losowy"
ZBIOR = "b_v2_losowy"
NAZWA = "Liczenie palet v2b"
OPIS = (
    "YOLO26n (COCO) douczony na ramkach po poprawce v2 (labels_v2), podział losowy po klatkach (420 / 90 / 90, "
    "ziarno 2026): klatki tego samego nagrania są w treningu i w teście. Wersja pokazowa, nie do wdrożenia."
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
