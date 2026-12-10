# C4: Ramki zespołu według instrukcji v2 i zbiór YOLO do douczania detektora

Data raportu: 2026-12-10 · Wersja: ramki `labels_v2` (instrukcja anotacji v2, wariant „karton na palecie bez ramki”,
zatwierdzony 2026-12-10; poprawka automatyczna tylko w tej zasadzie). Nie oceniam żadnej wersji licznika, więc raport
nie ma wiersza w `evals/porownanie.md`. · Stan danych: eksport z 2026-09-30

## Wnioski

Z klatek anotatora B usunąłem 1 403 ramki kartonów stojących na paletach (trening 942, walidacja 244, test 217): każdy
karton z co najmniej połową pola w ramce palety, także wystający poza nią najwyżej o 11,8 px. Klatki A i pozostałe
ramki są bajt w bajt takie jak u zespołu. Sprawdziany L1-L7 nie obaliły poprawki: po niej A i B rysują podobnie dużo
kartonów (2,95 i 3,27 na klatkę, p 0,428; przed poprawką B miał 8,79), a w 10 przykładach przed i po każda usunięta
ramka to karton na palecie, a trzy graniczne kartony B, które zostały, leżą na wózku ręcznym obok palety. L8 obalił
tylko w części testowej: jeden karton anotatora A (37,9% pola w palecie) wpada w przerwę między 12,0% a 86,7%, w której
decyzja zależy od progu; zbioru to nie zmienia, bo klatek A nie poprawiałem, ale ten karton trzeba obejrzeć ręcznie.
Dla Glazurexu znaczy to, że w `data_work/labels_v2/` jest gotowy zbiór YOLO z podziałem po nagraniu (84, 18 i 18
nagrań), na którym detektor uczy się jednej definicji kartonu, zgodnej z dokumentem WMS. Ładunek na widłach i obiekty
ucięte kadrem nadal wymagają ręcznego przeglądu według v2.

## Tabele

Liczby pochodzą z dwóch poleceń (sekcja „SQL i kod”). `api/api/ai/detektor_dok/anotacje_v2.py` robi poprawkę i zapisuje
zbiór, a `api/api/ai/detektor_dok/evals/c4_anotacje_v2.py` liczy sprawdziany, tabele i rysunki. Wyniki leżą
w `api/api/ai/detektor_dok/evals/wyniki_c4_anotacje_v2.json`, a tabele w tej samej postaci co niżej
w `api/api/ai/detektor_dok/evals/tabele_c4_anotacje_v2.md`.

**Reguła.** Z klatki anotatora B usuwam ramkę `karton`, jeśli co najmniej połowa jej pola leży w ramce jednej palety
na tej samej klatce. Próg połowy pola obejmuje kartony wystające kilka pikseli poza ramkę palety, o które prosiłeś.
Ustaliłem go w poprzednim raporcie (docs/c4_anotacje.md, tabela 4) na treningu i walidacji. Rzeczywista przerwa jest
dużo szersza: żaden karton nie ma od 12,0% do 86,7% pola w palecie (sprawdzian L8). Pliki YOLO zespołu przepisuję
wiersz po wierszu i pomijam tylko usunięte wiersze, więc zostawione ramki nie zmieniają ani jednej cyfry.

**Część testowa.** Część `test` podziału grupowego przeniosłem do v2 tą samą regułą, bez oglądania jej ramek. Bez tego
ocena końcowa karałaby detektor za niewykrywanie kartonów, których v2 nie każe rysować. Z testu podaję tylko liczniki
i nazwę jednej klatki do ręcznego sprawdzenia (L8). Żaden rysunek nie pokazuje klatek testowych.

### Tabela 1. Sprawdziany

