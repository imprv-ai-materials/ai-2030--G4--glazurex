# C3: Active learning Wad płytek: stanowisko oceny w Label Studio, wybór po entropii i kontrola losowa

Data raportu: 2026-12-10 · Wersje: Wady płytek v3 (`api/api/ai/wady_model/versions/v3_aktywne_uczenie`, wybór po
entropii) i Wady płytek v3, kontrola losowa (`versions/v3_kontrola_losowa`), każda z ziarnem 0 i 1, start od Wad
płytek v2 (`v2_augmentacja`) z tym samym ziarnem; każdy model oceniony raz na test_B · Stan danych: eksport
z 2026-09-30

## Wnioski

Trzy rundy active learningu dały na test_B (linie 2 i 3, wrzesień 2026) takie samo macro-F1 jak trzy rundy po 100
losowych zdjęć (0,652 wobec 0,653 średnio z dwóch ziaren) i nawet trochę mniej wad nazwanych wadą (56,2% wobec 58,0%),
więc A1 i A2 obaliły „wybór po entropii jest lepszy”; w każdej rundzie 100 zdjęć puli, przy których model był
najmniej pewny, oceniała Halina Mazur w Label Studio, a potem model się douczał. Oba przepisy poprawiły v2 o 0,037
macro-F1 (B1 i B2 nie obaliły), ale tego zysku nie da się przypisać ocenom Haliny, bo oba dołożyły też 9 epok uczenia,
a to, które zdjęcia oceniała, nie zmieniło wyniku. Wybór po entropii zmienił za to rodzaj błędów: model prawie nie
odsyła dobrych płytek do kontrolera (0,3% wobec 7,0% w kontroli i 3,2% w v2) i nazywa wadą 90,4% pęknięć i odprysków
wobec 84,2% w kontroli, ale te dwa sprawdziany (P1, P2) dopisałem po wynikach, więc są słabsze. Halina nazwała dobrymi
płytkami 273-281 z 300 zdjęć w każdym przebiegu, także w tych wybranych po entropii (tabela 6), więc przy 300 ocenach
na przebieg wybór po entropii nie oszczędza jej pracy względem losowania. Dla Glazurexu znaczy to, że stanowisko oceny
i pętla działają (1 200 zadań z podpowiedzią modelu, oceny wracają do douczania), ale żadna wersja v3 nie awansuje
(`current.yaml` zostaje `null`), bo odchyłki odcienia i wypaczenia nadal prawie nie są rozpoznawane (czułość
0,025-0,233).

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_aktywne_uczenie.py` (wyniki: `wyniki_c3_aktywne_uczenie.json`,
tabele w tej samej postaci co niżej: `tabele_c3_aktywne_uczenie.md`) i z `porownanie.py` (jedyna ocena każdego
modelu na test_B: `wyniki_porownanie.json`, `porownanie.md`, przewidywania `predykcje/<model>_test_B.csv`); ścieżki
względem `api/api/ai/wady_model/evals/`. Przebieg rund (wybrane zdjęcia, oceny z Label Studio, walidacja po
douczaniu) zapisała pętla w `jakosc_operacje.duckdb`, a douczanie w `artefakty.json` modeli rund.

**Co zbudowałem.**
- **Stanowisko oceny**: Label Studio 1.23.0 w Dockerze (`dev/label_studio/compose.yaml`, http://localhost:8103,
  `poetry run pypyr start_label_studio`), projekt „Wady płytek” (`jakosc_bc/stanowisko_oceny.py`).
  - Odpowiedzi: `ok`, pięć wad z instrukcji, „inna wada (spoza instrukcji)” i „nie wiem”. Na ekranie są polskie
    nazwy, a w wyniku zostaje kod, ten sam co w modelu.
  - Podgląd predykcji: zadanie ma predykcję Label Studio (klasa modelu i jej p, widoczne w tabeli zadań i w panelu
    predykcji) i tekst z p trzech najbardziej prawdopodobnych klas oraz entropią. Predykcja nie wypełnia odpowiedzi
    za oceniającego.
  - Zdjęcia puli kontener widzi tylko do odczytu. Halina ma w Label Studio własne konto.
- **Pętla** (`jakosc_bc/aktywne_uczenie.py`). Przebieg to strategia × ziarno, po 3 rundy. Runda r wygląda tak:
  1. Model po rundzie r − 1 (w rundzie 1: v2 z tym ziarnem) ocenia całą pulę, 6 000 zdjęć.
  2. Pętla wybiera 100 zdjęć: o najwyższej entropii albo losowe.
  3. Zakłada dla nich zadania w Label Studio.
  4. Halina ocenia zadania w Label Studio. W tej symulacji jej odpowiedzi z `oceny_haliny_pula` wpisuje
     `symulacja_haliny.py`, tylko dla zdjęć tej rundy, jako jej anotacje.
  5. Pętla odczytuje oceny z Label Studio.
  6. Douczanie w osobnym procesie (`versions/v3_aktywne_uczenie/trening.py`, wspólne dla obu wersji).
- **Douczanie**: start od modelu poprzedniej rundy, 3 epoki całej sieci (lr 0,0001) na części uczącej treningu
  (1 870 zdjęć) i wszystkich zdjęciach puli ocenionych dotąd w tym przebiegu, z augmentacją i próbkowaniem v2.
  Odpowiedzi „inna wada” i „nie wiem” nie uczą modelu.
- **Kontrola losowa** różni się tylko wyborem zdjęć, więc różnica v3 − kontrola mierzy sam wybór po entropii.

**Jak liczę.** **Entropia** p sześciu klas: 0, gdy model jest pewny; ln 6 ≈ 1,79, gdy daje każdej klasie po równo.
Miary na test_B jak w docs/c3_skrot.md:
- **macro-F1**: średnia F1 sześciu klas;
- **wady nazwane wadą**: zdjęcia dowolnej wady, którym model dał dowolną wadę;
- **pęknięcia i odpryski nazwane wadą**: recall wad krytycznych;
- **dobre płytki do kontrolera**: płytki `ok` nazwane wadą.

**Jeden trening to jedno losowanie.** Dla każdego przepisu (v3, kontrola, v2) podaję średnią z dwóch ziaren. Różnica
dwóch przepisów liczy się jako przewaga dopiero wtedy, gdy jest większa niż rozrzut ziaren, czyli różnica między
dwoma treningami tego samego przepisu. Dodatkowo musi przejść bootstrap par po zdjęciach test_B w każdej parze ziaren
(1000 losowań, ziarno 2026, te same losowania dla obu modeli).

**Jak użyłem zbiorów testowych.**
- Ocenę zrobiłem tak jak przy v2:
  - najpierw cały kod oceny przeszedł próbę na walidacji (`porownanie.py --proba`);
  - potem jedno uruchomienie `--zbior test_B` oceniło tylko cztery nowe modele;
  - wcześniejsze wyniki test_A i test_B w pliku wyników są bez zmian (porównanie pliku sprzed i po ocenie).
- Na teście niczego nie stroiłem. Epoki, lr i liczba rund są ustalone przed pierwszym uruchomieniem
  (`trening.py`).
- **Partie test_B poza wyborem.** Wszystkie 176 partii test_B mają też zdjęcia w puli: 1 261 zdjęć, wszystkie
  z linii 2 i 3, z końca sierpnia i z września. Douczanie na tych samych partiach zawyżyłoby wynik na test_B, więc
  model ocenia całą pulę, ale do oceny wybieram tylko spośród 4 739 zdjęć spoza tych partii (tabela 7).

### Tabela 1. Sprawdziany

A1-Z1 zapisałem w opisie `c3_aktywne_uczenie.py` przed pierwszym uruchomieniem pętli, czyli przed jakąkolwiek oceną
Haliny, walidacją modeli rund i oceną na test_B. P1 i P2 dopisałem po wynikach A1-Z1, więc są słabsze. Werdykty
liczy kod (`sprawdziany` w `wyniki_c3_aktywne_uczenie.json`). AL to v3, K kontrola losowa, V2 punkt startu.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| A1 | AL daje wyższe macro-F1 na test_B niż K | średnia z dwóch ziaren AL − K, rozrzut ziaren, bootstrap par w każdym ziarnie | średnia różnica ≤ rozrzut ziaren albo w którejkolwiek parze > 5% losowań ≤ 0 | 0,652 wobec 0,653: −0,001; rozrzut 0,025; ziarno 0: −0,008 (68,1% losowań ≤ 0), ziarno 1: +0,006 (36,8%) | obalił |
| A2 | AL nazywa wadą więcej wad niż K | jak A1 | jak A1 | 56,2% wobec 58,0%: −1,8 pp; rozrzut 2,0 pp; ziarno 0: −2,3 pp (91,1%), ziarno 1: −1,3 pp (80,8%) | obalił |
| A3 | AL nie odsyła więcej dobrych płytek do kontrolera niż K | średnia z dwóch ziaren AL − K | wzrost o > 5 pp | −6,7 pp | nie obalił |
| B1 | Douczanie na zdjęciach wybranych po entropii poprawia v2 | jak A1 dla AL − V2 | jak A1 | 0,652 wobec 0,615: +0,037; rozrzut 0,011; ziarno 0: +0,039 (1,4% losowań ≤ 0), ziarno 1: +0,034 (2,0%) | nie obalił |
| B2 | Douczanie na losowych zdjęciach poprawia v2 | jak A1 dla K − V2 | jak A1 | 0,653 wobec 0,615: +0,037; rozrzut 0,025; ziarno 0: +0,046 (0,5%), ziarno 1: +0,028 (3,7%) | nie obalił |
| H1 | Zdjęcia wybrane po entropii są trudniejsze też dla Haliny (więcej „nie wiem” i „inna wada”) | odsetek takich odpowiedzi w 300 ocenach przebiegu, AL − K | różnica ≤ rozrzut ziaren | AL 4,3% i 2,3%, K 3,0% i 3,0%: +0,3 pp; rozrzut 2,0 pp | obalił |
| W1 | Douczanie nie psuje walidacji (85% wad z linii 1) | macro-F1 walidacji modelu wersji wobec V2 tego samego ziarna (CPU, `porownanie.py`) | spadek > 0,05 w którymkolwiek przebiegu | wszystkie cztery modele lepsze od v2: o 0,090 i 0,074 (AL), 0,107 i 0,009 (K) | nie obalił |
| Z1 AL | Wynik AL nie zależy od ziarna | \|AL_0 − AL_1\| macro-F1 na test_B | > 0,05 | 0,657 i 0,646: 0,011 | nie obalił |
| Z1 K | Wynik K nie zależy od ziarna | \|K_0 − K_1\| | > 0,05 | 0,665 i 0,640: 0,025 | nie obalił |
| P1 (po wynikach) | AL nazywa wadą więcej pęknięć i odprysków niż K | jak A1 | jak A1 | 90,4% wobec 84,2%: +6,3 pp; rozrzut 3,3 pp; ziarno 0: +5,8 pp (1,0%), ziarno 1: +6,7 pp (0,7%) | nie obalił |
| P2 (po wynikach) | AL odsyła do kontrolera mniej dobrych płytek niż K | jak A1 dla K − AL | jak A1 | 7,0% wobec 0,3%: +6,7 pp; rozrzut 1,3 pp; ziarno 0: +5,7 pp (0,0%), ziarno 1: +7,7 pp (0,0%) | nie obalił |
| T2 | Walidacja przewiduje wynik testu (`porownanie.py`) | macro-F1 test_B wobec walidacji | różnica > 0,10 | AL: −0,154 i −0,244; K: −0,163 i −0,185 | obalił (wszystkie cztery) |
| – | Wynik B1 i B2 to zasługa ocen, a nie dodatkowych epok | brak: potrzebny przebieg z 9 epokami bez nowych ocen | – | – | niesprawdzony |
| – | Przewagi AL nie ma, bo wybór po entropii trafia w linię 1 i w dobre płytki | brak sprawdzianu (tabela 5 to tylko opis) | – | – | niesprawdzony |

Co z tego wynika:
- W A1 i A2 różnica między przepisami jest mniejsza niż różnica między dwoma treningami tego samego przepisu. Bootstrap
  w każdym ziarnie też jej nie potwierdza.
- B1 i B2 mówią tylko, że v3 i kontrola są lepsze od v2. Nie mówią, że dzięki ocenom.
- W1 „nie obalił”, bo walidacja we wszystkich czterech modelach wzrosła, a nie spadła. Walidacja nadal przecenia
  wynik na liniach 2 i 3 (T2).

### Tabela 2. Przepisy na test_B: średnio z dwóch ziaren (w nawiasie ziarno 0; ziarno 1)

| Przepis | Macro-F1 | Wady nazwane wadą | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 walidacji |
|---|---|---|---|---|---|
| v3: active learning (entropia) | 0,652 (0,657; 0,646) | 56,2% (56,7%; 55,7%) | 90,4% (91,7%; 89,2%) | 0,3% (0,7%; 0,0%) | 0,851 (0,812; 0,890) |
| v3, kontrola losowa | 0,653 (0,665; 0,640) | 58,0% (59,0%; 57,0%) | 84,2% (85,8%; 82,5%) | 7,0% (6,3%; 7,7%) | 0,827 (0,828; 0,825) |
| v2 (punkt startu) | 0,615 (0,619; 0,612) | 53,3% (53,0%; 53,7%) | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 0,769 (0,722; 0,816) |

### Tabela 3. Czułość klas na test_B (średnio z dwóch ziaren)

| Przepis | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| v3: active learning (entropia) | 0,997 | 0,892 | 0,908 | 0,800 | 0,025 | 0,158 |
| v3, kontrola losowa | 0,930 | 0,767 | 0,867 | 0,833 | 0,075 | 0,233 |
| v2 (punkt startu) | 0,968 | 0,817 | 0,875 | 0,767 | 0,042 | 0,092 |

### Tabela 4. Każdy model osobno na test_B

| Model | Wady nazwane wadą | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 | Macro-F1 walidacji |
|---|---|---|---|---|---|
| v3_aktywne_uczenie | 170 z 300 (56,7%) | 110 z 120 (91,7%) | 2 z 300 (0,7%) | 0,657 | 0,812 |
| v3_aktywne_uczenie_ziarno_1 | 167 z 300 (55,7%) | 107 z 120 (89,2%) | 0 z 300 (0,0%) | 0,646 | 0,890 |
| v3_kontrola_losowa | 177 z 300 (59,0%) | 103 z 120 (85,8%) | 19 z 300 (6,3%) | 0,665 | 0,828 |
| v3_kontrola_losowa_ziarno_1 | 171 z 300 (57,0%) | 99 z 120 (82,5%) | 23 z 300 (7,7%) | 0,640 | 0,825 |
| v2_augmentacja | 159 z 300 (53,0%) | 102 z 120 (85,0%) | 10 z 300 (3,3%) | 0,619 | 0,722 |
| v2_augmentacja_ziarno_1 | 161 z 300 (53,7%) | 104 z 120 (86,7%) | 9 z 300 (3,0%) | 0,612 | 0,816 |

Przedziały 95% dla każdego modelu: `porownanie.md`.

### Tabela 5. Rundy: wybrane zdjęcia, oceny Haliny z Label Studio i walidacja po douczaniu

„Entropia wybranych; puli”: średnia entropia 100 wybranych zdjęć i całej puli 6 000 zdjęć (model rundy). „Podpowiedź
= ocena”: odsetek zdjęć, w których klasa z podpowiedzi modelu zgadza się z oceną Haliny. Walidacja przed i po
douczaniu w rundzie liczona przy douczaniu (MPS).

| Przebieg | Runda | Linia 1 | Z pojemnika | Entropia wybranych; puli | Oceny z klasą (ok / wady) | inna_wada; nie_wiem | Podpowiedź = ocena | Zdjęcia puli w douczaniu | Macro-F1 walidacji przed → po |
|---|---|---|---|---|---|---|---|---|---|
| entropia_ziarno_0 | 1 | 86 | 53 | 1,04; 0,21 | 89 / 7 | 2; 2 | 60,0% | 96 | 0,722 → 0,777 |
| entropia_ziarno_0 | 2 | 99 | 44 | 1,00; 0,17 | 92 / 3 | 0; 5 | 57,0% | 191 | 0,777 → 0,805 |
| entropia_ziarno_0 | 3 | 25 | 48 | 0,93; 0,20 | 92 / 4 | 1; 3 | 63,0% | 287 | 0,805 → 0,812 |
| entropia_ziarno_1 | 1 | 85 | 46 | 1,20; 0,27 | 96 / 1 | 0; 3 | 64,0% | 97 | 0,816 → 0,826 |
| entropia_ziarno_1 | 2 | 98 | 43 | 1,19; 0,26 | 96 / 2 | 0; 2 | 52,0% | 195 | 0,826 → 0,799 |
| entropia_ziarno_1 | 3 | 60 | 48 | 0,79; 0,10 | 89 / 9 | 0; 2 | 69,0% | 293 | 0,799 → 0,890 |
| losowo_ziarno_0 | 1 | 41 | 56 | 0,24; 0,21 | 93 / 7 | 0; 0 | 93,0% | 100 | 0,722 → 0,775 |
| losowo_ziarno_0 | 2 | 41 | 45 | 0,26; 0,21 | 95 / 2 | 0; 3 | 85,0% | 197 | 0,775 → 0,780 |
| losowo_ziarno_0 | 3 | 43 | 54 | 0,24; 0,19 | 90 / 4 | 1; 5 | 86,0% | 291 | 0,780 → 0,828 |
| losowo_ziarno_1 | 1 | 37 | 51 | 0,30; 0,27 | 95 / 2 | 2; 1 | 92,0% | 97 | 0,816 → 0,817 |
| losowo_ziarno_1 | 2 | 37 | 62 | 0,28; 0,28 | 96 / 1 | 1; 2 | 90,0% | 194 | 0,817 → 0,825 |
| losowo_ziarno_1 | 3 | 40 | 54 | 0,20; 0,16 | 90 / 7 | 0; 3 | 90,0% | 291 | 0,825 → 0,825 |

Wybór po entropii bierze zdjęcia, przy których model się waha: średnia entropia wybranych to 0,79-1,20, a całej
puli 0,10-0,28.
W rundach 1 i 2 są to prawie wyłącznie zdjęcia z linii 1 (85-99 ze 100), choć linia 1 to 1 972 z 4 739 kandydatów
(tabela 7). Podpowiedź modelu zgadza się z oceną Haliny w 52-69% zdjęć wybranych po entropii i w 85-93% losowych.

### Tabela 6. Oceny Haliny w przebiegach (300 zdjęć każdy, odczytane z Label Studio)

| Przebieg | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie | inna_wada | nie_wiem |
|---|---|---|---|---|---|---|---|---|
| entropia_ziarno_0 | 273 | 5 | 0 | 0 | 4 | 5 | 3 | 10 |
| entropia_ziarno_1 | 281 | 2 | 3 | 3 | 2 | 2 | 0 | 7 |
| losowo_ziarno_0 | 278 | 2 | 1 | 3 | 5 | 2 | 1 | 8 |
| losowo_ziarno_1 | 281 | 4 | 1 | 1 | 3 | 1 | 3 | 6 |

Oceny Haliny mają pomyłki (data/README.md), a pula nie ma etykiet, więc ich trafności nie da się tu policzyć.
Oba przepisy uczą się więc na jej ocenach z pomyłkami w tym samym stopniu.

### Tabela 7. Kontrole techniczne, nakładanie się wyborów i stan Label Studio

| Kontrola | Wynik |
|---|---|
| pula: zdjęcia; z partii test_B; kandydaci do wyboru (w tym z linii 1) | 6 000; 1 261; 4 739 (1 972) |
| wybrane zdjęcia z partii test_B (wszystkie przebiegi) | 0 |
| entropia_ziarno_0: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| entropia_ziarno_1: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| losowo_ziarno_0: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| losowo_ziarno_1: różne zdjęcia; oceny z Label Studio; model wersji = model rundy 3 | 300; 300; tak |
| wspólne zdjęcia: AL ziarno 0 i 1 | 50 |
| wspólne zdjęcia: K ziarno 0 i 1 | 24 |
| wspólne zdjęcia: AL i K, ziarno 0 | 27 |
| wspólne zdjęcia: AL i K, ziarno 1 | 14 |
| Label Studio, projekt „Wady płytek”: zadania; z oceną; z predykcją modelu; oceniła Halina (konto 2) | 1 200; 1 200; 1 200; 1 200 |

Ostatni wiersz pochodzi z API Label Studio (kod niżej, „Stan Label Studio”), pozostałe z `c3_aktywne_uczenie.py`.
Ekranu oceny nie sprawdzałem wzrokowo. Sprawdziłem przez API, że projekt przyjął konfigurację, zadania mają
predykcje i tekst podpowiedzi, a zdjęcia puli są serwowane (HTTP 200 z tokenem, 401 bez niego).

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb`, Docker, `.env` z `LABEL_STUDIO_*`):

