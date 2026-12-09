# C3: Zdjęcia płytek: zbiory, klasy i warunki zdjęć

Data raportu: 2026-12-09 · Wersja: v1 (opis danych przed pierwszym modelem; nic nie trenuję i nie oceniam żadnej wersji,
więc raport nie ma wiersza w `evals/porownanie.md`) · Stan danych: eksport z 2026-09-30

## Wnioski

Pliki i metadane są spójne (sprawdziany Z1-Z7 nie obaliły): jest 9 300 zdjęć JPEG 320 × 320, w tym trening 2 200
(1 200 `ok` i po 200 każdej z pięciu wad), test_A 440, test_B 600, test_nowa 60 (30 z nich to wada `naklucie_szkliwa`,
której nie ma w instrukcji ani w treningu) i pula 6 000 bez etykiet. W treningu z linii 1 (zimne światło, kamera A)
pochodzi 85% zdjęć każdej wady i tylko 25% zdjęć `ok`, więc klasa wiąże się z linią, oświetleniem i kamerą, a przez
linię także z kolekcją (K1 obalił niezależność, K3 nie obalił), ale nie ze zmianą, formatem, źródłem etykiety ani
kwartałem. To skutek doboru zdjęć, a nie produkcji, bo w MES każda linia odrzuca 3,46-3,47% płytek i ma 33,2-33,4%
odrzutów każdego typu wady (K2 obalił „linia 1 ma więcej wad”), a oświetlenie widać w samych pikselach: jasność karty
szarości rozdziela oba światła na 100% zdjęć (K4 nie obalił), więc model może nauczyć się reguły „zimne światło = wada”
zamiast samej wady. Test_A ma ten sam okres i te same proporcje linii co trening, a 188 z 440 jego zdjęć pochodzi
z partii obecnych w treningu (Z8 obalił), więc da łaskawy wynik; test_B (wrzesień 2026) ma tylko linie 2 i 3, w których
trening ma po 30 zdjęć każdej wady, a test_nowa sprawdza, co model zrobi z wadą, której nie zna. Dla Glazurexu znaczy
to, że każdą wersję modelu oceniamy osobno na test_A i test_B i w podziale na linię, walidację wydzielamy z treningu
według partii z zachowaniem proporcji linii i klasy, a w active learningu kierujemy do oceny przede wszystkim zdjęcia
z linii 2 i 3.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/wady_model/evals/c3_zbiory.py` (zapytania i kod w sekcji „SQL i kod”). Wyniki
leżą w `api/api/ai/wady_model/evals/wyniki_c3_zbiory.json`, a tabele w tej samej postaci co niżej w
`api/api/ai/wady_model/evals/tabele_c3_zbiory.md`. Procent w nawiasie to udział w wierszu (w klasie albo w zbiorze).

Zbiory testowe (`test_A`, `test_B`, `test_nowa`) służą tylko do oceny wersji (CLAUDE.md, zasada 1). Dlatego liczę w nich
zdjęcia w klasach (tabela 3) i opisuję warunki zdjęć całego zbioru (tabele 7a-7c). Etykiet testowych nie zestawiam
z warunkami zdjęć, nie biorę z testów przykładów do siatki i nie liczę na nich statystyk pikseli. Ocen Haliny
(`zamkniete.oceny_haliny_pula`) skrypt nie czyta.

### Tabela 1. Sprawdziany

Progi zapisałem w opisie `c3_zbiory.py` po zapytaniach rozpoznawczych, które pokazały mi liczności zbiorów i rozkład
linii w klasach treningu. Są więc słabsze niż progi ustalone przed spojrzeniem na dane. Werdykty liczy kod
(klucz `sprawdziany` w `wyniki_c3_zbiory.json`). V Craméra mierzy siłę związku dwóch kolumn: 0 oznacza brak związku,
1 oznacza, że jedna kolumna wyznacza drugą. Permutacja to losowe przetasowanie etykiet treningu, 1 000 razy z ziarnem
2026. Pokazuje, jakie V wychodzi z samego przypadku.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| Z1 | Każdy wiersz `metadane_zdjec` ma dokładnie jeden plik w katalogu swojego zbioru, a każdy plik JPEG w `data/obrazy/` ma dokładnie jeden wiersz | zestawienie plików na dysku z kolumną `sciezka` (tabela 12) | choć jedna niezgodność albo powtórzony `id_zdjecia` | 9 300 wierszy i 9 300 plików; 0 wierszy bez pliku, 0 plików bez wiersza, 0 plików w innym katalogu, 0 powtórzonych id | nie obalił |
| Z2 | Wszystkie zdjęcia to JPEG 320 × 320 px w RGB (data/README.md) | odczyt nagłówka każdego pliku (tabela 12) | choć jedno inne | 0 innych | nie obalił |
| Z3 | Etykietę ma każde zdjęcie treningu i testów i żadne zdjęcie puli; `strumien` ma tylko pula | tabela 13a | choć jeden wyjątek | 0 wyjątków | nie obalił |
| Z4 | `krytyczna` = tak dokładnie dla pęknięcia i odprysku (instrukcja wad: wady krytyczne) | tabela 13b | choć jedno zdjęcie z sześciu klas instrukcji z inną wartością | pęknięcie i odprysk: po 300 zdjęć, wszystkie „tak”; pozostałe klasy „nie”; `naklucie_szkliwa` (spoza instrukcji) też „nie” | nie obalił |
| Z5 | Partia zdjęcia zgadza się z `erp_partie` (linia, zmiana, kolekcja, format) i z MES (linia, dzień i godzina zdjęcia wskazują tę samą partię i zmianę) | tabela 13c | choć jedna niezgodność albo zdjęcie bez partii | 9 300 z 9 300 zdjęć z partią w ERP i godziną w MES; 0 niezgodności | nie obalił |
| Z6 | Linia wyznacza warunki oświetlenia i kamerę | tabela 13d | choć jedna linia z dwiema wartościami warunków albo kamery | linia 1: `L1_zimne`, kamera A; linie 2 i 3: `L23_cieple`, kamera B; 0 wyjątków | nie obalił |
| Z7 | Żaden plik nie powtarza się bajt w bajt w zbiorze ani między zbiorami | skrót MD5 każdego pliku (tabela 12) | choć jedna para | 0 plików z identyczną kopią. Prawie identycznych zdjęć (np. tej samej płytki po ponownej kompresji) nie szukałem: niesprawdzone | nie obalił |
| Z8 | Zbiory testowe i pula nie mają partii wspólnych z treningiem | tabela 14 | choć jedno zdjęcie z partii, z której jest też zdjęcie treningowe | test_A: 188 z 440 zdjęć z 174 partii wspólnych z treningiem; test_B, test_nowa i pula: 0 | obalił (test_A); nie obalił (test_B, test_nowa, pula) |
| K1 | W treningu klasa nie zależy od warunków zdjęcia | V Craméra klasa × kolumna wobec 1 000 permutacji etykiet (tabela 8) | p < 0,01, czyli V z danych wyższe niż w ponad 99% permutacji | linia V = 0,423, warunki i kamera 0,598, kolekcja 0,190, wszystkie p = 0,001 (żadna permutacja nie dała takiego V); zmiana 0,026 (p 0,985), format 0,047 (p 0,535), źródło etykiety 0,054 (p 0,299), kwartał 0,048 (p 0,432) | obalił (linia, warunki, kamera, kolekcja); nie obalił (zmiana, format, źródło etykiety, kwartał) |
| K2 | Przewaga linii 1 wśród zdjęć wad bierze się stąd, że linia 1 ma więcej wad na sortowni | udział linii 1 w odrzutach MES każdego typu wady w okresie treningu (2025-03-03 – 2026-06-30, niezależne źródło) wobec udziału linii 1 wśród zdjęć tej klasy (tabele 9a, 9b) | różnica ponad 10 punktów procentowych w którejkolwiek klasie | MES: linia 1 ma 33,2-33,4% odrzutów każdego typu; zdjęcia: 85,0% w każdej klasie; różnica 51,6-51,8 pp | obalił |
| K3 | Związek klasy z kolekcją wynika tylko z linii (kolekcje robi się na jednej albo dwóch liniach, tabela 6b) | V Craméra klasa × kolekcja osobno w każdej linii, permutacje etykiet w obrębie linii (tabela 10) | p < 0,01 w którejkolwiek linii | linia 1: V 0,068, p 0,355; linia 2: 0,097, p 0,444; linia 3: 0,076, p 0,884 | nie obalił |
| K4 | Warunki oświetlenia widać w samych pikselach, bez modelu | jasność karty szarości 18% (kwadrat x 10-25, y 294-309) na zdjęciach treningu; reguła: próg w połowie między medianami obu warunków (tabela 11) | reguła trafia w mniej niż 95% zdjęć | 100,0% trafnie; jasność karty 116,8-118,3 (`L1_zimne`) wobec 84,3-85,7 (`L23_cieple`), zakresy się nie stykają | nie obalił |

### Tabela 2. Zbiory zdjęć

Pulę dzielę według kolumny `strumien`. `tasma` to zdjęcia losowe z taśmy, a `pojemnik_do_decyzji` to zdjęcia, które
kontroler odłożył do brygadzisty, więc nie są próbą losową.

| Zbiór | Zdjęcia | Z etykietą | Klasy | Od | Do | Linie | Kolekcje | Partie |
|---|---|---|---|---|---|---|---|---|
| trening | 2 200 | 2 200 | 6 | 2025-03-03 | 2026-06-30 | 1, 2, 3 | 6 | 1 692 |
| test_A | 440 | 440 | 6 | 2025-03-03 | 2026-06-29 | 1, 2, 3 | 6 | 413 |
| test_B | 600 | 600 | 6 | 2026-09-01 | 2026-09-30 | 2, 3 | 5 | 176 |
| test_nowa | 60 | 60 | 2 | 2026-08-01 | 2026-09-29 | 3 | 4 | 51 |
| pula: tasma | 3 000 | 0 | 0 | 2026-07-01 | 2026-09-30 | 1, 2, 3 | 6 | 812 |
| pula: pojemnik_do_decyzji | 3 000 | 0 | 0 | 2026-07-01 | 2026-09-30 | 1, 2, 3 | 6 | 816 |

### Tabela 3. Zdjęcia w zbiorach i klasach

| Klasa | trening | test_A | test_B | test_nowa | pula | razem |
|---|---|---|---|---|---|---|
| ok | 1 200 (54,5%) | 240 (54,5%) | 300 (50,0%) | 30 (50,0%) | – | 1 770 |
| pekniecie | 200 (9,1%) | 40 (9,1%) | 60 (10,0%) | – | – | 300 |
| odprysk | 200 (9,1%) | 40 (9,1%) | 60 (10,0%) | – | – | 300 |
| plama_szkliwa | 200 (9,1%) | 40 (9,1%) | 60 (10,0%) | – | – | 300 |
| odchylka_odcienia | 200 (9,1%) | 40 (9,1%) | 60 (10,0%) | – | – | 300 |
| wypaczenie | 200 (9,1%) | 40 (9,1%) | 60 (10,0%) | – | – | 300 |
| (bez etykiety) | – | – | – | – | 6 000 (100,0%) | 6 000 |
| naklucie_szkliwa | – | – | – | 30 (50,0%) | – | 30 |
| razem | 2 200 | 440 | 600 | 60 | 6 000 | 9 300 |

Zdjęcia nie są próbą z taśmy: w treningu wady to 45,5% zdjęć, a na sortowni odrzuca się 3,46% płytek (tabela 9b).
Proporcje klas ustalił ten, kto układał zbiory, więc trafność na tych zbiorach nie mówi, ile płytek z wadą przejdzie
dziennie przez linię.

### Tabela 4a. Trening: linia, oświetlenie i kamera w klasach

Warunki oświetlenia i kamera wynikają z linii (Z6), więc ta tabela pokazuje wszystkie trzy kolumny naraz. Tabela 4b
łączy linie 2 i 3, które mają to samo oświetlenie.

| Klasa | Zdjęcia | linia 1 · L1_zimne · kamera A | linia 2 · L23_cieple · kamera B | linia 3 · L23_cieple · kamera B |
|---|---|---|---|---|
| ok | 1 200 | 300 (25,0%) | 443 (36,9%) | 457 (38,1%) |
| pekniecie | 200 | 170 (85,0%) | 13 (6,5%) | 17 (8,5%) |
| odprysk | 200 | 170 (85,0%) | 17 (8,5%) | 13 (6,5%) |
| plama_szkliwa | 200 | 170 (85,0%) | 16 (8,0%) | 14 (7,0%) |
| odchylka_odcienia | 200 | 170 (85,0%) | 14 (7,0%) | 16 (8,0%) |
| wypaczenie | 200 | 170 (85,0%) | 18 (9,0%) | 12 (6,0%) |
| wady razem | 1 000 | 850 (85,0%) | 78 (7,8%) | 72 (7,2%) |
| razem | 2 200 | 1 150 (52,3%) | 521 (23,7%) | 529 (24,0%) |

### Tabela 4b. Trening: warunki oświetlenia w klasach

| Klasa | Zdjęcia | L1_zimne | L23_cieple |
|---|---|---|---|
| ok | 1 200 | 300 (25,0%) | 900 (75,0%) |
| pekniecie | 200 | 170 (85,0%) | 30 (15,0%) |
| odprysk | 200 | 170 (85,0%) | 30 (15,0%) |
| plama_szkliwa | 200 | 170 (85,0%) | 30 (15,0%) |
| odchylka_odcienia | 200 | 170 (85,0%) | 30 (15,0%) |
| wypaczenie | 200 | 170 (85,0%) | 30 (15,0%) |
| wady razem | 1 000 | 850 (85,0%) | 150 (15,0%) |
| razem | 2 200 | 1 150 (52,3%) | 1 050 (47,7%) |

### Tabela 5. Trening: zmiana w klasach

| Klasa | Zdjęcia | A | B | C |
|---|---|---|---|---|
| ok | 1 200 | 395 (32,9%) | 423 (35,2%) | 382 (31,8%) |
| pekniecie | 200 | 67 (33,5%) | 65 (32,5%) | 68 (34,0%) |
| odprysk | 200 | 70 (35,0%) | 67 (33,5%) | 63 (31,5%) |
| plama_szkliwa | 200 | 62 (31,0%) | 69 (34,5%) | 69 (34,5%) |
| odchylka_odcienia | 200 | 69 (34,5%) | 68 (34,0%) | 63 (31,5%) |
| wypaczenie | 200 | 62 (31,0%) | 66 (33,0%) | 72 (36,0%) |
| wady razem | 1 000 | 330 (33,0%) | 335 (33,5%) | 335 (33,5%) |
| razem | 2 200 | 725 (33,0%) | 758 (34,5%) | 717 (32,6%) |

### Tabela 6a. Trening: kolekcja w klasach

| Klasa | Zdjęcia | Beton Loft | Carrara | Dąb Natura | Grafit | Mono Biały | Terra |
|---|---|---|---|---|---|---|---|
| ok | 1 200 | 228 (19,0%) | 184 (15,3%) | 266 (22,2%) | 70 (5,8%) | 192 (16,0%) | 260 (21,7%) |
| pekniecie | 200 | 53 (26,5%) | 40 (20,0%) | 11 (5,5%) | 47 (23,5%) | 44 (22,0%) | 5 (2,5%) |
| odprysk | 200 | 64 (32,0%) | 53 (26,5%) | 10 (5,0%) | 38 (19,0%) | 27 (13,5%) | 8 (4,0%) |
| plama_szkliwa | 200 | 44 (22,0%) | 42 (21,0%) | 10 (5,0%) | 44 (22,0%) | 50 (25,0%) | 10 (5,0%) |
| odchylka_odcienia | 200 | 55 (27,5%) | 45 (22,5%) | 10 (5,0%) | 39 (19,5%) | 42 (21,0%) | 9 (4,5%) |
| wypaczenie | 200 | 62 (31,0%) | 47 (23,5%) | 5 (2,5%) | 43 (21,5%) | 33 (16,5%) | 10 (5,0%) |
| wady razem | 1 000 | 278 (27,8%) | 227 (22,7%) | 46 (4,6%) | 211 (21,1%) | 196 (19,6%) | 42 (4,2%) |
| razem | 2 200 | 506 (23,0%) | 411 (18,7%) | 312 (14,2%) | 281 (12,8%) | 388 (17,6%) | 302 (13,7%) |

### Tabela 6b. Trening: na których liniach jest kolekcja

Dąb Natura i Terra powstają tylko na liniach 2 i 3, a Grafit tylko na linii 1. Dlatego Dąb Natura i Terra mają mało
zdjęć wad, a Grafit mało zdjęć `ok` (tabela 6a). W obrębie jednej linii kolekcja nie wiąże się z klasą (K3, tabela 10).

| Kolekcja | Linie |
|---|---|
| Beton Loft | 1, 2 |
| Carrara | 1, 3 |
| Dąb Natura | 2, 3 |
| Grafit | 1 |
| Mono Biały | 1, 3 |
| Terra | 2, 3 |

### Tabela 7a. Zbiory: linia, oświetlenie i kamera (bez podziału na klasę)

Test_B nie ma ani jednego zdjęcia z linii 1, więc wszystkie jego wady, po 60 w klasie (tabela 3), pochodzą z ciepłego
światła. W treningu takich zdjęć jest po 30 w klasie (tabela 4b). Test_A ma te same proporcje linii co trening.

| Zbiór | Zdjęcia | linia 1 · L1_zimne · kamera A | linia 2 · L23_cieple · kamera B | linia 3 · L23_cieple · kamera B |
|---|---|---|---|---|
| trening | 2 200 | 1 150 (52,3%) | 521 (23,7%) | 529 (24,0%) |
| test_A | 440 | 230 (52,3%) | 99 (22,5%) | 111 (25,2%) |
| test_B | 600 | 0 (0,0%) | 286 (47,7%) | 314 (52,3%) |
| test_nowa | 60 | 0 (0,0%) | 0 (0,0%) | 60 (100,0%) |
| pula: tasma | 3 000 | 1 002 (33,4%) | 999 (33,3%) | 999 (33,3%) |
| pula: pojemnik_do_decyzji | 3 000 | 970 (32,3%) | 961 (32,0%) | 1 069 (35,6%) |
| razem | 9 300 | 3 352 (36,0%) | 2 866 (30,8%) | 3 082 (33,1%) |

### Tabela 7b. Zbiory: zmiana (bez podziału na klasę)

| Zbiór | Zdjęcia | A | B | C |
|---|---|---|---|---|
| trening | 2 200 | 725 (33,0%) | 758 (34,5%) | 717 (32,6%) |
| test_A | 440 | 155 (35,2%) | 134 (30,5%) | 151 (34,3%) |
| test_B | 600 | 184 (30,7%) | 210 (35,0%) | 206 (34,3%) |
| test_nowa | 60 | 21 (35,0%) | 23 (38,3%) | 16 (26,7%) |
| pula: tasma | 3 000 | 966 (32,2%) | 1 028 (34,3%) | 1 006 (33,5%) |
| pula: pojemnik_do_decyzji | 3 000 | 987 (32,9%) | 1 004 (33,5%) | 1 009 (33,6%) |
| razem | 9 300 | 3 038 (32,7%) | 3 157 (33,9%) | 3 105 (33,4%) |

### Tabela 7c. Zbiory: kolekcja (bez podziału na klasę)

| Zbiór | Zdjęcia | Beton Loft | Carrara | Dąb Natura | Grafit | Mono Biały | Terra |
|---|---|---|---|---|---|---|---|
| trening | 2 200 | 506 (23,0%) | 411 (18,7%) | 312 (14,2%) | 281 (12,8%) | 388 (17,6%) | 302 (13,7%) |
| test_A | 440 | 87 (19,8%) | 83 (18,9%) | 64 (14,5%) | 65 (14,8%) | 88 (20,0%) | 53 (12,0%) |
| test_B | 600 | 105 (17,5%) | 85 (14,2%) | 157 (26,2%) | 0 (0,0%) | 95 (15,8%) | 158 (26,3%) |
| test_nowa | 60 | 0 (0,0%) | 18 (30,0%) | 9 (15,0%) | 0 (0,0%) | 19 (31,7%) | 14 (23,3%) |
| pula: tasma | 3 000 | 592 (19,7%) | 486 (16,2%) | 526 (17,5%) | 261 (8,7%) | 497 (16,6%) | 638 (21,3%) |
| pula: pojemnik_do_decyzji | 3 000 | 579 (19,3%) | 473 (15,8%) | 500 (16,7%) | 267 (8,9%) | 529 (17,6%) | 652 (21,7%) |
| razem | 9 300 | 1 869 (20,1%) | 1 556 (16,7%) | 1 568 (16,9%) | 874 (9,4%) | 1 616 (17,4%) | 1 817 (19,5%) |

### Tabela 8. Trening: siła związku klasy z warunkami zdjęcia (sprawdzian K1)

| Kolumna | Wartości | V Craméra | V po permutacji: mediana | V po permutacji: 99. percentyl | Permutacje z V ≥ danych | p | Werdykt |
|---|---|---|---|---|---|---|---|
| linia | 3 | 0,423 | 0,047 | 0,072 | 0 | 0,001 | obalił |
| warunki | 2 | 0,598 | 0,046 | 0,083 | 0 | 0,001 | obalił |
| kamera | 2 | 0,598 | 0,046 | 0,083 | 0 | 0,001 | obalił |
| zmiana | 3 | 0,026 | 0,046 | 0,074 | 985 | 0,985 | nie obalił |
| rodzina_kolekcji | 6 | 0,190 | 0,047 | 0,064 | 0 | 0,001 | obalił |
| format | 4 | 0,047 | 0,047 | 0,068 | 535 | 0,535 | nie obalił |
| zrodlo_etykiety | 2 | 0,054 | 0,045 | 0,084 | 298 | 0,299 | nie obalił |
| kwartal | 6 | 0,048 | 0,047 | 0,062 | 431 | 0,432 | nie obalił |

p = 0,001 to najmniejsza wartość możliwa przy 1 000 permutacjach (żadna nie dała V równego albo większego niż dane).

### Tabela 9a. Linie wśród zdjęć wad w treningu a odrzuty na sortowni w MES 2025-03-03 – 2026-06-30 (sprawdzian K2)

Odrzuty MES to płytki odrzucone przez kontrolerów w każdej godzinie (`mes_sortownia_godz`, kolumny `odrzut_*`), w tym
samym okresie co zdjęcia treningu. `odrzut_plama` odpowiada klasie `plama_szkliwa`, a `odrzut_odcien` klasie
`odchylka_odcienia`.

| Klasa | Odrzuty MES | MES: linia 1 | MES: linia 2 | MES: linia 3 | Zdjęcia w treningu | Zdjęcia: linia 1 | Zdjęcia: linia 2 | Zdjęcia: linia 3 | Różnica linii 1 (pp) | Werdykt |
|---|---|---|---|---|---|---|---|---|---|---|
| pekniecie | 401 898 | 33,3% | 33,3% | 33,4% | 200 | 85,0% | 6,5% | 8,5% | 51,7 | obalił |
| odprysk | 451 727 | 33,2% | 33,4% | 33,4% | 200 | 85,0% | 8,5% | 6,5% | 51,8 | obalił |
| plama_szkliwa | 352 321 | 33,3% | 33,3% | 33,4% | 200 | 85,0% | 8,0% | 7,0% | 51,7 | obalił |
| odchylka_odcienia | 302 096 | 33,4% | 33,3% | 33,3% | 200 | 85,0% | 7,0% | 8,0% | 51,6 | obalił |
| wypaczenie | 250 772 | 33,3% | 33,2% | 33,4% | 200 | 85,0% | 9,0% | 6,0% | 51,7 | obalił |
| wady razem | 1 758 814 | 33,3% | 33,3% | 33,4% | 1 000 | 85,0% | 7,8% | 7,2% | 51,7 | obalił |

### Tabela 9b. Odsetek odrzutów w MES i odsetek wad na zdjęciach treningu w każdej linii

| Linia | Płytki (MES) | Odrzuty z 5 typów wad (MES) | Odsetek odrzutów (MES) | Zdjęcia w treningu | Zdjęcia wad | Odsetek wad na zdjęciach |
|---|---|---|---|---|---|---|
| 1 | 16 937 890 | 585 393 | 3,46% | 1 150 | 850 | 73,9% |
| 2 | 16 936 093 | 586 279 | 3,46% | 521 | 78 | 15,0% |
| 3 | 16 936 485 | 587 142 | 3,47% | 529 | 72 | 13,6% |
| razem | 50 810 468 | 1 758 814 | 3,46% | 2 200 | 1 000 | 45,5% |

### Tabela 10. Trening: klasa a kolekcja w obrębie jednej linii (sprawdzian K3)

Linie 2 i 3 mają mało zdjęć wad (78 i 72), więc ten sprawdzian wykryje tylko silny związek. Werdykt „nie obalił” znaczy,
że w danych nie ma śladu związku klasy z kolekcją poza linią, a nie że takiego związku na pewno nie ma.

| Linia | Zdjęcia | Zdjęcia wad | Kolekcje | V Craméra klasa × kolekcja | V po permutacji: 99. percentyl | p | Werdykt |
|---|---|---|---|---|---|---|---|
| 1 | 1 150 | 850 | Beton Loft, Carrara, Grafit, Mono Biały | 0,068 | 0,094 | 0,355 | nie obalił |
| 2 | 521 | 78 | Beton Loft, Dąb Natura, Terra | 0,097 | 0,144 | 0,444 | nie obalił |
| 3 | 529 | 72 | Carrara, Dąb Natura, Mono Biały, Terra | 0,076 | 0,137 | 0,884 | nie obalił |

### Tabela 11. Trening: karta szarości według warunków oświetlenia (sprawdzian K4)

Jasność to średnia z kwadratu 16 × 16 px wewnątrz karty szarości (0 = czerń, 255 = biel; wagi kanałów 0,299, 0,587
i 0,114). Odchylenie jasności wewnątrz kwadratu wynosi najwyżej 2,6, więc kwadrat na każdym zdjęciu trafia w samą kartę.
Pod zimnym światłem karta jest jasnoszara i neutralna (R ≈ G ≈ B). Pod ciepłym jest ciemniejsza i ma ciepły odcień
(R wyraźnie większe niż B). Kolor płytki na zdjęciu zależy więc od lampy. To ważne dla klasy `odchylka_odcienia`,
bo instrukcja ocenia odcień względem karty szarości.

| Warunki | Zdjęcia | Jasność karty: min | Jasność karty: mediana | Jasność karty: max | Średni kolor karty (R; G; B) | Odchylenie jasności w kwadracie: mediana | Odchylenie jasności w kwadracie: max | Reguła progu: trafnie |
|---|---|---|---|---|---|---|---|---|
| L1_zimne | 1 150 | 116,8 | 117,6 | 118,3 | 117,2; 117,8; 117,5 | 1,3 | 2,3 | 100,0% |
| L23_cieple | 1 050 | 84,3 | 85,0 | 85,7 | 91,9; 83,9; 72,6 | 1,5 | 2,6 | 100,0% |

### Tabela 12. Pliki zdjęć a metadane (sprawdziany Z1, Z2, Z7)

| Zbiór | Wiersze metadanych | Powtórzone id | Pliki w katalogu | Wiersze bez pliku | Plik w innym katalogu | Pliki bez wiersza | Inne niż JPEG 320×320 RGB | Z identyczną kopią w zbiorze | Z identyczną kopią w innym zbiorze |
|---|---|---|---|---|---|---|---|---|---|
| trening | 2 200 | 0 | 2 200 | 0 | 0 | 0 | 0 | 0 | 0 |
| test_A | 440 | 0 | 440 | 0 | 0 | 0 | 0 | 0 | 0 |
| test_B | 600 | 0 | 600 | 0 | 0 | 0 | 0 | 0 | 0 |
| pula | 6 000 | 0 | 6 000 | 0 | 0 | 0 | 0 | 0 | 0 |
| test_nowa | 60 | 0 | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| razem | 9 300 | 0 | 9 300 | 0 | 0 | 0 | 0 | 0 | 0 |

### Tabela 13a. Etykiety, strumień i źródło etykiety w zbiorach (sprawdzian Z3)

| Zbiór | Zdjęcia | Z etykietą | Ze strumieniem | Ze źródłem etykiety | Z polem krytyczna |
|---|---|---|---|---|---|
| pula | 6 000 | 0 | 6 000 | 0 | 0 |
| test_A | 440 | 440 | 0 | 440 | 440 |
| test_B | 600 | 600 | 0 | 600 | 600 |
| test_nowa | 60 | 60 | 0 | 60 | 60 |
| trening | 2 200 | 2 200 | 0 | 2 200 | 2 200 |

### Tabela 13b. Klasa a pole krytyczna (sprawdzian Z4)

| Klasa | Krytyczna | Zdjęcia |
|---|---|---|
| naklucie_szkliwa | nie | 30 |
| odchylka_odcienia | nie | 300 |
| odprysk | tak | 300 |
| ok | nie | 1 770 |
| pekniecie | tak | 300 |
| plama_szkliwa | nie | 300 |
| wypaczenie | nie | 300 |

### Tabela 13c. Partia zdjęcia w ERP i MES (sprawdzian Z5)

| Zdjęcia | Z partią w erp_partie | Linia, zmiana, kolekcja albo format inne niż w erp_partie | Z godziną w mes_sortownia_godz | Partia albo zmiana inna niż w MES |
|---|---|---|---|---|
| 9 300 | 9 300 | 0 | 9 300 | 0 |

### Tabela 13d. Linia, warunki oświetlenia i kamera (sprawdzian Z6)

| Linia | Różne warunki | Warunki | Różne kamery | Kamera | Zdjęcia |
|---|---|---|---|---|---|
| 1 | 1 | L1_zimne | 1 | A | 3 352 |
| 2 | 1 | L23_cieple | 1 | B | 2 866 |
| 3 | 1 | L23_cieple | 1 | B | 3 082 |

### Tabela 14. Zdjęcia z partii, z których są też zdjęcia treningowe (sprawdzian Z8)

Partia to linia × doba × zmiana z jednym SKU i jednym dostawcą szkliwa (`erp_partie`), a instrukcja wad przy odchyłce
odcienia przewiduje przesortowanie całej partii. Zdjęcie z test_A z partii obecnej w treningu może więc być podobne do
zdjęć już widzianych w treningu i łatwiejsze niż zdjęcie z nowej partii (to hipoteza; sprawdzi ją ocena pierwszej wersji
osobno dla zdjęć z partii wspólnych i nowych).

| Zbiór | Zdjęcia | Zdjęcia z partii obecnej w treningu | Partie | Partie wspólne z treningiem |
|---|---|---|---|---|
| test_A | 440 | 188 | 413 | 174 |
| test_B | 600 | 0 | 176 | 0 |
| test_nowa | 60 | 0 | 51 | 0 |
| pula: tasma | 3 000 | 0 | 812 | 0 |
| pula: pojemnik_do_decyzji | 3 000 | 0 | 816 | 0 |

### Rysunek 1. Przykładowe zdjęcia każdej klasy

![Po trzy zdjęcia każdej klasy ze zbioru treningowego, po jednym z każdej linii](img/c3_przyklady.png)

Plik: `docs/img/c3_przyklady.png`. Każda klasa ma trzy zdjęcia z treningu, po jednym losowym zdjęciu z każdej linii
(ziarno 2026). Dobrałem je według linii, żeby było widać oba oświetlenia. Rysunek nie oddaje więc proporcji: w treningu
85,0% zdjęć wad pochodzi z linii 1 (tabela 4a). Identyfikatory zdjęć są nad zdjęciami i w `tabele_c3_zbiory.md`. To,
co widać na siatce, jest obserwacją z 18 zdjęć, a nie liczbą. Zdjęcia z linii 1 mają ciemnoszare tło, a z linii 2 i 3
beżowe. Pęknięcie, odprysk i plama są widoczne. Odchyłki odcienia bez wzorca kolekcji nie widać. Wypaczenie widać tylko
na płytkach błyszczących (wygięte odbicie lampy). Na matowej płytce Beton Loft (IMG-008027) nic go nie zdradza.

## SQL i kod

Wszystkie liczby, werdykty i rysunek odtwarza jedno polecenie z katalogu głównego repozytorium. Baza `glazurex.duckdb`
musi istnieć (budowa: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_zbiory
```

