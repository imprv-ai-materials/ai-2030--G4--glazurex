"""Progi pewności i NMS detektora pod liczbę obiektów na klatkę (raport `docs/c4_detektor_v2d.md`).

Uruchomienie z katalogu głównego repozytorium, po uczeniu wersji i `zbiory_yolo` (z `test_noc`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_progi
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_progi --bez-testu   # tylko wybór na walidacji

Licznik przy doku potrzebuje liczby palet, kartonów, wózków i osób na klatce, a nie rankingu ramek, więc progi wybieram
pod błąd tej liczby, a nie pod mAP. Dla każdej wersji (`WERSJE`) i każdego trybu (NMS z progiem IoU 0,3-0,9 albo
głowica YOLO26 bez NMS, `nms=False`) liczę ramki raz z progiem pewności 0,01, a potem dla progów pewności 0,05-0,95
(co 0,05) liczę ramki każdej klasy na każdej klatce walidacji podziału grupowego (90 klatek, 18 nagrań, ramki v2).
Przy NMS odcięcie po NMS daje to samo co próg przed NMS, bo NMS usuwa ramkę tylko na rzecz ramki o wyższej pewności.

Wybór (tylko walidacja): dla każdego trybu próg każdej klasy z najmniejszym MAE liczby ramek tej klasy na klatce (przy
remisie środkowy z progów remisowych), potem tryb z najmniejszą sumą MAE czterech klas (przy remisie tryb domyślny
Ultralytics albo najbliższy mu IoU). Linie bazowe: ustawienia domyślne Ultralytics do przewidywania (pewność 0,25, NMS
z IoU 0,5) i stała (mediana liczby ramek klasy na klatce treningu).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem na teście:
- P1. Progi z walidacji zmniejszają błąd liczby obiektów na nagraniach, których model nie widział. Sprawdzian: suma MAE
  czterech klas na klatkę na teście grupowym (ramki v2), wybrane − domyślne, bootstrap parami po nagraniach (2 000,
  ziarno 2026). Próg obalenia: różnica ≥ 0.
- P2. To samo nocą. Sprawdzian: jak P1 na `test_noc`. Próg obalenia: różnica ≥ 0.
- P3. Wybór jest stabilny. Sprawdzian: 500 losowań nagrań walidacji ze zwracaniem, wybór od nowa w każdym. Próg
  obalenia: dla palety albo kartonu mniej niż 70% losowań daje próg pewności w odległości ≤ 0,1 od wybranego.
- P4. Detektor liczy lepiej niż stała. Sprawdzian: suma MAE z wybranymi progami wobec stałej, na teście grupowym i na
  `test_noc`. Próg obalenia: wybrane ≥ stała na którymkolwiek z nich.

Wybrane progi każdej wersji trafiają do `api/api/contexts_boundaries/doki_bc/zalozenia.yaml` (sekcja
`progi_detektora`, wyliczone z danych, niezatwierdzone). Wyniki: `wyniki_c4_progi.json` i `tabele_c4_progi.md` obok.
"""

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.detektor_dok import yolo_v2  # noqa: F401  (najpierw ustawienia Ultralytics w data_work)
from api.ai.detektor_dok import zbiory_yolo
from api.ai.detektor_dok.base import KLASY
from api.ai.detektor_dok.evals.c4_dane import _liczba, _werdykt, tabela_md
from api.ai.detektor_dok.yolo_v2 import PRZEPIS, URZADZENIE, YOLO, sciezka_modelu

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_progi.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_progi.md"
SCIEZKA_ZALOZEN = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"
WERSJE = ["v2c_grupowy", "v2d_augmentacja"]
TRYBY = [("nms", iou) for iou in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9)] + [("bez_nms", None)]
DOMYSLNE = {"tryb": "nms", "iou": 0.5, "pewnosc": 0.25}
PROGI = [round(float(p), 2) for p in np.arange(0.05, 0.951, 0.05)]
PEWNOSC_ZBIERANIA = 0.01
ZIARNO = 2026
LOSOWANIA_TESTU = 2000
LOSOWANIA_STABILNOSCI = 500
PROG_P3 = 0.70
ODLEGLOSC_P3 = 0.1
ZBIORY = {
    "walidacja": ("c_v2_grupowy", "walidacja"),
    "test_grupowy_v2": ("c_v2_grupowy", "test"),
    "test_noc": ("test_noc", "test"),
}


