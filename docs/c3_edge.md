# C3: Model wad na stacji przy linii: v3_al w ONNX, fp32 czy int8 (Wady płytek v4)

Data raportu: 2026-12-10 · Wersja: Wady płytek v4, ONNX (`api/api/ai/wady_model/versions/v4_onnx`): `v3_al` (ziarno 0)
w ONNX, wariant fp32 (wybrany) i int8 (odrzucony) · Zbiory: walidacja (330 zdjęć; na niej wybór wariantu), test_B
(600 zdjęć; każdy wariant oceniony raz), 500 losowych zdjęć z taśmy (pula; pomiar czasu) · Stan danych: eksport
z 2026-09-30

## Wnioski

`v3_al` w ONNX fp32 jest wierną kopią modelu: na walidacji i na test_B daje dla każdego zdjęcia tę samą klasę co
PyTorch (E1, E6 nie obaliły). Na procesorze z 4 wątkami potrzebuje 10,4 ms na zdjęcie (mediana), razem
z normalizacją kartą szarości, a 21,0 ms w 99% przypadków. To duży zapas wobec budżetu 300 ms (E4 nie obalił);
PyTorch potrzebuje 88,3 i 156,0 ms. Statyczna kwantyzacja int8 zmniejsza plik z 16,57 MB do 5,19 MB i skraca medianę
do 7,8 ms, ale psuje model. Na walidacji accuracy spada z 88,8% do 52,7%, a int8 nazywa dobrą płytką 6 pęknięć
i odprysków, które fp32 uznaje za wadę. Do kontrolera trafia wtedy 38,9% dobrych płytek zamiast 4,4% (E2 obalił), i to
w obu oświetleniach (E3 obalił). Test_B potwierdza to samo: int8 traci 29,83 pp accuracy, gubi 5 wad krytycznych i
wysyła do kontrolera 47,7% dobrych płytek (E5 nie obalił). Według reguły z polecenia na linię idzie więc fp32, zapisany
jako `versions/v4_onnx`. Int8 nie jest zresztą potrzebny, bo fp32 mieści się w budżecie z dużym zapasem. Sam `v3_al`
czeka jednak na zatwierdzenie nowej klasy i progu do kontrolera (docs/c3_nowa_wada.md, docs/c3_prog.md), więc
`current.yaml` zostaje `null`.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_edge.py`. Wyniki są w `wyniki_c3_edge.json`, a te same tabele
w `tabele_c3_edge.md` (ścieżki względem `api/api/ai/wady_model/evals/`). Przewidywania na walidacji leżą
w `c3_edge_walidacja.csv`. Ocenę na test_B zrobił `porownanie.py` (`wyniki_porownanie.json`,
`predykcje/v4_onnx_test_B.csv`, `predykcje/v4_onnx_int8_test_B.csv`). Opis eksportu, kwantyzacji i kalibracji jest
w `versions/v4_onnx/artefakty.json`.

**Co zrobiłem.**
- **Eksport fp32** (`versions/v4_onnx/eksport.py`): sieć `v3_al` z ziarnem 0 wyeksportowałem do ONNX eksporterem
  PyTorch (opset 20). Wejście ma 1 × 3 × 320 × 320, wyjście to logity 7 klas.
  - Normalizacja kartą szarości z zapasem i normalizacja ImageNet, czyli to samo co w treningu v2 i v3, zostają
    w kodzie przed modelem (`v4_onnx/model.py`, `przygotuj`). Ten kod jest w numpy, bez PyTorch, więc stacja potrzebuje
    tylko numpy, Pillow i ONNX Runtime.
  - Test sprawdza, że to przygotowanie daje te same liczby co kod z treningu.
- **Int8**: statyczna kwantyzacja w ONNX Runtime 1.32, ustalona przed oceną, bez strojenia:
  - format QDQ, wagi i aktywacje QInt8, wagi per kanał, metoda MinMax; to ustawienia, które dokumentacja ONNX Runtime
    zaleca dla procesorów ARM (pomiar był na Apple M4);
  - kalibracja na 200 zdjęciach części uczącej treningu: 100 spod zimnego światła (`L1_zimne`) i 100 spod ciepłego
    (`L23_cieple`), losowanie z ziarnem 2026. Klasy w kalibracji: 110 `ok`, 24 odpryski, 21 odchyłek odcienia,
    17 wypaczeń, 15 plam, 13 pęknięć;
  - powtórny eksport dał pliki o tych samych sumach SHA-256.
- **Wybór wariantu na walidacji** regułą z polecenia, potem jedna ocena obu wariantów na test_B.
- **Pomiar czasu** na 500 losowych zdjęciach z taśmy, zapis w MLflow (eksperyment `wady`, przebieg `v4_onnx`).

**Jak liczę.**
- **Klasa zdjęcia** to klasa o najwyższym p, jak w `evals/porownanie.md`. Accuracy liczę na sześciu klasach
  z instrukcji. Recall krytycznych to odsetek pęknięć i odprysków nazwanych dowolną wadą. „Dobre do kontrolera” to
  odsetek płytek `ok` nazwanych wadą.
- **Zgubiona wada krytyczna**: pęknięcie albo odprysk, które fp32 nazywa wadą, a int8 nazywa `ok`.
- **Reguła z polecenia**: int8 idzie na linię tylko wtedy, gdy na walidacji traci najwyżej 1 pp accuracy wobec fp32
  i nie gubi żadnej wady krytycznej.
- **Czas na zdjęcie**: jedno zdjęcie naraz, 4 wątki, po 20 przebiegach rozgrzewki. Liczę przygotowanie (karta
  szarości, ImageNet), sieć i softmax. Dekodowania pliku JPEG nie liczę, bo stacja dostaje obraz z kamery. Podaję
  medianę, p99 (99% zdjęć jest szybszych) i maksimum z 500 zdjęć.
  - Mierzyłem na komputerze zespołu (Apple M4, arm64), a nie na komputerze stacji.
  - Zdjęcia do pomiaru: 171 z linii 1, 173 z linii 2, 156 z linii 3.
- **Rozmiar**: bajty pliku modelu (MB = 1 000 000 bajtów).

**Zastrzeżenie.** Wyniki `v3_al` na walidacji i test_B znałem przed zapisaniem sprawdzianów. Skoro E1 nie obalił,
wynik fp32 na test_B był znany z góry. Wyników int8 nie znałem.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w opisie `c3_edge.py`, zanim pierwszy raz uruchomiłem modele ONNX na
zdjęciach.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| E1 | Eksport jest wierny: ONNX fp32 daje na walidacji tę samą klasę co `v3_al` w PyTorch | klasa i p 7 klas, 330 zdjęć, wobec zapisanych przewidywań `v3_al` | inna klasa choć raz albo różnica p > 0,0001 | inne klasy: 0 z 330; największa różnica p: 0,000013 | nie obalił |
| E2 | Int8 jest na walidacji tak dobry jak fp32 (reguła z polecenia) | accuracy int8 wobec fp32; pęknięcia i odpryski nazwane wadą przez fp32, a `ok` przez int8 | spadek > 1 pp albo ≥ 1 zgubiona wada krytyczna | spadek 36,06 pp; zgubione 6; klasa zmieniona przy 140 zdjęciach | obalił: na linii zostaje fp32 |
| E3 | Int8 działa tak samo w obu oświetleniach | spadek accuracy int8 wobec fp32 na walidacji w każdym świetle | spadek > 2 pp w którymkolwiek świetle | zimne (linia 1): 35,47 pp; ciepłe (linie 2-3): 36,71 pp | obalił |
| E4 | Wybrany wariant (fp32) mieści się w budżecie 300 ms na zdjęcie | 500 zdjęć z taśmy, jedno naraz, 4 wątki, przygotowanie + sieć + softmax | mediana albo p99 > 300 ms | mediana 10,4 ms; p99 21,0 ms | nie obalił |
| E5 | Test_B potwierdza wniosek z walidacji | reguła z polecenia na test_B (600 zdjęć) | inny werdykt niż na walidacji | spadek 29,83 pp; zgubione 5; int8 nie spełnia reguły, tak jak na walidacji | nie obalił |
| E6 | Eksport jest wierny także na test_B | klasa każdego z 600 zdjęć wobec zapisanych przewidywań `v3_al` | inna klasa choć raz | inne klasy: 0 z 600; największa różnica p: 0,00002 | nie obalił |

E3 obalił, ale nie z winy oświetlenia: int8 traci prawie tyle samo w obu światłach. Kalibracja z obu oświetleń
nie wystarczyła, żeby int8 zachował jakość w którymkolwiek z nich.

### Tabela 2. Rozmiar pliku i czas na zdjęcie (CPU Apple M4, 4 wątki, jedno zdjęcie naraz, 500 zdjęć z taśmy)

| Model | Plik | Razem: mediana | Razem: p99 | Razem: maks. | Sieć: mediana | Sieć: p99 | Przygotowanie: mediana | W budżecie 300 ms |
|---|---|---|---|---|---|---|---|---|
| `v3_al` w PyTorch (linia bazowa) | 16,27 MB | 88,3 ms | 156,0 ms | 189,7 ms | 87,2 ms | 154,8 ms | 1,1 ms | tak |
| ONNX fp32 (`v4_onnx`, wybrany) | 16,57 MB | 10,4 ms | 21,0 ms | 30,2 ms | 8,8 ms | 19,5 ms | 1,5 ms | tak |
| ONNX int8 (odrzucony) | 5,19 MB | 7,8 ms | 13,9 ms | 18,9 ms | 6,2 ms | 11,7 ms | 1,5 ms | tak |

Wszystkie trzy modele mieszczą się w budżecie na tym komputerze. Int8 jest szybszy od fp32 (mediana 7,8 wobec
10,4 ms), ale przy budżecie 300 ms stacja tego zysku nie potrzebuje.

### Tabela 3. Jakość na walidacji i test_B

| Model | Zbiór | Accuracy | Macro-F1 | Recall krytycznych | Dobre do kontrolera | Accuracy: zimne (linia 1) | Accuracy: ciepłe (linie 2-3) |
|---|---|---|---|---|---|---|---|
| `v3_al` w PyTorch | walidacja | 293 z 330 (88,8%) | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 88,4% | 89,2% |
| ONNX fp32 | walidacja | 293 z 330 (88,8%) | 0,860 | 61 z 61 (100,0%) | 8 z 180 (4,4%) | 88,4% | 89,2% |
| ONNX int8 | walidacja | 174 z 330 (52,7%) | 0,388 | 55 z 61 (90,2%) | 70 z 180 (38,9%) | 52,9% | 52,5% |
| `v3_al` w PyTorch | test_B | 457 z 600 (76,2%) | 0,672 | 107 ze 120 (89,2%) | 20 z 300 (6,7%) | – | 76,2% |
| ONNX fp32 | test_B | 457 z 600 (76,2%) | 0,672 | 107 ze 120 (89,2%) | 20 z 300 (6,7%) | – | 76,2% |
| ONNX int8 | test_B | 278 z 600 (46,3%) | 0,353 | 113 ze 120 (94,2%) | 143 z 300 (47,7%) | – | 46,3% |

Test_B ma tylko linie 2 i 3, więc nie ma zdjęć spod zimnego światła. Wyższy recall krytycznych int8 na test_B
(113 wobec 107) nie oznacza lepszego modelu. Int8 nazywa wadą prawie połowę dobrych płytek (143 z 300), więc łapie
też część pęknięć i odprysków, które fp32 przepuszcza (tabela 4: 11 odzyskanych), a gubi 5 innych.

### Tabela 4. Int8 wobec fp32 (reguła z polecenia)

| Zbiór | Spadek accuracy | Zgubione wady krytyczne | Odzyskane wady krytyczne | Zdjęcia ze zmienioną klasą | Największa różnica P(ok) | Int8 spełnia regułę |
|---|---|---|---|---|---|---|
| walidacja | 36,06 pp | 6 (IMG-000356, IMG-000377, IMG-004496, IMG-005322, IMG-005900, IMG-008189) | 0 | 140 z 330 | 0,9993 | nie |
| test_B | 29,83 pp | 5 (IMG-000822, IMG-000930, IMG-001124, IMG-002052, IMG-007686) | 11 | 288 z 600 | 0,9998 | nie |

Dlaczego int8 aż tak traci, nie sprawdzałem; to hipoteza do osobnej wersji. EfficientNet-B0 ma aktywacje SiLU
i bloki squeeze-and-excitation z sigmoidą, a te źle znoszą wspólną skalę int8 dla całego tensora aktywacji.
Do sprawdzenia byłyby: inna kalibracja (Entropy, percentyl), pozostawienie wrażliwych warstw w fp32 albo kwantyzacja
już przy uczeniu.

## SQL i kod

Wszystko uruchamiam z katalogu głównego repozytorium, w tej kolejności:

```bash
poetry add onnx onnxruntime onnxscript                                          # biblioteki (pyproject.toml)
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v4_onnx.eksport  # artefakty fp32 i int8
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_edge --etap walidacja    # E1-E4, decyzja, tabele 1-4
# decyzja wpisana w versions/v4_onnx/model.py: WYBRANY = "fp32"
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v4_onnx --wersja v4_onnx_int8
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v4_onnx --wersja v4_onnx_int8
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_edge --etap test_B       # E5, E6, test_B w tabelach
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v4_onnx   # serwer: pypyr start_mlflow
poetry run pytest api/tests/test_wady_v4_onnx.py
```

Kwantyzacja (`v4_onnx/eksport.py`):

```python
quant_pre_process("model_fp32.onnx", "model_fp32_pre.onnx")
quantize_static("model_fp32_pre.onnx", "model_int8.onnx", Kalibracja(wejscia),       # 200 przygotowanych zdjęć
                quant_format=QuantFormat.QDQ, per_channel=True, reduce_range=False,
                activation_type=QuantType.QInt8, weight_type=QuantType.QInt8,
                calibrate_method=CalibrationMethod.MinMax)
