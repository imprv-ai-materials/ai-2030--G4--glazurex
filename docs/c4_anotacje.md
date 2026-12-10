# C4: Spójność anotacji zespołu na klatkach z doków

Data raportu: 2026-12-10 · Wersja: kontrola ramek zespołu narysowanych według `instrukcja_anotacji_doki_v1.md`, przed
pierwszym treningiem detektora. Nie oceniam żadnej wersji licznika, więc raport nie ma wiersza w `evals/porownanie.md`.
· Stan danych: eksport z 2026-09-30

## Wnioski

Obaj anotatorzy rysują palety, wózki widłowe i osoby równie często (różnice do 0,11 ramki na klatkę, p od 0,264
do 0,790), ale kartony rozumieją na dwa sposoby: B ma średnio 8,79 kartonu na klatkę, a A 2,95, bo B rysuje też kartony
stojące na paletach (w całości w ramce palety leży 35,0% kartonów B i 0,0% kartonów A), a luźne kartony obaj rysują
podobnie (3,27 i 2,95 na klatkę, p 0,428). Różnica przeszła test permutacyjny po nagraniach (p < 0,001) i występuje
w każdym z czterech oświetleń. Konwencję B obaliły trzy sprawdziany: B stosuje ją niejednakowo w 37 z 43 nagrań, 99,8%
jego kartonów na paletach to nachodzące na siebie ramki całych kartonów wbrew regule 4, a ręczne liczenie z 40 klipów
walidacyjnych, zgodne w kartonach z dokumentem WMS w każdym klipie, daje 701 kartonów zamiast co najmniej 1 505,
których wymagałaby konwencja B. Dla Glazurexu znaczy to, że na obecnych ramkach nie wolno uczyć detektora kartonów,
bo 1 186 ramek B (43,0% wszystkich kartonów) nauczyłoby go liczyć kartony, których przy bramie nikt nie liczy.
Instrukcja v1 nie rozstrzyga też ładunku na widłach, obiektów uciętych kadrem ani operatora wózka, więc proponuję
instrukcję v2 (karton na palecie bez ramki, podwójna anotacja części nagrań) i czekam na decyzję, zanim zmienię
jakąkolwiek ramkę.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_anotacje.py` (sekcja „SQL i kod”). Wyniki leżą
w `api/api/ai/detektor_dok/evals/wyniki_c4_anotacje.json`, a tabele w tej samej postaci co niżej
w `api/api/ai/detektor_dok/evals/tabele_c4_anotacje.md`.

**Co porównuję.** Biorę ramki zespołu z części `trening` i `walidacja` podziału grupowego: 510 klatek ze 102 nagrań,
4 671 ramek. Część `test` (90 klatek z 18 nagrań) traktuję jak zbiór testowy, tak jak w docs/c4_dane.md. Jej ramek nie
otwierałem, liczę tylko jej klatki u każdego anotatora (tabela 13). Każde nagranie (5 klatek) oznaczał jeden anotator.
Żadnej klatki nie oznaczyli obaj, więc zgodności na tej samej klatce nie da się policzyć. A i B porównuję między
nagraniami. Żeby różnica nie wynikała z tego, że jednemu trafiły się gęstsze sceny, sprawdzam ją testem permutacyjnym
po nagraniach: anotatora losuję od nowa całym nagraniom (59 nagrań A, 43 B), 10 000 razy, ziarno 2026. p to odsetek
losowań, w których różnica wyszła co najmniej tak duża jak naprawdę.

**Pojęcia.** Ramki są w pikselach klatki 1280 × 720.

- Karton „w całości w palecie”: ramka kartonu leży cała w ramce palety na tej samej klatce, bez tolerancji. O to
  pytało zadanie. Osobno podaję wynik z tolerancją 2 px, bo ramki kartonów B często wystają poza ramkę palety o kilka
  pikseli.
- Karton „na palecie”: co najmniej połowa pola jego ramki leży w ramce jednej palety. Pozostałe kartony nazywam
  „luźnymi”.
- Paleta „z kartonami”: na palecie leży co najmniej jeden karton „na palecie”.
- Kartony „przypisane” palecie: każdy karton „na palecie” liczę raz, przy tej palecie, w której ramce leży największa
  część jego pola. Paleta piętrowana ma dwie nachodzące na siebie ramki, więc bez tego ten sam karton liczyłby się
  dwa razy.

Raport C4 o szkicu ramek (docs/c4_prelabel.md) podał 42,6% kartonów zespołu „na paletach”, ale liczył inaczej: środek
ramki w ramce palety, na 400 klatkach. Tu wychodzi 43,0% (co najmniej połowa pola, 510 klatek, tabela 4).

### Tabela 1. Sprawdziany

Progi zapisałem w opisie `c4_anotacje.py` po zapytaniach rozpoznawczych: liczby ramek w klasach u A i B, odsetek
kartonów w paletach i podgląd kilkudziesięciu klatek z ramkami. Są więc słabsze niż progi ustalone przed spojrzeniem na
dane. Werdykty liczy kod (klucz `sprawdziany` w `wyniki_c4_anotacje.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| A1 | Pliki YOLO TXT i COCO zespołu mają te same ramki | w każdej klatce liczba ramek i para każdej ramki COCO w YOLO (ta sama klasa, różnica współrzędnych ≤ 1 px; tabela 11) | choć jedna klatka niezgodna | 0 z 510 klatek niezgodnych, największa różnica 0,10 px | nie obalił |
| A2 | B rysuje więcej kartonów na klatkę niż A i to różnica anotatorów, a nie nagrań | kartony na klatkę, B − A, test permutacyjny po nagraniach (tabela 3) | B ≤ A albo p ≥ 0,01 | 8,79 wobec 2,95 (+5,84), p < 0,001 | nie obalił |
| A3 | Różnica z A2 występuje w każdym oświetleniu | kartony na klatkę w czterech oświetleniach (tabela 5) | w którymkolwiek B ≤ A | B > A we wszystkich czterech | nie obalił |
| A4 | Różnicę dają kartony na paletach, a luźne kartony obaj rysują podobnie | luźne kartony na klatkę, B − A, test permutacyjny (tabela 3) | p < 0,01 albo \|B − A\| > 1 karton na klatkę | 3,27 wobec 2,95 (+0,33), p 0,428 | nie obalił |
| A5 | Czy karton leży w całości w ramce palety, zależy od anotatora | odsetek kartonów w całości w palecie, B − A, test permutacyjny (tabela 4) | p ≥ 0,01 | 35,0% wobec 0,0%, p < 0,001 | nie obalił |
| A6 | W pozostałych klasach A i B są zgodni | palety, wózki i osoby na klatkę, test permutacyjny (tabela 3) | p < 0,01 (osobno w każdej klasie) | palety −0,07 (p 0,722), wózki +0,11 (p 0,264), osoby −0,02 (p 0,790) | nie obalił w żadnej klasie |
| A7 | B stosuje do palet w nagraniu jedną zasadę: kartony ma albo każda paleta, albo żadna | nagrania B z co najmniej dwiema ramkami palet (tabela 6) | ponad 10% nagrań ma palety z kartonami i bez | 37 z 43 nagrań (86,0%) | obalił |
| A8 | Ręczne liczenie z nagrań (prawda licznika) liczy karton na palecie jako karton, tak jak B | suma `kartony_gt` w 40 klipach walidacyjnych wobec dolnej granicy przy konwencji B: `palety_gt` × liczba kartonów B na paletach na jedną paletę B, każdy karton liczony raz (tabela 9) | suma `kartony_gt` mniejsza niż dolna granica | 701 wobec 1 505 | obalił |
| A9 | Na paletach B obrysowuje widoczne części kartonów (reguła 4 instrukcji v1) | odsetek kartonów B na paletach, których ponad połowa pola leży w ramce innego kartonu (tabela 7) | ponad 50% | 1 184 z 1 186 (99,8%) | obalił |

