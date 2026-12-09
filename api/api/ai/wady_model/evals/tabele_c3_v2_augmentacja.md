# Tabele C3: Wady płytek v2 (generuje api/api/ai/wady_model/evals/c3_v2_augmentacja.py)

### Sprawdziany (A0-A6, P1-P4, L1v2, L2v2)

| # | Wynik | Werdykt |
|---|---|---|
| A0 | {"klasy": [{"klasa": "ok", "linia_1": 10330, "linie_2_3": 10140, "udzial": 0.5046409379579873}, {"klasa": "pekniecie", "linia_1": 1681, "linie_2_3": 1770, "udzial": 0.48710518690234716}, {"klasa": "odprysk", "linia_1": 1637, "linie_2_3": 1708, "udzial": 0.48938714499252617}, {"klasa": "plama_szkliwa", "linia_1": 1767, "linie_2_3": 1697, "udzial": 0.5101039260969977}, {"klasa": "odchylka_odcienia", "linia_1": 1629, "linie_2_3": 1647, "udzial": 0.49725274725274726}, {"klasa": "wypaczenie", "linia_1": 1736, "linie_2_3": 1658, "udzial": 0.5114908662345315}], "oczekiwany": {"odchylka_odcienia": 0.49999999999999994, "odprysk": 0.5, "ok": 0.5000000000000001, "pekniecie": 0.5000000000000001, "plama_szkliwa": 0.5, "wypaczenie": 0.5}} | nie obalił |
| A1 | {"macro_f1": 0.7217321796890647, "macro_f1_zawsze_ok": 0.11764705882352942} | nie obalił |
| A2 | {"zimne": {"trafione": 86, "zdjecia": 127, "wartosc": 0.6771653543307087}, "cieple": {"trafione": 13, "zdjecia": 23, "wartosc": 0.5652173913043478}, "roznica_pp": 11.194796302636089} | nie obalił |
| A3 | {"zimne": {"trafione": 3, "zdjecia": 45, "wartosc": 0.06666666666666667}, "cieple": {"trafione": 4, "zdjecia": 135, "wartosc": 0.02962962962962963}, "roznica_pp": 3.7037037037037033} | nie obalił |
| A4 | {"podmienione": 330, "zdjecia": 330, "wersje": {"v2_augmentacja": {"zmiany": {"trafione": 29, "zdjecia": 330, "wartosc": 0.08787878787878788}, "zmiany_w_swietle": {"zimne (linia 1)": {"trafione": 18, "zdjecia": 172, "wartosc": 0.10465116279069768}, "ciepłe (linie 2, 3)": {"trafione": 11, "zdjecia": 158, "wartosc": 0.06962025316455696}}, "wada_na_ok": 14, "ok_na_wade": 15}, "v1_transfer": {"zmiany": {"trafione": 181, "zdjecia": 330, "wartosc": 0.5484848484848485}, "zmiany_w_swietle": {"zimne (linia 1)": {"trafione": 59, "zdjecia": 172, "wartosc": 0.3430232558139535}, "ciepłe (linie 2, 3)": {"trafione": 122, "zdjecia": 158, "wartosc": 0.7721518987341772}}, "wada_na_ok": 21, "ok_na_wade": 160}}} | nie obalił |
| A5 | {"macro_f1_ziarno_0": 0.7217321796890647, "macro_f1_ziarno_1": 0.815594724474809, "roznica": 0.0938625447857443} | obalił |
| A6 | {"macro_f1_v2": 0.7217321796890647, "macro_f1_v1": 0.8070920476461189, "roznica": -0.08535986795705419} | obalił |
| P1 | {"roznica": 0.16666666666666669, "przedzial_95": [0.12237098709870983, 0.2094950818165104], "odsetek_losowan_v2_nie_lepsza": 0.0} | nie obalił |
| P2 | {"roznica": 0.11808726906555234, "przedzial_95": [0.0789998563984212, 0.156537687921905], "odsetek_losowan_v2_nie_lepsza": 0.0} | nie obalił |
| P3 | {"roznica": -0.06086958741473547, "przedzial_95": [-0.11242700024092507, -0.00882853007486211], "odsetek_losowan_v2_nie_lepsza": 0.992} | obalił |
| P4 | {"test_A_pp": -6.25, "test_B_pp": 2.6666666666666665} | nie obalił |
| L1v2 | {"roznica_wady_pp": 9.999999999999998, "roznica_kontroler_pp": 0.0} | nie obalił |
| L2v2 | {"roznica_wady_pp": 5.713903385521213, "roznica_kontroler_pp": 4.226918798665183} | nie obalił |

### v2 i v1: walidacja, test_A i test_B

