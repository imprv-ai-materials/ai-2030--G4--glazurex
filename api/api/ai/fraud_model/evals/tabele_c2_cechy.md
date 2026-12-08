### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Tabela ma jeden wiersz na każde zdarzenie od 2024-01-01, a cechy są puste dokładnie wtedy, kiedy mówi katalog, i mieszczą się w zakresie | liczba wierszy i kluczy wobec `ryzyko_zdarzenia`; 19 reguł pustości i zakresu (tabela 11) | inna liczba wierszy albo choć jedno naruszenie | 1 304 030 wierszy i 1 304 030 kluczy na 1 304 030 zdarzeń; 0 naruszeń | nie obalił |
| S2 | Żadna cecha nie korzysta z danych późniejszych niż zdarzenie | cechy policzone od nowa na danych obciętych w chwili C wobec tabeli, dla zdarzeń sprzed C; 4 chwile C (tabela 7) | inna liczba zdarzeń albo choć jedna różna wartość | 2024-03-15 18:00: 69 100 zdarzeń, 0 różnic; 2025-05-15 12:00: 540 375 zdarzeń, 0 różnic; 2026-01-01 00:00: 872 936 zdarzeń, 0 różnic; 2026-09-30 12:00: 1 302 736 zdarzeń, 0 różnic | nie obalił |
| S3 | Żadna cecha nie korzysta z decyzji o zdarzeniu ani z tego, co wiadomo dopiero po nim | cechy policzone od nowa po wyczyszczeniu decyzji reguł i analityków, statusów, etykiet i danych przyjęcia zwrotu oraz po zamianie prób z kodem 59 na próby przyjęte; nazwy tych kolumn w zapytaniach poza komentarzami | choć jedna różna wartość albo choć jedno użycie nazwy | 1 304 030 z 1 304 030 zdarzeń sparowanych, 0 różnic (5 634 prób z kodem 59 zamienionych); 0 użyć nazw | nie obalił |
| S4 | Zapytania liczą cechy tak, jak opisuje je katalog | niezależne przeliczenie w pandas, zdarzenie po zdarzeniu, dla losowej próby (ziarno 0) | choć jedna różna wartość | 4 000 zdarzeń (1 000 każdego typu i 1 000 z puli 41 960 z rzadką wartością), 0 różnic | nie obalił |
| S5 R01 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 99,85% | nie obalił |
| S5 R05 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 100,00% | nie obalił |
| S5 R06 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 99,77% | nie obalił |
| S5 R12 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 100,00% | nie obalił |
| S6 | Liczenie w czasie lokalnym nie zmienia kolejności zdarzeń w żadnej cesze | zdarzenia z godziny zmiany czasu, które mają w tej samej godzinie inny wiersz z tego samego urządzenia albo konta (tabela 9) | choć jedno takie zdarzenie | 20 z 25 zdarzeń z godzin zmiany czasu | obalił |
| S6b | W zdarzeniach z S6 czas lokalny nie zmienia żadnej cechy, bo jedyne wiersze z tej samej godziny to próby płatności za samo zamówienie (dopisany po wyniku S6) | pary z S6: czy wiersz to próba za samo zamówienie i czy w czasie lokalnym jest przed zamówieniem (tabela 9) | choć jedna inna para albo próba nie przed zamówieniem | 21 par; 0 innych niż próba za samo zamówienie; 0 prób nie przed zamówieniem | nie obalił |
| S7 zamówienie | Historia kont na początku 2024 jest tak samo pełna jak rok później | odsetek zdarzeń bez wcześniejszej aktywności konta w styczniu 2024 wobec stycznia 2025 (tabela 10) | różnica ponad 5 punktów procentowych | 56,19% wobec 40,84% (różnica 15,35 pp) | obalił |
| S7 operacja punktowa | Historia kont na początku 2024 jest tak samo pełna jak rok później | odsetek zdarzeń bez wcześniejszej aktywności konta w styczniu 2024 wobec stycznia 2025 (tabela 10) | różnica ponad 5 punktów procentowych | 97,27% wobec 55,80% (różnica 41,47 pp) | obalił |

