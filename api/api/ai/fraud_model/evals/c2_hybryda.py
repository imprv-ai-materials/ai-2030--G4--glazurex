"""Uczciwe anomalie Isolation Forest i hybryda reguł z kolejką IF: tabele 8-13 raportu docs/c2_anomalie.md.

Uruchomienie z katalogu głównego repozytorium, gdy są tabela `cechy_zdarzen`, zapisany model `v2_if` i aktualne
`wyniki_porownanie.json` z wersją `v2_hybryda`:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_hybryda

Wyniki trafiają do `wyniki_c2_hybryda.json`, tabele raportu do `tabele_c2_hybryda.md`. Skrypt czyta bazę tylko do
odczytu i niczego nie uczy.

Część 1. Uczciwe anomalie. Przeglądam 30 zdarzeń z Q4 2025 (2025-10-01 - 2025-12-31, czas lokalny) z najwyższym
priorytetem `v2_if`, które nie mają etykiety w `ryzyko_etykiety` (kolejność: priorytet, potem surowy wynik lasu).
Q4 2025 leży poza okresem uczenia i przed okresem testowym; Q1 2026 zostaje tylko do oceny wersji (CLAUDE.md,
zasada 1), a ten przegląd ma podpowiadać cechy następnych wersji. Etykiety Q4 2025 są dojrzałe: od końca kwartału do
eksportu mija `dni_do_eksportu` dni (liczy je skrypt), a najdłuższe opóźnienie etykiety to 164 dni (docs/c2_dane.md,
tabela 4).

Sprawdziany U zapisałem 2026-12-08 PO obejrzeniu tych 30 zdarzeń (rozpoznanie poza repozytorium): wzory U1-U3 wziąłem
z nich, a U4 i U5 to przykłady z polecenia. Dlatego sprawdzian robię na rozłącznym zbiorze: na zdarzeniach z miejsc
31-130 tej samej kolejności (kolejne 100 bez etykiety), których nie oglądałem.
Dla każdego wzoru: hipoteza „wzór jest typowy dla uczciwych anomalii”. Sprawdzian: odsetek zdarzeń ze wzorem
w zbiorze 31-130 wobec odsetka oczekiwanego, czyli udziału wzoru wśród wszystkich zdarzeń Q4 2025 bez etykiety tego
samego typu, ważonego składem typów zbioru 31-130. Obala: odsetek mniejszy niż dwukrotność oczekiwanego albo
jednostronny test dwumianowy z p >= 0,01.
U1. Opinia albo polecenie z urządzenia, z którego w ciągu 24 h przed zdarzeniem złożono zamówienie, a członek nie miał
    wcześniej z tego urządzenia operacji punktowej (`rodzaj_zdarzenia` opinia lub polecenie,
    `zamowienia_urzadzenia_24h` >= 1, `nowe_urzadzenie_konta`).
U2. Duże zamówienie z transportem paletowym: `sposob_dostawy = 'transport_paletowy'` i kwota co najmniej 10 razy
    wyższa niż mediana wcześniejszych zamówień konta.
U3. Druga karta po odmowie banku: zamówienie z co najmniej 2 kartami na koncie w 24 h i co najmniej 1 odmową banku
    z urządzenia w 60 min.
U4. Klient z wieloma adresami: zamówienie konta, które przed zdarzeniem wysyłało już na co najmniej 3 różne adresy.
U5. Duże zakupy premium: zamówienie członka Club, w którym płytki premium to co najmniej połowa wartości netto
    pozycji (pozycje znamy tylko dla zamówień członków, `sprzedaz_pozycje`).

Część 2. Hybryda (`versions/v2_hybryda`) na okresie testowym Q1 2026, miary z `porownanie.py` (T1, T2 tam).
Sprawdziany H zapisane 2026-12-08 przed pierwszym policzeniem hybrydy; wcześniej znałem wyniki v0, v2_if, v2_ae
i linii kwoty na Q1 2026 (docs/c2_anomalie.md, tabela 2) i liczbę zdarzeń z R05 albo R14 w Q1 2026 bez etykiet.
H1. Blokady R05 i R14 dokładają nadużycia, których sama kolejka IF nie łapie. Obala: złapane hybrydy nie więcej niż
    złapane `v2_if` (65,00).
H2. Blokada R05 albo R14 trafia nadużycie częściej niż miejsce w kolejce IF. Sprawdzian: odsetek nadużyć wśród
    zablokowanych wobec odsetka nadużyć wśród wybranych do kolejki (bez blokad), ta sama wersja i okres. Obala: odsetek
    wśród blokad nie wyższy.
H3. Hybryda łapie więcej niż RULES-22. Obala: złapane nie więcej niż v0 (41,86).
H4. Hybryda łapie więcej niż linia kwoty bez uczenia. Obala: złapane nie więcej niż linia kwoty (126,00).
"""

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.anomalie_typow import OKRES_UCZENIA, kolumny_surowe, percentyl
from api.ai.fraud_model.base import TYPY_ZDARZEN
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy
from api.ai.fraud_model.evals.porownanie import DO, OD, grupy_wyboru, zbior_oceny
from api.ai.fraud_model.versions.v2_hybryda import model as v2_hybryda
from api.ai.fraud_model.versions.v2_if import model as v2_if

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_hybryda.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_hybryda.md"
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"
WYNIKI_ANOMALII = KATALOG / "wyniki_c2_anomalie.json"

