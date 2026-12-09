"""C3: Wady płytek v2 (`v2_augmentacja`) na walidacji, na liniach test_A i test_B, wobec v1 (docs/c3_v2_augmentacja.md).

Uruchomienie z katalogu głównego repozytorium, gdy v2 jest wytrenowana (`versions/v2_augmentacja/trening.py`, do A5
także `--ziarno 1`) i oceniona na test_A i test_B przez `porownanie.py --zbior … --wersja v2_augmentacja`:

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_v2_augmentacja

Część walidacyjna liczy przewidywania v2 (i v1 do porównania) na wspólnej walidacji (330 zdjęć,
`evals/podzial_walidacji.json`) na CPU. Część testowa nie otwiera zdjęć testowych: czyta przewidywania zapisane przez
`porownanie.py` przy jedynej ocenie każdej wersji na każdym zbiorze (`predykcje/<wersja>_<zbiór>.csv`). Bez tych plików
część testowa jest pomijana („nie policzono”).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-09 przed uczeniem v2, czyli przed jakimkolwiek
wynikiem v2. Znałem wyniki v1 na walidacji, test_A i test_B (docs/c3_v1_transfer.md, docs/c3_test_a.md,
docs/c3_skrot.md). „Wada” to każda z pięciu klas wad, czyli pytanie „czy płytka jest dobra”.
- A0. Próbkowanie daje ok. 50% linii 1 w każdej klasie. Sprawdzian: udział zdjęć z linii 1 wśród zdjęć wylosowanych
  w uczeniu (wszystkie epoki, klucz `probkowanie.wylosowane` w `versions/v2_augmentacja/artefakty.json`). Próg
  obalenia: w którejkolwiek klasie poza przedziałem 45-55%.
- A1. v2 rozpoznaje klasy lepiej niż „zawsze `ok`”. Sprawdzian: macro-F1 na walidacji. Próg obalenia: nie więcej niż
  macro-F1 „zawsze `ok`” + 0,10.
- A2. v2 wykrywa wady tak samo pod ciepłym światłem (linie 2 i 3) jak pod zimnym (linia 1). Sprawdzian: odsetek zdjęć
  wad nazwanych wadą w każdym świetle na walidacji. Próg obalenia: pod ciepłym o ponad 20 punktów procentowych mniej
  (jak W2b i T4). Pod ciepłym światłem walidacja ma tylko 23 zdjęcia wad, więc o tej hipotezie rozstrzyga głównie T6
  na test_B.
- A3. Odesłania dobrych płytek do kontrolera nie zależą od światła. Sprawdzian: odsetek zdjęć `ok` nazwanych wadą
  w każdym świetle na walidacji. Próg obalenia: pod zimnym o ponad 10 pp więcej niż pod ciepłym (jak W2c i T5).
- A4. Decyzja wada / ok v2 nie zależy od taśmy. Sprawdzian (zdjęcia przerobione): na zdjęciach walidacji taśmę wokół
  płytki zastępuje faktura o jasności przeciwnej do prawdziwej taśmy (linia 1: jasna, linie 2 i 3: ciemna; generator
  `augmentacja.faktura_tasmy`, ziarno 2026). Próg obalenia: ponad 10% zdjęć zmienia decyzję wada / ok. To samo dla v1
  (na zdjęciach bez normalizacji, faktura w skali v1) liczę tylko do porównania, bez progu. v2 widziała takie faktury
  w uczeniu, więc A4 sprawdza, czy model nie czyta jasności taśmy, a nie czy uogólnia na nieznane tło.
- A5. Wynik nie zależy od ziarna uczenia. Sprawdzian: ten sam podział i te same ustawienia, ziarno 1 zamiast 0
  (`versions/v2_augmentacja/artefakty/ziarno_1/`). Próg obalenia: macro-F1 na walidacji różni się o ponad 0,05
  (jak W4 dla v1).
- A6. v2 nie traci na walidacji wobec v1. Sprawdzian: macro-F1 obu wersji na tej samej walidacji. Próg obalenia: v2
  niższe o ponad 0,05.
Na zbiorach testowych `porownanie.py` liczy dla v2 T1, T2, T4 i T5 (test_A) oraz T1, T2, T6 i T7 (test_B), z progami
zapisanymi w jego opisie. Tu dochodzą porównania z v1 na tych samych zdjęciach (bootstrap par: te same 1000 losowań
zdjęć dla obu wersji, ziarno 2026) i sprawdziany linii:
- P1. Na test_B v2 nazywa wadą więcej zdjęć wad niż v1. Próg obalenia: w ponad 5% losowań różnica (v2 − v1) ≤ 0.
- P2. Na test_B v2 ma wyższe macro-F1 niż v1. Próg obalenia: w ponad 5% losowań różnica ≤ 0.
- P3. Na test_A v2 nie traci wobec v1. Próg obalenia: macro-F1 v2 niższe o ponad 0,05.
- P4. Lepsze wykrywanie nie kosztuje kontrolera. Próg obalenia: odsetek `ok` odesłanych do kontrolera przez v2 wyższy
  niż przez v1 o ponad 5 pp na test_A albo na test_B.
- L1v2, L2v2. Linie 2 i 3 (to samo światło) dają ten sam wynik v2 na test_A i na test_B. Próg obalenia jak L1 i L2
  w docs/c3_skrot.md: wady nazwane wadą różnią się o ponad 20 pp albo odesłania do kontrolera o ponad 10 pp.
Recall wad krytycznych nadal nie ma progu odbioru (brak kosztów od kierownika jakości): „niesprawdzony”.
"""