```bash
# 1. Label Studio i projekt „Wady płytek” (konto Haliny, magazyn zdjęć puli)
poetry run pypyr start_label_studio
# 2. pętla: 4 przebiegi × 3 rundy (MPS); wznawia przerwany przebieg; --stan pokazuje rundy
PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie --wszystkie --symulacja-haliny
# 3. próba kodu oceny na walidacji, potem jedyna ocena czterech modeli na test_B (CPU)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v3_aktywne_uczenie \
    --wersja v3_kontrola_losowa --wersja v3_aktywne_uczenie_ziarno_1 --wersja v3_kontrola_losowa_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v3_aktywne_uczenie \
    --wersja v3_kontrola_losowa --wersja v3_aktywne_uczenie_ziarno_1 --wersja v3_kontrola_losowa_ziarno_1
# 4. sprawdziany i tabele 1-7 (bez zdjęć testowych)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_aktywne_uczenie
# 5. MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v3_aktywne_uczenie \
    --wersja v3_kontrola_losowa
# testy
poetry run pytest api/tests/test_jakosc_aktywne_uczenie.py
```

### Zapytanie: pula i partie test_B (tabela 7, wybór kandydatów)

`jakosc_bc/aktywne_uczenie.py` (`pula`) i `c3_aktywne_uczenie.py` (`dane_rund`):

