# C4: Szkic ramek Grounding DINO dla zespołu anotacji (prelabel)

Data raportu: 2026-12-10 · Wersja: szkic ramek dla zespołu anotacji, nie wersja licznika palet (bez wiersza
w `evals/porownanie.md`); detektor `IDEA-Research/grounding-dino-base`, rewizja `12bdfa31` · Stan danych: eksport
z 2026-09-30

## Wnioski

Grounding DINO bez trenowania, z tekstami „pallet”, „cardboard box”, „forklift” i „person”, policzył 400 klatek
`klatki_anotacja` (80 pierwszych nagrań części trening i walidacja) w medianie 1,36 s na klatkę na karcie graficznej
Apple M4 i 2,56 s na CPU, z tymi samymi ramkami na obu urządzeniach i powtarzalnym czasem (P3 i P4 nie obaliły). Jako
szkic dla zespołu przydaje się tylko przy osobach: znajduje 90,8% osób zespołu (P1 nie obalił), ale 0,1% palet, 5,3%
kartonów i 7,4% wózków (P1 obalił), a w liczbie ramek na klatce przegrywa ze stałą dla palet, wózków i osób (P2
obalił). Główna różnica to dwie definicje kartonu: zespół rysuje osobną ramkę na każdy karton stojący na palecie
(42,6% kartonów zespołu leży w ramce palety), a detektor obejmuje całą paletę z towarem jedną ramką „cardboard box”
(333 z 550 jego kartonów pokrywa się z paletą zespołu). Do tego detektor oznacza operatora wózka jako osobę (62,0% jego
osób leży w ramkach wózków zespołu), czego zespół nie robi, i prawie nie rysuje wózków. Dla Glazurexu znaczy to, że
w tej postaci szkic nie skróci zespołowi pracy przy paletach, kartonach i wózkach, a przed dalszą anotacją instrukcja
musi rozstrzygnąć, czy karton na palecie dostaje własną ramkę: od tego zależy ocena każdego detektora i to, co licznik
ma liczyć.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/prelabel/` (`szkic.py` liczy detektor, `ocena.py` porównuje;
sekcja „SQL i kod”). Wyniki oceny leżą w `api/api/ai/detektor_dok/prelabel/ocena.json` i `tabele.md`, a ramki
i czasy w `data_work/prelabel/` (`labels/`, `ramki.csv`, `czasy.csv`, `konfiguracja.json`).

Co z czym porównuję: ramki detektora z wynikiem ≥ 0,35 (te, które trafiły do plików YOLO) z ramkami zespołu anotacji
(`data/wideo/klatki_anotacja/labels_zespol/`) na tych samych 400 klatkach. Ramki zespołu to nie jest pewna prawda:
zespół rysował według instrukcji v1, którą IT napisało na przykładach z innych projektów. „Różnica” znaczy więc
„różnica wobec zespołu”. Przy 10 klatkach z największą różnicą piszę, kto wygląda na mylącego się. Klasy YOLO są
takie jak u zespołu: 0 paleta, 1 karton, 2 wózek widłowy, 3 osoba. Ramkę detektora i ramkę zespołu uznaję za tę samą,
gdy mają tę samą klasę i IoU ≥ 0,5 (pole części wspólnej to co najmniej połowa pola, które zajmują obie ramki razem).

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi zapisałem w opisie `ocena.py` przed uruchomieniem detektora na 400 klatkach. Werdykty
liczy kod (klucz `sprawdziany` w `ocena.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| P1 | Szkic oszczędza pracę zespołu: w każdej klasie detektor znajduje co najmniej połowę ramek zespołu | recall: ramki zespołu z ramką detektora tej samej klasy przy IoU ≥ 0,5 (dopasowanie od najwyższego wyniku, jedna do jednej) / ramki zespołu (tabela 5) | recall < 0,5 | palety 0,1%, kartony 5,3%, wózki 7,4%, osoby 90,8% | obalił dla palet, kartonów i wózków; nie obalił dla osób |
| P2 | Liczba ramek detektora na klatce jest bliższa liczbie zespołu niż stała | MAE liczby ramek klasy na klatce: detektor wobec stałej = mediana zespołu (tabela 4) | MAE detektora ≥ MAE stałej | palety 2,06 wobec 0,92; kartony 5,00 wobec 5,04; wózki 1,12 wobec 0,83; osoby 0,84 wobec 0,46 | obalił dla palet, wózków i osób; nie obalił dla kartonów |
| P3 | Wynik nie zależy od urządzenia | pierwsze 40 klatek na CPU wobec przebiegu głównego na karcie graficznej (MPS): ta sama liczba ramek w każdej klasie (tabela 8) | mniej niż 95% klatek | 40 z 40 klatek (100,0%) | nie obalił |
| P4 | Czas na klatkę jest powtarzalny | mediana czasu w powtórce pierwszych 40 klatek na tym samym urządzeniu wobec przebiegu głównego na tych klatkach (tabela 8) | różnica > 20% | 1,353 s wobec 1,357 s (0,3%) | nie obalił |

