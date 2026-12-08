"""Persony z warsztatu 2023 a segmenty Segmentacji v4 (`v2_hdbscan`): raport docs/c1_persony.md.

Uruchomienie z katalogu głównego repozytorium (baza z `cechy_segmentacji` dla 2026-09-30 i zapisany model v2_hdbscan):

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.persony

Wynik trafia do `evals/wyniki_persony.json`, a tabele do `evals/tabele_persony.md`. Persony mają tu tylko numery
z dokumentu `data/docs/persony_warsztat_2023.md` (1-12). Nazw person ani nazw segmentów kod nie zapisuje.

Zapisane 2026-12-08 przed pierwszym uruchomieniem. Profile segmentów znałem już z docs/c1_profile.md, dlatego progi
w opisach person biorę z rozkładu wszystkich 213 916 członków (kwantyle) albo z samego słownictwa dokumentu
(„głównie” = ponad połowa), a nie z profili segmentów.

Opis persony to warunki na zachowaniu zakupowym członka w oknie 24 miesięcy (2024-10-01 - 2026-09-30), tylko z części
„Czego szuka”, „Gdzie kupuje” i zdań o tym, jak persona kupuje. Wiek, płeć, rodzina, zawód, dochód i styl życia nie
wchodzą do warunków. Członek pasuje do persony, gdy spełnia wszystkie warunki (persona z 1-3 warunkami) albo wszystkie
oprócz jednego (persona z 4 i więcej warunkami). Słownik:
- „często” = liczba zakupów F ≥ 75. percentyl wszystkich członków; „rzadko” = F ≤ 25. percentyl;
- „w małych ilościach”, „drobne” = średnia wartość zakupu ≤ mediana wszystkich członków;
- „głównie X” = udział X w wartości zakupów > 0,5; „w salonie” = udział e-sklepu < 0,5;
- „z kodem” = co najmniej połowa zakupów z kodem promocji;
- „komplet naraz” = jeden zakup z płytkami, ceramiką sanitarną i armaturą jednocześnie;
- „hurtowe ilości” = zakup z liczbą m² płytek ≥ 95. percentyl zakupów z płytkami;
- „wielkie formaty” = ponad połowa m² płytek w formacie 60x120 (największy format w kartotece);
- „najtańsze” = ponad połowa pozycji to SKU z najtańszej ćwiartki cen katalogowych swojej kategorii;
- „rano w dni robocze” = ponad połowa zakupów w salonie od poniedziałku do piątku przed 11:00 (salony działają 9-19);
- „w sobotę” / „w weekend” = ponad połowa zakupów w salonie w sobotę (w niedzielę salony prawie nie sprzedają);
- „w kilka tygodni” = wszystkie zakupy w oknie w ciągu 42 dni;
- „kilka adresów” = zamówienia e-sklepu na co najmniej 2 różne adresy dostawy; „paletowo” = co najmniej jedno
  zamówienie z transportem paletowym;
- „powtarzalne zestawy” = ta sama płytka (SKU) kupiona w co najmniej 2 różnych dniach;
- „chętnie zwraca” = co najmniej jeden zwrot z powodem `nie_pasuje` albo `rezygnacja`.
Warunki każdej persony są w `PERSONY`. Persona 11 nie ma warunków (dane nie mają cech ekologicznych ani śladu
węglowego, a „produkcja lokalna” to po prostu każda płytka), a persona 12 ma tylko przybliżenie (brodzik i mata
antypoślizgowa), bo dane nie mają klasy antypoślizgowości płytek, uchwytów dla osób starszych ani brodzików bez progu.

Reguła przypisania (dla każdej persony z warunkami):
- pokrycie w segmencie = odsetek członków segmentu, którzy pasują do persony; iloraz = pokrycie w segmencie / pokrycie
  wśród pozostałych członków (inne segmenty i szum);
- segment persony S* = segment (z 10, bez szumu) o najwyższym ilorazie;
- „odpowiada S*”: iloraz ≥ 2 i co najmniej 50% członków pasujących do persony jest w S*;
- „częściowo S*”: iloraz ≥ 1,5 i co najmniej 25% pasujących jest w S*;
- „brak odpowiednika”: w pozostałych przypadkach (zachowanie persony rozkłada się na wiele segmentów);
- „persona prawie nie występuje”: mniej niż 100 pasujących członków (wtedy bez przypisania).

Sprawdziany zapisane przed pierwszym uruchomieniem:
1. Hipoteza: przypisanie persony nie jest przypadkiem. Sprawdzian: 200 losowych przemieszań segmentów między członkami
   (ziarno 0); najwyższy iloraz w losowym podziale. Obala dla persony: iloraz S* ≤ 99. percentyl najwyższych ilorazów
   z losowych podziałów.
2. Hipoteza: przypisanie nie zależy od dokładnych progów słownika. Sprawdzian: te same warunki z progami łagodniejszymi
   i ostrzejszymi (`WARIANTY`: percentyle o 10 punktów, udziały o 0,1, 42 dni na 56 i 28). Obala dla persony: S* albo
   werdykt („odpowiada”, „częściowo”, „brak”) zmienia się w którymkolwiek wariancie.
3. Hipoteza: dane odróżniają persony przypisane do tego samego segmentu. Sprawdzian: indeks Jaccarda zbiorów
   pasujących członków dla każdej pary person z tym samym S*. Obala dla pary: Jaccard ≥ 0,5 (dane ich nie odróżniają).

Dopisane po pierwszym uruchomieniu (opis, nie sprawdzian, bez progów): kim są członkowie pasujący do persony (odsetek
z kartą wykonawcy, mediana liczby zakupów i średniej wartości zakupu, średni udział e-sklepu) i odwrotna tabela:
które persony trafiają do każdego segmentu. Persony 1 i 7 nie mają progów zależnych od wariantu, więc sprawdzian 2
nie może ich obalić.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja import karty
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.evals.cechy_sprawdziany import pl, tabela_md
from api.ai.segmentacja.evals.profile_v2_hdbscan import OKNO, T0

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_persony.json"
TABELE = KATALOG / "tabele_persony.md"
MIN_PASUJACYCH = 100
PERMUTACJE = 200

WARIANTY = {
    "podstawowy": {"q_czesto": 0.75, "q_rzadko": 0.25, "q_male": 0.50, "q_hurt": 0.95, "q_akcesoria": 0.75,
                   "udzial": 0.5, "dni": 42},
    "lagodniej": {"q_czesto": 0.65, "q_rzadko": 0.35, "q_male": 0.60, "q_hurt": 0.90, "q_akcesoria": 0.65,
                  "udzial": 0.4, "dni": 56},
    "ostrzej": {"q_czesto": 0.85, "q_rzadko": 0.15, "q_male": 0.40, "q_hurt": 0.98, "q_akcesoria": 0.85,
                "udzial": 0.6, "dni": 28},
}  # fmt: skip

ZAPYTANIE_ZACHOWANIA = f"""
-- Cechy zachowania członków w oknie 24 miesięcy, których nie ma w `cechy_segmentacji`: zakup kompletu, dzień i godzina
-- zakupu w salonie, liczba salonów, rozpiętość zakupów, m² i formaty płytek, ceny SKU, wybrane typy produktów (z nazwy
-- w kartotece) i zakupy z kampanii Mailo (UTM). Członkowie z tabeli `wybrani`. Sumy m² zaokrąglamy, bo kolejność
-- sumowania w DuckDB zmienia ostatnie cyfry, a członek na granicy progu udziału przeskakiwałby między przebiegami.
WITH {OKNO},
ceny AS (
    SELECT kategoria, quantile_cont(cena_katalogowa_netto, 0.25) AS p25 FROM erp_kartoteka GROUP BY kategoria
),
pozycje AS (
    SELECT p.id_transakcji, p.kategoria, p.ilosc, k.format, k.nazwa,
           k.cena_katalogowa_netto <= c.p25 AS tani
    FROM sprzedaz_pozycje p
    JOIN erp_kartoteka k USING (sku)
    JOIN ceny c ON c.kategoria = k.kategoria
    WHERE p.id_transakcji IN (SELECT id_transakcji FROM transakcje)
),
tr AS (
    SELECT t.id_transakcji, t.id_czlonka, t.kanal, t.id_salonu, t.data_czas, t.utm_kampania,
           bool_or(p.kategoria IN ('plytki_standard', 'plytki_premium')) AND bool_or(p.kategoria = 'ceramika_sanitarna')
               AND bool_or(p.kategoria = 'armatura') AS komplet,
           round(coalesce(sum(p.ilosc) FILTER (WHERE p.kategoria IN ('plytki_standard', 'plytki_premium')), 0), 4)
               AS m2_plytek,
           round(coalesce(sum(p.ilosc) FILTER (WHERE p.kategoria IN ('plytki_standard', 'plytki_premium')
                                                AND p.format = '60x120'), 0), 4) AS m2_60x120,
           count(*) FILTER (WHERE p.nazwa LIKE 'Bateria kuchenna%') AS bateria_kuchenna,
           count(*) FILTER (WHERE p.nazwa LIKE 'Brodzik%') AS brodzik,
           count(*) FILTER (WHERE p.nazwa LIKE 'Mata antypoślizgowa%') AS mata_antyposlizgowa,
           count(*) AS pozycje, count(*) FILTER (WHERE p.tani) AS pozycje_tanie
    FROM transakcje t JOIN pozycje p USING (id_transakcji)
    WHERE t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
    GROUP BY t.id_transakcji, t.id_czlonka, t.kanal, t.id_salonu, t.data_czas, t.utm_kampania
)
SELECT id_czlonka,
       count(*) FILTER (WHERE komplet AND kanal = 'salon') AS komplet_salon,
       count(*) FILTER (WHERE komplet AND kanal = 'salon' AND isodow(data_czas) = 6) AS komplet_salon_sobota,
       sum(bateria_kuchenna) AS bateria_kuchenna,
       sum(brodzik) AS brodzik,
       sum(mata_antyposlizgowa) AS mata_antyposlizgowa,
       count(DISTINCT id_salonu) AS salony_rozne,
       count(*) FILTER (WHERE kanal = 'salon') AS zakupy_salon,
       count(*) FILTER (WHERE kanal = 'salon' AND isodow(data_czas) <= 5 AND hour(data_czas) < 11)
           AS salon_rano_robocze,
       count(*) FILTER (WHERE kanal = 'salon' AND isodow(data_czas) = 6) AS salon_sobota,
       date_diff('day', min(data_czas), max(data_czas)) AS rozpietosc_dni,
       round(sum(m2_plytek), 4) AS m2_plytek,
       round(sum(m2_60x120), 4) AS m2_60x120,
       max(m2_plytek) AS max_m2_zakupu,
       sum(pozycje) AS pozycje,
       sum(pozycje_tanie) AS pozycje_tanie,
       count(*) FILTER (WHERE utm_kampania IS NOT NULL) AS zakupy_z_mailo
