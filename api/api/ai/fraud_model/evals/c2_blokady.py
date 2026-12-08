"""C2: uczciwe blokady RULES-22 w Q1 2026 i bilans reguł przy koszcie blokady K (raport `docs/c2_reguly.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_blokady

Zbiór i pojęcia jak w `c2_reguly.py` (zdarzenia z czasem lokalnym 2026-01-01 – 2026-03-31, etykiety na 2026-09-30).
„Uczciwa blokada” to zdarzenie z `decyzja_regul = 'blokada'` bez wiersza w `ryzyko_etykiety`. Koszt jednej uczciwej
blokady K bierzemy z `contexts_boundaries/ryzyko_bc/zalozenia.yaml` (`koszty.koszt_uczciwej_blokady_pln`, podała
Joanna Pietrzak). Bilans reguły blokującej = wartość nadużyć, w które trafiła (`kwota_straty_pln`) − uczciwe blokady,
w których trafiła, × K. Reguły z akcją `kolejka` nie blokują, więc K ich nie dotyczy; ich koszt to czas analityków,
którego wartości nie mamy.

Sprawdziany B1-B7 (hipoteza, sprawdzian, próg obalenia; litera B odróżnia je od kodów reguł R01-R14 i od
sprawdzianów R1-R7 w `c2_reguly.py`). Progi B1, B2 i B7 zapisałem przed uruchomieniem zapytań. Znaki bilansów
w Q1 2026 dało się wyliczyć wcześniej z tabeli 7 raportu, więc progi B3-B6 ustaliłem, znając kierunek wyniku dla
Q1 2026 (nie znając kwartałów 2025, losowań ani wariantów).

- B1. Uczciwe blokady przypadają na piątek 18:00-24:00 częściej niż zamówienia. Sprawdzian: udział tego okna wśród
  uczciwych blokad wobec udziału wśród wszystkich zamówień Q1 2026, test dwumianowy jednostronny. Próg: udział
  w blokadach nie większy niż w zamówieniach albo p ≥ 0,05.
- B2. Uzasadnienie R03 z 2022 roku nadal jest prawdziwe: nadużycia przy zamówieniach przypadają na piątek i sobotę
  18:00-24:00 częściej niż zamówienia. Sprawdzian: udział okna wśród zamówień z etykietą wobec udziału wśród wszystkich
  zamówień, w Q1 2026 i w 2024-01 – 2025-12 (etykiety kompletne), test dwumianowy jednostronny. Próg: w którymkolwiek
  okresie udział nie większy albo p ≥ 0,05.
- B3. Znak bilansu każdej reguły blokującej w Q1 2026 jest pewny. Sprawdzian: 1 000 losowań ze zwracaniem trafień
  reguły (ziarno 0), bilans każdego losowania. Próg: mniej niż 97,5% losowań z tym samym znakiem co bilans.
- B4. Znak bilansu powtarza się w czasie. Sprawdzian: bilans reguły w każdym kwartale 2025 (etykiety kompletne).
  Próg: choć jeden kwartał 2025 z innym znakiem niż Q1 2026.
- B5. Znak nie zależy od podziału winy między reguły. Sprawdzian: bilans marginalny, tylko z blokad, w których ta
  reguła była jedyną regułą blokującą. Próg: inny znak niż bilans pełny.
- B6. Znak nie zależy od tego, czy blokada naprawdę zatrzymała nadużycie (R7 w raporcie). Sprawdzian: bilans
  ostrożny, w którym liczy się tylko wartość nadużyć z zamówieniem `anulowane`. Próg: inny znak niż bilans pełny.
- B7. Rekomendowana zmiana reguł blokujących opłaca się także w najgorszym przypadku. Sprawdzian: (uczciwe blokady,
  których po zmianie nie ma) × K − wartość nadużyć, które po zmianie nie są blokowane, przy założeniu, że analitycy
  nie złapią żadnego z nich; drugi wariant liczy K tylko dla uczciwych blokad z zamówieniem `anulowane`. Próg:
  wynik nie większy niż 0 zł w którymkolwiek wariancie.

Reguła rekomendacji (zapisana przed uruchomieniem):
- reguła blokująca z bilansem dodatnim i nieobalonymi B3-B6: zostawić blokadę;
- reguła blokująca z bilansem ujemnym i nieobalonymi B3-B4: jeśli jej precyzja w Q1 2026 jest wyższa niż precyzja
  kolejki (zdarzenia w kolejce z etykietą / kolejka) i R5 nie obalił „lepsza niż losowa”, zmienić akcję na kolejkę;
  w przeciwnym razie wyłączyć;
- reguła blokująca z obalonym B3 albo B4: bez rekomendacji, wynik niepewny;
- reguła kolejkowa: K jej nie dotyczy, rekomendacja czeka na koszt przeglądu (pytanie W4); jeśli R5 obalił, to
  kandydatka do wyłączenia; jeśli nie trafiła ani razu, do wyjaśnienia (pytanie W2).
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import binomtest

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.fraud_model.evals.c2_dane import _na_json, _werdykt, tabela_md
from api.ai.fraud_model.evals.c2_reguly import LOKALNY, test_regul, zapytania, zbior_sql

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_blokady.json"
SCIEZKA_ZALOZEN = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "ryzyko_bc" / "zalozenia.yaml"
ZIARNO, LOSOWANIA = 0, 1_000
DNI = (
    "CASE dzien WHEN 1 THEN 'poniedziałek' WHEN 2 THEN 'wtorek' WHEN 3 THEN 'środa' WHEN 4 THEN 'czwartek' "
    "WHEN 5 THEN 'piątek' WHEN 6 THEN 'sobota' ELSE 'niedziela' END"
)


def wczytaj_k(sciezka: Path = SCIEZKA_ZALOZEN) -> dict:
    """Koszt uczciwej blokady z zalozenia.yaml: {wartosc, opis, podal, data, uwagi}."""
    k = (yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}).get("koszty", {}).get("koszt_uczciwej_blokady_pln")
    if not k or k.get("wartosc") is None:
        raise ValueError(f"Brak koszty.koszt_uczciwej_blokady_pln w {sciezka}: zapytaj Joannę Pietrzak.")
    return k


# Zapytania po wspólnym początku `zbior_sql` z c2_reguly.py; $k to koszt uczciwej blokady.
ZAPYTANIA_ZBIORU: dict[str, str] = {
    "11_podsumowanie": """
