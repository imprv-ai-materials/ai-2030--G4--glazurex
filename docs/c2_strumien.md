# C2: Cechy nadużyć ze strumienia: Redpanda, Redis i graf przeliczany co 15 minut

Data raportu: 2026-12-08 · Wersja: strumień cech dla aktywnego modelu Nadużycia v3 (`v3_lgbm_graf`, `current.yaml`),
kod `api/api/contexts_boundaries/ryzyko_bc/strumien/` · Stan danych: eksport z 2026-09-30 · Odtworzony okres: Q1 2026
(2026-01-01 – 2026-03-31, czas lokalny), tempo 20 000 razy szybciej niż w danych

## Wnioski

Strumień działa lokalnie w Docker Compose (Redpanda z API Kafki i Redis): producent odtworzył Q1 2026 w 388,8 s
(550 865 wiadomości, w tym 127 181 zdarzeń ryzyka), a konsument po każdym zdarzeniu policzył w Redis wszystkie 26 cech
aktywnego modelu `v3_lgbm_graf` w tempie 262,2 zdarzenia na sekundę, czyli 16 032 razy szybciej niż upływał czas
w danych. Liczniki prędkości (okna 1 h, 24 h i 7 dni, a dla odmów i zwrotów 60 min i 90 dni) i historia konta liczone
online są identyczne z tabelą `cechy_zdarzen` co do wartości i co do mikrosekundy czasu zdarzenia w 20 losowych
zdarzeniach i we wszystkich 127 181 zdarzeniach Q1 2026 (S1, S2, S6 i S7 nie obaliły), a test na miniaturze bazy
pokazuje, że porównanie wykryłoby brak historii sprzed strumienia (S3). Cechy grafu z migawki przeliczanej w tle co
15 minut zgadzają się z `cechy_grafu` w 95,64-100% zdarzeń poza liczbą węzłów komponentu (26,02%, S4 obalił), bo
w 78 694 z 94 083 różnych zdarzeń konto nie miało aktywności w ostatnich 30 dniach i migawka go nie znała, a dopiero
samo zdarzenie dopisuje mu urządzenie, adresy i telefon. Dla wykrywania to niewiele: aktywny model na cechach ze
strumienia łapie w top 100 dziennie 157 z 225 nadużyć wobec 161 na cechach z tabel (S5 nie obalił: różnica −4 przy
progu 5, −4 232,29 zł złapanej wartości), ale wynik leży blisko progu, więc przed wdrożeniem warto dopisać do migawki
użycia samego zdarzenia.

## Tabele

**Jak to działa.**

- **Redpanda** (temat `ryzyko.strumien`, jedna partycja, więc jedna kolejność czasu) przyjmuje wiadomości od
  producenta. Producent czyta z glazurex.duckdb wszystko, co w Q1 2026 działo się w e-sklepie, bramce i Club:
  zdarzenia ryzyka z polami znanymi w chwili decyzji, próby płatności, transakcje weryfikujące polecenia, użycia
  urządzeń, kart, telefonów i adresów (krawędzie grafu) oraz etykiety nadużyć z dnia, w którym przyszły. Wysyła je
  w kolejności czasu, 20 000 razy szybciej, niż działy się naprawdę.
- **Rozruch** wpisuje do Redis wszystko, co działo się przed 2026-01-01. Historia konta sięga 2023 roku, a okna 90 dni.
  Używa tej samej funkcji co konsument.
- **Konsument** czyta wiadomości po kolei. Zdarzenia z tej samej chwili (do mikrosekundy) bierze razem i liczy ich
  cechy ze stanu sprzed tej chwili. Potem dopisuje do stanu całą grupę: liczniki prędkości na urządzeniu i koncie,
  historię konta (liczba aktywności, kwoty do mediany, znane urządzenia i adresy), próby płatności, zwroty, wymiany
  punktów i polecenia. Cechy każdego zdarzenia zapisuje w Redis (`ryzyko:cechy:{id_zdarzenia}`).
