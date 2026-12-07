"""Segmentacja v1: k-means z k = 5 na surowych R, F, M z tabeli `rfm`, bez skalowania.

Wersja jest celowo bez poprawek, na życzenie prowadzącego, żeby zobaczyć wynik takim, jaki jest. Cechy idą do k-means
w swoich jednostkach (dni, liczba transakcji, złote), bez skalowania, logarytmu i wyłączania kont. Parametry k-means
to domyślne ustawienia scikit-learn (k-means++, `n_init='auto'`). Ustalone jest tylko ziarno, żeby wynik dało się
odtworzyć.
"""

import pandas as pd
from sklearn.cluster import KMeans

from api.ai.segmentacja.base import ModelSegmentacji

K = 5


class Model(ModelSegmentacji):
    KOLUMNY = ("r_dni", "f_transakcje", "m_netto_pln")

    def __init__(self, ziarno: int = 0) -> None:
        super().__init__(ziarno)
        self.kmeans: KMeans | None = None

    def dopasuj(self, cechy: pd.DataFrame) -> "Model":
        self.kmeans = KMeans(n_clusters=K, random_state=self.ziarno).fit(self._macierz(cechy))
        return self

    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        if self.kmeans is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj().")
        return pd.Series(self.kmeans.predict(self._macierz(cechy)), index=cechy.index, name="segment")

    @property
    def centroidy(self) -> pd.DataFrame:
        """Środki klastrów w surowych jednostkach cech (wiersz = segment)."""
        if self.kmeans is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj().")
        return pd.DataFrame(self.kmeans.cluster_centers_, columns=list(self.KOLUMNY)).rename_axis("segment")

    def _macierz(self, cechy: pd.DataFrame):
        return cechy[list(self.KOLUMNY)].to_numpy(dtype=float)
