# Tabele do docs/c4_liczenie.md (generuje c4_liczenie.py)

## Ustawienia detektora

| Ustawienie | NMS IoU | Próg pewności palety | Próg pewności kartonu | Źródło |
|---|---|---|---|---|
| domyslne | 0,50 | 0,25 | 0,25 | Ultralytics 8.4, predict |
| progi_zalozen | 0,80 | 0,40 | 0,45 | doki_bc/zalozenia.yaml, progi_detektora.v2c_grupowy (podal: wyliczone z danych 2026-12-10 (c4_progi.py), nie przez właściciela; zatwierdzil: None) |

## Klipy

| Wielkość | Wartość |
|---|---|
| klipy z prawdą | 40 |
| klatki razem | 39 133 |
| palety razem (prawda) | 557 |
| kartony razem (prawda) | 701 |
| klipy z 0 kartonów (poza MAPE kartonów) | 2 |
| PZ / WZ | 22 / 18 |
| oświetlenie | dzien 17, noc 13, pod_slonce 5, mokra_posadzka 5 |

## Błędy liczników: domyslne

| Klasa | Licznik | MAE (szt.) | MAPE | Mediana błędu względnego | Średni błąd ze znakiem (szt.) | Klipy (w MAPE) |
|---|---|---|---|---|---|---|
| paleta | suma ze wszystkich klatek | 694,27 | 5 059,0% | 5 053,3% | 694,27 | 40 (40) |
| paleta | maksimum na jednej klatce | 10,95 | 70,3% | 77,8% | -10,95 | 40 (40) |
| paleta | średnia na klatkę | 13,24 | 93,7% | 94,6% | -13,24 | 40 (40) |
| paleta | suma / k (L3) | 2,19 | 16,9% | 14,5% | -0,18 | 40 (40) |
| paleta | dokument WMS | 0,25 | 5,0% | 0,0% | 0,00 | 40 (40) |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | 0,0% | 0,03 | 40 (40) |
| paleta | stała bez nagrania (mediana 39 klipów) | 7,38 | 73,8% | 47,8% | -1,43 | 40 (40) |
| karton | suma ze wszystkich klatek | 1 128,22 | 7 376,7% | 5 409,5% | 1 128,22 | 40 (38) |
| karton | maksimum na jednej klatce | 6,95 | 42,8% | 34,8% | -5,40 | 40 (38) |
| karton | średnia na klatkę | 16,26 | 90,9% | 92,3% | -16,26 | 40 (38) |
| karton | suma / k (L3) | 5,06 | 44,6% | 12,2% | 3,28 | 40 (38) |
| karton | dokument WMS | 0,00 | 0,0% | 0,0% | 0,00 | 40 (38) |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | 0,0% | -0,05 | 40 (38) |
| karton | stała bez nagrania (mediana 39 klipów) | 8,28 | 71,8% | 38,8% | -2,52 | 40 (38) |

## Skala sumy (klatki na jeden obiekt): domyslne

| Klasa | Suma / prawda: mediana | 10. i 90. percentyl | min - max | PZ / WZ (mediana) | Wg oświetlenia (mediana) | k w L3 (min - max) | Spearman suma ~ prawda |
|---|---|---|---|---|---|---|---|
| paleta | 51,5 | 40,0 - 62,6 | 35,5 - 85,8 | 57,2 / 41,8 | dzien 49,8, mokra_posadzka 41,8, noc 56,8, pod_slonce 55,9 | 51,3 - 51,7 | 0,93 |
| karton | 55,1 | 47,5 - 108,4 | 44,6 - 302,0 | 57,2 / 52,3 | dzien 51,9, mokra_posadzka 54,2, noc 98,2, pod_slonce 50,3 | 54,9 - 55,3 | 0,78 |

## Sprawdziany L1-L3: domyslne

