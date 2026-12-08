"""Ocena Segmentacji v3 (`v2_kmeans`) i v4 (`v2_hdbscan`) na 12 cechach zachowania z migawki 2026-09-30.

Uruchomienie z katalogu głównego repozytorium. W bazie muszą być `cechy_segmentacji` dla 2026-09-30, `rfm` dla
2026-09-30 (linia bazowa Segmentacji v2) i `konta_techniczne`. Migawkę cech 2025-09-30 (sprawdzian 9) kod liczy tylko
w pamięci. Ocena ma dwa etapy, bo `MIN_CLUSTER_SIZE` w `versions/v2_hdbscan/model.py` wpisujemy dopiero po siatce:

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap siatka
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap wybrana
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap mapa      # tylko mapa
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap odtworzenie

Wynik trafia do `evals/wyniki_v2_hdbscan.json` (etap `wybrana` dopisuje się do wyniku siatki) i do
`evals/tabele_v2_hdbscan.md`, a mapa 2D do `docs/img/c1_hdbscan_mapa_2d.html`. Etap `wybrana` zapisuje też artefakty
wybranej wersji (`versions/v2_hdbscan/artefakty/`).

Ustawienia zapisane 2026-12-08 przed pierwszym uruchomieniem na danych (wcześniej sprawdziłem tylko czas i powtarzalność
UMAP na losowych 30 000 członkach, bez klastrowania):
- Zbiór oceny: `cechy_segmentacji` dla 2026-09-30, 213 916 członków (bez kont technicznych), 12 cech z rolą
  `grupowanie`, standaryzacja na tych członkach. Cechy opisowe z kartoteki nie wchodzą do grupowania ani do miar.
- UMAP: 10 wymiarów do klastrowania, 2 do obrazka; n_neighbors = 30, min_dist = 0,0 (zalecenie dokumentacji UMAP dla
  klastrowania: większe sąsiedztwo, ciasno upakowane grupy), metryka euklidesowa, ziarno 0, układ UMAP 0.6
  (`compatibility_layout=False`, `optimizer='adam'`).
- HDBSCAN na 10 wymiarach: min_cluster_size 1 000, 2 000, 3 000, 4 000 i 6 000; min_samples = 10 dla wszystkich
  (domyślne min_samples = min_cluster_size jest obliczeniowo niewykonalne przy 214 tys. członków);
  `cluster_selection_method='eom'`, `prediction_data=True`.
- Miary każdego wariantu: liczba klastrów, odsetek szumu (etykieta −1), silhouette na 12 cechach po standaryzacji bez
  szumu, czyli na losowej próbce 20 000 członków spoza szumu (ziarno 0, odległość euklidesowa).
- Segmentacja v3: k-means z k = 5 (ziarno 0, domyślne ustawienia scikit-learn) na tych samych 12 cechach po
  standaryzacji; silhouette na próbce 20 000 wszystkich członków (ziarno 0). Segmentacja v2 (`v1_rfm_log`) dostaje
  nową linię bazową: jej segmenty z tabeli `rfm` oceniamy tą samą miarą na tej samej próbce.
- Reguła wyboru najlepszego min_cluster_size: spośród wariantów z co najmniej 3 klastrami i szumem najwyżej 20%
  wybieramy ten z najwyższym silhouette. Jeśli żaden nie spełnia warunków, bierzemy najwyższe silhouette spośród
  wariantów z co najmniej 2 klastrami, a raport mówi, że reguła nie znalazła wariantu.
- Awans do `current.yaml`: tylko jeśli żaden ze sprawdzianów 3-11 nie obali wybranej wersji.

Sprawdziany zapisane przed pierwszym uruchomieniem. ARI porównuje dwa podziały tych samych członków (1 = te same
grupy, 0 = zgodność przypadkowa); szum liczymy w nim jako osobną grupę.
Segmentacja v3 (k-means):
 1. Hipoteza: v3 znajduje strukturę lepszą niż losowy podział. Sprawdzian: silhouette tej samej próbki z etykietami
    losowo przemieszanymi, 20 razy. Obala: silhouette v3 <= najwyższe z losowych.
 2. Hipoteza: podział v3 nie zależy od ziarna. Sprawdzian: ziarna 1-5, ARI z v3. Obala: którekolwiek ARI < 0,8.
Segmentacja v4 (HDBSCAN), sprawdzian 3 dla każdego wariantu siatki, 4-11 dla wybranego:
 3. Hipoteza: wariant znajduje strukturę lepszą niż losowy podział. Sprawdzian: silhouette tej samej próbki (bez
    szumu) z etykietami losowo przemieszanymi, 20 razy. Obala: silhouette <= najwyższe z losowych.
 4. Hipoteza: HDBSCAN dzieli członków spoza szumu lepiej niż k-means. Sprawdzian: silhouette v4 i v3 na tej samej
    próbce członków spoza szumu v4. Obala: silhouette v4 <= silhouette v3.
 5. Hipoteza: klastry to coś więcej niż prosta reguła z docs/c1_cechy.md (jeden zakup w salonie, jeden zakup
    w e-sklepie, co najmniej dwa zakupy). Sprawdzian: ARI z tym podziałem. Obala: ARI >= 0,8.
 6. Hipoteza: podział nie zależy od ziarna UMAP. Sprawdzian: cała wersja z ziarnami 1 i 2, ARI z wybraną.
    Obala: którekolwiek ARI < 0,8.
 7. Hipoteza: podział nie zależy od tego, na których członkach model się uczył. Sprawdzian: model uczony na losowej
    połowie członków (ziarno 1) przypisuje wszystkich (`przypisz`), ARI z wybraną. Obala: ARI < 0,8.
 8. Hipoteza: podział nie zależy od przyjętego min_samples = 10. Sprawdzian: HDBSCAN z min_samples = 50 na tych samych
    10 wymiarach UMAP, ARI z wybraną. Obala: ARI < 0,8.
 9. Hipoteza: segmenty są trwałe w czasie (podział czasowy). Sprawdzian: model uczony na migawce 2025-09-30 (własna
    standaryzacja i UMAP) przypisuje członków z 2026-09-30, ARI z wybraną. Obala: ARI < 0,8.
10. Hipoteza: zapisany model daje członkom te same segmenty co dopasowanie. Sprawdzian: model wczytany z artefaktów
    przypisuje członków z 2026-09-30 (`UMAP.transform` i `approximate_predict`), ARI z segmentami z dopasowania.
    Obala: ARI < 0,9.
11. Hipoteza: każdy klaster to grupa, do której marketing może osobno mówić. Obala: którykolwiek klaster ma mniej niż
    1% członków zbioru oceny.
"""

