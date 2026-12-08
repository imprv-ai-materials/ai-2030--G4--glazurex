"""Sprawdziany i tabele raportu docs/c2_anomalie.md: Nadużycia v2 (Isolation Forest `v2_if`, autoenkoder `v2_ae`).

Uruchomienie z katalogu głównego repozytorium, gdy są tabela `cechy_zdarzen`, zapisane modele obu wersji i aktualne
`wyniki_porownanie.json` (miary top 100 dziennie liczy `porownanie.py`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_if.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_ae.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_anomalie

Skrypt czyta bazę tylko do odczytu, uczy od nowa modele do sprawdzianów A3 i A6 (nie zapisuje ich; trzy autoenkodery
równolegle w osobnych procesach po 3 wątki PyTorch, ok. 40 min), a wyniki zapisuje do
`wyniki_c2_anomalie.json` i tabele raportu do `tabele_c2_anomalie.md`. Trzy okresy, wszystkie w czasie lokalnym:
- uczenie: 2024-01-01 - 2025-09-30, bez etykiet (`anomalie_typow.OKRES_UCZENIA`);
- Q4 2025 (2025-10-01 - 2025-12-31): między uczeniem a testem; tylko sprawdziany bez etykiet (A3-A6);
- Q1 2026 (2026-01-01 - 2026-03-31): okres testowy z `porownanie.py`, z etykietami; tylko do oceny (A1, A2, tabele).

Sprawdziany zapisane 2026-12-08 przed pierwszym uruchomieniem tego skryptu i `porownanie.py` z wersjami v2. Wcześniej
uczyłem tylko modele na okresie uczenia; ich wyników na Q4 2025 ani na Q1 2026 nie oglądałem. Sprawdziany T1 (wartość
oczekiwana zgodna z losowaniami) i T2 (lepiej niż 100 losowych zdarzeń dziennie) liczy dla każdej wersji
`porownanie.py`.
A1. Hipoteza: wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22. Sprawdzian: złapane nadużycia w Q1 2026
    (`wyniki_porownanie.json`) wobec Nadużyć v0 (`v0_reguly`) na tym samym zbiorze i tą samą miarą. Obala: złapane nie
    więcej niż v0.
A2. Hipoteza: wersja łapie więcej niż najprostszy wynik anomalii bez uczenia: duża kwota. Linia bazowa: priorytet to
    percentyl kwoty zdarzenia wśród zdarzeń uczących tego samego typu, ten sam wybór top 100 dziennie. Obala: złapane
    nie więcej niż linia bazowa kwoty.
A3. Hipoteza: kolejka nie zależy od ziarna. Sprawdzian: model uczony od nowa z ziarnem 1 i z ziarnem 2 (te same dane
    i parametry) wobec zapisanego modelu z ziarnem 0: odsetek wspólnych zdarzeń w top 100 każdego dnia Q4 2025,
    uśredniony po dniach (kolejność w remisie: numer zdarzenia). Obala: średnio mniej niż 70% wspólnych dla
    któregokolwiek ziarna.
A4. Hipoteza: percentyle z okresu uczenia pasują do nowych zdarzeń, więc wspólna skala nie faworyzuje żadnego typu.
    Sprawdzian: odsetek zdarzeń każdego typu z Q4 2025 z priorytetem powyżej 0,99 (w okresie uczenia z definicji 1%).
    Obala: poza przedziałem 0,5%-2% dla któregokolwiek typu.
A5. (tylko `v2_ae`) Hipoteza: wąskie gardło nie pozwala sieci przepisywać cech na wyjście. Sprawdzian: (a) najwęższa
    warstwa wobec liczby cech każdego typu; (b) R² odtworzenia cech po standaryzacji na Q4 2025, czyli 1 − suma
    kwadratów błędów / suma kwadratów odchyleń od średniej okresu uczenia. Obala: warstwa nie węższa niż liczba cech
    albo R² co najmniej 0,99 dla któregokolwiek typu.
A6. (tylko `v2_ae`) Hipoteza z polecenia: domyślne warstwy PyOD (64, 32) są szersze niż wejście i przepisują cechy
    lepiej niż wąskie gardło. Sprawdzian: ten sam autoenkoder z `hidden_neuron_list=[64, 32]` (reszta bez zmian,
    ziarno 0) uczony na tych samych danych; R² odtworzenia na Q4 2025 jak w A5. Obala: R² domyślnych warstw nie wyższe
    niż R² `v2_ae` dla któregokolwiek typu. Ten model nie jest wersją i nie jest oceniany na Q1 2026.
"""

