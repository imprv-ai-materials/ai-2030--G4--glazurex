# C2: Cechy grafu w modelu i dwa celowe przecieki: skąd fikcyjny zysk

Data raportu: 2026-12-08 · Wersje: Nadużycia v3, LightGBM z cechami grafu (`versions/v3_lgbm_graf`) oraz dwie wersje
z celowym przeciekiem, `v3_lgbm_przeciek_sasiedzi` i `v3_lgbm_przeciek_status` (w `evals/porownanie.md` z dopiskiem
„przeciek - nie wdrażać”) · Stan danych: eksport z 2026-09-30

## Wnioski

Model v3 z dodanymi ośmioma cechami grafu łapie w Q1 2026 w 100 zdarzeniach dziennie 161 z 225 nadużyć, wobec 145
w v3, a nadużyć punktowych 45 z 90 zamiast 32; wszystkie sprawdziany P0-P5 dały „nie obalił”, w tym niezależność od
ziarna (85,28-85,49% wspólnych zdarzeń) i kalibracja prawdopodobieństw. Wersja z przeciekiem (b), z dodanym statusem
zamówienia, pokazuje 173, ale ten zysk jest fikcyjny: status „chargeback” pojawia się dopiero, gdy bank zgłosi
oszustwo, i ma go każde z 30 nadużyć kartowych Q1 2026, a z wejściem, jakie miałby w chwili decyzji, ten sam model
łapie 144 i żadnego kartowego (Z2, Z3 nie obaliły). Wersja z przeciekiem (a), czyli sąsiedzi z etykietą z eksportu,
na teście wygląda niewinnie (160 wobec 161), ale nauczyła się opierać na etykietach z przyszłości i wdrożona łapałaby
151 (Z1 nie obalił), więc jest groźniejsza, bo nic w jej wyniku nie budzi podejrzeń. AUC pojedynczej cechy, policzone
na danych sprzed testu, wyłapuje przeciek (b) (status: AUC 1,0 dla nadużyć kartowych, Z4 nie obalił), ale próg 0,85
przekracza też uczciwa kwota zamówienia, a przecieku (a) ta miara nie widzi (0,548), więc wysokie AUC to sygnał do
sprawdzenia, kiedy wartość powstaje, a nie wyrok. Dla Glazurexu `v3_lgbm_graf` to najlepsza uczciwa wersja, wersji
z przeciekiem nie wolno wdrożyć (pilnuje tego test), a każdą nową kolumnę trzeba przed uczeniem sprawdzić pytaniem,
czy jej wartość istnieje w chwili decyzji.

## Tabele

**Jak liczę.**

- **Trzy nowe wersje.** Każda powtarza symulację wdrożenia z `docs/c2_lgbm.md`:
  - dzień wdrożenia T = 2026-01-01;
  - uczenie na zdarzeniach 2024-01-01 – 2025-06-30 z etykietami sprzed T;
  - wybór wariantu (wagi klas albo próbkowanie uczciwych zdarzeń) tą samą regułą na kalibracji 2025-07 – 2025-09
    i kalibracja Platta na tym samym okresie;
  - Q4 2025 wyłączony (embargo), test Q1 2026 z etykietami z eksportu;
  - te same parametry LightGBM, bez strojenia.

  Różnią się tylko cechami:
  - `v3_lgbm_graf`: cechy v3 i osiem cech grafu z `cechy_grafu` (`docs/c2_graf.md`), liczonych tylko z danych
    sprzed zdarzenia;
  - przeciek (a), `v3_lgbm_przeciek_sasiedzi`: zamiast „sąsiadów z etykietą znaną przed dniem zdarzenia” liczba
    sąsiadów, którzy w dniu eksportu mają jakąkolwiek etykietę, także tę, która przyszła później (tabela
    `przeciek_sasiedzi_eksport`);
  - przeciek (b), `v3_lgbm_przeciek_status`: `v3_lgbm_graf` i kolumna `esklep_zamowienia.status_zamowienia`, czyli
    stan zamówienia w dniu eksportu (zrealizowane, anulowane, zwrot, chargeback, wstrzymane).
- **Top 100 dziennie**: ta sama miara i ten sam zbiór co we wszystkich wersjach Nadużyć (`evals/porownanie.py`):
  127 181 zdarzeń Q1 2026, 225 nadużyć.
