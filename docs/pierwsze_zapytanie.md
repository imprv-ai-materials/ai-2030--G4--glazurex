# Pierwsze zapytanie: baza `glazurex.duckdb`, liczności i zakresy dat

Data raportu: 2026-12-07 · Wersja: v1 (pierwsza budowa bazy) · Stan danych: eksport z 2026-09-30

## Wnioski

Baza `glazurex.duckdb` ma 35 tabel, po jednej na każdy plik Parquet z `data/`, i każda ma dokładnie tyle wierszy, ile
jej plik i opis danych; zdjęć (9 300) i klipów (200) nie kopiowaliśmy, a każdy wiersz ich metadanych wskazuje plik,
który naprawdę leży na dysku. Obie uwagi o danych potwierdzają się na liczbach: czas zdarzeń ryzyka po przeliczeniu
z UTC zgadza się z czasem zamówienia w 795 210 z 795 222 przypadków (reszta to 12 zamówień z godziny, której nie ma przy
zmianie czasu na letni), a zamówienia z września 2026 mają 8,31% zwrotów wobec 11,55-12,80% wcześniej i jako jedyne
status `wstrzymane`, bo w dniu eksportu jeszcze trwały. Tak samo spóźniają się chargebacki (0,015% zamówień w lipcu
i sierpniu 2026 wobec 0,038-0,045% wcześniej), więc w świeżych danych część oszustw wygląda jak uczciwe zamówienia.
Dwa twierdzenia z opisu danych nie przeszły sprawdzianu: jeden zwrot ma datę przyjęcia 2026-10-02, już po eksporcie,
a 6 kolumn ma daty sprzed 2023 roku; do tego 13 375 kart (5,47%) ma pierwsze użycie równe dokładnie początkowi danych,
2023-01-01 00:00:00, a nie prawdziwej dacie. Dla Glazurexu znaczy to, że statusów, sald, zgód i wieku kart nie wolno
brać jako cech modelu bez sprawdzenia, czy były znane w dniu zdarzenia, a ręcznie policzony test klipów i oceny Haliny
leżą w osobnym schemacie `zamkniete`, żeby nikt nie użył ich przez przypadek.

## Tabele

### Tabela 1. Sprawdziany

Progi w sprawdzianach 1-5 („każda różnica obala”) ustaliłem przed uruchomieniem zapytań. Sprawdziany 6-8 uruchomiłem
najpierw na próbę i próg zapisałem dopiero po pierwszym wyniku, więc są słabsze.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Baza to pełna kopia plików Parquet | wiersze tabeli kontra liczba wierszy zapisana w pliku Parquet (tabela 2) | choć jedna tabela z inną liczbą wierszy albo plik bez tabeli | 35 z 35 tabel zgodnych | nie obalił |
| 2 | Liczności z `data/README.md` są prawdziwe | wiersze tabeli kontra README (tabela 2) | choć jedna różnica | 33 z 33 podanych liczności zgodnych; dla 2 tabel README nie podaje liczby | nie obalił |
| 3 | Kolumna `sciezka` wskazuje istniejące pliki i nie pomija żadnego | złączenie ścieżek z listą plików na dysku (tabele 4 i 5) | choć jeden wiersz bez pliku albo plik bez wiersza | 0 i 0 dla 9 300 zdjęć i 200 klipów | nie obalił |
| 4 | Wszystkie dane kończą się 2026-09-30 (README) | największa data w każdej kolumnie (tabele 3 i 9) | choć jedna data po 2026-09-30 | `zwroty.data_przyjecia` = 2026-10-02 w 1 wierszu | obalił |
| 5 | Najwcześniejsza data to 2023-01-01 (README) | najmniejsza data w każdej kolumnie (tabela 3) | choć jedna kolumna z datą wcześniejszą | 6 kolumn, najwcześniej `erp_salony.data_otwarcia` 1999-03-01; historie zdarzeń zaczynają się 2023-01-01 albo później | obalił |
| 6 | `data_czas_utc` jest w UTC, a `timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')` daje czas lokalny | porównanie z czasem tego samego zamówienia w e-sklepie (tabela 6) | choć jedna niezgodność poza godziną zmiany czasu albo zgodność bez przeliczenia | 795 210 z 795 222 zgodnych; 12 niezgodnych, wszystkie w godzinie, której nie ma; bez przeliczenia 0 zgodnych | nie obalił |
| 7 | Status zamówienia to stan z dnia eksportu | udział zwrotów, chargebacków i wstrzymań według miesiąca zamówienia (tabela 7) | udział zwrotów we wrześniu 2026 w zakresie 12 wcześniejszych miesięcy i brak statusu tylko tuż przed eksportem | zwroty 8,31% wobec 11,55-12,80%; `wstrzymane` tylko we wrześniu 2026 (3,96%) | nie obalił |
| 8 | Status konta to stan z dnia eksportu | zrealizowane zamówienia kont, które dziś są usunięte albo zablokowane (tabela 8) | 0 takich zamówień | 10 240 (usunięte) i 1 476 (zablokowane) | nie obalił |

### Tabela 2. Tabele w bazie: wiersze, zgodność z plikiem Parquet i z README, uwagi

Każdy plik Parquet to jedna tabela o nazwie pliku. Dwa pliki leżą w schemacie `zamkniete`, więc zapytanie musi
je nazwać wprost (`zamkniete.klipy_test_gt`) i nie złączy ich z resztą przez przypadek. Ostrzeżenia z kolumny „Uwagi”
są zapisane w bazie jako komentarze kolumn: `SELECT table_name, column_name, comment FROM duckdb_columns() WHERE comment
IS NOT NULL`.

