# Tabele do docs/c4_licznik_v3.md (generuje c4_licznik_v3.py)

## Strojenie na 40 klipach walidacyjnych: wybór

| Licznik | Bufor | Próg nowego toru | Próg pewnej ramki | Min. IoU | Min. długość toru | MAE palety / kartony | Domyślny ByteTrack, tor ≥ 4: MAE | Ustawień z tą samą najlepszą sumą | Błąd operacji (95%) |
|---|---|---|---|---|---|---|---|---|---|
| v3a strojony: unikalne ID | 30 | 0,70 | 0,75 | 0,10 | 16 | 0,075 / 0,675 | 1,175 / 3,225 | 6 z 512 | 0,750 (od 0,350 do 1,175) |
| v3c strojony: linia bez kierunku | 15 | 0,40 | 0,45 | 0,30 | 8 | 0,150 / 0,025 | 0,200 / 0,100 | 2 z 512 | 0,175 (od 0,050 do 0,350) |
| v3b strojony: linia z kierunkiem | 15 | 0,40 | 0,45 | 0,30 | 8 | 0,075 / 0,025 | 0,150 / 0,100 | 2 z 512 | 0,100 (od 0,000 do 0,225) |

k sumy (ramek na obiekt, mediana z walidacji): paleta 51,53, karton 55,10


## Strojenie: wrażliwość (najlepsza suma MAE przy każdej wartości parametru, linia z kierunkiem)

| Parametr | Wartość | Najlepsza suma MAE | Mediana sumy MAE |
|---|---|---|---|
| lost_track_buffer | 15 | 0,100 | 0,250 |
| lost_track_buffer | 30 | 0,150 | 0,250 |
| lost_track_buffer | 60 | 0,150 | 0,263 |
| lost_track_buffer | 90 | 0,150 | 0,300 |
| track_activation_threshold | 0.4 | 0,100 | 0,250 |
| track_activation_threshold | 0.55 | 0,150 | 0,250 |
| track_activation_threshold | 0.7 | 0,125 | 0,225 |
| track_activation_threshold | 0.85 | 6,375 | 6,450 |
| high_conf_det_threshold | 0.3 | 0,150 | 0,275 |
| high_conf_det_threshold | 0.45 | 0,100 | 0,225 |
| high_conf_det_threshold | 0.6 | 0,150 | 0,225 |
| high_conf_det_threshold | 0.75 | 0,250 | 0,325 |
| minimum_iou_threshold | 0.1 | 0,175 | 0,325 |
| minimum_iou_threshold | 0.3 | 0,100 | 0,250 |
| min_dl | 4 | 0,100 | 0,250 |
| min_dl | 8 | 0,100 | 0,250 |
| min_dl | 12 | 0,150 | 0,250 |
| min_dl | 16 | 0,175 | 0,250 |

## Próba kodu na walidacji: miary na operację (40 operacji; {'dzien': 27, 'noc': 13})


### wszystkie

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 694,275 | 0,0% | 0,0% | 694,275 | 1 128,225 | 2,5% | 2,5% | 1 128,225 | 40 |
| suma ramek / k (k z walidacji) | 2,138 | 0,0% | 35,0% | -0,182 | 4,982 | 2,5% | 37,5% | 3,271 | 40 |
| maksimum na jednej klatce | 10,950 | 0,0% | 5,0% | -10,950 | 6,950 | 5,0% | 27,5% | -5,400 | 40 |
| v3a strojony: unikalne ID | 0,075 | 92,5% | 100,0% | 0,025 | 0,675 | 75,0% | 77,5% | 0,675 | 40 |
| v3c strojony: linia bez kierunku | 0,150 | 87,5% | 97,5% | 0,000 | 0,025 | 97,5% | 100,0% | -0,025 | 40 |
| v3b strojony: linia z kierunkiem | 0,075 | 95,0% | 97,5% | -0,075 | 0,025 | 97,5% | 100,0% | -0,025 | 40 |
| v3b domyślny (docs/c4_licznik.md) | 0,150 | 87,5% | 97,5% | -0,100 | 0,100 | 92,5% | 97,5% | -0,100 | 40 |
| wpis magazyniera (odniesienie) | 0,125 | 95,0% | 95,0% | 0,025 | 0,050 | 97,5% | 97,5% | -0,050 | 40 |
| dokument WMS (odniesienie) | 0,250 | 90,0% | 90,0% | 0,000 | 0,000 | 100,0% | 100,0% | 0,000 | 40 |

