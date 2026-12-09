# Tabele C3: skrót „światło = wada” (generuje api/api/ai/wady_model/evals/c3_skrot.py)

### Sonda skrótu: AUC „wada / ok” (trening)

| Cechy | AUC na walidacji (95%) | AUC krzyżowa (cały trening) | Walidacja: AUC pod zimnym | Walidacja: AUC pod ciepłym | Osobna sonda w świetle, krzyżowa: zimne | Osobna sonda w świetle, krzyżowa: ciepłe |
|---|---|---|---|---|---|---|
| kolory taśmy i karty | 0,784 (0,734–0,832) | 0,788 | 0,422 | 0,515 | 0,499 | 0,517 |
| sam kolor taśmy | 0,795 (0,745–0,844) | 0,789 | 0,465 | 0,538 | 0,438 | 0,526 |
| sam kolor karty | 0,782 (0,733–0,832) | 0,790 | 0,418 | 0,512 | 0,529 | 0,510 |
| położenie płytki (S5) | 0,557 (0,482–0,620) | 0,545 | 0,524 | 0,525 | 0,462 | 0,495 |
| reguła „linia 1 = wada” | 0,798 (0,754–0,839) | – | 0,500 | 0,500 | – | – |
| `v1_transfer`: p wady = 1 − p(`ok`) | 0,939 (0,911–0,963) | – | 0,922 | 0,816 | – | – |

### Kolory taśmy i karty: średnie w świetle i grupie (trening)

| Światło | Grupa | Zdjęcia | Taśma (R; G; B) | Karta (R; G; B) |
|---|---|---|---|---|
| zimne (linia 1) | ok | 300 | 58,2; 59,4; 63,5 | 117,2; 117,8; 117,4 |
| zimne (linia 1) | wada | 850 | 58,2; 59,4; 63,5 | 117,2; 117,8; 117,5 |
| ciepłe (linie 2, 3) | ok | 900 | 163,3; 140,7; 107,9 | 91,9; 83,9; 72,6 |
| ciepłe (linie 2, 3) | wada | 150 | 163,5; 140,8; 108,1 | 91,9; 83,9; 72,5 |

### Jakość maski (trening, S3)

| Światło | Zdjęcia | Czworokąt | Odchylenie jasności taśmy: mediana | Odchylenie jasności taśmy: max | Piksele taśmy: mediana | Piksele taśmy: min | Udział płytki w kadrze: mediana |
|---|---|---|---|---|---|---|---|
| zimne (linia 1) | 1150 | 1150 (100,0%) | 2,6 | 4,1 | 31 970 | 17719 | 60,7% |
| ciepłe (linie 2, 3) | 1050 | 987 (94,0%) | 5,3 | 6,4 | 31 989 | 16219 | 59,6% |

### Jakość maski w klasach (trening)

| Klasa | Zdjęcia | Czworokąt | Płytka dotyka krawędzi kadru | Odchylenie jasności taśmy: mediana |
|---|---|---|---|---|
| ok | 1200 | 1148 (95,7%) | 798 (66,5%) | 5,0 |
| pekniecie | 200 | 197 (98,5%) | 143 (71,5%) | 2,7 |
| odprysk | 200 | 198 (99,0%) | 144 (72,0%) | 2,6 |
| plama_szkliwa | 200 | 196 (98,0%) | 149 (74,5%) | 2,7 |
| odchylka_odcienia | 200 | 198 (99,0%) | 136 (68,0%) | 2,7 |
| wypaczenie | 200 | 200 (100,0%) | 136 (68,0%) | 2,7 |

### Sprawdziany części treningowej

| # | Wynik | Werdykt |
|---|---|---|
| S1 | {"auc_walidacja": 0.7835185185185185, "auc_permutacje_mediana": 0.5145740740740741, "auc_permutacje_p99": 0.820857037037037, "auc_permutacje_max": 0.8251851851851852, "permutacje_z_auc_nie_mniejszym": 190, "p": 0.19080919080919082} | obalił |
| S1b | {"auc_walidacja": 0.7835185185185185, "auc_permutacje_mediana": 0.5006666666666667, "auc_permutacje_p99": 0.5681851851851851, "auc_permutacje_max": 0.6069259259259259, "permutacje_z_auc_nie_mniejszym": 0, "p": 0.000999000999000999} | nie obalił |
| S2 | {"auc_w_swietle": {"zimne (linia 1)": 0.49936862745098043, "ciepłe (linie 2, 3)": 0.5174518518518518}} | nie obalił |
| S3 | {"udzial_czworokat": 0.9713636363636363, "udzial_odchylenia_ponad_prog": 0.0, "piksele_tasmy_min": 16219} | nie obalił |
| S4 | {"auc_walidacja": 0.7835185185185185, "auc_krzyzowa": 0.7876733333333333, "roznica": 0.004154814814814833} | nie obalił |
| S5 | {"auc_w_swietle": {"zimne (linia 1)": 0.4616666666666668, "ciepłe (linie 2, 3)": 0.4945481481481481}} | nie obalił |

