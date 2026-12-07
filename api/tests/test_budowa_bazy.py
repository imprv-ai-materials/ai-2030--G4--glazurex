from pathlib import Path

import duckdb
import pytest

from api.adapters.db.polaczenie import polacz
from api.data_platform.budowa_bazy import zbuduj_baze


def zapisz_parquet(sciezka: Path, zapytanie: str) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    duckdb.sql(f"COPY ({zapytanie}) TO '{sciezka}' (FORMAT parquet)")


def zapisz_plik(sciezka: Path) -> None:
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    sciezka.write_bytes(b"\xff\xd8")


@pytest.fixture
def katalog_danych(tmp_path) -> Path:
    """Miniatura data/: te same katalogi, nazwy plików i kolumny co w eksporcie Glazurexu."""
    dane = tmp_path / "data"
    zapisz_parquet(
        dane / "club/club_czlonkowie.parquet",
        "SELECT * FROM (VALUES ('C0000001', 'aktywny', true, DATE '2024-05-01', false, 120),"
        " ('C0000002', 'zablokowany', false, NULL, false, 0))"
        " t(id_czlonka, status, zgoda_email, data_zgody_email, zgoda_sms, punkty_saldo)",
    )
    zapisz_parquet(
        dane / "esklep/esklep_konta.parquet",
        "SELECT * FROM (VALUES ('K0000001', 'aktywne')) t(id_konta, status)",
    )
    zapisz_parquet(
        dane / "esklep/esklep_zamowienia.parquet",
        "SELECT * FROM (VALUES ('Z0000001', TIMESTAMP '2026-09-01 10:00:00', 'zrealizowane'),"
        " ('Z0000002', TIMESTAMP '2026-09-02 11:00:00', 'zwrot'),"
        " ('Z0000003', TIMESTAMP '2026-09-03 12:00:00', 'chargeback'))"
        " t(id_zamowienia, data_czas, status_zamowienia)",
    )
    zapisz_parquet(
        dane / "ryzyko/ryzyko_zdarzenia.parquet",
        "SELECT * FROM (VALUES ('E0000001', TIMESTAMP '2026-09-01 08:00:00'),"
        " ('E0000002', TIMESTAMP '2026-09-02 09:00:00')) t(id_zdarzenia, data_czas_utc)",
    )
    zapisz_parquet(
        dane / "wms/wms_spory.parquet",
        "SELECT * FROM (VALUES ('S001', 'w_toku', NULL::DATE, NULL::DOUBLE))"
        " t(id_sporu, wynik, data_rozstrzygniecia, kwota_noty_pln)",
    )
    zapisz_parquet(
        dane / "obrazy/metadane_zdjec.parquet",
        "SELECT * FROM (VALUES ('IMG-000001', 'obrazy/pula/IMG-000001.jpg', 'pula'),"
        " ('IMG-000002', 'obrazy/trening/IMG-000002.jpg', 'trening')) t(id_zdjecia, plik, zbior)",
    )
    zapisz_plik(dane / "obrazy/pula/IMG-000001.jpg")
    zapisz_plik(dane / "obrazy/trening/IMG-000002.jpg")
    zapisz_parquet(
        dane / "wideo/klipy_metadane.parquet",
        "SELECT * FROM (VALUES ('KL-001', 'PZ'), ('KL-002', 'WZ')) t(id_klipu, typ)",
    )
    zapisz_plik(dane / "wideo/klipy/KL-001.mp4")
    zapisz_plik(dane / "wideo/klipy/KL-002.mp4")
    zapisz_parquet(
        dane / "wideo/klipy_test_gt.parquet",
        "SELECT * FROM (VALUES ('KL-002', 3, 1)) t(id_klipu, palety_gt, kartony_gt)",
    )
    zapisz_parquet(
        dane / "symulacja_anotatora/oceny_haliny_pula.parquet",
        "SELECT * FROM (VALUES ('IMG-000001', 'obrazy/pula/IMG-000001.jpg', 'ok'))"
        " t(id_zdjecia, plik, etykieta_haliny)",
    )
    zapisz_parquet(
        dane / "wideo/klatki_v1/liczby_obiektow.parquet",
        "SELECT * FROM (VALUES ('KV1-001.jpg', 4, 2)) t(plik, palety, kartony)",
    )
    return dane


def tabele(con, schemat: str) -> dict[str, int]:
    nazwy = [
        n for (n,) in con.sql(f"SELECT table_name FROM duckdb_tables() WHERE schema_name = '{schemat}'").fetchall()
    ]
    return {n: con.execute(f'SELECT count(*) FROM {schemat}."{n}"').fetchone()[0] for n in nazwy}