import argparse
import hashlib
import json
import tempfile
import time
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA, policz_cechy, wczytaj_cechy
from api.ai.segmentacja.evals.ocena import PERMUTACJE, PROBKA, ZIARNO_PROBKI, probka
from api.ai.segmentacja.evals.porownanie import wczytaj_cechy as wczytaj_rfm
from api.ai.segmentacja.versions import v1_rfm_log, v2_kmeans
from api.ai.segmentacja.versions.v2_hdbscan import model as v4
from api.ai.segmentacja.versions.v2_kmeans.model import macierz

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_v2_hdbscan.json"
TABELE = KATALOG / "tabele_v2_hdbscan.md"
MAPA = KATALOG_GLOWNY / "docs" / "img" / "c1_hdbscan_mapa_2d.html"
T0 = date(2026, 9, 30)
T0_ROK = date(2025, 9, 30)

SIATKA = (1_000, 2_000, 3_000, 4_000, 6_000)
MIN_KLASTROW = 3
MAX_SZUM_PCT = 20.0
ZIARNA_V3 = (1, 2, 3, 4, 5)
ZIARNA_UMAP = (1, 2)
MIN_SAMPLES_SPRAWDZIAN = 50
ZIARNO_POLOWY = 1
PROG_ARI = 0.8
PROG_ARI_ZAPIS = 0.9
MIN_UDZIAL_KLASTRA = 0.01


# --------------------------------------------------------------------------------------------------------------------
# Miary
# --------------------------------------------------------------------------------------------------------------------


def sha(etykiety: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(etykiety, dtype="int64").tobytes()).hexdigest()


