"""Nadużycia v4 (katalog `v4_retrening`): comiesięczny retrening przepisu `v4_kalibracja_typow`.

Przepis jest ten sam co w `v4_kalibracja_typow`: cechy `cechy_zdarzen` i `cechy_grafu`, LightGBM z parametrami v3 w
wariancie, który wybrała v3_lgbm_graf (`probkowanie`, artefakty.json tej wersji), i kalibracja izotoniczna osobno w
każdym typie zdarzenia. Zmienia się to, że model uczymy od nowa 1. dnia każdego miesiąca (dzień retreningu T, czas
lokalny), a nie raz na 2026-01-01:

- dojrzałe zdarzenia: czas lokalny < T − 120 dni (decyzja prowadzącego z 2026-12-09); młodszych nie bierzemy, bo
  część ich etykiet jeszcze nie doszła (docs/c2_dojrzalosc.md);
- kalibracja: ostatnie 92 dni dojrzałych zdarzeń, [T − 212 dni, T − 120 dni) (92 dni jak okres kalibracji v3,
  2025-07-01 - 2025-09-30); uczenie: [2024-01-01, T − 212 dni);
- etykieta 1: etykieta nadużycia z `ryzyko_etykiety.data_etykiety` < T albo ostatnia decyzja analityka „oszustwo”
  z kolejki (`decyzje_analitykow` w ryzyko_operacje.duckdb, `kiedy` < T); każde inne zdarzenie 0. Decyzja „uczciwe”
  nie kasuje etykiety z `ryzyko_etykiety`: chargeback i zgłoszenie banku to mocniejszy dowód niż przegląd.

Artefakty każdego T leżą w `artefakty/<T>/model.joblib` (poza gitem); `artefakty.json` ma dla każdego T okresy,
liczby etykiet z obu źródeł, ostatni czas zdarzenia i ostatnią datę etykiety, które model widział (sprawdzian R1
w docs/c2_kolejka.md), i sumę SHA-256. Kolejny retrening dopisuje nowe T i nie zmienia starszych.

`priorytety(con, od, do)` liczy p każdego zdarzenia modelem z najpóźniejszym T nie późniejszym niż pierwszy dzień
miesiąca zdarzenia, czyli tak, jak liczyłby je comiesięczny retrening w dniu zdarzenia. Ocena w
`evals/porownanie.py` (Q1 2026) używa więc modeli z T = 2026-01-01, 2026-02-01 i 2026-03-01. `Model.wczytaj()` bez
argumentu daje najnowszy model (dla kontekstu, gdy ta wersja będzie aktywna w `current.yaml`).

Retrening jednego miesiąca i modele do oceny (z katalogu głównego; w Inngest: funkcja
`naduzycia-retrening-miesieczny`, `contexts_boundaries/ryzyko_bc/retrening.py`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_retrening.model --miesiac 2026-10
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_retrening.model --ocena
"""

import argparse
import importlib
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from importlib.metadata import version
from pathlib import Path

import duckdb
import joblib
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, SCIEZKA_OPERACJI, polacz, polacz_operacje
from api.ai.fraud_model.versions.v3_lgbm import model as v3
from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf
from api.ai.fraud_model.versions.v4_kalibracja_typow import model as v4

NAZWA = "Nadużycia v4, comiesięczny retrening na zdarzeniach starszych niż 120 dni"
OPIS = (
    "Przepis v4_kalibracja_typow (LightGBM z grafem, kalibracja izotoniczna w typach) uczony od nowa 1. dnia każdego "
    "miesiąca T na zdarzeniach starszych niż T - 120 dni, z etykietami sprzed T i decyzjami analityków „oszustwo” "
    "sprzed T; każde zdarzenie ocenia model z ostatniego retreningu przed jego miesiącem; bez blokad."
)
PRAWDOPODOBIENSTWO = True
MODUL = "api.ai.fraud_model.versions.v4_retrening.model"

DNI_DOJRZALOSCI = 120
DNI_KALIBRACJI = 92
POCZATEK_DANYCH = date(2024, 1, 1)
WARIANT = "probkowanie"
ZIARNO = 0
# Retreningi, których modele ocenia evals/porownanie.py na Q1 2026 (pierwsze dni miesięcy okresu testowego).
T_OCENY = (date(2026, 1, 1), date(2026, 2, 1), date(2026, 3, 1))

KATALOG = Path(__file__).resolve().parent
SCIEZKA_OPISU = KATALOG / "artefakty.json"


class BrakModelu(FileNotFoundError):
    """Nie ma modelu z retreningu dla potrzebnego dnia."""


