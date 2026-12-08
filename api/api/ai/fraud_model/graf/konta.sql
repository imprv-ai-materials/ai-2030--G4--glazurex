-- Węzły kont grafu (tabela tymczasowa gr_konta): dzień założenia, telefon i dzień pierwszej etykiety nadużycia.
--
-- Konto e-sklepu: założenie jak w gr_konto_czlonka (wcześniejszy z dni: kartoteka albo pierwsze zamówienie).
-- Członek Club bez konta: wcześniejszy z dni: rejestracja w Club albo pierwsza operacja punktowa.
-- Telefon (`esklep_konta.telefon_hash`) jest stanem na eksport i nie ma historii zmian (docs/c2_dane.md, W4).
-- `pierwsza_etykieta`: najwcześniejsza `data_etykiety` wśród zdarzeń tego konta grafu. Cecha „sąsiedzi z etykietą”
-- porównuje ją z dniem zdarzenia (`pierwsza_etykieta` < dzień zdarzenia), więc etykiety z dnia zdarzenia i późniejsze
-- się nie liczą.
WITH pierwsze_zamowienie AS (
    SELECT id_konta, min(data_czas)::DATE AS dzien
    FROM esklep_zamowienia
    GROUP BY id_konta
),
pierwsza_operacja AS (
    SELECT id_czlonka, min(data_czas)::DATE AS dzien
    FROM club_punkty_operacje
    GROUP BY id_czlonka
),
konta AS (
    SELECT k.id_konta AS konto,
           'konto_esklepu' AS rodzaj_konta,
           least(k.data_zalozenia, coalesce(p.dzien, k.data_zalozenia)) AS zalozenie,
           k.telefon_hash
    FROM esklep_konta k
    LEFT JOIN pierwsze_zamowienie p USING (id_konta)
    UNION ALL
    SELECT c.id_czlonka,
           'czlonek_club',
           least(c.data_rejestracji, coalesce(o.dzien, c.data_rejestracji)),
           NULL
    FROM club_czlonkowie c
    LEFT JOIN pierwsza_operacja o USING (id_czlonka)
),
etykiety AS (
    SELECT z.konto, min(e.data_etykiety) AS pierwsza_etykieta
    FROM ryzyko_etykiety e
    JOIN gr_zdarzenia z USING (id_zdarzenia)
    GROUP BY z.konto
)
SELECT k.konto, k.rodzaj_konta, k.zalozenie, k.telefon_hash, e.pierwsza_etykieta
FROM konta k
LEFT JOIN etykiety e USING (konto)
