# Tabele raportu docs/c1_stabilnosc.md

Wygenerowane przez `api/api/ai/segmentacja/evals/stabilnosc.py`. Nie edytuj ręcznie.

### Członkowie w obu migawkach

| Co | Członkowie |
|---|---|
| W `cechy_segmentacji` na 2026-08-31 | 217 641 |
| W `cechy_segmentacji` na 2026-09-30 | 213 916 |
| W obu migawkach (zbiór porównania) | 208 388 |
| Tylko w sierpniu (zakupy wypadły z okna) | 9 253 |
| Tylko we wrześniu (zakup we wrześniu 2026, bez zakupu w oknie sierpniowym) | 5 528 |
| W obu migawkach i z zakupem we wrześniu 2026 | 29 030 |

Model v4 dopasowany na 2026-08-31 (wszyscy członkowie sierpnia): 10 segmentów, szum 5,01%.

### Segmenty modelu sierpniowego: Segmentacja v4 (`v2_hdbscan`)

| Segment w sierpniu | Para we wrześniu (model od nowa) | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. prem | chemia | zwroty | promo | % z jednym zakupem | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S6 | S9 | 48 255 | 22,17 | 116 | 4 | 747,42 | 0,789 | 0,028 | 0,096 | 0,162 | 0,741 | 7,2 | 0,2 |
| S9 | S6 | 28 481 | 13,09 | 411 | 1 | 1 217,94 | 0,002 | 0,023 | 0,076 | 0,000 | 0,000 | 97,6 | 1,4 |
| S5 | S1 | 26 430 | 12,14 | 46 | 15 | 3 493,87 | 0,115 | 0,024 | 0,439 | 0,021 | 0,050 | 0,6 | 66,6 |
| S7 | S7 | 26 305 | 12,09 | 117 | 4 | 1 469,47 | 0,243 | 0,015 | 0,046 | 0,043 | 0,189 | 1,5 | 1,7 |
| S1 | S8 | 18 889 | 8,68 | 175 | 2 | 2 402,08 | 0,047 | 0,047 | 0,054 | 0,003 | 0,491 | 0,0 | 1,2 |
| S8 | S5 | 18 758 | 8,62 | 324 | 2 | 2 794,41 | 0,067 | 0,043 | 0,052 | 0,003 | 0,001 | 0,1 | 2,0 |
| S2 | S2 | 14 954 | 6,87 | 151 | 3 | 5 450,33 | 0,087 | 0,579 | 0,013 | 0,035 | 0,139 | 9,2 | 0,3 |
| S4 | S4 | 11 391 | 5,23 | 284 | 1 | 309,94 | 0,995 | 0,014 | 0,066 | 0,003 | 0,002 | 62,1 | 0,9 |
| S3 | S3 | 8 938 | 4,11 | 297 | 1 | 1 187,32 | 0,031 | 0,072 | 0,071 | 0,003 | 1,000 | 66,0 | 0,5 |
| S0 | S0 | 4 335 | 1,99 | 391 | 1 | 0,00 | 0,491 | 0,073 | 0,091 | 1,000 | 0,281 | 88,6 | 0,4 |
| szum | – | 10 905 | 5,01 | 273 | 2 | 1 292,57 | 0,292 | 0,282 | 0,090 | 0,135 | 0,110 | 39,0 | 5,1 |

### Segmenty modelu sierpniowego: Segmentacja v2 (`v1_rfm_log`)