Skrypt `api/api/ai/wady_model/evals/c3_zbiory.py` czyta bazę tylko do odczytu, a zdjęcia przez adapter
`api/api/adapters/pliki/zdjecia.py` (tylko odczyt, tylko `data/obrazy/`). Zapisuje `wyniki_c3_zbiory.json`,
`tabele_c3_zbiory.md` i `docs/img/c3_przyklady.png`, a przy każdym uruchomieniu daje te same pliki. Testy funkcji:
`poetry run pytest api/tests/test_c3_zbiory.py`. Nazwa zapytania zaczyna się od numeru tabeli. Tabeli 1 nie liczy żadne
zapytanie: zbiera wyniki pozostałych tabel, a werdykty liczą funkcje `sprawdziany_metadanych` i `sprawdzian_k*`. Część
liczb pochodzi z kodu, a nie z SQL:

- **Tabela 3 i tabele 4-7**: zapytania niżej; pandas tylko przestawia wyniki w tabelę i liczy udziały w wierszu
  (`tabela_klas`, `tabela_rozkladu`).
- **Tabela 8 (K1)**: `permutacje_etykiet` na wierszach zapytania `8_trening` liczy V Craméra klasy z każdą kolumną
  i 1 000 razy powtarza rachunek po przetasowaniu etykiet (`numpy.random.default_rng(2026)`). p = (1 + liczba permutacji
  z V ≥ danych) / 1 001.