import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.anomalie_typow import OKRES_UCZENIA, kolumny_surowe, percentyl
from api.ai.fraud_model.base import TYPY_ZDARZEN
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy
from api.ai.fraud_model.evals.porownanie import DO, OD, TOP_N, grupy_wyboru, miary, zbior_oceny
from api.ai.fraud_model.versions.v0_reguly import model as v0_reguly
from api.ai.fraud_model.versions.v2_ae import model as v2_ae
from api.ai.fraud_model.versions.v2_if import model as v2_if

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_anomalie.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_anomalie.md"
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"

OKRES_Q4 = ("2025-10-01", "2026-01-01")
WERSJE = {"v2_if": v2_if, "v2_ae": v2_ae}
ZIARNA_A3 = (1, 2)
PROG_A3 = 0.70
PRZEDZIAL_A4 = (0.005, 0.02)
PROG_A5 = 0.99
WARSTWY_DOMYSLNE = [64, 32]
# Trzy autoenkodery do A3 i A6 uczą się równolegle, każdy w osobnym procesie z tą samą liczbą wątków PyTorch.
WATKI_NA_PROCES = 3
NAZWY_TYPOW = {"zamowienie": "zamówienie", "zwrot": "zwrot", "punkty": "operacja punktowa"}


def main() -> None:
    porownanie = json.loads(WYNIKI_POROWNANIA.read_text(encoding="utf-8"))
    brak = [w for w in ("v0_reguly", *WERSJE) if w not in porownanie["wersje"]]
    if brak:
        raise ValueError(f"Brak wersji {brak} w {WYNIKI_POROWNANIA.name}: najpierw uruchom porownanie.py.")
    con = polacz()
    try:
        uczace = wczytaj_cechy(con, *OKRES_UCZENIA)
        q4 = wczytaj_cechy(con, *OKRES_Q4)
        q1 = wczytaj_cechy(con, OD, DO)
        zbior = zbior_oceny(con)
        ranking_v0 = v0_reguly.priorytety(con, OD, DO)
    finally:
        con.close()
    modele = {w: m.Model.wczytaj() for w, m in WERSJE.items()}
    wyniki = {
        "okresy": {"uczenie": OKRES_UCZENIA, "q4_2025": OKRES_Q4, "q1_2026": (OD, DO)},
        "zdarzenia": {
            "uczenie": uczace["typ_zdarzenia"].value_counts().to_dict(),
            "q4_2025": q4["typ_zdarzenia"].value_counts().to_dict(),
            "q1_2026": q1["typ_zdarzenia"].value_counts().to_dict(),
        },
        "top100": {w: porownanie["wersje"][w]["miary"] for w in ("v0_reguly", *WERSJE)},
        "t1_t2": {w: porownanie["wersje"][w]["sprawdziany"] for w in WERSJE},
    }
    linia_kwoty = priorytet_kwoty(uczace, q1)
    wyniki["a2_linia_kwoty"] = miary(grupy_wyboru(zbior, ranking(linia_kwoty)))
    wyniki["wedlug_typu"] = {
        "v0_reguly": wedlug_typu(zbior, q1, ranking_v0),
        **{w: wedlug_typu(zbior, q1, ranking(model.priorytet(q1))) for w, model in modele.items()},
        "linia_kwoty": wedlug_typu(zbior, q1, ranking(linia_kwoty)),
    }
    wyniki["remisy_q1"] = {w: remisy(model.priorytet(q1), q1) for w, model in modele.items()}
    wyniki["wspolne_if_ae_q1"] = wspolne_top(modele["v2_if"].priorytet(q1), modele["v2_ae"].priorytet(q1), q1)
    zadania = {("v2_if", z, None): None for z in ZIARNA_A3}
    zadania.update({("v2_ae", z, None): None for z in ZIARNA_A3})
    zadania[("v2_ae", 0, tuple(WARSTWY_DOMYSLNE))] = None
    for zadanie in [z for z in zadania if z[0] == "v2_if"]:
        zadania[zadanie] = ucz_i_ocen((*zadanie, uczace, q4))
    autoenkodery = [z for z in zadania if z[0] == "v2_ae"]
    with ProcessPoolExecutor(len(autoenkodery), mp_context=multiprocessing.get_context("spawn")) as pula:
        for zadanie, wynik in zip(autoenkodery, pula.map(ucz_i_ocen, [(*z, uczace, q4) for z in autoenkodery])):
            zadania[zadanie] = wynik
    wyniki["a3_ziarna"] = {}
    wyniki["a4_kalibracja"] = {}
    for w in WERSJE:
        p0 = modele[w].priorytet(q4)
        wyniki["a3_ziarna"][w] = {str(z): wspolne_top(p0, zadania[(w, z, None)]["priorytet_q4"], q4) for z in ZIARNA_A3}
        wyniki["a4_kalibracja"][w] = {
            typ: round(float((p0[q4["typ_zdarzenia"] == typ] > 0.99).mean()), 5) for typ in TYPY_ZDARZEN
        }
    wyniki["a5_waskie_gardlo"] = {
        "warstwy": modele["v2_ae"].warstwy,
        "liczba_cech": {t: len(modele["v2_ae"].macierze[t].nazwy) for t in TYPY_ZDARZEN},
        "r2_q4": r2_odtworzenia(modele["v2_ae"], q4),
    }
    wyniki["a6_domyslne_warstwy"] = {
        "warstwy": WARSTWY_DOMYSLNE,
        "r2_q4": zadania[("v2_ae", 0, tuple(WARSTWY_DOMYSLNE))]["r2_q4"],
    }
    wyniki["sprawdziany"] = werdykty(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele_markdown(wyniki), encoding="utf-8")
    for s in wyniki["sprawdziany"]:
        print(f"{s['id']}: {s['werdykt']} ({s['wynik']})")


