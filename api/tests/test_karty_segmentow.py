import importlib
import json
from datetime import date, datetime

import duckdb
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from api.adapters.db.polaczenie import SCIEZKA_BAZY, polacz
from api.ai.segmentacja.base import OpisSegmentu
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA
from api.contexts_boundaries.marketing_bc import karty_segmentow as ks
from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as pm

T0 = date(2026, 9, 30)
START = datetime(2026, 10, 5, 8, 0)
PRZED_WYSYLKA = datetime(2026, 10, 1, 2, 5)
PO_WYSYLCE = datetime(2026, 12, 8, 10, 0)
KARTA_S0 = OpisSegmentu(0, "Testowa karta", "Krótki opis.")


def _opisy(wersja: str) -> dict[int, OpisSegmentu]:
    return {0: KARTA_S0}


def _id(i: int) -> str:
    return f"C{i:07d}"


def _zbuduj(tmp_path, przeliczono=PRZED_WYSYLKA, kontrolna_dostaje=False, kampania=True):
    """S0: 400 członków (360 testowa, 40 kontrolna), S1: 50 (bez karty), szum: 10.

    W oknie 24 miesięcy: S0 po jednej transakcji w salonie (100 zł netto, 20 zł marży), S1 po dwie w e-sklepie
    (50 zł, 5 zł), szum po jednej w salonie (300 zł, 30 zł). Kampania K1 z 2026-10-05 do grupy testowej S0; w 14 dni
    kupuje 90 z 360 z grupy testowej i 4 z 40 z kontrolnej, po 30 zł marży; 3 wypisy.
    """
    sciezka = tmp_path / "karty.duckdb"
    con = duckdb.connect(str(sciezka))
    czlonkowie = [(i, 0) for i in range(400)] + [(i, 1) for i in range(400, 450)] + [(i, -1) for i in range(450, 460)]
    con.execute("CREATE TABLE club_czlonkowie (id_czlonka VARCHAR)")
    con.executemany("INSERT INTO club_czlonkowie VALUES (?)", [(_id(i),) for i, _ in czlonkowie] + [(_id(999),)])
    kolumny = ", ".join(f"{c} DOUBLE" for c in CECHY_GRUPOWANIA)
    con.execute(
        f"CREATE TABLE cechy_segmentacji (t0 DATE, id_czlonka VARCHAR, {kolumny}, f_transakcje INTEGER, "
        "sprzedaz_netto_pln DOUBLE, r_dni INTEGER)"
    )
    cechy = pd.DataFrame({"t0": T0, "id_czlonka": [_id(i) for i, _ in czlonkowie]})
    for n, c in enumerate(CECHY_GRUPOWANIA):
        cechy[c] = [((i * (n + 3)) % 17) / 100 for i, _ in czlonkowie]
    cechy["f_transakcje"], cechy["sprzedaz_netto_pln"], cechy["r_dni"] = 2, 300.0, 40
    con.register("c", cechy)
    con.execute("INSERT INTO cechy_segmentacji BY NAME SELECT * FROM c")
    con.execute(pm.TABELA_HISTORII)
    historia = [
        (T0, _id(i), s, "v_test", (pm.KONTROLNA if s == 0 and i >= 360 else pm.TESTOWA), przeliczono)
        for i, s in czlonkowie
    ]
    con.executemany("INSERT INTO segmenty_historia VALUES (?, ?, ?, ?, ?, ?)", historia)
    con.execute(
        "CREATE TABLE sprzedaz_transakcje (id_czlonka VARCHAR, data_czas TIMESTAMP, kanal VARCHAR, "
        "wartosc_netto DOUBLE, marza_pln DOUBLE)"
    )
    w_oknie = datetime(2026, 6, 1, 12)
    transakcje = [(_id(i), w_oknie, "salon", 100.0, 20.0) for i in range(400)]
    transakcje += [(_id(i), w_oknie, "e-sklep", 50.0, 5.0) for i in range(400, 450) for _ in range(2)]
    transakcje += [(_id(i), w_oknie, "salon", 300.0, 30.0) for i in range(450, 460)]
    transakcje += [(_id(i), datetime(2026, 10, 8), "salon", 150.0, 30.0) for i in [*range(90), *range(360, 364)]]
    transakcje += [(_id(450), datetime(2026, 10, 30), "salon", 10.0, 1.0)]  # dane kończą się 2026-10-30
    con.executemany("INSERT INTO sprzedaz_transakcje VALUES (?, ?, ?, ?, ?)", transakcje)
    con.execute("CREATE TABLE mail_kampanie (id_kampanii VARCHAR, temat_kampanii VARCHAR, tytul VARCHAR)")
    con.execute(
        f"CREATE TABLE {ks.TABELA_WYSYLEK} (id_kampanii VARCHAR, id_czlonka VARCHAR, wyslano TIMESTAMP, wypis BOOLEAN)"
    )
    if kampania:
        con.execute("INSERT INTO mail_kampanie VALUES ('K1', 'remont', 'Testowa kampania')")
        odbiorcy = range(400) if kontrolna_dostaje else range(360)
        con.executemany(
            f"INSERT INTO {ks.TABELA_WYSYLEK} VALUES ('K1', ?, ?, ?)", [(_id(i), START, i < 3) for i in odbiorcy]
        )
    con.close()
    return ks.ZrodloKart(baza=sciezka, opisy=_opisy)


