# C2: Decyzja kosztowa: blokada, kolejka albo przepuść (Nadużycia v4)

Data raportu: 2026-12-08 · Wersja: Nadużycia v4, czyli model `versions/v4_kalibracja_typow` (klasyfikator LightGBM
z `v3_lgbm_graf` bez zmian i kalibracja izotoniczna osobno w każdym typie zdarzenia) i decyzja
`contexts_boundaries/ryzyko_bc/decyzja.py`; aktywny model w `current.yaml` to `v3_lgbm_graf` (decyzja prowadzącego
sprzed tej wersji) · Stan danych: eksport z 2026-09-30 · Zbiór oceny: zdarzenia z 2026-01-01 – 2026-03-31, czas lokalny
Europe/Warsaw, etykiety z eksportu

Uwaga z 2026-12-09: Robert Malinowski i Joanna Pietrzak zdecydowali, że zespół zostaje bez zmian, więc kolejka
wypełnia wszystkie 95 miejsc po p × L, a warunek kosztu przeglądu tylko raportujemy. Remis na granicy rozstrzyga
surowy wynik modelu, a 5 miejsc dziennie zajmuje eksploracja (docs/c2_kolejka.md). Liczby tego raportu dotyczą
reguły z 2026-12-08; `c2_decyzja.py` liczy ją nadal jawnymi opcjami (`warunek_kosztu=True`, `remis="czas"`).

## Wnioski

W Q1 2026 decyzja kosztowa na p z kalibracją izotoniczną w typach blokuje 162 zdarzenia (71 nadużyć i 91 uczciwych;
w piątek 18:00-24:00 12 blokad, w tym 10 uczciwych, wobec 250 uczciwych blokad RULES-22 w tym oknie), kieruje do
analityków 1 408 zdarzeń (15,6 dziennie, w tym 56 nadużyć, czyli 51,52 złapanych przy skuteczności 0,92) i zatrzymuje
86,7% wartości nadużyć, a jej koszt całkowity (uczciwe blokady po 521,67 zł, przeglądy po 19,17 zł i niezatrzymane
nadużycia) wynosi 117 591,49 zł wobec 681 530,62 zł dla RULES-22 i 323 588,49 zł przy przepuszczeniu wszystkiego.
Blokady się opłacają (+170 923,48 zł, D2), liczba nadużyć wśród zablokowanych zgadza się z p (71 wobec przedziału
69,14-87,67, D6), przewaga nad RULES-22 trzyma się w losowaniach dni (D5), a wynik się nie zmienia, gdy K i L wziąć
z okresu kalibracji, czyli z wiedzy z dnia wdrożenia, zamiast z ocenianego kwartału (D3); te sprawdziany nie obaliły.
Kalibracja w typach jest potrzebna, bo wspólna kalibracja Platta z `v3_lgbm_graf` zapowiada w operacjach punktowych
6,93 nadużycia wobec 90 z etykietą; izotoniczna w typach, wybrana regułą zapisaną przed porównaniem, ma niższy Brier
poza próbą i w Q1 2026 (K2, K5), obniża koszt decyzji o 31 851,48 zł na kwartał (D8) i podnosi top 100 dziennie ze 161
do 189,48 nadużyć, choć nadal zawyża zwroty (53,06 wobec 40) i zaniża punkty (67,19 wobec 90; K6 obalił). Porządek
kolejki po p × L niczego nie zmienia: warunek kosztu przeglądu przepuszcza średnio 15,6 zdarzenia dziennie, więc limit
95 ani razu nie zadziałał, a przy pełnej kolejce 95 dziennie p × L zatrzymuje tyle samo wartości co samo p (−87,93 zł,
D9 obalił) i łapie mniej nadużyć (153,80 wobec 178,64). Najważniejsza decyzja należy do Glazurexu, a nie do modelu:
warunek kosztu przeglądu opłaca się tylko wtedy, gdy wolny czas analityków (decyzja zajmuje średnio 0,63 z 4 opłacanych
etatów) da się wykorzystać inaczej, bo przy obecnym zespole pełna kolejka 95 dziennie bez tego warunku zatrzymuje na
kwartał o 18 204,57 zł więcej (D10 obalił), dlatego rekomenduję awans `v4_kalibracja_typow` do `current.yaml`, a
o warunku kosztu powinni zdecydować Robert Malinowski i Joanna Pietrzak.