def okresy(t: date) -> dict[str, tuple[date, date]]:
    """Okresy retreningu w dniu T: uczenie i kalibracja (oba [od, do), czas lokalny), razem zdarzenia < T − 120 dni."""
    odciecie = t - timedelta(days=DNI_DOJRZALOSCI)
    poczatek_kalibracji = odciecie - timedelta(days=DNI_KALIBRACJI)
    if poczatek_kalibracji <= POCZATEK_DANYCH:
        raise ValueError(f"T = {t}: za mało dojrzałych zdarzeń przed {odciecie} na uczenie i kalibrację.")
    return {"uczenie": (POCZATEK_DANYCH, poczatek_kalibracji), "kalibracja": (poczatek_kalibracji, odciecie)}


def poczatek_miesiaca(d: date) -> date:
    return d.replace(day=1)


def decyzje_analitykow_przed(t: date, sciezka: Path = SCIEZKA_OPERACJI, prob: int = 10) -> pd.DataFrame:
    """Ostatnia decyzja analityka o każdym zdarzeniu z `kiedy` < T (kolumny id_zdarzenia, decyzja, kiedy).

    Baza operacyjna należy do API, które otwiera ją na czas jednego zapytania; gdy akurat jest zajęta, próbujemy znowu.
    """
    puste = pd.DataFrame({"id_zdarzenia": pd.Series(dtype=str), "decyzja": pd.Series(dtype=str), "kiedy": []})
    for proba in range(prob):
        try:
            con = polacz_operacje(sciezka, tylko_odczyt=True)
        except duckdb.IOException:
            time.sleep(1 + proba)
            continue
        if con is None:
            return puste
        try:
            if not con.execute(
                "SELECT count(*) FROM information_schema.tables WHERE table_name = 'decyzje_analitykow'"
            ).fetchone()[0]:
                return puste
            return con.execute(
                """
                SELECT id_zdarzenia, decyzja, kiedy
                FROM decyzje_analitykow
                WHERE kiedy < $t::TIMESTAMP
                QUALIFY row_number() OVER (PARTITION BY id_zdarzenia ORDER BY kiedy DESC, id_decyzji DESC) = 1
                ORDER BY id_zdarzenia
                """,
                {"t": str(t)},
            ).df()
        finally:
            con.close()
    raise RuntimeError(f"Baza operacyjna {sciezka} jest zajęta po {prob} próbach; retrening do powtórzenia.")


def etykiety_retreningu(con, od: date, do: date, t: date, decyzje: pd.DataFrame) -> tuple[pd.Series, dict]:
    """Etykiety 0/1 zdarzeń z [od, do): etykieta sprzed T albo decyzja analityka „oszustwo” sprzed T."""
    z_etykiet = v3.etykiety_znane(con, str(od), str(do), przed=str(t))
    oszustwa = set(decyzje.loc[decyzje["decyzja"] == "oszustwo", "id_zdarzenia"]) & set(z_etykiet.index)
    uczciwe = set(decyzje.loc[decyzje["decyzja"] == "uczciwe", "id_zdarzenia"]) & set(z_etykiet.index)
    y = z_etykiet.copy()
    y.loc[sorted(oszustwa)] = 1
    opis = {
        "z_ryzyko_etykiety": int(z_etykiet.sum()),
        "decyzje_oszustwo": len(oszustwa),
        "decyzje_oszustwo_bez_etykiety": int((z_etykiet.loc[sorted(oszustwa)] == 0).sum()) if oszustwa else 0,
        "decyzje_uczciwe": len(uczciwe),
        "decyzje_uczciwe_wbrew_etykiecie": int((z_etykiet.loc[sorted(uczciwe)] == 1).sum()) if uczciwe else 0,
        "razem": int(y.sum()),
    }
    return y.astype(int), opis


