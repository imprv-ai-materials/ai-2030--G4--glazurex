# Tabele do docs/c4_licznik.md (generuje c4_licznik.py)

## Ustawienia licznika

| Parametr | Wartość |
|---|---|
| prog_detekcji | 0.1 |
| min_dlugosc_toru | 5 |
| lost_track_buffer | 30 |
| track_activation_threshold | 0.7 |
| minimum_consecutive_frames | 2 |
| minimum_iou_threshold | 0.1 |
| high_conf_det_threshold | 0.6 |

## Błędy liczników: nms_0.5

| Klasa | Licznik | MAE (szt.) | MAPE | Średni błąd ze znakiem | Klipy dokładnie |
|---|---|---|---|---|---|
| paleta | v3a: unikalne id ByteTrack | 1,60 | 15,9% | 1,60 | 19 |
| paleta | v3b: linia licząca (saldo) | 0,15 | 1,7% | -0,10 | 35 |
| paleta | suma ramek / k (najlepszy naiwny) | 2,19 | 16,9% | -0,18 |  |
| paleta | dokument WMS | 0,25 | 5,0% | 0,00 |  |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | 0,03 |  |
| paleta | stała bez nagrania | 7,38 | 73,8% | -1,43 |  |
| karton | v3a: unikalne id ByteTrack | 3,83 | 28,4% | 3,83 | 23 |
| karton | v3b: linia licząca (saldo) | 0,10 | 0,4% | -0,10 | 37 |
| karton | suma ramek / k (najlepszy naiwny) | 5,06 | 44,6% | 3,28 |  |
| karton | dokument WMS | 0,00 | 0,0% | 0,00 |  |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | -0,05 |  |
| karton | stała bez nagrania | 8,28 | 71,8% | -2,52 |  |

## Sprawdziany T1-T3: nms_0.5

| Sprawdzian | Klasa | Porównanie | Różnica (95%) | Próg obalenia | Werdykt |
|---|---|---|---|---|---|
| T1 | paleta | MAE v3b − MAE sumy / k | -2,04 (od -2,67 do -1,49) | różnica ≥ 0 | nie obalił |
| T1 | karton | MAE v3b − MAE sumy / k | -4,96 (od -6,84 do -3,11) | różnica ≥ 0 | nie obalił |
| T2 | paleta | MAE v3b − MAE dokumentu WMS | -0,10 (od -0,40 do 0,15) | różnica > 0 | nie obalił |
| T2 | karton | MAE v3b − MAE dokumentu WMS | 0,10 (od 0,00 do 0,23) | różnica > 0 | obalił |
| T3 | paleta | MAE v3b − MAE v3a | -1,45 (od -2,27 do -0,75) | różnica ≥ 0 | nie obalił |
| T3 | karton | MAE v3b − MAE v3a | -3,73 (od -5,53 do -1,85) | różnica ≥ 0 | nie obalił |

## Wrażliwość v3b na minimalną długość toru: nms_0.5

| Min. długość toru (klatki) | paleta: MAE / klipy dokładnie | karton: MAE / klipy dokładnie |
|---|---|---|
| 1 | 0,15 / 35 | 0,10 / 37 |
| 2 | 0,15 / 35 | 0,10 / 37 |
| 3 | 0,15 / 35 | 0,10 / 37 |
| 5 (wybrana) | 0,15 / 35 | 0,10 / 37 |
| 8 | 0,12 / 36 | 0,10 / 37 |
| 10 | 0,12 / 36 | 0,10 / 37 |
| 15 | 0,10 / 37 | 0,12 / 36 |
| 20 | 0,10 / 37 | 0,12 / 36 |
| 30 | 0,60 / 23 | 0,72 / 31 |

## Kierunki przejazdów v3b (suma po klipach): nms_0.5

| Klasa | Zgodne z operacją | Przeciwne | Prawda razem |
|---|---|---|---|
| paleta | 554 | 1 | 557 |
| karton | 697 | 0 | 701 |

## Błędy liczników: nms_0.8

| Klasa | Licznik | MAE (szt.) | MAPE | Średni błąd ze znakiem | Klipy dokładnie |
|---|---|---|---|---|---|
| paleta | v3a: unikalne id ByteTrack | 2,50 | 23,3% | 2,50 | 18 |
| paleta | v3b: linia licząca (saldo) | 0,15 | 1,3% | -0,05 | 34 |
| paleta | suma ramek / k (najlepszy naiwny) | 2,41 | 18,4% | -0,21 |  |
| paleta | dokument WMS | 0,25 | 5,0% | 0,00 |  |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | 0,03 |  |
| paleta | stała bez nagrania | 7,38 | 73,8% | -1,43 |  |
| karton | v3a: unikalne id ByteTrack | 4,97 | 34,6% | 4,97 | 7 |
| karton | v3b: linia licząca (saldo) | 0,28 | 1,5% | 0,12 | 31 |
| karton | suma ramek / k (najlepszy naiwny) | 6,26 | 52,6% | 4,15 |  |
| karton | dokument WMS | 0,00 | 0,0% | 0,00 |  |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | -0,05 |  |
| karton | stała bez nagrania | 8,28 | 71,8% | -2,52 |  |