- **„Bez przecieku na wejściu”**: ten sam zapisany model z przeciekiem dostaje na Q1 2026 dane, jakie miałby w chwili
  decyzji. W wersji (a) w miejsce cechy z eksportu wchodzi jej uczciwa wersja, w wersji (b) status jest pusty, bo
  w chwili decyzji żadnego z tych statusów jeszcze nie ma. Tyle wersja z przeciekiem łapałaby naprawdę po wdrożeniu.
- **AUC pojedynczej cechy** mówi, jak dobrze sama jedna cecha odróżnia nadużycia od reszty (0,5 = wcale, 1 = bez
  błędu). Liczę je na zdarzeniach sprzed testu, 2024-01-01 – 2025-09-30, z etykietami sprzed T, czyli na tym, na czym
  modele się uczą i wybierają wariant. Ogółem: wszystkie zdarzenia i każda etykieta. W każdym rodzaju nadużycia
  tylko zdarzenia, które mogą je mieć: karta, BLIK i raty wśród zamówień z tą metodą, zwrot wśród zwrotów, punkty
  wśród operacji punktowych. Liczba bez wartości liczy się jak najmniejsza. Kategoria dostaje stopę nadużyć swojej
  wartości. Podaję wyższe z AUC i 1 − AUC, a kierunek jest w `tabele_c2_przecieki.md`. Cechy to 10 o największym
  zysku podziałów (gain) w każdej z trzech wersji (razem 15 różnych).

### Tabela 1. Sprawdziany

Hipotezy i progi zapisałem w opisie `evals/c2_przecieki.py` przed jego pierwszym uruchomieniem. Wcześniej widziałem
tylko wyniki wyboru wariantu na kalibracji (tabela 4), wypisane przy uczeniu wersji. T1 i T2 liczy `porownanie.py`.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| P0 | `v3_lgbm_graf` nie widzi przyszłości | zdarzenia i nadużycia w artefaktach wobec liczb z bazy (okresy i etykiety sprzed T) | którakolwiek różnica | uczenie 618 369 i 1 110, kalibracja 132 696 i 233 w obu źródłach | nie obalił |
| P1 | Cechy grafu poprawiają v3 | złapane w top 100 dziennie w Q1 2026 (tabela 2) | nie więcej niż 145 (v3) | 161 | nie obalił |
| P2 | Cechy grafu poprawiają nadużycia punktowe | złapane nadużycia punktowe (tabela 3) | nie więcej niż 32 (v3) | 45 | nie obalił |
| P3 | `v3_lgbm_graf` lepsza niż kolejka z samej kwoty | jak P1 | nie więcej niż 125,5 | 161 | nie obalił |
| P4 | Priorytet to prawdopodobieństwo | suma priorytetów wybranych w Q1 2026 wobec złapanych | poza sumą ± 1,96 odchylenia | 161 wobec 175,28 (przedział 151,76-198,81) | nie obalił |
| P5 | Kolejka nie zależy od ziarna | wariant uczony z ziarnem 1 i 2; wspólne zdarzenia w top 100 dnia na kalibracji | średnio mniej niż 70% | 85,49% i 85,28% | nie obalił |
| T1, T2 | Wartość oczekiwana poprawna; lepiej niż los | `porownanie.py`, dla każdej z trzech wersji | jak w `porownanie.py` | 97,5. percentyl losowań 24 | nie obalił (wszystkie trzy) |
| Z1 | Zysk wersji (a) to przeciek | ten sam model (a) z uczciwą liczbą sąsiadów z etykietą na wejściu (tabela 2) | więcej niż 161 + 5 | 151 | nie obalił |
| Z2 | Zysk wersji (b) to przeciek | ten sam model (b) z pustym statusem na wejściu (tabela 2) | więcej niż 161 + 5 | 144 | nie obalił |
| Z3 | Zysk wersji (b) to nadużycia kartowe | przyrost złapanych wobec `v3_lgbm_graf` według rodzaju (tabela 3) | kartowe mniej niż połowa przyrostu | przyrost 12, w tym kartowe 7 | nie obalił |
| Z4 | AUC pojedynczej cechy wykrywa przeciek (b) przed testem | AUC statusu dla nadużyć kartowych wśród zamówień kartą (tabela 6) | nie więcej niż 0,85 | 1,0 | nie obalił |