class Model(v4.Model):
    """LightGBM uczony od nowa w dniu T, kalibracja izotoniczna w typach (`priorytet`, `wynik_surowy`, `wplyw_cech`)."""

    KATALOG = KATALOG

    def __init__(self, ziarno: int = ZIARNO, wariant: str = WARIANT) -> None:
        super().__init__(ziarno, wariant)
        self.t: date | None = None
        self.retrening: dict = {}

    def dopasuj(self, cechy: pd.DataFrame, etykiety: pd.Series | None = None) -> "Model":
        # v4_kalibracja_typow celowo nie uczy LightGBM; retrening uczy go tak samo jak v3_lgbm_graf.
        return graf.Model.dopasuj(self, cechy, etykiety)

    @classmethod
    def wczytaj(cls, t: date | str | None = None) -> "Model":
        """Model z ostatniego retreningu z T ≤ `t` (bez `t`: najnowszy), sprawdzony sumą SHA-256 z artefakty.json."""
        modele = opis_artefaktow().get("modele", {})
        dostepne = sorted(date.fromisoformat(k) for k in modele)
        if t is not None:
            granica = date.fromisoformat(str(t)[:10])
            dostepne = [d for d in dostepne if d <= granica]
        if not dostepne:
            raise BrakModelu(
                f"Brak modelu {KATALOG.name} z T ≤ {t}. Retrening: PYTHONPATH=api poetry run python -m {MODUL} "
                "--miesiac RRRR-MM"
            )
        klucz = str(dostepne[-1])
        sciezka = KATALOG / "artefakty" / klucz / "model.joblib"
        if not sciezka.exists():
            raise BrakModelu(f"Brak {sciezka} (artefakty są poza gitem); odtwórz: python -m {MODUL} --miesiac {klucz}")
        if graf._sha256(sciezka) != modele[klucz]["plik"]["sha256"]:
            raise ValueError(f"{sciezka} ma inną sumę SHA-256 niż w artefakty.json: to nie jest zapisany model.")
        model = joblib.load(sciezka)
        if not isinstance(model, cls):
            raise TypeError(f"{sciezka} zawiera {type(model).__name__}, a nie {cls.__name__}.")
        return model


def opis_artefaktow() -> dict:
    if not SCIEZKA_OPISU.exists():
        return {"wersja": KATALOG.name, "modele": {}}
    return json.loads(SCIEZKA_OPISU.read_text(encoding="utf-8"))


def dostepne_t() -> list[date]:
    return sorted(date.fromisoformat(k) for k in opis_artefaktow().get("modele", {}))


def retrenuj(t: date, nadpisz: bool = False, sciezka_operacji: Path = SCIEZKA_OPERACJI) -> dict:
    """Uczy i kalibruje model w dniu T (1. dzień miesiąca) i dopisuje go do artefaktów; istniejący T zostawia."""
    if t != poczatek_miesiaca(t):
        raise ValueError(f"Retrening jest 1. dnia miesiąca, a nie {t}.")
    opis = opis_artefaktow()
    if str(t) in opis["modele"] and not nadpisz:
        return {"T": str(t), "pominieto": True, "powod": "model z tego dnia już jest", **opis["modele"][str(t)]}
    o = okresy(t)
    decyzje = decyzje_analitykow_przed(t, sciezka_operacji)
    con = polacz()
    try:
        uczace = Model.wczytaj_cechy(con, *map(str, o["uczenie"]))
        y_uczace, et_uczenia = etykiety_retreningu(con, *o["uczenie"], t, decyzje)
        kalibracyjne = Model.wczytaj_cechy(con, *map(str, o["kalibracja"]))
        y_kalibracja, et_kalibracji = etykiety_retreningu(con, *o["kalibracja"], t, decyzje)
        ostatnia_etykieta = con.execute(
            "SELECT max(data_etykiety) FROM ryzyko_etykiety WHERE data_etykiety < $t::DATE", {"t": str(t)}
        ).fetchone()[0]
    finally:
        con.close()
    model = Model().dopasuj(uczace, y_uczace).kalibruj_w_typach(kalibracyjne, y_kalibracja)
    model.t = t
    ostatnia_decyzja = None if decyzje.empty else str(pd.Timestamp(decyzje["kiedy"].max()))
    model.retrening = {
        "T": str(t),
        "dni_dojrzalosci": DNI_DOJRZALOSCI,
        "okres_uczenia": {"od": str(o["uczenie"][0]), "do_wylacznie": str(o["uczenie"][1])},
        "okres_kalibracji": {"od": str(o["kalibracja"][0]), "do_wylacznie": str(o["kalibracja"][1])},
        "etykiety_uczenia": et_uczenia,
        "etykiety_kalibracji": et_kalibracji,
        "ostatnie_zdarzenie_w_danych_modelu": str(
            max(uczace["czas_lokalny"].max(), kalibracyjne["czas_lokalny"].max())
        ),
        "ostatnia_data_etykiety": None if ostatnia_etykieta is None else str(ostatnia_etykieta),
        "ostatnia_decyzja_analityka": ostatnia_decyzja,
        "uczenie": model.uczenie,
        "kalibracja": model.kalibracja_opis,
    }
    katalog = KATALOG / "artefakty" / str(t)
    katalog.mkdir(parents=True, exist_ok=True)
    plik = katalog / "model.joblib"
    joblib.dump(model, plik, compress=3)
    wpis = {**model.retrening, "plik": {"bajty": plik.stat().st_size, "sha256": graf._sha256(plik)}}
    opis = opis_artefaktow()  # od nowa: między odczytem a zapisem mógł dojść inny T
    opis["wersja"] = KATALOG.name
    opis["przepis"] = {
        "wariant": WARIANT,
        "ziarno": ZIARNO,
        "parametry_lgbm": v3.PARAMETRY_LGBM,
        "uczciwe_na_naduzycie_w_probkowaniu": v3.UCZCIWE_NA_NADUZYCIE,
        "kalibracja": v4.WARIANT_KALIBRACJI,
        "dni_dojrzalosci": DNI_DOJRZALOSCI,
        "dni_kalibracji": DNI_KALIBRACJI,
        "cechy_liczbowe": list(Model.LICZBOWE),
        "cechy_kategorialne": {k: list(v) for k, v in Model.KATEGORIE.items()},
    }
    opis["biblioteki"] = {b: version(b) for b in ("lightgbm", "scikit-learn", "numpy", "pandas")}
    opis.setdefault("modele", {})[str(t)] = wpis
    opis["modele"] = dict(sorted(opis["modele"].items()))
    SCIEZKA_OPISU.write_text(json.dumps(opis, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"T": str(t), "pominieto": False, **wpis}


def _segmenty(od: date, do: date) -> list[tuple[date, date]]:
    """[od, do) pocięte na kawałki w granicach miesięcy kalendarzowych."""
    wynik, poczatek = [], od
    while poczatek < do:
        nastepny = (poczatek_miesiaca(poczatek) + timedelta(days=32)).replace(day=1)
        koniec = min(nastepny, do)
        wynik.append((poczatek, koniec))
        poczatek = koniec
    return wynik


def _priorytety_w_procesie(con, od: str, do: str) -> pd.DataFrame:
    czesci = []
    for poczatek, koniec in _segmenty(date.fromisoformat(od[:10]), date.fromisoformat(do[:10])):
        model = Model.wczytaj(poczatek_miesiaca(poczatek))
        cechy = Model.wczytaj_cechy(con, str(poczatek), str(koniec))
        if not cechy.empty:
            czesci.append(v3.ranking(model, cechy))
    if not czesci:
        return pd.DataFrame({"id_zdarzenia": [], "priorytet": [], "blokada": []})
    return pd.concat(czesci, ignore_index=True).sort_values("id_zdarzenia", ignore_index=True)


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """p każdego zdarzenia z [od, do) modelem z ostatniego retreningu przed jego miesiącem; bez blokad."""
    if "torch" not in sys.modules:
        return _priorytety_w_procesie(con, od, do)
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "priorytety.parquet"
        sciezka_api = str(KATALOG_GLOWNY / "api")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in (sciezka_api, os.environ.get("PYTHONPATH")) if p)}
        subprocess.run(
            [sys.executable, "-m", MODUL, "--priorytety", od, do, "--wyjscie", str(plik)],
            cwd=KATALOG_GLOWNY,
            env=env,
            check=True,
        )
        wynik = pd.read_parquet(plik)
    wynik["blokada"] = wynik["blokada"].astype(bool)
    return wynik