FROM tr
GROUP BY id_czlonka
"""

ZAPYTANIE_HURT = f"""
-- Rozkład m² płytek w jednym zakupie (zakupy z płytkami, członkowie z tabeli `wybrani`): próg „hurtowych ilości”.
WITH {OKNO}
SELECT quantile_cont(m2, [0.90, 0.95, 0.98]) AS kwantyle
FROM (
    SELECT t.id_transakcji, round(sum(p.ilosc), 4) AS m2
    FROM transakcje t JOIN sprzedaz_pozycje p USING (id_transakcji)
    WHERE p.kategoria IN ('plytki_standard', 'plytki_premium') AND t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
    GROUP BY t.id_transakcji
)
"""

ZAPYTANIE_POWTORZENIA = f"""
-- Ta sama płytka (SKU) kupiona w co najmniej 2 różnych dniach.
WITH {OKNO}
SELECT id_czlonka, max(dni) AS max_dni_tej_samej_plytki
FROM (
    SELECT t.id_czlonka, p.sku, count(DISTINCT CAST(t.data_czas AS DATE)) AS dni
    FROM transakcje t JOIN sprzedaz_pozycje p USING (id_transakcji)
    WHERE p.kategoria IN ('plytki_standard', 'plytki_premium') AND t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
    GROUP BY t.id_czlonka, p.sku
)
GROUP BY id_czlonka
"""

ZAPYTANIE_DOSTAWY = f"""
-- Zamówienia e-sklepu członków z okna: różne adresy dostawy, transport paletowy, adres firmowy.
WITH {OKNO}
SELECT t.id_czlonka,
       count(DISTINCT z.id_adresu_dostawy) AS adresy_dostawy,
       count(*) FILTER (WHERE z.sposob_dostawy = 'transport_paletowy') AS dostawy_paletowe,
       count(*) FILTER (WHERE a.typ = 'firma') AS dostawy_na_firme
