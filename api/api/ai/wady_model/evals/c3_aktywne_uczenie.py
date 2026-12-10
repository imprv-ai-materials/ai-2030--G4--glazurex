"""C3: active learning Wad płytek: v3 (wybór po entropii) wobec kontroli losowej, średnio z dwóch ziaren
(docs/c3_aktywne_uczenie.md).

Uruchomienie z katalogu głównego repozytorium, gdy cztery przebiegi pętli są zakończone
(`contexts_boundaries/jakosc_bc/aktywne_uczenie.py --wszystkie --symulacja-haliny`) i cztery modele są ocenione raz na
test_B przez `porownanie.py --zbior test_B --wersja …` (klucze w `MODELE`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_aktywne_uczenie

Skrypt nie otwiera zdjęć testowych: czyta przewidywania zapisane przez `porownanie.py` przy jedynej ocenie każdego
modelu (`predykcje/<klucz>_test_B.csv`), walidację z `wyniki_porownanie.json` (klucz `walidacja`), a przebieg rund
z bazy operacyjnej jakości (`jakosc_operacje.duckdb`: wybrane zdjęcia, oceny z Label Studio, walidacja po rundach)
i z `artefakty.json` modeli rund. Odpowiedzi Haliny czyta tylko w postaci ocen odczytanych z Label Studio dla zdjęć
wybranych w rundach (`al_anotacje`), nigdy z pliku symulacji.

Oznaczenia: AL_s = `v3_aktywne_uczenie` z ziarnem s, K_s = `v3_kontrola_losowa` z ziarnem s, V2_s = `v2_augmentacja`
z ziarnem s (punkt startu obu przebiegów z ziarnem s; oceniony na test_B wcześniej). Jeden trening to jedno losowanie:
porównujemy średnie z dwóch ziaren, a rozrzut między ziarnami tego samego przepisu jest miarą tego, ile może zmienić
sam przypadek uczenia. Miary na test_B jak w `porownanie.py` i `c3_ablacja.py`: macro-F1 (6 klas), wady nazwane wadą
(zdjęcia dowolnej wady, którym model dał dowolną wadę), ok do kontrolera (dobre płytki nazwane wadą). Bootstrap par:
1000 losowań zdjęć test_B ze zwracaniem, ziarno 2026, te same losowania dla obu modeli pary.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed pierwszym uruchomieniem pętli, czyli
przed jakąkolwiek oceną Haliny, walidacją modeli rund i oceną na test_B. Znałem wtedy wyniki v2 (oba ziarna) na
walidacji i test_B (docs/c3_v2_augmentacja.md, docs/c3_skrot.md).
- A1. Active learning daje wyższe macro-F1 na test_B niż kontrola losowa. Sprawdzian: średnia z dwóch ziaren różnicy
  AL_s − K_s i bootstrap par osobno w parze ziaren 0 i w parze ziaren 1. Próg obalenia: średnia różnica nie większa
  niż rozrzut ziaren, czyli większa z |AL_0 − AL_1| i |K_0 − K_1|, albo w którejkolwiek parze ziaren w ponad 5%
  losowań różnica ≤ 0.
- A2. To samo dla odsetka wad nazwanych wadą na test_B. Sprawdzian i próg jak A1.
- A3. Active learning nie odsyła więcej dobrych płytek do kontrolera. Sprawdzian: średnia z dwóch ziaren różnicy
  AL_s − K_s odsetka ok do kontrolera na test_B. Próg obalenia: wzrost o ponad 5 punktów procentowych.
- B1. Douczanie na zdjęciach puli wybranych po entropii poprawia v2. Sprawdzian: jak A1 dla AL_s − V2_s, rozrzut
  ziaren: większa z |AL_0 − AL_1| i |V2_0 − V2_1|. Próg jak A1.
- B2. To samo dla kontroli losowej (K_s − V2_s). Sprawdzian i próg jak B1. B1 i B2 nie odróżniają wkładu ocen od
  wkładu samych dodatkowych 9 epok uczenia; to rozróżnia dopiero A1.
- H1. Zdjęcia wybrane po entropii są trudniejsze także dla człowieka: Halina częściej odpowiada `nie_wiem` albo
  `inna_wada`, więc z tej samej pracy zostaje mniej etykiet do uczenia. Sprawdzian: odsetek takich odpowiedzi wśród 300
  ocen przebiegu, średnia z dwóch ziaren, AL wobec K. Próg obalenia: różnica (AL − K) nie większa niż rozrzut ziaren
  (większa z różnic między ziarnami w AL i w K).
- W1. Douczanie nie psuje rozpoznawania na walidacji (85% wad z linii 1). Sprawdzian: macro-F1 walidacji modelu
  wersji (po rundzie 3) wobec V2 tego samego ziarna, obie liczone przez `porownanie.py` na CPU. Próg obalenia: spadek
  o ponad 0,05 w którymkolwiek z czterech przebiegów.
- Z1. Wynik na test_B nie zależy od ziarna. Sprawdzian: |AL_0 − AL_1| i |K_0 − K_1| macro-F1 na test_B. Próg obalenia:
  ponad 0,05 (jak Z w `c3_ablacja.py`); gdy obala, różnice między przepisami mniejsze niż rozrzut ziaren opisuję jako
  niepewne.
Dopisane 2026-12-10 po wynikach A1-Z1 (słabsze, bo hipotezę postawiłem, znając wynik; w raporcie tak oznaczone):
- P1. Active learning nazywa wadą więcej pęknięć i odprysków niż kontrola. Sprawdzian i próg jak A1 dla odsetka
  pęknięć i odprysków nazwanych dowolną wadą.
- P2. Active learning odsyła do kontrolera mniej dobrych płytek niż kontrola. Sprawdzian i próg jak A1 dla różnicy
  K_s − AL_s odsetka ok do kontrolera.
Kontrole techniczne (bez hipotezy, przerywają analizę przy błędzie): żadne wybrane zdjęcie nie pochodzi z partii test_B;
w każdym przebiegu 3 × 100 różnych zdjęć i 300 ocen z Label Studio; model wersji ma sumę SHA-256 modelu rundy 3.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import f1_score

from api.adapters.db.polaczenie import polacz, polacz_jakosc
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY
from api.ai.wady_model.evals import c3_skrot, porownanie
from api.ai.wady_model.evals.c3_ablacja import wskazniki
from api.ai.wady_model.evals.c3_zbiory import NAZWY_KLAS
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_aktywne_uczenie.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_aktywne_uczenie.md"
ZBIOR = "test_B"
ZIARNA = (0, 1)
ZIARNO = 2026
LOSOWANIA = 1000
RUNDY = 3
NA_RUNDE = 100
PROG_BOOTSTRAP = 0.05
PROG_A3_PP = 5.0
PROG_W1 = 0.05
PROG_Z1 = 0.05

# przepis → (wersja, przebieg pętli bez ziarna); V2 to punkt startu
PRZEPISY = {
    "AL": ("v3_aktywne_uczenie", "entropia"),
    "K": ("v3_kontrola_losowa", "losowo"),
    "V2": ("v2_augmentacja", None),
}
NAZWY_PRZEPISOW = {
    "AL": "v3: active learning (entropia)",
    "K": "v3, kontrola losowa",
    "V2": "v2 (punkt startu)",
}
NIEUZYTECZNE = ("inna_wada", "nie_wiem")
WERDYKTY = (*KLASY, *NIEUZYTECZNE)


def klucz(przepis: str, ziarno: int) -> str:
    wersja = PRZEPISY[przepis][0]
    return wersja if ziarno == 0 else f"{wersja}_ziarno_{ziarno}"


def przebieg(przepis: str, ziarno: int) -> str:
    return f"{PRZEPISY[przepis][1]}_ziarno_{ziarno}"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Miary na test_B i bootstrap par
# --------------------------------------------------------------------------------------------------------------------

MIARY = {
    "macro_f1": lambda y, p: float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
    "wady_nazwane_wada": lambda y, p: float((p[y != "ok"] != "ok").mean()),
    "ok_do_kontrolera": lambda y, p: float((p[y == "ok"] != "ok").mean()),
    "recall_krytycznych": lambda y, p: float((p[np.isin(y, ["pekniecie", "odprysk"])] != "ok").mean()),
}


def _przewidywania(k: str) -> pd.DataFrame:
    sciezka = KATALOG / "predykcje" / f"{k}_{ZBIOR}.csv"
    if not sciezka.exists():
        raise FileNotFoundError(f"Brak {sciezka}: najpierw porownanie.py --zbior {ZBIOR} --wersja {k}")
    return pd.read_csv(sciezka).sort_values("id_zdjecia").reset_index(drop=True)


def bootstrap_par(a: pd.DataFrame, b: pd.DataFrame, miara: str) -> dict:
    """Różnica miary (a − b) na tych samych zdjęciach test_B: wynik, przedział 95%, odsetek losowań z różnicą ≤ 0."""
    if not (a["id_zdjecia"].to_numpy() == b["id_zdjecia"].to_numpy()).all():
        raise ValueError("Przewidywania na różnych zdjęciach.")
    f = MIARY[miara]
    y, pa, pb = a["etykieta"].to_numpy(), a["przewidziana"].to_numpy(), b["przewidziana"].to_numpy()
    roznice = np.array([f(y[i], pa[i]) - f(y[i], pb[i]) for i in porownanie.losowania(len(y), ZIARNO, LOSOWANIA)])
    return {
        "roznica": f(y, pa) - f(y, pb),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def porownanie_przepisow(pred: dict, a: str, b: str, miara: str) -> dict:
    """Przepis a wobec b: średnie z dwóch ziaren, rozrzut ziaren i bootstrap par w każdym ziarnie."""
    wartosci = {
        p: [
            MIARY[miara](pred[klucz(p, z)]["etykieta"].to_numpy(), pred[klucz(p, z)]["przewidziana"].to_numpy())
            for z in ZIARNA
        ]
        for p in (a, b)
    }
    rozrzut = max(abs(wartosci[p][0] - wartosci[p][1]) for p in (a, b))
    pary = {z: bootstrap_par(pred[klucz(a, z)], pred[klucz(b, z)], miara) for z in ZIARNA}
    srednia = float(np.mean([pary[z]["roznica"] for z in ZIARNA]))
    return {
        "miara": miara,
        "a": a,
        "b": b,
        "wartosci": wartosci,
        "srednia_a": float(np.mean(wartosci[a])),
        "srednia_b": float(np.mean(wartosci[b])),
        "roznica_srednia": srednia,
        "rozrzut_ziaren": float(rozrzut),
        "pary": pary,
        "werdykt": _werdykt(
            srednia <= rozrzut or any(p["odsetek_losowan_bez_wzrostu"] > PROG_BOOTSTRAP for p in pary.values())
        ),
    }


def miary_modelu(pred: pd.DataFrame, walidacja: dict) -> dict:
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    return {
        **wskazniki(y, p),
        "wady_nazwane_wada_liczby": porownanie._odsetek((p[y != "ok"] != "ok").sum(), (y != "ok").sum()),
        "krytyczne_liczby": porownanie._odsetek(
            (p[np.isin(y, ["pekniecie", "odprysk"])] != "ok").sum(), np.isin(y, ["pekniecie", "odprysk"]).sum()
        ),
        "ok_do_kontrolera_liczby": porownanie._odsetek((p[y == "ok"] != "ok").sum(), (y == "ok").sum()),
        "czulosc": {k: float((p[y == k] == k).mean()) for k in KLASY},
        "walidacja_macro_f1": walidacja["macro_f1"],
    }


# --------------------------------------------------------------------------------------------------------------------
# Przebieg rund (baza operacyjna jakości i artefakty)
# --------------------------------------------------------------------------------------------------------------------


def dane_rund() -> dict[str, pd.DataFrame]:
    con = polacz_jakosc(tylko_odczyt=True)
    if con is None:
        raise FileNotFoundError("Brak jakosc_operacje.duckdb: najpierw pętla active learningu.")
    with con:
        wybrane = con.execute(
            """
            SELECT w.przebieg, w.runda, w.pozycja, w.id_zdjecia, w.entropia, a.werdykt, a.anotator,
                   {przewidziana} AS przewidziana
            FROM al_wybrane w
            JOIN al_anotacje a USING (przebieg, id_zdjecia)
            JOIN al_oceny_puli o ON o.przebieg = w.przebieg AND o.runda = w.runda AND o.id_zdjecia = w.id_zdjecia
            ORDER BY ALL
            """.format(
                przewidziana="CASE "
                + " ".join(f"WHEN o.p_{k} = greatest({', '.join(f'o.p_{j}' for j in KLASY)}) THEN '{k}'" for k in KLASY)
                + " END"
            )
        ).df()
        pula = con.execute(
            "SELECT przebieg, runda, avg(entropia) AS srednia_entropia, count(*) AS zdjecia,"
            " quantile_cont(entropia, 0.5) AS mediana_entropii FROM al_oceny_puli GROUP BY ALL ORDER BY ALL"
        ).df()
        rundy = con.execute("SELECT * FROM al_rundy ORDER BY przebieg, runda").df()
    meta = polacz().execute("""
        SELECT id_zdjecia, linia, strumien,
               id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_B') AS partia_test_b
        FROM metadane_zdjec WHERE zbior = 'pula'
        """).df()
    return {"wybrane": wybrane.merge(meta, on="id_zdjecia", how="left"), "pula": pula, "rundy": rundy, "meta": meta}


def kontrole(d: dict[str, pd.DataFrame]) -> dict:
    w = d["wybrane"]
    wynik = {
        "wybrane_z_partii_test_b": int(w["partia_test_b"].sum()),
        "przebiegi": {},
    }
    for przepis in ("AL", "K"):
        for z in ZIARNA:
            nazwa = przebieg(przepis, z)
            wp = w[w["przebieg"] == nazwa]
            wersja = PRZEPISY[przepis][0]
            sha_rundy = json.loads(wczytanie.katalog_artefaktow(wersja, z, RUNDY)[1].read_text(encoding="utf-8"))
            sha_wersji = json.loads(wczytanie.katalog_artefaktow(wersja, z, None)[1].read_text(encoding="utf-8"))
            wynik["przebiegi"][nazwa] = {
                "zdjecia": int(wp["id_zdjecia"].nunique()),
                "oceny": int(wp["werdykt"].notna().sum()),
                "rundy": {int(r): int(n) for r, n in wp.groupby("runda").size().items()},
                "model_wersji_to_runda_3": sha_rundy["pliki"][PLIK_WAG]["sha256"]
                == sha_wersji["pliki"][PLIK_WAG]["sha256"],
            }
    bledy = [
        n
        for n, k in wynik["przebiegi"].items()
        if k["zdjecia"] != RUNDY * NA_RUNDE or k["oceny"] != RUNDY * NA_RUNDE or not k["model_wersji_to_runda_3"]
    ]
    if wynik["wybrane_z_partii_test_b"] or bledy:
        raise RuntimeError(f"Kontrole techniczne: {wynik}")
    return wynik


def opis_rund(d: dict[str, pd.DataFrame]) -> list[dict]:
    w, rundy, pula = (
        d["wybrane"],
        d["rundy"].set_index(["przebieg", "runda"]),
        d["pula"].set_index(["przebieg", "runda"]),
    )
    wynik = []
    for (nazwa, r), g in w.groupby(["przebieg", "runda"]):
        wynik.append(
            {
                "przebieg": nazwa,
                "runda": int(r),
                "zdjecia": int(len(g)),
                "linia_1": int((g["linia"] == 1).sum()),
                "pojemnik": int((g["strumien"] == "pojemnik_do_decyzji").sum()),
                "srednia_entropia_wybranych": float(g["entropia"].mean()),
                "srednia_entropia_puli": float(pula.loc[(nazwa, r), "srednia_entropia"]),
                "werdykty": {k: int((g["werdykt"] == k).sum()) for k in WERDYKTY},
                "zgodnosc_podpowiedzi": float((g["przewidziana"] == g["werdykt"]).mean()),
                "zdjecia_z_klasa_do_uczenia": int(rundy.loc[(nazwa, r), "zdjecia_puli_z_klasa"]),
                "walidacja_przed": float(rundy.loc[(nazwa, r), "macro_f1_walidacji_przed"]),
                "walidacja_po": float(rundy.loc[(nazwa, r), "macro_f1_walidacji_po"]),
            }
        )
    return wynik


def sprawdzian_h1(d: dict[str, pd.DataFrame]) -> dict:
    w = d["wybrane"]
    odsetek = {
        p: [float(w.loc[w["przebieg"] == przebieg(p, z), "werdykt"].isin(NIEUZYTECZNE).mean()) for z in ZIARNA]
        for p in ("AL", "K")
    }
    rozrzut = max(abs(v[0] - v[1]) for v in odsetek.values())
    roznica = float(np.mean(odsetek["AL"]) - np.mean(odsetek["K"]))
    return {
        "odsetek": odsetek,
        "roznica_srednia": roznica,
        "rozrzut_ziaren": float(rozrzut),
        "werdykt": _werdykt(roznica <= rozrzut),
    }


def nakladanie(d: dict[str, pd.DataFrame]) -> dict:
    w = d["wybrane"]
    zbiory = {(p, z): set(w.loc[w["przebieg"] == przebieg(p, z), "id_zdjecia"]) for p in ("AL", "K") for z in ZIARNA}
    return {
        "AL_ziarno_0_i_1": len(zbiory[("AL", 0)] & zbiory[("AL", 1)]),
        "K_ziarno_0_i_1": len(zbiory[("K", 0)] & zbiory[("K", 1)]),
        "AL_i_K_ziarno_0": len(zbiory[("AL", 0)] & zbiory[("K", 0)]),
        "AL_i_K_ziarno_1": len(zbiory[("AL", 1)] & zbiory[("K", 1)]),
    }


# --------------------------------------------------------------------------------------------------------------------
# Analiza
# --------------------------------------------------------------------------------------------------------------------


def analiza() -> dict:
    wyniki_porownania = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    pred = {klucz(p, z): _przewidywania(klucz(p, z)) for p in PRZEPISY for z in ZIARNA}
    modele = {k: miary_modelu(pred[k], wyniki_porownania["walidacja"][k]) for k in pred}
    d = dane_rund()
    sprawdziany: dict = {
        "A1": porownanie_przepisow(pred, "AL", "K", "macro_f1"),
        "A2": porownanie_przepisow(pred, "AL", "K", "wady_nazwane_wada"),
    }
    zmiana_kontrolera = 100 * float(
        np.mean(
            [modele[klucz("AL", z)]["ok_do_kontrolera"] - modele[klucz("K", z)]["ok_do_kontrolera"] for z in ZIARNA]
        )
    )
    sprawdziany["A3"] = {"zmiana_pp": zmiana_kontrolera, "werdykt": _werdykt(zmiana_kontrolera > PROG_A3_PP)}
    sprawdziany["B1"] = porownanie_przepisow(pred, "AL", "V2", "macro_f1")
    sprawdziany["B2"] = porownanie_przepisow(pred, "K", "V2", "macro_f1")
    sprawdziany["H1"] = sprawdzian_h1(d)
    sprawdziany["P1 (po wynikach)"] = porownanie_przepisow(pred, "AL", "K", "recall_krytycznych")
    sprawdziany["P2 (po wynikach)"] = porownanie_przepisow(pred, "K", "AL", "ok_do_kontrolera")
    spadki = {
        klucz(p, z): modele[klucz("V2", z)]["walidacja_macro_f1"] - modele[klucz(p, z)]["walidacja_macro_f1"]
        for p in ("AL", "K")
        for z in ZIARNA
    }
    sprawdziany["W1"] = {
        "spadek_macro_f1_walidacji": spadki,
        "werdykt": _werdykt(any(s > PROG_W1 for s in spadki.values())),
    }
    for p in ("AL", "K"):
        f = [modele[klucz(p, z)]["macro_f1"] for z in ZIARNA]
        sprawdziany[f"Z1 {p}"] = {
            "macro_f1": f,
            "roznica": abs(f[1] - f[0]),
            "werdykt": _werdykt(abs(f[1] - f[0]) > PROG_Z1),
        }
    srednie = {
        p: {
            m: float(np.mean([modele[klucz(p, z)][m] for z in ZIARNA]))
            for m in (
                "macro_f1",
                "wady_nazwane_wada",
                "krytyczne_nazwane_wada",
                "ok_do_kontrolera",
                "trafnosc",
                "walidacja_macro_f1",
            )
        }
        | {"czulosc": {k: float(np.mean([modele[klucz(p, z)]["czulosc"][k] for z in ZIARNA])) for k in KLASY}}
        for p in PRZEPISY
    }
    return {
        "zbior": ZBIOR,
        "modele": modele,
        "srednie": srednie,
        "sprawdziany": sprawdziany,
        "rundy": opis_rund(d),
        "nakladanie": nakladanie(d),
        "kontrole": kontrole(d),
        "pula_entropia": d["pula"].to_dict(orient="records"),
        "pula_liczby": {
            "zdjecia": int(len(d["meta"])),
            "z_partii_test_b": int(d["meta"]["partia_test_b"].sum()),
            "kandydaci": int((~d["meta"]["partia_test_b"]).sum()),
            "kandydaci_linia_1": int(((~d["meta"]["partia_test_b"]) & (d["meta"]["linia"] == 1)).sum()),
        },
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _pp(x: float) -> str:
    return _l(100 * x, 1) + " pp"


def _opis_porownania(s: dict, procent: bool) -> str:
    f = _proc if procent else _l
    r = _pp if procent else _l
    pary = "; ".join(
        f"ziarno {z}: {r(p['roznica'])} ({r(p['przedzial_95'][0])} – {r(p['przedzial_95'][1])}),"
        f" {_proc(p['odsetek_losowan_bez_wzrostu'])} losowań ≤ 0"
        for z, p in s["pary"].items()
    )
    return (
        f"średnio {f(s['srednia_a'])} wobec {f(s['srednia_b'])}: {r(s['roznica_srednia'])};"
        f" rozrzut ziaren {r(s['rozrzut_ziaren'])}; {pary}"
    )


def _trzy(w: dict, przepis: str, miara: str, f) -> str:
    """Średnia z dwóch ziaren i w nawiasie wartości dla ziarna 0 i 1."""
    ziarna = "; ".join(f(w["modele"][klucz(przepis, z)][miara]) for z in ZIARNA)
    return f"{f(w['srednie'][przepis][miara])} ({ziarna})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    s = w["sprawdziany"]
    t["Sprawdziany"] = pd.DataFrame(
        [
            {"#": "A1", "Wynik": _opis_porownania(s["A1"], False), "Werdykt": s["A1"]["werdykt"]},
            {"#": "A2", "Wynik": _opis_porownania(s["A2"], True), "Werdykt": s["A2"]["werdykt"]},
            {"#": "A3", "Wynik": f"AL − K: {_l(s['A3']['zmiana_pp'], 1)} pp", "Werdykt": s["A3"]["werdykt"]},
            {"#": "B1", "Wynik": _opis_porownania(s["B1"], False), "Werdykt": s["B1"]["werdykt"]},
            {"#": "B2", "Wynik": _opis_porownania(s["B2"], False), "Werdykt": s["B2"]["werdykt"]},
            {
                "#": "H1",
                "Wynik": "nie_wiem + inna_wada: AL "
                + "; ".join(_proc(x) for x in s["H1"]["odsetek"]["AL"])
                + ", K "
                + "; ".join(_proc(x) for x in s["H1"]["odsetek"]["K"])
                + f"; różnica średnich {_pp(s['H1']['roznica_srednia'])},"
                + f" rozrzut ziaren {_pp(s['H1']['rozrzut_ziaren'])}",
                "Werdykt": s["H1"]["werdykt"],
            },
            {
                "#": "W1",
                "Wynik": "spadek macro-F1 walidacji wobec v2: "
                + "; ".join(f"{k} {_l(v)}" for k, v in s["W1"]["spadek_macro_f1_walidacji"].items()),
                "Werdykt": s["W1"]["werdykt"],
            },
            *[
                {"#": k, "Wynik": _opis_porownania(s[k], True), "Werdykt": s[k]["werdykt"]}
                for k in ("P1 (po wynikach)", "P2 (po wynikach)")
            ],
            *[
                {
                    "#": f"Z1 {p}",
                    "Wynik": f"macro-F1 ziarno 0: {_l(s[f'Z1 {p}']['macro_f1'][0])};"
                    f" ziarno 1: {_l(s[f'Z1 {p}']['macro_f1'][1])}; różnica {_l(s[f'Z1 {p}']['roznica'])}",
                    "Werdykt": s[f"Z1 {p}"]["werdykt"],
                }
                for p in ("AL", "K")
            ],
        ]
    )
    t["Przepisy na test_B: średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)"] = pd.DataFrame(
        [
            {
                "Przepis": NAZWY_PRZEPISOW[p],
                "Macro-F1": _trzy(w, p, "macro_f1", _l),
                "Wady nazwane wadą": _trzy(w, p, "wady_nazwane_wada", _proc),
                "Pęknięcia i odpryski nazwane wadą": _trzy(w, p, "krytyczne_nazwane_wada", _proc),
                "Dobre płytki do kontrolera": _trzy(w, p, "ok_do_kontrolera", _proc),
                "Macro-F1 walidacji": _trzy(w, p, "walidacja_macro_f1", _l),
            }
            for p in PRZEPISY
        ]
    )
    t["Czułość klas na test_B (średnio z dwóch ziaren)"] = pd.DataFrame(
        [
            {"Przepis": NAZWY_PRZEPISOW[p]} | {NAZWY_KLAS[k]: _l(w["srednie"][p]["czulosc"][k]) for k in KLASY}
            for p in PRZEPISY
        ]
    )
    t["Każdy model osobno na test_B"] = pd.DataFrame(
        [
            {
                "Model": k,
                "Wady nazwane wadą": porownanie._ulamek(m["wady_nazwane_wada_liczby"]),
                "Pęknięcia i odpryski nazwane wadą": porownanie._ulamek(m["krytyczne_liczby"]),
                "Dobre płytki do kontrolera": porownanie._ulamek(m["ok_do_kontrolera_liczby"]),
                "Macro-F1": _l(m["macro_f1"]),
                "Macro-F1 walidacji": _l(m["walidacja_macro_f1"]),
            }
            for k, m in w["modele"].items()
        ]
    )
    t["Rundy: wybrane zdjęcia, oceny Haliny z Label Studio i walidacja po douczaniu"] = pd.DataFrame(
        [
            {
                "Przebieg": r["przebieg"],
                "Runda": r["runda"],
                "Linia 1": r["linia_1"],
                "Z pojemnika": r["pojemnik"],
                "Entropia wybranych; puli": f"{_l(r['srednia_entropia_wybranych'], 2)};"
                f" {_l(r['srednia_entropia_puli'], 2)}",
                "Oceny z klasą (ok / wady)": f"{r['werdykty']['ok']} / {sum(r['werdykty'][k] for k in KLASY[1:])}",
                "inna_wada; nie_wiem": f"{r['werdykty']['inna_wada']}; {r['werdykty']['nie_wiem']}",
                "Podpowiedź = ocena": _proc(r["zgodnosc_podpowiedzi"]),
                "Zdjęcia puli w douczaniu": r["zdjecia_z_klasa_do_uczenia"],
                "Macro-F1 walidacji przed → po": f"{_l(r['walidacja_przed'])} → {_l(r['walidacja_po'])}",
            }
            for r in w["rundy"]
        ]
    )
    t["Oceny Haliny w przebiegach (300 zdjęć każdy)"] = pd.DataFrame(
        [
            {"Przebieg": n}
            | {NAZWY_KLAS.get(k, k): sum(r["werdykty"][k] for r in w["rundy"] if r["przebieg"] == n) for k in WERDYKTY}
            for n in sorted({r["przebieg"] for r in w["rundy"]})
        ]
    )
    k = w["kontrole"]
    t["Kontrole techniczne i nakładanie się wyborów"] = pd.DataFrame(
        [
            {
                "Kontrola": "pula: zdjęcia; z partii test_B; kandydaci do wyboru (w tym z linii 1)",
                "Wynik": f"{_l(w['pula_liczby']['zdjecia'])}; {_l(w['pula_liczby']['z_partii_test_b'])};"
                f" {_l(w['pula_liczby']['kandydaci'])} ({_l(w['pula_liczby']['kandydaci_linia_1'])})",
            },
            {
                "Kontrola": "wybrane zdjęcia z partii test_B (wszystkie przebiegi)",
                "Wynik": _l(k["wybrane_z_partii_test_b"]),
            },
        ]
        + [
            {
                "Kontrola": f"{n}: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3",
                "Wynik": f"{v['zdjecia']}; {v['oceny']}; {'tak' if v['model_wersji_to_runda_3'] else 'nie'}",
            }
            for n, v in k["przebiegi"].items()
        ]
        + [{"Kontrola": f"wspólne zdjęcia: {n}", "Wynik": _l(v)} for n, v in w["nakladanie"].items()]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: active learning Wad płytek (generuje api/api/ai/wady_model/evals/c3_aktywne_uczenie.py)", ""]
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
