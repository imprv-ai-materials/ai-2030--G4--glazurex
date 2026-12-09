# C3: Wady płytek v1: EfficientNet-B0 douczony na zdjęciach płytek

Data raportu: 2026-12-09 · Wersja: Wady płytek v1 (`api/api/ai/wady_model/versions/v1_transfer`), ocena na walidacji;
zbiorów testowych nie użyto · Stan danych: eksport z 2026-09-30

## Wnioski

Wady płytek v1 (EfficientNet-B0 z wagami ImageNet: 5 epok samej głowicy, potem 15 epok całej sieci, bez augmentacji)
trafia na walidacji, czyli na 330 zdjęciach odłożonych z treningu, w 84,8% zdjęć i ma macro-F1 0,807 wobec 0,118 dla
„zawsze `ok`” (W1 nie obalił), a drugi przebieg z innym ziarnem daje 0,767, więc wynik mieści się w progu stabilności
(W4 nie obalił). Model w dużej części nauczył się jednak światła zamiast wady: pod zimnym światłem linii 1 uznał za
wadę 105 z 127 zdjęć wad, a pod ciepłym światłem linii 2 i 3 tylko 8 z 23, i alarmuje przy 15,6% płytek `ok` pod
zimnym światłem wobec 0,7% pod ciepłym (W2b i W2c obaliły); od samej reguły „linia 1 = wada” jest lepszy o 7 punktów
procentowych (86,4% wobec 79,4%, W2a nie obalił), a samo przemalowanie barwy światła zmienia decyzję wada/ok dla 11,0%
wad z linii 1 i 14,1% płytek `ok` z linii 2 i 3 (W5 obalił). Dla pytania Glazurexu o wady krytyczne: model uznał za `ok`
7 z 61 zdjęć pęknięć i odprysków z walidacji, w tym 4 z 10 pod ciepłym światłem, a najsłabiej rozpoznaje odchyłkę
odcienia i wypaczenie (czułość 0,500 i 0,533; prawie wszystkie pomyłki to `ok`). Na części uczącej trafność dochodzi
do 0,998, a na walidacji zatrzymuje się w okolicy 0,85, więc model zapamiętuje zdjęcia uczące; zdjęcia z partii
obecnych w części uczącej wypadły gorzej, a nie lepiej (77,1% wobec 89,9%, W3 obalił), czego przyczyny nie ustaliłem.
v1 zostaje linią bazową i nie awansuje (`current.yaml` zostaje `null`); zanim jakakolwiek wersja trafi na test_A
i test_B, następna powinna odciąć skrót „światło = wada”, bo test_B ma wyłącznie zdjęcia spod ciepłego światła
(docs/c3_zbiory.md, tabela 7a).

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_v1_transfer.py`: wyniki w `evals/wyniki_c3_v1_transfer.json`,
przewidywania dla każdego zdjęcia walidacji w `evals/predykcje_v1_transfer_walidacja.csv`, tabele w tej samej postaci
co niżej w `evals/tabele_c3_v1_transfer.md` (ścieżki względem `api/api/ai/wady_model/`). Przebieg uczenia zapisał
`versions/v1_transfer/trening.py` w `versions/v1_transfer/artefakty.json`. Wszystko liczę na walidacji. Zdjęć
`test_A`, `test_B` i `test_nowa` nie otwierałem (CLAUDE.md, zasada 1). Przewidywania liczę na CPU, więc ten sam model
daje przy każdym uruchomieniu te same liczby (uczenie szło na MPS, które tego nie gwarantuje).

Jak czytać miary: **czułość** klasy to część zdjęć tej klasy, które model rozpoznał; **precyzja** to część zdjęć, które
model nazwał tą klasą i które naprawdę nią są; **F1** łączy obie; **macro-F1** to średnia F1 z sześciu klas, w której
każda klasa waży tyle samo, więc rzadkie wady liczą się tak samo jak `ok`. „Wada” w tabelach 8-10 to dowolna z pięciu
wad, czyli pytanie „czy płytka jest dobra”, bez rodzaju wady.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi zapisałem w opisie `c3_v1_transfer.py` w trakcie uczenia, zanim zobaczyłem jakikolwiek
wynik walidacji. Werdykty liczy kod (klucz `sprawdziany` w `wyniki_c3_v1_transfer.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| W1 | Model rozpoznaje klasy lepiej niż „zawsze najczęstsza klasa” (`ok`) | macro-F1 na walidacji (tabela 5) | macro-F1 modelu ≤ macro-F1 linii bazowej + 0,10 | 0,807 wobec 0,118 | nie obalił |
| W2a | Model odróżnia wadę od `ok` lepiej niż sama linia | trafność wada/ok wobec reguły z części uczącej: linia 1 → wada, linie 2 i 3 → `ok` (tabela 8) | trafność modelu ≤ trafność reguły + 5 pp | 86,4% wobec 79,4% (+7,0 pp) | nie obalił |
| W2b | Model wykrywa wady tak samo pod ciepłym światłem (linie 2, 3) jak pod zimnym (linia 1) | odsetek zdjęć wad uznanych za wadę w każdym świetle (tabela 8) | pod ciepłym o ponad 20 pp mniej | 82,7% (105 z 127) pod zimnym, 34,8% (8 z 23) pod ciepłym: 47,9 pp mniej | obalił |
| W2c | Model nie alarmuje częściej przy płytkach `ok` pod zimnym światłem | odsetek zdjęć `ok` uznanych za wadę w każdym świetle (tabela 8) | pod zimnym o ponad 10 pp więcej | 15,6% (7 z 45) pod zimnym, 0,7% (1 z 135) pod ciepłym: 14,8 pp więcej | obalił |
| W3 | Wynik nie zależy od tego, czy partia zdjęcia ma zdjęcie w części uczącej | trafność (6 klas) w obu grupach (tabela 9a) | różnica ponad 10 pp | 77,1% z partiami z części uczącej wobec 89,9% bez nich: 12,9 pp mniej | obalił |
| W4 | Wynik nie zależy od ziarna uczenia | ten sam podział i ustawienia, ziarno 1 zamiast 0 (tabela 5) | macro-F1 różni się o ponad 0,05 | 0,767 wobec 0,807 (różnica 0,040); ta sama klasa dla 87,6% zdjęć | nie obalił |
| W5 | Decyzja wada/ok nie zależy od barwy i jasności światła | zdjęcia z linii 1 mnożę w kanałach R, G, B przez 0,7843; 0,7121; 0,6179 (kolor karty szarości pod ciepłym światłem podzielony przez kolor pod zimnym, docs/c3_zbiory.md, tabela 11), zdjęcia z linii 2 i 3 przez odwrotność (tabela 10) | ponad 10% wad z linii 1 zmienia decyzję na `ok` albo ponad 10% płytek `ok` z linii 2 i 3 na wadę | 14 z 127 wad (11,0%) i 19 z 135 płytek `ok` (14,1%) | obalił |

