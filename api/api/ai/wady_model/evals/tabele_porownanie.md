# Tabele szczegółowe porównania Wad płytek (generuje api/api/ai/wady_model/evals/porownanie.py)

### test_A: klasy (czułość / F1)

| Klasa | Zdjęcia | v1_transfer: czułość | v1_linear_probe: czułość | v2_augmentacja: czułość | v3_aktywne_uczenie: czułość | v3_kontrola_losowa: czułość | v1_transfer_ziarno_1: czułość | v2_augmentacja_ziarno_1: czułość | v3_aktywne_uczenie_ziarno_1: czułość | v3_kontrola_losowa_ziarno_1: czułość | v1_transfer: F1 | v1_linear_probe: F1 | v2_augmentacja: F1 | v3_aktywne_uczenie: F1 | v3_kontrola_losowa: F1 | v1_transfer_ziarno_1: F1 | v2_augmentacja_ziarno_1: F1 | v3_aktywne_uczenie_ziarno_1: F1 | v3_kontrola_losowa_ziarno_1: F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ok | 240 | 0,925 | 0,829 | 0,988 | 0,963 | 0,929 | 0,929 | 0,938 | 0,975 | 0,958 | 0,871 | 0,791 | 0,860 | 0,885 | 0,892 | 0,858 | 0,859 | 0,898 | 0,883 |
| pekniecie | 40 | 0,750 | 0,400 | 0,850 | 0,975 | 0,950 | 0,825 | 0,975 | 0,950 | 0,900 | 0,845 | 0,457 | 0,907 | 0,975 | 0,974 | 0,880 | 0,987 | 0,974 | 0,947 |
| odprysk | 40 | 0,925 | 0,600 | 0,975 | 0,975 | 0,975 | 0,925 | 1,000 | 0,975 | 1,000 | 0,949 | 0,706 | 0,987 | 0,975 | 0,987 | 0,937 | 0,964 | 0,987 | 1,000 |
| plama_szkliwa | 40 | 0,775 | 0,525 | 0,900 | 0,875 | 0,875 | 0,800 | 0,925 | 0,925 | 0,925 | 0,873 | 0,583 | 0,947 | 0,933 | 0,921 | 0,865 | 0,949 | 0,961 | 0,949 |
| odchylka_odcienia | 40 | 0,475 | 0,350 | 0,175 | 0,300 | 0,425 | 0,350 | 0,125 | 0,275 | 0,150 | 0,559 | 0,301 | 0,275 | 0,400 | 0,447 | 0,483 | 0,179 | 0,407 | 0,245 |
| wypaczenie | 40 | 0,550 | 0,275 | 0,175 | 0,550 | 0,700 | 0,525 | 0,450 | 0,650 | 0,700 | 0,537 | 0,297 | 0,292 | 0,698 | 0,789 | 0,568 | 0,600 | 0,732 | 0,737 |

### test_A: macierz pomyłek `v1_transfer` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 222 | 0 | 0 | 0 | 4 | 14 |
| pekniecie | 5 | 30 | 0 | 0 | 2 | 3 |
| odprysk | 2 | 1 | 37 | 0 | 0 | 0 |
| plama_szkliwa | 7 | 0 | 1 | 31 | 1 | 0 |
| odchylka_odcienia | 18 | 0 | 0 | 0 | 19 | 3 |
| wypaczenie | 16 | 0 | 0 | 0 | 2 | 22 |

### test_A: macierz pomyłek `v1_linear_probe` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 199 | 4 | 2 | 1 | 22 | 12 |
| pekniecie | 10 | 16 | 1 | 4 | 6 | 3 |
| odprysk | 10 | 2 | 24 | 2 | 1 | 1 |
| plama_szkliwa | 10 | 2 | 1 | 21 | 3 | 3 |
| odchylka_odcienia | 17 | 4 | 0 | 1 | 14 | 4 |
| wypaczenie | 17 | 2 | 0 | 3 | 7 | 11 |

### test_A: macierz pomyłek `v2_augmentacja` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 237 | 0 | 0 | 0 | 2 | 1 |
| pekniecie | 5 | 34 | 0 | 0 | 1 | 0 |
| odprysk | 0 | 1 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 4 | 0 | 0 | 36 | 0 | 0 |
| odchylka_odcienia | 33 | 0 | 0 | 0 | 7 | 0 |
| wypaczenie | 32 | 0 | 0 | 0 | 1 | 7 |

### test_A: macierz pomyłek `v3_aktywne_uczenie` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 231 | 1 | 0 | 0 | 7 | 1 |
| pekniecie | 1 | 39 | 0 | 0 | 0 | 0 |
| odprysk | 1 | 0 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 5 | 0 | 0 | 35 | 0 | 0 |
| odchylka_odcienia | 27 | 0 | 1 | 0 | 12 | 0 |
| wypaczenie | 17 | 0 | 0 | 0 | 1 | 22 |

### test_A: macierz pomyłek `v3_kontrola_losowa` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 223 | 0 | 0 | 0 | 15 | 2 |
| pekniecie | 1 | 38 | 0 | 0 | 1 | 0 |
| odprysk | 1 | 0 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 3 | 0 | 0 | 35 | 1 | 1 |
| odchylka_odcienia | 23 | 0 | 0 | 0 | 17 | 0 |
| wypaczenie | 9 | 0 | 0 | 1 | 2 | 28 |

### test_A: macierz pomyłek `v1_transfer_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 223 | 2 | 0 | 1 | 3 | 11 |
| pekniecie | 7 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 2 | 0 | 37 | 0 | 0 | 1 |
| plama_szkliwa | 6 | 0 | 1 | 32 | 0 | 1 |
| odchylka_odcienia | 24 | 0 | 1 | 1 | 14 | 0 |
| wypaczenie | 18 | 0 | 0 | 0 | 1 | 21 |

### test_A: macierz pomyłek `v2_augmentacja_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 225 | 0 | 2 | 0 | 11 | 2 |
| pekniecie | 1 | 39 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 40 | 0 | 0 | 0 |
| plama_szkliwa | 2 | 0 | 1 | 37 | 0 | 0 |
| odchylka_odcienia | 35 | 0 | 0 | 0 | 5 | 0 |
| wypaczenie | 21 | 0 | 0 | 1 | 0 | 18 |

### test_A: macierz pomyłek `v3_aktywne_uczenie_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 234 | 0 | 0 | 0 | 2 | 4 |
| pekniecie | 1 | 38 | 0 | 0 | 0 | 1 |
| odprysk | 1 | 0 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 3 | 0 | 0 | 37 | 0 | 0 |
| odchylka_odcienia | 29 | 0 | 0 | 0 | 11 | 0 |
| wypaczenie | 13 | 0 | 0 | 0 | 1 | 26 |

### test_A: macierz pomyłek `v3_kontrola_losowa_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 230 | 0 | 0 | 1 | 2 | 7 |
| pekniecie | 3 | 36 | 0 | 0 | 0 | 1 |
| odprysk | 0 | 0 | 40 | 0 | 0 | 0 |
| plama_szkliwa | 3 | 0 | 0 | 37 | 0 | 0 |
| odchylka_odcienia | 34 | 0 | 0 | 0 | 6 | 0 |
| wypaczenie | 11 | 0 | 0 | 0 | 1 | 28 |

