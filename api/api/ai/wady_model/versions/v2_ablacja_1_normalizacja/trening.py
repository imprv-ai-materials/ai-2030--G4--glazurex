"""Uczenie Wad płytek v2, ablacja 1 (`v2_ablacja_1_normalizacja`): sama normalizacja.

Uruchomienie z katalogu głównego repozytorium (ziarno 0, potem ziarno 1 do porównania ziaren):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_1_normalizacja.trening
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_1_normalizacja.trening --ziarno 1

Uczenie to `ucz` z `versions/v2_augmentacja/trening.py` z konfiguracją `KONFIGURACJA`.
"""

from api.ai.wady_model.versions.v2_ablacja_1_normalizacja.model import KATALOG, NAZWA, OPIS
from api.ai.wady_model.versions.v2_augmentacja.trening import Konfiguracja, uruchom

KONFIGURACJA = Konfiguracja(tlo=False, barwa=False, balans=False, geometria=False)

if __name__ == "__main__":
    uruchom(KONFIGURACJA, KATALOG, NAZWA, OPIS)
