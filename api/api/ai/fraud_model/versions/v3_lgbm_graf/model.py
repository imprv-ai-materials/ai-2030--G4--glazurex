"""Nadużycia v3, LightGBM z cechami grafu (katalog `v3_lgbm_graf`): v3 i osiem cech grafu powiązań kont.

Wszystko jak w Nadużyciach v3 (`versions/v3_lgbm`, docs/c2_lgbm.md): symulacja wdrożenia w dniu T = 2026-01-01,
uczenie na zdarzeniach 2024-01-01 - 2025-06-30 z etykietami sprzed T, wybór wariantu (wagi klas albo próbkowanie
uczciwych) tą samą regułą na kalibracji 2025-07 - 2025-09, kalibracja Platta na tym samym okresie, Q4 2025 wyłączony,
test Q1 2026, te same parametry LightGBM. Jedyna zmiana: do cech `cechy_zdarzen` dochodzi osiem cech z tabeli
`cechy_grafu` (`ai/fraud_model/graf/`, docs/c2_graf.md), liczonych tylko z krawędzi z 30 dni przed zdarzeniem
i z etykiet sąsiadów z `data_etykiety` wcześniejszą niż dzień zdarzenia.

Moduł jest też podstawą dwóch wersji z celowym przeciekiem (`versions/v3_lgbm_przeciek_sasiedzi`,
`versions/v3_lgbm_przeciek_status`, docs/c2_przecieki.md): klasa `Model` bierze listy cech i zapytanie z atrybutów
klasy, więc wersja pochodna zmienia tylko je. Moduł `versions/v3_lgbm` zostaje bez zmian (jego wiersz w
`evals/porownanie.md` musi dać się odtworzyć).

LightGBM ładujemy dopiero w funkcjach, a priorytety liczymy w osobnym procesie, gdy w procesie jest PyTorch
(`ai/fraud_model/__init__.py`). Uczenie obu wariantów, wybór, kalibracja i zapis artefaktów (poza gitem, sumy SHA-256 w
`artefakty.json`), z katalogu głównego, gdy są tabele `cechy_zdarzen` i `cechy_grafu`:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_graf.model
"""

import argparse
import hashlib
import importlib
import json
import os
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path
from types import ModuleType

import joblib
import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.fraud_model.versions.v3_lgbm import model as v3

NAZWA = "Nadużycia v3, LightGBM z cechami grafu"
OPIS = (
    "Nadużycia v3 (LightGBM, symulacja wdrożenia 2026-01-01, wybór wariantu i kalibracja Platta na 2025-07 - 2025-09) "
    "i osiem cech grafu powiązań kont z tabeli cechy_grafu (30 dni przed zdarzeniem, etykiety sąsiadów sprzed dnia "
    "zdarzenia); bez blokad."
)
# Priorytet to prawdopodobieństwo po kalibracji Platta (base.py). Wersje z przeciekiem dziedziczą klasę Model,
# ale nie ten znacznik modułu.
PRAWDOPODOBIENSTWO = True

CECHY_GRAFU = (
    "konta_urzadzenia_30d",
    "konta_karty_30d",
    "wezly_komponentu",
    "konta_komponentu",
    "polecenia_w_komponencie",
    "wiek_najmlodszego_konta_dni",
    "sasiedzi_30d",
    "sasiedzi_z_etykieta",
)


def _sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


