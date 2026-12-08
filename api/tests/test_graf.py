"""Testy grafu powiązań (`ai/fraud_model/graf/budowa.py`) na małych scenariuszach ułożonych ręcznie."""

import pandas as pd
import pytest

from api.ai.fraud_model.graf.budowa import GrafPowiazan, policz_cechy, przygotuj, rodzaj_wezla


def scenariusz(zdarzenia, uzycia=(), polecenia=(), konta=None) -> pd.DataFrame:
    """zdarzenia: (id, czas, konto, urządzenie, karta); użycia urządzenia i karty zdarzenia dopisujemy same.

    uzycia: dodatkowe (czas, konto, obiekt z przedrostkiem, id zdarzenia albo None).
    polecenia: (id zdarzenia polecenia, polecający, polecany).
    konta: konto -> (dzień założenia, dzień pierwszej etykiety albo None); brak = założone 2025-01-01, bez etykiety.
    """
    z = pd.DataFrame(zdarzenia, columns=["id_zdarzenia", "czas", "konto", "id_urzadzenia", "id_karty"])
    z["czas"] = pd.to_datetime(z["czas"])
    z = z.sort_values(["czas", "id_zdarzenia"]).reset_index(drop=True)
    z["poz"] = range(len(z))
    poz = dict(zip(z["id_zdarzenia"], z["poz"]))
    wiersze = []
    for _, w in z.iterrows():
        if isinstance(w["id_urzadzenia"], str):
            wiersze.append((w["czas"], w["konto"], "urzadzenie:" + w["id_urzadzenia"], w["poz"]))
        if isinstance(w["id_karty"], str):
            wiersze.append((w["czas"] - pd.Timedelta(seconds=48), w["konto"], "karta:" + w["id_karty"], None))
    for czas, konto, obiekt, zdarzenie in uzycia:
        wiersze.append((pd.Timestamp(czas), konto, obiekt, poz.get(zdarzenie)))
    u = pd.DataFrame(wiersze, columns=["czas", "konto", "obiekt", "poz"])
    u["rodzaj_obiektu"] = [rodzaj_wezla(o) for o in u["obiekt"]]
    p = pd.DataFrame(
        [(z.loc[poz[i], "czas"], poz[i], a, b) for i, a, b in polecenia],
        columns=["czas", "poz", "polecajacy", "polecany"],
    )
    wszystkie = set(z["konto"]) | set(u["konto"]) | set(p["polecany"])
    konta = {k: (konta or {}).get(k, ("2025-01-01", None)) for k in wszystkie}
    k = pd.DataFrame([(n, z_, e) for n, (z_, e) in konta.items()], columns=["konto", "zalozenie", "pierwsza_etykieta"])
    k["zalozenie"] = pd.to_datetime(k["zalozenie"])
    k["pierwsza_etykieta"] = pd.to_datetime(k["pierwsza_etykieta"])
    return policz_cechy(przygotuj(z, u, p, k)).set_index("id_zdarzenia")


def test_urzadzenie_laczy_konta_tylko_w_oknie_30_dni():
    c = scenariusz(
        [
            ("E1", "2026-01-01 10:00", "K1", "D1", None),
            ("E2", "2026-01-20 10:00", "K2", "D1", None),
            ("E3", "2026-02-15 10:00", "K3", "D1", None),  # E1 sprzed 45 dni wypada, E2 sprzed 26 dni zostaje
        ]
    )
    assert c.loc["E1", "konta_urzadzenia_30d"] == 1
    assert c.loc["E2", "konta_urzadzenia_30d"] == 2
    assert c.loc["E3", "konta_urzadzenia_30d"] == 2
    assert (c.loc["E2", "konta_komponentu"], c.loc["E2", "wezly_komponentu"], c.loc["E2", "sasiedzi_30d"]) == (2, 3, 1)
    assert pd.isna(c.loc["E1", "konta_karty_30d"])


