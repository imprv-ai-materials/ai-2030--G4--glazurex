# Kolejka analityka, eksploracja i comiesięczny retrening (Nadużycia v4)

Raport z 2026-12-09. Wersje: reguła kolejki od 2026-12-09 na p z `v4_kalibracja_typow` (aktywna w `current.yaml`),
`v4_retrening` (nowy katalog modelu). Stan danych: eksport z 2026-09-30. Ocena na Q1 2026 (2026-01-01 – 2026-03-31,
czas lokalny) z etykietami na dzień eksportu, ten sam zbiór co w `evals/porownanie.md`.

## Wnioski

1. Kolejka analityka działa od początku do końca. Codziennie o 00:30 Inngest układa 100 zgłoszeń z wczoraj: 95 według
   oczekiwanej straty p × L i 5 losowych. Ekran `ui/` (/kolejka) pokazuje typ, kwotę, trzy powody, mini-graf
   powiązanych kont i przyciski „Oszustwo” / „Uczciwe”. Każda decyzja trafia do tabeli `decyzje_analitykow`.
   Ani ekran, ani API nie wydaje p, straty ani znacznika eksploracji (testy E3a).
2. Nowa reguła wypełnia 95 miejsc, a remis rozstrzyga surowym wynikiem modelu. W Q1 2026 złapała w kolejce
   91 nadużyć. Przy remisie rozstrzyganym czasem zdarzenia byłoby ich 90, a przy losowym średnio 89,34 (D11: nie
   obalił). Sposób rozstrzygania remisu ma znaczenie: przez schodki kalibracji remis decyduje o 37 z 95 miejsc
   dziennie. Według rachunku kosztu przegląd nie opłaca się w 79 z 95 miejsc dziennie. Tylko to raportujemy, bo
   zespół zostaje bez zmian.
3. Eksploracja w zamówionej postaci jest tania (0,8% nadużyć mniej w kolejce, E1: nie obalił), ale prawie nic nie
   daje. 5 zdarzeń losowanych dziennie spośród średnio 1 316 przepuszczonych przynosi średnio 0,25 etykiety
   nadużycia na kwartał (E2: obalił). Analityk łatwo je rozpozna po małej kwocie i typie (AUC 0,95, E3: obalił).
4. Comiesięczny retrening na zdarzeniach starszych niż 120 dni łapie w top 100 dziennie tyle samo co
   `v4_kalibracja_typow`: 190,82 wobec 189,48 nadużyć, przedział różnicy od −6,32 do 8,52 (R2: nie obalił).
   Jest skalibrowany podobnie (R3) i nie widzi danych z przyszłości (R1). W danych retreningu jest co najmniej 99,59%
   etykiet, ale w ratach tylko 96,77% (R4: nie obalił).
5. Codzienny raport dojrzałości etykiet daje te same liczby co raport `docs/c2_dojrzalosc.md` (M1: nie obalił).
   Decyzji analityków z nowej kolejki jeszcze nie ma, więc ich wpływu na retrening nie policzono. Aktywnym modelem
   zostaje `v4_kalibracja_typow`, dopóki właściciel nie zdecyduje o awansie `v4_retrening`.

## Tabele

### 1. Co powstało

