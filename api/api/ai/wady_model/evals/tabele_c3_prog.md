# Tabele C3: próg P(ok) do kontrolera (generuje api/api/ai/wady_model/evals/c3_prog.py)

### 1. Wartości od właściciela (zalozenia.yaml)

| Wartość | Liczba | Podał | Data |
|---|---|---|---|
| pojemnosc_kontrolera | 0,10 | Grzegorz Lis (kierownik jakości); przekazane przez prowadzącego projekt w poleceniu z 2026-12-10 | 2026-12-10 |
| minimalny_recall_wad_krytycznych | 0,97 | Grzegorz Lis (kierownik jakości); przekazane przez prowadzącego projekt w poleceniu z 2026-12-10 | 2026-12-10 |

### 2. Próg z walidacji (330 zdjęć, reguła z opisu c3_prog.py)

| Przebieg | Wady krytyczne | Wolno przepuścić | P(ok) ostatniej do złapania | P(ok) pierwszej do przepuszczenia | Próg | Krytyczne do kontrolera | Dobre do kontrolera | Wszystkie do kontrolera |
|---|---|---|---|---|---|---|---|---|
| v3_al | 61 | 1 | 0,0252 | 0,0784 | 0,0518 | 60 z 61 (98,4%); dolna 95%: 92,5% | 1 z 180 (0,6%) | 107 z 330 (32,4%) |
| v3_al_ziarno_1 | 61 | 1 | 0,9782 | 0,9907 | 0,9844 | 60 z 61 (98,4%); dolna 95%: 92,5% | 41 z 180 (22,8%) | 179 z 330 (54,2%) |

### 3. Próg z walidacji na walidacji i test_B

| Przebieg | Zbiór | Pęknięcia i odpryski | Pęknięcia | Odpryski | Wszystkie wady | Dobre do kontrolera | Bez progu: krytyczne nazwane wadą | Bez progu: dobre do kontrolera |
|---|---|---|---|---|---|---|---|---|
| v3_al | walidacja | 60 z 61 (98,4%); dolna 95%: 92,5% | 31 z 31 (100,0%) | 29 z 30 (96,7%) | 106 z 150 (70,7%) | 1 z 180 (0,6%) | 61 z 61 (100,0%) | 8 z 180 (4,4%) |
| v3_al | test_B | 102 z 120 (85,0%); dolna 95%: 78,6% | 50 z 60 (83,3%) | 52 z 60 (86,7%) | 160 z 300 (53,3%) | 7 z 300 (2,3%) | 107 z 120 (89,2%) | 20 z 300 (6,7%) |
| v3_al_ziarno_1 | walidacja | 60 z 61 (98,4%); dolna 95%: 92,5% | 30 z 31 (96,8%) | 30 z 30 (100,0%) | 138 z 150 (92,0%) | 41 z 180 (22,8%) | 59 z 61 (96,7%) | 3 z 180 (1,7%) |
| v3_al_ziarno_1 | test_B | 111 z 120 (92,5%); dolna 95%: 87,3% | 58 z 60 (96,7%) | 53 z 60 (88,3%) | 207 z 300 (69,0%) | 70 z 300 (23,3%) | 96 z 120 (80,0%) | 3 z 300 (1,0%) |

### 4. Według linii przy progu z walidacji

