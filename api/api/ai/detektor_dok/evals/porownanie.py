"""Ocena wersji detektora przy doku na zbiorach testowych (raport `docs/c4_detektor_v2.md`).

Uruchomienie z katalogu głównego repozytorium, po uczeniu wersji (`versions/<wersja>/trening.py`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.porownanie
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.porownanie --tylko-tabele   # bez ponownej oceny

Każdy model oceniam raz na każdym zbiorze oceny walidatorem Ultralytics (domyślne ustawienia walidacji: 640 px,
próg pewności 0,001; mAP50 i mAP50-95 jak w Ultralytics). Walidator pochodny (`WalidatorZapisujacy`) zachowuje przy tym
wyniki każdego zdjęcia (dopasowania przy 10 progach IoU, pewność i klasy), z których liczę te same miary funkcją
`ap_per_class` z Ultralytics na podpróbach do bootstrapu. Wyniki: `wyniki_porownanie.json` i `porownanie.md` obok,
wyniki zdjęć w `data_work/ultralytics/ocena/` (poza gitem).

Zbiory oceny (te same klatki tylko dla tej samej części tego samego podziału):
- `test_grupowy_v2`: 90 klatek z 18 nagrań części `test` podziału grupowego, ramki po poprawce v2 (linia porównań
  v2a i v2c; tak ma wyglądać praca przy doku: nagrania, których model nie widział);
- `test_grupowy_zespol`: te same klatki z ramkami zespołu (instrukcja v1), osobna linia bazowa;
- `test_losowy_v2`: 90 klatek testu podziału losowego (v2b), ramki v2; inne klatki, więc nie porównuję z powyższymi;
- `walidacja_grupowa_v2`: walidacja podziału grupowego (tylko do sprawdzianu D5);
- `test_noc`: 60 klatek nocnych z 12 nagrań `data/wideo/test_noc` z dokładnymi ramkami (prawda do oceny końcowej,
  `zbiory_yolo.zbuduj_test_noc`); test grupowy dzielę dodatkowo według oświetlenia nagrania (z tych samych wyników
  zdjęć, bez ponownej oceny).

Ocenę już zapisaną (wynik w `wyniki_porownanie.json` i wyniki zdjęć w `data_work/ultralytics/ocena/`) skrypt bierze
z plików zamiast oceniać model drugi raz na tym samym zbiorze (`--od-nowa` wymusza ocenę wszystkiego).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszą oceną na teście. Bootstrap: 2 000 losowań
nagrań ze zwracaniem (ziarno 2026); każde losowanie bierze wszystkie klatki wylosowanych nagrań, a przedział to
percentyle 2,5 i 97,5.
- D1. v2c lepiej niż v2a wykrywa kartony na nagraniach, których nie widział. Sprawdzian: AP50-95 kartonu na
  `test_grupowy_v2`, różnica v2c − v2a, bootstrap parami po 18 nagraniach testu. Próg obalenia: dolna granica 95%
  przedziału różnicy ≤ 0.
- D2. Poprawka kartonów nie psuje pozostałych klas. Sprawdzian: AP50-95 palety, wózka i osoby, v2c − v2a, ten sam
  bootstrap. Próg obalenia: górna granica przedziału < 0 w którejkolwiek z tych klas.
- D3. Wynik D1 nie zależy od ziarna uczenia. Sprawdzian: ta sama różnica dla modeli uczonych z ziarnem 1
  (`artefakty/ziarno_1/`). Próg obalenia: różnica AP50-95 kartonu v2c − v2a przy ziarnie 1 ≤ 0.
- D4. Liczby walidatora i moje wyniki zdjęć to to samo. Sprawdzian: mAP50-95 z `ap_per_class` na zachowanych
  wynikach wszystkich zdjęć wobec mAP50-95 walidatora. Próg obalenia: różnica > 0,001 albo inna liczba zdjęć niż
  w zbiorze.
- D5. Wynik v2b mówi, jak detektor działa na nowym nagraniu. Sprawdziany: (i) odsetek klatek testu v2b, których
  nagranie ma inne klatki w treningu v2b; (ii) na tych samych klatkach testu v2b z nagrań, których v2c nie widział
  w treningu (część walidacji i testu podziału grupowego), mAP50-95 v2b − v2c, bootstrap parami po nagraniach.
  Próg obalenia: (i) ponad 50% albo (ii) dolna granica przedziału różnicy > 0 (v2b lepszy na tych samych klatkach,
  bo widział ich nagrania).

Sprawdziany v2d (augmentacja oświetlenia), zapisane przed pierwszą oceną v2c i v2d na `test_noc`:
- D6. v2d lepiej niż v2c wykrywa obiekty nocą. Sprawdzian: mAP50-95 na `test_noc`, różnica v2d − v2c, bootstrap
  parami po 12 nagraniach. Próg obalenia: dolna granica przedziału ≤ 0.
- D7. Augmentacja nie psuje wyniku w dzień. Sprawdzian: mAP50-95 na klatkach `dzien` testu grupowego (ramki v2),
  v2d − v2c, bootstrap parami po nagraniach. Próg obalenia: górna granica przedziału < 0.
- D8. Wynik D6 nie zależy od ziarna uczenia. Sprawdzian: ta sama różnica dla modeli z ziarnem 1. Próg obalenia:
  różnica mAP50-95 v2d − v2c na `test_noc` przy ziarnie 1 ≤ 0.

Sprawdzian v4 (v2c w ONNX, docs/c4_edge.md), zapisany przed oceną v4_onnx na teście:
- D9. Eksport do ONNX nie zmienia jakości detekcji. Sprawdzian: mAP50-95 na `test_grupowy_v2`, v4_onnx − v2c (walidator
  Ultralytics; v4_onnx na CPU z wejściem 384 × 640 z metadanych ONNX). Próg obalenia: |różnica| > 0,005.
"""