## Tabele

**Jak liczę.**

- **p**: prawdopodobieństwo nadużycia z modelu. Wersja główna: `v4_kalibracja_typow`. Do porównania aktywna wersja
  `v3_lgbm_graf` (wspólna kalibracja Platta) i kalibracja Platta w typach na tym samym klasyfikatorze. Kalibracje
  dopasowano na zdarzeniach 2025-07-01 – 2025-09-30 z etykietami znanymi 2026-01-01, tak jak w v3. Q1 2026 służy
  tylko do oceny.
- **Decyzja** (`ryzyko_bc/decyzja.py`): blokada, gdy p > K / (L + K) dla typu zdarzenia. Potem kolejka: z
  niezablokowanych zdarzeń dnia (czas lokalny) najwyżej 95 o najwyższym p × L, o ile p × L × 0,92 > koszt przeglądu.
  Reszta przechodzi. Blokada nie zajmuje miejsca w kolejce. Remis rozstrzyga wcześniejszy czas zdarzenia.
- **Zatrzymane nadużycia** = zablokowane nadużycia + 0,92 × nadużycia w kolejce. **Recall ważony wartością** =
  (wartość zablokowanych nadużyć + 0,92 × wartość nadużyć w kolejce) / 323 588,49 zł (`kwota_straty_pln` 225 nadużyć).
- **Koszt całkowity** = uczciwe blokady × K + zdarzenia w kolejce × koszt przeglądu + wartość niezatrzymanych nadużyć.
  Koszt przeglądu jest tu zmienny, tak jakby nieużyty czas analityków dało się zaoszczędzić.
- **Koszt przy stałym zespole** = uczciwe blokady × K + wartość niezatrzymanych nadużyć + pensje 4 etatów za
  3 miesiące (168 000 zł), bez względu na liczbę przeglądów.
- **RULES-22 tą samą miarą**: blokady z `decyzja_regul = 'blokada'`, kolejka to zdarzenia przejrzane przez
  analityków (`przegladniete`), zatrzymane = zablokowane + 0,92 × nadużycia wśród przejrzanych. Naprawdę analitycy
  odrzucili 24 z 27 przejrzanych nadużyć, a miara przyjmuje 0,92 × 27 = 24,84.
- **Przedziały**: 95% z 1 000 losowań dni ze zwracaniem (ziarno 0).

### Tabela 1. Sprawdziany

Hipotezy i progi K1-K6 i D1-D8 zapisałem w kodzie (`evals/c2_kalibracja.py`, `evals/c2_decyzja.py`) przed pierwszym
uruchomieniem. D9 i D10 dopisałem po pierwszym uruchomieniu, gdy D1 pokazał, że warunek kosztu ogranicza kolejkę do
15,6 zdarzenia dziennie, ale przed policzeniem wariantu, którego dotyczą.

