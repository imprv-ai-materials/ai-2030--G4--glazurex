# C1: Persony z warsztatu 2023 a segmenty Segmentacji v4

Data raportu: 2026-12-08 · Wersja: Segmentacja v4 (`versions/v2_hdbscan`), persony z `data/docs/persony_warsztat_2023.md`
(wrzesień 2023) · Stan danych: eksport z 2026-09-30, migawka t0 = 2026-09-30, zakupy z okna 2024-10-01 - 2026-09-30

## Wnioski

Z 12 person z warsztatu w danych zakupowych wyraźnie widać 3, każdą w jednym segmencie: fachowca z busem (persona 4)
w S1 (99,34% pasujących członków), łowczynię okazji online (8) w S9 (96,04%) i architektkę wnętrz (6) w S2 (87,07%,
ale to tylko 1 152 członków i 6,20% segmentu S2). Trzy persony trafiają do segmentów tylko częściowo (3 do S5 i S6,
10 do S7 i S9, 9 do S4 i S9, przy czym persona 9 zmienia werdykt przy łagodniejszych progach), a persony 1 i 2, czyli
zakup kompletu łazienki naraz w salonie, mają 5,99% i 5,18% członków rozłożonych na kilka segmentów salonowych, więc
to zachowanie przekrojowe, a nie segment. Czterech person dane nie odróżniają: eko-projektantka (11) i senior (12)
nie mają w kartotece certyfikatów, klasy antypoślizgowości ani uchwytów, inwestor (7) i przybliżenie seniora łapią
w danych głównie częstych kupujących z kartą wykonawcy (54,68% i 31,36% pasujących), a mała firma remontowa (5)
prawie nie występuje wśród członków Club (167 osób), bo firmy kupują jako kontrahenci B2B, których sprzedaży nie ma
w danych. Każde przypisanie przeszło test losowych segmentów (sprawdzian 1 nie obalił), a persony w tym samym
segmencie dane odróżniają (Jaccard najwyżej 0,176, sprawdzian 3 nie obalił). Dla Glazurexu znaczy to, że persony
z 2023 dobrze opisują tylko 3 z 10 segmentów, a 4 segmenty (S0, S3, S6, S8) nie mają żadnej persony, co warto wziąć
pod uwagę przy decyzji o nazwach segmentów.

## Tabele

**Jak liczymy.**

- Personę opisuję wyłącznie zachowaniem zakupowym z dokumentu: części „Czego szuka”, „Gdzie kupuje” i zdania o tym,
  jak persona kupuje. Wiek, płeć, rodzina, zawód, dochód i styl życia nie wchodzą do opisu.
- Każde zachowanie zamieniam na warunek na danych członka z okna 24 miesięcy, np. „kupuje często” to liczba zakupów
  co najmniej równa 75. percentylowi wszystkich członków, a „głównie X” to ponad połowa wartości zakupów. Progi biorę
  z rozkładu wszystkich 213 916 członków (tabela 3) albo ze słownictwa dokumentu, nie z profili segmentów. Warunki
  każdej persony są w tabeli 7, a słownik w `api/api/ai/segmentacja/evals/persony.py`.
- Członek pasuje do persony, gdy spełnia wszystkie jej warunki (persona z 1-3 warunkami) albo wszystkie oprócz jednego
  (persona z 4 i więcej warunkami).
- **Pokrycie** to odsetek członków segmentu, którzy pasują do persony. **Iloraz** to pokrycie w segmencie podzielone
  przez pokrycie wśród pozostałych członków; 1 oznacza brak związku z segmentem.
- **Segment persony (S\*)** to segment o najwyższym ilorazie. Persona **odpowiada** S\*, gdy iloraz wynosi co najmniej 2
  i w S\* jest co najmniej 50% pasujących członków. Persona pasuje **częściowo**, gdy iloraz wynosi co najmniej 1,5,
  a w S\* jest co najmniej 25% pasujących. W pozostałych przypadkach nie ma **odpowiednika**. Przy mniej niż 100
  pasujących członkach persona prawie nie występuje w danych.
- Reguły, słownik i sprawdziany zapisałem w kodzie przed pierwszym uruchomieniem. Profile segmentów znałem już
  z docs/c1_profile.md, dlatego progi biorę z rozkładu wszystkich członków. Tabele 9 i 10 dopisałem po pierwszym
  uruchomieniu: to opis, bez progów i bez werdyktu.
- Nazw segmentów jeszcze nie ustalamy. Segmenty mają numery modelu, a robocze nazwy z `docs/c1_karty_v2.json` podaję
  tylko dla orientacji: S0 „Zwroty po zakupie”, S1 „Salonowe zakupy wykonawcze”, S2 „Salonowe koszyki premium”,
  S3 „Promocyjne koszyki salonowe”, S4 „Rzadcy kupujący online”, S5 „Salonowe duże koszyki”, S6 „Jednorazowy salonowy
  koszyk”, S7 „Armatura wielokanałowo”, S8 „Salonowe koszyki płytek”, S9 „Promocyjne e-koszyki”.

### Tabela 1. Persona → segment → uzasadnienie → czego brakuje w danych

