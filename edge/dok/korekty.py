"""Korekta magazyniera i paczka do dogrywania danych (eksport do anotacji).

Magazynier na ekranie przy doku (`ui/app/dok`) poprawia wynik zamkniętej operacji: wpisuje liczbę palet i kartonów,
którą widział, i wybiera powód. Korekta nie zmienia wyniku licznika ani dowodów (kolaż zostaje, jaki był). Zapisujemy
ją obok jako nowy wiersz, a obowiązuje ostatnia.

Paczka do dogrywania (`dogrywanie/<id korekty>/` w katalogu danych modułu) to materiał dla zespołu anotacji, żeby
detektor nauczył się przypadków, w których się pomylił:
- `klip.mp4`: nagranie operacji (kopia pliku źródłowego albo surowe nagranie strumienia na żywo);
- `klatki/<nr klatki>.jpg`: surowe klatki (bez rysunków) co `CO_ILE_KLATEK` klatek i każda klatka przekroczenia linii;
- `etykiety_modelu/<nr klatki>.txt`: ramki detektora na tych klatkach w formacie YOLO (klasa, środek i rozmiar
  w ułamkach klatki; klasy jak w `ai/detektor_dok/base.KLASY`), od pewności `PROG_PODPOWIEDZI`. To podpowiedź do
  poprawienia, a nie prawda;
- `opis.json`: operacja, wynik licznika, dokument, korekta (liczby, powód, kto, kiedy), linia, model i SHA-256 plików.
Serwer zabiera paczki przez `/sync/korekty` (`doki_bc/dogrywanie.py`).
"""

import json
import shutil
from datetime import datetime
from pathlib import Path

import cv2

from api.adapters.kamera.strumien import Strumien, czy_strumien, sciezka_pliku
from api.ai.detektor_dok.base import KLASY
from edge.dok import dowody
from edge.dok.magazyn import Magazyn

POWODY = {
    "paleta_pietrowa": "dwie palety na jednym wózku (jedna na drugiej)",
    "zasloniety": "towar był zasłonięty (wózek, człowiek, drugi wózek)",
    "nie_przejechalo": "licznik policzył coś, co nie przejechało przez bramę",
    "zawrocil": "towar wjechał i wrócił",
    "inny": "inny powód (opisz)",
}
CO_ILE_KLATEK = 15
PROG_PODPOWIEDZI = 0.25
MAKS_SZTUK = 999


class BladKorekty(ValueError):
    """Korekta niepoprawna albo operacja jeszcze nie zamknięta."""


class OperacjaNieZamknieta(BladKorekty):
    """Operacja jeszcze trwa: licznik nie ma wyniku końcowego."""


def sprawdz(palety, kartony, powod: str, opis: str | None, kto: str) -> None:
    for nazwa, x in (("palet", palety), ("kartonów", kartony)):
        if not isinstance(x, int) or isinstance(x, bool) or not 0 <= x <= MAKS_SZTUK:
            raise BladKorekty(f"Liczba {nazwa} musi być liczbą całkowitą od 0 do {MAKS_SZTUK}.")
    if powod not in POWODY:
        raise BladKorekty("Wybierz powód korekty z listy.")
    if powod == "inny" and not (opis or "").strip():
        raise BladKorekty("Przy powodzie „inny” opisz krótko, co się stało.")
    if not (kto or "").strip():
        raise BladKorekty("Wybierz swój numer magazyniera.")


def zrodlo_klipu(magazyn: Magazyn, liczenie: dict) -> Path:
    """Nagranie operacji: surowe nagranie strumienia albo plik źródłowy (pliki z data/ tylko przez adapter wideo)."""
    if liczenie.get("plik_nagrania"):
        return magazyn.katalog / liczenie["plik_nagrania"]
    if czy_strumien(liczenie["zrodlo"]):
        raise BladKorekty("Brak nagrania tej operacji ze strumienia, więc paczki do dogrywania nie da się złożyć.")
    return sciezka_pliku(liczenie["zrodlo"])