| Kod | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| K1 | Platt w typach daje lepsze p niż wspólna Platt | różnica Brier poza próbą (5 części dni) na okresie kalibracji, przedział z losowań dni | górna granica ≥ 0 | −0,0701 × 10⁻³ (−0,1112 – −0,0327) | nie obalił |
| K2 | Izotoniczna w typach daje lepsze p niż wspólna Platt | jak K1 | jak K1 | −0,0860 × 10⁻³ (−0,1435 – −0,0329) | nie obalił |
| K3 | Izotoniczna wspólna daje lepsze p niż wspólna Platt | jak K1 | jak K1 | −0,0172 × 10⁻³ (−0,0351 – 0,0015) | obalił |
| K4 | Kalibracja nie psuje kolejności | AUC poza próbą wobec wspólnej Platta (0,9569) | spadek > 0,01 | izotoniczna wspólna 0,9536, Platt w typach 0,9657, izotoniczna w typach 0,9633 | nie obalił (każdy wariant) |
| – | Reguła wyboru | najniższy Brier poza próbą wśród wariantów z nieobalonymi K1-K4 | – | dopuszczone: wspólna Platt, Platt w typach, izotoniczna w typach; wybrana izotoniczna w typach (1,2100 × 10⁻³) | – |
| K5 | Wybór powtarza się na Q1 2026 | różnica Brier izotonicznej w typach i wspólnej Platta na Q1 2026 | przedział w całości > 0 | −0,1737 × 10⁻³ (−0,2515 – −0,0951) | nie obalił |
| K6 | p wybranej kalibracji to prawdopodobieństwo w Q1 2026 w każdym typie | nadużycia wobec sumy p ± 1,96 odchylenia | poza przedziałem w którymkolwiek typie | zamówienia 95 w 89,0-124,3; zwroty 40 poza 41,1-65,0; punkty 90 poza 55,4-79,0 | obalił |
| D1 | Kolejka po p × L zatrzymuje więcej wartości niż kolejka po samym p | różnica zatrzymanej wartości: decyzja − 95 dziennie po samym p bez warunku | dolna granica ≤ 0 | −18 292,51 zł (−25 489,60 – −12 109,48) | obalił |
| D2 | Blokady z progu K / (L + K) się opłacają | wartość zablokowanych nadużyć − uczciwe blokady × K | wynik ≤ 0 | 218 395,48 − 91 × 521,67 = +170 923,48 zł | nie obalił |
| D3 | Wnioski nie zależą od K i L z ocenianego kwartału | K i L z 2025-07 – 2025-09, etykiety sprzed 2026-01-01 (tabela 11) | zmiana werdyktu D1, D2 albo D5 | werdykty D1, D2, D5 bez zmian | nie obalił |
| D4 | Decyzja nie powtarza błędu R03 (uczciwe blokady w piątek 18:00-24:00) | udział okna wśród uczciwych blokad wobec udziału wśród zdarzeń, test dwumianowy jednostronny | udział większy i p < 0,05 | 10 z 91 (10,99%) wobec 6,69% zdarzeń; p = 0,083 | nie obalił |
| D5 | Decyzja kosztuje mniej niż RULES-22 | różnica kosztu całkowitego, przedział z losowań dni | górna granica ≥ 0 | 117 591,49 wobec 681 530,62 zł; −563 939,13 zł (−659 116,05 – −472 746,50) | nie obalił |
| D6 | Progi blokady stoją na prawdziwym p | nadużycia wśród zablokowanych wobec sumy p ± 1,96 odchylenia | poza przedziałem | 71 wobec 78,40 (69,14-87,67) | nie obalił |
| D7 | Remisy kalibracji izotonicznej nie przesądzają o wyniku | zatrzymana wartość przy remisach rozstrzyganych czasem wobec wartości oczekiwanej przy losowej kolejności | różnica > 5% | kolejka nigdy nie była pełna, 0 zdarzeń w remisie na granicy; 280 467,12 zł w obu | nie obalił |
| D8 | Kalibracja w typach ma znaczenie dla pieniędzy | koszt całkowity decyzji: izotoniczna w typach − wspólna Platt (`v3_lgbm_graf`) | górna granica ≥ 0 | 117 591,49 wobec 149 442,97 zł; −31 851,48 zł (−42 069,47 – −20 984,29) | nie obalił |
| D9 | Przy pełnej kolejce 95 dziennie p × L zatrzymuje więcej wartości niż samo p | różnica zatrzymanej wartości, oba bez warunku kosztu | dolna granica ≤ 0 | −87,93 zł (−8 366,91 – 10 657,71) | obalił |
| D10 | Warunek kosztu opłaca się także przy stałym zespole 4 analityków | koszt przy stałym zespole: decyzja − 95 dziennie po p × L bez warunku | górna granica ≥ 0 | 258 593,37 wobec 240 388,80 zł; +18 204,57 zł (9 236,38 – 30 260,04) | obalił |

### Tabela 2. Wartości od właścicieli (`api/api/contexts_boundaries/ryzyko_bc/zalozenia.yaml`)

| Wartość | Liczba | Kto podał | Gdzie w decyzji |
|---|---|---|---|
| Pojemność przeglądów dziennie | 100 | Robert Malinowski | górny limit kolejki (kolejka 95 ≤ 100) |
| Skuteczność analityka | 0,92 | Robert Malinowski | złapane w kolejce, warunek p × L × 0,92 > koszt przeglądu |
| Koszt etatu analityka miesięcznie | 14 000 zł | Joanna Pietrzak (szacunek) | koszt przeglądu |
| Obsługa BOK na blokadę | 17,5 zł | Joanna Pietrzak (szacunek) | K |
| Kolejka dziennie | 95 | prowadzący projekt (polecenie Nadużyć v4) | długość kolejki |
| Wzór K | średnia wartość netto zablokowanych zamówień bez etykiety × marża e-sklepu + BOK | Joanna Pietrzak | K |
| Reguła L | średnia strata z etykiet Q1 2026 w typie zdarzenia | Robert Malinowski | L, progi blokady i kolejki |
| K z 2026-12-08 | 506 zł | Joanna Pietrzak | nieużywane w v4; zostaje dla wierszy v0 i v1 |

