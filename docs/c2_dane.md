# C2: Dane ryzyka e-sklepu: co jest wierszem, strefy czasowe, stan na dzień eksportu i obserwowana stopa nadużyć

Data raportu: 2026-12-08 · Wersja: v1 (opis danych przed oceną RULES-22 i przed modelem; nie ocenia żadnej wersji,
więc nie ma wiersza w `evals/porownanie.md`) · Stan danych: eksport z 2026-09-30

## Wnioski

Dane ryzyka składają się w spójny obraz: każde z 1 304 030 zdarzeń (zamówienie e-sklepu, zwrot e-sklepu albo operacja
punktowa Club od 2024-01-01) wskazuje dokładnie jeden wiersz tabeli źródłowej, każdy taki wiersz ma dokładnie jedno
zdarzenie, a 2 238 etykiet to po jednej na zdarzenie, w pięciu typach, z których każdy pochodzi z jednego źródła
(sprawdziany D1-D3 nie obaliły). W UTC jest tylko `ryzyko_zdarzenia.data_czas_utc`; wszystkie pozostałe kolumny
z datą i godziną są w czasie lokalnym, co potwierdzają porównania z zamówieniami, operacjami, zwrotami, płatnościami,
kartami i urządzeniami (D4-D7 nie obaliły), a przy kolumnach z samym dniem strefy nie da się ustalić (tabela 6). Oprócz znanych statusów zamówień i kont dwie kolumny niosą wiedzę, której w chwili zdarzenia nie
było: data przyjęcia zwrotu jest ucięta na 2026-09-30 dla zwrotów z ostatnich 8 dni, a zamówienie weryfikujące
polecenie to w 98,26% transakcja późniejsza niż samo polecenie (mediana 21,3 dnia; D12 i D13 obaliły „wartość znana
w chwili zdarzenia”); do tego etykiety docierają od 1 do 164 dni po zdarzeniu. Obserwowana stopa nadużyć trzyma się
między 0,176% a 0,181% od 2024-01 do 2026-06, a w lipcu, sierpniu i wrześniu 2026 spada do 0,153%, 0,130% i 0,049%:
zapisuję to jako pytanie P1, a nie wniosek, tak samo jak zmiany w poszczególnych typach nadużyć (P2-P5), natomiast
etykiety kartowe zgadzają się co do sztuki z chargebackami w e-sklepie w każdym z 33 miesięcy (M2 nie obalił). Dla
Glazurexu znaczy to, że ocenę RULES-22 i model można oprzeć na `ryzyko_zdarzenia` i `ryzyko_etykiety` z czasem
przeliczonym na lokalny, ale bez statusów, daty przyjęcia zwrotu i zamówienia weryfikującego jako cech, a ostatnich
miesięcy nie wolno traktować jako „uczciwych”, dopóki P1 nie zostanie sprawdzone.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/fraud_model/evals/c2_dane.py` (zapytania w sekcji „SQL i kod”, wyniki
w `api/api/ai/fraud_model/evals/wyniki_c2_dane.json`). Miesiąc i dzień zdarzenia liczę w czasie lokalnym
Europe/Warsaw: `timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')`.

### Tabela 1. Sprawdziany

