"""POST /score (ryzyko_bc/ocena.py): cechy z Redis jak w SQL, decyzja, trzy powody i tryb awaryjny R05/R14.

Model zastępuje model testowy z tymi samymi cechami wejścia co `v3_lgbm_graf`: pytest ładuje w tej samej sesji
PyTorch (testy v2), a PyTorch i LightGBM nie mogą liczyć w jednym procesie (`ai/fraud_model/__init__.py`), więc
prawdziwy model v4 sprawdzamy w osobnym interpreterze. Redis zastępuje fakeredis.
"""

import asyncio
import importlib
import subprocess
import sys
import textwrap
import time
from datetime import datetime

import fakeredis
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from test_cechy_zdarzen import cechy, con  # noqa: F401  (fikstura miniatury bazy i cechy z SQL)

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf
from api.contexts_boundaries.ryzyko_bc import ocena as oc
from api.contexts_boundaries.ryzyko_bc import powody as pw
from api.contexts_boundaries.ryzyko_bc.decyzja import decyduj_jedno
from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji
from api.contexts_boundaries.ryzyko_bc.strumien.rozruch import rozruch
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import wiadomosci_cech
from api.contexts_boundaries.ryzyko_bc.strumien.zgodnosc import CECHY_POROWNYWANE, rozne

PAR = ParametryDecyzji(
    k_pln=100.0,
    l_pln={"zamowienie": 900.0, "zwrot": 400.0, "punkty": 100.0},
    koszt_przegladu_pln=10.0,
    skutecznosc=0.5,
    kolejka_dziennie=2,
    pojemnosc_dziennie=5,
)


class ModelTestowy:
    """Model z cechami wejścia `v3_lgbm_graf`: stałe p, opcjonalne wkłady cech, opóźnienie albo błąd."""

    LICZBOWE = graf.Model.LICZBOWE
    KATEGORIE = graf.Model.KATEGORIE

    def __init__(self, p: float = 0.0, wplyw: dict | None = None, opoznienie_s: float = 0.0, blad: bool = False):
        self.p, self.wplyw, self.opoznienie_s, self.blad = p, wplyw, opoznienie_s, blad
        self.wejscie: pd.DataFrame | None = None

    def priorytet(self, cechy: pd.DataFrame) -> pd.Series:
        time.sleep(self.opoznienie_s)
        if self.blad:
            raise RuntimeError("model padł")
        self.wejscie = cechy
        return pd.Series(self.p, index=cechy.index)

    def wplyw_cech(self, cechy: pd.DataFrame) -> pd.DataFrame:
        if self.wplyw is None:
            raise NotImplementedError
        wiersz = {k: self.wplyw.get(k, 0.0) for k in cechy.columns}
        return pd.DataFrame([wiersz], index=cechy.index)


def zdarzenie(**pola) -> oc.ZdarzenieDoOceny:
    domyslne = dict(
        id_zdarzenia="E1",
        typ_zdarzenia="zamowienie",
        data_czas_utc=datetime(2026, 4, 1, 10),
        id_zrodla="Z1",
        kwota_pln=500.0,
        id_konta="K1",
        metoda_platnosci="karta",
        id_urzadzenia="D1",
    )
    return oc.ZdarzenieDoOceny(**{**domyslne, **pola})


def ocena_testowa(model=None, r=None, limit_s: float = oc.LIMIT_S) -> oc.Ocena:
    return oc.Ocena(
        r or fakeredis.FakeRedis(decode_responses=True), model=model or ModelTestowy(), par=PAR, limit_s=limit_s
    )


def ocen(o: oc.Ocena, z: oc.ZdarzenieDoOceny) -> dict:
    return asyncio.run(o.ocen_z_limitem(z))


# ----------------------------------------------------------------------------- cechy z Redis jak w SQL