| Persona | Segment | Uzasadnienie (liczby z tabel 4, 5, 8, 9 i 11) | Czego brakuje w danych |
|---|---|---|---|
| 1. Młoda para z kredytem | **brak jednego segmentu** (najwyżej S8: iloraz 2,95, ale tylko 24,15% pasujących) | Zachowanie: komplet (płytki, ceramika, armatura) w jednym zakupie w salonie, w sobotę (w niedzielę salony prawie nie sprzedają). Tak kupiło 12 819 członków (5,99%), ale rozkładają się na S8 (24,2%), S5 (19,1%), S6 (15,6%), S2 (13,4%) i S1 (12,0%). Segmentacja dzieli ich po innych cechach (kody, premium, liczba zakupów), więc to zachowanie przekrojowe. | Doradztwo projektanta; przeglądanie e-sklepu przed wizytą (brak danych o odwiedzinach strony); porównywanie cen; czas namysłu przed zakupem. |
| 2. Rodzina po przeprowadzce | **brak jednego segmentu** (najwyżej S8: iloraz 2,44, 20,84% pasujących) | Zachowanie: komplet w jednym zakupie w salonie, bateria kuchenna (łazienka i kuchnia), głównie salon. Tak kupiło 11 082 członków (5,18%), rozłożonych na S1 (20,9%), S8 (20,8%), S5 (17,4%) i S2 (14,4%). Dane odróżniają ją od persony 1 (Jaccard 0,175), ale segmenty nie. | Przeznaczenie i trwałość płytek (podłoga czy ściana: kartoteka ma tylko format i wykończenie); dostawy z salonu (sposób dostawy, w tym transport paletowy, jest tylko przy zamówieniach e-sklepu); termin pod ekipę; odległość salonu od domu (dałoby się policzyć z miasta członka i salonu, nie policzono); „rozwiązania dla dzieci”. |
| 3. Remont po rodzicach | **częściowo S5** (iloraz 5,17; 32,80% pasujących), prawie tyle samo w S6 (33,8%) | Zachowanie: komplet w jednym zakupie w salonie, wszystkie zakupy w ciągu 42 dni, głównie salon. Tak kupiło 21 512 członków (10,06%), z medianą średniego zakupu 1 389,92 zł i 2 zakupów. To krótki, duży zakup salonowy, który model dzieli na S5 i S6. Werdykt nie zmienia się przy innych progach. | Kolor płytek (kartoteka ma kolekcje, nie kolory, więc „neutralnych kolorów” nie da się sprawdzić); wycena całości; kontakt telefoniczny z doradcą (kanał zakupu ma tylko wartości salon i e-sklep). |
| 4. Fachowiec z busem | **odpowiada S1** (iloraz 1 012,77; 99,34% pasujących; 45,15% członków S1) | Zachowanie: często (co najmniej 5 zakupów), małe zakupy (średnio do 454,48 zł netto), głównie chemia, kleje i płytki, karta wykonawcy (rabat), co najmniej 2 salony, rano w dni robocze; wystarczy 5 z 6 warunków. Pasuje 12 613 członków, w 99,94% z kartą wykonawcy, z medianą 16 zakupów. Przypisanie nie zmienia się przy innych progach. | Zakupy przed 9:00 (salony sprzedają od 9 do 19, więc „rano przed pracą” widać najwyżej jako 9-11; ten warunek spełnia 4,21% członków); czas obsługi i kolejka. Karta wykonawcy to stan z dnia eksportu. |
| 5. Mała firma remontowa | **praktycznie brak w danych Club** (167 członków, 0,08%; formalnie częściowo S2, 41,92% pasujących) | Zachowanie: hurtowe ilości płytek w jednym zakupie (co najmniej 23,85 m²), dostawy na co najmniej 2 adresy, transport paletowy. Tak kupuje 167 członków, a przy ostrzejszych progach 60, czyli mniej niż próg 100 (sprawdzian 2 obalił). Firmy remontowe kupują najpewniej jako kontrahenci B2B (w kartotece B2B jest 695 firm wykonawczych), a sprzedaż w danych obejmuje tylko członków Club. | Sprzedaż B2B (jest tylko kartoteka kontrahentów, bez transakcji); faktury zbiorcze; zamówienia telefoniczne; dostawy z salonu; dostępność towaru od ręki (brak stanów magazynowych w sprzedaży). |
| 6. Architektka wnętrz | **odpowiada S2** (iloraz 82,26; 87,07% pasujących), ale to wąska grupa: 6,20% członków S2 | Zachowanie: głównie płytki premium, ponad połowa m² płytek w formacie 60x120 (największy w kartotece), głównie salon. Tak kupuje 1 152 członków (0,54%), z medianą średniego zakupu 1 912,38 zł. Kto kupuje jak architektka, jest w S2, ale S2 to nie segment architektów. | Próbki (pozycje płytek mają medianę około 1 m², więc próbki nie da się odróżnić od zwykłego zakupu); opiekun klienta; ekspozycja premium w salonach; przyprowadzanie klientów i zamówienia w ich imieniu (klient kupuje na własną kartę); formaty większe niż 60x120. |
| 7. Inwestor apartamentowy | **formalnie odpowiada S1** (iloraz 24,93; 78,79% pasujących), ale **dane nie odróżniają go od wykonawcy** | Zachowanie: ta sama płytka kupiona w różnych dniach (powtarzalne zestawy), co najmniej 2 adresy dostawy, transport paletowy, zakupy w salonie i w e-sklepie; wystarczy 3 z 4. Pasuje 7 182 członków, ale 54,68% z nich ma kartę wykonawcy, a mediana to 18 zakupów, czyli zachowanie fachowca kupującego dla kilku klientów. Członkowie są inni niż przy personie 4 (Jaccard 0,176), ale ten sam segment. | Liczba lokali i cel zakupu (wynajem); sprzedaż B2B (w kartotece B2B jest 140 deweloperów, bez transakcji); porównywanie ofert innych dostawców; „estetyka pod zdjęcia”. |
| 8. Łowczyni okazji online | **odpowiada S9** (iloraz 78,35; 96,04% pasujących; 57,32% członków S9) | Zachowanie: głównie e-sklep, kod promocji w co najmniej połowie zakupów, drobne zakupy, zwroty z powodem „nie pasuje” albo „rezygnacja”, akcesoria; wystarczy 4 z 5. Pasuje 30 193 członków (14,11%), średnio 83,62% wartości w e-sklepie. Przypisanie nie zmienia się przy innych progach. | Aplikacja (urządzenia mają tylko typ mobile, desktop albo tablet, bez rozróżnienia aplikacji i przeglądarki); czytanie newsletterów (zakupy z kampanii Mailo są dopiero od 2025-07-02, a otwarcia maili tylko za Q3 2026, więc ich nie użyłem). |
| 9. Oszczędny wynajmujący | **częściowo S4** (iloraz 7,09; 27,65% pasujących), ale więcej pasujących w S9 (54,1%); **niestabilne** | Zachowanie: głównie e-sklep, rzadko (najwyżej 2 zakupy), ponad połowa pozycji z najtańszej ćwiartki cen kategorii, bez płytek (wymiana elementów); wystarczy 3 z 4. Pasuje 14 379 członków (6,72%). Przy łagodniejszych progach werdykt zmienia się na „brak odpowiednika” (sprawdzian 2 obalił). | Zakupy u konkurencji (market budowlany); porównywanie cen; powód zakupu (awaria); przywiązanie do marki. |
| 10. Majsterkowicz weekendowy | **częściowo S7** (iloraz 5,26; 44,28% pasujących), ale 51,1% pasujących jest w S9 | Zachowanie: głównie armatura, akcesoria i meble, ponad połowa zakupów w salonie w sobotę, jakiekolwiek zakupy w e-sklepie. Pasuje 6 326 członków (2,96%). Przypisanie nie zmienia się przy innych progach, ale persona dzieli się między S7 i S9. | Porady montażowe i samodzielny montaż; oglądanie poradników; „coraz częściej e-sklep” to zmiana w czasie, a liczyłem tylko, czy członek w ogóle kupuje w e-sklepie. |
| 11. Eko-świadoma projektantka | **brak cech w danych**, bez segmentu | Kartoteka nie ma żadnej cechy z opisu persony. „Produkcja lokalna” to w kartotece dokładnie wszystkie płytki (produkcja własna: 1 517 SKU płytek standard i 583 premium, żaden SKU innych kategorii), więc nie odróżnia nikogo poza tym, że kupuje płytki. | Certyfikaty ekologiczne, ślad węglowy, pochodzenie surowców, recykling opakowań, kolekcja „eko” i salony z jej ekspozycją. |
| 12. Senior przystosowujący łazienkę | **brak cech w danych**; przybliżenie wskazuje częściowo S1 (iloraz 5,66; 45,76% pasujących), ale to nie seniorzy | Przybliżenie: brodzik, mata antypoślizgowa, głównie salon. Pasuje 2 688 członków, z których 31,36% ma kartę wykonawcy, a mediana to 7 zakupów, czyli przybliżenie łapie częstych kupujących, w tym wykonawców, a nie osoby przystosowujące łazienkę. | Klasa antypoślizgowości płytek; uchwyty i poręcze (w kartotece jest tylko „uchwyt na papier”); brodzik bez progu (jest tylko „brodzik”); doradztwo i montaż. Wiek to demografia, więc nie wchodzi do opisu. |

