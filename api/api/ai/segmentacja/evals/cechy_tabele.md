# Tabele raportu docs/c1_cechy.md

Wygenerowane przez `api/api/ai/segmentacja/evals/cechy_sprawdziany.py`. Nie edytuj ręcznie.

### Liczba członków

| t0 | Członkowie w `cechy_segmentacji` | Członkowie z zakupem w oknie (bez kont technicznych) |
|---|---|---|
| 2026-08-31 | 217 641 | 217 641 |
| 2026-09-30 | 213 916 | 213 916 |

### Rozkłady cech, t0 = 2026-09-30

| Cecha | Min. | p25 | Mediana | Średnia | p75 | p99 | Maks. | % równych 0 | % równych 1 |
|---|---|---|---|---|---|---|---|---|---|
| `log_r_dni` | 0,000 | 4,025 | 5,088 | 4,806 | 5,930 | 6,574 | 6,593 | 1,2 | 0,0 |
| `log_f_transakcje` | 0,693 | 1,099 | 1,386 | 1,433 | 1,792 | 3,178 | 4,934 | 0,0 | 0,0 |
| `log_m_netto_pln` | 0,000 | 6,603 | 7,328 | 7,146 | 7,997 | 9,494 | 12,601 | 1,9 | 0,0 |
| `udzial_esklepu` | 0,000 | 0,000 | 0,113 | 0,318 | 0,616 | 1,000 | 1,000 | 39,0 | 19,0 |
| `udzial_plytki_standard` | 0,000 | 0,000 | 0,243 | 0,299 | 0,508 | 1,000 | 1,000 | 26,8 | 1,4 |
| `udzial_plytki_premium` | 0,000 | 0,000 | 0,000 | 0,081 | 0,046 | 0,862 | 1,000 | 66,9 | 0,3 |
| `udzial_ceramika_sanitarna` | 0,000 | 0,000 | 0,048 | 0,133 | 0,202 | 0,825 | 1,000 | 38,0 | 0,5 |
| `udzial_armatura` | 0,000 | 0,000 | 0,071 | 0,166 | 0,250 | 1,000 | 1,000 | 33,2 | 1,2 |
| `udzial_chemia_kleje` | 0,000 | 0,000 | 0,000 | 0,112 | 0,155 | 0,780 | 1,000 | 58,2 | 0,4 |
| `udzial_akcesoria` | 0,000 | 0,000 | 0,000 | 0,143 | 0,197 | 1,000 | 1,000 | 51,0 | 1,9 |
| `stopa_zwrotow` | 0,000 | 0,000 | 0,000 | 0,074 | 0,000 | 1,000 | 1,000 | 75,6 | 1,9 |
| `udzial_transakcji_z_promocja` | 0,000 | 0,000 | 0,059 | 0,302 | 0,500 | 1,000 | 1,000 | 48,1 | 11,8 |
| `r_dni` | 0,0 | 55,0 | 161,0 | 231,3 | 375,0 | 715,0 | 729,0 | 1,2 | – |
| `f_transakcje` | 1,00 | 2,00 | 3,00 | 4,43 | 5,00 | 23,00 | 138,00 | 0,0 | 22,4 |
| `m_netto_pln` | 0,00 | 736,17 | 1 520,76 | 2 383,93 | 2 969,76 | 13 278,71 | 296 974,83 | 1,9 | – |

| Cecha opisowa | Tak, 2026-08-31 | % tak, 2026-08-31 | Tak, 2026-09-30 | % tak, 2026-09-30 |
|---|---|---|---|---|
| `pozyskany_online` | 88 699 | 40,75 | 88 170 | 41,22 |
| `karta_wykonawcy` | 19 901 | 9,14 | 20 113 | 9,40 |

Udział mebli (1 minus suma sześciu udziałów), 2026-09-30: średnia 0,065, mediana 0,000.

### Średnie cech: 2026-08-31 wobec 2026-09-30