OKRES_PRZEGLADU = ("2025-10-01", "2026-01-01")
PRZEGLAD, POWTORZENIE = 30, 100
KROTNOSC_U, P_U = 2.0, 0.01
SKRAJNY = 0.01  # cecha „odstaje”, gdy leży w 1% najniższych albo najwyższych wartości uczących swojego typu
NAZWY_TYPOW = {"zamowienie": "zamówienie", "zwrot": "zwrot", "punkty": "operacja punktowa"}

WZORY = {
    "U1": "opinia albo polecenie z urządzenia z zamówieniem w 24 h, nowe dla punktów członka",
    "U2": "duże zamówienie paletowe (kwota ≥ 10 × mediana konta)",
    "U3": "druga karta po odmowie banku (≥ 2 karty w 24 h i ≥ 1 odmowa w 60 min)",
    "U4": "konto wysyłało wcześniej na ≥ 3 różne adresy",
    "U5": "zamówienie członka z płytkami premium ≥ 50% wartości netto",
}

ZAPYTANIE_KONTEKSTU = """
WITH z AS (
    SELECT r.id_zdarzenia, r.typ_zdarzenia, r.id_zrodla, r.id_konta, r.reguly_trafione, r.decyzja_regul,
           r.decyzja_analityka, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS t
    FROM ryzyko_zdarzenia r
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
      AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
),
adresy AS (
    SELECT z.id_zdarzenia, count(DISTINCT m.id_adresu_dostawy) AS adresy_wczesniej
    FROM z JOIN esklep_zamowienia m ON m.id_konta = z.id_konta AND m.data_czas < z.t
    WHERE z.typ_zdarzenia = 'zamowienie'
    GROUP BY z.id_zdarzenia
),
premium AS (
    SELECT z.id_zdarzenia,
           sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'plytki_premium') / sum(p.wartosc_netto) AS udzial_premium
    FROM z
    JOIN sprzedaz_transakcje t ON z.typ_zdarzenia = 'zamowienie' AND t.id_zamowienia = z.id_zrodla
    JOIN sprzedaz_pozycje p USING (id_transakcji)
    GROUP BY z.id_zdarzenia
)
SELECT z.id_zdarzenia, z.reguly_trafione, z.decyzja_regul, z.decyzja_analityka,
       m.sposob_dostawy, a.adresy_wczesniej, pr.udzial_premium,
       e.id_zdarzenia IS NOT NULL AS z_etykieta
FROM z
LEFT JOIN esklep_zamowienia m ON z.typ_zdarzenia = 'zamowienie' AND m.id_zamowienia = z.id_zrodla
LEFT JOIN adresy a USING (id_zdarzenia)
LEFT JOIN premium pr USING (id_zdarzenia)
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
"""