### Tabela 2. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Przypisanie persony nie jest przypadkiem | 200 losowych przemieszań segmentów (ziarno 0); najwyższy iloraz w losowym podziale (tabela 8) | iloraz S\* ≤ 99. percentyl losowych | dla 11 person z warunkami iloraz S\* powyżej losowych, najbliżej przy personie 2: 2,44 wobec 1,18 | nie obalił (11 z 11) |
| 2 | Przypisanie nie zależy od dokładnych progów | warunki z progami łagodniejszymi i ostrzejszymi (tabela 8) | zmiana S\* albo werdyktu w którymkolwiek wariancie | zmiana dla persony 5 (60 pasujących przy ostrzejszych) i 9 („brak odpowiednika” przy łagodniejszych); persony 1 i 7 nie mają progów zależnych od wariantu, więc sprawdzian ich nie dotyczy | obalił dla 2 (persony 5 i 9), nie obalił dla 7, nie dotyczy 2 |
| 3 | Dane odróżniają persony przypisane do tego samego segmentu | Jaccard zbiorów pasujących członków dla par z tym samym S\* (tabela 11) | Jaccard ≥ 0,5 | 5 par, najwyżej 0,176 (persony 4 i 7) | nie obalił (5 z 5) |

### Tabela 3. Progi słownika (wariant podstawowy, z rozkładu 213 916 członków)

