# C2: Nadużycia v3, LightGBM: symulacja wdrożenia 2026-01-01 i ocena „na wczoraj”

Data raportu: 2026-12-08 · Wersja: Nadużycia v3, LightGBM (`versions/v3_lgbm`, wariant z próbkowaniem uczciwych
zdarzeń; trzy wiersze w `evals/porownanie.md`, przebieg `v3_lgbm` w MLflow `fraud`) · Stan danych: eksport
z 2026-09-30

## Wnioski

Model LightGBM nauczony tak, jakby był 1 stycznia 2026 (zdarzenia do 2025-06-30, tylko etykiety, które dotarły przed
tym dniem), łapie w Q1 2026 w 100 zdarzeniach dziennie 145 z 225 nadużyć (precyzja 1,61%, 94,1% wartości nadużyć),
wobec 125,5 w kolejce z samej kwoty, 82 w najlepszej dotychczasowej wersji (v2, autoenkoder) i 41,86 w RULES-22.
Sprawdziany L0-L6 nie obaliły tego wyniku, w tym niezależność od ziarna (85,35-86,12% wspólnych zdarzeń w kolejce),
a kalibracja prawdopodobieństw przeszła na samej granicy (145 złapanych przy przedziale 144,63-191,46, model trochę
zawyża szanse); z dwóch sposobów wyrównania klas wygrało próbkowanie 20 uczciwych zdarzeń na każde nadużycie, wybrane
przed testem na okresie kalibracji (176 wobec 157 złapanych z 233), a na teście różnica się utrzymała (145 wobec 111).
Słabym miejscem są operacje punktowe: uczenie miało tylko 12 takich etykiet, więc v3 łapie 32 z 90 nadużyć
punktowych, mniej niż kolejka kwoty (40,5). Celowy błąd, czyli ocena tego samego modelu na wrześniu 2026 z etykietami
z eksportu, daje precyzję 0,60% zamiast 1,61% i zawyżony recall 75,0% zamiast 64,4%, bo etykiety jeszcze nie doszły:
ten sam błąd powtórzony na marcu 2026 obniżył precyzję z 1,81% do 0,81%, a korekta krzywymi dojrzałości przywróciła
1,52% (L5 i L6 nie obaliły). Dla Glazurexu v3 to pierwsza wersja lepsza od zwykłego sortowania po kwocie i kandydat do
wdrożenia (decyzja o awansie należy do prowadzącego, a przed nią trzeba poprawić operacje punktowe), a żadnej wersji
nie wolno oceniać na ostatnich miesiącach przed dniem eksportu.

## Tabele

**Jak liczę.**

- **Dzień wdrożenia T = 2026-01-01.** Symulacja odtwarza to, co zespół ryzyka wiedziałby tego dnia. Wszystkie okresy
  liczę w czasie lokalnym (`timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')`), a cechy biorę z tabeli
  `cechy_zdarzen` (`docs/c2_cechy.md`), w której każda cecha powstaje tylko z danych sprzed zdarzenia.
- **Uczenie**: zdarzenia 2024-01-01 – 2025-06-30. Nadużyciem jest zdarzenie z etykietą, której `data_etykiety` jest
  wcześniejsza niż T. Etykiet późniejszych model nie widzi, choć dziś są w danych.
- **Kalibracja**: zdarzenia 2025-07-01 – 2025-09-30, z etykietami też tylko sprzed T. Na tym okresie wybieram wariant
  i kalibruję prawdopodobieństwa; drzewa się na nim nie uczą.
- **Embargo**: Q4 2025 (2025-10-01 – 2025-12-31) nie jest używany do niczego. W dniu T etykiety tych zdarzeń dopiero
  dochodzą (`docs/c2_dojrzalosc.md`).
- **Test**: Q1 2026 z etykietami z eksportu. Służy tylko do oceny i jest tym samym zbiorem co we wszystkich wierszach
  Nadużyć w `evals/porownanie.md`.
