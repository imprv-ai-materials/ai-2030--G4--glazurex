"""Zapis ocenionych wersji segmentacji w MLflow: eksperyment `segmentacja`, przebieg o nazwie folderu z `versions/`.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`):

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.zapis_mlflow                       # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.zapis_mlflow --wersja v1_rfm_log

Liczby bierzemy z plików wyników oceny (`wyniki_*.json` obok), a modeli nie uczymy od nowa. MLflow pokazuje więc
dokładnie to, co `docs/c1_rfm.md` i `evals/porownanie.md`. Metryki z prefiksem `wspolny/` pochodzą ze wspólnego zbioru
oceny (`rfm` bez kont technicznych) i tylko je wolno porównywać między wersjami. Prefiks `wlasny/` oznacza zbiór
i przestrzeń, w których wersję oceniono przy jej powstaniu.

Przebieg dostaje tag `wyniki_sha256`, czyli skrót użytych plików wyników. Ponowne uruchomienie z tymi samymi wynikami
niczego nie dubluje, a nowe wyniki tej samej wersji dają nowy przebieg o tej samej nazwie.
Nowa wersja segmentacji potrzebuje tu własnej funkcji w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import sklearn
from sklearn.cluster import KMeans

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA
from api.ai.segmentacja.evals.ocena import PROBKA, ZIARNO_PROBKI
from api.ai.segmentacja.versions import v1_rfm_log, v1_rfm_surowe, v2_hdbscan, v2_kmeans

EKSPERYMENT = "segmentacja"
KATALOG = Path(__file__).resolve().parent
KATALOG_SEGMENTACJI = KATALOG.parent
RAPORT = "docs/c1_rfm.md"


@dataclass
class Zapis:
    nazwa_w_porownaniu: str
    opis: str
    parametry: dict[str, object]
    metryki: dict[str, float]
    serie: dict[str, list[tuple[int, float]]] = field(default_factory=dict)
    tagi: dict[str, str] = field(default_factory=dict)
    pliki: list[Path] = field(default_factory=list)
    raport: str = RAPORT
    wykresy: list[Path] = field(default_factory=list)
    model: list[Path] = field(default_factory=list)


def _czytaj(nazwa: str) -> dict:
    return json.loads((KATALOG / nazwa).read_text(encoding="utf-8"))


def _werdykt(sprawdzian: dict) -> str:
    return "obalił" if sprawdzian["obalil"] else "nie obalił"


def _parametry_kmeans(modul) -> dict[str, object]:
    """Parametry wspólne: cechy, k i ustawienia k-means. Wersje używają domyślnych ustawień scikit-learn."""
    domyslne = KMeans().get_params()
    return {
        "kolumny": ",".join(modul.Model.KOLUMNY),
        "k": modul.model.K,
        "ziarno": 0,
        "kmeans_init": domyslne["init"],
        "kmeans_n_init": domyslne["n_init"],
        "kmeans_max_iter": domyslne["max_iter"],
        "kmeans_algorithm": domyslne["algorithm"],
        "scikit_learn": sklearn.__version__,
        "probka_silhouette": PROBKA,
        "ziarno_probki": ZIARNO_PROBKI,
    }


def _wspolny(porownanie: dict, wersja: str) -> tuple[dict[str, float], dict[str, list[tuple[int, float]]], str]:
    """Metryki wersji na wspólnym zbiorze oceny (z wyniki_v1_rfm_log.json, tabela 23 raportu)."""
    w = porownanie["wersje"][wersja]
    liczebnosci = w["liczebnosci"]
    metryki = {
        "wspolny/czlonkowie": porownanie["zbior_oceny"],
        "wspolny/liczba_klastrow": len(liczebnosci),
        "wspolny/najmniejszy_klaster": min(liczebnosci),
    }
    for przestrzen, miary in w["miary"].items():
        for miara, wartosc in miary.items():
            metryki[f"wspolny/{miara}_{przestrzen}"] = wartosc
    serie = {"wspolny/liczebnosc": list(enumerate(liczebnosci, start=1))}
    return metryki, serie, " / ".join(str(x) for x in liczebnosci)


def zapis_v1_rfm_surowe() -> Zapis:
    wlasne, porownanie = _czytaj("wyniki_v1_rfm_surowe.json"), _czytaj("wyniki_v1_rfm_log.json")
    s = wlasne["sprawdziany"]
    stab = s["8_stabilnosc"]
    metryki = {
        "wlasny/czlonkowie": wlasne["czlonkowie"],
        "wlasny/silhouette_surowe": wlasne["silhouette"],
        "wlasny/silhouette_losowe_max": max(wlasne["silhouette_losowe"]),
        "wlasny/ari_z_kmeans_tylko_na_m": s["7_nie_tylko_m"]["ari_z_kmeans_tylko_na_m"],
        "wlasny/ari_ziarno_min": min(stab["ari_inne_ziarna"].values()),
        "wlasny/ari_polowa_czlonkow": stab["ari_polowa_czlonkow"],
        "wlasny/najmniejszy_udzial_pct": s["9_wielkosc_klastrow"]["najmniejszy_udzial_pct"],
        "wlasny/silhouette_inne_probki_max_roznica": s["10_silhouette_inne_probki"]["najwieksza_roznica"],
    }
    serie = {
        "wlasny/liczebnosc": list(enumerate(stab["liczebnosci_wersji"], start=1)),
        "stabilnosc/ari_ziarno": [(int(z), a) for z, a in stab["ari_inne_ziarna"].items()],
        "stabilnosc/silhouette_ziarno": [(int(z), p["silhouette"]) for z, p in stab["podzialy_innych_ziaren"].items()],
    }
    m_wsp, s_wsp, liczebnosci_wsp = _wspolny(porownanie, "v1_rfm_surowe")
    return Zapis(
        nazwa_w_porownaniu="Segmentacja v1",
        opis="k-means z k = 5 na surowych R, F, M, bez skalowania i bez wyłączania kont. Raport: docs/c1_rfm.md, "
        "tabele 11-14 i 23.",
        parametry={
            **_parametry_kmeans(v1_rfm_surowe),
            "t0": wlasne["t0"],
            "przeksztalcenie": "brak",
            "skalowanie": "brak",
            "konta_techniczne": "w klastrach",
            "zbior_uczacy": "rfm t0, wszyscy członkowie",
        },
        metryki={**metryki, **m_wsp},
        serie={**serie, **s_wsp},
        tagi={
            "liczebnosci/wlasny": " / ".join(str(x) for x in stab["liczebnosci_wersji"]),
            "liczebnosci/wspolny": liczebnosci_wsp,
            "sprawdzian/06_lepszy_niz_losowy": _werdykt(s["6_lepszy_niz_losowy"]),
            "sprawdzian/07_nie_tylko_m": _werdykt(s["7_nie_tylko_m"]),
            "sprawdzian/08_stabilnosc": _werdykt(stab),
            "sprawdzian/09_wielkosc_klastrow": _werdykt(s["9_wielkosc_klastrow"]),
            "sprawdzian/10_silhouette_inne_probki": _werdykt(s["10_silhouette_inne_probki"]),
        },
        pliki=[KATALOG / "wyniki_v1_rfm_surowe.json", KATALOG / "wyniki_v1_rfm_log.json"],
    )


def zapis_v1_rfm_log() -> Zapis:
    porownanie = _czytaj("wyniki_v1_rfm_log.json")
    v2 = porownanie["v2"]
    s = v2["sprawdziany"]
    stab = s["15_stabilnosc"]
    jedna_cecha = s["14_nie_jedna_cecha"]["ari_z_kmeans_na_jednej_cesze"]
    metryki = {
        "wlasny/czlonkowie": porownanie["zbior_oceny"],
        "wlasny/silhouette_log_std": v2["silhouette"],
        "wlasny/davies_bouldin_log_std": v2["davies_bouldin"],
        "wlasny/silhouette_losowe_max": max(s["13_lepszy_niz_losowy"]["losowe"]),
        "wlasny/ari_jedna_cecha_r": jedna_cecha["R"],
        "wlasny/ari_jedna_cecha_log1p_f": jedna_cecha["log1p(F)"],
        "wlasny/ari_jedna_cecha_log1p_m": jedna_cecha["log1p(M)"],
        "wlasny/ari_ziarno_min": min(z["ari"] for z in stab["ziarna"].values()),
        "wlasny/ari_polowa_czlonkow": stab["ari_polowa_czlonkow"],
        "wlasny/ari_rok_wczesniej": s["19_trwalosc_w_czasie"]["ari"],
        "wlasny/najmniejszy_udzial_pct": s["16_wielkosc_klastrow"]["najmniejszy_udzial_pct"],
        "wlasny/silhouette_inne_probki_max_roznica": s["17_silhouette_inne_probki"]["najwieksza_roznica"],
        "konta_techniczne_poza_segmentami": porownanie["wersje"]["v1_rfm_log"]["konta_techniczne_poza_segmentami"],
    }
    serie = {
        "stabilnosc/ari_ziarno": [(int(z), d["ari"]) for z, d in stab["ziarna"].items()],
        "stabilnosc/silhouette_ziarno": [(int(z), d["silhouette"]) for z, d in stab["ziarna"].items()],
        "lokiec/inercja": [(w["k"], w["inercja"]) for w in v2["lokiec"]],
        "lokiec/silhouette": [(w["k"], w["silhouette"]) for w in v2["lokiec"]],
        "lokiec/davies_bouldin": [(w["k"], w["davies_bouldin"]) for w in v2["lokiec"]],
        "lokiec/najmniejszy_klaster": [(w["k"], w["najmniejszy_klaster"]) for w in v2["lokiec"]],
    }
    m_wsp, s_wsp, liczebnosci_wsp = _wspolny(porownanie, "v1_rfm_log")
    return Zapis(
        nazwa_w_porownaniu="Segmentacja v2",
        opis="k-means z k = 5 na R, log1p(F), log1p(M) po standaryzacji; konta techniczne odłożone (segment -1). "
        "Raport: docs/c1_rfm.md, tabele 15-25.",
        parametry={
            **_parametry_kmeans(v1_rfm_log),
            "t0": porownanie["t0"],
            "przeksztalcenie": "log1p na F i M",
            "skalowanie": "StandardScaler na R, log1p(F), log1p(M)",
            "konta_techniczne": "odłożone, segment -1 (tabela konta_techniczne)",
            "zbior_uczacy": "rfm t0 bez kont technicznych",
            "t0_sprawdzianu_w_czasie": s["19_trwalosc_w_czasie"]["t0_wczesniej"],
        },
        metryki={**metryki, **m_wsp},
        serie={**serie, **s_wsp},
        tagi={
            "liczebnosci/wspolny": liczebnosci_wsp,
            "sprawdzian/13_lepszy_niz_losowy": _werdykt(s["13_lepszy_niz_losowy"]),
            "sprawdzian/14_nie_jedna_cecha": _werdykt(s["14_nie_jedna_cecha"]),
            "sprawdzian/15_stabilnosc": _werdykt(stab),
            "sprawdzian/16_wielkosc_klastrow": _werdykt(s["16_wielkosc_klastrow"]),
            "sprawdzian/17_silhouette_inne_probki": _werdykt(s["17_silhouette_inne_probki"]),
            "sprawdzian/18_k5_na_tle_k_2_10": _werdykt(s["18_k5_na_tle_k_2_10"]),
            "sprawdzian/19_trwalosc_w_czasie": _werdykt(s["19_trwalosc_w_czasie"]),
        },
        pliki=[KATALOG / "wyniki_v1_rfm_log.json"],
    )


def _parametry_cech12(wyniki: dict) -> dict[str, object]:
    """Parametry wspólne Segmentacji v3 i v4: zbiór oceny `cechy_segmentacji` i 12 cech po standaryzacji."""
    return {
        "t0": wyniki["t0"],
        "kolumny": ",".join(CECHY_GRUPOWANIA),
        "zbior_uczacy": "cechy_segmentacji t0 (bez kont technicznych)",
        "przeksztalcenie": "log1p na R, F i M w tabeli cechy_segmentacji; udziały bez zmian",
        "skalowanie": "StandardScaler na 12 cechach",
        "probka_silhouette": wyniki["probka"],
        "ziarno_probki": wyniki["ziarno_probki"],
        "scikit_learn": sklearn.__version__,
    }


def _liczebnosci_klastrow(liczebnosci: dict[str, int]) -> list[int]:
    return [n for k, n in liczebnosci.items() if k != "-1"]


def zapis_v2_kmeans() -> Zapis:
    wyniki = _czytaj("wyniki_v2_hdbscan.json")
    v3 = wyniki["v3"]
    s = v3["sprawdziany"]
    klastry = _liczebnosci_klastrow(v3["liczebnosci"])
    domyslne = KMeans().get_params()
    return Zapis(
        nazwa_w_porownaniu="Segmentacja v3",
        opis="k-means z k = 5 na 12 cechach zachowania po standaryzacji (linia bazowa dla v2_hdbscan). "
        "Raport: docs/c1_hdbscan.md.",
        parametry={
            **_parametry_cech12(wyniki),
            "k": v2_kmeans.model.K,
            "ziarno": 0,
            "kmeans_init": domyslne["init"],
            "kmeans_n_init": domyslne["n_init"],
        },
        metryki={
            "cechy12/czlonkowie": wyniki["czlonkowie"],
            "cechy12/liczba_klastrow": v3["liczba_klastrow"],
            "cechy12/najmniejszy_klaster": min(klastry),
            "cechy12/silhouette": v3["silhouette"],
            "wlasny/silhouette_losowe_max": max(s["1_lepsza_niz_losowa"]["losowe"]),
            "wlasny/ari_ziarno_min": min(z["ari"] for z in s["2_stabilnosc_ziarna"]["ziarna"].values()),
        },
        serie={
            "cechy12/liczebnosc": list(enumerate(klastry, start=1)),
            "stabilnosc/ari_ziarno": [(int(z), d["ari"]) for z, d in s["2_stabilnosc_ziarna"]["ziarna"].items()],
        },
        tagi={
            "liczebnosci/cechy12": " / ".join(str(n) for n in klastry),
            "sprawdzian/01_lepsza_niz_losowa": _werdykt(s["1_lepsza_niz_losowa"]),
            "sprawdzian/02_stabilnosc_ziarna": _werdykt(s["2_stabilnosc_ziarna"]),
        },
        pliki=[KATALOG / "wyniki_v2_hdbscan.json"],
        raport="docs/c1_hdbscan.md",
    )


def zapis_v2_hdbscan() -> Zapis:
    wyniki = _czytaj("wyniki_v2_hdbscan.json")
    wy = wyniki["wybrana"]
    s = wy["sprawdziany"]
    klastry = _liczebnosci_klastrow(wy["liczebnosci"])
    katalog = KATALOG_SEGMENTACJI / "versions" / "v2_hdbscan"
    return Zapis(
        nazwa_w_porownaniu="Segmentacja v4",
        opis="Standaryzacja 12 cech zachowania, UMAP do 10 wymiarów, HDBSCAN (prediction_data=True); min_cluster_size "
        "wybrany w siatce 1 000-6 000. Raport: docs/c1_hdbscan.md.",
        parametry={
            **_parametry_cech12(wyniki),
            "min_cluster_size": wy["min_cluster_size"],
            "min_samples": v2_hdbscan.model.MIN_SAMPLES,
            "umap_wymiary": v2_hdbscan.model.WYMIARY,
            **{f"umap_{k}": v for k, v in v2_hdbscan.model.UMAP_PARAMETRY.items()},
            "ziarno": 0,
            "siatka_min_cluster_size": ",".join(str(w["min_cluster_size"]) for w in wyniki["siatka"]),
            "regula_wyboru": "najwyższe silhouette bez szumu wśród wariantów z >= 3 klastrami i szumem <= 20%",
            "umap_learn": wy["artefakty"]["biblioteki"]["umap-learn"],
            "hdbscan": wy["artefakty"]["biblioteki"]["hdbscan"],
        },
        metryki={
            "cechy12/czlonkowie": wyniki["czlonkowie"],
            "cechy12/liczba_klastrow": wy["liczba_klastrow"],
            "cechy12/najmniejszy_klaster": min(klastry),
            "cechy12/szum_pct": wy["szum_pct"],
            "cechy12/silhouette_bez_szumu": wy["silhouette"],
            "cechy12/silhouette_v3_te_same_osoby": s["4_lepsza_niz_kmeans"]["silhouette_v3"],
            "wlasny/silhouette_losowe_max": s["3_lepsza_niz_losowa"]["losowe_max"],
            "wlasny/ari_prosta_regula": s["5_nie_prosta_regula"]["ari"],
            "wlasny/ari_ziarno_min": min(z["ari"] for z in s["6_stabilnosc_ziarna"]["ziarna"].values()),
            "wlasny/ari_polowa_czlonkow": s["7_polowa_czlonkow"]["ari"],
            "wlasny/ari_min_samples_50": s["8_min_samples_50"]["ari"],
            "wlasny/ari_rok_wczesniej": s["9_trwalosc_w_czasie"]["ari"],
            "wlasny/ari_zapisany_model": s["10_zapisany_model"]["ari"],
            "wlasny/najmniejszy_udzial_pct": s["11_wielkosc_klastrow"]["najmniejszy_pct"],
        },
        serie={
            "cechy12/liczebnosc": list(enumerate(klastry, start=1)),
            "siatka/liczba_klastrow": [(w["min_cluster_size"], w["liczba_klastrow"]) for w in wyniki["siatka"]],
            "siatka/szum_pct": [(w["min_cluster_size"], w["szum_pct"]) for w in wyniki["siatka"]],
            "siatka/silhouette_bez_szumu": [
                (w["min_cluster_size"], w["silhouette"]) for w in wyniki["siatka"] if w["silhouette"] is not None
            ],
        },
        tagi={
            "liczebnosci/cechy12": " / ".join(str(n) for n in klastry),
            **{f"sprawdzian/{int(k.split('_')[0]):02d}_{k.split('_', 1)[1]}": _werdykt(v) for k, v in s.items()},
        },
        pliki=[KATALOG / "wyniki_v2_hdbscan.json"],
        raport="docs/c1_hdbscan.md",
        wykresy=[KATALOG_GLOWNY / wy["mapa"]["plik"]],
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / plik for plik in wy["artefakty"]["pliki"])],
    )


WERSJE = {
    "v1_rfm_surowe": zapis_v1_rfm_surowe,
    "v1_rfm_log": zapis_v1_rfm_log,
    "v2_kmeans": zapis_v2_kmeans,
    "v2_hdbscan": zapis_v2_hdbscan,
}


def zapisz(
    wersja: str, adres: str | None = None, katalog_artefaktow: Path | None = None, z_modelem: bool = False
) -> tuple[str, bool]:
    """Zapisuje wersję jako przebieg o nazwie `wersja`; zwraca (id przebiegu, czy powstał nowy).

    `z_modelem` dokłada do przebiegu pliki modelu (np. skaler, UMAP i HDBSCAN wersji v2_hdbscan, kilkaset MB)."""
    if wersja not in WERSJE:
        raise KeyError(f"Nie znam wersji {wersja}. Znane: {', '.join(WERSJE)}")
    if not (KATALOG_SEGMENTACJI / "versions" / wersja).is_dir():
        raise FileNotFoundError(f"Brak katalogu versions/{wersja}")
    zapis = WERSJE[wersja]()
    skrot = _skrot(zapis.pliki)
    id_eksperymentu = eksperyment(EKSPERYMENT, adres, katalog_artefaktow)
    juz_sa = mlflow.search_runs(
        experiment_ids=[id_eksperymentu],
        filter_string=f"tags.wersja = '{wersja}' and tags.wyniki_sha256 = '{skrot}'",
        output_format="list",
    )
    if juz_sa:
        return juz_sa[0].info.run_id, False
    tagi = {
        "wersja": wersja,
        "nazwa_w_porownaniu": zapis.nazwa_w_porownaniu,
        "raport": zapis.raport,
        "aktywna_w_current_yaml": "tak" if _aktywna_wersja() == wersja else "nie",
        "wyniki_sha256": skrot,
        "zrodlo_wynikow": ", ".join(p.name for p in zapis.pliki),
        "git_commit": _git_commit(),
        **zapis.tagi,
    }
    with mlflow.start_run(experiment_id=id_eksperymentu, run_name=wersja, tags=tagi, description=zapis.opis) as run:
        mlflow.log_params(zapis.parametry)
        mlflow.log_metrics({k: float(v) for k, v in zapis.metryki.items()})
        for nazwa, punkty in zapis.serie.items():
            for krok, wartosc in punkty:
                mlflow.log_metric(nazwa, float(wartosc), step=int(krok))
        for plik in zapis.pliki:
            mlflow.log_artifact(str(plik), artifact_path="wyniki")
        for plik in zapis.wykresy:
            mlflow.log_artifact(str(plik), artifact_path="wykresy")
        for plik in zapis.model if z_modelem else []:
            mlflow.log_artifact(str(plik), artifact_path="model")
        return run.info.run_id, True


def _skrot(pliki: list[Path]) -> str:
    h = hashlib.sha256()
    for plik in pliki:
        h.update(plik.read_bytes())
    return h.hexdigest()


def _aktywna_wersja() -> str | None:
    for linia in (KATALOG_SEGMENTACJI / "current.yaml").read_text(encoding="utf-8").splitlines():
        if linia.startswith("version:"):
            wartosc = linia.split(":", 1)[1].split("#")[0].strip()
            return None if wartosc in ("", "null", "~") else wartosc
    return None


def _git_commit() -> str:
    try:
        wynik = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=KATALOG_GLOWNY, capture_output=True, text=True, check=True, timeout=10
        )
        return wynik.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "nieznany"


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapis wersji segmentacji w MLflow (eksperyment segmentacja).")
    parser.add_argument(
        "--wersja", action="append", choices=list(WERSJE), help="folder z versions/; domyślnie wszystkie"
    )
    parser.add_argument("--bez-modelu", action="store_true", help="nie dokładaj plików modelu (artefakty wersji)")
    argumenty = parser.parse_args()
    for wersja in argumenty.wersja or list(WERSJE):
        id_przebiegu, nowy = zapisz(wersja, z_modelem=not argumenty.bez_modelu)
        print(f"{wersja}: {'zapisano przebieg' if nowy else 'już był przebieg'} {id_przebiegu}")


if __name__ == "__main__":
    main()
