"""Liczenie jednej operacji na żywo: strumień → detektor ONNX → ByteTrack i linia → klatki dowodowe → zamknięcie.

**Dane operacji** (`ustal_dane`), w tej kolejności, każde pole osobno (skąd przyszło, zapisuje `zrodla_danych`):
1. treść żądania `POST /operacje` (WMS może je podać przy otwarciu operacji);
2. lokalna kopia WMS (`adapters/pliki/wms.py`): numer dokumentu, dok, typ, palety i kartony wg dokumentu;
3. linia licząca: z metadanych klipu tej operacji (`klipy_metadane`, symulacja) albo z pliku linii doków
   (`GLAZUREX_DOK_LINIE`). Linia jest w pikselach klatki `rozmiar_linii` (domyślnie 640 × 360, jak w metadanych);
   przy innym rozmiarze obrazu przeliczamy ją proporcjonalnie.
Bez typu operacji albo bez linii liczenie nie startuje (licznik v3b potrzebuje obu).

**Pętla** (osobny wątek na operację): każda klatka przez `versions/v4_onnx` (wątki ONNX Runtime z ustawień modułu),
licznik `doki_bc/licznik.Licznik` z ustawieniami `licznik_v3.linia_z_kierunkiem` z `doki_bc/zalozenia.yaml`, detekcja
na każdej klatce (co 2. klatkę psuje liczenie kartonów, docs/c4_edge.md). Gdy tor przetnie linię w tej klatce,
zapisujemy klatkę dowodową i wiersz `przekroczenia` (klasa, tor, kierunek, ramka, dok, dokument, czas).

**Czas** przekroczenia = `czas_poczatku` + numer klatki / fps źródła. Przy kamerze na żywo `czas_poczatku` to chwila
startu liczenia, a przy pliku podaje go żądanie (domyślnie też chwila startu).

**Zamknięcie** (`zamknij`): koniec pliku (przy `zamknij_po_koncu`) albo `POST /operacje/{nr}/zamknij`. Koniec
strumienia na żywo nie zamyka operacji (mogła to być przerwa w sieci): stan `zrodlo_zakonczone` czeka na zamknięcie.
Wynik licznika to saldo v3b. Każde przekroczenie dostaje ocenę: zaliczone jest ostatnie przekroczenie toru w kierunku
jego wyniku netto (tor od minimalnej długości z wynikiem ±1); pozostałe mają powód. Suma zaliczonych przekroczeń
ze znakiem kierunku operacji równa się wynikowi licznika (sprawdzamy to przy każdym zamknięciu). Potem kolaż, jego
SHA-256 i porównanie z dokumentem: niezgodność do potwierdzenia, gdy |licznik − dokument| ≥ próg z `zalozenia.yaml`
(`niezgodnosc_z_dokumentem.prog_sztuk`) dla palet albo kartonów.
"""

import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import cv2
import numpy as np
import yaml

from api.adapters.kamera.strumien import Strumien
from api.adapters.pliki import wideo, wms
from api.ai.detektor_dok.base import KLASY, Ramka
from api.contexts_boundaries.doki_bc.licznik import KIERUNEK_OCZEKIWANY, KLASY_LICZONE, Licznik, Linia, Ustawienia
from edge.dok import dowody
from edge.dok.magazyn import Magazyn

METADANE_KLIPOW = "data/wideo/klipy_metadane.parquet"
CO_ILE_PODGLAD = 3  # klatka podglądu co 3 klatki źródła (5 na sekundę przy 15 fps kamery)
ROZMIAR_LINII = (640, 360)
WYNIKI = ("zgodne", "niezgodnosc_do_potwierdzenia", "brak_dokumentu")


class BrakDanychOperacji(ValueError):
    """Bez typu operacji albo linii liczącej licznik nie wystartuje."""