A2-A5 nie obaliły tego, że różnica w kartonach wynika z anotatora i dotyczy kartonów na paletach. A6 nie obalił
zgodności w pozostałych klasach. A7, A8 i A9 obaliły konwencję B: B nie stosuje jej konsekwentnie, nie zgadza się ona
z tym, co licznik ma liczyć, a ramki kartonów na paletach nie spełniają reguły 4.

### Tabela 2. Ramki na klasę u każdego anotatora

| Część | Anotator | Nagrania | Klatki | Palety | Kartony | Wózki widłowe | Osoby | Razem |
|---|---|---|---|---|---|---|---|---|
| trening | A | 48 | 240 | 515 | 693 | 284 | 112 | 1 604 |
| trening | B | 36 | 180 | 357 | 1 572 | 221 | 85 | 2 235 |
| walidacja | A | 11 | 55 | 107 | 176 | 54 | 31 | 368 |
| walidacja | B | 7 | 35 | 82 | 318 | 49 | 15 | 464 |
| razem | A | 59 | 295 | 622 | 869 | 338 | 143 | 1 972 |
| razem | B | 43 | 215 | 439 | 1 890 | 270 | 100 | 2 699 |
| razem | A i B | 102 | 510 | 1 061 | 2 759 | 608 | 243 | 4 671 |

### Tabela 3. Ramki na klatkę u A i B (sprawdziany A2, A4, A6)

Kolumna „klatki z ≥ 1” podaje, na ilu klatkach anotator narysował choć jedną ramkę danej klasy.

| Ramki na klatkę | A: średnio | B: średnio | B − A | p (permutacja nagrań) | A: mediana | B: mediana | A: klatki z ≥ 1 | B: klatki z ≥ 1 |
|---|---|---|---|---|---|---|---|---|
| palety | 2,11 | 2,04 | −0,07 | 0,722 | 2,0 | 2,0 | 85,8% | 88,4% |
| kartony (wszystkie) | 2,95 | 8,79 | +5,84 | < 0,001 | 0,0 | 7,0 | 48,1% | 74,0% |
| kartony na paletach (≥ 50% pola w ramce palety) | 0,00 | 5,52 | +5,52 | < 0,001 | 0,0 | 0,0 | 0,0% | 37,7% |
| kartony luźne | 2,95 | 3,27 | +0,33 | 0,428 | 0,0 | 1,0 | 48,1% | 55,8% |
| wózki widłowe | 1,15 | 1,26 | +0,11 | 0,264 | 1,0 | 1,0 | 66,8% | 70,2% |
| osoby | 0,48 | 0,47 | −0,02 | 0,790 | 0,0 | 0,0 | 39,0% | 39,5% |

### Tabela 4. Kartony a ramki palet (sprawdzian A5)

Kartony prawie zawsze leżą albo poza paletami, albo prawie w całości na nich: tylko 6 z 2 759 kartonów ma w ramce
palety od 0 do 50% pola. Ramki kartonów B na paletach często lekko wystają poza ramkę palety. Wystaje 525 z 1 186 ramek,
w medianie o 0 px, w 90. percentylu o 3,3 px, najwyżej o 11,8 px (klucz `wysuniecie_kartonow_na_paletach`
w `wyniki_c4_anotacje.json`). Dlatego „w całości, bez tolerancji” (35,0%) zaniża liczbę kartonów na paletach u B,
a lepszą miarą jest „≥ 50% pola” (62,8%).

| Anotator | Kartony | W całości w ramce palety (0 px) | W całości, tolerancja 2 px | ≥ 90% pola w palecie | ≥ 50% pola (na palecie) | 0-50% pola | Poza paletami (0%) | p (A5: B − A w całości, permutacja nagrań) |
|---|---|---|---|---|---|---|---|---|
| A | 869 | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) | 3 | 866 (99,7%) |  |
| B | 1 890 | 661 (35,0%) | 956 (50,6%) | 1 179 (62,4%) | 1 186 (62,8%) | 3 | 701 (37,1%) | < 0,001 |
| A i B | 2 759 | 661 (24,0%) | 956 (34,7%) | 1 179 (42,7%) | 1 186 (43,0%) | 6 | 1 567 (56,8%) |  |

### Tabela 5. Kartony w oświetleniach (sprawdzian A3)

W każdym oświetleniu B ma więcej kartonów na klatkę niż A, a różnicę robią kartony na paletach. Luźnych kartonów pod
słońce i przy mokrej posadzce B ma nawet mniej niż A. W tych oświetleniach jest jednak tylko 3-7 nagrań na anotatora,
więc tych różnic nie podaję jako wniosku.

| Oświetlenie | Nagrania A / B | Klatki A / B | Kartony na klatkę: A | Kartony na klatkę: B | Luźne kartony na klatkę: A | Luźne kartony na klatkę: B | Kartony w całości w palecie: A | Kartony w całości w palecie: B | A3: B > A |
|---|---|---|---|---|---|---|---|---|---|
| dzień | 35 / 19 | 175 / 95 | 2,77 | 10,46 | 2,77 | 3,47 | 0,0% | 35,8% | tak |
| noc | 15 / 12 | 75 / 60 | 2,77 | 7,75 | 2,77 | 3,18 | 0,0% | 37,4% | tak |
| pod słońce | 6 / 7 | 30 / 35 | 4,03 | 6,49 | 4,03 | 3,06 | 0,0% | 27,8% | tak |
| mokra posadzka | 3 / 5 | 15 / 25 | 3,67 | 8,16 | 3,67 | 3,04 | 0,0% | 33,3% | tak |

