### Parametry

| Typ | L (zł) | K (zł) | Próg blokady K / (L + K) | Próg kolejki koszt / (L × 0,92) |
|---|---|---|---|---|
| zamowienie | 2 859,19 | 521,67 | 0,1543 | 0,0073 |
| zwrot | 849,24 | 521,67 | 0,3805 | 0,0245 |
| punkty | 199,96 | 521,67 | 0,7229 | 0,1042 |
### Warianty na Q1 2026

| Kalibracja | Kolejka | Blokady (nadużycia / uczciwe) | W tym piątek 18-24 (nadużycia / uczciwe) | Kolejka (dziennie) | Nadużycia w kolejce | Złapane w kolejce (× 0,92) | Zatrzymane nadużycia | Recall ważony wartością | Koszt całkowity (zł) | Koszt przy stałym zespole (zł) | Etaty na średnią kolejkę |
|---|---|---|---|---|---|---|---|---|---|---|---|
| izotoniczna_w_typach | kolejka po p × L z warunkiem kosztu (polecenie) | 162 (71 / 91) | 12 (2 / 10) | 1 408 (15,6) | 56 | 51,52 | 122,52 | 86,7% | 117 591,49 | 258 593,37 | 0,63 |
| izotoniczna_w_typach | kolejka po samym p, bez warunku kosztu | 162 (71 / 91) | 12 (2 / 10) | 8 550 (95,0) | 117 | 107,64 | 178,64 | 92,3% | 236 245,40 | 240 300,87 | 3,80 |
| izotoniczna_w_typach | kolejka po samym p z warunkiem kosztu | 162 (71 / 91) | 12 (2 / 10) | 1 408 (15,6) | 56 | 51,52 | 122,52 | 86,7% | 117 591,49 | 258 593,37 | 0,63 |
| izotoniczna_w_typach | kolejka po p × L, bez warunku kosztu | 162 (71 / 91) | 12 (2 / 10) | 8 550 (95,0) | 90 | 82,80 | 153,80 | 92,3% | 236 333,33 | 240 388,80 | 3,80 |
| platt_wspolna | kolejka po p × L z warunkiem kosztu (polecenie) | 170 (52 / 118) | 15 (2 / 13) | 2 392 (26,6) | 59 | 54,28 | 106,28 | 87,0% | 149 442,97 | 271 576,85 | 1,06 |
| platt_wspolna | kolejka po samym p, bez warunku kosztu | 170 (52 / 118) | 15 (2 / 13) | 8 550 (95,0) | 109 | 100,28 | 152,28 | 92,5% | 249 786,98 | 253 842,45 | 3,80 |
| platt_wspolna | kolejka po samym p z warunkiem kosztu | 170 (52 / 118) | 15 (2 / 13) | 2 392 (26,6) | 59 | 54,28 | 106,28 | 87,0% | 149 442,97 | 271 576,85 | 1,06 |
| platt_wspolna | kolejka po p × L, bez warunku kosztu | 170 (52 / 118) | 15 (2 / 13) | 8 550 (95,0) | 88 | 80,96 | 132,96 | 90,7% | 255 515,52 | 259 570,99 | 3,80 |
| platt_w_typach | kolejka po p × L z warunkiem kosztu (polecenie) | 165 (71 / 94) | 13 (2 / 11) | 1 781 (19,8) | 60 | 55,20 | 126,20 | 87,2% | 124 689,77 | 258 539,45 | 0,79 |
| platt_w_typach | kolejka po samym p, bez warunku kosztu | 165 (71 / 94) | 13 (2 / 11) | 8 550 (95,0) | 120 | 110,40 | 181,40 | 94,1% | 232 102,05 | 236 157,52 | 3,80 |
| platt_w_typach | kolejka po samym p z warunkiem kosztu | 165 (71 / 94) | 13 (2 / 11) | 1 781 (19,8) | 60 | 55,20 | 126,20 | 87,2% | 124 689,77 | 258 539,45 | 0,79 |
| platt_w_typach | kolejka po p × L, bez warunku kosztu | 165 (71 / 94) | 13 (2 / 11) | 8 550 (95,0) | 97 | 89,24 | 160,24 | 92,4% | 237 605,58 | 241 661,05 | 3,80 |
| RULES-22 (Nadużycia v0, decyzje z danych) | przejrzane przez analityków | 564 (14 / 550) | 251 (1 / 250) | 8 474 (94,2) | 27 | 24,84 | 38,84 | 28,3% | 681 530,62 | 687 043,37 | 3,77 |
### Decyzja (kalibracja wybrana) w typach zdarzeń

| Typ | Nadużycia w Q1 2026 | Blokady | w tym nadużycia | w tym uczciwe | Wartość zablokowanych nadużyć (zł) | Kolejka | Nadużycia w kolejce |
|---|---|---|---|---|---|---|---|
| zamowienie | 95 | 124 | 41 | 83 | 199 096,98 | 1 268 | 27 |
| zwrot | 40 | 19 | 12 | 7 | 17 345,50 | 80 | 7 |
| punkty | 90 | 19 | 18 | 1 | 1 953,00 | 60 | 22 |
### Top 100 dziennie po samym p (miara porownanie.py) w typach zdarzeń

| Kalibracja | Typ | Wybrane | Złapane / nadużycia | Złapana wartość (zł) |
|---|---|---|---|---|
| izotoniczna_w_typach | zamowienie | 3 098 | 73,33 / 95 | 257 277,25 |
| izotoniczna_w_typach | zwrot | 3 731 | 34,52 / 40 | 32 858,68 |
| izotoniczna_w_typach | punkty | 2 171 | 81,62 / 90 | 16 048,25 |
| platt_wspolna | zamowienie | 4 720 | 80,00 / 95 | 264 304,83 |
| platt_wspolna | zwrot | 4 167 | 36,00 / 40 | 33 322,77 |
| platt_wspolna | punkty | 113 | 45,00 / 90 | 8 729,50 |
| platt_w_typach | zamowienie | 4 370 | 80,00 / 95 | 264 304,83 |
| platt_w_typach | zwrot | 3 206 | 35,00 / 40 | 33 029,27 |
| platt_w_typach | punkty | 1 424 | 77,00 / 90 | 14 971,00 |