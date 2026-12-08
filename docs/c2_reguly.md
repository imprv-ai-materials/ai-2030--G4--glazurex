# C2: Jak działają reguły RULES-22: Q1 2026 jako punkt odniesienia dla kolejnych wersji

Data raportu: 2026-12-08 · Wersja: Nadużycia v0 (RULES-22, decyzje zapisane w danych; punkt odniesienia) · Stan
danych: eksport z 2026-09-30 · Zbiór oceny: zdarzenia z 2026-01-01 – 2026-03-31, czas lokalny Europe/Warsaw

## Wnioski

W Q1 2026 reguły RULES-22 dały 10 234 alerty na 127 181 zdarzeń: 564 blokady i 9 670 zdarzeń w kolejce, z których
analitycy przejrzeli 8 474 (94,2 dziennie), a 1 196 przeszło automatycznie po 24 h; zapisane decyzje odtwarzają się
z trafionych reguł bez jednego wyjątku (sprawdziany R1 i R2 nie obaliły). Z 225 nadużyć z etykietą jakakolwiek reguła
trafiła 46, zablokowano 14, analitycy odrzucili 24, a 187 przeszło, w tym 179 bez żadnego alertu; z 323 588,49 zł
nadużyć zablokowano 47 080,12 zł, analitycy odrzucili 45 131,83 zł, a przeszło 231 376,54 zł. Precyzja alertów
wynosi 0,449% (46 z 10 234) wobec najwyżej 0,322% dla losowo wybranych zdarzeń tych samych typów, więc reguły jako
całość są lepsze niż losowanie (R4 nie obalił), ale sześć reguł z osobna nie jest (R03, R07, R08, R09, R10, R13; R5
obalił), a R11 nie trafiła ani razu od 2024 roku. Q1 2026 nie jest typowym kwartałem: precyzja alertów jest najniższa
z 9 kwartałów (0,872% w 2024-Q1, 0,547-0,638% w 2025), a odsetek zatrzymanych nadużyć spadł z 42,4% do 16,9%, przy
kompletnych etykietach w każdym z tych kwartałów (R6 obalił „typowy kwartał”, R3 nie obalił); dlaczego tak jest,
zostaje pytaniem P1. Do tego blokada i odrzucenie przez analityka często nie zatrzymują zamówienia: status
`zrealizowane`, `zwrot` albo `chargeback` ma 27,0% zablokowanych i 97,5% odrzuconych zamówień (R7 obalił), więc
kwoty „zablokowane” i „złapane” to kwoty zdarzeń, które system wskazał, a nie kwoty, które Glazurex na pewno
uratował; dla Glazurexu tabele 4 i 5 są wierszem „Nadużycia v0” w `evals/porownanie.md`, z którym każda kolejna
wersja porównuje się na tym samym zbiorze Q1 2026.

## Tabele

**Jak liczę.** Zbiór oceny to wszystkie zdarzenia z `ryzyko_zdarzenia`, których czas lokalny
(`timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')`) mieści się w [2026-01-01 00:00, 2026-04-01 00:00).
Etykiety to `ryzyko_etykiety` w stanie na dzień eksportu; od ostatniego zdarzenia Q1 do eksportu mija 183 dni,
a najdłuższe zaobserwowane opóźnienie etykiety to 164 dni (tabela 10). Pojęcia:

- **Alert**: zdarzenie, w którym trafiła co najmniej jedna reguła (`reguly_trafione` niepuste), czyli blokada albo
  kolejka.
- **Zablokowane**: `decyzja_regul = 'blokada'`.
- **Złapane przez analityków**: kolejka, przejrzane, `decyzja_analityka = 'odrzuc'`.
- **Przeszły**: wszystko inne, czyli zdarzenie bez alertu, zdarzenie z kolejki, którego nikt nie przejrzał w 24 h
  (przepuszczone automatycznie), albo przejrzane i zatwierdzone przez analityka.
- **Zatrzymane**: zablokowane plus złapane przez analityków.
- **Precyzja alertów**: alerty z etykietą w `ryzyko_etykiety` / wszystkie alerty. Decyzja analityka `odrzuc` nie jest
  tu etykietą, bo wtedy precyzja analityków wynosiłaby z definicji 100%; wariant z nią jest w tabeli 6 obok.
- **Kwota**: `kwota_straty_pln` z etykiety. W 2 155 z 2 238 etykiet równa się kwocie zdarzenia (`kwota_pln`) co do
  grosza, a w pozostałych różni się najwyżej o 0,01 zł (tabela 5b), także przy zdarzeniach zablokowanych, więc to
  wartość zdarzenia, a nie strata, którą firma na pewno poniosła (R7).

### Tabela 1. Sprawdziany