### Tabela 6. Palety z kartonami (sprawdzian A7)

Na żadnej palecie A nie ma kartonu. B rysuje kartony na 188 z 439 palet, w medianie 6 na paletę, każdy karton liczony
raz. W 37 z 43 nagrań część palet ma u niego kartony, a część nie. Rysunek 2 pokazuje tę samą paletę stojącą w hali na
dwóch klatkach jednego nagrania: raz z 4 kartonami, raz bez żadnego. Że palety bez kartonów u B wyglądają tak samo
jak te z kartonami (paczki płytek w folii), to obserwacja z kilkudziesięciu obejrzanych klatek, a nie liczba.

| Anotator | Palety | Palety z kartonami | Kartony na paletach (każdy raz) | Palety z przypisanym kartonem | Kartonów przypisanych na taką paletę: średnio | mediana | max | Nagrania z ≥ 2 paletami | w tym: każda paleta z kartonami | w tym: żadna | w tym: mieszane (A7) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 622 | 0 (0,0%) | 0 | 0 | – | – | – | 59 | 0 | 59 | 0 (0,0%) |
| B | 439 | 188 (42,8%) | 1 186 | 188 | 6,31 | 6,0 | 9 | 43 | 3 | 3 | 37 (86,0%) |

### Tabela 7. Inne zasady rysowania u A i B (opis, sprawdzian A9)

Wiersze bez hipotezy to opis. p z testu permutacyjnego mówi tylko, czy różnicę A i B mogły dać same nagrania. Kartony
B częściej stykają się z krawędzią kadru, bo leżą na paletach przy bokach kadru (rysunek 2). Operatora wózka żaden
anotator nie rysuje jako osoby. Ramka wózka obejmuje paletę na widłach u obu rzadko, ale się to zdarza (rysunek 5).
Palety piętrowane częściej rysuje A (10,3% palet wobec 5,0%), ale przy p 0,033 tej różnicy nie podaję jako
wniosku.

| Co | Wśród | A | B | p (permutacja nagrań) |
|---|---|---|---|---|
| ramka styka się z krawędzią kadru (≤ 1 px) | palety | 264 z 622 (42,4%) | 177 z 439 (40,3%) | 0,524 |
| ramka styka się z krawędzią kadru (≤ 1 px) | kartony | 37 z 869 (4,3%) | 480 z 1 890 (25,4%) | < 0,001 |
| ramka styka się z krawędzią kadru (≤ 1 px) | wózki widłowe | 205 z 338 (60,7%) | 159 z 270 (58,9%) | 0,683 |
| ramka styka się z krawędzią kadru (≤ 1 px) | osoby | 48 z 143 (33,6%) | 35 z 100 (35,0%) | 0,778 |
| ponad połowa pola w ramce innego kartonu | kartony na paletach | 0 z 0 | 1 184 z 1 186 (99,8%) | – |
| ponad połowa pola w ramce innego kartonu | kartony luźne | 104 z 869 (12,0%) | 123 z 704 (17,5%) | 0,317 |
| operator: co najmniej połowa pola w ramce wózka | osoby | 0 z 143 (0,0%) | 0 z 100 (0,0%) | 1,000 |
| ładunek: co najmniej 90% pola w ramce wózka | palety | 13 z 622 (2,1%) | 7 z 439 (1,6%) | 0,607 |
| piętrowanie: ponad 30% pola w ramce innej palety | palety | 64 z 622 (10,3%) | 22 z 439 (5,0%) | 0,033 |

### Tabela 8. Wielkość ramek (pole w px²)

Palety, wózki, osoby i luźne kartony mają u A i B podobną wielkość ramek. Kartony B na paletach mają medianę pola
19 063 px², a kartony luźne 6 225 px² u A i 6 411 px² u B. To wysokie, wąskie ramki przez całą wysokość ładunku
(rysunki 1-3).

| Ramki | A: ramki | A: pole min | A: mediana | A: max | B: ramki | B: pole min | B: mediana | B: max |
|---|---|---|---|---|---|---|---|---|
| palety | 622 | 16 243 | 61 498 | 107 660 | 439 | 16 256 | 61 056 | 108 090 |
| kartony | 869 | 1 961 | 6 225 | 11 893 | 1 890 | 2 028 | 15 840 | 55 639 |
| kartony na paletach | 0 | – | – | – | 1 186 | 2 347 | 19 063 | 55 639 |
| kartony luźne | 869 | 1 961 | 6 225 | 11 893 | 704 | 2 028 | 6 411 | 10 820 |
| wózki widłowe | 338 | 31 602 | 149 943 | 326 111 | 270 | 33 380 | 142 280 | 308 178 |
| osoby | 143 | 5 670 | 29 805 | 60 735 | 100 | 5 202 | 31 022 | 53 546 |

### Tabela 9. Ręczne liczenie z nagrań a konwencja B (sprawdzian A8)

`klipy_walidacja_gt` to palety i kartony, które według ręcznego liczenia naprawdę przejechały przez bramę w 40 klipach
walidacyjnych. To właśnie ma odtworzyć licznik. B ma 1 186 kartonów na 439 paletach, czyli 2,70 kartonu na paletę.
Gdyby ręczne liczenie traktowało karton na palecie jak B, przy 557 paletach kartonów byłoby co najmniej 1 505, a jest
701. Nawet gdyby wszystkie 701 kartonów stało na paletach i ani jeden nie jechał luzem, kartony w stylu B (6,31 na
paletę z kartonami) miałoby najwyżej 19,9% palet, a u B ma je 42,8%. Ręczne liczenie zgadza się z dokumentem WMS
w kartonach we wszystkich 40 klipach, a w paletach w 36. Karton w prawdzie licznika to więc karton jako osobna
jednostka w dokumencie.

Zastrzeżenie: klipy `KL-` to inne nagrania niż klatki `KA-`, a skąd pochodzą klatki `KA-`, dane nie mówią (pytanie
w docs/c4_dane.md). Udział palet z kartonami w klipach może być inny niż na klatkach. Wtedy jednak musiałby wynosić
najwyżej 19,9% zamiast 42,8%, a i tak dla luźnych kartonów nie zostałoby miejsca. Na klatkach luźne kartony ma
48,1-55,8% klatek (tabela 3).

