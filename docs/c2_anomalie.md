# C2: Nadużycia v2: Isolation Forest, autoenkoder i hybryda z regułami wobec RULES-22 i zwykłej kwoty

Data raportu: 2026-12-08 (uzupełniony tego dnia o przegląd uczciwych anomalii i hybrydę) · Wersja: Nadużycia v2,
Isolation Forest (`api/api/ai/fraud_model/versions/v2_if/`), Nadużycia v2, autoenkoder
(`api/api/ai/fraud_model/versions/v2_ae/`) i Nadużycia v2, hybryda (`api/api/ai/fraud_model/versions/v2_hybryda/`);
punkt odniesienia Nadużycia v0 (RULES-22) ·
Stan danych: eksport z 2026-09-30 · Zbiór oceny: Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny), 127 181 zdarzeń,
225 nadużyć z etykietą

## Wnioski

Oba modele uczone bez etykiet na zdarzeniach z 2024-01-01 – 2025-09-30 łapią w kolejce 100 zdarzeń dziennie więcej
nadużyć z Q1 2026 niż RULES-22 (Isolation Forest 65, autoenkoder 82 z 225 wobec 41,86), ale najprostsza linia bazowa
bez uczenia, 100 zdarzeń dziennie o najwyższej kwocie względem swojego typu, łapie 126 nadużyć (56,0%) i 92,8% ich
wartości, więc sprawdzian A2 obalił oba modele (tabela 2). Wśród 30 zdarzeń z Q4 2025 z najwyższym wynikiem lasu
izolacji nie ma żadnego nadużycia z etykietą, a te uczciwe anomalie to głównie trzy zwykłe sytuacje, które powtórzyły
się na kolejnych 100 zdarzeniach (U1-U3 nie obaliły): opinia albo polecenie z urządzenia, z którego członek dobę
wcześniej złożył zamówienie (12 z 30), duży zakup z transportem paletowym u stałego klienta (5) i druga karta po odmowie
banku (5, wszystkie zatwierdzone przez analityków), a klienci z wieloma adresami i zakupy premium się nie potwierdziły
(U4 i U5 obaliły; tabele 8-10). Hybryda z blokadami tylko z R05 i R14 i kolejką z lasu izolacji łapie 66 nadużyć przy
95 uczciwych blokadach zamiast 550 w RULES-22, a blokada trafia nadużycie w 6,86% przypadków wobec 0,66% w kolejce
(H2 nie obalił), ale całość łapie tylko o jedno nadużycie więcej niż sam las izolacji i wciąż przegrywa z kwotą (H1 nie
obalił, H4 obalił; tabele 11-13). Wspólna skala typów nie trzyma się w czasie (A4 obalił), a kolejka lasu izolacji
przechyla się ku operacjom punktowym, czyli tam, gdzie leży najczęstsza uczciwa anomalia (U1). Dla Glazurexu znaczy to,
że żadnej z wersji v2 nie wdrażamy (`current.yaml` zostaje `null`), następna wersja musi pokonać ranking po kwocie,
a wzory U1-U3 warto sprawdzić jako cechy, które obniżają podejrzenie (to propozycja, niesprawdzona).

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
- **Q4 2025** (2025-10-01 - 2025-12-31) leży między uczeniem a testem. Używamy go do sprawdzianów bez etykiet
  (A3-A6) i do przeglądu uczciwych anomalii (tabele 8-10), w którym etykiety służą tylko do odrzucenia nadużyć. Okres
  testowy Q1 2026 zostaje do oceny wersji, bo przegląd ma podpowiadać cechy następnych wersji (CLAUDE.md, zasada 1).
- **Uczciwe anomalie** to zdarzenia z najwyższym priorytetem lasu izolacji (`v2_if`), które nie mają etykiety
  w `ryzyko_etykiety`. Etykiety Q4 2025 są dojrzałe: od końca kwartału do eksportu mija 273 dni, a najdłuższe
  opóźnienie etykiety to 164 dni (docs/c2_dane.md, tabela 4). Kolumna „Co odstaje” w tabeli 8 wymienia cechy, w których
  zdarzenie leży w 1% najniższych albo najwyższych wartości zdarzeń uczących swojego typu.