def ucz_i_ocen(zadanie: tuple) -> dict:
    """Uczy model do A3 albo A6 (wersja, ziarno, warstwy albo None) i zwraca jego priorytety i R² na Q4 2025."""
    wersja, ziarno, warstwy, uczace, q4 = zadanie
    torch.set_num_threads(WATKI_NA_PROCES)
    if warstwy is None:
        model = WERSJE[wersja].Model(ziarno=ziarno)
    else:
        model = v2_ae.Model(ziarno=ziarno, warstwy=list(warstwy), wymagaj_gardla=False)
    model.dopasuj(uczace)
    wynik = {"priorytet_q4": model.priorytet(q4)}
    if wersja == "v2_ae":
        wynik["r2_q4"] = r2_odtworzenia(model, q4)
    return wynik


def ranking(priorytet: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"id_zdarzenia": priorytet.index, "priorytet": priorytet.to_numpy(), "blokada": False})


def priorytet_kwoty(uczace: pd.DataFrame, cechy: pd.DataFrame) -> pd.Series:
    """A2: percentyl kwoty zdarzenia wśród zdarzeń uczących tego samego typu."""
    wynik = pd.Series(np.nan, index=cechy.index, name="priorytet", dtype="float64")
    for typ in TYPY_ZDARZEN:
        wzor = np.sort(uczace.loc[uczace["typ_zdarzenia"] == typ, "kwota_pln"].to_numpy())
        maska = (cechy["typ_zdarzenia"] == typ).to_numpy()
        wynik[maska] = percentyl(wzor, cechy.loc[maska, "kwota_pln"].to_numpy())
    return wynik


