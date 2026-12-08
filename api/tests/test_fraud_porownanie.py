import json
from datetime import date

import numpy as np
import pandas as pd
import pytest

from api.adapters.mlflow.sledzenie import mlflow
from api.ai.fraud_model.evals import zapis_mlflow
from api.ai.fraud_model.evals.porownanie import grupy_wyboru, losowania_wyboru, miary


def zbior_i_ranking(wiersze):
    """wiersze: (id, dzień, priorytet, blokada, z_etykietą, wartość)."""
    df = pd.DataFrame(wiersze, columns=["id_zdarzenia", "dzien", "priorytet", "blokada", "z_etykieta", "wartosc"])
    return df[["id_zdarzenia", "dzien", "z_etykieta", "wartosc"]], df[["id_zdarzenia", "priorytet", "blokada"]]


D1, D2 = date(2026, 1, 1), date(2026, 1, 2)
DZIEN_Z_REMISEM = [
    ("e1", D1, 2, True, True, 100.0),
    ("e2", D1, 1, False, True, 50.0),
    ("e3", D1, 1, False, False, 0.0),
    ("e4", D1, 0, False, True, 30.0),
    ("e5", D1, 0, False, False, 0.0),
]


def test_blokady_zawsze_wybrane_a_reszta_wedlug_priorytetu_do_limitu():
    zbior, ranking = zbior_i_ranking(DZIEN_Z_REMISEM)

    m = miary(grupy_wyboru(zbior, ranking, top_n=3))

    assert m["wybrane"] == 3
    assert m["zlapane"] == 2
    assert m["zlapana_wartosc_pln"] == 150
    assert m["recall"] == round(2 / 3, 4)
    assert m["recall_wartosc"] == round(150 / 180, 4)
    assert m["uczciwe_blokady"] == 0


def test_remis_na_granicy_daje_wartosc_oczekiwana():
    zbior, ranking = zbior_i_ranking(DZIEN_Z_REMISEM)

    m = miary(grupy_wyboru(zbior, ranking, top_n=2))

    # e1 zablokowane; jedno miejsce na dwa zdarzenia z priorytetem 1, z których jedno to nadużycie.
    assert m["zlapane"] == 1.5
    assert m["zlapana_wartosc_pln"] == 125
    assert m["precyzja"] == 0.75


def test_blokady_ponad_limit_tez_sa_wybrane_i_licza_sie_jako_uczciwe():
    zbior, ranking = zbior_i_ranking(
        [
            ("b1", D2, 2, True, True, 10.0),
            ("b2", D2, 2, True, False, 0.0),
            ("b3", D2, 2, True, False, 0.0),
            ("x", D2, 1, False, True, 5.0),
        ]
    )

    m = miary(grupy_wyboru(zbior, ranking, top_n=2))

    assert (m["wybrane"], m["blokady"], m["uczciwe_blokady"], m["zlapane"]) == (3, 3, 2, 1)


def test_brak_priorytetu_dla_zdarzenia_to_blad():
    zbior, ranking = zbior_i_ranking(DZIEN_Z_REMISEM)

    with pytest.raises(ValueError):
        grupy_wyboru(zbior, ranking.iloc[1:], top_n=2)


def test_losowania_remisu_maja_srednia_bliska_wartosci_oczekiwanej():
    zbior, ranking = zbior_i_ranking(DZIEN_Z_REMISEM)
    g = grupy_wyboru(zbior, ranking, top_n=2)

    los = losowania_wyboru(g, np.random.default_rng(0), losowania=4_000)

    assert set(np.unique(los)) <= {1, 2}
    assert abs(los.mean() - miary(g)["zlapane"]) < 0.05


@pytest.fixture
def adres(tmp_path):
    """MLflow bez serwera: baza SQLite i artefakty w katalogu tymczasowym, nie w dev/mlflow."""
    return f"sqlite:///{tmp_path / 'mlflow.db'}"


def test_v0_reguly_ma_przebieg_w_eksperymencie_fraud_z_liczbami_z_wynikow(adres, tmp_path):
    id_przebiegu, nowy = zapis_mlflow.zapisz("v0_reguly", adres, tmp_path / "artefakty")
    drugi, nowy_drugi = zapis_mlflow.zapisz("v0_reguly", adres, tmp_path / "artefakty")
    wyniki = json.loads(zapis_mlflow.WYNIKI_POROWNANIA.read_text(encoding="utf-8"))["wersje"]["v0_reguly"]

    przebieg = mlflow.get_run(id_przebiegu)
    assert (nowy, nowy_drugi, drugi) == (True, False, id_przebiegu)
    assert mlflow.get_experiment(przebieg.info.experiment_id).name == "fraud"
    assert przebieg.info.run_name == "v0_reguly"
    assert przebieg.data.metrics["top100/zlapane"] == wyniki["miary"]["zlapane"]
    assert przebieg.data.metrics["top100/uczciwe_blokady"] == wyniki["miary"]["uczciwe_blokady"]
    assert przebieg.data.tags["sprawdzian/T2"] == wyniki["sprawdziany"]["T2"]["werdykt"]
    assert przebieg.data.params["top_n_dziennie"] == "100"


@pytest.mark.parametrize("wersja", ["v2_if", "v2_ae"])
def test_zapis_v2_bierze_liczby_z_wynikow_porownania_i_sprawdzianow_a(wersja):
    zapis = zapis_mlflow.WERSJE[wersja]()
    porownanie = json.loads(zapis_mlflow.WYNIKI_POROWNANIA.read_text(encoding="utf-8"))["wersje"][wersja]
    anomalie = json.loads((zapis_mlflow.KATALOG / "wyniki_c2_anomalie.json").read_text(encoding="utf-8"))

    assert zapis.metryki["top100/zlapane"] == porownanie["miary"]["zlapane"]
    assert zapis.metryki["a2/linia_kwoty_zlapane"] == anomalie["a2_linia_kwoty"]["zlapane"]
    werdykty = {s["id"].split()[0]: s["werdykt"] for s in anomalie["sprawdziany"] if s["id"].endswith(wersja)}
    assert {k.removeprefix("sprawdzian/"): v for k, v in zapis.tagi.items() if k.startswith("sprawdzian/A")} == werdykty
    assert zapis.raport == "docs/c2_anomalie.md"
    assert [p.name for p in zapis.model] == ["artefakty.json", "model.joblib"]


def test_zapis_v2_hybryda_bierze_liczby_z_wynikow_i_model_v2_if():
    zapis = zapis_mlflow.WERSJE["v2_hybryda"]()
    porownanie = json.loads(zapis_mlflow.WYNIKI_POROWNANIA.read_text(encoding="utf-8"))["wersje"]["v2_hybryda"]
    hybryda = json.loads((zapis_mlflow.KATALOG / "wyniki_c2_hybryda.json").read_text(encoding="utf-8"))

    assert zapis.metryki["top100/zlapane"] == porownanie["miary"]["zlapane"]
    assert zapis.metryki["top100/uczciwe_blokady"] == porownanie["miary"]["uczciwe_blokady"]
    assert zapis.metryki["hybryda/blokady_z_etykieta"] == hybryda["hybryda"]["blokady"]["z_etykieta"]
    werdykty = {s["id"]: s["werdykt"] for s in hybryda["sprawdziany"] if s["id"].startswith("H")}
    assert {k.removeprefix("sprawdzian/"): v for k, v in zapis.tagi.items() if k.startswith("sprawdzian/H")} == werdykty
    assert zapis.parametry["reguly_blokujace"] == "R05,R14"
    assert [p.parent.name for p in zapis.model][0] == "v2_if"
