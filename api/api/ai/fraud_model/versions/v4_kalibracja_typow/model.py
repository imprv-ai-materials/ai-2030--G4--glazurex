"""Nadużycia v4 (katalog `v4_kalibracja_typow`): LightGBM z `v3_lgbm_graf` i kalibracja izotoniczna w każdym typie.

Klasyfikator LightGBM jest ten sam co w `v3_lgbm_graf` (wczytany z jego artefaktów i sprawdzony sumą SHA-256, bez
uczenia od nowa): te same cechy `cechy_zdarzen` i `cechy_grafu`, symulacja wdrożenia T = 2026-01-01. Zmienia się tylko
kalibracja surowego wyniku: zamiast jednej regresji Platta dla wszystkich zdarzeń osobna regresja izotoniczna dla
zamówień, zwrotów i operacji punktowych (`ai/fraud_model/kalibracja.py`, wariant `izotoniczna_w_typach`), dopasowana
na tym samym okresie kalibracji co v3 (2025-07-01 – 2025-09-30, etykiety sprzed T). Wariant wybrała reguła zapisana
przed porównaniem w `evals/c2_kalibracja.py` (najniższy Brier poza próbą wśród wariantów lepszych od wspólnej Platta,
bez spadku AUC; docs/c2_decyzja.md).

`priorytet` to prawdopodobieństwo nadużycia w jednej skali dla wszystkich typów (`PRAWDOPODOBIENSTWO = True`), więc
wersji może używać decyzja kosztowa w `contexts_boundaries/ryzyko_bc/decyzja.py`. Regresja izotoniczna daje schodki:
wiele zdarzeń ma to samo p (remisy w kolejce rozstrzyga decyzja). Wersja nie blokuje (blokady to decyzja kontekstu).

Budowa artefaktów (z katalogu głównego, gdy są tabele `cechy_zdarzen`, `cechy_grafu` i artefakty `v3_lgbm_graf`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_kalibracja_typow.model
"""

import argparse
import importlib
import json
from importlib.metadata import version
from pathlib import Path

import joblib
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.kalibracja import Kalibracja
from api.ai.fraud_model.versions.v3_lgbm import model as v3
from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf

NAZWA = "Nadużycia v4, LightGBM z grafem, kalibracja izotoniczna w typach"
OPIS = (
    "Klasyfikator LightGBM z v3_lgbm_graf bez zmian; kalibracja izotoniczna osobno dla zamówień, zwrotów i operacji "
    "punktowych na 2025-07 - 2025-09 z etykietami sprzed 2026-01-01; priorytet to prawdopodobieństwo; bez blokad."
)
PRAWDOPODOBIENSTWO = True
WARIANT_KALIBRACJI = "izotoniczna_w_typach"
MODEL_BAZOWY = "v3_lgbm_graf"