- **Tabele 9a i 9b (K2)**: `sprawdzian_k2` i `odrzuty_mes_w_liniach` łączą zapytanie `9_mes_linie` (MES) z liczbą
  zdjęć z `8_trening`.
- **Tabela 10 (K3)**: `sprawdzian_k3`, to samo co K1, ale osobno w każdej linii (permutacje w obrębie linii).
- **Tabela 11 (K4)**: `statystyki_karty` wczytuje każde zdjęcie treningu i uśrednia kwadrat `KARTA_SZAROSCI`
  (x 10-25, y 294-309; kartę znalazłem, odczytując piksele kilku zdjęć). `sprawdzian_k4` ustawia próg w połowie między
  medianami jasności obu warunków.
- **Tabela 12 (Z1, Z2, Z7)**: `przeglad_plikow` zestawia listę plików JPEG w `data/obrazy/<zbiór>/` z zapytaniem
  `12_metadane_plikow`, odczytuje format, wymiary i tryb kolorów każdego pliku i porównuje skróty MD5.
- **Rysunek 1**: `wybierz_przyklady` (po jednym losowym zdjęciu z każdej pary klasa × linia w treningu, ziarno 2026)
  i `rysuj_siatke`.

Zapytania (kopia `ZAPYTANIA` z `c3_zbiory.py`; baza `glazurex.duckdb`):

