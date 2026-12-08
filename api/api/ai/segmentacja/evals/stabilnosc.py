"""Stabilność segmentów z miesiąca na miesiąc: migawka 2026-08-31 a 2026-09-30 (raport docs/c1_stabilnosc.md).

Uruchomienie z katalogu głównego repozytorium. W bazie muszą być `konta_techniczne` i `cechy_segmentacji` dla obu dni,
a w `versions/v2_hdbscan/artefakty/` zapisany model (odtwarza go
`python -m api.ai.segmentacja.versions.v2_hdbscan.model`).
R, F i M dla Segmentacji v2 kod liczy w pamięci zapytaniem `rfm.sql`.

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.stabilnosc

Wynik trafia do `evals/wyniki_stabilnosc.json` i `evals/tabele_stabilnosc.md`.

Ustawienia zapisane 2026-12-08 przed pierwszym uruchomieniem:
- Dwie wersje: Segmentacja v4 (`v2_hdbscan`: 12 cech, UMAP, HDBSCAN z min_cluster_size = 4 000) i Segmentacja v2
  (`v1_rfm_log`: k-means k = 5 na R, log1p(F), log1p(M)). Obie z ziarnem 0 i ustawieniami swojej wersji.
- Dwa tryby. „Model sierpniowy”: wersja dopasowana na 2026-08-31 przypisuje członków z 2026-09-30 (HDBSCAN przez
  `UMAP.transform` i `hdbscan.approximate_predict`, k-means przez `predict`). „Model od nowa”: wersja dopasowana od nowa
  na 2026-09-30 (HDBSCAN: zapisany model `v2_hdbscan`; k-means: `v1_rfm_log` z ziarnem 0, czyli Segmentacja v2 tak, jak
  ją oceniono). Segment sierpniowy to w obu trybach segment z dopasowania wersji na 2026-08-31.
- Członkowie: obecni w obu migawkach `cechy_segmentacji` (bez kont technicznych). Członkowie, którzy wypadli z okna
  albo do niego doszli, nie mają pary i liczymy ich osobno.
- Numery klastrów dopasowuje algorytm węgierski (`scipy.optimize.linear_sum_assignment`, maksimum wspólnych członków)
  na tabeli krzyżowej sierpień × wrzesień bez szumu. Para bez wspólnych członków nie jest dopasowaniem. Wrześniowy
  klaster bez pary to „nowy”. Szum (−1) nie jest segmentem i nie bierze udziału w dopasowaniu.
- Miara główna: odsetek członków z segmentem w sierpniu (nie szum), którzy we wrześniu są w dopasowanym segmencie.
  Członek, który z segmentu przeszedł do szumu, nie został. Obok: ARI (szum jako osobna grupa) i macierz przepływów.

Sprawdziany zapisane przed pierwszym uruchomieniem. Znałem już wyniki z innych migawek: v4 z modelem sprzed roku miała
ARI 0,823 (docs/c1_hdbscan.md, sprawdzian 9), a v2 0,491 (docs/c1_rfm.md, sprawdzian 19), więc sprawdzian 3 nie jest
ślepy. Okna obu migawek pokrywają się w 23 z 24 miesięcy, więc wysokie odsetki są tu łatwiejsze niż rok do roku.
1. Każdy z czterech wariantów: przepływy nie są przypadkowe. Sprawdzian: wrześniowe segmenty losowo przemieszane między
   członkami, 20 razy, za każdym razem z dopasowaniem węgierskim. Obala: odsetek <= najwyższy z 20 losowych.
2. Każdy z czterech wariantów: segmenty są trwałe z miesiąca na miesiąc. Obala: odsetek < 90%.
3. Segmentacja v4 jest trwalsza niż v2. Obala: w którymkolwiek trybie odsetek v4 <= odsetek v2.
4. Segment zależy od tego, jak członek kupuje, a nie od upływu czasu. Sprawdzian: w trybie modelu sierpniowego odsetek
   wśród członków, którzy we wrześniu 2026 nic nie kupili (R na 2026-09-30 co najmniej 30 dni); ich cechy zmieniły się
   tylko przez upływ czasu, wypadnięcie zakupów z września 2024 z okna i zwroty zgłoszone we wrześniu.
   Obala: odsetek < 95% dla którejkolwiek wersji.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from sklearn.metrics import adjusted_rand_score

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.cechy import wczytaj_cechy
from api.ai.segmentacja.evals.cechy_sprawdziany import SKROTY, pl, tabela_md
from api.ai.segmentacja.evals.ocena_v2_hdbscan import profil
from api.ai.segmentacja.rfm import sprawdz_okno, zapytanie_rfm
from api.ai.segmentacja.versions import v1_rfm_log
from api.ai.segmentacja.versions.v2_hdbscan import model as v4

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_stabilnosc.json"
TABELE = KATALOG / "tabele_stabilnosc.md"
SIERPIEN = date(2026, 8, 31)
WRZESIEN = date(2026, 9, 30)
PERMUTACJE = 20
PROG_ZOSTALI_PCT = 90.0
PROG_BEZ_ZAKUPU_PCT = 95.0
DNI_MIESIACA = 30

WARIANTY = {
    "v4_model_sierpniowy": ("Segmentacja v4 (`v2_hdbscan`)", "model z sierpnia przypisuje wrzesień"),
    "v4_od_nowa": ("Segmentacja v4 (`v2_hdbscan`)", "model dopasowany od nowa na wrześniu"),
    "v2_model_sierpniowy": ("Segmentacja v2 (`v1_rfm_log`)", "model z sierpnia przypisuje wrzesień"),
    "v2_od_nowa": ("Segmentacja v2 (`v1_rfm_log`)", "model dopasowany od nowa na wrześniu"),
}


# --------------------------------------------------------------------------------------------------------------------
# Dopasowanie numerów i przepływy
# --------------------------------------------------------------------------------------------------------------------


def tabela_krzyzowa(przed: np.ndarray, po: np.ndarray) -> tuple[list[int], list[int], np.ndarray]:
    """Liczba członków w każdej parze (klaster przed, klaster po), bez szumu."""
    a = sorted(set(przed.tolist()) - {SEGMENT_POZA})
    b = sorted(set(po.tolist()) - {SEGMENT_POZA})
    ia, ib = {k: i for i, k in enumerate(a)}, {k: j for j, k in enumerate(b)}
    oba = (przed != SEGMENT_POZA) & (po != SEGMENT_POZA)
    c = np.zeros((len(a), len(b)), dtype=np.int64)
    np.add.at(c, (np.array([ia[x] for x in przed[oba]], dtype=int), np.array([ib[x] for x in po[oba]], dtype=int)), 1)
    return a, b, c


def dopasuj_numery(przed: np.ndarray, po: np.ndarray) -> dict[int, int]:
    """Mapa: numer klastra po -> numer klastra przed (algorytm węgierski; para bez wspólnych członków odpada)."""
    a, b, c = tabela_krzyzowa(przed, po)
    if c.size == 0:
        return {}
    wiersze, kolumny = linear_sum_assignment(c, maximize=True)
    return {b[j]: a[i] for i, j in zip(wiersze, kolumny) if c[i, j] > 0}


def przenumeruj(po: np.ndarray, mapa: dict[int, int], przesuniecie: int) -> np.ndarray:
    """Numery po w numeracji przed; klaster bez pary dostaje numer + `przesuniecie` (nowy), szum zostaje szumem."""
    wynik = np.array([mapa.get(int(x), int(x) + przesuniecie) for x in po], dtype=np.int64)
    wynik[po == SEGMENT_POZA] = SEGMENT_POZA
    return wynik


def odsetek_zostalych(przed: np.ndarray, po: np.ndarray) -> float:
    mapa = dopasuj_numery(przed, po)
    po_dop = przenumeruj(po, mapa, przesuniecie=10_000)
    z_segmentem = przed != SEGMENT_POZA
    return float(100 * ((po_dop == przed) & z_segmentem).sum() / z_segmentem.sum())


def porownaj(przed: np.ndarray, po: np.ndarray, kupil: np.ndarray) -> dict:
    """Odsetek zostających, ARI, dopasowanie numerów, przepływy i linia bazowa z permutacji."""
    przesuniecie = 10_000
    mapa = dopasuj_numery(przed, po)
    po_dop = przenumeruj(po, mapa, przesuniecie)
    z_segmentem = przed != SEGMENT_POZA
    zostal = (po_dop == przed) & z_segmentem
    kolejnosc = [int(k) for k in pd.Series(przed[z_segmentem]).value_counts().index]
    nowe = sorted({int(x) for x in po_dop if x >= przesuniecie})
    kolumny = kolejnosc + nowe + [SEGMENT_POZA]
    wiersze = kolejnosc + [SEGMENT_POZA]
    przeplywy = pd.crosstab(pd.Series(przed, name="sierpien"), pd.Series(po_dop, name="wrzesien"))
    przeplywy = przeplywy.reindex(index=wiersze, columns=kolumny, fill_value=0)

    def grupa(maska: np.ndarray) -> dict:
        m = maska & z_segmentem
        return {"czlonkowie": int(maska.sum()), "z_segmentem": int(m.sum()), "zostali_pct": _pct(zostal[m])}

    rng_wyniki = []
    for ziarno in range(PERMUTACJE):
        rng_wyniki.append(odsetek_zostalych(przed, np.random.default_rng(ziarno).permutation(po)))
    return {
        "czlonkowie": len(przed),
        "z_segmentem_w_sierpniu": int(z_segmentem.sum()),
        "zostali": int(zostal.sum()),
        "zostali_pct": _pct(zostal[z_segmentem]),
        "zostali_wliczajac_szum_pct": _pct(po_dop == przed),
        "z_segmentu_do_szumu": int((z_segmentem & (po == SEGMENT_POZA)).sum()),
        "ari": float(adjusted_rand_score(przed, po)),
        "klastry_sierpien": len(set(przed.tolist()) - {SEGMENT_POZA}),
        "klastry_wrzesien": len(set(po.tolist()) - {SEGMENT_POZA}),
        "szum_sierpien_pct": _pct(przed == SEGMENT_POZA),
        "szum_wrzesien_pct": _pct(po == SEGMENT_POZA),
        "dopasowanie": {str(k): int(v) for k, v in sorted(mapa.items())},
        "dopasowanie_to_tozsamosc": all(k == v for k, v in mapa.items()),
        "nowe_klastry_wrzesnia": [x - przesuniecie for x in nowe],
        "kupili_we_wrzesniu": grupa(kupil),
        "nie_kupili_we_wrzesniu": grupa(~kupil),
        "permutacje": rng_wyniki,
        "przeplywy": {
            "wiersze": wiersze,
            "kolumny": [int(k) for k in kolumny],
            "liczby": przeplywy.to_numpy().tolist(),
        },
    }


def _pct(maska: np.ndarray) -> float:
    return float(100 * np.asarray(maska).mean()) if len(maska) else float("nan")


# --------------------------------------------------------------------------------------------------------------------
# Dane i modele
# --------------------------------------------------------------------------------------------------------------------


def rfm_w_pamieci(con, t0: date) -> pd.DataFrame:
    """R, F i M z `rfm.sql` dla t0 (bez zapisu w bazie) ze znacznikiem konta technicznego."""
    sprawdz_okno(con, t0)
    rfm = con.execute(zapytanie_rfm(), {"t0": t0}).df().set_index("id_czlonka").sort_index()
    techniczne = set(con.execute("SELECT id_czlonka FROM konta_techniczne").df()["id_czlonka"])
    rfm["konto_techniczne"] = rfm.index.isin(techniczne)
    return rfm


def segmenty(con) -> tuple[pd.DataFrame, dict]:
    """Segmenty sierpnia i września dla członków obecnych w obu migawkach (kolumny po wariantach)."""
    c_sier, c_wrz = wczytaj_cechy(con, SIERPIEN), wczytaj_cechy(con, WRZESIEN)
    r_sier, r_wrz = rfm_w_pamieci(con, SIERPIEN), rfm_w_pamieci(con, WRZESIEN)
    wspolni = c_sier.index.intersection(c_wrz.index).sort_values()
    if r_sier.loc[wspolni, "konto_techniczne"].any() or r_wrz.loc[wspolni, "konto_techniczne"].any():
        raise ValueError("W cechy_segmentacji nie powinno być kont technicznych.")

    v4_sier = v4.Model(ziarno=0).dopasuj(c_sier)
    v4_wrz = v4.Model.wczytaj()
    opis = json.loads(v4.OPIS_ARTEFAKTOW.read_text(encoding="utf-8"))
    v4_wrz_uczace = v4_wrz.segmenty_uczace()
    if _sha(v4_wrz_uczace.reindex(c_wrz.index).to_numpy()) != opis["etykiety_sha256"]:
        raise ValueError("Zapisany model v2_hdbscan daje inne segmenty niż w artefakty.json.")
    v2_sier = v1_rfm_log.Model(ziarno=0).dopasuj(r_sier)
    v2_wrz = v1_rfm_log.Model(ziarno=0).dopasuj(r_wrz)

    s = pd.DataFrame(index=wspolni)
    s["v4_sierpien"] = v4_sier.segmenty_uczace().reindex(wspolni)
    s["v4_model_sierpniowy"] = v4_sier.przypisz(c_wrz.loc[wspolni])
    s["v4_od_nowa"] = v4_wrz_uczace.reindex(wspolni)
    s["v2_sierpien"] = v2_sier.przypisz(r_sier).reindex(wspolni)
    s["v2_model_sierpniowy"] = v2_sier.przypisz(r_wrz).reindex(wspolni)
    s["v2_od_nowa"] = v2_wrz.przypisz(r_wrz).reindex(wspolni)
    s["kupil_we_wrzesniu"] = c_wrz.loc[wspolni, "r_dni"] < DNI_MIESIACA
    if s.isna().any().any():
        raise ValueError("Brak segmentu dla części członków obecnych w obu migawkach.")
    opis_zbioru = {
        "czlonkowie_sierpien": len(c_sier),
        "czlonkowie_wrzesien": len(c_wrz),
        "w_obu": len(wspolni),
        "tylko_sierpien": int(len(c_sier.index.difference(c_wrz.index))),
        "tylko_wrzesien": int(len(c_wrz.index.difference(c_sier.index))),
        "kupili_we_wrzesniu": int(s["kupil_we_wrzesniu"].sum()),
        "klastry_v4_sierpien_wszyscy": int(len(set(v4_sier.segmenty_uczace().tolist()) - {SEGMENT_POZA})),
        "szum_v4_sierpien_wszyscy_pct": _pct(v4_sier.segmenty_uczace().to_numpy() == SEGMENT_POZA),
        # Profile segmentów modeli sierpniowych na cechach z 2026-08-31 (wszyscy członkowie sierpnia).
        "profil_v4_sierpien": profil(c_sier, v4_sier.segmenty_uczace().reindex(c_sier.index).to_numpy()),
        "profil_v2_sierpien": profil(c_sier, v2_sier.przypisz(r_sier).reindex(c_sier.index).to_numpy()),
    }
    return s, opis_zbioru


def _sha(etykiety: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(etykiety, dtype="int64").tobytes()).hexdigest()


def ocen(s: pd.DataFrame, opis_zbioru: dict) -> dict:
    kupil = s["kupil_we_wrzesniu"].to_numpy()
    wyniki = {"zbior": opis_zbioru, "warianty": {}}
    for nazwa in WARIANTY:
        wersja = nazwa.split("_")[0]
        wyniki["warianty"][nazwa] = porownaj(
            s[f"{wersja}_sierpien"].to_numpy(dtype="int64"), s[nazwa].to_numpy(dtype="int64"), kupil
        )
    w = wyniki["warianty"]
    wyniki["sprawdziany"] = {
        "1_nie_przypadek": {
            n: {"najwyzszy_losowy": max(d["permutacje"]), "obalil": d["zostali_pct"] <= max(d["permutacje"])}
            for n, d in w.items()
        },
        "2_trwalosc": {
            n: {"zostali_pct": d["zostali_pct"], "obalil": d["zostali_pct"] < PROG_ZOSTALI_PCT} for n, d in w.items()
        },
        "3_v4_trwalsza_niz_v2": {
            tryb: {
                "v4": w[f"v4_{tryb}"]["zostali_pct"],
                "v2": w[f"v2_{tryb}"]["zostali_pct"],
                "obalil": w[f"v4_{tryb}"]["zostali_pct"] <= w[f"v2_{tryb}"]["zostali_pct"],
            }
            for tryb in ("model_sierpniowy", "od_nowa")
        },
        "4_bez_zakupu": {
            n: {
                "zostali_pct": w[n]["nie_kupili_we_wrzesniu"]["zostali_pct"],
                "obalil": w[n]["nie_kupili_we_wrzesniu"]["zostali_pct"] < PROG_BEZ_ZAKUPU_PCT,
            }
            for n in ("v4_model_sierpniowy", "v2_model_sierpniowy")
        },
    }
    return wyniki


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _etykieta(k: int, nowy: bool = False) -> str:
    if k == SEGMENT_POZA:
        return "szum"
    return f"nowy (wrz. S{k})" if nowy else f"S{k}"


def tabela_przeplywow(d: dict) -> str:
    p = d["przeplywy"]
    nowe = set(d["nowe_klastry_wrzesnia"])
    przesuniete = {k for k in p["kolumny"] if k >= 10_000}
    naglowki = (
        ["Sierpień \\ wrzesień"]
        + [_etykieta(k - 10_000, nowy=True) if k in przesuniete else _etykieta(k) for k in p["kolumny"]]
        + ["Razem", "% w tym samym segmencie"]
    )
    wiersze = []
    bez_szumu = not any(liczby[-1] for liczby in p["liczby"]) and not any(p["liczby"][-1])
    for k, liczby in zip(p["wiersze"], p["liczby"]):
        if bez_szumu and k == SEGMENT_POZA:
            continue
        liczby = liczby[:-1] if bez_szumu else liczby
        razem = sum(liczby)
        if k == SEGMENT_POZA:
            zostali = "–"
        else:
            zostali = pl(100 * liczby[p["kolumny"].index(k)] / razem, 1) if razem else "–"
        wiersze.append([_etykieta(k)] + [pl(x, 0) for x in liczby] + [pl(razem, 0), zostali])
    assert nowe == {k - 10_000 for k in przesuniete}
    if bez_szumu:
        naglowki = naglowki[:-3] + naglowki[-2:]
    return tabela_md(naglowki, wiersze)


def tabela_profili(profile: list[dict], od_nowa: dict) -> str:
    """Segmenty modelu sierpniowego i ich pary w modelu dopasowanym od nowa na wrześniu."""
    para = {v: int(k) for k, v in od_nowa["dopasowanie"].items()}
    cechy = ["udzial_esklepu", "udzial_plytki_premium", "udzial_chemia_kleje", "stopa_zwrotow"]
    cechy += ["udzial_transakcji_z_promocja"]
    wiersze = []
    for p in profile:
        s = p["segment"]
        wiersze.append(
            [_etykieta(s), "–" if s == SEGMENT_POZA else (f"S{para[s]}" if s in para else "brak pary")]
            + [pl(p["czlonkowie"], 0), pl(p["pct"], 2), pl(p["r_mediana"], 0), pl(p["f_mediana"], 0)]
            + [pl(p["m_mediana"], 2)]
            + [pl(p[c], 3) for c in cechy]
            + [pl(p["jeden_zakup_pct"], 1), pl(p["wykonawca_pct"], 1)]
        )
    return tabela_md(
        ["Segment w sierpniu", "Para we wrześniu (model od nowa)", "Członkowie", "%", "R mediana, dni", "F mediana"]
        + ["M mediana, zł"]
        + [SKROTY[c] for c in cechy]
        + ["% z jednym zakupem", "% z kartą wykonawcy"],
        wiersze,
    )


def generuj(wyniki: dict) -> str:
    z, w, s = wyniki["zbior"], wyniki["warianty"], wyniki["sprawdziany"]
    czesci = ["### Członkowie w obu migawkach\n"]
    czesci.append(
        tabela_md(
            ["Co", "Członkowie"],
            [
                ["W `cechy_segmentacji` na 2026-08-31", pl(z["czlonkowie_sierpien"], 0)],
                ["W `cechy_segmentacji` na 2026-09-30", pl(z["czlonkowie_wrzesien"], 0)],
                ["W obu migawkach (zbiór porównania)", pl(z["w_obu"], 0)],
                ["Tylko w sierpniu (zakupy wypadły z okna)", pl(z["tylko_sierpien"], 0)],
                [
                    "Tylko we wrześniu (zakup we wrześniu 2026, bez zakupu w oknie sierpniowym)",
                    pl(z["tylko_wrzesien"], 0),
                ],
                ["W obu migawkach i z zakupem we wrześniu 2026", pl(z["kupili_we_wrzesniu"], 0)],
            ],
        )
    )
    czesci.append(
        f"\nModel v4 dopasowany na 2026-08-31 (wszyscy członkowie sierpnia): {z['klastry_v4_sierpien_wszyscy']} "
        f"segmentów, szum {pl(z['szum_v4_sierpien_wszyscy_pct'], 2)}%."
    )

    for wersja, klucz in (("Segmentacja v4 (`v2_hdbscan`)", "v4"), ("Segmentacja v2 (`v1_rfm_log`)", "v2")):
        czesci.append(f"\n### Segmenty modelu sierpniowego: {wersja}\n")
        czesci.append(tabela_profili(z[f"profil_{klucz}_sierpien"], w[f"{klucz}_od_nowa"]))

    czesci.append("\n### Odsetek członków, którzy zostali w swoim segmencie\n")
    wiersze = []
    for n, (wersja, tryb) in WARIANTY.items():
        d = w[n]
        wiersze.append(
            [
                wersja,
                tryb,
                f"{pl(d['klastry_sierpien'], 0)} / {pl(d['klastry_wrzesien'], 0)}",
                f"{pl(d['szum_sierpien_pct'], 2)}% / {pl(d['szum_wrzesien_pct'], 2)}%",
                pl(d["z_segmentem_w_sierpniu"], 0),
                pl(d["zostali_pct"], 2),
                pl(d["zostali_wliczajac_szum_pct"], 2),
                pl(d["z_segmentu_do_szumu"], 0),
                pl(d["ari"], 3),
                pl(max(d["permutacje"]), 2),
                pl(d["kupili_we_wrzesniu"]["zostali_pct"], 2),
                pl(d["nie_kupili_we_wrzesniu"]["zostali_pct"], 2),
            ]
        )
    czesci.append(
        tabela_md(
            [
                "Wersja",
                "Tryb",
                "Segmenty sierpień / wrzesień",
                "Szum sierpień / wrzesień",
                "Członkowie z segmentem w sierpniu",
                "% w tym samym segmencie",
                "% razem z szumem → szum",
                "Z segmentu do szumu",
                "ARI",
                "Najwyższy % z 20 losowych",
                "% wśród kupujących we wrześniu",
                "% wśród niekupujących we wrześniu",
            ],
            wiersze,
        )
    )

    czesci.append("\n### Dopasowanie numerów (algorytm węgierski)\n")
    wiersze = []
    for n, (wersja, tryb) in WARIANTY.items():
        d = w[n]
        para = ", ".join(f"wrz. S{k} → sier. S{v}" for k, v in d["dopasowanie"].items())
        nowe = ", ".join(f"S{k}" for k in d["nowe_klastry_wrzesnia"]) or "brak"
        wiersze.append([wersja, tryb, "tak" if d["dopasowanie_to_tozsamosc"] else "nie", para, nowe])
    czesci.append(
        tabela_md(
            ["Wersja", "Tryb", "Numery bez zmian", "Pary (wrzesień → sierpień)", "Wrześniowe segmenty bez pary"],
            wiersze,
        )
    )

    for n, (wersja, tryb) in WARIANTY.items():
        czesci.append(f"\n### Macierz przepływów: {wersja}, {tryb}\n")
        czesci.append(tabela_przeplywow(w[n]))

    czesci.append("\n### Sprawdziany\n")
    wiersze = []
    for n, (wersja, tryb) in WARIANTY.items():
        a, b = s["1_nie_przypadek"][n], s["2_trwalosc"][n]
        wiersze.append(
            [
                "1",
                f"{wersja}, {tryb}",
                f"{pl(w[n]['zostali_pct'], 2)} wobec najwyżej {pl(a['najwyzszy_losowy'], 2)}",
                _w(a),
            ]
        )
        wiersze.append(["2", f"{wersja}, {tryb}", f"{pl(b['zostali_pct'], 2)}% (próg 90%)", _w(b)])
    for tryb, d in s["3_v4_trwalsza_niz_v2"].items():
        nazwa = "model z sierpnia przypisuje wrzesień" if tryb == "model_sierpniowy" else "model od nowa na wrześniu"
        wiersze.append(["3", nazwa, f"v4 {pl(d['v4'], 2)}% wobec v2 {pl(d['v2'], 2)}%", _w(d)])
    for n, d in s["4_bez_zakupu"].items():
        wiersze.append(
            ["4", f"{WARIANTY[n][0]}, niekupujący we wrześniu", f"{pl(d['zostali_pct'], 2)}% (próg 95%)", _w(d)]
        )
    czesci.append(tabela_md(["Sprawdzian", "Wariant", "Wynik", "Werdykt"], wiersze))
    return "\n".join(czesci) + "\n"


def _w(d: dict) -> str:
    return "obalił" if d["obalil"] else "nie obalił"


def main() -> None:
    con = polacz()
    try:
        s, opis_zbioru = segmenty(con)
    finally:
        con.close()
    wyniki = ocen(s, opis_zbioru)
    WYNIKI.write_text(json.dumps(wyniki, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    TABELE.write_text(
        "# Tabele raportu docs/c1_stabilnosc.md\n\nWygenerowane przez "
        "`api/api/ai/segmentacja/evals/stabilnosc.py`. Nie edytuj ręcznie.\n\n" + generuj(wyniki),
        encoding="utf-8",
    )
    print(json.dumps({n: round(d["zostali_pct"], 2) for n, d in wyniki["warianty"].items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
