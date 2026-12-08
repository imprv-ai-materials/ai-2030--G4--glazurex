"""C2: działanie RULES-22 w Q1 2026 i co stało się z nadużyciami z etykietą (raport `docs/c2_reguly.md`).

To jest punkt odniesienia („Nadużycia v0”) dla każdej kolejnej wersji: ten sam zbiór oceny i te same miary.
Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_reguly

Zbiór oceny: wszystkie zdarzenia z `ryzyko_zdarzenia`, których czas lokalny (Europe/Warsaw, przeliczony
z `data_czas_utc`) mieści się w [2026-01-01 00:00, 2026-04-01 00:00), z etykietami `ryzyko_etykiety` w stanie
na dzień eksportu (2026-09-30). Decyzje RULES-22 to zapisane kolumny `reguly_trafione`, `decyzja_regul`,
`przegladniete` i `decyzja_analityka`. Kolejna wersja podmienia CTE `decyzje` (te same kolumny dla tych samych
zdarzeń) i liczy te same tabele.

Każde nadużycie z etykietą trafia do dokładnie jednej grupy `wynik`:
- `zablokowane`: `decyzja_regul = 'blokada'`;
- `zlapane_przez_analitykow`: kolejka, przejrzane, `decyzja_analityka = 'odrzuc'`;
- `przeszlo_bez_reguly`: żadna reguła nie trafiła (`przepusc`);
- `przeszlo_nieprzejrzane`: kolejka, której nikt nie przejrzał w 24 h (przepuszczona automatycznie);
- `przeszlo_zatwierdzone`: kolejka, przejrzana i zatwierdzona.
„Alert” to zdarzenie, w którym trafiła co najmniej jedna reguła (blokada albo kolejka). Precyzja alertów to alerty
z etykietą w `ryzyko_etykiety` podzielone przez wszystkie alerty. Decyzja analityka `odrzuc` nie jest tu etykietą
(wariant z nią jest w tabeli 6 osobno). Kwota to `kwota_straty_pln` z etykiety.

Sprawdziany (hipoteza, sprawdzian, próg obalenia). Progi R1, R2 i R7 zapisałem po zapytaniach rozpoznawczych, które
pokazały mi wyniki, więc są słabsze. Progi R3-R6 zapisałem przed ich uruchomieniem.

- R1. `decyzja_regul` wynika z `reguly_trafione` i akcji reguł w `ryzyko_reguly`: blokada, gdy trafiła choć jedna
  reguła z akcją `blokada`; kolejka, gdy trafiły tylko reguły z akcją `kolejka`; przepuszczenie, gdy żadna. Próg:
  choć jedno zdarzenie Q1 2026 z inną decyzją albo z kodem reguły spoza `ryzyko_reguly`.
- R2. Analitycy przeglądają tylko kolejkę, a decyzję ma dokładnie każde przejrzane zdarzenie. Próg: choć jedno
  przejrzane zdarzenie spoza kolejki albo niezgodność `przegladniete` z `decyzja_analityka <> 'brak'`.
- R3. Etykiety zdarzeń z Q1 2026 są kompletne: od końca Q1 2026 do eksportu mija 183 dni, a w zdarzeniach
  z 2024-01-01 – 2025-03-31 (obserwowanych ponad 1,5 roku) etykieta prawie nigdy nie przychodzi później. Próg: co
  najmniej 1% etykiet tych zdarzeń przyszło po ponad 183 dniach.
- R4. Alerty RULES-22 trafiają w nadużycia częściej niż losowe zdarzenia. Linia bazowa: 1 000 razy losujemy bez
  zwracania tyle samo zdarzeń z Q1 2026 każdego typu (zamówienie, zwrot, punkty), ile było alertów tego typu
  (ziarno 0). Próg: precyzja alertów nie większa niż 97,5. percentyl precyzji losowań.
- R5. Każda reguła z trafieniami w Q1 2026 trafia w nadużycia częściej niż losowe zdarzenia tych samych typów.
  Sprawdzian: liczba trafień z etykietą wobec rozkładu sumy rozkładów dwumianowych (trafienia każdego typu × stopa
  nadużyć tego typu w Q1 2026). Próg: P(co najmniej tyle trafień z etykietą przy losowym wyborze) nie mniejsze niż
  0,05 / liczba reguł z trafieniami (poprawka Bonferroniego) → „nie lepsza niż losowa”.
- R6. Q1 2026 jest typowym kwartałem, więc nadaje się na punkt odniesienia. Sprawdzian: precyzja alertów i odsetek
  zatrzymanych nadużyć w kwartałach 2024-Q1 – 2026-Q1 (tabela 9). Próg: precyzja alertów Q1 2026 poza zakresem
  [najmniejsza, największa] z czterech poprzednich kwartałów (2025-Q1 – 2025-Q4).
- R7. Blokada i odrzucenie przez analityka zatrzymują zamówienie. Sprawdzian: status zamówień z Q1 2026 (stan na
  dzień eksportu, ponad 183 dni po zamówieniu). Próg: ponad 1% takich zamówień ma status `zrealizowane`, `zwrot` albo
  `chargeback` (osobno dla blokady i dla odrzucenia).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binom

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.evals.c2_dane import _na_json, _werdykt, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_reguly.json"

OD, DO = "2026-01-01", "2026-04-01"
EKSPORT = "2026-09-30"
LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"
ZIARNO, LOSOWANIA = 0, 1_000

# Decyzje RULES-22 zapisane w danych. Kolejna wersja podaje tu swoje decyzje dla tych samych zdarzeń.
DECYZJE_RULES22 = """
decyzje AS (
    SELECT id_zdarzenia, reguly_trafione, decyzja_regul, przegladniete, decyzja_analityka FROM ryzyko_zdarzenia
)"""


def zbior_sql(decyzje: str = DECYZJE_RULES22, od: str = OD, do: str = DO) -> str:
    """CTE `zbior`: zdarzenia okresu (czas lokalny) z decyzjami, etykietą i grupą `wynik`."""
    return f"""WITH {decyzje.strip()},
