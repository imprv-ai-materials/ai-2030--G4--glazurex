"""Miesięczne przeliczenie segmentów Glazurex Club, grupa kontrolna i lista dla Mailo.

Uruchamia je Inngest 1. dnia miesiąca o 02:00 czasu Europe/Warsaw (`api/api/inngest_app.py`), każdy krok osobno.
Ręcznie, np. zaległe miesiące, z katalogu głównego repozytorium (te same kroki, po kolei, bez Inngest):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.marketing_bc.przeliczenie_miesieczne \
        --miesiac 2026-08 --miesiac 2026-09

Kroki (nazwy jak w Inngest). Każdy zapisuje wynik w bazie albo w pliku i zwraca krótkie podsumowanie, więc można go
powtórzyć bez szkody, a Inngest po błędzie powtarza tylko krok, który się nie udał.
1. `miesiac`: miesiąc RRRR-MM z danych zdarzenia `marketing/segmenty.przelicz` (`{"miesiac": "2026-09"}`), a bez
   nich poprzedni miesiąc według zegara Europe/Warsaw. t0 to ostatni dzień tego miesiąca.
2. `cechy`: `cechy_segmentacji` na t0 (`ai/segmentacja/cechy.py`, podmienia tylko wiersze t0). Gdy dane sprzedaży
   nie sięgają t0, przebieg kończy się błędem bez ponawiania (`PrzeliczenieNiemozliwe`).
3. `przypisanie`: aktywna wersja z `ai/segmentacja/current.yaml`, wczytana z artefaktów bez uczenia
   (`ai/segmentacja/aktywny.py`), przypisuje segment każdemu członkowi z cechami na t0. Wiersze t0 trafiają do
   `segmenty_historia` z pustą grupą.
4. `porownanie`: stabilność i przepływy wobec poprzedniego miesiąca z `segmenty_historia`.
5. `grupa-kontrolna`: w każdym segmencie i w szumie 10% członków do grupy `kontrolna`, reszta `testowa`.
6. `eksport-mailo`: `eksport/mailo/segmenty_RRRR-MM.csv` z kolumnami `id_czlonka`, `segment`, `grupa`
   (`adapters/mailo/lista_segmentow.py`).
7. `podsumowanie`: wiersz t0 w `segmenty_przeliczenia` i decyzja o alercie.
8. `alert`, tylko przy alercie: zdarzenie `marketing/segmenty.alert` z podsumowaniem.

Definicje
- Segment na liście: `S0`…`S9` według numeru aktywnego modelu, `szum` dla członków poza segmentami (−1).
- Stabilność: odsetek członków obecnych w obu miesiącach, którzy w poprzednim mieli segment (nie szum), a w tym mają
  ten sam. Przejście do szumu to zmiana. To ta sama miara co w docs/c1_stabilnosc.md. Gdy oba miesiące przypisała ta
  sama wersja modelu, numery porównujemy wprost. Gdy wersje się różnią, numery dopasowuje algorytm węgierski
  (najwięcej wspólnych członków), a podsumowanie ma `dopasowanie_numerow = true` i mapę numerów.
- Przepływy: liczba członków z segmentu poprzedniego miesiąca (wiersz; także `szum` i `nowy`, czyli bez cech miesiąc
  wcześniej) do segmentu tego miesiąca (kolumna; także `szum` i `odszedl`, czyli bez cech teraz: brak zakupu w oknie
  24 miesięcy). Numery w swojej wersji modelu, bez dopasowania.
- Szum: odsetek członków z cechami na t0, którzy dostali segment −1.
- Grupa kontrolna: w każdym segmencie (i w szumie) losujemy bez zwracania round(10% liczebności) członków generatorem
  `numpy.random.default_rng([RRRRMM, segment + 1])` z listy członków segmentu posortowanej po `id_czlonka`. Ten sam
  miesiąc daje zawsze tę samą grupę, kolejny miesiąc inną.
- Alert: stabilność < 80% albo szum > 12%; progi i odsetek grupy kontrolnej są w `marketing_bc/zalozenia.yaml`.
  Bez poprzedniego miesiąca w historii stabilności nie liczymy, a podsumowanie ma uwagę o tym.

Tabele w glazurex.duckdb: `segmenty_historia` (członek × miesiąc) i `segmenty_przeliczenia` (miesiąc). Budowa bazy
od zera (`data_platform/budowa_bazy.py`) podmienia cały plik, więc usuwa też te tabele; listy CSV w `eksport/mailo/`
zostają.
"""

