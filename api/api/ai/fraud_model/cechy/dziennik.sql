-- Dziennik aktywności kont i urządzeń (tabela tymczasowa cz_dziennik): z niego liczymy prędkość i historię konta.
-- Jeden wiersz to zamówienie e-sklepu, zwrot e-sklepu albo operacja punktowa Club (bez korekt) z chwilą w czasie
-- lokalnym, kontem (jak w zdarzenia.sql), urządzeniem, kwotą i adresem dostawy.
--
-- Od 2024-01-01 dziennik to same zdarzenia z cz_zdarzenia, więc chwila wiersza jest dokładnie chwilą zdarzenia.
-- Zdarzeń ryzyka sprzed 2024 nie ma, a sprzedaż zaczyna się 2023-01-01, więc historię kont e-sklepu uzupełniamy
-- rokiem 2023: zamówieniami z `esklep_zamowienia` (data_czas lokalny) i zwrotami e-sklepu z `zwroty`. Zwrot ma tylko
-- dzień zgłoszenia, więc jego chwila to północ tego dnia, a urządzenia nie ma. Operacje punktowe zaczynają się
-- 2024-01-01, więc historia członka Club zaczyna się w tym dniu.
SELECT z.czas_lokalny AS czas,
       z.rodzaj_zdarzenia AS rodzaj,
       z.konto,
       z.id_urzadzenia,
       z.id_zrodla,
       z.kwota_pln,
       z.id_adresu_dostawy
FROM cz_zdarzenia z

UNION ALL

SELECT zm.data_czas, 'zamowienie', zm.id_konta, zm.id_urzadzenia, zm.id_zamowienia, zm.wartosc_brutto,
       zm.id_adresu_dostawy
FROM esklep_zamowienia zm
WHERE zm.data_czas < TIMESTAMP '2024-01-01 00:00:00'

UNION ALL

-- kwota zwrotu brutto jak w ryzyko_zdarzenia: wartość netto razy 1,23
SELECT zw.data_zgloszenia::TIMESTAMP, 'zwrot', zm.id_konta, NULL, zw.id_zwrotu, round(zw.wartosc_netto * 1.23, 2), NULL
FROM zwroty zw
JOIN esklep_zamowienia zm ON zm.id_zamowienia = zw.id_zamowienia
WHERE zw.kanal = 'e-sklep'
  AND zw.data_zgloszenia < DATE '2024-01-01'
