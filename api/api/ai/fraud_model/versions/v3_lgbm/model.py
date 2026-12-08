"""Nadużycia v3, LightGBM (katalog `v3_lgbm`): model uczony na etykietach w symulacji wdrożenia w dniu T = 2026-01-01.

Symulacja odtwarza to, co zespół ryzyka mógłby zrobić 1 stycznia 2026, wiedząc tylko to, co było wiadomo tego dnia
(czas lokalny Europe/Warsaw, tabela `cechy_zdarzen`):
- uczenie: zdarzenia 2024-01-01 - 2025-06-30; etykieta 1 tylko wtedy, gdy `ryzyko_etykiety.data_etykiety` < T;
- kalibracja: zdarzenia 2025-07-01 - 2025-09-30, etykiety też tylko sprzed T; służy do wyboru wariantu i do kalibracji
  prawdopodobieństw, nie do uczenia drzew;
- embargo: zdarzenia 2025-10-01 - 2025-12-31 nie są używane do niczego (ich etykiety w dniu T dopiero dochodzą,
  `docs/c2_dojrzalosc.md`);
- test: Q1 2026 z etykietami z eksportu, tylko do oceny (`evals/porownanie.py`), nie do strojenia.

Model: jeden klasyfikator LightGBM (biblioteka `lightgbm`) dla wszystkich typów zdarzeń, na surowych cechach
z `cechy_zdarzen`: typ, rodzaj zdarzenia i metoda płatności jako cechy kategorialne, pozostałe cechy liczbowo, braki
(NULL) zostają brakami, bo drzewa LightGBM same wybierają dla nich gałąź. Bez czasu kalendarzowego (tylko godzina),
żeby model nie uczył się dat. Parametry ustalone przed pierwszym uczeniem, bez strojenia: 400 drzew, tempo uczenia 0,03,
15 liści, co najmniej 50 zdarzeń w liściu, 80% wierszy (losowanych co drzewo) i 80% cech na drzewo, L2 = 1, tryb
deterministyczny, 4 wątki, ziarno 0.

Etykiet jest ok. 0,2% zdarzeń, więc porównujemy dwa sposoby wyrównania klas (polecenie: „wagi klas albo próbkowanie
uczciwych - porównaj”):
- `wagi_klas`: wszystkie zdarzenia uczące, nadużycie z wagą liczba uczciwych / liczba nadużyć (`scale_pos_weight`;
  dokumentacja LightGBM zaleca ten parametr zamiast `class_weight` dla dwóch klas);
- `probkowanie`: wszystkie nadużycia i 20 losowych uczciwych zdarzeń na każde nadużycie (bez zwracania, ziarno),
  bez wag.
Reguła wyboru zapisana przed uczeniem: wygrywa wariant z większą liczbą złapanych nadużyć w top 100 dziennie na okresie
kalibracji (ta sama miara co w `evals/porownanie.py`, etykiety sprzed T); przy różnicy mniejszej niż 2 nadużycia wygrywa
wyższy recall ważony wartością. Wybrany wariant to wersja (`artefakty/model.joblib`), drugi zapisujemy obok
(`artefakty/wariant_odrzucony.joblib`), żeby jego wynik dało się odtworzyć.

Kalibracja (Platt): regresja logistyczna etykiety na logit surowego prawdopodobieństwa modelu, na zdarzeniach okresu
kalibracji. Obie metody wyrównania klas zawyżają prawdopodobieństwa (ostrzega o tym dokumentacja LightGBM), a po
kalibracji `priorytet` to szacowane prawdopodobieństwo, że zdarzenie ma etykietę nadużycia, wspólne dla wszystkich
typów. Kalibracja jest rosnąca, więc nie zmienia kolejności zdarzeń; ujemne nachylenie przerywa zapis.

Uczenie obu wariantów, wybór, kalibracja i zapis artefaktów (`artefakty/` poza gitem, opis z sumami SHA-256
w `artefakty.json`), z katalogu głównego repozytorium, gdy tabela `cechy_zdarzen` już jest:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm.model

LightGBM i PyTorch nie mogą liczyć w jednym procesie (opis w `ai/fraud_model/__init__.py`). Moduł importuje więc
LightGBM dopiero w funkcjach, a `priorytety` liczy w osobnym procesie, gdy PyTorch jest już załadowany (np. w
`evals/porownanie.py` po ocenie `v2_ae`): `python -m … --priorytety OD DO --wyjscie plik.parquet`.
"""

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.fraud_model.base import TYPY_ZDARZEN, ModelNadzorowany
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy

NAZWA = "Nadużycia v3, LightGBM"
OPIS = (
    "LightGBM uczony na etykietach w symulacji wdrożenia 2026-01-01: uczenie 2024-01-01 - 2025-06-30 z etykietami "
    "znanymi przed 2026-01-01, wybór wariantu i kalibracja Platta na 2025-07 - 2025-09, Q4 2025 wyłączony (embargo); "
    "priorytet to skalibrowane prawdopodobieństwo nadużycia, wspólne dla typów; bez blokad."
)

T = "2026-01-01"
OKRES_UCZENIA = ("2024-01-01", "2025-07-01")
OKRES_KALIBRACJI = ("2025-07-01", "2025-10-01")
EMBARGO = ("2025-10-01", "2026-01-01")
WARIANTY = ("wagi_klas", "probkowanie")
UCZCIWE_NA_NADUZYCIE = 20
ROZNICA_WYBORU = 2
PARAMETRY_LGBM = {
    "n_estimators": 400,
    "learning_rate": 0.03,
    "num_leaves": 15,
    "min_child_samples": 50,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "reg_lambda": 1.0,
    "deterministic": True,
    "force_row_wise": True,
    "n_jobs": 4,
    "verbose": -1,
}
KATEGORIE = {
    "typ_zdarzenia": TYPY_ZDARZEN,
    "rodzaj_zdarzenia": ("zamowienie", "zwrot", "wymiana", "polecenie", "opinia"),
    "metoda_platnosci": ("karta", "blik", "przelew", "raty", "pobranie"),
}
LICZBOWE = (
    "kwota_pln",
    "godzina_lokalna",
    "zamowienia_urzadzenia_1h",
    "zamowienia_urzadzenia_24h",
    "konta_urzadzenia_7d",
    "karty_konta_24h",
    "odmowy_urzadzenia_60min",
    "wiek_konta_dni",
    "wczesniejsze_zdarzenia_konta",
    "kwota_do_mediany_konta",
    "nowe_urzadzenie_konta",
    "zmiana_adresu_na_paczkomat",
    "zwroty_konta_90d",
    "polecenia_czlonka_bez_weryfikacji",
    "wymiany_punktow_czlonka_24h",
)
LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"


def macierz(cechy: pd.DataFrame) -> pd.DataFrame:
    """Wejście LightGBM: cechy liczbowe jako float (braki zostają), kategorie o stałej liście wartości."""
    nieznane = {
        k: sorted(set(cechy[k].dropna()) - set(wartosci)) for k, wartosci in KATEGORIE.items() if k in cechy.columns
    }
    if any(nieznane.values()):
        raise ValueError(f"Wartości spoza listy kategorii: {nieznane}")
    x = pd.DataFrame({k: cechy[k].astype("float64") for k in LICZBOWE}, index=cechy.index)
    for k, wartosci in KATEGORIE.items():
        x[k] = pd.Categorical(cechy[k], categories=list(wartosci))
    return x


def etykiety_znane(con, od: str, do: str, przed: str = T) -> pd.Series:
    """1, gdy zdarzenie z czasem lokalnym w [od, do) ma etykietę z `data_etykiety` < `przed`; indeks `id_zdarzenia`."""
    df = con.execute(
        f"""
        SELECT r.id_zdarzenia, (e.id_zdarzenia IS NOT NULL)::INTEGER AS etykieta
        FROM ryzyko_zdarzenia r
        LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
        WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
        ORDER BY r.id_zdarzenia
        """,
        {"od": od, "do": do, "przed": przed},
    ).df()
    return df.set_index("id_zdarzenia")["etykieta"]


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