# --------------------------------------------------------------------------------------------------------------------
# Ramki prawdy i przewidywania
# --------------------------------------------------------------------------------------------------------------------


def klatki_zbioru(nazwa: str) -> pd.DataFrame:
    zbior, czesc = ZBIORY[nazwa]
    podzial = zbiory_yolo.wczytaj_podzial(zbior)
    return podzial[podzial["czesc"] == czesc].sort_values("klatka").reset_index(drop=True)


def liczby_prawdy(nazwa: str) -> pd.DataFrame:
    """Liczba ramek każdej klasy na każdej klatce zbioru (z plików YOLO zbioru)."""
    zbior, czesc = ZBIORY[nazwa]
    klatki = klatki_zbioru(nazwa)
    wiersze = []
    for k in klatki["klatka"]:
        tekst = (zbiory_yolo.KATALOG_ZBIOROW / zbior / "labels" / czesc / f"{k.removesuffix('.jpg')}.txt").read_text()
        klasy = [int(w.split()[0]) for w in tekst.splitlines() if w.strip()]
        wiersze.append({"klatka": k, **{kl: klasy.count(i) for i, kl in enumerate(KLASY)}})
    return pd.DataFrame(wiersze).set_index("klatka")


def przewidywania(wersja: str, nazwa: str, tryb: str, iou: float | None) -> pd.DataFrame:
    """Ramki modelu na klatkach zbioru z pewnością ≥ 0,01 (jeden przebieg na tryb): klatka, klasa, pewność."""
    zbior, czesc = ZBIORY[nazwa]
    sciezki = [str(zbiory_yolo.KATALOG_ZBIOROW / zbior / "images" / czesc / k) for k in klatki_zbioru(nazwa)["klatka"]]
    model = YOLO(str(sciezka_modelu(wersja)))  # nowy obiekt na tryb: głowicę (z NMS albo bez) wybiera się przy starcie
    ustawienia = {"nms": False} if tryb == "bez_nms" else {"iou": iou}
    wiersze = []
    for wynik in model.predict(
        sciezki,
        conf=PEWNOSC_ZBIERANIA,
        imgsz=PRZEPIS["imgsz"],
        max_det=300,
        device=URZADZENIE,
        verbose=False,
        stream=True,
        **ustawienia,
    ):
        klatka = Path(wynik.path).name
        for k, p in zip(wynik.boxes.cls.tolist(), wynik.boxes.conf.tolist()):
            wiersze.append((klatka, KLASY[int(k)], float(p)))
    return pd.DataFrame(wiersze, columns=["klatka", "klasa", "pewnosc"])


def liczby_przy_progach(przew: pd.DataFrame, klatki: pd.Index) -> dict[float, pd.DataFrame]:
    """Dla każdego progu pewności: liczba ramek klasy na klatce (klatki × klasy)."""
    wynik = {}
    for prog in PROGI:
        d = przew[przew["pewnosc"] >= prog]
        tab = d.groupby(["klatka", "klasa"]).size().unstack(fill_value=0)
        wynik[prog] = tab.reindex(index=klatki, columns=KLASY, fill_value=0)
    return wynik


def liczby_z_ustawieniami(przew: pd.DataFrame, klatki: pd.Index, progi: dict[str, float]) -> pd.DataFrame:
    tab = pd.DataFrame(0, index=klatki, columns=KLASY)
    for kl, prog in progi.items():
        d = przew[(przew["klasa"] == kl) & (przew["pewnosc"] >= prog)]
        tab[kl] = d.groupby("klatka").size().reindex(klatki, fill_value=0)
    return tab


