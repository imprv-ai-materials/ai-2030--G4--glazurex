"""Locust: bramka płatności wysyła zdarzenia do POST /score (test obciążenia, docs/c2_latencja.md).

Uruchamia go `api/api/contexts_boundaries/ryzyko_bc/obciazenie.py` (`uruchom`), który podaje:
- `LOCUST_ZAPYTANIA`: plik JSONL z treścią zapytań (zdarzenia kwietnia 2026, kolejno, w kółko);
- `LOCUST_CZASY`: plik CSV, do którego po teście trafia czas każdego zapytania.
Każdy użytkownik wysyła 1 zapytanie na sekundę, więc 50 użytkowników to 50 zapytań na sekundę. Przebiegi 1 i 2
używały `constant_throughput(1)`; wszyscy użytkownicy startowali razem i zostawali w tej samej fazie, a losowe
opóźnienie na starcie (profil `rownomierny` przebiegu 2) tej fazy nie zmieniło. Od przebiegu 3 (`LOCUST_TAKT=staly`)
każdy użytkownik ma własny stały takt: wysyła o chwili start + faza + k sekund. `LOCUST_PROFIL` ustala fazę:
- `paczki`: faza 0 dla wszystkich, więc co sekundę przychodzi 50 zapytań naraz;
- `rownomierny`: użytkownik numer i ma fazę i / liczba użytkowników, więc przy 50 użytkownikach zapytanie przychodzi
  co 20 ms, jak zdarzenia z wielu niezależnych sklepów i bramek.
Czas mierzymy u klienta (`time.perf_counter`) wokół całego zapytania HTTP; obok zapisujemy czas obsługi w endpoincie
(`czas_ms`) i etapy oceny (`czasy_ms`), które zwraca API.
"""

import csv
import itertools
import json
import os
import random
import time

from locust import HttpUser, constant_throughput, events, task

ZAPYTANIA = [json.loads(linia) for linia in open(os.environ["LOCUST_ZAPYTANIA"], encoding="utf-8")]
PROFIL = os.environ.get("LOCUST_PROFIL", "paczki")
TAKT = os.environ.get("LOCUST_TAKT", "constant_throughput")
LICZBA_UZYTKOWNIKOW = int(os.environ.get("LOCUST_UZYTKOWNICY", "50"))
KOLEJNE = itertools.count()
UZYTKOWNICY = itertools.count()
CZASY: list[dict] = []
START = time.time() + 2.0  # wspólny początek taktu dla wszystkich użytkowników (od przebiegu 3)


class Bramka(HttpUser):
    def wait_time(self) -> float:
        if TAKT != "staly":
            return constant_throughput(1)(self)
        self.nastepne += 1.0
        return max(0.0, self.nastepne - time.time())

    def on_start(self) -> None:
        numer = next(UZYTKOWNICY)
        if TAKT == "staly":
            faza = (numer % LICZBA_UZYTKOWNIKOW) / LICZBA_UZYTKOWNIKOW if PROFIL == "rownomierny" else 0.0
            self.nastepne = START + faza
            time.sleep(max(0.0, self.nastepne - time.time()))
        elif PROFIL == "rownomierny":
            time.sleep(random.Random(numer).random())

    @task
    def score(self) -> None:
        zapytanie = ZAPYTANIA[next(KOLEJNE) % len(ZAPYTANIA)]
        start, t = time.time(), time.perf_counter()
        with self.client.post("/score", json=zapytanie, name="/score", catch_response=True) as odp:
            klient_ms = 1000 * (time.perf_counter() - t)
            wiersz = {
                "start": start,
                "klient_ms": klient_ms,
                "status": odp.status_code,
                "id": zapytanie["id_zdarzenia"],
            }
            wiersz["reguly"] = ";".join(zapytanie.get("reguly_trafione") or [])
            if odp.status_code == 200:
                d = odp.json()
                etapy = d.get("czasy_ms") or {}
                wiersz.update(
                    zrodlo=d["zrodlo"],
                    decyzja=d["decyzja"],
                    do_kolejki=d["do_kolejki"],
                    serwer_ms=d["czas_ms"],
                    **{f"{k}_ms": etapy.get(k) for k in ("cechy", "model", "decyzja", "powody")},
                )
            else:
                odp.failure(f"HTTP {odp.status_code}: {odp.text[:200]}")
            CZASY.append(wiersz)


@events.quitting.add_listener
def zapisz_czasy(environment, **_) -> None:
    pola = ["start", "klient_ms", "status", "id", "reguly", "zrodlo", "decyzja", "do_kolejki", "serwer_ms"]
    pola += [f"{k}_ms" for k in ("cechy", "model", "decyzja", "powody")]
    with open(os.environ["LOCUST_CZASY"], "w", newline="", encoding="utf-8") as plik:
        pisarz = csv.DictWriter(plik, fieldnames=pola)
        pisarz.writeheader()
        pisarz.writerows(CZASY)
