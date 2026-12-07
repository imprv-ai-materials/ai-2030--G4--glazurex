# C1: RFM członków Glazurex Club na dzień 2026-09-30

Data raportu: 2026-12-07 · Wersja: RFM dla t0 = 2026-09-30, tabela `konta_techniczne`, Segmentacja v1
(`versions/v1_rfm_surowe`) i Segmentacja v2 (`versions/v1_rfm_log`) · Stan danych: eksport z 2026-09-30

## Wnioski

Tabela `rfm` obejmuje 214 000 członków Club z zakupem od 2024-10-01 do 2026-09-30 (mediany: ostatni zakup 161 dni przed
t0, 3 zakupy, 1 521,58 zł netto po zwrotach) i przeszła niezależne przeliczenie w pandas, ale M zakupów z ostatnich 20
dni jest zawyżone, bo zwroty zgłasza się do 20 dni po zakupie, co dotyczy 25 009 członków (11,69%). Konta
z największym F i M to nie klienci, tylko kasy salonów: cała pierwsza dwudziestka według F i według M (37 kont) to
karty salonowe, a każda z 84 takich kart (po dwie na każdy z 42 salonów) kupuje wyłącznie w swoim salonie, w 487-568
dniach z 730, w najbardziej ruchliwym dniu 7-14 razy, a dwie karty jednego salonu robią razem 12,61-22,03% jego
transakcji Club; reguła oparta
tylko na zachowaniu wskazuje w oknie dokładnie te 84 karty, a najwięksi kupujący spoza nich mają najwyżej 3 transakcje
dziennie i 123 dni z zakupem (oba sprawdziany nie obaliły). Karty salonowe odłożyliśmy do tabeli `konta_techniczne`;
zbierają one punkty za opinie (razem 2 146 600 punktów, czyli 107 330,00 zł, bez żadnej wymiany), a jedna z nich, karta
salonu S18, dostała 125 takich operacji przez aplikację i e-sklep, czyli poza salonem, co warto przekazać zespołowi
ryzyka. Segmentacja v1 dzieliła w praktyce według samego M (ARI 0,984) i miała trzy klastry po 42-62 konta, a
Segmentacja v2 (log1p na F i M, standaryzacja, bez kont technicznych, k = 5) daje pięć grup liczących od 1,93% do
28,22% członków, korzysta ze wszystkich trzech cech (zgodność z podziałem według jednej cechy najwyżej 0,211 ARI) i ma
silhouette 0,307 wobec najwyżej −0,006 dla losowego podziału; samo silhouette nie rozstrzyga między wersjami, bo każda
wygrywa w swojej przestrzeni (w surowych jednostkach v1 0,726, v2 −0,102; po przekształceniu v1 0,156, v2 0,307).
Dwa sprawdziany obaliły jednak trwałość v2 (inne ziarno daje podział zgodny tylko w 0,481-0,961 ARI, model sprzed roku
w 0,491), a łokieć i obie miary wskazują raczej k = 4 (silhouette 0,357, Davies-Bouldin 0,859), więc dla Glazurexu v2
to rozsądny opis klientów na dziś (częsti kupujący, w dużej części wykonawcy; okazjonalni z większym i z mniejszym
koszykiem; uśpieni; ci, którzy prawie wszystko zwrócili), ale jeszcze nie podstawa kampanii: następna wersja powinna
sprawdzić k = 4 i więcej startów k-means, a karty salonowe trzeba wyjąć z wysyłek Mailo (45 z nich dostało 1 654 maile
w III kwartale 2026).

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
segmentacja. Segmentacje na niej opisują tabele 11-14 (v1) i 21-25 (v2), konta techniczne tabele 15-20, a każda
wersja ma wiersz w `evals/porownanie.md`.
Mediana i p99 (99. percentyl) są liczone z interpolacją liniową (`median`, `quantile_cont`), więc dla R i F mogą wyjść
ułamkowe.

### Tabela 1. Sprawdziany