FROM transakcje t
JOIN esklep_zamowienia z ON z.id_zamowienia = t.id_zamowienia
LEFT JOIN esklep_adresy a ON a.id_adresu = z.id_adresu_dostawy
WHERE t.kanal = 'e-sklep' AND t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
GROUP BY t.id_czlonka
"""

ZAPYTANIE_ZWROTY = f"""
-- Zwroty zakupów z okna zgłoszone do t0 z powodem „nie pasuje” albo „rezygnacja”.
WITH {OKNO}
SELECT t.id_czlonka, count(*) AS zwroty_nie_pasuje
FROM transakcje t JOIN zwroty z ON z.id_transakcji = t.id_transakcji
WHERE z.data_zgloszenia <= CAST($t0 AS DATE) AND z.powod IN ('nie_pasuje', 'rezygnacja')
  AND t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
GROUP BY t.id_czlonka
"""


def wczytaj_zachowanie(con) -> pd.DataFrame:
    """Członkowie z segmentem v4, cechami z `cechy_segmentacji` i cechami zachowania z zapytań wyżej."""
    t = karty.tabela_klientow(con)  # rejestruje tabelę `wybrani` (213 916 członków)
    m = t.copy()
    for zapytanie in (ZAPYTANIE_ZACHOWANIA, ZAPYTANIE_POWTORZENIA, ZAPYTANIE_DOSTAWY, ZAPYTANIE_ZWROTY):
        m = m.join(con.execute(zapytanie, {"t0": T0}).df().set_index("id_czlonka"))
    hurt = con.execute(ZAPYTANIE_HURT, {"t0": T0}).fetchone()[0]
    m = m.fillna({k: 0 for k in m.columns if m[k].dtype.kind in "fiu" and k not in t.columns})
    m.attrs["hurt_kwantyle"] = dict(zip((0.90, 0.95, 0.98), hurt))
    return m


# --------------------------------------------------------------------------------------------------------------------
# Warunki person (numer persony z data/docs/persony_warsztat_2023.md -> lista (opis, funkcja warunku))
# --------------------------------------------------------------------------------------------------------------------


def progi(m: pd.DataFrame, w: dict) -> dict:
    """Progi wariantu: kwantyle z rozkładu wszystkich członków i udziały ze słownika."""
    return {
        "czesto": float(m["f_transakcje"].quantile(w["q_czesto"])),
        "rzadko": float(m["f_transakcje"].quantile(w["q_rzadko"])),
        "male": float(m["aov_netto_pln"].quantile(w["q_male"])),
        "akcesoria": float(m["udzial_akcesoria"].quantile(w["q_akcesoria"])),
        "hurt": float(m.attrs["hurt_kwantyle"][w["q_hurt"]]),
        "udzial": w["udzial"],
        "dni": w["dni"],
    }


def _udzial(licznik: pd.Series, mianownik: pd.Series) -> pd.Series:
    return (licznik / mianownik.where(mianownik > 0)).fillna(0.0)


PLYTKI = ["udzial_plytki_standard", "udzial_plytki_premium"]

PERSONY: dict[int, list[tuple[str, object]]] = {
    1: [
        ("komplet (płytki + ceramika + armatura) w jednym zakupie w salonie, w sobotę",
         lambda m, p: m["komplet_salon_sobota"] >= 1),
    ],
    2: [
        ("komplet w jednym zakupie w salonie", lambda m, p: m["komplet_salon"] >= 1),
        ("bateria kuchenna (remont łazienki i kuchni)", lambda m, p: m["bateria_kuchenna"] >= 1),
        ("głównie w salonie", lambda m, p: m["udzial_esklepu"] < 1 - p["udzial"]),
    ],
    3: [
        ("komplet w jednym zakupie w salonie", lambda m, p: m["komplet_salon"] >= 1),
        ("wszystkie zakupy w ciągu kilku tygodni", lambda m, p: m["rozpietosc_dni"] <= p["dni"]),
        ("głównie w salonie", lambda m, p: m["udzial_esklepu"] < 1 - p["udzial"]),
    ],
    4: [
        ("często", lambda m, p: m["f_transakcje"] >= p["czesto"]),
        ("małe zakupy", lambda m, p: m["aov_netto_pln"] <= p["male"]),
        ("głównie chemia, kleje i płytki",
         lambda m, p: m["udzial_chemia_kleje"] + m[PLYTKI].sum(axis=1) > p["udzial"]),
        ("rabat wykonawczy (karta wykonawcy)", lambda m, p: m["karta_wykonawcy"]),
        ("różne salony", lambda m, p: m["salony_rozne"] >= 2),
        ("rano w dni robocze", lambda m, p: _udzial(m["salon_rano_robocze"], m["zakupy_salon"]) > p["udzial"]),
    ],
    5: [
        ("hurtowe ilości płytek w jednym zakupie", lambda m, p: m["max_m2_zakupu"] >= p["hurt"]),
        ("dostawy na kilka adresów", lambda m, p: m["adresy_dostawy"] >= 2),
        ("dostawa paletowa na budowę", lambda m, p: m["dostawy_paletowe"] >= 1),
    ],
    6: [
        ("głównie płytki premium", lambda m, p: m["udzial_plytki_premium"] > p["udzial"]),
        ("wielkie formaty (60x120)", lambda m, p: _udzial(m["m2_60x120"], m["m2_plytek"]) > p["udzial"]),
        ("głównie w salonie", lambda m, p: m["udzial_esklepu"] < 1 - p["udzial"]),
    ],
    7: [
        ("powtarzalne zestawy (ta sama płytka w różnych dniach)", lambda m, p: m["max_dni_tej_samej_plytki"] >= 2),
        ("dostawy na kilka adresów", lambda m, p: m["adresy_dostawy"] >= 2),
        ("dostawa paletowa", lambda m, p: m["dostawy_paletowe"] >= 1),
        ("salon i e-sklep", lambda m, p: (m["udzial_esklepu"] > 0) & (m["udzial_esklepu"] < 1)),
    ],
    8: [
        ("głównie e-sklep", lambda m, p: m["udzial_esklepu"] > p["udzial"]),
        ("z kodem promocji", lambda m, p: m["udzial_transakcji_z_promocja"] >= p["udzial"]),
        ("drobne zakupy", lambda m, p: m["aov_netto_pln"] <= p["male"]),
        ("chętnie zwraca", lambda m, p: m["zwroty_nie_pasuje"] >= 1),
        ("akcesoria", lambda m, p: m["udzial_akcesoria"] >= p["akcesoria"]),
    ],
    9: [
        ("głównie e-sklep", lambda m, p: m["udzial_esklepu"] > p["udzial"]),
        ("rzadko (gdy coś się zepsuje)", lambda m, p: m["f_transakcje"] <= p["rzadko"]),
        ("najtańsze zamienniki", lambda m, p: _udzial(m["pozycje_tanie"], m["pozycje"]) > p["udzial"]),
        ("wymiana elementów, bez płytek", lambda m, p: m[PLYTKI].sum(axis=1) == 0),
    ],
    10: [
        ("głównie armatura, akcesoria i meble",
         lambda m, p: m[["udzial_armatura", "udzial_akcesoria", "udzial_meble"]].sum(axis=1) > p["udzial"]),
        ("salon w sobotę", lambda m, p: _udzial(m["salon_sobota"], m["zakupy_salon"]) > p["udzial"]),
        ("coraz częściej e-sklep (jakiekolwiek zakupy w e-sklepie)", lambda m, p: m["udzial_esklepu"] > 0),
    ],
    11: [],
    12: [
        ("przybliżenie: brodzik", lambda m, p: m["brodzik"] >= 1),
        ("przybliżenie: mata antypoślizgowa", lambda m, p: m["mata_antyposlizgowa"] >= 1),
        ("salon z doradcą (głównie w salonie)", lambda m, p: m["udzial_esklepu"] < 1 - p["udzial"]),
    ],
}  # fmt: skip
PRZYBLIZENIA = {12}


def pasuje(m: pd.DataFrame, persona: int, p: dict) -> pd.Series:
    """Czy członek pasuje do persony: wszystkie warunki (1-3) albo wszystkie oprócz jednego (4 i więcej)."""
    warunki = PERSONY[persona]
    spelnione = sum(f(m, p).astype(int) for _, f in warunki)
    wymagane = len(warunki) if len(warunki) <= 3 else len(warunki) - 1
    return spelnione >= wymagane


# --------------------------------------------------------------------------------------------------------------------
# Przypisanie do segmentu
# --------------------------------------------------------------------------------------------------------------------


def ilorazy(maska: np.ndarray, segment: np.ndarray, segmenty: list[int]) -> dict[int, float]:
    wynik = {}
    for s in segmenty:
        w = segment == s
        poza = maska[~w].mean()
        wynik[s] = float(maska[w].mean() / poza) if poza > 0 else float("inf")
    return wynik


def przypisz(maska: np.ndarray, segment: np.ndarray, segmenty: list[int]) -> dict:
    n = int(maska.sum())
    pokrycie = {str(s): float(100 * maska[segment == s].mean()) for s in segmenty + [SEGMENT_POZA]}
    rozklad = {str(s): float(100 * (segment[maska] == s).mean()) if n else 0.0 for s in segmenty + [SEGMENT_POZA]}
    il = ilorazy(maska, segment, segmenty)
    if n < MIN_PASUJACYCH:
        return {"pasujacy": n, "pokrycie_pct": pokrycie, "rozklad_pct": rozklad, "ilorazy": il, "segment": None,
                "werdykt": "persona prawie nie występuje"}  # fmt: skip
    s = max(il, key=il.get)
    if il[s] >= 2 and rozklad[str(s)] >= 50:
        werdykt = "odpowiada"
    elif il[s] >= 1.5 and rozklad[str(s)] >= 25:
        werdykt = "częściowo"
    else:
        werdykt = "brak odpowiednika"
    return {"pasujacy": n, "pokrycie_pct": pokrycie, "rozklad_pct": rozklad, "ilorazy": il, "segment": int(s),
            "werdykt": werdykt}  # fmt: skip


def losowe_maksima(maska: np.ndarray, segment: np.ndarray, segmenty: list[int], ile=PERMUTACJE) -> np.ndarray:
    rng = np.random.default_rng(0)
    return np.array([max(ilorazy(maska, rng.permutation(segment), segmenty).values()) for _ in range(ile)])


def jaccard(a: np.ndarray, b: np.ndarray) -> float:
    suma = (a | b).sum()
    return float((a & b).sum() / suma) if suma else 0.0


def ocen(m: pd.DataFrame) -> dict:
    segment = m["segment"].to_numpy()
    segmenty = sorted(int(s) for s in np.unique(segment) if s != SEGMENT_POZA)
    p_war = {nazwa: progi(m, w) for nazwa, w in WARIANTY.items()}
    persony, maski = {}, {}
    for nr, warunki in PERSONY.items():
        if not warunki:
            persony[str(nr)] = {"warunki": [], "werdykt": "brak cech w danych", "segment": None}
            continue
        p = p_war["podstawowy"]
        maska = pasuje(m, nr, p).to_numpy()
        maski[nr] = maska
        pasujacy = m[maska]
        wpis = {
            "warunki": [opis for opis, _ in warunki],
            "przyblizenie": nr in PRZYBLIZENIA,
            "wymagane_warunki": len(warunki) if len(warunki) <= 3 else len(warunki) - 1,
            "pokrycie_warunkow_pct": [float(100 * f(m, p).mean()) for _, f in warunki],
            "opis_pasujacych": {
                "karta_wykonawcy_pct": float(100 * pasujacy["karta_wykonawcy"].mean()),
                "f_mediana": float(pasujacy["f_transakcje"].median()),
                "aov_mediana": float(pasujacy["aov_netto_pln"].median()),
                "udzial_esklepu_srednio_pct": float(100 * pasujacy["udzial_esklepu"].mean()),
            },
        } | przypisz(maska, segment, segmenty)
        if wpis["segment"] is not None:
            los = losowe_maksima(maska, segment, segmenty)
            wpis["sprawdzian_1"] = {
                "iloraz": wpis["ilorazy"][wpis["segment"]],
                "losowe_p99": float(np.percentile(los, 99)),
                "obalil": wpis["ilorazy"][wpis["segment"]] <= float(np.percentile(los, 99)),
            }
        warianty = {}
        for nazwa in ("lagodniej", "ostrzej"):
            w = przypisz(pasuje(m, nr, p_war[nazwa]).to_numpy(), segment, segmenty)
            warianty[nazwa] = {k: w[k] for k in ("pasujacy", "segment", "werdykt")}
        wpis["sprawdzian_2"] = {
            "warianty": warianty,
            "obalil": any(
                (w["segment"], w["werdykt"]) != (wpis["segment"], wpis["werdykt"]) for w in warianty.values()
            ),
        }
        persony[str(nr)] = wpis
    pary = []
    przypisane = {nr: persony[str(nr)]["segment"] for nr in maski if persony[str(nr)]["segment"] is not None}
    for a in przypisane:
        for b in przypisane:
            if a < b and przypisane[a] == przypisane[b]:
                j = jaccard(maski[a], maski[b])
                pary.append({"persony": [a, b], "segment": przypisane[a], "jaccard": j, "obalil": j >= 0.5})
    return {
        "t0": str(T0),
        "czlonkowie": len(m),
        "progi": p_war,
        "persony": persony,
        "sprawdzian_3_pary": pary,
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def tabele(w: dict) -> str:
    seg = [s for s in range(10)]
    czesci = ["### Tabela 3. Progi słownika (wariant podstawowy, z rozkładu 213 916 członków)", ""]
    p = w["progi"]["podstawowy"]
    czesci.append(
        tabela_md(
            ["Próg", "Wartość"],
            [
                ["„często”: F ≥", pl(p["czesto"], 0)],
                ["„rzadko”: F ≤", pl(p["rzadko"], 0)],
                ["„małe zakupy”: średni zakup ≤, zł netto", pl(p["male"], 2)],
                ["„akcesoria”: udział akcesoriów ≥", pl(p["akcesoria"], 3)],
                ["„hurtowe ilości”: m² płytek w jednym zakupie ≥", pl(p["hurt"], 2)],
            ],
        )
    )
    czesci += ["", "### Tabela 4. Persony: pasujący członkowie, segment i werdykt", ""]
    wiersze = []
    for nr, x in w["persony"].items():
        if not x["warunki"]:
            wiersze.append([nr, "–", "–", "–", "–", "–", x["werdykt"]])
            continue
        s = x["segment"]
        wiersze.append(
            [
                nr + (" (przybliżenie)" if x.get("przyblizenie") else ""),
                f"{pl(x['pasujacy'], 0)} ({pl(100 * x['pasujacy'] / w['czlonkowie'], 2)}%)",
                f"S{s}" if s is not None else "–",
                pl(x["ilorazy"][str(s)] if str(s) in x["ilorazy"] else x["ilorazy"][s], 2) if s is not None else "–",
                pl(x["pokrycie_pct"][str(s)], 2) if s is not None else "–",
                pl(x["rozklad_pct"][str(s)], 2) if s is not None else "–",
                x["werdykt"],
            ]
        )
    czesci.append(
        tabela_md(
            ["Persona", "Pasujący członkowie", "Segment S*", "Iloraz w S*", "Pokrycie w S*, %",
             "Pasujący w S*, % pasujących", "Werdykt"],
            wiersze,
        )  # fmt: skip
    )
    czesci += ["", "### Tabela 5. Gdzie są członkowie pasujący do persony, % pasujących (szum osobno)", ""]
    czesci.append(
        tabela_md(
            ["Persona"] + [f"S{s}" for s in seg] + ["szum"],
            [
                [nr] + [pl(x["rozklad_pct"][str(s)], 1) for s in seg] + [pl(x["rozklad_pct"][str(SEGMENT_POZA)], 1)]
                for nr, x in w["persony"].items()
                if x["warunki"]
            ],
        )
    )
    czesci += ["", "### Tabela 6. Iloraz pokrycia persony w każdym segmencie (segment / pozostali członkowie)", ""]
    czesci.append(
        tabela_md(
            ["Persona"] + [f"S{s}" for s in seg],
            [
                [nr] + [pl(x["ilorazy"][str(s)] if str(s) in x["ilorazy"] else x["ilorazy"][s], 2) for s in seg]
                for nr, x in w["persony"].items()
                if x["warunki"]
            ],
        )
    )
    czesci += ["", "### Tabela 7. Warunki person: odsetek wszystkich członków, którzy spełniają warunek", ""]
    wiersze = []
    for nr, x in w["persony"].items():
        for opis, pct in zip(x["warunki"], x.get("pokrycie_warunkow_pct", [])):
            wiersze.append([nr, opis, pl(pct, 2)])
        if x["warunki"]:
            wiersze.append([nr, f"członek pasuje, gdy spełnia co najmniej {x['wymagane_warunki']} z "
                            f"{len(x['warunki'])}", pl(100 * x["pasujacy"] / w["czlonkowie"], 2)])  # fmt: skip
    czesci.append(tabela_md(["Persona", "Warunek", "Spełnia, % członków"], wiersze))
    czesci += ["", "### Tabela 8. Sprawdziany 1 i 2", ""]
    wiersze = []
    for nr, x in w["persony"].items():
        if not x["warunki"]:
            continue
        s1 = x.get("sprawdzian_1")
        s2 = x["sprawdzian_2"]
        wiersze.append(
            [
                nr,
                (
                    (
                        f"{pl(s1['iloraz'], 2)} wobec {pl(s1['losowe_p99'], 2)}: "
                        + ("obalił" if s1["obalil"] else "nie obalił")
                    )
                    if s1
                    else "– (bez przypisania)"
                ),
                "; ".join(
                    f"{n}: {('S' + str(v['segment'])) if v['segment'] is not None else '–'}, {v['werdykt']} "
                    f"({pl(v['pasujacy'], 0)})"
                    for n, v in s2["warianty"].items()
                )
                + (": obalił" if s2["obalil"] else ": nie obalił"),
            ]
        )
    czesci.append(
        tabela_md(
            ["Persona", "Spr. 1: iloraz S* wobec 99. percentyla losowych", "Spr. 2: warianty progów (pasujący)"],
            wiersze,
        )
    )
    czesci += ["", "### Tabela 9. Kim są członkowie pasujący do persony (opis, nie sprawdzian)", ""]
    czesci.append(
        tabela_md(
            ["Persona", "Karta wykonawcy, %", "F, mediana", "Średni zakup, mediana, zł", "Udział e-sklepu, średnio, %"],
            [
                [nr, pl(o["karta_wykonawcy_pct"], 2), pl(o["f_mediana"], 0), pl(o["aov_mediana"], 2),
                 pl(o["udzial_esklepu_srednio_pct"], 2)]
                for nr, x in w["persony"].items()
                if x["warunki"]
                for o in [x["opis_pasujacych"]]
            ],
        )  # fmt: skip
    )
    czesci += ["", "### Tabela 10. Segmenty: persony z przypisaniem i persona o najwyższym ilorazie w segmencie", ""]
    wiersze = []
    for s in seg:
        przypisane = [
            f"{nr} ({x['werdykt']})"
            for nr, x in w["persony"].items()
            if x.get("segment") == s and x["werdykt"] in ("odpowiada", "częściowo")
        ]
        il = {nr: float(x["ilorazy"][str(s)]) for nr, x in w["persony"].items() if x["warunki"]}
        nr_max = max(il, key=il.get)
        wiersze.append([f"S{s}", ", ".join(przypisane) or "żadna", f"{nr_max} ({pl(il[nr_max], 2)})"])
    czesci.append(tabela_md(["Segment", "Persony przypisane", "Najwyższy iloraz w segmencie: persona"], wiersze))
    czesci += ["", "### Tabela 11. Sprawdzian 3: persony przypisane do tego samego segmentu", ""]
    czesci.append(
        tabela_md(
            ["Persony", "Segment", "Jaccard pasujących członków", "Werdykt"],
            [
                [f"{a} i {b}", f"S{x['segment']}", pl(x["jaccard"], 3), "obalił" if x["obalil"] else "nie obalił"]
                for x in w["sprawdzian_3_pary"]
                for a, b in [x["persony"]]
            ]
            or [["–", "–", "–", "brak par"]],
        )
    )
    return "\n".join(czesci) + "\n"


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def main() -> None:
    con = polacz()
    try:
        m = wczytaj_zachowanie(con)
    finally:
        con.close()
    wynik = ocen(m)
    WYNIKI.write_text(json.dumps(wynik, ensure_ascii=False, indent=2, default=_json) + "\n", encoding="utf-8")
    wynik = json.loads(WYNIKI.read_text(encoding="utf-8"))
    TABELE.write_text(tabele(wynik), encoding="utf-8")
    for nr, x in wynik["persony"].items():
        print(nr, x.get("pasujacy"), x.get("segment"), x["werdykt"])


if __name__ == "__main__":
    main()
