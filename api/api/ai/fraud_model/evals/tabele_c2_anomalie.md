### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| T1 v2_if | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | 1 000 losowań kolejności w remisach | średnia losowań dalej niż 3 błędy standardowe | 65,000 wobec 65,00 | nie obalił |
| T2 v2_if | Wersja wybiera lepiej niż los (`porownanie.py`) | 100 losowych zdarzeń dziennie, 1 000 losowań | złapane nie więcej niż 97,5. percentyl losowań | 65,00 wobec 24 | nie obalił |
| A1 v2_if | Wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22 | złapane w Q1 2026 wobec Nadużyć v0, ten sam zbiór i miara | złapane nie więcej niż v0 | 65,00 wobec 41,86 | nie obalił |
| A2 v2_if | Wersja łapie więcej niż wynik bez uczenia: duża kwota | złapane wobec linii bazowej: percentyl kwoty w swoim typie, ten sam wybór top 100 | złapane nie więcej niż linia kwoty | 65,00 wobec 126,00 | obalił |
| A3 v2_if | Kolejka nie zależy od ziarna | modele z ziarnem 1 i 2 wobec zapisanego (ziarno 0): średni po dniach odsetek wspólnych zdarzeń w top 100, Q4 2025 (bez etykiet) | mniej niż 70% dla któregoś ziarna | ziarno 1: 80,0%; ziarno 2: 81,3% | nie obalił |
| A4 v2_if | Percentyle z uczenia pasują do nowych zdarzeń, wspólna skala nie faworyzuje typu | odsetek zdarzeń każdego typu z priorytetem powyżej 0,99 w Q4 2025 (w uczeniu 1%) | poza 0,5%-2% dla któregoś typu | zamówienie 1,38%; zwrot 1,11%; operacja punktowa 3,52% | obalił |
| T1 v2_ae | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | 1 000 losowań kolejności w remisach | średnia losowań dalej niż 3 błędy standardowe | 82,000 wobec 82,00 | nie obalił |
| T2 v2_ae | Wersja wybiera lepiej niż los (`porownanie.py`) | 100 losowych zdarzeń dziennie, 1 000 losowań | złapane nie więcej niż 97,5. percentyl losowań | 82,00 wobec 24 | nie obalił |
| A1 v2_ae | Wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22 | złapane w Q1 2026 wobec Nadużyć v0, ten sam zbiór i miara | złapane nie więcej niż v0 | 82,00 wobec 41,86 | nie obalił |
| A2 v2_ae | Wersja łapie więcej niż wynik bez uczenia: duża kwota | złapane wobec linii bazowej: percentyl kwoty w swoim typie, ten sam wybór top 100 | złapane nie więcej niż linia kwoty | 82,00 wobec 126,00 | obalił |
| A3 v2_ae | Kolejka nie zależy od ziarna | modele z ziarnem 1 i 2 wobec zapisanego (ziarno 0): średni po dniach odsetek wspólnych zdarzeń w top 100, Q4 2025 (bez etykiet) | mniej niż 70% dla któregoś ziarna | ziarno 1: 94,8%; ziarno 2: 94,8% | nie obalił |
| A4 v2_ae | Percentyle z uczenia pasują do nowych zdarzeń, wspólna skala nie faworyzuje typu | odsetek zdarzeń każdego typu z priorytetem powyżej 0,99 w Q4 2025 (w uczeniu 1%) | poza 0,5%-2% dla któregoś typu | zamówienie 1,69%; zwrot 1,31%; operacja punktowa 2,04% | obalił |
| A5 v2_ae | Wąskie gardło nie pozwala sieci przepisywać cech | najwęższa warstwa wobec liczby cech; R² odtworzenia cech po standaryzacji w Q4 2025 | warstwa nie węższa albo R² ≥ 0,99 dla któregoś typu | warstwa 2 wobec 15-24 cech; R² zamówienie 0,0784, zwrot 0,0868, operacja punktowa 0,1405 | nie obalił |
| A6 v2_ae | Domyślne warstwy PyOD (64, 32) przepisują cechy lepiej niż wąskie gardło | ten sam autoenkoder z warstwami 64, 32 (ziarno 0); R² odtworzenia w Q4 2025 | R² domyślnych nie wyższe dla któregoś typu | zamówienie 0,7597 wobec 0,0784; zwrot 0,9025 wobec 0,0868; operacja punktowa 0,6879 wobec 0,1405 | nie obalił |

### Tabela 2. Top 100 dziennie w Q1 2026

| Wersja | Złapane nadużycia | Recall | Precyzja | Recall ważony wartością | Złapana wartość | Wybrane zdarzenia | W tym blokady |
|---|---|---|---|---|---|---|---|
| Nadużycia v0 (RULES-22) | 41,86 z 225 | 18,6% | 0,46% | 29,8% | 96 451,94 zł | 9 000 | 564 |
| Nadużycia v2, Isolation Forest | 65,00 z 225 | 28,9% | 0,72% | 75,7% | 244 910,07 zł | 9 000 | 0 |
| Nadużycia v2, autoenkoder | 82,00 z 225 | 36,4% | 0,91% | 74,5% | 241 211,22 zł | 9 000 | 0 |
| linia bazowa: percentyl kwoty w swoim typie | 126,00 z 225 | 56,0% | 1,40% | 92,8% | 300 367,38 zł | 9 000 | 0 |