### Tabela 3. Wartości liczone z danych (`ryzyko_bc/parametry.py`)

| Wartość | Składniki z danych | Wynik |
|---|---|---|
| Koszt przeglądu | 4,0 etatu (suma `ryzyko_analitycy.etat`) × 12 × 14 000 zł = 672 000 zł / 35 046 przeglądów w 2025 (96,02 dziennie) | 19,17 zł |
| K, koszt zablokowania uczciwego zamówienia | 550 zamówień zablokowanych przez RULES-22 bez etykiety w Q1 2026, średnio 1 869,84 zł netto × marża e-sklepu 26,96% (38 646 transakcji e-sklepu członków Club w Q1 2026) + 17,5 zł | 521,67 zł |
| L, zamówienie | 95 nadużyć, 271 622,91 zł | 2 859,19 zł |
| L, zwrot | 40 nadużyć, 33 969,58 zł | 849,24 zł |
| L, operacja punktowa | 90 nadużyć, 17 996,00 zł | 199,96 zł |

### Tabela 4. Progi decyzji

| Typ | L (zł) | K (zł) | Próg blokady K / (L + K) | Próg kolejki koszt / (L × 0,92) |
|---|---|---|---|---|
| zamowienie | 2 859,19 | 521,67 | 0,1543 | 0,0073 |
| zwrot | 849,24 | 521,67 | 0,3805 | 0,0245 |
| punkty | 199,96 | 521,67 | 0,7229 | 0,1042 |

Próg kolejki to najmniejsze p, przy którym przegląd się opłaca: p × L × 0,92 > 19,17 zł.

### Tabela 5. Kalibracja: Brier i AUC (Brier × 1000; im niżej, tym lepiej)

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

### Tabela 6. Suma p wobec nadużyć w typach (sprawdzian K6)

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

### Tabela 7. Kolejność na Q1 2026 względem surowego wyniku modelu

Pary zamienione to pary zdarzeń, których kolejność kalibracja odwróciła. W kalibracji w typach to zamierzone, bo
operacje punktowe przesuwają się w górę. Pary zrównane to pary, które surowy wynik rozróżniał, a kalibracja
izotoniczna dała im to samo p (schodki).

| Kalibracja | Tau-b Kendalla | Pary zamienione miejscami | Pary zrównane (remis) | Różnych p | Różnych surowych wyników |
|---|---|---|---|---|---|
| Platt, wspólna dla typów (jak v3_lgbm_graf) | 1,0000 | 0,0000% | 0,0000% | 119 676 | 119 676 |
| izotoniczna, wspólna dla typów | 0,7799 | 0,0000% | 39,1740% | 46 | 119 676 |
| Platt, osobno w każdym typie | 0,6335 | 18,3236% | 0,0000% | 119 676 | 119 676 |
| izotoniczna, osobno w każdym typie | 0,7173 | 1,2802% | 43,5447% | 80 | 119 676 |

### Tabela 8. Decyzja na Q1 2026: warianty kolejki, kalibracje i RULES-22

Kalibracja `izotoniczna_w_typach` to wersja `v4_kalibracja_typow`, a `platt_wspolna` to aktywna wersja `v3_lgbm_graf`.
Etaty na średnią kolejkę liczymy jako średnią kolejkę dziennie / 25 przeglądów na etat (pojemność 100 / 4 etaty).
Dla porównania: przepuszczenie wszystkiego kosztuje 323 588,49 zł, a przy stałym zespole 491 588,49 zł.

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

Największa kolejka dzienna decyzji (kalibracja izotoniczna w typach) to 36 zdarzeń, czyli 1,44 etatu; RULES-22 miały do
116 przeglądów dziennie.

### Tabela 9. Decyzja (kalibracja izotoniczna w typach) w typach zdarzeń

