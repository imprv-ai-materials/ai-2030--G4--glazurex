# C3: Wady płytek v2: normalizacja kartą szarości, augmentacja i wyrównanie linii

Data raportu: 2026-12-09 · Wersja: Wady płytek v2 (`api/api/ai/wady_model/versions/v2_augmentacja`), oceniona na
walidacji i raz na test_A i test_B, porównana z Wadami płytek v1 (`v1_transfer`) na tych samych zdjęciach · Stan
danych: eksport z 2026-09-30

## Wnioski

v2 odcięła skrót „światło = wada”: pod zimnym i ciepłym światłem nazywa wadą podobną część wad (test_A: 64,1% w linii 1
i 56,7% w liniach 2-3; test_B: 53,0%; T4, T5 i T6 nie obaliły, a w v1 T4 i T6 obaliły), a podmiana taśmy na fakturę
o przeciwnej jasności zmienia jej decyzję na 8,8% zdjęć walidacji wobec 54,8% w v1 (A4 nie obalił). Na test_B, czyli
liniach 2 i 3 we wrześniu 2026, v2 nazywa wadą 102 ze 120 pęknięć i odprysków (85,0% wobec 64,2% w v1) i ma macro-F1
0,619 wobec 0,501, a w żadnym z 1000 losowań par v1 nie była lepsza (P1 i P2 nie obaliły); do kontrolera odsyła 10 z 300
dobrych płytek wobec 2 w v1 (P4 nie obalił). Na test_A v2 ma jednak niższe macro-F1 niż v1 (0,711 wobec 0,772; P3
obalił), a na walidacji 0,722 wobec 0,807 (A6 obalił), bo prawie przestała rozpoznawać odchyłkę odcienia i wypaczenie
(czułość na test_A 0,175 i 0,175 wobec 0,475 i 0,550 w v1; na test_B 0,017 i 0,150), choć lepiej niż v1 rozpoznaje
pęknięcia, odpryski i plamy szkliwa (na test_B 0,800, 0,883 i 0,733 wobec 0,550, 0,700 i 0,500). Ten sam przepis
z ziarnem 1 ma na walidacji macro-F1 0,816 zamiast 0,722 (A5 obalił), a odchyłkę odcienia i wypaczenie rozpoznaje
w 0,367 przypadków zamiast 0,100 i 0,233, więc wynik v2 w tych dwóch klasach zależy mocno od losowości uczenia i nie
jest stałą cechą przepisu. Dla Glazurexu znaczy to, że v2 lepiej pilnuje wad krytycznych na wszystkich liniach i na
linii 1 odsyła do kontrolera 3 z 60 dobrych płytek zamiast 16, ale nie awansuje (`current.yaml` zostaje `null`), bo
przepuszcza prawie każdą odchyłkę odcienia i większość wypaczeń, jest niestabilna między ziarnami, a recall wad
krytycznych wciąż nie ma progu odbioru od kierownika jakości.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_v2_augmentacja.py` (wyniki: `wyniki_c3_v2_augmentacja.json`,
tabele w tej samej postaci co niżej: `tabele_c3_v2_augmentacja.md`) i z `porownanie.py` (ocena na test_A i test_B:
`wyniki_porownanie.json`, przewidywania: `predykcje/v2_augmentacja_<zbiór>.csv`); ścieżki względem
`api/api/ai/wady_model/evals/`. Przebieg uczenia zapisał `versions/v2_augmentacja/trening.py` w
`versions/v2_augmentacja/artefakty.json`.

**Co zmienia v2.** Sieć i schemat uczenia jak w v1: EfficientNet-B0 z wagami ImageNet, 5 epok samej głowicy, potem
15 epok całej sieci, AdamW, partia 32, ziarno 0, model po ostatniej epoce. Inne jest tylko to, co sieć widzi:
- **normalizacja kartą szarości**: każdy kanał R, G, B mnożony tak, żeby karta miała średnio 118 (jak w
  docs/c3_skrot.md), ale bez przycinania jasnych płytek do 255 (zdjęcie trzymane w połowie skali, sieć dostaje
  wartości ×2). Przy ocenie zdjęcie przechodzi tylko tę normalizację;
- **augmentacja w uczeniu** (Albumentations 2.0.8): podmiana taśmy wokół płytki na losową fakturę jasną albo ciemną
  przez maskę płytki (80% zdjęć), temperatura barwowa (CIE D, 5000-9000 K) i jasność (×0,8-1,25) z prawdopodobieństwem
  0,5 każda, ale nie dla klasy `odchylka_odcienia`, odbicie lewo-prawo, perspektywa ±5° (pochylenie kamery wokół osi
  poziomej i pionowej), szum Gaussa; bez obrotów o 90°;
- **próbkowanie**: w każdej klasie zdjęcia z linii 1 i z linii 2-3 losowane po równo (ze zwracaniem), udział klas jak
  w części uczącej.

**Jak liczę.** Miary jak w docs/c3_test_a.md: accuracy, macro-F1 (średnia F1 sześciu klas), recall wad krytycznych
(pęknięcia i odpryski nazwane dowolną wadą), odsetek do kontrolera (dobre płytki nazwane wadą). **Wady nazwane wadą**:
zdjęcia dowolnej wady, którym model dał dowolną klasę wady. **AUC wada / ok**: szansa, że losowe zdjęcie wady dostanie
wyższe p wady (1 − p `ok`) niż losowe zdjęcie dobrej płytki. **Bootstrap par**: te same 1000 losowań zdjęć (ze
zwracaniem, ziarno 2026) dla v1 i v2; liczymy, w ilu losowaniach v2 nie jest lepsza. Przewidywania liczone na CPU.

**Jak użyłem zbiorów testowych.** Najpierw cała ocena przeszła próbę na walidacji (`porownanie.py --proba --wersja
v2_augmentacja`), potem po jednym uruchomieniu na test_A i na test_B, tylko dla v2. Wyniki v1 w pliku wyników się nie
zmieniły (sprawdzone porównaniem pliku sprzed i po ocenie). Podział na linie i porównanie z v1 liczę z zapisanych
przewidywań, bez ponownego otwierania zdjęć. Na testach niczego nie stroiłem.

### Tabela 1. Sprawdziany

A0-A6, P1-P4, L1v2 i L2v2 zapisałem w opisie `c3_v2_augmentacja.py` przed uczeniem v2, czyli przed jakimkolwiek
wynikiem v2. T1-T7 to sprawdziany z `porownanie.py` (progi z docs/c3_test_a.md i docs/c3_skrot.md), liczone dla v2
tym samym kodem co dla v1.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| A0 | Próbkowanie daje ok. 50% linii 1 w każdej klasie | wylosowane zdjęcia w 20 epokach uczenia (tabela 12) | poza 45-55% w którejkolwiek klasie | 48,7-51,1% | nie obalił |
| A1 | v2 rozpoznaje klasy lepiej niż „zawsze `ok`” | macro-F1 na walidacji | ≤ 0,118 + 0,10 | 0,722 | nie obalił |
| A2 | v2 wykrywa wady tak samo pod ciepłym światłem jak pod zimnym (walidacja) | wady nazwane wadą w każdym świetle (tabela 3) | pod ciepłym o > 20 pp mniej | 67,7% (86 ze 127) wobec 56,5% (13 z 23): 11,2 pp | nie obalił |
| A3 | Odesłania do kontrolera nie zależą od światła (walidacja) | dobre płytki nazwane wadą w każdym świetle (tabela 3) | pod zimnym o > 10 pp więcej | 6,7% (3 z 45) wobec 3,0% (4 ze 135): 3,7 pp | nie obalił |
| A4 | Decyzja wada / ok v2 nie zależy od taśmy | taśma wokół płytki zastąpiona fakturą o przeciwnej jasności, 330 zdjęć walidacji (tabela 11) | > 10% zdjęć zmienia decyzję | v2: 29 z 330 (8,8%); v1 (bez progu): 181 z 330 (54,8%) | nie obalił |
| A5 | Wynik nie zależy od ziarna uczenia | macro-F1 walidacji przy ziarnie 1 (tabele 2 i 4) | różnica > 0,05 | 0,816 wobec 0,722 (+0,094); v1: 0,767 wobec 0,807 (docs/c3_v1_transfer.md, W4) | obalił |
| A6 | v2 nie traci na walidacji wobec v1 | macro-F1 obu wersji na walidacji | v2 niższe o > 0,05 | 0,722 wobec 0,807 (−0,085) | obalił |
| T1 | v2 lepsza niż „zawsze `ok`” na test_A i test_B | macro-F1 | ≤ macro-F1 „zawsze `ok`” + 0,10 | test_A 0,711; test_B 0,619 | nie obalił |
| T2 | Walidacja przewiduje wynik testu | macro-F1 testu wobec walidacji (0,722) | różnica > 0,10 | test_A −0,010; test_B −0,103 | test_A: nie obalił; test_B: obalił |
| T4 | Na test_A v2 wykrywa wady tak samo pod ciepłym światłem jak pod zimnym | wady nazwane wadą w każdym świetle (tabela 3) | pod ciepłym o > 20 pp mniej | 64,1% (109 ze 170) wobec 56,7% (17 z 30): 7,5 pp (v1: 42,4 pp) | nie obalił |
| T5 | Na test_A odesłania do kontrolera nie zależą od światła | dobre płytki nazwane wadą (tabela 3) | pod zimnym o > 10 pp więcej | 5,0% (3 z 60) wobec 0,0% (0 ze 180): 5,0 pp (v1: 25,6 pp) | nie obalił |
| T6 | Pod ciepłym światłem v2 wykrywa wady tak samo jak pod zimnym | wady nazwane wadą na test_B wobec zimnego światła test_A (tabela 3) | na test_B o > 20 pp mniej | 53,0% (159 z 300) wobec 64,1%: 11,1 pp (v1: 46,0 pp) | nie obalił |
| T7 | Wynik pod ciepłym światłem nie zależy od okresu | ciepłe światło test_B wobec ciepłego test_A | wady > 20 pp albo odesłania > 10 pp różnicy | wady 53,0% wobec 56,7% (−3,7 pp); odesłania 3,3% wobec 0,0% (+3,3 pp) | nie obalił |
| P1 | Na test_B v2 nazywa wadą więcej wad niż v1 | bootstrap par (tabela 10) | w > 5% losowań v2 − v1 ≤ 0 | +0,167 (95%: 0,122–0,209); 0,0% losowań | nie obalił |
| P2 | Na test_B v2 ma wyższe macro-F1 niż v1 | bootstrap par (tabela 10) | w > 5% losowań v2 − v1 ≤ 0 | +0,118 (95%: 0,079–0,157); 0,0% losowań | nie obalił |
| P3 | Na test_A v2 nie traci wobec v1 | macro-F1 obu wersji (tabela 10) | v2 niższe o > 0,05 | −0,061 (95%: −0,112 – −0,009) | obalił |
| P4 | Lepsze wykrywanie nie kosztuje kontrolera | odsetek dobrych płytek nazwanych wadą, v2 − v1 (tabela 10) | > 5 pp na test_A albo test_B | test_A −6,2 pp; test_B +2,7 pp | nie obalił |
| L1v2 | Na test_A linie 2 i 3 dają ten sam wynik v2 | wady nazwane wadą i odesłania, linia 2 wobec 3 (tabela 6) | wady > 20 pp albo odesłania > 10 pp | wady 60,0% i 50,0% (10,0 pp); odesłania 0,0% i 0,0% | nie obalił |
| L2v2 | To samo na test_B | jak L1v2 (tabela 8) | jak L1v2 | wady 56,0% i 50,3% (5,7 pp); odesłania 5,5% i 1,3% (4,2 pp) | nie obalił |
| – | Recall wad krytycznych wystarcza do wdrożenia | brak: potrzebne koszty od kierownika jakości (`jakosc_bc/zalozenia.yaml` jest pusty) | – | test_A 93,8%; test_B 85,0% | niesprawdzony |

Pod ciepłym światłem walidacja ma 23 zdjęcia wad, a test_A 30, więc A2 i T4 są niepewne; T6 opiera się na 300
zdjęciach wad z test_B. W T2 test_B wypada 0,003 poza progiem: walidacja (85% wad spod zimnego światła) przecenia v2
na liniach 2 i 3, choć dużo mniej niż v1 (różnica −0,306).

### Tabela 2. v2 i v1 na walidacji, test_A i test_B

| Wersja | Zbiór | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|
| `v2_augmentacja` | walidacja (330) | 0,821 | 0,722 | 60 z 61 (98,4%) | 7 z 180 (3,9%) | 0,900 |
| `v1_transfer` | walidacja (330) | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 0,939 |
| `v2_augmentacja`, ziarno 1 (sprawdzian A5, nie wersja) | walidacja (330) | 0,873 | 0,816 | 61 z 61 (100,0%) | 3 z 180 (1,7%) | – |
| `v2_augmentacja` | test_A (440) | 0,818 (0,782–0,850) | 0,711 (0,667–0,753) | 75 z 80 (93,8%) | 3 z 240 (1,2%) | 0,904 |
| `v1_transfer` | test_A (440) | 0,820 (0,784–0,855) | 0,772 (0,723–0,814) | 73 z 80 (91,2%) | 18 z 240 (7,5%) | 0,931 |
| `v2_augmentacja` | test_B (600) | 0,742 (0,708–0,777) | 0,619 (0,586–0,651) | 102 ze 120 (85,0%) | 10 z 300 (3,3%) | 0,793 |
| `v1_transfer` | test_B (600) | 0,675 (0,638–0,712) | 0,501 (0,467–0,535) | 77 ze 120 (64,2%) | 2 z 300 (0,7%) | 0,772 |

W nawiasach przedział 95% z bootstrapu po zdjęciach (`porownanie.md`). AUC v2 na walidacji i test_A jest niższe niż
v1, bo v1 zyskiwała na tym, że wada i zimne światło szły w parze; na test_B, gdzie tego związku nie ma, v2 ma wyższe.

### Tabela 3. Według światła (sprawdziany A2, A3, T4-T7)

| Wersja | Zbiór | Światło | Zdjęcia | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera |
|---|---|---|---|---|---|---|
| `v2_augmentacja` | walidacja | zimne (linia 1) | 172 | 86 ze 127 (67,7%) | 50 z 51 (98,0%) | 3 z 45 (6,7%) |
| `v2_augmentacja` | walidacja | ciepłe (linie 2, 3) | 158 | 13 z 23 (56,5%) | 10 z 10 (100,0%) | 4 ze 135 (3,0%) |
| `v1_transfer` | walidacja | zimne (linia 1) | 172 | 105 ze 127 (82,7%) | 48 z 51 (94,1%) | 7 z 45 (15,6%) |
| `v1_transfer` | walidacja | ciepłe (linie 2, 3) | 158 | 8 z 23 (34,8%) | 6 z 10 (60,0%) | 1 ze 135 (0,7%) |
| `v2_augmentacja` | test_A | zimne (linia 1) | 230 | 109 ze 170 (64,1%) | 63 z 68 (92,6%) | 3 z 60 (5,0%) |
| `v2_augmentacja` | test_A | ciepłe (linie 2, 3) | 210 | 17 z 30 (56,7%) | 12 z 12 (100,0%) | 0 ze 180 (0,0%) |
| `v1_transfer` | test_A | zimne (linia 1) | 230 | 140 ze 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) |
| `v1_transfer` | test_A | ciepłe (linie 2, 3) | 210 | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 ze 180 (1,1%) |
| `v2_augmentacja` | test_B | ciepłe (linie 2, 3) | 600 | 159 z 300 (53,0%) | 102 ze 120 (85,0%) | 10 z 300 (3,3%) |
| `v1_transfer` | test_B | ciepłe (linie 2, 3) | 600 | 109 z 300 (36,3%) | 77 ze 120 (64,2%) | 2 z 300 (0,7%) |

Pod zimnym światłem v1 nazywała wadą więcej wad (82,4% wobec 64,1% na test_A), ale też odsyłała do kontrolera co
czwartą dobrą płytkę (16 z 60): część jej „wykrywania” w linii 1 to samo światło.

### Tabela 4. Czułość każdej klasy

Czułość to część zdjęć klasy, którą model rozpoznał. v2 lepiej niż v1 rozpoznaje pęknięcia, odpryski i plamy szkliwa
na każdym zbiorze, a odchyłkę odcienia i wypaczenie prawie zawsze uznaje za dobrą płytkę (tabela 5).

| Klasa | walidacja: v2 | walidacja: v2, ziarno 1 | walidacja: v1 | test_A: v2 | test_A: v1 | test_B: v2 | test_B: v1 |
|---|---|---|---|---|---|---|---|
| ok | 0,961 | 0,983 | 0,956 | 0,988 | 0,925 | 0,967 | 0,993 |
| pekniecie | 0,968 | 1,000 | 0,774 | 0,850 | 0,750 | 0,800 | 0,550 |
| odprysk | 1,000 | 1,000 | 0,933 | 0,975 | 0,925 | 0,883 | 0,700 |
| plama_szkliwa | 0,966 | 0,966 | 0,862 | 0,900 | 0,775 | 0,733 | 0,500 |
| odchylka_odcienia | 0,100 | 0,367 | 0,500 | 0,175 | 0,475 | 0,017 | 0,033 |
| wypaczenie | 0,233 | 0,367 | 0,533 | 0,175 | 0,550 | 0,150 | 0,000 |

Przyczyny spadku przy odchyłce odcienia i wypaczeniu nie sprawdziłem. Model z ziarnem 1 rozpoznaje obie klasy na
walidacji wyraźnie lepiej (0,367), choć wciąż gorzej niż v1, więc spadek tylko częściowo wynika z samego przepisu.
Możliwe wyjaśnienia, oba niesprawdzone. Dla odchyłki: temperatura barwowa i jasność zmieniają barwę dobrych płytek
(i płytek z innymi wadami) bardziej, niż odchyłka różni się od wzorca, więc model uczy się, że zmiana barwy płytki to
nadal `ok`. Dla wypaczenia: v1 rozpoznawała je prawie tylko pod zimnym światłem (test_A linia 1: 0,647, linie 2-3:
0 z 6, test_B: 0 z 60; docs/c3_skrot.md, tabele 10 i 12), więc część jej wyniku mogła być skrótem; perspektywa ±5°
zmienia też kształt obrysu płytki. Walidacja ma po 30 zdjęć tych klas, więc różnica między ziarnami (8 zdjęć odchyłki
i 4 wypaczenia) też jest niepewna.

### Tabela 5. Macierze pomyłek v2 (wiersz: prawdziwa klasa, kolumna: przewidziana)

Walidacja:

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 173 | 0 | 0 | 0 | 4 | 3 |
| pekniecie | 1 | 30 | 0 | 0 | 0 | 0 |
| odprysk | 0 | 0 | 30 | 0 | 0 | 0 |
| plama_szkliwa | 1 | 0 | 0 | 28 | 0 | 0 |
| odchylka_odcienia | 27 | 0 | 0 | 0 | 3 | 0 |
| wypaczenie | 22 | 0 | 0 | 0 | 1 | 7 |

test_A:

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 237 | 0 | 0 | 0 | 2 | 1 |
| pekniecie | 5 | 34 | 0 | 0 | 1 | 0 |
| odprysk | 0 | 1 | 39 | 0 | 0 | 0 |
| plama_szkliwa | 4 | 0 | 0 | 36 | 0 | 0 |
| odchylka_odcienia | 33 | 0 | 0 | 0 | 7 | 0 |
| wypaczenie | 32 | 0 | 0 | 0 | 1 | 7 |

test_B:

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 290 | 0 | 0 | 1 | 2 | 7 |
| pekniecie | 12 | 48 | 0 | 0 | 0 | 0 |
| odprysk | 6 | 1 | 53 | 0 | 0 | 0 |
| plama_szkliwa | 16 | 0 | 0 | 44 | 0 | 0 |
| odchylka_odcienia | 57 | 0 | 0 | 0 | 1 | 2 |
| wypaczenie | 50 | 0 | 0 | 0 | 1 | 9 |

### Tabela 6. Test_A według linii (sprawdzian L1v2)

Linie 2 i 3 mają na test_A tylko 20 i 10 zdjęć wad. Macro-F1 liczę z klas obecnych w linii.

| Wersja | Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|---|
| `v2_augmentacja` | 1 | 230 | 70,9% | 0,682 | 109 ze 170 (64,1%) | 63 z 68 (92,6%) | 3 z 60 (5,0%) | 0,852 (0,803–0,895) |
| `v2_augmentacja` | 2 | 99 | 91,9% | 0,746 | 12 z 20 (60,0%) | 8 z 8 (100,0%) | 0 z 79 (0,0%) | 0,892 (0,809–0,963) |
| `v2_augmentacja` | 3 | 111 | 95,5% | 0,729 | 5 z 10 (50,0%) | 4 z 4 (100,0%) | 0 ze 101 (0,0%) | 0,822 (0,660–0,970) |
| `v1_transfer` | 1 | 230 | 74,8% | 0,766 | 140 ze 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) | 0,875 (0,828–0,914) |
| `v1_transfer` | 2 | 99 | 84,8% | 0,495 | 8 z 20 (40,0%) | 7 z 8 (87,5%) | 2 z 79 (2,5%) | 0,737 (0,581–0,880) |
| `v1_transfer` | 3 | 111 | 94,6% | 0,661 | 4 z 10 (40,0%) | 3 z 4 (75,0%) | 0 ze 101 (0,0%) | 0,940 (0,873–0,988) |

### Tabela 7. Test_A: czułość klas v2 według linii

W nawiasie liczba zdjęć klasy w linii.

| Klasa | linia 1 | linia 2 | linia 3 |
|---|---|---|---|
| ok | 0,950 (z 60) | 1,000 (z 79) | 1,000 (z 101) |
| pekniecie | 0,824 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| odprysk | 0,971 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| plama_szkliwa | 0,941 (z 34) | 0,750 (z 4) | 0,500 (z 2) |
| odchylka_odcienia | 0,176 (z 34) | 0,500 (z 2) | 0,000 (z 4) |
| wypaczenie | 0,206 (z 34) | 0,000 (z 6) | – |

### Tabela 8. Test_B według linii (sprawdzian L2v2)

| Wersja | Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|---|
| `v2_augmentacja` | 2 | 286 | 74,5% | 0,611 | 79 ze 141 (56,0%) | 50 z 57 (87,7%) | 8 ze 145 (5,5%) | 0,792 (0,736–0,840) |
| `v2_augmentacja` | 3 | 314 | 73,9% | 0,623 | 80 ze 159 (50,3%) | 52 z 63 (82,5%) | 2 ze 155 (1,3%) | 0,795 (0,741–0,848) |
| `v1_transfer` | 2 | 286 | 68,5% | 0,495 | 54 ze 141 (38,3%) | 38 z 57 (66,7%) | 2 ze 145 (1,4%) | 0,783 (0,725–0,832) |
| `v1_transfer` | 3 | 314 | 66,6% | 0,496 | 55 ze 159 (34,6%) | 39 z 63 (61,9%) | 0 ze 155 (0,0%) | 0,764 (0,712–0,816) |

### Tabela 9. Test_B: czułość klas v2 według linii

| Klasa | linia 2 | linia 3 |
|---|---|---|
| ok | 0,945 (ze 145) | 0,987 (ze 155) |
| pekniecie | 0,933 (z 30) | 0,667 (z 30) |
| odprysk | 0,778 (z 27) | 0,970 (z 33) |
| plama_szkliwa | 0,697 (z 33) | 0,778 (z 27) |
| odchylka_odcienia | 0,042 (z 24) | 0,000 (z 36) |
| wypaczenie | 0,111 (z 27) | 0,182 (z 33) |

### Tabela 10. v2 − v1 na tych samych zdjęciach (sprawdziany P1-P4)

Bootstrap par: 1000 losowań zdjęć, te same dla obu wersji. Przy odesłaniach do kontrolera lepsza jest mniejsza
wartość, więc ujemna różnica oznacza przewagę v2.

| Zbiór | Miara | Różnica v2 − v1 | Przedział 95% | Losowania, w których v2 nie jest lepsza |
|---|---|---|---|---|
| test_A | wady nazwane wadą | −0,130 | −0,195 – −0,067 | 100,0% |
| test_A | macro-F1 | −0,061 | −0,112 – −0,009 | 99,2% |
| test_A | ok do kontrolera | −0,062 | −0,101 – −0,029 | 0,0% |
| test_B | wady nazwane wadą | +0,167 | 0,122–0,209 | 0,0% |
| test_B | macro-F1 | +0,118 | 0,079–0,157 | 0,0% |
| test_B | ok do kontrolera | +0,027 | 0,003–0,051 | 99,5% |

### Tabela 11. Taśma o przeciwnej jasności: zmiany decyzji wada / ok na walidacji (sprawdzian A4)

Na każdym z 330 zdjęć walidacji taśmę wokół płytki zastąpiła faktura z generatora augmentacji: jasna na zdjęciach
z linii 1, ciemna na zdjęciach z linii 2 i 3. v1 dostała to samo w swojej skali (bez normalizacji). v1 po zamianie
taśmy na ciemną nazywa wadą 160 dobrych płytek z linii 2 i 3, czyli wprost czyta taśmę jako „linia 1 = wada”.

| Wersja | Zmiany decyzji | Zimne (linia 1) | Ciepłe (linie 2, 3) | Wada → ok | Ok → wada |
|---|---|---|---|---|---|
| `v2_augmentacja` | 29 z 330 (8,8%) | 18 ze 172 (10,5%) | 11 ze 158 (7,0%) | 14 | 15 |
| `v1_transfer` | 181 z 330 (54,8%) | 59 ze 172 (34,3%) | 122 ze 158 (77,2%) | 21 | 160 |

### Tabela 12. Wylosowane zdjęcia w uczeniu v2 (sprawdzian A0)

| Klasa | Linia 1 | Linie 2-3 | Udział linii 1 | Oczekiwany |
|---|---|---|---|---|
| ok | 10330 | 10140 | 50,5% | 50,0% |
| pekniecie | 1681 | 1770 | 48,7% | 50,0% |
| odprysk | 1637 | 1708 | 48,9% | 50,0% |
| plama_szkliwa | 1767 | 1697 | 51,0% | 50,0% |
| odchylka_odcienia | 1629 | 1647 | 49,7% | 50,0% |
| wypaczenie | 1736 | 1658 | 51,1% | 50,0% |

W części uczącej każda klasa wad ma 25-26 zdjęć spod ciepłego światła, więc każde z nich wraca w 20 epokach średnio
63-71 razy (zdjęcie wady spod zimnego światła 11-12 razy), za każdym razem inaczej przerobione. Liczby zdjęć:
`wczytaj_podzial` i `groupby('etykieta')` na części uczącej bez linii 1; losowania: `probkowanie.wylosowane`
w `artefakty.json`.

### Tabela 13. Przebieg uczenia v2 i v1 (walidacja po epoce, liczone na MPS w czasie uczenia)

Te liczby służą tylko do opisu przebiegu (MPS nie daje identycznych wyników jak CPU, na którym liczę resztę raportu).
Sama głowica na zamrożonej sieci uczy się w v2 dużo gorzej niż w v1: bez związku światła z klasą cechy ImageNet
niewiele mówią o wadzie. Na części uczącej v1 dochodzi do trafności 0,998 (zapamiętuje zdjęcia), v2 do 0,888.

| Epoka | Faza | v2: strata ucząca / walidacji | v2: macro-F1 walidacji | v1: strata ucząca / walidacji | v1: macro-F1 walidacji |
|---|---|---|---|---|---|
| 1 | głowica | 5,477 / 2,601 | 0,116 | 2,293 / 1,414 | 0,251 |
| 5 | głowica | 2,602 / 1,760 | 0,176 | 0,904 / 0,941 | 0,575 |
| 6 | cała sieć | 2,029 / 1,511 | 0,403 | 1,925 / 1,111 | 0,545 |
| 10 | cała sieć | 0,728 / 0,742 | 0,659 | 0,107 / 0,617 | 0,755 |
| 15 | cała sieć | 0,437 / 0,699 | 0,696 | 0,026 / 0,587 | 0,817 |
| 20 | cała sieć | 0,337 / 0,634 | 0,722 | 0,011 / 0,584 | 0,807 |

**Rysunek 1.** Augmentacja v2 na sześciu zdjęciach części uczącej (po jednym z każdej klasy, linie na zmianę, ziarno
2026; identyfikatory w `wyniki_c3_v2_augmentacja.json`, klucz `rysunek_augmentacji`). Kolumny: oryginał, po
normalizacji kartą szarości, cztery augmentacje. Zdjęcia po normalizacji pokazuję w skali karty 118; jasne płytki są na
rysunku przycięte do bieli, ale sieć dostaje je bez przycięcia. Wiersz z odchyłką odcienia ma tylko geometrię i szum,
bez zmiany barwy.

![Augmentacja v2](img/c3_v2_augmentacje.jpg)

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb`; Albumentations dodane do projektu:
`poetry add albumentations`, wersja 2.0.8):

