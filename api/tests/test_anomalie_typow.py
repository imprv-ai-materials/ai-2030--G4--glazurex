"""Nadużycia v2: macierz cech typu, normalizacja percentylowa, Isolation Forest i autoenkoder (dane syntetyczne)."""

import duckdb
import numpy as np
import pandas as pd
import pytest

from api.ai.fraud_model.anomalie_typow import Macierz, kolumny_surowe, percentyl, priorytety_wersji
from api.ai.fraud_model.base import KOLUMNY_WYNIKU, TYPY_ZDARZEN, ModelNaduzyc
from api.ai.fraud_model.cechy.zapis import KOLUMNY
from api.ai.fraud_model.evals import porownanie
from api.ai.fraud_model.versions.v2_ae import model as v2_ae
from api.ai.fraud_model.versions.v2_hybryda import model as v2_hybryda
from api.ai.fraud_model.versions.v2_if import model as v2_if


def zdarzenia(n_na_typ: int = 300, ziarno: int = 0) -> pd.DataFrame:
    """Syntetyczne wiersze `cechy_zdarzen`: zwykłe zdarzenia, z pustymi cechami tam, gdzie są puste naprawdę."""
    rng = np.random.default_rng(ziarno)
    wiersze = []
    for typ in TYPY_ZDARZEN:
        for i in range(n_na_typ):
            zamowienie, punkty = typ == "zamowienie", typ == "punkty"
            z_urzadzeniem = not punkty or i % 2 == 0
            z_historia = i % 3 != 0
            z_czlonkiem = punkty or i % 4 != 0
            wiersze.append(
                {
                    "id_zdarzenia": f"E{typ[:2]}{i:05d}",
                    "czas_lokalny": pd.Timestamp("2025-01-01") + pd.Timedelta(minutes=37 * i),
                    "typ_zdarzenia": typ,
                    "rodzaj_zdarzenia": rng.choice(["wymiana", "polecenie", "opinia"]) if punkty else typ,
                    "kwota_pln": float(rng.lognormal(5, 0.5)),
                    "metoda_platnosci": rng.choice(["karta", "blik", "przelew"]) if zamowienie else None,
                    "godzina_lokalna": int(rng.integers(8, 22)),
                    "zamowienia_urzadzenia_1h": 0 if z_urzadzeniem else None,
                    "zamowienia_urzadzenia_24h": int(rng.integers(0, 2)) if z_urzadzeniem else None,
                    "konta_urzadzenia_7d": int(not punkty) if z_urzadzeniem else None,
                    "karty_konta_24h": None if punkty else int(rng.integers(0, 2)),
                    "odmowy_urzadzenia_60min": 0 if z_urzadzeniem else None,
                    "wiek_konta_dni": int(rng.integers(30, 2000)),
                    "wczesniejsze_zdarzenia_konta": int(rng.integers(1, 10)) if z_historia else 0,
                    "kwota_do_mediany_konta": float(rng.lognormal(0, 0.3)) if z_historia else None,
                    "nowe_urzadzenie_konta": bool(rng.random() < 0.05) if z_historia and z_urzadzeniem else None,
                    "zmiana_adresu_na_paczkomat": bool(rng.random() < 0.02) if zamowienie and z_historia else None,
                    "zwroty_konta_90d": None if punkty else int(rng.integers(0, 2)),
                    "polecenia_czlonka_bez_weryfikacji": 0 if z_czlonkiem else None,
                    "wymiany_punktow_czlonka_24h": int(rng.random() < 0.05) if z_czlonkiem else None,
                }
            )
    cechy = pd.DataFrame(wiersze).set_index("id_zdarzenia")
    for k in ("nowe_urzadzenie_konta", "zmiana_adresu_na_paczkomat"):
        cechy[k] = cechy[k].astype("boolean")
    return cechy[list(KOLUMNY[1:])]


def dziwne_zamowienie() -> pd.DataFrame:
    """Jedno zamówienie, które odstaje prawie na każdej cesze."""
    wiersz = zdarzenia(1).iloc[[0]].copy()
    wiersz.index = ["EDZIWNE"]
    wiersz[["kwota_pln", "godzina_lokalna", "odmowy_urzadzenia_60min", "karty_konta_24h"]] = [90000.0, 3, 4, 3]
    wiersz[["konta_urzadzenia_7d", "kwota_do_mediany_konta", "zamowienia_urzadzenia_24h"]] = [5, 400.0, 6]
    return wiersz


def test_macierz_odrzuca_kolumny_puste_i_stale_a_puste_dostaja_wspolny_wskaznik():
    surowe = pd.DataFrame(
        {
            "zawsze_pusta": [np.nan] * 4,
            "stala": [7.0] * 4,
            "a": [1.0, np.nan, 3.0, np.nan],
            "b": [5.0, np.nan, 6.0, np.nan],  # pusta zawsze razem z a
            "c": [np.nan, 2.0, 2.0, 1.0],
        }
    )

    m = Macierz.dopasuj(surowe)

    assert m.kolumny == ["a", "b", "c"]
    assert m.wskazniki == {"a_pusta": ["a", "b"], "c_pusta": ["c"]}
    x = m.przeksztalc(pd.DataFrame({"zawsze_pusta": [1.0], "stala": [7.0], "a": [np.nan], "b": [2.0], "c": [3.0]}))
    assert x.tolist() == [[0.0, 2.0, 3.0, 1.0, 0.0]]