def main() -> None:
    parser = argparse.ArgumentParser(description="Nadużycia v4, comiesięczny retrening: uczenie albo priorytety.")
    parser.add_argument("--miesiac", help="RRRR-MM: retrening w 1. dniu tego miesiąca")
    parser.add_argument("--ocena", action="store_true", help="retreningi z T_OCENY (Q1 2026) do evals/porownanie.py")
    parser.add_argument("--nadpisz", action="store_true", help="ucz od nowa, nawet gdy model z tego T już jest")
    parser.add_argument("--priorytety", nargs=2, metavar=("OD", "DO"), help="tylko priorytety dla [OD, DO)")
    parser.add_argument("--wyjscie", type=Path, help="plik Parquet z priorytetami (z --priorytety)")
    argumenty = parser.parse_args()
    # Moduł z pełnej nazwy, a nie `__main__`: tylko taką klasę da się potem wczytać z artefaktów.
    modul = importlib.import_module(MODUL)
    if argumenty.priorytety:
        con = polacz()
        try:
            modul._priorytety_w_procesie(con, *argumenty.priorytety).to_parquet(argumenty.wyjscie, index=False)
        finally:
            con.close()
        return
    dni = list(modul.T_OCENY) if argumenty.ocena else []
    if argumenty.miesiac:
        dni.append(date.fromisoformat(f"{argumenty.miesiac}-01"))
    if not dni:
        parser.error("podaj --miesiac RRRR-MM albo --ocena")
    for t in dni:
        wynik = modul.retrenuj(t, nadpisz=argumenty.nadpisz)
        print(json.dumps({k: wynik[k] for k in wynik if k not in ("uczenie", "kalibracja")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
