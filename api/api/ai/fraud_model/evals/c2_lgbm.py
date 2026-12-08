"""Sprawdziany i tabele raportu docs/c2_lgbm.md: Nadużycia v3, LightGBM (`versions/v3_lgbm`), wdrożenie w dniu T.

Uruchomienie z katalogu głównego repozytorium, gdy są tabela `cechy_zdarzen`, zapisane artefakty `v3_lgbm` i aktualne
`wyniki_porownanie.json` i `wyniki_c2_anomalie.json`:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_lgbm

Skrypt czyta bazę tylko do odczytu, uczy od nowa dwa modele do sprawdzianu L4 (nie zapisuje ich) i zapisuje wyniki do
`wyniki_c2_lgbm.json`, a tabele raportu do `tabele_c2_lgbm.md`. Okresy (czas lokalny) i dzień wdrożenia T = 2026-01-01
opisuje `versions/v3_lgbm/model.py`. Kolejka z samej kwoty (linia bazowa z polecenia) to 100 zdarzeń dziennie
o najwyższym percentylu kwoty wśród zdarzeń uczących (2024-01-01 - 2025-06-30) tego samego typu.

Sprawdziany zapisane 2026-12-08 przed pierwszym uruchomieniem tego skryptu i przed dodaniem `v3_lgbm` do
`porownanie.py`. Wcześniej oglądałem tylko wyniki obu wariantów na okresie kalibracji (wybór wariantu w
`versions/v3_lgbm/model.py`: próbkowanie 176 złapanych, wagi klas 157 z 233), a na Q1 2026 i wrześniu 2026 nic.
Sprawdziany T1 i T2 (wartość oczekiwana, lepiej niż 100 losowych zdarzeń dziennie) liczy `porownanie.py`.
L0. Symulacja nie widzi przyszłości: zdarzenia uczące leżą w [2024-01-01, 2025-07-01), kalibracji w [2025-07-01,
    2025-10-01), a model użył tylko etykiet z `data_etykiety` < T. Sprawdzian: liczby zdarzeń i nadużyć zapisane
    w artefaktach wobec liczb policzonych tu z bazy dla tych okresów i etykiet sprzed T. Obala: którakolwiek różnica.
L1. v3 łapie w top 100 dziennie w Q1 2026 więcej nadużyć niż kolejka z samej kwoty. Obala: złapane nie więcej niż
    kolejka kwoty.
L2. Uczenie na etykietach daje więcej niż najlepsza dotychczasowa wersja (Nadużycia v2, autoenkoder: 82 z 225).
    Obala: złapane nie więcej niż 82.
L3. Skalibrowany priorytet to prawdopodobieństwo: wśród zdarzeń wybranych w top 100 dziennie w Q1 2026 suma
    priorytetów przewiduje liczbę złapanych nadużyć. Obala: złapane poza przedziałem suma ± 1,96 odchylenia
    standardowego (odchylenie = pierwiastek z sumy p(1 − p)).
L4. Kolejka nie zależy od ziarna (próbka uczciwych zdarzeń i losowanie wierszy w drzewach). Sprawdzian: wybrany
    wariant uczony od nowa z ziarnem 1 i 2 (te same dane i parametry) wobec zapisanego modelu z ziarnem 0: odsetek
    wspólnych zdarzeń w top 100 każdego dnia okresu kalibracji, uśredniony po dniach. Obala: średnio mniej niż 70%
    dla któregokolwiek ziarna. (Kalibracja, a nie Q4 2025, bo Q4 2025 to embargo.)
L5. „Ewaluacja na wczoraj” zaniża precyzję, bo etykiety ostatnich tygodni jeszcze nie doszły. Sprawdzian na okresie,
    dla którego znamy prawdę: precyzja top 100 dziennie w marcu 2026 z etykietami znanymi 2026-03-31 wobec precyzji
    z etykietami z eksportu. Obala: precyzja „na wczoraj” co najmniej 80% precyzji z etykietami z eksportu.
L6. Korekta krzywymi dojrzałości (`evals/c2_dojrzalosc.py`) odtwarza prawdziwą precyzję. Kompletność wybranych
    zdarzeń = średnia F_typ(dzień odcięcia − dzień zdarzenia) ważona priorytetem (oczekiwanym nadużyciem), po
    zdarzeniach, które mogą mieć etykietę (zamówienia BLIK, kartą i na raty, zwroty, operacje punktowe); krzywe
    z wiedzy dostępnej w dniu odcięcia (`c2_dojrzalosc.szacuj`). Precyzja skorygowana = precyzja obserwowana /
    kompletność. Sprawdzian: marzec 2026 na 2026-03-31 wobec precyzji z etykietami z eksportu. Obala: różnica większa
    niż 30% precyzji z etykietami z eksportu.

Celowy błąd z polecenia: ten sam model oceniony na wrześniu 2026 (2026-09-01 - 2026-09-30) z etykietami z eksportu,
czyli najwyżej 29 dni po zdarzeniu. Wynik trafia do `evals/porownanie.md` jako „ewaluacja na wczoraj - błędna”, obok
precyzji skorygowanej z L6 (szacunek; dla września prawdy jeszcze nie znamy).
"""

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.anomalie_typow import percentyl
from api.ai.fraud_model.base import TYPY_ZDARZEN
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy
from api.ai.fraud_model.evals import c2_dojrzalosc
from api.ai.fraud_model.evals.c2_dane import tabela_md
from api.ai.fraud_model.evals.porownanie import DO, OD, TOP_N, grupy_wyboru, miary, zbior_oceny
from api.ai.fraud_model.versions.v0_reguly import model as v0_reguly
from api.ai.fraud_model.versions.v3_lgbm import model as v3

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_lgbm.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_lgbm.md"
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"
WYNIKI_ANOMALII = KATALOG / "wyniki_c2_anomalie.json"