Hipotezy i progi L1-L7 zapisałem w opisie `c4_anotacje_v2.py` przed pierwszym uruchomieniem skryptu. Znałem wtedy liczbę
usuniętych ramek w każdej części. L8 dopisałem po obejrzeniu tabel 3 i 4, więc jego próg jest słabszy. Werdykty L1-L6
i L8 liczy kod (klucz `sprawdziany` w `wyniki_c4_anotacje_v2.json`), a L7 to moja ocena 10 rysunków.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| L1 | Poprawka usuwa tylko kartony B stojące na paletach, a reszty nie rusza | wszystkie 600 klatek: wiersze v2 to wiersze zespołu w tej samej kolejności; każdy usunięty wiersz to karton B z ≥ 50% pola w palecie; w plikach v2 żaden karton B nie ma ≥ 50% pola w palecie (reguła liczona od nowa) | choć jeden wyjątek | 0 klatek z innymi wierszami, 0 usuniętych spoza reguły, 0 obcych wierszy, 0 kartonów B na paletach po poprawce | nie obalił |
| L2 | Klatki A są bez zmian | plik v2 wobec pliku zespołu, bajt w bajt | choć jedna różnica | 0 z 360 klatek A innych; reguła nie wskazuje u A żadnego kartonu w żadnej części | nie obalił |
| L3 | YOLO v2 i `zespol_coco_v2.json` mają te same ramki | liczba ramek w każdej klatce i para każdej ramki COCO w YOLO (ta sama klasa, ≤ 1 px) | choć jedna klatka niezgodna | 4 069 = 4 069 ramek, 0 klatek niezgodnych, największa różnica 0,10 px; w COCO tylko `wersja_instrukcji: v2` | nie obalił |
| L4 | Zbiór YOLO jest kompletny i podzielony po nagraniu | dowiązania i etykiety wobec `podzial_grupowy`, cel dowiązania, etykieta tam, gdzie szuka jej Ultralytics, nagrania w jednej części, `dataset.yaml` (tabela 7) | choć jedna niezgodność | 0 niezgodności | nie obalił |
| L5 | Po poprawce A i B rysują podobnie dużo kartonów na klatkę | kartony na klatkę, B − A, test permutacyjny po nagraniach, trening i walidacja (tabela 5) | p < 0,01 albo \|B − A\| > 1 | 3,27 wobec 2,95 (+0,33), p 0,428 | nie obalił |
| L6 | U B nie zostały ramki w stylu „karton na palecie” | pole każdej ramki kartonu B po poprawce wobec największej ramki kartonu A (tabela 6) | choć jedna ramka B większa | największa zostawiona ramka B 10 812 px², największa A 11 887 px²; 0 większych | nie obalił |
| L7 | W przykładach każda usunięta ramka to karton na palecie, a graniczne kartony, które zostają, nie stoją na palecie | ocena wzrokowa 10 rysunków przed i po (rysunki 1-10) | choć jeden kontrprzykład | 0 kontrprzykładów: usunięte kartony leżą na paletach (także na widłach), a 3 graniczne kartony B (wszystkie, tabela 4) leżą na wózku ręcznym obok palety | nie obalił |
| L8 | Wynik nie zależy od tego, że próg to akurat 50% | przerwa między największym udziałem pola w palecie wśród kartonów, które zostają, a najmniejszym wśród usuniętych (trening i walidacja); kartony testu w tej przerwie | przerwa < 20 pp albo choć jeden karton testu w przerwie | przerwa od 12,0% do 86,7% (74,7 pp); 1 karton testu w przerwie: anotator A, 37,9% pola w palecie, zostaje | obalił |

**Co znaczy obalony L8.** Na treningu i walidacji ten sam wynik daje każdy próg od 12,0% do 86,7%. W części testowej
jeden karton ma 37,9% pola w ramce palety, więc przy progu poniżej tej wartości reguła by go objęła. To karton
anotatora A z klatki KA-008_f0083. Klatek A poprawka nie zmienia (tak brzmiało polecenie), więc `labels_v2` nie zależy
od progu. Według v2 karton na palecie nie powinien mieć ramki u nikogo, więc ten jeden karton trzeba obejrzeć ręcznie.
Nie oglądałem go, bo to klatka testowa (pytanie na końcu).

### Tabela 2. Ramki przed i po poprawce

