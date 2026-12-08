# C2: Kiedy przychodzą etykiety nadużyć i jaka jest szacowana stopa nadużyć od 2026-01

Data raportu: 2026-12-08 · Wersja: v1 (analiza etykiet; nie ocenia wersji modelu, reguł ani progu, więc nie ma wiersza
w `evals/porownanie.md`) · Stan danych: eksport z 2026-09-30

## Wnioski

Etykieta nadużycia przychodzi z opóźnieniem, które zależy od jej źródła: połowa etykiet BLIK przychodzi po 6 dniach,
zwrotów po 12, operacji punktowych po 32, chargebacków kartowych po 59, a raportów ratalnych po 74 dniach. W zdarzeniach
obserwowanych ponad rok żadna etykieta nie przyszła później niż po 183 dniach (tabele 2 i 3, sprawdzian S3 nie obalił).
Spadek na wykresie z v1 to etykiety, które jeszcze nie doszły, a nie mniej nadużyć: do eksportu doszło szacunkowo
92,2% etykiet z lipca, 72,3% z sierpnia i 27,8% z września 2026. Po korekcie stopa we wszystkich miesiącach
2026-01 – 2026-09 wynosi od 0,166% do 0,183% (tabela 4), czyli tyle, ile wcześniej przez 30 miesięcy
(0,176-0,181% według `docs/c2_dane.md`, tabela 14a). Korekta przeszła sprawdzian wstecz. Na trzech wcześniejszych dniach
odcięcia widać było ten sam pozorny spadek (ostatni miesiąc miał 29,1-40,8% średniej) i znikał, gdy etykiety doszły.
Szacunek trzech ostatnich miesięcy różnił się od dzisiejszej wiedzy o 0,1-11,1%, a same etykiety o 26,3-40,9%
(S1 i S2 nie obaliły). Spadku nie widać też w źródłach niezależnych od opóźnienia: odsetek odrzuceń analityków
w lipcu-wrześniu to 104,4-124,2% średniej z pierwszego półrocza, a BLIK i zwroty, których etykiety w lipcu i sierpniu
są już kompletne, mają 94,0-102,0% średniej (S5 nie obalił). Dla Glazurexu znaczy to trzy rzeczy. Ostatnich czterech
miesięcy przed dowolnym dniem nie wolno czytać jako trendu ani używać jako zbioru oceny bez tej korekty. Zbiór oceny
Q1 2026 z `evals/porownanie.md` ma 100% etykiet, więc dotychczasowe porównania wersji pozostają ważne. Szacunek za
wrzesień 2026 w 51,2 z 86,2 nadużyć opiera się na założeniu, więc mówi tylko „nie widać spadku”; pełną liczbę za
wrzesień poznamy dopiero w danych z 2027-04-01.

## Tabele

**Dlaczego wykres z v1 pokazuje spadek.** Wykres `docs/img/c2_stopa_naduzyc.svg` z raportu v1 (`docs/c2_dane.md`,
tabela 14a) dzieli liczbę zdarzeń z etykietą przez liczbę wszystkich zdarzeń miesiąca. Liczy przy tym tylko etykiety,
które dotarły do 30 września 2026. Etykieta nie powstaje w chwili oszustwa, tylko później, gdy przyjdzie wiadomość
z zewnątrz: bank zgłosi chargeback, partner ratalny przyśle raport, audyt Club skończy kontrolę, magazyn zwrotów
rozpakuje paczkę albo klient zgłosi oszustwo BLIK. Połowa chargebacków przychodzi po 59 dniach, a połowa raportów
ratalnych po 74 dniach (tabela 2). Oszust, który zapłacił kartą 15 września, w dniu eksportu nie ma jeszcze etykiety,
bo chargeback przyjdzie dopiero za kilka tygodni, więc na wykresie jego zamówienie liczy się jako uczciwe. Im bliżej
eksportu, tym krócej czekaliśmy na etykiety i tym niższa wychodzi stopa. To tak, jakby liczyć reklamacje towaru
sprzedanego wczoraj i cieszyć się, że jest ich mniej niż w zeszłym roku. Wykres z v1 jest policzony dobrze, ale nie
pokazuje trendu.

Dlatego każdy panel wykresu z v1 zaczyna spadać w innym miesiącu. Zwroty (etykieta najpóźniej po 20 dniach w kohortach
bazowych) spadają tylko we wrześniu. Operacje punktowe (połowa etykiet po 32 dniach) spadają w sierpniu i wrześniu.
Zamówienia spadają już od lipca, bo etykiety kart i rat przychodzą najpóźniej po 108 i 159 dniach. W lipcu brakuje
głównie etykiet rat i kart, a we wrześniu wszystkich typów (tabele 5 i 6). Ten sam „spadek” widać było na każdym
wcześniejszym dniu, z którego patrzymy wstecz. Na 2025-09-30, 2025-12-31 i 2026-03-31 ostatni miesiąc miał
29,1-40,8% średniej z sześciu poprzednich, a dziś ma 29,4% (tabela 7). Gdy etykiety doszły, spadek zniknął (tabela 8b,
lewy panel wykresu 2).

**Jak liczę.**

- **Opóźnienie etykiety**: `data_etykiety` minus lokalny dzień zdarzenia, w dniach. Czas lokalny to
  `timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')`, tak samo jak w `docs/c2_dane.md`.