class Model(graf.Model):
    """LightGBM z `v3_lgbm_graf` (`wynik`) i kalibracja w typach zdarzeń (`priorytet`)."""

    KATALOG = Path(__file__).resolve().parent

    def __init__(self, ziarno: int = 0, wariant: str = "probkowanie") -> None:
        super().__init__(ziarno, wariant)
        self.kalibracja_typow: Kalibracja | None = None
        self.kalibracja_opis: dict = {}

    @classmethod
    def z_modelu_bazowego(cls, bazowy: graf.Model) -> "Model":
        """Nowy model z klasyfikatorem `v3_lgbm_graf` (ten sam obiekt LightGBM, bez uczenia)."""
        model = cls(ziarno=bazowy.ziarno, wariant=bazowy.wariant)
        model.klasyfikator = bazowy.klasyfikator
        model.platt = bazowy.platt
        model.uczenie = bazowy.uczenie
        model.kalibracja = bazowy.kalibracja
        return model

    def dopasuj(self, cechy: pd.DataFrame, etykiety: pd.Series | None = None) -> "Model":
        raise NotImplementedError("v4 nie uczy LightGBM: bierze klasyfikator v3_lgbm_graf (z_modelu_bazowego).")

    def kalibruj_w_typach(self, cechy: pd.DataFrame, etykiety: pd.Series) -> "Model":
        y = etykiety.reindex(cechy.index)
        if y.isna().any():
            raise ValueError("Każde zdarzenie kalibracji musi mieć etykietę 0 albo 1.")
        typ = cechy["typ_zdarzenia"].to_numpy()
        self.kalibracja_typow = Kalibracja(WARIANT_KALIBRACJI).dopasuj(self.wynik(cechy).to_numpy(), y.to_numpy(), typ)
        self.kalibracja_opis = {
            "zdarzenia": int(len(y)),
            "naduzycia": int(y.sum()),
            "naduzycia_w_typach": {t: int(y[cechy["typ_zdarzenia"] == t].sum()) for t in sorted(set(typ))},
            **self.kalibracja_typow.opis(),
        }
        return self

    def priorytet(self, cechy: pd.DataFrame) -> pd.Series:
        if self.kalibracja_typow is None:
            raise ValueError("Model nie ma kalibracji w typach: najpierw kalibruj_w_typach() albo wczytaj().")
        p = self.kalibracja_typow.p(self.wynik(cechy).to_numpy(), cechy["typ_zdarzenia"].to_numpy())
        return pd.Series(p, index=cechy.index, name="priorytet")

    def wynik_surowy(self, cechy: pd.DataFrame) -> pd.Series:
        """Prawdopodobieństwo z LightGBM przed kalibracją; rozróżnia zdarzenia z tym samym schodkiem kalibracji."""
        return self.wynik(cechy).rename("wynik_surowy")

    def wplyw_cech(self, cechy: pd.DataFrame) -> pd.DataFrame:
        """Wkłady cech w surowy wynik LightGBM (logit przed kalibracją, metoda TreeSHAP z `pred_contrib`).

        Kalibracja izotoniczna w typie jest niemalejąca, więc cecha, która podnosi surowy wynik, nie obniża p.
        Suma wkładów i wyrazu wolnego (ostatnia kolumna LightGBM, tu pominięta) to logit surowego prawdopodobieństwa.
        """
        if self.klasyfikator is None:
            raise ValueError("Model nie jest dopasowany: najpierw wczytaj().")
        x = self.macierz(cechy)
        wklady = self.klasyfikator.predict(x, pred_contrib=True)
        return pd.DataFrame(wklady[:, :-1], index=cechy.index, columns=list(x.columns))

    def zapisz_v4(self) -> dict:
        """Zapisuje `artefakty/model.joblib` i opis z sumami SHA-256 (także modelu bazowego) w `artefakty.json`."""
        katalog = self.KATALOG / "artefakty"
        katalog.mkdir(parents=True, exist_ok=True)
        joblib.dump(self, katalog / "model.joblib", compress=3)
        bazowy = json.loads((graf.Model.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
        opis = {
            "wersja": self.KATALOG.name,
            "model_bazowy": {
                "wersja": MODEL_BAZOWY,
                "plik": "model.joblib",
                "sha256": bazowy["pliki"]["model.joblib"]["sha256"],
                "wariant": bazowy["wybor_wariantu"]["wybrany"],
            },
            "dzien_wdrozenia_T": v3.T,
            "okres_kalibracji": {"od": v3.OKRES_KALIBRACJI[0], "do_wylacznie": v3.OKRES_KALIBRACJI[1]},
            "etykiety_kalibracji": f"data_etykiety < {v3.T}",
            "kalibracja": self.kalibracja_opis,
            "wybor_kalibracji": "api/api/ai/fraud_model/evals/c2_kalibracja.py (wyniki_c2_kalibracja.json)",
            "biblioteki": {b: version(b) for b in ("lightgbm", "scikit-learn", "numpy", "pandas")},
            "pliki": {
                "model.joblib": {
                    "bajty": (katalog / "model.joblib").stat().st_size,
                    "sha256": graf._sha256(katalog / "model.joblib"),
                }
            },
        }
        (self.KATALOG / "artefakty.json").write_text(
            json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return opis


def zbuduj() -> dict:
    """Klasyfikator z `v3_lgbm_graf` + kalibracja izotoniczna w typach na okresie kalibracji; zapis artefaktów."""
    con = polacz()
    try:
        cechy = Model.wczytaj_cechy(con, *v3.OKRES_KALIBRACJI)
        y = v3.etykiety_znane(con, *v3.OKRES_KALIBRACJI)
    finally:
        con.close()
    modul = importlib.import_module("api.ai.fraud_model.versions.v4_kalibracja_typow.model")
    model = modul.Model.z_modelu_bazowego(graf.Model.wczytaj()).kalibruj_w_typach(cechy, y)
    opis = model.zapisz_v4()
    print(json.dumps(opis["kalibracja"], ensure_ascii=False))
    return opis


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """Prawdopodobieństwo nadużycia z zapisanego modelu dla zdarzeń z czasem lokalnym w [od, do); bez blokad."""
    return graf.priorytety_modulu(importlib.import_module(__name__), con, od, do)


def main() -> None:
    parser = argparse.ArgumentParser(description="Nadużycia v4: budowa artefaktów albo priorytety.")
    parser.add_argument("--priorytety", nargs=2, metavar=("OD", "DO"), help="tylko priorytety dla [OD, DO)")
    parser.add_argument("--wyjscie", type=Path, help="plik Parquet z priorytetami (z --priorytety)")
    argumenty = parser.parse_args()
    if argumenty.priorytety:
        # Moduł z pełnej nazwy, a nie `__main__`: tylko taką klasę da się wczytać z artefaktów.
        graf.main_modulu("api.ai.fraud_model.versions.v4_kalibracja_typow.model")
        return
    zbuduj()


if __name__ == "__main__":
    main()
