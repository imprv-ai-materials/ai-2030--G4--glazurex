"""Maska płytki na zdjęciu stacji wizyjnej: płytka, taśma wokół niej i strefa karty szarości.

Przeniesione bez zmian z `evals/c3_skrot.py` (docs/c3_skrot.md, „Jak liczę” i sprawdzian S3), żeby mogły jej używać
wersje modelu (`versions/v2_augmentacja` podmienia taśmę wokół płytki w augmentacji). Algorytm: rozmycie Gaussa
(sigma `ROZMYCIE`), odległość w Lab każdego piksela od mediany koloru ramki kadru (pas `RAMKA` px przy krawędziach, bez
rogu z kartą), próg Otsu na logarytmie tej odległości, otwarcie i zamknięcie, największy kontur uproszczony
(`cv2.approxPolyDP`) do czworokąta, z dokładnością uproszczenia zwiększaną aż do `EPSILONY[-1]` obwodu. Taśma to piksele
poza maską płytki i poza pikselami „innymi niż taśma”, oddalone od nich o co najmniej `MARGINES_TASMY` px, i poza
`STREFA_KARTY`. Zmiana tego algorytmu zmienia wyniki `evals/c3_skrot.py` i wersji, które go używają, więc inna maska to
nowa funkcja.
"""

import cv2
import numpy as np

ROZMYCIE = 3.0
RAMKA = 8
STREFA_KARTY = (slice(284, 320), slice(0, 35))  # y, x: karta zajmuje x 5-29 i y 289-314 (profil jasności), +5 px
KARTA = (slice(289, 315), slice(5, 30))  # sama karta szarości: x 5-29, y 289-314
OTWARCIE = 7
ZAMKNIECIE = 11
EPSILONY = (0.01, 0.02, 0.03, 0.04, 0.05)
MARGINES_TASMY = 7


def maska_plytki(obraz: np.ndarray) -> dict:
    """Maska płytki (największy czworokąt), piksele „inne niż taśma” i piksele taśmy dla zdjęcia RGB uint8."""
    wys, szer = obraz.shape[:2]
    lab = cv2.cvtColor(cv2.GaussianBlur(obraz.astype(np.float32) / 255.0, (0, 0), ROZMYCIE), cv2.COLOR_RGB2LAB)
    ramka = np.zeros((wys, szer), bool)
    ramka[:RAMKA, :] = ramka[-RAMKA:, :] = ramka[:, :RAMKA] = ramka[:, -RAMKA:] = True
    ramka[STREFA_KARTY] = False
    odleglosc = np.linalg.norm(lab - np.median(lab[ramka], axis=0), axis=2)
    skala = np.log1p(100.0)
    log8 = np.clip(np.log1p(odleglosc) / skala * 255, 0, 255).astype(np.uint8)
    prog, inne = cv2.threshold(log8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    inne[STREFA_KARTY] = 0
    inne = cv2.morphologyEx(inne, cv2.MORPH_OPEN, np.ones((OTWARCIE, OTWARCIE), np.uint8))
    inne = cv2.morphologyEx(inne, cv2.MORPH_CLOSE, np.ones((ZAMKNIECIE, ZAMKNIECIE), np.uint8))
    kontury, _ = cv2.findContours(inne, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    maska = np.zeros((wys, szer), np.uint8)
    wielokat = np.zeros((0, 1, 2), np.int32)
    if kontury:
        kontur = max(kontury, key=cv2.contourArea)
        obwod = cv2.arcLength(kontur, True)
        for eps in EPSILONY:
            wielokat = cv2.approxPolyDP(kontur, eps * obwod, True)
            if len(wielokat) <= 4:
                break
        cv2.fillPoly(maska, [wielokat], 1)
    zajete = np.maximum(maska, (inne > 0).astype(np.uint8))
    bok = 2 * MARGINES_TASMY + 1
    tasma = cv2.dilate(zajete, np.ones((bok, bok), np.uint8)) == 0
    tasma[STREFA_KARTY] = False
    return {
        "maska": maska.astype(bool),
        "wielokat": wielokat,
        "tasma": tasma,
        "prog_odleglosci": float(np.expm1(prog / 255 * skala)),
    }
