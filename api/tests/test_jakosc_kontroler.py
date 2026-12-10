"""Ekran kontrolera i raport jakości (`jakosc_bc/kontroler.py`, endpointy w `main.py`) na małych bazach w katalogu
tymczasowym: wyniki stacji, korekty kontrolerów i wymyślone godziny MES z audytem."""

import importlib
from datetime import date, datetime

import duckdb
import pytest
from fastapi.testclient import TestClient

from api.contexts_boundaries.jakosc_bc import kontroler as k
from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as sync

DZIEN = date(2026, 12, 10)
ID = [f"{i:032x}" for i in range(1, 6)]


def wynik(i, godzina, decyzja="do_kontrolera", klasa="pekniecie"):
    return {
        "id": ID[i],
        "czas_przyjecia": datetime(2026, 12, 10, godzina, 15, i).isoformat(),
        "id_zdjecia": f"IMG-{i}",
        "linia": 3,
        "id_partii": "P-1",
        "klasa": klasa,
        "pewnosc": 0.9,
        "p_ok": 0.01 if decyzja == "do_kontrolera" else 0.97,
        "prawdopodobienstwa": {"ok": 0.01, klasa: 0.9},
        "decyzja": decyzja,
        "klasa_gradcam": klasa if decyzja == "do_kontrolera" else None,
        "prog_p_ok": 0.05182,
        "prog_zatwierdzony": False,
        "wersja_modelu": "v4_onnx (fp32)",
        "sha256_modelu": "abc",
        "czas_ms": 12.0,
        "plik_centralny": f"st/{ID[i]}.jpg" if decyzja == "do_kontrolera" else None,
    }


@pytest.fixture
def operacje(tmp_path):
    sciezka = tmp_path / "jakosc.duckdb"
    with k.polacz_operacje(sciezka) as con:
        sync.zapisz_wyniki(
            con,
            "st",
            [
                wynik(0, 7),
                wynik(1, 7, klasa="naklucie_szkliwa"),
                wynik(2, 7, "przepusc", "ok"),
                wynik(3, 23),
                wynik(4, 23, "przepusc", "ok"),
            ],
        )
    return sciezka


@pytest.fixture
def glazurex(tmp_path):
    sciezka = tmp_path / "glazurex.duckdb"
    with duckdb.connect(str(sciezka)) as con:
        con.execute("""
            CREATE TABLE mes_sortownia_godz AS SELECT * FROM (VALUES
                (3, DATE '2026-09-30', 7, 'A', 2, 'KT08', 'P', 1000, 30, 20, 5, 5, 5, 0),
                (3, DATE '2026-09-30', 23, 'C', 2, 'KT09', 'P', 1000, 10, 10, 5, 5, 5, 0),
                (3, DATE '2026-09-29', 7, 'A', 2, 'KT08', 'P', 2000, 50, 50, 0, 0, 0, 0)
            ) t(linia, data, godzina, zmiana, godzina_zmiany, id_kontrolera, id_partii, plytek, odrzut_pekniecie,
                odrzut_odprysk, odrzut_plama, odrzut_odcien, odrzut_wypaczenie, klasa_II)
            """)
        con.execute("""
            CREATE TABLE mes_audyt_wyjsciowy AS SELECT * FROM (VALUES
                (3, DATE '2026-09-30', 7, 2, 'P', 100, 1, 1, 0, 0, 0, 0),
                (3, DATE '2026-09-29', 7, 2, 'P', 100, 0, 0, 0, 0, 0, 0)
            ) t(linia, data, godzina, godzina_zmiany, id_partii, plytek_skontrolowanych, wad_znalezionych,
                wady_pekniecie, wady_odprysk, wady_plama, wady_odcien, wady_wypaczenie)
            """)
    return sciezka


def _zrodlo(operacje, glazurex):
    return k.ZrodloKontrolera(operacje, ["KT08", "KT09"], lambda: duckdb.connect(str(glazurex), read_only=True))


def test_kazde_klikniecie_to_nowy_wiersz_a_obowiazuje_ostatnie(operacje, glazurex):
    z = _zrodlo(operacje, glazurex)
    pierwsza = z.zapisz("st", ID[0], "KT08", "ok")
    druga = z.zapisz("st", ID[0], "KT08", "odprysk")
    assert pierwsza["obowiazujaca"] == "ok" and druga["obowiazujaca"] == "odprysk" and druga["klikniecia"] == 2
    assert druga["klasa_modelu"] == "pekniecie" and druga["zgodna_z_modelem"] is False
    with k.polacz_operacje(operacje) as con:
        historia = con.execute(
            "SELECT kontroler, decyzja_kontrolera, klasa_modelu, decyzja_stacji FROM korekty_kontrolera ORDER BY 1"
        ).fetchall()
        kolejka = con.execute("SELECT decyzja_kontrolera, rozne_odpowiedzi FROM kolejka_dogrywania").fetchall()
    assert len(historia) == 2 and {h[3] for h in historia} == {"do_kontrolera"}
    assert kolejka == [("odprysk", 2)]
    plytka = next(p for p in z.plytki(DZIEN)["plytki"] if p["id"] == ID[0])
    assert plytka["decyzja"]["decyzja"] == "odprysk" and plytka["decyzja"]["klikniecia"] == 2


def test_nakluce_jako_inna_wada_zgodne_z_modelem_ale_bez_etykiety_do_uczenia(operacje, glazurex):
    z = _zrodlo(operacje, glazurex)
    assert z.zapisz("st", ID[1], "KT09", "inna_wada")["zgodna_z_modelem"] is True
    with k.polacz_operacje(operacje) as con:
        assert con.execute("SELECT etykieta_do_uczenia FROM kolejka_dogrywania").fetchone()[0] is None