Próg w sprawdzianach 1, 2, 4 i 5 zapisałem przed ich uruchomieniem. Przy sprawdzianie 5 wiedziałem już z rozpoznania
danych, że zwroty zgłasza się do 20 dni po zakupie. Próg sprawdzianu 3 zapisałem dopiero po tym, jak w rozpoznaniu
danych zobaczyłem, że karty salonowe mają średnio około 1 400 transakcji, i po podglądzie pięciu pierwszych wierszy
tabeli, więc ten sprawdzian jest słabszy. Sprawdziany 6-10 dotyczą Segmentacji v1. Ich hipotezy i progi zapisałem
w opisie `api/api/ai/segmentacja/evals/ocena.py` przed pierwszym uruchomieniem. Po pierwszym uruchomieniu dopisałem do
wyniku tylko liczebności i silhouette podziałów z innymi ziarnami (tabela 14), a progi zostały bez zmian. Sprawdziany
11 i 12 dotyczą kont technicznych. Ich progi zapisałem przed policzeniem statystyk dziennych, ale znałem już F kart
salonowych i dzienne maksima pierwszej dziesiątki (tabela 4), więc próg 5 transakcji dziennie nie jest ślepy. Sprawdziany
13-19 dotyczą Segmentacji v2. Ich hipotezy i progi zapisałem w opisie `api/api/ai/segmentacja/evals/porownanie.py`
przed pierwszym uruchomieniem. Sprawdzian 18 nie obalił tylko na granicy: Davies-Bouldin dla k = 5 jest dokładnie
medianą z k = 2..10, a nie powyżej niej.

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
| 11 | Konta techniczne, czyli konta kupujące jak kasa, to dokładnie karty salonowe | reguła niezależna od typu karty: co najmniej 5 transakcji jednego dnia albo zakupy w co najmniej 365 dniach okna (tabela 15) | choć jedna karta innego typu spełnia regułę albo choć jedna karta salonowa jej nie spełnia | w oknie: 84 z 84 kart salonowych, 0 kart standard, 0 kart wykonawcy; na całej historii reguła wskazuje jeszcze 1 kartę standard spoza okna (tabela 20) | nie obalił |
| 12 | Najwięksi kupujący spoza kart salonowych to klienci | pierwsza dwudziestka według F i według M bez kart salonowych, razem 29 kont (tabela 18) | choć jedno konto z co najmniej 5 transakcjami jednego dnia albo z zakupami w co najmniej 365 dniach | najwięcej 3 transakcje jednego dnia, najwięcej 123 dni z zakupem | nie obalił |
| 13 | Segmentacja v2 znajduje strukturę lepszą niż losowy podział | silhouette w przestrzeni v2 tej samej próbki z etykietami losowo przemieszanymi, 20 razy (tabela 25) | silhouette v2 nie wyższe niż najwyższe z losowych | 0,307 wobec najwyżej −0,006 | nie obalił |
| 14 | v2 nie dzieli według jednej cechy, tak jak v1 dzieliła według M | k-means z k = 5 osobno na R, log1p(F) i log1p(M) po standaryzacji, ARI z v2 (tabela 25) | którekolwiek ARI co najmniej 0,9 | 0,206 / 0,160 / 0,211 | nie obalił |
| 15 | Podział v2 nie zależy od ziarna ani od tego, na których członkach się uczył | ziarna 1-5 i uczenie na losowej połowie członków, ARI z v2 (tabela 24) | którekolwiek ARI poniżej 0,8 | ziarna 1-5: 0,533 / 0,481 / 0,481 / 0,898 / 0,961; połowa członków: 0,509 | obalił |
| 16 | Każdy klaster v2 to grupa, do której marketing może osobno mówić | liczebności klastrów (tabela 21) | którykolwiek klaster poniżej 1% członków zbioru oceny | najmniejszy klaster: 4 120 członków, 1,93% | nie obalił |
| 17 | Silhouette v2 nie zależy od wylosowanej próbki | silhouette na próbkach z ziarnami 1 i 2 (tabela 25) | różnica od wyniku głównego większa niż 0,05 | 0,307 i 0,309, największa różnica 0,001 | nie obalił |
| 18 | k = 5, wybrane z góry, wypada nie gorzej niż typowe k z zakresu 2-10 | silhouette i Davies-Bouldin dla k = 2..10 (tabela 22) | silhouette dla k = 5 poniżej mediany i jednocześnie Davies-Bouldin powyżej mediany | silhouette 0,307 poniżej mediany 0,314; Davies-Bouldin 0,999 równy medianie; najlepsze na obu miarach jest k = 4 | nie obalił (na granicy) |
| 19 | Segmenty v2 są trwałe w czasie (podział czasowy) | v2 nauczona na migawce 2025-09-30 (213 972 członków, własna standaryzacja) przypisuje członków z 2026-09-30; ARI z v2 nauczoną na 2026-09-30 (tabela 24) | ARI poniżej 0,8 | 0,491 | obalił |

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

### Konta z największym F i M: czy to klienci?

Sprawdzamy, kim są konta na szczycie obu rankingów: jaki mają typ karty w `club_czlonkowie`, w ilu salonach kupują
i ile transakcji robią dziennie. Wszystkie liczby w tabelach 15-18 dotyczą okna 2024-10-01..2026-09-30 (730 dni).

### Tabela 15. Zachowanie kont według typu karty

„Spełnia regułę kasy” oznacza co najmniej 5 transakcji jednego dnia albo zakupy w co najmniej 365 dniach okna.

| Typ karty | Konta z zakupem | F min.-maks. | Najwięcej transakcji w jednym dniu: mediana / min. / maks. | Dni z zakupem min.-maks. | Transakcji na dzień z zakupem, maks. | Salony, maks. | Spełnia regułę kasy |
|---|---|---|---|---|---|---|---|
| salonowa | 84 | 1 136-1 738 | 9 / 7 / 14 | 487-568 | 3,11 | 1 | 84 |
| standard | 193 803 | 1-138 | 1 / 1 / 4 | 1-123 | 4,00 | 6 | 0 |
| wykonawca | 20 113 | 1-135 | 1 / 1 / 3 | 1-119 | 3,00 | 6 | 0 |

Najbardziej aktywna karta standard robi do 4 transakcji jednego dnia, więc próg 5 leży blisko tej wartości. Druga część
reguły rozdziela jednak obie grupy z dużym zapasem: karta salonowa ma co najmniej 487 dni z zakupem, a karta innego
typu najwyżej 123.

### Tabela 16. Pierwsza dwudziestka według F i pierwsza dwudziestka według M razem

| Co | Wartość |
|---|---|
| Konta w obu dwudziestkach razem (bez powtórzeń) | 37 |
| W tym karty salonowe | 37 |
| Konta, które są w obu dwudziestkach naraz | 3 |
| Salony, w których kupuje jedno konto (maks.) | 1 |
| Udział zamówień e-sklepu (maks.) | 0,0% |
| Dni z zakupem (min.-maks.) | 498-568 |
| Najwięcej transakcji w jednym dniu (min.-maks.) | 7-14 |
| Średnio transakcji na dzień z zakupem (min.-maks.) | 2,33-3,11 |
| F (min.-maks.) | 1 158-1 738 |
| M, zł (min.-maks.) | 308 755,14-759 486,19 |

### Tabela 17. Dziesięć kont z największym M

Dziesięć kont z największym F pokazuje tabela 4. Tu, tak jak tam, każde konto to karta salonowa.