- **Hybryda** (`v2_hybryda`) niczego nie uczy: blokuje zdarzenia, w których trafiła reguła R05 albo R14, tak jak dziś
  zapisała je bramka, a kolejkę bierze z priorytetu lasu izolacji. Pozostałe reguły blokujące (R01, R03) i wszystkie
  reguły kolejkowe nie działają. Blokada zajmuje jedno ze 100 miejsc dnia, tak samo jak przy RULES-22, więc kolejka
  ma tyle miejsc mniej, ile było blokad.
- **Linia bazowa bez uczenia** (A2): priorytet to percentyl kwoty zdarzenia wśród zdarzeń uczących tego samego typu,
  czyli „najdroższe zdarzenia dnia względem swojego typu”.

Hipotezy i progi A1-A6 zapisałem w opisie `api/api/ai/fraud_model/evals/c2_anomalie.py`, zanim policzyłem cokolwiek
na Q4 2025 i Q1 2026. Skrypt uruchomiłem raz na podpróbie 1 500 zdarzeń każdego typu w każdym okresie, tylko żeby
wyłapać błędy w kodzie (znalazł jeden, w funkcji wybierającej top 100 dnia); liczb z tej próby nie używam, a hipotez
ani progów po niej nie zmieniałem. T1 i T2 to sprawdziany z `porownanie.py`, takie same jak dla RULES-22.

Sprawdziany U i H (tabela 13) zapisałem w opisie `api/api/ai/fraud_model/evals/c2_hybryda.py`. Wzory U1-U3 wziąłem
z obejrzanych 30 zdarzeń, a U4 i U5 z polecenia, więc sprawdzam je na rozłącznym zbiorze: na zdarzeniach bez etykiety
z miejsc 31-130 tej samej kolejności, których nie oglądałem. Hipotezy H zapisałem przed pierwszym policzeniem
hybrydy.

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

### Uczciwe anomalie: co wyróżnia 30 zdarzeń z najwyższym wynikiem lasu izolacji bez etykiety

W Q4 2025 w pierwszej trzydziestce lasu izolacji nie ma żadnego nadużycia z etykietą, a do 130. zdarzenia bez etykiety
kolejka mija tylko 3 nadużycia (`wyniki_c2_hybryda.json`). Przegląd 30 zdarzeń bez etykiety (tabele 8 i 8a) pokazuje
trzy powtarzalne sytuacje:

- **Opinia albo polecenie po zakupie z tego samego telefonu lub komputera (U1, 12 z 30: 9 opinii i 3 polecenia).**
  Członek dostaje punkty za opinię (10 zł) albo polecenie (50 zł) z urządzenia, z którego w ciągu doby złożono
  zamówienie, a wcześniej nie miał z tego urządzenia żadnej operacji punktowej. To zwykłe zachowanie, ale rzadkie:
  w Q4 2025 tylko 0,048% operacji punktowych bez etykiety wygląda tak samo (tabela 10), więc las izolacji uznaje je za
  dziwne. Reguły przepuściły wszystkie 12.
- **Duży zakup z transportem paletowym u stałego klienta (U2, 5 z 30).** Zamówienia za 1 520,77-4 453,71 zł, od 17,2
  do 80,3 razy droższe niż mediana wcześniejszych zamówień konta, z dostawą paletą. Jedno z nich zablokowała R03
  (uczciwa blokada w RULES-22); pozostałe reguły przepuściły.
- **Druga karta po odmowie banku (U3, 5 z 30).** Bank odrzucił płatność w ciągu godziny przed zamówieniem, a na koncie
  pojawiła się w ciągu doby druga karta. Wszystkie 5 trafiło do kolejki RULES-22 (R06, tabela 8) i analitycy je
  zatwierdzili.

Siedem zdarzeń (6 operacji punktowych i jedno zamówienie) nie pasuje do żadnego wzoru. Przykłady z polecenia słabo się
potwierdzają: konta wysyłające wcześniej na co najmniej 3 adresy to 2 z 30 (U4), a zamówień z przewagą płytek premium
nie ma żadnego (U5). Skład koszyka znamy jednak tylko dla zamówień członków Club (`sprzedaz_pozycje`), więc U5 może
pomijać zakupy premium klientów spoza Club. Na kolejnych 100 zdarzeniach U1-U3 powtórzyły się wielokrotnie częściej niż
w tle (9, 27 i 10 ze 100 wobec 0,021%, 0,726% i 0,432%), a U4 i U5 nie wystąpiły ani razu (tabele 9 i 13).

