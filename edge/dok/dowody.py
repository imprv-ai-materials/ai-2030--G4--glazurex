"""Klatki dowodowe przekroczeń linii i kolaż operacji (JPEG) oraz skróty SHA-256 plików.

Klatka dowodowa to pełna klatka z kamery w chwili przekroczenia: linia licząca ze strzałką „do hali”, cienkie ramki
pozostałych śledzonych obiektów, gruba ramka obiektu, który przeciął linię, z jego identyfikatorem i kierunkiem,
a u góry dok, numer dokumentu, numer operacji, czas i numer klatki. Kolaż po zamknięciu operacji układa miniatury
klatek dowodowych: najpierw przekroczenia zaliczone do wyniku (zielona ramka), potem pozostałe (szara ramka, z powodem),
a nad nimi nagłówek z wynikiem licznika, liczbami z dokumentu i werdyktem porównania.

Napisy na obrazach są bez polskich znaków, bo czcionki OpenCV ich nie mają.
"""

import hashlib
import unicodedata
from pathlib import Path

import cv2
import numpy as np

KOLORY = {"paleta": (255, 140, 30), "karton": (0, 140, 255)}  # BGR
SKROT = {"paleta": "P", "karton": "K"}
KIERUNEK = {1: "do hali", -1: "do naczepy"}
JAKOSC_JPEG = 90
MINIATURA_SZEROKOSC = 320
KOLUMNY_KOLAZU = 6
MAKS_MINIATUR = 240


def ascii_(tekst: str) -> str:
    return (
        unicodedata.normalize("NFKD", str(tekst).replace("ł", "l").replace("Ł", "L")).encode("ascii", "ignore").decode()
    )


def sha256_pliku(sciezka: Path) -> str:
    h = hashlib.sha256()
    with open(sciezka, "rb") as plik:
        for kawalek in iter(lambda: plik.read(1 << 20), b""):
            h.update(kawalek)
    return h.hexdigest()


def zapisz_jpeg(sciezka: Path, bgr: np.ndarray) -> str:
    """Zapis JPEG i SHA-256 zapisanego pliku."""
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    ok, bajty = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, JAKOSC_JPEG])
    if not ok:
        raise OSError(f"Nie da się zakodować {sciezka}")
    sciezka.write_bytes(bajty.tobytes())
    return hashlib.sha256(bajty.tobytes()).hexdigest()