```bash
# 1. uczenie v2 (MPS, ok. 18 min) i drugi przebieg z ziarnem 1 do A5 (tabela 13)
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_augmentacja.trening
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v2_augmentacja.trening --ziarno 1
# 2. próba kodu oceny na walidacji, potem jedyna ocena v2 na test_A i test_B (T1-T7, tabele 2, 3, 5)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v2_augmentacja
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_A --wersja v2_augmentacja
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v2_augmentacja
# 3. walidacja, A0-A6, linie, porównanie z v1, P1-P4, rysunek (tabele 1-12, rysunek 1)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_v2_augmentacja
# 4. zapis w MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v2_augmentacja
# testy kodu
poetry run pytest api/tests/test_wady_v2_augmentacja.py api/tests/test_wady_porownanie.py api/tests/test_wady_kolor.py
```

### Zapytanie: zdjęcia zbioru

`api/api/ai/wady_model/dane.py` (`metadane_zbioru`, `wczytaj_podzial`); zdjęcia czyta adapter
`api/api/adapters/pliki/zdjecia.py`.

```sql
SELECT id_zdjecia, sciezka, etykieta, linia, warunki, id_partii, rodzina_kolekcji, format
FROM metadane_zdjec
WHERE zbior = ?          -- 'trening' (uczenie, walidacja), 'test_A' i 'test_B' (porownanie.py --zbior)
ORDER BY id_zdjecia
```