### Tabela 2. Top 100 dziennie w Q1 2026

| Wersja | Złapane z 225 | Recall | Precyzja | Recall ważony wartością |
|---|---|---|---|---|
| Nadużycia v3 (`v3_lgbm`) | 145 | 64,4% | 1,61% | 94,1% |
| **v3 z cechami grafu (`v3_lgbm_graf`)** | **161** | **71,6%** | **1,79%** | **94,7%** |
| v3 z grafem, wariant z wagami klas (odrzucony na kalibracji) | 149 | 66,2% | 1,66% | 89,8% |
| przeciek (a): sąsiedzi z etykietą z eksportu, PRZECIEK | 160 | 71,1% | 1,78% | 94,4% |
| ten sam model (a) bez przecieku na wejściu | 151 | 67,1% | 1,68% | 94,1% |
| przeciek (b): status zamówienia z eksportu, PRZECIEK | 173 | 76,9% | 1,92% | 96,1% |
| ten sam model (b) bez przecieku na wejściu | 144 | 64,0% | 1,60% | 85,4% |
| kolejka z samej kwoty | 125,5 | 55,8% | 1,39% | 93,0% |

### Tabela 3. Złapane w Q1 2026 według rodzaju nadużycia

W nagłówku liczba nadużyć danego rodzaju w Q1 2026. Dla v3 bez grafu znamy tylko podział według typu zdarzenia
(`docs/c2_lgbm.md`, tabela 5: zwroty 35, operacje punktowe 32, zamówienia razem 78).

| Wersja | karta (30) | BLIK (40) | raty (25) | zwrot (40) | punkty (90) |
|---|---|---|---|---|---|
| v3 z cechami grafu | 23 | 34 | 23 | 36 | 45 |
| v3 z grafem, wariant z wagami klas | 19 | 33 | 21 | 32 | 44 |
| przeciek (a) | 23 | 34 | 22 | 36 | 45 |
| przeciek (a) bez przecieku na wejściu | 23 | 32 | 22 | 36 | 38 |
| przeciek (b) | 30 | 35 | 23 | 36 | 49 |
| przeciek (b) bez przecieku na wejściu | 0 | 36 | 24 | 36 | 48 |
| kolejka z samej kwoty | 19 | 24 | 23 | 19 | 40,5 |

### Tabela 4. Wybór wariantu na kalibracji (2025-07 – 2025-09, etykiety sprzed T; złapane z 233)

| Wersja | Wagi klas | Próbkowanie uczciwych | Wybrany |
|---|---|---|---|
| v3 z cechami grafu | 173 | 181 | próbkowanie |
| przeciek (a) | 178 | 184 | próbkowanie |
| przeciek (b) | 175 | 192 | próbkowanie |

Przeciek wygląda dobrze już na kalibracji (wersja b: 192 wobec 181 bez przecieku), bo status i etykiety z eksportu
skażają ten okres tak samo jak test. Sama kalibracja przecieku nie wykryje.

### Tabela 5. Skąd zysk: ile zdarzeń niesie wiedzę z przyszłości

„Uczenie” to zdarzenia 2024-01-01 – 2025-06-30 (etykiety sprzed T), Q1 2026 to zbiór testowy (etykiety z eksportu).

| Cecha | Okres | Zdarzenia z wartością | W tym nadużycia | Wszystkie nadużycia okresu |
|---|---|---|---|---|
| sąsiedzi z etykietą z eksportu > 0 (przeciek a) | uczenie | 1 278 | 82 | 1 110 |
| sąsiedzi z etykietą sprzed dnia zdarzenia > 0 (uczciwa) | uczenie | 162 | 21 | 1 110 |
| sąsiedzi z etykietą z eksportu > 0 (przeciek a) | Q1 2026 | 305 | 56 | 225 |
| sąsiedzi z etykietą sprzed dnia zdarzenia > 0 (uczciwa) | Q1 2026 | 140 | 25 | 225 |
| status „chargeback” (przeciek b) | Q1 2026 | 30 | 30 | 225 |

Statusy zamówień Q1 2026 według rodzaju nadużycia (stan na eksport):