| Próg | Wartość |
|---|---|
| „często”: F ≥ | 5 |
| „rzadko”: F ≤ | 2 |
| „małe zakupy”: średni zakup ≤, zł netto | 454,48 |
| „akcesoria”: udział akcesoriów ≥ | 0,197 |
| „hurtowe ilości”: m² płytek w jednym zakupie ≥ | 23,85 |

### Tabela 4. Persony: pasujący członkowie, segment i werdykt

| Persona | Pasujący członkowie | Segment S* | Iloraz w S* | Pokrycie w S*, % | Pasujący w S*, % pasujących | Werdykt |
|---|---|---|---|---|---|---|
| 1 | 12 819 (5,99%) | S8 | 2,95 | 14,87 | 24,15 | brak odpowiednika |
| 2 | 11 082 (5,18%) | S8 | 2,44 | 11,09 | 20,84 | brak odpowiednika |
| 3 | 21 512 (10,06%) | S5 | 5,17 | 38,26 | 32,80 | częściowo |
| 4 | 12 613 (5,90%) | S1 | 1 012,77 | 45,15 | 99,34 | odpowiada |
| 5 | 167 (0,08%) | S2 | 8,82 | 0,43 | 41,92 | częściowo |
| 6 | 1 152 (0,54%) | S2 | 82,26 | 6,20 | 87,07 | odpowiada |
| 7 | 7 182 (3,36%) | S1 | 24,93 | 20,39 | 78,79 | odpowiada |
| 8 | 30 193 (14,11%) | S9 | 78,35 | 57,32 | 96,04 | odpowiada |
| 9 | 14 379 (6,72%) | S4 | 7,09 | 36,34 | 27,65 | częściowo |
| 10 | 6 326 (2,96%) | S7 | 5,26 | 9,98 | 44,28 | częściowo |
| 11 | – | – | – | – | – | brak cech w danych |
| 12 (przybliżenie) | 2 688 (1,26%) | S1 | 5,66 | 4,43 | 45,76 | częściowo |

### Tabela 5. Gdzie są członkowie pasujący do persony, % pasujących (szum osobno)

| Persona | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1,0 | 12,0 | 13,4 | 4,7 | 0,0 | 19,1 | 15,6 | 5,9 | 24,2 | 0,9 | 3,3 |
| 2 | 0,7 | 20,9 | 14,4 | 3,3 | 0,0 | 17,4 | 10,2 | 8,7 | 20,8 | 0,5 | 3,1 |
| 3 | 1,9 | 0,3 | 5,1 | 5,6 | 0,0 | 32,8 | 33,8 | 2,1 | 14,2 | 0,4 | 3,8 |
| 4 | 0,0 | 99,3 | 0,0 | 0,0 | 0,0 | 0,1 | 0,0 | 0,2 | 0,2 | 0,0 | 0,1 |
| 5 | 0,0 | 32,9 | 41,9 | 0,0 | 4,8 | 3,0 | 0,6 | 0,0 | 6,0 | 9,6 | 1,2 |
| 6 | 2,4 | 0,1 | 87,1 | 5,0 | 0,0 | 0,0 | 1,8 | 0,0 | 1,0 | 1,2 | 1,4 |
| 7 | 0,0 | 78,8 | 11,8 | 0,0 | 0,3 | 1,2 | 0,1 | 2,4 | 1,1 | 4,1 | 0,3 |
| 8 | 2,5 | 0,0 | 0,0 | 0,0 | 0,1 | 0,0 | 0,0 | 1,2 | 0,0 | 96,0 | 0,1 |
| 9 | 9,0 | 0,5 | 0,0 | 0,3 | 27,7 | 0,1 | 1,4 | 5,3 | 0,2 | 54,1 | 1,3 |
| 10 | 0,2 | 0,1 | 1,6 | 0,2 | 0,3 | 1,0 | 0,1 | 44,3 | 0,8 | 51,1 | 0,3 |
| 12 | 0,2 | 45,8 | 5,9 | 1,1 | 0,0 | 6,6 | 1,8 | 23,8 | 9,8 | 3,9 | 1,2 |

### Tabela 6. Iloraz pokrycia persony w każdym segmencie (segment / pozostali członkowie)