| Miejsce M | Miejsce F | Członek | Typ karty | Salon macierzysty | R | F | M, zł | Salony | Zamówienia e-sklepu | Dni z zakupem | Najwięcej w dniu | Transakcji na dzień z zakupem |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 4 | C0093920 | salonowa | S12 | 0 | 1 686 | 759 486,19 | 1 | 0 | 558 | 10 | 3,02 |
| 2 | 21 | C0312905 | salonowa | S34 | 0 | 1 511 | 752 771,96 | 1 | 0 | 556 | 8 | 2,72 |
| 3 | 83 | C0091497 | salonowa | S12 | 1 | 1 158 | 744 323,32 | 1 | 0 | 498 | 10 | 2,33 |
| 4 | 67 | C0278057 | salonowa | S30 | 0 | 1 299 | 740 916,13 | 1 | 0 | 530 | 9 | 2,45 |
| 5 | 41 | C0130419 | salonowa | S15 | 0 | 1 411 | 731 798,76 | 1 | 0 | 540 | 8 | 2,61 |
| 6 | 73 | C0226759 | salonowa | S27 | 0 | 1 232 | 728 672,31 | 1 | 0 | 529 | 9 | 2,33 |
| 7 | 72 | C0003896 | salonowa | S02 | 0 | 1 233 | 728 308,42 | 1 | 0 | 518 | 7 | 2,38 |
| 8 | 45 | C0176655 | salonowa | S20 | 0 | 1 384 | 717 482,22 | 1 | 0 | 543 | 9 | 2,55 |
| 9 | 66 | C0216554 | salonowa | S25 | 0 | 1 304 | 712 400,20 | 1 | 0 | 522 | 8 | 2,50 |
| 10 | 79 | C0335734 | salonowa | S36 | 1 | 1 200 | 702 226,76 | 1 | 0 | 498 | 7 | 2,41 |

### Tabela 18. Najwięksi kupujący po wyłączeniu kart salonowych

Pierwsza dwudziestka według F i pierwsza dwudziestka według M, liczone już bez kart salonowych.

| Co | Wartość |
|---|---|
| Konta w obu dwudziestkach razem (bez powtórzeń) | 29 |
| Karty wykonawcy / karty standard | 17 / 12 |
| Najwięcej transakcji w jednym dniu (maks.) | 3 |
| Dni z zakupem (maks.) | 123 |
| F (min.-maks.) | 21-138 |
| M, zł (min.-maks.) | 107 477,82-296 974,83 |
| Spełnia regułę kasy | 0 |

To są klienci, a nie kasy: kupują najwyżej 3 razy dziennie i w najwyżej 123 dniach z 730. Częściej niż inni mają kartę
wykonawcy.

### Tabela 19. Karty salonowe: gdzie kupują i skąd mają punkty

Saldo punktów to stan na 2026-09-30, czyli na t0. Operacje punktowe są w danych od 2024-01-01.

| Co | Wartość |
|---|---|
| Transakcje kart salonowych w oknie | 118 614 |
| W tym w salonie macierzystym karty | 118 614 |
| Udział obu kart salonu w transakcjach Club tego salonu: min. / mediana / maks. | 12,61% / 15,99% / 22,03% |
| Karty, których saldo równa się sumie ich operacji punktowych | 84 z 84 |
| Operacje punktowe kart salonowych | 10 733 |
| W tym opinie / wymiany punktów | 10 733 / 0 |
| Punkty za jedną opinię | 200 |
| Pierwsza operacja punktowa karty salonowej | 2025-05-01 |
| Saldo: min. / mediana / maks. | 16 200 / 25 800 / 32 800 |
| Saldo wszystkich kart salonowych razem | 2 146 600 punktów = 107 330,00 zł |
| Karty z operacjami poza salonem | 1: C0164792, salon S18 |
| Operacje tej karty poza salonem | 104 w aplikacji i 21 w e-sklepie (2025-05-04 - 2026-09-30), z 1 urządzenia w każdym kanale |

Saldo karty salonowej składa się wyłącznie z punktów za opinie. Za zakupy karta punktów nie dostaje i żadnych punktów nie
wymieniła. Dokument mówi, że karta salonowa „nie zbiera punktów”, a w danych zbiera je za opinie. To pytanie do
właściciela programu. Opinie wystawiane z karty salonowej w aplikacji i w e-sklepie to sprawa dla zespołu ryzyka.

### Tabela 20. Tabela `konta_techniczne` w bazie

Reguła z `api/api/data_platform/konta_techniczne.sql`: karta salonowa albo zachowanie kasy, liczone na całej historii
sprzedaży od 2023-01-01 (dlatego liczby są większe niż w oknie z tabeli 15).

| Powód | Typ karty | Konta | Salony macierzyste | Transakcje min.-maks. | Dni z zakupem min.-maks. | Najwięcej w dniu min.-maks. | Salony, maks. | Zamówienia e-sklepu, maks. | Pierwszy / ostatni zakup | W `rfm` 2026-09-30 | W `rfm` 2025-09-30 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| karta salonowa i zachowanie kasy | salonowa | 84 | 42 | 1 909-2 927 | 846-972 | 7-14 | 1 | 0 | 2023-04-03 / 2026-09-30 | 84 | 84 |
| zachowanie kasy | standard | 1 | 0 | 5-5 | 1-1 | 5-5 | 1 | 0 | 2024-09-30 / 2024-09-30 | 0 | 1 |

Konto z drugiego wiersza (C0159410) zarejestrowało się 2024-09-30 i tego samego dnia zrobiło w salonie S10 pięć zakupów
między 14:57 a 19:43 (od 991,43 do 2 485,93 zł netto, 5-12 pozycji), a potem już nic nie kupiło. Wygląda raczej na
klienta, który robił zakupy do remontu, niż na kasę. Reguły nie zmieniałem, bo zapisałem ją przed sprawdzeniem, a konto
nie ma transakcji w oknie 2026 i nie wpływa na v2. Jest za to w migawce 2025-09-30 (sprawdzian 19), gdzie jako konto
techniczne nie bierze udziału w uczeniu. To 1 z 213 972 członków tej migawki.

