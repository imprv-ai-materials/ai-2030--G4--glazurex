"""Licznik palet i kartonów w klipie z kamery nad dokiem (raport `docs/c4_licznik.md`).

Detektor (dowolna wersja przez kontrakt `ai/detektor_dok/base.Detektor`) daje ramki na każdej klatce, ByteTrack
(`ByteTrackTracker` z pakietu `trackers` Roboflow; od `supervision` 0.32 ByteTrack nie jest już w `supervision`)
łączy je w tory, osobno dla palet i kartonów, żeby paleta nie przejmowała identyfikatora kartonu. Z torów liczę
dwie wersje:

- **v3a, unikalne identyfikatory**: liczba torów klasy w klipie (każdy potwierdzony identyfikator ByteTrack to jeden
  obiekt).
- **v3b, linia licząca**: przejazd to przekroczenie linii z `klipy_metadane` (`linia_x1…y2`, piksele klipu 640 × 360)
  przez punkt obiektu na posadzce, czyli środek dolnej krawędzi ramki (data/README.md, Wideo). Kierunek „do hali” to
  `kierunek_do_hali` (wektor w układzie obrazu). Przekroczenie liczę tylko w obrębie odcinka linii (próg bramy), między
  dwiema kolejnymi klatkami, na których tor ma ramkę. Tor wnosi netto −1, 0 albo +1 (tam i z powrotem znosi się;
  wynik toru przycinam do ±1). Saldo zależy od typu operacji: przy przyjęciu (PZ) +1 za przejazd do hali i −1 za
  przejazd do naczepy, przy wydaniu (WZ) odwrotnie. Tor liczy się dopiero wtedy, gdy ma co najmniej
  `min_dlugosc_toru` klatek z ramką (parametr): krótkie tory to zwykle chwilowe fałszywe ramki albo zerwany tor.

Liczę na całym klipie naraz, ale wynik w klatce `n` zależy tylko od klatek do `n` (`Licznik.stan`), więc ten sam kod
nadaje się do liczenia na bieżąco przy kamerze. Uruchomienie z katalogu głównego (wersję detektora wybiera
`ai/detektor_dok/current.yaml`, a gdy tam `null`, trzeba ją podać):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-011 --wersja v2c_grupowy
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-011 --wersja v2c_grupowy \
        --wideo docs/video/c4_licznik_KL-011.mp4
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-011 --wersja v4_onnx --co-ile 2

**Detekcja co `co_ile_detekcja` klatek** (docs/c4_edge.md). Detektor liczy tylko na co N-tej klatce (0, N, 2N, …),
a ByteTrack dostaje ramki ze znacznikiem czasu klatki (`timestamp = nr / fps`), więc jego filtr Kalmana przewiduje
ruch na odstęp N klatek, a bufor zgubionego toru liczy się w sekundach, jak przy każdej klatce. Na klatkach bez
detekcji (`krok_bez_detekcji`) tory potwierdzone i dopasowane na ostatniej klatce z detekcją dostają ramkę
przewidzianą przez ich filtr Kalmana (kopia stanu, tracker się nie zmienia). Ta ramka trafia do toru jak zwykła:
liczy się do długości toru i do przecięcia linii. Przy `co_ile_detekcja = 1` licznik działa dokładnie jak wcześniej
(ByteTrack bez znaczników czasu).
"""

import argparse
import copy
import importlib
import shutil
import subprocess
import tempfile
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path

import cv2
import numpy as np
import supervision as sv
import yaml
from trackers import ByteTrackTracker

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok.base import KLASY, Detektor, Ramka

KLASY_LICZONE = ("paleta", "karton")
METADANE = "data/wideo/klipy_metadane.parquet"
CURRENT_YAML = KATALOG_GLOWNY / "api" / "api" / "ai" / "detektor_dok" / "current.yaml"
KIERUNEK_OCZEKIWANY = {"PZ": +1, "WZ": -1}  # +1: do hali, −1: do naczepy