W5 przerabia barwę płytki i karty, ale nie tła (taśmy), więc mierzy tylko część możliwego skrótu: model widzi też kolor
taśmy, który różni linie (docs/c3_zbiory.md, rysunek 1). W2b opiera się na 23 zdjęciach wad spod ciepłego światła, bo
tyle ich jest w walidacji (tabela 3); różnica 47,9 pp jest jednak ponad dwa razy większa niż próg, a model z ziarnem 1
pokazuje to samo (tabela 8b).

### Tabela 2. Ustawienia uczenia

Wybór lr, optymalizatora i rozmiaru partii to moje decyzje (sekcja „Decyzje”). Liczby w tej tabeli kod przepisuje
z `versions/v1_transfer/artefakty.json`.

| Ustawienie | Wartość |
|---|---|
| Sieć i wagi startowe | efficientnet_b0.ra_in1k, timm/efficientnet_b0.ra_in1k (ImageNet-1k, Hugging Face Hub) |
| Klasy (wyjście) | ok, pekniecie, odprysk, plama_szkliwa, odchylka_odcienia, wypaczenie |
| Wejście | 320 × 320 px, normalizacja ImageNet (średnia 0,485; 0,456; 0,406, odchylenie 0,229; 0,224; 0,225), augmentacja: brak |
| Podział | api/api/ai/wady_model/evals/podzial_walidacji.json: ucząca 1 870, walidacja 330 |
| Faza: sama głowica | 5 epok, lr 0,001, reszta sieci zamrożona, tryb eval |
| Faza: cała sieć | 15 epok, lr 0,0001, harmonogram lr: brak (stały) |
| Optymalizacja | AdamW, zanik wag 0,01, partia 32, strata: entropia krzyżowa, bez wag klas, ziarno 0 |
| Zapisany model | po ostatniej epoce |
| Urządzenie i czas uczenia | mps, 14,8 min |
| Biblioteki | torch 2.15.0, timm 1.0.32, numpy 2.5.5, scikit-learn 1.9.1, safetensors 0.8.0 |