def main() -> None:
    porownanie = json.loads(WYNIKI_POROWNANIA.read_text(encoding="utf-8"))
    if "v2_hybryda" not in porownanie["wersje"]:
        raise ValueError(f"Brak v2_hybryda w {WYNIKI_POROWNANIA.name}: najpierw uruchom porownanie.py.")
    anomalie = json.loads(WYNIKI_ANOMALII.read_text(encoding="utf-8"))
    con = polacz()
    try:
        uczace = wczytaj_cechy(con, *OKRES_UCZENIA)
        q4 = wczytaj_cechy(con, *OKRES_PRZEGLADU)
        kontekst = con.execute(ZAPYTANIE_KONTEKSTU, dict(zip(("od", "do"), OKRES_PRZEGLADU))).df()
        zbior = zbior_oceny(con)
        ranking = v2_hybryda.priorytety(con, OD, DO)
        reguly_q1 = con.execute(
            f"SELECT r.id_zdarzenia, r.reguly_trafione FROM ryzyko_zdarzenia r "
            f"WHERE {v2_hybryda.LOKALNY} >= $od::TIMESTAMP AND {v2_hybryda.LOKALNY} < $do::TIMESTAMP",
            {"od": OD, "do": DO},
        ).df()
    finally:
        con.close()
    wyniki = {
        "okres_przegladu": OKRES_PRZEGLADU,
        "dni_do_eksportu": (date(2026, 9, 30) - date.fromisoformat(OKRES_PRZEGLADU[1]) + timedelta(days=1)).days,
    }
    wyniki.update(uczciwe_anomalie(uczace, q4, kontekst.set_index("id_zdarzenia")))
    wyniki["hybryda"] = hybryda(porownanie, anomalie, zbior, ranking, reguly_q1.set_index("id_zdarzenia"))
    wyniki["sprawdziany"] = werdykty(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele_markdown(wyniki), encoding="utf-8")
    for s in wyniki["sprawdziany"]:
        print(f"{s['id']}: {s['werdykt']} ({s['wynik']})")


# ---------------------------------------------------------------------------------------------------------- część 1


def wzory(cechy: pd.DataFrame, kontekst: pd.DataFrame) -> pd.DataFrame:
    """Kolumny U1-U5 (tak/nie) dla każdego zdarzenia; brak danych do wzoru to „nie”."""
    k = kontekst.reindex(cechy.index)
    zam = cechy["typ_zdarzenia"] == "zamowienie"
    return pd.DataFrame(
        {
            "U1": cechy["rodzaj_zdarzenia"].isin(["opinia", "polecenie"])
            & (cechy["zamowienia_urzadzenia_24h"].fillna(0) >= 1)
            & cechy["nowe_urzadzenie_konta"].fillna(False).astype(bool),
            "U2": zam
            & (k["sposob_dostawy"] == "transport_paletowy")
            & (cechy["kwota_do_mediany_konta"].fillna(0) >= 10),
            "U3": zam & (cechy["karty_konta_24h"].fillna(0) >= 2) & (cechy["odmowy_urzadzenia_60min"].fillna(0) >= 1),
            "U4": zam & (k["adresy_wczesniej"].fillna(0) >= 3),
            "U5": zam & (k["udzial_premium"].fillna(0) >= 0.5),
        },
        index=cechy.index,
    ).astype(bool)


def co_odstaje(uczace: pd.DataFrame, wybrane: pd.DataFrame, model) -> pd.Series:
    """Kolumny macierzy, w których zdarzenie leży w 1% najniższych albo najwyższych wartości uczących swojego typu."""
    wynik = pd.Series("", index=wybrane.index, dtype="object")
    for typ in TYPY_ZDARZEN:
        maska = wybrane["typ_zdarzenia"] == typ
        if not maska.any():
            continue
        u = kolumny_surowe(uczace[uczace["typ_zdarzenia"] == typ])
        w = kolumny_surowe(wybrane[maska])
        for i, wiersz in w.iterrows():
            opis = []
            for k in model.macierze[typ].kolumny:
                if pd.isna(wiersz[k]):
                    continue
                wzor = np.sort(u[k].dropna().to_numpy())
                nizej = float(np.mean(wzor < wiersz[k]))
                nie_wyzej = float(percentyl(wzor, np.array([wiersz[k]]))[0])
                if nizej >= 1 - SKRAJNY:
                    opis.append(f"{k} wysoko")
                elif nie_wyzej <= SKRAJNY:
                    opis.append(f"{k} nisko")
            wynik[i] = ", ".join(opis)
    return wynik