- **Model**: jeden LightGBM dla wszystkich typów zdarzeń. Dostaje 18 cech: typ, rodzaj zdarzenia i metodę płatności
  jako kategorie, resztę liczbowo, a braki zostają brakami. Nie dostaje daty, tylko godzinę. Parametry ustaliłem przed
  pierwszym uczeniem i niczego nie stroiłem: 400 drzew, tempo 0,03, 15 liści, co najmniej 50 zdarzeń w liściu, 80%
  wierszy i cech na drzewo, tryb deterministyczny, ziarno 0.
- **Dwa sposoby wyrównania klas**, bo nadużycia to ok. 0,2% zdarzeń:
  - *wagi klas*: wszystkie zdarzenia, a nadużycie liczy się tyle razy, ile jest uczciwych zdarzeń na jedno nadużycie;
  - *próbkowanie uczciwych*: wszystkie nadużycia i 20 losowych uczciwych zdarzeń na każde nadużycie.

  Regułę wyboru zapisałem przed uczeniem: wygrywa wariant z większą liczbą złapanych na kalibracji, a przy różnicy
  mniejszej niż 2 nadużycia ten z wyższym recall ważonym wartością.
- **Kalibracja Platta**: przelicza wynik modelu na prawdopodobieństwo nadużycia, ustawione na okresie kalibracji. Nie
  zmienia kolejności zdarzeń, tylko skalę.
- **Top 100 dziennie**: miara z `evals/porownanie.py`. Każdego dnia 100 zdarzeń o najwyższym priorytecie trafia do
  4 analityków. Złapane to nadużycia z etykietą wśród wybranych, a precyzja to złapane podzielone przez wybrane.
- **Kolejka z samej kwoty** (linia bazowa z polecenia): każdego dnia 100 zdarzeń o najwyższej kwocie względem swojego
  typu, czyli o najwyższym percentylu kwoty wśród zdarzeń uczących tego samego typu.
- **„Ewaluacja na wczoraj” (celowy błąd)**: ten sam model oceniony na wrześniu 2026 z etykietami z eksportu. Zdarzenia
  z września miały na etykietę najwyżej 29 dni, a połowa chargebacków przychodzi po 59 dniach.
- **Korekta krzywymi dojrzałości**: precyzja obserwowana podzielona przez oczekiwaną część etykiet wybranych zdarzeń,
  która zdążyła dojść do dnia odcięcia. Tę część liczę z krzywych `docs/c2_dojrzalosc.md` z wiedzy dostępnej w tym dniu,
  ważąc każde zdarzenie jego prawdopodobieństwem nadużycia.

### Tabela 1. Sprawdziany

