"""PRZECIEK - NIE WDRAŻAĆ. Nadużycia v3 z cechami grafu i kolumną `esklep_zamowienia.status_zamowienia`.

Wersja celowo błędna, do porównania w docs/c2_przecieki.md. Wszystko jak w `versions/v3_lgbm_graf`, a do cech dochodzi
status zamówienia jako cecha kategorialna (pusty przy zwrotach i operacjach punktowych). Status to stan na dzień
eksportu (CLAUDE.md, „Stan na eksport”): `chargeback` pojawia się dopiero, gdy bank zgłosi nadużycie, a `zwrot`
i `anulowane` też po zamówieniu. W chwili decyzji zamówienie żadnego z tych statusów jeszcze nie ma, więc wynik na
Q1 2026 jest zawyżony. `current.yaml` nie może wskazywać tej wersji (test `api/tests/test_przecieki.py`).

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_status.model
"""

import importlib
from pathlib import Path

import numpy as np
import pandas as pd

from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf

NIE_WDRAZAC = True
NAZWA = "Nadużycia v3, przeciek (b): status zamówienia z eksportu (PRZECIEK - nie wdrażać)"
OPIS = (
    "PRZECIEK - nie wdrażać. v3_lgbm_graf i kolumna esklep_zamowienia.status_zamowienia (stan na dzień eksportu, "
    "np. chargeback); wynik zawyżony, tylko do porównania (docs/c2_przecieki.md)."
)
PRZECIEK = "status_zamowienia"
STATUSY = ("zrealizowane", "anulowane", "zwrot", "chargeback", "wstrzymane")


class Model(graf.Model):
    KATALOG = Path(__file__).resolve().parent
    KATEGORIE = {**graf.Model.KATEGORIE, PRZECIEK: STATUSY}
    KOLUMNY_ZAPYTANIA = graf.Model.KOLUMNY_ZAPYTANIA + (f"z.{PRZECIEK}",)
    ZLACZENIA_ZAPYTANIA = """
            JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
            LEFT JOIN esklep_zamowienia z ON r.typ_zdarzenia = 'zamowienie' AND z.id_zamowienia = r.id_zrodla"""


def bez_przecieku(cechy: pd.DataFrame) -> pd.DataFrame:
    """Wejście, jakie model dostałby w chwili decyzji: statusu z przyszłości nie ma, więc kolumna jest pusta."""
    return cechy.assign(**{PRZECIEK: np.nan})


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    return graf.priorytety_modulu(importlib.import_module(__name__), con, od, do)


if __name__ == "__main__":
    graf.main_modulu("api.ai.fraud_model.versions.v3_lgbm_przeciek_status.model")