def uczciwe_anomalie(uczace: pd.DataFrame, q4: pd.DataFrame, kontekst: pd.DataFrame) -> dict:
    model = v2_if.Model.wczytaj()
    q4 = q4.copy()
    q4["priorytet"], q4["wynik"] = model.priorytet(q4), model.wynik(q4)
    q4["z_etykieta"] = kontekst["z_etykieta"].reindex(q4.index).fillna(False).astype(bool)
    kolejnosc = q4.sort_values(["priorytet", "wynik"], ascending=False)
    bez = kolejnosc[~kolejnosc["z_etykieta"]]
    przeglad, powtorzenie = bez.iloc[:PRZEGLAD], bez.iloc[PRZEGLAD : PRZEGLAD + POWTORZENIE]
    w = wzory(q4, kontekst)
    tlo = w[~q4["z_etykieta"]].groupby(q4.loc[~q4["z_etykieta"], "typ_zdarzenia"]).mean()

    def oczekiwany(zbior: pd.DataFrame) -> pd.Series:
        sklad = zbior["typ_zdarzenia"].value_counts(normalize=True)
        return (tlo.reindex(sklad.index).mul(sklad, axis=0)).sum()

    tabela_wzorow = {}
    for u in WZORY:
        zbiory = {}
        for nazwa, zb in (("przeglad", przeglad), ("powtorzenie", powtorzenie)):
            n, k, p0 = len(zb), int(w.loc[zb.index, u].sum()), float(oczekiwany(zb)[u])
            zbiory[nazwa] = {
                "zdarzenia": n,
                "ze_wzorem": k,
                "odsetek": round(k / n, 4),
                "oczekiwany": round(p0, 6),
                "p": float(binomtest(k, n, p0, alternative="greater").pvalue) if 0 < p0 < 1 else None,
            }
        zbiory["tlo_wedlug_typu"] = {t: round(float(v), 6) for t, v in tlo[u].items()}
        tabela_wzorow[u] = zbiory

    przeglad = przeglad.join(
        kontekst[["sposob_dostawy", "adresy_wczesniej", "reguly_trafione", "decyzja_regul", "decyzja_analityka"]]
    )
    przeglad["odstaje"] = co_odstaje(uczace, przeglad, model)
    przeglad = przeglad.join(w[list(WZORY)])
    kolumny = [
        "czas_lokalny",
        "typ_zdarzenia",
        "rodzaj_zdarzenia",
        "kwota_pln",
        "metoda_platnosci",
        "godzina_lokalna",
        "wiek_konta_dni",
        "wczesniejsze_zdarzenia_konta",
        "kwota_do_mediany_konta",
        "nowe_urzadzenie_konta",
        "zmiana_adresu_na_paczkomat",
        "karty_konta_24h",
        "odmowy_urzadzenia_60min",
        "zwroty_konta_90d",
        "zamowienia_urzadzenia_24h",
        "sposob_dostawy",
        "adresy_wczesniej",
        "reguly_trafione",
        "decyzja_regul",
        "decyzja_analityka",
        "priorytet",
        "odstaje",
        *WZORY,
    ]
    lista = przeglad[kolumny].reset_index()
    lista = lista.astype(object).where(lista.notna(), None)
    return {
        "zdarzenia_q4": int(len(q4)),
        "z_etykieta_w_top_30": int(kolejnosc.iloc[:PRZEGLAD]["z_etykieta"].sum()),
        # nadużycia z etykietą, które w kolejności stoją przed 130. zdarzeniem bez etykiety (pominięte w przeglądzie)
        "z_etykieta_przed_130_bez_etykiety": int(
            kolejnosc.index.get_loc(powtorzenie.index[-1]) + 1 - PRZEGLAD - POWTORZENIE
        ),
        "sklad_przegladu": przeglad["rodzaj_zdarzenia"].value_counts().to_dict(),
        "sklad_powtorzenia": powtorzenie["rodzaj_zdarzenia"].value_counts().to_dict(),
        "decyzje_regul_przegladu": przeglad["decyzja_regul"].value_counts().to_dict(),
        "decyzje_analitykow_przegladu": przeglad["decyzja_analityka"].value_counts().to_dict(),
        "przeglad_30": lista.to_dict("records"),
        "przeglad_wedlug_wzoru": przeglad_wedlug_wzoru(przeglad),
        "wzory": tabela_wzorow,
    }