## Sprawdziany T1-T3: nms_0.8

| Sprawdzian | Klasa | Porównanie | Różnica (95%) | Próg obalenia | Werdykt |
|---|---|---|---|---|---|
| T1 | paleta | MAE v3b − MAE sumy / k | -2,26 (od -2,91 do -1,69) | różnica ≥ 0 | nie obalił |
| T1 | karton | MAE v3b − MAE sumy / k | -5,99 (od -8,27 do -3,73) | różnica ≥ 0 | nie obalił |
| T2 | paleta | MAE v3b − MAE dokumentu WMS | -0,10 (od -0,38 do 0,15) | różnica > 0 | nie obalił |
| T2 | karton | MAE v3b − MAE dokumentu WMS | 0,28 (od 0,12 do 0,45) | różnica > 0 | obalił |
| T3 | paleta | MAE v3b − MAE v3a | -2,35 (od -3,43 do -1,32) | różnica ≥ 0 | nie obalił |
| T3 | karton | MAE v3b − MAE v3a | -4,70 (od -6,72 do -2,68) | różnica ≥ 0 | nie obalił |

## Wrażliwość v3b na minimalną długość toru: nms_0.8

| Min. długość toru (klatki) | paleta: MAE / klipy dokładnie | karton: MAE / klipy dokładnie |
|---|---|---|
| 1 | 0,15 / 34 | 0,25 / 32 |
| 2 | 0,15 / 34 | 0,25 / 32 |
| 3 | 0,15 / 34 | 0,25 / 32 |
| 5 (wybrana) | 0,15 / 34 | 0,28 / 31 |
| 8 | 0,12 / 36 | 0,28 / 31 |
| 10 | 0,15 / 35 | 0,28 / 31 |
| 15 | 0,15 / 35 | 0,28 / 30 |
| 20 | 0,17 / 35 | 0,30 / 30 |
| 30 | 0,53 / 25 | 0,75 / 30 |

## Kierunki przejazdów v3b (suma po klipach): nms_0.8

| Klasa | Zgodne z operacją | Przeciwne | Prawda razem |
|---|---|---|---|
| paleta | 556 | 1 | 557 |
| karton | 706 | 0 | 701 |

## T4: klipy, w których dokument WMS myli się w paletach (NMS 0,5)

| Klip | Prawda | Dokument | Wpisane | v3a | v3b | v3b bliżej niż dokument |
|---|---|---|---|---|---|---|
| KL-011 | 4 | 7 | 7 | 4 | 4 | tak |
| KL-013 | 5 | 3 | 3 | 9 | 6 | tak |
| KL-015 | 5 | 2 | 5 | 5 | 5 | tak |
| KL-036 | 8 | 10 | 8 | 8 | 8 | tak |

v3b bliżej w 4 z 4; próg obalenia: mniej niż 3/4; werdykt: nie obalił


## T5: werdykty T1-T3 przy NMS 0,8

Inne werdykty: żaden; werdykt: nie obalił


## T0: licznik na żywo (detektor przez kontrakt) a ocena z zapisanych ramek

| Klip | Klasa | Prawda | Unikalne id: na żywo / z zapisu | Saldo: na żywo / z zapisu |
|---|---|---|---|---|
| KL-011 | paleta | 4 | 4 / 4 | 4 / 4 |
| KL-011 | karton | 36 | 36 / 36 | 36 / 36 |
| KL-013 | paleta | 5 | 9 / 9 | 6 / 6 |
| KL-013 | karton | 11 | 16 / 16 | 11 / 11 |
| KL-025 | paleta | 5 | 5 / 5 | 5 / 5 |
| KL-025 | karton | 15 | 15 / 15 | 15 / 15 |

Werdykt T0: nie obalił; nagrania: docs/video/c4_licznik_KL-011.mp4, docs/video/c4_licznik_KL-013.mp4, docs/video/c4_licznik_KL-025.mp4


## Klipy po kolei (NMS 0,5)

