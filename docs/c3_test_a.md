# C3: Wady płytek v1 na zbiorze testowym test_A

Data raportu: 2026-12-09 · Wersje: Wady płytek v1 (`versions/v1_transfer`) i Wady płytek v1, sama głowica
(`versions/v1_linear_probe`); test_A oceniony raz · Stan danych: eksport z 2026-09-30

## Wnioski

Na test_A (440 zdjęć, każda wersja oceniona raz) Wady płytek v1 ma accuracy 0,820 i macro-F1 0,772, nazywa wadą 73
z 80 pęknięć i odprysków (recall wad krytycznych 91,2%) i odsyła do kontrolera 18 z 240 dobrych płytek (7,5%), czyli
wyraźnie lepiej niż „zawsze `ok`” (macro-F1 0,118, T1 nie obalił) i blisko walidacji (macro-F1 0,807, T2 nie
obalił). Sama głowica (linear probe na zamrożonej sieci ImageNet) ma na test_A macro-F1 0,523, recall krytycznych 75,0%
i odsyła do kontrolera 17,1% dobrych płytek, więc douczenie całej sieci daje +0,250 macro-F1 (przedział 95% 0,187–0,310;
T3 nie obalił). Obie wersje rozpoznają jednak światło zamiast wady: v1 nazywa wadą 140 ze 170 wad spod zimnego światła
linii 1 i tylko 12 z 30 spod ciepłego światła linii 2 i 3, a dobre płytki odsyła do kontrolera w 16 z 60 przypadków pod
zimnym światłem i w 2 ze 180 pod ciepłym (T4 i T5 obaliły). Test_A powtarza skład treningu (170 z 200 zdjęć wad
i 60 z 240 dobrych płytek spod zimnego światła), a na taśmie każda linia daje mniej więcej jedną trzecią płytek
(docs/c3_zbiory.md, tabela 9b), więc wynik test_A nie pokazuje, ile dobrych płytek z linii 1 trafi do kontrolera ani
ile wad z linii 2 i 3 przejdzie dalej. Dla Glazurexu znaczy to, że v1 nie awansuje (`current.yaml` zostaje `null`):
recall krytycznych 91,2% nie ma jeszcze progu odbioru, bo brakuje kosztów od kierownika jakości, a następna wersja musi
odciąć skrót „światło = wada”, zanim pójdzie na test_B, który ma wyłącznie zdjęcia spod ciepłego światła.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/porownanie.py`. Wyniki: `evals/wyniki_porownanie.json`, przewidywania
dla każdego zdjęcia: `evals/predykcje/<wersja>_test_A.csv` i `<wersja>_walidacja.csv`, tabele w tej samej postaci co
niżej: `evals/porownanie.md` i `evals/tabele_porownanie.md` (ścieżki względem `api/api/ai/wady_model/`).

**Jak liczę.** Klasa zdjęcia to klasa o najwyższym p, bez progu. **Accuracy** to odsetek zdjęć z właściwą klasą.
**Czułość** (recall) klasy to część zdjęć tej klasy, które model rozpoznał. **F1** łączy czułość z precyzją.
**Macro-F1** to średnia F1 sześciu klas, w której każda klasa waży tyle samo. **Recall wad krytycznych** to część zdjęć
pęknięć i odprysków, które model nazwał dowolną wadą: płytka nie przejdzie wtedy jako dobra, nawet jeśli model pomyli
rodzaj wady. **Odsetek do kontrolera** to część dobrych płytek (`ok`), które model oznaczył jako wadę, czyli odesłał do
kontrolera bez potrzeby. Na taśmie dobre płytki to zdecydowana większość (MES odrzuca 3,46% płytek, docs/c3_zbiory.md,
tabela 9b), więc ta liczba wyznacza obciążenie kontrolera. Odsetek wszystkich zdjęć testu oznaczonych jako wada
(tabela 7) zależy od sztucznych proporcji klas w teście, więc go nie porównujemy. W nawiasach: przedział 95%
z bootstrapu po zdjęciach (1000 losowań ze zwracaniem, ziarno 2026). Przewidywania liczone na CPU.

**Jak użyłem test_A.** Kod oceny najpierw przeszedł całą ocenę na walidacji, zamiast testu (`--proba`), i odtworzył
znane wyniki walidacji obu wersji. Potem jedno uruchomienie z `--zbior test_A` oceniło obie wersje. Skrypt nie ocenia
drugi raz wersji, która ma już wynik na danym zbiorze, a tabele powstają z pliku wyników bez ponownego czytania zdjęć.
Na test_A niczego nie stroiłem.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi zapisałem w opisie `porownanie.py` przed pierwszą oceną na test_A. Wyniki walidacji v1
(docs/c3_v1_transfer.md) już wtedy znałem, wyników testu nie. Werdykty liczy kod (klucz `sprawdziany`
w `wyniki_porownanie.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | `v1_transfer` | Werdykt | `v1_linear_probe` | Werdykt |
|---|---|---|---|---|---|---|---|
| T1 | Wersja rozpoznaje klasy lepiej niż „zawsze `ok`” | macro-F1 na test_A (tabela 2) | macro-F1 ≤ 0,118 + 0,10 | 0,772 | nie obalił | 0,523 | nie obalił |
| T2 | Walidacja przewiduje wynik testu (test_A pochodzi z tego samego okresu co trening) | macro-F1 test_A wobec walidacji (tabela 7) | różnica ponad 0,10 | 0,772 wobec 0,807 (−0,035) | nie obalił | 0,523 wobec 0,575 (−0,052) | nie obalił |
| T3 | Douczenie całej sieci daje więcej niż sama głowica | bootstrap par: te same 1000 losowań zdjęć test_A dla obu wersji | w ponad 5% losowań macro-F1 `v1_transfer` nie większe niż `v1_linear_probe` | różnica +0,250 (95%: 0,187–0,310); 0 z 1000 losowań bez przewagi | nie obalił | (ta sama para) | – |
| T4 | Wersja wykrywa wady tak samo pod ciepłym światłem (linie 2, 3) jak pod zimnym (linia 1) | odsetek zdjęć wad nazwanych dowolną wadą w każdym świetle (tabela 6) | pod ciepłym o ponad 20 pp mniej | 82,4% (140 ze 170) wobec 40,0% (12 z 30): 42,4 pp mniej | obalił | 78,2% (133 ze 170) wobec 10,0% (3 z 30): 68,2 pp mniej | obalił |
| T5 | Odsetek do kontrolera nie zależy od światła | odsetek dobrych płytek oznaczonych jako wada w każdym świetle (tabela 6) | pod zimnym o ponad 10 pp więcej | 26,7% (16 z 60) wobec 1,1% (2 ze 180): 25,6 pp więcej | obalił | 66,7% (40 z 60) wobec 0,6% (1 ze 180): 66,1 pp więcej | obalił |
| – | Recall wad krytycznych wystarcza do wdrożenia | brak: potrzebny koszt przepuszczonej wady krytycznej i koszt niepotrzebnego odesłania do kontrolera (`jakosc_bc/zalozenia.yaml` jest pusty) | – | 91,2% (73 z 80) | niesprawdzony | 75,0% (60 z 80) | niesprawdzony |

