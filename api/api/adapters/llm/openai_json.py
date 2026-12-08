"""Zapytanie do modelu OpenAI z odpowiedzią w JSON zgodnym ze schematem (Responses API, Structured Outputs).

Klucz i adres API biorą się z pliku `.env` w katalogu głównym repozytorium (`OPENAI_API_KEY`, `OPENAI_BASE_URL`;
w projekcie adres to endpoint UE). Plik `.env` jest w `.gitignore`, więc klucz nie trafia do repozytorium ani do
wyników. Zmienne ustawione już w środowisku mają pierwszeństwo przed `.env`.

Odpowiedzi nie zapisujemy po stronie OpenAI (`store=False`). Obok treści zwracamy metadane: model, który naprawdę
odpowiedział (`response.model`), numer odpowiedzi i zużycie tokenów. Te metadane zapisuje się obok wyniku.
"""

import json
import os
from dataclasses import asdict, dataclass

from dotenv import load_dotenv
from openai import OpenAI

from api.adapters.db.polaczenie import KATALOG_GLOWNY

SCIEZKA_ENV = KATALOG_GLOWNY / ".env"


@dataclass(frozen=True)
class Odpowiedz:
    """Odpowiedź modelu: JSON po sparsowaniu i metadane do zapisania obok wyniku."""

    dane: dict
    model: str
    id_odpowiedzi: str
    tokeny_wejscia: int
    tokeny_wyjscia: int

    def metadane(self) -> dict:
        wynik = asdict(self)
        wynik.pop("dane")
        return wynik


def klient() -> OpenAI:
    """Klient OpenAI z kluczem i adresem z `.env` (bez nadpisywania zmiennych już ustawionych w środowisku)."""
    load_dotenv(SCIEZKA_ENV, override=False)
    if not os.environ.get("OPENAI_API_KEY"):
        raise RuntimeError(f"Brak OPENAI_API_KEY: dopisz go do {SCIEZKA_ENV} (plik jest poza gitem).")
    return OpenAI()


def rozmowa(*wiadomosci: tuple[str, str]) -> list[dict]:
    """Rozmowa jako wejście modelu: pary (rola, treść), rola to `user` albo `assistant`."""
    return [{"role": rola, "content": tresc} for rola, tresc in wiadomosci]


def zapytaj_json(
    instrukcja: str,
    tresc: str | list[dict],
    schemat: dict,
    model: str,
    nazwa_schematu: str = "odpowiedz",
    wysilek: str | None = "medium",
    klient_openai: OpenAI | None = None,
) -> Odpowiedz:
    """Wysyła `instrukcja` (polecenie systemowe) i `tresc` (dane); zwraca JSON zgodny ze `schemat` (tryb ścisły).

    `tresc` to jedna wiadomość użytkownika albo cała rozmowa z `rozmowa()`, np. dane, poprzednia odpowiedź modelu
    i informacja zwrotna.
    """
    c = klient_openai or klient()
    argumenty = {
        "model": model,
        "instructions": instrukcja,
        "input": tresc,
        "text": {"format": {"type": "json_schema", "name": nazwa_schematu, "schema": schemat, "strict": True}},
        "store": False,
    }
    if wysilek is not None:
        argumenty["reasoning"] = {"effort": wysilek}
    r = c.responses.create(**argumenty)
    if r.status != "completed":
        raise RuntimeError(f"Odpowiedź {r.id} ma status {r.status}: {r.incomplete_details}")
    return Odpowiedz(
        dane=json.loads(r.output_text),
        model=r.model,
        id_odpowiedzi=r.id,
        tokeny_wejscia=r.usage.input_tokens,
        tokeny_wyjscia=r.usage.output_tokens,
    )
