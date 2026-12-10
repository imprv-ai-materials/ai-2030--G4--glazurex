# C4: Liczenie palet bez trenowania: model wizyjno-językowy na klatkach klatki_v1

Data raportu: 2026-12-10 · Wersja: Liczenie palet v1 (`zero_shot_v1`, model `gpt-5.5-2026-04-23`) · Stan danych:
eksport z 2026-09-30

## Wnioski

Model `gpt-5.5-2026-04-23` bez żadnego trenowania, z jednym poleceniem, liczy palety i luźne kartony na 80 klatkach
`klatki_v1` ze średnim błędem bezwzględnym 0,51 palety i 1,74 kartonu na klatkę: przy klatkach do 5 obiektów 0,13
i 0,60 (23 z 30 klatek dokładnie), przy 6-15 obiektach 0,57 i 1,37, a powyżej 15 obiektów 1,00 i 4,00 (0 z 20
dokładnie). Odpowiedzi idą za prawdziwą liczbą (ρ Spearmana 0,949, S2 nie obalił), drugi przebieg daje prawie ten sam
błąd (S3 nie obalił), a błąd rośnie z liczbą obiektów (S4 nie obalił). Na klatkach z ponad 15 obiektami kartony model
liczy gorzej niż zgadywanie mediany przedziału bez patrzenia na obraz (4,00 wobec 3,45; S1 obalił), a na 8 z 80 klatek
podaje więcej palet i mniej kartonów niż prawda; na trzech obejrzanych klatkach liczył stos kartonów jako jeden karton
albo jako paletę (obserwacja, niesprawdzona). Dla Glazurexu znaczy to, że model może pomóc człowiekowi policzyć towar
na jednej klatce z małą liczbą obiektów, ale nie zastąpi licznika na dokach: myli się na gęstych klatkach i odpowiada
w medianie po 8,6 s na klatkę (30,7 s przy ponad 15 obiektach), a klip ma 450-1 800 klatek. Kosztu w pieniądzach nie
policzyłem, bo w repozytorium nie ma cennika modelu (tabela 6), a do liczenia przejazdów przez bramę potrzebny jest
detektor douczony na `klatki_anotacja`, dla którego ta wersja zostaje linią bazową.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/zero_shot/` (polecenie i kod w sekcji „SQL i kod”). Odpowiedzi
modelu leżą w `api/api/ai/detektor_dok/zero_shot/wyniki/zero_shot_v1/przebieg_1.jsonl` i `przebieg_2.jsonl` (jeden
wiersz na klatkę: palety, kartony, model, który odpowiedział, tokeny, czas), model i polecenie obok
w `konfiguracja.json`, a wyniki oceny w `ocena.json` i `tabele.md`.

Co porównuję: każda klatka idzie do modelu osobno, a model zwraca liczbę palet i luźnych kartonów w całym kadrze.
Prawdę daje `liczby_obiektow` (`palety`, `kartony`, `obiektow`, `gestosc`), czyli liczby policzone ręcznie do tych
klatek. Błąd to liczba modelu minus prawdziwa liczba, a MAE to średni błąd bezwzględny. Obiekty to palety + kartony,
a przedziały gęstości (≤ 5, 6-15, > 15 obiektów) pochodzą z kolumny `gestosc`. Wynik wersji to przebieg 1. Przebieg
2 (to samo polecenie, ten sam model) służy tylko do sprawdzianu powtarzalności S3. Trzy pierwsze klatki przebiegu 1
(V1-001 do V1-003) poszły w próbnym uruchomieniu kilka minut wcześniej, z tą samą konfiguracją.

Te klatki to zbiór oceny, a nie zbiór do strojenia. Polecenie napisałem raz, przed pierwszym przebiegiem, i nie
zmieniałem go po wynikach. Po ocenie obejrzałem 3 klatki z największym błędem (sekcja „Obserwacja” pod tabelą 11). Następne polecenie
napisane pod te błędy trzeba więc ocenić na innych klatkach, bo na `klatki_v1` miałoby wynik zawyżony.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w opisie `ocena.py` przed pierwszym przebiegiem. Werdykty liczy kod
(klucz `sprawdziany` w `ocena.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Model liczy lepiej niż linia bazowa, która zna przedział gęstości klatki, a nie widzi obrazu | MAE modelu wobec MAE mediany palet (kartonów) z pozostałych klatek tego samego przedziału, osobno dla palet i kartonów w każdym przedziale (tabele 4 i 7) | MAE modelu ≥ MAE linii bazowej | palety: 0,13 / 0,57 / 1,00 wobec 1,07 / 2,90 / 2,80; kartony: 0,60 / 1,37 / 4,00 wobec 1,03 / 3,03 / 3,45 (≤ 5 / 6-15 / > 15) | nie obalił w 5 z 6; obalił dla kartonów > 15 |
| S2 | Odpowiedzi modelu rosną razem z prawdziwą liczbą | ρ Spearmana na 80 klatkach wobec 10 000 permutacji odpowiedzi, test jednostronny (tabela 8) | p ≥ 0,01 | obiekty ρ 0,949, palety 0,874, kartony 0,816; wszystkie p < 0,001 | nie obalił |
| S3 | Wynik jest powtarzalny | MAE obiektów w przebiegu 2 wobec przebiegu 1 w każdym przedziale (tabela 9) | różnica > max(0,25; 25% MAE przebiegu 1) | różnice 0,03 / 0,10 / 0,10 przy progach 0,25 / 0,27 / 0,93; te same palety i kartony w obu przebiegach na 53 z 80 klatek | nie obalił |
| S4 | Błąd bezwzględny rośnie z liczbą obiektów na klatce | ρ Spearmana (\|błąd obiektów\|, prawdziwa liczba obiektów), permutacje jak w S2 (tabela 8) | p ≥ 0,01 | ρ 0,691, p < 0,001 | nie obalił |
| S5 | Model nie ma błędu systematycznego w przedziale (tyle samo klatek z nadwyżką co z niedoborem obiektów) | dwustronny test znaków, klatki bez błędu pominięte (tabela 10) | p < 0,01 | ≤ 5: 2 z nadwyżką, 5 z niedoborem, p 0,453; 6-15: 7 i 11, p 0,481; > 15: 8 i 12, p 0,503 | nie obalił |