| Typ | Nadużycia w Q1 2026 | Blokady | w tym nadużycia | w tym uczciwe | Wartość zablokowanych nadużyć (zł) | Kolejka | Nadużycia w kolejce |
|---|---|---|---|---|---|---|---|
| zamowienie | 95 | 124 | 41 | 83 | 199 096,98 | 1 268 | 27 |
| zwrot | 40 | 19 | 12 | 7 | 17 345,50 | 80 | 7 |
| punkty | 90 | 19 | 18 | 1 | 1 953,00 | 60 | 22 |

### Tabela 10. Top 100 dziennie po samym p, bez blokad (miara `evals/porownanie.py`), w typach zdarzeń

Razem: izotoniczna w typach 189,47 (w `porownanie.py` 189,48; różnica to zaokrąglenie po typach), wspólna Platt 161,
Platt w typach 192 nadużyć z 225.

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

### Tabela 11. Sprawdzian D3: K i L z okresu kalibracji (2025-07 – 2025-09, etykiety sprzed 2026-01-01)

| Wartość | Q1 2026 (polecenie) | Okres kalibracji |
|---|---|---|
| K | 521,67 zł | 558,34 zł |
| L: zamówienie / zwrot / punkty | 2 859,19 / 849,24 / 199,96 zł | 2 898,92 / 817,21 / 215,49 zł |
| Próg blokady: zamówienie / zwrot / punkty | 0,1543 / 0,3805 / 0,7229 | 0,1615 / 0,4059 / 0,7215 |
| Próg kolejki: zamówienie / zwrot / punkty | 0,0073 / 0,0245 / 0,1042 | 0,0072 / 0,0255 / 0,0967 |
| Blokady (nadużycia / uczciwe) | 162 (71 / 91) | 162 (71 / 91) |
| Kolejka | 1 408 | 1 408 |
| Bilans blokad | +170 923,48 zł | +167 586,94 zł |
| Koszt całkowity | 117 591,49 zł | 120 928,03 zł |
| D1: decyzja − samo p (zatrzymana wartość) | −18 292,51 zł (−25 489,60 – −12 109,48) | −18 292,51 zł (−25 489,60 – −12 109,48) |
| D5: decyzja − RULES-22 (koszt) | −563 939,13 zł (−659 116,05 – −472 746,50) | −580 768,48 zł (−679 644,66 – −488 108,48) |

Progi przesuwają się nieznacznie, a p z kalibracji izotonicznej ma schodki, więc liczba blokad i zdarzeń w kolejce się
nie zmienia. Zmienia się tylko wycena.

### Tabela 12. Strata z nadużycia według rodzaju (Q1 2026; informacyjnie, do pytania o L)

| Typ zdarzenia | Rodzaj nadużycia | Nadużycia | Średnia strata (zł) | Najmniejsza (zł) | Największa (zł) |
|---|---|---|---|---|---|
| punkty | punkty | 90 | 199,96 | 44,50 | 1 399,00 |
| zamowienie | blik | 40 | 1 390,58 | 107,95 | 7 791,80 |
| zamowienie | karta | 30 | 1 199,99 | 135,46 | 3 948,31 |
| zamowienie | raty | 25 | 7 200,00 | 617,39 | 15 798,53 |
| zwrot | zwrot | 40 | 849,24 | 49,05 | 3 035,98 |

L zamówień (2 859,19 zł) to średnia z kart, BLIK i rat, a średnia strata na ratach jest kilka razy wyższa niż na
karcie. Reguła Roberta Malinowskiego liczy L w typie zdarzenia, więc decyzja tego nie rozróżnia (pytanie 5).

## Decyzje podjęte bez właściciela

- **K dla zwrotów i operacji punktowych.** Wzór Joanny Pietrzak dotyczy zamówień, a nikt nie podał K dla innych
  typów. Decyzja używa tego samego K = 521,67 zł dla wszystkich typów, bo polecenie podaje jeden wzór, a próg K / (L + K)
  ma zależeć od typu przez L. Skutek: 19 blokad zwrotów (7 uczciwych) i 19 blokad operacji punktowych (1 uczciwa).
