# Tabele do docs/c4_edge.md (generuje c4_edge.py)

Środowisko: {'procesor': 'Apple M4', 'rdzenie': 10, 'rdzenie_wydajne': '4', 'rdzenie_energooszczedne': '6', 'pamiec_gb': 34.4, 'system': 'Darwin 25.6.0 arm64', 'python': '3.12.11', 'onnxruntime': '1.32.0', 'opencv': '5.1.0', 'numpy': '2.5.5'}

## Czas całej ścieżki

| Przebieg | Klatki | FPS | FPS najwolniejszego klipu | Klatka: mediana / p99 / maks. [ms] | Dekodowanie [ms/klatkę] | Przygotowanie | Sieć | NMS | ByteTrack + linia | Poza etapami |
|---|---|---|---|---|---|---|---|---|---|---|
| ONNX, co 1, 4 wątki, 40 klipów | 39133 | 110,5 | 101,9 (KL-019) | 8,5 / 18,7 / 55,6 | 0,26 | 0,28 | 8,16 | 0,12 | 0,22 | 0,00 |
| ONNX, co 2, 4 wątki, 40 klipów | 39133 | 213,7 | 199,6 (KL-005) | 7,7 / 15,1 / 64,4 | 0,21 | 0,14 | 4,08 | 0,06 | 0,18 | 0,00 |
| ONNX, co 1, 1 wątki, 10 klipów | 9800 | 78,8 | 77,8 (KL-002) | 12,3 / 22,8 / 51,8 | 0,25 | 0,27 | 11,85 | 0,11 | 0,20 | 0,00 |
| ONNX, co 2, 1 wątki, 10 klipów | 9800 | 154,6 | 149,8 (KL-003) | 11,7 / 16,1 / 47,1 | 0,20 | 0,13 | 5,92 | 0,05 | 0,16 | 0,00 |
| ONNX, co 1, 2 wątki, 10 klipów | 9800 | 98,2 | 97,1 (KL-003) | 9,8 / 18,2 / 49,6 | 0,25 | 0,27 | 9,34 | 0,11 | 0,20 | 0,00 |
| ONNX, co 2, 2 wątki, 10 klipów | 9800 | 191,5 | 185,7 (KL-003) | 9,1 / 13,7 / 47,9 | 0,20 | 0,14 | 4,67 | 0,06 | 0,16 | 0,00 |
| ONNX, co 1, 4 wątki, 10 klipów | 9800 | 109,8 | 106,4 (KL-003) | 8,6 / 17,7 / 55,1 | 0,26 | 0,28 | 8,24 | 0,11 | 0,20 | 0,00 |
| ONNX, co 2, 4 wątki, 10 klipów | 9800 | 213,4 | 205,9 (KL-004) | 7,8 / 14,8 / 55,0 | 0,21 | 0,14 | 4,11 | 0,06 | 0,16 | 0,00 |
| 2 doki naraz: dok_A, co 1, 2 wątki, 10 klipów | 9800 | 73,4 | 70,4 (KL-003) | 12,7 / 32,0 / 60,0 | 0,29 | 0,31 | 12,64 | 0,13 | 0,24 | 0,00 |
| 2 doki naraz: dok_B, co 1, 2 wątki, 10 klipów | 9800 | 73,6 | 72,2 (KL-007) | 12,7 / 31,2 / 62,0 | 0,29 | 0,32 | 12,60 | 0,13 | 0,23 | 0,00 |
| 2 doki naraz: dok_A, co 2, 2 wątki, 10 klipów | 9800 | 145,0 | 135,5 (KL-002) | 10,8 / 23,2 / 51,7 | 0,23 | 0,16 | 6,25 | 0,06 | 0,19 | 0,00 |
| 2 doki naraz: dok_B, co 2, 2 wątki, 10 klipów | 9800 | 144,4 | 136,3 (KL-008) | 9,7 / 24,5 / 51,5 | 0,23 | 0,16 | 6,27 | 0,07 | 0,19 | 0,00 |
| PyTorch CPU, co 1, 4 wątki, 5 klipów | 5700 | 53,0 | 52,7 (KL-004) | 17,6 / 40,3 / 64,2 | 0,27 | 0,00 | 18,32 | 0,00 | 0,27 | 0,00 |

