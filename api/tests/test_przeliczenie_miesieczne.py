import json
import logging
from datetime import date, datetime, timezone

import duckdb
import pandas as pd
import pytest

from api.adapters.mailo import lista_segmentow
from api.ai.segmentacja import aktywny
from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as pm


def test_miesiace_i_ziarno():
    assert pm.koniec_miesiaca("2026-02") == date(2026, 2, 28)
    assert pm.koniec_miesiaca("2024-02") == date(2024, 2, 29)
    assert pm.koniec_miesiaca("2026-12") == date(2026, 12, 31)
    assert pm.poprzedni_miesiac("2026-01") == "2025-12"
    assert pm.ziarno_miesiaca("2026-09") == 202609
    with pytest.raises(pm.PrzeliczenieNiemozliwe):
        pm.koniec_miesiaca("2026-13")


def test_wybierz_miesiac_z_zdarzenia_albo_poprzedni_wedlug_czasu_warszawy():
    assert pm.wybierz_miesiac({"miesiac": "2026-08"}) == "2026-08"
    # 2026-09-30 23:30 UTC to już 1 października 01:30 w Warszawie: przeliczamy wrzesień.
    assert pm.wybierz_miesiac({}, datetime(2026, 9, 30, 23, 30, tzinfo=timezone.utc)) == "2026-09"
    assert pm.wybierz_miesiac({"cron": "x"}, datetime(2027, 1, 1, 2, 0, tzinfo=pm.STREFA)) == "2026-12"
    with pytest.raises(pm.PrzeliczenieNiemozliwe):
        pm.wybierz_miesiac({"miesiac": "wrzesień"})


def test_grupa_kontrolna_10_procent_kazdego_segmentu_powtarzalna_i_zalezna_od_miesiaca():
    ids = [f"C{i:07d}" for i in range(235)]
    segment = pd.Series([0] * 100 + [1] * 120 + [-1] * 15, index=ids)

    a = pm.losuj_grupe_kontrolna(segment, "2026-09", 10)
    b = pm.losuj_grupe_kontrolna(segment.sample(frac=1, random_state=1), "2026-09", 10)
    c = pm.losuj_grupe_kontrolna(segment, "2026-10", 10)

    kontrolna = a[a == pm.KONTROLNA].index
    assert segment[kontrolna].value_counts().to_dict() == {0: 10, 1: 12, -1: 2}  # 15 × 10% = 1,5 -> 2
    assert set(kontrolna) == set(b[b == pm.KONTROLNA].index)  # kolejność wierszy nie ma znaczenia
    assert set(kontrolna) != set(c[c == pm.KONTROLNA].index)
    assert set(a.unique()) == {pm.KONTROLNA, pm.TESTOWA}


def _ramka(segmenty: dict[str, int], wersja: str = "v_test") -> pd.DataFrame:
    return pd.DataFrame({"id_czlonka": list(segmenty), "segment": list(segmenty.values()), "wersja_modelu": wersja})


def test_porownanie_liczy_stabilnosc_bez_szumu_poprzedniego_i_przeplywy_z_nowymi_i_odeszlymi():
    poprzedni = _ramka({"A": 0, "B": 0, "C": 1, "D": 1, "E": -1, "F": 0})
    biezacy = _ramka({"A": 0, "B": 1, "C": 1, "D": -1, "E": 0, "G": 1})

    w = pm.porownaj_miesiace(poprzedni, biezacy)

    # wspólni z segmentem poprzednio: A, B, C, D; zostali A i C; D przeszedł do szumu (zmiana); E był szumem.
    assert (w["wspolni"], w["z_segmentem_poprzednio"], w["zostali"], w["do_szumu"]) == (5, 4, 2, 1)
    assert w["stabilnosc_pct"] == 50.0
    assert (w["nowi"], w["odeszli"], w["dopasowanie_numerow"]) == (1, 1, False)
    assert w["przeplywy"] == {
        "S0": {"S0": 1, "S1": 1, "odszedl": 1},
        "S1": {"S1": 1, "szum": 1},
        "szum": {"S0": 1},
        "nowy": {"S1": 1},
    }


def test_porownanie_roznych_wersji_dopasowuje_numery():
    poprzedni = _ramka({"A": 0, "B": 0, "C": 1, "D": 1}, "v_stara")
    biezacy = _ramka({"A": 7, "B": 7, "C": 3, "D": 5}, "v_nowa")

    w = pm.porownaj_miesiace(poprzedni, biezacy)

    assert w["dopasowanie_numerow"] is True and w["mapa_numerow"] == {"3": 1, "7": 0}
    assert w["stabilnosc_pct"] == 75.0  # D trafił do klastra 5 bez pary