| Cecha | Średnia 2026-08-31 | Średnia 2026-09-30 | Mediana 2026-08-31 | Mediana 2026-09-30 |
|---|---|---|---|---|
| `log_r_dni` | 4,894 | 4,806 | 5,130 | 5,088 |
| `log_f_transakcje` | 1,413 | 1,433 | 1,386 | 1,386 |
| `log_m_netto_pln` | 7,110 | 7,146 | 7,297 | 7,328 |
| `udzial_esklepu` | 0,312 | 0,318 | 0,104 | 0,113 |
| `udzial_plytki_standard` | 0,298 | 0,299 | 0,239 | 0,243 |
| `udzial_plytki_premium` | 0,081 | 0,081 | 0,000 | 0,000 |
| `udzial_ceramika_sanitarna` | 0,132 | 0,133 | 0,046 | 0,048 |
| `udzial_armatura` | 0,166 | 0,166 | 0,069 | 0,071 |
| `udzial_chemia_kleje` | 0,113 | 0,112 | 0,000 | 0,000 |
| `udzial_akcesoria` | 0,144 | 0,143 | 0,000 | 0,000 |
| `stopa_zwrotow` | 0,074 | 0,074 | 0,000 | 0,000 |
| `udzial_transakcji_z_promocja` | 0,298 | 0,302 | 0,045 | 0,059 |

### Macierz korelacji Pearsona, t0 = 2026-09-30

| Cecha | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log R (`log_r_dni`) | 1,00 | −0,43 | −0,15 | −0,04 | 0,10 | 0,04 | 0,08 | −0,01 | −0,19 | −0,06 | 0,02 | −0,05 |
| log F (`log_f_transakcje`) | −0,43 | 1,00 | 0,38 | 0,03 | −0,16 | −0,11 | −0,18 | −0,02 | 0,48 | 0,10 | −0,03 | 0,02 |
| log M (`log_m_netto_pln`) | −0,15 | 0,38 | 1,00 | −0,46 | 0,10 | 0,18 | 0,01 | −0,11 | 0,09 | −0,21 | −0,63 | −0,20 |
| e-sklep (`udzial_esklepu`) | −0,04 | 0,03 | −0,46 | 1,00 | −0,29 | −0,10 | −0,08 | 0,14 | −0,06 | 0,40 | 0,26 | 0,36 |
| pł. std (`udzial_plytki_standard`) | 0,10 | −0,16 | 0,10 | −0,29 | 1,00 | −0,20 | −0,14 | −0,36 | −0,10 | −0,39 | −0,10 | −0,17 |
| pł. prem (`udzial_plytki_premium`) | 0,04 | −0,11 | 0,18 | −0,10 | −0,20 | 1,00 | −0,05 | −0,15 | −0,17 | −0,19 | −0,04 | −0,13 |
| ceram. (`udzial_ceramika_sanitarna`) | 0,08 | −0,18 | 0,01 | −0,08 | −0,14 | −0,05 | 1,00 | −0,17 | −0,20 | −0,21 | −0,03 | −0,07 |
| armat. (`udzial_armatura`) | −0,01 | −0,02 | −0,11 | 0,14 | −0,36 | −0,15 | −0,17 | 1,00 | −0,18 | −0,07 | 0,04 | 0,07 |
| chemia (`udzial_chemia_kleje`) | −0,19 | 0,48 | 0,09 | −0,06 | −0,10 | −0,17 | −0,20 | −0,18 | 1,00 | −0,14 | −0,03 | −0,10 |
| akces. (`udzial_akcesoria`) | −0,06 | 0,10 | −0,21 | 0,40 | −0,39 | −0,19 | −0,21 | −0,07 | −0,14 | 1,00 | 0,16 | 0,37 |
| zwroty (`stopa_zwrotow`) | 0,02 | −0,03 | −0,63 | 0,26 | −0,10 | −0,04 | −0,03 | 0,04 | −0,03 | 0,16 | 1,00 | 0,17 |
| promo (`udzial_transakcji_z_promocja`) | −0,05 | 0,02 | −0,20 | 0,36 | −0,17 | −0,13 | −0,07 | 0,07 | −0,10 | 0,37 | 0,17 | 1,00 |

### Macierz korelacji Pearsona, t0 = 2026-08-31