def przeglad_wedlug_wzoru(przeglad: pd.DataFrame) -> list[dict]:
    """Ile zdarzeń przeglądu ma każdy układ wzorów, jakiego są rodzaju i co z nimi zrobiły RULES-22 i analitycy."""
    klucz = przeglad[list(WZORY)].apply(lambda r: ", ".join(u for u in WZORY if r[u]) or "żaden", axis=1)
    wynik = []
    for uklad, grupa in przeglad.groupby(klucz, sort=False):
        decyzje = (grupa["decyzja_regul"] + " / " + grupa["decyzja_analityka"]).value_counts()
        wynik.append(
            {
                "wzory": uklad,
                "zdarzenia": int(len(grupa)),
                "rodzaje": grupa["rodzaj_zdarzenia"].value_counts().to_dict(),
                "decyzje_regul_i_analityka": decyzje.to_dict(),
                "kwota_do_mediany_od": _min_max(grupa["kwota_do_mediany_konta"])[0],
                "kwota_do_mediany_do": _min_max(grupa["kwota_do_mediany_konta"])[1],
                "kwota_od": _min_max(grupa["kwota_pln"])[0],
                "kwota_do": _min_max(grupa["kwota_pln"])[1],
            }
        )
    return sorted(wynik, key=lambda x: -x["zdarzenia"])


def _min_max(kolumna: pd.Series) -> tuple:
    k = kolumna.dropna().astype(float)
    return (round(float(k.min()), 2), round(float(k.max()), 2)) if len(k) else (None, None)


# ---------------------------------------------------------------------------------------------------------- część 2


def hybryda(porownanie: dict, anomalie: dict, zbior: pd.DataFrame, ranking: pd.DataFrame, reguly: pd.DataFrame) -> dict:
    g = grupy_wyboru(zbior, ranking)
    zd = zbior.merge(ranking, on="id_zdarzenia").merge(
        g[["dzien", "blokada", "priorytet", "frakcja"]], on=["dzien", "blokada", "priorytet"]
    )
    blok, kol = zd[zd["blokada"]], zd[~zd["blokada"]]
    wybrane_kolejka = float(kol["frakcja"].sum())
    zlapane_kolejka = float((kol["frakcja"] * kol["z_etykieta"]).sum())
    regula = reguly["reguly_trafione"].reindex(blok["id_zdarzenia"]).fillna("").to_numpy()
    wedlug_reguly = {}
    for kod in v2_hybryda.REGULY_BLOKUJACE:
        maska = np.array([kod in r.split(";") for r in regula])
        b = blok[maska]
        wedlug_reguly[kod] = {
            "blokady": int(len(b)),
            "z_etykieta": int(b["z_etykieta"].sum()),
            "uczciwe": int((~b["z_etykieta"]).sum()),
            "wartosc_naduzyc_pln": round(float(b["wartosc"].sum()), 2),
        }
    return {
        "miary": porownanie["wersje"]["v2_hybryda"]["miary"],
        "sprawdziany_porownania": porownanie["wersje"]["v2_hybryda"]["sprawdziany"],
        "blokady": {
            "zdarzenia": int(len(blok)),
            "z_etykieta": int(blok["z_etykieta"].sum()),
            "uczciwe": int((~blok["z_etykieta"]).sum()),
            "wartosc_naduzyc_pln": round(float(blok["wartosc"].sum()), 2),
            "odsetek_naduzyc": round(float(blok["z_etykieta"].mean()), 5) if len(blok) else None,
            "wedlug_reguly": wedlug_reguly,
            "dni_z_blokadami": int(blok["dzien"].nunique()),
            "najwiecej_w_dniu": int(blok.groupby("dzien").size().max()) if len(blok) else 0,
        },
        "kolejka": {
            "wybrane": round(wybrane_kolejka, 2),
            "zlapane": round(zlapane_kolejka, 2),
            "odsetek_naduzyc": round(zlapane_kolejka / wybrane_kolejka, 5),
        },
        "odniesienie": {
            "v0_reguly": porownanie["wersje"]["v0_reguly"]["miary"],
            "v2_if": porownanie["wersje"]["v2_if"]["miary"],
            "v2_ae": porownanie["wersje"]["v2_ae"]["miary"],
            "linia_kwoty": anomalie["a2_linia_kwoty"],
        },
    }


# ---------------------------------------------------------------------------------------------------------- werdykty


