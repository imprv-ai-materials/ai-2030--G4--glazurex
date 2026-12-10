# C4: Liczenie palet v3 strojone na walidacji i ocena końcowa na 160 operacjach testowych

Data raportu: 2026-12-10 · Wersja: Liczenie palet v3 (licznik `doki_bc/licznik.py` na detektorze `v2c_grupowy`):
v3a unikalne ID, v3c linia bez kierunku, v3b linia z kierunkiem, ustawienia dobrane na 40 klipach walidacyjnych;
naiwne liczniki z docs/c4_liczenie.md · Stan danych: eksport z 2026-09-30

## Wnioski

Na 160 operacjach testowych, których prawdę (`klipy_test_gt.parquet`) otworzyłem raz, po zamknięciu wszystkich
ustawień, licznik z linią i kierunkiem (v3b) podaje dokładną liczbę palet w 83,1% operacji, myli się najwyżej o 1 paletę
w 96,9% (średnio o 0,200), a kartonów dokładnie w 91,9% (średnio o 0,094). Wpis magazyniera jest trochę dokładniejszy
(palety dokładnie w 93,1%, średnio 0,175), więc licznik nie zastąpi go jeszcze w codziennej pracy (S5 obalił, choć
przedziały obejmują zero). Za to we wszystkich 15 operacjach testowych, w których dokument WMS podaje złą liczbę palet,
licznik jest bliżej liczenia ręcznego (S7 nie obalił), a palet nie zawyżył w żadnej ze 160 operacji: każdy jego błąd to
pominięta paleta, prawie zawsze (26 z 27 operacji) przy przyjęciu, gdy wózek wiezie dwie palety piętrowo. Strojenie
ByteTracka i długości toru na walidacji nic nie dało na teście (S1 i S2 obaliły: walidacja obiecywała 0,100 błędu na
operację, test dał 0,294). Dla Glazurexu: w sporze o palety nagranie z licznikiem jest dobrym świadkiem przeciw
dokumentowi i działa nocą tak samo jak w dzień (S6 nie obalił). Wynik licznika trzeba czytać jako „przejechało co
najmniej tyle palet”, dopóki detektor nie nauczy się rozdzielać palet piętrowych.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_licznik_v3.py` (sekcja „SQL i kod”), zapisane
w `wyniki_c4_licznik_v3_strojenie.json`, `wyniki_c4_licznik_v3_test.json`, `wyniki_c4_licznik_v3_przyczyny.json`
i `tabele_c4_licznik_v3.md` obok. Te same liczby są w MLflow (eksperyment `detektor_dok`, przebieg `v2c_grupowy`,
metryki `licznik_v3/…`, tagi `sprawdzian/S1`…`S7`).

### 1. Strojenie na 40 klipach walidacyjnych

Siatkę i regułę wyboru zapisałem w nagłówku skryptu przed uruchomieniem. ByteTrack: bufor zgubionego toru (w klatkach
przy 30 fps, przy klipach 15 fps to połowa tej liczby) 15, 30, 60, 90; próg nowego toru 0,4, 0,55, 0,7, 0,85; próg
pewnej ramki 0,3, 0,45, 0,6, 0,75; minimalne IoU dopasowania 0,1 i 0,3; do tego minimalna długość toru 4, 8, 12,
16 klatek. Razem 512 ustawień dla każdego z trzech liczników torów. Kryterium: najmniejsza suma MAE palet i kartonów;
przy remisie ustawienie najbliższe domyślnemu.

| Licznik | Bufor | Próg nowego toru | Próg pewnej ramki | Min. IoU | Min. długość toru | MAE walidacji: palety / kartony | Domyślny ByteTrack, tor ≥ 4 | Ustawienia z tym samym najlepszym wynikiem |
|---|---|---|---|---|---|---|---|---|
| v3a: unikalne ID | 30 | 0,70 | 0,75 | 0,10 | 16 | 0,075 / 0,675 | 1,175 / 3,225 | 6 z 512 |
| v3c: linia bez kierunku | 15 | 0,40 | 0,45 | 0,30 | 8 | 0,150 / 0,025 | 0,200 / 0,100 | 2 z 512 |
| v3b: linia z kierunkiem | 15 | 0,40 | 0,45 | 0,30 | 8 | 0,075 / 0,025 | 0,150 / 0,100 | 2 z 512 |

Naiwną sumę stroję jednym współczynnikiem: k = mediana liczby ramek na obiekt z walidacji, 51,53 dla palet i 55,10 dla
kartonów. Wrażliwość linii z kierunkiem (najlepsza suma MAE palet i kartonów przy danej wartości parametru,
`tabele_c4_licznik_v3.md`): od 0,100 do 0,175 dla każdej wartości bufora, minimalnego IoU i długości toru; wyraźnie
psuje wynik tylko próg nowego toru 0,85 (6,375), bo wtedy wiele palet nie dostaje toru. Wybrane ustawienia są
w `doki_bc/zalozenia.yaml` (sekcja `licznik_v3`, wyliczone z danych, niezatwierdzone).

### 2. Ocena końcowa: 160 operacji testowych

Klip to jedna operacja (200 klipów, 200 numerów operacji). Noc to klipy z `oswietlenie = noc` (57 operacji), dzień to
`dzien`, `pod_slonce` i `mokra_posadzka` (103). Nocne klipy to operacje z godzin 6-8 i 14-21 (zapytanie w „SQL i kod”),
czyli po zmroku w miesiącach zimowych. MAE to średni błąd bezwzględny na operację, „błąd ze znakiem” pokazuje, czy
licznik zawyża (+), czy zaniża (−). Wpis magazyniera dodałem jako punkt odniesienia, dokument WMS też, bo o niego toczą
się spory.

**Palety, wszystkie operacje (160)**

| Licznik | MAE | Dokładnie | Błąd ≤ 1 | Błąd ze znakiem |
|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 684,281 | 0,0% | 0,0% | +684,281 |
| suma ramek / k (k z walidacji) | 2,036 | 0,0% | 34,4% | −0,628 |
| maksimum na jednej klatce | 11,081 | 0,6% | 2,5% | −11,081 |
| v3a strojony: unikalne ID | 0,237 | 80,0% | 96,2% | −0,062 |
| v3c strojony: linia bez kierunku | 0,250 | 78,1% | 96,9% | −0,100 |
| **v3b strojony: linia z kierunkiem** | **0,200** | **83,1%** | **96,9%** | −0,200 |
| v3b domyślny (docs/c4_licznik.md) | 0,212 | 81,9% | 96,9% | −0,212 |
| wpis magazyniera (odniesienie) | 0,175 | 93,1% | 93,8% | 0,000 |
| dokument WMS (odniesienie) | 0,237 | 90,6% | 90,6% | +0,075 |

**Kartony, wszystkie operacje (160)**

| Licznik | MAE | Dokładnie | Błąd ≤ 1 | Błąd ze znakiem |
|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 1 049,431 | 3,1% | 3,8% | +1 049,431 |
| suma ramek / k (k z walidacji) | 6,102 | 3,1% | 34,4% | +4,670 |
| maksimum na jednej klatce | 6,075 | 9,4% | 27,5% | −3,562 |
| v3a strojony: unikalne ID | 0,519 | 73,1% | 86,2% | +0,494 |
| v3c strojony: linia bez kierunku | 0,094 | 91,9% | 99,4% | −0,044 |
| **v3b strojony: linia z kierunkiem** | **0,094** | **91,9%** | **99,4%** | −0,044 |
| v3b domyślny | 0,081 | 93,8% | 98,8% | −0,056 |
| wpis magazyniera (odniesienie) | 0,037 | 98,1% | 98,8% | −0,013 |
| dokument WMS (odniesienie) | 0,062 | 96,9% | 96,9% | +0,037 |

**Dzień (103 operacje) i noc (57 operacji)**, MAE / dokładnie / błąd ≤ 1:

| Licznik | Palety, dzień | Palety, noc | Kartony, dzień | Kartony, noc |
|---|---|---|---|---|
| suma ramek ze wszystkich klatek | 624,835 / 0,0% / 0,0% | 791,702 / 0,0% / 0,0% | 741,068 / 4,9% / 5,8% | 1 606,649 / 0,0% / 0,0% |
| suma ramek / k | 2,209 / 0,0% / 28,2% | 1,722 / 0,0% / 45,6% | 1,224 / 4,9% / 53,4% | 14,916 / 0,0% / 0,0% |
| maksimum na jednej klatce | 10,515 / 0,0% / 1,9% | 12,105 / 1,8% / 3,5% | 5,854 / 12,6% / 35,9% | 6,474 / 3,5% / 12,3% |
| v3a strojony: unikalne ID | 0,136 / 87,4% / 99,0% | 0,421 / 66,7% / 91,2% | 0,019 / 98,1% / 100,0% | 1,421 / 28,1% / 61,4% |
| v3c strojony: linia bez kierunku | 0,175 / 84,5% / 98,1% | 0,386 / 66,7% / 94,7% | 0,049 / 95,1% / 100,0% | 0,175 / 86,0% / 98,2% |
| **v3b strojony: linia z kierunkiem** | 0,204 / 82,5% / 97,1% | 0,193 / 84,2% / 96,5% | 0,049 / 95,1% / 100,0% | 0,175 / 86,0% / 98,2% |
| v3b domyślny | 0,165 / 85,4% / 98,1% | 0,298 / 75,4% / 94,7% | 0,019 / 98,1% / 100,0% | 0,193 / 86,0% / 96,5% |
| wpis magazyniera | 0,175 / 93,2% / 94,2% | 0,175 / 93,0% / 93,0% | 0,019 / 99,0% / 99,0% | 0,070 / 96,5% / 98,2% |
| dokument WMS | 0,243 / 90,3% / 90,3% | 0,228 / 91,2% / 91,2% | 0,078 / 96,1% / 96,1% | 0,035 / 98,2% / 98,2% |

Nocą unikalne ID i linia bez kierunku wyraźnie tracą (palety: 0,421 i 0,386 wobec 0,136 i 0,175 w dzień), a linia
z kierunkiem nie, bo zerwane tory i fałszywe ramki rzadko przecinają linię w kierunku operacji. Dzienna przewaga
unikalnego ID nad linią w paletach (0,136 wobec 0,204) to wynik bez sprawdzianu (niesprawdzony).

### 3. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w nagłówku skryptu przed strojeniem i przed otwarciem prawdy testowej.
„Błąd operacji” to |błąd palet| + |błąd kartonów|; przedziały 95% z bootstrapu po operacjach (2 000 losowań, ziarno
2026). Wszystkie na 160 operacjach testowych.

| Sprawdzian | Hipoteza | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|---|
| S1 | strojenie pomaga na nowych operacjach | błąd operacji v3b strojony − domyślny: 0,000 (od −0,056 do 0,056) | różnica ≥ 0 | obalił |
| S2 | wynik walidacji nie jest zawyżony wyborem z siatki | błąd operacji na teście 0,294; walidacja 0,100 (od 0,000 do 0,225) | test powyżej górnej granicy walidacji | obalił |
| S3 | kierunek pomaga | z kierunkiem − bez kierunku: −0,050 (od −0,106 do 0,006) | różnica ≥ 0 | nie obalił |
| S4 | linia pomaga wobec samych identyfikatorów | z kierunkiem − unikalne ID: −0,462 (od −0,663 do −0,288) | różnica ≥ 0 | nie obalił |
| S5 palety | licznik liczy nie gorzej niż magazynier | MAE v3b − MAE wpisu: +0,025 (od −0,100 do 0,144) | różnica > 0 | obalił |
| S5 kartony | jw. | +0,056 (od −0,019 do 0,131) | różnica > 0 | obalił |
| S6 | licznik działa nocą tak samo jak w dzień | błąd operacji noc − dzień: +0,116 (od −0,067 do 0,319) | dolna granica > 0 | nie obalił |
| S7 | tam, gdzie dokument WMS myli się w paletach, licznik jest bliżej prawdy | bliżej w 15 z 15 operacji | mniej niż 3/4 | nie obalił |

S3 przeszedł na granicy: przedział sięga +0,006, więc przewaga kierunku jest mała i niepewna. S5 obalił wynikiem
punktowym, ale przedziały obejmują zero: na 160 operacjach nie da się rozstrzygnąć, czy licznik jest gorszy od
magazyniera, czy równy. Strojenie (S1, S2) nie przyniosło poprawy, której nie dałoby się wytłumaczyć przypadkiem:
2 ustawienia z 512 wygrały na 40 klipach przewagą kilku pomyłek.

### 4. Pięć operacji z największym błędem i przyczyny

Ranking według błędu operacji v3b strojonego (przy remisie większy błąd palet).

| Klip | Operacja | Typ | Oświetlenie | Palety: prawda / v3b / v3a / wpis / dokument | Kartony: prawda / v3b / v3a / wpis / dokument | Błąd operacji |
|---|---|---|---|---|---|---|
| KL-181 | OP0090807 | PZ | noc | 19 / 19 / 19 / 19 / 19 | 27 / 24 / 31 / 27 / 27 | 3 |
| KL-041 | OP0068409 | PZ | dzień | 20 / 18 / 18 / 23 / 23 | 0 / 0 / 0 / 0 / 0 | 2 |
| KL-057 | OP0038994 | PZ | noc | 25 / 23 / 23 / 25 / 25 | 2 / 2 / 2 / 2 / 2 | 2 |
| KL-065 | OP0029061 | PZ | noc | 18 / 16 / 17 / 18 / 18 | 6 / 6 / 8 / 6 / 6 | 2 |
| KL-075 | OP0083355 | PZ | dzień | 24 / 22 / 24 / 24 / 24 | 19 / 19 / 19 / 19 / 19 | 2 |

Wszystkie pięć to przyjęcia i we wszystkich licznik zaniża. Obejrzałem nagrania tych operacji z licznikiem
(ustawienia strojone; ilustracje w `docs/img/`, klatki wybrane po obejrzeniu). Opis przyczyn to obserwacja z nagrań:

- **Dwie palety piętrowo na jednym wózku** (KL-075, KL-065; prawdopodobnie też KL-057, gdzie nocą dwa ładunki jadą
  obok siebie, a lewy ma najpierw dwie nakładające się ramki, potem jedną wysoką). Przy przyjęciu wózek wiezie czasem dwie palety
  jedna na drugiej. Górną część stosu zasłania ściana nad bramą, więc detektor widzi stos jako jedną wysoką paletę
  albo rysuje drugą ramkę dopiero wtedy, gdy stos jest już w hali. Tor drugiej palety zaczyna się wtedy za linią,
  a licznik zalicza jeden przejazd na dwie palety. W KL-075 unikalne ID policzyło 24 palety, czyli tory były, ale dwa
  z nich zaczęły się za progiem. W KL-065 nocą stos dostaje jedną ramkę (unikalne ID też zaniża: 17 przy prawdzie 18).
  ![KL-075](img/c4_licznik_v3_KL-075.jpg)
  ![KL-065](img/c4_licznik_v3_KL-065.jpg)
- **Gęsto ułożone kartony na wózku platformowym nocą** (KL-181). Tylne rzędy kartonów detektor rozróżnia dopiero, gdy
  wózek przejechał próg, a sąsiednie kartony zamieniają się identyfikatorami (unikalne ID: 31 przy prawdzie 27).
  ![KL-181](img/c4_licznik_v3_KL-181.jpg)
- **Gęsty ruch: dwa wózki obok siebie i wózki przejeżdżające w poprzek progu** (KL-041). Palety bywają zasłonięte
  dokładnie na linii i tor zrywa się przy progu. Tu dokument WMS i magazynier podają 23 palety, licznik 18, prawda 20.
  ![KL-041](img/c4_licznik_v3_KL-041.jpg)

Te przyczyny pasują do liczb z całego testu:

| Klasa | Typ | Pora | Operacje | Z błędem v3b | W tym zaniżone | MAE |
|---|---|---|---|---|---|---|
| paleta | PZ | dzień | 46 | 18 | 18 | 0,457 |
| paleta | PZ | noc | 32 | 8 | 8 | 0,312 |
| paleta | WZ | dzień | 57 | 0 | 0 | 0,000 |
| paleta | WZ | noc | 25 | 1 | 1 | 0,040 |
| karton | PZ | dzień | 46 | 1 | 0 | 0,022 |
| karton | PZ | noc | 32 | 6 | 6 | 0,250 |
| karton | WZ | dzień | 57 | 4 | 2 | 0,070 |
| karton | WZ | noc | 25 | 2 | 1 | 0,080 |

Błąd palet ma 26 z 78 przyjęć i 1 z 82 wydań, a przy wydaniu wózek wiezie zawsze jedną paletę (data/README.md). Tory
bez przejazdu, które zaczynają się do 100 px za linią po stronie docelowej, ma 22 z 27 operacji z zaniżoną liczbą palet
i 33 ze 133 operacji z dokładną liczbą. To zgadza się z mechanizmem z nagrań, ale nie jest jego dowodem
(niesprawdzony): taki tor bywa też drugim kawałkiem przerwanego toru palety, którą licznik już zaliczył.

## SQL i kod

Z katalogu głównego repozytorium. Ramki detektora v2c z każdej klatki 200 klipów zapisuje
`c4_liczenie.ramki_klipu` w `data_work/liczenie/v2c_grupowy/nms_iou_0.50/`. Dla klipów testowych istniały już przed tym
krokiem; dwa z nich (KL-041, KL-150) przeliczyłem od nowa i dostałem identyczne ramki.

```bash
# 1. strojenie na 40 klipach walidacyjnych (tabela 1; zapisuje sekcję licznik_v3 w doki_bc/zalozenia.yaml), ok. 2 min
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 strojenie
# 2. próba kodu oceny na walidacji (nie jest oceną)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 proba
# 3. ocena końcowa na teście (tabele 2-4 i sprawdziany); drugie uruchomienie kończy się błędem
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 ocena-koncowa
# 4. przyczyny (tabela w sekcji 4) z pliku wyników, bez ponownego otwierania klipy_test_gt; ilustracje do docs/img/
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 przyczyny
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik_v3 ilustracje
# licznik na jednym klipie ze strojonymi ustawieniami (na żywo, przez kontrakt detektora), z nagraniem
PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-075 --wersja v2c_grupowy \
    --strojone linia_z_kierunkiem --wideo data_work/licznik_v3/wideo/KL-075.mp4
# MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v2c_grupowy
```

Najważniejsze fragmenty `c4_licznik_v3.py`:

- `siatka`, `_ocen_ustawienie`, `strojenie`: licznik na zapisanych ramkach dla 128 ustawień ByteTracka (8 procesów),
  liczniki przy 4 długościach toru, wybór według sumy MAE z regułą remisu, k sumy z walidacji, `zapisz_zalozenia`.
- `przewidywania`: wszystkie liczniki na klipach testowych, policzone przed otwarciem prawdy.
- `ocena_koncowa`: prawda tylko przez `wideo.prawda_klipow_test_do_oceny_koncowej(ocena_koncowa=True)`, raz (plik
  wyników blokuje drugie otwarcie i zapisuje się zaraz po odczycie).
- `ocena`: miary na operację (MAE, dokładnie, błąd ≤ 1, błąd ze znakiem) w podziale na klasy i pory, sprawdziany
  S1-S7, 5 operacji z największym błędem.
- `tory_zaczete_za_linia`, `przyczyny`: tabela przyczyn; `ilustracje`: siatki klatek z nagrań licznika.
- W `doki_bc/licznik.py`: `Licznik.stan` liczy też linię bez kierunku (`linia_bez_kierunku`: tory od minimalnej
  długości, które choć raz przecięły linię), `ustawienia_strojone(...)` czyta sekcję `licznik_v3`.

Pora operacji a oświetlenie klipu (podział dzień/noc):

```sql
SELECT m.oswietlenie, count(*) AS klipy, list(DISTINCT hour(o.data_czas_start) ORDER BY hour(o.data_czas_start)) AS godziny
FROM 'data/wideo/klipy_metadane.parquet' m JOIN 'data/wms/wms_operacje.parquet' o USING (nr_operacji)
GROUP BY 1;
-- klip = operacja: 200 klipów, 200 numerów operacji
SELECT count(*), count(DISTINCT nr_operacji) FROM 'data/wideo/klipy_metadane.parquet';
```
