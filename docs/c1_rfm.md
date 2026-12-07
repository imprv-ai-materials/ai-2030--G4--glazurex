# C1: RFM członków Glazurex Club na dzień 2026-09-30

Data raportu: 2026-12-07 · Wersja: RFM dla t0 = 2026-09-30 oraz Segmentacja v1 (k-means z k = 5 na surowych R, F, M,
`versions/v1_rfm_surowe`) · Stan danych: eksport z 2026-09-30

## Wnioski

Tabela `rfm` w `glazurex.duckdb` obejmuje 214 000 członków Club z co najmniej jednym zakupem od 2024-10-01 do
2026-09-30; typowy z nich kupił ostatnio 161 dni przed 2026-09-30, ma 3 zakupy i 1 521,58 zł netto po zwrotach (to
mediany), a niezależne przeliczenie w pandas daje dla każdego członka te same liczby co do grosza. Pierwsza dziesiątka
według liczby zakupów to jednak nie klienci, tylko karty salonowe (sprawdzian obalił hipotezę, że to pojedynczy
klienci): 84 takie karty, po dwie w każdym z 42 salonów, zajmują miejsca 1-84 z 1 136-1 738 transakcjami wobec najwyżej
138 na innych kartach, robią 11,13% wszystkich transakcji, podnoszą średnią F o 12,5%, a 45 z nich dostało w III
kwartale 2026 1 654 maile z kampanii. Sprawdzian kompletności zwrotów też obalił hipotezę: zwroty zgłasza się do 20 dni
po zakupie, więc zakupy z 21-30 września mają na razie 0,86% zwrotów wobec 4,54-5,09% w miesiącach od października 2025
do sierpnia 2026, przez co M jest zawyżone u 25 009 członków (11,69%) z zakupem od 11 września. Segmentacja v1 (k-means
z k = 5 na surowych R, F, M) ma silhouette 0,727, dużo wyżej niż losowy podział (najwyżej −0,150), ale trzy z pięciu
sprawdzianów ją obaliły: podział prawie pokrywa się z podziałem według samego M (ARI 0,984), bo odchylenie M to
11 354,96 zł wobec 207,87 dnia dla R i 28,47 transakcji dla F; 89,33% i 10,60% członków trafia do dwóch klastrów,
a pozostałe trzy mają po 42, 45 i 62 konta, w tym wszystkie karty salonowe; inne ziarno losowe daje zupełnie inny
podział (ARI 0,013), i to z wyższym silhouette 0,978. Dla Glazurexu znaczy to tyle, że v1 nie nadaje się do kampanii:
w praktyce dzieli klientów na wydających mniej i więcej niż około 4 980 zł, a wysokie silhouette to ukrywa; następna
wersja powinna wyłączyć karty salonowe, sprowadzić R, F i M do porównywalnej skali, osobno potraktować karty wykonawców
(mediana 15 zakupów wobec 2 na karcie standard) i liczyć segmenty na dzień co najmniej 20 dni przed końcem danych.

## Tabele

**Jak liczymy.** Migawka obejmuje cały dzień t0 = 2026-09-30. Okno to 24 miesiące kończące się tego dnia, czyli od
2024-10-01 00:00 do 2026-09-30 23:59:59.

- **R** to liczba dni od dnia ostatniej transakcji do t0. Zero oznacza zakup w dniu t0, a największa możliwa wartość to 729.
- **F** to liczba transakcji w oknie, czyli paragonów z kartą Club i zamówień e-sklepu. Zakup później zwrócony też się
  liczy, bo klient przyszedł i kupił.
- **M** to wartość netto transakcji z okna minus wartość netto ich zwrotów zgłoszonych do t0. Zwrot łączymy z zakupem
  po numerze transakcji, więc zwrot zakupu sprzed okna nie pomniejsza M.

Tabela `rfm` ma też kolumny pomocnicze (`ostatnia_transakcja`, `sprzedaz_netto_pln`, `zwroty_netto_pln`,
`liczba_zwrotow`) i kolumnę `t0`, więc może trzymać migawki z różnych dni. Sama tabela `rfm` to jeszcze nie
segmentacja. Pierwszą segmentację na niej (Segmentacja v1) opisują tabele 11-14 i jej wiersz w `evals/porownanie.md`.
Mediana i p99 (99. percentyl) są liczone z interpolacją liniową (`median`, `quantile_cont`), więc dla R i F mogą wyjść
ułamkowe.

### Tabela 1. Sprawdziany

