# Tabele C3: Grad-CAM Wad płytek v1 i v2 (generuje api/api/ai/wady_model/evals/c3_gradcam.py)

Zbiór: test_B, 300 zdjęć wad.

### Sprawdziany

| # | Co porównuję | Wynik | Werdykt |
|---|---|---|---|
| G0 v1 | v1: powierzchnia poza maską − udział mapy poza maską | 39,1% wobec 41,6%: -2,5 pp (95%: -5,1 – 0,4); 95,7% losowań ≤ 0 | obalił |
| G0 v2 | v2: powierzchnia poza maską − udział mapy poza maską | 39,1% wobec 24,5%: 14,5 pp (95%: 12,1 – 16,9); 0,0% losowań ≤ 0 | nie obalił |
| G1 | poza maską, v1 − v2, klasa przewidziana, ziarno 0 | 41,6% wobec 24,5%: 17,0 pp (95%: 14,9 – 19,3); 0,0% losowań ≤ 0 | nie obalił |
| G2 | poza maską, v1 − v2, ziarno 1 | 32,8% wobec 23,8%: 9,1 pp (95%: 7,1 – 11,2); 0,0% losowań ≤ 0 | nie obalił |
| G3 | poza maską, v1 − v2, klasa prawdziwa | 29,8% wobec 22,3%: 7,5 pp (95%: 5,9 – 9,0); 0,0% losowań ≤ 0 | nie obalił |
| G4 | dalej niż 32 px od płytki, v1 − v2 | 13,5% wobec 6,4%: 7,0 pp (95%: 5,8 – 8,3); 0,0% losowań ≤ 0 | nie obalił |
| G5 | pola 10 × 10: model wobec losowych wag | mediana Spearmana (kwartyle; mapy stałe, bez korelacji): v1 -0,07 (-0,24 – 0,13; 0); v2 0,07 (-0,11 – 0,29; 9) | nie obalił |
| G6 v1 | v1: wady przepuszczone jako ok − wady nazwane wadą | 191 i 109 zdjęć; 51,1% wobec 24,8%: 26,3 pp (95%: 21,5 – 30,9); 0,0% losowań ≤ 0 | nie obalił |
| G6 v2 | v2: wady przepuszczone jako ok − wady nazwane wadą | 141 i 159 zdjęć; 27,5% wobec 21,9%: 5,6 pp (95%: 1,5 – 9,4); 0,4% losowań ≤ 0 | nie obalił |

### Średnie udziały mapy na zdjęciach wad (w nawiasie przedział 95%, bootstrap po zdjęciach)

| Model | Mapa | Zdjęcia | Poza maską płytki | Dalej niż 32 px od płytki | Strefa karty szarości |
|---|---|---|---|---|---|
| mapa równomierna (powierzchnia kadru) | – | 300 | 39,1% (38,1%–40,1%) | 14,7% (13,5%–15,9%) | 1,2% |
| v1 (`v1_transfer`) | klasa przewidziana | 300 | 41,6% (38,9%–43,9%) | 13,5% (12,0%–15,1%) | 4,8% |
| v2 (`v2_augmentacja`) | klasa przewidziana | 300 | 24,5% (22,6%–26,6%) | 6,4% (5,7%–7,2%) | 3,3% |
| v1 (`v1_transfer`) | klasa prawdziwa | 300 | 29,8% (27,5%–32,0%) | 8,3% (7,1%–9,5%) | 1,9% |
| v2 (`v2_augmentacja`) | klasa prawdziwa | 300 | 22,3% (20,3%–24,5%) | 4,6% (4,0%–5,3%) | 1,1% |
| v1, ziarno 1 | klasa przewidziana | 300 | 32,8% (30,7%–35,0%) | 11,9% (10,5%–13,3%) | 4,0% |
| v2, ziarno 1 | klasa przewidziana | 300 | 23,8% (22,0%–25,7%) | 6,5% (5,8%–7,2%) | 2,5% |
| v1 (`v1_transfer`) | ta sama sieć z losowymi wagami | 300 | 34,0% (31,7%–36,4%) | 13,4% (11,4%–15,6%) | 0,7% |
| v2 (`v2_augmentacja`) | ta sama sieć z losowymi wagami | 291 | 35,9% (33,2%–39,2%) | 15,3% (12,7%–18,3%) | 0,6% |

