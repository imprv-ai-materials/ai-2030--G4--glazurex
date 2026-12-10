# Tabele raportu docs/c4_prelabel.md

Wygenerowane przez `ocena.py`.

### Tabela 2. Wybrane klatki

| Część | Nagrania | Klatki | Pierwsze nagranie | Ostatnie nagranie |
|---|---|---|---|---|
| trening | 66 | 330 | KA-001 | KA-093 |
| walidacja | 14 | 70 | KA-005 | KA-094 |
| razem | 80 | 400 | KA-001 | KA-094 |

### Tabela 3. Czas na klatkę

| Przebieg | Urządzenie | Klatki | Mediana (s) | 90. percentyl (s) | Max (s) | Średnio (s) | Razem (s) |
|---|---|---|---|---|---|---|---|
| glowny | mps | 400 | 1,36 | 1,40 | 1,49 | 1,36 | 544,6 |
| kontrola_ten_sam | mps | 40 | 1,35 | 1,38 | 1,41 | 1,36 | 54,2 |
| kontrola_cpu | cpu | 40 | 2,56 | 2,71 | 4,76 | 2,64 | 105,4 |

### Tabela 4. Liczba ramek na klatce: detektor wobec zespołu (sprawdzian P2)

| Klasa | Ramki zespołu | Ramki detektora | MAE na klatkę | Średnia różnica (detektor − zespół) | Klatki z równą liczbą | Stała: mediana zespołu | MAE stałej |
|---|---|---|---|---|---|---|---|
| palety | 825 | 5 | 2,06 | −2,05 | 53 z 400 | 2,0 | 0,92 |
| kartony | 2 129 | 550 | 5,00 | −3,95 | 78 z 400 | 2,0 | 5,04 |
| wózki widłowe | 485 | 38 | 1,12 | −1,12 | 136 z 400 | 1,0 | 0,83 |
| osoby | 184 | 495 | 0,84 | +0,78 | 155 z 400 | 0,0 | 0,46 |
| razem | 3 623 | 1 088 | 6,38 | −6,34 | 35 z 400 | 7,0 | 4,69 |

### Tabela 5. Ramki detektora trafione w ramki zespołu, IoU ≥ 0,5 (sprawdzian P1)

| Klasa | Ramki zespołu | Ramki detektora | Trafione | Recall (zespołu znalezione) | Precision (detektora trafione) | Średnie IoU trafionych |
|---|---|---|---|---|---|---|
| palety | 825 | 5 | 1 | 0,1% | 20,0% | 0,98 |
| kartony | 2 129 | 550 | 113 | 5,3% | 20,5% | 0,84 |
| wózki widłowe | 485 | 38 | 36 | 7,4% | 94,7% | 0,96 |
| osoby | 184 | 495 | 167 | 90,8% | 33,7% | 0,90 |

### Tabela 6. Różnica liczby ramek w oświetleniu i części podziału

| Grupa | Klatki | Ramki zespołu | Ramki detektora | Suma |różnic| na klatkę: średnio |
|---|---|---|---|---|
| oświetlenie: dzien | 215 | 1 962 | 687 | 9,21 |
| oświetlenie: mokra_posadzka | 35 | 359 | 111 | 9,66 |
| oświetlenie: noc | 105 | 891 | 189 | 8,51 |
| oświetlenie: pod_slonce | 45 | 411 | 101 | 8,76 |
| część: trening | 330 | 3 057 | 908 | 9,22 |
| część: walidacja | 70 | 566 | 180 | 8,06 |

### Tabela 7. 10 klatek z największą różnicą liczby ramek (zespół / detektor)

| Klatka | Część | Oświetlenie | Palety | Kartony | Wózki widłowe | Osoby | Suma |różnic| |
|---|---|---|---|---|---|---|---|
| KA-068_f0217 | trening | dzien | 5 / 0 | 36 / 2 | 1 / 0 | 0 / 1 | 41 |
| KA-068_f0408 | trening | dzien | 4 / 0 | 30 / 4 | 2 / 0 | 0 / 1 | 33 |
| KA-082_f0396 | trening | mokra_posadzka | 4 / 0 | 27 / 2 | 3 / 0 | 0 / 1 | 33 |
| KA-031_f0197 | trening | dzien | 4 / 0 | 29 / 3 | 1 / 0 | 1 / 2 | 32 |
| KA-057_f0084 | trening | noc | 4 / 0 | 28 / 1 | 1 / 0 | 1 / 1 | 32 |
| KA-031_f0152 | trening | dzien | 4 / 0 | 25 / 2 | 2 / 0 | 0 / 2 | 31 |
| KA-002_f0117 | trening | noc | 3 / 0 | 26 / 2 | 3 / 0 | 0 / 0 | 30 |
| KA-049_f0170 | trening | dzien | 3 / 0 | 26 / 3 | 2 / 0 | 0 / 2 | 30 |
| KA-002_f0149 | trening | noc | 3 / 0 | 24 / 1 | 2 / 0 | 0 / 1 | 29 |
| KA-057_f0418 | trening | noc | 4 / 0 | 23 / 1 | 2 / 0 | 0 / 1 | 29 |

### Tabela 8. Sprawdziany P3 i P4

| Sprawdzian | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|
| P3: te same liczby ramek na CPU co na MPS | 40 z 40 klatek (100,0%) | < 95% | nie obalił |
| P4: mediana czasu w powtórce wobec przebiegu głównego | 1,353 s wobec 1,357 s (różnica 0,3%) | > 20% | nie obalił |
| opis: te same liczby ramek w powtórce na MPS | 40 z 40 klatek | – | – |

### Tabela 9. Ramka detektora a najbardziej pokrywająca ją ramka zespołu (IoU ≥ 0,5), klasy

| Detektor \ zespół | palety | kartony | wózki widłowe | osoby | brak ramki z IoU ≥ 0,5 |
|---|---|---|---|---|---|
| palety | 1 | 0 | 0 | 0 | 4 |
| kartony | 333 | 112 | 0 | 0 | 105 |
| wózki widłowe | 0 | 0 | 36 | 0 | 2 |
| osoby | 0 | 0 | 0 | 167 | 328 |

### Tabela 10. Co leży w czym: środek ramki w ramce innej klasy

| Co | Liczba |
|---|---|
| kartony zespołu ze środkiem w ramce palety zespołu | 906 z 2129 (42,6%) |
| osoby detektora ze środkiem w ramce wózka zespołu | 307 z 495 (62,0%) |
| osoby zespołu ze środkiem w ramce wózka zespołu | 0 z 184 (0,0%) |

### Tabela 11. Ramki detektora w klasach według wyniku (przebieg główny)

| Klasa | Wynik ≥ 0,35 (w YOLO) | Wynik 0,25-0,35 (tylko ramki.csv) | Z drugą frazą „pallet” ≥ 0,25 (oba pasma) |
|---|---|---|---|
| palety | 5 | 391 | 0 |
| kartony | 550 | 454 | 327 |
| wózki widłowe | 38 | 89 | 13 |
| osoby | 495 | 64 | 0 |

### Sprawdziany

```json
{
 "P1": {
  "paleta": "obalił",
  "karton": "obalił",
  "wozek_widlowy": "obalił",
  "osoba": "nie obalił"
 },
 "P2": {
  "paleta": "obalił",
  "karton": "nie obalił",
  "wozek_widlowy": "obalił",
  "osoba": "obalił"
 },
 "P3": "nie obalił",
 "P4": "nie obalił"
}
```