| Sprawdzian | Klasa | Licznik | Porównanie | Różnica (95%) | Próg obalenia | Werdykt |
|---|---|---|---|---|---|---|
| L1 | paleta | suma ze wszystkich klatek | MAE licznika − MAE stałej | 686,90 (od 561,19 do 816,58) | różnica ≥ 0 | obalił |
| L1 | paleta | maksimum na jednej klatce | MAE licznika − MAE stałej | 3,57 (od 1,65 do 5,48) | różnica ≥ 0 | obalił |
| L1 | paleta | średnia na klatkę | MAE licznika − MAE stałej | 5,86 (od 3,90 do 7,74) | różnica ≥ 0 | obalił |
| L2 | paleta | suma ze wszystkich klatek | MAE licznika − MAE dokumentu WMS | 694,02 (od 567,93 do 824,61) | różnica > 0 | obalił |
| L2 | paleta | maksimum na jednej klatce | MAE licznika − MAE dokumentu WMS | 10,70 (od 8,30 do 13,28) | różnica > 0 | obalił |
| L2 | paleta | średnia na klatkę | MAE licznika − MAE dokumentu WMS | 12,99 (od 10,55 do 15,60) | różnica > 0 | obalił |
| L3 | paleta | suma / k (L3) | MAE sumy / k − MAE dokumentu WMS | 1,94 (od 1,31 do 2,63) | różnica > 0 | obalił |
| L1 | karton | suma ze wszystkich klatek | MAE licznika − MAE stałej | 1 119,95 (od 924,37 do 1 318,98) | różnica ≥ 0 | obalił |
| L1 | karton | maksimum na jednej klatce | MAE licznika − MAE stałej | -1,33 (od -2,85 do 0,08) | różnica ≥ 0 | nie obalił |
| L1 | karton | średnia na klatkę | MAE licznika − MAE stałej | 7,99 (od 5,26 do 10,57) | różnica ≥ 0 | obalił |
| L2 | karton | suma ze wszystkich klatek | MAE licznika − MAE dokumentu WMS | 1 128,22 (od 932,14 do 1 328,23) | różnica > 0 | obalił |
| L2 | karton | maksimum na jednej klatce | MAE licznika − MAE dokumentu WMS | 6,95 (od 5,02 do 9,13) | różnica > 0 | obalił |
| L2 | karton | średnia na klatkę | MAE licznika − MAE dokumentu WMS | 16,26 (od 13,33 do 19,41) | różnica > 0 | obalił |
| L3 | karton | suma / k (L3) | MAE sumy / k − MAE dokumentu WMS | 5,06 (od 3,21 do 6,95) | różnica > 0 | obalił |

## Błędy liczników: progi_zalozen

| Klasa | Licznik | MAE (szt.) | MAPE | Mediana błędu względnego | Średni błąd ze znakiem (szt.) | Klipy (w MAPE) |
|---|---|---|---|---|---|---|
| paleta | suma ze wszystkich klatek | 687,05 | 4 992,9% | 5 006,2% | 687,05 | 40 (40) |
| paleta | maksimum na jednej klatce | 10,85 | 67,4% | 77,4% | -10,85 | 40 (40) |
| paleta | średnia na klatkę | 13,25 | 93,8% | 94,5% | -13,25 | 40 (40) |
| paleta | suma / k (L3) | 2,41 | 18,1% | 17,5% | -0,18 | 40 (40) |
| paleta | dokument WMS | 0,25 | 5,0% | 0,0% | 0,00 | 40 (40) |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | 0,0% | 0,03 | 40 (40) |
| paleta | stała bez nagrania (mediana 39 klipów) | 7,38 | 73,8% | 47,8% | -1,43 | 40 (40) |
| karton | suma ze wszystkich klatek | 988,55 | 6 019,1% | 5 501,9% | 988,55 | 40 (38) |
| karton | maksimum na jednej klatce | 6,30 | 37,1% | 34,8% | -4,40 | 40 (38) |
| karton | średnia na klatkę | 16,43 | 92,7% | 93,7% | -16,43 | 40 (38) |
| karton | suma / k (L3) | 2,39 | 19,0% | 9,7% | 0,43 | 40 (38) |
| karton | dokument WMS | 0,00 | 0,0% | 0,0% | 0,00 | 40 (38) |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | 0,0% | -0,05 | 40 (38) |
| karton | stała bez nagrania (mediana 39 klipów) | 8,28 | 71,8% | 38,8% | -2,52 | 40 (38) |

## Skala sumy (klatki na jeden obiekt): progi_zalozen