Dla kartonów P2 nie obalił tylko o włos (5,00 wobec 5,04), więc nie podaję tego jako wniosku, że detektor liczy
kartony lepiej niż stała.

### Tabela 2. Wybrane klatki

Klatki wybrał kod: nagrania w kolejności wierszy `podzial_grupowy.parquet` (to kolejność numerów KA), tylko części
`trening` i `walidacja`, w nagraniu klatki według nazwy pliku, pierwsze 400. Każde nagranie ma 5 klatek
(docs/c4_dane.md), więc to 80 całych nagrań. Lista: `docs/c4_prelabel_lista.txt`, jedna ścieżka na wiersz. Części
`test` skrypt nie dotyka.

| Część | Nagrania | Klatki | Pierwsze nagranie | Ostatnie nagranie |
|---|---|---|---|---|
| trening | 66 | 330 | KA-001 | KA-093 |
| walidacja | 14 | 70 | KA-005 | KA-094 |
| razem | 80 | 400 | KA-001 | KA-094 |

### Tabela 3. Czas na klatkę

Czas jednej klatki obejmuje odczyt JPEG, przygotowanie obrazu i tekstu, sieć, przypisanie klas i usuwanie ramek
nachodzących na siebie (bez zapisu pliku). Mierzę go na tym komputerze (Apple M4, macOS), a nie na kamerze przy doku.
`mps` to karta graficzna Apple, `cpu` to procesor. Przed pomiarem jedna klatka przeszła na rozgrzewkę (1,53 s, bez
liczenia). Wczytanie modelu trwało 1,53 s. Wagi były już wcześniej pobrane do cache.

| Przebieg | Urządzenie | Klatki | Mediana (s) | 90. percentyl (s) | Max (s) | Średnio (s) | Razem (s) |
|---|---|---|---|---|---|---|---|
| glowny | mps | 400 | 1,36 | 1,40 | 1,49 | 1,36 | 544,6 |
| kontrola_ten_sam | mps | 40 | 1,35 | 1,38 | 1,41 | 1,36 | 54,2 |
| kontrola_cpu | cpu | 40 | 2,56 | 2,71 | 4,76 | 2,64 | 105,4 |

### Tabela 4. Liczba ramek na klatce: detektor wobec zespołu (sprawdzian P2)

| Klasa | Ramki zespołu | Ramki detektora | MAE na klatkę | Średnia różnica (detektor − zespół) | Klatki z równą liczbą | Stała: mediana zespołu | MAE stałej |
|---|---|---|---|---|---|---|---|
| palety | 825 | 5 | 2,06 | −2,05 | 53 z 400 | 2,0 | 0,92 |
| kartony | 2 129 | 550 | 5,00 | −3,95 | 78 z 400 | 2,0 | 5,04 |
| wózki widłowe | 485 | 38 | 1,12 | −1,12 | 136 z 400 | 1,0 | 0,83 |
| osoby | 184 | 495 | 0,84 | +0,78 | 155 z 400 | 0,0 | 0,46 |
| razem | 3 623 | 1 088 | 6,38 | −6,34 | 35 z 400 | 7,0 | 4,69 |

### Tabela 5. Ramki detektora trafione w ramki zespołu, IoU ≥ 0,5 (sprawdzian P1)

Recall: jaka część ramek zespołu ma swoją ramkę w szkicu. Precision: jaka część ramek szkicu ma swoją ramkę u zespołu.
Wózki: gdy detektor już narysuje wózek, prawie zawsze trafia (94,7%), ale robi to rzadko.