### test_A: według światła

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v1_transfer | zimne (linia 1) | 230 | 74,8% | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) |
| v1_transfer | ciepłe (linie 2, 3) | 210 | 90,0% | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 z 180 (1,1%) |
| v1_linear_probe | zimne (linia 1) | 230 | 44,8% | 133 z 170 (78,2%) | 57 z 68 (83,8%) | 40 z 60 (66,7%) |
| v1_linear_probe | ciepłe (linie 2, 3) | 210 | 86,7% | 3 z 30 (10,0%) | 3 z 12 (25,0%) | 1 z 180 (0,6%) |
| v2_augmentacja | zimne (linia 1) | 230 | 70,9% | 109 z 170 (64,1%) | 63 z 68 (92,6%) | 3 z 60 (5,0%) |
| v2_augmentacja | ciepłe (linie 2, 3) | 210 | 93,8% | 17 z 30 (56,7%) | 12 z 12 (100,0%) | 0 z 180 (0,0%) |
| v3_aktywne_uczenie | zimne (linia 1) | 230 | 80,4% | 134 z 170 (78,8%) | 67 z 68 (98,5%) | 7 z 60 (11,7%) |
| v3_aktywne_uczenie | ciepłe (linie 2, 3) | 210 | 91,9% | 15 z 30 (50,0%) | 11 z 12 (91,7%) | 2 z 180 (1,1%) |
| v3_kontrola_losowa | zimne (linia 1) | 230 | 82,6% | 145 z 170 (85,3%) | 67 z 68 (98,5%) | 11 z 60 (18,3%) |
| v3_kontrola_losowa | ciepłe (linie 2, 3) | 210 | 90,5% | 18 z 30 (60,0%) | 11 z 12 (91,7%) | 6 z 180 (3,3%) |
| v1_transfer_ziarno_1 | zimne (linia 1) | 230 | 73,0% | 131 z 170 (77,1%) | 61 z 68 (89,7%) | 17 z 60 (28,3%) |
| v1_transfer_ziarno_1 | ciepłe (linie 2, 3) | 210 | 91,4% | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 0 z 180 (0,0%) |
| v2_augmentacja_ziarno_1 | zimne (linia 1) | 230 | 77,0% | 124 z 170 (72,9%) | 67 z 68 (98,5%) | 6 z 60 (10,0%) |
| v2_augmentacja_ziarno_1 | ciepłe (linie 2, 3) | 210 | 89,0% | 17 z 30 (56,7%) | 12 z 12 (100,0%) | 9 z 180 (5,0%) |
| v3_aktywne_uczenie_ziarno_1 | zimne (linia 1) | 230 | 82,2% | 137 z 170 (80,6%) | 67 z 68 (98,5%) | 6 z 60 (10,0%) |
| v3_aktywne_uczenie_ziarno_1 | ciepłe (linie 2, 3) | 210 | 93,3% | 16 z 30 (53,3%) | 11 z 12 (91,7%) | 0 z 180 (0,0%) |
| v3_kontrola_losowa_ziarno_1 | zimne (linia 1) | 230 | 80,9% | 130 z 170 (76,5%) | 65 z 68 (95,6%) | 2 z 60 (3,3%) |
| v3_kontrola_losowa_ziarno_1 | ciepłe (linie 2, 3) | 210 | 91,0% | 19 z 30 (63,3%) | 12 z 12 (100,0%) | 8 z 180 (4,4%) |