def test_kolumny_surowe_godzina_na_tarczy_i_kategorie_jako_zero_jeden():
    s = kolumny_surowe(zdarzenia(5))

    assert np.allclose(s["godzina_sin"] ** 2 + s["godzina_cos"] ** 2, 1)
    zam = s.loc[s.index.str.startswith("Eza")]
    assert (
        zam[[f"metoda_platnosci={m}" for m in ("karta", "blik", "przelew", "raty", "pobranie")]].sum(axis=1) == 1
    ).all()
    assert (s.loc[s.index.str.startswith("Ezw"), "metoda_platnosci=karta"] == 0).all()


def test_percentyl_wzgledem_wynikow_uczacych():
    uczace = np.array([1.0, 2.0, 2.0, 3.0])

    assert percentyl(uczace, np.array([0.5, 2.0, 3.0, 9.0])).tolist() == [0.0, 0.75, 1.0, 1.0]


@pytest.mark.parametrize("modul", [v2_if, v2_ae], ids=["v2_if", "v2_ae"])
def test_wersja_daje_priorytet_0_1_i_dziwne_zamowienie_jest_na_szczycie(modul):
    uczace = zdarzenia()
    model = modul.Model(ziarno=0).dopasuj(uczace)
    nowe = pd.concat([zdarzenia(50, ziarno=1), dziwne_zamowienie()])

    p = model.priorytet(nowe)

    assert isinstance(model, ModelNaduzyc)
    assert p.between(0, 1).all()
    assert p["EDZIWNE"] == p.max()
    for typ in TYPY_ZDARZEN:
        assert len(model.wyniki_uczace[typ]) == 300
    wynik = priorytety_wersji(model, nowe)
    assert tuple(wynik.columns) == KOLUMNY_WYNIKU
    assert not wynik["blokada"].any()


def test_isolation_forest_odtwarza_sie_z_tym_samym_ziarnem():
    uczace = zdarzenia()
    a = v2_if.Model(ziarno=0).dopasuj(uczace).priorytet(uczace)
    b = v2_if.Model(ziarno=0).dopasuj(uczace).priorytet(uczace)

    assert a.equals(b)


def test_zapis_i_wczytanie_daja_ten_sam_priorytet(tmp_path, monkeypatch):
    monkeypatch.setattr(v2_if.Model, "KATALOG", tmp_path)
    uczace = zdarzenia()
    model = v2_if.Model(ziarno=0).dopasuj(uczace)
    opis = model.zapisz()

    wczytany = v2_if.Model.wczytaj()

    assert wczytany.priorytet(uczace).equals(model.priorytet(uczace))
    assert opis["typy"]["zamowienie"]["zdarzenia_uczace"] == 300
    assert (tmp_path / "artefakty.json").exists()
    (tmp_path / "artefakty" / "model.joblib").write_bytes(b"inny plik")
    with pytest.raises(ValueError, match="SHA-256"):
        v2_if.Model.wczytaj()


def test_autoenkoder_wymaga_waskiego_gardla_wezszego_niz_wejscie():
    domyslne_pyod = v2_ae.Model(ziarno=0, warstwy=[64, 32])

    with pytest.raises(ValueError, match="Wąskie gardło"):
        domyslne_pyod.nowy_detektor(liczba_cech=20)
    assert v2_ae.WARSTWY == [8, 4, 2]
    assert v2_ae.Model(ziarno=0).nowy_detektor(liczba_cech=15).hidden_neuron_list == [8, 4, 2]
    # tylko sprawdzian A6 uczy celowo sieć szerszą niż wejście
    assert v2_ae.Model(warstwy=[64, 32], wymagaj_gardla=False).nowy_detektor(liczba_cech=20) is not None


def test_wersje_v2_sa_w_porownaniu_z_nazwami():
    assert {"v0_reguly", "v2_if", "v2_ae", "v2_hybryda"} <= set(porownanie.WERSJE)
    nazwy = [porownanie.modul_wersji(w).NAZWA for w in porownanie.WERSJE]
    assert len(nazwy) == len(set(nazwy))


def test_hybryda_blokuje_tylko_przy_r05_albo_r14():
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE ryzyko_zdarzenia AS SELECT * FROM (VALUES
            ('E1', TIMESTAMP '2026-01-10 10:00:00', 'R05'),
            ('E2', TIMESTAMP '2026-01-10 10:00:00', 'R01;R14'),
            ('E3', TIMESTAMP '2026-01-10 10:00:00', 'R01;R03'),   -- dziś blokada, w hybrydzie nie
            ('E4', TIMESTAMP '2026-01-10 10:00:00', 'R06'),
            ('E5', TIMESTAMP '2026-01-10 10:00:00', NULL),
            ('E6', TIMESTAMP '2025-12-31 22:59:59', 'R05')        -- 23:59:59 czasu lokalnego, poza okresem
        ) t(id_zdarzenia, data_czas_utc, reguly_trafione)
    """)

    b = v2_hybryda.blokady(con, "2026-01-01", "2026-04-01")

    assert b.to_dict() == {"E1": True, "E2": True, "E3": False, "E4": False, "E5": False}
    assert v2_hybryda.REGULY_BLOKUJACE == ("R05", "R14")
