import importlib
import json
from datetime import date, datetime

import duckdb
import pytest
from fastapi.testclient import TestClient

from api.ai.segmentacja import aktywny
from api.ai.segmentacja.base import OpisSegmentu, krotki_opis
from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as pm
from api.contexts_boundaries.marketing_bc import segment_czlonka as sc

SIERPIEN, WRZESIEN = date(2026, 8, 31), date(2026, 9, 30)
PRZELICZONO = datetime(2026, 10, 1, 2, 5)
KARTA_S9 = OpisSegmentu(9, "Promocyjne e-koszyki", "Ta grupa kupuje głównie w e-sklepie.")


def _opisy(wersja: str) -> dict[int, OpisSegmentu]:
    return {9: KARTA_S9} if wersja == "v2_hdbscan" else {}


@pytest.fixture
def baza(tmp_path):
    sciezka = tmp_path / "test.duckdb"
    con = duckdb.connect(str(sciezka))
    con.execute("CREATE TABLE club_czlonkowie (id_czlonka VARCHAR, status VARCHAR)")
    con.executemany(
        "INSERT INTO club_czlonkowie VALUES (?, ?)",
        [
            ("C0000001", "aktywny"),  # S9, karta zatwierdzona
            ("C0000002", "aktywny"),  # szum
            ("C0000003", "aktywny"),  # segment tylko w sierpniu, we wrześniu bez zakupów w oknie
            ("C0000004", "zablokowany"),  # S7, bez zatwierdzonej karty
            ("C0000005", "aktywny"),  # konto techniczne
            ("C0000006", "aktywny"),  # nigdy nie miał cech
        ],
    )
    con.execute("CREATE TABLE konta_techniczne (id_czlonka VARCHAR)")
    con.execute("INSERT INTO konta_techniczne VALUES ('C0000005')")
    con.execute(pm.TABELA_HISTORII)
    con.executemany(
        "INSERT INTO segmenty_historia VALUES (?, ?, ?, 'v2_hdbscan', 'testowa', ?)",
        [
            (SIERPIEN, "C0000001", 9, datetime(2026, 9, 1, 2, 4)),
            (SIERPIEN, "C0000003", 4, datetime(2026, 9, 1, 2, 4)),
            (WRZESIEN, "C0000001", 9, PRZELICZONO),
            (WRZESIEN, "C0000002", -1, PRZELICZONO),
            (WRZESIEN, "C0000004", 7, PRZELICZONO),
        ],
    )
    con.close()
    return sciezka


@pytest.fixture
def api(monkeypatch):
    # main.py udostępnia też funkcje Inngest; bez INNGEST_DEV SDK żąda klucza podpisu (jak poza devcontainerem).
    monkeypatch.setenv("INNGEST_DEV", "1")
    import api.main as modul

    modul = importlib.reload(modul)
    yield modul
    modul.app.dependency_overrides.clear()


def _klient(api, baza) -> TestClient:
    api.app.dependency_overrides[api.zrodlo_segmentow] = lambda: sc.ZrodloSegmentow(baza=baza, opisy=_opisy)
    return TestClient(api.app)


def test_czlonek_z_segmentem_dostaje_nazwe_opis_i_date_z_ostatniego_przeliczenia(api, baza):
    odp = _klient(api, baza).get("/segment/C0000001")

    assert odp.status_code == 200
    d = odp.json()
    assert (d["status"], d["segment"], d["nazwa"], d["opis"]) == ("przypisany", "S9", KARTA_S9.nazwa, KARTA_S9.opis)
    assert d["karta_zatwierdzona"] is True
    assert (d["stan_na"], d["data_przypisania"], d["wersja_modelu"]) == (
        "2026-09-30",
        "2026-10-01T02:05:00",
        "v2_hdbscan",
    )
    assert d["komunikat"] == "Segment S9 „Promocyjne e-koszyki” według przeliczenia na 2026-09-30."


def test_szum_to_jasny_komunikat_bez_segmentu(api, baza):
    d = _klient(api, baza).get("/segment/C0000002").json()

    assert (d["status"], d["segment"], d["nazwa"], d["opis"]) == ("szum", None, None, None)
    assert d["komunikat"] == (
        "Członek nie ma segmentu: w przeliczeniu na 2026-09-30 jego zakupy nie pasują do żadnej grupy (szum)."
    )
    assert d["data_przypisania"] == "2026-10-01T02:05:00"