### dzien

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 729,037 | 0,0% | 0,0% | 729,037 | 916,259 | 3,7% | 3,7% | 916,259 | 27 |
| suma ramek / k (k z walidacji) | 2,310 | 0,0% | 29,6% | -0,671 | 1,419 | 3,7% | 55,6% | -1,116 | 27 |
| maksimum na jednej klatce | 12,185 | 0,0% | 3,7% | -12,185 | 7,741 | 7,4% | 33,3% | -7,296 | 27 |
| v3a strojony: unikalne ID | 0,037 | 96,3% | 100,0% | -0,037 | 0,000 | 100,0% | 100,0% | 0,000 | 27 |
| v3c strojony: linia bez kierunku | 0,111 | 92,6% | 96,3% | -0,111 | 0,000 | 100,0% | 100,0% | 0,000 | 27 |
| v3b strojony: linia z kierunkiem | 0,111 | 92,6% | 96,3% | -0,111 | 0,000 | 100,0% | 100,0% | 0,000 | 27 |
| v3b domyślny (docs/c4_licznik.md) | 0,111 | 92,6% | 96,3% | -0,111 | 0,074 | 92,6% | 100,0% | -0,074 | 27 |
| wpis magazyniera (odniesienie) | 0,111 | 96,3% | 96,3% | 0,111 | 0,074 | 96,3% | 96,3% | -0,074 | 27 |
| dokument WMS (odniesienie) | 0,296 | 88,9% | 88,9% | 0,074 | 0,000 | 100,0% | 100,0% | 0,000 | 27 |

### noc

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 622,077 | 0,0% | 0,0% | 622,077 | 1 568,462 | 0,0% | 0,0% | 1 568,462 | 13 |
| suma ramek / k (k z walidacji) | 1,780 | 0,0% | 46,2% | 0,832 | 12,381 | 0,0% | 0,0% | 12,381 | 13 |
| maksimum na jednej klatce | 8,385 | 0,0% | 7,7% | -8,385 | 5,308 | 0,0% | 15,4% | -1,462 | 13 |
| v3a strojony: unikalne ID | 0,154 | 84,6% | 100,0% | 0,154 | 2,077 | 23,1% | 30,8% | 2,077 | 13 |
| v3c strojony: linia bez kierunku | 0,231 | 76,9% | 100,0% | 0,231 | 0,077 | 92,3% | 100,0% | -0,077 | 13 |
| v3b strojony: linia z kierunkiem | 0,000 | 100,0% | 100,0% | 0,000 | 0,077 | 92,3% | 100,0% | -0,077 | 13 |
| v3b domyślny (docs/c4_licznik.md) | 0,231 | 76,9% | 100,0% | -0,077 | 0,154 | 92,3% | 92,3% | -0,154 | 13 |
| wpis magazyniera (odniesienie) | 0,154 | 92,3% | 92,3% | -0,154 | 0,000 | 100,0% | 100,0% | 0,000 | 13 |
| dokument WMS (odniesienie) | 0,154 | 92,3% | 92,3% | -0,154 | 0,000 | 100,0% | 100,0% | 0,000 | 13 |

## Próba kodu na walidacji: sprawdziany

| Sprawdzian | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|
| S1 | błąd operacji v3b strojony − domyślny: -0,150 (od -0,300 do 0,000) | ≥ 0 | nie obalił |
| S2 | błąd operacji v3b strojony 0,10; walidacja 0,100 (od 0,000 do 0,225) | powyżej górnej granicy walidacji | nie obalił |
| S3 | z kierunkiem − bez kierunku: -0,075 (od -0,175 do 0,000) | ≥ 0 | nie obalił |
| S4 | z kierunkiem − unikalne ID: -0,650 (od -1,100 do -0,250) | ≥ 0 | nie obalił |
| S5 paleta | MAE v3b − MAE wpisu magazyniera: -0,050 (od -0,275 do 0,150) | > 0 | nie obalił |
| S5 karton | MAE v3b − MAE wpisu magazyniera: -0,025 (od -0,150 do 0,075) | > 0 | nie obalił |
| S6 | błąd operacji noc − dzień: -0,034 (od -0,259 do 0,160) | dolna granica > 0 | nie obalił |
| S7 | v3b bliżej prawdy niż dokument w 4 z 4 | mniej niż 3/4 | nie obalił |

## Próba kodu na walidacji: 5 operacji z największym błędem v3b strojonego

