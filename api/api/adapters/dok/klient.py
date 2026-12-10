"""Moduły przy dokach (`edge/dok/`) widziane z serwera: ten sam REST co stacje na sortowni, inne zmienne środowiskowe.

Adresy modułów: `GLAZUREX_MODULY_DOKOW` (po przecinku, np. `http://dok-modul-1:8105,http://dok-modul-2:8105`).
Wspólny token punktów `/sync/*`: `GLAZUREX_DOK_TOKEN` (ten sam co na modułach; puste = bez tokenu). Brak sieci albo
wyłączony moduł to `BrakPolaczenia`, a nie błąd programu: synchronizacja spróbuje przy następnym uruchomieniu.
"""

import os

from api.adapters.sortownia.klient import BladStacji, BrakPolaczenia, KlientStacji

__all__ = ["BladStacji", "BrakPolaczenia", "KlientModulu", "adresy_modulow"]


def adresy_modulow() -> list[str]:
    return [a.strip().rstrip("/") for a in os.environ.get("GLAZUREX_MODULY_DOKOW", "").split(",") if a.strip()]


class KlientModulu(KlientStacji):
    """`/health`, `/sync/oczekujace`, `/sync/plik/{id}/{rodzaj}`, `/sync/potwierdz` modułu przy doku."""

    def __init__(self, adres: str, token: str | None = None, czas_s: float = 30.0) -> None:
        super().__init__(adres, token if token is not None else (os.environ.get("GLAZUREX_DOK_TOKEN") or None), czas_s)