import argparse
import json
import logging
import math
import re
import time
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import linear_sum_assignment

from api.adapters.db.polaczenie import SCIEZKA_BAZY, polacz
from api.adapters.mailo.lista_segmentow import KATALOG_EKSPORTU, sciezka_listy, zapisz_liste
from api.ai.segmentacja.aktywny import wczytaj_aktywny
from api.ai.segmentacja.base import SEGMENT_POZA, ModelSegmentacji
from api.ai.segmentacja.cechy import wczytaj_cechy, zapisz_cechy

KATALOG = Path(__file__).resolve().parent
ZALOZENIA = KATALOG / "zalozenia.yaml"
STREFA = ZoneInfo("Europe/Warsaw")
ZDARZENIE_PRZELICZ = "marketing/segmenty.przelicz"
ZDARZENIE_ALERTU = "marketing/segmenty.alert"
KONTROLNA, TESTOWA = "kontrolna", "testowa"
SZUM, NOWY, ODSZEDL = "szum", "nowy", "odszedl"

TABELA_HISTORII = """
CREATE TABLE IF NOT EXISTS segmenty_historia (
    t0 DATE NOT NULL,
    id_czlonka VARCHAR NOT NULL,
    segment INTEGER NOT NULL,
    wersja_modelu VARCHAR NOT NULL,
    grupa VARCHAR,
    przeliczono TIMESTAMP NOT NULL,
    PRIMARY KEY (t0, id_czlonka)
)
"""
OPIS_HISTORII = (
    "Segment członka Club na ostatni dzień miesiąca (t0) według aktywnego modelu segmentacji (segment -1: szum) i "
    "grupa do kampanii (kontrolna albo testowa). marketing_bc/przeliczenie_miesieczne.py."
)

TABELA_PRZELICZEN = """
CREATE TABLE IF NOT EXISTS segmenty_przeliczenia (
    t0 DATE PRIMARY KEY,
    t0_poprzedni DATE NOT NULL,
    wersja_modelu VARCHAR NOT NULL,
    czlonkowie INTEGER NOT NULL,
    szum_pct DOUBLE NOT NULL,
    stabilnosc_pct DOUBLE,
    wspolni INTEGER,
    dopasowanie_numerow BOOLEAN,
    przeplywy JSON,
    kontrolna INTEGER NOT NULL,
    plik_csv VARCHAR NOT NULL,
    plik_csv_sha256 VARCHAR NOT NULL,
    alert BOOLEAN NOT NULL,
    powody_alertu JSON NOT NULL,
    uwagi JSON NOT NULL,
    progi JSON NOT NULL,
    przeliczono TIMESTAMP NOT NULL
)
"""
OPIS_PRZELICZEN = (
    "Podsumowanie miesięcznego przeliczenia segmentów: szum, stabilność i przepływy wobec poprzedniego miesiąca, "
    "grupa kontrolna, plik dla Mailo i alert. marketing_bc/przeliczenie_miesieczne.py."
)


class PrzeliczenieNiemozliwe(RuntimeError):
    """Błąd, którego ponawianie nie naprawi (np. dane nie sięgają końca miesiąca, brak wcześniejszego kroku)."""


@dataclass(frozen=True)
class Ustawienia:
    """Skąd krok czyta i dokąd pisze; domyślnie baza i katalogi projektu (testy podają własne)."""

    baza: Path = SCIEZKA_BAZY
    katalog_eksportu: Path = KATALOG_EKSPORTU
    zalozenia: Path = ZALOZENIA
    wczytaj_model: Callable[[], tuple[str, ModelSegmentacji]] = wczytaj_aktywny


def wartosci_wlasciciela(sciezka: Path = ZALOZENIA) -> dict[str, float]:
    z = yaml.safe_load(Path(sciezka).read_text(encoding="utf-8"))["przeliczenie_miesieczne"]
    klucze = ("grupa_kontrolna_pct", "alert_stabilnosc_min_pct", "alert_szum_max_pct")
    return {k: float(z[k]["wartosc"]) for k in klucze}