| Część | Co robi | Gdzie |
|---|---|---|
| Reguła kolejki | blokada, gdy p > K / (L + K); kolejka: 95 dziennie po p × L, remis surowym wynikiem LightGBM, warunek kosztu tylko w raporcie; 5 miejsc eksploracji | `api/api/contexts_boundaries/ryzyko_bc/decyzja.py`, `zalozenia.yaml` (sekcja `decyzja`) |
| Kolejka dnia | 100 zgłoszeń: ranking i 5 losowych spośród przepuszczonych (ziarno = dzień RRRRMMDD) na losowych miejscach; trzy powody i mini-graf; w bazie znacznik `eksploracja`, p, p × L, miejsce w rankingu | `ryzyko_bc/kolejka.py`, tabela `kolejka_analityka` w `ryzyko_operacje.duckdb` |
| Decyzje analityków | kto, kiedy, decyzja (`oszustwo` / `uczciwe`), powód; obowiązuje ostatnia; kolejki z decyzjami nikt nie podmieni | tabela `decyzje_analitykow`; `POST /kolejka/{id}/decyzja` |
| Ekran | lista 100 zgłoszeń, wybór analityka, przyciski, powód; bez p, straty i eksploracji | `ui/app/kolejka/`, `ui/components/ZgloszenieKolejki.tsx`, `MiniGraf.tsx`, `DecyzjaAnalityka.tsx` |
| Inngest | kolejka dnia (00:30), raport dojrzałości (06:00), retrening 1. dnia miesiąca (03:00); każdą funkcję da się też uruchomić zdarzeniem | `api/api/inngest_app.py` |
| Retrening | model uczony od nowa 1. dnia miesiąca T na zdarzeniach starszych niż T − 120 dni, z etykietami i decyzjami „oszustwo” sprzed T | `api/api/ai/fraud_model/versions/v4_retrening/`, `ryzyko_bc/retrening.py` |
| Raport dojrzałości | 9 ostatnich miesięcy: znane i szacowane nadużycia, krzywe dojrzałości typów, decyzje analityków | `ryzyko_bc/dojrzalosc.py`, tabele `dojrzalosc_*` w `ryzyko_operacje.duckdb` |

Kolejka na 2026-09-30, ostatni dzień danych, zbudowana kodem produkcji: 100 zgłoszeń, w tym 5 z eksploracji na
miejscach 16, 38, 46, 55 i 70. Na liście jest tylko 17 różnych wartości p (schodki kalibracji), a największy
mini-graf ma 7 węzłów. W 75 ze 100 miejsc przegląd nie spełnia warunku kosztu. Decyzji analityków jest 0
(zapytanie 1).

### 2. Reguła od 2026-12-09 na Q1 2026

K = 521,67 zł; L: zamówienie 2 859,19 zł, zwrot 849,24 zł, punkty 199,96 zł; koszt przeglądu 19,1748 zł; skuteczność
analityka 0,92. Złapane w kolejce = 0,92 × nadużycia w kolejce, a zatrzymane to blokady nadużyć plus złapane
w kolejce. Kolumna `v4_retrening` to ta sama reguła na p z retreningu. Ta kolumna jest **niesprawdzona** (bez
sprawdzianu zapisanego przed oceną), więc nie wyciągam z niej wniosku.

| Miara | p z `v4_kalibracja_typow` (aktywny) | p z `v4_retrening` (niesprawdzone) |
|---|---|---|
| blokady (nadużycia / uczciwe) | 162 (71 / 91) | 132 (71 / 61) |
| blokady w piątek 18:00-24:00 (nadużycia / uczciwe) | 12 (2 / 10) | 9 (1 / 8) |
| kolejka | 8 550 (95 dziennie, 90 z 90 dni pełnych) | 8 550 |
| nadużycia w kolejce | 91 | 104 |
| złapane w kolejce | 83,72 | 95,68 |
| zatrzymane nadużycia (z 225) | 154,72 | 166,68 |
| zatrzymana wartość | 298 981,00 zł | 304 094,80 zł |
| recall ważony wartością | 92,4% | 94,0% |
| koszt całkowity (uczciwe blokady × K + przeglądy × koszt + niezatrzymana wartość) | 236 024,02 zł | 215 260,11 zł |
| koszt przy stałym zespole (pensje 4 etatów zamiast kosztu przeglądów) | 240 079,49 zł | 219 315,58 zł |

### 3. Warunek kosztu przeglądu (tylko raport)

Warunek: p × L × 0,92 > 19,1748 zł. Od 2026-12-09 kolejka wypełnia wszystkie 95 miejsc bez względu na niego.

