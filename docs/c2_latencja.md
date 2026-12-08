# C2: Czas odpowiedzi POST /score pod obciążeniem 50 zapytań na sekundę

Data raportu: 2026-12-09 · Wersja: endpoint POST /score (`api/api/main.py`, `ryzyko_bc/ocena.py`) z aktywnym modelem
`v4_kalibracja_typow` (od tego dnia w `api/api/ai/fraud_model/current.yaml`) · Stan danych: eksport z 2026-09-30; stan
cech w Redis na 2026-04-01 00:00:00 (zaraz po odtworzonym Q1 2026), zapytania to zdarzenia z 2026-04-01 – 2026-04-07

Uwaga z 2026-12-09 (później): od decyzji Roberta Malinowskiego i Joanny Pietrzak POST /score już nie kieruje zdarzeń
do kolejki (tylko blokada albo przepuszczenie), a kolejkę dnia układa ranking p × L (docs/c2_kolejka.md). Liczby tego
raportu dotyczą reguły z dnia testu.

## Wnioski

Przy 50 zapytaniach na sekundę rozłożonych w czasie (jedno co 20 ms) endpoint odpowiada w p50 8,91 ms i p99
20,21 ms mierzonych u klienta, już na jednym procesie (na czterech: 9,15 i 18,85 ms), bez trybu
awaryjnego i bez błędów, więc sprawdziany L1-L3 nie obaliły, a limit 100 ms ma kilkakrotny zapas. Ten sam ruch
w paczkach po 50 zapytań naraz co sekundę nie mieści się w limicie: w pierwszej konfiguracji p99 wyniósł 225,38 ms,
a 83,10% odpowiedzi poszło trybem awaryjnym; po zmniejszeniu puli wątków, przerywaniu spóźnionych ocen i przy 8
procesach nadal p99 to 143,50 ms, a tryb awaryjny 17,93% (L1 i L3 obaliły), bo 50 ocen naraz czeka na siebie:
mediana czasu w serwerze rośnie z 7,94 ms przy ruchu równomiernym do 51,75 ms przy paczkach, choć sam model liczy
jedną ocenę w ok. 6,97 ms. Tryb awaryjny działa: przy sztucznym opóźnieniu oceny
150 ms każda z 279 odpowiedzi pochodzi z reguł R05 i R14, blokuje dokładnie 140 zdarzeń z tymi regułami,
resztę kieruje do kolejki, a p99 wynosi 109,12 ms (L4 nie obalił; przy paczkach obalił, 142,74 ms). Model
odpowiada przez kontrakt decyzją i trzema powodami, np. blokada przy p = 0,25: „kwota 6 025,98 zł”, „płatność BLIK-iem”, „kwota 24,0 razy wyższa niż zwykle na tym koncie”. Dla Glazurexu
wynika z tego, że bramka powinna wysyłać każde zdarzenie od razu, pojedynczo, a nie paczkami, i że ruch rzędu 50 zdarzeń
na sekundę obsłuży jeden proces API.

## Tabele

**Jak działa endpoint.**

- **Wejście:** zdarzenie z polami, które bramka, e-sklep i Club znają w chwili decyzji (`ZdarzenieDoOceny`: typ,
  chwila w UTC, kwota, konto, członek Club, urządzenie, adres i jego typ, karta, metoda płatności, data założenia konta,
  konto w grafie) oraz reguły RULES-22 policzone przez bramkę (`reguly_trafione`), tylko do trybu awaryjnego.
- **Cechy:** liczy je ta sama logika co konsument strumienia (`ryzyko_bc/strumien/`), z jednego potoku Redis. Są to
  liczniki prędkości i historia konta ze stanu, który zapisuje konsument, oraz cechy grafu z ostatniej migawki. API
  tylko czyta stan.
- **Model:** aktywna wersja z `current.yaml` przez kontrakt `base.py`: `Model.wczytaj()` przy starcie API,
  `priorytet` (p) i nowa, opcjonalna metoda `wplyw_cech`, czyli wkład każdej cechy w wynik (dla LightGBM metoda TreeSHAP;
  suma wkładów daje logit surowego wyniku).