### Tabela 2. Kolumny tabeli `cechy_zdarzen` (z `katalog.yaml`)

| Kolumna | Grupa | Co znaczy | Pusta, gdy |
|---|---|---|---|
| `id_zdarzenia` | klucz | Numer zdarzenia z `ryzyko_zdarzenia`. | nigdy |
| `czas_lokalny` | klucz | Chwila zdarzenia w czasie lokalnym Europe/Warsaw, przeliczona z `data_czas_utc`; każda cecha liczy tylko dane sprzed tej chwili. | nigdy |
| `typ_zdarzenia` | zdarzenie | Typ zdarzenia z `ryzyko_zdarzenia`, czyli zamówienie e-sklepu (`zamowienie`), zwrot e-sklepu (`zwrot`) albo operacja punktowa Club (`punkty`). | nigdy |
| `rodzaj_zdarzenia` | zdarzenie | Typ zdarzenia z operacją punktową rozbitą według `club_punkty_operacje.typ` na wymianę, polecenie i opinię, bo te trzy operacje mają zupełnie inne kwoty. | nigdy |
| `kwota_pln` | zdarzenie | Kwota zdarzenia w złotych, czyli wartość brutto zamówienia albo zwrotu, a przy operacji punktowej wartość punktów po 0,05 zł za punkt. | nigdy |
| `metoda_platnosci` | zdarzenie | Metoda płatności zamówienia (karta, blik, przelew, raty, pobranie). | zdarzenie nie jest zamówieniem |
| `godzina_lokalna` | zdarzenie | Godzina zdarzenia w czasie lokalnym, od 0 do 23. | nigdy |
| `zamowienia_urzadzenia_1h` | predkosc | Ile zamówień złożono z tego samego urządzenia w ciągu godziny przed zdarzeniem, bez samego zdarzenia. | zdarzenie nie ma urządzenia |
| `zamowienia_urzadzenia_24h` | predkosc | Ile zamówień złożono z tego samego urządzenia w ciągu 24 h przed zdarzeniem, bez samego zdarzenia. | zdarzenie nie ma urządzenia |
| `konta_urzadzenia_7d` | predkosc | Ile różnych kont e-sklepu złożyło z tego urządzenia zamówienie albo zwrot w ciągu 7 dni przed zdarzeniem, licząc też konto samego zdarzenia, jeśli to zamówienie albo zwrot. | zdarzenie nie ma urządzenia |
| `karty_konta_24h` | predkosc | Ile różnych kart płatniczych pojawiło się w próbach płatności za zamówienia konta e-sklepu w ciągu 24 h przed zdarzeniem, z próbami za samo zamówienie i z próbami zablokowanymi, bo kartę podaje klient, a nie reguły. | zdarzenie jest operacją punktową |
| `odmowy_urzadzenia_60min` | predkosc | Ile prób płatności za zamówienia z tego urządzenia bank odrzucił w ciągu 60 minut przed zdarzeniem, z próbami za samo zamówienie, ale bez kodu 59, którym bramka zapisuje blokadę reguł. | zdarzenie nie ma urządzenia |
| `wiek_konta_dni` | historia_konta | Ile dni minęło od założenia konta zdarzenia (konta e-sklepu albo rejestracji w Club) do dnia zdarzenia, a gdy kartoteka podaje datę późniejszą niż pierwsza aktywność konta, to od dnia tej aktywności. | nigdy |
| `wczesniejsze_zdarzenia_konta` | historia_konta | Ile aktywności miało konto zdarzenia przed tym zdarzeniem, czyli zamówień i zwrotów konta e-sklepu albo operacji punktowych członka Club. | nigdy |
| `kwota_do_mediany_konta` | historia_konta | Kwota zdarzenia podzielona przez medianę kwot wcześniejszych zdarzeń tego samego rodzaju na koncie zdarzenia (1 to kwota typowa dla konta, 5 to pięć razy więcej niż zwykle). | konto nie ma wcześniejszych zdarzeń tego samego rodzaju |
| `nowe_urzadzenie_konta` | historia_konta | Czy konto zdarzenia ma wcześniejszą aktywność, ale żadnej z tego urządzenia. | zdarzenie nie ma urządzenia albo konto nie ma wcześniejszej aktywności |
| `zmiana_adresu_na_paczkomat` | historia_konta | Czy zamówienie idzie do paczkomatu, do którego konto wcześniej nie wysyłało, choć miało już wcześniejsze dostawy. | zdarzenie nie jest zamówieniem albo konto nie ma wcześniejszych zamówień z adresem dostawy |
| `zwroty_konta_90d` | typ | Ile zwrotów zgłosiło konto e-sklepu w ciągu 90 dni przed zdarzeniem. | zdarzenie jest operacją punktową |
| `polecenia_czlonka_bez_weryfikacji` | typ | Ile poleceń członka Club złożonych co najmniej 46 dni przed zdarzeniem nie miało do chwili zdarzenia zamówienia weryfikującego, choć w 2025 roku weryfikacja przychodziła najpóźniej po 45,63 dnia. | zdarzenie nie ma członka Club |
| `wymiany_punktow_czlonka_24h` | typ | Ile wymian punktów zrobił członek Club w ciągu 24 h przed zdarzeniem. | zdarzenie nie ma członka Club |

