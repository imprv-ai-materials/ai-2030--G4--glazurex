"""PRZECIEK - NIE WDRAŻAĆ. Nadużycia v3 z cechami grafu, w których „sąsiedzi z etykietą” pochodzą z eksportu.

Wersja celowo błędna, do porównania w docs/c2_przecieki.md. Wszystko jak w `versions/v3_lgbm_graf` (symulacja
wdrożenia 2026-01-01, te same okresy, parametry i reguła wyboru wariantu), ale cechę `sasiedzi_z_etykieta` (etykiety
z `data_etykiety` wcześniejszą niż dzień zdarzenia) zastępuje `sasiedzi_z_etykieta_eksport`: liczba sąsiadów, którzy
w dniu eksportu mają jakąkolwiek etykietę (tabela `przeciek_sasiedzi_eksport`, `cecha.py` obok). W chwili decyzji tej
wiedzy nie było, więc wynik na Q1 2026 jest zawyżony. `current.yaml` nie może wskazywać tej wersji (test
`api/tests/test_przecieki.py`).

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.cecha
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.model
"""

import importlib
from pathlib import Path

import pandas as pd

from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf

NIE_WDRAZAC = True
NAZWA = "Nadużycia v3, przeciek (a): sąsiedzi z etykietą z eksportu (PRZECIEK - nie wdrażać)"
OPIS = (
    "PRZECIEK - nie wdrażać. v3_lgbm_graf, ale liczba sąsiadów z etykietą liczona z etykiet z eksportu, także tych, "
    "które przyszły po zdarzeniu; wynik zawyżony, tylko do porównania (docs/c2_przecieki.md)."
)
PRZECIEK = "sasiedzi_z_etykieta_eksport"
UCZCIWA = "sasiedzi_z_etykieta"


class Model(graf.Model):
    KATALOG = Path(__file__).resolve().parent
    LICZBOWE = tuple(PRZECIEK if k == UCZCIWA else k for k in graf.Model.LICZBOWE)
    KOLUMNY_ZAPYTANIA = graf.Model.KOLUMNY_ZAPYTANIA + (f"p.{PRZECIEK}",)
    ZLACZENIA_ZAPYTANIA = "JOIN przeciek_sasiedzi_eksport p USING (id_zdarzenia)"


def bez_przecieku(cechy: pd.DataFrame) -> pd.DataFrame:
    """Wejście, jakie model dostałby w chwili decyzji: w miejsce cechy z przeciekiem jej uczciwa wersja."""
    return cechy.assign(**{PRZECIEK: cechy[UCZCIWA]})


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    return graf.priorytety_modulu(importlib.import_module(__name__), con, od, do)


if __name__ == "__main__":
    graf.main_modulu("api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.model")