| Klipy walidacyjne | Palety: ręczne liczenie (palety_gt) | Kartony: ręczne liczenie (kartony_gt) | Kartony B na paletach / palety B | Palety B z przypisanym kartonem | Kartonów na takiej palecie | Kartony na paletach, gdyby liczyć jak B (dolna granica) | Najwyższy możliwy udział palet z kartonami w klipach | Klipy: kartony_gt = dokument WMS | Klipy: palety_gt = dokument WMS | Klipy z mniej kartonami niż paletami | Klipy bez kartonów |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 40 | 557 | 701 | 1 186 / 439 = 2,70 | 42,8% | 6,31 | 1 505 | 19,9% | 40 z 40 | 36 z 40 | 14 | 2 |

### Rysunki 1-6. Przykłady rozbieżności

Klatki wybrałem po obejrzeniu kilkudziesięciu klatek obu anotatorów z ramkami. Wszystkie pochodzą z części `trening`
albo `walidacja` (tabela 10). Rysunki ilustrują rozbieżności, a ich skalę mierzą tabele 3-7. Kolory ramek:
niebieski to paleta, pomarańczowy karton, zielony wózek widłowy, różowy osoba. Nad każdą klatką podana jest liczba
ramek w klasach. Rysunki rysuje `rysuj_przyklad` w `c4_anotacje.py`, a dwa kolejne uruchomienia dały te same pliki
(ten sam skrót MD5).

**Rysunek 1. Karton na palecie: A rysuje tylko paletę, B także kartony na niej.** Po lewej A: palety z paczkami płytek
mają tylko ramkę palety, a kartony na wózku ręcznym mają osobne ramki. Po prawej B: na obu paletach po 6 ramek
kartonów. Instrukcja v1 nie mówi, co zrobić z kartonem na palecie. Klasa `paleta` to „paleta EUR z towarem”, a klasa
`karton` to „karton z towarem (…, płytki)”, więc obie lektury da się z niej wyczytać.

![Przykład 1: A (KA-053_f0151) i B (KA-012_f0249)](img/c4_anotacje_1.jpg)

**Rysunek 2. B w jednym nagraniu raz rysuje kartony na paletach, a raz nie.** Ta sama paleta stoi w hali przy prawej
krawędzi kadru na obu klatkach nagrania KA-018. Na klatce f0159 ma 4 kartony, a na f0299 żadnego. Paleta piętrowana
w naczepie ma na f0159 dwie ramki palet z 9 kartonami przypisanymi każdej, a podobne palety na f0299 nie mają żadnego
kartonu (tabela 10).

![Przykład 2: B, KA-018_f0159 i KA-018_f0299](img/c4_anotacje_2.jpg)

**Rysunek 3. Kartony zasłonięte (wycinki).** Po lewej paleta na widłach (B): 6 wysokich ramek kartonów nachodzi na
siebie, a każda sięga przez całą wysokość ładunku. To nie są widoczne części kartonów (reguła 4). Wygląda to raczej na
obrys całych kartonów albo kolumn paczek, także tych zasłoniętych (A9). Po prawej luźne kartony na wózku ręcznym,
też B: każda ramka obejmuje jeden widoczny karton i nachodzi na sąsiednie tylko trochę. Instrukcja nie mówi, jak
rysować karton zasłonięty przez inny karton w stosie.

![Przykład 3: B, wycinki KA-119_f0162 i KA-045_f0059](img/c4_anotacje_3.jpg)

**Rysunek 4. Wózek ucięty dolną krawędzią kadru.** Oba panele pochodzą od A z jednego nagrania nocnego. Na f0305 wózek
na dole kadru ma ramkę. Na f0257 widać podobną część wózka (maszt, operator, podwozie), ale ramki nie ma. Reguła 1 każe
oznaczać obiekty widoczne co najmniej w 30%, a reguła 3 każe oznaczać obiekty ucięte krawędzią kadru, bez progu.
Instrukcja nie mówi, jak ocenić 30% obiektu, którego reszty nie widać. Na tych samych dwóch klatkach paleta
piętrowana w naczepie ma raz jedną ramkę, a raz dwie.

![Przykład 4: A, KA-025_f0305 i KA-025_f0257](img/c4_anotacje_4.jpg)

**Rysunek 5. Ładunek na widłach.** Oba panele są od A. Po lewej ramka prawego wózka obejmuje całą paletę na widłach.
Po prawej ramka prawego wózka kończy się w połowie palety. Do tego po lewej paleta na widłach lewego wózka, na dole
kadru, nie ma własnej ramki. Reguła 5 („bez ładunku na widłach”) nie mówi, co robić, gdy z kamery pod kątem maszt
zachodzi na ładunek, ani czy ładunek zawsze dostaje własną ramkę.

![Przykład 5: A, KA-022_f0091 i KA-015_f0202](img/c4_anotacje_5.jpg)

**Rysunek 6. Paleta na widłach przy dolnej krawędzi kadru.** Oba panele są od B. Po lewej paleta na widłach lewego
wózka ma ramkę. Po prawej podobna paleta pod lewym wózkiem jej nie ma. Widać z niej mniej, więc może wypaść poniżej
30%. Instrukcja nie mówi, jak to ocenić. Właśnie ładunek na widłach przejeżdża przez próg bramy, więc dla licznika to
najważniejszy przypadek.

![Przykład 6: B, KA-019_f0078 i KA-049_f0235](img/c4_anotacje_6.jpg)

### Tabela 10. Klatki na rysunkach 1-6

| Przykład | Strona | Klatka | Część | Anotator | Oświetlenie | Palety | Kartony | w tym na paletach | Wózki widłowe | Osoby | Kartony przypisane kolejnym paletom (od lewej) | Wycinek (px) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | lewa | KA-053_f0151 | walidacja | A | dzień | 2 | 5 | 0 | 1 | 1 | 0, 0 | cała klatka |
| 1 | prawa | KA-012_f0249 | trening | B | dzień | 2 | 12 | 12 | 1 | 0 | 6, 6 | cała klatka |
| 2 | lewa | KA-018_f0159 | trening | B | dzień | 3 | 22 | 22 | 1 | 0 | 9, 9, 4 | cała klatka |
| 2 | prawa | KA-018_f0299 | trening | B | dzień | 3 | 0 | 0 | 1 | 1 | 0, 0, 0 | cała klatka |
| 3 | lewa | KA-119_f0162 | trening | B | pod słońce | 1 | 6 | 6 | 2 | 0 | 6 | 350, 140, 670, 460 |
| 3 | prawa | KA-045_f0059 | trening | B | mokra posadzka | 0 | 6 | 0 | 0 | 1 | – | 570, 400, 890, 720 |
| 4 | lewa | KA-025_f0305 | walidacja | A | noc | 3 | 0 | 0 | 2 | 0 | 0, 0, 0 | cała klatka |
| 4 | prawa | KA-025_f0257 | walidacja | A | noc | 4 | 0 | 0 | 1 | 0 | 0, 0, 0, 0 | cała klatka |
| 5 | lewa | KA-022_f0091 | walidacja | A | dzień | 2 | 0 | 0 | 2 | 0 | 0, 0 | cała klatka |
| 5 | prawa | KA-015_f0202 | trening | A | dzień | 5 | 0 | 0 | 2 | 0 | 0, 0, 0, 0, 0 | cała klatka |
| 6 | lewa | KA-019_f0078 | trening | B | pod słońce | 2 | 0 | 0 | 2 | 0 | 0, 0 | cała klatka |
| 6 | prawa | KA-049_f0235 | trening | B | dzień | 3 | 7 | 0 | 2 | 0 | 0, 0, 0 | cała klatka |