### test_A: `v1_transfer` według linii

| Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|
| 1 (zimne światło) | 230 | 74,8% | 0,766 | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) | 0,875 (0,828–0,914) |
| 2 (ciepłe światło) | 99 | 84,8% | 0,495 | 8 z 20 (40,0%) | 7 z 8 (87,5%) | 2 z 79 (2,5%) | 0,737 (0,581–0,880) |
| 3 (ciepłe światło) | 111 | 94,6% | 0,661 | 4 z 10 (40,0%) | 3 z 4 (75,0%) | 0 z 101 (0,0%) | 0,940 (0,873–0,988) |
| razem: zimne (linia 1) |  |  |  |  |  |  | 0,875 (0,828–0,914) |
| razem: ciepłe (linie 2, 3) |  |  |  |  |  |  | 0,823 (0,709–0,914) |
| razem: cały zbiór |  |  |  |  |  |  | 0,931 (0,906–0,952) |

### test_A: czułość klas według linii

| Klasa | linia 1 | linia 2 | linia 3 |
|---|---|---|---|
| ok | 0,733 (z 60) | 0,975 (z 79) | 1,000 (z 101) |
| pekniecie | 0,706 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| odprysk | 1,000 (z 34) | 0,500 (z 4) | 0,500 (z 2) |
| plama_szkliwa | 0,882 (z 34) | 0,000 (z 4) | 0,500 (z 2) |
| odchylka_odcienia | 0,529 (z 34) | 0,500 (z 2) | 0,000 (z 4) |
| wypaczenie | 0,647 (z 34) | 0,000 (z 6) | – |

### test_B: `v1_transfer` według linii

| Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|
| 2 (ciepłe światło) | 286 | 68,5% | 0,495 | 54 z 141 (38,3%) | 38 z 57 (66,7%) | 2 z 145 (1,4%) | 0,783 (0,725–0,832) |
| 3 (ciepłe światło) | 314 | 66,6% | 0,496 | 55 z 159 (34,6%) | 39 z 63 (61,9%) | 0 z 155 (0,0%) | 0,764 (0,712–0,816) |
| razem: ciepłe (linie 2, 3) |  |  |  |  |  |  | 0,772 (0,736–0,808) |
| razem: cały zbiór |  |  |  |  |  |  | 0,772 (0,736–0,808) |

### test_B: czułość klas według linii

| Klasa | linia 2 | linia 3 |
|---|---|---|
| ok | 0,986 (z 145) | 1,000 (z 155) |
| pekniecie | 0,700 (z 30) | 0,400 (z 30) |
| odprysk | 0,593 (z 27) | 0,788 (z 33) |
| plama_szkliwa | 0,485 (z 33) | 0,519 (z 27) |
| odchylka_odcienia | 0,000 (z 24) | 0,056 (z 36) |
| wypaczenie | 0,000 (z 27) | 0,000 (z 33) |

### test_B: macierz pomyłek `v1_transfer` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 0 | 1 | 1 |
| pekniecie | 27 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 16 | 2 | 42 | 0 | 0 | 0 |
| plama_szkliwa | 30 | 0 | 0 | 30 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### Sprawdziany test_A i test_B (L1, L2, S6)

```json
{
 "test_A": {
  "L1": {
   "roznica_wady_pp": 0.0,
   "roznica_kontroler_pp": 2.5316455696202533,
   "werdykt": "nie obalił"
  }
 },
 "test_B": {
  "L2": {
   "roznica_wady_pp": 3.7066773718720745,
   "roznica_kontroler_pp": 1.3793103448275863,
   "werdykt": "nie obalił"
  },
  "S6": {
   "auc": 0.7723333333333333,
   "werdykt": "nie obalił"
  }
 }
}
```