Pamięć szczytowa procesu strumienia [MB]: co 1 dok_A: 353,2; co 1 dok_B: 353,9; co 2 dok_A: 354,8; co 2 dok_B: 353,8

## Błąd liczenia na 40 klipach walidacyjnych (v3b strojony)

| Licznik | Palety: MAE | Palety: dokładnie | Palety: zawyż. / zaniż. | Kartony: MAE | Kartony: dokładnie | Kartony: zawyż. / zaniż. | Błąd operacji |
|---|---|---|---|---|---|---|---|
| ONNX, co 1 | 0,075 | 38 z 40 | 0 / 2 | 0,025 | 39 z 40 | 0 / 1 | 0,100 |
| ONNX, co 2 | 0,275 | 31 z 40 | 1 / 8 | 2,250 | 21 z 40 | 0 / 19 | 2,525 |
| PyTorch (zapisane ramki), co 1 | 0,075 | 38 z 40 | 0 / 2 | 0,025 | 39 z 40 | 0 / 1 | 0,100 |
| PyTorch (zapisane ramki), co 2 | 0,275 | 31 z 40 | 1 / 8 | 2,250 | 21 z 40 | 0 / 19 | 2,525 |
| wpis magazyniera | 0,125 | 38 z 40 | 1 / 1 | 0,050 | 39 z 40 | 0 / 1 | 0,175 |
| dokument WMS | 0,250 | 36 z 40 | 2 / 2 | 0,000 | 40 z 40 | 0 / 0 | 0,250 |

## Klipy, w których co 2 liczy inaczej niż co 1 (ONNX)

| id_klipu | typ | oswietlenie | palety_gt | kartony_gt | paleta_onnx_co_1 | karton_onnx_co_1 | paleta_onnx_co_2 | karton_onnx_co_2 |
|---|---|---|---|---|---|---|---|---|
| KL-004 | PZ | dzien | 27 | 2 | 27.0 | 2.0 | 26.0 | 2.0 |
| KL-005 | PZ | dzien | 20 | 10 | 20.0 | 10.0 | 19.0 | 10.0 |
| KL-007 | WZ | dzien | 25 | 13 | 25.0 | 13.0 | 25.0 | 10.0 |
| KL-010 | WZ | dzien | 15 | 15 | 15.0 | 15.0 | 15.0 | 3.0 |
| KL-011 | PZ | dzien | 4 | 36 | 4.0 | 36.0 | 4.0 | 35.0 |
| KL-012 | WZ | noc | 13 | 18 | 13.0 | 18.0 | 13.0 | 11.0 |
| KL-014 | PZ | dzien | 8 | 35 | 8.0 | 35.0 | 6.0 | 34.0 |
| KL-016 | PZ | noc | 4 | 10 | 4.0 | 10.0 | 3.0 | 10.0 |
| KL-017 | PZ | pod_slonce | 6 | 13 | 6.0 | 13.0 | 6.0 | 5.0 |
| KL-018 | PZ | pod_slonce | 22 | 26 | 20.0 | 26.0 | 20.0 | 25.0 |
| KL-019 | WZ | noc | 5 | 11 | 5.0 | 10.0 | 6.0 | 11.0 |
| KL-022 | WZ | mokra_posadzka | 23 | 24 | 23.0 | 24.0 | 23.0 | 14.0 |
| KL-023 | WZ | mokra_posadzka | 29 | 28 | 29.0 | 28.0 | 29.0 | 18.0 |
| KL-026 | WZ | dzien | 13 | 25 | 13.0 | 25.0 | 13.0 | 19.0 |
| KL-027 | PZ | noc | 15 | 22 | 15.0 | 22.0 | 15.0 | 20.0 |
| KL-029 | WZ | mokra_posadzka | 9 | 17 | 9.0 | 17.0 | 9.0 | 13.0 |
| KL-031 | PZ | noc | 9 | 29 | 9.0 | 29.0 | 9.0 | 28.0 |
| KL-032 | PZ | pod_slonce | 19 | 36 | 19.0 | 36.0 | 18.0 | 35.0 |
| KL-033 | PZ | noc | 4 | 36 | 4.0 | 36.0 | 4.0 | 32.0 |
| KL-034 | PZ | noc | 20 | 15 | 20.0 | 15.0 | 20.0 | 14.0 |
| KL-035 | PZ | dzien | 27 | 29 | 27.0 | 29.0 | 26.0 | 20.0 |
| KL-039 | WZ | noc | 23 | 17 | 23.0 | 17.0 | 23.0 | 11.0 |
| KL-040 | PZ | noc | 21 | 22 | 21.0 | 22.0 | 21.0 | 19.0 |

