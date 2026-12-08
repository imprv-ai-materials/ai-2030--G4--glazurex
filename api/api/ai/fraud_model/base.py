"""Kontrakt modelu nadużyć przy płatności (zamówienia, zwroty e-sklepu, operacje punktowe).

Od tego kontraktu zależy kontekst `ryzyko_bc`. Każda wersja w `versions/` go spełnia, a `current.yaml` wskazuje
wersję aktywną. Kontrakt ustaliliśmy 2026-12-08 razem z pierwszymi wersjami, które się uczą (Nadużycia v2:
`versions/v2_if` i `versions/v2_ae`). Nadużycia v0 (`versions/v0_reguly`) spełnia jego część modułową.

Moduł wersji (`versions/<wersja>/model.py`) ma:
- `NAZWA` i `OPIS`: nazwa wersji w `evals/porownanie.md` i jedno-dwa zdania opisu do tabel i MLflow;
- `priorytety(con, od, do)`: DataFrame z kolumnami `KOLUMNY_WYNIKU` dla każdego zdarzenia z `ryzyko_zdarzenia`, którego
  czas lokalny leży w [od, do). `priorytet` to liczba, im wyższa, tym bardziej podejrzane zdarzenie, w jednej skali dla
  wszystkich typów zdarzeń; `blokada` mówi, czy wersja zatrzymuje zdarzenie bez przeglądu. Z tego korzysta
  `evals/porownanie.py` (top 100 dziennie).

Wersja z uczonym modelem ma też klasę dziedziczącą po `ModelNaduzyc`:
- wejście: wiersze tabeli `cechy_zdarzen` (DataFrame z indeksem `id_zdarzenia` i kolumnami z
  `ai/fraud_model/cechy/katalog.yaml`); model nie dostaje etykiet ani decyzji o zdarzeniach;
- `dopasuj(cechy)` uczy model i zwraca go;
- `priorytet(cechy)` zwraca Series `priorytet` z tym samym indeksem;
- `blokada(cechy)` zwraca Series `blokada` (domyślnie żadnej blokady);
- `wczytaj()` zwraca model zapisany przez wersję w `versions/<wersja>/artefakty/` bez uczenia; wersja bez zapisanych
  artefaktów rzuca `NotImplementedError`.
Wersja nie sięga sama do bazy w `dopasuj` i `priorytet`: cechy podaje jej kod, który czyta bazę.

Wersja uczona na etykietach (od Nadużyć v3, `versions/v3_lgbm`; rozszerzenie z 2026-12-08, które nie zmienia niczego
w wersjach v0 i v2) dziedziczy po `ModelNadzorowany`:
- `dopasuj(cechy, etykiety)` dostaje oprócz cech Series `etykiety` (0/1, ten sam indeks `id_zdarzenia`): 1 tylko wtedy,
  gdy etykieta nadużycia była znana w dniu wdrożenia T (`ryzyko_etykiety.data_etykiety < T`). Etykiet późniejszych niż
  T model nie widzi, tak jak nie widziałby ich w dniu wdrożenia;
- `priorytet`, `blokada` i `wczytaj` działają tak samo jak wyżej, więc kontekst nie odróżnia wersji nadzorowanej
  od wersji bez nadzoru.
Żaden model nie dostaje decyzji reguł ani analityków jako cech. Od 2026-12-09 (comiesięczny retrening,
`versions/v4_retrening`) decyzja analityka z nowej kolejki (`decyzje_analitykow` w ryzyko_operacje.duckdb, ostatnia
sprzed dnia retreningu T) może być etykietą: „oszustwo” daje 1 w `etykiety`, „uczciwe” nie kasuje etykiety
z `ryzyko_etykiety`. Do `dopasuj` trafia nadal tylko Series 0/1.

Wersja, której `priorytet` to skalibrowane prawdopodobieństwo nadużycia (od 0 do 1, w jednej skali dla wszystkich
typów), ustawia w module `PRAWDOPODOBIENSTWO = True` (rozszerzenie z 2026-12-08 dla Nadużyć v4, nie zmienia niczego
w innych wersjach). Tylko takiej wersji używa decyzja kosztowa kontekstu (`contexts_boundaries/ryzyko_bc/decyzja.py`),
bo porównuje `priorytet` z progami K / (L + K). Wersja bez tego znacznika (np. v0 z priorytetem 2/1/0 albo v2
z percentylem) nadaje się tylko do kolejki według kolejności. Aktywną wersję wczytuje `aktywny.py`.
"""

from abc import ABC, abstractmethod

import pandas as pd

TYPY_ZDARZEN = ("zamowienie", "zwrot", "punkty")
KOLUMNY_WYNIKU = ("id_zdarzenia", "priorytet", "blokada")


class ModelNaduzyc(ABC):
    """Model, który uczy się na cechach zdarzeń bez etykiet i daje każdemu zdarzeniu priorytet do przeglądu."""

    def __init__(self, ziarno: int = 0) -> None:
        self.ziarno = ziarno

    @abstractmethod
    def dopasuj(self, cechy: pd.DataFrame) -> "ModelNaduzyc":
        """Uczy model na wierszach `cechy_zdarzen` (indeks `id_zdarzenia`) i zwraca siebie."""

    @abstractmethod
    def priorytet(self, cechy: pd.DataFrame) -> pd.Series:
        """Priorytet każdego zdarzenia (wyżej = bardziej podejrzane), jedna skala dla wszystkich typów."""

    def blokada(self, cechy: pd.DataFrame) -> pd.Series:
        """Czy wersja zatrzymuje zdarzenie bez przeglądu; domyślnie nie zatrzymuje żadnego."""
        return pd.Series(False, index=cechy.index, name="blokada")

    @classmethod
    def wczytaj(cls) -> "ModelNaduzyc":
        """Model zapisany przez wersję (artefakty), bez uczenia."""
        raise NotImplementedError(f"{cls.__name__} nie zapisuje artefaktów.")

    def wynik_surowy(self, cechy: pd.DataFrame) -> pd.Series:
        """Wynik modelu przed kalibracją (wyżej = bardziej podejrzane); rozstrzyga remis p na granicy kolejki.

        Rozszerzenie z 2026-12-09 (kolejka analityka, `ryzyko_bc/decyzja.py`), opcjonalne: domyślnie to sam
        `priorytet`, więc wersja bez osobnego surowego wyniku zostawia remisy rozstrzygane `id_zdarzenia`.
        """
        return self.priorytet(cechy)

    def wplyw_cech(self, cechy: pd.DataFrame) -> pd.DataFrame:
        """Wkład każdej cechy wejścia w wynik zdarzenia: dodatni pcha w stronę nadużycia (powody decyzji w API).

        Rozszerzenie z 2026-12-08 (endpoint POST /score), opcjonalne: wersja, która go nie ma, rzuca
        `NotImplementedError`, a API podaje wtedy powody bez wkładów modelu. Indeks jak `cechy`, kolumny to cechy
        wejścia modelu.
        """
        raise NotImplementedError(f"{type(self).__name__} nie podaje wkładu cech.")


class ModelNadzorowany(ModelNaduzyc):
    """Model uczony na etykietach znanych w dniu wdrożenia T; priorytet, blokada i wczytaj jak w `ModelNaduzyc`."""

    @abstractmethod
    def dopasuj(self, cechy: pd.DataFrame, etykiety: pd.Series | None = None) -> "ModelNadzorowany":
        """Uczy model na `cechy_zdarzen` i etykietach 0/1 (ten sam indeks `id_zdarzenia`); bez etykiet rzuca błąd."""
