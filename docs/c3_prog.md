# C3: Próg P(ok), poniżej którego płytka idzie do kontrolera (Wady płytek v3_al)

Data raportu: 2026-12-10 · Wersja: Wady płytek v3, nakłucie szkliwa (`api/api/ai/wady_model/versions/v3_al`, ziarno 0;
ziarno 1 jako sprawdzian) z progiem P(ok) · Zbiory: walidacja (330 zdjęć), test_B (600 zdjęć; przewidywania z jedynej
oceny `v3_al`, zdjęć nie otwierałem ponownie), pula: 3 000 losowych zdjęć z taśmy (bez etykiet) · Wymagania: Grzegorz
Lis (`jakosc_bc/zalozenia.yaml`) · Stan danych: eksport z 2026-09-30

## Wnioski

Na walidacji `v3_al` wyszedł próg P(ok) < 0,0518. Łapie on 60 z 61 pęknięć i odprysków, a z 3 000 losowych zdjęć
z taśmy (lipiec-wrzesień 2026) kieruje do kontrolera 3,1% płytek (górna granica 95%: 3,6%), czyli mieści się
w limicie 10% (P2 nie obalił). Przy innych losowaniach zdjęć walidacji próg daje od 2,3% do 3,2% taśmy (95% losowań;
P4 nie obalił).
Na wrześniowym test_B (linie 2 i 3) ten sam próg łapie jednak tylko 102 ze 120 pęknięć i odprysków (85,0%; pęknięcia
50 z 60, odpryski 52 z 60) zamiast wymaganych 97% (P1 i P1b obaliły). Walidacja ma bowiem prawie same wady krytyczne
z linii 1 (51 z 61), a z linii 2 i 3 tylko po 5, i na linii 3 też jedną przepuszcza. Nie pomaga ani wyższy próg, ani
inny przebieg uczenia. Przy pełnych 10% kontrolera `v3_al` łapie na test_B 110 ze 120 (P6 obalił), a 97% na test_B
wymagałoby skierowania do kontrolera 32,2% płytek z taśmy. Ta sama reguła na modelu z ziarnem 1 daje próg 0,9844
i 32,0% taśmy do kontrolera (P3 obalił). Dla Glazurexu znaczy to, że progu nie wdrażamy, bo `v3_al` nie spełnia
naraz wymogu 0,97 i limitu 10% na liniach 2 i 3. Próg wpisałem do `jakosc_bc/zalozenia.yaml` jako niezatwierdzony.
Do jego potwierdzenia potrzebna jest walidacja z bieżącej produkcji, z co najmniej 99 pęknięciami i odpryskami
z każdej linii (tyle trzeba, żeby wykazać 0,97), i model poprawiony na liniach 2 i 3.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_prog.py`. Wyniki są w `wyniki_c3_prog.json`, a te same tabele
w `tabele_c3_prog.md` (ścieżki względem `api/api/ai/wady_model/evals/`). P(ok) na taśmie leży w
`predykcje/v3_al_pula_tasma.csv` i `predykcje/v3_al_ziarno_1_pula_tasma.csv`. P(ok) na walidacji i test_B pochodzi
z `predykcje/v3_al[_ziarno_1]_{walidacja,test_B}.csv`, zapisanych przy jedynej ocenie `v3_al` na test_B
(docs/c3_nowa_wada.md).

**Co zrobiłem.**
- Wymagania Grzegorza Lisa (najwyżej 10% płytek do kontrolera, recall wad krytycznych ≥ 0,97) wpisałem do
  `jakosc_bc/zalozenia.yaml` (sekcja `kontroler`). Skrypt czyta je z tego pliku.
- Na walidacji `v3_al` wyznaczyłem próg P(ok) regułą opisaną niżej. Sprawdziłem go na test_B, ale tylko na
  zapisanych przewidywaniach, bez ponownego otwierania zdjęć i bez dobierania czegokolwiek na teście.
- Policzyłem P(ok) dla 3 000 zdjęć puli ze strumienia `tasma`, czyli losowych zdjęć z taśmy. Druga połowa puli to
  pojemnik „do decyzji”, który nie jest próbą losową, więc jej nie użyłem. Liczyłem na CPU tym samym modelem.
  Przedtem sprawdziłem, że model daje na walidacji te same P(ok) co zapisane przewidywania: największa różnica to
  0,00000053 przy obu ziarnach.
- Próg wpisałem do `zalozenia.yaml` (sekcja `prog_kontrolera`) jako wartość wyliczoną, z adnotacją, że nie jest
  zatwierdzona i nie przeszła test_B.

**Jak liczę.**
- **P(ok)**: prawdopodobieństwo klasy `ok` z modelu `v3_al` (7 klas, z nakłuciem szkliwa). Do kontrolera idzie
  płytka, gdy P(ok) < próg, bez względu na to, jaką wadę model widzi.
- **Reguła progu.** Walidacja ma 61 pęknięć i odprysków, więc przy wymogu 0,97 wolno przepuścić jedną (⌊61 × 0,03⌋).
  Najwyższe P(ok) mają odprysk z linii 3 (0,0784, ten wolno przepuścić) i pęknięcie z linii 1 (0,0252, to trzeba
  złapać). Próg leży w połowie między nimi: 0,0518. Regułę ustaliłem przed policzeniem P(ok) na taśmie.
- **Wymóg recall** liczę łącznie dla pęknięć i odprysków, bo polecenie mówi o recall wad krytycznych. Wariant „każda
  klasa osobno” pokazuję w tabeli 6.
- **Granice 95%** to jednostronne granice Clopper-Pearsona: dolna dla recall, czyli ile co najmniej łapiemy, i górna
  dla odsetka do kontrolera, czyli ile co najwyżej mu wysyłamy.
- **Zdjęcia z uczenia.** 155 z 3 000 zdjęć taśmy Halina oceniła w rundach, na których uczył się `v3_al` z ziarnem 0
  (163 przy ziarnie 1). Odsetek do kontrolera podaję też bez nich.
- **Oszacowanie z MES** (P5): odrzuty pęknięć i odprysków na sortowni plus wady krytyczne znalezione w audycie
  wyjściowym wśród płytek, które sortownię przeszły (lipiec-wrzesień 2026, wszystkie linie).

**Zastrzeżenie.** Przy przeglądzie plików, zanim zapisałem sprawdziany, wypisałem osiem najwyższych P(ok) pęknięć
i odprysków na test_B obu ziaren. Przy ziarnie 0 to wartości od 0,728 do 0,9997. Wiedziałem więc z góry, że P1, P1b
i P6 najpewniej obalą. Reguły progu ten podgląd nie zmienił, bo korzysta tylko z walidacji.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w opisie `c3_prog.py` przed policzeniem P(ok) na taśmie.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| P1 | Próg z walidacji daje na test_B recall pęknięć i odprysków ≥ 0,97 | pęknięcia i odpryski test_B z P(ok) < 0,0518 | recall < 0,97 | 102 ze 120 (85,0%); dolna granica 95%: 78,6% | obalił |
| P1b | To samo dla każdej klasy osobno | jak P1, osobno pęknięcia i odpryski | którakolwiek klasa < 0,97 | pęknięcia 50 z 60 (83,3%); odpryski 52 z 60 (86,7%) | obalił |
| P2 | Przy tym progu kontroler dostaje najwyżej 10% płytek z taśmy | 3 000 zdjęć taśmy z P(ok) < 0,0518 | odsetek > 10% | 92 z 3 000 (3,1%); górna granica 95%: 3,6% | nie obalił |
| P3 | Drugi przebieg uczenia (ziarno 1) prowadzi do tych samych wniosków | ta sama reguła na walidacji `v3_al` z ziarnem 1, potem P1 i P2 | inny werdykt P1 albo P2 albo odsetek taśmy różny o > 5 pp | próg 0,9844; test_B 111 ze 120 (P1 obalił); taśma 961 z 3 000, 32,0% (P2 obalił); różnica taśmy 29,0 pp | obalił |
| P4 | Próg nie zależy od pojedynczych zdjęć walidacji | 1 000 losowań wad krytycznych walidacji ze zwracaniem, próg z każdego, odsetek taśmy przy nim | w > 5% losowań taśma > 10% | próg 0,0017-0,0784 (95% losowań); taśma 2,3%-3,2%; ponad 10%: 0,0% losowań | nie obalił |
| P5 (słaby) | Kontroler dostaje z taśmy co najmniej tyle płytek, ile jest na niej wad krytycznych według MES | odsetek taśmy do kontrolera wobec oszacowania z MES | odsetek < oszacowanie | 3,1% wobec 1,69% | nie obalił |
| P6 | Przy pełnym wykorzystaniu kontrolera recall na test_B wystarcza | próg budżetu z samej taśmy (0,6888: 10% taśmy), pęknięcia i odpryski test_B | recall < 0,97 | 110 ze 120 (91,7%) | obalił |

P5 tylko wyklucza najgorszy przypadek: gdyby kontroler dostawał mniej płytek, niż na taśmie jest wad krytycznych,
model na pewno przepuszczałby część z nich. Wynik nie mówi nic o tym, ile wad naprawdę łapie. P4 dotyczy ziarna 0.
Przy ziarnie 1 próg zależy od dwóch zdjęć z linii 3 i w 59,9% losowań przekracza 10% taśmy (tabela 7).

### Tabela 2. Wymagania od właściciela (`jakosc_bc/zalozenia.yaml`)

| Wartość | Liczba | Podał | Data |
|---|---|---|---|
| pojemność kontrolera (odsetek płytek) | 0,10 | Grzegorz Lis (kierownik jakości); przekazane przez prowadzącego projekt w poleceniu z 2026-12-10 | 2026-12-10 |
| minimalny recall wad krytycznych | 0,97 | Grzegorz Lis (kierownik jakości); przekazane przez prowadzącego projekt w poleceniu z 2026-12-10 | 2026-12-10 |

### Tabela 3. Próg z walidacji (330 zdjęć) i jego wynik na walidacji i test_B

„Bez progu” to dzisiejsza ocena modelu w `evals/porownanie.md`: do kontrolera idzie płytka, której najbardziej
prawdopodobna klasa to nie `ok`.

| Przebieg | Zbiór | Próg | Pęknięcia i odpryski | Pęknięcia | Odpryski | Dobre do kontrolera | Bez progu: pęknięcia i odpryski | Bez progu: dobre do kontrolera |
|---|---|---|---|---|---|---|---|---|
| `v3_al` (ziarno 0) | walidacja | 0,0518 | 60 z 61 (98,4%); dolna 95%: 92,5% | 31 z 31 | 29 z 30 (96,7%) | 1 z 180 (0,6%) | 61 z 61 | 8 z 180 (4,4%) |
| `v3_al` (ziarno 0) | test_B | 0,0518 | 102 ze 120 (85,0%); dolna 95%: 78,6% | 50 z 60 (83,3%) | 52 z 60 (86,7%) | 7 z 300 (2,3%) | 107 ze 120 (89,2%) | 20 z 300 (6,7%) |
| `v3_al`, ziarno 1 | walidacja | 0,9844 | 60 z 61 (98,4%); dolna 95%: 92,5% | 30 z 31 (96,8%) | 30 z 30 | 41 z 180 (22,8%) | 59 z 61 (96,7%) | 3 z 180 (1,7%) |
| `v3_al`, ziarno 1 | test_B | 0,9844 | 111 ze 120 (92,5%); dolna 95%: 87,3% | 58 z 60 (96,7%) | 53 z 60 (88,3%) | 70 z 300 (23,3%) | 96 ze 120 (80,0%) | 3 z 300 (1,0%) |

Próg z walidacji przy ziarnie 0 jest niższy niż „bez progu”: wysyła do kontrolera mniej płytek, ale też łapie mniej
wad krytycznych na test_B (102 wobec 107). Przy ziarnie 1 próg wyznaczają dwie wady z linii 3 z P(ok) 0,9782
i 0,9907, więc do kontrolera idzie 22,8% dobrych płytek walidacji i 23,3% dobrych płytek test_B.

### Tabela 4. Według linii przy progu z walidacji (ziarno 0)

| Zbiór | Linia | Pęknięcia i odpryski | Dobre do kontrolera |
|---|---|---|---|
| walidacja | 1 | 51 z 51 (100,0%) | 0 z 45 (0,0%) |
| walidacja | 2 | 5 z 5 (100,0%) | 0 z 66 (0,0%) |
| walidacja | 3 | 4 z 5 (80,0%) | 1 z 69 (1,4%) |
| test_B | 2 | 50 z 57 (87,7%) | 1 z 145 (0,7%) |
| test_B | 3 | 52 z 63 (82,5%) | 6 z 155 (3,9%) |

Walidacja pochodzi z okresu treningu (marzec 2025-czerwiec 2026). Na liniach 2 i 3, pod ciepłym światłem, ma tylko
10 wad krytycznych. Test_B to wrzesień 2026 i tylko linie 2 i 3. Próg wyznaczają więc głównie płytki z linii 1, a na
liniach 2 i 3 nie da się go z tej walidacji ustawić ani sprawdzić. Ta przyczyna jest niesprawdzona. Zgadza się
z T2 z docs/c3_nowa_wada.md: macro-F1 `v3_al` na test_B jest o 0,188 (ziarno 0) i 0,203 (ziarno 1) niższe niż na
walidacji (`evals/porownanie.md`).

### Tabela 5. Taśma: 3 000 losowych zdjęć z taśmy (pula, lipiec-wrzesień 2026, linie 1-3)

| Przebieg | Próg | Do kontrolera | Bez zdjęć z uczenia | Zdjęcia z uczenia | Bez progu (klasa ≠ `ok`) |
|---|---|---|---|---|---|
| `v3_al` (ziarno 0) | 0,0518 | 92 z 3 000 (3,1%); górna 95%: 3,6% | 89 z 2 845 (3,1%); górna 95%: 3,7% | 3 z 155 (1,9%) | 192 z 3 000 (6,4%) |
| `v3_al`, ziarno 1 | 0,9844 | 961 z 3 000 (32,0%); górna 95%: 33,5% | 863 z 2 837 (30,4%) | 98 z 163 (60,1%) | 112 z 3 000 (3,7%) |

Według linii i miesiąca (ziarno 0):

| Linia | Lipiec | Sierpień | Wrzesień | Razem |
|---|---|---|---|---|
| 1 | 15 z 316 (4,7%) | 8 z 332 (2,4%) | 8 z 354 (2,3%) | 31 z 1 002 (3,1%) |
| 2 | 4 z 339 (1,2%) | 8 z 330 (2,4%) | 4 z 330 (1,2%) | 16 z 999 (1,6%) |
| 3 | 15 z 353 (4,2%) | 9 z 315 (2,9%) | 21 z 331 (6,3%) | 45 z 999 (4,5%) |
| razem | 34 z 1 008 (3,4%) | 25 z 977 (2,6%) | 33 z 1 015 (3,3%) | 92 z 3 000 (3,1%) |

Żadna linia ani miesiąc nie przekracza 10%. Najwięcej płytek do kontrolera idzie z linii 3 we wrześniu (6,3%).

### Tabela 6. Inne progi: wariant „każda klasa osobno”, pełne 10% kontrolera i próg, jakiego wymagałby test_B

Ostatni wiersz każdego przebiegu to tylko opis. Taki próg byłby dobrany na zbiorze testowym (CLAUDE.md, zasada 1),
więc nie wolno go przyjąć. Pokazuje tylko, ile kontrolera musiałby zająć `v3_al`, żeby spełnić wymóg na wrześniowych
danych.

| Przebieg | Próg | Wartość | Taśma do kontrolera | test_B: pęknięcia i odpryski | test_B: pęknięcia | test_B: odpryski | test_B: dobre do kontrolera |
|---|---|---|---|---|---|---|---|
| ziarno 0 | z walidacji (łącznie) | 0,0518 | 92 z 3 000 (3,1%) | 102 ze 120 (85,0%) | 50 z 60 | 52 z 60 | 7 z 300 (2,3%) |
| ziarno 0 | z walidacji, każda klasa osobno | 0,0784 | 97 z 3 000 (3,2%) | 103 ze 120 (85,8%) | 51 z 60 | 52 z 60 | 7 z 300 (2,3%) |
| ziarno 0 | budżetu: pełne 10% taśmy (P6) | 0,6888 | 300 z 3 000 (10,0%) | 110 ze 120 (91,7%) | 54 z 60 | 56 z 60 | 26 z 300 (8,7%) |
| ziarno 0 | wymagany przez test_B (tylko opis) | 0,9592 | 966 z 3 000 (32,2%) | 117 ze 120 (97,5%) | – | – | 86 z 300 (28,7%) |
| ziarno 1 | z walidacji (łącznie) | 0,9844 | 961 z 3 000 (32,0%) | 111 ze 120 (92,5%) | 58 z 60 | 53 z 60 | 70 z 300 (23,3%) |
| ziarno 1 | z walidacji, każda klasa osobno | 0,9907 | 1 187 z 3 000 (39,6%) | 112 ze 120 (93,3%) | 58 z 60 | 54 z 60 | 83 z 300 (27,7%) |
| ziarno 1 | budżetu: pełne 10% taśmy | 0,8801 | 300 z 3 000 (10,0%) | 103 ze 120 (85,8%) | 53 z 60 | 50 z 60 | 18 z 300 (6,0%) |
| ziarno 1 | wymagany przez test_B (tylko opis) | 0,9986 | 1 970 z 3 000 (65,7%) | 117 ze 120 (97,5%) | – | – | 155 z 300 (51,7%) |

Odczytanie wymogu „każda klasa osobno” zmienia próg z 0,0518 na 0,0784, ale nie zmienia wniosku: na test_B łapie 103
ze 120.

### Tabela 7. Próg z losowań walidacji (bootstrap, 1 000 losowań, ziarno 2026)

| Przebieg | Próg: 95% losowań | Taśma do kontrolera: 95% losowań | Taśma: najwięcej | Losowania z taśmą ponad 10% |
|---|---|---|---|---|
| ziarno 0 | 0,0017-0,0784 | 2,3%-3,2% | 3,2% | 0,0% |
| ziarno 1 | 0,0078-0,9907 | 1,9%-39,6% | 39,6% | 59,9% |

### Tabela 8. Krzywa progu (ziarno 0)

Kolumny test_B to opis, a nie wybór progu.

| Próg P(ok) | Walidacja: pęknięcia i odpryski | Walidacja: dobre do kontrolera | test_B: pęknięcia i odpryski | test_B: dobre do kontrolera | Taśma do kontrolera |
|---|---|---|---|---|---|
| 0,01 | 58 z 61 | 0 z 180 | 100 ze 120 (83,3%) | 2 z 300 | 77 z 3 000 (2,6%) |
| 0,05 | 60 z 61 | 1 z 180 | 101 ze 120 (84,2%) | 7 z 300 | 92 z 3 000 (3,1%) |
| 0,1 | 61 z 61 | 3 z 180 | 103 ze 120 (85,8%) | 9 z 300 | 100 z 3 000 (3,3%) |
| 0,3 | 61 z 61 | 4 z 180 | 107 ze 120 (89,2%) | 14 z 300 | 150 z 3 000 (5,0%) |
| 0,5 | 61 z 61 | 8 z 180 | 107 ze 120 (89,2%) | 20 z 300 | 193 z 3 000 (6,4%) |
| 0,7 | 61 z 61 | 13 z 180 | 111 ze 120 (92,5%) | 27 z 300 | 310 z 3 000 (10,3%) |
| 0,8 | 61 z 61 | 17 z 180 | 113 ze 120 (94,2%) | 41 z 300 | 406 z 3 000 (13,5%) |
| 0,9 | 61 z 61 | 29 z 180 | 116 ze 120 (96,7%) | 60 z 300 | 623 z 3 000 (20,8%) |
| 0,95 | 61 z 61 | 51 z 180 | 117 ze 120 (97,5%) | 81 z 300 | 897 z 3 000 (29,9%) |
| 0,99 | 61 z 61 | 87 z 180 | 118 ze 120 (98,3%) | 136 z 300 | 1 647 z 3 000 (54,9%) |

Pełna siatka, z progami 0,02, 0,2 i 0,999, jest w `tabele_c3_prog.md`. Dziesięć pęknięć i odprysków z test_B ma
P(ok) ≥ 0,6888, czyli model jest prawie pewny, że to dobre płytki. Żaden próg tego nie naprawi bez zalania
kontrolera.

### Tabela 9. MES, lipiec-wrzesień 2026 (P5)

| Miara | Wartość |
|---|---|
| sortownia: płytki | 9 638 830 |
| sortownia: odrzuty pęknięć i odprysków | 162 250 (1,68%) |
| sortownia: wszystkie odrzuty | 340 130 (3,53%) |
| audyt wyjściowy: płytki skontrolowane | 456 512 |
| audyt wyjściowy: pęknięcia i odpryski | 41 (0,009%) |
| oszacowanie wad krytycznych na taśmie | 1,69% |

### Tabela 10. Ile wad krytycznych trzeba, żeby potwierdzić recall 0,97

Gdy model nie przepuści żadnej wady, jednostronna dolna granica 95% recall dochodzi do 0,97 dopiero przy 99 wadach
krytycznych. Walidacja ma ich 61, więc z pewnością 95% nie potwierdzi wymogu nawet przy 61 z 61. Obecne 60 z 61 daje
dolną granicę 92,5%, a 102 ze 120 na test_B daje 78,6%.

## SQL i kod

Wszystko uruchamiam z katalogu głównego repozytorium, w kolejności tabel.

```bash
# wymagania: api/api/contexts_boundaries/jakosc_bc/zalozenia.yaml (sekcja kontroler)
# P(ok) na walidacji i test_B: przewidywania z jedynej oceny v3_al (docs/c3_nowa_wada.md):
#   PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v3_al ...
# tabele 1-10, wyniki_c3_prog.json, tabele_c3_prog.md; P(ok) taśmy liczone raz (CPU, ok. 11 min), potem z pliku:
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_prog
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_prog --przelicz   # P(ok) taśmy od nowa
poetry run pytest api/tests/test_wady_c3_prog.py
```

Reguła progu (tabele 1, 3, 6, 7; `c3_prog.prog_z_walidacji`):

```python
a = np.sort(p_ok_pekniec_i_odpryskow_walidacji)[::-1]           # malejąco
m = math.floor(len(a) * (1 - recall_min) + 1e-9)                # ile wolno przepuścić: ⌊61 × 0,03⌋ = 1
v = a[m]                                                        # ostatnia, którą trzeba złapać (0,0252)
u = a[a > v].min() if (a > v).any() else None                   # pierwsza, którą wolno przepuścić (0,0784)
prog = (v + u) / 2 if u is not None else v + 0.000001           # 0,0518
do_kontrolera = p_ok < prog
```

Granice 95% (`c3_prog.odsetek`) i potrzebna liczba wad (tabela 10, `c3_prog.potrzebne_wady`):

```python
dolna = beta.ppf(0.05, k, n - k + 1)       # recall: k złapanych z n
gorna = beta.ppf(0.95, k + 1, n - k)       # odsetek do kontrolera: k z n
n_min = ceil(log(0.05) / log(0.97))        # 99
```

Zdjęcia taśmy (tabele 5-8; `c3_prog.zdjecia_tasmy`), P(ok) liczone modelem `v3_al` na CPU:

```sql
SELECT id_zdjecia, sciezka, linia, strftime(data_czas, '%Y-%m') AS miesiac, id_partii
FROM metadane_zdjec
WHERE zbior = 'pula' AND strumien = 'tasma'
ORDER BY id_zdjecia;
```

Okresy i linie zbiorów (tabela 4, opis zbiorów; zapytanie z przeglądu danych):

```sql
SELECT zbior, strumien, count(*), min(data_czas), max(data_czas) FROM metadane_zdjec GROUP BY ALL ORDER BY 1, 2;
SELECT strumien, linia, count(*) FROM metadane_zdjec WHERE zbior = 'pula' GROUP BY ALL ORDER BY 1, 2;
```

Zdjęcia, które Halina oceniła w przebiegach, na których uczył się model (tabela 5; `jakosc_operacje.duckdb`,
`c3_prog.zdjecia_z_uczenia`; ziarno 1: `entropia_ziarno_1`):

```sql
SELECT DISTINCT id_zdjecia FROM al_anotacje
WHERE przebieg IN ('entropia_ziarno_0', 'celowane_l3_od_2026-08-01', 'kontrola_l3_lipiec',
                   'kontrola_l12_od_2026-08-01');