W części `test` podaję tylko ramki razem i usunięte kartony, bez podziału na klasy.

| Część | Anotator | Nagrania | Klatki | Ramki przed | Ramki po | Usunięte kartony | Klatki z usuniętym kartonem | Kartony przed | Kartony po | Palety, wózki, osoby (bez zmian) |
|---|---|---|---|---|---|---|---|---|---|---|
| trening | A | 48 | 240 | 1 604 | 1 604 | 0 | 0 | 693 | 693 | 911 |
| trening | B | 36 | 180 | 2 235 | 1 293 | 942 | 68 | 1 572 | 630 | 663 |
| walidacja | A | 11 | 55 | 368 | 368 | 0 | 0 | 176 | 176 | 192 |
| walidacja | B | 7 | 35 | 464 | 220 | 244 | 13 | 318 | 74 | 146 |
| test | A | 13 | 65 | 419 | 419 | 0 | 0 | – | – | – |
| test | B | 5 | 25 | 382 | 165 | 217 | 15 | – | – | – |

### Tabela 3. Usunięte kartony: udział pola w palecie i wysunięcie poza nią (trening i walidacja)

Wysunięcie to największa odległość, o jaką ramka kartonu wychodzi poza ramkę palety, w której leży największa część
jego pola. Usunięte kartony wystają najwyżej o 11,8 px. Żaden usunięty karton nie leży blisko progu: najmniejszy udział
pola w palecie to 86,7% (L8).

| Udział pola w ramce palety | Usunięte kartony | Wysunięcie 0 px (w całości) | Wysunięcie do 2 px | Wysunięcie 2-5 px | Wysunięcie ponad 5 px | Wysunięcie max (px) |
|---|---|---|---|---|---|---|
| 50-90% | 7 | 0 | 0 | 0 | 7 | 11,8 |
| 90-99,9% | 498 | 0 | 270 | 191 | 37 | 10,2 |
| 99,9-100% | 681 | 596 | 85 | 0 | 0 | 0,2 |
| razem | 1 186 | 596 | 355 | 191 | 44 | 11,8 |

### Tabela 4. Kartony graniczne: mniej niż połowa pola w ramce palety (trening i walidacja)

Wszystkie kartony, które dotykają ramki palety, ale leżą w niej mniej niż w połowie. Reguła je zostawia. Trzy kartony B
pokazują rysunki 5 i 6: leżą na wózku ręcznym obok palety, a nie na palecie (L7). Kartonów A poprawka nie dotyczy.

| Klatka | Część | Anotator | Udział pola w ramce palety | Ramka (x0, y0, x1, y1 px) | Decyzja reguły |
|---|---|---|---|---|---|
| KA-044_f0507 | trening | A | 2,9% | 517, 107, 594, 165 | zostaje |
| KA-044_f0507 | trening | A | 2,9% | 593, 147, 664, 225 | zostaje |
| KA-044_f0507 | trening | A | 0,0% | 592, 100, 662, 163 | zostaje |
| KA-114_f0529 | walidacja | B | 12,0% | 513, 181, 590, 259 | zostaje |
| KA-045_f0089 | trening | B | 6,0% | 638, 191, 716, 270 | zostaje |
| KA-045_f0089 | trening | B | 3,8% | 712, 195, 794, 262 | zostaje |

„0,0%” w trzecim wierszu to udział większy od zera, ale mniejszy niż 0,05%.

### Tabela 5. Kartony na klatkę u A i B przed i po poprawce (sprawdzian L5)

Trening i walidacja: 510 klatek, 59 nagrań A i 43 nagrania B. Test permutacyjny po nagraniach (10 000 losowań, ziarno
2026), jak w docs/c4_anotacje.md.

| Kartony na klatkę | A | B | B − A | p (permutacja nagrań) |
|---|---|---|---|---|
| przed poprawką (labels_zespol) | 2,95 | 8,79 | +5,84 | < 0,001 |
| po poprawce (labels_v2) | 2,95 | 3,27 | +0,33 | 0,428 |