**Czy to klienci?** Nie. Konta z największym F i M to 84 karty salonowe. Każda kupuje tylko w swoim salonie, nigdy
w e-sklepie, przez większość dni w roku i wiele razy dziennie, a dwie karty jednego salonu obsługują 12,61-22,03% jego
transakcji Club. Tak zachowuje się kasa, przy której sprzedawca nabija kartę salonu klientom bez własnej karty. Nie
jest to osoba, do której marketing może napisać. Najwięksi kupujący spoza kart salonowych to już klienci (tabela 18).
W Segmentacji v2 karty salonowe trafiają do tabeli `konta_techniczne` i nie biorą udziału w segmentacji.

### Segmentacja v2: log1p na F i M, standaryzacja, bez kont technicznych

**Co zrobiliśmy.** Katalog wersji to `versions/v1_rfm_log` (nazwa od prowadzącego), a wersja w tabelach porównań nazywa
się Segmentacja v2. F i M przechodzą przez log1p, czyli log(1 + x), co skraca ich długie ogony, a M = 0 daje 0. R
zostaje w dniach. Potem standaryzujemy wszystkie trzy cechy (średnia 0, odchylenie 1 na członkach bez kont
technicznych), żeby dzień, transakcja i złotówka ważyły tyle samo. Konta techniczne z tabeli `konta_techniczne` nie biorą
udziału w standaryzacji ani w k-means i dostają segment −1. Ustawienia k-means są domyślne w scikit-learn 1.9.1, k = 5,
ziarno 0. Uczymy na 213 916 członkach `rfm` z 2026-09-30, czyli na wszystkich oprócz 84 kont technicznych. Silhouette
liczymy na tej samej próbce 20 000 członków (ziarno 0), a Davies-Bouldina na wszystkich 213 916 członkach.

### Tabela 21. Segmentacja v2: klastry, liczebności i R, F, M

Klastry są ułożone od największego. Numer klastra nadał k-means i nic nie znaczy. Kolumna „Nasz opis” to tylko nasza
interpretacja liczb z wiersza, a nie sprawdzona etykieta ani persona z warsztatu.

| Klaster | Nasz opis | Członkowie | % członków | R, dni: średnia / mediana | F: średnia / mediana | M, zł: średnia / mediana | M min.-maks., zł | Karty wykonawcy | Karty standard |
|---|---|---|---|---|---|---|---|---|---|
| 4 | okazjonalni, większy koszyk | 60 363 | 28,22 | 156,3 / 144 | 2,90 / 3 | 3 746,16 / 2 619,03 | 962,92-77 037,17 | 639 | 59 724 |
| 0 | okazjonalni, mniejszy koszyk | 56 230 | 26,29 | 119,6 / 102 | 2,84 / 3 | 693,84 / 683,69 | 19,22-1 627,29 | 1 261 | 54 969 |
| 2 | uśpieni | 54 781 | 25,61 | 526,2 / 522 | 1,96 / 2 | 1 724,99 / 1 161,78 | 24,22-25 816,96 | 2 122 | 52 659 |
| 1 | częsti kupujący, w dużej części wykonawcy | 38 422 | 17,96 | 77,7 / 42,5 | 13,01 / 11 | 3 912,30 / 2 955,94 | 386,92-296 974,83 | 16 080 | 22 342 |
| 3 | prawie wszystko zwrócili | 4 120 | 1,93 | 364,6 / 365 | 1,14 / 1 | 0,34 / 0,00 | 0,00-33,04 | 11 | 4 109 |

Klaster 3 zawdzięcza swoje istnienie logarytmowi: log1p(0) = 0 leży daleko od typowego log1p(M), więc członkowie, którzy
zwrócili wszystko, tworzą osobną grupę. Tabela 9 pokazuje 4 052 członków z M = 0.

### Tabela 22. Łokieć, silhouette i Davies-Bouldin dla k od 2 do 10 (przestrzeń v2)

Inercja to suma kwadratów odległości członków od środków ich klastrów. Zawsze spada, gdy rośnie k, a „łokieć” to
miejsce, w którym dalsze spadki wyraźnie maleją. Silhouette: wyżej lepiej. Davies-Bouldin: niżej lepiej.

| k | Inercja | Silhouette | Davies-Bouldin | Najmniejszy klaster |
|---|---|---|---|---|
| 2 | 422 865,62 | 0,332 | 1,215 | 90 358 |
| 3 | 315 509,77 | 0,328 | 1,092 | 42 956 |
| 4 | 224 585,75 | 0,357 | 0,859 | 4 172 |
| 5 | 189 425,44 | 0,307 | 0,999 | 4 120 |
| 6 | 161 452,01 | 0,298 | 1,025 | 4 093 |
| 7 | 137 277,49 | 0,307 | 0,997 | 4 075 |
| 8 | 124 315,10 | 0,314 | 0,974 | 4 069 |
| 9 | 113 014,87 | 0,309 | 1,007 | 4 065 |
| 10 | 102 858,05 | 0,316 | 0,962 | 4 063 |

Do k = 4 inercja spada mocno, a dalej wyraźnie wolniej. k = 4 ma też najwyższe silhouette i najniższy Davies-Bouldin
z całego zakresu. Wszystkie trzy miary wskazują więc raczej k = 4 niż zadane k = 5.

### Tabela 23. Porównanie Segmentacji v1 i v2 na wspólnym zbiorze oceny

Wspólny zbiór oceny to 213 916 członków `rfm` z 2026-09-30 bez 84 kont technicznych. Każdą wersję mierzymy w obu
przestrzeniach: surowej (R, F, M w swoich jednostkach, przestrzeń v1) i `log_std` (R, log1p(F), log1p(M) po
standaryzacji, przestrzeń v2). v1 uczy się, tak jak w swojej definicji, na wszystkich 214 000 członkach, a tu oceniamy
tylko jej przypisania członków ze wspólnego zbioru. Tę samą tabelę generuje kod w
`api/api/ai/segmentacja/evals/porownanie.md`.