def wedlug_typu(zbior: pd.DataFrame, cechy: pd.DataFrame, rank: pd.DataFrame) -> dict:
    """Wybrane zdarzenia i złapane nadużycia według typu (wartości oczekiwane, jak w `porownanie.py`)."""
    g = grupy_wyboru(zbior, rank)
    zd = zbior.merge(rank, on="id_zdarzenia").merge(
        g[["dzien", "blokada", "priorytet", "frakcja"]], on=["dzien", "blokada", "priorytet"]
    )
    zd["typ_zdarzenia"] = zd["id_zdarzenia"].map(cechy["typ_zdarzenia"])
    wynik = {}
    for typ in TYPY_ZDARZEN:
        t = zd[zd["typ_zdarzenia"] == typ]
        wynik[typ] = {
            "zdarzenia": int(len(t)),
            "naduzycia": int(t["z_etykieta"].sum()),
            "wartosc_naduzyc_pln": round(float(t["wartosc"].sum()), 2),
            "wybrane": round(float(t["frakcja"].sum()), 2),
            "zlapane": round(float((t["frakcja"] * t["z_etykieta"]).sum()), 2),
            "zlapana_wartosc_pln": round(float((t["frakcja"] * t["wartosc"]).sum()), 2),
        }
    return wynik


def top_dzienne(priorytet: pd.Series, cechy: pd.DataFrame, n: int = TOP_N) -> pd.DataFrame:
    """Top n zdarzeń każdego dnia (czas lokalny) według priorytetu; remis rozstrzyga numer zdarzenia."""
    df = pd.DataFrame(
        {
            "dzien": cechy["czas_lokalny"].dt.date.to_numpy(),
            "priorytet": priorytet.reindex(cechy.index).to_numpy(),
            "id_zdarzenia": cechy.index.to_numpy(),
        }
    )
    df = df.sort_values(["dzien", "priorytet", "id_zdarzenia"], ascending=[True, False, True])
    return df.groupby("dzien").head(n)


def wspolne_top(a: pd.Series, b: pd.Series, cechy: pd.DataFrame) -> dict:
    """Średni po dniach odsetek wspólnych zdarzeń w dwóch kolejkach top 100 dziennie."""
    ta, tb = top_dzienne(a, cechy), top_dzienne(b, cechy)
    wspolne = []
    for dzien, grupa in ta.groupby("dzien"):
        druga = set(tb.loc[tb["dzien"] == dzien, "id_zdarzenia"])
        wspolne.append(len(set(grupa["id_zdarzenia"]) & druga) / len(grupa))
    return {"dni": len(wspolne), "srednio": round(float(np.mean(wspolne)), 4), "najmniej": round(min(wspolne), 4)}


def remisy(priorytet: pd.Series, cechy: pd.DataFrame) -> dict:
    """Ile zdarzeń ma priorytet 1 (wynik wyższy niż każdy wynik uczący swojego typu); między nimi kolejność to remis."""
    return {typ: int((priorytet[cechy["typ_zdarzenia"] == typ] >= 1.0).sum()) for typ in TYPY_ZDARZEN} | {
        "razem": int((priorytet >= 1.0).sum())
    }


def r2_odtworzenia(model, cechy: pd.DataFrame) -> dict:
    """R² odtworzenia cech po standaryzacji detektora: 1 − SSE / suma kwadratów odchyleń od średniej uczącej (0)."""
    wynik = {}
    for typ in TYPY_ZDARZEN:
        x = model.macierze[typ].przeksztalc(kolumny_surowe(cechy[cechy["typ_zdarzenia"] == typ]))
        z, odtworzone = model.odtworzenie(typ, x)
        wynik[typ] = round(float(1 - ((z - odtworzone) ** 2).sum() / (z**2).sum()), 4)
    return wynik