- **Kalibracja.** Wybrałem izotoniczną w typach, bo tak wskazała reguła zapisana przed porównaniem, choć Platt w typach
  łapie więcej w top 100 dziennie (192 wobec 189,48 nadużyć i 312 305,10 wobec 306 184,18 zł) i nie tworzy remisów.
  W decyzji kosztowej izotoniczna wypada lepiej (117 591,49 wobec 124 689,77 zł). Różnice między dwiema kalibracjami
  w typach są małe i nie mają jednego kierunku, a obie są wyraźnie lepsze od wspólnej Platta.
- **Nowa wersja zamiast zmiany v3.** Kalibracja w typach to nowy katalog `versions/v4_kalibracja_typow`. Nie zmieniłem
  `v3_lgbm_graf`, dodałem mu tylko znacznik `PRAWDOPODOBIENSTWO = True` z rozszerzenia kontraktu (`base.py`).
  `current.yaml` wskazuje `v3_lgbm_graf`, jak kazało polecenie; awans v4 zostawiam prowadzącemu.
- **Blokada poza kolejką.** Zablokowane zdarzenie nie zajmuje miejsca w kolejce 95 (w `porownanie.py` blokada zajmuje
  miejsce w top 100, bo tak działały RULES-22).
- **Remisy i dzień.** Dzień to doba czasu lokalnego. Remis w kolejce rozstrzyga wcześniejszy czas zdarzenia, potem
  `id_zdarzenia`.
- **Marża e-sklepu** to suma `marza_pln` / suma `wartosc_netto` w `sprzedaz_transakcje` z kanału `e-sklep`. Ta tabela
  obejmuje tylko członków Club, więc marża całego e-sklepu może być inna.
- **Etykiety kalibracji** to etykiety znane 2026-01-01, tak jak w symulacji wdrożenia v3. Ocena w Q1 2026 bierze
  etykiety z eksportu.
- **Koszt przy stałym zespole** liczy pensje za 3 miesiące (styczeń-marzec 2026).
- **RULES-22 tą samą miarą** liczy skuteczność 0,92 dla przejrzanych nadużyć (24,84 zamiast prawdziwych 24 odrzuceń),
  żeby porównanie z decyzją było na tej samej zasadzie.

## SQL i kod

Wszystkie liczby z tabel 1 i 4-11 odtwarzają (z katalogu głównego repozytorium, baza `glazurex.duckdb` z tabelami
`cechy_zdarzen` i `cechy_grafu`, artefakty `v3_lgbm_graf`):

```
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_kalibracja_typow.model   # artefakty v4
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_kalibracja                  # K1-K6, tabele 5-7
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_decyzja                     # D1-D10, tabele 3, 4, 8-11
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie                     # top 100 dziennie, wiersz v4
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v4_kalibracja_typow
```

Wyniki: `api/api/ai/fraud_model/evals/wyniki_c2_kalibracja.json`, `wyniki_c2_decyzja.json`, `wyniki_porownanie.json`;
tabele generowane przez kod: `tabele_c2_kalibracja.md`, `tabele_c2_decyzja.md`. Kod: kalibracje
`api/api/ai/fraud_model/kalibracja.py`, decyzja `api/api/contexts_boundaries/ryzyko_bc/decyzja.py`, parametry
`api/api/contexts_boundaries/ryzyko_bc/parametry.py`, aktywna wersja `api/api/ai/fraud_model/aktywny.py`. Testy:
`api/tests/test_decyzja_ryzyko.py`.

### Koszt przeglądu (tabela 3; `$rok` = 2025)

```sql
SELECT (SELECT sum(etat) FROM ryzyko_analitycy) AS etaty,
       count(*) FILTER (WHERE r.przegladniete) AS przeglady,
       count(DISTINCT timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE) AS dni
FROM ryzyko_zdarzenia r
WHERE year(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')) = $rok
```

### K (tabela 3; `$od` = 2026-01-01, `$do` = 2026-04-01, `$przed` = 2026-10-01; w D3: 2025-07-01, 2025-10-01, 2026-01-01)

```sql
WITH zablokowane AS (
    SELECT z.wartosc_netto
    FROM ryzyko_zdarzenia r
    JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla
    LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
    WHERE r.typ_zdarzenia = 'zamowienie' AND r.decyzja_regul = 'blokada' AND e.id_zdarzenia IS NULL
      AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
), marza AS (
    SELECT sum(marza_pln) / sum(wartosc_netto) AS marza, count(*) AS transakcje
    FROM sprzedaz_transakcje
    WHERE kanal = 'e-sklep' AND data_czas >= $od::TIMESTAMP AND data_czas < $do::TIMESTAMP
)
SELECT (SELECT count(*) FROM zablokowane) AS zablokowane_bez_etykiety,
       (SELECT avg(wartosc_netto) FROM zablokowane) AS srednia_netto,
       marza.marza, marza.transakcje
FROM marza
```

