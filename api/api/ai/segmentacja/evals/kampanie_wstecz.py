"""Kampanie Mailo z Q3 2026 wstecz: czy segmenty reagują inaczej na tematy z zatwierdzonych kart
(raport docs/c1_kampanie_wstecz.md).

Uruchomienie z katalogu głównego repozytorium, w tej kolejności. W bazie musi być `cechy_segmentacji` dla 2026-08-31,
a w `versions/v2_hdbscan/artefakty/` zapisany model (odtwarza go
`python -m api.ai.segmentacja.versions.v2_hdbscan.model`).

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz --zatwierdz   # karty zatwierdzone
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz               # wyniki
    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz --tabele      # tabele raportu

Pierwszy krok zapisuje `docs/c1_karty_zatwierdzone.json`, drugi `evals/wyniki_kampanie_wstecz.json`, trzeci
`evals/tabele_kampanie_wstecz.md`.

Ustawienia zapisane 2026-12-08 przed pierwszym policzeniem czegokolwiek w podziale na segmenty. Wcześniej widziałem
tylko agregaty z `mail_kampanie` (np. że kampanie `remont` mają najwięcej zamówień z UTM, a `ogolny` najmniej)
i zgodność wysyłek z tymi agregatami, więc sprawdzian 4 nie jest ślepy.

Dane i definicje
- Kampanie: 39 kampanii z `mail_kampanie` wysłanych od 2026-07-01; każda ma wiersze w `mail_wysylki_2026q3`.
- Mail: wiersz `mail_wysylki_2026q3`. Otwarcie, kliknięcie i wypis to kolumny `otwarto`, `kliknieto`, `wypis`.
- Zakup z maila: transakcja odbiorcy w `sprzedaz_transakcje` z `utm_kampania = id_kampanii` i `data_czas`
  w [wyslano, wyslano + 7 dni). Liczymy transakcje, więc członek może mieć dwa zakupy z jednego maila. Zakupy z UTM
  sprzed wysyłki odrzucamy i podajemy ich liczbę.
- Pełne okno: ostatnia wysyłka kampanii + 7 dni <= 2026-10-01 00:00 (dane kończą się 2026-09-30). Kampanie
  z niepełnym oknem są w tabelach z oznaczeniem, ale nie w sprawdzianach.
- Wartość maila (PLN) = 180 × zakupy − 67 × wypisy − 0,004 na mail. Wartości i okno 7 dni czytamy z
  `contexts_boundaries/marketing_bc/zalozenia.yaml`.
- Segment odbiorcy: zapisany model `v2_hdbscan` (dopasowany na 2026-09-30, numery segmentów jak w kartach) przypisuje
  członków na cechach `cechy_segmentacji` z t0 = 2026-08-31 (`Model.przypisz`). Grupy odbiorców: S0-S9, „szum”
  (segment −1) i „bez segmentu” (bez wiersza w `cechy_segmentacji` na 2026-08-31: brak zakupu w oknie 24 miesięcy
  albo konto techniczne).
- Dopasowanie. Kampania ogólna (`ogolny`) jest dopasowana dla każdego odbiorcy. Kampania tematyczna jest dopasowana
  tylko dla segmentu z zatwierdzoną kartą, dla którego `MAPOWANIE` daje „tak”. Segmenty bez zatwierdzonej karty
  (S7, S5, S8), szum i odbiorcy bez segmentu dostają tylko kampanie ogólne, więc każdy ich mail tematyczny jest
  niedopasowany. Mail dopasowany to mail, który nowa polityka by wysłała.
- `MAPOWANIE`. Temat jest dopasowany, gdy któraś pozycja `co_wysylac` karty proponuje mail, którego główną treścią
  jest treść tematu, i żadna pozycja `czego_nie_wysylac` go nie wyklucza. Treść tematów (z tytułów kampanii Q3):
  promocja: kod albo rabat jako główny argument; remont: płytki (standard) i plan remontu, zestaw płytki + ceramika
  + armatura; akcesoria: akcesoria, armatura (baterie), meble, lustra; premium: płytki premium; fachowiec: oferta dla
  wykonawców (karta wykonawcy, kleje i fugi po cenie hurtowej, dostawa na budowę). Przy każdej parze stoi cytat
  z karty, a kod sprawdza, że cytat jest w zatwierdzonej karcie.

Sprawdziany i progi obalenia (zapisane przed uruchomieniem)
Zbiór główny: 7 segmentów z zatwierdzoną kartą × kampanie tematyczne z pełnym oknem. Efekt dopasowania to
współczynnik przy „dopasowany” w regresji ważonej liczbą maili na komórkach kampania × segment, z osobnym poziomem
dla każdej kampanii i każdego segmentu. Mówi, o ile PLN na mail więcej daje mail dopasowany od niedopasowanego, gdy
odjąć to, że niektóre segmenty kupują więcej po każdym mailu, a niektóre kampanie sprzedają lepiej u wszystkich.
Przedział 95%: bootstrap członków (wagi Poissona, 200 powtórzeń, ziarno 20261208).
1. Dopasowanie z kart podnosi wartość maila. Obala: dolna granica przedziału 95% efektu <= 0.
2. To zasługa mapowania z kart, a nie dowolnego przypisania tematów do segmentów. Sprawdzian: 1000 losowych mapowań
   (dla każdego tematu tyle samo segmentów co w `MAPOWANIE`, ziarno 20261208). Obala: p >= 0,05, czyli efekt z kart
   nie jest wyższy niż w 95% losowych mapowań.
3. Wynik nie jest echem zakupów z lipca i sierpnia, które weszły do cech segmentu z 2026-08-31. Sprawdzian: ten sam
   efekt na kampaniach tematycznych wysłanych od 2026-09-01 z pełnym oknem. Obala: efekt <= 0.
4. Liczenie z wysyłek zgadza się z Mailo. Sprawdzian: liczba odbiorców, otwarcia, kliknięcia i wypisy każdej kampanii
   wobec `mail_kampanie`; wszystkie transakcje z UTM kampanii (bez okna) wobec `zamowienia_utm` i ich wartość netto
   wobec `przychod_utm_netto`. Obala: jakakolwiek różnica (wartość netto: ponad 0,01 PLN).
Opisowo, bez progu: efekt dla otwarć, kliknięć, zakupów i wypisów; efekt osobno dla każdego segmentu i tematu;
wartość maili, których nowa polityka by nie wysłała; faktyczna marża zakupów z UTM wobec 180 PLN.

Dopisane po pierwszym uruchomieniu (2026-12-08), po obejrzeniu tabeli temat × segment:
- Rozbicie na segmenty i tematy liczymy wprost, bez regresji: w segmencie wartość maili dopasowanych, niedopasowanych
  i ogólnych; w temacie przewaga nad kampanią ogólną w tym samym segmencie, segmenty dopasowane wobec pozostałych
  z kartą. Współczynniki dla pojedynczych segmentów z regresji z jednym poziomem na kampanię zależą od mapowania
  pozostałych segmentów (np. S6 wychodził na plus, choć akcesoria to jego najsłabszy temat), więc były nieczytelne.
5. Segment bez karty (S5, S7, S8) ma temat, który daje mu więcej niż kampanie ogólne, więc polityka „tylko ogólne”
   coś mu zabiera. Sprawdzian: temat wybrany na kampaniach z lipca i sierpnia (najwyższa wartość maila), a na
   kampaniach z września wartość maila tego tematu wobec kampanii ogólnych. Obala: dolna granica przedziału 95%
   różnicy <= 0 dla któregokolwiek z trzech segmentów. Sprawdzian nie jest ślepy: tabela, którą widziałem,
   obejmowała też wrzesień.
"""

import argparse
import hashlib
import json
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.cechy import wczytaj_cechy
from api.ai.segmentacja.evals.cechy_sprawdziany import pl, tabela_md

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_kampanie_wstecz.json"
TABELE = KATALOG / "tabele_kampanie_wstecz.md"
KARTY_V2 = KATALOG_GLOWNY / "docs" / "c1_karty_v2.json"
WERYFIKACJA_V2 = KATALOG / "wyniki_weryfikacja_karty_v2.json"
ZATWIERDZONE = KATALOG_GLOWNY / "docs" / "c1_karty_zatwierdzone.json"
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "marketing_bc" / "zalozenia.yaml"

