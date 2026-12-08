"""Segmentacja v4 (katalog `v2_hdbscan`): standaryzacja 12 cech zachowania, UMAP do 10 wymiarów, HDBSCAN.

Cechy to 12 kolumn z rolą `grupowanie` w `ai/segmentacja/cechy.yaml` (tabela `cechy_segmentacji`). Cech opisowych
z kartoteki model nie używa. Kolejne kroki:
1. `StandardScaler`: średnia 0 i odchylenie 1 każdej cechy na członkach, na których model się uczy.
2. UMAP do 10 wymiarów (`UMAP_PARAMETRY`, ziarno modelu). UMAP zachowuje sąsiedztwa członków, a HDBSCAN lepiej szuka
   gęstych grup w kilku wymiarach niż w dwunastu. Nowy układ UMAP 0.6 (`compatibility_layout=False`, `optimizer='adam'`)
   daje przy stałym ziarnie te same wyniki, choć liczy równolegle.
3. HDBSCAN na 10 wymiarach z `prediction_data=True`, więc `przypisz` może dać segment członkowi spoza danych uczących
   (`hdbscan.approximate_predict` na jego współrzędnych z `UMAP.transform`).

Członek, którego HDBSCAN uznał za szum, i konto techniczne (kolumna `konto_techniczne`, jeśli jest) dostają
`SEGMENT_POZA` (−1). `segmenty_uczace()` zwraca segmenty z samego dopasowania (`labels_`), a `przypisz()` liczy je
przez `transform` i `approximate_predict`. Dla danych uczących `UMAP.transform` rozpoznaje je po skrócie i zwraca
zapisane współrzędne, więc na migawce 2026-09-30 oba dają te same segmenty (docs/c1_hdbscan.md, sprawdzian 10).

`MIN_CLUSTER_SIZE` wybrała siatka w `evals/ocena_v2_hdbscan.py` według reguły zapisanej przed jej uruchomieniem.
`MIN_SAMPLES` jest stałe dla całej siatki: domyślnie HDBSCAN przyjmuje `min_samples = min_cluster_size`, co przy
tysiącach wymagałoby tysięcy sąsiadów dla każdego z 214 tys. członków.

Artefakty (skaler, UMAP, HDBSCAN) zapisuje `zapisz()` do `artefakty/` (poza gitem, razem ponad 200 MB; kopia
w MLflow), a opis z sumami SHA-256 do `artefakty.json` obok (w gicie). Uczenie od nowa daje te same segmenty, a plik
UMAP różni się tylko w bajtach (docs/c1_hdbscan.md, tabela 11). Odtworzenie z katalogu głównego repozytorium:

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.versions.v2_hdbscan.model --t0 2026-09-30

`opisy_segmentow()` (dopisane 2026-12-08, nie zmienia segmentów) czyta nazwy i krótkie opisy z kart zatwierdzonych
przez Agnieszkę Wróbel, `docs/c1_karty_zatwierdzone.json`. Karty opisują segmenty tej wersji, więc plik musi mieć
`wersja_modelu = v2_hdbscan`.
"""

import argparse
import hashlib
import json
from datetime import date
from pathlib import Path

import hdbscan
import joblib
import numpy as np
import pandas as pd
import umap
from sklearn.preprocessing import StandardScaler

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.segmentacja.base import KOLUMNA_TECHNICZNA, SEGMENT_POZA, ModelSegmentacji, OpisSegmentu, krotki_opis
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA

# Wybrane w siatce 1 000-6 000 (evals/wyniki_v2_hdbscan.json, klucz "wybor"): najwyższe silhouette bez szumu wśród
# wariantów z >= 3 klastrami i szumem <= 20%. Silhouette 0,1132 wobec 0,1130 dla 6 000, czyli prawie remis.
MIN_CLUSTER_SIZE: int | None = 4_000
MIN_SAMPLES = 10
WYMIARY = 10
UMAP_PARAMETRY = {
    "n_neighbors": 30,
    "min_dist": 0.0,
    "metric": "euclidean",
    "compatibility_layout": False,
    "optimizer": "adam",
}
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"
OPIS_ARTEFAKTOW = KATALOG / "artefakty.json"
PLIKI = {"skaler": "skaler.joblib", "umap": "umap_10d.joblib", "hdbscan": "hdbscan.joblib"}
KARTY_ZATWIERDZONE = KATALOG_GLOWNY / "docs" / "c1_karty_zatwierdzone.json"


