"""C2: opis danych ryzyka e-sklepu i obserwowana stopa nadużyć w miesiącach (raport `docs/c2_dane.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_dane

Skrypt wykonuje zapytania z `ZAPYTANIA` (numery jak tabele w raporcie), zapisuje wyniki do `wyniki_c2_dane.json`
obok tego pliku, rysuje wykres `docs/img/c2_stopa_naduzyc.svg` i wypisuje tabele Markdown do wklejenia w raport.
Niczego nie zapisuje w `data/` ani w bazie (połączenie tylko do odczytu).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Progi D1-D13 zapisałem po zapytaniach rozpoznawczych, które
pokazały mi część wyników, więc są słabsze niż progi ustalone przed spojrzeniem na dane. Progi M1 i M2 zapisałem przed
uruchomieniem zapytania miesięcznego.

- D1. Jeden wiersz `ryzyko_zdarzenia` to jedno zdarzenie, a `id_zrodla` wskazuje dokładnie jeden wiersz źródła:
  zamówienie w `esklep_zamowienia`, zwrot w `zwroty`, operację w `club_punkty_operacje`. Sprawdzian: tabela 3a.
  Próg: choć jeden powtórzony klucz, zdarzenie bez wiersza źródła albo źródło z więcej niż jednym zdarzeniem.
- D2. Zdarzenia obejmują wszystkie zamówienia e-sklepu od 2024-01-01, wszystkie zwroty e-sklepu zgłoszone od
  2024-01-01 i wszystkie operacje punktowe poza korektą. Sprawdzian: tabela 3a. Próg: choć jeden wiersz źródła z tego
  zakresu bez zdarzenia albo zdarzenie spoza zakresu.
- D3. Jeden wiersz `ryzyko_etykiety` to jedno zdarzenie z potwierdzonym nadużyciem, a każdy typ nadużycia ma jedno
  źródło etykiety i jeden typ zdarzenia. Sprawdzian: tabela 4. Próg: powtórzone zdarzenie, etykieta bez zdarzenia
  albo typ nadużycia z dwoma źródłami lub dwoma typami zdarzeń.
- D4. `ryzyko_zdarzenia.data_czas_utc` jest w UTC, a czas zamówienia, operacji punktowej i dzień zgłoszenia zwrotu
  w tabelach źródłowych są w czasie lokalnym. Sprawdzian: tabela 7. Próg: choć jedna niezgodność po przeliczeniu
  poza godziną 02:00-02:59 dnia zmiany czasu na letni.
- D5. `platnosci.data_czas` jest w czasie lokalnym. Sprawdzian: odstęp płatność - zamówienie w czasie zimowym
  i letnim (tabela 8). Gdyby płatności były w UTC, odstęp przesunąłby się o 1 h zimą i o 2 h latem. Próg: mediany
  odstępu zimą i latem różnią się o 30 min lub więcej albo choć jedna płatność jest po zamówieniu.
- D6. `karty_platnicze.pierwsze_uzycie` to czas pierwszej płatności kartą (czas lokalny). Sprawdzian: tabela 9a.
  Próg: choć jedna karta z płatnością, dla której te czasy się różnią.
- D7. `urzadzenia.pierwsze_widziane` jest w czasie lokalnym i nie jest późniejsze niż pierwsze użycie urządzenia.
  Sprawdzian: tabela 9a. Próg: choć jedno urządzenie widziane pierwszy raz po swoim pierwszym zamówieniu, operacji
  albo zdarzeniu, albo zero urządzeń, których pierwsze widzenie równa się czasowi pierwszego zamówienia.
- D8. `esklep_konta.data_zalozenia` nie jest późniejsza niż dzień pierwszego zamówienia konta. Sprawdzian: tabela 9a.
  Próg: choć jedno konto założone po swoim pierwszym zamówieniu.
- D9. Etykieta nie jest wcześniejsza niż zdarzenie. Sprawdzian: tabela 4 (najkrótsze opóźnienie). Próg: choć jedna
  etykieta z datą wcześniejszą niż lokalny dzień zdarzenia.
- D10. `esklep_zamowienia.status_zamowienia` to stan na dzień eksportu. Sprawdzian: tabela 15 (status `wstrzymane`
  i `chargeback` według miesiąca zdarzenia). Próg: `wstrzymane` także poza ostatnim miesiącem.
- D11. `esklep_konta.status` to stan na dzień eksportu. Sprawdzian: tabela 11. Próg: zero przepuszczonych zdarzeń
  i zero zrealizowanych zamówień kont, które dziś są zablokowane albo usunięte.
- D12. `zwroty.data_przyjecia` to prawdziwa data przyjęcia zwrotu. Sprawdzian: odstęp zgłoszenie - przyjęcie dla
  zwrotów e-sklepu zgłoszonych w ostatnich 8 dniach przed eksportem wobec 2026-06-01 - 2026-09-22 (tabela 12).
  Próg: choć jeden zwrot e-sklepu z ostatnich 8 dni przyjęty szybciej niż najszybszy zwrot okresu odniesienia.
- D13. `club_punkty_operacje.id_zamowienia_weryfikujacego` jest znane w chwili operacji. Sprawdzian: czas transakcji
  weryfikującej wobec czasu operacji (tabela 13a). Próg: transakcja weryfikująca po operacji w więcej niż 1%
  operacji z weryfikacją danego typu.
- M1. Każde zdarzenie i każda etykieta trafiają do dokładnie jednego miesiąca. Sprawdzian: suma wierszy tabeli 14a
  wobec liczby wierszy tabel. Próg: choć jedna różnica.
- M2. Etykiety typu `karta` to chargebacki: w każdym miesiącu zdarzenia ich liczba równa się liczbie zamówień ze
  statusem `chargeback` (niezależne źródło: e-sklep). Sprawdzian: tabela 15. Próg: choć jeden miesiąc z różnicą.
- D14 (bez sprawdzianu, „niesprawdzony”). Kiedy powstała `decyzja_analityka`: tabela nie ma czasu przeglądu, więc
  nie da się odróżnić decyzji podjętej przed eksportem od wpisanej później. Tabela 5b pokazuje tylko, ile zdarzeń
  z kolejki z ostatniego dnia danych ma już decyzję.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_dane.json"
SCIEZKA_WYKRESU = KATALOG_GLOWNY / "docs" / "img" / "c2_stopa_naduzyc.svg"

LOKALNY = "timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')"

ZAPYTANIA: dict[str, str] = {
    "2_tabele": f"""