import argparse
import json
import pickle
from pathlib import Path

import numpy as np
import pandas as pd

from api.ai.detektor_dok import yolo_v2  # noqa: F401  (najpierw ustawienia Ultralytics w data_work)
from api.ai.detektor_dok import zbiory_yolo
from api.ai.detektor_dok.base import KLASY
from api.ai.detektor_dok.evals.c4_dane import _liczba, _werdykt, tabela_md
from api.ai.detektor_dok.yolo_v2 import KATALOG_ULTRALYTICS, PRZEPIS, URZADZENIE, YOLO, sciezka_modelu

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_porownanie.json"
SCIEZKA_TABELI = KATALOG / "porownanie.md"
KATALOG_OCENY = KATALOG_ULTRALYTICS / "ocena"
ZIARNO = 2026
LOSOWANIA = 2000
PROG_D4 = 0.001
PROG_D5_PRZECIEK = 0.5
PROG_D9 = 0.005

# zbiór oceny: (zbiór z zbiory_yolo, część zbioru)
ZBIORY_OCENY = {
    "test_grupowy_v2": ("c_v2_grupowy", "test"),
    "test_grupowy_zespol": ("a_zespol_grupowy", "test"),
    "test_losowy_v2": ("b_v2_losowy", "test"),
    "walidacja_grupowa_v2": ("c_v2_grupowy", "walidacja"),
    "test_noc": ("test_noc", "test"),
}
OPISY_ZBIOROW = {
    "test_grupowy_v2": "test podziału grupowego (90 klatek, 18 nagrań), ramki v2",
    "test_grupowy_zespol": "test podziału grupowego (90 klatek, 18 nagrań), ramki zespołu (v1)",
    "test_losowy_v2": "test podziału losowego (90 klatek z 63 nagrań), ramki v2",
    "walidacja_grupowa_v2": "walidacja podziału grupowego (90 klatek, 18 nagrań), ramki v2",
    "test_noc": "test nocny `data/wideo/test_noc` (60 klatek, 12 nagrań), dokładne ramki",
}
# (wersja, ziarno, zbiór oceny)
OCENY = [
    ("v2a_zespol", 0, "test_grupowy_v2"),
    ("v2a_zespol", 0, "test_grupowy_zespol"),
    ("v2b_losowy", 0, "test_losowy_v2"),
    ("v2c_grupowy", 0, "test_grupowy_v2"),
    ("v2c_grupowy", 0, "test_grupowy_zespol"),
    ("v2c_grupowy", 0, "walidacja_grupowa_v2"),
    ("v2a_zespol", 1, "test_grupowy_v2"),
    ("v2c_grupowy", 1, "test_grupowy_v2"),
    ("v2c_grupowy", 0, "test_noc"),
    ("v2c_grupowy", 1, "test_noc"),
    ("v2d_augmentacja", 0, "test_grupowy_v2"),
    ("v2d_augmentacja", 0, "test_noc"),
    ("v2d_augmentacja", 1, "test_grupowy_v2"),
    ("v2d_augmentacja", 1, "test_noc"),
    ("v4_onnx", 0, "test_grupowy_v2"),
]
NAZWY_WERSJI = {
    "v2a_zespol": "Liczenie palet v2a",
    "v2b_losowy": "Liczenie palet v2b",
    "v2c_grupowy": "Liczenie palet v2c",
    "v2d_augmentacja": "Liczenie palet v2d",
    "v4_onnx": "Liczenie palet v4",
}
# Wersje, których model nie jest plikiem `best.pt` Ultralytics: ścieżka modelu i urządzenie oceny.
# v4_onnx: v2c w ONNX (docs/c4_edge.md); walidator Ultralytics bierze rozmiar wejścia 384 × 640 z metadanych ONNX.
MODELE_INNE = {
    "v4_onnx": (zbiory_yolo.KATALOG_GLOWNY / "api/api/ai/detektor_dok/versions/v4_onnx/artefakty/model.onnx", "cpu"),
}
OSWIETLENIA = ["dzien", "noc", "pod_slonce", "mokra_posadzka"]


