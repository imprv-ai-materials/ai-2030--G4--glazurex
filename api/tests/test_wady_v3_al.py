"""Nowa klasa naklucie_szkliwa: kontrakt z `klasy`, ocena w porownanie.py, dane i głowica v3_al, rundy celowane
i licznik punktów (docs/c3_nowa_wada.md); na małych danych, bez data/ i bez Label Studio."""

import duckdb
import numpy as np
import pandas as pd
import pytest
import torch

from api.ai.wady_model.base import KLASY, NOWE_KLASY, ModelWad
from api.ai.wady_model.evals import c3_nowa_wada, porownanie
from api.ai.wady_model.versions.v3_al import trening
from api.ai.wady_model.versions.v3_al.model import KLASY_WERSJI, NOWA_KLASA
from api.contexts_boundaries.jakosc_bc import rundy_celowane


class Model7(ModelWad):
    klasy = KLASY_WERSJI

    def prawdopodobienstwa(self, zdjecia):
        p = np.full((len(zdjecia), 7), 0.01)
        p[:, 6] = 0.94
        return p


def test_kontrakt_nowa_klasa_na_koncu():
    assert KLASY_WERSJI[: len(KLASY)] == KLASY and NOWA_KLASA in NOWE_KLASY
    ocena = Model7().ocen([np.zeros((4, 4, 3), np.uint8)])[0]
    assert ocena.klasa == NOWA_KLASA and not ocena.krytyczna and set(ocena.prawdopodobienstwa) == set(KLASY_WERSJI)


def test_przewidywania_biora_klasy_modelu():
    wiersze = pd.DataFrame({"id_zdjecia": ["a"], "etykieta": ["ok"], "linia": [3], "id_partii": ["P"]})
    pred = porownanie.przewidywania(Model7(), wiersze, [np.zeros((4, 4, 3), np.uint8)])
    assert pred["przewidziana"].tolist() == [NOWA_KLASA] and f"p_{NOWA_KLASA}" in pred


def test_miary_nowej_klasy_i_szesc_klas_w_macro_f1():
    y = np.array(["ok", "ok", NOWA_KLASA, NOWA_KLASA])
    p = np.array(["ok", NOWA_KLASA, NOWA_KLASA, "plama_szkliwa"])
    m = porownanie.miary(pd.DataFrame({"etykieta": y, "przewidziana": p, "linia": [3, 3, 3, 3]}))
    nowa = m["nowe_klasy"][0]
    assert nowa["klasa"] == NOWA_KLASA and nowa["czulosc"] == 0.5 and nowa["precyzja"] == 0.5
    assert nowa["nazwane_wada"]["trafione"] == 2 and nowa["przewidziane_przy_ok"]["trafione"] == 1
    assert len(m["klasy"]) == len(KLASY) and m["macierz_pomylek_pelna"]["etykiety"][-1] == NOWA_KLASA
    stare = porownanie.miary(pd.DataFrame({"etykieta": ["ok"], "przewidziana": ["ok"], "linia": [1]}))
    assert "nowe_klasy" not in stare  # wersje bez nowej klasy: wynik jak dotąd


def test_rozszerzenie_glowicy_zachowuje_stare_wiersze():
    siec = torch.nn.Module()
    siec.classifier = torch.nn.Linear(8, len(KLASY))
    siec.get_classifier = lambda: siec.classifier
    stare = siec.classifier.weight.detach().clone()
    trening.rozszerz_glowice(siec, 0)
    assert siec.classifier.out_features == 7 and torch.equal(siec.classifier.weight[:6], stare)
    assert float(siec.classifier.weight[6].detach().std()) < 0.05


def _oceny() -> pd.DataFrame:
    wiersze = []
    for i in range(40):
        inna = i < 12
        wiersze.append(
            {
                "id_zdjecia": f"IMG-{i:06d}",
                "werdykt": "inna_wada" if inna else ("ok" if i % 5 else "nie_wiem"),
                "linia": 3 if i < 30 else 1,
                "data_czas": pd.Timestamp("2026-08-10" if i % 7 else "2026-07-20"),
                "id_partii": f"P{i // 2}",
                "partia_test_b": i in (2, 3, 20, 21),
                "partia_test_nowa": i in (4, 5, 22),
                "przebiegi": ["celowane_l3_od_2026-08-01"],
                "sciezka": f"x/{i}.jpg",
            }
        )
    return pd.DataFrame(wiersze)


