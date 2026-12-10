# Tabele raportu C4 (docs/c4_dane.md)

Wygenerowane przez `c4_dane.py`. Nie edytować ręcznie.

### Tabela 2. Zbiory w data/wideo

| Zbiór | Pliki | Format | Rozdzielczość (px) | fps | Nagrania | Klatek na nagranie | Oświetlenie | Prawda (liczenie ręczne, anotacje) | MB |
|---|---|---|---|---|---|---|---|---|---|
| klipy: walidacja | 40 MP4 | H.264 | 640 × 360 | 15 | 40 | 450-1 800 | dzien, mokra_posadzka, noc, pod_slonce | klipy_walidacja_gt: 40 wierszy | 24,8 |
| klipy: test | 160 MP4 | H.264 | 640 × 360 | 15 | 160 | 450-1 800 | dzien, mokra_posadzka, noc, pod_slonce | klipy_test_gt: zamknięte, nieotwierane | 98,2 |
| klatki_v1 | 80 JPEG | JPEG | 1280 × 720 | – | brak w danych | – | brak w danych | liczby_obiektow: palety i kartony na klatce | 12,6 |
| klatki_anotacja: trening | 420 JPEG | JPEG | 1280 × 720 | – | 84 | 5 | dzien, mokra_posadzka, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 66,2 |
| klatki_anotacja: walidacja | 90 JPEG | JPEG | 1280 × 720 | – | 18 | 5 | dzien, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 14,2 |
| klatki_anotacja: test | 90 JPEG | JPEG | 1280 × 720 | – | 18 | 5 | dzien, mokra_posadzka, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 13,4 |
| test_noc | 60 JPEG | JPEG | 1280 × 720 | – | 12 | 5 | noc według nazwy, niesprawdzone | labels, coco.json: zamknięte, nieotwierane | 13,5 |

### Tabela 3a. Klipy: liczba, fps, klatki i długość

| Klipy | Liczba | Doki | fps | Klatki: min | Klatki: mediana | Klatki: max | Długość (s): min | Długość (s): 1. kwartyl | Długość (s): mediana | Długość (s): 3. kwartyl | Długość (s): max | Nagrania razem (min) | Klipy 30-120 s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| walidacja | 40 | 16 | 15 | 450 | 902 | 1 800 | 30,0 | 40,9 | 60,1 | 87,4 | 120,0 | 43,5 | 40 (100,0%) |
| test | 160 | 20 | 15 | 450 | 931 | 1 800 | 30,0 | 42,3 | 62,0 | 80,0 | 120,0 | 171,2 | 160 (100,0%) |
| PZ | 100 | 8 | 15 | 450 | 950 | 1 800 | 30,0 | 42,1 | 63,3 | 80,5 | 120,0 | 106,5 | 100 (100,0%) |
| WZ | 100 | 12 | 15 | 450 | 908 | 1 800 | 30,0 | 40,8 | 60,5 | 86,4 | 120,0 | 108,2 | 100 (100,0%) |
| razem | 200 | 20 | 15 | 450 | 931 | 1 800 | 30,0 | 42,0 | 62,0 | 81,9 | 120,0 | 214,7 | 200 (100,0%) |

### Tabela 3b. Klipy: długość w przedziałach

| Długość klipu | walidacja | test | razem |
|---|---|---|---|
| poniżej 30 s | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) |
| 30-60 s | 20 (50,0%) | 73 (45,6%) | 93 (46,5%) |
| 60-90 s | 12 (30,0%) | 60 (37,5%) | 72 (36,0%) |
| 90-120 s | 8 (20,0%) | 27 (16,9%) | 35 (17,5%) |
| powyżej 120 s | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) |

### Tabela 3c. Klipy: doki w typach operacji

| Typ | Klipy | Doki | Numery doków | Doki z klipem walidacyjnym |
|---|---|---|---|---|
| PZ | 100 | 8 | 13, 14, 15, 16, 17, 18, 19, 20 | 7 |
| WZ | 100 | 12 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | 9 |

