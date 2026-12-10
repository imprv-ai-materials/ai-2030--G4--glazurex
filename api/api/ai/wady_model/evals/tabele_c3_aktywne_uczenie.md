# Tabele C3: active learning Wad płytek (generuje api/api/ai/wady_model/evals/c3_aktywne_uczenie.py)

### Sprawdziany

| # | Wynik | Werdykt |
|---|---|---|
| A1 | średnio 0,652 wobec 0,653: -0,001; rozrzut ziaren 0,025; ziarno 0: -0,008 (-0,036 – 0,021), 68,1% losowań ≤ 0; ziarno 1: 0,006 (-0,026 – 0,039), 36,8% losowań ≤ 0 | obalił |
| A2 | średnio 56,2% wobec 58,0%: -1,8 pp; rozrzut ziaren 2,0 pp; ziarno 0: -2,3 pp (-5,7 pp – 1,0 pp), 91,1% losowań ≤ 0; ziarno 1: -1,3 pp (-4,9 pp – 2,2 pp), 80,8% losowań ≤ 0 | obalił |
| A3 | AL − K: -6,7 pp | nie obalił |
| B1 | średnio 0,652 wobec 0,615: 0,037; rozrzut ziaren 0,011; ziarno 0: 0,039 (0,003 – 0,071), 1,4% losowań ≤ 0; ziarno 1: 0,034 (0,002 – 0,064), 2,0% losowań ≤ 0 | nie obalił |
| B2 | średnio 0,653 wobec 0,615: 0,037; rozrzut ziaren 0,025; ziarno 0: 0,046 (0,011 – 0,078), 0,5% losowań ≤ 0; ziarno 1: 0,028 (-0,001 – 0,059), 3,7% losowań ≤ 0 | nie obalił |
| H1 | nie_wiem + inna_wada: AL 4,3%; 2,3%, K 3,0%; 3,0%; różnica średnich 0,3 pp, rozrzut ziaren 2,0 pp | obalił |
| W1 | spadek macro-F1 walidacji wobec v2: v3_aktywne_uczenie -0,090; v3_aktywne_uczenie_ziarno_1 -0,074; v3_kontrola_losowa -0,107; v3_kontrola_losowa_ziarno_1 -0,009 | nie obalił |
| P1 (po wynikach) | średnio 90,4% wobec 84,2%: 6,3 pp; rozrzut ziaren 3,3 pp; ziarno 0: 5,8 pp (1,6 pp – 11,3 pp), 1,0% losowań ≤ 0; ziarno 1: 6,7 pp (1,6 pp – 11,9 pp), 0,7% losowań ≤ 0 | nie obalił |
| P2 (po wynikach) | średnio 7,0% wobec 0,3%: 6,7 pp; rozrzut ziaren 1,3 pp; ziarno 0: 5,7 pp (2,8 pp – 8,8 pp), 0,0% losowań ≤ 0; ziarno 1: 7,7 pp (4,8 pp – 10,8 pp), 0,0% losowań ≤ 0 | nie obalił |
| Z1 AL | macro-F1 ziarno 0: 0,657; ziarno 1: 0,646; różnica 0,011 | nie obalił |
| Z1 K | macro-F1 ziarno 0: 0,665; ziarno 1: 0,640; różnica 0,025 | nie obalił |

### Przepisy na test_B: średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)

| Przepis | Macro-F1 | Wady nazwane wadą | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 walidacji |
|---|---|---|---|---|---|
| v3: active learning (entropia) | 0,652 (0,657; 0,646) | 56,2% (56,7%; 55,7%) | 90,4% (91,7%; 89,2%) | 0,3% (0,7%; 0,0%) | 0,851 (0,812; 0,890) |
| v3, kontrola losowa | 0,653 (0,665; 0,640) | 58,0% (59,0%; 57,0%) | 84,2% (85,8%; 82,5%) | 7,0% (6,3%; 7,7%) | 0,827 (0,828; 0,825) |
| v2 (punkt startu) | 0,615 (0,619; 0,612) | 53,3% (53,0%; 53,7%) | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 0,769 (0,722; 0,816) |

### Czułość klas na test_B (średnio z dwóch ziaren)

| Przepis | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| v3: active learning (entropia) | 0,997 | 0,892 | 0,908 | 0,800 | 0,025 | 0,158 |
| v3, kontrola losowa | 0,930 | 0,767 | 0,867 | 0,833 | 0,075 | 0,233 |
| v2 (punkt startu) | 0,968 | 0,817 | 0,875 | 0,767 | 0,042 | 0,092 |

### Każdy model osobno na test_B

