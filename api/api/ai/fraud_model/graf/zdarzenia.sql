-- Zdarzenia ryzyka z kontem grafu i kolejnością przetwarzania (tabela tymczasowa gr_zdarzenia).
--
-- Chwila zdarzenia to `data_czas_utc` przeliczona na czas lokalny Europe/Warsaw (CLAUDE.md, „Czas”).
-- Konto grafu: konto e-sklepu przy zamówieniu i zwrocie; przy operacji punktowej konto e-sklepu członka, jeśli już
-- istniało w dniu operacji (gr_konto_czlonka), a inaczej sam członek Club (`id_czlonka`). Kolumny
-- `ryzyko_zdarzenia.id_konta` przy operacji punktowej nie używamy, bo to dzisiejsze konto członka (stan na eksport).
-- `poz` to miejsce zdarzenia w kolejności (czas, id_zdarzenia), w której graf przetwarza zdarzenia.
-- Nie czytamy decyzji o zdarzeniu (reguły, analityk), statusów ani etykiet.
WITH z AS (
    SELECT r.*, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS czas
    FROM ryzyko_zdarzenia r
)
SELECT z.id_zdarzenia,
       z.czas,
       z.typ_zdarzenia,
       z.id_zrodla,
       CASE WHEN z.typ_zdarzenia <> 'punkty' THEN z.id_konta
            WHEN kc.zalozenie <= z.czas::DATE THEN kc.id_konta
            ELSE z.id_czlonka END AS konto,
       z.id_urzadzenia,
       z.id_karty,
       row_number() OVER (ORDER BY z.czas, z.id_zdarzenia) - 1 AS poz
FROM z
LEFT JOIN gr_konto_czlonka kc
       ON z.typ_zdarzenia = 'punkty'
      AND kc.id_czlonka = z.id_czlonka