| Wersja | Cechy | Zbiór oceny | Silhouette, surowe | Silhouette, log_std | Davies-Bouldin, surowe | Davies-Bouldin, log_std | Liczebności klastrów od największego |
|---|---|---|---|---|---|---|---|
| Segmentacja v1 (`v1_rfm_surowe`) | R, F, M bez skalowania | własny: 214 000 członków | 0,727 | – | – | – | 191 173 / 22 678 / 62 / 45 / 42 |
| Segmentacja v1 (`v1_rfm_surowe`) | R, F, M bez skalowania | wspólny | 0,726 | 0,156 | 0,466 | 1,499 | 191 173 / 22 678 / 62 / 3 |
| Segmentacja v2 (`v1_rfm_log`) | R, log1p(F), log1p(M), standaryzacja | wspólny | −0,102 | 0,307 | 10,313 | 0,999 | 60 363 / 56 230 / 54 781 / 38 422 / 4 120 |

Na wspólnym zbiorze v1 ma tylko 4 niepuste klastry, bo jej piąty klaster składał się wyłącznie z kart salonowych,
a jeden z czterech pozostałych ma 3 członków. Każda wersja wygrywa w przestrzeni, w której się uczyła, więc silhouette
i Davies-Bouldin nie rozstrzygają, która jest lepsza. O przewadze v2 świadczą sprawdziany: v2 korzysta ze wszystkich
trzech cech (14) i nie ma klastrów poniżej 1% członków (16), a v1 obaliła oba odpowiedniki (7 i 9).

### Tabela 24. Stabilność Segmentacji v2: inne ziarna, inna próbka ucząca, rok wcześniej

ARI porównuje podział z v2 (1 to te same grupy, 0 to zgodność przypadkowa). Silhouette liczymy w przestrzeni v2 na tej
samej próbce co v2.

| Wariant | ARI z v2 | Liczebności klastrów od największego | Silhouette |
|---|---|---|---|
| v2 (ziarno 0) | 1 | 60 363 / 56 230 / 54 781 / 38 422 / 4 120 | 0,307 |
| ziarno 1 | 0,533 | 76 464 / 56 839 / 50 626 / 25 861 / 4 126 | 0,312 |
| ziarno 2 | 0,481 | 96 963 / 41 411 / 40 007 / 31 422 / 4 113 | 0,313 |
| ziarno 3 | 0,481 | 96 981 / 41 418 / 39 993 / 31 411 / 4 113 | 0,313 |
| ziarno 4 | 0,898 | 64 451 / 55 002 / 51 901 / 38 444 / 4 118 | 0,306 |
| ziarno 5 | 0,961 | 62 010 / 54 953 / 54 029 / 38 803 / 4 121 | 0,307 |
| ziarno 0, uczona na losowej połowie członków | 0,509 | – | – |
| ziarno 0, uczona na migawce 2025-09-30 (213 972 członków) | 0,491 | – | – |

Różne ziarna dają podziały o niemal tym samym silhouette (0,306-0,313), ale o różnych granicach między klastrami.
Wygląda więc na to, że dane nie mają pięciu wyraźnie oddzielonych grup, a k-means z jednym startem (`n_init='auto'`)
za każdym razem wybiera inny z kilku równie dobrych podziałów. W każdym wariancie powtarza się tylko mały klaster
liczący 4 113-4 126 członków.

### Tabela 25. Segmentacja v2: szczegóły sprawdzianów 13, 14 i 17

| Co | Wartość |
|---|---|
| Silhouette v2 (przestrzeń v2, próbka 20 000, ziarno 0) | 0,307 |
| Davies-Bouldin v2 (przestrzeń v2, 213 916 członków) | 0,999 |
| Silhouette losowego podziału o tych samych liczebnościach, 20 permutacji: najwyższe / najniższe | −0,006 / −0,026 |
| ARI v2 z k-means (k = 5) na samym R / samym log1p(F) / samym log1p(M) | 0,206 / 0,160 / 0,211 |
| Silhouette v2 na próbkach z ziarnami 1 i 2 | 0,307 i 0,309 |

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

Tabela 1 zbiera wyniki tabel 4-25 i nie ma własnego zapytania.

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

### Konta techniczne (tabele 15-20)

Tabela `konta_techniczne`: zapytanie `api/api/data_platform/konta_techniczne.sql`, zapis
`api/api/data_platform/konta_techniczne.py`, testy `api/tests/test_konta_techniczne.py`. Uruchomienie z katalogu
głównego (po budowie bazy, bo budowa od zera usuwa tabelę):

```bash
PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
```

### Zapytanie 15 (tabela 15)

```sql
-- Zachowanie kont w oknie 2024-10-01..2026-09-30 według typu karty: transakcje dziennie, dni z zakupem, salony
WITH t AS (
    SELECT t.id_czlonka, t.data_czas::DATE AS dzien, t.kanal, t.id_salonu
    FROM sprzedaz_transakcje t
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
),
na_dzien AS (
    SELECT id_czlonka, dzien, count(*) AS transakcje FROM t GROUP BY ALL
),
konto AS (
    SELECT d.id_czlonka,
           count(*) AS dni_z_zakupem,
           sum(d.transakcje) AS transakcje,
           max(d.transakcje) AS najwiecej_w_dniu,
           (SELECT count(DISTINCT x.id_salonu) FROM t x WHERE x.id_czlonka = d.id_czlonka) AS salony
    FROM na_dzien d
    GROUP BY d.id_czlonka
)
SELECT c.typ_karty,
       count(*) AS konta,
       max(k.transakcje) AS f_maks,
       min(k.transakcje) AS f_min,
       median(k.najwiecej_w_dniu) AS najwiecej_w_dniu_mediana,
       max(k.najwiecej_w_dniu) AS najwiecej_w_dniu_maks,
       min(k.najwiecej_w_dniu) AS najwiecej_w_dniu_min,
       max(k.dni_z_zakupem) AS dni_z_zakupem_maks,
       min(k.dni_z_zakupem) AS dni_z_zakupem_min,
       round(max(k.transakcje / k.dni_z_zakupem), 2) AS transakcji_na_dzien_z_zakupem_maks,
       max(k.salony) AS salony_maks,
       count(*) FILTER (WHERE k.najwiecej_w_dniu >= 5 OR k.dni_z_zakupem >= 365) AS spelnia_regule_kasy
FROM konto k
JOIN club_czlonkowie c USING (id_czlonka)
GROUP BY c.typ_karty
ORDER BY c.typ_karty
```