### Według klasy wady: średni udział poza maską (klasa przewidziana, ziarno 0)

| Klasa | Zdjęcia | Powierzchnia poza maską | v1: poza maską | v2: poza maską | v1: dalej niż 32 px | v2: dalej niż 32 px | v1: nazwane wadą | v2: nazwane wadą |
|---|---|---|---|---|---|---|---|---|
| pęknięcie | 60 | 39,2% | 29,5% | 11,5% | 7,6% | 1,8% | 55,0% | 80,0% |
| odprysk | 60 | 40,5% | 48,5% | 45,0% | 11,3% | 8,0% | 73,3% | 90,0% |
| plama szkliwa | 60 | 39,0% | 28,7% | 11,5% | 11,0% | 3,4% | 50,0% | 73,3% |
| odchyłka odcienia | 60 | 37,7% | 49,5% | 27,5% | 18,9% | 10,5% | 3,3% | 5,0% |
| wypaczenie | 60 | 39,0% | 51,8% | 27,2% | 18,7% | 8,6% | 0,0% | 16,7% |

### Według decyzji modelu (klasa przewidziana, ziarno 0; sprawdzian G6)

| Model | Wada | Zdjęcia | Poza maską | Dalej niż 32 px | Strefa karty |
|---|---|---|---|---|---|
| v1 (`v1_transfer`) | przepuszczona jako ok | 191 | 51,1% | 18,7% | 7,0% |
| v1 (`v1_transfer`) | nazwana wadą | 109 | 24,8% | 4,4% | 1,0% |
| v2 (`v2_augmentacja`) | przepuszczona jako ok | 141 | 27,5% | 9,5% | 6,3% |
| v2 (`v2_augmentacja`) | nazwana wadą | 159 | 21,9% | 3,8% | 0,6% |

### Kontrole techniczne

| Kontrola | Wynik |
|---|---|
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v1_transfer_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v2_augmentacja_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v1_transfer_ziarno_1_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v2_augmentacja_ziarno_1_test_B.csv | 300 z 300 (100,0%) |
| maska płytki to czworokąt | 296 z 300 (98,7%) |
| mapy z samych zer (udział nieokreślony), wszystkie warianty | 9 |
| mapy bez pola zerowego (skalowanie 0-1 biblioteki odejmuje minimum), wszystkie warianty | 2 |
| największa różnica udziału poza maską: mapa biblioteki wobec pól bez skalowania 0-1 | 0,0025 |

### Zdjęcia na rysunku (docs/img/c3_gradcam_pary.jpg)

| Zdjęcie | Klasa | Linia | v1: klasa | v1: poza maską | v2: klasa | v2: poza maską |
|---|---|---|---|---|---|---|
| IMG-002149 | pęknięcie | 2 | pęknięcie | 3,4% | pęknięcie | 2,6% |
| IMG-002783 | pęknięcie | 3 | ok | 55,9% | pęknięcie | 47,8% |
| IMG-007617 | pęknięcie | 3 | ok | 52,3% | ok | 9,4% |
| IMG-002052 | odprysk | 2 | ok | 46,7% | odprysk | 38,6% |
| IMG-002493 | odprysk | 3 | pęknięcie | 47,3% | odprysk | 51,0% |
| IMG-007712 | odprysk | 3 | odprysk | 47,1% | odprysk | 51,4% |
| IMG-002848 | plama szkliwa | 2 | ok | 20,4% | ok | 22,6% |
| IMG-007567 | plama szkliwa | 2 | ok | 59,5% | plama szkliwa | 1,7% |
| IMG-002842 | odchyłka odcienia | 2 | ok | 43,1% | ok | 23,2% |
| IMG-007803 | odchyłka odcienia | 2 | ok | 37,1% | ok | 18,3% |
| IMG-002129 | wypaczenie | 3 | ok | 42,0% | ok | 43,4% |
| IMG-007376 | wypaczenie | 2 | ok | 51,6% | wypaczenie | 30,9% |