def test_zla_decyzja_nieznany_kontroler_i_nieznana_plytka(operacje, glazurex):
    z = _zrodlo(operacje, glazurex)
    with pytest.raises(ValueError):
        z.zapisz("st", ID[0], "KT08", "rysa")
    with pytest.raises(ValueError):
        z.zapisz("st", ID[0], "KT99", "ok")
    with pytest.raises(k.BrakPlytki):
        z.zapisz("st", "f" * 32, "KT08", "ok")


def test_plytki_dnia_tylko_do_kontrolera_od_najstarszej(operacje, glazurex):
    w = _zrodlo(operacje, glazurex).plytki()
    assert w["dzien"] == DZIEN and [p["id"] for p in w["plytki"]] == [ID[0], ID[1], ID[3]]
    assert w["sprawdzone"] == 0 and w["kontrolerzy"] == ["KT08", "KT09"]
    assert w["plytki"][0]["prawdopodobienstwa"]["pekniecie"] == 0.9


def test_raport_godziny_zmian_korekty_i_audyt(operacje, glazurex):
    z = _zrodlo(operacje, glazurex)
    z.zapisz("st", ID[0], "KT08", "ok")  # model: pęknięcie, kontroler: to nie wada
    z.zapisz("st", ID[3], "KT09", "pekniecie")  # zgodne
    r = z.raport()
    godziny = {(g["zmiana"], g["godzina_zmiany"]): g for g in r["godziny"]}
    assert godziny[("A", 2)]["plytki"] == 3 and godziny[("A", 2)]["do_kontrolera"] == 2
    assert godziny[("C", 2)]["od"] == "23:00" and godziny[("C", 2)]["do"] == "00:00"
    kor = r["korekty"]
    assert (kor["do_kontrolera"], kor["sprawdzone"], kor["czeka"], kor["zgodne"]) == (3, 2, 1, 1)
    assert (kor["nie_wada"], kor["korekty"], kor["krytyczne_wg_kontrolera"]) == (1, 1, 1)
    assert r["limit_kontrolera"]["odsetek"] == 0.10
    dzien = next(a for a in r["audyt"] if a["dni"] == 1)
    # 30.09: 2000 płytek, 70 odrzutów krytycznych, 100 wszystkich; audyt: 1 krytyczna na 100 sprawdzonych
    assert dzien["zatrzymane"] == 70 and dzien["przeszly_sortownie"] == 1900
    assert dzien["przepuszczone_szacunek"] == pytest.approx(19.0)
    assert dzien["zatrzymane_na_100"] == pytest.approx(100 * 70 / 89)
    tydzien = next(a for a in r["audyt"] if a["dni"] == 7)
    assert tydzien["zatrzymane"] == 170 and tydzien["krytyczne_w_audycie"] == 1


@pytest.fixture
def klient(monkeypatch, operacje, glazurex):
    monkeypatch.setenv("INNGEST_DEV", "1")
    monkeypatch.setenv("GLAZUREX_SCORE_ROZGRZEJ", "0")
    import api.main as modul

    modul = importlib.reload(modul)
    modul.app.dependency_overrides[modul.zrodlo_kontrolera] = lambda: _zrodlo(operacje, glazurex)
    yield TestClient(modul.app)
    modul.app.dependency_overrides.clear()


def test_api_plytki_korekta_raport(klient):
    plytki = klient.get("/kontroler/plytki").json()
    assert len(plytki["plytki"]) == 3 and plytki["plytki"][0]["decyzja"] is None
    r = klient.post(f"/kontroler/plytki/st/{ID[0]}/korekta", json={"kontroler": "KT08", "decyzja": "plama_szkliwa"})
    assert r.status_code == 201 and r.json()["obowiazujaca"] == "plama_szkliwa"
    assert klient.get("/kontroler/plytki").json()["plytki"][0]["decyzja"]["decyzja"] == "plama_szkliwa"
    assert klient.get("/kontroler/dni").json()[0]["sprawdzone"] == 1
    raport = klient.get("/jakosc/raport").json()
    assert raport["korekty"]["inna_wada_z_listy"] == 1 and len(raport["audyt"]) == 3


def test_api_odrzuca_zle_korekty_i_brak_pliku(klient):
    sciezka = f"/kontroler/plytki/st/{ID[0]}/korekta"
    assert klient.post(sciezka, json={"kontroler": "KT08", "decyzja": "rysa"}).status_code == 422
    assert klient.post(sciezka, json={"kontroler": "KT99", "decyzja": "ok"}).status_code == 422
    assert (
        klient.post(f"/kontroler/plytki/st/{'f' * 32}/korekta", json={"kontroler": "KT08", "decyzja": "ok"}).status_code
        == 404
    )
    assert klient.get(f"/kontroler/plytki/st/{ID[0]}/gradcam").status_code == 404
    assert klient.get("/kontroler/plytki/st/zly-numer/zdjecie").status_code == 422


def test_rownolegle_zapytania_nie_koliduja_przy_zakladaniu_widoku(tmp_path, glazurex):
    """Panel pyta API naraz o płytki i dni; każde połączenie zakładało widok i DuckDB zgłaszało konflikt katalogu."""
    from concurrent.futures import ThreadPoolExecutor

    sciezka = tmp_path / "rownolegle.duckdb"
    z = _zrodlo(sciezka, glazurex)
    with ThreadPoolExecutor(max_workers=8) as pula:
        wyniki = list(pula.map(lambda i: z.plytki() if i % 2 else z.dni(), range(32)))
    assert len(wyniki) == 32
