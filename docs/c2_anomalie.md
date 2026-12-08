# C2: Nadużycia v2: Isolation Forest i autoenkoder bez etykiet wobec RULES-22 i zwykłej kwoty

Data raportu: 2026-12-08 · Wersja: Nadużycia v2, Isolation Forest (`api/api/ai/fraud_model/versions/v2_if/`)
i Nadużycia v2, autoenkoder (`api/api/ai/fraud_model/versions/v2_ae/`); punkt odniesienia Nadużycia v0 (RULES-22) ·
Stan danych: eksport z 2026-09-30 · Zbiór oceny: Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny), 127 181 zdarzeń,
225 nadużyć z etykietą

## Wnioski

Oba modele uczone bez etykiet na zdarzeniach z 2024-01-01 – 2025-09-30 łapią w kolejce 100 zdarzeń dziennie więcej
nadużyć z Q1 2026 niż RULES-22: Isolation Forest 65 z 225 (recall 28,9%), autoenkoder 82 (36,4%), reguły 41,86
(18,6%), a złapana wartość rośnie z 29,8% do 75,7% i 74,5%, bez żadnej blokady (T2 i A1 nie obaliły, tabela 2).
Najprostsza linia bazowa bez uczenia, czyli 100 zdarzeń dziennie o najwyższej kwocie względem swojego typu, łapie
jednak 126 nadużyć (56,0%) i 92,8% ich wartości, więc sprawdzian A2 obalił oba modele: w tych danych wykrywanie
anomalii przegrywa ze zwykłym sortowaniem po kwocie, najwyraźniej przy operacjach punktowych (kwota: 42 z 90, autoenkoder
20, las izolacji 10, tabela 3). Kolejka autoenkodera prawie nie zależy od ziarna (94,8% wspólnych zdarzeń), lasu
izolacji mniej (80,0% i 81,3%; A3 nie obalił), a oba modele zgadzają się tylko w 58,6% kolejki (tabela 4). Wspólna
skala nie trzyma się w czasie: w Q4 2025 percentyl 0,99 z okresu uczenia przekracza 3,52% (las izolacji) i 2,04%
(autoenkoder) operacji punktowych zamiast 1%, więc kolejka przechyla się ku punktom (A4 obalił, tabela 5), czego
można się było spodziewać po krótkiej historii punktowej z docs/c2_cechy.md (S7). Dla Glazurexu znaczy to: żadnej
z wersji v2 nie wdrażamy (`current.yaml` zostaje `null`), a następna wersja musi pokonać nie tylko RULES-22, lecz
przede wszystkim ranking po kwocie, który na tym samym zbiorze łapie 126 nadużyć wobec 41,86 przy regułach, bez
ani jednej blokady.

## Tabele

**Jak liczymy.**

- **Dane.** Wejściem są cechy z tabeli `cechy_zdarzen` (docs/c2_cechy.md): każda policzona tylko z danych sprzed chwili
  zdarzenia, bez decyzji reguł i analityków. Etykiet nadużyć modele nie widzą.
- **Uczenie** na wszystkich zdarzeniach z 2024-01-01 - 2025-09-30 (czas lokalny), osobno dla zamówień, zwrotów
  i operacji punktowych (tabela 7). Każdy typ ma własną macierz cech: kwota, wiek konta i liczba wcześniejszych zdarzeń
  w skali logarytmicznej, godzina jako punkt na tarczy zegara, metoda płatności i rodzaj operacji jako kolumny 0/1,
  liczniki prędkości bez zmian. Cecha, która bywa pusta, dostaje zero i kolumnę „pusta”; kolumny zawsze puste albo
  stałe w danym typie odpadają. Zamówienia mają 24 kolumny, zwroty 15, operacje punktowe 18
  (`versions/v2_*/artefakty.json`).