Próg w sprawdzianach 1, 2, 4 i 5 zapisałem przed ich uruchomieniem. Przy sprawdzianie 5 wiedziałem już z rozpoznania
danych, że zwroty zgłasza się do 20 dni po zakupie. Próg sprawdzianu 3 zapisałem dopiero po tym, jak w rozpoznaniu
danych zobaczyłem, że karty salonowe mają średnio około 1 400 transakcji, i po podglądzie pięciu pierwszych wierszy
tabeli, więc ten sprawdzian jest słabszy. Sprawdziany 6-10 dotyczą Segmentacji v1. Ich hipotezy i progi zapisałem
w opisie `api/api/ai/segmentacja/evals/ocena.py` przed pierwszym uruchomieniem. Po pierwszym uruchomieniu dopisałem do
wyniku tylko liczebności i silhouette podziałów z innymi ziarnami (tabela 14), a progi zostały bez zmian.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Tabela `rfm` liczy R, F i M zgodnie z definicją | niezależne przeliczenie w pandas z surowych tabel (inny filtr okna: po dniu, a nie po chwili), członek po członku (tabela 8) | inny zbiór członków albo choć jeden członek z innym R lub F albo z różnicą M ponad 0,01 zł | 214 000 z 214 000 członków wspólnych; 0 różnic R, 0 różnic F, 0 różnic M | nie obalił |
| 2 | Wartości mieszczą się w zakresie | zakresy, powiązanie z `club_czlonkowie`, liczba członków z zakupem liczona osobno (tabela 9) | choć jedno naruszenie: R poza 0-730, F poniżej 1, M ujemne albo większe od sprzedaży, członek spoza Club, liczba wierszy inna niż liczba członków z zakupem w oknie | R 0-729, F od 1, M od 0,00, 0 naruszeń | nie obalił |
| 3 | Dziesięć kont z największym F to pojedynczy klienci | typ karty i sposób kupowania tych 10 kont (tabele 4 i 5) | choć jedna karta salonowa w pierwszej dziesiątce | 10 z 10 to karty salonowe; wszystkie 84 karty salonowe zajmują miejsca 1-84 | obalił |
| 4 | Średnia F opisuje typowego członka i nie zależy od garstki kont | średnia F z kartami salonowymi i bez nich (tabela 10) | zmiana średniej o więcej niż 5% | 4,978 wobec 4,425, czyli +12,5%; mediana 3 w obu przypadkach | obalił |
| 5 | M świeżych zakupów jest tak samo pełne jak starszych | udział zwrotów według okresu zakupu (tabela 7) | któraś dekada września 2026 poniżej najniższego miesiąca z okresu 2025-10..2026-08 (4,54%) | 1-10 IX: 5,16%; 11-20 IX: 3,93%; 21-30 IX: 0,86% | obalił |
| 6 | Segmentacja v1 znajduje strukturę lepszą niż losowy podział | silhouette tej samej próbki z etykietami losowo przemieszanymi, 20 razy (tabela 12) | silhouette v1 nie wyższe niż najwyższe z losowych | 0,727 wobec najwyżej −0,150 | nie obalił |
| 7 | Klastry v1 opisują R, F i M razem, a nie tylko M | k-means z k = 5 i tym samym ziarnem na samym M, zgodność podziałów mierzona ARI, gdzie 1 to te same grupy, a 0 to zgodność przypadkowa (tabela 13) | ARI co najmniej 0,9 | ARI 0,984 | obalił |
| 8 | Podział v1 nie zależy od ziarna ani od tego, na których członkach się uczył | 5 innych ziaren na wszystkich członkach i uczenie na losowej połowie członków, ARI z v1 (tabela 14) | którekolwiek ARI poniżej 0,8 | ziarna 1-5: 0,580 / 0,973 / 0,995 / 0,013 / 0,976; połowa członków: 0,950 | obalił |
| 9 | Każdy klaster v1 to grupa, do której marketing może osobno mówić | liczebności klastrów (tabela 11) | którykolwiek klaster poniżej 1% członków | 3 z 5 klastrów poniżej 1%: 42, 45 i 62 członków | obalił |
| 10 | Silhouette v1 nie zależy od wylosowanej próbki | silhouette na dwóch innych próbkach po 20 000 (tabela 12) | różnica od wyniku głównego większa niż 0,05 | 0,732 i 0,734, największa różnica 0,007 | nie obalił |

### Tabela 2. Rozkłady R, F i M (wszyscy członkowie z zakupem w oknie)

| Miara | Członkowie | Minimum | Mediana | Średnia | p99 | Maksimum |
|---|---|---|---|---|---|---|
| R: dni od ostatniej transakcji | 214 000 | 0 | 161 | 231,18 | 715 | 729 |
| F: liczba transakcji | 214 000 | 1 | 3 | 4,98 | 24 | 1 738 |
| M: wartość netto po zwrotach, zł | 214 000 | 0,00 | 1 521,58 | 2 588,16 | 13 490,72 | 759 486,19 |

Średnia F (4,98) i średnia M (2 588,16 zł) leżą wyraźnie nad medianami, a maksima są dziesiątki razy większe niż p99.
To ogon kilkudziesięciu kont, które opisują tabele 3-5.

### Tabela 3a. R i F według typu karty

| Typ karty | Członkowie | % członków | R mediana | R średnia | R p99 | R maks. | F mediana | F średnia | F p99 | F maks. |
|---|---|---|---|---|---|---|---|---|---|---|
| standard | 193 803 | 90,56 | 175 | 241,4 | 716 | 729 | 2 | 3,43 | 20 | 138 |
| wykonawca | 20 113 | 9,40 | 44 | 133,4 | 697 | 729 | 15 | 13,97 | 28 | 135 |
| salonowa | 84 | 0,04 | 0 | 0,1 | 1,17 | 2 | 1 408,5 | 1 412,07 | 1 714,76 | 1 738 |
| wszystkie bez kart salonowych | 213 916 | 99,96 | 161 | 231,3 | 715 | 729 | 3 | 4,43 | 23 | 138 |
| wszystkie | 214 000 | 100,00 | 161 | 231,2 | 715 | 729 | 3 | 4,98 | 24 | 1 738 |

### Tabela 3b. M i udziały według typu karty

| Typ karty | M mediana, zł | M średnia, zł | M p99, zł | M maks., zł | % transakcji | % sumy M |
|---|---|---|---|---|---|---|
| standard | 1 400,83 | 2 242,68 | 13 681,73 | 296 974,83 | 62,49 | 78,47 |
| wykonawca | 3 298,09 | 3 744,90 | 9 884,69 | 292 333,27 | 26,38 | 13,60 |
| salonowa | 530 521,27 | 522 694,37 | 753 913,38 | 759 486,19 | 11,13 | 7,93 |
| wszystkie bez kart salonowych | 1 520,76 | 2 383,93 | 13 278,71 | 296 974,83 | 88,87 | 92,07 |
| wszystkie | 1 521,58 | 2 588,16 | 13 490,72 | 759 486,19 | 100,00 | 100,00 |

