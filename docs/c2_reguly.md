# C2: Jak działają reguły RULES-22: Q1 2026 jako punkt odniesienia dla kolejnych wersji

Data raportu: 2026-12-08 (uzupełniony tego dnia o uczciwe blokady i bilans reguł przy koszcie K) · Wersja:
Nadużycia v0 (RULES-22, decyzje zapisane w danych; punkt odniesienia) i Nadużycia v1 (propozycja zmiany reguł
blokujących, oceniona częściowo) · Stan danych: eksport z 2026-09-30 · Zbiór oceny: zdarzenia z 2026-01-01 –
2026-03-31, czas lokalny Europe/Warsaw

## Wnioski

W Q1 2026 reguły RULES-22 dały 10 234 alerty na 127 181 zdarzeń (564 blokady i 9 670 zdarzeń w kolejce, z których
analitycy przejrzeli 8 474), a z 225 nadużyć z etykietą zablokowały 14, analitycy odrzucili 24, a 187 przeszło,
w tym 179 bez żadnego alertu, czyli 231 376,54 z 323 588,49 zł; decyzje odtwarzają się z trafionych reguł bez wyjątku
(sprawdziany R1 i R2 nie obaliły). Precyzja alertów wynosi 0,449% wobec najwyżej 0,322% przy losowym wyborze zdarzeń
(R4 nie obalił), ale sześć reguł z osobna nie jest lepszych niż losowanie (R5 obalił), Q1 2026 ma najniższą precyzję
z 9 kwartałów (R6 obalił „typowy kwartał”), a blokada i odrzucenie przez analityka często nie zatrzymują zamówienia
(R7 obalił), więc kwoty „zatrzymane” to wartość wskazanych zdarzeń, a nie pewna oszczędność. Aż 550 z 564 blokad
(97,5%) to blokady uczciwe, czyli bez etykiety nadużycia: zamówienia średnio za 2 299,91 zł, z czego 45,45% przypada
na piątek 18:00-24:00, choć w tym oknie składa się tylko 8,67% zamówień (B1 nie obalił), i w 238 z tych 250 blokad
trafiła R03, mimo że nadużycia w jej oknie (piątek i sobota 18:00-24:00) nie są częstsze niż zamówienia ani w Q1 2026,
ani w 2024-2025 (B2 obalił uzasadnienie R03 z 2022 roku). Przy koszcie uczciwej blokady K = 506 zł (Joanna Pietrzak)
uczciwe blokady kosztują 278 300 zł wobec 47 080,12 zł zablokowanych nadużyć, a każda z czterech reguł blokujących jest
na minusie (R01 −88 779,64 zł, R03 −127 315,73 zł, R05 −25 716,68 zł, R14 −12 683,83 zł); dla R01, R03 i R05 ten
znak trzyma się w losowaniach, w każdym kwartale 2025, przy innym podziale winy i w wariancie ostrożnym (B3-B6 nie
obaliły), a dla R14 nie, bo w dwóch kwartałach 2025 była na plusie (B4 obalił). Rekomendacja dla Glazurexu: R01 i R05
przenieść z blokady do kolejki, R03 wyłączyć, R14 na razie zostawić, a reguły kolejkowe zostawić do czasu wyceny
przeglądu (R07, R08, R09, R10 i R13 jako kandydatki do wyłączenia, R11 do wyjaśnienia); to zmniejsza liczbę blokad
z 564 do 36, dokłada 309 zdarzeń do kolejki i opłaca się nawet wtedy, gdy analitycy nie złapią żadnego z 12
przeniesionych nadużyć: +218 536,05 zł na kwartał, a +157 310,05 zł, gdy K liczyć tylko za blokady z zamówieniem
anulowanym (B7 nie obalił), dopóki jeden przegląd kosztuje mniej niż 509,09 zł.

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
- **Uczciwa blokada**: blokada reguł (`decyzja_regul = 'blokada'`) bez wiersza w `ryzyko_etykiety`. Etykiety są
  niepełne i wybiórcze, więc część uczciwych blokad mogła być nadużyciami, którym blokada zapobiegła i które dlatego
  nie dostały etykiety; kolumna „K, przy którym bilans = 0” w tabeli 16 pokazuje, jak bardzo musiałby się mylić koszt
  albo etykiety, żeby reguła wyszła na zero.
- **K**: koszt jednej uczciwej blokady, 506 zł. Podała Joanna Pietrzak, wartość jest zapisana z datą 2026-12-08
  w `api/api/contexts_boundaries/ryzyko_bc/zalozenia.yaml` (`koszty.koszt_uczciwej_blokady_pln`) i stamtąd czyta ją
  kod. Nie wiemy, z czego się składa (pytanie W5).
- **Bilans reguły blokującej**: wartość nadużyć, w które reguła trafiła, minus jej uczciwe blokady × K. Zdarzenie,
  w którym trafiło kilka reguł blokujących, liczy się przy każdej z nich. Reguły kolejkowe nie blokują, więc K ich
  nie dotyczy; ich kosztem jest czas analityków, którego wartości nie mamy (W4).

### Tabela 1. Sprawdziany