### Zapytanie 2_zbiory

```sql
SELECT CASE WHEN zbior = 'pula' THEN 'pula: ' || strumien ELSE zbior END AS zbior,
       count(*) AS zdjecia,
       count(etykieta) AS z_etykieta,
       count(DISTINCT etykieta) AS klasy,
       min(data_czas)::DATE::VARCHAR AS od,
       max(data_czas)::DATE::VARCHAR AS "do",
       array_to_string(list_sort(list_distinct(list(linia::VARCHAR))), ', ') AS linie,
       count(DISTINCT rodzina_kolekcji) AS kolekcje,
       count(DISTINCT id_partii) AS partie
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
```

### Zapytanie 3_klasy

```sql
SELECT zbior, coalesce(etykieta, '(bez etykiety)') AS klasa, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 4a_trening_linia

```sql
SELECT etykieta AS klasa, 'linia ' || linia || ' · ' || warunki || ' · kamera ' || kamera AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 4b_trening_warunki

```sql
SELECT etykieta AS klasa, warunki AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 5_trening_zmiana

```sql
SELECT etykieta AS klasa, zmiana AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 6_trening_kolekcja

```sql
SELECT etykieta AS klasa, rodzina_kolekcji AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 6b_kolekcja_linie

```sql
SELECT rodzina_kolekcji, array_to_string(list_sort(list_distinct(list(linia::VARCHAR))), ', ') AS linie
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY 1
ORDER BY 1
```

### Zapytanie 7a_zbiory_linia

```sql
SELECT CASE WHEN zbior = 'pula' THEN 'pula: ' || strumien ELSE zbior END AS zbior, 'linia ' || linia || ' · ' || warunki || ' · kamera ' || kamera AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 7b_zbiory_zmiana

