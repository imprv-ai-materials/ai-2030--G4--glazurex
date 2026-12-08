import numpy as np
import pytest

from api.ai.segmentacja.evals import kampanie_wstecz as kw

Z = {"marza_na_zakup_pln": 180.0, "koszt_wypisu_pln": 67.0, "koszt_wysylki_pln": 0.004, "okno_atrybucji_dni": 7}


def _karta(nazwa: str, co: list[str], nie: list[str]) -> dict:
    return {"nazwa": nazwa, "co_wysylac": co, "czego_nie_wysylac": nie}


def test_wartosc_maila_wedlug_wzoru():
    # 1000 maili, 3 zakupy, 1 wypis: (3 × 180 − 67) / 1000 − 0,004
    assert kw.wartosc_maila(3, 1, 1000, Z) == pytest.approx(0.469)


def test_sprawdz_mapowanie_wymaga_cytatu_z_karty():
    zatw = {"karty": [{"segment": 0, "karta": _karta("A", ["Mail z kodem na płytki"], ["Nie dla wykonawców"])}]}
    dobre = {0: {t: (kw.NIE, kw.CO, None) for t in kw.TEMATY}}
    dobre[0]["promocja"] = (kw.TAK, kw.CO, "z kodem")
    dobre[0]["fachowiec"] = (kw.NIE, kw.CZEGO_NIE, "Nie dla wykonawców")

    wiersze = kw.sprawdz_mapowanie(zatw, dobre)

    assert {(w["temat"], w["dopasowany"]) for w in wiersze} >= {("promocja", True), ("fachowiec", False)}
    zle = {0: dict(dobre[0], promocja=(kw.TAK, kw.CO, "rabat 50%"))}
    with pytest.raises(ValueError, match="nie ma w polu"):
        kw.sprawdz_mapowanie(zatw, zle)
    bez_cytatu = {0: dict(dobre[0], remont=(kw.TAK, kw.CO, None))}
    with pytest.raises(ValueError, match="wymaga cytatu"):
        kw.sprawdz_mapowanie(zatw, bez_cytatu)


def test_mapowanie_z_kart_jest_w_zatwierdzonych_kartach():
    zatw = {"karty": [{"segment": s, "karta": None} for s in kw.SEGMENTY_ZATWIERDZONE]}

    assert set(kw.MAPOWANIE) == {k["segment"] for k in zatw["karty"]}
    assert all(set(t) == set(kw.TEMATY) for t in kw.MAPOWANIE.values())


def test_macierz_dopasowania_ogolne_dla_wszystkich_tematyczne_tylko_wedlug_mapy():
    d = kw.macierz_dopasowania(["ogolny", "promocja", "premium"], {9: {"promocja"}, 2: {"premium"}})

    assert d[0].all()
    assert list(np.flatnonzero(d[1])) == [9]
    assert list(np.flatnonzero(d[2])) == [2]
    assert not d[1:, kw.GRUPA_SZUM].any() and not d[1:, kw.GRUPA_BEZ].any()


def test_losowe_mapowanie_zachowuje_liczbe_segmentow_na_temat():
    mapa = kw.tematy_segmentow()
    rng = np.random.default_rng(0)

    for _ in range(20):
        nowa = kw.losowe_mapowanie(rng, mapa)
        for t in kw.TEMATY:
            assert sum(t in v for v in nowa.values()) == sum(t in v for v in mapa.values())
        assert set(nowa) == set(mapa)


def test_efekt_odzyskuje_premie_za_dopasowanie_przy_roznych_poziomach_kampanii_i_grup():
    rng = np.random.default_rng(1)
    k, g = 6, len(kw.GRUPY)
    dop = rng.random((k, g)) < 0.4
    y = rng.normal(size=k)[:, None] + rng.normal(size=g)[None, :] + 0.25 * dop
    maile = rng.integers(100, 1000, size=(k, g)).astype(float)
    kampanie = np.ones(k, bool)
    grupy = np.isin(np.arange(g), [0, 1, 2, 3, 4])

    (b,) = kw.efekt(maile, y, [dop.astype(float)], kampanie, grupy)

    assert b == pytest.approx(0.25)


def test_komorki_sumuja_maile_z_wagami():
    d = {
        "kampania": np.array([0, 0, 1, 1]),
        "grupa": np.array([0, 0, 0, kw.GRUPA_BEZ]),
        "czlonek": np.array([0, 1, 0, 1]),
        **{p: np.array([1, 0, 1, 0]) for p in kw.POLA},
    }
    d["zakupy"] = np.array([2, 0, 1, 0])

    c = kw.komorki(d, 2, wagi=np.array([2.0, 1.0, 1.0, 3.0]))

    assert c["maile"][0, 0] == 3.0 and c["maile"][1, kw.GRUPA_BEZ] == 3.0
    assert c["zakupy"][0, 0] == 4.0
    assert c["maile_z_zakupem"][0, 0] == 2.0


def test_zatwierdzone_karty_biora_tylko_przekazane_marketingowi(monkeypatch):
    monkeypatch.setattr(kw, "SEGMENTY_ZATWIERDZONE", (1,))
    karty = {
        "segmentacja": "v4",
        "t0": "2026-09-30",
        "stan_danych": "eksport",
        "karty": [
            {"segment": 1, "zmiana": "poprawka", "czlonkowie": 10, "karta": _karta("Jeden", [], [])},
            {"segment": 2, "zmiana": "bez zmian", "czlonkowie": 5, "karta": _karta("Dwa", [], [])},
        ],
    }
    wer = {
        "karty": [
            {"segment": 1, "nazwa": "Jeden", "decyzja": "przekazać marketingowi", "powody": [], "podsumowanie": {}},
            {"segment": 2, "nazwa": "Dwa", "decyzja": "nie przekazywać", "powody": ["x"], "podsumowanie": {}},
        ]
    }

    z = kw.zatwierdzone_karty(karty, wer)

    assert [(k["segment"], k["nazwa"], k["wersja_karty"]) for k in z["karty"]] == [(1, "Jeden", "karty_v2 (poprawka)")]
    assert [b["segment"] for b in z["segmenty_bez_karty"]] == [2, -1]
    wer["karty"][1]["decyzja"] = "przekazać marketingowi"
    with pytest.raises(ValueError, match="inne karty"):
        kw.zatwierdzone_karty(karty, wer)