# --------------------------------------------------------------------------------------------------------------------
# Wybór progów
# --------------------------------------------------------------------------------------------------------------------


def wybierz(
    liczby: dict[tuple[str, float | None], dict[float, pd.DataFrame]], prawda: pd.DataFrame, klatki: list[str]
) -> dict:
    """Wybór trybu i progów pewności klas na podanych klatkach (mogą się powtarzać, jak w bootstrapie)."""
    p = prawda.loc[klatki].to_numpy()
    najlepszy = None
    for i, (tryb, tab) in enumerate(liczby.items()):
        progi, suma = {}, 0.0
        for j, kl in enumerate(KLASY):
            bledy = np.array([np.abs(tab[prog].loc[klatki, kl].to_numpy() - p[:, j]).mean() for prog in PROGI])
            remis = np.flatnonzero(np.isclose(bledy, bledy.min()))
            progi[kl] = PROGI[int(remis[len(remis) // 2])]
            suma += float(bledy.min())
        odleglosc = 0.0 if tryb == ("nms", DOMYSLNE["iou"]) else (abs(tryb[1] - DOMYSLNE["iou"]) if tryb[1] else 1.0)
        kandydat = (round(suma, 9), odleglosc, i, tryb, progi)
        if najlepszy is None or kandydat[:3] < najlepszy[:3]:
            najlepszy = kandydat
    return {"tryb": najlepszy[3][0], "iou": najlepszy[3][1], "progi": najlepszy[4], "suma_mae": najlepszy[0]}


def mae(liczby: pd.DataFrame, prawda: pd.DataFrame) -> dict:
    roznica = (liczby - prawda.loc[liczby.index]).abs()
    return {"suma": float(roznica.sum(axis=1).mean()), **{kl: float(roznica[kl].mean()) for kl in KLASY}}


def bootstrap_roznicy(blad_a: pd.Series, blad_b: pd.Series, nagranie: dict[str, str]) -> dict:
    """Różnica średnich b − a (błąd na klatce), przedział 95% z losowania nagrań ze zwracaniem."""
    klatki = list(blad_a.index)
    nagrania = sorted({nagranie[k] for k in klatki})
    po_nagraniu = {n: [k for k in klatki if nagranie[k] == n] for n in nagrania}
    rng = np.random.default_rng(ZIARNO)
    roznice = []
    for _ in range(LOSOWANIA_TESTU):
        los = [k for i in rng.choice(len(nagrania), size=len(nagrania)) for k in po_nagraniu[nagrania[i]]]
        roznice.append(float(blad_b.loc[los].mean() - blad_a.loc[los].mean()))
    return {
        "wartosc": float(blad_b.mean() - blad_a.mean()),
        "od": float(np.percentile(roznice, 2.5)),
        "do": float(np.percentile(roznice, 97.5)),
        "nagrania": len(nagrania),
        "klatki": len(klatki),
    }


def stala_treningu() -> dict[str, float]:
    """Mediana liczby ramek klasy na klatce części treningowej (ramki v2)."""
    podzial = zbiory_yolo.wczytaj_podzial("c_v2_grupowy")
    wiersze = []
    for k in podzial.loc[podzial["czesc"] == "trening", "klatka"]:
        tekst = (zbiory_yolo.KATALOG_ZBIOROW / "c_v2_grupowy" / "labels" / "trening" / f"{k[:-4]}.txt").read_text()
        klasy = [int(w.split()[0]) for w in tekst.splitlines() if w.strip()]
        wiersze.append([klasy.count(i) for i in range(len(KLASY))])
    return dict(zip(KLASY, np.median(np.array(wiersze), axis=0).tolist()))


# --------------------------------------------------------------------------------------------------------------------
# Główny przebieg
# --------------------------------------------------------------------------------------------------------------------


def ocen_wersje(wersja: str, z_testem: bool) -> dict:
    prawda_val = liczby_prawdy("walidacja")
    klatki_val = prawda_val.index
    przew_val = {tryb: przewidywania(wersja, "walidacja", *tryb) for tryb in TRYBY}
    liczby_val = {tryb: liczby_przy_progach(p, klatki_val) for tryb, p in przew_val.items()}
    wybor = wybierz(liczby_val, prawda_val, list(klatki_val))

    # Tabela trybów na walidacji: najlepsza suma MAE w każdym trybie.
    tryby = []
    for tryb in TRYBY:
        w = wybierz({tryb: liczby_val[tryb]}, prawda_val, list(klatki_val))
        tryby.append({"tryb": tryb[0], "iou": tryb[1], "suma_mae": w["suma_mae"], "progi": w["progi"]})

    # P3: stabilność wyboru na losowaniach nagrań walidacji.
    nagranie_val = dict(zip(klatki_zbioru("walidacja")["klatka"], klatki_zbioru("walidacja")["nagranie"]))
    nagrania = sorted(set(nagranie_val.values()))
    po_nagraniu = {n: [k for k in klatki_val if nagranie_val[k] == n] for n in nagrania}
    rng = np.random.default_rng(ZIARNO)
    losowania = []
    for _ in range(LOSOWANIA_STABILNOSCI):
        los = [k for i in rng.choice(len(nagrania), size=len(nagrania)) for k in po_nagraniu[nagrania[i]]]
        losowania.append(wybierz(liczby_val, prawda_val, los))
    stabilnosc = {
        kl: float(np.mean([abs(w["progi"][kl] - wybor["progi"][kl]) <= ODLEGLOSC_P3 + 1e-9 for w in losowania]))
        for kl in KLASY
    }
    ten_sam_tryb = float(np.mean([(w["tryb"], w["iou"]) == (wybor["tryb"], wybor["iou"]) for w in losowania]))

    stala = stala_treningu()
    domyslne_progi = dict.fromkeys(KLASY, DOMYSLNE["pewnosc"])
    tryb_wyb = (wybor["tryb"], wybor["iou"])
    krzywe = {
        kl: [float((liczby_val[tryb_wyb][prog][kl] - prawda_val[kl]).abs().mean()) for prog in PROGI] for kl in KLASY
    }
    wynik = {
        "wersja": wersja,
        "wybor": wybor,
        "tryby_walidacji": tryby,
        "walidacja": {
            "wybrane": mae(liczby_z_ustawieniami(przew_val[tryb_wyb], klatki_val, wybor["progi"]), prawda_val),
            "domyslne": mae(liczby_z_ustawieniami(przew_val[("nms", 0.5)], klatki_val, domyslne_progi), prawda_val),
            "stala": mae(pd.DataFrame([stala] * len(klatki_val), index=klatki_val), prawda_val),
        },
        "P3": {
            "udzial_losowan_z_progiem_blisko": stabilnosc,
            "udzial_losowan_z_tym_samym_trybem": ten_sam_tryb,
            "werdykt": _werdykt(min(stabilnosc["paleta"], stabilnosc["karton"]) < PROG_P3),
        },
        "stala": stala,
        "krzywe_mae_walidacji": {"progi": PROGI, **krzywe},
    }
    if not z_testem:
        return wynik
    for nazwa, spr in (("test_grupowy_v2", "P1"), ("test_noc", "P2")):
        prawda = liczby_prawdy(nazwa)
        klatki = prawda.index
        przew_wyb = przewidywania(wersja, nazwa, *tryb_wyb)
        przew_dom = przewidywania(wersja, nazwa, "nms", DOMYSLNE["iou"])
        l_wyb = liczby_z_ustawieniami(przew_wyb, klatki, wybor["progi"])
        l_dom = liczby_z_ustawieniami(przew_dom, klatki, domyslne_progi)
        l_sta = pd.DataFrame([stala] * len(klatki), index=klatki)
        blad = {
            n: (l - prawda).abs().sum(axis=1) for n, l in (("wybrane", l_wyb), ("domyslne", l_dom), ("stala", l_sta))
        }
        opis = klatki_zbioru(nazwa)
        nagranie = dict(zip(opis["klatka"], opis["nagranie"]))
        roznica = bootstrap_roznicy(blad["domyslne"], blad["wybrane"], nagranie)
        wynik[nazwa] = {
            "wybrane": mae(l_wyb, prawda),
            "domyslne": mae(l_dom, prawda),
            "stala": mae(l_sta, prawda),
            "wybrane_minus_domyslne": roznica,
            "klatki_dokladnie": {
                "wybrane": int((blad["wybrane"] == 0).sum()),
                "domyslne": int((blad["domyslne"] == 0).sum()),
                "stala": int((blad["stala"] == 0).sum()),
            },
            "ramki_prawdy": {kl: int(prawda[kl].sum()) for kl in KLASY},
            "ramki_wybrane": {kl: int(l_wyb[kl].sum()) for kl in KLASY},
        }
        wynik[spr] = {**roznica, "werdykt": _werdykt(roznica["wartosc"] >= 0)}
    lepsze = all(wynik[n]["wybrane"]["suma"] < wynik[n]["stala"]["suma"] for n in ("test_grupowy_v2", "test_noc"))
    wynik["P4"] = {
        n: {"wybrane": wynik[n]["wybrane"]["suma"], "stala": wynik[n]["stala"]["suma"]}
        for n in ("test_grupowy_v2", "test_noc")
    } | {"werdykt": _werdykt(not lepsze)}
    return wynik


def zapisz_zalozenia(wyniki: dict[str, dict]) -> None:
    """Sekcja `progi_detektora` w `doki_bc/zalozenia.yaml` (wyliczona z danych, czeka na właściciela doków)."""
    naglowek = [
        "# Wartości od właścicieli kontekstu doki_bc (CLAUDE.md, zasada 2). Każda ma podane, kto ją dała i kiedy.",
        "# Tych wartości nie wymyślamy: gdy brakuje potrzebnej, pytamy właściciela (kierownik centrum",
        "# dystrybucyjnego), a w raporcie piszemy, że jej nie ma.",
        "#",
        "# Sekcja `progi_detektora` nie zawiera wartości od właściciela. Progi wyliczył z danych",
        "# api/api/ai/detektor_dok/evals/c4_progi.py (docs/c4_detektor_v2d.md) na walidacji podziału grupowego,",
        "# pod błąd liczby obiektów na klatkę (nie pod mAP). Skrypt nadpisuje tę sekcję przy każdym uruchomieniu;",
        "# czeka na decyzję właściciela doków. Kontekst doki_bc jeszcze ich nie używa, a",
        "# ai/detektor_dok/current.yaml zostaje `null`.",
        "",
    ]
    dane = {"progi_detektora": {}}
    for wersja, w in wyniki.items():
        wyb = w["wybor"]
        dane["progi_detektora"][wersja] = {
            "model": f"api/api/ai/detektor_dok/versions/{wersja}/artefakty/best.pt",
            "tryb": "NMS" if wyb["tryb"] == "nms" else "bez NMS (głowica jeden do jednego, nms=False)",
            "iou_nms": wyb["iou"],
            "prog_pewnosci": {kl: float(v) for kl, v in wyb["progi"].items()},
            "rozmiar_obrazu": PRZEPIS["imgsz"],
            "kryterium": "najmniejsza suma MAE liczby ramek klas na klatkę, walidacja podziału grupowego (90 klatek)",
            "mae_walidacji": round(w["walidacja"]["wybrane"]["suma"], 4),
            "mae_testu_grupowego": (
                round(w["test_grupowy_v2"]["wybrane"]["suma"], 4) if "test_grupowy_v2" in w else None
            ),
            "mae_test_noc": round(w["test_noc"]["wybrane"]["suma"], 4) if "test_noc" in w else None,
            "podal": f"wyliczone z danych {date.today().isoformat()} (c4_progi.py), nie przez właściciela",
            "data": date.today().isoformat(),
            "zatwierdzil": None,
            "stan": (
                f"Niezatwierdzone. Sprawdziany: P1 (lepiej niż domyślne 0,25 / NMS 0,5 na teście grupowym): "
                f"{w['P1']['werdykt']}; P2 (to samo na test_noc): {w['P2']['werdykt']}; P3 (stabilność wyboru na "
                f"walidacji): {w['P3']['werdykt']}; P4 (lepiej niż stała): {w['P4']['werdykt']}"
                " (docs/c4_detektor_v2d.md)"
            ),
        }
    # Inne sekcje (np. `licznik_v3` z c4_licznik_v3.py) i dalsze linie komentarza nagłówka zostają.
    if SCIEZKA_ZALOZEN.exists():
        tekst = SCIEZKA_ZALOZEN.read_text(encoding="utf-8")
        stary_naglowek = []
        for linia in tekst.splitlines():
            if not linia.startswith("#"):
                break
            stary_naglowek.append(linia)
        naglowek = naglowek[:-1] + stary_naglowek[len(naglowek) - 1 :] + [""]
        dane = {**(yaml.safe_load(tekst) or {}), **dane}
    SCIEZKA_ZALOZEN.write_text(
        "\n".join(naglowek) + yaml.safe_dump(dane, allow_unicode=True, sort_keys=False), encoding="utf-8"
    )


def tabele(wyniki: dict[str, dict]) -> str:
    czesci = ["# Tabele progów detektora (docs/c4_detektor_v2d.md)", "", "Wygenerowane przez `c4_progi.py`.", ""]
    for wersja, w in wyniki.items():
        czesci += [f"## {wersja}: tryby na walidacji (najlepsze progi w trybie)", ""]
        df = pd.DataFrame(
            [
                {
                    "Tryb": "bez NMS" if t["tryb"] == "bez_nms" else f"NMS, IoU {_liczba(t['iou'], 1)}",
                    "Suma MAE na klatkę": _liczba(t["suma_mae"], 3),
                    **{f"Próg {kl}": _liczba(t["progi"][kl], 2) for kl in KLASY},
                }
                for t in w["tryby_walidacji"]
            ]
        )
        czesci += [tabela_md(df), ""]
        wiersze = []
        for zbior in ("walidacja", "test_grupowy_v2", "test_noc"):
            if zbior not in w:
                continue
            for ust in ("wybrane", "domyslne", "stala"):
                m = w[zbior][ust]
                wiersze.append(
                    {
                        "Zbiór": zbior,
                        "Ustawienia": ust,
                        "Suma MAE": _liczba(m["suma"], 3),
                        **{f"MAE {kl}": _liczba(m[kl], 3) for kl in KLASY},
                    }
                )
        czesci += [f"## {wersja}: błąd liczby obiektów na klatkę", "", tabela_md(pd.DataFrame(wiersze)), ""]
    return "\n".join(czesci)


def main() -> None:
    parser = argparse.ArgumentParser(description="Progi pewności i NMS detektora pod liczbę obiektów na klatkę.")
    parser.add_argument("--bez-testu", action="store_true", help="tylko wybór na walidacji, bez testu i zapisu")
    parser.add_argument("--wersja", action="append", choices=WERSJE)
    parser.add_argument("--tylko-zalozenia", action="store_true", help="zalozenia.yaml i tabele z zapisanych wyników")
    args = parser.parse_args()
    if args.tylko_zalozenia:
        wyniki = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))
        SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
        zapisz_zalozenia(wyniki)
        return
    wyniki = {w: ocen_wersje(w, not args.bez_testu) for w in (args.wersja or WERSJE)}
    print(
        json.dumps({w: {"wybor": r["wybor"], "P3": r["P3"]} for w, r in wyniki.items()}, ensure_ascii=False, indent=1)
    )
    if args.bez_testu:
        return
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
    zapisz_zalozenia(wyniki)
    for w, r in wyniki.items():
        print(w, {s: r[s]["werdykt"] for s in ("P1", "P2", "P3", "P4")})


if __name__ == "__main__":
    main()