def test_miary_kart_wedlug_definicji_z_profili(tmp_path):
    k = ks.karty_segmentow(_zbuduj(tmp_path))

    assert (k["stan_na"], k["czlonkowie_club"], k["kupujacy_w_oknie"], k["szum"]) == ("2026-09-30", 461, 460, 10)
    assert [s["kod"] for s in k["segmenty"]] == ["S0", "S1"]  # zatwierdzone najpierw, szumu nie ma wśród kart
    s0, s1 = k["segmenty"]
    assert (s0["nazwa"], s0["opis"], s0["karta_zatwierdzona"], s1["nazwa"], s1["karta_zatwierdzona"]) == (
        "Testowa karta",
        "Krótki opis.",
        True,
        None,
        False,
    )
    assert (s0["czlonkowie"], s0["aov_netto"], s0["marza_pct"], s0["marza_na_czlonka"], s0["online_pct"]) == (
        400,
        100.0,
        20.0,
        20.0,
        0.0,
    )
    assert (s1["aov_netto"], s1["marza_pct"], s1["online_pct"]) == (50.0, 10.0, 100.0)
    sr = k["srednio_w_club"]
    assert sr["aov_netto"] == pytest.approx(48000 / 510) and sr["marza_pct"] == pytest.approx(100 * 8800 / 48000)
    assert sr["online_pct"] == pytest.approx(100 * 5000 / 48000)
    assert s0["lista"] == {
        "czlonkowie": 400,
        "testowa": 360,
        "kontrolna": 40,
        "gotowa": True,
        "adres": "/segmenty/S0/lista.csv",
    }
    assert len(s0["przykladowi_klienci"]) == 3 and len(s1["przykladowi_klienci"]) == 3


def test_wynik_kampanii_grupa_z_mailem_wobec_kontrolnej(tmp_path):
    w = ks.karty_segmentow(_zbuduj(tmp_path))["segmenty"][0]["ostatnia_kampania"]

    assert w["status"] == "wynik" and w["kampania"]["id_kampanii"] == "K1" and w["okno_dni"] == 14
    assert w["z_mailem"] == {
        "czlonkowie": 360,
        "kupujacy": 90,
        "kupujacy_pct": 25.0,
        "marza_na_czlonka": 7.5,
        "maile": 360,
    }
    assert w["kontrolna"] == {"czlonkowie": 40, "kupujacy": 4, "kupujacy_pct": 10.0, "marza_na_czlonka": 3.0}
    # wariancje: z mailem 60750/359, kontrolna 3240/39; błąd sqrt(169,22/360 + 83,08/40) = 1,596
    assert w["roznica_marzy_na_czlonka"]["wartosc"] == pytest.approx(4.5)
    assert w["roznica_marzy_na_czlonka"]["ci95"] == pytest.approx([1.372, 7.628], abs=0.001)
    assert w["roznica_kupujacych_pkt"]["wartosc"] == pytest.approx(15.0)
    assert w["wypisy_na_1000_maili"] == pytest.approx(1000 * 3 / 360)
    assert w["werdykt"] == "wzrost"


