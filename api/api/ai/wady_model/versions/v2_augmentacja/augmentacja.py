"""Augmentacja i próbkowanie zdjęć w uczeniu Wad płytek v2 (`v2_augmentacja`).

Zdjęcie z części uczącej przechodzi kolejno:
1. Normalizację do karty szarości z zapasem (`kolor.normalizuj_z_zapasem`: karta = 59, czyli 118 / 2, bez przycinania
   jasnych płytek). Tak samo przy ocenie (`model.przygotuj`).
2. Podmianę taśmy (z p = `P_TASMY`): piksele poza maską płytki (`maska.maska_plytki` liczona na zdjęciu przed
   normalizacją, poszerzona o `POSZERZENIE` px) i poza kartą szarości zastępuje losowa faktura, po połowie jasna
   i ciemna, z losowym odcieniem, drobnym ziarnem i plamami. Zakresy obejmują obie prawdziwe taśmy po normalizacji:
   ciemnoszarą linii 1 i jasnobeżową linii 2 i 3 (docs/c3_skrot.md, tabela 13). Gdy maska zajmuje mniej niż
   `MIN_UDZIAL_PLYTKI` kadru, taśmy nie podmieniamy, żeby nie zamalować płytki.
3. Albumentations, w tej kolejności:
   - temperatura barwowa (`PlanckianJitter`, tryb CIE D, 5000-9000 K; przy 6500 K mnożniki ok. 1) i jasność
     (`RandomBrightnessContrast` z samym `contrast_limit`, czyli obraz × α, α 0,8-1,25: zmiana natężenia światła).
     Obie pomijamy dla klasy `odchylka_odcienia`, bo zmiana barwy albo jasności całej płytki to właśnie ta wada;
   - odbicie lewo-prawo;
   - pochylenie perspektywy ±5° (`PochyleniePerspektywy`: obrót kamery wokół osi poziomej i pionowej o kąty
     z zakresu ±`KAT_PERSPEKTYWY`, ogniskowa `OGNISKOWA` px, środek kadru zostaje na miejscu);
   - szum Gaussa.
   Bez obrotów o 90°: lampa stacji stoi w miejscu, a wypaczenie widać po wygięciu jej odbicia.

Próbkowanie (`wagi_probkowania`): w każdej klasie zdjęcia z linii 1 i z linii 2-3 dostają razem po połowie wagi
klasy, a klasy zachowują swój udział w części uczącej. Losowanie ze zwracaniem, tyle zdjęć na epokę, ile ma część
ucząca, więc linia 1 to średnio 50% każdej klasy.
"""

from collections.abc import Sequence

import albumentations as A
import cv2
import numpy as np
import pandas as pd

from api.ai.wady_model import maska as maska_plytki_modul
from api.ai.wady_model.base import KLASY

KLASA_BEZ_KOLORU = "odchylka_odcienia"

P_TASMY = 0.8
POSZERZENIE = 0  # 1 px i więcej zostawiało pas prawdziwej taśmy wokół płytki (podgląd 2026-12-09)
ROZMYCIE_KRAWEDZI = 0.7  # sigma (px) miękkiej krawędzi między płytką a nową taśmą
MIN_UDZIAL_PLYTKI = 0.10
TASMA_JASNA = (75.0, 120.0)  # poziom szarości w skali normalizacji z zapasem (×2 = skala karty 118)
TASMA_CIEMNA = (15.0, 50.0)
ODCIEN_TASMY = (0.85, 1.15)  # mnożnik każdego kanału
ZIARNO_FAKTURY = (0.5, 1.5)  # sigma rozmycia drobnego szumu (px)
ODCHYLENIE_ZIARNA = (1.0, 5.0)
SIGMA_PLAM = 20.0
ODCHYLENIE_PLAM = (0.0, 6.0)

TEMPERATURA = (5000, 9000)
P_TEMPERATURY = 0.5
JASNOSC = (-0.2, 0.25)  # α − 1
P_JASNOSCI = 0.5
P_ODBICIA = 0.5
KAT_PERSPEKTYWY = 5.0
OGNISKOWA = 320.0
P_PERSPEKTYWY = 0.5
SZUM = (0.004, 0.016)  # odchylenie szumu jako część 255
P_SZUMU = 0.5


# --------------------------------------------------------------------------------------------------------------------
# Taśma
# --------------------------------------------------------------------------------------------------------------------