, blokady AS (
    SELECT z.*, zam.status_zamowienia
    FROM zbior z
    JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
    WHERE z.decyzja_regul = 'blokada'
),
blokujace AS (
    SELECT k.id_zdarzenia, count(*) AS reguly_blokujace
    FROM kody k JOIN ryzyko_reguly g ON g.kod = k.kod
    WHERE g.akcja = 'blokada'
    GROUP BY 1
)
SELECT (SELECT count(*) FROM zbior WHERE decyzja_regul = 'blokada') AS blokady_w_zbiorze,
       count(*) AS blokady_zamowien,
       count(typ_naduzycia) AS blokady_z_etykieta,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) AS uczciwe_blokady,
       round(100 * count(*) FILTER (WHERE typ_naduzycia IS NULL) / count(*), 1) AS uczciwe_pct,
       count(*) FILTER (WHERE typ_naduzycia IS NULL AND b.reguly_blokujace > 1)
           AS uczciwe_z_kilkoma_regulami_blokujacymi,
       round(avg(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_srednia_pln,
       round(median(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_mediana_pln,
       round(sum(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_suma_pln,
       round(avg(kwota_pln) FILTER (WHERE typ_naduzycia IS NOT NULL), 2) AS zablokowane_naduzycia_srednia_pln,
       (SELECT round(avg(kwota_pln), 2) FROM zbior WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_srednia_pln,
       (SELECT round(median(kwota_pln), 2) FROM zbior WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_mediana_pln,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) * $k AS koszt_uczciwych_blokad_pln,
       round(coalesce(sum(kwota_straty_pln), 0), 2) AS wartosc_zablokowanych_naduzyc_pln,
       round(coalesce(sum(kwota_straty_pln), 0) - count(*) FILTER (WHERE typ_naduzycia IS NULL) * $k, 2)
           AS bilans_wszystkich_blokad_pln
FROM blokady
JOIN blokujace b USING (id_zdarzenia)
""",
    "11b_status_uczciwych": """
SELECT zam.status_zamowienia,
       count(*) AS uczciwe_blokady,
       round(100 * count(*) / sum(count(*)) OVER (), 1) AS uczciwe_blokady_pct,
       round(avg(z.kwota_pln), 2) AS srednia_pln
FROM zbior z
JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
GROUP BY 1
ORDER BY 2 DESC
""",
    "12_dzien_tygodnia": f"""
, zam AS (
    SELECT *, isodow(lokalny) AS dzien FROM zbior WHERE typ_zdarzenia = 'zamowienie'
),
liczby AS (
    SELECT dzien,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) AS zamowienia,
           count(typ_naduzycia) AS naduzycia_zamowien
    FROM zam
    GROUP BY 1
)
SELECT dzien, {DNI} AS dzien_tygodnia,
       uczciwe_blokady,
       round(100 * uczciwe_blokady / sum(uczciwe_blokady) OVER (), 1) AS uczciwe_blokady_pct,
       zamowienia,
       round(100 * zamowienia / sum(zamowienia) OVER (), 1) AS zamowienia_pct,
       round((uczciwe_blokady / sum(uczciwe_blokady) OVER ()) / (zamowienia / sum(zamowienia) OVER ()), 2)
           AS blokady_wobec_zamowien,
       naduzycia_zamowien,
       round(100 * naduzycia_zamowien / sum(naduzycia_zamowien) OVER (), 1) AS naduzycia_zamowien_pct
FROM liczby
ORDER BY dzien
""",
    "13_godzina": """
, liczby AS (
    SELECT hour(lokalny) AS godzina,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL
                              AND isodow(lokalny) = 5) AS uczciwe_blokady_piatek,
           count(*) AS zamowienia,
           count(typ_naduzycia) AS naduzycia_zamowien
    FROM zbior
    WHERE typ_zdarzenia = 'zamowienie'
    GROUP BY 1
)
SELECT godzina,
       uczciwe_blokady,
       round(100 * uczciwe_blokady / sum(uczciwe_blokady) OVER (), 1) AS uczciwe_blokady_pct,
       uczciwe_blokady_piatek,
       zamowienia,
       round(100 * zamowienia / sum(zamowienia) OVER (), 1) AS zamowienia_pct,
       round((uczciwe_blokady / sum(uczciwe_blokady) OVER ()) / (zamowienia / sum(zamowienia) OVER ()), 2)
           AS blokady_wobec_zamowien,
       naduzycia_zamowien
FROM liczby
ORDER BY godzina
""",
    "14_okna": """
, zam AS (
    SELECT z.*, isodow(z.lokalny) AS dzien, hour(z.lokalny) AS godzina,
           list_contains(string_split(coalesce(z.reguly_trafione, ''), ';'), 'R03') AS r03
    FROM zbior z
    WHERE z.typ_zdarzenia = 'zamowienie'
),
okna(kolejnosc, okno, dni) AS (
    VALUES (1, 'piątek 18:00-24:00', [5]), (2, 'sobota 18:00-24:00', [6]),
           (3, 'piątek lub sobota 18:00-24:00 (okno R03)', [5, 6])
),
liczby AS (
    SELECT o.kolejnosc, o.okno,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
                              AND list_contains(o.dni, z.dzien) AND z.godzina >= 18) AS uczciwe_blokady_w_oknie,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
                              AND list_contains(o.dni, z.dzien) AND z.godzina >= 18 AND z.r03) AS uczciwe_w_oknie_z_r03,
           count(*) FILTER (WHERE list_contains(o.dni, z.dzien) AND z.godzina >= 18) AS zamowienia_w_oknie,
           count(*) AS zamowienia,
           count(z.typ_naduzycia) FILTER (WHERE list_contains(o.dni, z.dzien) AND z.godzina >= 18)
               AS naduzycia_w_oknie,
           count(z.typ_naduzycia) AS naduzycia_zamowien
    FROM okna o
    CROSS JOIN zam z
    GROUP BY o.kolejnosc, o.okno
)
SELECT okno, uczciwe_blokady_w_oknie, uczciwe_blokady,
       round(100 * uczciwe_blokady_w_oknie / uczciwe_blokady, 2) AS uczciwe_blokady_w_oknie_pct,
       uczciwe_w_oknie_z_r03, zamowienia_w_oknie, zamowienia,
       round(100 * zamowienia_w_oknie / zamowienia, 2) AS zamowienia_w_oknie_pct,
       naduzycia_w_oknie, naduzycia_zamowien,
       round(100 * naduzycia_w_oknie / naduzycia_zamowien, 2) AS naduzycia_w_oknie_pct
FROM liczby
ORDER BY kolejnosc
""",
    "15_udzial_regul": """
, blok AS (
    SELECT * FROM zbior WHERE decyzja_regul = 'blokada'
),
k AS (
    SELECT kd.id_zdarzenia, kd.kod, g.akcja
    FROM kody kd JOIN ryzyko_reguly g ON g.kod = kd.kod
    WHERE kd.id_zdarzenia IN (SELECT id_zdarzenia FROM blok)
),
blokujace AS (
    SELECT id_zdarzenia, count(*) FILTER (WHERE akcja = 'blokada') AS reguly_blokujace FROM k GROUP BY 1
),
wszystkie AS (
    SELECT count(*) FILTER (WHERE typ_naduzycia IS NULL) AS uczciwe FROM blok
)
SELECT k.kod, any_value(k.akcja) AS akcja,
       count(*) FILTER (WHERE b.typ_naduzycia IS NULL) AS uczciwe_blokady_z_regula,
       round(100 * count(*) FILTER (WHERE b.typ_naduzycia IS NULL) / any_value(w.uczciwe), 1) AS uczciwe_blokady_pct,
       count(*) FILTER (WHERE b.typ_naduzycia IS NULL AND k.akcja = 'blokada' AND bl.reguly_blokujace = 1)
           AS uczciwe_tylko_przez_te_regule,
       round(100 * count(*) FILTER (WHERE b.typ_naduzycia IS NULL AND k.akcja = 'blokada' AND bl.reguly_blokujace = 1)
             / any_value(w.uczciwe), 1) AS uczciwe_tylko_przez_te_regule_pct,
       count(b.typ_naduzycia) AS zablokowane_naduzycia_z_regula
FROM k
JOIN blok b USING (id_zdarzenia)
JOIN blokujace bl USING (id_zdarzenia)
CROSS JOIN wszystkie w
GROUP BY k.kod
ORDER BY k.kod
""",
    "16_bilans": """
, blokujace AS (
    SELECT kd.id_zdarzenia, count(*) FILTER (WHERE g.akcja = 'blokada') AS reguly_blokujace
    FROM kody kd JOIN ryzyko_reguly g ON g.kod = kd.kod
    GROUP BY 1
),
trafienia AS (
    SELECT kd.kod, z.*, bl.reguly_blokujace, zam.status_zamowienia
    FROM kody kd
    JOIN zbior z USING (id_zdarzenia)
    JOIN blokujace bl USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON z.typ_zdarzenia = 'zamowienie' AND zam.id_zamowienia = z.id_zrodla
),
kolejka AS (
    SELECT round(100 * count(typ_naduzycia) / count(*), 3) AS precyzja_kolejki_pct
    FROM zbior WHERE decyzja_regul = 'kolejka'
),
agregaty AS (
    SELECT g.kod, g.akcja, g.wlasciciel,
           count(t.id_zdarzenia) AS trafienia,
           count(t.typ_naduzycia) AS trafione_naduzycia,
           coalesce(sum(t.kwota_straty_pln), 0) AS wartosc_naduzyc,
           count(t.id_zdarzenia) FILTER (WHERE t.typ_naduzycia IS NULL) AS bez_etykiety,
           count(t.typ_naduzycia) FILTER (WHERE t.reguly_blokujace = 1) AS naduzycia_tylko_ta_regula,
           coalesce(sum(t.kwota_straty_pln) FILTER (WHERE t.reguly_blokujace = 1), 0) AS wartosc_tylko_ta_regula,
           count(t.id_zdarzenia) FILTER (WHERE t.typ_naduzycia IS NULL AND t.reguly_blokujace = 1)
               AS bez_etykiety_tylko_ta_regula,
           coalesce(sum(t.kwota_straty_pln) FILTER (WHERE t.status_zamowienia = 'anulowane'), 0) AS wartosc_anulowanych
    FROM ryzyko_reguly g
    LEFT JOIN trafienia t ON t.kod = g.kod
    GROUP BY g.kod, g.akcja, g.wlasciciel
)
SELECT a.kod, a.akcja, a.wlasciciel, a.trafienia, a.trafione_naduzycia,
       round(a.wartosc_naduzyc, 2) AS wartosc_naduzyc_pln,
       round(100 * a.trafione_naduzycia / nullif(a.trafienia, 0), 3) AS precyzja_pct,
       q.precyzja_kolejki_pct,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety END AS uczciwe_blokady,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety * $k END AS koszt_uczciwych_blokad_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_naduzyc - a.bez_etykiety * $k, 2) END AS bilans_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_naduzyc / nullif(a.bez_etykiety, 0), 2) END AS k_na_zero_pln,
       CASE WHEN a.akcja = 'blokada' THEN a.naduzycia_tylko_ta_regula END AS naduzycia_tylko_ta_regula,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety_tylko_ta_regula END AS uczciwe_tylko_ta_regula,
       CASE WHEN a.akcja = 'blokada'
            THEN round(a.wartosc_tylko_ta_regula - a.bez_etykiety_tylko_ta_regula * $k, 2) END AS bilans_marginalny_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_anulowanych, 2) END AS wartosc_naduzyc_anulowanych_pln,
       CASE WHEN a.akcja = 'blokada'
            THEN round(a.wartosc_anulowanych - a.bez_etykiety * $k, 2) END AS bilans_ostrozny_pln,
       CASE WHEN a.akcja = 'kolejka' THEN a.bez_etykiety END AS alerty_bez_etykiety,
       -- Ile uczciwych blokad musiałoby być nieoznaczonymi nadużyciami o średniej wartości nadużyć tej reguły,
       -- żeby bilans wyszedł na zero (każde takie zdarzenie dodaje swoją wartość i odejmuje się od kosztu K).
       CASE WHEN a.akcja = 'blokada' AND a.trafione_naduzycia > 0 AND a.wartosc_naduzyc < a.bez_etykiety * $k
            THEN ceil((a.bez_etykiety * $k - a.wartosc_naduzyc) / (a.wartosc_naduzyc / a.trafione_naduzycia + $k))
       END AS ukryte_naduzycia_na_zero