### Tabela 11. Pliki YOLO TXT a COCO (sprawdzian A1)

Oba formaty mają te same ramki, więc wszystkie liczby raportu liczę z COCO. To samo wyszłoby z plików YOLO.

| Klatki | Ramki COCO | Ramki YOLO | Klatki z inną liczbą ramek | Ramki COCO bez pary w YOLO (> 1 px) | Największa różnica współrzędnych (px) |
|---|---|---|---|---|---|
| 510 | 4 671 | 4 671 | 0 | 0 | 0,10 |

### Tabela 12. Typowa wielkość obiektu widocznego w całości

Ramki A i B, które nie stykają się z krawędzią kadru, czyli obiekty widoczne w całości albo prawie w całości.
Kartony: tylko luźne. To punkt odniesienia dla progu 30% w propozycji v2. Wózek ma w kadrze w medianie 294 × 556 px,
a 30% mediany jego pola to 48 073 px². Że ramka nie dotyka krawędzi kadru, nie znaczy jeszcze, że obiektu nic nie
zasłania, więc mediany mogą być trochę zaniżone.

| Ramki (nie stykają się z krawędzią kadru) | Ramki | Szerokość: mediana (px) | Wysokość: mediana (px) | Pole: mediana (px²) | 30% mediany pola (px²) |
|---|---|---|---|---|---|
| palety | 620 | 202 | 272 | 59 055 | 17 717 |
| kartony luźne | 1 492 | 84 | 77 | 6 320 | 1 896 |
| wózki widłowe | 244 | 294 | 556 | 160 244 | 48 073 |
| osoby | 160 | 134 | 234 | 31 889 | 9 567 |

### Tabela 13. Część test: klatki u anotatorów (opisy klatek, bez ramek)

Ramek części testowej nie otwierałem. B oznaczył w niej 5 nagrań (25 klatek). Jeśli rysował tam tak jak w treningu,
prawda do oceny detektora na części testowej ma ten sam problem z kartonami. Przed oceną końcową trzeba ją więc
poprawić według v2 (pytanie na końcu).

| Anotator | Nagrania | Klatki |
|---|---|---|
| A | 13 | 65 |
| B | 5 | 25 |

## Czego instrukcja v1 nie rozstrzyga

Każdy punkt podaje: co mówi v1, co robią anotatorzy i dlaczego to ważne dla licznika. Częstość podaję tylko tam, gdzie
dało się ją policzyć z ramek. Przy reszcie piszę, że to obserwacja.

1. **Karton na palecie.** Instrukcja ma dwie klasy, które obejmują ten sam towar: „paleta EUR z towarem (płytki,
   ceramika)” i „karton z towarem (…, płytki)”. A nigdy nie rysuje kartonu na palecie, a B rysuje go na 42,8% palet
   (tabele 4 i 6, rysunki 1-2). Licznik ma liczyć tak jak ręczne liczenie i dokument WMS, a te nie liczą kartonów na
   paletach (tabela 9). Detektor uczony na mieszance obu konwencji raz policzy towar na palecie jako kartony, a raz nie.
2. **Karton zasłonięty przez inny karton.** Reguła 4 każe obrysować widoczną część obiektu, ale nie mówi, co zrobić
   z kartonami w stosie. Na paletach B rysuje ramki nachodzące na siebie w 99,8% (tabela 7, rysunek 3). Luźne kartony
   obaj rysują po widocznej części. Jeśli kartony na paletach znikną z instrukcji (punkt 1), problem zostanie tylko
   przy stosach luźnych kartonów: zachodzących ramek jest tam 12,0% u A i 17,5% u B.
3. **Obiekt ucięty krawędzią kadru a próg 30%.** Reguła 3 każe oznaczać obiekt ucięty krawędzią kadru, a reguła 1
   oznacza tylko obiekty widoczne co najmniej w 30%. Nie wiadomo, czy próg dotyczy też obiektów uciętych ani jak ocenić
   30% obiektu, którego reszty nie widać. A w jednym nagraniu raz oznacza, a raz pomija podobnie ucięty wózek
   (rysunek 4). Ile jest takich pominięć, nie policzyłem: żadnej klatki nie oznaczyli obaj anotatorzy, więc nie ma się
   do czego odnieść.
4. **Ładunek na widłach.** Reguła 5 każe rysować wózek „bez ładunku na widłach”, ale kamera patrzy w dół pod kątem
   ok. 60° (data/README.md), więc maszt zachodzi na ładunek. Co najmniej w 90% w ramce wózka leży 13 z 622 palet A
   i 7 z 439 palet B (tabela 7, rysunek 5).
   Instrukcja nie mówi też wprost, że ładunek na widłach zawsze dostaje własną ramkę. Paleta pod wózkiem bywa bez ramki
   (rysunki 5 i 6). Przez próg bramy przejeżdża właśnie ładunek na widłach, więc to dla licznika najważniejsze.
5. **Operator wózka.** Klasa `wozek_widlowy` to „wózek widłowy z operatorem”, a klasa `osoba` to „pracownik
   w kamizelce odblaskowej”, a operator też nosi kamizelkę. Obaj anotatorzy nie rysują operatora jako osoby: żadna ze
   143 osób A i 100 osób B nie leży choćby w połowie w ramce wózka (tabela 7). Detektor bez douczania rysuje
   operatora jako osobę: 62,0% jego osób leży w ramkach wózków zespołu (docs/c4_prelabel.md). Tu anotatorzy są
   zgodni, ale instrukcja tego nie zapisuje, więc nowa osoba w zespole może robić inaczej.
