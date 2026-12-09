"""C3: ablacja Wad płytek v2 na test_B: wkład każdego elementu v2 (docs/c3_skrot.md, sekcja „Ablacja v2”).

Uruchomienie z katalogu głównego repozytorium, gdy warianty są wytrenowane (oba ziarna) i ocenione na test_B przez
`porownanie.py --zbior test_B --wersja …` (klucze w `KLUCZE`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_ablacja

Etapy (każdy dodaje jeden element do poprzedniego; schemat uczenia v1 we wszystkich):
0. v1 (`v1_transfer`): bez normalizacji i bez augmentacji, zwykłe tasowanie;
1. sama normalizacja kartą szarości (`v2_ablacja_1_normalizacja`);
2. + podmiana taśmy wokół płytki (`v2_ablacja_2_tlo`);
3. + temperatura barwowa i jasność poza odchylka_odcienia (`v2_ablacja_3_barwa`);
4. + balans linii w próbkowaniu (`v2_ablacja_4_balans`);
5. + odbicie lewo-prawo, perspektywa ±5° i szum, czyli pełna v2 (`v2_augmentacja`).
Każdy etap uczymy z ziarnem 0 i 1 (v1 i v2: modele z `artefakty/` i `artefakty/ziarno_1/`), bo dwa ziarna pełnej v2
różniły się na walidacji o 0,094 macro-F1 (docs/c3_v2_augmentacja.md, A5). Skrypt nie otwiera zdjęć testowych: czyta
przewidywania zapisane przez `porownanie.py` przy jedynej ocenie każdego modelu na test_B
(`predykcje/<klucz>_test_B.csv`) i wyniki walidacji z `wyniki_porownanie.json` (klucz `walidacja`).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-09 przed uczeniem wariantów 1-4. Znałem wtedy
wyniki v1 (ziarno 0) i pełnej v2 (ziarno 0) na test_B, wynik v2 z ziarnem 1 na walidacji, ale żadnego wyniku wariantów
1-4 ani modeli z ziarnem 1 na test_B. „Wady nazwane wadą” to odsetek zdjęć wad (dowolnej z pięciu klas) na test_B, które
model nazwał dowolną wadą; test_B ma tylko ciepłe światło linii 2 i 3, więc ta liczba mierzy problem v1. Etap k
porównuję z etapem k − 1.
- E1-E5. Element k zwiększa odsetek wad nazwanych wadą na test_B. Sprawdzian: bootstrap par po zdjęciach test_B
  (1000 losowań ze zwracaniem, ziarno 2026, te same losowania dla obu modeli), osobno w parze ziaren 0 (etap k ziarno 0
  wobec etapu k − 1 ziarno 0) i w parze ziaren 1. Próg obalenia: w którejkolwiek parze w ponad 5% losowań różnica
  (etap k − etap k − 1) ≤ 0. Element uznaję za wnoszący wkład do wykrywania wad pod ciepłym światłem tylko wtedy, gdy
  Ek nie obalił.
- J1-J5. Element k nie psuje ogólnej jakości. Sprawdzian: macro-F1 (6 klas) na test_B, średnia z dwóch ziaren, etap k
  wobec etapu k − 1. Próg obalenia: spadek o ponad 0,05.
- K1-K5. Element k nie odsyła więcej dobrych płytek do kontrolera. Sprawdzian: odsetek płytek `ok` nazwanych wadą na
  test_B, średnia z dwóch ziaren. Próg obalenia: wzrost o ponad 5 punktów procentowych.
- Z0-Z5. Wynik etapu nie zależy od ziarna. Sprawdzian: macro-F1 na test_B przy ziarnie 0 i 1. Próg obalenia: różnica
  ponad 0,05. Gdy Z obala, różnicę między etapami mniejszą niż różnica między ziarnami opisuję jako niepewną.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from api.ai.wady_model.base import KLASY, KRYTYCZNE
from api.ai.wady_model.evals import c3_skrot, porownanie
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_ablacja.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_ablacja.md"
ZBIOR = "test_B"
ZIARNA = (0, 1)
ZIARNO = 2026
LOSOWANIA = 1000
PROG_E = 0.05
PROG_J = 0.05
PROG_K_PP = 5.0
PROG_Z = 0.05

# (etap, co dodaje, wersja); klucz ziarna 1 to `<wersja>_ziarno_1` w `porownanie.WERSJE`
ETAPY = [
    (0, "v1: bez normalizacji i bez augmentacji", "v1_transfer"),
    (1, "sama normalizacja kartą szarości", "v2_ablacja_1_normalizacja"),
    (2, "+ podmiana taśmy wokół płytki", "v2_ablacja_2_tlo"),
    (3, "+ temperatura barwowa i jasność", "v2_ablacja_3_barwa"),
    (4, "+ balans linii w próbkowaniu", "v2_ablacja_4_balans"),
    (5, "+ odbicie, perspektywa i szum (pełna v2)", "v2_augmentacja"),
]


def klucz(wersja: str, ziarno: int) -> str:
    return wersja if ziarno == 0 else f"{wersja}_ziarno_{ziarno}"


KLUCZE = [klucz(w, z) for _, _, w in ETAPY for z in ZIARNA]


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def wskazniki(y: np.ndarray, p: np.ndarray) -> dict[str, float]:
    wady, krytyczne, ok = y != "ok", np.isin(y, list(KRYTYCZNE)), y == "ok"
    return {
        "wady_nazwane_wada": float((p[wady] != "ok").mean()),
        "krytyczne_nazwane_wada": float((p[krytyczne] != "ok").mean()),
        "ok_do_kontrolera": float((p[ok] != "ok").mean()),
        "macro_f1": float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
        "trafnosc": float((y == p).mean()),
    }


def miary_modelu(pred: pd.DataFrame, walidacja: dict) -> dict:
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    sw = {s["swiatlo"]: s for s in walidacja["swiatla"]}
    return {
        **wskazniki(y, p),
        "wady_nazwane_wada_liczby": porownanie._odsetek((p[y != "ok"] != "ok").sum(), (y != "ok").sum()),
        "auc_wada_ok": c3_skrot.auc_v1(pred)["auc"],
        "czulosc": {k: float((p[y == k] == k).mean()) for k in KLASY},
        "walidacja": {
            "macro_f1": walidacja["macro_f1"],
            "wady_nazwane_wada_zimne": sw[porownanie.ZIMNE]["wady_nazwane_wada"]["wartosc"],
            "wady_nazwane_wada_cieple": sw[porownanie.CIEPLE]["wady_nazwane_wada"]["wartosc"],
        },
    }


def bootstrap_wad(pred_k: pd.DataFrame, pred_poprzedni: pd.DataFrame) -> dict:
    """Różnica odsetka wad nazwanych wadą (etap k − etap k − 1) na tych samych zdjęciach, 1000 losowań par."""
    pred_poprzedni = pred_poprzedni.set_index("id_zdjecia").loc[pred_k["id_zdjecia"]].reset_index()
    y = pred_k["etykieta"].to_numpy()
    a, b = pred_k["przewidziana"].to_numpy() != "ok", pred_poprzedni["przewidziana"].to_numpy() != "ok"
    wady = y != "ok"
    roznice = np.array(
        [
            a[i][wady[i]].mean() - b[i][wady[i]].mean() if wady[i].any() else np.nan
            for i in porownanie.losowania(len(y), ZIARNO, LOSOWANIA)
        ]
    )
    roznice = roznice[~np.isnan(roznice)]  # losowanie bez żadnego zdjęcia wady (tylko na bardzo małych zbiorach)
    return {
        "roznica": float(a[wady].mean() - b[wady].mean()),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def analiza() -> dict:
    wyniki_porownania = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    oceny = wyniki_porownania["zbiory"][ZBIOR]["wersje"]
    brak = [k for k in KLUCZE if k not in oceny or not (KATALOG / "predykcje" / f"{k}_{ZBIOR}.csv").exists()]
    if brak:
        raise FileNotFoundError(f"Brak oceny na {ZBIOR}: {brak}. Najpierw porownanie.py --zbior {ZBIOR} --wersja …")
    pred = {k: pd.read_csv(KATALOG / "predykcje" / f"{k}_{ZBIOR}.csv") for k in KLUCZE}
    etapy = []
    for etap, opis, wersja in ETAPY:
        modele = {
            z: miary_modelu(pred[klucz(wersja, z)], wyniki_porownania["walidacja"][klucz(wersja, z)]) for z in ZIARNA
        }
        srednie = {
            m: float(np.mean([modele[z][m] for z in ZIARNA]))
            for m in (
                "wady_nazwane_wada",
                "krytyczne_nazwane_wada",
                "ok_do_kontrolera",
                "macro_f1",
                "trafnosc",
                "auc_wada_ok",
            )
        }
        srednie["czulosc"] = {k: float(np.mean([modele[z]["czulosc"][k] for z in ZIARNA])) for k in KLASY}
        etapy.append({"etap": etap, "opis": opis, "wersja": wersja, "ziarna": modele, "srednio": srednie})
    sprawdziany: dict = {}
    for poprzedni, biezacy in zip(etapy, etapy[1:]):
        k = biezacy["etap"]
        pary = {
            z: bootstrap_wad(pred[klucz(biezacy["wersja"], z)], pred[klucz(poprzedni["wersja"], z)]) for z in ZIARNA
        }
        biezacy["pary"] = pary
        s_b, s_p = biezacy["srednio"], poprzedni["srednio"]
        sprawdziany[f"E{k}"] = {
            "pary": pary,
            "werdykt": _werdykt(any(p["odsetek_losowan_bez_wzrostu"] > PROG_E for p in pary.values())),
        }
        sprawdziany[f"J{k}"] = {
            "zmiana_macro_f1": s_b["macro_f1"] - s_p["macro_f1"],
            "werdykt": _werdykt(s_b["macro_f1"] - s_p["macro_f1"] < -PROG_J),
        }
        zmiana_k = 100 * (s_b["ok_do_kontrolera"] - s_p["ok_do_kontrolera"])
        sprawdziany[f"K{k}"] = {"zmiana_pp": zmiana_k, "werdykt": _werdykt(zmiana_k > PROG_K_PP)}
    for e in etapy:
        f = [e["ziarna"][z]["macro_f1"] for z in ZIARNA]
        sprawdziany[f"Z{e['etap']}"] = {
            "macro_f1": f,
            "roznica": f[1] - f[0],
            "werdykt": _werdykt(abs(f[1] - f[0]) > PROG_Z),
        }
    return {"zbior": ZBIOR, "etapy": etapy, "sprawdziany": sprawdziany}


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _dwa(e: dict, miara: str, procent: bool = True) -> str:
    f = _proc if procent else _l
    wartosci = "; ".join(f(e["ziarna"][str(z)][miara]) for z in ZIARNA)  # klucze po zapisie do JSON to tekst
    return f"{f(e['srednio'][miara])} ({wartosci})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    s = w["sprawdziany"]
    t["Ablacja na test_B: średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)"] = pd.DataFrame(
        [
            {
                "Etap": e["etap"],
                "Co dochodzi": e["opis"],
                "Wady nazwane wadą": _dwa(e, "wady_nazwane_wada"),
                "Zmiana wobec poprzedniego etapu (pp)": (
                    "–"
                    if e["etap"] == 0
                    else _l(
                        100
                        * (
                            e["srednio"]["wady_nazwane_wada"]
                            - w["etapy"][e["etap"] - 1]["srednio"]["wady_nazwane_wada"]
                        ),
                        1,
                    )
                ),
                "Pęknięcia i odpryski nazwane wadą": _dwa(e, "krytyczne_nazwane_wada"),
                "Dobre płytki do kontrolera": _dwa(e, "ok_do_kontrolera"),
                "Macro-F1": _dwa(e, "macro_f1", procent=False),
                "Czułość: odchyłka odcienia; wypaczenie": "; ".join(
                    _l(e["srednio"]["czulosc"][k]) for k in ("odchylka_odcienia", "wypaczenie")
                ),
                "Wkład potwierdzony (E)": "–" if e["etap"] == 0 else s[f"E{e['etap']}"]["werdykt"],
            }
            for e in w["etapy"]
        ]
    )
    t["Sprawdziany ablacji"] = pd.DataFrame(
        [
            {"#": k, "Wynik": json.dumps({a: b for a, b in v.items() if a != "werdykt"}, ensure_ascii=False)}
            | {"Werdykt": v["werdykt"]}
            for k, v in s.items()
        ]
    )
    t["Każdy model osobno: test_B i walidacja"] = pd.DataFrame(
        [
            {
                "Etap": e["etap"],
                "Ziarno": z,
                "test_B: wady nazwane wadą": porownanie._ulamek(m["wady_nazwane_wada_liczby"]),
                "test_B: krytyczne nazwane wadą": _proc(m["krytyczne_nazwane_wada"]),
                "test_B: ok do kontrolera": _proc(m["ok_do_kontrolera"]),
                "test_B: macro-F1": _l(m["macro_f1"]),
                "test_B: AUC wada / ok": _l(m["auc_wada_ok"]),
                "walidacja: macro-F1": _l(m["walidacja"]["macro_f1"]),
                "walidacja: wady nazwane wadą, zimne; ciepłe": f"{_proc(m['walidacja']['wady_nazwane_wada_zimne'])};"
                f" {_proc(m['walidacja']['wady_nazwane_wada_cieple'])}",
            }
            for e in w["etapy"]
            for z, m in e["ziarna"].items()
        ]
    )
    t["Czułość klas na test_B (średnio z dwóch ziaren)"] = pd.DataFrame(
        [{"Etap": e["etap"]} | {k: _l(e["srednio"]["czulosc"][k]) for k in KLASY} for e in w["etapy"]]
    )
    t["Bootstrap par: zmiana odsetka wad nazwanych wadą wobec poprzedniego etapu"] = pd.DataFrame(
        [
            {
                "Etap": e["etap"],
                "Ziarno": z,
                "Zmiana": _l(p["roznica"]),
                "Przedział 95%": f"{_l(p['przedzial_95'][0])} – {_l(p['przedzial_95'][1])}",
                "Losowania bez wzrostu": _proc(p["odsetek_losowan_bez_wzrostu"]),
            }
            for e in w["etapy"][1:]
            for z, p in e["pary"].items()
        ]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: ablacja Wad płytek v2 (generuje api/api/ai/wady_model/evals/c3_ablacja.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    wyniki = c3_skrot._na_json(analiza())
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