def test_cechy_z_redis_takie_jak_w_sql_dla_zdarzen_z_chwili_stanu(con):  # noqa: F811
    """Stan po rozruchu do 11:00 (czas lokalny): E03 i E04 z tej chwili dostają cechy jak w `cechy_zdarzen`."""
    r = fakeredis.FakeRedis(decode_responses=True)
    rozruch(con, r, "2024-01-10 11:00:00")
    wiadomosci = {
        w["id_zdarzenia"]: w for w in wiadomosci_cech(con, "2024-01-10 11:00:00", "2024-01-10 11:00:01")["zdarzenie"]
    }
    konta = dict(con.execute("SELECT id_zdarzenia, id_konta FROM ryzyko_zdarzenia").fetchall())
    offline = cechy(con)
    model = ModelTestowy()
    o = ocena_testowa(model, r)
    for id_zdarzenia in ("E03", "E04"):
        w = wiadomosci[id_zdarzenia]
        z = oc.ZdarzenieDoOceny(
            **{
                k: w[k]
                for k in (
                    "id_zdarzenia",
                    "typ_zdarzenia",
                    "data_czas_utc",
                    "id_zrodla",
                    "kwota_pln",
                    "id_czlonka",
                    "rodzaj_zdarzenia",
                    "metoda_platnosci",
                    "id_urzadzenia",
                    "id_adresu_dostawy",
                    "typ_adresu_dostawy",
                    "zalozenie_konta",
                )
            },
            id_konta=konta[id_zdarzenia],
        )
        wynik = ocen(o, z)
        assert wynik["zrodlo"] == "model"
        rozne_cechy = [k for k in CECHY_POROWNYWANE if rozne(wynik["cechy"][k], offline[id_zdarzenia][k])]
        assert rozne_cechy == []
        assert wynik["czas_lokalny"] == offline[id_zdarzenia]["czas_lokalny"]
        assert list(model.wejscie.columns) == list(ModelTestowy.LICZBOWE) + list(ModelTestowy.KATEGORIE)


# ----------------------------------------------------------------------------- decyzja i powody


def test_decyzja_jednego_zdarzenia_z_progow_k_l_i_kosztu_przegladu():
    assert decyduj_jedno(0.2, "zamowienie", PAR) == "blokada"  # próg K / (L + K) = 0,1
    assert decyduj_jedno(0.05, "zamowienie", PAR) == "kolejka"  # 0,05 × 900 × 0,5 = 22,5 > 10
    assert decyduj_jedno(0.05, "zamowienie", PAR, kolejka_pelna=True) == "przepusc"
    assert decyduj_jedno(0.01, "zamowienie", PAR) == "przepusc"  # 4,5 < 10
    assert decyduj_jedno(0.4, "punkty", PAR) == "kolejka"  # próg blokady punktów 0,5; 0,4 × 100 × 0,5 = 20 > 10
    assert decyduj_jedno(0.1, "punkty", PAR) == "przepusc"  # 0,1 × 100 × 0,5 = 5 < 10
    with pytest.raises(ValueError):
        decyduj_jedno(1.5, "zamowienie", PAR)


def test_kolejka_przyjmuje_najwyzej_limit_dziennie_potem_przepuszcza():
    o = ocena_testowa(ModelTestowy(p=0.05))
    decyzje = [ocen(o, zdarzenie(id_zdarzenia=f"E{i}"))["decyzja"] for i in range(3)]
    inny_dzien = ocen(o, zdarzenie(id_zdarzenia="E9", data_czas_utc=datetime(2026, 4, 2, 10)))

    assert decyzje == ["kolejka", "kolejka", "przepusc"]
    assert inny_dzien["decyzja"] == "kolejka"


def test_trzy_powody_z_najwiekszym_wkladem_w_strone_decyzji():
    o = ocena_testowa(
        ModelTestowy(
            p=0.2,
            wplyw={
                "konta_urzadzenia_7d": 2.0,
                "kwota_pln": 1.0,
                "wiek_konta_dni": -3.0,
                "godzina_lokalna": 0.5,
                "nowe_urzadzenie_konta": 0.1,
            },
        )
    )
    wynik = ocen(o, zdarzenie())

    assert wynik["decyzja"] == "blokada"
    assert [p["cecha"] for p in wynik["powody_szczegoly"]] == ["konta_urzadzenia_7d", "kwota_pln", "godzina_lokalna"]
    assert wynik["powody"][0] == "1 konto na tym urządzeniu w 7 dni"  # konto samego zamówienia, bez historii
    assert wynik["powody_szczegoly"][0]["kierunek"] == "zwiększa ryzyko"

    przepuszczone = ocen(
        ocena_testowa(ModelTestowy(p=0.0, wplyw={"wiek_konta_dni": -3.0, "kwota_pln": 1.0})), zdarzenie()
    )
    assert przepuszczone["decyzja"] == "przepusc"
    # dwie cechy z wkładem (najpierw obniżająca ryzyko), trzecia z listy zapasowej: konto ma urządzenie
    assert [p["cecha"] for p in przepuszczone["powody_szczegoly"]][:2] == ["wiek_konta_dni", "kwota_pln"]
    assert len(przepuszczone["powody"]) == 3