Sprawdziany R1-R7 dotyczą działania reguł, a B1-B7 uczciwych blokad. Kody reguł RULES-22 zawsze mają zero (R01-R14),
więc „R5” to sprawdzian, a „R05” reguła. Progi R1, R2 i R7 zapisałem po zapytaniach rozpoznawczych, które pokazały mi
wyniki, więc są słabsze. Progi R3-R6 zapisałem w opisie `c2_reguly.py`, a progi B1, B2 i B7 w opisie `c2_blokady.py`,
przed ich uruchomieniem. Progi B3-B6 zapisałem, gdy znaki bilansów Q1 2026 dało się już wyliczyć z tabeli 7, ale
przed policzeniem kwartałów 2025, losowań i wariantów. Werdykty liczą funkcje `sprawdziany` w `c2_reguly.py` oraz
`testy_okien`, `rekomendacje` i `podsumuj_scenariusz` w `c2_blokady.py` (klucz `sprawdziany` w plikach wyników).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| R1 | `decyzja_regul` wynika z `reguly_trafione` i akcji reguł: blokada, gdy trafiła reguła blokująca; kolejka, gdy trafiły tylko reguły kolejkowe; przepuszczenie, gdy żadna | odtworzenie decyzji dla każdego zdarzenia Q1 2026 (tabela 2) | choć jedno zdarzenie z inną decyzją albo z kodem spoza `ryzyko_reguly` | 0 niezgodnych decyzji na 127 181 zdarzeń; 0 nieznanych kodów | nie obalił |
| R2 | Analitycy przeglądają tylko kolejkę, a decyzję ma każde przejrzane zdarzenie i tylko ono | tabela 2 | choć jedno przejrzane zdarzenie spoza kolejki albo niezgodność przeglądu z decyzją | 0 i 0 | nie obalił |
| R3 | Etykiety zdarzeń Q1 2026 są kompletne | etykiety zdarzeń z 2024-01-01 – 2025-03-31 (obserwowanych ponad 1,5 roku): ile przyszło po ponad 183 dniach (tabela 10) | co najmniej 1% | 0 z 855; najdłuższe opóźnienie 164 dni | nie obalił |
| R4 | Alerty trafiają w nadużycia częściej niż losowe zdarzenia | 1 000 losowań bez zwracania tylu zdarzeń każdego typu, ile było alertów tego typu (ziarno 0) | precyzja alertów nie większa niż 97,5. percentyl losowań | 0,449% wobec 97,5. percentyla 0,322% (średnio 0,233%, najwięcej 0,352%) | nie obalił |
| R5 | Każda reguła z trafieniami trafia w nadużycia częściej niż losowe zdarzenia tych samych typów | prawdopodobieństwo co najmniej tylu trafień z etykietą przy losowym wyborze (tabela 7) | p ≥ 0,05 / 13 reguł z trafieniami = 0,0038 | 6 z 13 reguł nie przechodzi: R03 (p = 0,0069), R07, R08, R09, R10 (p = 0,0275), R13; R11 bez trafień | obalił |
| R6 | Q1 2026 jest typowym kwartałem | precyzja alertów w kwartałach (tabela 9) | precyzja Q1 2026 poza zakresem czterech kwartałów 2025 | 0,449% wobec 0,547-0,638% w 2025 | obalił |
| R7 | Blokada i odrzucenie przez analityka zatrzymują zamówienie | status zamówień z Q1 2026 na dzień eksportu (tabela 8) | ponad 1% takich zamówień ma status `zrealizowane`, `zwrot` albo `chargeback` | blokada: 152 z 564 (27,0%); odrzucenie: 115 z 118 (97,5%) | obalił (oba) |
| B1 | Uczciwe blokady przypadają na piątek 18:00-24:00 częściej niż zamówienia | udział okna wśród uczciwych blokad wobec wszystkich zamówień Q1 2026, test dwumianowy jednostronny (tabela 14) | udział nie większy albo p ≥ 0,05 | 45,45% uczciwych blokad wobec 8,67% zamówień; p < 0,0001 | nie obalił |
| B2 | Uzasadnienie R03 z 2022 roku nadal jest prawdziwe: nadużycia przy zamówieniach przypadają na piątek i sobotę 18:00-24:00 częściej niż zamówienia | ten sam test dla zamówień z etykietą, w Q1 2026 i w 2024-01 – 2025-12 (tabela 14b) | w którymkolwiek okresie udział nie większy albo p ≥ 0,05 | Q1 2026: 7,37% nadużyć wobec 13,59% zamówień (p = 0,98); 2024-2025: 13,80% wobec 14,09% (p = 0,61) | obalił |
| B3 | Znak bilansu każdej reguły blokującej w Q1 2026 jest pewny | 1 000 losowań ze zwracaniem trafień reguły, ziarno 0 (tabela 16b) | mniej niż 97,5% losowań z tym samym znakiem | R01, R03, R05: 100%; R14: 98,9% | nie obalił (wszystkie 4) |
| B4 | Znak bilansu powtarza się w czasie | bilans reguły w każdym kwartale 2025 (tabela 17) | choć jeden kwartał 2025 z innym znakiem niż Q1 2026 | R01, R03, R05: ujemny w 4 z 4 kwartałów; R14: dodatni w 2025-Q1 i 2025-Q2 | obalił dla R14; nie obalił dla R01, R03, R05 |
| B5 | Znak nie zależy od podziału winy między reguły | bilans marginalny: tylko blokady, w których reguła była jedyną regułą blokującą (tabela 16) | inny znak niż bilans pełny | wszystkie 4 ujemne | nie obalił |
| B6 | Znak nie zależy od tego, czy blokada naprawdę zatrzymała nadużycie (R7) | bilans ostrożny: liczy się tylko wartość nadużyć z zamówieniem `anulowane` (tabela 16) | inny znak niż bilans pełny | wszystkie 4 ujemne | nie obalił |
| B7 | Rekomendowana zmiana reguł blokujących opłaca się także w najgorszym przypadku | uniknięte uczciwe blokady × K − wartość nadużyć, które po zmianie nie są blokowane, gdy analitycy nie złapią żadnego z nich; drugi wariant liczy K tylko za blokady z zamówieniem anulowanym (tabela 19c) | wynik nie większy niż 0 zł w którymkolwiek wariancie | +218 536,05 zł i +157 310,05 zł | nie obalił |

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

**Uczciwe blokady i bilans reguł przy koszcie K** (tabele 11-19, sprawdziany B1-B7, kod `c2_blokady.py`).

### Tabela 11. Uczciwe blokady w Q1 2026

Wszystkie 564 blokady dotyczą zamówień. Wartość zamówienia to `kwota_pln`, czyli kwota brutto. Uczciwie zablokowane
zamówienia są dużo droższe od przeciętnego zamówienia: R01 i R03, które trafiają w większość uczciwych blokad
(tabela 15), mają w warunku próg kwoty (> 2 000 zł i > 1 500 zł).

| Miara | Q1 2026 |
|---|---|
| Blokady reguł (wszystkie to zamówienia) | 564 |
| w tym z etykietą nadużycia | 14 |
| w tym uczciwe (bez etykiety) | 550 |
| Uczciwe blokady (% blokad) | 97,5 |
| Uczciwe blokady, w których trafiło kilka reguł blokujących | 46 |
| Średnia wartość zamówienia przy uczciwej blokadzie (zł brutto) | 2 299,91 |
| Mediana wartości zamówienia przy uczciwej blokadzie (zł) | 2 194,78 |
| Suma wartości uczciwie zablokowanych zamówień (zł) | 1 264 948,58 |
| Średnia wartość zablokowanego nadużycia (zł) | 3 362,87 |
| Średnia wartość wszystkich zamówień Q1 2026 (zł) | 329,01 |
| Mediana wartości wszystkich zamówień Q1 2026 (zł) | 180,51 |
| Koszt uczciwych blokad: uczciwe blokady × K (zł) | 278 300,00 |
| Wartość zablokowanych nadużyć (zł) | 47 080,12 |
| Bilans wszystkich blokad: wartość zablokowanych nadużyć − koszt uczciwych blokad (zł) | −231 219,88 |

### Tabela 11b. Status uczciwie zablokowanych zamówień

Status to stan na dzień eksportu. 125 uczciwie zablokowanych zamówień zostało mimo to zrealizowanych; nie wiemy, czy
K dotyczy także ich (pytanie W5).

| Status zamówienia (stan na 2026-09-30) | Uczciwe blokady | % uczciwych blokad | Średnia wartość (zł) |
|---|---|---|---|
| anulowane | 406 | 73,8 | 2 654,01 |
| zrealizowane | 125 | 22,7 | 1 317,40 |
| zwrot | 19 | 3,5 | 1 197,13 |

### Tabela 12. Uczciwe blokady według dnia tygodnia (czas lokalny)

„Udział w blokadach / udział w zamówieniach” powyżej 1 znaczy, że ten dzień ma więcej uczciwych blokad, niż wynikałoby
z liczby zamówień. Ostatnie kolumny pokazują dla porównania nadużycia przy zamówieniach.

| Dzień tygodnia | Uczciwe blokady | % uczciwych blokad | Zamówienia | % zamówień | Udział w blokadach / udział w zamówieniach | Nadużycia przy zamówieniach | % nadużyć przy zamówieniach |
|---|---|---|---|---|---|---|---|
| poniedziałek | 44 | 8,0 | 10 490 | 14,6 | 0,55 | 15 | 15,8 |
| wtorek | 36 | 6,5 | 10 188 | 14,2 | 0,46 | 16 | 16,8 |
| środa | 45 | 8,2 | 9 366 | 13,0 | 0,63 | 13 | 13,7 |
| czwartek | 44 | 8,0 | 10 286 | 14,3 | 0,56 | 19 | 20,0 |
| piątek | 268 | 48,7 | 11 999 | 16,7 | 2,92 | 8 | 8,4 |
| sobota | 79 | 14,4 | 9 417 | 13,1 | 1,10 | 13 | 13,7 |
| niedziela | 34 | 6,2 | 10 151 | 14,1 | 0,44 | 11 | 11,6 |

### Tabela 13. Uczciwe blokady według godziny (czas lokalny)

