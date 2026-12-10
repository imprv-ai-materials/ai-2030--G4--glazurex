# C4: Doki: klipy i klatki z kamer nad bramą

Data raportu: 2026-12-10 · Wersja: v1 (opis danych przed pierwszym licznikiem; nic nie trenuję i nie oceniam żadnej
wersji, więc raport nie ma wiersza w `evals/porownanie.md`) · Stan danych: eksport z 2026-09-30

## Wnioski

W `data/wideo/` jest 200 klipów MP4 z kamer nad dokami (H.264, 640 × 360 px, 15 fps, każdy 30-120 s, razem 214,7 minuty
nagrań) i 740 klatek JPEG 1280 × 720 px: 80 w `klatki_v1` z policzonymi paletami i kartonami na klatce, 600
w `klatki_anotacja` (po 5 klatek ze 120 nagrań, podział grupowy 84/18/18 nagrań) i 60 nocnych w `test_noc`. Pliki
zgadzają się z metadanymi i z WMS (sprawdziany W1-W4, W6 i W8-W11 nie obaliły). Klipy to 40 walidacyjnych i 160
testowych, po 100 przyjęć (PZ, doki 13-20) i wydań (WZ, doki 1-12), w oświetleniu: dzień 45,0%, noc 35,0%, pod słońce
12,0% i mokra posadzka 8,0%. Noc widać w samych pikselach (mediana jasności 71,0-71,4 wobec 151,8-152,9 w dzień, reguła
progu trafia w 100% klatek i klipów, K1 nie obalił), a sprawdzian pory dnia W5 obalił się na 7 klipach nocnych
z zimowych popołudni (listopad-luty, start operacji 14:19-15:41), co wskazuje raczej na mój próg niż na błąd
w metadanych. Najważniejsze dla oceny licznika: klipy nie są losową próbą operacji, bo magazynier wpisał inne liczby
niż dokument w 12,5% klipów, a we wszystkich operacjach WMS w 1,3% (W13 obalił), więc trafność licznika i obu liczb
z WMS zmierzona na tych klipach nie przeniesie się wprost na codzienną pracę doków. Dla Glazurexu znaczy to, że licznik
bez trenowania stroimy na 40 klipach walidacyjnych (w nich tylko po 5 klipów pod słońce i z mokrą posadzką) i wynik
podajemy osobno dla każdego oświetlenia i dla klipów z rozbieżnością między WMS a dokumentem, linię liczącą bierzemy
z metadanych każdego klipu (196 różnych linii na 200 klipów), a 160 klipów testowych oceniamy raz, na końcu.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_dane.py` (zapytania i kod w sekcji „SQL i kod”). Wyniki
leżą w `api/api/ai/detektor_dok/evals/wyniki_c4_dane.json`, a tabele w tej samej postaci co niżej
w `api/api/ai/detektor_dok/evals/tabele_c4_dane.md`. Procent w nawiasie to udział w kolumnie albo w wierszu (opis pod
tabelą).

Zbiory testowe służą tylko do oceny wersji (CLAUDE.md, zasada 1). To 160 klipów testowych, klatki `test_noc` i część
`test` podziału grupowego `klatki_anotacja`, którą traktuję tak samo. Liczę w nich pliki, czytam nagłówki plików
i metadane, ale nie liczę statystyk pikseli i nie biorę z nich przykładów do rysunku. `klipy_test_gt` skrypt nie otwiera
wcale. Klip testowy to klip z `klipy_metadane` bez wiersza w `klipy_walidacja_gt`, a z tej tabeli skrypt czyta tylko
`id_klipu`. Anotacji `test_noc` (`labels/`, `coco.json`) skrypt nie otwiera, liczy tylko nazwy plików. Z
`zespol_coco.json` czyta tylko opisy klatek (`images`: plik, nagranie, oświetlenie, wymiary, anotator), bez ramek.

Jasność to średnia jasność klatki (0 = czerń, 255 = biel; wagi kanałów 0,299, 0,587 i 0,114). Jasność klipu to mediana
jasności jego klatek wziętych co sekundę (co 15. klatka).

### Tabela 1. Sprawdziany

Progi zapisałem w opisie `c4_dane.py` po zapytaniach rozpoznawczych, które pokazały mi liczbę klipów w oświetleniu
i typie operacji, liczności podziału grupowego i gęstości `klatki_v1` oraz numery klipów walidacyjnych. Są więc słabsze
niż progi ustalone przed spojrzeniem na dane. Werdykty liczy kod (klucz `sprawdziany` w `wyniki_c4_dane.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| W1 | Każdy wiersz `klipy_metadane` ma dokładnie jeden plik MP4, a każdy plik MP4 ma dokładnie jeden wiersz | zestawienie plików `data/wideo/klipy/*.mp4` z `id_klipu` (tabela 12a) | choć jedna niezgodność albo powtórzony `id_klipu` | 200 wierszy i 200 plików, 0 niezgodności | nie obalił |
| W2 | Każdy klip to H.264, 640 × 360 px, 15 fps (data/README.md), a liczba klatek i długość zgadzają się z metadanymi | nagłówek pliku i odczyt wszystkich klatek każdego klipu; `klatek` / 15 wobec `czas_s` z tolerancją 0,05 s (tabela 12a) | choć jeden klip inny | 0 klipów innych | nie obalił |
| W3 | Klip i operacja WMS wskazują się nawzajem i mają ten sam typ, dok i liczby palet i kartonów | złączenie po `nr_operacji` i `id_klipu` (tabele 6a, 6b) | choć jedna niezgodność | 200 z 200 klipów zgodnych; 200 operacji WMS ma `id_klipu`, każda wskazuje swój klip | nie obalił |
| W4 | Klip jest krótszy niż jego operacja w WMS (data/README.md) | `czas_s` wobec `data_czas_koniec` − `data_czas_start` (tabela 6a) | choć jeden klip dłuższy | 0; klip trwa w medianie 3,7% czasu operacji, najwyżej 5,7% | nie obalił |
| W5 | Oświetlenie klipu odpowiada porze operacji (data/README.md) | godzina rozpoczęcia operacji w WMS, czas lokalny (tabele 5, 5b, 5c) | choć jeden klip `noc` rozpoczęty 10:00-15:59 albo `dzien` lub `pod_slonce` rozpoczęty 0:00-3:59 | 7 klipów `noc` rozpoczętych 14:19-15:41, wszystkie od listopada do lutego; 0 klipów dziennych w nocy | obalił |
| W6 | Linia licząca leży w kadrze 640 × 360, a `kierunek_do_hali` to (0, 1) w każdym klipie (data/README.md) | tabela 8 | choć jeden wyjątek | 0 wyjątków | nie obalił |
| W7 | Walidacja ma każde z czterech oświetleń i oba typy operacji | tabela 4 | brak któregokolwiek | są wszystkie; najmniej: `pod_slonce` WZ i `mokra_posadzka` PZ, po 1 klipie | nie obalił |
| W8 | Każda klatka to JPEG 1280 × 720 px w RGB (data/README.md), a wymiary w COCO zespołu zgadzają się z plikiem | nagłówek każdej z 740 klatek (tabela 12b) | choć jedna inna | 0 innych | nie obalił |
| W9 | Zbiory klatek są kompletne: opis na każdą klatkę, każde nagranie `klatki_anotacja` w jednej części podziału | tabela 12c | choć jedna niezgodność | 0 niezgodności | nie obalił |
| W10 | Żaden klip ani żadna klatka nie powtarza się bajt w bajt w zbiorze ani między zbiorami | skrót MD5 200 klipów i 740 klatek (tabela 12d) | choć jedna para | 0 plików z kopią. Prawie identycznych klatek (np. tej samej sceny po ponownej kompresji) nie szukałem: niesprawdzone | nie obalił |
| W11 | `liczby_obiektow` jest spójna: `obiektow` = `palety` + `kartony`, `gestosc` zgodna z `obiektow` | tabela 9 | choć jeden wyjątek | 0 wyjątków | nie obalił |
| W12 | Część treningowa `klatki_anotacja` ma każde z czterech oświetleń z klipów | tabela 10 | brak któregokolwiek | są wszystkie; najmniej `mokra_posadzka`: 40 klatek z 8 nagrań | nie obalił |
| W13 | Klipy to próba operacji WMS podobna do całości | dwustronny dokładny test dwumianowy udziału cechy w klipach wobec udziału we wszystkich operacjach WMS (tabela 7b) | p < 0,01 | PZ: 50,0% wobec 46,0%, p 0,257; spór z przewoźnikiem: 1,5% wobec 0,4%, p 0,045; wpisane ≠ dokument: 12,5% wobec 1,3%, p < 0,001 | nie obalił (PZ, spór); obalił (wpisane ≠ dokument) |
| K1 | Oświetlenie `noc` widać w pikselach: klatki nocne są ciemniejsze niż dzienne | jasność klatek części treningowej `klatki_anotacja` i klipów walidacyjnych; reguła: próg w połowie między medianami `noc` i `dzien` (tabela 11) | mediana `noc` nie niższa niż `dzien` albo reguła trafia w mniej niż 90% | klatki: 71,4 wobec 151,8, reguła trafia w 100,0%; klipy: 71,0 wobec 152,9, 100,0% | nie obalił |

