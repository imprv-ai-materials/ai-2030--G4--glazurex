-- Tabela cechy_zdarzen: jeden wiersz na zdarzenie ryzyka od 2024-01-01, kolumny w kolejności z katalog.yaml.
-- Składa wyniki zdarzenia.sql, predkosc.sql, historia_konta.sql i typ.sql (tabele tymczasowe cz_*, zapis.py).
SELECT z.id_zdarzenia,
       z.czas_lokalny,
       z.typ_zdarzenia,
       z.rodzaj_zdarzenia,
       z.kwota_pln,
       z.metoda_platnosci,
       hour(z.czas_lokalny)::INTEGER AS godzina_lokalna,
       p.zamowienia_urzadzenia_1h,
       p.zamowienia_urzadzenia_24h,
       p.konta_urzadzenia_7d,
       p.karty_konta_24h,
       p.odmowy_urzadzenia_60min,
       h.wiek_konta_dni,
       h.wczesniejsze_zdarzenia_konta,
       h.kwota_do_mediany_konta,
       h.nowe_urzadzenie_konta,
       h.zmiana_adresu_na_paczkomat,
       t.zwroty_konta_90d,
       t.polecenia_czlonka_bez_weryfikacji,
       t.wymiany_punktow_czlonka_24h
FROM cz_zdarzenia z
JOIN cz_predkosc p USING (id_zdarzenia)
JOIN cz_historia_konta h USING (id_zdarzenia)
JOIN cz_typ t USING (id_zdarzenia)
ORDER BY z.czas_lokalny, z.id_zdarzenia