def test_segment_bez_kampanii_ma_wlasny_powod(tmp_path):
    w = ks.karty_segmentow(_zbuduj(tmp_path))["segmenty"][1]["ostatnia_kampania"]

    assert (w["status"], w["kod_powodu"]) == ("brak_wyniku", "segment_bez_kampanii")
    assert "nie trafiła do grupy testowej tego segmentu" in w["powod"]


@pytest.mark.parametrize(
    "ustawienia, kod",
    [
        ({"przeliczono": PO_WYSYLCE}, "lista_po_wysylce"),  # „… powstała 8 grudnia 2026, czyli po wysyłce …”
        ({"kontrolna_dostaje": True}, "kontrolna_dostala_mail"),
        ({"kampania": False}, "brak_kampanii"),
    ],
)
def test_wynik_kampanii_tylko_gdy_grupa_kontrolna_byla_wylaczona(tmp_path, ustawienia, kod):
    w = ks.karty_segmentow(_zbuduj(tmp_path, **ustawienia))["segmenty"][0]["ostatnia_kampania"]

    assert (w["status"], w["kod_powodu"]) == ("brak_wyniku", kod)
    assert w["powod"] and "z_mailem" not in w
    if kod == "lista_po_wysylce":
        assert "na 30 września 2026 powstała 8 grudnia 2026" in w["powod"] and "(5 października 2026)" in w["powod"]


def test_porownanie_grup_bez_roznicy(tmp_path):
    grupy = pd.DataFrame(
        {
            "grupa": [pm.TESTOWA] * 100 + [pm.KONTROLNA] * 100,
            "dostal": [True] * 100 + [False] * 100,
            "wypis": [False] * 200,
            "zakupy": [1, 0] * 100,
            "marza": [10.0, 0.0] * 100,
        }
    )

    w = ks.porownaj_grupy(grupy)

    assert w["werdykt"] == "brak_pewnej_roznicy" and w["roznica_marzy_na_czlonka"]["wartosc"] == 0.0
    assert w["wypisy_na_1000_maili"] == 0.0


def test_przykladowi_klienci_najblizej_mediany_segmentu():
    ids = [f"C{i:07d}" for i in range(7)]
    cechy = pd.DataFrame({c: [0.1] * 7 for c in CECHY_GRUPOWANIA}, index=ids)
    cechy["udzial_akcesoria"] = [0.5, 0.0, 0.1, 0.2, 0.3, 0.4, 0.9]  # mediana S0 (C0..C4): 0,2 -> C3, potem C2/C4
    cechy["f_transakcje"], cechy["sprzedaz_netto_pln"], cechy["r_dni"] = 4, 400.0, 10
    segment = pd.Series([0, 0, 0, 0, 0, 1, 1], index=ids)

    p = ks.przykladowi_klienci(cechy, segment, 3)

    assert [k["id_czlonka"] for k in p[0]] == ["C0000003", "C0000002", "C0000004"]
    assert p[0][0]["sredni_koszyk"] == 100.0 and p[0][0]["zakupy"] == 4
    assert p[0][0]["glowna_kategoria"] == "meble"  # 1 - (5 × 0,1 + 0,2) = 0,3 > 0,2 akcesoriów


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setenv("INNGEST_DEV", "1")
    import api.main as modul

    modul = importlib.reload(modul)
    yield modul
    modul.app.dependency_overrides.clear()


def _klient(api, zrodlo) -> TestClient:
    api.app.dependency_overrides[api.zrodlo_kart] = lambda: zrodlo
    return TestClient(api.app)


def test_endpoint_kart_i_lista_csv_do_mailo(api, tmp_path):
    klient = _klient(api, _zbuduj(tmp_path))

    karty = klient.get("/segmenty")
    lista = klient.get("/segmenty/S0/lista.csv")

    assert karty.status_code == 200 and karty.json()["segmenty"][0]["ostatnia_kampania"]["werdykt"] == "wzrost"
    assert lista.status_code == 200 and lista.headers["content-type"] == "text/csv; charset=utf-8"
    assert lista.headers["content-disposition"] == 'attachment; filename="mailo_S0_2026-09-30.csv"'
    wiersze = lista.text.splitlines()
    assert wiersze[0] == "id_czlonka,segment,grupa" and len(wiersze) == 401
    assert wiersze[1] == "C0000000,S0,testowa" and wiersze[-1] == "C0000399,S0,kontrolna"
    assert klient.get("/segmenty/S7/lista.csv").status_code == 404
    assert klient.get("/segmenty/szum/lista.csv").status_code == 422