def werdykty(w: dict) -> list[dict]:
    def wpis(id_, obalil: bool, wynik: str) -> dict:
        return {"id": id_, "werdykt": "obalił" if obalil else "nie obalił", "wynik": wynik}

    lista = []
    for u in WZORY:
        p = w["wzory"][u]["powtorzenie"]
        obalil = p["p"] is None or p["odsetek"] < KROTNOSC_U * p["oczekiwany"] or p["p"] >= P_U
        lista.append(wpis(u, obalil, f"{p['ze_wzorem']} z {p['zdarzenia']} wobec oczekiwanych {p['oczekiwany']}"))
    h = w["hybryda"]
    z = h["miary"]["zlapane"]
    odn = h["odniesienie"]
    lista.append(wpis("H1", z <= odn["v2_if"]["zlapane"], f"{z} wobec {odn['v2_if']['zlapane']} (v2_if)"))
    lista.append(
        wpis(
            "H2",
            h["blokady"]["odsetek_naduzyc"] is None
            or h["blokady"]["odsetek_naduzyc"] <= h["kolejka"]["odsetek_naduzyc"],
            f"blokady {h['blokady']['odsetek_naduzyc']} wobec kolejki {h['kolejka']['odsetek_naduzyc']}",
        )
    )
    lista.append(wpis("H3", z <= odn["v0_reguly"]["zlapane"], f"{z} wobec {odn['v0_reguly']['zlapane']} (v0)"))
    lista.append(wpis("H4", z <= odn["linia_kwoty"]["zlapane"], f"{z} wobec {odn['linia_kwoty']['zlapane']} (kwota)"))
    return lista


# ---------------------------------------------------------------------------------------------------------- tabele