### Tabela 3a. Operacje punktowe a konto e-sklepu w `ryzyko_zdarzenia.id_konta`

| Operacje punktowe z `id_konta` | Konto założone po dniu operacji | W tym konto bez zamówienia przed operacją |
|---|---|---|
| 316 574 | 16 800 | 16 800 |

### Tabela 3b. Próby płatności z kodem 59 według decyzji reguł

| Decyzja reguł | Zamówienia z próbami płatności | Z próbą z kodem 59 | Z próbą przyjętą (`ok`) |
|---|---|---|---|
| blokada | 5 634 | 5 634 | 0 |
| kolejka | 56 676 | 0 | 56 676 |
| przepusc | 681 613 | 0 | 681 613 |

### Tabela 3c. Polecenia i ich transakcje weryfikujące według roku polecenia

| Rok | Polecenia | Z transakcją weryfikującą | Weryfikacja po poleceniu | Weryfikacja przed poleceniem | Najdłuższe oczekiwanie (dni) |
|---|---|---|---|---|---|
| 2025 | 25 253 | 23 211 | 22 893 | 318 | 45,63 |
| 2026 | 29 408 | 27 083 | 26 528 | 555 | 45,76 |

### Tabela 3d. Ile zdarzeń dotyczą dwie ostrożne decyzje

| Decyzja | Zdarzenia, których dotyczy |
|---|---|
| próby płatności za zamówienia złożone po zdarzeniu pomijamy: zdarzenia, którym przybyłaby odmowa | 0 |
| to samo: zdarzenia z pominiętą próbą z kartą | 5 |
| wiek konta od pierwszej aktywności: zamówienia konta założonego w kartotece po dniu zamówienia | 36 |
| to samo: zwroty | 30 |
| to samo: operacje punktowe członka zarejestrowanego po dniu operacji | 15 |

### Tabela 4. Zdarzenia w tabeli według rodzaju i metody płatności

| Typ zdarzenia | Rodzaj zdarzenia | Zdarzenia | Kwota (zł): najmniej | mediana | najwięcej |
|---|---|---|---|---|---|
| operacja punktowa | opinia | 101 077 | 10,00 | 10,00 | 10,00 |
| operacja punktowa | polecenie | 54 661 | 50,00 | 50,00 | 50,00 |
| operacja punktowa | wymiana | 253 180 | 1,50 | 33,00 | 1 399,00 |
| zamówienie | zamowienie | 795 222 | 5,97 | 174,27 | 33 039,60 |
| zwrot | zwrot | 99 890 | 3,68 | 161,47 | 20 923,44 |