# --------------------------------------------------------------------------------------------------------------------
# Miesiące
# --------------------------------------------------------------------------------------------------------------------


def _rozbierz(miesiac: str) -> tuple[int, int]:
    if not re.fullmatch(r"\d{4}-\d{2}", str(miesiac)) or not 1 <= int(str(miesiac)[5:]) <= 12:
        raise PrzeliczenieNiemozliwe(f"Miesiąc ma mieć postać RRRR-MM, a jest: {miesiac!r}")
    return int(miesiac[:4]), int(miesiac[5:])


def koniec_miesiaca(miesiac: str) -> date:
    rok, mies = _rozbierz(miesiac)
    return date(rok + (mies == 12), mies % 12 + 1, 1) - timedelta(days=1)


def poprzedni_miesiac(miesiac: str) -> str:
    rok, mies = _rozbierz(miesiac)
    return f"{rok - (mies == 1):04d}-{(mies - 2) % 12 + 1:02d}"


def ziarno_miesiaca(miesiac: str) -> int:
    rok, mies = _rozbierz(miesiac)
    return rok * 100 + mies


def wybierz_miesiac(dane_zdarzenia: Mapping[str, Any] | None, teraz: datetime | None = None) -> str:
    """Miesiąc z danych zdarzenia, a bez niego poprzedni miesiąc według zegara Europe/Warsaw."""
    if dane_zdarzenia and dane_zdarzenia.get("miesiac"):
        miesiac = str(dane_zdarzenia["miesiac"])
        _rozbierz(miesiac)
        return miesiac
    teraz = (teraz or datetime.now(STREFA)).astimezone(STREFA)
    return poprzedni_miesiac(f"{teraz.year:04d}-{teraz.month:02d}")


def etykieta(segment: int) -> str:
    return SZUM if int(segment) == SEGMENT_POZA else f"S{int(segment)}"


def _teraz_lokalnie() -> datetime:
    """Czas lokalny bez strefy, jak wszystkie kolumny czasu w bazie (CLAUDE.md, pułapki: czas)."""
    return datetime.now(STREFA).replace(tzinfo=None, microsecond=0)


# --------------------------------------------------------------------------------------------------------------------
# Baza
# --------------------------------------------------------------------------------------------------------------------


def _literal(tekst: str) -> str:
    """Literał SQL (COMMENT ON nie przyjmuje parametrów)."""
    return "'" + tekst.replace("'", "''") + "'"


def _tabela_istnieje(con, tabela: str) -> bool:
    zapytanie = "SELECT count(*) FROM information_schema.tables WHERE table_name = $t"
    return bool(con.execute(zapytanie, {"t": tabela}).fetchone()[0])


def _historia(con, t0: date) -> pd.DataFrame:
    if not _tabela_istnieje(con, "segmenty_historia"):
        return pd.DataFrame(columns=["id_czlonka", "segment", "wersja_modelu", "grupa", "przeliczono"])
    return con.execute(
        "SELECT id_czlonka, segment, wersja_modelu, grupa, przeliczono FROM segmenty_historia "
        "WHERE t0 = $t0 ORDER BY id_czlonka",
        {"t0": t0},
    ).df()


def _podmien_historie(ust: "Ustawienia", t0: date, wiersze: pd.DataFrame) -> None:
    """Podmienia wiersze t0 w `segmenty_historia` w jednej transakcji."""
    con = polacz(ust.baza, tylko_odczyt=False)
    try:
        con.execute("BEGIN TRANSACTION")
        try:
            con.execute(TABELA_HISTORII)
            con.execute(f"COMMENT ON TABLE segmenty_historia IS {_literal(OPIS_HISTORII)}")
            con.execute("DELETE FROM segmenty_historia WHERE t0 = $t0", {"t0": t0})
            con.register("nowe_wiersze", wiersze)
            con.execute("INSERT INTO segmenty_historia BY NAME SELECT * FROM nowe_wiersze")
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    finally:
        con.close()


def _czytaj_historie(ust: "Ustawienia", t0: date) -> pd.DataFrame:
    con = polacz(ust.baza)
    try:
        return _historia(con, t0)
    finally:
        con.close()