| Persona | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0,51 | 0,91 | 1,88 | 1,75 | 0,00 | 2,51 | 1,37 | 0,42 | 2,95 | 0,03 |
| 2 | 0,36 | 1,78 | 2,05 | 1,20 | 0,00 | 2,23 | 0,84 | 0,63 | 2,44 | 0,02 |
| 3 | 1,00 | 0,02 | 0,66 | 2,08 | 0,00 | 5,17 | 3,79 | 0,14 | 1,54 | 0,01 |
| 4 | 0,00 | 1 012,77 | 0,00 | 0,00 | 0,00 | 0,01 | 0,00 | 0,02 | 0,01 | 0,00 |
| 5 | 0,00 | 3,29 | 8,82 | 0,00 | 0,93 | 0,33 | 0,04 | 0,00 | 0,59 | 0,34 |
| 6 | 1,29 | 0,01 | 82,26 | 1,86 | 0,00 | 0,00 | 0,14 | 0,00 | 0,09 | 0,04 |
| 7 | 0,00 | 24,93 | 1,63 | 0,00 | 0,05 | 0,13 | 0,00 | 0,17 | 0,10 | 0,14 |
| 8 | 1,32 | 0,00 | 0,00 | 0,01 | 0,02 | 0,00 | 0,00 | 0,08 | 0,00 | 78,35 |
| 9 | 5,15 | 0,03 | 0,00 | 0,09 | 7,09 | 0,01 | 0,10 | 0,37 | 0,02 | 3,81 |
| 10 | 0,11 | 0,01 | 0,20 | 0,06 | 0,05 | 0,11 | 0,01 | 5,26 | 0,07 | 3,37 |
| 12 | 0,10 | 5,66 | 0,76 | 0,38 | 0,00 | 0,75 | 0,14 | 2,07 | 1,01 | 0,13 |

### Tabela 7. Warunki person: odsetek wszystkich członków, którzy spełniają warunek

| Persona | Warunek | Spełnia, % członków |
|---|---|---|
| 1 | komplet (płytki + ceramika + armatura) w jednym zakupie w salonie, w sobotę | 5,99 |
| 1 | członek pasuje, gdy spełnia co najmniej 1 z 1 | 5,99 |
| 2 | komplet w jednym zakupie w salonie | 20,15 |
| 2 | bateria kuchenna (remont łazienki i kuchni) | 16,25 |
| 2 | głównie w salonie | 71,49 |
| 2 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 5,18 |
| 3 | komplet w jednym zakupie w salonie | 20,15 |
| 3 | wszystkie zakupy w ciągu kilku tygodni | 37,39 |
| 3 | głównie w salonie | 71,49 |
| 3 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 10,06 |
| 4 | często | 27,54 |
| 4 | małe zakupy | 50,00 |
| 4 | głównie chemia, kleje i płytki | 52,64 |
| 4 | rabat wykonawczy (karta wykonawcy) | 9,40 |
| 4 | różne salony | 14,45 |
| 4 | rano w dni robocze | 4,21 |
| 4 | członek pasuje, gdy spełnia co najmniej 5 z 6 | 5,90 |
| 5 | hurtowe ilości płytek w jednym zakupie | 10,13 |
| 5 | dostawy na kilka adresów | 10,00 |
| 5 | dostawa paletowa na budowę | 3,82 |
| 5 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 0,08 |
| 6 | głównie płytki premium | 5,91 |
| 6 | wielkie formaty (60x120) | 6,43 |
| 6 | głównie w salonie | 71,49 |
| 6 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 0,54 |
| 7 | powtarzalne zestawy (ta sama płytka w różnych dniach) | 11,00 |
| 7 | dostawy na kilka adresów | 10,00 |
| 7 | dostawa paletowa | 3,82 |
| 7 | salon i e-sklep | 42,00 |
| 7 | członek pasuje, gdy spełnia co najmniej 3 z 4 | 3,36 |
| 8 | głównie e-sklep | 28,51 |
| 8 | z kodem promocji | 35,78 |
| 8 | drobne zakupy | 50,00 |
| 8 | chętnie zwraca | 15,03 |
| 8 | akcesoria | 25,00 |
| 8 | członek pasuje, gdy spełnia co najmniej 4 z 5 | 14,11 |
| 9 | głównie e-sklep | 28,51 |
| 9 | rzadko (gdy coś się zepsuje) | 47,35 |
| 9 | najtańsze zamienniki | 5,16 |
| 9 | wymiana elementów, bez płytek | 20,95 |
| 9 | członek pasuje, gdy spełnia co najmniej 3 z 4 | 6,72 |
| 10 | głównie armatura, akcesoria i meble | 33,58 |
| 10 | salon w sobotę | 11,91 |
| 10 | coraz częściej e-sklep (jakiekolwiek zakupy w e-sklepie) | 61,02 |
| 10 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 2,96 |
| 12 | przybliżenie: brodzik | 13,83 |
| 12 | przybliżenie: mata antypoślizgowa | 12,05 |
| 12 | salon z doradcą (głównie w salonie) | 71,49 |
| 12 | członek pasuje, gdy spełnia co najmniej 3 z 3 | 1,26 |

### Tabela 8. Sprawdziany 1 i 2