```sql
SELECT CASE WHEN zbior = 'pula' THEN 'pula: ' || strumien ELSE zbior END AS zbior, zmiana AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 7c_zbiory_kolekcja

```sql
SELECT CASE WHEN zbior = 'pula' THEN 'pula: ' || strumien ELSE zbior END AS zbior, rodzina_kolekcji AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 8_trening

```sql
SELECT id_zdjecia, sciezka, etykieta AS klasa, linia::VARCHAR AS linia, warunki, kamera, zmiana, rodzina_kolekcji,
       format, zrodlo_etykiety, year(data_czas) || '-Q' || quarter(data_czas) AS kwartal
FROM metadane_zdjec
WHERE zbior = 'trening'
ORDER BY id_zdjecia
```

### Zapytanie 9_mes_linie

```sql
WITH okres AS (
    SELECT min(data_czas)::DATE AS od, max(data_czas)::DATE AS "do" FROM metadane_zdjec WHERE zbior = 'trening'
),
mes AS (
    SELECT linia,
           sum(plytek) AS plytki,
           sum(odrzut_pekniecie) AS pekniecie,
           sum(odrzut_odprysk) AS odprysk,
           sum(odrzut_plama) AS plama_szkliwa,
           sum(odrzut_odcien) AS odchylka_odcienia,
           sum(odrzut_wypaczenie) AS wypaczenie
    FROM mes_sortownia_godz, okres
    WHERE data BETWEEN okres.od AND okres."do"
    GROUP BY linia
)
SELECT linia::VARCHAR AS linia, klasa, odrzuty, plytki, (SELECT od::VARCHAR FROM okres) AS od,
       (SELECT "do"::VARCHAR FROM okres) AS "do"
FROM (UNPIVOT mes ON pekniecie, odprysk, plama_szkliwa, odchylka_odcienia, wypaczenie INTO NAME klasa VALUE odrzuty)
ORDER BY klasa, linia
```

