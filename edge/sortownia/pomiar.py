"""Pomiar czasu odpowiedzi stacji: wysyła zdjęcia na `POST /inspect` jedno po drugim i mierzy czas po stronie klienta.

Działa w kontenerze stacji (tylko biblioteka standardowa i numpy), więc ten sam pomiar da się powtórzyć na mini-PC
przy linii, na prawdziwych zdjęciach z kamery:

    docker compose exec sortownia python -m edge.sortownia.pomiar --katalog /dane/proba --ile 500

Czas klienta = od wysłania pierwszego bajtu zdjęcia do odczytania całej odpowiedzi (z Grad-CAM w base64), przez HTTP
na tym samym komputerze. Czas serwera = nagłówek `X-Czas-Ms`. Zdjęcia czytamy z dysku przed pomiarem, a pierwsze
`--rozgrzewka` żądań nie wchodzi do wyników. Wynik: JSON z czasami każdego zdjęcia i podsumowaniem (mediana, p99,
maksimum) razem i osobno dla decyzji `przepusc` i `do_kontrolera`. Wyniki pomiaru zostają w magazynie stacji
(`/dane`), więc pomiar rób na stacji, której dane i tak nie idą jeszcze do produkcji, albo na osobnym katalogu danych.
"""

import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

BUDZET_MS = 300.0
TYPY = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


def wyslij(adres: str, tresc: bytes, typ: str, parametry: dict | None = None, czas_s: float = 30.0) -> dict:
    url = adres.rstrip("/") + "/inspect" + ("?" + urllib.parse.urlencode(parametry) if parametry else "")
    zadanie = urllib.request.Request(url, data=tresc, method="POST", headers={"Content-Type": typ})
    start = time.perf_counter()
    with urllib.request.urlopen(zadanie, timeout=czas_s) as odpowiedz:
        surowa = odpowiedz.read()
        czas_serwera = float(odpowiedz.headers.get("X-Czas-Ms", "nan"))
    czas_klienta = 1000 * (time.perf_counter() - start)
    wynik = json.loads(surowa)
    return {
        "decyzja": wynik["decyzja"],
        "klasa": wynik["klasa"],
        "p_ok": wynik["p_ok"],
        "gradcam": wynik["gradcam"] is not None,
        "bajty_odpowiedzi": len(surowa),
        "czas_klienta_ms": czas_klienta,
        "czas_serwera_ms": czas_serwera,
    }


def podsumuj(czasy: list[float]) -> dict:
    if not czasy:
        return {"zdjecia": 0}
    c = np.asarray(czasy)
    return {
        "zdjecia": len(c),
        "mediana_ms": float(np.median(c)),
        "p99_ms": float(np.quantile(c, 0.99)),
        "max_ms": float(c.max()),
    }


def zmierz(adres: str, pliki: list[Path], rozgrzewka: int = 20, parametry: dict[str, dict] | None = None) -> dict:
    """Wysyła `pliki` po kolei (najpierw `rozgrzewka` pierwszych bez zapisu czasu); wyniki i podsumowanie."""
    tresci = [(p, p.read_bytes(), TYPY[p.suffix.lower()]) for p in pliki]
    for p, tresc, typ in tresci[:rozgrzewka]:
        wyslij(adres, tresc, typ)
    zdjecia = []
    for p, tresc, typ in tresci:
        zdjecia.append({"plik": p.name, **wyslij(adres, tresc, typ, (parametry or {}).get(p.name))})
    podsumowanie = {"razem": podsumuj([z["czas_klienta_ms"] for z in zdjecia])}
    for decyzja in ("przepusc", "do_kontrolera"):
        grupa = [z for z in zdjecia if z["decyzja"] == decyzja]
        podsumowanie[decyzja] = podsumuj([z["czas_klienta_ms"] for z in grupa])
        podsumowanie[f"{decyzja}_serwer"] = podsumuj([z["czas_serwera_ms"] for z in grupa])
    podsumowanie["w_budzecie"] = all(
        v.get("p99_ms", 0) <= BUDZET_MS for k, v in podsumowanie.items() if isinstance(v, dict) and "_serwer" not in k
    )
    return {"adres": adres, "rozgrzewka": rozgrzewka, "budzet_ms": BUDZET_MS, "podsumowanie": podsumowanie} | {
        "zdjecia": zdjecia
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Pomiar czasu odpowiedzi stacji na sortowni (POST /inspect).")
    parser.add_argument("--adres", default="http://127.0.0.1:8104")
    parser.add_argument("--katalog", type=Path, required=True, help="katalog ze zdjęciami JPEG albo PNG")
    parser.add_argument("--lista", type=Path, help="plik z nazwami zdjęć z katalogu (po jednej w wierszu)")
    parser.add_argument("--ile", type=int, default=500)
    parser.add_argument("--rozgrzewka", type=int, default=20)
    parser.add_argument("--wynik", type=Path, help="zapis pełnego wyniku (JSON); bez tego tylko podsumowanie")
    a = parser.parse_args()
    if a.lista:
        pliki = [a.katalog / n.strip() for n in a.lista.read_text(encoding="utf-8").splitlines() if n.strip()]
    else:
        pliki = sorted(p for p in a.katalog.iterdir() if p.suffix.lower() in TYPY)
    wynik = zmierz(a.adres, pliki[: a.ile], a.rozgrzewka)
    if a.wynik:
        a.wynik.write_text(json.dumps(wynik, ensure_ascii=False) + "\n", encoding="utf-8")
    json.dump(wynik["podsumowanie"], sys.stdout, ensure_ascii=False, indent=1)
    print()


if __name__ == "__main__":
    main()
