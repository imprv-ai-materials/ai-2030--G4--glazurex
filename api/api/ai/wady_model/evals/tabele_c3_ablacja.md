# Tabele C3: ablacja Wad płytek v2 (generuje api/api/ai/wady_model/evals/c3_ablacja.py)

### Ablacja na test_B: średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)

| Etap | Co dochodzi | Wady nazwane wadą | Zmiana wobec poprzedniego etapu (pp) | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 | Czułość: odchyłka odcienia; wypaczenie | Wkład potwierdzony (E) |
|---|---|---|---|---|---|---|---|---|
| 0 | v1: bez normalizacji i bez augmentacji | 37,7% (36,3%; 39,0%) | – | 66,7% (64,2%; 69,2%) | 0,7% (0,7%; 0,7%) | 0,511 (0,501; 0,521) | 0,050; 0,000 | – |
| 1 | sama normalizacja kartą szarości | 36,3% (38,0%; 34,7%) | -1,3 | 65,4% (70,0%; 60,8%) | 0,2% (0,0%; 0,3%) | 0,497 (0,515; 0,479) | 0,025; 0,000 | obalił |
| 2 | + podmiana taśmy wokół płytki | 43,5% (45,3%; 41,7%) | 7,2 | 71,7% (75,8%; 67,5%) | 1,7% (2,0%; 1,3%) | 0,557 (0,572; 0,543) | 0,008; 0,067 | nie obalił |
| 3 | + temperatura barwowa i jasność | 47,2% (48,3%; 46,0%) | 3,7 | 78,8% (80,8%; 76,7%) | 3,3% (1,3%; 5,3%) | 0,577 (0,593; 0,560) | 0,000; 0,100 | obalił |
| 4 | + balans linii w próbkowaniu | 47,0% (49,7%; 44,3%) | -0,2 | 76,2% (77,5%; 75,0%) | 2,0% (3,7%; 0,3%) | 0,574 (0,590; 0,558) | 0,008; 0,083 | obalił |
| 5 | + odbicie, perspektywa i szum (pełna v2) | 53,3% (53,0%; 53,7%) | 6,3 | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 0,615 (0,619; 0,612) | 0,042; 0,092 | nie obalił |

### Sprawdziany ablacji

| # | Wynik | Werdykt |
|---|---|---|
| E1 | {"pary": {"0": {"roznica": 0.016666666666666663, "przedzial_95": [-0.013651877133105783, 0.04828424329501914], "odsetek_losowan_bez_wzrostu": 0.153}, "1": {"roznica": -0.043333333333333335, "przedzial_95": [-0.07721176223014459, -0.009800759013282754], "odsetek_losowan_bez_wzrostu": 0.997}}} | obalił |
| J1 | {"zmiana_macro_f1": -0.013506125392807822} | nie obalił |
| K1 | {"zmiana_pp": -0.5} | nie obalił |
| E2 | {"pary": {"0": {"roznica": 0.0733333333333333, "przedzial_95": [0.036386260906128474, 0.11112938596491226], "odsetek_losowan_bez_wzrostu": 0.0}, "1": {"roznica": 0.07, "przedzial_95": [0.029311217229056653, 0.11502519046448757], "odsetek_losowan_bez_wzrostu": 0.0}}} | nie obalił |
| J2 | {"zmiana_macro_f1": 0.06018886712623328} | nie obalił |
| K2 | {"zmiana_pp": 1.5} | nie obalił |
| E3 | {"pary": {"0": {"roznica": 0.030000000000000027, "przedzial_95": [-0.003571202781729104, 0.06441965169206414], "odsetek_losowan_bez_wzrostu": 0.057}, "1": {"roznica": 0.043333333333333335, "przedzial_95": [0.010065436241610725, 0.07849829351535836], "odsetek_losowan_bez_wzrostu": 0.006}}} | obalił |
| J3 | {"zmiana_macro_f1": 0.019255685783628573} | nie obalił |
| K3 | {"zmiana_pp": 1.6666666666666667} | nie obalił |
| E4 | {"pary": {"0": {"roznica": 0.013333333333333308, "przedzial_95": [-0.028941240535214234, 0.05405863490609253], "odsetek_losowan_bez_wzrostu": 0.271}, "1": {"roznica": -0.016666666666666663, "przedzial_95": [-0.04823262002439291, 0.012034292356872936], "odsetek_losowan_bez_wzrostu": 0.898}}} | obalił |
| J4 | {"zmiana_macro_f1": -0.0023880205575763647} | nie obalił |
| K4 | {"zmiana_pp": -1.3333333333333333} | nie obalił |
| E5 | {"pary": {"0": {"roznica": 0.03333333333333338, "przedzial_95": [0.0, 0.06897093905877252], "odsetek_losowan_bez_wzrostu": 0.028}, "1": {"roznica": 0.09333333333333327, "przedzial_95": [0.05431803408926768, 0.1339929595999474], "odsetek_losowan_bez_wzrostu": 0.0}}} | nie obalił |
| J5 | {"zmiana_macro_f1": 0.04122534073236217} | nie obalił |
| K5 | {"zmiana_pp": 1.1666666666666663} | nie obalił |
| Z0 | {"macro_f1": [0.500635258216866, 0.5206379207586838], "roznica": 0.020002662541817706} | nie obalił |
| Z1 | {"macro_f1": [0.5148703879942705, 0.4793905401956636], "roznica": -0.03547984779860697} | nie obalił |
| Z2 | {"macro_f1": [0.5718597944140648, 0.542778868028336], "roznica": -0.02908092638572879} | nie obalił |
| Z3 | {"macro_f1": [0.5927224881792167, 0.5604275458304412], "roznica": -0.0322949423487755} | nie obalił |
| Z4 | {"macro_f1": [0.5900462315644822, 0.5583277613300229], "roznica": -0.031718470234459284} | nie obalił |
| Z5 | {"macro_f1": [0.6187225272824184, 0.6121021470768111], "roznica": -0.00662038020560729} | nie obalił |