### Tabela 3. Podział treningu na część uczącą i walidację

Podział warstwowy po klasie i linii (ziarno 2026) zapisałem jako listę zdjęć w `evals/podzial_walidacji.json`.
Kolejne wersje ocenią się na tym samym pliku, więc ich wyniki na walidacji będą porównywalne. W każdej z linii 2 i 3
walidacja ma tylko 2-3 zdjęcia każdej wady, bo tak mało jest ich w całym treningu (docs/c3_zbiory.md, tabela 4a).

| Klasa | ucząca: linia 1 | ucząca: linia 2 | ucząca: linia 3 | walidacja: linia 1 | walidacja: linia 2 | walidacja: linia 3 |
|---|---|---|---|---|---|---|
| ok | 255 | 377 | 388 | 45 | 66 | 69 |
| pekniecie | 144 | 11 | 14 | 26 | 2 | 3 |
| odprysk | 145 | 14 | 11 | 25 | 3 | 2 |
| plama_szkliwa | 145 | 14 | 12 | 25 | 2 | 2 |
| odchylka_odcienia | 144 | 12 | 14 | 26 | 2 | 2 |
| wypaczenie | 145 | 15 | 10 | 25 | 3 | 2 |

### Tabela 4. Przebieg uczenia (ziarno 0) i rysunek 1

Strata i trafność części uczącej to średnie z partii w trakcie epoki, a walidacji: wynik po epoce. W epoce 6 strata
części uczącej skacze (z 0,904 do 1,925), bo odmrożona sieć zaczyna liczyć BatchNorm ze zdjęć płytek zamiast ze
statystyk ImageNet; w epoce 7 wraca poniżej poziomu z fazy głowicy. Od epoki 11 trafność ucząca przekracza 0,98, a strata
walidacji przestaje spadać (najniższa 0,560 w epoce 16, na końcu 0,584): sieć zapamiętuje część uczącą. Zapisany jest
model po epoce 20, bez wyboru najlepszej epoki na walidacji.

| Epoka | Faza | lr | Strata: ucząca | Strata: walidacja | Trafność: ucząca | Trafność: walidacja | Macro-F1: walidacja |
|---|---|---|---|---|---|---|---|
| 1 | głowica | 0,001 | 2,293 | 1,414 | 0,407 | 0,515 | 0,251 |
| 2 | głowica | 0,001 | 1,250 | 1,156 | 0,575 | 0,600 | 0,364 |
| 3 | głowica | 0,001 | 1,059 | 1,057 | 0,635 | 0,633 | 0,427 |
| 4 | głowica | 0,001 | 0,968 | 0,989 | 0,671 | 0,642 | 0,455 |
| 5 | głowica | 0,001 | 0,904 | 0,941 | 0,689 | 0,694 | 0,575 |
| 6 | cała sieć | 0,0001 | 1,925 | 1,111 | 0,530 | 0,676 | 0,545 |
| 7 | cała sieć | 0,0001 | 0,586 | 0,810 | 0,796 | 0,758 | 0,657 |
| 8 | cała sieć | 0,0001 | 0,312 | 0,721 | 0,899 | 0,779 | 0,718 |
| 9 | cała sieć | 0,0001 | 0,161 | 0,678 | 0,959 | 0,788 | 0,715 |
| 10 | cała sieć | 0,0001 | 0,107 | 0,617 | 0,977 | 0,806 | 0,755 |
| 11 | cała sieć | 0,0001 | 0,070 | 0,585 | 0,986 | 0,815 | 0,764 |
| 12 | cała sieć | 0,0001 | 0,049 | 0,592 | 0,991 | 0,836 | 0,792 |
| 13 | cała sieć | 0,0001 | 0,042 | 0,633 | 0,992 | 0,827 | 0,776 |
| 14 | cała sieć | 0,0001 | 0,035 | 0,669 | 0,993 | 0,827 | 0,781 |
| 15 | cała sieć | 0,0001 | 0,026 | 0,587 | 0,994 | 0,848 | 0,817 |
| 16 | cała sieć | 0,0001 | 0,021 | 0,560 | 0,996 | 0,864 | 0,829 |
| 17 | cała sieć | 0,0001 | 0,017 | 0,611 | 0,997 | 0,839 | 0,793 |
| 18 | cała sieć | 0,0001 | 0,020 | 0,569 | 0,996 | 0,855 | 0,829 |
| 19 | cała sieć | 0,0001 | 0,018 | 0,618 | 0,996 | 0,845 | 0,809 |
| 20 | cała sieć | 0,0001 | 0,011 | 0,584 | 0,998 | 0,848 | 0,807 |

