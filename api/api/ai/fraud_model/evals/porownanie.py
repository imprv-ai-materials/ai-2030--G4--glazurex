"""Porównanie wersji Nadużyć na okresie testowym: 100 zdarzeń dziennie do przeglądu (generuje `porownanie.md` obok).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie

Wynik trafia do `wyniki_porownanie.json` i `porownanie.md` obok tego pliku; tabelę w `porownanie.md` generuje ten kod,
więc liczby zawsze pochodzą z ostatniego uruchomienia. `zapis_mlflow.py` czyta te same wyniki.

Okres testowy: zdarzenia z `ryzyko_zdarzenia` z czasem lokalnym 2026-01-01 – 2026-03-31 (Q1 2026) i etykiety
z `ryzyko_etykiety` w stanie na 2026-09-30 (zbiór oceny z `docs/c2_reguly.md`; tylko do oceny, nie do strojenia).

Każda wersja z `WERSJE` daje dla każdego zdarzenia okresu priorytet (wyżej = bardziej podejrzane) i to, czy je
blokuje. Miary:
- **Wybrane**: wszystkie zdarzenia, które wersja blokuje, i do tego w każdym dniu (czas lokalny) zdarzenia
  o najwyższym priorytecie spośród niezablokowanych, aż razem będzie ich 100. Sto to dzienna pojemność zespołu:
  4 analityków po 25 przeglądów (`ryzyko_analitycy`). Gdy na granicy jest remis (kilka zdarzeń o tym samym
  priorytecie, a miejsc mniej), liczymy wartość oczekiwaną przy losowej kolejności wewnątrz remisu.
- **Złapane nadużycia w top 100 dziennie**: zdarzenia z etykietą wśród wybranych (wartość oczekiwana). Zakładamy, że
  analityk rozpoznaje każde nadużycie, które dostanie; w Q1 2026 analitycy odrzucili 24 z 27 przejrzanych nadużyć.
- **Recall**: złapane / wszystkie nadużycia z etykietą w okresie.
- **Precyzja**: złapane / wybrane.
- **Recall ważony wartością**: suma `kwota_straty_pln` złapanych / suma `kwota_straty_pln` wszystkich nadużyć.
- **Uczciwe blokady**: zdarzenia zablokowane przez wersję, które nie mają etykiety nadużycia.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem:
- T1. Wartość oczekiwana jest policzona dobrze. Sprawdzian: 1 000 losowań kolejności w remisach (ziarno 0; liczba
  nadużyć wśród wybranych z remisu ma rozkład hipergeometryczny). Próg: średnia losowań różni się od wartości
  oczekiwanej o więcej niż 3 błędy standardowe średniej.
- T2. Wersja wybiera nadużycia lepiej niż los. Linia bazowa: 100 losowych zdarzeń dziennie, bez blokad, 1 000 losowań
  (ziarno 0). Próg: złapane nie więcej niż 97,5. percentyl losowań.
- T3 (tylko `v0_reguly`, bo tylko dla niej znamy prawdziwe przeglądy). Miara oddaje to, co naprawdę trafiło do
  analityków: wśród zdarzeń zablokowanych albo przejrzanych (`przegladniete`) w Q1 2026 jest tyle nadużyć z etykietą,
  ile przewiduje miara. Próg: ta liczba leży poza przedziałem od 2,5. do 97,5. percentyla losowań z T1.

Nowa wersja potrzebuje własnego wpisu w `WERSJE` (katalog z `versions/`, funkcja `priorytety(con, od, do)`;
kontrakt: `ai/fraud_model/base.py`). Wersje z uczonym modelem (v2, v3) czytają zapisane artefakty, więc najpierw
trzeba je wytrenować (`python -m api.ai.fraud_model.versions.<wersja>.model`).

`zbior_oceny` przyjmuje też dzień odcięcia etykiet (`etykiety_przed`): liczą się wtedy tylko etykiety z `data_etykiety`
wcześniejszą niż ten dzień. Ocena wersji zawsze bierze etykiety z eksportu; odcięcie służy do wyboru wariantu na danych
znanych w dniu wdrożenia (`versions/v3_lgbm`) i do sprawdzianów w `evals/c2_lgbm.py`.
"""

import importlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.evals.c2_reguly import DO, EKSPORT, LOKALNY, OD

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_porownanie.json"
SCIEZKA_TABELI = KATALOG / "porownanie.md"
TOP_N = 100
ZIARNO, LOSOWANIA = 0, 1_000
OKRES = "Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny)"

# Katalog wersji -> moduł. Moduł ładujemy dopiero przy ocenie (`modul_wersji`), bo PyTorch (v2_ae) i LightGBM (v3)
# nie mogą liczyć w jednym procesie (opis w `ai/fraud_model/__init__.py`).
# Wersje `*_przeciek_*` są celowo błędne (docs/c2_przecieki.md): liczymy je tylko do porównania, nie wdrażamy.
WERSJE = {
    w: f"api.ai.fraud_model.versions.{w}.model"
    for w in (
        "v0_reguly",
        "v2_if",
        "v2_ae",
        "v2_hybryda",
        "v3_lgbm",
        "v3_lgbm_graf",
        "v3_lgbm_przeciek_sasiedzi",
        "v3_lgbm_przeciek_status",
        "v4_kalibracja_typow",
        "v4_retrening",
    )
}


def modul_wersji(wersja: str):
    """Moduł wersji z `versions/` (z `NAZWA`, `OPIS` i `priorytety`), ładowany przy pierwszym użyciu."""
    return importlib.import_module(WERSJE[wersja])


ZAPYTANIE_ZBIORU = f"""
SELECT r.id_zdarzenia,
       {LOKALNY}::DATE AS dzien,
       e.id_zdarzenia IS NOT NULL AS z_etykieta,
       coalesce(e.kwota_straty_pln, 0) AS wartosc
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
ORDER BY r.id_zdarzenia
"""

# T3: co naprawdę dostali analitycy i co zablokowały reguły (decyzje zapisane w danych).
ZAPYTANIE_PRZEGLADOW = f"""
SELECT count(*) AS zdarzenia,
       count(e.id_zdarzenia) AS z_etykieta,
       count(*) FILTER (WHERE r.decyzja_regul = 'blokada') AS blokady,
       count(*) FILTER (WHERE r.przegladniete) AS przejrzane
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
  AND (r.decyzja_regul = 'blokada' OR r.przegladniete)
"""


# Dzień po eksporcie: domyślnie liczą się wszystkie etykiety, które dotarły do eksportu.
PO_EKSPORCIE = "2026-10-01"


def zbior_oceny(con, od: str = OD, do: str = DO, etykiety_przed: str = PO_EKSPORCIE) -> pd.DataFrame:
    """Zdarzenia z czasem lokalnym w [od, do); etykieta, gdy `data_etykiety` < `etykiety_przed` (domyślnie każda)."""
    return con.execute(ZAPYTANIE_ZBIORU, {"od": od, "do": do, "przed": etykiety_przed}).df()


def grupy_wyboru(zbior: pd.DataFrame, ranking: pd.DataFrame, top_n: int = TOP_N) -> pd.DataFrame:
    """Grupy (dzień, blokada, priorytet) z liczbą wybranych zdarzeń: blokady w całości, reszta do top_n dziennie."""
    df = zbior.merge(ranking[["id_zdarzenia", "priorytet", "blokada"]], on="id_zdarzenia", how="left")
    if len(df) != len(zbior) or df["priorytet"].isna().any():
        raise ValueError("Wersja musi dać dokładnie jeden priorytet każdemu zdarzeniu okresu.")
    df["blokada"] = df["blokada"].astype(bool)
    g = (
        df.groupby(["dzien", "blokada", "priorytet"])
        .agg(n=("id_zdarzenia", "size"), naduzycia=("z_etykieta", "sum"), wartosc=("wartosc", "sum"))
        .reset_index()
        .sort_values(["dzien", "blokada", "priorytet"], ascending=[True, False, False], kind="stable")
        .reset_index(drop=True)
    )
    blokady_dnia = g[g["blokada"]].groupby("dzien")["n"].sum()
    miejsca = (top_n - g["dzien"].map(blokady_dnia).fillna(0)).clip(lower=0)
    przed = g["n"].where(~g["blokada"], 0).groupby(g["dzien"]).cumsum() - g["n"].where(~g["blokada"], 0)
    g["wybrane"] = np.where(g["blokada"], g["n"], np.clip(miejsca - przed, 0, g["n"])).astype(int)
    g["frakcja"] = g["wybrane"] / g["n"]
    return g


