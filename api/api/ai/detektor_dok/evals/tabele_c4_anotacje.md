# Tabele raportu C4 (docs/c4_anotacje.md)

Wygenerowane przez `c4_anotacje.py`. Nie edytować ręcznie.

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

| Ramki na klatkę | A: średnio | B: średnio | B − A | p (permutacja nagrań) | A: mediana | B: mediana | A: klatki z ≥ 1 | B: klatki z ≥ 1 |
|---|---|---|---|---|---|---|---|---|
| palety | 2,11 | 2,04 | −0,07 | 0,722 | 2,0 | 2,0 | 85,8% | 88,4% |
| kartony (wszystkie) | 2,95 | 8,79 | +5,84 | < 0,001 | 0,0 | 7,0 | 48,1% | 74,0% |
| kartony na paletach (≥ 50% pola w ramce palety) | 0,00 | 5,52 | +5,52 | < 0,001 | 0,0 | 0,0 | 0,0% | 37,7% |
| kartony luźne | 2,95 | 3,27 | +0,33 | 0,428 | 0,0 | 1,0 | 48,1% | 55,8% |
| wózki widłowe | 1,15 | 1,26 | +0,11 | 0,264 | 1,0 | 1,0 | 66,8% | 70,2% |
| osoby | 0,48 | 0,47 | −0,02 | 0,790 | 0,0 | 0,0 | 39,0% | 39,5% |

### Tabela 4. Kartony a ramki palet (sprawdzian A5)

| Anotator | Kartony | W całości w ramce palety (0 px) | W całości, tolerancja 2 px | ≥ 90% pola w palecie | ≥ 50% pola (na palecie) | 0-50% pola | Poza paletami (0%) | p (A5: B − A w całości, permutacja nagrań) |
|---|---|---|---|---|---|---|---|---|
| A | 869 | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) | 3 | 866 (99,7%) |  |
| B | 1 890 | 661 (35,0%) | 956 (50,6%) | 1 179 (62,4%) | 1 186 (62,8%) | 3 | 701 (37,1%) | < 0,001 |
| A i B | 2 759 | 661 (24,0%) | 956 (34,7%) | 1 179 (42,7%) | 1 186 (43,0%) | 6 | 1 567 (56,8%) |  |

### Tabela 5. Kartony w oświetleniach (sprawdzian A3)

| Oświetlenie | Nagrania A / B | Klatki A / B | Kartony na klatkę: A | Kartony na klatkę: B | Luźne kartony na klatkę: A | Luźne kartony na klatkę: B | Kartony w całości w palecie: A | Kartony w całości w palecie: B | A3: B > A |
|---|---|---|---|---|---|---|---|---|---|
| dzień | 35 / 19 | 175 / 95 | 2,77 | 10,46 | 2,77 | 3,47 | 0,0% | 35,8% | tak |
| noc | 15 / 12 | 75 / 60 | 2,77 | 7,75 | 2,77 | 3,18 | 0,0% | 37,4% | tak |
| pod słońce | 6 / 7 | 30 / 35 | 4,03 | 6,49 | 4,03 | 3,06 | 0,0% | 27,8% | tak |
| mokra posadzka | 3 / 5 | 15 / 25 | 3,67 | 8,16 | 3,67 | 3,04 | 0,0% | 33,3% | tak |

### Tabela 6. Palety z kartonami (sprawdzian A7)

| Anotator | Palety | Palety z kartonami | Kartony na paletach (każdy raz) | Palety z przypisanym kartonem | Kartonów przypisanych na taką paletę: średnio | mediana | max | Nagrania z ≥ 2 paletami | w tym: każda paleta z kartonami | w tym: żadna | w tym: mieszane (A7) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A | 622 | 0 (0,0%) | 0 | 0 | – | – | – | 59 | 0 | 59 | 0 (0,0%) |
| B | 439 | 188 (42,8%) | 1 186 | 188 | 6,31 | 6,0 | 9 | 43 | 3 | 3 | 37 (86,0%) |

### Tabela 7. Inne zasady rysowania u A i B (opis, sprawdzian A9)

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

| Ramki | A: ramki | A: pole min | A: mediana | A: max | B: ramki | B: pole min | B: mediana | B: max |
|---|---|---|---|---|---|---|---|---|
| palety | 622 | 16 243 | 61 498 | 107 660 | 439 | 16 256 | 61 056 | 108 090 |
| kartony | 869 | 1 961 | 6 225 | 11 893 | 1 890 | 2 028 | 15 840 | 55 639 |
| kartony na paletach | 0 | – | – | – | 1 186 | 2 347 | 19 063 | 55 639 |
| kartony luźne | 869 | 1 961 | 6 225 | 11 893 | 704 | 2 028 | 6 411 | 10 820 |
| wózki widłowe | 338 | 31 602 | 149 943 | 326 111 | 270 | 33 380 | 142 280 | 308 178 |
| osoby | 143 | 5 670 | 29 805 | 60 735 | 100 | 5 202 | 31 022 | 53 546 |

### Tabela 9. Ręczne liczenie z nagrań a konwencja B (sprawdzian A8)