- **Decyzja:** `ryzyko_bc/decyzja.py`. Blokada, gdy p > K / (L + K) dla typu zdarzenia. Kolejka, gdy
  p × L × 0,92 > koszt przeglądu, w kolejności przyjścia do 95 zdarzeń dnia (licznik w Redis). Inaczej przepuść.
- **Powody:** trzy cechy z największym wkładem w stronę decyzji, opisane prostym językiem (`ryzyko_bc/powody.py`).
- **Limit 100 ms:** ocena biegnie w puli wątków. Jeśli nie skończy się w 95 ms od wejścia do endpointu (5 ms zapasu na
  odpowiedź) albo skończy się błędem, decydują same reguły R05 i R14: blokada, gdy któraś trafiła, inaczej kolejka.
  Zdarzenie jest wtedy zawsze oznaczone do przeglądu analityka.

**Jak mierzę.** Locust (`dev/obciazenie/locustfile.py`) wysyła zapytania z tego samego komputera. Czas „u klienta” to
całe zapytanie HTTP (`time.perf_counter`), a czas „w serwerze” to czas obsługi w endpoincie (`czas_ms` z odpowiedzi).
Percentyle liczę z czasu każdego zapytania (numpy), a percentyle locusta, zaokrąglone, są w tabeli 2 obok do kontroli.
Stan w Redis zostaje przez cały test na 2026-04-01 00:00:00. Zdarzenie z 3 kwietnia nie widzi więc wcześniejszych zdarzeń
kwietnia, co nie zmienia czasu obliczeń. Przebiegi 2 i 3 dopisałem po obaleniu przebiegu 1, każdy z planem i progami
zapisanymi w `obciazenie.py` przed uruchomieniem.

### Tabela 1. Sprawdziany

| Kod | Hipoteza | Sprawdzian | Próg obalenia | Werdykty |
|---|---|---|---|---|
| L1 | Endpoint mieści się w 100 ms przy 50 zapytaniach na sekundę | p99 czasu u klienta w przebiegu 2-minutowym | p99 ≥ 100 ms | 1: paczki, 1 proces: obalił (p99 225,38 ms); 2: „równomierny” (w praktyce paczki), 1 proces: obalił (p99 169,34 ms); 2: „równomierny” (w praktyce paczki), 4 procesy: obalił (p99 136,10 ms); 2: paczki, 4 procesy: obalił (p99 156,95 ms); 3: równomierny, 1 proces: nie obalił (p99 20,21 ms); 3: równomierny, 4 procesy: nie obalił (p99 18,85 ms); 3: paczki, 8 procesów: obalił (p99 143,50 ms) |
| L2 | Test daje zakładane obciążenie | liczba zapytań i błędów HTTP | mniej niż 5 880 zapytań albo choć jeden błąd | 1: paczki, 1 proces: nie obalił (6 000 zapytań, błędów 0); 2: „równomierny” (w praktyce paczki), 1 proces: nie obalił (6 000 zapytań, błędów 0); 2: „równomierny” (w praktyce paczki), 4 procesy: nie obalił (6 000 zapytań, błędów 0); 2: paczki, 4 procesy: nie obalił (6 000 zapytań, błędów 0); 3: równomierny, 1 proces: nie obalił (5 892 zapytań, błędów 0); 3: równomierny, 4 procesy: nie obalił (5 892 zapytań, błędów 0); 3: paczki, 8 procesów: nie obalił (5 900 zapytań, błędów 0) |
| L3 | Tryb awaryjny to wyjątek | odsetek odpowiedzi z reguł R05 i R14 | 1% albo więcej | 1: paczki, 1 proces: obalił (83,10%); 2: „równomierny” (w praktyce paczki), 1 proces: obalił (71,30%); 2: „równomierny” (w praktyce paczki), 4 procesy: obalił (33,60%); 2: paczki, 4 procesy: obalił (48,65%); 3: równomierny, 1 proces: nie obalił (0,00%); 3: równomierny, 4 procesy: nie obalił (0,00%); 3: paczki, 8 procesów: obalił (17,93%) |
| L4 | Tryb awaryjny działa w żywym API | opóźnienie oceny 150 ms, 10 zapytań na sekundę przez 30 s, zdarzenia z R05 lub R14 na przemian z innymi | choć jedna odpowiedź z modelu, bez `do_kolejki`, z blokadą bez R05 i R14 albo bez blokady mimo nich, albo p99 ≥ 120 ms | 1: awaryjny (opóźnienie 150 ms), paczki, 1 proces: nie obalił (z modelu 0, p99 110,87 ms); 2: awaryjny (opóźnienie 150 ms), paczki, 4 procesy: obalił (z modelu 0, p99 142,74 ms); 3: awaryjny (opóźnienie 150 ms), równomierny, 4 procesy: nie obalił (z modelu 0, p99 109,12 ms) |