### L (tabela 3; parametry jak przy K)

```sql
SELECT r.typ_zdarzenia, count(*) AS naduzycia, avg(e.kwota_straty_pln) AS srednia_strata,
       sum(e.kwota_straty_pln) AS suma_strat
FROM ryzyko_zdarzenia r
JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
GROUP BY 1
ORDER BY 1
```

### Zdarzenia, etykiety i decyzje RULES-22 w okresie oceny (tabele 8-10)

```sql
SELECT r.id_zdarzenia, r.typ_zdarzenia, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien, timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') AS czas_lokalny
FROM ryzyko_zdarzenia r
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
ORDER BY r.id_zdarzenia
```

```sql
SELECT r.id_zdarzenia,
       timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien,
       e.id_zdarzenia IS NOT NULL AS z_etykieta,
       coalesce(e.kwota_straty_pln, 0) AS wartosc
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
ORDER BY r.id_zdarzenia
```

```sql
SELECT r.id_zdarzenia, r.decyzja_regul, r.przegladniete, r.decyzja_analityka,
       isodow(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')) = 5 AND hour(timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')) >= 18 AS piatek_wieczor
FROM ryzyko_zdarzenia r
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
```

### Strata według rodzaju nadużycia (tabela 12)

```sql
SELECT r.typ_zdarzenia, e.typ_naduzycia, count(*) AS naduzycia,
       round(avg(e.kwota_straty_pln), 2) AS srednia_strata,
       round(min(e.kwota_straty_pln), 2) AS min_strata, round(max(e.kwota_straty_pln), 2) AS max_strata
FROM ryzyko_zdarzenia r
JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01' AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01'
GROUP BY 1, 2
ORDER BY 1, 2
```

## Pytania

1. Robert Malinowski: dlaczego kolejka ma 95 zdarzeń dziennie, skoro pojemność to 100? Na co idzie pozostałe 5
   przeglądów?
2. Robert Malinowski i Joanna Pietrzak: czy nieużyty czas analityków da się przesunąć do innej pracy albo zaoszczędzić?
   Jeśli tak, warunek kosztu przeglądu zostaje (koszt całkowity 117 591,49 zł, średnio 0,63 etatu, w szczycie 1,44).
   Jeśli zespół 4 etatów zostaje bez zmian, lepsza jest pełna kolejka 95 dziennie bez tego warunku (D10:
   +18 204,57 zł zatrzymanych nadużyć na kwartał).
3. Joanna Pietrzak: jakie K przyjąć dla blokady zwrotu i operacji punktowej? Wzór z marżą zamówienia do nich nie
   pasuje. Dziś decyzja używa K zamówień.
4. Joanna Pietrzak: czy 14 000 zł za etat obejmuje narzuty pracodawcy i narzędzia?
5. Robert Malinowski: czy L dla zamówień liczyć według metody płatności? Średnia strata na ratach jest kilka razy
   wyższa niż na karcie (tabela 12), a jedno L zaniża próg blokady dla kart i zawyża go dla rat.
6. Prowadzący: czy awansować `v4_kalibracja_typow` do `current.yaml`? Wygrywa z `v3_lgbm_graf` w Brier (K5), w top 100
   dziennie (189,48 wobec 161) i w koszcie decyzji (D8). K6 pokazuje jednak, że p dla zwrotów jest za wysokie, a dla
   punktów za niskie, bo między Q3 2025 a Q1 2026 zmienił się udział nadużyć w typach (42 nadużycia punktowe
   w kalibracji, 90 w Q1 2026). Czy przeliczamy kalibrację co miesiąc?
7. Prowadzący: K i L pochodzą z Q1 2026, czyli z okresu oceny. D3 pokazuje, że wynik się nie zmienia, ale przy
   wdrożeniu powinny pochodzić z okresu sprzed wdrożenia. Czy przyjmujemy przeliczanie co kwartał z etykietami znanymi
   w dniu przeliczenia?