| Przebieg | Zbiór | Linia | Pęknięcia i odpryski | Dobre do kontrolera |
|---|---|---|---|---|
| v3_al | walidacja | 1 | 51 z 51 (100,0%) | 0 z 45 (0,0%) |
| v3_al | walidacja | 2 | 5 z 5 (100,0%) | 0 z 66 (0,0%) |
| v3_al | walidacja | 3 | 4 z 5 (80,0%) | 1 z 69 (1,4%) |
| v3_al | test_B | 2 | 50 z 57 (87,7%) | 1 z 145 (0,7%) |
| v3_al | test_B | 3 | 52 z 63 (82,5%) | 6 z 155 (3,9%) |
| v3_al_ziarno_1 | walidacja | 1 | 51 z 51 (100,0%) | 22 z 45 (48,9%) |
| v3_al_ziarno_1 | walidacja | 2 | 5 z 5 (100,0%) | 2 z 66 (3,0%) |
| v3_al_ziarno_1 | walidacja | 3 | 4 z 5 (80,0%) | 17 z 69 (24,6%) |
| v3_al_ziarno_1 | test_B | 2 | 50 z 57 (87,7%) | 16 z 145 (11,0%) |
| v3_al_ziarno_1 | test_B | 3 | 61 z 63 (96,8%) | 54 z 155 (34,8%) |

### 5. Taśma (pula, 3 000 zdjęć losowych z taśmy) przy progu z walidacji

| Przebieg | Do kontrolera: wszystkie | Bez zdjęć z uczenia | Zdjęcia z uczenia | Bez progu (klasa ≠ ok) |
|---|---|---|---|---|
| v3_al | 92 z 3000 (3,1%); górna 95%: 3,6% | 89 z 2845 (3,1%); górna 95%: 3,7% | 3 z 155 (1,9%) | 192 z 3000 (6,4%) |
| v3_al_ziarno_1 | 961 z 3000 (32,0%); górna 95%: 33,5% | 863 z 2837 (30,4%); górna 95%: 31,9% | 98 z 163 (60,1%) | 112 z 3000 (3,7%) |

### 6. Taśma według linii i miesiąca (ziarno 0)

| Linia / miesiąc | Do kontrolera |
|---|---|
| 1 / 2026-07 | 15 z 316 (4,7%) |
| 1 / 2026-08 | 8 z 332 (2,4%) |
| 1 / 2026-09 | 8 z 354 (2,3%) |
| 2 / 2026-07 | 4 z 339 (1,2%) |
| 2 / 2026-08 | 8 z 330 (2,4%) |
| 2 / 2026-09 | 4 z 330 (1,2%) |
| 3 / 2026-07 | 15 z 353 (4,2%) |
| 3 / 2026-08 | 9 z 315 (2,9%) |
| 3 / 2026-09 | 21 z 331 (6,3%) |
| linia 1, razem | 31 z 1002 (3,1%) |
| linia 2, razem | 16 z 999 (1,6%) |
| linia 3, razem | 45 z 999 (4,5%) |
| 2026-07, razem | 34 z 1008 (3,4%) |
| 2026-08, razem | 25 z 977 (2,6%) |
| 2026-09, razem | 33 z 1015 (3,3%) |

### 7. Inne progi: wariant dla każdej klasy, próg budżetu i próg wymagany przez test_B

| Przebieg | Próg | Wartość | Taśma do kontrolera | test_B: pęknięcia i odpryski | test_B: pęknięcia | test_B: odpryski | test_B: dobre do kontrolera |
|---|---|---|---|---|---|---|---|
| v3_al | z walidacji (łącznie) | 0,0518 | 92 z 3000 (3,1%) | 102 z 120 (85,0%) | 50 z 60 (83,3%) | 52 z 60 (86,7%) | 7 z 300 (2,3%) |
| v3_al | z walidacji, każda klasa osobno (opis wariantu) | 0,0784 | 97 z 3000 (3,2%) | 103 z 120 (85,8%) | 51 z 60 (85,0%) | 52 z 60 (86,7%) | 7 z 300 (2,3%) |
| v3_al | budżetu (pełne 10% taśmy, P6) | 0,6888 | 300 z 3000 (10,0%) | 110 z 120 (91,7%) | 54 z 60 (90,0%) | 56 z 60 (93,3%) | 26 z 300 (8,7%) |
| v3_al | wymagany przez test_B (opis, nie do przyjęcia: dobrany na teście) | 0,9592 | 966 z 3000 (32,2%) | 117 z 120 (97,5%) | – | – | 86 z 300 (28,7%) |
| v3_al_ziarno_1 | z walidacji (łącznie) | 0,9844 | 961 z 3000 (32,0%) | 111 z 120 (92,5%) | 58 z 60 (96,7%) | 53 z 60 (88,3%) | 70 z 300 (23,3%) |
| v3_al_ziarno_1 | z walidacji, każda klasa osobno (opis wariantu) | 0,9907 | 1187 z 3000 (39,6%) | 112 z 120 (93,3%) | 58 z 60 (96,7%) | 54 z 60 (90,0%) | 83 z 300 (27,7%) |
| v3_al_ziarno_1 | budżetu (pełne 10% taśmy, P6) | 0,8801 | 300 z 3000 (10,0%) | 103 z 120 (85,8%) | 53 z 60 (88,3%) | 50 z 60 (83,3%) | 18 z 300 (6,0%) |
| v3_al_ziarno_1 | wymagany przez test_B (opis, nie do przyjęcia: dobrany na teście) | 0,9986 | 1970 z 3000 (65,7%) | 117 z 120 (97,5%) | – | – | 155 z 300 (51,7%) |