Karty wykonawcy kupują dużo częściej niż karty standard (mediana F 15 wobec 2, mediana R 44 wobec 175 dni), ale mają
mniejszy p99 M (9 884,69 wobec 13 681,73 zł). To inny rytm zakupów, a nie tylko „więcej tego samego”.

### Tabela 4. Dziesięć kont z największym F

Dane zakupowe w kolumnach „Salony”, „% e-sklep”, „Dni z zakupem” i „Najwięcej w dniu” dotyczą tylko okna
2024-10-01..2026-09-30, które ma 730 dni. Między 10. a 11. miejscem nie ma remisu (F 1 584 i 1 583, tabela 5).

| Miejsce | Członek | Typ karty | Salon macierzysty | Kanał pozyskania | Rejestracja | R | F | M, zł | M na transakcję, zł | Salony | % e-sklep | Dni z zakupem | Najwięcej w dniu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | C0020783 | salonowa | S05 | salon | 2023-04-12 | 0 | 1 738 | 565 270,49 | 325,24 | 1 | 0,0 | 559 | 9 |
| 2 | C0360773 | salonowa | S39 | salon | 2023-04-17 | 1 | 1 710 | 336 186,85 | 196,60 | 1 | 0,0 | 558 | 14 |
| 3 | C0184153 | salonowa | S22 | salon | 2023-04-21 | 0 | 1 689 | 488 484,32 | 289,22 | 1 | 0,0 | 567 | 10 |
| 4 | C0093920 | salonowa | S12 | salon | 2023-04-17 | 0 | 1 686 | 759 486,19 | 450,47 | 1 | 0,0 | 558 | 10 |
| 5 | C0157358 | salonowa | S17 | salon | 2023-04-13 | 0 | 1 652 | 593 425,88 | 359,22 | 1 | 0,0 | 568 | 11 |
| 6 | C0150408 | salonowa | S16 | salon | 2023-04-15 | 0 | 1 637 | 308 755,14 | 188,61 | 1 | 0,0 | 549 | 11 |
| 7 | C0338619 | salonowa | S37 | salon | 2023-04-18 | 0 | 1 630 | 694 826,04 | 426,27 | 1 | 0,0 | 559 | 10 |
| 8 | C0063959 | salonowa | S07 | salon | 2023-04-28 | 0 | 1 609 | 682 191,20 | 423,98 | 1 | 0,0 | 557 | 9 |
| 9 | C0089282 | salonowa | S11 | salon | 2023-04-12 | 0 | 1 599 | 351 710,05 | 219,96 | 1 | 0,0 | 549 | 10 |
| 10 | C0371159 | salonowa | S41 | salon | 2023-04-08 | 0 | 1 584 | 636 735,72 | 401,98 | 1 | 0,0 | 547 | 9 |

Wszystkie dziesięć kont to karty salonowe zarejestrowane w kwietniu 2023. Każda kupuje tylko w jednym salonie, nigdy
w e-sklepie, w 547-568 dniach z 730 i do 14 razy dziennie. Tak nie kupuje jedna osoba. Wygląda to raczej na kartę, którą
salon nabija przy kasie klientom bez własnej karty. To przypuszczenie, którego dane nie rozstrzygają (pytanie
na końcu raportu).

### Tabela 5. Karty salonowe w rankingu F i w mailingu

| Co | Wartość |
|---|---|
| Karty salonowe z zakupem w oknie | 84 |
| Salony, które mają kartę salonową | 42 |
| Kart salonowych na salon (min.-maks.) | 2-2 |
| Najniższe miejsce karty salonowej w rankingu F | 84 (czyli karty salonowe zajmują miejsca 1-84) |
| Najwyższe miejsce karty innego typu | 85 |
| Najmniejsze F karty salonowej | 1 136 |
| Największe F karty innego typu | 138 |
| Karty salonowe w pierwszej dziesiątce | 10 |
| F na 10. i 11. miejscu | 1 584 i 1 583 |
| Karty salonowe ze zgodą na e-mail (stan na 2026-09-30, czyli na t0) | 45 |
| Karty salonowe, które dostały maile w III kw. 2026 | 45 |
| Wysyłki kampanii do kart salonowych w III kw. 2026 | 1 654 |

### Tabela 6. Dziesięć kont z największym F po wyłączeniu kart salonowych

To jest lista, którą marketing zobaczy po wyłączeniu kart salonowych. Połowa z niej to karty wykonawcy, a druga połowa
to karty standard z 95-138 zakupami w dwa lata. Czy te karty standard należą do wykonawców bez karty wykonawcy, nie
sprawdzaliśmy.

| Miejsce | Członek | Typ karty | Kanał pozyskania | R | F | M, zł | M na transakcję, zł |
|---|---|---|---|---|---|---|---|
| 1 | C0000529 | standard | salon | 11 | 138 | 197 855,07 | 1 433,73 |
| 2 | C0003722 | wykonawca | salon | 4 | 135 | 292 333,27 | 2 165,43 |
| 3 | C0006826 | wykonawca | e-sklep | 6 | 118 | 169 300,02 | 1 434,75 |
| 4 | C0006493 | standard | e-sklep | 14 | 113 | 141 868,72 | 1 255,48 |
| 5 | C0005672 | standard | aplikacja | 1 | 106 | 229 615,38 | 2 166,18 |
| 6 | C0007649 | wykonawca | salon | 12 | 103 | 193 336,10 | 1 877,05 |
| 7 | C0005338 | wykonawca | polecenie | 134 | 102 | 193 062,99 | 1 892,77 |
| 8 | C0003389 | wykonawca | salon | 4 | 100 | 149 134,13 | 1 491,34 |
| 9 | C0001298 | standard | salon | 6 | 98 | 118 372,21 | 1 207,88 |
| 10 | C0004588 | standard | salon | 27 | 95 | 147 657,83 | 1 554,29 |