@pytest.mark.parametrize("id_czlonka", ["C0000003", "C0000006"])
def test_nieaktywny_bez_zakupow_w_24_miesiacach_nie_dostaje_starego_segmentu(api, baza, id_czlonka):
    odp = _klient(api, baza).get(f"/segment/{id_czlonka}")

    assert odp.status_code == 200
    d = odp.json()
    assert (d["status"], d["segment"], d["stan_na"], d["data_przypisania"]) == ("nieaktywny", None, "2026-09-30", None)
    assert "24 miesiącach" in d["komunikat"]


def test_konto_techniczne(api, baza):
    d = _klient(api, baza).get("/segment/C0000005").json()

    assert (d["status"], d["segment"]) == ("konto_techniczne", None)
    assert "kasa salonu" in d["komunikat"]


def test_segment_bez_zatwierdzonej_karty_i_konto_zablokowane(api, baza):
    d = _klient(api, baza).get("/segment/C0000004").json()

    assert (d["status"], d["segment"], d["nazwa"], d["opis"], d["karta_zatwierdzona"]) == (
        "przypisany",
        "S7",
        None,
        None,
        False,
    )
    assert "nie ma zatwierdzonej karty" in d["komunikat"]
    assert d["status_w_club"] == "zablokowany" and "zablokowany" in d["komunikat"]


def test_nieznany_numer_to_404_z_komunikatem(api, baza):
    odp = _klient(api, baza).get("/segment/C9999999")

    assert odp.status_code == 404
    assert odp.json() == {"detail": "Nie ma członka Glazurex Club o numerze C9999999."}


@pytest.mark.parametrize("zly", ["X0000001", "C123", "c0000001"])
def test_zly_format_numeru_to_422(api, baza, zly):
    assert _klient(api, baza).get(f"/segment/{zly}").status_code == 422


def test_bez_przeliczenia_503_z_komunikatem(api, tmp_path):
    pusta = tmp_path / "pusta.duckdb"
    duckdb.connect(str(pusta)).close()

    odp = _klient(api, pusta).get("/segment/C0000001")

    assert odp.status_code == 503
    assert "nie zostały jeszcze przeliczone" in odp.json()["detail"]


def test_brak_bazy_503(api, tmp_path):
    odp = _klient(api, tmp_path / "nie_ma.duckdb").get("/segment/C0000001")

    assert odp.status_code == 503
    assert "Brak bazy" in odp.json()["detail"]


def test_baza_zajeta_zapisem_503_z_retry_after(api, baza):
    piszacy = duckdb.connect(str(baza))  # połączenie do zapisu w tym samym procesie, jak krok przeliczenia
    try:
        odp = _klient(api, baza).get("/segment/C0000001")
    finally:
        piszacy.close()

    assert odp.status_code == 503
    assert odp.headers["retry-after"] == str(sc.PONOW_PO_S)
    assert "zajęta" in odp.json()["detail"]


def test_kontrakt_opisy_segmentow_z_kart_zatwierdzonych(tmp_path):
    from api.ai.segmentacja.versions.v1_rfm_log import Model as V1
    from api.ai.segmentacja.versions.v2_hdbscan import Model as V2

    zatwierdzone = json.loads(V2.opisy_segmentow.__defaults__[0].read_text(encoding="utf-8"))
    opisy = V2.opisy_segmentow()

    assert {s: o.nazwa for s, o in opisy.items()} == {k["segment"]: k["nazwa"] for k in zatwierdzone["karty"]}
    assert all(o.opis == krotki_opis(o.opis) and o.opis.endswith(".") for o in opisy.values())
    assert V1.opisy_segmentow() == {}  # wersja bez kart: domyślne zachowanie kontraktu
    assert V2.opisy_segmentow(tmp_path / "nie_ma.json") == {}
    obce = tmp_path / "obce.json"
    obce.write_text(json.dumps({"wersja_modelu": "v9_inna", "karty": []}), encoding="utf-8")
    with pytest.raises(ValueError, match="v9_inna"):
        V2.opisy_segmentow(obce)


def test_krotki_opis_to_pierwsze_zdanie():
    assert krotki_opis("Ta grupa kupuje 15,75% online.  Drugie zdanie.") == "Ta grupa kupuje 15,75% online."
    assert krotki_opis("Bez kropki") == "Bez kropki"


def test_opisy_tylko_dla_wersji_z_katalogu_versions():
    assert aktywny.opisy_segmentow("v2_hdbscan")[9].nazwa == "Promocyjne e-koszyki"
    with pytest.raises(aktywny.BrakAktywnegoModelu):
        aktywny.opisy_segmentow("../evals")
