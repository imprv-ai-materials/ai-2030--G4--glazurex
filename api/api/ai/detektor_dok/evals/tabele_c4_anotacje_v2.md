# Tabele raportu C4 (docs/c4_anotacje_v2.md)

Wygenerowane przez `c4_anotacje_v2.py`.

### Tabela 2. Ramki przed i po poprawce

| Część | Anotator | Nagrania | Klatki | Ramki przed | Ramki po | Usunięte kartony | Klatki z usuniętym kartonem | Kartony przed | Kartony po | Palety, wózki, osoby (bez zmian) |
|---|---|---|---|---|---|---|---|---|---|---|
| trening | A | 48 | 240 | 1 604 | 1 604 | 0 | 0 | 693 | 693 | 911 |
| trening | B | 36 | 180 | 2 235 | 1 293 | 942 | 68 | 1 572 | 630 | 663 |
| walidacja | A | 11 | 55 | 368 | 368 | 0 | 0 | 176 | 176 | 192 |
| walidacja | B | 7 | 35 | 464 | 220 | 244 | 13 | 318 | 74 | 146 |
| test | A | 13 | 65 | 419 | 419 | 0 | 0 | – | – | – |
| test | B | 5 | 25 | 382 | 165 | 217 | 15 | – | – | – |

### Tabela 3. Usunięte kartony: udział pola w palecie i wysunięcie poza nią (trening i walidacja)

| Udział pola w ramce palety | Usunięte kartony | Wysunięcie 0 px (w całości) | Wysunięcie do 2 px | Wysunięcie 2-5 px | Wysunięcie ponad 5 px | Wysunięcie max (px) |
|---|---|---|---|---|---|---|
| 50-90% | 7 | 0 | 0 | 0 | 7 | 11,8 |
| 90-99,9% | 498 | 0 | 270 | 191 | 37 | 10,2 |
| 99,9-100% | 681 | 596 | 85 | 0 | 0 | 0,2 |
| razem | 1 186 | 596 | 355 | 191 | 44 | 11,8 |

### Tabela 4. Kartony graniczne: mniej niż połowa pola w ramce palety (trening i walidacja)

| Klatka | Część | Anotator | Udział pola w ramce palety | Ramka (x0, y0, x1, y1 px) | Decyzja reguły |
|---|---|---|---|---|---|
| KA-044_f0507 | trening | A | 2,9% | 517, 107, 594, 165 | zostaje |
| KA-044_f0507 | trening | A | 2,9% | 593, 147, 664, 225 | zostaje |
| KA-044_f0507 | trening | A | 0,0% | 592, 100, 662, 163 | zostaje |
| KA-114_f0529 | walidacja | B | 12,0% | 513, 181, 590, 259 | zostaje |
| KA-045_f0089 | trening | B | 6,0% | 638, 191, 716, 270 | zostaje |
| KA-045_f0089 | trening | B | 3,8% | 712, 195, 794, 262 | zostaje |

### Tabela 5. Kartony na klatkę u A i B przed i po poprawce (sprawdzian L5)

| Kartony na klatkę | A | B | B − A | p (permutacja nagrań) |
|---|---|---|---|---|
| przed poprawką (labels_zespol) | 2,95 | 8,79 | +5,84 | < 0,001 |
| po poprawce (labels_v2) | 2,95 | 3,27 | +0,33 | 0,428 |

### Tabela 6. Wielkość ramek kartonów (sprawdzian L6)

| Kartony | Ramki | Pole min (px²) | Mediana (px²) | Max (px²) |
|---|---|---|---|---|
| A (bez zmian) | 869 | 1 957 | 6 225 | 11 887 |
| B po poprawce (zostają) | 704 | 2 029 | 6 409 | 10 812 |
| B usunięte (na paletach) | 1 186 | 2 347 | 19 063 | 55 650 |

### Tabela 7. Zbiór YOLO w data_work/labels_v2 (sprawdzian L4)

| Część | Klucz w dataset.yaml | Nagrania | Klatki w podziale | Dowiązania w images/ | Pliki w labels/ | Puste pliki etykiet |
|---|---|---|---|---|---|---|
| trening | train | 84 | 420 | 420 | 420 | 0 |
| walidacja | val | 18 | 90 | 90 | 90 | 0 |
| test | test | 18 | 90 | 90 | 90 | 0 |