| Klasa | Suma / prawda: mediana | 10. i 90. percentyl | min - max | PZ / WZ (mediana) | Wg oświetlenia (mediana) | k w L3 (min - max) | Spearman suma ~ prawda |
|---|---|---|---|---|---|---|---|
| paleta | 51,1 | 39,2 - 62,5 | 35,8 - 81,8 | 57,4 / 40,8 | dzien 50,4, mokra_posadzka 40,6, noc 52,7, pod_slonce 55,5 | 50,6 - 51,5 | 0,93 |
| karton | 56,0 | 48,5 - 75,7 | 44,6 - 137,0 | 56,8 / 51,9 | dzien 52,9, mokra_posadzka 55,0, noc 70,7, pod_slonce 51,0 | 55,7 - 56,3 | 0,92 |

## Sprawdziany L1-L3: progi_zalozen

| Sprawdzian | Klasa | Licznik | Porównanie | Różnica (95%) | Próg obalenia | Werdykt |
|---|---|---|---|---|---|---|
| L1 | paleta | suma ze wszystkich klatek | MAE licznika − MAE stałej | 679,67 (od 555,69 do 810,98) | różnica ≥ 0 | obalił |
| L1 | paleta | maksimum na jednej klatce | MAE licznika − MAE stałej | 3,47 (od 1,48 do 5,42) | różnica ≥ 0 | obalił |
| L1 | paleta | średnia na klatkę | MAE licznika − MAE stałej | 5,87 (od 3,91 do 7,75) | różnica ≥ 0 | obalił |
| L2 | paleta | suma ze wszystkich klatek | MAE licznika − MAE dokumentu WMS | 686,80 (od 561,85 do 818,94) | różnica > 0 | obalił |
| L2 | paleta | maksimum na jednej klatce | MAE licznika − MAE dokumentu WMS | 10,60 (od 8,08 do 13,28) | różnica > 0 | obalił |
| L2 | paleta | średnia na klatkę | MAE licznika − MAE dokumentu WMS | 13,00 (od 10,56 do 15,61) | różnica > 0 | obalił |
| L3 | paleta | suma / k (L3) | MAE sumy / k − MAE dokumentu WMS | 2,16 (od 1,48 do 2,89) | różnica > 0 | obalił |
| L1 | karton | suma ze wszystkich klatek | MAE licznika − MAE stałej | 980,27 (od 819,62 do 1 149,98) | różnica ≥ 0 | obalił |
| L1 | karton | maksimum na jednej klatce | MAE licznika − MAE stałej | -1,98 (od -3,45 do -0,60) | różnica ≥ 0 | nie obalił |
| L1 | karton | średnia na klatkę | MAE licznika − MAE stałej | 8,15 (od 5,42 do 10,72) | różnica ≥ 0 | obalił |
| L2 | karton | suma ze wszystkich klatek | MAE licznika − MAE dokumentu WMS | 988,55 (od 827,15 do 1 158,96) | różnica > 0 | obalił |
| L2 | karton | maksimum na jednej klatce | MAE licznika − MAE dokumentu WMS | 6,30 (od 4,65 do 8,25) | różnica > 0 | obalił |
| L2 | karton | średnia na klatkę | MAE licznika − MAE dokumentu WMS | 16,43 (od 13,51 do 19,58) | różnica > 0 | obalił |
| L3 | karton | suma / k (L3) | MAE sumy / k − MAE dokumentu WMS | 2,39 (od 1,68 do 3,19) | różnica > 0 | obalił |

## L4: te same werdykty przy obu ustawieniach

| Werdykty L1-L3 | Inne przy progi_zalozen | Próg obalenia | Werdykt |
|---|---|---|---|
| 14 | żaden | którykolwiek inny | nie obalił |

## Klipy, w których dokument WMS albo wpis magazyniera różni się od prawdy (ustawienie domyslne)

| Klip | Typ | Palety: prawda | dokument | wpisane | maks. | suma / k | Kartony: prawda | dokument  | wpisane  | maks.  | suma / k  |
|---|---|---|---|---|---|---|---|---|---|---|---|
| KL-011 | PZ | 4 | 7 | 7 | 3 | 3,2 | 36 | 36 | 36 | 19 | 33,5 |
| KL-013 | WZ | 5 | 3 | 3 | 3 | 4,6 | 11 | 11 | 11 | 13 | 14,6 |
| KL-015 | PZ | 5 | 2 | 5 | 3 | 5,2 | 0 | 0 | 0 | 1 | 0,1 |
| KL-030 | WZ | 9 | 9 | 9 | 2 | 7,6 | 16 | 16 | 14 | 17 | 15,1 |
| KL-036 | WZ | 8 | 10 | 8 | 2 | 6,4 | 0 | 0 | 0 | 0 | 0,0 |