S5 przy 20 klatkach w przedziale wykryłby tylko bardzo silne skrzywienie. Średni błąd jest we wszystkich przedziałach
ujemny dla kartonów i dodatni dla palet (tabela 3), ale sprawdzian tego nie potwierdził, więc nie podaję tego jako
wniosku.

### Tabela 2. MAE w przedziałach gęstości (przebieg 1)

„Błąd bezwzględny / prawdziwe obiekty” to suma błędów bezwzględnych obiektów podzielona przez sumę prawdziwych
obiektów w przedziale. Klatka trafiona dokładnie ma i palety, i kartony równe prawdzie.

| Gęstość (obiekty) | Klatki | Z odpowiedzią | Prawdziwe obiekty: średnio | MAE palety | MAE kartony | MAE obiekty (palety + kartony) | Błąd bezwzględny / prawdziwe obiekty | Klatki trafione dokładnie |
|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 30 | 2,6 | 0,13 | 0,60 | 0,53 | 20,3% | 23 z 30 |
| 6-15 | 30 | 30 | 8,1 | 0,57 | 1,37 | 1,07 | 13,2% | 11 z 30 |
| > 15 | 20 | 20 | 17,8 | 1,00 | 4,00 | 3,70 | 20,8% | 0 z 20 |
| razem | 80 | 80 | 8,4 | 0,51 | 1,74 | 1,52 | 18,0% | 34 z 80 |

### Tabela 3. Średni błąd ze znakiem (przebieg 1; minus = model liczy za mało)

| Gęstość (obiekty) | Prawdziwe palety: średnio | Prawdziwe kartony: średnio | Średni błąd palety | Średni błąd kartony | Średni błąd obiekty | Klatki: model ma więcej palet i mniej kartonów niż prawda |
|---|---|---|---|---|---|---|
| ≤ 5 | 1,4 | 1,2 | +0,13 | −0,33 | −0,20 | 2 z 30 |
| 6-15 | 3,9 | 4,1 | +0,43 | −0,77 | −0,33 | 3 z 30 |
| > 15 | 4,6 | 13,2 | +0,40 | −2,70 | −2,30 | 3 z 20 |
| razem | 3,1 | 5,3 | +0,31 | −1,09 | −0,78 | 8 z 80 |