### Zapytanie 16 (tabela 16)

```sql
-- Pierwsza dwudziestka według F i pierwsza dwudziestka według M (t0 = 2026-09-30) razem: kim są te konta
WITH r AS (
    SELECT r.*, c.typ_karty,
           row_number() OVER (ORDER BY r.f_transakcje DESC, r.id_czlonka) AS miejsce_f,
           row_number() OVER (ORDER BY r.m_netto_pln DESC, r.id_czlonka) AS miejsce_m
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30'
),
wybrane AS (SELECT * FROM r WHERE miejsce_f <= 20 OR miejsce_m <= 20),
t AS (
    SELECT t.id_czlonka, t.data_czas::DATE AS dzien, t.kanal, t.id_salonu
    FROM sprzedaz_transakcje t
    JOIN wybrane w USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
),
na_dzien AS (SELECT id_czlonka, dzien, count(*) AS transakcje FROM t GROUP BY ALL),
konto AS (
    SELECT d.id_czlonka, count(*) AS dni_z_zakupem, max(d.transakcje) AS najwiecej_w_dniu,
           sum(d.transakcje) / count(*) AS transakcji_na_dzien_z_zakupem
    FROM na_dzien d GROUP BY d.id_czlonka
),
miejsca AS (
    SELECT id_czlonka, count(DISTINCT id_salonu) AS salony, avg((kanal = 'e-sklep')::INT) AS e_sklep
    FROM t GROUP BY id_czlonka
)
SELECT count(*) AS konta,
       count(*) FILTER (WHERE w.typ_karty = 'salonowa') AS karty_salonowe,
       count(*) FILTER (WHERE w.miejsce_f <= 20 AND w.miejsce_m <= 20) AS w_obu_rankingach,
       max(m.salony) AS salony_maks,
       round(100 * max(m.e_sklep), 1) AS e_sklep_maks_pct,
       min(k.dni_z_zakupem) AS dni_z_zakupem_min, max(k.dni_z_zakupem) AS dni_z_zakupem_maks,
       min(k.najwiecej_w_dniu) AS najwiecej_w_dniu_min, max(k.najwiecej_w_dniu) AS najwiecej_w_dniu_maks,
       round(min(k.transakcji_na_dzien_z_zakupem), 2) AS na_dzien_z_zakupem_min,
       round(max(k.transakcji_na_dzien_z_zakupem), 2) AS na_dzien_z_zakupem_maks,
       min(w.f_transakcje) AS f_min, max(w.f_transakcje) AS f_maks,
       min(w.m_netto_pln) AS m_min, max(w.m_netto_pln) AS m_maks
FROM wybrane w
JOIN konto k USING (id_czlonka)
JOIN miejsca m USING (id_czlonka)
```

### Zapytanie 17 (tabela 17)

```sql
-- Dziesięć kont z największym M (t0 = 2026-09-30)
WITH r AS (
    SELECT r.*, c.typ_karty, c.id_salonu_macierzystego,
           row_number() OVER (ORDER BY r.m_netto_pln DESC, r.id_czlonka) AS miejsce_m,
           row_number() OVER (ORDER BY r.f_transakcje DESC, r.id_czlonka) AS miejsce_f
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30'
),
dziesiec AS (SELECT * FROM r WHERE miejsce_m <= 10),
na_dzien AS (
    SELECT t.id_czlonka, t.data_czas::DATE AS dzien, count(*) AS transakcje,
           count(DISTINCT t.id_salonu) AS salony, count(*) FILTER (WHERE t.kanal = 'e-sklep') AS e_sklep
    FROM sprzedaz_transakcje t
    JOIN dziesiec d USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
    GROUP BY ALL
),
konto AS (
    SELECT id_czlonka, count(*) AS dni_z_zakupem, max(transakcje) AS najwiecej_w_dniu,
           round(sum(transakcje) / count(*), 2) AS transakcji_na_dzien_z_zakupem, sum(e_sklep) AS zamowienia_esklep
    FROM na_dzien GROUP BY id_czlonka
),
salony AS (
    SELECT t.id_czlonka, count(DISTINCT t.id_salonu) AS salony
    FROM sprzedaz_transakcje t JOIN dziesiec d USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
    GROUP BY 1
)
SELECT d.miejsce_m, d.miejsce_f, d.id_czlonka, d.typ_karty, d.id_salonu_macierzystego AS salon_macierzysty,
       d.r_dni, d.f_transakcje, d.m_netto_pln, s.salony, k.zamowienia_esklep, k.dni_z_zakupem,
       k.najwiecej_w_dniu, k.transakcji_na_dzien_z_zakupem
FROM dziesiec d
JOIN konto k USING (id_czlonka)
JOIN salony s USING (id_czlonka)
ORDER BY d.miejsce_m
```

### Zapytanie 18 (tabela 18)