### Tabela 4. Klipy: oświetlenie i typ operacji (sprawdzian W7)

| Oświetlenie | walidacja: PZ | walidacja: WZ | walidacja: razem | test: PZ | test: WZ | test: razem | razem |
|---|---|---|---|---|---|---|---|
| dzien | 10 | 7 | 17 (42,5%) | 33 | 40 | 73 (45,6%) | 90 (45,0%) |
| noc | 7 | 6 | 13 (32,5%) | 32 | 25 | 57 (35,6%) | 70 (35,0%) |
| pod_slonce | 4 | 1 | 5 (12,5%) | 9 | 10 | 19 (11,9%) | 24 (12,0%) |
| mokra_posadzka | 1 | 4 | 5 (12,5%) | 4 | 7 | 11 (6,9%) | 16 (8,0%) |
| razem | 22 | 18 | 40 | 78 | 82 | 160 | 200 |

### Tabela 5. Klipy: oświetlenie a godzina rozpoczęcia operacji w WMS (sprawdzian W5)

| Oświetlenie | Klipy | Start 00:00-03:59 | Start 04:00-09:59 | Start 10:00-15:59 | Start 16:00-19:59 | Start 20:00-23:59 | Najwcześniejszy start | Najpóźniejszy start | Operacje od | Operacje do |
|---|---|---|---|---|---|---|---|---|---|---|
| dzien | 90 | 0 | 28 | 49 | 13 | 0 | 06:20 | 18:42 | 2025-10-02 | 2026-09-26 |
| noc | 70 | 0 | 11 | 7 | 31 | 21 | 06:16 | 21:31 | 2025-10-03 | 2026-09-25 |
| pod_slonce | 24 | 0 | 11 | 10 | 3 | 0 | 06:22 | 19:24 | 2025-10-10 | 2026-09-25 |
| mokra_posadzka | 16 | 0 | 5 | 8 | 3 | 0 | 07:08 | 18:41 | 2025-10-02 | 2026-07-31 |

### Tabela 5b. Klipy noc i dzień: pora rozpoczęcia operacji w miesiącach

| Miesiąc | noc: klipy | noc: start operacji | dzien: klipy | dzien: start operacji |
|---|---|---|---|---|
| styczeń | 7 | 06:35-20:45 | 2 | 11:58-12:22 |
| luty | 9 | 15:41-21:07 | 4 | 08:30-11:30 |
| marzec | 6 | 17:03-20:52 | 13 | 07:56-16:39 |
| kwiecień | 1 | 20:26-20:26 | 11 | 06:59-17:43 |
| maj | 3 | 19:53-21:31 | 7 | 07:37-17:06 |
| czerwiec | 3 | 20:14-21:30 | 13 | 06:20-18:42 |
| lipiec | 3 | 20:04-21:02 | 11 | 06:41-15:04 |
| sierpień | 2 | 19:16-20:40 | 12 | 07:15-18:34 |
| wrzesień | 3 | 07:20-20:35 | 4 | 10:15-14:33 |
| październik | 14 | 06:34-21:18 | 3 | 08:51-12:03 |
| listopad | 10 | 06:16-20:30 | 7 | 09:38-13:23 |
| grudzień | 9 | 07:17-18:38 | 3 | 11:40-12:15 |

### Tabela 5c. Klipy, przez które W5 obalił