T0_SEGMENTU = date(2026, 8, 31)
POCZATEK_Q3 = date(2026, 7, 1)
PO_MIGAWCE = date(2026, 9, 1)
KONIEC_DANYCH = datetime(2026, 10, 1)
DECYZJA_ZATWIERDZONA = "przekazać marketingowi"
# docs/c1_weryfikacja.md, tabela 2; kod sprawdza, że wyniki weryfikacji dają ten sam zbiór.
SEGMENTY_ZATWIERDZONE = (9, 1, 6, 2, 4, 3, 0)
ZATWIERDZILA = "Agnieszka Wróbel"
DATA_ZATWIERDZENIA = "2026-12-08"
TEMAT_OGOLNY = "ogolny"
TEMATY = ("promocja", "remont", "akcesoria", "premium", "fachowiec")
LICZBA_SEGMENTOW = 10
GRUPY = [f"S{s}" for s in range(LICZBA_SEGMENTOW)] + ["szum", "bez segmentu"]
GRUPA_SZUM, GRUPA_BEZ = LICZBA_SEGMENTOW, LICZBA_SEGMENTOW + 1
ZIARNO = 20261208
POWTORZENIA_BOOTSTRAP = 200
LOSOWE_MAPOWANIA = 1000
PROG_P = 0.05

TAK, NIE = True, False
CO, CZEGO_NIE = "co_wysylac", "czego_nie_wysylac"
# (segment) -> temat -> (dopasowany, pole karty, cytat z karty). Cytat None: karta nie proponuje tej treści
# w `co_wysylac` i nie wyklucza jej w `czego_nie_wysylac`.
MAPOWANIE: dict[int, dict[str, tuple[bool, str, str | None]]] = {
    9: {
        "promocja": (TAK, CO, "Mailo z kodem sezonowym do e-sklepu na akcesoria i armaturę"),
        "remont": (NIE, CO, None),
        "akcesoria": (TAK, CO, "Mailo z kodem sezonowym do e-sklepu na akcesoria i armaturę"),
        "premium": (NIE, CZEGO_NIE, "Kampanii nastawionych głównie na płytki premium"),
        "fachowiec": (NIE, CZEGO_NIE, "Ofert kierowanych do wykonawców"),
    },
    1: {
        "promocja": (NIE, CZEGO_NIE, "Nie wysyłać kampanii opartych głównie na dużych kodach sezonowych"),
        "remont": (TAK, CO, "Uzupełnij chemię i płytki standard w salonie"),
        "akcesoria": (NIE, CZEGO_NIE, "Nie robić z płytek premium i mebli głównego tematu kampanii"),
        "premium": (NIE, CZEGO_NIE, "Nie robić z płytek premium i mebli głównego tematu kampanii"),
        "fachowiec": (TAK, CO, "Cykliczny mailing salonowy dla posiadaczy karty wykonawcy"),
    },
    6: {
        "promocja": (NIE, CZEGO_NIE, "Komunikacji opartej głównie na kodach WIOSNA20, LATO20 albo BLACK30"),
        "remont": (NIE, CO, None),
        "akcesoria": (TAK, CO, "Kampania uzupełniająca na chemię, kleje i akcesoria"),
        "premium": (NIE, CO, None),
        "fachowiec": (NIE, CZEGO_NIE, "Ofert dla wykonawców i częstych zakupów hurtowych"),
    },
    2: {
        "promocja": (
            NIE,
            CZEGO_NIE,
            "Nie wysyłać masowych kampanii, w których głównym argumentem jest kod sezonowy",
        ),
        "remont": (NIE, CO, None),
        "akcesoria": (NIE, CZEGO_NIE, "Nie robić z chemii, klejów i akcesoriów głównego tematu kampanii"),
        "premium": (TAK, CO, "przegląd kolekcji płytek premium"),
        "fachowiec": (NIE, CZEGO_NIE, "Nie kierować głównej komunikacji na kartę wykonawcy ani ofertę wykonawczą"),
    },
    4: {
        "promocja": (NIE, CZEGO_NIE, "Nie wysyłać kampanii, w której głównym argumentem jest kod rabatowy"),
        "remont": (TAK, CO, "zestawami z płytek standard, armatury i ceramiki sanitarnej"),
        "akcesoria": (
            TAK,
            CO,
            "propozycje produktów uzupełniających z armatury, ceramiki sanitarnej, akcesoriów i mebli",
        ),
        "premium": (NIE, CZEGO_NIE, "Nie wysyłać domyślnie kampanii na płytki premium"),
        "fachowiec": (NIE, CZEGO_NIE, "Nie wysyłać komunikacji typowo wykonawczej do całej grupy"),
    },
    3: {
        "promocja": (TAK, CO, "Mailo przed akcjami sezonowymi z kodem do realizacji w salonie"),
        "remont": (TAK, CO, "na zestaw: płytki standard + ceramika sanitarna + armatura"),
        "akcesoria": (NIE, CZEGO_NIE, "Nie robić głównego tematu z akcesoriów ani chemii i klejów"),
        "premium": (NIE, CO, None),
        "fachowiec": (NIE, CZEGO_NIE, "Nie kierować szeroko komunikacji dla wykonawców"),
    },
    0: {
        "promocja": (TAK, CO, "Kod sezonowy na ponowny zakup po zwrocie"),
        "remont": (TAK, CO, "Dobierzemy inny zestaw płytek i wyposażenia"),
        "akcesoria": (NIE, CO, None),
        "premium": (NIE, CO, None),
        "fachowiec": (NIE, CZEGO_NIE, "Komunikacji dla wykonawców"),
    },
}


# --------------------------------------------------------------------------------------------------------------------
# Karty zatwierdzone i mapowanie tematów
# --------------------------------------------------------------------------------------------------------------------


def _sha_json(x) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def zatwierdzone_karty(karty: dict, weryfikacja: dict) -> dict:
    """Karty z decyzją „przekazać marketingowi” w weryfikacji kart v2, z nazwami i treścią z kart."""
    decyzje = {k["segment"]: k for k in weryfikacja["karty"]}
    zatwierdzone = [s for s, d in decyzje.items() if d["decyzja"] == DECYZJA_ZATWIERDZONA]
    if sorted(zatwierdzone) != sorted(SEGMENTY_ZATWIERDZONE):
        raise ValueError(f"Weryfikacja daje inne karty niż docs/c1_weryfikacja.md: {sorted(zatwierdzone)}")
    wybrane, bez_karty = [], []
    for k in karty["karty"]:
        s, d = k["segment"], decyzje[k["segment"]]
        if d["nazwa"] != k["karta"]["nazwa"]:
            raise ValueError(f"S{s}: nazwa w weryfikacji ({d['nazwa']}) inna niż w karcie ({k['karta']['nazwa']})")
        if s not in SEGMENTY_ZATWIERDZONE:
            bez_karty.append(
                {"segment": s, "nazwa_karty_odrzuconej": d["nazwa"], "powody": d["powody"], "wysylka": "tylko ogólne"}
            )
            continue
        wybrane.append(
            {
                "segment": s,
                "nazwa": k["karta"]["nazwa"],
                "wersja_karty": "karty_v2 (poprawka)" if k["zmiana"] == "poprawka" else "karty_v1 (bez zmian)",
                "czlonkowie_t0": k["czlonkowie"],
                "weryfikacja": d["podsumowanie"],
                "karta_sha256": _sha_json(k["karta"]),
                "karta": k["karta"],
            }
        )
    bez_karty.append(
        {
            "segment": SEGMENT_POZA,
            "nazwa_karty_odrzuconej": None,
            "powody": ["szum HDBSCAN, bez karty"],
            "wysylka": "tylko ogólne",
        }
    )
    return {
        "opis": (
            "Karty segmentów Segmentacji v4 zatwierdzone do użycia w marketingu: karty, które w weryfikacji dostały "
            "decyzję „przekazać marketingowi” (przechodzą na próbce 1, próbce 2 i całym segmencie), z nazwami i "
            "treścią z kart. Segmenty bez zatwierdzonej karty dostają tylko kampanie ogólne."
        ),
        "zatwierdzila": ZATWIERDZILA,
        "data_zatwierdzenia": DATA_ZATWIERDZENIA,
        "podstawa": "docs/c1_weryfikacja.md, tabela 2 (kolumna „Decyzja”)",
        "segmentacja": karty["segmentacja"],
        "wersja_modelu": "v2_hdbscan",
        "t0_kart": karty["t0"],
        "stan_danych": karty["stan_danych"],
        "karty_zrodlowe": "docs/c1_karty_v2.json",
        "weryfikacja": "api/api/ai/segmentacja/evals/wyniki_weryfikacja_karty_v2.json",
        "kod": "api/api/ai/segmentacja/evals/kampanie_wstecz.py (zatwierdzone_karty)",
        "polityka_wysylki": "Segmenty bez zatwierdzonej karty i szum (segment −1) dostają tylko kampanie ogólne.",
        "segmenty_zatwierdzone": list(SEGMENTY_ZATWIERDZONE),
        "karty": wybrane,
        "segmenty_bez_karty": bez_karty,
    }


