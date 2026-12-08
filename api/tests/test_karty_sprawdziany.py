import pandas as pd

from api.ai.segmentacja import karty
from api.ai.segmentacja.evals.karty_sprawdziany import ocen


def _karta(nazwa: str, warunki: list[str], opis_liczba: str = "") -> dict:
    return {
        "nazwa": nazwa,
        "opis": f"Pierwsze zdanie{opis_liczba}. Drugie zdanie. Trzecie zdanie.",
        "jak_kupuje": "Kupuje.",
        "co_wysylac": ["coś"],
        "czego_nie_wysylac": ["nic"],
        "twierdzenia": [{"tresc": "Twierdzenie.", "kolumna": w.split()[0], "warunek": w} for w in warunki],
    }


def test_ocen_liczy_pokrycie_iloraz_i_rozpoznawalnosc():
    # Segment 0: e-sklep (3 z 4 członków > 0.5), segment 1: salon; szum (-1) też liczy się do „poza segmentem”.
    t = pd.DataFrame(
        {
            "segment": [0, 0, 0, 0, 1, 1, 1, 1, -1],
            "udzial_esklepu": [0.9, 0.8, 0.7, 0.1, 0.0, 0.0, 0.2, 0.9, 0.0],
            "karta_wykonawcy": [False] * 9,
        }
    )
    wejscia = {0: {"profil": [{"segment": 75.0}]}, 1: {"profil": []}}
    plik = {
        "wersja_polecenia": "test",
        "model": "m",
        "modele_w_odpowiedziach": ["m"],
        "t0": "2026-09-30",
        "karty": [
            {
                "segment": 0,
                "wejscie_sha256": karty.sha256(karty.tresc_wejscia(wejscia[0])),
                "karta": _karta(
                    "Online", ["udzial_esklepu > 0.5", "karta_wykonawcy == false", "udzial_esklepu > 0.85"], " 75"
                ),
            },
            {
                "segment": 1,
                "wejscie_sha256": "inna",
                "karta": _karta("Salon", ["udzial_esklepu < 0.5", "karta_wykonawcy == false", "udzial_esklepu < 0.1"],
                                " 999"),
            },
        ],
    }  # fmt: skip

    w = ocen(plik, t, wejscia)

    tw = w["karty"][0]["twierdzenia"]
    assert tw[0]["w_segmencie_pct"] == 75.0
    assert tw[0]["poza_segmentem_pct"] == 20.0  # 1 z 5 (segment 1 i szum)
    assert (tw[0]["obalil_3"], tw[0]["obalil_4"]) == (False, False)
    assert (tw[1]["obalil_3"], tw[1]["obalil_4"]) == (False, True)  # wszyscy bez karty wykonawcy: iloraz 1
    assert (tw[2]["obalil_3"], tw[2]["obalil_4"]) == (True, True)  # 25% w segmencie, 20% poza: iloraz 1,25
    assert w["karty"][0]["rozpoznawalnosc"]["obalil"] is False
    assert w["sprawdziany"]["6_liczby_ze_zrodla"]["liczby_bez_zrodla"] == 1  # 999 nie ma w danych segmentu 1
    assert w["wejscia_zgodne_z_zapisanymi_sha256"] == "1 z 2"
    assert w["metryka"]["twierdzenia"] == 6