- **Isolation Forest** (`v2_if`): las izolacji ze scikit-learn 1.9.1 z ustawieniami domyślnymi (100 drzew, próbka
  256 zdarzeń na drzewo), ziarno 0. Zdarzenie, które daje się odciąć od reszty po niewielu losowych cięciach, jest
  nietypowe.
- **Autoenkoder** (`v2_ae`): sieć z PyOD 3.6.9, która ściska zdarzenie do 2 liczb i odtwarza z nich wszystkie cechy
  (warstwy wejście → 8 → 4 → 2 → 4 → 8 → wyjście). Wynik anomalii to błąd odtworzenia. Domyślne warstwy PyOD (64, 32)
  są szersze niż wejście (15-24 cech), więc sieć mogłaby przepisywać cechy na wyjście; sprawdzają to A5 i A6.
  Pozostałe ustawienia to wartości domyślne PyOD (standaryzacja, 10 epok, partie po 32, dropout 0,2), ziarno 0.
- **Wspólna skala.** Wyniki różnych typów mają różne skale. Priorytet zdarzenia to percentyl jego wyniku wśród zdarzeń
  uczących tego samego typu: 0,999 znaczy „dziwniejsze niż 99,9% zdarzeń swojego typu z okresu uczenia”. Percentyl
  liczymy względem okresu uczenia, a nie dnia, bo tak samo dałoby się go policzyć w chwili decyzji.
- **Ocena** na Q1 2026 tą samą miarą co RULES-22 (`evals/porownanie.py`, docs/c2_reguly.md): w każdym dniu 100 zdarzeń
  o najwyższym priorytecie (4 analityków po 25 przeglądów). Modele nie blokują, więc całe 100 to kolejka do przeglądu;
  RULES-22 wlicza do setki także swoje blokady. Złapane to nadużycia z etykietą wśród wybranych, przy założeniu, że
  analityk rozpozna każde, które dostanie. Recall ważony wartością liczy `kwota_straty_pln`.
- **Q4 2025** (2025-10-01 - 2025-12-31) leży między uczeniem a testem. Używamy go tylko do sprawdzianów bez etykiet
  (A3-A6), żeby nie dotykać okresu testowego więcej niż raz.
- **Linia bazowa bez uczenia** (A2): priorytet to percentyl kwoty zdarzenia wśród zdarzeń uczących tego samego typu,
  czyli „najdroższe zdarzenia dnia względem swojego typu”.

