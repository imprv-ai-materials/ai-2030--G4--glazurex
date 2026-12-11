"""Ekran przy doku i widok sporu po stronie API (`doki_bc/ekran.py`, punkty `/doki` i `/spory` w `main.py`)."""

import importlib
from datetime import datetime

import duckdb
import pytest
from fastapi.testclient import TestClient

from api.adapters.dok.klient import BladStacji, BrakPolaczenia
from api.contexts_boundaries.doki_bc import dogrywanie, ekran
from api.contexts_boundaries.doki_bc import synchronizacja_dokow as sync
from api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni import przygotuj_schemat


def _op(nr, dok, stan, start, **kw):
    return {
        "id": nr.lower(), "modul": "dok-1", "nr_operacji": nr, "id_doku": dok, "nr_dokumentu": f"PZ/{nr}", "typ": "PZ",
        "stan": stan, "start": start, "palety": 4, "kartony": 36, "palety_wg_dokumentu": 7, "kartony_wg_dokumentu": 36,
        "prog_niezgodnosci": 2, **kw,
    }  # fmt: skip


class KlientUdawany:
    """Moduł przy doku: lista operacji, podgląd, korekta; `bez_sieci` udaje wyłączony moduł."""

    def __init__(self, operacje, bez_sieci=False):
        self.lista, self.bez_sieci, self.korekty = operacje, bez_sieci, []

    def __call__(self, adres):
        return self

    def operacje(self, limit=200):
        if self.bez_sieci:
            raise BrakPolaczenia("brak sieci")
        return self.lista

    def podglad(self, nr):
        return b"\xff\xd8jpeg"

    def powody_korekty(self):
        return {"paleta_pietrowa": "dwie palety na jednym wózku (jedna na drugiej)"}

    def korekta(self, nr, dane):
        if dane["palety"] == 999:
            raise BladStacji("409", status=409, szczegol="Operację można poprawić dopiero po jej zakończeniu.")
        self.korekty.append((nr, dane))
        return _op(nr, 17, "zamkniete", "2026-12-11T08:00:00") | {"zapisana_korekta": {"id": 1, **dane}}


def test_doki_wybiera_operacje_trwajaca_a_potem_ostatnia():
    klient = KlientUdawany(
        [
            _op("OP1", 17, "zamkniete", "2026-12-11T08:00:00"),
            _op("OP2", 17, "liczy", "2026-12-11T07:00:00"),  # trwa, choć starsza: ona jest na ekranie
            _op("OP3", 3, "zamkniete", "2026-12-11T06:00:00"),
            _op("OP4", 3, "zamkniete", "2026-12-11T09:00:00"),
        ]
    )
    z = ekran.ZrodloDokow(adresy=["http://m1"], klient=klient)
    doki = z.doki()
    assert [(d["id_doku"], d["nr_operacji"]) for d in doki["doki"]] == [(3, "OP4"), (17, "OP2")]
    assert doki["niedostepne_moduly"] == 0


def test_dok_bez_modulu_i_korekta_przekazuje_blad_modulu(tmp_path):
    z = ekran.ZrodloDokow(adresy=["http://m1"], klient=KlientUdawany([], bez_sieci=True), baza=tmp_path / "brak.duckdb")
    with pytest.raises(ekran.BladDokow) as blad:
        z.dok(17)
    assert blad.value.status == 404 and "nie odpowiada" in blad.value.komunikat
    with pytest.raises(ekran.BladDokow) as blad:
        z.korekta("OP1", {})
    assert blad.value.status == 503
    klient = KlientUdawany([_op("OP1", 17, "zamkniete", "2026-12-11T08:00:00")])
    z = ekran.ZrodloDokow(adresy=["http://m1"], klient=klient, baza=tmp_path / "brak.duckdb")
    with pytest.raises(ekran.BladDokow) as blad:
        z.korekta("OP1", {"palety": 999})
    assert (blad.value.status, blad.value.komunikat) == (409, "Operację można poprawić dopiero po jej zakończeniu.")
    assert z.dok(17)["powody"] == klient.powody_korekty() and z.dok(17)["magazynierzy"] == []