| Tabela | Plik źródłowy | Wiersze | Tyle co w pliku Parquet | README podaje | Uwagi |
|---|---|---|---|---|---|
| club_czlonkowie | data/club/club_czlonkowie.parquet | 380 000 | tak | 380 000 | stan na eksport: zgoda_email, data_zgody_email, zgoda_sms, status, punkty_saldo |
| club_punkty_operacje | data/club/club_punkty_operacje.parquet | 454 127 | tak | 454 127 |  |
| erp_kartoteka | data/erp/erp_kartoteka.parquet | 6 800 | tak | 6 800 |  |
| erp_klienci_b2b | data/erp/erp_klienci_b2b.parquet | 2 300 | tak | 2 300 |  |
| erp_partie | data/erp/erp_partie.parquet | 5 742 | tak | 5 742 |  |
| erp_reklamacje | data/erp/erp_reklamacje.parquet | 80 | tak | 80 |  |
| erp_salony | data/erp/erp_salony.parquet | 42 | tak | 42 |  |
| esklep_adresy | data/esklep/esklep_adresy.parquet | 584 826 | tak | 584 826 |  |
| esklep_konta | data/esklep/esklep_konta.parquet | 519 625 | tak | 519 625 | stan na eksport: status |
| esklep_zamowienia | data/esklep/esklep_zamowienia.parquet | 1 014 396 | tak | 1 014 396 | stan na eksport: status_zamowienia |
| karty_platnicze | data/esklep/karty_platnicze.parquet | 244 364 | tak | 244 364 |  |
| platnosci | data/esklep/platnosci.parquet | 767 293 | tak | 767 293 |  |
| urzadzenia | data/esklep/urzadzenia.parquet | 653 459 | tak | 653 459 |  |
| mail_kampanie | data/mailing/mail_kampanie.parquet | 179 | tak | 179 |  |
| mail_wysylki_2026q3 | data/mailing/mail_wysylki_2026q3.parquet | 5 834 205 | tak | 5 834 205 |  |
| mes_audyt_wyjsciowy | data/mes/mes_audyt_wyjsciowy.parquet | 45 936 | tak | 45 936 |  |
| mes_sortownia_godz | data/mes/mes_sortownia_godz.parquet | 45 936 | tak | 45 936 |  |
| metadane_zdjec | data/obrazy/metadane_zdjec.parquet | 9 300 | tak | 9 300 | kolumna sciezka |
| ryzyko_analitycy | data/ryzyko/ryzyko_analitycy.parquet | 4 | tak | 4 |  |
| ryzyko_etykiety | data/ryzyko/ryzyko_etykiety.parquet | 2 238 | tak | 2 238 |  |
| ryzyko_reguly | data/ryzyko/ryzyko_reguly.parquet | 14 | tak | 14 |  |
| ryzyko_zdarzenia | data/ryzyko/ryzyko_zdarzenia.parquet | 1 304 030 | tak | 1 304 030 | UTC: data_czas_utc |
| sprzedaz_pozycje | data/sprzedaz/sprzedaz_pozycje.parquet | 5 959 761 | tak | 5 959 761 |  |
| sprzedaz_transakcje | data/sprzedaz/sprzedaz_transakcje.parquet | 1 856 474 | tak | 1 856 474 |  |
| zwroty | data/sprzedaz/zwroty.parquet | 162 100 | tak | 162 100 |  |
| zamkniete.oceny_haliny_pula | data/symulacja_anotatora/oceny_haliny_pula.parquet | 6 000 | tak | 6 000 | schemat zamkniete: tylko zdjęcia z bieżącej rundy active learningu |
| podzial_grupowy | data/wideo/klatki_anotacja/podzial_grupowy.parquet | 120 | tak | – |  |
| liczby_obiektow | data/wideo/klatki_v1/liczby_obiektow.parquet | 80 | tak | – |  |
| klipy_metadane | data/wideo/klipy_metadane.parquet | 200 | tak | 200 | kolumna sciezka |
| zamkniete.klipy_test_gt | data/wideo/klipy_test_gt.parquet | 160 | tak | 160 | schemat zamkniete: otwierasz raz, do oceny końcowej |
| klipy_walidacja_gt | data/wideo/klipy_walidacja_gt.parquet | 40 | tak | 40 |  |
| wms_operacje | data/wms/wms_operacje.parquet | 92 100 | tak | 92 100 |  |
| wms_pozycje_dokumentu | data/wms/wms_pozycje_dokumentu.parquet | 303 082 | tak | 303 082 |  |
| wms_przewoznicy | data/wms/wms_przewoznicy.parquet | 64 | tak | 64 |  |
| wms_spory | data/wms/wms_spory.parquet | 360 | tak | 360 | stan na eksport: data_rozstrzygniecia, wynik, kwota_noty_pln |

### Tabela 3. Zakres dat w każdej kolumnie z datą

Daty kolumn `DATE` bez godziny. Wiersz `data_czas_utc → czas lokalny` to ta sama kolumna przeliczona na czas
Europe/Warsaw. Kolumny `club_czlonkowie.data_zgody_email` i `wms_spory.data_rozstrzygniecia` to stan na dzień eksportu.