WRZESIEN = ("2026-09-01", "2026-10-01")
MARZEC = ("2026-03-01", "2026-04-01")
MARZEC_ODCIECIE = date(2026, 3, 31)
ZIARNA_L4 = (1, 2)
PROG_L2 = 82.0
PROG_L4 = 0.70
PROG_L5 = 0.80
PROG_L6 = 0.30


def ranking(priorytet: pd.Series) -> pd.DataFrame:
    return pd.DataFrame({"id_zdarzenia": priorytet.index, "priorytet": priorytet.to_numpy(), "blokada": False})


def priorytet_kwoty(uczace: pd.DataFrame, cechy: pd.DataFrame) -> pd.Series:
    """Kolejka z samej kwoty: percentyl kwoty zdarzenia wśród zdarzeń uczących tego samego typu."""
    wynik = pd.Series(np.nan, index=cechy.index, name="priorytet", dtype="float64")
    for typ in TYPY_ZDARZEN:
        wzor = np.sort(uczace.loc[uczace["typ_zdarzenia"] == typ, "kwota_pln"].to_numpy())
        maska = (cechy["typ_zdarzenia"] == typ).to_numpy()
        wynik[maska] = percentyl(wzor, cechy.loc[maska, "kwota_pln"].to_numpy())
    return wynik


def wybrane(zbior: pd.DataFrame, rank: pd.DataFrame) -> pd.DataFrame:
    """Zdarzenia z frakcją wyboru > 0 w top 100 dziennie (frakcja < 1 tylko w remisie na granicy)."""
    g = grupy_wyboru(zbior, rank)
    zd = zbior.merge(rank, on="id_zdarzenia").merge(
        g[["dzien", "blokada", "priorytet", "frakcja"]], on=["dzien", "blokada", "priorytet"]
    )
    return zd[zd["frakcja"] > 0]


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
            "wybrane": round(float(t["frakcja"].sum()), 2),
            "zlapane": round(float((t["frakcja"] * t["z_etykieta"]).sum()), 2),
        }
    return wynik