| Klasa | Ramki zespołu | Ramki detektora | Trafione | Recall (zespołu znalezione) | Precision (detektora trafione) | Średnie IoU trafionych |
|---|---|---|---|---|---|---|
| palety | 825 | 5 | 1 | 0,1% | 20,0% | 0,98 |
| kartony | 2 129 | 550 | 113 | 5,3% | 20,5% | 0,84 |
| wózki widłowe | 485 | 38 | 36 | 7,4% | 94,7% | 0,96 |
| osoby | 184 | 495 | 167 | 90,8% | 33,7% | 0,90 |

### Tabela 6. Różnica liczby ramek w oświetleniu i części podziału

Suma |różnic| na klatkę to suma różnic liczby ramek we wszystkich czterech klasach. Oświetlenie pochodzi z opisów
klatek w `zespol_coco.json`. Różnica jest podobna we wszystkich oświetleniach (8,51-9,66), więc to nie noc ani mokra
posadzka psują szkic.

| Grupa | Klatki | Ramki zespołu | Ramki detektora | Suma \|różnic\| na klatkę: średnio |
|---|---|---|---|---|
| oświetlenie: dzien | 215 | 1 962 | 687 | 9,21 |
| oświetlenie: mokra_posadzka | 35 | 359 | 111 | 9,66 |
| oświetlenie: noc | 105 | 891 | 189 | 8,51 |
| oświetlenie: pod_slonce | 45 | 411 | 101 | 8,76 |
| część: trening | 330 | 3 057 | 908 | 9,22 |
| część: walidacja | 70 | 566 | 180 | 8,06 |

### Tabela 7. 10 klatek z największą różnicą liczby ramek (zespół / detektor)

Kolejność: suma różnic liczby ramek we wszystkich klasach, przy remisie nazwa klatki. Opis „dlaczego” to obserwacja
z podglądu (rysunek 1 i `data_work/prelabel/podglad/`), a nie liczba. Te same przyczyny w całym zbiorze mierzą
tabele 9-11.

| Klatka | Część | Oświetlenie | Palety | Kartony | Wózki widłowe | Osoby | Suma \|różnic\| | Dlaczego (obserwacja) |
|---|---|---|---|---|---|---|---|---|
| KA-068_f0217 | trening | dzien | 5 / 0 | 36 / 2 | 1 / 0 | 0 / 1 | 41 | Palety z paczkami płytek po bokach, za bramą i na widłach. Zespół rysuje paletę i każdą paczkę osobno, detektor 2 duże ramki „karton” na całe palety boczne. Wózka z masztem nie widzi, operatora liczy jako osobę. |
| KA-068_f0408 | trening | dzien | 4 / 0 | 30 / 4 | 2 / 0 | 0 / 1 | 33 | To samo nagranie: dwa wózki, palety z paczkami. Palety w szkicu to 4 ramki „karton”, wózków brak, operator jako osoba. |
| KA-082_f0396 | trening | mokra_posadzka | 4 / 0 | 27 / 2 | 3 / 0 | 0 / 1 | 33 | Trzy wózki i palety z paczkami. Detektor nie widzi żadnego wózka, a palety boczne obrysowuje jako 2 kartony; operator jako osoba. W całym zbiorze mokra posadzka nie zwiększa różnicy (tabela 6). |
| KA-031_f0197 | trening | dzien | 4 / 0 | 29 / 3 | 1 / 0 | 1 / 2 | 32 | Pracownik pcha wózek platformowy z luźnymi kartonami: obaj (zespół i detektor) widzą go jako osobę, detektor dodaje operatora wózka. Luźne kartony na wózku platformowym i palety detektor obejmuje kilkoma dużymi ramkami. |
| KA-057_f0084 | trening | noc | 4 / 0 | 28 / 1 | 1 / 0 | 1 / 1 | 32 | Noc. Zespół zaznaczył wózek w ciemnej naczepie, prawie niewidoczny na klatce. Detektor go nie widzi; z czterech palet obrysował jedną, jako karton. Osobę w hali widzą obaj. |
| KA-031_f0152 | trening | dzien | 4 / 0 | 25 / 2 | 2 / 0 | 0 / 2 | 31 | Dwa wózki z operatorami: detektor ma 2 osoby, 0 wózków; palety jako 2 kartony. |
| KA-002_f0117 | trening | noc | 3 / 0 | 26 / 2 | 3 / 0 | 0 / 0 | 30 | Noc, trzy wózki (dwa w ciemnej naczepie, jeden w rogu kadru). Detektor nie ma żadnego wózka ani operatora; palety jako 2 kartony. Zespół zaznaczył też małe kartony w lewym rogu, których detektor nie widzi. |
| KA-049_f0170 | trening | dzien | 3 / 0 | 26 / 3 | 2 / 0 | 0 / 2 | 30 | Dwa wózki z operatorami i paletami: 2 osoby zamiast 2 wózków, palety jako kartony. |
| KA-002_f0149 | trening | noc | 3 / 0 | 24 / 1 | 2 / 0 | 0 / 1 | 29 | Jak KA-002_f0117: nocne wózki niewidoczne dla detektora, operator jako osoba, palety jako karton. |
| KA-057_f0418 | trening | noc | 4 / 0 | 23 / 1 | 2 / 0 | 0 / 1 | 29 | Noc, wózek z operatorem: operator jako osoba, wózka brak, palety jako jeden karton. |

