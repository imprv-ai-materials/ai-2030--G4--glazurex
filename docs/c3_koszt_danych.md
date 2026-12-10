# C3: Ile kosztowało dogranie danych do modelu wad i co dało: v1, v2, v3 (active learning) i v3 (losowe)

Data raportu: 2026-12-10 · Wersje: Wady płytek v1 (`v1_transfer`), v2 (`v2_augmentacja`), v3 active learning
(`v3_aktywne_uczenie`), v3 losowe 300 (`v3_kontrola_losowa`), każda z ziarnem 0 i 1; dla odniesienia v3_al (`v3_al`)
· Zbiory: test_A, test_B, test_nowa (każdy model oceniony raz na każdym zbiorze) · Oceny Haliny Mazur z Label Studio
(19 rund) · Stan danych: eksport z 2026-09-30

## Wnioski

Dogranie danych kosztowało 1 900 ocen Haliny Mazur w 19 rundach po 100 zdjęć (1 675 różnych zdjęć): 1 200 ocen
w 12 rundach poszło na porównanie active learningu z losowaniem (dwa sposoby wyboru, każdy w dwóch przebiegach uczenia;
jeden przebieg w produkcji to 300 ocen w 3 rundach), a 700 ocen w 7 rundach na sprawdzenie zgłoszenia z linii 3.
Wybieranie zdjęć, przy których model się waha (active learning), nie dało Halinie więcej wad do oceny niż losowanie
(wadą było 4,8% wobec 4,5% ocen; W1 obalił) ani lepszego modelu (macro-F1 na test_A 0,819 wobec 0,814, na test_B 0,652
wobec 0,653; C2 i A1 obaliły). Za to 300 ocen, wybranych którymkolwiek sposobem, razem z dłuższym uczeniem poprawiło
v2 (macro-F1 na test_A z 0,734 do 0,814-0,819, na test_B z 0,615 do 0,652-0,653; C1, B1 i B2 nie obaliły), choć tego
zysku nie da się oddzielić od samego dłuższego uczenia. Runda celowana na linii 3 z pojemnika „do decyzji” dała 14,2%
ocen z wadą wobec 4,5% przy losowaniu z całej puli i 7-9% w pojemniku na innych liniach albo w lipcu (W2 nie obalił),
a w 5 rundach znalazła 34 przykłady nowej wady, nakłucia szkliwa po zmianie dostawcy szkliwa, której żaden dotychczasowy
model nie zatrzymuje (0-5% nakłuć z test_nowa nazwanych wadą; C3), a model z nową klasą zatrzymuje 98,3%. Oceny Haliny
warto więc kierować na rundy celowane przy zgłoszeniach z produkcji (linia, okres, pojemnik „do decyzji”), a nie na
wybór po niepewności modelu, a model z nakłuciem czeka na zatwierdzenie nowej klasy i na rozwiązanie problemu
dodatkowych odesłań dobrych płytek do kontrolera (docs/c3_nowa_wada.md).

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_podsumowanie.py` (wyniki: `wyniki_c3_podsumowanie.json`, tabele
w tej samej postaci co niżej: `tabele_c3_podsumowanie.md`). Skrypt czyta przewidywania zapisane przy jedynej ocenie
każdego modelu na każdym zbiorze (`porownanie.py`, `predykcje/<model>_<zbiór>.csv`) i oceny Haliny odczytane z Label
Studio (`al_anotacje` w `jakosc_operacje.duckdb`). Sprawdziany A1, B1, B2 pochodzą z docs/c3_aktywne_uczenie.md.

**Jak liczę.**
- **Średnio z dwóch ziaren**: każdy przepis jest uczony dwa razy (ziarno 0 i 1), a jeden trening to jedno losowanie.
  Podaję średnią i oba przebiegi.
- **Miary na zbiorach testowych:**
  - test_A i test_B: macro-F1 sześciu klas z instrukcji, wady nazwane wadą, pęknięcia i odpryski nazwane wadą,
    dobre płytki odesłane do kontrolera;
  - test_nowa (30 nakłuć szkliwa i 30 dobrych płytek z linii 3): macro-F1 nic nie mówi, więc liczę nakłucia nazwane
    dowolną wadą i dobre płytki do kontrolera.
- **Wada w ocenie Haliny**: odpowiedź z pięciu klas wad albo „inna wada”. W mianowniku są wszystkie jej odpowiedzi
  w zestawie, także „nie wiem”. Przedział 95% liczę metodą Wilsona. Halina się myli, a pula nie ma etykiet, więc to
  odsetek wad według niej, nie prawdziwy.
- **Koszt** to liczba ocen (zadań ocenionych w Label Studio) i rund po 100 zdjęć.

**Jak użyłem zbiorów testowych.**
- Na test_A dopiero teraz oceniłem: v1 i v2 z ziarnem 1 oraz oba ziarna v3 (AL i losowe).
- Na test_nowa dopiero teraz oceniłem: v1, v2 i v3 losowe.
- Każda z tych par była oceniona pierwszy raz, w jednym uruchomieniu na zbiór. Wcześniejsze wyniki w pliku wyników są
  bez zmian (porównanie pliku sprzed i po ocenie).
- Niczego nie stroiłem. Pula z lipca-września nie ma partii wspólnych z test_A.
- Modele v3 widziały w douczaniu kilka zdjęć z partii test_nowa, wszystkie z oceną z instrukcji, a nie nakłuciem
  (tabela 6), bo pętla active learningu wykluczała tylko partie test_B.

### Tabela 1. Sprawdziany

C1-C3, Z1, W1 i W2 zapisałem w opisie `c3_podsumowanie.py` przed oceną nowych par model × zbiór. Znałem wtedy wyniki
na test_B, wynik v3 AL na test_nowa i liczby odpowiedzi Haliny w każdym przebiegu, więc W1 i W2 sprawdzają znane już
liczności. Werdykty liczy kod (`sprawdziany` w `wyniki_c3_podsumowanie.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| C1 | Douczanie na puli z lipca-września nie psuje wyniku na okresie treningu | macro-F1 na test_A, średnio z ziaren: v3 AL i v3 losowe wobec v2 | spadek > 0,02 | wzrost o 0,085 (AL) i 0,081 (losowe) | nie obalił |
| C2 | Na test_A active learning daje wyższe macro-F1 niż losowanie | średnia z ziaren różnicy AL − losowe, rozrzut ziaren, bootstrap par | średnia ≤ rozrzut albo > 5% losowań ≤ 0 w którejkolwiek parze | +0,005 przy rozrzucie 0,042; ziarno 0: −0,024 (89,1% losowań ≤ 0), ziarno 1: +0,033 (5,4%) | obalił |
| A1 | To samo na test_B (docs/c3_aktywne_uczenie.md) | jak C2 | jak C2 | −0,001 przy rozrzucie 0,025 | obalił |
| B1, B2 | Douczanie (AL, losowe) poprawia v2 na test_B (docs/c3_aktywne_uczenie.md) | jak C2 wobec v2 | jak C2 | +0,037 i +0,037 | nie obalił |
| C3 | Żaden model bez nowej klasy nie zatrzymuje większości nakłuć | nakłucia z test_nowa nazwane wadą, średnio z ziaren | ≥ 50% w którejkolwiek wersji | v1 1,7%, v2 5,0%, v3 AL 0,0%, v3 losowe 5,0% | nie obalił |
| Z1 | Wynik na test_A nie zależy od ziarna | różnica macro-F1 ziaren | > 0,05 | v1 0,007; v2 0,045; v3 AL 0,016; v3 losowe 0,042 | nie obalił (wszystkie cztery) |
| W1 | Active learning wybiera do oceny więcej wad niż losowanie | odsetek wad w 600 ocenach AL wobec 600 losowych, jednostronny test Fishera | p ≥ 0,05 | 4,8% wobec 4,5%; p = 0,4456 | obalił |
| W2 | Runda celowana daje więcej wad niż losowanie z puli | 500 ocen celowanych wobec 600 losowych, jednostronny test Fishera | p ≥ 0,05 | 14,2% wobec 4,5%; p < 0,0001 | nie obalił |
| – | Zysk v3 wobec v2 to zasługa ocen, a nie dłuższego uczenia | brak: potrzebny przebieg z 9 epokami bez nowych ocen | – | – | niesprawdzony |