def test_decyzja_alertu_wedlug_progow():
    progi = {"alert_stabilnosc_min_pct": 80.0, "alert_szum_max_pct": 12.0}

    assert pm.decyzja_alertu({"szum_pct": 12.0}, {"stabilnosc_pct": 80.0}, progi) == []
    assert len(pm.decyzja_alertu({"szum_pct": 12.5}, {"stabilnosc_pct": 79.9}, progi)) == 2
    assert pm.decyzja_alertu({"szum_pct": 3.0}, {"stabilnosc_pct": None}, progi) == []


class _ModelTestowy:
    def __init__(self, segmenty: dict[str, int]) -> None:
        self.segmenty = segmenty

    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        return pd.Series([self.segmenty[i] for i in cechy.index], index=cechy.index, name="segment")


def _sierpien_wrzesien() -> tuple[dict[str, int], dict[str, int]]:
    sierpien = {f"C{i:07d}": (0 if i < 100 else 1 if i < 160 else -1) for i in range(200)}
    wrzesien = {}
    for i in range(10, 210):
        s = sierpien.get(f"C{i:07d}", 0)
        if 90 <= i < 100:
            s = 1
        elif 150 <= i < 160:
            s = -1
        elif 160 <= i < 170:
            s = 0
        wrzesien[f"C{i:07d}"] = s
    return sierpien, wrzesien


def _ustawienia(tmp_path, segmenty: dict[str, dict[str, int]]) -> pm.Ustawienia:
    baza = tmp_path / "test.duckdb"
    con = duckdb.connect(str(baza))
    con.execute("CREATE TABLE cechy_segmentacji (t0 DATE, id_czlonka VARCHAR, x DOUBLE)")
    for miesiac, s in segmenty.items():
        t0 = pm.koniec_miesiaca(miesiac)
        con.executemany("INSERT INTO cechy_segmentacji VALUES (?, ?, 1.0)", [(t0, i) for i in s])
    con.close()
    wszystkie = {k: v for s in segmenty.values() for k, v in s.items()}
    stan = {"segmenty": wszystkie}
    return (
        pm.Ustawienia(
            baza=baza,
            katalog_eksportu=tmp_path / "eksport",
            wczytaj_model=lambda: ("v_test", _ModelTestowy(stan["segmenty"])),
        ),
        stan,
    )


def test_kroki_na_bazie_zapisuja_historie_grupe_liste_i_podsumowanie(tmp_path):
    sierpien, wrzesien = _sierpien_wrzesien()
    ust, stan = _ustawienia(tmp_path, {"2026-08": sierpien, "2026-09": wrzesien})
    wyniki = {}
    for miesiac, s in (("2026-08", sierpien), ("2026-09", wrzesien)):
        stan["segmenty"] = s
        p = pm.krok_przypisanie(miesiac, ust)
        por = pm.krok_porownanie(miesiac, ust)
        k = pm.krok_grupa_kontrolna(miesiac, ust)
        e = pm.krok_eksport(miesiac, ust)
        wyniki[miesiac] = pm.krok_podsumowanie(miesiac, p, por, k, e, ust)
        json.dumps([p, por, k, e, wyniki[miesiac]])  # Inngest zapamiętuje wyniki kroków jako JSON

    sie, wrz = wyniki["2026-08"], wyniki["2026-09"]
    assert sie["stabilnosc_pct"] is None and sie["uwagi"] == ["brak poprzedniego miesiąca (2026-07-31) w historii"]
    assert sie["szum_pct"] == 20.0 and sie["alert"] is True and sie["powody_alertu"] == ["szum 20.00% > 12%"]
    # wspólni z segmentem w sierpniu: C010-C159 (150); zostali C010-C089 i C100-C149 (130)
    assert wrz["stabilnosc_pct"] == pytest.approx(100 * 130 / 150)
    assert wrz["kontrolna"] == 20

    con = duckdb.connect(str(ust.baza), read_only=True)
    historia = con.execute("SELECT t0, count(*), count(grupa) FROM segmenty_historia GROUP BY 1 ORDER BY 1").fetchall()
    przeliczenia = con.execute("SELECT t0, alert, przeplywy->>'$.nowy.S0' FROM segmenty_przeliczenia ORDER BY 1")
    przeliczenia = przeliczenia.fetchall()
    con.close()
    assert historia == [(date(2026, 8, 31), 200, 200), (date(2026, 9, 30), 200, 200)]
    assert przeliczenia == [(date(2026, 8, 31), True, None), (date(2026, 9, 30), True, "10")]

    plik = tmp_path / "eksport" / "segmenty_2026-09.csv"
    lista = pd.read_csv(plik)
    assert list(lista.columns) == ["id_czlonka", "segment", "grupa"]
    assert lista["id_czlonka"].is_monotonic_increasing and len(lista) == 200
    assert set(lista["segment"]) == {"S0", "S1", "szum"} and set(lista["grupa"]) == {"kontrolna", "testowa"}

    # Powtórzony krok (np. ponowienie w Inngest) daje to samo.
    stan["segmenty"] = wrzesien
    assert pm.krok_grupa_kontrolna("2026-09", ust)["kontrolna"] == 20
    assert pm.krok_eksport("2026-09", ust)["sha256"] == wrz["plik_csv_sha256"]