### Tabela 8. 30 zdarzeń z Q4 2025 z najwyższym priorytetem Isolation Forest, bez etykiety

| # | Zdarzenie | Typ | Kwota (zł) | Płatność | Dostawa | Godzina | Wiek konta (dni) | Wcześniejsze zdarzenia konta | Kwota / mediana konta | Nowe urządzenie | Zamówienia z urządzenia w 24 h | Karty w 24 h | Odmowy w 60 min | Zmiana na paczkomat | Adresy dostaw wcześniej | Reguły RULES-22 i decyzja | Co odstaje (1% skrajnych wartości uczących typu) | Wzory |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `E00843462` | operacja punktowa (opinia) | 10,00 | – | – | 1 | 5 839 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | wiek_konta_dni wysoko, godzina_cos wysoko, zamowienia_urzadzenia_24h wysoko | U1 |
| 2 | `E00758664` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 304 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 3 | `E00796884` | operacja punktowa (polecenie) | 50,00 | – | – | 8 | 4 315 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 4 | `E00761709` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 3 416 | 3 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 5 | `E00830535` | operacja punktowa (opinia) | 10,00 | – | – | 3 | 1 575 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 6 | `E00865750` | zamówienie | 70,05 | karta | paczkomat | 7 | 937 | 1 | 0,1 | tak | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 7 | `E00808242` | zamówienie | 4 453,71 | przelew | transport_paletowy | 2 | 2 016 | 25 | 36,2 | tak | 0 | 0 | 0 | nie | 1 | – → przepusc, analityk: brak | kwota_pln wysoko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko | U2 |
| 8 | `E00795370` | operacja punktowa (polecenie) | 50,00 | – | – | 8 | 83 | 4 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 9 | `E00858232` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 3 718 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 10 | `E00784252` | operacja punktowa (polecenie) | 50,00 | – | – | 20 | 2 415 | 3 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_1h wysoko, zamowienia_urzadzenia_24h wysoko | U1 |
| 11 | `E00796767` | operacja punktowa (polecenie) | 50,00 | – | – | 0 | 4 500 | 1 | – | tak | 0 | – | 0 | – | – | R07 → kolejka, analityk: zatwierdz | godzina_cos wysoko | – |
| 12 | `E00831908` | operacja punktowa (polecenie) | 50,00 | – | – | 23 | 1 837 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 13 | `E00795309` | zamówienie | 4 195,78 | karta | transport_paletowy | 7 | 1 904 | 12 | 33,6 | tak | 0 | 1 | 0 | nie | 2 | – → przepusc, analityk: brak | kwota_pln wysoko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko | U2 |
| 14 | `E00827940` | zamówienie | 12,18 | blik | paczkomat | 8 | 2 102 | 158 | 0,1 | nie | 1 | 1 | 0 | nie | 3 | – → przepusc, analityk: brak | kwota_pln nisko, wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, zamowienia_urzadzenia_24h wysoko, zwroty_konta_90d wysoko | U4 |
| 15 | `E00793789` | zamówienie | 47,49 | karta | paczkomat | 8 | 936 | 1 | 0,0 | nie | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | kwota_do_mediany_konta nisko, karty_konta_24h wysoko | U3 |
| 16 | `E00795902` | zamówienie | 2 225,32 | blik | transport_paletowy | 14 | 2 079 | 154 | 18,4 | tak | 0 | 0 | 0 | nie | 3 | – → przepusc, analityk: brak | wiek_konta_dni wysoko, wczesniejsze_zdarzenia_konta wysoko, kwota_do_mediany_konta wysoko, zwroty_konta_90d wysoko | U2, U4 |
| 17 | `E00760195` | operacja punktowa (opinia) | 10,00 | – | – | 23 | 2 482 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 18 | `E00860375` | zamówienie | 1 520,77 | blik | transport_paletowy | 22 | 1 338 | 21 | 17,2 | tak | 0 | 0 | 0 | nie | 1 | R03 → blokada, analityk: brak | wczesniejsze_zdarzenia_konta wysoko | U2 |
| 19 | `E00842306` | operacja punktowa (polecenie) | 50,00 | – | – | 21 | 297 | 2 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 20 | `E00868959` | zamówienie | 637,35 | blik | paczkomat | 9 | 949 | 1 | 4,6 | tak | 0 | 0 | 1 | tak | 1 | – → przepusc, analityk: brak | – | – |
| 21 | `E00786104` | operacja punktowa (polecenie) | 50,00 | – | – | 6 | 4 931 | 1 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | godzina_sin wysoko | – |
| 22 | `E00755185` | zamówienie | 145,91 | karta | paczkomat | 19 | 3 | 1 | 0,1 | nie | 0 | 2 | 1 | tak | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 23 | `E00784715` | zamówienie | 1 970,72 | karta | transport_paletowy | 9 | 1 241 | 1 | 2,9 | tak | 0 | 2 | 1 | nie | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 24 | `E00770984` | zamówienie | 2 779,63 | karta | transport_paletowy | 8 | 263 | 1 | 80,3 | tak | 0 | 1 | 1 | nie | 1 | – → przepusc, analityk: brak | kwota_pln wysoko, kwota_do_mediany_konta wysoko | U2 |
| 25 | `E00841361` | zamówienie | 128,01 | karta | kurier | 3 | 490 | 4 | 1,0 | tak | 0 | 2 | 1 | nie | 1 | R06 → kolejka, analityk: zatwierdz | karty_konta_24h wysoko | U3 |
| 26 | `E00753794` | operacja punktowa (opinia) | 10,00 | – | – | 20 | 1 744 | 2 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 27 | `E00855067` | operacja punktowa (opinia) | 10,00 | – | – | 21 | 3 872 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |
| 28 | `E00850884` | operacja punktowa (opinia) | 10,00 | – | – | 7 | 256 | 1 | – | tak | 0 | – | 0 | – | – | – → przepusc, analityk: brak | – | – |
| 29 | `E00822203` | operacja punktowa (opinia) | 10,00 | – | – | 3 | 1 559 | 6 | 1,0 | nie | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | – |
| 30 | `E00757250` | operacja punktowa (opinia) | 10,00 | – | – | 7 | 2 474 | 1 | – | tak | 1 | – | 0 | – | – | – → przepusc, analityk: brak | zamowienia_urzadzenia_24h wysoko | U1 |