### Kod: wejście, augmentacja i próbkowanie v2

`kolor.normalizuj_z_zapasem`, `versions/v2_augmentacja/model.py` (`przygotuj`, `na_tensor_z_zapasem`),
`versions/v2_augmentacja/augmentacja.py` i `trening.py`, w skrócie:

```python
norm = round(obraz * 118 / kolor_karty(obraz) / 2)           # karta = 59, bez przycinania jasnych płytek
wejscie = (norm * 2 / 255 − średnia ImageNet) / odchylenie ImageNet

# uczenie, dla każdego wylosowanego zdjęcia:
if rng.random() < 0.8:                                        # podmiana taśmy
    maska = maska_plytki(obraz)["maska"]                      # api/api/ai/wady_model/maska.py, liczona raz
    alfa = GaussianBlur(maska ∪ karta szarości, sigma 0,7)
    norm = alfa · norm + (1 − alfa) · faktura_tasmy(jasna lub ciemna, losowy odcień, ziarno, plamy)
A.Compose([PlanckianJitter("cied", 5000-9000 K, p 0,5), RandomBrightnessContrast(jasność 0, kontrast −0,2…+0,25,
           p 0,5)  # tylko klasy inne niż odchylka_odcienia; „kontrast” w Albumentations to obraz × α
           HorizontalFlip(p 0,5), PochyleniePerspektywy(±5°, ogniskowa 320 px, p 0,5), GaussNoise(0,004-0,016, p 0,5)])
waga zdjęcia = n_klasy / (2 · n_{klasa, światło})            # WeightedRandomSampler, 1 870 losowań na epokę
```