@dataclass
class DaneOperacji:
    nr_operacji: str
    typ: str
    linia: Linia
    rozmiar_linii: tuple[int, int] = ROZMIAR_LINII
    nr_dokumentu: str | None = None
    id_doku: int | None = None
    palety_wg_dokumentu: int | None = None
    kartony_wg_dokumentu: int | None = None
    zrodla: dict = field(default_factory=dict)


def linia_z_slownika(d: dict) -> Linia:
    kierunek = d.get("kierunek_do_hali", "0,1")
    if isinstance(kierunek, (list, tuple)):
        kierunek = ",".join(str(v) for v in kierunek)
    return Linia.z_metadanych(
        {
            "linia_x1": d["x1"],
            "linia_y1": d["y1"],
            "linia_x2": d["x2"],
            "linia_y2": d["y2"],
            "kierunek_do_hali": kierunek,
        }
    )


def linia_z_klipu(nr_operacji: str) -> Linia | None:
    """Linia licząca z metadanych klipu tej operacji (symulacja: każdy klip ma własną linię)."""
    meta = wideo.wczytaj_parquet(METADANE_KLIPOW)
    wiersz = meta[meta["nr_operacji"] == nr_operacji]
    return Linia.z_metadanych(wiersz.iloc[0].to_dict()) if len(wiersz) else None


def wczytaj_linie_dokow(sciezka: Path | None) -> dict[int, dict]:
    if sciezka is None or not Path(sciezka).exists():
        return {}
    return {int(k): v for k, v in (yaml.safe_load(Path(sciezka).read_text(encoding="utf-8")) or {}).items()}


def ustal_dane(nr_operacji: str, zadanie: dict, linie_dokow: dict[int, dict]) -> DaneOperacji:
    zadanie = {k: v for k, v in zadanie.items() if v is not None}
    z_wms = wms.operacja(nr_operacji) or {}
    zrodla, pola = {}, {}
    for pole in ("nr_dokumentu", "id_doku", "typ", "palety_wg_dokumentu", "kartony_wg_dokumentu"):
        if pole in zadanie:
            pola[pole], zrodla[pole] = zadanie[pole], "zadanie"
        elif z_wms.get(pole) is not None:
            pola[pole], zrodla[pole] = z_wms[pole], "wms"
    if pola.get("typ") not in KIERUNEK_OCZEKIWANY:
        raise BrakDanychOperacji(f"Operacja {nr_operacji}: brak typu PZ/WZ w żądaniu i w WMS")
    rozmiar = tuple(zadanie.get("rozmiar_linii") or ROZMIAR_LINII)
    if zadanie.get("linia"):
        linia, zrodla["linia"] = linia_z_slownika(zadanie["linia"]), "zadanie"
    elif (z_klipu := linia_z_klipu(nr_operacji)) is not None:
        linia, zrodla["linia"] = z_klipu, "klipy_metadane"
    elif pola.get("id_doku") is not None and int(pola["id_doku"]) in linie_dokow:
        cfg = linie_dokow[int(pola["id_doku"])]
        linia, zrodla["linia"] = linia_z_slownika(cfg), "linie_dokow"
        rozmiar = tuple(cfg.get("rozmiar", rozmiar))
    else:
        raise BrakDanychOperacji(f"Operacja {nr_operacji}: brak linii liczącej (żądanie, klip, plik linii doków)")
    return DaneOperacji(
        nr_operacji=nr_operacji,
        typ=pola["typ"],
        linia=linia,
        rozmiar_linii=rozmiar,
        zrodla=zrodla,
        **{k: v for k, v in pola.items() if k != "typ"},
    )


def przeskaluj_linie(linia: Linia, z: tuple[int, int], na: tuple[int, int]) -> Linia:
    if tuple(z) == tuple(na) or not na[0] or not na[1]:
        return linia
    sx, sy = na[0] / z[0], na[1] / z[1]
    return Linia(linia.x1 * sx, linia.y1 * sy, linia.x2 * sx, linia.y2 * sy, linia.kierunek_do_hali)