### Tabela 8a. Przegląd 30 zdarzeń według wzoru

| Wzory | Zdarzenia | Rodzaj | Kwota (zł) | Kwota / mediana konta | Decyzja RULES-22 / analityk |
|---|---|---|---|---|---|
| U1 | 12 | opinia: 9, polecenie: 3 | 10,00 – 50,00 | – | przepusc / brak: 12 |
| żaden | 7 | polecenie: 4, opinia: 2, zamowienie: 1 | 10,00 – 637,35 | 1,0 – 4,6 | przepusc / brak: 6; kolejka / zatwierdz: 1 |
| U3 | 5 | zamowienie: 5 | 47,49 – 1 970,72 | 0,0 – 2,9 | kolejka / zatwierdz: 5 |
| U2 | 4 | zamowienie: 4 | 1 520,77 – 4 453,71 | 17,2 – 80,3 | przepusc / brak: 3; blokada / brak: 1 |
| U4 | 1 | zamowienie: 1 | 12,18 | 0,1 | przepusc / brak: 1 |
| U2, U4 | 1 | zamowienie: 1 | 2 225,32 | 18,4 | przepusc / brak: 1 |

### Tabela 9. Wzory uczciwych anomalii: przegląd i powtórzenie na rozłącznym zbiorze

| # | Wzór | Przegląd (miejsca 1-30) | Powtórzenie (miejsca 31-130) | Oczekiwane wg tła typów | p (test dwumianowy) |
|---|---|---|---|---|---|
| U1 | opinia albo polecenie z urządzenia z zamówieniem w 24 h, nowe dla punktów członka | 12 z 30 | 9 z 100 (9,0%) | 0,021% | 1,3e-21 |
| U2 | duże zamówienie paletowe (kwota ≥ 10 × mediana konta) | 5 z 30 | 27 z 100 (27,0%) | 0,726% | 2,0e-34 |
| U3 | druga karta po odmowie banku (≥ 2 karty w 24 h i ≥ 1 odmowa w 60 min) | 5 z 30 | 10 z 100 (10,0%) | 0,432% | 2,8e-11 |
| U4 | konto wysyłało wcześniej na ≥ 3 różne adresy | 2 z 30 | 0 z 100 (0,0%) | 0,897% | 1,0e+00 |
| U5 | zamówienie członka z płytkami premium ≥ 50% wartości netto | 0 z 30 | 0 z 100 (0,0%) | 1,750% | 1,0e+00 |