| Model | Wady nazwane wadą | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 | Macro-F1 walidacji |
|---|---|---|---|---|---|
| v3_aktywne_uczenie | 170 z 300 (56,7%) | 110 z 120 (91,7%) | 2 z 300 (0,7%) | 0,657 | 0,812 |
| v3_aktywne_uczenie_ziarno_1 | 167 z 300 (55,7%) | 107 z 120 (89,2%) | 0 z 300 (0,0%) | 0,646 | 0,890 |
| v3_kontrola_losowa | 177 z 300 (59,0%) | 103 z 120 (85,8%) | 19 z 300 (6,3%) | 0,665 | 0,828 |
| v3_kontrola_losowa_ziarno_1 | 171 z 300 (57,0%) | 99 z 120 (82,5%) | 23 z 300 (7,7%) | 0,640 | 0,825 |
| v2_augmentacja | 159 z 300 (53,0%) | 102 z 120 (85,0%) | 10 z 300 (3,3%) | 0,619 | 0,722 |
| v2_augmentacja_ziarno_1 | 161 z 300 (53,7%) | 104 z 120 (86,7%) | 9 z 300 (3,0%) | 0,612 | 0,816 |

### Rundy: wybrane zdjęcia, oceny Haliny z Label Studio i walidacja po douczaniu

| Przebieg | Runda | Linia 1 | Z pojemnika | Entropia wybranych; puli | Oceny z klasą (ok / wady) | inna_wada; nie_wiem | Podpowiedź = ocena | Zdjęcia puli w douczaniu | Macro-F1 walidacji przed → po |
|---|---|---|---|---|---|---|---|---|---|
| entropia_ziarno_0 | 1 | 86 | 53 | 1,04; 0,21 | 89 / 7 | 2; 2 | 60,0% | 96 | 0,722 → 0,777 |
| entropia_ziarno_0 | 2 | 99 | 44 | 1,00; 0,17 | 92 / 3 | 0; 5 | 57,0% | 191 | 0,777 → 0,805 |
| entropia_ziarno_0 | 3 | 25 | 48 | 0,93; 0,20 | 92 / 4 | 1; 3 | 63,0% | 287 | 0,805 → 0,812 |
| entropia_ziarno_1 | 1 | 85 | 46 | 1,20; 0,27 | 96 / 1 | 0; 3 | 64,0% | 97 | 0,816 → 0,826 |
| entropia_ziarno_1 | 2 | 98 | 43 | 1,19; 0,26 | 96 / 2 | 0; 2 | 52,0% | 195 | 0,826 → 0,799 |
| entropia_ziarno_1 | 3 | 60 | 48 | 0,79; 0,10 | 89 / 9 | 0; 2 | 69,0% | 293 | 0,799 → 0,890 |
| losowo_ziarno_0 | 1 | 41 | 56 | 0,24; 0,21 | 93 / 7 | 0; 0 | 93,0% | 100 | 0,722 → 0,775 |
| losowo_ziarno_0 | 2 | 41 | 45 | 0,26; 0,21 | 95 / 2 | 0; 3 | 85,0% | 197 | 0,775 → 0,780 |
| losowo_ziarno_0 | 3 | 43 | 54 | 0,24; 0,19 | 90 / 4 | 1; 5 | 86,0% | 291 | 0,780 → 0,828 |
| losowo_ziarno_1 | 1 | 37 | 51 | 0,30; 0,27 | 95 / 2 | 2; 1 | 92,0% | 97 | 0,816 → 0,817 |
| losowo_ziarno_1 | 2 | 37 | 62 | 0,28; 0,28 | 96 / 1 | 1; 2 | 90,0% | 194 | 0,817 → 0,825 |
| losowo_ziarno_1 | 3 | 40 | 54 | 0,20; 0,16 | 90 / 7 | 0; 3 | 90,0% | 291 | 0,825 → 0,825 |

### Oceny Haliny w przebiegach (300 zdjęć każdy)

| Przebieg | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie | inna_wada | nie_wiem |
|---|---|---|---|---|---|---|---|---|
| entropia_ziarno_0 | 273 | 5 | 0 | 0 | 4 | 5 | 3 | 10 |
| entropia_ziarno_1 | 281 | 2 | 3 | 3 | 2 | 2 | 0 | 7 |
| losowo_ziarno_0 | 278 | 2 | 1 | 3 | 5 | 2 | 1 | 8 |
| losowo_ziarno_1 | 281 | 4 | 1 | 1 | 3 | 1 | 3 | 6 |

### Kontrole techniczne i nakładanie się wyborów

| Kontrola | Wynik |
|---|---|
| pula: zdjęcia; z partii test_B; kandydaci do wyboru (w tym z linii 1) | 6 000; 1 261; 4 739 (1 972) |
| wybrane zdjęcia z partii test_B (wszystkie przebiegi) | 0 |
| entropia_ziarno_0: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| entropia_ziarno_1: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| losowo_ziarno_0: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| losowo_ziarno_1: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| wspólne zdjęcia: AL_ziarno_0_i_1 | 50 |
| wspólne zdjęcia: K_ziarno_0_i_1 | 24 |
| wspólne zdjęcia: AL_i_K_ziarno_0 | 27 |
| wspólne zdjęcia: AL_i_K_ziarno_1 | 14 |