zbior AS (
    SELECT r.id_zdarzenia, r.typ_zdarzenia, r.id_zrodla, r.kwota_pln, {LOKALNY} AS lokalny,
           d.reguly_trafione, d.decyzja_regul, d.przegladniete, d.decyzja_analityka,
           e.typ_naduzycia, e.kwota_straty_pln,
           CASE WHEN d.decyzja_regul = 'blokada' THEN 'zablokowane'
                WHEN d.decyzja_analityka = 'odrzuc' THEN 'zlapane_przez_analitykow'
                WHEN d.decyzja_regul = 'przepusc' THEN 'przeszlo_bez_reguly'
                WHEN NOT d.przegladniete THEN 'przeszlo_nieprzejrzane'
                ELSE 'przeszlo_zatwierdzone'
           END AS wynik
    FROM ryzyko_zdarzenia r
    JOIN decyzje d USING (id_zdarzenia)
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE {LOKALNY} >= TIMESTAMP '{od} 00:00:00' AND {LOKALNY} < TIMESTAMP '{do} 00:00:00'
),
kody AS (
    SELECT id_zdarzenia, unnest(string_split(reguly_trafione, ';')) AS kod FROM zbior WHERE reguly_trafione IS NOT NULL
)"""


ZAPYTANIA_ZBIORU: dict[str, str] = {
    "2_odtworzenie": """
, odtworzone AS (
    SELECT z.id_zdarzenia, z.decyzja_regul, z.przegladniete, z.decyzja_analityka,
           CASE WHEN bool_or(g.akcja = 'blokada') THEN 'blokada'
                WHEN bool_or(g.akcja = 'kolejka') THEN 'kolejka'
                ELSE 'przepusc'
           END AS decyzja_odtworzona,
           count(k.kod) - count(g.kod) AS nieznane_kody
    FROM zbior z
    LEFT JOIN kody k USING (id_zdarzenia)
    LEFT JOIN ryzyko_reguly g ON g.kod = k.kod
    GROUP BY ALL
)
SELECT decyzja_regul AS decyzja_zapisana,
       decyzja_odtworzona,
       count(*) AS zdarzenia,
       sum(nieznane_kody)::BIGINT AS nieznane_kody,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_analityka <> 'brak') AS z_decyzja_analityka,
       count(*) FILTER (WHERE przegladniete <> (decyzja_analityka <> 'brak')) AS niezgodne_przejrzane_decyzja
