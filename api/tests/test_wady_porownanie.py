"""Ocena Wad płytek na zbiorach testowych (`ai/wady_model/evals/porownanie.py`) na małych danych, bez data/."""

import json

import pandas as pd
import pytest

import api.ai.wady_model.evals.porownanie as porownanie
from api.ai.wady_model.base import KLASY


def _pred(przewidziane: list[str]) -> pd.DataFrame:
    etykiety = ["ok", "ok", "ok", "ok", "pekniecie", "odprysk", "plama_szkliwa", "wypaczenie"]
    return pd.DataFrame(
        {
            "id_zdjecia": [f"IMG-{i:06d}" for i in range(len(etykiety))],
            "etykieta": etykiety,
            "linia": [1, 1, 2, 3, 1, 2, 1, 3],
            "id_partii": "P",
            "przewidziana": przewidziane,
        }
    )


def test_miary_krytyczne_i_kontroler():
    # pęknięcie nazwane odpryskiem liczy się jako wykryta wada krytyczna; odprysk nazwany ok nie
    pred = _pred(["ok", "wypaczenie", "ok", "ok", "odprysk", "ok", "plama_szkliwa", "wypaczenie"])
    m = porownanie.miary(pred)
    assert m["recall_krytycznych_liczby"] == {"trafione": 1, "zdjecia": 2, "wartosc": 0.5}
    assert m["odsetek_do_kontrolera_liczby"] == {"trafione": 1, "zdjecia": 4, "wartosc": 0.25}
    assert m["trafnosc"] == pytest.approx(5 / 8)
    assert len(m["macierz_pomylek"]) == len(KLASY) and sum(map(sum, m["macierz_pomylek"])) == 8
    zimne = {s["swiatlo"]: s for s in m["swiatla"]}["zimne (linia 1)"]
    assert zimne["ok_do_kontrolera"]["trafione"] == 1 and zimne["ok_do_kontrolera"]["zdjecia"] == 2


def test_zawsze_ok_nie_wykrywa_wad():
    m = porownanie.miary(porownanie.zawsze_ok(_pred(["ok"] * 8)))
    assert m["recall_krytycznych"] == 0.0 and m["odsetek_do_kontrolera"] == 0.0


def test_sprawdziany_para_i_werdykty():
    dobra = _pred(["ok", "ok", "ok", "ok", "pekniecie", "odprysk", "plama_szkliwa", "wypaczenie"])
    slaba = _pred(["ok"] * 8)
    test = {"a": porownanie.miary(dobra), "b": porownanie.miary(slaba)}
    test[porownanie.ZAWSZE_OK] = porownanie.miary(porownanie.zawsze_ok(dobra))
    indeksy = porownanie.losowania(8, ile=50)
    stara_para = porownanie.PARA_T3
    porownanie.PARA_T3 = ("a", "b")
    try:
        s = porownanie.sprawdziany(test, dict(test), {"a": dobra, "b": slaba}, indeksy)
    finally:
        porownanie.PARA_T3 = stara_para
    assert s["a"]["T1"]["werdykt"] == "nie obalił" and s["b"]["T1"]["werdykt"] == "obalił"
    assert s["a"]["T2"]["roznica"] == 0.0
    assert s["T3"]["roznica_macro_f1"] > 0 and set(s["T3"]) >= {"werdykt", "odsetek_losowan_bez_przewagi"}


def test_zbior_testowy_nie_jest_otwierany_drugi_raz(tmp_path, monkeypatch):
    wyniki = {"zbiory": {"test_A": {"zdjecia": 8, "wersje": {w: {} for w in porownanie.WERSJE}}}}
    (tmp_path / "wyniki_porownanie.json").write_text(json.dumps(wyniki))

    def zakazane():
        raise AssertionError("ocena nie może sięgać do bazy, gdy wszystkie wersje mają już wynik")

    monkeypatch.setattr(porownanie, "polacz", zakazane)
    assert porownanie.ocen("test_A", tmp_path) == wyniki