def sprawdz_mapowanie(zatw: dict, mapowanie: dict = MAPOWANIE) -> list[dict]:
    """Pary (segment, temat) z cytatem; błąd, gdy segmenty albo tematy się nie zgadzają albo cytatu nie ma w karcie."""
    karty = {k["segment"]: k["karta"] for k in zatw["karty"]}
    if set(mapowanie) != set(karty):
        raise ValueError(f"Mapowanie obejmuje {sorted(mapowanie)}, a zatwierdzone karty {sorted(karty)}")
    wiersze = []
    for s, tematy in mapowanie.items():
        if set(tematy) != set(TEMATY):
            raise ValueError(f"S{s}: mapowanie ma tematy {sorted(tematy)}, a powinno {sorted(TEMATY)}")
        for t in TEMATY:
            tak, pole, cytat = tematy[t]
            if tak and (pole != CO or cytat is None):
                raise ValueError(f"S{s}, {t}: dopasowanie wymaga cytatu z co_wysylac")
            if cytat is not None and not any(cytat in poz for poz in karty[s][pole]):
                raise ValueError(f"S{s}, {t}: cytatu „{cytat}” nie ma w polu {pole} karty")
            wiersze.append(
                {"segment": s, "nazwa": karty[s]["nazwa"], "temat": t, "dopasowany": tak, "pole": pole, "cytat": cytat}
            )
    return wiersze


def tematy_segmentow(mapowanie: dict = MAPOWANIE) -> dict[int, set[str]]:
    return {s: {t for t, (tak, _, _) in tematy.items() if tak} for s, tematy in mapowanie.items()}


def macierz_dopasowania(tematy_kampanii: list[str], mapa: dict[int, set[str]]) -> np.ndarray:
    """Kampania × grupa: True, gdy nowa polityka wysłałaby kampanię do grupy."""
    d = np.zeros((len(tematy_kampanii), len(GRUPY)), dtype=bool)
    for k, temat in enumerate(tematy_kampanii):
        if temat == TEMAT_OGOLNY:
            d[k, :] = True
            continue
        for s, tematy in mapa.items():
            d[k, s] = temat in tematy
    return d


def losowe_mapowanie(rng: np.random.Generator, mapa: dict[int, set[str]]) -> dict[int, set[str]]:
    """Dla każdego tematu losuje tyle segmentów, ile ma go w `mapa`."""
    segmenty = sorted(mapa)
    nowa: dict[int, set[str]] = {s: set() for s in segmenty}
    for t in TEMATY:
        k = sum(t in mapa[s] for s in segmenty)
        for s in rng.choice(segmenty, size=k, replace=False):
            nowa[int(s)].add(t)
    return nowa


# --------------------------------------------------------------------------------------------------------------------
# Dane
# --------------------------------------------------------------------------------------------------------------------


def wczytaj_zalozenia(sciezka: Path = ZALOZENIA) -> dict[str, float]:
    z = yaml.safe_load(sciezka.read_text(encoding="utf-8"))["wartosc_maila"]
    klucze = ("marza_na_zakup_pln", "koszt_wypisu_pln", "koszt_wysylki_pln", "okno_atrybucji_dni")
    return {k: float(z[k]["wartosc"]) for k in klucze}


ZAPYTANIE_KAMPANIE = """
SELECT id_kampanii, data_wysylki, temat_kampanii, tytul, liczba_odbiorcow, otwarcia, klikniecia, wypisy,
       zamowienia_utm, przychod_utm_netto
FROM mail_kampanie
WHERE data_wysylki >= $poczatek
ORDER BY data_wysylki, id_kampanii
"""

ZAPYTANIE_WYSYLKI = """
WITH utm AS (
    SELECT w.id_kampanii, w.id_czlonka,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano AND t.data_czas < w.wyslano + to_days({okno}))
               AS zakupy,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano AND t.data_czas < w.wyslano + to_days({okno})
                            AND t.kanal = 'salon') AS zakupy_salon,
           coalesce(sum(t.marza_pln) FILTER (WHERE t.data_czas >= w.wyslano
                                             AND t.data_czas < w.wyslano + to_days({okno})), 0) AS marza,
           count(*) FILTER (WHERE t.data_czas < w.wyslano) AS przed_wysylka,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano + to_days({okno})) AS po_oknie
    FROM mail_wysylki_2026q3 w
    JOIN sprzedaz_transakcje t ON t.utm_kampania = w.id_kampanii AND t.id_czlonka = w.id_czlonka
    GROUP BY 1, 2
)
SELECT k.nr::SMALLINT AS kampania,
       (dense_rank() OVER (ORDER BY w.id_czlonka) - 1)::INTEGER AS czlonek,
       coalesce(s.grupa, {bez})::TINYINT AS grupa,
       w.otwarto::TINYINT AS otwarcia, w.kliknieto::TINYINT AS klikniecia, w.wypis::TINYINT AS wypisy,
       coalesce(u.zakupy, 0)::SMALLINT AS zakupy, coalesce(u.zakupy_salon, 0)::SMALLINT AS zakupy_salon,
       coalesce(u.marza, 0)::DOUBLE AS marza,
       coalesce(u.przed_wysylka, 0)::SMALLINT AS przed_wysylka, coalesce(u.po_oknie, 0)::SMALLINT AS po_oknie
FROM mail_wysylki_2026q3 w
JOIN kampanie_nr k USING (id_kampanii)
LEFT JOIN segmenty_odbiorcow s USING (id_czlonka)
LEFT JOIN utm u USING (id_kampanii, id_czlonka)
"""

ZAPYTANIE_OKNO = """
SELECT id_kampanii, min(wyslano) AS pierwsza, max(wyslano) AS ostatnia
FROM mail_wysylki_2026q3 GROUP BY 1
"""

ZAPYTANIE_UTM_BEZ_OKNA = """
SELECT utm_kampania AS id_kampanii, count(*) AS transakcje, sum(wartosc_netto) AS netto,
       count(*) FILTER (WHERE id_czlonka NOT IN (SELECT id_czlonka FROM mail_wysylki_2026q3 w
                                                  WHERE w.id_kampanii = t.utm_kampania)) AS spoza_odbiorcow
FROM sprzedaz_transakcje t
WHERE utm_kampania IN (SELECT id_kampanii FROM mail_kampanie WHERE data_wysylki >= $poczatek)
GROUP BY 1
"""


def segmenty_odbiorcow(con) -> tuple[pd.Series, dict]:
    """Segment każdego członka z `cechy_segmentacji` na T0_SEGMENTU według zapisanego modelu `v2_hdbscan`."""
    from api.ai.segmentacja.versions.v2_hdbscan import model as v4

    cechy = wczytaj_cechy(con, T0_SEGMENTU)
    segment = v4.Model.wczytaj().przypisz(cechy)
    opis = {
        "t0": T0_SEGMENTU.isoformat(),
        "model": "versions/v2_hdbscan (zapisany, dopasowany na 2026-09-30), Model.przypisz",
        "czlonkowie": len(segment),
        "liczebnosci": {str(k): int(v) for k, v in segment.value_counts().sort_index().items()},
        "etykiety_sha256": hashlib.sha256(segment.to_numpy().tobytes()).hexdigest(),
    }
    return segment, opis


