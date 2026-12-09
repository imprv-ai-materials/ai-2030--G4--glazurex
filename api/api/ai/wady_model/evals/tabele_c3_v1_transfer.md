# Tabele raportu docs/c3_v1_transfer.md (generuje api/api/ai/wady_model/evals/c3_v1_transfer.py)

### Ustawienia uczenia (artefakty.json)

| Ustawienie | Wartość |
|---|---|
| Sieć i wagi startowe | efficientnet_b0.ra_in1k, timm/efficientnet_b0.ra_in1k (ImageNet-1k, Hugging Face Hub) |
| Klasy (wyjście) | ok, pekniecie, odprysk, plama_szkliwa, odchylka_odcienia, wypaczenie |
| Wejście | 320 × 320 px, normalizacja ImageNet (średnia 0,485; 0,456; 0,406, odchylenie 0,229; 0,224; 0,225), augmentacja: brak |
| Podział | api/api/ai/wady_model/evals/podzial_walidacji.json: ucząca 1 870, walidacja 330 |
| Faza: sama głowica | 5 epok, lr 0,001, reszta sieci zamrożona, tryb eval |
| Faza: cała sieć | 15 epok, lr 0,0001, harmonogram lr: brak (stały) |
| Optymalizacja | AdamW, zanik wag 0,01, partia 32, strata: entropia krzyżowa, bez wag klas, ziarno 0 |
| Zapisany model | po ostatniej epoce |
| Urządzenie i czas uczenia | mps, 14,8 min |
| Biblioteki | torch 2.15.0, timm 1.0.32, numpy 2.5.5, scikit-learn 1.9.1, safetensors 0.8.0 |

### Podział treningu (część ucząca i walidacja w warstwach klasa × linia)

| Klasa | ucząca: linia 1 | ucząca: linia 2 | ucząca: linia 3 | walidacja: linia 1 | walidacja: linia 2 | walidacja: linia 3 |
|---|---|---|---|---|---|---|
| ok | 255 | 377 | 388 | 45 | 66 | 69 |
| pekniecie | 144 | 11 | 14 | 26 | 2 | 3 |
| odprysk | 145 | 14 | 11 | 25 | 3 | 2 |
| plama_szkliwa | 145 | 14 | 12 | 25 | 2 | 2 |
| odchylka_odcienia | 144 | 12 | 14 | 26 | 2 | 2 |
| wypaczenie | 145 | 15 | 10 | 25 | 3 | 2 |

### Przebieg uczenia (ziarno 0)

| Epoka | Faza | lr | Strata: ucząca | Strata: walidacja | Trafność: ucząca | Trafność: walidacja | Macro-F1: walidacja |
|---|---|---|---|---|---|---|---|
| 1 | głowica | 0,001 | 2,293 | 1,414 | 0,407 | 0,515 | 0,251 |
| 2 | głowica | 0,001 | 1,250 | 1,156 | 0,575 | 0,600 | 0,364 |
| 3 | głowica | 0,001 | 1,059 | 1,057 | 0,635 | 0,633 | 0,427 |
| 4 | głowica | 0,001 | 0,968 | 0,989 | 0,671 | 0,642 | 0,455 |
| 5 | głowica | 0,001 | 0,904 | 0,941 | 0,689 | 0,694 | 0,575 |
| 6 | cała sieć | 0,0001 | 1,925 | 1,111 | 0,530 | 0,676 | 0,545 |
| 7 | cała sieć | 0,0001 | 0,586 | 0,810 | 0,796 | 0,758 | 0,657 |
| 8 | cała sieć | 0,0001 | 0,312 | 0,721 | 0,899 | 0,779 | 0,718 |
| 9 | cała sieć | 0,0001 | 0,161 | 0,678 | 0,959 | 0,788 | 0,715 |
| 10 | cała sieć | 0,0001 | 0,107 | 0,617 | 0,977 | 0,806 | 0,755 |
| 11 | cała sieć | 0,0001 | 0,070 | 0,585 | 0,986 | 0,815 | 0,764 |
| 12 | cała sieć | 0,0001 | 0,049 | 0,592 | 0,991 | 0,836 | 0,792 |
| 13 | cała sieć | 0,0001 | 0,042 | 0,633 | 0,992 | 0,827 | 0,776 |
| 14 | cała sieć | 0,0001 | 0,035 | 0,669 | 0,993 | 0,827 | 0,781 |
| 15 | cała sieć | 0,0001 | 0,026 | 0,587 | 0,994 | 0,848 | 0,817 |
| 16 | cała sieć | 0,0001 | 0,021 | 0,560 | 0,996 | 0,864 | 0,829 |
| 17 | cała sieć | 0,0001 | 0,017 | 0,611 | 0,997 | 0,839 | 0,793 |
| 18 | cała sieć | 0,0001 | 0,020 | 0,569 | 0,996 | 0,855 | 0,829 |
| 19 | cała sieć | 0,0001 | 0,018 | 0,618 | 0,996 | 0,845 | 0,809 |
| 20 | cała sieć | 0,0001 | 0,011 | 0,584 | 0,998 | 0,848 | 0,807 |