@dataclass(frozen=True)
class Ustawienia:
    """Parametry licznika. ByteTrack: wartości domyślne `trackers` 2.7 poza `frame_rate` (klipy mają 15 fps)."""

    prog_detekcji: float = 0.1  # ramki od tej pewności trafiają do ByteTrack (niższe idą do drugiego etapu dopasowania)
    min_dlugosc_toru: int = 5  # v3b: najmniej klatek z ramką, żeby przejazd toru się liczył
    lost_track_buffer: int = 30  # w klatkach przy 30 fps; ByteTrack przelicza na fps klipu (tu 15 klatek = 1 s)
    track_activation_threshold: float = 0.7
    minimum_consecutive_frames: int = 2
    minimum_iou_threshold: float = 0.1
    high_conf_det_threshold: float = 0.6


LICZNIKI_STROJONE = ("unikalne_id", "linia_bez_kierunku", "linia_z_kierunkiem")
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"


def ustawienia_strojone(licznik: str = "linia_z_kierunkiem") -> Ustawienia:
    """Ustawienia licznika dobrane na walidacji (`evals/c4_licznik_v3.py`), sekcja `licznik_v3` w zalozenia.yaml."""
    if licznik not in LICZNIKI_STROJONE:
        raise ValueError(f"Nieznany licznik {licznik!r}: {', '.join(LICZNIKI_STROJONE)}")
    sekcja = (yaml.safe_load(ZALOZENIA.read_text(encoding="utf-8")) or {}).get("licznik_v3")
    if not sekcja or licznik not in sekcja:
        raise KeyError("Brak sekcji licznik_v3 w doki_bc/zalozenia.yaml: uruchom evals/c4_licznik_v3.py strojenie")
    return Ustawienia(**sekcja[licznik]["ustawienia"])


@dataclass(frozen=True)
class Linia:
    """Linia licząca w pikselach klipu i jednostkowy wektor kierunku „do hali”."""

    x1: float
    y1: float
    x2: float
    y2: float
    kierunek_do_hali: tuple[float, float]

    @classmethod
    def z_metadanych(cls, wiersz: dict) -> "Linia":
        kx, ky = (float(v) for v in str(wiersz["kierunek_do_hali"]).split(","))
        return cls(
            float(wiersz["linia_x1"]),
            float(wiersz["linia_y1"]),
            float(wiersz["linia_x2"]),
            float(wiersz["linia_y2"]),
            (kx, ky),
        )

    def normalna(self) -> np.ndarray:
        """Normalna do odcinka skierowana do hali (zgodnie z `kierunek_do_hali`)."""
        d = np.array([self.x2 - self.x1, self.y2 - self.y1])
        n = np.array([-d[1], d[0]])
        if float(n @ np.array(self.kierunek_do_hali)) < 0:
            n = -n
        return n / np.linalg.norm(n)

    def strona(self, punkt: np.ndarray) -> float:
        """> 0: punkt po stronie hali, < 0: po stronie naczepy (odległość od prostej w pikselach)."""
        return float((punkt - np.array([self.x1, self.y1])) @ self.normalna())

    def przeciecie_na_odcinku(self, p0: np.ndarray, p1: np.ndarray, s0: float, s1: float) -> bool:
        """Czy droga p0 → p1 przecina prostą w obrębie odcinka linii (a nie obok bramy)."""
        a, b = np.array([self.x1, self.y1]), np.array([self.x2, self.y2])
        q = p0 + (p1 - p0) * (s0 / (s0 - s1))
        u = float((q - a) @ (b - a) / ((b - a) @ (b - a)))
        return 0.0 <= u <= 1.0


@dataclass
class Tor:
    """Punkty obiektu na posadzce (środek dolnej krawędzi ramki) na kolejnych klatkach, na których tor ma ramkę."""

    klasa: str
    identyfikator: int
    klatki: list[int] = field(default_factory=list)
    punkty: list[tuple[float, float]] = field(default_factory=list)
    przekroczenia: list[tuple[int, int]] = field(default_factory=list)  # (klatka, +1 do hali / −1 do naczepy)
    _strona: float = 0.0

    def dodaj(self, nr_klatki: int, punkt: np.ndarray, linia: Linia | None) -> None:
        if linia is not None:
            s = linia.strona(punkt)
            if self.punkty and self._strona != 0.0 and s != 0.0 and np.sign(s) != np.sign(self._strona):
                if linia.przeciecie_na_odcinku(np.array(self.punkty[-1]), punkt, self._strona, s):
                    self.przekroczenia.append((nr_klatki, 1 if s > 0 else -1))
            if s != 0.0:
                self._strona = s
        self.klatki.append(nr_klatki)
        self.punkty.append((float(punkt[0]), float(punkt[1])))

    def netto(self, do_klatki: int | None = None) -> int:
        """Przejazdy toru netto (+1 do hali, −1 do naczepy), przycięte do ±1, z przekroczeń do klatki `do_klatki`."""
        suma = sum(k for nr, k in self.przekroczenia if do_klatki is None or nr <= do_klatki)
        return int(np.clip(suma, -1, 1))

    def przekroczyl(self, do_klatki: int | None = None) -> bool:
        """Czy tor choć raz przeciął linię (w dowolnym kierunku) do klatki `do_klatki`."""
        return any(do_klatki is None or nr <= do_klatki for nr, _ in self.przekroczenia)

    def dlugosc(self, do_klatki: int | None = None) -> int:
        return len(self.klatki) if do_klatki is None else sum(1 for nr in self.klatki if nr <= do_klatki)