Hipotezy i progi A1-A6 zapisałem w opisie `api/api/ai/fraud_model/evals/c2_anomalie.py`, zanim policzyłem cokolwiek
na Q4 2025 i Q1 2026. Skrypt uruchomiłem raz na podpróbie 1 500 zdarzeń każdego typu w każdym okresie, tylko żeby
wyłapać błędy w kodzie (znalazł jeden, w funkcji wybierającej top 100 dnia); liczb z tej próby nie używam, a hipotez
ani progów po niej nie zmieniałem. T1 i T2 to sprawdziany z `porownanie.py`, takie same jak dla RULES-22.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| T1 v2_if | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | 1 000 losowań kolejności w remisach | średnia losowań dalej niż 3 błędy standardowe | 65,000 wobec 65,00 | nie obalił |
| T2 v2_if | Wersja wybiera lepiej niż los (`porownanie.py`) | 100 losowych zdarzeń dziennie, 1 000 losowań | złapane nie więcej niż 97,5. percentyl losowań | 65,00 wobec 24 | nie obalił |
| A1 v2_if | Wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22 | złapane w Q1 2026 wobec Nadużyć v0, ten sam zbiór i miara | złapane nie więcej niż v0 | 65,00 wobec 41,86 | nie obalił |
| A2 v2_if | Wersja łapie więcej niż wynik bez uczenia: duża kwota | złapane wobec linii bazowej: percentyl kwoty w swoim typie, ten sam wybór top 100 | złapane nie więcej niż linia kwoty | 65,00 wobec 126,00 | obalił |
| A3 v2_if | Kolejka nie zależy od ziarna | modele z ziarnem 1 i 2 wobec zapisanego (ziarno 0): średni po dniach odsetek wspólnych zdarzeń w top 100, Q4 2025 (bez etykiet) | mniej niż 70% dla któregoś ziarna | ziarno 1: 80,0%; ziarno 2: 81,3% | nie obalił |
| A4 v2_if | Percentyle z uczenia pasują do nowych zdarzeń, wspólna skala nie faworyzuje typu | odsetek zdarzeń każdego typu z priorytetem powyżej 0,99 w Q4 2025 (w uczeniu 1%) | poza 0,5%-2% dla któregoś typu | zamówienie 1,38%; zwrot 1,11%; operacja punktowa 3,52% | obalił |
| T1 v2_ae | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | 1 000 losowań kolejności w remisach | średnia losowań dalej niż 3 błędy standardowe | 82,000 wobec 82,00 | nie obalił |
| T2 v2_ae | Wersja wybiera lepiej niż los (`porownanie.py`) | 100 losowych zdarzeń dziennie, 1 000 losowań | złapane nie więcej niż 97,5. percentyl losowań | 82,00 wobec 24 | nie obalił |
| A1 v2_ae | Wersja łapie w top 100 dziennie więcej nadużyć niż RULES-22 | złapane w Q1 2026 wobec Nadużyć v0, ten sam zbiór i miara | złapane nie więcej niż v0 | 82,00 wobec 41,86 | nie obalił |
| A2 v2_ae | Wersja łapie więcej niż wynik bez uczenia: duża kwota | złapane wobec linii bazowej: percentyl kwoty w swoim typie, ten sam wybór top 100 | złapane nie więcej niż linia kwoty | 82,00 wobec 126,00 | obalił |
| A3 v2_ae | Kolejka nie zależy od ziarna | modele z ziarnem 1 i 2 wobec zapisanego (ziarno 0): średni po dniach odsetek wspólnych zdarzeń w top 100, Q4 2025 (bez etykiet) | mniej niż 70% dla któregoś ziarna | ziarno 1: 94,8%; ziarno 2: 94,8% | nie obalił |
| A4 v2_ae | Percentyle z uczenia pasują do nowych zdarzeń, wspólna skala nie faworyzuje typu | odsetek zdarzeń każdego typu z priorytetem powyżej 0,99 w Q4 2025 (w uczeniu 1%) | poza 0,5%-2% dla któregoś typu | zamówienie 1,69%; zwrot 1,31%; operacja punktowa 2,04% | obalił |
| A5 v2_ae | Wąskie gardło nie pozwala sieci przepisywać cech | najwęższa warstwa wobec liczby cech; R² odtworzenia cech po standaryzacji w Q4 2025 | warstwa nie węższa albo R² ≥ 0,99 dla któregoś typu | warstwa 2 wobec 15-24 cech; R² zamówienie 0,0784, zwrot 0,0868, operacja punktowa 0,1405 | nie obalił |
| A6 v2_ae | Domyślne warstwy PyOD (64, 32) przepisują cechy lepiej niż wąskie gardło | ten sam autoenkoder z warstwami 64, 32 (ziarno 0); R² odtworzenia w Q4 2025 | R² domyślnych nie wyższe dla któregoś typu | zamówienie 0,7597 wobec 0,0784; zwrot 0,9025 wobec 0,0868; operacja punktowa 0,6879 wobec 0,1405 | nie obalił |

### Tabela 2. Top 100 dziennie w Q1 2026

Linia kwoty jest linią bazową (A2), a nie wersją: nie ma katalogu w `versions/` ani wiersza w `evals/porownanie.md`.
RULES-22 wlicza do setki swoje blokady, a uczciwe blokady (bez etykiety) kosztują K = 506 zł każda
(docs/c2_reguly.md); wersje v2 i linia kwoty niczego nie blokują.

