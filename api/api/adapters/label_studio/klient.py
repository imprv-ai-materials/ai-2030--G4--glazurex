"""Label Studio (stanowisko oceny zdjęć) przez REST API: projekty, zadania z predykcjami, anotacje, użytkownicy.

Serwer stawia `poetry run pypyr start_label_studio` (`dev/label_studio/compose.yaml`, Label Studio 1.23.0). Adres:
`GLAZUREX_LABEL_STUDIO` (domyślnie http://localhost:8103). Token administratora: `LABEL_STUDIO_TOKEN` z `.env` (ten sam,
który kontener dostaje przy pierwszym starcie). Zapytania idą przez `urllib` z biblioteki standardowej, bez SDK:
potrzebujemy kilku punktów API, a SDK zmienia interfejs między wersjami serwera.

Zdjęcia puli kontener widzi tylko do odczytu w `/label-studio/files/pula`; zadanie wskazuje je adresem
`/data/local-files/?d=pula/IMG-xxxxxx.jpg` (`adres_pliku`). Label Studio serwuje taki plik tylko wtedy, gdy projekt ma
magazyn plików lokalnych z tym katalogiem (`utworz_magazyn_lokalny`; bez synchronizacji, żeby nie zakładać zadań dla
całej puli).
"""

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from dotenv import load_dotenv

from api.adapters.db.polaczenie import KATALOG_GLOWNY

ADRES = "http://localhost:8103"
SCIEZKA_ENV = KATALOG_GLOWNY / ".env"
KATALOG_PLIKOW = "/label-studio/files"
ROZMIAR_STRONY = 500


class BladLabelStudio(RuntimeError):
    pass


def adres_pliku(sciezka_wzgledna: str) -> str:
    """Adres pliku lokalnego w zadaniu, np. `pula/IMG-000001.jpg` → `/data/local-files/?d=pula/IMG-000001.jpg`."""
    return "/data/local-files/?" + urllib.parse.urlencode({"d": sciezka_wzgledna})