def detekcje(ramki: Iterable[Ramka], prog: float) -> dict[str, sv.Detections]:
    """Ramki liczonych klas z pewnością ≥ `prog` jako `sv.Detections`, osobno na klasę (`class_id` = indeks w KLASY)."""
    wynik = {}
    for klasa in KLASY_LICZONE:
        r = [x for x in ramki if x.klasa == klasa and x.pewnosc >= prog]
        wynik[klasa] = sv.Detections(
            xyxy=np.array([[x.x0, x.y0, x.x1, x.y1] for x in r], dtype=float).reshape(-1, 4),
            confidence=np.array([x.pewnosc for x in r], dtype=float),
            class_id=np.full(len(r), KLASY.index(klasa), dtype=int),
        )
    return wynik


class Licznik:
    """ByteTrack na klasę i liczniki v3a i v3b dla jednego klipu; klatki podaje się po kolei przez `krok`
    (klatka z ramkami detektora) albo `krok_bez_detekcji` (przy `co_ile_detekcja` > 1)."""

    def __init__(
        self,
        typ: str,
        linia: Linia | None,
        fps: float,
        ustawienia: Ustawienia = Ustawienia(),
        co_ile_detekcja: int = 1,
    ):
        if typ not in KIERUNEK_OCZEKIWANY:
            raise ValueError(f"Nieznany typ operacji {typ!r}: oczekuję PZ albo WZ")
        if co_ile_detekcja < 1:
            raise ValueError("co_ile_detekcja musi być ≥ 1")
        self.typ, self.linia, self.ustawienia = typ, linia, ustawienia
        self.fps, self.co_ile_detekcja = float(fps), int(co_ile_detekcja)
        self.ostatnia_detekcja = -1
        u = ustawienia
        self.trackery = {
            klasa: ByteTrackTracker(
                lost_track_buffer=u.lost_track_buffer,
                frame_rate=fps,
                track_activation_threshold=u.track_activation_threshold,
                minimum_consecutive_frames=u.minimum_consecutive_frames,
                minimum_iou_threshold=u.minimum_iou_threshold,
                high_conf_det_threshold=u.high_conf_det_threshold,
            )
            for klasa in KLASY_LICZONE
        }
        self.tory: dict[str, dict[int, Tor]] = {klasa: {} for klasa in KLASY_LICZONE}
        self.ostatnia_klatka = -1

    def krok(self, nr_klatki: int, ramki: Iterable[Ramka]) -> sv.Detections:
        """Ramki jednej klatki → ramki z identyfikatorem toru (tylko potwierdzone tory, obie klasy razem)."""
        if nr_klatki <= self.ostatnia_klatka:
            raise ValueError("Klatki trzeba podawać po kolei")
        self.ostatnia_klatka = nr_klatki
        self.ostatnia_detekcja = nr_klatki
        znacznik = nr_klatki / self.fps if self.co_ile_detekcja > 1 else None
        ramki = list(ramki)
        sledzone = []
        for klasa, det in detekcje(ramki, self.ustawienia.prog_detekcji).items():
            wynik = self.trackery[klasa].update(det, timestamp=znacznik)
            wynik = wynik[wynik.tracker_id != -1]
            self._dodaj_do_torow(klasa, nr_klatki, wynik)
            sledzone.append(wynik)
        return sv.Detections.merge(sledzone)

    def krok_bez_detekcji(self, nr_klatki: int) -> sv.Detections:
        """Klatka bez detekcji: ramki przewidziane filtrem Kalmana dla torów potwierdzonych i dopasowanych na ostatniej
        klatce z detekcją (stan trackera się nie zmienia)."""
        if nr_klatki <= self.ostatnia_klatka:
            raise ValueError("Klatki trzeba podawać po kolei")
        self.ostatnia_klatka = nr_klatki
        przewidziane = []
        for klasa, tracker in self.trackery.items():
            ramki, identyfikatory = [], []
            if self.ostatnia_detekcja >= 0:
                for t in tracker.tracks:
                    if t.tracker_id == -1 or t.time_since_update > 0:
                        continue
                    stan = copy.deepcopy(t.state_estimator)
                    stan.predict(float(nr_klatki - self.ostatnia_detekcja), self.fps)
                    ramki.append(stan.state_to_bbox())
                    identyfikatory.append(t.tracker_id)
            wynik = sv.Detections(
                xyxy=np.array(ramki, dtype=float).reshape(-1, 4),
                confidence=np.zeros(len(ramki), dtype=float),
                class_id=np.full(len(ramki), KLASY.index(klasa), dtype=int),
                tracker_id=np.array(identyfikatory, dtype=int),
            )
            self._dodaj_do_torow(klasa, nr_klatki, wynik)
            przewidziane.append(wynik)
        return sv.Detections.merge(przewidziane)

    def _dodaj_do_torow(self, klasa: str, nr_klatki: int, sledzone: sv.Detections) -> None:
        punkty = sledzone.get_anchors_coordinates(sv.Position.BOTTOM_CENTER)
        for identyfikator, punkt in zip(sledzone.tracker_id.tolist(), punkty):
            tor = self.tory[klasa].setdefault(identyfikator, Tor(klasa, identyfikator))
            tor.dodaj(nr_klatki, np.asarray(punkt, dtype=float), self.linia)

    def stan(self, do_klatki: int | None = None, min_dlugosc_toru: int | None = None) -> dict:
        """Liczniki v3a i v3b z klatek do `do_klatki` (domyślnie wszystkich) dla każdej klasy."""
        min_dl = self.ustawienia.min_dlugosc_toru if min_dlugosc_toru is None else min_dlugosc_toru
        kierunek = KIERUNEK_OCZEKIWANY[self.typ]
        wynik = {}
        for klasa, tory in self.tory.items():
            widoczne = [t for t in tory.values() if t.dlugosc(do_klatki) > 0]
            dlugie = [t for t in widoczne if t.dlugosc(do_klatki) >= min_dl]
            netto = [t.netto(do_klatki) for t in dlugie]
            wynik[klasa] = {
                "unikalne_id": len(widoczne),
                "linia_bez_kierunku": sum(1 for t in dlugie if t.przekroczyl(do_klatki)),
                "do_hali": sum(1 for n in netto if n > 0),
                "do_naczepy": sum(1 for n in netto if n < 0),
                "saldo": kierunek * sum(netto),
                "tory_dlugie": len(dlugie),
            }
        return wynik