### Tabela 7a. Udział zwrotów według okresu zakupu (zwroty zgłoszone do 2026-09-30)

| Okres zakupu | Transakcje | Sprzedaż netto, zł | Zwroty netto, zł | Udział zwrotów, % |
|---|---|---|---|---|
| 2025-10 | 48 479 | 26 584 955,79 | 1 251 178,67 | 4,71 |
| 2025-11 | 41 360 | 22 569 287,00 | 1 094 174,61 | 4,85 |
| 2025-12 | 33 336 | 18 726 112,32 | 930 117,31 | 4,97 |
| 2026-01 | 34 182 | 19 324 141,80 | 984 239,74 | 5,09 |
| 2026-02 | 40 287 | 22 237 433,49 | 1 052 529,05 | 4,73 |
| 2026-03 | 50 776 | 27 887 227,86 | 1 273 397,56 | 4,57 |
| 2026-04 | 49 540 | 27 720 980,71 | 1 293 057,18 | 4,66 |
| 2026-05 | 49 838 | 27 437 471,41 | 1 244 342,52 | 4,54 |
| 2026-06 | 48 977 | 27 063 730,83 | 1 356 018,89 | 5,01 |
| 2026-07 | 44 424 | 24 881 545,13 | 1 201 101,19 | 4,83 |
| 2026-08 | 43 238 | 24 011 865,31 | 1 138 083,14 | 4,74 |
| 2026-09-01..10 | 15 792 | 8 690 694,68 | 448 644,20 | 5,16 |
| 2026-09-11..20 | 15 779 | 8 732 266,21 | 343 525,98 | 3,93 |
| 2026-09-21..30 | 17 271 | 10 227 853,50 | 88 193,01 | 0,86 |

### Tabela 7b. Opóźnienie zwrotów i członkowie z niepełnym M

| Co | Wartość |
|---|---|
| Dni od zakupu do zgłoszenia zwrotu: min. / mediana / maks. (wszystkie zwroty członków) | 0 / 10 / 20 |
| Członkowie z ostatnim zakupem od 2026-09-11 (ich M może jeszcze spaść) | 25 009 z 214 000 (11,69%) |

O ile M tych członków jest zawyżone, nie policzono. Wymagałoby to założenia, jaka część zakupów jeszcze wróci, czyli
szacunku, a nie liczby z danych.

### Tabela 8. Sprawdzian 1: niezależne przeliczenie w pandas

| Co | pandas | tabela `rfm` |
|---|---|---|
| Członkowie | 214 000 | 214 000 |
| Członkowie w obu zestawieniach | 214 000 | 214 000 |
| Członkowie z innym R | 0 | – |
| Członkowie z innym F | 0 | – |
| Członkowie z różnicą M ponad 0,01 zł (największa różnica) | 0 (0,00 zł) | – |
| Suma F | 1 065 256 | 1 065 256 |
| Suma M, zł | 553 866 452,26 | 553 866 452,26 |
| Pierwsza i ostatnia transakcja w oknie | 2024-10-01 09:00:22 i 2026-09-30 23:59:30 | – |

### Tabela 9. Sprawdzian 2: zakresy i powiązania

| Co | Wartość |
|---|---|
| Wiersze dla t0 = 2026-09-30 | 214 000 |
| Różni członkowie | 214 000 |
| Członkowie z zakupem w oknie liczeni osobno ze `sprzedaz_transakcje` | 214 000 |
| R min.-maks. | 0-729 |
| F min. | 1 |
| M min., zł | 0,00 |
| Członkowie z M większym niż sprzedaż | 0 |
| Członkowie spoza `club_czlonkowie` | 0 |
| Członkowie z M = 0 (wszystkie zakupy z okna zwrócone) | 4 052 |

### Tabela 10. Sprawdzian 4: średnia F z kartami salonowymi i bez nich

| Co | Wartość |
|---|---|
| Karty salonowe | 84 |
| Średnia F wszystkich | 4,978 |
| Średnia F bez kart salonowych | 4,425 |
| Zmiana średniej | +12,5% |
| Mediana F wszystkich / bez kart salonowych | 3 / 3 |

### Segmentacja v1: k-means z k = 5 na surowych R, F, M

**Co zrobiliśmy.** k-means z k = 5 uczy się na wszystkich 214 000 wierszach `rfm` dla t0 = 2026-09-30, razem z kartami
salonowymi. Cechy idą w swoich jednostkach: dni, liczba transakcji i złote. Nie ma skalowania, logarytmu ani
wyłączania kont, bo zgodnie z poleceniem pokazujemy wynik bez poprawek. Ustawienia k-means są domyślne w scikit-learn
1.9.1 (k-means++, `n_init='auto'`), ziarno to 0. Silhouette mierzy, jak blisko członek jest swojego klastra
w porównaniu z najbliższym obcym klastrem (od −1 do 1, im wyżej, tym wyraźniejsze grupy). Liczymy je odległością
euklidesową w tych samych surowych jednostkach na losowej próbce 20 000 członków (ziarno 0). Tak policzonego silhouette
nie da się porównać z silhouette wersji, która skaluje cechy, bo mierzy odległość w innej przestrzeni. Następna wersja
potrzebuje więc wspólnej miary, a jej wiersz w `evals/porownanie.md` nową linię bazową.

### Tabela 11. Segmentacja v1: klastry, liczebności i średnie R, F, M

Klastry są ułożone od najniższej średniej M. Numer klastra to numer nadany przez k-means i nic nie znaczy. Typ karty to
stan na 2026-09-30, czyli na t0.

