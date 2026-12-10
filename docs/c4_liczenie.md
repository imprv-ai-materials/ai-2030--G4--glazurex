# C4: Ile palet przejechało? Naiwne liczniki z detektora v2c na klipach walidacyjnych

Data raportu: 2026-12-10 · Wersja: detektor Liczenie palet v2c (`v2c_grupowy`) z trzema licznikami bez śledzenia
obiektów · Stan danych: eksport z 2026-09-30

## Wnioski

Detektor v2c dobrze znajduje palety i kartony na pojedynczej klatce, ale żaden z trzech prostych sposobów zamiany ramek
na liczbę przejazdów nie odpowiada na pytanie, ile palet przejechało przez bramę. Na 40 klipach walidacyjnych z ręcznym
liczeniem suma ramek ze wszystkich klatek zawyża liczbę palet średnio o 694 (mediana: 51,5 ramki na jedną paletę),
maksimum na jednej klatce zaniża ją o 10,95 palety (70,3% błędu względnego), a średnia na klatkę o 13,24 (93,7%). Przy
paletach maksimum i średnia mylą się bardziej niż stała bez oglądania nagrania (L1 obalił), a wszystkie trzy liczniki,
dla palet i kartonów, mylą się wielokrotnie bardziej niż dokument WMS, który na tych klipach myli się średnio o 0,25
palety i 0 kartonów (L2 obalił). Nawet suma podzielona przez liczbę klatek, przez które obiekt zwykle jest w kadrze,
myli się o 2,19 palety (L3 obalił), a te werdykty nie zmieniają się przy progach z `zalozenia.yaml` (L4 nie obalił).
Dla Glazurexu znaczy to tyle: do sporów z przewoźnikiem trzeba zbudować licznik, który śledzi każdy obiekt przez kolejne
klatki i liczy go raz, gdy przekroczy próg bramy. Liczba ramek na klatce tego nie zastąpi.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_liczenie.py` (sekcja „SQL i kod”), zapisane
w `wyniki_c4_liczenie.json` i `tabele_c4_liczenie.md` obok. Te same liczby są w MLflow (eksperyment `detektor_dok`,
przebieg `v2c_grupowy`, metryki `licznik_naiwny/…`).

### 1. Na czym liczę

Prawda to liczby palet i kartonów policzone ręcznie z nagrań dla 40 klipów walidacyjnych (KL-001 do KL-040,
`data/wideo/klipy_walidacja_gt.parquet`). Detektor uczono na klatkach z innych nagrań (`KA-`), więc tych klipów nie
widział. Prawdy testowej (`klipy_test_gt.parquet`, 160 klipów) nie otwierałem.

| Wielkość | Wartość |
|---|---|
| klipy z prawdą | 40 |
| klatki razem (wszystkie, bez pomijania) | 39 133 |
| palety razem (prawda) | 557 |
| kartony razem (prawda) | 701 |
| klipy z 0 kartonów (poza błędem względnym kartonów) | 2 |
| przyjęcia PZ / wydania WZ | 22 / 18 |
| oświetlenie | dzień 17, noc 13, pod słońce 5, mokra posadzka 5 |

Detektor `v2c_grupowy` (`versions/v2c_grupowy/artefakty/best.pt`) przejrzał każdą klatkę każdego klipu w dwóch
ustawieniach. Liczba odczytanych klatek zgadza się z `klipy_metadane.klatek` w każdym klipie. Przejście 39 133 klatek
trwało 230,2 s (ustawienie domyślne) i 217,1 s (progi z założeń) na MPS tego komputera, czyli ok. 6 ms na klatkę.

| Ustawienie | NMS IoU | Próg pewności palety | Próg pewności kartonu | Źródło |
|---|---|---|---|---|
| domyślne | 0,50 | 0,25 | 0,25 | ustawienia przewidywania Ultralytics 8.4 i kontraktu `base.Detektor.wykryj` |
| progi z założeń | 0,80 | 0,40 | 0,45 | `doki_bc/zalozenia.yaml`, `progi_detektora.v2c_grupowy`: wyliczone z danych w `c4_progi.py`, niezatwierdzone |

### 2. Trzy naiwne liczniki i linie bazowe

Liczniki dla każdej klasy (paleta, karton) z ramek na wszystkich klatkach klipu:

- **suma**: liczba ramek klasy zsumowana po wszystkich klatkach,
- **maksimum**: największa liczba ramek klasy na jednej klatce,
- **średnia**: średnia liczba ramek klasy na klatkę (klatka bez ramek liczy się jako 0).

Linie bazowe na tych samych klipach: liczba z dokumentu WMS (`palety_wg_dokumentu`, `kartony_wg_dokumentu`), liczba
wpisana przez magazyniera (`palety_wpisane`, `kartony_wpisane`) i stała bez nagrania (dla każdego klipu mediana prawdy
pozostałych 39 klipów). „Suma / k” to sprawdzian L3: suma podzielona przez medianę ilorazu suma / prawda z pozostałych 39
klipów, więc współczynnik nie widzi ocenianego klipu.

Błędy: MAE to średni błąd bezwzględny w sztukach na klip, MAPE to średni błąd względny |licznik − prawda| / prawda (bez
2 klipów z zerem kartonów, bo przy zerowej prawdzie się go nie da policzyć). Średni błąd ze znakiem mówi, czy licznik
zawyża (+), czy zaniża (−).

**Ustawienie domyślne (pewność 0,25, NMS 0,5)**

| Klasa | Licznik | MAE (szt.) | MAPE | Mediana błędu względnego | Średni błąd ze znakiem (szt.) |
|---|---|---|---|---|---|
| paleta | suma ze wszystkich klatek | 694,27 | 5 059,0% | 5 053,3% | 694,27 |
| paleta | maksimum na jednej klatce | 10,95 | 70,3% | 77,8% | −10,95 |
| paleta | średnia na klatkę | 13,24 | 93,7% | 94,6% | −13,24 |
| paleta | suma / k (L3) | 2,19 | 16,9% | 14,5% | −0,18 |
| paleta | dokument WMS | 0,25 | 5,0% | 0,0% | 0,00 |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | 0,0% | 0,03 |
| paleta | stała bez nagrania | 7,38 | 73,8% | 47,8% | −1,43 |
| karton | suma ze wszystkich klatek | 1 128,22 | 7 376,7% | 5 409,5% | 1 128,22 |
| karton | maksimum na jednej klatce | 6,95 | 42,8% | 34,8% | −5,40 |
| karton | średnia na klatkę | 16,26 | 90,9% | 92,3% | −16,26 |
| karton | suma / k (L3) | 5,06 | 44,6% | 12,2% | 3,28 |
| karton | dokument WMS | 0,00 | 0,0% | 0,0% | 0,00 |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | 0,0% | −0,05 |
| karton | stała bez nagrania | 8,28 | 71,8% | 38,8% | −2,52 |

**Progi z założeń (NMS 0,8, paleta 0,40, karton 0,45)**

| Klasa | Licznik | MAE (szt.) | MAPE | Mediana błędu względnego | Średni błąd ze znakiem (szt.) |
|---|---|---|---|---|---|
| paleta | suma ze wszystkich klatek | 687,05 | 4 992,9% | 5 006,2% | 687,05 |
| paleta | maksimum na jednej klatce | 10,85 | 67,4% | 77,4% | −10,85 |
| paleta | średnia na klatkę | 13,25 | 93,8% | 94,5% | −13,25 |
| paleta | suma / k (L3) | 2,41 | 18,1% | 17,5% | −0,18 |
| karton | suma ze wszystkich klatek | 988,55 | 6 019,1% | 5 501,9% | 988,55 |
| karton | maksimum na jednej klatce | 6,30 | 37,1% | 34,8% | −4,40 |
| karton | średnia na klatkę | 16,43 | 92,7% | 93,7% | −16,43 |
| karton | suma / k (L3) | 2,39 | 19,0% | 9,7% | 0,43 |

Linie bazowe nie zależą od ustawień detektora (jak w tabeli wyżej).

Dlaczego tak: obiekt jest w kadrze przez kilkadziesiąt klatek, więc suma liczy go kilkadziesiąt razy. Na jednej
klatce widać naraz najwyżej 2-4 palety (maksimum w klipach: od 2 do 4, tabela 5), bo wózek wiezie jedną albo dwie, więc
maksimum mówi, ile palet mieści się w kadrze, a nie ile przejechało. Średnia na klatkę to suma podzielona przez długość
klipu, więc wynosi 0,28-1,17 palety niezależnie od tego, czy przejechało 4, czy 29 palet.

### 3. Ile klatek przypada na jeden obiekt

Iloraz suma / prawda to liczba ramek na jeden przejeżdżający obiekt. Gdyby był stały, wystarczyłoby podzielić sumę
przez stałą (L3).

| Ustawienie | Klasa | Mediana | 10. i 90. percentyl | min - max | PZ / WZ (mediana) | Wg oświetlenia (mediana) | ρ Spearmana suma ~ prawda |
|---|---|---|---|---|---|---|---|
| domyślne | paleta | 51,5 | 40,0 - 62,6 | 35,5 - 85,8 | 57,2 / 41,8 | dzień 49,8, mokra posadzka 41,8, noc 56,8, pod słońce 55,9 | 0,93 |
| domyślne | karton | 55,1 | 47,5 - 108,4 | 44,6 - 302,0 | 57,2 / 52,3 | dzień 51,9, mokra posadzka 54,2, noc 98,2, pod słońce 50,3 | 0,78 |
| progi z założeń | paleta | 51,1 | 39,2 - 62,5 | 35,8 - 81,8 | 57,4 / 40,8 | dzień 50,4, mokra posadzka 40,6, noc 52,7, pod słońce 55,5 | 0,93 |
| progi z założeń | karton | 56,0 | 48,5 - 75,7 | 44,6 - 137,0 | 56,8 / 51,9 | dzień 52,9, mokra posadzka 55,0, noc 70,7, pod słońce 51,0 | 0,92 |

Suma idzie za prawdą (ρ 0,93 dla palet), więc nagranie niesie informację o liczbie palet, ale jedna paleta daje od
35,5 do 85,8 ramek, zależnie od klipu. Przy przyjęciu (PZ) paleta jest w kadrze dłużej niż przy wydaniu (WZ): mediana
57,2 wobec 41,8 ramki. Nocą przy ustawieniu domyślnym na karton przypada prawie dwa razy więcej ramek niż w dzień
(98,2 wobec 51,9), a w trzech klipach nocnych suma / k liczy o 10-20 kartonów za dużo (KL-031: 44,4 wobec 29; KL-033:
46,4 wobec 36; KL-040: 41,5 wobec 22, tabela 5). Czy to ramki na rzeczach, które kartonami nie są, czy kartony dłużej
stojące w kadrze, nie sprawdzałem (nie oglądałem tych klatek).

### 4. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w nagłówku `c4_liczenie.py` przed pierwszym uruchomieniem. Przedział
95% różnicy MAE pochodzi z bootstrapu po klipach (2 000 losowań, ziarno 2026). Ustawienie domyślne:

| Sprawdzian | Hipoteza | Klasa | Licznik | Różnica MAE (95%) | Próg obalenia | Werdykt |
|---|---|---|---|---|---|---|
| L1 | naiwny licznik mówi coś o liczbie obiektów: myli się mniej niż stała bez nagrania | paleta | suma | 686,90 (od 561,19 do 816,58) | MAE licznika ≥ MAE stałej | obalił |
| L1 | jw. | paleta | maksimum | 3,57 (od 1,65 do 5,48) | jw. | obalił |
| L1 | jw. | paleta | średnia | 5,86 (od 3,90 do 7,74) | jw. | obalił |
| L1 | jw. | karton | suma | 1 119,95 (od 924,37 do 1 318,98) | jw. | obalił |
| L1 | jw. | karton | maksimum | −1,33 (od −2,85 do 0,08) | jw. | nie obalił |
| L1 | jw. | karton | średnia | 7,99 (od 5,26 do 10,57) | jw. | obalił |
| L2 | naiwny licznik wystarczy w sporze z przewoźnikiem: myli się nie bardziej niż dokument WMS | paleta | suma | 694,02 (od 567,93 do 824,61) | MAE licznika > MAE dokumentu | obalił |
| L2 | jw. | paleta | maksimum | 10,70 (od 8,30 do 13,28) | jw. | obalił |
| L2 | jw. | paleta | średnia | 12,99 (od 10,55 do 15,60) | jw. | obalił |
| L2 | jw. | karton | suma | 1 128,22 (od 932,14 do 1 328,23) | jw. | obalił |
| L2 | jw. | karton | maksimum | 6,95 (od 5,02 do 9,13) | jw. | obalił |
| L2 | jw. | karton | średnia | 16,26 (od 13,33 do 19,41) | jw. | obalił |
| L3 | błąd sumy to tylko skala: suma / k myli się nie bardziej niż dokument WMS | paleta | suma / k | 1,94 (od 1,31 do 2,63) | MAE sumy / k > MAE dokumentu | obalił |
| L3 | jw. | karton | suma / k | 5,06 (od 3,21 do 6,95) | jw. | obalił |
| L4 | werdykty L1-L3 nie zależą od ustawień detektora | obie | wszystkie | przy progach z założeń inny jest 0 z 14 werdyktów | którykolwiek werdykt inny | nie obalił |

Przy progach z założeń werdykty L1-L3 są te same (przedziały w `tabele_c4_liczenie.md`). Jedyna różnica w szczegółach:
dla maksimum kartonów przedział różnicy wobec stałej leży wtedy cały poniżej zera (−1,98, od −3,45 do −0,60), a przy
ustawieniu domyślnym sięga 0,08. Maksimum kartonów jest więc trochę lepsze niż zgadywanie, ale wciąż myli się
o 6,30-6,95 kartonu na klip.

### 5. Klipy, w których WMS nie zgadza się z liczeniem ręcznym

To są klipy, o które mógłby być spór. Dokument WMS różni się od prawdy w paletach w 4 klipach, wpis magazyniera
w paletach w 2, a w kartonach w 1 (ustawienie domyślne):

| Klip | Typ | Palety: prawda | dokument | wpisane | maks. | suma / k | Kartony: prawda | dokument | wpisane | maks. | suma / k |
|---|---|---|---|---|---|---|---|---|---|---|---|
| KL-011 | PZ | 4 | 7 | 7 | 3 | 3,2 | 36 | 36 | 36 | 19 | 33,5 |
| KL-013 | WZ | 5 | 3 | 3 | 3 | 4,6 | 11 | 11 | 11 | 13 | 14,6 |
| KL-015 | PZ | 5 | 2 | 5 | 3 | 5,2 | 0 | 0 | 0 | 1 | 0,1 |
| KL-030 | WZ | 9 | 9 | 9 | 2 | 7,6 | 16 | 16 | 14 | 17 | 15,1 |
| KL-036 | WZ | 8 | 10 | 8 | 2 | 6,4 | 0 | 0 | 0 | 0 | 0,0 |

Obserwacja po fakcie, **niesprawdzona**: w czterech klipach, w których dokument myli się w paletach, suma / k jest bliżej
prawdy niż dokument (KL-011: 3,2 wobec 7 przy prawdzie 4; KL-013: 4,6 wobec 3 przy 5; KL-015: 5,2 wobec 2 przy 5;
KL-036: 6,4 wobec 10 przy 8). To tylko 4 klipy wybrane po obejrzeniu wyników, więc nie wyciągam z tego wniosku. Pokazuje
to jednak, że nagranie niesie informację, której dokument nie ma. Licznik ze śledzeniem trzeba ocenić właśnie na takich
klipach.

Pełna tabela 40 klipów (prawda, trzy liczniki, suma / k i dokument dla palet i kartonów) jest w
`api/api/ai/detektor_dok/evals/tabele_c4_liczenie.md`, sekcja „Klipy po kolei”.

## SQL i kod

Wszystko z katalogu głównego repozytorium. Ramki detektora na każdej klatce zapisuje skrypt raz na ustawienie NMS
w `data_work/liczenie/v2c_grupowy/nms_iou_<IoU>/<klip>.parquet` (z opisem klipu w `.json`). Ponowne uruchomienie czyta
je stamtąd i tylko przelicza liczniki, błędy i sprawdziany.

```bash
# tabele 1-5 (wyniki_c4_liczenie.json, tabele_c4_liczenie.md); ok. 8 min przy pierwszym uruchomieniu
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_liczenie
# próba na pierwszym klipie, bez zapisu wyników
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_liczenie --klipy 1
# zapis do MLflow (serwer: poetry run pypyr start_mlflow); metryki licznik_naiwny/…, tagi sprawdzian/L1…L4
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v2c_grupowy
```

Najważniejsze fragmenty `api/api/ai/detektor_dok/evals/c4_liczenie.py`:

- `klipy_walidacji()`: prawda z `klipy_walidacja_gt.parquet` złączona z `klipy_metadane.parquet` po `id_klipu`
  (tabela 1; liczby WMS do tabel 2 i 5), oba pliki czytane przez adapter `api.adapters.pliki.wideo`.
- `ramki_klipu()`: każda klatka klipu z `wideo.klatki_klipu` (640 × 360 px, bez pomijania klatek), partiami po 32 do
  `YOLO.predict` z pewnością ≥ 0,05, NMS z IoU ustawienia i `imgsz = 640`; zapisuje palety i kartony z ramką.
- `liczniki_klipu()`: po progu pewności klasy liczba ramek klasy na każdej klatce (klatki bez ramek = 0), a z niej suma,
  maksimum i średnia (tabela 2).
- `stala_bez_klipu()` i `suma_skalowana()`: linia bazowa i L3 bez ocenianego klipu (leave-one-out).
- `bledy()`, `bootstrap_mae()`, `ocen_ustawienie()`: MAE, MAPE (tylko klipy z prawdą > 0), błąd ze znakiem, iloraz
  suma / prawda (tabela 3) i sprawdziany L1-L3 (tabela 4); L4 w `main()` porównuje werdykty obu ustawień.
- `tabele()`: tabele 5 i pełna tabela klipów.

Rdzeń liczników:

```python
d = ramki[(ramki["klasa"] == kl) & (ramki["pewnosc"] >= progi[kl])]
na_klatce = d.groupby("nr_klatki").size().reindex(range(klatek), fill_value=0)
suma, maksimum, srednia = na_klatce.sum(), na_klatce.max(), na_klatce.mean()
```

Sprawdzenie liczb z tabeli 1 i linii bazowych WMS w DuckDB, wprost na Parquetach:

```sql
SELECT count(*) AS klipy, sum(m.klatek) AS klatki, sum(g.palety_gt) AS palety, sum(g.kartony_gt) AS kartony,
       sum((g.kartony_gt = 0)::INT) AS zero_kartonow,
       avg(abs(m.palety_wg_dokumentu - g.palety_gt)) AS mae_dokumentu_palety,
       avg(abs(m.kartony_wg_dokumentu - g.kartony_gt)) AS mae_dokumentu_kartony,
       avg(abs(m.palety_wpisane - g.palety_gt)) AS mae_wpisane_palety,
       avg(abs(m.kartony_wpisane - g.kartony_gt)) AS mae_wpisane_kartony
FROM 'data/wideo/klipy_walidacja_gt.parquet' g
JOIN 'data/wideo/klipy_metadane.parquet' m USING (id_klipu);
```