**Co znaczy obalony W5.** Wszystkie 7 klipów, przez które W5 obalił, to klipy nocne z operacji rozpoczętych między
listopadem a lutym o 14:19-15:41 (tabela 5c). Od maja do sierpnia klipy nocne zaczynają się najwcześniej o 19:16, a od
września do stycznia także rano, najwcześniej o 06:16. Klipy dzienne w grudniu i styczniu zaczynają się tylko około
południa, o 11:40-12:22 (tabela 5b). Dwa z tych 7 klipów są w walidacji (KL-031 i KL-003). Ich jasność, 70,0 i 70,1,
mieści się w zakresie pozostałych klipów nocnych walidacji (70,0-72,3, tabela 11). Oznaczenie `noc` wygląda więc na
zgodne z porą roku i dnia, a zawiódł mój próg, który nie uwzględnił krótkiego zimowego dnia. To wyjaśnienie jest
niesprawdzone: progu zależnego od miesiąca nie ustaliłem przed spojrzeniem na dane, a jasności 5 klipów testowych nie
mierzę. Druga połowa progu („dzień” między 0:00 a 3:59) nie mogła zadziałać, bo operacje z klipami zaczynają się między
06:16 a 21:31 (tabela 5).

### Tabela 2. Zbiory w data/wideo

Do czego służy każdy zbiór, podaje `data/README.md`: klipy do liczenia palet i kartonów, które przejechały przez bramę,
`klatki_v1` do liczenia obiektów na klatce bez trenowania (zero-shot), `klatki_anotacja` z ramkami zespołu anotacji
według `instrukcja_anotacji_doki_v1.md` do douczania detektora, a `test_noc` z dokładnymi ramkami tylko do oceny.
Nagranie to przedrostek nazwy pliku: `KL-` dla klipów, `KA-` dla `klatki_anotacja`, `KN-` dla `test_noc`. Pliki
`klatki_v1` (`V1-001.jpg` …) nie mają numeru nagrania. Klatki mają dwa razy większą szerokość i wysokość niż klipy.

| Zbiór | Pliki | Format | Rozdzielczość (px) | fps | Nagrania | Klatek na nagranie | Oświetlenie | Prawda (liczenie ręczne, anotacje) | MB |
|---|---|---|---|---|---|---|---|---|---|
| klipy: walidacja | 40 MP4 | H.264 | 640 × 360 | 15 | 40 | 450-1 800 | dzien, mokra_posadzka, noc, pod_slonce | klipy_walidacja_gt: 40 wierszy | 24,8 |
| klipy: test | 160 MP4 | H.264 | 640 × 360 | 15 | 160 | 450-1 800 | dzien, mokra_posadzka, noc, pod_slonce | klipy_test_gt: zamknięte, nieotwierane | 98,2 |
| klatki_v1 | 80 JPEG | JPEG | 1280 × 720 | – | brak w danych | – | brak w danych | liczby_obiektow: palety i kartony na klatce | 12,6 |
| klatki_anotacja: trening | 420 JPEG | JPEG | 1280 × 720 | – | 84 | 5 | dzien, mokra_posadzka, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 66,2 |
| klatki_anotacja: walidacja | 90 JPEG | JPEG | 1280 × 720 | – | 18 | 5 | dzien, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 14,2 |
| klatki_anotacja: test | 90 JPEG | JPEG | 1280 × 720 | – | 18 | 5 | dzien, mokra_posadzka, noc, pod_slonce | labels_zespol: YOLO TXT i COCO | 13,4 |
| test_noc | 60 JPEG | JPEG | 1280 × 720 | – | 12 | 5 | noc według nazwy, niesprawdzone | labels, coco.json: zamknięte, nieotwierane | 13,5 |

Oświetlenia klipów pochodzą z `klipy_metadane.oswietlenie`, a klatek `klatki_anotacja` z pola `oswietlenie` w opisach
klatek w `zespol_coco.json`. `klatki_v1` nie mają oświetlenia w danych. Że `test_noc` to klatki nocne, mówią tylko
nazwa katalogu i `data/README.md`; nie sprawdzam tego, bo to zbiór testowy.

### Tabela 3a. Klipy: liczba, fps, klatki i długość