WITH zdarzenia AS (SELECT id_zdarzenia, {LOKALNY} AS data_czas_lokalny FROM ryzyko_zdarzenia)
SELECT 'ryzyko_zdarzenia' AS tabela, count(*) AS wiersze, count(DISTINCT id_zdarzenia) AS rozne_klucze,
       min(data_czas_lokalny)::VARCHAR AS od, max(data_czas_lokalny)::VARCHAR AS "do"
FROM zdarzenia
UNION ALL
SELECT 'ryzyko_etykiety', count(*), count(DISTINCT id_zdarzenia), min(data_etykiety)::VARCHAR,
       max(data_etykiety)::VARCHAR
FROM ryzyko_etykiety
UNION ALL
SELECT 'ryzyko_reguly', count(*), count(DISTINCT kod), min(data_wdrozenia)::VARCHAR, max(data_wdrozenia)::VARCHAR
FROM ryzyko_reguly
UNION ALL
SELECT 'ryzyko_analitycy', count(*), count(DISTINCT id_analityka), NULL, NULL FROM ryzyko_analitycy
UNION ALL
SELECT 'esklep_konta', count(*), count(DISTINCT id_konta), min(data_zalozenia)::VARCHAR, max(data_zalozenia)::VARCHAR
FROM esklep_konta
UNION ALL
SELECT 'esklep_zamowienia', count(*), count(DISTINCT id_zamowienia), min(data_czas)::VARCHAR, max(data_czas)::VARCHAR
FROM esklep_zamowienia
UNION ALL
SELECT 'esklep_adresy', count(*), count(DISTINCT id_adresu), NULL, NULL FROM esklep_adresy
UNION ALL
SELECT 'platnosci', count(*), count(DISTINCT id_platnosci), min(data_czas)::VARCHAR, max(data_czas)::VARCHAR
FROM platnosci
UNION ALL
SELECT 'urzadzenia', count(*), count(DISTINCT id_urzadzenia), min(pierwsze_widziane)::VARCHAR,
       max(pierwsze_widziane)::VARCHAR
FROM urzadzenia
UNION ALL
SELECT 'karty_platnicze', count(*), count(DISTINCT id_karty), min(pierwsze_uzycie)::VARCHAR,
       max(pierwsze_uzycie)::VARCHAR
FROM karty_platnicze
UNION ALL
SELECT 'zwroty', count(*), count(DISTINCT id_zwrotu), min(data_zgloszenia)::VARCHAR, max(data_zgloszenia)::VARCHAR
FROM zwroty
UNION ALL
SELECT 'club_punkty_operacje', count(*), count(DISTINCT id_operacji), min(data_czas)::VARCHAR,
       max(data_czas)::VARCHAR
FROM club_punkty_operacje
""",
    "2b_platnosci_na_zamowienie": """
WITH n AS (SELECT id_zamowienia, count(*) AS proby FROM platnosci GROUP BY 1)
SELECT sum(proby)::BIGINT AS proby,
       count(*) AS zamowienia_z_proba,
       count(*) FILTER (WHERE proby > 1) AS zamowienia_z_kilkoma_probami,
       max(proby) AS najwiecej_prob_na_zamowienie
FROM n
""",
    "3a_zrodla": """
WITH zrodla AS (
    SELECT 'zamowienie' AS typ, id_zamowienia AS id, data_czas >= TIMESTAMP '2024-01-01' AS w_zakresie
    FROM esklep_zamowienia
    UNION ALL
    SELECT 'zwrot', id_zwrotu, kanal = 'e-sklep' AND data_zgloszenia >= DATE '2024-01-01' FROM zwroty
    UNION ALL
    SELECT 'punkty', id_operacji, typ <> 'korekta' FROM club_punkty_operacje
),
zdarzenia AS (
    SELECT typ_zdarzenia AS typ, id_zrodla AS id, count(*) AS n FROM ryzyko_zdarzenia GROUP BY ALL
)
SELECT coalesce(z.typ, s.typ) AS typ_zdarzenia,
       sum(z.n)::BIGINT AS zdarzenia,
       count(*) FILTER (WHERE z.n > 1) AS zrodla_z_kilkoma_zdarzeniami,
       count(*) FILTER (WHERE z.id IS NOT NULL AND s.id IS NULL) AS zdarzenia_bez_zrodla,
       count(*) FILTER (WHERE s.w_zakresie) AS zrodla_w_zakresie,
       count(*) FILTER (WHERE s.w_zakresie AND z.id IS NULL) AS zrodla_w_zakresie_bez_zdarzenia,
       count(*) FILTER (WHERE NOT s.w_zakresie AND z.id IS NOT NULL) AS zdarzenia_spoza_zakresu