FROM odtworzone
GROUP BY ALL
ORDER BY ALL
""",
    "3_dzialanie_regul": """
SELECT coalesce(typ_zdarzenia, 'razem') AS typ_zdarzenia,
       count(*) AS zdarzenia,
       count(reguly_trafione) AS alerty,
       round(100 * count(reguly_trafione) / count(*), 2) AS alerty_pct,
       count(*) FILTER (WHERE decyzja_regul = 'blokada') AS blokady,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka' AND NOT przegladniete) AS nieprzejrzane,
       count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') AS odrzucone_przez_analityka,
       count(*) FILTER (WHERE decyzja_analityka = 'zatwierdz') AS zatwierdzone_przez_analityka,
       count(DISTINCT lokalny::DATE) AS dni,
       round(count(*) FILTER (WHERE przegladniete) / count(DISTINCT lokalny::DATE), 1) AS przejrzane_na_dzien
FROM zbior
GROUP BY ROLLUP (typ_zdarzenia)
ORDER BY typ_zdarzenia = 'razem', typ_zdarzenia
""",
    "4_naduzycia": """
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS naduzycia,
       count(reguly_trafione) AS trafione_przez_regule,
       count(*) FILTER (WHERE wynik = 'zablokowane') AS zablokowane,
       count(*) FILTER (WHERE wynik = 'zlapane_przez_analitykow') AS zlapane_przez_analitykow,
       count(*) FILTER (WHERE wynik LIKE 'przeszlo%') AS przeszly,
       count(*) FILTER (WHERE wynik = 'przeszlo_bez_reguly') AS przeszly_bez_reguly,
       count(*) FILTER (WHERE wynik = 'przeszlo_nieprzejrzane') AS przeszly_nieprzejrzane,
       count(*) FILTER (WHERE wynik = 'przeszlo_zatwierdzone') AS przeszly_zatwierdzone,
       round(100 * count(*) FILTER (WHERE wynik IN ('zablokowane', 'zlapane_przez_analitykow')) / count(*), 1)
           AS zatrzymane_pct
FROM zbior
WHERE typ_naduzycia IS NOT NULL
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
""",
    "5_kwoty": """
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       round(sum(kwota_straty_pln), 2) AS kwota_naduzyc,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE reguly_trafione IS NOT NULL), 0), 2) AS trafione_przez_regule,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'zablokowane'), 0), 2) AS zablokowane,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'zlapane_przez_analitykow'), 0), 2)
           AS zlapane_przez_analitykow,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik LIKE 'przeszlo%'), 0), 2) AS przeszly,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_bez_reguly'), 0), 2) AS przeszly_bez_reguly,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_nieprzejrzane'), 0), 2)
           AS przeszly_nieprzejrzane,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_zatwierdzone'), 0), 2)
           AS przeszly_zatwierdzone,
       round(100 * coalesce(sum(kwota_straty_pln)
                            FILTER (WHERE wynik IN ('zablokowane', 'zlapane_przez_analitykow')), 0)
             / sum(kwota_straty_pln), 1) AS zatrzymane_pct
FROM zbior
WHERE typ_naduzycia IS NOT NULL
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
""",
    "6_precyzja": """