| Persona | Spr. 1: iloraz S* wobec 99. percentyla losowych | Spr. 2: warianty progów (pasujący) |
|---|---|---|
| 1 | 2,95 wobec 1,12: nie obalił | lagodniej: S8, brak odpowiednika (12 819); ostrzej: S8, brak odpowiednika (12 819): nie obalił |
| 2 | 2,44 wobec 1,18: nie obalił | lagodniej: S8, brak odpowiednika (11 156); ostrzej: S8, brak odpowiednika (10 938): nie obalił |
| 3 | 5,17 wobec 1,11: nie obalił | lagodniej: S5, częściowo (22 580); ostrzej: S5, częściowo (19 054): nie obalił |
| 4 | 1 012,77 wobec 1,15: nie obalił | lagodniej: S1, odpowiada (13 572); ostrzej: S1, odpowiada (10 234): nie obalił |
| 5 | 8,82 wobec 2,61: nie obalił | lagodniej: S1, częściowo (382); ostrzej: –, persona prawie nie występuje (60): obalił |
| 6 | 82,26 wobec 1,57: nie obalił | lagodniej: S2, odpowiada (2 481); ostrzej: S2, odpowiada (521): nie obalił |
| 7 | 24,93 wobec 1,22: nie obalił | lagodniej: S1, odpowiada (7 182); ostrzej: S1, odpowiada (7 182): nie obalił |
| 8 | 78,35 wobec 1,10: nie obalił | lagodniej: S9, odpowiada (36 819); ostrzej: S9, odpowiada (19 415): nie obalił |
| 9 | 7,09 wobec 1,11: nie obalił | lagodniej: S4, brak odpowiednika (19 872); ostrzej: S4, częściowo (8 039): obalił |
| 10 | 5,26 wobec 1,21: nie obalił | lagodniej: S7, częściowo (12 256); ostrzej: S7, częściowo (5 291): nie obalił |
| 12 | 5,66 wobec 1,34: nie obalił | lagodniej: S1, częściowo (2 782); ostrzej: S1, częściowo (2 559): nie obalił |

### Tabela 9. Kim są członkowie pasujący do persony (opis, nie sprawdzian)

| Persona | Karta wykonawcy, % | F, mediana | Średni zakup, mediana, zł | Udział e-sklepu, średnio, % |
|---|---|---|---|---|
| 1 | 8,53 | 2 | 1 144,85 | 4,89 |
| 2 | 14,49 | 3 | 998,91 | 5,73 |
| 3 | 0,79 | 2 | 1 389,92 | 1,94 |
| 4 | 99,94 | 16 | 233,90 | 11,25 |
| 5 | 22,75 | 6 | 1 378,26 | 36,83 |
| 6 | 0,52 | 2 | 1 912,38 | 7,29 |
| 7 | 54,68 | 18 | 276,07 | 22,39 |
| 8 | 0,02 | 5 | 197,81 | 83,62 |
| 9 | 0,47 | 2 | 195,18 | 91,34 |
| 10 | 0,43 | 4 | 300,08 | 46,11 |
| 12 | 31,36 | 7 | 364,73 | 11,97 |

### Tabela 10. Segmenty: persony z przypisaniem i persona o najwyższym ilorazie w segmencie

| Segment | Persony przypisane | Najwyższy iloraz w segmencie: persona |
|---|---|---|
| S0 | żadna | 9 (5,15) |
| S1 | 4 (odpowiada), 7 (odpowiada), 12 (częściowo) | 4 (1 012,77) |
| S2 | 5 (częściowo), 6 (odpowiada) | 6 (82,26) |
| S3 | żadna | 3 (2,08) |
| S4 | 9 (częściowo) | 9 (7,09) |
| S5 | 3 (częściowo) | 3 (5,17) |
| S6 | żadna | 3 (3,79) |
| S7 | 10 (częściowo) | 10 (5,26) |
| S8 | żadna | 1 (2,95) |
| S9 | 8 (odpowiada) | 8 (78,35) |

### Tabela 11. Sprawdzian 3: persony przypisane do tego samego segmentu

| Persony | Segment | Jaccard pasujących członków | Werdykt |
|---|---|---|---|
| 1 i 2 | S8 | 0,175 | nie obalił |
| 4 i 7 | S1 | 0,176 | nie obalił |
| 4 i 12 | S1 | 0,039 | nie obalił |
| 5 i 6 | S2 | 0,001 | nie obalił |
| 7 i 12 | S1 | 0,038 | nie obalił |

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium (ok. 30 s). W bazie muszą być `konta_techniczne` i
`cechy_segmentacji` dla 2026-09-30, a w `versions/v2_hdbscan/artefakty/` zapisany model:

```bash
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.persony
```

Wynik: `api/api/ai/segmentacja/evals/wyniki_persony.json`, tabele 3-11: `api/api/ai/segmentacja/evals/tabele_persony.md`.
Kod: `api/api/ai/segmentacja/evals/persony.py`, czyli słownik progów (`WARIANTY`, `progi`), warunki person (`PERSONY`,
z samymi numerami person), regułę dopasowania (`pasuje`), przypisanie (`przypisz`) i sprawdziany (`losowe_maksima`,
`jaccard`). Testy: `api/tests/test_persony.py`.

**Skąd pochodzi każda liczba.**

