"""Licznik przy doku na module bez sieci: ONNX, FPS całej ścieżki i detekcja co 2. klatkę (raport `docs/c4_edge.md`).

Uruchomienie z katalogu głównego repozytorium, po eksporcie (`versions/v4_onnx/eksport.py`), w tej kolejności:

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge sciezka    # 40 klipów, co 1 i co 2, 4 wątki
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge watki      # 10 klipów, 1, 2 i 4 wątki
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge dwa_doki   # 2 strumienie naraz po 2 wątki
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge pytorch    # linia bazowa: PyTorch na CPU
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge wiernosc   # E1, E2, E6 (bez pomiaru czasu)
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge przyczyny  # diagnoza po E5 (niesprawdzona)
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge tabele

**Ścieżka**, czyli to, co moduł przy doku robi z każdą klatką z kamery (15 klatek na sekundę na dok):
1. dekodowanie: kolejna klatka H.264 z pliku klipu (`wideo.klatki_klipu`, dekoder FFmpeg w OpenCV z 1 wątkiem,
   konwersja na RGB); przy detekcji co 2. klatkę klatka pomijana jest dekodowana bez konwersji;
2. detektor `versions/v4_onnx` (v2c w ONNX Runtime, CPU): przygotowanie (dopełnienie do 640 × 384), sieć, NMS;
3. licznik `doki_bc/licznik.py`: ByteTrack osobno dla palet i kartonów i linia licząca (v3b, ustawienia strojone
   `licznik_v3.linia_z_kierunkiem` z `doki_bc/zalozenia.yaml`, bez zmian).
Mierzę czas ściany całego klipu (`time.perf_counter`) i każdego etapu na każdej klatce, po rozgrzewce detektora
(20 klatek pierwszego klipu, poza pomiarem). FPS = liczba klatek / czas ściany. Moduł nadąża, gdy FPS ≥ 15 na dok.
„4 wątki”: ONNX Runtime z `intra_op_num_threads = 4` (wątek wywołujący jest jednym z nich), dekoder z 1 wątkiem
i `cv2.setNumThreads(1)`, wszystko po kolei w jednym procesie, więc ścieżka nie używa naraz więcej niż 4 wątków.
Komputer zespołu: Apple M4 (4 rdzenie wydajne i 6 energooszczędnych); rdzenie przydziela system, nie skrypt.

**Wariant „co 2. klatkę”**: detektor na klatkach 0, 2, 4, …; ByteTrack dostaje znacznik czasu klatki, a na klatkach
nieparzystych tory dostają ramkę przewidzianą jego filtrem Kalmana (`Licznik.krok_bez_detekcji`). Ustawienia licznika
te same co przy każdej klatce (bez strojenia pod nowy wariant).

**Klipy.** Tylko 40 klipów walidacyjnych KL-001…KL-040 z liczeniem ręcznym (`klipy_walidacja_gt`); prawdy testowej
skrypt nie otwiera. `watki` i `dwa_doki`: 10 pierwszych z nich (KL-001…KL-010), `pytorch`: 5 pierwszych
(KL-001…KL-005); wybór ustalony przed pomiarem. W `sciezka` warianty co 1 i co 2 idą na przemian (na klipach
parzystych najpierw co 1, na nieparzystych najpierw co 2), żeby nagrzewanie się procesora nie faworyzowało żadnego.
W `dwa_doki` dwa procesy startują razem (bariera) i dostają te same 10 klipów, drugi w odwrotnej kolejności.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym pomiarem. „Błąd operacji” to
|błąd palet| + |błąd kartonów| na klip wobec liczenia ręcznego.
- E1. Eksport jest wierny co do ramek. Sprawdzian: ramki palet i kartonów (pewność ≥ 0,1) z ONNX na wszystkich
  klatkach 40 klipów wobec zapisanych ramek PyTorch (`data_work/liczenie/v2c_grupowy/nms_iou_0.50/`, liczone na MPS);
  pary dobieram zachłannie od najpewniejszej ramki: ta sama klasa i klatka, IoU ≥ 0,9. Próg obalenia: parę ma mniej
  niż 99% ramek PyTorch albo mniej niż 99% ramek ONNX.
- E2. Eksport jest wierny co do wyniku licznika. Sprawdzian: liczba palet i kartonów (v3b strojony, co 1) z ONNX
  wobec tej samej z zapisanych ramek PyTorch, 40 klipów. Próg obalenia: inna liczba w którymkolwiek klipie.
- E3. Cała ścieżka nadąża za jedną kamerą. Sprawdzian: ONNX, co 1, 4 wątki, 40 klipów. Próg obalenia: FPS ze
  wszystkich klatek < 15 albo FPS najwolniejszego klipu < 15.
- E4. Moduł z 4 wątkami obsłuży 2 doki przy każdej klatce. Sprawdzian: 2 strumienie naraz po 2 wątki, co 1,
  10 klipów. Próg obalenia: FPS któregokolwiek strumienia < 15 albo jego najwolniejszego klipu < 15.
- E5. Detekcja co 2. klatkę nie psuje liczenia. Sprawdzian: średni błąd operacji co 2 − co 1, ONNX, 40 klipów
  (przedział 95% z bootstrapu po klipach, 2 000 losowań, ziarno 2026). Próg obalenia: różnica > 0.
- E6. Werdykt E5 nie zależy od ścieżki detektora. Sprawdzian: to samo na zapisanych ramkach PyTorch (co 2: ramki tylko
  z klatek parzystych). Próg obalenia: inny werdykt niż w E5.
- E7. Detekcja co 2. klatkę wyraźnie przyspiesza ścieżkę. Sprawdzian: FPS co 2 / FPS co 1, 40 klipów, 4 wątki.
  Próg obalenia: iloraz < 1,5.
- E8. Pomiar czasu jest powtarzalny. Sprawdzian: FPS przy 4 wątkach na 10 klipach w kroku `watki` wobec FPS tych samych
  klipów w kroku `sciezka`, co 1 i co 2. Próg obalenia: różnica > 10% w którymkolwiek wariancie.
- E9. ONNX jest szybszy od PyTorch na tym samym procesorze. Sprawdzian: FPS całej ścieżki (co 1, 4 wątki) ONNX wobec
  Ultralytics w PyTorch na CPU (`torch.set_num_threads(4)`), te same 5 klipów. Próg obalenia: ONNX ≤ PyTorch.

TensorRT FP16 wymaga GPU NVIDIA; na komputerze zespołu jej nie ma, więc tego pomiaru nie ma (`eksport.py --tensorrt`
jest przygotowany, nieuruchomiony).

Wyniki: `wyniki_c4_edge.json` i `tabele_c4_edge.md` obok; czasy każdej klatki i ramki ONNX w `data_work/edge/`.
"""