def liczebnosci(etykiety: np.ndarray) -> dict[str, int]:
    """Liczebność każdego segmentu, od największego; szum (−1) na końcu."""
    wartosci, ile = np.unique(etykiety, return_counts=True)
    pary = sorted(((int(w), int(n)) for w, n in zip(wartosci, ile) if w != SEGMENT_POZA), key=lambda p: -p[1])
    if (etykiety == SEGMENT_POZA).any():
        pary.append((SEGMENT_POZA, int((etykiety == SEGMENT_POZA).sum())))
    return {str(w): n for w, n in pary}


def probka_bez_szumu(etykiety: np.ndarray) -> np.ndarray:
    nie_szum = np.flatnonzero(etykiety != SEGMENT_POZA)
    return nie_szum[probka(len(nie_szum), ZIARNO_PROBKI)]


def silhouette(x: np.ndarray, etykiety: np.ndarray, indeksy: np.ndarray) -> float | None:
    if len(np.unique(etykiety[indeksy])) < 2:
        return None
    return float(silhouette_score(x[indeksy], etykiety[indeksy]))


def silhouette_losowe(x: np.ndarray, etykiety: np.ndarray, indeksy: np.ndarray) -> list[float]:
    rng = np.random.default_rng(0)
    return [float(silhouette_score(x[indeksy], rng.permutation(etykiety[indeksy]))) for _ in range(PERMUTACJE)]


def opis_podzialu(etykiety: np.ndarray) -> dict:
    klastry = int(len(set(etykiety.tolist()) - {SEGMENT_POZA}))
    szum = int((etykiety == SEGMENT_POZA).sum())
    return {
        "liczba_klastrow": klastry,
        "szum": szum,
        "szum_pct": 100 * szum / len(etykiety),
        "liczebnosci": liczebnosci(etykiety),
    }


def ari(a, b) -> float:
    return float(adjusted_rand_score(np.asarray(a), np.asarray(b)))


def prosta_regula(cechy: pd.DataFrame) -> np.ndarray:
    """0 = jeden zakup w salonie, 1 = jeden zakup w e-sklepie, 2 = co najmniej dwa zakupy (sprawdzian 5)."""
    jeden = cechy["f_transakcje"].to_numpy() == 1
    esklep = cechy["udzial_esklepu"].to_numpy() == 1.0
    return np.where(jeden & ~esklep, 0, np.where(jeden & esklep, 1, 2))


def profil(cechy: pd.DataFrame, etykiety: np.ndarray) -> list[dict]:
    """Opis segmentów: liczebność, mediany R, F, M, średnie cech zachowania i cech opisowych; szum na końcu."""
    tabela = cechy.assign(segment=etykiety)
    wynik = []
    for segment in liczebnosci(etykiety):
        grupa = tabela[tabela["segment"] == int(segment)]
        wiersz = {
            "segment": int(segment),
            "czlonkowie": len(grupa),
            "pct": 100 * len(grupa) / len(tabela),
            "r_mediana": float(grupa["r_dni"].median()),
            "f_mediana": float(grupa["f_transakcje"].median()),
            "m_mediana": float(grupa["m_netto_pln"].median()),
            "jeden_zakup_pct": float(100 * (grupa["f_transakcje"] == 1).mean()),
            "online_pct": float(100 * grupa["pozyskany_online"].mean()),
            "wykonawca_pct": float(100 * grupa["karta_wykonawcy"].mean()),
        }
        for c in CECHY_GRUPOWANIA[3:]:
            wiersz[c] = float(grupa[c].mean())
        wynik.append(wiersz)
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Etap 1: siatka min_cluster_size, Segmentacja v3 i linia bazowa v2
# --------------------------------------------------------------------------------------------------------------------