Hipotezy i progi L0-L6 zapisałem w opisie `evals/c2_lgbm.py` przed jego pierwszym uruchomieniem i przed dodaniem v3 do
`porownanie.py`. Wcześniej widziałem tylko wyniki obu wariantów na kalibracji (wybór wariantu). T1 i T2 liczy
`porownanie.py` dla każdej wersji.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| L0 | Symulacja nie widzi przyszłości | zdarzenia i nadużycia zapisane w artefaktach modelu wobec liczb policzonych z bazy dla okresów i etykiet sprzed T (tabela 2) | którakolwiek różnica albo zdarzenie spoza okresu | 618 369 i 1 110 (uczenie), 132 696 i 233 (kalibracja) w obu źródłach; zdarzenia uczące do 2025-06-30 23:57:40, kalibracji 2025-07-01 00:03:07 – 2025-09-30 23:58:01 | nie obalił |
| L1 | v3 łapie więcej niż kolejka z samej kwoty | top 100 dziennie w Q1 2026 (tabela 4) | złapane nie więcej niż kolejka kwoty | 145 wobec 125,5 | nie obalił |
| L2 | Uczenie na etykietach daje więcej niż najlepsza wersja bez etykiet | jak L1, wobec Nadużyć v2, autoenkoder | złapane nie więcej niż 82 | 145 wobec 82 | nie obalił |
| L3 | Skalibrowany priorytet to prawdopodobieństwo | suma priorytetów zdarzeń wybranych w Q1 2026 wobec złapanych (tabela 6) | złapane poza sumą ± 1,96 odchylenia | 145 wobec 168,04 (przedział 144,63-191,46) | nie obalił, na granicy |
| L4 | Kolejka nie zależy od ziarna | wybrany wariant uczony od nowa z ziarnem 1 i 2; wspólne zdarzenia w top 100 każdego dnia okresu kalibracji (tabela 7) | średnio mniej niż 70% dla któregoś ziarna | 86,12% i 85,35% | nie obalił |
| L5 | „Ewaluacja na wczoraj” zaniża precyzję, bo etykiety nie doszły | marzec 2026: precyzja z etykietami znanymi 2026-03-31 wobec etykiet z eksportu (tabela 9) | „na wczoraj” co najmniej 80% precyzji z eksportu | 0,81% wobec 1,81% (iloraz 0,4463) | nie obalił |
| L6 | Korekta krzywymi dojrzałości odtwarza prawdziwą precyzję | marzec 2026 na 2026-03-31: precyzja skorygowana wobec precyzji z etykietami z eksportu (tabela 9) | różnica ponad 30% | 1,52% wobec 1,81% (różnica 15,89%) | nie obalił |
| T1 | Wartość oczekiwana top 100 policzona dobrze | 1 000 losowań kolejności w remisach | średnia losowań dalej niż 3 błędy standardowe | 145,000 wobec 145,00 (bez remisów) | nie obalił |
| T2 | v3 lepsza niż los | 100 losowych zdarzeń dziennie, 1 000 losowań | złapane nie więcej niż 97,5. percentyl losowań | 145 wobec 24 | nie obalił |

### Tabela 2. Zbiory symulacji: zdarzenia i etykiety

„Przed T” to etykiety z `data_etykiety` < 2026-01-01, czyli jedyne, które widział model. Pięć etykiet zamówień
z kalibracji przyszło dopiero w 2026 roku, więc w symulacji tych pięciu zdarzeń nie uznano za nadużycia.

| Zbiór | Okres (czas lokalny) | Typ zdarzenia | Zdarzenia | Etykiety przed T | Etykiety od T |
|---|---|---|---|---|---|
| uczenie | 2024-01-01 – 2025-06-30 | zamówienie | 409 152 | 599 | 0 |
| uczenie | | zwrot | 52 290 | 499 | 0 |
| uczenie | | operacja punktowa | 156 927 | 12 | 0 |
| kalibracja | 2025-07-01 – 2025-09-30 | zamówienie | 72 948 | 115 | 5 |
| kalibracja | | zwrot | 9 187 | 76 | 0 |
| kalibracja | | operacja punktowa | 50 561 | 42 | 0 |
| embargo | 2025-10-01 – 2025-12-31 | wszystkie | nie używane | – | – |
| test | 2026-01-01 – 2026-03-31 | wszystkie | 127 181 | etykiety z eksportu: 225 | |

Etykiety kalibracji były w dniu T prawie kompletne. Według krzywych dojrzałości znanych w tym dniu doszło 100% etykiet
z lipca 2025, 99,2% z sierpnia i 96,5% z września. Krzywa operacji punktowych w dniu T jeszcze nie istniała (za mało
etykiet), więc te liczby nie obejmują punktów.

### Tabela 3. Wybór wariantu na okresie kalibracji (etykiety sprzed T)

| Wariant | Nadużycia | Wybrane | Złapane | Recall | Precyzja | Recall ważony wartością | W tym: zamówienia | zwroty | operacje punktowe |
|---|---|---|---|---|---|---|---|---|---|
| próbkowanie uczciwych (wybrany) | 233 | 9 200 | 176 | 75,5% | 1,91% | 95,6% | 96 z 115 | 66 z 76 | 14 z 42 |
| wagi klas (odrzucony) | 233 | 9 200 | 157 | 67,4% | 1,71% | 88,8% | 89 z 115 | 60 z 76 | 8 z 42 |
| kolejka z samej kwoty | 233 | 9 200 | 146 | 62,7% | 1,59% | 94,3% | – | – | – |