| Klip | Część | Typ | Oświetlenie | Start operacji | Koniec operacji | Jasność klipu (mediana) |
|---|---|---|---|---|---|---|
| KL-031 | walidacja | PZ | noc | 2025-11-06 15:00 | 2025-11-06 15:26 | 70,0 |
| KL-003 | walidacja | WZ | noc | 2025-11-10 14:55 | 2025-11-10 15:18 | 70,1 |
| KL-136 | test | PZ | noc | 2025-11-12 14:57 | 2025-11-12 15:40 | nie mierzono (klip testowy) |
| KL-120 | test | PZ | noc | 2025-12-10 14:19 | 2025-12-10 14:58 | nie mierzono (klip testowy) |
| KL-111 | test | PZ | noc | 2025-12-23 14:54 | 2025-12-23 15:16 | nie mierzono (klip testowy) |
| KL-164 | test | WZ | noc | 2026-01-10 14:26 | 2026-01-10 14:58 | nie mierzono (klip testowy) |
| KL-185 | test | PZ | noc | 2026-02-13 15:41 | 2026-02-13 16:11 | nie mierzono (klip testowy) |

### Tabela 6a. Klipy a operacje WMS (sprawdziany W3, W4)

| Klipy | Liczba | Z operacją w WMS | Operacja wskazuje ten klip | Typ i dok zgodne | Liczby palet i kartonów zgodne | Klip dłuższy niż operacja | Operacja (min): min | Operacja (min): mediana | Operacja (min): max | Klip / operacja: mediana | Klip / operacja: max | Operacje od | Operacje do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| walidacja | 40 | 40 | 40 | 40 | 40 | 0 | 13,0 | 26,0 | 55,0 | 3,7% | 5,7% | 2025-10-02 | 2026-09-25 |
| test | 160 | 160 | 160 | 160 | 160 | 0 | 11,0 | 28,0 | 59,0 | 3,6% | 5,6% | 2025-10-02 | 2026-09-26 |
| razem | 200 | 200 | 200 | 200 | 200 | 0 | 11,0 | 28,0 | 59,0 | 3,7% | 5,7% | 2025-10-02 | 2026-09-26 |

### Tabela 6b. Operacje WMS z klipem (sprawdzian W3)

| Operacje WMS z id_klipu | Klip spoza klipy_metadane | Klip wskazuje inną operację |
|---|---|---|
| 200 | 0 | 0 |

### Tabela 7a. Klipy: palety i kartony według dokumentu i wpisane przez magazyniera

| Typ | Klipy | Palety wg dokumentu: min / mediana / max | Palety wg dokumentu: suma | Kartony wg dokumentu: min / mediana / max | Kartony wg dokumentu: suma | Klipy bez palet | Klipy bez kartonów | Palety wpisane ≠ dokument | Wpisane − dokument (palety) | Kartony wpisane ≠ dokument | Wpisane − dokument (kartony) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PZ | 100 | 2 / 14,0 / 30 | 1 457 | 0 / 15,0 / 36 | 1 577 | 0 | 7 | 8 (8,0%) | od −3 do 3 | 4 (4,0%) | od −3 do 2 |
| WZ | 100 | 2 / 12,0 / 30 | 1 381 | 0 / 14,0 / 35 | 1 473 | 0 | 6 | 8 (8,0%) | od −3 do 3 | 5 (5,0%) | od −2 do 2 |
| razem | 200 | 2 / 13,0 / 30 | 2 838 | 0 / 14,0 / 36 | 3 050 | 0 | 13 | 16 (8,0%) | od −3 do 3 | 9 (4,5%) | od −3 do 2 |

### Tabela 7b. Klipy a wszystkie operacje WMS (sprawdzian W13)

| Cecha operacji | Klipy z cechą | Operacje WMS z cechą | p (test dwumianowy) | Werdykt |
|---|---|---|---|---|
| przyjęcie (PZ) | 100 (50,0%) | 42 324 (46,0%) | 0,257 | nie obalił |
| spór z przewoźnikiem w wms_spory | 3 (1,5%) | 360 (0,4%) | 0,045 | nie obalił |
| magazynier wpisał inne liczby niż dokument | 25 (12,5%) | 1 199 (1,3%) | < 0,001 | obalił |

### Tabela 8. Linia licząca (sprawdzian W6)

