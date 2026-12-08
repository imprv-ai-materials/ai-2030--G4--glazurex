"""Nadużycia v2, Isolation Forest (katalog `v2_if`): osobny las izolacji dla zamówień, zwrotów i operacji punktowych.

Model uczy się bez etykiet na wszystkich zdarzeniach z 2024-01-01 - 2025-09-30 (czas lokalny, tabela `cechy_zdarzen`).
Las izolacji dzieli dane losowymi cięciami; zdarzenie, które daje się odciąć od reszty po niewielu cięciach, jest
nietypowe. Wynik anomalii to `-score_samples` z scikit-learn (wyżej = bardziej nietypowe). Macierz cech, osobny
detektor dla każdego typu i priorytet jako percentyl wyniku wśród zdarzeń uczących tego samego typu opisuje
`ai/fraud_model/anomalie_typow.py`. Parametry lasu to wartości domyślne scikit-learn 1.9.1 (100 drzew, próbka
256 zdarzeń na drzewo, wszystkie cechy), ziarno 0. Wersja niczego nie blokuje: daje tylko kolejność do przeglądu.

Uczenie i zapis artefaktów (`artefakty/model.joblib` poza gitem, opis z sumą SHA-256 w `artefakty.json`), z katalogu
głównego repozytorium, gdy tabela `cechy_zdarzen` już jest:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_if.model
"""

from pathlib import Path

import numpy as np
from sklearn.ensemble import IsolationForest

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.anomalie_typow import OKRES_UCZENIA, ModelAnomaliiTypow, priorytety_wersji
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy

NAZWA = "Nadużycia v2, Isolation Forest"
OPIS = (
    "Isolation Forest osobno dla zamówień, zwrotów i operacji punktowych, uczony bez etykiet na zdarzeniach "
    "2024-01-01 - 2025-09-30 (tabela cechy_zdarzen); priorytet to percentyl wyniku anomalii wśród zdarzeń uczących "
    "tego samego typu; bez blokad."
)


class Model(ModelAnomaliiTypow):
    KATALOG = Path(__file__).resolve().parent
    PARAMETRY = {"detektor": "sklearn.ensemble.IsolationForest", "ustawienia": "domyślne", "wynik": "-score_samples"}

    def nowy_detektor(self, liczba_cech: int) -> IsolationForest:
        return IsolationForest(random_state=self.ziarno)

    def wynik_detektora(self, detektor: IsolationForest, macierz: np.ndarray) -> np.ndarray:
        return -detektor.score_samples(macierz)


def priorytety(con, od: str, do: str):
    """Priorytet zapisanego modelu dla każdego zdarzenia z czasem lokalnym w [od, do); bez blokad."""
    return priorytety_wersji(Model.wczytaj(), wczytaj_cechy(con, od, do))


def main() -> None:
    # Klasa z pełnej nazwy modułu, a nie z `__main__`: inaczej plik modelu dałoby się wczytać tylko z tego skryptu.
    from api.ai.fraud_model.versions.v2_if import model as wersja

    con = polacz()
    try:
        cechy = wczytaj_cechy(con, *OKRES_UCZENIA)
    finally:
        con.close()
    opis = wersja.Model(ziarno=0).dopasuj(cechy).zapisz()
    for typ, t in opis["typy"].items():
        print(f"{typ}: {t['zdarzenia_uczace']} zdarzeń uczących, {t['liczba_cech']} cech")


if __name__ == "__main__":
    main()