def _napis(obraz: np.ndarray, tekst: str, xy: tuple[int, int], skala: float = 0.45, kolor=(255, 255, 255)) -> None:
    # Obrys z przesunięć przy grubości 1: w czcionkach Hershey grubsza linia rozsuwa znaki i obrys rozjeżdża się
    # z tekstem.
    tekst = ascii_(tekst)
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
        cv2.putText(obraz, tekst, (xy[0] + dx, xy[1] + dy), cv2.FONT_HERSHEY_SIMPLEX, skala, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.putText(obraz, tekst, xy, cv2.FONT_HERSHEY_SIMPLEX, skala, kolor, 1, cv2.LINE_AA)


def klatka_dowodowa(
    rgb: np.ndarray,
    linia,
    sledzone: list[tuple[str, int, tuple[float, float, float, float]]],
    przekroczenie: dict,
    naglowek: list[str],
) -> np.ndarray:
    """Klatka BGR z linią, ramkami i opisem przekroczenia (`klasa`, `id_toru`, `kierunek`, `ramka`)."""
    obraz = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if linia is not None:
        cv2.line(obraz, (int(linia.x1), int(linia.y1)), (int(linia.x2), int(linia.y2)), (0, 255, 0), 2, cv2.LINE_AA)
        srodek = np.array([(linia.x1 + linia.x2) / 2, (linia.y1 + linia.y2) / 2])
        koniec = srodek + 25 * linia.normalna()
        cv2.arrowedLine(
            obraz, tuple(int(v) for v in srodek), tuple(int(v) for v in koniec), (0, 255, 0), 1, tipLength=0.3
        )
    for klasa, id_toru, (x0, y0, x1, y1) in sledzone:
        if klasa == przekroczenie["klasa"] and id_toru == przekroczenie["id_toru"]:
            continue
        cv2.rectangle(obraz, (int(x0), int(y0)), (int(x1), int(y1)), KOLORY.get(klasa, (200, 200, 200)), 1)
    x0, y0, x1, y1 = (int(v) for v in przekroczenie["ramka"])
    kolor = KOLORY.get(przekroczenie["klasa"], (255, 255, 255))
    cv2.rectangle(obraz, (x0, y0), (x1, y1), (255, 255, 255), 4)
    cv2.rectangle(obraz, (x0, y0), (x1, y1), kolor, 2)
    opis = f"{SKROT.get(przekroczenie['klasa'], '?')}{przekroczenie['id_toru']} {KIERUNEK[przekroczenie['kierunek']]}"
    _napis(obraz, opis, (x0, max(14, y0 - 6)), 0.5, (255, 255, 255))
    wysokosc = 16 * len(naglowek) + 6
    pasek = obraz[:wysokosc].copy()
    cv2.rectangle(pasek, (0, 0), (obraz.shape[1], wysokosc), (0, 0, 0), -1)
    obraz[:wysokosc] = cv2.addWeighted(pasek, 0.65, obraz[:wysokosc], 0.35, 0)
    for i, tekst in enumerate(naglowek):
        _napis(obraz, tekst, (6, 15 + 16 * i), 0.45)
    return obraz


def kolaz(miniatury: list[dict], naglowek: list[str], katalog: Path) -> np.ndarray:
    """Kolaż BGR: nagłówek i miniatury (`plik` względem `katalog`, `podpis`, `zaliczone`), zaliczone najpierw."""
    kolejne = sorted(miniatury, key=lambda m: (not m["zaliczone"], m["nr_klatki"]))[:MAKS_MINIATUR]
    kafelki = []
    for m in kolejne:
        obraz = cv2.imread(str(katalog / m["plik"]))
        if obraz is None:
            continue
        h, w = obraz.shape[:2]
        obraz = cv2.resize(obraz, (MINIATURA_SZEROKOSC, int(round(h * MINIATURA_SZEROKOSC / w))))
        obraz = cv2.copyMakeBorder(obraz, 0, 22, 0, 0, cv2.BORDER_CONSTANT, value=(30, 30, 30))
        _napis(obraz, m["podpis"], (4, obraz.shape[0] - 7), 0.4)
        ramka = (60, 200, 60) if m["zaliczone"] else (150, 150, 150)
        kafelki.append(cv2.copyMakeBorder(obraz, 3, 3, 3, 3, cv2.BORDER_CONSTANT, value=ramka))
    szer_kafla = MINIATURA_SZEROKOSC + 6
    kolumny = max(1, min(KOLUMNY_KOLAZU, len(kafelki)))
    szerokosc = max(kolumny * szer_kafla, 900)
    wiersze_obrazu = []
    for i in range(0, len(kafelki), kolumny):
        rzad = kafelki[i : i + kolumny]
        wys = max(k.shape[0] for k in rzad)
        rzad = [cv2.copyMakeBorder(k, 0, wys - k.shape[0], 0, 0, cv2.BORDER_CONSTANT, value=(0, 0, 0)) for k in rzad]
        pasek = np.hstack(rzad)
        wiersze_obrazu.append(cv2.copyMakeBorder(pasek, 0, 0, 0, szerokosc - pasek.shape[1], cv2.BORDER_CONSTANT))
    gora = np.full((22 * len(naglowek) + 12, szerokosc, 3), 20, dtype=np.uint8)
    for i, tekst in enumerate(naglowek):
        _napis(gora, tekst, (8, 22 + 22 * i), 0.6)
    if not wiersze_obrazu:
        pusty = np.full((60, szerokosc, 3), 20, dtype=np.uint8)
        _napis(pusty, "Brak przekroczen linii w tej operacji.", (8, 36), 0.6)
        wiersze_obrazu = [pusty]
    return np.vstack([gora, *wiersze_obrazu])


def podglad(
    rgb: np.ndarray, linia, sledzone: list[tuple[str, int, tuple[float, float, float, float]]], napis: str
) -> bytes:
    """Klatka na żywo dla ekranu przy doku (JPEG): linia, ramki z identyfikatorami (P12, K7) i jeden wiersz napisu."""
    obraz = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    if linia is not None:
        cv2.line(obraz, (int(linia.x1), int(linia.y1)), (int(linia.x2), int(linia.y2)), (0, 255, 0), 2, cv2.LINE_AA)
    for klasa, id_toru, (x0, y0, x1, y1) in sledzone:
        kolor = KOLORY.get(klasa, (200, 200, 200))
        cv2.rectangle(obraz, (int(x0), int(y0)), (int(x1), int(y1)), kolor, 2)
        _napis(obraz, f"{SKROT.get(klasa, '?')}{id_toru}", (int(x0) + 2, max(12, int(y0) - 4)), 0.45)
    pasek = obraz[:22].copy()
    cv2.rectangle(pasek, (0, 0), (obraz.shape[1], 22), (0, 0, 0), -1)
    obraz[:22] = cv2.addWeighted(pasek, 0.6, obraz[:22], 0.4, 0)
    _napis(obraz, napis, (6, 16), 0.5)
    ok, bajty = cv2.imencode(".jpg", obraz, [cv2.IMWRITE_JPEG_QUALITY, 75])
    return bajty.tobytes() if ok else b""