| Metoda płatności zamówienia | Zamówienia |
|---|---|
| blik | 289 551 |
| karta | 243 740 |
| pobranie | 51 299 |
| przelew | 199 932 |
| raty | 10 700 |

### Tabela 5. Rozkład cech według typu zdarzenia

| Cecha | zamówienie: mediana / 90. perc. / 99. perc. / najwięcej | zwrot: mediana / 90. perc. / 99. perc. / najwięcej | operacja punktowa: mediana / 90. perc. / 99. perc. / najwięcej |
|---|---|---|---|
| `kwota_pln` | 174,27 / 625,85 / 2 349,05 / 33 039,60 | 161,47 / 534,51 / 1 861,41 / 20 923,44 | 28,00 / 77,50 / 404,50 / 1 399,00 |
| `godzina_lokalna` | 16 / 21 / 23 / 23 | 14 / 19 / 21 / 23 | 15 / 20 / 23 / 23 |
| `zamowienia_urzadzenia_1h` | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1; puste 42,89% |
| `zamowienia_urzadzenia_24h` | 0 / 0 / 0 / 2 | 0 / 0 / 0 / 2 | 0 / 0 / 0 / 2; puste 42,89% |
| `konta_urzadzenia_7d` | 1 / 1 / 1 / 4 | 1 / 1 / 1 / 3 | 0 / 0 / 1 / 2; puste 42,89% |
| `karty_konta_24h` | 0 / 1 / 1 / 3 | 0 / 0 / 0 / 2 | pusta |
| `odmowy_urzadzenia_60min` | 0 / 0 / 1 / 4 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1; puste 42,89% |
| `wiek_konta_dni` | 507 / 1 248 / 2 060 / 3 858 | 577 / 1 269 / 2 038 / 3 814 | 1 896 / 4 425 / 5 845 / 6 798 |
| `wczesniejsze_zdarzenia_konta` | 1 / 7 / 13 / 204 | 3 / 9 / 15 / 203 | 1 / 4 / 79 / 163 |
| `kwota_do_mediany_konta` | 1,01 / 3,43 / 20,74 / 498,31; puste 38,46% | 1,02 / 3,32 / 11,86 / 569,82; puste 67,25% | 1,00 / 3,33 / 16,35 / 132,00; puste 60,81% |
| `nowe_urzadzenie_konta` | tak: 5,92%; puste 38,46% | tak: 0,00% | tak: 15,85%; puste 63,37% |
| `zmiana_adresu_na_paczkomat` | tak: 2,64%; puste 39,81% | pusta | pusta |
| `zwroty_konta_90d` | 0 / 0 / 1 / 5 | 0 / 0 / 1 / 5 | pusta |
| `polecenia_czlonka_bez_weryfikacji` | 0 / 0 / 0 / 4; puste 44,63% | 0 / 0 / 0 / 3; puste 30,89% | 0 / 0 / 0 / 4 |
| `wymiany_punktow_czlonka_24h` | 0 / 0 / 0 / 2; puste 44,63% | 0 / 0 / 0 / 1; puste 30,89% | 0 / 0 / 0 / 2 |

### Tabela 6. Jak rzadkie są wartości odbiegające od zwykłego zdarzenia