| Tabela | Kolumna | Niepuste | Od | Do | Po eksporcie | Przed 2023 |
|---|---|---|---|---|---|---|
| club_czlonkowie | data_blokady | 640 | 2025-08-29 | 2026-09-02 | nie | nie |
| club_czlonkowie | data_rejestracji | 380 000 | 2008-01-09 | 2026-09-30 | nie | tak |
| club_czlonkowie | data_zgody_email | 158 000 | 2018-01-01 | 2026-09-30 | nie | tak |
| club_punkty_operacje | data_czas | 454 127 | 2024-01-01 00:10:04 | 2026-09-30 23:59:48 | nie | nie |
| erp_kartoteka | (brak kolumny z datą) | – | – | – | – | – |
| erp_klienci_b2b | (brak kolumny z datą) | – | – | – | – | – |
| erp_partie | data | 5 742 | 2025-01-01 | 2026-09-30 | nie | nie |
| erp_reklamacje | data_zgloszenia | 80 | 2025-01-20 | 2026-09-28 | nie | nie |
| erp_salony | data_otwarcia | 42 | 1999-03-01 | 2021-02-06 | nie | tak |
| esklep_adresy | (brak kolumny z datą) | – | – | – | – | – |
| esklep_konta | data_zalozenia | 519 625 | 2016-03-01 | 2026-09-30 | nie | tak |
| esklep_zamowienia | data_czas | 1 014 396 | 2023-01-01 00:02:34 | 2026-09-30 23:59:30 | nie | nie |
| karty_platnicze | pierwsze_uzycie | 244 364 | 2023-01-01 00:00:00 | 2026-09-30 23:58:55 | nie | nie |
| klipy_metadane | (brak kolumny z datą) | – | – | – | – | – |
| klipy_walidacja_gt | (brak kolumny z datą) | – | – | – | – | – |
| liczby_obiektow | (brak kolumny z datą) | – | – | – | – | – |
| mail_kampanie | data_wysylki | 179 | 2025-07-03 | 2026-09-28 | nie | nie |
| mail_wysylki_2026q3 | czas_otwarcia | 821 922 | 2026-07-01 08:01:28 | 2026-09-30 23:55:41 | nie | nie |
| mail_wysylki_2026q3 | wyslano | 5 834 205 | 2026-07-01 08:00:00 | 2026-09-28 09:00:00 | nie | nie |
| mes_audyt_wyjsciowy | data | 45 936 | 2025-01-01 | 2026-09-30 | nie | nie |
| mes_sortownia_godz | data | 45 936 | 2025-01-01 | 2026-09-30 | nie | nie |
| metadane_zdjec | data_czas | 9 300 | 2025-03-03 00:27:59 | 2026-09-30 23:47:55 | nie | nie |
| platnosci | data_czas | 767 293 | 2024-01-01 00:14:14 | 2026-09-30 23:58:55 | nie | nie |
| podzial_grupowy | (brak kolumny z datą) | – | – | – | – | – |
| ryzyko_analitycy | (brak kolumny z datą) | – | – | – | – | – |
| ryzyko_etykiety | data_etykiety | 2 238 | 2024-01-11 | 2026-09-29 | nie | nie |
| ryzyko_reguly | data_wdrozenia | 14 | 2022-03-14 | 2022-03-14 | nie | tak |
| ryzyko_zdarzenia | data_czas_utc | 1 304 030 | 2023-12-31 23:10:04 | 2026-09-30 21:59:48 | nie | nie |
| ryzyko_zdarzenia | data_czas_utc → czas lokalny | 1 304 030 | 2024-01-01 00:10:04 | 2026-09-30 23:59:48 | nie | nie |
| sprzedaz_pozycje | (brak kolumny z datą) | – | – | – | – | – |
| sprzedaz_transakcje | data_czas | 1 856 474 | 2023-01-01 00:02:34 | 2026-09-30 23:59:30 | nie | nie |
| urzadzenia | pierwsze_widziane | 653 459 | 2016-03-01 12:00:00 | 2026-09-30 23:59:30 | nie | tak |
| wms_operacje | data_czas_koniec | 92 100 | 2025-10-01 06:09:00 | 2026-09-30 22:26:00 | nie | nie |
| wms_operacje | data_czas_start | 92 100 | 2025-10-01 06:02:00 | 2026-09-30 21:36:00 | nie | nie |
| wms_pozycje_dokumentu | (brak kolumny z datą) | – | – | – | – | – |
| wms_przewoznicy | (brak kolumny z datą) | – | – | – | – | – |
| wms_spory | data_rozstrzygniecia | 353 | 2025-10-04 | 2026-09-30 | nie | nie |
| wms_spory | data_zgloszenia | 360 | 2025-10-02 | 2026-09-30 | nie | nie |
| zamkniete.klipy_test_gt | (brak kolumny z datą) | – | – | – | – | – |
| zamkniete.oceny_haliny_pula | (brak kolumny z datą) | – | – | – | – | – |
| zwroty | data_przyjecia | 162 100 | 2023-01-02 | 2026-10-02 | tak | nie |
| zwroty | data_zgloszenia | 162 100 | 2023-01-02 | 2026-09-30 | nie | nie |

### Tabela 4. Zdjęcia płytek: pliki na dysku a metadane

Kolumna „README podaje” to liczba plików z `data/README.md`; w każdym zbiorze zgadza się z dyskiem.

| Zbiór | Pliki na dysku | Wiersze w `metadane_zdjec` | Wiersze bez pliku | Pliki bez wiersza | README podaje |
|---|---|---|---|---|---|
| pula | 6 000 | 6 000 | 0 | 0 | 6 000 |
| test_A | 440 | 440 | 0 | 0 | 440 |
| test_B | 600 | 600 | 0 | 0 | 600 |
| test_nowa | 60 | 60 | 0 | 0 | 60 |
| trening | 2 200 | 2 200 | 0 | 0 | 2 200 |
| razem | 9 300 | 9 300 | 0 | 0 | 9 300 |

### Tabela 5. Klipy i klatki z doków

Klatki z doków nie mają tabeli metadanych w Parquet (ich etykiety są w plikach YOLO i COCO), więc tu tylko
policzone pliki.

| Zbiór | Pliki na dysku | Wiersze w metadanych | Wiersze bez pliku | Pliki bez wiersza | README podaje |
|---|---|---|---|---|---|
| klipy MP4 (wideo/klipy) | 200 | 200 | 0 | 0 | 200 |
| klatki zero-shot (wideo/klatki_v1) | 80 | – | – | – | 80 |
| klatki do anotacji (wideo/klatki_anotacja/images) | 600 | – | – | – | 600 |
| klatki nocne (wideo/test_noc/images) | 60 | – | – | – | 60 |

