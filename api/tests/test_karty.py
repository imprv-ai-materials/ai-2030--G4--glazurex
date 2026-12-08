import pandas as pd
import pytest

from api.adapters.llm.openai_json import Odpowiedz
from api.ai.segmentacja import karty


def _karta(**zmiany) -> dict:
    karta = {
        "nazwa": "Kupujący akcesoria online",
        "opis": "Kupują głównie akcesoria w e-sklepie. Częściej niż inni używają kodów. Warto im wysyłać kody.",
        "jak_kupuje": "Kupuje często, za małe kwoty.",
        "co_wysylac": ["kody sezonowe"],
        "czego_nie_wysylac": ["zaproszeń do salonu"],
        "twierdzenia": [
            {"tresc": "Kupuje w e-sklepie.", "kolumna": "udzial_esklepu", "warunek": "udzial_esklepu > 0.5"},
            {"tresc": "Używa kodów.", "kolumna": "udzial_transakcji_z_promocja",
             "warunek": "udzial_transakcji_z_promocja >= 0.5"},
            {"tresc": "Pozyskany online.", "kolumna": "pozyskany_online", "warunek": "pozyskany_online == true"},
        ],
    }  # fmt: skip
    karta.update(zmiany)
    return karta


def test_parsuj_warunek_rozbiera_porownania_polaczone_and():
    p = karty.parsuj_warunek("udzial_esklepu > 0.5 and karta_wykonawcy == false and kanal_pozyskania != 'salon'")

    assert p == [
        karty.Porownanie("udzial_esklepu", ">", 0.5),
        karty.Porownanie("karta_wykonawcy", "==", False),
        karty.Porownanie("kanal_pozyskania", "!=", "salon"),
    ]


@pytest.mark.parametrize(
    "warunek",
    [
        "udzial_esklep > 0.5",  # kolumny nie ma na liście
        "udzial_esklepu = 0.5",  # pojedyncze =
        "udzial_esklepu > 0,5",  # przecinek dziesiętny
        "udzial_esklepu > 0.5 or f_transakcje > 2",  # or
        "karta_wykonawcy > true",  # logiczna tylko == i !=
        "kanal_pozyskania == salon",  # tekst bez apostrofów
        "kanal_pozyskania == 'sklep'",  # wartości nie ma w kolumnie
        "__import__('os')",
    ],
)
def test_parsuj_warunek_odrzuca_bledna_skladnie(warunek):
    with pytest.raises(ValueError):
        karty.parsuj_warunek(warunek)


def test_sprawdz_warunek_liczy_na_kazdym_kliencie():
    t = pd.DataFrame(
        {
            "udzial_esklepu": [0.9, 0.2, 0.7],
            "karta_wykonawcy": [False, True, False],
            "kanal_pozyskania": ["e-sklep", "salon", "salon"],
        },
        index=["A", "B", "C"],
    )

    maska = karty.sprawdz_warunek(t, "udzial_esklepu >= 0.7 and kanal_pozyskania == 'salon'")

    assert maska.tolist() == [False, False, True]


def test_pochodne_meble_aov_i_marza():
    t = pd.DataFrame(
        {f"udzial_{k}": [0.1] for k in karty.KATEGORIE if k != "meble"}
        | {"sprzedaz_netto_pln": [300.0], "f_transakcje": [3], "marza": [60.0], "sprzedaz_netto": [300.0]}
    )

    p = karty.dodaj_pochodne(t)

    assert p["udzial_meble"].iloc[0] == pytest.approx(0.4)
    assert p["aov_netto_pln"].iloc[0] == 100.0
    assert p["udzial_marzy"].iloc[0] == 0.2


def test_liczba_zdan():
    assert karty.liczba_zdan("Pierwsze zdanie. Drugie 71,56% wartości. „Trzecie” też!") == 3
    assert karty.liczba_zdan("Jedno zdanie, np. o kodach") == 0
    assert karty.liczba_zdan("Jedno zdanie.") == 1


def test_kontrola_formatu_przepuszcza_poprawna_karte():
    assert karty.kontrola_formatu(_karta()) == []


def test_kontrola_formatu_wylapuje_zdania_twierdzenia_i_zakazane_tematy():
    karta = _karta(
        nazwa="Młode rodziny online",
        opis="Za krótki opis.",
        twierdzenia=[{"tresc": "Zamożni klienci.", "kolumna": "m_netto_pln", "warunek": "f_transakcje > 2"}],
    )

    problemy = karty.kontrola_formatu(karta)

    assert "opis ma 1 zdań zamiast 3" in problemy
    assert "1 twierdzeń zamiast 3-6" in problemy
    assert "twierdzenie 1: kolumny 'm_netto_pln' nie ma w warunku" in problemy
    tematy = {tr["temat"] for tr in karty.zakazane_tematy(karta)}
    assert tematy == {"wiek", "styl życia", "dochód"}