import argparse
import json
import multiprocessing as mp
import os
import platform
import resource
import subprocess
import time
from dataclasses import asdict
from datetime import date
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok.base import KLASY, Ramka
from api.ai.detektor_dok.evals import c4_licznik_v3 as v3
from api.contexts_boundaries.doki_bc.licznik import KLASY_LICZONE, Licznik, Linia, ustawienia_strojone

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_c4_edge.json"
TABELE = KATALOG / "tabele_c4_edge.md"
KATALOG_ROBOCZY = KATALOG_GLOWNY / "data_work" / "edge"
KATALOG_RAMEK_ONNX = KATALOG_ROBOCZY / "ramki_onnx"
KATALOG_CZASOW = KATALOG_ROBOCZY / "czasy"
LICZNIK = "linia_z_kierunkiem"
FPS_KAMERY = 15.0
WATKI = 4
ROZGRZEWKA = 20
KLIPY_WATKI = 10
KLIPY_PYTORCH = 5
PROG_E1 = 0.99
IOU_E1 = 0.9
PROG_E7 = 1.5
PROG_E8 = 0.10
ZIARNO = 2026
LOSOWANIA = 2000
ETAPY = ("dekodowanie", "przygotowanie", "siec", "nms", "licznik")


# --------------------------------------------------------------------------------------------------------------------
# Jeden przebieg klipu przez całą ścieżkę
# --------------------------------------------------------------------------------------------------------------------


def klipy() -> list[dict]:
    return v3.klipy_walidacji().to_dict(orient="records")


def _detektor_onnx(watki: int):
    from api.ai.detektor_dok.versions.v4_onnx.model import DetektorOnnx

    cv2.setNumThreads(1)
    return DetektorOnnx(watki=watki)


def _rozgrzej(detektor, klip: dict) -> None:
    for nr, rgb in wideo.klatki_klipu(f"data/wideo/klipy/{klip['id_klipu']}.mp4"):
        detektor.wykryj(rgb, 0.1)
        if nr + 1 >= ROZGRZEWKA:
            break


def przebieg_klipu(detektor, klip: dict, co_ile: int, zbieraj_ramki: bool = False) -> dict:
    """Cała ścieżka na jednym klipie: czasy etapów każdej klatki, czas ściany i wynik licznika."""
    ust = ustawienia_strojone(LICZNIK)
    licznik = Licznik(klip["typ"], Linia.z_metadanych(klip), float(klip["fps"]), ust, co_ile)
    tablicowy = hasattr(detektor, "wykryj_tablica")
    czasy, ramki_onnx = [], []
    klatki = wideo.klatki_klipu(
        f"data/wideo/klipy/{klip['id_klipu']}.mp4", co_ile=co_ile, zwracaj_pominiete=True, watki_dekodowania=1
    )
    start = time.perf_counter()
    while True:
        t0 = time.perf_counter()
        try:
            nr, rgb = next(klatki)
        except StopIteration:
            break
        t1 = time.perf_counter()
        etapy = {"przygotowanie": 0.0, "siec": 0.0, "nms": 0.0}
        if rgb is None:
            t2 = t1
            licznik.krok_bez_detekcji(nr)
        else:
            if tablicowy:
                tablica, etapy = detektor.wykryj_tablica(rgb, ust.prog_detekcji)
                ramki = [
                    Ramka(KLASY[int(k)], float(p), float(a), float(b), float(c), float(d))
                    for a, b, c, d, p, k in tablica
                ]
            else:
                ramki = detektor.wykryj(rgb, ust.prog_detekcji)
            t2 = time.perf_counter()
            if not tablicowy:
                etapy = {"przygotowanie": 0.0, "siec": t2 - t1, "nms": 0.0}
            licznik.krok(nr, ramki)
            if zbieraj_ramki:
                ramki_onnx += [
                    (nr, r.klasa, r.pewnosc, r.x0, r.y0, r.x1, r.y1) for r in ramki if r.klasa in KLASY_LICZONE
                ]
        t3 = time.perf_counter()
        czasy.append(
            {
                "nr_klatki": nr,
                "detekcja": rgb is not None,
                "dekodowanie": t1 - t0,
                **etapy,
                "licznik": t3 - t2,
                "razem": t3 - t0,
            }
        )
    sciana = time.perf_counter() - start
    stan = licznik.stan()
    wynik = {
        "id_klipu": klip["id_klipu"],
        "co_ile": co_ile,
        "klatki": len(czasy),
        "sekundy": sciana,
        "fps": len(czasy) / sciana,
        **{f"{kl}_v3b": float(stan[kl]["saldo"]) for kl in KLASY_LICZONE},
        "czasy": pd.DataFrame(czasy),
    }
    if zbieraj_ramki:
        wynik["ramki"] = pd.DataFrame(ramki_onnx, columns=["nr_klatki", "klasa", "pewnosc", "x0", "y0", "x1", "y1"])
    return wynik


