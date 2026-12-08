-- Krawędzie grafu: każde użycie obiektu przez konto z chwilą użycia (tabela tymczasowa gr_uzycia).
--
-- Wiersz = konto grafu użyło obiektu w chwili `czas` (czas lokalny). Obiekt ma przedrostek rodzaju, bo skróty kart
-- i telefonów mają ten sam zapis:
--   urzadzenie:  urządzenie zamówienia (od 2023-01-01), zwrotu i operacji punktowej (od 2024-01-01);
--   karta:       próba płatności kartą za zamówienie konta (`platnosci`, od 2024-01-01), także odrzucona, bo kartę
--                podaje klient; próba jest zawsze przed zapisem zamówienia (docs/c2_dane.md, D5);
--   adres:       adres dostawy i adres rozliczeniowy zamówienia (dom, firma);
--   paczkomat:   adres dostawy albo rozliczeniowy typu paczkomat (krawędź żyje 7 dni, nie 30);
--   telefon:     telefon konta e-sklepu przy każdej jego aktywności (zamówienie, zwrot, operacja punktowa) i w dniu
--                założenia konta (00:00); telefon to stan na eksport (gr_konta).
-- `poz`: miejsce zdarzenia ryzyka, do którego należy użycie (gr_zdarzenia), albo NULL dla użyć, które nie są
-- zdarzeniem (próby płatności, zamówienia z 2023 roku, założenie konta). Chwila użycia należącego do zdarzenia to
-- chwila zdarzenia, także przy zamówieniach z godziny zmiany czasu, której nie ma (docs/c2_dane.md, D4).
WITH zam AS (
    SELECT z.id_zamowienia,
           z.id_konta AS konto,
           coalesce(g.czas, z.data_czas) AS czas,
           g.poz,
           z.id_urzadzenia,
           z.id_adresu_dostawy,
           z.id_adresu_rozliczeniowego
    FROM esklep_zamowienia z
    LEFT JOIN gr_zdarzenia g
           ON g.typ_zdarzenia = 'zamowienie'
          AND g.id_zrodla = z.id_zamowienia
),
aktywnosc AS (
    SELECT czas, konto, poz, 'zamowienie' AS zrodlo FROM zam
    UNION ALL
    SELECT czas, konto, poz, typ_zdarzenia FROM gr_zdarzenia WHERE typ_zdarzenia IN ('zwrot', 'punkty')
),
adresy AS (
    SELECT czas, konto, poz, id_adresu_dostawy AS id_adresu FROM zam WHERE id_adresu_dostawy IS NOT NULL
    UNION
    SELECT czas, konto, poz, id_adresu_rozliczeniowego FROM zam WHERE id_adresu_rozliczeniowego IS NOT NULL
)
SELECT czas, konto, 'urzadzenie:' || id_urzadzenia AS obiekt, 'urzadzenie' AS rodzaj_obiektu, poz,
       'zamowienie' AS zrodlo
FROM zam
WHERE id_urzadzenia IS NOT NULL
UNION ALL
SELECT czas, konto, 'urzadzenie:' || id_urzadzenia, 'urzadzenie', poz, typ_zdarzenia
FROM gr_zdarzenia
WHERE typ_zdarzenia IN ('zwrot', 'punkty') AND id_urzadzenia IS NOT NULL
UNION ALL
SELECT a.czas,
       a.konto,
       CASE WHEN ad.typ = 'paczkomat' THEN 'paczkomat:' ELSE 'adres:' END || a.id_adresu,
       CASE WHEN ad.typ = 'paczkomat' THEN 'paczkomat' ELSE 'adres' END,
       a.poz,
       'zamowienie'
FROM adresy a
JOIN esklep_adresy ad USING (id_adresu)
UNION ALL
SELECT p.data_czas, z.id_konta, 'karta:' || p.id_karty, 'karta', NULL, 'platnosc'
FROM platnosci p
JOIN esklep_zamowienia z USING (id_zamowienia)
WHERE p.id_karty IS NOT NULL
UNION ALL
SELECT a.czas, a.konto, 'telefon:' || k.telefon_hash, 'telefon', a.poz, a.zrodlo
FROM aktywnosc a
JOIN gr_konta k ON k.konto = a.konto
WHERE k.telefon_hash IS NOT NULL
UNION ALL
SELECT zalozenie::TIMESTAMP, konto, 'telefon:' || telefon_hash, 'telefon', NULL, 'zalozenie_konta'
FROM gr_konta
WHERE telefon_hash IS NOT NULL