| Wersja | Złapane nadużycia | Recall | Precyzja | Recall ważony wartością | Złapana wartość | Wybrane zdarzenia | W tym blokady |
|---|---|---|---|---|---|---|---|
| Nadużycia v0 (RULES-22) | 41,86 z 225 | 18,6% | 0,46% | 29,8% | 96 451,94 zł | 9 000 | 564 |
| Nadużycia v2, Isolation Forest | 65,00 z 225 | 28,9% | 0,72% | 75,7% | 244 910,07 zł | 9 000 | 0 |
| Nadużycia v2, autoenkoder | 82,00 z 225 | 36,4% | 0,91% | 74,5% | 241 211,22 zł | 9 000 | 0 |
| linia bazowa: percentyl kwoty w swoim typie | 126,00 z 225 | 56,0% | 1,40% | 92,8% | 300 367,38 zł | 9 000 | 0 |

### Tabela 3. Kolejka i złapane nadużycia według typu zdarzenia, Q1 2026

„Wybrane do kolejki” i „złapane” to wartości oczekiwane z `porownanie.py`; ułamki biorą się z remisów na granicy
setki, które w RULES-22 są częste (wiele zdarzeń ma ten sam priorytet „kolejka”), a w modelach prawie się nie zdarzają.

| Wersja | Typ | Zdarzenia | Wybrane do kolejki | Złapane nadużycia | Złapana wartość |
|---|---|---|---|---|---|
| Nadużycia v0 (RULES-22) | zamówienie | 71 897 | 5 201,23 (7,23% typu) | 34,14 z 95 | 88 420,76 z 271 622,91 zł |
| Nadużycia v0 (RULES-22) | zwrot | 8 425 | 2 309,45 (27,41% typu) | 4,29 z 40 | 4 941,03 z 33 969,58 zł |
| Nadużycia v0 (RULES-22) | operacja punktowa | 46 859 | 1 489,32 (3,18% typu) | 3,44 z 90 | 3 090,15 z 17 996,00 zł |
| Nadużycia v2, Isolation Forest | zamówienie | 71 897 | 3 705,00 (5,15% typu) | 46,00 z 95 | 227 474,51 z 271 622,91 zł |
| Nadużycia v2, Isolation Forest | zwrot | 8 425 | 481,00 (5,71% typu) | 9,00 z 40 | 13 495,56 z 33 969,58 zł |
| Nadużycia v2, Isolation Forest | operacja punktowa | 46 859 | 4 814,00 (10,27% typu) | 10,00 z 90 | 3 940,00 z 17 996,00 zł |
| Nadużycia v2, autoenkoder | zamówienie | 71 897 | 3 844,00 (5,35% typu) | 47,00 z 95 | 219 262,41 z 271 622,91 zł |
| Nadużycia v2, autoenkoder | zwrot | 8 425 | 520,00 (6,17% typu) | 15,00 z 40 | 16 618,31 z 33 969,58 zł |
| Nadużycia v2, autoenkoder | operacja punktowa | 46 859 | 4 636,00 (9,89% typu) | 20,00 z 90 | 5 330,50 z 17 996,00 zł |
| linia kwoty | zamówienie | 71 897 | 6 409,00 (8,91% typu) | 65,00 z 95 | 258 955,35 z 271 622,91 zł |
| linia kwoty | zwrot | 8 425 | 839,00 (9,96% typu) | 19,00 z 40 | 28 601,03 z 33 969,58 zł |
| linia kwoty | operacja punktowa | 46 859 | 1 752,00 (3,74% typu) | 42,00 z 90 | 12 811,00 z 17 996,00 zł |

### Tabela 4. Wspólne zdarzenia w top 100 dziennie (A3)

Wiersze z ziarnami to Q4 2025 (92 dni, bez etykiet). Ostatni wiersz to tylko opis: porównuje kolejki obu wersji
w Q1 2026 (90 dni) i nie jest sprawdzianem.

