# Tabele raportu docs/c1_hdbscan.md

Wygenerowane przez `api/api/ai/segmentacja/evals/ocena_v2_hdbscan.py`. Nie edytuj ręcznie.

### Siatka min_cluster_size (Segmentacja v4)

| min_cluster_size | Klastry | Szum | Największy / najmniejszy klaster | Silhouette bez szumu | Najwyższe z 20 losowych | Silhouette v3 na tych samych członkach | ARI z v3 | ≥ 3 klastry i szum ≤ 20% | Sprawdzian 3 | Czas HDBSCAN, s |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 000 | 19 | 2 325 (1,09%) | 46 287 / 1 214 | 0,047 | −0,019 | 0,226 | 0,326 | tak | nie obalił | 9 |
| 2 000 | 13 | 2 884 (1,35%) | 50 586 / 2 000 | 0,077 | −0,010 | 0,227 | 0,344 | tak | nie obalił | 3 |
| 3 000 | 12 | 2 851 (1,33%) | 50 586 / 3 182 | 0,083 | −0,009 | 0,226 | 0,345 | tak | nie obalił | 3 |
| 4 000 | 10 | 5 762 (2,69%) | 50 586 / 4 054 | 0,113 | −0,008 | 0,226 | 0,353 | tak | nie obalił | 6 |
| 6 000 | 8 | 15 750 (7,36%) | 50 586 / 10 940 | 0,113 | −0,006 | 0,225 | 0,349 | tak | nie obalił | 3 |

Wybrany min_cluster_size: 4 000. Warunki spełniają: 1 000, 2 000, 3 000, 4 000, 6 000. UMAP do 10 wymiarów: 41 s.

### Klastry w siatce: liczebności od największego

| min_cluster_size | Liczebności klastrów (bez szumu) |
|---|---|
| 1 000 | 46 287 / 28 053 / 25 963 / 25 398 / 18 440 / 16 991 / 14 853 / 10 940 / 5 934 / 3 556 / 2 021 / 2 000 / 1 999 / 1 785 / 1 781 / 1 635 / 1 507 / 1 234 / 1 214 |
| 2 000 | 50 586 / 28 053 / 27 750 / 25 398 / 18 440 / 16 991 / 16 181 / 10 940 / 5 934 / 3 556 / 3 182 / 2 021 / 2 000 |
| 3 000 | 50 586 / 28 053 / 27 750 / 25 398 / 18 440 / 16 991 / 16 181 / 10 940 / 5 934 / 4 054 / 3 556 / 3 182 |
| 4 000 | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |
| 6 000 | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 |

### Linie bazowe: Segmentacja v2 i v3 na 12 cechach

| Wersja | Klastry | Liczebności od największego | Silhouette (próbka 20 000 wszystkich) | Najwyższe z 20 losowych |
|---|---|---|---|---|
| Segmentacja v2 (`v1_rfm_log`), segmenty z R, F, M | 5 | 60 363 / 56 230 / 54 781 / 38 422 / 4 120 | 0,059 | – |
| Segmentacja v3 (`v2_kmeans`), k-means k = 5 na 12 cechach | 5 | 86 059 / 69 651 / 31 200 / 20 767 / 6 239 | 0,223 | −0,003 |

ARI między v2 a v3: 0,174.

### Segmentacja v3: inne ziarna (sprawdzian 2)

| Ziarno | ARI z v3 | Liczebności od największego |
|---|---|---|
| 1 | 0,724 | 80 249 / 45 217 / 37 034 / 30 900 / 20 516 |
| 2 | 0,998 | 85 997 / 69 660 / 31 196 / 20 763 / 6 300 |
| 3 | 0,456 | 77 372 / 43 528 / 33 921 / 30 850 / 28 245 |
| 4 | 0,997 | 86 238 / 69 494 / 31 193 / 20 761 / 6 230 |
| 5 | 0,724 | 80 259 / 45 217 / 37 024 / 30 900 / 20 516 |

### Segmentacja v3: profil segmentów