| Klipy walidacyjne | Palety: ręczne liczenie (palety_gt) | Kartony: ręczne liczenie (kartony_gt) | Kartony B na paletach / palety B | Palety B z przypisanym kartonem | Kartonów na takiej palecie | Kartony na paletach, gdyby liczyć jak B (dolna granica) | Najwyższy możliwy udział palet z kartonami w klipach | Klipy: kartony_gt = dokument WMS | Klipy: palety_gt = dokument WMS | Klipy z mniej kartonami niż paletami | Klipy bez kartonów |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 40 | 557 | 701 | 1 186 / 439 = 2,70 | 42,8% | 6,31 | 1 505 | 19,9% | 40 z 40 | 36 z 40 | 14 | 2 |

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

| Klatki | Ramki COCO | Ramki YOLO | Klatki z inną liczbą ramek | Ramki COCO bez pary w YOLO (> 1 px) | Największa różnica współrzędnych (px) |
|---|---|---|---|---|---|
| 510 | 4 671 | 4 671 | 0 | 0 | 0,10 |

### Tabela 12. Typowa wielkość obiektu widocznego w całości

| Ramki (nie stykają się z krawędzią kadru) | Ramki | Szerokość: mediana (px) | Wysokość: mediana (px) | Pole: mediana (px²) | 30% mediany pola (px²) |
|---|---|---|---|---|---|
| palety | 620 | 202 | 272 | 59 055 | 17 717 |
| kartony luźne | 1 492 | 84 | 77 | 6 320 | 1 896 |
| wózki widłowe | 244 | 294 | 556 | 160 244 | 48 073 |
| osoby | 160 | 134 | 234 | 31 889 | 9 567 |

### Tabela 13. Część test: klatki u anotatorów (opisy klatek, bez ramek)

| Anotator | Nagrania | Klatki |
|---|---|---|
| A | 13 | 65 |
| B | 5 | 25 |

### Sprawdziany

```json
{
 "A1": {
  "klatki": 510,
  "klatki_niezgodne": 0,
  "najwieksza_roznica_px": 0.09888000000006514,
  "werdykt": "nie obalił"
 },
 "A2": {
  "A": 2.9457627118644067,
  "B": 8.790697674418604,
  "roznica": 5.8449349625541975,
  "p": 9.999000099990002e-05,
  "nagrania_A": 59,
  "nagrania_B": 43,
  "werdykt": "nie obalił"
 },
 "A3": {
  "dzien": {
   "kartony_A": 2.7714285714285714,
   "kartony_B": 10.463157894736842,
   "obalil": false
  },
  "noc": {
   "kartony_A": 2.7733333333333334,
   "kartony_B": 7.75,
   "obalil": false
  },
  "pod_slonce": {
   "kartony_A": 4.033333333333333,
   "kartony_B": 6.485714285714286,
   "obalil": false
  },
  "mokra_posadzka": {
   "kartony_A": 3.6666666666666665,
   "kartony_B": 8.16,
   "obalil": false
  },
  "werdykt": "nie obalił"
 },
 "A4": {
  "A": 2.9457627118644067,
  "B": 3.2744186046511627,
  "roznica": 0.328655892786756,
  "p": 0.42755724427557246,
  "nagrania_A": 59,
  "nagrania_B": 43,
  "werdykt": "nie obalił"
 },
 "A5": {
  "A": 0.0,
  "B": 0.34973544973544973,
  "roznica": 0.34973544973544973,
  "p": 9.999000099990002e-05,
  "nagrania_A": 59,
  "nagrania_B": 43,
  "werdykt": "nie obalił"
 },
 "A6": {
  "paleta": {
   "A": 2.1084745762711865,
   "B": 2.041860465116279,
   "roznica": -0.06661411115490745,
   "p": 0.722027797220278,
   "nagrania_A": 59,
   "nagrania_B": 43,
   "werdykt": "nie obalił"
  },
  "wozek_widlowy": {
   "A": 1.1457627118644067,
   "B": 1.255813953488372,
   "roznica": 0.1100512416239654,
   "p": 0.2638736126387361,
   "nagrania_A": 59,
   "nagrania_B": 43,
   "werdykt": "nie obalił"
  },
  "osoba": {
   "A": 0.4847457627118644,
   "B": 0.46511627906976744,
   "roznica": -0.01962948364209699,
   "p": 0.7904209579042096,
   "nagrania_A": 59,
   "nagrania_B": 43,
   "werdykt": "nie obalił"
  }
 },
 "A7": {
  "nagrania_z_2_paletami": 43,
  "mieszane": 37,
  "udzial_mieszanych": 0.8604651162790697,
  "obalil": true,
  "werdykt": "obalił"
 },
 "A8": {
  "klipy": 40,
  "palety_gt": 557,
  "kartony_gt": 701,
  "palety_B": 439,
  "kartony_B_na_paletach": 1186,
  "kartonow_B_na_paletach_na_palete": 2.701594533029613,
  "udzial_palet_B_z_przypisanym_kartonem": 0.428246013667426,
  "kartonow_na_palecie_z_przypisanym_kartonem": 6.308510638297872,
  "oczekiwane_kartony_na_paletach_wg_B": 1504.7881548974945,
  "najwyzszy_mozliwy_udzial_palet_z_kartonami": 0.19949682259514806,
  "obalil": true,
  "werdykt": "obalił"
 },
 "A9": {
  "kartony_B_na_paletach": 1186,
  "udzial_zakrytych": 0.9983136593591906,
  "werdykt": "obalił"
 }
}
```