FROM zrodla s
FULL JOIN zdarzenia z ON z.typ = s.typ AND z.id = s.id
GROUP BY 1
ORDER BY 1
""",
    "3b_kolumny_zdarzen": """
SELECT r.typ_zdarzenia,
       count(*) AS zdarzenia,
       count(r.id_konta) AS id_konta,
       count(r.id_czlonka) AS id_czlonka,
       count(r.metoda_platnosci) AS metoda_platnosci,
       count(r.id_urzadzenia) AS id_urzadzenia,
       count(r.id_adresu_dostawy) AS id_adresu_dostawy,
       count(r.id_karty) AS id_karty,
       count(r.ip_kraj) AS ip_kraj,
       count(r.reguly_trafione) AS reguly_trafione,
       count(*) FILTER (WHERE abs(r.kwota_pln - CASE r.typ_zdarzenia
                                                   WHEN 'zamowienie' THEN z.wartosc_brutto
                                                   WHEN 'zwrot' THEN w.wartosc_netto * 1.23
                                                   ELSE abs(p.punkty) * 0.05
                                               END) < 0.01) AS kwota_zgodna_ze_zrodlem
FROM ryzyko_zdarzenia r
LEFT JOIN esklep_zamowienia z ON r.typ_zdarzenia = 'zamowienie' AND z.id_zamowienia = r.id_zrodla
LEFT JOIN zwroty w ON r.typ_zdarzenia = 'zwrot' AND w.id_zwrotu = r.id_zrodla
LEFT JOIN club_punkty_operacje p ON r.typ_zdarzenia = 'punkty' AND p.id_operacji = r.id_zrodla
GROUP BY 1
ORDER BY 1
""",
    "4_etykiety": f"""