| Status | Nadużycie kartowe | BLIK | raty | Bez etykiety |
|---|---|---|---|---|
| chargeback | 30 | 0 | 0 | 0 |
| zrealizowane | 0 | 36 | 20 | 60 680 |
| anulowane | 0 | 4 | 4 | 2 303 |
| zwrot | 0 | 0 | 1 | 8 819 |

**Skąd fikcyjny zysk, prostym językiem.**

*Przeciek (b), status zamówienia.* Kolumna `status_zamowienia` to stan zamówienia w dniu eksportu, a nie w chwili,
w której analityk mógłby je zatrzymać. Status „chargeback” zamówienie dostaje dopiero wtedy, gdy bank zgłosi
oszustwo, czyli zwykle po około dwóch miesiącach (połowa chargebacków po 59 dniach, `docs/c2_dojrzalosc.md`). W danych
ma go każde z 30 nadużyć kartowych Q1 2026 i żadne inne zamówienie. Model nauczył się więc prostej reguły: „chargeback
to oszustwo”. Na teście dostaje odpowiedź w pytaniu i łapie wszystkie 30 kart, a przy okazji więcej punktowych (49 zamiast 45).
W chwili decyzji status jest jeszcze pusty i model nie tylko traci tę podpowiedź, ale gubi się zupełnie: przestaje
widzieć nadużycia kartowe (0 z 30). Prawdopodobnie przypisał cały sygnał nadużycia kartowego statusowi, więc
zamówienie kartą bez statusu wygląda dla niego zwyczajnie (niesprawdzone). Zamiast pokazanych 173 łapałby po
wdrożeniu 144, wobec 161 w wersji uczciwej.

*Przeciek (a), sąsiedzi z etykietą z eksportu.* Uczciwa cecha liczy sąsiadów, których nadużycie było już potwierdzone
przed dniem zdarzenia. Wersja z przeciekiem liczy też etykiety, które przyszły później, w tym etykiety innych kont z tej
samej grupy oszustów, oznaczonych tygodnie po fakcie. W danych do uczenia taki „sąsiad z etykietą” ma 1 278 zdarzeń
zamiast 162 i 82 nadużycia zamiast 21. Model oparł się więc na wiedzy, której w chwili decyzji nie ma. Na teście nie
widać tego w wyniku (160 wobec 161). Prawdopodobnie te same grupy kont pokazuje już sama struktura grafu: wspólne
urządzenia i wielkość komponentu (niesprawdzone). Wdrożony model dostałby jednak uczciwą, rzadszą cechę i łapałby
151, wobec 161 w wersji uczciwej. Ten przeciek jest groźniejszy od (b), bo nie zawyża wyniku na tyle, żeby ktoś się
zaniepokoił.

### Tabela 6. AUC pojedynczej cechy (2024-01-01 – 2025-09-30, etykiety sprzed T)

Pogrubione: powyżej 0,85. W nawiasie przy nazwie: w których wersjach cecha jest wśród 10 o największym zysku podziałów
(G = `v3_lgbm_graf`, A = przeciek a, B = przeciek b). Typ zdarzenia i metoda płatności są stałe w obrębie rodzaju
nadużycia, więc tam mają 0,5.

| Cecha | Ogółem | karta | BLIK | raty | zwrot | punkty |
|---|---|---|---|---|---|---|
| kwota_pln (G, A, B) | **0,881** | **0,912** | **0,913** | **0,973** | 0,786 | **0,910** |
| typ_zdarzenia (G, A, B) | 0,734 | 0,5 | 0,5 | 0,5 | 0,5 | 0,5 |
| metoda_platnosci (G, A, B) | 0,695 | 0,5 | 0,5 | 0,5 | 0,5 | 0,5 |
| kwota_do_mediany_konta (G, A, B) | 0,570 | 0,689 | **0,893** | 0,723 | 0,623 | 0,535 |
| wiek_najmlodszego_konta_dni (G, A, B) | 0,633 | 0,822 | 0,609 | 0,740 | 0,625 | 0,633 |
| wiek_konta_dni (G, A, B) | 0,659 | 0,785 | 0,624 | 0,753 | 0,610 | 0,661 |
| wezly_komponentu (G) | 0,635 | 0,806 | 0,580 | 0,525 | 0,515 | 0,724 |
| rodzaj_zdarzenia (G) | 0,735 | 0,5 | 0,5 | 0,5 | 0,5 | 0,615 |
| polecenia_czlonka_bez_weryfikacji (G) | 0,703 | 0,732 | 0,614 | 0,770 | 0,680 | 0,500 |
| wczesniejsze_zdarzenia_konta (G) | 0,583 | 0,714 | 0,611 | 0,736 | 0,525 | 0,679 |
| zwroty_konta_90d (A, B) | 0,667 | 0,518 | 0,504 | 0,512 | 0,660 | 0,5 |
| sasiedzi_z_etykieta_eksport (A, przeciek) | 0,548 | 0,636 | 0,533 | 0,501 | 0,530 | 0,639 |
| nowe_urzadzenie_konta (A, B) | 0,620 | 0,706 | 0,828 | 0,719 | 0,5 | 0,678 |
| karty_konta_24h (A, B) | 0,583 | 0,643 | 0,500 | 0,500 | 0,501 | 0,5 |
| status_zamowienia (B, przeciek) | 0,691 | **1,0** | 0,558 | 0,580 | 0,5 | 0,5 |