def miary(g: pd.DataFrame) -> dict:
    naduzycia, wartosc = int(g["naduzycia"].sum()), float(g["wartosc"].sum())
    zlapane = float((g["frakcja"] * g["naduzycia"]).sum())
    zlapana_wartosc = float((g["frakcja"] * g["wartosc"]).sum())
    wybrane = int(g["wybrane"].sum())
    blok = g[g["blokada"]]
    return {
        "dni": int(g["dzien"].nunique()),
        "zdarzenia": int(g["n"].sum()),
        "naduzycia": naduzycia,
        "wartosc_naduzyc_pln": round(wartosc, 2),
        "wybrane": wybrane,
        "wybrane_na_dzien": round(wybrane / g["dzien"].nunique(), 2),
        "blokady": int(blok["n"].sum()),
        "zlapane": round(zlapane, 2),
        "zlapana_wartosc_pln": round(zlapana_wartosc, 2),
        "recall": round(zlapane / naduzycia, 4),
        "precyzja": round(zlapane / wybrane, 5),
        "recall_wartosc": round(zlapana_wartosc / wartosc, 4),
        "uczciwe_blokady": int((blok["n"] - blok["naduzycia"]).sum()),
    }


def losowania_wyboru(g: pd.DataFrame, rng: np.random.Generator, losowania: int = LOSOWANIA) -> np.ndarray:
    """T1: liczba złapanych przy losowej kolejności w remisach (hipergeometryczna liczba nadużyć w części remisu)."""
    pelne = g[g["frakcja"] == 1]
    czesciowe = g[(g["frakcja"] > 0) & (g["frakcja"] < 1)]
    stale = int(pelne["naduzycia"].sum())
    if czesciowe.empty:
        return np.full(losowania, stale)
    dobre = czesciowe["naduzycia"].to_numpy(dtype=np.int64)
    zle = (czesciowe["n"] - czesciowe["naduzycia"]).to_numpy(dtype=np.int64)
    ile = czesciowe["wybrane"].to_numpy(dtype=np.int64)
    return stale + rng.hypergeometric(dobre, zle, ile, size=(losowania, len(czesciowe))).sum(axis=1)


def losowa_linia_bazowa(zbior: pd.DataFrame, rng: np.random.Generator, top_n: int = TOP_N) -> dict:
    """T2: 100 losowych zdarzeń dziennie, bez blokad."""
    dni = zbior.groupby("dzien").agg(n=("id_zdarzenia", "size"), naduzycia=("z_etykieta", "sum"))
    ile = np.minimum(dni["n"].to_numpy(), top_n)
    dobre = dni["naduzycia"].to_numpy(dtype=np.int64)
    los = rng.hypergeometric(dobre, dni["n"].to_numpy() - dobre, ile, size=(LOSOWANIA, len(dni))).sum(axis=1)
    return {
        "oczekiwane": round(float((ile / dni["n"].to_numpy() * dobre).sum()), 2),
        "srednia": round(float(los.mean()), 2),
        "p97_5": float(np.percentile(los, 97.5)),
        "max": int(los.max()),
    }


