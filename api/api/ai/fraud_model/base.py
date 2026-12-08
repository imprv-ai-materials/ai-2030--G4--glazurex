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