### Tabela 6. Czy `data_czas_utc` jest w UTC

Pary zdarzenie ryzyka typu `zamowienie` i to samo zamówienie w `esklep_zamowienia` (zapisane w czasie lokalnym).
Rozbieżności dotyczą zamówień z 2024-03-31 i 2026-03-29 z godziny 02:00-02:59, której w Polsce wtedy nie ma; bramka
zapisała je wszystkie jako 01:00:00 UTC.

| Pary zdarzenie-zamówienie | Zgodne bez przeliczenia | Zgodne po przeliczeniu | Niezgodne po przeliczeniu | Niezgodne w godzinie, której nie ma |
|---|---|---|---|---|
| 795 222 | 0 | 795 210 | 12 | 12 |

### Tabela 7. Czy status zamówienia to stan na dzień eksportu

Udział statusów wśród zamówień złożonych w danym miesiącu, w procentach. `wstrzymane` i niższe zwroty we
wrześniu 2026 to zamówienia, które w dniu eksportu jeszcze trwały.

| Miesiąc zamówienia | Zamówienia | Zwrot % | Chargeback % | Wstrzymane % | Anulowane % |
|---|---|---|---|---|---|
| 2025-09 | 25 299 | 12,73 | 0,04 | 0 | 3,26 |
| 2025-10 | 26 367 | 12,38 | 0,038 | 0 | 3,22 |
| 2025-11 | 23 017 | 12,8 | 0,039 | 0 | 3,11 |
| 2025-12 | 17 887 | 12,64 | 0,045 | 0 | 3,09 |
| 2026-01 | 18 869 | 12,7 | 0,042 | 0 | 3,22 |
| 2026-02 | 22 908 | 11,92 | 0,039 | 0 | 3,14 |
| 2026-03 | 30 120 | 12,26 | 0,043 | 0 | 3,26 |
| 2026-04 | 30 596 | 11,72 | 0,042 | 0 | 3,23 |
| 2026-05 | 31 867 | 11,55 | 0,041 | 0 | 3,37 |
| 2026-06 | 30 640 | 12,43 | 0,042 | 0 | 3,22 |
| 2026-07 | 26 364 | 12,11 | 0,015 | 0 | 3,22 |
| 2026-08 | 26 408 | 12,51 | 0,015 | 0 | 3,14 |
| 2026-09 | 28 079 | 8,31 | 0,004 | 3,96 | 3,11 |

### Tabela 8. Czy status konta to stan na dzień eksportu

Konta, które dziś są usunięte albo zablokowane, mają zrealizowane zamówienia, więc w dniu zamówienia były
aktywne.

| Status konta | Konta | Zamówienia | Zamówienia zrealizowane | Ostatnie zamówienie |
|---|---|---|---|---|
| aktywne | 511 727 | 999 429 | 842 829 | 2026-09-30 23:59:30 |
| usuniete | 6 278 | 12 191 | 10 240 | 2026-09-30 23:59:00 |
| zablokowane | 1 620 | 2 776 | 1 476 | 2026-09-17 03:11:28 |

### Tabela 9. Wartości graniczne w datach

Druga linia pokazuje, że wartość 2023-01-01 00:00:00 nie jest przypadkiem: żadna inna chwila nie powtarza się
więcej niż 4 razy.

| Co | Wiersze | Wszystkie | % |
|---|---|---|---|
| zwroty: data_przyjecia po dniu eksportu (2026-09-30) | 1 | 162 100 | 0,001 |
| karty_platnicze: pierwsze_uzycie dokładnie 2023-01-01 00:00:00 | 13 375 | 244 364 | 5,47 |
| karty_platnicze: najczęstsza inna pojedyncza wartość pierwsze_uzycie | 4 | 230 989 | – |

## SQL i kod

**Budowa bazy** (z katalogu głównego repozytorium, ok. 6 s): czyta wszystkie pliki Parquet z `data/` i niczego w nim
nie zapisuje. Buduje bazę obok i podmienia ją na końcu, więc przerwana budowa nie zostawia połowy bazy.

```bash
PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy
```

Kod: `api/api/data_platform/budowa_bazy.py` (budowa, schemat `zamkniete`, kolumna `sciezka`, komentarze kolumn) i
`api/api/adapters/db/polaczenie.py` (połączenie, domyślnie tylko do odczytu). Testy: `poetry run pytest api/tests`
(16 testów na miniaturze katalogu `data/`).

**Uruchomienie zapytania** zapisanego w pliku (z katalogu głównego, bo ścieżki w `glob()` są względne):

```bash
PYTHONPATH=api poetry run python -c "import sys; from api.adapters.db.polaczenie import polacz; \
polacz().sql(sys.stdin.read()).show(max_rows=100)" < zapytanie.sql
```

Tabela 1 zbiera wyniki tabel 2-9 i nie ma własnego zapytania.

### Zapytanie 2 (tabela 2)

