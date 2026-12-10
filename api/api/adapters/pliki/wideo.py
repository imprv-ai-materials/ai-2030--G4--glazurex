"""Klipy i klatki z kamer nad dokami w `data/wideo/`, tylko do odczytu.

Klip wskazuje kolumna `klipy_metadane.sciezka` (np. `data/wideo/klipy/KL-001.mp4`), klatkę jej ścieżka względem
katalogu głównego repozytorium (np. `data/wideo/klatki_v1/V1-001.jpg`). Moduł niczego nie zapisuje w `data/`
(CLAUDE.md, zasada 1) i nie otwiera plików spoza `data/wideo/`.

Prawdy do oceny końcowej moduł nie otwiera: `klipy_test_gt.parquet` oraz anotacji klatek nocnych (`test_noc/labels/`,
`test_noc/coco.json`). Nazwy tych plików wolno wypisać (`pliki`), a zdjęcia `test_noc/images/` wolno otworzyć, żeby
odczytać nagłówek JPEG; ich zawartość służy tylko do oceny wersji. Ramki zespołu z części `test` podziału grupowego
`klatki_anotacja` traktuje tak samo: `coco_zespolu` ich nie zwraca.
"""

import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from PIL import Image

from api.adapters.db.polaczenie import KATALOG_GLOWNY

# Pliki i katalogi z prawdą do oceny końcowej, względem `data/wideo/` (CLAUDE.md, zasada 1).
ZAMKNIETE = ("klipy_test_gt.parquet", "test_noc/labels", "test_noc/coco.json")
COCO_ZESPOLU = "klatki_anotacja/labels_zespol/zespol_coco.json"
PODZIAL_KLATEK = "data/wideo/klatki_anotacja/podzial_grupowy.parquet"
# Część podziału grupowego `klatki_anotacja`, którą traktujemy jak zbiór testowy (docs/c4_dane.md).
CZESC_TESTOWA = "test"


def _katalog_wideo(katalog_glowny: Path) -> Path:
    return (katalog_glowny / "data" / "wideo").resolve()