# --------------------------------------------------------------------------------------------------------------------
# Porównanie i losowanie (bez bazy)
# --------------------------------------------------------------------------------------------------------------------


def _dopasuj_numery(poprzedni: pd.Series, biezacy: pd.Series) -> dict[int, int]:
    """Numer bieżący -> numer poprzedni (algorytm węgierski na wspólnych członkach, bez szumu)."""
    wspolni = poprzedni.index.intersection(biezacy.index)
    tab = pd.crosstab(poprzedni[wspolni], biezacy[wspolni])
    tab = tab.drop(index=SEGMENT_POZA, errors="ignore").drop(columns=SEGMENT_POZA, errors="ignore")
    if tab.empty:
        return {}
    wiersze, kolumny = linear_sum_assignment(-tab.to_numpy())
    return {int(tab.columns[k]): int(tab.index[w]) for w, k in zip(wiersze, kolumny) if tab.to_numpy()[w, k] > 0}


def porownaj_miesiace(poprzedni: pd.DataFrame, biezacy: pd.DataFrame) -> dict:
    """Stabilność i przepływy. Ramki mają kolumny `id_czlonka`, `segment`, `wersja_modelu`."""
    p = poprzedni.set_index("id_czlonka")["segment"].astype(int)
    b = biezacy.set_index("id_czlonka")["segment"].astype(int)
    wersje = sorted({*poprzedni["wersja_modelu"], *biezacy["wersja_modelu"]})
    dopasowanie = len(wersje) > 1
    mapa = _dopasuj_numery(p, b) if dopasowanie else {}
    niedopasowany = SEGMENT_POZA - 1  # klaster bez pary nigdy nie równa się numerowi z poprzedniego miesiąca
    b_por = b.map(lambda s: s if s == SEGMENT_POZA or not dopasowanie else mapa.get(s, niedopasowany))

    wspolni = p.index.intersection(b.index)
    z_segmentem = wspolni[(p[wspolni] != SEGMENT_POZA).to_numpy()]
    zostali = int((b_por[z_segmentem] == p[z_segmentem]).sum())
    do_szumu = int((b[z_segmentem] == SEGMENT_POZA).sum())

    wszyscy = p.index.union(b.index)
    wiersz = p.map(etykieta).reindex(wszyscy).fillna(NOWY)
    kolumna = b.map(etykieta).reindex(wszyscy).fillna(ODSZEDL)
    tab = pd.crosstab(wiersz, kolumna)
    przeplywy = {
        str(r): {str(k): int(tab.at[r, k]) for k in tab.columns if tab.at[r, k] > 0} for r in _kolejnosc(tab.index)
    }
    return {
        "wersje_modelu": wersje,
        "dopasowanie_numerow": dopasowanie,
        "mapa_numerow": {str(k): v for k, v in sorted(mapa.items())},
        "czlonkowie_poprzedni": int(len(p)),
        "wspolni": int(len(wspolni)),
        "nowi": int(len(b.index.difference(p.index))),
        "odeszli": int(len(p.index.difference(b.index))),
        "z_segmentem_poprzednio": int(len(z_segmentem)),
        "zostali": zostali,
        "do_szumu": do_szumu,
        "stabilnosc_pct": 100 * zostali / len(z_segmentem) if len(z_segmentem) else None,
        "przeplywy": przeplywy,
    }


def _kolejnosc(etykiety) -> list[str]:
    def klucz(e: str) -> tuple[int, int]:
        return (0, int(e[1:])) if re.fullmatch(r"S\d+", e) else (1, [SZUM, NOWY, ODSZEDL].index(e))

    return sorted(map(str, etykiety), key=klucz)


def losuj_grupe_kontrolna(segment: pd.Series, miesiac: str, pct: float) -> pd.Series:
    """`kontrolna` albo `testowa` dla każdego członka (indeks `id_czlonka`): round(pct%) każdego segmentu i szumu."""
    ziarno = ziarno_miesiaca(miesiac)
    grupa = pd.Series(TESTOWA, index=segment.index, name="grupa", dtype=object)
    wartosci = segment.to_numpy()
    for s in sorted({int(x) for x in wartosci}):
        czlonkowie = np.sort(segment.index[wartosci == s].to_numpy().astype(str))
        k = int(math.floor(len(czlonkowie) * pct / 100 + 0.5))
        if k:
            wybrani = np.random.default_rng([ziarno, s + 1]).choice(czlonkowie, size=k, replace=False)
            grupa.loc[wybrani] = KONTROLNA
    return grupa


