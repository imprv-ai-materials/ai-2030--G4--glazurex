"""Szkic ramek (prelabel) Grounding DINO dla 400 klatek `klatki_anotacja` z części trening i walidacja.

Uruchomienie z katalogu głównego repozytorium (wagi modelu pobiera `transformers` z Hugging Face do cache użytkownika,
poza repozytorium):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.prelabel.szkic

Co robi:

1. Wybiera klatki: nagrania z `klatki_anotacja/podzial_grupowy.parquet` w kolejności wierszy pliku, tylko części
   `trening` i `walidacja`, a w nagraniu klatki według nazwy pliku; bierze pierwsze `LICZBA_KLATEK`. Listę ścieżek
   zapisuje w `docs/c4_prelabel_lista.txt` (jedna ścieżka na wiersz). Części `test` nie dotyka.
2. Liczy Grounding DINO (`MODEL`, przypięta `REWIZJA`) z tekstami `TEKSTY` na MPS (karta graficzna Apple), a gdy go
   nie ma, na CPU. Każda ramka proponowana przez model ma wynik dla każdego tokenu tekstu; wynik frazy (np.
   „cardboard box”) to najwyższy wynik jej tokenów. Ramka dostaje klasę frazy o najwyższym wyniku, a ten wynik to
   wynik ramki. Drugą frazę i jej wynik zapisuję w `ramki.csv`, bo model często łączy dwie frazy (np. paleta
   z kartonami ma wysoki wynik i dla „pallet”, i dla „cardboard box”). W każdej klasie zostaje jedna z ramek
   nachodzących na siebie (NMS, IoU > `PROG_NMS`).
3. Zapisuje w `data_work/prelabel/` (nie w `data/`): `labels/<klatka>.txt` w formacie YOLO (klasa x y w h, 0-1;
   ramki z wynikiem ≥ `PROG_RAMKI`), `classes.txt`, `ramki.csv` (wszystkie ramki ≥ `PROG_CSV` z wynikiem, frazą,
   drugą frazą i pikselami, kolumna `w_yolo`), `czasy.csv`, `konfiguracja.json` i `README.txt` dla zespołu.
4. Mierzy czas na klatkę: odczyt JPEG, przygotowanie obrazu i tekstu, sieć, wybór ramek i NMS (bez zapisu pliku).
   Pierwsza klatka idzie raz na rozgrzewkę, bez pomiaru. Pierwsze `KONTROLA` klatek liczy jeszcze raz na tym samym
   urządzeniu i raz na CPU (sprawdziany P3 i P4 w `ocena.py`).
5. Woła `ocena.main()`: porównanie z ramkami zespołu (`labels_zespol`), 10 klatek z największą różnicą liczby ramek,
   podgląd ramek i tabele do raportu.

Klasy YOLO jak w danych zespołu (data/README.md, `instrukcja_anotacji_doki_v1.md`): 0 paleta, 1 karton,
2 wozek_widlowy, 3 osoba.
"""

import csv
import json
import platform
import time
from datetime import datetime
from pathlib import Path

import torch
from PIL import Image
from torchvision.ops import batched_nms
from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

from api.adapters.db.polaczenie import KATALOG_DANYCH, KATALOG_GLOWNY
from api.adapters.pliki import wideo

MODEL = "IDEA-Research/grounding-dino-base"
REWIZJA = "12bdfa3120f3e7ec7b434d90674b3396eccf88eb"
# Teksty dla detektora i klasy YOLO o tych samych indeksach.
TEKSTY = ["pallet", "cardboard box", "forklift", "person"]
KLASY = ["paleta", "karton", "wozek_widlowy", "osoba"]
# Do YOLO idą ramki z wynikiem ≥ 0,35: próg podniesiony z domyślnych 0,25 biblioteki (`threshold` w
# `post_process_grounded_object_detection`), żeby w szkicu było mniej fałszywych ramek. W ramki.csv zostają też ramki
# 0,25-0,35, więc próg da się zmienić bez ponownego liczenia.
PROG_RAMKI = 0.35
PROG_CSV = 0.25
PROG_NMS = 0.5
LICZBA_KLATEK = 400
CZESCI = ("trening", "walidacja")
KONTROLA = 40

PODZIAL = "data/wideo/klatki_anotacja/podzial_grupowy.parquet"
KATALOG_WYJSCIA = KATALOG_GLOWNY / "data_work" / "prelabel"
SCIEZKA_LISTY = KATALOG_GLOWNY / "docs" / "c4_prelabel_lista.txt"


