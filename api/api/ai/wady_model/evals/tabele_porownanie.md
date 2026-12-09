# Tabele szczegółowe porównania Wad płytek (generuje api/api/ai/wady_model/evals/porownanie.py)

### test_A: klasy (czułość / F1)

| Klasa | Zdjęcia | v1_transfer: czułość | v1_linear_probe: czułość | v1_transfer: F1 | v1_linear_probe: F1 |
|---|---|---|---|---|---|
| ok | 240 | 0,925 | 0,829 | 0,871 | 0,791 |
| pekniecie | 40 | 0,750 | 0,400 | 0,845 | 0,457 |
| odprysk | 40 | 0,925 | 0,600 | 0,949 | 0,706 |
| plama_szkliwa | 40 | 0,775 | 0,525 | 0,873 | 0,583 |
| odchylka_odcienia | 40 | 0,475 | 0,350 | 0,559 | 0,301 |
| wypaczenie | 40 | 0,550 | 0,275 | 0,537 | 0,297 |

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

### test_A: według światła

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v1_transfer | zimne (linia 1) | 230 | 74,8% | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) |
| v1_transfer | ciepłe (linie 2, 3) | 210 | 90,0% | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 z 180 (1,1%) |
| v1_linear_probe | zimne (linia 1) | 230 | 44,8% | 133 z 170 (78,2%) | 57 z 68 (83,8%) | 40 z 60 (66,7%) |
| v1_linear_probe | ciepłe (linie 2, 3) | 210 | 86,7% | 3 z 30 (10,0%) | 3 z 12 (25,0%) | 1 z 180 (0,6%) |

### test_A: test a walidacja (te same miary, ten sam kod)

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_A | 440 | 0,820 | 0,772 | 73 z 80 (91,2%) | 18 z 240 (7,5%) | 170 z 440 (38,6%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | walidacja | 330 | 0,694 | 0,575 | 44 z 61 (72,1%) | 21 z 180 (11,7%) | 123 z 330 (37,3%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A | 440 | 0,648 | 0,523 | 60 z 80 (75,0%) | 41 z 240 (17,1%) | 177 z 440 (40,2%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_A | 440 | 0,545 | 0,118 | 0 z 80 (0,0%) | 0 z 240 (0,0%) | 0 z 440 (0,0%) |

### test_B: klasy (czułość / F1)

| Klasa | Zdjęcia | v1_transfer: czułość | v1_transfer: F1 |
|---|---|---|---|
| ok | 300 | 0,993 | 0,755 |
| pekniecie | 60 | 0,550 | 0,695 |
| odprysk | 60 | 0,700 | 0,824 |
| plama_szkliwa | 60 | 0,500 | 0,667 |
| odchylka_odcienia | 60 | 0,033 | 0,063 |
| wypaczenie | 60 | 0,000 | 0,000 |

### test_B: macierz pomyłek `v1_transfer` (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 0 | 1 | 1 |
| pekniecie | 27 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 16 | 2 | 42 | 0 | 0 | 0 |
| plama_szkliwa | 30 | 0 | 0 | 30 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### test_B: według światła

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v1_transfer | zimne (linia 1) | 0 | – | 0 z 0 (–) | 0 z 0 (–) | 0 z 0 (–) |
| v1_transfer | ciepłe (linie 2, 3) | 600 | 67,5% | 109 z 300 (36,3%) | 77 z 120 (64,2%) | 2 z 300 (0,7%) |

### test_B: test a walidacja (te same miary, ten sam kod)

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_B | 600 | 0,675 | 0,501 | 77 z 120 (64,2%) | 2 z 300 (0,7%) | 111 z 600 (18,5%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_B | 600 | 0,500 | 0,111 | 0 z 120 (0,0%) | 0 z 300 (0,0%) | 0 z 600 (0,0%) |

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
 }
}
```