| Godzina | Uczciwe blokady | % uczciwych blokad | w tym w piątek | Zamówienia | % zamówień | Udział w blokadach / udział w zamówieniach | Nadużycia przy zamówieniach |
|---|---|---|---|---|---|---|---|
| 00:00-00:59 | 5 | 0,9 | 0 | 886 | 1,2 | 0,74 | 0 |
| 01:00-01:59 | 6 | 1,1 | 1 | 633 | 0,9 | 1,24 | 2 |
| 02:00-02:59 | 0 | 0,0 | 0 | 530 | 0,7 | 0,00 | 0 |
| 03:00-03:59 | 0 | 0,0 | 0 | 493 | 0,7 | 0,00 | 0 |
| 04:00-04:59 | 0 | 0,0 | 0 | 426 | 0,6 | 0,00 | 0 |
| 05:00-05:59 | 2 | 0,4 | 0 | 543 | 0,8 | 0,48 | 1 |
| 06:00-06:59 | 4 | 0,7 | 0 | 956 | 1,3 | 0,55 | 1 |
| 07:00-07:59 | 10 | 1,8 | 0 | 1 760 | 2,4 | 0,74 | 2 |
| 08:00-08:59 | 4 | 0,7 | 1 | 2 616 | 3,6 | 0,20 | 3 |
| 09:00-09:59 | 15 | 2,7 | 2 | 3 100 | 4,3 | 0,63 | 2 |
| 10:00-10:59 | 11 | 2,0 | 2 | 3 309 | 4,6 | 0,43 | 5 |
| 11:00-11:59 | 17 | 3,1 | 2 | 3 798 | 5,3 | 0,59 | 4 |
| 12:00-12:59 | 14 | 2,5 | 3 | 4 732 | 6,6 | 0,39 | 10 |
| 13:00-13:59 | 16 | 2,9 | 1 | 4 610 | 6,4 | 0,45 | 5 |
| 14:00-14:59 | 14 | 2,5 | 0 | 4 145 | 5,8 | 0,44 | 9 |
| 15:00-15:59 | 12 | 2,2 | 1 | 3 306 | 4,6 | 0,47 | 4 |
| 16:00-16:59 | 11 | 2,0 | 1 | 3 404 | 4,7 | 0,42 | 3 |
| 17:00-17:59 | 24 | 4,4 | 4 | 3 703 | 5,2 | 0,85 | 4 |
| 18:00-18:59 | 42 | 7,6 | 29 | 4 630 | 6,4 | 1,19 | 6 |
| 19:00-19:59 | 85 | 15,5 | 57 | 5 653 | 7,9 | 1,97 | 10 |
| 20:00-20:59 | 86 | 15,6 | 52 | 5 918 | 8,2 | 1,90 | 8 |
| 21:00-21:59 | 86 | 15,6 | 53 | 5 704 | 7,9 | 1,97 | 7 |
| 22:00-22:59 | 51 | 9,3 | 33 | 4 398 | 6,1 | 1,52 | 6 |
| 23:00-23:59 | 35 | 6,4 | 26 | 2 644 | 3,7 | 1,73 | 3 |

### Tabela 14. Piątek 18:00-24:00 i okno R03 (sprawdzian B1)

Okno 18:00-24:00 to godziny od 18:00:00 do 23:59:59 czasu lokalnego, tak jak w warunku R03.

| Okno (czas lokalny) | Uczciwe blokady w oknie | % uczciwych blokad | w tym z trafioną R03 | Zamówienia w oknie | % zamówień | Nadużycia przy zamówieniach w oknie | % nadużyć przy zamówieniach |
|---|---|---|---|---|---|---|---|
| piątek 18:00-24:00 | 250 | 45,45 | 238 | 6 234 | 8,67 | 2 | 2,11 |
| sobota 18:00-24:00 | 55 | 10,00 | 48 | 3 537 | 4,92 | 5 | 5,26 |
| piątek lub sobota 18:00-24:00 (okno R03) | 305 | 55,45 | 286 | 9 771 | 13,59 | 7 | 7,37 |

### Tabela 14b. Czy nadużycia przypadają na okno R03 (sprawdzian B2)

Uzasadnienie R03 z marca 2022 mówi o fali oszustw kartowych w piątkowe i sobotnie wieczory. Drugi wiersz to
2024-01 – 2025-12, żeby wynik nie zależał od jednego kwartału; od każdego zdarzenia z tego okresu do eksportu mija
więcej niż 164 dni, czyli najdłuższe zaobserwowane opóźnienie etykiety (tabela 10).

| Okres | Zamówienia | w oknie piątek lub sobota 18:00-24:00 | % zamówień | Nadużycia przy zamówieniach | w oknie | % nadużyć |
|---|---|---|---|---|---|---|
| Q1 2026 | 71 897 | 9 771 | 13,59 | 95 | 7 | 7,37 |
| 2024-01 – 2025-12 | 549 371 | 77 386 | 14,09 | 819 | 113 | 13,80 |

### Tabela 15. Udział każdej reguły w uczciwych blokadach

Procenty sumują się do więcej niż 100%: w 46 uczciwych blokadach trafiło kilka reguł blokujących, a w części blokad
trafiły też reguły kolejkowe. Reguły kolejkowe same nie blokują; są tu tylko dla pełnego obrazu.

| Reguła | Akcja reguły | Uczciwe blokady, w których trafiła | % uczciwych blokad | Uczciwe blokady, w których była jedyną regułą blokującą | % uczciwych blokad | Zablokowane nadużycia, w których trafiła |
|---|---|---|---|---|---|---|
| R01 | blokada | 215 | 39,1 | 169 | 30,7 | 4 |
| R02 | kolejka | 8 | 1,5 | – | – | 6 |
| R03 | blokada | 286 | 52,0 | 241 | 43,8 | 3 |
| R04 | kolejka | 7 | 1,3 | – | – | 0 |
| R05 | blokada | 61 | 11,1 | 61 | 11,1 | 5 |
| R06 | kolejka | 3 | 0,5 | – | – | 5 |
| R07 | kolejka | 19 | 3,5 | – | – | 2 |
| R12 | kolejka | 6 | 1,1 | – | – | 2 |
| R13 | kolejka | 15 | 2,7 | – | – | 2 |
| R14 | blokada | 34 | 6,2 | 33 | 6,0 | 2 |

### Tabela 16. Bilans reguł blokujących przy K = 506 zł (sprawdziany B5 i B6)

Bilans = wartość trafionych nadużyć − uczciwe blokady × K. „K, przy którym bilans = 0” to wartość trafionych nadużyć
podzielona przez liczbę uczciwych blokad: reguła opłaca się tylko wtedy, gdy uczciwa blokada kosztuje mniej. Bilans
marginalny liczy tylko blokady, w których reguła była jedyną regułą blokującą, czyli to, co zniknie po jej wyłączeniu.
Bilans ostrożny liczy jako zatrzymane tylko nadużycia, których zamówienie ma status `anulowane` (R7). Ostatnia
kolumna mówi, ile uczciwych blokad musiałoby w rzeczywistości być nieoznaczonymi nadużyciami (o średniej wartości
nadużyć tej reguły), żeby bilans wyszedł na zero (P4).

| Reguła | Właściciel | Trafienia | Trafione nadużycia | Wartość trafionych nadużyć (zł) | Uczciwe blokady | Uczciwe blokady × K (zł) | Bilans (zł) | K, przy którym bilans = 0 (zł) | Bilans marginalny, tylko blokady z tą jedyną regułą blokującą (zł) | Wartość nadużyć z zamówieniem anulowanym (zł) | Bilans ostrożny (zł) | Nieoznaczone nadużycia wśród uczciwych blokad potrzebne do bilansu 0 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | Robert Malinowski | 219 | 4 | 20 010,36 | 215 | 108 790,00 | −88 779,64 | 93,07 | −65 503,64 | 14 030,64 | −94 759,36 | 17 |
| R03 | Robert Malinowski | 289 | 3 | 17 400,27 | 286 | 144 716,00 | −127 315,73 | 60,84 | −104 545,73 | 15 313,74 | −129 402,26 | 21 |
| R05 | Bramka płatności (dostawca) | 66 | 5 | 5 149,32 | 61 | 30 866,00 | −25 716,68 | 84,42 | −25 716,68 | 0,00 | −30 866,00 | 17 |
| R14 | Robert Malinowski | 36 | 2 | 4 520,17 | 34 | 17 204,00 | −12 683,83 | 132,95 | −12 177,83 | 4 520,17 | −12 683,83 | 5 |