| Klip | Operacja | Typ | Oświetlenie | Palety: prawda / v3b / v3a / wpis / dok. | Kartony: prawda / v3b / v3a / wpis / dok. | Błąd operacji |
|---|---|---|---|---|---|---|
| KL-018 | OP0077112 | PZ | pod_slonce | 22 / 20 / 21 / 22 / 22 | 26 / 26 / 26 / 26 / 26 | 2 |
| KL-037 | OP0037649 | PZ | dzien | 21 / 20 / 21 / 21 / 21 | 32 / 32 / 32 / 32 / 32 | 1 |
| KL-019 | OP0010162 | WZ | noc | 5 / 5 / 6 / 5 / 5 | 11 / 10 / 13 / 11 / 11 | 1 |
| KL-001 | OP0043839 | WZ | dzien | 25 / 25 / 25 / 25 / 25 | 12 / 12 / 12 / 12 / 12 | 0 |
| KL-002 | OP0060787 | WZ | noc | 8 / 8 / 8 / 8 / 8 | 2 / 2 / 2 / 2 / 2 | 0 |

## Ocena końcowa na teście: miary na operację (160 operacji; {'dzien': 103, 'noc': 57})


### wszystkie

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 684,281 | 0,0% | 0,0% | 684,281 | 1 049,431 | 3,1% | 3,8% | 1 049,431 | 160 |
| suma ramek / k (k z walidacji) | 2,036 | 0,0% | 34,4% | -0,628 | 6,102 | 3,1% | 34,4% | 4,670 | 160 |
| maksimum na jednej klatce | 11,081 | 0,6% | 2,5% | -11,081 | 6,075 | 9,4% | 27,5% | -3,562 | 160 |
| v3a strojony: unikalne ID | 0,237 | 80,0% | 96,2% | -0,062 | 0,519 | 73,1% | 86,2% | 0,494 | 160 |
| v3c strojony: linia bez kierunku | 0,250 | 78,1% | 96,9% | -0,100 | 0,094 | 91,9% | 99,4% | -0,044 | 160 |
| v3b strojony: linia z kierunkiem | 0,200 | 83,1% | 96,9% | -0,200 | 0,094 | 91,9% | 99,4% | -0,044 | 160 |
| v3b domyślny (docs/c4_licznik.md) | 0,212 | 81,9% | 96,9% | -0,212 | 0,081 | 93,8% | 98,8% | -0,056 | 160 |
| wpis magazyniera (odniesienie) | 0,175 | 93,1% | 93,8% | 0,000 | 0,037 | 98,1% | 98,8% | -0,013 | 160 |
| dokument WMS (odniesienie) | 0,237 | 90,6% | 90,6% | 0,075 | 0,062 | 96,9% | 96,9% | 0,037 | 160 |

### dzien

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 624,835 | 0,0% | 0,0% | 624,835 | 741,068 | 4,9% | 5,8% | 741,068 | 103 |
| suma ramek / k (k z walidacji) | 2,209 | 0,0% | 28,2% | -0,975 | 1,224 | 4,9% | 53,4% | -1,001 | 103 |
| maksimum na jednej klatce | 10,515 | 0,0% | 1,9% | -10,515 | 5,854 | 12,6% | 35,9% | -5,272 | 103 |
| v3a strojony: unikalne ID | 0,136 | 87,4% | 99,0% | -0,097 | 0,019 | 98,1% | 100,0% | -0,019 | 103 |
| v3c strojony: linia bez kierunku | 0,175 | 84,5% | 98,1% | -0,175 | 0,049 | 95,1% | 100,0% | 0,010 | 103 |
| v3b strojony: linia z kierunkiem | 0,204 | 82,5% | 97,1% | -0,204 | 0,049 | 95,1% | 100,0% | 0,010 | 103 |
| v3b domyślny (docs/c4_licznik.md) | 0,165 | 85,4% | 98,1% | -0,165 | 0,019 | 98,1% | 100,0% | 0,000 | 103 |
| wpis magazyniera (odniesienie) | 0,175 | 93,2% | 94,2% | 0,000 | 0,019 | 99,0% | 99,0% | 0,019 | 103 |
| dokument WMS (odniesienie) | 0,243 | 90,3% | 90,3% | 0,087 | 0,078 | 96,1% | 96,1% | 0,039 | 103 |

### noc