Progi R1, R2 i R7 zapisałem po zapytaniach rozpoznawczych, które pokazały mi wyniki, więc są słabsze. Progi R3-R6
zapisałem w opisie `c2_reguly.py` przed ich uruchomieniem. Werdykty liczy funkcja `sprawdziany` w `c2_reguly.py`
(klucz `sprawdziany` w `wyniki_c2_reguly.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| R1 | `decyzja_regul` wynika z `reguly_trafione` i akcji reguł: blokada, gdy trafiła reguła blokująca; kolejka, gdy trafiły tylko reguły kolejkowe; przepuszczenie, gdy żadna | odtworzenie decyzji dla każdego zdarzenia Q1 2026 (tabela 2) | choć jedno zdarzenie z inną decyzją albo z kodem spoza `ryzyko_reguly` | 0 niezgodnych decyzji na 127 181 zdarzeń; 0 nieznanych kodów | nie obalił |
| R2 | Analitycy przeglądają tylko kolejkę, a decyzję ma każde przejrzane zdarzenie i tylko ono | tabela 2 | choć jedno przejrzane zdarzenie spoza kolejki albo niezgodność przeglądu z decyzją | 0 i 0 | nie obalił |
| R3 | Etykiety zdarzeń Q1 2026 są kompletne | etykiety zdarzeń z 2024-01-01 – 2025-03-31 (obserwowanych ponad 1,5 roku): ile przyszło po ponad 183 dniach (tabela 10) | co najmniej 1% | 0 z 855; najdłuższe opóźnienie 164 dni | nie obalił |
| R4 | Alerty trafiają w nadużycia częściej niż losowe zdarzenia | 1 000 losowań bez zwracania tylu zdarzeń każdego typu, ile było alertów tego typu (ziarno 0) | precyzja alertów nie większa niż 97,5. percentyl losowań | 0,449% wobec 97,5. percentyla 0,322% (średnio 0,233%, najwięcej 0,352%) | nie obalił |
| R5 | Każda reguła z trafieniami trafia w nadużycia częściej niż losowe zdarzenia tych samych typów | prawdopodobieństwo co najmniej tylu trafień z etykietą przy losowym wyborze (tabela 7) | p ≥ 0,05 / 13 reguł z trafieniami = 0,0038 | 6 z 13 reguł nie przechodzi: R03 (p = 0,0069), R07, R08, R09, R10 (p = 0,0275), R13; R11 bez trafień | obalił |
| R6 | Q1 2026 jest typowym kwartałem | precyzja alertów w kwartałach (tabela 9) | precyzja Q1 2026 poza zakresem czterech kwartałów 2025 | 0,449% wobec 0,547-0,638% w 2025 | obalił |
| R7 | Blokada i odrzucenie przez analityka zatrzymują zamówienie | status zamówień z Q1 2026 na dzień eksportu (tabela 8) | ponad 1% takich zamówień ma status `zrealizowane`, `zwrot` albo `chargeback` | blokada: 152 z 564 (27,0%); odrzucenie: 115 z 118 (97,5%) | obalił (oba) |

Przy R5 progiem jest poprawka Bonferroniego na 13 reguł. Bez niej (próg 0,05) R03 i R10 przeszłyby sprawdzian, więc
werdykt dla nich jest na granicy; dla R07, R08, R09 i R13 prawdopodobieństwo jest między 0,39 a 0,998, czyli trafiają
w nadużycia nie częściej niż losowo wybrane zdarzenia.

### Tabela 2. Decyzje zapisane i odtworzone z `reguly_trafione` (sprawdziany R1 i R2)

| Decyzja zapisana (`decyzja_regul`) | Decyzja odtworzona z `reguly_trafione` | Zdarzenia | Kody spoza `ryzyko_reguly` | Przejrzane | Z decyzją analityka | Przejrzane bez decyzji albo decyzja bez przeglądu |
|---|---|---|---|---|---|---|
| blokada | blokada | 564 | 0 | 0 | 0 | 0 |
| kolejka | kolejka | 9 670 | 0 | 8 474 | 8 474 | 0 |
| przepusc | przepusc | 116 947 | 0 | 0 | 0 | 0 |

### Tabela 3. Działanie reguł w Q1 2026: alerty, blokady, kolejka i przeglądy

Przejrzane na dzień liczę według dnia zdarzenia, bo czasu przeglądu nie ma w danych. Blokady dotyczą tylko zamówień:
cztery reguły z akcją `blokada` (R01, R03, R05, R14) sprawdzają zamówienia.

| Typ zdarzenia | Zdarzenia | Alerty | Alerty (% zdarzeń) | Blokady | Kolejka | Przejrzane | Nieprzejrzane (przepuszczone po 24 h) | Odrzucone przez analityka | Zatwierdzone przez analityka | Przejrzane na dzień (90 dni) |
|---|---|---|---|---|---|---|---|---|---|---|
| punkty | 46 859 | 1 589 | 3,39 | 0 | 1 589 | 1 390 | 199 | 32 | 1 358 | 15,4 |
| zamowienie | 71 897 | 5 891 | 8,19 | 564 | 5 327 | 4 642 | 685 | 118 | 4 524 | 51,6 |
| zwrot | 8 425 | 2 754 | 32,69 | 0 | 2 754 | 2 442 | 312 | 63 | 2 379 | 27,1 |
| razem | 127 181 | 10 234 | 8,05 | 564 | 9 670 | 8 474 | 1 196 | 213 | 8 261 | 94,2 |

### Tabela 4. Punkt odniesienia: co stało się z nadużyciami z etykietą (liczby)

Każde nadużycie trafia do dokładnie jednej z kolumn „Zablokowane”, „Złapane przez analityków”, „Przeszły”. „Trafione
przez dowolną regułę” to zablokowane, złapane i te, które przeszły z kolejki (bez przeglądu albo zatwierdzone).

| Typ nadużycia | Nadużycia z etykietą | Trafione przez dowolną regułę | Zablokowane | Złapane przez analityków | Przeszły | w tym bez alertu | w tym z kolejki bez przeglądu | w tym zatwierdzone przez analityka | Zatrzymane (%) |
|---|---|---|---|---|---|---|---|---|---|
| blik | 40 | 9 | 3 | 4 | 33 | 31 | 2 | 0 | 17,5 |
| karta | 30 | 23 | 8 | 10 | 12 | 7 | 2 | 3 | 60,0 |
| punkty | 90 | 4 | 0 | 4 | 86 | 86 | 0 | 0 | 4,4 |
| raty | 25 | 5 | 3 | 2 | 20 | 20 | 0 | 0 | 20,0 |
| zwrot | 40 | 5 | 0 | 4 | 36 | 35 | 1 | 0 | 10,0 |
| razem | 225 | 46 | 14 | 24 | 187 | 179 | 5 | 3 | 16,9 |

### Tabela 5. Punkt odniesienia: co stało się z nadużyciami z etykietą (złote)

Te same grupy co w tabeli 4, suma `kwota_straty_pln`. Kwoty „zablokowane” i „złapane przez analityków” to wartość
zdarzeń, które system wskazał; według tabeli 8 część tych zamówień i tak została zrealizowana albo skończyła się
chargebackiem.

| Typ nadużycia | Kwota nadużyć (zł) | Trafione przez dowolną regułę | Zablokowane | Złapane przez analityków | Przeszły | w tym bez alertu | w tym z kolejki bez przeglądu | w tym zatwierdzone przez analityka | Zatrzymane (% kwoty) |
|---|---|---|---|---|---|---|---|---|---|
| blik | 55 623,14 | 17 242,82 | 6 021,44 | 7 532,86 | 42 068,84 | 38 380,32 | 3 688,52 | 0,00 | 24,4 |
| karta | 35 999,83 | 28 234,81 | 13 215,57 | 9 999,29 | 12 784,97 | 7 765,02 | 1 908,66 | 3 111,29 | 64,5 |
| punkty | 17 996,00 | 3 810,00 | 0,00 | 3 810,00 | 14 186,00 | 14 186,00 | 0,00 | 0,00 | 21,2 |
| raty | 179 999,94 | 48 391,83 | 27 843,11 | 20 548,72 | 131 608,11 | 131 608,11 | 0,00 | 0,00 | 26,9 |
| zwrot | 33 969,58 | 6 276,94 | 0,00 | 3 240,96 | 30 728,62 | 27 692,64 | 3 035,98 | 0,00 | 9,5 |
| razem | 323 588,49 | 103 956,40 | 47 080,12 | 45 131,83 | 231 376,54 | 219 632,09 | 8 633,16 | 3 111,29 | 28,5 |

### Tabela 5b. `kwota_straty_pln` a kwota zdarzenia (wszystkie etykiety 2024-2026)

| Typ zdarzenia | Etykiety | `kwota_straty_pln` równa `kwota_pln` co do grosza | Największa różnica (zł) |
|---|---|---|---|
| punkty | 386 | 386 | 0,00 |
| zamowienie | 1 095 | 1 095 | 0,00 |
| zwrot | 757 | 674 | 0,01 |
| razem | 2 238 | 2 155 | 0,01 |

### Tabela 6. Precyzja alertów

Precyzja to odsetek zdarzeń z etykietą w grupie. Pierwszy wiersz to stopa nadużyć wszystkich zdarzeń, czyli precyzja
alertów, które wybierałyby zdarzenia na ślepo z całego zbioru. Losowanie z tych samych typów co alerty (R4) daje
średnio 0,233%, a 97,5. percentyl to 0,322%. Ostatnie dwie kolumny liczą odrzucenie przez analityka jako etykietę;
dla wiersza „odrzucone przez analityka” daje to 100% z definicji, więc ten wariant służy tylko do porównania grup
przed przeglądem.

| Grupa zdarzeń | Zdarzenia | Z etykietą | Precyzja (%) | Z etykietą albo odrzucone przez analityka | Precyzja z odrzuceniem jako etykietą (%) |
|---|---|---|---|---|---|
| wszystkie zdarzenia (stopa nadużyć) | 127 181 | 225 | 0,177 | 414 | 0,326 |
| alerty: trafiła dowolna reguła | 10 234 | 46 | 0,449 | 235 | 2,296 |
| blokady | 564 | 14 | 2,482 | 14 | 2,482 |
| kolejka | 9 670 | 32 | 0,331 | 221 | 2,285 |
| kolejka: przejrzane | 8 474 | 27 | 0,319 | 216 | 2,549 |
| kolejka: odrzucone przez analityka | 213 | 24 | 11,268 | 213 | 100,000 |
| kolejka: zatwierdzone przez analityka | 8 261 | 3 | 0,036 | 3 | 0,036 |
| kolejka: nieprzejrzane, przepuszczone po 24 h | 1 196 | 5 | 0,418 | 5 | 0,418 |
| bez alertu (przepuszczone przez reguły) | 116 947 | 179 | 0,153 | 179 | 0,153 |

### Tabela 7. Reguły pojedynczo (sprawdzian R5)

Zdarzenie, w którym trafiło kilka reguł, liczy się przy każdej z nich. „Oczekiwane z etykietą przy losowym wyborze” to
suma stóp nadużyć typów zdarzeń, w które reguła trafiła (stopy w tabeli 7b). Precyzja reguł blokujących (R01, R03,
R05, R14) opiera się na etykietach zdarzeń, które reguła zatrzymała; jeśli blokada zapobiegła części nadużyć, nie
dostały one etykiety i precyzja tych reguł jest zaniżona.

| Reguła | Akcja | Warunek (z `ryzyko_reguly`) | Trafienia Q1 2026 | zamówienia / zwroty / punkty | Przejrzane | Odrzucone przez analityka | Z etykietą | Precyzja (%) | Oczekiwane z etykietą przy losowym wyborze | P(tyle albo więcej losowo) | R5 „reguła lepsza niż losowa”: werdykt | Kwota z etykietą (zł) | Trafienia 2024-01 – 2026-09 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | blokada | zamówienie > 2 000 PLN i konto młodsze niż 7 dni | 219 | 219 / 0 / 0 | 0 | 0 | 4 | 1,826 | 0,29 | 0,0002 | nie obalił | 20 010,36 | 2 733 |
| R02 | kolejka | adres dostawy ≠ adres rozliczeniowy i kwota > 1 000 PLN | 174 | 174 / 0 / 0 | 135 | 14 | 19 | 10,920 | 0,23 | < 0,0001 | nie obalił | 53 317,61 | 1 330 |
| R03 | blokada | piątek lub sobota 18:00–24:00 (czas lokalny), kwota > 1 500 PLN, pierwsze zamówienie z tego urządzenia | 289 | 289 / 0 / 0 | 0 | 0 | 3 | 1,038 | 0,38 | 0,0069 | obalił | 17 400,27 | 2 824 |
| R04 | kolejka | karta z BIN spoza PL i dostawa w PL | 666 | 666 / 0 / 0 | 566 | 18 | 7 | 1,051 | 0,88 | < 0,0001 | nie obalił | 5 902,24 | 7 807 |
| R05 | blokada | ≥ 3 odmowy autoryzacji z urządzenia w 60 min | 66 | 66 / 0 / 0 | 0 | 0 | 5 | 7,576 | 0,09 | < 0,0001 | nie obalił | 5 149,32 | 562 |
| R06 | kolejka | ≥ 2 różne karty na koncie w 24 h | 535 | 535 / 0 / 0 | 472 | 13 | 7 | 1,308 | 0,71 | < 0,0001 | nie obalił | 7 260,16 | 6 572 |
| R07 | kolejka | e-mail z domeny jednorazowej | 2 898 | 1 951 / 232 / 715 | 2 490 | 50 | 6 | 0,207 | 5,05 | 0,3933 | obalił | 21 435,60 | 30 146 |
| R08 | kolejka | zwrot > 80% wartości zamówienia w ciągu 3 dni od dostawy | 1 511 | 0 / 1 511 / 0 | 1 359 | 37 | 4 | 0,265 | 7,17 | 0,9273 | obalił | 3 240,96 | 17 610 |
| R09 | kolejka | zwrot bez numeru przesyłki zwrotnej | 1 314 | 0 / 1 314 / 0 | 1 149 | 29 | 1 | 0,076 | 6,24 | 0,9981 | obalił | 3 035,98 | 15 995 |
| R10 | kolejka | wymiana > 5 000 pkt w jednej operacji | 586 | 0 / 0 / 586 | 531 | 15 | 4 | 0,683 | 1,13 | 0,0275 | obalił | 3 810,00 | 6 712 |
| R11 | kolejka | > 3 polecenia z jednego konta w 24 h | 0 | 0 / 0 / 0 | 0 | 0 | 0 | – | 0,00 | – | brak trafień | 0,00 | 0 |
| R12 | kolejka | raty, konto młodsze niż 30 dni i kwota > 3 000 PLN | 10 | 10 / 0 / 0 | 2 | 2 | 4 | 40,000 | 0,01 | < 0,0001 | nie obalił | 34 579,36 | 142 |
| R13 | kolejka | IP spoza PL | 2 519 | 2 224 / 0 / 295 | 2 186 | 51 | 4 | 0,159 | 3,51 | 0,4646 | obalił | 7 755,26 | 27 787 |
| R14 | blokada | karta, e-mail lub urządzenie na czarnej liście | 36 | 36 / 0 / 0 | 0 | 0 | 2 | 5,556 | 0,05 | 0,0011 | nie obalił | 4 520,17 | 319 |

### Tabela 7b. Stopa nadużyć według typu zdarzenia w Q1 2026 (linia bazowa dla tabeli 7)

| Typ zdarzenia | Zdarzenia | Z etykietą | Stopa nadużyć (%) |
|---|---|---|---|
| punkty | 46 859 | 90 | 0,192 |
| zamowienie | 71 897 | 95 | 0,132 |
| zwrot | 8 425 | 40 | 0,475 |

### Tabela 7c. Alerty, w których trafiły wyłącznie reguły nie lepsze niż losowe (R03, R07, R08, R09, R10, R13)

Lista reguł pochodzi z wyniku R5 (tabela 7). „Z etykietą zatrzymane” to zablokowane albo odrzucone przez analityka.
To opis tego, co dziś przechodzi przez te reguły, a nie ocena ich wyłączenia (pytanie P2).

| Alerty (wszystkie) | Kolejka (cała) | Alerty tylko z reguł nie lepszych niż losowe | w tym blokady | w tym kolejka | w tym przejrzane | Z etykietą | Z etykietą zatrzymane | Kwota z etykietą (zł) |
|---|---|---|---|---|---|---|---|---|
| 10 234 | 9 670 | 8 586 | 237 | 8 349 | 7 323 | 12 | 10 | 13 470,48 |

### Tabela 8. Status zablokowanych i odrzuconych zamówień (sprawdzian R7)

Status to stan na dzień eksportu, ponad 183 dni po zamówieniu. Dotyczy tylko zamówień: zwroty i operacje punktowe
nie mają w danych statusu, który by to pokazał.

| Decyzja | Status zamówienia (stan na 2026-09-30) | Zamówienia | Z etykietą | Kwota z etykietą (zł) |
|---|---|---|---|---|
| zablokowane przez reguły | anulowane | 412 | 6 | 33 864,55 |
| zablokowane przez reguły | chargeback | 8 | 8 | 13 215,57 |
| zablokowane przez reguły | zrealizowane | 125 | 0 | 0,00 |
| zablokowane przez reguły | zwrot | 19 | 0 | 0,00 |
| odrzucone przez analityka | anulowane | 3 | 0 | 0,00 |
| odrzucone przez analityka | chargeback | 10 | 10 | 9 999,29 |
| odrzucone przez analityka | zrealizowane | 94 | 6 | 28 081,58 |
| odrzucone przez analityka | zwrot | 11 | 0 | 0,00 |

### Tabela 9. Te same miary w kwartałach 2024-Q1 – 2026-Q1 (sprawdzian R6)

Kwartał w czasie lokalnym. Późniejszych kwartałów nie pokazuję: od końca 2026-Q2 do eksportu mija 92 dni, mniej niż
najdłuższe opóźnienie etykiety (164 dni), więc ich etykiety nie są kompletne.

| Kwartał | Zdarzenia | Alerty | Alerty z etykietą | Precyzja alertów (%) | Nadużycia z etykietą | Stopa nadużyć (%) | Zatrzymane | Zatrzymane (%) |
|---|---|---|---|---|---|---|---|---|
| 2024-Q1 | 88 553 | 8 601 | 75 | 0,872 | 158 | 0,178 | 67 | 42,4 |
| 2024-Q2 | 108 545 | 10 492 | 82 | 0,782 | 195 | 0,180 | 76 | 39,0 |
| 2024-Q3 | 93 978 | 8 930 | 62 | 0,694 | 168 | 0,179 | 60 | 35,7 |
| 2024-Q4 | 87 078 | 8 321 | 59 | 0,709 | 157 | 0,180 | 57 | 36,3 |
| 2025-Q1 | 98 319 | 9 252 | 59 | 0,638 | 177 | 0,180 | 54 | 30,5 |
| 2025-Q2 | 141 896 | 12 203 | 74 | 0,606 | 255 | 0,180 | 56 | 22,0 |
| 2025-Q3 | 132 696 | 10 858 | 66 | 0,608 | 238 | 0,179 | 61 | 25,6 |
| 2025-Q4 | 121 871 | 10 049 | 55 | 0,547 | 219 | 0,180 | 47 | 21,5 |
| 2026-Q1 | 127 181 | 10 234 | 46 | 0,449 | 225 | 0,177 | 38 | 16,9 |

### Tabela 10. Czy etykiety Q1 2026 są kompletne (sprawdzian R3)

| Zdarzenia z okresu | Etykiety | Etykiety po ponad 183 dniach | Najdłuższe opóźnienie (dni) | Najkrótszy czas od zdarzenia do eksportu (dni) |
|---|---|---|---|---|
| zdarzenia 2024-01-01 – 2025-03-31 | 855 | 0 | 164 | – |
| zdarzenia Q1 2026 | 225 | 0 | 132 | 183 |

## SQL i kod

Wszystkie liczby, losowania i werdykty odtwarza jedno polecenie z katalogu głównego repozytorium (baza
`glazurex.duckdb` musi istnieć):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_reguly
```

Skrypt `api/api/ai/fraud_model/evals/c2_reguly.py` czyta bazę tylko do odczytu i zapisuje wyniki zapytań,
losowań, testu reguł, werdykty i miary punktu odniesienia (klucz `punkt_odniesienia`) do
`api/api/ai/fraud_model/evals/wyniki_c2_reguly.json`. Nazwa zapytania zaczyna się od numeru tabeli. Tabela 1 zbiera
wyniki innych tabel. Zapytanie 7c dostaje listę reguł z wyniku R5, więc poniżej jest z tą listą wpisaną. Kod w Pythonie, poza zapytaniami:

- `losowa_linia_bazowa` (R4): dla każdego typu zdarzenia losuje bez zwracania tyle zdarzeń Q1 2026, ile było alertów
  tego typu, 1 000 razy (`numpy.random.default_rng(0)`), i liczy precyzję każdego losowania.
- `test_regul` (R5): dla każdej reguły składa rozkład liczby zdarzeń z etykietą przy losowym wyborze jako splot
  rozkładów dwumianowych (trafienia danego typu × stopa nadużyć tego typu z tabeli 7b) i liczy prawdopodobieństwo co
  najmniej tylu trafień z etykietą, ile reguła miała naprawdę.

**Jak ocenić kolejną wersję na tym samym zbiorze.** Zapytania 2-8 zaczynają się od wspólnego bloku `zbior_sql`,
którego pierwsze CTE, `decyzje`, podaje dla każdego zdarzenia kolumny `reguly_trafione`, `decyzja_regul`,
`przegladniete` i `decyzja_analityka`. Dla RULES-22 to kolumny z `ryzyko_zdarzenia`. Kolejna wersja podaje
w `decyzje` swoje decyzje dla tych samych zdarzeń (`zapytania(decyzje=...)`) i dostaje te same tabele 2-8. Jak
symulować przegląd analityków dla nowej kolejki, nie jest jeszcze ustalone (pytanie W3).

### Wspólny początek zapytań 2-8 i losowań R4 (`zbior_sql`)

```sql
WITH decyzje AS (
    SELECT id_zdarzenia, reguly_trafione, decyzja_regul, przegladniete, decyzja_analityka FROM ryzyko_zdarzenia
),
zbior AS (
    SELECT r.id_zdarzenia, r.typ_zdarzenia, r.id_zrodla, r.kwota_pln, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS lokalny,
           d.reguly_trafione, d.decyzja_regul, d.przegladniete, d.decyzja_analityka,
           e.typ_naduzycia, e.kwota_straty_pln,
           CASE WHEN d.decyzja_regul = 'blokada' THEN 'zablokowane'
                WHEN d.decyzja_analityka = 'odrzuc' THEN 'zlapane_przez_analitykow'
                WHEN d.decyzja_regul = 'przepusc' THEN 'przeszlo_bez_reguly'
                WHEN NOT d.przegladniete THEN 'przeszlo_nieprzejrzane'
                ELSE 'przeszlo_zatwierdzone'
           END AS wynik
    FROM ryzyko_zdarzenia r
    JOIN decyzje d USING (id_zdarzenia)
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01 00:00:00' AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01 00:00:00'
),
kody AS (
    SELECT id_zdarzenia, unnest(string_split(reguly_trafione, ';')) AS kod FROM zbior WHERE reguly_trafione IS NOT NULL
)
```

### Zapytanie 2_odtworzenie (po wspólnym początku)

```sql
, odtworzone AS (
    SELECT z.id_zdarzenia, z.decyzja_regul, z.przegladniete, z.decyzja_analityka,
           CASE WHEN bool_or(g.akcja = 'blokada') THEN 'blokada'
                WHEN bool_or(g.akcja = 'kolejka') THEN 'kolejka'
                ELSE 'przepusc'
           END AS decyzja_odtworzona,
           count(k.kod) - count(g.kod) AS nieznane_kody
    FROM zbior z
    LEFT JOIN kody k USING (id_zdarzenia)
    LEFT JOIN ryzyko_reguly g ON g.kod = k.kod
    GROUP BY ALL
)
SELECT decyzja_regul AS decyzja_zapisana,
       decyzja_odtworzona,
       count(*) AS zdarzenia,
       sum(nieznane_kody)::BIGINT AS nieznane_kody,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_analityka <> 'brak') AS z_decyzja_analityka,
       count(*) FILTER (WHERE przegladniete <> (decyzja_analityka <> 'brak')) AS niezgodne_przejrzane_decyzja
FROM odtworzone
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 3_dzialanie_regul (po wspólnym początku)

```sql
SELECT coalesce(typ_zdarzenia, 'razem') AS typ_zdarzenia,
       count(*) AS zdarzenia,
       count(reguly_trafione) AS alerty,
       round(100 * count(reguly_trafione) / count(*), 2) AS alerty_pct,
       count(*) FILTER (WHERE decyzja_regul = 'blokada') AS blokady,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka' AND NOT przegladniete) AS nieprzejrzane,
       count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') AS odrzucone_przez_analityka,
       count(*) FILTER (WHERE decyzja_analityka = 'zatwierdz') AS zatwierdzone_przez_analityka,
       count(DISTINCT lokalny::DATE) AS dni,
       round(count(*) FILTER (WHERE przegladniete) / count(DISTINCT lokalny::DATE), 1) AS przejrzane_na_dzien
FROM zbior
GROUP BY ROLLUP (typ_zdarzenia)
ORDER BY typ_zdarzenia = 'razem', typ_zdarzenia
```

### Zapytanie 4_naduzycia (po wspólnym początku)

```sql
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS naduzycia,
       count(reguly_trafione) AS trafione_przez_regule,
       count(*) FILTER (WHERE wynik = 'zablokowane') AS zablokowane,
       count(*) FILTER (WHERE wynik = 'zlapane_przez_analitykow') AS zlapane_przez_analitykow,
       count(*) FILTER (WHERE wynik LIKE 'przeszlo%') AS przeszly,
       count(*) FILTER (WHERE wynik = 'przeszlo_bez_reguly') AS przeszly_bez_reguly,
       count(*) FILTER (WHERE wynik = 'przeszlo_nieprzejrzane') AS przeszly_nieprzejrzane,
       count(*) FILTER (WHERE wynik = 'przeszlo_zatwierdzone') AS przeszly_zatwierdzone,
       round(100 * count(*) FILTER (WHERE wynik IN ('zablokowane', 'zlapane_przez_analitykow')) / count(*), 1)
           AS zatrzymane_pct
FROM zbior
WHERE typ_naduzycia IS NOT NULL
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
```

### Zapytanie 5_kwoty (po wspólnym początku)

```sql
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       round(sum(kwota_straty_pln), 2) AS kwota_naduzyc,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE reguly_trafione IS NOT NULL), 0), 2) AS trafione_przez_regule,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'zablokowane'), 0), 2) AS zablokowane,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'zlapane_przez_analitykow'), 0), 2)
           AS zlapane_przez_analitykow,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik LIKE 'przeszlo%'), 0), 2) AS przeszly,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_bez_reguly'), 0), 2) AS przeszly_bez_reguly,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_nieprzejrzane'), 0), 2)
           AS przeszly_nieprzejrzane,
       round(coalesce(sum(kwota_straty_pln) FILTER (WHERE wynik = 'przeszlo_zatwierdzone'), 0), 2)
           AS przeszly_zatwierdzone,
       round(100 * coalesce(sum(kwota_straty_pln)
                            FILTER (WHERE wynik IN ('zablokowane', 'zlapane_przez_analitykow')), 0)
             / sum(kwota_straty_pln), 1) AS zatrzymane_pct