### Tabela 16b. Losowania bilansu (sprawdzian B3)

| Reguła | Bilans Q1 2026 (zł) | 2,5. percentyl losowań (zł) | 97,5. percentyl losowań (zł) | Losowania z tym samym znakiem (%) |
|---|---|---|---|---|
| R01 | −88 779,64 | −107 417,53 | −62 861,87 | 100,0 |
| R03 | −127 315,73 | −146 234,00 | −93 479,10 | 100,0 |
| R05 | −25 716,68 | −31 373,77 | −18 808,40 | 100,0 |
| R14 | −12 683,83 | −18 216,00 | −2 461,70 | 98,9 |

### Tabela 16c. Reguły kolejkowe: trafione nadużycia i ich wartość

Reguły kolejkowe nie blokują, więc nie mają uczciwych blokad i K ich nie dotyczy. Ich kosztem są przeglądy alertów
bez etykiety, a tego kosztu nie mamy (W4).

| Reguła | Właściciel | Trafienia | Trafione nadużycia | Wartość trafionych nadużyć (zł) | Precyzja (%) | Alerty bez etykiety | Koszt alertów bez etykiety |
|---|---|---|---|---|---|---|---|
| R02 | Robert Malinowski | 174 | 19 | 53 317,61 | 10,920 | 155 | nie policzono: brak kosztu przeglądu (W4) |
| R04 | Bramka płatności (dostawca) | 666 | 7 | 5 902,24 | 1,051 | 659 | nie policzono: brak kosztu przeglądu (W4) |
| R06 | Robert Malinowski | 535 | 7 | 7 260,16 | 1,308 | 528 | nie policzono: brak kosztu przeglądu (W4) |
| R07 | Kamil Nowicki | 2 898 | 6 | 21 435,60 | 0,207 | 2 892 | nie policzono: brak kosztu przeglądu (W4) |
| R08 | Dział obsługi zwrotów | 1 511 | 4 | 3 240,96 | 0,265 | 1 507 | nie policzono: brak kosztu przeglądu (W4) |
| R09 | Dział obsługi zwrotów | 1 314 | 1 | 3 035,98 | 0,076 | 1 313 | nie policzono: brak kosztu przeglądu (W4) |
| R10 | Zespół Glazurex Club | 586 | 4 | 3 810,00 | 0,683 | 582 | nie policzono: brak kosztu przeglądu (W4) |
| R11 | Zespół Glazurex Club | 0 | 0 | 0,00 | – | 0 | nie policzono: brak kosztu przeglądu (W4) |
| R12 | Robert Malinowski | 10 | 4 | 34 579,36 | 40,000 | 6 | nie policzono: brak kosztu przeglądu (W4) |
| R13 | Kamil Nowicki | 2 519 | 4 | 7 755,26 | 0,159 | 2 515 | nie policzono: brak kosztu przeglądu (W4) |

### Tabela 17. Bilans reguł blokujących w kwartałach 2025-Q1 – 2026-Q1 (sprawdzian B4)

| Reguła | Kwartał | Trafienia | Trafione nadużycia | Wartość nadużyć (zł) | Uczciwe blokady | Bilans (zł) |
|---|---|---|---|---|---|---|
| R01 | 2025-Q1 | 237 | 4 | 23 520,07 | 233 | −94 377,93 |
| R01 | 2025-Q2 | 326 | 4 | 15 477,51 | 322 | −147 454,49 |
| R01 | 2025-Q3 | 255 | 2 | 5 531,98 | 253 | −122 486,02 |
| R01 | 2025-Q4 | 220 | 5 | 28 635,09 | 215 | −80 154,91 |
| R01 | 2026-Q1 | 219 | 4 | 20 010,36 | 215 | −88 779,64 |
| R03 | 2025-Q1 | 211 | 4 | 12 735,90 | 207 | −92 006,10 |
| R03 | 2025-Q2 | 291 | 10 | 58 931,32 | 281 | −83 254,68 |
| R03 | 2025-Q3 | 264 | 6 | 20 932,33 | 258 | −109 615,67 |
| R03 | 2025-Q4 | 274 | 3 | 7 684,88 | 271 | −129 441,12 |
| R03 | 2026-Q1 | 289 | 3 | 17 400,27 | 286 | −127 315,73 |
| R05 | 2025-Q1 | 44 | 3 | 3 138,72 | 41 | −17 607,28 |
| R05 | 2025-Q2 | 64 | 4 | 4 500,29 | 60 | −25 859,71 |
| R05 | 2025-Q3 | 50 | 3 | 1 861,73 | 47 | −21 920,27 |
| R05 | 2025-Q4 | 47 | 6 | 6 576,10 | 41 | −14 169,90 |
| R05 | 2026-Q1 | 66 | 5 | 5 149,32 | 61 | −25 716,68 |
| R14 | 2025-Q1 | 21 | 3 | 11 157,20 | 18 | 2 049,20 |
| R14 | 2025-Q2 | 37 | 7 | 25 396,09 | 30 | 10 216,09 |
| R14 | 2025-Q3 | 34 | 6 | 8 752,29 | 28 | −5 415,71 |
| R14 | 2025-Q4 | 29 | 4 | 7 388,58 | 25 | −5 261,42 |
| R14 | 2026-Q1 | 36 | 2 | 4 520,17 | 34 | −12 683,83 |

### Tabela 18. Rekomendacja dla każdej reguły

Rekomendację wyznacza reguła zapisana w opisie `c2_blokady.py` przed uruchomieniem zapytań:

- reguła blokująca z bilansem dodatnim, którego nie obaliły B3-B6: zostawić blokadę;
- reguła blokująca z bilansem ujemnym, którego nie obaliły B3 i B4: zmienić blokadę na kolejkę, jeśli jej precyzja
  jest wyższa niż precyzja kolejki dziś (0,331%, tabela 6) i R5 nie obalił „lepsza niż losowa”, a w przeciwnym razie
  wyłączyć;
- reguła blokująca z obalonym B3 albo B4: bez rekomendacji, bo znak bilansu jest niepewny;
- reguła kolejkowa: K jej nie dotyczy, więc decyzja czeka na koszt przeglądu (W4); reguły, dla których R5 obalił
  „lepsza niż losowa”, to kandydatki do wyłączenia.

Co z tego wynika, prostymi słowami:

- **R01 (zamówienie > 2 000 zł, konto młodsze niż 7 dni) i R05 (≥ 3 odmowy autoryzacji w 60 min): przenieść
  z blokady do kolejki.** Trafiają w nadużycia kilka razy częściej niż przeciętny alert w kolejce (1,826% i 7,576%
  wobec 0,331%), ale każda uczciwa blokada kosztuje więcej, niż te reguły ratują: opłacałyby się dopiero przy K
  poniżej 93,07 zł i 84,42 zł. R05 należy do dostawcy bramki płatności, więc zmianę trzeba z nim uzgodnić.