def _nazwa(sciezka: str) -> str:
    return sciezka.rsplit("/", 1)[-1]


def wybierz_klatki(liczba: int | None = None) -> list[dict]:
    """Pierwsze `liczba` klatek: nagrania w kolejności pliku podziału (trening i walidacja), klatki według nazwy."""
    liczba = LICZBA_KLATEK if liczba is None else liczba
    podzial = wideo.wczytaj_parquet(PODZIAL)
    klipy = podzial[podzial["podzial"].isin(CZESCI)]
    obrazy: dict[str, list[str]] = {}
    for sciezka in wideo.pliki("klatki_anotacja/images", "*.jpg"):
        obrazy.setdefault(_nazwa(sciezka).split("_f", 1)[0], []).append(sciezka)
    wybrane = []
    for r in klipy.itertuples():
        for sciezka in sorted(obrazy.get(r.id_klipu, [])):
            if len(wybrane) == liczba:
                return wybrane
            wybrane.append(
                {"sciezka": sciezka, "klatka": _nazwa(sciezka), "nagranie": r.id_klipu, "podzial": r.podzial}
            )
    return wybrane


def frazy_tokenow(tokeny: list[str]) -> list[int]:
    """Numer frazy z `TEKSTY` dla każdego tokenu tekstu („pallet. cardboard box. …”); -1 dla [CLS], [SEP] i kropek."""
    frazy, numer = [], 0
    for t in tokeny:
        if t in ("[CLS]", "[SEP]", "[PAD]"):
            frazy.append(-1)
        elif t == ".":
            frazy.append(-1)
            numer += 1
        else:
            frazy.append(numer)
    if numer != len(TEKSTY) or max(frazy) != len(TEKSTY) - 1:
        raise ValueError(f"Tekst nie dzieli się na {len(TEKSTY)} fraz: {tokeny}")
    return frazy


def wyniki_fraz(logity: torch.Tensor, frazy: list[int]) -> torch.Tensor:
    """Wynik każdej frazy dla każdej ramki: najwyższy wynik (sigmoid) tokenów frazy; kształt (ramki, frazy)."""
    p = logity[:, : len(frazy)].sigmoid()
    numery = torch.tensor(frazy)
    return torch.stack([p[:, numery == i].max(dim=1).values for i in range(len(TEKSTY))], dim=1)


def ramki_z_wyjscia(logity: torch.Tensor, ramki_cxcywh: torch.Tensor, frazy: list[int], szerokosc: int, wysokosc: int):
    """Ramki z wynikiem ≥ PROG_CSV: piksele (x0, y0, x1, y1), wynik, klasa, druga klasa i jej wynik."""
    posortowane, kolejnosc = wyniki_fraz(logity, frazy).sort(dim=1, descending=True)
    zostaja = posortowane[:, 0] >= PROG_CSV
    cx, cy, w, h = ramki_cxcywh[zostaja].unbind(dim=1)
    xyxy = torch.stack(
        [(cx - w / 2) * szerokosc, (cy - h / 2) * wysokosc, (cx + w / 2) * szerokosc, (cy + h / 2) * wysokosc], dim=1
    )
    return (
        xyxy,
        posortowane[zostaja, 0],
        kolejnosc[zostaja, 0],
        kolejnosc[zostaja, 1],
        posortowane[zostaja, 1],
    )


