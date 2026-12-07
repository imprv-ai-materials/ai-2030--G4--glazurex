"""Segmentacja v2 (katalog `v1_rfm_log`): k-means z k = 5 na R, log1p(F), log1p(M) po standaryzacji.

Konta techniczne (kolumna `konto_techniczne`, tabela `konta_techniczne`) nie biorą udziału ani w standaryzacji,
ani w k-means i dostają segment `SEGMENT_POZA` (-1). Logarytm skraca długie ogony F i M, a standaryzacja (średnia 0,
odchylenie 1 na członkach bez kont technicznych) sprawia, że dzień, transakcja i złotówka ważą tyle samo. Ustawienia
k-means są domyślne w scikit-learn (k-means++, `n_init='auto'`), ziarno jest ustalone.
"""

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from api.ai.segmentacja.base import KOLUMNA_TECHNICZNA, SEGMENT_POZA, ModelSegmentacji

K = 5


class Model(ModelSegmentacji):
    KOLUMNY = ("r_dni", "f_transakcje", "m_netto_pln")

    def __init__(self, ziarno: int = 0, k: int = K) -> None:
        super().__init__(ziarno)
        self.k = k
        self.skaler: StandardScaler | None = None
        self.kmeans: KMeans | None = None

    def dopasuj(self, cechy: pd.DataFrame) -> "Model":
        x = przeksztalc(cechy[~_techniczne(cechy)])
        self.skaler = StandardScaler().fit(x)
        self.kmeans = KMeans(n_clusters=self.k, random_state=self.ziarno).fit(self.skaler.transform(x))
        return self

    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        segment = pd.Series(SEGMENT_POZA, index=cechy.index, name="segment", dtype="int64")
        klienci = ~_techniczne(cechy)
        segment[klienci] = self.kmeans_dopasowany.predict(self.przestrzen(cechy[klienci]))
        return segment

    def przestrzen(self, cechy: pd.DataFrame) -> np.ndarray:
        """Cechy w przestrzeni, w której model grupuje: R, log1p(F), log1p(M) po standaryzacji."""
        if self.skaler is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj().")
        return self.skaler.transform(przeksztalc(cechy))

    @property
    def kmeans_dopasowany(self) -> KMeans:
        if self.kmeans is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj().")
        return self.kmeans

    @property
    def centroidy(self) -> pd.DataFrame:
        """Środki klastrów przeliczone z powrotem na dni, transakcje i złote (wiersz = segment)."""
        srodki = self.skaler.inverse_transform(self.kmeans_dopasowany.cluster_centers_)
        srodki[:, 1:] = np.expm1(srodki[:, 1:])
        return pd.DataFrame(srodki, columns=list(self.KOLUMNY)).rename_axis("segment")


def przeksztalc(cechy: pd.DataFrame) -> np.ndarray:
    """R bez zmian, F i M przez log1p (log(1 + x), więc M = 0 daje 0)."""
    return np.column_stack(
        [
            cechy["r_dni"].to_numpy(dtype=float),
            np.log1p(cechy["f_transakcje"].to_numpy(dtype=float)),
            np.log1p(cechy["m_netto_pln"].to_numpy(dtype=float)),
        ]
    )


def _techniczne(cechy: pd.DataFrame) -> pd.Series:
    if KOLUMNA_TECHNICZNA not in cechy.columns:
        raise KeyError(f"Brak kolumny {KOLUMNA_TECHNICZNA}: ta wersja musi wiedzieć, które konta są techniczne.")
    return cechy[KOLUMNA_TECHNICZNA].astype(bool)
