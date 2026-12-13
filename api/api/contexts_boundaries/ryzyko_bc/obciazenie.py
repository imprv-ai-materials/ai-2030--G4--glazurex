"""Test obciążenia POST /score (locust): 50 zapytań na sekundę przez 2 minuty, p50 i p99 (docs/c2_latencja.md).

Uruchomienie z katalogu głównego (Redis i Redpanda: `poetry run pypyr start_strumien`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie przygotuj
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie uruchom

`przygotuj`:
1. stan cech w Redis na 2026-04-01 00:00, czyli zaraz po odtworzonym Q1 2026 (`strumien/rozruch.py`; usuwa klucze
   `ryzyko:*`), i migawka grafu na tę chwilę (`strumien/graf_w_tle.py`);
2. treść zapytań: zdarzenia z 2026-04-01 – 2026-04-07 (czas lokalny) w kolejności czasu, z polami znanymi w chwili
   decyzji i z regułami RULES-22 bramki (`reguly_trafione`, tylko do trybu awaryjnego), zapisane w
   `dev/obciazenie/dane/zapytania.jsonl`; osobno `zapytania_awaryjne.jsonl`: zdarzenia tych dni, w których trafiła
   R05 albo R14, na przemian z tyloma samymi zdarzeniami bez nich.
Stan w Redis zostaje na 2026-04-01 00:00 przez cały test (API tylko czyta stan, a konsument strumienia nie działa),
więc późniejsze zdarzenia kwietnia nie widzą wcześniejszych zdarzeń kwietnia. Na czas odpowiedzi to nie wpływa.

`uruchom`: uvicorn z API na porcie 8111 (z rozgrzaniem modelu), locust bez interfejsu (`dev/obciazenie/locustfile.py`,
50 użytkowników po 1 zapytaniu na sekundę), potem podsumowanie czasów z każdego zapytania w
`wyniki_obciazenia.json` obok. Licznik kolejki dnia (`ryzyko:kolejka:*`) zeruje się przed każdym przebiegiem.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem:
- L1. Endpoint mieści się w 100 ms przy 50 zapytaniach na sekundę. Sprawdzian: 99. percentyl czasu odpowiedzi
  mierzonego u klienta (całe zapytanie HTTP) w przebiegu głównym (2 min). Próg: p99 ≥ 100 ms.
- L2. Test daje zakładane obciążenie. Sprawdzian: liczba zapytań i błędów HTTP w przebiegu głównym. Próg: mniej niż
  5 880 zapytań (49 na sekundę przez 120 s) albo choć jeden błąd.
- L3. Tryb awaryjny to wyjątek. Sprawdzian: odsetek odpowiedzi z reguł R05 i R14 w przebiegu głównym. Próg: 1% albo
  więcej.
- L4. Tryb awaryjny działa w żywym API. Sprawdzian: przebieg z opóźnieniem oceny 150 ms
  (`GLAZUREX_SCORE_OPOZNIENIE_MS`), 10 zapytań na sekundę przez 30 s, zapytania z `zapytania_awaryjne.jsonl`.
  Próg: choć jedna odpowiedź z modelu, bez `do_kolejki`, z blokadą bez R05 i R14 albo bez blokady mimo nich, albo p99
  czasu odpowiedzi ≥ 120 ms.

Przebieg 1 (`p1_*`): 1 proces uvicorn, pula 8 wątków, ocena spóźniona liczy się dalej, użytkownicy locusta w jednej
fazie, czyli 50 zapytań naraz co sekundę. Obalił L1 i L3 (docs/c2_latencja.md). Dopisane po przebiegu 1, przed
przebiegami 2 (`p2_*`): te same sprawdziany i progi, L1-L3 osobno dla każdego przebiegu bez opóźnienia i L4 dla
przebiegu z opóźnieniem. Przebiegi 2 mają pulę 2 wątków i przerywają ocenę, na którą endpoint już nie czeka:
- `p2_rownomierny_1proces`: 1 proces, zapytania rozłożone w sekundzie (profil `rownomierny` w locustfile);
- `p2_rownomierny_4procesy`: 4 procesy uvicorn, profil równomierny;
- `p2_paczki_4procesy`: 4 procesy, 50 zapytań naraz co sekundę jak w przebiegu 1;
- `p2_awaryjny`: 4 procesy, opóźnienie 150 ms, paczki, 10 użytkowników przez 30 s (L4).

Przebiegi 2 obaliły L1, L3 i L4, a rozkład zapytań w sekundzie pokazał, że profil `rownomierny` nie zadziałał
(`constant_throughput` trzymał wszystkich użytkowników w jednej fazie), więc wszystkie przebiegi 2 to paczki.
Dopisane po przebiegach 2, przed przebiegami 3 (`p3_*`): te same sprawdziany i progi; locust ze stałym taktem
(`LOCUST_TAKT=staly`, użytkownik i wysyła o chwili i / liczba użytkowników każdej sekundy przy profilu `rownomierny`,
wszyscy naraz przy `paczki`), API jak w przebiegach 2 (pula 2 wątków, przerywanie spóźnionych ocen):
- `p3_rownomierny_1proces`, `p3_rownomierny_4procesy`: zapytanie co 20 ms;
- `p3_paczki_8procesow`: 50 zapytań naraz co sekundę, 8 procesów uvicorn (czy więcej procesów wystarcza na paczki);
- `p3_awaryjny`: 4 procesy, opóźnienie 150 ms, profil równomierny, 10 użytkowników przez 30 s (L4).
"""