class Model(v3.Model):
    """LightGBM z v3 na cechach z atrybutów klasy (`LICZBOWE`, `KATEGORIE`) i z zapytania `zapytanie_cech`."""

    KATALOG = Path(__file__).resolve().parent
    LICZBOWE: tuple[str, ...] = v3.LICZBOWE + CECHY_GRAFU
    KATEGORIE: dict[str, tuple[str, ...]] = v3.KATEGORIE
    # Kolumny grafu dołączane do `cechy_zdarzen` (alias g) i dodatkowe złączenia wersji pochodnych.
    KOLUMNY_ZAPYTANIA: tuple[str, ...] = tuple(f"g.{k}" for k in CECHY_GRAFU)
    ZLACZENIA_ZAPYTANIA: str = ""

    @classmethod
    def zapytanie_cech(cls) -> str:
        return f"""
            SELECT c.*, {", ".join(cls.KOLUMNY_ZAPYTANIA)}
            FROM cechy_zdarzen c
            JOIN cechy_grafu g USING (id_zdarzenia)
            {cls.ZLACZENIA_ZAPYTANIA}
            WHERE c.czas_lokalny >= $od::TIMESTAMP AND c.czas_lokalny < $do::TIMESTAMP
            ORDER BY c.id_zdarzenia
        """

    @classmethod
    def wczytaj_cechy(cls, con, od: str, do: str) -> pd.DataFrame:
        """Cechy zdarzeń z czasem lokalnym w [od, do) z kolumnami wersji; każde zdarzenie dokładnie raz."""
        cechy = con.execute(cls.zapytanie_cech(), {"od": od, "do": do}).df().set_index("id_zdarzenia")
        ile = con.execute(
            "SELECT count(*) FROM cechy_zdarzen WHERE czas_lokalny >= $od::TIMESTAMP AND czas_lokalny < $do::TIMESTAMP",
            {"od": od, "do": do},
        ).fetchone()[0]
        if len(cechy) != ile or not cechy.index.is_unique:
            raise ValueError(f"Złączenie cech daje {len(cechy)} wierszy zamiast {ile}: przelicz cechy_grafu.")
        return cechy

    def macierz(self, cechy: pd.DataFrame) -> pd.DataFrame:
        """Wejście LightGBM: cechy liczbowe jako float (braki zostają), kategorie o stałej liście wartości."""
        nieznane = {k: sorted(set(cechy[k].dropna()) - set(w)) for k, w in self.KATEGORIE.items()}
        if any(nieznane.values()):
            raise ValueError(f"Wartości spoza listy kategorii: {nieznane}")
        x = pd.DataFrame({k: cechy[k].astype("float64") for k in self.LICZBOWE}, index=cechy.index)
        for k, wartosci in self.KATEGORIE.items():
            x[k] = pd.Categorical(cechy[k], categories=list(wartosci))
        return x

    def dopasuj(self, cechy: pd.DataFrame, etykiety: pd.Series | None = None) -> "Model":
        if etykiety is None:
            raise ValueError("Model nadzorowany potrzebuje etykiet znanych w dniu wdrożenia.")
        y = etykiety.reindex(cechy.index)
        if y.isna().any():
            raise ValueError("Każde zdarzenie uczące musi mieć etykietę 0 albo 1.")
        import lightgbm as lgb

        y = y.astype(int)
        x = self.macierz(cechy)
        naduzycia, uczciwe = int(y.sum()), int((y == 0).sum())
        parametry = {**v3.PARAMETRY_LGBM, "random_state": self.ziarno}
        if self.wariant == "wagi_klas":
            parametry["scale_pos_weight"] = uczciwe / naduzycia
        else:
            rng = np.random.default_rng(self.ziarno)
            ile = min(v3.UCZCIWE_NA_NADUZYCIE * naduzycia, uczciwe)
            wybrane_uczciwe = rng.choice(np.flatnonzero(y.to_numpy() == 0), size=ile, replace=False)
            wiersze = np.sort(np.concatenate([np.flatnonzero(y.to_numpy() == 1), wybrane_uczciwe]))
            x, y = x.iloc[wiersze], y.iloc[wiersze]
        self.klasyfikator = lgb.LGBMClassifier(**parametry).fit(x, y)
        self.platt = None
        self.uczenie = {
            "zdarzenia": int(len(cechy)),
            "naduzycia": naduzycia,
            "uczciwe": uczciwe,
            "wiersze_uczace": int(len(y)),
            "uczciwe_w_uczeniu": int((y == 0).sum()),
            "scale_pos_weight": parametry.get("scale_pos_weight"),
        }
        return self

    def wynik(self, cechy: pd.DataFrame) -> pd.Series:
        """Surowe prawdopodobieństwo klasy „nadużycie” z LightGBM (przed kalibracją)."""
        if self.klasyfikator is None:
            raise ValueError("Model nie jest dopasowany: najpierw dopasuj() albo wczytaj().")
        return pd.Series(self.klasyfikator.predict_proba(self.macierz(cechy))[:, 1], index=cechy.index, name="wynik")

    def zapisz(self, odrzucony: "Model", wybor: dict) -> dict:
        """Zapisuje wybrany wariant (`model.joblib`) i odrzucony (`wariant_odrzucony.joblib`) z opisem i SHA-256."""
        if self.platt is None or odrzucony.platt is None:
            raise ValueError("Przed zapisem oba warianty muszą być skalibrowane.")
        katalog = self.KATALOG / "artefakty"
        katalog.mkdir(parents=True, exist_ok=True)
        pliki = {"model.joblib": self, "wariant_odrzucony.joblib": odrzucony}
        for nazwa, model in pliki.items():
            joblib.dump(model, katalog / nazwa, compress=3)
        opis = {
            "wersja": self.KATALOG.name,
            "dzien_wdrozenia_T": v3.T,
            "okres_uczenia": {"od": v3.OKRES_UCZENIA[0], "do_wylacznie": v3.OKRES_UCZENIA[1]},
            "okres_kalibracji": {"od": v3.OKRES_KALIBRACJI[0], "do_wylacznie": v3.OKRES_KALIBRACJI[1]},
            "embargo": {"od": v3.EMBARGO[0], "do_wylacznie": v3.EMBARGO[1]},
            "etykiety": f"data_etykiety < {v3.T}",
            "ziarno": self.ziarno,
            "parametry_lgbm": v3.PARAMETRY_LGBM,
            "uczciwe_na_naduzycie_w_probkowaniu": v3.UCZCIWE_NA_NADUZYCIE,
            "cechy_liczbowe": list(self.LICZBOWE),
            "cechy_kategorialne": {k: list(v) for k, v in self.KATEGORIE.items()},
            "wybor_wariantu": wybor,
            "warianty": {
                m.wariant: {"plik": nazwa, "uczenie": m.uczenie, "kalibracja": m.kalibracja}
                for nazwa, m in pliki.items()
            },
            "biblioteki": {b: version(b) for b in ("lightgbm", "scikit-learn", "numpy", "pandas", "networkx")},
            "pliki": {
                nazwa: {"bajty": (katalog / nazwa).stat().st_size, "sha256": _sha256(katalog / nazwa)}
                for nazwa in pliki
            },
        }
        (self.KATALOG / "artefakty.json").write_text(
            json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return opis


# ----------------------------------------------------------------------------- wspólne dla wersji z tej rodziny


def priorytety_modulu(modul: ModuleType, con, od: str, do: str) -> pd.DataFrame:
    """Priorytet zapisanego modelu wersji dla zdarzeń z [od, do); w osobnym procesie, gdy jest PyTorch."""
    if "torch" not in sys.modules:
        return v3.ranking(modul.Model.wczytaj(), modul.Model.wczytaj_cechy(con, od, do))
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "priorytety.parquet"
        sciezka_api = str(KATALOG_GLOWNY / "api")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in (sciezka_api, os.environ.get("PYTHONPATH")) if p)}
        subprocess.run(
            [sys.executable, "-m", modul.__name__, "--priorytety", od, do, "--wyjscie", str(plik)],
            cwd=KATALOG_GLOWNY,
            env=env,
            check=True,
        )
        wynik = pd.read_parquet(plik)
    wynik["blokada"] = wynik["blokada"].astype(bool)
    return wynik