class Detektor:
    def __init__(self, urzadzenie: str):
        self.urzadzenie = urzadzenie
        self.procesor = AutoProcessor.from_pretrained(MODEL, revision=REWIZJA)
        self.model = AutoModelForZeroShotObjectDetection.from_pretrained(MODEL, revision=REWIZJA).eval().to(urzadzenie)

    def _synchronizuj(self) -> None:
        if self.urzadzenie == "mps":
            torch.mps.synchronize()

    def wykryj(self, sciezka: str) -> tuple[list[dict], float, int]:
        """Ramki jednej klatki (≥ PROG_CSV, po NMS), czas w sekundach i liczba ramek usuniętych przez NMS."""
        self._synchronizuj()
        start = time.perf_counter()
        with Image.open(wideo.sciezka_pliku(sciezka)) as plik:
            obraz = plik.convert("RGB")
        wejscie = self.procesor(images=obraz, text=[TEKSTY], return_tensors="pt").to(self.urzadzenie)
        with torch.no_grad():
            wyjscie = self.model(**wejscie)
        frazy = frazy_tokenow(self.procesor.tokenizer.convert_ids_to_tokens(wejscie.input_ids[0].tolist()))
        szerokosc, wysokosc = obraz.size
        ramki, wyniki, klasy, drugie, drugie_wyniki = ramki_z_wyjscia(
            wyjscie.logits[0].detach().to("cpu", torch.float32),
            wyjscie.pred_boxes[0].detach().to("cpu", torch.float32),
            frazy,
            szerokosc,
            wysokosc,
        )
        zachowane = batched_nms(ramki, wyniki, klasy, PROG_NMS).tolist() if len(wyniki) else []
        self._synchronizuj()
        czas = time.perf_counter() - start
        wykrycia = []
        for i in zachowane:
            x0, y0, x1, y1 = (float(v) for v in ramki[i])
            x0, x1 = max(0.0, x0), min(float(szerokosc), x1)
            y0, y1 = max(0.0, y0), min(float(wysokosc), y1)
            wykrycia.append(
                {
                    "klasa": int(klasy[i]),
                    "tekst": TEKSTY[int(klasy[i])],
                    "wynik": round(float(wyniki[i]), 4),
                    "druga_klasa": int(drugie[i]),
                    "wynik_drugiej": round(float(drugie_wyniki[i]), 4),
                    "x0": round(x0, 1),
                    "y0": round(y0, 1),
                    "x1": round(x1, 1),
                    "y1": round(y1, 1),
                    "szerokosc_klatki": szerokosc,
                    "wysokosc_klatki": wysokosc,
                }
            )
        wykrycia.sort(key=lambda w: (-w["wynik"], w["klasa"]))
        return wykrycia, czas, len(wyniki) - len(zachowane)


def linia_yolo(w: dict) -> str:
    sz, wy = w["szerokosc_klatki"], w["wysokosc_klatki"]
    xc, yc = (w["x0"] + w["x1"]) / 2 / sz, (w["y0"] + w["y1"]) / 2 / wy
    bw, bh = (w["x1"] - w["x0"]) / sz, (w["y1"] - w["y0"]) / wy
    return f"{w['klasa']} {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}"


def _katalog_wyjscia(katalog: Path) -> Path:
    if katalog.resolve().is_relative_to(KATALOG_DANYCH.resolve()):
        raise ValueError(f"Wyniki nie mogą trafić do data/ (CLAUDE.md, zasada 1): {katalog}")
    (katalog / "labels").mkdir(parents=True, exist_ok=True)
    return katalog


def zapisz_liste(klatki: list[dict], sciezka: Path = SCIEZKA_LISTY) -> None:
    sciezka.write_text("".join(k["sciezka"] + "\n" for k in klatki), encoding="utf-8")


def zapisz_yolo(katalog: Path, klatka: str, wykrycia: list[dict]) -> None:
    linie = [linia_yolo(w) for w in wykrycia if w["wynik"] >= PROG_RAMKI]
    plik = katalog / "labels" / (klatka.removesuffix(".jpg") + ".txt")
    plik.write_text("".join(linia + "\n" for linia in linie), encoding="utf-8")


README = """Szkic ramek (prelabel) dla zespołu anotacji, klatki_anotacja: {liczba} klatek z części trening i walidacja.

To NIE są anotacje ani prawda. Ramki narysował automatycznie detektor {model} (rewizja {rewizja}) z tekstami
{teksty}. Każdą ramkę trzeba sprawdzić według instrukcja_anotacji_doki_v1.md: poprawić, usunąć albo dorysować.

- labels/<klatka>.txt: format YOLO (klasa x_środka y_środka szerokość wysokość, 0-1 względem klatki 1280 x 720),
  ramki z wynikiem detektora >= {prog_ramki}; klasy w classes.txt (0 paleta, 1 karton, 2 wozek_widlowy, 3 osoba).
- ramki.csv: wszystkie ramki >= {prog_csv} z wynikiem detektora, frazą i drugą frazą z jej wynikiem (kolumna w_yolo =
  trafiła do labels/). Wysoki wynik drugiej frazy znaczy, że detektor waha się między klasami (np. paleta z kartonami).
- Zdjęcia klatek: data/wideo/klatki_anotacja/images/ (nie kopiujemy ich). Lista klatek: docs/c4_prelabel_lista.txt.
- podglad/: 10 klatek, na których liczba ramek najbardziej różni się od ramek zespołu (linia ciągła = detektor,
  przerywana = zespół).
- Raport: docs/c4_prelabel.md. Odtworzenie: PYTHONPATH=api poetry run python -m api.ai.detektor_dok.prelabel.szkic
"""


