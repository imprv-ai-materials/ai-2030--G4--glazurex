import numpy as np
import pandas as pd

from api.ai.segmentacja.evals import persony as ps


def test_persona_z_4_warunkami_wymaga_wszystkich_procz_jednego(monkeypatch):
    m = pd.DataFrame({"a": [1, 1, 1, 0], "b": [1, 1, 0, 0], "c": [1, 0, 0, 0], "d": [1, 1, 1, 1]})
    warunki = [(k, lambda m, p, k=k: m[k] == 1) for k in "abcd"]
    monkeypatch.setitem(ps.PERSONY, 99, warunki)
    monkeypatch.setitem(ps.PERSONY, 98, warunki[:3])

    assert ps.pasuje(m, 99, {}).tolist() == [True, True, False, False]  # 3 z 4 wystarczy
    assert ps.pasuje(m, 98, {}).tolist() == [True, False, False, False]  # 3 z 3 wymagane


def test_przypisz_werdykty():
    segment = np.array([0] * 100 + [1] * 100 + [2] * 100)
    segmenty = [0, 1, 2]
    # 60 pasujących w segmencie 0, po 20 w 1 i 2: iloraz 0 = 0,6 / 0,2 = 3, w 0 jest 60% pasujących
    maska = np.zeros(300, bool)
    maska[:60] = maska[100:120] = maska[200:220] = True

    w = ps.przypisz(maska, segment, segmenty)

    assert (w["segment"], w["werdykt"]) == (0, "odpowiada")
    assert w["rozklad_pct"]["0"] == 60.0 and w["pokrycie_pct"]["0"] == 60.0

    maska = np.zeros(300, bool)
    maska[:40] = maska[100:130] = maska[200:230] = True  # iloraz 0 = 0,4 / 0,3 < 1,5
    assert ps.przypisz(maska, segment, segmenty)["werdykt"] == "brak odpowiednika"

    maska = np.zeros(300, bool)
    maska[:50] = True
    assert ps.przypisz(maska, segment, segmenty)["werdykt"] == "persona prawie nie występuje"


def test_jaccard():
    a = np.array([1, 1, 0, 0], bool)
    b = np.array([0, 1, 1, 0], bool)

    assert ps.jaccard(a, b) == 1 / 3
