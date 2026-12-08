"""Nadużycia v4, część 2: decyzja kosztowa z `ryzyko_bc` (blokada / kolejka / przepuść) na Q1 2026.

Uruchomienie z katalogu głównego (baza, artefakty `v3_lgbm_graf` i `v4_kalibracja_typow`, aktualne
`wyniki_c2_kalibracja.json`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_decyzja

Wynik: `wyniki_c2_decyzja.json` i `tabele_c2_decyzja.md` obok; raport `docs/c2_decyzja.md`.

Parametry (`contexts_boundaries/ryzyko_bc/parametry.py`): K (wzór Joanny Pietrzak, Q1 2026), L w typach (średnia strata
z etykiet Q1 2026, Robert Malinowski), koszt przeglądu (4 etaty × 12 × 14 000 zł / przeglądy w 2025), skuteczność
analityka 0,92, kolejka 95 dziennie (`zalozenia.yaml`). Decyzja: `ryzyko_bc/decyzja.py`.

Zbiór: zdarzenia z czasem lokalnym 2026-01-01 – 2026-03-31, etykiety z eksportu (225 nadużyć). Kalibracje p:
- `izotoniczna_w_typach`: wersja `v4_kalibracja_typow`, wybrana w `c2_kalibracja.py` (wynik główny);
- `platt_wspolna`: aktywna wersja `v3_lgbm_graf` (`current.yaml`), do porównania;
- `platt_w_typach`: do porównania (prawie tak dobry Brier jak izotoniczna, ale bez remisów).
Warianty kolejki: `decyzja` (polecenie: 95 dziennie po p × L z warunkiem p × L × 0,92 > koszt przeglądu), `samo_p`
(95 dziennie po samym p, bez warunku kosztu), `samo_p_z_warunkiem` (po samym p z tym samym warunkiem). Blokady są
w każdym wariancie te same: p > K / (L + K).

Miary:
- **Zatrzymane nadużycia** = zablokowane nadużycia + 0,92 × nadużycia w kolejce; **recall** = zatrzymane / 225.
- **Recall ważony wartością** = (wartość zablokowanych nadużyć + 0,92 × wartość nadużyć w kolejce) / wartość
  wszystkich nadużyć (`kwota_straty_pln`); obok bez 0,92, jak w `porownanie.py`.
- **Koszt całkowity** = uczciwe blokady × K + przeglądy (zdarzenia w kolejce) × koszt przeglądu + wartość nadużyć,
  których decyzja nie zatrzymała. „Przepuść wszystko” kosztuje wartość wszystkich nadużyć.
- RULES-22 (Nadużycia v0) tą samą miarą: blokady `decyzja_regul = 'blokada'`, przeglądy to zdarzenia z
  `przegladniete`, zatrzymane = zablokowane + 0,92 × nadużycia wśród przejrzanych.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem; dotyczą kalibracji
wybranej (`izotoniczna_w_typach`), o ile nie napisano inaczej. Przedziały: 1 000 losowań dni ze zwracaniem (ziarno 0).
- D1. Kolejka po p × L zatrzymuje więcej wartości niż kolejka po samym p. Sprawdzian: różnica zatrzymanej wartości
  (z 0,92) `decyzja` − `samo_p`, 95% przedział. Próg: dolna granica przedziału ≤ 0.
- D2. Blokady z progu K / (L + K) się opłacają. Sprawdzian: wartość zablokowanych nadużyć − uczciwe blokady × K.
  Próg: wynik ≤ 0 (przy braku blokad: nie policzono).
- D3. Wnioski nie zależą od tego, że K i L wzięto z okresu oceny (Q1 2026). Sprawdzian: K i L z okresu kalibracji
  2025-07 – 2025-09 z etykietami sprzed 2026-01-01 (wiedza z dnia wdrożenia), koszt przeglądu bez zmian, ta sama
  decyzja na Q1 2026. Próg: zmienia się werdykt D1, D2 albo D5.
- D4. Decyzja nie powtarza błędu R03 (uczciwe blokady w piątek 18:00-24:00). Sprawdzian: udział okna wśród uczciwych
  blokad wobec udziału okna wśród zdarzeń Q1 2026 typów, które decyzja blokuje; test dwumianowy jednostronny. Próg:
  udział większy i p < 0,05.
- D5. Decyzja kosztuje mniej niż RULES-22. Sprawdzian: różnica kosztu całkowitego decyzja − RULES-22, 95% przedział.
  Próg: górna granica przedziału ≥ 0.
- D6. Progi blokady stoją na prawdziwym p. Sprawdzian: nadużycia wśród zablokowanych wobec sumy p zablokowanych
  ± 1,96 odchylenia (Poisson-dwumianowy). Próg: liczba poza przedziałem.
- D7. Remisy kalibracji izotonicznej nie przesądzają o wyniku. Sprawdzian: zatrzymana wartość przy remisach
  rozstrzyganych czasem zdarzenia wobec wartości oczekiwanej przy losowej kolejności remisów na granicy kolejki. Próg:
  różnica większa niż 5% wartości oczekiwanej.
- D8. Kalibracja w typach ma znaczenie dla pieniędzy. Sprawdzian: koszt całkowity decyzji na kalibracji wybranej
  wobec tej samej decyzji na p aktywnej wersji `v3_lgbm_graf` (wspólna Platt), 95% przedział różnicy. Próg: górna
  granica przedziału ≥ 0.

Dodane po pierwszym uruchomieniu, zapisane przed policzeniem wariantu `p_razy_l_bez_warunku` i kosztu przy stałym
zespole. Pierwsze uruchomienie pokazało, że warunek kosztu przepuszcza do kolejki średnio 15,6 zdarzenia dziennie,
więc limit 95 nie działa, a kolejka po p × L i po samym p są z warunkiem identyczne (D1 porównywał więc warunek kosztu,
a nie porządek).
- D9. Przy pełnej kolejce 95 dziennie (bez warunku kosztu) porządek p × L zatrzymuje więcej wartości niż porządek
  po samym p. Sprawdzian: różnica zatrzymanej wartości `p_razy_l_bez_warunku` − `samo_p`, 95% przedział. Próg: dolna
  granica ≤ 0.
- D10. Warunek kosztu przeglądu opłaca się także przy stałym zespole (4 etaty opłacone bez względu na liczbę
  przeglądów, więc przegląd w ramach pojemności nie kosztuje nic ponad pensje). Sprawdzian: koszt przy stałym zespole
  (uczciwe blokady × K + wartość niezatrzymanych nadużyć + pensje 4 etatów za 3 miesiące) decyzji wobec
  `p_razy_l_bez_warunku`, 95% przedział różnicy. Próg: górna granica ≥ 0.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.evals.c2_dane import tabela_md
from api.ai.fraud_model.evals.c2_kalibracja import SCIEZKA_WYNIKOW as WYNIKI_KALIBRACJI
from api.ai.fraud_model.evals.c2_kalibracja import na_json
from api.ai.fraud_model.evals.porownanie import zbior_oceny
from api.ai.fraud_model.kalibracja import Kalibracja
from api.ai.fraud_model.versions.v3_lgbm import model as v3
from api.contexts_boundaries.ryzyko_bc import decyzja as dec
from api.contexts_boundaries.ryzyko_bc.parametry import LOKALNY, TYPY, ParametryDecyzji, parametry_decyzji

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_decyzja.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_decyzja.md"
OD, DO = "2026-01-01", "2026-04-01"
ZIARNO, LOSOWANIA = 0, 1_000
PROG_REMISOW = 0.05
WYBRANA = "izotoniczna_w_typach"
KALIBRACJE = {
    "izotoniczna_w_typach": "v4_kalibracja_typow",
    "platt_wspolna": "v3_lgbm_graf",
    "platt_w_typach": None,
}
# Reguły z 2026-12-08: remis na granicy kolejki rozstrzyga wcześniejsze zdarzenie (`remis="czas"`); od 2026-12-09
# domyślnie surowy wynik modelu (docs/c2_kolejka.md), więc te warianty podają remis jawnie.
WARIANTY = {
    "decyzja": {"porzadek": "p_razy_l", "warunek_kosztu": True, "remis": "czas"},
    "samo_p": {"porzadek": "p", "warunek_kosztu": False, "remis": "czas"},
    "samo_p_z_warunkiem": {"porzadek": "p", "warunek_kosztu": True, "remis": "czas"},
    "p_razy_l_bez_warunku": {"porzadek": "p_razy_l", "warunek_kosztu": False, "remis": "czas"},
}
OPISY_WARIANTOW = {
    "decyzja": "kolejka po p × L z warunkiem kosztu (polecenie)",
    "samo_p": "kolejka po samym p, bez warunku kosztu",
    "samo_p_z_warunkiem": "kolejka po samym p z warunkiem kosztu",
    "p_razy_l_bez_warunku": "kolejka po p × L, bez warunku kosztu",
}
MIESIACE_OKRESU = 3

ZAPYTANIE_RULES22 = f"""
SELECT r.id_zdarzenia, r.decyzja_regul, r.przegladniete, r.decyzja_analityka,
       isodow({LOKALNY}) = 5 AND hour({LOKALNY}) >= 18 AS piatek_wieczor