| Klip | Typ | Oświetlenie | Palety: prawda | v3a | v3b | dokument | Kartony: prawda | v3a  | v3b  | dokument  |
|---|---|---|---|---|---|---|---|---|---|---|
| KL-001 | WZ | dzien | 25 | 28 | 25 | 25 | 12 | 13 | 12 | 12 |
| KL-002 | WZ | noc | 8 | 13 | 8 | 8 | 2 | 5 | 2 | 2 |
| KL-003 | WZ | noc | 12 | 21 | 11 | 12 | 9 | 24 | 9 | 9 |
| KL-004 | PZ | dzien | 27 | 27 | 27 | 27 | 2 | 2 | 2 | 2 |
| KL-005 | PZ | dzien | 20 | 22 | 20 | 20 | 10 | 10 | 10 | 10 |
| KL-006 | PZ | dzien | 10 | 11 | 10 | 10 | 6 | 6 | 6 | 6 |
| KL-007 | WZ | dzien | 25 | 25 | 25 | 25 | 13 | 13 | 13 | 13 |
| KL-008 | PZ | dzien | 7 | 7 | 7 | 7 | 15 | 16 | 15 | 15 |
| KL-009 | WZ | pod_slonce | 4 | 4 | 4 | 4 | 11 | 11 | 11 | 11 |
| KL-010 | WZ | dzien | 15 | 16 | 15 | 15 | 15 | 15 | 15 | 15 |
| KL-011 | PZ | dzien | 4 | 4 | 4 | 7 | 36 | 36 | 36 | 36 |
| KL-012 | WZ | noc | 13 | 19 | 13 | 13 | 18 | 24 | 18 | 18 |
| KL-013 | WZ | noc | 5 | 9 | 6 | 3 | 11 | 16 | 11 | 11 |
| KL-014 | PZ | dzien | 8 | 8 | 8 | 8 | 35 | 35 | 34 | 35 |
| KL-015 | PZ | pod_slonce | 5 | 5 | 5 | 2 | 0 | 0 | 0 | 0 |
| KL-016 | PZ | noc | 4 | 6 | 3 | 4 | 10 | 13 | 10 | 10 |
| KL-017 | PZ | pod_slonce | 6 | 7 | 6 | 6 | 13 | 13 | 13 | 13 |
| KL-018 | PZ | pod_slonce | 22 | 23 | 20 | 22 | 26 | 26 | 25 | 26 |
| KL-019 | WZ | noc | 5 | 12 | 5 | 5 | 11 | 19 | 11 | 11 |
| KL-020 | PZ | mokra_posadzka | 9 | 10 | 9 | 9 | 6 | 6 | 6 | 6 |
| KL-021 | PZ | dzien | 23 | 23 | 23 | 23 | 13 | 15 | 13 | 13 |
| KL-022 | WZ | mokra_posadzka | 23 | 25 | 23 | 23 | 24 | 24 | 24 | 24 |
| KL-023 | WZ | mokra_posadzka | 29 | 29 | 29 | 29 | 28 | 28 | 28 | 28 |
| KL-024 | PZ | noc | 10 | 11 | 10 | 10 | 11 | 24 | 11 | 11 |
| KL-025 | WZ | mokra_posadzka | 5 | 5 | 5 | 5 | 15 | 15 | 15 | 15 |
| KL-026 | WZ | dzien | 13 | 14 | 13 | 13 | 25 | 25 | 25 | 25 |
| KL-027 | PZ | noc | 15 | 16 | 15 | 15 | 22 | 36 | 20 | 22 |
| KL-028 | PZ | dzien | 14 | 14 | 14 | 14 | 27 | 27 | 27 | 27 |
| KL-029 | WZ | mokra_posadzka | 9 | 9 | 9 | 9 | 17 | 17 | 17 | 17 |
| KL-030 | WZ | dzien | 9 | 9 | 9 | 9 | 16 | 16 | 16 | 16 |
| KL-031 | PZ | noc | 9 | 10 | 9 | 9 | 29 | 46 | 29 | 29 |
| KL-032 | PZ | pod_slonce | 19 | 19 | 19 | 19 | 36 | 37 | 36 | 36 |
| KL-033 | PZ | noc | 4 | 4 | 4 | 4 | 36 | 52 | 36 | 36 |
| KL-034 | PZ | noc | 20 | 22 | 20 | 20 | 15 | 26 | 15 | 15 |
| KL-035 | PZ | dzien | 27 | 27 | 27 | 27 | 29 | 29 | 29 | 29 |
| KL-036 | WZ | dzien | 8 | 8 | 8 | 10 | 0 | 0 | 0 | 0 |
| KL-037 | PZ | dzien | 21 | 22 | 20 | 21 | 32 | 32 | 32 | 32 |
| KL-038 | WZ | dzien | 21 | 21 | 21 | 21 | 26 | 26 | 26 | 26 |
| KL-039 | WZ | noc | 23 | 35 | 23 | 23 | 17 | 34 | 17 | 17 |
| KL-040 | PZ | noc | 21 | 21 | 21 | 21 | 22 | 42 | 22 | 22 |