| Licznik | paleta: MAE | paleta: dokładnie | paleta: błąd ≤ 1 | paleta: błąd ze znakiem | karton: MAE | karton: dokładnie | karton: błąd ≤ 1 | karton: błąd ze znakiem | n |
|---|---|---|---|---|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 791,702 | 0,0% | 0,0% | 791,702 | 1 606,649 | 0,0% | 0,0% | 1 606,649 | 57 |
| suma ramek / k (k z walidacji) | 1,722 | 0,0% | 45,6% | 0,000 | 14,916 | 0,0% | 0,0% | 14,916 | 57 |
| maksimum na jednej klatce | 12,105 | 1,8% | 3,5% | -12,105 | 6,474 | 3,5% | 12,3% | -0,474 | 57 |
| v3a strojony: unikalne ID | 0,421 | 66,7% | 91,2% | 0,000 | 1,421 | 28,1% | 61,4% | 1,421 | 57 |
| v3c strojony: linia bez kierunku | 0,386 | 66,7% | 94,7% | 0,035 | 0,175 | 86,0% | 98,2% | -0,140 | 57 |
| v3b strojony: linia z kierunkiem | 0,193 | 84,2% | 96,5% | -0,193 | 0,175 | 86,0% | 98,2% | -0,140 | 57 |
| v3b domyślny (docs/c4_licznik.md) | 0,298 | 75,4% | 94,7% | -0,298 | 0,193 | 86,0% | 96,5% | -0,158 | 57 |
| wpis magazyniera (odniesienie) | 0,175 | 93,0% | 93,0% | 0,000 | 0,070 | 96,5% | 98,2% | -0,070 | 57 |
| dokument WMS (odniesienie) | 0,228 | 91,2% | 91,2% | 0,053 | 0,035 | 98,2% | 98,2% | 0,035 | 57 |

## Ocena końcowa na teście: sprawdziany

| Sprawdzian | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|
| S1 | błąd operacji v3b strojony − domyślny: 0,000 (od -0,056 do 0,056) | ≥ 0 | obalił |
| S2 | błąd operacji v3b strojony 0,29; walidacja 0,100 (od 0,000 do 0,225) | powyżej górnej granicy walidacji | obalił |
| S3 | z kierunkiem − bez kierunku: -0,050 (od -0,106 do 0,006) | ≥ 0 | nie obalił |
| S4 | z kierunkiem − unikalne ID: -0,462 (od -0,663 do -0,288) | ≥ 0 | nie obalił |
| S5 paleta | MAE v3b − MAE wpisu magazyniera: 0,025 (od -0,100 do 0,144) | > 0 | obalił |
| S5 karton | MAE v3b − MAE wpisu magazyniera: 0,056 (od -0,019 do 0,131) | > 0 | obalił |
| S6 | błąd operacji noc − dzień: 0,116 (od -0,067 do 0,319) | dolna granica > 0 | nie obalił |
| S7 | v3b bliżej prawdy niż dokument w 15 z 15 | mniej niż 3/4 | nie obalił |

## Ocena końcowa na teście: 5 operacji z największym błędem v3b strojonego

| Klip | Operacja | Typ | Oświetlenie | Palety: prawda / v3b / v3a / wpis / dok. | Kartony: prawda / v3b / v3a / wpis / dok. | Błąd operacji |
|---|---|---|---|---|---|---|
| KL-181 | OP0090807 | PZ | noc | 19 / 19 / 19 / 19 / 19 | 27 / 24 / 31 / 27 / 27 | 3 |
| KL-041 | OP0068409 | PZ | dzien | 20 / 18 / 18 / 23 / 23 | 0 / 0 / 0 / 0 / 0 | 2 |
| KL-057 | OP0038994 | PZ | noc | 25 / 23 / 23 / 25 / 25 | 2 / 2 / 2 / 2 / 2 | 2 |
| KL-065 | OP0029061 | PZ | noc | 18 / 16 / 17 / 18 / 18 | 6 / 6 / 8 / 6 / 6 | 2 |
| KL-075 | OP0083355 | PZ | dzien | 24 / 22 / 24 / 24 / 24 | 19 / 19 / 19 / 19 / 19 | 2 |

## Przyczyny na teście: błąd v3b strojonego wg typu operacji i pory

| Klasa | Typ | Pora | Operacje | Z błędem | Zaniżone | MAE |
|---|---|---|---|---|---|---|
| karton | PZ | dzien | 46 | 1 | 0 | 0,022 |
| karton | PZ | noc | 32 | 6 | 6 | 0,250 |
| karton | WZ | dzien | 57 | 4 | 2 | 0,070 |
| karton | WZ | noc | 25 | 2 | 1 | 0,080 |
| paleta | PZ | dzien | 46 | 18 | 18 | 0,457 |
| paleta | PZ | noc | 32 | 8 | 8 | 0,312 |
| paleta | WZ | dzien | 57 | 0 | 0 | 0,000 |
| paleta | WZ | noc | 25 | 1 | 1 | 0,040 |

## Przyczyny na teście: tory bez przejazdu zaczęte do 100 px za linią

| Klasa | Operacje v3b | Liczba operacji | Suma błędu | Tory zaczęte za linią | Operacje z takim torem |
|---|---|---|---|---|---|
| karton | dokładne | 147 | 0 | 245 | 30 |
| karton | zaniżone | 9 | -11 | 18 | 8 |
| karton | zawyżone | 4 | 4 | 7 | 1 |
| paleta | dokładne | 133 | 0 | 125 | 33 |
| paleta | zaniżone | 27 | -32 | 34 | 22 |