### Miary na walidacji

| Model | Zdjęcia | Trafność | Macro-F1 | Trafność zrównoważona |
|---|---|---|---|---|
| Wady płytek v1, ziarno 0 (wersja) | 330 | 0,848 | 0,807 | 0,760 |
| to samo, ziarno 1 (sprawdzian W4) | 330 | 0,827 | 0,767 | 0,716 |
| linia bazowa: zawsze `ok` | 330 | 0,545 | 0,118 | 0,167 |

### Klasy na walidacji (ziarno 0)

| Klasa | Zdjęcia | Precyzja | Czułość | F1 |
|---|---|---|---|---|
| ok | 180 | 0,823 | 0,956 | 0,884 |
| pekniecie | 31 | 1,000 | 0,774 | 0,873 |
| odprysk | 30 | 1,000 | 0,933 | 0,966 |
| plama_szkliwa | 29 | 1,000 | 0,862 | 0,926 |
| odchylka_odcienia | 30 | 0,789 | 0,500 | 0,612 |
| wypaczenie | 30 | 0,640 | 0,533 | 0,582 |

### Macierz pomyłek na walidacji (wiersz: prawdziwa klasa, kolumna: przewidziana)

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 172 | 0 | 0 | 0 | 2 | 6 |
| pekniecie | 5 | 24 | 0 | 0 | 0 | 2 |
| odprysk | 2 | 0 | 28 | 0 | 0 | 0 |
| plama_szkliwa | 3 | 0 | 0 | 25 | 1 | 0 |
| odchylka_odcienia | 14 | 0 | 0 | 0 | 15 | 1 |
| wypaczenie | 13 | 0 | 0 | 0 | 1 | 16 |

### Wada czy ok według światła (W2)

| Światło | Zdjęcia | Trafność (6 klas) | Trafność wada/ok | Wady uznane za wadę | Ok uznane za wadę | Wady krytyczne uznane za ok |
|---|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | 158 | 89,9% | 89,9% | 8 z 23 (34,8%) | 1 z 135 (0,7%) | 4 z 10 |
| zimne (linia 1) | 172 | 80,2% | 83,1% | 105 z 127 (82,7%) | 7 z 45 (15,6%) | 3 z 51 |
| razem | 330 | 84,8% | 86,4% | 113 z 150 (75,3%) | 8 z 180 (4,4%) | 7 z 61 |

### Wada czy ok według światła, ziarno 1 (opis, bez progu)

| Światło | Zdjęcia | Trafność (6 klas) | Trafność wada/ok | Wady uznane za wadę | Ok uznane za wadę | Wady krytyczne uznane za ok |
|---|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | 158 | 90,5% | 91,1% | 9 z 23 (39,1%) | 0 z 135 (0,0%) | 3 z 10 |
| zimne (linia 1) | 172 | 75,6% | 77,3% | 95 z 127 (74,8%) | 7 z 45 (15,6%) | 4 z 51 |
| razem | 330 | 82,7% | 83,9% | 104 z 150 (69,3%) | 7 z 180 (3,9%) | 7 z 61 |