WITH e AS (
    SELECT e.*, r.typ_zdarzenia, r.metoda_platnosci,
           datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e
    LEFT JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       count(DISTINCT id_zdarzenia) AS rozne_zdarzenia,
       count(typ_zdarzenia) AS ze_zdarzeniem,
       string_agg(DISTINCT zrodlo_etykiety, ', ' ORDER BY zrodlo_etykiety) AS zrodlo_etykiety,
       string_agg(DISTINCT typ_zdarzenia, ', ' ORDER BY typ_zdarzenia) AS typ_zdarzenia,
       string_agg(DISTINCT metoda_platnosci, ', ' ORDER BY metoda_platnosci) AS metoda_platnosci,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max,
       round(sum(kwota_straty_pln), 2) AS strata_pln
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
""",
    "5a_decyzje": """
SELECT r.decyzja_regul, r.przegladniete, r.decyzja_analityka,
       count(*) AS zdarzenia,
       count(e.id_zdarzenia) AS z_etykieta,
       round(100 * count(e.id_zdarzenia) / count(*), 3) AS z_etykieta_pct
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
GROUP BY ALL
ORDER BY ALL
""",
    "5b_kolejka": f"""
WITH dni AS (
    SELECT {LOKALNY}::DATE AS dzien,
           count(*) AS kolejka,
           count(*) FILTER (WHERE przegladniete) AS przejrzane
    FROM ryzyko_zdarzenia
    WHERE decyzja_regul = 'kolejka'
    GROUP BY 1
)
SELECT count(*) AS dni,
       round(avg(kolejka), 1) AS kolejka_srednio,
       round(avg(przejrzane), 1) AS przejrzane_srednio,
       max(przejrzane) AS przejrzane_max,
       count(*) FILTER (WHERE kolejka > 100) AS dni_kolejka_ponad_100,
       count(*) FILTER (WHERE przejrzane < kolejka) AS dni_z_nieprzejrzanymi,
       max(kolejka) FILTER (WHERE dzien = DATE '2026-09-30') AS kolejka_2026_09_30,
       max(przejrzane) FILTER (WHERE dzien = DATE '2026-09-30') AS przejrzane_2026_09_30
FROM dni
""",
    "7_strefy": f"""
WITH r AS (
    SELECT id_zrodla, typ_zdarzenia, data_czas_utc, {LOKALNY} AS lokalny FROM ryzyko_zdarzenia
),
zmiana_czasu(dzien) AS (VALUES (DATE '2024-03-31'), (DATE '2025-03-30'), (DATE '2026-03-29'))
SELECT 'esklep_zamowienia.data_czas' AS kolumna, count(*) AS pary,
       count(*) FILTER (WHERE z.data_czas = r.lokalny) AS zgodne_z_lokalnym,
       count(*) FILTER (WHERE z.data_czas = r.data_czas_utc) AS zgodne_z_utc,
       count(*) FILTER (WHERE z.data_czas <> r.lokalny AND hour(z.data_czas) = 2
                          AND z.data_czas::DATE IN (SELECT dzien FROM zmiana_czasu))
           AS niezgodne_w_godzinie_ktorej_nie_ma
FROM r JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla
WHERE r.typ_zdarzenia = 'zamowienie'
UNION ALL
SELECT 'club_punkty_operacje.data_czas', count(*),
       count(*) FILTER (WHERE p.data_czas = r.lokalny),
       count(*) FILTER (WHERE p.data_czas = r.data_czas_utc),
       count(*) FILTER (WHERE p.data_czas <> r.lokalny AND hour(p.data_czas) = 2
                          AND p.data_czas::DATE IN (SELECT dzien FROM zmiana_czasu))
FROM r JOIN club_punkty_operacje p ON p.id_operacji = r.id_zrodla
WHERE r.typ_zdarzenia = 'punkty'
UNION ALL
SELECT 'zwroty.data_zgloszenia (dzień)', count(*),
       count(*) FILTER (WHERE w.data_zgloszenia = r.lokalny::DATE),
       count(*) FILTER (WHERE w.data_zgloszenia = r.data_czas_utc::DATE),
       NULL
FROM r JOIN zwroty w ON w.id_zwrotu = r.id_zrodla
WHERE r.typ_zdarzenia = 'zwrot'
""",
    "8_platnosci": """
WITH p AS (
    SELECT (epoch(z.data_czas) - epoch(r.data_czas_utc)) / 3600 AS przesuniecie_h,
           epoch(p.data_czas - z.data_czas) AS sekundy
    FROM platnosci p
    JOIN esklep_zamowienia z USING (id_zamowienia)
    JOIN ryzyko_zdarzenia r ON r.id_zrodla = z.id_zamowienia AND r.typ_zdarzenia = 'zamowienie'
)
SELECT CASE przesuniecie_h WHEN 1 THEN 'zima (UTC+1)' WHEN 2 THEN 'lato (UTC+2)' ELSE 'godzina, której nie ma' END
           AS okres,
       count(*) AS platnosci,
       min(sekundy) AS odstep_min_s,
       quantile_disc(sekundy, 0.5) AS odstep_mediana_s,
       max(sekundy) AS odstep_max_s,
       count(*) FILTER (WHERE sekundy >= 0) AS po_zamowieniu
FROM p
GROUP BY 1
ORDER BY 1
""",
    "9a_pierwsze_uzycie": f"""
WITH karta AS (
    SELECT id_karty, min(data_czas) AS t FROM platnosci WHERE id_karty IS NOT NULL GROUP BY 1
),
urzadzenie AS (
    SELECT id_urzadzenia, min(t) AS t, min(t) FILTER (WHERE zrodlo = 'zamowienie') AS t_zamowienia
    FROM (
        SELECT id_urzadzenia, data_czas AS t, 'zamowienie' AS zrodlo FROM esklep_zamowienia
        UNION ALL
        SELECT id_urzadzenia, data_czas, 'punkty' FROM club_punkty_operacje WHERE id_urzadzenia IS NOT NULL
        UNION ALL
        SELECT id_urzadzenia, {LOKALNY}, 'zdarzenie' FROM ryzyko_zdarzenia WHERE id_urzadzenia IS NOT NULL
    )
    GROUP BY 1
),
konto AS (
    SELECT id_konta, min(data_czas)::DATE AS dzien FROM esklep_zamowienia GROUP BY 1
)
SELECT 'karty_platnicze.pierwsze_uzycie wobec pierwszej płatności kartą' AS porownanie,
       count(*) AS wiersze_z_uzyciem,
       count(*) FILTER (WHERE k.pierwsze_uzycie = p.t) AS rowne,
       count(*) FILTER (WHERE k.pierwsze_uzycie < p.t) AS wczesniej,
       count(*) FILTER (WHERE k.pierwsze_uzycie > p.t) AS pozniej
FROM karty_platnicze k JOIN karta p USING (id_karty)
UNION ALL
SELECT 'urzadzenia.pierwsze_widziane wobec pierwszego zamówienia, operacji albo zdarzenia',
       count(*),
       count(*) FILTER (WHERE u.pierwsze_widziane = p.t),
       count(*) FILTER (WHERE u.pierwsze_widziane < p.t),
       count(*) FILTER (WHERE u.pierwsze_widziane > p.t)
FROM urzadzenia u JOIN urzadzenie p USING (id_urzadzenia)
UNION ALL
SELECT 'urzadzenia.pierwsze_widziane wobec pierwszego zamówienia',
       count(*),
       count(*) FILTER (WHERE u.pierwsze_widziane = p.t_zamowienia),
       count(*) FILTER (WHERE u.pierwsze_widziane < p.t_zamowienia),
       count(*) FILTER (WHERE u.pierwsze_widziane > p.t_zamowienia)
FROM urzadzenia u JOIN urzadzenie p USING (id_urzadzenia)
WHERE p.t_zamowienia IS NOT NULL
UNION ALL
SELECT 'esklep_konta.data_zalozenia wobec dnia pierwszego zamówienia',
       count(*),
       count(*) FILTER (WHERE k.data_zalozenia = p.dzien),
       count(*) FILTER (WHERE k.data_zalozenia < p.dzien),
       count(*) FILTER (WHERE k.data_zalozenia > p.dzien)
FROM esklep_konta k JOIN konto p USING (id_konta)
""",
    "9b_karty_bez_platnosci": """
SELECT count(*) AS karty,
       count(*) FILTER (WHERE id_karty NOT IN (SELECT id_karty FROM platnosci WHERE id_karty IS NOT NULL))
           AS bez_platnosci,
       count(*) FILTER (WHERE id_karty NOT IN (SELECT id_karty FROM platnosci WHERE id_karty IS NOT NULL)
                          AND pierwsze_uzycie < TIMESTAMP '2024-01-01') AS bez_platnosci_uzyte_przed_2024,
       count(*) FILTER (WHERE pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00') AS pierwsze_uzycie_2023_01_01,
       count(*) FILTER (WHERE pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00'
                          AND id_karty IN (SELECT id_karty FROM ryzyko_zdarzenia WHERE id_karty IS NOT NULL))
           AS pierwsze_uzycie_2023_01_01_w_zdarzeniach
FROM karty_platnicze
""",
    "9c_konta_po_zamowieniu": """
WITH konto AS (SELECT id_konta, min(data_czas)::DATE AS dzien FROM esklep_zamowienia GROUP BY 1),
po AS (SELECT k.* FROM esklep_konta k JOIN konto p USING (id_konta) WHERE k.data_zalozenia > p.dzien)
SELECT count(*) AS konta,
       string_agg(DISTINCT status, ', ' ORDER BY status) AS status_dzis,
       string_agg(DISTINCT email_domena, ', ' ORDER BY email_domena) AS domena,
       count(id_czlonka) AS z_kartą_club,
       (SELECT count(*) FROM ryzyko_zdarzenia WHERE id_konta IN (SELECT id_konta FROM po)) AS zdarzenia,
       (SELECT count(*) FROM ryzyko_etykiety JOIN ryzyko_zdarzenia USING (id_zdarzenia)
        WHERE id_konta IN (SELECT id_konta FROM po)) AS zdarzenia_z_etykieta
FROM po
""",
    "11_status_konta": f"""
SELECT k.status AS status_konta_dzis,
       count(DISTINCT k.id_konta) AS konta_ze_zdarzeniami,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE r.decyzja_regul = 'przepusc') AS przepuszczone_przez_reguly,
       count(*) FILTER (WHERE z.status_zamowienia = 'zrealizowane') AS zamowienia_zrealizowane,
       strftime(max({LOKALNY}), '%Y-%m-%d %H:%M') AS ostatnie_zdarzenie
FROM ryzyko_zdarzenia r
JOIN esklep_konta k USING (id_konta)
LEFT JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla AND r.typ_zdarzenia = 'zamowienie'
GROUP BY 1
ORDER BY 2 DESC
""",
    "12_zwroty_przyjecie": """
WITH w AS (
    SELECT CASE WHEN data_zgloszenia < DATE '2026-09-23' THEN '2026-06-01 – 2026-09-22'
                ELSE strftime(data_zgloszenia, '%Y-%m-%d') END AS zgloszone,
           datediff('day', data_zgloszenia, data_przyjecia) AS dni,
           data_przyjecia,
           wynik_inspekcji
    FROM zwroty
    WHERE kanal = 'e-sklep' AND data_zgloszenia >= DATE '2026-06-01'
)
SELECT zgloszone,
       count(*) AS zwroty_esklepu,
       min(dni) AS dni_min,
       round(avg(dni), 2) AS dni_srednio,
       max(dni) AS dni_max,
       count(*) FILTER (WHERE data_przyjecia = DATE '2026-09-30') AS przyjete_2026_09_30,
       count(*) FILTER (WHERE data_przyjecia > DATE '2026-09-30') AS przyjete_po_eksporcie,
       count(wynik_inspekcji) AS z_wynikiem_inspekcji
FROM w
GROUP BY 1
ORDER BY 1
""",
    "13a_weryfikacja": """
SELECT p.typ,
       count(*) AS operacje,
       count(p.id_zamowienia_weryfikujacego) AS z_transakcja_weryfikujaca,
       count(t.id_transakcji) AS transakcja_istnieje,
       count(*) FILTER (WHERE t.data_czas > p.data_czas) AS transakcja_po_operacji,
       round(100 * count(*) FILTER (WHERE t.data_czas > p.data_czas) / nullif(count(t.id_transakcji), 0), 2)
           AS transakcja_po_operacji_pct,
       round(quantile_cont(epoch(t.data_czas - p.data_czas) / 86400, 0.5), 1) AS odstep_mediana_dni,
       round(max(epoch(t.data_czas - p.data_czas) / 86400), 1) AS odstep_max_dni
FROM club_punkty_operacje p
LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = p.id_zamowienia_weryfikujacego
GROUP BY 1
ORDER BY 1
""",
    "13b_weryfikacja_polecen_miesiace": """
SELECT strftime(p.data_czas, '%Y-%m') AS miesiac_polecenia,
       count(*) AS polecenia,
       count(t.id_transakcji) AS z_transakcja_weryfikujaca,
       round(100 * count(t.id_transakcji) / count(*), 1) AS z_transakcja_pct,
       round(quantile_cont(epoch(t.data_czas - p.data_czas) / 86400, 0.5), 1) AS odstep_mediana_dni
FROM club_punkty_operacje p
LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = p.id_zamowienia_weryfikujacego
WHERE p.typ = 'polecenie' AND p.data_czas >= TIMESTAMP '2025-10-01'
GROUP BY 1
ORDER BY 1
""",
    "14a_miesiace": f"""
WITH z AS (
    SELECT r.typ_zdarzenia, strftime({LOKALNY}, '%Y-%m') AS miesiac, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
),
m AS (
    SELECT coalesce(miesiac, 'razem') AS miesiac,
           count(*) AS zdarzenia,
           count(typ_naduzycia) AS z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'zamowienie') AS zamowienia,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'zwrot') AS zwroty,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'zwrot') AS zwroty_z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'punkty') AS punkty,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'punkty') AS punkty_z_etykieta
    FROM z
    GROUP BY ROLLUP (miesiac)
)
SELECT miesiac,
       zdarzenia, z_etykieta, round(100 * z_etykieta / zdarzenia, 3) AS stopa_pct,
       zamowienia, zamowienia_z_etykieta, round(100 * zamowienia_z_etykieta / zamowienia, 3) AS stopa_zamowien_pct,
       zwroty, zwroty_z_etykieta, round(100 * zwroty_z_etykieta / zwroty, 3) AS stopa_zwrotow_pct,
       punkty, punkty_z_etykieta, round(100 * punkty_z_etykieta / punkty, 3) AS stopa_punktow_pct