6. **Paleta piętrowana.** Reguła 7 każe narysować dwie ramki, ale nie mówi, jak obrysować dolną paletę, którą górna
   częściowo zasłania. Ramki palet nachodzące w ponad 30% na inną paletę ma A w 10,3% przypadków, a B w 5,0% (p 0,033,
   tabela 7). Na rysunku 4 ten sam stos w naczepie ma raz jedną ramkę, a raz dwie (obserwacja).
7. **Rzeczy, których instrukcja nie wymienia.** Wózek ręczny i platformowy (kartony na nim obaj rysują jako kartony,
   rysunki 1 i 3), pusta paleta, paleta bez folii albo bez etykiety Glazurex, osoba bez kamizelki (np. kierowca
   przewoźnika), odbicia na mokrej posadzce i obiekty prawie niewidoczne w ciemnej naczepie nocą. Tych przypadków nie
   policzyłem, a części z nich na obejrzanych klatkach nie widziałem. To lista do rozstrzygnięcia, a nie wynik.
8. **Po co są ramki.** Instrukcja nie mówi, że ramki uczą licznik palet i kartonów przejeżdżających przez próg bramy.
   Anotator nie ma więc jak rozstrzygnąć wątpliwości pytaniem „czy to liczy się jako osobna sztuka w dokumencie?”.
9. **Kontrola jakości.** Według v1 drugi anotator sprawdza 5 losowych klatek po każdej partii 50. Ta kontrola nie
   wychwyciła różnicy, która dotyczy 43,0% kartonów. Każde nagranie ma przy tym jednego anotatora, więc zgodności nie da
   się zmierzyć liczbą.

## Propozycja instrukcji v2 (projekt do decyzji)

Niczego jeszcze nie zmieniłem: ani instrukcji w `data/docs/` (ten katalog jest tylko do odczytu), ani żadnej ramki.
Poniżej jest projekt. Miejsca oznaczone **[do decyzji]** wymagają decyzji właściciela, bo nie wynikają z danych.
Liczby w projekcie to propozycje, z wyjątkiem typowych wielkości obiektów, które pochodzą z tabeli 12.

### Najważniejsza decyzja: karton na palecie

| Wariant | Co znaczy | Za | Przeciw |
|---|---|---|---|
| **a) karton na palecie bez ramki (polecam)** | paleta z towarem to jedna ramka `paleta`; `karton` to tylko karton jadący osobno | tak liczą ręczne liczenie i dokument WMS (tabela 9); tak już rysuje A; 1 186 ramek B (43,0% kartonów) mniej do rysowania | detektor musi z kontekstu odróżnić karton na palecie od luźnego |
| b) osobna klasa `karton_na_palecie` | B-owe ramki zostają, ale w osobnej klasie | nic się nie traci, gdyby kiedyś kartony na paletach były potrzebne | dużo pracy; trzeba i tak ustalić, jak rysować kartony zasłonięte (punkt 2); A musiałby dorysować kartony na swoich 622 paletach |
| c) zawsze ramka `karton` (konwencja B) | każdy widoczny karton, także na palecie | – | niezgodne z tym, co licznik ma liczyć (A8 obalił); licznik i tak musiałby te kartony odrzucać |

### Projekt tekstu instrukcji v2

> # Instrukcja anotacji klatek z kamer nad dokami — wersja 2 (projekt)
>
> **Po co są ramki.** Ramki uczą detektor, z którego licznik liczy palety i kartony przejeżdżające przez próg bramy.
> Licznik liczy tak jak dokument WMS: paleta to jedna sztuka razem z całym towarem na niej, a karton liczy się tylko
> wtedy, gdy jedzie osobno. W razie wątpliwości zapytaj: „czy to jest osobna sztuka w dokumencie?”.
>
> **Klasy**
>
> | ID | Klasa | Co oznaczamy | Czego nie oznaczamy tą klasą |
> |---|---|---|---|
> | 0 | paleta | paleta z towarem: jedna ramka na paletę razem z całym towarem na niej (folia, paczki płytek, kartony), także na widłach i na wózku ręcznym | kartonów stojących na palecie nie rysujemy osobno; pusta paleta **[do decyzji]**; paleta bez etykiety Glazurex **[do decyzji]** |
> | 1 | karton | karton jadący osobno: na wózku ręcznym albo platformowym, niesiony, stojący na posadzce albo w naczepie poza paletą | karton na palecie (to część palety) |
> | 2 | wozek_widlowy | wózek widłowy: podwozie, kabina z operatorem, maszt z widłami | ładunku na widłach (ma własną ramkę) |
> | 3 | osoba | osoba pieszo, w kamizelce albo bez, także pchająca wózek ręczny (sam wózek bez ramki) | operator siedzący w wózku widłowym |
>
> **Zasady rysowania ramek**
>
> 1. Ramka jest ciasna: obejmuje widoczną część obiektu, bez zapasu. Nie dorysowujemy części zasłoniętych.
> 2. Obiekt ucięty krawędzią kadru albo zasłonięty oznaczamy, jeśli widać co najmniej ok. 30% jego zwykłej wielkości.
>    Punkt odniesienia: ten sam obiekt na innej klatce nagrania albo typowa wielkość w kadrze, czyli mediana ramek
>    nieuciętych z tabeli 12 raportu: paleta 202 × 272 px, karton 84 × 77 px, wózek 294 × 556 px, osoba
>    134 × 234 px. Gdy nie wiesz, czy to już 30%, oznacz obiekt i wpisz klatkę do arkusza wątpliwości.
>    **[do decyzji: czy w razie wątpliwości oznaczać, czy pomijać]**
> 3. Ładunek na widłach zawsze dostaje własną ramkę (`paleta` albo `karton`), jeśli widać go co najmniej w 30%. Ramka
>    wózka kończy się tam, gdzie zaczyna się ładunek. Jeśli maszt zachodzi na ładunek, ramki wózka i ładunku mogą na
>    siebie nachodzić.
> 4. Stos luźnych kartonów: każdy karton osobno, ramka tylko wokół jego widocznej części. Karton zasłonięty w ponad 70%
>    pomijamy.
> 5. Paleta piętrowana (dwie palety jedna na drugiej): dwie ramki `paleta`, każda wokół widocznej części swojej palety.
> 6. Noc i ciemna naczepa: oznaczamy obiekt, który rozpoznajesz na tej klatce (wolno rozjaśnić obraz w narzędziu).
>    Odbić na mokrej posadzce nie oznaczamy.
> 7. Przypadek, którego instrukcja nie opisuje: zapisz klatkę i pytanie w arkuszu wątpliwości. Koordynator odpowiada
>    i dopisuje przykład do instrukcji.
>
> **Przykłady.** Do instrukcji dołączamy stronę z przykładami poprawnych ramek według v2 (np. klatki z rysunków 1-6
> raportu docs/c4_anotacje.md, narysowane od nowa).
>
> **Format.** Jak w v1 (YOLO TXT i COCO JSON). W opisie każdej klatki w COCO dodajemy pole `wersja_instrukcji`
> (`v2`), żeby ramek z różnych wersji nie mieszać.
>
> **Kontrola jakości.**
>
> 1. Przed startem obaj anotatorzy oznaczają te same 10 nagrań (50 klatek) ze wszystkich oświetleń. Koordynator liczy
>    zgodność: ramki obu anotatorów dopasowane przy IoU ≥ 0,5, F1 w każdej klasie i różnica liczby ramek na klatkę.
>    Rozbieżności omawiamy i dopisujemy jako przykłady.
> 2. W trakcie pracy co dziesiąte nagranie oznaczają obaj, niezależnie, zamiast oglądania 5 losowych klatek. Próg
>    zgodności, poniżej którego partię się poprawia: **[do decyzji]** (propozycja: F1 ≥ 0,9 w każdej klasie).