| Cecha | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log R (`log_r_dni`) | 1,00 | −0,47 | −0,18 | −0,06 | 0,10 | 0,04 | 0,08 | −0,01 | −0,18 | −0,06 | 0,01 | −0,07 |
| log F (`log_f_transakcje`) | −0,47 | 1,00 | 0,39 | 0,04 | −0,15 | −0,10 | −0,17 | −0,02 | 0,45 | 0,10 | −0,02 | 0,03 |
| log M (`log_m_netto_pln`) | −0,18 | 0,39 | 1,00 | −0,44 | 0,09 | 0,18 | 0,02 | −0,10 | 0,08 | −0,21 | −0,63 | −0,18 |
| e-sklep (`udzial_esklepu`) | −0,06 | 0,04 | −0,44 | 1,00 | −0,28 | −0,10 | −0,08 | 0,13 | −0,06 | 0,39 | 0,26 | 0,35 |
| pł. std (`udzial_plytki_standard`) | 0,10 | −0,15 | 0,09 | −0,28 | 1,00 | −0,20 | −0,14 | −0,36 | −0,10 | −0,39 | −0,09 | −0,16 |
| pł. prem (`udzial_plytki_premium`) | 0,04 | −0,10 | 0,18 | −0,10 | −0,20 | 1,00 | −0,05 | −0,15 | −0,17 | −0,19 | −0,04 | −0,12 |
| ceram. (`udzial_ceramika_sanitarna`) | 0,08 | −0,17 | 0,02 | −0,08 | −0,14 | −0,05 | 1,00 | −0,17 | −0,20 | −0,21 | −0,03 | −0,07 |
| armat. (`udzial_armatura`) | −0,01 | −0,02 | −0,10 | 0,13 | −0,36 | −0,15 | −0,17 | 1,00 | −0,18 | −0,08 | 0,03 | 0,07 |
| chemia (`udzial_chemia_kleje`) | −0,18 | 0,45 | 0,08 | −0,06 | −0,10 | −0,17 | −0,20 | −0,18 | 1,00 | −0,14 | −0,03 | −0,10 |
| akces. (`udzial_akcesoria`) | −0,06 | 0,10 | −0,21 | 0,39 | −0,39 | −0,19 | −0,21 | −0,08 | −0,14 | 1,00 | 0,16 | 0,36 |
| zwroty (`stopa_zwrotow`) | 0,01 | −0,02 | −0,63 | 0,26 | −0,09 | −0,04 | −0,03 | 0,03 | −0,03 | 0,16 | 1,00 | 0,17 |
| promo (`udzial_transakcji_z_promocja`) | −0,07 | 0,03 | −0,18 | 0,35 | −0,16 | −0,12 | −0,07 | 0,07 | −0,10 | 0,36 | 0,17 | 1,00 |

### Pary cech z największym |r|, t0 = 2026-09-30

| Para | Pearson 2026-09-30 | Spearman 2026-09-30 | Pearson 2026-08-31 |
|---|---|---|---|
| log M – zwroty | −0,627 | −0,243 | −0,626 |
| log F – chemia | 0,476 | 0,409 | 0,455 |
| log M – e-sklep | −0,460 | −0,455 | −0,440 |
| log R – log F | −0,425 | −0,449 | −0,470 |
| e-sklep – akces. | 0,397 | 0,386 | 0,386 |
| pł. std – akces. | −0,392 | −0,406 | −0,389 |
| log F – log M | 0,379 | 0,361 | 0,385 |
| akces. – promo | 0,373 | 0,336 | 0,356 |
| pł. std – armat. | −0,365 | −0,310 | −0,363 |
| e-sklep – promo | 0,364 | 0,311 | 0,355 |
| e-sklep – pł. std | −0,290 | −0,388 | −0,281 |
| e-sklep – zwroty | 0,259 | 0,337 | 0,257 |

### R² cech zachowania na log R, log F i log M

| Cecha | R², 2026-08-31 | R², 2026-09-30 |
|---|---|---|
| `udzial_esklepu` | 0,248 | 0,259 |
| `udzial_plytki_standard` | 0,052 | 0,054 |
| `udzial_plytki_premium` | 0,067 | 0,067 |
| `udzial_ceramika_sanitarna` | 0,039 | 0,040 |
| `udzial_armatura` | 0,011 | 0,012 |
| `udzial_chemia_kleje` | 0,219 | 0,236 |
| `udzial_akcesoria` | 0,080 | 0,083 |
| `stopa_zwrotow` | 0,449 | 0,445 |
| `udzial_transakcji_z_promocja` | 0,049 | 0,053 |

### Pearson a Spearman: pary z największą różnicą

| Para | Pearson 2026-09-30 | Spearman 2026-09-30 | Różnica |
|---|---|---|---|
| log M – zwroty | −0,627 | −0,243 | 0,383 |
| log F – zwroty | −0,026 | 0,281 | 0,307 |
| log F – akces. | 0,098 | 0,384 | 0,287 |
| log F – e-sklep | 0,025 | 0,288 | 0,263 |
| log F – promo | 0,020 | 0,221 | 0,201 |
| log F – armat. | −0,019 | 0,180 | 0,199 |
| pł. std – pł. prem | −0,200 | −0,010 | 0,190 |
| log M – ceram. | 0,015 | 0,195 | 0,180 |