def test_kroki_bez_poprzedniego_kroku_koncza_sie_bledem_bez_ponawiania(tmp_path):
    ust, _ = _ustawienia(tmp_path, {"2026-08": {"C0000001": 0}})

    with pytest.raises(pm.PrzeliczenieNiemozliwe):
        pm.krok_porownanie("2026-08", ust)
    with pytest.raises(pm.PrzeliczenieNiemozliwe):
        pm.krok_przypisanie("2026-09", ust)  # brak cech na 2026-09-30


class _KrokiNiby:
    def __init__(self, wyniki: dict) -> None:
        self.wyniki, self.kolejnosc, self.wyslane = wyniki, [], []

    def run(self, nazwa, funkcja, *argumenty):
        self.kolejnosc.append(nazwa)
        return self.wyniki[nazwa]

    def wyslij(self, nazwa, zdarzenie, dane):
        self.wyslane.append((nazwa, zdarzenie, dane))


@pytest.mark.parametrize("alert", [True, False])
def test_uruchom_wywoluje_kroki_po_kolei_i_wysyla_alert_tylko_przy_alercie(alert):
    podsumowanie = {"alert": alert, "powody_alertu": ["szum 20.00% > 12%"] if alert else []}
    kroki = _KrokiNiby({n: {} for n in ("cechy", "przypisanie", "porownanie", "grupa-kontrolna", "eksport-mailo")})
    kroki.wyniki.update(miesiac="2026-09", podsumowanie=podsumowanie)

    wynik = pm.uruchom(kroki, {"miesiac": "2026-09"}, logging.getLogger("test"))

    assert wynik == podsumowanie
    assert kroki.kolejnosc == [
        "miesiac",
        "cechy",
        "przypisanie",
        "porownanie",
        "grupa-kontrolna",
        "eksport-mailo",
        "podsumowanie",
    ]
    assert kroki.wyslane == ([("alert", pm.ZDARZENIE_ALERTU, podsumowanie)] if alert else [])


def test_wartosci_wlasciciela_z_zalozen():
    assert pm.wartosci_wlasciciela() == {
        "grupa_kontrolna_pct": 10.0,
        "alert_stabilnosc_min_pct": 80.0,
        "alert_szum_max_pct": 12.0,
    }


def test_aktywna_wersja_z_current_yaml(tmp_path):
    plik = tmp_path / "current.yaml"
    plik.write_text("version: null\n", encoding="utf-8")
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="puste"):
        aktywny.aktywna_wersja(plik)
    plik.write_text("version: v9_nie_ma\n", encoding="utf-8")
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="nie ma"):
        aktywny.aktywna_wersja(plik)
    plik.write_text("version: v1_rfm_log\n", encoding="utf-8")
    with pytest.raises(aktywny.BrakAktywnegoModelu, match="nie ma zapisanego modelu"):
        aktywny.wczytaj_aktywny(plik)
    assert aktywny.aktywna_wersja() == "v2_hdbscan"


def test_lista_mailo_ma_format_importu_i_nie_pisze_do_data(tmp_path):
    lista = pd.DataFrame({"id_czlonka": ["C2", "C1"], "segment": ["S1", "szum"], "grupa": ["testowa", "kontrolna"]})

    wynik = lista_segmentow.zapisz_liste(lista, tmp_path / "l.csv")

    assert (tmp_path / "l.csv").read_text(encoding="utf-8") == (
        "id_czlonka,segment,grupa\nC1,szum,kontrolna\nC2,S1,testowa\n"
    )
    assert wynik["wiersze"] == 2
    with pytest.raises(ValueError, match="tylko do odczytu"):
        lista_segmentow.zapisz_liste(lista, lista_segmentow.KATALOG_DANYCH / "x.csv")
    with pytest.raises(ValueError, match="puste"):
        lista_segmentow.zapisz_liste(lista.assign(grupa=[None, "testowa"]), tmp_path / "l.csv")