, grupy AS (
    SELECT 1 AS kolejnosc, 'wszystkie zdarzenia (stopa nadużyć)' AS grupa, * FROM zbior
    UNION ALL
    SELECT 2, 'alerty: trafiła dowolna reguła', * FROM zbior WHERE reguly_trafione IS NOT NULL
    UNION ALL
    SELECT 3, 'blokady', * FROM zbior WHERE decyzja_regul = 'blokada'
    UNION ALL
    SELECT 4, 'kolejka', * FROM zbior WHERE decyzja_regul = 'kolejka'
    UNION ALL
    SELECT 5, 'kolejka: przejrzane', * FROM zbior WHERE przegladniete
    UNION ALL
    SELECT 6, 'kolejka: odrzucone przez analityka', * FROM zbior WHERE decyzja_analityka = 'odrzuc'
    UNION ALL
    SELECT 7, 'kolejka: zatwierdzone przez analityka', * FROM zbior WHERE decyzja_analityka = 'zatwierdz'
    UNION ALL
    SELECT 8, 'kolejka: nieprzejrzane, przepuszczone po 24 h', * FROM zbior
    WHERE decyzja_regul = 'kolejka' AND NOT przegladniete
    UNION ALL
    SELECT 9, 'bez alertu (przepuszczone przez reguły)', * FROM zbior WHERE decyzja_regul = 'przepusc'
)
SELECT grupa,
       count(*) AS zdarzenia,
       count(typ_naduzycia) AS z_etykieta,
       round(100 * count(typ_naduzycia) / count(*), 3) AS precyzja_pct,
       count(*) FILTER (WHERE typ_naduzycia IS NOT NULL OR decyzja_analityka = 'odrzuc') AS z_etykieta_lub_odrzuc,
       round(100 * count(*) FILTER (WHERE typ_naduzycia IS NOT NULL OR decyzja_analityka = 'odrzuc') / count(*), 3)
           AS precyzja_z_odrzuc_pct
FROM grupy
GROUP BY kolejnosc, grupa
ORDER BY kolejnosc
""",
    "7_reguly": """
, stopa AS (
    SELECT typ_zdarzenia, avg((typ_naduzycia IS NOT NULL)::INT) AS stopa FROM zbior GROUP BY 1
),
trafienia AS (
    SELECT k.kod, z.* FROM kody k JOIN zbior z USING (id_zdarzenia)
),
caly_okres AS (
    SELECT kod, count(*) AS trafienia_2024_2026
    FROM (SELECT unnest(string_split(reguly_trafione, ';')) AS kod FROM ryzyko_zdarzenia
          WHERE reguly_trafione IS NOT NULL)
    GROUP BY 1
)
SELECT g.kod, g.akcja, g.opis,
       count(t.id_zdarzenia) AS trafienia,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'zamowienie') AS trafienia_zamowienia,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'zwrot') AS trafienia_zwroty,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'punkty') AS trafienia_punkty,
       count(t.id_zdarzenia) FILTER (WHERE t.przegladniete) AS przejrzane,
       count(t.id_zdarzenia) FILTER (WHERE t.decyzja_analityka = 'odrzuc') AS odrzucone,
       count(t.typ_naduzycia) AS z_etykieta,
       round(100 * count(t.typ_naduzycia) / nullif(count(t.id_zdarzenia), 0), 3) AS precyzja_pct,
       round(coalesce(sum(s.stopa), 0), 2) AS oczekiwane_z_etykieta_losowo,
       round(coalesce(sum(t.kwota_straty_pln), 0), 2) AS kwota_z_etykieta,
       coalesce(c.trafienia_2024_2026, 0) AS trafienia_2024_2026
FROM ryzyko_reguly g
LEFT JOIN trafienia t ON t.kod = g.kod
LEFT JOIN stopa s ON s.typ_zdarzenia = t.typ_zdarzenia
LEFT JOIN caly_okres c ON c.kod = g.kod
GROUP BY g.kod, g.akcja, g.opis, c.trafienia_2024_2026
ORDER BY g.kod
""",
    "7b_stopa_typow": """
SELECT typ_zdarzenia, count(*) AS zdarzenia, count(typ_naduzycia) AS z_etykieta,
       avg((typ_naduzycia IS NOT NULL)::INT) AS stopa
FROM zbior
GROUP BY 1
ORDER BY 1
""",
    "8_statusy": """