| Segment w sierpniu | Para we wrześniu (model od nowa) | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. prem | chemia | zwroty | promo | % z jednym zakupem | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S1 | S4 | 59 847 | 27,50 | 153 | 3 | 2 680,28 | 0,124 | 0,147 | 0,051 | 0,020 | 0,255 | 13,5 | 1,0 |
| S0 | S0 | 59 331 | 27,26 | 103 | 3 | 705,60 | 0,555 | 0,047 | 0,085 | 0,110 | 0,437 | 21,2 | 2,2 |
| S2 | S2 | 55 676 | 25,58 | 552 | 1 | 1 032,35 | 0,256 | 0,078 | 0,082 | 0,032 | 0,226 | 53,4 | 3,3 |
| S4 | S1 | 38 388 | 17,64 | 48 | 11 | 2 969,38 | 0,292 | 0,035 | 0,299 | 0,055 | 0,255 | 0,0 | 42,2 |
| S3 | S3 | 4 399 | 2,02 | 394 | 1 | 0,00 | 0,498 | 0,072 | 0,091 | 0,989 | 0,281 | 88,6 | 0,4 |

### Odsetek członków, którzy zostali w swoim segmencie

| Wersja | Tryb | Segmenty sierpień / wrzesień | Szum sierpień / wrzesień | Członkowie z segmentem w sierpniu | % w tym samym segmencie | % razem z szumem → szum | Z segmentu do szumu | ARI | Najwyższy % z 20 losowych | % wśród kupujących we wrześniu | % wśród niekupujących we wrześniu |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Segmentacja v4 (`v2_hdbscan`) | model z sierpnia przypisuje wrzesień | 10 / 10 | 4,93% / 5,27% | 198 113 | 94,84 | 94,35 | 2 261 | 0,896 | 13,12 | 81,05 | 97,12 |
| Segmentacja v4 (`v2_hdbscan`) | model dopasowany od nowa na wrześniu | 10 / 10 | 4,93% / 2,69% | 198 113 | 91,74 | 89,34 | 1 174 | 0,812 | 13,65 | 82,46 | 93,26 |
| Segmentacja v2 (`v1_rfm_log`) | model z sierpnia przypisuje wrzesień | 5 / 5 | 0,00% / 0,00% | 208 388 | 92,76 | 92,76 | 0 | 0,814 | 24,97 | 80,57 | 94,73 |
| Segmentacja v2 (`v1_rfm_log`) | model dopasowany od nowa na wrześniu | 5 / 5 | 0,00% / 0,00% | 208 388 | 89,85 | 89,85 | 0 | 0,743 | 24,85 | 79,19 | 91,57 |

### Dopasowanie numerów (algorytm węgierski)

| Wersja | Tryb | Numery bez zmian | Pary (wrzesień → sierpień) | Wrześniowe segmenty bez pary |
|---|---|---|---|---|
| Segmentacja v4 (`v2_hdbscan`) | model z sierpnia przypisuje wrzesień | tak | wrz. S0 → sier. S0, wrz. S1 → sier. S1, wrz. S2 → sier. S2, wrz. S3 → sier. S3, wrz. S4 → sier. S4, wrz. S5 → sier. S5, wrz. S6 → sier. S6, wrz. S7 → sier. S7, wrz. S8 → sier. S8, wrz. S9 → sier. S9 | brak |
| Segmentacja v4 (`v2_hdbscan`) | model dopasowany od nowa na wrześniu | nie | wrz. S0 → sier. S0, wrz. S1 → sier. S5, wrz. S2 → sier. S2, wrz. S3 → sier. S3, wrz. S4 → sier. S4, wrz. S5 → sier. S8, wrz. S6 → sier. S9, wrz. S7 → sier. S7, wrz. S8 → sier. S1, wrz. S9 → sier. S6 | brak |
| Segmentacja v2 (`v1_rfm_log`) | model z sierpnia przypisuje wrzesień | tak | wrz. S0 → sier. S0, wrz. S1 → sier. S1, wrz. S2 → sier. S2, wrz. S3 → sier. S3, wrz. S4 → sier. S4 | brak |
| Segmentacja v2 (`v1_rfm_log`) | model dopasowany od nowa na wrześniu | nie | wrz. S0 → sier. S0, wrz. S1 → sier. S4, wrz. S2 → sier. S2, wrz. S3 → sier. S3, wrz. S4 → sier. S1 | brak |