def test_zakazane_tematy_nie_lapia_zwyklego_jezyka_zakupow():
    karta = _karta(jak_kupuje="Kupuje płytki premium i armaturę w salonie, z kodem WAKACJE15, za średnio 250 zł.")

    assert karty.zakazane_tematy(karta) == []


def test_liczby_w_tekscie_czyta_polski_i_angielski_zapis_pomija_kody():
    liczby = karty.liczby_w_tekscie("AOV 1 079,85 zł, wcześniej 1079.85 zł; kod WIOSNA20 w 74,7% zakupów (S9), 4 razy.")

    assert [(z, x, m) for z, x, m in liczby] == [
        ("1 079,85", 1079.85, 2),
        ("1079.85", 1079.85, 2),
        ("74,7", 74.7, 1),
        ("4", 4.0, 0),
    ]


def test_liczby_bez_zrodla_dopuszczaja_zaokraglenie_i_procent_z_ulamka():
    wejscie = {"profil": [{"segment": 38.157}], "medoidy": [{"cechy": {"udzial_esklepu": 0.809}}]}
    karta = _karta(jak_kupuje="Akcesoria to 38,2% wartości, e-sklep 80,9%, 2 zakupy, przerwa 100-120 dni.")

    bez_zrodla = karty.liczby_bez_zrodla(karta, wejscie)

    assert [b["liczba"] for b in bez_zrodla] == ["100", "120"]


def test_wejscie_segmentu_nie_zawiera_numerow_czlonkow_i_bierze_liczby_z_profilu():
    miary = {k: 10.0 for k in karty.MIARY_PROFILU} | {
        "czlonkowie": 2,
        "kanaly_pct": {k: 100 / 6 for k in karty.KANALY_POZYSKANIA},
    }
    kategorie = [[k, 100 / 7] for k in karty.KATEGORIE]
    profil_json = {
        "czlonkowie": 4,
        "segmenty": {"3": {"miary": miary, "kategorie": kategorie}},
        "wszyscy_z_segmentem": {"miary": miary, "kategorie": kategorie},
    }
    wiersz = {k: 0.25 for k in karty.KOLUMNY_WARUNKOW} | {
        "r_dni": 10,
        "f_transakcje": 2,
        "pozyskany_online": True,
        "karta_wykonawcy": False,
        "kanal_pozyskania": "salon",
    }
    t = pd.DataFrame([wiersz, wiersz], index=["C0000001", "C0000002"])
    historia = pd.DataFrame(
        {
            "id_czlonka": ["C0000001"],
            "data_czas": [pd.Timestamp("2025-04-15 16:23:00")],
            "kanal": ["salon"],
            "id_salonu": ["S01"],
            "wartosc_netto": [145.04],
            "kod_promocji": [None],
            "kategorie": ["plytki_standard 100.00; armatura 45.04"],
            "zwrot": [None],
            "data_zwrotu": [None],
        }
    )

    w = karty.wejscie_segmentu(3, profil_json, t, ["C0000001", "C0000002"], historia)
    tresc = karty.tresc_wejscia(w)

    assert "C000000" not in tresc
    assert w["udzial_w_zbiorze_pct"] == 50.0
    assert [m["klient"] for m in w["medoidy"]] == [1, 2]
    assert w["medoidy"][0]["zakupy"][0]["kategorie_netto_pln"] == {"plytki_standard": 100.0, "armatura": 45.04}
    assert w["medoidy"][1]["zakupy"] == []


def test_karta_segmentu_wysyla_polecenie_schemat_i_model():
    wyslane = {}

    def zapytaj(instrukcja, tresc, schemat, model, nazwa_schematu, wysilek):
        wyslane.update(instrukcja=instrukcja, tresc=tresc, schemat=schemat, model=model)
        return Odpowiedz(dane=_karta(), model=model, id_odpowiedzi="resp_1", tokeny_wejscia=1, tokeny_wyjscia=1)

    odp = karty.karta_segmentu({"segment": "S1"}, model="model-testowy", zapytaj=zapytaj)

    assert odp.dane["nazwa"] == "Kupujący akcesoria online"
    assert wyslane["model"] == "model-testowy"
    assert wyslane["schemat"] is karty.SCHEMAT
    assert "wieku, płci, stylu życia ani dochodzie" in wyslane["instrukcja"]
    assert wyslane["tresc"].startswith("Dane segmentu (JSON):")


def test_schemat_wymaga_wszystkich_pol_karty():
    assert set(karty.SCHEMAT["required"]) == {
        "nazwa",
        "opis",
        "jak_kupuje",
        "co_wysylac",
        "czego_nie_wysylac",
        "twierdzenia",
    }
    assert karty.SCHEMAT["properties"]["twierdzenia"]["items"]["properties"]["kolumna"]["enum"] == list(
        karty.KOLUMNY_WARUNKOW
    )