```

MES (tabela 9; `c3_prog.mes`):

```sql
SELECT sum(plytek), sum(odrzut_pekniecie + odrzut_odprysk),
       sum(odrzut_pekniecie + odrzut_odprysk + odrzut_plama + odrzut_odcien + odrzut_wypaczenie)
FROM mes_sortownia_godz WHERE data BETWEEN '2026-07-01' AND '2026-09-30';

SELECT sum(plytek_skontrolowanych), sum(wady_pekniecie + wady_odprysk), sum(wad_znalezionych)
FROM mes_audyt_wyjsciowy WHERE data BETWEEN '2026-07-01' AND '2026-09-30';
-- oszacowanie = odrzut_kryt / plytek + (1 - odrzut / plytek) * audyt_kryt / skontrolowane
```

Próg budżetu (P6, tabela 6): `sorted(p_ok_tasmy)[floor(0.10 × 3000)]`, czyli największy próg, przy którym najwyżej
300 z 3 000 zdjęć taśmy ma P(ok) poniżej progu (`c3_prog.prog_budzetu`).

## Decyzje podjęte bez właściciela

- **„Losowa połowa puli” to strumień `tasma`.** Pula ma 3 000 zdjęć z taśmy i 3 000 z pojemnika „do decyzji”,
  a polecenie wskazuje zdjęcia z taśmy. Nie losowałem dodatkowo połowy z nich.
- **Wymóg 0,97 liczę łącznie dla pęknięć i odprysków.** Polecenie mówi o recall wad krytycznych, a `porownanie.py`
  liczy go tak samo. Wariant „każda klasa osobno” jest w tabeli 6 i nie zmienia wniosku.
- **Próg leży w połowie przedziału**, który daje na walidacji ten sam recall (0,0252-0,0784). Krańce przedziału też
  są w tabeli 6 i tabeli 8 (0,05 i 0,1) i też nie zmieniają wniosku.
- **Główny model to `v3_al` z ziarnem 0**, czyli wersja w `versions/v3_al/artefakty/`. Ziarno 1 służy tylko za
  sprawdzian P3.
- **Próg wpisałem do `zalozenia.yaml`, bo tak brzmiało polecenie.** Opisałem go jednak jako wartość wyliczoną,
  a nie podaną przez właściciela, ze stanem „nie wdrażać” i z `zatwierdzil: null`. `c3_prog.py` i test pilnują, żeby
  wpis zgadzał się z wyliczeniem. Kontekst `jakosc_bc` jeszcze z progu nie korzysta: nie napisałem funkcji decyzji,
  bo progu nie da się wdrożyć.
- **Nie logowałem progu w MLflow.** Zasada 4 każe logować wersje z folderów `versions/`, a próg należy do kontekstu
  (`base.py`), nie do wersji modelu. Wiersze dodałem do `evals/porownanie.md`.

## Pytania do Grzegorza Lisa

1. Czy wymóg 0,97 dotyczy pęknięć i odprysków łącznie, czy każdej klasy osobno? Czy wystarcza wynik na zbiorze oceny,
   czy chce Pan dolnej granicy przedziału ufności? Dolna granica wymaga co najmniej 99 wad krytycznych bez żadnej
   przepuszczonej (tabela 10).
2. Czy limit 10% to średnia, czy limit na zmianę albo dobę, i czy obowiązuje każdą linię osobno? Przy progu 0,0518
   najwięcej płytek do kontrolera ma linia 3 we wrześniu: 6,3%.
3. `v3_al` nie spełnia obu wymagań naraz na liniach 2 i 3 we wrześniu. Co jest ważniejsze, jeśli trzeba wybierać:
   recall 0,97 kosztem około 32% płytek do kontrolera czy limit 10% przy recall około 92% (tabela 6)? Oba warianty
   to tylko opis wyników test_B, a nie gotowe progi.
4. Czy można zebrać ocenione pęknięcia i odpryski z bieżącej produkcji, co najmniej 99 z każdej linii, najlepiej
   z linii 2 i 3? Na nich wyznaczymy i sprawdzimy próg, osobno dla linii 1 i dla linii 2-3 (różne światło).
