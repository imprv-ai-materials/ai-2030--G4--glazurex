"""Strumień zdarzeń ryzyka (ryzyko_bc/strumien): cechy liczone online zgadzają się z SQL `cechy_zdarzen`.

Miniatura bazy z `test_cechy_zdarzen.py` ma przypadki brzegowe: dwa zdarzenia w tej samej chwili (E03 i E04), włączną
granicę okna, próby z kodem 59, próby za zamówienie złożone po zdarzeniu, polecenia sprzed 46 dni i weryfikację,
konto z kartoteką późniejszą niż pierwsza aktywność. Redis zastępuje fakeredis.
"""

import math
from datetime import datetime

import duckdb
import fakeredis
import pytest
from test_cechy_zdarzen import cechy, con  # noqa: F401  (fikstura miniatury bazy i cechy z SQL)

from api.contexts_boundaries.ryzyko_bc.strumien import graf_w_tle, stan
from api.contexts_boundaries.ryzyko_bc.strumien.konsument import (
    CECHY_ONLINE,
    Przetwarzanie,
    cechy_grafu,
    odczytaj_cechy,
    sprawdz_cechy_modelu,
)
from api.contexts_boundaries.ryzyko_bc.strumien.rozruch import rozruch
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import (
    SLOT_US,
    lokalny_z_utc,
    scal,
    slot,
    us,
    wiadomosci_cech,
)
from api.contexts_boundaries.ryzyko_bc.strumien.zgodnosc import CECHY_POROWNYWANE, rozne

KONIEC_DANYCH = "2100-01-01 00:00:00"


def odtworz(con, poczatek: str, z_rozruchem: bool = True) -> tuple[fakeredis.FakeRedis, dict]:  # noqa: F811
    r = fakeredis.FakeRedis(decode_responses=True)
    if z_rozruchem:
        rozruch(con, r, poczatek)
    wiadomosci = wiadomosci_cech(con, poczatek, KONIEC_DANYCH)
    przetwarzanie = Przetwarzanie(r, graf=False)
    for w in scal(*wiadomosci.values()):
        przetwarzanie.obsluz(w)
    przetwarzanie.zakoncz()
    return r, przetwarzanie.statystyki


def roznice(con, r, poczatek: str) -> dict[str, list[str]]:  # noqa: F811
    offline = cechy(con)
    ids = [i for i, c in offline.items() if c["czas_lokalny"] >= datetime.fromisoformat(poczatek)]
    online = odczytaj_cechy(r, ids)
    wynik = {}
    for i in ids:
        zle = [k for k in CECHY_POROWNYWANE if rozne(online[i][k], offline[i][k])]
        if zle or online[i]["_czas"] != us(offline[i]["czas_lokalny"]):
            wynik[i] = zle or ["czas"]
    return wynik


@pytest.mark.parametrize(
    "poczatek",
    [
        "2024-01-01 00:00:00",  # cały okres w strumieniu
        "2024-01-10 11:00:00",  # początek w chwili E03 i E04; próby PL3, PL4 z rozruchu
        "2024-01-10 11:30:00",  # E06 w chwili początku, próba PL5 sprzed niego
        "2024-01-11 00:00:00",
        "2024-02-21 00:00:00",  # polecenia sprzed 46 dni i weryfikacja z rozruchu
    ],
)
def test_cechy_online_zgadzaja_sie_z_sql_przy_kazdym_poczatku_strumienia(con, poczatek):  # noqa: F811
    r, statystyki = odtworz(con, poczatek)

    assert roznice(con, r, poczatek) == {}
    assert statystyki["rozny_czas_utc"] == 0


def test_bez_rozruchu_porownanie_wykrywa_roznice(con):  # noqa: F811
    """Kontrola negatywna: bez historii sprzed początku strumienia cechy historii konta muszą się nie zgadzać."""
    r, _ = odtworz(con, "2024-01-11 00:00:00", z_rozruchem=False)

    roznica = roznice(con, r, "2024-01-11 00:00:00")
    assert "wczesniejsze_zdarzenia_konta" in roznica["E05"]


def test_zdarzenia_tej_samej_chwili_nie_licza_sie_nawzajem(con):  # noqa: F811
    r, _ = odtworz(con, "2024-01-01 00:00:00")

    c = odczytaj_cechy(r, ["E03", "E04"])
    # E04 (punkty K1, C1) i E03 (zamówienie K2) w tej samej chwili na urządzeniu D1: Z3 nie jest jeszcze w historii
    assert c["E04"]["zamowienia_urzadzenia_1h"] == cechy(con)["E04"]["zamowienia_urzadzenia_1h"]
    assert c["E04"]["odmowy_urzadzenia_60min"] == 0