### Tabela 6. Wielkość ramek kartonów (sprawdzian L6)

Kartony B, które zostały, mają podobną wielkość jak kartony A (mediana 6 409 i 6 225 px²). Usunięte miały medianę
19 063 px², bo B obrysowywał nimi kolumny paczek przez całą wysokość ładunku (docs/c4_anotacje.md, rysunek 3).

| Kartony | Ramki | Pole min (px²) | Mediana (px²) | Max (px²) |
|---|---|---|---|---|
| A (bez zmian) | 869 | 1 957 | 6 225 | 11 887 |
| B po poprawce (zostają) | 704 | 2 029 | 6 409 | 10 812 |
| B usunięte (na paletach) | 1 186 | 2 347 | 19 063 | 55 650 |

### Tabela 7. Zbiór YOLO w data_work/labels_v2 (sprawdzian L4)

| Część | Klucz w dataset.yaml | Nagrania | Klatki w podziale | Dowiązania w images/ | Pliki w labels/ | Puste pliki etykiet |
|---|---|---|---|---|---|---|
| trening | train | 84 | 420 | 420 | 420 | 0 |
| walidacja | val | 18 | 90 | 90 | 90 | 0 |
| test | test | 18 | 90 | 90 | 90 | 0 |

Zawartość `data_work/labels_v2/`:

- `labels/<część>/<klatka>.txt`: ramki YOLO według v2 (klasy 0 paleta, 1 karton, 2 wozek_widlowy, 3 osoba);
- `images/<część>/<klatka>.jpg`: względne dowiązania symboliczne do `data/wideo/klatki_anotacja/images/` (w `data/`
  nic się nie zmieniło);
- `dataset.yaml`: `train: images/trening`, `val: images/walidacja`, `test: images/test` i `names`, bez klucza `path`;
- `zespol_coco_v2.json`: te same ramki w COCO; opis klatki ma `podzial`, `wersja_instrukcji: v2` i `zakres_poprawki:
  kartony_na_paletach_usuniete_automatycznie`;
- `zmiany.csv`: 1 403 usunięte ramki (klatka, nagranie, część, anotator, numer i treść wiersza YOLO, ramka w pikselach,
  udział pola w palecie, wysunięcie);
- `README.md`: krótki opis.

Format sprawdziłem w kodzie Ultralytics 8.4.232: pobrałem pakiet do katalogu tymczasowego i przeczytałem go, nie
instalując (Context7 i strona dokumentacji były niedostępne). `img2label_paths` zamienia ostatnie `/images/` w ścieżce
zdjęcia na `/labels/` i rozszerzenie na `.txt`. `get_img_files` zbiera zdjęcia z katalogu globem i nie rozwija dowiązań.
Gdy w YAML brakuje `path`, katalogiem zbioru jest katalog pliku YAML (`check_det_dataset`). Etykieta każdego
dowiązania leży więc tam, gdzie Ultralytics jej szuka, i to sprawdza L4. Samego treningu Ultralytics nie uruchamiałem:
biblioteki nie ma w projekcie.

### Rysunki 1-10. Przykłady przed i po

Klatki wybrał kod: tylko klatki B z treningu i walidacji, każda klatka raz, według reguły z opisu `c4_anotacje_v2.py`.
Są tam 2 klatki z kartonem, który najbardziej wystaje poza paletę, 2 z kartonem najbliżej progu 50%, 2 z kartonem
granicznym, który zostaje, 1 z największą liczbą usuniętych kartonów i 3 losowe z różnych nagrań (ziarno 2026).

Po lewej ramki zespołu („PRZED”), po prawej `labels_v2` („PO”). Kolory: niebieski paleta, pomarańczowy karton, zielony
wózek widłowy, różowy osoba. Czerwony to karton usunięty (tylko „PRZED”), a żółty to karton graniczny, który zostaje.
Przykłady 1-6 to wycinki wokół kartonu z wyboru i jego palety. Przykłady 7-10 to całe klatki.