```sql
-- Pierwsza dwudziestka według F i według M po wyłączeniu kart salonowych: czy zachowują się jak klienci
WITH r AS (
    SELECT r.*, c.typ_karty,
           row_number() OVER (ORDER BY r.f_transakcje DESC, r.id_czlonka) AS miejsce_f,
           row_number() OVER (ORDER BY r.m_netto_pln DESC, r.id_czlonka) AS miejsce_m
    FROM rfm r
    JOIN club_czlonkowie c USING (id_czlonka)
    WHERE r.t0 = DATE '2026-09-30' AND c.typ_karty <> 'salonowa'
),
wybrane AS (SELECT * FROM r WHERE miejsce_f <= 20 OR miejsce_m <= 20),
na_dzien AS (
    SELECT t.id_czlonka, t.data_czas::DATE AS dzien, count(*) AS transakcje,
           count(DISTINCT t.id_salonu) AS salony_w_dniu
    FROM sprzedaz_transakcje t
    JOIN wybrane w USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
    GROUP BY ALL
),
konto AS (
    SELECT id_czlonka, count(*) AS dni_z_zakupem, max(transakcje) AS najwiecej_w_dniu FROM na_dzien GROUP BY 1
)
SELECT count(*) AS konta,
       count(*) FILTER (WHERE w.miejsce_f <= 20) AS z_rankingu_f,
       count(*) FILTER (WHERE w.miejsce_m <= 20) AS z_rankingu_m,
       count(*) FILTER (WHERE w.typ_karty = 'wykonawca') AS karty_wykonawcy,
       count(*) FILTER (WHERE w.typ_karty = 'standard') AS karty_standard,
       max(k.najwiecej_w_dniu) AS najwiecej_w_dniu_maks,
       max(k.dni_z_zakupem) AS dni_z_zakupem_maks,
       min(w.f_transakcje) AS f_min, max(w.f_transakcje) AS f_maks,
       min(w.m_netto_pln) AS m_min, max(w.m_netto_pln) AS m_maks,
       count(*) FILTER (WHERE k.najwiecej_w_dniu >= 5 OR k.dni_z_zakupem >= 365) AS spelnia_regule_kasy
FROM wybrane w
JOIN konto k USING (id_czlonka)
```

### Zapytania 19a-19c (tabela 19: salon, punkty, karta z operacjami poza salonem)

```sql
-- Karty salonowe a punkty i udział w transakcjach Club ich salonu (okno 2024-10-01..2026-09-30)
WITH salonowe AS (
    SELECT id_czlonka, id_salonu_macierzystego, punkty_saldo FROM club_czlonkowie WHERE typ_karty = 'salonowa'
),
punkty AS (
    SELECT count(*) AS operacje_punktowe_kart_salonowych
    FROM club_punkty_operacje p JOIN salonowe s USING (id_czlonka)
),
salon AS (
    SELECT t.id_salonu,
           count(*) AS transakcje_club_w_salonie,
           count(*) FILTER (WHERE s.id_czlonka IS NOT NULL) AS na_kartach_salonowych
    FROM sprzedaz_transakcje t
    LEFT JOIN salonowe s USING (id_czlonka)
    WHERE t.kanal = 'salon' AND t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
    GROUP BY t.id_salonu
),
zgodnosc AS (
    SELECT count(*) AS transakcje_kart_salonowych,
           count(*) FILTER (WHERE t.id_salonu = s.id_salonu_macierzystego) AS w_salonie_macierzystym
    FROM sprzedaz_transakcje t JOIN salonowe s USING (id_czlonka)
    WHERE t.data_czas >= TIMESTAMP '2024-10-01' AND t.data_czas < TIMESTAMP '2026-10-01'
)
SELECT (SELECT max(punkty_saldo) FROM salonowe) AS saldo_punktow_maks,
       (SELECT operacje_punktowe_kart_salonowych FROM punkty) AS operacje_punktowe,
       z.transakcje_kart_salonowych, z.w_salonie_macierzystym,
       round(100 * min(s.na_kartach_salonowych / s.transakcje_club_w_salonie), 2) AS udzial_w_salonie_min_pct,
       round(100 * median(s.na_kartach_salonowych / s.transakcje_club_w_salonie), 2) AS udzial_w_salonie_mediana_pct,
       round(100 * max(s.na_kartach_salonowych / s.transakcje_club_w_salonie), 2) AS udzial_w_salonie_maks_pct
FROM salon s CROSS JOIN zgodnosc z
GROUP BY z.transakcje_kart_salonowych, z.w_salonie_macierzystym
```

```sql
-- Punkty kart salonowych: skąd się biorą (operacje punktowe od 2024-01-01; saldo to stan na 2026-09-30)
WITH salonowe AS (
    SELECT id_czlonka, id_salonu_macierzystego, punkty_saldo FROM club_czlonkowie WHERE typ_karty = 'salonowa'
),
operacje AS (
    SELECT s.id_czlonka,
           any_value(s.punkty_saldo) AS saldo,
           coalesce(sum(p.punkty), 0) AS suma_operacji,
           count(p.id_operacji) AS operacje,
           count(p.id_operacji) FILTER (WHERE p.typ = 'opinia') AS opinie,
           count(p.id_operacji) FILTER (WHERE p.typ = 'wymiana') AS wymiany,
           count(p.id_operacji) FILTER (WHERE p.kanal <> 'salon') AS operacje_poza_salonem
    FROM salonowe s
    LEFT JOIN club_punkty_operacje p USING (id_czlonka)
    GROUP BY s.id_czlonka
)
SELECT count(*) AS karty_salonowe,
       count(*) FILTER (WHERE saldo = suma_operacji) AS saldo_rowne_sumie_operacji,
       sum(operacje) AS operacje,
       sum(opinie) AS opinie,
       sum(wymiany) AS wymiany,
       (SELECT min(p.data_czas)::DATE FROM club_punkty_operacje p JOIN salonowe s USING (id_czlonka)) AS pierwsza_operacja,
       min(saldo) AS saldo_min, median(saldo) AS saldo_mediana, max(saldo) AS saldo_maks,
       sum(saldo) AS saldo_razem_pkt,
       round(sum(saldo) * 0.05, 2) AS saldo_razem_pln,
       count(*) FILTER (WHERE operacje_poza_salonem > 0) AS karty_z_operacjami_poza_salonem,
       max(operacje_poza_salonem) AS operacje_poza_salonem_maks,
       (SELECT min(abs(p.punkty)) FROM club_punkty_operacje p JOIN salonowe s USING (id_czlonka)) AS punkty_za_opinie_min,
       (SELECT max(abs(p.punkty)) FROM club_punkty_operacje p JOIN salonowe s USING (id_czlonka)) AS punkty_za_opinie_maks
FROM operacje
```