class Model(ModelNadzorowany):
    KATALOG = Path(__file__).resolve().parent

    def __init__(self, ziarno: int = 0, wariant: str = "wagi_klas") -> None:
        if wariant not in WARIANTY:
            raise ValueError(f"Nieznany wariant {wariant}; znane: {WARIANTY}")
        super().__init__(ziarno)
        self.wariant = wariant
        self.klasyfikator = None  # lightgbm.LGBMClassifier po dopasuj()
        self.platt: tuple[float, float] | None = None
        self.uczenie: dict = {}
        self.kalibracja: dict = {}

    def dopasuj(self, cechy: pd.DataFrame, etykiety: pd.Series | None = None) -> "Model":
        if etykiety is None:
            raise ValueError("Model nadzorowany potrzebuje etykiet znanych w dniu wdrożenia.")
        y = etykiety.reindex(cechy.index)
        if y.isna().any():
            raise ValueError("Każde zdarzenie uczące musi mieć etykietę 0 albo 1.")
        import lightgbm as lgb

        y = y.astype(int)
        x = macierz(cechy)
        naduzycia, uczciwe = int(y.sum()), int((y == 0).sum())
        parametry = {**PARAMETRY_LGBM, "random_state": self.ziarno}
        if self.wariant == "wagi_klas":
            parametry["scale_pos_weight"] = uczciwe / naduzycia
        else:
            rng = np.random.default_rng(self.ziarno)
            ile = min(UCZCIWE_NA_NADUZYCIE * naduzycia, uczciwe)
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
        return pd.Series(self.klasyfikator.predict_proba(macierz(cechy))[:, 1], index=cechy.index, name="wynik")

    def kalibruj(self, cechy: pd.DataFrame, etykiety: pd.Series) -> "Model":
        """Kalibracja Platta na zdarzeniach okresu kalibracji: p = sigmoid(a · logit(wynik) + b), a > 0."""
        y = etykiety.reindex(cechy.index)
        if y.isna().any():
            raise ValueError("Każde zdarzenie kalibracji musi mieć etykietę 0 albo 1.")
        z = _logit(self.wynik(cechy).to_numpy()).reshape(-1, 1)
        reg = LogisticRegression(C=1e6, max_iter=1000).fit(z, y.astype(int).to_numpy())
        a, b = float(reg.coef_[0, 0]), float(reg.intercept_[0])
        if a <= 0:
            raise ValueError(f"Kalibracja odwróciłaby kolejność zdarzeń (nachylenie {a}).")
        self.platt = (a, b)
        self.kalibracja = {"zdarzenia": int(len(y)), "naduzycia": int(y.sum()), "a": a, "b": b}
        return self

    def priorytet(self, cechy: pd.DataFrame) -> pd.Series:
        z = _logit(self.wynik(cechy).to_numpy())
        if self.platt is not None:
            a, b = self.platt
            z = a * z + b
        return pd.Series(1 / (1 + np.exp(-z)), index=cechy.index, name="priorytet")

    def waznosc_cech(self) -> dict[str, int]:
        """Łączny zysk podziałów (gain) każdej cechy, zaokrąglony; do tabel raportu."""
        booster = self.klasyfikator.booster_
        zysk = booster.feature_importance(importance_type="gain")
        return {k: round(float(v), 1) for k, v in sorted(zip(booster.feature_name(), zysk), key=lambda p: -p[1])}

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
            "dzien_wdrozenia_T": T,
            "okres_uczenia": {"od": OKRES_UCZENIA[0], "do_wylacznie": OKRES_UCZENIA[1]},
            "okres_kalibracji": {"od": OKRES_KALIBRACJI[0], "do_wylacznie": OKRES_KALIBRACJI[1]},
            "embargo": {"od": EMBARGO[0], "do_wylacznie": EMBARGO[1]},
            "etykiety": f"data_etykiety < {T}",
            "ziarno": self.ziarno,
            "parametry_lgbm": PARAMETRY_LGBM,
            "uczciwe_na_naduzycie_w_probkowaniu": UCZCIWE_NA_NADUZYCIE,
            "cechy_liczbowe": list(LICZBOWE),
            "cechy_kategorialne": {k: list(v) for k, v in KATEGORIE.items()},
            "wybor_wariantu": wybor,
            "warianty": {
                m.wariant: {"plik": nazwa, "uczenie": m.uczenie, "kalibracja": m.kalibracja}
                for nazwa, m in pliki.items()
            },
            "biblioteki": {b: version(b) for b in ("lightgbm", "scikit-learn", "numpy", "pandas")},
            "pliki": {
                nazwa: {"bajty": (katalog / nazwa).stat().st_size, "sha256": _sha256(katalog / nazwa)}
                for nazwa in pliki
            },
        }
        (self.KATALOG / "artefakty.json").write_text(
            json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return opis

    @classmethod
    def wczytaj(cls, plik: str = "model.joblib") -> "Model":
        sciezka = cls.KATALOG / "artefakty" / plik
        if not sciezka.exists():
            raise FileNotFoundError(
                f"Brak {sciezka}. Wytrenuj wersję z katalogu głównego: "
                "PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm.model"
            )
        opis = json.loads((cls.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
        if _sha256(sciezka) != opis["pliki"][plik]["sha256"]:
            raise ValueError(f"{sciezka} ma inną sumę SHA-256 niż w artefakty.json: to nie jest zapisany model wersji.")
        model = joblib.load(sciezka)
        if not isinstance(model, cls):
            raise TypeError(f"{sciezka} zawiera {type(model).__name__}, a nie {cls.__name__}.")
        return model


def _sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def ranking(model: Model, cechy: pd.DataFrame) -> pd.DataFrame:
    """Wynik w kształcie z kontraktu (`KOLUMNY_WYNIKU`): priorytet i blokada (wersja nie blokuje)."""
    return pd.DataFrame({"id_zdarzenia": cechy.index, "priorytet": model.priorytet(cechy).to_numpy(), "blokada": False})


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """Priorytet zapisanego modelu dla każdego zdarzenia z czasem lokalnym w [od, do); bez blokad.

    Gdy w procesie jest już PyTorch, liczy w osobnym procesie (konflikt OpenMP, `ai/fraud_model/__init__.py`).
    """
    if "torch" in sys.modules:
        return priorytety_w_osobnym_procesie(od, do)
    return ranking(Model.wczytaj(), wczytaj_cechy(con, od, do))


def priorytety_w_osobnym_procesie(od: str, do: str) -> pd.DataFrame:
    """To samo co `priorytety`, policzone w nowym interpreterze bez PyTorch (baza otwarta tylko do odczytu)."""
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "priorytety.parquet"
        sciezka_api = str(KATALOG_GLOWNY / "api")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in (sciezka_api, os.environ.get("PYTHONPATH")) if p)}
        subprocess.run(
            [sys.executable, "-m", __name__, "--priorytety", od, do, "--wyjscie", str(plik)],
            cwd=KATALOG_GLOWNY,
            env=env,
            check=True,
        )
        wynik = pd.read_parquet(plik)
    wynik["blokada"] = wynik["blokada"].astype(bool)
    return wynik


def wybierz_wariant(miary_wariantow: dict[str, dict]) -> str:
    """Reguła wyboru: więcej złapanych na kalibracji; przy różnicy < 2 nadużycia wyższy recall ważony wartością."""
    a, b = WARIANTY
    roznica = miary_wariantow[a]["zlapane"] - miary_wariantow[b]["zlapane"]
    if abs(roznica) >= ROZNICA_WYBORU:
        return a if roznica > 0 else b
    return a if miary_wariantow[a]["recall_wartosc"] >= miary_wariantow[b]["recall_wartosc"] else b


def main() -> None:
    parser = argparse.ArgumentParser(description="Nadużycia v3, LightGBM: uczenie albo priorytety zapisanego modelu.")
    parser.add_argument("--priorytety", nargs=2, metavar=("OD", "DO"), help="tylko priorytety dla [OD, DO)")
    parser.add_argument("--wyjscie", type=Path, help="plik Parquet z priorytetami (z --priorytety)")
    argumenty = parser.parse_args()
    # Klasa z pełnej nazwy modułu, a nie z `__main__`: tylko taką da się potem wczytać z artefaktów.
    from api.ai.fraud_model.versions.v3_lgbm import model as wersja

    if argumenty.priorytety:
        con = polacz()
        try:
            wynik = wersja.ranking(wersja.Model.wczytaj(), wczytaj_cechy(con, *argumenty.priorytety))
        finally:
            con.close()
        wynik.to_parquet(argumenty.wyjscie, index=False)
        return
    ucz_i_zapisz(wersja)


def ucz_i_zapisz(wersja) -> None:
    """Uczy oba warianty, wybiera jeden regułą na okresie kalibracji, kalibruje oba i zapisuje artefakty."""
    # Ocena z evals/ importowana tutaj, bo evals/porownanie.py ładuje ten moduł.
    from api.ai.fraud_model.evals.porownanie import grupy_wyboru, miary, zbior_oceny

    con = polacz()
    try:
        uczace = wczytaj_cechy(con, *OKRES_UCZENIA)
        y_uczace = etykiety_znane(con, *OKRES_UCZENIA)
        kalibracja = wczytaj_cechy(con, *OKRES_KALIBRACJI)
        y_kalibracja = etykiety_znane(con, *OKRES_KALIBRACJI)
        zbior_kalibracji = zbior_oceny(con, *OKRES_KALIBRACJI, etykiety_przed=T)
    finally:
        con.close()
    modele, miary_wariantow = {}, {}
    for w in WARIANTY:
        model = wersja.Model(ziarno=0, wariant=w).dopasuj(uczace, y_uczace).kalibruj(kalibracja, y_kalibracja)
        modele[w] = model
        miary_wariantow[w] = miary(grupy_wyboru(zbior_kalibracji, ranking(model, kalibracja)))
        print(f"{w}: kalibracja {miary_wariantow[w]['zlapane']} z {miary_wariantow[w]['naduzycia']} złapanych")
    wybrany = wybierz_wariant(miary_wariantow)
    odrzucony = next(w for w in WARIANTY if w != wybrany)
    wybor = {
        "regula": f"więcej złapanych w top 100 dziennie na kalibracji; różnica < {ROZNICA_WYBORU} → recall ważony",
        "wybrany": wybrany,
        "odrzucony": odrzucony,
        "miary_kalibracji": miary_wariantow,
    }
    modele[wybrany].zapisz(modele[odrzucony], wybor)
    print(f"Wybrany wariant: {wybrany}; zapisano {Model.KATALOG / 'artefakty.json'}")


if __name__ == "__main__":
    main()