def klucz(wersja: str, ziarno: int, zbior_oceny: str) -> str:
    return f"{wersja}{f'_ziarno_{ziarno}' if ziarno else ''}/{zbior_oceny}"


# --------------------------------------------------------------------------------------------------------------------
# Ocena walidatorem Ultralytics z zachowaniem wyników zdjęć
# --------------------------------------------------------------------------------------------------------------------


def walidator_zapisujacy():
    """Klasa walidatora Ultralytics, która zachowuje wyniki każdego zdjęcia w `metrics.na_zdjecie`."""
    from ultralytics.models.yolo.detect import DetectionValidator

    class WalidatorZapisujacy(DetectionValidator):
        def init_metrics(self, model):
            super().init_metrics(model)
            self.metrics.na_zdjecie = []
            oryginalna = self.metrics.update_stats

            def update_stats(stat):
                self.metrics.na_zdjecie.append(
                    {
                        "klatka": Path(stat["im_name"]).name,
                        "tp": np.array(stat["tp"], dtype=bool).copy(),
                        "conf": np.array(stat["conf"], dtype=float).copy(),
                        "pred_cls": np.array(stat["pred_cls"], dtype=float).copy(),
                        "target_cls": np.array(stat["target_cls"], dtype=float).copy(),
                    }
                )
                oryginalna(stat)

            self.metrics.update_stats = update_stats

    return WalidatorZapisujacy


def ocen(wersja: str, ziarno: int, zbior_oceny: str) -> dict:
    """Jedna ocena: miary walidatora Ultralytics i wyniki zdjęć (zapisane w `data_work/ultralytics/ocena/`)."""
    zbior, czesc = ZBIORY_OCENY[zbior_oceny]
    sciezka, urzadzenie = MODELE_INNE.get(wersja, (sciezka_modelu(wersja, ziarno), URZADZENIE))
    model = YOLO(str(sciezka), task="detect")
    nazwa = klucz(wersja, ziarno, zbior_oceny).replace("/", "__")
    metryki = model.val(
        data=zbiory_yolo.sciezka_yaml(zbior),
        split=zbiory_yolo.KLUCZE_YOLO[czesc],
        imgsz=PRZEPIS["imgsz"],
        batch=PRZEPIS["batch"],
        device=urzadzenie,
        plots=False,
        verbose=False,
        project=str(KATALOG_OCENY),
        name=nazwa,
        exist_ok=True,
        validator=walidator_zapisujacy(),
    )
    box = metryki.box
    klasy = {}
    for i, k in enumerate(box.ap_class_index):
        p, r, ap50, ap = box.class_result(i)
        klasy[KLASY[int(k)]] = {"precyzja": p, "czulosc": r, "ap50": ap50, "ap50_95": ap}
    wynik = {
        "wersja": wersja,
        "ziarno": ziarno,
        "zbior_oceny": zbior_oceny,
        "zdjecia": len(metryki.na_zdjecie),
        "ramki": int(sum(len(z["target_cls"]) for z in metryki.na_zdjecie)),
        "map50": float(box.map50),
        "map50_95": float(box.map),
        "precyzja": float(box.mp),
        "czulosc": float(box.mr),
        "klasy": {k: {m: float(v) for m, v in d.items()} for k, d in klasy.items()},
    }
    KATALOG_OCENY.mkdir(parents=True, exist_ok=True)
    with open(KATALOG_OCENY / f"{nazwa}.pkl", "wb") as plik:
        pickle.dump(metryki.na_zdjecie, plik)
    return wynik