| Klipy | Liczba | Doki | fps | Klatki: min | Klatki: mediana | Klatki: max | Długość (s): min | Długość (s): 1. kwartyl | Długość (s): mediana | Długość (s): 3. kwartyl | Długość (s): max | Nagrania razem (min) | Klipy 30-120 s |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| walidacja | 40 | 16 | 15 | 450 | 902 | 1 800 | 30,0 | 40,9 | 60,1 | 87,4 | 120,0 | 43,5 | 40 (100,0%) |
| test | 160 | 20 | 15 | 450 | 931 | 1 800 | 30,0 | 42,3 | 62,0 | 80,0 | 120,0 | 171,2 | 160 (100,0%) |
| PZ | 100 | 8 | 15 | 450 | 950 | 1 800 | 30,0 | 42,1 | 63,3 | 80,5 | 120,0 | 106,5 | 100 (100,0%) |
| WZ | 100 | 12 | 15 | 450 | 908 | 1 800 | 30,0 | 40,8 | 60,5 | 86,4 | 120,0 | 108,2 | 100 (100,0%) |
| razem | 200 | 20 | 15 | 450 | 931 | 1 800 | 30,0 | 42,0 | 62,0 | 81,9 | 120,0 | 214,7 | 200 (100,0%) |

`data/README.md` pisze, że klip trwa „zwykle 30-120 s”. W danych trwa tak każdy klip: od 450 do 1 800 klatek.

### Tabela 3b. Klipy: długość w przedziałach

Przedziały zawierają lewy koniec, a ostatni (90-120 s) także prawy. Procent to udział w kolumnie.

| Długość klipu | walidacja | test | razem |
|---|---|---|---|
| poniżej 30 s | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) |
| 30-60 s | 20 (50,0%) | 73 (45,6%) | 93 (46,5%) |
| 60-90 s | 12 (30,0%) | 60 (37,5%) | 72 (36,0%) |
| 90-120 s | 8 (20,0%) | 27 (16,9%) | 35 (17,5%) |
| powyżej 120 s | 0 (0,0%) | 0 (0,0%) | 0 (0,0%) |

### Tabela 3c. Klipy: doki w typach operacji

Każdy dok obsługuje w klipach jeden typ operacji: przyjęcia doki 13-20, wydania doki 1-12. Walidacja nie ma klipu
z 4 doków (16 z 20, tabela 3a).

| Typ | Klipy | Doki | Numery doków | Doki z klipem walidacyjnym |
|---|---|---|---|---|
| PZ | 100 | 8 | 13, 14, 15, 16, 17, 18, 19, 20 | 7 |
| WZ | 100 | 12 | 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12 | 9 |

### Tabela 4. Klipy: oświetlenie i typ operacji (sprawdzian W7)

Procent w kolumnach „razem” to udział oświetlenia w części (walidacji, teście, wszystkich klipach). Walidacja ma
podobne proporcje oświetleń jak test, ale w warunkach trudnych tylko po 5 klipów, a w dwóch parach oświetlenie × typ po
jednym klipie.

| Oświetlenie | walidacja: PZ | walidacja: WZ | walidacja: razem | test: PZ | test: WZ | test: razem | razem |
|---|---|---|---|---|---|---|---|
| dzien | 10 | 7 | 17 (42,5%) | 33 | 40 | 73 (45,6%) | 90 (45,0%) |
| noc | 7 | 6 | 13 (32,5%) | 32 | 25 | 57 (35,6%) | 70 (35,0%) |
| pod_slonce | 4 | 1 | 5 (12,5%) | 9 | 10 | 19 (11,9%) | 24 (12,0%) |
| mokra_posadzka | 1 | 4 | 5 (12,5%) | 4 | 7 | 11 (6,9%) | 16 (8,0%) |
| razem | 22 | 18 | 40 | 78 | 82 | 160 | 200 |

### Tabela 5. Klipy: oświetlenie a godzina rozpoczęcia operacji w WMS (sprawdzian W5)

Godzina to czas lokalny z `wms_operacje.data_czas_start`. Przedziały godzin dobrałem pod próg W5.

| Oświetlenie | Klipy | Start 00:00-03:59 | Start 04:00-09:59 | Start 10:00-15:59 | Start 16:00-19:59 | Start 20:00-23:59 | Najwcześniejszy start | Najpóźniejszy start | Operacje od | Operacje do |
|---|---|---|---|---|---|---|---|---|---|---|
| dzien | 90 | 0 | 28 | 49 | 13 | 0 | 06:20 | 18:42 | 2025-10-02 | 2026-09-26 |
| noc | 70 | 0 | 11 | 7 | 31 | 21 | 06:16 | 21:31 | 2025-10-03 | 2026-09-25 |
| pod_slonce | 24 | 0 | 11 | 10 | 3 | 0 | 06:22 | 19:24 | 2025-10-10 | 2026-09-25 |
| mokra_posadzka | 16 | 0 | 5 | 8 | 3 | 0 | 07:08 | 18:41 | 2025-10-02 | 2026-07-31 |

### Tabela 5b. Klipy noc i dzień: pora rozpoczęcia operacji w miesiącach

Klipy obejmują operacje od 2025-10-02 do 2026-09-26, więc każdy miesiąc pochodzi z jednego roku.

| Miesiąc | noc: klipy | noc: start operacji | dzien: klipy | dzien: start operacji |
|---|---|---|---|---|
| styczeń | 7 | 06:35-20:45 | 2 | 11:58-12:22 |
| luty | 9 | 15:41-21:07 | 4 | 08:30-11:30 |
| marzec | 6 | 17:03-20:52 | 13 | 07:56-16:39 |
| kwiecień | 1 | 20:26-20:26 | 11 | 06:59-17:43 |
| maj | 3 | 19:53-21:31 | 7 | 07:37-17:06 |
| czerwiec | 3 | 20:14-21:30 | 13 | 06:20-18:42 |
| lipiec | 3 | 20:04-21:02 | 11 | 06:41-15:04 |
| sierpień | 2 | 19:16-20:40 | 12 | 07:15-18:34 |
| wrzesień | 3 | 07:20-20:35 | 4 | 10:15-14:33 |
| październik | 14 | 06:34-21:18 | 3 | 08:51-12:03 |
| listopad | 10 | 06:16-20:30 | 7 | 09:38-13:23 |
| grudzień | 9 | 07:17-18:38 | 3 | 11:40-12:15 |

### Tabela 5c. Klipy, przez które W5 obalił

| Klip | Część | Typ | Oświetlenie | Start operacji | Koniec operacji | Jasność klipu (mediana) |
|---|---|---|---|---|---|---|
| KL-031 | walidacja | PZ | noc | 2025-11-06 15:00 | 2025-11-06 15:26 | 70,0 |
| KL-003 | walidacja | WZ | noc | 2025-11-10 14:55 | 2025-11-10 15:18 | 70,1 |
| KL-136 | test | PZ | noc | 2025-11-12 14:57 | 2025-11-12 15:40 | nie mierzono (klip testowy) |
| KL-120 | test | PZ | noc | 2025-12-10 14:19 | 2025-12-10 14:58 | nie mierzono (klip testowy) |
| KL-111 | test | PZ | noc | 2025-12-23 14:54 | 2025-12-23 15:16 | nie mierzono (klip testowy) |
| KL-164 | test | WZ | noc | 2026-01-10 14:26 | 2026-01-10 14:58 | nie mierzono (klip testowy) |
| KL-185 | test | PZ | noc | 2026-02-13 15:41 | 2026-02-13 16:11 | nie mierzono (klip testowy) |