![Krzywe uczenia Wad płytek v1: strata, trafność i macro-F1 w 20 epokach](img/c3_v1_krzywe.svg)

Rysunek 1: `docs/img/c3_v1_krzywe.svg`. Linia przerywana to granica między fazą samej głowicy a fazą całej sieci.

### Tabela 5. Miary na walidacji

| Model | Zdjęcia | Trafność | Macro-F1 | Trafność zrównoważona |
|---|---|---|---|---|
| Wady płytek v1, ziarno 0 (wersja) | 330 | 0,848 | 0,807 | 0,760 |
| to samo, ziarno 1 (sprawdzian W4) | 330 | 0,827 | 0,767 | 0,716 |
| linia bazowa: zawsze `ok` | 330 | 0,545 | 0,118 | 0,167 |

### Tabela 6. Klasy na walidacji (ziarno 0)

Pęknięcie, odprysk i plama mają precyzję 1,000: gdy model je wskazuje, ma rację; część z nich przepuszcza jednak jako
`ok`. Odchyłkę odcienia i wypaczenie model rozpoznaje w mniej więcej połowie przypadków.

| Klasa | Zdjęcia | Precyzja | Czułość | F1 |
|---|---|---|---|---|
| ok | 180 | 0,823 | 0,956 | 0,884 |
| pekniecie | 31 | 1,000 | 0,774 | 0,873 |
| odprysk | 30 | 1,000 | 0,933 | 0,966 |
| plama_szkliwa | 29 | 1,000 | 0,862 | 0,926 |
| odchylka_odcienia | 30 | 0,789 | 0,500 | 0,612 |
| wypaczenie | 30 | 0,640 | 0,533 | 0,582 |

### Tabela 7. Macierz pomyłek na walidacji (ziarno 0)

Wiersz to prawdziwa klasa, kolumna to klasa wskazana przez model. Prawie wszystkie pomyłki na wadach to `ok` (kolumna
„→ ok”); model prawie nie myli wad między sobą.

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 172 | 0 | 0 | 0 | 2 | 6 |
| pekniecie | 5 | 24 | 0 | 0 | 0 | 2 |
| odprysk | 2 | 0 | 28 | 0 | 0 | 0 |
| plama_szkliwa | 3 | 0 | 0 | 25 | 1 | 0 |
| odchylka_odcienia | 14 | 0 | 0 | 0 | 15 | 1 |
| wypaczenie | 13 | 0 | 0 | 0 | 1 | 16 |

### Tabela 8a. Wada czy `ok` według światła (sprawdzian W2, ziarno 0)

„Wady krytyczne uznane za ok” to zdjęcia pęknięć i odprysków, które model nazwał `ok`, czyli płytki, które przy decyzji
z samego modelu poszłyby dalej.

| Światło | Zdjęcia | Trafność (6 klas) | Trafność wada/ok | Wady uznane za wadę | Ok uznane za wadę | Wady krytyczne uznane za ok |
|---|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | 158 | 89,9% | 89,9% | 8 z 23 (34,8%) | 1 z 135 (0,7%) | 4 z 10 |
| zimne (linia 1) | 172 | 80,2% | 83,1% | 105 z 127 (82,7%) | 7 z 45 (15,6%) | 3 z 51 |
| razem | 330 | 84,8% | 86,4% | 113 z 150 (75,3%) | 8 z 180 (4,4%) | 7 z 61 |

### Tabela 8b. Wada czy `ok` według światła, ziarno 1 (opis, bez progu)

| Światło | Zdjęcia | Trafność (6 klas) | Trafność wada/ok | Wady uznane za wadę | Ok uznane za wadę | Wady krytyczne uznane za ok |
|---|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | 158 | 90,5% | 91,1% | 9 z 23 (39,1%) | 0 z 135 (0,0%) | 3 z 10 |
| zimne (linia 1) | 172 | 75,6% | 77,3% | 95 z 127 (74,8%) | 7 z 45 (15,6%) | 4 z 51 |
| razem | 330 | 82,7% | 83,9% | 104 z 150 (69,3%) | 7 z 180 (3,9%) | 7 z 61 |

