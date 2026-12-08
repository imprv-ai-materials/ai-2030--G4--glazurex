### sprawdziany

| id | werdykt | wynik |
|---|---|---|
| L0 | nie obalił | różnice: brak; okresy zgodne: True |
| L1 | nie obalił | 145.0 wobec 125.5 (kolejka kwoty) |
| L2 | nie obalił | 145.0 wobec 82.0 (v2_ae) |
| L3 | nie obalił | złapane 145.0, suma priorytetów 168.04 (przedział 144.63-191.46) |
| L4 | nie obalił | ziarno 1: 0.8612; ziarno 2: 0.8535 |
| L5 | nie obalił | precyzja na wczoraj / z eksportu = 0.4463 |
| L6 | nie obalił | |skorygowana − z eksportu| / z eksportu = 0.1589 |

### kalibracja 2025-07 – 2025-09 (etykiety sprzed T)

| wersja | naduzycia | wybrane | zlapane | recall | precyzja | recall_wartosc |
|---|---|---|---|---|---|---|
| v3 (wybrany wariant) | 233 | 9 200 | 176 | 75,5% | 1,91% | 95,6% |
| v3 (wariant odrzucony) | 233 | 9 200 | 157 | 67,4% | 1,71% | 88,8% |
| kolejka z samej kwoty | 233 | 9 200 | 146 | 62,7% | 1,59% | 94,3% |

### Q1 2026 (etykiety z eksportu)

| wersja | naduzycia | wybrane | zlapane | recall | precyzja | recall_wartosc |
|---|---|---|---|---|---|---|
| v3 (wybrany wariant) | 225 | 9 000 | 145 | 64,4% | 1,61% | 94,1% |
| v3 (wariant odrzucony) | 225 | 9 000 | 111 | 49,3% | 1,23% | 84,4% |
| kolejka z samej kwoty | 225 | 9 000 | 125,5 | 55,8% | 1,39% | 93,0% |
| v0 RULES-22 | 225 | 9 000 | 41,86 | 18,6% | 0,46% | 29,8% |
| v2 Isolation Forest | 225 | 9 000 | 65 | 28,9% | 0,72% | 75,7% |
| v2 autoenkoder | 225 | 9 000 | 82 | 36,4% | 0,91% | 74,5% |
| v2 hybryda | 225 | 9 000 | 66 | 29,3% | 0,73% | 75,8% |

### wrzesień 2026 (etykiety z eksportu, błędna)

| wersja | naduzycia | wybrane | zlapane | recall | precyzja | recall_wartosc |
|---|---|---|---|---|---|---|
| v3 (wybrany wariant) | 24 | 3 000 | 18 | 75,0% | 0,60% | 95,8% |
| kolejka z samej kwoty | 24 | 3 000 | 14 | 58,3% | 0,47% | 89,0% |
| v0 RULES-22 | 24 | 3 000 | 8,4 | 35,0% | 0,28% | 57,2% |

### Q1 2026 według typu

| wersja | typ | naduzycia | wybrane | zlapane |
|---|---|---|---|---|
| v3 (wybrany wariant) | zamowienie | 95 | 4 746 | 78 |
| v3 (wybrany wariant) | zwrot | 40 | 4 144 | 35 |
| v3 (wybrany wariant) | punkty | 90 | 110 | 32 |
| v3 (wariant odrzucony) | zamowienie | 95 | 4 840 | 69 |
| v3 (wariant odrzucony) | zwrot | 40 | 4 072 | 32 |
| v3 (wariant odrzucony) | punkty | 90 | 88 | 10 |
| kolejka z samej kwoty | zamowienie | 95 | 6 617 | 66 |
| kolejka z samej kwoty | zwrot | 40 | 868 | 19 |
| kolejka z samej kwoty | punkty | 90 | 1 515 | 40,5 |
| v0 RULES-22 | zamowienie | 95 | 5 201,23 | 34,14 |
| v0 RULES-22 | zwrot | 40 | 2 309,45 | 4,29 |
| v0 RULES-22 | punkty | 90 | 1 489,32 | 3,44 |
| v2 autoenkoder | zamowienie | 95 | 3 844 | 47 |
| v2 autoenkoder | zwrot | 40 | 520 | 15 |
| v2 autoenkoder | punkty | 90 | 4 636 | 20 |

### kalibracja według typu

| wersja | typ | naduzycia | wybrane | zlapane |
|---|---|---|---|---|
| v3 (wybrany wariant) | zamowienie | 115 | 4 337 | 96 |
| v3 (wybrany wariant) | zwrot | 76 | 4 785 | 66 |
| v3 (wybrany wariant) | punkty | 42 | 78 | 14 |
| v3 (wariant odrzucony) | zamowienie | 115 | 4 341 | 89 |
| v3 (wariant odrzucony) | zwrot | 76 | 4 795 | 60 |
| v3 (wariant odrzucony) | punkty | 42 | 64 | 8 |