def test_endpoint_kart_bez_przeliczenia_503(api, tmp_path):
    pusta = tmp_path / "pusta.duckdb"
    duckdb.connect(str(pusta)).close()

    odp = _klient(api, ks.ZrodloKart(baza=pusta, opisy=_opisy)).get("/segmenty")

    assert odp.status_code == 503 and "nie zostały jeszcze przeliczone" in odp.json()["detail"]


def _jest_przeliczenie_na_2026_09_30() -> bool:
    if not SCIEZKA_BAZY.exists():
        return False
    try:
        con = polacz()
    except duckdb.Error:
        return False
    try:
        tabele = {t[0] for t in con.execute("SHOW TABLES").fetchall()}
        return "segmenty_historia" in tabele and bool(
            con.execute("SELECT count(*) FROM segmenty_historia WHERE t0 = DATE '2026-09-30'").fetchone()[0]
        )
    finally:
        con.close()


@pytest.mark.skipif(not _jest_przeliczenie_na_2026_09_30(), reason="brak lokalnej bazy z przeliczeniem na 2026-09-30")
def test_na_prawdziwej_bazie_miary_jak_w_profilach_i_typowi_klienci():
    """Sprawdziany ekranu na danych z 2026-09-30, zapisane przed uruchomieniem.

    1. Miary kart zgadzają się z docs/c1_profile.md (evals/wyniki_profile.json). Obala: różnica AOV albo marży na
       członka > 0,01 zł, marży % albo udziału online > 0,01 punktu procentowego.
    2. Przykładowi klienci są typowi: co najmniej 6 z 12 cech w przedziale międzykwartylowym segmentu (jak sprawdzian 3
       w docs/c1_profile.md). Obala: którykolwiek przykład.
    3. Dopisany po pierwszej wersji przykładów, w której wypadali klienci kupujący głównie meble: główna kategoria
       przykładu jest jedną z dwóch najczęstszych głównych kategorii w segmencie. Obala: którykolwiek przykład.
    """
    k = ks.karty_segmentow()
    if k["stan_na"] != "2026-09-30":
        pytest.skip("ostatnie przeliczenie nie jest na 2026-09-30")
    profil = json.loads((ks.Path(ks.__file__).parents[2] / "ai/segmentacja/evals/wyniki_profile.json").read_text())
    for s in k["segmenty"]:
        p = profil["segmenty"][str(s["numer"])]["miary"]
        assert s["czlonkowie"] == p["czlonkowie"]
        assert (
            abs(s["aov_netto"] - p["aov_netto"]) <= 0.01 and abs(s["marza_na_czlonka"] - p["marza_na_czlonka"]) <= 0.01
        )
        assert abs(s["marza_pct"] - p["marza_pct"]) <= 0.01 and abs(s["online_pct"] - p["online_pct"]) <= 0.01

    con = polacz()
    try:
        cechy = (
            con.execute(
                "SELECT c.*, h.segment FROM cechy_segmentacji c JOIN segmenty_historia h USING (id_czlonka, t0) "
                "WHERE t0 = DATE '2026-09-30'"
            )
            .df()
            .set_index("id_czlonka")
        )
    finally:
        con.close()
    kol = list(CECHY_GRUPOWANIA)
    udzialy = cechy[list(ks.KATEGORIE)].rename(columns=ks.KATEGORIE).assign(meble=ks.udzial_mebli(cechy))
    glowna = udzialy.idxmax(axis=1)
    for s in k["segmenty"]:
        w_segmencie = cechy["segment"] == s["numer"]
        p25, p75 = cechy.loc[w_segmencie, kol].quantile(0.25), cechy.loc[w_segmencie, kol].quantile(0.75)
        dwie = list(glowna[w_segmencie].value_counts().index[:2])
        for przyklad in s["przykladowi_klienci"]:
            x = cechy.loc[przyklad["id_czlonka"], kol]
            assert int(((x >= p25) & (x <= p75)).sum()) >= 6, (s["kod"], przyklad)
            assert przyklad["glowna_kategoria"] in dwie, (s["kod"], przyklad, dwie)