### Macierz przepływów: Segmentacja v4 (`v2_hdbscan`), model z sierpnia przypisuje wrzesień

| Sierpień \ wrzesień | S6 | S5 | S7 | S9 | S1 | S8 | S2 | S4 | S3 | S0 | szum | Razem | % w tym samym segmencie |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S6 | 46 306 | 19 | 580 | 12 | 86 | 6 | 40 | 231 | 156 | 142 | 313 | 47 891 | 96,7 |
| S5 | 23 | 25 311 | 118 | 92 | 43 | 89 | 4 | 10 | 1 | 0 | 702 | 26 393 | 95,9 |
| S7 | 579 | 190 | 24 112 | 241 | 166 | 152 | 58 | 201 | 62 | 19 | 247 | 26 027 | 92,6 |
| S9 | 7 | 80 | 247 | 22 535 | 597 | 387 | 24 | 13 | 2 | 16 | 105 | 24 013 | 93,8 |
| S1 | 70 | 37 | 184 | 32 | 18 048 | 36 | 125 | 15 | 71 | 0 | 70 | 18 688 | 96,6 |
| S8 | 7 | 96 | 129 | 162 | 86 | 17 635 | 60 | 40 | 0 | 1 | 178 | 18 394 | 95,9 |
| S2 | 23 | 5 | 52 | 16 | 73 | 55 | 13 948 | 21 | 33 | 14 | 376 | 14 616 | 95,4 |
| S4 | 231 | 20 | 265 | 8 | 52 | 55 | 29 | 9 588 | 0 | 18 | 128 | 10 394 | 92,2 |
| S3 | 202 | 7 | 86 | 1 | 510 | 0 | 91 | 0 | 6 810 | 4 | 94 | 7 805 | 87,3 |
| S0 | 159 | 0 | 33 | 1 | 10 | 4 | 16 | 10 | 6 | 3 605 | 48 | 3 892 | 92,6 |
| szum | 119 | 566 | 128 | 51 | 122 | 74 | 343 | 118 | 14 | 27 | 8 713 | 10 275 | – |

### Macierz przepływów: Segmentacja v4 (`v2_hdbscan`), model dopasowany od nowa na wrześniu

| Sierpień \ wrzesień | S6 | S5 | S7 | S9 | S1 | S8 | S2 | S4 | S3 | S0 | szum | Razem | % w tym samym segmencie |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S6 | 45 692 | 32 | 1 219 | 6 | 197 | 5 | 31 | 240 | 133 | 131 | 205 | 47 891 | 95,4 |
| S5 | 51 | 25 671 | 268 | 64 | 120 | 153 | 8 | 10 | 0 | 0 | 48 | 26 393 | 97,3 |
| S7 | 980 | 235 | 23 214 | 207 | 526 | 299 | 184 | 210 | 14 | 19 | 139 | 26 027 | 89,2 |
| S9 | 10 | 555 | 894 | 21 390 | 596 | 399 | 60 | 13 | 0 | 16 | 80 | 24 013 | 89,1 |
| S1 | 220 | 51 | 436 | 34 | 17 549 | 54 | 188 | 16 | 71 | 0 | 69 | 18 688 | 93,9 |
| S8 | 11 | 172 | 456 | 195 | 104 | 16 874 | 474 | 38 | 0 | 1 | 69 | 18 394 | 91,7 |
| S2 | 173 | 16 | 172 | 69 | 642 | 205 | 12 999 | 21 | 35 | 13 | 271 | 14 616 | 88,9 |
| S4 | 338 | 65 | 351 | 18 | 60 | 54 | 33 | 9 343 | 0 | 18 | 114 | 10 394 | 89,9 |
| S3 | 1 594 | 6 | 82 | 1 | 508 | 0 | 77 | 0 | 5 402 | 4 | 131 | 7 805 | 69,2 |
| S0 | 163 | 4 | 35 | 2 | 10 | 3 | 11 | 8 | 3 | 3 605 | 48 | 3 892 | 92,6 |
| szum | 447 | 793 | 541 | 1 511 | 252 | 114 | 1 783 | 359 | 17 | 27 | 4 431 | 10 275 | – |