| Klipy | Doki | Różne linie | x (px): od-do | y (px): od-do | Długość linii (px): od-do | Największe pochylenie (px) | Linie poza kadrem | Kierunek do hali | Inny kierunek |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 20 | 196 | 192,0-448,0 | 154,3-170,0 | 256,0-256,0 | 5,7 | 0 | 0,1 | 0 |

### Tabela 9. klatki_v1: obiekty na klatce według liczby_obiektow (sprawdzian W11)

| Gęstość (obiekty na klatce) | Klatki | Obiekty: min / mediana / max | Palety razem | Kartony razem | Klatki z paletami | Klatki z kartonami | obiektow ≠ palety + kartony | Gęstość niezgodna z obiektow |
|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 1 / 3,0 / 5 | 42 | 37 | 20 | 18 | 0 | 0 |
| 6-15 | 30 | 6 / 8,0 / 13 | 118 | 124 | 26 | 26 | 0 | 0 |
| > 15 | 20 | 16 / 18,0 / 20 | 92 | 263 | 18 | 20 | 0 | 0 |
| razem | 80 | 1 / 7,0 / 20 | 252 | 424 | 64 | 64 | 0 | 0 |

### Tabela 10. klatki_anotacja: podział grupowy i oświetlenie (sprawdzian W12)

| Część | Nagrania | Klatki | dzien | noc | pod_slonce | mokra_posadzka | Anotatorzy |
|---|---|---|---|---|---|---|---|
| trening | 84 | 420 | 215 (51,2%); nagrań 43 | 110 (26,2%); nagrań 22 | 55 (13,1%); nagrań 11 | 40 (9,5%); nagrań 8 | A, B |
| walidacja | 18 | 90 | 55 (61,1%); nagrań 11 | 25 (27,8%); nagrań 5 | 10 (11,1%); nagrań 2 | 0 (0,0%); nagrań 0 | A, B |
| test | 18 | 90 | 60 (66,7%); nagrań 12 | 15 (16,7%); nagrań 3 | 5 (5,6%); nagrań 1 | 10 (11,1%); nagrań 2 | A, B |
| razem | 120 | 600 | 330 (55,0%); nagrań 66 | 150 (25,0%); nagrań 30 | 70 (11,7%); nagrań 14 | 50 (8,3%); nagrań 10 | A, B |

### Tabela 11. Jasność klatek w oświetleniach (sprawdzian K1)

| Źródło | Oświetlenie | Klatki albo klipy | Jasność: min | Jasność: mediana | Jasność: max | Próg noc/dzień | Reguła trafnie (noc i dzień) |
|---|---|---|---|---|---|---|---|
| klatki_anotacja: trening | dzien | 215 | 132,4 | 151,8 | 172,1 | 111,6 | 100,0% |
| klatki_anotacja: trening | noc | 110 | 60,2 | 71,4 | 82,2 | 111,6 | 100,0% |
| klatki_anotacja: trening | pod_slonce | 55 | 134,1 | 152,2 | 173,8 | – | – |
| klatki_anotacja: trening | mokra_posadzka | 40 | 127,4 | 141,7 | 153,8 | – | – |
| klipy: walidacja | dzien | 17 | 147,5 | 152,9 | 155,6 | 111,9 | 100,0% |
| klipy: walidacja | noc | 13 | 70,0 | 71,0 | 72,3 | 111,9 | 100,0% |
| klipy: walidacja | pod_slonce | 5 | 159,3 | 165,4 | 165,5 | – | – |
| klipy: walidacja | mokra_posadzka | 5 | 139,1 | 140,4 | 141,0 | – | – |

### Tabela 12a. Pliki klipów a klipy_metadane (sprawdziany W1, W2)

| Wiersze klipy_metadane | Powtórzone id_klipu | Pliki MP4 | Wiersze bez pliku | Pliki bez wiersza | Kodek inny niż H.264 | Inne niż 640 × 360 | fps inne niż 15 | Klatki: nagłówek, odczyt i klatek różne | klatek / 15 różne od czas_s o ponad 0,05 s |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

