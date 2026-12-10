# Tabele C3: v3_al w ONNX fp32 i int8 (generuje api/api/ai/wady_model/evals/c3_edge.py)

### 1. Rozmiar pliku i czas na zdjęcie (CPU, jedno zdjęcie naraz)

| Model | Plik | Razem: mediana | Razem: p99 | Razem: maks. | Sieć: mediana | Sieć: p99 | Przygotowanie: mediana | Przygotowanie: p99 | W budżecie 300 ms (mediana i p99) |
|---|---|---|---|---|---|---|---|---|---|
| v3_al (PyTorch) | 16,27 MB | 88,3 ms | 156,0 ms | 189,7 ms | 87,2 ms | 154,8 ms | 1,1 ms | 1,8 ms | tak |
| ONNX fp32 | 16,57 MB | 10,4 ms | 21,0 ms | 30,2 ms | 8,8 ms | 19,5 ms | 1,5 ms | 3,6 ms | tak |
| ONNX int8 | 5,19 MB | 7,8 ms | 13,9 ms | 18,9 ms | 6,2 ms | 11,7 ms | 1,5 ms | 3,0 ms | tak |

### 2. Jakość: walidacja (330 zdjęć) i test_B (600 zdjęć)

| Model | Zbiór | Accuracy | Macro-F1 | Recall krytycznych | Dobre do kontrolera | Accuracy: zimne (linia 1) | Accuracy: ciepłe (linie 2, 3) |
|---|---|---|---|---|---|---|---|
| v3_al (PyTorch) | walidacja | 293 z 330 (88,8%) | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 88,4% | 89,2% |
| ONNX fp32 | walidacja | 293 z 330 (88,8%) | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 88,4% | 89,2% |
| ONNX int8 | walidacja | 174 z 330 (52,7%) | 0,388 | 55 z 61 (90,2%) | 70 z 180 (38,9%) | 52,9% | 52,5% |
| v3_al (PyTorch) | test_B | 457 z 600 (76,2%) | 0,672 | 107 z 120 (89,2%) | 20 z 300 (6,7%) | – | 76,2% |
| ONNX fp32 | test_B | 457 z 600 (76,2%) | 0,672 | 107 z 120 (89,2%) | 20 z 300 (6,7%) | – | 76,2% |
| ONNX int8 | test_B | 278 z 600 (46,3%) | 0,353 | 113 z 120 (94,2%) | 143 z 300 (47,7%) | – | 46,3% |

### 3. Int8 wobec fp32 (reguła z polecenia)

| Zbiór | Spadek accuracy | Zgubione wady krytyczne | Odzyskane wady krytyczne | Zdjęcia ze zmienioną klasą | Największa różnica P(ok) | Int8 spełnia regułę |
|---|---|---|---|---|---|---|
| walidacja | 36,06 pp | 6 (IMG-000356, IMG-000377, IMG-004496, IMG-005322, IMG-005900, IMG-008189) | 0 (–) | 140 | 0,9993 | nie |
| test_B | 29,83 pp | 5 (IMG-000822, IMG-000930, IMG-001124, IMG-002052, IMG-007686) | 11 (IMG-000142, IMG-001270, IMG-001620, IMG-002382, IMG-002907, IMG-005854, IMG-006969, IMG-007463, IMG-007466, IMG-007617, IMG-008653) | 288 | 0,9998 | nie |

### 4. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| E1 | ONNX fp32 daje na walidacji tę samą klasę co v3_al w PyTorch | klasa i p wszystkich 7 klas, 330 zdjęć walidacji, wobec zapisanych przewidywań v3_al | inna klasa choć raz albo różnica p > 1,0e-04 | inne klasy: 0 z 330; największa różnica p: 1,3e-05 | nie obalił |
| E2 | Int8 jest na walidacji tak dobry jak fp32 (reguła z polecenia) | accuracy int8 wobec fp32 i pęknięcia lub odpryski nazwane wadą przez fp32, a `ok` przez int8 | spadek > 1 pp albo ≥ 1 zgubiona wada krytyczna | spadek 36,06 pp; zgubione: 6 (IMG-000356, IMG-000377, IMG-004496, IMG-005322, IMG-005900, IMG-008189); klasa zmieniona przy 140 zdjęciach | obalił |
| E3 | Int8 działa tak samo w obu oświetleniach | spadek accuracy int8 wobec fp32 na walidacji w każdym świetle | spadek > 2 pp w którymkolwiek świetle | zimne (linia 1): 35,47 pp; ciepłe (linie 2, 3): 36,71 pp | obalił |
| E4 | Wybrany wariant (fp32) mieści się w budżecie 300 ms na zdjęcie | 500 zdjęć z taśmy, jedno naraz, 4 wątki, przygotowanie + sieć + softmax | mediana albo p99 > 300 ms | mediana 10,4 ms; p99 21,0 ms | nie obalił |
| E5 | Test_B potwierdza wniosek z walidacji (ten sam werdykt reguły) | reguła z polecenia na test_B (600 zdjęć) | inny werdykt niż na walidacji | spadek 29,83 pp; zgubione: 5; int8 spełnia regułę: nie (walidacja: nie) | nie obalił |
| E6 | ONNX fp32 daje na test_B tę samą klasę co v3_al | klasa każdego z 600 zdjęć wobec zapisanych przewidywań v3_al | inna klasa choć raz | inne klasy: 0 z 600; największa różnica p: 2,0e-05 | nie obalił |

Sprzęt pomiaru: Apple M4 (arm64, 10 rdzeni), macOS-26.6.2-arm64-arm-64bit; 4 wątki. Zdjęcia czasu wg linii: {'1': 171, '2': 173, '3': 156}.

Decyzja z walidacji: fp32; `versions/v4_onnx/model.py` WYBRANY = fp32 (zgodny).