| Segment | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z jednym zakupem | % pozyskanych online | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 86 059 | 40,23 | 263 | 2 | 1 761,05 | 0,135 | 0,507 | 0,037 | 0,204 | 0,106 | 0,048 | 0,031 | 0,018 | 0,208 | 36,8 | 27,7 | 2,0 |
| S1 | 69 651 | 32,56 | 119 | 4 | 886,80 | 0,628 | 0,098 | 0,017 | 0,082 | 0,300 | 0,063 | 0,354 | 0,103 | 0,548 | 10,0 | 71,6 | 0,4 |
| S3 | 31 200 | 14,59 | 41 | 14 | 3 247,05 | 0,160 | 0,304 | 0,022 | 0,053 | 0,083 | 0,468 | 0,054 | 0,024 | 0,098 | 3,2 | 15,2 | 57,6 |
| S2 | 20 767 | 9,71 | 170 | 2 | 3 917,90 | 0,198 | 0,111 | 0,574 | 0,121 | 0,090 | 0,018 | 0,025 | 0,030 | 0,159 | 22,0 | 31,4 | 0,4 |
| S4 | 6 239 | 2,92 | 301 | 1 | 0,00 | 0,564 | 0,288 | 0,065 | 0,139 | 0,166 | 0,090 | 0,179 | 0,915 | 0,360 | 59,3 | 50,7 | 0,4 |

### Segmentacja v4 (`v2_hdbscan`, min_cluster_size = 4 000): profil

| Segment | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z jednym zakupem | % pozyskanych online | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S9 | 50 586 | 23,65 | 118 | 4 | 750,86 | 0,769 | 0,150 | 0,031 | 0,084 | 0,201 | 0,098 | 0,376 | 0,153 | 0,747 | 8,9 | 81,6 | 0,2 |
| S7 | 28 053 | 13,11 | 125 | 4 | 1 430,32 | 0,241 | 0,065 | 0,016 | 0,141 | 0,374 | 0,049 | 0,210 | 0,049 | 0,182 | 4,1 | 49,2 | 1,7 |
| S1 | 27 750 | 12,97 | 42 | 15 | 3 464,11 | 0,117 | 0,339 | 0,023 | 0,052 | 0,079 | 0,449 | 0,050 | 0,020 | 0,050 | 1,6 | 9,1 | 65,5 |
| S6 | 25 398 | 11,87 | 351 | 1 | 1 356,95 | 0,002 | 0,509 | 0,048 | 0,186 | 0,123 | 0,049 | 0,025 | 0,000 | 0,000 | 96,9 | 24,4 | 1,4 |
| S8 | 20 818 | 9,73 | 179 | 2 | 2 383,22 | 0,047 | 0,511 | 0,053 | 0,193 | 0,097 | 0,060 | 0,027 | 0,004 | 0,496 | 0,0 | 26,0 | 1,6 |
| S5 | 18 440 | 8,62 | 331 | 2 | 2 817,21 | 0,065 | 0,545 | 0,041 | 0,186 | 0,099 | 0,053 | 0,023 | 0,002 | 0,001 | 0,1 | 23,6 | 1,8 |
| S2 | 16 181 | 7,56 | 162 | 3 | 5 237,40 | 0,082 | 0,110 | 0,559 | 0,129 | 0,099 | 0,013 | 0,025 | 0,025 | 0,113 | 12,9 | 29,9 | 0,3 |
| S4 | 10 940 | 5,11 | 252 | 1 | 323,28 | 0,997 | 0,331 | 0,023 | 0,164 | 0,204 | 0,061 | 0,125 | 0,003 | 0,002 | 59,6 | 40,1 | 0,9 |
| S3 | 5 934 | 2,77 | 255 | 1 | 1 549,78 | 0,024 | 0,491 | 0,089 | 0,204 | 0,097 | 0,047 | 0,021 | 0,002 | 1,000 | 62,2 | 30,1 | 0,7 |
| S0 | 4 054 | 1,90 | 363 | 1 | 0,00 | 0,503 | 0,307 | 0,077 | 0,136 | 0,164 | 0,088 | 0,162 | 1,000 | 0,297 | 88,0 | 45,0 | 0,3 |
| szum | 5 762 | 2,69 | 234 | 2 | 923,54 | 0,415 | 0,350 | 0,260 | 0,149 | 0,102 | 0,045 | 0,032 | 0,260 | 0,192 | 23,0 | 30,4 | 1,8 |