def test_paczkomat_laczy_tylko_przez_7_dni():
    c = scenariusz(
        [("E1", "2026-01-05 12:00", "K5", None, None), ("E2", "2026-01-15 12:00", "K6", None, None)],
        uzycia=[
            ("2026-01-01 12:00", "K4", "paczkomat:A1", None),
            ("2026-01-05 12:00", "K5", "paczkomat:A1", "E1"),
            ("2026-01-15 12:00", "K6", "paczkomat:A1", "E2"),
            ("2026-01-01 12:00", "K4", "adres:A2", None),
            ("2026-01-14 12:00", "K6", "adres:A2", None),
        ],
    )
    assert c.loc["E1", "konta_komponentu"] == 2  # K4 użył paczkomatu 4 dni wcześniej
    # K5 użył paczkomatu 10 dni wcześniej, więc łączy już tylko zwykły adres A2 (14 dni) z K4
    assert c.loc["E2", "konta_komponentu"] == 2
    assert c.loc["E2", "sasiedzi_30d"] == 1


def test_etykieta_sasiada_liczy_sie_tylko_sprzed_dnia_zdarzenia():
    zdarzenia = [("E1", "2026-01-10 10:00", "K1", "D1", None), ("E2", "2026-01-20 10:00", "K2", "D1", None)]
    przed = scenariusz(zdarzenia, konta={"K1": ("2025-01-01", "2026-01-19")})
    tego_dnia = scenariusz(zdarzenia, konta={"K1": ("2025-01-01", "2026-01-20")})
    assert przed.loc["E2", "sasiedzi_z_etykieta"] == 1
    assert tego_dnia.loc["E2", "sasiedzi_z_etykieta"] == 0


def test_karta_wiek_najmlodszego_i_polecenia_w_komponencie():
    c = scenariusz(
        [
            ("E1", "2026-01-10 10:00", "K1", "D1", "KA1"),
            ("E2", "2026-01-12 10:00", "K2", "D2", "KA1"),
            ("E3", "2026-01-13 10:00", "K2", "D2", None),  # polecenie K2 → K1 (wspólna karta) i K2 → K9 (poza grafem)
        ],
        polecenia=[("E3", "K2", "K1"), ("E3", "K2", "K9")],
        konta={"K2": ("2026-01-01", None)},
    )
    assert c.loc["E2", "konta_karty_30d"] == 2
    assert c.loc["E2", "wiek_najmlodszego_konta_dni"] == 11
    assert c.loc["E2", "polecenia_w_komponencie"] == 0  # polecenie jest później niż E2
    assert c.loc["E3", "polecenia_w_komponencie"] == 1


def test_zdarzenie_z_ta_sama_chwila_widzi_tylko_wczesniejsze_w_kolejnosci():
    c = scenariusz([("E1", "2026-01-10 10:00", "K1", "D1", None), ("E2", "2026-01-10 10:00", "K2", "D1", None)])
    assert c.loc["E1", "konta_urzadzenia_30d"] == 1
    assert c.loc["E2", "konta_urzadzenia_30d"] == 2


def test_konto_bez_krawedzi_to_komponent_z_jednym_kontem():
    c = scenariusz([("E1", "2026-01-10 10:00", "C1", None, None)], konta={"C1": ("2025-12-31", None)})
    assert tuple(c.loc["E1", ["konta_komponentu", "wezly_komponentu", "sasiedzi_30d"]]) == (1, 1, 0)
    assert c.loc["E1", "wiek_najmlodszego_konta_dni"] == 10


def test_wygasanie_usuwa_krawedz_i_osierocone_wezly_a_nowsze_uzycie_ja_przedluza():
    g = GrafPowiazan(["konto", "urzadzenie", "konto"], okno_dni=1)
    g.dodaj(0, 0, 1)
    g.dodaj(0, 2, 1)
    g.dodaj(50_000, 0, 1)  # konto 0 użyło urządzenia ponownie po ok. 14 h
    g.wygas(86_400 + 10)
    assert set(g.g.nodes) == {0, 1}
    g.wygas(50_000 + 86_400 + 1)
    assert g.g.number_of_nodes() == 0


@pytest.mark.parametrize(
    "nazwa, rodzaj",
    [("K000001", "konto"), ("C000001", "konto"), ("karta:00ab", "karta"), ("paczkomat:A1", "paczkomat")],
)
def test_rodzaj_wezla_z_przedrostka(nazwa, rodzaj):
    assert rodzaj_wezla(nazwa) == rodzaj