### Tabela 4. Model a linia bazowa: mediana przedziału bez oglądania obrazu (sprawdzian S1)

Linia bazowa zgaduje dla każdej klatki medianę z pozostałych klatek tego samego przedziału gęstości. Zna więc
przedział, którego model nie zna, i dlatego jest mocna: w przedziale > 15 (16-20 obiektów) sama mediana obiektów myli
się średnio o 1,05. W praktyce przedziału gęstości nikt nie poda, więc ta linia bazowa to próg „czy model widzi
w obrazie więcej niż sam przedział”. Kolumny „obiekty” nie należą do S1. Pokazuję je, bo model przegrywa w nich
w przedziale > 15 i ogółem.

| Gęstość (obiekty) | MAE palety: model | MAE palety: linia bazowa | MAE kartony: model | MAE kartony: linia bazowa | MAE obiekty: model | MAE obiekty: linia bazowa |
|---|---|---|---|---|---|---|
| ≤ 5 | 0,13 | 1,07 | 0,60 | 1,03 | 0,53 | 1,37 |
| 6-15 | 0,57 | 2,90 | 1,37 | 3,03 | 1,07 | 1,47 |
| > 15 | 1,00 | 2,80 | 4,00 | 3,45 | 3,70 | 1,05 |
| razem | 0,51 | 2,19 | 1,74 | 2,39 | 1,52 | 1,32 |

### Rysunek 1. Błąd w funkcji liczby obiektów

![Błąd liczby obiektów ze znakiem i błąd bezwzględny palet i kartonów wobec prawdziwej liczby obiektów na klatce](img/c4_zero_shot_blad.png)

Plik: `docs/img/c4_zero_shot_blad.png`. Lewy wykres: błąd liczby obiektów (palety + kartony) na każdej klatce w obu
przebiegach i średni błąd w przedziale (czarna kreska). Prawy wykres: błąd bezwzględny osobno dla palet i kartonów
(przebieg 1) i MAE w przedziale (kreska w kolorze klasy). Do 15 obiektów punkty skupiają się przy zerze. Powyżej 15
rozrzut rośnie, większość punktów leży poniżej zera (model liczy za mało), a największe błędy dotyczą kartonów.

### Tabela 5. Czas i tokeny na klatkę (przebieg 1)

Czas to czas jednego zapytania od wysłania klatki do odpowiedzi, przez endpoint UE OpenAI, mierzony na tym komputerze.
Zapytania szły po 5 naraz: cały przebieg 1 trwał 219,9 s dla 77 klatek (3 klatki w próbie 7,9 s), przebieg 2 211,2 s
dla 80 klatek. Tokeny wejścia to polecenie i obraz (średnio 1 411 w każdym przedziale i w obu przebiegach). Tokeny wyjścia to w prawie
całości rozumowanie modelu i rosną z liczbą obiektów, razem z czasem.

| Gęstość (obiekty) | Klatki | Czas (s): mediana | Czas (s): 90. percentyl | Czas (s): max | Czas (s): średnio | Tokeny wejścia: średnio | w tym z cache | Tokeny wyjścia: średnio | w tym rozumowanie | Zapytania ponowione |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 3,4 | 8,3 | 9,7 | 4,5 | 1 411 | 0 | 247 | 225 | 0 |
| 6-15 | 30 | 9,1 | 16,8 | 33,6 | 11,6 | 1 411 | 0 | 722 | 700 | 0 |
| > 15 | 20 | 30,7 | 55,2 | 78,8 | 30,6 | 1 411 | 0 | 2 088 | 2 066 | 0 |
| razem | 80 | 8,6 | 33,9 | 78,8 | 13,7 | 1 411 | 0 | 885 | 863 | 0 |

### Tabela 5b. Czas i tokeny na klatkę (przebieg 2)