We wszystkich 10 klatkach przeważa ta sama różnica: zespół rysuje dziesiątki kartonów na paletach (23-36), a detektor
po jednej ramce na paletę. Tu żadna strona nie myli się w zwykłym sensie: to dwie różne definicje kartonu. Instrukcja
v1 jej nie rozstrzyga (pytanie na końcu raportu). Pomyłki samego detektora to brak palet i wózków oraz operator
liczony jako osoba.

### Rysunek 1. 10 klatek z największą różnicą

![10 klatek z ramkami detektora (linia ciągła) i zespołu (linia przerywana) w kolorach klas](img/c4_prelabel_bledy.jpg)

Plik: `docs/img/c4_prelabel_bledy.jpg`, a każda klatka osobno w pełnej rozdzielczości w `data_work/prelabel/podglad/`.
Linia ciągła z liczbą to ramka detektora i jej wynik, linia przerywana to ramka zespołu. Kolory klas: niebieski palety,
pomarańczowy kartony, zielony wózki, różowy osoby. W tytule: liczba ramek zespołu / detektora w każdej klasie.

### Tabela 8. Sprawdziany P3 i P4

| Sprawdzian | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|
| P3: te same liczby ramek na CPU co na MPS | 40 z 40 klatek (100,0%) | < 95% | nie obalił |
| P4: mediana czasu w powtórce wobec przebiegu głównego | 1,353 s wobec 1,357 s (różnica 0,3%) | > 20% | nie obalił |
| opis: te same liczby ramek w powtórce na MPS | 40 z 40 klatek | – | – |

### Tabela 9. Ramka detektora a najbardziej pokrywająca ją ramka zespołu (IoU ≥ 0,5), klasy

Każdą ramkę detektora zestawiam z ramką zespołu dowolnej klasy o największym IoU, jeśli IoU ≥ 0,5. 333 z 550 ramek
„karton” detektora to w rzeczywistości palety zespołu: detektor nazywa paletę z towarem kartonem. 328 z 495 osób
detektora nie ma odpowiednika u zespołu (tabela 10: to głównie operatorzy wózków).

| Detektor \ zespół | palety | kartony | wózki widłowe | osoby | brak ramki z IoU ≥ 0,5 |
|---|---|---|---|---|---|
| palety | 1 | 0 | 0 | 0 | 4 |
| kartony | 333 | 112 | 0 | 0 | 105 |
| wózki widłowe | 0 | 0 | 36 | 0 | 2 |
| osoby | 0 | 0 | 0 | 167 | 328 |

### Tabela 10. Co leży w czym: środek ramki w ramce innej klasy

| Co | Liczba |
|---|---|
| kartony zespołu ze środkiem w ramce palety zespołu | 906 z 2129 (42,6%) |
| osoby detektora ze środkiem w ramce wózka zespołu | 307 z 495 (62,0%) |
| osoby zespołu ze środkiem w ramce wózka zespołu | 0 z 184 (0,0%) |