FROM agregaty a
CROSS JOIN kolejka q
ORDER BY a.kod
""",
}

ZAPYTANIA_CALOSC: dict[str, str] = {
    "14b_uzasadnienie_r03": f"""
WITH z AS (
    SELECT {LOKALNY} AS lokalny, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE r.typ_zdarzenia = 'zamowienie'
),
okresy(kolejnosc, okres, poczatek, koniec) AS (
    VALUES (1, 'Q1 2026', TIMESTAMP '2026-01-01', TIMESTAMP '2026-04-01'),
           (2, '2024-01 – 2025-12', TIMESTAMP '2024-01-01', TIMESTAMP '2026-01-01')
)
SELECT o.okres,
       count(*) AS zamowienia,
       count(*) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) AS zamowienia_w_oknie,
       round(100 * count(*) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) / count(*), 2)
           AS zamowienia_w_oknie_pct,
       count(z.typ_naduzycia) AS naduzycia,
       count(z.typ_naduzycia) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) AS naduzycia_w_oknie,
       round(100 * count(z.typ_naduzycia) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18)
             / count(z.typ_naduzycia), 2) AS naduzycia_w_oknie_pct
FROM okresy o
JOIN z ON z.lokalny >= o.poczatek AND z.lokalny < o.koniec
GROUP BY o.kolejnosc, o.okres
ORDER BY o.kolejnosc
""",
    "17_kwartaly_bilans": f"""
