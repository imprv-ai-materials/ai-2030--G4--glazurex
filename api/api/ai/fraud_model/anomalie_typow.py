"""Wspólna część Nadużyć v2 (`versions/v2_if`, `versions/v2_ae`): osobny detektor anomalii dla każdego typu zdarzenia.

Etykiet nadużyć jest bardzo mało, więc model nie uczy się na nich. Uczy się, jak wygląda zwykłe zdarzenie danego typu
(zamówienie, zwrot, operacja punktowa), i daje każdemu zdarzeniu wynik anomalii: im wyższy, tym zdarzenie mniej
podobne do zwykłych. Wyniki różnych typów i różnych detektorów mają różne skale, więc przed porównaniem sprowadzamy je
do percentyla: jaka część zdarzeń tego typu z okresu uczenia miała wynik nie wyższy. Priorytet 0,999 znaczy, że
zdarzenie jest dziwniejsze niż 99,9% zdarzeń swojego typu z okresu uczenia, bez względu na typ.

Macierz cech typu powstaje z tabeli `cechy_zdarzen` (opisy kolumn: `cechy/katalog.yaml`):
- kwota, wiek konta i liczba wcześniejszych zdarzeń konta: ln(1 + x), bo mają długie ogony;
- iloraz kwoty do mediany konta: ln(x), czyli 0 dla kwoty typowej dla konta;
- godzina: sinus i cosinus kąta godziny na tarczy 24 h, żeby 23 i 0 leżały obok siebie;
- metoda płatności i rodzaj zdarzenia: osobna kolumna 0/1 dla każdej wartości;
- liczniki prędkości i cech typu bez zmian, cechy tak/nie jako 0/1.
Potem, osobno dla każdego typu, na zdarzeniach z okresu uczenia:
1. odrzucamy kolumny zawsze puste (np. metoda płatności przy zwrotach);
2. kolumna, która bywa pusta, dostaje zero w miejsce braku i kolumnę-wskaźnik „pusta” (1, gdy brak); kilka kolumn
   pustych zawsze razem (np. cztery cechy urządzenia) dostaje jeden wspólny wskaźnik;
3. odrzucamy kolumny stałe po wypełnieniu (np. `nowe_urzadzenie_konta` przy zwrotach, zawsze „nie”).
Lista kolumn każdego typu trafia do artefaktów, więc nowe zdarzenia dostają dokładnie te same kolumny.

Moduł należy do Nadużyć v2. Zmiana tutaj zmieniłaby wyniki obu wersji v2, a starych wersji nie nadpisujemy (CLAUDE.md),
więc wersja z inną macierzą albo inną normalizacją dostaje własny moduł.
"""

import hashlib
import json
from abc import abstractmethod
from dataclasses import dataclass, field
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from api.ai.fraud_model.base import TYPY_ZDARZEN, ModelNaduzyc

# Okres uczenia [od, do) w czasie lokalnym: zdarzenia 2024-01-01 - 2025-09-30.
OKRES_UCZENIA = ("2024-01-01", "2025-10-01")

KATEGORIE = {
    "metoda_platnosci": ("karta", "blik", "przelew", "raty", "pobranie"),
    "rodzaj_zdarzenia": ("wymiana", "polecenie", "opinia"),
}
LOG1P = ("kwota_pln", "wiek_konta_dni", "wczesniejsze_zdarzenia_konta")
LOG = ("kwota_do_mediany_konta",)
LICZNIKI = (
    "zamowienia_urzadzenia_1h",
    "zamowienia_urzadzenia_24h",
    "konta_urzadzenia_7d",
    "karty_konta_24h",
    "odmowy_urzadzenia_60min",
    "zwroty_konta_90d",
    "polecenia_czlonka_bez_weryfikacji",
    "wymiany_punktow_czlonka_24h",
)
LOGICZNE = ("nowe_urzadzenie_konta", "zmiana_adresu_na_paczkomat")