import argparse
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.strumien import redis_cechy as magazyn

KATALOG = Path(__file__).resolve().parent
KATALOG_DANYCH = KATALOG_GLOWNY / "dev" / "obciazenie" / "dane"
LOCUSTFILE = KATALOG_GLOWNY / "dev" / "obciazenie" / "locustfile.py"
SCIEZKA_ZAPYTAN = KATALOG_DANYCH / "zapytania.jsonl"
SCIEZKA_ZAPYTAN_AWARYJNYCH = KATALOG_DANYCH / "zapytania_awaryjne.jsonl"
SCIEZKA_WYNIKOW = KATALOG / "wyniki_obciazenia.json"
CHWILA_STANU = "2026-04-01 00:00:00"
KONIEC_ZDARZEN = "2026-04-08 00:00:00"
PORT = 8111
GLOWNY = {"uzytkownicy": 50, "czas": "2m", "sekundy": 120, "opoznienie_ms": 0, "zapytania": SCIEZKA_ZAPYTAN}
AWARYJNY = {
    "uzytkownicy": 10,
    "czas": "30s",
    "sekundy": 30,
    "opoznienie_ms": 150,
    "zapytania": SCIEZKA_ZAPYTAN_AWARYJNYCH,
}
PIERWSZY = {"procesy": 1, "watki": 8, "pomijaj_spoznione": False, "profil": "paczki"}
DRUGI = {"watki": 2, "pomijaj_spoznione": True}
PRZEBIEGI = {
    "p1_paczki_1proces": {**GLOWNY, **PIERWSZY},
    "p1_awaryjny": {**AWARYJNY, **PIERWSZY},
    "p2_rownomierny_1proces": {**GLOWNY, **DRUGI, "procesy": 1, "profil": "rownomierny"},
    "p2_rownomierny_4procesy": {**GLOWNY, **DRUGI, "procesy": 4, "profil": "rownomierny"},
    "p2_paczki_4procesy": {**GLOWNY, **DRUGI, "procesy": 4, "profil": "paczki"},
    "p2_awaryjny": {**AWARYJNY, **DRUGI, "procesy": 4, "profil": "paczki"},
    "p3_rownomierny_1proces": {**GLOWNY, **DRUGI, "procesy": 1, "profil": "rownomierny", "takt": "staly"},
    "p3_rownomierny_4procesy": {**GLOWNY, **DRUGI, "procesy": 4, "profil": "rownomierny", "takt": "staly"},
    "p3_paczki_8procesow": {**GLOWNY, **DRUGI, "procesy": 8, "profil": "paczki", "takt": "staly"},
    "p3_awaryjny": {**AWARYJNY, **DRUGI, "procesy": 4, "profil": "rownomierny", "takt": "staly"},
}
PROG_P99_MS, PROG_ZAPYTAN, PROG_AWARYJNYCH = 100.0, 5_880, 0.01
PROG_P99_AWARYJNY_MS = 120.0

