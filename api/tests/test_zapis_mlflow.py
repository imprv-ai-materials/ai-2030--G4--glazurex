import json

import pytest

from api.adapters.mlflow.sledzenie import eksperyment, mlflow, sprawdz_serwer
from api.ai.segmentacja.evals.zapis_mlflow import EKSPERYMENT, KATALOG, WERSJE, zapisz


@pytest.fixture
def adres(tmp_path):
    """MLflow bez serwera: baza SQLite i artefakty w katalogu tymczasowym, nie w dev/mlflow."""
    return f"sqlite:///{tmp_path / 'mlflow.db'}"


def przebiegi(nazwa_wersji: str):
    id_eksperymentu = mlflow.get_experiment_by_name(EKSPERYMENT).experiment_id
    return mlflow.search_runs(
        experiment_ids=[id_eksperymentu], filter_string=f"tags.wersja = '{nazwa_wersji}'", output_format="list"
    )


def test_kazda_wersja_ma_przebieg_o_nazwie_folderu_z_versions(adres, tmp_path):
    for wersja in WERSJE:
        zapisz(wersja, adres, tmp_path / "artefakty")

    for wersja in WERSJE:
        (przebieg,) = przebiegi(wersja)
        assert przebieg.info.run_name == wersja
        if wersja == "v2_hdbscan":
            assert int(przebieg.data.params["min_cluster_size"]) >= 1000
        else:
            assert przebieg.data.params["k"] == "5"
        assert (tmp_path / "artefakty" / EKSPERYMENT).is_dir()


def test_v2_hdbscan_ma_siatke_mape_i_raport(adres, tmp_path):
    zapisz("v2_hdbscan", adres, tmp_path / "artefakty")
    wyniki = json.loads((KATALOG / "wyniki_v2_hdbscan.json").read_text(encoding="utf-8"))

    (przebieg,) = przebiegi("v2_hdbscan")
    assert przebieg.data.tags["raport"] == "docs/c1_hdbscan.md"
    assert przebieg.data.metrics["cechy12/silhouette_bez_szumu"] == wyniki["wybrana"]["silhouette"]
    siatka = mlflow.MlflowClient().get_metric_history(przebieg.info.run_id, "siatka/szum_pct")
    assert [m.step for m in siatka] == [w["min_cluster_size"] for w in wyniki["siatka"]]
    pliki = [a.path for a in mlflow.MlflowClient().list_artifacts(przebieg.info.run_id, "wykresy")]
    assert pliki == ["wykresy/c1_hdbscan_mapa_2d.html"]


def test_metryki_w_mlflow_to_liczby_z_plikow_wynikow(adres, tmp_path):
    zapisz("v1_rfm_surowe", adres, tmp_path / "artefakty")
    zapisz("v1_rfm_log", adres, tmp_path / "artefakty")
    wyniki_v1 = json.loads((KATALOG / "wyniki_v1_rfm_surowe.json").read_text(encoding="utf-8"))
    wyniki_v2 = json.loads((KATALOG / "wyniki_v1_rfm_log.json").read_text(encoding="utf-8"))

    (v1,) = przebiegi("v1_rfm_surowe")
    (v2,) = przebiegi("v1_rfm_log")
    assert v1.data.metrics["wlasny/silhouette_surowe"] == wyniki_v1["silhouette"]
    assert v2.data.metrics["wlasny/silhouette_log_std"] == wyniki_v2["v2"]["silhouette"]
    for wersja, przebieg in (("v1_rfm_surowe", v1), ("v1_rfm_log", v2)):
        miary = wyniki_v2["wersje"][wersja]["miary"]
        assert przebieg.data.metrics["wspolny/silhouette_log_std"] == miary["log_std"]["silhouette"]
        assert przebieg.data.metrics["wspolny/davies_bouldin_surowe"] == miary["surowe"]["davies_bouldin"]
    assert v2.data.tags["sprawdzian/15_stabilnosc"] == "obalił"
    lokiec = mlflow.MlflowClient().get_metric_history(v2.info.run_id, "lokiec/inercja")
    assert [m.step for m in lokiec] == list(range(2, 11))


def test_ponowny_zapis_tych_samych_wynikow_nie_dubluje_przebiegu(adres, tmp_path):
    pierwszy, nowy = zapisz("v1_rfm_log", adres, tmp_path / "artefakty")
    drugi, nowy_drugi = zapisz("v1_rfm_log", adres, tmp_path / "artefakty")

    assert (nowy, nowy_drugi) == (True, False)
    assert pierwszy == drugi
    assert len(przebiegi("v1_rfm_log")) == 1


def test_eksperyment_mozna_otworzyc_drugi_raz(adres, tmp_path):
    assert eksperyment(EKSPERYMENT, adres, tmp_path) == eksperyment(EKSPERYMENT, adres, tmp_path)


def test_bez_serwera_blad_mowi_jak_go_uruchomic():
    with pytest.raises(ConnectionError, match="pypyr start_mlflow"):
        sprawdz_serwer("http://127.0.0.1:9")


def test_nieznana_wersja_jest_bledem(adres):
    with pytest.raises(KeyError, match="Nie znam wersji"):
        zapisz("v9_nie_ma", adres)