def podsumuj(przebiegi: list[dict]) -> dict:
    """FPS całości i najwolniejszego klipu, czasy klatki i średni czas etapów (ms na klatkę)."""
    czasy = pd.concat([p["czasy"] for p in przebiegi], ignore_index=True)
    klatki = int(sum(p["klatki"] for p in przebiegi))
    sekundy = float(sum(p["sekundy"] for p in przebiegi))
    fps_klipow = [p["fps"] for p in przebiegi]
    return {
        "klipy": len(przebiegi),
        "klatki": klatki,
        "sekundy": sekundy,
        "fps": klatki / sekundy,
        "fps_najwolniejszego_klipu": float(min(fps_klipow)),
        "klip_najwolniejszy": przebiegi[int(np.argmin(fps_klipow))]["id_klipu"],
        "ms_klatki": {
            "mediana": 1000 * float(czasy["razem"].median()),
            "p99": 1000 * float(czasy["razem"].quantile(0.99)),
            "maks": 1000 * float(czasy["razem"].max()),
        },
        "ms_klatki_z_detekcja_mediana": 1000 * float(czasy.loc[czasy["detekcja"], "razem"].median()),
        "ms_etapu_na_klatke": {e: 1000 * float(czasy[e].sum()) / klatki for e in ETAPY},
        "ms_poza_etapami_na_klatke": 1000 * (sekundy - float(czasy["razem"].sum())) / klatki,
        "klatki_z_detekcja": int(czasy["detekcja"].sum()),
    }


def _zapisz_czasy(nazwa: str, przebiegi: list[dict]) -> None:
    KATALOG_CZASOW.mkdir(parents=True, exist_ok=True)
    pd.concat([p["czasy"].assign(id_klipu=p["id_klipu"]) for p in przebiegi], ignore_index=True).to_parquet(
        KATALOG_CZASOW / f"{nazwa}.parquet", index=False
    )


def _bez_czasow(przebiegi: list[dict]) -> list[dict]:
    return [{k: v for k, v in p.items() if k not in ("czasy", "ramki")} for p in przebiegi]


def _wczytaj_wyniki() -> dict:
    return json.loads(WYNIKI.read_text(encoding="utf-8")) if WYNIKI.exists() else {}


def _zapisz_wyniki(klucz: str, wartosc: dict) -> None:
    w = _wczytaj_wyniki()
    w[klucz] = wartosc
    w["data"] = date.today().isoformat()
    w["srodowisko"] = srodowisko()
    WYNIKI.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")