| Klaster | Członkowie | % członków | Średnie R, dni | Średnie F | Średnie M, zł | M min.-maks., zł | Karty salonowe | Karty wykonawcy | Karty standard |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 191 173 | 89,333 | 237,0 | 3,97 | 1 628,56 | 0,00-4 982,42 | 0 | 15 803 | 175 370 |
| 2 | 22 678 | 10,597 | 183,2 | 8,09 | 8 334,45 | 4 977,25-74 312,50 | 0 | 4 282 | 18 396 |
| 4 | 62 | 0,029 | 56,7 | 54,50 | 141 187,97 | 76 589,70-243 530,77 | 0 | 27 | 35 |
| 1 | 42 | 0,020 | 0,6 | 1 319,67 | 386 507,13 | 271 104,41-509 089,88 | 39 | 1 | 2 |
| 3 | 45 | 0,021 | 0,1 | 1 410,53 | 634 076,44 | 515 332,86-759 486,19 | 45 | 0 | 0 |

Klastry to w praktyce przedziały M, ułożone jeden po drugim: do około 4 980 zł, potem do 74 312,50 zł, a dalej trzy
klastry dla kilkudziesięciu kont z największym M. Dwa z nich to prawie same karty salonowe. Średnie R i F różnią się
między klastrami, ale wynika to z M: kto wydał więcej, ten zwykle kupował częściej i niedawno.

### Tabela 12. Silhouette Segmentacji v1 i linia bazowa

| Co | Wartość |
|---|---|
| Silhouette v1 (próbka 20 000, ziarno 0) | 0,727 |
| Silhouette losowego podziału o tych samych liczebnościach, 20 permutacji etykiet: najwyższe | −0,150 |
| To samo: najniższe | −0,534 |
| Silhouette v1 na innych próbkach 20 000 (ziarna 1 i 2) | 0,732 i 0,734 |

### Tabela 13. Dlaczego decyduje M: rozrzut cech w ich własnych jednostkach

k-means liczy odległość tak, jakby 1 zł, 1 dzień i 1 transakcja były tą samą jednostką. Cecha z największym rozrzutem
decyduje więc o podziale.

| Cecha | Jednostka | Odchylenie standardowe | Min. | Maks. |
|---|---|---|---|---|
| R | dni | 207,87 | 0 | 729 |
| F | transakcje | 28,47 | 1 | 1 738 |
| M | zł | 11 354,96 | 0,00 | 759 486,19 |
| Zgodność v1 z k-means (k = 5, ziarno 0) na samym M, ARI | | 0,984 | | |

### Tabela 14. Stabilność Segmentacji v1: inne ziarna i inna próbka ucząca

ARI porównuje podział z v1 (1 to te same grupy, 0 to zgodność przypadkowa). Silhouette liczymy na tej samej próbce
20 000 co w v1.

| Wariant | ARI z v1 | Liczebności klastrów od największego | Silhouette |
|---|---|---|---|
| v1 (ziarno 0) | 1 | 191 173 / 22 678 / 62 / 45 / 42 | 0,727 |
| ziarno 1 | 0,580 | 172 012 / 39 549 / 2 320 / 60 / 59 | 0,668 |
| ziarno 2 | 0,973 | 192 061 / 21 790 / 62 / 45 / 42 | 0,730 |
| ziarno 3 | 0,995 | 191 348 / 22 498 / 67 / 45 / 42 | 0,728 |
| ziarno 4 | 0,013 | 213 829 / 79 / 35 / 30 / 27 | 0,978 |
| ziarno 5 | 0,976 | 191 963 / 21 888 / 62 / 45 / 42 | 0,729 |
| ziarno 0, uczony na losowej połowie członków | 0,950 | – | – |

Ziarno 4 wrzuca 213 829 z 214 000 członków do jednego klastru i właśnie ono ma najwyższe silhouette (0,978). Wysokie
silhouette nie oznacza tu więc dobrych segmentów: najwyższą ocenę dostał podział, który prawie wszystkich wrzuca do
jednego worka.

## SQL i kod

**Tabela `rfm`.** Zapytanie: `api/api/ai/segmentacja/rfm.sql` (parametr `$t0`). Zapis: `api/api/ai/segmentacja/rfm.py`.
Kod sprawdza, czy okno 24 miesięcy mieści się w danych sprzedaży, więc dopuszcza t0 od 2024-12-31 do 2026-09-30.
Zapis dla danego t0 podmienia tylko wiersze tego dnia. Budowa bazy od zera usuwa tabelę, więc potem trzeba ją zapisać
jeszcze raz. Uruchomienie z katalogu głównego repozytorium (ok. 1 s):

```bash
PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy        # tylko gdy bazy nie ma
PYTHONPATH=api poetry run python -m api.ai.segmentacja.rfm --t0 2026-09-30
```

Testy definicji okna, zwrotów i podmiany migawki leżą w `api/tests/test_rfm.py` (`poetry run pytest api/tests`).

**Uruchomienie zapytania** zapisanego w pliku (z katalogu głównego):

```bash
PYTHONPATH=api poetry run python -c "import sys; from api.adapters.db.polaczenie import polacz; \
polacz().sql(sys.stdin.read()).show(max_rows=100)" < zapytanie.sql
```

Tabela 1 zbiera wyniki tabel 4-14 i nie ma własnego zapytania.

### Zapytanie 2 (tabela 2)

```sql
WITH miary AS (
    SELECT 'R: dni od ostatniej transakcji' AS miara, 1 AS kolejnosc, r_dni::DOUBLE AS wartosc FROM rfm WHERE t0 = DATE '2026-09-30'
    UNION ALL
    SELECT 'F: liczba transakcji', 2, f_transakcje::DOUBLE FROM rfm WHERE t0 = DATE '2026-09-30'
    UNION ALL
    SELECT 'M: wartość netto po zwrotach, PLN', 3, m_netto_pln FROM rfm WHERE t0 = DATE '2026-09-30'
)
SELECT miara,
       count(*) AS czlonkowie,
       min(wartosc) AS minimum,
       median(wartosc) AS mediana,
       round(avg(wartosc), 2) AS srednia,
       round(quantile_cont(wartosc, 0.99), 2) AS p99,
       max(wartosc) AS maksimum
FROM miary
GROUP BY miara, kolejnosc
ORDER BY kolejnosc
```