def decyzja_alertu(przypisanie: dict, porownanie: dict, progi: dict[str, float]) -> list[str]:
    powody = []
    stabilnosc = porownanie.get("stabilnosc_pct")
    if stabilnosc is not None and stabilnosc < progi["alert_stabilnosc_min_pct"]:
        powody.append(f"stabilność {stabilnosc:.2f}% < {progi['alert_stabilnosc_min_pct']:g}%")
    if przypisanie["szum_pct"] > progi["alert_szum_max_pct"]:
        powody.append(f"szum {przypisanie['szum_pct']:.2f}% > {progi['alert_szum_max_pct']:g}%")
    return powody


# --------------------------------------------------------------------------------------------------------------------
# Kroki
# --------------------------------------------------------------------------------------------------------------------


def krok_cechy(miesiac: str, ust: Ustawienia | None = None) -> dict:
    ust = ust or Ustawienia()
    t0 = koniec_miesiaca(miesiac)
    con = polacz(ust.baza, tylko_odczyt=False)
    try:
        czlonkowie = zapisz_cechy(con, t0)
    except ValueError as blad:  # okno 24 miesięcy poza danymi sprzedaży albo brak tabeli konta_techniczne
        raise PrzeliczenieNiemozliwe(f"Cech na {t0} nie da się policzyć: {blad}") from blad
    finally:
        con.close()
    return {"miesiac": miesiac, "t0": t0.isoformat(), "czlonkowie": int(czlonkowie)}


def krok_przypisanie(miesiac: str, ust: Ustawienia | None = None) -> dict:
    ust = ust or Ustawienia()
    t0 = koniec_miesiaca(miesiac)
    # Cechy czytamy na połączeniu tylko do odczytu i zamykamy je przed liczeniem, żeby nie blokować bazy.
    con = polacz(ust.baza)
    try:
        cechy = wczytaj_cechy(con, t0)
    except ValueError as blad:
        raise PrzeliczenieNiemozliwe(f"Brak cech na {t0}; najpierw krok `cechy`. {blad}") from blad
    finally:
        con.close()
    wersja, model = ust.wczytaj_model()
    segment = model.przypisz(cechy).astype("int64")
    if not segment.index.equals(cechy.index):
        raise RuntimeError("Model zwrócił segmenty dla innych członków niż dostał w cechach.")
    wiersze = pd.DataFrame(
        {
            "t0": t0,
            "id_czlonka": segment.index.astype(str),
            "segment": segment.to_numpy(),
            "wersja_modelu": wersja,
            "grupa": pd.array([pd.NA] * len(segment), dtype="string"),
            "przeliczono": _teraz_lokalnie(),
        }
    )
    _podmien_historie(ust, t0, wiersze)
    szum = int((segment == SEGMENT_POZA).sum())
    return {
        "miesiac": miesiac,
        "t0": t0.isoformat(),
        "wersja_modelu": wersja,
        "czlonkowie": int(len(segment)),
        "szum": szum,
        "szum_pct": 100 * szum / len(segment) if len(segment) else 0.0,
        "liczebnosci": {etykieta(k): int(v) for k, v in segment.value_counts().sort_index().items()},
    }


def krok_porownanie(miesiac: str, ust: Ustawienia | None = None) -> dict:
    ust = ust or Ustawienia()
    t0, t0_poprzedni = koniec_miesiaca(miesiac), koniec_miesiaca(poprzedni_miesiac(miesiac))
    biezacy, poprzedni = _czytaj_historie(ust, t0), _czytaj_historie(ust, t0_poprzedni)
    if biezacy.empty:
        raise PrzeliczenieNiemozliwe(f"Brak segmentów na {t0} w segmenty_historia; najpierw krok `przypisanie`.")
    wynik = {"miesiac": miesiac, "t0": t0.isoformat(), "t0_poprzedni": t0_poprzedni.isoformat()}
    if poprzedni.empty:
        return {**wynik, "stabilnosc_pct": None, "uwaga": f"brak poprzedniego miesiąca ({t0_poprzedni}) w historii"}
    return {**wynik, **porownaj_miesiace(poprzedni, biezacy)}