Kalibracja Platta: wariant z próbkowaniem ma nachylenie 0,98 i przesunięcie −3,31. Te same kolejności zdarzeń
przesuwa więc prawie tylko o stałą, która cofa sztuczne 20:1. Wariant z wagami ma nachylenie 0,18, co znaczy, że wagi
mocno przesadzały z pewnością modelu (pełne liczby: `artefakty.json`, `warianty.*.kalibracja`).

### Tabela 4. Top 100 dziennie w Q1 2026 (etykiety z eksportu)

Ten sam zbiór oceny i ta sama miara co we wszystkich wersjach Nadużyć: 127 181 zdarzeń z 90 dni, 225 nadużyć za
323 588,49 zł. Wiersze v0 i v2 pochodzą z `wyniki_porownanie.json`. Kolejka kwoty liczy percentyl na zdarzeniach
uczących v3 (2024-01 – 2025-06), dlatego wychodzi 125,5, a nie 126 jak w raporcie v2, gdzie wzorcem był okres
2024-01 – 2025-09.

| Wersja | Złapane z 225 | Recall | Precyzja | Recall ważony wartością | Uczciwe blokady |
|---|---|---|---|---|---|
| Nadużycia v3, LightGBM (`v3_lgbm`, próbkowanie) | 145 | 64,4% | 1,61% | 94,1% | 0 |
| Nadużycia v3, wariant z wagami klas (odrzucony) | 111 | 49,3% | 1,23% | 84,4% | 0 |
| kolejka z samej kwoty | 125,5 | 55,8% | 1,39% | 93,0% | 0 |
| Nadużycia v2, autoenkoder | 82 | 36,4% | 0,91% | 74,5% | 0 |
| Nadużycia v2, hybryda | 66 | 29,3% | 0,73% | 75,8% | 95 |
| Nadużycia v2, Isolation Forest | 65 | 28,9% | 0,72% | 75,7% | 0 |
| Nadużycia v0 (RULES-22) | 41,86 | 18,6% | 0,46% | 29,8% | 550 |

### Tabela 5. Q1 2026 według typu zdarzenia

„Wybrane” to zdarzenia danego typu w top 100 dziennie (razem 9 000). Uczenie miało tylko 12 etykiet operacji
punktowych (tabela 2), bo etykiety audytu Club zaczynają się w 2025-05 (P4 w `docs/c2_dane.md`). Model prawie nie
wybiera więc operacji punktowych, a w Q1 2026 to 90 z 225 nadużyć.

| Wersja | Zamówienia: wybrane | złapane z 95 | Zwroty: wybrane | złapane z 40 | Operacje punktowe: wybrane | złapane z 90 |
|---|---|---|---|---|---|---|
| v3 (próbkowanie) | 4 746 | 78 | 4 144 | 35 | 110 | 32 |
| v3 (wagi klas, odrzucony) | 4 840 | 69 | 4 072 | 32 | 88 | 10 |
| kolejka z samej kwoty | 6 617 | 66 | 868 | 19 | 1 515 | 40,5 |
| v2 autoenkoder | 3 844 | 47 | 520 | 15 | 4 636 | 20 |
| v0 RULES-22 | 5 201,23 | 34,14 | 2 309,45 | 4,29 | 1 489,32 | 3,44 |

### Tabela 6. Czy priorytet v3 to prawdopodobieństwo (sprawdzian L3)

Jeśli priorytet to prawdopodobieństwo, suma priorytetów wybranych zdarzeń przewiduje, ile nadużyć jest wśród nich.

| Zbiór | Suma priorytetów | Nadużycia z etykietą | Przedział 95% (suma ± 1,96 odchylenia) |
|---|---|---|---|
| zdarzenia wybrane w top 100 dziennie, Q1 2026 | 168,04 | 145 | 144,63-191,46 |
| wszystkie zdarzenia Q1 2026 | 207,21 | 225 | nie liczono |

Model trochę przesadza wśród zdarzeń, które uważa za najbardziej podejrzane, a w całym kwartale trochę nie doszacowuje.
Możliwe wyjaśnienie (niesprawdzone): kalibrację robiłem na etykietach znanych w dniu T, a w Q1 2026 jest więcej nadużyć
punktowych (90 wobec 42 w kalibracji), których model prawie nie widzi.