```sql
WITH wiersze(schemat, tabela, wiersze) AS (
    SELECT 'main' AS schemat, 'club_czlonkowie' AS tabela, count(*) AS wiersze FROM club_czlonkowie
    UNION ALL
    SELECT 'main' AS schemat, 'club_punkty_operacje' AS tabela, count(*) AS wiersze FROM club_punkty_operacje
    UNION ALL
    SELECT 'main' AS schemat, 'erp_kartoteka' AS tabela, count(*) AS wiersze FROM erp_kartoteka
    UNION ALL
    SELECT 'main' AS schemat, 'erp_klienci_b2b' AS tabela, count(*) AS wiersze FROM erp_klienci_b2b
    UNION ALL
    SELECT 'main' AS schemat, 'erp_partie' AS tabela, count(*) AS wiersze FROM erp_partie
    UNION ALL
    SELECT 'main' AS schemat, 'erp_reklamacje' AS tabela, count(*) AS wiersze FROM erp_reklamacje
    UNION ALL
    SELECT 'main' AS schemat, 'erp_salony' AS tabela, count(*) AS wiersze FROM erp_salony
    UNION ALL
    SELECT 'main' AS schemat, 'esklep_adresy' AS tabela, count(*) AS wiersze FROM esklep_adresy
    UNION ALL
    SELECT 'main' AS schemat, 'esklep_konta' AS tabela, count(*) AS wiersze FROM esklep_konta
    UNION ALL
    SELECT 'main' AS schemat, 'esklep_zamowienia' AS tabela, count(*) AS wiersze FROM esklep_zamowienia
    UNION ALL
    SELECT 'main' AS schemat, 'karty_platnicze' AS tabela, count(*) AS wiersze FROM karty_platnicze
    UNION ALL
    SELECT 'main' AS schemat, 'klipy_metadane' AS tabela, count(*) AS wiersze FROM klipy_metadane
    UNION ALL
    SELECT 'main' AS schemat, 'klipy_walidacja_gt' AS tabela, count(*) AS wiersze FROM klipy_walidacja_gt
    UNION ALL
    SELECT 'main' AS schemat, 'liczby_obiektow' AS tabela, count(*) AS wiersze FROM liczby_obiektow
    UNION ALL
    SELECT 'main' AS schemat, 'mail_kampanie' AS tabela, count(*) AS wiersze FROM mail_kampanie
    UNION ALL
    SELECT 'main' AS schemat, 'mail_wysylki_2026q3' AS tabela, count(*) AS wiersze FROM mail_wysylki_2026q3
    UNION ALL
    SELECT 'main' AS schemat, 'mes_audyt_wyjsciowy' AS tabela, count(*) AS wiersze FROM mes_audyt_wyjsciowy
    UNION ALL
    SELECT 'main' AS schemat, 'mes_sortownia_godz' AS tabela, count(*) AS wiersze FROM mes_sortownia_godz
    UNION ALL
    SELECT 'main' AS schemat, 'metadane_zdjec' AS tabela, count(*) AS wiersze FROM metadane_zdjec
    UNION ALL
    SELECT 'main' AS schemat, 'platnosci' AS tabela, count(*) AS wiersze FROM platnosci
    UNION ALL
    SELECT 'main' AS schemat, 'podzial_grupowy' AS tabela, count(*) AS wiersze FROM podzial_grupowy
    UNION ALL
    SELECT 'main' AS schemat, 'ryzyko_analitycy' AS tabela, count(*) AS wiersze FROM ryzyko_analitycy
    UNION ALL
    SELECT 'main' AS schemat, 'ryzyko_etykiety' AS tabela, count(*) AS wiersze FROM ryzyko_etykiety
    UNION ALL
    SELECT 'main' AS schemat, 'ryzyko_reguly' AS tabela, count(*) AS wiersze FROM ryzyko_reguly
    UNION ALL
    SELECT 'main' AS schemat, 'ryzyko_zdarzenia' AS tabela, count(*) AS wiersze FROM ryzyko_zdarzenia
    UNION ALL
    SELECT 'main' AS schemat, 'sprzedaz_pozycje' AS tabela, count(*) AS wiersze FROM sprzedaz_pozycje
    UNION ALL
    SELECT 'main' AS schemat, 'sprzedaz_transakcje' AS tabela, count(*) AS wiersze FROM sprzedaz_transakcje
    UNION ALL
    SELECT 'main' AS schemat, 'urzadzenia' AS tabela, count(*) AS wiersze FROM urzadzenia
    UNION ALL
    SELECT 'main' AS schemat, 'wms_operacje' AS tabela, count(*) AS wiersze FROM wms_operacje
    UNION ALL
    SELECT 'main' AS schemat, 'wms_pozycje_dokumentu' AS tabela, count(*) AS wiersze FROM wms_pozycje_dokumentu
    UNION ALL
    SELECT 'main' AS schemat, 'wms_przewoznicy' AS tabela, count(*) AS wiersze FROM wms_przewoznicy
    UNION ALL
    SELECT 'main' AS schemat, 'wms_spory' AS tabela, count(*) AS wiersze FROM wms_spory
    UNION ALL
    SELECT 'main' AS schemat, 'zwroty' AS tabela, count(*) AS wiersze FROM zwroty
    UNION ALL
    SELECT 'zamkniete' AS schemat, 'klipy_test_gt' AS tabela, count(*) AS wiersze FROM zamkniete.klipy_test_gt
    UNION ALL
    SELECT 'zamkniete' AS schemat, 'oceny_haliny_pula' AS tabela, count(*) AS wiersze FROM zamkniete.oceny_haliny_pula
),
parquet AS (
    SELECT regexp_extract(file_name, '([^/]+)\.parquet$', 1) AS tabela, file_name AS plik, num_rows
    FROM parquet_file_metadata('data/**/*.parquet')
),
readme(tabela, wiersze_readme) AS (
    VALUES ('club_czlonkowie', 380000), ('club_punkty_operacje', 454127), ('sprzedaz_transakcje', 1856474),
           ('sprzedaz_pozycje', 5959761), ('zwroty', 162100), ('erp_kartoteka', 6800), ('erp_salony', 42),
           ('erp_klienci_b2b', 2300), ('erp_partie', 5742), ('erp_reklamacje', 80), ('esklep_konta', 519625),
           ('esklep_zamowienia', 1014396), ('esklep_adresy', 584826), ('urzadzenia', 653459),
           ('karty_platnicze', 244364), ('platnosci', 767293), ('ryzyko_zdarzenia', 1304030),
           ('ryzyko_etykiety', 2238), ('ryzyko_reguly', 14), ('ryzyko_analitycy', 4), ('mail_kampanie', 179),
           ('mail_wysylki_2026q3', 5834205), ('mes_sortownia_godz', 45936), ('mes_audyt_wyjsciowy', 45936),
           ('wms_przewoznicy', 64), ('wms_operacje', 92100), ('wms_pozycje_dokumentu', 303082), ('wms_spory', 360),
           ('metadane_zdjec', 9300), ('oceny_haliny_pula', 6000), ('klipy_metadane', 200),
           ('klipy_walidacja_gt', 40), ('klipy_test_gt', 160)
),
uwagi AS (
    SELECT table_name AS tabela,
           string_agg(column_name, ', ' ORDER BY column_index) FILTER (WHERE comment LIKE 'Czas w UTC%') AS utc,
           string_agg(column_name, ', ' ORDER BY column_index) FILTER (WHERE comment LIKE 'Wartość to stan%') AS stan,
           bool_or(column_name = 'sciezka') AS sciezka
    FROM duckdb_columns()
    WHERE comment IS NOT NULL
    GROUP BY 1
)
SELECT CASE w.schemat WHEN 'main' THEN w.tabela ELSE w.schemat || '.' || w.tabela END AS tabela,
       p.plik,
       w.wiersze,
       w.wiersze = p.num_rows AS jak_w_parquet,
       r.wiersze_readme,
       concat_ws('; ',
                 CASE WHEN u.utc IS NOT NULL THEN 'UTC: ' || u.utc END,
                 CASE WHEN u.stan IS NOT NULL THEN 'stan na eksport: ' || u.stan END,
                 CASE WHEN u.sciezka THEN 'kolumna sciezka' END,
                 CASE w.tabela
                     WHEN 'klipy_test_gt' THEN 'schemat zamkniete: otwierasz raz, do oceny końcowej'
                     WHEN 'oceny_haliny_pula' THEN 'schemat zamkniete: tylko zdjęcia z bieżącej rundy active learningu'
                 END) AS uwagi
FROM wiersze w
FULL JOIN parquet p USING (tabela)
LEFT JOIN readme r USING (tabela)
LEFT JOIN uwagi u USING (tabela)
ORDER BY p.plik
```