```sql
SELECT id_zdjecia, sciezka, linia, strumien, id_partii,
       id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_B') AS partia_test_b
FROM metadane_zdjec WHERE zbior = 'pula' ORDER BY id_zdjecia
-- kandydaci rundy: NOT partia_test_b i id_zdjecia spoza al_wybrane tego przebiegu
```

### Zapytanie: oceny Haliny tylko dla zdjęć rundy (symulacja oceniającej)

`jakosc_bc/symulacja_haliny.py` (`oceny_haliny`; lista to zdjęcia zadań rundy bez oceny, najwyżej 100):

```sql
SELECT id_zdjecia, etykieta_haliny
FROM zamkniete.oceny_haliny_pula
WHERE list_contains(?, id_zdjecia)      -- ? = id zdjęć wybranych w bieżącej rundzie
```

Odpowiedź trafia do Label Studio jako anotacja konta Haliny (`POST /api/tasks/{id}/annotations`, `completed_by`), a
pętla czyta oceny z Label Studio (`GET /api/tasks?project=…&fields=all`), nie z tego zapytania.

### Kod: wybór, douczanie i tabele rund (tabele 5-7)

```python
entropia = -(p * log(p)).sum(1)                                   # aktywne_uczenie.entropia, p z modelu rundy
entropia: kandydaci.sort_values(["entropia", "id_zdjecia"], ascending=[False, True]).head(100)
losowo:   default_rng([2026, ziarno, runda]).choice(len(kandydaci), 100, replace=False)
douczanie (trening.doucz): dane = część ucząca (1 870) + oceny z rund 1..r z klasą z KLASY;
          WeightedRandomSampler(wagi_probkowania v2), augmentacja v2, AdamW lr 1e-4, 3 epoki, ziarno 1000·ziarno+runda
```

