# Tabele C3: nowa wada i Wady płytek v3_al (generuje api/api/ai/wady_model/evals/c3_nowa_wada.py)

### Sprawdziany: dane

| # | Wynik | Werdykt |
|---|---|---|
| D1 | celowane 34 z 500 (6,8%); K1 0 z 100 (0,0%), p = 0,0017; K2 0 z 100 (0,0%), p = 0,0017 | nie obalił |
| D2 | różnica różnic 0,244 pp (95%: 0,227 – 0,262); 0,0% losowań ≤ 0 | nie obalił |
| D2b | pozostałe odrzuty linii 3: 0,007 pp | nie obalił |
| D3 | chi-kwadrat 1,29, p permutacji 0,7532 | nie obalił |
| D4 | sierpień 14 z 247 (5,7%), wrzesień 20 z 253 (7,9%), p = 0,8794 | nie obalił |
| D5 (po obejrzeniu zdjęć) | AUC licznika punktów na rundach 3-5 i kontrolach 0,999 (22 inna_wada, 425 ok); progi z rund 1-2: ciemniejsze o 32, wypełnienie ≥ 0,6 | nie obalił |
| L1 | 3 przykł.: recall 0,75; 5 przykł.: recall 0,88; 10 przykł.: recall 1,00; 15 przykł.: recall 1,00; 20 przykł.: recall 1,00; 26 przykł.: recall 1,00 (8 nakłuć walidacyjnych) | nie obalił |

### Odpowiedzi Haliny w zestawach (oceny odczytane z Label Studio)

| Zestaw | inna_wada | nie_wiem | odchylka_odcienia | odprysk | ok | pekniecie | plama_szkliwa | wypaczenie |
|---|---|---|---|---|---|---|---|---|
| linia 3 od 2026-08-01 (SZ-3) | 34 | 7 | 9 | 5 | 422 | 2 | 10 | 11 |
| kontrola K1: linia 3, lipiec (SZ-2) | 0 | 4 | 1 | 3 | 87 | 2 | 1 | 2 |
| kontrola K2: linie 1 i 2 od 2026-08-01 (SZ-1) | 0 | 5 | 1 | 1 | 88 | 0 | 2 | 3 |

### Wszystkie ocenione zdjęcia puli (każde raz): inna wada według linii i okresu

| linia | okres | Zdjęcia | Inna wada |
|---|---|---|---|
| 1 | od 2026-08-01 | 463 | 0 z 463 (0,0%) |
| 1 | przed 2026-08-01 | 173 | 0 z 173 (0,0%) |
| 2 | od 2026-08-01 | 136 | 0 z 136 (0,0%) |
| 2 | przed 2026-08-01 | 121 | 0 z 121 (0,0%) |
| 3 | od 2026-08-01 | 579 | 38 z 579 (6,6%) |
| 3 | przed 2026-08-01 | 203 | 0 z 203 (0,0%) |

### Wszystkie ocenione zdjęcia puli: inna wada według dostawcy szkliwa (erp_partie)

| dostawca_szkliwa | Zdjęcia | Inna wada |
|---|---|---|
| SZ-1 | 893 | 0 z 893 (0,0%) |
| SZ-2 | 204 | 0 z 204 (0,0%) |
| SZ-3 | 578 | 38 z 578 (6,6%) |

### Rundy celowane: według formatu

| format | Zdjęcia | Inna wada |
|---|---|---|
| 20x120 | 67 | 4 z 67 (6,0%) |
| 30x60 | 125 | 10 z 125 (8,0%) |
| 60x120 | 115 | 5 z 115 (4,3%) |
| 60x60 | 193 | 15 z 193 (7,8%) |

### Rundy celowane: według miesiąca

| miesiac | Zdjęcia | Inna wada |
|---|---|---|
| 2026-08 | 247 | 14 z 247 (5,7%) |
| 2026-09 | 253 | 20 z 253 (7,9%) |

### Rundy celowane: według zmiany

| zmiana | Zdjęcia | Inna wada |
|---|---|---|
| A | 168 | 11 z 168 (6,5%) |
| B | 162 | 10 z 162 (6,2%) |
| C | 170 | 13 z 170 (7,6%) |

### Rundy celowane: według kolekcji (D3)

| Kolekcja | Zdjęcia | Inna wada |
|---|---|---|
| Carrara | 160 | 13 z 160 (8,1%) |
| Dąb Natura | 106 | 5 z 106 (4,7%) |
| Mono Biały | 122 | 9 z 122 (7,4%) |
| Terra | 112 | 7 z 112 (6,2%) |

### MES: odrzuty na sortowni według miesiąca (% płytek)