- **R03 (piątek i sobota 18:00-24:00, > 1 500 zł, nowe urządzenie): wyłączyć.** Daje najwięcej uczciwych blokad
  (286 w Q1 2026, w 241 z nich jako jedyna reguła blokująca), ma ujemny bilans w każdym kwartale 2025, nie jest
  lepsza niż losowanie (R5), a nadużycia nie są dziś częstsze w jej oknie (B2). Po jej wyłączeniu 219 zablokowanych
  w Q1 2026 zamówień, w których trafiła tylko R03, przeszłoby bez alertu; żadne z nich nie ma etykiety nadużycia
  (tabela 19).
- **R14 (czarna lista): na razie bez zmian.** W Q1 2026 jest na minusie, ale w 2025 roku dwa kwartały były na plusie,
  a cały 2025 rok dał +1 588,16 zł, więc znak nie jest pewny (B4). Ocenić ponownie, gdy etykiety Q2 2026 będą kompletne.
- **Reguły kolejkowe: bez zmian do czasu wyceny przeglądu.** R02, R04, R06 i R12 trafiają w nadużycia częściej niż
  losowanie. R07, R08, R09, R10 i R13 nie (R5), więc to kandydatki do wyłączenia, które zwolniłyby większość kolejki
  (tabela 7c). R11 nie trafiła ani razu i trzeba ją wyjaśnić (W2).

| Reguła | Akcja dziś | Właściciel | Precyzja Q1 2026 (%) | Bilans Q1 2026 przy K (zł) | Bilans 2025 (zł) | Kwartały 2025 z tym samym znakiem | R5 (lepsza niż losowa) | B3 | B4 | B5 | B6 | Rekomendacja |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R01 | blokada | Robert Malinowski | 1,826 | −88 779,64 | −444 473,35 | 4 z 4 | nie obalił | nie obalił | nie obalił | nie obalił | nie obalił | **zmienić blokadę na kolejkę** |
| R02 | kolejka | Robert Malinowski | 10,920 | K nie dotyczy | – | – | nie obalił | – | – | – | – | **zostawić w kolejce; K nie dotyczy, koszt przeglądu nieznany (W4)** |
| R03 | blokada | Robert Malinowski | 1,038 | −127 315,73 | −414 317,57 | 4 z 4 | obalił | nie obalił | nie obalił | nie obalił | nie obalił | **wyłączyć** |
| R04 | kolejka | Bramka płatności (dostawca) | 1,051 | K nie dotyczy | – | – | nie obalił | – | – | – | – | **zostawić w kolejce; K nie dotyczy, koszt przeglądu nieznany (W4)** |
| R05 | blokada | Bramka płatności (dostawca) | 7,576 | −25 716,68 | −79 557,16 | 4 z 4 | nie obalił | nie obalił | nie obalił | nie obalił | nie obalił | **zmienić blokadę na kolejkę** |
| R06 | kolejka | Robert Malinowski | 1,308 | K nie dotyczy | – | – | nie obalił | – | – | – | – | **zostawić w kolejce; K nie dotyczy, koszt przeglądu nieznany (W4)** |
| R07 | kolejka | Kamil Nowicki | 0,207 | K nie dotyczy | – | – | obalił | – | – | – | – | **kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)** |
| R08 | kolejka | Dział obsługi zwrotów | 0,265 | K nie dotyczy | – | – | obalił | – | – | – | – | **kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)** |
| R09 | kolejka | Dział obsługi zwrotów | 0,076 | K nie dotyczy | – | – | obalił | – | – | – | – | **kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)** |
| R10 | kolejka | Zespół Glazurex Club | 0,683 | K nie dotyczy | – | – | obalił | – | – | – | – | **kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)** |
| R11 | kolejka | Zespół Glazurex Club | – | K nie dotyczy | – | – | brak trafień | – | – | – | – | **nie trafia: wyjaśnić (W2), K nie dotyczy** |
| R12 | kolejka | Robert Malinowski | 40,000 | K nie dotyczy | – | – | nie obalił | – | – | – | – | **zostawić w kolejce; K nie dotyczy, koszt przeglądu nieznany (W4)** |
| R13 | kolejka | Kamil Nowicki | 0,159 | K nie dotyczy | – | – | obalił | – | – | – | – | **kandydatka do wyłączenia (R5); decyzja po koszcie przeglądu (W4)** |
| R14 | blokada | Robert Malinowski | 5,556 | −12 683,83 | 1 588,16 | 2 z 4 | nie obalił | nie obalił | obalił | nie obalił | nie obalił | **bez rekomendacji: znak bilansu niepewny** |

### Tabela 19. Skutek rekomendacji w Q1 2026 (sprawdzian B7)

Te same zdarzenia Q1 2026 z decyzją reguł po zmianie: R01 i R05 z akcją `kolejka`, R03 wyłączona, pozostałe reguły bez
zmian. Ile z 309 nowych zdarzeń w kolejce przejrzą analitycy i ile z 12 przeniesionych nadużyć odrzucą, nie wiemy
(W3), dlatego B7 liczy najgorszy przypadek: analitycy nie łapią żadnego z nich.

| Decyzja dziś | Decyzja po zmianie | Zdarzenia | Z etykietą | Wartość nadużyć (zł) | Bez etykiety | w tym zamówienie anulowane |
|---|---|---|---|---|---|---|
| blokada | blokada | 36 | 2 | 4 520,17 | 34 | 11 |
| blokada | kolejka | 309 | 12 | 42 559,95 | 297 | 240 |
| blokada | przepusc | 219 | 0 | 0,00 | 219 | 155 |
| kolejka | kolejka | 9 670 | 32 | 56 876,28 | 9 638 | 128 |
| przepusc | przepusc | 116 947 | 179 | 219 632,09 | 116 768 | 1 769 |

### Tabela 19b. Blokady, kolejka i nadużycia dziś i po zmianie

| Miara | Dziś (RULES-22) | Po zmianie |
|---|---|---|
| Blokady | 564 | 36 |
| Uczciwe blokady | 550 | 34 |
| Koszt uczciwych blokad, × K (zł) | 278 300,00 | 17 204,00 |
| Zablokowane nadużycia | 14 | 2 |
| Zdarzenia w kolejce | 9 670 | 9 979 |
| Nadużycia przeniesione z blokady do kolejki | – | 12 |
| Nadużycia, które po zmianie przechodzą bez alertu | – | 0 |
| Wartość nadużyć, które przestają być blokowane (zł) | – | 42 559,95 |

### Tabela 19c. Bilans zmiany w najgorszym przypadku (sprawdzian B7)

Bilans nie zawiera kosztu 309 dodatkowych przeglądów, bo tego kosztu nie mamy (W4). Ostatnia kolumna mówi, ile
mógłby kosztować jeden przegląd, żeby zmiana wciąż wychodziła co najmniej na zero.

| Wariant K | Uniknięte uczciwe blokady | × K (zł) | − wartość nadużyć, które przestają być blokowane (zł) | Bilans zmiany w najgorszym przypadku (zł) | Koszt jednego nowego przeglądu, przy którym bilans = 0 (zł) |
|---|---|---|---|---|---|
| K za każdą uczciwą blokadę | 516 | 261 096,00 | 42 559,95 | 218 536,05 | 707,24 |
| K tylko za uczciwą blokadę z zamówieniem anulowanym | 395 | 199 870,00 | 42 559,95 | 157 310,05 | 509,09 |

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