def test_kazdy_plik_parquet_staje_sie_tabela_o_nazwie_pliku_z_tymi_samymi_wierszami(katalog_danych, tmp_path):
    baza = tmp_path / "glazurex.duckdb"

    zbuduj_baze(katalog_danych, baza)

    assert tabele(polacz(baza), "main") == {
        "club_czlonkowie": 2,
        "esklep_konta": 1,
        "esklep_zamowienia": 3,
        "ryzyko_zdarzenia": 2,
        "wms_spory": 1,
        "metadane_zdjec": 2,
        "klipy_metadane": 2,
        "liczby_obiektow": 1,
    }


def test_metadane_zdjec_maja_sciezke_do_pliku_wzgledem_katalogu_glownego(katalog_danych, tmp_path):
    baza = tmp_path / "glazurex.duckdb"

    zbuduj_baze(katalog_danych, baza)

    sciezki = polacz(baza).sql("SELECT sciezka FROM metadane_zdjec ORDER BY id_zdjecia").fetchall()
    assert sciezki == [("data/obrazy/pula/IMG-000001.jpg",), ("data/obrazy/trening/IMG-000002.jpg",)]
    assert all((tmp_path / s).is_file() for (s,) in sciezki)


def test_klipy_metadane_maja_sciezke_do_pliku_mp4(katalog_danych, tmp_path):
    baza = tmp_path / "glazurex.duckdb"

    zbuduj_baze(katalog_danych, baza)

    sciezki = polacz(baza).sql("SELECT sciezka FROM klipy_metadane ORDER BY id_klipu").fetchall()
    assert sciezki == [("data/wideo/klipy/KL-001.mp4",), ("data/wideo/klipy/KL-002.mp4",)]
    assert all((tmp_path / s).is_file() for (s,) in sciezki)


def test_test_klipow_i_oceny_haliny_trafiaja_do_schematu_zamkniete(katalog_danych, tmp_path):
    baza = tmp_path / "glazurex.duckdb"

    zbuduj_baze(katalog_danych, baza)

    assert tabele(polacz(baza), "zamkniete") == {"klipy_test_gt": 1, "oceny_haliny_pula": 1}


@pytest.mark.parametrize(
    ("tabela", "kolumna", "ostrzezenie"),
    [
        ("ryzyko_zdarzenia", "data_czas_utc", "UTC"),
        ("esklep_zamowienia", "status_zamowienia", "stan na dzień eksportu"),
        ("esklep_konta", "status", "stan na dzień eksportu"),
        ("club_czlonkowie", "punkty_saldo", "stan na dzień eksportu"),
        ("wms_spory", "wynik", "stan na dzień eksportu"),
    ],
)
def test_kolumny_w_utc_i_ze_stanem_na_eksport_maja_ostrzezenie_w_komentarzu(
    katalog_danych, tmp_path, tabela, kolumna, ostrzezenie
):
    baza = tmp_path / "glazurex.duckdb"

    zbuduj_baze(katalog_danych, baza)

    (komentarz,) = (
        polacz(baza)
        .execute(f"SELECT comment FROM duckdb_columns() WHERE table_name = '{tabela}' AND column_name = '{kolumna}'")
        .fetchone()
    )
    assert ostrzezenie in komentarz


def test_ponowna_budowa_zastepuje_baze_zamiast_dopisywac_wiersze(katalog_danych, tmp_path):
    baza = tmp_path / "glazurex.duckdb"
    zbuduj_baze(katalog_danych, baza)

    zbuduj_baze(katalog_danych, baza)

    assert polacz(baza).execute("SELECT count(*) FROM esklep_zamowienia").fetchone() == (3,)


def test_budowa_nie_zmienia_niczego_w_katalogu_danych(katalog_danych, tmp_path):
    def stan():
        return {
            (p.relative_to(katalog_danych), p.stat().st_size, p.stat().st_mtime_ns) for p in katalog_danych.rglob("*")
        }

    przed = stan()

    zbuduj_baze(katalog_danych, tmp_path / "glazurex.duckdb")

    assert stan() == przed


def test_dwa_pliki_parquet_o_tej_samej_nazwie_przerywaja_budowe(katalog_danych, tmp_path):
    zapisz_parquet(
        katalog_danych / "archiwum/esklep_konta.parquet", "SELECT 'K0000009' AS id_konta, 'aktywne' AS status"
    )

    with pytest.raises(ValueError, match="esklep_konta"):
        zbuduj_baze(katalog_danych, tmp_path / "glazurex.duckdb")