def test_dane_v3_al_bez_partii_testowych_i_walidacyjnych():
    o = _oceny()
    k = trening.kandydaci(o)
    assert not o.loc[k, "partia_test_nowa"].any() and (o.loc[k, "linia"] == 3).all()
    assert (o.loc[k, "data_czas"] >= pd.Timestamp("2026-08-01")).all()
    d = trening.podzial(o, 0)
    walid = set(d["partie_walidacyjne"])
    assert walid and not set(d["nowe"]["id_partii"]) & walid and not set(d["stare"]["id_partii"]) & walid
    assert not d["stare"]["partia_test_b"].any() and not d["stare"]["partia_test_nowa"].any()
    # nakłucia z partii test_B nie odpadają: idą do uczenia albo do walidacji nowej klasy
    z_test_b = o.loc[k & o["partia_test_b"], "id_zdjecia"]
    assert len(z_test_b) and z_test_b.isin(pd.concat([d["nowe"], d["walidacja_nowej"]])["id_zdjecia"]).all()
    assert set(d["walidacja_nowej"]["etykieta"]) <= {*KLASY, NOWA_KLASA}


def test_wagi_nowej_klasy_jak_srednia_starej_wady():
    etykiety = pd.Series(["ok"] * 50 + ["pekniecie"] * 10 + ["odprysk"] * 20 + [NOWA_KLASA] * 3)
    w = trening.wagi(etykiety, pd.Series([1] * len(etykiety)))
    sumy = pd.Series(w).groupby(etykiety.to_numpy()).sum()
    assert sumy[NOWA_KLASA] == pytest.approx((sumy["pekniecie"] + sumy["odprysk"]) / 2) and w.sum() == pytest.approx(1)


def test_zestawy_rund_celowanych():
    con = duckdb.connect()
    con.execute(
        "CREATE TABLE metadane_zdjec AS SELECT * FROM (VALUES "
        + ", ".join(
            f"('IMG-{i:06d}', 'data/obrazy/pula/{i}.jpg', 'pula', {1 + i % 3}, 'pojemnik_do_decyzji', 'P{i % 50}',"
            f" TIMESTAMP '2026-{7 + i % 3:02d}-0{1 + i % 9} 10:00:00')"
            for i in range(600)
        )
        + ", ('T1', 'x', 'test_nowa', 3, NULL, 'P2', TIMESTAMP '2026-08-03 10:00:00')"
        + ") t(id_zdjecia, sciezka, zbior, linia, strumien, id_partii, data_czas)"
    )
    c = rundy_celowane.zdjecia_zestawu("celowane_l3_od_2026-08-01", con)
    assert (c["linia"] == 3).all() and (c["data_czas"] >= pd.Timestamp("2026-08-01")).all()
    assert "P2" not in set(c["id_partii"]) and c["data_czas"].is_monotonic_increasing
    k = rundy_celowane.zdjecia_zestawu("kontrola_l12_od_2026-08-01", con)
    assert len(k) == 100 and k["linia"].isin([1, 2]).all()
    assert (
        k["id_zdjecia"].tolist()
        == rundy_celowane.zdjecia_zestawu("kontrola_l12_od_2026-08-01", con)["id_zdjecia"].tolist()
    )


def test_licznik_punktow_liczy_male_ciemne_kropki():
    obraz = np.full((320, 320, 3), 90, np.uint8)  # ciemna taśma
    obraz[40:280, 40:280] = 210  # jasna płytka
    for x, y in [(100, 100), (150, 200), (220, 120)]:
        obraz[y : y + 3, x : x + 3] = 60  # kropki 3 × 3
    obraz[160:162, 60:260] = 120  # długa ciemna linia (żyłka), to nie kropka
    skladowe = c3_nowa_wada.skladowe_punktow(obraz, 32)
    assert c3_nowa_wada.liczba_punktow(skladowe, 0.6) == 3