Zespół nie rysuje operatora wózka jako osoby (instrukcja: „wózek widłowy z operatorem” to jedna klasa), a detektor
tak. Prawie połowa kartonów zespołu to kartony stojące na paletach.

### Tabela 11. Ramki detektora w klasach według wyniku (przebieg główny)

Ramki z wynikiem 0,25-0,35 nie weszły do plików YOLO, ale są w `ramki.csv`. Ramek „pallet” jest w tym paśmie 391,
a powyżej 0,35 tylko 5; wózków 89 i 38. Czy to prawdziwe palety i wózki i czy niższy próg poprawi szkic, nie
sprawdzałem (propozycja w pytaniach). „Druga fraza” to fraza z drugim wynikiem dla tej samej ramki.
327 ramek „karton” ma drugą frazę „pallet” z wynikiem ≥ 0,25, czyli detektor waha się między paletą a kartonem.

| Klasa | Wynik ≥ 0,35 (w YOLO) | Wynik 0,25-0,35 (tylko ramki.csv) | Z drugą frazą „pallet” ≥ 0,25 (oba pasma) |
|---|---|---|---|
| palety | 5 | 391 | 0 |
| kartony | 550 | 454 | 327 |
| wózki widłowe | 38 | 89 | 13 |
| osoby | 495 | 64 | 0 |

## Jak zespół może użyć szkicu

- **Osoby**: ramki są dobre (90,8% osób zespołu jest w szkicu, IoU trafionych 0,90), ale trzeba usunąć ramki operatorów
  w wózkach.
- **Palety i kartony**: duża ramka „karton” to zwykle paleta z towarem. Trzeba zmienić jej klasę na paletę, a kartony
  na palecie dorysować albo pominąć, zależnie od decyzji o instrukcji.
- **Wózki**: prawie wszystkie trzeba dorysować; te, które są, mają dobre ramki.

## SQL i kod

