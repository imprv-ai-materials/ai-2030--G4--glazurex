### Brier i AUC

Brier stałej (odsetek nadużyć z okresu kalibracji) × 1000: kalibracja 1,7528, Q1 2026 1,7660; bez kalibracji: 5,7594 i 6,2369.

| Zbiór | Kalibracja | Brier × 1000 | AUC | Suma p / nadużycia | Brier × 1000: zamowienie | Brier × 1000: zwrot | Brier × 1000: punkty |
|---|---|---|---|---|---|---|---|
| okres kalibracji 2025-07 – 2025-09, poza próbą (OOF) | Platt, wspólna dla typów (jak v3_lgbm_graf) | 1,2960 | 0,9569 | 226,2 / 233 | 1,1511 | 5,3516 | 0,7683 |
| okres kalibracji 2025-07 – 2025-09, poza próbą (OOF) | izotoniczna, wspólna dla typów | 1,2789 | 0,9536 | 233,6 / 233 | 1,1475 | 5,1355 | 0,7677 |
| okres kalibracji 2025-07 – 2025-09, poza próbą (OOF) | Platt, osobno w każdym typie | 1,2260 | 0,9657 | 233,5 / 233 | 1,1439 | 5,0539 | 0,6489 |
| okres kalibracji 2025-07 – 2025-09, poza próbą (OOF) | izotoniczna, osobno w każdym typie | 1,2100 | 0,9633 | 233,6 / 233 | 1,1365 | 4,9780 | 0,6315 |
| Q1 2026 (test) | Platt, wspólna dla typów (jak v3_lgbm_graf) | 1,4696 | 0,9362 | 208,0 / 225 | 1,0232 | 3,6401 | 1,7644 |
| Q1 2026 (test) | izotoniczna, wspólna dla typów | 1,4571 | 0,9316 | 208,3 / 225 | 1,0045 | 3,5573 | 1,7741 |
| Q1 2026 (test) | Platt, osobno w każdym typie | 1,3070 | 0,9630 | 230,8 / 225 | 1,0114 | 3,6328 | 1,3425 |
| Q1 2026 (test) | izotoniczna, osobno w każdym typie | 1,2959 | 0,9571 | 226,9 / 225 | 0,9832 | 3,7994 | 1,3257 |
### Suma p wobec nadużyć w typach

| Zbiór | Kalibracja | Typ | Zdarzenia | Nadużycia | Suma p | Przedział 95% | Suma p / nadużycia |
|---|---|---|---|---|---|---|---|
| kalibracja (OOF) | Platt, wspólna dla typów (jak v3_lgbm_graf) | zamowienie | 72 948 | 115 | 143,25 | 122,2 – 164,3 | 1,246 |
| kalibracja (OOF) | Platt, wspólna dla typów (jak v3_lgbm_graf) | zwrot | 9 187 | 76 | 78,46 | 62,8 – 94,1 | 1,032 |
| kalibracja (OOF) | Platt, wspólna dla typów (jak v3_lgbm_graf) | punkty | 50 561 | 42 | 4,46 | 0,6 – 8,3 | 0,106 |
| kalibracja (OOF) | izotoniczna, wspólna dla typów | zamowienie | 72 948 | 115 | 155,44 | 134,8 – 176,0 | 1,352 |
| kalibracja (OOF) | izotoniczna, wspólna dla typów | zwrot | 9 187 | 76 | 72,65 | 58,9 – 86,4 | 0,956 |
| kalibracja (OOF) | izotoniczna, wspólna dla typów | punkty | 50 561 | 42 | 5,53 | 1,3 – 9,7 | 0,132 |
| kalibracja (OOF) | Platt, osobno w każdym typie | zamowienie | 72 948 | 115 | 118,48 | 99,6 – 137,3 | 1,030 |
| kalibracja (OOF) | Platt, osobno w każdym typie | zwrot | 9 187 | 76 | 75,66 | 61,5 – 89,8 | 0,996 |
| kalibracja (OOF) | Platt, osobno w każdym typie | punkty | 50 561 | 42 | 39,37 | 28,5 – 50,2 | 0,937 |
| kalibracja (OOF) | izotoniczna, osobno w każdym typie | zamowienie | 72 948 | 115 | 115,46 | 98,1 – 132,8 | 1,004 |
| kalibracja (OOF) | izotoniczna, osobno w każdym typie | zwrot | 9 187 | 76 | 76,57 | 63,7 – 89,5 | 1,008 |
| kalibracja (OOF) | izotoniczna, osobno w każdym typie | punkty | 50 561 | 42 | 41,51 | 30,8 – 52,2 | 0,988 |
| Q1 2026 | Platt, wspólna dla typów (jak v3_lgbm_graf) | zamowienie | 71 897 | 95 | 141,59 | 120,3 – 162,9 | 1,490 |
| Q1 2026 | Platt, wspólna dla typów (jak v3_lgbm_graf) | zwrot | 8 425 | 40 | 59,45 | 45,2 – 73,7 | 1,486 |
| Q1 2026 | Platt, wspólna dla typów (jak v3_lgbm_graf) | punkty | 46 859 | 90 | 6,93 | 2,1 – 11,8 | 0,077 |
| Q1 2026 | izotoniczna, wspólna dla typów | zamowienie | 71 897 | 95 | 148,81 | 127,8 – 169,8 | 1,566 |
| Q1 2026 | izotoniczna, wspólna dla typów | zwrot | 8 425 | 40 | 51,98 | 39,2 – 64,7 | 1,299 |
| Q1 2026 | izotoniczna, wspólna dla typów | punkty | 46 859 | 90 | 7,52 | 2,4 – 12,6 | 0,084 |
| Q1 2026 | Platt, osobno w każdym typie | zamowienie | 71 897 | 95 | 118,94 | 99,7 – 138,2 | 1,252 |
| Q1 2026 | Platt, osobno w każdym typie | zwrot | 8 425 | 40 | 54,08 | 41,2 – 66,9 | 1,352 |
| Q1 2026 | Platt, osobno w każdym typie | punkty | 46 859 | 90 | 57,80 | 45,7 – 69,9 | 0,642 |
| Q1 2026 | izotoniczna, osobno w każdym typie | zamowienie | 71 897 | 95 | 106,66 | 89,0 – 124,3 | 1,123 |
| Q1 2026 | izotoniczna, osobno w każdym typie | zwrot | 8 425 | 40 | 53,06 | 41,1 – 65,0 | 1,326 |
| Q1 2026 | izotoniczna, osobno w każdym typie | punkty | 46 859 | 90 | 67,19 | 55,4 – 79,0 | 0,747 |
### Kolejność na Q1 2026 względem surowego wyniku

| Kalibracja | Tau-b Kendalla | Pary zamienione miejscami | Pary zrównane (remis) | Różnych p | Różnych surowych wyników |
|---|---|---|---|---|---|
| Platt, wspólna dla typów (jak v3_lgbm_graf) | 1,0000 | 0,0000% | 0,0000% | 119 676 | 119 676 |
| izotoniczna, wspólna dla typów | 0,7799 | 0,0000% | 39,1740% | 46 | 119 676 |
| Platt, osobno w każdym typie | 0,6335 | 18,3236% | 0,0000% | 119 676 | 119 676 |
| izotoniczna, osobno w każdym typie | 0,7173 | 1,2802% | 43,5447% | 80 | 119 676 |