import pandas as pd
import pytest

from api.adapters.llm.openai_json import Odpowiedz
from api.ai.segmentacja import karty
from api.ai.segmentacja.evals import karty_weryfikacja as kw


def _t() -> pd.DataFrame:
    # 40 członków segmentu 0 (i = 0..39) i 40 segmentu 1; e-sklep rośnie z numerem członka.
    ids = [f"C{i:07d}" for i in range(80)]
    return pd.DataFrame(
        {
            "segment": [0] * 40 + [1] * 40,
            "udzial_esklepu": [i / 40 for i in range(40)] + [0.0] * 40,
            "karta_wykonawcy": [False] * 80,
            "kanal_pozyskania": ["salon"] * 80,
        },
        index=ids,
    )


def _wyp() -> dict:
    kolumny = {k: {"zrodla": ["x"], "wypelnione_pct": 100.0} for k in karty.KOLUMNY_WARUNKOW}
    kolumny["kanal_pozyskania"]["wypelnione_pct"] = 40.0
    return {"kolumny_warunkow": kolumny, "club_czlonkowie": {}}


def test_probka_jest_powtarzalna_i_z_jednego_segmentu():
    t = _t()

    a, b, c = kw.probka(t, 0, 1, n=30), kw.probka(t, 0, 1, n=30), kw.probka(t, 0, 2, n=30)

    assert a == b and a != c
    assert len(set(a)) == 30 and set(t.loc[a, "segment"]) == {0}


def test_wilson():
    lo, hi = kw.wilson(21, 30)

    assert lo == pytest.approx(52.1, abs=0.1) and hi == pytest.approx(83.3, abs=0.1)


def test_wynik_na_probce_liczy_brak_danych_jako_niespelniony():
    t = _t()
    t.loc["C0000039", "udzial_esklepu"] = None

    w = kw.wynik_na_probce(t, "udzial_esklepu >= 0.5", [f"C{i:07d}" for i in range(30, 40)])

    assert (w["spelnia"], w["n"], w["brak_danych"], w["pct"], w["prawdziwe"]) == (9, 10, 1, 90.0, True)


def test_zweryfikuj_prog_70_i_80_oraz_oznaczenie_rzadkiej_kolumny():
    t = _t()
    twierdzenia = [
        {"tresc": "a", "kolumna": "udzial_esklepu", "warunek": "udzial_esklepu >= 0.25"},  # 75% segmentu 0
        {"tresc": "b", "kolumna": "udzial_esklepu", "warunek": "udzial_esklepu >= 0.5"},  # 50%
        {"tresc": "c", "kolumna": "karta_wykonawcy", "warunek": "karta_wykonawcy == false"},  # 100%
        {"tresc": "d", "kolumna": "kanal_pozyskania", "warunek": "kanal_pozyskania == 'salon'"},  # 100%, rzadka
        {"tresc": "e", "kolumna": "udzial_esklepu", "warunek": "udzial_esklep > 1"},  # błąd
    ]
    plik = {"wersja_polecenia": "t", "model": "m", "karty": [
        {"segment": 0, "karta": {"nazwa": "N", "twierdzenia": twierdzenia, "opis": "A. B. C.", "jak_kupuje": "",
                                 "co_wysylac": [], "czego_nie_wysylac": []}},
        {"segment": 1, "karta": {"nazwa": "M", "twierdzenia": twierdzenia[2:4], "opis": "A. B. C.",
                                 "jak_kupuje": "", "co_wysylac": [], "czego_nie_wysylac": []}},
    ]}  # fmt: skip

    w = kw.zweryfikuj(plik, t, _wyp())

    k0 = w["karty"][0]
    assert k0["twierdzenia"][1]["caly_segment"]["pct"] == 50.0
    assert [tw["caly_segment"]["prawdziwe"] for tw in k0["twierdzenia"]] == [True, False, True, True, False]
    assert k0["twierdzenia"][3]["oznaczone_rzadka_kolumna"] is True
    assert k0["twierdzenia"][0]["oznaczone_rzadka_kolumna"] is False
    assert k0["podsumowanie"]["caly_segment"]["pct"] == 60.0  # 3 z 5 < 80%
    assert k0["decyzja"] == "nie przekazywać"
    assert w["karty"][1]["podsumowanie"]["probka_1"]["przechodzi"] is True
    assert w["probki"]["probka_1"]["0"] == kw.probka(t, 0, kw.ZIARNO_1)


def test_informacja_zwrotna_zawiera_tylko_probke_1():
    weryfikacja = {
        "twierdzenia": [
            {"tresc": "Kupuje online.", "warunek": "udzial_esklepu >= 0.5",
             "probka_1": {"spelnia": 18, "n": 30, "pct": 60.0, "prawdziwe": False},
             "probka_2": {"spelnia": 29, "n": 30, "pct": 96.7, "prawdziwe": True},
             "caly_segment": {"pct": 61.234, "prawdziwe": False}},
        ],
        "podsumowanie": {"probka_1": {"prawdziwe": 0, "pct": 0.0}},
    }  # fmt: skip
    reguly = {"wielkosc_probki": 30, "prog_twierdzenia_pct": 70.0, "prog_karty_pct": 80.0}

    tekst = karty.informacja_zwrotna(weryfikacja, reguly)

    assert "spełnia 18 z 30 członków próbki (60,0%) - NIEPRAWDZIWE" in tekst
    assert "co najmniej 70% członków próbki" in tekst and "co najmniej 80% jej twierdzeń" in tekst
    assert "29" not in tekst and "96,7" not in tekst and "61,2" not in tekst


def test_popraw_karte_wysyla_dane_poprzednia_karte_i_informacje_zwrotna():
    wyslane = {}

    def zapytaj(instrukcja, tresc, schemat, model, nazwa_schematu, wysilek):
        wyslane.update(instrukcja=instrukcja, tresc=tresc)
        return Odpowiedz(dane={"nazwa": "x"}, model=model, id_odpowiedzi="r", tokeny_wejscia=1, tokeny_wyjscia=1)

    karty.popraw_karte({"segment": "S1"}, {"nazwa": "Stara"}, "Popraw to.", model="m", zapytaj=zapytaj)

    assert wyslane["instrukcja"] == karty.POLECENIE
    assert [w["role"] for w in wyslane["tresc"]] == ["user", "assistant", "user"]
    assert wyslane["tresc"][0]["content"].startswith("Dane segmentu (JSON):")
    assert '"nazwa": "Stara"' in wyslane["tresc"][1]["content"]
    assert wyslane["tresc"][2]["content"] == "Popraw to."