| Przykład | Klatka | Część | Oświetlenie | Dlaczego wybrana | Kartony przed | Usunięte | Kartony po | Karton z wyboru: udział pola w palecie | wysunięcie (px) | Rysunek |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | KA-006_f0357 | trening | dzień | usunięty karton najbardziej wystaje poza paletę | 12 | 12 | 0 | 86,7% | 11,8 | img/c4_anotacje_v2_01.jpg |
| 2 | KA-045_f0150 | trening | mokra posadzka | usunięty karton najbardziej wystaje poza paletę | 12 | 12 | 0 | 95,4% | 10,2 | img/c4_anotacje_v2_02.jpg |
| 3 | KA-076_f0413 | trening | dzień | usunięty karton najbliżej progu 50% pola | 17 | 15 | 2 | 87,4% | 9,1 | img/c4_anotacje_v2_03.jpg |
| 4 | KA-077_f0225 | trening | dzień | usunięty karton najbliżej progu 50% pola | 16 | 15 | 1 | 87,6% | 8,4 | img/c4_anotacje_v2_04.jpg |
| 5 | KA-114_f0529 | walidacja | dzień | karton graniczny zostaje | 19 | 15 | 4 | 12,0% | 66,7 | img/c4_anotacje_v2_05.jpg |
| 6 | KA-045_f0089 | trening | mokra posadzka | karton graniczny zostaje | 19 | 13 | 6 | 6,0% | 67,9 | img/c4_anotacje_v2_06.jpg |
| 7 | KA-109_f0445 | walidacja | dzień | najwięcej usuniętych kartonów na klatce | 37 | 37 | 0 | – | – | img/c4_anotacje_v2_07.jpg |
| 8 | KA-115_f0288 | trening | pod słońce | losowa klatka z poprawką | 10 | 10 | 0 | – | – | img/c4_anotacje_v2_08.jpg |
| 9 | KA-031_f0100 | trening | dzień | losowa klatka z poprawką | 19 | 16 | 3 | – | – | img/c4_anotacje_v2_09.jpg |
| 10 | KA-082_f0190 | trening | mokra posadzka | losowa klatka z poprawką | 21 | 18 | 3 | – | – | img/c4_anotacje_v2_10.jpg |

Co widać na rysunkach. To obserwacja, a podstawą werdyktu L7 jest ta ocena wzrokowa.

1. **KA-006_f0357**: 12 ramek kartonów na paletach (w wycinku głównie na palecie z paczkami płytek w naczepie).
   Kilka wystaje poza paletę w prawo i w dół, najbardziej o 11,8 px. Po poprawce zostaje sama ramka palety.
2. **KA-045_f0150**: paleta na widłach wózka, widziana przez dach kabiny. Ramki kartonów wystają o kilka pikseli poza
   ramkę palety i wszystkie znikają. Ramki wózka i palety zostają.
3. **KA-076_f0413** i 4. **KA-077_f0225**: B narysował 17 i 16 kartonów, a reguła usuwa po 15, wszystkie z palet.
   Zostają 2 i 1 kartony luźne, które leżą poza wycinkiem, a paleta w wycinku ma jedną ramkę.
5. **KA-114_f0529**: żółty karton (12,0% pola w ramce palety) leży na niebieskim wózku ręcznym tuż obok palety.
   Słusznie zostaje, razem z trzema innymi kartonami na wózku. Usunięte są tylko kartony z palety na widłach.
6. **KA-045_f0089**: to samo. Dwa kartony na wózku ręcznym dotykają ramki palety (6,0% i 3,8% pola) i zostają.
7. **KA-109_f0445**: 37 kartonów na paletach w naczepie, po bokach hali i na widłach. Po poprawce zostają same ramki
   palet, wózków i osób. Paleta na widłach lewego wózka, przy dolnej krawędzi kadru, nie ma ramki ani przed, ani
   po. Tego v2 nie poprawia automatycznie (zasada 3 v2, przegląd ręczny).