| Kolejka Q1 2026 | Miejsca poniżej warunku | Dziennie | Nadużycia w tych miejscach | Ich wartość | Przeglądy tych miejsc według kosztu przeglądu |
|---|---|---|---|---|---|
| 8 550 | 7 142 | 79,36 | 35 | 20 123,79 zł | 136 946,41 zł |

Wartość przeglądów to wynik wzoru: liczba przeglądów × koszt przeglądu (4 etaty × koszt etatu / przeglądy w 2025).
Zespół zostaje, więc pensji to nie zmienia. Te przeglądy łapią 35 nadużyć, których bez nich nikt by nie zatrzymał.

### 4. Remis na granicy kolejki (D11)

| Rozstrzyganie remisu | Nadużycia w kolejce | Ich wartość |
|---|---|---|
| surowy wynik LightGBM (od 2026-12-09) | 91 | 87 592,96 zł |
| czas zdarzenia (reguła sprzed 2026-12-09) | 90 | 87 256,75 zł |
| los, wartość oczekiwana (linia bazowa) | 89,34 | 86 459,16 zł |

| Dni z remisem na granicy | Miejsca rozstrzygane remisem | Dziennie | Zdarzenia w grupach remisu | Nadużycia w nich |
|---|---|---|---|---|
| 90 z 90 | 3 327 | 36,97 | 7 436 | 9 |

### 5. Eksploracja: koszt i pożytek (E1, E2)

| Kolejka | Nadużycia z etykietą | Ich wartość |
|---|---|---|
| 100 z rankingu (bez eksploracji) | 92 | 88 426,26 zł |
| 95 z rankingu | 91 | 87 592,96 zł |
| 5 losowych dziennie, wartość oczekiwana | 0,249 | 67,39 zł |
| 5 losowych dziennie, losowanie produkcji (ziarno dnia) | 0 | 0,00 zł |
| 95 + 5 razem (oczekiwane) | 91,249 | 87 660,35 zł |
| strata wobec 100 z rankingu | 0,82% | 0,87% |

| Przepuszczone dziennie (średnio) | Nadużycia wśród przepuszczonych w Q1 2026 | Odsetek | Oczekiwane nadużycia w eksploracji na kwartał | 5.–95. percentyl z 10 000 losowań | Szansa na 0 w kwartale | Dni na jedną etykietę |
|---|---|---|---|---|---|---|
| 1 316,3 | 63 | 0,0532% | 0,249 | 0–1 | 78,3% | 361 |

### 6. Czy analityk rozpozna zgłoszenie z eksploracji (E3)

Kolejki 90 dni Q1 2026 złożone kodem produkcji: 9 000 zgłoszeń, w tym 450 z eksploracji (średnie miejsce na liście
48,3). Regresja logistyczna na tym, co widzi analityk, czyli kwocie, godzinie, typie, rodzaju i metodzie płatności,
odróżnia je z AUC 0,947 poza próbą. Sama kwota daje AUC 0,920. Mediana kwoty: eksploracja 80,54 zł, ranking
615,93 zł.

| Typ zgłoszenia | Eksploracja | Ranking |
|---|---|---|
| operacja punktowa | 36,0% | 2,8% |
| zamówienie, BLIK | 28,9% | 71,4% |
| zamówienie, karta | 14,0% | 8,8% |
| zamówienie, przy odbiorze | 3,6% | 0,1% |
| zamówienie, przelew | 11,8% | 0,0% |
| zamówienie, raty | 0,4% | 7,4% |
| zwrot | 5,3% | 9,5% |

### 7. Modele z retreningu (R1)

| T (dzień retreningu) | Zdarzenia przed | Ostatnie zdarzenie w danych modelu | Ostatnia data etykiety | Ostatnia decyzja analityka | Etykiety uczenia | Etykiety kalibracji | Zdarzenia uczenia | Do oceny Q1 2026 | Naruszenie |
|---|---|---|---|---|---|---|---|---|---|
| 2026-01-01 | 2025-09-03 | 2025-09-02 23:59:57 | 2025-12-31 | brak | 1 023 | 246 | 571 661 | tak | nie |
| 2026-02-01 | 2025-10-04 | 2025-10-03 23:57:27 | 2026-01-31 | brak | 1 115 | 241 | 622 633 | tak | nie |
| 2026-03-01 | 2025-11-01 | 2025-10-31 23:59:14 | 2026-02-28 | brak | 1 188 | 244 | 661 609 | tak | nie |
| 2026-10-01 | 2026-06-03 | 2026-06-02 23:55:24 | 2026-09-29 | brak | 1 707 | 289 | 950 122 | nie (bieżący) | nie |