FROM zbior
WHERE typ_naduzycia IS NOT NULL
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
```

### Zapytanie 5b_kwota_etykiety

```sql
SELECT coalesce(r.typ_zdarzenia, 'razem') AS typ_zdarzenia,
       count(*) AS etykiety,
       count(*) FILTER (WHERE abs(e.kwota_straty_pln - r.kwota_pln) < 0.005) AS rowne_kwocie_zdarzenia,
       round(max(abs(e.kwota_straty_pln - r.kwota_pln)), 2) AS najwieksza_roznica_pln
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
GROUP BY ROLLUP (r.typ_zdarzenia)
ORDER BY typ_zdarzenia = 'razem', typ_zdarzenia
```

### Zapytanie 6_precyzja (po wspólnym początku)

```sql
, grupy AS (
    SELECT 1 AS kolejnosc, 'wszystkie zdarzenia (stopa nadużyć)' AS grupa, * FROM zbior
    UNION ALL
    SELECT 2, 'alerty: trafiła dowolna reguła', * FROM zbior WHERE reguly_trafione IS NOT NULL
    UNION ALL
    SELECT 3, 'blokady', * FROM zbior WHERE decyzja_regul = 'blokada'
    UNION ALL
    SELECT 4, 'kolejka', * FROM zbior WHERE decyzja_regul = 'kolejka'
    UNION ALL
    SELECT 5, 'kolejka: przejrzane', * FROM zbior WHERE przegladniete
    UNION ALL
    SELECT 6, 'kolejka: odrzucone przez analityka', * FROM zbior WHERE decyzja_analityka = 'odrzuc'
    UNION ALL
    SELECT 7, 'kolejka: zatwierdzone przez analityka', * FROM zbior WHERE decyzja_analityka = 'zatwierdz'
    UNION ALL
    SELECT 8, 'kolejka: nieprzejrzane, przepuszczone po 24 h', * FROM zbior
    WHERE decyzja_regul = 'kolejka' AND NOT przegladniete
    UNION ALL
    SELECT 9, 'bez alertu (przepuszczone przez reguły)', * FROM zbior WHERE decyzja_regul = 'przepusc'
)
SELECT grupa,
       count(*) AS zdarzenia,
       count(typ_naduzycia) AS z_etykieta,
       round(100 * count(typ_naduzycia) / count(*), 3) AS precyzja_pct,
       count(*) FILTER (WHERE typ_naduzycia IS NOT NULL OR decyzja_analityka = 'odrzuc') AS z_etykieta_lub_odrzuc,
       round(100 * count(*) FILTER (WHERE typ_naduzycia IS NOT NULL OR decyzja_analityka = 'odrzuc') / count(*), 3)
           AS precyzja_z_odrzuc_pct