Te same segmenty co w siatce (suma SHA-256 etykiet): tak.

### Segmentacja v4: sprawdziany 4-11

| Sprawdzian | Co | Wynik | Werdykt |
|---|---|---|---|
| 4 | silhouette v4 / v3 na tej samej próbce bez szumu | 0,113 / 0,226 | obalił |
| 5 | ARI z prostą regułą (jeden zakup w salonie / w e-sklepie / co najmniej dwa) | 0,110 | nie obalił |
| 6 | ziarno UMAP 1: ARI; klastry; szum | 0,955; 10; 3,74% | nie obalił |
| 6 | ziarno UMAP 2: ARI; klastry; szum | 0,946; 10; 1,97% | nie obalił |
| 7 | uczony na losowej połowie, przypisuje wszystkich: ARI; klastry; szum | 0,822; 8; 9,42% | nie obalił |
| 8 | min_samples = 50: ARI; klastry; szum | 0,998; 10; 2,65% | nie obalił |
| 9 | uczony na 2025-09-30, przypisuje członków z 2026-09-30: ARI; klastry; szum | 0,823; 11; 4,64% | nie obalił |
| 10 | model wczytany z artefaktów: ARI; klastry; szum | 1,000; 10; 2,69% | nie obalił |
| 10 | członkowie z tym samym segmentem po wczytaniu, % | 100,00 | nie obalił |
| 11 | najmniejszy klaster (członkowie, % zbioru oceny) | 4 054 (1,90%) | nie obalił |

### Segmentacja v4: liczebności w sprawdzianach stabilności

| Wariant | Liczebności od największego (bez szumu) |
|---|---|
| wybrana (ziarno 0) | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |
| ziarno UMAP 1 | 50 040 / 26 977 / 26 450 / 24 815 / 20 527 / 18 656 / 17 503 / 10 399 / 6 538 / 4 021 |
| ziarno UMAP 2 | 50 546 / 28 254 / 27 635 / 24 492 / 19 689 / 18 427 / 17 114 / 12 969 / 6 523 / 4 054 |
| uczona na połowie | 48 094 / 28 524 / 28 492 / 23 281 / 20 563 / 18 038 / 15 231 / 11 547 |
| min_samples = 50 | 50 586 / 28 187 / 27 750 / 25 398 / 20 790 / 18 440 / 16 182 / 10 931 / 5 934 / 4 054 |
| uczona na 2025-09-30 | 47 135 / 29 375 / 26 115 / 24 641 / 19 428 / 17 738 / 13 531 / 11 388 / 6 880 / 4 086 / 3 667 |
| wczytana z artefaktów | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |

### Artefakty wybranej wersji

| Plik | Rozmiar, MB | SHA-256 (początek) |
|---|---|---|
| `skaler.joblib` | 0,0 | 5dec19c8e6db00f1 |
| `umap_10d.joblib` | 164,7 | f7896993d7f2adfb |
| `hdbscan.joblib` | 38,6 | af332e95985a7239 |
| `indeks_uczacy.joblib` | 0,8 | ca291849b22cbafb |

### Kontrola dodatkowa: model uczony od nowa a zapisany

| Co | Wynik |
|---|---|
| Te same segmenty członków uczących (SHA-256) | tak |
| Plik `skaler.joblib` identyczny co do bajtu | tak |
| Plik `umap_10d.joblib` identyczny co do bajtu | nie |
| Plik `hdbscan.joblib` identyczny co do bajtu | tak |
| Plik `indeks_uczacy.joblib` identyczny co do bajtu | tak |
| Największa różnica współrzędnych UMAP dla 20 000 członków z 2026-08-31 | 0,000000 |
| Ci sami członkowie z 2026-08-31 w tym samym segmencie, % | 100,00 |

Mapa: `docs/img/c1_hdbscan_mapa_2d.html`, 6,3 MB, 213 916 punktów w widoku ogólnym i próbka 30 000 w panelach.