**Tabele 11-19 (uczciwe blokady)** odtwarza drugie polecenie; czyta K z `ryzyko_bc/zalozenia.yaml` i zapisuje wyniki,
losowania, rekomendacje i skutek zmiany do `api/api/ai/fraud_model/evals/wyniki_c2_blokady.json`:

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_blokady
```

Zapytania 11-16 zaczynają się od tego samego wspólnego bloku `zbior_sql` co zapytania 2-8 (pokazanego niżej), a `$k`
to parametr z wartością K. Kod w Pythonie w `c2_blokady.py`, poza zapytaniami:

- `testy_okien` (B1, B2): test dwumianowy jednostronny (`scipy.stats.binomtest`) udziału okna wśród uczciwych blokad
  albo nadużyć wobec udziału wśród wszystkich zamówień.
- `bootstrap_bilansu` (B3): dla każdej reguły blokującej 1 000 losowań ze zwracaniem jej trafień z Q1 2026
  (`numpy.random.default_rng(0)`) i bilans każdego losowania.
- `rekomendacje` (B4-B6 i tabela 18): porównanie znaków bilansu pełnego, kwartalnego, marginalnego i ostrożnego oraz
  reguła rekomendacji z opisu modułu; R5 bierze z `test_regul` w `c2_reguly.py`.
- `zapytanie_scenariusza` i `podsumuj_scenariusz` (tabele 19-19c, B7): akcje reguł po zmianie z tabeli 18 wstawione
  do zapytania 19 i bilans zmiany w najgorszym przypadku.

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

### Zapytania tabel 11-19 (`c2_blokady.py`)

#### Zapytanie 11_podsumowanie (po wspólnym początku `zbior_sql`)

```sql
, blokady AS (
    SELECT z.*, zam.status_zamowienia
    FROM zbior z
    JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
    WHERE z.decyzja_regul = 'blokada'
),
blokujace AS (
    SELECT k.id_zdarzenia, count(*) AS reguly_blokujace
    FROM kody k JOIN ryzyko_reguly g ON g.kod = k.kod
    WHERE g.akcja = 'blokada'
    GROUP BY 1
)
SELECT (SELECT count(*) FROM zbior WHERE decyzja_regul = 'blokada') AS blokady_w_zbiorze,
       count(*) AS blokady_zamowien,
       count(typ_naduzycia) AS blokady_z_etykieta,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) AS uczciwe_blokady,
       round(100 * count(*) FILTER (WHERE typ_naduzycia IS NULL) / count(*), 1) AS uczciwe_pct,
       count(*) FILTER (WHERE typ_naduzycia IS NULL AND b.reguly_blokujace > 1)
           AS uczciwe_z_kilkoma_regulami_blokujacymi,
       round(avg(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_srednia_pln,
       round(median(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_mediana_pln,
       round(sum(kwota_pln) FILTER (WHERE typ_naduzycia IS NULL), 2) AS uczciwe_suma_pln,
       round(avg(kwota_pln) FILTER (WHERE typ_naduzycia IS NOT NULL), 2) AS zablokowane_naduzycia_srednia_pln,
       (SELECT round(avg(kwota_pln), 2) FROM zbior WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_srednia_pln,
       (SELECT round(median(kwota_pln), 2) FROM zbior WHERE typ_zdarzenia = 'zamowienie') AS zamowienia_mediana_pln,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) * $k AS koszt_uczciwych_blokad_pln,
       round(coalesce(sum(kwota_straty_pln), 0), 2) AS wartosc_zablokowanych_naduzyc_pln,
       round(coalesce(sum(kwota_straty_pln), 0) - count(*) FILTER (WHERE typ_naduzycia IS NULL) * $k, 2)
           AS bilans_wszystkich_blokad_pln
FROM blokady
JOIN blokujace b USING (id_zdarzenia)
```

#### Zapytanie 11b_status_uczciwych (po wspólnym początku `zbior_sql`)

```sql
SELECT zam.status_zamowienia,
       count(*) AS uczciwe_blokady,
       round(100 * count(*) / sum(count(*)) OVER (), 1) AS uczciwe_blokady_pct,
       round(avg(z.kwota_pln), 2) AS srednia_pln
FROM zbior z
JOIN esklep_zamowienia zam ON zam.id_zamowienia = z.id_zrodla
WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
GROUP BY 1
ORDER BY 2 DESC
```

#### Zapytanie 12_dzien_tygodnia (po wspólnym początku `zbior_sql`)

```sql
, zam AS (
    SELECT *, isodow(lokalny) AS dzien FROM zbior WHERE typ_zdarzenia = 'zamowienie'
),
liczby AS (
    SELECT dzien,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) AS zamowienia,
           count(typ_naduzycia) AS naduzycia_zamowien
    FROM zam
    GROUP BY 1
)
SELECT dzien, CASE dzien WHEN 1 THEN 'poniedziałek' WHEN 2 THEN 'wtorek' WHEN 3 THEN 'środa' WHEN 4 THEN 'czwartek' WHEN 5 THEN 'piątek' WHEN 6 THEN 'sobota' ELSE 'niedziela' END AS dzien_tygodnia,
       uczciwe_blokady,
       round(100 * uczciwe_blokady / sum(uczciwe_blokady) OVER (), 1) AS uczciwe_blokady_pct,
       zamowienia,
       round(100 * zamowienia / sum(zamowienia) OVER (), 1) AS zamowienia_pct,
       round((uczciwe_blokady / sum(uczciwe_blokady) OVER ()) / (zamowienia / sum(zamowienia) OVER ()), 2)
           AS blokady_wobec_zamowien,
       naduzycia_zamowien,
       round(100 * naduzycia_zamowien / sum(naduzycia_zamowien) OVER (), 1) AS naduzycia_zamowien_pct
FROM liczby
ORDER BY dzien
```

#### Zapytanie 13_godzina (po wspólnym początku `zbior_sql`)

```sql
, liczby AS (
    SELECT hour(lokalny) AS godzina,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) FILTER (WHERE decyzja_regul = 'blokada' AND typ_naduzycia IS NULL
                              AND isodow(lokalny) = 5) AS uczciwe_blokady_piatek,
           count(*) AS zamowienia,
           count(typ_naduzycia) AS naduzycia_zamowien
    FROM zbior
    WHERE typ_zdarzenia = 'zamowienie'
    GROUP BY 1
)
SELECT godzina,
       uczciwe_blokady,
       round(100 * uczciwe_blokady / sum(uczciwe_blokady) OVER (), 1) AS uczciwe_blokady_pct,
       uczciwe_blokady_piatek,
       zamowienia,
       round(100 * zamowienia / sum(zamowienia) OVER (), 1) AS zamowienia_pct,
       round((uczciwe_blokady / sum(uczciwe_blokady) OVER ()) / (zamowienia / sum(zamowienia) OVER ()), 2)
           AS blokady_wobec_zamowien,
       naduzycia_zamowien
FROM liczby
ORDER BY godzina
```

#### Zapytanie 14_okna (po wspólnym początku `zbior_sql`)

```sql
, zam AS (
    SELECT z.*, isodow(z.lokalny) AS dzien, hour(z.lokalny) AS godzina,
           list_contains(string_split(coalesce(z.reguly_trafione, ''), ';'), 'R03') AS r03
    FROM zbior z
    WHERE z.typ_zdarzenia = 'zamowienie'
),
okna(kolejnosc, okno, dni) AS (
    VALUES (1, 'piątek 18:00-24:00', [5]), (2, 'sobota 18:00-24:00', [6]),
           (3, 'piątek lub sobota 18:00-24:00 (okno R03)', [5, 6])
),
liczby AS (
    SELECT o.kolejnosc, o.okno,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
                              AND list_contains(o.dni, z.dzien) AND z.godzina >= 18) AS uczciwe_blokady_w_oknie,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL) AS uczciwe_blokady,
           count(*) FILTER (WHERE z.decyzja_regul = 'blokada' AND z.typ_naduzycia IS NULL
                              AND list_contains(o.dni, z.dzien) AND z.godzina >= 18 AND z.r03) AS uczciwe_w_oknie_z_r03,
           count(*) FILTER (WHERE list_contains(o.dni, z.dzien) AND z.godzina >= 18) AS zamowienia_w_oknie,
           count(*) AS zamowienia,
           count(z.typ_naduzycia) FILTER (WHERE list_contains(o.dni, z.dzien) AND z.godzina >= 18)
               AS naduzycia_w_oknie,
           count(z.typ_naduzycia) AS naduzycia_zamowien
    FROM okna o
    CROSS JOIN zam z
    GROUP BY o.kolejnosc, o.okno
)
SELECT okno, uczciwe_blokady_w_oknie, uczciwe_blokady,
       round(100 * uczciwe_blokady_w_oknie / uczciwe_blokady, 2) AS uczciwe_blokady_w_oknie_pct,
       uczciwe_w_oknie_z_r03, zamowienia_w_oknie, zamowienia,
       round(100 * zamowienia_w_oknie / zamowienia, 2) AS zamowienia_w_oknie_pct,
       naduzycia_w_oknie, naduzycia_zamowien,
       round(100 * naduzycia_w_oknie / naduzycia_zamowien, 2) AS naduzycia_w_oknie_pct
