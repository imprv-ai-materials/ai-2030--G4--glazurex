"""Naiwne liczniki palet i kartonów z detektora v2c na 40 klipach walidacyjnych (raport `docs/c4_liczenie.md`).

Uruchomienie z katalogu głównego repozytorium (po uczeniu `versions/v2c_grupowy`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_liczenie
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_liczenie --klipy 1   # próba na jednym klipie

Detektor widzi obiekty na klatce, a kierownik doków pyta, ile palet i kartonów przejechało przez bramę. Zanim
zbudujemy licznik przejazdów (śledzenie i linia licząca), sprawdzam, ile dają trzy liczniki bez śledzenia, policzone
z ramek detektora na każdej klatce klipu:

- suma: liczba ramek klasy zsumowana po wszystkich klatkach klipu,
- maksimum: największa liczba ramek klasy na jednej klatce,
- średnia: średnia liczba ramek klasy na klatkę (klatki bez ramek liczą się jako 0).

Prawda to liczby palet i kartonów policzone ręcznie z nagrań (`data/wideo/klipy_walidacja_gt.parquet`, 40 klipów
KL-001 do KL-040). Klipy `KL-` to inne nagrania niż klatki `KA-`, na których uczono detektor, więc detektor tych klipów
nie widział. Prawdy testowej (`klipy_test_gt.parquet`) skrypt nie otwiera.

Detektor: `versions/v2c_grupowy/artefakty/best.pt` w dwóch ustawieniach, oba policzone na tych samych klatkach:
- `domyslne`: ustawienia przewidywania Ultralytics i kontraktu `base.Detektor.wykryj` (pewność 0,25, NMS z IoU 0,5),
- `progi_zalozen`: progi z `contexts_boundaries/doki_bc/zalozenia.yaml` (`progi_detektora.v2c_grupowy`, wyliczone
  z danych w `c4_progi.py`, niezatwierdzone).
Klip ma 640 × 360 px (klatki do anotacji 1280 × 720), a detektor i tak skaluje obraz do 640 px, więc klatkę klipu
podaję bez zmian. Ramki z pewnością ≥ 0,05 zapisuję raz na ustawienie NMS w `data_work/liczenie/` (wznawialnie); próg
klasy nakładam potem (po NMS daje to samo co przed NMS, bo NMS usuwa ramkę tylko na rzecz ramki o wyższej pewności).

Błędy na klip: bezwzględny |licznik − prawda| i względny |licznik − prawda| / prawda (tylko klipy z prawdą > 0; klipy
z zerową prawdą wypisuję osobno). W tabeli: średni błąd bezwzględny (MAE), średni błąd względny (MAPE) i średni błąd
ze znakiem (czy licznik zawyża, czy zaniża). Linie bazowe na tych samych klipach: liczba z dokumentu WMS
(`palety_wg_dokumentu`, `kartony_wg_dokumentu`), liczba wpisana przez magazyniera (`*_wpisane`) i stała bez nagrania
(mediana prawdy pozostałych 39 klipów).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem:
- L1. Naiwny licznik niesie informację o liczbie obiektów. Sprawdzian: dla każdego licznika i klasy MAE licznika wobec
  MAE stałej bez nagrania; przedział 95% różnicy z bootstrapu po klipach (2 000 losowań, ziarno 2026). Próg obalenia:
  MAE licznika ≥ MAE stałej.
- L2. Naiwny licznik wystarcza w sporze z przewoźnikiem, czyli myli się nie bardziej niż dokument WMS. Sprawdzian: MAE
  licznika wobec MAE dokumentu WMS na tych samych klipach. Próg obalenia: MAE licznika > MAE dokumentu.
- L3. Błąd sumy to tylko skala (każdy obiekt jest w kadrze przez podobną liczbę klatek), więc suma podzielona przez
  stałą liczy dobrze. Sprawdzian: suma / k, gdzie k to mediana ilorazu suma / prawda z pozostałych 39 klipów (z prawdą
  > 0), czyli bez strojenia na ocenianym klipie. Próg obalenia: MAE skalowanej sumy > MAE dokumentu WMS.
- L4. Werdykty L1-L3 nie zależą od ustawień detektora. Sprawdzian: te same werdykty przy `progi_zalozen`. Próg obalenia:
  którykolwiek werdykt L1-L3 jest inny niż przy `domyslne`.

Wyniki: `wyniki_c4_liczenie.json` i `tabele_c4_liczenie.md` obok; ramki: `data_work/liczenie/v2c_grupowy/`.
"""