def ocen_wersje(con, wersja: str, zbior: pd.DataFrame) -> dict:
    modul = modul_wersji(wersja)
    g = grupy_wyboru(zbior, modul.priorytety(con, OD, DO))
    wynik = {"nazwa": modul.NAZWA, "opis": modul.OPIS, "miary": miary(g)}
    rng = np.random.default_rng(ZIARNO)
    los = losowania_wyboru(g, rng)
    blad = float(los.std(ddof=1) / np.sqrt(len(los)))
    t1 = {
        "oczekiwane": wynik["miary"]["zlapane"],
        "srednia_losowan": round(float(los.mean()), 3),
        "blad_standardowy": round(blad, 4),
        "p2_5": float(np.percentile(los, 2.5)),
        "p97_5": float(np.percentile(los, 97.5)),
    }
    t1["obalil"] = bool(abs(t1["srednia_losowan"] - t1["oczekiwane"]) > 3 * blad)
    linia = losowa_linia_bazowa(zbior, np.random.default_rng(ZIARNO))
    t2 = {"zlapane": wynik["miary"]["zlapane"], "losowo": linia}
    t2["obalil"] = bool(wynik["miary"]["zlapane"] <= linia["p97_5"])
    sprawdziany = {"T1": t1, "T2": t2}
    if wersja == "v0_reguly":
        naprawde = con.execute(ZAPYTANIE_PRZEGLADOW, {"od": OD, "do": DO}).df().iloc[0]
        t3 = {key: int(naprawde[key]) for key in ("zdarzenia", "z_etykieta", "blokady", "przejrzane")}
        t3.update({"p2_5": t1["p2_5"], "p97_5": t1["p97_5"]})
        t3["obalil"] = bool(not (t1["p2_5"] <= t3["z_etykieta"] <= t1["p97_5"]))
        sprawdziany["T3"] = t3
    for s in sprawdziany.values():
        s["werdykt"] = "obalił" if s["obalil"] else "nie obalił"
    wynik["sprawdziany"] = sprawdziany
    return wynik


def _liczba(x: float, miejsca: int = 0) -> str:
    tekst = f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return tekst.replace("-", "−")


def _procent(x: float, miejsca: int = 1) -> str:
    return _liczba(100 * x, miejsca) + "%"