def ucz_i_zapisz(modul: ModuleType) -> dict:
    """Uczy oba warianty, wybiera jeden regułą v3 na okresie kalibracji, kalibruje oba i zapisuje artefakty."""
    from api.ai.fraud_model.evals.porownanie import grupy_wyboru, miary, zbior_oceny

    con = polacz()
    try:
        uczace = modul.Model.wczytaj_cechy(con, *v3.OKRES_UCZENIA)
        y_uczace = v3.etykiety_znane(con, *v3.OKRES_UCZENIA)
        kalibracja = modul.Model.wczytaj_cechy(con, *v3.OKRES_KALIBRACJI)
        y_kalibracja = v3.etykiety_znane(con, *v3.OKRES_KALIBRACJI)
        zbior_kalibracji = zbior_oceny(con, *v3.OKRES_KALIBRACJI, etykiety_przed=v3.T)
    finally:
        con.close()
    modele, miary_wariantow = {}, {}
    for w in v3.WARIANTY:
        model = modul.Model(ziarno=0, wariant=w).dopasuj(uczace, y_uczace).kalibruj(kalibracja, y_kalibracja)
        modele[w] = model
        miary_wariantow[w] = miary(grupy_wyboru(zbior_kalibracji, v3.ranking(model, kalibracja)))
        print(f"{w}: kalibracja {miary_wariantow[w]['zlapane']} z {miary_wariantow[w]['naduzycia']} złapanych")
    wybrany = v3.wybierz_wariant(miary_wariantow)
    odrzucony = next(w for w in v3.WARIANTY if w != wybrany)
    wybor = {
        "regula": f"więcej złapanych w top 100 dziennie na kalibracji; różnica < {v3.ROZNICA_WYBORU} → recall ważony",
        "wybrany": wybrany,
        "odrzucony": odrzucony,
        "miary_kalibracji": miary_wariantow,
    }
    opis = modele[wybrany].zapisz(modele[odrzucony], wybor)
    print(f"Wybrany wariant: {wybrany}; zapisano {modul.Model.KATALOG / 'artefakty.json'}")
    return opis


def main_modulu(nazwa_modulu: str) -> None:
    """Wspólne wejście z wiersza poleceń: uczenie albo `--priorytety OD DO --wyjscie plik.parquet`."""
    parser = argparse.ArgumentParser(description="Wersja z rodziny Nadużyć v3: uczenie albo priorytety.")
    parser.add_argument("--priorytety", nargs=2, metavar=("OD", "DO"), help="tylko priorytety dla [OD, DO)")
    parser.add_argument("--wyjscie", type=Path, help="plik Parquet z priorytetami (z --priorytety)")
    argumenty = parser.parse_args()
    # Moduł z pełnej nazwy, a nie `__main__`: tylko taką klasę da się potem wczytać z artefaktów.
    modul = importlib.import_module(nazwa_modulu)
    if argumenty.priorytety:
        con = polacz()
        try:
            wynik = v3.ranking(modul.Model.wczytaj(), modul.Model.wczytaj_cechy(con, *argumenty.priorytety))
        finally:
            con.close()
        wynik.to_parquet(argumenty.wyjscie, index=False)
        return
    ucz_i_zapisz(modul)


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """Priorytet zapisanego modelu dla każdego zdarzenia z czasem lokalnym w [od, do); bez blokad."""
    return priorytety_modulu(importlib.import_module(__name__), con, od, do)


if __name__ == "__main__":
    main_modulu("api.ai.fraud_model.versions.v3_lgbm_graf.model")