def wczytaj_wysylki(con, segment: pd.Series, kampanie: pd.DataFrame, okno: int) -> dict[str, np.ndarray]:
    grupa = segment.where(segment != SEGMENT_POZA, GRUPA_SZUM).astype("int64")
    seg = pd.DataFrame({"id_czlonka": segment.index, "grupa": grupa.to_numpy()})
    nr = pd.DataFrame({"id_kampanii": kampanie["id_kampanii"], "nr": np.arange(len(kampanie))})
    con.register("segmenty_odbiorcow", seg)
    con.register("kampanie_nr", nr)
    try:
        d = con.execute(ZAPYTANIE_WYSYLKI.format(okno=int(okno), bez=GRUPA_BEZ)).df()
    finally:
        con.unregister("segmenty_odbiorcow")
        con.unregister("kampanie_nr")
    return {k: d[k].to_numpy() for k in d.columns}


# --------------------------------------------------------------------------------------------------------------------
# Komórki kampania × grupa i efekt dopasowania
# --------------------------------------------------------------------------------------------------------------------

POLA = ("otwarcia", "klikniecia", "wypisy", "zakupy", "zakupy_salon", "marza")


def komorki(d: dict[str, np.ndarray], n_kampanii: int, wagi: np.ndarray | None = None) -> dict[str, np.ndarray]:
    """Sumy na komórkach kampania × grupa (macierze n_kampanii × len(GRUPY)); `wagi` to waga każdego maila."""
    g = len(GRUPY)
    klucz = d["kampania"].astype(np.int64) * g + d["grupa"].astype(np.int64)

    def suma(x: np.ndarray | None) -> np.ndarray:
        w = x if wagi is None else (wagi if x is None else x * wagi)
        return np.bincount(klucz, weights=w, minlength=n_kampanii * g).reshape(n_kampanii, g).astype(float)

    c = {"maile": suma(None)}
    c.update({p: suma(d[p].astype(float)) for p in POLA})
    c["maile_z_zakupem"] = suma((d["zakupy"] > 0).astype(float))
    return c


def wartosc_maila(zakupy, wypisy, maile, z: dict[str, float]):
    with np.errstate(invalid="ignore", divide="ignore"):
        return (z["marza_na_zakup_pln"] * zakupy - z["koszt_wypisu_pln"] * wypisy) / maile - z["koszt_wysylki_pln"]