- **Graf w tle** to osobny proces. Trzyma graf powiązań kont z ostatnich 30 dni (paczkomat 7 dni) i co 15 minut czasu
  zdarzeń zapisuje w Redis migawkę: dla każdego konta jego komponent, sąsiadów i sąsiadów z etykietą, a dla urządzeń
  i kart listę kont. Przelicza tylko te części grafu, które się zmieniły. Konsument czyta cechy grafu z ostatniej
  migawki, a do kont urządzenia i karty dopisuje konto samego zdarzenia. Przy przyspieszonym odtwarzaniu konsument
  i graf czekają na siebie nawzajem (`ryzyko:konsument:gotowy_do`, `ryzyko:graf:migawka`), żeby graf nie pokazał
  konsumentowi zdarzeń z przyszłości.
- **Porównanie** bierze cechy z Redis i z tabel `cechy_zdarzen` i `cechy_grafu`. Liczby całkowite, teksty i wartości
  logiczne muszą być równe, liczby z ułamkiem równe z tolerancją względną 10⁻⁹, a puste wartości puste.

### Tabela 1. Sprawdziany

Hipotezy i progi zapisałem w `zgodnosc.py` przed pierwszym odtworzeniem Q1 2026.

| Kod | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Cechy online 20 losowych zdarzeń są takie same jak w `cechy_zdarzen` | 18 cech i chwila zdarzenia, losowanie z ziarnem 0 (tabela 2) | choć jedna różna wartość albo chwila | 0 różnych wartości, 0 różnych chwil | nie obalił |
| S2 | To samo dla wszystkich zdarzeń Q1 2026 | jak S1, 127 181 zdarzeń (tabela 3) | choć jedna różna wartość albo chwila | 0 różnych wartości, 0 różnych chwil | nie obalił |
| S3 | Porównanie wykryłoby błąd: bez rozruchu cechy historii konta muszą się nie zgadzać | test `test_bez_rozruchu_porownanie_wykrywa_roznice` na miniaturze bazy | test przechodzi bez różnic | różnica w `wczesniejsze_zdarzenia_konta` wykryta (test przechodzi) | nie obalił |
| S4 | Cechy grafu z migawki co 15 minut zgadzają się z `cechy_grafu` w ≥ 90% zdarzeń, osobno dla każdej z 8 cech | zgodność wartości w Q1 2026 (tabela 4) | którakolwiek cecha poniżej 90% | `wezly_komponentu` 26,02%; pozostałe 95,64-100% | obalił |
| S5 | Migawka grafu nie psuje wykrywania | aktywny model na cechach online i z tabel, top 100 dziennie (tabela 5) | różnica złapanych ≥ 5 | 157 wobec 161 (różnica −4) | nie obalił |
| S6 | Konsument przelicza `data_czas_utc` na czas lokalny tak jak DuckDB (także w dniu zmiany czasu, 2026-03-29) | chwila z konsumenta wobec `czas_lokalny` | choć jedna różna chwila | 0 różnych | nie obalił |
| S7 | Każde zdarzenie Q1 2026 ma cechy w Redis | liczba zdarzeń bez `ryzyko:cechy:{id}` | choć jedno | 0 z 127 181 | nie obalił |

Testy w `api/tests/test_strumien.py` sprawdzają tę samą zgodność na miniaturze bazy z przypadkami brzegowymi, przy
pięciu różnych początkach strumienia: dwa zdarzenia w tej samej chwili, włączna granica okna, próby z kodem 59, próby
za zamówienie złożone po zdarzeniu, polecenia sprzed 46 dni z weryfikacją.

### Tabela 2. 20 losowych zdarzeń Q1 2026

„Niepuste w tabeli” to liczba cech z wartością (reszta jest pusta z definicji, np. metoda płatności przy operacji
punktowej). Trzy kolumny pokazują przykładowe wartości online i z tabeli. Ostatnia kolumna dotyczy cech grafu, które
nie wchodzą do S1.