### Kod: sprawdziany i porównanie z v1

`evals/c3_v2_augmentacja.py`: `sprawdzian_a0` (licznik losowań z `artefakty.json`), `walidacja_v2` (A1-A3, A5, A6:
`porownanie.przewidywania` i `porownanie.miary` na 330 zdjęciach walidacji), `sprawdzian_a4` (faktura o przeciwnej
jasności przez maskę płytki, decyzja wada / ok przed i po), `czesc_testowa` (linie: `c3_skrot.miary_linii` na
`predykcje/<wersja>_<zbiór>.csv`; `bootstrap_par`: `porownanie.losowania(n, 2026, 1000)`, te same indeksy dla v1
i v2). T1-T7 liczy `porownanie.py` (`sprawdziany`, `sprawdziany_okresu`).

## Decyzje podjęte bez użytkownika

- **Normalizacja z zapasem zamiast `kolor.normalizuj`.** Zwykła normalizacja przycina Carrarę i Mono Biały spod
  ciepłego światła do bieli (docs/c3_skrot.md, tabela 21), a na nich plama szkliwa i odchyłka odcienia byłyby
  niewidoczne. Nowa funkcja `kolor.normalizuj_z_zapasem` trzyma zdjęcie w połowie skali (uint8, karta = 59), a sieć
  dostaje wartości ×2, czyli skalę „karta = 118” bez przycięcia.