def nowy_umap(ziarno: int, wymiary: int = WYMIARY) -> umap.UMAP:
    return umap.UMAP(n_components=wymiary, random_state=ziarno, **UMAP_PARAMETRY)


def nowy_hdbscan(min_cluster_size: int, min_samples: int = MIN_SAMPLES, pamiec: str | None = None) -> hdbscan.HDBSCAN:
    """HDBSCAN z `prediction_data=True`; `pamiec` to katalog podręczny na drzewo, wspólny dla kilku min_cluster_size."""
    dodatkowe = {"memory": pamiec} if pamiec else {}
    return hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size, min_samples=min_samples, prediction_data=True, **dodatkowe
    )


class Model(ModelSegmentacji):
    KOLUMNY = CECHY_GRUPOWANIA

    def __init__(self, ziarno: int = 0, min_cluster_size: int | None = None, min_samples: int = MIN_SAMPLES) -> None:
        super().__init__(ziarno)
        self.min_cluster_size = min_cluster_size or MIN_CLUSTER_SIZE
        if self.min_cluster_size is None:
            raise ValueError("Podaj min_cluster_size: siatka jeszcze nie wybrała wartości dla tej wersji.")
        self.min_samples = min_samples
        self.skaler: StandardScaler | None = None
        self.umap: umap.UMAP | None = None
        self.hdbscan: hdbscan.HDBSCAN | None = None
        self.indeks_uczacy: pd.Index | None = None

    def dopasuj(self, cechy: pd.DataFrame) -> "Model":
        klienci = cechy[~techniczne(cechy)]
        self.skaler = StandardScaler().fit(macierz(klienci))
        self.umap = nowy_umap(self.ziarno).fit(self.skaler.transform(macierz(klienci)))
        self.hdbscan = nowy_hdbscan(self.min_cluster_size, self.min_samples).fit(self.umap.embedding_)
        self.indeks_uczacy = klienci.index
        return self

    @classmethod
    def z_czesci(
        cls,
        skaler: StandardScaler,
        model_umap: umap.UMAP,
        model_hdbscan: hdbscan.HDBSCAN,
        indeks_uczacy: pd.Index,
        ziarno: int = 0,
    ) -> "Model":
        """Model z gotowych części, np. z siatki, która liczy UMAP raz dla kilku min_cluster_size."""
        model = cls(ziarno, model_hdbscan.min_cluster_size, model_hdbscan.min_samples)
        model.skaler, model.umap, model.hdbscan, model.indeks_uczacy = skaler, model_umap, model_hdbscan, indeks_uczacy
        return model

    def segmenty_uczace(self) -> pd.Series:
        """Segmenty członków, na których model się uczył (`labels_`; szum to `SEGMENT_POZA`)."""
        self._sprawdz_dopasowanie()
        return pd.Series(self.hdbscan.labels_.astype("int64"), index=self.indeks_uczacy, name="segment")

    def przypisz(self, cechy: pd.DataFrame) -> pd.Series:
        self._sprawdz_dopasowanie()
        segment = pd.Series(SEGMENT_POZA, index=cechy.index, name="segment", dtype="int64")
        klienci = ~techniczne(cechy)
        if klienci.any():
            etykiety, _ = hdbscan.approximate_predict(self.hdbscan, self.osadz(cechy[klienci]))
            segment[klienci] = etykiety
        return segment

    def osadz(self, cechy: pd.DataFrame) -> np.ndarray:
        """Współrzędne członków w 10 wymiarach UMAP (standaryzacja, potem `UMAP.transform`)."""
        self._sprawdz_dopasowanie()
        return self.umap.transform(self.skaler.transform(macierz(cechy)))

    def zapisz(self, katalog: Path = KATALOG_ARTEFAKTOW, opis: Path | None = OPIS_ARTEFAKTOW) -> dict:
        """Zapisuje skaler, UMAP i HDBSCAN (joblib) i zwraca opis z sumami SHA-256 plików."""
        self._sprawdz_dopasowanie()
        katalog.mkdir(parents=True, exist_ok=True)
        czesci = {"skaler": self.skaler, "umap": self.umap, "hdbscan": self.hdbscan}
        for nazwa, plik in PLIKI.items():
            joblib.dump(czesci[nazwa], katalog / plik, compress=3)
        joblib.dump(self.indeks_uczacy, katalog / "indeks_uczacy.joblib", compress=3)
        segmenty = self.segmenty_uczace()
        wynik = {
            "ziarno": self.ziarno,
            "min_cluster_size": self.min_cluster_size,
            "min_samples": self.min_samples,
            "wymiary_umap": WYMIARY,
            "umap": UMAP_PARAMETRY,
            "kolumny": list(self.KOLUMNY),
            "czlonkowie_uczacy": len(self.indeks_uczacy),
            "liczebnosci": {str(k): int(v) for k, v in segmenty.value_counts().sort_index().items()},
            "etykiety_sha256": hashlib.sha256(segmenty.to_numpy().tobytes()).hexdigest(),
            "biblioteki": {"umap-learn": _wersja("umap-learn"), "hdbscan": _wersja("hdbscan")},
            "pliki": {
                plik: {"bajty": (katalog / plik).stat().st_size, "sha256": _sha256(katalog / plik)}
                for plik in [*PLIKI.values(), "indeks_uczacy.joblib"]
            },
        }
        if opis is not None:
            opis.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return wynik

    @classmethod
    def wczytaj(cls, katalog: Path = KATALOG_ARTEFAKTOW) -> "Model":
        if not (katalog / PLIKI["hdbscan"]).exists():
            raise FileNotFoundError(
                f"Brak artefaktów w {katalog}. Odtwórz je: "
                "PYTHONPATH=api poetry run python -m api.ai.segmentacja.versions.v2_hdbscan.model --t0 2026-09-30"
            )
        czesci = {nazwa: joblib.load(katalog / plik) for nazwa, plik in PLIKI.items()}
        indeks = joblib.load(katalog / "indeks_uczacy.joblib")
        return cls.z_czesci(czesci["skaler"], czesci["umap"], czesci["hdbscan"], indeks)

    @classmethod
    def opisy_segmentow(cls, sciezka: Path = KARTY_ZATWIERDZONE) -> dict[int, OpisSegmentu]:
        """Nazwy i pierwsze zdania opisów z zatwierdzonych kart; brak pliku to brak zatwierdzonych kart."""
        if not sciezka.exists():
            return {}
        zatwierdzone = json.loads(sciezka.read_text(encoding="utf-8"))
        if zatwierdzone.get("wersja_modelu") != KATALOG.name:
            raise ValueError(
                f"{sciezka}: karty opisują wersję {zatwierdzone.get('wersja_modelu')}, a nie {KATALOG.name}."
            )
        return {
            int(k["segment"]): OpisSegmentu(int(k["segment"]), k["nazwa"], krotki_opis(k["karta"]["opis"]))
            for k in zatwierdzone["karty"]
        }

    def _sprawdz_dopasowanie(self) -> None:
        if self.skaler is None or self.umap is None or self.hdbscan is None:
            raise RuntimeError("Model nie jest dopasowany: najpierw dopasuj() albo wczytaj().")