| Zdarzenie | Typ (rodzaj) | Czas lokalny | Cechy porównane | Niepuste w tabeli | Różne | Wcześniejsze zdarzenia konta: online / tabela | Wiek konta (dni): online / tabela | Kwota do mediany: online / tabela | Różne cechy grafu |
|---|---|---|---|---|---|---|---|---|---|
| E00875038 | punkty (wymiana) | 2026-01-02 21:44:25 | 18 | 14 | brak | 4 / 4 | 3 741 / 3 741 | 0,8190 / 0,8190 | wezly_komponentu |
| E00878147 | zamowienie (zamowienie) | 2026-01-05 20:20:46 | 18 | 16 | brak | 1 / 1 | 595 / 595 | 0,2440 / 0,2440 | wezly_komponentu |
| E00882505 | punkty (opinia) | 2026-01-09 20:44:39 | 18 | 13 | brak | 1 / 1 | 3 168 / 3 168 | – / – | wezly_komponentu |
| E00895225 | punkty (wymiana) | 2026-01-21 18:16:57 | 18 | 14 | brak | 2 / 2 | 1 507 / 1 507 | 0,1335 / 0,1335 | wezly_komponentu |
| E00907244 | zamowienie (zamowienie) | 2026-02-01 16:27:53 | 18 | 18 | brak | 4 / 4 | 1 467 / 1 467 | 2,1958 / 2,1958 | wezly_komponentu |
| E00912082 | zamowienie (zamowienie) | 2026-02-05 02:42:46 | 18 | 18 | brak | 1 / 1 | 698 / 698 | 12,3149 / 12,3149 | wezly_komponentu |
| E00936985 | punkty (opinia) | 2026-02-22 12:49:30 | 18 | 14 | brak | 3 / 3 | 5 631 / 5 631 | 1,0000 / 1,0000 | wezly_komponentu |
| E00937935 | zamowienie (zamowienie) | 2026-02-22 22:21:24 | 18 | 13 | brak | 0 / 0 | 212 / 212 | – / – | wezly_komponentu |
| E00942074 | zamowienie (zamowienie) | 2026-02-25 20:50:04 | 18 | 13 | brak | 0 / 0 | 4 / 4 | – / – | wezly_komponentu |
| E00944147 | punkty (opinia) | 2026-02-27 11:36:41 | 18 | 13 | brak | 1 / 1 | 705 / 705 | – / – | wezly_komponentu |
| E00950085 | zamowienie (zamowienie) | 2026-03-02 23:15:59 | 18 | 13 | brak | 0 / 0 | 639 / 639 | – / – | wezly_komponentu |
| E00953347 | zamowienie (zamowienie) | 2026-03-04 22:03:11 | 18 | 16 | brak | 3 / 3 | 1 561 / 1 561 | 1,1764 / 1,1764 | wezly_komponentu |
| E00953934 | zamowienie (zamowienie) | 2026-03-05 12:01:25 | 18 | 16 | brak | 4 / 4 | 1 840 / 1 840 | 4,0743 / 4,0743 | wezly_komponentu |
| E00955524 | zamowienie (zamowienie) | 2026-03-06 10:34:49 | 18 | 18 | brak | 4 / 4 | 475 / 475 | 4,7883 / 4,7883 | wezly_komponentu |
| E00965712 | zamowienie (zamowienie) | 2026-03-12 09:56:10 | 18 | 13 | brak | 0 / 0 | 722 / 722 | – / – | wezly_komponentu |
| E00976361 | zamowienie (zamowienie) | 2026-03-18 11:57:00 | 18 | 16 | brak | 1 / 1 | 422 / 422 | 4,3021 / 4,3021 | wezly_komponentu |
| E00981104 | zamowienie (zamowienie) | 2026-03-20 22:10:29 | 18 | 15 | brak | 0 / 0 | 405 / 405 | – / – | wezly_komponentu |
| E00989014 | zamowienie (zamowienie) | 2026-03-25 17:25:19 | 18 | 13 | brak | 0 / 0 | 203 / 203 | – / – | wezly_komponentu |
| E00991860 | zamowienie (zamowienie) | 2026-03-27 12:18:37 | 18 | 13 | brak | 0 / 0 | 338 / 338 | – / – | wezly_komponentu, konta_komponentu, wiek_najmlodszego_konta_dni, sasiedzi_30d |
| E00996392 | zamowienie (zamowienie) | 2026-03-29 20:42:57 | 18 | 16 | brak | 1 / 1 | 273 / 273 | 2,0211 / 2,0211 | wezly_komponentu |

### Tabela 3. Wszystkie zdarzenia Q1 2026: cechy `cechy_zdarzen`

Kolumny „z wartością” i „różną od zera” pokazują, że porównanie objęło też rzadkie przypadki, np. zamówienia z tego
samego urządzenia w ciągu godziny i polecenia bez weryfikacji.