Testy w `api/tests/test_ocena.py` sprawdzają resztę. Cechy z /score są równe cechom z SQL `cechy_zdarzen` (miniatura
bazy, dwa zdarzenia z tej samej chwili). Progi decyzji, limit kolejki dnia, trzy powody i ich odmiana są poprawne.
Tryb awaryjny włącza się po 100 ms, przy błędzie modelu i bez gotowego modelu. Prawdziwy model v4 odpowiada przez
kontrakt.

### Tabela 2. Przebiegi testu: czas odpowiedzi w milisekundach

„Paczki”: 50 zapytań naraz co sekundę; „równomierny”: jedno zapytanie co 20 ms (tabela 3).

| Przebieg | API | Zapytania (na sekundę) | Błędy | U klienta p50 | p90 | p99 | max | W serwerze p50 / p99 | Locust p50 / p99 | Tryb awaryjny | Blokada / kolejka / przepuść |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1: paczki, 1 proces | 1 proc., 8 wątków, przerywanie nie | 6 000 (50,41) | 0 | 137,86 | 180,00 | **225,38** | 295,05 | 112,34 / 196,40 | 140 / 230 | 83,10% | 5 / 5002 / 993 |
| 2: „równomierny” (w praktyce paczki), 1 proces | 1 proc., 2 wątki, przerywanie tak | 6 000 (50,42) | 0 | 113,01 | 130,39 | **169,34** | 183,76 | 98,32 / 122,12 | 110 / 170 | 71,30% | 5 / 4296 / 1699 |
| 2: „równomierny” (w praktyce paczki), 4 procesy | 4 proc., 2 wątki, przerywanie tak | 6 000 (50,42) | 0 | 90,33 | 123,20 | **136,10** | 166,65 | 69,88 / 105,91 | 90 / 140 | 33,60% | 6 / 2069 / 3925 |
| 2: paczki, 4 procesy | 4 proc., 2 wątki, przerywanie tak | 6 000 (50,41) | 0 | 110,04 | 132,05 | **156,95** | 180,88 | 91,94 / 109,78 | 110 / 160 | 48,65% | 5 / 2952 / 3043 |
| 3: równomierny, 1 proces | 1 proc., 2 wątki, przerywanie tak | 5 892 (50,01) | 0 | 8,91 | 10,47 | **20,21** | 62,29 | 7,94 / 16,09 | 9 / 20 | 0,00% | 6 / 72 / 5814 |
| 3: równomierny, 4 procesy | 4 proc., 2 wątki, przerywanie tak | 5 892 (50,01) | 0 | 9,15 | 10,72 | **18,85** | 46,97 | 8,14 / 15,22 | 9 / 19 | 0,00% | 6 / 72 / 5814 |
| 3: paczki, 8 procesów | 8 proc., 2 wątki, przerywanie tak | 5 900 (50,42) | 0 | 73,18 | 119,99 | **143,50** | 221,07 | 51,75 / 103,12 | 73 / 140 | 17,93% | 6 / 1113 / 4781 |

### Tabela 3. Kiedy w sekundzie wychodziły zapytania (liczba zapytań w każdej dziesiątej części sekundy)

