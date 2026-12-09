"""Kolor zdjęć płytek: normalizacja do karty szarości i miara różnicy barwy (CIELAB, ΔE).

Na każdym zdjęciu stacji wizyjnej w lewym dolnym rogu leży karta szarości 18% (data/README.md). Pod zimnym światłem
linii 1 jej średni kolor to ok. (117, 118, 117), pod ciepłym światłem linii 2 i 3 ok. (92, 84, 73)
(docs/c3_zbiory.md, tabela 11). `normalizuj` mnoży każdy kanał R, G, B całego zdjęcia przez `CEL_KARTY` / średnia tego
kanału w kwadracie karty (`KARTA_SZAROSCI`), więc po normalizacji karta ma średnio (118, 118, 118). To poprawka
„białego punktu” jednym mnożnikiem na kanał: usuwa różnicę barwy i jasności światła, o ile światło zmienia każdy kanał
proporcjonalnie. Wynik jest zdjęciem uint8 jak w kontrakcie `base.py`; wartości ponad 255 są przycinane.

`na_lab` przelicza kolor sRGB (0-255) na CIELAB (biel D65, wzory CIE), a `delta_e76` to odległość euklidesowa w CIELAB
(ΔE*ab, CIE 1976). Funkcji tych mogą używać wersje modelu, więc ich nie zmieniamy: inna normalizacja to nowa funkcja.
"""

import numpy as np

KARTA_SZAROSCI = {"x": (10, 26), "y": (294, 310)}  # kwadrat 16 × 16 px wewnątrz karty (docs/c3_zbiory.md, tabela 11)
CEL_KARTY = 118.0

_SRGB_NA_XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ]
)
_BIEL_D65 = np.array([0.95047, 1.0, 1.08883])
_DELTA = 6.0 / 29.0


def kolor_karty(obraz: np.ndarray) -> np.ndarray:
    """Średni kolor (R, G, B) kwadratu `KARTA_SZAROSCI` na zdjęciu RGB (wys., szer., 3)."""
    (x0, x1), (y0, y1) = KARTA_SZAROSCI["x"], KARTA_SZAROSCI["y"]
    return obraz[y0:y1, x0:x1].reshape(-1, 3).astype(float).mean(axis=0)


def mnozniki(obraz: np.ndarray) -> np.ndarray:
    """Mnożnik każdego kanału R, G, B, po którym karta szarości ma średnio `CEL_KARTY`."""
    return CEL_KARTY / np.maximum(kolor_karty(obraz), 1.0)


def normalizuj(obraz: np.ndarray) -> np.ndarray:
    """Zdjęcie RGB uint8 z kanałami przeskalowanymi do karty szarości (zaokrąglenie, przycięcie do 0-255)."""
    return np.clip(np.rint(obraz.astype(float) * mnozniki(obraz)), 0, 255).astype(np.uint8)


ZAPAS = 2.0


def normalizuj_z_zapasem(obraz: np.ndarray, zapas: float = ZAPAS) -> np.ndarray:
    """Zdjęcie uint8 przeskalowane do karty szarości w skali 1 / `zapas`: karta ma średnio `CEL_KARTY` / `zapas`.

    `normalizuj` przycina jasne płytki pod ciepłym światłem do 255 (Carrara i Mono Biały: 81% i 98% pikseli płytki,
    docs/c3_skrot.md, tabela 21). Tu wartości do 255 · `zapas` w skali karty 118 mieszczą się bez przycięcia (pod
    ciepłym światłem mnożniki sięgają 1,664, więc wystarcza zapas 2), kosztem rozdzielczości: jeden poziom uint8 to
    `zapas` poziomów skali 118. Model odtwarza skalę 118, mnożąc wartości przez `zapas` (wtedy przekraczają 255).
    """
    return np.clip(np.rint(obraz.astype(float) * mnozniki(obraz) / zapas), 0, 255).astype(np.uint8)


def na_lab(rgb: np.ndarray) -> np.ndarray:
    """Kolor sRGB 0-255 (tablica (..., 3)) w CIELAB (L*, a*, b*), biel D65."""
    c = np.asarray(rgb, dtype=float) / 255.0
    liniowe = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = liniowe @ _SRGB_NA_XYZ.T / _BIEL_D65
    f = np.where(xyz > _DELTA**3, np.cbrt(xyz), xyz / (3 * _DELTA**2) + 4.0 / 29.0)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], axis=-1)


def delta_e76(lab_1: np.ndarray, lab_2: np.ndarray) -> np.ndarray:
    """Różnica barwy ΔE*ab (CIE 1976): odległość euklidesowa w CIELAB."""
    return np.linalg.norm(np.asarray(lab_1, dtype=float) - np.asarray(lab_2, dtype=float), axis=-1)