| Cecha | Zdarzenia z wartością | Z wartością różną od zera | Różne online i w tabeli |
|---|---|---|---|
| typ_zdarzenia | 127 181 | 127 181 | 0 |
| rodzaj_zdarzenia | 127 181 | 127 181 | 0 |
| kwota_pln | 127 181 | 127 181 | 0 |
| metoda_platnosci | 71 897 | 71 897 | 0 |
| godzina_lokalna | 127 181 | 126 010 | 0 |
| zamowienia_urzadzenia_1h | 108 501 | 33 | 0 |
| zamowienia_urzadzenia_24h | 108 501 | 495 | 0 |
| konta_urzadzenia_7d | 108 501 | 82 295 | 0 |
| karty_konta_24h | 80 322 | 20 142 | 0 |
| odmowy_urzadzenia_60min | 108 501 | 2 183 | 0 |
| wiek_konta_dni | 127 181 | 126 030 | 0 |
| wczesniejsze_zdarzenia_konta | 127 181 | 88 489 | 0 |
| kwota_do_mediany_konta | 71 511 | 71 511 | 0 |
| nowe_urzadzenie_konta | 77 549 | 5 379 | 0 |
| zmiana_adresu_na_paczkomat | 46 825 | 1 217 | 0 |
| zwroty_konta_90d | 80 322 | 2 833 | 0 |
| polecenia_czlonka_bez_weryfikacji | 91 290 | 931 | 0 |
| wymiany_punktow_czlonka_24h | 91 290 | 113 | 0 |

### Tabela 4. Cechy grafu z migawki co 15 minut wobec `cechy_grafu`

`cechy_grafu` liczy graf w chwili zdarzenia razem z użyciami samego zdarzenia, a migawka zna tylko krawędzie sprzed
początku 15-minutowego przedziału. Liczba węzłów komponentu różni się w 94 083 zdarzeniach. W 78 694
z nich migawka nie znała konta (konto bez aktywności w ostatnich 30 dniach, wartość online 1). W 94 078 wartość
online jest mniejsza niż w tabeli.

| Cecha grafu | Zgodne zdarzenia | Średnia różnica bezwzględna |
|---|---|---|
| konta_urzadzenia_30d | 100,00% | 0,0000 |
| konta_karty_30d | 100,00% | 0,0000 |
| wezly_komponentu | 26,02% | 3,2617 |
| konta_komponentu | 95,64% | 0,2861 |
| polecenia_w_komponencie | 99,99% | 0,0001 |
| wiek_najmlodszego_konta_dni | 97,23% | 18,5812 |
| sasiedzi_30d | 95,64% | 0,2808 |
| sasiedzi_z_etykieta | 99,92% | 0,0010 |

### Tabela 5. Aktywny model na cechach online i z tabel (Q1 2026, top 100 dziennie)

Ten sam zapisany model `v3_lgbm_graf` i ta sama miara co w `ai/fraud_model/evals/porownanie.py`. Wynik na cechach
z tabel to ten sam wynik, który ma wiersz `v3_lgbm_graf` w `evals/porownanie.md`.

| Cechy wejścia | Złapane w top 100 dziennie | Recall | Precyzja | Recall ważony wartością |
|---|---|---|---|---|
| z tabel (`cechy_zdarzen`, `cechy_grafu`) | 161,00 z 225 | 71,6% | 1,79% | 94,7% |
| online (Redis, graf co 15 min) | 157,00 z 225 | 69,8% | 1,74% | 93,4% |

### Tabela 6. Przebieg odtworzenia (`wyniki_odtworzenia.json`, `wyniki_zgodnosci.json`)

| Krok | Wynik |
|---|---|
| Rozruch stanu cech z glazurex.duckdb | 1 119 942 wierszy historii kont (od 2023 roku), 554 prób płatności z ostatnich 25 h, 21 670 weryfikacji poleceń; 162,5 s |
| Wiadomości wysłane przez producenta | etykieta: 200, uzycie: 345 913, platnosc: 70 485, zdarzenie: 127 181, weryfikacja: 7 086; razem 550 865; 388,8 s przy tempie 20 000 |
| Konsument | 127 181 zdarzeń w 197 836 grupach tej samej chwili; liczenie cech wszystkich zdarzeń trwało 485,0 s (262,2 zdarzenia na sekundę); czekanie na migawki grafu 59,0 s |
| Graf w tle | rozruch z 30 dni przed 2026-01-01; 8 300 migawek, liczenie migawek razem 16,8 s, 232 517 zapisanych zmian kont; na końcu 160 510 węzłów i 118 238 krawędzi; czekanie na konsumenta 427,9 s |
| Całe odtworzenie z porównaniem | 748,2 s |