| t0 | Największa różnica \|Pearson − Spearman\| | Para | Najwyższe \|r\| Spearmana poza przekątną | Para |
|---|---|---|---|---|
| 2026-08-31 | 0,395 | log M – zwroty | 0,490 | log R – log F |
| 2026-09-30 | 0,383 | log M – zwroty | 0,455 | log M – e-sklep |

### Sprawdzian 9: Pearson a Spearman bez członków z jednym zakupem i bez tych, którzy oddali wszystko

| t0 | Członkowie z F ≥ 2 i stopą zwrotów < 1 | % członków | Największa różnica | Para | Pearson | Spearman | Pary z różnicą > 0,2 | Pary z różnicą > 0,1 |
|---|---|---|---|---|---|---|---|---|
| 2026-08-31 | 162 830 | 74,82 | 0,262 | log F – akces. | 0,014 | 0,276 | 4 | 15 |
| 2026-09-30 | 165 534 | 77,38 | 0,264 | log F – akces. | 0,019 | 0,283 | 4 | 15 |

### Stabilność macierzy korelacji w czasie

| Porównanie | Największa różnica \|Δr\| | Para | r wcześniej | r 2026-09-30 | Próg obalenia |
|---|---|---|---|---|---|
| 2026-08-31 wobec 2026-09-30 | 0,045 | log R – log F | −0,470 | −0,425 | 0,05 |
| 2025-09-30 wobec 2026-09-30 | 0,099 | log R – log F | −0,524 | −0,425 | 0,10 |

Członkowie w migawce 2025-09-30 (liczonej tylko w pamięci): 213 887.

### R w dniach a log R: korelacja z log F i log M w trzech migawkach

| t0 | r(R, log F) | r(log R, log F) | r(R, log M) | r(log R, log M) | % członków z R < 30 dni |
|---|---|---|---|---|---|
| 2025-09-30 | −0,527 | −0,524 | −0,235 | −0,216 | 15,25 |
| 2026-08-31 | −0,470 | −0,470 | −0,213 | −0,181 | 13,99 |
| 2026-09-30 | −0,438 | −0,425 | −0,182 | −0,152 | 16,15 |

### Cechy opisowe a cechy zachowania: korelacja

| Cecha opisowa | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pozyskany_online`, 2026-08-31 | −0,03 | 0,00 | −0,18 | 0,36 | −0,24 | −0,07 | −0,05 | 0,13 | −0,12 | 0,32 | 0,15 | 0,36 |
| `pozyskany_online`, 2026-09-30 | −0,02 | −0,01 | −0,20 | 0,37 | −0,25 | −0,08 | −0,05 | 0,14 | −0,12 | 0,34 | 0,15 | 0,37 |
| `karta_wykonawcy`, 2026-08-31 | −0,23 | 0,55 | 0,18 | −0,16 | 0,06 | −0,10 | −0,13 | −0,11 | 0,50 | −0,12 | −0,09 | −0,21 |
| `karta_wykonawcy`, 2026-09-30 | −0,22 | 0,55 | 0,18 | −0,16 | 0,06 | −0,10 | −0,13 | −0,12 | 0,51 | −0,12 | −0,09 | −0,22 |

### Średnie cech według cech opisowych, t0 = 2026-09-30

| Grupa | Członkowie | R mediana | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z ponad połową wartości w e-sklepie |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pozyskany_online` = tak | 88 170 | 147 | 3 | 1 056,82 | 0,490 | 0,214 | 0,064 | 0,121 | 0,202 | 0,084 | 0,241 | 0,108 | 0,462 | 47,9 |
| `pozyskany_online` = nie | 125 746 | 175 | 2 | 1 997,22 | 0,196 | 0,359 | 0,093 | 0,141 | 0,140 | 0,132 | 0,075 | 0,050 | 0,190 | 14,9 |
| `karta_wykonawcy` = tak | 20 113 | 44 | 15 | 3 298,09 | 0,123 | 0,350 | 0,025 | 0,057 | 0,085 | 0,423 | 0,053 | 0,021 | 0,056 | 2,5 |
| `karta_wykonawcy` = nie | 193 803 | 175 | 2 | 1 400,83 | 0,338 | 0,294 | 0,087 | 0,140 | 0,174 | 0,080 | 0,153 | 0,079 | 0,328 | 31,2 |