| Gęstość (obiekty) | Klatki | Czas (s): mediana | Czas (s): 90. percentyl | Czas (s): max | Czas (s): średnio | Tokeny wejścia: średnio | w tym z cache | Tokeny wyjścia: średnio | w tym rozumowanie | Zapytania ponowione |
|---|---|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 3,5 | 8,0 | 9,2 | 4,0 | 1 411 | 0 | 235 | 213 | 0 |
| 6-15 | 30 | 8,5 | 13,4 | 17,4 | 9,1 | 1 411 | 0 | 566 | 544 | 0 |
| > 15 | 20 | 18,9 | 41,3 | 63,2 | 24,4 | 1 411 | 0 | 1 712 | 1 690 | 0 |
| razem | 80 | 8,3 | 24,6 | 63,2 | 11,0 | 1 411 | 0 | 729 | 707 | 0 |

### Tabela 6. Koszt (przebieg 1)

Kosztu w pieniądzach nie policzyłem. Cen tokenów tego modelu nie ma w repozytorium ani w `zalozenia.yaml` kontekstu
doków, a cennika OpenAI nie mogłem pobrać w tej sesji (brak dostępu do stron i wyszukiwarki). Z pamięci cen nie podaję
(CLAUDE.md, zasada 2). Liczby tokenów pochodzą z odpowiedzi API. Koszt klatki = tokeny wejścia × cena wejścia + tokeny
wyjścia × cena wyjścia; tokeny rozumowania rozlicza się jak tokeny wyjścia. Po wpisaniu cen do
`api/api/ai/detektor_dok/zero_shot/cennik.yaml` (ze źródłem i datą odczytu) polecenie z sekcji „SQL i kod” policzy
koszt 80 klatek, koszt na klatkę i na 1 000 klatek bez ponownych zapytań do modelu. Oba przebiegi razem zużyły
225 760 tokenów wejścia i 129 089 tokenów wyjścia (`koszt_oba_przebiegi` w `ocena.json`).

| Pozycja | Wartość |
|---|---|
| Klatki | 80 |
| Tokeny wejścia razem (w tym z cache) | 112 880 (0) |
| Tokeny wyjścia razem (w tym rozumowanie) | 70 808 (69 048) |
| Koszt | nie policzono: brak cen modelu w cennik.yaml (ceny null albo inny model) |

### Tabela 7. Sprawdzian S1: model a linia bazowa

| Gęstość (obiekty) | Klasa | MAE modelu | MAE linii bazowej | Werdykt |
|---|---|---|---|---|
| ≤ 5 | palety | 0,13 | 1,07 | nie obalił |
| ≤ 5 | kartony | 0,60 | 1,03 | nie obalił |
| 6-15 | palety | 0,57 | 2,90 | nie obalił |
| 6-15 | kartony | 1,37 | 3,03 | nie obalił |
| > 15 | palety | 1,00 | 2,80 | nie obalił |
| > 15 | kartony | 4,00 | 3,45 | obalił |

### Tabela 8. Sprawdziany S2 i S4: ρ Spearmana

| Sprawdzian | ρ Spearmana | p (permutacje) | Werdykt |
|---|---|---|---|
| S2: odpowiedź modelu a prawda (obiekty) | 0,949 | < 0,001 | nie obalił |
| S2: odpowiedź modelu a prawda (palety) | 0,874 | < 0,001 | nie obalił |
| S2: odpowiedź modelu a prawda (kartony) | 0,816 | < 0,001 | nie obalił |
| S4: \|błąd obiektów\| a prawdziwa liczba obiektów | 0,691 | < 0,001 | nie obalił |

### Tabela 9. Sprawdzian S3: powtarzalność (przebieg 2 wobec 1)

Średni błąd prawie się nie zmienia, ale odpowiedzi na pojedynczych klatkach tak: na gęstych klatkach model dał
w obu przebiegach te same liczby tylko na 8 z 20. Jedno zapytanie o jedną klatkę nie jest więc pewnym dowodem
w sporze.