### 7b. Próg z losowań walidacji (bootstrap; P4 dotyczy ziarna 0)

| Przebieg | Losowania | Próg: 95% losowań | Taśma: 95% losowań | Taśma: najwięcej | Losowania z taśmą ponad pojemność |
|---|---|---|---|---|---|
| v3_al | 1000 | 0,0017–0,0784 | 2,3%–3,2% | 3,2% | 0,0% |
| v3_al_ziarno_1 | 1000 | 0,0078–0,9907 | 1,9%–39,6% | 39,6% | 59,9% |

### 8. Krzywa progu (ziarno 0; kolumny test_B to opis, nie wybór progu)

| Próg P(ok) | Walidacja: krytyczne | Walidacja: dobre do kontrolera | test_B: krytyczne | test_B: dobre do kontrolera | Taśma do kontrolera |
|---|---|---|---|---|---|
| 0,010 | 58 z 61 (95,1%) | 0 z 180 (0,0%) | 100 z 120 (83,3%) | 2 z 300 (0,7%) | 77 z 3000 (2,6%) |
| 0,020 | 59 z 61 (96,7%) | 1 z 180 (0,6%) | 100 z 120 (83,3%) | 5 z 300 (1,7%) | 86 z 3000 (2,9%) |
| 0,050 | 60 z 61 (98,4%) | 1 z 180 (0,6%) | 101 z 120 (84,2%) | 7 z 300 (2,3%) | 92 z 3000 (3,1%) |
| 0,100 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 103 z 120 (85,8%) | 9 z 300 (3,0%) | 100 z 3000 (3,3%) |
| 0,200 | 61 z 61 (100,0%) | 4 z 180 (2,2%) | 107 z 120 (89,2%) | 12 z 300 (4,0%) | 123 z 3000 (4,1%) |
| 0,300 | 61 z 61 (100,0%) | 4 z 180 (2,2%) | 107 z 120 (89,2%) | 14 z 300 (4,7%) | 150 z 3000 (5,0%) |
| 0,500 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 107 z 120 (89,2%) | 20 z 300 (6,7%) | 193 z 3000 (6,4%) |
| 0,700 | 61 z 61 (100,0%) | 13 z 180 (7,2%) | 111 z 120 (92,5%) | 27 z 300 (9,0%) | 310 z 3000 (10,3%) |
| 0,800 | 61 z 61 (100,0%) | 17 z 180 (9,4%) | 113 z 120 (94,2%) | 41 z 300 (13,7%) | 406 z 3000 (13,5%) |
| 0,900 | 61 z 61 (100,0%) | 29 z 180 (16,1%) | 116 z 120 (96,7%) | 60 z 300 (20,0%) | 623 z 3000 (20,8%) |
| 0,950 | 61 z 61 (100,0%) | 51 z 180 (28,3%) | 117 z 120 (97,5%) | 81 z 300 (27,0%) | 897 z 3000 (29,9%) |
| 0,990 | 61 z 61 (100,0%) | 87 z 180 (48,3%) | 118 z 120 (98,3%) | 136 z 300 (45,3%) | 1647 z 3000 (54,9%) |
| 0,999 | 61 z 61 (100,0%) | 140 z 180 (77,8%) | 119 z 120 (99,2%) | 214 z 300 (71,3%) | 2443 z 3000 (81,4%) |