import argparse
import json
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok.evals.c4_dane import _liczba, _werdykt, tabela_md
from api.ai.detektor_dok.yolo_v2 import PRZEPIS, URZADZENIE, YOLO, sciezka_modelu

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_liczenie.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_liczenie.md"
SCIEZKA_ZALOZEN = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"
KATALOG_RAMEK = KATALOG_GLOWNY / "data_work" / "liczenie"
WERSJA = "v2c_grupowy"
PRAWDA = "data/wideo/klipy_walidacja_gt.parquet"
METADANE = "data/wideo/klipy_metadane.parquet"
KLASY_LICZONE = ["paleta", "karton"]
KOLUMNA_PRAWDY = {"paleta": "palety_gt", "karton": "kartony_gt"}
KOLUMNA_DOKUMENTU = {"paleta": "palety_wg_dokumentu", "karton": "kartony_wg_dokumentu"}
KOLUMNA_WPISANA = {"paleta": "palety_wpisane", "karton": "kartony_wpisane"}
LICZNIKI = ["suma", "maksimum", "srednia"]
NAZWY_LICZNIKOW = {
    "suma": "suma ze wszystkich klatek",
    "maksimum": "maksimum na jednej klatce",
    "srednia": "średnia na klatkę",
    "suma_skalowana": "suma / k (L3)",
    "dokument": "dokument WMS",
    "wpisane": "wpisane przez magazyniera",
    "stala": "stała bez nagrania (mediana 39 klipów)",
}
PEWNOSC_ZBIERANIA = 0.05
PARTIA = 32
ZIARNO = 2026
LOSOWANIA = 2000


# --------------------------------------------------------------------------------------------------------------------
# Ustawienia detektora i ramki na klatkach klipów
# --------------------------------------------------------------------------------------------------------------------


def ustawienia() -> dict[str, dict]:
    """Dwa ustawienia detektora: domyślne Ultralytics i niezatwierdzone progi z `doki_bc/zalozenia.yaml`."""
    progi = yaml.safe_load(SCIEZKA_ZALOZEN.read_text(encoding="utf-8"))["progi_detektora"][WERSJA]
    if progi["tryb"] != "NMS":
        raise ValueError(f"Obsługuję tylko tryb NMS, a w zalozenia.yaml jest {progi['tryb']}")
    return {
        "domyslne": {"iou": 0.5, "progi": {kl: 0.25 for kl in KLASY_LICZONE}, "zrodlo": "Ultralytics 8.4, predict"},
        "progi_zalozen": {
            "iou": float(progi["iou_nms"]),
            "progi": {kl: float(progi["prog_pewnosci"][kl]) for kl in KLASY_LICZONE},
            "zrodlo": f"doki_bc/zalozenia.yaml, progi_detektora.{WERSJA} (podal: {progi['podal']}; "
            f"zatwierdzil: {progi['zatwierdzil']})",
        },
    }


def klipy_walidacji() -> pd.DataFrame:
    """Prawda 40 klipów walidacyjnych z metadanymi klipu (typ, oświetlenie, klatki, liczby z WMS)."""
    prawda = wideo.wczytaj_parquet(PRAWDA)
    metadane = wideo.wczytaj_parquet(METADANE)
    klipy = prawda.merge(metadane, on="id_klipu", how="left", validate="one_to_one")
    if klipy["typ"].isna().any():
        raise ValueError("Klip z prawdą bez metadanych")
    return klipy.sort_values("id_klipu").reset_index(drop=True)


def _katalog_ramek(iou: float) -> Path:
    return KATALOG_RAMEK / WERSJA / f"nms_iou_{iou:.2f}"