Jak to czytać:
- **Status zamówienia przy nadużyciach kartowych ma AUC dokładnie 1,0.** Sama ta kolumna bezbłędnie oddziela oszustwo
  od reszty, a w danych o nadużyciach to prawie zawsze znaczy, że kolumna zawiera odpowiedź. Ogółem ma tylko 0,691, bo
  nadużycia BLIK i ratalne mają status „zrealizowane” jak uczciwe zamówienia. Dlatego AUC trzeba liczyć osobno
  w każdym rodzaju nadużycia: ogólna liczba ukryłaby ten przeciek.
- **Kwota przekracza 0,85 w czterech rodzajach i ogółem, ale nie jest przeciekiem.** Kwotę znamy w chwili zamówienia,
  a oszuści wybierają drogie zamówienia i wymiany. To samo z kwotą względem zwykłej kwoty konta przy BLIK (0,893).
  Flaga 0,85 każe zapytać, kiedy wartość powstaje; tu odpowiedź brzmi „w chwili decyzji”.
- **Cecha z przeciekiem (a) ma niskie AUC (0,548 ogółem, najwyżej 0,639).** W danych do uczenia jest niezerowa tylko
  przy 1 278 z 618 369 zdarzeń (tabele 1 i 5), więc sama słabo porządkuje wszystkie. AUC pojedynczej cechy nie wykrywa rzadkich przecieków.
  Wykrywa je tylko pytanie o czas powstania wartości i porównanie „z przeciekiem / bez przecieku na wejściu”
  (tabela 2).

### Tabela 7. Dziesięć cech o największym zysku podziałów w każdej wersji

| Miejsce | v3 z cechami grafu | przeciek (a) | przeciek (b) |
|---|---|---|---|
| 1 | kwota_pln | kwota_pln | kwota_pln |
| 2 | typ_zdarzenia | typ_zdarzenia | **status_zamowienia** |
| 3 | metoda_platnosci | metoda_platnosci | metoda_platnosci |
| 4 | kwota_do_mediany_konta | kwota_do_mediany_konta | typ_zdarzenia |
| 5 | wiek_najmlodszego_konta_dni | wiek_konta_dni | kwota_do_mediany_konta |
| 6 | wiek_konta_dni | wiek_najmlodszego_konta_dni | wiek_konta_dni |
| 7 | wezly_komponentu | zwroty_konta_90d | nowe_urzadzenie_konta |
| 8 | rodzaj_zdarzenia | **sasiedzi_z_etykieta_eksport** | zwroty_konta_90d |
| 9 | polecenia_czlonka_bez_weryfikacji | nowe_urzadzenie_konta | wiek_najmlodszego_konta_dni |
| 10 | wczesniejsze_zdarzenia_konta | karty_konta_24h | karty_konta_24h |

Status zamówienia od razu wskoczył na drugie miejsce, a cecha z przeciekiem (a) na ósme. W uczciwej wersji z grafu
weszły wiek najmłodszego konta w komponencie (5. miejsce) i liczba węzłów komponentu (7.).

## SQL i kod