### 9. MES, lipiec-wrzesień 2026 (P5)

| Miara | Wartość |
|---|---|
| sortownia: płytki | 9 638 830 |
| sortownia: odrzuty pęknięć i odprysków | 162 250 |
| sortownia: wszystkie odrzuty | 340 130 |
| audyt wyjściowy: płytki skontrolowane | 456 512 |
| audyt wyjściowy: pęknięcia i odpryski | 41 |
| odsetek odrzutów krytycznych | 1,68% |
| odsetek wszystkich odrzutów | 3,53% |
| odsetek krytycznych w audycie | 0,009% |
| oszacowanie wad krytycznych na taśmie | 1,69% |

### 10. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| P1 | Próg z walidacji daje na test_B recall pęknięć i odprysków ≥ 0,97 | pęknięcia i odpryski test_B z P(ok) < 0,0518 | recall < 0,97 | 102 z 120 (85,0%); dolna granica 95%: 78,6% | obalił |
| P1b | To samo dla każdej klasy osobno (≥ 0,97) | jak P1, osobno pęknięcia i odpryski | którakolwiek klasa < 0,97 | pekniecie: 50 z 60 (83,3%); odprysk: 52 z 60 (86,7%) | obalił |
| P2 | Przy tym progu kontroler dostaje najwyżej 10,0% płytek z taśmy | zdjęcia taśmy (pula, strumień `tasma`) z P(ok) < próg | odsetek > 10,0% | 92 z 3000 (3,1%); górna granica 95%: 3,6% | nie obalił |
| P3 | Drugi przebieg uczenia (ziarno 1) prowadzi do tych samych wniosków | ta sama reguła na walidacji v3_al z ziarnem 1, potem P1 i P2 | inny werdykt P1 albo P2 albo odsetek taśmy różny o > 5 pp | próg 0,9844; test_B 111 z 120 (92,5%) (P1: obalił); taśma 961 z 3000 (32,0%) (P2: obalił); różnica taśmy 29,0 pp | obalił |
| P4 | Próg nie zależy od pojedynczych zdjęć walidacji | 1000 losowań wad krytycznych walidacji ze zwracaniem, próg z każdego, odsetek taśmy przy nim | w > 5,0% losowań odsetek taśmy > 10,0% | próg (95% losowań) 0,0017–0,0784; taśma 2,3%–3,2%; ponad 10,0%: 0,0% losowań | nie obalił |
| P5 | Kontroler dostaje z taśmy co najmniej tyle płytek, ile jest na niej wad krytycznych (MES) | odsetek taśmy do kontrolera wobec oszacowania z MES (sortownia + audyt, lipiec-wrzesień 2026) | odsetek taśmy < oszacowanie | 3,1% wobec 1,69% | nie obalił |
| P6 | Przy pełnym wykorzystaniu kontrolera (10,0% taśmy) recall na test_B ≥ 0,97 | próg budżetu z samej taśmy (0,6888), recall pęknięć i odprysków na test_B | recall < 0,97 | 110 z 120 (91,7%); taśma 300 z 3000 (10,0%) | obalił |

Ile pęknięć i odprysków bez żadnego przepuszczonego potwierdza recall ≥ 0,97 (dolna granica 95%): 99.

Próg w zalozenia.yaml: 0.05182, wyliczony: 0.05182 (zgodny).