### Zmiany v1 → v2 i skąd się wzięły

| Zmiana | Dlaczego | Dowód |
|---|---|---|
| zdanie „po co są ramki” | anotator może rozstrzygać wątpliwości celem: osobna sztuka w dokumencie | tabela 9 (ręczne liczenie = dokument WMS w kartonach w 40 z 40 klipów) |
| karton na palecie bez ramki | dwie konwencje u A i B, B niekonsekwentny, konwencja B niezgodna z prawdą licznika | tabele 3, 4, 6, 9; A2-A8; rysunki 1-2 |
| ramka tylko wokół widocznej części, także w stosie | B rysuje całe kartony nachodzące na siebie | tabela 7, A9, rysunek 3 |
| próg 30% także dla obiektów uciętych, z typową wielkością w kadrze | reguły 1 i 3 się wykluczają, a 30% nie ma do czego odnieść | rysunek 4, tabela 12 |
| ładunek na widłach zawsze z własną ramką; ramki wózka i ładunku mogą nachodzić | ramka wózka raz obejmuje ładunek, raz nie; paleta na widłach bywa bez ramki | tabela 7, rysunki 5-6 |
| operator bez ramki `osoba`; osoba bez kamizelki z ramką | dziś zgodni tylko z przyzwyczajenia; v1 ogranicza osobę do kamizelki | tabela 7; docs/c4_prelabel.md |
| wózek ręczny i platformowy, noc, odbicia, arkusz wątpliwości | v1 ich nie wymienia | obserwacja, niepoliczone |
| podwójna anotacja 10% nagrań i pole `wersja_instrukcji` | dzisiejsza kontrola nie wykryła różnicy dotyczącej 43,0% kartonów, a zgodności nie da się zmierzyć | tabela 4, tabela 2 (żadna klatka nie ma dwóch anotatorów) |

### Co zrobić z obecnymi ramkami po decyzji (propozycja, niczego nie zmieniłem)

1. Przy wariancie a) ramki kartonów z co najmniej połową pola w ramce palety można usunąć automatycznie: 1 186 ramek
   B w części trening i walidacja. Przypadków granicznych prawie nie ma (6 z 2 759 kartonów ma 0-50% pola w palecie,
   tabela 4). Poprawione ramki zapisuję w `data_work/`, a `data/` zostaje nietknięte.
2. Wózki i palety na widłach przy krawędziach kadru (rysunki 4-6) nie dadzą się poprawić automatycznie. Trzeba je
   przejrzeć ręcznie według v2. Ile ich jest, nie wiem.
3. Część testową (90 klatek, tabela 13) trzeba oznaczyć według v2 przed oceną końcową detektora, najlepiej przez osobę,
   która nie widziała wyników na walidacji.
4. Przed dalszą anotacją dobrze jest przeprowadzić podwójną anotację 10 nagrań z punktu 1 kontroli jakości, żeby
   zmierzyć, czy v2 usuwa rozbieżności.

## SQL i kod

