"""Douczanie wersji kontrolnej (`v3_kontrola_losowa`): ten sam przepis co v3 (`versions/v3_aktywne_uczenie/trening.py`).

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_kontrola_losowa.trening \\
        --ziarno 0 --runda 1 --etykiety <CSV: id_zdjecia, etykieta, runda>
"""

from api.ai.wady_model.versions.v3_aktywne_uczenie import trening
from api.ai.wady_model.versions.v3_kontrola_losowa import model

if __name__ == "__main__":
    trening.main(model)
