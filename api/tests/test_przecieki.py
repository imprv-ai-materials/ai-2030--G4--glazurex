"""Testy wersji z cechami grafu i wersji z celowym przeciekiem (docs/c2_przecieki.md).

Wszystko, co liczy LightGBM, zostaje poza tym plikiem (testy v3 uruchamiają je w osobnym procesie,
`test_v3_lgbm.py`); tu sprawdzamy listy cech, zapytania, wejście bez przecieku, AUC i to, że wersji z przeciekiem
nie da się wdrożyć.
"""

import importlib
import json

import numpy as np
import pandas as pd
import pytest
import yaml

from api.ai.fraud_model.evals import c2_przecieki, porownanie, zapis_mlflow
from api.ai.fraud_model.versions.v3_lgbm import model as v3
from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf
from api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi import model as przeciek_a
from api.ai.fraud_model.versions.v3_lgbm_przeciek_status import model as przeciek_b

PRZECIEKI = ("v3_lgbm_przeciek_sasiedzi", "v3_lgbm_przeciek_status")


def cechy_przykladowe() -> pd.DataFrame:
    cechy = pd.DataFrame(
        {
            "typ_zdarzenia": ["zamowienie", "zwrot", "punkty"],
            "rodzaj_zdarzenia": ["zamowienie", "zwrot", "wymiana"],
            "metoda_platnosci": ["karta", None, None],
            "status_zamowienia": ["chargeback", None, None],
            **{k: [1.0, np.nan, 2.0] for k in (*v3.LICZBOWE, *graf.CECHY_GRAFU, przeciek_a.PRZECIEK)},
        },
        index=pd.Index(["E1", "E2", "E3"], name="id_zdarzenia"),
    )
    cechy[przeciek_a.PRZECIEK] = [5.0, 0.0, 0.0]
    cechy[przeciek_a.UCZCIWA] = [0.0, 0.0, 0.0]
    return cechy


def test_current_yaml_nie_wskazuje_wersji_z_przeciekiem():
    aktywna = yaml.safe_load((v3.Model.KATALOG.parent.parent / "current.yaml").read_text(encoding="utf-8"))["version"]
    assert aktywna not in PRZECIEKI
    for w in PRZECIEKI:
        modul = importlib.import_module(f"api.ai.fraud_model.versions.{w}.model")
        assert modul.NIE_WDRAZAC is True
        assert "PRZECIEK - nie wdrażać" in modul.NAZWA
        assert "nie wdrażać" in zapis_mlflow.NAZWY_RODZINY_V3[w]


def test_porownanie_zna_wersje_z_grafem_i_przeciekami():
    for w in ("v3_lgbm_graf", *PRZECIEKI):
        assert w in porownanie.WERSJE
        assert w in zapis_mlflow.WERSJE


def test_listy_cech_wersji():
    assert graf.Model.LICZBOWE == v3.LICZBOWE + graf.CECHY_GRAFU
    assert przeciek_a.PRZECIEK in przeciek_a.Model.LICZBOWE and przeciek_a.UCZCIWA not in przeciek_a.Model.LICZBOWE
    assert przeciek_b.Model.KATEGORIE[przeciek_b.PRZECIEK] == przeciek_b.STATUSY
    assert "przeciek_sasiedzi_eksport" in przeciek_a.Model.zapytanie_cech()
    assert "esklep_zamowienia" in przeciek_b.Model.zapytanie_cech()
    assert "esklep_zamowienia" not in graf.Model.zapytanie_cech()


def test_macierz_ma_cechy_wersji_w_stalej_kolejnosci():
    cechy = cechy_przykladowe()
    x_graf = graf.Model().macierz(cechy)
    x_b = przeciek_b.Model().macierz(cechy)

    assert list(x_graf.columns) == [*graf.Model.LICZBOWE, *graf.Model.KATEGORIE]
    assert list(x_b.columns) == [*graf.Model.LICZBOWE, *przeciek_b.Model.KATEGORIE]
    assert x_b.loc["E1", "status_zamowienia"] == "chargeback" and pd.isna(x_b.loc["E2", "status_zamowienia"])
    with pytest.raises(ValueError, match="spoza listy"):
        przeciek_b.Model().macierz(cechy.assign(status_zamowienia="nowe"))


def test_wejscie_bez_przecieku():
    cechy = cechy_przykladowe()
    assert przeciek_a.bez_przecieku(cechy)[przeciek_a.PRZECIEK].tolist() == [0.0, 0.0, 0.0]
    assert przeciek_b.bez_przecieku(cechy)[przeciek_b.PRZECIEK].isna().all()
    assert cechy[przeciek_a.PRZECIEK].tolist() == [5.0, 0.0, 0.0]  # oryginał bez zmian


def test_auc_cechy_liczbowej_kategorii_i_kierunek():
    y = np.array([0, 0, 1, 1])
    assert c2_przecieki.auc_cechy(pd.Series([1.0, 2.0, 3.0, 4.0]), y, False)["auc"] == 1.0
    odwrotnie = c2_przecieki.auc_cechy(pd.Series([4.0, 3.0, 2.0, 1.0]), y, False)
    assert (odwrotnie["auc"], odwrotnie["kierunek"]) == (1.0, "niżej = nadużycie")
    # brak wartości liczy się jak wartość niższa od każdej innej
    assert c2_przecieki.auc_cechy(pd.Series([np.nan, np.nan, 3.0, 4.0]), y, False)["auc"] == 1.0
    status = pd.Series(["zrealizowane", "zrealizowane", "chargeback", "chargeback"])
    assert c2_przecieki.auc_cechy(status, y, True)["auc"] == 1.0
    assert c2_przecieki.auc_cechy(pd.Series([1.0, 2.0, 3.0, 4.0]), np.array([0, 0, 0, 0]), False) is None


def test_grupa_rodzaju_naduzycia():
    cechy = cechy_przykladowe()
    assert c2_przecieki.grupa_rodzaju(cechy, "karta").tolist() == [True, False, False]
    assert c2_przecieki.grupa_rodzaju(cechy, "zwrot").tolist() == [False, True, False]
    assert c2_przecieki.grupa_rodzaju(cechy, "punkty").tolist() == [False, False, True]


@pytest.mark.skipif(
    not (zapis_mlflow.KATALOG / "wyniki_c2_przecieki.json").exists(), reason="brak wyników evals/c2_przecieki.py"
)
@pytest.mark.parametrize("wersja", ["v3_lgbm_graf", *PRZECIEKI])
def test_zapis_mlflow_bierze_liczby_z_wynikow_i_oznacza_przecieki(wersja):
    zapis = zapis_mlflow.WERSJE[wersja]()
    wyniki_porownania = json.loads(zapis_mlflow.WYNIKI_POROWNANIA.read_text(encoding="utf-8"))["wersje"][wersja]
    assert zapis.metryki["top100/zlapane"] == wyniki_porownania["miary"]["zlapane"]
    assert (zapis.tagi.get("przeciek") == "nie wdrażać") == (wersja in PRZECIEKI)
    assert zapis.raport == "docs/c2_przecieki.md"