### Tabela 8. Przykłady na rysunkach 1-10

| Przykład | Klatka | Część | Oświetlenie | Dlaczego wybrana | Kartony przed | Usunięte | Kartony po | Karton z wyboru: udział pola w palecie | wysunięcie (px) | Rysunek |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | KA-006_f0357 | trening | dzień | usunięty karton najbardziej wystaje poza paletę | 12 | 12 | 0 | 86,7% | 11,8 | img/c4_anotacje_v2_01.jpg |
| 2 | KA-045_f0150 | trening | mokra posadzka | usunięty karton najbardziej wystaje poza paletę | 12 | 12 | 0 | 95,4% | 10,2 | img/c4_anotacje_v2_02.jpg |
| 3 | KA-076_f0413 | trening | dzień | usunięty karton najbliżej progu 50% pola | 17 | 15 | 2 | 87,4% | 9,1 | img/c4_anotacje_v2_03.jpg |
| 4 | KA-077_f0225 | trening | dzień | usunięty karton najbliżej progu 50% pola | 16 | 15 | 1 | 87,6% | 8,4 | img/c4_anotacje_v2_04.jpg |
| 5 | KA-114_f0529 | walidacja | dzień | karton graniczny zostaje | 19 | 15 | 4 | 12,0% | 66,7 | img/c4_anotacje_v2_05.jpg |
| 6 | KA-045_f0089 | trening | mokra posadzka | karton graniczny zostaje | 19 | 13 | 6 | 6,0% | 67,9 | img/c4_anotacje_v2_06.jpg |
| 7 | KA-109_f0445 | walidacja | dzień | najwięcej usuniętych kartonów na klatce | 37 | 37 | 0 | – | – | img/c4_anotacje_v2_07.jpg |
| 8 | KA-115_f0288 | trening | pod słońce | losowa klatka z poprawką | 10 | 10 | 0 | – | – | img/c4_anotacje_v2_08.jpg |
| 9 | KA-031_f0100 | trening | dzień | losowa klatka z poprawką | 19 | 16 | 3 | – | – | img/c4_anotacje_v2_09.jpg |
| 10 | KA-082_f0190 | trening | mokra posadzka | losowa klatka z poprawką | 21 | 18 | 3 | – | – | img/c4_anotacje_v2_10.jpg |

### Sprawdziany

```json
{
 "L1": {
  "klatki_z_innymi_wierszami_niz_plan": 0,
  "usuniete_spoza_reguly": 0,
  "wiersze_v2_spoza_zespolu": 0,
  "kartony_B_na_paletach_po_poprawce": 0,
  "werdykt": "nie obalił"
 },
 "L2": {
  "klatki_A": 360,
  "pliki_rozne": 0,
  "werdykt": "nie obalił",
  "kartony_A_spelniajace_regule": 0
 },
 "L3": {
  "ramki_coco": 4069,
  "ramki_yolo": 4069,
  "klatki_niezgodne": 0,
  "najwieksza_roznica_px": 0.09888000000006514,
  "wersje_instrukcji_w_coco": [
   "v2"
  ],
  "werdykt": "nie obalił"
 },
 "L4": {
  "niezgodnosci": [],
  "werdykt": "nie obalił"
 },
 "L5": {
  "A": 2.9457627118644067,
  "B": 3.2744186046511627,
  "roznica": 0.328655892786756,
  "p": 0.42755724427557246,
  "nagrania_A": 59,
  "nagrania_B": 43,
  "werdykt": "nie obalił"
 },
 "L6": {
  "max_pole_A": 11887.351006003184,
  "kartony_B_po_wieksze_niz_max_A": 0,
  "werdykt": "nie obalił"
 },
 "L7": {
  "werdykt": "ocena wzrokowa w raporcie"
 },
 "L8": {
  "max_udzial_kartonu_ktory_zostaje": 0.11980406679679538,
  "min_udzial_kartonu_usunietego": 0.8669694862209854,
  "przerwa_pp": 74.716541942419,
  "kartony_testu_w_przerwie": 1,
  "do_recznego_sprawdzenia": [
   {
    "klatka": "KA-008_f0083.jpg",
    "anotator": "A",
    "udzial_w_palecie": 0.3791631805419294,
    "decyzja_reguly": "zostaje"
   }
  ],
  "werdykt": "obalił"
 }
}
```