def ramki_klipu(model, id_klipu: str, iou: float) -> tuple[pd.DataFrame, dict]:
    """Ramki palet i kartonów (pewność ≥ 0,05) na każdej klatce klipu; zapisane raz, potem czytane z data_work."""
    katalog = _katalog_ramek(iou)
    plik_ramek, plik_opisu = katalog / f"{id_klipu}.parquet", katalog / f"{id_klipu}.json"
    if plik_ramek.exists() and plik_opisu.exists():
        return pd.read_parquet(plik_ramek), json.loads(plik_opisu.read_text(encoding="utf-8"))
    katalog.mkdir(parents=True, exist_ok=True)
    wiersze, klatek, start = [], 0, time.perf_counter()

    def przewiduj(numery: list[int], obrazy: list[np.ndarray]) -> None:
        wyniki = model.predict(
            # Ultralytics przyjmuje tablice numpy w kolejności kanałów BGR (jak w `DetektorYolo.wykryj`).
            [np.ascontiguousarray(o[..., ::-1]) for o in obrazy],
            conf=PEWNOSC_ZBIERANIA,
            iou=iou,
            imgsz=PRZEPIS["imgsz"],
            max_det=300,
            device=URZADZENIE,
            verbose=False,
        )
        for nr, wynik in zip(numery, wyniki):
            b = wynik.boxes
            for k, p, xyxy in zip(b.cls.tolist(), b.conf.tolist(), b.xyxy.tolist()):
                klasa = model.names[int(k)]
                if klasa in KLASY_LICZONE:
                    wiersze.append((nr, klasa, float(p), *(float(v) for v in xyxy)))

    numery, obrazy = [], []
    for nr, obraz in wideo.klatki_klipu(f"data/wideo/klipy/{id_klipu}.mp4"):
        numery.append(nr)
        obrazy.append(obraz)
        klatek += 1
        if len(obrazy) == PARTIA:
            przewiduj(numery, obrazy)
            numery, obrazy = [], []
    if obrazy:
        przewiduj(numery, obrazy)
    ramki = pd.DataFrame(wiersze, columns=["nr_klatki", "klasa", "pewnosc", "x0", "y0", "x1", "y1"])
    opis = {
        "id_klipu": id_klipu,
        "klatek": klatek,
        "wymiary": list(obraz.shape[:2]) if klatek else None,
        "sekundy": round(time.perf_counter() - start, 1),
        "iou_nms": iou,
        "pewnosc_zbierania": PEWNOSC_ZBIERANIA,
        "urzadzenie": URZADZENIE,
    }
    ramki.to_parquet(plik_ramek, index=False)
    plik_opisu.write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return ramki, opis


def liczniki_klipu(ramki: pd.DataFrame, klatek: int, progi: dict[str, float]) -> dict[str, float]:
    """Trzy naiwne liczniki każdej klasy z ramek klipu po progu pewności klasy."""
    wynik = {}
    for kl in KLASY_LICZONE:
        d = ramki[(ramki["klasa"] == kl) & (ramki["pewnosc"] >= progi[kl])]
        na_klatce = d.groupby("nr_klatki").size().reindex(range(klatek), fill_value=0)
        wynik[f"{kl}_suma"] = float(na_klatce.sum())
        wynik[f"{kl}_maksimum"] = float(na_klatce.max()) if klatek else 0.0
        wynik[f"{kl}_srednia"] = float(na_klatce.mean()) if klatek else 0.0
        wynik[f"{kl}_klatki_z_ramka"] = float((na_klatce > 0).mean()) if klatek else 0.0
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Błędy, linie bazowe i sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def stala_bez_klipu(prawda: pd.Series) -> pd.Series:
    """Dla każdego klipu mediana prawdy pozostałych klipów (stała, która nie widzi ocenianego klipu)."""
    return pd.Series([float(prawda.drop(i).median()) for i in prawda.index], index=prawda.index)