FROM grupy
GROUP BY kolejnosc, grupa
ORDER BY kolejnosc
```

### Zapytanie 7_reguly (po wspólnym początku)

```sql
, stopa AS (
    SELECT typ_zdarzenia, avg((typ_naduzycia IS NOT NULL)::INT) AS stopa FROM zbior GROUP BY 1
),
trafienia AS (
    SELECT k.kod, z.* FROM kody k JOIN zbior z USING (id_zdarzenia)
),
caly_okres AS (
    SELECT kod, count(*) AS trafienia_2024_2026
    FROM (SELECT unnest(string_split(reguly_trafione, ';')) AS kod FROM ryzyko_zdarzenia
          WHERE reguly_trafione IS NOT NULL)
    GROUP BY 1
)
SELECT g.kod, g.akcja, g.opis,
       count(t.id_zdarzenia) AS trafienia,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'zamowienie') AS trafienia_zamowienia,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'zwrot') AS trafienia_zwroty,
       count(t.id_zdarzenia) FILTER (WHERE t.typ_zdarzenia = 'punkty') AS trafienia_punkty,
       count(t.id_zdarzenia) FILTER (WHERE t.przegladniete) AS przejrzane,
       count(t.id_zdarzenia) FILTER (WHERE t.decyzja_analityka = 'odrzuc') AS odrzucone,
       count(t.typ_naduzycia) AS z_etykieta,
       round(100 * count(t.typ_naduzycia) / nullif(count(t.id_zdarzenia), 0), 3) AS precyzja_pct,
       round(coalesce(sum(s.stopa), 0), 2) AS oczekiwane_z_etykieta_losowo,
       round(coalesce(sum(t.kwota_straty_pln), 0), 2) AS kwota_z_etykieta,
       coalesce(c.trafienia_2024_2026, 0) AS trafienia_2024_2026
