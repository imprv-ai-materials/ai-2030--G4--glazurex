-- Zdarzenia ryzyka od 2024-01-01 (czas lokalny) z polami znanymi w chwili decyzji. zapis.py zapisuje wynik jako
-- tabelę tymczasową cz_zdarzenia, z której korzystają pozostałe zapytania. Opisy kolumn: katalog.yaml.
--
-- Chwila zdarzenia: `data_czas_utc` jest w UTC, a reszta bazy w czasie lokalnym Europe/Warsaw, więc przeliczamy ją na
-- czas lokalny i w nim liczymy wszystkie okna. „Przed zdarzeniem” znaczy: czas < czas_lokalny. Najwcześniejsze
-- zdarzenie ma 2023-12-31 23:10 UTC, czyli 2024-01-01 00:10 czasu lokalnego, więc filtr dat stoi na czasie lokalnym.
--
-- Konto zdarzenia (`konto`): konto e-sklepu przy zamówieniu i zwrocie, członek Club przy operacji punktowej. Przy
-- operacji punktowej `ryzyko_zdarzenia.id_konta` to dzisiejsze konto e-sklepu członka (stan na eksport; część operacji
-- wskazuje konto założone później niż operacja, docs/c2_cechy.md), więc tej kolumny tam nie używamy.
--
-- Nie czytamy kolumn z decyzją o zdarzeniu ani z tym, co stało się po nim: reguły trafione, decyzja reguł, przegląd
-- i decyzja analityka, etykiety, status zamówienia i konta.
SELECT r.id_zdarzenia,
       timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS czas_lokalny,
       r.typ_zdarzenia,
       CASE WHEN r.typ_zdarzenia = 'punkty' THEN o.typ ELSE r.typ_zdarzenia END AS rodzaj_zdarzenia,
       CASE WHEN r.typ_zdarzenia = 'punkty' THEN r.id_czlonka ELSE r.id_konta END AS konto,
       r.id_czlonka,
       r.id_zrodla,
       r.id_urzadzenia,
       r.id_adresu_dostawy,
       r.kwota_pln,
       r.metoda_platnosci
FROM ryzyko_zdarzenia r
LEFT JOIN club_punkty_operacje o
       ON r.typ_zdarzenia = 'punkty'
      AND o.id_operacji = r.id_zrodla
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2024-01-01 00:00:00'
