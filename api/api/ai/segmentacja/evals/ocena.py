"""Ocena wersji segmentacji opartej na tabeli `rfm`: silhouette, liczebności, średnie R, F, M i sprawdziany.

Uruchomienie z katalogu głównego repozytorium (tabela `rfm` dla t0 musi już być w bazie):

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena --wersja v1_rfm_surowe --t0 2026-09-30

Wynik trafia do `evals/wyniki_<wersja>.json` obok tego pliku, a podsumowanie na ekran. Silhouette liczymy
w przestrzeni cech, którą widzi wersja (dla v1 są to surowe R, F, M), na losowej próbce 20 000 członków (ziarno 0).
Liczbę da się więc porównać tylko z wersjami w tej samej przestrzeni cech.

Sprawdziany zapisane przed pierwszym uruchomieniem (2026-12-07). Numeracja ciągnie się dalej po docs/c1_rfm.md:
 6. Hipoteza: k-means znajduje strukturę lepszą niż losowy podział. Sprawdzian: silhouette tej samej próbki
    z etykietami losowo przemieszanymi (20 permutacji, te same liczebności). Obala: silhouette wersji <= największa
    z 20 losowych.
 7. Hipoteza: klastry opisują R, F i M razem, a nie tylko M. Sprawdzian: k-means z tym samym k i ziarnem tylko na M,
    zgodność podziałów mierzona ARI (1 = te same grupy, 0 = zgodność przypadkowa). Obala: ARI >= 0,9.
 8. Hipoteza: podział nie zależy od ziarna ani od tego, na których członkach się uczył. Sprawdzian: 5 innych ziaren
    (1-5) na wszystkich członkach oraz dopasowanie na losowej połowie członków z przypisaniem wszystkich; ARI z wersją.
    Obala: którekolwiek ARI < 0,8.
 9. Hipoteza: każdy klaster to grupa, do której marketing może osobno mówić. Sprawdzian: liczebności klastrów.
    Obala: którykolwiek klaster ma mniej niż 1% członków.
10. Hipoteza: silhouette nie zależy od wylosowanej próbki. Sprawdzian: silhouette na dwóch innych próbkach 20 000
    (ziarna 1 i 2). Obala: różnica od wyniku głównego większa niż 0,05.
"""

import argparse
import importlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score

from api.adapters.db.polaczenie import polacz

KATALOG = Path(__file__).resolve().parent
PROBKA = 20_000
ZIARNO_PROBKI = 0
PERMUTACJE = 20
ZIARNA_STABILNOSCI = (1, 2, 3, 4, 5)
ZIARNA_INNYCH_PROBEK = (1, 2)
MIN_UDZIAL_KLASTRA = 0.01


def wczytaj_cechy(con, t0: date) -> pd.DataFrame:
    """Wiersze `rfm` dla t0 z typem karty, posortowane po id_czlonka, żeby próbka i k-means były powtarzalne."""
    cechy = con.execute(
        "SELECT r.*, c.typ_karty FROM rfm r JOIN club_czlonkowie c USING (id_czlonka) "
        "WHERE r.t0 = $t0 ORDER BY r.id_czlonka",
        {"t0": t0},
    ).df()
    if cechy.empty:
        raise ValueError(f"Brak wierszy rfm dla t0 = {t0}. Zapisz je: python -m api.ai.segmentacja.rfm --t0 {t0}")
    return cechy.set_index("id_czlonka")


def wczytaj_model(wersja: str):
    return importlib.import_module(f"api.ai.segmentacja.versions.{wersja}").Model


def probka(liczba: int, ziarno: int) -> np.ndarray:
    """Numery wierszy losowej próbki do silhouette (bez powtórzeń)."""
    return np.random.default_rng(ziarno).choice(liczba, size=min(PROBKA, liczba), replace=False)


def silhouette_na_probce(x: np.ndarray, etykiety: np.ndarray, ziarno: int) -> float:
    indeksy = probka(len(x), ziarno)
    return float(silhouette_score(x[indeksy], etykiety[indeksy]))


