"""Stacja wizyjna na sortowni (`edge/sortownia/`) widziana z serwera: REST przez `urllib`, bez dodatkowych bibliotek.

Adresy stacji: `GLAZUREX_STACJE_SORTOWNI` (po przecinku, np. `http://sortownia-l1:8104,http://sortownia-l2:8104`).
Wspólny token punktów `/sync/*`: `GLAZUREX_SORTOWNIA_TOKEN` (ten sam co na stacjach; puste = bez tokenu). Brak sieci
albo wyłączona stacja to `BrakPolaczenia`, a nie błąd programu: synchronizacja spróbuje przy następnym uruchomieniu.
"""

import json
import os
import socket
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


class BrakPolaczenia(ConnectionError):
    """Stacja nie odpowiada (brak sieci, stacja wyłączona, przekroczony czas)."""


class BladStacji(RuntimeError):
    """Stacja odpowiedziała błędem HTTP (`status`: kod HTTP, `szczegol`: pole `detail` odpowiedzi, gdy było)."""

    def __init__(self, komunikat: str, status: int | None = None, szczegol: str | None = None) -> None:
        super().__init__(komunikat)
        self.status, self.szczegol = status, szczegol


def adresy_stacji() -> list[str]:
    return [a.strip().rstrip("/") for a in os.environ.get("GLAZUREX_STACJE_SORTOWNI", "").split(",") if a.strip()]


class KlientStacji:
    def __init__(self, adres: str, token: str | None = None, czas_s: float = 15.0) -> None:
        self.adres = adres.rstrip("/")
        self.token = token if token is not None else (os.environ.get("GLAZUREX_SORTOWNIA_TOKEN") or None)
        self.czas_s = czas_s

    def _zapytanie(self, metoda: str, sciezka: str, dane: Any = None, parametry: dict | None = None) -> bytes:
        url = self.adres + sciezka + ("?" + urllib.parse.urlencode(parametry) if parametry else "")
        naglowki = {"Content-Type": "application/json"} | ({"X-Token": self.token} if self.token else {})
        tresc = None if dane is None else json.dumps(dane).encode("utf-8")
        zadanie = urllib.request.Request(url, data=tresc, method=metoda, headers=naglowki)
        try:
            with urllib.request.urlopen(zadanie, timeout=self.czas_s) as odpowiedz:
                return odpowiedz.read()
        except urllib.error.HTTPError as blad:
            tresc = blad.read().decode(errors="replace")
            try:
                szczegol = json.loads(tresc).get("detail")
            except (ValueError, AttributeError):
                szczegol = None
            raise BladStacji(
                f"{metoda} {url}: {blad.code} {tresc[:300]}",
                status=blad.code,
                szczegol=szczegol if isinstance(szczegol, str) else None,
            ) from blad
        except (urllib.error.URLError, socket.timeout, ConnectionError, OSError) as blad:
            raise BrakPolaczenia(f"{self.adres}: {getattr(blad, 'reason', blad)}") from blad

    def zdrowie(self) -> dict:
        return json.loads(self._zapytanie("GET", "/health"))

    def oczekujace(self, limit: int = 200) -> list[dict]:
        return json.loads(self._zapytanie("GET", "/sync/oczekujace", parametry={"limit": limit}))

    def plik(self, id_wyniku: str, rodzaj: str = "zdjecie") -> bytes:
        return self._zapytanie("GET", f"/sync/plik/{urllib.parse.quote(id_wyniku)}/{rodzaj}")

    def potwierdz(self, ids: list[str]) -> int:
        return int(json.loads(self._zapytanie("POST", "/sync/potwierdz", {"id": ids}))["potwierdzone"])
