"""Podsumowanie Wad płytek (`ai/wady_model/evals/c3_podsumowanie.py`) na małych danych, bez data/."""

import pandas as pd
import pytest

from api.ai.wady_model.evals import c3_podsumowanie as cp


def test_wilson_obejmuje_odsetek():
    dol, gora = cp._wilson(27, 600)
    assert dol < 27 / 600 < gora and 0 < dol and gora < 1


def test_zestawy_licza_wady_z_inna_wada_i_nie_wiem_w_mianowniku():
    o = pd.DataFrame(
        {
            "przebieg": ["entropia_ziarno_0"] * 4 + ["losowo_ziarno_0"] * 2,
            "runda": [1, 1, 2, 2, 1, 1],
            "id_zdjecia": ["a", "b", "c", "a", "d", "e"],
            "werdykt": ["pekniecie", "inna_wada", "nie_wiem", "pekniecie", "ok", "ok"],
            "anotator": ["h"] * 6,
        }
    )
    z = {r["zestaw"]: r for r in cp.zestawy(o)}
    al = z["active learning (entropia)"]
    assert al["oceny"] == 4 and al["zdjecia"] == 3 and al["rundy"] == 2
    assert al["wady"] == 3 and al["odsetek_wad"] == pytest.approx(0.75) and al["nie_wiem"] == 1
    assert z["losowo z puli"]["wady"] == 0


def test_miary_test_nowa_bez_macro_f1():
    pred = pd.DataFrame(
        {"etykieta": ["naklucie_szkliwa", "naklucie_szkliwa", "ok"], "przewidziana": ["ok", "plama_szkliwa", "ok"]}
    )
    m = cp.miary(pred, "test_nowa")
    assert m["wady_nazwane_wada"] == 0.5 and m["ok_do_kontrolera"] == 0.0 and "macro_f1" not in m