| Gęstość (obiekty) | MAE obiekty: przebieg 1 | MAE obiekty: przebieg 2 | Różnica | Próg | Te same palety i kartony w obu przebiegach | Werdykt |
|---|---|---|---|---|---|---|
| ≤ 5 | 0,53 | 0,57 | 0,03 | 0,25 | 25 z 30 | nie obalił |
| 6-15 | 1,07 | 0,97 | 0,10 | 0,27 | 20 z 30 | nie obalił |
| > 15 | 3,70 | 3,80 | 0,10 | 0,93 | 8 z 20 | nie obalił |
| razem | 1,52 | 1,52 | 0,00 | 0,38 | 53 z 80 | – |

### Tabela 10. Sprawdzian S5: nadwyżka i niedobór obiektów (przebieg 1)

| Gęstość (obiekty) | Klatki z nadwyżką | Klatki z niedoborem | Klatki bez błędu | p (test znaków) | Werdykt |
|---|---|---|---|---|---|
| ≤ 5 | 2 | 5 | 23 | 0,453 | nie obalił |
| 6-15 | 7 | 11 | 12 | 0,481 | nie obalił |
| > 15 | 8 | 12 | 0 | 0,503 | nie obalił |
| razem | 17 | 28 | 35 | 0,135 | – |

### Tabela 11. Klatki z największym błędem (przebieg 1)

| Klatka | Gęstość | Palety: prawda / model | Kartony: prawda / model | \|błąd palet\| + \|błąd kartonów\| |
|---|---|---|---|---|
| V1-073 | > 15 | 1 / 11 | 18 / 0 | 28 |
| V1-051 | 6-15 | 0 / 8 | 11 / 0 | 19 |
| V1-046 | 6-15 | 1 / 5 | 5 / 0 | 9 |
| V1-062 | > 15 | 0 / 0 | 18 / 9 | 9 |
| V1-075 | > 15 | 8 / 10 | 12 / 5 | 9 |
| V1-072 | > 15 | 7 / 5 | 9 / 3 | 8 |
| V1-080 | > 15 | 6 / 5 | 12 / 6 | 7 |
| V1-006 | ≤ 5 | 0 / 2 | 5 / 1 | 6 |
| V1-076 | > 15 | 7 / 6 | 9 / 4 | 6 |
| V1-013 | ≤ 5 | 2 / 2 | 2 / 6 | 4 |

### Obserwacja: co widać na klatkach z największym błędem (niesprawdzona)

Obejrzałem trzy klatki z tabeli 11: V1-073, V1-051 i V1-062 (`data/wideo/klatki_v1/`). To obserwacja z 3 klatek,
a nie liczba, więc nie podaję jej jako wniosku.

- **V1-062** (prawda 18 kartonów, model 9): kartony stoją w hali w stosach po 2-3, a dwa leżą pojedynczo w naczepie.
  Prawda liczy chyba każdy karton w stosie osobno, a model stos jako jeden karton.
- **V1-051** (prawda 0 palet i 11 kartonów, model 8 palet i 0 kartonów): w ciemnym kadrze stoją w hali stosy po
  2 kartony, bez widocznej palety. Model nazwał je paletami.
- **V1-073** (prawda 1 paleta i 18 kartonów, model 11 palet i 0 kartonów): w hali jest jedna paleta z płytkami i luźne
  kartony, a w ciemnej naczepie słupy kartonów ułożonych jeden na drugim. Model nie podał ani jednego kartonu.

Polecenie mówi „paleta z kartonami to jedna paleta”. Możliwe, że to zdanie skłania model do nazywania stosu kartonów
paletą. Sprawdzi to dopiero następna wersja polecenia na innych klatkach niż `klatki_v1`.

## SQL i kod

Wszystkie liczby odtwarzają dwa polecenia z katalogu głównego repozytorium. Baza `glazurex.duckdb` musi istnieć,
a klucz `OPENAI_API_KEY` i adres `OPENAI_BASE_URL` (endpoint UE) muszą być w `.env`:

```bash
# zapytania do modelu (wznawia brakujące klatki; dwa przebiegi), potem ocena
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zero_shot.liczenie_vlm
# sama ocena zapisanych odpowiedzi, bez zapytań do modelu (np. po wpisaniu cen do cennik.yaml)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zero_shot.liczenie_vlm --tylko-ocena
```