## Przyczyny (zapisane ramki PyTorch; minimalne IoU dopasowania 0.3)

| Klasa | IoU toru, odstęp 1: mediana / poniżej progu | IoU toru, odstęp 2: mediana / poniżej progu | co 1: tory / długie / suma salda | co 2: tory / długie / suma salda |
|---|---|---|---|---|
| paleta | 0,894 / 0,0% (26709 par) | 0,803 / 0,0% (26056 par) | 678 / 608 / 554 | 651 / 603 / 548 |
| karton | 0,684 / 0,1% (39968 par) | 0,458 / 6,6% (38449 par) | 1529 / 1103 / 700 | 1750 / 1063 / 611 |

## Sprawdziany

```json
{
 "E3": {
  "fps": 110.5071779381043,
  "fps_najwolniejszego_klipu": 101.86596384320488,
  "obalil": false
 },
 "E7": {
  "iloraz": 1.9339949138131356,
  "obalil": false
 },
 "E4": {
  "fps": {
   "dok_A": 73.39003691077325,
   "dok_B": 73.57155155272298
  },
  "fps_najwolniejszego_klipu": {
   "dok_A": 70.4429610493444,
   "dok_B": 72.22054193163984
  },
  "obalil": false
 },
 "E8": {
  "co_1": {
   "sciezka": 110.04990030709557,
   "watki": 109.75621706724594,
   "roznica_wzgledna": -0.002668637036745136
  },
  "co_2": {
   "sciezka": 211.90182187982356,
   "watki": 213.4393006703164,
   "roznica_wzgledna": 0.007255618554166121
  },
  "obalil": false
 },
 "E9": {
  "fps_onnx": 109.9235371061442,
  "fps_pytorch": 53.03602590233263,
  "iloraz": 2.072620171589997,
  "obalil": false
 },
 "E1": {
  "pary": 91352,
  "ramki_pt": 91352,
  "ramki_onnx": 91352,
  "udzial_pt": 1.0,
  "udzial_onnx": 1.0,
  "roznica_pewnosci_mediana": 1.7881393432617188e-07,
  "roznica_pewnosci_maks": 2.7120113372802734e-05,
  "klipy_z_brakami": [],
  "obalil": false
 },
 "E2": {
  "klipy_z_inna_liczba": [],
  "obalil": false
 },
 "E5": {
  "roznica": {
   "wartosc": 2.425,
   "od": 1.4000000000000001,
   "do": 3.5999999999999996
  },
  "obalil": true
 },
 "E6": {
  "roznica": {
   "wartosc": 2.425,
   "od": 1.4000000000000001,
   "do": 3.5999999999999996
  },
  "obalil_pt": true,
  "obalil": false
 }
}
```