| Wersja | Zbiór | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|
| `v2_augmentacja` | walidacja | 0,821 | 0,722 | 60 z 61 (98,4%) | 7 z 180 (3,9%) | 0,900 |
| `v1_transfer` | walidacja | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 0,939 |
| `v2_augmentacja`, ziarno 1 | walidacja | 0,873 | 0,816 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | – |
| `v2_augmentacja` | test_A | 0,818 | 0,711 | 75 z 80 (93,8%) | 3 z 240 (1,2%) | 0,904 |
| `v1_transfer` | test_A | 0,820 | 0,772 | 73 z 80 (91,2%) | 18 z 240 (7,5%) | 0,931 |
| `v2_augmentacja` | test_B | 0,742 | 0,619 | 102 z 120 (85,0%) | 10 z 300 (3,3%) | 0,793 |
| `v1_transfer` | test_B | 0,675 | 0,501 | 77 z 120 (64,2%) | 2 z 300 (0,7%) | 0,772 |

### Według światła

| Wersja | Zbiór | Światło | Zdjęcia | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| `v2_augmentacja` | walidacja | zimne (linia 1) | 172 | 86 z 127 (67,7%) | 50 z 51 (98,0%) | 3 z 45 (6,7%) |
| `v2_augmentacja` | walidacja | ciepłe (linie 2, 3) | 158 | 13 z 23 (56,5%) | 10 z 10 (100,0%) | 4 z 135 (3,0%) |
| `v1_transfer` | walidacja | zimne (linia 1) | 172 | 105 z 127 (82,7%) | 48 z 51 (94,1%) | 7 z 45 (15,6%) |
| `v1_transfer` | walidacja | ciepłe (linie 2, 3) | 158 | 8 z 23 (34,8%) | 6 z 10 (60,0%) | 1 z 135 (0,7%) |
| `v2_augmentacja` | test_A | zimne (linia 1) | 230 | 109 z 170 (64,1%) | 63 z 68 (92,6%) | 3 z 60 (5,0%) |
| `v2_augmentacja` | test_A | ciepłe (linie 2, 3) | 210 | 17 z 30 (56,7%) | 12 z 12 (100,0%) | 0 z 180 (0,0%) |
| `v1_transfer` | test_A | zimne (linia 1) | 230 | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) |
| `v1_transfer` | test_A | ciepłe (linie 2, 3) | 210 | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 z 180 (1,1%) |
| `v2_augmentacja` | test_B | ciepłe (linie 2, 3) | 600 | 159 z 300 (53,0%) | 102 z 120 (85,0%) | 10 z 300 (3,3%) |
| `v1_transfer` | test_B | ciepłe (linie 2, 3) | 600 | 109 z 300 (36,3%) | 77 z 120 (64,2%) | 2 z 300 (0,7%) |

### Czułość klas

| Klasa | walidacja: v2_augmentacja | walidacja: v1_transfer | test_A: v2_augmentacja | test_A: v1_transfer | test_B: v2_augmentacja | test_B: v1_transfer |
|---|---|---|---|---|---|---|
| ok | 0,961 | 0,956 | 0,988 | 0,925 | 0,967 | 0,993 |
| pekniecie | 0,968 | 0,774 | 0,850 | 0,750 | 0,800 | 0,550 |
| odprysk | 1,000 | 0,933 | 0,975 | 0,925 | 0,883 | 0,700 |
| plama_szkliwa | 0,966 | 0,862 | 0,900 | 0,775 | 0,733 | 0,500 |
| odchylka_odcienia | 0,100 | 0,500 | 0,175 | 0,475 | 0,017 | 0,033 |
| wypaczenie | 0,233 | 0,533 | 0,175 | 0,550 | 0,150 | 0,000 |

### Walidacja: macierz pomyłek `v2_augmentacja`

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 173 | 0 | 0 | 0 | 4 | 3 |
| pekniecie | 1 | 30 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 30 | 0 | 0 | 0 |
| plama_szkliwa | 1 | 0 | 0 | 28 | 0 | 0 |
| odchylka_odcienia | 27 | 0 | 0 | 0 | 3 | 0 |
| wypaczenie | 22 | 0 | 0 | 0 | 1 | 7 |

### test_A: macierz pomyłek `v2_augmentacja`

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 237 | 0 | 0 | 0 | 2 | 1 |
| pekniecie | 5 | 34 | 0 | 0 | 1 | 0 |
| odprysk | 0 | 1 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 4 | 0 | 0 | 36 | 0 | 0 |
| odchylka_odcienia | 33 | 0 | 0 | 0 | 7 | 0 |
| wypaczenie | 32 | 0 | 0 | 0 | 1 | 7 |

### test_A: według linii

| Wersja | Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|---|---|
| `v2_augmentacja` | 1 | 230 | 70,9% | 0,682 | 109 z 170 (64,1%) | 63 z 68 (92,6%) | 3 z 60 (5,0%) | 0,852 (0,803–0,895) |
| `v2_augmentacja` | 2 | 99 | 91,9% | 0,746 | 12 z 20 (60,0%) | 8 z 8 (100,0%) | 0 z 79 (0,0%) | 0,892 (0,809–0,963) |
| `v2_augmentacja` | 3 | 111 | 95,5% | 0,729 | 5 z 10 (50,0%) | 4 z 4 (100,0%) | 0 z 101 (0,0%) | 0,822 (0,660–0,970) |
| `v1_transfer` | 1 | 230 | 74,8% | 0,766 | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) | 0,875 (0,828–0,914) |
| `v1_transfer` | 2 | 99 | 84,8% | 0,495 | 8 z 20 (40,0%) | 7 z 8 (87,5%) | 2 z 79 (2,5%) | 0,737 (0,581–0,880) |
| `v1_transfer` | 3 | 111 | 94,6% | 0,661 | 4 z 10 (40,0%) | 3 z 4 (75,0%) | 0 z 101 (0,0%) | 0,940 (0,873–0,988) |

