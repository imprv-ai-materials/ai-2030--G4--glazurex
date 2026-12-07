import numpy as np
import pandas as pd
import pytest

from api.ai.segmentacja.base import SEGMENT_POZA, ModelSegmentacji
from api.ai.segmentacja.evals.porownanie import porownaj, tabela_porownania
from api.ai.segmentacja.versions.v1_rfm_log import Model


@pytest.fixture
def cechy() -> pd.DataFrame:
    """60 członków w pięciu grupach o różnym R, F i M oraz dwa konta techniczne z ogromnym F i M."""
    rng = np.random.default_rng(0)
    wiersze = []
    for grupa, (r, f, m) in enumerate([(20, 2, 300), (600, 1, 150), (40, 15, 5_000), (300, 4, 1_500), (5, 40, 20_000)]):
        for i in range(12):
            wiersze.append(
                (f"C{grupa}{i:02d}", r + rng.integers(0, 10), f + rng.integers(0, 2), m * rng.uniform(0.9, 1.1))
            )
    wiersze += [("T1", 0, 1500, 600_000.0), ("T2", 1, 1400, 500_000.0)]
    tabela = pd.DataFrame(wiersze, columns=["id_czlonka", "r_dni", "f_transakcje", "m_netto_pln"])
    tabela["typ_karty"] = np.where(tabela["id_czlonka"].str.startswith("T"), "salonowa", "standard")
    tabela["konto_techniczne"] = tabela["id_czlonka"].str.startswith("T")
    tabela["t0"] = pd.Timestamp("2026-09-30")
    return tabela.set_index("id_czlonka")


def test_wersja_spelnia_kontrakt_segmentacji():
    assert issubclass(Model, ModelSegmentacji)


def test_konta_techniczne_dostaja_segment_poza_a_reszta_jeden_z_pieciu(cechy):
    segment = Model().dopasuj(cechy).przypisz(cechy)

    assert (segment[["T1", "T2"]] == SEGMENT_POZA).all()
    assert sorted(segment[~cechy["konto_techniczne"]].unique()) == [0, 1, 2, 3, 4]


def test_standaryzacja_liczona_bez_kont_technicznych(cechy):
    model = Model().dopasuj(cechy)

    x = model.przestrzen(cechy[~cechy["konto_techniczne"]])
    np.testing.assert_allclose(x.mean(axis=0), 0, atol=1e-9)
    np.testing.assert_allclose(x.std(axis=0), 1, atol=1e-9)


def test_f_i_m_ida_przez_log1p_a_r_nie(cechy):
    model = Model().dopasuj(cechy)
    klienci = cechy[~cechy["konto_techniczne"]]

    surowe = model.skaler.inverse_transform(model.przestrzen(klienci))
    np.testing.assert_allclose(surowe[:, 0], klienci["r_dni"])
    np.testing.assert_allclose(surowe[:, 1], np.log1p(klienci["f_transakcje"]))
    np.testing.assert_allclose(surowe[:, 2], np.log1p(klienci["m_netto_pln"]))


def test_bez_kolumny_kont_technicznych_jest_blad(cechy):
    with pytest.raises(KeyError, match="konto_techniczne"):
        Model().dopasuj(cechy.drop(columns="konto_techniczne"))


def test_porownanie_ocenia_obie_wersje_na_tym_samym_zbiorze(cechy):
    wynik = porownaj(cechy, cechy)

    assert wynik["zbior_oceny"] == 60
    assert wynik["konta_techniczne"] == 2
    assert sum(wynik["wersje"]["v1_rfm_log"]["liczebnosci"]) == 60
    assert sum(wynik["wersje"]["v1_rfm_surowe"]["liczebnosci"]) == 60
    assert [w["k"] for w in wynik["v2"]["lokiec"]] == list(range(2, 11))
    assert wynik["v2"]["sprawdziany"]["19_trwalosc_w_czasie"]["ari"] == pytest.approx(1.0)


def test_tabela_porownania_ma_wiersz_dla_kazdej_wersji(cechy):
    wynik = {"t0": "2026-09-30", **porownaj(cechy, cechy)}
    wynik_v1 = {
        "czlonkowie": 62,
        "silhouette": 0.5,
        "sprawdziany": {"8_stabilnosc": {"liczebnosci_wersji": [50, 10, 2]}},
    }

    tabela = tabela_porownania(wynik, wynik_v1)

    assert tabela.count("| Segmentacja v1 |") == 2
    assert tabela.count("| Segmentacja v2 |") == 1
