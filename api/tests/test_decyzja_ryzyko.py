"""Testy Nadużyć v4: decyzja i parametry `ryzyko_bc`, kalibracja w typach, aktywna wersja modelu nadużyć."""

import subprocess
import sys
import textwrap
from datetime import date, datetime

import numpy as np
import pandas as pd
import pytest

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.fraud_model import aktywny
from api.ai.fraud_model.evals import porownanie, zapis_mlflow
from api.ai.fraud_model.evals.c2_decyzja import oczekiwane_w_kolejce
from api.ai.fraud_model.kalibracja import Kalibracja
from api.contexts_boundaries.ryzyko_bc import decyzja as dec
from api.contexts_boundaries.ryzyko_bc.parametry import (
    BrakZalozenia,
    ParametryDecyzji,
    wartosc,
    wczytaj_zalozenia,
)


def parametry(kolejka: int = 2, koszt: float = 10.0) -> ParametryDecyzji:
    return ParametryDecyzji(
        k_pln=100.0,
        l_pln={"zamowienie": 900.0, "zwrot": 400.0, "punkty": 100.0},
        koszt_przegladu_pln=koszt,
        skutecznosc=0.5,
        kolejka_dziennie=kolejka,
        pojemnosc_dziennie=5,
        zrodla={"koszt_przegladu": {"etaty": 1.0, "koszt_etatu_miesiecznie_pln": 1.0}},
    )


D1, D2 = date(2026, 1, 1), date(2026, 1, 2)


def zdarzenia(wiersze) -> pd.DataFrame:
    """wiersze: (id, typ, dzień, godzina, p)."""
    return pd.DataFrame(
        [(i, t, d, datetime(d.year, d.month, d.day, h), p) for i, t, d, h, p in wiersze],
        columns=list(dec.KOLUMNY_WEJSCIA),
    )


# ----------------------------------------------------------------------------- progi i decyzja


def test_progi_blokady_to_k_przez_l_plus_k_a_progi_kolejki_koszt_przez_l_razy_skutecznosc():
    par = parametry()

    assert dec.progi_blokady(par) == pytest.approx({"zamowienie": 0.1, "zwrot": 0.2, "punkty": 0.5})
    assert dec.progi_kolejki(par) == pytest.approx({"zamowienie": 10 / 450, "zwrot": 10 / 200, "punkty": 0.2})


def test_blokada_dopiero_powyzej_progu_typu_i_nie_zajmuje_miejsca_w_kolejce():
    df = dec.decyduj(
        zdarzenia(
            [
                ("a", "zamowienie", D1, 10, 0.1),  # równo progowi: nie blokada
                ("b", "zamowienie", D1, 11, 0.11),  # ponad próg zamówień
                ("c", "punkty", D1, 12, 0.3),  # poniżej progu punktów 0,5
                ("d", "zwrot", D1, 13, 0.25),
            ]
        ),
        parametry(kolejka=2),
    ).set_index("id_zdarzenia")

    assert df.loc["b", "decyzja"] == "blokada" and df.loc["d", "decyzja"] == "blokada"
    assert df.loc["a", "decyzja"] == "kolejka" and df.loc["c", "decyzja"] == "kolejka"


def test_regula_z_2026_12_08_kolejka_po_p_razy_l_z_limitem_dziennym_i_warunkiem_kosztu():
    wiersze = [
        ("z1", "zamowienie", D1, 10, 0.05),  # p × L = 45
        ("p1", "punkty", D1, 10, 0.3),  # p × L = 30
        ("z2", "zamowienie", D1, 11, 0.03),  # p × L = 27
        ("z3", "zamowienie", D1, 12, 0.02),  # p × L = 18 → 18 × 0,5 = 9 < 10: nie opłaca się przegląd
        ("z4", "zamowienie", D2, 9, 0.021),  # p × L = 18,9 → 9,45 < 10
    ]
    df = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2), warunek_kosztu=True).set_index("id_zdarzenia")

    assert list(df.loc[["z1", "p1", "z2", "z3", "z4"], "decyzja"]) == [
        "kolejka",
        "kolejka",
        "przepusc",
        "przepusc",
        "przepusc",
    ]

    samo_p = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2), porzadek="p", warunek_kosztu=True).set_index(
        "id_zdarzenia"
    )
    assert set(samo_p.index[samo_p["decyzja"] == "kolejka"]) == {"p1", "z1"}

    bez_warunku = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2), warunek_kosztu=False).set_index("id_zdarzenia")
    assert bez_warunku.loc["z4", "decyzja"] == "kolejka"
    assert (bez_warunku.groupby("dzien")["decyzja"].apply(lambda d: (d == "kolejka").sum()) <= 2).all()