| Porównanie z zapisanym modelem (ziarno 0) | Ziarno | Dni | Wspólne średnio | Wspólne najmniej |
|---|---|---|---|---|
| Nadużycia v2, Isolation Forest | 1 | 92 | 80,0% | 72,0% |
| Nadużycia v2, Isolation Forest | 2 | 92 | 81,3% | 74,0% |
| Nadużycia v2, autoenkoder | 1 | 92 | 94,8% | 88,0% |
| Nadużycia v2, autoenkoder | 2 | 92 | 94,8% | 89,0% |
| Isolation Forest wobec autoenkodera (Q1 2026) | 0 | 90 | 58,6% | 44,0% |

### Tabela 5. Wspólna skala typów (A4) i remisy na szczycie

W okresie uczenia priorytet powyżej 0,99 ma z definicji 1% zdarzeń każdego typu. Priorytet 1 dostaje zdarzenie
z wynikiem wyższym niż każde zdarzenie uczące swojego typu; między takimi zdarzeniami kolejność to remis
(porównanie liczy go jako wartość oczekiwaną, T1).

| Wersja | Q4 2025: zamówienie powyżej 0,99 | Q4 2025: zwrot powyżej 0,99 | Q4 2025: operacja punktowa powyżej 0,99 | Q1 2026: zamówienie z priorytetem 1 | Q1 2026: zwrot z priorytetem 1 | Q1 2026: operacja punktowa z priorytetem 1 |
|---|---|---|---|---|---|---|
| Nadużycia v2, Isolation Forest | 1,38% | 1,11% | 3,52% | 0 | 0 | 2 |
| Nadużycia v2, autoenkoder | 1,69% | 1,31% | 2,04% | 6 | 1 | 3 |

### Tabela 6. Autoenkoder: liczba cech i R² odtworzenia w Q4 2025 (A5, A6)

R² 1 znaczy, że sieć odtwarza cechy bez błędu, a 0, że nie lepiej niż średnia z okresu uczenia. Wąskie gardło
odtwarza tylko 8-14% zmienności cech, więc błąd odtworzenia mierzy głównie, jak daleko zdarzenie leży od
przeciętnego (to interpretacja, niesprawdzona). Domyślne warstwy odtwarzają 69-90%, czyli więcej, ale nie
przepisują cech całkiem: przeszkadzają im zapewne dropout 0,2 i normalizacja wsadowa (niesprawdzone).

| Typ | Liczba cech na wejściu | R², warstwy 8, 4, 2 (`v2_ae`) | R², warstwy 64, 32 (domyślne PyOD) |
|---|---|---|---|
| zamówienie | 24 | 0,0784 | 0,7597 |
| zwrot | 15 | 0,0868 | 0,9025 |
| operacja punktowa | 18 | 0,1405 | 0,6879 |

### Tabela 7. Zdarzenia w okresach

| Typ | Uczenie (2024-01-01 – 2025-09-30) | Q4 2025 | Q1 2026 |
|---|---|---|---|
| zamówienie | 482 100 | 67 271 | 71 897 |
| zwrot | 61 477 | 8 823 | 8 425 |
| operacja punktowa | 207 488 | 45 777 | 46 859 |

## SQL i kod

