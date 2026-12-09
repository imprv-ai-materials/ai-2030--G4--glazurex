"""Uczenie Wad płytek v2, ablacja 2 (`v2_ablacja_2_tlo`): normalizacja i podmiana taśmy.

Uruchomienie z katalogu głównego repozytorium (ziarno 0, potem ziarno 1 do porównania ziaren):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_2_tlo.trening
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_2_tlo.trening --ziarno 1

Uczenie to `ucz` z `versions/v2_augmentacja/trening.py` z konfiguracją `KONFIGURACJA`.
"""

from api.ai.wady_model.versions.v2_ablacja_2_tlo.model import KATALOG, NAZWA, OPIS
from api.ai.wady_model.versions.v2_augmentacja.trening import Konfiguracja, uruchom

KONFIGURACJA = Konfiguracja(tlo=True, barwa=False, balans=False, geometria=False)

if __name__ == "__main__":
    uruchom(KONFIGURACJA, KATALOG, NAZWA, OPIS)