def faktura_tasmy(rng: np.random.Generator, wys: int, szer: int, jasna: bool | None = None) -> tuple[np.ndarray, bool]:
    """Losowa faktura taśmy (uint8, wys. × szer. × 3) i informacja, czy jest jasna.

    `jasna` wymusza jasność faktury (sprawdzian A4 w `evals/c3_v2_augmentacja.py`); domyślnie losujemy ją z p = 0,5.
    """
    if jasna is None:
        jasna = bool(rng.random() < 0.5)
    baza = rng.uniform(*(TASMA_JASNA if jasna else TASMA_CIEMNA))
    odcien = rng.uniform(*ODCIEN_TASMY, size=3)
    ziarno = cv2.GaussianBlur(rng.normal(0, 1, (wys, szer)).astype(np.float32), (0, 0), rng.uniform(*ZIARNO_FAKTURY))
    ziarno *= rng.uniform(*ODCHYLENIE_ZIARNA) / (ziarno.std() + 1e-6)
    plamy = cv2.GaussianBlur(rng.normal(0, 1, (wys, szer)).astype(np.float32), (0, 0), SIGMA_PLAM)
    plamy *= rng.uniform(*ODCHYLENIE_PLAM) / (plamy.std() + 1e-6)
    obraz = baza * odcien[None, None, :] + (ziarno + plamy)[..., None]
    return np.clip(np.rint(obraz), 0, 255).astype(np.uint8), jasna


def zostaw_z_oryginalu(maska: np.ndarray) -> np.ndarray:
    """Waga piksela oryginału (0-1): płytka poszerzona o `POSZERZENIE` px i karta szarości, z miękką krawędzią."""
    bok = 2 * POSZERZENIE + 1
    zostaw = cv2.dilate(maska.astype(np.uint8), np.ones((bok, bok), np.uint8)).astype(np.float32)
    zostaw[maska_plytki_modul.KARTA] = 1.0
    return np.clip(cv2.GaussianBlur(zostaw, (0, 0), ROZMYCIE_KRAWEDZI), 0.0, 1.0)


def podmien_tasme(
    obraz: np.ndarray, maska: np.ndarray, rng: np.random.Generator, jasna: bool | None = None
) -> tuple[np.ndarray, bool | None]:
    """Taśma wokół płytki zastąpiona losową fakturą; zwraca też, czy faktura była jasna (None: bez podmiany)."""
    if maska.mean() < MIN_UDZIAL_PLYTKI:
        return obraz, None
    tlo, jasna = faktura_tasmy(rng, *obraz.shape[:2], jasna=jasna)
    alfa = zostaw_z_oryginalu(maska)[..., None]
    return np.clip(np.rint(alfa * obraz + (1 - alfa) * tlo), 0, 255).astype(np.uint8), jasna


# --------------------------------------------------------------------------------------------------------------------
# Albumentations
# --------------------------------------------------------------------------------------------------------------------


def homografia_pochylenia(wys: int, szer: int, kat_x: float, kat_y: float, ogniskowa: float) -> np.ndarray:
    """Homografia obrotu kamery o `kat_x` (wokół osi poziomej) i `kat_y` (pionowej) stopni; środek kadru w miejscu."""
    cx, cy = (szer - 1) / 2, (wys - 1) / 2
    k = np.array([[ogniskowa, 0, cx], [0, ogniskowa, cy], [0, 0, 1]])
    ax, ay = np.radians(kat_x), np.radians(kat_y)
    rx = np.array([[1, 0, 0], [0, np.cos(ax), -np.sin(ax)], [0, np.sin(ax), np.cos(ax)]])
    ry = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
    h = k @ ry @ rx @ np.linalg.inv(k)
    srodek = h @ np.array([cx, cy, 1.0])
    srodek /= srodek[2]
    przesuniecie = np.array([[1, 0, cx - srodek[0]], [0, 1, cy - srodek[1]], [0, 0, 1]])
    return przesuniecie @ h


class PochyleniePerspektywy(A.ImageOnlyTransform):
    """Pochylenie perspektywy o losowe kąty ±`kat_max`° wokół osi poziomej i pionowej, bez obrotu w płaszczyźnie."""

    def __init__(self, kat_max: float = KAT_PERSPEKTYWY, ogniskowa: float = OGNISKOWA, p: float = 0.5) -> None:
        super().__init__(p=p)
        self.kat_max = kat_max
        self.ogniskowa = ogniskowa

    def get_params_dependent_on_data(self, params: dict, data: dict) -> dict:
        wys, szer = params["shape"][:2]
        kat_x = self.py_random.uniform(-self.kat_max, self.kat_max)
        kat_y = self.py_random.uniform(-self.kat_max, self.kat_max)
        return {"macierz": homografia_pochylenia(wys, szer, kat_x, kat_y, self.ogniskowa)}

    def apply(self, img: np.ndarray, macierz: np.ndarray, **params) -> np.ndarray:
        wys, szer = img.shape[:2]
        return cv2.warpPerspective(img, macierz, (szer, wys), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)

    def get_transform_init_args_names(self) -> tuple[str, ...]:
        return ("kat_max", "ogniskowa")