- **Kolejność: normalizacja, potem podmiana taśmy, potem barwa.** Faktura wstawiona przed normalizacją dostałaby
  mnożniki linii i znów zdradzałaby światło. Zmiana barwy przed normalizacją zostałaby przez nią cofnięta.
- **Temperatura barwowa: `PlanckianJitter` w trybie CIE D, 5000-9000 K.** Przy 6500 K mnożniki tego trybu wynoszą
  0,997 (tablica `PLANCKIAN_COEFFS` w Albumentations 2.0.8), a zakres daje R/G 0,854-1,146 i B/G 0,762-1,224, czyli
  więcej niż różnica kart między światłami: karta ma R/G 0,994 i B/G 0,997 pod zimnym światłem, a 1,095 i 0,865 pod
  ciepłym (średnie R, G, B z `wyniki_c3_zbiory.json`, klucz `k4`). **Jasność jako mnożnik** ×0,8-1,25 (w
  Albumentations to `contrast_limit`, bo `brightness_limit` dodaje stałą zamiast mnożyć).
- **Perspektywa ±5° jako własna transformacja Albumentations** (`PochyleniePerspektywy`): obrót kamery wokół osi
  poziomej i pionowej o kąt do 5°, z ogniskową 320 px (przyjętą przeze mnie, bo nie znam obiektywu stacji) i ze
  środkiem kadru w miejscu. Wbudowany `A.Perspective` przesuwa narożniki o ułamek kadru, a nie o kąt.
