import duckdb
import pytest

from api.adapters.db.polaczenie import KATALOG_DANYCH, polacz


def test_katalog_danych_wskazuje_data_w_katalogu_glownym_repozytorium():
    assert (KATALOG_DANYCH / "README.md").is_file()


def test_polacz_domyslnie_otwiera_baze_tylko_do_odczytu(tmp_path):
    sciezka = tmp_path / "baza.duckdb"
    duckdb.connect(str(sciezka)).close()

    con = polacz(sciezka)

    with pytest.raises(duckdb.Error, match="read-only"):
        con.execute("CREATE TABLE t (a INTEGER)")


def test_polacz_do_zapisu_tworzy_baze_ktorej_jeszcze_nie_ma(tmp_path):
    sciezka = tmp_path / "nowa.duckdb"

    con = polacz(sciezka, tylko_odczyt=False)
    con.execute("CREATE TABLE t AS SELECT 42 AS a")
    con.close()

    assert polacz(sciezka).sql("SELECT a FROM t").fetchall() == [(42,)]


def test_polacz_bez_pliku_bazy_podpowiada_jak_ja_zbudowac(tmp_path):
    with pytest.raises(FileNotFoundError, match="budowa_bazy"):
        polacz(tmp_path / "brak.duckdb")
