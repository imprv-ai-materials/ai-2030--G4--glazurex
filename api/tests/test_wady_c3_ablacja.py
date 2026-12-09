"""Ablacja Wad płytek v2 (`ai/wady_model/evals/c3_ablacja.py`) na małych danych, bez data/."""

import numpy as np
import pandas as pd
import pytest

from api.ai.wady_model.evals import c3_ablacja


def _pred(przewidziane: list[str]) -> pd.DataFrame:
    etykiety = ["ok", "ok", "ok", "ok", "pekniecie", "odprysk", "plama_szkliwa", "wypaczenie"]
    return pd.DataFrame(
        {"id_zdjecia": [f"IMG-{i:06d}" for i in range(8)], "etykieta": etykiety, "przewidziana": przewidziane}
    )


def test_wskazniki():
    y = np.array(["ok", "ok", "pekniecie", "wypaczenie"])
    w = c3_ablacja.wskazniki(y, np.array(["ok", "odprysk", "odprysk", "ok"]))
    assert w["wady_nazwane_wada"] == 0.5 and w["krytyczne_nazwane_wada"] == 1.0 and w["ok_do_kontrolera"] == 0.5


def test_bootstrap_wad_kierunek_i_wyrownanie_po_id():
    slaby = _pred(["ok"] * 8)
    mocny = _pred(["ok", "ok", "ok", "ok", "pekniecie", "odprysk", "plama_szkliwa", "wypaczenie"])
    wynik = c3_ablacja.bootstrap_wad(mocny, slaby.iloc[::-1])  # inna kolejność wierszy: wyrównanie po id_zdjecia
    assert wynik["roznica"] == pytest.approx(1.0)
    assert wynik["odsetek_losowan_bez_wzrostu"] < 0.05
    odwrotnie = c3_ablacja.bootstrap_wad(slaby, mocny)
    assert odwrotnie["roznica"] == pytest.approx(-1.0) and odwrotnie["odsetek_losowan_bez_wzrostu"] == 1.0


def test_klucze_etapow():
    assert c3_ablacja.klucz("v2_augmentacja", 0) == "v2_augmentacja"
    assert c3_ablacja.klucz("v2_augmentacja", 1) == "v2_augmentacja_ziarno_1"
    assert len(c3_ablacja.KLUCZE) == 12