### Macierz przepływów: Segmentacja v2 (`v1_rfm_log`), model z sierpnia przypisuje wrzesień

| Sierpień \ wrzesień | S1 | S0 | S2 | S4 | S3 | Razem | % w tym samym segmencie |
|---|---|---|---|---|---|---|---|
| S1 | 55 105 | 786 | 3 091 | 850 | 15 | 59 847 | 92,1 |
| S0 | 2 655 | 53 068 | 2 074 | 1 419 | 115 | 59 331 | 89,4 |
| S2 | 625 | 924 | 45 185 | 30 | 104 | 46 868 | 96,4 |
| S4 | 981 | 933 | 192 | 36 282 | 0 | 38 388 | 94,5 |
| S3 | 30 | 260 | 4 | 0 | 3 660 | 3 954 | 92,6 |

### Macierz przepływów: Segmentacja v2 (`v1_rfm_log`), model dopasowany od nowa na wrześniu

| Sierpień \ wrzesień | S1 | S0 | S2 | S4 | S3 | Razem | % w tym samym segmencie |
|---|---|---|---|---|---|---|---|
| S1 | 52 174 | 607 | 6 200 | 851 | 15 | 59 847 | 87,2 |
| S0 | 4 411 | 50 233 | 3 010 | 1 562 | 115 | 59 331 | 84,7 |
| S2 | 673 | 875 | 45 183 | 31 | 106 | 46 868 | 96,4 |
| S4 | 1 350 | 672 | 388 | 35 978 | 0 | 38 388 | 93,7 |
| S3 | 32 | 258 | 0 | 0 | 3 664 | 3 954 | 92,7 |

### Sprawdziany

| Sprawdzian | Wariant | Wynik | Werdykt |
|---|---|---|---|
| 1 | Segmentacja v4 (`v2_hdbscan`), model z sierpnia przypisuje wrzesień | 94,84 wobec najwyżej 13,12 | nie obalił |
| 2 | Segmentacja v4 (`v2_hdbscan`), model z sierpnia przypisuje wrzesień | 94,84% (próg 90%) | nie obalił |
| 1 | Segmentacja v4 (`v2_hdbscan`), model dopasowany od nowa na wrześniu | 91,74 wobec najwyżej 13,65 | nie obalił |
| 2 | Segmentacja v4 (`v2_hdbscan`), model dopasowany od nowa na wrześniu | 91,74% (próg 90%) | nie obalił |
| 1 | Segmentacja v2 (`v1_rfm_log`), model z sierpnia przypisuje wrzesień | 92,76 wobec najwyżej 24,97 | nie obalił |
| 2 | Segmentacja v2 (`v1_rfm_log`), model z sierpnia przypisuje wrzesień | 92,76% (próg 90%) | nie obalił |
| 1 | Segmentacja v2 (`v1_rfm_log`), model dopasowany od nowa na wrześniu | 89,85 wobec najwyżej 24,85 | nie obalił |
| 2 | Segmentacja v2 (`v1_rfm_log`), model dopasowany od nowa na wrześniu | 89,85% (próg 90%) | obalił |
| 3 | model z sierpnia przypisuje wrzesień | v4 94,84% wobec v2 92,76% | nie obalił |
| 3 | model od nowa na wrześniu | v4 91,74% wobec v2 89,85% | nie obalił |
| 4 | Segmentacja v4 (`v2_hdbscan`), niekupujący we wrześniu | 97,12% (próg 95%) | nie obalił |
| 4 | Segmentacja v2 (`v1_rfm_log`), niekupujący we wrześniu | 94,73% (próg 95%) | obalił |
