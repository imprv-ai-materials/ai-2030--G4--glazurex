"""Moduły przy dokach (`edge/dok/`) widziane z serwera: ten sam REST co stacje na sortowni, inne zmienne środowiskowe.

Adresy modułów: `GLAZUREX_MODULY_DOKOW` (po przecinku, np. `http://dok-modul-1:8105,http://dok-modul-2:8105`).
Wspólny token punktów `/sync/*`: `GLAZUREX_DOK_TOKEN` (ten sam co na modułach; puste = bez tokenu). Brak sieci albo
wyłączony moduł to `BrakPolaczenia`, a nie błąd programu: synchronizacja spróbuje przy następnym uruchomieniu.
"""

import json
import os
import urllib.parse

from api.adapters.sortownia.klient import BladStacji, BrakPolaczenia, KlientStacji

__all__ = ["BladStacji", "BrakPolaczenia", "KlientModulu", "adresy_modulow"]


def adresy_modulow() -> list[str]:
    return [a.strip().rstrip("/") for a in os.environ.get("GLAZUREX_MODULY_DOKOW", "").split(",") if a.strip()]


class KlientModulu(KlientStacji):
    """`/health`, `/sync/oczekujace`, `/sync/plik/{id}/{rodzaj}`, `/sync/potwierdz` modułu przy doku."""

    def __init__(self, adres: str, token: str | None = None, czas_s: float = 30.0) -> None:
        super().__init__(adres, token if token is not None else (os.environ.get("GLAZUREX_DOK_TOKEN") or None), czas_s)

    # --- ekran przy doku (API panelu) ---

    def operacje(self, limit: int = 200) -> list[dict]:
        return json.loads(self._zapytanie("GET", "/operacje", parametry={"limit": limit}))

    def operacja(self, nr_operacji: str) -> dict:
        return json.loads(self._zapytanie("GET", f"/operacje/{urllib.parse.quote(nr_operacji)}"))

    def podglad(self, nr_operacji: str) -> bytes:
        return self._zapytanie("GET", f"/operacje/{urllib.parse.quote(nr_operacji)}/podglad")

    def korekta(self, nr_operacji: str, dane: dict) -> dict:
        return json.loads(self._zapytanie("POST", f"/operacje/{urllib.parse.quote(nr_operacji)}/korekta", dane))

    def powody_korekty(self) -> dict:
        return json.loads(self._zapytanie("GET", "/powody-korekty"))

    # --- synchronizacja korekt i paczek do dogrywania ---

    def korekty_oczekujace(self, limit: int = 20) -> list[dict]:
        return json.loads(self._zapytanie("GET", "/sync/korekty", parametry={"limit": limit}))

    def plik_paczki(self, id_korekty: int, nazwa: str) -> bytes:
        return self._zapytanie("GET", f"/sync/paczka/{int(id_korekty)}/{urllib.parse.quote(nazwa)}")

    def potwierdz_korekty(self, ids: list[int]) -> int:
        return int(json.loads(self._zapytanie("POST", "/sync/korekty/potwierdz", {"id": ids}))["potwierdzone"])