def werdykty(w: dict) -> list[dict]:
    def wpis(id_, obalil: bool, wynik: str) -> dict:
        return {"id": id_, "werdykt": "obalił" if obalil else "nie obalił", "wynik": wynik}

    v0 = w["top100"]["v0_reguly"]["zlapane"]
    kwota = w["a2_linia_kwoty"]["zlapane"]
    lista = []
    for wersja in WERSJE:
        z = w["top100"][wersja]["zlapane"]
        lista.append(wpis(f"A1 {wersja}", z <= v0, f"złapane {z} wobec {v0} (v0)"))
        lista.append(wpis(f"A2 {wersja}", z <= kwota, f"złapane {z} wobec {kwota} (linia kwoty)"))
        a3 = w["a3_ziarna"][wersja]
        lista.append(
            wpis(
                f"A3 {wersja}",
                any(s["srednio"] < PROG_A3 for s in a3.values()),
                ", ".join(f"ziarno {z}: {s['srednio']}" for z, s in a3.items()),
            )
        )
        a4 = w["a4_kalibracja"][wersja]
        lista.append(
            wpis(
                f"A4 {wersja}",
                any(not (PRZEDZIAL_A4[0] <= v <= PRZEDZIAL_A4[1]) for v in a4.values()),
                ", ".join(f"{t}: {v}" for t, v in a4.items()),
            )
        )
    a5 = w["a5_waskie_gardlo"]
    za_szerokie = [t for t, n in a5["liczba_cech"].items() if min(a5["warstwy"]) >= n]
    lista.append(
        wpis(
            "A5 v2_ae",
            bool(za_szerokie) or any(r >= PROG_A5 for r in a5["r2_q4"].values()),
            f"warstwa {min(a5['warstwy'])} wobec cech {a5['liczba_cech']}; R² {a5['r2_q4']}",
        )
    )
    a6 = w["a6_domyslne_warstwy"]["r2_q4"]
    lista.append(
        wpis(
            "A6 v2_ae",
            any(a6[t] <= a5["r2_q4"][t] for t in TYPY_ZDARZEN),
            f"R² domyślnych warstw {a6} wobec {a5['r2_q4']}",
        )
    )
    return lista


# ---------------------------------------------------------------------------------------------------------- tabele