FROM liczby
ORDER BY kolejnosc
```

#### Zapytanie 14b_uzasadnienie_r03

```sql
WITH z AS (
    SELECT timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS lokalny, e.typ_naduzycia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE r.typ_zdarzenia = 'zamowienie'
),
okresy(kolejnosc, okres, poczatek, koniec) AS (
    VALUES (1, 'Q1 2026', TIMESTAMP '2026-01-01', TIMESTAMP '2026-04-01'),
           (2, '2024-01 – 2025-12', TIMESTAMP '2024-01-01', TIMESTAMP '2026-01-01')
)
SELECT o.okres,
       count(*) AS zamowienia,
       count(*) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) AS zamowienia_w_oknie,
       round(100 * count(*) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) / count(*), 2)
           AS zamowienia_w_oknie_pct,
       count(z.typ_naduzycia) AS naduzycia,
       count(z.typ_naduzycia) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18) AS naduzycia_w_oknie,
       round(100 * count(z.typ_naduzycia) FILTER (WHERE isodow(z.lokalny) IN (5, 6) AND hour(z.lokalny) >= 18)
             / count(z.typ_naduzycia), 2) AS naduzycia_w_oknie_pct
FROM okresy o
JOIN z ON z.lokalny >= o.poczatek AND z.lokalny < o.koniec
GROUP BY o.kolejnosc, o.okres
ORDER BY o.kolejnosc
```

#### Zapytanie 15_udzial_regul (po wspólnym początku `zbior_sql`)

```sql
, blok AS (
    SELECT * FROM zbior WHERE decyzja_regul = 'blokada'
),
k AS (
    SELECT kd.id_zdarzenia, kd.kod, g.akcja
    FROM kody kd JOIN ryzyko_reguly g ON g.kod = kd.kod
    WHERE kd.id_zdarzenia IN (SELECT id_zdarzenia FROM blok)
),
blokujace AS (
    SELECT id_zdarzenia, count(*) FILTER (WHERE akcja = 'blokada') AS reguly_blokujace FROM k GROUP BY 1
),
wszystkie AS (
    SELECT count(*) FILTER (WHERE typ_naduzycia IS NULL) AS uczciwe FROM blok
)
SELECT k.kod, any_value(k.akcja) AS akcja,
       count(*) FILTER (WHERE b.typ_naduzycia IS NULL) AS uczciwe_blokady_z_regula,
       round(100 * count(*) FILTER (WHERE b.typ_naduzycia IS NULL) / any_value(w.uczciwe), 1) AS uczciwe_blokady_pct,
       count(*) FILTER (WHERE b.typ_naduzycia IS NULL AND k.akcja = 'blokada' AND bl.reguly_blokujace = 1)
           AS uczciwe_tylko_przez_te_regule,
       round(100 * count(*) FILTER (WHERE b.typ_naduzycia IS NULL AND k.akcja = 'blokada' AND bl.reguly_blokujace = 1)
             / any_value(w.uczciwe), 1) AS uczciwe_tylko_przez_te_regule_pct,
       count(b.typ_naduzycia) AS zablokowane_naduzycia_z_regula
FROM k
JOIN blok b USING (id_zdarzenia)
JOIN blokujace bl USING (id_zdarzenia)
CROSS JOIN wszystkie w
GROUP BY k.kod
ORDER BY k.kod
```

#### Zapytanie 16_bilans (po wspólnym początku `zbior_sql`)

```sql
, blokujace AS (
    SELECT kd.id_zdarzenia, count(*) FILTER (WHERE g.akcja = 'blokada') AS reguly_blokujace
    FROM kody kd JOIN ryzyko_reguly g ON g.kod = kd.kod
    GROUP BY 1
),
trafienia AS (
    SELECT kd.kod, z.*, bl.reguly_blokujace, zam.status_zamowienia
    FROM kody kd
    JOIN zbior z USING (id_zdarzenia)
    JOIN blokujace bl USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON z.typ_zdarzenia = 'zamowienie' AND zam.id_zamowienia = z.id_zrodla
),
kolejka AS (
    SELECT round(100 * count(typ_naduzycia) / count(*), 3) AS precyzja_kolejki_pct
    FROM zbior WHERE decyzja_regul = 'kolejka'
),
agregaty AS (
    SELECT g.kod, g.akcja, g.wlasciciel,
           count(t.id_zdarzenia) AS trafienia,
           count(t.typ_naduzycia) AS trafione_naduzycia,
           coalesce(sum(t.kwota_straty_pln), 0) AS wartosc_naduzyc,
           count(t.id_zdarzenia) FILTER (WHERE t.typ_naduzycia IS NULL) AS bez_etykiety,
           count(t.typ_naduzycia) FILTER (WHERE t.reguly_blokujace = 1) AS naduzycia_tylko_ta_regula,
           coalesce(sum(t.kwota_straty_pln) FILTER (WHERE t.reguly_blokujace = 1), 0) AS wartosc_tylko_ta_regula,
           count(t.id_zdarzenia) FILTER (WHERE t.typ_naduzycia IS NULL AND t.reguly_blokujace = 1)
               AS bez_etykiety_tylko_ta_regula,
           coalesce(sum(t.kwota_straty_pln) FILTER (WHERE t.status_zamowienia = 'anulowane'), 0) AS wartosc_anulowanych
    FROM ryzyko_reguly g
    LEFT JOIN trafienia t ON t.kod = g.kod
    GROUP BY g.kod, g.akcja, g.wlasciciel
)
SELECT a.kod, a.akcja, a.wlasciciel, a.trafienia, a.trafione_naduzycia,
       round(a.wartosc_naduzyc, 2) AS wartosc_naduzyc_pln,
       round(100 * a.trafione_naduzycia / nullif(a.trafienia, 0), 3) AS precyzja_pct,
       q.precyzja_kolejki_pct,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety END AS uczciwe_blokady,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety * $k END AS koszt_uczciwych_blokad_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_naduzyc - a.bez_etykiety * $k, 2) END AS bilans_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_naduzyc / nullif(a.bez_etykiety, 0), 2) END AS k_na_zero_pln,
       CASE WHEN a.akcja = 'blokada' THEN a.naduzycia_tylko_ta_regula END AS naduzycia_tylko_ta_regula,
       CASE WHEN a.akcja = 'blokada' THEN a.bez_etykiety_tylko_ta_regula END AS uczciwe_tylko_ta_regula,
       CASE WHEN a.akcja = 'blokada'
            THEN round(a.wartosc_tylko_ta_regula - a.bez_etykiety_tylko_ta_regula * $k, 2) END AS bilans_marginalny_pln,
       CASE WHEN a.akcja = 'blokada' THEN round(a.wartosc_anulowanych, 2) END AS wartosc_naduzyc_anulowanych_pln,
       CASE WHEN a.akcja = 'blokada'
            THEN round(a.wartosc_anulowanych - a.bez_etykiety * $k, 2) END AS bilans_ostrozny_pln,
       CASE WHEN a.akcja = 'kolejka' THEN a.bez_etykiety END AS alerty_bez_etykiety,
       -- Ile uczciwych blokad musiałoby być nieoznaczonymi nadużyciami o średniej wartości nadużyć tej reguły,
       -- żeby bilans wyszedł na zero (każde takie zdarzenie dodaje swoją wartość i odejmuje się od kosztu K).
       CASE WHEN a.akcja = 'blokada' AND a.trafione_naduzycia > 0 AND a.wartosc_naduzyc < a.bez_etykiety * $k
            THEN ceil((a.bez_etykiety * $k - a.wartosc_naduzyc) / (a.wartosc_naduzyc / a.trafione_naduzycia + $k))
       END AS ukryte_naduzycia_na_zero