@pytest.fixture
def bazy(tmp_path, monkeypatch):
    """glazurex.duckdb z liczeniami, WMS i sporem; doki_operacje.duckdb z korektą; kolaż w katalogu dowodów."""
    baza = tmp_path / "glazurex.duckdb"
    with duckdb.connect(str(baza)) as con:
        przygotuj_schemat(con, sync.SCHEMAT)
        con.execute(
            "CREATE TABLE wms_operacje AS SELECT * FROM (VALUES"
            " ('OP1', 'PR01', TIMESTAMP '2026-09-01 08:00', TIMESTAMP '2026-09-01 08:30', 7, 36, 'MG05'),"
            " ('OP2', 'PR01', TIMESTAMP '2026-09-02 08:00', TIMESTAMP '2026-09-02 08:30', 10, 0, 'MG06'),"
            " ('OP3', 'PR01', TIMESTAMP '2026-09-03 08:00', TIMESTAMP '2026-09-03 08:30', 5, 0, 'MG06'))"
            " t(nr_operacji, id_przewoznika, data_czas_start, data_czas_koniec, palety_wpisane, kartony_wpisane,"
            " id_magazyniera)"
        )
        con.execute("CREATE TABLE wms_przewoznicy AS SELECT 'PR01' AS id_przewoznika, 'Szybkopak' AS nazwa")
        con.execute(
            "CREATE TABLE wms_spory AS SELECT 'SP1' AS id_sporu, 'OP2' AS nr_operacji,"
            " 'przewoznik' AS strona_zglaszajaca, DATE '2026-09-03' AS data_zgloszenia, -1 AS roznica_palet,"
            " 0 AS roznica_kartonow, 'w_toku' AS wynik,"
            " NULL::DOUBLE AS kwota_noty_pln"
        )
        for nr, palety, dok_p, wynik, kolaz in (
            ("OP1", 4, 7, "niezgodnosc_do_potwierdzenia", "dok-1/a/kolaz.jpg"),
            ("OP2", 10, 10, "zgodne", None),
            ("OP3", 5, 5, "zgodne", None),
        ):
            sync.zapisz_liczenie(
                con,
                "dok-1",
                {
                    "id": nr.lower(), "nr_operacji": nr, "nr_dokumentu": f"PZ/{nr}", "id_doku": 17, "typ": "PZ",
                    "koniec": "2026-12-11T08:30:00", "palety": palety, "kartony": 0, "palety_wg_dokumentu": dok_p,
                    "kartony_wg_dokumentu": 0, "wynik": wynik, "prog_niezgodnosci": 2, "sha256_kolazu": "ab" * 32,
                    "plik_kolazu_centralny": kolaz, "przekroczenia": [{"id": 1, "zaliczone": 1}],
                },
            )  # fmt: skip
    (tmp_path / "dowody" / "dok-1" / "a").mkdir(parents=True)
    (tmp_path / "dowody" / "dok-1" / "a" / "kolaz.jpg").write_bytes(b"\xff\xd8kolaz")
    monkeypatch.setenv("GLAZUREX_DOKI_OPERACJE", str(tmp_path / "doki_operacje.duckdb"))
    with dogrywanie.polacz() as con:
        dogrywanie.zapisz_korekte(
            con,
            "dok-1",
            {"id": 1, "id_liczenia": "op3", "nr_operacji": "OP3", "kto": "MG06", "kiedy": datetime(2026, 12, 11, 9),
             "palety": 6, "kartony": 0, "powod": "paleta_pietrowa"},
            "dok-1/1",
        )  # fmt: skip
    return ekran.ZrodloDokow(adresy=[], baza=baza, katalog_dowodow=tmp_path / "dowody")


def test_spory_niezgodnosc_spor_wms_i_korekta(bazy):
    lista = bazy.spory()
    assert lista["policzone_operacje"] == 3
    assert [s["nr_operacji"] for s in lista["spory"]] == ["OP1", "OP3", "OP2"]  # niezgodność na górze, potem najnowsze
    op1, op3, op2 = lista["spory"]
    assert op1["ma_kolaz"] and op1["przewoznik"] == "Szybkopak" and op1["korekta"] is None
    assert op2["spor_wms"]["strona_zglaszajaca"] == "przewoznik" and not op2["ma_kolaz"]
    assert (op3["palety_licznik"], op3["palety"], op3["korekta"]["kto"]) == (5, 6, "MG06")


def test_widok_sporu_tekst_dla_przewoznika_i_kolaz(bazy):
    s = bazy.spor("OP1")
    tekst = s["tekst_dla_przewoznika"]
    assert "Dotyczy operacji OP1: przyjęcie (PZ) z dnia 2026-09-01, dok 17, dokument PZ/OP1." in tekst
    assert "Według dokumentu: 7 palet i 0 kartonów." in tekst and "Kamera nad bramą policzyła: 4 palety" in tekst
    assert "ab" * 32 in tekst
    assert "Magazynier sprawdził nagranie i potwierdził: 6 palet" in bazy.spor("OP3")["tekst_dla_przewoznika"]
    assert bazy.kolaz("OP1").read_bytes() == b"\xff\xd8kolaz"
    with pytest.raises(ekran.BladDokow):
        bazy.kolaz("OP2")
    with pytest.raises(ekran.BladDokow) as blad:
        bazy.spor("OP9")
    assert blad.value.status == 404


def test_punkty_api(monkeypatch, bazy):
    monkeypatch.setenv("INNGEST_DEV", "1")
    import api.main as main

    main = importlib.reload(main)
    klient_modulu = KlientUdawany([_op("OP1", 17, "liczy", "2026-12-11T08:00:00")])
    zrodlo = ekran.ZrodloDokow(
        adresy=["http://m1"], klient=klient_modulu, baza=bazy.baza, katalog_dowodow=bazy.katalog_dowodow
    )
    main.app.dependency_overrides[main.zrodlo_dokow] = lambda: zrodlo
    with TestClient(main.app) as k:
        assert k.get("/doki").json()["doki"][0]["nr_operacji"] == "OP1"
        assert k.get("/doki/17").json()["stan"] == "liczy"
        assert k.get("/doki/5").status_code == 404
        podglad = k.get("/doki/operacje/OP1/podglad")
        assert podglad.status_code == 200 and podglad.headers["content-type"] == "image/jpeg"
        r = k.post(
            "/doki/operacje/OP1/korekta", json={"palety": 5, "kartony": 36, "powod": "paleta_pietrowa", "kto": "MG05"}
        )
        assert r.status_code == 200 and r.json()["zapisana_korekta"]["palety"] == 5
        assert (
            k.post(
                "/doki/operacje/OP1/korekta", json={"palety": -1, "kartony": 0, "powod": "x", "kto": "MG05"}
            ).status_code
            == 422
        )
        assert k.get("/spory").json()["spory"][0]["nr_operacji"] == "OP1"
        assert "tekst_dla_przewoznika" in k.get("/spory/OP1").json()
        assert k.get("/spory/OP1/kolaz").content == b"\xff\xd8kolaz"
        assert k.get("/spory/zly-numer").status_code == 422
    main.app.dependency_overrides.clear()