| Linia | Miesiąc | Płytek | Plama | Pozostałe wady |
|---|---|---|---|---|
| 1 | 2026-04 | 1 047 893 | 0,695 | 2,775 |
| 1 | 2026-05 | 1 082 493 | 0,708 | 2,791 |
| 1 | 2026-06 | 1 047 501 | 0,695 | 2,768 |
| 1 | 2026-07 | 1 082 540 | 0,701 | 2,770 |
| 1 | 2026-08 | 1 082 738 | 0,699 | 2,769 |
| 1 | 2026-09 | 1 047 617 | 0,685 | 2,781 |
| 2 | 2026-04 | 1 047 239 | 0,699 | 2,740 |
| 2 | 2026-05 | 1 082 263 | 0,696 | 2,796 |
| 2 | 2026-06 | 1 047 760 | 0,693 | 2,772 |
| 2 | 2026-07 | 1 082 945 | 0,686 | 2,772 |
| 2 | 2026-08 | 1 082 635 | 0,714 | 2,794 |
| 2 | 2026-09 | 1 047 901 | 0,690 | 2,805 |
| 3 | 2026-04 | 1 047 619 | 0,705 | 2,751 |
| 3 | 2026-05 | 1 082 556 | 0,690 | 2,790 |
| 3 | 2026-06 | 1 047 744 | 0,684 | 2,781 |
| 3 | 2026-07 | 1 082 356 | 0,691 | 2,770 |
| 3 | 2026-08 | 1 082 435 | 0,943 | 2,791 |
| 3 | 2026-09 | 1 047 663 | 0,932 | 2,770 |

### MES: średni dzienny odsetek odrzutów, kwiecień-lipiec wobec sierpnia-września 2026 (D2)

| Linia | Plama przed | Plama po | Pozostałe przed | Pozostałe po |
|---|---|---|---|---|
| 1 | 0,700 | 0,692 | 2,776 | 2,775 |
| 2 | 0,693 | 0,702 | 2,770 | 2,799 |
| 3 | 0,693 | 0,937 | 2,773 | 2,780 |

### D5: licznik drobnych ciemnych punktów według odpowiedzi Haliny (rundy celowane i kontrolne)

| Odpowiedź | Zdjęcia | Mediana | Min | Max |
|---|---|---|---|---|
| inna_wada | 34 | 20,5 | 5 | 36 |
| nie_wiem | 16 | 0,0 | 0 | 3 |
| odchylka_odcienia | 11 | 0,0 | 0 | 3 |
| odprysk | 9 | 0,0 | 0 | 1 |
| ok | 597 | 0,0 | 0 | 7 |
| pekniecie | 4 | 3,0 | 2 | 6 |
| plama_szkliwa | 13 | 0,0 | 0 | 6 |
| wypaczenie | 16 | 0,0 | 0 | 2 |

### D5: dobre płytki według kolekcji

| Kolekcja | Mediana | Max |
|---|---|---|
| Beton Loft | 0,0 | 6 |
| Carrara | 0,0 | 7 |
| Dąb Natura | 0,0 | 6 |
| Grafit | 0,0 | 0 |
| Mono Biały | 0,0 | 1 |
| Terra | 0,0 | 1 |

### D5: zdjęcia bez odpowiedzi „inna wada” z liczbą punktów ≥ najmniejszej wśród nakłuć z rund 1-2

| Odpowiedź Haliny | Zdjęcia |
|---|---|
| ok | 6 |
| pekniecie | 1 |
| plama_szkliwa | 1 |

### L1: sonda liniowa na zamrożonej sieci v3 (50 losowań na liczbę przykładów)

| Przykłady nakłucia | Recall na partiach walidacyjnych (mediana) | Kwartyle | Pozostałe zdjęcia walidacji nazwane nakłuciem (mediana) |
|---|---|---|---|
| 3 | 0,750 | 0,625 – 0,875 | 0,0% |
| 5 | 0,875 | 0,875 – 1,000 | 0,0% |
| 10 | 1,000 | 1,000 – 1,000 | 0,0% |
| 15 | 1,000 | 1,000 – 1,000 | 0,0% |
| 20 | 1,000 | 1,000 – 1,000 | 0,0% |
| 26 | 1,000 | – | 0,0% |

### Dane uczenia a partie zbiorów testowych

| Co | Liczba |
|---|---|
| nakłucia do uczenia v3_al (z nich z partii test_B) | 26 (14) |
| nakłucia na partiach walidacyjnych | 8 |
| model startowy, ziarno 0: zdjęcia puli w douczaniu (z partii test_nowa) | 287 (7) |
| model startowy, ziarno 1: zdjęcia puli w douczaniu (z partii test_nowa) | 293 (2) |

### Sprawdziany: model

| # | Wynik | Werdykt |
|---|---|---|
| V1 | recall nakłucia na partiach walidacyjnych (8 nakłuć): ziarno 0: 1,000; ziarno 1: 1,000 | nie obalił |
| N1 | nakłucia test_nowa nazwane nakłuciem: ziarno 0: 100,0%; ziarno 1: 96,7%; średnio 98,3% | nie obalił |
| N2 | nakłucia nazwane wadą, v3_al − start: średnio 98,3 pp; ziarno 0: 100,0 pp, 0,0% losowań ≤ 0; ziarno 1: 96,7 pp, 0,0% losowań ≤ 0 | nie obalił |
| N3 | dobre płytki test_nowa nazwane wadą, v3_al − start: 5,0 pp | nie obalił |
| S1 | macro-F1 6 klas na test_B, start − v3_al: -0,008 | nie obalił |
| S2 | spadek czułości (pp): ok 3,5; pęknięcie 5,0; odprysk 7,5; plama szkliwa -4,2; odchyłka odcienia -0,8; wypaczenie -10,0 | nie obalił |
| S3 | ok do kontrolera na test_B, v3_al − start: 3,5 pp; przewidziane nakłuciem: ziarno 0: 0; ziarno 1: 0 | obalił |
| S4 | spadek macro-F1 walidacji: ziarno 0: -0,048; ziarno 1: 0,039 | nie obalił |
| Z1 | różnica recall nakłucia między ziarnami 0,033 | nie obalił |