Decyzje analityków „oszustwo” w danych tych modeli: 0. Kolejka działa od 2026-12-09, a dane kończą się
2026-09-30.

### 8. Retrening wobec jednego modelu (R2, R3)

Miara z `evals/porownanie.py`: 100 zdarzeń dziennie o najwyższym p, bez blokad.

| Wersja | Złapane w top 100 dziennie (z 225) | Recall | Recall ważony wartością | Brier × 10⁻³ | Suma p (etykiet 225) |
|---|---|---|---|---|---|
| `v4_retrening` (modele z 2026-01-01, 02-01, 03-01) | 190,82 | 84,8% | 96,0% | 1,3136 | 248,74 |
| `v4_kalibracja_typow` (jeden model, zdarzenia do 2025-09-30) | 189,48 | 84,2% | 94,6% | 1,2959 | 226,91 |
| różnica (retrening − v4), 95% przedział z 1 000 losowań dni | 1,35 (od −6,32 do 8,52) | | 4 490,92 zł (od −887,68 do 14 138,82 zł) | iloraz 1,0137 | |

Suma p w typach (retrening / v4 / etykiety): zamówienia 116,30 / 106,66 / 95, zwroty 57,36 / 53,06 / 40, operacje
punktowe 75,09 / 67,19 / 90.

### 9. Kompletność etykiet w danych retreningu (R4)

Odsetek etykiet znanych w dniu retreningu T wśród etykiet tych samych zdarzeń znanych w dniu eksportu.

| T | Okres | Zdarzenia | Wszystkie typy | Raty | Pozostałe typy |
|---|---|---|---|---|---|
| 2026-01-01 | kalibracja | 2025-06-03 – 2025-09-02 | 246 z 247 (99,6%) | 34 z 35 (97,14%) | 100% |
| 2026-01-01 | uczenie | 2024-01-01 – 2025-06-02 | 1 023 z 1 023 (100%) | 100% | 100% |
| 2026-02-01 | kalibracja | 2025-07-04 – 2025-10-03 | 241 z 242 (99,59%) | 30 z 31 (96,77%) | 100% |
| 2026-02-01 | uczenie | 2024-01-01 – 2025-07-03 | 1 115 z 1 115 (100%) | 100% | 100% |
| 2026-03-01 | kalibracja | 2025-08-01 – 2025-10-31 | 244 z 245 (99,59%) | 30 z 31 (96,77%) | 100% |
| 2026-03-01 | uczenie | 2024-01-01 – 2025-07-31 | 1 188 z 1 188 (100%) | 100% | 100% |

### 10. Raport dojrzałości etykiet z 2026-12-09 (odcięcie 2026-09-30)

To ten sam raport, który Inngest liczy codziennie o 06:00. Jest zapisany w `dojrzalosc_miesiace`.

| Miesiąc | Zdarzenia | Znane nadużycia | Szacunek | Przedział 90% | Doszło | Szacowana stopa | Decyzje analityków „oszustwo” |
|---|---|---|---|---|---|---|---|
| 2026-01 | 33 519 | 59 | 59,0 | 59–59 | 100% | 0,176% | 0 |
| 2026-02 | 40 314 | 71 | 71,0 | 71–71 | 100% | 0,176% | 0 |
| 2026-03 | 53 348 | 95 | 95,0 | 95–95 | 100% | 0,178% | 0 |
| 2026-04 | 53 354 | 96 | 96,0 | 96–96 | 100% | 0,180% | 0 |
| 2026-05 | 55 495 | 100 | 100,6 | 100–102 | 99,4% | 0,181% | 0 |
| 2026-06 | 53 504 | 95 | 97,8 | 95–102 | 97,2% | 0,183% | 0 |
| 2026-07 | 46 421 | 71 | 77,0 | 73–84 | 92,2% | 0,166% | 0 |
| 2026-08 | 46 048 | 60 | 83,0 | 74–93 | 72,3% | 0,180% | 0 |
| 2026-09 | 49 091 | 24 | 86,2 | 73–103 | 27,8% | 0,176% | 0 |

