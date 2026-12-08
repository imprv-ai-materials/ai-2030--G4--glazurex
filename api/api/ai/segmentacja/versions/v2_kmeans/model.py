"""Segmentacja v3 (katalog `v2_kmeans`): k-means z k = 5 na 12 cechach zachowania po standaryzacji.

To linia bazowa dla Segmentacji v4 (`v2_hdbscan`): te same cechy i ta sama standaryzacja, ale zwykły k-means zamiast
UMAP i HDBSCAN. Cechy to 12 kolumn z rolą `grupowanie` w `ai/segmentacja/cechy.yaml` (tabela `cechy_segmentacji`).
Cech opisowych z kartoteki model nie używa. Konta techniczne, jeśli są w danych (kolumna `konto_techniczne`), nie biorą
udziału w standaryzacji ani w k-means i dostają `SEGMENT_POZA`. Tabela `cechy_segmentacji` już ich nie zawiera.
Ustawienia k-means są domyślne w scikit-learn (k-means++, `n_init='auto'`), ziarno jest ustalone.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from api.ai.segmentacja.base import KOLUMNA_TECHNICZNA, SEGMENT_POZA, ModelSegmentacji
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA

K = 5


class Model(ModelSegmentacji):
    KOLUMNY = CECHY_GRUPOWANIA

    def __init__(self, ziarno: int = 0, k: int = K) -> None:
        super().__init__(ziarno)
        self.k = k
        self.skaler: StandardScaler | None = None
        self.kmeans: KMeans | None = None

    def dopasuj(self, cechy: pd.DataFrame) -> "Model":
        x = macierz(cechy[~techniczne(cechy)])
        self.skaler = StandardScaler().fit(x)
        self.kmeans = KMeans(n_clusters=self.k, random_state=self.ziarno).fit(self.skaler.transform(x))
        return self

    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        if self.skaler is None or self.kmeans is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj().")
        segment = pd.Series(SEGMENT_POZA, index=cechy.index, name="segment", dtype="int64")
        klienci = ~techniczne(cechy)
        if klienci.any():
            segment[klienci] = self.kmeans.predict(self.skaler.transform(macierz(cechy[klienci])))
        return segment


def macierz(cechy: pd.DataFrame) -> np.ndarray:
    return cechy[list(CECHY_GRUPOWANIA)].to_numpy(dtype=float)


def techniczne(cechy: pd.DataFrame) -> pd.Series:
    """Konta techniczne: kolumna `konto_techniczne`, a gdy jej nie ma (tabela `cechy_segmentacji`), żadne."""
    if KOLUMNA_TECHNICZNA not in cechy.columns:
        return pd.Series(False, index=cechy.index)
    return cechy[KOLUMNA_TECHNICZNA].astype(bool)