- **Kohorty bazowe**: zdarzenia z 2025-04-01 – 2026-03-31. Każde z nich miało do eksportu co najmniej 183 dni,
  a po 183 dniach etykiety już nie przychodzą (S3), więc ich etykiety uznaję za kompletne. Z nich liczę krzywe.
  Rozkład wszystkich etykiet (lewa część tabeli 2) miesza zdarzenia stare z niedawnymi, z których zdążyły dojść tylko
  szybkie etykiety, dlatego punktem odniesienia jest prawa część tabeli.
- **Krzywa dojrzałości** typu: odsetek etykiet kohort bazowych, które przyszły w ciągu d dni od zdarzenia (tabela 3,
  wykres 1).
- **Kompletność miesiąca**: jaka część nadużyć miesiąca powinna już mieć etykietę. To średnia z krzywej dla liczby dni
  od zdarzenia do eksportu, ważona liczbą zdarzeń danego typu w każdym dniu. Zdarzenia typu to dla `blik`, `karta`
  i `raty` zamówienia z tą metodą płatności, dla `zwrot` zwroty e-sklepu, a dla `punkty` operacje punktowe (S0
  potwierdza, że każda etykieta należy do swojej grupy).
- **Szacowana liczba nadużyć** typu w miesiącu. Próg wyboru metody zapisałem przed obliczeniami:
  - kompletność co najmniej 50%: etykiety obserwowane / kompletność („z etykiet miesiąca”; w ubezpieczeniach ta metoda
    nazywa się chain-ladder);
  - kompletność poniżej 50%: etykiety obserwowane + (1 − kompletność) × stopa typu z 2026-01-01 – 2026-03-31
    × zdarzenia typu („z założenia”, metoda Bornhuettera-Fergusona). Etykiety tego miesiąca mówią za mało, więc
    brakującą część biorę ze stopy z ostatnich 90 dni kohort bazowych. W tabeli 4 jest ona pokazana osobno (kolumna
    „w tym z założenia”), a na wykresie 2 oznaczona pustym kółkiem. Z tej części nie da się wnioskować, czy nadużyć
    było mniej, czy więcej.
- **Szacowana stopa**: suma szacunków pięciu typów podzielona przez wszystkie zdarzenia miesiąca. Mianownik jest ten sam
  co w tabeli 14a `docs/c2_dane.md`.
- **Przedział 90%**: 2 000 losowań (ziarno 0), które biorą pod uwagę niepewność krzywej (losowanie etykiet bazowych
  ze zwracaniem) i to, ile etykiet jeszcze dojdzie. Przedział dotyczy liczby nadużyć, które naprawdę zdarzyły się
  w danym miesiącu. Gdy wszystkie etykiety już doszły, przedział zwęża się do jednej liczby.
- **„Prawdziwa” stopa** to tutaj stopa, którą pokażą etykiety, gdy wszystkie dojdą. Nie obejmuje nadużyć, których
  nikt nigdy nie oznaczy, np. zatrzymanych blokadą albo niezgłoszonych. Etykiety są niepełne i wybiórcze (CLAUDE.md,
  „Pułapki w danych”), a tej części dane nie pozwalają policzyć.
- **Sprawdzian wstecz** (S2): udaję, że jest 2025-09-30, 2025-12-31 albo 2026-03-31. Krzywe, stopę „z założenia”
  i etykiety biorę wtedy tylko z tego, co było wiadomo tego dnia, i szacuję 9 miesięcy kończących się tym dniem.
  Wynik porównuję z etykietami tych samych zdarzeń znanymi dziś. Wszystkie te miesiące mają dziś co najmniej 183 dni
  do eksportu, więc dzisiejsza liczba jest kompletna.

### Tabela 1. Sprawdziany

