-- Odstępstwo od historii konta (tabela tymczasowa cz_historia_konta). Historia to wiersze cz_dziennik tego samego konta
-- zdarzenia (konto e-sklepu albo członek Club, zdarzenia.sql) z chwilą wcześniejszą niż zdarzenie.
--
-- Wiek konta liczymy od daty założenia z kartoteki (`esklep_konta.data_zalozenia` albo
-- `club_czlonkowie.data_rejestracji`). Kilka kont ma w kartotece datę późniejszą niż własne zamówienia
-- (docs/c2_dane.md, sprawdzian D8), czyli datę, której w chwili tych zamówień jeszcze nie było; wtedy liczymy od dnia
-- pierwszej aktywności konta w dzienniku. Pierwsza aktywność nie jest późniejsza niż zdarzenie, bo samo zdarzenie też
-- jest w dzienniku, więc to wciąż dane sprzed decyzji (albo z jej chwili).
WITH historia AS (
    SELECT z.id_zdarzenia,
           count(*) AS wczesniejsze,
           bool_or(d.id_urzadzenia = z.id_urzadzenia) AS urzadzenie_znane,
           median(d.kwota_pln) FILTER (WHERE d.rodzaj = z.rodzaj_zdarzenia) AS mediana_kwoty,
           count(*) FILTER (WHERE d.rodzaj = 'zamowienie' AND d.id_adresu_dostawy IS NOT NULL) AS dostawy,
           bool_or(d.id_adresu_dostawy = z.id_adresu_dostawy) FILTER (WHERE d.rodzaj = 'zamowienie') AS adres_znany
    FROM cz_zdarzenia z
    JOIN cz_dziennik d
      ON d.konto = z.konto
     AND d.czas < z.czas_lokalny
    GROUP BY z.id_zdarzenia
),
pierwsza_aktywnosc AS (
    SELECT konto, min(czas)::DATE AS dzien
    FROM cz_dziennik
    GROUP BY konto
),
zalozenie AS (
    SELECT id_konta AS konto, data_zalozenia AS dzien FROM esklep_konta
    UNION ALL
    SELECT id_czlonka, data_rejestracji FROM club_czlonkowie
)
SELECT z.id_zdarzenia,
       date_diff('day', least(zal.dzien, pa.dzien), z.czas_lokalny::DATE) AS wiek_konta_dni,
       coalesce(h.wczesniejsze, 0) AS wczesniejsze_zdarzenia_konta,
       z.kwota_pln / nullif(h.mediana_kwoty, 0) AS kwota_do_mediany_konta,
       CASE WHEN z.id_urzadzenia IS NULL OR h.wczesniejsze IS NULL THEN NULL
            ELSE NOT coalesce(h.urzadzenie_znane, false) END AS nowe_urzadzenie_konta,
       CASE WHEN z.typ_zdarzenia <> 'zamowienie' OR coalesce(h.dostawy, 0) = 0 THEN NULL
            ELSE coalesce(a.typ = 'paczkomat', false) AND NOT coalesce(h.adres_znany, false)
       END AS zmiana_adresu_na_paczkomat
FROM cz_zdarzenia z
LEFT JOIN historia h USING (id_zdarzenia)
LEFT JOIN pierwsza_aktywnosc pa ON pa.konto = z.konto
LEFT JOIN zalozenie zal ON zal.konto = z.konto
LEFT JOIN esklep_adresy a ON a.id_adresu = z.id_adresu_dostawy
