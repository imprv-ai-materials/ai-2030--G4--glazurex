-- RFM członków Glazurex Club na dzień migawki $t0 (DATE).
--
-- Migawka obejmuje cały dzień t0, a okno to 24 miesiące kalendarzowe kończące się w dniu t0:
-- od (t0 + 1 dzień - 24 miesiące) 00:00 włącznie do (t0 + 1 dzień) 00:00 wyłącznie.
-- Dla t0 = 2026-09-30 okno to 2024-10-01 00:00:00 - 2026-09-30 23:59:59.
--
-- Jeden wiersz na członka z co najmniej jedną transakcją w oknie:
--   r_dni         dni od dnia ostatniej transakcji do t0 (0 = kupił w dniu t0)
--   f_transakcje  liczba transakcji w oknie (paragony z kartą Club i zamówienia e-sklepu); transakcja zwrócona też się
--                 liczy, bo klient przyszedł i kupił
--   m_netto_pln   wartość netto transakcji z okna minus wartość netto ich zwrotów zgłoszonych do dnia t0
--
-- Zwroty łączymy z transakcją po id_transakcji, więc odejmujemy tylko zwroty zakupów z okna. Zwrot zgłoszony po t0
-- jeszcze nie był znany w dniu migawki i go nie odejmujemy. Stan na eksport (statusy, salda, zgody) nie jest tu użyty.
WITH parametry AS (
    SELECT CAST($t0 AS DATE) AS t0,
           CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS poczatek_okna,
           CAST($t0 AS DATE) + INTERVAL 1 DAY AS koniec_okna
),
transakcje AS (
    SELECT t.id_transakcji, t.id_czlonka, t.data_czas, t.wartosc_netto
    FROM sprzedaz_transakcje t
    CROSS JOIN parametry p
    WHERE t.data_czas >= p.poczatek_okna
      AND t.data_czas < p.koniec_okna
),
-- Najpierw sumujemy zwroty na transakcję, żeby kilka zwrotów jednej transakcji nie powieliło jej w liczeniu F.
zwroty_transakcji AS (
    SELECT z.id_transakcji, sum(z.wartosc_netto) AS wartosc_netto_zwrotu, count(*) AS liczba_zwrotow
    FROM zwroty z
    CROSS JOIN parametry p
    WHERE z.data_zgloszenia <= p.t0
      AND z.id_transakcji IS NOT NULL
    GROUP BY z.id_transakcji
),
na_czlonka AS (
    SELECT t.id_czlonka,
           max(t.data_czas) AS ostatnia_transakcja,
           count(*) AS f_transakcje,
           sum(t.wartosc_netto) AS sprzedaz_netto_pln,
           coalesce(sum(z.wartosc_netto_zwrotu), 0) AS zwroty_netto_pln,
           coalesce(sum(z.liczba_zwrotow), 0) AS liczba_zwrotow
    FROM transakcje t
    LEFT JOIN zwroty_transakcji z USING (id_transakcji)
    GROUP BY t.id_czlonka
)
SELECT p.t0,
       c.id_czlonka,
       date_diff('day', c.ostatnia_transakcja::DATE, p.t0) AS r_dni,
       c.f_transakcje,
       round(c.sprzedaz_netto_pln - c.zwroty_netto_pln, 2) AS m_netto_pln,
       c.ostatnia_transakcja,
       round(c.sprzedaz_netto_pln, 2) AS sprzedaz_netto_pln,
       round(c.zwroty_netto_pln, 2) AS zwroty_netto_pln,
       c.liczba_zwrotow
FROM na_czlonka c
CROSS JOIN parametry p
