"""C2: kolejka analityka, eksploracja i comiesięczny retrening (Nadużycia v4, raport `docs/c2_kolejka.md`).

Uruchomienie z katalogu głównego (baza `glazurex.duckdb` z tabelami `cechy_zdarzen` i `cechy_grafu`, artefakty
`v4_kalibracja_typow` i modele `v4_retrening` z T = 2026-01-01, 2026-02-01, 2026-03-01):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_retrening.model --ocena
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_kolejka

Zapisuje `wyniki_c2_kolejka.json` obok i wypisuje tabele Markdown do raportu. Czyta bazę tylko do odczytu; bazy
operacyjnej (`ryzyko_operacje.duckdb`) nie dotyka: kolejki Q1 2026 składa w pamięci tym samym kodem co produkcja
(`ryzyko_bc/kolejka.wybierz`, `ryzyko_bc/decyzja.decyduj`).

Okres oceny: Q1 2026 (2026-01-01 - 2026-03-31, czas lokalny), etykiety `ryzyko_etykiety` w stanie na eksport
2026-09-30 (zbiór oceny z `evals/porownanie.py`; tylko do oceny). p z aktywnej wersji `v4_kalibracja_typow`, chyba że
napisano inaczej. Parametry decyzji (K, L, koszt przeglądu, 95 miejsc, 5 miejsc eksploracji) z
`ryzyko_bc/zalozenia.yaml` przez `parametry_decyzji`.

Reguła od 2026-12-09 (Robert Malinowski i Joanna Pietrzak; prowadzący): kolejka wypełnia wszystkie 95 miejsc po p × L,
warunek kosztu przeglądu (p × L × 0,92 > koszt przeglądu) tylko raportujemy, remis na granicy rozstrzyga surowy wynik
LightGBM (przed kalibracją), 5 miejsc dziennie zajmuje eksploracja: losowe zdarzenia spośród przepuszczonych.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisane w tym pliku przed pierwszym uruchomieniem. Przed ich
spisaniem widziałem już: krzywe dojrzałości etykiet z `docs/c2_dojrzalosc.md` (m.in. odsetek etykiet rat po 120 dniach
z raportu dojrzałości) i liczby etykiet w danych uczących modeli z retreningu (`artefakty.json`); nie widziałem
żadnej liczby z oceny na Q1 2026 ani kompletności etykiet z R4.

- D11. Surowy wynik dobrze rozstrzyga remis na granicy kolejki. Sprawdzian: nadużycia z etykietą w kolejce 95 dziennie
  po p × L (bez warunku kosztu) przy remisie rozstrzyganym surowym wynikiem wobec wartości oczekiwanej przy losowej
  kolejności wewnątrz remisu (linia bazowa) i wobec remisu rozstrzyganego czasem zdarzenia (reguła sprzed 2026-12-09).
  Próg: surowy wynik łapie mniej nadużyć niż wartość oczekiwana losu → obalił. Raportujemy też, ile miejsc dziennie
  rozstrzyga remis.
- E1. Eksploracja jest tania. Sprawdzian: kolejka 95 z rankingu + 5 losowych spośród przepuszczonych wobec kolejki 100
  z rankingu (ta sama reguła i remis); nadużycia z etykietą i ich wartość (`kwota_straty_pln`), dla 5 losowych jako
  wartość oczekiwana (5 × odsetek nadużyć wśród przepuszczonych danego dnia). Próg: kolejka z eksploracją ma o więcej
  niż 5% mniej nadużyć albo wartości niż kolejka 100 z rankingu → obalił.
- E2. Eksploracja daje etykiety spoza rankingu. Sprawdzian: oczekiwana liczba nadużyć z etykietą wśród 5 losowych
  dziennie w Q1 2026 i jej rozkład z 10 000 losowań (ziarno 0). Próg: wartość oczekiwana mniejsza niż 3 w kwartale
  (mniej niż jedna etykieta na miesiąc) → obalił.
- E3. Zgłoszeń z eksploracji nie da się odróżnić od zgłoszeń z rankingu po tym, co widzi analityk. Sprawdzian:
  regresja logistyczna (pola ekranu: logarytm kwoty, godzina, typ, rodzaj, metoda płatności) przewiduje
  „eksploracja” w kolejkach dni Q1 2026 złożonych kodem produkcji; AUC poza próbą w 5-krotnej walidacji krzyżowej
  z podziałem po dniach. Próg: AUC > 0,70 → obalił (ekran ich nie oznacza, ale treść je zdradza). Powodów i mini-grafu
  model nie dostaje (nie policzono ich dla wszystkich dni). E3a: API i strona kolejki nie wydają pól ukrytych
  (p, oczekiwana strata, eksploracja, miejsce w rankingu): testy `api/tests/test_kolejka.py`
  i `ui/tests/kolejka.test.tsx`.
- R1. Retrening nie widzi przyszłości. Sprawdzian: dla każdego T z oceny ostatnie zdarzenie w danych modelu, ostatnia
  data etykiety i ostatnia decyzja analityka zapisane w `artefakty.json` z danych, które model naprawdę dostał.
  Próg: zdarzenie nie starsze niż T − 120 dni, etykieta z dnia T albo później, decyzja z chwili T albo później → obalił.
- R2. Comiesięczny retrening nie pogarsza wyboru. Sprawdzian: złapane nadużycia w top 100 dziennie (miara
  `porownanie.py`) `v4_retrening` (modele z 2026-01-01, 02-01, 03-01, każdy dla swojego miesiąca) wobec
  `v4_kalibracja_typow` (jeden model, zdarzenia do 2025-09-30); różnica i 95% przedział z 1 000 losowań dni ze
  zwracaniem (ziarno 0). Próg: górna granica przedziału różnicy (retrening − v4) poniżej zera → obalił.
- R3. p z retreningu jest skalibrowane nie gorzej. Sprawdzian: Brier score na zdarzeniach Q1 2026. Próg: Brier
  retreningu większy niż 1,10 × Brier `v4_kalibracja_typow` → obalił.
- R4. 120 dni wystarcza, żeby etykiety w danych retreningu były prawie kompletne. Sprawdzian: dla każdego T z oceny
  odsetek etykiet znanych w dniu T wśród etykiet znanych w dniu eksportu, dla zdarzeń z okresu kalibracji (najmłodsze
  dane retreningu, 120-212 dni przed T) i z okresu uczenia, w typach nadużyć. Próg: w okresie kalibracji któregoś T
  mniej niż 95% (wszystkie typy razem) → obalił.
- M1. Codzienny raport dojrzałości liczy to samo co raport `docs/c2_dojrzalosc.md`. Sprawdzian: raport
  `ryzyko_bc/dojrzalosc.policz` z odcięciem 2026-09-30 wobec tabeli 4 z `wyniki_c2_dojrzalosc.json` (9 miesięcy:
  obserwowane, szacunek, przedział 90%, odsetek, który doszedł). Próg: jakakolwiek różnica → obalił.

Decyzji analityków z nowej kolejki jeszcze nie ma (kolejka działa od 2026-12-09, a dane kończą się 2026-09-30),
więc ich wpływu na retrening nie policzono; drogę decyzji do etykiet sprawdzają testy (`api/tests/test_retrening.py`).
"""

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.evals import c2_decyzja as c2d
from api.ai.fraud_model.evals.c2_dane import _na_json, tabela_md
from api.ai.fraud_model.evals.c2_reguly import DO, LOKALNY, OD
from api.ai.fraud_model.evals.porownanie import grupy_wyboru
from api.ai.fraud_model.versions.v4_kalibracja_typow import model as v4
from api.ai.fraud_model.versions.v4_retrening import model as retr
from api.contexts_boundaries.ryzyko_bc import decyzja as dec
from api.contexts_boundaries.ryzyko_bc import kolejka as kol
from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji, parametry_decyzji

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_kolejka.json"
WYNIKI_DOJRZALOSCI = KATALOG / "wyniki_c2_dojrzalosc.json"
ZIARNO, LOSOWANIA, LOSOWANIA_E2 = 0, 1_000, 10_000
PROG_E1, PROG_E2, PROG_E3, PROG_R3, PROG_R4 = 0.05, 3.0, 0.70, 1.10, 0.95
KOLUMNY_M1 = ("miesiac", "zdarzenia", "obserwowane", "szacunek", "przedzial_od", "przedzial_do", "doszlo_pct")


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# ----------------------------------------------------------------------------- dane