def _l(x, miejsca: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def _p(x, miejsca: int = 1) -> str:
    return _l(100 * x, miejsca) + "%"


def _tabela(naglowki: list[str], wiersze: list[list]) -> str:
    linie = ["| " + " | ".join(naglowki) + " |", "|" + "---|" * len(naglowki)]
    linie += ["| " + " | ".join(str(k) for k in r) + " |" for r in wiersze]
    return "\n".join(linie)


OPISY = {
    "A1": (
        "Wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22",
        "złapane w Q1 2026 wobec Nadużyć v0, ten " "sam zbiór i miara",
        "złapane nie więcej niż v0",
    ),
    "A2": (
        "Wersja łapie więcej niż wynik bez uczenia: duża kwota",
        "złapane wobec linii bazowej: percentyl kwoty " "w swoim typie, ten sam wybór top 100",
        "złapane nie więcej niż linia kwoty",
    ),
    "A3": (
        "Kolejka nie zależy od ziarna",
        "modele z ziarnem 1 i 2 wobec zapisanego (ziarno 0): średni po dniach "
        "odsetek wspólnych zdarzeń w top 100, Q4 2025 (bez etykiet)",
        "mniej niż 70% dla któregoś ziarna",
    ),
    "A4": (
        "Percentyle z uczenia pasują do nowych zdarzeń, wspólna skala nie faworyzuje typu",
        "odsetek zdarzeń " "każdego typu z priorytetem powyżej 0,99 w Q4 2025 (w uczeniu 1%)",
        "poza 0,5%-2% dla któregoś typu",
    ),
    "A5": (
        "Wąskie gardło nie pozwala sieci przepisywać cech",
        "najwęższa warstwa wobec liczby cech; R² odtworzenia " "cech po standaryzacji w Q4 2025",
        "warstwa nie węższa albo R² ≥ 0,99 dla któregoś typu",
    ),
    "A6": (
        "Domyślne warstwy PyOD (64, 32) przepisują cechy lepiej niż wąskie gardło",
        "ten sam autoenkoder " "z warstwami 64, 32 (ziarno 0); R² odtworzenia w Q4 2025",
        "R² domyślnych nie wyższe dla któregoś typu",
    ),
}


def tabele_markdown(w: dict) -> str:
    czesci = []
    nazwy = {"v0_reguly": "Nadużycia v0 (RULES-22)", "v2_if": v2_if.NAZWA, "v2_ae": v2_ae.NAZWA}
    werdykt = {s["id"]: s for s in w["sprawdziany"]}

    wiersze = []
    for wersja in WERSJE:
        t = w["t1_t2"][wersja]
        wiersze.append(
            [
                f"T1 {wersja}",
                "Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`)",
                "1 000 losowań kolejności w remisach",
                "średnia losowań dalej niż 3 błędy standardowe",
                f"{_l(t['T1']['srednia_losowan'], 3)} wobec {_l(t['T1']['oczekiwane'], 2)}",
                t["T1"]["werdykt"],
            ]
        )
        wiersze.append(
            [
                f"T2 {wersja}",
                "Wersja wybiera lepiej niż los (`porownanie.py`)",
                "100 losowych zdarzeń dziennie, 1 000 losowań",
                "złapane nie więcej niż 97,5. percentyl losowań",
                f"{_l(t['T2']['zlapane'], 2)} wobec {_l(t['T2']['losowo']['p97_5'])}",
                t["T2"]["werdykt"],
            ]
        )
        for kod in ("A1", "A2", "A3", "A4"):
            s = werdykt[f"{kod} {wersja}"]
            wiersze.append([f"{kod} {wersja}", *OPISY[kod], _wynik_tekst(kod, wersja, w), s["werdykt"]])
    for kod in ("A5", "A6"):
        wiersze.append([f"{kod} v2_ae", *OPISY[kod], _wynik_tekst(kod, "v2_ae", w), werdykt[f"{kod} v2_ae"]["werdykt"]])
    czesci.append(
        "### Tabela 1. Sprawdziany\n\n"
        + _tabela(["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"], wiersze)
    )

    wiersze = []
    for klucz, m in [*w["top100"].items(), ("linia_kwoty", w["a2_linia_kwoty"])]:
        nazwa = nazwy.get(klucz, "linia bazowa: percentyl kwoty w swoim typie")
        wiersze.append(
            [
                nazwa,
                f"{_l(m['zlapane'], 2)} z {_l(m['naduzycia'])}",
                _p(m["recall"]),
                _p(m["precyzja"], 2),
                _p(m["recall_wartosc"]),
                f"{_l(m['zlapana_wartosc_pln'], 2)} zł",
                _l(m["wybrane"]),
                _l(m["blokady"]),
            ]
        )
    czesci.append(
        "### Tabela 2. Top 100 dziennie w Q1 2026\n\n"
        + _tabela(
            [
                "Wersja",
                "Złapane nadużycia",
                "Recall",
                "Precyzja",
                "Recall ważony wartością",
                "Złapana wartość",
                "Wybrane zdarzenia",
                "W tym blokady",
            ],
            wiersze,
        )
    )

    wiersze = []
    for klucz in ("v0_reguly", "v2_if", "v2_ae", "linia_kwoty"):
        for typ, t in w["wedlug_typu"][klucz].items():
            wiersze.append(
                [
                    nazwy.get(klucz, "linia kwoty"),
                    NAZWY_TYPOW[typ],
                    _l(t["zdarzenia"]),
                    f"{_l(t['wybrane'], 2)} ({_p(t['wybrane'] / t['zdarzenia'], 2)} typu)",
                    f"{_l(t['zlapane'], 2)} z {_l(t['naduzycia'])}",
                    f"{_l(t['zlapana_wartosc_pln'], 2)} z {_l(t['wartosc_naduzyc_pln'], 2)} zł",
                ]
            )
    czesci.append(
        "### Tabela 3. Kolejka i złapane nadużycia według typu zdarzenia, Q1 2026\n\n"
        + _tabela(["Wersja", "Typ", "Zdarzenia", "Wybrane do kolejki", "Złapane nadużycia", "Złapana wartość"], wiersze)
    )

    wiersze = []
    for wersja in WERSJE:
        for z, s in w["a3_ziarna"][wersja].items():
            wiersze.append([nazwy[wersja], z, s["dni"], _p(s["srednio"]), _p(s["najmniej"])])
    s = w["wspolne_if_ae_q1"]
    wiersze.append(
        ["Isolation Forest wobec autoenkodera (Q1 2026)", "0", s["dni"], _p(s["srednio"]), _p(s["najmniej"])]
    )
    czesci.append(
        "### Tabela 4. Wspólne zdarzenia w top 100 dziennie (A3)\n\n"
        + _tabela(
            ["Porównanie z zapisanym modelem (ziarno 0)", "Ziarno", "Dni", "Wspólne średnio", "Wspólne najmniej"],
            wiersze,
        )
    )

    wiersze = []
    for wersja in WERSJE:
        a4 = w["a4_kalibracja"][wersja]
        r = w["remisy_q1"][wersja]
        wiersze.append([nazwy[wersja], *(_p(a4[t], 2) for t in TYPY_ZDARZEN), *(_l(r[t]) for t in TYPY_ZDARZEN)])
    czesci.append(
        "### Tabela 5. Wspólna skala typów (A4) i remisy na szczycie\n\n"
        + _tabela(
            [
                "Wersja",
                *(f"Q4 2025: {NAZWY_TYPOW[t]} powyżej 0,99" for t in TYPY_ZDARZEN),
                *(f"Q1 2026: {NAZWY_TYPOW[t]} z priorytetem 1" for t in TYPY_ZDARZEN),
            ],
            wiersze,
        )
    )

    a5, a6 = w["a5_waskie_gardlo"], w["a6_domyslne_warstwy"]
    wiersze = [
        [NAZWY_TYPOW[t], a5["liczba_cech"][t], _l(a5["r2_q4"][t], 4), _l(a6["r2_q4"][t], 4)] for t in TYPY_ZDARZEN
    ]
    czesci.append(
        "### Tabela 6. Autoenkoder: liczba cech i R² odtworzenia w Q4 2025 (A5, A6)\n\n"
        + _tabela(
            ["Typ", "Liczba cech na wejściu", "R², warstwy 8, 4, 2 (`v2_ae`)", "R², warstwy 64, 32 (domyślne PyOD)"],
            wiersze,
        )
    )

    wiersze = [
        [NAZWY_TYPOW[t], *(_l(w["zdarzenia"][o].get(t, 0)) for o in ("uczenie", "q4_2025", "q1_2026"))]
        for t in TYPY_ZDARZEN
    ]
    czesci.append(
        "### Tabela 7. Zdarzenia w okresach\n\n"
        + _tabela(["Typ", "Uczenie (2024-01-01 – 2025-09-30)", "Q4 2025", "Q1 2026"], wiersze)
    )
    return "\n\n".join(czesci) + "\n"


def _wynik_tekst(kod: str, wersja: str, w: dict) -> str:
    if kod == "A1":
        return f"{_l(w['top100'][wersja]['zlapane'], 2)} wobec {_l(w['top100']['v0_reguly']['zlapane'], 2)}"
    if kod == "A2":
        return f"{_l(w['top100'][wersja]['zlapane'], 2)} wobec {_l(w['a2_linia_kwoty']['zlapane'], 2)}"
    if kod == "A3":
        return "; ".join(f"ziarno {z}: {_p(s['srednio'])}" for z, s in w["a3_ziarna"][wersja].items())
    if kod == "A4":
        return "; ".join(f"{NAZWY_TYPOW[t]} {_p(v, 2)}" for t, v in w["a4_kalibracja"][wersja].items())
    if kod == "A5":
        a5 = w["a5_waskie_gardlo"]
        return (
            f"warstwa {min(a5['warstwy'])} wobec {min(a5['liczba_cech'].values())}-"
            f"{max(a5['liczba_cech'].values())} cech; R² "
            + ", ".join(f"{NAZWY_TYPOW[t]} {_l(v, 4)}" for t, v in a5["r2_q4"].items())
        )
    a6, a5 = w["a6_domyslne_warstwy"]["r2_q4"], w["a5_waskie_gardlo"]["r2_q4"]
    return "; ".join(f"{NAZWY_TYPOW[t]} {_l(a6[t], 4)} wobec {_l(a5[t], 4)}" for t in TYPY_ZDARZEN)


if __name__ == "__main__":
    main()