def test_teksty_powodow_po_polsku():
    assert pw.tekst("konta_urzadzenia_7d", 7) == "7 kont na tym urządzeniu w 7 dni"
    assert pw.tekst("konta_urzadzenia_7d", 2) == "2 konta na tym urządzeniu w 7 dni"
    assert pw.tekst("konta_urzadzenia_7d", 22) == "22 konta na tym urządzeniu w 7 dni"
    assert pw.tekst("konta_urzadzenia_7d", 12) == "12 kont na tym urządzeniu w 7 dni"
    assert pw.tekst("odmowy_urzadzenia_60min", 3).startswith("3 odmowy płatności")
    assert pw.tekst("wiek_konta_dni", 1) == "konto założone 1 dzień temu"
    assert pw.tekst("kwota_do_mediany_konta", 4.2) == "kwota 4,2 razy wyższa niż zwykle na tym koncie"
    assert pw.tekst("kwota_pln", 2299.9) == "kwota 2 299,90 zł"
    assert pw.tekst("zamowienia_urzadzenia_1h", None) == "zdarzenie bez urządzenia"
    assert pw.tekst("zwroty_konta_90d", 0) == "brak zwrotów na koncie w ostatnich 90 dniach"
    assert pw.tekst("wezly_komponentu", 1) == "konto bez powiązań w grafie z ostatnich 30 dni"
    assert set(pw.TEKSTY) >= set(ModelTestowy.LICZBOWE) | set(ModelTestowy.KATEGORIE)


def test_powody_bez_wkladow_modelu():
    o = ocena_testowa(ModelTestowy(p=0.0, wplyw=None))
    assert len(ocen(o, zdarzenie())["powody"]) == 3


# ----------------------------------------------------------------------------- tryb awaryjny


@pytest.mark.parametrize(
    "reguly, decyzja", [(["R05"], "blokada"), (["R02", "R14"], "blokada"), (["R01", "R03"], "kolejka"), ([], "kolejka")]
)
def test_po_100_ms_decyduja_same_reguly_r05_i_r14_a_zdarzenie_idzie_do_kolejki(reguly, decyzja):
    o = ocena_testowa(ModelTestowy(p=0.0, opoznienie_s=0.3))
    start = time.perf_counter()
    wynik = ocen(o, zdarzenie(reguly_trafione=reguly))
    czas = time.perf_counter() - start

    assert czas < 0.2
    assert wynik["zrodlo"] == "reguly_r05_r14" and wynik["do_kolejki"] is True
    assert wynik["decyzja"] == decyzja
    assert len(wynik["powody"]) == 3 and "limit" in wynik["uwagi"]
    assert wynik["czas_ms"] < 110


def test_blad_oceny_tez_daje_tryb_awaryjny():
    wynik = ocen(ocena_testowa(ModelTestowy(blad=True)), zdarzenie(reguly_trafione=["R14"]))
    assert wynik["zrodlo"] == "reguly_r05_r14" and wynik["decyzja"] == "blokada"
    assert "błąd oceny" in wynik["uwagi"]


def test_serwis_bez_modelu_odpowiada_trybem_awaryjnym():
    serwis = oc.Serwis(fabryka=lambda: (_ for _ in ()).throw(RuntimeError("brak Redis")))
    serwis.zbuduj()
    wynik = asyncio.run(serwis.ocen(zdarzenie()))
    assert wynik["zrodlo"] == "reguly_r05_r14" and "brak Redis" in wynik["uwagi"]


# ----------------------------------------------------------------------------- endpoint