def test_regula_z_2026_12_08_remis_rozstrzyga_wczesniejszy_czas_i_wartosc_oczekiwana_dzieli_miejsca():
    wiersze = [
        ("x", "zamowienie", D1, 15, 0.05),
        ("y", "zamowienie", D1, 9, 0.05),
        ("z", "zamowienie", D1, 12, 0.05),
    ]
    df = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2), warunek_kosztu=True, remis="czas")

    assert set(df.loc[df["decyzja"] == "kolejka", "id_zdarzenia"]) == {"y", "z"}
    szansa = oczekiwane_w_kolejce(df, parametry(kolejka=2), "p_razy_l", True)
    assert szansa.to_numpy() == pytest.approx([2 / 3] * 3)


def test_od_2026_12_09_kolejka_wypelnia_wszystkie_miejsca_a_warunek_kosztu_tylko_raportuje():
    wiersze = [
        ("z1", "zamowienie", D1, 10, 0.05),  # p × L = 45
        ("z3", "zamowienie", D1, 12, 0.02),  # p × L = 18: przegląd się nie opłaca, ale jest miejsce
        ("z4", "zamowienie", D1, 13, 0.001),  # p × L = 0,9
    ]
    df = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2)).set_index("id_zdarzenia")

    assert list(df.loc[["z1", "z3", "z4"], "decyzja"]) == ["kolejka", "kolejka", "przepusc"]
    assert list(df.loc[["z1", "z3", "z4"], "oplaca_sie_przeglad"]) == [True, False, False]
    assert list(df.loc[["z1", "z3", "z4"], "miejsce_w_rankingu"]) == [1, 2, 3]


def test_od_2026_12_09_remis_rozstrzyga_surowy_wynik_modelu_a_nie_czas():
    wiersze = [
        ("x", "zamowienie", D1, 9, 0.05),  # najwcześniejsze, ale najniższy surowy wynik
        ("y", "zamowienie", D1, 15, 0.05),
        ("z", "zamowienie", D1, 12, 0.05),
    ]
    wejscie = zdarzenia(wiersze).assign(wynik_surowy=[0.10, 0.30, 0.20])
    df = dec.decyduj(wejscie, parametry(kolejka=2))

    assert set(df.loc[df["decyzja"] == "kolejka", "id_zdarzenia"]) == {"y", "z"}
    bez_surowego = dec.decyduj(zdarzenia(wiersze), parametry(kolejka=2))  # bez surowego wyniku: id_zdarzenia
    assert set(bez_surowego.loc[bez_surowego["decyzja"] == "kolejka", "id_zdarzenia"]) == {"x", "y"}


def test_ustawienia_decyzji_z_zalozen_wlascicieli():
    z = wczytaj_zalozenia()
    assert z["decyzja"]["warunek_kosztu"]["wartosc"] == "tylko_raport"
    assert "Robert Malinowski" in z["decyzja"]["warunek_kosztu"]["podal"]
    assert "Joanna Pietrzak" in z["decyzja"]["warunek_kosztu"]["podal"]
    assert z["decyzja"]["remis_na_granicy"]["wartosc"] == "surowy_wynik"
    assert wartosc(z, "decyzja", "eksploracja_dziennie") == 5
    assert wartosc(z, "decyzja", "kolejka_dziennie") + wartosc(z, "decyzja", "eksploracja_dziennie") == wartosc(
        z, "analitycy", "pojemnosc_przegladow_dziennie"
    )


@pytest.mark.parametrize(
    "zmiana, komunikat",
    [
        ({"p": [1.2]}, "prawdopodobieństwem"),
        ({"typ_zdarzenia": ["inne"]}, "Nieznane typy"),
    ],
)
def test_decyzja_odrzuca_zle_wejscie(zmiana, komunikat):
    df = zdarzenia([("a", "zamowienie", D1, 10, 0.1)])
    for k, v in zmiana.items():
        df[k] = v
    with pytest.raises(ValueError, match=komunikat):
        dec.decyduj(df, parametry())


# ----------------------------------------------------------------------------- parametry i założenia


def test_zalozenia_maja_wartosci_od_wlascicieli_z_polecenia():
    z = wczytaj_zalozenia()

    assert wartosc(z, "analitycy", "pojemnosc_przegladow_dziennie") == 100
    assert "Robert Malinowski" in z["analitycy"]["pojemnosc_przegladow_dziennie"]["podal"]
    assert wartosc(z, "analitycy", "skutecznosc_analityka") == 0.92
    assert "Robert Malinowski" in z["analitycy"]["skutecznosc_analityka"]["podal"]
    assert wartosc(z, "koszty", "koszt_etatu_analityka_pln_miesiecznie") == 14000
    assert wartosc(z, "koszty", "obsluga_bok_na_blokade_pln") == 17.5
    for klucz in ("koszt_etatu_analityka_pln_miesiecznie", "obsluga_bok_na_blokade_pln"):
        assert "Joanna Pietrzak" in z["koszty"][klucz]["podal"]
    assert wartosc(z, "decyzja", "kolejka_dziennie") == 95
    # K Joanny Pietrzak zostaje: stoją na nim wiersze Nadużyć v0 i v1.
    assert wartosc(z, "koszty", "koszt_uczciwej_blokady_pln") == 506