### Tabela 6a. Klipy a operacje WMS (sprawdziany W3, W4)

Operacja z klipem trwa w WMS od 11 do 59 minut, a klip tylko kilka procent tego czasu, bo VMS zapisuje fragmenty z ruchem
w bramie (data/README.md). Czy w tych fragmentach mieści się każdy przejazd przez bramę, ten raport nie sprawdza.

| Klipy | Liczba | Z operacją w WMS | Operacja wskazuje ten klip | Typ i dok zgodne | Liczby palet i kartonów zgodne | Klip dłuższy niż operacja | Operacja (min): min | Operacja (min): mediana | Operacja (min): max | Klip / operacja: mediana | Klip / operacja: max | Operacje od | Operacje do |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| walidacja | 40 | 40 | 40 | 40 | 40 | 0 | 13,0 | 26,0 | 55,0 | 3,7% | 5,7% | 2025-10-02 | 2026-09-25 |
| test | 160 | 160 | 160 | 160 | 160 | 0 | 11,0 | 28,0 | 59,0 | 3,6% | 5,6% | 2025-10-02 | 2026-09-26 |
| razem | 200 | 200 | 200 | 200 | 200 | 0 | 11,0 | 28,0 | 59,0 | 3,7% | 5,7% | 2025-10-02 | 2026-09-26 |

### Tabela 6b. Operacje WMS z klipem (sprawdzian W3)

| Operacje WMS z id_klipu | Klip spoza klipy_metadane | Klip wskazuje inną operację |
|---|---|---|
| 200 | 0 | 0 |

### Tabela 7a. Klipy: palety i kartony według dokumentu i wpisane przez magazyniera

Ani liczba z dokumentu, ani liczba wpisana przez magazyniera nie mówi, co naprawdę przejechało (CLAUDE.md). To dwie
linie bazowe, z którymi porównamy licznik na klipach walidacyjnych. Procent to udział w klipach danego typu. Różnica
„wpisane − dokument” jest podana tylko jako zakres.

| Typ | Klipy | Palety wg dokumentu: min / mediana / max | Palety wg dokumentu: suma | Kartony wg dokumentu: min / mediana / max | Kartony wg dokumentu: suma | Klipy bez palet | Klipy bez kartonów | Palety wpisane ≠ dokument | Wpisane − dokument (palety) | Kartony wpisane ≠ dokument | Wpisane − dokument (kartony) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PZ | 100 | 2 / 14,0 / 30 | 1 457 | 0 / 15,0 / 36 | 1 577 | 0 | 7 | 8 (8,0%) | od −3 do 3 | 4 (4,0%) | od −3 do 2 |
| WZ | 100 | 2 / 12,0 / 30 | 1 381 | 0 / 14,0 / 35 | 1 473 | 0 | 6 | 8 (8,0%) | od −3 do 3 | 5 (5,0%) | od −2 do 2 |
| razem | 200 | 2 / 13,0 / 30 | 2 838 | 0 / 14,0 / 36 | 3 050 | 0 | 13 | 16 (8,0%) | od −3 do 3 | 9 (4,5%) | od −3 do 2 |

### Tabela 7b. Klipy a wszystkie operacje WMS (sprawdzian W13)

Operacje WMS to wszystkie 92 100 operacji z `wms_operacje` (od 2025-10-01), razem z tymi, które mają klip. „Wpisał inne
liczby” znaczy, że palety albo kartony wpisane różnią się od dokumentu. Spór to operacja z co najmniej jednym wierszem
w `wms_spory` (stan na eksport, więc spory zgłoszone po 2026-09-30 nie są widoczne). Klipy mają rozbieżność wpisane
≠ dokument znacznie częściej niż typowa operacja, więc wybrano je inaczej niż losowo (jak, dane nie mówią; pytanie na
końcu raportu). Spór ma w klipach tylko 3 operacje, więc ten test wykryłby tylko bardzo dużą różnicę.

| Cecha operacji | Klipy z cechą | Operacje WMS z cechą | p (test dwumianowy) | Werdykt |
|---|---|---|---|---|
| przyjęcie (PZ) | 100 (50,0%) | 42 324 (46,0%) | 0,257 | nie obalił |
| spór z przewoźnikiem w wms_spory | 3 (1,5%) | 360 (0,4%) | 0,045 | nie obalił |
| magazynier wpisał inne liczby niż dokument | 25 (12,5%) | 1 199 (1,3%) | < 0,001 | obalił |

### Tabela 8. Linia licząca (sprawdzian W6)

Linia licząca jest prawie pozioma i we wszystkich klipach biegnie od x = 192 do x = 448 px (długość zawsze 256 px), ale
jej wysokość zmienia się z klipu na klip (154,3-170,0 px, pochylenie najwyżej 5,7 px). Na 200 klipów jest 196 różnych linii, więc linii nie da
się przypisać raz na dok: licznik bierze ją z wiersza klipu. Współrzędne są w pikselach klipu 640 × 360.

| Klipy | Doki | Różne linie | x (px): od-do | y (px): od-do | Długość linii (px): od-do | Największe pochylenie (px) | Linie poza kadrem | Kierunek do hali | Inny kierunek |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 20 | 196 | 192,0-448,0 | 154,3-170,0 | 256,0-256,0 | 5,7 | 0 | 0,1 | 0 |

### Tabela 9. klatki_v1: obiekty na klatce według liczby_obiektow (sprawdzian W11)

`klatki_v1` mają trzy poziomy gęstości (kolumna `gestosc`). Na klatkach gęstych przeważają kartony. Jak liczono
obiekty (cały kadr czy tylko część), dane nie mówią.

| Gęstość (obiekty na klatce) | Klatki | Obiekty: min / mediana / max | Palety razem | Kartony razem | Klatki z paletami | Klatki z kartonami | obiektow ≠ palety + kartony | Gęstość niezgodna z obiektow |
|---|---|---|---|---|---|---|---|---|
| ≤ 5 | 30 | 1 / 3,0 / 5 | 42 | 37 | 20 | 18 | 0 | 0 |
| 6-15 | 30 | 6 / 8,0 / 13 | 118 | 124 | 26 | 26 | 0 | 0 |
| > 15 | 20 | 16 / 18,0 / 20 | 92 | 263 | 18 | 20 | 0 | 0 |
| razem | 80 | 1 / 7,0 / 20 | 252 | 424 | 64 | 64 | 0 | 0 |

### Tabela 10. klatki_anotacja: podział grupowy i oświetlenie (sprawdzian W12)

Procent to udział w klatkach części. Każde nagranie ma 5 klatek i leży w jednej części podziału (tabela 12c). Walidacja
nie ma ani jednej klatki z mokrą posadzką, a test ma jedno nagranie pod słońce. Klatki oznaczało dwóch anotatorów (A, B)
w każdej części.