Konsument był wolniejszy niż tempo producenta, więc nadrabiał z kolejki w Redpandzie. Odtworzenie się przez to nie
psuje, bo konsument czyta wiadomości po kolei, a graf czeka na niego.

## Decyzje podjęte bez właściciela

- **Jedna partycja tematu.** Daje jedną kolejność czasu dla wszystkich kont i urządzeń, a cechy łączą oba klucze (np.
  konta na urządzeniu). W produkcji przy większym ruchu temat trzeba podzielić, np. osobno stan według urządzenia
  i według konta.
- **Graf co 15 minut czasu zdarzeń, nie zegara.** Przy odtwarzaniu 20 000 razy szybciej 15 minut zegara to
  208 dni danych. Migawka na początek przedziału liczy się z krawędzi sprzed niego. Konsument i graf czekają na siebie, żeby
  migawka nie wyprzedziła konsumenta. W produkcji tego czekania nie trzeba, bo graf nie widzi zdarzeń z przyszłości.
- **Konto spoza migawki** dostaje wartości konta bez powiązań (1 węzeł, 1 konto, 0 sąsiadów), a wiek najmłodszego
  konta liczony od własnej daty założenia. Do kont urządzenia i karty konsument dopisuje konto zdarzenia.
- **Rozruch z hurtowni zamiast całej historii przez strumień.** Ta sama funkcja aktualizacji, więc stan jest ten sam,
  a rozruch trwa 162,5 s zamiast odtwarzania 2023-2025.
- **Wiadomość zdarzenia niesie dane z kartoteki** (data założenia konta, typ adresu dostawy, konto grafu), które e-sklep
  i Club znają w chwili zdarzenia. Etykiety nadużyć trafiają do grafu o 00:00 dnia `data_etykiety`.
- **Porty i wersje.** Redpanda na localhost:19092, Redis na localhost:16379 (6379 zajmuje kontener innego projektu).
  Obrazy są przypięte do wersji, które były już lokalnie (`redpanda:v26.3.1`, `redis:8.12.1-alpine`). Redis i Redpanda
  nie zapisują danych na dysk, bo stan odtwarza rozruch.
- **Wiersz w `evals/porownanie.md` bez przebiegu MLflow.** To ta sama wersja modelu, tylko z cechami z innego źródła.
- **Nowe biblioteki:** `redis` i `confluent-kafka`, do testów `fakeredis` (`pyproject.toml`). Dokumentacji bibliotek
  nie sprawdzałem w Context7 (brak uprawnień), a działanie poleceń Redis i Kafki sprawdziłem uruchomieniem i testami.

## SQL i kod

Odtworzenie i porównanie (z katalogu głównego):

```
poetry run pypyr start_strumien
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.odtworzenie --tempo 20000
PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.zgodnosc   # samo porównanie
poetry run pytest api/tests/test_strumien.py                                                # S3 i przypadki brzegowe
```

Kod: `dev/strumien/compose.yaml` (usługi), `api/api/adapters/strumien/` (Kafka, Redis), `ryzyko_bc/strumien/`:
`wiadomosci.py` (zapytania niżej), `stan.py` (stan i cechy), `rozruch.py`, `konsument.py`, `graf_w_tle.py`,
`producent.py`, `odtworzenie.py`, `zgodnosc.py`. Wyniki: `wyniki_zgodnosci.json`, `tabele_zgodnosci.md` (tabele 2-5),
`wyniki_odtworzenia.json` (tabela 6). Zapytania korzystają z tabel tymczasowych `cz_*` z `ai/fraud_model/cechy/*.sql`
i `gr_*` z `ai/fraud_model/graf/*.sql`, czyli z tych samych zapytań, które budują `cechy_zdarzen` i `cechy_grafu`.

### Zdarzenia (`$od`, `$do` = okres)