### Tabela 9a. Trafność według partii (sprawdzian W3)

Partia to linia × doba × zmiana. Obawa była taka, że zdjęcia z partii, które model widział w części uczącej, wypadną
lepiej. Wyszło odwrotnie. Część różnicy to skład grup: w grupie z partiami z części uczącej jest 80 zdjęć wad na 131,
w drugiej 70 na 199, a wady są trudniejsze niż `ok`.

| Partia zdjęcia ma zdjęcie w części uczącej | Zdjęcia | W tym wady | W tym linia 1 | Trafne (6 klas) | Trafność |
|---|---|---|---|---|---|
| nie | 199 | 70 | 85 | 179 | 89,9% |
| tak | 131 | 80 | 87 | 101 | 77,1% |

### Tabela 9b. Trafność według partii w warstwach światło × wada/`ok` (wyjaśnienie W3, bez progu)

Także w obrębie wad trafność jest niższa przy partiach z części uczącej (pod zimnym światłem 73,5% wobec 84,7%).
Przyczyny nie sprawdzałem: wniosek o niej byłby niesprawdzony.

| Światło | Klasa | Partia w części uczącej | Zdjęcia | Trafne (6 klas) | Trafność |
|---|---|---|---|---|---|
| ciepłe (linie 2, 3) | ok | nie | 103 | 102 | 99,0% |
| ciepłe (linie 2, 3) | ok | tak | 32 | 32 | 100,0% |
| ciepłe (linie 2, 3) | wada | nie | 11 | 6 | 54,5% |
| ciepłe (linie 2, 3) | wada | tak | 12 | 2 | 16,7% |
| zimne (linia 1) | ok | nie | 26 | 21 | 80,8% |
| zimne (linia 1) | ok | tak | 19 | 17 | 89,5% |
| zimne (linia 1) | wada | nie | 59 | 50 | 84,7% |
| zimne (linia 1) | wada | tak | 68 | 50 | 73,5% |

### Tabela 10. Zdjęcia z przerobionym światłem (sprawdzian W5, ziarno 0)

Przy wadach z linii 1 liczba zdjęć uznanych za wadę się nie zmienia (105 przed i po), ale 14 wad zmienia decyzję na
`ok`, a tyle samo innych przechodzi z `ok` na wadę: zmiana światła przestawia decyzje w obie strony. Przy płytkach `ok`
z linii 2 i 3 zmiana idzie w jedną stronę: po przemalowaniu na zimne światło model alarmuje przy 19 z nich zamiast przy 1.

| Zdjęcia walidacji | Zdjęcia | Uznane za wadę: przed | Uznane za wadę: po | Zmiana decyzji |
|---|---|---|---|---|
| wady z linii 1, przerobione na ciepłe światło | 127 | 105 | 105 | wada → ok: 14 (11,0%) |
| ok z linii 2 i 3, przerobione na zimne światło | 135 | 1 | 19 | ok → wada: 19 (14,1%) |

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

```bash
# 1. podział treningu (plik jest już w repozytorium; --nadpisz tworzy go od nowa)
PYTHONPATH=api poetry run python -m api.ai.wady_model.dane
# 2. uczenie wersji (ok. 15 min na MPS) i drugi przebieg do sprawdzianu W4
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_transfer.trening
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_transfer.trening --ziarno 1
# 3. ocena na walidacji, sprawdziany, tabele i rysunek 1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_v1_transfer
# 4. zapis w MLflow (eksperyment wady; serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v1_transfer
```

Zdjęcia i etykiety czyta `api/api/ai/wady_model/dane.py` jednym zapytaniem do bazy (tylko do odczytu) i adapterem
`api/api/adapters/pliki/zdjecia.py`:

```sql
SELECT id_zdjecia, sciezka, etykieta, linia, warunki, id_partii, rodzina_kolekcji, format
FROM metadane_zdjec
WHERE zbior = 'trening'
ORDER BY id_zdjecia
```

- **Tabela 3**: `podzial_walidacji` w `dane.py`: `sklearn.model_selection.train_test_split(test_size=0.15,
  stratify=etykieta|linia, random_state=2026)` na `id_zdjecia` posortowanych rosnąco; `zapisz_podzial` zapisuje listę
  zdjęć walidacji i liczności warstw do `evals/podzial_walidacji.json`.