Krzywe dojrzałości z tego raportu, czyli odsetek etykiet znanych po d dniach od zdarzenia (kohorty bazowe
2025-04-01 – 2026-03-31):

| Typ | Po 30 dniach | Po 90 dniach | Po 120 dniach (próg retreningu) | Po 183 dniach |
|---|---|---|---|---|
| BLIK | 100% | 100% | 100% | 100% |
| karta | 8,93% | 86,61% | 100% | 100% |
| operacje punktowe | 43,13% | 100% | 100% | 100% |
| raty | 0% | 67,77% | 90,08% | 100% |
| zwrot | 100% | 100% | 100% | 100% |

### 11. Sprawdziany

Hipotezy i progi zapisałem w `api/api/ai/fraud_model/evals/c2_kolejka.py` przed pierwszym uruchomieniem. Wcześniej
widziałem już krzywe dojrzałości (w tym 90,08% dla rat po 120 dniach) i liczby etykiet w danych modeli z retreningu.
Dlatego R4 mierzy inną wielkość niż krzywa: etykiety, które retrening naprawdę dostał.

| Kod | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| D11 | surowy wynik dobrze rozstrzyga remis na granicy kolejki | nadużycia w kolejce 95 po p × L: remis surowym wynikiem wobec losu (wartość oczekiwana) i wobec czasu zdarzenia | mniej nadużyć niż wartość oczekiwana losu | 91 wobec 89,34 (czas: 90) | nie obalił |
| E1 | eksploracja jest tania | kolejka 95 + 5 losowych wobec 100 z rankingu, nadużycia i wartość | strata > 5% nadużyć albo wartości | 0,82% i 0,87% | nie obalił |
| E2 | eksploracja daje etykiety spoza rankingu | oczekiwane nadużycia wśród 5 losowych dziennie w Q1 2026, 10 000 losowań | mniej niż 3 w kwartale | 0,249; szansa na zero 78,3% | **obalił** |
| E3 | zgłoszeń z eksploracji nie da się odróżnić po treści ekranu | regresja logistyczna na polach ekranu, AUC poza próbą, 5 części po dniach | AUC > 0,70 | 0,947 | **obalił** |
| E3a | ekran i API nie zdradzają eksploracji, p ani straty | testy `api/tests/test_kolejka.py` (pola odpowiedzi API) i `ui/tests/kolejka.test.tsx` (treść karty); strona zbudowana na kopii bazy operacyjnej: 0 wystąpień „eksplor”, „losow”, „prawdopodob”, „oczekiwan”, „strata”, „wynik_surowy” i „miejsce_w_rankingu” w HTML razem z danymi dla przeglądarki | którekolwiek pole ukryte w odpowiedzi albo na stronie | testy przechodzą; 0 wystąpień | nie obalił |
| R1 | retrening nie widzi przyszłości | ostatnie zdarzenie, etykieta i decyzja w danych każdego modelu | zdarzenie z ostatnich 120 dni, etykieta albo decyzja z dnia T lub później | brak naruszeń w 4 modelach | nie obalił |
| R2 | comiesięczny retrening nie pogarsza wyboru | złapane w top 100 dziennie, różnica i 95% przedział (losowania dni) | górna granica przedziału < 0 | 1,35 (od −6,32 do 8,52) | nie obalił |
| R3 | p z retreningu jest skalibrowane nie gorzej | Brier score w Q1 2026 | Brier > 1,10 × Brier v4 | iloraz 1,0137 | nie obalił |
| R4 | 120 dni wystarcza, żeby etykiety w danych retreningu były prawie kompletne | znane w T / znane w eksporcie, okres kalibracji | < 95% w którymkolwiek T | najmniej 99,59% (raty 96,77%) | nie obalił |
| M1 | codzienny raport liczy to samo co `docs/c2_dojrzalosc.md` | raport z odcięciem 2026-09-30 wobec tabeli 4 z `wyniki_c2_dojrzalosc.json`, 63 komórki | jakakolwiek różnica | 0 różnic | nie obalił |