Raport nie ma zapytań SQL: wszystkie liczby pochodzą z kodu na plikach z `data/wideo/klatki_anotacja/` (czytanych przez
adapter `api/api/adapters/pliki/wideo.py`, tylko odczyt) i z ramek detektora. Szkic, czasy i ocenę odtwarza jedno
polecenie z katalogu głównego (wagi modelu `transformers` pobiera z Hugging Face do cache użytkownika, poza
repozytorium):

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.prelabel.szkic
# sama ocena zapisanych ramek, bez liczenia detektora:
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.prelabel.ocena
```

Testy: `poetry run pytest api/tests/test_c4_prelabel.py`. Środowisko przebiegu (z `data_work/prelabel/konfiguracja.json`):
transformers 5.27.0, torch 2.15.0, macOS 26.6.2 arm64, urządzenie główne `mps`.

**Szkic** (`szkic.py`):

- `wybierz_klatki`: kolejność nagrań z `wideo.wczytaj_parquet("data/wideo/klatki_anotacja/podzial_grupowy.parquet")`
  (pyarrow, kolejność wierszy pliku), tylko `trening` i `walidacja`; klatki z `data/wideo/klatki_anotacja/images/`
  według nazwy; pierwsze 400 (tabela 2).
- `Detektor.wykryj`: `AutoProcessor` i `AutoModelForZeroShotObjectDetection` z `IDEA-Research/grounding-dino-base`,
  rewizja `12bdfa3120f3e7ec7b434d90674b3396eccf88eb`; tekst `[["pallet", "cardboard box", "forklift", "person"]]`
  (procesor składa go w „pallet. cardboard box. forklift. person.”). Klasa ramki: `frazy_tokenow` dzieli tokeny tekstu
  na frazy, `wyniki_fraz` bierze dla każdej frazy najwyższy wynik (sigmoid) jej tokenów, a ramka dostaje frazę
  o najwyższym wyniku (`ramki_z_wyjscia`). Potem `torchvision.ops.batched_nms` w każdej klasie (IoU 0,5; usunął
  86 ramek w przebiegu głównym). Do YOLO idą ramki ≥ 0,35, do `ramki.csv` ≥ 0,25. Czas: `time.perf_counter` od odczytu
  JPEG do końca NMS, z `torch.mps.synchronize()` przed i po (tabela 3).
- Kontrola: pierwsze 40 klatek jeszcze raz na `mps` i na `cpu` (tabela 8).

**Ocena** (`ocena.py`):

- Tabela 4: `liczby` (liczba ramek klasy na klatce, także zera) i `miary_liczby` (MAE, średnia różnica, stała =
  mediana zespołu na 400 klatkach).
- Tabela 5: `dopasowanie` (ramki detektora od najwyższego wyniku, każda do wolnej ramki zespołu tej samej klasy
  o największym IoU, gdy IoU ≥ 0,5).
- Tabela 6: `roznica_w_grupach` (oświetlenie z `zespol_coco.json`, część z pliku podziału).
- Tabela 7 i rysunek 1: `najwieksze_roznice`, `zapisz_podglad`.
- Tabela 8: `sprawdzian_p3`, `sprawdzian_p4`, `sprawdzian_p_ten_sam`.
- Tabele 9-11: `pomylenia_klas`, `zawieranie` (środek ramki w ramce innej klasy na tej samej klatce),
  `ramki_w_progach`.

Ramki zespołu czyta `wideo.ramki_yolo` z `labels_zespol/<klatka>.txt` i przelicza je na piksele klatki 1280 × 720
(wszystkie klatki mają ten rozmiar, sprawdzian W8 w docs/c4_dane.md).

## Decyzje podjęte bez właściciela danych

- **`grounding-dino-base` zamiast `-tiny`.** Oba warianty były w cache. Na jednej klatce `base` liczył się 1,2-1,5 s,
  co przy 400 klatkach daje kilka minut, a szkic ma być jak najlepszy. Wariantu `tiny` nie oceniałem.
- **Klasa ramki z wyniku frazy, a nie z tekstu biblioteki.** W pierwszej próbie użyłem etykiet tekstowych z
  `post_process_grounded_object_detection`. Model często zwracał w nich połączone frazy, np. „pallet cardboard box”,
  i takie ramki odpadały, więc szkic gubił obiekty. Zmieniłem przypisanie na frazę z najwyższym wynikiem, zanim
  policzyłem porównanie z zespołem. Wyników porównania z próby nie oglądałem, a liczb z próby w raporcie nie podaję,
  bo jej kodu już nie ma.
- **Progi**: 0,35 do YOLO (domyślny w bibliotece to 0,25), NMS IoU 0,5; ramki 0,25-0,35 zostają w `ramki.csv`. Progów
  nie stroiłem na ramkach zespołu.
- **Format dla zespołu**: `labels/<klatka>.txt` (YOLO, 6 miejsc po przecinku), `classes.txt` z nazwami klas zespołu,
  `README.txt` z opisem; zdjęć nie kopiuję. Lista w `docs/c4_prelabel_lista.txt` to same ścieżki, bez nagłówka, żeby
  dało się ją podać narzędziu jako listę plików.
- **`data_work/` w `.gitignore`**: 400 plików ramek odtwarza jedno polecenie. Jeśli zespół ma je dostać przez git,
  wystarczy usunąć tę linię.
- **Bez wiersza w `evals/porownanie.md` i bez MLflow**: to szkic dla zespołu, nie wersja licznika (tak brzmiało
  zadanie).
- **Biblioteka `transformers`** dodana do projektu (`poetry add transformers`, 5.27.0). Dokumentacji nie mogłem
  sprawdzić w Context7 (brak uprawnień), więc API Grounding DINO sprawdziłem w kodzie zainstalowanej wersji
  i na próbie na jednej klatce.

## Pytania

- Do właściciela instrukcji anotacji (IT) i kierownika centrum dystrybucyjnego: czy karton stojący na palecie ma
  dostawać własną ramkę `karton`? Zespół tak robi (42,6% kartonów zespołu leży na paletach), a licznik przejazdów
  powinien liczyć paletę z towarem jako jedną paletę. Instrukcja v1 tego nie mówi.
- Do tych samych osób: czy operator na wózku ma być osobną ramką `osoba`? Zespół jej nie rysuje, a detektor tak
  (62,0% jego osób to operatorzy).
- Do zespołu anotacji: czy przygotować drugą wersję szkicu z niższym progiem dla palet i wózków albo z regułą
  „duża ramka karton z drugą frazą pallet = paleta”? Wymaga to doboru progu na części walidacyjnej (70 klatek) i oceny
  na treningowej, a potem nowego porównania.
