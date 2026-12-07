"""Porównanie wersji segmentacji na wspólnym zbiorze oceny i ocena Segmentacji v2 (katalog `v1_rfm_log`).

Uruchomienie z katalogu głównego repozytorium. W bazie muszą być: `rfm` dla t0 i dla t0 minus rok (sprawdzian 19)
oraz `konta_techniczne`.

    PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.rfm --t0 2025-09-30
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.porownanie --t0 2026-09-30

Wynik trafia do `evals/wyniki_v1_rfm_log.json` i `evals/porownanie.md`. Tabelę w porownanie.md generuje ten kod, więc
liczby w niej zawsze pochodzą z ostatniego uruchomienia.

Wspólny zbiór oceny to członkowie z `rfm` dla t0 bez kont technicznych. Obie wersje oceniamy w dwóch wspólnych
przestrzeniach, bo silhouette liczone w przestrzeni, w której wersja się uczyła, faworyzuje tę wersję:
- `surowe`: R, F, M w swoich jednostkach (przestrzeń v1),
- `log_std`: R, log1p(F), log1p(M) po standaryzacji na zbiorze oceny (przestrzeń v2).
Silhouette liczymy na próbce 20 000 członków zbioru oceny (ziarno 0). Davies-Bouldin liczymy na całym zbiorze;
im niższy, tym lepiej rozdzielone klastry.

Sprawdziany Segmentacji v2 zapisane przed pierwszym uruchomieniem (2026-12-07). Numeracja ciągnie się dalej
po docs/c1_rfm.md (1-10: RFM i v1, 11-12: konta techniczne):
13. Hipoteza: v2 znajduje strukturę lepszą niż losowy podział. Sprawdzian: silhouette (log_std) tej samej próbki
    z etykietami losowo przemieszanymi, 20 razy. Obala: silhouette v2 <= najwyższe z losowych.
14. Hipoteza: v2 nie dzieli według jednej cechy, tak jak v1 według M. Sprawdzian: k-means z k = 5 (ziarno 0) osobno
    na każdej cesze po przekształceniu, ARI z v2. Obala: którekolwiek ARI >= 0,9.
15. Hipoteza: podział nie zależy od ziarna ani od tego, na których członkach się uczył. Sprawdzian: ziarna 1-5 oraz
    uczenie na losowej połowie członków, ARI z v2. Obala: którekolwiek ARI < 0,8.
16. Hipoteza: każdy klaster to grupa, do której marketing może osobno mówić. Obala: którykolwiek klaster ma mniej niż
    1% członków zbioru oceny.
17. Hipoteza: silhouette nie zależy od wylosowanej próbki. Sprawdzian: próbki z ziarnami 1 i 2. Obala: różnica od
    wyniku głównego większa niż 0,05.
18. Hipoteza: k = 5 (wybrane z góry) wypada nie gorzej niż typowe k z zakresu 2-10. Sprawdzian: silhouette i
    Davies-Bouldin dla k = 2..10. Obala: k = 5 ma silhouette poniżej mediany i jednocześnie Davies-Bouldina powyżej
    mediany z k = 2..10.
19. Hipoteza: segmenty są trwałe w czasie (podział czasowy). Sprawdzian: v2 nauczona na migawce rok wcześniej
    (t0 - 1 rok, jej własna standaryzacja) przypisuje członków zbioru oceny; ARI z v2 nauczoną na t0. Obala: ARI < 0,8.
"""

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, davies_bouldin_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.evals.ocena import ZIARNO_PROBKI, probka
from api.ai.segmentacja.versions import v1_rfm_log, v1_rfm_surowe
from api.ai.segmentacja.versions.v1_rfm_log.model import przeksztalc

KATALOG = Path(__file__).resolve().parent
PERMUTACJE = 20
ZIARNA_STABILNOSCI = (1, 2, 3, 4, 5)
ZIARNA_INNYCH_PROBEK = (1, 2)
ZAKRES_K = range(2, 11)
MIN_UDZIAL_KLASTRA = 0.01
CECHY_LOG_STD = ("R", "log1p(F)", "log1p(M)")


def wczytaj_cechy(con, t0: date) -> pd.DataFrame:
    """Wiersze `rfm` dla t0 z typem karty i znacznikiem konta technicznego, posortowane po id_czlonka."""
    cechy = con.execute(
        "SELECT r.*, c.typ_karty, k.id_czlonka IS NOT NULL AS konto_techniczne "
        "FROM rfm r JOIN club_czlonkowie c USING (id_czlonka) LEFT JOIN konta_techniczne k USING (id_czlonka) "
        "WHERE r.t0 = $t0 ORDER BY r.id_czlonka",
        {"t0": t0},
    ).df()
    if cechy.empty:
        raise ValueError(f"Brak wierszy rfm dla t0 = {t0}. Zapisz je: python -m api.ai.segmentacja.rfm --t0 {t0}")
    return cechy.set_index("id_czlonka")