FROM ryzyko_zdarzenia r
WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
"""


# ----------------------------------------------------------------------------- dane


def zbior(con) -> pd.DataFrame:
    """Zdarzenia Q1 2026: typ, dzień, czas, etykieta, wartość, piątek 18-24 i decyzje RULES-22 zapisane w danych."""
    zdarzenia = dec.zdarzenia_okresu(con, OD, DO)
    etykiety = zbior_oceny(con, OD, DO)[["id_zdarzenia", "z_etykieta", "wartosc"]]
    reguly = con.execute(ZAPYTANIE_RULES22, {"od": OD, "do": DO}).df()
    df = zdarzenia.merge(etykiety, on="id_zdarzenia").merge(reguly, on="id_zdarzenia")
    if len(df) != len(zdarzenia):
        raise ValueError("Zbiór zdarzeń Q1 2026 nie zgadza się między zapytaniami.")
    df["z_etykieta"] = df["z_etykieta"].astype(bool)
    return df


def prawdopodobienstwa(con) -> dict[str, pd.Series]:
    """p każdej kalibracji dla zdarzeń Q1 2026 (indeks `id_zdarzenia`)."""
    from api.ai.fraud_model.aktywny import modul_wersji
    from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf

    p = {}
    for kal, wersja in KALIBRACJE.items():
        if wersja:
            p[kal] = modul_wersji(wersja).priorytety(con, OD, DO).set_index("id_zdarzenia")["priorytet"]
    bazowy = graf.Model.wczytaj()
    cechy_kal = graf.Model.wczytaj_cechy(con, *v3.OKRES_KALIBRACJI)
    y_kal = v3.etykiety_znane(con, *v3.OKRES_KALIBRACJI).reindex(cechy_kal.index)
    platt_typy = Kalibracja("platt_w_typach").dopasuj(
        bazowy.wynik(cechy_kal).to_numpy(), y_kal.to_numpy(), cechy_kal["typ_zdarzenia"].to_numpy()
    )
    cechy = graf.Model.wczytaj_cechy(con, OD, DO)
    p["platt_w_typach"] = pd.Series(
        platt_typy.p(bazowy.wynik(cechy).to_numpy(), cechy["typ_zdarzenia"].to_numpy()), index=cechy.index
    )
    return p


# ----------------------------------------------------------------------------- miary


def oczekiwane_w_kolejce(
    df: pd.DataFrame, par: ParametryDecyzji, porzadek: str, warunek_kosztu: bool, remis: str | None = None
) -> pd.Series:
    """Szansa, że zdarzenie trafi do kolejki, gdy remisy na granicy 95 dziennie rozstrzyga los (wartość oczekiwana)."""
    klucz = "p_razy_l" if porzadek == "p_razy_l" else "p"
    kandydat = df["decyzja"] != "blokada"
    if warunek_kosztu:
        kandydat &= df["oplaca_sie_przeglad"]
    k = df.loc[kandydat, ["dzien", klucz]].copy()
    grupy = k.groupby(["dzien", klucz]).size().rename("n").reset_index()
    grupy = grupy.sort_values(["dzien", klucz], ascending=[True, False])
    grupy["przed"] = grupy.groupby("dzien")["n"].cumsum() - grupy["n"]
    grupy["szansa"] = (np.clip(par.kolejka_dziennie - grupy["przed"], 0, grupy["n"]) / grupy["n"]).astype(float)
    szansa = k.merge(grupy[["dzien", klucz, "szansa"]], on=["dzien", klucz], how="left")["szansa"].to_numpy()
    wynik = pd.Series(0.0, index=df.index)
    wynik[kandydat] = szansa
    return wynik


def dzienne(df: pd.DataFrame, par: ParametryDecyzji, w_kolejce: pd.Series | None = None) -> pd.DataFrame:
    """Sumy dzienne: blokady, kolejka, zatrzymana wartość i koszt całkowity (kolejka w ułamkach: wartość oczekiwana)."""
    blok = (df["decyzja"] == "blokada").astype(float)
    kol = (df["decyzja"] == "kolejka").astype(float) if w_kolejce is None else w_kolejce
    y, wart = df["z_etykieta"].astype(float), df["wartosc"]
    s = par.skutecznosc
    d = (
        pd.DataFrame(
            {
                "dzien": df["dzien"],
                "blokady": blok,
                "blokady_naduzycia": blok * y,
                "uczciwe_blokady": blok * (1 - y),
                "blokady_wartosc": blok * wart,
                "kolejka": kol,
                "kolejka_naduzycia": kol * y,
                "kolejka_wartosc": kol * wart,
                "zatrzymane": blok * y + s * kol * y,
                "zatrzymana_wartosc": blok * wart + s * kol * wart,
                "wartosc_naduzyc": wart,
                "naduzycia": y,
            }
        )
        .groupby("dzien")
        .sum()
    )
    d["koszt"] = (
        d["uczciwe_blokady"] * par.k_pln
        + d["kolejka"] * par.koszt_przegladu_pln
        + d["wartosc_naduzyc"]
        - d["zatrzymana_wartosc"]
    )
    return d


def koszt_zespolu(par: ParametryDecyzji) -> float:
    """Pensje zespołu analityków za okres oceny (etaty z danych × koszt etatu z zalozenia.yaml × 3 miesiące)."""
    przeglad = par.zrodla["koszt_przegladu"]
    return przeglad["etaty"] * przeglad["koszt_etatu_miesiecznie_pln"] * MIESIACE_OKRESU


def podsumowanie(df: pd.DataFrame, d: pd.DataFrame, par: ParametryDecyzji) -> dict:
    t = d.sum()
    na_etat = par.pojemnosc_dziennie / par.zrodla["koszt_przegladu"]["etaty"]
    blok = df[df["decyzja"] == "blokada"]
    piatek = blok[blok["piatek_wieczor"]]
    kol = df[df["decyzja"] == "kolejka"]
    wynik = {
        "blokady": int(t["blokady"]),
        "blokady_naduzycia": int(t["blokady_naduzycia"]),
        "uczciwe_blokady": int(t["uczciwe_blokady"]),
        "blokady_wartosc_pln": round(float(t["blokady_wartosc"]), 2),
        "bilans_blokad_pln": round(float(t["blokady_wartosc"] - t["uczciwe_blokady"] * par.k_pln), 2),
        "piatek_18_24_blokady": int(len(piatek)),
        "piatek_18_24_naduzycia": int(piatek["z_etykieta"].sum()),
        "piatek_18_24_uczciwe": int((~piatek["z_etykieta"]).sum()),
        "kolejka": int(t["kolejka"]),
        "kolejka_dziennie": round(float(t["kolejka"]) / len(d), 2),
        "dni_z_pelna_kolejka": int((d["kolejka"] >= par.kolejka_dziennie).sum()),
        "kolejka_max_dziennie": int(d["kolejka"].max()),
        "etaty_na_srednia_kolejke": round(float(t["kolejka"]) / len(d) / na_etat, 2),
        "etaty_na_najwieksza_kolejke": round(float(d["kolejka"].max()) / na_etat, 2),
        "kolejka_naduzycia": int(t["kolejka_naduzycia"]),
        "kolejka_zlapane": round(float(par.skutecznosc * t["kolejka_naduzycia"]), 2),
        "kolejka_wartosc_pln": round(float(t["kolejka_wartosc"]), 2),
        "zatrzymane": round(float(t["zatrzymane"]), 2),
        "recall": round(float(t["zatrzymane"] / t["naduzycia"]), 4),
        "zatrzymana_wartosc_pln": round(float(t["zatrzymana_wartosc"]), 2),
        "recall_wartosc": round(float(t["zatrzymana_wartosc"] / t["wartosc_naduzyc"]), 4),
        "recall_wartosc_bez_skutecznosci": round(
            float((t["blokady_wartosc"] + t["kolejka_wartosc"]) / t["wartosc_naduzyc"]), 4
        ),
        "koszt_uczciwych_blokad_pln": round(float(t["uczciwe_blokady"] * par.k_pln), 2),
        "koszt_przegladow_pln": round(float(t["kolejka"] * par.koszt_przegladu_pln), 2),
        "niezatrzymana_wartosc_pln": round(float(t["wartosc_naduzyc"] - t["zatrzymana_wartosc"]), 2),
        "koszt_calkowity_pln": round(float(t["koszt"]), 2),
        "koszt_przy_stalym_zespole_pln": round(
            float(
                t["uczciwe_blokady"] * par.k_pln + t["wartosc_naduzyc"] - t["zatrzymana_wartosc"] + koszt_zespolu(par)
            ),
            2,
        ),
        "blokady_w_typach": {
            typ: {
                "blokady": int((blok["typ_zdarzenia"] == typ).sum()),
                "naduzycia": int(blok.loc[blok["typ_zdarzenia"] == typ, "z_etykieta"].sum()),
                "uczciwe": int((~blok.loc[blok["typ_zdarzenia"] == typ, "z_etykieta"]).sum()),
                "wartosc_naduzyc_pln": round(float(blok.loc[blok["typ_zdarzenia"] == typ, "wartosc"].sum()), 2),
            }
            for typ in TYPY
        },
        "kolejka_w_typach": {
            typ: {
                "kolejka": int((kol["typ_zdarzenia"] == typ).sum()),
                "naduzycia": int(kol.loc[kol["typ_zdarzenia"] == typ, "z_etykieta"].sum()),
            }
            for typ in TYPY
        },
    }
    if "p" in blok.columns and len(blok):
        sd = float(np.sqrt((blok["p"] * (1 - blok["p"])).sum()))
        wynik["blokady_suma_p"] = round(float(blok["p"].sum()), 2)
        wynik["blokady_suma_p_od"] = round(float(blok["p"].sum()) - 1.96 * sd, 2)
        wynik["blokady_suma_p_do"] = round(float(blok["p"].sum()) + 1.96 * sd, 2)
    return wynik


def przedzial(a: pd.Series, b: pd.Series) -> dict:
    """Różnica sum dziennych a − b i jej 95% przedział z losowań dni ze zwracaniem."""
    roznica = (a - b).to_numpy()
    los = np.random.default_rng(ZIARNO).integers(0, len(roznica), size=(LOSOWANIA, len(roznica)))
    sumy = roznica[los].sum(axis=1)
    return {
        "roznica": round(float(roznica.sum()), 2),
        "p2_5": round(float(np.percentile(sumy, 2.5)), 2),
        "p97_5": round(float(np.percentile(sumy, 97.5)), 2),
    }


def rules22(df: pd.DataFrame, par: ParametryDecyzji) -> tuple[dict, pd.DataFrame]:
    """RULES-22 tą samą miarą: blokady z danych, przeglądy = zdarzenia przejrzane przez analityków."""
    r = df.copy()
    r["decyzja"] = np.where(
        r["decyzja_regul"] == "blokada", "blokada", np.where(r["przegladniete"], "kolejka", "przepusc")
    )
    d = dzienne(r, par)
    wynik = podsumowanie(r, d, par)
    odrzucone = r[(r["decyzja"] == "kolejka") & (r["decyzja_analityka"] == "odrzuc") & r["z_etykieta"]]
    wynik["naprawde_odrzucone_naduzycia"] = int(len(odrzucone))
    return wynik, d


def ocen_wariant(
    baza: pd.DataFrame, p: pd.Series, par: ParametryDecyzji, wariant: str
) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    zdarzenia = baza.assign(p=baza["id_zdarzenia"].map(p))
    if zdarzenia["p"].isna().any():
        raise ValueError("Brak p dla części zdarzeń.")
    wynik = dec.decyduj(zdarzenia, par, **WARIANTY[wariant])
    d = dzienne(wynik, par)
    return wynik, podsumowanie(wynik, d, par), d


def top_n_w_typach(baza: pd.DataFrame, p: pd.Series, top_n: int = 100) -> dict:
    """Top 100 dziennie po samym p bez blokad (miara `porownanie.py`) w podziale na typy; remis jako wartość oczek."""
    df = baza.assign(p=baza["id_zdarzenia"].map(p))
    grupy = (
        df.groupby(["dzien", "p"]).size().rename("n").reset_index().sort_values(["dzien", "p"], ascending=[True, False])
    )
    grupy["przed"] = grupy.groupby("dzien")["n"].cumsum() - grupy["n"]
    grupy["szansa"] = np.clip(top_n - grupy["przed"], 0, grupy["n"]) / grupy["n"]
    szansa = df.merge(grupy[["dzien", "p", "szansa"]], on=["dzien", "p"], how="left")["szansa"].to_numpy()
    df["wybrane"] = szansa
    wynik = {}
    for typ in TYPY:
        m = df["typ_zdarzenia"] == typ
        wynik[typ] = {
            "wybrane": round(float(df.loc[m, "wybrane"].sum()), 2),
            "zlapane": round(float((df.loc[m, "wybrane"] * df.loc[m, "z_etykieta"]).sum()), 2),
            "naduzycia": int(df.loc[m, "z_etykieta"].sum()),
            "zlapana_wartosc_pln": round(float((df.loc[m, "wybrane"] * df.loc[m, "wartosc"]).sum()), 2),
        }
    wynik["razem"] = {
        k: round(sum(wynik[t][k] for t in TYPY), 2) for k in ("wybrane", "zlapane", "zlapana_wartosc_pln")
    }
    return wynik


def ocen(con) -> dict:
    par = parametry_decyzji(con)
    baza = zbior(con)
    p = prawdopodobienstwa(con)

    wyniki, dni, decyzje = {}, {}, {}
    for kal in KALIBRACJE:
        for war in WARIANTY:
            df, podsum, d = ocen_wariant(baza, p[kal], par, war)
            wyniki[f"{kal}/{war}"], dni[f"{kal}/{war}"], decyzje[f"{kal}/{war}"] = podsum, d, df
    r22, d_r22 = rules22(baza, par)

    # Ścieżka produkcyjna kontekstu (aktywna wersja z current.yaml i v4) daje te same decyzje co ocena.
    zgodnosc = {}
    for kal, wersja in (("platt_wspolna", "v3_lgbm_graf"), ("izotoniczna_w_typach", "v4_kalibracja_typow")):
        produkcja = dec.decyzje_okresu(con, OD, DO, par, wersja=wersja, **WARIANTY["decyzja"]).set_index(
            "id_zdarzenia"
        )["decyzja"]
        ocena = decyzje[f"{kal}/decyzja"].set_index("id_zdarzenia")["decyzja"]
        zgodnosc[kal] = int((produkcja.reindex(ocena.index) != ocena).sum())
    if any(zgodnosc.values()):
        raise ValueError(f"Decyzje kontekstu i oceny różnią się: {zgodnosc}")

    glowny = f"{WYBRANA}/decyzja"
    g, dg = wyniki[glowny], dni[glowny]
    s = {}
    d1 = przedzial(dg["zatrzymana_wartosc"], dni[f"{WYBRANA}/samo_p"]["zatrzymana_wartosc"])
    s["D1"] = {**d1, "obalil": bool(d1["p2_5"] <= 0)}
    s["D2"] = (
        {
            "bilans_blokad_pln": g["bilans_blokad_pln"],
            "blokady": g["blokady"],
            "obalil": bool(g["bilans_blokad_pln"] <= 0),
        }
        if g["blokady"]
        else {"blokady": 0, "obalil": None}
    )
    d5 = przedzial(dg["koszt"], d_r22["koszt"])
    s["D5"] = {
        **d5,
        "koszt_decyzji": g["koszt_calkowity_pln"],
        "koszt_rules22": r22["koszt_calkowity_pln"],
        "obalil": bool(d5["p97_5"] >= 0),
    }

    # D3: K i L z okresu kalibracji z etykietami znanymi w dniu wdrożenia.
    par_t = parametry_decyzji(con, okres_k=v3.OKRES_KALIBRACJI, okres_l=v3.OKRES_KALIBRACJI, etykiety_przed=v3.T)
    df_t, g_t, d_t = ocen_wariant(baza, p[WYBRANA], par_t, "decyzja")
    _, _, d_t_samo = ocen_wariant(baza, p[WYBRANA], par_t, "samo_p")
    d1_t = przedzial(d_t["zatrzymana_wartosc"], d_t_samo["zatrzymana_wartosc"])
    _, d_r22_t = rules22(baza, par_t)
    d5_t = przedzial(d_t["koszt"], d_r22_t["koszt"])
    werdykty_t = {
        "D1": bool(d1_t["p2_5"] <= 0),
        "D2": bool(g_t["bilans_blokad_pln"] <= 0) if g_t["blokady"] else None,
        "D5": bool(d5_t["p97_5"] >= 0),
    }
    s["D3"] = {
        "parametry": {"k_pln": par_t.k_pln, "l_pln": par_t.l_pln, "koszt_przegladu_pln": par_t.koszt_przegladu_pln},
        "progi_blokady": dec.progi_blokady(par_t),
        "progi_kolejki": dec.progi_kolejki(par_t),
        "wynik": g_t,
        "D1": d1_t,
        "D5": d5_t,
        "werdykty_q1_parametry": {k: s[k]["obalil"] for k in ("D1", "D2", "D5")},
        "werdykty_parametry_z_kalibracji": werdykty_t,
        "obalil": bool(any(werdykty_t[k] != s[k]["obalil"] for k in ("D1", "D2", "D5"))),
    }

    blok = decyzje[glowny][decyzje[glowny]["decyzja"] == "blokada"]
    uczciwe = blok[~blok["z_etykieta"]]
    typy_blokowane = sorted(blok["typ_zdarzenia"].unique())
    tlo = baza[baza["typ_zdarzenia"].isin(typy_blokowane)]
    udzial_tla = float(tlo["piatek_wieczor"].mean()) if len(tlo) else None
    if len(uczciwe):
        test = binomtest(int(uczciwe["piatek_wieczor"].sum()), len(uczciwe), udzial_tla, alternative="greater")
        udzial = float(uczciwe["piatek_wieczor"].mean())
        s["D4"] = {
            "uczciwe_blokady": int(len(uczciwe)),
            "w_oknie": int(uczciwe["piatek_wieczor"].sum()),
            "udzial": round(udzial, 4),
            "udzial_zdarzen": round(udzial_tla, 4),
            "typy": typy_blokowane,
            "p_wartosc": float(test.pvalue),
            "obalil": bool(udzial > udzial_tla and test.pvalue < 0.05),
        }
    else:
        s["D4"] = {"uczciwe_blokady": 0, "obalil": False}
    if g["blokady"]:
        s["D6"] = {
            "naduzycia": g["blokady_naduzycia"],
            "suma_p": g["blokady_suma_p"],
            "od": g["blokady_suma_p_od"],
            "do": g["blokady_suma_p_do"],
            "obalil": bool(not g["blokady_suma_p_od"] <= g["blokady_naduzycia"] <= g["blokady_suma_p_do"]),
        }
    else:
        s["D6"] = {"obalil": None}

    remisy = {}
    for war in WARIANTY:
        df = decyzje[f"{WYBRANA}/{war}"]
        szansa = oczekiwane_w_kolejce(df, par, **WARIANTY[war])
        d_ocz = dzienne(df, par, w_kolejce=szansa)
        remisy[war] = {
            "zatrzymana_wartosc_deterministycznie": wyniki[f"{WYBRANA}/{war}"]["zatrzymana_wartosc_pln"],
            "zatrzymana_wartosc_oczekiwana": round(float(d_ocz["zatrzymana_wartosc"].sum()), 2),
            "zatrzymane_deterministycznie": wyniki[f"{WYBRANA}/{war}"]["zatrzymane"],
            "zatrzymane_oczekiwane": round(float(d_ocz["zatrzymane"].sum()), 2),
            "koszt_oczekiwany_pln": round(float(d_ocz["koszt"].sum()), 2),
            "zdarzenia_w_remisie_na_granicy": int(((szansa > 0) & (szansa < 1)).sum()),
        }
    r = remisy["decyzja"]
    roznica = abs(r["zatrzymana_wartosc_deterministycznie"] - r["zatrzymana_wartosc_oczekiwana"])
    s["D7"] = {
        **r,
        "roznica_pct": round(100 * roznica / r["zatrzymana_wartosc_oczekiwana"], 2),
        "obalil": bool(roznica > PROG_REMISOW * r["zatrzymana_wartosc_oczekiwana"]),
    }
    d8 = przedzial(dg["koszt"], dni["platt_wspolna/decyzja"]["koszt"])
    s["D8"] = {
        **d8,
        "koszt_wybranej": g["koszt_calkowity_pln"],
        "koszt_wspolnej_platta": wyniki["platt_wspolna/decyzja"]["koszt_calkowity_pln"],
        "obalil": bool(d8["p97_5"] >= 0),
    }
    d9 = przedzial(
        dni[f"{WYBRANA}/p_razy_l_bez_warunku"]["zatrzymana_wartosc"], dni[f"{WYBRANA}/samo_p"]["zatrzymana_wartosc"]
    )
    s["D9"] = {**d9, "obalil": bool(d9["p2_5"] <= 0)}
    bez = dni[f"{WYBRANA}/p_razy_l_bez_warunku"]

    def staly(d: pd.DataFrame) -> pd.Series:
        return d["uczciwe_blokady"] * par.k_pln + d["wartosc_naduzyc"] - d["zatrzymana_wartosc"]

    d10 = przedzial(staly(dg), staly(bez))
    s["D10"] = {
        **d10,
        "koszt_decyzji": g["koszt_przy_stalym_zespole_pln"],
        "koszt_bez_warunku": wyniki[f"{WYBRANA}/p_razy_l_bez_warunku"]["koszt_przy_stalym_zespole_pln"],
        "obalil": bool(d10["p97_5"] >= 0),
    }
    for kod, v in s.items():
        v["werdykt"] = "nie policzono" if v["obalil"] is None else ("obalił" if v["obalil"] else "nie obalił")

    wszystkie = baza["wartosc"].sum()
    top100 = {kal: top_n_w_typach(baza, p[kal]) for kal in KALIBRACJE}
    return {
        "top100_w_typach": top100,
        "okres": {"od": OD, "do_wylacznie": DO, "etykiety": "eksport 2026-09-30"},
        "zbior": {
            "zdarzenia": int(len(baza)),
            "dni": int(baza["dzien"].nunique()),
            "naduzycia": int(baza["z_etykieta"].sum()),
            "wartosc_naduzyc_pln": round(float(wszystkie), 2),
            "piatek_18_24_zdarzenia": int(baza["piatek_wieczor"].sum()),
            "naduzycia_w_typach": {t: int(baza.loc[baza["typ_zdarzenia"] == t, "z_etykieta"].sum()) for t in TYPY},
        },
        "parametry": {**{k: v for k, v in par.opis().items() if k != "zrodla"}, "zrodla": par.zrodla},
        "progi_blokady": dec.progi_blokady(par),
        "progi_kolejki": dec.progi_kolejki(par),
        "kalibracja_wybrana": WYBRANA,
        "wybor_kalibracji": json.loads(WYNIKI_KALIBRACJI.read_text(encoding="utf-8"))["wybor"],
        "warianty": wyniki,
        "rules22": r22,
        "przepusc_wszystko": {
            "koszt_calkowity_pln": round(float(wszystkie), 2),
            "koszt_przy_stalym_zespole_pln": round(float(wszystkie) + koszt_zespolu(par), 2),
        },
        "koszt_zespolu_w_okresie_pln": koszt_zespolu(par),
        "remisy": remisy,
        "zgodnosc_z_kontekstem": zgodnosc,
        "sprawdziany": s,
    }


# ----------------------------------------------------------------------------- tabele


def _l(x, miejsca: int = 0) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def tabele(w: dict) -> str:
    par = w["parametry"]
    t_par = tabela_md(
        pd.DataFrame(
            [
                {
                    "Typ": t,
                    "L (zł)": _l(par["l_pln"][t], 2),
                    "K (zł)": _l(par["k_pln"], 2),
                    "Próg blokady K / (L + K)": _l(w["progi_blokady"][t], 4),
                    "Próg kolejki koszt / (L × 0,92)": _l(w["progi_kolejki"][t], 4),
                }
                for t in TYPY
            ]
        )
    )
    wiersze = []
    for klucz, m in [*w["warianty"].items(), ("RULES-22 (Nadużycia v0, decyzje z danych)/–", w["rules22"])]:
        kal, war = klucz.split("/")
        wiersze.append(
            {
                "Kalibracja": kal,
                "Kolejka": OPISY_WARIANTOW.get(war, "przejrzane przez analityków"),
                "Blokady (nadużycia / uczciwe)": f"{m['blokady']} ({m['blokady_naduzycia']} / {m['uczciwe_blokady']})",
                "W tym piątek 18-24 (nadużycia / uczciwe)": f"{m['piatek_18_24_blokady']} "
                f"({m['piatek_18_24_naduzycia']} / {m['piatek_18_24_uczciwe']})",
                "Kolejka (dziennie)": f"{_l(m['kolejka'])} ({_l(m['kolejka_dziennie'], 1)})",
                "Nadużycia w kolejce": m["kolejka_naduzycia"],
                "Złapane w kolejce (× 0,92)": _l(m["kolejka_zlapane"], 2),
                "Zatrzymane nadużycia": _l(m["zatrzymane"], 2),
                "Recall ważony wartością": f"{_l(100 * m['recall_wartosc'], 1)}%",
                "Koszt całkowity (zł)": _l(m["koszt_calkowity_pln"], 2),
                "Koszt przy stałym zespole (zł)": _l(m["koszt_przy_stalym_zespole_pln"], 2),
                "Etaty na średnią kolejkę": _l(m["etaty_na_srednia_kolejke"], 2),
            }
        )
    t_war = tabela_md(pd.DataFrame(wiersze))
    g = w["warianty"][f"{w['kalibracja_wybrana']}/decyzja"]
    t_typy = tabela_md(
        pd.DataFrame(
            [
                {
                    "Typ": t,
                    "Nadużycia w Q1 2026": w["zbior"]["naduzycia_w_typach"][t],
                    "Blokady": g["blokady_w_typach"][t]["blokady"],
                    "w tym nadużycia": g["blokady_w_typach"][t]["naduzycia"],
                    "w tym uczciwe": g["blokady_w_typach"][t]["uczciwe"],
                    "Wartość zablokowanych nadużyć (zł)": _l(g["blokady_w_typach"][t]["wartosc_naduzyc_pln"], 2),
                    "Kolejka": g["kolejka_w_typach"][t]["kolejka"],
                    "Nadużycia w kolejce": g["kolejka_w_typach"][t]["naduzycia"],
                }
                for t in TYPY
            ]
        )
    )
    t_top = tabela_md(
        pd.DataFrame(
            [
                {
                    "Kalibracja": kal,
                    "Typ": t,
                    "Wybrane": _l(w["top100_w_typach"][kal][t]["wybrane"], 0),
                    "Złapane / nadużycia": f"{_l(w['top100_w_typach'][kal][t]['zlapane'], 2)} / "
                    f"{w['top100_w_typach'][kal][t]['naduzycia']}",
                    "Złapana wartość (zł)": _l(w["top100_w_typach"][kal][t]["zlapana_wartosc_pln"], 2),
                }
                for kal in KALIBRACJE
                for t in TYPY
            ]
        )
    )
    return (
        f"### Parametry\n\n{t_par}\n### Warianty na Q1 2026\n\n{t_war}\n"
        f"### Decyzja (kalibracja wybrana) w typach zdarzeń\n\n{t_typy}\n"
        f"### Top 100 dziennie po samym p (miara porownanie.py) w typach zdarzeń\n\n{t_top}"
    )


def main() -> None:
    con = polacz()
    try:
        wyniki = ocen(con)
    finally:
        con.close()
    SCIEZKA_WYNIKOW.write_text(na_json(wyniki) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
    print(na_json({k: wyniki[k] for k in ("progi_blokady", "progi_kolejki", "sprawdziany", "remisy")}))
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