### Tabela 3. Kolejka i złapane nadużycia według typu zdarzenia, Q1 2026

| Wersja | Typ | Zdarzenia | Wybrane do kolejki | Złapane nadużycia | Złapana wartość |
|---|---|---|---|---|---|
| Nadużycia v0 (RULES-22) | zamówienie | 71 897 | 5 201,23 (7,23% typu) | 34,14 z 95 | 88 420,76 z 271 622,91 zł |
| Nadużycia v0 (RULES-22) | zwrot | 8 425 | 2 309,45 (27,41% typu) | 4,29 z 40 | 4 941,03 z 33 969,58 zł |
| Nadużycia v0 (RULES-22) | operacja punktowa | 46 859 | 1 489,32 (3,18% typu) | 3,44 z 90 | 3 090,15 z 17 996,00 zł |
| Nadużycia v2, Isolation Forest | zamówienie | 71 897 | 3 705,00 (5,15% typu) | 46,00 z 95 | 227 474,51 z 271 622,91 zł |
| Nadużycia v2, Isolation Forest | zwrot | 8 425 | 481,00 (5,71% typu) | 9,00 z 40 | 13 495,56 z 33 969,58 zł |
| Nadużycia v2, Isolation Forest | operacja punktowa | 46 859 | 4 814,00 (10,27% typu) | 10,00 z 90 | 3 940,00 z 17 996,00 zł |
| Nadużycia v2, autoenkoder | zamówienie | 71 897 | 3 844,00 (5,35% typu) | 47,00 z 95 | 219 262,41 z 271 622,91 zł |
| Nadużycia v2, autoenkoder | zwrot | 8 425 | 520,00 (6,17% typu) | 15,00 z 40 | 16 618,31 z 33 969,58 zł |
| Nadużycia v2, autoenkoder | operacja punktowa | 46 859 | 4 636,00 (9,89% typu) | 20,00 z 90 | 5 330,50 z 17 996,00 zł |
| linia kwoty | zamówienie | 71 897 | 6 409,00 (8,91% typu) | 65,00 z 95 | 258 955,35 z 271 622,91 zł |
| linia kwoty | zwrot | 8 425 | 839,00 (9,96% typu) | 19,00 z 40 | 28 601,03 z 33 969,58 zł |
| linia kwoty | operacja punktowa | 46 859 | 1 752,00 (3,74% typu) | 42,00 z 90 | 12 811,00 z 17 996,00 zł |

### Tabela 4. Wspólne zdarzenia w top 100 dziennie (A3)

| Porównanie z zapisanym modelem (ziarno 0) | Ziarno | Dni | Wspólne średnio | Wspólne najmniej |
|---|---|---|---|---|
| Nadużycia v2, Isolation Forest | 1 | 92 | 80,0% | 72,0% |
| Nadużycia v2, Isolation Forest | 2 | 92 | 81,3% | 74,0% |
| Nadużycia v2, autoenkoder | 1 | 92 | 94,8% | 88,0% |
| Nadużycia v2, autoenkoder | 2 | 92 | 94,8% | 89,0% |
| Isolation Forest wobec autoenkodera (Q1 2026) | 0 | 90 | 58,6% | 44,0% |

### Tabela 5. Wspólna skala typów (A4) i remisy na szczycie

| Wersja | Q4 2025: zamówienie powyżej 0,99 | Q4 2025: zwrot powyżej 0,99 | Q4 2025: operacja punktowa powyżej 0,99 | Q1 2026: zamówienie z priorytetem 1 | Q1 2026: zwrot z priorytetem 1 | Q1 2026: operacja punktowa z priorytetem 1 |
|---|---|---|---|---|---|---|
| Nadużycia v2, Isolation Forest | 1,38% | 1,11% | 3,52% | 0 | 0 | 2 |
| Nadużycia v2, autoenkoder | 1,69% | 1,31% | 2,04% | 6 | 1 | 3 |

### Tabela 6. Autoenkoder: liczba cech i R² odtworzenia w Q4 2025 (A5, A6)

| Typ | Liczba cech na wejściu | R², warstwy 8, 4, 2 (`v2_ae`) | R², warstwy 64, 32 (domyślne PyOD) |
|---|---|---|---|
| zamówienie | 24 | 0,0784 | 0,7597 |
| zwrot | 15 | 0,0868 | 0,9025 |
| operacja punktowa | 18 | 0,1405 | 0,6879 |

### Tabela 7. Zdarzenia w okresach

| Typ | Uczenie (2024-01-01 – 2025-09-30) | Q4 2025 | Q1 2026 |
|---|---|---|---|
| zamówienie | 482 100 | 67 271 | 71 897 |
| zwrot | 61 477 | 8 823 | 8 425 |
| operacja punktowa | 207 488 | 45 777 | 46 859 |
