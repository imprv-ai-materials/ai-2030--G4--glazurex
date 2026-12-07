-- Konta techniczne Glazurex Club: karty, na których kupuje kasa salonu, a nie jeden klient.
--
-- Konto trafia tu, gdy ma kartę salonową (club_czlonkowie.typ_karty = 'salonowa') albo zachowuje się jak kasa:
-- co najmniej 5 transakcji jednego dnia albo zakupy w co najmniej 365 różnych dniach. Zachowanie liczymy na całej
-- historii sprzedaży (od 2023-01-01), bo to cecha konta, a nie migawki. Na danych z eksportu 2026-09-30 obie reguły
-- wskazują te same 84 karty (docs/c1_rfm.md, sprawdzian 11), a kolumna `powod` pokazuje, która reguła zadziałała.
WITH dzienne AS (
    SELECT id_czlonka, data_czas::DATE AS dzien, count(*) AS transakcje
    FROM sprzedaz_transakcje
    GROUP BY ALL
),
zachowanie AS (
    SELECT d.id_czlonka,
           sum(d.transakcje) AS transakcje,
           count(*) AS dni_z_zakupem,
           max(d.transakcje) AS najwiecej_w_dniu,
           min(d.dzien) AS pierwszy_zakup,
           max(d.dzien) AS ostatni_zakup
    FROM dzienne d
    GROUP BY d.id_czlonka
),
salony AS (
    SELECT id_czlonka, count(DISTINCT id_salonu) AS salony, count(*) FILTER (WHERE kanal = 'e-sklep') AS zamowienia_esklep
    FROM sprzedaz_transakcje
    GROUP BY id_czlonka
),
konta AS (
    SELECT c.id_czlonka, c.typ_karty, c.id_salonu_macierzystego,
           c.typ_karty = 'salonowa' AS karta_salonowa,
           coalesce(z.najwiecej_w_dniu >= 5 OR z.dni_z_zakupem >= 365, false) AS zachowanie_kasy,
           coalesce(z.transakcje, 0) AS transakcje,
           coalesce(z.dni_z_zakupem, 0) AS dni_z_zakupem,
           coalesce(z.najwiecej_w_dniu, 0) AS najwiecej_w_dniu,
           coalesce(s.salony, 0) AS salony,
           coalesce(s.zamowienia_esklep, 0) AS zamowienia_esklep,
           z.pierwszy_zakup,
           z.ostatni_zakup
    FROM club_czlonkowie c
    LEFT JOIN zachowanie z USING (id_czlonka)
    LEFT JOIN salony s USING (id_czlonka)
)
SELECT id_czlonka,
       typ_karty,
       id_salonu_macierzystego,
       CASE WHEN karta_salonowa AND zachowanie_kasy THEN 'karta salonowa i zachowanie kasy'
            WHEN karta_salonowa THEN 'karta salonowa'
            ELSE 'zachowanie kasy' END AS powod,
       transakcje,
       dni_z_zakupem,
       najwiecej_w_dniu,
       salony,
       zamowienia_esklep,
       pierwszy_zakup,
       ostatni_zakup
FROM konta
WHERE karta_salonowa OR zachowanie_kasy
ORDER BY id_czlonka
