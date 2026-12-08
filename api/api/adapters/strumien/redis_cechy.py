"""Redis z cechami zdarzeń ryzyka (biblioteka redis-py).

Adres bierzemy z `GLAZUREX_REDIS` (domyślnie redis://localhost:16379/0, port z `dev/strumien/compose.yaml`). Odpowiedzi
są tekstem (`decode_responses=True`). Klucze kontekstu ryzyko_bc mają przedrostek `ryzyko:`.
"""

import os

import redis

ADRES = os.environ.get("GLAZUREX_REDIS", "redis://localhost:16379/0")
PRZEDROSTEK = "ryzyko:"


def polacz(adres: str = ADRES) -> redis.Redis:
    r = redis.Redis.from_url(adres, decode_responses=True)
    try:
        r.ping()
    except redis.exceptions.ConnectionError as blad:
        raise RuntimeError(f"Redis pod {adres} nie odpowiada: uruchom `poetry run pypyr start_strumien`.") from blad
    return r


def wyczysc(r: redis.Redis, przedrostek: str = PRZEDROSTEK, paczka: int = 5_000) -> int:
    """Usuwa wszystkie klucze z przedrostkiem (stan cech i migawki grafu); zwraca ich liczbę."""
    usuniete = 0
    klucze = []
    for klucz in r.scan_iter(match=f"{przedrostek}*", count=paczka):
        klucze.append(klucz)
        if len(klucze) >= paczka:
            usuniete += r.unlink(*klucze)
            klucze = []
    if klucze:
        usuniete += r.unlink(*klucze)
    return usuniete