### Zapytanie 3 (tabela 3)

```sql
WITH zakresy(tabela, kolumna, typ, niepuste, od, do_) AS (
    SELECT 'club_czlonkowie', 'data_rejestracji', 'DATE', count(data_rejestracji), min(data_rejestracji)::TIMESTAMP, max(data_rejestracji)::TIMESTAMP FROM club_czlonkowie
    UNION ALL
    SELECT 'club_czlonkowie', 'data_zgody_email', 'DATE', count(data_zgody_email), min(data_zgody_email)::TIMESTAMP, max(data_zgody_email)::TIMESTAMP FROM club_czlonkowie
    UNION ALL
    SELECT 'club_czlonkowie', 'data_blokady', 'DATE', count(data_blokady), min(data_blokady)::TIMESTAMP, max(data_blokady)::TIMESTAMP FROM club_czlonkowie
    UNION ALL
    SELECT 'club_punkty_operacje', 'data_czas', 'TIMESTAMP', count(data_czas), min(data_czas)::TIMESTAMP, max(data_czas)::TIMESTAMP FROM club_punkty_operacje
    UNION ALL
    SELECT 'erp_kartoteka', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'erp_klienci_b2b', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'erp_partie', 'data', 'DATE', count(data), min(data)::TIMESTAMP, max(data)::TIMESTAMP FROM erp_partie
    UNION ALL
    SELECT 'erp_reklamacje', 'data_zgloszenia', 'DATE', count(data_zgloszenia), min(data_zgloszenia)::TIMESTAMP, max(data_zgloszenia)::TIMESTAMP FROM erp_reklamacje
    UNION ALL
    SELECT 'erp_salony', 'data_otwarcia', 'DATE', count(data_otwarcia), min(data_otwarcia)::TIMESTAMP, max(data_otwarcia)::TIMESTAMP FROM erp_salony
    UNION ALL
    SELECT 'esklep_adresy', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'esklep_konta', 'data_zalozenia', 'DATE', count(data_zalozenia), min(data_zalozenia)::TIMESTAMP, max(data_zalozenia)::TIMESTAMP FROM esklep_konta
    UNION ALL
    SELECT 'esklep_zamowienia', 'data_czas', 'TIMESTAMP', count(data_czas), min(data_czas)::TIMESTAMP, max(data_czas)::TIMESTAMP FROM esklep_zamowienia
    UNION ALL
    SELECT 'karty_platnicze', 'pierwsze_uzycie', 'TIMESTAMP', count(pierwsze_uzycie), min(pierwsze_uzycie)::TIMESTAMP, max(pierwsze_uzycie)::TIMESTAMP FROM karty_platnicze
    UNION ALL
    SELECT 'klipy_metadane', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'zamkniete.klipy_test_gt', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'klipy_walidacja_gt', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'liczby_obiektow', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'mail_kampanie', 'data_wysylki', 'DATE', count(data_wysylki), min(data_wysylki)::TIMESTAMP, max(data_wysylki)::TIMESTAMP FROM mail_kampanie
    UNION ALL
    SELECT 'mail_wysylki_2026q3', 'wyslano', 'TIMESTAMP', count(wyslano), min(wyslano)::TIMESTAMP, max(wyslano)::TIMESTAMP FROM mail_wysylki_2026q3
    UNION ALL
    SELECT 'mail_wysylki_2026q3', 'czas_otwarcia', 'TIMESTAMP', count(czas_otwarcia), min(czas_otwarcia)::TIMESTAMP, max(czas_otwarcia)::TIMESTAMP FROM mail_wysylki_2026q3
    UNION ALL
    SELECT 'mes_audyt_wyjsciowy', 'data', 'DATE', count(data), min(data)::TIMESTAMP, max(data)::TIMESTAMP FROM mes_audyt_wyjsciowy
    UNION ALL
    SELECT 'mes_sortownia_godz', 'data', 'DATE', count(data), min(data)::TIMESTAMP, max(data)::TIMESTAMP FROM mes_sortownia_godz
    UNION ALL
    SELECT 'metadane_zdjec', 'data_czas', 'TIMESTAMP', count(data_czas), min(data_czas)::TIMESTAMP, max(data_czas)::TIMESTAMP FROM metadane_zdjec
    UNION ALL
    SELECT 'zamkniete.oceny_haliny_pula', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'platnosci', 'data_czas', 'TIMESTAMP', count(data_czas), min(data_czas)::TIMESTAMP, max(data_czas)::TIMESTAMP FROM platnosci
    UNION ALL
    SELECT 'podzial_grupowy', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'ryzyko_analitycy', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'ryzyko_etykiety', 'data_etykiety', 'DATE', count(data_etykiety), min(data_etykiety)::TIMESTAMP, max(data_etykiety)::TIMESTAMP FROM ryzyko_etykiety
    UNION ALL
    SELECT 'ryzyko_reguly', 'data_wdrozenia', 'DATE', count(data_wdrozenia), min(data_wdrozenia)::TIMESTAMP, max(data_wdrozenia)::TIMESTAMP FROM ryzyko_reguly
    UNION ALL
    SELECT 'ryzyko_zdarzenia', 'data_czas_utc', 'TIMESTAMP', count(data_czas_utc), min(data_czas_utc)::TIMESTAMP, max(data_czas_utc)::TIMESTAMP FROM ryzyko_zdarzenia
    UNION ALL
    SELECT 'ryzyko_zdarzenia', 'data_czas_utc → czas lokalny', 'TIMESTAMP', count(data_czas_utc), min(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')), max(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')) FROM ryzyko_zdarzenia
    UNION ALL
    SELECT 'sprzedaz_pozycje', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'sprzedaz_transakcje', 'data_czas', 'TIMESTAMP', count(data_czas), min(data_czas)::TIMESTAMP, max(data_czas)::TIMESTAMP FROM sprzedaz_transakcje
    UNION ALL
    SELECT 'urzadzenia', 'pierwsze_widziane', 'TIMESTAMP', count(pierwsze_widziane), min(pierwsze_widziane)::TIMESTAMP, max(pierwsze_widziane)::TIMESTAMP FROM urzadzenia
    UNION ALL
    SELECT 'wms_operacje', 'data_czas_start', 'TIMESTAMP', count(data_czas_start), min(data_czas_start)::TIMESTAMP, max(data_czas_start)::TIMESTAMP FROM wms_operacje
    UNION ALL
    SELECT 'wms_operacje', 'data_czas_koniec', 'TIMESTAMP', count(data_czas_koniec), min(data_czas_koniec)::TIMESTAMP, max(data_czas_koniec)::TIMESTAMP FROM wms_operacje
    UNION ALL
    SELECT 'wms_pozycje_dokumentu', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'wms_przewoznicy', NULL, NULL, NULL, NULL, NULL
    UNION ALL
    SELECT 'wms_spory', 'data_zgloszenia', 'DATE', count(data_zgloszenia), min(data_zgloszenia)::TIMESTAMP, max(data_zgloszenia)::TIMESTAMP FROM wms_spory
    UNION ALL
    SELECT 'wms_spory', 'data_rozstrzygniecia', 'DATE', count(data_rozstrzygniecia), min(data_rozstrzygniecia)::TIMESTAMP, max(data_rozstrzygniecia)::TIMESTAMP FROM wms_spory
    UNION ALL
    SELECT 'zwroty', 'data_zgloszenia', 'DATE', count(data_zgloszenia), min(data_zgloszenia)::TIMESTAMP, max(data_zgloszenia)::TIMESTAMP FROM zwroty
    UNION ALL
    SELECT 'zwroty', 'data_przyjecia', 'DATE', count(data_przyjecia), min(data_przyjecia)::TIMESTAMP, max(data_przyjecia)::TIMESTAMP FROM zwroty
)
SELECT tabela, coalesce(kolumna, '(brak kolumny z datą)') AS kolumna, niepuste,
       CASE typ WHEN 'DATE' THEN strftime(od, '%Y-%m-%d') ELSE strftime(od, '%Y-%m-%d %H:%M:%S') END AS od,
       CASE typ WHEN 'DATE' THEN strftime(do_, '%Y-%m-%d') ELSE strftime(do_, '%Y-%m-%d %H:%M:%S') END AS "do",
       do_ > TIMESTAMP '2026-09-30 23:59:59.999999' AS po_eksporcie,
       od < TIMESTAMP '2023-01-01' AS przed_2023
FROM zakresy
ORDER BY tabela, kolumna NULLS FIRST
```