Profil „równomierny” przebiegu 2 nie zadziałał: locust (`constant_throughput`) trzymał wszystkich użytkowników w jednej
fazie, więc i on wysyłał paczki. Przebieg 3 ma stały takt każdego użytkownika.

| Przebieg | 0,0-0,1 s | 0,1-0,2 s | 0,2-0,3 s | 0,3-0,4 s | 0,4-0,5 s | 0,5-0,6 s | 0,6-0,7 s | 0,7-0,8 s | 0,8-0,9 s | 0,9-1,0 s |
|---|---|---|---|---|---|---|---|---|---|---|
| 1: paczki, 1 proces | 5 811 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 189 |
| 2: „równomierny” (w praktyce paczki), 1 proces | 1 045 | 6 | 5 | 6 | 5 | 8 | 6 | 3 | 3 | 4 913 |
| 2: „równomierny” (w praktyce paczki), 4 procesy | 609 | 4 | 5 | 6 | 5 | 8 | 7 | 2 | 3 | 5 351 |
| 2: paczki, 4 procesy | 5 819 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 181 |
| 3: równomierny, 1 proces | 585 | 589 | 585 | 591 | 584 | 602 | 573 | 606 | 576 | 601 |
| 3: równomierny, 4 procesy | 576 | 598 | 592 | 590 | 581 | 596 | 579 | 602 | 580 | 598 |
| 3: paczki, 8 procesów | 5 277 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 623 |
| 1: awaryjny (opóźnienie 150 ms), paczki, 1 proces | 299 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| 2: awaryjny (opóźnienie 150 ms), paczki, 4 procesy | 298 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 2 |
| 3: awaryjny (opóźnienie 150 ms), równomierny, 4 procesy | 27 | 31 | 25 | 28 | 29 | 28 | 28 | 29 | 26 | 28 |

### Tabela 4. Etapy oceny z modelu: mediana / p99 w milisekundach (w wątku puli, bez czekania w kolejce wątków)

| Przebieg | Cechy z Redis | Model (p i wkłady cech) | Decyzja (z licznikiem kolejki) | Powody |
|---|---|---|---|---|
| 1: paczki, 1 proces | 3,67 / 19,75 | 53,14 / 82,65 | 0,00 / 3,19 | 0,02 / 0,04 |
| 2: „równomierny” (w praktyce paczki), 1 proces | 1,35 / 6,77 | 10,62 / 23,16 | 0,00 / 0,53 | 0,02 / 0,04 |
| 2: „równomierny” (w praktyce paczki), 4 procesy | 1,51 / 8,29 | 12,36 / 28,17 | 0,00 / 0,59 | 0,02 / 0,05 |
| 2: paczki, 4 procesy | 1,59 / 8,47 | 12,06 / 28,18 | 0,00 / 0,55 | 0,02 / 0,05 |
| 3: równomierny, 1 proces | 0,72 / 2,34 | 6,97 / 13,76 | 0,00 / 0,31 | 0,02 / 0,04 |
| 3: równomierny, 4 procesy | 0,80 / 2,29 | 7,05 / 12,96 | 0,00 / 0,31 | 0,02 / 0,04 |
| 3: paczki, 8 procesów | 2,00 / 13,26 | 14,41 / 35,04 | 0,00 / 0,46 | 0,02 / 0,07 |

### Tabela 5. Tryb awaryjny w przebiegach z opóźnieniem oceny 150 ms

| Przebieg | Zapytania | Z modelu | Z R05 lub R14 (zablokowane) | Blokady bez R05 i R14 | Bez oznaczenia do kolejki | U klienta p50 / p99 | W serwerze p50 / p99 | L4 |
|---|---|---|---|---|---|---|---|---|
| 1: awaryjny (opóźnienie 150 ms), paczki, 1 proces | 300 | 0 | 150 (150) | 0 | 0 | 105,95 / 110,87 | 97,75 / 99,74 | nie obalił |
| 2: awaryjny (opóźnienie 150 ms), paczki, 4 procesy | 300 | 0 | 150 (150) | 0 | 0 | 103,80 / 142,74 | 97,10 / 105,39 | obalił |
| 3: awaryjny (opóźnienie 150 ms), równomierny, 4 procesy | 279 | 0 | 140 (140) | 0 | 0 | 100,12 / 109,12 | 96,61 / 97,36 | nie obalił |

