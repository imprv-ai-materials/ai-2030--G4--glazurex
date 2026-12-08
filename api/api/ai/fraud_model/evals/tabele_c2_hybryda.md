### Tabela 8. 30 zdarzeń z Q4 2025 z najwyższym priorytetem Isolation Forest, bez etykiety

| # | Zdarzenie | Typ | Kwota (zł) | Płatność | Dostawa | Godzina | Wiek konta (dni) | Wcześniejsze zdarzenia konta | Kwota / mediana konta | Nowe urządzenie | Zamówienia z urządzenia w 24 h | Karty w 24 h | Odmowy w 60 min | Zmiana na paczkomat | Adresy dostaw wcześniej | Reguły RULES-22 i decyzja | Co odstaje (1% skrajnych wartości uczących typu) | Wzory |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `E00843462` | operacja punktowa (opinia) | 10,00 | – | – | 1 | 5 839 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | wiek_konta_dni wysoko, godzina_cos wysoko, zamowienia_urzadzenia_24h wysoko | U1 |
| 2 | `E00758664` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 304 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 3 | `E00796884` | operacja punktowa (polecenie) | 50,00 | – | – | 8 | 4 315 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 4 | `E00761709` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 3 416 | 3 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 5 | `E00830535` | operacja punktowa (opinia) | 10,00 | – | – | 3 | 1 575 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 6 | `E00865750` | zamówienie | 70,05 | karta | paczkomat | 7 | 937 | 1 | 0,1 | tak | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 7 | `E00808242` | zamówienie | 4 453,71 | przelew | transport_paletowy | 2 | 2 016 | 25 | 36,2 | tak | 0 | 0 | 0 | nie | 1 | – → przepusc, analityk: brak | kwota_pln wysoko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko | U2 |
| 8 | `E00795370` | operacja punktowa (polecenie) | 50,00 | – | – | 8 | 83 | 4 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 9 | `E00858232` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 3 718 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 10 | `E00784252` | operacja punktowa (polecenie) | 50,00 | – | – | 20 | 2 415 | 3 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_1h wysoko, zamowienia_urzadzenia_24h wysoko | U1 |
| 11 | `E00796767` | operacja punktowa (polecenie) | 50,00 | – | – | 0 | 4 500 | 1 | – | tak | 0 | – | 0 | – | – | R07 → kolejka, analityk: zatwierdz | godzina_cos wysoko | – |
| 12 | `E00831908` | operacja punktowa (polecenie) | 50,00 | – | – | 23 | 1 837 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 13 | `E00795309` | zamówienie | 4 195,78 | karta | transport_paletowy | 7 | 1 904 | 12 | 33,6 | tak | 0 | 1 | 0 | nie | 2 | – → przepusc, analityk: brak | kwota_pln wysoko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko | U2 |
| 14 | `E00827940` | zamówienie | 12,18 | blik | paczkomat | 8 | 2 102 | 158 | 0,1 | nie | 1 | 1 | 0 | nie | 3 | – → przepusc, analityk: brak | kwota_pln nisko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, zamowienia_urzadzenia_24h wysoko, zwroty_konta_90d wysoko | U4 |
| 15 | `E00793789` | zamówienie | 47,49 | karta | paczkomat | 8 | 936 | 1 | 0,0 | nie | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | kwota_do_mediany_konta nisko, karty_konta_24h wysoko | U3 |
| 16 | `E00795902` | zamówienie | 2 225,32 | blik | transport_paletowy | 14 | 2 079 | 154 | 18,4 | tak | 0 | 0 | 0 | nie | 3 | – → przepusc, analityk: brak | wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko, zwroty_konta_90d wysoko | U2, U4 |
| 17 | `E00760195` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 2 482 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 18 | `E00860375` | zamówienie | 1 520,77 | blik | transport_paletowy | 22 | 1 338 | 21 | 17,2 | tak | 0 | 0 | 0 | nie | 1 | R03 → blokada, analityk: brak | wczesniejsze_zdarzenia_konta wysoko | U2 |
| 19 | `E00842306` | operacja punktowa (polecenie) | 50,00 | – | – | 21 | 297 | 2 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 20 | `E00868959` | zamówienie | 637,35 | blik | paczkomat | 9 | 949 | 1 | 4,6 | tak | 0 | 0 | 1 | tak | 1 | – → przepusc, analityk: brak | – | – |
| 21 | `E00786104` | operacja punktowa (polecenie) | 50,00 | – | – | 6 | 4 931 | 1 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | godzina_sin wysoko | – |
| 22 | `E00755185` | zamówienie | 145,91 | karta | paczkomat | 19 | 3 | 1 | 0,1 | nie | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 23 | `E00784715` | zamówienie | 1 970,72 | karta | transport_paletowy | 9 | 1 241 | 1 | 2,9 | tak | 0 | 2 | 1 | nie | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 24 | `E00770984` | zamówienie | 2 779,63 | karta | transport_paletowy | 8 | 263 | 1 | 80,3 | tak | 0 | 1 | 1 | nie | 1 | – → przepusc, analityk: brak | kwota_pln wysoko, kwota_do_mediany_konta wysoko | U2 |
| 25 | `E00841361` | zamówienie | 128,01 | karta | kurier | 3 | 490 | 4 | 1,0 | tak | 0 | 2 | 1 | nie | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 26 | `E00753794` | operacja punktowa (opinia) | 10,00 | – | – | 20 | 1 744 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 27 | `E00855067` | operacja punktowa (opinia) | 10,00 | – | – | 21 | 3 872 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 28 | `E00850884` | operacja punktowa (opinia) | 10,00 | – | – | 7 | 256 | 1 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 29 | `E00822203` | operacja punktowa (opinia) | 10,00 | – | – | 3 | 1 559 | 6 | 1,0 | nie | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | – |
| 30 | `E00757250` | operacja punktowa (opinia) | 10,00 | – | – | 7 | 2 474 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |

### Tabela 8a. Przegląd 30 zdarzeń według wzoru

| Wzory | Zdarzenia | Rodzaj | Kwota (zł) | Kwota / mediana konta | Decyzja RULES-22 / analityk |
|---|---|---|---|---|---|
| U1 | 12 | opinia: 9, polecenie: 3 | 10,00 – 50,00 | – | przepusc / brak: 12 |
| żaden | 7 | polecenie: 4, opinia: 2, zamowienie: 1 | 10,00 – 637,35 | 1,0 – 4,6 | przepusc / brak: 6; kolejka / zatwierdz: 1 |
| U3 | 5 | zamowienie: 5 | 47,49 – 1 970,72 | 0,0 – 2,9 | kolejka / zatwierdz: 5 |
| U2 | 4 | zamowienie: 4 | 1 520,77 – 4 453,71 | 17,2 – 80,3 | przepusc / brak: 3; blokada / brak: 1 |
| U4 | 1 | zamowienie: 1 | 12,18 | 0,1 | przepusc / brak: 1 |
| U2, U4 | 1 | zamowienie: 1 | 2 225,32 | 18,4 | przepusc / brak: 1 |

### Tabela 9. Wzory uczciwych anomalii: przegląd i powtórzenie na rozłącznym zbiorze

| # | Wzór | Przegląd (miejsca 1-30) | Powtórzenie (miejsca 31-130) | Oczekiwane wg tła typów | p (test dwumianowy) |
|---|---|---|---|---|---|
| U1 | opinia albo polecenie z urządzenia z zamówieniem w 24 h, nowe dla punktów członka | 12 z 30 | 9 z 100 (9,0%) | 0,021% | 1,3e-21 |
| U2 | duże zamówienie paletowe (kwota ≥ 10 × mediana konta) | 5 z 30 | 27 z 100 (27,0%) | 0,726% | 2,0e-34 |
| U3 | druga karta po odmowie banku (≥ 2 karty w 24 h i ≥ 1 odmowa w 60 min) | 5 z 30 | 10 z 100 (10,0%) | 0,432% | 2,8e-11 |
| U4 | konto wysyłało wcześniej na ≥ 3 różne adresy | 2 z 30 | 0 z 100 (0,0%) | 0,897% | 1,0e+00 |
| U5 | zamówienie członka z płytkami premium ≥ 50% wartości netto | 0 z 30 | 0 z 100 (0,0%) | 1,750% | 1,0e+00 |

### Tabela 10. Tło: udział wzoru wśród wszystkich zdarzeń Q4 2025 bez etykiety