def macierz(cechy: pd.DataFrame) -> np.ndarray:
    return cechy[list(CECHY_GRUPOWANIA)].to_numpy(dtype=float)


def techniczne(cechy: pd.DataFrame) -> pd.Series:
    """Konta techniczne: kolumna `konto_techniczne`, a gdy jej nie ma (tabela `cechy_segmentacji`), żadne."""
    if KOLUMNA_TECHNICZNA not in cechy.columns:
        return pd.Series(False, index=cechy.index)
    return cechy[KOLUMNA_TECHNICZNA].astype(bool)


def _sha256(plik: Path) -> str:
    h = hashlib.sha256()
    with plik.open("rb") as f:
        for kawalek in iter(lambda: f.read(1 << 20), b""):
            h.update(kawalek)
    return h.hexdigest()


def _wersja(pakiet: str) -> str:
    from importlib.metadata import version

    return version(pakiet)


def main() -> None:
    from api.adapters.db.polaczenie import polacz
    from api.ai.segmentacja.cechy import wczytaj_cechy

    parser = argparse.ArgumentParser(description="Uczy Segmentację v4 (v2_hdbscan) i zapisuje artefakty.")
    parser.add_argument("--t0", type=date.fromisoformat, default=date(2026, 9, 30), help="dzień migawki cech")
    t0 = parser.parse_args().t0
    con = polacz()
    try:
        cechy = wczytaj_cechy(con, t0)
    finally:
        con.close()
    opis = Model().dopasuj(cechy).zapisz()
    print(json.dumps({k: opis[k] for k in ("min_cluster_size", "liczebnosci", "etykiety_sha256")}, indent=2))


if __name__ == "__main__":
    main()