- **Podmiana taśmy w 80% zdjęć**, żeby model widział też prawdziwe taśmy. Maska płytki bez poszerzenia: przy
  poszerzeniu o 1-3 px wokół płytki zostawał pas prawdziwej taśmy (podgląd w trakcie pracy). Przy krawędzi płytki
  zostaje ok. 1-2 px pierwotnego koloru (krawędź płytki albo taśma), więc podmiana nie usuwa informacji o linii
  całkowicie. Przed skrótem chroni głównie próbkowanie, przy którym linia nie mówi nic o klasie.
- **Maskę płytki przeniosłem z `evals/c3_skrot.py` do `ai/wady_model/maska.py`**, bo wersja modelu nie powinna zależeć
  od skryptu raportu. Wyniki `c3_skrot.py` i `c3_normalizacja.py` po przeniesieniu są identyczne (sumy MD5 plików
  wyników przed i po).
- **Na test_A i test_B oceniłem tylko v2** (`--wersja v2_augmentacja`); v1 ma już wyniki na obu zbiorach.
- **Wersją jest model z ziarnem 0**, tak jak zapisałem przed uczeniem. Model z ziarnem 1 (lepszy na walidacji) służy
  tylko sprawdzianowi A5 i nie był oceniany na testach. Wybór lepszego ziarna po walidacji i jego ocena na testach to
  byłaby nowa wersja.