### wrzesień 2026 według typu (v3)

| typ | zdarzenia | naduzycia | wybrane | zlapane |
|---|---|---|---|---|
| zamowienie | 28 079 | 14 | 1 584 | 12 |
| zwrot | 3 369 | 8 | 1 392 | 6 |
| punkty | 17 643 | 2 | 24 | 0 |

### l3

| zlapane | suma_priorytetow | odchylenie | od | do | wszystkie_q1_suma_priorytetow | wszystkie_q1_naduzycia |
|---|---|---|---|---|---|---|
| 145 | 168,04 | 11,95 | 144,63 | 191,46 | 207,21 | 225 |

### l4

| ziarno | dni | srednio | najmniej | zlapane_kalibracja |
|---|---|---|---|---|
| 1 | 92 | 0,8612 | 0,8 | 174 |
| 2 | 92 | 0,8535 | 0,78 | 174 |

### marzec 2026: na wczoraj wobec eksportu

| wersja | naduzycia | wybrane | zlapane | recall | precyzja | recall_wartosc |
|---|---|---|---|---|---|---|
| v3_eksport | 95 | 3 100 | 56 | 59,0% | 1,81% | 93,3% |
| v3_na_wczoraj | 26 | 3 100 | 25 | 96,2% | 0,81% | 99,4% |
| kolejka_kwoty_eksport | 95 | 3 100 | 53,5 | 56,3% | 1,73% | 92,3% |
| kolejka_kwoty_na_wczoraj | 26 | 3 100 | 18 | 69,2% | 0,58% | 93,2% |

### korekta dojrzałości

| okres | kompletnosc | waga_bez_grupy_pct | precyzja_obserwowana | precyzja_skorygowana | precyzja_z_eksportu |
|---|---|---|---|---|---|
| marzec 2026 na 2026-03-31 | 0,5305 | 0 | 0,81% | 1,52% | 1,81% |
| wrzesień 2026 na 2026-09-30 | 0,4969 | 0 | 0,60% | 1,21% | nie policzono (prawda jeszcze nie znana) |

### kompletność etykiet kalibracji w dniu T (bez punktów)

| miesiac | obserwowane_policzonych_typow | szacunek | doszlo_pct |
|---|---|---|---|
| 2025-07 | 68 | 68 | 100 |
| 2025-08 | 63 | 63,5 | 99,2 |
| 2025-09 | 60 | 62,2 | 96,5 |

### etykiety uczenia i kalibracji wobec T

| zbior | typ_zdarzenia | przed_T | od_T |
|---|---|---|---|
| uczenie | punkty | 12 | 0 |
| uczenie | zamowienie | 599 | 0 |
| uczenie | zwrot | 499 | 0 |
| kalibracja | punkty | 42 | 0 |
| kalibracja | zamowienie | 115 | 5 |
| kalibracja | zwrot | 76 | 0 |

### l0

| zbior | zdarzenia_baza | naduzycia_przed_T_baza | od | do | zdarzenia_artefakty | naduzycia_artefakty |
|---|---|---|---|---|---|---|
| uczenie | 618 369 | 1 110 | 2024-01-01 00:10:04 | 2025-06-30 23:57:40 | 618 369 | 1 110 |
| kalibracja | 132 696 | 233 | 2025-07-01 00:03:07 | 2025-09-30 23:58:01 | 132 696 | 233 |

### zdarzenia według typu

| zbior | zamowienie | punkty | zwrot |
|---|---|---|---|
| uczenie | 409 152 | 156 927 | 52 290 |
| kalibracja | 72 948 | 50 561 | 9 187 |

### kalibracja Platta

| wariant | zdarzenia | naduzycia | a | b |
|---|---|---|---|---|
| probkowanie | 132 696 | 233 | 0,9820771122725875 | -3,3058270056090433 |
| wagi_klas | 132 696 | 233 | 0,17895829698089488 | -5,815560415223848 |

### ważność cech (gain)

| cecha | gain |
|---|---|
| kwota_pln | 43 379,3 |
| typ_zdarzenia | 7 731,5 |
| wiek_konta_dni | 7 028 |
| metoda_platnosci | 6 765,8 |
| kwota_do_mediany_konta | 4 102 |
| karty_konta_24h | 3 695,1 |
| polecenia_czlonka_bez_weryfikacji | 2 680,3 |
| nowe_urzadzenie_konta | 2 245,6 |
| godzina_lokalna | 1 688 |
| rodzaj_zdarzenia | 1 669 |
| zwroty_konta_90d | 1 570,2 |
| wczesniejsze_zdarzenia_konta | 1 452 |
| konta_urzadzenia_7d | 1 321,7 |
| wymiany_punktow_czlonka_24h | 769 |
| zmiana_adresu_na_paczkomat | 756,4 |
| odmowy_urzadzenia_60min | 163,3 |
| zamowienia_urzadzenia_1h | 56,8 |
| zamowienia_urzadzenia_24h | 35,4 |
