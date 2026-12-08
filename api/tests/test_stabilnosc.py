import numpy as np

from api.ai.segmentacja.evals.stabilnosc import dopasuj_numery, porownaj, tabela_przeplywow


def test_wegierski_odwraca_zamiane_numerow():
    przed = np.array([0, 0, 0, 1, 1, 2, 2, 2, 2])
    po = np.array([5, 5, 5, 7, 7, 3, 3, 3, 3])

    assert dopasuj_numery(przed, po) == {5: 0, 7: 1, 3: 2}


def test_szum_nie_bierze_udzialu_w_dopasowaniu_a_para_bez_wspolnych_czlonkow_odpada():
    przed = np.array([0, 0, 1, 1, -1, -1])
    po = np.array([-1, -1, 4, 4, 9, 9])  # klaster 9 ma wspólnych członków tylko z szumem

    assert dopasuj_numery(przed, po) == {4: 1}


def test_porownaj_liczy_zostajacych_wsrod_czlonkow_z_segmentem():
    przed = np.array([0, 0, 0, 0, 1, 1, 1, 1, -1, -1])
    po = np.array([2, 2, 2, -1, 3, 3, 3, 2, -1, 3])
    kupil = np.array([True, False] * 5)

    d = porownaj(przed, po, kupil)

    assert d["dopasowanie"] == {"2": 0, "3": 1}
    assert d["z_segmentem_w_sierpniu"] == 8
    assert d["zostali"] == 6
    assert d["zostali_pct"] == 75.0
    assert d["z_segmentu_do_szumu"] == 1
    assert d["zostali_wliczajac_szum_pct"] == 70.0  # 6 zostających i jeden szum -> szum z 10
    assert d["dopasowanie_to_tozsamosc"] is False
    assert d["kupili_we_wrzesniu"]["z_segmentem"] + d["nie_kupili_we_wrzesniu"]["z_segmentem"] == 8
    assert d["przeplywy"]["wiersze"] == [0, 1, -1]
    assert d["przeplywy"]["liczby"] == [[3, 0, 1], [1, 3, 0], [0, 1, 1]]


def test_nowy_klaster_wrzesnia_ma_osobna_kolumne():
    przed = np.array([0, 0, 0, 1, 1, 1])
    po = np.array([5, 5, 6, 7, 7, 7])

    d = porownaj(przed, po, np.zeros(6, dtype=bool))

    assert d["nowe_klastry_wrzesnia"] == [6]
    assert "nowy (wrz. S6)" in tabela_przeplywow(d)
    assert d["zostali_pct"] == 5 / 6 * 100


def test_przypadkowe_przemieszanie_daje_mniej_zostajacych():
    rng = np.random.default_rng(0)
    przed = rng.integers(0, 5, 5_000)
    po = np.where(rng.random(5_000) < 0.95, przed + 10, rng.integers(10, 15, 5_000))

    d = porownaj(przed, po, np.zeros(5_000, dtype=bool))

    assert d["zostali_pct"] > 95
    assert max(d["permutacje"]) < 30


def test_tabela_bez_szumu_nie_ma_wiersza_ani_kolumny_szumu():
    przed = np.array([0, 0, 1, 1])
    po = np.array([1, 1, 0, 1])

    tabela = tabela_przeplywow(porownaj(przed, po, np.zeros(4, dtype=bool)))

    assert "szum" not in tabela
    assert "| S0 | 2 | 0 | 2 | 100,0 |" in tabela