| Część | Nagrania | Klatki | dzien | noc | pod_slonce | mokra_posadzka | Anotatorzy |
|---|---|---|---|---|---|---|---|
| trening | 84 | 420 | 215 (51,2%); nagrań 43 | 110 (26,2%); nagrań 22 | 55 (13,1%); nagrań 11 | 40 (9,5%); nagrań 8 | A, B |
| walidacja | 18 | 90 | 55 (61,1%); nagrań 11 | 25 (27,8%); nagrań 5 | 10 (11,1%); nagrań 2 | 0 (0,0%); nagrań 0 | A, B |
| test | 18 | 90 | 60 (66,7%); nagrań 12 | 15 (16,7%); nagrań 3 | 5 (5,6%); nagrań 1 | 10 (11,1%); nagrań 2 | A, B |
| razem | 120 | 600 | 330 (55,0%); nagrań 66 | 150 (25,0%); nagrań 30 | 70 (11,7%); nagrań 14 | 50 (8,3%); nagrań 10 | A, B |

### Tabela 11. Jasność klatek w oświetleniach (sprawdzian K1)

Dwa źródła: klatki części treningowej `klatki_anotacja` i klipy walidacyjne. Mediana jasności nocy (71,0-71,4) to mniej
niż połowa mediany dnia (151,8-152,9), a zakresy nocy i dnia się nie stykają. Pod słońce jest jasno jak w dzień (w klipach jaśniej), a klatki
z mokrą posadzką są trochę ciemniejsze od dziennych. Reguła „ciemniej niż próg = noc” rozpoznaje więc noc bez modelu,
ale „pod słońce” i „mokrej posadzki” sama jasność nie oddziela od dnia.

| Źródło | Oświetlenie | Klatki albo klipy | Jasność: min | Jasność: mediana | Jasność: max | Próg noc/dzień | Reguła trafnie (noc i dzień) |
|---|---|---|---|---|---|---|---|
| klatki_anotacja: trening | dzien | 215 | 132,4 | 151,8 | 172,1 | 111,6 | 100,0% |
| klatki_anotacja: trening | noc | 110 | 60,2 | 71,4 | 82,2 | 111,6 | 100,0% |
| klatki_anotacja: trening | pod_slonce | 55 | 134,1 | 152,2 | 173,8 | – | – |
| klatki_anotacja: trening | mokra_posadzka | 40 | 127,4 | 141,7 | 153,8 | – | – |
| klipy: walidacja | dzien | 17 | 147,5 | 152,9 | 155,6 | 111,9 | 100,0% |
| klipy: walidacja | noc | 13 | 70,0 | 71,0 | 72,3 | 111,9 | 100,0% |
| klipy: walidacja | pod_slonce | 5 | 159,3 | 165,4 | 165,5 | – | – |
| klipy: walidacja | mokra_posadzka | 5 | 139,1 | 140,4 | 141,0 | – | – |

### Tabela 12a. Pliki klipów a klipy_metadane (sprawdziany W1, W2)

| Wiersze klipy_metadane | Powtórzone id_klipu | Pliki MP4 | Wiersze bez pliku | Pliki bez wiersza | Kodek inny niż H.264 | Inne niż 640 × 360 | fps inne niż 15 | Klatki: nagłówek, odczyt i klatek różne | klatek / 15 różne od czas_s o ponad 0,05 s |
|---|---|---|---|---|---|---|---|---|---|
| 200 | 0 | 200 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

### Tabela 12b. Pliki klatek (sprawdzian W8)

| Zbiór | Klatki | Inne niż JPEG 1280 × 720 RGB | Wymiary w COCO inne niż w pliku |
|---|---|---|---|
| klatki_v1 | 80 | 0 | – |
| klatki_anotacja | 600 | 0 | 0 |
| test_noc | 60 | 0 | – |

### Tabela 12c. Klatki a ich opisy (sprawdzian W9)

W wierszu `podzial_grupowy` kolumna „Klatki (nagrania)” liczy nagrania, a nie klatki. Dla `test_noc` porównuję same
nazwy plików anotacji, bez ich otwierania.

| Zbiór | Opis | Klatki (nagrania) | Opisy | Bez opisu | Opis bez klatki | Powtórzone opisy | Nagranie w COCO inne niż w nazwie |
|---|---|---|---|---|---|---|---|
| klatki_v1 | liczby_obiektow | 80 | 80 | 0 | 0 | 0 | 0 |
| klatki_anotacja | YOLO TXT | 600 | 600 | 0 | 0 | 0 | 0 |
| klatki_anotacja | COCO zespołu (images) | 600 | 600 | 0 | 0 | 0 | 0 |
| klatki_anotacja | podzial_grupowy (nagrania) | 120 | 120 | 0 | 0 | 0 | 0 |
| test_noc | labels (same nazwy plików) | 60 | 60 | 0 | 0 | 0 | 0 |

### Tabela 12d. Kopie plików bajt w bajt (sprawdzian W10)

| Zbiór | Pliki | Z kopią w zbiorze | Z kopią w innym zbiorze |
|---|---|---|---|
| klipy: walidacja | 40 | 0 | 0 |
| klipy: test | 160 | 0 | 0 |
| klatki_v1 | 80 | 0 | 0 |
| klatki_anotacja | 600 | 0 | 0 |
| test_noc | 60 | 0 | 0 |

### Rysunek 1. Przykładowe klatki

![Sześć klatek: cztery z klipów walidacyjnych (dzień, noc, pod słońce, mokra posadzka) z linią liczącą, jedna z klatki_v1 i jedna z klatki_anotacja](img/c4_przyklady.jpg)

Plik: `docs/img/c4_przyklady.jpg`. Cztery pierwsze panele to środkowa klatka losowego klipu walidacyjnego w każdym
oświetleniu (ziarno 2026), z typem operacji na przemian PZ i WZ, i z linią liczącą z `klipy_metadane` (czerwona).
Klatki klipów są w 640 × 360 px. Dwa ostatnie panele to losowa klatka `klatki_v1` z gęstością powyżej 15 obiektów
i losowa klatka części treningowej `klatki_anotacja` (1280 × 720 px). Klatek testowych na rysunku nie ma. Identyfikatory
klipów, numery klatek i nazwy plików są nad panelami i w `wyniki_c4_dane.json` (klucz `przyklady`).

To, co widać na rysunku, to obserwacja z 6 klatek, a nie liczba. U góry kadru jest wnętrze naczepy, pośrodku próg bramy
z linią liczącą, po bokach słupki odbojowe i sąsiednie bramy, w dole posadzka hali. Po lewej stronie bramy wisi
tablica z numerem, który w czterech klipach z rysunku jest równy `id_doku` (KL-035: 13, KL-003: 1, KL-015: 15,
KL-025: 3). W nocy hala jest oświetlona, ale cały obraz jest ciemniejszy, a wnętrze naczepy prawie czarne. Pod słońce
naczepa i próg są prześwietlone. Przy mokrej posadzce pod wózkami widać rozmyte odbicia. W klipie z mokrą posadzką
(KL-025) dwa wózki stoją obok siebie na linii liczącej. W środkowej klatce klipu dziennego (KL-035) brama jest pusta.
Na klatce `klatki_v1` (V1-068) kartony leżą w naczepie, na progu i w hali.