class KlientLabelStudio:
    def __init__(self, adres: str | None = None, token: str | None = None, czas_s: float = 120.0) -> None:
        load_dotenv(SCIEZKA_ENV, override=False)
        self.adres = (adres or os.environ.get("GLAZUREX_LABEL_STUDIO") or ADRES).rstrip("/")
        self.token = token or os.environ.get("LABEL_STUDIO_TOKEN")
        if not self.token:
            raise BladLabelStudio(f"Brak LABEL_STUDIO_TOKEN w środowisku ani w {SCIEZKA_ENV}.")
        self.czas_s = czas_s

    def zapytanie(self, metoda: str, sciezka: str, dane: Any = None, parametry: dict | None = None) -> Any:
        url = self.adres + sciezka + ("?" + urllib.parse.urlencode(parametry) if parametry else "")
        tresc = None if dane is None else json.dumps(dane, ensure_ascii=False).encode("utf-8")
        zadanie = urllib.request.Request(
            url,
            data=tresc,
            method=metoda,
            headers={"Authorization": f"Token {self.token}", "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(zadanie, timeout=self.czas_s) as odpowiedz:
                surowa = odpowiedz.read()
        except urllib.error.HTTPError as blad:
            raise BladLabelStudio(f"{metoda} {sciezka}: {blad.code} {blad.read().decode()[:500]}") from blad
        except urllib.error.URLError as blad:
            raise BladLabelStudio(
                f"Label Studio nie odpowiada pod {self.adres} ({blad.reason})."
                " Uruchom: poetry run pypyr start_label_studio"
            ) from blad
        return json.loads(surowa) if surowa else None

    def pobierz(self, sciezka: str) -> bytes:
        """Surowe bajty spod adresu Label Studio, np. pliku zadania (`/data/local-files/?d=…`)."""
        zadanie = urllib.request.Request(self.adres + sciezka, headers={"Authorization": f"Token {self.token}"})
        try:
            with urllib.request.urlopen(zadanie, timeout=self.czas_s) as odpowiedz:
                return odpowiedz.read()
        except urllib.error.URLError as blad:
            raise BladLabelStudio(f"GET {sciezka}: {blad}") from blad

    # ---- projekty i magazyny -----------------------------------------------------------------------------------

    def projekty(self) -> list[dict]:
        wynik = self.zapytanie("GET", "/api/projects", parametry={"page_size": ROZMIAR_STRONY})
        return wynik["results"] if isinstance(wynik, dict) else wynik

    def utworz_projekt(self, pola: dict) -> dict:
        return self.zapytanie("POST", "/api/projects", pola)

    def zmien_projekt(self, id_projektu: int, pola: dict) -> dict:
        return self.zapytanie("PATCH", f"/api/projects/{id_projektu}", pola)

    def magazyny_lokalne(self, id_projektu: int) -> list[dict]:
        return self.zapytanie("GET", "/api/storages/localfiles", parametry={"project": id_projektu})

    def utworz_magazyn_lokalny(self, id_projektu: int, podkatalog: str, tytul: str) -> dict:
        """Magazyn plików lokalnych bez synchronizacji: serwuje pliki z `/label-studio/files/<podkatalog>`."""
        pola = {
            "project": id_projektu,
            "title": tytul,
            "path": f"{KATALOG_PLIKOW}/{podkatalog}",
            "use_blob_urls": True,
            "regex_filter": r".*\.jpg",
        }
        return self.zapytanie("POST", "/api/storages/localfiles", pola)

    # ---- zadania i anotacje ------------------------------------------------------------------------------------

    def importuj(self, id_projektu: int, zadania: list[dict]) -> list[int]:
        """Zakłada zadania (z polami `data` i `predictions`); zwraca ich numery w kolejności listy."""
        wynik = self.zapytanie(
            "POST", f"/api/projects/{id_projektu}/import", zadania, parametry={"return_task_ids": "true"}
        )
        if wynik.get("task_count") != len(zadania):
            raise BladLabelStudio(f"Import: założono {wynik.get('task_count')} zadań z {len(zadania)}.")
        return list(wynik["task_ids"])

    def zadania(self, id_projektu: int) -> list[dict]:
        """Wszystkie zadania projektu z danymi, predykcjami i anotacjami (strona po stronie).

        Koniec wyznacza pole `total` odpowiedzi: Label Studio na pytanie o stronę za ostatnią odpowiada 404 („Invalid
        page”), a nie pustą listą, więc przy liczbie zadań podzielnej przez rozmiar strony nie można czekać na pustą.
        """
        wynik, strona = [], 1
        while True:
            odpowiedz = self.zapytanie(
                "GET",
                "/api/tasks",
                parametry={"project": id_projektu, "fields": "all", "page": strona, "page_size": ROZMIAR_STRONY},
            )
            zadania = odpowiedz["tasks"]
            wynik += zadania
            if not zadania or len(wynik) >= odpowiedz["total"]:
                return wynik
            strona += 1

    def dodaj_anotacje(self, id_zadania: int, wynik: list[dict], id_uzytkownika: int | None = None) -> dict:
        pola: dict[str, Any] = {"result": wynik}
        if id_uzytkownika is not None:
            pola["completed_by"] = id_uzytkownika
        return self.zapytanie("POST", f"/api/tasks/{id_zadania}/annotations", pola)

    # ---- użytkownicy -------------------------------------------------------------------------------------------

    def uzytkownicy(self) -> list[dict]:
        return self.zapytanie("GET", "/api/users")

    def utworz_uzytkownika(self, email: str, nazwa: str, imie: str, nazwisko: str) -> dict:
        pola = {"email": email, "username": nazwa, "first_name": imie, "last_name": nazwisko}
        return self.zapytanie("POST", "/api/users", pola)