def kolumny_surowe(cechy: pd.DataFrame) -> pd.DataFrame:
    """Cechy po przekształceniu liczbowym, z brakami (NaN) tam, gdzie cecha jest pusta. Indeks jak w `cechy`."""
    wynik = {}
    for k in LOG1P:
        wynik[k] = np.log1p(cechy[k].astype("float64"))
    for k in LOG:
        wynik[k] = np.log(cechy[k].astype("float64"))
    kat = 2 * np.pi * cechy["godzina_lokalna"].astype("float64") / 24
    wynik["godzina_sin"], wynik["godzina_cos"] = np.sin(kat), np.cos(kat)
    for k, wartosci in KATEGORIE.items():
        for w in wartosci:
            wynik[f"{k}={w}"] = (cechy[k] == w).astype("float64")
    for k in LICZNIKI:
        wynik[k] = cechy[k].astype("float64")
    for k in LOGICZNE:
        wynik[k] = cechy[k].astype("float64")
    return pd.DataFrame(wynik, index=cechy.index)


@dataclass
class Macierz:
    """Jak zrobić macierz cech jednego typu: kolumny wartości i wskaźniki pustości, ustalone na okresie uczenia."""

    kolumny: list[str]
    # nazwa wskaźnika -> kolumny surowe, które są puste dokładnie wtedy, gdy wskaźnik ma 1
    wskazniki: dict[str, list[str]] = field(default_factory=dict)

    @classmethod
    def dopasuj(cls, surowe: pd.DataFrame) -> "Macierz":
        niepuste = [k for k in surowe.columns if surowe[k].notna().any()]
        wskazniki: dict[str, list[str]] = {}
        wzory: dict[bytes, str] = {}
        for k in niepuste:
            puste = surowe[k].isna().to_numpy()
            if not puste.any():
                continue
            wzor = np.packbits(puste).tobytes()
            if wzor in wzory:
                wskazniki[wzory[wzor]].append(k)
            else:
                wzory[wzor] = f"{k}_pusta"
                wskazniki[wzory[wzor]] = [k]
        macierz = cls(niepuste, wskazniki)
        wartosci = macierz._ramka(surowe)
        stale = [k for k in wartosci.columns if wartosci[k].nunique(dropna=False) <= 1]
        macierz.kolumny = [k for k in niepuste if k not in stale]
        macierz.wskazniki = {w: zrodla for w, zrodla in wskazniki.items() if w not in stale}
        return macierz

    @property
    def nazwy(self) -> list[str]:
        return [*self.kolumny, *self.wskazniki]

    def przeksztalc(self, surowe: pd.DataFrame) -> np.ndarray:
        return self._ramka(surowe)[self.nazwy].to_numpy(dtype="float64")

    def _ramka(self, surowe: pd.DataFrame) -> pd.DataFrame:
        wartosci = surowe[self.kolumny].fillna(0.0)
        for wskaznik, zrodla in self.wskazniki.items():
            wartosci[wskaznik] = surowe[zrodla[0]].isna().astype("float64")
        return wartosci


def percentyl(posortowane: np.ndarray, wyniki: np.ndarray) -> np.ndarray:
    """Część wyników uczących nie wyższych niż dany wynik, od 0 do 1 (empiryczna dystrybuanta okresu uczenia)."""
    return np.searchsorted(posortowane, wyniki, side="right") / len(posortowane)