import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import f1_score

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import kolor
from api.ai.wady_model.base import KLASY
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.evals import c3_skrot, porownanie
from api.ai.wady_model.evals.porownanie import _l, _proc, _ulamek, tabela_md
from api.ai.wady_model.maska import maska_plytki
from api.ai.wady_model.versions.v1_transfer import model as v1
from api.ai.wady_model.versions.v2_augmentacja import augmentacja as aug
from api.ai.wady_model.versions.v2_augmentacja import model as v2

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_v2_augmentacja.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_v2_augmentacja.md"
SCIEZKA_RYSUNKU = KATALOG_GLOWNY / "docs" / "img" / "c3_v2_augmentacje.jpg"
WERSJA, WERSJA_V1 = "v2_augmentacja", "v1_transfer"
ZBIORY_TESTOWE = ("test_A", "test_B")
ZIMNE, CIEPLE = porownanie.ZIMNE, porownanie.CIEPLE
CPU = torch.device("cpu")
ZIARNO = 2026
LOSOWANIA = 1000
PROG_A0 = (0.45, 0.55)
PROG_A1 = 0.10
PROG_A2_PP = 20.0
PROG_A3_PP = 10.0
PROG_A4 = 0.10
PROG_A5 = 0.05
PROG_A6 = 0.05
PROG_P_LOSOWANIA = 0.05
PROG_P3 = 0.05
PROG_P4_PP = 5.0


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Walidacja
# --------------------------------------------------------------------------------------------------------------------


def model_v2_ziarno_1() -> v2.Model:
    katalog = v2.KATALOG_ARTEFAKTOW / "ziarno_1"
    return v2.Model.wczytaj(katalog, katalog / "artefakty.json", urzadzenie=CPU)


