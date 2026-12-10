# Tabele raportu docs/c4_zero_shot.md (zero_shot_v1)

Wygenerowane przez `ocena.py`.

### Tabela 2. MAE w przedziałach gęstości (przebieg 1)

| Gęstość (obiekty) | Klatki | Z odpowiedzią | Prawdziwe obiekty: średnio | MAE palety | MAE kartony | MAE obiekty (palety + kartony) | Błąd bezwzględny / prawdziwe obiekty | Klatki trafione dokładnie |
|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 30 | 2,6 | 0,13 | 0,60 | 0,53 | 20,3% | 23 z 30 |
| 6-15 | 30 | 30 | 8,1 | 0,57 | 1,37 | 1,07 | 13,2% | 11 z 30 |
| > 15 | 20 | 20 | 17,8 | 1,00 | 4,00 | 3,70 | 20,8% | 0 z 20 |
| razem | 80 | 80 | 8,4 | 0,51 | 1,74 | 1,52 | 18,0% | 34 z 80 |

### Tabela 3. Średni błąd ze znakiem (przebieg 1; minus = model liczy za mało)

| Gęstość (obiekty) | Prawdziwe palety: średnio | Prawdziwe kartony: średnio | Średni błąd palety | Średni błąd kartony | Średni błąd obiekty | Klatki: model ma więcej palet i mniej kartonów niż prawda |
|---|---|---|---|---|---|---|
| ≤ 5 | 1,4 | 1,2 | +0,13 | −0,33 | −0,20 | 2 z 30 |
| 6-15 | 3,9 | 4,1 | +0,43 | −0,77 | −0,33 | 3 z 30 |
| > 15 | 4,6 | 13,2 | +0,40 | −2,70 | −2,30 | 3 z 20 |
| razem | 3,1 | 5,3 | +0,31 | −1,09 | −0,78 | 8 z 80 |

### Tabela 4. Model a linia bazowa: mediana przedziału bez oglądania obrazu (sprawdzian S1)

| Gęstość (obiekty) | MAE palety: model | MAE palety: linia bazowa | MAE kartony: model | MAE kartony: linia bazowa | MAE obiekty: model | MAE obiekty: linia bazowa |
|---|---|---|---|---|---|---|
| ≤ 5 | 0,13 | 1,07 | 0,60 | 1,03 | 0,53 | 1,37 |
| 6-15 | 0,57 | 2,90 | 1,37 | 3,03 | 1,07 | 1,47 |
| > 15 | 1,00 | 2,80 | 4,00 | 3,45 | 3,70 | 1,05 |
| razem | 0,51 | 2,19 | 1,74 | 2,39 | 1,52 | 1,32 |

### Tabela 5. Czas i tokeny na klatkę (przebieg 1)

| Gęstość (obiekty) | Klatki | Czas (s): mediana | Czas (s): 90. percentyl | Czas (s): max | Czas (s): średnio | Tokeny wejścia: średnio | w tym z cache | Tokeny wyjścia: średnio | w tym rozumowanie | Zapytania ponowione |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 3,4 | 8,3 | 9,7 | 4,5 | 1 411 | 0 | 247 | 225 | 0 |
| 6-15 | 30 | 9,1 | 16,8 | 33,6 | 11,6 | 1 411 | 0 | 722 | 700 | 0 |
| > 15 | 20 | 30,7 | 55,2 | 78,8 | 30,6 | 1 411 | 0 | 2 088 | 2 066 | 0 |
| razem | 80 | 8,6 | 33,9 | 78,8 | 13,7 | 1 411 | 0 | 885 | 863 | 0 |

### Tabela 5b. Czas i tokeny na klatkę (przebieg 2)

| Gęstość (obiekty) | Klatki | Czas (s): mediana | Czas (s): 90. percentyl | Czas (s): max | Czas (s): średnio | Tokeny wejścia: średnio | w tym z cache | Tokeny wyjścia: średnio | w tym rozumowanie | Zapytania ponowione |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 3,5 | 8,0 | 9,2 | 4,0 | 1 411 | 0 | 235 | 213 | 0 |
| 6-15 | 30 | 8,5 | 13,4 | 17,4 | 9,1 | 1 411 | 0 | 566 | 544 | 0 |
| > 15 | 20 | 18,9 | 41,3 | 63,2 | 24,4 | 1 411 | 0 | 1 712 | 1 690 | 0 |
| razem | 80 | 8,3 | 24,6 | 63,2 | 11,0 | 1 411 | 0 | 729 | 707 | 0 |

### Tabela 6. Koszt (przebieg 1)

| Pozycja | Wartość |
|---|---|
| Klatki | 80 |
| Tokeny wejścia razem (w tym z cache) | 112 880 (0) |
| Tokeny wyjścia razem (w tym rozumowanie) | 70 808 (69 048) |
| Koszt | nie policzono: brak cen modelu w cennik.yaml (ceny null albo inny model) |

### Tabela 7. Sprawdzian S1: model a linia bazowa