| Tabela | Funkcja i dane |
|---|---|
| 1, 2 | tabele 4-11 (przepisane do zestawienia) i sprawdzenia dostępności cech niżej |
| 3 | `progi`: kwantyle `f_transakcje`, `aov_netto_pln`, `udzial_akcesoria` ze 213 916 członków, `ZAPYTANIE_HURT` |
| 4, 5, 6 | `przypisz` na warunkach z `PERSONY` |
| 7 | odsetek członków spełniających każdy warunek (`pokrycie_warunkow_pct`) |
| 8 | `losowe_maksima` (sprawdzian 1) i `przypisz` z wariantami `WARIANTY` (sprawdzian 2) |
| 9, 10 | `opis_pasujacych` i odwrotny widok tabeli 4 |
| 11 | `jaccard` (sprawdzian 3) |

Członkowie i ich cechy z `cechy_segmentacji` (segment z zapisanego modelu, karta wykonawcy, udziały kategorii,
średnia wartość zakupu) pochodzą z `karty.tabela_klientow`, tak jak w docs/c1_karty.md. Pozostałe cechy zachowania
(okno i CTE `transakcje` jak w docs/c1_profile.md):

```sql
-- ZAPYTANIE_ZACHOWANIA (skrót): komplet w jednym zakupie, dzień i godzina zakupu w salonie, salony, rozpiętość,
-- m² i formaty płytek, najtańsza ćwiartka cen kategorii, typy produktów z nazwy w kartotece, zakupy z UTM Mailo.
WITH okno AS (...), transakcje AS (...),
ceny AS (SELECT kategoria, quantile_cont(cena_katalogowa_netto, 0.25) AS p25 FROM erp_kartoteka GROUP BY kategoria),
pozycje AS (
    SELECT p.id_transakcji, p.kategoria, p.ilosc, k.format, k.nazwa, k.cena_katalogowa_netto <= c.p25 AS tani
    FROM sprzedaz_pozycje p JOIN erp_kartoteka k USING (sku) JOIN ceny c ON c.kategoria = k.kategoria
    WHERE p.id_transakcji IN (SELECT id_transakcji FROM transakcje)
),
tr AS (
    SELECT t.id_transakcji, t.id_czlonka, t.kanal, t.id_salonu, t.data_czas, t.utm_kampania,
           bool_or(p.kategoria IN ('plytki_standard', 'plytki_premium')) AND bool_or(p.kategoria = 'ceramika_sanitarna')
               AND bool_or(p.kategoria = 'armatura') AS komplet,
           -- sumy m² zaokrąglone: kolejność sumowania w DuckDB zmienia ostatnie cyfry i wynik na granicy progu
           round(coalesce(sum(p.ilosc) FILTER (WHERE p.kategoria IN ('plytki_standard', 'plytki_premium')), 0), 4)
               AS m2_plytek,
           round(coalesce(sum(p.ilosc) FILTER (WHERE p.kategoria IN ('plytki_standard', 'plytki_premium')
                                                AND p.format = '60x120'), 0), 4) AS m2_60x120,
           count(*) FILTER (WHERE p.nazwa LIKE 'Bateria kuchenna%') AS bateria_kuchenna,
           count(*) FILTER (WHERE p.nazwa LIKE 'Brodzik%') AS brodzik,
           count(*) FILTER (WHERE p.nazwa LIKE 'Mata antypoślizgowa%') AS mata_antyposlizgowa,
           count(*) AS pozycje, count(*) FILTER (WHERE p.tani) AS pozycje_tanie
    FROM transakcje t JOIN pozycje p USING (id_transakcji)
    WHERE t.id_czlonka IN (SELECT id_czlonka FROM wybrani)
    GROUP BY t.id_transakcji, t.id_czlonka, t.kanal, t.id_salonu, t.data_czas, t.utm_kampania
)
SELECT id_czlonka,
       count(*) FILTER (WHERE komplet AND kanal = 'salon') AS komplet_salon,
       count(*) FILTER (WHERE komplet AND kanal = 'salon' AND isodow(data_czas) = 6) AS komplet_salon_sobota,
       sum(bateria_kuchenna) AS bateria_kuchenna, sum(brodzik) AS brodzik,
       sum(mata_antyposlizgowa) AS mata_antyposlizgowa,
       count(DISTINCT id_salonu) AS salony_rozne,
       count(*) FILTER (WHERE kanal = 'salon') AS zakupy_salon,
       count(*) FILTER (WHERE kanal = 'salon' AND isodow(data_czas) <= 5 AND hour(data_czas) < 11) AS salon_rano_robocze,
       count(*) FILTER (WHERE kanal = 'salon' AND isodow(data_czas) = 6) AS salon_sobota,
       date_diff('day', min(data_czas), max(data_czas)) AS rozpietosc_dni,
       round(sum(m2_plytek), 4) AS m2_plytek, round(sum(m2_60x120), 4) AS m2_60x120, max(m2_plytek) AS max_m2_zakupu,
       sum(pozycje) AS pozycje, sum(pozycje_tanie) AS pozycje_tanie,
       count(*) FILTER (WHERE utm_kampania IS NOT NULL) AS zakupy_z_mailo
FROM tr GROUP BY id_czlonka;

-- ZAPYTANIE_POWTORZENIA: ta sama płytka (SKU) w różnych dniach
SELECT id_czlonka, max(dni) AS max_dni_tej_samej_plytki FROM (
    SELECT t.id_czlonka, p.sku, count(DISTINCT CAST(t.data_czas AS DATE)) AS dni
    FROM transakcje t JOIN sprzedaz_pozycje p USING (id_transakcji)
    WHERE p.kategoria IN ('plytki_standard', 'plytki_premium') GROUP BY t.id_czlonka, p.sku
) GROUP BY id_czlonka;

-- ZAPYTANIE_DOSTAWY: adresy dostawy, transport paletowy, adres firmowy (zamówienia e-sklepu z okna)
SELECT t.id_czlonka, count(DISTINCT z.id_adresu_dostawy) AS adresy_dostawy,
       count(*) FILTER (WHERE z.sposob_dostawy = 'transport_paletowy') AS dostawy_paletowe,
       count(*) FILTER (WHERE a.typ = 'firma') AS dostawy_na_firme
FROM transakcje t JOIN esklep_zamowienia z ON z.id_zamowienia = t.id_zamowienia
LEFT JOIN esklep_adresy a ON a.id_adresu = z.id_adresu_dostawy
WHERE t.kanal = 'e-sklep' GROUP BY t.id_czlonka;

-- ZAPYTANIE_ZWROTY: zwroty „nie pasuje” i „rezygnacja” zgłoszone do t0
SELECT t.id_czlonka, count(*) AS zwroty_nie_pasuje
FROM transakcje t JOIN zwroty z ON z.id_transakcji = t.id_transakcji
WHERE z.data_zgloszenia <= CAST($t0 AS DATE) AND z.powod IN ('nie_pasuje', 'rezygnacja') GROUP BY t.id_czlonka;

-- ZAPYTANIE_HURT: próg „hurtowych ilości” (95. percentyl m² płytek w jednym zakupie)
SELECT quantile_cont(m2, [0.90, 0.95, 0.98]) FROM (
    SELECT t.id_transakcji, round(sum(p.ilosc), 4) AS m2 FROM transakcje t JOIN sprzedaz_pozycje p USING (id_transakcji)
    WHERE p.kategoria IN ('plytki_standard', 'plytki_premium') GROUP BY t.id_transakcji
);
```