def wyniki_zdjec(wersja: str, ziarno: int, zbior_oceny: str) -> list[dict]:
    nazwa = klucz(wersja, ziarno, zbior_oceny).replace("/", "__")
    with open(KATALOG_OCENY / f"{nazwa}.pkl", "rb") as plik:
        return pickle.load(plik)


# --------------------------------------------------------------------------------------------------------------------
# Miary z wyników zdjęć i bootstrap po nagraniach
# --------------------------------------------------------------------------------------------------------------------


def miary(zdjecia: list[dict]) -> dict:
    """mAP50, mAP50-95 i AP klas z wyników zdjęć funkcją `ap_per_class` z Ultralytics (jak walidator)."""
    from ultralytics.utils.metrics import ap_per_class

    tp = np.concatenate([z["tp"].reshape(-1, 10) for z in zdjecia])
    conf = np.concatenate([z["conf"] for z in zdjecia])
    pred_cls = np.concatenate([z["pred_cls"] for z in zdjecia])
    target_cls = np.concatenate([z["target_cls"] for z in zdjecia])
    wynik = ap_per_class(tp, conf, pred_cls, target_cls)
    ap, klasy = wynik[5], wynik[6]
    if len(klasy) == 0:
        return {"map50": np.nan, "map50_95": np.nan, "klasy": {}}
    return {
        "map50": float(ap[:, 0].mean()),
        "map50_95": float(ap.mean()),
        "klasy": {KLASY[int(k)]: {"ap50": float(a[0]), "ap50_95": float(a.mean())} for k, a in zip(klasy, ap)},
    }


def _wartosc(m: dict, miara: str) -> float:
    """`map50`, `map50_95` albo `<klasa>/<ap50|ap50_95>`; NaN, gdy klasy nie ma w losowaniu."""
    if "/" in miara:
        klasa, rodzaj = miara.split("/")
        return m["klasy"].get(klasa, {}).get(rodzaj, np.nan)
    return m[miara]


def bootstrap_par(
    pierwsze: list[dict],
    drugie: list[dict],
    nagranie: dict[str, str],
    miary_do_liczenia: list[str],
    losowania: int = LOSOWANIA,
    ziarno: int = ZIARNO,
) -> dict[str, dict]:
    """Różnica drugie − pierwsze (te same klatki) i jej przedział 95% z bootstrapu po nagraniach.

    `pierwsze` i `drugie` to wyniki zdjęć dwóch modeli na tych samych klatkach. Gdy `pierwsze` jest puste, liczy
    przedział samej miary `drugie`.
    """
    po_klatce_2 = {z["klatka"]: z for z in drugie}
    po_klatce_1 = {z["klatka"]: z for z in pierwsze}
    klatki = sorted(po_klatce_2)
    if pierwsze and set(po_klatce_1) != set(po_klatce_2):
        raise ValueError("Bootstrap parami wymaga tych samych klatek w obu ocenach")
    nagrania = sorted({nagranie[k] for k in klatki})
    klatki_nagrania = {n: [k for k in klatki if nagranie[k] == n] for n in nagrania}
    rng = np.random.default_rng(ziarno)
    wyniki = {m: [] for m in miary_do_liczenia}
    for _ in range(losowania):
        los = rng.choice(len(nagrania), size=len(nagrania), replace=True)
        wybrane = [k for i in los for k in klatki_nagrania[nagrania[i]]]
        m2 = miary([po_klatce_2[k] for k in wybrane])
        m1 = miary([po_klatce_1[k] for k in wybrane]) if pierwsze else None
        for m in miary_do_liczenia:
            wyniki[m].append(_wartosc(m2, m) - (_wartosc(m1, m) if m1 else 0.0))
    caly2 = miary([po_klatce_2[k] for k in klatki])
    caly1 = miary([po_klatce_1[k] for k in klatki]) if pierwsze else None
    return {
        m: {
            "wartosc": _wartosc(caly2, m) - (_wartosc(caly1, m) if caly1 else 0.0),
            "od": float(np.nanpercentile(v, 2.5)),
            "do": float(np.nanpercentile(v, 97.5)),
            "nagrania": len(nagrania),
            "klatki": len(klatki),
        }
        for m, v in wyniki.items()
    }


# --------------------------------------------------------------------------------------------------------------------
# Przeciek w podziale losowym
# --------------------------------------------------------------------------------------------------------------------