def sprawdzian_a0() -> dict:
    opis = json.loads((v2.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
    wylosowane = pd.DataFrame(opis["probkowanie"]["wylosowane"])
    tabela = wylosowane.pivot_table(index="klasa", columns="swiatlo", values="losowania", aggfunc="sum", fill_value=0)
    udzial = (tabela[ZIMNE] / tabela.sum(axis=1)).reindex(list(KLASY))
    poza = [k for k, u in udzial.items() if not PROG_A0[0] <= u <= PROG_A0[1]]
    return {
        "klasy": [
            {
                "klasa": k,
                "linia_1": int(tabela.loc[k, ZIMNE]),
                "linie_2_3": int(tabela.loc[k, CIEPLE]),
                "udzial": float(u),
            }
            for k, u in udzial.items()
        ],
        "oczekiwany": opis["probkowanie"]["oczekiwany_udzial_linii_1"],
        "werdykt": _werdykt(bool(poza)),
    }


def _p_wady(model: v1.Model, tensory: list[torch.Tensor]) -> np.ndarray:
    """p klas z gotowych tensorów wejścia (bez przygotowania w modelu)."""
    wyniki = [
        torch.softmax(model.logity(torch.stack(tensory[i : i + 32])), dim=1).numpy() for i in range(0, len(tensory), 32)
    ]
    return np.concatenate(wyniki)


def sprawdzian_a4(walidacja: pd.DataFrame, obrazy: list[np.ndarray], modele: dict[str, v1.Model]) -> dict:
    """Taśma o jasności przeciwnej do prawdziwej: odsetek zdjęć walidacji, w których zmienia się decyzja wada / ok."""
    rng = np.random.default_rng(ZIARNO)
    v2_przed, v2_po, v1_przed, v1_po, podmienione = [], [], [], [], []
    for obraz, linia in zip(obrazy, walidacja["linia"]):
        maska = maska_plytki(obraz)["maska"]
        jasna = int(linia) != 1
        norm = kolor.normalizuj_z_zapasem(obraz)
        if maska.mean() < aug.MIN_UDZIAL_PLYTKI:
            norm_po, obraz_po, zmiana = norm, obraz, False
        else:
            tlo, _ = aug.faktura_tasmy(rng, *obraz.shape[:2], jasna=jasna)
            alfa = aug.zostaw_z_oryginalu(maska)[..., None]
            norm_po = np.clip(np.rint(alfa * norm + (1 - alfa) * tlo), 0, 255).astype(np.uint8)
            tlo_v1 = np.clip(tlo.astype(float) * kolor.ZAPAS, 0, 255)
            obraz_po = np.clip(np.rint(alfa * obraz + (1 - alfa) * tlo_v1), 0, 255).astype(np.uint8)
            zmiana = True
        podmienione.append(zmiana)
        v2_przed.append(v2.na_tensor_z_zapasem(norm))
        v2_po.append(v2.na_tensor_z_zapasem(norm_po))
        v1_przed.append(obraz)
        v1_po.append(obraz_po)
    decyzje = {
        WERSJA: (_p_wady(modele[WERSJA], v2_przed), _p_wady(modele[WERSJA], v2_po)),
        WERSJA_V1: (modele[WERSJA_V1].prawdopodobienstwa(v1_przed), modele[WERSJA_V1].prawdopodobienstwa(v1_po)),
    }
    swiatlo = walidacja["linia"].map(lambda x: ZIMNE if int(x) == 1 else CIEPLE).to_numpy()
    wynik: dict = {"podmienione": int(sum(podmienione)), "zdjecia": len(obrazy), "wersje": {}}
    for wersja, (przed, po) in decyzje.items():
        zmiana = (przed.argmax(axis=1) != 0) != (po.argmax(axis=1) != 0)
        wynik["wersje"][wersja] = {
            "zmiany": porownanie._odsetek(zmiana.sum(), len(zmiana)),
            "zmiany_w_swietle": {
                s: porownanie._odsetek(zmiana[swiatlo == s].sum(), (swiatlo == s).sum()) for s in (ZIMNE, CIEPLE)
            },
            "wada_na_ok": int(((przed.argmax(axis=1) != 0) & (po.argmax(axis=1) == 0)).sum()),
            "ok_na_wade": int(((przed.argmax(axis=1) == 0) & (po.argmax(axis=1) != 0)).sum()),
        }
    udzial = wynik["wersje"][WERSJA]["zmiany"]["wartosc"]
    wynik["werdykt"] = _werdykt(udzial > PROG_A4)
    return wynik


def walidacja_v2(con) -> dict:
    _, walidacja = wczytaj_podzial(con)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in walidacja["sciezka"]]
    modele = {
        WERSJA: v2.Model.wczytaj(urzadzenie=CPU),
        WERSJA_V1: v1.Model.wczytaj(urzadzenie=CPU),
    }
    pred = {w: porownanie.przewidywania(m, walidacja, obrazy) for w, m in modele.items()}
    miary = {w: porownanie.miary(p) for w, p in pred.items()}
    auc = {w: c3_skrot.auc_v1(p) for w, p in pred.items()}
    auc_swiatla = {
        w: {s: c3_skrot.auc_v1(p[p["linia"].map(c3_skrot._swiatlo) == s]) for s in (ZIMNE, CIEPLE)}
        for w, p in pred.items()
    }
    sciezka_ziarna = v2.KATALOG_ARTEFAKTOW / "ziarno_1" / "artefakty.json"
    miary_ziarna = None
    if sciezka_ziarna.exists():
        miary_ziarna = porownanie.miary(porownanie.przewidywania(model_v2_ziarno_1(), walidacja, obrazy))
    zawsze_ok = porownanie.miary(porownanie.zawsze_ok(walidacja))
    m2, m1 = miary[WERSJA], miary[WERSJA_V1]
    sw = {s["swiatlo"]: s for s in m2["swiatla"]}
    a2 = 100 * (sw[ZIMNE]["wady_nazwane_wada"]["wartosc"] - sw[CIEPLE]["wady_nazwane_wada"]["wartosc"])
    a3 = 100 * (sw[ZIMNE]["ok_do_kontrolera"]["wartosc"] - sw[CIEPLE]["ok_do_kontrolera"]["wartosc"])
    sprawdziany = {
        "A0": sprawdzian_a0(),
        "A1": {
            "macro_f1": m2["macro_f1"],
            "macro_f1_zawsze_ok": zawsze_ok["macro_f1"],
            "werdykt": _werdykt(m2["macro_f1"] <= zawsze_ok["macro_f1"] + PROG_A1),
        },
        "A2": {
            "zimne": sw[ZIMNE]["wady_nazwane_wada"],
            "cieple": sw[CIEPLE]["wady_nazwane_wada"],
            "roznica_pp": a2,
            "werdykt": _werdykt(a2 > PROG_A2_PP),
        },
        "A3": {
            "zimne": sw[ZIMNE]["ok_do_kontrolera"],
            "cieple": sw[CIEPLE]["ok_do_kontrolera"],
            "roznica_pp": a3,
            "werdykt": _werdykt(a3 > PROG_A3_PP),
        },
        "A4": sprawdzian_a4(walidacja, obrazy, modele),
        "A5": (
            {
                "macro_f1_ziarno_0": m2["macro_f1"],
                "macro_f1_ziarno_1": miary_ziarna["macro_f1"],
                "roznica": miary_ziarna["macro_f1"] - m2["macro_f1"],
                "werdykt": _werdykt(abs(miary_ziarna["macro_f1"] - m2["macro_f1"]) > PROG_A5),
            }
            if miary_ziarna
            else {"werdykt": "nie policzono", "powod": "brak modelu z ziarnem 1"}
        ),
        "A6": {
            "macro_f1_v2": m2["macro_f1"],
            "macro_f1_v1": m1["macro_f1"],
            "roznica": m2["macro_f1"] - m1["macro_f1"],
            "werdykt": _werdykt(m2["macro_f1"] < m1["macro_f1"] - PROG_A6),
        },
    }
    return {
        "zdjecia": len(walidacja),
        "miary": miary,
        "auc": auc,
        "auc_w_swietle": auc_swiatla,
        "miary_ziarno_1": miary_ziarna,
        "zawsze_ok": zawsze_ok,
        "sprawdziany": sprawdziany,
    }


# --------------------------------------------------------------------------------------------------------------------
# Zbiory testowe (z zapisanych przewidywań)
# --------------------------------------------------------------------------------------------------------------------


def _wskazniki(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    wady, ok = y != "ok", y == "ok"
    return {
        "wady_nazwane_wada": float((p[wady] != "ok").mean()),
        "macro_f1": float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
        "ok_do_kontrolera": float((p[ok] != "ok").mean()),
    }


def bootstrap_par(pred_v2: pd.DataFrame, pred_v1: pd.DataFrame) -> dict:
    """Różnice v2 − v1 na tych samych zdjęciach: wartość, przedział 95%, odsetek losowań bez przewagi v2."""
    pred_v1 = pred_v1.set_index("id_zdjecia").loc[pred_v2["id_zdjecia"]].reset_index()
    y = pred_v2["etykieta"].to_numpy()
    p2, p1 = pred_v2["przewidziana"].to_numpy(), pred_v1["przewidziana"].to_numpy()
    punkt = {
        k: _wskazniki(y, p2)[k] - _wskazniki(y, p1)[k] for k in ("wady_nazwane_wada", "macro_f1", "ok_do_kontrolera")
    }
    probki = pd.DataFrame(
        [
            {k: a - b for (k, a), b in zip(_wskazniki(y[i], p2[i]).items(), _wskazniki(y[i], p1[i]).values())}
            for i in porownanie.losowania(len(y), ZIARNO, LOSOWANIA)
        ]
    )
    return {
        k: {
            "roznica": punkt[k],
            "przedzial_95": [float(probki[k].quantile(0.025)), float(probki[k].quantile(0.975))],
            # odesłania do kontrolera: lepsza jest mniejsza wartość, więc v2 nie jest lepsza przy różnicy ≥ 0
            "odsetek_losowan_v2_nie_lepsza": float(
                ((probki[k] >= 0) if k == "ok_do_kontrolera" else (probki[k] <= 0)).mean()
            ),
        }
        for k in punkt
    }


def czesc_testowa() -> dict:
    wyniki_porownania = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    wynik: dict = {"zbiory": {}}
    for zbior in ZBIORY_TESTOWE:
        sciezki = {w: KATALOG / "predykcje" / f"{w}_{zbior}.csv" for w in (WERSJA, WERSJA_V1)}
        z = wyniki_porownania["zbiory"].get(zbior, {})
        if not all(s.exists() for s in sciezki.values()) or WERSJA not in z.get("wersje", {}):
            wynik["zbiory"][zbior] = {
                "nie_policzono": f"brak oceny {WERSJA} na {zbior} (porownanie.py --zbior {zbior})"
            }
            continue
        pred = {w: pd.read_csv(s) for w, s in sciezki.items()}
        linie = {w: c3_skrot.miary_linii(p) for w, p in pred.items()}
        wynik["zbiory"][zbior] = {
            "miary": {w: z["wersje"][w] for w in (WERSJA, WERSJA_V1)},
            "zawsze_ok": z[porownanie.ZAWSZE_OK],
            "sprawdziany_porownania": z["sprawdziany"].get(WERSJA, {}),
            "linie": linie,
            "auc": {w: c3_skrot.auc_v1(p) for w, p in pred.items()},
            "sprawdzian_linii": c3_skrot.sprawdzian_linii(linie[WERSJA]),
            "para": bootstrap_par(pred[WERSJA], pred[WERSJA_V1]),
        }
    a, b = (wynik["zbiory"].get(z, {}) for z in ZBIORY_TESTOWE)
    if "para" in a and "para" in b:
        wynik["sprawdziany"] = {
            "P1": b["para"]["wady_nazwane_wada"]
            | {"werdykt": _werdykt(b["para"]["wady_nazwane_wada"]["odsetek_losowan_v2_nie_lepsza"] > PROG_P_LOSOWANIA)},
            "P2": b["para"]["macro_f1"]
            | {"werdykt": _werdykt(b["para"]["macro_f1"]["odsetek_losowan_v2_nie_lepsza"] > PROG_P_LOSOWANIA)},
            "P3": a["para"]["macro_f1"] | {"werdykt": _werdykt(a["para"]["macro_f1"]["roznica"] < -PROG_P3)},
            "P4": {
                "test_A_pp": 100 * a["para"]["ok_do_kontrolera"]["roznica"],
                "test_B_pp": 100 * b["para"]["ok_do_kontrolera"]["roznica"],
                "werdykt": _werdykt(
                    max(a["para"]["ok_do_kontrolera"]["roznica"], b["para"]["ok_do_kontrolera"]["roznica"]) * 100
                    > PROG_P4_PP
                ),
            },
            "L1v2": a["sprawdzian_linii"],
            "L2v2": b["sprawdzian_linii"],
        }
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Rysunek: augmentacja na zdjęciach treningu
# --------------------------------------------------------------------------------------------------------------------


def rysuj_augmentacje(con, sciezka: Path, ile: int = 4, bok: int = 200) -> list[str]:
    """Po jednym zdjęciu części uczącej z każdej klasy (linie na zmianę): oryginał, po normalizacji, `ile` augmentacji.

    Zdjęcia po normalizacji z zapasem pokazujemy w skali karty 118 (× 2), przycięte do 255 tylko na rysunku.
    """
    uczaca, _ = wczytaj_podzial(con)
    augmentacja = aug.Augmentacja(ZIARNO)
    rng = np.random.default_rng(ZIARNO)
    wiersze, wybrane = [], []
    for i, klasa in enumerate(KLASY):
        pula = uczaca[(uczaca["etykieta"] == klasa) & ((uczaca["linia"] == 1) == (i % 2 == 0))]
        r = pula.iloc[int(rng.integers(len(pula)))]
        wybrane.append(r["id_zdjecia"])
        obraz = zdjecia.wczytaj_rgb(r["sciezka"])
        maska = maska_plytki(obraz)["maska"]
        norm = kolor.normalizuj_z_zapasem(obraz)
        kafle = [obraz, norm] + [augmentacja(norm, maska, klasa) for _ in range(ile)]
        kafle = [kafle[0]] + [np.clip(k.astype(int) * int(kolor.ZAPAS), 0, 255).astype(np.uint8) for k in kafle[1:]]
        kafle = [cv2.resize(k, (bok, bok), interpolation=cv2.INTER_AREA) for k in kafle]
        for j, opis in enumerate(["oryginal", "po normalizacji"] + [f"augmentacja {n + 1}" for n in range(ile)]):
            cv2.rectangle(kafle[j], (0, 0), (bok - 1, 16), (0, 0, 0), -1)
            napis = f"linia {r['linia']} | {klasa} | {opis}" if j == 0 else opis
            cv2.putText(kafle[j], napis, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 255), 1)
        wiersze.append(np.concatenate(kafle, axis=1))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(wiersze, axis=0)).save(sciezka, quality=88)
    return wybrane


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _wiersz_miar(nazwa: str, zbior: str, m: dict, auc: dict | None) -> dict:
    return {
        "Wersja": nazwa,
        "Zbiór": zbior,
        "Accuracy": _l(m["trafnosc"]),
        "Macro-F1": _l(m["macro_f1"]),
        "Recall krytycznych": _ulamek(m["recall_krytycznych_liczby"]),
        "Odsetek do kontrolera": _ulamek(m["odsetek_do_kontrolera_liczby"]),
        "AUC wada / ok": "–" if not auc or auc["auc"] is None else _l(auc["auc"]),
    }