## SQL i kod

Wszystkie liczby, werdykty i rysunek odtwarza jedno polecenie z katalogu głównego repozytorium. Baza `glazurex.duckdb`
musi istnieć (budowa: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dane
```

Skrypt `api/api/ai/detektor_dok/evals/c4_dane.py` czyta bazę tylko do odczytu, a pliki przez nowy adapter
`api/api/adapters/pliki/wideo.py`. Adapter otwiera tylko pliki z `data/wideo/` i odmawia otwarcia `klipy_test_gt.parquet`,
`test_noc/labels/` i `test_noc/coco.json` (wolno tylko wypisać ich nazwy). Skrypt zapisuje `wyniki_c4_dane.json`,
`tabele_c4_dane.md` i `docs/img/c4_przyklady.jpg`; dwa kolejne uruchomienia dały ten sam plik rysunku (ten sam skrót
MD5). Przebieg trwał na tym komputerze 18 s. Testy adaptera i funkcji sprawdzianów: `poetry run pytest api/tests/test_c4_dane.py`.

Nazwa zapytania zaczyna się od numeru tabeli. Tabeli 1 nie liczy żadne zapytanie: zbiera wyniki pozostałych tabel,
a werdykty liczy funkcja `werdykty`. Część liczb pochodzi z kodu, a nie z SQL:

- **Tabela 2**: `tabela_zbiorow` łączy przegląd plików klipów (`przeglad_klipow`: nagłówek MP4 przez OpenCV, rozmiar
  pliku) i klatek (`przeglad_klatek`: nagłówek JPEG przez Pillow, rozmiar) z zapytaniem `2_klipy`, opisami klatek
  z `zespol_coco.json` i zapytaniem `10_podzial_grupowy`. Liczba wierszy `klipy_walidacja_gt` pochodzi z
  `SELECT count(*) FROM klipy_walidacja_gt`.
- **Tabele 3-9**: zapytania niżej; pandas tylko przestawia wyniki w tabelę i liczy udziały (`tabela_*`).
- **Tabela 5c**: zapytanie `5d_w5_wyjatki`, jasność klipów walidacyjnych z `jasnosc_klipow` (jak w tabeli 11).
- **Tabela 7b (W13)**: `sprawdzian_w13` na wynikach `7b_klipy_a_operacje`: `scipy.stats.binomtest(klipy z cechą,
  klipy, udział cechy we wszystkich operacjach)`, test dwustronny.
- **Tabela 10 (W12)**: `klatki_anotacja_z_opisem` łączy pliki z `images` w `zespol_coco.json` (oświetlenie, anotator)
  i z `10_podzial_grupowy` (część podziału) po nazwie pliku i przedrostku nagrania; `tabela_klatek_anotacji` liczy
  klatki i nagrania.
- **Tabela 11 (K1)**: `jasnosc_klatek` (każda klatka części treningowej `klatki_anotacja`) i `jasnosc_klipow` (każdy
  klip walidacyjny, klatki 0, 15, 30, …, mediana); jasność liczy `wideo.jasnosc`. `sprawdzian_k1` ustawia próg
  w połowie między medianami `noc` i `dzien` i liczy, jaki odsetek klatek (klipów) nocnych i dziennych reguła przypisuje
  właściwie.
- **Tabela 12a (W1, W2)**: `przeglad_klipow` zestawia pliki `data/wideo/klipy/*.mp4` z zapytaniem `2_klipy`, czyta
  nagłówek każdego pliku (kodek, wymiary, fps, liczba klatek) i odczytuje po kolei wszystkie klatki
  (`wideo.policz_klatki`); `sprawdz_klipy` porównuje to z metadanymi.
- **Tabele 12b-12d (W8-W10)**: `przeglad_klatek` (nagłówek i MD5 każdej klatki), `zestawienie_klatek` (nazwy klatek
  wobec `liczby_obiektow`, plików YOLO TXT, `images` w COCO, `podzial_grupowy` i nazw plików w `test_noc/labels/`),
  `duplikaty` (MD5 klipów i klatek).
- **Rysunek 1**: `wybierz_przyklady` i `rysuj_siatke`.

Zapytania (kopia `ZAPYTANIA` z `c4_dane.py`; baza `glazurex.duckdb`):

### Zapytanie 2_klipy

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT id_klipu, sciezka, podzial, typ, oswietlenie, id_doku, czas_s, fps, klatek,
       linia_x1, linia_y1, linia_x2, linia_y2
FROM klipy
ORDER BY id_klipu
```

### Zapytanie 3a_klipy_parametry

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT coalesce(podzial, typ, 'razem') AS grupa,
       count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       string_agg(DISTINCT fps::VARCHAR, ', ') AS fps,
       min(klatek) AS klatek_min,
       median(klatek) AS klatek_mediana,
       max(klatek) AS klatek_max,
       min(czas_s) AS czas_min,
       quantile_cont(czas_s, 0.25) AS czas_p25,
       median(czas_s) AS czas_mediana,
       quantile_cont(czas_s, 0.75) AS czas_p75,
       max(czas_s) AS czas_max,
       sum(czas_s) / 60 AS minut_nagran,
       count(*) FILTER (WHERE czas_s BETWEEN 30 AND 120) AS klipy_30_120
FROM klipy
GROUP BY GROUPING SETS ((podzial), (typ), ())
```

### Zapytanie 3b_klipy_dlugosc

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT podzial,
       CASE WHEN czas_s < 30 THEN 'poniżej 30 s'
            WHEN czas_s < 60 THEN '30-60 s'
            WHEN czas_s < 90 THEN '60-90 s'
            WHEN czas_s <= 120 THEN '90-120 s'
            ELSE 'powyżej 120 s' END AS wartosc,
       count(*) AS klipy
FROM klipy
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 3c_doki_typ

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT typ,
       count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       array_to_string(list_sort(list_distinct(list(id_doku))), ', ') AS numery_dokow,
       count(DISTINCT id_doku) FILTER (WHERE podzial = 'walidacja') AS doki_w_walidacji
FROM klipy
GROUP BY 1
ORDER BY 1
```

### Zapytanie 4_oswietlenie_typ

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT podzial, oswietlenie, typ, count(*) AS klipy
FROM klipy
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 5a_oswietlenie_godzina

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT k.oswietlenie,
       CASE WHEN hour(o.data_czas_start) < 4 THEN '00:00-03:59'
            WHEN hour(o.data_czas_start) < 10 THEN '04:00-09:59'
            WHEN hour(o.data_czas_start) < 16 THEN '10:00-15:59'
            WHEN hour(o.data_czas_start) < 20 THEN '16:00-19:59'
            ELSE '20:00-23:59' END AS wartosc,
       count(*) AS klipy
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 5b_oswietlenie_zakres

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT k.oswietlenie,
       count(*) AS klipy,
       left(min(o.data_czas_start::TIME)::VARCHAR, 5) AS najwczesniej,
       left(max(o.data_czas_start::TIME)::VARCHAR, 5) AS najpozniej,
       min(o.data_czas_start)::DATE::VARCHAR AS od,
       max(o.data_czas_start)::DATE::VARCHAR AS "do"
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
GROUP BY 1
ORDER BY 1
```

### Zapytanie 5c_oswietlenie_miesiac

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT month(o.data_czas_start) AS miesiac,
       k.oswietlenie,
       count(*) AS klipy,
       left(min(o.data_czas_start::TIME)::VARCHAR, 5) AS najwczesniej,
       left(max(o.data_czas_start::TIME)::VARCHAR, 5) AS najpozniej
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
WHERE k.oswietlenie IN ('dzien', 'noc')
GROUP BY ALL
ORDER BY ALL
```

### Zapytanie 5d_w5_wyjatki

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT k.id_klipu, k.podzial, k.typ, k.oswietlenie,
       strftime(o.data_czas_start, '%Y-%m-%d %H:%M') AS start_operacji,
       strftime(o.data_czas_koniec, '%Y-%m-%d %H:%M') AS koniec_operacji
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
WHERE (k.oswietlenie = 'noc' AND hour(o.data_czas_start) BETWEEN 10 AND 15)
   OR (k.oswietlenie IN ('dzien', 'pod_slonce') AND hour(o.data_czas_start) BETWEEN 0 AND 3)
ORDER BY o.data_czas_start
```

### Zapytanie 6a_klipy_wms

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
),
pary AS (
    SELECT k.*,
           o.nr_operacji AS nr_wms,
           o.id_klipu AS klip_wms,
           o.typ AS typ_wms,
           o.id_doku AS dok_wms,
           o.palety_wg_dokumentu AS palety_dok_wms,
           o.kartony_wg_dokumentu AS kartony_dok_wms,
           o.palety_wpisane AS palety_wpis_wms,
           o.kartony_wpisane AS kartony_wpis_wms,
           o.data_czas_start,
           epoch(o.data_czas_koniec - o.data_czas_start) AS operacja_s
    FROM klipy k
    LEFT JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
)
SELECT coalesce(podzial, 'razem') AS grupa,
       count(*) AS klipy,
       count(nr_wms) AS z_operacja_wms,
       count(*) FILTER (WHERE klip_wms = id_klipu) AS operacja_wskazuje_klip,
       count(*) FILTER (WHERE typ_wms = typ AND dok_wms = id_doku) AS typ_i_dok_zgodne,
       count(*) FILTER (WHERE palety_dok_wms = palety_wg_dokumentu AND kartony_dok_wms = kartony_wg_dokumentu
                        AND palety_wpis_wms = palety_wpisane AND kartony_wpis_wms = kartony_wpisane) AS liczby_zgodne,
       count(*) FILTER (WHERE czas_s > operacja_s) AS klipy_dluzsze_niz_operacja,
       min(operacja_s) / 60 AS operacja_min_min,
       median(operacja_s) / 60 AS operacja_mediana_min,
       max(operacja_s) / 60 AS operacja_max_min,
       median(czas_s / operacja_s) AS klip_do_operacji_mediana,
       max(czas_s / operacja_s) AS klip_do_operacji_max,
       min(data_czas_start)::DATE::VARCHAR AS od,
       max(data_czas_start)::DATE::VARCHAR AS "do"
FROM pary
GROUP BY GROUPING SETS ((podzial), ())
```

### Zapytanie 6b_wms_klipy

```sql
SELECT count(*) AS operacje_wms_z_klipem,
       count(*) FILTER (WHERE m.id_klipu IS NULL) AS klip_spoza_metadanych,
       count(*) FILTER (WHERE m.nr_operacji <> o.nr_operacji) AS klip_wskazuje_inna_operacje
FROM wms_operacje o
LEFT JOIN klipy_metadane m ON m.id_klipu = o.id_klipu
WHERE o.id_klipu IS NOT NULL
```

### Zapytanie 7a_liczby_w_klipach

```sql
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)
SELECT coalesce(typ, 'razem') AS typ,
       count(*) AS klipy,
       min(palety_wg_dokumentu) AS palety_min,
       median(palety_wg_dokumentu) AS palety_mediana,
       max(palety_wg_dokumentu) AS palety_max,
       sum(palety_wg_dokumentu) AS palety_suma,
       min(kartony_wg_dokumentu) AS kartony_min,
       median(kartony_wg_dokumentu) AS kartony_mediana,
       max(kartony_wg_dokumentu) AS kartony_max,
       sum(kartony_wg_dokumentu) AS kartony_suma,
       count(*) FILTER (WHERE palety_wg_dokumentu = 0) AS klipy_bez_palet,
       count(*) FILTER (WHERE kartony_wg_dokumentu = 0) AS klipy_bez_kartonow,
       count(*) FILTER (WHERE palety_wpisane <> palety_wg_dokumentu) AS palety_wpisane_inne,
       count(*) FILTER (WHERE kartony_wpisane <> kartony_wg_dokumentu) AS kartony_wpisane_inne,
       min(palety_wpisane - palety_wg_dokumentu) AS roznica_palet_min,
       max(palety_wpisane - palety_wg_dokumentu) AS roznica_palet_max,
       min(kartony_wpisane - kartony_wg_dokumentu) AS roznica_kartonow_min,
       max(kartony_wpisane - kartony_wg_dokumentu) AS roznica_kartonow_max
FROM klipy
GROUP BY GROUPING SETS ((typ), ())
```

### Zapytanie 7b_klipy_a_operacje

```sql
WITH spory AS (SELECT DISTINCT nr_operacji FROM wms_spory),
operacje AS (
    SELECT m.id_klipu IS NOT NULL AS z_klipem,
           o.typ = 'PZ' AS przyjecie_pz,
           o.palety_wpisane <> o.palety_wg_dokumentu
               OR o.kartony_wpisane <> o.kartony_wg_dokumentu AS wpisane_inne_niz_dokument,
           s.nr_operacji IS NOT NULL AS spor_z_przewoznikiem
    FROM wms_operacje o
    LEFT JOIN klipy_metadane m ON m.nr_operacji = o.nr_operacji
    LEFT JOIN spory s ON s.nr_operacji = o.nr_operacji
)
SELECT cecha,
       count(*) FILTER (WHERE z_klipem) AS klipy,
       count(*) FILTER (WHERE z_klipem AND wartosc) AS klipy_z_cecha,
       count(*) AS operacje,
       count(*) FILTER (WHERE wartosc) AS operacje_z_cecha
FROM (UNPIVOT operacje ON przyjecie_pz, wpisane_inne_niz_dokument, spor_z_przewoznikiem
      INTO NAME cecha VALUE wartosc)
GROUP BY cecha
ORDER BY cecha
```

### Zapytanie 8_linia

```sql
SELECT count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       count(DISTINCT (linia_x1, linia_y1, linia_x2, linia_y2)) AS rozne_linie,
       min(least(linia_x1, linia_x2)) AS x_min,
       max(greatest(linia_x1, linia_x2)) AS x_max,
       min(least(linia_y1, linia_y2)) AS y_min,
       max(greatest(linia_y1, linia_y2)) AS y_max,
       max(abs(linia_y2 - linia_y1)) AS pochylenie_max_px,
       min(abs(linia_x2 - linia_x1)) AS dlugosc_min_px,
       max(abs(linia_x2 - linia_x1)) AS dlugosc_max_px,
       count(*) FILTER (WHERE least(linia_x1, linia_x2) < 0 OR greatest(linia_x1, linia_x2) > 640
                        OR least(linia_y1, linia_y2) < 0 OR greatest(linia_y1, linia_y2) > 360) AS poza_kadrem,
       string_agg(DISTINCT kierunek_do_hali, ' | ') AS kierunki,
       count(*) FILTER (WHERE kierunek_do_hali <> '0,1') AS inny_kierunek
FROM klipy_metadane
```

### Zapytanie 9a_klatki_v1

```sql
SELECT coalesce(gestosc, 'razem') AS gestosc,
       count(*) AS klatki,
       min(obiektow) AS obiektow_min,
       median(obiektow) AS obiektow_mediana,
       max(obiektow) AS obiektow_max,
       sum(palety) AS palety,
       sum(kartony) AS kartony,
       count(*) FILTER (WHERE palety > 0) AS z_paletami,
       count(*) FILTER (WHERE kartony > 0) AS z_kartonami,
       count(*) FILTER (WHERE obiektow <> palety + kartony) AS suma_niezgodna,
       count(*) FILTER (WHERE gestosc <> CASE WHEN obiektow <= 5 THEN '<=5'
                                              WHEN obiektow <= 15 THEN '6-15'
                                              ELSE '>15' END) AS gestosc_niezgodna
FROM liczby_obiektow
GROUP BY GROUPING SETS ((gestosc), ())
```

### Zapytanie 9b_pliki_v1

```sql
SELECT plik, gestosc FROM liczby_obiektow ORDER BY plik
```

### Zapytanie 10_podzial_grupowy

```sql
SELECT id_klipu, podzial FROM podzial_grupowy ORDER BY id_klipu
```

## Decyzje podjęte bez właściciela danych

- **`klipy_test_gt` nieotwierane.** Skrypt nie czyta tej tabeli wcale, nawet do policzenia wierszy. Klip testowy to klip
  bez wiersza w `klipy_walidacja_gt` (200 − 40 = 160, zgodnie z `data/README.md`). Przy rozpoznaniu danych, przed
  napisaniem skryptu, raz policzyłem wiersze `zamkniete.klipy_test_gt` (`count(*)`, bez oglądania wartości; CLAUDE.md
  na to pozwala). W raporcie ta liczba nie występuje.
- **Część `test` podziału grupowego `klatki_anotacja` traktuję jak zbiór testowy**, choć CLAUDE.md wymienia z klatek
  tylko `test_noc`. Liczę w niej klatki, nagrania i oświetlenie z metadanych, ale nie liczę jasności i nie biorę z niej
  przykładów.
- **Anotacji klatek i ramek nie opisuję.** Zadanie dotyczyło plików, rozdzielczości, fps, długości, oświetlenia i typu
  operacji. Ramki zespołu (`labels_zespol/`) i ich zgodność z instrukcją v1 zostawiam na osobny raport; `test_noc` ma
  tylko porównane nazwy plików.
- **Jasność tylko na danych do strojenia**: na części treningowej `klatki_anotacja` i na klipach walidacyjnych.
  Klipy testowe skrypt odczytuje w całości (W2: czy każdą klatkę da się zdekodować), ale nie liczy na nich jasności.
- **Rysunek tylko z walidacji i treningu, typ operacji na przemian.** Pierwsze losowanie dało cztery klipy WZ, więc
  w każdym oświetleniu losuję klip z jednego typu (dzień i pod słońce: PZ, noc i mokra posadzka: WZ), żeby rysunek
  pokazał oba typy. Klatka klipu to zawsze środkowa klatka, bez szukania ruchu.
- **Próg W5 zostawiam taki, jak go zapisałem**, choć po wyniku widać, że nie uwzględnił zimy. Werdykt „obalił” zostaje
  w tabeli 1, a wyjaśnienie podpisuję jako niesprawdzone.
- **Nowy adapter `api/api/adapters/pliki/wideo.py`** zamiast czytania plików wprost ze skryptu (CLAUDE.md: kontekst
  i model sięgają do plików przez `adapters/`). Adapter odmawia otwarcia prawdy do oceny końcowej, więc przypadkowe
  `wczytaj_rgb` albo `opis_jpeg` na anotacjach `test_noc` skończy się błędem. Ocena końcowa będzie potrzebować
  osobnej, jawnej funkcji.
- **OpenCV do klipów, bez `ffprobe`.** OpenCV jest już zależnością projektu (`opencv-python-headless`); `ffprobe`
  jest tylko w systemie. Kodek `h264` pochodzi z pola FOURCC kontenera.

## Pytania

- Do kierownika centrum dystrybucyjnego albo IT: jak wybrano 200 klipów? Magazynier wpisał w nich inne liczby niż
  dokument w 12,5% operacji, a we wszystkich operacjach WMS w 1,3% (tabela 7b). Czy klipy dobierano celowo spośród
  operacji z rozbieżnością albo sporem? Od tego zależy, jak przenieść wynik licznika na wszystkie operacje.
- Do IT: czy klipy walidacyjne (KL-001 do KL-040) wylosowano, czy to pierwsze 40 numerów? Nie mają klipów z 4 z 20
  doków (tabela 3c).
- Do IT: z jakich nagrań pochodzą `klatki_v1` (V1-), `klatki_anotacja` (KA-) i `test_noc` (KN-)? Czy to te same
  operacje co klipy KL? Jeśli któreś klatki pochodzą z klipów testowych, douczenie detektora na nich przeniesie wiedzę
  o teście. Kopii bajt w bajt nie ma (W10), ale tej samej sceny w innej rozdzielczości nie szukałem.
- Do IT: dlaczego klatki mają 1280 × 720 px, a klipy 640 × 360 px? Czy VMS może zapisywać klipy w 1280 × 720? Detektor
  douczony na klatkach zobaczy na klipach czterokrotnie mniej pikseli na obiekt.
- Do IT albo właściciela VMS: skąd bierze się `oswietlenie` w `klipy_metadane`: z zegara i kalendarza, z czujnika czy
  z oceny obrazu? Klipy nocne zaczynają się zimą już o 14:19, a we wrześniu o 07:20 (tabele 5b i 5c).
- Do autora `liczby_obiektow`: co liczono na klatkach `klatki_v1`: wszystkie palety i kartony w kadrze (także w naczepie
  i w hali), czy tylko te przy bramie? Na klatce V1-068 kartony leżą w naczepie, na progu i w hali.
