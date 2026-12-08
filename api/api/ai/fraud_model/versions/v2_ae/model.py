"""Nadużycia v2, autoenkoder (katalog `v2_ae`): osobny autoenkoder PyOD dla zamówień, zwrotów i operacji punktowych.

Model uczy się bez etykiet na wszystkich zdarzeniach z 2024-01-01 - 2025-09-30 (czas lokalny, tabela `cechy_zdarzen`).
Autoenkoder ściska każde zdarzenie do 2 liczb i próbuje z nich odtworzyć wszystkie cechy. Zwykłe zdarzenia odtwarza
dobrze, bo widział ich setki tysięcy; nietypowe gorzej. Wynik anomalii to błąd odtworzenia (odległość euklidesowa
między cechami po standaryzacji a ich odtworzeniem, `decision_function` z PyOD).

Warstwy: wejście (15-24 cech zależnie od typu) → 8 → 4 → 2 → 4 → 8 → wyjście (`hidden_neuron_list=[8, 4, 2]`).
Domyślne warstwy PyOD (`[64, 32]`) są szersze niż wejście, więc sieć mogłaby nauczyć się przepisywać cechy na wyjście
i błąd odtworzenia nie odróżniałby zdarzeń nietypowych. Pozostałe parametry to wartości domyślne PyOD 3.6.9:
standaryzacja cech na danych uczących, 10 epok, partie po 32 zdarzenia, Adam z lr 0,001 i weight_decay 1e-5,
normalizacja wsadowa, dropout 0,2, ReLU, procesor (CPU); ziarno 0 zamiast domyślnego 42. Macierz cech, osobny
detektor dla każdego typu i priorytet jako percentyl wyniku wśród zdarzeń uczących tego samego typu opisuje
`ai/fraud_model/anomalie_typow.py`. Wersja niczego nie blokuje: daje tylko kolejność do przeglądu.

Uczenie i zapis artefaktów (`artefakty/model.joblib` poza gitem, opis z sumą SHA-256 w `artefakty.json`), z katalogu
głównego repozytorium, gdy tabela `cechy_zdarzen` już jest (kilka minut na procesorze):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_ae.model
"""

from pathlib import Path

import numpy as np
import torch
from pyod.models.auto_encoder import AutoEncoder

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.anomalie_typow import OKRES_UCZENIA, ModelAnomaliiTypow, priorytety_wersji
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy

NAZWA = "Nadużycia v2, autoenkoder"
OPIS = (
    "Autoenkoder PyOD z wąskim gardłem (warstwy 8, 4, 2) osobno dla zamówień, zwrotów i operacji punktowych, uczony "
    "bez etykiet na zdarzeniach 2024-01-01 - 2025-09-30 (tabela cechy_zdarzen); wynik to błąd odtworzenia, priorytet "
    "to jego percentyl wśród zdarzeń uczących tego samego typu; bez blokad."
)
WARSTWY = [8, 4, 2]


class Model(ModelAnomaliiTypow):
    KATALOG = Path(__file__).resolve().parent
    PARAMETRY = {
        "detektor": "pyod.models.auto_encoder.AutoEncoder",
        "hidden_neuron_list": WARSTWY,
        "device": "cpu",
        "pozostale": "domyślne PyOD 3.6.9 (preprocessing, epoch_num 10, batch_size 32, lr 0,001, dropout 0,2, "
        "batch_norm)",
        "wynik": "decision_function (błąd odtworzenia)",
    }

    def __init__(self, ziarno: int = 0, warstwy: list[int] | None = None, wymagaj_gardla: bool = True) -> None:
        """`wymagaj_gardla=False` tylko w sprawdzianie A6 (docs/c2_anomalie.md): warstwy szersze niż wejście."""
        super().__init__(ziarno)
        self.warstwy = list(warstwy or WARSTWY)
        self.wymagaj_gardla = wymagaj_gardla

    def nowy_detektor(self, liczba_cech: int) -> AutoEncoder:
        if self.wymagaj_gardla and min(self.warstwy) >= liczba_cech:
            raise ValueError(f"Wąskie gardło ({min(self.warstwy)}) musi być węższe niż liczba cech ({liczba_cech}).")
        return AutoEncoder(hidden_neuron_list=self.warstwy, random_state=self.ziarno, device="cpu", verbose=0)

    def wynik_detektora(self, detektor: AutoEncoder, macierz: np.ndarray) -> np.ndarray:
        return detektor.decision_function(macierz)

    def odtworzenie(self, typ: str, macierz: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Cechy po standaryzacji detektora i ich odtworzenie przez sieć (do sprawdzianu, czy sieć nie kopiuje)."""
        detektor = self.detektory[typ]
        x = (macierz - detektor.X_mean) / (detektor.X_std + 1e-8)
        detektor.model.eval()
        with torch.no_grad():
            odtworzone = detektor.model(torch.as_tensor(x, dtype=torch.float32)).numpy()
        return x, odtworzone


def priorytety(con, od: str, do: str):
    """Priorytet zapisanego modelu dla każdego zdarzenia z czasem lokalnym w [od, do); bez blokad."""
    return priorytety_wersji(Model.wczytaj(), wczytaj_cechy(con, od, do))


def main() -> None:
    # Klasa z pełnej nazwy modułu, a nie z `__main__`: inaczej plik modelu dałoby się wczytać tylko z tego skryptu.
    from api.ai.fraud_model.versions.v2_ae import model as wersja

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
