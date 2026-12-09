"""Uczenie Wad płytek v2, ablacja 3 (`v2_ablacja_3_barwa`): normalizacja, podmiana taśmy, barwa i jasność.

Uruchomienie z katalogu głównego repozytorium (ziarno 0, potem ziarno 1 do porównania ziaren):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_3_barwa.trening
    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_ablacja_3_barwa.trening --ziarno 1

Uczenie to `ucz` z `versions/v2_augmentacja/trening.py` z konfiguracją `KONFIGURACJA`.
"""

from api.ai.wady_model.versions.v2_ablacja_3_barwa.model import KATALOG, NAZWA, OPIS
from api.ai.wady_model.versions.v2_augmentacja.trening import Konfiguracja, uruchom

KONFIGURACJA = Konfiguracja(tlo=True, barwa=True, balans=False, geometria=False)

if __name__ == "__main__":
    uruchom(KONFIGURACJA, KATALOG, NAZWA, OPIS)