### Tabela 6. Przykładowe odpowiedzi modelu (pierwsze 500 zapytań, bez zajmowania miejsc w kolejce)

Wśród tych zapytań: blokada 1, kolejka 4, przepuść 495.

| Zdarzenie | Decyzja | p | Progi dla typu: blokada / kolejka | Trzy powody |
|---|---|---|---|---|
| E01000384 | blokada | 0,2500 | 0,1543 / 0,0073 | „kwota 6 025,98 zł”; „płatność BLIK-iem”; „kwota 24,0 razy wyższa niż zwykle na tym koncie” |
| E01000292 | kolejka | 0,0109 | 0,1543 / 0,0073 | „kwota 2 650,12 zł”; „kwota 217,6 razy wyższa niż zwykle na tym koncie”; „nowe urządzenie dla tego konta” |
| E01000361 | przepusc | 0,0177 | 0,7229 / 0,1042 | „zdarzenie między 9:00 a 9:59”; „konto bez powiązań w grafie z ostatnich 30 dni”; „rodzaj zdarzenia: operacja punktowa Club” |
| E01000617 | przepusc | 0,0000 | 0,7229 / 0,1042 | „kwota 74,00 zł”; „kwota 1,7 razy wyższa niż zwykle na tym koncie”; „konto założone 1 853 dni temu” |

### Tabela 7. Przygotowanie testu

| Krok | Wynik |
|---|---|
| Stan cech w Redis (rozruch z glazurex.duckdb) | do 2026-04-01 00:00:00: 1 247 123 wierszy historii kont, 951 prób płatności, 28 756 weryfikacji poleceń; 42,2 s |
| Migawka grafu na tę chwilę | 42 830 kont i 45 716 urządzeń i kart |
| Zapytania | 12 469 zdarzeń z 2026-04-01 – 2026-04-07, w kolejności czasu, w kółko; 7 z nich ma R05 albo R14 |
| Zapytania do sprawdzianu L4 | 14: zdarzenia z R05 albo R14 na przemian z tyloma bez nich, w kółko |

## Decyzje podjęte bez właściciela

- **Tryb awaryjny.** Reguły R05 i R14 przychodzą od bramki w polu `reguly_trafione`: czarnej listy R14 nie ma
  w danych, więc API ich samo nie liczy. Decyzja awaryjna to blokada, gdy któraś trafiła, a inaczej kolejka. Zdarzenie
  zawsze trafia do przeglądu („oznacz do kolejki”), także zablokowane. Tryb awaryjny włącza się również przy błędzie
  oceny (np. brak Redis) i zanim API wczyta model.
- **Limit liczony od wejścia do endpointu**: 95 ms na ocenę i 5 ms na odpowiedź. Parsowanie zapytania i sieć się w nim
  nie mieszczą, dlatego p99 mierzę u klienta.
- **Kolejka na żywo** przyjmuje zdarzenia w kolejności przyjścia, do 95 dziennie (licznik dnia w Redis), bo w chwili
  zdarzenia nie da się ułożyć rankingu całego dnia. W Q1 2026 warunek kosztu przepuszczał średnio 15,6 zdarzenia
  dziennie, więc limit i tak nie działał (docs/c2_decyzja.md).
- **Powody z TreeSHAP na surowym wyniku LightGBM.** Kalibracja izotoniczna w typie jest niemalejąca, więc kierunek
  wkładu się zgadza. Cechy puste (np. karty przy punktach) idą na koniec. Gdy wkładów jest mniej niż trzy, dochodzą
  cechy z listy zapasowej.
- **Zmiany po przebiegu 1:** pula 2 wątków zamiast 8 (więcej wątków przy GIL tylko wydłuża każdą ocenę) i przerywanie
  ocen, na które endpoint już nie czeka. Liczbę wątków i przerywanie ustawiają `GLAZUREX_SCORE_WATKI`
  i `GLAZUREX_SCORE_POMIJAJ_SPOZNIONE`, a przebieg 1 da się odtworzyć ustawieniami z `PRZEBIEGI`.