### Trafność według partii (W3)

| Partia zdjęcia ma zdjęcie w części uczącej | Zdjęcia | W tym wady | W tym linia 1 | Trafne (6 klas) | Trafność |
|---|---|---|---|---|---|
| nie | 199 | 70 | 85 | 179 | 89,9% |
| tak | 131 | 80 | 87 | 101 | 77,1% |

### Trafność według partii w warstwach światło × wada/ok (wyjaśnienie W3, bez progu)

| Światło | Klasa | Partia w części uczącej | Zdjęcia | Trafne (6 klas) | Trafność |
|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | ok | nie | 103 | 102 | 99,0% |
| ciepłe (linie 2, 3) | ok | tak | 32 | 32 | 100,0% |
| ciepłe (linie 2, 3) | wada | nie | 11 | 6 | 54,5% |
| ciepłe (linie 2, 3) | wada | tak | 12 | 2 | 16,7% |
| zimne (linia 1) | ok | nie | 26 | 21 | 80,8% |
| zimne (linia 1) | ok | tak | 19 | 17 | 89,5% |
| zimne (linia 1) | wada | nie | 59 | 50 | 84,7% |
| zimne (linia 1) | wada | tak | 68 | 50 | 73,5% |

### Zdjęcia z przerobionym światłem (W5)

| Zdjęcia walidacji | Zdjęcia | Uznane za wadę: przed | Uznane za wadę: po | Zmiana decyzji |
|---|---|---|---|---|
| wady z linii 1, przerobione na ciepłe światło | 127 | 105 | 105 | wada → ok: 14 (11,0%) |
| ok z linii 2 i 3, przerobione na zimne światło | 135 | 1 | 19 | ok → wada: 19 (14,1%) |

### Sprawdziany

```json
{
 "W1": {
  "najczestsza_klasa": "ok",
  "macro_f1_bazowej": 0.11764705882352942,
  "macro_f1_modelu": 0.8070920476461189,
  "werdykt": "nie obalił"
 },
 "W2a": {
  "regula": {
   "linia 1": "wada",
   "linia 2": "ok",
   "linia 3": "ok"
  },
  "trafnosc_reguly": 0.793939393939394,
  "trafnosc_modelu": 0.8636363636363636,
  "werdykt": "nie obalił"
 },
 "W2b": {
  "czulosc_zimne": 0.8267716535433071,
  "czulosc_cieple": 0.34782608695652173,
  "roznica_pp": 47.89455665867853,
  "werdykt": "obalił"
 },
 "W2c": {
  "alarmy_zimne": 0.15555555555555556,
  "alarmy_cieple": 0.007407407407407408,
  "roznica_pp": 14.814814814814813,
  "werdykt": "obalił"
 },
 "W3": {
  "roznica_pp": -12.850512102497225,
  "werdykt": "obalił"
 },
 "W4": {
  "macro_f1_ziarno_0": 0.8070920476461189,
  "macro_f1_ziarno_1": 0.7668080829502357,
  "roznica": -0.040283964695883134,
  "zgodne_przewidywania": 0.8757575757575757,
  "werdykt": "nie obalił"
 },
 "W5": {
  "mnozniki": {
   "zimne_na_cieple": [
    0.7843,
    0.7121,
    0.6179
   ],
   "cieple_na_zimne": [
    1.275,
    1.4043,
    1.6184
   ]
  },
  "wady_linii_1_pod_cieplym": {
   "zdjecia": 127,
   "wada_przed": 105,
   "wada_po": 105,
   "zmiana_decyzji": 14,
   "odsetek_zmian": 0.11023622047244094
  },
  "ok_linii_2_3_pod_zimnym": {
   "zdjecia": 135,
   "wada_przed": 1,
   "wada_po": 19,
   "zmiana_decyzji": 19,
   "odsetek_zmian": 0.14074074074074075
  },
  "werdykt": "obalił"
 }
}
```
