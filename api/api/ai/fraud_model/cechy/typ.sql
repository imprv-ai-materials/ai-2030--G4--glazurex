-- Cechy ważne dla jednego typu nadużycia (tabela tymczasowa cz_typ): zwroty konta, polecenia bez weryfikacji, wymiany
-- punktów. Okna jak w predkosc.sql: [chwila − okno, chwila) w czasie lokalnym.
--
-- Polecenia. Zamówienie weryfikujące polecenie przychodzi zwykle po poleceniu (docs/c2_dane.md, sprawdzian D13), więc
-- w chwili samego polecenia prawie nigdy go jeszcze nie ma i „polecenie bez zamówienia weryfikującego” nie jest znane
-- w chwili decyzji. Znane jest co innego: ile wcześniejszych poleceń członka nadal nie ma weryfikacji, choć minęło już
-- tyle czasu, że powinna była przyjść. W 2025 roku weryfikacja przychodziła najpóźniej po 45,63 dnia (docs/c2_cechy.md),
-- więc liczymy polecenia złożone co najmniej 46 dni przed zdarzeniem, których transakcja weryfikująca
-- (`id_zamowienia_weryfikujacego`) nie istnieje albo jest późniejsza niż zdarzenie. Weryfikacja sprzed zdarzenia też
-- się liczy, nawet jeśli była przed samym poleceniem.
WITH zwroty_konta AS (
    SELECT z.id_zdarzenia, count(*) AS zwroty
    FROM cz_zdarzenia z
    JOIN cz_dziennik d
      ON d.konto = z.konto
     AND d.rodzaj = 'zwrot'
     AND d.czas >= z.czas_lokalny - INTERVAL 90 DAY
     AND d.czas < z.czas_lokalny
    WHERE z.typ_zdarzenia IN ('zamowienie', 'zwrot')
    GROUP BY z.id_zdarzenia
),
wymiany_czlonka AS (
    SELECT z.id_zdarzenia, count(*) AS wymiany
    FROM cz_zdarzenia z
    JOIN cz_dziennik d
      ON d.konto = z.id_czlonka
     AND d.rodzaj = 'wymiana'
     AND d.czas >= z.czas_lokalny - INTERVAL 24 HOUR
     AND d.czas < z.czas_lokalny
    GROUP BY z.id_zdarzenia
),
polecenia AS (
    SELECT d.konto AS id_czlonka, d.czas, t.data_czas AS czas_weryfikacji
    FROM cz_dziennik d
    JOIN club_punkty_operacje o ON o.id_operacji = d.id_zrodla
    LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
    WHERE d.rodzaj = 'polecenie'
),
polecenia_bez_weryfikacji AS (
    SELECT z.id_zdarzenia, count(*) AS polecenia
    FROM cz_zdarzenia z
    JOIN polecenia p
      ON p.id_czlonka = z.id_czlonka
     AND p.czas < z.czas_lokalny - INTERVAL 46 DAY
    WHERE p.czas_weryfikacji IS NULL
       OR p.czas_weryfikacji >= z.czas_lokalny
    GROUP BY z.id_zdarzenia
)
SELECT z.id_zdarzenia,
       CASE WHEN z.typ_zdarzenia IN ('zamowienie', 'zwrot') THEN coalesce(zk.zwroty, 0) END AS zwroty_konta_90d,
       CASE WHEN z.id_czlonka IS NOT NULL THEN coalesce(pb.polecenia, 0) END AS polecenia_czlonka_bez_weryfikacji,
       CASE WHEN z.id_czlonka IS NOT NULL THEN coalesce(wc.wymiany, 0) END AS wymiany_punktow_czlonka_24h
FROM cz_zdarzenia z
LEFT JOIN zwroty_konta zk USING (id_zdarzenia)
LEFT JOIN polecenia_bez_weryfikacji pb USING (id_zdarzenia)
LEFT JOIN wymiany_czlonka wc USING (id_zdarzenia)