def suma_skalowana(suma: pd.Series, prawda: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Suma / k, k = mediana ilorazu suma / prawda pozostałych klipów z prawdą > 0 (L3); zwraca też k klipu."""
    iloraz = (suma / prawda).where(prawda > 0)
    k = pd.Series([float(iloraz.drop(i).dropna().median()) for i in suma.index], index=suma.index)
    return suma / k, k


def bledy(licznik: pd.Series, prawda: pd.Series) -> dict:
    roznica = licznik - prawda
    dodatnia = prawda > 0
    wzgledny = (roznica.abs() / prawda)[dodatnia]
    return {
        "mae": float(roznica.abs().mean()),
        "mape": float(wzgledny.mean()),
        "mediana_bledu_wzglednego": float(wzgledny.median()),
        "sredni_blad_ze_znakiem": float(roznica.mean()),
        "klipy": int(len(prawda)),
        "klipy_mape": int(dodatnia.sum()),
    }


def bootstrap_mae(a: pd.Series, b: pd.Series, prawda: pd.Series) -> dict:
    """Różnica MAE a − b z przedziałem 95% z losowania klipów ze zwracaniem."""
    ea, eb = (a - prawda).abs().to_numpy(), (b - prawda).abs().to_numpy()
    rng = np.random.default_rng(ZIARNO)
    los = rng.integers(0, len(ea), size=(LOSOWANIA, len(ea)))
    roznice = ea[los].mean(axis=1) - eb[los].mean(axis=1)
    return {
        "wartosc": float(ea.mean() - eb.mean()),
        "od": float(np.percentile(roznice, 2.5)),
        "do": float(np.percentile(roznice, 97.5)),
    }


def ocen_ustawienie(klipy: pd.DataFrame, liczniki: pd.DataFrame) -> dict:
    """Błędy liczników i linii bazowych oraz sprawdziany L1-L3 dla jednego ustawienia detektora."""
    wynik = {"bledy": {}, "L1": {}, "L2": {}, "L3": {}, "skala": {}}
    for kl in KLASY_LICZONE:
        prawda = klipy[KOLUMNA_PRAWDY[kl]].astype(float)
        stala = stala_bez_klipu(prawda)
        dokument = klipy[KOLUMNA_DOKUMENTU[kl]].astype(float)
        skalowana, k = suma_skalowana(liczniki[f"{kl}_suma"], prawda)
        serie = {
            **{licznik: liczniki[f"{kl}_{licznik}"] for licznik in LICZNIKI},
            "suma_skalowana": skalowana,
            "dokument": dokument,
            "wpisane": klipy[KOLUMNA_WPISANA[kl]].astype(float),
            "stala": stala,
        }
        wynik["bledy"][kl] = {nazwa: bledy(s, prawda) for nazwa, s in serie.items()}
        mae_stalej = wynik["bledy"][kl]["stala"]["mae"]
        mae_dokumentu = wynik["bledy"][kl]["dokument"]["mae"]
        wynik["L1"][kl] = {
            licznik: {
                "roznica_mae": bootstrap_mae(serie[licznik], stala, prawda),
                "obalil": wynik["bledy"][kl][licznik]["mae"] >= mae_stalej,
            }
            for licznik in LICZNIKI
        }
        wynik["L2"][kl] = {
            licznik: {
                "roznica_mae": bootstrap_mae(serie[licznik], dokument, prawda),
                "obalil": wynik["bledy"][kl][licznik]["mae"] > mae_dokumentu,
            }
            for licznik in LICZNIKI
        }
        wynik["L3"][kl] = {
            "roznica_mae": bootstrap_mae(skalowana, dokument, prawda),
            "obalil": wynik["bledy"][kl]["suma_skalowana"]["mae"] > mae_dokumentu,
        }
        iloraz = (liczniki[f"{kl}_suma"] / prawda).where(prawda > 0)
        wynik["skala"][kl] = {
            "k_min": float(k.min()),
            "k_max": float(k.max()),
            "iloraz_mediana": float(iloraz.median()),
            "iloraz_p10": float(iloraz.quantile(0.1)),
            "iloraz_p90": float(iloraz.quantile(0.9)),
            "iloraz_min": float(iloraz.min()),
            "iloraz_max": float(iloraz.max()),
            "iloraz_wg_typu": {t: float(v) for t, v in iloraz.groupby(klipy["typ"]).median().items()},
            "iloraz_wg_oswietlenia": {t: float(v) for t, v in iloraz.groupby(klipy["oswietlenie"]).median().items()},
            "korelacja_spearmana_suma_prawda": float(liczniki[f"{kl}_suma"].corr(prawda, method="spearman")),
        }
    return wynik


def werdykty(ocena: dict) -> dict[str, bool]:
    w = {}
    for kl in KLASY_LICZONE:
        for test in ("L1", "L2"):
            for licznik in LICZNIKI:
                w[f"{test}_{kl}_{licznik}"] = ocena[test][kl][licznik]["obalil"]
        w[f"L3_{kl}"] = ocena["L3"][kl]["obalil"]
    return w


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _l(x, miejsca: int = 2) -> str:
    return _liczba(x, miejsca)


def _p(x) -> str:
    return _liczba(100 * x, 1) + "%"


def _przedzial(r: dict, miejsca: int = 2) -> str:
    return f"{_l(r['wartosc'], miejsca)} (od {_l(r['od'], miejsca)} do {_l(r['do'], miejsca)})"


def tabele(wyniki: dict, klipy: pd.DataFrame, liczniki: dict[str, pd.DataFrame]) -> str:
    czesci = ["# Tabele do docs/c4_liczenie.md (generuje c4_liczenie.py)\n"]
    ust = wyniki["ustawienia"]
    czesci.append("## Ustawienia detektora\n")
    czesci.append(
        tabela_md(
            pd.DataFrame(
                [
                    {
                        "Ustawienie": n,
                        "NMS IoU": _l(u["iou"]),
                        "Próg pewności palety": _l(u["progi"]["paleta"]),
                        "Próg pewności kartonu": _l(u["progi"]["karton"]),
                        "Źródło": u["zrodlo"],
                    }
                    for n, u in ust.items()
                ]
            )
        )
    )
    czesci.append("\n## Klipy\n")
    czesci.append(
        tabela_md(
            pd.DataFrame(
                [
                    {"Wielkość": "klipy z prawdą", "Wartość": _liczba(len(klipy))},
                    {"Wielkość": "klatki razem", "Wartość": _liczba(wyniki["klatki_razem"])},
                    {"Wielkość": "palety razem (prawda)", "Wartość": _liczba(int(klipy["palety_gt"].sum()))},
                    {"Wielkość": "kartony razem (prawda)", "Wartość": _liczba(int(klipy["kartony_gt"].sum()))},
                    {
                        "Wielkość": "klipy z 0 kartonów (poza MAPE kartonów)",
                        "Wartość": _liczba(wyniki["zero_kartonow"]),
                    },
                    {"Wielkość": "PZ / WZ", "Wartość": " / ".join(_liczba(v) for v in wyniki["typy"].values())},
                    {
                        "Wielkość": "oświetlenie",
                        "Wartość": ", ".join(f"{k} {_liczba(v)}" for k, v in wyniki["oswietlenie"].items()),
                    },
                ]
            )
        )
    )
    for nazwa_ust, ocena in wyniki["oceny"].items():
        czesci.append(f"\n## Błędy liczników: {nazwa_ust}\n")
        wiersze = []
        for kl in KLASY_LICZONE:
            for nazwa, b in ocena["bledy"][kl].items():
                wiersze.append(
                    {
                        "Klasa": kl,
                        "Licznik": NAZWY_LICZNIKOW[nazwa],
                        "MAE (szt.)": _l(b["mae"]),
                        "MAPE": _p(b["mape"]),
                        "Mediana błędu względnego": _p(b["mediana_bledu_wzglednego"]),
                        "Średni błąd ze znakiem (szt.)": _l(b["sredni_blad_ze_znakiem"]),
                        "Klipy (w MAPE)": f"{b['klipy']} ({b['klipy_mape']})",
                    }
                )
        czesci.append(tabela_md(pd.DataFrame(wiersze)))
        czesci.append(f"\n## Skala sumy (klatki na jeden obiekt): {nazwa_ust}\n")
        czesci.append(
            tabela_md(
                pd.DataFrame(
                    [
                        {
                            "Klasa": kl,
                            "Suma / prawda: mediana": _l(s["iloraz_mediana"], 1),
                            "10. i 90. percentyl": f"{_l(s['iloraz_p10'], 1)} - {_l(s['iloraz_p90'], 1)}",
                            "min - max": f"{_l(s['iloraz_min'], 1)} - {_l(s['iloraz_max'], 1)}",
                            "PZ / WZ (mediana)": " / ".join(_l(s["iloraz_wg_typu"][t], 1) for t in ("PZ", "WZ")),
                            "Wg oświetlenia (mediana)": ", ".join(
                                f"{t} {_l(v, 1)}" for t, v in s["iloraz_wg_oswietlenia"].items()
                            ),
                            "k w L3 (min - max)": f"{_l(s['k_min'], 1)} - {_l(s['k_max'], 1)}",
                            "Spearman suma ~ prawda": _l(s["korelacja_spearmana_suma_prawda"]),
                        }
                        for kl, s in ocena["skala"].items()
                    ]
                )
            )
        )
        czesci.append(f"\n## Sprawdziany L1-L3: {nazwa_ust}\n")
        wiersze = []
        for kl in KLASY_LICZONE:
            for licznik in LICZNIKI:
                r = ocena["L1"][kl][licznik]
                wiersze.append(
                    {
                        "Sprawdzian": "L1",
                        "Klasa": kl,
                        "Licznik": NAZWY_LICZNIKOW[licznik],
                        "Porównanie": "MAE licznika − MAE stałej",
                        "Różnica (95%)": _przedzial(r["roznica_mae"]),
                        "Próg obalenia": "różnica ≥ 0",
                        "Werdykt": _werdykt(r["obalil"]),
                    }
                )
            for licznik in LICZNIKI:
                r = ocena["L2"][kl][licznik]
                wiersze.append(
                    {
                        "Sprawdzian": "L2",
                        "Klasa": kl,
                        "Licznik": NAZWY_LICZNIKOW[licznik],
                        "Porównanie": "MAE licznika − MAE dokumentu WMS",
                        "Różnica (95%)": _przedzial(r["roznica_mae"]),
                        "Próg obalenia": "różnica > 0",
                        "Werdykt": _werdykt(r["obalil"]),
                    }
                )
            r = ocena["L3"][kl]
            wiersze.append(
                {
                    "Sprawdzian": "L3",
                    "Klasa": kl,
                    "Licznik": NAZWY_LICZNIKOW["suma_skalowana"],
                    "Porównanie": "MAE sumy / k − MAE dokumentu WMS",
                    "Różnica (95%)": _przedzial(r["roznica_mae"]),
                    "Próg obalenia": "różnica > 0",
                    "Werdykt": _werdykt(r["obalil"]),
                }
            )
        czesci.append(tabela_md(pd.DataFrame(wiersze)))
    czesci.append("\n## L4: te same werdykty przy obu ustawieniach\n")
    l4 = wyniki["L4"]
    czesci.append(
        tabela_md(
            pd.DataFrame(
                [
                    {
                        "Werdykty L1-L3": _liczba(l4["werdyktow"]),
                        "Inne przy progi_zalozen": ", ".join(l4["rozne"]) or "żaden",
                        "Próg obalenia": "którykolwiek inny",
                        "Werdykt": _werdykt(l4["obalil"]),
                    }
                ]
            )
        )
    )
    d = liczniki["domyslne"]
    skal_p, _ = suma_skalowana(d["paleta_suma"], klipy["palety_gt"].astype(float))
    skal_k, _ = suma_skalowana(d["karton_suma"], klipy["kartony_gt"].astype(float))
    rozne_wms = (
        (klipy["palety_wg_dokumentu"] != klipy["palety_gt"])
        | (klipy["palety_wpisane"] != klipy["palety_gt"])
        | (klipy["kartony_wg_dokumentu"] != klipy["kartony_gt"])
        | (klipy["kartony_wpisane"] != klipy["kartony_gt"])
    )
    czesci.append(
        "\n## Klipy, w których dokument WMS albo wpis magazyniera różni się od prawdy (ustawienie domyslne)\n"
    )
    czesci.append(
        tabela_md(
            pd.DataFrame(
                {
                    "Klip": klipy.loc[rozne_wms, "id_klipu"],
                    "Typ": klipy.loc[rozne_wms, "typ"],
                    "Palety: prawda": [_liczba(v) for v in klipy.loc[rozne_wms, "palety_gt"]],
                    "dokument": [_liczba(v) for v in klipy.loc[rozne_wms, "palety_wg_dokumentu"]],
                    "wpisane": [_liczba(v) for v in klipy.loc[rozne_wms, "palety_wpisane"]],
                    "maks.": [_liczba(v) for v in d.loc[rozne_wms, "paleta_maksimum"]],
                    "suma / k": [_l(v, 1) for v in skal_p[rozne_wms]],
                    "Kartony: prawda": [_liczba(v) for v in klipy.loc[rozne_wms, "kartony_gt"]],
                    "dokument ": [_liczba(v) for v in klipy.loc[rozne_wms, "kartony_wg_dokumentu"]],
                    "wpisane ": [_liczba(v) for v in klipy.loc[rozne_wms, "kartony_wpisane"]],
                    "maks. ": [_liczba(v) for v in d.loc[rozne_wms, "karton_maksimum"]],
                    "suma / k ": [_l(v, 1) for v in skal_k[rozne_wms]],
                }
            )
        )
    )
    czesci.append("\n## Klipy po kolei (ustawienie domyslne)\n")
    czesci.append(
        tabela_md(
            pd.DataFrame(
                {
                    "Klip": klipy["id_klipu"],
                    "Typ": klipy["typ"],
                    "Oświetlenie": klipy["oswietlenie"],
                    "Klatki": [_liczba(v) for v in d["klatki"]],
                    "Palety: prawda": [_liczba(v) for v in klipy["palety_gt"]],
                    "suma": [_liczba(v) for v in d["paleta_suma"]],
                    "maks.": [_liczba(v) for v in d["paleta_maksimum"]],
                    "średnia": [_l(v) for v in d["paleta_srednia"]],
                    "suma / k": [_l(v, 1) for v in skal_p],
                    "dokument": [_liczba(v) for v in klipy["palety_wg_dokumentu"]],
                    "Kartony: prawda": [_liczba(v) for v in klipy["kartony_gt"]],
                    "suma ": [_liczba(v) for v in d["karton_suma"]],
                    "maks. ": [_liczba(v) for v in d["karton_maksimum"]],
                    "średnia ": [_l(v) for v in d["karton_srednia"]],
                    "suma / k ": [_l(v, 1) for v in skal_k],
                    "dokument ": [_liczba(v) for v in klipy["kartony_wg_dokumentu"]],
                }
            )
        )
    )
    return "\n".join(czesci) + "\n"


# --------------------------------------------------------------------------------------------------------------------
# Główny przebieg
# --------------------------------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--klipy", type=int, default=None, help="próba: tylko pierwsze N klipów, bez zapisu wyników")
    args = parser.parse_args()

    klipy = klipy_walidacji()
    if args.klipy:
        klipy = klipy.head(args.klipy).copy()
    ust = ustawienia()
    opisy, liczniki = {}, {}
    for nazwa_ust, u in ust.items():
        model = YOLO(str(sciezka_modelu(WERSJA)))
        wiersze = []
        for id_klipu in klipy["id_klipu"]:
            ramki, opis = ramki_klipu(model, id_klipu, u["iou"])
            opisy[(nazwa_ust, id_klipu)] = opis
            wiersze.append({"klatki": opis["klatek"], **liczniki_klipu(ramki, opis["klatek"], u["progi"])})
            print(f"{nazwa_ust} {id_klipu}: {opis['klatek']} klatek, {opis['sekundy']} s", flush=True)
        liczniki[nazwa_ust] = pd.DataFrame(wiersze, index=klipy.index)
    if args.klipy:
        print(pd.concat({n: licznik for n, licznik in liczniki.items()}, axis=1).to_string())
        return

    klatki = liczniki["domyslne"]["klatki"]
    if not (klatki.to_numpy() == klipy["klatek"].to_numpy()).all():
        rozne = klipy.loc[klatki.to_numpy() != klipy["klatek"].to_numpy(), "id_klipu"].tolist()
        print(f"Uwaga: liczba odczytanych klatek różni się od metadanych w klipach {rozne}")
    oceny = {n: ocen_ustawienie(klipy, licznik) for n, licznik in liczniki.items()}
    w_dom, w_progi = werdykty(oceny["domyslne"]), werdykty(oceny["progi_zalozen"])
    rozne = [k for k in w_dom if w_dom[k] != w_progi[k]]
    wyniki = {
        "data": date.today().isoformat(),
        "wersja_detektora": WERSJA,
        "model": str(sciezka_modelu(WERSJA).relative_to(KATALOG_GLOWNY)),
        "prawda": PRAWDA,
        "ustawienia": ust,
        "klipy": int(len(klipy)),
        "klatki_razem": int(klatki.sum()),
        "klatki_zgodne_z_metadanymi": bool((klatki.to_numpy() == klipy["klatek"].to_numpy()).all()),
        "zero_kartonow": int((klipy["kartony_gt"] == 0).sum()),
        "typy": {t: int(n) for t, n in klipy["typ"].value_counts().sort_index().items()},
        "oswietlenie": {t: int(n) for t, n in klipy["oswietlenie"].value_counts().items()},
        "sekundy_detekcji": {n: round(sum(o["sekundy"] for (u, _), o in opisy.items() if u == n), 1) for n in ust},
        "oceny": oceny,
        "L4": {"werdyktow": len(w_dom), "rozne": rozne, "obalil": bool(rozne)},
        "klipy_szczegoly": {
            n: pd.concat([klipy[["id_klipu", "palety_gt", "kartony_gt"]], licznik], axis=1).to_dict(orient="records")
            for n, licznik in liczniki.items()
        },
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki, klipy, liczniki), encoding="utf-8")
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