def porownaj(palety: int, kartony: int, dane: DaneOperacji, prog: int) -> dict:
    """Różnica licznik − dokument; niezgodność, gdy |różnica| ≥ prog dla palet albo kartonów."""
    roznice = {}
    for klasa, licznik, dokument in (
        ("palet", palety, dane.palety_wg_dokumentu),
        ("kartonow", kartony, dane.kartony_wg_dokumentu),
    ):
        roznice[klasa] = None if dokument is None else int(licznik) - int(dokument)
    znane = [abs(r) for r in roznice.values() if r is not None]
    if not znane:
        wynik = "brak_dokumentu"
    else:
        wynik = "niezgodnosc_do_potwierdzenia" if max(znane) >= prog else "zgodne"
    return {"roznica_palet": roznice["palet"], "roznica_kartonow": roznice["kartonow"], "wynik": wynik}


def ocen_przekroczenia(licznik: Licznik, przekroczenia: list[dict]) -> list[tuple[int, bool, str | None]]:
    """Zaliczone: ostatnie przekroczenie toru w kierunku jego wyniku netto (tor od minimalnej długości)."""
    min_dl = licznik.ustawienia.min_dlugosc_toru
    wynik, reprezentant = [], {}
    for p in przekroczenia:
        tor = licznik.tory[p["klasa"]].get(p["id_toru"])
        if tor is None or tor.dlugosc() < min_dl:
            continue
        netto = tor.netto()
        if netto != 0 and p["kierunek"] == netto:
            reprezentant[(p["klasa"], p["id_toru"])] = p["id"]
    for p in przekroczenia:
        tor = licznik.tory[p["klasa"]].get(p["id_toru"])
        if tor is None or tor.dlugosc() < min_dl:
            wynik.append((p["id"], False, f"tor krotszy niz {min_dl} klatek"))
        elif tor.netto() == 0:
            wynik.append((p["id"], False, "przejazdy tam i z powrotem znosza sie"))
        elif reprezentant.get((p["klasa"], p["id_toru"])) == p["id"]:
            wynik.append((p["id"], True, None))
        else:
            wynik.append((p["id"], False, "inne przekroczenie tego samego toru"))
    return wynik


