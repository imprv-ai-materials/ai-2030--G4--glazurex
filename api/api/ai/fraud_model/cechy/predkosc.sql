-- Prędkość: ile czegoś było na urządzeniu albo koncie w krótkim oknie przed zdarzeniem (tabela tymczasowa
-- cz_predkosc). Okno to [chwila − okno, chwila) w czasie lokalnym: granica dolna należy do okna, sama chwila zdarzenia
-- już nie, więc samo zdarzenie i to, co stało się w tej samej sekundzie, się nie liczy. Wyjątek to próby płatności za
-- samo zamówienie: są wcześniejsze niż zapis zamówienia, więc należą do okna (proby_platnosci.sql).
--
-- Cecha jest pusta, gdy nie ma sensu: cechy urządzenia przy zdarzeniu bez urządzenia, karty przy operacji punktowej.
WITH zamowienia_urzadzenia AS (
    SELECT z.id_zdarzenia,
           count(*) FILTER (WHERE d.czas >= z.czas_lokalny - INTERVAL 1 HOUR) AS w_1h,
           count(*) AS w_24h
    FROM cz_zdarzenia z
    JOIN cz_dziennik d
      ON d.id_urzadzenia = z.id_urzadzenia
     AND d.rodzaj = 'zamowienie'
     AND d.czas >= z.czas_lokalny - INTERVAL 24 HOUR
     AND d.czas < z.czas_lokalny
    GROUP BY z.id_zdarzenia
),
-- konta e-sklepu z zamówień i zwrotów z urządzenia w 7 dniach przed zdarzeniem i konto samego zdarzenia, gdy zdarzenie
-- jest zamówieniem albo zwrotem (operacja punktowa nie ma konta e-sklepu, zdarzenia.sql)
konta_urzadzenia AS (
    SELECT id_zdarzenia, count(DISTINCT konto) AS konta
    FROM (
        SELECT z.id_zdarzenia, d.konto
        FROM cz_zdarzenia z
        JOIN cz_dziennik d
          ON d.id_urzadzenia = z.id_urzadzenia
         AND d.rodzaj IN ('zamowienie', 'zwrot')
         AND d.czas >= z.czas_lokalny - INTERVAL 7 DAY
         AND d.czas < z.czas_lokalny
        UNION ALL
        SELECT z.id_zdarzenia, z.konto
        FROM cz_zdarzenia z
        WHERE z.typ_zdarzenia IN ('zamowienie', 'zwrot')
    )
    GROUP BY id_zdarzenia
),
-- każda próba, także zablokowana (kod 59): kartę podaje klient, więc to nie jest ślad decyzji
karty_konta AS (
    SELECT z.id_zdarzenia, count(DISTINCT p.id_karty) AS karty
    FROM cz_zdarzenia z
    JOIN cz_proby_platnosci p
      ON p.konto = z.konto
     AND p.czas >= z.czas_lokalny - INTERVAL 24 HOUR
     AND p.czas < z.czas_lokalny
     AND (p.czas_zamowienia < z.czas_lokalny OR p.id_zamowienia = z.id_zrodla)
    WHERE z.typ_zdarzenia IN ('zamowienie', 'zwrot')
    GROUP BY z.id_zdarzenia
),
-- odmowy banku: bez kodu 59, którym bramka zapisuje blokadę reguł
odmowy_urzadzenia AS (
    SELECT z.id_zdarzenia, count(*) AS odmowy
    FROM cz_zdarzenia z
    JOIN cz_proby_platnosci p
      ON p.id_urzadzenia = z.id_urzadzenia
     AND p.czas >= z.czas_lokalny - INTERVAL 60 MINUTE
     AND p.czas < z.czas_lokalny
     AND (p.czas_zamowienia < z.czas_lokalny OR p.id_zamowienia = z.id_zrodla)
    WHERE p.wynik = 'odmowa'
      AND p.kod_odmowy IS DISTINCT FROM '59'
    GROUP BY z.id_zdarzenia
)
SELECT z.id_zdarzenia,
       CASE WHEN z.id_urzadzenia IS NOT NULL THEN coalesce(zu.w_1h, 0) END AS zamowienia_urzadzenia_1h,
       CASE WHEN z.id_urzadzenia IS NOT NULL THEN coalesce(zu.w_24h, 0) END AS zamowienia_urzadzenia_24h,
       CASE WHEN z.id_urzadzenia IS NOT NULL THEN coalesce(ku.konta, 0) END AS konta_urzadzenia_7d,
       CASE WHEN z.typ_zdarzenia IN ('zamowienie', 'zwrot') THEN coalesce(kk.karty, 0) END AS karty_konta_24h,
       CASE WHEN z.id_urzadzenia IS NOT NULL THEN coalesce(ou.odmowy, 0) END AS odmowy_urzadzenia_60min
FROM cz_zdarzenia z
LEFT JOIN zamowienia_urzadzenia zu USING (id_zdarzenia)
LEFT JOIN konta_urzadzenia ku USING (id_zdarzenia)
LEFT JOIN karty_konta kk USING (id_zdarzenia)
LEFT JOIN odmowy_urzadzenia ou USING (id_zdarzenia)