class ModelAnomaliiTypow(ModelNaduzyc):
    """Osobny detektor dla każdego typu zdarzenia; priorytet to percentyl wyniku wśród zdarzeń uczących tego typu."""

    KATALOG: Path  # katalog wersji w versions/
    PARAMETRY: dict  # parametry detektora zapisywane w artefakty.json

    def __init__(self, ziarno: int = 0) -> None:
        super().__init__(ziarno)
        self.macierze: dict[str, Macierz] = {}
        self.detektory: dict = {}
        self.wyniki_uczace: dict[str, np.ndarray] = {}

    @abstractmethod
    def nowy_detektor(self, liczba_cech: int):
        """Nieuczony detektor dla jednego typu zdarzenia."""

    @abstractmethod
    def wynik_detektora(self, detektor, macierz: np.ndarray) -> np.ndarray:
        """Wynik anomalii detektora dla wierszy macierzy: im wyższy, tym zdarzenie mniej zwykłe."""

    def dopasuj(self, cechy: pd.DataFrame) -> "ModelAnomaliiTypow":
        for typ in TYPY_ZDARZEN:
            surowe = kolumny_surowe(cechy[cechy["typ_zdarzenia"] == typ])
            macierz = Macierz.dopasuj(surowe)
            x = macierz.przeksztalc(surowe)
            detektor = self.nowy_detektor(x.shape[1]).fit(x)
            self.macierze[typ], self.detektory[typ] = macierz, detektor
            self.wyniki_uczace[typ] = np.sort(self.wynik_detektora(detektor, x))
        return self

    def wynik(self, cechy: pd.DataFrame) -> pd.Series:
        """Surowy wynik detektora swojego typu (skale typów się różnią, więc tylko do porównań w obrębie typu)."""
        self._sprawdz_dopasowanie()
        wynik = pd.Series(np.nan, index=cechy.index, name="wynik", dtype="float64")
        for typ in TYPY_ZDARZEN:
            maska = (cechy["typ_zdarzenia"] == typ).to_numpy()
            if maska.any():
                x = self.macierze[typ].przeksztalc(kolumny_surowe(cechy[maska]))
                wynik[maska] = self.wynik_detektora(self.detektory[typ], x)
        if wynik.isna().any():
            raise ValueError("Zdarzenie spoza typów zamowienie, zwrot, punkty albo detektor dał pusty wynik.")
        return wynik

    def priorytet(self, cechy: pd.DataFrame) -> pd.Series:
        wynik = self.wynik(cechy)
        priorytet = pd.Series(np.nan, index=cechy.index, name="priorytet", dtype="float64")
        for typ in TYPY_ZDARZEN:
            maska = (cechy["typ_zdarzenia"] == typ).to_numpy()
            priorytet[maska] = percentyl(self.wyniki_uczace[typ], wynik[maska].to_numpy())
        return priorytet

    def zapisz(self, okres_uczenia: tuple[str, str] = OKRES_UCZENIA) -> dict:
        """Zapisuje model do `artefakty/model.joblib` i opis z sumą SHA-256 do `artefakty.json` (w gicie)."""
        self._sprawdz_dopasowanie()
        katalog = self.KATALOG / "artefakty"
        katalog.mkdir(parents=True, exist_ok=True)
        plik = katalog / "model.joblib"
        joblib.dump(self, plik, compress=3)
        opis = {
            "wersja": self.KATALOG.name,
            "ziarno": self.ziarno,
            "okres_uczenia": {"od": okres_uczenia[0], "do_wylacznie": okres_uczenia[1]},
            "parametry_detektora": self.PARAMETRY,
            "typy": {
                typ: {
                    "zdarzenia_uczace": int(len(self.wyniki_uczace[typ])),
                    "liczba_cech": len(self.macierze[typ].nazwy),
                    "kolumny": self.macierze[typ].kolumny,
                    "wskazniki_pustosci": self.macierze[typ].wskazniki,
                }
                for typ in TYPY_ZDARZEN
            },
            "biblioteki": {b: version(b) for b in ("scikit-learn", "pyod", "torch", "numpy")},
            "pliki": {plik.name: {"bajty": plik.stat().st_size, "sha256": _sha256(plik)}},
        }
        (self.KATALOG / "artefakty.json").write_text(
            json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        return opis

    @classmethod
    def wczytaj(cls) -> "ModelAnomaliiTypow":
        plik = cls.KATALOG / "artefakty" / "model.joblib"
        if not plik.exists():
            raise FileNotFoundError(
                f"Brak {plik}. Wytrenuj wersję z katalogu głównego: "
                f"PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.{cls.KATALOG.name}.model"
            )
        opis = json.loads((cls.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
        if _sha256(plik) != opis["pliki"][plik.name]["sha256"]:
            raise ValueError(f"{plik} ma inną sumę SHA-256 niż w artefakty.json: to nie jest zapisany model wersji.")
        model = joblib.load(plik)
        if not isinstance(model, cls):
            raise TypeError(f"{plik} zawiera {type(model).__name__}, a nie {cls.__name__}.")
        return model

    def _sprawdz_dopasowanie(self) -> None:
        if set(self.detektory) != set(TYPY_ZDARZEN):
            raise ValueError("Model nie jest dopasowany: najpierw dopasuj() albo wczytaj().")


def _sha256(plik: Path) -> str:
    return hashlib.sha256(plik.read_bytes()).hexdigest()


def priorytety_wersji(model: ModelNaduzyc, cechy: pd.DataFrame) -> pd.DataFrame:
    """Wynik w kształcie z kontraktu (`KOLUMNY_WYNIKU`) dla `evals/porownanie.py`."""
    return pd.DataFrame(
        {
            "id_zdarzenia": cechy.index,
            "priorytet": model.priorytet(cechy).to_numpy(),
            "blokada": model.blokada(cechy).to_numpy(),
        }
    )