Tabele 5 i 6 liczy `opis_rund` z tabel `al_wybrane`, `al_anotacje`, `al_oceny_puli` i `al_rundy`
w `jakosc_operacje.duckdb`. Klasa podpowiedzi to klasa o najwyższym p w `al_oceny_puli`.

### Kod: sprawdziany (tabela 1) i tabele 2-4

`c3_aktywne_uczenie.py`, `porownanie_przepisow(pred, a, b, miara)`: wartości miary dla obu ziaren obu przepisów
z `predykcje/<model>_test_B.csv`; rozrzut ziaren = max(|a_0 − a_1|, |b_0 − b_1|); bootstrap par
`porownanie.losowania(600, 2026, 1000)` w każdym ziarnie; werdykt „obalił”, gdy średnia różnica ≤ rozrzut albo
w którejkolwiek parze ponad 5% losowań ≤ 0. H1 z `al_anotacje`, W1 z `wyniki_porownanie.json` (klucz `walidacja`).

### Stan Label Studio (tabela 7, ostatni wiersz)

```python
klient = KlientLabelStudio(); numery = stanowisko_oceny.przygotuj(klient)
zadania = klient.zadania(numery["projekt"])
len(zadania); sum(werdykt(z) is not None for z in zadania); sum(bool(z["predictions"]) for z in zadania)
Counter(werdykt(z)["anotator"] for z in zadania)      # {'2': 1200}, numer konta Haliny = numery["halina"]
```

