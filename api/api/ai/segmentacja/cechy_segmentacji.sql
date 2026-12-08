-- Cechy członków Glazurex Club do segmentacji na dzień migawki $t0 (DATE). Każdą cechę opisuje cechy.yaml obok.
--
-- Okno jest to samo co w rfm.sql: 24 miesiące kalendarzowe kończące się w dniu t0, od (t0 + 1 dzień - 24 miesiące)
-- 00:00 włącznie do (t0 + 1 dzień) 00:00 wyłącznie. Jeden wiersz na członka z co najmniej jedną transakcją w oknie,
-- bez kont technicznych (tabela konta_techniczne: kasy salonów, a nie klienci).
--
-- 12 cech do grupowania:
--   log_r_dni, log_f_transakcje, log_m_netto_pln  ln(1 + x) z R, F i M liczonych dokładnie jak w rfm.sql
--   udzial_esklepu                                wartość netto zamówień e-sklepu / wartość netto wszystkich zakupów
--   udzial_<kategoria>, 6 kategorii               wartość netto pozycji kategorii / wartość netto wszystkich pozycji;
--                                                 meble pomijamy, bo ich udział to 1 minus suma sześciu udziałów
--   stopa_zwrotow                                 wartość netto zwrotów zgłoszonych do t0 / wartość netto zakupów
--   udzial_transakcji_z_promocja                  transakcje z kodem promocji / wszystkie transakcje
-- Udziały wartości liczymy od zakupów przed zwrotami, bo zwrot nie ma pozycji ani kategorii. Kategoria pochodzi
-- z pozycji sprzedaży, czyli z kartoteki w dniu sprzedaży, więc nie zagląda w przyszłość. Udziały kategorii dzielimy
-- przez sumę wartości pozycji, a nie przez wartość transakcji: obie są równe co do 1e-11 zł, ale tylko suma pozycji
-- liczona w tym samym przebiegu co licznik gwarantuje udział nie większy niż 1 (docs/c1_cechy.md, sprawdzian 3).
--
-- 2 cechy opisowe z kartoteki Club, które nie wchodzą do grupowania (mówią, kim klient jest, a nie jak kupuje):
--   pozyskany_online   kanal_pozyskania: e-sklep, kampania_social albo aplikacja
--   karta_wykonawcy    typ_karty = 'wykonawca'
-- club_czlonkowie to stan na eksport (2026-09-30) bez historii zmian, więc dla wcześniejszego t0 typ karty może być
-- późniejszy niż w dniu t0. Kanał pozyskania ustala się przy rejestracji i się nie zmienia.
--
-- Kolumny pomocnicze r_dni, f_transakcje, m_netto_pln, sprzedaz_netto_pln i zwroty_netto_pln mają te same definicje
-- i zaokrąglenia co w rfm.sql.
WITH parametry AS (
    SELECT CAST($t0 AS DATE) AS t0,
           CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS poczatek_okna,
           CAST($t0 AS DATE) + INTERVAL 1 DAY AS koniec_okna
),
transakcje AS (
    SELECT t.id_transakcji, t.id_czlonka, t.data_czas, t.kanal, t.wartosc_netto,
           t.kod_promocji IS NOT NULL AS z_promocja
    FROM sprzedaz_transakcje t
    CROSS JOIN parametry p
    WHERE t.data_czas >= p.poczatek_okna
      AND t.data_czas < p.koniec_okna
      AND t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
-- Najpierw sumujemy zwroty na transakcję, żeby kilka zwrotów jednej transakcji nie powieliło jej w liczeniu F.
zwroty_transakcji AS (
    SELECT z.id_transakcji, sum(z.wartosc_netto) AS wartosc_netto_zwrotu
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
           count(*) FILTER (WHERE t.z_promocja) AS transakcje_z_promocja,
           sum(t.wartosc_netto) AS sprzedaz_netto_pln,
           coalesce(sum(t.wartosc_netto) FILTER (WHERE t.kanal = 'e-sklep'), 0) AS esklep_netto_pln,
           coalesce(sum(z.wartosc_netto_zwrotu), 0) AS zwroty_netto_pln
    FROM transakcje t
    LEFT JOIN zwroty_transakcji z USING (id_transakcji)
    GROUP BY t.id_czlonka
),
kategorie AS (
    SELECT t.id_czlonka,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'plytki_standard'), 0) AS plytki_standard,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'plytki_premium'), 0) AS plytki_premium,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'ceramika_sanitarna'), 0) AS ceramika_sanitarna,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'armatura'), 0) AS armatura,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'chemia_kleje'), 0) AS chemia_kleje,
           coalesce(sum(p.wartosc_netto) FILTER (WHERE p.kategoria = 'akcesoria'), 0) AS akcesoria,
           sum(p.wartosc_netto) AS pozycje_netto_pln
    FROM transakcje t
    JOIN sprzedaz_pozycje p USING (id_transakcji)
    GROUP BY t.id_czlonka
),
rfm AS (
    SELECT c.*,
           date_diff('day', c.ostatnia_transakcja::DATE, p.t0) AS r_dni,
           round(c.sprzedaz_netto_pln - c.zwroty_netto_pln, 2) AS m_netto_pln
    FROM na_czlonka c
    CROSS JOIN parametry p
)
SELECT p.t0,
       r.id_czlonka,
       -- cechy do grupowania
       ln(1 + r.r_dni) AS log_r_dni,
       ln(1 + r.f_transakcje) AS log_f_transakcje,
       ln(1 + r.m_netto_pln) AS log_m_netto_pln,
       r.esklep_netto_pln / r.sprzedaz_netto_pln AS udzial_esklepu,
       k.plytki_standard / k.pozycje_netto_pln AS udzial_plytki_standard,
       k.plytki_premium / k.pozycje_netto_pln AS udzial_plytki_premium,
       k.ceramika_sanitarna / k.pozycje_netto_pln AS udzial_ceramika_sanitarna,
       k.armatura / k.pozycje_netto_pln AS udzial_armatura,
       k.chemia_kleje / k.pozycje_netto_pln AS udzial_chemia_kleje,
       k.akcesoria / k.pozycje_netto_pln AS udzial_akcesoria,
       r.zwroty_netto_pln / r.sprzedaz_netto_pln AS stopa_zwrotow,
       r.transakcje_z_promocja / r.f_transakcje AS udzial_transakcji_z_promocja,
       -- cechy opisowe z kartoteki
       c.kanal_pozyskania IN ('e-sklep', 'kampania_social', 'aplikacja') AS pozyskany_online,
       c.typ_karty = 'wykonawca' AS karta_wykonawcy,
       -- kolumny pomocnicze
       r.r_dni,
       r.f_transakcje,
       r.m_netto_pln,
       round(r.sprzedaz_netto_pln, 2) AS sprzedaz_netto_pln,
       round(r.zwroty_netto_pln, 2) AS zwroty_netto_pln
FROM rfm r
JOIN kategorie k USING (id_czlonka)
JOIN club_czlonkowie c USING (id_czlonka)
CROSS JOIN parametry p