def zloz_paczke(magazyn: Magazyn, liczenie: dict, korekta: dict, detektor) -> tuple[str, dict, int]:
    """Paczka do dogrywania dla korekty; zwraca katalog (względem danych modułu), pliki z SHA-256 i liczbę klatek."""
    katalog = magazyn.katalog / "dogrywanie" / str(korekta["id"])
    if katalog.exists():
        shutil.rmtree(katalog)
    (katalog / "klatki").mkdir(parents=True)
    (katalog / "etykiety_modelu").mkdir()
    klip = katalog / "klip.mp4"
    shutil.copy2(zrodlo_klipu(magazyn, liczenie), klip)

    klatki_przekroczen = {p["nr_klatki"] for p in magazyn.przekroczenia(liczenie["id"])}
    klatki = 0
    for nr, rgb in Strumien(str(klip)).klatki():
        if nr % CO_ILE_KLATEK and nr not in klatki_przekroczen:
            continue
        h, w = rgb.shape[:2]
        cv2.imwrite(str(katalog / "klatki" / f"{nr:06d}.jpg"), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR),
                    [cv2.IMWRITE_JPEG_QUALITY, 95])  # fmt: skip
        tablica, _ = detektor.wykryj_tablica(rgb, PROG_PODPOWIEDZI)
        wiersze = [
            f"{int(k)} {(x0 + x1) / 2 / w:.6f} {(y0 + y1) / 2 / h:.6f} {(x1 - x0) / w:.6f} {(y1 - y0) / h:.6f}"
            for x0, y0, x1, y1, _p, k in tablica
        ]
        (katalog / "etykiety_modelu" / f"{nr:06d}.txt").write_text("\n".join(wiersze) + ("\n" if wiersze else ""))
        klatki += 1

    pliki = {
        p.relative_to(katalog).as_posix(): dowody.sha256_pliku(p) for p in sorted(katalog.rglob("*")) if p.is_file()
    }
    opis = {
        "modul": liczenie["modul"],
        "id_liczenia": liczenie["id"],
        "id_korekty": korekta["id"],
        "nr_operacji": liczenie["nr_operacji"],
        "id_doku": liczenie["id_doku"],
        "nr_dokumentu": liczenie["nr_dokumentu"],
        "typ": liczenie["typ"],
        "licznik": {"palety": liczenie["palety"], "kartony": liczenie["kartony"]},
        "dokument": {"palety": liczenie["palety_wg_dokumentu"], "kartony": liczenie["kartony_wg_dokumentu"]},
        "korekta": {k: korekta[k] for k in ("palety", "kartony", "powod", "opis_powodu", "kto", "kiedy")},
        "linia": liczenie["linia"],
        "wersja_modelu": liczenie["wersja_modelu"],
        "sha256_modelu": liczenie["sha256_modelu"],
        "klasy": list(KLASY),
        "etykiety_modelu": f"YOLO, pewność ≥ {PROG_PODPOWIEDZI}; podpowiedź do poprawienia, nie prawda",
        "klatki": f"co {CO_ILE_KLATEK} klatek i klatki przekroczeń linii",
        "pliki": pliki,
        "zlozono": datetime.now().isoformat(timespec="seconds"),
    }
    (katalog / "opis.json").write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    pliki["opis.json"] = dowody.sha256_pliku(katalog / "opis.json")
    return magazyn.wzgledna(katalog), pliki, klatki


def zapisz_korekte(magazyn: Magazyn, liczenie: dict, dane: dict, detektor) -> dict:
    """Nowy wiersz korekty i paczka do dogrywania; błąd paczki zapisujemy przy korekcie (korekta i tak obowiązuje)."""
    if liczenie["stan"] != "zamkniete":
        raise OperacjaNieZamknieta("Operację można poprawić dopiero po jej zakończeniu.")
    sprawdz(
        dane.get("palety"), dane.get("kartony"), dane.get("powod", ""), dane.get("opis_powodu"), dane.get("kto", "")
    )
    wiersz = {
        "id_liczenia": liczenie["id"],
        "nr_operacji": liczenie["nr_operacji"],
        "kto": dane["kto"].strip(),
        "kiedy": datetime.now().isoformat(timespec="seconds"),
        "palety_licznik": liczenie["palety"],
        "kartony_licznik": liczenie["kartony"],
        "palety": dane["palety"],
        "kartony": dane["kartony"],
        "powod": dane["powod"],
        "opis_powodu": (dane.get("opis_powodu") or "").strip() or None,
    }
    wiersz["id"] = magazyn.dodaj_korekte(wiersz)
    try:
        katalog, pliki, klatki = zloz_paczke(magazyn, liczenie, wiersz, detektor)
        magazyn.zmien_korekte(wiersz["id"], katalog_paczki=katalog, pliki_paczki=pliki, klatki_paczki=klatki)
    except (OSError, BladKorekty, ValueError) as blad:
        magazyn.zmien_korekte(wiersz["id"], blad_paczki=f"{type(blad).__name__}: {blad}")
    return magazyn.korekta(wiersz["id"])


def po_korekcie(liczenie: dict, korekta: dict | None) -> dict:
    """Obowiązujące liczby (po ostatniej korekcie albo z licznika) i porównanie z dokumentem."""
    palety = korekta["palety"] if korekta else liczenie.get("palety")
    kartony = korekta["kartony"] if korekta else liczenie.get("kartony")
    prog = liczenie.get("prog_niezgodnosci") or 0
    roznice = [
        None if dok is None or x is None else int(x) - int(dok)
        for x, dok in ((palety, liczenie.get("palety_wg_dokumentu")), (kartony, liczenie.get("kartony_wg_dokumentu")))
    ]
    znane = [abs(r) for r in roznice if r is not None]
    wynik = "brak_dokumentu" if not znane else ("niezgodnosc_do_potwierdzenia" if max(znane) >= prog else "zgodne")
    return {
        "palety": palety,
        "kartony": kartony,
        "roznica_palet": roznice[0],
        "roznica_kartonow": roznice[1],
        "wynik": wynik,
        "zrodlo": "korekta" if korekta else "licznik",
    }