Pod ciepłym światłem test_A ma tylko 30 zdjęć wad, w tym 12 pęknięć i odprysków, więc odsetki w tym świetle są
niepewne. Różnice w T4 i T5 są jednak ponad dwa razy większe niż progi, a ten sam kierunek miała walidacja
(docs/c3_v1_transfer.md, W2b i W2c).

### Tabela 2. Porównanie wersji na test_A

Tabela z `api/api/ai/wady_model/evals/porownanie.md`.

| Wersja | Zbiór testowy | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera |
|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | test_A (440 zdjęć) | 0,820 (0,784–0,855) | 0,772 (0,723–0,814) | 73 z 80: 91,2% (85,0%–97,1%) | 18 z 240: 7,5% (4,4%–11,2%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A (440 zdjęć) | 0,648 (0,602–0,693) | 0,523 (0,465–0,574) | 60 z 80: 75,0% (65,5%–84,4%) | 41 z 240: 17,1% (12,1%–21,7%) |
| linia bazowa: zawsze `ok` | test_A (440 zdjęć) | 0,545 (0,498–0,593) | 0,118 (0,111–0,124) | 0 z 80: 0,0% (0,0%–0,0%) | 0 z 240: 0,0% (0,0%–0,0%) |

### Tabela 3. Czułość i F1 każdej klasy na test_A

Najsłabiej obie wersje rozpoznają odchyłkę odcienia i wypaczenie, tak samo jak na walidacji.

| Klasa | Zdjęcia | v1_transfer: czułość | v1_linear_probe: czułość | v1_transfer: F1 | v1_linear_probe: F1 |
|---|---|---|---|---|---|
| ok | 240 | 0,925 | 0,829 | 0,871 | 0,791 |
| pekniecie | 40 | 0,750 | 0,400 | 0,845 | 0,457 |
| odprysk | 40 | 0,925 | 0,600 | 0,949 | 0,706 |
| plama_szkliwa | 40 | 0,775 | 0,525 | 0,873 | 0,583 |
| odchylka_odcienia | 40 | 0,475 | 0,350 | 0,559 | 0,301 |
| wypaczenie | 40 | 0,550 | 0,275 | 0,537 | 0,297 |

### Tabela 4. Macierz pomyłek `v1_transfer` na test_A

Wiersz to prawdziwa klasa, kolumna to klasa wskazana przez model. Prawie wszystkie pomyłki na wadach to `ok` (kolumna
„→ ok”). Dobre płytki model myli najczęściej z wypaczeniem (14 z 240).

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 222 | 0 | 0 | 0 | 4 | 14 |
| pekniecie | 5 | 30 | 0 | 0 | 2 | 3 |
| odprysk | 2 | 1 | 37 | 0 | 0 | 0 |
| plama_szkliwa | 7 | 0 | 1 | 31 | 1 | 0 |
| odchylka_odcienia | 18 | 0 | 0 | 0 | 19 | 3 |
| wypaczenie | 16 | 0 | 0 | 0 | 2 | 22 |

### Tabela 5. Macierz pomyłek `v1_linear_probe` na test_A

Sama głowica myli też wady między sobą i częściej wskazuje odchyłkę odcienia przy dobrych płytkach (22 z 240).

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 199 | 4 | 2 | 1 | 22 | 12 |
| pekniecie | 10 | 16 | 1 | 4 | 6 | 3 |
| odprysk | 10 | 2 | 24 | 2 | 1 | 1 |
| plama_szkliwa | 10 | 2 | 1 | 21 | 3 | 3 |
| odchylka_odcienia | 17 | 4 | 0 | 1 | 14 | 4 |
| wypaczenie | 17 | 2 | 0 | 3 | 7 | 11 |

### Tabela 6. Wyniki na test_A według światła (sprawdziany T4 i T5)

Zimne światło to linia 1 (kamera A), ciepłe to linie 2 i 3 (kamera B; docs/c3_zbiory.md, tabela 13d).

| Wersja | Światło | Zdjęcia | Trafność (6 klas) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| v1_transfer | zimne (linia 1) | 230 | 74,8% | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) |
| v1_transfer | ciepłe (linie 2, 3) | 210 | 90,0% | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 z 180 (1,1%) |
| v1_linear_probe | zimne (linia 1) | 230 | 44,8% | 133 z 170 (78,2%) | 57 z 68 (83,8%) | 40 z 60 (66,7%) |
| v1_linear_probe | ciepłe (linie 2, 3) | 210 | 86,7% | 3 z 30 (10,0%) | 3 z 12 (25,0%) | 1 z 180 (0,6%) |