def srodowisko() -> dict:
    def sysctl(nazwa: str) -> str:
        try:
            return subprocess.run(["sysctl", "-n", nazwa], capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return "?"

    return {
        "procesor": sysctl("machdep.cpu.brand_string"),
        "rdzenie": os.cpu_count(),
        "rdzenie_wydajne": sysctl("hw.perflevel0.physicalcpu"),
        "rdzenie_energooszczedne": sysctl("hw.perflevel1.physicalcpu"),
        "pamiec_gb": round(int(sysctl("hw.memsize") or 0) / 1e9, 1) if sysctl("hw.memsize").isdigit() else "?",
        "system": f"{platform.system()} {platform.release()} {platform.machine()}",
        "python": platform.python_version(),
        "onnxruntime": ort.__version__,
        "opencv": cv2.__version__,
        "numpy": np.__version__,
    }


# --------------------------------------------------------------------------------------------------------------------
# Kroki pomiaru
# --------------------------------------------------------------------------------------------------------------------


def krok_sciezka() -> dict:
    lista = klipy()
    detektor = _detektor_onnx(WATKI)
    _rozgrzej(detektor, lista[0])
    przebiegi = {1: [], 2: []}
    KATALOG_RAMEK_ONNX.mkdir(parents=True, exist_ok=True)
    for i, klip in enumerate(lista):
        for co_ile in (1, 2) if i % 2 == 0 else (2, 1):
            p = przebieg_klipu(detektor, klip, co_ile, zbieraj_ramki=co_ile == 1)
            if co_ile == 1:
                p["ramki"].to_parquet(KATALOG_RAMEK_ONNX / f"{klip['id_klipu']}.parquet", index=False)
            przebiegi[co_ile].append(p)
            print(f"{klip['id_klipu']} co {co_ile}: {p['fps']:.1f} fps", flush=True)
    for co_ile, lista_p in przebiegi.items():
        _zapisz_czasy(f"sciezka_co_{co_ile}", lista_p)
    w = {
        "watki": WATKI,
        "ustawienia_licznika": asdict(ustawienia_strojone(LICZNIK)),
        **{
            f"co_{c}": {"podsumowanie": podsumuj(lista_p), "klipy": _bez_czasow(lista_p)}
            for c, lista_p in przebiegi.items()
        },
    }
    _zapisz_wyniki("sciezka", w)
    return w


def krok_watki() -> dict:
    lista = klipy()[:KLIPY_WATKI]
    w = {}
    for watki in (1, 2, 4):
        detektor = _detektor_onnx(watki)
        _rozgrzej(detektor, lista[0])
        for co_ile in (1, 2):
            przebiegi = [przebieg_klipu(detektor, k, co_ile) for k in lista]
            w[f"watki_{watki}_co_{co_ile}"] = {"podsumowanie": podsumuj(przebiegi), "klipy": _bez_czasow(przebiegi)}
            print(f"{watki} wątki, co {co_ile}: {w[f'watki_{watki}_co_{co_ile}']['podsumowanie']['fps']:.1f} fps")
    _zapisz_wyniki("watki", w)
    return w


def _strumien(nazwa: str, id_klipow: list[str], watki: int, co_ile: int, bariera, kolejka) -> None:
    detektor = _detektor_onnx(watki)
    wszystkie = {k["id_klipu"]: k for k in klipy()}
    _rozgrzej(detektor, wszystkie[id_klipow[0]])
    bariera.wait()
    przebiegi = [przebieg_klipu(detektor, wszystkie[i], co_ile) for i in id_klipow]
    kolejka.put(
        {
            "strumien": nazwa,
            "podsumowanie": podsumuj(przebiegi),
            "klipy": _bez_czasow(przebiegi),
            "pamiec_szczytowa_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,  # macOS: bajty
        }
    )


def krok_dwa_doki() -> dict:
    id_klipow = [k["id_klipu"] for k in klipy()[:KLIPY_WATKI]]
    kontekst = mp.get_context("spawn")
    w = {"watki_na_strumien": WATKI // 2, "klipy": id_klipow}
    for co_ile in (1, 2):
        bariera, kolejka = kontekst.Barrier(2), kontekst.Queue()
        procesy = [
            kontekst.Process(target=_strumien, args=(n, kl, WATKI // 2, co_ile, bariera, kolejka))
            for n, kl in (("dok_A", id_klipow), ("dok_B", id_klipow[::-1]))
        ]
        for p in procesy:
            p.start()
        wyniki = sorted((kolejka.get() for _ in procesy), key=lambda x: x["strumien"])
        for p in procesy:
            p.join()
        w[f"co_{co_ile}"] = wyniki
        print(
            f"2 doki, co {co_ile}: " + ", ".join(f"{x['strumien']} {x['podsumowanie']['fps']:.1f} fps" for x in wyniki)
        )
    _zapisz_wyniki("dwa_doki", w)
    return w


class DetektorPytorchCpu:
    """Linia bazowa: v2c przez Ultralytics w PyTorch na CPU (pewność, NMS 0,5 i 640 px jak `DetektorYolo`)."""

    def __init__(self, watki: int):
        from api.ai.detektor_dok import yolo_v2

        yolo_v2.torch.set_num_threads(watki)
        self.model = yolo_v2.YOLO(str(yolo_v2.sciezka_modelu("v2c_grupowy")))
        self.wersja = "v2c_grupowy"
        self.klasy = list(KLASY)

    def wykryj(self, obraz_rgb: np.ndarray, prog_pewnosci: float = 0.25) -> list[Ramka]:
        b = self.model.predict(
            np.ascontiguousarray(obraz_rgb[..., ::-1]),
            conf=prog_pewnosci,
            iou=0.5,
            imgsz=640,
            device="cpu",
            verbose=False,
        )[0].boxes
        return [
            Ramka(self.klasy[int(k)], float(p), *(float(v) for v in xyxy))
            for k, p, xyxy in zip(b.cls.tolist(), b.conf.tolist(), b.xyxy.tolist())
        ]


def _pytorch_proces(id_klipow: list[str], kolejka) -> None:
    cv2.setNumThreads(1)
    detektor = DetektorPytorchCpu(WATKI)
    wszystkie = {k["id_klipu"]: k for k in klipy()}
    _rozgrzej(detektor, wszystkie[id_klipow[0]])
    przebiegi = [przebieg_klipu(detektor, wszystkie[i], 1) for i in id_klipow]
    kolejka.put({"podsumowanie": podsumuj(przebiegi), "klipy": _bez_czasow(przebiegi)})


def krok_pytorch() -> dict:
    """PyTorch w osobnym procesie, żeby proces pomiaru ONNX nie ładował PyTorch."""
    id_klipow = [k["id_klipu"] for k in klipy()[:KLIPY_PYTORCH]]
    kontekst = mp.get_context("spawn")
    kolejka = kontekst.Queue()
    proces = kontekst.Process(target=_pytorch_proces, args=(id_klipow, kolejka))
    proces.start()
    w = kolejka.get()
    proces.join()
    w["klipy_lista"] = id_klipow
    _zapisz_wyniki("pytorch", w)
    print(f"PyTorch CPU: {w['podsumowanie']['fps']:.1f} fps")
    return w


# --------------------------------------------------------------------------------------------------------------------
# Wierność eksportu i błąd liczenia (bez pomiaru czasu)
# --------------------------------------------------------------------------------------------------------------------


def _iou_macierz(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    x0 = np.maximum(a[:, None, 0], b[None, :, 0])
    y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2])
    y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    czesc = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    pa = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    pb = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return czesc / (pa[:, None] + pb[None, :] - czesc)


def pary_ramek(onnx: pd.DataFrame, pt: pd.DataFrame) -> dict:
    """Zachłanne pary ramek tej samej klasy i klatki (IoU ≥ IOU_E1), od najpewniejszej ramki PyTorch."""
    pary, roznice = 0, []
    kol = ["x0", "y0", "x1", "y1"]
    pt_g = dict(tuple(pt.groupby(["nr_klatki", "klasa"])))
    onnx_g = dict(tuple(onnx.groupby(["nr_klatki", "klasa"])))
    for klucz, a in pt_g.items():
        b = onnx_g.get(klucz)
        if b is None:
            continue
        a = a.sort_values("pewnosc", ascending=False)
        iou = _iou_macierz(a[kol].to_numpy(), b[kol].to_numpy())
        wolne = np.ones(len(b), dtype=bool)
        for i in range(len(a)):
            kandydaci = np.where(wolne & (iou[i] >= IOU_E1))[0]
            if kandydaci.size:
                j = kandydaci[np.argmax(iou[i, kandydaci])]
                wolne[j] = False
                pary += 1
                roznice.append(abs(a["pewnosc"].iloc[i] - b["pewnosc"].iloc[j]))
    return {"pary": pary, "ramki_pt": len(pt), "ramki_onnx": len(onnx), "roznice_pewnosci": roznice}


def _bootstrap_roznicy(a: np.ndarray, b: np.ndarray) -> dict:
    rng = np.random.default_rng(ZIARNO)
    los = rng.integers(0, len(a), size=(LOSOWANIA, len(a)))
    r = a[los].mean(axis=1) - b[los].mean(axis=1)
    return {
        "wartosc": float(a.mean() - b.mean()),
        "od": float(np.percentile(r, 2.5)),
        "do": float(np.percentile(r, 97.5)),
    }


def licznik_na_ramkach(klip: dict, klatki: list[list[Ramka]], co_ile: int) -> dict[str, float]:
    licznik = Licznik(klip["typ"], Linia.z_metadanych(klip), float(klip["fps"]), ustawienia_strojone(LICZNIK), co_ile)
    for nr, lista in enumerate(klatki):
        if nr % co_ile == 0:
            licznik.krok(nr, lista)
        else:
            licznik.krok_bez_detekcji(nr)
    stan = licznik.stan()
    return {f"{kl}_v3b": float(stan[kl]["saldo"]) for kl in KLASY_LICZONE}


def miary_liczenia(d: pd.DataFrame, kolumna: str) -> dict:
    wynik = {}
    for kl in KLASY_LICZONE:
        blad = d[f"{kl}_{kolumna}"] - d[v3.KOLUMNA_PRAWDY[kl]]
        wynik[kl] = {
            "mae": float(blad.abs().mean()),
            "dokladnie": int((blad == 0).sum()),
            "zawyzone": int((blad > 0).sum()),
            "zanizone": int((blad < 0).sum()),
        }
    wynik["blad_operacji"] = float(
        sum((d[f"{kl}_{kolumna}"] - d[v3.KOLUMNA_PRAWDY[kl]]).abs() for kl in KLASY_LICZONE).mean()
    )
    return wynik


def krok_wiernosc() -> dict:
    w = _wczytaj_wyniki()
    if "sciezka" not in w:
        raise RuntimeError("Najpierw krok `sciezka`")
    lista = klipy()
    prawda = pd.DataFrame(lista)
    # E1: ramki ONNX wobec zapisanych ramek PyTorch
    pary = {"pary": 0, "ramki_pt": 0, "ramki_onnx": 0, "roznice_pewnosci": []}
    na_klip = []
    for klip in lista:
        onnx = pd.read_parquet(KATALOG_RAMEK_ONNX / f"{klip['id_klipu']}.parquet")
        pt, _ = v3.ramki_klipu(klip["id_klipu"])
        pt = pt[pt["pewnosc"] >= ustawienia_strojone(LICZNIK).prog_detekcji]
        p = pary_ramek(onnx, pt)
        na_klip.append({"id_klipu": klip["id_klipu"], **{k: v for k, v in p.items() if k != "roznice_pewnosci"}})
        for k in ("pary", "ramki_pt", "ramki_onnx"):
            pary[k] += p[k]
        pary["roznice_pewnosci"] += p["roznice_pewnosci"]
    roznice = np.array(pary["roznice_pewnosci"])
    e1 = {
        "pary": pary["pary"],
        "ramki_pt": pary["ramki_pt"],
        "ramki_onnx": pary["ramki_onnx"],
        "udzial_pt": pary["pary"] / pary["ramki_pt"],
        "udzial_onnx": pary["pary"] / pary["ramki_onnx"],
        "roznica_pewnosci_mediana": float(np.median(roznice)),
        "roznica_pewnosci_maks": float(roznice.max()),
        "klipy_z_brakami": [k for k in na_klip if k["pary"] < max(k["ramki_pt"], k["ramki_onnx"])],
    }
    e1["obalil"] = bool(e1["udzial_pt"] < PROG_E1 or e1["udzial_onnx"] < PROG_E1)

    # Liczniki: ONNX (z kroku sciezka) i zapisane ramki PyTorch, co 1 i co 2
    d = prawda.copy()
    for c in (1, 2):
        onnx = pd.DataFrame(w["sciezka"][f"co_{c}"]["klipy"]).set_index("id_klipu")
        for kl in KLASY_LICZONE:
            d[f"{kl}_onnx_co_{c}"] = d["id_klipu"].map(onnx[f"{kl}_v3b"])
    for klip_i, klip in enumerate(lista):
        klatki = v3.ramki_klatek(*v3.ramki_klipu(klip["id_klipu"]))
        for c in (1, 2):
            for kl, v in licznik_na_ramkach(klip, klatki, c).items():
                d.loc[klip_i, f"{kl.replace('_v3b', '')}_pt_co_{c}"] = v
    for kl in KLASY_LICZONE:
        d[f"{kl}_wpisane"] = d[v3.KOLUMNA_WPISANA[kl]].astype(float)
        d[f"{kl}_dokument"] = d[v3.KOLUMNA_DOKUMENTU[kl]].astype(float)
    rozne = d[np.logical_or.reduce([d[f"{kl}_onnx_co_1"] != d[f"{kl}_pt_co_1"] for kl in KLASY_LICZONE])][
        "id_klipu"
    ].tolist()
    e2 = {"klipy_z_inna_liczba": rozne, "obalil": bool(rozne)}

    def bl(kolumna: str) -> np.ndarray:
        return sum((d[f"{kl}_{kolumna}"] - d[v3.KOLUMNA_PRAWDY[kl]]).abs() for kl in KLASY_LICZONE).to_numpy(float)

    r5 = _bootstrap_roznicy(bl("onnx_co_2"), bl("onnx_co_1"))
    e5 = {"roznica": r5, "obalil": bool(r5["wartosc"] > 0)}
    r6 = _bootstrap_roznicy(bl("pt_co_2"), bl("pt_co_1"))
    e6 = {"roznica": r6, "obalil_pt": bool(r6["wartosc"] > 0)}
    e6["obalil"] = bool(e6["obalil_pt"] != e5["obalil"])
    kolumny = ["onnx_co_1", "onnx_co_2", "pt_co_1", "pt_co_2", "wpisane", "dokument"]
    roznice_co = d[np.logical_or.reduce([d[f"{kl}_onnx_co_2"] != d[f"{kl}_onnx_co_1"] for kl in KLASY_LICZONE])]
    wynik = {
        "E1": e1,
        "E2": e2,
        "E5": e5,
        "E6": e6,
        "liczenie": {k: miary_liczenia(d, k) for k in kolumny},
        "klipy_co_2_inne_niz_co_1": roznice_co[
            ["id_klipu", "typ", "oswietlenie", "palety_gt", "kartony_gt"]
            + [f"{kl}_{k}" for k in ("onnx_co_1", "onnx_co_2") for kl in KLASY_LICZONE]
        ].to_dict(orient="records"),
        "operacje": d[
            ["id_klipu", "typ", "oswietlenie", "palety_gt", "kartony_gt"]
            + [f"{kl}_{k}" for k in kolumny for kl in KLASY_LICZONE]
        ].to_dict(orient="records"),
    }
    _zapisz_wyniki("wiernosc", wynik)
    return wynik


def krok_przyczyny() -> dict:
    """Diagnoza po E5 (dopisana po wyniku, niesprawdzona): dlaczego co 2 gubi obiekty, na zapisanych ramkach PyTorch.

    Dla każdej klasy: (a) IoU ramki tego samego toru (co 1) na klatkach n i n + 1 oraz n i n + 2, wobec minimalnego IoU
    dopasowania ByteTracka z ustawień (`minimum_iou_threshold`); (b) liczba torów i torów od minimalnej długości przy
    co 1 i co 2.
    """
    ust = ustawienia_strojone(LICZNIK)
    iou = {kl: {1: [], 2: []} for kl in KLASY_LICZONE}
    tory = {f"{kl}_co_{c}": {"tory": 0, "tory_dlugie": 0, "suma_salda": 0} for kl in KLASY_LICZONE for c in (1, 2)}
    for klip in klipy():
        klatki = v3.ramki_klatek(*v3.ramki_klipu(klip["id_klipu"]))
        for c in (1, 2):
            licznik = Licznik(klip["typ"], Linia.z_metadanych(klip), float(klip["fps"]), ust, c)
            ramki_torow: dict[tuple, dict[int, np.ndarray]] = {}
            for nr, lista in enumerate(klatki):
                if nr % c:
                    licznik.krok_bez_detekcji(nr)
                    continue
                sl = licznik.krok(nr, lista)
                if c == 1 and len(sl):
                    for xyxy, k, t in zip(sl.xyxy, sl.class_id, sl.tracker_id):
                        ramki_torow.setdefault((KLASY[int(k)], int(t)), {})[nr] = xyxy
            for kl, s in licznik.stan().items():
                tory[f"{kl}_co_{c}"]["tory"] += s["unikalne_id"]
                tory[f"{kl}_co_{c}"]["tory_dlugie"] += s["tory_dlugie"]
                tory[f"{kl}_co_{c}"]["suma_salda"] += s["saldo"]
            for (kl, _), r in ramki_torow.items():
                for nr, a in r.items():
                    for odstep in (1, 2):
                        if nr + odstep in r:
                            iou[kl][odstep].append(float(_iou_macierz(a[None], r[nr + odstep][None])[0, 0]))
    wynik = {
        "minimum_iou_threshold": ust.minimum_iou_threshold,
        "iou_toru": {
            kl: {
                f"odstep_{o}": {
                    "pary": len(v),
                    "mediana": float(np.median(v)),
                    "ponizej_progu": float(np.mean(np.array(v) < ust.minimum_iou_threshold)),
                }
                for o, v in d.items()
            }
            for kl, d in iou.items()
        },
        "tory": tory,
    }
    _zapisz_wyniki("przyczyny", wynik)
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany z pomiarów czasu i tabele
# --------------------------------------------------------------------------------------------------------------------


def sprawdziany_czasu(w: dict) -> dict:
    s = {}
    if "sciezka" in w:
        p1, p2 = w["sciezka"]["co_1"]["podsumowanie"], w["sciezka"]["co_2"]["podsumowanie"]
        s["E3"] = {
            "fps": p1["fps"],
            "fps_najwolniejszego_klipu": p1["fps_najwolniejszego_klipu"],
            "obalil": bool(p1["fps"] < FPS_KAMERY or p1["fps_najwolniejszego_klipu"] < FPS_KAMERY),
        }
        s["E7"] = {"iloraz": p2["fps"] / p1["fps"], "obalil": bool(p2["fps"] / p1["fps"] < PROG_E7)}
    if "dwa_doki" in w:
        st = w["dwa_doki"]["co_1"]
        s["E4"] = {
            "fps": {x["strumien"]: x["podsumowanie"]["fps"] for x in st},
            "fps_najwolniejszego_klipu": {x["strumien"]: x["podsumowanie"]["fps_najwolniejszego_klipu"] for x in st},
            "obalil": bool(
                any(
                    x["podsumowanie"]["fps"] < FPS_KAMERY or x["podsumowanie"]["fps_najwolniejszego_klipu"] < FPS_KAMERY
                    for x in st
                )
            ),
        }
    if "watki" in w and "sciezka" in w:
        e8 = {}
        for c in (1, 2):
            ref = [k for k in w["sciezka"][f"co_{c}"]["klipy"]][:KLIPY_WATKI]
            fps_ref = sum(k["klatki"] for k in ref) / sum(k["sekundy"] for k in ref)
            fps_pow = w["watki"][f"watki_{WATKI}_co_{c}"]["podsumowanie"]["fps"]
            e8[f"co_{c}"] = {"sciezka": fps_ref, "watki": fps_pow, "roznica_wzgledna": fps_pow / fps_ref - 1}
        e8["obalil"] = bool(any(abs(v["roznica_wzgledna"]) > PROG_E8 for k, v in e8.items() if k.startswith("co_")))
        s["E8"] = e8
    if "pytorch" in w and "sciezka" in w:
        ids = set(w["pytorch"]["klipy_lista"])
        ref = [k for k in w["sciezka"]["co_1"]["klipy"] if k["id_klipu"] in ids]
        fps_onnx = sum(k["klatki"] for k in ref) / sum(k["sekundy"] for k in ref)
        fps_pt = w["pytorch"]["podsumowanie"]["fps"]
        s["E9"] = {
            "fps_onnx": fps_onnx,
            "fps_pytorch": fps_pt,
            "iloraz": fps_onnx / fps_pt,
            "obalil": bool(fps_onnx <= fps_pt),
        }
    return s


def _l(x, miejsca: int = 1) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _tabela(wiersze: list[dict]) -> str:
    if not wiersze:
        return "(brak)"
    kol = list(wiersze[0])
    return "\n".join(
        [
            "| " + " | ".join(kol) + " |",
            "|" + "---|" * len(kol),
            *("| " + " | ".join(str(r[k]) for k in kol) + " |" for r in wiersze),
        ]
    )


def _wiersz_czasu(nazwa: str, p: dict) -> dict:
    e = p["ms_etapu_na_klatke"]
    return {
        "Przebieg": nazwa,
        "Klatki": p["klatki"],
        "FPS": _l(p["fps"]),
        "FPS najwolniejszego klipu": f"{_l(p['fps_najwolniejszego_klipu'])} ({p['klip_najwolniejszy']})",
        "Klatka: mediana / p99 / maks. [ms]": f"{_l(p['ms_klatki']['mediana'])} / {_l(p['ms_klatki']['p99'])} / "
        f"{_l(p['ms_klatki']['maks'])}",
        "Dekodowanie [ms/klatkę]": _l(e["dekodowanie"], 2),
        "Przygotowanie": _l(e["przygotowanie"], 2),
        "Sieć": _l(e["siec"], 2),
        "NMS": _l(e["nms"], 2),
        "ByteTrack + linia": _l(e["licznik"], 2),
        "Poza etapami": _l(p["ms_poza_etapami_na_klatke"], 2),
    }


def tabele() -> str:
    w = _wczytaj_wyniki()
    s = sprawdziany_czasu(w)
    cz = ["# Tabele do docs/c4_edge.md (generuje c4_edge.py)\n", f"Środowisko: {w.get('srodowisko')}\n"]
    wiersze = []
    if "sciezka" in w:
        for c in (1, 2):
            wiersze.append(_wiersz_czasu(f"ONNX, co {c}, 4 wątki, 40 klipów", w["sciezka"][f"co_{c}"]["podsumowanie"]))
    if "watki" in w:
        for k, v in w["watki"].items():
            t, c = k.split("_")[1], k.split("_")[3]
            wiersze.append(_wiersz_czasu(f"ONNX, co {c}, {t} wątki, 10 klipów", v["podsumowanie"]))
    if "dwa_doki" in w:
        for c in (1, 2):
            for x in w["dwa_doki"][f"co_{c}"]:
                wiersze.append(
                    _wiersz_czasu(f"2 doki naraz: {x['strumien']}, co {c}, 2 wątki, 10 klipów", x["podsumowanie"])
                )
    if "pytorch" in w:
        wiersze.append(_wiersz_czasu("PyTorch CPU, co 1, 4 wątki, 5 klipów", w["pytorch"]["podsumowanie"]))
    cz += ["## Czas całej ścieżki\n", _tabela(wiersze)]
    if "dwa_doki" in w:
        cz.append(
            "\nPamięć szczytowa procesu strumienia [MB]: "
            + "; ".join(
                f"co {c} {x['strumien']}: {_l(x['pamiec_szczytowa_mb'])}"
                for c in (1, 2)
                for x in w["dwa_doki"][f"co_{c}"]
            )
        )
    if "wiernosc" in w:
        lw = w["wiernosc"]
        cz.append("\n## Błąd liczenia na 40 klipach walidacyjnych (v3b strojony)\n")
        nazwy = {
            "onnx_co_1": "ONNX, co 1",
            "onnx_co_2": "ONNX, co 2",
            "pt_co_1": "PyTorch (zapisane ramki), co 1",
            "pt_co_2": "PyTorch (zapisane ramki), co 2",
            "wpisane": "wpis magazyniera",
            "dokument": "dokument WMS",
        }
        cz.append(
            _tabela(
                [
                    {
                        "Licznik": nazwy[k],
                        "Palety: MAE": _l(m["paleta"]["mae"], 3),
                        "Palety: dokładnie": f"{m['paleta']['dokladnie']} z 40",
                        "Palety: zawyż. / zaniż.": f"{m['paleta']['zawyzone']} / {m['paleta']['zanizone']}",
                        "Kartony: MAE": _l(m["karton"]["mae"], 3),
                        "Kartony: dokładnie": f"{m['karton']['dokladnie']} z 40",
                        "Kartony: zawyż. / zaniż.": f"{m['karton']['zawyzone']} / {m['karton']['zanizone']}",
                        "Błąd operacji": _l(m["blad_operacji"], 3),
                    }
                    for k, m in lw["liczenie"].items()
                ]
            )
        )
        cz.append("\n## Klipy, w których co 2 liczy inaczej niż co 1 (ONNX)\n")
        cz.append(_tabela(lw["klipy_co_2_inne_niz_co_1"]))
        s.update({k: lw[k] for k in ("E1", "E2", "E5", "E6")})
    if "przyczyny" in w:
        pr = w["przyczyny"]
        cz.append(f"\n## Przyczyny (zapisane ramki PyTorch; minimalne IoU dopasowania {pr['minimum_iou_threshold']})\n")
        cz.append(
            _tabela(
                [
                    {
                        "Klasa": kl,
                        **{
                            f"IoU toru, odstęp {o}: mediana / poniżej progu": f"{_l(d[f'odstep_{o}']['mediana'], 3)} / "
                            f"{_l(100 * d[f'odstep_{o}']['ponizej_progu'])}% ({d[f'odstep_{o}']['pary']} par)"
                            for o in (1, 2)
                        },
                        **{
                            f"co {c}: tory / długie / suma salda": " / ".join(
                                str(pr["tory"][f"{kl}_co_{c}"][x]) for x in ("tory", "tory_dlugie", "suma_salda")
                            )
                            for c in (1, 2)
                        },
                    }
                    for kl, d in pr["iou_toru"].items()
                ]
            )
        )
    cz.append("\n## Sprawdziany\n")
    cz.append("```json\n" + json.dumps(s, ensure_ascii=False, indent=1, default=float) + "\n```")
    tekst = "\n".join(cz) + "\n"
    TABELE.write_text(tekst, encoding="utf-8")
    return tekst


def main() -> None:
    parser = argparse.ArgumentParser(description="Licznik przy doku na module: ONNX, FPS, detekcja co 2. klatkę.")
    parser.add_argument("krok", choices=["sciezka", "watki", "dwa_doki", "pytorch", "wiernosc", "przyczyny", "tabele"])
    krok = parser.parse_args().krok
    {
        "sciezka": krok_sciezka,
        "watki": krok_watki,
        "dwa_doki": krok_dwa_doki,
        "pytorch": krok_pytorch,
        "wiernosc": krok_wiernosc,
        "przyczyny": krok_przyczyny,
        "tabele": lambda: None,
    }[krok]()
    w = _wczytaj_wyniki()
    if w:
        w["sprawdziany_czasu"] = sprawdziany_czasu(w)
        WYNIKI.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    print(tabele())


if __name__ == "__main__":
    main()