### Tabela 7. Niezależność od ziarna na okresie kalibracji (sprawdzian L4)

| Ziarno | Dni | Wspólne zdarzenia w top 100 z ziarnem 0: średnio | najmniej w dniu | Złapane na kalibracji |
|---|---|---|---|---|
| 1 | 92 | 86,12% | 80% | 174 |
| 2 | 92 | 85,35% | 78% | 174 |

### Tabela 8. Celowy błąd: ten sam model na wrześniu 2026 z etykietami z eksportu

Wrzesień 2026 ma 49 091 zdarzeń z 30 dni i tylko 24 nadużycia z etykietą (za 35 986,22 zł), bo etykiety większości
wrześniowych nadużyć jeszcze nie przyszły. Wśród zdarzeń, które v3 wybrał we wrześniu, model spodziewał się 62,29
nadużyć (suma priorytetów), a etykiety pokazują 18.

| Wersja | Okres | Nadużycia z etykietą | Złapane | Recall | Precyzja | Recall ważony wartością |
|---|---|---|---|---|---|---|
| v3 | Q1 2026 (poprawnie) | 225 | 145 | 64,4% | 1,61% | 94,1% |
| v3 | wrzesień 2026 (błędnie) | 24 | 18 | 75,0% | 0,60% | 95,8% |
| kolejka z samej kwoty | wrzesień 2026 (błędnie) | 24 | 14 | 58,3% | 0,47% | 89,0% |
| v0 RULES-22 | wrzesień 2026 (błędnie) | 24 | 8,4 | 35,0% | 0,28% | 57,2% |

Według typu we wrześniu v3 złapał 12 z 14 nadużyć zamówień, 6 z 8 zwrotów i 0 z 2 operacji punktowych.

**Dlaczego to błąd, prostym językiem.** Kto 1 października 2026 sprawdziłby model na wrześniu, zobaczyłby precyzję
0,60% zamiast 1,61% i mógłby uznać, że model się zepsuł. Model działa tak samo jak wcześniej; zmieniło się tylko to,
ile wiemy. Zamówienie oszusta z 20 września nie ma jeszcze chargebacku, więc w tej ocenie liczy się jako „fałszywy
alarm”, choć analityk słusznie by je dostał. Jednocześnie recall wygląda lepiej (75,0% zamiast 64,4%). Do września
zdążyły dojść głównie szybkie etykiety, BLIK i zwroty, a te model łapie dobrze; trudniejsze nadużycia kartowe,
ratalne i punktowe prawie nie trafiły do mianownika (we wrześniu 1 etykieta kartowa, 0 ratalnych i 2 punktowe,
`docs/c2_dojrzalosc.md`, tabela 5). Błąd psuje więc obie liczby naraz i w przeciwne strony. Dotyka
też każdej innej wersji ocenianej w ten sposób (kolejka kwoty i RULES-22 w tej samej tabeli), więc porównanie dwóch
wersji na takim zbiorze też jest niepewne.

### Tabela 9. Ten sam błąd na marcu 2026, gdzie znamy prawdę, i korekta (sprawdziany L5 i L6)

„Na wczoraj” to etykiety znane 2026-03-31, czyli tak, jakby ocenę robić dzień po końcu marca. „Kompletność” to
oczekiwana część etykiet wybranych zdarzeń, która doszła do dnia odcięcia, z krzywych dojrzałości znanych tego dnia.

| Okres i etykiety | Nadużycia z etykietą | Złapane | Precyzja v3 | Kolejka kwoty: złapane | Kolejka kwoty: precyzja |
|---|---|---|---|---|---|
| marzec 2026, etykiety z eksportu (prawda) | 95 | 56 | 1,81% | 53,5 | 1,73% |
| marzec 2026, etykiety znane 2026-03-31 (na wczoraj) | 26 | 25 | 0,81% | 18 | 0,58% |

