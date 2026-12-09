# Tabele raportu docs/c3_zbiory.md (generuje api/api/ai/wady_model/evals/c3_zbiory.py)

### Tabela 2. Zbiory zdjęć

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

### Tabela 4a. Trening: linia, oświetlenie i kamera w klasach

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

| Kolekcja | Linie |
|---|---|
| Beton Loft | 1, 2 |
| Carrara | 1, 3 |
| Dąb Natura | 2, 3 |
| Grafit | 1 |
| Mono Biały | 1, 3 |
| Terra | 2, 3 |

### Tabela 7a. Zbiory: linia, oświetlenie i kamera (bez podziału na klasę)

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

### Tabela 9a. Linie wśród zdjęć wad w treningu a odrzuty na sortowni w MES 2025-03-03 – 2026-06-30 (sprawdzian K2)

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

| Linia | Zdjęcia | Zdjęcia wad | Kolekcje | V Craméra klasa × kolekcja | V po permutacji: 99. percentyl | p | Werdykt |
|---|---|---|---|---|---|---|---|
| 1 | 1 150 | 850 | Beton Loft, Carrara, Grafit, Mono Biały | 0,068 | 0,094 | 0,355 | nie obalił |
| 2 | 521 | 78 | Beton Loft, Dąb Natura, Terra | 0,097 | 0,144 | 0,444 | nie obalił |
| 3 | 529 | 72 | Carrara, Dąb Natura, Mono Biały, Terra | 0,076 | 0,137 | 0,884 | nie obalił |

### Tabela 11. Trening: karta szarości według warunków oświetlenia (sprawdzian K4)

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

| Zbiór | Zdjęcia | Zdjęcia z partii obecnej w treningu | Partie | Partie wspólne z treningiem |
|---|---|---|---|---|
| test_A | 440 | 188 | 413 | 174 |
| test_B | 600 | 0 | 176 | 0 |
| test_nowa | 60 | 0 | 51 | 0 |
| pula: tasma | 3 000 | 0 | 812 | 0 |
| pula: pojemnik_do_decyzji | 3 000 | 0 | 816 | 0 |

### Siatka przykładów (docs/img/c3_przyklady.png)

| klasa | linia | id_zdjecia | warunki | kamera | rodzina_kolekcji | format |
|---|---|---|---|---|---|---|
| ok | 1 | IMG-007863 | L1_zimne | A | Carrara | 60x60 |
| ok | 2 | IMG-001720 | L23_cieple | B | Beton Loft | 20x120 |
| ok | 3 | IMG-000166 | L23_cieple | B | Terra | 60x120 |
| pekniecie | 1 | IMG-005811 | L1_zimne | A | Beton Loft | 30x60 |
| pekniecie | 2 | IMG-002348 | L23_cieple | B | Beton Loft | 60x120 |
| pekniecie | 3 | IMG-004221 | L23_cieple | B | Terra | 30x60 |
| odprysk | 1 | IMG-000620 | L1_zimne | A | Beton Loft | 60x120 |
| odprysk | 2 | IMG-004144 | L23_cieple | B | Beton Loft | 30x60 |
| odprysk | 3 | IMG-004243 | L23_cieple | B | Carrara | 20x120 |
| plama_szkliwa | 1 | IMG-003651 | L1_zimne | A | Mono Biały | 30x60 |
| plama_szkliwa | 2 | IMG-007796 | L23_cieple | B | Terra | 60x60 |
| plama_szkliwa | 3 | IMG-008809 | L23_cieple | B | Terra | 30x60 |
| odchylka_odcienia | 1 | IMG-006655 | L1_zimne | A | Beton Loft | 30x60 |
| odchylka_odcienia | 2 | IMG-006277 | L23_cieple | B | Beton Loft | 30x60 |
| odchylka_odcienia | 3 | IMG-007145 | L23_cieple | B | Terra | 30x60 |
| wypaczenie | 1 | IMG-001755 | L1_zimne | A | Grafit | 30x60 |
| wypaczenie | 2 | IMG-008027 | L23_cieple | B | Beton Loft | 60x60 |
| wypaczenie | 3 | IMG-007543 | L23_cieple | B | Mono Biały | 60x120 |