### Tabela 12b. Pliki klatek (sprawdzian W8)

| Zbiór | Klatki | Inne niż JPEG 1280 × 720 RGB | Wymiary w COCO inne niż w pliku |
|---|---|---|---|
| klatki_v1 | 80 | 0 | – |
| klatki_anotacja | 600 | 0 | 0 |
| test_noc | 60 | 0 | – |

### Tabela 12c. Klatki a ich opisy (sprawdzian W9)

| Zbiór | Opis | Klatki (nagrania) | Opisy | Bez opisu | Opis bez klatki | Powtórzone opisy | Nagranie w COCO inne niż w nazwie |
|---|---|---|---|---|---|---|---|
| klatki_v1 | liczby_obiektow | 80 | 80 | 0 | 0 | 0 | 0 |
| klatki_anotacja | YOLO TXT | 600 | 600 | 0 | 0 | 0 | 0 |
| klatki_anotacja | COCO zespołu (images) | 600 | 600 | 0 | 0 | 0 | 0 |
| klatki_anotacja | podzial_grupowy (nagrania) | 120 | 120 | 0 | 0 | 0 | 0 |
| test_noc | labels (same nazwy plików) | 60 | 60 | 0 | 0 | 0 | 0 |

### Tabela 12d. Kopie plików bajt w bajt (sprawdzian W10)

| Zbiór | Pliki | Z kopią w zbiorze | Z kopią w innym zbiorze |
|---|---|---|---|
| klipy: walidacja | 40 | 0 | 0 |
| klipy: test | 160 | 0 | 0 |
| klatki_v1 | 80 | 0 | 0 |
| klatki_anotacja | 600 | 0 | 0 |
| test_noc | 60 | 0 | 0 |

### Sprawdziany

```json
{
 "W1": {
  "niezgodnosci": 0,
  "werdykt": "nie obalił"
 },
 "W2": {
  "klipy_inne": 0,
  "werdykt": "nie obalił"
 },
 "W3": {
  "niezgodnosci": 0,
  "werdykt": "nie obalił"
 },
 "W4": {
  "klipy_dluzsze": 0,
  "werdykt": "nie obalił"
 },
 "W5": {
  "klipy_niezgodne": 7,
  "werdykt": "obalił"
 },
 "W6": {
  "wyjatki": 0,
  "werdykt": "nie obalił"
 },
 "W7": {
  "brak_oswietlen": [],
  "brak_typow": [],
  "werdykt": "nie obalił"
 },
 "W8": {
  "klatki_inne": 0,
  "werdykt": "nie obalił"
 },
 "W9": {
  "niezgodnosci": 0,
  "werdykt": "nie obalił"
 },
 "W10": {
  "pliki_z_kopia": 0,
  "werdykt": "nie obalił"
 },
 "W11": {
  "wyjatki": 0,
  "werdykt": "nie obalił"
 },
 "W12": {
  "brak_oswietlen": [],
  "werdykt": "nie obalił"
 },
 "W13": {
  "przyjecie_pz": {
   "p": 0.2569854543877142,
   "udzial_klipy": 0.5,
   "werdykt": "nie obalił"
  },
  "spor_z_przewoznikiem": {
   "p": 0.0445018988677543,
   "udzial_klipy": 0.015,
   "werdykt": "nie obalił"
  },
  "wpisane_inne_niz_dokument": {
   "p": 3.66080267244509e-17,
   "udzial_klipy": 0.125,
   "werdykt": "obalił"
  }
 },
 "K1": {
  "klatki_anotacja: trening": {
   "prog": 111.5863764634874,
   "trafnie": 1.0,
   "obalil": false,
   "werdykt": "nie obalił"
  },
  "klipy: walidacja": {
   "prog": 111.94742765190972,
   "trafnie": 1.0,
   "obalil": false,
   "werdykt": "nie obalił"
  }
 }
}
```