### Zapytanie 3 (tabele 3a i 3b)

```sql
WITH z_karta AS (
    SELECT c.typ_karty, r.*
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30'
),
grupy AS (
    SELECT typ_karty AS grupa, * EXCLUDE (typ_karty) FROM z_karta
    UNION ALL
    SELECT 'wszystkie bez kart salonowych', * EXCLUDE (typ_karty) FROM z_karta WHERE typ_karty <> 'salonowa'
    UNION ALL
    SELECT 'wszystkie', * EXCLUDE (typ_karty) FROM z_karta
),
razem AS (
    SELECT count(*) AS czlonkowie, sum(f_transakcje) AS f, sum(m_netto_pln) AS m FROM z_karta
)
SELECT g.grupa,
       count(*) AS czlonkowie,
       round(100 * count(*) / any_value(z.czlonkowie), 2) AS udzial_czlonkow_pct,
       median(g.r_dni) AS r_mediana, round(avg(g.r_dni), 1) AS r_srednia,
       round(quantile_cont(g.r_dni, 0.99), 2) AS r_p99, max(g.r_dni) AS r_max,
       median(g.f_transakcje) AS f_mediana, round(avg(g.f_transakcje), 2) AS f_srednia,
       round(quantile_cont(g.f_transakcje, 0.99), 2) AS f_p99, max(g.f_transakcje) AS f_max,
       round(median(g.m_netto_pln), 2) AS m_mediana, round(avg(g.m_netto_pln), 2) AS m_srednia,
       round(quantile_cont(g.m_netto_pln, 0.99), 2) AS m_p99, max(g.m_netto_pln) AS m_max,
       round(100 * sum(g.f_transakcje) / any_value(z.f), 2) AS udzial_transakcji_pct,
       round(100 * sum(g.m_netto_pln) / any_value(z.m), 2) AS udzial_m_pct
FROM grupy g
CROSS JOIN razem z
GROUP BY g.grupa
ORDER BY CASE g.grupa WHEN 'standard' THEN 1 WHEN 'wykonawca' THEN 2 WHEN 'salonowa' THEN 3
                      WHEN 'wszystkie bez kart salonowych' THEN 4 ELSE 5 END
```

### Zapytanie 4 (tabela 4)

```sql
WITH dziesiec AS (
    SELECT *
    FROM rfm
    WHERE t0 = DATE '2026-09-30'
    ORDER BY f_transakcje DESC, id_czlonka
    LIMIT 10
),
transakcje AS (
    SELECT t.*
    FROM sprzedaz_transakcje t
    JOIN dziesiec d USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
),
na_dzien AS (
    SELECT id_czlonka, data_czas::DATE AS dzien, count(*) AS transakcje
    FROM transakcje
    GROUP BY ALL
),
profil AS (
    SELECT id_czlonka,
           count(DISTINCT id_salonu) AS salony,
           round(100 * avg((kanal = 'e-sklep')::INT), 1) AS e_sklep_pct
    FROM transakcje
    GROUP BY id_czlonka
),
dni AS (
    SELECT id_czlonka, count(*) AS dni_z_zakupem, max(transakcje) AS najwiecej_w_dniu
    FROM na_dzien
    GROUP BY id_czlonka
)
SELECT row_number() OVER (ORDER BY d.f_transakcje DESC, d.id_czlonka) AS miejsce,
       d.id_czlonka, c.typ_karty, c.id_salonu_macierzystego AS salon_macierzysty, c.kanal_pozyskania,
       c.data_rejestracji,
       d.r_dni, d.f_transakcje, d.m_netto_pln,
       round(d.m_netto_pln / d.f_transakcje, 2) AS m_na_transakcje,
       p.salony, p.e_sklep_pct, x.dni_z_zakupem, x.najwiecej_w_dniu
FROM dziesiec d
JOIN club_czlonkowie c USING (id_czlonka)
JOIN profil p USING (id_czlonka)
JOIN dni x USING (id_czlonka)
ORDER BY miejsce
```

### Zapytanie 5a (tabela 5: ranking)

```sql
-- Gdzie w rankingu F leżą karty salonowe i czy 10. miejsce ma remis z 11.
WITH ranking AS (
    SELECT r.id_czlonka, r.f_transakcje, c.typ_karty,
           row_number() OVER (ORDER BY r.f_transakcje DESC, r.id_czlonka) AS miejsce
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30'
)
SELECT count(*) FILTER (WHERE typ_karty = 'salonowa') AS karty_salonowe,
       max(miejsce) FILTER (WHERE typ_karty = 'salonowa') AS najnizsze_miejsce_karty_salonowej,
       min(miejsce) FILTER (WHERE typ_karty <> 'salonowa') AS najwyzsze_miejsce_innej_karty,
       min(f_transakcje) FILTER (WHERE typ_karty = 'salonowa') AS najmniejsze_f_karty_salonowej,
       max(f_transakcje) FILTER (WHERE typ_karty <> 'salonowa') AS najwieksze_f_innej_karty,
       count(*) FILTER (WHERE miejsce <= 10 AND typ_karty = 'salonowa') AS salonowe_w_pierwszej_10,
       max(f_transakcje) FILTER (WHERE miejsce = 10) AS f_10_miejsca,
       max(f_transakcje) FILTER (WHERE miejsce = 11) AS f_11_miejsca
FROM ranking
```

### Zapytanie 5b (tabela 5: salony i mailing)