### Tabela 10. Tło: udział wzoru wśród wszystkich zdarzeń Q4 2025 bez etykiety

| # | zamówienie | zwrot | operacja punktowa |
|---|---|---|---|
| U1 | 0,000% | 0,000% | 0,048% |
| U2 | 1,319% | 0,000% | 0,000% |
| U3 | 0,786% | 0,000% | 0,000% |
| U4 | 1,630% | 0,000% | 0,000% |
| U5 | 3,181% | 0,000% | 0,000% |

### Hybryda: blokady R05 i R14, kolejka z lasu izolacji

Hybryda blokuje w Q1 2026 102 zdarzenia (R05: 66, R14: 36). Z nich 7 to nadużycia z etykietą, a 95 to uczciwe blokady,
wobec 550 w RULES-22 (tabele 11 i 12). Blokada trafia nadużycie w 6,86% przypadków, a miejsce w kolejce lasu izolacji
w 0,66% (H2 nie obalił). Kolejka hybrydy łapie 59 nadużyć, a blokady 7, razem 66. Sam las izolacji, bez blokad, łapał
w kolejce 65 (H1 nie obalił, ale na granicy). Hybryda bije RULES-22 (H3 nie obalił) i przegrywa z linią kwoty (126,
H4 obalił). Koszt uczciwych blokad nie jest tu liczony, bo o blokadach zdecydujemy na pieniądzach w wersji czwartej.

### Tabela 11. Hybryda na tle pozostałych wersji, top 100 dziennie w Q1 2026

| Wersja | Złapane nadużycia | Recall | Precyzja | Recall ważony wartością | Złapana wartość | Blokady | Uczciwe blokady |
|---|---|---|---|---|---|---|---|
| Nadużycia v2, hybryda | 66,00 z 225 | 29,3% | 0,73% | 75,8% | 245 246,28 zł | 102 | 95 |
| Nadużycia v0 (RULES-22) | 41,86 z 225 | 18,6% | 0,46% | 29,8% | 96 451,94 zł | 564 | 550 |
| Nadużycia v2, Isolation Forest | 65,00 z 225 | 28,9% | 0,72% | 75,7% | 244 910,07 zł | 0 | 0 |
| Nadużycia v2, autoenkoder | 82,00 z 225 | 36,4% | 0,91% | 74,5% | 241 211,22 zł | 0 | 0 |
| linia bazowa: percentyl kwoty w swoim typie | 126,00 z 225 | 56,0% | 1,40% | 92,8% | 300 367,38 zł | 0 | 0 |

### Tabela 12. Hybryda: blokady według reguły i kolejka, Q1 2026

| Część | Zdarzenia | Z etykietą nadużycia | Bez etykiety (przy blokadach: uczciwe blokady) | Wartość nadużyć |
|---|---|---|---|---|
| blokady R05 | 66 | 5 | 61 | 5 149,32 zł |
| blokady R14 | 36 | 2 | 34 | 4 520,17 zł |
| blokady razem (R05 lub R14) | 102 | 7 | 95 | 9 669,49 zł |
| kolejka z Isolation Forest | 8 898,00 | 59,00 | 8 839,00 | – |