FROM ryzyko_reguly g
LEFT JOIN trafienia t ON t.kod = g.kod
LEFT JOIN stopa s ON s.typ_zdarzenia = t.typ_zdarzenia
LEFT JOIN caly_okres c ON c.kod = g.kod
GROUP BY g.kod, g.akcja, g.opis, c.trafienia_2024_2026
ORDER BY g.kod
```

### Zapytanie 7b_stopa_typow (po wspólnym początku)

```sql
SELECT typ_zdarzenia, count(*) AS zdarzenia, count(typ_naduzycia) AS z_etykieta,
       avg((typ_naduzycia IS NOT NULL)::INT) AS stopa
FROM zbior
GROUP BY 1
ORDER BY 1
```

### Zapytanie 7c_tylko_slabe_reguly (po wspólnym początku)

```sql
, tylko_slabe AS (
    SELECT id_zdarzenia FROM kody GROUP BY 1 HAVING bool_and(kod IN ('R03', 'R07', 'R08', 'R09', 'R10', 'R13'))
)
SELECT (SELECT count(*) FROM zbior WHERE reguly_trafione IS NOT NULL) AS alerty_wszystkie,
       (SELECT count(*) FROM zbior WHERE decyzja_regul = 'kolejka') AS kolejka_wszystka,
       count(*) AS alerty_tylko_ze_slabych_regul,
       count(*) FILTER (WHERE z.decyzja_regul = 'blokada') AS blokady,
       count(*) FILTER (WHERE z.decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE z.przegladniete) AS przejrzane,
       count(z.typ_naduzycia) AS z_etykieta,
       count(z.typ_naduzycia) FILTER (WHERE z.wynik IN ('zablokowane', 'zlapane_przez_analitykow'))
           AS z_etykieta_zatrzymane,
       round(coalesce(sum(z.kwota_straty_pln), 0), 2) AS kwota_z_etykieta