8. **KA-115_f0288** (pod słońce): kartony na dwóch paletach, w tym na palecie na widłach. Usunięte wszystkie 10.
9. **KA-031_f0100**: usunięte kartony z trzech palet, a trzy kartony na wózku ręcznym zostają. Biała paleta przy dolnej
   krawędzi kadru nie ma ramki ani przed, ani po.
10. **KA-082_f0190** (mokra posadzka): usunięte kartony z trzech palet, a trzy kartony na wózku ręcznym w naczepie
    zostają.

![Przykład 1](img/c4_anotacje_v2_01.jpg)
![Przykład 2](img/c4_anotacje_v2_02.jpg)
![Przykład 3](img/c4_anotacje_v2_03.jpg)
![Przykład 4](img/c4_anotacje_v2_04.jpg)
![Przykład 5](img/c4_anotacje_v2_05.jpg)
![Przykład 6](img/c4_anotacje_v2_06.jpg)
![Przykład 7](img/c4_anotacje_v2_07.jpg)
![Przykład 8](img/c4_anotacje_v2_08.jpg)
![Przykład 9](img/c4_anotacje_v2_09.jpg)
![Przykład 10](img/c4_anotacje_v2_10.jpg)

## Czego poprawka nie zrobiła

- **Inne zasady v2.** Ładunek na widłach dostaje własną ramkę (rysunki 7 i 9: palety przy dolnej krawędzi kadru bez
  ramki), obowiązuje próg 30% dla obiektów uciętych kadrem, a w stosie luźnych kartonów rysuje się tylko widoczną część.
  Tego nie da się zrobić regułą na ramkach, potrzebny jest przegląd przez zespół według v2. Ile klatek tego wymaga,
  nie policzono, bo ramek, których brakuje, nie widać w danych.
- **Karton testu w przerwie progu** (L8): KA-008_f0083, anotator A, 37,9% pola w ramce palety. Do obejrzenia przez
  zespół.
- **Kartony na palecie, której B nie obrysował.** Takie kartony reguła uznałaby za luźne. Że ich nie ma, wskazują L5
  i L6 (zostawione kartony B są tak duże i tak liczne jak u A), ale ręcznie nie sprawdziłem każdej klatki.

## SQL i kod

Raport nie ma zapytań SQL: wszystkie liczby pochodzą z kodu na plikach z `data/wideo/klatki_anotacja/` (czytanych przez
adapter `api/api/adapters/pliki/wideo.py`, tylko odczyt) i na zapisanym zbiorze `data_work/labels_v2/`. Kolejność
poleceń z katalogu głównego:

```bash
# 1. Poprawka i zbiór YOLO (katalog data_work/labels_v2/ powstaje od nowa, ok. 2 s)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.anotacje_v2
# 2. Sprawdziany, tabele i rysunki (ok. 5 s)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_anotacje_v2
```

Testy: `poetry run pytest api/tests/test_c4_anotacje_v2.py`. Sprawdzają regułę z wystającym kartonem, zapis tylko
w `data_work/`, `dataset.yaml`, regułę ścieżek Ultralytics i dostęp do części testowej tylko po jawnym parametrze.

- **Reguła** (`anotacje_v2.py`): `ramka_z_wiersza` (wiersz YOLO → piksele klatki 1280 × 720), `udzial_pola`,
  `kartony_na_paletach`. Dla każdej ramki liczy największy udział pola kartonu w ramce palety i wysunięcie poza tę
  paletę; karton „na palecie” ma udział ≥ 0,5. `plan_poprawki` daje jeden wiersz na każdą ramkę YOLO zespołu
  z decyzją `usun` (karton na palecie i anotator B). `coco_v2` stosuje tę samą regułę do ramek COCO. Część `test`
  czyta przez `wideo.coco_zespolu(..., przenosze_test_do_nowej_instrukcji=True)`; bez tego parametru adapter odmawia.
- **Zapis** (`zapisz`): usuwa poprzedni wynik, ale tylko wewnątrz `data_work/` (`_czysc_katalog`), przepisuje
  zostawione wiersze YOLO bez zmian, zakłada dowiązania, zapisuje `dataset.yaml` (`tekst_yaml`), `zespol_coco_v2.json`,
  `zmiany.csv` i `README.md`.