def _swiatla(nazwa: str, zbior: str, m: dict) -> list[dict]:
    return [
        {
            "Wersja": nazwa,
            "Zbiór": zbior,
            "Światło": s["swiatlo"],
            "Zdjęcia": s["zdjecia"],
            "Wady nazwane wadą": _ulamek(s["wady_nazwane_wada"]),
            "Krytyczne nazwane wadą": _ulamek(s["krytyczne_nazwane_wada"]),
            "Ok do kontrolera": _ulamek(s["ok_do_kontrolera"]),
        }
        for s in m["swiatla"]
        if s["zdjecia"]
    ]


def _macierz(m: dict) -> pd.DataFrame:
    df = pd.DataFrame(m["macierz_pomylek"], columns=[f"→ {k}" for k in KLASY])
    df.insert(0, "Prawdziwa klasa", list(KLASY))
    return df


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    wal = w["walidacja"]
    t["Sprawdziany (A0-A6, P1-P4, L1v2, L2v2)"] = pd.DataFrame(
        [
            {"#": k, "Wynik": json.dumps({a: b for a, b in v.items() if a != "werdykt"}, ensure_ascii=False)}
            | {"Werdykt": v["werdykt"]}
            for k, v in {**wal["sprawdziany"], **w["test"].get("sprawdziany", {})}.items()
        ]
    )
    wiersze = [_wiersz_miar(f"`{x}`", "walidacja", wal["miary"][x], wal["auc"][x]) for x in (WERSJA, WERSJA_V1)]
    if wal["miary_ziarno_1"]:
        wiersze.append(_wiersz_miar(f"`{WERSJA}`, ziarno 1", "walidacja", wal["miary_ziarno_1"], None))
    for zbior, z in w["test"]["zbiory"].items():
        if "miary" in z:
            wiersze += [_wiersz_miar(f"`{x}`", zbior, z["miary"][x], z["auc"][x]) for x in (WERSJA, WERSJA_V1)]
    t["v2 i v1: walidacja, test_A i test_B"] = pd.DataFrame(wiersze)
    wiersze = []
    for x in (WERSJA, WERSJA_V1):
        wiersze += _swiatla(f"`{x}`", "walidacja", wal["miary"][x])
    for zbior, z in w["test"]["zbiory"].items():
        if "miary" in z:
            for x in (WERSJA, WERSJA_V1):
                wiersze += _swiatla(f"`{x}`", zbior, z["miary"][x])
    t["Według światła"] = pd.DataFrame(wiersze)
    zbiory = [("walidacja", wal["miary"])] + [(n, z["miary"]) for n, z in w["test"]["zbiory"].items() if "miary" in z]
    t["Czułość klas"] = pd.DataFrame(
        [
            {"Klasa": k}
            | {
                f"{n}: {x}": _l({c["klasa"]: c for c in m[x]["klasy"]}[k]["czulosc"])
                for n, m in zbiory
                for x in (WERSJA, WERSJA_V1)
            }
            for k in KLASY
        ]
    )
    t[f"Walidacja: macierz pomyłek `{WERSJA}`"] = _macierz(wal["miary"][WERSJA])
    for zbior, z in w["test"]["zbiory"].items():
        if "miary" in z:
            t[f"{zbior}: macierz pomyłek `{WERSJA}`"] = _macierz(z["miary"][WERSJA])
            t[f"{zbior}: według linii"] = pd.DataFrame(
                [
                    {
                        "Wersja": f"`{x}`",
                        "Linia": r["linia"],
                        "Zdjęcia": r["zdjecia"],
                        "Trafność (6 klas)": _proc(r["trafnosc"]),
                        "Macro-F1 (klasy obecne)": _l(r["macro_f1_klas_obecnych"]),
                        "Wady nazwane wadą": _ulamek(r["wady_nazwane_wada"]),
                        "Krytyczne nazwane wadą": _ulamek(r["krytyczne_nazwane_wada"]),
                        "Ok do kontrolera": _ulamek(r["ok_do_kontrolera"]),
                        "AUC wada / ok": c3_skrot._auc_z_przedzialem(r["auc_wada_ok"]),
                    }
                    for x in (WERSJA, WERSJA_V1)
                    for r in z["linie"][x]
                ]
            )
            t[f"{zbior}: czułość klas według linii `{WERSJA}`"] = pd.DataFrame(
                [
                    {"Klasa": k}
                    | {
                        f"linia {r['linia']}": (
                            f"{_l(r['czulosc_klas'][k])} (z {r['zdjecia_klas'][k]})" if k in r["czulosc_klas"] else "–"
                        )
                        for r in z["linie"][WERSJA]
                    }
                    for k in KLASY
                ]
            )
            t[f"{zbior}: v2 − v1 na tych samych zdjęciach (bootstrap par)"] = pd.DataFrame(
                [
                    {
                        "Miara": k,
                        "Różnica v2 − v1": _l(v["roznica"]),
                        "Przedział 95%": f"{_l(v['przedzial_95'][0])}–{_l(v['przedzial_95'][1])}",
                        "Losowania bez przewagi v2": _proc(v["odsetek_losowan_v2_nie_lepsza"]),
                    }
                    for k, v in z["para"].items()
                ]
            )
    a4 = wal["sprawdziany"]["A4"]
    t["A4: taśma o przeciwnej jasności, zmiany decyzji wada / ok na walidacji"] = pd.DataFrame(
        [
            {
                "Wersja": f"`{x}`",
                "Zmiany decyzji": _ulamek(v["zmiany"]),
                "Zimne": _ulamek(v["zmiany_w_swietle"][ZIMNE]),
                "Ciepłe": _ulamek(v["zmiany_w_swietle"][CIEPLE]),
                "Wada → ok": v["wada_na_ok"],
                "Ok → wada": v["ok_na_wade"],
            }
            for x, v in a4["wersje"].items()
        ]
    )
    t["A0: wylosowane zdjęcia w uczeniu (20 epok)"] = pd.DataFrame(
        [
            {
                "Klasa": r["klasa"],
                "Linia 1": r["linia_1"],
                "Linie 2-3": r["linie_2_3"],
                "Udział linii 1": _proc(r["udzial"]),
                "Oczekiwany": _proc(wal["sprawdziany"]["A0"]["oczekiwany"][r["klasa"]]),
            }
            for r in wal["sprawdziany"]["A0"]["klasy"]
        ]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: Wady płytek v2 (generuje api/api/ai/wady_model/evals/c3_v2_augmentacja.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    con = polacz()
    wyniki = {
        "walidacja": walidacja_v2(con),
        "test": czesc_testowa(),
        "rysunek_augmentacji": rysuj_augmentacje(con, SCIEZKA_RYSUNKU),
    }
    wyniki["sprawdziany"] = {
        k: {"werdykt": v["werdykt"]}
        for k, v in {**wyniki["walidacja"]["sprawdziany"], **wyniki["test"].get("sprawdziany", {})}.items()
    }
    wyniki = c3_skrot._na_json(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