FROM zbior z
JOIN tylko_slabe USING (id_zdarzenia)
```

### Zapytanie 8_statusy (po wspólnym początku)

```sql
SELECT CASE WHEN z.decyzja_regul = 'blokada' THEN 'zablokowane przez reguły' ELSE 'odrzucone przez analityka' END
           AS decyzja,
       zam.status_zamowienia,
       count(*) AS zamowienia,
       count(z.typ_naduzycia) AS z_etykieta,
       round(coalesce(sum(z.kwota_straty_pln), 0), 2) AS kwota_z_etykieta
FROM zbior z
JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
WHERE z.typ_zdarzenia = 'zamowienie' AND (z.decyzja_regul = 'blokada' OR z.decyzja_analityka = 'odrzuc')
GROUP BY ALL
ORDER BY decyzja DESC, zam.status_zamowienia
```

### Zapytanie 9_kwartaly

```sql
WITH z AS (
    SELECT strftime(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC'), '%Y') || '-Q' || quarter(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')) AS kwartal,
           r.reguly_trafione IS NOT NULL AS alert, r.decyzja_regul, r.decyzja_analityka, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01 00:00:00'
)
SELECT kwartal,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE alert) AS alerty,
       count(typ_naduzycia) FILTER (WHERE alert) AS alerty_z_etykieta,
       round(100 * count(typ_naduzycia) FILTER (WHERE alert) / count(*) FILTER (WHERE alert), 3)
           AS precyzja_alertow_pct,
       count(typ_naduzycia) AS naduzycia,
       round(100 * count(typ_naduzycia) / count(*), 3) AS stopa_naduzyc_pct,
       count(typ_naduzycia) FILTER (WHERE decyzja_regul = 'blokada' OR decyzja_analityka = 'odrzuc') AS zatrzymane,
       round(100 * count(typ_naduzycia) FILTER (WHERE decyzja_regul = 'blokada' OR decyzja_analityka = 'odrzuc')
             / count(typ_naduzycia), 1) AS zatrzymane_pct