@pytest.fixture
def klient(monkeypatch):
    monkeypatch.setenv("INNGEST_DEV", "1")
    monkeypatch.setenv("GLAZUREX_SCORE_ROZGRZEJ", "0")
    import api.main as modul

    modul = importlib.reload(modul)
    serwis = oc.Serwis(fabryka=lambda: ocena_testowa(ModelTestowy(p=0.05, wplyw={"kwota_pln": 1.0})))
    serwis.zbuduj()
    modul.app.dependency_overrides[modul.serwis_oceny] = lambda: serwis
    yield TestClient(modul.app)
    modul.app.dependency_overrides.clear()


def test_endpoint_score_zwraca_decyzje_p_progi_i_trzy_powody(klient):
    odp = klient.post("/score", json=zdarzenie().model_dump(mode="json"))

    assert odp.status_code == 200
    d = odp.json()
    assert d["decyzja"] == "kolejka" and d["zrodlo"] == "model" and d["do_kolejki"] is True
    assert d["p"] == 0.05 and d["progi"] == {"blokada": 0.1, "kolejka": pytest.approx(10 / 450)}
    assert len(d["powody"]) == 3 and d["powody"][0] == "kwota 500,00 zł"
    assert set(d["czasy_ms"]) == {"cechy", "model", "decyzja", "powody"}


def test_endpoint_odrzuca_zle_zdarzenie(klient):
    zle = {**zdarzenie().model_dump(mode="json"), "typ_zdarzenia": "przelew"}
    assert klient.post("/score", json=zle).status_code == 422


# ----------------------------------------------------------------------------- prawdziwy model v4 i import API


def uruchom_osobno(kod: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-c", textwrap.dedent(kod)],
        cwd=KATALOG_GLOWNY,
        env={"PYTHONPATH": str(KATALOG_GLOWNY / "api"), "PATH": "/usr/bin:/bin", "INNGEST_DEV": "1"},
        capture_output=True,
        text=True,
        timeout=600,
    )


def test_import_api_nie_laduje_lightgbm_ani_torch():
    wynik = uruchom_osobno("""
        import sys
        import api.main
        print(sorted(m for m in ("torch", "lightgbm") if m in sys.modules))
    """)
    assert wynik.returncode == 0, wynik.stderr
    assert wynik.stdout.strip() == "[]"


def test_aktywny_model_v4_przez_kontrakt_daje_p_i_wklady_cech():
    artefakty = KATALOG_GLOWNY / "api/api/ai/fraud_model/versions/v4_kalibracja_typow/artefakty/model.joblib"
    if not artefakty.exists():
        pytest.skip("Brak artefaktów v4 (poza gitem): python -m api.ai.fraud_model.versions.v4_kalibracja_typow.model")
    wynik = uruchom_osobno("""
        import asyncio, json
        from datetime import datetime
        import fakeredis
        from api.contexts_boundaries.ryzyko_bc import ocena as oc
        from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji
        par = ParametryDecyzji(521.67, {"zamowienie": 2859.19, "zwrot": 849.24, "punkty": 199.96}, 19.17, 0.92, 95, 100)
        o = oc.Ocena(fakeredis.FakeRedis(decode_responses=True), par=par, limit_s=5)
        z = oc.ZdarzenieDoOceny(id_zdarzenia="E1", typ_zdarzenia="zamowienie", data_czas_utc=datetime(2026, 4, 1, 1),
                                id_zrodla="Z1", kwota_pln=7999.0, id_konta="K1", metoda_platnosci="raty",
                                id_urzadzenia="D1", zalozenie_konta="2026-04-01")
        w = asyncio.run(o.ocen_z_limitem(z))
        print(json.dumps({"wersja": w["wersja_modelu"], "p": w["p"], "zrodlo": w["zrodlo"],
                          "wplywy": [p["wplyw"] for p in w["powody_szczegoly"]], "powody": w["powody"]}))
    """)
    assert wynik.returncode == 0, wynik.stderr
    import json

    w = json.loads(wynik.stdout.strip().splitlines()[-1])
    assert w["wersja"] == "v4_kalibracja_typow" and w["zrodlo"] == "model"
    assert 0 <= w["p"] <= 1
    assert len(w["powody"]) == 3 and all(x is not None for x in w["wplywy"])