def przestrzenie(oceny: pd.DataFrame) -> dict[str, np.ndarray]:
    surowe = oceny[["r_dni", "f_transakcje", "m_netto_pln"]].to_numpy(dtype=float)
    log_std = StandardScaler().fit_transform(przeksztalc(oceny))
    return {"surowe": surowe, "log_std": log_std}


def miary(x: np.ndarray, etykiety: np.ndarray, indeksy: np.ndarray) -> dict:
    return {
        "silhouette": float(silhouette_score(x[indeksy], etykiety[indeksy])),
        "davies_bouldin": float(davies_bouldin_score(x, etykiety)),
    }


def liczebnosci(etykiety: np.ndarray) -> list[int]:
    return sorted(np.unique(etykiety, return_counts=True)[1].tolist(), reverse=True)


def profil(oceny: pd.DataFrame, etykiety: np.ndarray) -> list[dict]:
    """Liczebność, średnie i mediany R, F, M oraz typy kart w każdym klastrze."""
    tabela = (
        oceny.assign(segment=etykiety)
        .groupby("segment")
        .agg(
            czlonkowie=("r_dni", "size"),
            r_srednia=("r_dni", "mean"),
            r_mediana=("r_dni", "median"),
            f_srednia=("f_transakcje", "mean"),
            f_mediana=("f_transakcje", "median"),
            m_srednia=("m_netto_pln", "mean"),
            m_mediana=("m_netto_pln", "median"),
            m_min=("m_netto_pln", "min"),
            m_max=("m_netto_pln", "max"),
            karty_wykonawcy=("typ_karty", lambda s: int((s == "wykonawca").sum())),
            karty_standard=("typ_karty", lambda s: int((s == "standard").sum())),
            karty_salonowe=("typ_karty", lambda s: int((s == "salonowa").sum())),
        )
    )
    tabela["udzial_pct"] = 100 * tabela["czlonkowie"] / len(oceny)
    return tabela.reset_index().to_dict(orient="records")


def porownaj(cechy: pd.DataFrame, cechy_wczesniej: pd.DataFrame) -> dict:
    techniczne = cechy["konto_techniczne"].astype(bool)
    oceny = cechy[~techniczne]
    x = przestrzenie(oceny)
    indeksy = probka(len(oceny), ZIARNO_PROBKI)

    v1 = v1_rfm_surowe.Model(ziarno=0).dopasuj(cechy)
    v2 = v1_rfm_log.Model(ziarno=0).dopasuj(cechy)
    etykiety = {
        "v1_rfm_surowe": v1.przypisz(oceny).to_numpy(),
        "v1_rfm_log": v2.przypisz(oceny).to_numpy(),
    }
    segment_v2_wszyscy = v2.przypisz(cechy)
    wersje = {
        nazwa: {
            "liczebnosci": liczebnosci(e),
            "miary": {przestrzen: miary(x[przestrzen], e, indeksy) for przestrzen in x},
        }
        for nazwa, e in etykiety.items()
    }
    wersje["v1_rfm_surowe"]["konta_techniczne_w_klastrach"] = int(techniczne.sum())
    wersje["v1_rfm_log"]["konta_techniczne_poza_segmentami"] = int((segment_v2_wszyscy == SEGMENT_POZA).sum())

    e2 = etykiety["v1_rfm_log"]
    xv2 = v2.przestrzen(oceny)
    sil_v2 = float(silhouette_score(xv2[indeksy], e2[indeksy]))
    lokiec = _lokiec(cechy, oceny, indeksy)
    return {
        "czlonkowie_rfm": len(cechy),
        "konta_techniczne": int(techniczne.sum()),
        "zbior_oceny": len(oceny),
        "probka": len(indeksy),
        "wersje": wersje,
        "v2": {
            "silhouette": sil_v2,
            "davies_bouldin": float(davies_bouldin_score(xv2, e2)),
            "klastry": profil(oceny, e2),
            "centroidy": v2.centroidy.reset_index().to_dict(orient="records"),
            "lokiec": lokiec,
            "sprawdziany": _sprawdziany(cechy, oceny, cechy_wczesniej, xv2, e2, sil_v2, indeksy, lokiec),
        },
    }