Wszystkie liczby, werdykty i rysunki odtwarza jedno polecenie z katalogu głównego repozytorium. Baza `glazurex.duckdb`
musi istnieć (budowa: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_anotacje
```

Przebieg trwał na tym komputerze ok. 5 s. Testy: `poetry run pytest api/tests/test_c4_anotacje.py` (geometria ramek,
test permutacyjny, zgodność YOLO i COCO, odmowa zwrotu części testowej).

Ramki czyta nowa funkcja adaptera `api.adapters.pliki.wideo.coco_zespolu(("trening", "walidacja"))`. Zwraca opisy
klatek i ramki COCO tylko dla nagrań z tych dwóch części podziału grupowego (`podzial_grupowy.parquet`), a o część
`test` w ogóle nie da się jej poprosić (`ValueError`). Pliki YOLO TXT czyta `wideo.ramki_yolo`, tylko dla tych samych
510 klatek. Tabele w kolejności raportu:

- **Tabela 1**: funkcja `werdykty` zbiera wyniki tabel 3-9 i 11 i porównuje je z progami (stałe `PROG_*`).
- **Tabela 2**: `liczby_na_klatke` (ramki w klasach na każdej klatce, także zera), `tabela_ramek`.
- **Tabela 3 (A2, A4, A6)**: `na_nagranie` (sumy na nagranie), `permutacja_nagran` (iloraz sum u A i B, różnica
  B − A, 10 000 permutacji anotatora między nagraniami, ziarno 2026), `testy_na_klatke`, `tabela_na_klatke`.
- **Tabela 4 (A5)**: `cechy_ramek` liczy dla każdego kartonu największy udział jego pola w ramce palety
  (`udzial_pola`), położenie w całości bez tolerancji i z tolerancją 2 px (`w_calosci`). `tabela_kartonow_w_paletach`
  zbiera to w tabelę, `wysuniecie_kartonow` liczy, ile ramka wystaje poza paletę. A5 to `permutacja_nagran` na
  `karton_w_calosci` / `karton`.
- **Tabela 5 (A3)**: `tabela_oswietlen` (oświetlenie z opisów klatek w COCO; każde nagranie ma jedno oświetlenie
  i jednego anotatora, co sprawdza `main`).
- **Tabela 6 (A7)**: `palety_z_kartonami`. Paleta z kartonami ma co najmniej jeden karton z ≥ 50% pola w swojej
  ramce. Kartony przypisane liczy `cechy_ramek`: każdy karton raz, przy palecie z największą częścią jego pola.
  Oceniane są nagrania z ≥ 2 ramkami palet, a mieszane to nagrania z paletą z kartonami i paletą bez nich.
- **Tabela 7 (A9)**: `inne_zasady`. Krawędź kadru oznacza ramkę w odległości ≤ 1 px od brzegu. Zakrycie przez karton
  to największy udział pola kartonu w ramce innego kartonu. Operator to osoba z ≥ 50% pola w ramce wózka, ładunek to
  paleta z ≥ 90% pola w ramce wózka, piętrowanie to paleta z > 30% pola w ramce innej palety. Każdy wiersz ma
  `permutacja_nagran` na liczniku i mianowniku z nagrania.
- **Tabela 8**: `tabela_pol`.
- **Tabela 9 (A8)**: zapytanie niżej i `sprawdzian_a8`. Dolna granica = `palety_gt` × (kartony B na paletach /
  palety B), każdy karton liczony raz (`kartonow_przypisanych` z `cechy_ramek`). Najwyższy możliwy udział =
  `kartony_gt` / (`palety_gt` × średnia kartonów przypisanych na paletę B z co najmniej jednym kartonem).
- **Rysunki 1-6 i tabela 10**: lista `PRZYKLADY` (klatki i wycinki), `rysuj_przyklad`, `panel`,
  `tabela_przykladow`.
- **Tabela 11 (A1)**: `ramki_yolo`, `zgodnosc_yolo_coco`.
- **Tabela 12**: `typowe_wielkosci` (ramki, które nie stykają się z krawędzią kadru; kartony tylko luźne).
- **Tabela 13**: `czesc_testowa`. Czyta tylko opisy klatek (`wideo.obrazy_coco_zespolu`) i plik podziału, bez ramek.

Zapytanie sprawdzianu A8 (stała `ZAPYTANIE_A8`, baza `glazurex.duckdb`, połączenie tylko do odczytu):

```sql
SELECT count(*) AS klipy,
       sum(g.palety_gt) AS palety_gt,
       sum(g.kartony_gt) AS kartony_gt,
       sum(m.palety_wg_dokumentu) AS palety_dokument,
       sum(m.kartony_wg_dokumentu) AS kartony_dokument,
       count(*) FILTER (WHERE g.palety_gt = m.palety_wg_dokumentu) AS palety_jak_dokument,
       count(*) FILTER (WHERE g.kartony_gt = m.kartony_wg_dokumentu) AS kartony_jak_dokument,
       count(*) FILTER (WHERE g.kartony_gt < g.palety_gt) AS mniej_kartonow_niz_palet,
       count(*) FILTER (WHERE g.kartony_gt = 0) AS bez_kartonow
FROM klipy_walidacja_gt g
JOIN klipy_metadane m USING (id_klipu)
```

## Decyzje podjęte bez właściciela danych

- **Część `test` podziału grupowego pominięta.** Jej ramek nie otwierałem: adapter ich nie zwraca, a skrypt nie czyta
  jej plików YOLO. Traktuję ją jak zbiór testowy, tak jak docs/c4_dane.md. Przez to raport nie mówi, ile kartonów na
  paletach jest w prawdzie testowej. Tabela 13 podaje tylko, ile klatek oznaczył tam każdy anotator.
- **Porównanie między nagraniami, a nie na tych samych klatkach.** Żadnej klatki nie oznaczyli obaj anotatorzy, więc
  zamiast klasycznej zgodności (np. F1 przy IoU ≥ 0,5) porównuję liczby i zasady rysowania. Wpływ scen ogranicza test
  permutacyjny po nagraniach.
- **Dwie miary kartonu w palecie.** Zadanie pytało o karton „w całości” w ramce palety, więc to jest miara główna
  sprawdzianu A5 (bez tolerancji). Ramki B wystają jednak o kilka pikseli, więc do podziału na kartony „na palecie”
  i „luźne” używam progu połowy pola. Obie miary są w tabeli 4.
- **Progi sprawdzianów ustalone po rozpoznaniu danych** (opis w tabeli 1), a nie przed nim.
- **Przykłady wybrane ręcznie** po obejrzeniu kilkudziesięciu klatek. Mają pokazać rodzaje rozbieżności, a nie ich
  częstość. To, która ramka palety na rysunku 2 jest „tą samą paletą”, odczytałem z rysunku. Liczby kartonów na
  paletach pochodzą z tabeli 10.
- **Sprawdzian A8 na `klipy_walidacja_gt`.** To prawda walidacyjna, której wolno używać. Nie stroję na niej modelu,
  tylko sprawdzam, która konwencja kartonu zgadza się z tym, co licznik ma liczyć. `klipy_test_gt` nie otwierałem.
- **Instrukcja v2 tylko jako projekt w raporcie.** `data/docs/` jest tylko do odczytu, a zadanie mówiło, żeby poczekać
  na decyzję. Nie poprawiłem żadnej ramki i nie zapisałem niczego w `data_work/`.
- **Bez wiersza w `evals/porownanie.md` i bez MLflow.** Nie oceniam żadnej wersji modelu, promptu ani progu.
- **Adapter rozszerzony o `coco_zespolu`.** Wcześniejsza funkcja `obrazy_coco_zespolu` celowo zwraca same opisy
  klatek. Nowa zwraca też ramki, ale tylko z części, o które się poprosi, i odmawia części `test`.

## Pytania

- Do kierownika centrum dystrybucyjnego i IT (właściciela instrukcji): który wariant kartonu na palecie przyjmujemy:
  a) bez ramki (polecam), b) osobna klasa czy c) zawsze ramka? Od tego zależy, czy ramki B poprawię automatycznie
  (wariant a), czy trzeba je rysować od nowa.
- Do tych samych osób: czy pusta paleta i paleta bez etykiety Glazurex (np. przewoźnika) liczą się w dokumencie WMS
  jako paleta? Instrukcja v2 musi to powiedzieć wprost.
- Do koordynatora zespołu anotacji: czy obaj anotatorzy mogą oznaczyć te same 10 nagrań przed wdrożeniem v2? Jaki próg
  zgodności przyjmujemy (propozycja: F1 ≥ 0,9 w każdej klasie) i czy w razie wątpliwości przy progu 30% oznaczać obiekt,
  czy go pomijać?
- Do Ciebie: po decyzji mam (1) zapisać w `data_work/` ramki z usuniętymi kartonami na paletach (wariant a),
  (2) przygotować listę klatek z wózkami i paletami przy krawędziach kadru do ręcznego przeglądu i (3) zaplanować
  ponowną anotację części testowej według v2?