### Ograniczenia cech

| Co | 2026-08-31 | 2026-09-30 |
|---|---|---|
| Członkowie z jednym zakupem w oknie (udziały e-sklepu i promocji mogą być tylko 0 albo 1) | 54 320 (24,96%) | 47 898 (22,39%) |
| Członkowie z udziałem e-sklepu równym 0 albo 1, % | 59,10 | 58,00 |
| Członkowie z udziałem transakcji z promocją równym 0 albo 1, % | 61,45 | 59,93 |
| Członkowie z ostatnim zakupem mniej niż 20 dni przed t0 (stopa zwrotów może jeszcze wzrosnąć) | 21 789 (10,01%) | 24 925 (11,65%) |
| Transakcje w oknie (bez kont technicznych) | 945 168 | 946 642 |
| W tym z kodem promocji | 246 551 | 248 544 |
| W tym z kodem z maila Mailo (MAIL-…) | 31 032 | 33 150 |
| Z rabatem, ale bez kodu promocji (nie liczą się do cechy) | 356 547 | 357 283 |
| Różne kody promocji | 179 | 191 |

### Sprawdziany 1-3: poprawność

| t0 | Sprawdzian | Co | Wartość |
|---|---|---|---|
| 2026-08-31 | 1 | członkowie: tabela / pandas / wspólni | 217 641 / 217 641 / 217 641 |
| 2026-08-31 | 1 | różnice ponad tolerancję, wszystkie kolumny razem | 0 |
| 2026-08-31 | 1 | największa różnica udziału albo stopy | 5,6e-16 |
| 2026-08-31 | 1 | największa różnica logarytmu | 1,8e-15 |
| 2026-08-31 | 1 | największa różnica kwoty, zł | 0,00 |
| 2026-08-31 | 1 | suma sprzedaży netto: tabela / pandas, zł | 535 170 343,39 / 535 170 343,39 |
| 2026-08-31 | 2 | członkowie: `rfm.sql` bez kont technicznych / tabela / wspólni | 217 641 / 217 641 / 217 641 |
| 2026-08-31 | 2 | konta techniczne z zakupem w oknie (są w `rfm`, nie ma ich w tabeli) | 85 |
| 2026-08-31 | 2 | członkowie z innym R / F / M | 0 / 0 / 0 |
| 2026-08-31 | 2 | największa różnica log od ln(1 + x) | 1,8e-15 |
| 2026-08-31 | 3 | udziały i stopa poza [0, 1] | 0 |
| 2026-08-31 | 3 | największa suma sześciu udziałów kategorii | 1,000000 |
| 2026-08-31 | 3 | konta techniczne w tabeli / braki danych | 0 / 0 |
| 2026-09-30 | 1 | członkowie: tabela / pandas / wspólni | 213 916 / 213 916 / 213 916 |
| 2026-09-30 | 1 | różnice ponad tolerancję, wszystkie kolumny razem | 0 |
| 2026-09-30 | 1 | największa różnica udziału albo stopy | 5,6e-16 |
| 2026-09-30 | 1 | największa różnica logarytmu | 1,8e-15 |
| 2026-09-30 | 1 | największa różnica kwoty, zł | 0,00 |
| 2026-09-30 | 1 | suma sprzedaży netto: tabela / pandas, zł | 536 175 933,89 / 536 175 933,89 |
| 2026-09-30 | 2 | członkowie: `rfm.sql` bez kont technicznych / tabela / wspólni | 213 916 / 213 916 / 213 916 |
| 2026-09-30 | 2 | konta techniczne z zakupem w oknie (są w `rfm`, nie ma ich w tabeli) | 84 |
| 2026-09-30 | 2 | członkowie z innym R / F / M | 0 / 0 / 0 |
| 2026-09-30 | 2 | największa różnica log od ln(1 + x) | 1,8e-15 |
| 2026-09-30 | 3 | udziały i stopa poza [0, 1] | 0 |
| 2026-09-30 | 3 | największa suma sześciu udziałów kategorii | 1,000000 |
| 2026-09-30 | 3 | konta techniczne w tabeli / braki danych | 0 / 0 |

### Linia bazowa korelacji: losowo przemieszane cechy

| t0 | Najwyższe \|r\| poza przekątną, 20 permutacji | Najwyższe \|r\| poza przekątną w danych |
|---|---|---|
| 2026-08-31 | 0,0068 | 0,626 |
| 2026-09-30 | 0,0076 | 0,627 |