### test_A: czułość klas według linii `v2_augmentacja`

| Klasa | linia 1 | linia 2 | linia 3 |
|---|---|---|---|
| ok | 0,950 (z 60) | 1,000 (z 79) | 1,000 (z 101) |
| pekniecie | 0,824 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| odprysk | 0,971 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| plama_szkliwa | 0,941 (z 34) | 0,750 (z 4) | 0,500 (z 2) |
| odchylka_odcienia | 0,176 (z 34) | 0,500 (z 2) | 0,000 (z 4) |
| wypaczenie | 0,206 (z 34) | 0,000 (z 6) | – |

### test_A: v2 − v1 na tych samych zdjęciach (bootstrap par)

| Miara | Różnica v2 − v1 | Przedział 95% | Losowania bez przewagi v2 |
|---|---|---|---|
| wady_nazwane_wada | -0,130 | -0,195–-0,067 | 100,0% |
| macro_f1 | -0,061 | -0,112–-0,009 | 99,2% |
| ok_do_kontrolera | -0,062 | -0,101–-0,029 | 0,0% |

### test_B: macierz pomyłek `v2_augmentacja`

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 290 | 0 | 0 | 1 | 2 | 7 |
| pekniecie | 12 | 48 | 0 | 0 | 0 | 0 |
| odprysk | 6 | 1 | 53 | 0 | 0 | 0 |
| plama_szkliwa | 16 | 0 | 0 | 44 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 1 | 2 |
| wypaczenie | 50 | 0 | 0 | 0 | 1 | 9 |

### test_B: według linii

| Wersja | Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|---|---|
| `v2_augmentacja` | 2 | 286 | 74,5% | 0,611 | 79 z 141 (56,0%) | 50 z 57 (87,7%) | 8 z 145 (5,5%) | 0,792 (0,736–0,840) |
| `v2_augmentacja` | 3 | 314 | 73,9% | 0,623 | 80 z 159 (50,3%) | 52 z 63 (82,5%) | 2 z 155 (1,3%) | 0,795 (0,741–0,848) |
| `v1_transfer` | 2 | 286 | 68,5% | 0,495 | 54 z 141 (38,3%) | 38 z 57 (66,7%) | 2 z 145 (1,4%) | 0,783 (0,725–0,832) |
| `v1_transfer` | 3 | 314 | 66,6% | 0,496 | 55 z 159 (34,6%) | 39 z 63 (61,9%) | 0 z 155 (0,0%) | 0,764 (0,712–0,816) |

### test_B: czułość klas według linii `v2_augmentacja`

| Klasa | linia 2 | linia 3 |
|---|---|---|
| ok | 0,945 (z 145) | 0,987 (z 155) |
| pekniecie | 0,933 (z 30) | 0,667 (z 30) |
| odprysk | 0,778 (z 27) | 0,970 (z 33) |
| plama_szkliwa | 0,697 (z 33) | 0,778 (z 27) |
| odchylka_odcienia | 0,042 (z 24) | 0,000 (z 36) |
| wypaczenie | 0,111 (z 27) | 0,182 (z 33) |

### test_B: v2 − v1 na tych samych zdjęciach (bootstrap par)

| Miara | Różnica v2 − v1 | Przedział 95% | Losowania bez przewagi v2 |
|---|---|---|---|
| wady_nazwane_wada | 0,167 | 0,122–0,209 | 0,0% |
| macro_f1 | 0,118 | 0,079–0,157 | 0,0% |
| ok_do_kontrolera | 0,027 | 0,003–0,051 | 99,5% |

### A4: taśma o przeciwnej jasności, zmiany decyzji wada / ok na walidacji

| Wersja | Zmiany decyzji | Zimne | Ciepłe | Wada → ok | Ok → wada |
|---|---|---|---|---|---|
| `v2_augmentacja` | 29 z 330 (8,8%) | 18 z 172 (10,5%) | 11 z 158 (7,0%) | 14 | 15 |
| `v1_transfer` | 181 z 330 (54,8%) | 59 z 172 (34,3%) | 122 z 158 (77,2%) | 21 | 160 |

### A0: wylosowane zdjęcia w uczeniu (20 epok)

| Klasa | Linia 1 | Linie 2-3 | Udział linii 1 | Oczekiwany |
|---|---|---|---|---|
| ok | 10330 | 10140 | 50,5% | 50,0% |
| pekniecie | 1681 | 1770 | 48,7% | 50,0% |
| odprysk | 1637 | 1708 | 48,9% | 50,0% |
| plama_szkliwa | 1767 | 1697 | 51,0% | 50,0% |
| odchylka_odcienia | 1629 | 1647 | 49,7% | 50,0% |
| wypaczenie | 1736 | 1658 | 51,1% | 50,0% |