Wszystko odtwarzają polecenia z katalogu głównego repozytorium. Potrzebne są tabele `cechy_zdarzen` i `cechy_grafu`
(`docs/c2_cechy.md`, `docs/c2_graf.md`):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.cecha  # tabela przecieku (a)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_graf.model               # uczenie i zapis
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.model
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_status.model
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie       # tabela 2 (wersje), T1, T2
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_przecieki     # tabele 1-7
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v3_lgbm_graf  # i dwie pozostałe
```

- `versions/v3_lgbm_graf/model.py`: klasa `Model` (LightGBM z v3, listy cech `LICZBOWE` i `KATEGORIE` i zapytanie
  `zapytanie_cech` jako atrybuty klasy) i wspólne funkcje rodziny (`ucz_i_zapisz`, `priorytety_modulu`,
  `main_modulu`). Moduł `versions/v3_lgbm` jest bez zmian.
- `versions/v3_lgbm_przeciek_sasiedzi/`: `cecha.py` liczy graf z `ai/fraud_model/graf/budowa.py`, w którym każda
  etykieta z eksportu jest „znana od zawsze”, i zapisuje `przeciek_sasiedzi_eksport`; `model.py` podmienia cechę
  i daje `bez_przecieku` (uczciwa cecha na wejściu).
- `versions/v3_lgbm_przeciek_status/model.py`: dodaje status zamówienia i daje `bez_przecieku` (pusty status).
- Obie wersje z przeciekiem mają `NIE_WDRAZAC = True` i dopisek w nazwie. Test `api/tests/test_przecieki.py` pilnuje,
  żeby `current.yaml` nie wskazywał żadnej z nich.
- `evals/c2_przecieki.py`: sprawdziany P0-P5 i Z1-Z4, podział według rodzaju nadużycia (`wedlug_rodzaju`), tabela 5
  (`opis_cechy`) i AUC (`auc_cechy`, `tabela_auc`, `grupa_rodzaju`). Wyniki: `evals/wyniki_c2_przecieki.json`
  i `evals/tabele_c2_przecieki.md`.

### Cechy wersji (`Model.zapytanie_cech`; `$od`, `$do` = okres)

`v3_lgbm_graf`:

```sql
SELECT c.*, g.konta_urzadzenia_30d, g.konta_karty_30d, g.wezly_komponentu, g.konta_komponentu,
       g.polecenia_w_komponencie, g.wiek_najmlodszego_konta_dni, g.sasiedzi_30d, g.sasiedzi_z_etykieta
FROM cechy_zdarzen c
JOIN cechy_grafu g USING (id_zdarzenia)
WHERE c.czas_lokalny >= $od::TIMESTAMP AND c.czas_lokalny < $do::TIMESTAMP
ORDER BY c.id_zdarzenia
```

Przeciek (a) dokłada `p.sasiedzi_z_etykieta_eksport` z `JOIN przeciek_sasiedzi_eksport p USING (id_zdarzenia)`.
Przeciek (b) dokłada `z.status_zamowienia` z:

```sql
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
LEFT JOIN esklep_zamowienia z ON r.typ_zdarzenia = 'zamowienie' AND z.id_zamowienia = r.id_zrodla
```

### Rodzaj nadużycia zdarzeń (tabele 3, 5, 6)

Q1 2026: `$przed` = 2026-10-01 (etykiety z eksportu). AUC i uczenie: `$od` = 2024-01-01, `$do` = 2025-10-01,
`$przed` = 2026-01-01 (T).

```sql
SELECT r.id_zdarzenia, e.typ_naduzycia
FROM ryzyko_zdarzenia r
JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
  AND e.data_etykiety < $przed::DATE
```

Pozostałe zapytania (zbiór oceny top 100, etykiety sprzed T) są opisane w `docs/c2_lgbm.md`, „SQL i kod”.

## Pytania

- Czy prowadzący awansuje `v3_lgbm_graf` w `current.yaml`? To najlepsza uczciwa wersja (161 z 225). Telefon w grafie
  to jednak stan kartoteki na eksport bez historii (`docs/c2_graf.md`), czego danymi nie da się sprawdzić.
- Czy w potoku cech ma powstać stała kontrola „kiedy ta wartość powstaje”: lista kolumn ze stanem na eksport
  (CLAUDE.md, „Stan na eksport”), których żaden model nie może dostać? Dziś pilnuje tego tylko przegląd kodu.