```sql
SELECT z.id_zdarzenia, z.czas_lokalny AS czas, r.data_czas_utc, z.typ_zdarzenia, z.rodzaj_zdarzenia, z.konto,
       z.id_czlonka, z.id_zrodla, z.id_urzadzenia, z.id_adresu_dostawy, a.typ AS typ_adresu_dostawy, z.kwota_pln,
       z.metoda_platnosci, zal.dzien AS zalozenie_konta
FROM cz_zdarzenia z
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
LEFT JOIN esklep_adresy a ON a.id_adresu = z.id_adresu_dostawy
LEFT JOIN (
    SELECT id_konta AS konto, data_zalozenia AS dzien FROM esklep_konta
    UNION ALL
    SELECT id_czlonka, data_rejestracji FROM club_czlonkowie
) zal ON zal.konto = z.konto
WHERE z.czas_lokalny >= $od::TIMESTAMP AND z.czas_lokalny < $do::TIMESTAMP
```

### Pola grafu zdarzenia

```sql
SELECT g.id_zdarzenia, g.konto AS konto_grafu, k.zalozenie AS zalozenie_konta_grafu, g.id_karty,
       p.polecany AS polecany_grafu
FROM gr_zdarzenia g
LEFT JOIN gr_konta k ON k.konto = g.konto
LEFT JOIN gr_polecenia p ON p.poz = g.poz
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
```

### Próby płatności, weryfikacje poleceń, historia do rozruchu

```sql
SELECT id_platnosci, czas, id_zamowienia, id_karty, wynik, kod_odmowy, id_urzadzenia, konto
FROM cz_proby_platnosci
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP
```

```sql
SELECT o.id_operacji, t.data_czas AS czas
FROM club_punkty_operacje o
JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
WHERE o.typ = 'polecenie' AND t.data_czas >= $od::TIMESTAMP AND t.data_czas < $do::TIMESTAMP
```

```sql
SELECT czas, rodzaj AS rodzaj_zdarzenia, konto, id_urzadzenia, id_zrodla, kwota_pln, id_adresu_dostawy
FROM cz_dziennik
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP
```

### Użycia obiektów i etykiety dla grafu

```sql
SELECT czas, konto, obiekt
FROM gr_uzycia
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP AND konto IS NOT NULL AND obiekt IS NOT NULL
```

```sql
SELECT e.data_etykiety::TIMESTAMP AS czas, g.konto
FROM ryzyko_etykiety e
JOIN gr_zdarzenia g USING (id_zdarzenia)
WHERE e.data_etykiety >= $od::TIMESTAMP::DATE AND e.data_etykiety < $do::TIMESTAMP::DATE AND g.konto IS NOT NULL
```

### Cechy z tabel do porównania (tabele 2-5)

```sql
SELECT c.*, g.konta_urzadzenia_30d, g.konta_karty_30d, g.wezly_komponentu, g.konta_komponentu, g.polecenia_w_komponencie, g.wiek_najmlodszego_konta_dni, g.sasiedzi_30d, g.sasiedzi_z_etykieta
FROM cechy_zdarzen c
JOIN cechy_grafu g USING (id_zdarzenia)
WHERE c.czas_lokalny >= TIMESTAMP '2026-01-01' AND c.czas_lokalny < TIMESTAMP '2026-04-01'
ORDER BY c.id_zdarzenia
```

## Pytania

1. Robert Malinowski: czy cechy grafu mogą być stare o najwyżej 15 minut? Jeśli nie, konsument może dopisywać do migawki
   użycia samego zdarzenia (urządzenie, adresy, telefon, kartę). To naprawiłoby liczbę węzłów komponentu u kont bez
   aktywności w ostatnich 30 dniach.
2. IT: które systemy będą wysyłać wiadomości do Redpandy (bramka płatności, e-sklep, Club, dział etykiet)? Dziś
   producent czyta je z hurtowni.
3. IT: ile partycji, jaki klucz i jak długa retencja tematu w produkcji? Demo ma jedną partycję i stan bez zapisu na
   dysk.
4. Prowadzący: czy następnym krokiem ma być liczenie w konsumencie p aktywnego modelu i decyzji `ryzyko_bc/decyzja.py`
   po każdym zdarzeniu? Kolejka 95 dziennie wymaga wtedy decyzji na bieżąco, bez rankingu całego dnia.
