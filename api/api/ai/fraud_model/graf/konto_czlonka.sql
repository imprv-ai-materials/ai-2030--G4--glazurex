-- Konto e-sklepu członka Club i dzień, od którego to konto istnieje (tabela tymczasowa gr_konto_czlonka).
--
-- Członek ma najwyżej jedno konto e-sklepu (`esklep_konta.id_czlonka`, 171 000 par 1:1). To powiązanie jest stanem
-- na eksport, więc operacja punktowa sprzed założenia konta nie może go jeszcze widzieć: konto „istnieje” od
-- wcześniejszego z dni: data założenia z kartoteki albo dzień pierwszego zamówienia (kilka kont ma w kartotece datę
-- późniejszą niż własne zamówienia, docs/c2_dane.md, sprawdzian D8).
WITH pierwsze_zamowienie AS (
    SELECT id_konta, min(data_czas)::DATE AS dzien
    FROM esklep_zamowienia
    GROUP BY id_konta
)
SELECT k.id_czlonka,
       k.id_konta,
       least(k.data_zalozenia, coalesce(p.dzien, k.data_zalozenia)) AS zalozenie
FROM esklep_konta k
LEFT JOIN pierwsze_zamowienie p USING (id_konta)
WHERE k.id_czlonka IS NOT NULL