FROM z
GROUP BY 1
ORDER BY 1
```

### Zapytanie 10_kompletnosc

```sql
WITH opoznienia AS (
    SELECT timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS lokalny, datediff('day', timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e
    JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT 'zdarzenia 2024-01-01 – 2025-03-31' AS zdarzenia_z_okresu,
       count(*) AS etykiety,
       count(*) FILTER (WHERE dni > 183) AS etykiety_po_183_dniach,
       max(dni) AS najdluzsze_opoznienie_dni,
       NULL::BIGINT AS najkrotsza_obserwacja_dni
FROM opoznienia
WHERE lokalny >= TIMESTAMP '2024-01-01' AND lokalny < TIMESTAMP '2025-04-01'
UNION ALL
SELECT 'zdarzenia Q1 2026', count(*), count(*) FILTER (WHERE dni > 183), max(dni),
       (SELECT datediff('day', max(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC'))::DATE, DATE '2026-09-30') FROM ryzyko_zdarzenia r
        WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01 00:00:00' AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01 00:00:00')
FROM opoznienia
WHERE lokalny >= TIMESTAMP '2026-01-01 00:00:00' AND lokalny < TIMESTAMP '2026-04-01 00:00:00'
```

### Zapytanie do losowań R4 (po wspólnym początku, `losowa_linia_bazowa`)

```sql
SELECT typ_zdarzenia, reguly_trafione IS NOT NULL AS alert, typ_naduzycia IS NOT NULL AS z_etykieta
FROM zbior
ORDER BY id_zdarzenia
```

## Pytania do sprawdzenia

Żadne z poniższych nie jest wnioskiem.

- **P1. Dlaczego precyzja alertów i odsetek zatrzymanych nadużyć spadają od 2024 roku (tabela 9)?** Możliwe
  wyjaśnienia do sprawdzenia: zmienia się skład nadużyć (etykiety `punkty` od 2025-05, prawie nietrafiane przez
  reguły, i mniej etykiet `karta` od 2024-06, raport `c2_dane.md`, tabela 15); reguły z 2022 roku coraz gorzej pasują
  do obecnych nadużyć; zmienia się to, co dostaje etykietę. Proponowany sprawdzian: precyzja i odsetek zatrzymanych
  w każdym kwartale osobno dla każdego typu nadużycia; jeśli w każdym typie z osobna miary są stałe, spadek tłumaczy
  zmiana składu, a nie reguły.
- **P2. Czy reguły nie lepsze niż losowe (R07, R08, R09, R13, na granicy R03 i R10) można wyłączyć bez straty?** Alerty,
  w których trafiły wyłącznie te reguły, to 8 586 z 10 234 alertów, w tym 8 349 z 9 670 zdarzeń w kolejce i 7 323
  przeglądy; jest wśród nich 12 nadużyć z etykietą, z czego 10 zatrzymanych (13 470,48 zł; tabela 7c). Sprawdzian dla
  kolejnej wersji: te same tabele 4-6 bez tych reguł i z uwolnionymi przeglądami użytymi gdzie indziej; próg do
  ustalenia z właścicielem reguł (koszt przeoczonego nadużycia i minuta analityka, `ryzyko_bc/zalozenia.yaml`, dziś
  puste).

## Pytania do właściciela

- **W1 (do Roberta Malinowskiego i zespołu ryzyka).** Co dzieje się z zamówieniem po blokadzie i po odrzuceniu przez
  analityka? 125 z 564 zablokowanych i 94 ze 118 odrzuconych zamówień z Q1 2026 ma status `zrealizowane`, a 8
  zablokowanych i 10 odrzuconych nadużyć skończyło się chargebackiem (tabela 8). Bez tej odpowiedzi nie wiemy, ile
  pieniędzy reguły i analitycy naprawdę chronią.
- **W2 (do zespołu Club).** Dlaczego R11 (> 3 polecenia z jednego konta w 24 h) nie trafiła ani razu od 2024-01-01:
  czy reguła działa, czy taka sytuacja się nie zdarza?
- **W3 (do zespołu ryzyka).** Jak oceniać przegląd analityków dla kolejki nowej wersji: czy przyjąć, że analityk
  odrzuca nadużycie z tą samą skutecznością co dziś (24 z 27 przejrzanych nadużyć w Q1 2026, tabele 4 i 6), i czy
  limit to 8 474 przeglądy na kwartał (94,2 dziennie)?
- **W4.** Wartości do `ryzyko_bc/zalozenia.yaml`: koszt przeoczonego nadużycia, koszt fałszywej blokady dla klienta
  i minuty pracy analityka na przegląd. Bez nich porównanie wersji zostaje przy liczbach i złotych z tabel 4-5, bez
  jednej miary kosztu.