def _lokiec(cechy: pd.DataFrame, oceny: pd.DataFrame, indeksy: np.ndarray) -> list[dict]:
    wiersze = []
    for k in ZAKRES_K:
        model = v1_rfm_log.Model(ziarno=0, k=k).dopasuj(cechy)
        xk, ek = model.przestrzen(oceny), model.przypisz(oceny).to_numpy()
        wiersze.append(
            {
                "k": k,
                "inercja": float(model.kmeans_dopasowany.inertia_),
                "silhouette": float(silhouette_score(xk[indeksy], ek[indeksy])),
                "davies_bouldin": float(davies_bouldin_score(xk, ek)),
                "najmniejszy_klaster": int(np.bincount(ek).min()),
            }
        )
    return wiersze


def _sprawdziany(cechy, oceny, cechy_wczesniej, xv2, e2, sil_v2, indeksy, lokiec) -> dict:
    rng = np.random.default_rng(0)
    losowe = [float(silhouette_score(xv2[indeksy], rng.permutation(e2[indeksy]))) for _ in range(PERMUTACJE)]

    jedna_cecha = {
        nazwa: float(adjusted_rand_score(e2, KMeans(n_clusters=5, random_state=0).fit_predict(xv2[:, [i]])))
        for i, nazwa in enumerate(CECHY_LOG_STD)
    }

    ziarna = {}
    for z in ZIARNA_STABILNOSCI:
        inne = v1_rfm_log.Model(ziarno=z).dopasuj(cechy).przypisz(oceny).to_numpy()
        ziarna[z] = {
            "ari": float(adjusted_rand_score(e2, inne)),
            "liczebnosci": liczebnosci(inne),
            "silhouette": float(silhouette_score(xv2[indeksy], inne[indeksy])),
        }
    polowa = cechy.sample(frac=0.5, random_state=1)
    ari_polowa = float(adjusted_rand_score(e2, v1_rfm_log.Model(ziarno=0).dopasuj(polowa).przypisz(oceny).to_numpy()))

    udzialy = np.bincount(e2) / len(e2)
    sil_inne = {}
    for z in ZIARNA_INNYCH_PROBEK:
        inna = probka(len(oceny), z)
        sil_inne[z] = float(silhouette_score(xv2[inna], e2[inna]))

    sil_k = [w["silhouette"] for w in lokiec]
    db_k = [w["davies_bouldin"] for w in lokiec]
    k5 = next(w for w in lokiec if w["k"] == 5)

    wczesniej = v1_rfm_log.Model(ziarno=0).dopasuj(cechy_wczesniej)
    ari_czas = float(adjusted_rand_score(e2, wczesniej.przypisz(oceny).to_numpy()))

    return {
        "13_lepszy_niz_losowy": {"wynik": sil_v2, "losowe": losowe, "obalil": sil_v2 <= max(losowe)},
        "14_nie_jedna_cecha": {"ari_z_kmeans_na_jednej_cesze": jedna_cecha, "obalil": max(jedna_cecha.values()) >= 0.9},
        "15_stabilnosc": {
            "ziarna": ziarna,
            "ari_polowa_czlonkow": ari_polowa,
            "obalil": min([*(v["ari"] for v in ziarna.values()), ari_polowa]) < 0.8,
        },
        "16_wielkosc_klastrow": {
            "najmniejszy_udzial_pct": float(100 * udzialy.min()),
            "obalil": bool((udzialy < MIN_UDZIAL_KLASTRA).any()),
        },
        "17_silhouette_inne_probki": {
            "silhouette": sil_inne,
            "najwieksza_roznica": max(abs(v - sil_v2) for v in sil_inne.values()),
            "obalil": max(abs(v - sil_v2) for v in sil_inne.values()) > 0.05,
        },
        "18_k5_na_tle_k_2_10": {
            "silhouette_k5": k5["silhouette"],
            "silhouette_mediana": float(np.median(sil_k)),
            "davies_bouldin_k5": k5["davies_bouldin"],
            "davies_bouldin_mediana": float(np.median(db_k)),
            "obalil": k5["silhouette"] < np.median(sil_k) and k5["davies_bouldin"] > np.median(db_k),
        },
        "19_trwalosc_w_czasie": {
            "t0_wczesniej": str(cechy_wczesniej["t0"].iloc[0])[:10],
            "czlonkowie_wczesniej": len(cechy_wczesniej),
            "ari": ari_czas,
            "obalil": ari_czas < 0.8,
        },
    }