def test_brak_wlasciciela_albo_wartosci_to_blad():
    with pytest.raises(BrakZalozenia):
        wartosc({"koszty": {}}, "koszty", "obsluga_bok_na_blokade_pln")
    with pytest.raises(BrakZalozenia, match="właściciela"):
        wartosc({"koszty": {"x": {"wartosc": 1}}}, "koszty", "x")


def test_kolejka_ponad_pojemnosc_albo_brak_l_to_blad():
    with pytest.raises(ValueError, match="pojemności"):
        parametry(kolejka=6)
    with pytest.raises(ValueError, match="L musi"):
        ParametryDecyzji(1.0, {"zamowienie": 1.0}, 1.0, 0.9, 1, 1)


# ----------------------------------------------------------------------------- kalibracja


def test_kalibracja_w_typach_zachowuje_kolejnosc_w_typie_i_daje_p_z_przedzialu():
    rng = np.random.default_rng(0)
    n = 6_000
    typ = rng.choice(["zamowienie", "zwrot", "punkty"], size=n)
    wynik = rng.random(n)
    # Ten sam wynik znaczy w punktach dziesięć razy więcej nadużyć niż w zamówieniach.
    skala = np.where(typ == "punkty", 0.5, np.where(typ == "zwrot", 0.2, 0.05))
    y = (rng.random(n) < skala * wynik).astype(int)

    for wariant in ("platt_w_typach", "izotoniczna_w_typach", "platt_wspolna"):
        kal = Kalibracja(wariant).dopasuj(wynik, y, typ)
        p = kal.p(wynik, typ)
        assert ((p >= 0) & (p <= 1)).all()
        for t in ("zamowienie", "punkty"):
            m = typ == t
            kolejnosc = np.argsort(wynik[m])
            assert (np.diff(p[m][kolejnosc]) >= -1e-12).all()
    platt = Kalibracja("platt_w_typach").dopasuj(wynik, y, typ)
    assert platt.p(np.array([0.5]), np.array(["punkty"]))[0] > platt.p(np.array([0.5]), np.array(["zamowienie"]))[0]
    with pytest.raises(ValueError, match="Brak kalibratora"):
        platt.p(np.array([0.5]), np.array(["inne"]))


# ----------------------------------------------------------------------------- aktywna wersja i rejestry


def test_aktywna_wersja_daje_prawdopodobienstwo_a_wersje_z_przeciekiem_sa_odrzucane():
    assert aktywny.aktywna_wersja() == "v4_kalibracja_typow"
    assert aktywny.daje_prawdopodobienstwo(aktywny.modul_wersji())
    assert aktywny.daje_prawdopodobienstwo(aktywny.modul_wersji("v4_kalibracja_typow"))
    assert not aktywny.daje_prawdopodobienstwo(aktywny.modul_wersji("v0_reguly"))
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="przeciek"):
        aktywny.modul_wersji("v3_lgbm_przeciek_status")
    with pytest.raises(aktywny.BrakAktywnegoModelu):
        aktywny.modul_wersji("../v3_lgbm")


def test_decyzja_nie_uzywa_wersji_bez_prawdopodobienstwa(tmp_path):
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="prawdopodobieństwem"):
        dec.decyzje_okresu(None, "2026-01-01", "2026-01-02", parametry(), wersja="v0_reguly")
    plik = tmp_path / "current.yaml"
    plik.write_text("version: null\n", encoding="utf-8")
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="puste"):
        aktywny.aktywna_wersja(plik)


def test_v4_jest_w_porownaniu_i_w_mlflow():
    assert "v4_kalibracja_typow" in porownanie.WERSJE
    assert "v4_kalibracja_typow" in zapis_mlflow.WERSJE


def test_moduly_v4_nie_laduja_torch_ani_lightgbm_przy_imporcie():
    wynik = subprocess.run(
        [
            sys.executable,
            "-c",
            textwrap.dedent("""
                import sys
                from api.ai.fraud_model.evals import c2_decyzja, c2_kalibracja
                from api.ai.fraud_model.versions.v4_kalibracja_typow import model
                from api.contexts_boundaries.ryzyko_bc import decyzja
                print(sorted(m for m in ("torch", "lightgbm") if m in sys.modules))
            """),
        ],
        cwd=KATALOG_GLOWNY,
        env={"PYTHONPATH": str(KATALOG_GLOWNY / "api"), "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        timeout=300,
    )
    assert wynik.returncode == 0, wynik.stderr
    assert wynik.stdout.strip() == "[]"