### Każdy model osobno: test_B i walidacja

| Etap | Ziarno | test_B: wady nazwane wadą | test_B: krytyczne nazwane wadą | test_B: ok do kontrolera | test_B: macro-F1 | test_B: AUC wada / ok | walidacja: macro-F1 | walidacja: wady nazwane wadą, zimne; ciepłe |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 109 z 300 (36,3%) | 64,2% | 0,7% | 0,501 | 0,772 | 0,807 | 82,7%; 34,8% |
| 0 | 1 | 117 z 300 (39,0%) | 69,2% | 0,7% | 0,521 | 0,780 | 0,767 | 74,8%; 39,1% |
| 1 | 0 | 114 z 300 (38,0%) | 70,0% | 0,0% | 0,515 | 0,754 | 0,741 | 77,2%; 34,8% |
| 1 | 1 | 104 z 300 (34,7%) | 60,8% | 0,3% | 0,479 | 0,763 | 0,775 | 75,6%; 34,8% |
| 2 | 0 | 136 z 300 (45,3%) | 75,8% | 2,0% | 0,572 | 0,773 | 0,837 | 88,2%; 43,5% |
| 2 | 1 | 125 z 300 (41,7%) | 67,5% | 1,3% | 0,543 | 0,776 | 0,818 | 79,5%; 47,8% |
| 3 | 0 | 145 z 300 (48,3%) | 80,8% | 1,3% | 0,593 | 0,786 | 0,797 | 83,5%; 47,8% |
| 3 | 1 | 138 z 300 (46,0%) | 76,7% | 5,3% | 0,560 | 0,778 | 0,805 | 78,7%; 39,1% |
| 4 | 0 | 149 z 300 (49,7%) | 77,5% | 3,7% | 0,590 | 0,795 | 0,782 | 81,9%; 47,8% |
| 4 | 1 | 133 z 300 (44,3%) | 75,0% | 0,3% | 0,558 | 0,786 | 0,784 | 79,5%; 43,5% |
| 5 | 0 | 159 z 300 (53,0%) | 85,0% | 3,3% | 0,619 | 0,793 | 0,722 | 67,7%; 56,5% |
| 5 | 1 | 161 z 300 (53,7%) | 86,7% | 3,0% | 0,612 | 0,803 | 0,816 | 77,2%; 60,9% |

### Czułość klas na test_B (średnio z dwóch ziaren)

| Etap | ok | pekniecie | odprysk | plama_szkliwa | odchylka_odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| 0 | 0,993 | 0,592 | 0,700 | 0,500 | 0,050 | 0,000 |
| 1 | 0,998 | 0,583 | 0,692 | 0,475 | 0,025 | 0,000 |
| 2 | 0,983 | 0,658 | 0,750 | 0,650 | 0,008 | 0,067 |
| 3 | 0,967 | 0,700 | 0,850 | 0,650 | 0,000 | 0,100 |
| 4 | 0,980 | 0,708 | 0,775 | 0,708 | 0,008 | 0,083 |
| 5 | 0,968 | 0,817 | 0,875 | 0,767 | 0,042 | 0,092 |

### Bootstrap par: zmiana odsetka wad nazwanych wadą wobec poprzedniego etapu

| Etap | Ziarno | Zmiana | Przedział 95% | Losowania bez wzrostu |
|---|---|---|---|---|
| 1 | 0 | 0,017 | -0,014 – 0,048 | 15,3% |
| 1 | 1 | -0,043 | -0,077 – -0,010 | 99,7% |
| 2 | 0 | 0,073 | 0,036 – 0,111 | 0,0% |
| 2 | 1 | 0,070 | 0,029 – 0,115 | 0,0% |
| 3 | 0 | 0,030 | -0,004 – 0,064 | 5,7% |
| 3 | 1 | 0,043 | 0,010 – 0,078 | 0,6% |
| 4 | 0 | 0,013 | -0,029 – 0,054 | 27,1% |
| 4 | 1 | -0,017 | -0,048 – 0,012 | 89,8% |
| 5 | 0 | 0,033 | 0,000 – 0,069 | 2,8% |
| 5 | 1 | 0,093 | 0,054 – 0,134 | 0,0% |