### Zapytanie 12_metadane_plikow

```sql
SELECT id_zdjecia, zbior, sciezka FROM metadane_zdjec ORDER BY id_zdjecia
```

### Zapytanie 13a_etykiety_w_zbiorach

```sql
SELECT zbior, count(*) AS zdjecia, count(etykieta) AS z_etykieta, count(strumien) AS ze_strumieniem,
       count(zrodlo_etykiety) AS ze_zrodlem_etykiety, count(krytyczna) AS z_polem_krytyczna
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
```

### Zapytanie 13b_krytyczna

```sql
SELECT etykieta AS klasa, krytyczna, count(*) AS zdjecia
FROM metadane_zdjec
WHERE etykieta IS NOT NULL
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 13c_partie

```sql
SELECT count(*) AS zdjecia,
       count(p.id_partii) AS z_partia_w_erp,
       count(*) FILTER (WHERE p.linia <> m.linia OR p.zmiana <> m.zmiana
                        OR p.rodzina_kolekcji <> m.rodzina_kolekcji OR p.format <> m.format) AS niezgodne_z_erp,
       count(s.id_partii) AS z_godzina_w_mes,
       count(*) FILTER (WHERE s.id_partii <> m.id_partii OR s.zmiana <> m.zmiana) AS niezgodne_z_mes