FROM m
ORDER BY miesiac = 'razem', miesiac
""",
    "14b_miesiac_utc": f"""
SELECT count(*) FILTER (WHERE strftime({LOKALNY}, '%Y-%m') <> strftime(data_czas_utc, '%Y-%m'))
           AS zdarzenia_w_innym_miesiacu_wg_utc,
       count(*) FILTER (WHERE data_czas_utc < TIMESTAMP '2024-01-01') AS zdarzenia_2023_wg_utc
FROM ryzyko_zdarzenia
""",
    "15_miesiace_typy": f"""
WITH z AS (
    SELECT strftime({LOKALNY}, '%Y-%m') AS miesiac, e.typ_naduzycia, zam.status_zamowienia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON zam.id_zamowienia = r.id_zrodla AND r.typ_zdarzenia = 'zamowienie'
)
SELECT coalesce(miesiac, 'razem') AS miesiac,
       count(*) FILTER (WHERE typ_naduzycia = 'blik') AS blik,
       count(*) FILTER (WHERE typ_naduzycia = 'karta') AS karta,
       count(*) FILTER (WHERE typ_naduzycia = 'raty') AS raty,
       count(*) FILTER (WHERE typ_naduzycia = 'zwrot') AS zwrot,
       count(*) FILTER (WHERE typ_naduzycia = 'punkty') AS punkty,
       count(*) FILTER (WHERE status_zamowienia = 'chargeback') AS status_chargeback,
       count(*) FILTER (WHERE status_zamowienia = 'wstrzymane') AS status_wstrzymane