Hipotezy i progi zapisałem w opisie modułu `c2_dojrzalosc.py` przed jego uruchomieniem. S1 to sprawdzian zaproponowany
w `docs/c2_dane.md` (pytanie P1) przed tą analizą. Przy ustalaniu progów S3 i S5b znałem już tabele 4, 14a i 15
z `docs/c2_dane.md` (najdłuższe opóźnienia i miesięczne liczby etykiet), więc te dwa progi są słabsze niż ustalone
przed spojrzeniem na dane. Werdykty liczy funkcja `sprawdziany` (klucz `sprawdziany` w `wyniki_c2_dojrzalosc.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S0 | Każda etykieta należy do zdarzenia ze swojej grupy (blik, karta, raty: zamówienie z tą metodą; zwrot: zwrot; punkty: operacja punktowa), więc kompletność można ważyć zdarzeniami tej grupy | typ etykiety wobec grupy zdarzenia (zapytanie `etykiety`) | choć jedna etykieta spoza grupy | 0 etykiet spoza grupy | nie obalił |
| S1 | Spadek obserwowanej stopy na końcu okresu to skutek opóźnienia etykiet (P1 z `docs/c2_dane.md`) | stan etykiet na 2025-12-31: stopa 2025-12 wobec średniej z 2025-06 – 2025-11, obie liczone na ten dzień (tabela 7) | stopa 2025-12 co najmniej 90% średniej (brak spadku) | 0,058% wobec 0,168%, czyli 34,5% średniej; na pozostałych odcięciach 29,1-40,8% | nie obalił |
| S2a | Korekta odtwarza liczbę nadużyć, którą znamy dziś | sprawdzian wstecz na 2025-09-30, 2025-12-31 i 2026-03-31, suma 3 ostatnich miesięcy (tabela 8) | w którymkolwiek odcięciu błąd szacunku ponad 20% | błąd 0,1%, 11,1% i 2,8% | nie obalił |
| S2b | Przedział 90% obejmuje dzisiejszą liczbę | 27 miesięcy: 9 miesięcy × 3 odcięcia (tabela 8b) | dzisiejsza liczba poza przedziałem w więcej niż 6 z 27 | 1 z 27 poza przedziałem (2025-05 na 2025-09-30: przedział 86-88, dziś 89) | nie obalił |
| S2c | Korekta jest lepsza niż linia bazowa „bez korekty” (same etykiety obserwowane) | błąd 3 ostatnich miesięcy w każdym odcięciu (tabela 8) | w którymkolwiek odcięciu błąd szacunku nie mniejszy niż błąd samych etykiet | 0,1% wobec 30,6%; 11,1% wobec 26,3%; 2,8% wobec 40,9% | nie obalił |
| S3 | Po 183 dniach etykiety już nie przychodzą | etykiety zdarzeń z dni do 2025-09-30, które miały do eksportu co najmniej 365 dni (tabela 9) | w którymkolwiek typie co najmniej 1% etykiet po ponad 183 dniach | 0 z 1 348 etykiet; najdłużej 164 dni (raty) | nie obalił |
| S4 | Krzywa dojrzałości nie zmienia się w czasie | opóźnienia kohort 2024-04 – 2025-03 wobec 2025-04 – 2026-03, test Kołmogorowa-Smirnowa (tabela 10) | p < 0,01 w danym typie | blik p = 0,179; karta 0,155; raty 0,885; zwrot 0,125; punkty bez etykiet przed 2025-05 | nie obalił (blik, karta, raty, zwrot); punkty: niesprawdzony |
| S5a | W lipcu-wrześniu 2026 nadużyć nie było naprawdę mniej: analitycy odrzucają tak samo dużą część przeglądów | odsetek odrzuconych wśród przejrzanych (decyzja w 24 h, bez opóźnienia etykiet; tabela 11) | w 2026-07, 2026-08 albo 2026-09 mniej niż 70% średniej z 2026-01 – 2026-06 | 104,4%, 124,2% i 120,9% średniej (2,79%) | nie obalił |
| S5b | Jak S5a, na typach z kompletnymi etykietami: BLIK (najdłużej 30 dni) i zwrot (najdłużej 21 dni) w lipcu i sierpniu | stopa typu wobec jego średniej z 2026-01 – 2026-06 (tabela 12) | któraś stopa poniżej 70% średniej | najniżej 94,0% (zwrot, 2026-08) | nie obalił |

### Tabela 2. Opóźnienie etykiety według typu nadużycia (dni od zdarzenia do etykiety)

„Wszystkie etykiety” to 2 238 etykiet, które dotarły do eksportu (te same liczby co tabela 4 w `docs/c2_dane.md`).
„Kohorty bazowe” to etykiety zdarzeń z 2025-04-01 – 2026-03-31, z których każde miało co najmniej 183 dni na
etykietę. Mediany zgadzają się z liczbami z polecenia (chargeback po ok. 57 dniach, raport ratalny po ok. 76):
56 i 76 dni dla wszystkich etykiet, 59 i 74 dla kohort bazowych. Źródło etykiety: `docs/c2_dane.md`, tabela 4.

| Typ | Źródło etykiety | Wszystkie: etykiety | mediana | 90. percentyl | najwięcej | Bazowe: etykiety | najmniej | mediana | 90. percentyl | najwięcej | średnio |
|---|---|---|---|---|---|---|---|---|---|---|---|
| blik | zgłoszenie klienta | 502 | 7 | 19 | 30 | 224 | 1 | 6 | 18 | 29 | 8,4 |
| karta | chargeback | 326 | 56 | 91 | 115 | 112 | 17 | 59 | 94 | 108 | 60,9 |
| punkty | audyt Club | 386 | 33 | 54 | 75 | 211 | 13 | 32 | 52 | 72 | 34,6 |
| raty | raport partnera ratalnego | 267 | 76 | 120 | 164 | 121 | 32 | 74 | 120 | 159 | 80,7 |
| zwrot | magazyn zwrotów | 757 | 13 | 19 | 21 | 269 | 5 | 12 | 19 | 20 | 12,5 |
| razem | 5 źródeł | 2 238 | 18 | 75 | 164 | 937 | 1 | 19 | 76 | 159 | 31,1 |

### Tabela 3. Krzywa dojrzałości: % etykiet, które przyszły w ciągu d dni

Kohorty bazowe (zdarzenia 2025-04-01 – 2026-03-31). Przykład czytania: zdarzenie sprzed 30 dni ma już 43,1% swoich
etykiet punktowych, 8,9% kartowych i 0% ratalnych.

| Typ | Etykiety | 7 dni | 14 dni | 21 dni | 30 dni | 45 dni | 60 dni | 90 dni | 120 dni | 150 dni | 183 dni |
|---|---|---|---|---|---|---|---|---|---|---|---|
| blik | 224 | 58,0 | 81,7 | 94,2 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |
| karta | 112 | 0 | 0 | 0,9 | 8,9 | 36,6 | 50,9 | 86,6 | 100 | 100 | 100 |
| punkty | 211 | 0 | 0,9 | 15,2 | 43,1 | 82,0 | 96,2 | 100 | 100 | 100 | 100 |
| raty | 121 | 0 | 0 | 0 | 0 | 8,3 | 26,4 | 67,8 | 90,1 | 98,3 | 100 |
| zwrot | 269 | 13,4 | 65,1 | 100 | 100 | 100 | 100 | 100 | 100 | 100 | 100 |

**Wykres 1.** Krzywe dojrzałości (`docs/img/c2_krzywe_dojrzalosci.svg`, rysuje go `c2_dojrzalosc.py` z tych samych
krzywych co tabela 3). Kreska pozioma to połowa etykiet, pionowa to 30 dni.

![Krzywe dojrzałości pięciu typów nadużyć: BLIK i zwroty dochodzą do 100% w ciągu 30 dni, punkty w ok. 3 miesiące, karta w 4, raty w 5-6 miesięcy](img/c2_krzywe_dojrzalosci.svg)

### Tabela 4. Stopa nadużyć obserwowana i szacowana, 2026-01 – 2026-09

„Etykiety do eksportu” to etykiety, które dotarły do 2026-09-30, a „stopa obserwowana” to ta sama liczba co na wykresie
z v1. „W tym z założenia” to część szacunku pochodząca ze stopy typu z 2026-01 – 2026-03, a nie z etykiet miesiąca.
„Doszło” to etykiety do eksportu podzielone przez szacunek.

| Miesiąc | Zdarzenia | Etykiety do eksportu | Stopa obserwowana % | Szacowane nadużycia | Przedział 90% | W tym z założenia | Doszło % | Stopa szacowana % | Przedział 90% (%) |
|---|---|---|---|---|---|---|---|---|---|
| 2026-01 | 33 519 | 59 | 0,176 | 59,0 | 59-59 | 0 | 100 | 0,176 | 0,176-0,176 |
| 2026-02 | 40 314 | 71 | 0,176 | 71,0 | 71-71 | 0 | 100 | 0,176 | 0,176-0,176 |
| 2026-03 | 53 348 | 95 | 0,178 | 95,0 | 95-95 | 0 | 100 | 0,178 | 0,178-0,178 |
| 2026-04 | 53 354 | 96 | 0,180 | 96,0 | 96-96 | 0 | 100 | 0,180 | 0,180-0,180 |
| 2026-05 | 55 495 | 100 | 0,180 | 100,6 | 100-102 | 0 | 99,4 | 0,181 | 0,180-0,184 |
| 2026-06 | 53 504 | 95 | 0,178 | 97,8 | 95-102 | 0 | 97,2 | 0,183 | 0,178-0,191 |
| 2026-07 | 46 421 | 71 | 0,153 | 77,0 | 73-84 | 0 | 92,2 | 0,166 | 0,157-0,181 |
| 2026-08 | 46 048 | 60 | 0,130 | 83,0 | 74-93 | 15,8 | 72,3 | 0,180 | 0,161-0,202 |
| 2026-09 | 49 091 | 24 | 0,049 | 86,2 | 73-103 | 51,2 | 27,8 | 0,176 | 0,149-0,210 |

**Wykres 2.** Stopa obserwowana i szacowana (`docs/img/c2_stopa_szacowana.svg`). Lewy panel to sprawdzian wstecz:
tak wyglądał ten sam rachunek na 2026-03-31 (tabela 8b), z linią tego, co wiemy dziś. Na 2026-03-31 obserwowana stopa
marca spadła do 0,049%, szacunek wynosił 0,149% (przedział 0,126-0,182%), a dziś wiemy, że było 0,178%. Szacunek
pojedynczego miesiąca może więc chybić (79,7 wobec 95 nadużyć), ale przedział objął prawdę, a spadku nie pokazał. Prawy
panel to dziś (tabela 4). Puste kółko oznacza, że ponad 10% szacunku pochodzi z założenia.

![Stopa nadużyć: obserwowana spada w ostatnich miesiącach przed dniem odcięcia, szacowana i znana dziś pozostają płaskie, ok. 0,18%](img/c2_stopa_szacowana.svg)

### Tabela 5. Szacunek według typu nadużycia

W komórce: etykiety do eksportu → szacowane nadużycia (kompletność miesiąca). Gwiazdka oznacza kompletność poniżej 50%,
czyli szacunek „z założenia”. Wrzesień ma 0% etykiet ratalnych i 1% kartowych: o nadużyciach tych typów z września dane
jeszcze nic nie mówią.

| Miesiąc | blik | karta | punkty | raty | zwrot |
|---|---|---|---|---|---|
| 2026-01 | 10 → 10,0 (100%) | 8 → 8,0 (100%) | 24 → 24,0 (100%) | 7 → 7,0 (100%) | 10 → 10,0 (100%) |
| 2026-02 | 13 → 13,0 (100%) | 9 → 9,0 (100%) | 28 → 28,0 (100%) | 8 → 8,0 (100%) | 13 → 13,0 (100%) |
| 2026-03 | 17 → 17,0 (100%) | 13 → 13,0 (100%) | 38 → 38,0 (100%) | 10 → 10,0 (100%) | 17 → 17,0 (100%) |
| 2026-04 | 17 → 17,0 (100%) | 13 → 13,0 (100%) | 38 → 38,0 (100%) | 11 → 11,0 (100%) | 17 → 17,0 (100%) |
| 2026-05 | 18 → 18,0 (100%) | 13 → 13,0 (100%) | 40 → 40,0 (100%) | 11 → 11,6 (95%) | 18 → 18,0 (100%) |
| 2026-06 | 17 → 17,0 (100%) | 13 → 13,4 (97%) | 38 → 38,0 (100%) | 10 → 12,4 (81%) | 17 → 17,0 (100%) |
| 2026-07 | 15 → 15,0 (100%) | 4 → 5,8 (69%) | 33 → 33,3 (99%) | 4 → 7,9 (50%) | 15 → 15,0 (100%) |
| 2026-08 | 15 → 15,0 (100%) | 4 → 11,3* (33%) | 24 → 31,1 (77%) | 2 → 10,5* (10%) | 15 → 15,0 (100%) |
| 2026-09 | 13 → 18,0 (72%) | 1 → 12,5* (1%) | 2 → 32,9* (9%) | 0 → 8,8* (0%) | 8 → 14,0 (57%) |

### Tabela 6. Brakujące etykiety: szacunek minus etykiety do eksportu

To jest różnica między linią szacowaną a obserwowaną z wykresu 2 w liczbach nadużyć. W sierpniu 15,8, a we wrześniu
51,2 z tych brakujących pochodzi z założenia (tabela 4).

| Miesiąc | blik | karta | punkty | raty | zwrot | razem |
|---|---|---|---|---|---|---|
| 2026-01 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-02 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-03 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-04 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2026-05 | 0 | 0 | 0 | 0,6 | 0 | 0,6 |
| 2026-06 | 0 | 0,4 | 0 | 2,4 | 0 | 2,8 |
| 2026-07 | 0 | 1,8 | 0,3 | 3,9 | 0 | 6,0 |
| 2026-08 | 0 | 7,3 | 7,1 | 8,5 | 0 | 22,9 |
| 2026-09 | 5,0 | 11,5 | 30,9 | 8,8 | 6,0 | 62,2 |

### Tabela 7. Pozorny spadek na każdym dniu odcięcia (sprawdzian S1)

Obserwowana stopa wszystkich zdarzeń z etykietami znanymi w dniu odcięcia. Rozstrzyga wiersz 2025-12-31 (próg z P1),
pozostałe są dla porównania.

| Dzień odcięcia | Ostatni miesiąc | Jego stopa % | Sześć poprzednich miesięcy | Ich średnia % | Ostatni wobec średniej % |
|---|---|---|---|---|---|
| 2025-09-30 | 2025-09 | 0,068 | 2025-03 – 2025-08 | 0,166 | 40,8 |
| 2025-12-31 | 2025-12 | 0,058 | 2025-06 – 2025-11 | 0,168 | 34,5 |
| 2026-03-31 | 2026-03 | 0,049 | 2025-09 – 2026-02 | 0,167 | 29,1 |
| 2026-09-30 (eksport) | 2026-09 | 0,049 | 2026-03 – 2026-08 | 0,167 | 29,4 |

### Tabela 8. Sprawdzian wstecz: 3 ostatnie miesiące przed odcięciem (sprawdziany S2a i S2c)

„Dziś” to etykiety tych samych zdarzeń znane w dniu eksportu. Na 2025-09-30 i 2025-12-31 typ `punkty` nie ma krzywej
(mniej niż 30 etykiet w kohortach bazowych, bo etykiety punktowe zaczynają się w 2025-05), więc jest pominięty
w obu kolumnach. „Sama stopa z założenia” to druga linia bazowa: szacunek bez etykiet miesiąca, tylko ze stopy typu
z ostatnich 90 dni kohort bazowych.

| Dzień odcięcia | Typy | Miesiące | Dziś | Etykiety znane w dniu odcięcia | Szacunek | Sama stopa z założenia | Błąd etykiet % | Błąd szacunku % | Błąd samej stopy z założenia % | Miesiące (z 9) z dzisiejszą liczbą w przedziale 90% |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09-30 | blik, karta, raty, zwrot | 2025-07 – 2025-09 | 196 | 136 | 195,9 | 197,9 | 30,6 | 0,1 | 1,0 | 8 |
| 2025-12-31 | blik, karta, raty, zwrot | 2025-10 – 2025-12 | 152 | 112 | 168,9 | 213,0 | 26,3 | 11,1 | 40,1 | 9 |
| 2026-03-31 | blik, karta, punkty, raty, zwrot | 2026-01 – 2026-03 | 225 | 133 | 218,6 | 232,9 | 40,9 | 2,8 | 3,5 | 9 |

### Tabela 8b. Sprawdzian wstecz: każdy miesiąc (sprawdzian S2b)

„Etykiety znane” liczą tylko typy z krzywą (bez `punkty` na 2025-09-30 i 2025-12-31). Stopy liczą typy z krzywą,
a mianownikiem są wszystkie zdarzenia miesiąca. Lewy panel wykresu 2 to wiersze z 2026-03-31.

| Dzień odcięcia | Miesiąc | Zdarzenia | Etykiety znane w dniu odcięcia | Szacunek | Przedział 90% | W tym z założenia | Dziś | W przedziale | Stopa szacowana % | Stopa dziś % |
|---|---|---|---|---|---|---|---|---|---|---|
| 2025-09-30 | 2025-01 | 26 173 | 47 | 47,0 | 47-47 | 0 | 47 | tak | 0,180 | 0,180 |
| 2025-09-30 | 2025-02 | 31 008 | 56 | 56,0 | 56-56 | 0 | 56 | tak | 0,181 | 0,181 |
| 2025-09-30 | 2025-03 | 41 138 | 74 | 74,0 | 74-74 | 0 | 74 | tak | 0,180 | 0,180 |
| 2025-09-30 | 2025-04 | 40 087 | 72 | 72,0 | 72-72 | 0 | 72 | tak | 0,180 | 0,180 |
| 2025-09-30 | 2025-05 | 51 793 | 86 | 86,5 | 86-88 | 0 | 89 | nie | 0,167 | 0,172 |
| 2025-09-30 | 2025-06 | 50 016 | 77 | 79,1 | 77-83 | 0 | 82 | tak | 0,158 | 0,164 |
| 2025-09-30 | 2025-07 | 43 240 | 58 | 65,5 | 61-71 | 6,3 | 68 | tak | 0,152 | 0,157 |
| 2025-09-30 | 2025-08 | 43 611 | 48 | 61,8 | 56-70 | 13,8 | 64 | tak | 0,142 | 0,147 |
| 2025-09-30 | 2025-09 | 45 845 | 30 | 68,6 | 57-84 | 18,2 | 64 | tak | 0,150 | 0,140 |
| 2025-12-31 | 2025-04 | 40 087 | 72 | 72,0 | 72-72 | 0 | 72 | tak | 0,180 | 0,180 |
| 2025-12-31 | 2025-05 | 51 793 | 89 | 89,0 | 89-89 | 0 | 89 | tak | 0,172 | 0,172 |
| 2025-12-31 | 2025-06 | 50 016 | 82 | 82,0 | 82-82 | 0 | 82 | tak | 0,164 | 0,164 |
| 2025-12-31 | 2025-07 | 43 240 | 68 | 68,0 | 68-68 | 0 | 68 | tak | 0,157 | 0,157 |
| 2025-12-31 | 2025-08 | 43 611 | 63 | 63,5 | 63-65 | 0 | 64 | tak | 0,146 | 0,147 |
| 2025-12-31 | 2025-09 | 45 845 | 60 | 62,2 | 60-66 | 0 | 64 | tak | 0,136 | 0,140 |
| 2025-12-31 | 2025-10 | 47 396 | 54 | 64,4 | 59-71 | 9,3 | 62 | tak | 0,136 | 0,131 |
| 2025-12-31 | 2025-11 | 41 805 | 40 | 59,6 | 52-69 | 19,6 | 52 | tak | 0,142 | 0,124 |
| 2025-12-31 | 2025-12 | 32 670 | 18 | 44,9 | 36-57 | 17,7 | 38 | tak | 0,137 | 0,116 |
| 2026-03-31 | 2025-07 | 43 240 | 78 | 78,0 | 78-78 | 0 | 78 | tak | 0,180 | 0,180 |
| 2026-03-31 | 2025-08 | 43 611 | 78 | 78,0 | 78-78 | 0 | 78 | tak | 0,179 | 0,179 |
| 2026-03-31 | 2025-09 | 45 845 | 82 | 82,0 | 82-82 | 0 | 82 | tak | 0,179 | 0,179 |
| 2026-03-31 | 2025-10 | 47 396 | 85 | 85,0 | 85-85 | 0 | 85 | tak | 0,179 | 0,179 |
| 2026-03-31 | 2025-11 | 41 805 | 75 | 75,6 | 75-77 | 0 | 75 | tak | 0,181 | 0,179 |
| 2026-03-31 | 2025-12 | 32 670 | 57 | 58,4 | 57-61 | 0 | 59 | tak | 0,179 | 0,181 |
| 2026-03-31 | 2026-01 | 33 519 | 54 | 61,2 | 57-67 | 4,4 | 59 | tak | 0,182 | 0,176 |
| 2026-03-31 | 2026-02 | 40 314 | 53 | 77,7 | 69-90 | 15,2 | 71 | tak | 0,193 | 0,176 |
| 2026-03-31 | 2026-03 | 53 348 | 26 | 79,7 | 67-97 | 38,8 | 95 | tak | 0,149 | 0,178 |

### Tabela 9. Czy etykiety przychodzą po 183 dniach (sprawdzian S3)

Etykiety zdarzeń z dni do 2025-09-30, czyli takich, które miały do eksportu co najmniej 365 dni. Etykiety `punkty`
dotyczą tylko zdarzeń z 2025-05 – 2025-09, bo wcześniej ich nie ma (P4 w `docs/c2_dane.md`).

| Typ | Etykiety | Po ponad 183 dniach | Po ponad 183 dniach % | Najdłużej (dni) |
|---|---|---|---|---|
| blik | 321 | 0 | 0 | 30 |
| karta | 221 | 0 | 0 | 115 |
| punkty | 54 | 0 | 0 | 72 |
| raty | 177 | 0 | 0 | 164 |
| zwrot | 575 | 0 | 0 | 21 |

### Tabela 10. Czy krzywa zmienia się w czasie (sprawdzian S4)

Opóźnienia do 183 dni. Test Kołmogorowa-Smirnowa dla dwóch prób (`scipy.stats.ks_2samp`).

| Typ | Etykiety 2024-04 – 2025-03 | Mediana (dni) | Etykiety 2025-04 – 2026-03 | Mediana (dni) | Statystyka KS | p | Werdykt |
|---|---|---|---|---|---|---|---|
| blik | 183 | 7 | 224 | 6 | 0,107 | 0,179 | nie obalił |
| karta | 108 | 55 | 112 | 59 | 0,148 | 0,155 | nie obalił |
| punkty | 0 | – | 211 | 32 | – | – | niesprawdzony |
| raty | 98 | 79 | 121 | 74 | 0,076 | 0,885 | nie obalił |
| zwrot | 308 | 13 | 269 | 12 | 0,097 | 0,125 | nie obalił |

### Tabela 11. Decyzje analityków w miesiącach 2026 (sprawdzian S5a)

Decyzja analityka zapada w ciągu 24 h od zdarzenia (alerty nieprzejrzane w 24 h przechodzą automatycznie), więc nie
czeka na etykietę. Dane nie mają czasu przeglądu (D14 w `docs/c2_dane.md`), dlatego wrzesień może nie mieć jeszcze
wszystkich decyzji z ostatniego dnia. Odrzuceń jest od 64 do 107 w miesiącu, więc ten sygnał jest słaby, ale
niezależny od opóźnienia etykiet.

| Miesiąc | Zdarzenia | Kolejka | Przejrzane | Odrzucone | Odrzucone wśród przejrzanych % | Odrzucone na 10 tys. zdarzeń |
|---|---|---|---|---|---|---|
| 2026-01 | 33 519 | 2 603 | 2 603 | 64 | 2,46 | 19,09 |
| 2026-02 | 40 314 | 2 960 | 2 769 | 81 | 2,93 | 20,09 |
| 2026-03 | 53 348 | 4 107 | 3 102 | 68 | 2,19 | 12,75 |
| 2026-04 | 53 354 | 4 105 | 2 997 | 96 | 3,20 | 17,99 |
| 2026-05 | 55 495 | 4 418 | 3 100 | 104 | 3,35 | 18,74 |
| 2026-06 | 53 504 | 4 085 | 3 011 | 78 | 2,59 | 14,58 |
| 2026-07 | 46 421 | 3 556 | 3 090 | 90 | 2,91 | 19,39 |
| 2026-08 | 46 048 | 3 521 | 3 093 | 107 | 3,46 | 23,24 |
| 2026-09 | 49 091 | 3 722 | 3 000 | 101 | 3,37 | 20,57 |

### Tabela 12. BLIK i zwroty, których etykiety w lipcu i sierpniu są już kompletne (sprawdzian S5b)

Stopa liczona na zdarzenia swojej grupy (zamówienia BLIK, zwroty e-sklepu), z etykietami znanymi w dniu eksportu.

| Typ | Miesiąc | Zdarzenia typu | Etykiety | Stopa % | Średnia 2026-01 – 2026-06 % | Wobec średniej % |
|---|---|---|---|---|---|---|
| blik | 2026-07 | 12 682 | 15 | 0,118 | 0,116 | 102,0 |
| blik | 2026-08 | 12 723 | 15 | 0,118 | 0,116 | 101,7 |
| zwrot | 2026-07 | 3 375 | 15 | 0,444 | 0,472 | 94,2 |
| zwrot | 2026-08 | 3 381 | 15 | 0,444 | 0,472 | 94,0 |

## SQL i kod

Wszystkie liczby, werdykty i oba wykresy odtwarza jedno polecenie z katalogu głównego repozytorium (baza
`glazurex.duckdb` musi istnieć, budowa: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_dojrzalosc
```

Skrypt `api/api/ai/fraud_model/evals/c2_dojrzalosc.py` czyta bazę tylko do odczytu i zapisuje wszystkie tabele,
krzywe i werdykty do `api/api/ai/fraud_model/evals/wyniki_c2_dojrzalosc.json` (klucze jak numery tabel). Rysuje
`docs/img/c2_krzywe_dojrzalosci.svg` i `docs/img/c2_stopa_szacowana.svg` (matplotlib, ten sam plik przy każdym
uruchomieniu) i wypisuje tabele. Test jednostkowy rachunku: `poetry run pytest api/tests/test_c2_dojrzalosc.py`.
Na syntetycznych danych ze stałym opóźnieniem 10 dni sprawdza, że szacunek odtwarza znaną liczbę nadużyć.

Skąd pochodzi każda tabela:

| Tabela | Zapytanie SQL | Kod Pythona |
|---|---|---|
| 1 | – | `sprawdziany` (S0 z zapytania `etykiety`: `typ_naduzycia <> grupa_zdarzenia`) |
| 2 | `2_opoznienia_wszystkie`, `2_opoznienia_baza` | – |
| 3, wykres 1 | `etykiety` | `szacuj(…, EKSPORT)`: `krzywa` z etykiet kohort bazowych; `tabela_krzywych`; `rysuj_krzywe` |
| 4, 5, 6, wykres 2 (prawy) | `etykiety`, `ekspozycja` | `szacuj(…, EKSPORT)`: `kompletnosc`, `szacunek_punktowy`, losowania przedziału; `tabela_typow_szeroka`; `rysuj_stope` |
| 7 | `etykiety`, `ekspozycja` | `sprawdzian_s1`, `stopa_obserwowana` |
| 8, 8b, wykres 2 (lewy) | `etykiety`, `ekspozycja` | `sprawdzian_s2`: `szacuj` dla każdego odcięcia i `prawda` |
| 9 | `9_s3_ogon` | – |
| 10 | `etykiety` | `sprawdzian_s4` |
| 11 | `11_s5a_analitycy` | – |
| 12 | `etykiety`, `ekspozycja` | `sprawdzian_s5b` |

Rachunek w `szacuj` dla jednego dnia odcięcia (stałe na początku modułu: `HORYZONT = 183`, `DNI_BAZY = 365`,
`DNI_PRIORU = 90`, `PROG_KOMPLETNOSCI = 0.5`, `MIN_ETYKIET_BAZY = 30`, `LOSOWANIA = 2000`, `ZIARNO = 0`):

1. Etykiety znane w dniu odcięcia: `data_etykiety <= odcięcie`.
2. Kohorty bazowe: dni od `odcięcie − 183 − 364` do `odcięcie − 183`. Krzywa typu to
   `F[d] = (liczba opóźnień ≤ d) / (liczba etykiet)` dla d = 0…183, z etykiet kohort bazowych z opóźnieniem do 183 dni.
   Typ z mniej niż 30 takimi etykietami nie dostaje krzywej.
3. Kompletność miesiąca i typu: `Σ_dni zdarzenia_typu(dzień) × F[min(odcięcie − dzień, 183)] / Σ_dni zdarzenia_typu(dzień)`.
4. Stopa „z założenia”: etykiety typu ze zdarzeń z ostatnich 90 dni kohort bazowych / zdarzenia typu w tych dniach
   (dla eksportu: 2026-01-01 – 2026-03-31).
5. Szacunek: `obserwowane / kompletność`, gdy kompletność ≥ 0,5; inaczej
   `obserwowane + (1 − kompletność) × stopa_z_założenia × zdarzenia_typu`.
6. Przedział 90%: w każdym z 2 000 losowań krzywa z próby bootstrapowej etykiet bazowych; brakujące etykiety to
   `obserwowane + NegBin(obserwowane + 0,5; kompletność)` dla szacunku z etykiet miesiąca albo
   `obserwowane + Poisson((1 − kompletność) × stopa × zdarzenia_typu)` ze stopą z rozkładu
   `Gamma(etykiety w okresie stopy + 0,5) / zdarzenia w okresie stopy` dla szacunku z założenia. Sumy typów w miesiącu,
   percentyle 5 i 95.

Data, od której wrzesień 2026 będzie miał wszystkie etykiety (183 dni po 2026-09-30), z DuckDB:

```sql
SELECT DATE '2026-09-30' + INTERVAL 183 DAY;  -- 2027-04-01
```

Poniżej zapytania w kolejności użycia. `LOKALNY` w kodzie to wyrażenie
`timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')`, tu rozwinięte.

### Zapytanie etykiety

```sql
SELECT e.id_zdarzenia, e.typ_naduzycia, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien, e.data_etykiety,
       datediff('day', timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni,
       CASE WHEN r.typ_zdarzenia = 'zamowienie' AND r.metoda_platnosci IN ('blik', 'karta', 'raty')
                 THEN r.metoda_platnosci
            WHEN r.typ_zdarzenia IN ('zwrot', 'punkty') THEN r.typ_zdarzenia END AS grupa_zdarzenia
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
ORDER BY dzien, e.id_zdarzenia
```

### Zapytanie ekspozycja

Grupa NULL to zamówienia za pobraniem i przelewem: liczą się do mianownika stopy, ale nie mają etykiet.

```sql
SELECT timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien,
       CASE WHEN r.typ_zdarzenia = 'zamowienie' AND r.metoda_platnosci IN ('blik', 'karta', 'raty')
                 THEN r.metoda_platnosci
            WHEN r.typ_zdarzenia IN ('zwrot', 'punkty') THEN r.typ_zdarzenia END AS grupa,
       count(*) AS zdarzenia
FROM ryzyko_zdarzenia r
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 2_opoznienia_wszystkie

```sql
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
```

### Zapytanie 2_opoznienia_baza

```sql
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE BETWEEN DATE '2025-04-01' AND DATE '2026-03-31'
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max,
       round(avg(dni), 1) AS dni_srednio
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
```

### Zapytanie 9_s3_ogon

```sql
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
    WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE <= DATE '2025-09-30'
)
SELECT typ_naduzycia,
       count(*) AS etykiety,
       count(*) FILTER (WHERE dni > 183) AS po_183_dniach,
       round(100 * count(*) FILTER (WHERE dni > 183) / count(*), 2) AS po_183_dniach_pct,
       max(dni) AS dni_max