| Ocena | Kompletność etykiet wybranych | Precyzja obserwowana | Precyzja skorygowana | Precyzja z etykietami z eksportu |
|---|---|---|---|---|
| marzec 2026 na 2026-03-31 | 53,05% | 0,81% | 1,52% | 1,81% |
| wrzesień 2026 na 2026-09-30 | 49,69% | 0,60% | 1,21% | nie policzono: prawdę o wrześniu poznamy w danych z 2027-04-01 (183 dni, `docs/c2_dojrzalosc.md`) |

Korekta na marcu nie doszacowała precyzji (1,52% wobec 1,81%), ale mieściła się w progu L6. Skorygowana precyzja
września (1,21%) to szacunek, a nie wynik modelu. Jest niższa niż w Q1 2026 (1,61%), ale marzec pokazuje, że korekta
zaniża, więc na tej podstawie nie da się stwierdzić, że model słabnie (niesprawdzone).

### Tabela 10. Które cechy model wykorzystuje najbardziej (wybrany wariant, suma zysku podziałów)

| Cecha | Zysk | Cecha | Zysk |
|---|---|---|---|
| kwota_pln | 43 379,3 | zwroty_konta_90d | 1 570,2 |
| typ_zdarzenia | 7 731,5 | wczesniejsze_zdarzenia_konta | 1 452 |
| wiek_konta_dni | 7 028 | konta_urzadzenia_7d | 1 321,7 |
| metoda_platnosci | 6 765,8 | wymiany_punktow_czlonka_24h | 769 |
| kwota_do_mediany_konta | 4 102 | zmiana_adresu_na_paczkomat | 756,4 |
| karty_konta_24h | 3 695,1 | odmowy_urzadzenia_60min | 163,3 |
| polecenia_czlonka_bez_weryfikacji | 2 680,3 | zamowienia_urzadzenia_1h | 56,8 |
| nowe_urzadzenie_konta | 2 245,6 | zamowienia_urzadzenia_24h | 35,4 |
| godzina_lokalna | 1 688 | | |
| rodzaj_zdarzenia | 1 669 | | |

Kwota dominuje, co tłumaczy, czemu kolejka z samej kwoty jest tak mocną linią bazową. v3 dokłada do niej wiek konta,
metodę płatności, odstępstwo od zwykłej kwoty konta i liczbę kart na koncie.

## SQL i kod

Wszystko odtwarzają cztery polecenia z katalogu głównego repozytorium. Baza `glazurex.duckdb` i tabela
`cechy_zdarzen` muszą istnieć (`PYTHONPATH=api poetry run python -m api.ai.fraud_model.cechy.zapis`):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm.model    # uczenie, wybór wariantu, artefakty
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie          # top 100 w Q1 2026, T1, T2
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_lgbm             # tabele 1-10, L0-L6, wrzesień
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v3_lgbm   # przy działającym MLflow
```

- `versions/v3_lgbm/model.py`: macierz cech (`macierz`), etykiety sprzed T (`etykiety_znane`), dwa warianty
  (`Model.dopasuj`), kalibracja Platta (`Model.kalibruj`), reguła wyboru (`wybierz_wariant`) i zapis
  `artefakty/model.joblib` i `artefakty/wariant_odrzucony.joblib` (poza gitem) z sumami SHA-256 w `artefakty.json`.
  Uczenie jest powtarzalne co do bajtu: drugie uczenie po zmianie kodu dało te same sumy SHA-256 obu plików.
- `evals/porownanie.py`: tabela 4 dla v3 (`wyniki_porownanie.json`, `porownanie.md` obok); wyniki v0 i v2 nie
  zmieniły się po dodaniu v3 (porównałem pliki przed i po).
- `evals/c2_lgbm.py`: wszystkie pozostałe liczby (`wyniki_c2_lgbm.json`, tabele w `tabele_c2_lgbm.md`).
  Kompletność w tabelach 2 i 9 liczy `evals/c2_dojrzalosc.szacuj` na dzień odcięcia.
- Testy: `poetry run pytest api/tests/test_v3_lgbm.py`.

PyTorch (v2 autoenkoder) i LightGBM przynoszą własne biblioteki OpenMP i w jednym procesie na macOS kończą się błędem
pamięci, w obu kolejnościach. Dlatego `porownanie.py` ładuje moduł każdej wersji dopiero przy jej ocenie, a v3 liczy
priorytety w osobnym procesie, gdy PyTorch jest już załadowany (opis w `api/api/ai/fraud_model/__init__.py`).
Wynik jest ten sam; zmienia się tylko proces, w którym model liczy.

### Etykiety znane w dniu wdrożenia (`etykiety_znane`, uczenie i kalibracja)

```sql
SELECT r.id_zdarzenia, (e.id_zdarzenia IS NOT NULL)::INTEGER AS etykieta
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE  -- przed = T
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
ORDER BY r.id_zdarzenia
```

### Zbiór oceny top 100 dziennie (`porownanie.zbior_oceny`; tabele 3, 4, 8, 9)

Ocena wersji bierze wszystkie etykiety (`$przed` = 2026-10-01). Wybór wariantu bierze etykiety sprzed T
(`$przed` = 2026-01-01), a marzec „na wczoraj” etykiety sprzed 2026-04-01.

```sql
SELECT r.id_zdarzenia,
       timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')::DATE AS dzien,
       e.id_zdarzenia IS NOT NULL AS z_etykieta,
       coalesce(e.kwota_straty_pln, 0) AS wartosc