## Decyzje podjęte bez użytkownika

- **Zdjęcia z partii test_B nie idą do oceny.** Wszystkie 176 partii test_B mają zdjęcia w puli (1 261), więc
  douczanie na nich zawyżyłoby ocenę na test_B. W docs/c3_zbiory.md (Z8) wspólne partie już raz okazały się
  problemem. Model ocenia całą pulę 6 000 zdjęć, jak w zadaniu, ale wybiera spośród 4 739.
- **Kontrola losowa w trzech rundach po 100**, a nie 300 zdjęć naraz. Ten sam harmonogram douczania (trzy razy po
  3 epoki) sprawia, że różnica mierzy tylko wybór zdjęć.
- **Douczanie: start od modelu poprzedniej rundy, 3 epoki całej sieci, lr 0,0001.** Dane to część ucząca treningu
  i wszystkie dotąd ocenione zdjęcia puli, z augmentacją i próbkowaniem v2. Bez części uczącej model douczany na
  kilkudziesięciu nowych zdjęciach mógłby zapomnieć resztę. Epok i lr nie stroiłem.
- **„Inna wada” i „nie wiem” nie uczą modelu**, bo kontrakt (`base.py`) nie ma takich klas. Zostają w Label Studio
  i w bazie operacyjnej.
- **Halina ocenia w Label Studio jako osobne konto**, a pętla czyta oceny z Label Studio, a nie z pliku symulacji.
  Bez `--symulacja-haliny` ta sama pętla czeka na oceny ludzi. Oceny Haliny czytam z `zamkniete.oceny_haliny_pula`
  w bazie, czyli z kopii pliku `data/symulacja_anotatora/oceny_haliny_pula.parquet`, filtrem po id w zapytaniu.