class LiczenieOperacji:
    """Jedno liczenie operacji w osobnym wątku; stan na żywo przez `stan()`, koniec przez `zamknij()`."""

    def __init__(
        self,
        magazyn: Magazyn,
        modul: str,
        dane: DaneOperacji,
        zrodlo: str,
        detektor,
        ustawienia_licznika: Ustawienia,
        prog_niezgodnosci: int,
        czas_poczatku: datetime | None = None,
        tempo_rzeczywiste: bool = False,
        zamknij_po_koncu: bool = True,
    ) -> None:
        self.id = uuid.uuid4().hex
        self.magazyn, self.modul, self.dane, self.zrodlo = magazyn, modul, dane, zrodlo
        self.detektor, self.ust, self.prog = detektor, ustawienia_licznika, int(prog_niezgodnosci)
        self.strumien = Strumien(zrodlo, tempo_rzeczywiste=tempo_rzeczywiste)
        self.linia = przeskaluj_linie(dane.linia, dane.rozmiar_linii, self.strumien.rozmiar)
        self.licznik = Licznik(dane.typ, self.linia, self.strumien.fps, ustawienia_licznika)
        self.start = datetime.now()
        self.czas_poczatku = czas_poczatku or self.start
        self.zamknij_po_koncu = zamknij_po_koncu
        self.klatki, self.przekroczen, self._sekundy = 0, 0, 0.0
        self.stan_liczenia, self.blad, self.przerwane = "liczy", None, False
        self._zamykanie, self._zamkniete = False, False
        self.podglad: bytes | None = None  # ostatnia klatka z ramkami dla ekranu przy doku (JPEG)
        self._nagranie = None  # surowe nagranie strumienia na żywo (do paczki korekty)
        self._blokada = threading.Lock()
        self._blokada_zamkniecia = threading.Lock()
        self.katalog = magazyn.katalog_liczenia(self.id)
        magazyn.nowe_liczenie(
            {
                "id": self.id,
                "modul": modul,
                "nr_operacji": dane.nr_operacji,
                "nr_dokumentu": dane.nr_dokumentu,
                "id_doku": dane.id_doku,
                "typ": dane.typ,
                "zrodlo": zrodlo,
                "zrodla_danych": dane.zrodla,
                "linia": asdict(self.linia),
                "czas_poczatku": self.czas_poczatku.isoformat(timespec="milliseconds"),
                "start": self.start.isoformat(timespec="milliseconds"),
                "stan": "liczy",
                "palety_wg_dokumentu": dane.palety_wg_dokumentu,
                "kartony_wg_dokumentu": dane.kartony_wg_dokumentu,
                "prog_niezgodnosci": self.prog,
                "wersja_modelu": getattr(detektor, "wersja", "?"),
                "sha256_modelu": getattr(detektor, "sha256", "?"),
                "ustawienia_licznika": asdict(ustawienia_licznika),
            }
        )
        self.watek = threading.Thread(target=self._petla, name=f"liczenie-{dane.nr_operacji}", daemon=True)

    def uruchom(self) -> "LiczenieOperacji":
        self.watek.start()
        return self

    # --- pętla ---

    def _czas(self, nr: int) -> datetime:
        return self.czas_poczatku + timedelta(seconds=nr / self.strumien.fps)

    def _naglowek(self, nr: int) -> list[str]:
        d = self.dane
        stan = self.licznik.stan(do_klatki=nr)
        return [
            f"Dok {d.id_doku if d.id_doku is not None else '?'} | {d.nr_dokumentu or 'brak dokumentu'} | "
            f"{d.nr_operacji} | {d.typ}",
            f"{self._czas(nr).isoformat(sep=' ', timespec='milliseconds')} | klatka {nr} | "
            f"t = {nr / self.strumien.fps:.1f} s | {self.modul}",
            f"Na zywo: palety {stan['paleta']['saldo']}, kartony {stan['karton']['saldo']}",
        ]

    @staticmethod
    def _lista(sledzone) -> list[tuple[str, int, tuple[float, float, float, float]]]:
        if not len(sledzone):
            return []
        return [
            (KLASY[int(k)], int(t), tuple(float(v) for v in xyxy))
            for xyxy, k, t in zip(sledzone.xyxy, sledzone.class_id, sledzone.tracker_id)
        ]

    def _zapisz_podglad(self, nr: int, rgb: np.ndarray, lista: list) -> None:
        s = self.licznik.stan()
        napis = (
            f"Dok {self.dane.id_doku if self.dane.id_doku is not None else '?'} | {self.dane.typ} | "
            f"palety {s['paleta']['saldo']} | kartony {s['karton']['saldo']} | klatka {nr}"
        )
        self.podglad = dowody.podglad(rgb, self.linia, lista, napis)

    def _nagrywaj(self, rgb: np.ndarray) -> None:
        if self._nagranie is None:
            sciezka = self.katalog / "nagranie.mp4"
            h, w = rgb.shape[:2]
            self._nagranie = cv2.VideoWriter(str(sciezka), cv2.VideoWriter_fourcc(*"mp4v"), self.strumien.fps, (w, h))
            self.magazyn.zmien_liczenie(self.id, plik_nagrania=self.magazyn.wzgledna(sciezka))
        self._nagranie.write(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))

    def _zapisz_przekroczenia(self, nr: int, rgb: np.ndarray, lista: list) -> None:
        for klasa, id_toru, ramka in lista:
            tor = self.licznik.tory[klasa].get(id_toru)
            if tor is None or not tor.przekroczenia or tor.przekroczenia[-1][0] != nr:
                continue
            kierunek = int(tor.przekroczenia[-1][1])
            przekroczenie = {"klasa": klasa, "id_toru": id_toru, "kierunek": kierunek, "ramka": ramka}
            obraz = dowody.klatka_dowodowa(rgb, self.linia, lista, przekroczenie, self._naglowek(nr))
            plik = self.katalog / f"{nr:06d}_{klasa}_{id_toru}.jpg"
            sha = dowody.zapisz_jpeg(plik, obraz)
            self.magazyn.dodaj_przekroczenie(
                {
                    "id_liczenia": self.id,
                    "klasa": klasa,
                    "id_toru": id_toru,
                    "kierunek": kierunek,
                    "nr_klatki": nr,
                    "czas": self._czas(nr).isoformat(timespec="milliseconds"),
                    "czas_w_nagraniu_s": round(nr / self.strumien.fps, 3),
                    "x0": ramka[0],
                    "y0": ramka[1],
                    "x1": ramka[2],
                    "y1": ramka[3],
                    "plik": self.magazyn.wzgledna(plik),
                    "sha256": sha,
                }
            )
            self.przekroczen += 1

    def _petla(self) -> None:
        start = time.perf_counter()
        ostatnia = None
        try:
            for nr, rgb in self.strumien.klatki():
                tablica, _ = self.detektor.wykryj_tablica(rgb, self.ust.prog_detekcji)
                ramki = [
                    Ramka(KLASY[int(k)], float(p), float(a), float(b), float(c), float(d))
                    for a, b, c, d, p, k in tablica
                ]
                if self.strumien.na_zywo:
                    self._nagrywaj(rgb)
                with self._blokada:
                    lista = self._lista(self.licznik.krok(nr, ramki))
                    self._zapisz_przekroczenia(nr, rgb, lista)
                    if nr % CO_ILE_PODGLAD == 0:
                        self._zapisz_podglad(nr, rgb, lista)
                    self.klatki = nr + 1
                    self._sekundy = time.perf_counter() - start
                ostatnia = (nr, rgb, lista)
            if ostatnia is not None:  # ostatnia klatka zostaje na ekranie po końcu liczenia
                with self._blokada:
                    self._zapisz_podglad(*ostatnia)
        except Exception as blad:  # noqa: BLE001 (błąd liczenia zapisujemy przy operacji, serwis działa dalej)
            self.blad = f"{type(blad).__name__}: {blad}"
        finally:
            if self._nagranie is not None:
                self._nagranie.release()
        self._sekundy = time.perf_counter() - start
        if self.blad:
            self.stan_liczenia = "blad"
            self.magazyn.zmien_liczenie(self.id, stan="blad", blad=self.blad, klatki=self.klatki)
            return
        if self._zamykanie or (self.zamknij_po_koncu and not self.strumien.na_zywo):
            self._zamknij_wewnatrz()
        else:
            self.stan_liczenia = "zrodlo_zakonczone"
            self.magazyn.zmien_liczenie(self.id, stan="zrodlo_zakonczone", klatki=self.klatki)

    # --- stan i zamknięcie ---

    def stan(self) -> dict:
        with self._blokada:
            s = self.licznik.stan()
            klatki, sekundy = self.klatki, self._sekundy
        return {
            "id_liczenia": self.id,
            "nr_operacji": self.dane.nr_operacji,
            "nr_dokumentu": self.dane.nr_dokumentu,
            "id_doku": self.dane.id_doku,
            "typ": self.dane.typ,
            "prog_niezgodnosci": self.prog,
            "stan": self.stan_liczenia,
            "palety": s["paleta"]["saldo"],
            "kartony": s["karton"]["saldo"],
            "szczegoly": s,
            "klatki": klatki,
            "fps": round(klatki / sekundy, 1) if sekundy else None,
            "przekroczenia": self.przekroczen,
            "palety_wg_dokumentu": self.dane.palety_wg_dokumentu,
            "kartony_wg_dokumentu": self.dane.kartony_wg_dokumentu,
            "blad": self.blad,
        }

    def zamknij(self) -> dict:
        """Kończy strumień (przy pliku przed końcem: `przerwane`), czeka na wątek i zamyka operację."""
        if self.watek.is_alive():
            self._zamykanie = True
            if not self.strumien.na_zywo:
                self.przerwane = True
            self.strumien.zatrzymaj()
            self.watek.join()
        if self.stan_liczenia == "blad":
            raise RuntimeError(self.blad)
        self._zamknij_wewnatrz()
        return self.magazyn.liczenie(self.id)

    def _zamknij_wewnatrz(self) -> None:
        with self._blokada_zamkniecia:
            if self._zamkniete:
                return
            stan = self.licznik.stan()
            palety, kartony = int(stan["paleta"]["saldo"]), int(stan["karton"]["saldo"])
            przekroczenia = self.magazyn.przekroczenia(self.id)
            oceny = ocen_przekroczenia(self.licznik, przekroczenia)
            self.magazyn.ocen_przekroczenia(oceny)
            zaliczone = {i for i, z, _ in oceny if z}
            kierunek_op = KIERUNEK_OCZEKIWANY[self.dane.typ]
            z_przekroczen = {
                kl: sum(kierunek_op * p["kierunek"] for p in przekroczenia if p["id"] in zaliczone and p["klasa"] == kl)
                for kl in KLASY_LICZONE
            }
            porownanie = porownaj(palety, kartony, self.dane, self.prog)
            koniec = datetime.now()
            d = self.dane
            naglowek = [
                f"Operacja {d.nr_operacji} | dokument {d.nr_dokumentu or 'brak'} | dok "
                f"{d.id_doku if d.id_doku is not None else '?'} | {d.typ} | modul {self.modul}",
                f"Licznik: palety {palety}, kartony {kartony} | dokument WMS: palety "
                f"{_tekst(d.palety_wg_dokumentu)}, kartony {_tekst(d.kartony_wg_dokumentu)} | "
                f"wynik: {porownanie['wynik'].replace('_', ' ')} (prog {self.prog} szt.)",
                f"Od {self.czas_poczatku.isoformat(sep=' ', timespec='seconds')} | klatki {self.klatki} | "
                f"przekroczenia {len(przekroczenia)}, zaliczone {len(zaliczone)} | model "
                f"{getattr(self.detektor, 'wersja', '?')} {str(getattr(self.detektor, 'sha256', '?'))[:12]}"
                + (" | PRZERWANE przed koncem pliku" if self.przerwane else ""),
            ]
            ocena = {i: (z, p) for i, z, p in oceny}
            miniatury = [
                {
                    "plik": p["plik"],
                    "nr_klatki": p["nr_klatki"],
                    "zaliczone": ocena[p["id"]][0],
                    "podpis": f"{dowody.SKROT[p['klasa']]}{p['id_toru']} {dowody.KIERUNEK[p['kierunek']]} | kl. "
                    f"{p['nr_klatki']} | {p['czas'][11:19]}" + ("" if ocena[p["id"]][0] else f" | {ocena[p['id']][1]}"),
                }
                for p in przekroczenia
            ]
            plik_kolazu = self.katalog / "kolaz.jpg"
            sha = dowody.zapisz_jpeg(plik_kolazu, dowody.kolaz(miniatury, naglowek, self.magazyn.katalog))
            self.magazyn.zmien_liczenie(
                self.id,
                stan="zamkniete",
                koniec=koniec.isoformat(timespec="milliseconds"),
                przerwane=int(self.przerwane),
                palety=palety,
                kartony=kartony,
                **porownanie,
                klatki=self.klatki,
                sekundy=round(self._sekundy, 3),
                fps=round(self.klatki / self._sekundy, 1) if self._sekundy else None,
                plik_kolazu=self.magazyn.wzgledna(plik_kolazu),
                sha256_kolazu=sha,
                szczegoly={
                    "stan_licznika": stan,
                    "zaliczone_przekroczenia_ze_znakiem": z_przekroczen,
                    "przekroczenia_zgodne_z_wynikiem": z_przekroczen == {"paleta": palety, "karton": kartony},
                },
            )
            self.stan_liczenia, self._zamkniete = "zamkniete", True


def _tekst(x) -> str:
    return "brak" if x is None else str(x)
