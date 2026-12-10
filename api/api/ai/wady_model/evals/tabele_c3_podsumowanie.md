# Tabele C3: podsumowanie Wad płytek (generuje api/api/ai/wady_model/evals/c3_podsumowanie.py)

### Porównanie średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)

| Wersja | test_A: macro-F1 | test_A: wady nazwane wadą | test_A: dobre do kontrolera | test_B: macro-F1 | test_B: wady nazwane wadą | test_B: pęknięcia i odpryski nazwane wadą | test_B: dobre do kontrolera | test_nowa: nakłucia nazwane wadą | test_nowa: dobre do kontrolera |
|---|---|---|---|---|---|---|---|---|---|
| v1 (bez augmentacji) | 0,769 (0,772; 0,765) | 73,8% (76,0%; 71,5%) | 7,3% (7,5%; 7,1%) | 0,511 (0,501; 0,521) | 37,7% (36,3%; 39,0%) | 66,7% (64,2%; 69,2%) | 0,7% (0,7%; 0,7%) | 1,7% (3,3%; 0,0%) | 0,0% (0,0%; 0,0%) |
| v2 (karta szarości, augmentacja) | 0,734 (0,711; 0,756) | 66,8% (63,0%; 70,5%) | 3,8% (1,2%; 6,2%) | 0,615 (0,619; 0,612) | 53,3% (53,0%; 53,7%) | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 5,0% (6,7%; 3,3%) | 3,3% (0,0%; 6,7%) |
| v3: active learning, 300 ocen | 0,819 (0,811; 0,827) | 75,5% (74,5%; 76,5%) | 3,1% (3,8%; 2,5%) | 0,652 (0,657; 0,646) | 56,2% (56,7%; 55,7%) | 90,4% (91,7%; 89,2%) | 0,3% (0,7%; 0,0%) | 0,0% (0,0%; 0,0%) | 0,0% (0,0%; 0,0%) |
| v3: losowe 300 ocen | 0,814 (0,835; 0,793) | 78,0% (81,5%; 74,5%) | 5,6% (7,1%; 4,2%) | 0,653 (0,665; 0,640) | 58,0% (59,0%; 57,0%) | 84,2% (85,8%; 82,5%) | 7,0% (6,3%; 7,7%) | 5,0% (6,7%; 3,3%) | 3,3% (3,3%; 3,3%) |
| v3_al: v3 AL + nakłucie (dla odniesienia) | nie oceniono | nie oceniono | nie oceniono | 0,660 (0,672; 0,648) | 56,8% (60,0%; 53,7%) | 84,6% (89,2%; 80,0%) | 3,8% (6,7%; 1,0%) | 98,3% (100,0%; 96,7%) | 5,0% (10,0%; 0,0%) |

### test_A: pęknięcia i odpryski nazwane wadą

| Wersja | Średnio (ziarno 0; ziarno 1) |
|---|---|
| v1 (bez augmentacji) | 90,0% (91,2%; 88,8%) |
| v2 (karta szarości, augmentacja) | 96,2% (93,8%; 98,8%) |
| v3: active learning, 300 ocen | 97,5% (97,5%; 97,5%) |
| v3: losowe 300 ocen | 96,9% (97,5%; 96,2%) |

### Sprawdziany

| # | Wynik | Werdykt |
|---|---|---|
| C1 | spadek macro-F1 na test_A wobec v2: v3_AL -0,085; v3_losowe -0,081 | nie obalił |
| C2 | AL − losowe na test_A: średnio 0,005, rozrzut ziaren 0,042; ziarno 0: -0,024, 89,1% losowań ≤ 0; ziarno 1: 0,033, 5,4% losowań ≤ 0 | obalił |
| C3 | nakłucia nazwane wadą: v1 1,7%; v2 5,0%; v3_AL 0,0%; v3_losowe 5,0% | nie obalił |
| Z1 v1 | różnica macro-F1 ziaren na test_A 0,007 | nie obalił |
| Z1 v2 | różnica macro-F1 ziaren na test_A 0,045 | nie obalił |
| Z1 v3_AL | różnica macro-F1 ziaren na test_A 0,016 | nie obalił |
| Z1 v3_losowe | różnica macro-F1 ziaren na test_A 0,042 | nie obalił |
| W1 | jednostronny test Fishera, p = 0,4456 | obalił |
| W2 | jednostronny test Fishera, p = 0,0000 | nie obalił |

### Odsetek wad wśród zdjęć wybranych do oceny Haliny (oceny odczytane z Label Studio)

| Zestaw | Rundy | Oceny | Różne zdjęcia | Wady z instrukcji | Inna wada | Nie wiem | Wady razem | Wg przebiegu (wady / oceny) |
|---|---|---|---|---|---|---|---|---|
| active learning (entropia) | 6 | 600 | 550 | 26 | 3 | 17 | 29 (4,8%; 95%: 3,4%–6,9%) | 17 / 300; 12 / 300 |
| losowo z puli | 6 | 600 | 576 | 23 | 4 | 14 | 27 (4,5%; 95%: 3,1%–6,5%) | 14 / 300; 13 / 300 |
| runda celowana: linia 3 z pojemnika od 2026-08-01 | 5 | 500 | 500 | 37 | 34 | 7 | 71 (14,2%; 95%: 11,4%–17,5%) | 71 / 500 |
| kontrola K1: linia 3, lipiec | 1 | 100 | 100 | 9 | 0 | 4 | 9 (9,0%; 95%: 4,8%–16,2%) | 9 / 100 |
| kontrola K2: linie 1 i 2 od 2026-08-01 | 1 | 100 | 100 | 7 | 0 | 5 | 7 (7,0%; 95%: 3,4%–13,7%) | 7 / 100 |

### Koszt dogrania danych

| Co | Liczba |
|---|---|
| oceny Haliny w Label Studio (wszystkie rundy) | 1 900 |
| rundy po 100 zdjęć | 19 |
| różne ocenione zdjęcia | 1 675 |
| jeden przebieg active learningu: oceny; rundy | 300; 3 |

### Zdjęcia z partii test_nowa w douczaniu modeli v3

| Model | Zdjęcia puli w douczaniu | Z partii test_nowa |
|---|---|---|
| v3_aktywne_uczenie | 287 | 7 |
| v3_aktywne_uczenie_ziarno_1 | 293 | 2 |
| v3_kontrola_losowa | 291 | 17 |
| v3_kontrola_losowa_ziarno_1 | 291 | 17 |