def test_czas_lokalny_z_utc_jak_w_duckdb_takze_przy_zmianie_czasu():
    duck = duckdb.connect()
    for utc in ("2026-03-29 00:59:59.999999", "2026-03-29 01:00:00", "2026-10-25 00:30:00.5", "2025-12-31 23:10:00"):
        oczekiwany = duck.execute(
            "SELECT timezone('Europe/Warsaw', $u::TIMESTAMP AT TIME ZONE 'UTC')", {"u": utc}
        ).fetchone()[0]
        assert lokalny_z_utc(utc) == us(oczekiwany)


def test_przedzial_15_minut():
    t = us(datetime(2026, 1, 1, 10, 14, 59, 999999))
    assert slot(t) == us(datetime(2026, 1, 1, 10, 0))
    assert slot(t + 1) == us(datetime(2026, 1, 1, 10, 15)) == slot(t) + SLOT_US


def test_konsument_liczy_wszystkie_cechy_aktywnego_modelu():
    potrzebne = sprawdz_cechy_modelu()
    assert set(potrzebne) <= set(CECHY_ONLINE)


def test_porownanie_liczb_z_tolerancja_i_pustych():
    assert not rozne(None, None)
    assert rozne(None, 0)
    assert not rozne(1.0, 1.0 + 1e-13)
    assert rozne(1.0, 1.001)
    assert not rozne(True, True) and rozne(True, False)
    assert not rozne(3, 3.0)
    assert rozne(float("nan"), 1.0) and not math.isnan(0.0)


# ----------------------------------------------------------------------------- graf w tle


def test_graf_w_tle_liczy_komponent_sasiadow_i_wygasza_krawedzie():
    zal = {"K1": 100, "K2": 200, "K3": 300}
    g = graf_w_tle.GrafWTle(zalozenie=zal)
    s = 400 * 86_400
    g.uzycie(s - 10, "K1", "urzadzenie:D1")
    g.uzycie(s - 5, "K2", "urzadzenie:D1")
    g.uzycie(s - 40 * 86_400, "K3", "urzadzenie:D1")  # sprzed 30 dni: wygasa
    g.uzycie(s - 8 * 86_400, "K3", "paczkomat:P1")  # paczkomat żyje 7 dni
    g.etykieta(399, "K2")
    g.polecenie(s - 100, "K1", "K2")
    konta, obiekty, usuniete_k, usuniete_o = g.migawka(s)

    assert konta["K1"] == "3,2,1,200,1,1"  # węzły K1, K2, D1; dwa konta; polecenie K1->K2; najmłodsze K2
    assert konta["K2"] == "3,2,1,200,1,0"
    assert "K3" not in konta and obiekty["urzadzenie:D1"] == "K1,K2"

    # następna migawka: bez zmian nic się nie zapisuje, a etykieta K2 z dnia 399 działa od dnia 400
    konta2, obiekty2, _, _ = g.migawka(s + 900)
    assert konta2 == {} and obiekty2 == {}


def test_cechy_grafu_z_migawki_dopisuja_konto_zdarzenia_do_obiektu():
    r = fakeredis.FakeRedis(decode_responses=True)
    r.set("ryzyko:graf:migawka", 0)
    r.hset("ryzyko:graf:konta", "K1", "3,2,0,19000,1,0")
    r.hset("ryzyko:graf:obiekty", "urzadzenie:D1", "K2")
    zdarzenie = {"czas": us(datetime(2026, 1, 1, 12)), "konto_grafu": "K1", "id_urzadzenia": "D1", "id_karty": "X1"}
    nowe = dict(zdarzenie, konto_grafu="K9", zalozenie_konta_grafu="2026-01-01", id_urzadzenia=None, id_karty=None)

    (c, c_nowe), migawka = cechy_grafu(r, [zdarzenie, nowe])

    assert migawka == 0
    assert c["konta_urzadzenia_30d"] == 2 and c["konta_karty_30d"] == 1
    assert c["wiek_najmlodszego_konta_dni"] == (datetime(2026, 1, 1) - datetime(1970, 1, 1)).days - 19000
    assert c_nowe["wezly_komponentu"] == 1 and c_nowe["wiek_najmlodszego_konta_dni"] == 0
    assert c_nowe["konta_urzadzenia_30d"] is None


def test_stan_zapisuje_puste_cechy_jako_brak_pola():
    r = fakeredis.FakeRedis(decode_responses=True)
    p = r.pipeline()
    stan.zapisz_cechy(p, "E1", {"karty_konta_24h": None, "nowe_urzadzenie_konta": False, "kwota_pln": 0.1})
    p.execute()

    assert r.hgetall("ryzyko:cechy:E1") == {"nowe_urzadzenie_konta": "0", "kwota_pln": "0.1"}