**Sprawdzenia dostępności cech** (kolumna „Czego brakuje w danych”; zapytania na całych tabelach, uruchomione
2026-12-08 przez `api.adapters.db.polaczenie.polacz()`):

```sql
-- kanał zakupu: tylko 'salon' i 'e-sklep' (brak zakupów telefonicznych)
SELECT kanal, count(*) FROM sprzedaz_transakcje GROUP BY 1;
-- dzień tygodnia i godzina: salony w niedzielę 93 transakcje, w salonach godziny 9-19
SELECT kanal, isodow(data_czas), count(*) FROM sprzedaz_transakcje GROUP BY ALL;
SELECT kanal, hour(data_czas), count(*) FROM sprzedaz_transakcje GROUP BY ALL;
-- rabat 12% a karta: 90,74% transakcji z kartą wykonawcy, 16,01% z kartą standard
SELECT c.typ_karty, 100 * avg((t.rabat_pct = 12)::int) FROM sprzedaz_transakcje t JOIN club_czlonkowie c USING (id_czlonka) GROUP BY 1;
-- kontrahenci B2B (bez transakcji w danych): m.in. 695 firm wykonawczych, 140 deweloperów
SELECT typ, count(*) FROM erp_klienci_b2b GROUP BY 1;
-- kartoteka: produkcja własna to wyłącznie płytki (1 517 standard, 583 premium); formaty 60x60, 60x120, 30x60, 20x120
SELECT kategoria, produkcja_wlasna, count(*) FROM erp_kartoteka GROUP BY ALL;
SELECT format, count(*) FROM erp_kartoteka GROUP BY 1;
-- typy produktów z nazwy (np. 'Brodzik', 'Mata antypoślizgowa', 'Uchwyt na papier'); brak nazw z 'eko', 'antypo' w płytkach, 'poręcz'
SELECT kategoria, regexp_replace(nazwa, ' [A-ZŁŚŻ][a-ząćęłńóśźż]+ [0-9]+$', '') AS typ, count(*) FROM erp_kartoteka
WHERE kategoria NOT LIKE 'plytki%' GROUP BY ALL;
-- mediana m² w pozycji płytek: 1,05 (standard) i 0,81 (premium), więc próbek nie da się odróżnić
SELECT kategoria, jednostka, median(ilosc) FROM sprzedaz_pozycje GROUP BY ALL;
-- sposób dostawy tylko w zamówieniach e-sklepu: kurier, paczkomat, odbiór w salonie, transport paletowy
SELECT sposob_dostawy, count(*) FROM esklep_zamowienia GROUP BY 1;
-- urządzenia: typ mobile, desktop, tablet (bez rozróżnienia aplikacji)
SELECT typ, system, count(*) FROM urzadzenia GROUP BY ALL;
-- zakupy z kampanii Mailo (UTM): od 2025-07-02
SELECT min(data_czas), max(data_czas) FROM sprzedaz_transakcje WHERE utm_kampania IS NOT NULL;
```