def _l(x, miejsca: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def _p(x, miejsca: int = 1) -> str:
    return "–" if x is None else _l(100 * x, miejsca) + "%"


def _tabela(naglowki: list[str], wiersze: list[list]) -> str:
    linie = ["| " + " | ".join(naglowki) + " |", "|" + "---|" * len(naglowki)]
    linie += ["| " + " | ".join(str(k) for k in r) + " |" for r in wiersze]
    return "\n".join(linie)


def _przedzial(od, do, miejsca: int) -> str:
    if od is None:
        return "–"
    return _l(od, miejsca) if od == do else f"{_l(od, miejsca)} – {_l(do, miejsca)}"


def _tak(x) -> str:
    return "–" if x is None else ("tak" if x else "nie")


def tabele_markdown(w: dict) -> str:
    czesci = []
    wiersze = []
    for i, z in enumerate(w["przeglad_30"], start=1):
        wzory_z = ", ".join(u for u in WZORY if z[u]) or "–"
        reguly = z["reguly_trafione"] or "–"
        wiersze.append(
            [
                i,
                f"`{z['id_zdarzenia']}`",
                NAZWY_TYPOW[z["typ_zdarzenia"]]
                + (f" ({z['rodzaj_zdarzenia']})" if z["typ_zdarzenia"] == "punkty" else ""),
                _l(z["kwota_pln"], 2),
                z["metoda_platnosci"] or "–",
                z["sposob_dostawy"] or "–",
                z["godzina_lokalna"],
                _l(z["wiek_konta_dni"]),
                _l(z["wczesniejsze_zdarzenia_konta"]),
                _l(z["kwota_do_mediany_konta"], 1),
                _tak(z["nowe_urzadzenie_konta"]),
                _l(z["zamowienia_urzadzenia_24h"]),
                _l(z["karty_konta_24h"]),
                _l(z["odmowy_urzadzenia_60min"]),
                _tak(z["zmiana_adresu_na_paczkomat"]),
                _l(z["adresy_wczesniej"]),
                f"{reguly} → {z['decyzja_regul']}, analityk: {z['decyzja_analityka']}",
                z["odstaje"] or "–",
                wzory_z,
            ]
        )
    czesci.append(
        "### Tabela 8. 30 zdarzeń z Q4 2025 z najwyższym priorytetem Isolation Forest, bez etykiety\n\n"
        + _tabela(
            [
                "#",
                "Zdarzenie",
                "Typ",
                "Kwota (zł)",
                "Płatność",
                "Dostawa",
                "Godzina",
                "Wiek konta (dni)",
                "Wcześniejsze zdarzenia konta",
                "Kwota / mediana konta",
                "Nowe urządzenie",
                "Zamówienia z urządzenia w 24 h",
                "Karty w 24 h",
                "Odmowy w 60 min",
                "Zmiana na paczkomat",
                "Adresy dostaw wcześniej",
                "Reguły RULES-22 i decyzja",
                "Co odstaje (1% skrajnych wartości uczących typu)",
                "Wzory",
            ],
            wiersze,
        )
    )

    wiersze = []
    for x in w["przeglad_wedlug_wzoru"]:
        wiersze.append(
            [
                x["wzory"],
                x["zdarzenia"],
                ", ".join(f"{k}: {v}" for k, v in x["rodzaje"].items()),
                _przedzial(x["kwota_od"], x["kwota_do"], 2),
                _przedzial(x["kwota_do_mediany_od"], x["kwota_do_mediany_do"], 1),
                "; ".join(f"{k}: {v}" for k, v in x["decyzje_regul_i_analityka"].items()),
            ]
        )
    czesci.append(
        "### Tabela 8a. Przegląd 30 zdarzeń według wzoru\n\n"
        + _tabela(
            ["Wzory", "Zdarzenia", "Rodzaj", "Kwota (zł)", "Kwota / mediana konta", "Decyzja RULES-22 / analityk"],
            wiersze,
        )
    )

    wiersze = []
    for u, opis in WZORY.items():
        x = w["wzory"][u]
        p, r = x["przeglad"], x["powtorzenie"]
        wiersze.append(
            [
                u,
                opis,
                f"{p['ze_wzorem']} z {p['zdarzenia']}",
                f"{r['ze_wzorem']} z {r['zdarzenia']} " f"({_p(r['odsetek'])})",
                _p(r["oczekiwany"], 3),
                "–" if r["p"] is None else f"{r['p']:.1e}".replace(".", ","),
            ]
        )
    czesci.append(
        "### Tabela 9. Wzory uczciwych anomalii: przegląd i powtórzenie na rozłącznym zbiorze\n\n"
        + _tabela(
            [
                "#",
                "Wzór",
                "Przegląd (miejsca 1-30)",
                "Powtórzenie (miejsca 31-130)",
                "Oczekiwane wg tła typów",
                "p (test dwumianowy)",
            ],
            wiersze,
        )
    )

    wiersze = []
    for u in WZORY:
        tlo = w["wzory"][u]["tlo_wedlug_typu"]
        wiersze.append([u, *(_p(tlo.get(t), 3) for t in TYPY_ZDARZEN)])
    czesci.append(
        "### Tabela 10. Tło: udział wzoru wśród wszystkich zdarzeń Q4 2025 bez etykiety\n\n"
        + _tabela(["#", *(NAZWY_TYPOW[t] for t in TYPY_ZDARZEN)], wiersze)
    )

    h = w["hybryda"]
    odn = h["odniesienie"]
    nazwy = {
        "v0_reguly": "Nadużycia v0 (RULES-22)",
        "v2_if": v2_if.NAZWA,
        "v2_ae": "Nadużycia v2, autoenkoder",
        "linia_kwoty": "linia bazowa: percentyl kwoty w swoim typie",
    }
    wiersze = []
    for klucz, m in [("v2_hybryda", h["miary"]), *odn.items()]:
        wiersze.append(
            [
                nazwy.get(klucz, v2_hybryda.NAZWA),
                f"{_l(m['zlapane'], 2)} z {_l(m['naduzycia'])}",
                _p(m["recall"]),
                _p(m["precyzja"], 2),
                _p(m["recall_wartosc"]),
                f"{_l(m['zlapana_wartosc_pln'], 2)} zł",
                _l(m["blokady"]),
                _l(m["uczciwe_blokady"]),
            ]
        )
    czesci.append(
        "### Tabela 11. Hybryda na tle pozostałych wersji, top 100 dziennie w Q1 2026\n\n"
        + _tabela(
            [
                "Wersja",
                "Złapane nadużycia",
                "Recall",
                "Precyzja",
                "Recall ważony wartością",
                "Złapana wartość",
                "Blokady",
                "Uczciwe blokady",
            ],
            wiersze,
        )
    )

    b, k = h["blokady"], h["kolejka"]
    wiersze = [
        [
            f"blokady {kod}",
            _l(x["blokady"]),
            _l(x["z_etykieta"]),
            _l(x["uczciwe"]),
            f"{_l(x['wartosc_naduzyc_pln'], 2)} zł",
        ]
        for kod, x in b["wedlug_reguly"].items()
    ]
    wiersze.append(
        [
            "blokady razem (R05 lub R14)",
            _l(b["zdarzenia"]),
            _l(b["z_etykieta"]),
            _l(b["uczciwe"]),
            f"{_l(b['wartosc_naduzyc_pln'], 2)} zł",
        ]
    )
    wiersze.append(
        [
            "kolejka z Isolation Forest",
            _l(k["wybrane"], 2),
            _l(k["zlapane"], 2),
            _l(k["wybrane"] - k["zlapane"], 2),
            "–",
        ]
    )
    czesci.append(
        "### Tabela 12. Hybryda: blokady według reguły i kolejka, Q1 2026\n\n"
        + _tabela(
            [
                "Część",
                "Zdarzenia",
                "Z etykietą nadużycia",
                "Bez etykiety (przy blokadach: uczciwe blokady)",
                "Wartość nadużyć",
            ],
            wiersze,
        )
    )

    opisy_h = {
        "H1": (
            "Blokady R05 i R14 dokładają nadużycia, których kolejka IF nie łapie",
            "złapane hybrydy wobec v2_if",
            "nie więcej niż v2_if",
        ),
        "H2": (
            "Blokada trafia nadużycie częściej niż miejsce w kolejce IF",
            "odsetek nadużyć wśród blokad wobec " "kolejki",
            "odsetek wśród blokad nie wyższy",
        ),
        "H3": ("Hybryda łapie więcej niż RULES-22", "złapane wobec v0", "nie więcej niż v0"),
        "H4": ("Hybryda łapie więcej niż linia kwoty", "złapane wobec linii kwoty", "nie więcej niż linia kwoty"),
    }
    wiersze = []
    for s in w["sprawdziany"]:
        if s["id"].startswith("U"):
            hip = f"Wzór „{WZORY[s['id']]}” jest typowy dla uczciwych anomalii"
            spr = "odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025"
            prog = "mniej niż 2 × tło albo p ≥ 0,01"
            r = w["wzory"][s["id"]]["powtorzenie"]
            wynik = f"{r['ze_wzorem']} z {r['zdarzenia']} ({_p(r['odsetek'])}) wobec {_p(r['oczekiwany'], 3)}"
        else:
            hip, spr, prog = opisy_h[s["id"]]
            wynik = _wynik_h(s["id"], h)
        wiersze.append([s["id"], hip, spr, prog, wynik, s["werdykt"]])
    t = h["sprawdziany_porownania"]
    for kod, nazwa in (("T1", "Wartość oczekiwana w remisach zgodna z losowaniami"), ("T2", "Lepiej niż los")):
        wynik = (
            f"{_l(t['T1']['srednia_losowan'], 3)} wobec {_l(t['T1']['oczekiwane'], 2)}"
            if kod == "T1"
            else f"{_l(t['T2']['zlapane'], 2)} wobec {_l(t['T2']['losowo']['p97_5'])}"
        )
        wiersze.append(
            [
                f"{kod} v2_hybryda",
                f"{nazwa} (`porownanie.py`)",
                "jak dla innych wersji",
                "jak dla innych " "wersji",
                wynik,
                t[kod]["werdykt"],
            ]
        )
    czesci.append(
        "### Tabela 13. Sprawdziany uczciwych anomalii (U) i hybrydy (H, T)\n\n"
        + _tabela(["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"], wiersze)
    )
    return "\n\n".join(czesci) + "\n"


def _wynik_h(kod: str, h: dict) -> str:
    z, odn = h["miary"]["zlapane"], h["odniesienie"]
    if kod == "H1":
        return f"{_l(z, 2)} wobec {_l(odn['v2_if']['zlapane'], 2)}"
    if kod == "H2":
        return f"{_p(h['blokady']['odsetek_naduzyc'], 2)} wobec {_p(h['kolejka']['odsetek_naduzyc'], 2)}"
    if kod == "H3":
        return f"{_l(z, 2)} wobec {_l(odn['v0_reguly']['zlapane'], 2)}"
    return f"{_l(z, 2)} wobec {_l(odn['linia_kwoty']['zlapane'], 2)}"


if __name__ == "__main__":
    main()