def etap_siatka(con) -> dict:
    cechy = wczytaj_cechy(con, T0)
    x = StandardScaler().fit_transform(macierz(cechy))
    proba = probka(len(x), ZIARNO_PROBKI)
    wynik: dict = {"t0": str(T0), "czlonkowie": len(cechy), "probka": PROBKA, "ziarno_probki": ZIARNO_PROBKI}

    # Segmentacja v3: k-means k = 5 na tych samych 12 cechach (sprawdziany 1 i 2).
    v3 = v2_kmeans.Model(ziarno=0).dopasuj(cechy)
    et_v3 = v3.przypisz(cechy).to_numpy()
    sil_v3 = silhouette(x, et_v3, proba)
    losowe_v3 = silhouette_losowe(x, et_v3, proba)
    ziarna_v3 = {}
    for z in ZIARNA_V3:
        inne = v2_kmeans.Model(ziarno=z).dopasuj(cechy).przypisz(cechy).to_numpy()
        ziarna_v3[str(z)] = {"ari": ari(et_v3, inne), "liczebnosci": liczebnosci(inne)}
    wynik["v3"] = {
        **opis_podzialu(et_v3),
        "silhouette": sil_v3,
        "etykiety_sha256": sha(et_v3),
        "profil": profil(cechy, et_v3),
        "sprawdziany": {
            "1_lepsza_niz_losowa": {"losowe": losowe_v3, "obalil": sil_v3 <= max(losowe_v3)},
            "2_stabilnosc_ziarna": {
                "ziarna": ziarna_v3,
                "obalil": min(z["ari"] for z in ziarna_v3.values()) < PROG_ARI,
            },
        },
    }

    # Segmentacja v2 na nowym zbiorze oceny: jej segmenty z rfm, miara na 12 cechach.
    rfm = wczytaj_rfm(con, T0)
    et_v2 = v1_rfm_log.Model(ziarno=0).dopasuj(rfm).przypisz(rfm).reindex(cechy.index)
    if et_v2.isna().any() or (et_v2 == SEGMENT_POZA).any():
        raise ValueError("Członkowie cechy_segmentacji i rfm bez kont technicznych powinni być ci sami.")
    et_v2 = et_v2.to_numpy(dtype="int64")
    wynik["v2"] = {
        **opis_podzialu(et_v2),
        "silhouette": silhouette(x, et_v2, proba),
        "ari_z_v3": ari(et_v2, et_v3),
    }

    # UMAP do 10 wymiarów raz, potem HDBSCAN dla każdego min_cluster_size (wspólna pamięć na drzewo).
    start = time.time()
    model_umap = v4.nowy_umap(0).fit(x)
    wynik["umap_sekundy"] = time.time() - start
    osadzenie = model_umap.embedding_
    siatka = []
    with tempfile.TemporaryDirectory() as pamiec:
        for mcs in SIATKA:
            start = time.time()
            et = v4.nowy_hdbscan(mcs, v4.MIN_SAMPLES, pamiec).fit(osadzenie).labels_.astype("int64")
            sekundy = time.time() - start
            proba_bs = probka_bez_szumu(et)
            sil = silhouette(x, et, proba_bs)
            losowe = silhouette_losowe(x, et, proba_bs) if sil is not None else []
            siatka.append(
                {
                    "min_cluster_size": mcs,
                    **opis_podzialu(et),
                    "silhouette": sil,
                    "silhouette_v3_te_same_osoby": silhouette(x, et_v3, proba_bs),
                    "losowe": losowe,
                    "etykiety_sha256": sha(et),
                    "sekundy": sekundy,
                    "sprawdzian_3_obalil": None if sil is None else sil <= max(losowe),
                    "ari_z_v3": ari(et, et_v3),
                }
            )
    wynik["siatka"] = siatka
    wynik["wybor"] = wybierz(siatka)
    return wynik


def wybierz(siatka: list[dict]) -> dict:
    kandydaci = [w for w in siatka if w["liczba_klastrow"] >= MIN_KLASTROW and w["szum_pct"] <= MAX_SZUM_PCT]
    regula = bool(kandydaci)
    if not kandydaci:
        kandydaci = [w for w in siatka if w["liczba_klastrow"] >= 2 and w["silhouette"] is not None]
    najlepszy = max(kandydaci, key=lambda w: w["silhouette"])
    return {
        "min_cluster_size": najlepszy["min_cluster_size"],
        "regula_spelniona": regula,
        "spelniaja_warunki": [w["min_cluster_size"] for w in siatka if w in kandydaci] if regula else [],
    }


# --------------------------------------------------------------------------------------------------------------------
# Etap 2: wybrana wersja, sprawdziany 4-11, artefakty i mapa
# --------------------------------------------------------------------------------------------------------------------