| Wartość cechy | zamówienie: zdarzenia (% typu) | zwrot: zdarzenia (% typu) | operacja punktowa: zdarzenia (% typu) |
|---|---|---|---|
| zamówienie z tego urządzenia w ostatniej godzinie | 141 (0,018%) | 20 (0,020%) | 109 (0,027%) |
| co najmniej 2 zamówienia z urządzenia w 24 h | 9 (0,001%) | 2 (0,002%) | 7 (0,002%) |
| co najmniej 2 konta e-sklepu na urządzeniu w 7 dniach | 725 (0,091%) | 107 (0,107%) | 23 (0,006%) |
| co najmniej 2 karty na koncie w 24 h | 6 586 (0,828%) | 1 (0,001%) | – |
| odmowa banku z urządzenia w 60 min | 22 171 (2,788%) | 1 (0,001%) | 3 (0,001%) |
| co najmniej 3 odmowy banku z urządzenia w 60 min | 562 (0,071%) | 0 (0,000%) | 0 (0,000%) |
| konto młodsze niż 7 dni | 103 515 (13,017%) | 989 (0,990%) | 90 (0,022%) |
| konto bez wcześniejszej aktywności | 305 857 (38,462%) | 0 (0,000%) | 175 740 (42,977%) |
| kwota co najmniej 5 razy wyższa niż mediana konta | 29 322 (3,687%) | 1 590 (1,592%) | 10 759 (2,631%) |
| nowe urządzenie konta | 28 981 (3,644%) | 0 (0,000%) | 23 741 (5,806%) |
| zmiana adresu na paczkomat | 12 613 (1,586%) | – | – |
| zwrot konta w 90 dniach | 31 619 (3,976%) | 6 451 (6,458%) | – |
| polecenie członka bez weryfikacji | 2 099 (0,264%) | 282 (0,282%) | 2 755 (0,674%) |
| wymiana punktów członka w 24 h | 669 (0,084%) | 120 (0,120%) | 623 (0,152%) |

### Tabela 7. Obcięcie danych w chwili C (S2)

| Chwila C (czas lokalny) | Zdarzenia sprzed C w kopii | W tabeli | Sparowane | Z nich w 24 h przed C | Różne wartości |
|---|---|---|---|---|---|
| 2024-03-15 18:00 | 69 100 | 69 100 | 69 100 | 1 175 | 0 |
| 2025-05-15 12:00 | 540 375 | 540 375 | 540 375 | 1 649 | 0 |
| 2026-01-01 00:00 | 872 936 | 872 936 | 872 936 | 1 019 | 0 |
| 2026-09-30 12:00 | 1 302 736 | 1 302 736 | 1 302 736 | 1 541 | 0 |

### Tabela 8. Reguły RULES-22 wobec cech (S5)

| Reguła | Warunek na cechach | Trafienia reguły | Spełnia warunek | Jedno i drugie | Czułość | Precyzja | Spełnia warunek bez trafienia: typ i metoda płatności |
|---|---|---|---|---|---|---|---|
| R01 | `c.kwota_pln > 2000 AND c.wiek_konta_dni < 7` | 2 733 | 2 737 | 2 733 | 100,00% | 99,85% | zwrot -: 4 |
| R05 | `c.odmowy_urzadzenia_60min >= 3` | 562 | 562 | 562 | 100,00% | 100,00% | – |
| R06 | `c.karty_konta_24h >= 2` | 6 572 | 6 587 | 6 572 | 100,00% | 99,77% | zamówienie blik: 5; zamówienie pobranie: 1; zamówienie przelew: 7; zamówienie raty: 1; zwrot -: 1 |
| R12 | `c.metoda_platnosci = 'raty' AND c.wiek_konta_dni < 30 AND c.kwota_pln > 3000` | 142 | 142 | 142 | 100,00% | 100,00% | – |

### Tabela 9. Zdarzenia z godzin zmiany czasu (S6 i S6b)

| Dzień | Zmiana na czas | Zdarzenia w godzinie | Z innym wierszem w tej godzinie | Pary | Pary inne niż próba za samo zamówienie | Próby za samo zamówienie nie przed zamówieniem |
|---|---|---|---|---|---|---|
| 2024-10-27 | zimowy | 6 | 5 | 5 | 0 | 0 |
| 2025-10-26 | zimowy | 5 | 3 | 3 | 0 | 0 |
| 2024-03-31 | letni | 6 | 6 | 7 | 0 | 0 |
| 2025-03-30 | letni | 0 | 0 | 0 | 0 | 0 |
| 2026-03-29 | letni | 8 | 6 | 6 | 0 | 0 |

### Tabela 10. Zdarzenia bez wcześniejszej aktywności konta w miesiącach (S7)