def kompozycja(z_kolorem: bool, ziarno: int, geometria: bool = True) -> A.Compose:
    """Augmentacje Albumentations; `z_kolorem=False` (klasa `KLASA_BEZ_KOLORU`) pomija temperaturę i jasność.

    `geometria=False` pomija odbicie, perspektywę i szum (warianty ablacji `versions/v2_ablacja_*`).
    """
    kolor = (
        [
            A.PlanckianJitter(mode="cied", temperature_limit=TEMPERATURA, p=P_TEMPERATURY),
            A.RandomBrightnessContrast(brightness_limit=(0.0, 0.0), contrast_limit=JASNOSC, p=P_JASNOSCI),
        ]
        if z_kolorem
        else []
    )
    reszta = (
        [
            A.HorizontalFlip(p=P_ODBICIA),
            PochyleniePerspektywy(KAT_PERSPEKTYWY, OGNISKOWA, p=P_PERSPEKTYWY),
            A.GaussNoise(std_range=SZUM, p=P_SZUMU),
        ]
        if geometria
        else []
    )
    return A.Compose([*kolor, *reszta], seed=ziarno)


class Augmentacja:
    """Augmentacja jednego zdjęcia po normalizacji: taśma, potem Albumentations (z kolorem albo bez).

    Flagi wyłączają elementy w wariantach ablacji (`versions/v2_ablacja_*`): `tlo` (podmiana taśmy), `barwa`
    (temperatura barwowa i jasność), `geometria` (odbicie, perspektywa, szum). Pełna v2 ma wszystkie trzy włączone
    i przy tych samych ustawieniach losuje dokładnie tak jak przed dodaniem flag.
    """

    def __init__(self, ziarno: int, tlo: bool = True, barwa: bool = True, geometria: bool = True) -> None:
        self.rng = np.random.default_rng(ziarno)
        self.tlo = tlo
        self.z_kolorem = kompozycja(barwa, ziarno, geometria)
        self.bez_koloru = kompozycja(False, ziarno + 1, geometria)

    def __call__(self, obraz: np.ndarray, maska: np.ndarray, klasa: str) -> np.ndarray:
        if self.tlo and self.rng.random() < P_TASMY:
            obraz, _ = podmien_tasme(obraz, maska, self.rng)
        komp = self.bez_koloru if klasa == KLASA_BEZ_KOLORU else self.z_kolorem
        return komp(image=obraz)["image"] if komp.transforms else obraz


# --------------------------------------------------------------------------------------------------------------------
# Próbkowanie
# --------------------------------------------------------------------------------------------------------------------


def wagi_probkowania(etykiety: Sequence[str], linie: Sequence[int]) -> np.ndarray:
    """Waga losowania każdego zdjęcia: w klasie po połowie dla linii 1 i linii 2-3, udział klas bez zmian."""
    dane = pd.DataFrame({"klasa": list(etykiety), "linia_1": [int(x) == 1 for x in linie]})
    n_klasy = dane.groupby("klasa")["klasa"].transform("size")
    n_grupy = dane.groupby(["klasa", "linia_1"])["klasa"].transform("size")
    grupy_w_klasie = dane.groupby("klasa")["linia_1"].transform("nunique")
    wagi = n_klasy / (grupy_w_klasie * n_grupy)
    return (wagi / wagi.sum()).to_numpy()


def udzial_linii_1(etykiety: Sequence[str], linie: Sequence[int], wagi: np.ndarray) -> dict[str, float]:
    """Oczekiwany udział linii 1 w każdej klasie przy losowaniu z wagami `wagi`."""
    dane = pd.DataFrame({"klasa": list(etykiety), "linia_1": [int(x) == 1 for x in linie], "waga": wagi})
    return {
        k: float(g.loc[g["linia_1"], "waga"].sum() / g["waga"].sum()) for k, g in dane.groupby("klasa") if k in KLASY
    }