### Tabela 7. Test_A a walidacja (te same miary, ten sam kod)

Walidacja: 330 zdjęć z treningu (`evals/podzial_walidacji.json`). Ostatnia kolumna zależy od proporcji klas w zbiorze,
więc służy tylko do kontroli.

| Wersja | Zbiór | Zdjęcia | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | Oznaczone jako wada (wszystkie zdjęcia) |
|---|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja | 330 | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 121 z 330 (36,7%) |
| Wady płytek v1 (`v1_transfer`) | test_A | 440 | 0,820 | 0,772 | 73 z 80 (91,2%) | 18 z 240 (7,5%) | 170 z 440 (38,6%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | walidacja | 330 | 0,694 | 0,575 | 44 z 61 (72,1%) | 21 z 180 (11,7%) | 123 z 330 (37,3%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A | 440 | 0,648 | 0,523 | 60 z 80 (75,0%) | 41 z 240 (17,1%) | 177 z 440 (40,2%) |
| linia bazowa: zawsze `ok` | walidacja | 330 | 0,545 | 0,118 | 0 z 61 (0,0%) | 0 z 180 (0,0%) | 0 z 330 (0,0%) |
| linia bazowa: zawsze `ok` | test_A | 440 | 0,545 | 0,118 | 0 z 80 (0,0%) | 0 z 240 (0,0%) | 0 z 440 (0,0%) |

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć; `v1_transfer` wytrenowany
wcześniej, docs/c3_v1_transfer.md):

```bash
# 1. sama głowica: ta sama funkcja uczenia co v1_transfer, bez fazy całej sieci (ok. 1,5 min na MPS)
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_linear_probe.trening
# 2. próba kodu oceny na walidacji (zapis do katalogu tymczasowego), potem jedna ocena na test_A
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_A
# 3. same tabele z pliku wyników (bez czytania zdjęć) i zapis w MLflow (eksperyment wady)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow
```

Zdjęcia i etykiety czyta `metadane_zbioru` z `api/api/ai/wady_model/dane.py` (baza tylko do odczytu), a pliki JPEG
adapter `api/api/adapters/pliki/zdjecia.py`:

```sql
SELECT id_zdjecia, sciezka, etykieta, linia, warunki, id_partii, rodzina_kolekcji, format
FROM metadane_zdjec
WHERE zbior = 'test_A'
ORDER BY id_zdjecia
```

Walidację czyta to samo zapytanie z `zbior = 'trening'`, z filtrem do zdjęć z `evals/podzial_walidacji.json`
(`wczytaj_podzial`). Funkcje w `porownanie.py`, w kolejności tabel:

- **Tabela 1**: `sprawdziany` (T1, T2, T4, T5 dla każdej wersji; T3 to bootstrap par na tych samych losowaniach,
  `losowania` z ziarnem 2026).
- **Tabele 2-5 i 7**: `przewidywania` (model z `artefakty/`, sprawdzona suma SHA-256, CPU), `miary` (accuracy,
  macro-F1, czułość, precyzja i F1 klas, macierz pomyłek, recall wad krytycznych, odsetek do kontrolera; scikit-learn),
  `przedzialy` (bootstrap) i `zawsze_ok` (linia bazowa); tabele składa `tabela_porownania` i `tabele_szczegolowe`.
- **Tabela 6**: `miary`, część `swiatla` (linia 1 to zimne światło, linie 2 i 3 ciepłe).
- **MLflow**: `zapis_mlflow.py`, funkcje `zapis_v1_transfer` i `zapis_v1_linear_probe` (metryki `walidacja/*`
  i `test_A/*`, werdykty jako tagi `sprawdzian/test_A/T*`, kopia wag pod `model/`).

## Decyzje podjęte bez właściciela

- **Odsetek do kontrolera** liczę wśród dobrych płytek, a nie wśród wszystkich zdjęć testu. Polecenie wymienia
  „odsetek płytek dobrych oznaczonych jako wada”, a proporcje klas w teście (54,5% `ok`) są sztuczne, więc odsetek
  wszystkich oznaczonych zdjęć nie mówi nic o pracy kontrolera na taśmie. Podaję go tylko w tabeli 7.
- **Sama głowica jako osobna wersja** (`versions/v1_linear_probe`). `v1_transfer` nie zapisał modelu po fazie głowicy,
  a starej wersji nie nadpisuję. Nowy katalog uczy tą samą funkcją, z tym samym ziarnem i podziałem, bez fazy całej
  sieci. Przebieg wyszedł równy epokom 1-5 `v1_transfer` we wszystkich pięciu epokach, co do szóstego miejsca po
  przecinku (`historia` w obu `artefakty.json`).
- **Wyniki według światła** (tabela 6, T4, T5) dodałem, choć polecenie ich nie wymieniało, bo walidacja pokazała, że
  model rozpoznaje światło zamiast wady (docs/c3_v1_transfer.md).
- **Przedziały 95% z bootstrapu** dodałem, bo przy 40 zdjęciach na klasę różnice o kilka punktów mogą być przypadkiem.
- **Eksperyment `wady` w MLflow** założyłem w poprzednim kroku (przebieg `v1_transfer` z wynikami walidacji). Teraz
  doszedł drugi przebieg `v1_transfer` z wynikami test_A i osobny przebieg `v1_linear_probe`. Pierwszego przebiegu nie
  usuwałem, bo MLflow ma przechowywać każdą ocenę.
- **Nowa tabela `api/api/ai/wady_model/evals/porownanie.md`** ma kolumny z polecenia. Trzy wiersze trafiły też do
  wspólnego `evals/porownanie.md` w katalogu głównym (zasada 4): sama głowica na walidacji, obie wersje na test_A.
- **Bez awansu**: `current.yaml` zostaje `null`.

## Pytania

- Czy oceniać v1 na test_B teraz (same zdjęcia spod ciepłego światła; po T4 spodziewam się słabego wyniku), czy
  zostawić test_B dla wersji, która odetnie skrót światła?
- Do Grzegorza Lisa: ile kosztuje płytka z wadą krytyczną, która dojdzie do klienta, a ile niepotrzebne odesłanie dobrej
  płytki do kontrolera? Bez tego recall krytycznych 91,2% przy 7,5% odesłań nie ma oceny „wystarcza / nie wystarcza”.
- Czy „odsetek do kontrolera” ma znaczyć dobre płytki oznaczone jako wada (jak tutaj), czy odsetek całej produkcji
  odsyłanej do kontrolera? Ten drugi trzeba by przeliczyć na proporcje linii i wad z taśmy (MES), a nie z test_A.