Wszystko odtwarzają polecenia z katalogu głównego repozytorium (baza `glazurex.duckdb` i tabela `cechy_zdarzen` muszą
istnieć, docs/c2_cechy.md):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_if.model    # uczenie lasu izolacji (ok. 10 s)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_ae.model    # uczenie autoenkodera (ok. 30 min)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie        # tabela 2 (bez linii kwoty), T1, T2
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_anomalie       # A1-A6, tabele 1-7 (ok. 30 min)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v2_if --wersja v2_ae
poetry run pytest api/tests/test_anomalie_typow.py api/tests/test_fraud_porownanie.py
```

| Co | Gdzie |
|---|---|
| Kontrakt wersji nadużyć (`NAZWA`, `OPIS`, `priorytety(con, od, do)`, klasa `ModelNaduzyc`) | `api/api/ai/fraud_model/base.py` |
| Macierz cech każdego typu, osobny detektor na typ, priorytet jako percentyl, zapis i odczyt artefaktów | `api/api/ai/fraud_model/anomalie_typow.py` |
| Las izolacji (`IsolationForest`, ustawienia domyślne, ziarno 0) | `api/api/ai/fraud_model/versions/v2_if/model.py` |
| Autoenkoder (`AutoEncoder`, `hidden_neuron_list=[8, 4, 2]`, ziarno 0, CPU) | `api/api/ai/fraud_model/versions/v2_ae/model.py` |
| Kolumny macierzy każdego typu, liczba zdarzeń uczących, wersje bibliotek, SHA-256 pliku modelu | `versions/v2_if/artefakty.json`, `versions/v2_ae/artefakty.json` |
| Odczyt cech okresu z tabeli `cechy_zdarzen` | `wczytaj_cechy` w `api/api/ai/fraud_model/cechy/zapis.py` |
| Top 100 dziennie, recall, precyzja, recall ważony wartością, T1, T2 | `api/api/ai/fraud_model/evals/porownanie.py` → `wyniki_porownanie.json`, `porownanie.md` |
| Linia kwoty (tabele 2 i 3) | `priorytet_kwoty` w `api/api/ai/fraud_model/evals/c2_anomalie.py` |
| Tabela 3 (według typu, wartości oczekiwane jak w porównaniu) | `wedlug_typu` w `c2_anomalie.py` |
| Tabela 4 (A3) | `ucz_i_ocen`, `top_dzienne`, `wspolne_top` w `c2_anomalie.py` |
| Tabela 5 (A4, remisy) | `main` (klucz `a4_kalibracja`), `remisy` w `c2_anomalie.py` |
| Tabela 6 (A5, A6) | `r2_odtworzenia` w `c2_anomalie.py`, `Model.odtworzenie` w `versions/v2_ae/model.py` |
| Werdykty (tabela 1) | `werdykty` w `c2_anomalie.py` → `wyniki_c2_anomalie.json`, `tabele_c2_anomalie.md` |
| Przebiegi MLflow (eksperyment `fraud`, przebiegi `v2_if`, `v2_ae` z kopią modelu pod `model/`) | `api/api/ai/fraud_model/evals/zapis_mlflow.py` |

Zbiór oceny i etykiety bierze `zbior_oceny` z `porownanie.py`:

```sql
SELECT r.id_zdarzenia,
       timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien,
       e.id_zdarzenia IS NOT NULL AS z_etykieta,
       coalesce(e.kwota_straty_pln, 0) AS wartosc
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2026-01-01'
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2026-04-01'
```

Cechy wersje czytają z tabeli `cechy_zdarzen` dla okresu [od, do) (`wczytaj_cechy`):

```sql
SELECT * FROM cechy_zdarzen
WHERE czas_lokalny >= $od::TIMESTAMP AND czas_lokalny < $do::TIMESTAMP
ORDER BY id_zdarzenia
```

Uwaga techniczna o pliku autoenkodera: pierwszy zapis (`python -m …v2_ae.model`) utrwalił klasę modelu jako
`__main__.Model`, przez co inne skrypty nie mogły go wczytać. Poprawiłem `main()` w obu wersjach, las izolacji
wyuczyłem od nowa (deterministyczny), a nauczony autoenkoder wczytałem i zapisałem ponownie z klasą
`api.ai.fraud_model.versions.v2_ae.model.Model`, bez ponownego uczenia. Wyniki ponownie wczytanego modelu na zwrotach
i operacjach punktowych z okresu uczenia są co do bitu równe zapisanym przy uczeniu. Suma SHA-256 w
`versions/v2_ae/artefakty.json` dotyczy już poprawionego pliku. Uczenie od nowa tym samym poleceniem powinno dać ten sam
model (ziarno 0, CPU), ale tego nie sprawdzałem: zajęłoby kolejne 30 minut.