def ocen(cechy: pd.DataFrame, klasa_modelu) -> dict:
    model = klasa_modelu(ziarno=0).dopasuj(cechy)
    segment = model.przypisz(cechy)
    kolumny = list(klasa_modelu.KOLUMNY)
    x = cechy[kolumny].to_numpy(dtype=float)
    etykiety = segment.to_numpy()

    # Wynik główny: silhouette na próbce 20 000 (ziarno 0), liczebności i średnie w klastrach.
    indeksy = probka(len(x), ZIARNO_PROBKI)
    sil = silhouette_na_probce(x, etykiety, ZIARNO_PROBKI)
    klastry = (
        cechy.assign(segment=segment)
        .groupby("segment")
        .agg(
            czlonkowie=("r_dni", "size"),
            r_srednia=("r_dni", "mean"),
            f_srednia=("f_transakcje", "mean"),
            m_srednia=("m_netto_pln", "mean"),
            m_min=("m_netto_pln", "min"),
            m_max=("m_netto_pln", "max"),
            karty_salonowe=("typ_karty", lambda s: int((s == "salonowa").sum())),
            karty_wykonawcy=("typ_karty", lambda s: int((s == "wykonawca").sum())),
            karty_standard=("typ_karty", lambda s: int((s == "standard").sum())),
        )
    )
    klastry["udzial_pct"] = 100 * klastry["czlonkowie"] / len(cechy)

    # 6. Linia bazowa: te same etykiety losowo przemieszane na tej samej próbce.
    rng = np.random.default_rng(0)
    losowe = [float(silhouette_score(x[indeksy], rng.permutation(etykiety[indeksy]))) for _ in range(PERMUTACJE)]

    # 7. Czy to tylko przedziały M: k-means z tym samym k i ziarnem na samym M.
    k = int(segment.nunique())
    tylko_m = KMeans(n_clusters=k, random_state=0).fit_predict(cechy[["m_netto_pln"]].to_numpy(dtype=float))
    ari_tylko_m = float(adjusted_rand_score(etykiety, tylko_m))

    # 8. Stabilność: inne ziarna i uczenie na losowej połowie członków. Dla każdego ziarna zapisujemy też liczebności
    # klastrów (od największego) i silhouette na tej samej próbce, żeby było widać, jak wygląda inny podział.
    ari_ziarna, podzialy_ziaren = {}, {}
    for z in ZIARNA_STABILNOSCI:
        inne = klasa_modelu(ziarno=z).dopasuj(cechy).przypisz(cechy).to_numpy()
        ari_ziarna[z] = float(adjusted_rand_score(etykiety, inne))
        podzialy_ziaren[z] = {
            "liczebnosci": sorted(np.bincount(inne).tolist(), reverse=True),
            "silhouette": float(silhouette_score(x[indeksy], inne[indeksy])),
        }
    polowa = cechy.sample(frac=0.5, random_state=1)
    ari_polowa = float(adjusted_rand_score(etykiety, klasa_modelu(ziarno=0).dopasuj(polowa).przypisz(cechy).to_numpy()))

    # 10. Silhouette na innych próbkach.
    sil_inne = {z: silhouette_na_probce(x, etykiety, z) for z in ZIARNA_INNYCH_PROBEK}

    rozrzut = cechy[kolumny].agg(["std", "min", "max"]).T

    sprawdziany = {
        "6_lepszy_niz_losowy": {
            "wynik": sil,
            "najwieksze_losowe": max(losowe),
            "obalil": sil <= max(losowe),
        },
        "7_nie_tylko_m": {"ari_z_kmeans_tylko_na_m": ari_tylko_m, "obalil": ari_tylko_m >= 0.9},
        "8_stabilnosc": {
            "ari_inne_ziarna": ari_ziarna,
            "podzialy_innych_ziaren": podzialy_ziaren,
            "liczebnosci_wersji": sorted(np.bincount(etykiety).tolist(), reverse=True),
            "ari_polowa_czlonkow": ari_polowa,
            "obalil": min([*ari_ziarna.values(), ari_polowa]) < 0.8,
        },
        "9_wielkosc_klastrow": {
            "najmniejszy_udzial_pct": float(klastry["udzial_pct"].min()),
            "klastry_ponizej_1_pct": int((klastry["udzial_pct"] < 100 * MIN_UDZIAL_KLASTRA).sum()),
            "obalil": bool((klastry["udzial_pct"] < 100 * MIN_UDZIAL_KLASTRA).any()),
        },
        "10_silhouette_inne_probki": {
            "silhouette": sil_inne,
            "najwieksza_roznica": max(abs(v - sil) for v in sil_inne.values()),
            "obalil": max(abs(v - sil) for v in sil_inne.values()) > 0.05,
        },
    }
    return {
        "czlonkowie": len(cechy),
        "kolumny": kolumny,
        "probka": len(indeksy),
        "silhouette": sil,
        "silhouette_losowe": losowe,
        "klastry": klastry.reset_index().to_dict(orient="records"),
        "centroidy": model.centroidy.reset_index().to_dict(orient="records"),
        "rozrzut_cech": rozrzut.reset_index(names="cecha").to_dict(orient="records"),
        "sprawdziany": sprawdziany,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena wersji segmentacji na tabeli rfm.")
    parser.add_argument("--wersja", required=True, help="katalog w versions/, np. v1_rfm_surowe")
    parser.add_argument("--t0", type=date.fromisoformat, default=date(2026, 9, 30), help="dzień migawki RRRR-MM-DD")
    argumenty = parser.parse_args()
    con = polacz()
    try:
        cechy = wczytaj_cechy(con, argumenty.t0)
    finally:
        con.close()
    wynik = {"wersja": argumenty.wersja, "t0": argumenty.t0.isoformat(), **ocen(cechy, wczytaj_model(argumenty.wersja))}
    sciezka = KATALOG / f"wyniki_{argumenty.wersja}.json"
    sciezka.write_text(json.dumps(wynik, ensure_ascii=False, indent=2, default=_na_json) + "\n", encoding="utf-8")
    print(json.dumps(wynik, ensure_ascii=False, indent=2, default=_na_json))
    print(f"Zapisano {sciezka}")


def _na_json(wartosc):
    if isinstance(wartosc, (np.integer,)):
        return int(wartosc)
    if isinstance(wartosc, (np.floating,)):
        return float(wartosc)
    if isinstance(wartosc, np.bool_):
        return bool(wartosc)
    raise TypeError(f"Nie umiem zapisać {type(wartosc)} w JSON")


if __name__ == "__main__":
    main()