def miary(c: dict[str, np.ndarray], z: dict[str, float]) -> dict[str, np.ndarray]:
    """Miary na mail w każdej komórce: wartość (PLN), otwarcia i kliknięcia (%), zakupy i wypisy (na 1000 maili)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return {
            "wartosc": wartosc_maila(c["zakupy"], c["wypisy"], c["maile"], z),
            "otwarcia_pct": 100 * c["otwarcia"] / c["maile"],
            "klikniecia_pct": 100 * c["klikniecia"] / c["maile"],
            "zakupy_na_1000": 1000 * c["zakupy"] / c["maile"],
            "wypisy_na_1000": 1000 * c["wypisy"] / c["maile"],
        }


def efekt(
    maile: np.ndarray, y: np.ndarray, kolumny: list[np.ndarray], kampanie: np.ndarray, grupy: np.ndarray
) -> np.ndarray:
    """Współczynniki przy `kolumny` w regresji ważonej liczbą maili z poziomem dla każdej kampanii i grupy.

    Komórki: wybrane kampanie × wybrane grupy z co najmniej jednym mailem. `kolumny` to macierze kampania × grupa
    (np. 1 dla maila dopasowanego).
    """
    ks, gs = np.flatnonzero(kampanie), np.flatnonzero(grupy)
    sel = np.ix_(ks, gs)
    m, yy = maile[sel].ravel(), y[sel].ravel()
    kk, gg = np.repeat(np.arange(len(ks)), len(gs)), np.tile(np.arange(len(gs)), len(ks))
    x = [np.ones_like(m)]
    x += [(kk == i).astype(float) for i in range(1, len(ks))]
    x += [(gg == j).astype(float) for j in range(1, len(gs))]
    x += [np.asarray(c, dtype=float)[sel].ravel() for c in kolumny]
    ok = m > 0
    xm = np.column_stack(x)[ok]
    sw = np.sqrt(m[ok])
    beta, *_ = np.linalg.lstsq(xm * sw[:, None], yy[ok] * sw, rcond=None)
    return beta[-len(kolumny) :]


def surowa_roznica(maile: np.ndarray, sumy: dict[str, np.ndarray], dop: np.ndarray, kampanie, grupy, z) -> dict:
    """Wartość maila dopasowanego i niedopasowanego w zbiorze, bez wyrównania na segment i kampanię."""
    sel = np.ix_(np.flatnonzero(kampanie), np.flatnonzero(grupy))
    wynik = {}
    for nazwa, maska in (("dopasowane", dop[sel]), ("niedopasowane", ~dop[sel])):
        n = maile[sel][maska].sum()
        wynik[nazwa] = float(wartosc_maila(sumy["zakupy"][sel][maska].sum(), sumy["wypisy"][sel][maska].sum(), n, z))
    wynik["roznica"] = wynik["dopasowane"] - wynik["niedopasowane"]
    return wynik


class Zbiory:
    """Maski kampanii i grup dla sprawdzianów."""

    def __init__(self, kampanie: pd.DataFrame) -> None:
        tematyczne = (kampanie["temat_kampanii"] != TEMAT_OGOLNY).to_numpy()
        pelne = kampanie["pelne_okno"].to_numpy()
        po = (pd.to_datetime(kampanie["data_wysylki"]) >= pd.Timestamp(PO_MIGAWCE)).to_numpy()
        self.glowne = tematyczne & pelne
        self.wrzesien = tematyczne & pelne & po
        self.pelne = pelne
        self.ogolne = ~tematyczne & pelne
        self.przed = pelne & ~po
        self.po = pelne & po
        self.grupy = np.isin(np.arange(len(GRUPY)), SEGMENTY_ZATWIERDZONE)
        self.temat = kampanie["temat_kampanii"].to_numpy()
        # Sprawdzian 5: temat wybrany dla segmentu bez karty na lipcu i sierpniu (ustawia `wybierz_tematy`).
        self.najlepsze: dict[int, str] = {}


SEGMENTY_BEZ_KARTY = tuple(s for s in range(LICZBA_SEGMENTOW) if s not in SEGMENTY_ZATWIERDZONE)


def _wartosc(c: dict[str, np.ndarray], kampanie: np.ndarray, g: int, z: dict) -> float:
    """Wartość maila w grupie `g` na wybranych kampaniach (wszystkie maile razem)."""
    return float(
        wartosc_maila(c["zakupy"][kampanie, g].sum(), c["wypisy"][kampanie, g].sum(), c["maile"][kampanie, g].sum(), z)
    )


def wybierz_tematy(c: dict[str, np.ndarray], zb: Zbiory, z: dict) -> dict[int, dict]:
    """Dla segmentów bez karty: temat o najwyższej wartości maila na kampaniach z lipca i sierpnia."""
    wynik = {}
    for s in SEGMENTY_BEZ_KARTY:
        wartosci = {t: _wartosc(c, zb.przed & (zb.temat == t), s, z) for t in TEMATY}
        wynik[s] = {"temat": max(wartosci, key=wartosci.get), "lipiec_sierpien": wartosci}
    return wynik


def efekty(c: dict[str, np.ndarray], dop: np.ndarray, zb: Zbiory, z: dict[str, float]) -> dict[str, float]:
    """Wszystkie efekty (do bootstrapu): główny dla każdej miary, wrzesień, rozbicie, polityka, sprawdzian 5."""
    mi = miary(c, z)
    d = dop.astype(float)
    wynik = {f"glowny/{k}": float(efekt(c["maile"], v, [d], zb.glowne, zb.grupy)[0]) for k, v in mi.items()}
    wynik["wrzesien/wartosc"] = float(efekt(c["maile"], mi["wartosc"], [d], zb.wrzesien, zb.grupy)[0])
    wynik["surowa/wartosc"] = surowa_roznica(c["maile"], c, dop, zb.glowne, zb.grupy, z)["roznica"]
    # Segment z kartą wprost: maile dopasowane i niedopasowane z kampanii tematycznych oraz ogólne.
    for s in SEGMENTY_ZATWIERDZONE:
        tak = zb.glowne & dop[:, s]
        nie = zb.glowne & ~dop[:, s]
        wynik[f"segment/S{s}/dopasowane"] = _wartosc(c, tak, s, z)
        wynik[f"segment/S{s}/niedopasowane"] = _wartosc(c, nie, s, z)
        wynik[f"segment/S{s}/ogolne"] = _wartosc(c, zb.ogolne, s, z)
        wynik[f"segment/S{s}/roznica"] = wynik[f"segment/S{s}/dopasowane"] - wynik[f"segment/S{s}/niedopasowane"]
    # Temat: przewaga nad kampaniami ogólnymi w tym samym segmencie, segmenty dopasowane wobec niedopasowanych.
    for t in TEMATY:
        maska = zb.glowne & (zb.temat == t)
        przewaga = {s: _wartosc(c, maska, s, z) - _wartosc(c, zb.ogolne, s, z) for s in SEGMENTY_ZATWIERDZONE}
        tak = [przewaga[s] for s in SEGMENTY_ZATWIERDZONE if dop[maska][:, s].all()]
        nie = [przewaga[s] for s in SEGMENTY_ZATWIERDZONE if not dop[maska][:, s].any()]
        wynik[f"temat/{t}/dopasowane"] = float(np.mean(tak))
        wynik[f"temat/{t}/niedopasowane"] = float(np.mean(nie))
        wynik[f"temat/{t}/roznica"] = float(np.mean(tak) - np.mean(nie))
    # Polityka: wartość maila, którego nowa polityka by nie wysłała, w każdej grupie.
    for g, nazwa in enumerate(GRUPY):
        maska = zb.pelne & ~dop[:, g]
        if maska.any():
            wynik[f"polityka/{nazwa}"] = _wartosc(c, maska, g, z)
    # Sprawdzian 5: temat wybrany na lipcu i sierpniu wobec kampanii ogólnych, oba na wrześniu.
    for s, t in zb.najlepsze.items():
        wynik[f"bez_karty/S{s}/temat_wrzesien"] = _wartosc(c, zb.po & (zb.temat == t), s, z)
        wynik[f"bez_karty/S{s}/ogolne_wrzesien"] = _wartosc(c, zb.po & (zb.temat == TEMAT_OGOLNY), s, z)
        wynik[f"bez_karty/S{s}/roznica"] = (
            wynik[f"bez_karty/S{s}/temat_wrzesien"] - wynik[f"bez_karty/S{s}/ogolne_wrzesien"]
        )
    return wynik


def bootstrap(d: dict[str, np.ndarray], n_kampanii: int, dop: np.ndarray, zb: Zbiory, z: dict, n: int, ziarno: int):
    rng = np.random.default_rng(ziarno)
    n_czlonkow = int(d["czlonek"].max()) + 1
    proby = []
    for _ in range(n):
        w = rng.poisson(1.0, n_czlonkow).astype(float)[d["czlonek"]]
        proby.append(efekty(komorki(d, n_kampanii, w), dop, zb, z))
    return {k: [p[k] for p in proby] for k in proby[0]}


def permutacje(c: dict, tematy_kampanii: list[str], zb: Zbiory, z: dict, n: int, ziarno: int) -> list[float]:
    rng = np.random.default_rng(ziarno)
    mapa = tematy_segmentow()
    y = miary(c, z)["wartosc"]
    wyniki = []
    for _ in range(n):
        dop = macierz_dopasowania(tematy_kampanii, losowe_mapowanie(rng, mapa)).astype(float)
        wyniki.append(float(efekt(c["maile"], y, [dop], zb.glowne, zb.grupy)[0]))
    return wyniki


# --------------------------------------------------------------------------------------------------------------------
# Opis kampanii i grup
# --------------------------------------------------------------------------------------------------------------------


def _wiersz(sumy: dict[str, float], z: dict) -> dict:
    n = sumy["maile"]
    w = {k: float(v) for k, v in sumy.items()}
    w.update({k: (float(v) if n > 0 else None) for k, v in miary({k: np.array(v) for k, v in sumy.items()}, z).items()})
    w["wartosc_suma_pln"] = float(w["wartosc"] * n) if n > 0 else 0.0
    return w


def _sumy(c: dict[str, np.ndarray], maska: np.ndarray) -> dict[str, float]:
    return {k: float(v[maska].sum()) for k, v in c.items()}


def opis_kampanii(c, kampanie: pd.DataFrame, dop: np.ndarray, z: dict) -> list[dict]:
    wynik = []
    for k, r in enumerate(kampanie.itertuples()):
        wiersz = {
            "id_kampanii": r.id_kampanii,
            "data_wysylki": r.data_wysylki.isoformat(),
            "temat": r.temat_kampanii,
            "tytul": r.tytul,
            "pelne_okno": bool(r.pelne_okno),
            "dni_okna": float(r.dni_okna),
            "grupy_dopasowane": [GRUPY[g] for g in np.flatnonzero(dop[k])],
            "wszystkie": _wiersz(_sumy({p: v[k] for p, v in c.items()}, np.ones(len(GRUPY), bool)), z),
            "dopasowane": _wiersz(_sumy({p: v[k] for p, v in c.items()}, dop[k]), z),
            "niedopasowane": _wiersz(_sumy({p: v[k] for p, v in c.items()}, ~dop[k]), z),
            "grupy": {
                GRUPY[g]: dict(_wiersz({p: float(v[k, g]) for p, v in c.items()}, z), dopasowany=bool(dop[k, g]))
                for g in range(len(GRUPY))
            },
        }
        wynik.append(wiersz)
    return wynik


def opis_tematow(c, kampanie: pd.DataFrame, dop: np.ndarray, zb: Zbiory, z: dict) -> dict:
    """Temat × grupa na kampaniach z pełnym oknem."""
    wynik = {}
    for t in (*TEMATY, TEMAT_OGOLNY):
        maska_k = zb.pelne & (zb.temat == t)
        wynik[t] = {
            "kampanie": int(maska_k.sum()),
            "grupy": {
                GRUPY[g]: dict(
                    _wiersz({p: float(v[maska_k, g].sum()) for p, v in c.items()}, z),
                    dopasowany=bool(dop[maska_k, g].all()) if maska_k.any() else None,
                )
                for g in range(len(GRUPY))
            },
        }
    return wynik


def opis_grup(d: dict[str, np.ndarray], c, zb: Zbiory, z: dict) -> dict:
    wynik = {}
    for g, nazwa in enumerate(GRUPY):
        maska = d["grupa"] == g
        w = _wiersz(_sumy(c, (zb.pelne[:, None] & (np.arange(len(GRUPY)) == g)[None, :])), z)
        w["odbiorcy"] = int(np.unique(d["czlonek"][maska]).size)
        w["maile_q3"] = int(maska.sum())
        w["marza_na_zakup"] = w["marza"] / w["zakupy"] if w["zakupy"] else None
        w["zakupy_salon_pct"] = 100 * w["zakupy_salon"] / w["zakupy"] if w["zakupy"] else None
        wynik[nazwa] = w
    return wynik


def polityka(c, dop: np.ndarray, zb: Zbiory, z: dict) -> dict:
    """Maile Q3 z pełnym oknem, które nowa polityka by wysłała (dopasowane) i których by nie wysłała."""
    pelne = zb.pelne[:, None] & np.ones(len(GRUPY), bool)[None, :]
    zatw = np.isin(np.arange(len(GRUPY)), SEGMENTY_ZATWIERDZONE)[None, :]
    wynik = {}
    for nazwa, maska in (
        ("wyslalaby", pelne & dop),
        ("nie_wyslalaby", pelne & ~dop),
        ("nie_wyslalaby_segmenty_z_karta", pelne & ~dop & zatw),
        ("nie_wyslalaby_bez_karty", pelne & ~dop & ~zatw),
    ):
        wynik[nazwa] = _wiersz(_sumy(c, maska), z)
    wynik["wg_grupy"] = {
        GRUPY[g]: _wiersz(_sumy(c, pelne & ~dop & (np.arange(len(GRUPY)) == g)[None, :]), z) for g in range(len(GRUPY))
    }
    return wynik


def sprawdzian_zgodnosci(c, kampanie: pd.DataFrame, utm: pd.DataFrame) -> dict:
    roznice = []
    u = utm.set_index("id_kampanii")
    for k, r in enumerate(kampanie.itertuples()):
        moje = {
            "liczba_odbiorcow": c["maile"][k].sum(),
            "otwarcia": c["otwarcia"][k].sum(),
            "klikniecia": c["klikniecia"][k].sum(),
            "wypisy": c["wypisy"][k].sum(),
            "zamowienia_utm": u.loc[r.id_kampanii, "transakcje"] if r.id_kampanii in u.index else 0,
        }
        for pole, wartosc in moje.items():
            if int(round(wartosc)) != int(getattr(r, pole)):
                roznice.append(
                    {
                        "kampania": r.id_kampanii,
                        "pole": pole,
                        "mailo": int(getattr(r, pole)),
                        "z_danych": int(round(wartosc)),
                    }
                )
        netto = float(u.loc[r.id_kampanii, "netto"]) if r.id_kampanii in u.index else 0.0
        if abs(netto - r.przychod_utm_netto) > 0.01:
            roznice.append(
                {
                    "kampania": r.id_kampanii,
                    "pole": "przychod_utm_netto",
                    "mailo": r.przychod_utm_netto,
                    "z_danych": netto,
                }
            )
    return {
        "kampanie": len(kampanie),
        "roznice": roznice,
        "transakcje_utm_spoza_odbiorcow": int(utm["spoza_odbiorcow"].sum()),
        "obalil": bool(roznice),
    }


# --------------------------------------------------------------------------------------------------------------------
# Przebieg
# --------------------------------------------------------------------------------------------------------------------


def _przedzial(proby: list[float]) -> list[float]:
    return [float(np.percentile(proby, 2.5)), float(np.percentile(proby, 97.5))]


def ocen() -> dict:
    zatw = json.loads(ZATWIERDZONE.read_text(encoding="utf-8"))
    mapowanie = sprawdz_mapowanie(zatw)
    mapa = tematy_segmentow()
    z = wczytaj_zalozenia()
    okno = int(z["okno_atrybucji_dni"])
    con = polacz()
    try:
        kampanie = con.execute(ZAPYTANIE_KAMPANIE, {"poczatek": POCZATEK_Q3}).df()
        okna = con.execute(ZAPYTANIE_OKNO).df().set_index("id_kampanii")
        utm = con.execute(ZAPYTANIE_UTM_BEZ_OKNA, {"poczatek": POCZATEK_Q3}).df()
        koniec = con.execute("SELECT max(data_czas) FROM sprzedaz_transakcje").fetchone()[0]
        if koniec >= KONIEC_DANYCH:
            raise ValueError(f"Transakcje sięgają {koniec}, a koniec danych ustawiono na {KONIEC_DANYCH}")
        segment, opis_segmentow = segmenty_odbiorcow(con)
        kampanie["data_wysylki"] = pd.to_datetime(kampanie["data_wysylki"]).dt.date
        ostatnia = kampanie["id_kampanii"].map(okna["ostatnia"])
        kampanie["dni_okna"] = ((pd.Timestamp(KONIEC_DANYCH) - ostatnia).dt.total_seconds() / 86400).clip(upper=okno)
        kampanie["pelne_okno"] = ostatnia + pd.Timedelta(days=okno) <= KONIEC_DANYCH
        d = wczytaj_wysylki(con, segment, kampanie, okno)
    finally:
        con.close()

    n_k = len(kampanie)
    tematy_kampanii = kampanie["temat_kampanii"].tolist()
    dop = macierz_dopasowania(tematy_kampanii, mapa)
    zb = Zbiory(kampanie)
    c = komorki(d, n_k)
    wybor = wybierz_tematy(c, zb, z)
    zb.najlepsze = {s: w["temat"] for s, w in wybor.items()}

    glowne = efekty(c, dop, zb, z)
    boot = bootstrap(d, n_k, dop, zb, z, POWTORZENIA_BOOTSTRAP, ZIARNO)
    perm = permutacje(c, tematy_kampanii, zb, z, LOSOWE_MAPOWANIA, ZIARNO)
    efekty_ci = {k: {"efekt": v, "ci95": _przedzial(boot[k])} for k, v in glowne.items()}

    p = (1 + sum(x >= glowne["glowny/wartosc"] for x in perm)) / (1 + len(perm))
    zgodnosc = sprawdzian_zgodnosci(c, kampanie, utm)
    spr = {
        "1_dopasowanie_podnosi_wartosc": {
            "efekt": glowne["glowny/wartosc"],
            "ci95": efekty_ci["glowny/wartosc"]["ci95"],
            "obalil": bool(efekty_ci["glowny/wartosc"]["ci95"][0] <= 0),
        },
        "2_lepsze_niz_losowe_mapowanie": {
            "efekt": glowne["glowny/wartosc"],
            "losowe_min": float(min(perm)),
            "losowe_mediana": float(np.median(perm)),
            "losowe_p95": float(np.percentile(perm, 95)),
            "losowe_max": float(max(perm)),
            "losowe_wyzsze_lub_rowne": int(sum(x >= glowne["glowny/wartosc"] for x in perm)),
            "p": float(p),
            "obalil": bool(p >= PROG_P),
        },
        "3_wrzesien_po_migawce": {
            "kampanie": kampanie.loc[zb.wrzesien, "id_kampanii"].tolist(),
            "efekt": glowne["wrzesien/wartosc"],
            "ci95": efekty_ci["wrzesien/wartosc"]["ci95"],
            "obalil": bool(glowne["wrzesien/wartosc"] <= 0),
        },
        "4_zgodnosc_z_mailo": zgodnosc,
        "5_bez_karty_maja_lepszy_temat": {
            "dopisany_po_pierwszym_uruchomieniu": True,
            "segmenty": {
                f"S{s}": {
                    "temat": w["temat"],
                    "lipiec_sierpien": w["lipiec_sierpien"],
                    "temat_wrzesien": glowne[f"bez_karty/S{s}/temat_wrzesien"],
                    "ogolne_wrzesien": glowne[f"bez_karty/S{s}/ogolne_wrzesien"],
                    "roznica": efekty_ci[f"bez_karty/S{s}/roznica"],
                    "obalil": bool(efekty_ci[f"bez_karty/S{s}/roznica"]["ci95"][0] <= 0),
                }
                for s, w in wybor.items()
            },
        },
    }
    spr["5_bez_karty_maja_lepszy_temat"]["obalil"] = any(
        v["obalil"] for v in spr["5_bez_karty_maja_lepszy_temat"]["segmenty"].values()
    )
    return {
        "opis": "Kampanie Mailo Q3 2026 wstecz w podziale na segment odbiorcy i dopasowanie do zatwierdzonych kart.",
        "raport": "docs/c1_kampanie_wstecz.md",
        "data": date.today().isoformat(),
        "stan_danych": "eksport z 2026-09-30",
        "zalozenia": {"plik": "api/api/contexts_boundaries/marketing_bc/zalozenia.yaml", **z},
        "karty_zatwierdzone": {"plik": "docs/c1_karty_zatwierdzone.json", "sha256": _sha_json(zatw["karty"])},
        "segmenty": opis_segmentow,
        "mapowanie": mapowanie,
        "tematy_segmentow": {f"S{s}": sorted(t) for s, t in mapa.items()},
        "ustawienia": {
            "koniec_danych": KONIEC_DANYCH.isoformat(),
            "po_migawce": PO_MIGAWCE.isoformat(),
            "bootstrap": POWTORZENIA_BOOTSTRAP,
            "losowe_mapowania": LOSOWE_MAPOWANIA,
            "ziarno": ZIARNO,
            "grupy": GRUPY,
            "kampanie_glowne": kampanie.loc[zb.glowne, "id_kampanii"].tolist(),
            "kampanie_niepelne_okno": kampanie.loc[~zb.pelne, "id_kampanii"].tolist(),
        },
        "jakosc_danych": {
            "maile": int(len(d["kampania"])),
            "odbiorcy": int(d["czlonek"].max()) + 1,
            "zakupy_utm_w_oknie": int(d["zakupy"].sum()),
            "zakupy_utm_przed_wysylka": int(d["przed_wysylka"].sum()),
            "zakupy_utm_po_oknie": int(d["po_oknie"].sum()),
            "maile_z_kilkoma_zakupami": int((d["zakupy"] > 1).sum()),
            "ostatnia_transakcja": str(koniec),
        },
        "grupy": opis_grup(d, c, zb, z),
        "kampanie": opis_kampanii(c, kampanie, dop, z),
        "tematy": opis_tematow(c, kampanie, dop, zb, z),
        "polityka": polityka(c, dop, zb, z),
        "efekty": efekty_ci,
        "surowa_roznica_glowna": surowa_roznica(c["maile"], c, dop, zb.glowne, zb.grupy, z),
        "permutacje": perm,
        "sprawdziany": spr,
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _w(spr: dict) -> str:
    return "obalił" if spr["obalil"] else "nie obalił"


def _ci(e: dict, miejsca: int = 3) -> str:
    return f"{pl(e['efekt'], miejsca)} (95%: {pl(e['ci95'][0], miejsca)} do {pl(e['ci95'][1], miejsca)})"


def _m(x, miejsca: int = 2) -> str:
    return "–" if x is None else pl(x, miejsca)


def _miary_wiersza(w: dict) -> list[str]:
    return [
        pl(w["maile"], 0),
        _m(w["otwarcia_pct"]),
        _m(w["klikniecia_pct"]),
        _m(w["zakupy_na_1000"]),
        _m(w["wypisy_na_1000"]),
        _m(w["wartosc"], 3),
    ]


MIARY_NAGLOWKI = [
    "Maile",
    "Otwarcia, %",
    "Kliknięcia, %",
    "Zakupy z UTM na 1000",
    "Wypisy na 1000",
    "Wartość maila, PLN",
]
NAZWY_MIAR = {
    "wartosc": "wartość maila, PLN",
    "otwarcia_pct": "otwarcia, punkty proc.",
    "klikniecia_pct": "kliknięcia, punkty proc.",
    "zakupy_na_1000": "zakupy z UTM na 1000 maili",
    "wypisy_na_1000": "wypisy na 1000 maili",
}


def _nazwy_kart() -> dict[int, str]:
    zatw = json.loads(ZATWIERDZONE.read_text(encoding="utf-8"))
    return {k["segment"]: k["nazwa"] for k in zatw["karty"]}


def _grupa_opis(g: str, nazwy: dict[int, str]) -> str:
    if g.startswith("S") and int(g[1:]) in nazwy:
        return f"{g}: {nazwy[int(g[1:])]}"
    if g.startswith("S"):
        return f"{g} (bez karty)"
    return g


def tabele(w: dict) -> str:
    nazwy = _nazwy_kart()
    s = w["sprawdziany"]
    cz = []

    cz += ["### Tabela 1. Sprawdziany", ""]
    s1, s2, s3, s4, s5 = (s[k] for k in sorted(s))
    wynik5 = "; ".join(
        f"{g} ({v['temat']}): {pl(v['temat_wrzesien'], 3)} wobec {pl(v['ogolne_wrzesien'], 3)}, różnica "
        f"{_ci(v['roznica'])}{' – obalił' if v['obalil'] else ''}"
        for g, v in s5["segmenty"].items()
    )
    cz.append(
        tabela_md(
            ["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"],
            [
                [
                    1,
                    "Mail dopasowany według zatwierdzonych kart daje więcej wartości niż niedopasowany",
                    "efekt dopasowania na wartości maila (7 segmentów z kartą × "
                    f"{len(w['ustawienia']['kampanie_glowne'])} kampanii tematycznych z pełnym oknem), "
                    "bootstrap członków",
                    "dolna granica 95% ≤ 0",
                    _ci({"efekt": s1["efekt"], "ci95": s1["ci95"]}) + " PLN na mail",
                    _w(s1),
                ],
                [
                    2,
                    "To zasługa mapowania z kart, a nie dowolnego przypisania tematów",
                    f"{len(w['permutacje'])} losowych mapowań o tej samej liczbie segmentów na temat",
                    "p ≥ 0,05",
                    f"wyższych lub równych: {s2['losowe_wyzsze_lub_rowne']} z {len(w['permutacje'])} "
                    f"(p = {pl(s2['p'], 3)}); 95. percentyl losowych {pl(s2['losowe_p95'], 3)}",
                    _w(s2),
                ],
                [
                    3,
                    "Wynik nie jest echem zakupów z lipca i sierpnia w cechach segmentu z 2026-08-31",
                    f"ten sam efekt na kampaniach tematycznych od 2026-09-01 ({', '.join(s3['kampanie'])})",
                    "efekt ≤ 0",
                    _ci({"efekt": s3["efekt"], "ci95": s3["ci95"]}) + " PLN na mail",
                    _w(s3),
                ],
                [
                    4,
                    "Liczenie z wysyłek zgadza się z Mailo",
                    "odbiorcy, otwarcia, kliknięcia, wypisy, zamówienia i przychód z UTM bez okna "
                    "wobec `mail_kampanie`",
                    "jakakolwiek różnica",
                    f"różnic: {len(s4['roznice'])} w {s4['kampanie']} kampaniach",
                    _w(s4),
                ],
                [
                    5,
                    "Segment bez karty (S5, S7, S8) ma temat, który daje mu więcej niż kampanie ogólne "
                    "(dopisany po pierwszym uruchomieniu)",
                    "temat o najwyższej wartości maila w lipcu i sierpniu; na wrześniu wartość maila tego tematu "
                    "wobec kampanii ogólnych, bootstrap członków",
                    "dolna granica 95% różnicy ≤ 0 dla któregokolwiek segmentu",
                    wynik5 + " (PLN na mail)",
                    _w(s5),
                ],
            ],
        )
    )

    cz += ["", "### Tabela 2. Efekt dopasowania: wszystkie miary", ""]
    e = w["efekty"]
    wiersze = [[f"główny: {NAZWY_MIAR[k.split('/')[1]]}", _ci(e[k], 3)] for k in e if k.startswith("glowny/")]
    wiersze.append(["wrzesień (sprawdzian 3): wartość maila, PLN", _ci(e["wrzesien/wartosc"])])
    wiersze.append(["bez wyrównania na segment i kampanię: wartość maila, PLN", _ci(e["surowa/wartosc"])])
    cz.append(tabela_md(["Efekt dopasowania", "Wartość (przedział 95%, bootstrap członków)"], wiersze))
    r = w["surowa_roznica_glowna"]
    cz.append(
        f"\nBez wyrównania: mail dopasowany {pl(r['dopasowane'], 3)} PLN, "
        f"niedopasowany {pl(r['niedopasowane'], 3)} PLN (ten sam zbiór co efekt główny)."
    )

    cz += ["", "### Tabela 2a. Segmenty z kartą: wartość maila (PLN) na kampaniach z pełnym oknem", ""]
    wiersze = []
    for s_ in SEGMENTY_ZATWIERDZONE:
        g = f"S{s_}"
        wiersze.append(
            [
                _grupa_opis(g, nazwy),
                ", ".join(w["tematy_segmentow"][g]),
                pl(e[f"segment/{g}/dopasowane"]["efekt"], 3),
                pl(e[f"segment/{g}/niedopasowane"]["efekt"], 3),
                pl(e[f"segment/{g}/ogolne"]["efekt"], 3),
                _ci(e[f"segment/{g}/roznica"]),
            ]
        )
    cz.append(
        tabela_md(
            [
                "Segment",
                "Tematy dopasowane",
                "Dopasowane tematyczne",
                "Niedopasowane tematyczne",
                "Ogólne",
                "Różnica dopasowane − niedopasowane (95%)",
            ],
            wiersze,
        )
    )

    cz += ["", "### Tabela 2b. Tematy: przewaga nad kampanią ogólną w tym samym segmencie (PLN na mail)", ""]
    wiersze = []
    for t in TEMATY:
        seg = ", ".join(g for g, ts in w["tematy_segmentow"].items() if t in ts)
        wiersze.append(
            [
                t,
                seg,
                pl(e[f"temat/{t}/dopasowane"]["efekt"], 3),
                pl(e[f"temat/{t}/niedopasowane"]["efekt"], 3),
                _ci(e[f"temat/{t}/roznica"]),
            ]
        )
    cz.append(
        tabela_md(
            [
                "Temat",
                "Segmenty dopasowane",
                "Przewaga: segmenty dopasowane (średnia)",
                "Przewaga: pozostałe segmenty z kartą (średnia)",
                "Różnica (95%)",
            ],
            wiersze,
        )
    )

    cz += ["", "### Tabela 3. Mapowanie tematów na segmenty z zatwierdzonych kart", ""]
    wiersze = []
    for m in w["mapowanie"]:
        cytat = f"„{m['cytat']}”" if m["cytat"] else "karta nie proponuje tej treści"
        wiersze.append(
            [
                f"S{m['segment']}: {m['nazwa']}",
                m["temat"],
                "tak" if m["dopasowany"] else "nie",
                f"`{m['pole']}`" if m["cytat"] else "–",
                cytat,
            ]
        )
    cz.append(tabela_md(["Segment", "Temat", "Dopasowany", "Pole karty", "Cytat"], wiersze))

    cz += ["", "### Tabela 4. Odbiorcy według segmentu z 2026-08-31", ""]
    wiersze = []
    for g, d in w["grupy"].items():
        wiersze.append(
            [
                _grupa_opis(g, nazwy),
                pl(d["odbiorcy"], 0),
                pl(d["maile_q3"], 0),
                _m(d["marza_na_zakup"]),
                _m(d["zakupy_salon_pct"], 1),
            ]
        )
    cz.append(
        tabela_md(
            ["Grupa", "Odbiorcy", "Maile Q3", "Faktyczna marża na zakup z UTM, PLN", "Zakupy z UTM w salonie, %"],
            wiersze,
        )
    )

    cz += ["", "### Tabela 5. Kampanie Q3 2026: wszyscy odbiorcy", ""]
    wiersze = []
    for k in w["kampanie"]:
        okno = "pełne" if k["pelne_okno"] else f"niepełne ({pl(k['dni_okna'], 1)} dnia)"
        dop = "wszyscy" if k["temat"] == TEMAT_OGOLNY else (", ".join(k["grupy_dopasowane"]) or "–")
        wiersze.append(
            [k["id_kampanii"], k["data_wysylki"], k["temat"], k["tytul"], okno, dop, *_miary_wiersza(k["wszystkie"])]
        )
    cz.append(
        tabela_md(
            ["Kampania", "Wysłana", "Temat", "Tytuł", "Okno 7 dni", "Segmenty dopasowane", *MIARY_NAGLOWKI], wiersze
        )
    )

    cz += ["", "### Tabela 6. Kampanie Q3 2026: dopasowane i niedopasowane", ""]
    wiersze = []
    for k in w["kampanie"]:
        for grupa in ("dopasowane", "niedopasowane"):
            if k[grupa]["maile"] == 0:
                continue
            wiersze.append([k["id_kampanii"], k["temat"], grupa, *_miary_wiersza(k[grupa])])
    cz.append(tabela_md(["Kampania", "Temat", "Grupa", *MIARY_NAGLOWKI], wiersze))

    cz += ["", "### Tabela 7. Temat × segment (kampanie z pełnym oknem); pogrubione: dopasowane", ""]
    for miara, naglowek, miejsca in (
        ("wartosc", "wartość maila, PLN", 3),
        ("zakupy_na_1000", "zakupy z UTM na 1000 maili", 2),
        ("wypisy_na_1000", "wypisy na 1000 maili", 2),
        ("otwarcia_pct", "otwarcia, %", 1),
        ("klikniecia_pct", "kliknięcia, %", 2),
    ):
        wiersze = []
        for t, dt in w["tematy"].items():
            kom = []
            for g in GRUPY:
                x = dt["grupy"][g]
                tekst = _m(x[miara], miejsca)
                kom.append(f"**{tekst}**" if x["dopasowany"] else tekst)
            wiersze.append([f"{t} ({dt['kampanie']})", *kom])
        cz += [f"\n**{naglowek}**\n", tabela_md(["Temat (kampanie)", *GRUPY], wiersze)]

    cz += ["", "### Tabela 8. Maile, których nowa polityka by nie wysłała (kampanie z pełnym oknem)", ""]
    p = w["polityka"]
    opisy = {
        "wyslalaby": "wysłałaby (dopasowane)",
        "nie_wyslalaby": "nie wysłałaby (niedopasowane)",
        "nie_wyslalaby_segmenty_z_karta": "– w tym segmenty z kartą",
        "nie_wyslalaby_bez_karty": "– w tym S5, S7, S8, szum i bez segmentu",
    }
    wiersze = [
        [
            opisy[k],
            pl(p[k]["maile"], 0),
            pl(p[k]["zakupy"], 0),
            pl(p[k]["wypisy"], 0),
            pl(p[k]["wartosc_suma_pln"], 0),
            _m(p[k]["wartosc"], 3),
        ]
        for k in opisy
    ]
    cz.append(
        tabela_md(
            ["Nowa polityka", "Maile", "Zakupy z UTM", "Wypisy", "Wartość razem, PLN", "Wartość maila, PLN"], wiersze
        )
    )
    cz += ["", "**Maile, których polityka by nie wysłała, według grupy**", ""]
    wiersze = []
    for g in GRUPY:
        v = p["wg_grupy"][g]
        if v["maile"] == 0:
            continue
        wiersze.append(
            [
                _grupa_opis(g, nazwy),
                pl(v["maile"], 0),
                pl(v["zakupy"], 0),
                pl(v["wypisy"], 0),
                pl(v["wartosc_suma_pln"], 0),
                _ci(e[f"polityka/{g}"]),
            ]
        )
    cz.append(
        tabela_md(
            ["Grupa", "Maile", "Zakupy z UTM", "Wypisy", "Wartość razem, PLN", "Wartość maila, PLN (95%)"], wiersze
        )
    )

    cz += ["", "### Tabela 9. Wartość maila (PLN): kampania × segment; pogrubione: dopasowane", ""]
    wiersze = []
    for k in w["kampanie"]:
        kom = []
        for g in GRUPY:
            x = k["grupy"][g]
            tekst = _m(x["wartosc"], 3)
            kom.append(f"**{tekst}**" if x["dopasowany"] else tekst)
        wiersze.append([k["id_kampanii"] + ("" if k["pelne_okno"] else " *"), k["temat"], *kom])
    cz.append(tabela_md(["Kampania", "Temat", *GRUPY], wiersze))
    cz.append("\n\\* niepełne okno 7 dni (dane kończą się 2026-09-30).")

    cz += ["", "### Tabela 10. Kampania × segment: wszystkie miary", ""]
    wiersze = []
    for k in w["kampanie"]:
        for g in GRUPY:
            x = k["grupy"][g]
            wiersze.append(
                [
                    k["id_kampanii"],
                    k["temat"],
                    _grupa_opis(g, nazwy),
                    "tak" if x["dopasowany"] else "nie",
                    *_miary_wiersza(x),
                ]
            )
    cz.append(tabela_md(["Kampania", "Temat", "Grupa", "Dopasowany", *MIARY_NAGLOWKI], wiersze))
    return "\n".join(cz) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Kampanie Q3 2026 wstecz według segmentu i dopasowania do kart.")
    tryb = parser.add_mutually_exclusive_group()
    tryb.add_argument("--zatwierdz", action="store_true", help="zapisz docs/c1_karty_zatwierdzone.json")
    tryb.add_argument("--tabele", action="store_true", help="zapisz tabele z zapisanych wyników")
    args = parser.parse_args()
    if args.zatwierdz:
        karty = json.loads(KARTY_V2.read_text(encoding="utf-8"))
        weryfikacja = json.loads(WERYFIKACJA_V2.read_text(encoding="utf-8"))
        wynik = zatwierdzone_karty(karty, weryfikacja)
        ZATWIERDZONE.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"{ZATWIERDZONE}: {[(k['segment'], k['nazwa']) for k in wynik['karty']]}")
        return
    if args.tabele:
        wyniki = json.loads(WYNIKI.read_text(encoding="utf-8"))
        TABELE.write_text(tabele(wyniki), encoding="utf-8")
        print(TABELE)
        return
    wyniki = ocen()
    WYNIKI.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(wyniki["sprawdziany"], ensure_ascii=False, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