WITH z AS (
    SELECT r.id_zdarzenia, strftime({LOKALNY}, '%Y') || '-Q' || quarter({LOKALNY}) AS kwartal,
           r.reguly_trafione, e.typ_naduzycia, e.kwota_straty_pln
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE r.decyzja_regul = 'blokada'
      AND {LOKALNY} >= TIMESTAMP '2025-01-01' AND {LOKALNY} < TIMESTAMP '2026-04-01'
),
k AS (
    SELECT kwartal, unnest(string_split(reguly_trafione, ';')) AS kod, typ_naduzycia, kwota_straty_pln FROM z
)
SELECT k.kod, k.kwartal,
       count(*) AS trafienia,
       count(k.typ_naduzycia) AS trafione_naduzycia,
       round(coalesce(sum(k.kwota_straty_pln), 0), 2) AS wartosc_naduzyc_pln,
       count(*) FILTER (WHERE k.typ_naduzycia IS NULL) AS uczciwe_blokady,
       round(coalesce(sum(k.kwota_straty_pln), 0) - count(*) FILTER (WHERE k.typ_naduzycia IS NULL) * $k, 2)
           AS bilans_pln
FROM k
JOIN ryzyko_reguly g ON g.kod = k.kod
WHERE g.akcja = 'blokada'
GROUP BY ALL
ORDER BY ALL
""",
}

# Skutek rekomendacji dla reguł blokujących (bez zmian w regułach kolejkowych). {akcje} to wiersze VALUES
# (kod, akcja po zmianie), wstawiane z tabeli 18; „wylaczona” znaczy, że reguła przestaje trafiać.
ZAPYTANIE_SCENARIUSZA = f"""
WITH zd AS (
    SELECT r.id_zdarzenia, r.reguly_trafione, r.decyzja_regul, e.typ_naduzycia, e.kwota_straty_pln,
           zam.status_zamowienia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON r.typ_zdarzenia = 'zamowienie' AND zam.id_zamowienia = r.id_zrodla
    WHERE {LOKALNY} >= TIMESTAMP '2026-01-01 00:00:00' AND {LOKALNY} < TIMESTAMP '2026-04-01 00:00:00'
),
nowe_akcje(kod, akcja) AS (VALUES {{akcje}}),
k AS (
    SELECT id_zdarzenia, unnest(string_split(reguly_trafione, ';')) AS kod FROM zd WHERE reguly_trafione IS NOT NULL
),
po AS (
    SELECT k.id_zdarzenia,
           CASE WHEN bool_or(n.akcja = 'blokada') THEN 'blokada'
                WHEN bool_or(n.akcja = 'kolejka') THEN 'kolejka'
                ELSE 'przepusc'
           END AS decyzja_po
    FROM k JOIN nowe_akcje n USING (kod)
    GROUP BY 1
),
s AS (
    SELECT zd.*, coalesce(po.decyzja_po, 'przepusc') AS decyzja_po FROM zd LEFT JOIN po USING (id_zdarzenia)
)
SELECT decyzja_regul AS decyzja_obecnie,
       decyzja_po AS decyzja_po_zmianie,
       count(*) AS zdarzenia,
       count(typ_naduzycia) AS z_etykieta,
       round(coalesce(sum(kwota_straty_pln), 0), 2) AS wartosc_naduzyc_pln,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) AS bez_etykiety,
       count(*) FILTER (WHERE typ_naduzycia IS NULL AND status_zamowienia = 'anulowane') AS bez_etykiety_anulowane