def tabela_porownania(wynik: dict, wynik_v1: dict) -> str:
    """Treść evals/porownanie.md: obie wersje na wspólnym zbiorze oceny plus ocena v1 z jej własnego zbioru."""

    def f(x: float) -> str:
        return f"{x:.3f}".replace(".", ",").replace("-", "−")

    def n(x: int) -> str:
        return f"{x:,}".replace(",", " ")

    w1, w2 = wynik["wersje"]["v1_rfm_surowe"], wynik["wersje"]["v1_rfm_log"]
    zbior = (
        f"`rfm` t0 = {wynik['t0']} bez kont technicznych: {n(wynik['zbior_oceny'])} członków "
        f"(wszystkich w `rfm`: {n(wynik['czlonkowie_rfm'])}, kont technicznych: {n(wynik['konta_techniczne'])})"
    )
    wiersze = [
        "# Porównanie wersji segmentacji",
        "",
        "Plik generuje `api/api/ai/segmentacja/evals/porownanie.py` (nie edytuj ręcznie). Raport: `docs/c1_rfm.md`.",
        "Wiersze w `evals/porownanie.md` w katalogu głównym repozytorium to oficjalna historia wersji (zasada 4).",
        "",
        "Silhouette (od −1 do 1, wyżej lepiej) liczymy na losowej próbce 20 000 członków (ziarno 0), a Davies-Bouldina",
        "(od 0 w górę, niżej lepiej) na całym zbiorze. Liczby da się porównać tylko w obrębie jednej kolumny:",
        "`surowe` to R, F, M w swoich jednostkach (przestrzeń v1), a `log_std` to R, log1p(F), log1p(M)",
        "po standaryzacji (przestrzeń v2). Każda wersja wypada lepiej w przestrzeni, w której się uczyła.",
        "",
        f"Wspólny zbiór oceny: {zbior}.",
        "",
        "| Wersja | Katalog | Cechy | Konta techniczne | Zbiór oceny | Silhouette, surowe | Silhouette, log_std "
        "| Davies-Bouldin, surowe | Davies-Bouldin, log_std | Liczebności klastrów (od największego) |",
        "|---|---|---|---|---|---|---|---|---|---|",
        f"| Segmentacja v1 | `v1_rfm_surowe` | R, F, M bez skalowania | w klastrach (wszystkie "
        f"{n(wynik['konta_techniczne'])}) | własny: wszystkie {n(wynik_v1['czlonkowie'])} członków "
        f"| {f(wynik_v1['silhouette'])} | – | – | – | "
        + " / ".join(n(x) for x in wynik_v1["sprawdziany"]["8_stabilnosc"]["liczebnosci_wersji"])
        + " |",
        f"| Segmentacja v1 | `v1_rfm_surowe` | R, F, M bez skalowania | w klastrach; tu pominięte | wspólny "
        f"| {f(w1['miary']['surowe']['silhouette'])} | {f(w1['miary']['log_std']['silhouette'])} "
        f"| {f(w1['miary']['surowe']['davies_bouldin'])} | {f(w1['miary']['log_std']['davies_bouldin'])} | "
        + " / ".join(n(x) for x in w1["liczebnosci"])
        + " |",
        f"| Segmentacja v2 | `v1_rfm_log` | R, log1p(F), log1p(M), standaryzacja | odłożone, segment −1 "
        f"({n(w2['konta_techniczne_poza_segmentami'])}) | wspólny "
        f"| {f(w2['miary']['surowe']['silhouette'])} | {f(w2['miary']['log_std']['silhouette'])} "
        f"| {f(w2['miary']['surowe']['davies_bouldin'])} | {f(w2['miary']['log_std']['davies_bouldin'])} | "
        + " / ".join(n(x) for x in w2["liczebnosci"])
        + " |",
        "",
    ]
    return "\n".join(wiersze)


def main() -> None:
    parser = argparse.ArgumentParser(description="Porównanie wersji segmentacji i ocena Segmentacji v2.")
    parser.add_argument("--t0", type=date.fromisoformat, default=date(2026, 9, 30), help="dzień migawki RRRR-MM-DD")
    t0 = parser.parse_args().t0
    t0_wczesniej = t0.replace(year=t0.year - 1)
    con = polacz()
    try:
        cechy, cechy_wczesniej = wczytaj_cechy(con, t0), wczytaj_cechy(con, t0_wczesniej)
    finally:
        con.close()
    wynik = {"t0": t0.isoformat(), **porownaj(cechy, cechy_wczesniej)}
    wynik_v1 = json.loads((KATALOG / "wyniki_v1_rfm_surowe.json").read_text(encoding="utf-8"))
    (KATALOG / "wyniki_v1_rfm_log.json").write_text(
        json.dumps(wynik, ensure_ascii=False, indent=2, default=_na_json) + "\n", encoding="utf-8"
    )
    (KATALOG / "porownanie.md").write_text(tabela_porownania(wynik, wynik_v1), encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=2, default=_na_json))


def _na_json(wartosc):
    if isinstance(wartosc, np.integer):
        return int(wartosc)
    if isinstance(wartosc, np.floating):
        return float(wartosc)
    if isinstance(wartosc, np.bool_):
        return bool(wartosc)
    raise TypeError(f"Nie umiem zapisać {type(wartosc)} w JSON")


if __name__ == "__main__":
    main()