Progi D1-D13 zapisałem po zapytaniach rozpoznawczych, które pokazały mi część wyników, więc są słabsze niż progi
ustalone przed spojrzeniem na dane. Progi M1 i M2 zapisałem w opisie `c2_dane.py` przed uruchomieniem zapytań
miesięcznych. Werdykty liczy funkcja `sprawdziany` w `c2_dane.py` (klucz `sprawdziany` w `wyniki_c2_dane.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| D1 | Jeden wiersz `ryzyko_zdarzenia` to jedno zdarzenie, a `id_zrodla` wskazuje dokładnie jeden wiersz źródła (zamówienie, zwrot albo operację punktową) | klucze i złączenie ze źródłem według `typ_zdarzenia` (tabele 2 i 3a) | choć jeden powtórzony klucz, zdarzenie bez wiersza źródła albo źródło z kilkoma zdarzeniami | 1 304 030 różnych kluczy na 1 304 030 wierszy; 0 zdarzeń bez źródła; 0 źródeł z kilkoma zdarzeniami | nie obalił |
| D2 | Zdarzenia to wszystkie zamówienia e-sklepu od 2024-01-01, wszystkie zwroty e-sklepu zgłoszone od 2024-01-01 i wszystkie operacje punktowe poza korektą | to samo złączenie w drugą stronę (tabela 3a) | choć jeden wiersz źródła z tego zakresu bez zdarzenia albo zdarzenie spoza zakresu | 795 222, 99 890 i 408 918 wierszy źródła; 0 bez zdarzenia; 0 zdarzeń spoza zakresu | nie obalił |
| D3 | Jeden wiersz `ryzyko_etykiety` to jedno zdarzenie z potwierdzonym nadużyciem; każdy typ nadużycia ma jedno źródło etykiety i jeden typ zdarzenia | tabela 4 | powtórzone zdarzenie, etykieta bez zdarzenia albo typ z dwoma źródłami lub typami zdarzeń | 2 238 etykiet na 2 238 różnych zdarzeń, wszystkie ze zdarzeniem; 5 typów, każdy z jednym źródłem i jednym typem zdarzenia | nie obalił |
| D4 | `data_czas_utc` jest w UTC, a czas zamówienia, czas operacji punktowej i dzień zgłoszenia zwrotu w tabelach źródłowych są lokalne | to samo zdarzenie w obu tabelach (tabela 7) | choć jedna niezgodność po przeliczeniu poza godziną 02:00-02:59 dnia zmiany czasu na letni | 0 niezgodności poza tą godziną (w niej 12 zamówień i 2 operacje); bez przeliczenia 0 zgodnych czasów | nie obalił |
| D5 | `platnosci.data_czas` jest w czasie lokalnym | odstęp płatność - zamówienie zimą i latem (tabela 8); w UTC odstęp przesunąłby się o 1 h zimą i o 2 h latem | mediany zimą i latem różnią się o 30 min lub więcej albo choć jedna płatność jest po zamówieniu | mediana −48 s zimą i latem; 0 płatności po zamówieniu | nie obalił |
| D6 | `karty_platnicze.pierwsze_uzycie` to czas pierwszej płatności kartą | tabela 9a | choć jedna karta z płatnością, dla której te czasy się różnią | 188 303 z 188 303 równych | nie obalił |
| D7 | `urzadzenia.pierwsze_widziane` jest lokalne i nie późniejsze niż pierwsze użycie urządzenia | tabela 9a | choć jedno urządzenie widziane pierwszy raz po swoim pierwszym zamówieniu, operacji albo zdarzeniu, albo zero urządzeń z czasem równym pierwszemu zamówieniu | 0 później; 457 954 z 478 235 równych czasowi pierwszego zamówienia | nie obalił |
| D8 | `esklep_konta.data_zalozenia` nie jest późniejsza niż dzień pierwszego zamówienia konta | tabela 9a | choć jedno konto założone po swoim pierwszym zamówieniu | 22 konta, wszystkie dziś zablokowane (tabela 9c) | obalił |
| D9 | Etykieta nie jest wcześniejsza niż zdarzenie | tabela 4 | choć jedna etykieta z datą przed lokalnym dniem zdarzenia | najkrótsze opóźnienie 1 dzień | nie obalił |
| D10 | `esklep_zamowienia.status_zamowienia` to stan na dzień eksportu | status `wstrzymane` według miesiąca zdarzenia (tabela 15) | `wstrzymane` także poza ostatnim miesiącem | `wstrzymane` tylko w 2026-09 (1 111 zamówień) | nie obalił |
| D11 | `esklep_konta.status` to stan na dzień eksportu | zdarzenia kont, które dziś są usunięte albo zablokowane (tabela 11) | zero przepuszczonych zdarzeń i zero zrealizowanych zamówień takich kont | 16 523 zdarzenia przepuszczone przez reguły, 9 458 zrealizowanych zamówień | nie obalił |
| D12 | `zwroty.data_przyjecia` to prawdziwa data przyjęcia zwrotu | odstęp zgłoszenie - przyjęcie dla zwrotów e-sklepu z 2026-09-23 – 2026-09-30 wobec 2026-06-01 – 2026-09-22 (tabela 12) | choć jeden zwrot z ostatnich 8 dni przyjęty szybciej niż najszybszy w okresie odniesienia (2 dni) | najszybciej 0 dni (zgłoszone 2026-09-30) i 1 dzień (2026-09-29) | obalił |
| D13 | `club_punkty_operacje.id_zamowienia_weryfikujacego` jest znane w chwili operacji | czas transakcji weryfikującej wobec czasu operacji (tabela 13a) | transakcja po operacji w ponad 1% operacji danego typu, które mają weryfikację | polecenie 98,26%; opinia 1,52% (najwyżej 0,9 dnia po operacji) | obalił (polecenie i opinia) |
| D14 | Decyzja analityka istniała już w chwili, z której patrzymy | brak: tabela nie ma czasu przeglądu | – | z 141 zdarzeń z kolejki z 2026-09-30 decyzję ma 100 (tabela 5b) | niesprawdzony |
| M1 | Każde zdarzenie i każda etykieta trafiają do dokładnie jednego miesiąca | suma tabeli 14a wobec liczby wierszy tabel | choć jedna różnica | 1 304 030 zdarzeń i 2 238 etykiet, tyle co w tabelach | nie obalił |
| M2 | Etykiety `karta` to chargebacki | etykiety `karta` wobec zamówień ze statusem `chargeback` w każdym miesiącu zdarzenia (tabela 15); status pochodzi z e-sklepu, czyli z innego źródła niż etykieta | choć jeden miesiąc z różnicą | 0 z 33 miesięcy z różnicą | nie obalił |

### Tabela 2. Co jest jednym wierszem

„Od” i „Do” to zakres kolumny z datą podanej w nawiasie. Dla `ryzyko_zdarzenia` to czas lokalny po przeliczeniu z UTC.

| Tabela | Jeden wiersz to | Wiersze | Różne klucze | Od | Do | Jak łączy się ze zdarzeniem ryzyka |
|---|---|---|---|---|---|---|
| `ryzyko_zdarzenia` | zdarzenie, które przeszło przez reguły RULES-22: zamówienie e-sklepu, zwrot e-sklepu albo operacja punktowa Club (bez korekt); z trafionymi regułami, decyzją reguł i, dla kolejki, decyzją analityka | 1 304 030 | 1 304 030 (`id_zdarzenia`) | 2024-01-01 00:10:04 (`data_czas_utc` → lokalny) | 2026-09-30 23:59:48 | to tabela zdarzeń; `id_zrodla` wskazuje wiersz źródła według `typ_zdarzenia` (tabela 3a) |
| `ryzyko_etykiety` | potwierdzone nadużycie jednego zdarzenia, które dotarło do dnia eksportu | 2 238 | 2 238 (`id_zdarzenia`) | 2024-01-11 (`data_etykiety`) | 2026-09-29 | `id_zdarzenia` |
| `ryzyko_reguly` | reguła RULES-22: kod, warunek, akcja (`blokada` albo `kolejka`), właściciel | 14 | 14 (`kod`) | 2022-03-14 (`data_wdrozenia`) | 2022-03-14 | kody w `ryzyko_zdarzenia.reguly_trafione`, kilka rozdzielonych średnikiem (np. `R08;R09`) |
| `ryzyko_analitycy` | analityk ryzyka: etat i cel przeglądów na dzień | 4 | 4 (`id_analityka`) | – | – | `ryzyko_zdarzenia.id_analityka` przy przejrzanych zdarzeniach |
| `esklep_konta` | konto klienta e-sklepu | 519 625 | 519 625 (`id_konta`) | 2016-03-01 (`data_zalozenia`) | 2026-09-30 | `id_konta`: każde zamówienie i zwrot, 316 574 z 408 918 operacji punktowych (tabela 3b) |
| `esklep_zamowienia` | zamówienie e-sklepu | 1 014 396 | 1 014 396 (`id_zamowienia`) | 2023-01-01 00:02:34 (`data_czas`) | 2026-09-30 23:59:30 | `id_zrodla`, gdy `typ_zdarzenia = 'zamowienie'`; zdarzenie mają tylko zamówienia od 2024-01-01 |
| `esklep_adresy` | adres dostawy albo rozliczeniowy (dom, firma, paczkomat); tabela nie wskazuje konta | 584 826 | 584 826 (`id_adresu`) | – | – | `id_adresu_dostawy` (tylko zamówienia: 744 321 z 795 222) |
| `platnosci` | próba autoryzacji w bramce płatności; 743 923 zamówień ma co najmniej jedną próbę, 22 166 więcej niż jedną, najwięcej 5 | 767 293 | 767 293 (`id_platnosci`) | 2024-01-01 00:14:14 (`data_czas`) | 2026-09-30 23:58:55 | przez `platnosci.id_zamowienia` = `id_zrodla` zamówienia |
| `urzadzenia` | odcisk urządzenia: typ, system, przeglądarka | 653 459 | 653 459 (`id_urzadzenia`) | 2016-03-01 12:00:00 (`pierwsze_widziane`) | 2026-09-30 23:59:30 | `id_urzadzenia` (każde zamówienie i zwrot, 233 532 operacje punktowe) |
| `karty_platnicze` | odcisk karty płatniczej: skrót PAN, kraj BIN, typ karty | 244 364 | 244 364 (`id_karty`) | 2023-01-01 00:00:00 (`pierwsze_uzycie`) | 2026-09-30 23:58:55 | `id_karty` (243 740 zamówień) |
| `zwroty` | zwrot w salonie albo w e-sklepie | 162 100 | 162 100 (`id_zwrotu`) | 2023-01-02 (`data_zgloszenia`) | 2026-09-30 | `id_zrodla`, gdy `typ_zdarzenia = 'zwrot'`; zdarzenie mają tylko zwroty e-sklepu zgłoszone od 2024-01-01 |
| `club_punkty_operacje` | operacja na punktach członka Club: wymiana, polecenie, opinia, korekta | 454 127 | 454 127 (`id_operacji`) | 2024-01-01 00:10:04 (`data_czas`) | 2026-09-30 23:59:48 | `id_zrodla`, gdy `typ_zdarzenia = 'punkty'`; korekty (45 209, tabela 13a) nie są zdarzeniami |

### Tabela 3a. Zdarzenia a tabele źródłowe (sprawdziany D1 i D2)

| Typ zdarzenia | Tabela źródłowa i zakres | Zdarzenia | Źródła z kilkoma zdarzeniami | Zdarzenia bez źródła | Wiersze źródła w zakresie | W zakresie, bez zdarzenia | Zdarzenia spoza zakresu |
|---|---|---|---|---|---|---|---|
| punkty | `club_punkty_operacje`, `typ <> 'korekta'` | 408 918 | 0 | 0 | 408 918 | 0 | 0 |
| zamowienie | `esklep_zamowienia`, `data_czas` od 2024-01-01 | 795 222 | 0 | 0 | 795 222 | 0 | 0 |
| zwrot | `zwroty`, `kanal = 'e-sklep'`, `data_zgloszenia` od 2024-01-01 | 99 890 | 0 | 0 | 99 890 | 0 | 0 |

### Tabela 3b. Które kolumny zdarzenia są wypełnione w każdym typie

Liczba wypełnionych (niepustych) wartości. Ostatnia kolumna sprawdza opis kwoty z `data/README.md`: `kwota_pln` to
wartość brutto zamówienia, wartość netto zwrotu razy 1,23 albo liczba punktów razy 0,05 zł (zgodność do 1 grosza).

| Typ zdarzenia | Zdarzenia | id_konta | id_czlonka | metoda_platnosci | id_urzadzenia | id_adresu_dostawy | id_karty | ip_kraj | reguly_trafione | kwota_pln zgodna ze źródłem |
|---|---|---|---|---|---|---|---|---|---|---|
| punkty | 408 918 | 316 574 | 408 918 | 0 | 233 532 | 0 | 0 | 233 532 | 15 347 | 408 918 |
| zamowienie | 795 222 | 795 222 | 440 310 | 795 222 | 795 222 | 744 321 | 243 740 | 795 222 | 65 605 | 795 222 |
| zwrot | 99 890 | 99 890 | 69 038 | 0 | 99 890 | 0 | 0 | 99 890 | 32 684 | 99 890 |

### Tabela 4. Etykiety według typu nadużycia (sprawdziany D3 i D9)

„Dni do etykiety” to `data_etykiety` minus lokalny dzień zdarzenia. Opóźnienia liczę tylko dla etykiet, które dotarły
do eksportu, więc najdłuższe opóźnienia mogą być w rzeczywistości jeszcze dłuższe.

| Typ nadużycia | Etykiety | Różne zdarzenia | Ze zdarzeniem | Źródło etykiety | Typ zdarzenia | Metoda płatności | Dni do etykiety: najmniej | mediana | 90. percentyl | najwięcej | Strata (zł) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| blik | 502 | 502 | 502 | zgloszenie_klienta | zamowienie | blik | 1 | 7 | 19 | 30 | 895 361,72 |
| karta | 326 | 326 | 326 | chargeback | zamowienie | karta | 17 | 56 | 91 | 115 | 407 389,70 |
| punkty | 386 | 386 | 386 | audyt_club | punkty | – | 13 | 33 | 54 | 75 | 79 594,00 |
| raty | 267 | 267 | 267 | raport_partnera_ratalnego | zamowienie | raty | 32 | 76 | 120 | 164 | 1 939 100,04 |
| zwrot | 757 | 757 | 757 | magazyn_zwrotow | zwrot | – | 5 | 13 | 19 | 21 | 705 290,65 |
| razem | 2 238 | 2 238 | 2 238 | 5 źródeł | 3 typy | – | 1 | 18 | 75 | 164 | 4 026 736,11 |

### Tabela 5a. Decyzje reguł i analityków a etykiety

Analitycy oceniają tylko zdarzenia z `decyzja_regul = 'kolejka'`; zdarzeń zablokowanych i przepuszczonych nikt
nie ocenia, a brak decyzji jest zapisany jako tekst `brak`. Ta tabela tylko opisuje dane; nie jest oceną RULES-22
(niesprawdzony), bo etykiety są niepełne i wybiórcze.

| Decyzja reguł | Przejrzane | Decyzja analityka | Zdarzenia | Z etykietą | Z etykietą (%) |
|---|---|---|---|---|---|
| blokada | nie | brak | 5 955 | 173 | 2,905 |
| kolejka | nie | brak | 12 689 | 54 | 0,426 |
| kolejka | tak | odrzuc | 2 779 | 436 | 15,689 |
| kolejka | tak | zatwierdz | 92 213 | 30 | 0,033 |
| przepusc | nie | brak | 1 190 394 | 1 545 | 0,130 |

### Tabela 5b. Kolejka analityków według dnia zdarzenia

Dzień to lokalny dzień zdarzenia, a nie dzień przeglądu: czasu przeglądu nie ma w danych (D14). `ryzyko_analitycy`
deklaruje 4 analityków na pełnym etacie z celem 25 przeglądów dziennie każdy.

| Dni | Kolejka: średnio na dzień | Przejrzane: średnio na dzień | Przejrzane: najwięcej w dniu | Dni z kolejką ponad 100 | Dni z nieprzejrzanymi zdarzeniami | Kolejka z 2026-09-30 | Przejrzane z 2026-09-30 |
|---|---|---|---|---|---|---|---|
| 1 004 | 107,3 | 94,6 | 125 | 618 | 644 | 141 | 100 |

### Tabela 6. Daty i strefy czasowe w każdej tabeli

| Tabela | Kolumna z datą | Co zawiera | Strefa | Na czym to opieram |
|---|---|---|---|---|
| `ryzyko_zdarzenia` | `data_czas_utc` | data i godzina | **UTC**, jedyna taka kolumna; czas lokalny: `timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')` | D4: bez przeliczenia 0 zgodnych czasów, po przeliczeniu zgodne z zamówieniami, operacjami i zwrotami (tabela 7); miesiąc z surowego UTC przesuwa 511 zdarzeń (tabela 14b) |
| `ryzyko_etykiety` | `data_etykiety` | dzień | dzień bez godziny, strefy nie da się ustalić z samej daty | D9: nigdy przed lokalnym dniem zdarzenia, najkrótsze opóźnienie 1 dzień, więc strefa nie zmienia kolejności zdarzenie → etykieta |
| `ryzyko_reguly` | `data_wdrozenia` | dzień | dzień bez godziny; dokument RULES-22 deklaruje czas lokalny w warunkach reguł | tabela 2: 2022-03-14 dla wszystkich 14 reguł |
| `ryzyko_analitycy` | brak | – | – | – |
| `esklep_konta` | `data_zalozenia` | dzień | dzień bez godziny; strefy nie rozstrzygam (różnica miałaby znaczenie tylko wokół północy) | D8: 22 728 kont założonych w lokalnym dniu pierwszego zamówienia, ale 22 konta założone po nim (tabela 9a) |
| `esklep_zamowienia` | `data_czas` | data i godzina | lokalny | D4 (tabela 7) |
| `esklep_adresy` | brak | – | – | – |
| `platnosci` | `data_czas` | data i godzina | lokalny | D5 (tabela 8) |
| `urzadzenia` | `pierwsze_widziane` | data i godzina | lokalny | D7: 457 954 urządzeń z czasem równym pierwszemu zamówieniu (tabela 9a) |
| `karty_platnicze` | `pierwsze_uzycie` | data i godzina | lokalny | D6 (tabela 9a); 13 375 kart ma wartość równą początkowi danych, 2023-01-01 00:00:00, ale żadna z nich nie występuje w zdarzeniach (tabela 9b) |
| `zwroty` | `data_zgloszenia` | dzień | lokalny | D4: 99 890 z 99 890 zgodnych z lokalnym dniem zdarzenia, a z dniem w UTC tylko 99 867 (tabela 7) |
| `zwroty` | `data_przyjecia` | dzień | dzień bez godziny, osobno nie sprawdzałem | ucięta na dniu eksportu (D12, tabela 12) |
| `club_punkty_operacje` | `data_czas` | data i godzina | lokalny | D4 (tabela 7) |

### Tabela 7. Ten sam czas w zdarzeniu ryzyka i w tabeli źródłowej (sprawdzian D4)

„Godzina, której nie ma” to 02:00-02:59 w dniu zmiany czasu na letni (2024-03-31, 2025-03-30, 2026-03-29); bramka
zapisała takie zdarzenia jako 01:00:00 UTC, więc po przeliczeniu wychodzi 03:00.

| Kolumna w tabeli źródłowej | Pary zdarzenie - źródło | Zgodne z czasem lokalnym (po przeliczeniu UTC) | Zgodne z surowym UTC | Niezgodne w godzinie, której nie ma |
|---|---|---|---|---|
| `esklep_zamowienia.data_czas` | 795 222 | 795 210 | 0 | 12 |
| `club_punkty_operacje.data_czas` | 408 918 | 408 916 | 0 | 2 |
| `zwroty.data_zgloszenia` (dzień) | 99 890 | 99 890 | 99 867 | – |

### Tabela 8. Odstęp między płatnością a zamówieniem zimą i latem (sprawdzian D5)

Okres wyznacza różnica między lokalnym czasem zamówienia a `data_czas_utc` jego zdarzenia (1 h zimą, 2 h latem).
Ujemny odstęp znaczy, że płatność była przed zapisaniem zamówienia.

| Okres | Płatności | Odstęp płatność − zamówienie: najmniej (s) | mediana (s) | najwięcej (s) | Płatności po zamówieniu |
|---|---|---|---|---|---|
| godzina, której nie ma | 13 | −115 | −58 | −7 | 0 |
| lato (UTC+2) | 498 488 | −3 297 | −48 | −5 | 0 |
| zima (UTC+1) | 268 792 | −3 284 | −48 | −5 | 0 |

### Tabela 9a. Pierwsze użycie kart i urządzeń, założenie kont (sprawdziany D6, D7, D8)

| Porównanie | Wiersze z użyciem | Równe | Wcześniej | Później |
|---|---|---|---|---|
| `karty_platnicze.pierwsze_uzycie` wobec pierwszej płatności kartą | 188 303 | 188 303 | 0 | 0 |
| `urzadzenia.pierwsze_widziane` wobec pierwszego zamówienia, operacji albo zdarzenia | 480 143 | 470 736 | 9 407 | 0 |
| `urzadzenia.pierwsze_widziane` wobec pierwszego zamówienia | 478 235 | 457 954 | 20 281 | 0 |
| `esklep_konta.data_zalozenia` wobec dnia pierwszego zamówienia | 461 208 | 22 728 | 438 458 | 22 |

### Tabela 9b. Karty bez płatności i karty z datą równą początkowi danych

`platnosci` zaczynają się 2024-01-01, więc karty użyte tylko wcześniej nie mają tam wiersza.

| Karty | Bez płatności w `platnosci` | W tym użyte pierwszy raz przed 2024 | `pierwsze_uzycie` = 2023-01-01 00:00:00 | W tym występujące w zdarzeniach |
|---|---|---|---|---|
| 244 364 | 56 061 | 56 061 | 13 375 | 0 |

### Tabela 9c. Konta założone po swoim pierwszym zamówieniu (wyjaśnienie wyniku D8)

| Konta | Status dziś | Domena e-mail | Z kartą Club | Zdarzenia tych kont | W tym z etykietą |
|---|---|---|---|---|---|
| 22 | zablokowane | gmail.com | 0 | 153 | 22 |

### Tabela 10. Kolumny, które są stanem na dzień eksportu albo są znane dopiero po zdarzeniu

Takich kolumn nie wolno brać jako cechy do przewidywania przeszłości: przemycają wiedzę z przyszłości. „Bez historii”
znaczy, że tabela ma tylko jedną, obecną wartość i nie da się sprawdzić, czy była taka sama w dniu zdarzenia.

| Tabela | Kolumna | Co to znaczy | Na czym to opieram |
|---|---|---|---|
| `ryzyko_zdarzenia` | `przegladniete`, `decyzja_analityka`, `id_analityka`, `czas_przegladu_min` | wynik przeglądu analityka, zapisany bez czasu przeglądu; nie wiadomo, kiedy powstał | D14 niesprawdzony; ostatni dzień danych ma już 100 decyzji na 141 zdarzeń z kolejki (tabela 5b) |
| `ryzyko_zdarzenia` | `reguly_trafione`, `decyzja_regul` | według dokumentu RULES-22 z chwili zdarzenia (reguły działają na każdym zdarzeniu) | deklaracja dokumentu, nie sprawdzałem |
| `ryzyko_etykiety` | cała tabela | tylko etykiety, które dotarły do 2026-09-30; brak etykiety nie znaczy „uczciwe”; `data_etykiety` pozwala odtworzyć, co było wiadomo na wcześniejszy dzień | tabela 4: etykiety docierają 1-164 dni po zdarzeniu |
| `ryzyko_reguly` | cała tabela | obecne definicje reguł, bez historii zmian | tabela 2: `data_wdrozenia` 2022-03-14 dla wszystkich; brak zmian od tego dnia to deklaracja dokumentu |
| `ryzyko_analitycy` | `etat`, `przeglady_dziennie_cel` | bez historii | – |
| `esklep_konta` | `status` | stan na dzień eksportu | D11 (tabela 11) |
| `esklep_konta` | `email_domena`, `email_jednorazowy`, `telefon_hash`, `nazwisko_hash`, `kraj`, `id_czlonka` | bez historii; nie wiem, czy to wartości z dnia założenia, czy z dnia eksportu | nie da się sprawdzić w danych (pytanie W4) |
| `esklep_konta` | `data_zalozenia` | dla 22 kont późniejsza niż ich pierwsze zamówienie | D8 (tabele 9a i 9c) |
| `esklep_zamowienia` | `status_zamowienia` | stan na dzień eksportu: `chargeback` dociera z opóźnieniem, `wstrzymane` tylko we wrześniu 2026 | D10 (tabela 15) |
| `esklep_adresy` | cała tabela | bez dat i bez historii | – |
| `platnosci` | – | nie znalazłem kolumn ze stanu na eksport; wynik i kod odmowy dotyczą chwili próby | tabela 8: każda płatność przed zamówieniem |
| `urzadzenia` | `pierwsze_widziane` | nie przemyca przyszłości: nigdy po pierwszym użyciu urządzenia | D7 (tabela 9a) |
| `urzadzenia` | `typ`, `system`, `przegladarka` | bez historii | – |
| `karty_platnicze` | `pierwsze_uzycie` | nie przemyca przyszłości, ale dla 13 375 kart to początek danych, a nie prawdziwa data | D6 (tabele 9a i 9b) |
| `zwroty` | `data_przyjecia` | dla zwrotów e-sklepu zgłoszonych 2026-09-23 – 2026-09-30 ucięta na 2026-09-30, a 1 zwrot ma datę po eksporcie (2026-10-02) | D12 (tabela 12) |
| `zwroty` | `waga_zwrotu_kg`, `wynik_inspekcji` | wynik przyjęcia zwrotu, znany dopiero po przyjęciu; wypełniony także dla zwrotów zgłoszonych w dniu eksportu | tabela 12: 116 z 116 zwrotów z 2026-09-30 ma wynik inspekcji (pytanie W2) |
| `club_punkty_operacje` | `id_zamowienia_weryfikujacego` | dla poleceń transakcja weryfikująca jest prawie zawsze późniejsza niż polecenie; we wrześniu 2026 odstęp jest ściśnięty do eksportu | D13 (tabele 13a i 13b) |

### Tabela 11. Zdarzenia kont według dzisiejszego statusu konta (sprawdzian D11)

| Status konta dziś | Konta ze zdarzeniami | Zdarzenia | Przepuszczone przez reguły | Zamówienia zrealizowane | Ostatnie zdarzenie |
|---|---|---|---|---|---|
| aktywne | 406 926 | 1 192 816 | 1 082 935 | 659 974 | 2026-09-30 23:59 |
| usuniete | 4 977 | 14 502 | 13 193 | 7 982 | 2026-09-30 23:59 |
| zablokowane | 1 523 | 4 368 | 3 330 | 1 476 | 2026-09-30 18:18 |

### Tabela 12. Zwroty e-sklepu: dni od zgłoszenia do przyjęcia (sprawdzian D12)

W okresie odniesienia zwrot e-sklepu przychodzi 2-8 dni po zgłoszeniu. Im bliżej eksportu, tym krótszy najdłuższy
odstęp i tym więcej zwrotów „przyjętych” dokładnie 2026-09-30.

| Zgłoszone | Zwroty e-sklepu | Dni do przyjęcia: najmniej | średnio | najwięcej | Przyjęte 2026-09-30 | Przyjęte po eksporcie | Z wynikiem inspekcji |
|---|---|---|---|---|---|---|---|
| 2026-06-01 – 2026-09-22 | 12 928 | 2 | 4,97 | 8 | 29 | 0 | 12 928 |
| 2026-09-23 | 110 | 2 | 4,99 | 7 | 34 | 0 | 110 |
| 2026-09-24 | 119 | 2 | 4,50 | 6 | 57 | 0 | 119 |
| 2026-09-25 | 107 | 2 | 4,19 | 5 | 61 | 0 | 107 |
| 2026-09-26 | 115 | 2 | 3,56 | 4 | 84 | 0 | 115 |
| 2026-09-27 | 105 | 2 | 2,84 | 3 | 88 | 0 | 105 |
| 2026-09-28 | 111 | 2 | 2,00 | 2 | 111 | 0 | 111 |
| 2026-09-29 | 112 | 1 | 1,02 | 3 | 111 | 1 | 112 |
| 2026-09-30 | 116 | 0 | 0,00 | 0 | 116 | 0 | 116 |

### Tabela 13a. Transakcja weryfikująca operacji punktowych (sprawdzian D13)

Odstęp to czas transakcji weryfikującej minus czas operacji; ujemny znaczy, że transakcja była przed operacją.

| Typ operacji | Operacje | Z transakcją weryfikującą | Transakcja istnieje w `sprzedaz_transakcje` | Transakcja po operacji | Po operacji (%) | Odstęp: mediana (dni) | Odstęp: najwięcej (dni) |
|---|---|---|---|---|---|---|---|
| korekta | 45 209 | 0 | 0 | 0 | – | – | – |
| opinia | 101 077 | 95 925 | 95 925 | 1 460 | 1,52 | −15,0 | 0,9 |
| polecenie | 54 661 | 50 294 | 50 294 | 49 421 | 98,26 | 21,3 | 45,8 |
| wymiana | 253 180 | 0 | 0 | 0 | – | – | – |

### Tabela 13b. Polecenia: odstęp do transakcji weryfikującej w ostatnich 12 miesiącach

Udział poleceń z transakcją weryfikującą nie spada we wrześniu 2026, choć mediana odstępu jest kilka razy krótsza niż
wcześniej: transakcje weryfikujące poleceń z września mieszczą się przed dniem eksportu.

| Miesiąc polecenia | Polecenia | Z transakcją weryfikującą | Z transakcją (%) | Odstęp polecenie → transakcja: mediana (dni) |
|---|---|---|---|---|
| 2025-10 | 3 292 | 3 009 | 91,4 | 23,0 |
| 2025-11 | 2 995 | 2 776 | 92,7 | 20,2 |
| 2025-12 | 2 273 | 2 076 | 91,3 | 24,2 |
| 2026-01 | 2 215 | 2 007 | 90,6 | 24,0 |
| 2026-02 | 2 710 | 2 490 | 91,9 | 23,1 |
| 2026-03 | 3 668 | 3 425 | 93,4 | 22,7 |
| 2026-04 | 3 679 | 3 376 | 91,8 | 22,3 |
| 2026-05 | 3 854 | 3 543 | 91,9 | 22,4 |
| 2026-06 | 3 622 | 3 319 | 91,6 | 21,6 |
| 2026-07 | 3 195 | 2 954 | 92,5 | 22,9 |
| 2026-08 | 3 077 | 2 823 | 91,7 | 23,9 |
| 2026-09 | 3 388 | 3 146 | 92,9 | 6,5 |

### Tabela 14a. Zdarzenia i nadużycia z etykietą w każdym miesiącu (sprawdzian M1)

Miesiąc to lokalny miesiąc zdarzenia. „Z etykietą” to zdarzenia, które mają wiersz w `ryzyko_etykiety` (etykiety,
które dotarły do 2026-09-30). „Stopa %” to obserwowana stopa nadużyć: zdarzenia z etykietą / wszystkie zdarzenia
miesiąca × 100. Zamówienia mają etykiety `blik`, `karta` i `raty`, zwroty `zwrot`, operacje punktowe `punkty`.
Decyzje analityków (`odrzuc`) nie są tu liczone jako etykiety (tabela 5a).

| Miesiąc | Zdarzenia | Z etykietą | Stopa % | Zamówienia | Z etykietą | Stopa % | Zwroty | Z etykietą | Stopa % | Operacje punktowe | Z etykietą | Stopa % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2024-01 | 23 071 | 41 | 0,178 | 15 718 | 16 | 0,102 | 1 959 | 25 | 1,276 | 5 394 | 0 | 0,000 |
| 2024-02 | 28 709 | 51 | 0,178 | 19 619 | 20 | 0,102 | 2 360 | 31 | 1,314 | 6 730 | 0 | 0,000 |
| 2024-03 | 36 773 | 66 | 0,179 | 25 008 | 32 | 0,128 | 3 192 | 34 | 1,065 | 8 573 | 0 | 0,000 |
| 2024-04 | 35 716 | 64 | 0,179 | 24 314 | 31 | 0,127 | 3 116 | 33 | 1,059 | 8 286 | 0 | 0,000 |
| 2024-05 | 37 247 | 67 | 0,180 | 25 246 | 32 | 0,127 | 3 336 | 35 | 1,049 | 8 665 | 0 | 0,000 |
| 2024-06 | 35 582 | 64 | 0,180 | 24 072 | 37 | 0,154 | 3 079 | 27 | 0,877 | 8 431 | 0 | 0,000 |
| 2024-07 | 30 701 | 55 | 0,179 | 20 767 | 32 | 0,154 | 2 797 | 23 | 0,822 | 7 137 | 0 | 0,000 |
| 2024-08 | 30 760 | 55 | 0,179 | 20 997 | 32 | 0,152 | 2 687 | 23 | 0,856 | 7 076 | 0 | 0,000 |
| 2024-09 | 32 517 | 58 | 0,178 | 22 184 | 34 | 0,153 | 2 722 | 24 | 0,882 | 7 611 | 0 | 0,000 |
| 2024-10 | 33 926 | 61 | 0,180 | 22 885 | 35 | 0,153 | 3 093 | 26 | 0,841 | 7 948 | 0 | 0,000 |
| 2024-11 | 29 925 | 54 | 0,180 | 20 207 | 31 | 0,153 | 2 850 | 23 | 0,807 | 6 868 | 0 | 0,000 |
| 2024-12 | 23 227 | 42 | 0,181 | 15 637 | 24 | 0,153 | 2 379 | 18 | 0,757 | 5 211 | 0 | 0,000 |
| 2025-01 | 26 173 | 47 | 0,180 | 18 103 | 27 | 0,149 | 2 273 | 20 | 0,880 | 5 797 | 0 | 0,000 |
| 2025-02 | 31 008 | 56 | 0,181 | 21 596 | 32 | 0,148 | 2 472 | 24 | 0,971 | 6 940 | 0 | 0,000 |
| 2025-03 | 41 138 | 74 | 0,180 | 28 529 | 42 | 0,147 | 3 494 | 32 | 0,916 | 9 115 | 0 | 0,000 |
| 2025-04 | 40 087 | 72 | 0,180 | 27 787 | 41 | 0,148 | 3 476 | 31 | 0,892 | 8 824 | 0 | 0,000 |
| 2025-05 | 51 793 | 93 | 0,180 | 28 753 | 52 | 0,181 | 3 646 | 37 | 1,015 | 19 394 | 4 | 0,021 |
| 2025-06 | 50 016 | 90 | 0,180 | 27 730 | 49 | 0,177 | 3 359 | 33 | 0,982 | 18 927 | 8 | 0,042 |
| 2025-07 | 43 240 | 78 | 0,180 | 23 814 | 41 | 0,172 | 3 090 | 27 | 0,874 | 16 336 | 10 | 0,061 |
| 2025-08 | 43 611 | 78 | 0,179 | 23 835 | 39 | 0,164 | 2 966 | 25 | 0,843 | 16 810 | 14 | 0,083 |
| 2025-09 | 45 845 | 82 | 0,179 | 25 299 | 40 | 0,158 | 3 131 | 24 | 0,767 | 17 415 | 18 | 0,103 |
| 2025-10 | 47 396 | 85 | 0,179 | 26 367 | 40 | 0,152 | 3 271 | 22 | 0,673 | 17 758 | 23 | 0,130 |
| 2025-11 | 41 805 | 75 | 0,179 | 23 017 | 34 | 0,148 | 3 007 | 18 | 0,599 | 15 781 | 23 | 0,146 |
| 2025-12 | 32 670 | 59 | 0,181 | 17 887 | 26 | 0,145 | 2 545 | 12 | 0,472 | 12 238 | 21 | 0,172 |
| 2026-01 | 33 519 | 59 | 0,176 | 18 869 | 25 | 0,132 | 2 403 | 10 | 0,416 | 12 247 | 24 | 0,196 |
| 2026-02 | 40 314 | 71 | 0,176 | 22 908 | 30 | 0,131 | 2 510 | 13 | 0,518 | 14 896 | 28 | 0,188 |
| 2026-03 | 53 348 | 95 | 0,178 | 30 120 | 40 | 0,133 | 3 512 | 17 | 0,484 | 19 716 | 38 | 0,193 |
| 2026-04 | 53 354 | 96 | 0,180 | 30 596 | 41 | 0,134 | 3 603 | 17 | 0,472 | 19 155 | 38 | 0,198 |
| 2026-05 | 55 495 | 100 | 0,180 | 31 867 | 42 | 0,132 | 3 739 | 18 | 0,481 | 19 889 | 40 | 0,201 |
| 2026-06 | 53 504 | 95 | 0,178 | 30 640 | 40 | 0,131 | 3 698 | 17 | 0,460 | 19 166 | 38 | 0,198 |
| 2026-07 | 46 421 | 71 | 0,153 | 26 364 | 23 | 0,087 | 3 375 | 15 | 0,444 | 16 682 | 33 | 0,198 |
| 2026-08 | 46 048 | 60 | 0,130 | 26 408 | 21 | 0,080 | 3 381 | 15 | 0,444 | 16 259 | 24 | 0,148 |
| 2026-09 | 49 091 | 24 | 0,049 | 28 079 | 14 | 0,050 | 3 369 | 8 | 0,237 | 17 643 | 2 | 0,011 |
| razem | 1 304 030 | 2 238 | 0,172 | 795 222 | 1 095 | 0,138 | 99 890 | 757 | 0,758 | 408 918 | 386 | 0,094 |

**Wykres.** Obserwowana stopa nadużyć w miesiącach, dla wszystkich zdarzeń i osobno dla każdego typu zdarzenia
(`docs/img/c2_stopa_naduzyc.svg`, rysuje go `c2_dane.py` z tabeli 14a). Każdy panel ma własną skalę osi Y, bo stopy
typów różnią się kilkukrotnie. Spadek w ostatnich miesiącach to pytanie do sprawdzenia (P1), a nie wniosek: etykiety
docierają do 164 dni po zdarzeniu (tabela 4).

![Obserwowana stopa nadużyć w miesiącach 2024-01 – 2026-09: wszystkie zdarzenia, zamówienia, zwroty i operacje punktowe](img/c2_stopa_naduzyc.svg)

### Tabela 14b. Co się zmienia, gdy miesiąc liczyć z surowego UTC

| Zdarzenia w innym miesiącu niż według czasu lokalnego | Zdarzenia, które trafiłyby do grudnia 2023 |
|---|---|
| 511 | 9 |

### Tabela 15. Etykiety według typu nadużycia i statusy zamówień w miesiącach (sprawdziany M2 i D10)

Status zamówienia to stan na dzień eksportu (D10). Kolumna `karta` i kolumna „ze statusem `chargeback`” pochodzą
z różnych tabel (`ryzyko_etykiety` i `esklep_zamowienia`).

| Miesiąc | blik | karta | raty | zwrot | punkty | Zamówienia ze statusem `chargeback` | Zamówienia ze statusem `wstrzymane` |
|---|---|---|---|---|---|---|---|
| 2024-01 | 0 | 16 | 0 | 25 | 0 | 16 | 0 |
| 2024-02 | 0 | 20 | 0 | 31 | 0 | 20 | 0 |
| 2024-03 | 0 | 22 | 10 | 34 | 0 | 22 | 0 |
| 2024-04 | 0 | 21 | 10 | 33 | 0 | 21 | 0 |
| 2024-05 | 0 | 22 | 10 | 35 | 0 | 22 | 0 |
| 2024-06 | 21 | 8 | 8 | 27 | 0 | 8 | 0 |
| 2024-07 | 18 | 7 | 7 | 23 | 0 | 7 | 0 |
| 2024-08 | 18 | 7 | 7 | 23 | 0 | 7 | 0 |
| 2024-09 | 19 | 7 | 8 | 24 | 0 | 7 | 0 |
| 2024-10 | 20 | 7 | 8 | 26 | 0 | 7 | 0 |
| 2024-11 | 17 | 6 | 8 | 23 | 0 | 6 | 0 |
| 2024-12 | 13 | 5 | 6 | 18 | 0 | 5 | 0 |
| 2025-01 | 15 | 5 | 7 | 20 | 0 | 5 | 0 |
| 2025-02 | 18 | 6 | 8 | 24 | 0 | 6 | 0 |
| 2025-03 | 24 | 7 | 11 | 32 | 0 | 7 | 0 |
| 2025-04 | 23 | 7 | 11 | 31 | 0 | 7 | 0 |
| 2025-05 | 28 | 10 | 14 | 37 | 4 | 10 | 0 |
| 2025-06 | 26 | 10 | 13 | 33 | 8 | 10 | 0 |
| 2025-07 | 21 | 9 | 11 | 27 | 10 | 9 | 0 |
| 2025-08 | 20 | 9 | 10 | 25 | 14 | 9 | 0 |
| 2025-09 | 20 | 10 | 10 | 24 | 18 | 10 | 0 |
| 2025-10 | 19 | 10 | 11 | 22 | 23 | 10 | 0 |
| 2025-11 | 16 | 9 | 9 | 18 | 23 | 9 | 0 |
| 2025-12 | 11 | 8 | 7 | 12 | 21 | 8 | 0 |
| 2026-01 | 10 | 8 | 7 | 10 | 24 | 8 | 0 |
| 2026-02 | 13 | 9 | 8 | 13 | 28 | 9 | 0 |
| 2026-03 | 17 | 13 | 10 | 17 | 38 | 13 | 0 |
| 2026-04 | 17 | 13 | 11 | 17 | 38 | 13 | 0 |
| 2026-05 | 18 | 13 | 11 | 18 | 40 | 13 | 0 |
| 2026-06 | 17 | 13 | 10 | 17 | 38 | 13 | 0 |
| 2026-07 | 15 | 4 | 4 | 15 | 33 | 4 | 0 |
| 2026-08 | 15 | 4 | 2 | 15 | 24 | 4 | 0 |
| 2026-09 | 13 | 1 | 0 | 8 | 2 | 1 | 1 111 |
| razem | 502 | 326 | 267 | 757 | 386 | 326 | 1 111 |

### Tabela 16a. Od kiedy w danych są metody płatności

Tło dla pytań P2 i P3: etykiety `raty` i `blik` nie mogą wystąpić, zanim metoda pojawi się w zamówieniach.

| Metoda płatności | Pierwsze zamówienie | Zamówienia (2023-01 – 2026-09) |
|---|---|---|
| karta | 2023-01-01 | 327 110 |
| pobranie | 2023-01-01 | 81 912 |
| przelew | 2023-01-01 | 305 123 |
| raty | 2024-03-01 | 10 700 |
| blik | 2024-06-01 | 289 551 |

### Tabela 16b. Operacje punktowe (bez korekt) według kanału, luty-lipiec 2025

Tło dla pytania P4: w maju 2025 operacji punktowych jest ponad dwa razy więcej niż w kwietniu, głównie w aplikacji,
i w tym samym miesiącu pojawiają się pierwsze etykiety `punkty`.

| Miesiąc | Aplikacja | E-sklep | Salon | Razem |
|---|---|---|---|---|
| 2025-02 | 1 197 | 1 973 | 3 770 | 6 940 |
| 2025-03 | 1 627 | 2 611 | 4 877 | 9 115 |
| 2025-04 | 1 523 | 2 533 | 4 768 | 8 824 |
| 2025-05 | 8 135 | 4 227 | 7 032 | 19 394 |
| 2025-06 | 7 783 | 4 107 | 7 037 | 18 927 |
| 2025-07 | 6 720 | 3 559 | 6 057 | 16 336 |

## SQL i kod

Wszystkie zapytania, werdykty sprawdzianów i wykres odtwarza jedno polecenie z katalogu głównego repozytorium (baza
`glazurex.duckdb` musi istnieć, budowa: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_dane
```

Skrypt `api/api/ai/fraud_model/evals/c2_dane.py` czyta bazę tylko do odczytu, zapisuje wyniki wszystkich zapytań
i werdykty do `api/api/ai/fraud_model/evals/wyniki_c2_dane.json`, rysuje `docs/img/c2_stopa_naduzyc.svg`
(matplotlib, ten sam plik przy każdym uruchomieniu) i wypisuje tabele. Nazwa zapytania w skrypcie zaczyna się od numeru
tabeli. Tabele 1, 6 i 10 zbierają wyniki innych tabel i nie mają własnych zapytań; liczby w tabeli 1 liczy funkcja
`sprawdziany`. Poniżej zapytania w kolejności tabel (`2b_platnosci_na_zamowienie` daje liczby prób płatności
w tabeli 2).

### Zapytanie 2_tabele

```sql
WITH zdarzenia AS (SELECT id_zdarzenia, timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC') AS data_czas_lokalny FROM ryzyko_zdarzenia)
SELECT 'ryzyko_zdarzenia' AS tabela, count(*) AS wiersze, count(DISTINCT id_zdarzenia) AS rozne_klucze,
       min(data_czas_lokalny)::VARCHAR AS od, max(data_czas_lokalny)::VARCHAR AS "do"
FROM zdarzenia
UNION ALL
SELECT 'ryzyko_etykiety', count(*), count(DISTINCT id_zdarzenia), min(data_etykiety)::VARCHAR,
       max(data_etykiety)::VARCHAR
FROM ryzyko_etykiety
UNION ALL
SELECT 'ryzyko_reguly', count(*), count(DISTINCT kod), min(data_wdrozenia)::VARCHAR, max(data_wdrozenia)::VARCHAR
FROM ryzyko_reguly
UNION ALL
SELECT 'ryzyko_analitycy', count(*), count(DISTINCT id_analityka), NULL, NULL FROM ryzyko_analitycy
UNION ALL
SELECT 'esklep_konta', count(*), count(DISTINCT id_konta), min(data_zalozenia)::VARCHAR, max(data_zalozenia)::VARCHAR
FROM esklep_konta
UNION ALL
SELECT 'esklep_zamowienia', count(*), count(DISTINCT id_zamowienia), min(data_czas)::VARCHAR, max(data_czas)::VARCHAR
FROM esklep_zamowienia
UNION ALL
SELECT 'esklep_adresy', count(*), count(DISTINCT id_adresu), NULL, NULL FROM esklep_adresy
UNION ALL
SELECT 'platnosci', count(*), count(DISTINCT id_platnosci), min(data_czas)::VARCHAR, max(data_czas)::VARCHAR
FROM platnosci
UNION ALL
SELECT 'urzadzenia', count(*), count(DISTINCT id_urzadzenia), min(pierwsze_widziane)::VARCHAR,
       max(pierwsze_widziane)::VARCHAR
FROM urzadzenia
UNION ALL
SELECT 'karty_platnicze', count(*), count(DISTINCT id_karty), min(pierwsze_uzycie)::VARCHAR,
       max(pierwsze_uzycie)::VARCHAR
FROM karty_platnicze
UNION ALL
SELECT 'zwroty', count(*), count(DISTINCT id_zwrotu), min(data_zgloszenia)::VARCHAR, max(data_zgloszenia)::VARCHAR
FROM zwroty
UNION ALL
SELECT 'club_punkty_operacje', count(*), count(DISTINCT id_operacji), min(data_czas)::VARCHAR,
       max(data_czas)::VARCHAR
FROM club_punkty_operacje
```

### Zapytanie 2b_platnosci_na_zamowienie

```sql
WITH n AS (SELECT id_zamowienia, count(*) AS proby FROM platnosci GROUP BY 1)
SELECT sum(proby)::BIGINT AS proby,
       count(*) AS zamowienia_z_proba,
       count(*) FILTER (WHERE proby > 1) AS zamowienia_z_kilkoma_probami,
       max(proby) AS najwiecej_prob_na_zamowienie
FROM n
```

### Zapytanie 3a_zrodla

```sql
WITH zrodla AS (
    SELECT 'zamowienie' AS typ, id_zamowienia AS id, data_czas >= TIMESTAMP '2024-01-01' AS w_zakresie
    FROM esklep_zamowienia
    UNION ALL
    SELECT 'zwrot', id_zwrotu, kanal = 'e-sklep' AND data_zgloszenia >= DATE '2024-01-01' FROM zwroty
    UNION ALL
    SELECT 'punkty', id_operacji, typ <> 'korekta' FROM club_punkty_operacje
),
zdarzenia AS (
    SELECT typ_zdarzenia AS typ, id_zrodla AS id, count(*) AS n FROM ryzyko_zdarzenia GROUP BY ALL
)
SELECT coalesce(z.typ, s.typ) AS typ_zdarzenia,
       sum(z.n)::BIGINT AS zdarzenia,
       count(*) FILTER (WHERE z.n > 1) AS zrodla_z_kilkoma_zdarzeniami,
       count(*) FILTER (WHERE z.id IS NOT NULL AND s.id IS NULL) AS zdarzenia_bez_zrodla,
       count(*) FILTER (WHERE s.w_zakresie) AS zrodla_w_zakresie,
       count(*) FILTER (WHERE s.w_zakresie AND z.id IS NULL) AS zrodla_w_zakresie_bez_zdarzenia,
       count(*) FILTER (WHERE NOT s.w_zakresie AND z.id IS NOT NULL) AS zdarzenia_spoza_zakresu
FROM zrodla s
FULL JOIN zdarzenia z ON z.typ = s.typ AND z.id = s.id
GROUP BY 1
ORDER BY 1
```

### Zapytanie 3b_kolumny_zdarzen

```sql
SELECT r.typ_zdarzenia,
       count(*) AS zdarzenia,
       count(r.id_konta) AS id_konta,
       count(r.id_czlonka) AS id_czlonka,
       count(r.metoda_platnosci) AS metoda_platnosci,
       count(r.id_urzadzenia) AS id_urzadzenia,
       count(r.id_adresu_dostawy) AS id_adresu_dostawy,
       count(r.id_karty) AS id_karty,
       count(r.ip_kraj) AS ip_kraj,
       count(r.reguly_trafione) AS reguly_trafione,
       count(*) FILTER (WHERE abs(r.kwota_pln - CASE r.typ_zdarzenia
                                                   WHEN 'zamowienie' THEN z.wartosc_brutto
                                                   WHEN 'zwrot' THEN w.wartosc_netto * 1.23
                                                   ELSE abs(p.punkty) * 0.05
                                               END) < 0.01) AS kwota_zgodna_ze_zrodlem
FROM ryzyko_zdarzenia r
LEFT JOIN esklep_zamowienia z ON r.typ_zdarzenia = 'zamowienie' AND z.id_zamowienia = r.id_zrodla
LEFT JOIN zwroty w ON r.typ_zdarzenia = 'zwrot' AND w.id_zwrotu = r.id_zrodla
LEFT JOIN club_punkty_operacje p ON r.typ_zdarzenia = 'punkty' AND p.id_operacji = r.id_zrodla
GROUP BY 1
ORDER BY 1
```

### Zapytanie 4_etykiety

```sql
WITH e AS (
    SELECT e.*, r.typ_zdarzenia, r.metoda_platnosci,
           datediff('day', timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e
    LEFT JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       count(DISTINCT id_zdarzenia) AS rozne_zdarzenia,
       count(typ_zdarzenia) AS ze_zdarzeniem,
       string_agg(DISTINCT zrodlo_etykiety, ', ' ORDER BY zrodlo_etykiety) AS zrodlo_etykiety,
       string_agg(DISTINCT typ_zdarzenia, ', ' ORDER BY typ_zdarzenia) AS typ_zdarzenia,
       string_agg(DISTINCT metoda_platnosci, ', ' ORDER BY metoda_platnosci) AS metoda_platnosci,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max,
       round(sum(kwota_straty_pln), 2) AS strata_pln
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
```

### Zapytanie 5a_decyzje

```sql
SELECT r.decyzja_regul, r.przegladniete, r.decyzja_analityka,
       count(*) AS zdarzenia,
       count(e.id_zdarzenia) AS z_etykieta,
       round(100 * count(e.id_zdarzenia) / count(*), 3) AS z_etykieta_pct
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 5b_kolejka

```sql
WITH dni AS (
    SELECT timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien,
           count(*) AS kolejka,
           count(*) FILTER (WHERE przegladniete) AS przejrzane
    FROM ryzyko_zdarzenia
    WHERE decyzja_regul = 'kolejka'
    GROUP BY 1
)
SELECT count(*) AS dni,
       round(avg(kolejka), 1) AS kolejka_srednio,
       round(avg(przejrzane), 1) AS przejrzane_srednio,
       max(przejrzane) AS przejrzane_max,
       count(*) FILTER (WHERE kolejka > 100) AS dni_kolejka_ponad_100,
       count(*) FILTER (WHERE przejrzane < kolejka) AS dni_z_nieprzejrzanymi,
       max(kolejka) FILTER (WHERE dzien = DATE '2026-09-30') AS kolejka_2026_09_30,
       max(przejrzane) FILTER (WHERE dzien = DATE '2026-09-30') AS przejrzane_2026_09_30
FROM dni
```

### Zapytanie 7_strefy

```sql
WITH r AS (
    SELECT id_zrodla, typ_zdarzenia, data_czas_utc, timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC') AS lokalny FROM ryzyko_zdarzenia
),
zmiana_czasu(dzien) AS (VALUES (DATE '2024-03-31'), (DATE '2025-03-30'), (DATE '2026-03-29'))
SELECT 'esklep_zamowienia.data_czas' AS kolumna, count(*) AS pary,
       count(*) FILTER (WHERE z.data_czas = r.lokalny) AS zgodne_z_lokalnym,
       count(*) FILTER (WHERE z.data_czas = r.data_czas_utc) AS zgodne_z_utc,
       count(*) FILTER (WHERE z.data_czas <> r.lokalny AND hour(z.data_czas) = 2
                          AND z.data_czas::DATE IN (SELECT dzien FROM zmiana_czasu))
           AS niezgodne_w_godzinie_ktorej_nie_ma
FROM r JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla
WHERE r.typ_zdarzenia = 'zamowienie'
UNION ALL
SELECT 'club_punkty_operacje.data_czas', count(*),
       count(*) FILTER (WHERE p.data_czas = r.lokalny),
       count(*) FILTER (WHERE p.data_czas = r.data_czas_utc),
       count(*) FILTER (WHERE p.data_czas <> r.lokalny AND hour(p.data_czas) = 2
                          AND p.data_czas::DATE IN (SELECT dzien FROM zmiana_czasu))
FROM r JOIN club_punkty_operacje p ON p.id_operacji = r.id_zrodla
WHERE r.typ_zdarzenia = 'punkty'
UNION ALL
SELECT 'zwroty.data_zgloszenia (dzień)', count(*),
       count(*) FILTER (WHERE w.data_zgloszenia = r.lokalny::DATE),
       count(*) FILTER (WHERE w.data_zgloszenia = r.data_czas_utc::DATE),
       NULL
FROM r JOIN zwroty w ON w.id_zwrotu = r.id_zrodla
WHERE r.typ_zdarzenia = 'zwrot'
```

### Zapytanie 8_platnosci

```sql
WITH p AS (
    SELECT (epoch(z.data_czas) - epoch(r.data_czas_utc)) / 3600 AS przesuniecie_h,
           epoch(p.data_czas - z.data_czas) AS sekundy
    FROM platnosci p
    JOIN esklep_zamowienia z USING (id_zamowienia)
    JOIN ryzyko_zdarzenia r ON r.id_zrodla = z.id_zamowienia AND r.typ_zdarzenia = 'zamowienie'
)
SELECT CASE przesuniecie_h WHEN 1 THEN 'zima (UTC+1)' WHEN 2 THEN 'lato (UTC+2)' ELSE 'godzina, której nie ma' END
           AS okres,
       count(*) AS platnosci,
       min(sekundy) AS odstep_min_s,
       quantile_disc(sekundy, 0.5) AS odstep_mediana_s,
       max(sekundy) AS odstep_max_s,
       count(*) FILTER (WHERE sekundy >= 0) AS po_zamowieniu
FROM p
GROUP BY 1
ORDER BY 1
```

### Zapytanie 9a_pierwsze_uzycie

```sql
WITH karta AS (
    SELECT id_karty, min(data_czas) AS t FROM platnosci WHERE id_karty IS NOT NULL GROUP BY 1
),
urzadzenie AS (
    SELECT id_urzadzenia, min(t) AS t, min(t) FILTER (WHERE zrodlo = 'zamowienie') AS t_zamowienia
    FROM (
        SELECT id_urzadzenia, data_czas AS t, 'zamowienie' AS zrodlo FROM esklep_zamowienia
        UNION ALL
        SELECT id_urzadzenia, data_czas, 'punkty' FROM club_punkty_operacje WHERE id_urzadzenia IS NOT NULL
        UNION ALL
        SELECT id_urzadzenia, timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC'), 'zdarzenie' FROM ryzyko_zdarzenia WHERE id_urzadzenia IS NOT NULL
    )
    GROUP BY 1
),
konto AS (
    SELECT id_konta, min(data_czas)::DATE AS dzien FROM esklep_zamowienia GROUP BY 1
)
SELECT 'karty_platnicze.pierwsze_uzycie wobec pierwszej płatności kartą' AS porownanie,
       count(*) AS wiersze_z_uzyciem,
       count(*) FILTER (WHERE k.pierwsze_uzycie = p.t) AS rowne,
       count(*) FILTER (WHERE k.pierwsze_uzycie < p.t) AS wczesniej,
       count(*) FILTER (WHERE k.pierwsze_uzycie > p.t) AS pozniej
FROM karty_platnicze k JOIN karta p USING (id_karty)
UNION ALL
SELECT 'urzadzenia.pierwsze_widziane wobec pierwszego zamówienia, operacji albo zdarzenia',
       count(*),
       count(*) FILTER (WHERE u.pierwsze_widziane = p.t),
       count(*) FILTER (WHERE u.pierwsze_widziane < p.t),
       count(*) FILTER (WHERE u.pierwsze_widziane > p.t)
FROM urzadzenia u JOIN urzadzenie p USING (id_urzadzenia)
UNION ALL
SELECT 'urzadzenia.pierwsze_widziane wobec pierwszego zamówienia',
       count(*),
       count(*) FILTER (WHERE u.pierwsze_widziane = p.t_zamowienia),
       count(*) FILTER (WHERE u.pierwsze_widziane < p.t_zamowienia),
       count(*) FILTER (WHERE u.pierwsze_widziane > p.t_zamowienia)
FROM urzadzenia u JOIN urzadzenie p USING (id_urzadzenia)
WHERE p.t_zamowienia IS NOT NULL
UNION ALL
SELECT 'esklep_konta.data_zalozenia wobec dnia pierwszego zamówienia',
       count(*),
       count(*) FILTER (WHERE k.data_zalozenia = p.dzien),
       count(*) FILTER (WHERE k.data_zalozenia < p.dzien),
       count(*) FILTER (WHERE k.data_zalozenia > p.dzien)
FROM esklep_konta k JOIN konto p USING (id_konta)
```

### Zapytanie 9b_karty_bez_platnosci

```sql
SELECT count(*) AS karty,
       count(*) FILTER (WHERE id_karty NOT IN (SELECT id_karty FROM platnosci WHERE id_karty IS NOT NULL))
           AS bez_platnosci,
       count(*) FILTER (WHERE id_karty NOT IN (SELECT id_karty FROM platnosci WHERE id_karty IS NOT NULL)
                          AND pierwsze_uzycie < TIMESTAMP '2024-01-01') AS bez_platnosci_uzyte_przed_2024,
       count(*) FILTER (WHERE pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00') AS pierwsze_uzycie_2023_01_01,
       count(*) FILTER (WHERE pierwsze_uzycie = TIMESTAMP '2023-01-01 00:00:00'
                          AND id_karty IN (SELECT id_karty FROM ryzyko_zdarzenia WHERE id_karty IS NOT NULL))
           AS pierwsze_uzycie_2023_01_01_w_zdarzeniach
FROM karty_platnicze
```

### Zapytanie 9c_konta_po_zamowieniu

```sql
WITH konto AS (SELECT id_konta, min(data_czas)::DATE AS dzien FROM esklep_zamowienia GROUP BY 1),
po AS (SELECT k.* FROM esklep_konta k JOIN konto p USING (id_konta) WHERE k.data_zalozenia > p.dzien)
SELECT count(*) AS konta,
       string_agg(DISTINCT status, ', ' ORDER BY status) AS status_dzis,
       string_agg(DISTINCT email_domena, ', ' ORDER BY email_domena) AS domena,
       count(id_czlonka) AS z_kartą_club,
       (SELECT count(*) FROM ryzyko_zdarzenia WHERE id_konta IN (SELECT id_konta FROM po)) AS zdarzenia,
       (SELECT count(*) FROM ryzyko_etykiety JOIN ryzyko_zdarzenia USING (id_zdarzenia)
        WHERE id_konta IN (SELECT id_konta FROM po)) AS zdarzenia_z_etykieta
FROM po
```

### Zapytanie 11_status_konta

```sql
SELECT k.status AS status_konta_dzis,
       count(DISTINCT k.id_konta) AS konta_ze_zdarzeniami,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE r.decyzja_regul = 'przepusc') AS przepuszczone_przez_reguly,
       count(*) FILTER (WHERE z.status_zamowienia = 'zrealizowane') AS zamowienia_zrealizowane,
       strftime(max(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')), '%Y-%m-%d %H:%M') AS ostatnie_zdarzenie
FROM ryzyko_zdarzenia r
JOIN esklep_konta k USING (id_konta)
LEFT JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla AND r.typ_zdarzenia = 'zamowienie'
GROUP BY 1
ORDER BY 2 DESC
```

### Zapytanie 12_zwroty_przyjecie

```sql
WITH w AS (
    SELECT CASE WHEN data_zgloszenia < DATE '2026-09-23' THEN '2026-06-01 – 2026-09-22'
                ELSE strftime(data_zgloszenia, '%Y-%m-%d') END AS zgloszone,
           datediff('day', data_zgloszenia, data_przyjecia) AS dni,
           data_przyjecia,
           wynik_inspekcji
    FROM zwroty
    WHERE kanal = 'e-sklep' AND data_zgloszenia >= DATE '2026-06-01'
)
SELECT zgloszone,
       count(*) AS zwroty_esklepu,
       min(dni) AS dni_min,
       round(avg(dni), 2) AS dni_srednio,
       max(dni) AS dni_max,
       count(*) FILTER (WHERE data_przyjecia = DATE '2026-09-30') AS przyjete_2026_09_30,
       count(*) FILTER (WHERE data_przyjecia > DATE '2026-09-30') AS przyjete_po_eksporcie,
       count(wynik_inspekcji) AS z_wynikiem_inspekcji
FROM w
GROUP BY 1
ORDER BY 1
```

### Zapytanie 13a_weryfikacja

```sql
SELECT p.typ,
       count(*) AS operacje,
       count(p.id_zamowienia_weryfikujacego) AS z_transakcja_weryfikujaca,
       count(t.id_transakcji) AS transakcja_istnieje,
       count(*) FILTER (WHERE t.data_czas > p.data_czas) AS transakcja_po_operacji,
       round(100 * count(*) FILTER (WHERE t.data_czas > p.data_czas) / nullif(count(t.id_transakcji), 0), 2)
           AS transakcja_po_operacji_pct,
       round(quantile_cont(epoch(t.data_czas - p.data_czas) / 86400, 0.5), 1) AS odstep_mediana_dni,
       round(max(epoch(t.data_czas - p.data_czas) / 86400), 1) AS odstep_max_dni
FROM club_punkty_operacje p
LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = p.id_zamowienia_weryfikujacego
GROUP BY 1
ORDER BY 1
```

### Zapytanie 13b_weryfikacja_polecen_miesiace

```sql
SELECT strftime(p.data_czas, '%Y-%m') AS miesiac_polecenia,
       count(*) AS polecenia,
       count(t.id_transakcji) AS z_transakcja_weryfikujaca,
       round(100 * count(t.id_transakcji) / count(*), 1) AS z_transakcja_pct,
       round(quantile_cont(epoch(t.data_czas - p.data_czas) / 86400, 0.5), 1) AS odstep_mediana_dni
FROM club_punkty_operacje p
LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = p.id_zamowienia_weryfikujacego
WHERE p.typ = 'polecenie' AND p.data_czas >= TIMESTAMP '2025-10-01'
GROUP BY 1
ORDER BY 1
```

### Zapytanie 14a_miesiace

```sql
WITH z AS (
    SELECT r.typ_zdarzenia, strftime(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC'), '%Y-%m') AS miesiac, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
),
m AS (
    SELECT coalesce(miesiac, 'razem') AS miesiac,
           count(*) AS zdarzenia,
           count(typ_naduzycia) AS z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'zamowienie') AS zamowienia,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'zwrot') AS zwroty,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'zwrot') AS zwroty_z_etykieta,
           count(*) FILTER (WHERE typ_zdarzenia = 'punkty') AS punkty,
           count(typ_naduzycia) FILTER (WHERE typ_zdarzenia = 'punkty') AS punkty_z_etykieta
    FROM z
    GROUP BY ROLLUP (miesiac)
)
SELECT miesiac,
       zdarzenia, z_etykieta, round(100 * z_etykieta / zdarzenia, 3) AS stopa_pct,
       zamowienia, zamowienia_z_etykieta, round(100 * zamowienia_z_etykieta / zamowienia, 3) AS stopa_zamowien_pct,
       zwroty, zwroty_z_etykieta, round(100 * zwroty_z_etykieta / zwroty, 3) AS stopa_zwrotow_pct,
       punkty, punkty_z_etykieta, round(100 * punkty_z_etykieta / punkty, 3) AS stopa_punktow_pct
FROM m
ORDER BY miesiac = 'razem', miesiac
```

### Zapytanie 14b_miesiac_utc

```sql
SELECT count(*) FILTER (WHERE strftime(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC'), '%Y-%m') <> strftime(data_czas_utc, '%Y-%m'))
           AS zdarzenia_w_innym_miesiacu_wg_utc,
       count(*) FILTER (WHERE data_czas_utc < TIMESTAMP '2024-01-01') AS zdarzenia_2023_wg_utc
FROM ryzyko_zdarzenia
```

### Zapytanie 15_miesiace_typy

```sql
WITH z AS (
    SELECT strftime(timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC'), '%Y-%m') AS miesiac, e.typ_naduzycia, zam.status_zamowienia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON zam.id_zamowienia = r.id_zrodla AND r.typ_zdarzenia = 'zamowienie'
)
SELECT coalesce(miesiac, 'razem') AS miesiac,
       count(*) FILTER (WHERE typ_naduzycia = 'blik') AS blik,
       count(*) FILTER (WHERE typ_naduzycia = 'karta') AS karta,
       count(*) FILTER (WHERE typ_naduzycia = 'raty') AS raty,
       count(*) FILTER (WHERE typ_naduzycia = 'zwrot') AS zwrot,
       count(*) FILTER (WHERE typ_naduzycia = 'punkty') AS punkty,
       count(*) FILTER (WHERE status_zamowienia = 'chargeback') AS status_chargeback,
       count(*) FILTER (WHERE status_zamowienia = 'wstrzymane') AS status_wstrzymane
FROM z
GROUP BY ROLLUP (miesiac)
ORDER BY miesiac NULLS LAST
```

### Zapytanie 16a_metody_platnosci

```sql
SELECT metoda_platnosci,
       strftime(min(data_czas), '%Y-%m-%d') AS pierwsze_zamowienie,
       count(*) AS zamowienia
FROM esklep_zamowienia
GROUP BY 1
ORDER BY 2, 1
```

### Zapytanie 16b_punkty_kanaly

```sql
SELECT strftime(data_czas, '%Y-%m') AS miesiac,
       count(*) FILTER (WHERE kanal = 'aplikacja') AS aplikacja,
       count(*) FILTER (WHERE kanal = 'e-sklep') AS esklep,
       count(*) FILTER (WHERE kanal = 'salon') AS salon,
       count(*) AS razem
FROM club_punkty_operacje
WHERE typ <> 'korekta' AND data_czas >= TIMESTAMP '2025-02-01' AND data_czas < TIMESTAMP '2025-08-01'
GROUP BY 1
ORDER BY 1
```

## Pytania do sprawdzenia

Żadne z poniższych nie jest wnioskiem. Każde ma propozycję sprawdzianu i progu obalenia do zapisania przed
uruchomieniem.

- **P1. Czy spadek obserwowanej stopy w lipcu-wrześniu 2026 (0,153%, 0,130%, 0,049% wobec 0,176-0,181% wcześniej)
  to mniej nadużyć, czy etykiety, które jeszcze nie dotarły?** Co wiemy: etykiety docierają do 164 dni po zdarzeniu
  (raty), 115 (karta), 75 (punkty), 30 (blik) i 21 (zwrot) (tabela 4), a we wrześniu 2026 spadek widać we wszystkich trzech
  typach zdarzeń (tabela 14a). Proponowany sprawdzian: odtworzyć stan etykiet z wcześniejszego dnia odcięcia (np. 2025-12-31, tylko
  etykiety z `data_etykiety` do tego dnia) i policzyć tak samo stopę za miesiące przed nim. Próg obalenia wyjaśnienia
  „to opóźnienie etykiet”: jeśli przy wcześniejszym odcięciu ostatni miesiąc przed nim nie wygląda na spadek (stopa co
  najmniej 90% średniej z 6 wcześniejszych miesięcy), to opóźnienie nie tłumaczy obecnego spadku. Dopóki P1 nie jest
  sprawdzone, ostatnich miesięcy nie używamy jako zbioru oceny bez korekty na opóźnienie.
- **P2. Dlaczego etykiet `karta` jest 16-22 miesięcznie do 2024-05, a od 2024-06 do 2026-06 tylko 5-13?** W tym samym miesiącu
  w danych pojawia się BLIK (tabela 16a) i etykiety `blik` (tabela 15). Proponowany sprawdzian: stopa etykiet `karta`
  na zamówienia opłacone kartą przed i po 2024-06; jeśli spadła tak samo jak liczba etykiet, zmieniła się częstość
  nadużyć kartowych, a nie tylko liczba płatności kartą.
- **P3. Czy etykiety `raty` przed 2024-03 i `blik` przed 2024-06 nie istnieją tylko dlatego, że nie było tych metod
  płatności?** Tabela 16a pokazuje, że pierwsze zamówienie na raty jest z 2024-03-01, a z BLIK z 2024-06-01, więc
  zera w tabeli 15 przed tymi datami nie znaczą „brak nadużyć”. Do potwierdzenia u właściciela danych.
- **P4. Czy przed 2025-05 nie było nadużyć punktowych, czy nikt ich nie oznaczał?** Etykiet `punkty` jest 0 przez 16
  miesięcy, a od 2025-05 rosną do 38-40 miesięcznie; w tym samym miesiącu operacji punktowych jest ponad dwa razy
  więcej, głównie w aplikacji (tabele 15 i 16b). Brak etykiety nie znaczy „uczciwe”. Pytanie do zespołu Club: od kiedy
  działa `audyt_club` i co zmieniło się w aplikacji w maju 2025.
- **P5. Dlaczego stopa zwrotów z etykietą spada z 1,276% (2024-01) do 0,416-0,518% w 2026-01 – 2026-08, a stopa ogólna przez 30
  miesięcy stoi w 0,176-0,181%, mimo że typy zmieniają się w różne strony?** Do sprawdzenia: czy magazyn zwrotów
  sprawdza dziś tyle samo zwrotów co w 2024 (etykieta pochodzi z `magazyn_zwrotow`) i czy liczba etykiet nie jest
  ograniczona stałą liczbą spraw, które ktoś zdąży potwierdzić.

## Pytania do właściciela danych

- **W1.** Jak powstaje etykieta dla zdarzenia zablokowanego przez reguły (173 takie etykiety, tabela 5a): czy
  zablokowane zdarzenie mogło się mimo to odbyć, czy etykieta dotyczy próby, która została zatrzymana?
- **W2.** Skąd wynik inspekcji i waga dla zwrotów zgłoszonych w dniu eksportu (tabela 12)? Czy `data_przyjecia`,
  `waga_zwrotu_kg` i `wynik_inspekcji` są uzupełniane po eksporcie?
- **W3.** Co oznacza `data_zalozenia` dla 22 dziś zablokowanych kont założonych po swoim pierwszym zamówieniu
  (tabela 9c): ponowną rejestrację, scalenie kont czy błąd?
- **W4.** Czy kolumny `esklep_konta` (e-mail, jednorazowa domena, telefon, kraj, karta Club) to wartości z dnia
  założenia konta, czy z dnia eksportu? Reguły R07 i R13 na nich stoją, a dane nie mają historii zmian.
- **W5.** Kiedy analityk podejmuje decyzję: czy jest gdzieś czas przeglądu? Bez niego nie wiemy, czy decyzje
  z ostatniego dnia danych (100 na 141 zdarzeń z kolejki) istniały w chwili eksportu (D14).
- **W6.** Czy transakcja weryfikująca polecenie (`id_zamowienia_weryfikujacego`) jest dopisywana później i czy dla
  poleceń z września 2026 ktoś wybrał ją inaczej niż wcześniej (mediana odstępu 6,5 dnia wobec 20,2-24,2, tabela 13b)?