### Tabela 13. Sprawdziany uczciwych anomalii (U) i hybrydy (H, T)

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| U1 | Wzór „opinia albo polecenie z urządzenia z zamówieniem w 24 h, nowe dla punktów członka” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 9 z 100 (9,0%) wobec 0,021% | nie obalił |
| U2 | Wzór „duże zamówienie paletowe (kwota ≥ 10 × mediana konta)” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 27 z 100 (27,0%) wobec 0,726% | nie obalił |
| U3 | Wzór „druga karta po odmowie banku (≥ 2 karty w 24 h i ≥ 1 odmowa w 60 min)” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 10 z 100 (10,0%) wobec 0,432% | nie obalił |
| U4 | Wzór „konto wysyłało wcześniej na ≥ 3 różne adresy” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 0 z 100 (0,0%) wobec 0,897% | obalił |
| U5 | Wzór „zamówienie członka z płytkami premium ≥ 50% wartości netto” jest typowy dla uczciwych anomalii | odsetek wzoru w miejscach 31-130 (bez etykiety) wobec tła typów Q4 2025 | mniej niż 2 × tło albo p ≥ 0,01 | 0 z 100 (0,0%) wobec 1,750% | obalił |
| H1 | Blokady R05 i R14 dokładają nadużycia, których kolejka IF nie łapie | złapane hybrydy wobec v2_if | nie więcej niż v2_if | 66,00 wobec 65,00 | nie obalił |
| H2 | Blokada trafia nadużycie częściej niż miejsce w kolejce IF | odsetek nadużyć wśród blokad wobec kolejki | odsetek wśród blokad nie wyższy | 6,86% wobec 0,66% | nie obalił |
| H3 | Hybryda łapie więcej niż RULES-22 | złapane wobec v0 | nie więcej niż v0 | 66,00 wobec 41,86 | nie obalił |
| H4 | Hybryda łapie więcej niż linia kwoty | złapane wobec linii kwoty | nie więcej niż linia kwoty | 66,00 wobec 126,00 | obalił |
| T1 v2_hybryda | Wartość oczekiwana w remisach zgodna z losowaniami (`porownanie.py`) | jak dla innych wersji | jak dla innych wersji | 66,000 wobec 66,00 | nie obalił |
| T2 v2_hybryda | Lepiej niż los (`porownanie.py`) | jak dla innych wersji | jak dla innych wersji | 66,00 wobec 24 | nie obalił |

## SQL i kod

Wszystko odtwarzają polecenia z katalogu głównego repozytorium (baza `glazurex.duckdb` i tabela `cechy_zdarzen` muszą
istnieć, docs/c2_cechy.md):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_if.model    # uczenie lasu izolacji (ok. 10 s)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v2_ae.model    # uczenie autoenkodera (ok. 30 min)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie        # tabela 2 (bez linii kwoty), T1, T2
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_anomalie       # A1-A6, tabele 1-7 (ok. 30 min)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_hybryda         # tabele 8-13, U1-U5, H1-H4 (ok. 10 s)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v2_if --wersja v2_ae
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v2_hybryda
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
| Hybryda: blokady z R05 albo R14 (`reguly_trafione`), priorytet z zapisanego `v2_if` | `api/api/ai/fraud_model/versions/v2_hybryda/model.py` |
| Tabele 8 i 8a (przegląd 30, „co odstaje”, układy wzorów) | `uczciwe_anomalie`, `co_odstaje`, `przeglad_wedlug_wzoru` w `api/api/ai/fraud_model/evals/c2_hybryda.py` |
| Tabele 9 i 10 (wzory U1-U5 w przeglądzie, powtórzeniu i tle; test dwumianowy) | `wzory`, `uczciwe_anomalie` w `c2_hybryda.py` (zapytanie `ZAPYTANIE_KONTEKSTU`: sposób dostawy, adresy wcześniej, udział premium) |
| Tabele 11 i 12 (hybryda, blokady według reguły, kolejka) | `hybryda` w `c2_hybryda.py`; miary top 100 z `porownanie.py` |
| Tabela 13 (werdykty U, H, T) | `werdykty` w `c2_hybryda.py` → `wyniki_c2_hybryda.json`, `tabele_c2_hybryda.md` |
| Przebiegi MLflow (eksperyment `fraud`, przebiegi `v2_if`, `v2_ae` z kopią modelu pod `model/`; `v2_hybryda` z kopią modelu `v2_if`) | `api/api/ai/fraud_model/evals/zapis_mlflow.py` |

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