Czego nie policzono:
- Wpływu decyzji analityków na retrening, bo żadnej decyzji jeszcze nie ma. Drogę decyzji do etykiet (ostatnia
  decyzja sprzed T; „oszustwo” dodaje etykietę, „uczciwe” jej nie kasuje) sprawdzają testy
  `api/tests/test_retrening.py`.
- Odróżnialności eksploracji po powodach i mini-grafie, bo nie liczyłem ich dla wszystkich dni Q1 2026. Same pola
  z tabeli 6 wystarczają do AUC 0,947.
- Tego, czy niższy koszt reguły na p z `v4_retrening` (tabela 2) jest istotny. Ten wynik jest niesprawdzony.

### 12. Decyzje podjęte w tej wersji bez właściciela

| Decyzja | Dlaczego |
|---|---|
| Kolejka, decyzje i raporty dojrzałości są w osobnej bazie `ryzyko_operacje.duckdb` (poza gitem), a nie w `glazurex.duckdb` | budowa `glazurex.duckdb` od zera kasuje tabele pochodne, a decyzji analityków nie da się odtworzyć z `data/`; zapis z API nie blokuje bazy analitycznej |
| `POST /score` nie kieruje już zdarzeń do kolejki, tylko blokuje albo przepuszcza i podaje p × L | kolejka to dzienny ranking 95 miejsc, który da się ułożyć dopiero po końcu dnia; tryb awaryjny (R05 i R14) oznacza zdarzenie do kolejki jak dotąd |
| Eksploracja losuje spośród zdarzeń przepuszczonych (nie zablokowanych i nie z rankingu), ziarno = dzień | „spoza rankingu” w poleceniu; blokady i tak nie trafiają do analityka, a ziarno dnia pozwala odtworzyć listę |
| Retrening: wariant LightGBM (`probkowanie`) i parametry jak w `v3_lgbm_graf`, kalibracja ostatnie 92 dni dojrzałych zdarzeń | retrening ma powtarzać sprawdzony przepis na nowszych danych, a nie wybierać go od nowa co miesiąc |
| Decyzja „uczciwe” nie kasuje etykiety z `ryzyko_etykiety` | chargeback i zgłoszenie banku to mocniejszy dowód niż przegląd; takich sprzeczności jest dziś 0 |
| Model z retreningu nie staje się sam aktywny; `current.yaml` zostaje `v4_kalibracja_typow` | retrening nie jest istotnie lepszy (R2), a awans to decyzja właściciela |
| Dzień retreningu, kolejki i odcięcia raportu nie wychodzi poza koniec danych (2026-09-30) | dziś jest 2026-12-09, a danych po eksporcie nie ma; retrening „za grudzień” to T = 2026-10-01 |
| Analityk wybiera się z listy (zapamiętane w przeglądarce), bez logowania | logowania w projekcie nie ma; pytanie w odpowiedzi |

## SQL i kod

Kolejność jak w tabelach. Wszystko z katalogu głównego repozytorium.

Tabela 1, zapytanie 1: kolejka na 2026-09-30 i decyzje w bazie operacyjnej (DuckDB z `.venv`, tylko do odczytu):

