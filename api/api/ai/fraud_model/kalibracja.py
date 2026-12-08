"""Kalibracja wyniku modelu nadużyć: wspólna dla wszystkich typów albo osobna w każdym typie zdarzenia.

Cztery warianty porównywane w Nadużyciach v4 (`evals/c2_kalibracja.py`, docs/c2_decyzja.md):
- `platt_wspolna`: regresja logistyczna etykiety na logit surowego wyniku, jedna dla wszystkich zdarzeń; to ta sama
  kalibracja co w `versions/v3_lgbm` i `versions/v3_lgbm_graf` (p = sigmoid(a · logit(wynik) + b), a > 0);
- `izotoniczna_wspolna`: regresja izotoniczna (niemalejąca schodkowa funkcja wyniku), jedna dla wszystkich zdarzeń;
- `platt_w_typach`, `izotoniczna_w_typach`: to samo osobno dla zamówień, zwrotów i operacji punktowych.

Platt nie zmienia kolejności zdarzeń w obrębie grupy, w której jest dopasowany. Izotoniczna jej nie odwraca, ale
łączy sąsiednie wyniki w schodki o tym samym p (remisy). Kalibracja w typach może zmienić kolejność zdarzeń różnych
typów, bo każdy typ dostaje własną funkcję.

Kalibrator przechowuje tylko liczby (współczynniki Platta, punkty schodków), więc zapisany w artefaktach wersji nie
zależy od klas scikit-learn.
"""

from dataclasses import dataclass, field

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

from api.ai.fraud_model.base import TYPY_ZDARZEN

WARIANTY = ("platt_wspolna", "izotoniczna_wspolna", "platt_w_typach", "izotoniczna_w_typach")
OPISY = {
    "platt_wspolna": "Platt, wspólna dla typów (jak v3_lgbm_graf)",
    "izotoniczna_wspolna": "izotoniczna, wspólna dla typów",
    "platt_w_typach": "Platt, osobno w każdym typie",
    "izotoniczna_w_typach": "izotoniczna, osobno w każdym typie",
}


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


@dataclass
class Platt:
    a: float = 1.0
    b: float = 0.0

    def dopasuj(self, wynik: np.ndarray, y: np.ndarray) -> "Platt":
        if len(np.unique(y)) < 2:
            raise ValueError("Kalibracja Platta potrzebuje zdarzeń z etykietą i bez niej.")
        reg = LogisticRegression(C=1e6, max_iter=1000).fit(logit(wynik).reshape(-1, 1), np.asarray(y, dtype=int))
        self.a, self.b = float(reg.coef_[0, 0]), float(reg.intercept_[0])
        if self.a <= 0:
            raise ValueError(f"Kalibracja odwróciłaby kolejność zdarzeń (nachylenie {self.a}).")
        return self

    def p(self, wynik: np.ndarray) -> np.ndarray:
        return 1 / (1 + np.exp(-(self.a * logit(wynik) + self.b)))

    def opis(self) -> dict:
        return {"a": self.a, "b": self.b}


@dataclass
class Izotoniczna:
    x: list[float] = field(default_factory=list)
    y: list[float] = field(default_factory=list)

    def dopasuj(self, wynik: np.ndarray, y: np.ndarray) -> "Izotoniczna":
        reg = IsotonicRegression(y_min=0.0, y_max=1.0, increasing=True, out_of_bounds="clip")
        reg.fit(np.asarray(wynik, dtype=float), np.asarray(y, dtype=float))
        self.x = [float(v) for v in reg.X_thresholds_]
        self.y = [float(v) for v in reg.y_thresholds_]
        return self

    def p(self, wynik: np.ndarray) -> np.ndarray:
        # Ta sama interpolacja liniowa między punktami i obcięcie poza zakresem co IsotonicRegression.predict.
        return np.interp(np.asarray(wynik, dtype=float), self.x, self.y)

    def opis(self) -> dict:
        return {"punkty": len(self.x), "schodki": len(set(self.y))}


_KLASY = {"platt": Platt, "izotoniczna": Izotoniczna}


@dataclass
class Kalibracja:
    """Wariant z `WARIANTY`: kalibrator `wspolna` albo jeden na typ zdarzenia (`w_typach`)."""

    wariant: str
    kalibratory: dict[str, Platt | Izotoniczna] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.wariant not in WARIANTY:
            raise ValueError(f"Nieznany wariant kalibracji {self.wariant}; znane: {WARIANTY}")

    @property
    def metoda(self) -> str:
        return self.wariant.split("_", 1)[0]

    @property
    def w_typach(self) -> bool:
        return self.wariant.endswith("_w_typach")

    def dopasuj(self, wynik: np.ndarray, y: np.ndarray, typ: np.ndarray) -> "Kalibracja":
        wynik, y, typ = np.asarray(wynik, dtype=float), np.asarray(y, dtype=int), np.asarray(typ, dtype=object)
        klasa = _KLASY[self.metoda]
        if self.w_typach:
            self.kalibratory = {t: klasa().dopasuj(wynik[typ == t], y[typ == t]) for t in TYPY_ZDARZEN}
        else:
            self.kalibratory = {"wspolna": klasa().dopasuj(wynik, y)}
        return self

    def p(self, wynik: np.ndarray, typ: np.ndarray) -> np.ndarray:
        if not self.kalibratory:
            raise ValueError("Kalibracja nie jest dopasowana.")
        wynik, typ = np.asarray(wynik, dtype=float), np.asarray(typ, dtype=object)
        if not self.w_typach:
            return self.kalibratory["wspolna"].p(wynik)
        nieznane = set(typ) - set(self.kalibratory)
        if nieznane:
            raise ValueError(f"Brak kalibratora dla typów {sorted(nieznane)}")
        p = np.empty(len(wynik))
        for t, kal in self.kalibratory.items():
            maska = typ == t
            p[maska] = kal.p(wynik[maska])
        return p

    def opis(self) -> dict:
        return {"wariant": self.wariant, **{k: kal.opis() for k, kal in self.kalibratory.items()}}
