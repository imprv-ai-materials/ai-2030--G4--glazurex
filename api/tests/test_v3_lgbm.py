"""Testy Nadużyć v3 (`versions/v3_lgbm`) i jego oceny.

Pytest w jednej sesji ładuje też PyTorch (testy v2), a PyTorch i LightGBM nie mogą liczyć w jednym procesie
(`ai/fraud_model/__init__.py`), więc wszystko, co uczy albo przewiduje LightGBM, uruchamiamy w osobnym interpreterze.
"""

import json
import subprocess
import sys
import textwrap

import duckdb
import numpy as np
import pandas as pd
import pytest

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.fraud_model.evals import zapis_mlflow
from api.ai.fraud_model.versions.v3_lgbm import model as v3


def uruchom_osobno(kod: str) -> subprocess.CompletedProcess:
    """Kod Pythona w nowym interpreterze z `api/` na ścieżce; zwraca wynik z wyjściem tekstowym."""
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(kod)],
        cwd=KATALOG_GLOWNY,
        env={"PYTHONPATH": str(KATALOG_GLOWNY / "api"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        timeout=600,
    )


def cechy_syntetyczne(n: int = 3_000, ziarno: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(ziarno)
    typ = rng.choice(["zamowienie", "zwrot", "punkty"], size=n, p=[0.6, 0.1, 0.3])
    rodzaj = np.where(typ == "punkty", rng.choice(["wymiana", "polecenie", "opinia"], size=n), typ)
    metoda = np.where(typ == "zamowienie", rng.choice(["karta", "blik", "przelew", "raty", "pobranie"], size=n), None)
    cechy = pd.DataFrame(
        {
            "typ_zdarzenia": typ,
            "rodzaj_zdarzenia": rodzaj,
            "metoda_platnosci": metoda,
            **{k: rng.poisson(2, size=n).astype("float64") for k in v3.LICZBOWE},
        },
        index=pd.Index([f"E{i:06d}" for i in range(n)], name="id_zdarzenia"),
    )
    cechy["kwota_do_mediany_konta"] = cechy["kwota_do_mediany_konta"].where(rng.random(n) > 0.2)
    return cechy


def test_moduly_oceny_nie_laduja_torch_ani_lightgbm():
    wynik = uruchom_osobno("""
        import sys
        from api.ai.fraud_model.evals import c2_lgbm, porownanie
        from api.ai.fraud_model.versions.v3_lgbm import model
        print(sorted(m for m in ("torch", "lightgbm") if m in sys.modules))
    """)
    assert wynik.returncode == 0, wynik.stderr
    assert wynik.stdout.strip() == "[]"


def test_porownanie_zna_v3_i_laduje_modul_dopiero_na_zadanie():
    from api.ai.fraud_model.evals import porownanie

    assert porownanie.WERSJE["v3_lgbm"] == "api.ai.fraud_model.versions.v3_lgbm.model"
    assert porownanie.modul_wersji("v3_lgbm").NAZWA == "Nadużycia v3, LightGBM"


def test_macierz_ma_stale_kategorie_i_zostawia_braki():
    cechy = cechy_syntetyczne(50)
    x = v3.macierz(cechy)

    assert list(x["metoda_platnosci"].cat.categories) == list(v3.KATEGORIE["metoda_platnosci"])
    assert x["kwota_do_mediany_konta"].isna().sum() == cechy["kwota_do_mediany_konta"].isna().sum()
    assert x.loc[cechy["typ_zdarzenia"] != "zamowienie", "metoda_platnosci"].isna().all()
    with pytest.raises(ValueError, match="spoza listy"):
        v3.macierz(cechy.assign(typ_zdarzenia="paragon"))


def test_wybor_wariantu_wedlug_zlapanych_a_przy_remisie_wedlug_wartosci():
    a = {"zlapane": 10.0, "recall_wartosc": 0.5}
    assert (
        v3.wybierz_wariant({"wagi_klas": a, "probkowanie": {"zlapane": 12.0, "recall_wartosc": 0.1}}) == "probkowanie"
    )
    assert (
        v3.wybierz_wariant({"wagi_klas": a, "probkowanie": {"zlapane": 11.0, "recall_wartosc": 0.6}}) == "probkowanie"
    )
    assert v3.wybierz_wariant({"wagi_klas": a, "probkowanie": {"zlapane": 11.0, "recall_wartosc": 0.4}}) == "wagi_klas"


def test_etykiety_znane_tylko_sprzed_dnia_wdrozenia_i_w_czasie_lokalnym():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE ryzyko_zdarzenia AS SELECT * FROM (VALUES
            ('E1', TIMESTAMP '2023-12-31 23:30:00'),  -- 2024-01-01 00:30 czasu lokalnego
            ('E2', TIMESTAMP '2025-06-30 10:00:00'),
            ('E3', TIMESTAMP '2025-06-30 11:00:00'),
            ('E4', TIMESTAMP '2025-06-30 22:30:00')   -- 2025-07-01 00:30 czasu lokalnego: poza okresem
        ) t(id_zdarzenia, data_czas_utc)
    """)
    con.execute("""
        CREATE TABLE ryzyko_etykiety AS SELECT * FROM (VALUES
            ('E1', DATE '2024-02-01'), ('E2', DATE '2026-01-01'), ('E4', DATE '2025-08-01')
        ) t(id_zdarzenia, data_etykiety)
    """)

    etykiety = v3.etykiety_znane(con, "2024-01-01", "2025-07-01", przed="2026-01-01")

    assert etykiety.to_dict() == {"E1": 1, "E2": 0, "E3": 0}


def test_priorytety_licza_w_osobnym_procesie_gdy_torch_jest_w_procesie(monkeypatch):
    wywolania = []
    monkeypatch.setitem(sys.modules, "torch", object())
    monkeypatch.setattr(v3, "priorytety_w_osobnym_procesie", lambda od, do: wywolania.append((od, do)) or "osobno")

    assert v3.priorytety(None, "2026-01-01", "2026-04-01") == "osobno"
    assert wywolania == [("2026-01-01", "2026-04-01")]


def test_bez_etykiet_model_nadzorowany_nie_uczy_sie():
    with pytest.raises(ValueError, match="etykiet"):
        v3.Model().dopasuj(cechy_syntetyczne(20))


def test_uczenie_probkowanie_wagi_i_kalibracja_w_osobnym_procesie(tmp_path):
    cechy = cechy_syntetyczne()
    rng = np.random.default_rng(1)
    # Nadużycie częstsze przy dużej kwocie, żeby model miał czego się nauczyć.
    p = 1 / (1 + np.exp(-(cechy["kwota_pln"].to_numpy() - 8)))
    etykiety = pd.Series((rng.random(len(cechy)) < p).astype(int), index=cechy.index)
    cechy.to_parquet(tmp_path / "cechy.parquet")
    etykiety.to_frame("y").to_parquet(tmp_path / "y.parquet")

    wynik = uruchom_osobno(f"""
        import json
        import numpy as np, pandas as pd
        from api.ai.fraud_model.versions.v3_lgbm import model as v3
        cechy = pd.read_parquet("{tmp_path / 'cechy.parquet'}")
        y = pd.read_parquet("{tmp_path / 'y.parquet'}")["y"]
        wynik = {{}}
        for wariant in v3.WARIANTY:
            m = v3.Model(ziarno=0, wariant=wariant).dopasuj(cechy, y)
            surowy = m.wynik(cechy)
            m.kalibruj(cechy, y)
            p = m.priorytet(cechy)
            wynik[wariant] = {{
                "uczenie": m.uczenie,
                "a": m.platt[0],
                "ta_sama_kolejnosc": bool((np.argsort(surowy.to_numpy(), kind="stable")
                                           == np.argsort(p.to_numpy(), kind="stable")).all()),
                "p_w_0_1": bool(((p > 0) & (p < 1)).all()),
                "powtarzalny": bool(np.allclose(
                    v3.Model(ziarno=0, wariant=wariant).dopasuj(cechy, y).wynik(cechy), surowy)),
            }}
        print(json.dumps(wynik))
    """)
    assert wynik.returncode == 0, wynik.stderr
    w = json.loads(wynik.stdout.strip().splitlines()[-1])
    naduzycia = int(etykiety.sum())

    uczciwe = len(cechy) - naduzycia
    assert naduzycia * v3.UCZCIWE_NA_NADUZYCIE < uczciwe  # dane testu muszą naprawdę próbkować uczciwe
    assert w["probkowanie"]["uczenie"]["wiersze_uczace"] == naduzycia * (1 + v3.UCZCIWE_NA_NADUZYCIE)
    assert w["wagi_klas"]["uczenie"]["wiersze_uczace"] == len(cechy)
    assert w["wagi_klas"]["uczenie"]["scale_pos_weight"] == pytest.approx((len(cechy) - naduzycia) / naduzycia)
    for wariant in v3.WARIANTY:
        assert w[wariant]["a"] > 0
        assert w[wariant]["ta_sama_kolejnosc"]
        assert w[wariant]["p_w_0_1"]
        assert w[wariant]["powtarzalny"]


@pytest.mark.skipif(not (v3.Model.KATALOG / "artefakty.json").exists(), reason="brak zapisanych artefaktów v3_lgbm")
def test_zapis_mlflow_v3_bierze_liczby_z_wynikow_i_oznacza_bledna_ewaluacje():
    zapis = zapis_mlflow.WERSJE["v3_lgbm"]()
    porownanie = json.loads(zapis_mlflow.WYNIKI_POROWNANIA.read_text(encoding="utf-8"))["wersje"]["v3_lgbm"]
    lgbm = json.loads((zapis_mlflow.KATALOG / "wyniki_c2_lgbm.json").read_text(encoding="utf-8"))

    assert zapis.metryki["top100/zlapane"] == porownanie["miary"]["zlapane"]
    assert zapis.metryki["bledna_ewaluacja_na_wczoraj/wrzesien_precyzja"] == lgbm["wrzesien"]["v3_lgbm"]["precyzja"]
    assert not any(k.startswith("top100/") and "wrzesien" in k for k in zapis.metryki)
    assert {k.removeprefix("sprawdzian/"): v for k, v in zapis.tagi.items() if k.startswith("sprawdzian/L")} == {
        s["id"]: s["werdykt"] for s in lgbm["sprawdziany"]
    }
    assert [p.name for p in zapis.model] == ["artefakty.json", "model.joblib", "wariant_odrzucony.joblib"]