### Zapytanie 4 (tabela 4)

```sql
WITH na_dysku AS (
    SELECT file AS sciezka FROM glob('data/obrazy/*/*.jpg')
),
zestawienie AS (
    SELECT coalesce(m.zbior, split_part(d.sciezka, '/', 3)) AS zbior,
           d.sciezka IS NOT NULL AS jest_plik,
           m.sciezka IS NOT NULL AS jest_wiersz
    FROM na_dysku d
    FULL JOIN metadane_zdjec m ON m.sciezka = d.sciezka
),
liczby AS (
    SELECT coalesce(zbior, 'razem') AS zbior,
           count(*) FILTER (WHERE jest_plik) AS pliki_na_dysku,
           count(*) FILTER (WHERE jest_wiersz) AS wiersze_w_metadane_zdjec,
           count(*) FILTER (WHERE jest_wiersz AND NOT jest_plik) AS wiersze_bez_pliku,
           count(*) FILTER (WHERE jest_plik AND NOT jest_wiersz) AS pliki_bez_wiersza
    FROM zestawienie
    GROUP BY ROLLUP (zbior)
),
readme(zbior, pliki_readme) AS (
    VALUES ('trening', 2200), ('test_A', 440), ('test_B', 600), ('pula', 6000), ('test_nowa', 60), ('razem', 9300)
)
SELECT *
FROM liczby
LEFT JOIN readme USING (zbior)
ORDER BY zbior = 'razem', zbior
```