def p_i_wynik(con, cechy: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """p i surowy wynik obu wersji dla zdarzeń Q1 2026; retrening: model z ostatniego T przed miesiącem zdarzenia."""
    model = v4.Model.wczytaj()
    wynik = {
        "v4_kalibracja_typow": pd.DataFrame({"p": model.priorytet(cechy), "wynik_surowy": model.wynik_surowy(cechy)})
    }
    czesci = []
    miesiac = pd.to_datetime(cechy["czas_lokalny"]).dt.to_period("M")
    for okres in sorted(miesiac.unique()):
        t = okres.to_timestamp().date()
        m = retr.Model.wczytaj(t)
        if m.t != t:
            raise ValueError(f"Brak modelu z retreningu z T = {t} (jest {m.t}); uruchom model.py --ocena.")
        c = cechy[miesiac == okres]
        czesci.append(pd.DataFrame({"p": m.priorytet(c), "wynik_surowy": m.wynik_surowy(c), "T": str(t)}))
    wynik["v4_retrening"] = pd.concat(czesci).loc[cechy.index]
    return wynik


def z_p(baza: pd.DataFrame, pw: pd.DataFrame) -> pd.DataFrame:
    df = baza.merge(pw[["p", "wynik_surowy"]], left_on="id_zdarzenia", right_index=True, how="left")
    if df["p"].isna().any():
        raise ValueError("Brak p dla części zdarzeń.")
    return df


# ----------------------------------------------------------------------------- D11: remis na granicy


def remisy_na_granicy(df: pd.DataFrame, par: ParametryDecyzji) -> dict:
    """Dni, w których granicę 95 miejsc przecina grupa zdarzeń o tym samym p × L, i miejsca rozstrzygane remisem."""
    k = df[df["decyzja"] != "blokada"]
    dni, miejsca, w_grupie, nad_w_grupie = 0, 0, 0, 0
    for _, d in k.groupby("dzien"):
        wartosci = d["p_razy_l"].sort_values(ascending=False).to_numpy()
        if len(wartosci) <= par.kolejka_dziennie:
            continue
        granica = wartosci[par.kolejka_dziennie - 1]
        grupa = d[d["p_razy_l"] == granica]
        wolne = par.kolejka_dziennie - int((d["p_razy_l"] > granica).sum())
        if len(grupa) > wolne:
            dni += 1
            miejsca += wolne
            w_grupie += len(grupa)
            nad_w_grupie += int(grupa["z_etykieta"].sum())
    return {
        "dni_z_remisem_na_granicy": dni,
        "miejsca_rozstrzygane_remisem": miejsca,
        "miejsca_rozstrzygane_remisem_dziennie": round(miejsca / k["dzien"].nunique(), 2),
        "zdarzenia_w_remisach": w_grupie,
        "naduzycia_w_remisach": nad_w_grupie,
    }


def sprawdzian_d11(z: pd.DataFrame, par: ParametryDecyzji) -> dict:
    nowa = dec.decyduj(z, par)
    czas = dec.decyduj(z, par, remis="czas")
    szansa = c2d.oczekiwane_w_kolejce(nowa, par, "p_razy_l", warunek_kosztu=False)
    wynik = {
        "surowy_wynik": int(nowa.loc[nowa["decyzja"] == "kolejka", "z_etykieta"].sum()),
        "czas_zdarzenia": int(czas.loc[czas["decyzja"] == "kolejka", "z_etykieta"].sum()),
        "los_oczekiwane": round(float((szansa * nowa["z_etykieta"]).sum()), 2),
        "surowy_wynik_wartosc_pln": round(float(nowa.loc[nowa["decyzja"] == "kolejka", "wartosc"].sum()), 2),
        "czas_zdarzenia_wartosc_pln": round(float(czas.loc[czas["decyzja"] == "kolejka", "wartosc"].sum()), 2),
        "los_oczekiwane_wartosc_pln": round(float((szansa * nowa["wartosc"]).sum()), 2),
        **remisy_na_granicy(nowa, par),
    }
    wynik["obalil"] = bool(wynik["surowy_wynik"] < wynik["los_oczekiwane"])
    wynik["werdykt"] = _werdykt(wynik["obalil"])
    return wynik


def warunek_kosztu(nowa: pd.DataFrame, par: ParametryDecyzji) -> dict:
    """Ile miejsc kolejki zajmują zdarzenia, których przegląd się nie opłaca (tylko raport, decyzja z 2026-12-09)."""
    kolejka = nowa[nowa["decyzja"] == "kolejka"]
    nie = kolejka[~kolejka["oplaca_sie_przeglad"]]
    return {
        "kolejka": int(len(kolejka)),
        "nie_oplaca_sie": int(len(nie)),
        "nie_oplaca_sie_dziennie": round(len(nie) / kolejka["dzien"].nunique(), 2),
        "nie_oplaca_sie_naduzycia": int(nie["z_etykieta"].sum()),
        "nie_oplaca_sie_wartosc_pln": round(float(nie["wartosc"].sum()), 2),
        "nie_oplaca_sie_przeglady_wg_kosztu_pln": round(len(nie) * par.koszt_przegladu_pln, 2),
    }


# ----------------------------------------------------------------------------- E1-E3: eksploracja


def kolejki_dni(z: pd.DataFrame, cechy: pd.DataFrame, par: ParametryDecyzji) -> pd.DataFrame:
    """Kolejka każdego dnia (95 z rankingu + 5 z eksploracji) z `kolejka.wybierz`, ziarno dnia jak w produkcji."""
    listy = []
    for dzien, d in z.groupby("dzien"):
        lista = kol.wybierz(d.reset_index(drop=True), par, pd.Timestamp(dzien).date())
        listy.append(lista)
    wynik = pd.concat(listy, ignore_index=True)
    return wynik.merge(
        cechy[["kwota_pln", "rodzaj_zdarzenia", "metoda_platnosci"]], left_on="id_zdarzenia", right_index=True
    )


def sprawdzian_e1_e2(z: pd.DataFrame, par: ParametryDecyzji, listy: pd.DataFrame) -> tuple[dict, dict]:
    par100 = replace(par, kolejka_dziennie=par.kolejka_dziennie + par.eksploracja_dziennie, eksploracja_dziennie=0)
    sto = dec.decyduj(z, par100)
    nowa = dec.decyduj(z, par)
    w_rankingu = nowa[nowa["decyzja"] == "kolejka"]
    przep = nowa[nowa["decyzja"] == "przepusc"]
    dni = przep.groupby("dzien").agg(n=("id_zdarzenia", "size"), k=("z_etykieta", "sum"), w=("wartosc", "sum"))
    ile = np.minimum(par.eksploracja_dziennie, dni["n"].to_numpy())
    oczek_nad = float((ile * dni["k"] / dni["n"]).sum())
    oczek_wart = float((ile * dni["w"] / dni["n"]).sum())
    eksp = listy[listy["eksploracja"]]
    a_nad, a_wart = int(sto.loc[sto["decyzja"] == "kolejka", "z_etykieta"].sum()), float(
        sto.loc[sto["decyzja"] == "kolejka", "wartosc"].sum()
    )
    b_nad, b_wart = int(w_rankingu["z_etykieta"].sum()) + oczek_nad, float(w_rankingu["wartosc"].sum()) + oczek_wart
    e1 = {
        "kolejka_100_z_rankingu_naduzycia": a_nad,
        "kolejka_100_z_rankingu_wartosc_pln": round(a_wart, 2),
        "ranking_95_naduzycia": int(w_rankingu["z_etykieta"].sum()),
        "ranking_95_wartosc_pln": round(float(w_rankingu["wartosc"].sum()), 2),
        "miejsca_96_100_naduzycia": a_nad - int(w_rankingu["z_etykieta"].sum()),
        "eksploracja_oczekiwane_naduzycia": round(oczek_nad, 3),
        "eksploracja_oczekiwana_wartosc_pln": round(oczek_wart, 2),
        "eksploracja_ziarno_dnia_naduzycia": int(eksp["z_etykieta"].sum()),
        "eksploracja_ziarno_dnia_wartosc_pln": round(float(eksp["wartosc"].sum()), 2),
        "kolejka_z_eksploracja_naduzycia": round(b_nad, 3),
        "kolejka_z_eksploracja_wartosc_pln": round(b_wart, 2),
        "strata_naduzycia_pct": round(100 * (a_nad - b_nad) / a_nad, 2),
        "strata_wartosci_pct": round(100 * (a_wart - b_wart) / a_wart, 2),
    }
    e1["obalil"] = bool(e1["strata_naduzycia_pct"] > 100 * PROG_E1 or e1["strata_wartosci_pct"] > 100 * PROG_E1)
    e1["werdykt"] = _werdykt(e1["obalil"])
    los = (
        np.random.default_rng(ZIARNO)
        .hypergeometric(
            dni["k"].to_numpy(dtype=np.int64),
            (dni["n"] - dni["k"]).to_numpy(dtype=np.int64),
            ile.astype(np.int64),
            size=(LOSOWANIA_E2, len(dni)),
        )
        .sum(axis=1)
    )
    e2 = {
        "dni": int(len(dni)),
        "przepuszczone_dziennie": round(float(dni["n"].mean()), 1),
        "naduzycia_wsrod_przepuszczonych": int(dni["k"].sum()),
        "odsetek_naduzyc_wsrod_przepuszczonych_pct": round(100 * float(dni["k"].sum() / dni["n"].sum()), 4),
        "oczekiwane_w_kwartale": round(oczek_nad, 3),
        "srednia_losowan": round(float(los.mean()), 3),
        "p5": float(np.percentile(los, 5)),
        "p95": float(np.percentile(los, 95)),
        "szansa_zera_pct": round(100 * float((los == 0).mean()), 1),
        "ziarno_dnia_naduzycia": int(eksp["z_etykieta"].sum()),
        "dni_eksploracji_do_jednej_etykiety": round(len(dni) / oczek_nad, 0) if oczek_nad else None,
    }
    e2["obalil"] = bool(oczek_nad < PROG_E2)
    e2["werdykt"] = _werdykt(e2["obalil"])
    return e1, e2


def sprawdzian_e3(listy: pd.DataFrame) -> dict:
    x = pd.DataFrame(
        {
            "log_kwoty": np.log1p(listy["kwota_pln"].fillna(0).astype(float)),
            "godzina": pd.to_datetime(listy["czas_lokalny"]).dt.hour,
            "typ": listy["typ_zdarzenia"].astype(str),
            "rodzaj": listy["rodzaj_zdarzenia"].fillna("brak").astype(str),
            "metoda": listy["metoda_platnosci"].fillna("brak").astype(str),
        }
    )
    y = listy["eksploracja"].astype(int).to_numpy()
    grupy = pd.to_datetime(listy["dzien"]).dt.strftime("%Y-%m-%d").to_numpy()
    model = make_pipeline(
        make_column_transformer(
            (StandardScaler(), ["log_kwoty", "godzina"]),
            (OneHotEncoder(handle_unknown="ignore"), ["typ", "rodzaj", "metoda"]),
        ),
        LogisticRegression(max_iter=2000),
    )
    oof = np.zeros(len(y))
    for uczace, testowe in GroupKFold(n_splits=5).split(x, y, grupy):
        oof[testowe] = model.fit(x.iloc[uczace], y[uczace]).predict_proba(x.iloc[testowe])[:, 1]
    auc = float(roc_auc_score(y, oof))
    eksp, rank = listy[listy["eksploracja"]], listy[~listy["eksploracja"]]

    def udzialy(df: pd.DataFrame) -> dict:
        typ = df["typ_zdarzenia"] + df["metoda_platnosci"].fillna("").map(lambda m: f" {m}" if m else "")
        return {k: round(100 * v, 1) for k, v in typ.value_counts(normalize=True).sort_index().items()}

    wynik = {
        "zgloszenia": int(len(listy)),
        "z_eksploracji": int(len(eksp)),
        "auc_poza_proba": round(auc, 4),
        "auc_sama_kwota": round(float(roc_auc_score(y, -listy["kwota_pln"].fillna(0))), 4),
        "mediana_kwoty_eksploracja_pln": round(float(eksp["kwota_pln"].median()), 2),
        "mediana_kwoty_ranking_pln": round(float(rank["kwota_pln"].median()), 2),
        "udzialy_eksploracja_pct": udzialy(eksp),
        "udzialy_ranking_pct": udzialy(rank),
    }
    wynik["obalil"] = bool(auc > PROG_E3)
    wynik["werdykt"] = _werdykt(wynik["obalil"])
    return wynik


# ----------------------------------------------------------------------------- R1-R4: retrening


def sprawdzian_r1() -> dict:
    modele = retr.opis_artefaktow()["modele"]
    wiersze, obalil = [], False
    for t in [*retr.T_OCENY, *[d for d in retr.dostepne_t() if d not in retr.T_OCENY]]:
        m = modele[str(t)]
        granica = pd.Timestamp(t) - pd.Timedelta(days=retr.DNI_DOJRZALOSCI)
        ostatnie = pd.Timestamp(m["ostatnie_zdarzenie_w_danych_modelu"])
        etykieta = None if m["ostatnia_data_etykiety"] is None else date.fromisoformat(m["ostatnia_data_etykiety"])
        decyzja = m["ostatnia_decyzja_analityka"]
        zle = ostatnie >= granica or (etykieta is not None and etykieta >= t)
        zle = zle or (decyzja is not None and pd.Timestamp(decyzja) >= pd.Timestamp(t))
        obalil = obalil or (zle and t in retr.T_OCENY)
        wiersze.append(
            {
                "T": str(t),
                "granica_zdarzen": str(granica.date()),
                "ostatnie_zdarzenie": str(ostatnie),
                "ostatnia_etykieta": None if etykieta is None else str(etykieta),
                "ostatnia_decyzja_analityka": decyzja,
                "etykiety_uczenia": m["etykiety_uczenia"]["razem"],
                "etykiety_kalibracji": m["etykiety_kalibracji"]["razem"],
                "decyzje_oszustwo": m["etykiety_uczenia"]["decyzje_oszustwo"]
                + m["etykiety_kalibracji"]["decyzje_oszustwo"],
                "zdarzenia_uczenia": m["uczenie"]["zdarzenia"],
                "do_oceny": t in retr.T_OCENY,
                "naruszenie": bool(zle),
            }
        )
    return {"modele": wiersze, "obalil": obalil, "werdykt": _werdykt(obalil)}


def _dziennie_zlapane(zbior: pd.DataFrame, p: pd.Series) -> tuple[pd.Series, pd.Series, dict]:
    ranking = pd.DataFrame({"id_zdarzenia": p.index, "priorytet": p.to_numpy(), "blokada": False})
    g = grupy_wyboru(zbior, ranking)
    g["zlapane"] = g["frakcja"] * g["naduzycia"]
    g["zlapana_wartosc"] = g["frakcja"] * g["wartosc"]
    d = g.groupby("dzien")[["zlapane", "zlapana_wartosc"]].sum()
    return (
        d["zlapane"],
        d["zlapana_wartosc"],
        {
            "zlapane": round(float(d["zlapane"].sum()), 2),
            "recall": round(float(d["zlapane"].sum() / g["naduzycia"].sum()), 4),
            "recall_wartosc": round(float(d["zlapana_wartosc"].sum() / g["wartosc"].sum()), 4),
        },
    )


def _przedzial(roznica: np.ndarray) -> dict:
    los = np.random.default_rng(ZIARNO).integers(0, len(roznica), size=(LOSOWANIA, len(roznica)))
    sumy = roznica[los].sum(axis=1)
    return {
        "roznica": round(float(roznica.sum()), 2),
        "p2_5": round(float(np.percentile(sumy, 2.5)), 2),
        "p97_5": round(float(np.percentile(sumy, 97.5)), 2),
    }


def sprawdzian_r2_r3(baza: pd.DataFrame, p: dict[str, pd.DataFrame]) -> tuple[dict, dict]:
    zbior = baza[["id_zdarzenia", "dzien", "z_etykieta", "wartosc"]]
    a, aw, ma = _dziennie_zlapane(zbior, p["v4_retrening"]["p"])
    b, bw, mb = _dziennie_zlapane(zbior, p["v4_kalibracja_typow"]["p"])
    r2 = {
        "v4_retrening": ma,
        "v4_kalibracja_typow": mb,
        "roznica_zlapanych": _przedzial((a - b).to_numpy()),
        "roznica_wartosci_pln": _przedzial((aw - bw).to_numpy()),
    }
    r2["obalil"] = bool(r2["roznica_zlapanych"]["p97_5"] < 0)
    r2["werdykt"] = _werdykt(r2["obalil"])
    y = baza.set_index("id_zdarzenia")["z_etykieta"].astype(float)
    typ = baza.set_index("id_zdarzenia")["typ_zdarzenia"]
    r3 = {}
    for wersja, pw in p.items():
        pp = pw["p"].reindex(y.index)
        r3[wersja] = {
            "brier_e3": round(1000 * float(((pp - y) ** 2).mean()), 4),
            "suma_p": round(float(pp.sum()), 2),
            **{f"suma_p_{t}": round(float(pp[typ == t].sum()), 2) for t in sorted(typ.unique())},
        }
    r3["etykiety"] = {"razem": int(y.sum()), **{t: int(y[typ == t].sum()) for t in sorted(typ.unique())}}
    r3["iloraz_brier"] = round(r3["v4_retrening"]["brier_e3"] / r3["v4_kalibracja_typow"]["brier_e3"], 4)
    r3["obalil"] = bool(r3["iloraz_brier"] > PROG_R3)
    r3["werdykt"] = _werdykt(r3["obalil"])
    return r2, r3


ZAPYTANIE_R4 = f"""
SELECT coalesce(e.typ_naduzycia, 'razem') AS typ,
       count(*) AS etykiety_w_eksporcie,
       count(*) FILTER (WHERE e.data_etykiety < $t::DATE) AS znane_w_T
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
GROUP BY ROLLUP (e.typ_naduzycia)
ORDER BY typ = 'razem', typ
"""


def sprawdzian_r4(con) -> dict:
    wiersze, obalil = [], False
    for t in retr.T_OCENY:
        for okres, (od, do) in retr.okresy(t).items():
            df = con.execute(ZAPYTANIE_R4, {"t": str(t), "od": str(od), "do": str(do)}).df()
            for w in df.itertuples():
                pct = round(100 * w.znane_w_T / w.etykiety_w_eksporcie, 2)
                wiersze.append(
                    {
                        "T": str(t),
                        "okres": okres,
                        "od": str(od),
                        "do_wylacznie": str(do),
                        "typ": w.typ,
                        "etykiety_w_eksporcie": int(w.etykiety_w_eksporcie),
                        "znane_w_T": int(w.znane_w_T),
                        "znane_pct": pct,
                    }
                )
                if okres == "kalibracja" and w.typ == "razem" and pct < 100 * PROG_R4:
                    obalil = True
    return {"wiersze": wiersze, "obalil": obalil, "werdykt": _werdykt(obalil)}


# ----------------------------------------------------------------------------- M1: raport dojrzałości


def sprawdzian_m1(con) -> dict:
    from api.contexts_boundaries.ryzyko_bc import dojrzalosc

    etykiety, ekspozycja = dojrzalosc.dane_etykiet(con)
    puste = pd.DataFrame(columns=["miesiac", "decyzje_oszustwo", "decyzje_uczciwe"])
    raport = dojrzalosc.policz(etykiety, ekspozycja, date(2026, 9, 30), puste)["miesiace"]
    wzor = pd.DataFrame(json.loads(WYNIKI_DOJRZALOSCI.read_text(encoding="utf-8"))["4_stopa_szacowana"])
    a = raport[list(KOLUMNY_M1)].reset_index(drop=True)
    b = wzor[list(KOLUMNY_M1)].reset_index(drop=True)
    rozne = []
    if len(a) != len(b):
        rozne.append({"kolumna": "liczba miesięcy", "raport": len(a), "c2_dojrzalosc": len(b)})
    else:
        for i in range(len(a)):
            for k in KOLUMNY_M1:
                x, y = a.loc[i, k], b.loc[i, k]
                if k == "miesiac":
                    rowne = x == y
                elif pd.isna(x) or pd.isna(y):
                    rowne = pd.isna(x) and pd.isna(y)
                else:
                    rowne = float(x) == float(y)
                if not rowne:
                    rozne.append({"miesiac": a.loc[i, "miesiac"], "kolumna": k, "raport": x, "c2_dojrzalosc": y})
    return {
        "miesiace": int(len(a)),
        "porownane_komorki": int(len(a) * len(KOLUMNY_M1)),
        "roznice": json.loads(json.dumps(rozne, default=str)),
        "raport": _na_json(raport[list(KOLUMNY_M1) + ["stopa_szacowana_pct"]]),
        "obalil": bool(rozne),
        "werdykt": _werdykt(bool(rozne)),
    }


# ----------------------------------------------------------------------------- całość


def podsumowanie_reguly(z: pd.DataFrame, par: ParametryDecyzji) -> dict:
    nowa = dec.decyduj(z, par)
    d = c2d.dzienne(nowa, par)
    wynik = c2d.podsumowanie(nowa, d, par)
    return {k: v for k, v in wynik.items() if not isinstance(v, dict)}


def ocen(con) -> dict:
    par = parametry_decyzji(con)
    baza = c2d.zbior(con)
    cechy = v4.Model.wczytaj_cechy(con, OD, DO)
    p = p_i_wynik(con, cechy)
    z = z_p(baza, p["v4_kalibracja_typow"])
    nowa = dec.decyduj(z, par)
    listy = kolejki_dni(z, cechy, par)
    e1, e2 = sprawdzian_e1_e2(z, par, listy)
    r2, r3 = sprawdzian_r2_r3(baza, p)
    z_retr = z_p(baza, p["v4_retrening"])
    return {
        "okres": {"od": OD, "do_wylacznie": DO},
        "parametry": {
            "k_pln": round(par.k_pln, 2),
            "l_pln": {t: round(v, 2) for t, v in par.l_pln.items()},
            "koszt_przegladu_pln": round(par.koszt_przegladu_pln, 4),
            "skutecznosc": par.skutecznosc,
            "kolejka_dziennie": par.kolejka_dziennie,
            "eksploracja_dziennie": par.eksploracja_dziennie,
            "warunek_kosztu": par.warunek_kosztu,
            "remis": par.remis,
        },
        "regula_v4": podsumowanie_reguly(z, par),
        "regula_v4_retrening": podsumowanie_reguly(z_retr, par),
        "warunek_kosztu_tylko_raport": warunek_kosztu(nowa, par),
        "kolejki_q1": {
            "dni": int(listy["dzien"].nunique()),
            "zgloszenia": int(len(listy)),
            "z_eksploracji": int(listy["eksploracja"].sum()),
            "pozycje_eksploracji_srednio": round(float(listy.loc[listy["eksploracja"], "pozycja"].mean()), 1),
        },
        "sprawdziany": {
            "D11": sprawdzian_d11(z, par),
            "E1": e1,
            "E2": e2,
            "E3": sprawdzian_e3(listy),
            "R1": sprawdzian_r1(),
            "R2": r2,
            "R3": r3,
            "R4": sprawdzian_r4(con),
            "M1": sprawdzian_m1(con),
        },
    }


def tabele(w: dict) -> str:
    s = w["sprawdziany"]
    czesci = []
    czesci.append("### Reguła od 2026-12-09 na Q1 2026 (p z v4_kalibracja_typow i v4_retrening)\n")
    czesci.append(
        tabela_md(
            pd.DataFrame({"v4_kalibracja_typow": w["regula_v4"], "v4_retrening": w["regula_v4_retrening"]}).reset_index(
                names="miara"
            )
        )
    )
    czesci.append("\n### Warunek kosztu (tylko raport)\n")
    czesci.append(tabela_md(pd.DataFrame([w["warunek_kosztu_tylko_raport"]])))
    czesci.append("\n### D11\n")
    czesci.append(tabela_md(pd.DataFrame([{k: v for k, v in s["D11"].items() if k != "obalil"}])))
    for kod in ("E1", "E2", "E3"):
        czesci.append(f"\n### {kod}\n")
        pola = {k: v for k, v in s[kod].items() if k != "obalil" and not isinstance(v, dict)}
        czesci.append(tabela_md(pd.DataFrame({"miara": list(pola), "wartosc": [str(v) for v in pola.values()]})))
    czesci.append("\n### E3 udziały\n")
    czesci.append(
        tabela_md(
            pd.DataFrame({"eksploracja": s["E3"]["udzialy_eksploracja_pct"], "ranking": s["E3"]["udzialy_ranking_pct"]})
            .fillna(0)
            .reset_index(names="typ")
        )
    )
    czesci.append("\n### R1\n")
    czesci.append(tabela_md(pd.DataFrame(s["R1"]["modele"])))
    czesci.append("\n### R2\n")
    r2 = s["R2"]
    czesci.append(tabela_md(pd.DataFrame([{"wersja": k, **r2[k]} for k in ("v4_retrening", "v4_kalibracja_typow")])))
    czesci.append(
        tabela_md(pd.DataFrame([{"miara": k, **r2[k]} for k in ("roznica_zlapanych", "roznica_wartosci_pln")]))
    )
    czesci.append("\n### R3\n")
    czesci.append(
        tabela_md(
            pd.DataFrame({k: s["R3"][k] for k in ("v4_retrening", "v4_kalibracja_typow")}).reset_index(names="miara")
        )
    )
    czesci.append(f"etykiety: {s['R3']['etykiety']}; iloraz Brier: {s['R3']['iloraz_brier']}")
    czesci.append("\n### R4\n")
    czesci.append(tabela_md(pd.DataFrame(s["R4"]["wiersze"])))
    czesci.append("\n### M1\n")
    czesci.append(tabela_md(pd.DataFrame(s["M1"]["raport"])))
    czesci.append(f"różnice: {s['M1']['roznice']}")
    czesci.append("\n### Werdykty\n")
    czesci.append("\n".join(f"- {k}: {v['werdykt']}" for k, v in s.items()))
    return "\n".join(czesci)


def main() -> None:
    con = polacz()
    try:
        wyniki = ocen(con)
    finally:
        con.close()
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(tabele(wyniki))
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}")


if __name__ == "__main__":
    main()