| Gęstość (obiekty) | Klasa | MAE modelu | MAE linii bazowej | Werdykt |
|---|---|---|---|---|
| ≤ 5 | palety | 0,13 | 1,07 | nie obalił |
| ≤ 5 | kartony | 0,60 | 1,03 | nie obalił |
| 6-15 | palety | 0,57 | 2,90 | nie obalił |
| 6-15 | kartony | 1,37 | 3,03 | nie obalił |
| > 15 | palety | 1,00 | 2,80 | nie obalił |
| > 15 | kartony | 4,00 | 3,45 | obalił |

### Tabela 8. Sprawdziany S2 i S4: ρ Spearmana

| Sprawdzian | ρ Spearmana | p (permutacje) | Werdykt |
|---|---|---|---|
| S2: odpowiedź modelu a prawda (obiekty) | 0,949 | < 0,001 | nie obalił |
| S2: odpowiedź modelu a prawda (palety) | 0,874 | < 0,001 | nie obalił |
| S2: odpowiedź modelu a prawda (kartony) | 0,816 | < 0,001 | nie obalił |
| S4: |błąd obiektów| a prawdziwa liczba obiektów | 0,691 | < 0,001 | nie obalił |

### Tabela 9. Sprawdzian S3: powtarzalność (przebieg 2 wobec 1)

| Gęstość (obiekty) | MAE obiekty: przebieg 1 | MAE obiekty: przebieg 2 | Różnica | Próg | Te same palety i kartony w obu przebiegach | Werdykt |
|---|---|---|---|---|---|---|
| ≤ 5 | 0,53 | 0,57 | 0,03 | 0,25 | 25 z 30 | nie obalił |
| 6-15 | 1,07 | 0,97 | 0,10 | 0,27 | 20 z 30 | nie obalił |
| > 15 | 3,70 | 3,80 | 0,10 | 0,93 | 8 z 20 | nie obalił |
| razem | 1,52 | 1,52 | 0,00 | 0,38 | 53 z 80 | – |

### Tabela 10. Sprawdzian S5: nadwyżka i niedobór obiektów (przebieg 1)

| Gęstość (obiekty) | Klatki z nadwyżką | Klatki z niedoborem | Klatki bez błędu | p (test znaków) | Werdykt |
|---|---|---|---|---|---|
| ≤ 5 | 2 | 5 | 23 | 0,453 | nie obalił |
| 6-15 | 7 | 11 | 12 | 0,481 | nie obalił |
| > 15 | 8 | 12 | 0 | 0,503 | nie obalił |
| razem | 17 | 28 | 35 | 0,135 | – |

### Tabela 11. Klatki z największym błędem (przebieg 1)

| Klatka | Gęstość | Palety: prawda / model | Kartony: prawda / model | |błąd palet| + |błąd kartonów| |
|---|---|---|---|---|
| V1-073 | > 15 | 1 / 11 | 18 / 0 | 28 |
| V1-051 | 6-15 | 0 / 8 | 11 / 0 | 19 |
| V1-046 | 6-15 | 1 / 5 | 5 / 0 | 9 |
| V1-062 | > 15 | 0 / 0 | 18 / 9 | 9 |
| V1-075 | > 15 | 8 / 10 | 12 / 5 | 9 |
| V1-072 | > 15 | 7 / 5 | 9 / 3 | 8 |
| V1-080 | > 15 | 6 / 5 | 12 / 6 | 7 |
| V1-006 | ≤ 5 | 0 / 2 | 5 / 1 | 6 |
| V1-076 | > 15 | 7 / 6 | 9 / 4 | 6 |
| V1-013 | ≤ 5 | 2 / 2 | 2 / 6 | 4 |

### Sprawdziany

```json
{
 "S1": {
  "<=5 palety": "nie obalił",
  "<=5 kartony": "nie obalił",
  "6-15 palety": "nie obalił",
  "6-15 kartony": "nie obalił",
  ">15 palety": "nie obalił",
  ">15 kartony": "obalił"
 },
 "S2": {
  "obiekty": {
   "rho": 0.9486105064385449,
   "p": 9.999000099990002e-05,
   "werdykt": "nie obalił"
  },
  "palety": {
   "rho": 0.8742084848245487,
   "p": 9.999000099990002e-05,
   "werdykt": "nie obalił"
  },
  "kartony": {
   "rho": 0.8156197429577803,
   "p": 9.999000099990002e-05,
   "werdykt": "nie obalił"
  }
 },
 "S3": {
  "<=5": "nie obalił",
  "6-15": "nie obalił",
  ">15": "nie obalił"
 },
 "S4": {
  "rho": 0.6914157500762957,
  "p": 9.999000099990002e-05,
  "obalil": false,
  "werdykt": "nie obalił"
 },
 "S5": {
  "<=5": {
   "p": 0.453125,
   "werdykt": "nie obalił"
  },
  "6-15": {
   "p": 0.480682373046875,
   "werdykt": "nie obalił"
  },
  ">15": {
   "p": 0.5034446716308594,
   "werdykt": "nie obalił"
  }
 }
}
```
