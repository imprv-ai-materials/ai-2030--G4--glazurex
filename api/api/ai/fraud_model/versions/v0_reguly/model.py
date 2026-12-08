"""Nadużycia v0: reguły RULES-22 w takiej postaci, w jakiej działały (decyzje zapisane w `ryzyko_zdarzenia`).

Wersja niczego nie uczy. Każdemu zdarzeniu z okresu daje priorytet z decyzji reguł, a ocena w
`evals/porownanie.py` wybiera według niego 100 zdarzeń dziennie:

- 2: blokada (`decyzja_regul = 'blokada'`),
- 1: kolejka (`decyzja_regul = 'kolejka'`),
- 0: przepuszczenie (żadna reguła nie trafiła).

Reguły nie porządkują zdarzeń wewnątrz jednej decyzji, więc kolejność w obrębie priorytetu jest przypadkowa; ocena
liczy wtedy wartość oczekiwaną. Kontrakt `base.py` ustalimy z pierwszym modelem; ta wersja zwraca to, czego
potrzebuje ocena: `id_zdarzenia`, `priorytet` (wyżej = bardziej podejrzane) i `blokada`.
"""

import pandas as pd

# Czas lokalny zdarzenia; `data_czas_utc` jest w UTC (CLAUDE.md, „Pułapki w danych: Czas”).
LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"

NAZWA = "Nadużycia v0"
OPIS = "Reguły RULES-22 z 2022-03-14 (14 reguł), decyzje zapisane w danych; priorytet: blokada > kolejka > przepuść."


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """Priorytet i blokada dla każdego zdarzenia z czasem lokalnym w [od, do)."""
    return con.execute(
        f"""
        SELECT r.id_zdarzenia,
               CASE r.decyzja_regul WHEN 'blokada' THEN 2 WHEN 'kolejka' THEN 1 ELSE 0 END AS priorytet,
               r.decyzja_regul = 'blokada' AS blokada
        FROM ryzyko_zdarzenia r
        WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
        ORDER BY r.id_zdarzenia
        """,
        {"od": od, "do": do},
    ).df()
