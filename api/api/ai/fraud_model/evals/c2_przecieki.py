"""Cechy grafu w modelu (Nadużycia v3 z grafem) i dwa celowe przecieki (raport docs/c2_przecieki.md).

Uruchomienie z katalogu głównego repozytorium, gdy są tabele `cechy_zdarzen`, `cechy_grafu`,
`przeciek_sasiedzi_eksport`, artefakty wersji i aktualne `wyniki_porownanie.json`:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.cecha
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_graf.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_status.model
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_przecieki

Skrypt czyta bazę tylko do odczytu, uczy od nowa dwa modele do sprawdzianu P5 (nie zapisuje ich) i zapisuje wyniki do
`wyniki_c2_przecieki.json`, a tabele do `tabele_c2_przecieki.md`. Okresy i dzień wdrożenia T = 2026-01-01 jak
w `versions/v3_lgbm` (docs/c2_lgbm.md).

Wersje:
- `v3_lgbm_graf`: v3 i osiem uczciwych cech grafu (`cechy_grafu`);
- `v3_lgbm_przeciek_sasiedzi` (a): zamiast `sasiedzi_z_etykieta` liczba sąsiadów z etykietą z eksportu;
- `v3_lgbm_przeciek_status` (b): dodana kolumna `esklep_zamowienia.status_zamowienia` (stan na eksport).

AUC pojedynczej cechy: dla 10 cech o największym zysku podziałów (gain) w każdej z trzech wersji (suma zbiorów) na
zdarzeniach sprzed testu, 2024-01-01 - 2025-09-30, z etykietami sprzed T (te same dane, na których modele się uczą
i wybierają wariant). Liczba bez wartości (NULL) dostaje wartość niższą od każdej innej; kategoria dostaje stopę
nadużyć swojej wartości w tym samym zbiorze. Podajemy max(AUC, 1 − AUC) i kierunek. Osobno w każdym rodzaju nadużycia,
wśród zdarzeń, które mogą go mieć: karta, BLIK, raty (zamówienia z tą metodą płatności), zwrot (zwroty), punkty
(operacje punktowe), i ogółem (wszystkie zdarzenia, każda etykieta). Wartości powyżej 0,85 oznaczamy.

Sprawdziany zapisane 2026-12-08 przed pierwszym uruchomieniem tego skryptu. Wcześniej widziałem tylko wyniki wyboru
wariantu na okresie kalibracji, wypisane przy uczeniu wersji; wyników na Q1 2026 i AUC nie oglądałem. Sprawdziany T1
i T2 liczy dla każdej wersji `porownanie.py`.
P0. v3_lgbm_graf nie widzi przyszłości: zdarzenia i nadużycia zapisane w artefaktach równe liczbom z bazy dla okresów
    uczenia i kalibracji i etykiet sprzed T. Obala: którakolwiek różnica.
P1. Cechy grafu poprawiają v3: v3_lgbm_graf łapie w top 100 dziennie w Q1 2026 więcej niż v3_lgbm (145 z 225).
    Obala: nie więcej niż 145.
P2. Cechy grafu poprawiają nadużycia punktowe: v3_lgbm_graf łapie więcej nadużyć punktowych niż v3_lgbm (32 z 90).
    Obala: nie więcej niż 32.
P3. v3_lgbm_graf łapie więcej niż kolejka z samej kwoty (125,5 w docs/c2_lgbm.md). Obala: nie więcej.
P4. Skalibrowany priorytet to prawdopodobieństwo: złapane wśród wybranych w Q1 2026 w przedziale suma priorytetów
    ± 1,96 odchylenia. Obala: poza przedziałem.
P5. Kolejka nie zależy od ziarna: wybrany wariant uczony z ziarnem 1 i 2, wspólne zdarzenia w top 100 każdego dnia
    okresu kalibracji wobec ziarna 0, średnio. Obala: mniej niż 70% dla któregoś ziarna.
Z1. Zysk wersji (a) to przeciek: ten sam zapisany model (a) z wejściem, jakie miałby w chwili decyzji (cecha
    z eksportu zastąpiona uczciwą `sasiedzi_z_etykieta`), łapie w Q1 2026 nie więcej niż v3_lgbm_graf + 5.
    Obala: więcej niż v3_lgbm_graf + 5.
Z2. Zysk wersji (b) to przeciek: zapisany model (b) z pustym statusem zamówienia (w chwili decyzji statusu
    z przyszłości nie ma) łapie w Q1 2026 nie więcej niż v3_lgbm_graf + 5. Obala: więcej niż v3_lgbm_graf + 5.
Z3. Zysk wersji (b) pochodzi z nadużyć kartowych (chargeback): jeśli (b) łapie więcej niż v3_lgbm_graf, to co najmniej
    połowa przyrostu to nadużycia kartowe. Obala: mniej niż połowa (gdy przyrostu nie ma: niesprawdzony).
Z4. AUC pojedynczej cechy wykrywa przeciek (b) przed oceną na teście: `status_zamowienia` ma AUC powyżej 0,85 dla
    nadużyć kartowych wśród zamówień kartą. Obala: nie więcej niż 0,85.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.evals.c2_dane import tabela_md
from api.ai.fraud_model.evals.c2_lgbm import priorytet_kwoty, ranking, wedlug_typu, wspolne_top, wybrane
from api.ai.fraud_model.evals.porownanie import DO, OD, grupy_wyboru, miary, zbior_oceny
from api.ai.fraud_model.versions.v3_lgbm import model as v3
from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf
from api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi import model as przeciek_a
from api.ai.fraud_model.versions.v3_lgbm_przeciek_status import model as przeciek_b

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_przecieki.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_przecieki.md"
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"

WERSJE = {"v3_lgbm_graf": graf, "v3_lgbm_przeciek_sasiedzi": przeciek_a, "v3_lgbm_przeciek_status": przeciek_b}
OKRES_AUC = (v3.OKRES_UCZENIA[0], v3.OKRES_KALIBRACJI[1])
PROG_AUC = 0.85
PROG_P1, PROG_P2, PROG_P3 = 145.0, 32.0, 125.5
PROG_Z = 5.0
PROG_P5 = 0.70
ZIARNA_P5 = (1, 2)
TOP_CECH = 10
RODZAJE = ("karta", "blik", "raty", "zwrot", "punkty")
KATEGORIALNE = ("typ_zdarzenia", "rodzaj_zdarzenia", "metoda_platnosci", "status_zamowienia")

ZAPYTANIE_RODZAJOW = f"""
SELECT r.id_zdarzenia, e.typ_naduzycia
FROM ryzyko_zdarzenia r
JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE {v3.LOKALNY} >= $od::TIMESTAMP AND {v3.LOKALNY} < $do::TIMESTAMP AND e.data_etykiety < $przed::DATE
"""


def wedlug_rodzaju(zbior: pd.DataFrame, rank: pd.DataFrame, rodzaj: pd.Series) -> dict:
    """Złapane nadużycia w top 100 dziennie według rodzaju nadużycia (wartości oczekiwane jak w porownanie.py)."""
    zd = wybrane(zbior, rank)
    zd = zd.assign(rodzaj=zd["id_zdarzenia"].map(rodzaj))
    wszystkie = zbior.assign(rodzaj=zbior["id_zdarzenia"].map(rodzaj))
    return {
        r: {
            "naduzycia": int((wszystkie["rodzaj"] == r).sum()),
            "zlapane": round(float((zd["frakcja"] * (zd["rodzaj"] == r)).sum()), 2),
        }
        for r in RODZAJE
    }


def grupa_rodzaju(cechy: pd.DataFrame, rodzaj: str) -> pd.Series:
    """Zdarzenia, które mogą mieć etykietę danego rodzaju."""
    if rodzaj in ("karta", "blik", "raty"):
        return (cechy["typ_zdarzenia"] == "zamowienie") & (cechy["metoda_platnosci"] == rodzaj)
    return cechy["typ_zdarzenia"] == rodzaj


def auc_cechy(x: pd.Series, y: np.ndarray, kategoria: bool) -> dict | None:
    """max(AUC, 1 − AUC) pojedynczej cechy i kierunek; None, gdy w zbiorze jest tylko jedna klasa."""
    if y.sum() == 0 or y.sum() == len(y):
        return None
    if kategoria:
        wartosc = x.astype(object).where(x.notna(), "∅")
        x_num = wartosc.map(pd.Series(y, index=x.index).groupby(wartosc).mean()).to_numpy(dtype=float)
    else:
        x_num = x.astype("float64").to_numpy()
        najmniejsza = np.nanmin(x_num) if np.isfinite(x_num).any() else 0.0
        x_num = np.where(np.isnan(x_num), najmniejsza - 1, x_num)
    auc = float(roc_auc_score(y, x_num))
    return {
        "auc": round(max(auc, 1 - auc), 4),
        "kierunek": "wyżej = nadużycie" if auc >= 0.5 else "niżej = nadużycie",
        "naduzycia": int(y.sum()),
        "zdarzenia": int(len(y)),
    }


def tabela_auc(cechy: pd.DataFrame, rodzaj_etykiety: pd.Series, lista: list[str]) -> pd.DataFrame:
    wiersze = []
    for cecha in lista:
        kategoria = cecha in KATEGORIALNE
        wiersz = {"cecha": cecha}
        y_wszystkie = rodzaj_etykiety.reindex(cechy.index).notna().to_numpy().astype(int)
        wynik = auc_cechy(cechy[cecha], y_wszystkie, kategoria)
        wiersz["ogolem"] = wynik["auc"] if wynik else None
        wiersz["ogolem_kierunek"] = wynik["kierunek"] if wynik else None
        for rodzaj in RODZAJE:
            maska = grupa_rodzaju(cechy, rodzaj)
            y = (rodzaj_etykiety.reindex(cechy.index[maska]) == rodzaj).to_numpy().astype(int)
            wynik = auc_cechy(cechy.loc[maska, cecha], y, kategoria)
            wiersz[rodzaj] = wynik["auc"] if wynik else None
            wiersz[f"{rodzaj}_kierunek"] = wynik["kierunek"] if wynik else None
        wiersze.append(wiersz)
    df = pd.DataFrame(wiersze)
    kolumny = ["ogolem", *RODZAJE]
    df["powyzej_0_85"] = df[kolumny].apply(lambda w: ", ".join(k for k in kolumny if (w[k] or 0) > PROG_AUC), axis=1)
    return df


def main() -> None:
    porownanie = json.loads(WYNIKI_POROWNANIA.read_text(encoding="utf-8"))
    brak = [w for w in ("v3_lgbm", *WERSJE) if w not in porownanie["wersje"]]
    if brak:
        raise ValueError(f"Brak {brak} w wyniki_porownanie.json: najpierw uruchom porownanie.py.")
    modele = {w: m.Model.wczytaj() for w, m in WERSJE.items()}
    odrzucony = graf.Model.wczytaj("wariant_odrzucony.joblib")
    opisy = {w: json.loads((m.Model.KATALOG / "artefakty.json").read_text(encoding="utf-8")) for w, m in WERSJE.items()}
    con = polacz()
    try:
        uczace = graf.Model.wczytaj_cechy(con, *v3.OKRES_UCZENIA)
        y_uczace = v3.etykiety_znane(con, *v3.OKRES_UCZENIA)
        kalibracja = graf.Model.wczytaj_cechy(con, *v3.OKRES_KALIBRACJI)
        y_kalibracja = v3.etykiety_znane(con, *v3.OKRES_KALIBRACJI)
        zbior_kal = zbior_oceny(con, *v3.OKRES_KALIBRACJI, etykiety_przed=v3.T)
        q1 = {w: m.Model.wczytaj_cechy(con, OD, DO) for w, m in WERSJE.items()}
        zbior_q1 = zbior_oceny(con)
        rodzaj_q1 = con.execute(ZAPYTANIE_RODZAJOW, {"od": OD, "do": DO, "przed": "2026-10-01"}).df()
        auc_a = przeciek_a.Model.wczytaj_cechy(con, *OKRES_AUC)
        auc_b = przeciek_b.Model.wczytaj_cechy(con, *OKRES_AUC)
        rodzaj_auc = con.execute(ZAPYTANIE_RODZAJOW, {"od": OKRES_AUC[0], "do": OKRES_AUC[1], "przed": v3.T}).df()
    finally:
        con.close()
    rodzaj_q1 = rodzaj_q1.set_index("id_zdarzenia")["typ_naduzycia"]
    rodzaj_auc = rodzaj_auc.set_index("id_zdarzenia")["typ_naduzycia"]
    wyniki: dict = {"okresy": {"T": v3.T, "q1": (OD, DO), "auc": OKRES_AUC}}

    # P0
    o = opisy["v3_lgbm_graf"]["warianty"][modele["v3_lgbm_graf"].wariant]
    wyniki["p0"] = {
        "uczenie_zdarzenia": [int(len(uczace)), o["uczenie"]["zdarzenia"]],
        "uczenie_naduzycia": [int(y_uczace.sum()), o["uczenie"]["naduzycia"]],
        "kalibracja_zdarzenia": [int(len(kalibracja)), o["kalibracja"]["zdarzenia"]],
        "kalibracja_naduzycia": [int(y_kalibracja.sum()), o["kalibracja"]["naduzycia"]],
    }
    p0_obalil = any(a != b for a, b in wyniki["p0"].values())

    # Q1 2026: wszystkie wersje z porownanie.py, wariant odrzucony, kolejka kwoty, wejście bez przecieku.
    q1_graf = q1["v3_lgbm_graf"]
    rank = {
        "v3_lgbm_graf": ranking(modele["v3_lgbm_graf"].priorytet(q1_graf)),
        "v3_lgbm_graf_odrzucony": ranking(odrzucony.priorytet(q1_graf)),
        "v3_lgbm_przeciek_sasiedzi": ranking(
            modele["v3_lgbm_przeciek_sasiedzi"].priorytet(q1["v3_lgbm_przeciek_sasiedzi"])
        ),
        "v3_lgbm_przeciek_sasiedzi_bez_przecieku": ranking(
            modele["v3_lgbm_przeciek_sasiedzi"].priorytet(przeciek_a.bez_przecieku(q1["v3_lgbm_przeciek_sasiedzi"]))
        ),
        "v3_lgbm_przeciek_status": ranking(modele["v3_lgbm_przeciek_status"].priorytet(q1["v3_lgbm_przeciek_status"])),
        "v3_lgbm_przeciek_status_bez_przecieku": ranking(
            modele["v3_lgbm_przeciek_status"].priorytet(przeciek_b.bez_przecieku(q1["v3_lgbm_przeciek_status"]))
        ),
        "kolejka_kwoty": ranking(priorytet_kwoty(uczace, q1_graf)),
    }
    wyniki["q1"] = {k: miary(grupy_wyboru(zbior_q1, r)) for k, r in rank.items()}
    for w in ("v3_lgbm", *WERSJE):
        wyniki["q1"][f"{w}_porownanie"] = porownanie["wersje"][w]["miary"]
    wyniki["q1_t1_t2"] = {w: porownanie["wersje"][w]["sprawdziany"] for w in WERSJE}
    wyniki["q1_wedlug_rodzaju"] = {k: wedlug_rodzaju(zbior_q1, r, rodzaj_q1) for k, r in rank.items()}
    wyniki["q1_wedlug_typu"] = {k: wedlug_typu(zbior_q1, q1_graf, r) for k, r in rank.items()}
    wyniki["wybor_wariantu"] = {w: o["wybor_wariantu"] for w, o in opisy.items()}
    wyniki["kalibracja_platta"] = {
        w: o["warianty"][o["wybor_wariantu"]["wybrany"]]["kalibracja"] for w, o in opisy.items()
    }
    wyniki["waznosc_cech"] = {w: m.waznosc_cech() for w, m in modele.items()}

    # P4
    wyb = wybrane(zbior_q1, rank["v3_lgbm_graf"])
    oczek = float((wyb["frakcja"] * wyb["priorytet"]).sum())
    odch = float(np.sqrt((wyb["frakcja"] * wyb["priorytet"] * (1 - wyb["priorytet"])).sum()))
    zlapane = wyniki["q1"]["v3_lgbm_graf"]["zlapane"]
    wyniki["p4"] = {
        "zlapane": zlapane,
        "suma_priorytetow": round(oczek, 2),
        "od": round(oczek - 1.96 * odch, 2),
        "do": round(oczek + 1.96 * odch, 2),
    }

    # P5
    p0_kal = modele["v3_lgbm_graf"].priorytet(kalibracja)
    wyniki["p5"] = {}
    for ziarno in ZIARNA_P5:
        inny = graf.Model(ziarno=ziarno, wariant=modele["v3_lgbm_graf"].wariant).dopasuj(uczace, y_uczace)
        wyniki["p5"][str(ziarno)] = wspolne_top(p0_kal, inny.wynik(kalibracja), kalibracja) | {
            "zlapane_kalibracja": miary(grupy_wyboru(zbior_kal, ranking(inny.wynik(kalibracja))))["zlapane"]
        }

    # Skąd zysk: ile zdarzeń i nadużyć ma niezerową cechę z przeciekiem i jej uczciwą wersję.
    def opis_cechy(df: pd.DataFrame, rodzaj: pd.Series, kolumna: str, warunek) -> dict:
        etykieta = rodzaj.reindex(df.index).notna()
        m = warunek(df[kolumna])
        return {
            "zdarzenia": int(m.sum()),
            "nadużycia": int((m & etykieta).sum()),
            "wszystkie_nadużycia": int(etykieta.sum()),
        }

    qa = q1["v3_lgbm_przeciek_sasiedzi"]
    qb = q1["v3_lgbm_przeciek_status"]
    wyniki["skad_zysk"] = {
        "q1_sasiedzi_z_etykieta_eksport_powyzej_0": opis_cechy(qa, rodzaj_q1, przeciek_a.PRZECIEK, lambda s: s > 0),
        "q1_sasiedzi_z_etykieta_powyzej_0": opis_cechy(qa, rodzaj_q1, przeciek_a.UCZCIWA, lambda s: s > 0),
        "uczenie_sasiedzi_z_etykieta_eksport_powyzej_0": opis_cechy(
            auc_a[auc_a["czas_lokalny"] < pd.Timestamp(v3.OKRES_UCZENIA[1])],
            rodzaj_auc,
            przeciek_a.PRZECIEK,
            lambda s: s > 0,
        ),
        "uczenie_sasiedzi_z_etykieta_powyzej_0": opis_cechy(
            auc_a[auc_a["czas_lokalny"] < pd.Timestamp(v3.OKRES_UCZENIA[1])],
            rodzaj_auc,
            przeciek_a.UCZCIWA,
            lambda s: s > 0,
        ),
        "q1_status_chargeback": opis_cechy(qb, rodzaj_q1, przeciek_b.PRZECIEK, lambda s: s == "chargeback"),
        "q1_status_wedlug_rodzaju": (
            qb.assign(rodzaj=rodzaj_q1.reindex(qb.index).fillna("brak etykiety"))
            .query("typ_zdarzenia == 'zamowienie'")
            .groupby(["status_zamowienia", "rodzaj"])
            .size()
            .rename("zdarzenia")
            .reset_index()
            .to_dict(orient="records")
        ),
    }

    # AUC pojedynczej cechy
    auc_dane = auc_a.join(auc_b[[przeciek_b.PRZECIEK]])
    lista = []
    for w in WERSJE:
        for cecha in list(wyniki["waznosc_cech"][w])[:TOP_CECH]:
            if cecha not in lista:
                lista.append(cecha)
    wyniki["top_cech"] = {w: list(wyniki["waznosc_cech"][w])[:TOP_CECH] for w in WERSJE}
    auc = tabela_auc(auc_dane, rodzaj_auc, lista)
    wyniki["auc"] = json.loads(auc.to_json(orient="records", force_ascii=False))

    # Werdykty
    q = wyniki["q1"]
    zlapane_graf = q["v3_lgbm_graf"]["zlapane"]
    przyrost_b = q["v3_lgbm_przeciek_status"]["zlapane"] - zlapane_graf
    przyrost_karta = (
        wyniki["q1_wedlug_rodzaju"]["v3_lgbm_przeciek_status"]["karta"]["zlapane"]
        - wyniki["q1_wedlug_rodzaju"]["v3_lgbm_graf"]["karta"]["zlapane"]
    )
    auc_status_karta = (
        auc.set_index("cecha").loc[przeciek_b.PRZECIEK, "karta"] if przeciek_b.PRZECIEK in lista else None
    )

    def wpis(id_, obalil, wynik):
        if obalil is None:
            return {"id": id_, "obalil": None, "werdykt": "niesprawdzony", "wynik": wynik}
        return {"id": id_, "obalil": bool(obalil), "werdykt": "obalił" if obalil else "nie obalił", "wynik": wynik}

    punkty = wyniki["q1_wedlug_rodzaju"]["v3_lgbm_graf"]["punkty"]["zlapane"]
    wyniki["sprawdziany"] = [
        wpis("P0", p0_obalil, f"{wyniki['p0']}"),
        wpis("P1", zlapane_graf <= PROG_P1, f"{zlapane_graf} wobec {PROG_P1}"),
        wpis("P2", punkty <= PROG_P2, f"{punkty} wobec {PROG_P2}"),
        wpis("P3", zlapane_graf <= PROG_P3, f"{zlapane_graf} wobec {PROG_P3}"),
        wpis(
            "P4",
            not (wyniki["p4"]["od"] <= zlapane <= wyniki["p4"]["do"]),
            f"{zlapane} wobec {wyniki['p4']['od']}-{wyniki['p4']['do']}",
        ),
        wpis(
            "P5",
            any(s["srednio"] < PROG_P5 for s in wyniki["p5"].values()),
            "; ".join(f"ziarno {z}: {s['srednio']}" for z, s in wyniki["p5"].items()),
        ),
        wpis(
            "Z1",
            q["v3_lgbm_przeciek_sasiedzi_bez_przecieku"]["zlapane"] > zlapane_graf + PROG_Z,
            f"{q['v3_lgbm_przeciek_sasiedzi_bez_przecieku']['zlapane']} wobec {zlapane_graf} + {PROG_Z}",
        ),
        wpis(
            "Z2",
            q["v3_lgbm_przeciek_status_bez_przecieku"]["zlapane"] > zlapane_graf + PROG_Z,
            f"{q['v3_lgbm_przeciek_status_bez_przecieku']['zlapane']} wobec {zlapane_graf} + {PROG_Z}",
        ),
        wpis(
            "Z3",
            None if przyrost_b <= 0 else przyrost_karta < przyrost_b / 2,
            f"przyrost {round(przyrost_b, 2)}, w tym kartowe {round(przyrost_karta, 2)}",
        ),
        wpis(
            "Z4",
            None if auc_status_karta is None else auc_status_karta <= PROG_AUC,
            f"AUC statusu dla karty: {auc_status_karta}",
        ),
    ]
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tabele = [
        "### sprawdziany",
        "",
        tabela_md(pd.DataFrame(wyniki["sprawdziany"]).drop(columns="obalil")),
        "",
        "### Q1 2026",
        "",
        tabela_md(
            pd.DataFrame(
                [
                    {"wersja": k, **{c: m[c] for c in ("zlapane", "naduzycia", "recall", "precyzja", "recall_wartosc")}}
                    for k, m in wyniki["q1"].items()
                ]
            )
        ),
        "",
        "### Q1 2026 według rodzaju",
        "",
        tabela_md(
            pd.DataFrame(
                [{"wersja": k, **{r: v[r]["zlapane"] for r in RODZAJE}} for k, v in wyniki["q1_wedlug_rodzaju"].items()]
            )
        ),
        "",
        "### wybór wariantu",
        "",
        tabela_md(
            pd.DataFrame(
                [
                    {
                        "wersja": w,
                        "wybrany": o["wybrany"],
                        **{f"{k}_zlapane": m["zlapane"] for k, m in o["miary_kalibracji"].items()},
                    }
                    for w, o in wyniki["wybor_wariantu"].items()
                ]
            )
        ),
        "",
        "### p4",
        "",
        tabela_md(pd.DataFrame([wyniki["p4"]])),
        "",
        "### p5",
        "",
        tabela_md(pd.DataFrame([{"ziarno": z, **s} for z, s in wyniki["p5"].items()])),
        "",
        "### skąd zysk",
        "",
        tabela_md(pd.DataFrame([{"opis": k, **v} for k, v in wyniki["skad_zysk"].items() if isinstance(v, dict)])),
        "",
        "### statusy Q1",
        "",
        tabela_md(pd.DataFrame(wyniki["skad_zysk"]["q1_status_wedlug_rodzaju"])),
        "",
        "### top cech",
        "",
        tabela_md(pd.DataFrame(wyniki["top_cech"])),
        "",
        "### AUC",
        "",
        tabela_md(auc[["cecha", "ogolem", *RODZAJE, "powyzej_0_85"]]),
        "",
        "### AUC kierunki",
        "",
        tabela_md(auc[["cecha", "ogolem_kierunek", *(f"{r}_kierunek" for r in RODZAJE)]]),
        "",
    ]
    SCIEZKA_TABEL.write_text("\n".join(tabele), encoding="utf-8")
    print("\n".join(tabele))


if __name__ == "__main__":
    main()