FROM s
GROUP BY ALL
ORDER BY ALL
"""

ZAPYTANIE_LOSOWANIA = """
SELECT kd.kod, coalesce(z.kwota_straty_pln, 0) AS wartosc, z.typ_naduzycia IS NULL AS uczciwa
FROM kody kd
JOIN zbior z USING (id_zdarzenia)
JOIN ryzyko_reguly g ON g.kod = kd.kod
WHERE g.akcja = 'blokada'
ORDER BY kd.kod, z.id_zdarzenia
"""


def zapytania_blokad() -> dict[str, str]:
    """Pełne zapytania w kolejności tabel raportu."""
    pelne = {nazwa: zbior_sql() + "\n" + sql.strip() for nazwa, sql in ZAPYTANIA_ZBIORU.items()}
    pelne.update({nazwa: sql.strip() for nazwa, sql in ZAPYTANIA_CALOSC.items()})
    return dict(sorted(pelne.items(), key=lambda kv: (int(kv[0].split("_")[0].rstrip("ab")), kv[0])))


def bootstrap_bilansu(con, k: float) -> pd.DataFrame:
    """B3: bilans reguły blokującej w 1 000 losowaniach ze zwracaniem jej trafień z Q1 2026."""
    df = con.execute(zbior_sql() + "\n" + ZAPYTANIE_LOSOWANIA).df()
    rng = np.random.default_rng(ZIARNO)
    wiersze = []
    for kod, grupa in df.groupby("kod", sort=True):
        wartosc = grupa["wartosc"].to_numpy()
        uczciwa = grupa["uczciwa"].to_numpy()
        bilans = wartosc.sum() - k * uczciwa.sum()
        idx = rng.integers(0, len(grupa), size=(LOSOWANIA, len(grupa)))
        losowe = wartosc[idx].sum(axis=1) - k * uczciwa[idx].sum(axis=1)
        ten_sam = float(np.mean(np.sign(losowe) == np.sign(bilans)))
        wiersze.append(
            {
                "kod": kod,
                "bilans_pln": round(float(bilans), 2),
                "losowania_p2_5_pln": round(float(np.percentile(losowe, 2.5)), 2),
                "losowania_p97_5_pln": round(float(np.percentile(losowe, 97.5)), 2),
                "ten_sam_znak_pct": round(100 * ten_sam, 1),
                "obalil": ten_sam < 0.975,
            }
        )
    return pd.DataFrame(wiersze)


def testy_okien(okna: pd.DataFrame, r03: pd.DataFrame) -> dict:
    """B1 i B2: testy dwumianowe jednostronne udziału okna."""
    piatek = okna[okna["okno"] == "piątek 18:00-24:00"].iloc[0]
    p_zam = piatek["zamowienia_w_oknie"] / piatek["zamowienia"]
    t8 = binomtest(int(piatek["uczciwe_blokady_w_oknie"]), int(piatek["uczciwe_blokady"]), p_zam, alternative="greater")
    udzial = piatek["uczciwe_blokady_w_oknie"] / piatek["uczciwe_blokady"]
    r8 = {
        "uczciwe_blokady_pct": round(100 * float(udzial), 2),
        "zamowienia_pct": round(100 * float(p_zam), 2),
        "p": float(t8.pvalue),
        "obalil": bool(udzial <= p_zam or t8.pvalue >= 0.05),
    }
    okresy = {}
    for _, w in r03.iterrows():
        p0 = w["zamowienia_w_oknie"] / w["zamowienia"]
        t = binomtest(int(w["naduzycia_w_oknie"]), int(w["naduzycia"]), p0, alternative="greater")
        udz = w["naduzycia_w_oknie"] / w["naduzycia"]
        okresy[w["okres"]] = {
            "naduzycia_pct": round(100 * float(udz), 2),
            "zamowienia_pct": round(100 * float(p0), 2),
            "p": float(t.pvalue),
            "obalil": bool(udz <= p0 or t.pvalue >= 0.05),
        }
    r9 = {"okresy": okresy, "obalil": any(o["obalil"] for o in okresy.values())}
    for s in [r8, r9]:
        s["werdykt"] = _werdykt(s["obalil"])
    return {"B1": r8, "B2": r9}


def rekomendacje(bilans: pd.DataFrame, boot: pd.DataFrame, kwartaly: pd.DataFrame, r5: pd.DataFrame) -> pd.DataFrame:
    """B3-B6 dla każdej reguły blokującej i rekomendacja według reguły z opisu modułu."""
    boot = boot.set_index("kod")
    r5 = r5.set_index("kod")
    wiersze = []
    for _, r in bilans.iterrows():
        kod = r["kod"]
        w = {"kod": kod, "akcja": r["akcja"], "R5": r5.loc[kod, "werdykt"]}
        if r["akcja"] == "blokada":
            znak = np.sign(r["bilans_pln"])
            kw = kwartaly[(kwartaly["kod"] == kod) & kwartaly["kwartal"].str.startswith("2025")]
            w["B3"] = _werdykt(bool(boot.loc[kod, "obalil"]))
            w["B4"] = _werdykt(bool((np.sign(kw["bilans_pln"]) != znak).any() or len(kw) < 4))
            w["kwartaly_2025_z_tym_znakiem"] = int((np.sign(kw["bilans_pln"]) == znak).sum())
            w["bilans_2025_pln"] = round(float(kw["bilans_pln"].sum()), 2)
            w["B5"] = _werdykt(bool(np.sign(r["bilans_marginalny_pln"]) != znak))
            w["B6"] = _werdykt(bool(np.sign(r["bilans_ostrozny_pln"]) != znak))
            if w["B3"] == "obalił" or w["B4"] == "obalił":
                w["rekomendacja"] = "bez rekomendacji: znak bilansu niepewny"
            elif znak > 0 and w["B5"] == "nie obalił" and w["B6"] == "nie obalił":
                w["rekomendacja"] = "zostawić blokadę"
            elif znak > 0:
                w["rekomendacja"] = "bez rekomendacji: bilans dodatni, ale zależy od wariantu"
            elif r["precyzja_pct"] > r["precyzja_kolejki_pct"] and w["R5"] == "nie obalił":
                w["rekomendacja"] = "zmienić blokadę na kolejkę"
            else:
                w["rekomendacja"] = "wyłączyć"
        else:
            w.update({"B3": "–", "B4": "–", "B5": "–", "B6": "–", "kwartaly_2025_z_tym_znakiem": None})
            w["bilans_2025_pln"] = None
            if r["trafienia"] == 0:
                w["rekomendacja"] = "nie trafia: wyjaśnić (W2), K nie dotyczy"
            elif w["R5"] == "obalił":
                w["rekomendacja"] = "kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)"
            else:
                w["rekomendacja"] = "zostawić w kolejce; K nie dotyczy, koszt przeglądu nieznany (W4)"
        wiersze.append(w)
    return pd.DataFrame(wiersze)


def zapytanie_scenariusza(rek: pd.DataFrame, akcje_obecne: pd.DataFrame) -> str:
    """Akcje reguł po zmianie: rekomendacja dla reguł blokujących, reszta bez zmian."""
    zmiana = {"zmienić blokadę na kolejkę": "kolejka", "wyłączyć": "wylaczona"}
    rek = rek.set_index("kod")
    wiersze = []
    for _, r in akcje_obecne.iterrows():
        akcja = zmiana.get(rek.loc[r["kod"], "rekomendacja"], r["akcja"]) if r["akcja"] == "blokada" else r["akcja"]
        wiersze.append(f"('{r['kod']}', '{akcja}')")
    return ZAPYTANIE_SCENARIUSZA.replace("{akcje}", ", ".join(wiersze)).strip()


def podsumuj_scenariusz(sc: pd.DataFrame, k: float) -> dict:
    """Blokady, kolejka i nadużycia przed zmianą i po niej oraz B7 (najgorszy przypadek)."""

    def suma(kolumna: str, warunek) -> float:
        return float(sc.loc[warunek, kolumna].sum())

    blok_teraz, blok_po = sc["decyzja_obecnie"] == "blokada", sc["decyzja_po_zmianie"] == "blokada"
    kol_teraz, kol_po = sc["decyzja_obecnie"] == "kolejka", sc["decyzja_po_zmianie"] == "kolejka"
    przestaja = blok_teraz & ~blok_po
    wynik = {
        "blokady_obecnie": int(suma("zdarzenia", blok_teraz)),
        "blokady_po": int(suma("zdarzenia", blok_po)),
        "uczciwe_blokady_obecnie": int(suma("bez_etykiety", blok_teraz)),
        "uczciwe_blokady_po": int(suma("bez_etykiety", blok_po)),
        "koszt_uczciwych_obecnie_pln": suma("bez_etykiety", blok_teraz) * k,
        "koszt_uczciwych_po_pln": suma("bez_etykiety", blok_po) * k,
        "kolejka_obecnie": int(suma("zdarzenia", kol_teraz)),
        "kolejka_po": int(suma("zdarzenia", kol_po)),
        "naduzycia_zablokowane_obecnie": int(suma("z_etykieta", blok_teraz)),
        "naduzycia_zablokowane_po": int(suma("z_etykieta", blok_po)),
        "naduzycia_z_blokady_do_kolejki": int(suma("z_etykieta", blok_teraz & kol_po)),
        "naduzycia_z_blokady_przepuszczone": int(
            suma("z_etykieta", blok_teraz & (sc["decyzja_po_zmianie"] == "przepusc"))
        ),
        "wartosc_naduzyc_ktore_przestaja_byc_blokowane_pln": round(suma("wartosc_naduzyc_pln", przestaja), 2),
    }
    unikniete = suma("bez_etykiety", przestaja)
    unikniete_anul = suma("bez_etykiety_anulowane", przestaja)
    wartosc = wynik["wartosc_naduzyc_ktore_przestaja_byc_blokowane_pln"]
    b7 = {
        "uczciwe_blokady_unikniete": int(unikniete),
        "uczciwe_blokady_unikniete_anulowane": int(unikniete_anul),
        "uczciwe_blokady_unikniete_razy_k_pln": round(unikniete * k, 2),
        "uczciwe_blokady_unikniete_anulowane_razy_k_pln": round(unikniete_anul * k, 2),
        "bilans_najgorszy_pln": round(unikniete * k - wartosc, 2),
        "bilans_najgorszy_tylko_anulowane_pln": round(unikniete_anul * k - wartosc, 2),
    }
    # Koszt jednego przeglądu, przy którym zmiana wychodzi na zero (czasu analityków B7 nie liczy, bo nie znamy kosztu).
    nowe_przeglady = wynik["kolejka_po"] - wynik["kolejka_obecnie"]
    b7["dodatkowe_zdarzenia_w_kolejce"] = nowe_przeglady
    b7["koszt_przegladu_na_zero_pln"] = (
        round(b7["bilans_najgorszy_pln"] / nowe_przeglady, 2) if nowe_przeglady else None
    )
    b7["koszt_przegladu_na_zero_tylko_anulowane_pln"] = (
        round(b7["bilans_najgorszy_tylko_anulowane_pln"] / nowe_przeglady, 2) if nowe_przeglady else None
    )
    b7["obalil"] = min(b7["bilans_najgorszy_pln"], b7["bilans_najgorszy_tylko_anulowane_pln"]) <= 0
    b7["werdykt"] = _werdykt(b7["obalil"])
    wynik["B7"] = b7
    return wynik


def main() -> None:
    con = polacz()
    k = wczytaj_k()
    parametry = {"k": float(k["wartosc"])}
    zap = zapytania_blokad()
    wyniki = {}
    for nazwa, sql in zap.items():
        wyniki[nazwa] = con.execute(sql, parametry).df() if "$k" in sql else con.execute(sql).df()
    zap_reguly = zapytania()
    r5 = test_regul(con.execute(zap_reguly["7_reguly"]).df(), con.execute(zap_reguly["7b_stopa_typow"]).df())
    boot = bootstrap_bilansu(con, parametry["k"])
    okna = testy_okien(wyniki["14_okna"], wyniki["14b_uzasadnienie_r03"])
    rek = rekomendacje(wyniki["16_bilans"], boot, wyniki["17_kwartaly_bilans"], r5)
    sql_scenariusza = zapytanie_scenariusza(rek, wyniki["16_bilans"][["kod", "akcja"]])
    scenariusz = con.execute(sql_scenariusza).df()
    podsumowanie = podsumuj_scenariusz(scenariusz, parametry["k"])
    okna["B7"] = podsumowanie["B7"]
    zapis = {
        "k": k,
        "sprawdziany": okna,
        "16b_losowania": _na_json(boot),
        "18_rekomendacje": _na_json(rek),
        "19_scenariusz": _na_json(scenariusz),
        "19_scenariusz_sql": sql_scenariusza,
        "19b_scenariusz_podsumowanie": podsumowanie,
        **{nazwa: _na_json(df) for nazwa, df in wyniki.items()},
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(zapis, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    for nazwa, df in {**wyniki, "16b_losowania": boot, "18_rekomendacje": rek, "19_scenariusz": scenariusz}.items():
        print(f"\n### {nazwa}\n")
        print(tabela_md(df))
    print("\n### sprawdziany B1, B2, B7\n")
    print(json.dumps(okna, ensure_ascii=False, indent=1))
    print("\n### 19b_scenariusz_podsumowanie\n")
    print(json.dumps(podsumowanie, ensure_ascii=False, indent=1))
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}")


if __name__ == "__main__":
    main()