FROM ryzyko_zdarzenia r
LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
ORDER BY r.id_zdarzenia
```

### Etykiety uczenia i kalibracji wobec T (tabela 2)

```sql
SELECT CASE WHEN timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2025-07-01' THEN 'uczenie'
            ELSE 'kalibracja' END AS zbior,
       r.typ_zdarzenia,
       count(*) FILTER (WHERE e.data_etykiety < DATE '2026-01-01') AS przed_T,
       count(*) FILTER (WHERE e.data_etykiety >= DATE '2026-01-01') AS od_T
FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= TIMESTAMP '2024-01-01'
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < TIMESTAMP '2025-10-01'
GROUP BY 1, 2 ORDER BY 1 DESC, 2
```

Zdarzenia według typu w tabeli 2 to liczba wierszy `cechy_zdarzen` w okresie (`wczytaj_cechy`). Liczby dla Q1 2026
pochodzą z `evals/porownanie.md`.

### Kolejka z samej kwoty i korekta (Python, `evals/c2_lgbm.py`)

- `priorytet_kwoty(uczace, cechy)`: dla każdego typu zdarzenia odsetek zdarzeń uczących tego typu z kwotą nie wyższą
  niż kwota zdarzenia.
- `kompletnosc_wybranych(wybrane, cechy, krzywe, odciecie)`: dla wybranych zdarzeń, które mogą mieć etykietę
  (zamówienia BLIK, kartą i na raty, zwroty, operacje punktowe), suma `frakcja × priorytet × F_typ(odcięcie − dzień)`
  podzielona przez sumę `frakcja × priorytet`. Krzywe F pochodzą z `c2_dojrzalosc.szacuj` na dzień odcięcia.

## Ograniczenia i pytania

- Cecha `polecenia_czlonka_bez_weryfikacji` stosuje próg 45,63 dnia ustalony na poleceniach z 2025 roku, a weryfikacje
  części poleceń z końca 2025 roku przyszły po T. To jedna stała policzona z danych późniejszych niż T. Nie
  sprawdzałem, czy przy progu znanym w dniu T kolejka byłaby inna (niesprawdzone).
- Model widział 12 etykiet operacji punktowych. Pytanie P4 z `docs/c2_dane.md` (od kiedy działa audyt Club) jest
  teraz pytaniem o to, na jakich zdarzeniach punktowych uczyć następną wersję.
- W prawdziwym wdrożeniu model przeuczylibyśmy na wszystkim, co znane w dniu wdrożenia (także na kalibracji). Tutaj
  okres kalibracji służył tylko do wyboru wariantu i kalibracji, zgodnie z poleceniem.