### Sprawdziany

```json
{
 "Z1": {
  "niezgodnosci": 0,
  "werdykt": "nie obalił"
 },
 "Z2": {
  "inne_pliki": 0,
  "werdykt": "nie obalił"
 },
 "Z3": {
  "wyjatki": 0,
  "werdykt": "nie obalił"
 },
 "Z4": {
  "niezgodne": 0,
  "werdykt": "nie obalił"
 },
 "Z5": {
  "niezgodne_albo_bez_partii": 0,
  "werdykt": "nie obalił"
 },
 "Z6": {
  "linie_z_kilkoma_warunkami_albo_kamerami": 0,
  "werdykt": "nie obalił"
 },
 "Z7": {
  "pliki_z_kopia": 0,
  "werdykt": "nie obalił"
 },
 "Z8": {
  "test_A": {
   "zdjecia_z_partii_treningu": 188,
   "werdykt": "obalił"
  },
  "test_B": {
   "zdjecia_z_partii_treningu": 0,
   "werdykt": "nie obalił"
  },
  "test_nowa": {
   "zdjecia_z_partii_treningu": 0,
   "werdykt": "nie obalił"
  },
  "pula: tasma": {
   "zdjecia_z_partii_treningu": 0,
   "werdykt": "nie obalił"
  },
  "pula: pojemnik_do_decyzji": {
   "zdjecia_z_partii_treningu": 0,
   "werdykt": "nie obalił"
  }
 },
 "K1": {
  "linia": {
   "v": 0.42319067903616014,
   "p": 0.000999000999000999,
   "werdykt": "obalił"
  },
  "warunki": {
   "v": 0.5981337435350722,
   "p": 0.000999000999000999,
   "werdykt": "obalił"
  },
  "kamera": {
   "v": 0.5981337435350722,
   "p": 0.000999000999000999,
   "werdykt": "obalił"
  },
  "zmiana": {
   "v": 0.025792802891713096,
   "p": 0.985014985014985,
   "werdykt": "nie obalił"
  },
  "rodzina_kolekcji": {
   "v": 0.19044053727843016,
   "p": 0.000999000999000999,
   "werdykt": "obalił"
  },
  "format": {
   "v": 0.04652919547076881,
   "p": 0.5354645354645354,
   "werdykt": "nie obalił"
  },
  "zrodlo_etykiety": {
   "v": 0.0536420194948842,
   "p": 0.2987012987012987,
   "werdykt": "nie obalił"
  },
  "kwartal": {
   "v": 0.047938963161762986,
   "p": 0.43156843156843155,
   "werdykt": "nie obalił"
  }
 },
 "K2": {
  "pekniecie": {
   "roznica_pp": 51.74728413677102,
   "werdykt": "obalił"
  },
  "odprysk": {
   "roznica_pp": 51.80871411272739,
   "werdykt": "obalił"
  },
  "plama_szkliwa": {
   "roznica_pp": 51.657394818929326,
   "werdykt": "obalił"
  },
  "odchylka_odcienia": {
   "roznica_pp": 51.64007467824797,
   "werdykt": "obalił"
  },
  "wypaczenie": {
   "roznica_pp": 51.676901727465584,
   "werdykt": "obalił"
  },
  "wady razem": {
   "roznica_pp": 51.71660562174283,
   "werdykt": "obalił"
  }
 },
 "K3": {
  "linia 1": {
   "v": 0.06791277854056317,
   "p": 0.3546453546453546,
   "werdykt": "nie obalił"
  },
  "linia 2": {
   "v": 0.0973706529897868,
   "p": 0.4435564435564436,
   "werdykt": "nie obalił"
  },
  "linia 3": {
   "v": 0.07557252591116202,
   "p": 0.8841158841158842,
   "werdykt": "nie obalił"
  }
 },
 "K4": {
  "prog_jasnosci": 101.3094111328125,
  "trafnie_przypisane": 1.0,
  "obalil": false,
  "werdykt": "nie obalił"
 }
}
```