def sciezka_pliku(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> Path:
    """Pełna ścieżka pliku; błąd, gdy wskazuje poza `data/wideo/` albo na prawdę do oceny końcowej."""
    pelna = (katalog_glowny / sciezka).resolve()
    katalog = _katalog_wideo(katalog_glowny)
    if not pelna.is_relative_to(katalog):
        raise ValueError(f"Ścieżka poza data/wideo/: {sciezka}")
    if any(pelna == katalog / z or pelna.is_relative_to(katalog / z) for z in ZAMKNIETE):
        raise ValueError(f"Plik zamknięty do oceny końcowej (CLAUDE.md, zasada 1): {sciezka}")
    return pelna


def pliki(podkatalog: str, wzorzec: str, katalog_glowny: Path = KATALOG_GLOWNY) -> list[str]:
    """Nazwy plików w podkatalogu `data/wideo/` (względem katalogu głównego), bez otwierania plików."""
    katalog = _katalog_wideo(katalog_glowny)
    znalezione = (katalog / podkatalog).glob(wzorzec)
    return sorted(p.relative_to(katalog_glowny.resolve()).as_posix() for p in znalezione if p.is_file())


def rozmiar_pliku(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> int:
    return sciezka_pliku(sciezka, katalog_glowny).stat().st_size


def wczytaj_bajty(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> bytes:
    """Zawartość pliku bez zmian (np. JPEG klatki do wysłania modelowi)."""
    return sciezka_pliku(sciezka, katalog_glowny).read_bytes()


def wczytaj_parquet(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> pd.DataFrame:
    """Tabela z pliku Parquet w kolejności wierszy z pliku (np. `klatki_anotacja/podzial_grupowy.parquet`)."""
    return pq.read_table(sciezka_pliku(sciezka, katalog_glowny)).to_pandas()


def ramki_yolo(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> list[tuple[int, float, float, float, float]]:
    """Ramki z pliku YOLO TXT: (klasa, x środka, y środka, szerokość, wysokość), współrzędne 0-1 względem klatki."""
    ramki = []
    for wiersz in sciezka_pliku(sciezka, katalog_glowny).read_text(encoding="utf-8").splitlines():
        pola = wiersz.split()
        if pola:
            ramki.append((int(pola[0]), *(float(p) for p in pola[1:5])))
    return ramki


def md5_pliku(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> str:
    """Skrót MD5 zawartości pliku (do szukania kopii bajt w bajt)."""
    return hashlib.md5(wczytaj_bajty(sciezka, katalog_glowny)).hexdigest()


def _otworz_klip(sciezka: str, katalog_glowny: Path, watki_dekodowania: int | None = None) -> cv2.VideoCapture:
    pelna = str(sciezka_pliku(sciezka, katalog_glowny))
    if watki_dekodowania is None:
        klip = cv2.VideoCapture(pelna)
    else:
        klip = cv2.VideoCapture(pelna, cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, int(watki_dekodowania)])
    if not klip.isOpened():
        raise OSError(f"Nie da się otworzyć klipu: {sciezka}")
    return klip


def naglowek_klipu(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> dict:
    """Kodek, wymiary, fps i liczba klatek zapisane w nagłówku pliku MP4 (bez dekodowania)."""
    klip = _otworz_klip(sciezka, katalog_glowny)
    try:
        fourcc = int(klip.get(cv2.CAP_PROP_FOURCC))
        return {
            "sciezka": sciezka,
            "kodek": fourcc.to_bytes(4, "little").decode("ascii", errors="replace").strip(),
            "szerokosc": int(klip.get(cv2.CAP_PROP_FRAME_WIDTH)),
            "wysokosc": int(klip.get(cv2.CAP_PROP_FRAME_HEIGHT)),
            "fps": float(klip.get(cv2.CAP_PROP_FPS)),
            "klatek_w_naglowku": int(klip.get(cv2.CAP_PROP_FRAME_COUNT)),
            "bajty": rozmiar_pliku(sciezka, katalog_glowny),
        }
    finally:
        klip.release()


def policz_klatki(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> int:
    """Liczba klatek, które da się odczytać z pliku po kolei, od pierwszej do ostatniej."""
    klip = _otworz_klip(sciezka, katalog_glowny)
    try:
        n = 0
        while klip.grab():
            n += 1
        return n
    finally:
        klip.release()


def klatki_klipu(
    sciezka: str,
    co_ile: int = 1,
    katalog_glowny: Path = KATALOG_GLOWNY,
    zwracaj_pominiete: bool = False,
    watki_dekodowania: int | None = None,
) -> Iterator[tuple[int, np.ndarray | None]]:
    """Kolejne klatki klipu (numer od 0, obraz RGB uint8), co `co_ile` klatek, zaczynając od klatki 0.

    Klatki pomiędzy są zdekodowane (H.264 tego wymaga), ale bez konwersji na obraz; przy `zwracaj_pominiete` wracają
    jako `(nr, None)`. `watki_dekodowania` ustawia liczbę wątków dekodera FFmpeg (domyślnie wybiera OpenCV).
    """
    klip = _otworz_klip(sciezka, katalog_glowny, watki_dekodowania)
    try:
        nr = 0
        while klip.grab():
            if nr % co_ile == 0:
                ok, bgr = klip.retrieve()
                if not ok:
                    break
                yield nr, cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            elif zwracaj_pominiete:
                yield nr, None
            nr += 1
    finally:
        klip.release()


def klatka_klipu(sciezka: str, nr: int, katalog_glowny: Path = KATALOG_GLOWNY) -> np.ndarray:
    """Klatka o numerze `nr` (od 0) jako obraz RGB uint8; czyta klip po kolei, więc trafia dokładnie w tę klatkę."""
    for numer, obraz in klatki_klipu(sciezka, 1, katalog_glowny):
        if numer == nr:
            return obraz
    raise IndexError(f"Klip {sciezka} nie ma klatki {nr}")


def jasnosc(rgb: np.ndarray) -> float:
    """Średnia jasność obrazu RGB (0 = czerń, 255 = biel; wagi kanałów 0,299, 0,587 i 0,114)."""
    return float((rgb[..., :3].astype(np.float64) @ np.array([0.299, 0.587, 0.114])).mean())


def opis_jpeg(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> dict:
    """Format, wymiary, tryb kolorów, rozmiar i skrót MD5 zawartości pliku obrazu."""
    pelna = sciezka_pliku(sciezka, katalog_glowny)
    zawartosc = pelna.read_bytes()
    with Image.open(pelna) as obraz:
        return {
            "sciezka": sciezka,
            "format": obraz.format,
            "szerokosc": obraz.size[0],
            "wysokosc": obraz.size[1],
            "tryb": obraz.mode,
            "bajty": len(zawartosc),
            "md5": hashlib.md5(zawartosc).hexdigest(),
        }


def wczytaj_rgb(sciezka: str, katalog_glowny: Path = KATALOG_GLOWNY) -> np.ndarray:
    """Klatka JPEG jako tablica (wysokość, szerokość, 3) uint8 w RGB."""
    with Image.open(sciezka_pliku(sciezka, katalog_glowny)) as obraz:
        return np.asarray(obraz.convert("RGB"))


def obrazy_coco_zespolu(katalog_glowny: Path = KATALOG_GLOWNY) -> list[dict]:
    """Opisy klatek (`images`) z COCO zespołu anotacji `klatki_anotacja`: plik, klip, oświetlenie, wymiary, anotator.

    Same opisy klatek, bez ramek (`annotations`), bo w tym pliku są też klatki z części testowej podziału grupowego.
    """
    with sciezka_pliku(f"data/wideo/{COCO_ZESPOLU}", katalog_glowny).open(encoding="utf-8") as plik:
        return json.load(plik)["images"]


def coco_zespolu(
    czesci: tuple[str, ...] = ("trening", "walidacja"),
    katalog_glowny: Path = KATALOG_GLOWNY,
    *,
    przenosze_test_do_nowej_instrukcji: bool = False,
) -> dict:
    """COCO zespołu anotacji tylko dla nagrań z podanych części podziału grupowego `klatki_anotacja`.

    Zwraca `{"images", "annotations", "categories"}`; opis klatki ma dodatkowo `podzial`. Części `test` funkcja
    domyślnie nie zwraca i odmawia, gdy się o nią poprosi: jej ramki służą tylko do oceny wersji detektora (CLAUDE.md,
    zasada 1).
    Jedyny wyjątek to jawne `przenosze_test_do_nowej_instrukcji=True`: przeniesienie prawdy testowej regułą ustaloną na
    treningu i walidacji do nowej wersji instrukcji anotacji (bez oglądania ramek i bez strojenia na nich).
    Plik COCO jest jeden na wszystkie części, więc ramki części testowej odrzuca zaraz po odczycie.
    """
    if CZESC_TESTOWA in czesci and not przenosze_test_do_nowej_instrukcji:
        raise ValueError("Ramki części testowej klatki_anotacja służą tylko do oceny końcowej (CLAUDE.md, zasada 1)")
    podzial = wczytaj_parquet(PODZIAL_KLATEK, katalog_glowny)
    czesc_nagrania = dict(zip(podzial["id_klipu"], podzial["podzial"]))
    with sciezka_pliku(f"data/wideo/{COCO_ZESPOLU}", katalog_glowny).open(encoding="utf-8") as plik:
        coco = json.load(plik)
    obrazy = [
        {**opis, "podzial": czesc_nagrania[opis["id_klipu"]]}
        for opis in coco["images"]
        if czesc_nagrania.get(opis["id_klipu"]) in czesci
    ]
    numery = {opis["id"] for opis in obrazy}
    ramki = [a for a in coco["annotations"] if a["image_id"] in numery]
    return {"images": obrazy, "annotations": ramki, "categories": coco["categories"]}


def prawda_test_noc_do_oceny_koncowej(*, ocena_koncowa: bool = False, katalog_glowny: Path = KATALOG_GLOWNY) -> dict:
    """Anotacje klatek nocnych `test_noc` (pliki YOLO i opisy klatek z `coco.json`) do oceny końcowej wersji detektora.

    Wolno ich użyć tylko do oceny wersji wpisywanej do `evals/porownanie.md` (CLAUDE.md, zasada 1), nigdy do uczenia ani
    strojenia progów, dlatego funkcja wymaga jawnego `ocena_koncowa=True`. Zwraca `{"etykiety": {klatka: bajty pliku
    YOLO}, "obrazy": [opis klatki z coco.json]}`; ramek z `coco.json` nie zwraca (te same ramki są w plikach YOLO).
    """
    if not ocena_koncowa:
        raise ValueError("Anotacje test_noc służą tylko do oceny końcowej: podaj jawnie ocena_koncowa=True")
    katalog = _katalog_wideo(katalog_glowny) / "test_noc"
    etykiety = {p.stem + ".jpg": p.read_bytes() for p in sorted((katalog / "labels").glob("*.txt"))}
    with (katalog / "coco.json").open(encoding="utf-8") as plik:
        obrazy = json.load(plik)["images"]
    return {"etykiety": etykiety, "obrazy": obrazy}


def prawda_klipow_test_do_oceny_koncowej(*, ocena_koncowa: bool = False, katalog_glowny: Path = KATALOG_GLOWNY):
    """Liczby palet i kartonów policzone ręcznie dla 160 klipów testowych (`klipy_test_gt.parquet`).

    Wolno je otworzyć jeden raz, do oceny końcowej licznika wpisywanej do `evals/porownanie.md` (CLAUDE.md, zasada 1),
    nigdy do strojenia, dlatego funkcja wymaga jawnego `ocena_koncowa=True`. Pilnowanie, że ocena końcowa idzie raz,
    należy do skryptu oceny (np. `ai/detektor_dok/evals/c4_licznik_v3.py`).
    """
    if not ocena_koncowa:
        raise ValueError("klipy_test_gt służy tylko do oceny końcowej: podaj jawnie ocena_koncowa=True")
    return pq.read_table(_katalog_wideo(katalog_glowny) / "klipy_test_gt.parquet").to_pandas()