W1 liczy oceny, nie różne zdjęcia: przebiegi z ziarnem 0 i 1 wybrały częściowo te same zdjęcia (550 różnych w AL i
576 w losowaniu na 600 ocen, tabela 4), a ta sama fotografia ma u Haliny zawsze tę samą odpowiedź.

### Tabela 2. Porównanie wersji średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)

| Wersja | test_A: macro-F1 | test_A: wady nazwane wadą | test_A: dobre do kontrolera | test_B: macro-F1 | test_B: wady nazwane wadą | test_B: pęknięcia i odpryski nazwane wadą | test_B: dobre do kontrolera | test_nowa: nakłucia nazwane wadą | test_nowa: dobre do kontrolera |
|---|---|---|---|---|---|---|---|---|---|
| v1 | 0,769 (0,772; 0,765) | 73,8% (76,0%; 71,5%) | 7,3% (7,5%; 7,1%) | 0,511 (0,501; 0,521) | 37,7% (36,3%; 39,0%) | 66,7% (64,2%; 69,2%) | 0,7% (0,7%; 0,7%) | 1,7% (3,3%; 0,0%) | 0,0% (0,0%; 0,0%) |
| v2 | 0,734 (0,711; 0,756) | 66,8% (63,0%; 70,5%) | 3,8% (1,2%; 6,2%) | 0,615 (0,619; 0,612) | 53,3% (53,0%; 53,7%) | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 5,0% (6,7%; 3,3%) | 3,3% (0,0%; 6,7%) |
| v3 AL (300 ocen po entropii) | 0,819 (0,811; 0,827) | 75,5% (74,5%; 76,5%) | 3,1% (3,8%; 2,5%) | 0,652 (0,657; 0,646) | 56,2% (56,7%; 55,7%) | 90,4% (91,7%; 89,2%) | 0,3% (0,7%; 0,0%) | 0,0% (0,0%; 0,0%) | 0,0% (0,0%; 0,0%) |
| v3 losowe (300 losowych ocen) | 0,814 (0,835; 0,793) | 78,0% (81,5%; 74,5%) | 5,6% (7,1%; 4,2%) | 0,653 (0,665; 0,640) | 58,0% (59,0%; 57,0%) | 84,2% (85,8%; 82,5%) | 7,0% (6,3%; 7,7%) | 5,0% (6,7%; 3,3%) | 3,3% (3,3%; 3,3%) |
| dla odniesienia: v3_al (v3 AL + klasa nakłucia) | nie oceniono | nie oceniono | nie oceniono | 0,660 (0,672; 0,648) | 56,8% (60,0%; 53,7%) | 84,6% (89,2%; 80,0%) | 3,8% (6,7%; 1,0%) | 98,3% (100,0%; 96,7%) | 5,0% (10,0%; 0,0%) |