- **Jeden projekt „Wady płytek” na wszystkie przebiegi.** Zadanie ma pola `przebieg` i `runda`, po których można
  filtrować w Label Studio. Zdjęcie wybrane w dwóch przebiegach ma dwa zadania. Halina daje w obu tę samą
  odpowiedź, bo symulacja jest stała.
- **Label Studio przez REST z biblioteki standardowej, bez SDK**: potrzebnych jest kilka punktów API, a SDK zmienia
  interfejs między wersjami serwera. Context7 nie miał uprawnień, więc API sprawdziłem na działającym kontenerze.
  Wersja 1.23.0 domyślnie wyłącza stałe tokeny, więc compose je włącza.
- **Nowe pliki operacyjne**: baza `jakosc_operacje.duckdb` (poza gitem, wzorem `ryzyko_operacje.duckdb`), bo ocen
  z Label Studio nie da się odtworzyć z `data/`. Konto i token Label Studio dopisałem do `.env`.
- **Sprawdziany P1 i P2 dopisałem po wynikach.** Bez nich raport nie pokazywałby jedynej różnicy, jaką dał wybór po
  entropii. Są oznaczone jako słabsze.
- **Ocena tylko na test_B, jak w zadaniu.** Test_A, czyli linii 1, nie otwierałem.
- **Wiersze w `evals/porownanie.md`**: v3 i kontrola, każda na walidacji i na test_B, z obydwoma ziarnami w wierszu,
  jak warianty ablacji.