```sql
-- Karta salonowa z operacjami punktowymi poza salonem (aplikacja, e-sklep)
SELECT p.id_czlonka, c.id_salonu_macierzystego, p.kanal, count(*) AS opinie, count(DISTINCT p.id_urzadzenia) AS urzadzenia,
       min(p.data_czas)::DATE AS od, max(p.data_czas)::DATE AS "do"
FROM club_punkty_operacje p
JOIN club_czlonkowie c USING (id_czlonka)
WHERE c.typ_karty = 'salonowa'
  AND p.id_czlonka IN (SELECT id_czlonka FROM club_punkty_operacje WHERE kanal <> 'salon')
GROUP BY ALL
ORDER BY p.kanal
```

### Zapytania 20a-20b (tabela 20 i opis konta C0159410)

```sql
-- Zawartość tabeli konta_techniczne (cała historia sprzedaży od 2023-01-01) i obecność kont w migawkach rfm
SELECT k.powod, k.typ_karty,
       count(*) AS konta,
       count(DISTINCT k.id_salonu_macierzystego) AS salony_macierzyste,
       min(k.transakcje) AS transakcje_min, max(k.transakcje) AS transakcje_maks,
       min(k.dni_z_zakupem) AS dni_z_zakupem_min, max(k.dni_z_zakupem) AS dni_z_zakupem_maks,
       min(k.najwiecej_w_dniu) AS najwiecej_w_dniu_min, max(k.najwiecej_w_dniu) AS najwiecej_w_dniu_maks,
       max(k.salony) AS salony_maks, max(k.zamowienia_esklep) AS zamowienia_esklep_maks,
       min(k.pierwszy_zakup) AS pierwszy_zakup, max(k.ostatni_zakup) AS ostatni_zakup,
       count(r26.id_czlonka) AS w_rfm_2026_09_30,
       count(r25.id_czlonka) AS w_rfm_2025_09_30
FROM konta_techniczne k
LEFT JOIN rfm r26 ON r26.id_czlonka = k.id_czlonka AND r26.t0 = DATE '2026-09-30'
LEFT JOIN rfm r25 ON r25.id_czlonka = k.id_czlonka AND r25.t0 = DATE '2025-09-30'
GROUP BY ALL
ORDER BY konta DESC
```

```sql
-- Konto spoza kart salonowych, które reguła zachowania kasy wskazała na całej historii sprzedaży
SELECT k.id_czlonka, c.typ_karty, c.data_rejestracji, c.kanal_pozyskania, t.kanal, t.id_salonu,
       t.data_czas, t.wartosc_netto, t.liczba_pozycji
FROM konta_techniczne k
JOIN club_czlonkowie c USING (id_czlonka)
JOIN sprzedaz_transakcje t USING (id_czlonka)
WHERE k.powod = 'zachowanie kasy'
ORDER BY t.data_czas
```

### Kod 21-25 (Segmentacja v2 i porównanie wersji)

Model: `api/api/ai/segmentacja/versions/v1_rfm_log/model.py` (log1p na F i M, `StandardScaler`, `KMeans(n_clusters=5,
random_state=0)` na członkach bez kont technicznych, a konta techniczne dostają segment −1). Kontrakt w
`api/api/ai/segmentacja/base.py` ma teraz kolumnę `konto_techniczne` i segment `SEGMENT_POZA = -1`; v1 działa po
staremu. Ocena i porównanie: `api/api/ai/segmentacja/evals/porownanie.py`. Wyniki zapisuje do
`api/api/ai/segmentacja/evals/wyniki_v1_rfm_log.json` i generuje `api/api/ai/segmentacja/evals/porownanie.md`. Testy:
`api/tests/test_segmentacja_v1_rfm_log.py`. Uruchomienie z katalogu głównego (ok. 70 s):

```bash
PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
PYTHONPATH=api poetry run python -m api.ai.segmentacja.rfm --t0 2025-09-30      # migawka do sprawdzianu 19
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.porownanie --t0 2026-09-30
```

Dwa uruchomienia z rzędu dają pliki JSON różniące się na 14.-15. cyfrze znaczącej (wielowątkowe sumowanie w
scikit-learn). Wszystkie zaokrąglone liczby w tabelach są w obu uruchomieniach takie same.

Skąd w pliku wyników są liczby z poszczególnych tabel:

| Tabela | Pole w `wyniki_v1_rfm_log.json` |
|---|---|
| 21 | `v2.klastry` |
| 22 | `v2.lokiec` |
| 23 | `wersje` (`liczebnosci`, `miary.surowe`, `miary.log_std`); wiersz v1 na jej własnym zbiorze: `wyniki_v1_rfm_surowe.json` |
| 24 | `v2.sprawdziany.15_stabilnosc`, `v2.sprawdziany.19_trwalosc_w_czasie` |
| 25 | `v2.silhouette`, `v2.davies_bouldin`, `v2.sprawdziany.13_lepszy_niz_losowy`, `14_nie_jedna_cecha`, `17_silhouette_inne_probki` |
| 1 (sprawdziany 13-19) | `v2.sprawdziany` |

### MLflow

Obie wersje są zapisane w MLflow, w eksperymencie `segmentacja`, jako przebiegi o nazwach folderów z `versions/`:
`v1_rfm_surowe` i `v1_rfm_log`. Liczby czytamy z tych samych plików wyników co tabele 11-14 i 21-25, modeli nie
uczymy od nowa. Metryki z prefiksem `wspolny/` pochodzą ze wspólnego zbioru oceny (tabela 23) i tylko je wolno
porównywać między wersjami. Po zapisie odczytałem przebiegi z serwera: wszystkie metryki, serie i parametry zgadzają się
z plikami wyników. Podgląd i zapis, z katalogu głównego:

```bash
poetry run pypyr start_mlflow                                            # interfejs: http://127.0.0.1:8102
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.zapis_mlflow   # w drugim terminalu
```