def main(katalog: Path = KATALOG_WYJSCIA, liczba: int | None = None, kontrola: int = KONTROLA) -> None:
    katalog = _katalog_wyjscia(katalog)
    klatki = wybierz_klatki(liczba)
    zapisz_liste(klatki)
    urzadzenie = "mps" if torch.backends.mps.is_available() else "cpu"

    start = time.perf_counter()
    detektor = Detektor(urzadzenie)
    czas_wczytania = time.perf_counter() - start
    _, czas_rozgrzewki, _ = detektor.wykryj(klatki[0]["sciezka"])

    wiersze_ramek, wiersze_czasu = [], []
    usuniete_nms = 0

    def przebieg(det: Detektor, nazwa: str, lista: list[dict], zapisuj: bool) -> int:
        usuniete = 0
        for k in lista:
            wykrycia, czas, nms = det.wykryj(k["sciezka"])
            usuniete += nms
            wiersze_czasu.append(
                {"klatka": k["klatka"], "przebieg": nazwa, "urzadzenie": det.urzadzenie, "czas_s": round(czas, 4)}
            )
            for w in wykrycia:
                wiersze_ramek.append(
                    {"klatka": k["klatka"], "przebieg": nazwa, **w, "w_yolo": w["wynik"] >= PROG_RAMKI}
                )
            if zapisuj:
                zapisz_yolo(katalog, k["klatka"], wykrycia)
        return usuniete

    usuniete_nms = przebieg(detektor, "glowny", klatki, zapisuj=True)
    przebieg(detektor, "kontrola_ten_sam", klatki[:kontrola], zapisuj=False)
    if urzadzenie != "cpu":
        przebieg(Detektor("cpu"), "kontrola_cpu", klatki[:kontrola], zapisuj=False)

    pola_ramek = ["klatka", "przebieg", "klasa", "tekst", "wynik", "druga_klasa", "wynik_drugiej", "x0", "y0", "x1",
                  "y1", "szerokosc_klatki", "wysokosc_klatki", "w_yolo"]  # fmt: skip
    with (katalog / "ramki.csv").open("w", encoding="utf-8", newline="") as plik:
        zapis = csv.DictWriter(plik, fieldnames=pola_ramek)
        zapis.writeheader()
        zapis.writerows(wiersze_ramek)
    with (katalog / "czasy.csv").open("w", encoding="utf-8", newline="") as plik:
        zapis = csv.DictWriter(plik, fieldnames=["klatka", "przebieg", "urzadzenie", "czas_s"])
        zapis.writeheader()
        zapis.writerows(wiersze_czasu)
    (katalog / "classes.txt").write_text("".join(k + "\n" for k in KLASY), encoding="utf-8")
    import transformers

    konfiguracja = {
        "model": MODEL,
        "rewizja": REWIZJA,
        "teksty": TEKSTY,
        "klasy_yolo": KLASY,
        "klasa_ramki": "fraza z najwyższym wynikiem tokenów (sigmoid); wynik ramki = wynik tej frazy",
        "prog_ramki_yolo": PROG_RAMKI,
        "prog_csv": PROG_CSV,
        "prog_nms_iou": PROG_NMS,
        "klatki": len(klatki),
        "czesci": list(CZESCI),
        "kontrola_klatki": min(kontrola, len(klatki)),
        "urzadzenie": urzadzenie,
        "komputer": f"{platform.platform()} ({platform.machine()})",
        "transformers": transformers.__version__,
        "torch": torch.__version__,
        "czas_wczytania_modelu_s": round(czas_wczytania, 2),
        "czas_rozgrzewki_s": round(czas_rozgrzewki, 3),
        "ramki_usuniete_nms": usuniete_nms,
        "utworzono": datetime.now().isoformat(timespec="seconds"),
    }
    (katalog / "konfiguracja.json").write_text(json.dumps(konfiguracja, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (katalog / "README.txt").write_text(
        README.format(
            liczba=len(klatki),
            model=MODEL,
            rewizja=REWIZJA,
            teksty=", ".join(f"„{t}”" for t in TEKSTY),
            prog_ramki=PROG_RAMKI,
            prog_csv=PROG_CSV,
        ),
        encoding="utf-8",
    )

    from api.ai.detektor_dok.prelabel import ocena

    ocena.main(katalog)


if __name__ == "__main__":
    main()