def wczytaj_metadane_klipu(id_klipu: str) -> dict:
    metadane = wideo.wczytaj_parquet(METADANE)
    wiersz = metadane[metadane["id_klipu"] == id_klipu]
    if wiersz.empty:
        raise KeyError(f"Brak klipu {id_klipu} w klipy_metadane")
    return wiersz.iloc[0].to_dict()


def wczytaj_detektor(wersja: str | None = None) -> Detektor:
    """Detektor wersji `wersja` albo aktywnej z `current.yaml` (`versions/<wersja>/model.py`, funkcja `wczytaj`)."""
    if wersja is None:
        wersja = yaml.safe_load(CURRENT_YAML.read_text(encoding="utf-8")).get("version")
        if not wersja:
            raise ValueError("ai/detektor_dok/current.yaml nie wskazuje wersji: podaj --wersja")
    return importlib.import_module(f"api.ai.detektor_dok.versions.{wersja}.model").wczytaj()


# --------------------------------------------------------------------------------------------------------------------
# Wideo z ramkami, identyfikatorami i linią
# --------------------------------------------------------------------------------------------------------------------

KOLORY = sv.ColorPalette([sv.Color.from_hex("#1f77ff"), sv.Color.from_hex("#ff8c00")])  # paleta, karton (BGR niżej)
SKROT = {"paleta": "P", "karton": "K"}
ODSTEP_ID = 100_000  # identyfikator toru do rysowania śladu: klasa × ODSTEP_ID + identyfikator w klasie