SELECT CASE WHEN z.decyzja_regul = 'blokada' THEN 'zablokowane przez reguły' ELSE 'odrzucone przez analityka' END
           AS decyzja,
       zam.status_zamowienia,
       count(*) AS zamowienia,
       count(z.typ_naduzycia) AS z_etykieta,
       round(coalesce(sum(z.kwota_straty_pln), 0), 2) AS kwota_z_etykieta
FROM zbior z
JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
WHERE z.typ_zdarzenia = 'zamowienie' AND (z.decyzja_regul = 'blokada' OR z.decyzja_analityka = 'odrzuc')
GROUP BY ALL
ORDER BY decyzja DESC, zam.status_zamowienia
""",
}

ZAPYTANIA_CALOSC: dict[str, str] = {
    "5b_kwota_etykiety": """
SELECT coalesce(r.typ_zdarzenia, 'razem') AS typ_zdarzenia,
       count(*) AS etykiety,
       count(*) FILTER (WHERE abs(e.kwota_straty_pln - r.kwota_pln) < 0.005) AS rowne_kwocie_zdarzenia,
       round(max(abs(e.kwota_straty_pln - r.kwota_pln)), 2) AS najwieksza_roznica_pln
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
GROUP BY ROLLUP (r.typ_zdarzenia)
ORDER BY typ_zdarzenia = 'razem', typ_zdarzenia
""",
    "9_kwartaly": f"""
WITH z AS (
    SELECT strftime({LOKALNY}, '%Y') || '-Q' || quarter({LOKALNY}) AS kwartal,
           r.reguly_trafione IS NOT NULL AS alert, r.decyzja_regul, r.decyzja_analityka, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE {LOKALNY} < TIMESTAMP '{DO} 00:00:00'
)
SELECT kwartal,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE alert) AS alerty,
       count(typ_naduzycia) FILTER (WHERE alert) AS alerty_z_etykieta,
       round(100 * count(typ_naduzycia) FILTER (WHERE alert) / count(*) FILTER (WHERE alert), 3)
           AS precyzja_alertow_pct,
       count(typ_naduzycia) AS naduzycia,
       round(100 * count(typ_naduzycia) / count(*), 3) AS stopa_naduzyc_pct,
       count(typ_naduzycia) FILTER (WHERE decyzja_regul = 'blokada' OR decyzja_analityka = 'odrzuc') AS zatrzymane,
       round(100 * count(typ_naduzycia) FILTER (WHERE decyzja_regul = 'blokada' OR decyzja_analityka = 'odrzuc')
             / count(typ_naduzycia), 1) AS zatrzymane_pct
FROM z
GROUP BY 1
ORDER BY 1
""",
    "10_kompletnosc": f"""