test_A to zdjęcia z okresu treningu (170 z 200 wad z linii 1, `api/api/ai/wady_model/evals/porownanie.md`). Ma 188 z 440 zdjęć z partii wspólnych z treningiem
(docs/c3_zbiory.md, Z8), co dotyczy wszystkich wersji tak samo. test_B to linie 2 i 3 we wrześniu 2026. Te zbiory
mierzą coś innego, więc wersje porównuję tylko w obrębie kolumny. v2 ma na test_A niższe macro-F1 niż v1, bo prawie
nie rozpoznaje odchyłki odcienia i wypaczenia (docs/c3_v2_augmentacja.md).

### Tabela 3. test_A: pęknięcia i odpryski nazwane wadą

| Wersja | Średnio (ziarno 0; ziarno 1) |
|---|---|
| v1 | 90,0% (91,2%; 88,8%) |
| v2 | 96,2% (93,8%; 98,8%) |
| v3 AL | 97,5% (97,5%; 97,5%) |
| v3 losowe | 96,9% (97,5%; 96,2%) |

### Tabela 4. Odsetek wad wśród zdjęć wybranych do oceny Haliny (oceny odczytane z Label Studio)

| Zestaw | Rundy | Oceny | Różne zdjęcia | Wady z instrukcji | Inna wada | Nie wiem | Wady razem (95%) | Wg przebiegu (wady / oceny) |
|---|---|---|---|---|---|---|---|---|
| active learning (entropia) | 6 | 600 | 550 | 26 | 3 | 17 | 29: 4,8% (3,4%–6,9%) | 17 / 300; 12 / 300 |
| losowo z puli | 6 | 600 | 576 | 23 | 4 | 14 | 27: 4,5% (3,1%–6,5%) | 14 / 300; 13 / 300 |
| runda celowana: linia 3 z pojemnika od 2026-08-01 | 5 | 500 | 500 | 37 | 34 | 7 | 71: 14,2% (11,4%–17,5%) | 71 / 500 |
| kontrola K1: linia 3 z pojemnika, lipiec | 1 | 100 | 100 | 9 | 0 | 4 | 9: 9,0% (4,8%–16,2%) | 9 / 100 |
| kontrola K2: linie 1 i 2 z pojemnika od 2026-08-01 | 1 | 100 | 100 | 7 | 0 | 5 | 7: 7,0% (3,4%–13,7%) | 7 / 100 |