- **Stronicowanie zadań**: pierwszy przebieg pętli przerwał się w rundzie 2 kontroli losowej z ziarnem 0. Przy 500
  zadaniach w projekcie Label Studio odpowiada 404 na pytanie o następną stronę. Poprawiłem klienta (koniec według
  pola `total`, test w `test_jakosc_aktywne_uczenie.py`) i wznowiłem pętlę. Zadania tej rundy były już zapisane, więc
  nie powstały drugi raz.

## Pytania

- Do Grzegorza Lisa: czy ważniejsze jest wyłapanie pęknięć i odprysków przy prawie zerowych odesłaniach dobrych płytek
  (profil v3) czy wyłapanie większej liczby wad w ogóle (kontrola)? Bez kosztów obu błędów (`jakosc_bc/zalozenia.yaml`
  jest pusty) nie da się wybrać między nimi ani ustawić progu.
- Do prowadzącego: czy sprawdzić, skąd zysk B1 i B2? Wystarczy przebieg z 9 dodatkowymi epokami bez nowych ocen. Jeśli
  da ten sam wynik, oceny Haliny w tej ilości nic nie wnoszą.
- Do prowadzącego: czy następna pętla ma brać pod uwagę linię i strumień (np. entropia osobno w linii 1 i w liniach
  2-3) albo częściej wybierać z pojemnika „do decyzji”? Wybór po entropii trafiał głównie w linię 1, a test_B to
  linie 2 i 3.
- Do prowadzącego: czy dopuścić do oceny zdjęcia z partii test_B, gdy test_B zastąpi zbiór z późniejszych partii?
- Do Haliny Mazur (przez kierownika jakości): przy zdjęciach wybranych po entropii podpowiedź modelu zgadzała się z jej
  oceną tylko w 52-69% przypadków. Czy na prawdziwym stanowisku podpowiedź ma być widoczna przed oceną, czy dopiero po
  niej, żeby nie sugerowała odpowiedzi?