def krok_grupa_kontrolna(miesiac: str, ust: Ustawienia | None = None) -> dict:
    ust = ust or Ustawienia()
    t0 = koniec_miesiaca(miesiac)
    pct = wartosci_wlasciciela(ust.zalozenia)["grupa_kontrolna_pct"]
    historia = _czytaj_historie(ust, t0)
    if historia.empty:
        raise PrzeliczenieNiemozliwe(f"Brak segmentów na {t0} w segmenty_historia; najpierw krok `przypisanie`.")
    segment = historia.set_index("id_czlonka")["segment"].astype(int)
    grupa = losuj_grupe_kontrolna(segment, miesiac, pct)
    wiersze = historia.assign(t0=t0, grupa=grupa.reindex(historia["id_czlonka"]).to_numpy())
    _podmien_historie(ust, t0, wiersze[["t0", "id_czlonka", "segment", "wersja_modelu", "grupa", "przeliczono"]])
    tabela = pd.crosstab(segment.map(etykieta), grupa)
    return {
        "miesiac": miesiac,
        "t0": t0.isoformat(),
        "pct": pct,
        "ziarno": ziarno_miesiaca(miesiac),
        "czlonkowie": int(len(segment)),
        "kontrolna": int((grupa == KONTROLNA).sum()),
        "segmenty": {
            s: {"czlonkowie": int(tabela.loc[s].sum()), "kontrolna": int(tabela.loc[s].get(KONTROLNA, 0))}
            for s in _kolejnosc(tabela.index)
        },
    }


def krok_eksport(miesiac: str, ust: Ustawienia | None = None) -> dict:
    ust = ust or Ustawienia()
    t0 = koniec_miesiaca(miesiac)
    historia = _czytaj_historie(ust, t0)
    if historia.empty or historia["grupa"].isna().any():
        raise PrzeliczenieNiemozliwe(f"Na {t0} brak segmentów albo grupy; najpierw kroki `przypisanie` i losowanie.")
    lista = pd.DataFrame(
        {"id_czlonka": historia["id_czlonka"], "segment": historia["segment"].map(etykieta), "grupa": historia["grupa"]}
    )
    return {"miesiac": miesiac, **zapisz_liste(lista, sciezka_listy(miesiac, ust.katalog_eksportu))}


def krok_podsumowanie(
    miesiac: str, przypisanie: dict, porownanie: dict, kontrolna: dict, eksport: dict, ust: Ustawienia | None = None
) -> dict:
    ust = ust or Ustawienia()
    t0 = koniec_miesiaca(miesiac)
    progi = wartosci_wlasciciela(ust.zalozenia)
    powody = decyzja_alertu(przypisanie, porownanie, progi)
    uwagi = [porownanie["uwaga"]] if porownanie.get("uwaga") else []
    wynik = {
        "miesiac": miesiac,
        "t0": t0.isoformat(),
        "t0_poprzedni": porownanie["t0_poprzedni"],
        "wersja_modelu": przypisanie["wersja_modelu"],
        "czlonkowie": przypisanie["czlonkowie"],
        "szum_pct": przypisanie["szum_pct"],
        "stabilnosc_pct": porownanie.get("stabilnosc_pct"),
        "wspolni": porownanie.get("wspolni"),
        "dopasowanie_numerow": porownanie.get("dopasowanie_numerow"),
        "kontrolna": kontrolna["kontrolna"],
        "plik_csv": eksport["plik"],
        "plik_csv_sha256": eksport["sha256"],
        "alert": bool(powody),
        "powody_alertu": powody,
        "uwagi": uwagi,
        "progi": progi,
    }
    wiersz = {
        **{k: wynik[k] for k in ("t0", "t0_poprzedni", "wersja_modelu", "czlonkowie", "szum_pct", "stabilnosc_pct")},
        **{k: wynik[k] for k in ("wspolni", "dopasowanie_numerow", "kontrolna", "plik_csv", "plik_csv_sha256")},
        "przeplywy": json.dumps(porownanie["przeplywy"], ensure_ascii=False) if "przeplywy" in porownanie else None,
        "alert": wynik["alert"],
        "powody_alertu": json.dumps(powody, ensure_ascii=False),
        "uwagi": json.dumps(uwagi, ensure_ascii=False),
        "progi": json.dumps(progi),
        "przeliczono": _teraz_lokalnie(),
    }
    con = polacz(ust.baza, tylko_odczyt=False)
    try:
        con.execute("BEGIN TRANSACTION")
        try:
            con.execute(TABELA_PRZELICZEN)
            con.execute(f"COMMENT ON TABLE segmenty_przeliczenia IS {_literal(OPIS_PRZELICZEN)}")
            con.execute("DELETE FROM segmenty_przeliczenia WHERE t0 = $t0", {"t0": t0})
            kolumny = ", ".join(wiersz)
            con.execute(
                f"INSERT INTO segmenty_przeliczenia ({kolumny}) VALUES ({', '.join('$' + k for k in wiersz)})", wiersz
            )
            con.execute("COMMIT")
        except Exception:
            con.execute("ROLLBACK")
            raise
    finally:
        con.close()
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Przebieg
# --------------------------------------------------------------------------------------------------------------------