def etap_wybrana(con, wynik: dict) -> dict:
    mcs = wynik["wybor"]["min_cluster_size"]
    if v4.MIN_CLUSTER_SIZE != mcs:
        raise ValueError(f"Siatka wybrała min_cluster_size = {mcs}; wpisz to w versions/v2_hdbscan/model.py.")
    z_siatki = next(w for w in wynik["siatka"] if w["min_cluster_size"] == mcs)
    cechy = wczytaj_cechy(con, T0)
    cechy_rok = policz_cechy(con, T0_ROK).set_index("id_czlonka")

    model = v4.Model(ziarno=0).dopasuj(cechy)
    et = model.segmenty_uczace().reindex(cechy.index).to_numpy()
    x = model.skaler.transform(macierz(cechy))
    et_v3 = v2_kmeans.Model(ziarno=0).dopasuj(cechy).przypisz(cechy).to_numpy()
    proba_bs = probka_bez_szumu(et)
    sil, sil_v3 = silhouette(x, et, proba_bs), silhouette(x, et_v3, proba_bs)
    wybrana: dict = {
        "min_cluster_size": mcs,
        **opis_podzialu(et),
        "silhouette": sil,
        "te_same_etykiety_co_w_siatce": sha(et) == z_siatki["etykiety_sha256"],
        "profil": profil(cechy, et),
    }
    s: dict = {
        "3_lepsza_niz_losowa": {"losowe_max": max(z_siatki["losowe"]), "obalil": z_siatki["sprawdzian_3_obalil"]},
        "4_lepsza_niz_kmeans": {"silhouette_v4": sil, "silhouette_v3": sil_v3, "obalil": sil <= sil_v3},
    }
    a = ari(et, prosta_regula(cechy))
    s["5_nie_prosta_regula"] = {"ari": a, "obalil": a >= PROG_ARI}

    ziarna = {}
    for z in ZIARNA_UMAP:
        inne = v4.Model(ziarno=z, min_cluster_size=mcs).dopasuj(cechy).segmenty_uczace().reindex(cechy.index)
        ziarna[str(z)] = {"ari": ari(et, inne), **opis_podzialu(inne.to_numpy())}
    s["6_stabilnosc_ziarna"] = {"ziarna": ziarna, "obalil": min(z["ari"] for z in ziarna.values()) < PROG_ARI}

    polowa = cechy.sample(frac=0.5, random_state=ZIARNO_POLOWY)
    z_polowy = v4.Model(ziarno=0, min_cluster_size=mcs).dopasuj(polowa).przypisz(cechy).to_numpy()
    a = ari(et, z_polowy)
    s["7_polowa_czlonkow"] = {
        "czlonkowie_uczacy": len(polowa),
        "ari": a,
        **opis_podzialu(z_polowy),
        "obalil": a < PROG_ARI,
    }

    ms50 = v4.nowy_hdbscan(mcs, MIN_SAMPLES_SPRAWDZIAN).fit(model.umap.embedding_).labels_.astype("int64")
    a = ari(et, ms50)
    s["8_min_samples_50"] = {"ari": a, **opis_podzialu(ms50), "obalil": a < PROG_ARI}

    z_roku = v4.Model(ziarno=0, min_cluster_size=mcs).dopasuj(cechy_rok).przypisz(cechy).to_numpy()
    a = ari(et, z_roku)
    s["9_trwalosc_w_czasie"] = {
        "t0_wczesniej": str(T0_ROK),
        "czlonkowie_uczacy": len(cechy_rok),
        "ari": a,
        **opis_podzialu(z_roku),
        "obalil": a < PROG_ARI,
    }

    opis_artefaktow = model.zapisz()
    wczytany = v4.Model.wczytaj().przypisz(cechy).to_numpy()
    a = ari(et, wczytany)
    s["10_zapisany_model"] = {
        "ari": a,
        "te_same_segmenty_pct": float(100 * (wczytany == et).mean()),
        **opis_podzialu(wczytany),
        "obalil": a < PROG_ARI_ZAPIS,
    }

    najmniejszy = min(n for k, n in wybrana["liczebnosci"].items() if k != str(SEGMENT_POZA))
    s["11_wielkosc_klastrow"] = {
        "najmniejszy": najmniejszy,
        "najmniejszy_pct": 100 * najmniejszy / len(cechy),
        "obalil": najmniejszy < MIN_UDZIAL_KLASTRA * len(cechy),
    }
    wybrana["sprawdziany"] = s
    wybrana["artefakty"] = opis_artefaktow
    wybrana["awans"] = not any(v["obalil"] for v in s.values())

    wybrana["mapa"] = mapa(x, et, wybrana["profil"], mcs)
    wynik["wybrana"] = wybrana
    return wynik