WITH opoznienia AS (
    SELECT {LOKALNY} AS lokalny, datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e
    JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT 'zdarzenia 2024-01-01 – 2025-03-31' AS zdarzenia_z_okresu,
       count(*) AS etykiety,
       count(*) FILTER (WHERE dni > 183) AS etykiety_po_183_dniach,
       max(dni) AS najdluzsze_opoznienie_dni,
       NULL::BIGINT AS najkrotsza_obserwacja_dni
FROM opoznienia
WHERE lokalny >= TIMESTAMP '2024-01-01' AND lokalny < TIMESTAMP '2025-04-01'
UNION ALL
SELECT 'zdarzenia Q1 2026', count(*), count(*) FILTER (WHERE dni > 183), max(dni),
       (SELECT datediff('day', max({LOKALNY})::DATE, DATE '{EKSPORT}') FROM ryzyko_zdarzenia r
        WHERE {LOKALNY} >= TIMESTAMP '{OD} 00:00:00' AND {LOKALNY} < TIMESTAMP '{DO} 00:00:00')
FROM opoznienia
WHERE lokalny >= TIMESTAMP '{OD} 00:00:00' AND lokalny < TIMESTAMP '{DO} 00:00:00'
""",
}

# Alerty, w których trafiły wyłącznie reguły nie lepsze niż losowe (lista z R5 wstawiana w miejsce {lista}).
ZAPYTANIE_SLABE = """
, tylko_slabe AS (
    SELECT id_zdarzenia FROM kody GROUP BY 1 HAVING bool_and(kod IN ({lista}))
)
SELECT (SELECT count(*) FROM zbior WHERE reguly_trafione IS NOT NULL) AS alerty_wszystkie,
       (SELECT count(*) FROM zbior WHERE decyzja_regul = 'kolejka') AS kolejka_wszystka,
       count(*) AS alerty_tylko_ze_slabych_regul,
       count(*) FILTER (WHERE z.decyzja_regul = 'blokada') AS blokady,
       count(*) FILTER (WHERE z.decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE z.przegladniete) AS przejrzane,
       count(z.typ_naduzycia) AS z_etykieta,
       count(z.typ_naduzycia) FILTER (WHERE z.wynik IN ('zablokowane', 'zlapane_przez_analitykow'))
           AS z_etykieta_zatrzymane,
       round(coalesce(sum(z.kwota_straty_pln), 0), 2) AS kwota_z_etykieta
FROM zbior z
JOIN tylko_slabe USING (id_zdarzenia)
"""

ZAPYTANIE_LOSOWANIA = """
SELECT typ_zdarzenia, reguly_trafione IS NOT NULL AS alert, typ_naduzycia IS NOT NULL AS z_etykieta
FROM zbior
ORDER BY id_zdarzenia
"""


def zapytania(decyzje: str = DECYZJE_RULES22) -> dict[str, str]:
    """Pełne zapytania w kolejności tabel raportu (do wykonania i do sekcji „SQL i kod”)."""
    pelne = {nazwa: zbior_sql(decyzje) + "\n" + sql.strip() for nazwa, sql in ZAPYTANIA_ZBIORU.items()}
    pelne.update({nazwa: sql.strip() for nazwa, sql in ZAPYTANIA_CALOSC.items()})
    return dict(sorted(pelne.items(), key=lambda kv: (int(kv[0].split("_")[0].rstrip("ab")), kv[0])))


def losowa_linia_bazowa(con, decyzje: str = DECYZJE_RULES22) -> dict:
    """R4: precyzja tylu samo losowych zdarzeń każdego typu, ile było alertów tego typu."""
    df = con.execute(zbior_sql(decyzje) + "\n" + ZAPYTANIE_LOSOWANIA).df()
    rng = np.random.default_rng(ZIARNO)
    alerty = int(df["alert"].sum())
    trafione = np.zeros(LOSOWANIA, dtype=int)
    for _, grupa in df.groupby("typ_zdarzenia", sort=True):
        etykiety = grupa["z_etykieta"].to_numpy()
        n = int(grupa["alert"].sum())
        for i in range(LOSOWANIA):
            trafione[i] += int(etykiety[rng.choice(len(etykiety), size=n, replace=False)].sum())
    precyzje = 100 * trafione / alerty
    precyzja = 100 * int((df["alert"] & df["z_etykieta"]).sum()) / alerty
    p975 = float(np.percentile(precyzje, 97.5))
    return {
        "alerty": alerty,
        "precyzja_alertow_pct": round(precyzja, 3),
        "losowo_srednia_pct": round(float(precyzje.mean()), 3),
        "losowo_p975_pct": round(p975, 3),
        "losowo_max_pct": round(float(precyzje.max()), 3),
        "obalil": bool(precyzja <= p975),
    }


def test_regul(reguly: pd.DataFrame, stopy: pd.DataFrame) -> pd.DataFrame:
    """R5: P(co najmniej tyle trafień z etykietą) przy losowym wyborze zdarzeń tych samych typów."""
    stopa = dict(zip(stopy["typ_zdarzenia"], stopy["stopa"]))
    z_trafieniami = reguly[reguly["trafienia"] > 0]
    prog = 0.05 / len(z_trafieniami)
    wiersze = []
    for _, r in reguly.iterrows():
        if r["trafienia"] == 0:
            wiersze.append({"kod": r["kod"], "p_losowo": None, "prog": prog, "werdykt": "brak trafień"})
            continue
        rozklad = np.array([1.0])
        for typ, kolumna in (
            ("zamowienie", "trafienia_zamowienia"),
            ("zwrot", "trafienia_zwroty"),
            ("punkty", "trafienia_punkty"),
        ):
            n = int(r[kolumna])
            if n:
                rozklad = np.convolve(rozklad, binom.pmf(np.arange(n + 1), n, stopa[typ]))
        p = float(rozklad[int(r["z_etykieta"]) :].sum())
        wiersze.append({"kod": r["kod"], "p_losowo": p, "prog": prog, "werdykt": _werdykt(p >= prog)})
    return pd.DataFrame(wiersze)


def zapytanie_slabe(kody: list[str], decyzje: str = DECYZJE_RULES22) -> str:
    lista = ", ".join(f"'{k}'" for k in kody)
    return zbior_sql(decyzje) + "\n" + ZAPYTANIE_SLABE.strip().replace("{lista}", lista)


def sprawdziany(wyniki: dict[str, pd.DataFrame], losowo: dict, reguly_test: pd.DataFrame) -> dict[str, dict]:
    odtw = wyniki["2_odtworzenie"]
    kompl = wyniki["10_kompletnosc"].set_index("zdarzenia_z_okresu").loc["zdarzenia 2024-01-01 – 2025-03-31"]
    kw = wyniki["9_kwartaly"].set_index("kwartal")
    poprzednie = kw.loc[["2025-Q1", "2025-Q2", "2025-Q3", "2025-Q4"], "precyzja_alertow_pct"]
    q1 = float(kw.loc["2026-Q1", "precyzja_alertow_pct"])
    statusy = wyniki["8_statusy"]
    przeszly = statusy["status_zamowienia"].isin(["zrealizowane", "zwrot", "chargeback"])
    r7 = {}
    for decyzja, grupa in statusy.groupby("decyzja"):
        wszystkie = int(grupa["zamowienia"].sum())
        dalej = int(grupa.loc[przeszly[grupa.index], "zamowienia"].sum())
        r7[decyzja] = {
            "zamowienia": wszystkie,
            "zrealizowane_zwrot_chargeback": dalej,
            "pct": round(100 * dalej / wszystkie, 1),
        }
    wynik = {
        "R1": {
            "niezgodne_decyzje": int(
                odtw.loc[odtw["decyzja_zapisana"] != odtw["decyzja_odtworzona"], "zdarzenia"].sum()
            ),
            "nieznane_kody": int(odtw["nieznane_kody"].sum()),
        },
        "R2": {
            "przejrzane_poza_kolejka": int(odtw.loc[odtw["decyzja_zapisana"] != "kolejka", "przejrzane"].sum()),
            "niezgodne_przejrzane_decyzja": int(odtw["niezgodne_przejrzane_decyzja"].sum()),
        },
        "R3": {
            "etykiety": int(kompl["etykiety"]),
            "po_183_dniach": int(kompl["etykiety_po_183_dniach"]),
            "najdluzsze_opoznienie_dni": int(kompl["najdluzsze_opoznienie_dni"]),
        },
        "R4": losowo,
        "R5": {
            "prog_p": float(reguly_test["prog"].iloc[0]),
            "nie_lepsze_niz_losowe": reguly_test.loc[reguly_test["werdykt"] == "obalił", "kod"].tolist(),
            "bez_trafien": reguly_test.loc[reguly_test["werdykt"] == "brak trafień", "kod"].tolist(),
        },
        "R6": {
            "precyzja_q1_2026_pct": q1,
            "poprzednie_min_pct": float(poprzednie.min()),
            "poprzednie_max_pct": float(poprzednie.max()),
        },
        "R7": r7,
    }
    wynik["R1"]["obalil"] = wynik["R1"]["niezgodne_decyzje"] > 0 or wynik["R1"]["nieznane_kody"] > 0
    wynik["R2"]["obalil"] = (
        wynik["R2"]["przejrzane_poza_kolejka"] > 0 or wynik["R2"]["niezgodne_przejrzane_decyzja"] > 0
    )
    wynik["R3"]["obalil"] = wynik["R3"]["po_183_dniach"] >= 0.01 * wynik["R3"]["etykiety"]
    wynik["R5"]["obalil"] = len(wynik["R5"]["nie_lepsze_niz_losowe"]) > 0
    wynik["R6"]["obalil"] = not (wynik["R6"]["poprzednie_min_pct"] <= q1 <= wynik["R6"]["poprzednie_max_pct"])
    for decyzja, s in r7.items():
        s["obalil"] = s["pct"] > 1
        s["werdykt"] = _werdykt(s["obalil"])
    for klucz in ("R1", "R2", "R3", "R4", "R5", "R6"):
        wynik[klucz]["werdykt"] = _werdykt(bool(wynik[klucz]["obalil"]))
    return wynik


def punkt_odniesienia(wyniki: dict[str, pd.DataFrame], losowo: dict) -> dict:
    """Miary, z którymi porównujemy każdą kolejną wersję (wiersz `razem` tabel 3-5 i precyzja z tabeli 6)."""
    dzial = wyniki["3_dzialanie_regul"].set_index("typ_zdarzenia").loc["razem"]
    nad = wyniki["4_naduzycia"].set_index("typ_naduzycia").loc["razem"]
    kw = wyniki["5_kwoty"].set_index("typ_naduzycia").loc["razem"]
    return {
        "zbior_oceny": f"ryzyko_zdarzenia, czas lokalny [{OD}, {DO}), etykiety ryzyko_etykiety na {EKSPORT}",
        "zdarzenia": int(dzial["zdarzenia"]),
        "alerty": int(dzial["alerty"]),
        "blokady": int(dzial["blokady"]),
        "kolejka": int(dzial["kolejka"]),
        "przejrzane": int(dzial["przejrzane"]),
        "precyzja_alertow_pct": losowo["precyzja_alertow_pct"],
        "naduzycia": int(nad["naduzycia"]),
        "zatrzymane": int(nad["zablokowane"] + nad["zlapane_przez_analitykow"]),
        "zatrzymane_pct": float(nad["zatrzymane_pct"]),
        "kwota_naduzyc_pln": float(kw["kwota_naduzyc"]),
        "kwota_przeszla_pln": float(kw["przeszly"]),
    }


def main() -> None:
    con = polacz()
    zap = zapytania()
    wyniki = {nazwa: con.execute(sql).df() for nazwa, sql in zap.items()}
    losowo = losowa_linia_bazowa(con)
    reguly_test = test_regul(wyniki["7_reguly"], wyniki["7b_stopa_typow"])
    werdykty = sprawdziany(wyniki, losowo, reguly_test)
    slabe = con.execute(zapytanie_slabe(werdykty["R5"]["nie_lepsze_niz_losowe"])).df()
    zapis = {
        "punkt_odniesienia": punkt_odniesienia(wyniki, losowo),
        "sprawdziany": werdykty,
        "7_test_regul": _na_json(reguly_test),
        "7c_tylko_slabe_reguly": _na_json(slabe),
        **{nazwa: _na_json(df) for nazwa, df in wyniki.items()},
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for nazwa, df in wyniki.items():
        print(f"\n### {nazwa}\n")
        print(tabela_md(df))
    print("\n### 7_test_regul\n")
    print(tabela_md(reguly_test))
    print("\n### 7c_tylko_slabe_reguly\n")
    print(tabela_md(slabe))
    print("\n### punkt_odniesienia\n")
    print(json.dumps(zapis["punkt_odniesienia"], ensure_ascii=False, indent=1))
    print("\n### sprawdziany\n")
    for nazwa, s in werdykty.items():
        print(f"- {nazwa}: {s}")
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}")


if __name__ == "__main__":
    main()