def wspolne_top(a: pd.Series, b: pd.Series, cechy: pd.DataFrame, n: int = TOP_N) -> dict:
    """Średni po dniach odsetek wspólnych zdarzeń w dwóch kolejkach top n dziennie (remis: numer zdarzenia)."""

    def top(p: pd.Series) -> pd.DataFrame:
        df = pd.DataFrame(
            {"dzien": cechy["czas_lokalny"].dt.date.to_numpy(), "p": p.reindex(cechy.index).to_numpy()},
            index=cechy.index,
        ).reset_index()
        df = df.sort_values(["dzien", "p", "id_zdarzenia"], ascending=[True, False, True])
        return df.groupby("dzien").head(n)

    ta, tb = top(a), top(b)
    wspolne = []
    for dzien, grupa in ta.groupby("dzien"):
        druga = set(tb.loc[tb["dzien"] == dzien, "id_zdarzenia"])
        wspolne.append(len(set(grupa["id_zdarzenia"]) & druga) / len(grupa))
    return {"dni": len(wspolne), "srednio": round(float(np.mean(wspolne)), 4), "najmniej": round(min(wspolne), 4)}


def grupa_etykiety(cechy: pd.DataFrame) -> pd.Series:
    """Grupa zdarzeń z możliwą etykietą danego typu (jak w `c2_dojrzalosc`); None: zamówienia przelew i pobranie."""
    metoda = cechy["metoda_platnosci"].where(cechy["metoda_platnosci"].isin(["blik", "karta", "raty"]))
    grupa = cechy["typ_zdarzenia"].where(cechy["typ_zdarzenia"] != "zamowienie", metoda)
    return grupa.where(grupa.notna(), None)


def kompletnosc_wybranych(wyb: pd.DataFrame, cechy: pd.DataFrame, krzywe: dict, odciecie: date) -> dict:
    """Oczekiwana część etykiet wybranych zdarzeń, która doszła do odcięcia (waga: frakcja × priorytet)."""
    grupy = wyb["id_zdarzenia"].map(grupa_etykiety(cechy))
    dni = (pd.Timestamp(odciecie) - pd.to_datetime(wyb["dzien"])).dt.days.to_numpy()
    waga = (wyb["frakcja"] * wyb["priorytet"]).to_numpy()
    f = np.zeros(len(wyb))
    znana = np.zeros(len(wyb), dtype=bool)
    for typ, k in krzywe.items():
        maska = (grupy == typ).to_numpy()
        if k is None or not maska.any():
            continue
        f[maska] = k["F"][np.clip(dni[maska], 0, len(k["F"]) - 1)]
        znana[maska] = True
    if (grupy.notna().to_numpy() & ~znana).any():
        raise ValueError("Wybrane zdarzenie z grupy bez krzywej dojrzałości: korekta niepełna.")
    return {
        "kompletnosc": round(float((waga * f).sum() / waga[znana].sum()), 4),
        "waga_bez_grupy_pct": round(float(100 * waga[~znana].sum() / waga.sum()), 2),
    }


def ocena_okresu(zbior: pd.DataFrame, rank: pd.DataFrame) -> dict:
    m = miary(grupy_wyboru(zbior, rank))
    return {k: m[k] for k in ("dni", "zdarzenia", "naduzycia", "wybrane", "zlapane", "recall", "precyzja")} | {
        "recall_wartosc": m["recall_wartosc"]
    }