def _ramki_zbioru(zbior: str, podzial: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for r in podzial.itertuples():
        tekst = (
            zbiory_yolo.KATALOG_ZBIOROW / zbior / "labels" / r.czesc / f"{r.klatka.removesuffix('.jpg')}.txt"
        ).read_text()
        for linia in tekst.splitlines():
            if linia.strip():
                k, xc, yc, w, h = linia.split()[:5]
                xc, yc, w, h = float(xc), float(yc), float(w), float(h)
                wiersze.append((r.klatka, r.nagranie, r.czesc, int(k), xc - w / 2, yc - h / 2, xc + w / 2, yc + h / 2))
    return pd.DataFrame(wiersze, columns=["klatka", "nagranie", "czesc", "klasa", "x0", "y0", "x1", "y1"])


def _iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    szer = np.clip(np.minimum(a[:, None, 2], b[None, :, 2]) - np.maximum(a[:, None, 0], b[None, :, 0]), 0, None)
    wys = np.clip(np.minimum(a[:, None, 3], b[None, :, 3]) - np.maximum(a[:, None, 1], b[None, :, 1]), 0, None)
    wspolne = szer * wys
    pole_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    pole_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return wspolne / (pole_a[:, None] + pole_b[None, :] - wspolne)


def przeciek(zbior: str, prog_iou: float = 0.9) -> dict:
    """Ile testu zbioru „widział” trening: klatki z nagraniem w treningu i ramki powtórzone w treningu.

    Ramka testu jest „powtórzona”, gdy w treningu jest ramka tej samej klasy z IoU ≥ `prog_iou` (obiekt, który stoi
    w tym samym miejscu kadru): osobno wśród klatek tego samego nagrania i wśród klatek dowolnego nagrania.
    """
    podzial = zbiory_yolo.wczytaj_podzial(zbior)
    test, trening = podzial[podzial["czesc"] == "test"], podzial[podzial["czesc"] == "trening"]
    w_treningu = trening.groupby("nagranie").size()
    ramki = _ramki_zbioru(zbior, podzial)
    rt, rr = ramki[ramki["czesc"] == "test"], ramki[ramki["czesc"] == "trening"]
    to_samo, dowolne = 0, 0
    for r in rt.itertuples():
        kandydaci = rr[rr["klasa"] == r.klasa]
        if kandydaci.empty:
            continue
        iou = _iou(np.array([[r.x0, r.y0, r.x1, r.y1]]), kandydaci[["x0", "y0", "x1", "y1"]].to_numpy())[0]
        dowolne += int((iou >= prog_iou).any())
        to_samo += int((iou[(kandydaci["nagranie"] == r.nagranie).to_numpy()] >= prog_iou).any())
    return {
        "zbior": zbior,
        "klatki_testu": len(test),
        "nagrania_testu": int(test["nagranie"].nunique()),
        "klatki_testu_z_nagraniem_w_treningu": int(test["nagranie"].isin(w_treningu.index).sum()),
        "klatek_tego_nagrania_w_treningu_srednio": float(test["nagranie"].map(w_treningu).fillna(0).mean()),
        "ramki_testu": len(rt),
        "ramki_powtorzone_w_tym_samym_nagraniu": to_samo,
        "ramki_powtorzone_w_dowolnym_nagraniu": dowolne,
        "prog_iou": prog_iou,
    }


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany i tabele
# --------------------------------------------------------------------------------------------------------------------


def _nagrania() -> dict[str, str]:
    """Klatka → nagranie dla wszystkich klatek ocen (klatki_anotacja i test_noc)."""
    nagranie = {}
    for zbior in ("c_v2_grupowy", "test_noc"):
        podzial = zbiory_yolo.wczytaj_podzial(zbior)
        nagranie |= dict(zip(podzial["klatka"], podzial["nagranie"]))
    return nagranie


def oceny_oswietlen(oceny: dict[str, dict]) -> dict[str, dict]:
    """Miary na klatkach testu grupowego (ramki v2) w każdym oświetleniu nagrania, z zapisanych wyników zdjęć."""
    podzial = zbiory_yolo.wczytaj_podzial("c_v2_grupowy")
    oswietlenie = dict(zip(podzial["klatka"], podzial["oswietlenie"]))
    wynik = {}
    for k in oceny:
        if not k.endswith("/test_grupowy_v2"):
            continue
        zdjecia = wyniki_zdjec(*_rozbierz(k))
        wynik[k] = {}
        for osw in OSWIETLENIA:
            wybrane = [z for z in zdjecia if oswietlenie[z["klatka"]] == osw]
            m = miary(wybrane)
            wynik[k][osw] = {
                **m,
                "zdjecia": len(wybrane),
                "nagrania": len({_nagrania()[z["klatka"]] for z in wybrane}),
            }
    return wynik


def sprawdziany(oceny: dict[str, dict]) -> dict:
    nagranie = _nagrania()
    klasy_miar = [f"{k}/ap50_95" for k in KLASY] + ["map50", "map50_95"]
    a = wyniki_zdjec("v2a_zespol", 0, "test_grupowy_v2")
    c = wyniki_zdjec("v2c_grupowy", 0, "test_grupowy_v2")
    roznica_ca = bootstrap_par(a, c, nagranie, klasy_miar)
    d1 = roznica_ca["karton/ap50_95"]
    d2 = {k: roznica_ca[f"{k}/ap50_95"] for k in ("paleta", "wozek_widlowy", "osoba")}

    wynik = {
        "D1": {**d1, "werdykt": _werdykt(d1["od"] <= 0)},
        "D2": {**d2, "werdykt": _werdykt(any(v["do"] < 0 for v in d2.values()))},
        "roznica_v2c_v2a_test_grupowy_v2": roznica_ca,
    }
    if klucz("v2a_zespol", 1, "test_grupowy_v2") in oceny and klucz("v2c_grupowy", 1, "test_grupowy_v2") in oceny:
        a1 = oceny[klucz("v2a_zespol", 1, "test_grupowy_v2")]["klasy"]["karton"]["ap50_95"]
        c1 = oceny[klucz("v2c_grupowy", 1, "test_grupowy_v2")]["klasy"]["karton"]["ap50_95"]
        wynik["D3"] = {"v2a": a1, "v2c": c1, "roznica": c1 - a1, "werdykt": _werdykt(c1 - a1 <= 0)}
    else:
        wynik["D3"] = {"werdykt": "nie policzono: brak modeli z ziarnem 1"}

    d4 = {}
    for k, o in oceny.items():
        wersja, ziarno, zbior_oceny = _rozbierz(k)
        zdj = wyniki_zdjec(wersja, ziarno, zbior_oceny)
        zbior, czesc = ZBIORY_OCENY[zbior_oceny]
        oczekiwane = int((zbiory_yolo.wczytaj_podzial(zbior)["czesc"] == czesc).sum())
        d4[k] = {"roznica": abs(miary(zdj)["map50_95"] - o["map50_95"]), "zdjecia": len(zdj), "oczekiwane": oczekiwane}
    wynik["D4"] = {
        "najwieksza_roznica": max(v["roznica"] for v in d4.values()),
        "oceny_z_inna_liczba_zdjec": [k for k, v in d4.items() if v["zdjecia"] != v["oczekiwane"]],
        "werdykt": _werdykt(any(v["roznica"] > PROG_D4 or v["zdjecia"] != v["oczekiwane"] for v in d4.values())),
    }

    p_b = przeciek("b_v2_losowy")
    p_c = przeciek("c_v2_grupowy")
    podzial_b = zbiory_yolo.wczytaj_podzial("b_v2_losowy")
    niewidziane = podzial_b[(podzial_b["czesc"] == "test") & podzial_b["podzial_grupowy"].isin(["walidacja", "test"])]
    b = [z for z in wyniki_zdjec("v2b_losowy", 0, "test_losowy_v2") if z["klatka"] in set(niewidziane["klatka"])]
    c_niewidziane = [
        z
        for z in wyniki_zdjec("v2c_grupowy", 0, "test_grupowy_v2")
        + wyniki_zdjec("v2c_grupowy", 0, "walidacja_grupowa_v2")
        if z["klatka"] in set(niewidziane["klatka"])
    ]
    para = bootstrap_par(c_niewidziane, b, nagranie, klasy_miar)
    tylko_test = set(niewidziane.loc[niewidziane["podzial_grupowy"] == "test", "klatka"])
    para_test = bootstrap_par(
        [z for z in c_niewidziane if z["klatka"] in tylko_test],
        [z for z in b if z["klatka"] in tylko_test],
        nagranie,
        ["map50", "map50_95"],
    )
    udzial = p_b["klatki_testu_z_nagraniem_w_treningu"] / p_b["klatki_testu"]
    wynik["D5"] = {
        "udzial_klatek_testu_z_nagraniem_w_treningu": udzial,
        "para_v2b_minus_v2c": para,
        "para_v2b_minus_v2c_tylko_czesc_test": para_test,
        "werdykt": _werdykt(udzial > PROG_D5_PRZECIEK or para["map50_95"]["od"] > 0),
    }
    wynik["przeciek"] = {"b_v2_losowy": p_b, "c_v2_grupowy": p_c}

    if klucz("v2d_augmentacja", 0, "test_noc") in oceny and klucz("v2c_grupowy", 0, "test_noc") in oceny:
        noc = bootstrap_par(
            wyniki_zdjec("v2c_grupowy", 0, "test_noc"),
            wyniki_zdjec("v2d_augmentacja", 0, "test_noc"),
            nagranie,
            klasy_miar,
        )
        wynik["D6"] = {**noc["map50_95"], "klasy": noc, "werdykt": _werdykt(noc["map50_95"]["od"] <= 0)}
        podzial = zbiory_yolo.wczytaj_podzial("c_v2_grupowy")
        dzien = set(podzial.loc[podzial["oswietlenie"] == "dzien", "klatka"])
        c_d = [z for z in wyniki_zdjec("v2c_grupowy", 0, "test_grupowy_v2") if z["klatka"] in dzien]
        d_d = [z for z in wyniki_zdjec("v2d_augmentacja", 0, "test_grupowy_v2") if z["klatka"] in dzien]
        dz = bootstrap_par(c_d, d_d, nagranie, klasy_miar)
        wynik["D7"] = {**dz["map50_95"], "klasy": dz, "werdykt": _werdykt(dz["map50_95"]["do"] < 0)}
        k_c1, k_d1 = klucz("v2c_grupowy", 1, "test_noc"), klucz("v2d_augmentacja", 1, "test_noc")
        if k_c1 in oceny and k_d1 in oceny:
            r = oceny[k_d1]["map50_95"] - oceny[k_c1]["map50_95"]
            wynik["D8"] = {
                "v2c": oceny[k_c1]["map50_95"],
                "v2d": oceny[k_d1]["map50_95"],
                "roznica": r,
                "werdykt": _werdykt(r <= 0),
            }
        else:
            wynik["D8"] = {"werdykt": "nie policzono: brak modeli z ziarnem 1"}
    k_c, k_o = klucz("v2c_grupowy", 0, "test_grupowy_v2"), klucz("v4_onnx", 0, "test_grupowy_v2")
    if k_c in oceny and k_o in oceny:
        r = oceny[k_o]["map50_95"] - oceny[k_c]["map50_95"]
        wynik["D9"] = {
            "v2c": oceny[k_c]["map50_95"],
            "v4_onnx": oceny[k_o]["map50_95"],
            "roznica": r,
            "werdykt": _werdykt(abs(r) > PROG_D9),
        }
    wynik["oswietlenie"] = oceny_oswietlen(oceny)
    wynik["przedzialy_95"] = {
        k: bootstrap_par([], wyniki_zdjec(*_rozbierz(k)), nagranie, klasy_miar) for k in oceny if "walidacja" not in k
    }
    return wynik


def _rozbierz(k: str) -> tuple[str, int, str]:
    wersja, zbior_oceny = k.split("/")
    if "_ziarno_" in wersja:
        w, z = wersja.split("_ziarno_")
        return w, int(z), zbior_oceny
    return wersja, 0, zbior_oceny


def _l(x: float, miejsca: int = 3) -> str:
    return _liczba(x, miejsca)


def _przedzial(p: dict, miejsca: int = 3) -> str:
    return f"{_l(p['wartosc'], miejsca)} ({_l(p['od'], miejsca)} do {_l(p['do'], miejsca)})"


def tabela_wynikow(oceny: dict[str, dict], przedzialy: dict, zbiory: tuple[str, ...]) -> pd.DataFrame:
    wiersze = []
    for k, o in oceny.items():
        if o["zbior_oceny"] not in zbiory:
            continue
        p = przedzialy[k]
        wiersz = {
            "Wersja": f"{NAZWY_WERSJI[o['wersja']]} (`{o['wersja']}`{', ziarno 1' if o['ziarno'] else ''})",
            "Zbiór oceny": o["zbior_oceny"],
            "mAP50 (95%)": _przedzial(p["map50"]),
            "mAP50-95 (95%)": _przedzial(p["map50_95"]),
        }
        for kl in KLASY:
            d = o["klasy"].get(kl)
            wiersz[f"AP50 {kl}"] = _l(d["ap50"]) if d else "–"
        for kl in KLASY:
            d = o["klasy"].get(kl)
            wiersz[f"AP50-95 {kl}"] = _l(d["ap50_95"]) if d else "–"
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def tabela_oswietlen(oswietlenie: dict[str, dict]) -> pd.DataFrame:
    wiersze = []
    for k, po_osw in oswietlenie.items():
        wersja, ziarno, _ = _rozbierz(k)
        for osw, m in po_osw.items():
            wiersz = {
                "Wersja": f"{NAZWY_WERSJI[wersja]} (`{wersja}`{', ziarno 1' if ziarno else ''})",
                "Oświetlenie": osw,
                "Klatki": m["zdjecia"],
                "Nagrania": m["nagrania"],
                "mAP50": _l(m["map50"]),
                "mAP50-95": _l(m["map50_95"]),
            }
            for kl in KLASY:
                d = m["klasy"].get(kl)
                wiersz[f"AP50-95 {kl}"] = _l(d["ap50_95"]) if d else "–"
            wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def tabela_md_wynikow(oceny: dict, spr: dict) -> str:
    czesci = [
        "# Porównanie wersji detektora przy doku (Liczenie palet v2)",
        "",
        "Wygenerowane przez `api/api/ai/detektor_dok/evals/porownanie.py`. Raport: `docs/c4_detektor_v2.md`.",
        "W nawiasie przedział 95% z bootstrapu po nagraniach (2 000 losowań). Wersje porównujemy tylko w obrębie",
        "tego samego zbioru oceny.",
        "",
    ]
    for zbior in ("test_grupowy_v2", "test_grupowy_zespol", "test_losowy_v2", "test_noc"):
        czesci += [f"## {zbior}: {OPISY_ZBIOROW[zbior]}", ""]
        czesci += [tabela_md(tabela_wynikow(oceny, spr["przedzialy_95"], (zbior,))), ""]
    czesci += ["## test_grupowy_v2 według oświetlenia nagrania (te same wyniki zdjęć)", ""]
    czesci += [tabela_md(tabela_oswietlen(spr["oswietlenie"])), ""]
    czesci += [
        "## Sprawdziany",
        "",
        "```json",
        json.dumps(
            {k: v for k, v in spr.items() if k in ("D1", "D2", "D3", "D4")}
            | {
                "D5": {
                    k: v for k, v in spr["D5"].items() if k in ("udzial_klatek_testu_z_nagraniem_w_treningu", "werdykt")
                }
                | {"para_map50_95": spr["D5"]["para_v2b_minus_v2c"]["map50_95"]}
            }
            | {k: {m: v for m, v in spr[k].items() if m != "klasy"} for k in ("D6", "D7", "D8", "D9") if k in spr},
            ensure_ascii=False,
            indent=1,
            default=str,
        ),
        "```",
        "",
    ]
    return "\n".join(czesci)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena wersji detektora przy doku na zbiorach testowych.")
    parser.add_argument("--tylko-tabele", action="store_true", help="bez oceny: tabele z zapisanych wyników")
    parser.add_argument("--od-nowa", action="store_true", help="oceń wszystko od nowa, bez zapisanych ocen")
    args = parser.parse_args()
    zapisane = {}
    if SCIEZKA_WYNIKOW.exists() and not args.od_nowa:
        zapisane = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))["oceny"]
    if args.tylko_tabele:
        oceny = zapisane
    else:
        oceny = {}
        for wersja, ziarno, zbior_oceny in OCENY:
            k = klucz(wersja, ziarno, zbior_oceny)
            plik = KATALOG_OCENY / f"{k.replace('/', '__')}.pkl"
            if k in zapisane and plik.exists():
                oceny[k] = zapisane[k]
                continue
            if not MODELE_INNE.get(wersja, (sciezka_modelu(wersja, ziarno),))[0].exists():
                print(f"pomijam {k}: brak modelu")
                continue
            print(f"oceniam {k}")
            oceny[k] = ocen(wersja, ziarno, zbior_oceny)
    spr = sprawdziany(oceny)
    wyniki = {
        "oceny": oceny,
        "sprawdziany": spr,
        "zbiory_oceny": {k: {"zbior": z, "czesc": c, "opis": OPISY_ZBIOROW[k]} for k, (z, c) in ZBIORY_OCENY.items()},
        "losowania_bootstrap": LOSOWANIA,
        "ziarno_bootstrap": ZIARNO,
        "urzadzenie": URZADZENIE,
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    SCIEZKA_TABELI.write_text(tabela_md_wynikow(oceny, spr), encoding="utf-8")
    for nazwa in ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9"):
        if nazwa in spr:
            print(nazwa, spr[nazwa]["werdykt"])


if __name__ == "__main__":
    main()