ZAPYTANIE_POL_BRAMKI = """
SELECT r.id_zdarzenia, r.id_konta, coalesce(r.reguly_trafione, '') AS reguly_trafione
FROM ryzyko_zdarzenia r
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
"""
POLA_ZAPYTANIA = (
    "id_zdarzenia",
    "typ_zdarzenia",
    "data_czas_utc",
    "id_zrodla",
    "kwota_pln",
    "id_konta",
    "id_czlonka",
    "rodzaj_zdarzenia",
    "metoda_platnosci",
    "id_urzadzenia",
    "id_adresu_dostawy",
    "typ_adresu_dostawy",
    "id_karty",
    "zalozenie_konta",
    "konto_grafu",
    "zalozenie_konta_grafu",
    "reguly_trafione",
)


# ----------------------------------------------------------------------------- przygotowanie


def przygotuj(chwila: str = CHWILA_STANU, koniec: str = KONIEC_ZDARZEN) -> dict:
    """Stan cech i migawka grafu w Redis na `chwila` oraz zapytania ze zdarzeń z [chwila, koniec)."""
    from api.contexts_boundaries.ryzyko_bc.strumien.graf_w_tle import rozruch_grafu, zapisz_migawke
    from api.contexts_boundaries.ryzyko_bc.strumien.rozruch import rozruch
    from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import US, dolacz_pola_grafu, us, wiadomosci_cech

    r = magazyn.polacz()
    con = polacz()
    try:
        stan = rozruch(con, r, chwila, raport=True)
        graf = rozruch_grafu(con, chwila)
        s_us = us(chwila)
        zmiany = graf.migawka(s_us // US)
        zapisz_migawke(r, zmiany, s_us)
        zdarzenia = wiadomosci_cech(con, chwila, koniec)["zdarzenie"]
        dolacz_pola_grafu(con, zdarzenia, chwila, koniec)
        bramka = con.execute(ZAPYTANIE_POL_BRAMKI, {"od": chwila, "do": koniec}).df().set_index("id_zdarzenia")
    finally:
        con.close()
    zapytania = []
    for w in sorted(zdarzenia, key=lambda w: (w["czas"], w["id_zdarzenia"])):
        z = {k: w.get(k) for k in POLA_ZAPYTANIA if k not in ("id_konta", "reguly_trafione")}
        z["id_konta"] = bramka.at[w["id_zdarzenia"], "id_konta"]
        z["reguly_trafione"] = [x for x in bramka.at[w["id_zdarzenia"], "reguly_trafione"].split(";") if x]
        for k in ("zalozenie_konta", "zalozenie_konta_grafu"):
            z[k] = None if z[k] is None else str(z[k])[:10]
        z["id_konta"] = None if pd.isna(z["id_konta"]) else z["id_konta"]
        zapytania.append(z)
    awaryjne = [z for z in zapytania if {"R05", "R14"} & set(z["reguly_trafione"])]
    zwykle = [z for z in zapytania if not {"R05", "R14"} & set(z["reguly_trafione"])][: len(awaryjne)]
    przemiennie = [z for para in zip(awaryjne, zwykle) for z in para]
    KATALOG_DANYCH.mkdir(parents=True, exist_ok=True)
    for sciezka, lista in ((SCIEZKA_ZAPYTAN, zapytania), (SCIEZKA_ZAPYTAN_AWARYJNYCH, przemiennie)):
        sciezka.write_text("".join(json.dumps(z, ensure_ascii=False) + "\n" for z in lista), encoding="utf-8")
    wynik = {
        "chwila_stanu": chwila,
        "zdarzenia_od_do": [chwila, koniec],
        "rozruch": stan,
        "migawka_grafu": {"konta": len(zmiany[0]), "obiekty": len(zmiany[1])},
        "zapytania": len(zapytania),
        "zapytania_z_r05_r14": len(awaryjne),
        "zapytania_awaryjne": len(przemiennie),
    }
    _zapisz_wyniki("przygotowanie", wynik)
    return wynik


# ----------------------------------------------------------------------------- przebieg


def _czekaj_na_api(adres: str, proces: subprocess.Popen, limit_s: float = 120) -> None:
    start = time.monotonic()
    while time.monotonic() - start < limit_s:
        if proces.poll() is not None:
            raise RuntimeError(f"API zakończyło się kodem {proces.returncode}.")
        try:
            with urllib.request.urlopen(f"{adres}/openapi.json", timeout=1) as odp:
                if odp.status == 200:
                    return
        except OSError:
            time.sleep(0.5)
    raise TimeoutError("API nie wstało w 120 s.")


def uruchom(nazwa: str = "p2_rownomierny_4procesy") -> dict:
    """Przebieg `nazwa` z `PRZEBIEGI`: API, locust, podsumowanie czasów."""
    ustawienia = PRZEBIEGI[nazwa]
    if not ustawienia["zapytania"].exists():
        raise FileNotFoundError(
            "Brak zapytań: najpierw `python -m api.contexts_boundaries.ryzyko_bc.obciazenie przygotuj`."
        )
    r = magazyn.polacz()
    for klucz in r.scan_iter(match="ryzyko:kolejka:*"):
        r.delete(klucz)
    adres = f"http://127.0.0.1:{PORT}"
    bin_ = Path(sys.executable).parent
    env = {
        **os.environ,
        "PYTHONPATH": str(KATALOG_GLOWNY / "api"),
        "INNGEST_DEV": "1",
        "GLAZUREX_SCORE_ROZGRZEJ": "1",
        "GLAZUREX_SCORE_OPOZNIENIE_MS": str(ustawienia["opoznienie_ms"]),
        "GLAZUREX_SCORE_WATKI": str(ustawienia["watki"]),
        "GLAZUREX_SCORE_POMIJAJ_SPOZNIONE": "1" if ustawienia["pomijaj_spoznione"] else "0",
    }
    api = subprocess.Popen(
        [
            str(bin_ / "uvicorn"),
            "api.main:app",
            "--app-dir",
            "api",
            "--host",
            "127.0.0.1",
            "--port",
            str(PORT),
            "--workers",
            str(ustawienia["procesy"]),
            "--log-level",
            "warning",
            "--no-access-log",
        ],
        cwd=KATALOG_GLOWNY,
        env=env,
    )
    czasy = KATALOG_DANYCH / f"czasy_{nazwa}.csv"
    try:
        _czekaj_na_api(adres, api)
        time.sleep(5 * ustawienia["procesy"])  # każdy proces rozgrzewa model osobno
        locust = subprocess.run(
            [
                str(bin_ / "locust"),
                "-f",
                str(LOCUSTFILE),
                "--headless",
                "-u",
                str(ustawienia["uzytkownicy"]),
                "-r",
                str(ustawienia["uzytkownicy"]),
                "-t",
                ustawienia["czas"],
                "--host",
                adres,
                "--csv",
                str(KATALOG_DANYCH / f"locust_{nazwa}"),
                "--only-summary",
                "--stop-timeout",
                "5",
            ],
            cwd=KATALOG_GLOWNY,
            env={
                **env,
                "LOCUST_ZAPYTANIA": str(ustawienia["zapytania"]),
                "LOCUST_CZASY": str(czasy),
                "LOCUST_PROFIL": ustawienia["profil"],
                "LOCUST_TAKT": ustawienia.get("takt", "constant_throughput"),
                "LOCUST_UZYTKOWNICY": str(ustawienia["uzytkownicy"]),
            },
            check=False,
        )
    finally:
        api.terminate()
        api.wait(timeout=30)
    wynik = podsumuj(nazwa, czasy)
    wynik["locust_kod_wyjscia"] = locust.returncode
    _zapisz_wyniki(nazwa, wynik)
    return wynik


# ----------------------------------------------------------------------------- podsumowanie


def _percentyle(x: np.ndarray) -> dict:
    return {
        "p50": round(float(np.percentile(x, 50)), 2),
        "p90": round(float(np.percentile(x, 90)), 2),
        "p95": round(float(np.percentile(x, 95)), 2),
        "p99": round(float(np.percentile(x, 99)), 2),
        "max": round(float(x.max()), 2),
        "srednia": round(float(x.mean()), 2),
    }


def podsumuj(nazwa: str, sciezka_czasow: Path) -> dict:
    """Czasy z każdego zapytania (zapisane przez locustfile) i statystyki locusta -> liczby do raportu."""
    df = pd.read_csv(sciezka_czasow)
    ok = df[df["status"] == 200]
    czas_s = df["start"].max() - df["start"].min()
    wynik = {
        "ustawienia": {
            k: (v.relative_to(KATALOG_GLOWNY).as_posix() if isinstance(v, Path) else v)
            for k, v in PRZEBIEGI[nazwa].items()
        },
        "zapytania": int(len(df)),
        "bledy_http": int((df["status"] != 200).sum()),
        "czas_trwania_s": round(float(czas_s), 1),
        "zapytan_na_sekunde": round(float(len(df) / czas_s), 2) if czas_s > 0 else None,
        "klient_ms": _percentyle(df["klient_ms"].to_numpy()),
        "serwer_ms": _percentyle(ok["serwer_ms"].dropna().to_numpy()),
        "zrodlo": {k: int(v) for k, v in ok["zrodlo"].value_counts().items()},
        "decyzja": {k: int(v) for k, v in ok["decyzja"].value_counts().items()},
        "do_kolejki": int(ok["do_kolejki"].sum()),
        "awaryjne_pct": round(float((ok["zrodlo"] != "model").mean() * 100), 3),
        # ile zapytań wyszło w każdej dziesiątej części sekundy (paczki: prawie wszystkie w pierwszej)
        "zapytania_w_czesciach_sekundy": np.histogram((df["start"] - df["start"].min()) % 1.0, bins=10, range=(0, 1))[
            0
        ].tolist(),
    }
    z_modelu = ok[ok["zrodlo"] == "model"]
    if len(z_modelu):
        wynik["etapy_ms_p50_p99"] = {
            k: [round(float(np.percentile(z_modelu[k], q)), 2) for q in (50, 99)]
            for k in ("cechy_ms", "model_ms", "decyzja_ms", "powody_ms")
        }
    awaryjne = ok[ok["zrodlo"] != "model"]
    if len(awaryjne):
        r05_r14 = awaryjne["reguly"].fillna("").str.contains("R05|R14")
        wynik["awaryjne"] = {
            "z_r05_r14": int(r05_r14.sum()),
            "blokada_przy_r05_r14": int(((awaryjne["decyzja"] == "blokada") & r05_r14).sum()),
            "blokada_bez_r05_r14": int(((awaryjne["decyzja"] == "blokada") & ~r05_r14).sum()),
            "bez_do_kolejki": int((~awaryjne["do_kolejki"].astype(bool)).sum()),
        }
    statystyki = KATALOG_DANYCH / f"locust_{nazwa}_stats.csv"
    if statystyki.exists():
        s = pd.read_csv(statystyki)
        w = s[s["Name"] == "/score"].iloc[0]
        wynik["locust"] = {
            "zapytania": int(w["Request Count"]),
            "bledy": int(w["Failure Count"]),
            "p50_ms": float(w["50%"]),
            "p99_ms": float(w["99%"]),
            "zapytan_na_sekunde": round(float(w["Requests/s"]), 2),
        }
    return wynik


def _sprawdziany_glowne(g: dict) -> dict:
    return {
        "L1": {"p99_ms": g["klient_ms"]["p99"], "prog": PROG_P99_MS, "obalil": g["klient_ms"]["p99"] >= PROG_P99_MS},
        "L2": {
            "zapytania": g["zapytania"],
            "bledy_http": g["bledy_http"],
            "obalil": g["zapytania"] < PROG_ZAPYTAN or g["bledy_http"] > 0,
        },
        "L3": {"awaryjne_pct": g["awaryjne_pct"], "obalil": g["awaryjne_pct"] >= 100 * PROG_AWARYJNYCH},
    }


def _sprawdzian_awaryjny(a: dict) -> dict:
    aw = a.get("awaryjne", {})
    z_modelu = a["zrodlo"].get("model", 0)
    ok = a["zapytania"] - a["bledy_http"]
    bez_blokady_mimo = aw.get("z_r05_r14", 0) - aw.get("blokada_przy_r05_r14", 0)
    return {
        "L4": {
            "zapytania": a["zapytania"],
            "z_modelu": z_modelu,
            "z_r05_r14": aw.get("z_r05_r14", 0),
            "blokada_bez_r05_r14": aw.get("blokada_bez_r05_r14", 0),
            "bez_blokady_mimo_r05_r14": bez_blokady_mimo,
            "bez_do_kolejki": aw.get("bez_do_kolejki", 0),
            "p99_ms": a["klient_ms"]["p99"],
            "obalil": bool(
                z_modelu > 0
                or ok == 0
                or aw.get("blokada_bez_r05_r14", 0) > 0
                or bez_blokady_mimo > 0
                or aw.get("bez_do_kolejki", 0) > 0
                or a["klient_ms"]["p99"] >= PROG_P99_AWARYJNY_MS
                or a["bledy_http"] > 0
            ),
        }
    }


def sprawdziany(wyniki: dict) -> dict:
    """L1-L3 dla każdego przebiegu bez opóźnienia, L4 dla przebiegu z opóźnieniem; klucz: przebieg."""
    s = {}
    for nazwa, w in wyniki.items():
        if nazwa not in PRZEBIEGI:
            continue
        s[nazwa] = _sprawdzian_awaryjny(w) if PRZEBIEGI[nazwa]["opoznienie_ms"] else _sprawdziany_glowne(w)
        for v in s[nazwa].values():
            v["obalil"] = bool(v["obalil"])
            v["werdykt"] = "obalił" if v["obalil"] else "nie obalił"
    return s


def podsumuj_wszystkie() -> dict:
    """Podsumowanie każdego przebiegu od nowa z zapisanych czasów (bez powtarzania testu)."""
    wyniki = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))
    for nazwa in PRZEBIEGI:
        czasy = KATALOG_DANYCH / f"czasy_{nazwa}.csv"
        if czasy.exists():
            wyniki[nazwa] = {**wyniki.get(nazwa, {}), **podsumuj(nazwa, czasy)}
    wyniki["sprawdziany"] = sprawdziany(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return wyniki


def przyklady(n: int = 500) -> dict:
    """Odpowiedzi prawdziwego modelu dla pierwszych `n` zapytań (bez rezerwacji kolejki).

    Przykłady: dla każdej decyzji zdarzenie z najwyższym p i do tego zdarzenie z najniższym p.
    """
    from api.contexts_boundaries.ryzyko_bc.ocena import Ocena, ZdarzenieDoOceny

    ocena = Ocena(magazyn.polacz())
    zapytania = [json.loads(linia) for linia in SCIEZKA_ZAPYTAN.read_text(encoding="utf-8").splitlines()[:n]]
    odpowiedzi = [ocena.ocen(ZdarzenieDoOceny(**z)) for z in zapytania]
    odpowiedzi.sort(key=lambda o: -o["p"])
    wybrane = [
        next(o for o in odpowiedzi if o["decyzja"] == d)
        for d in ("blokada", "kolejka", "przepusc")
        if any(o["decyzja"] == d for o in odpowiedzi)
    ]
    wybrane.append(odpowiedzi[-1])
    wynik = {
        "zapytania": n,
        "decyzje": {d: sum(o["decyzja"] == d for o in odpowiedzi) for d in ("blokada", "kolejka", "przepusc")},
        "przyklady": [
            {k: o[k] for k in ("id_zdarzenia", "decyzja", "p", "progi", "powody", "wersja_modelu")} for o in wybrane
        ],
    }
    _zapisz_wyniki("przyklady", wynik)
    return wynik


def _zapisz_wyniki(klucz: str, wartosc: dict) -> None:
    wyniki = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8")) if SCIEZKA_WYNIKOW.exists() else {}
    wyniki[klucz] = wartosc
    wyniki["sprawdziany"] = sprawdziany(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Test obciążenia POST /score.")
    parser.add_argument("krok", choices=("przygotuj", "uruchom", "wszystko", "podsumuj", "przyklady"))
    parser.add_argument("--przebieg", action="append", choices=list(PRZEBIEGI), help="domyślnie wszystkie p3_*")
    argumenty = parser.parse_args()
    if argumenty.krok in ("przygotuj", "wszystko"):
        print(json.dumps(przygotuj(), ensure_ascii=False, default=str), flush=True)
    if argumenty.krok in ("uruchom", "wszystko"):
        for nazwa in argumenty.przebieg or [n for n in PRZEBIEGI if n.startswith("p3_")]:
            print(json.dumps({nazwa: uruchom(nazwa)}, ensure_ascii=False, indent=1), flush=True)
        print(json.dumps(json.loads(SCIEZKA_WYNIKOW.read_text())["sprawdziany"], ensure_ascii=False), flush=True)
    if argumenty.krok == "podsumuj":
        print(json.dumps(podsumuj_wszystkie()["sprawdziany"], ensure_ascii=False), flush=True)
    if argumenty.krok == "przyklady":
        print(json.dumps(przyklady(), ensure_ascii=False, indent=1, default=str), flush=True)


if __name__ == "__main__":
    main()