def mapa(x: np.ndarray, etykiety: np.ndarray, profil: list[dict], mcs: int) -> dict:
    """Mapa 2D: osobny UMAP do 2 wymiarów (te same ustawienia i ziarno), kolory z HDBSCAN na 10 wymiarach."""
    from api.ai.segmentacja.evals.mapa import zapisz_mape

    wspolrzedne = v4.nowy_umap(0, wymiary=2).fit(x).embedding_
    return zapisz_mape(wspolrzedne, etykiety, profil, MAPA, mcs)


def etap_odtworzenie(con, wynik: dict, nowi: int = 20_000) -> dict:
    """Kontrola dodatkowa (nie sprawdzian, dopisana po etapie 2): czy model uczony od nowa daje to samo co zapisany.

    Uczy wersję od nowa do katalogu tymczasowego i porównuje z artefaktami: sumy SHA-256 plików i segmentów, a na
    losowych członkach z migawki 2026-08-31 (nowe dane, więc UMAP.transform naprawdę liczy) współrzędne i segmenty.
    """
    zapisany = v4.Model.wczytaj()
    cechy = wczytaj_cechy(con, T0)
    sierpien = wczytaj_cechy(con, date(2026, 8, 31))
    proba = sierpien.iloc[np.random.default_rng(0).choice(len(sierpien), size=nowi, replace=False)]
    with tempfile.TemporaryDirectory() as katalog:
        nowy = v4.Model(ziarno=0).dopasuj(cechy)
        opis = nowy.zapisz(Path(katalog), opis=None)
    stary = wynik["wybrana"]["artefakty"]
    wynik["wybrana"]["odtworzenie"] = {
        "te_same_segmenty_uczace": opis["etykiety_sha256"] == stary["etykiety_sha256"],
        "pliki_identyczne": {p: opis["pliki"][p]["sha256"] == d["sha256"] for p, d in stary["pliki"].items()},
        "nowi_czlonkowie": nowi,
        "najwieksza_roznica_wspolrzednych": float(np.abs(zapisany.osadz(proba) - nowy.osadz(proba)).max()),
        "te_same_segmenty_nowych_pct": float(100 * (zapisany.przypisz(proba) == nowy.przypisz(proba)).mean()),
    }
    return wynik


def etap_mapa(con, wynik: dict) -> dict:
    """Odtwarza samą mapę z zapisanego modelu, bez sprawdzianów (np. po zmianie wyglądu strony)."""
    model = v4.Model.wczytaj()
    cechy = wczytaj_cechy(con, T0)
    et = model.segmenty_uczace().reindex(cechy.index).to_numpy()
    if sha(et) != wynik["wybrana"]["artefakty"]["etykiety_sha256"]:
        raise ValueError("Segmenty wczytanego modelu różnią się od zapisanych w wyniku: najpierw --etap wybrana.")
    x = model.skaler.transform(macierz(cechy))
    wynik["wybrana"]["mapa"] = mapa(x, et, wynik["wybrana"]["profil"], model.min_cluster_size)
    return wynik


# --------------------------------------------------------------------------------------------------------------------


def zapisz_wynik(wynik: dict) -> None:
    WYNIKI.write_text(json.dumps(wynik, ensure_ascii=False, indent=2, default=_json) + "\n", encoding="utf-8")


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena Segmentacji v3 i v4 na 12 cechach zachowania.")
    parser.add_argument("--etap", choices=["siatka", "wybrana", "mapa", "odtworzenie"], required=True)
    etap = parser.parse_args().etap
    con = polacz()
    try:
        if etap == "siatka":
            wynik = etap_siatka(con)
        else:
            poprzedni = json.loads(WYNIKI.read_text(encoding="utf-8"))
            wynik = {"wybrana": etap_wybrana, "mapa": etap_mapa, "odtworzenie": etap_odtworzenie}[etap](con, poprzedni)
    finally:
        con.close()
    zapisz_wynik(wynik)
    from api.ai.segmentacja.evals.tabele_v2_hdbscan import zapisz_tabele

    zapisz_tabele(wynik, TABELE)
    print(json.dumps({k: wynik[k] for k in ("wybor",)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