| Miesiąc | Zamówienia bez historii (%) | Zwroty bez historii (%) | Operacje punktowe bez historii (%) |
|---|---|---|---|
| 2024-01 | 56,19 | 0,00 | 97,27 |
| 2024-02 | 53,65 | 0,00 | 92,75 |
| 2024-03 | 52,60 | 0,00 | 86,15 |
| 2024-04 | 50,17 | 0,00 | 80,96 |
| 2024-05 | 48,88 | 0,00 | 77,14 |
| 2024-06 | 47,20 | 0,00 | 71,89 |
| 2024-07 | 45,45 | 0,00 | 67,90 |
| 2024-08 | 44,58 | 0,00 | 66,31 |
| 2024-09 | 43,39 | 0,00 | 63,88 |
| 2024-10 | 34,86 | 0,00 | 60,97 |
| 2024-11 | 34,87 | 0,00 | 58,85 |
| 2024-12 | 34,91 | 0,00 | 57,63 |
| 2025-01 | 40,84 | 0,00 | 55,80 |
| 2025-02 | 39,90 | 0,00 | 53,86 |
| 2025-03 | 39,30 | 0,00 | 53,41 |
| 2025-04 | 39,75 | 0,00 | 52,09 |
| 2025-05 | 39,12 | 0,00 | 45,59 |
| 2025-06 | 38,65 | 0,00 | 41,13 |
| 2025-07 | 36,82 | 0,00 | 38,75 |
| 2025-08 | 35,50 | 0,00 | 37,14 |
| 2025-09 | 35,51 | 0,00 | 35,55 |
| 2025-10 | 34,80 | 0,00 | 33,40 |
| 2025-11 | 32,16 | 0,00 | 32,90 |
| 2025-12 | 31,41 | 0,00 | 33,29 |
| 2026-01 | 32,46 | 0,00 | 32,16 |
| 2026-02 | 34,01 | 0,00 | 31,36 |
| 2026-03 | 33,91 | 0,00 | 30,18 |
| 2026-04 | 33,89 | 0,00 | 28,58 |
| 2026-05 | 33,07 | 0,00 | 28,40 |
| 2026-06 | 32,13 | 0,00 | 27,14 |
| 2026-07 | 31,03 | 0,00 | 26,41 |
| 2026-08 | 30,28 | 0,00 | 26,10 |
| 2026-09 | 31,47 | 0,00 | 25,86 |

### Tabela 11. Reguły pustości i zakresu (S1)

| Reguła | Zdarzenia, które ją łamią |
|---|---|
| metoda_platnosci pusta <=> nie zamówienie | 0 |
| zamowienia_urzadzenia_1h pusta <=> brak urządzenia | 0 |
| zamowienia_urzadzenia_24h pusta <=> brak urządzenia | 0 |
| konta_urzadzenia_7d pusta <=> brak urządzenia | 0 |
| odmowy_urzadzenia_60min pusta <=> brak urządzenia | 0 |
| karty_konta_24h pusta <=> operacja punktowa | 0 |
| zwroty_konta_90d pusta <=> operacja punktowa | 0 |
| polecenia_czlonka_bez_weryfikacji pusta <=> brak członka | 0 |
| wymiany_punktow_czlonka_24h pusta <=> brak członka | 0 |
| nowe_urzadzenie_konta pusta <=> brak urządzenia albo historii | 0 |
| zmiana_adresu_na_paczkomat niepusta poza zamówieniem | 0 |
| kwota_do_mediany_konta niepusta bez historii | 0 |
| wiek_konta_dni pusty albo ujemny | 0 |
| wczesniejsze_zdarzenia_konta pusta | 0 |
| licznik ujemny | 0 |
| zamówienia w 1 h ponad zamówienia w 24 h | 0 |
| godzina poza 0-23 | 0 |
| iloraz kwoty niedodatni | 0 |
| konto zamówienia albo zwrotu bez konta (konta_urzadzenia_7d = 0) | 0 |