- **Tabele 2 i 4, rysunek 1**: `ucz` w `versions/v1_transfer/trening.py` (zbiór `ZdjeciaPlytek`: wejście 320 × 320,
  normalizacja ImageNet, bez augmentacji; faza głowicy, potem faza całej sieci) zapisuje ustawienia i przebieg epok do
  `artefakty.json`, a wagi do `artefakty/model.safetensors` (poza gitem, kopia w MLflow, suma SHA-256 w `artefakty.json`).
  Rysunek rysuje `rysuj_krzywe` w `c3_v1_transfer.py`.
- **Tabele 5-7**: `Model.wczytaj` (sprawdza SHA-256), `prawdopodobienstwa` na zdjęciach walidacji, klasa o najwyższym
  p; `miary` liczy trafność, macro-F1, trafność zrównoważoną, precyzję, czułość i F1 (scikit-learn) oraz macierz pomyłek.
- **Tabela 8**: `wada_ok` (oba ziarna) i `sprawdzian_w2` (reguła linii: `regula_linii` na części uczącej).
- **Tabela 9**: `sprawdzian_w3` (partia zdjęcia walidacji porównana z partiami części uczącej).
- **Tabela 10**: `sprawdzian_w5` (mnożniki z `wyniki_c3_zbiory.json`, klucz `k4`, funkcja `przemaluj`).

## Decyzje podjęte bez właściciela

- **Kontrakt `base.py`**: wejście to zdjęcie RGB (tablica uint8 z adaptera zdjęć), wyjście to prawdopodobieństwa sześciu
  klas w stałej kolejności; `ocen` dodaje klasę i p wady krytycznej. Próg odrzutu nie należy do modelu, tylko do
  kontekstu `jakosc_bc`, bo zależy od kosztów, których nikt jeszcze nie podał (`zalozenia.yaml` jest pusty).
- **Ustawienia uczenia**, których polecenie nie określało: AdamW, lr 0,001 dla głowicy i 0,0001 („mały”) dla całej
  sieci, stały lr, partia 32, zanik wag 0,01 (wartość domyślna PyTorch), bez wag klas. W fazie głowicy reszta sieci jest
  w trybie eval, żeby BatchNorm nie zmieniał statystyk z ImageNet. Nie stroiłem ich na walidacji: to jeden przebieg.
- **Model po ostatniej epoce**, a nie najlepszy na walidacji, żeby walidacja nie wybierała długości uczenia.
- **Podział zapisany jako plik**, a nie tylko ziarno, bo inna wersja scikit-learn mogłaby z tym samym ziarnem wylosować
  inne zdjęcia. Podział jest warstwowy po klasie i linii, jak w poleceniu, a nie po partiach, choć w docs/c3_zbiory.md
  proponowałem podział według partii. Skutek sprawdza W3.
- **Bez zbiorów testowych** i bez awansu: v1 ma obalone W2b, W2c i W5, więc wynik na test_B (same zdjęcia spod ciepłego
  światła) byłby przewidywalnie słaby, a test można otworzyć do oceny tylko raz.
- **Zależności**: `poetry add timm` dopisało do `pyproject.toml` i `poetry.lock` timm 1.0.32 razem z torchvision,
  safetensors i huggingface-hub (były zainstalowane w `.venv`, ale nie było ich w `poetry.lock`). Wagi ImageNet pochodzą
  z Hugging Face Hub (`timm/efficientnet_b0.ra_in1k`), z lokalnego cache.
- **MLflow**: nowy eksperyment `wady` (przebieg `v1_transfer`); konwencję dopisałem do CLAUDE.md (zasada 4).
- **Drugi model (ziarno 1)** leży tylko lokalnie w `versions/v1_transfer/artefakty/ziarno_1/` jako dowód do W4. Nie jest
  wersją i nie trafił do MLflow.

## Pytania

- Czy ocenić v1 na test_A i test_B już teraz, jako linię bazową w `evals/porownanie.md`, czy dopiero następną wersję,
  która odetnie skrót światła?
- Czy następna wersja może wyrównywać barwę zdjęcia kartą szarości (instrukcja wad każe porównywać odcień właśnie z nią),
  losować zdjęcia do partii równo z obu świateł i używać augmentacji barwy? v1 miała jej nie mieć z polecenia.
- Do Grzegorza Lisa: ile kosztuje płytka z wadą krytyczną, która dojdzie do klienta, a ile fałszywy odrzut albo odłożenie
  do pojemnika „do decyzji”? Bez tych liczb nie ustawimy progu p wady krytycznej w `jakosc_bc`.
