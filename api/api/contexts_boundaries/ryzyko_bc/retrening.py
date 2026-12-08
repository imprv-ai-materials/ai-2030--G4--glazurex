"""Comiesięczny retrening modelu nadużyć (funkcja Inngest `naduzycia-retrening-miesieczny`, 1. dnia miesiąca).

Przepis retreningu należy do wersji `ai/fraud_model/versions/v4_retrening` (zdarzenia starsze niż 120 dni, etykiety
i decyzje analityków „oszustwo” sprzed dnia retreningu). Tu jest tylko to, co należy do kontekstu: który dzień
retreningu T wypada teraz i uruchomienie wersji w osobnym procesie (LightGBM i PyTorch nie mogą liczyć w jednym
procesie, a uczenie nie powinno zajmować pamięci API).

Dane kończą się w dniu eksportu (2026-09-30), więc T to pierwszy dzień bieżącego miesiąca, ale nie później niż
pierwszy dzień miesiąca po ostatnim dniu danych: dziś (grudzień 2026) to 2026-10-01. Model z retreningu nie staje się
sam aktywny: aktywną wersję wybiera `ai/fraud_model/current.yaml` (decyzja właściciela po ocenie, docs/c2_kolejka.md).
"""

import json
import os
import subprocess
import sys
from datetime import date, timedelta

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz

WERSJA_RETRENINGU = "v4_retrening"
MODUL = f"api.ai.fraud_model.versions.{WERSJA_RETRENINGU}.model"
LOKALNY = "timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')"


def koniec_danych(con=None) -> date:
    """Ostatni lokalny dzień ze zdarzeniami ryzyka (dzień eksportu)."""
    wlasne = con is None
    con = con or polacz()
    try:
        return con.execute(f"SELECT max({LOKALNY})::DATE FROM ryzyko_zdarzenia").fetchone()[0]
    finally:
        if wlasne:
            con.close()


def dzien_retreningu(dzis: date, koniec: date, miesiac: str | None = None) -> date:
    """T: 1. dzień miesiąca `miesiac` (RRRR-MM) albo bieżącego, nie później niż 1. dzień po miesiącu końca danych."""
    if miesiac:
        t = date.fromisoformat(f"{miesiac}-01")
    else:
        t = dzis.replace(day=1)
    najpozniej = (koniec.replace(day=1) + timedelta(days=32)).replace(day=1)
    return min(t, najpozniej)


def retrenuj(t: date, nadpisz: bool = False) -> dict:
    """Retrening wersji w osobnym procesie; zwraca opis modelu z artefakty.json (bez szczegółów uczenia)."""
    sciezka_api = str(KATALOG_GLOWNY / "api")
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in (sciezka_api, os.environ.get("PYTHONPATH")) if p)}
    polecenie = [sys.executable, "-m", MODUL, "--miesiac", t.strftime("%Y-%m")] + (["--nadpisz"] if nadpisz else [])
    wynik = subprocess.run(polecenie, cwd=KATALOG_GLOWNY, env=env, check=True, capture_output=True, text=True)
    return json.loads(wynik.stdout.strip().splitlines()[-1])


def uruchom(dane: dict | None = None, dzis: date | None = None) -> dict:
    """Wejście funkcji Inngest i wiersza poleceń: `{"miesiac": "RRRR-MM", "nadpisz": false}`, oba opcjonalne."""
    dane = dane or {}
    from api.contexts_boundaries.ryzyko_bc.kolejka import teraz_lokalnie

    dzis = dzis or teraz_lokalnie().date()
    koniec = koniec_danych()
    t = dzien_retreningu(dzis, koniec, dane.get("miesiac"))
    opis = retrenuj(t, bool(dane.get("nadpisz", False)))
    return {
        "wersja": WERSJA_RETRENINGU,
        "dzien_uruchomienia": str(dzis),
        "koniec_danych": str(koniec),
        **opis,
    }


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Comiesięczny retrening modelu nadużyć (bez Inngest).")
    parser.add_argument("--miesiac", help="RRRR-MM; domyślnie bieżący, ograniczony do końca danych")
    parser.add_argument("--nadpisz", action="store_true")
    argumenty = parser.parse_args()
    print(json.dumps(uruchom({"miesiac": argumenty.miesiac, "nadpisz": argumenty.nadpisz}), ensure_ascii=False))


if __name__ == "__main__":
    main()