def main() -> None:
    porownanie = json.loads(WYNIKI_POROWNANIA.read_text(encoding="utf-8"))
    anomalie = json.loads(WYNIKI_ANOMALII.read_text(encoding="utf-8"))
    if "v3_lgbm" not in porownanie["wersje"]:
        raise ValueError("Brak v3_lgbm w wyniki_porownanie.json: najpierw uruchom porownanie.py.")
    opis = json.loads((v3.Model.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
    model = v3.Model.wczytaj()
    odrzucony = v3.Model.wczytaj("wariant_odrzucony.joblib")
    con = polacz()
    try:
        uczace = wczytaj_cechy(con, *v3.OKRES_UCZENIA)
        y_uczace = v3.etykiety_znane(con, *v3.OKRES_UCZENIA)
        kalibracja = wczytaj_cechy(con, *v3.OKRES_KALIBRACJI)
        y_kalibracja = v3.etykiety_znane(con, *v3.OKRES_KALIBRACJI)
        etykiety_po_t = con.execute(f"""
            SELECT CASE WHEN {v3.LOKALNY} < TIMESTAMP '{v3.OKRES_UCZENIA[1]}' THEN 'uczenie'
                        ELSE 'kalibracja' END AS zbior,
                   r.typ_zdarzenia,
                   count(*) FILTER (WHERE e.data_etykiety < DATE '{v3.T}') AS przed_T,
                   count(*) FILTER (WHERE e.data_etykiety >= DATE '{v3.T}') AS od_T
            FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
            WHERE {v3.LOKALNY} >= TIMESTAMP '{v3.OKRES_UCZENIA[0]}'
              AND {v3.LOKALNY} < TIMESTAMP '{v3.OKRES_KALIBRACJI[1]}'
            GROUP BY 1, 2 ORDER BY 1 DESC, 2
            """).df()
        zbior_kal = zbior_oceny(con, *v3.OKRES_KALIBRACJI, etykiety_przed=v3.T)
        q1 = wczytaj_cechy(con, OD, DO)
        zbior_q1 = zbior_oceny(con)
        wrz = wczytaj_cechy(con, *WRZESIEN)
        zbior_wrz = zbior_oceny(con, *WRZESIEN)
        mar = wczytaj_cechy(con, *MARZEC)
        zbior_mar_eksport = zbior_oceny(con, *MARZEC)
        zbior_mar_wczoraj = zbior_oceny(con, *MARZEC, etykiety_przed="2026-04-01")
        rank_v0_wrz = v0_reguly.priorytety(con, *WRZESIEN)
        et = con.execute(c2_dojrzalosc.ZAPYTANIA["etykiety"]).df()
        ek = con.execute(c2_dojrzalosc.ZAPYTANIA["ekspozycja"]).df()
    finally:
        con.close()
    for df in (et, ek):
        df["dzien"] = pd.to_datetime(df["dzien"]).dt.date
    et["data_etykiety"] = pd.to_datetime(et["data_etykiety"]).dt.date

    wyniki: dict = {"okresy": {k: getattr(v3, k) for k in ("T", "OKRES_UCZENIA", "OKRES_KALIBRACJI", "EMBARGO")}}
    wyniki["wybor_wariantu"] = opis["wybor_wariantu"]
    wyniki["kalibracja_platta"] = {w: v["kalibracja"] for w, v in opis["warianty"].items()}

    # L0: zbiory i etykiety.
    wyniki["l0"] = {
        "uczenie": {
            "zdarzenia_baza": int(len(uczace)),
            "naduzycia_przed_T_baza": int(y_uczace.sum()),
            "od": str(uczace["czas_lokalny"].min()),
            "do": str(uczace["czas_lokalny"].max()),
            "zdarzenia_artefakty": opis["warianty"][model.wariant]["uczenie"]["zdarzenia"],
            "naduzycia_artefakty": opis["warianty"][model.wariant]["uczenie"]["naduzycia"],
        },
        "kalibracja": {
            "zdarzenia_baza": int(len(kalibracja)),
            "naduzycia_przed_T_baza": int(y_kalibracja.sum()),
            "od": str(kalibracja["czas_lokalny"].min()),
            "do": str(kalibracja["czas_lokalny"].max()),
            "zdarzenia_artefakty": opis["warianty"][model.wariant]["kalibracja"]["zdarzenia"],
            "naduzycia_artefakty": opis["warianty"][model.wariant]["kalibracja"]["naduzycia"],
        },
        "etykiety_wedlug_T": etykiety_po_t.to_dict(orient="records"),
        "zdarzenia_wedlug_typu": {
            "uczenie": uczace["typ_zdarzenia"].value_counts().to_dict(),
            "kalibracja": kalibracja["typ_zdarzenia"].value_counts().to_dict(),
        },
    }
    kompletnosc_t = c2_dojrzalosc.szacuj(et, ek, date(2025, 12, 31))["miesiace"]
    wyniki["kalibracja_kompletnosc_w_T"] = kompletnosc_t[kompletnosc_t["miesiac"].between("2025-07", "2025-09")][
        ["miesiac", "obserwowane_policzonych_typow", "szacunek", "doszlo_pct"]
    ].to_dict(orient="records")

    # Q1 2026: v3 (z porownanie.py), wariant odrzucony, kolejka kwoty; v0 i v2_ae z wyników porównania.
    p_q1 = model.priorytet(q1)
    rank_kwoty_q1 = ranking(priorytet_kwoty(uczace, q1))
    wyniki["q1"] = {
        "v3_lgbm": porownanie["wersje"]["v3_lgbm"]["miary"],
        "v3_odrzucony": miary(grupy_wyboru(zbior_q1, ranking(odrzucony.priorytet(q1)))),
        "kolejka_kwoty": miary(grupy_wyboru(zbior_q1, rank_kwoty_q1)),
        **{w: porownanie["wersje"][w]["miary"] for w in ("v0_reguly", "v2_if", "v2_ae", "v2_hybryda")},
    }
    wyniki["q1_t1_t2"] = porownanie["wersje"]["v3_lgbm"]["sprawdziany"]
    wyniki["kalibracja_okres"] = {
        "v3_lgbm": opis["wybor_wariantu"]["miary_kalibracji"][model.wariant],
        "v3_odrzucony": opis["wybor_wariantu"]["miary_kalibracji"][odrzucony.wariant],
        "kolejka_kwoty": miary(grupy_wyboru(zbior_kal, ranking(priorytet_kwoty(uczace, kalibracja)))),
    }
    wyniki["q1_wedlug_typu"] = {
        "v3_lgbm": wedlug_typu(zbior_q1, q1, ranking(p_q1)),
        "v3_odrzucony": wedlug_typu(zbior_q1, q1, ranking(odrzucony.priorytet(q1))),
        "kolejka_kwoty": wedlug_typu(zbior_q1, q1, rank_kwoty_q1),
        "v0_reguly": anomalie["wedlug_typu"]["v0_reguly"],
        "v2_ae": anomalie["wedlug_typu"]["v2_ae"],
    }
    wyniki["kalibracja_wedlug_typu"] = {
        "v3_lgbm": wedlug_typu(zbior_kal, kalibracja, ranking(model.priorytet(kalibracja))),
        "v3_odrzucony": wedlug_typu(zbior_kal, kalibracja, ranking(odrzucony.priorytet(kalibracja))),
    }
    wyniki["waznosc_cech"] = model.waznosc_cech()

    # L3: kalibracja prawdopodobieństw w top 100 Q1 2026.
    wyb_q1 = wybrane(zbior_q1, ranking(p_q1))
    oczek = float((wyb_q1["frakcja"] * wyb_q1["priorytet"]).sum())
    odch = float(np.sqrt((wyb_q1["frakcja"] * wyb_q1["priorytet"] * (1 - wyb_q1["priorytet"])).sum()))
    zlapane_q1 = float((wyb_q1["frakcja"] * wyb_q1["z_etykieta"]).sum())
    wyniki["l3"] = {
        "zlapane": round(zlapane_q1, 2),
        "suma_priorytetow": round(oczek, 2),
        "odchylenie": round(odch, 2),
        "od": round(oczek - 1.96 * odch, 2),
        "do": round(oczek + 1.96 * odch, 2),
        "wszystkie_q1_suma_priorytetow": round(float(p_q1.sum()), 2),
        "wszystkie_q1_naduzycia": int(zbior_q1["z_etykieta"].sum()),
    }

    # L4: ziarna na okresie kalibracji.
    p0_kal = model.priorytet(kalibracja)
    wyniki["l4"] = {}
    for ziarno in ZIARNA_L4:
        inny = v3.Model(ziarno=ziarno, wariant=model.wariant).dopasuj(uczace, y_uczace)
        p_inny = inny.wynik(kalibracja)
        wyniki["l4"][str(ziarno)] = wspolne_top(p0_kal, p_inny, kalibracja) | {
            "zlapane_kalibracja": miary(grupy_wyboru(zbior_kal, ranking(p_inny)))["zlapane"]
        }

    # L5 i L6: marzec 2026 „na wczoraj” (etykiety znane 2026-03-31) wobec etykiet z eksportu.
    p_mar = model.priorytet(mar)
    rank_mar = ranking(p_mar)
    krzywe_mar = c2_dojrzalosc.szacuj(et, ek, MARZEC_ODCIECIE)["krzywe"]
    kompl_mar = kompletnosc_wybranych(wybrane(zbior_mar_wczoraj, rank_mar), mar, krzywe_mar, MARZEC_ODCIECIE)
    mar_eksport, mar_wczoraj = ocena_okresu(zbior_mar_eksport, rank_mar), ocena_okresu(zbior_mar_wczoraj, rank_mar)
    rank_kwoty_mar = ranking(priorytet_kwoty(uczace, mar))
    wyniki["marzec"] = {
        "v3_eksport": mar_eksport,
        "v3_na_wczoraj": mar_wczoraj,
        "kolejka_kwoty_eksport": ocena_okresu(zbior_mar_eksport, rank_kwoty_mar),
        "kolejka_kwoty_na_wczoraj": ocena_okresu(zbior_mar_wczoraj, rank_kwoty_mar),
        "kompletnosc_wybranych": kompl_mar,
        "precyzja_skorygowana": round(mar_wczoraj["precyzja"] / kompl_mar["kompletnosc"], 5),
    }

    # Celowy błąd: wrzesień 2026 z etykietami z eksportu.
    p_wrz = model.priorytet(wrz)
    rank_wrz = ranking(p_wrz)
    krzywe_eksport = c2_dojrzalosc.szacuj(et, ek, c2_dojrzalosc.EKSPORT)["krzywe"]
    kompl_wrz = kompletnosc_wybranych(wybrane(zbior_wrz, rank_wrz), wrz, krzywe_eksport, c2_dojrzalosc.EKSPORT)
    wrz_v3 = miary(grupy_wyboru(zbior_wrz, rank_wrz))
    wyniki["wrzesien"] = {
        "v3_lgbm": wrz_v3,
        "kolejka_kwoty": miary(grupy_wyboru(zbior_wrz, ranking(priorytet_kwoty(uczace, wrz)))),
        "v0_reguly": miary(grupy_wyboru(zbior_wrz, rank_v0_wrz)),
        "kompletnosc_wybranych": kompl_wrz,
        "precyzja_skorygowana": round(wrz_v3["precyzja"] / kompl_wrz["kompletnosc"], 5),
        "suma_priorytetow_wybranych": round(float(wybrane(zbior_wrz, rank_wrz)["priorytet"].sum()), 2),
        "wedlug_typu": wedlug_typu(zbior_wrz, wrz, rank_wrz),
    }

    wyniki["sprawdziany"] = werdykty(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


def werdykty(w: dict) -> list[dict]:
    def wpis(id_: str, obalil: bool, wynik: str) -> dict:
        return {"id": id_, "obalil": bool(obalil), "werdykt": "obalił" if obalil else "nie obalił", "wynik": wynik}

    l0 = w["l0"]
    rozne = [
        f"{z}: {k}"
        for z in ("uczenie", "kalibracja")
        for k, a, b in (
            ("zdarzenia", l0[z]["zdarzenia_baza"], l0[z]["zdarzenia_artefakty"]),
            ("nadużycia", l0[z]["naduzycia_przed_T_baza"], l0[z]["naduzycia_artefakty"]),
        )
        if a != b
    ]
    okresy_ok = l0["uczenie"]["do"] < v3.OKRES_UCZENIA[1] and v3.OKRES_KALIBRACJI[0] <= l0["kalibracja"]["od"]
    okresy_ok = okresy_ok and l0["kalibracja"]["do"] < v3.OKRES_KALIBRACJI[1]
    q1 = w["q1"]
    l3 = w["l3"]
    l4 = w["l4"]
    mar = w["marzec"]
    l5 = mar["v3_na_wczoraj"]["precyzja"] / mar["v3_eksport"]["precyzja"]
    l6 = abs(mar["precyzja_skorygowana"] - mar["v3_eksport"]["precyzja"]) / mar["v3_eksport"]["precyzja"]
    return [
        wpis("L0", bool(rozne) or not okresy_ok, f"różnice: {rozne or 'brak'}; okresy zgodne: {okresy_ok}"),
        wpis(
            "L1",
            q1["v3_lgbm"]["zlapane"] <= q1["kolejka_kwoty"]["zlapane"],
            f"{q1['v3_lgbm']['zlapane']} wobec {q1['kolejka_kwoty']['zlapane']} (kolejka kwoty)",
        ),
        wpis("L2", q1["v3_lgbm"]["zlapane"] <= PROG_L2, f"{q1['v3_lgbm']['zlapane']} wobec {PROG_L2} (v2_ae)"),
        wpis(
            "L3",
            not (l3["od"] <= l3["zlapane"] <= l3["do"]),
            f"złapane {l3['zlapane']}, suma priorytetów {l3['suma_priorytetow']} (przedział {l3['od']}-{l3['do']})",
        ),
        wpis(
            "L4",
            any(s["srednio"] < PROG_L4 for s in l4.values()),
            "; ".join(f"ziarno {z}: {s['srednio']}" for z, s in l4.items()),
        ),
        wpis("L5", l5 >= PROG_L5, f"precyzja na wczoraj / z eksportu = {l5:.4f}"),
        wpis("L6", l6 > PROG_L6, f"|skorygowana − z eksportu| / z eksportu = {l6:.4f}"),
    ]


def _pct(x: float, miejsca: int = 2) -> str:
    return f"{100 * x:.{miejsca}f}".replace(".", ",") + "%"


def tabele(w: dict) -> str:
    """Tabele Markdown do raportu (liczby w polskim zapisie)."""
    wiersze = []

    def tab(tytul: str, df: pd.DataFrame) -> None:
        wiersze.extend([f"### {tytul}", "", tabela_md(df), ""])

    tab("sprawdziany", pd.DataFrame(w["sprawdziany"]).drop(columns="obalil"))
    nazwy = {
        "v3_lgbm": "v3 (wybrany wariant)",
        "v3_odrzucony": "v3 (wariant odrzucony)",
        "kolejka_kwoty": "kolejka z samej kwoty",
        "v0_reguly": "v0 RULES-22",
        "v2_if": "v2 Isolation Forest",
        "v2_ae": "v2 autoenkoder",
        "v2_hybryda": "v2 hybryda",
    }

    def okres(slownik: dict) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "wersja": nazwy.get(k, k),
                    "naduzycia": m["naduzycia"],
                    "wybrane": m["wybrane"],
                    "zlapane": m["zlapane"],
                    "recall": _pct(m["recall"], 1),
                    "precyzja": _pct(m["precyzja"]),
                    "recall_wartosc": _pct(m["recall_wartosc"], 1),
                }
                for k, m in slownik.items()
            ]
        )

    tab("kalibracja 2025-07 – 2025-09 (etykiety sprzed T)", okres(w["kalibracja_okres"]))
    tab("Q1 2026 (etykiety z eksportu)", okres(w["q1"]))
    tab(
        "wrzesień 2026 (etykiety z eksportu, błędna)", okres({k: w["wrzesien"][k] for k in nazwy if k in w["wrzesien"]})
    )
    for nazwa, klucz in (
        ("Q1 2026 według typu", "q1_wedlug_typu"),
        ("kalibracja według typu", "kalibracja_wedlug_typu"),
    ):
        tab(
            nazwa,
            pd.DataFrame(
                [
                    {"wersja": nazwy.get(k, k), "typ": typ, **{c: t[c] for c in ("naduzycia", "wybrane", "zlapane")}}
                    for k, typy in w[klucz].items()
                    for typ, t in typy.items()
                ]
            ),
        )
    tab(
        "wrzesień 2026 według typu (v3)",
        pd.DataFrame([{"typ": typ, **t} for typ, t in w["wrzesien"]["wedlug_typu"].items()]),
    )
    tab("l3", pd.DataFrame([w["l3"]]))
    tab("l4", pd.DataFrame([{"ziarno": z, **s} for z, s in w["l4"].items()]))
    mar = w["marzec"]
    tab(
        "marzec 2026: na wczoraj wobec eksportu",
        okres(
            {
                f"{k}": mar[k]
                for k in ("v3_eksport", "v3_na_wczoraj", "kolejka_kwoty_eksport", "kolejka_kwoty_na_wczoraj")
            }
        ),
    )
    tab(
        "korekta dojrzałości",
        pd.DataFrame(
            [
                {
                    "okres": "marzec 2026 na 2026-03-31",
                    **mar["kompletnosc_wybranych"],
                    "precyzja_obserwowana": _pct(mar["v3_na_wczoraj"]["precyzja"]),
                    "precyzja_skorygowana": _pct(mar["precyzja_skorygowana"]),
                    "precyzja_z_eksportu": _pct(mar["v3_eksport"]["precyzja"]),
                },
                {
                    "okres": "wrzesień 2026 na 2026-09-30",
                    **w["wrzesien"]["kompletnosc_wybranych"],
                    "precyzja_obserwowana": _pct(w["wrzesien"]["v3_lgbm"]["precyzja"]),
                    "precyzja_skorygowana": _pct(w["wrzesien"]["precyzja_skorygowana"]),
                    "precyzja_z_eksportu": "nie policzono (prawda jeszcze nie znana)",
                },
            ]
        ),
    )
    tab("kompletność etykiet kalibracji w dniu T (bez punktów)", pd.DataFrame(w["kalibracja_kompletnosc_w_T"]))
    tab("etykiety uczenia i kalibracji wobec T", pd.DataFrame(w["l0"]["etykiety_wedlug_T"]))
    tab("l0", pd.DataFrame([{"zbior": z, **w["l0"][z]} for z in ("uczenie", "kalibracja")]))
    tab(
        "zdarzenia według typu",
        pd.DataFrame([{"zbior": z, **t} for z, t in w["l0"]["zdarzenia_wedlug_typu"].items()]),
    )
    tab("kalibracja Platta", pd.DataFrame([{"wariant": k, **v} for k, v in w["kalibracja_platta"].items()]))
    tab("ważność cech (gain)", pd.DataFrame([{"cecha": k, "gain": v} for k, v in w["waznosc_cech"].items()]))
    return "\n".join(wiersze)


if __name__ == "__main__":
    main()