FROM agregaty a
CROSS JOIN kolejka q
ORDER BY a.kod
```

#### Zapytanie 17_kwartaly_bilans

```sql
WITH z AS (
    SELECT r.id_zdarzenia, strftime(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC'), '%Y') || '-Q' || quarter(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')) AS kwartal,
           r.reguly_trafione, e.typ_naduzycia, e.kwota_straty_pln
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    WHERE r.decyzja_regul = 'blokada'
      AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2025-01-01' AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01'
),
k AS (
    SELECT kwartal, unnest(string_split(reguly_trafione, ';')) AS kod, typ_naduzycia, kwota_straty_pln FROM z
)
SELECT k.kod, k.kwartal,
       count(*) AS trafienia,
       count(k.typ_naduzycia) AS trafione_naduzycia,
       round(coalesce(sum(k.kwota_straty_pln), 0), 2) AS wartosc_naduzyc_pln,
       count(*) FILTER (WHERE k.typ_naduzycia IS NULL) AS uczciwe_blokady,
       round(coalesce(sum(k.kwota_straty_pln), 0) - count(*) FILTER (WHERE k.typ_naduzycia IS NULL) * $k, 2)
           AS bilans_pln
FROM k
JOIN ryzyko_reguly g ON g.kod = k.kod
WHERE g.akcja = 'blokada'
GROUP BY ALL
ORDER BY ALL
```

#### Zapytanie do losowań B3 (po wspólnym początku `zbior_sql`, `bootstrap_bilansu`)

```sql
SELECT kd.kod, coalesce(z.kwota_straty_pln, 0) AS wartosc, z.typ_naduzycia IS NULL AS uczciwa
FROM kody kd
JOIN zbior z USING (id_zdarzenia)
JOIN ryzyko_reguly g ON g.kod = kd.kod
WHERE g.akcja = 'blokada'
ORDER BY kd.kod, z.id_zdarzenia
```

#### Zapytanie 19_scenariusz (akcje po zmianie wstawione z tabeli 18, `zapytanie_scenariusza`)

```sql
WITH zd AS (
    SELECT r.id_zdarzenia, r.reguly_trafione, r.decyzja_regul, e.typ_naduzycia, e.kwota_straty_pln,
           zam.status_zamowienia
    FROM ryzyko_zdarzenia r
    LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
    LEFT JOIN esklep_zamowienia zam ON r.typ_zdarzenia = 'zamowienie' AND zam.id_zamowienia = r.id_zrodla
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01 00:00:00' AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01 00:00:00'
),
nowe_akcje(kod, akcja) AS (VALUES ('R01', 'kolejka'), ('R02', 'kolejka'), ('R03', 'wylaczona'), ('R04', 'kolejka'), ('R05', 'kolejka'), ('R06', 'kolejka'), ('R07', 'kolejka'), ('R08', 'kolejka'), ('R09', 'kolejka'), ('R10', 'kolejka'), ('R11', 'kolejka'), ('R12', 'kolejka'), ('R13', 'kolejka'), ('R14', 'blokada')),
k AS (
    SELECT id_zdarzenia, unnest(string_split(reguly_trafione, ';')) AS kod FROM zd WHERE reguly_trafione IS NOT NULL
),
po AS (
    SELECT k.id_zdarzenia,
           CASE WHEN bool_or(n.akcja = 'blokada') THEN 'blokada'
                WHEN bool_or(n.akcja = 'kolejka') THEN 'kolejka'
                ELSE 'przepusc'
           END AS decyzja_po
    FROM k JOIN nowe_akcje n USING (kod)
    GROUP BY 1
),
s AS (
    SELECT zd.*, coalesce(po.decyzja_po, 'przepusc') AS decyzja_po FROM zd LEFT JOIN po USING (id_zdarzenia)
)
SELECT decyzja_regul AS decyzja_obecnie,
       decyzja_po AS decyzja_po_zmianie,
       count(*) AS zdarzenia,
       count(typ_naduzycia) AS z_etykieta,
       round(coalesce(sum(kwota_straty_pln), 0), 2) AS wartosc_naduzyc_pln,
       count(*) FILTER (WHERE typ_naduzycia IS NULL) AS bez_etykiety,
       count(*) FILTER (WHERE typ_naduzycia IS NULL AND status_zamowienia = 'anulowane') AS bez_etykiety_anulowane
FROM s
GROUP BY ALL
ORDER BY ALL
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

- **P3. Czy R14 (czarna lista) opłaca się jako blokada?** W 2025-Q1 i 2025-Q2 bilans był dodatni, od 2025-Q3
  ujemny (tabela 17). Ponowna ocena tym samym kodem, gdy od końca Q2 2026 minie co najmniej 164 dni (najdłuższe
  opóźnienie etykiety, tabela 10).
- **P4. Ile uczciwych blokad to w rzeczywistości nadużycia, którym blokada zapobiegła?** Zablokowane zdarzenie, które
  się nie odbyło, może nie dostać etykiety. Reguły blokujące wychodzą na zero dopiero przy K od 60,84 zł do 132,95 zł
  (tabela 16). Przy K = 506 zł bilans zmieniłby znak, gdyby wśród uczciwych blokad było co najmniej 17 nieoznaczonych
  nadużyć R01 (wobec 4 oznaczonych), 21 nadużyć R03 (wobec 3), 17 nadużyć R05 (wobec 5) i 5 nadużyć R14 (wobec 2).
  Sprawdzian: próbka uczciwych blokad do ręcznej oceny przez analityków.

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
- **W4.** Wartości do `ryzyko_bc/zalozenia.yaml`: koszt przeoczonego nadużycia ponad jego kwotę i koszt jednego
  przeglądu (minuty pracy analityka i ich stawka). Koszt uczciwej blokady K już jest (W5). Bez kosztu przeglądu nie da
  się ocenić reguł kolejkowych ani policzyć, ile kosztuje 309 dodatkowych przeglądów po zmianie R01 i R05 (zmiana
  opłaca się, dopóki przegląd kosztuje mniej niż 509,09 zł, tabela 19c).
- **W5 (do Joanny Pietrzak).** Z czego składa się K = 506 zł i czy dotyczy także uczciwej blokady, po której zamówienie
  i tak zrealizowano (125 z 550 uczciwych blokad w Q1 2026, tabela 11b)? Czy K zależy od wartości zamówienia, skoro
  uczciwie zablokowane zamówienia są warte średnio 2 299,91 zł?
- **W6 (do Roberta Malinowskiego i dostawcy bramki płatności).** Czy zgadzają się na zmianę akcji R01 i R05
  z `blokada` na `kolejka` i wyłączenie R03 (tabela 18)? R05 należy do dostawcy bramki. Reguły nie zmieniały się od
  2022-03-14, a zmiany zatwierdza kierownik zespołu ryzyka e-commerce (dokument RULES-22).