| # | zamówienie | zwrot | operacja punktowa |
|---|---|---|---|
| U1 | 0,000% | 0,000% | 0,048% |
| U2 | 1,319% | 0,000% | 0,000% |
| U3 | 0,786% | 0,000% | 0,000% |
| U4 | 1,630% | 0,000% | 0,000% |
| U5 | 3,181% | 0,000% | 0,000% |

### Tabela 11. Hybryda na tle pozostałych wersji, top 100 dziennie w Q1 2026

| Wersja | Złapane nadużycia | Recall | Precyzja | Recall ważony wartością | Złapana wartość | Blokady | Uczciwe blokady |
|---|---|---|---|---|---|---|---|
| Nadużycia v2, hybryda | 66,00 z 225 | 29,3% | 0,73% | 75,8% | 245 246,28 zł | 102 | 95 |
| Nadużycia v0 (RULES-22) | 41,86 z 225 | 18,6% | 0,46% | 29,8% | 96 451,94 zł | 564 | 550 |
| Nadużycia v2, Isolation Forest | 65,00 z 225 | 28,9% | 0,72% | 75,7% | 244 910,07 zł | 0 | 0 |
| Nadużycia v2, autoenkoder | 82,00 z 225 | 36,4% | 0,91% | 74,5% | 241 211,22 zł | 0 | 0 |
| linia bazowa: percentyl kwoty w swoim typie | 126,00 z 225 | 56,0% | 1,40% | 92,8% | 300 367,38 zł | 0 | 0 |

### Tabela 12. Hybryda: blokady według reguły i kolejka, Q1 2026

| Część | Zdarzenia | Z etykietą nadużycia | Bez etykiety (przy blokadach: uczciwe blokady) | Wartość nadużyć |
|---|---|---|---|---|
| blokady R05 | 66 | 5 | 61 | 5 149,32 zł |
| blokady R14 | 36 | 2 | 34 | 4 520,17 zł |
| blokady razem (R05 lub R14) | 102 | 7 | 95 | 9 669,49 zł |
| kolejka z Isolation Forest | 8 898,00 | 59,00 | 8 839,00 | – |

### Tabela 13. Sprawdziany uczciwych anomalii (U) i hybrydy (H, T)

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| U1 | Wzór „opinia albo polecenie z urządzenia z zamówieniem w 24 h, nowe dla punktów członka” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 9 z 100 (9,0%) wobec 0,021% | nie obalił |
| U2 | Wzór „duże zamówienie paletowe (kwota ≥ 10 × mediana konta)” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 27 z 100 (27,0%) wobec 0,726% | nie obalił |
| U3 | Wzór „druga karta po odmowie banku (≥ 2 karty w 24 h i ≥ 1 odmowa w 60 min)” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 10 z 100 (10,0%) wobec 0,432% | nie obalił |
| U4 | Wzór „konto wysyłało wcześniej na ≥ 3 różne adresy” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 0 z 100 (0,0%) wobec 0,897% | obalił |
| U5 | Wzór „zamówienie członka z płytkami premium ≥ 50% wartości netto” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 0 z 100 (0,0%) wobec 1,750% | obalił |
| H1 | Blokady R05 i R14 dokładają nadużycia, których kolejka IF nie łapie | złapane hybrydy wobec v2_if | nie więcej niż v2_if | 66,00 wobec 65,00 | nie obalił |
| H2 | Blokada trafia nadużycie częściej niż miejsce w kolejce IF | odsetek nadużyć wśród blokad wobec kolejki | odsetek wśród blokad nie wyższy | 6,86% wobec 0,66% | nie obalił |
| H3 | Hybryda łapie więcej niż RULES-22 | złapane wobec v0 | nie więcej niż v0 | 66,00 wobec 41,86 | nie obalił |
| H4 | Hybryda łapie więcej niż linia kwoty | złapane wobec linii kwoty | nie więcej niż linia kwoty | 66,00 wobec 126,00 | obalił |
| T1 v2_hybryda | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | jak dla innych wersji | jak dla innych wersji | 66,000 wobec 66,00 | nie obalił |
| T2 v2_hybryda | Lepiej niż los (`porownanie.py`) | jak dla innych wersji | jak dla innych wersji | 66,00 wobec 24 | nie obalił |