FROM e
GROUP BY 1
ORDER BY 1
```

### Zapytanie 11_s5a_analitycy

```sql
SELECT strftime(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC'), '%Y-%m') AS miesiac,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') AS odrzucone,
       round(100 * count(*) FILTER (WHERE decyzja_analityka = 'odrzuc')
             / count(*) FILTER (WHERE przegladniete), 2) AS odrzucone_wsrod_przejrzanych_pct,
       round(10000 * count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') / count(*), 2) AS odrzucone_na_10_tys
FROM ryzyko_zdarzenia r
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01'
GROUP BY 1
ORDER BY 1
```

## Pytania

- **Do właścicieli źródeł etykiet (bank, partner ratalny, audyt Club).** Czy etykieta może przyjść później niż po
  183 dniach, np. chargeback po długim sporze albo raport ratalny po windykacji? W danych takiej nie ma (S3), ale
  dane widzą tylko to, co doszło do eksportu. Jeśli może, krzywe trzeba przedłużyć, a kohorty bazowe cofnąć.
- **Do zespołu ryzyka.** Czy miesięczny raport nadużyć ma pokazywać stopę szacowaną (tabela 4) zamiast obserwowanej?
  I czy stopę „z założenia” brać, tak jak tu, z ostatniego dojrzałego kwartału, czy z innego okresu? Ten wybór
  zmienia tylko część szacunku oznaczoną „z założenia”.
- **Do zespołu Club.** Krzywa punktów stoi na etykietach od 2025-05, bo wcześniej ich nie ma (P4 w `docs/c2_dane.md`),
  więc nie da się sprawdzić, czy zmienia się w czasie (S4 niesprawdzony). Odpowiedź na P4 rozstrzygnie, czy krzywa
  z jednego roku wystarczy.