def tabela_porownania(wyniki: dict) -> str:
    z = wyniki["zbior"]
    wiersze = [
        "# Porównanie wersji Nadużyć",
        "",
        "Plik generuje `api/api/ai/fraud_model/evals/porownanie.py` (nie edytuj ręcznie). "
        "Raporty: `docs/c2_reguly.md` (v0, v1), `docs/c2_anomalie.md` (v2), `docs/c2_lgbm.md` (v3), "
        "`docs/c2_przecieki.md` (v3 z grafem i wersje z przeciekiem: nie wdrażać), `docs/c2_decyzja.md` (v4: "
        "kalibracja w typach; decyzja kosztowa z `ryzyko_bc` ma własne miary w `wyniki_c2_decyzja.json`).",
        "Wiersze w `evals/porownanie.md` w katalogu głównym repozytorium to oficjalna historia wersji (zasada 4), a",
        "każda wersja ma przebieg o nazwie swojego katalogu w eksperymencie MLflow `fraud` (`zapis_mlflow.py`).",
        "",
        f"Okres testowy: {OKRES}, etykiety `ryzyko_etykiety` w stanie na {EKSPORT}. W okresie jest "
        f"{_liczba(z['zdarzenia'])} zdarzeń z {z['dni']} dni i {_liczba(z['naduzycia'])} nadużyć z etykietą "
        f"o wartości {_liczba(z['wartosc_naduzyc_pln'], 2)} zł. Okres służy tylko do oceny, nie do strojenia.",
        "",
        "Jak liczymy (szczegóły w opisie `porownanie.py`):",
        "",
        f"- **Top {TOP_N} dziennie**: wszystkie zdarzenia, które wersja blokuje, i do tego w każdym dniu zdarzenia",
        f"  o najwyższym priorytecie, aż razem będzie ich {TOP_N} (4 analityków po 25 przeglądów).",
        "  Remis na granicy: wartość oczekiwana przy losowej kolejności, stąd ułamki.",
        "- **Złapane nadużycia**: nadużycia z etykietą wśród wybranych zdarzeń, przy założeniu, że analityk rozpoznaje",
        "  każde nadużycie, które dostanie.",
        "- **Recall**: złapane / wszystkie nadużycia okresu. **Precyzja**: złapane / wybrane zdarzenia.",
        "- **Recall ważony wartością**: wartość złapanych / wartość wszystkich nadużyć (`kwota_straty_pln`).",
        "- **Uczciwe blokady**: blokady bez etykiety nadużycia (koszt K każdej: `ryzyko_bc/zalozenia.yaml`).",
        "",
        "| Wersja | Okres testowy | Złapane nadużycia w top 100 dziennie | Recall | Precyzja | Recall ważony wartością "
        "| Uczciwe blokady |",
        "|---|---|---|---|---|---|---|",
    ]
    for katalog, w in wyniki["wersje"].items():
        m = w["miary"]
        wiersze.append(
            f"| {w['nazwa']} (`{katalog}`) | {OKRES} | {_liczba(m['zlapane'], 2)} z {_liczba(m['naduzycia'])} "
            f"| {_procent(m['recall'])} | {_procent(m['precyzja'], 2)} | {_procent(m['recall_wartosc'])} "
            f"| {_liczba(m['uczciwe_blokady'])} |"
        )
    wiersze += ["", "## Sprawdziany", ""]
    for katalog, w in wyniki["wersje"].items():
        m, s = w["miary"], w["sprawdziany"]
        t1, t2 = s["T1"], s["T2"]
        wiersze.append(
            f"- **{w['nazwa']} (`{katalog}`)**: wybrane zdarzenia: {_liczba(m['wybrane'])} "
            f"({_liczba(m['wybrane_na_dzien'], 2)} dziennie), w tym blokady: {_liczba(m['blokady'])}; złapana wartość: "
            f"{_liczba(m['zlapana_wartosc_pln'], 2)} zł."
        )
        wiersze.append(
            f"  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań "
            f"{_liczba(t1['srednia_losowan'], 3)} wobec {_liczba(t1['oczekiwane'], 2)} "
            f"(błąd standardowy {_liczba(t1['blad_standardowy'], 4)}; "
            f"przedział 2,5.-97,5. percentyla {_liczba(t1['p2_5'])}-{_liczba(t1['p97_5'])}): {t1['werdykt']}."
        )
        wiersze.append(
            f"  - T2, lepiej niż 100 losowych zdarzeń dziennie: {_liczba(t2['zlapane'], 2)} wobec średnio "
            f"{_liczba(t2['losowo']['srednia'], 2)} i 97,5. percentyla {_liczba(t2['losowo']['p97_5'])} przy "
            f"losowym wyborze: {t2['werdykt']}."
        )
        if "T3" in s:
            t3 = s["T3"]
            wiersze.append(
                f"  - T3, zgodność z prawdziwymi przeglądami: zdarzenia naprawdę zablokowane albo przejrzane w okresie "
                f"(blokady: {_liczba(t3['blokady'])}, przeglądy: {_liczba(t3['przejrzane'])}, razem: "
                f"{_liczba(t3['zdarzenia'])}) zawierają nadużycia z etykietą: {_liczba(t3['z_etykieta'])}, wobec "
                f"przedziału {_liczba(t3['p2_5'])}-{_liczba(t3['p97_5'])} z T1: {t3['werdykt']}."
            )
    return "\n".join(wiersze) + "\n"


def main() -> None:
    con = polacz()
    zbior = zbior_oceny(con)
    wersje = {wersja: ocen_wersje(con, wersja, zbior) for wersja in WERSJE}
    pierwsza = next(iter(wersje.values()))["miary"]
    wyniki = {
        "okres": {"od": OD, "do_wylacznie": DO, "opis": OKRES, "etykiety_na": EKSPORT},
        "top_n": TOP_N,
        "zbior": {k: pierwsza[k] for k in ("zdarzenia", "dni", "naduzycia", "wartosc_naduzyc_pln")},
        "wersje": wersje,
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    SCIEZKA_TABELI.write_text(tabela_porownania(wyniki), encoding="utf-8")
    print(SCIEZKA_TABELI.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