class Rysownik:
    """Ramki, identyfikatory, ślady punktu na posadzce, linia licząca i liczniki na klatce (BGR)."""

    def __init__(self, linia: Linia | None):
        self.linia = linia
        self.ramki = sv.BoxAnnotator(color=KOLORY, thickness=2, color_lookup=sv.ColorLookup.CLASS)
        self.etykiety = sv.LabelAnnotator(
            color=KOLORY, color_lookup=sv.ColorLookup.CLASS, text_scale=0.4, text_padding=3
        )
        self.slady = sv.TraceAnnotator(
            color=KOLORY, position=sv.Position.BOTTOM_CENTER, trace_length=45, color_lookup=sv.ColorLookup.CLASS
        )

    def rysuj(self, bgr: np.ndarray, sledzone: sv.Detections, napisy: list[str], blysk: bool = False) -> np.ndarray:
        obraz = bgr.copy()
        if self.linia is not None:
            ln = self.linia
            kolor = (0, 255, 0) if blysk else (0, 255, 255)
            cv2.line(obraz, (int(ln.x1), int(ln.y1)), (int(ln.x2), int(ln.y2)), kolor, 2, cv2.LINE_AA)
            srodek = np.array([(ln.x1 + ln.x2) / 2, (ln.y1 + ln.y2) / 2])
            koniec = srodek + 25 * ln.normalna()
            cv2.arrowedLine(
                obraz, tuple(int(v) for v in srodek), tuple(int(v) for v in koniec), kolor, 1, cv2.LINE_AA, 0, 0.3
            )
            cv2.putText(
                obraz, "do hali", (int(koniec[0]) + 4, int(koniec[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.35, kolor, 1
            )
        if len(sledzone):
            do_sladu = sledzone[:]
            do_sladu.tracker_id = sledzone.class_id * ODSTEP_ID + sledzone.tracker_id
            obraz = self.slady.annotate(obraz, do_sladu)
            obraz = self.ramki.annotate(obraz, sledzone)
            etykiety = [f"{SKROT[KLASY[k]]}{t}" for k, t in zip(sledzone.class_id, sledzone.tracker_id)]
            obraz = self.etykiety.annotate(obraz, sledzone, labels=etykiety)
            for x, y in sledzone.get_anchors_coordinates(sv.Position.BOTTOM_CENTER):
                cv2.circle(obraz, (int(x), int(y)), 3, (255, 255, 255), -1, cv2.LINE_AA)
        wysokosc = 14 * len(napisy) + 8
        tlo = obraz[:wysokosc].copy()
        cv2.rectangle(tlo, (0, 0), (obraz.shape[1], wysokosc), (0, 0, 0), -1)
        obraz[:wysokosc] = cv2.addWeighted(tlo, 0.65, obraz[:wysokosc], 0.35, 0)
        for i, napis in enumerate(napisy):
            cv2.putText(obraz, napis, (6, 14 + 14 * i), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        return obraz


def _h264(surowy: Path, cel: Path) -> None:
    """Przekodowanie do H.264 (odtwarzają je przeglądarki i GitHub); bez ffmpeg zostaje MPEG-4 z OpenCV."""
    cel.parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("ffmpeg") is None:
        shutil.copy2(surowy, cel)
        return
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(surowy), "-c:v", "libx264", "-preset", "slow", "-crf", "26"]
        + ["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", str(cel)],
        check=True,
    )


def policz_klip(
    detektor: Detektor,
    id_klipu: str,
    ustawienia: Ustawienia = Ustawienia(),
    wideo_wyjscie: Path | None = None,
    napisy_stale: list[str] | None = None,
    co_ile_detekcja: int = 1,
) -> dict:
    """Licznik na wszystkich klatkach klipu (detektor na co `co_ile_detekcja`-tej); opcjonalnie MP4 z ramkami,
    identyfikatorami, linią i licznikami."""
    meta = wczytaj_metadane_klipu(id_klipu)
    linia = Linia.z_metadanych(meta)
    licznik = Licznik(meta["typ"], linia, float(meta["fps"]), ustawienia, co_ile_detekcja)
    rysownik, zapis, katalog_tmp = None, None, None
    if wideo_wyjscie is not None:
        rysownik = Rysownik(linia)
        katalog_tmp = Path(tempfile.mkdtemp(prefix="licznik_"))
    ramki_klatek = []
    poprzednie_saldo = None
    for nr, rgb in wideo.klatki_klipu(f"data/wideo/klipy/{id_klipu}.mp4"):
        if nr % co_ile_detekcja == 0:
            ramki = detektor.wykryj(rgb, prog_pewnosci=ustawienia.prog_detekcji)
            ramki_klatek.append((nr, ramki))
            sledzone = licznik.krok(nr, ramki)
        else:
            sledzone = licznik.krok_bez_detekcji(nr)
        if rysownik is None:
            continue
        if zapis is None:
            h, w = rgb.shape[:2]
            zapis = cv2.VideoWriter(
                str(katalog_tmp / "surowy.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), float(meta["fps"]), (w, h)
            )
        stan = licznik.stan(do_klatki=nr)
        saldo = tuple(stan[k]["saldo"] for k in KLASY_LICZONE)
        napisy = [
            f"{id_klipu}  {meta['typ']}  {meta['oswietlenie']}  klatka {nr + 1}/{meta['klatek']}  "
            f"detektor {getattr(detektor, 'wersja', '?')}",
            *(
                f"{nazwa}: unikalne id {stan[k]['unikalne_id']} | linia: saldo {stan[k]['saldo']:+d} "
                f"(do hali {stan[k]['do_hali']}, do naczepy {stan[k]['do_naczepy']})"
                for k, nazwa in (("paleta", "palety"), ("karton", "kartony"))
            ),
            *(napisy_stale or []),
        ]
        blysk = poprzednie_saldo is not None and saldo != poprzednie_saldo
        poprzednie_saldo = saldo
        zapis.write(rysownik.rysuj(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), sledzone, napisy, blysk))
    if zapis is not None:
        zapis.release()
        _h264(katalog_tmp / "surowy.mp4", wideo_wyjscie)
        shutil.rmtree(katalog_tmp, ignore_errors=True)
    return {
        "id_klipu": id_klipu,
        "typ": meta["typ"],
        "klatki": licznik.ostatnia_klatka + 1,
        "klatki_z_detekcja": len(ramki_klatek),
        "co_ile_detekcja": co_ile_detekcja,
        "ustawienia": asdict(ustawienia),
        "wynik": licznik.stan(),
        "licznik": licznik,
        "ramki_klatek": ramki_klatek,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Licznik palet i kartonów w klipie (ByteTrack i linia licząca).")
    parser.add_argument("klip", help="np. KL-011")
    parser.add_argument("--wersja", default=None, help="wersja detektora z ai/detektor_dok/versions/")
    parser.add_argument("--min-dlugosc-toru", type=int, default=None, help="domyślnie z ustawień")
    parser.add_argument(
        "--strojone",
        choices=LICZNIKI_STROJONE,
        default=None,
        help="ustawienia dobrane na walidacji dla tego licznika (doki_bc/zalozenia.yaml, licznik_v3)",
    )
    parser.add_argument("--wideo", type=Path, default=None, help="ścieżka MP4 z ramkami, identyfikatorami i linią")
    parser.add_argument("--co-ile", type=int, default=1, help="detektor na co N-tej klatce (docs/c4_edge.md)")
    args = parser.parse_args()
    ustawienia = ustawienia_strojone(args.strojone) if args.strojone else Ustawienia()
    if args.min_dlugosc_toru is not None:
        ustawienia = replace(ustawienia, min_dlugosc_toru=args.min_dlugosc_toru)
    wynik = policz_klip(
        wczytaj_detektor(args.wersja), args.klip, ustawienia, wideo_wyjscie=args.wideo, co_ile_detekcja=args.co_ile
    )
    klucze = ("id_klipu", "typ", "klatki", "klatki_z_detekcja", "wynik")
    print(yaml.safe_dump({k: v for k, v in wynik.items() if k in klucze}))


if __name__ == "__main__":
    main()