Ponowne uruchomienie pierwszego polecenia nie wysyła klatek, które już mają odpowiedź, więc nie zmienia wyników.
Wynik nowego przebiegu modelu będzie trochę inny (tabela 9). Testy: `poetry run pytest api/tests/test_c4_zero_shot.py`.

**Wysyłka** (`liczenie_vlm.py`): klatki czyta adapter `api/api/adapters/pliki/wideo.py` (`wczytaj_bajty`, tylko
`data/wideo/`). Każda klatka idzie osobno jako JPEG bez zmian (base64) przez adapter
`api/api/adapters/llm/openai_json.py` (`wiadomosc_z_obrazem`, `zapytaj_json`). Zapytanie to Responses API w trybie
Structured Outputs (schemat ścisły), `store=False`, model przypięty `gpt-5.5-2026-04-23`, wysiłek rozumowania `medium`,
obraz `detail = high`. W próbie na jednej klatce `high`, `auto` i `original` dały po 1 117 tokenów wejścia, a `low`
185, więc `high` nie pomniejsza obrazu bardziej niż `original`. Zapytania idą po 5 naraz, a przy błędzie API do
3 prób; ponowień nie było (tabela 5). Każda odpowiedź trafia od razu do `przebieg_<n>.jsonl`.

Model i polecenie (kopia `konfiguracja.json`):

- model: `gpt-5.5-2026-04-23`; w każdej odpowiedzi obu przebiegów API podało ten sam model (`modele_w_odpowiedziach`
  w `ocena.json`)
- instrukcja (polecenie systemowe):

  > Liczysz towar na zdjęciach z kamery w centrum dystrybucyjnym producenta płytek ceramicznych. Kamera wisi w hali
  > nad bramą doku i patrzy w dół: u góry zdjęcia jest wnętrze naczepy, pośrodku próg bramy, na dole posadzka hali.
  > Odpowiadasz tylko liczbami w formacie JSON.

- polecenie (wiadomość z obrazem):

  > Policz na tym zdjęciu palety i luźne kartony.
  > \- palety: każda paleta to jedna paleta, także paleta z kartonami albo płytkami ułożonymi na niej (paleta
  > z kartonami to jedna paleta; kartonów stojących na palecie nie licz osobno);
  > \- kartony: tylko luźne kartony, które nie stoją na palecie (np. na posadzce, na wózku platformowym, w rękach
  > człowieka).
  > Licz w całym kadrze: w naczepie, na progu i w hali. Nie licz wózków widłowych ani ludzi.
  > Zwróć JSON {"palety": liczba palet, "kartony": liczba luźnych kartonów}.

- schemat odpowiedzi: `{"palety": integer, "kartony": integer}`, oba wymagane, bez innych pól

**Prawda** (`ocena.py`, `ZAPYTANIE_PRAWDY`, baza `glazurex.duckdb`, tabela z `data/wideo/klatki_v1/liczby_obiektow.parquet`):

```sql
SELECT plik, palety, kartony, obiektow, gestosc
FROM liczby_obiektow
ORDER BY plik
```

**Ocena** (`ocena.py`; liczby z kodu na wynikach tego zapytania i plikach przebiegów):

- **Tabele 2 i 3**: `zestaw` łączy odpowiedzi z prawdą po nazwie pliku i liczy błędy; `miary` liczy MAE, średni błąd
  ze znakiem, klatki trafione dokładnie i klatki z większą liczbą palet i mniejszą kartonów niż prawda, w każdym
  przedziale `gestosc` i razem.
- **Tabele 4 i 7 (S1)**: `linia_bazowa` (dla każdej klatki mediana z pozostałych klatek tego samego przedziału),
  `sprawdzian_s1`.
- **Rysunek 1**: `rysuj_wykres` (punkty przesunięte w poziomie losowo o najwyżej 0,18, ziarno 1 i 2).
- **Tabele 5 i 5b**: `czasy_i_tokeny` na polach `czas_s` i `tokeny_*` z plików przebiegów. Czas przebiegu
  (`czas_scienny_s`) zapisuje `liczenie_vlm.py` w `przebiegi_log.jsonl`.