- **A4 to sprawdzian na przerobionych zdjęciach** z tego samego generatora faktur co augmentacja, więc pokazuje, że
  v2 nie czyta jasności taśmy, a nie że uogólnia na nieznane tło.
- **Do `evals/porownanie.md` trafiają trzy wiersze v2**: walidacja, test_A, test_B, bo to trzy różne zbiory oceny.

## Pytania

- Do Grzegorza Lisa: co jest ważniejsze na sortowni: nie przepuścić pęknięcia i odprysku (v2: 85-94% na testach,
  v1: 64-91%) czy wychwycić odchyłkę odcienia i wypaczenie (v2 prawie nigdy)? I jakie są koszty obu błędów (pytanie
  z wcześniejszych raportów wciąż otwarte)?
- Do prowadzącego: czy w v3 zostawić normalizację, podmianę taśmy i próbkowanie, a zrezygnować ze zmiany barwy
  i jasności (albo dać ją tylko całemu zdjęciu razem z kartą, w zakresie mniejszym niż typowa odchyłka)? Wyniki v2
  sugerują, że to właśnie ta augmentacja odebrała modelowi odchyłkę odcienia, ale tego nie sprawdziłem.
- Do prowadzącego: czy osobną drogą dla odchyłki odcienia ma być pomiar ΔE płytki od wzorca kolekcji po normalizacji
  (docs/c3_skrot.md, N5: AUC 0,716 w linii 1 i 0,862 w liniach 2-3) zamiast sieci?
- Do prowadzącego: v2 z ziarnem 1 i ziarnem 0 różnią się na walidacji o 0,094 macro-F1 (A5). Czy w następnej wersji
  uczyć kilka ziaren i uśredniać ich p (zespół modeli), żeby wynik nie zależał od losowania?