## Klipy po kolei (ustawienie domyslne)

| Klip | Typ | Oświetlenie | Klatki | Palety: prawda | suma | maks. | średnia | suma / k | dokument | Kartony: prawda | suma  | maks.  | średnia  | suma / k  | dokument  |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| KL-001 | WZ | dzien | 1 549 | 25 | 1 001 | 3 | 0,65 | 19,3 | 25 | 12 | 610 | 8 | 0,39 | 11,0 | 12 |
| KL-002 | WZ | noc | 614 | 8 | 382 | 3 | 0,62 | 7,4 | 8 | 2 | 604 | 10 | 0,98 | 11,0 | 2 |
| KL-003 | WZ | noc | 869 | 12 | 616 | 2 | 0,71 | 11,9 | 12 | 9 | 1 822 | 12 | 2,10 | 33,2 | 9 |
| KL-004 | PZ | dzien | 1 482 | 27 | 1 636 | 4 | 1,10 | 31,9 | 27 | 2 | 116 | 3 | 0,08 | 2,1 | 2 |
| KL-005 | PZ | dzien | 1 186 | 20 | 1 056 | 4 | 0,89 | 20,6 | 20 | 10 | 585 | 5 | 0,49 | 10,7 | 10 |
| KL-006 | PZ | dzien | 580 | 10 | 571 | 3 | 0,98 | 11,1 | 10 | 6 | 368 | 7 | 0,63 | 6,7 | 6 |
| KL-007 | WZ | dzien | 1 529 | 25 | 999 | 2 | 0,65 | 19,3 | 25 | 13 | 603 | 7 | 0,39 | 10,9 | 13 |
| KL-008 | PZ | dzien | 670 | 7 | 401 | 3 | 0,60 | 7,8 | 7 | 15 | 812 | 13 | 1,21 | 14,7 | 15 |
| KL-009 | WZ | pod_slonce | 450 | 4 | 142 | 2 | 0,32 | 2,7 | 4 | 11 | 555 | 11 | 1,23 | 10,0 | 11 |
| KL-010 | WZ | dzien | 871 | 15 | 658 | 3 | 0,76 | 12,7 | 15 | 15 | 683 | 16 | 0,78 | 12,4 | 15 |
| KL-011 | PZ | dzien | 587 | 4 | 165 | 3 | 0,28 | 3,2 | 7 | 36 | 1 855 | 19 | 3,16 | 33,5 | 36 |
| KL-012 | WZ | noc | 932 | 13 | 544 | 3 | 0,58 | 10,5 | 13 | 18 | 1 246 | 15 | 1,34 | 22,7 | 18 |
| KL-013 | WZ | noc | 499 | 5 | 236 | 3 | 0,47 | 4,6 | 3 | 11 | 802 | 13 | 1,61 | 14,6 | 11 |
| KL-014 | PZ | dzien | 734 | 8 | 398 | 3 | 0,54 | 7,7 | 8 | 35 | 1 728 | 11 | 2,35 | 31,3 | 35 |
| KL-015 | PZ | pod_slonce | 450 | 5 | 267 | 3 | 0,59 | 5,2 | 2 | 0 | 5 | 1 | 0,01 | 0,1 | 0 |
| KL-016 | PZ | noc | 501 | 4 | 227 | 2 | 0,45 | 4,4 | 4 | 10 | 965 | 13 | 1,93 | 17,6 | 10 |
| KL-017 | PZ | pod_slonce | 612 | 6 | 439 | 3 | 0,72 | 8,6 | 6 | 13 | 580 | 10 | 0,95 | 10,5 | 13 |
| KL-018 | PZ | pod_slonce | 1 306 | 22 | 1 258 | 3 | 0,96 | 24,5 | 22 | 26 | 1 487 | 15 | 1,14 | 27,1 | 26 |
| KL-019 | WZ | noc | 546 | 5 | 290 | 3 | 0,53 | 5,6 | 5 | 11 | 1 080 | 13 | 1,98 | 19,7 | 11 |
| KL-020 | PZ | mokra_posadzka | 626 | 9 | 515 | 4 | 0,82 | 10,0 | 9 | 6 | 325 | 7 | 0,52 | 5,9 | 6 |
| KL-021 | PZ | dzien | 1 219 | 23 | 1 429 | 4 | 1,17 | 27,8 | 23 | 13 | 706 | 12 | 0,58 | 12,8 | 13 |
| KL-022 | WZ | mokra_posadzka | 1 610 | 23 | 983 | 3 | 0,61 | 19,0 | 23 | 24 | 1 160 | 10 | 0,72 | 21,0 | 24 |
| KL-023 | WZ | mokra_posadzka | 1 800 | 29 | 1 212 | 3 | 0,67 | 23,4 | 29 | 28 | 1 319 | 14 | 0,73 | 23,9 | 28 |
| KL-024 | PZ | noc | 727 | 10 | 699 | 3 | 0,96 | 13,6 | 10 | 11 | 1 367 | 17 | 1,88 | 24,9 | 11 |
| KL-025 | WZ | mokra_posadzka | 492 | 5 | 203 | 2 | 0,41 | 3,9 | 5 | 15 | 912 | 11 | 1,85 | 16,6 | 15 |
| KL-026 | WZ | dzien | 995 | 13 | 504 | 2 | 0,51 | 9,7 | 13 | 25 | 1 191 | 12 | 1,20 | 21,5 | 25 |
| KL-027 | PZ | noc | 964 | 15 | 776 | 4 | 0,80 | 15,1 | 15 | 22 | 1 959 | 19 | 2,03 | 35,7 | 22 |
| KL-028 | PZ | dzien | 1 182 | 14 | 728 | 3 | 0,62 | 14,2 | 14 | 27 | 1 382 | 10 | 1,17 | 25,0 | 27 |
| KL-029 | WZ | mokra_posadzka | 688 | 9 | 362 | 2 | 0,53 | 7,0 | 9 | 17 | 940 | 15 | 1,37 | 17,1 | 17 |
| KL-030 | WZ | dzien | 795 | 9 | 394 | 2 | 0,50 | 7,6 | 9 | 16 | 837 | 17 | 1,05 | 15,1 | 16 |
| KL-031 | PZ | noc | 936 | 9 | 526 | 3 | 0,56 | 10,2 | 9 | 29 | 2 438 | 15 | 2,60 | 44,4 | 29 |
| KL-032 | PZ | pod_slonce | 1 337 | 19 | 1 063 | 3 | 0,80 | 20,7 | 19 | 36 | 1 805 | 15 | 1,35 | 32,6 | 36 |
| KL-033 | PZ | noc | 819 | 4 | 343 | 3 | 0,42 | 6,7 | 4 | 36 | 2 549 | 21 | 3,11 | 46,4 | 36 |
| KL-034 | PZ | noc | 1 249 | 20 | 1 340 | 4 | 1,07 | 26,1 | 20 | 15 | 1 668 | 16 | 1,34 | 30,4 | 15 |
| KL-035 | PZ | dzien | 1 605 | 27 | 1 366 | 4 | 0,85 | 26,4 | 27 | 29 | 1 592 | 13 | 0,99 | 28,8 | 29 |
| KL-036 | WZ | dzien | 498 | 8 | 330 | 2 | 0,66 | 6,4 | 10 | 0 | 0 | 0 | 0,00 | 0,0 | 0 |
| KL-037 | PZ | dzien | 1 558 | 21 | 1 208 | 4 | 0,78 | 23,5 | 21 | 32 | 1 742 | 16 | 1,12 | 31,5 | 32 |
| KL-038 | WZ | dzien | 1 447 | 21 | 804 | 2 | 0,56 | 15,5 | 21 | 26 | 1 329 | 13 | 0,92 | 24,0 | 26 |
| KL-039 | WZ | noc | 1 327 | 23 | 1 048 | 3 | 0,79 | 20,3 | 23 | 17 | 1 823 | 16 | 1,37 | 33,2 | 17 |
| KL-040 | PZ | noc | 1 292 | 21 | 1 209 | 4 | 0,94 | 23,6 | 21 | 22 | 2 280 | 14 | 1,76 | 41,5 | 22 |