FROM metadane_zdjec m
LEFT JOIN erp_partie p ON p.id_partii = m.id_partii
LEFT JOIN mes_sortownia_godz s ON s.linia = m.linia AND s.data = m.data_czas::DATE AND s.godzina = hour(m.data_czas)
```

### Zapytanie 13d_linia_warunki

```sql
SELECT linia, count(DISTINCT warunki) AS rozne_warunki, min(warunki) AS warunki, count(DISTINCT kamera) AS rozne_kamery,
       min(kamera) AS kamera, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
```

### Zapytanie 14_partie_wspolne

```sql
WITH tr AS (SELECT DISTINCT id_partii FROM metadane_zdjec WHERE zbior = 'trening')
SELECT CASE WHEN m.zbior = 'pula' THEN 'pula: ' || m.strumien ELSE m.zbior END AS zbior,
       count(*) AS zdjecia,
       count(tr.id_partii) AS z_partii_treningu,
       count(DISTINCT m.id_partii) AS partie,
       count(DISTINCT tr.id_partii) AS partie_wspolne
FROM metadane_zdjec m
LEFT JOIN tr ON tr.id_partii = m.id_partii
WHERE m.zbior <> 'trening'
GROUP BY 1
ORDER BY 1
```

## Decyzje podjęte bez właściciela danych

- **Zbiory testowe tylko liczone, nie badane.** Liczby zdjęć w klasach podaję dla każdego zbioru, bo o to prosiło
  zadanie. Warunki zdjęć w testach opisuję tylko dla całego zbioru, bez podziału na klasę (zasada 1: testy tylko do
  oceny). Nie wiem więc, czy test_A powtarza skrzywienie treningu w obrębie klas. Sprawdzi to dopiero ocena pierwszej
  wersji w podziale na linię.
- **Przykłady tylko z treningu, po jednym z każdej linii.** Przy losowaniu 3 zdjęć z całej klasy wady pochodziłyby
  głównie z linii 1, a `ok` głównie z linii 2 i 3, więc rysunek pokazywałby różnicę światła zamiast różnicy wad.
  Proporcje podaje podpis rysunku i tabela 4a.
- **Pulę dzielę według `strumien`.** Zdjęcia z pojemnika „do decyzji” to nie próba losowa (CLAUDE.md), więc opisuję je
  osobno.
- **Pillow jako zależność projektu** (`poetry add pillow`). Był już zainstalowany razem z matplotlib, ale skrypt i
  adapter `api/api/adapters/pliki/zdjecia.py` korzystają z niego bezpośrednio.

## Pytania

- Do Grzegorza Lisa: czym jest `naklucie_szkliwa` (30 zdjęć w test_nowa, pole `krytyczna` = nie)? Czy to nowa wada
  z 2026 roku i co stacja ma robić z płytką, której wady model nie zna: odłożyć do pojemnika „do decyzji”?
- Do Grzegorza Lisa: jak kontroler rozpoznaje wypaczenie matowej płytki na zdjęciu z góry, skoro instrukcja każe
  oceniać tylko krawędzie (przyłożenie łaty)? Na matowej płytce z rysunku 1 wypaczenia nie widać.
- Do właściciela zbiorów: dlaczego zdjęcia wad do treningu pochodzą głównie z linii 1? Czy z linii 2 i 3 są w
  archiwum stacji inne zdjęcia wad z okresu treningu, które można dołożyć?
- Do właściciela zbiorów: czy test_A wylosowano z tej samej puli co trening (ten sam okres, 174 wspólne partie)? Jeśli
  tak, wynik na test_A należy czytać jako górną granicę, a o wdrożeniu rozstrzygać test_B.