- **Tabela 1**: `sprawdzian_l1` … `sprawdzian_l4`, `sprawdzian_l8`, L5 w `tabela_kartonow_na_klatke`, L6
  w `tabela_wielkosci` (`c4_anotacje_v2.py`). L4 odtwarza regułę Ultralytics w `_etykieta_ultralytics`.
- **Tabela 2**: `tabela_przed_po`. **Tabela 3**: `tabela_usunietych`. **Tabela 4**: `tabela_granicznych`.
- **Tabela 5 (L5)**: `tabela_kartonow_na_klatke`; test permutacyjny `permutacja_nagran` z `c4_anotacje.py`.
- **Tabela 6 (L6)**: `tabela_wielkosci`. **Tabela 7 (L4)**: `sprawdzian_l4`.
- **Rysunki 1-10**: `wybierz_przyklady`, `rysuj_przyklad`, `_panel`, `_wycinek`; tabela przykładów:
  `tabela_przykladow`.

## Decyzje podjęte bez właściciela danych

- **Próg: połowa pola kartonu w ramce palety.** Polecenie mówiło o kartonach „stojących na palecie, także wystających
  kilka pikseli”. Próg połowy pola obejmuje wystające (do 11,8 px) i nie obejmuje kartonów tylko dotykających palety.
  Na treningu i walidacji każdy próg od 12,0% do 86,7% daje ten sam wynik (L8).
- **Część testowa przeniesiona do v2 bez oglądania.** Inaczej ocena końcowa mierzyłaby zgodność z konwencją B, a nie
  z v2. Reguły nie stroiłem na teście. Z testu raport podaje tylko liczniki i nazwę jednej klatki do przeglądu,
  a adapter wydaje ramki testu tylko po jawnym parametrze `przenosze_test_do_nowej_instrukcji`.
- **Tylko anotator B**, zgodnie z poleceniem. U A reguła nie wskazuje żadnego kartonu w żadnej części (L2), więc wynik
  jest taki sam, jak gdyby zastosować v2 do wszystkich.
- **Układ katalogów pod Ultralytics.** `images/` z dowiązaniami i `labels/` obok, części nazwane po polsku (`trening`,
  `walidacja`, `test`), a klucze YAML takie, jakich wymaga Ultralytics (`train`, `val`, `test`). Bez `path`, żeby zbiór
  działał niezależnie od tego, gdzie leży repozytorium.
- **COCO też w v2**, z polami `wersja_instrukcji` i `zakres_poprawki` (projekt v2 przewidywał pole wersji), żeby ramek
  z różnych wersji nie mieszać.
- **Bez wiersza w `evals/porownanie.md` i bez MLflow**: to dane do treningu, a nie wersja licznika.
- **Format YOLO sprawdzony w kodzie pakietu**, bo Context7 i strona dokumentacji nie były dostępne (brak uprawnień).
  Pakiet `ultralytics` 8.4.232 pobrałem do katalogu tymczasowego tylko do przeczytania; nie dodałem go do projektu.

## Pytania

- Czy zespół ma obejrzeć karton z klatki testowej KA-008_f0083 (anotator A, 37,9% pola w ramce palety)? Jeśli stoi na
  palecie, według v2 trzeba usunąć jego ramkę, a ja nie oglądam klatek testowych.
- Czy przygotować dla zespołu listę klatek do ręcznego przeglądu pozostałych zasad v2, np. klatki z wózkiem, pod którym
  przy dolnej krawędzi kadru nie ma ramki palety (rysunki 7 i 9)? Trening detektora na `labels_v2` przed takim
  przeglądem nauczy go pomijać część ładunku na widłach.
- Czy dodać do projektu `ultralytics` (`poetry add ultralytics`) i zacząć od wersji `Liczenie palet v1` douczonej na
  `labels_v2`? To biblioteka na licencji AGPL-3.0, więc warto to potwierdzić z IT.