```sql
-- Karty salonowe w skrócie: ile ich jest, gdzie, czy dostają maile
WITH salonowe AS (
    SELECT * FROM club_czlonkowie WHERE typ_karty = 'salonowa'
),
na_salon AS (
    SELECT id_salonu_macierzystego, count(*) AS karty FROM salonowe GROUP BY 1
),
maile AS (
    SELECT count(*) AS wysylki, count(DISTINCT w.id_czlonka) AS karty_z_mailem
    FROM mail_wysylki_2026q3 w
    JOIN salonowe s USING (id_czlonka)
)
SELECT (SELECT count(*) FROM salonowe) AS karty_salonowe,
       (SELECT count(*) FROM na_salon) AS salony,
       (SELECT min(karty) FROM na_salon) AS min_kart_na_salon,
       (SELECT max(karty) FROM na_salon) AS max_kart_na_salon,
       (SELECT count(*) FROM salonowe WHERE zgoda_email) AS ze_zgoda_email,
       m.karty_z_mailem AS karty_z_mailem_q3_2026,
       m.wysylki AS wysylki_q3_2026
FROM maile m
```

### Zapytanie 6 (tabela 6)

```sql
-- Dziesięć kont z największym F bez kart salonowych (ci sami klienci, których marketing może adresować osobno)
SELECT row_number() OVER (ORDER BY r.f_transakcje DESC, r.id_czlonka) AS miejsce,
       r.id_czlonka, c.typ_karty, c.kanal_pozyskania, r.r_dni, r.f_transakcje, r.m_netto_pln,
       round(r.m_netto_pln / r.f_transakcje, 2) AS m_na_transakcje
FROM rfm r
JOIN club_czlonkowie c USING (id_czlonka)
WHERE r.t0 = DATE '2026-09-30'
  AND c.typ_karty <> 'salonowa'
ORDER BY miejsce
LIMIT 10
```

### Zapytanie 7a (tabela 7a)

```sql
-- Sprawdzian 5: udział zwrotów według okresu transakcji (zwroty zgłoszone do t0 = 2026-09-30)
WITH t AS (
    SELECT t.data_czas, t.wartosc_netto, coalesce(z.wartosc_netto, 0) AS zwrot
    FROM sprzedaz_transakcje t
    LEFT JOIN (
        SELECT id_transakcji, sum(wartosc_netto) AS wartosc_netto
        FROM zwroty
        WHERE data_zgloszenia <= DATE '2026-09-30' AND id_transakcji IS NOT NULL
        GROUP BY id_transakcji
    ) z USING (id_transakcji)
    WHERE t.data_czas >= TIMESTAMP '2025-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
)
SELECT CASE WHEN data_czas < TIMESTAMP '2026-09-01' THEN strftime(data_czas, '%Y-%m')
            WHEN day(data_czas) <= 10 THEN '2026-09-01..10'
            WHEN day(data_czas) <= 20 THEN '2026-09-11..20'
            ELSE '2026-09-21..30' END AS okres_transakcji,
       count(*) AS transakcje,
       round(sum(wartosc_netto), 2) AS sprzedaz_netto_pln,
       round(sum(zwrot), 2) AS zwroty_netto_pln,
       round(100 * sum(zwrot) / sum(wartosc_netto), 2) AS udzial_zwrotow_pct
FROM t
GROUP BY 1
ORDER BY 1
```

### Zapytanie 7b (tabela 7b)

```sql
-- Opóźnienie zgłoszenia zwrotu po transakcji (wszystkie zwroty członków) i ilu członków ma ostatnią transakcję
-- w okresie, w którym zwroty jeszcze nie dotarły w całości
WITH opoznienie AS (
    SELECT date_diff('day', t.data_czas::DATE, z.data_zgloszenia) AS dni
    FROM zwroty z
    JOIN sprzedaz_transakcje t USING (id_transakcji)
)
SELECT (SELECT min(dni) FROM opoznienie) AS opoznienie_min_dni,
       (SELECT median(dni) FROM opoznienie) AS opoznienie_mediana_dni,
       (SELECT max(dni) FROM opoznienie) AS opoznienie_max_dni,
       count(*) FILTER (WHERE ostatnia_transakcja >= TIMESTAMP '2026-09-11') AS czlonkowie_z_zakupem_od_09_11,
       count(*) AS czlonkowie,
       round(100 * count(*) FILTER (WHERE ostatnia_transakcja >= TIMESTAMP '2026-09-11') / count(*), 2) AS pct
FROM rfm
WHERE t0 = DATE '2026-09-30'
```

### Kod 8 (tabela 8): sprawdzian 1 w pandas

Inna droga niż `rfm.sql`: cała tabela transakcji w pandas, okno wybrane po dniu kalendarzowym
(`dzień > t0 - 24 miesiące` i `dzień <= t0`), zwroty dopasowane słownikiem. Uruchomienie z katalogu głównego:
`PYTHONPATH=api poetry run python sprawdzian_1.py`.