- **API startuje w jednym procesie (`pypyr start_api`).** Przebieg 3 pokazuje, że przy równomiernym ruchu 50 zapytań
  na sekundę więcej procesów nic nie daje. Rozgrzewanie modelu przy starcie wyłącza `GLAZUREX_SCORE_ROZGRZEJ=0`,
  a `GLAZUREX_SCORE_OPOZNIENIE_MS` służy tylko do sprawdzianu L4.
- **Kontrakt `base.py` dostał opcjonalną metodę `wplyw_cech`**, a `v4_kalibracja_typow` ją ma. Artefakty v4 się nie
  zmieniły (SHA-256 jak w `artefakty.json`).
- **`current.yaml` wskazuje `v4_kalibracja_typow`** zgodnie z poleceniem. W MLflow (eksperyment `fraud`) przestawiłem
  znacznik `aktywna_w_current_yaml` na „tak” dla przebiegu v4 i na „nie” dla przebiegów `v3_lgbm_graf`.
- **Test na jednym laptopie:** locust, API i Redis w Dockerze na tym samym komputerze (10 rdzeni). Czasy na serwerze
  produkcyjnym i z siecią między bramką a API będą inne.

## SQL i kod

```
poetry run pypyr start_strumien
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie przygotuj   # tabela 7
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie uruchom --przebieg p3_rownomierny_1proces
#   (każdy przebieg z PRZEBIEGI osobno; bez --przebieg: wszystkie p3_*)
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie podsumuj    # tabele 1-5 z czasów
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie przyklady   # tabela 6
poetry run pytest api/tests/test_ocena.py
```

Wyniki: `api/api/contexts_boundaries/ryzyko_bc/wyniki_obciazenia.json` (wszystkie liczby raportu). Czasy każdego
zapytania i statystyki locusta są w `dev/obciazenie/dane/` (lokalnie, poza gitem; odtwarza je `uruchom`). Kod:
`api/api/main.py` (endpoint), `ryzyko_bc/ocena.py`, `ryzyko_bc/powody.py`, `ryzyko_bc/decyzja.py` (`decyduj_jedno`),
`ai/fraud_model/base.py` i `versions/v4_kalibracja_typow/model.py` (`wplyw_cech`), `ryzyko_bc/obciazenie.py`,
`dev/obciazenie/locustfile.py`.

Zapytania testu: zdarzenia i ich pola z zapytań strumienia (`ryzyko_bc/strumien/wiadomosci.py`: `ZAPYTANIE_ZDARZEN`,
`ZAPYTANIE_POL_GRAFU`, opisane w docs/c2_strumien.md) oraz konto e-sklepu i reguły bramki:

```sql
SELECT r.id_zdarzenia, r.id_konta, coalesce(r.reguly_trafione, '') AS reguly_trafione
FROM ryzyko_zdarzenia r
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
```

Parametry decyzji (K, L, koszt przeglądu) liczy `ryzyko_bc/parametry.py` przy starcie API, tymi samymi zapytaniami co
w docs/c2_decyzja.md.

## Pytania

1. IT: czy bramka może wysyłać każde zdarzenie od razu, pojedynczo? Jeśli zdarzenia przychodzą paczkami (np. zaległe
   po awarii), to ile w paczce i czy limit 100 ms dotyczy każdego z nich?
2. Robert Malinowski: w trybie awaryjnym każde zdarzenie trafia do kolejki. Przy dłuższej awarii modelu to cały ruch
   e-sklepu wobec pojemności 100 przeglądów dziennie. Czy po jakimś czasie tryb awaryjny ma przepuszczać zdarzenia
   bez R05 i R14 zamiast kierować je do kolejki?
3. IT: czy bramka zawsze przysyła `reguly_trafione`? Bez nich tryb awaryjny nie zablokuje niczego.
4. Czy 100 ms liczymy w API, czy od wysłania zdarzenia przez bramkę (z siecią)? Dziś mierzę oba: w serwerze
   i u klienta.