### Zapytanie 5 (tabela 5)

```sql
WITH klipy AS (
    SELECT d.file IS NOT NULL AS jest_plik, m.sciezka IS NOT NULL AS jest_wiersz
    FROM glob('data/wideo/klipy/*.mp4') d
    FULL JOIN klipy_metadane m ON m.sciezka = d.file
)
SELECT 'klipy MP4 (wideo/klipy)' AS zbior,
       count(*) FILTER (WHERE jest_plik) AS pliki_na_dysku,
       count(*) FILTER (WHERE jest_wiersz) AS wiersze_w_metadanych,
       count(*) FILTER (WHERE jest_wiersz AND NOT jest_plik) AS wiersze_bez_pliku,
       count(*) FILTER (WHERE jest_plik AND NOT jest_wiersz) AS pliki_bez_wiersza,
       200 AS pliki_readme
FROM klipy
UNION ALL
SELECT 'klatki zero-shot (wideo/klatki_v1)', count(*), NULL, NULL, NULL, 80 FROM glob('data/wideo/klatki_v1/*.jpg')
UNION ALL
SELECT 'klatki do anotacji (wideo/klatki_anotacja/images)', count(*), NULL, NULL, NULL, 600
FROM glob('data/wideo/klatki_anotacja/images/*.jpg')
UNION ALL
SELECT 'klatki nocne (wideo/test_noc/images)', count(*), NULL, NULL, NULL, 60 FROM glob('data/wideo/test_noc/images/*.jpg')
```

### Zapytanie 6 (tabela 6)

```sql
WITH pary AS (
    SELECT r.data_czas_utc,
           timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS z_utc_na_lokalny,
           z.data_czas AS lokalny_w_esklepie
    FROM ryzyko_zdarzenia r
    JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla
    WHERE r.typ_zdarzenia = 'zamowienie'
)
SELECT count(*) AS pary_zdarzenie_zamowienie,
       count(*) FILTER (WHERE data_czas_utc = lokalny_w_esklepie) AS zgodne_bez_przeliczenia,
       count(*) FILTER (WHERE z_utc_na_lokalny = lokalny_w_esklepie) AS zgodne_po_przeliczeniu,
       count(*) FILTER (WHERE z_utc_na_lokalny <> lokalny_w_esklepie) AS niezgodne_po_przeliczeniu,
       count(*) FILTER (WHERE z_utc_na_lokalny <> lokalny_w_esklepie
                          AND lokalny_w_esklepie::DATE IN ('2024-03-31', '2025-03-30', '2026-03-29')
                          AND hour(lokalny_w_esklepie) = 2) AS niezgodne_w_godzinie_ktorej_nie_ma
FROM pary
```

### Zapytanie 7 (tabela 7)

```sql
SELECT strftime(date_trunc('month', data_czas), '%Y-%m') AS miesiac_zamowienia,
       count(*) AS zamowienia,
       round(100 * avg((status_zamowienia = 'zwrot')::INT), 2) AS zwrot_pct,
       round(100 * avg((status_zamowienia = 'chargeback')::INT), 3) AS chargeback_pct,
       round(100 * avg((status_zamowienia = 'wstrzymane')::INT), 2) AS wstrzymane_pct,
       round(100 * avg((status_zamowienia = 'anulowane')::INT), 2) AS anulowane_pct
FROM esklep_zamowienia
WHERE data_czas >= TIMESTAMP '2025-09-01'
GROUP BY 1
ORDER BY 1
```

### Zapytanie 8 (tabela 8)

```sql
SELECT k.status AS status_konta,
       count(DISTINCT k.id_konta) AS konta,
       count(z.id_zamowienia) AS zamowienia,
       count(z.id_zamowienia) FILTER (WHERE z.status_zamowienia = 'zrealizowane') AS zamowienia_zrealizowane,
       strftime(max(z.data_czas), '%Y-%m-%d %H:%M:%S') AS ostatnie_zamowienie
FROM esklep_konta k
LEFT JOIN esklep_zamowienia z USING (id_konta)
GROUP BY 1
ORDER BY 2 DESC
```

### Zapytanie 9 (tabela 9)

```sql
SELECT 'zwroty: data_przyjecia po dniu eksportu (2026-09-30)' AS co,
       count(*) FILTER (WHERE data_przyjecia > DATE '2026-09-30') AS wiersze,
       count(*) AS wszystkie,
       round(100 * avg((data_przyjecia > DATE '2026-09-30')::INT), 3) AS pct
FROM zwroty
UNION ALL
SELECT 'karty_platnicze: pierwsze_uzycie dokładnie 2023-01-01 00:00:00',
       count(*) FILTER (WHERE pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00'),
       count(*),
       round(100 * avg((pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00')::INT), 2)
FROM karty_platnicze
UNION ALL
SELECT 'karty_platnicze: najczęstsza inna pojedyncza wartość pierwsze_uzycie', max(n), sum(n)::BIGINT, NULL
FROM (
    SELECT pierwsze_uzycie, count(*) AS n
    FROM karty_platnicze
    WHERE pierwsze_uzycie <> TIMESTAMP '2023-01-01 00:00:00'
    GROUP BY 1
)
```