FROM z
GROUP BY ROLLUP (miesiac)
ORDER BY miesiac NULLS LAST
""",
    "16a_metody_platnosci": """
SELECT metoda_platnosci,
       strftime(min(data_czas), '%Y-%m-%d') AS pierwsze_zamowienie,
       count(*) AS zamowienia
FROM esklep_zamowienia
GROUP BY 1
ORDER BY 2, 1
""",
    "16b_punkty_kanaly": """
SELECT strftime(data_czas, '%Y-%m') AS miesiac,
       count(*) FILTER (WHERE kanal = 'aplikacja') AS aplikacja,
       count(*) FILTER (WHERE kanal = 'e-sklep') AS esklep,
       count(*) FILTER (WHERE kanal = 'salon') AS salon,
       count(*) AS razem
FROM club_punkty_operacje
WHERE typ <> 'korekta' AND data_czas >= TIMESTAMP '2025-02-01' AND data_czas < TIMESTAMP '2025-08-01'
GROUP BY 1
ORDER BY 1
""",
}


def _liczba(x, miejsca: int | None = None) -> str:
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return "–"
    if isinstance(x, bool):
        return "tak" if x else "nie"
    if isinstance(x, int) or (isinstance(x, float) and miejsca == 0):
        return f"{int(x):,}".replace(",", " ")
    if isinstance(x, float):
        tekst = f"{x:,.{miejsca if miejsca is not None else 3}f}" if miejsca is not None else f"{x:,}"
        return tekst.replace(",", " ").replace(".", ",")
    return str(x)


def tabela_md(df: pd.DataFrame) -> str:
    """Tabela Markdown z liczbami w polskim zapisie (spacja tysięcy, przecinek dziesiętny)."""
    naglowek = "| " + " | ".join(df.columns) + " |"
    linia = "|" + "---|" * len(df.columns)
    wiersze = []
    for _, w in df.iterrows():
        komorki = []
        for wartosc in w.tolist():
            if isinstance(wartosc, float) and not pd.isna(wartosc) and float(wartosc).is_integer():
                komorki.append(_liczba(int(wartosc)))
            else:
                komorki.append(_liczba(wartosc))
        wiersze.append("| " + " | ".join(komorki) + " |")
    return "\n".join([naglowek, linia, *wiersze])


def wykonaj(con) -> dict[str, pd.DataFrame]:
    return {nazwa: con.execute(sql).df() for nazwa, sql in ZAPYTANIA.items()}


def _na_json(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False, date_format="iso"))


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def sprawdziany(con, w: dict[str, pd.DataFrame]) -> dict[str, dict]:
    """Werdykty D1-D13, M1 i M2 z wyników zapytań; progi jak w opisie modułu."""
    zrodla = w["3a_zrodla"]
    etykiety = w["4_etykiety"]
    typy = etykiety[etykiety["typ_naduzycia"] != "razem"]
    strefy = w["7_strefy"].set_index("kolumna")
    platnosci = w["8_platnosci"].set_index("okres")
    pierwsze = w["9a_pierwsze_uzycie"].set_index("porownanie")
    status_konta = w["11_status_konta"].set_index("status_konta_dzis")
    zwroty = w["12_zwroty_przyjecie"]
    odniesienie = zwroty[zwroty["zgloszone"] == "2026-06-01 – 2026-09-22"].iloc[0]
    ostatnie = zwroty[zwroty["zgloszone"] != "2026-06-01 – 2026-09-22"]
    weryfikacja = w["13a_weryfikacja"].set_index("typ")
    miesiace = w["14a_miesiace"]
    typy_mies = w["15_miesiace_typy"]
    mies = typy_mies[typy_mies["miesiac"] != "razem"]
    tabele = w["2_tabele"].set_index("tabela")

    czasy = [k for k in strefy.index if not k.startswith("zwroty")]
    niezgodne_czasy = int(
        sum(
            strefy.loc[k, "pary"]
            - strefy.loc[k, "zgodne_z_lokalnym"]
            - strefy.loc[k, "niezgodne_w_godzinie_ktorej_nie_ma"]
            for k in czasy
        )
    )
    niezgodne_zwroty = int(strefy.filter(like="zwroty", axis=0).eval("pary - zgodne_z_lokalnym").sum())
    mediany = platnosci.loc[["zima (UTC+1)", "lato (UTC+2)"], "odstep_mediana_s"]
    karty = pierwsze.loc["karty_platnicze.pierwsze_uzycie wobec pierwszej płatności kartą"]
    urz_wszystko = pierwsze.loc["urzadzenia.pierwsze_widziane wobec pierwszego zamówienia, operacji albo zdarzenia"]
    urz_zam = pierwsze.loc["urzadzenia.pierwsze_widziane wobec pierwszego zamówienia"]
    konta = pierwsze.loc["esklep_konta.data_zalozenia wobec dnia pierwszego zamówienia"]
    dzis_zablokowane = status_konta.loc[["usuniete", "zablokowane"]]
    weryf = weryfikacja.loc[["opinia", "polecenie"], "transakcja_po_operacji_pct"]
    suma_zdarzen = int(miesiace.loc[miesiace["miesiac"] != "razem", "zdarzenia"].sum())
    suma_etykiet = int(miesiace.loc[miesiace["miesiac"] != "razem", "z_etykieta"].sum())
    rozne_m2 = mies[mies["karta"] != mies["status_chargeback"]]
    wstrzymane_poza = mies[(mies["status_wstrzymane"] > 0) & (mies["miesiac"] != "2026-09")]

    wynik = {
        "D1": {
            "obalil": bool(
                (tabele.loc["ryzyko_zdarzenia", "wiersze"] != tabele.loc["ryzyko_zdarzenia", "rozne_klucze"])
                or zrodla["zdarzenia_bez_zrodla"].sum() > 0
                or zrodla["zrodla_z_kilkoma_zdarzeniami"].sum() > 0
            ),
        },
        "D2": {
            "obalil": bool(
                zrodla["zrodla_w_zakresie_bez_zdarzenia"].sum() > 0 or zrodla["zdarzenia_spoza_zakresu"].sum() > 0
            ),
        },
        "D3": {
            "obalil": bool(
                (typy["etykiety"] != typy["rozne_zdarzenia"]).any()
                or (typy["etykiety"] != typy["ze_zdarzeniem"]).any()
                or typy["zrodlo_etykiety"].str.contains(",").any()
                or typy["typ_zdarzenia"].str.contains(",").any()
            ),
        },
        "D4": {
            "niezgodne_czasy_poza_godzina_ktorej_nie_ma": niezgodne_czasy,
            "niezgodne_dni_zwrotow": niezgodne_zwroty,
        },
        "D5": {
            "mediana_zima_s": float(mediany.iloc[0]),
            "mediana_lato_s": float(mediany.iloc[1]),
            "po_zamowieniu": int(platnosci["po_zamowieniu"].sum()),
        },
        "D6": {"rozne": int(karty["wiersze_z_uzyciem"] - karty["rowne"])},
        "D7": {"pozniej": int(urz_wszystko["pozniej"]), "rowne_pierwszemu_zamowieniu": int(urz_zam["rowne"])},
        "D8": {"konta_zalozone_po_pierwszym_zamowieniu": int(konta["pozniej"])},
        "D9": {"najkrotsze_opoznienie_dni": int(etykiety["dni_min"].min())},
        "D10": {"miesiace_z_wstrzymanymi_poza_2026_09": int(len(wstrzymane_poza))},
        "D11": {
            "przepuszczone": int(dzis_zablokowane["przepuszczone_przez_reguly"].sum()),
            "zamowienia_zrealizowane": int(dzis_zablokowane["zamowienia_zrealizowane"].sum()),
        },
        "D12": {
            "najszybciej_w_odniesieniu_dni": int(odniesienie["dni_min"]),
            "najszybciej_w_ostatnich_8_dniach_dni": int(ostatnie["dni_min"].min()),
        },
        "D13": {"opinia_pct": float(weryf["opinia"]), "polecenie_pct": float(weryf["polecenie"])},
        "M1": {
            "suma_zdarzen": suma_zdarzen,
            "wiersze_zdarzen": int(con.execute("SELECT count(*) FROM ryzyko_zdarzenia").fetchone()[0]),
            "suma_etykiet": suma_etykiet,
            "wiersze_etykiet": int(con.execute("SELECT count(*) FROM ryzyko_etykiety").fetchone()[0]),
        },
        "M2": {"miesiace": int(len(mies)), "miesiace_z_roznica": int(len(rozne_m2))},
    }
    wynik["D4"]["obalil"] = niezgodne_czasy > 0 or niezgodne_zwroty > 0
    wynik["D5"]["obalil"] = abs(mediany.iloc[0] - mediany.iloc[1]) >= 1800 or wynik["D5"]["po_zamowieniu"] > 0
    wynik["D6"]["obalil"] = wynik["D6"]["rozne"] > 0
    wynik["D7"]["obalil"] = wynik["D7"]["pozniej"] > 0 or wynik["D7"]["rowne_pierwszemu_zamowieniu"] == 0
    wynik["D8"]["obalil"] = wynik["D8"]["konta_zalozone_po_pierwszym_zamowieniu"] > 0
    wynik["D9"]["obalil"] = wynik["D9"]["najkrotsze_opoznienie_dni"] < 0
    wynik["D10"]["obalil"] = wynik["D10"]["miesiace_z_wstrzymanymi_poza_2026_09"] > 0
    wynik["D11"]["obalil"] = wynik["D11"]["przepuszczone"] == 0 and wynik["D11"]["zamowienia_zrealizowane"] == 0
    wynik["D12"]["obalil"] = (
        wynik["D12"]["najszybciej_w_ostatnich_8_dniach_dni"] < wynik["D12"]["najszybciej_w_odniesieniu_dni"]
    )
    wynik["D13"]["obalil_opinia"] = wynik["D13"]["opinia_pct"] > 1
    wynik["D13"]["obalil_polecenie"] = wynik["D13"]["polecenie_pct"] > 1
    wynik["M1"]["obalil"] = (
        suma_zdarzen != wynik["M1"]["wiersze_zdarzen"] or suma_etykiet != wynik["M1"]["wiersze_etykiet"]
    )
    wynik["M2"]["obalil"] = wynik["M2"]["miesiace_z_roznica"] > 0
    for nazwa, s in wynik.items():
        for klucz in [k for k in s if k.startswith("obalil")]:
            s[klucz.replace("obalil", "werdykt")] = _werdykt(bool(s[klucz]))
            s[klucz] = bool(s[klucz])
    return wynik


# Paleta i kolory tła z palety referencyjnej skilla dataviz (tryb jasny); jedna seria na panel, więc jeden kolor.
SERIA, POWIERZCHNIA = "#2a78d6", "#fcfcfb"
TEKST, TEKST_2, TEKST_WYCISZONY, SIATKA, OS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
PANELE = (
    ("stopa_pct", "Wszystkie zdarzenia"),
    ("stopa_zamowien_pct", "Zamówienia e-sklepu (etykiety: blik, karta, raty)"),
    ("stopa_zwrotow_pct", "Zwroty e-sklepu (etykieta: zwrot)"),
    ("stopa_punktow_pct", "Operacje punktowe Club (etykieta: punkty)"),
)


def _procent(x: float, _pos=None, miejsca: int = 2) -> str:
    return f"{x:.{miejsca}f}".replace(".", ",") + "%"


def rysuj(miesiace: pd.DataFrame, sciezka: Path) -> None:
    """Cztery panele (małe wielokrotności) z własną skalą osi Y, bo stopy różnią się kilkukrotnie między typami."""
    m = miesiace[miesiace["miesiac"] != "razem"].reset_index(drop=True)
    x = list(range(len(m)))
    plt.rcParams.update(
        {
            "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
            "svg.fonttype": "none",
            "svg.hashsalt": "c2_dane",
            "axes.edgecolor": OS,
            "axes.labelcolor": TEKST_2,
            "xtick.color": TEKST_WYCISZONY,
            "ytick.color": TEKST_WYCISZONY,
        }
    )
    fig, osie = plt.subplots(2, 2, figsize=(11, 7.2), sharex=True, facecolor=POWIERZCHNIA)
    for os_, (kolumna, tytul) in zip(osie.flat, PANELE):
        y = m[kolumna].astype(float).tolist()
        os_.set_facecolor(POWIERZCHNIA)
        os_.plot(x, y, color=SERIA, linewidth=1.6, solid_joinstyle="round", solid_capstyle="round", zorder=3)
        # Etykiety tylko na pierwszym i ostatnim miesiącu; pozostałe wartości są w tabeli 14a raportu.
        for i, przesuniecie, wyrownanie in ((0, (4, 10), "left"), (len(y) - 1, (-6, 10), "right")):
            os_.scatter([x[i]], [y[i]], s=36, color=SERIA, edgecolors=POWIERZCHNIA, linewidths=1.5, zorder=4)
            os_.annotate(
                f"{m['miesiac'].iloc[i]}: {_procent(y[i], miejsca=3)}",
                (x[i], y[i]),
                xytext=przesuniecie,
                textcoords="offset points",
                ha=wyrownanie,
                fontsize=9,
                color=TEKST_2,
            )
        os_.set_title(tytul, loc="left", fontsize=11, color=TEKST, pad=10)
        os_.set_ylim(0, max(y) * 1.25)
        os_.yaxis.set_major_formatter(FuncFormatter(_procent))
        os_.grid(axis="y", color=SIATKA, linewidth=0.75)
        os_.set_axisbelow(True)
        for strona in ("top", "right", "left"):
            os_.spines[strona].set_visible(False)
        os_.tick_params(axis="both", length=0, labelsize=9)
        os_.set_xticks(x[::6], m["miesiac"].iloc[::6], rotation=0)
    for os_ in osie[:, 0]:
        os_.set_ylabel("% zdarzeń miesiąca z etykietą", fontsize=9)
    fig.suptitle(
        "Obserwowana stopa nadużyć: odsetek zdarzeń miesiąca, które mają etykietę w ryzyko_etykiety",
        x=0.01,
        ha="left",
        fontsize=13,
        color=TEKST,
    )
    fig.text(
        0.01,
        0.01,
        "Miesiąc zdarzenia w czasie lokalnym (Europe/Warsaw), 2024-01 – 2026-09. Liczone są tylko etykiety,"
        " które dotarły do eksportu 2026-09-30.\nKażdy panel ma własną skalę osi Y."
        " Liczby: docs/c2_dane.md, tabela 14a; kod: api/api/ai/fraud_model/evals/c2_dane.py.",
        fontsize=8.5,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.95), h_pad=2.5)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="svg", facecolor=POWIERZCHNIA, metadata={"Date": None})
    plt.close(fig)


def main() -> None:
    con = polacz()
    wyniki = wykonaj(con)
    werdykty = sprawdziany(con, wyniki)
    zapis = {"sprawdziany": werdykty, **{nazwa: _na_json(df) for nazwa, df in wyniki.items()}}
    SCIEZKA_WYNIKOW.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    rysuj(wyniki["14a_miesiace"], SCIEZKA_WYKRESU)
    for nazwa, df in wyniki.items():
        print(f"\n### {nazwa}\n")
        print(tabela_md(df))
    print("\n### sprawdziany\n")
    for nazwa, s in werdykty.items():
        print(f"- {nazwa}: {s}")
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}\nWykres: {SCIEZKA_WYKRESU}")


if __name__ == "__main__":
    main()