```

Zdjęcia kalibracji (`eksport.wybierz_kalibracje`): część ucząca treningu (`dane.wczytaj_podzial`, bez walidacji),
w każdej wartości `warunki` posortowanej po `id_zdjecia` losowanie 100 bez zwracania (`np.random.default_rng(2026)`).

Zdjęcia do pomiaru czasu (tabela 2; `c3_edge.zdjecia_czasu`): 500 losowych spośród tych (ziarno 2026):

```sql
SELECT id_zdjecia, sciezka, linia FROM metadane_zdjec
WHERE zbior = 'pula' AND strumien = 'tasma' ORDER BY id_zdjecia;
```

Pomiar (tabela 2; `c3_edge.zmierz`): ONNX Runtime z `intra_op_num_threads = 4`, `inter_op_num_threads = 1`, pełna
optymalizacja grafu; PyTorch z `torch.set_num_threads(4)`.

```python
for obraz in obrazy[:20]:                       # rozgrzewka
    siec(przygotowanie(obraz))
for obraz in obrazy:                            # 500 zdjęć, jedno naraz
    t0 = perf_counter(); x = przygotowanie(obraz); t1 = perf_counter(); siec(x); t2 = perf_counter()
# mediana, np.quantile(…, 0.99) i maksimum z (t1 − t0), (t2 − t1), (t2 − t0)
```

Jakość (tabele 3-4; `c3_edge.jakosc`, `c3_edge.porownaj_warianty`): miary z `porownanie.miary_glowne` (klasa
o najwyższym p).

```python
zgubione = krytyczne & (fp32 != "ok") & (int8 == "ok")
spadek_pp = 100 * (accuracy_fp32 - accuracy_int8)
int8_na_linie = spadek_pp <= 1 and not zgubione.any()
```

Wierność eksportu (E1, E6; `c3_edge.wiernosc`): klasy ONNX fp32 wobec `predykcje/v3_al_walidacja.csv`
i `predykcje/v3_al_test_B.csv`, p zaokrąglone do 6 miejsc jak w tych plikach.

## Decyzje podjęte bez właściciela

- **Ustawienia int8 dobrałem pod ARM**, bo na takim procesorze mierzymy: aktywacje QInt8 i `reduce_range=False`.
  Nie wiemy, jaki procesor ma stacja. Na procesorze x86 dokumentacja ONNX Runtime zaleca aktywacje QUInt8, a na
  starszych dodatkowo `reduce_range=True`. Zmiana ustawień oznaczałaby nową wersję ocenioną od nowa.
- **Kalibracja pochodzi z części uczącej treningu.** Walidację zostawiłem na decyzję, a zbiory testowe na ocenę.
- **Jedna konfiguracja int8, bez szukania lepszej na walidacji.** Gdybym szukał, reguła „najwyżej 1 pp na walidacji”
  oceniałaby wariant dobrany na tej samej walidacji, więc jej wynik byłby zawyżony.
- **Oba pliki ONNX zostają w `versions/v4_onnx/artefakty/`.** `WYBRANY = "fp32"` wskazuje, który idzie na linię.
  Int8 zostaje, żeby dało się odtworzyć jego wiersz w `evals/porownanie.md`; `porownanie.py` ocenia go pod kluczem
  `v4_onnx_int8`.
- **Nie zmieniałem `current.yaml`, który zostaje `null`.** `v4_onnx` to `v3_al` w innym formacie, a `v3_al` jeszcze
  nie awansował.
- **Do czasu dodałem przygotowanie zdjęcia, ale nie dekodowanie JPEG** (opis w „Jak liczę”).

## Pytania

1. Jaki procesor i ile rdzeni ma komputer stacji na sortowni? Czasy w tabeli 2 pochodzą z komputera zespołu. Przed
   wdrożeniem trzeba je powtórzyć na stacji tym samym kodem (`c3_edge.czasy`).
2. Czy budżet 300 ms obejmuje też odczyt obrazu z kamery i zapis decyzji, czy tylko model? Jeśli wszystko, trzeba
   zmierzyć cały łańcuch na stacji.
3. Czy mniejszy plik (5,19 MB zamiast 16,57 MB) ma dla stacji znaczenie, np. przy aktualizacji przez sieć albo przy
   małej pamięci? Jeśli nie, nie warto dalej pracować nad int8. Jeśli tak, następna wersja mogłaby spróbować innej
   kalibracji albo kwantyzacji przy uczeniu.