```sql
-- ryzyko_operacje.duckdb
SELECT dzien, count(*) AS zgloszenia, count(*) FILTER (WHERE eksploracja) AS eksploracja,
       list(pozycja ORDER BY pozycja) FILTER (WHERE eksploracja) AS miejsca_eksploracji,
       count(*) FILTER (WHERE NOT oplaca_sie_przeglad) AS nie_oplaca_sie,
       any_value(wersja_modelu) AS wersja, count(DISTINCT p) AS rozne_p,
       max(json_array_length(graf::JSON->'wezly')) AS max_wezlow
FROM kolejka_analityka GROUP BY 1 ORDER BY 1;
SELECT count(*) FROM decyzje_analitykow;
```

Budowa tej kolejki (to samo robi funkcja Inngest `naduzycia-kolejka-dnia`):

```bash
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.kolejka --dzien 2026-09-30
```

Tabele 2–9 i 11: modele z retreningu do oceny, porównanie wersji i ocena kolejki:

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v4_retrening.model --ocena --miesiac 2026-10
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.porownanie      # wiersz v4_retrening, tabela 8
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_kolejka      # wyniki_c2_kolejka.json, tabele 2-11
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v4_retrening
```

- Tabela 2: `podsumowanie_reguly` w `api/api/ai/fraud_model/evals/c2_kolejka.py`, czyli `decyzja.decyduj` z parametrami
  z `parametry_decyzji` oraz `dzienne` i `podsumowanie` z `c2_decyzja.py`.
- Tabela 3: `warunek_kosztu`.
- Tabela 4: `sprawdzian_d11` i `remisy_na_granicy`. Linia bazowa „los” to `c2_decyzja.oczekiwane_w_kolejce`.
- Tabele 5 i 6: `kolejki_dni` (dla każdego dnia `ryzyko_bc/kolejka.wybierz`, kod produkcji), `sprawdzian_e1_e2`,
  `sprawdzian_e3`.
- Tabela 7: `sprawdzian_r1` czyta `api/api/ai/fraud_model/versions/v4_retrening/artefakty.json`. Te liczby zapisuje
  `retrenuj` z danych, które model naprawdę dostał.
- Tabela 8: `sprawdzian_r2_r3`; wiersz `v4_retrening` w `api/api/ai/fraud_model/evals/porownanie.md`.
- Tabela 9: `sprawdzian_r4`, zapytanie dla każdego T i okresu z `retr.okresy(T)`:

```sql
SELECT coalesce(e.typ_naduzycia, 'razem') AS typ,
       count(*) AS etykiety_w_eksporcie,
       count(*) FILTER (WHERE e.data_etykiety < $t::DATE) AS znane_w_T
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
WHERE timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') >= $od::TIMESTAMP
  AND timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC') < $do::TIMESTAMP
GROUP BY ROLLUP (e.typ_naduzycia)
ORDER BY typ = 'razem', typ;
```

Tabela 10: raport dojrzałości (to samo robi funkcja Inngest `naduzycia-dojrzalosc-etykiet`) i odczyt z bazy
operacyjnej:

```bash
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.dojrzalosc
```

```sql
-- ryzyko_operacje.duckdb
SELECT miesiac, zdarzenia, obserwowane, szacunek, przedzial_od, przedzial_do, doszlo_pct, stopa_szacowana_pct,
       decyzje_oszustwo
FROM dojrzalosc_miesiace WHERE dzien_raportu = DATE '2026-12-09' ORDER BY miesiac;
SELECT typ, dni, odsetek FROM dojrzalosc_krzywe
WHERE dzien_raportu = DATE '2026-12-09' AND dni IN (30, 90, 120, 183) ORDER BY typ, dni;
```

Sprawdzian M1 (`sprawdzian_m1`) liczy ten raport funkcją `dojrzalosc.policz` i porównuje go komórka po komórce
z `4_stopa_szacowana` w `api/api/ai/fraud_model/evals/wyniki_c2_dojrzalosc.json`.

Testy: `poetry run pytest api/tests/test_kolejka.py api/tests/test_retrening.py api/tests/test_inngest_app.py`
oraz `pnpm --dir ui test`.