```python
"""Sprawdzian 1: niezależne przeliczenie R, F, M w pandas i porównanie z tabelą rfm członek po członku."""
import pandas as pd

from api.adapters.db.polaczenie import polacz

T0 = pd.Timestamp("2026-09-30")
con = polacz()
tx = con.execute("SELECT id_transakcji, id_czlonka, data_czas, wartosc_netto FROM sprzedaz_transakcje").df()
zw = con.execute("SELECT id_transakcji, data_zgloszenia, wartosc_netto FROM zwroty").df()
rfm = con.execute("SELECT * FROM rfm WHERE t0 = DATE '2026-09-30'").df().set_index("id_czlonka")

dzien = tx["data_czas"].dt.normalize()
okno = tx[(dzien > T0 - pd.DateOffset(months=24)) & (dzien <= T0)]
zw = zw[(pd.to_datetime(zw["data_zgloszenia"]) <= T0) & zw["id_transakcji"].notna()]
zw_na_tx = zw.groupby("id_transakcji")["wartosc_netto"].sum()
okno = okno.assign(zwrot=okno["id_transakcji"].map(zw_na_tx).fillna(0.0))
p = okno.groupby("id_czlonka").agg(
    ostatnia=("data_czas", "max"), f=("id_transakcji", "size"), sprzedaz=("wartosc_netto", "sum"), zwrot=("zwrot", "sum")
)
p["r"] = (T0 - p["ostatnia"].dt.normalize()).dt.days
p["m"] = p["sprzedaz"] - p["zwrot"]

wspolni = p.index.intersection(rfm.index)
print("okno od", okno["data_czas"].min(), "do", okno["data_czas"].max())
print("czlonkowie pandas:", len(p), "rfm:", len(rfm), "wspolni:", len(wspolni))
print("rozne R:", int((p.loc[wspolni, "r"] != rfm.loc[wspolni, "r_dni"]).sum()))
print("rozne F:", int((p.loc[wspolni, "f"] != rfm.loc[wspolni, "f_transakcje"]).sum()))
roznica_m = (p.loc[wspolni, "m"] - rfm.loc[wspolni, "m_netto_pln"]).abs()
print("|dM| > 0,01 PLN:", int((roznica_m > 0.01).sum()), " max |dM|:", round(float(roznica_m.max()), 6))
print("suma F pandas:", int(p["f"].sum()), " rfm:", int(rfm["f_transakcje"].sum()))
print("suma M pandas:", round(float(p["m"].sum()), 2), " rfm:", round(float(rfm["m_netto_pln"].sum()), 2))
```

### Zapytanie 9 (tabela 9)

```sql
-- Sprawdzian 2: zakresy i integralność tabeli rfm
WITH r AS (SELECT * FROM rfm WHERE t0 = DATE '2026-09-30'),
osobno AS (
    SELECT count(DISTINCT id_czlonka) AS czlonkowie
    FROM sprzedaz_transakcje
    WHERE data_czas::DATE BETWEEN DATE '2024-10-01' AND DATE '2026-09-30'
)
SELECT count(*) AS wiersze,
       count(DISTINCT id_czlonka) AS rozni_czlonkowie,
       any_value(o.czlonkowie) AS czlonkowie_z_transakcja_liczeni_osobno,
       min(r_dni) AS r_min, max(r_dni) AS r_max,
       min(f_transakcje) AS f_min,
       min(m_netto_pln) AS m_min,
       count(*) FILTER (WHERE m_netto_pln > sprzedaz_netto_pln + 0.005) AS m_ponad_sprzedaz,
       count(*) FILTER (WHERE id_czlonka NOT IN (SELECT id_czlonka FROM club_czlonkowie)) AS spoza_club,
       count(*) FILTER (WHERE m_netto_pln = 0) AS m_rowne_zero
FROM r
CROSS JOIN osobno o
```

### Zapytanie 10 (tabela 10)

```sql
-- Sprawdzian 4: średnia F ze wszystkimi kontami i bez 84 kart salonowych
WITH r AS (
    SELECT r.f_transakcje, c.typ_karty
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30'
)
SELECT count(*) FILTER (WHERE typ_karty = 'salonowa') AS karty_salonowe,
       round(avg(f_transakcje), 3) AS f_srednia_wszystkie,
       round(avg(f_transakcje) FILTER (WHERE typ_karty <> 'salonowa'), 3) AS f_srednia_bez_salonowych,
       round(100 * (avg(f_transakcje) / avg(f_transakcje) FILTER (WHERE typ_karty <> 'salonowa') - 1), 1) AS zmiana_pct,
       median(f_transakcje) AS f_mediana_wszystkie,
       median(f_transakcje) FILTER (WHERE typ_karty <> 'salonowa') AS f_mediana_bez_salonowych
FROM r
```

### Kod 11-14 (Segmentacja v1)

Model: `api/api/ai/segmentacja/versions/v1_rfm_surowe/model.py`. Rdzeń to jedna linia,
`KMeans(n_clusters=5, random_state=ziarno).fit(cechy[["r_dni", "f_transakcje", "m_netto_pln"]])`, bez skalowania.
Kontrakt, który wersja spełnia, opisuje `api/api/ai/segmentacja/base.py`. Ocena, czyli silhouette, liczebności, średnie
i sprawdziany 6-10, leży w `api/api/ai/segmentacja/evals/ocena.py`. Wyniki zapisuje do
`api/api/ai/segmentacja/evals/wyniki_v1_rfm_surowe.json`. Uruchomienie z katalogu głównego (ok. 1 min; tabela `rfm` dla
t0 musi już być w bazie):

```bash
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena --wersja v1_rfm_surowe --t0 2026-09-30
```

Skąd w pliku wyników są liczby z poszczególnych tabel:

| Tabela | Pole w `wyniki_v1_rfm_surowe.json` |
|---|---|
| 11 | `klastry` (`czlonkowie`, `udzial_pct`, `r_srednia`, `f_srednia`, `m_srednia`, `m_min`, `m_max`, `karty_*`) |
| 12 | `silhouette`, `silhouette_losowe` (20 wartości), `sprawdziany.10_silhouette_inne_probki` |
| 13 | `rozrzut_cech`, `sprawdziany.7_nie_tylko_m.ari_z_kmeans_tylko_na_m` |
| 14 | `sprawdziany.8_stabilnosc` (`ari_inne_ziarna`, `podzialy_innych_ziaren`, `liczebnosci_wersji`, `ari_polowa_czlonkow`) |

Testy wersji i oceny na małych danych: `api/tests/test_segmentacja_v1_rfm_surowe.py`.
