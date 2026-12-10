"""Zero-shot liczenie palet (docs/c4_zero_shot.md): wysyłka bez API (podstawiony model) i miary oceny."""

import json

import numpy as np
import pandas as pd
import pytest

from api.adapters.llm.openai_json import Odpowiedz, wiadomosc_z_obrazem
from api.ai.detektor_dok.zero_shot import liczenie_vlm as lv
from api.ai.detektor_dok.zero_shot import ocena


def test_wiadomosc_z_obrazem_ma_tekst_i_obraz_base64():
    wiadomosc = wiadomosc_z_obrazem("Policz.", b"\xff\xd8\xff", "high")
    tresc = wiadomosc[0]["content"]
    assert wiadomosc[0]["role"] == "user"
    assert tresc[0] == {"type": "input_text", "text": "Policz."}
    assert tresc[1]["image_url"] == "data:image/jpeg;base64,/9j/"
    assert tresc[1]["detail"] == "high"


def test_przebieg_wznawia_sie_od_brakujacych_klatek(tmp_path, monkeypatch):
    monkeypatch.setattr(lv.wideo, "wczytaj_bajty", lambda sciezka: b"jpeg")
    wywolania = []

    def zapytaj(instrukcja, tresc, schemat, model, nazwa, wysilek, klient_openai=None):
        wywolania.append(tresc)
        return Odpowiedz(
            dane={"palety": 2, "kartony": 3},
            model=model,
            id_odpowiedzi="r",
            tokeny_wejscia=10,
            tokeny_wyjscia=5,
            tokeny_rozumowania=4,
        )

    klatki = [f"data/wideo/klatki_v1/V1-00{i}.jpg" for i in (1, 2, 3)]
    raport = lv.uruchom_przebieg(1, klatki[:2], None, tmp_path, zapytaj)
    assert raport["nowe"] == 2 and not raport["bledy"]
    raport = lv.uruchom_przebieg(1, klatki, None, tmp_path, zapytaj)
    assert raport["juz_gotowe"] == 2 and raport["nowe"] == 1
    assert len(wywolania) == 3
    wiersze = lv.wczytaj_przebieg(1, tmp_path)
    assert sorted(w["plik"] for w in wiersze) == ["V1-001.jpg", "V1-002.jpg", "V1-003.jpg"]
    assert wiersze[0]["palety"] == 2 and wiersze[0]["tokeny_rozumowania"] == 4 and wiersze[0]["model"] == lv.MODEL


def test_blad_api_nie_zapisuje_klatki(tmp_path, monkeypatch):
    monkeypatch.setattr(lv.wideo, "wczytaj_bajty", lambda sciezka: b"jpeg")
    monkeypatch.setattr(lv.time, "sleep", lambda s: None)

    def zapytaj(*a, **k):
        raise RuntimeError("brak sieci")

    raport = lv.uruchom_przebieg(1, ["data/wideo/klatki_v1/V1-001.jpg"], None, tmp_path, zapytaj)
    assert raport["nowe"] == 0 and len(raport["bledy"]) == 1
    assert lv.wczytaj_przebieg(1, tmp_path) == []


def test_zmiana_polecenia_wymaga_nowej_wersji(tmp_path, monkeypatch):
    lv.sprawdz_konfiguracje(tmp_path)
    lv.sprawdz_konfiguracje(tmp_path)
    monkeypatch.setattr(lv, "POLECENIE", "Inne polecenie.")
    with pytest.raises(RuntimeError, match="polecenie"):
        lv.sprawdz_konfiguracje(tmp_path)
    zapisana = json.loads((tmp_path / "konfiguracja.json").read_text(encoding="utf-8"))
    assert zapisana["model"] == lv.MODEL


@pytest.fixture
def ramka():
    prawdziwe = pd.DataFrame(
        {
            "plik": ["a.jpg", "b.jpg", "c.jpg", "d.jpg"],
            "palety": [1, 2, 3, 10],
            "kartony": [0, 1, 1, 8],
            "obiektow": [1, 3, 4, 18],
            "gestosc": ["<=5", "<=5", "<=5", ">15"],
        }
    )
    odpowiedzi = [
        {
            "plik": p,
            "palety": pa,
            "kartony": k,
            "czas_s": 1.0,
            "proby": 1,
            "model": "m",
            "tokeny_wejscia": 100,
            "tokeny_z_cache": 0,
            "tokeny_wyjscia": 20,
            "tokeny_rozumowania": 10,
        }
        for p, pa, k in [("a.jpg", 1, 0), ("b.jpg", 2, 3), ("c.jpg", 4, 1), ("d.jpg", 12, 2)]
    ]
    return ocena.linia_bazowa(ocena.zestaw(prawdziwe, odpowiedzi))


def test_bledy_i_linia_bazowa_bez_ocenianej_klatki(ramka):
    assert list(ramka["blad_obiektow"]) == [0, 2, 1, -4]
    # Klatka a: mediana palet z b i c (2 i 3) = 2,5; klatka d jest sama w przedziale, więc nie ma linii bazowej.
    assert ramka.loc[0, "palety_bazowa"] == pytest.approx(2.5)
    assert np.isnan(ramka.loc[3, "palety_bazowa"])
    m = ocena.miary(ramka).set_index("gestosc")
    assert m.loc["<=5", "mae_obiekty"] == pytest.approx(1.0)
    assert m.loc["<=5", "trafione_dokladnie"] == 1
    assert m.loc[">15", "wiecej_palet_mniej_kartonow"] == 1
    assert m.loc["razem", "mae_wzgledny_obiekty"] == pytest.approx(7 / 26)


def test_koszt_bez_cen_nie_policzony_a_z_cenami_policzony(ramka):
    bez = ocena.koszt(ramka, {"model": lv.MODEL, "cena_wejscia_za_mln": None})
    assert not bez["policzono"] and bez["tokeny_wejscia"] == 400 and bez["tokeny_wyjscia"] == 80
    cennik = {
        "model": lv.MODEL,
        "waluta": "USD",
        "cena_wejscia_za_mln": 1.0,
        "cena_wejscia_z_cache_za_mln": 0.1,
        "cena_wyjscia_za_mln": 10.0,
    }
    z_cenami = ocena.koszt(ramka, cennik)
    assert z_cenami["koszt_razem"] == pytest.approx((400 * 1.0 + 80 * 10.0) / 1e6)
    assert z_cenami["koszt_na_klatke"] == pytest.approx(z_cenami["koszt_razem"] / 4)


def test_spearman_permutacje():
    x = np.arange(30)
    assert ocena.spearman_permutacje(x, x, permutacje=500)["p"] < 0.01
    stala = ocena.spearman_permutacje(x, np.zeros(30), permutacje=10)
    assert stala["p"] == 1.0 and np.isnan(stala["rho"])