### Modele na test_nowa (30 nakłuć, 30 dobrych płytek z linii 3)

| Model | Nakłucia nazwane nakłuciem | Nakłucia nazwane wadą | Klasy nadane nakłuciom | Dobre płytki nazwane wadą | Dobre płytki nazwane nakłuciem |
|---|---|---|---|---|---|
| v3_aktywne_uczenie | 0 z 30 (0,0%) | 0 z 30 (0,0%) | ok 30 | 0 z 30 (0,0%) | 0 z 30 (0,0%) |
| v3_al | 30 z 30 (100,0%) | 30 z 30 (100,0%) | naklucie_szkliwa 30 | 3 z 30 (10,0%) | 0 z 30 (0,0%) |
| v3_aktywne_uczenie_ziarno_1 | 0 z 30 (0,0%) | 0 z 30 (0,0%) | ok 30 | 0 z 30 (0,0%) | 0 z 30 (0,0%) |
| v3_al_ziarno_1 | 29 z 30 (96,7%) | 29 z 30 (96,7%) | naklucie_szkliwa 29, ok 1 | 0 z 30 (0,0%) | 0 z 30 (0,0%) |

### Modele na test_B (stare klasy) i walidacji

| Model | Macro-F1 (6 klas) | Wady nazwane wadą | Ok do kontrolera | Przewidziane nakłuciem | Macro-F1 walidacji |
|---|---|---|---|---|---|
| v3_aktywne_uczenie | 0,657 | 56,7% | 0,7% | 0 | 0,812 |
| v3_al | 0,672 | 60,0% | 6,7% | 0 | 0,860 |
| v3_aktywne_uczenie_ziarno_1 | 0,646 | 55,7% | 0,0% | 0 | 0,890 |
| v3_al_ziarno_1 | 0,648 | 53,7% | 1,0% | 0 | 0,851 |

### Czułość starych klas na test_B

| Model | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| v3_aktywne_uczenie | 0,993 | 0,917 | 0,917 | 0,817 | 0,017 | 0,167 |
| v3_al | 0,933 | 0,850 | 0,917 | 0,850 | 0,033 | 0,300 |
| v3_aktywne_uczenie_ziarno_1 | 1,000 | 0,867 | 0,900 | 0,783 | 0,033 | 0,150 |
| v3_al_ziarno_1 | 0,990 | 0,833 | 0,750 | 0,833 | 0,033 | 0,217 |

### Douczanie v3_al: walidacja po epokach (wspólna 330 zdjęć i nowa klasa)

| Ziarno | Epoka | Faza | Macro-F1 walidacji | Recall nakłucia | Pozostałe nazwane nakłuciem |
|---|---|---|---|---|---|
| 0 | 0 | start (nowy wiersz głowicy) | 0,812 | 0,000 | 0,0% |
| 0 | 1 | glowica | 0,817 | 1,000 | 0,0% |
| 0 | 2 | glowica | 0,824 | 1,000 | 0,0% |
| 0 | 3 | glowica | 0,813 | 1,000 | 0,0% |
| 0 | 4 | cala_siec | 0,839 | 1,000 | 0,0% |
| 0 | 5 | cala_siec | 0,822 | 1,000 | 0,0% |
| 0 | 6 | cala_siec | 0,860 | 1,000 | 0,0% |
| 1 | 0 | start (nowy wiersz głowicy) | 0,890 | 0,000 | 0,0% |
| 1 | 1 | glowica | 0,862 | 0,875 | 0,0% |
| 1 | 2 | glowica | 0,855 | 1,000 | 0,0% |
| 1 | 3 | glowica | 0,850 | 1,000 | 0,0% |
| 1 | 4 | cala_siec | 0,822 | 1,000 | 0,0% |
| 1 | 5 | cala_siec | 0,825 | 1,000 | 0,0% |
| 1 | 6 | cala_siec | 0,851 | 1,000 | 0,0% |

### Dane douczania v3_al

| Ziarno | Część ucząca treningu | Pula: stare klasy | Pula: nakłucia | Partie walidacyjne nakłucia | Walidacja nowej klasy |
|---|---|---|---|---|---|
| 0 | 1870 | 673 | 26 | 8 | naklucie_szkliwa 8, ok 26, plama_szkliwa 1, wypaczenie 1 |
| 1 | 1870 | 688 | 26 | 8 | naklucie_szkliwa 8, ok 26, plama_szkliwa 1, wypaczenie 1 |