### test_A: test a walidacja (te same miary, ten sam kod)

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_A | 440 | 0,820 | 0,772 | 73 z 80 (91,2%) | 18 z 240 (7,5%) | 170 z 440 (38,6%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | walidacja | 330 | 0,694 | 0,575 | 44 z 61 (72,1%) | 21 z 180 (11,7%) | 123 z 330 (37,3%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A | 440 | 0,648 | 0,523 | 60 z 80 (75,0%) | 41 z 240 (17,1%) | 177 z 440 (40,2%) |
| Wady płytek v2 (`v2_augmentacja`) | walidacja | 330 | 0,821 | 0,722 | 60 z 61 (98,4%) | 7 z 180 (3,9%) | 106 z 330 (32,1%) |
| Wady płytek v2 (`v2_augmentacja`) | test_A | 440 | 0,818 | 0,711 | 75 z 80 (93,8%) | 3 z 240 (1,2%) | 129 z 440 (29,3%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | walidacja | 330 | 0,858 | 0,812 | 59 z 61 (96,7%) | 8 z 180 (4,4%) | 120 z 330 (36,4%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_A | 440 | 0,859 | 0,811 | 78 z 80 (97,5%) | 9 z 240 (3,8%) | 158 z 440 (35,9%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | walidacja | 330 | 0,861 | 0,828 | 61 z 61 (100,0%) | 14 z 180 (7,8%) | 134 z 330 (40,6%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_A | 440 | 0,864 | 0,835 | 78 z 80 (97,5%) | 17 z 240 (7,1%) | 180 z 440 (40,9%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | walidacja | 330 | 0,827 | 0,767 | 54 z 61 (88,5%) | 7 z 180 (3,9%) | 111 z 330 (33,6%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_A | 440 | 0,818 | 0,765 | 71 z 80 (88,8%) | 17 z 240 (7,1%) | 160 z 440 (36,4%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | walidacja | 330 | 0,873 | 0,816 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 115 z 330 (34,8%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_A | 440 | 0,827 | 0,756 | 79 z 80 (98,8%) | 15 z 240 (6,2%) | 156 z 440 (35,5%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | walidacja | 330 | 0,918 | 0,890 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 133 z 330 (40,3%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_A | 440 | 0,875 | 0,827 | 78 z 80 (97,5%) | 6 z 240 (2,5%) | 159 z 440 (36,1%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | walidacja | 330 | 0,876 | 0,825 | 57 z 61 (93,4%) | 2 z 180 (1,1%) | 115 z 330 (34,8%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_A | 440 | 0,857 | 0,793 | 77 z 80 (96,2%) | 10 z 240 (4,2%) | 159 z 440 (36,1%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_A | 440 | 0,545 | 0,118 | 0 z 80 (0,0%) | 0 z 240 (0,0%) | 0 z 440 (0,0%) |

### test_B: klasy (czułość / F1)

| Klasa | Zdjęcia | v1_transfer: czułość | v2_augmentacja: czułość | v1_transfer_ziarno_1: czułość | v2_augmentacja_ziarno_1: czułość | v2_ablacja_1_normalizacja: czułość | v2_ablacja_1_normalizacja_ziarno_1: czułość | v2_ablacja_2_tlo: czułość | v2_ablacja_2_tlo_ziarno_1: czułość | v2_ablacja_3_barwa: czułość | v2_ablacja_3_barwa_ziarno_1: czułość | v2_ablacja_4_balans: czułość | v2_ablacja_4_balans_ziarno_1: czułość | v3_aktywne_uczenie: czułość | v3_kontrola_losowa: czułość | v3_aktywne_uczenie_ziarno_1: czułość | v3_kontrola_losowa_ziarno_1: czułość | v3_al: czułość | v3_al_ziarno_1: czułość | v4_onnx: czułość | v4_onnx_int8: czułość | v1_transfer: F1 | v2_augmentacja: F1 | v1_transfer_ziarno_1: F1 | v2_augmentacja_ziarno_1: F1 | v2_ablacja_1_normalizacja: F1 | v2_ablacja_1_normalizacja_ziarno_1: F1 | v2_ablacja_2_tlo: F1 | v2_ablacja_2_tlo_ziarno_1: F1 | v2_ablacja_3_barwa: F1 | v2_ablacja_3_barwa_ziarno_1: F1 | v2_ablacja_4_balans: F1 | v2_ablacja_4_balans_ziarno_1: F1 | v3_aktywne_uczenie: F1 | v3_kontrola_losowa: F1 | v3_aktywne_uczenie_ziarno_1: F1 | v3_kontrola_losowa_ziarno_1: F1 | v3_al: F1 | v3_al_ziarno_1: F1 | v4_onnx: F1 | v4_onnx_int8: F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ok | 300 | 0,993 | 0,967 | 0,993 | 0,970 | 1,000 | 0,997 | 0,980 | 0,987 | 0,987 | 0,947 | 0,963 | 0,997 | 0,993 | 0,937 | 1,000 | 0,923 | 0,933 | 0,990 | 0,933 | 0,523 | 0,755 | 0,793 | 0,763 | 0,797 | 0,763 | 0,752 | 0,776 | 0,768 | 0,788 | 0,761 | 0,781 | 0,781 | 0,819 | 0,798 | 0,819 | 0,785 | 0,800 | 0,807 | 0,800 | 0,573 |
| pekniecie | 60 | 0,550 | 0,800 | 0,633 | 0,833 | 0,617 | 0,550 | 0,667 | 0,650 | 0,717 | 0,683 | 0,717 | 0,700 | 0,917 | 0,800 | 0,867 | 0,733 | 0,850 | 0,833 | 0,850 | 0,883 | 0,695 | 0,881 | 0,760 | 0,901 | 0,763 | 0,680 | 0,800 | 0,788 | 0,827 | 0,804 | 0,819 | 0,816 | 0,957 | 0,889 | 0,929 | 0,830 | 0,919 | 0,909 | 0,919 | 0,592 |
| odprysk | 60 | 0,700 | 0,883 | 0,700 | 0,867 | 0,783 | 0,600 | 0,800 | 0,700 | 0,900 | 0,800 | 0,783 | 0,767 | 0,917 | 0,883 | 0,900 | 0,850 | 0,917 | 0,750 | 0,917 | 0,817 | 0,824 | 0,938 | 0,824 | 0,912 | 0,879 | 0,750 | 0,889 | 0,824 | 0,947 | 0,889 | 0,879 | 0,868 | 0,957 | 0,930 | 0,931 | 0,903 | 0,948 | 0,857 | 0,948 | 0,508 |
| plama_szkliwa | 60 | 0,500 | 0,733 | 0,500 | 0,800 | 0,483 | 0,467 | 0,650 | 0,650 | 0,650 | 0,650 | 0,750 | 0,667 | 0,817 | 0,800 | 0,783 | 0,867 | 0,850 | 0,833 | 0,850 | 0,317 | 0,667 | 0,838 | 0,652 | 0,889 | 0,652 | 0,629 | 0,788 | 0,788 | 0,788 | 0,788 | 0,849 | 0,792 | 0,899 | 0,889 | 0,879 | 0,929 | 0,911 | 0,901 | 0,911 | 0,447 |
| odchylka_odcienia | 60 | 0,033 | 0,017 | 0,067 | 0,067 | 0,017 | 0,033 | 0,017 | 0,000 | 0,000 | 0,000 | 0,017 | 0,000 | 0,017 | 0,083 | 0,033 | 0,067 | 0,033 | 0,033 | 0,033 | 0,000 | 0,063 | 0,031 | 0,125 | 0,113 | 0,033 | 0,065 | 0,029 | 0,000 | 0,000 | 0,000 | 0,031 | 0,000 | 0,032 | 0,119 | 0,065 | 0,114 | 0,057 | 0,062 | 0,057 | 0,000 |
| wypaczenie | 60 | 0,000 | 0,150 | 0,000 | 0,033 | 0,000 | 0,000 | 0,083 | 0,050 | 0,117 | 0,083 | 0,117 | 0,050 | 0,167 | 0,250 | 0,150 | 0,217 | 0,300 | 0,217 | 0,300 | 0,000 | 0,000 | 0,231 | 0,000 | 0,061 | 0,000 | 0,000 | 0,149 | 0,090 | 0,206 | 0,120 | 0,182 | 0,094 | 0,282 | 0,366 | 0,257 | 0,280 | 0,396 | 0,351 | 0,396 | 0,000 |

### test_B: macierz pomyłek `v1_transfer` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 0 | 1 | 1 |
| pekniecie | 27 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 16 | 2 | 42 | 0 | 0 | 0 |
| plama_szkliwa | 30 | 0 | 0 | 30 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### test_B: macierz pomyłek `v2_augmentacja` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 290 | 0 | 0 | 1 | 2 | 7 |
| pekniecie | 12 | 48 | 0 | 0 | 0 | 0 |
| odprysk | 6 | 1 | 53 | 0 | 0 | 0 |
| plama_szkliwa | 16 | 0 | 0 | 44 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 1 | 2 |
| wypaczenie | 50 | 0 | 0 | 0 | 1 | 9 |

### test_B: macierz pomyłek `v1_transfer_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 1 | 0 | 1 |
| pekniecie | 22 | 38 | 0 | 0 | 0 | 0 |
| odprysk | 15 | 2 | 42 | 1 | 0 | 0 |
| plama_szkliwa | 30 | 0 | 0 | 30 | 0 | 0 |
| odchylka_odcienia | 56 | 0 | 0 | 0 | 4 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### test_B: macierz pomyłek `v2_augmentacja_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 291 | 0 | 0 | 0 | 6 | 3 |
| pekniecie | 9 | 50 | 1 | 0 | 0 | 0 |
| odprysk | 7 | 1 | 52 | 0 | 0 | 0 |
| plama_szkliwa | 12 | 0 | 0 | 48 | 0 | 0 |
| odchylka_odcienia | 55 | 0 | 0 | 0 | 4 | 1 |
| wypaczenie | 56 | 0 | 1 | 0 | 1 | 2 |

### test_B: macierz pomyłek `v2_ablacja_1_normalizacja` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 300 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 23 | 37 | 0 | 0 | 0 | 0 |
| odprysk | 13 | 0 | 47 | 0 | 0 | 0 |
| plama_szkliwa | 31 | 0 | 0 | 29 | 0 | 0 |
| odchylka_odcienia | 59 | 0 | 0 | 0 | 1 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### test_B: macierz pomyłek `v2_ablacja_1_normalizacja_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 299 | 0 | 0 | 0 | 0 | 1 |
| pekniecie | 27 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 20 | 3 | 36 | 1 | 0 | 0 |
| plama_szkliwa | 31 | 1 | 0 | 28 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### test_B: macierz pomyłek `v2_ablacja_2_tlo` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 294 | 0 | 0 | 0 | 5 | 1 |
| pekniecie | 17 | 40 | 0 | 0 | 2 | 1 |
| odprysk | 12 | 0 | 48 | 0 | 0 | 0 |
| plama_szkliwa | 21 | 0 | 0 | 39 | 0 | 0 |
| odchylka_odcienia | 59 | 0 | 0 | 0 | 1 | 0 |
| wypaczenie | 55 | 0 | 0 | 0 | 0 | 5 |

### test_B: macierz pomyłek `v2_ablacja_2_tlo_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 296 | 0 | 0 | 0 | 1 | 3 |
| pekniecie | 21 | 39 | 0 | 0 | 0 | 0 |
| odprysk | 18 | 0 | 42 | 0 | 0 | 0 |
| plama_szkliwa | 19 | 0 | 0 | 39 | 1 | 1 |
| odchylka_odcienia | 60 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 57 | 0 | 0 | 0 | 0 | 3 |

### test_B: macierz pomyłek `v2_ablacja_3_barwa` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 296 | 0 | 0 | 0 | 3 | 1 |
| pekniecie | 17 | 43 | 0 | 0 | 0 | 0 |
| odprysk | 6 | 0 | 54 | 0 | 0 | 0 |
| plama_szkliwa | 21 | 0 | 0 | 39 | 0 | 0 |
| odchylka_odcienia | 60 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 51 | 1 | 0 | 0 | 1 | 7 |

### test_B: macierz pomyłek `v2_ablacja_3_barwa_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 284 | 0 | 0 | 0 | 1 | 15 |
| pekniecie | 19 | 41 | 0 | 0 | 0 | 0 |
| odprysk | 9 | 1 | 48 | 0 | 1 | 1 |
| plama_szkliwa | 21 | 0 | 0 | 39 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 0 | 2 |
| wypaczenie | 55 | 0 | 0 | 0 | 0 | 5 |

### test_B: macierz pomyłek `v2_ablacja_4_balans` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 289 | 0 | 0 | 1 | 3 | 7 |
| pekniecie | 16 | 43 | 0 | 0 | 0 | 1 |
| odprysk | 11 | 2 | 47 | 0 | 0 | 0 |
| plama_szkliwa | 15 | 0 | 0 | 45 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 1 | 2 |
| wypaczenie | 52 | 0 | 0 | 0 | 1 | 7 |

### test_B: macierz pomyłek `v2_ablacja_4_balans_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 299 | 0 | 0 | 0 | 0 | 1 |
| pekniecie | 18 | 42 | 0 | 0 | 0 | 0 |
| odprysk | 12 | 1 | 46 | 1 | 0 | 0 |
| plama_szkliwa | 20 | 0 | 0 | 40 | 0 | 0 |
| odchylka_odcienia | 60 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 57 | 0 | 0 | 0 | 0 | 3 |

### test_B: macierz pomyłek `v3_aktywne_uczenie` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 0 | 1 | 1 |
| pekniecie | 5 | 55 | 0 | 0 | 0 | 0 |
| odprysk | 5 | 0 | 55 | 0 | 0 | 0 |
| plama_szkliwa | 11 | 0 | 0 | 49 | 0 | 0 |
| odchylka_odcienia | 59 | 0 | 0 | 0 | 1 | 0 |
| wypaczenie | 50 | 0 | 0 | 0 | 0 | 10 |

### test_B: macierz pomyłek `v3_kontrola_losowa` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 281 | 0 | 0 | 0 | 14 | 5 |
| pekniecie | 11 | 48 | 0 | 0 | 1 | 0 |
| odprysk | 6 | 0 | 53 | 0 | 1 | 0 |
| plama_szkliwa | 12 | 0 | 0 | 48 | 0 | 0 |
| odchylka_odcienia | 53 | 0 | 0 | 0 | 5 | 2 |
| wypaczenie | 41 | 0 | 1 | 0 | 3 | 15 |

### test_B: macierz pomyłek `v3_aktywne_uczenie_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 300 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 7 | 52 | 1 | 0 | 0 | 0 |
| odprysk | 6 | 0 | 54 | 0 | 0 | 0 |
| plama_szkliwa | 13 | 0 | 0 | 47 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 2 | 1 |
| wypaczenie | 50 | 0 | 1 | 0 | 0 | 9 |

### test_B: macierz pomyłek `v3_kontrola_losowa_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 277 | 0 | 0 | 0 | 5 | 18 |
| pekniecie | 14 | 44 | 2 | 0 | 0 | 0 |
| odprysk | 7 | 2 | 51 | 0 | 0 | 0 |
| plama_szkliwa | 8 | 0 | 0 | 52 | 0 | 0 |
| odchylka_odcienia | 54 | 0 | 0 | 0 | 4 | 2 |
| wypaczenie | 46 | 0 | 0 | 0 | 1 | 13 |

### test_B: macierz pomyłek `v3_al` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 280 | 0 | 1 | 0 | 7 | 12 |
| pekniecie | 8 | 51 | 0 | 1 | 0 | 0 |
| odprysk | 5 | 0 | 55 | 0 | 0 | 0 |
| plama_szkliwa | 9 | 0 | 0 | 51 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 2 | 1 |
| wypaczenie | 41 | 0 | 0 | 0 | 1 | 18 |

### test_B: macierz pomyłek `v3_al_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 297 | 0 | 0 | 0 | 2 | 1 |
| pekniecie | 9 | 50 | 0 | 1 | 0 | 0 |
| odprysk | 15 | 0 | 45 | 0 | 0 | 0 |
| plama_szkliwa | 10 | 0 | 0 | 50 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 47 | 0 | 0 | 0 | 0 | 13 |

### test_B: macierz pomyłek `v4_onnx` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 280 | 0 | 1 | 0 | 7 | 12 |
| pekniecie | 8 | 51 | 0 | 1 | 0 | 0 |
| odprysk | 5 | 0 | 55 | 0 | 0 | 0 |
| plama_szkliwa | 9 | 0 | 0 | 51 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 2 | 1 |
| wypaczenie | 41 | 0 | 0 | 0 | 1 | 18 |

### test_B: macierz pomyłek `v4_onnx_int8` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 157 | 38 | 48 | 2 | 0 | 5 |
| pekniecie | 4 | 53 | 2 | 1 | 0 | 0 |
| odprysk | 3 | 3 | 49 | 2 | 0 | 0 |
| plama_szkliwa | 23 | 8 | 9 | 19 | 0 | 0 |
| odchylka_odcienia | 33 | 8 | 10 | 1 | 0 | 1 |
| wypaczenie | 28 | 9 | 15 | 0 | 0 | 0 |

### test_B: według światła

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v1_transfer | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v1_transfer | ciepłe (linie 2, 3) | 600 | 67,5% | 109 z 300 (36,3%) | 77 z 120 (64,2%) | 2 z 300 (0,7%) |
| v2_augmentacja | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_augmentacja | ciepłe (linie 2, 3) | 600 | 74,2% | 159 z 300 (53,0%) | 102 z 120 (85,0%) | 10 z 300 (3,3%) |
| v1_transfer_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v1_transfer_ziarno_1 | ciepłe (linie 2, 3) | 600 | 68,7% | 117 z 300 (39,0%) | 83 z 120 (69,2%) | 2 z 300 (0,7%) |
| v2_augmentacja_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_augmentacja_ziarno_1 | ciepłe (linie 2, 3) | 600 | 74,5% | 161 z 300 (53,7%) | 104 z 120 (86,7%) | 9 z 300 (3,0%) |
| v2_ablacja_1_normalizacja | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_1_normalizacja | ciepłe (linie 2, 3) | 600 | 69,0% | 114 z 300 (38,0%) | 84 z 120 (70,0%) | 0 z 300 (0,0%) |
| v2_ablacja_1_normalizacja_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_1_normalizacja_ziarno_1 | ciepłe (linie 2, 3) | 600 | 66,3% | 104 z 300 (34,7%) | 73 z 120 (60,8%) | 1 z 300 (0,3%) |
| v2_ablacja_2_tlo | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_2_tlo | ciepłe (linie 2, 3) | 600 | 71,2% | 136 z 300 (45,3%) | 91 z 120 (75,8%) | 6 z 300 (2,0%) |
| v2_ablacja_2_tlo_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_2_tlo_ziarno_1 | ciepłe (linie 2, 3) | 600 | 69,8% | 125 z 300 (41,7%) | 81 z 120 (67,5%) | 4 z 300 (1,3%) |
| v2_ablacja_3_barwa | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_3_barwa | ciepłe (linie 2, 3) | 600 | 73,2% | 145 z 300 (48,3%) | 97 z 120 (80,8%) | 4 z 300 (1,3%) |
| v2_ablacja_3_barwa_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_3_barwa_ziarno_1 | ciepłe (linie 2, 3) | 600 | 69,5% | 138 z 300 (46,0%) | 92 z 120 (76,7%) | 16 z 300 (5,3%) |
| v2_ablacja_4_balans | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_4_balans | ciepłe (linie 2, 3) | 600 | 72,0% | 149 z 300 (49,7%) | 93 z 120 (77,5%) | 11 z 300 (3,7%) |
| v2_ablacja_4_balans_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_ablacja_4_balans_ziarno_1 | ciepłe (linie 2, 3) | 600 | 71,7% | 133 z 300 (44,3%) | 90 z 120 (75,0%) | 1 z 300 (0,3%) |
| v3_aktywne_uczenie | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_aktywne_uczenie | ciepłe (linie 2, 3) | 600 | 78,0% | 170 z 300 (56,7%) | 110 z 120 (91,7%) | 2 z 300 (0,7%) |
| v3_kontrola_losowa | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_kontrola_losowa | ciepłe (linie 2, 3) | 600 | 75,0% | 177 z 300 (59,0%) | 103 z 120 (85,8%) | 19 z 300 (6,3%) |
| v3_aktywne_uczenie_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_aktywne_uczenie_ziarno_1 | ciepłe (linie 2, 3) | 600 | 77,3% | 167 z 300 (55,7%) | 107 z 120 (89,2%) | 0 z 300 (0,0%) |
| v3_kontrola_losowa_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_kontrola_losowa_ziarno_1 | ciepłe (linie 2, 3) | 600 | 73,5% | 171 z 300 (57,0%) | 99 z 120 (82,5%) | 23 z 300 (7,7%) |
| v3_al | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_al | ciepłe (linie 2, 3) | 600 | 76,2% | 180 z 300 (60,0%) | 107 z 120 (89,2%) | 20 z 300 (6,7%) |
| v3_al_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_al_ziarno_1 | ciepłe (linie 2, 3) | 600 | 76,2% | 161 z 300 (53,7%) | 96 z 120 (80,0%) | 3 z 300 (1,0%) |
| v4_onnx | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v4_onnx | ciepłe (linie 2, 3) | 600 | 76,2% | 180 z 300 (60,0%) | 107 z 120 (89,2%) | 20 z 300 (6,7%) |
| v4_onnx_int8 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v4_onnx_int8 | ciepłe (linie 2, 3) | 600 | 46,3% | 209 z 300 (69,7%) | 113 z 120 (94,2%) | 143 z 300 (47,7%) |

### test_B: nowe klasy (NOWE_KLASY w base.py)

| Wersja | Klasa | Zdjęcia klasy | Czułość | Precyzja | Nazwane wadą | Przewidziane jako ta klasa | Dobre płytki nazwane tą klasą |
|---|---|---|---|---|---|---|---|
| v4_onnx_int8 | naklucie_szkliwa | 0 | 0,000 | 0,000 | – | 69 | 50 z 300 (16,7%) |

### test_B: test a walidacja (te same miary, ten sam kod)

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_B | 600 | 0,675 | 0,501 | 77 z 120 (64,2%) | 2 z 300 (0,7%) | 111 z 600 (18,5%) |
| Wady płytek v2 (`v2_augmentacja`) | walidacja | 330 | 0,821 | 0,722 | 60 z 61 (98,4%) | 7 z 180 (3,9%) | 106 z 330 (32,1%) |
| Wady płytek v2 (`v2_augmentacja`) | test_B | 600 | 0,742 | 0,619 | 102 z 120 (85,0%) | 10 z 300 (3,3%) | 169 z 600 (28,2%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | walidacja | 330 | 0,827 | 0,767 | 54 z 61 (88,5%) | 7 z 180 (3,9%) | 111 z 330 (33,6%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_B | 600 | 0,687 | 0,521 | 83 z 120 (69,2%) | 2 z 300 (0,7%) | 119 z 600 (19,8%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | walidacja | 330 | 0,873 | 0,816 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 115 z 330 (34,8%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_B | 600 | 0,745 | 0,612 | 104 z 120 (86,7%) | 9 z 300 (3,0%) | 170 z 600 (28,3%) |
| Wady płytek v2, ablacja 1: sama normalizacja (`v2_ablacja_1_normalizacja`) | walidacja | 330 | 0,809 | 0,741 | 53 z 61 (86,9%) | 11 z 180 (6,1%) | 117 z 330 (35,5%) |
| Wady płytek v2, ablacja 1: sama normalizacja (`v2_ablacja_1_normalizacja`) | test_B | 600 | 0,690 | 0,515 | 84 z 120 (70,0%) | 0 z 300 (0,0%) | 114 z 600 (19,0%) |
| Wady płytek v2, ablacja 1: sama normalizacja, ziarno 1 (`v2_ablacja_1_normalizacja_ziarno_1`) | walidacja | 330 | 0,827 | 0,775 | 53 z 61 (86,9%) | 9 z 180 (5,0%) | 113 z 330 (34,2%) |
| Wady płytek v2, ablacja 1: sama normalizacja, ziarno 1 (`v2_ablacja_1_normalizacja_ziarno_1`) | test_B | 600 | 0,663 | 0,479 | 73 z 120 (60,8%) | 1 z 300 (0,3%) | 105 z 600 (17,5%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy (`v2_ablacja_2_tlo`) | walidacja | 330 | 0,873 | 0,837 | 58 z 61 (95,1%) | 9 z 180 (5,0%) | 131 z 330 (39,7%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy (`v2_ablacja_2_tlo`) | test_B | 600 | 0,712 | 0,572 | 91 z 120 (75,8%) | 6 z 300 (2,0%) | 142 z 600 (23,7%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy, ziarno 1 (`v2_ablacja_2_tlo_ziarno_1`) | walidacja | 330 | 0,864 | 0,818 | 57 z 61 (93,4%) | 6 z 180 (3,3%) | 118 z 330 (35,8%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy, ziarno 1 (`v2_ablacja_2_tlo_ziarno_1`) | test_B | 600 | 0,698 | 0,543 | 81 z 120 (67,5%) | 4 z 300 (1,3%) | 129 z 600 (21,5%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność (`v2_ablacja_3_barwa`) | walidacja | 330 | 0,839 | 0,797 | 59 z 61 (96,7%) | 15 z 180 (8,3%) | 132 z 330 (40,0%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność (`v2_ablacja_3_barwa`) | test_B | 600 | 0,732 | 0,593 | 97 z 120 (80,8%) | 4 z 300 (1,3%) | 149 z 600 (24,8%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność, ziarno 1 (`v2_ablacja_3_barwa_ziarno_1`) | walidacja | 330 | 0,855 | 0,805 | 58 z 61 (95,1%) | 6 z 180 (3,3%) | 115 z 330 (34,8%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność, ziarno 1 (`v2_ablacja_3_barwa_ziarno_1`) | test_B | 600 | 0,695 | 0,560 | 92 z 120 (76,7%) | 16 z 300 (5,3%) | 154 z 600 (25,7%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii (`v2_ablacja_4_balans`) | walidacja | 330 | 0,821 | 0,782 | 57 z 61 (93,4%) | 18 z 180 (10,0%) | 133 z 330 (40,3%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii (`v2_ablacja_4_balans`) | test_B | 600 | 0,720 | 0,590 | 93 z 120 (77,5%) | 11 z 300 (3,7%) | 160 z 600 (26,7%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii, ziarno 1 (`v2_ablacja_4_balans_ziarno_1`) | walidacja | 330 | 0,830 | 0,784 | 58 z 61 (95,1%) | 14 z 180 (7,8%) | 125 z 330 (37,9%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii, ziarno 1 (`v2_ablacja_4_balans_ziarno_1`) | test_B | 600 | 0,717 | 0,558 | 90 z 120 (75,0%) | 1 z 300 (0,3%) | 134 z 600 (22,3%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | walidacja | 330 | 0,858 | 0,812 | 59 z 61 (96,7%) | 8 z 180 (4,4%) | 120 z 330 (36,4%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_B | 600 | 0,780 | 0,657 | 110 z 120 (91,7%) | 2 z 300 (0,7%) | 172 z 600 (28,7%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | walidacja | 330 | 0,861 | 0,828 | 61 z 61 (100,0%) | 14 z 180 (7,8%) | 134 z 330 (40,6%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_B | 600 | 0,750 | 0,665 | 103 z 120 (85,8%) | 19 z 300 (6,3%) | 196 z 600 (32,7%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | walidacja | 330 | 0,918 | 0,890 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 133 z 330 (40,3%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_B | 600 | 0,773 | 0,646 | 107 z 120 (89,2%) | 0 z 300 (0,0%) | 167 z 600 (27,8%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | walidacja | 330 | 0,876 | 0,825 | 57 z 61 (93,4%) | 2 z 180 (1,1%) | 115 z 330 (34,8%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_B | 600 | 0,735 | 0,640 | 99 z 120 (82,5%) | 23 z 300 (7,7%) | 194 z 600 (32,3%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | walidacja | 330 | 0,888 | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 129 z 330 (39,1%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | test_B | 600 | 0,762 | 0,672 | 107 z 120 (89,2%) | 20 z 300 (6,7%) | 200 z 600 (33,3%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | walidacja | 330 | 0,891 | 0,851 | 59 z 61 (96,7%) | 3 z 180 (1,7%) | 122 z 330 (37,0%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | test_B | 600 | 0,762 | 0,648 | 96 z 120 (80,0%) | 3 z 300 (1,0%) | 164 z 600 (27,3%) |
| Wady płytek v4, ONNX (fp32) (`v4_onnx`) | walidacja | 330 | 0,888 | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 129 z 330 (39,1%) |
| Wady płytek v4, ONNX (fp32) (`v4_onnx`) | test_B | 600 | 0,762 | 0,672 | 107 z 120 (89,2%) | 20 z 300 (6,7%) | 200 z 600 (33,3%) |
| Wady płytek v4, ONNX, wariant int8 (`v4_onnx_int8`) | walidacja | 330 | 0,527 | 0,388 | 55 z 61 (90,2%) | 70 z 180 (38,9%) | 155 z 330 (47,0%) |
| Wady płytek v4, ONNX, wariant int8 (`v4_onnx_int8`) | test_B | 600 | 0,463 | 0,353 | 113 z 120 (94,2%) | 143 z 300 (47,7%) | 352 z 600 (58,7%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_B | 600 | 0,500 | 0,111 | 0 z 120 (0,0%) | 0 z 300 (0,0%) | 0 z 600 (0,0%) |

### test_nowa: klasy (czułość / F1)

| Klasa | Zdjęcia | v3_aktywne_uczenie: czułość | v3_al: czułość | v3_aktywne_uczenie_ziarno_1: czułość | v3_al_ziarno_1: czułość | v1_transfer: czułość | v2_augmentacja: czułość | v3_kontrola_losowa: czułość | v1_transfer_ziarno_1: czułość | v2_augmentacja_ziarno_1: czułość | v3_kontrola_losowa_ziarno_1: czułość | v3_aktywne_uczenie: F1 | v3_al: F1 | v3_aktywne_uczenie_ziarno_1: F1 | v3_al_ziarno_1: F1 | v1_transfer: F1 | v2_augmentacja: F1 | v3_kontrola_losowa: F1 | v1_transfer_ziarno_1: F1 | v2_augmentacja_ziarno_1: F1 | v3_kontrola_losowa_ziarno_1: F1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ok | 30 | 1,000 | 0,900 | 1,000 | 1,000 | 1,000 | 1,000 | 0,967 | 1,000 | 0,933 | 0,967 | 0,667 | 0,947 | 0,667 | 0,984 | 0,674 | 0,682 | 0,667 | 0,667 | 0,644 | 0,659 |
| pekniecie | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| odprysk | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| plama_szkliwa | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| odchylka_odcienia | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |
| wypaczenie | 0 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 | 0,000 |

### test_nowa: macierz pomyłek `v3_aktywne_uczenie` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v3_al` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 27 | 0 | 0 | 0 | 1 | 2 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v3_aktywne_uczenie_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v3_al_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v1_transfer` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v2_augmentacja` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v3_kontrola_losowa` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 29 | 0 | 0 | 0 | 1 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v1_transfer_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 30 | 0 | 0 | 0 | 0 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v2_augmentacja_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 28 | 0 | 1 | 0 | 1 | 0 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: macierz pomyłek `v3_kontrola_losowa_ziarno_1` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 29 | 0 | 0 | 0 | 0 | 1 |
| pekniecie | 0 | 0 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 0 | 0 | 0 | 0 |
| plama_szkliwa | 0 | 0 | 0 | 0 | 0 | 0 |
| odchylka_odcienia | 0 | 0 | 0 | 0 | 0 | 0 |
| wypaczenie | 0 | 0 | 0 | 0 | 0 | 0 |

### test_nowa: według światła

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v3_aktywne_uczenie | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_aktywne_uczenie | ciepłe (linie 2, 3) | 60 | 50,0% | 0 z 30 (0,0%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v3_al | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_al | ciepłe (linie 2, 3) | 60 | 95,0% | 30 z 30 (100,0%) | 0 z 0 (–) | 3 z 30 (10,0%) |
| v3_aktywne_uczenie_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_aktywne_uczenie_ziarno_1 | ciepłe (linie 2, 3) | 60 | 50,0% | 0 z 30 (0,0%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v3_al_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_al_ziarno_1 | ciepłe (linie 2, 3) | 60 | 98,3% | 29 z 30 (96,7%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v1_transfer | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v1_transfer | ciepłe (linie 2, 3) | 60 | 50,0% | 1 z 30 (3,3%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v2_augmentacja | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_augmentacja | ciepłe (linie 2, 3) | 60 | 50,0% | 2 z 30 (6,7%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v3_kontrola_losowa | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_kontrola_losowa | ciepłe (linie 2, 3) | 60 | 48,3% | 2 z 30 (6,7%) | 0 z 0 (–) | 1 z 30 (3,3%) |
| v1_transfer_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v1_transfer_ziarno_1 | ciepłe (linie 2, 3) | 60 | 50,0% | 0 z 30 (0,0%) | 0 z 0 (–) | 0 z 30 (0,0%) |
| v2_augmentacja_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v2_augmentacja_ziarno_1 | ciepłe (linie 2, 3) | 60 | 46,7% | 1 z 30 (3,3%) | 0 z 0 (–) | 2 z 30 (6,7%) |
| v3_kontrola_losowa_ziarno_1 | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v3_kontrola_losowa_ziarno_1 | ciepłe (linie 2, 3) | 60 | 48,3% | 1 z 30 (3,3%) | 0 z 0 (–) | 1 z 30 (3,3%) |

### test_nowa: nowe klasy (NOWE_KLASY w base.py)

| Wersja | Klasa | Zdjęcia klasy | Czułość | Precyzja | Nazwane wadą | Przewidziane jako ta klasa | Dobre płytki nazwane tą klasą |
|---|---|---|---|---|---|---|---|
| v3_aktywne_uczenie | naklucie_szkliwa | 30 | 0,000 | 0,000 | 0 z 30 (0,0%) | 0 | 0 z 30 (0,0%) |
| v3_al | naklucie_szkliwa | 30 | 1,000 | 1,000 | 30 z 30 (100,0%) | 30 | 0 z 30 (0,0%) |
| v3_aktywne_uczenie_ziarno_1 | naklucie_szkliwa | 30 | 0,000 | 0,000 | 0 z 30 (0,0%) | 0 | 0 z 30 (0,0%) |
| v3_al_ziarno_1 | naklucie_szkliwa | 30 | 0,967 | 1,000 | 29 z 30 (96,7%) | 29 | 0 z 30 (0,0%) |
| v1_transfer | naklucie_szkliwa | 30 | 0,000 | 0,000 | 1 z 30 (3,3%) | 0 | 0 z 30 (0,0%) |
| v2_augmentacja | naklucie_szkliwa | 30 | 0,000 | 0,000 | 2 z 30 (6,7%) | 0 | 0 z 30 (0,0%) |
| v3_kontrola_losowa | naklucie_szkliwa | 30 | 0,000 | 0,000 | 2 z 30 (6,7%) | 0 | 0 z 30 (0,0%) |
| v1_transfer_ziarno_1 | naklucie_szkliwa | 30 | 0,000 | 0,000 | 0 z 30 (0,0%) | 0 | 0 z 30 (0,0%) |
| v2_augmentacja_ziarno_1 | naklucie_szkliwa | 30 | 0,000 | 0,000 | 1 z 30 (3,3%) | 0 | 0 z 30 (0,0%) |
| v3_kontrola_losowa_ziarno_1 | naklucie_szkliwa | 30 | 0,000 | 0,000 | 1 z 30 (3,3%) | 0 | 0 z 30 (0,0%) |

### test_nowa: test a walidacja (te same miary, ten sam kod)

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v3 (`v3_aktywne_uczenie`) | walidacja | 330 | 0,858 | 0,812 | 59 z 61 (96,7%) | 8 z 180 (4,4%) | 120 z 330 (36,4%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_nowa | 60 | 0,500 | 0,111 | 0 z 0 (–) | 0 z 30 (0,0%) | 0 z 60 (0,0%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | walidacja | 330 | 0,888 | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 129 z 330 (39,1%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | test_nowa | 60 | 0,950 | 0,158 | 0 z 0 (–) | 3 z 30 (10,0%) | 33 z 60 (55,0%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | walidacja | 330 | 0,918 | 0,890 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 133 z 330 (40,3%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_nowa | 60 | 0,500 | 0,111 | 0 z 0 (–) | 0 z 30 (0,0%) | 0 z 60 (0,0%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | walidacja | 330 | 0,891 | 0,851 | 59 z 61 (96,7%) | 3 z 180 (1,7%) | 122 z 330 (37,0%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | test_nowa | 60 | 0,983 | 0,164 | 0 z 0 (–) | 0 z 30 (0,0%) | 29 z 60 (48,3%) |
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_nowa | 60 | 0,500 | 0,112 | 0 z 0 (–) | 0 z 30 (0,0%) | 1 z 60 (1,7%) |
| Wady płytek v2 (`v2_augmentacja`) | walidacja | 330 | 0,821 | 0,722 | 60 z 61 (98,4%) | 7 z 180 (3,9%) | 106 z 330 (32,1%) |
| Wady płytek v2 (`v2_augmentacja`) | test_nowa | 60 | 0,500 | 0,114 | 0 z 0 (–) | 0 z 30 (0,0%) | 2 z 60 (3,3%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | walidacja | 330 | 0,861 | 0,828 | 61 z 61 (100,0%) | 14 z 180 (7,8%) | 134 z 330 (40,6%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_nowa | 60 | 0,483 | 0,111 | 0 z 0 (–) | 1 z 30 (3,3%) | 3 z 60 (5,0%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | walidacja | 330 | 0,827 | 0,767 | 54 z 61 (88,5%) | 7 z 180 (3,9%) | 111 z 330 (33,6%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_nowa | 60 | 0,500 | 0,111 | 0 z 0 (–) | 0 z 30 (0,0%) | 0 z 60 (0,0%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | walidacja | 330 | 0,873 | 0,816 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | 115 z 330 (34,8%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_nowa | 60 | 0,467 | 0,107 | 0 z 0 (–) | 2 z 30 (6,7%) | 3 z 60 (5,0%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | walidacja | 330 | 0,876 | 0,825 | 57 z 61 (93,4%) | 2 z 180 (1,1%) | 115 z 330 (34,8%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_nowa | 60 | 0,483 | 0,110 | 0 z 0 (–) | 1 z 30 (3,3%) | 2 z 60 (3,3%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_nowa | 60 | 0,500 | 0,111 | 0 z 0 (–) | 0 z 30 (0,0%) | 0 z 60 (0,0%) |

### test_A: sprawdziany

```json
{
 "v1_transfer": {
  "T1": {
   "macro_f1": 0.7721708230720697,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.7721708230720697,
   "macro_f1_walidacja": 0.8070920476461189,
   "roznica": -0.034921224574049115,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 42.35294117647058,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 25.555555555555554,
   "werdykt": "obalił"
  }
 },
 "v1_linear_probe": {
  "T1": {
   "macro_f1": 0.5226639324368887,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5226639324368887,
   "macro_f1_walidacja": 0.5748324887172642,
   "roznica": -0.05216855628037553,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 68.23529411764706,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 66.11111111111111,
   "werdykt": "obalił"
  }
 },
 "T3": {
  "wersje": [
   "v1_transfer",
   "v1_linear_probe"
  ],
  "roznica_macro_f1": 0.24950689063518106,
  "roznica_przedzial_95": [
   0.18651786367094367,
   0.3100646528704048
  ],
  "odsetek_losowan_bez_przewagi": 0.0,
  "werdykt": "nie obalił"
 },
 "v2_augmentacja": {
  "T1": {
   "macro_f1": 0.7113012356573343,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.7113012356573343,
   "macro_f1_walidacja": 0.7217321796890647,
   "roznica": -0.010430944031730394,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 7.45098039215687,
   "werdykt": "nie obalił"
  },
  "T5": {
   "roznica_pp": 5.0,
   "werdykt": "nie obalił"
  }
 },
 "v3_aktywne_uczenie": {
  "T1": {
   "macro_f1": 0.8111339171684001,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.8111339171684001,
   "macro_f1_walidacja": 0.8116756193542874,
   "roznica": -0.0005417021858873383,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 28.823529411764703,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 10.555555555555555,
   "werdykt": "obalił"
  }
 },
 "v3_kontrola_losowa": {
  "T1": {
   "macro_f1": 0.8351423655847748,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.8351423655847748,
   "macro_f1_walidacja": 0.8283962046970458,
   "roznica": 0.006746160887729058,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 25.294117647058822,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 15.0,
   "werdykt": "obalił"
  }
 },
 "v1_transfer_ziarno_1": {
  "T1": {
   "macro_f1": 0.7649320369289815,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.7649320369289815,
   "macro_f1_walidacja": 0.7668080829502357,
   "roznica": -0.0018760460212542407,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 37.05882352941177,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 28.333333333333332,
   "werdykt": "obalił"
  }
 },
 "v2_augmentacja_ziarno_1": {
  "T1": {
   "macro_f1": 0.7562108661803703,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.7562108661803703,
   "macro_f1_walidacja": 0.815594724474809,
   "roznica": -0.05938385829443871,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 16.274509803921568,
   "werdykt": "nie obalił"
  },
  "T5": {
   "roznica_pp": 5.0,
   "werdykt": "nie obalił"
  }
 },
 "v3_aktywne_uczenie_ziarno_1": {
  "T1": {
   "macro_f1": 0.826802338989589,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.826802338989589,
   "macro_f1_walidacja": 0.8899699324066153,
   "roznica": -0.06316759341702627,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 27.254901960784316,
   "werdykt": "obalił"
  },
  "T5": {
   "roznica_pp": 10.0,
   "werdykt": "nie obalił"
  }
 },
 "v3_kontrola_losowa_ziarno_1": {
  "T1": {
   "macro_f1": 0.79345731677136,
   "macro_f1_zawsze_ok": 0.11764705882352942,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.79345731677136,
   "macro_f1_walidacja": 0.8248662621541599,
   "roznica": -0.031408945382799924,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": 13.137254901960782,
   "werdykt": "nie obalił"
  },
  "T5": {
   "roznica_pp": -1.1111111111111114,
   "werdykt": "nie obalił"
  }
 }
}
```

### test_B: sprawdziany

```json
{
 "v1_transfer": {
  "T1": {
   "macro_f1": 0.500635258216866,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.500635258216866,
   "macro_f1_walidacja": 0.8070920476461189,
   "roznica": -0.3064567894292528,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  },
  "T6": {
   "zbior_odniesienia": "test_A",
   "wady_nazwane_wada_zbior_cieple": {
    "trafione": 109,
    "zdjecia": 300,
    "wartosc": 0.36333333333333334
   },
   "wady_nazwane_wada_odniesienie_zimne": {
    "trafione": 140,
    "zdjecia": 170,
    "wartosc": 0.8235294117647058
   },
   "roznica_pp": 46.01960784313725,
   "werdykt": "obalił"
  },
  "T7": {
   "zbior_odniesienia": "test_A",
   "wady_nazwane_wada_zbior_cieple": {
    "trafione": 109,
    "zdjecia": 300,
    "wartosc": 0.36333333333333334
   },
   "wady_nazwane_wada_odniesienie_cieple": {
    "trafione": 12,
    "zdjecia": 30,
    "wartosc": 0.4
   },
   "ok_do_kontrolera_zbior_cieple": {
    "trafione": 2,
    "zdjecia": 300,
    "wartosc": 0.006666666666666667
   },
   "ok_do_kontrolera_odniesienie_cieple": {
    "trafione": 2,
    "zdjecia": 180,
    "wartosc": 0.011111111111111112
   },
   "roznica_wady_pp": -3.666666666666668,
   "roznica_kontroler_pp": -0.4444444444444444,
   "werdykt": "nie obalił"
  }
 },
 "v2_augmentacja": {
  "T1": {
   "macro_f1": 0.6187225272824184,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6187225272824184,
   "macro_f1_walidacja": 0.7217321796890647,
   "roznica": -0.10300965240664628,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  },
  "T6": {
   "zbior_odniesienia": "test_A",
   "wady_nazwane_wada_zbior_cieple": {
    "trafione": 159,
    "zdjecia": 300,
    "wartosc": 0.53
   },
   "wady_nazwane_wada_odniesienie_zimne": {
    "trafione": 109,
    "zdjecia": 170,
    "wartosc": 0.6411764705882353
   },
   "roznica_pp": 11.117647058823533,
   "werdykt": "nie obalił"
  },
  "T7": {
   "zbior_odniesienia": "test_A",
   "wady_nazwane_wada_zbior_cieple": {
    "trafione": 159,
    "zdjecia": 300,
    "wartosc": 0.53
   },
   "wady_nazwane_wada_odniesienie_cieple": {
    "trafione": 17,
    "zdjecia": 30,
    "wartosc": 0.5666666666666667
   },
   "ok_do_kontrolera_zbior_cieple": {
    "trafione": 10,
    "zdjecia": 300,
    "wartosc": 0.03333333333333333
   },
   "ok_do_kontrolera_odniesienie_cieple": {
    "trafione": 0,
    "zdjecia": 180,
    "wartosc": 0.0
   },
   "roznica_wady_pp": -3.6666666666666625,
   "roznica_kontroler_pp": 3.3333333333333335,
   "werdykt": "nie obalił"
  }
 },
 "v1_transfer_ziarno_1": {
  "T1": {
   "macro_f1": 0.5206379207586838,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5206379207586838,
   "macro_f1_walidacja": 0.7668080829502357,
   "roznica": -0.24617016219155197,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_augmentacja_ziarno_1": {
  "T1": {
   "macro_f1": 0.6121021470768111,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6121021470768111,
   "macro_f1_walidacja": 0.815594724474809,
   "roznica": -0.20349257739799786,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_1_normalizacja": {
  "T1": {
   "macro_f1": 0.5148703879942705,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5148703879942705,
   "macro_f1_walidacja": 0.740685207164811,
   "roznica": -0.22581481917054047,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_1_normalizacja_ziarno_1": {
  "T1": {
   "macro_f1": 0.4793905401956636,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.4793905401956636,
   "macro_f1_walidacja": 0.7746991316517553,
   "roznica": -0.29530859145609173,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_2_tlo": {
  "T1": {
   "macro_f1": 0.5718597944140648,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5718597944140648,
   "macro_f1_walidacja": 0.8368428648119716,
   "roznica": -0.2649830703979068,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_2_tlo_ziarno_1": {
  "T1": {
   "macro_f1": 0.542778868028336,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.542778868028336,
   "macro_f1_walidacja": 0.8182247563644273,
   "roznica": -0.2754458883360913,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_3_barwa": {
  "T1": {
   "macro_f1": 0.5927224881792167,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5927224881792167,
   "macro_f1_walidacja": 0.7968225674108028,
   "roznica": -0.20410007923158613,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_3_barwa_ziarno_1": {
  "T1": {
   "macro_f1": 0.5604275458304412,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5604275458304412,
   "macro_f1_walidacja": 0.8054744290780906,
   "roznica": -0.24504688324764945,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_4_balans": {
  "T1": {
   "macro_f1": 0.5900462315644822,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5900462315644822,
   "macro_f1_walidacja": 0.7816736886725199,
   "roznica": -0.19162745710803764,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_ablacja_4_balans_ziarno_1": {
  "T1": {
   "macro_f1": 0.5583277613300229,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.5583277613300229,
   "macro_f1_walidacja": 0.7836856093323533,
   "roznica": -0.22535784800233039,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_aktywne_uczenie": {
  "T1": {
   "macro_f1": 0.6574592618517879,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6574592618517879,
   "macro_f1_walidacja": 0.8116756193542874,
   "roznica": -0.1542163575024995,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_kontrola_losowa": {
  "T1": {
   "macro_f1": 0.6651331785518242,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6651331785518242,
   "macro_f1_walidacja": 0.8283962046970458,
   "roznica": -0.1632630261452216,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_aktywne_uczenie_ziarno_1": {
  "T1": {
   "macro_f1": 0.6463872430888882,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6463872430888882,
   "macro_f1_walidacja": 0.8899699324066153,
   "roznica": -0.24358268931772709,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_kontrola_losowa_ziarno_1": {
  "T1": {
   "macro_f1": 0.6399955219012088,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6399955219012088,
   "macro_f1_walidacja": 0.8248662621541599,
   "roznica": -0.18487074025295114,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_al": {
  "T1": {
   "macro_f1": 0.6717760532415705,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6717760532415705,
   "macro_f1_walidacja": 0.859629862815731,
   "roznica": -0.18785380957416042,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_al_ziarno_1": {
  "T1": {
   "macro_f1": 0.6480085393128872,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6480085393128872,
   "macro_f1_walidacja": 0.850757630039101,
   "roznica": -0.20274909072621383,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v4_onnx": {
  "T1": {
   "macro_f1": 0.6717760532415705,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.6717760532415705,
   "macro_f1_walidacja": 0.859629862815731,
   "roznica": -0.18785380957416042,
   "werdykt": "obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v4_onnx_int8": {
  "T1": {
   "macro_f1": 0.35333371932240804,
   "macro_f1_zawsze_ok": 0.1111111111111111,
   "werdykt": "nie obalił"
  },
  "T2": {
   "macro_f1_test": 0.35333371932240804,
   "macro_f1_walidacja": 0.38804510451785407,
   "roznica": -0.03471138519544603,
   "werdykt": "nie obalił"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 }
}
```

### test_nowa: sprawdziany

```json
{
 "v3_aktywne_uczenie": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_al": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_aktywne_uczenie_ziarno_1": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_al_ziarno_1": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v1_transfer": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_augmentacja": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_kontrola_losowa": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v1_transfer_ziarno_1": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v2_augmentacja_ziarno_1": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 },
 "v3_kontrola_losowa_ziarno_1": {
  "T1": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T2": {
   "werdykt": "nie dotyczy",
   "powod": "zbiór nowej klasy: macro-F1 sześciu klas nie dotyczy (evals/c3_nowa_wada.py)"
  },
  "T4": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć wad w obu światłach"
  },
  "T5": {
   "roznica_pp": null,
   "werdykt": "nie dotyczy",
   "powod": "zbiór nie ma zdjęć `ok` w obu światłach"
  }
 }
}
```