- **Tabela 6**: `koszt` na tokenach przebiegu 1 i cenach z `cennik.yaml`.
- **Tabela 8 (S2, S4)**: `spearman_permutacje`: ρ Spearmana (`scipy.stats.spearmanr`) i 10 000 permutacji
  (`numpy.random.default_rng(2026)`), p = (1 + liczba permutacji z ρ ≥ ρ z danych) / 10 001.
- **Tabela 9 (S3)**: `sprawdzian_s3` na miarach obu przebiegów i parach odpowiedzi tej samej klatki.
- **Tabela 10 (S5)**: `sprawdzian_s5`, `scipy.stats.binomtest(klatki z nadwyżką, klatki z błędem ≠ 0, 0,5)`,
  test dwustronny.
- **Tabela 11**: `tabela_najwiekszych`, 10 klatek o największej sumie |błąd palet| + |błąd kartonów|.

## Decyzje podjęte bez właściciela danych

- **Model `gpt-5.5-2026-04-23`**, ten sam przypięty model co w kartach segmentów (`ai/segmentacja/karty.py`), przez
  adapter projektu i endpoint UE z `.env`. Innych modeli nie porównywałem; każdy inny to osobna wersja w
  `evals/porownanie.md`.
- **Wysiłek rozumowania `medium`** (domyślny w adapterze) i **`detail = high`**. Tańsze ustawienia (`low`) mogłyby dać
  krótszy czas i mniej tokenów, ale nie oceniałem ich.
- **Polecenie z zadania, dopowiedziane o kadr**: dodałem opis kamery (naczepa u góry, próg, hala), zasadę „licz w całym
  kadrze” i „nie licz wózków ani ludzi”. Nie wiem, czy `liczby_obiektow` liczy cały kadr, bo dane tego nie mówią
  (pytanie z docs/c4_dane.md wciąż otwarte).
- **Dwa przebiegi zamiast jednego**: drugi daje sprawdzian powtarzalności (S3) i podwaja zużycie tokenów.
- **Linia bazowa zna przedział gęstości.** Słabsza linia bazowa (jedna mediana dla wszystkich klatek) byłaby łatwa do
  pobicia i nic by nie mówiła o gęstych klatkach.
- **Koszt bez cen.** Zostawiłem `cennik.yaml` z pustymi cenami i obliczenie gotowe do przeliczenia, zamiast wpisywać
  ceny z pamięci.
- **Adaptery rozszerzone, nie zmienione**: `openai_json.py` dostał `wiadomosc_z_obrazem` i pola `tokeny_rozumowania`
  i `tokeny_z_cache` z wartością domyślną 0 (karty segmentów działają jak dotąd), a `wideo.py` funkcję `wczytaj_bajty`.
- **Bez MLflow.** CLAUDE.md wymaga MLflow dla segmentacji, nadużyć i wad płytek, a dla doków nie ma jeszcze
  eksperymentu ani `zapis_mlflow.py`. Wersja ma wiersz w `evals/porownanie.md`.

## Pytania

- Do działu zakupów albo IT: jakie są ceny tokenów `gpt-5.5-2026-04-23` w umowie Glazurexu z OpenAI (wejście, wejście
  z cache, wyjście; z dopłatą za endpoint UE, jeśli jest)? Po wpisaniu ich do `cennik.yaml` koszt policzy się bez
  ponownych zapytań do modelu.
- Do autora `liczby_obiektow`: czy karton w stosie liczono osobno (V1-062: 18 kartonów, w tym stosy po 2-3), i czy
  stos kartonów bez palety to kartony, a nie paleta? Od tego zależy, czy błąd modelu na gęstych klatkach jest błędem
  modelu, czy różnicą w definicji.
- Do kierownika centrum dystrybucyjnego: do czego model ma służyć w sporze? Gdy człowiek ma szybko policzyć towar na
  jednej klatce, wystarcza błąd z tabeli 2 przy małych scenach. Do liczenia przejazdów w całym klipie potrzebny jest
  detektor; czy mamy go budować na `klatki_anotacja`?