class Kroki(Protocol):
    """Wykonawca kroków: w Inngest `step.run` i `step.send_event`, lokalnie zwykłe wywołanie."""

    def run(self, nazwa: str, funkcja: Callable[..., Any], *argumenty: Any) -> Any: ...

    def wyslij(self, nazwa: str, zdarzenie: str, dane: dict) -> None: ...


def uruchom(kroki: Kroki, dane_zdarzenia: Mapping[str, Any] | None, logger: logging.Logger) -> dict:
    """Całe przeliczenie, krok po kroku. Kod poza krokami tylko je wywołuje, więc Inngest może go odtwarzać."""
    miesiac = kroki.run("miesiac", wybierz_miesiac, dict(dane_zdarzenia or {}))
    kroki.run("cechy", krok_cechy, miesiac)
    przypisanie = kroki.run("przypisanie", krok_przypisanie, miesiac)
    porownanie = kroki.run("porownanie", krok_porownanie, miesiac)
    kontrolna = kroki.run("grupa-kontrolna", krok_grupa_kontrolna, miesiac)
    eksport = kroki.run("eksport-mailo", krok_eksport, miesiac)
    podsumowanie = kroki.run("podsumowanie", krok_podsumowanie, miesiac, przypisanie, porownanie, kontrolna, eksport)
    if podsumowanie["alert"]:
        logger.warning("Segmenty %s: alert (%s)", miesiac, "; ".join(podsumowanie["powody_alertu"]))
        kroki.wyslij("alert", ZDARZENIE_ALERTU, podsumowanie)
    return podsumowanie


class KrokiLokalne:
    """Kroki po kolei w tym procesie (przebieg ręczny i testy); zdarzenie alertu trafia tylko do logu."""

    def __init__(self, logger: logging.Logger) -> None:
        self.logger = logger
        self.wyslane: list[tuple[str, dict]] = []

    def run(self, nazwa: str, funkcja: Callable[..., Any], *argumenty: Any) -> Any:
        poczatek = time.monotonic()
        wynik = funkcja(*argumenty)
        self.logger.info("krok %s: %.1f s", nazwa, time.monotonic() - poczatek)
        return wynik

    def wyslij(self, nazwa: str, zdarzenie: str, dane: dict) -> None:
        self.wyslane.append((zdarzenie, dane))
        self.logger.warning("zdarzenie %s (przebieg lokalny, Inngest go nie dostaje)", zdarzenie)


def main() -> None:
    parser = argparse.ArgumentParser(description="Miesięczne przeliczenie segmentów i lista dla Mailo (bez Inngest).")
    parser.add_argument("--miesiac", action="append", help="RRRR-MM; można podać kilka razy, po kolei od najstarszego")
    miesiace = parser.parse_args().miesiac or [None]
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logger = logging.getLogger("przeliczenie_miesieczne")
    for miesiac in miesiace:
        wynik = uruchom(KrokiLokalne(logger), {"miesiac": miesiac} if miesiac else {}, logger)
        print(json.dumps(wynik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