Active learning i losowanie wybierają z całej puli (taśma i pojemnik „do decyzji”), a rundy celowane i kontrolne tylko
z pojemnika. Przewagę rundy celowanej nad kontrolami K1 i K2 daje „inna wada” (34 nakłucia); w wadach z instrukcji
runda celowana ma 37 na 500 ocen, czyli mniej więcej tyle co kontrole (9 i 7 na 100). Tego porównania nie zapisałem
wcześniej jako sprawdzianu, więc jest niesprawdzone.

### Tabela 5. Koszt dogrania danych

| Co | Liczba |
|---|---|
| oceny Haliny w Label Studio (wszystkie rundy) | 1 900 |
| rundy po 100 zdjęć | 19 |
| różne ocenione zdjęcia | 1 675 |
| jeden przebieg active learningu: oceny; rundy | 300; 3 |

Podział 19 rund: 6 rund active learningu i 6 rund losowania (tabela 4; po 3 rundy w każdym z dwóch przebiegów), 5 rund
celowanych i 2 kontrolne. Czasu pracy Haliny nie liczę: `jakosc_bc/zalozenia.yaml` nie ma minut na ocenę jednego
zdjęcia, a w symulacji odpowiedzi trafiały do Label Studio od razu.

### Tabela 6. Zdjęcia z partii test_nowa w douczaniu modeli v3

| Model | Zdjęcia puli w douczaniu | Z partii test_nowa |
|---|---|---|
| v3 AL, ziarno 0 | 287 | 7 |
| v3 AL, ziarno 1 | 293 | 2 |
| v3 losowe, ziarno 0 | 291 | 17 |
| v3 losowe, ziarno 1 | 291 | 17 |

Wszystkie te zdjęcia miały ocenę z instrukcji, a nie nakłucie, więc ograniczenie dotyczy tylko dobrych płytek
z test_nowa (kolumna „dobre do kontrolera”).

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium:

```bash
# 1. jedyna ocena brakujących par na test_A i test_nowa (CPU; T1 i T2 na test_nowa: nie dotyczy)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_A --wersja v1_transfer_ziarno_1 \
    --wersja v2_augmentacja_ziarno_1 --wersja v3_aktywne_uczenie --wersja v3_aktywne_uczenie_ziarno_1 \
    --wersja v3_kontrola_losowa --wersja v3_kontrola_losowa_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_nowa --wersja v1_transfer \
    --wersja v1_transfer_ziarno_1 --wersja v2_augmentacja --wersja v2_augmentacja_ziarno_1 \
    --wersja v3_kontrola_losowa --wersja v3_kontrola_losowa_ziarno_1
# 2. podsumowanie: tabele 1-6 (bez zdjęć testowych)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_podsumowanie
# 3. MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v1_transfer --wersja v2_augmentacja \
    --wersja v3_aktywne_uczenie --wersja v3_kontrola_losowa --wersja v3_al
```

### Kod: tabele 2 i 3

`c3_podsumowanie.py`, funkcje `miary` i `tabela_modeli`, z przewidywań `predykcje/<model>_<zbiór>.csv`:

```python
macro_f1 = f1_score(y, p, labels=KLASY, average="macro")             # sześć klas z instrukcji, test_A i test_B
wady_nazwane_wada = (p[y != "ok"] != "ok").mean()                    # na test_nowa: nakłucia nazwane wadą
krytyczne_nazwane_wada = (p[isin(y, ["pekniecie", "odprysk"])] != "ok").mean()
ok_do_kontrolera = (p[y == "ok"] != "ok").mean()
średnio = (ziarno 0 + ziarno 1) / 2
```

C2: `_bootstrap_macro_f1` (te same 1000 losowań zdjęć test_A dla obu modeli pary, `porownanie.losowania`, ziarno
2026). C1, C3, Z1 z tych samych miar.

### Zapytanie: tabele 4 i 5

`c3_podsumowanie.py`, funkcje `oceny_haliny`, `zestawy`, `koszt` (baza `jakosc_operacje.duckdb`):

```sql
SELECT przebieg, runda, id_zdjecia, werdykt, anotator FROM al_anotacje
-- zestawy: entropia_ziarno_0/1 (AL), losowo_ziarno_0/1, celowane_l3_od_2026-08-01, kontrola_l3_lipiec,
--          kontrola_l12_od_2026-08-01; wada = werdykt w pięciu klasach wad albo 'inna_wada'
-- rundy = liczba różnych (przebieg, runda); oceny = liczba wierszy; różne zdjęcia = count(DISTINCT id_zdjecia)
```

W1 i W2: `scipy.stats.fisher_exact([[wady, oceny − wady] zestawu, [wady, oceny − wady] losowania],
alternative="greater")`; przedział Wilsona: `_wilson`.

### Zapytanie: tabela 6

`c3_podsumowanie.py`, `partie_test_nowa_w_douczaniu`: lista `zdjecia_puli` z `artefakty.json` każdego modelu v3
i partie zdjęć:

```sql
SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_nowa';
SELECT id_zdjecia, id_partii FROM metadane_zdjec WHERE zbior = 'pula';
```

## Decyzje podjęte bez użytkownika

- **Brakujące pary model × zbiór oceniłem raz**: na test_A v1 i v2 z ziarnem 1 i oba ziarna obu v3, na test_nowa v1,
  v2 i v3 losowe. Bez tego nie byłoby średniej z dwóch ziaren na każdym zbiorze. Każda para była oceniona pierwszy raz.
- **v3_al podaję tylko dla odniesienia** i nie oceniałem go na test_A, bo zadanie wymieniało cztery wersje.
- **Wada w ocenie Haliny to pięć klas wad i „inna wada”.** „Nie wiem” zostaje w mianowniku, bo to też ocena, za którą
  Halina zapłaciła czasem.
- **Koszt liczę w ocenach i rundach.** Minut nie liczę, bo właściciel nie podał czasu jednej oceny
  (`jakosc_bc/zalozenia.yaml` jest pusty).
- **Układ `evals/porownanie.md`**: podsumowanie średnio z dwóch ziaren wstawiłem przed główną tabelą, pod nagłówkiem
  „Wady płytek: …”, a nad główną tabelą dodałem nagłówek „Wszystkie oceny”, żeby nowe wiersze dalej trafiały na jej
  koniec. Starych wierszy nie zmieniałem. Nowe oceny (7 par) dostały własne wiersze.
- **MLflow**: cztery wersje z nowymi ocenami (i v3_al, bo zmienił się wspólny plik wyników) mają nowe przebiegi. Starych
  przebiegów nie usuwałem, bo opisują stan sprzed tych ocen.

## Pytania

- Do Grzegorza Lisa: ile minut zajmuje Halinie ocena jednego zdjęcia w Label Studio? Bez tego koszt zostaje w liczbie
  ocen, a nie w godzinach.
- Do Grzegorza Lisa: czy przyjąć zasadę, że oceny Haliny idą najpierw na rundy celowane przy zgłoszeniach z produkcji
  (pojemnik „do decyzji”, linia, okres), a na douczanie modelu tylko to, co zostanie?
- Do prowadzącego: czy sprawdzić przebieg z 9 dodatkowymi epokami bez nowych ocen? Tylko to rozstrzygnie, ile
  z poprawy v3 wobec v2 dały oceny Haliny.
