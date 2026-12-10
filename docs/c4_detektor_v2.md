# C4: Detektor przy doku, YOLO26n w trzech wersjach (Liczenie palet v2a, v2b, v2c)

Data raportu: 2026-12-10 · Wersja: Liczenie palet v2a (`v2a_zespol`), v2b (`v2b_losowy`), v2c (`v2c_grupowy`); detektor
ramek na pojedynczej klatce, bez liczenia przejazdów przez próg · Stan danych: eksport z 2026-09-30

## Wnioski

Na 90 klatkach z 18 nagrań, których żaden model nie widział, detektor uczony na poprawionych ramkach (v2c) i na ramkach
zespołu (v2a) ma prawie ten sam mAP50-95 (0,883 i 0,878), ale v2c lepiej obrysowuje kartony (AP50-95 kartonu +0,028,
przedział 95% od 0,014 do 0,046; przy drugim ziarnie +0,016) i nie jest wyraźnie gorszy w żadnej innej klasie
(sprawdziany D1-D3 nie obaliły). Dla licznika ważniejsza jest różnica, której mAP prawie nie widzi: na 90 klatkach
walidacji przy pewności ≥ 0,25 v2a rysuje 76 kartonów na paletach w 19 klatkach, a v2c żadnego (255 kartonów wobec 250
w ramkach v2), bo v2a nauczył się konwencji anotatora B. Wersja v2b ma najwyższy wynik (mAP50-95 0,901), ale sprawdzian
D5 go obalił jako miarę pracy przy doku: 86 z 90 klatek jej testu pochodzi z nagrań, których inne klatki były
w treningu, więc test nie sprawdza nowego nagrania; na tych samych klatkach z nagrań nieznanych v2c przewaga v2b
wyszła jednak niemierzalna (+0,001, od −0,014 do 0,017), bo sceny przy dokach powtarzają się także między nagraniami.
Dla Glazurexu znaczy to, że kandydatem na detektor licznika jest v2c, ale przed użyciem w sporze z przewoźnikiem trzeba
go sprawdzić tam, gdzie liczy się wynik: na liczbie palet i kartonów, które przejechały przez próg w klipach.

## Tabele

Liczby pochodzą z kodu (sekcja „SQL i kod”): miary testu i sprawdziany z `api/api/ai/detektor_dok/evals/porownanie.py`
(`wyniki_porownanie.json`, `porownanie.md` obok), uczenie, walidacja i rysunki z `evals/c4_detektor_v2.py`
(`wyniki_c4_detektor_v2.json`), opis każdej wersji w `versions/<wersja>/artefakty.json`. Te same liczby są w MLflow
(eksperyment `detektor_dok`, przebiegi `v2a_zespol`, `v2b_losowy`, `v2c_grupowy`) i w `evals/porownanie.md`.

**Co porównuję.** Trzy wersje mają ten sam przepis: YOLO26n (Ultralytics 8.4.232, wagi startowe COCO `yolo26n.pt`),
640 px, 100 epok, partia 16, ziarno 0, augmentacja domyślna, karta graficzna Apple (MPS); zapisany model to epoka
z najwyższym mAP50-95 na walidacji zbioru wersji. Różnią się tylko ramkami i podziałem klatek:

| Wersja | Ramki | Podział | Trening / walidacja / test (klatki) | Nagrania w częściach |
|---|---|---|---|---|
| v2a (`v2a_zespol`) | zespołu, instrukcja v1 (`labels_zespol`) | po nagraniu (`podzial_grupowy`) | 420 / 90 / 90 | 84 / 18 / 18 |
| v2b (`v2b_losowy`) | po poprawce v2 (`labels_v2`) | losowo po klatkach, ziarno 2026 | 420 / 90 / 90 | 119 / 73 / 63 |
| v2c (`v2c_grupowy`) | po poprawce v2 (`labels_v2`) | po nagraniu (`podzial_grupowy`) | 420 / 90 / 90 | 84 / 18 / 18 |

mAP50 i mAP50-95 liczy walidator Ultralytics: średnia z czterech klas pola pod krzywą precyzja-czułość przy progu
pokrycia ramek (IoU) 0,5 albo średnio przy progach 0,50-0,95. AP50 klasy pokazuje, czy model znajduje obiekt, AP50-95,
czy dobrze go obrysowuje. Przedział 95% pochodzi z bootstrapu: 2 000 razy losuję nagrania testu ze zwracaniem
i przeliczam miary na wszystkich klatkach wylosowanych nagrań.

### Tabela 1. Sprawdziany

Hipotezy i progi zapisałem w opisie `evals/porownanie.py` przed pierwszą oceną na teście (D1-D5). Werdykty liczy kod
(klucz `sprawdziany` w `wyniki_porownanie.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| D1 | v2c lepiej niż v2a wykrywa kartony na nagraniach, których nie widział | AP50-95 kartonu na `test_grupowy_v2`, różnica v2c − v2a, bootstrap parami po 18 nagraniach | dolna granica przedziału ≤ 0 | +0,028 (0,014 do 0,046) | nie obalił |
| D2 | Poprawka kartonów nie psuje pozostałych klas | AP50-95 palety, wózka i osoby, v2c − v2a, ten sam bootstrap | górna granica < 0 w którejkolwiek klasie | paleta +0,008 (−0,001 do 0,016), wózek −0,012 (−0,029 do 0,003), osoba −0,006 (−0,051 do 0,028) | nie obalił |
| D3 | D1 nie zależy od ziarna uczenia | ta sama różnica dla modeli uczonych z ziarnem 1 | różnica ≤ 0 | 0,761 − 0,745 = +0,016 | nie obalił |
| D4 | Liczby walidatora i zachowane wyniki zdjęć to to samo (podstawa bootstrapu) | mAP50-95 z `ap_per_class` na wynikach wszystkich zdjęć wobec walidatora, w każdej ocenie | różnica > 0,001 albo inna liczba zdjęć niż w zbiorze | różnica 0 we wszystkich 8 ocenach, liczba zdjęć zgodna | nie obalił |
| D5 | Wynik v2b mówi, jak detektor działa na nowym nagraniu | (i) odsetek klatek testu v2b z nagraniem w treningu v2b; (ii) mAP50-95 v2b − v2c na tych samych klatkach testu v2b z nagrań, których v2c nie widział w treningu, bootstrap parami | (i) > 50% albo (ii) dolna granica > 0 | (i) 95,6% (86 z 90); (ii) +0,001 (−0,014 do 0,017), 28 klatek z 22 nagrań | obalił (przez i) |

### Tabela 2. Test podziału grupowego, ramki v2 (`test_grupowy_v2`)

90 klatek z 18 nagrań części `test` podziału grupowego, 584 ramki. Na tym zbiorze porównuję v2a i v2c; wiersze z ziarnem
1 to drugi przebieg uczenia tych samych wersji (sprawdzian D3).

| Wersja | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wózek | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wózek | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|
| v2a (`v2a_zespol`) | 0,986 (0,970 do 0,996) | 0,878 (0,853 do 0,898) | 0,996 | 0,991 | 0,996 | 0,960 | 0,957 | 0,737 | 0,976 | 0,844 |
| v2c (`v2c_grupowy`) | 0,988 (0,974 do 0,998) | 0,883 (0,851 do 0,907) | 0,995 | 0,993 | 0,997 | 0,969 | 0,965 | 0,765 | 0,964 | 0,838 |
| v2a, ziarno 1 | 0,983 (0,963 do 0,995) | 0,867 (0,835 do 0,892) | 0,995 | 0,992 | 0,989 | 0,954 | 0,957 | 0,745 | 0,968 | 0,799 |
| v2c, ziarno 1 | 0,986 (0,969 do 0,996) | 0,882 (0,853 do 0,902) | 0,995 | 0,991 | 0,994 | 0,963 | 0,967 | 0,761 | 0,974 | 0,825 |

AP50 jest przy wszystkich klasach blisko 1: obie wersje znajdują prawie każdy obiekt. Różnica w kartonach widać dopiero
w AP50-95, czyli w dokładności ramki.

### Tabela 3. Te same klatki z ramkami zespołu (`test_grupowy_zespol`, osobna linia bazowa)

Te same 90 klatek, ale prawdą są ramki zespołu (v1), w tym kartony na paletach narysowane przez B w 5 nagraniach testu.

| Wersja | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wózek | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wózek | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|
| v2a (`v2a_zespol`) | 0,907 (0,868 do 0,954) | 0,814 (0,774 do 0,862) | 0,996 | 0,677 | 0,996 | 0,960 | 0,957 | 0,481 | 0,976 | 0,844 |
| v2c (`v2c_grupowy`) | 0,863 (0,808 do 0,937) | 0,786 (0,733 do 0,853) | 0,995 | 0,491 | 0,997 | 0,969 | 0,965 | 0,379 | 0,964 | 0,838 |

Na tych ramkach „wygrywa” v2a, bo zbiór oceny nagradza kartony na paletach. Kolejność wersji zależy więc od tego, czyje
ramki uznamy za prawdę; po decyzji o instrukcji v2 do wyboru wersji służy tylko tabela 2.

### Tabela 4. Test podziału losowego (`test_losowy_v2`)

90 klatek z 63 nagrań, ramki v2, 595 ramek. To inne klatki niż w tabelach 2 i 3, więc liczb nie zestawiam w jednej
kolumnie z v2a i v2c.

| Wersja | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wózek | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wózek | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|
| v2b (`v2b_losowy`) | 0,993 (0,987 do 0,999) | 0,901 (0,891 do 0,913) | 0,999 | 0,975 | 1,000 | 0,999 | 0,965 | 0,747 | 0,995 | 0,899 |

### Tabela 5. Co test „widział” w treningu (sprawdzian D5)

Ramka testu jest „powtórzona”, gdy w treningu jest ramka tej samej klasy pokrywająca się z nią w co najmniej 90% (IoU
≥ 0,9), czyli obiekt w tym samym miejscu kadru (funkcja `przeciek` w `porownanie.py`).

| Zbiór | Klatki testu | Nagrania testu | Klatki testu z nagraniem w treningu | Klatek tego nagrania w treningu, średnio | Ramki testu | Powtórzone w klatce tego samego nagrania | Powtórzone w klatce dowolnego nagrania |
|---|---|---|---|---|---|---|---|
| v2b, podział losowy | 90 | 63 | 86 | 2,82 | 595 | 138 | 367 |
| v2c, podział po nagraniu | 90 | 18 | 0 | 0,00 | 584 | 0 | 410 |

### Tabela 6. Ta sama klatka, dwa modele: v2b (widział nagranie) i v2c (nie widział) (sprawdzian D5 ii)

Klatki testu v2b, które leżą w nagraniach z walidacji albo testu podziału grupowego. v2c nie uczył się na tych
nagraniach (walidacja posłużyła mu tylko do wyboru epoki), a v2b uczył się na innych klatkach tych samych nagrań.

| Klatki | Nagrania | mAP50-95: v2b − v2c (95%) | mAP50: v2b − v2c (95%) |
|---|---|---|---|
| z walidacji i testu podziału grupowego | 22 | +0,001 (−0,014 do 0,017) | −0,001 (−0,002 do 0,000) |
| tylko z testu podziału grupowego | 10 | +0,006 (−0,017 do 0,044) | 0,000 (0,000 do 0,000) |

W pierwszym wierszu jest 28 klatek, w drugim 13.

### Tabela 7. Kartony na paletach przy pewności ≥ 0,25 (walidacja podziału grupowego, opis)

Liczba ramek, które licznik zobaczyłby przy zwykłym progu pewności. Policzyłem ją na walidacji, a nie na teście, bo nie
była w zapisanych sprawdzianach. Karton „na palecie” to ramka kartonu z co najmniej połową pola w ramce palety v2.

| Model | Kartony | w tym na paletach | Klatki z kartonem na palecie |
|---|---|---|---|
| v2a (`v2a_zespol`) | 326 | 76 | 19 z 90 |
| v2c (`v2c_grupowy`) | 255 | 0 | 0 z 90 |
| ramki v2 (prawda) | 250 | – | – |

### Tabela 8. Uczenie

Walidacja każdej wersji to inne klatki albo inne ramki, więc tej kolumny nie porównuję między wersjami. Czas liczy kod
(`time.perf_counter`); przy v2c Ultralytics podaje 1,77 h czasu zegarowego, bo komputer był w tym czasie uśpiony, ale
uczenie przeszło 100 epok w jednym przebiegu.

| Wersja | Ziarno | Najlepsza epoka | Walidacja: mAP50 | Walidacja: mAP50-95 | Minuty |
|---|---|---|---|---|---|
| v2a (`v2a_zespol`) | 0 | 60 | 0,916 | 0,827 | 34,3 |
| v2a (`v2a_zespol`) | 1 | 42 | 0,927 | 0,826 | 35,1 |
| v2b (`v2b_losowy`) | 0 | 79 | 0,997 | 0,905 | 34,3 |
| v2c (`v2c_grupowy`) | 0 | 76 | 0,993 | 0,899 | 37,8 |
| v2c (`v2c_grupowy`) | 1 | 67 | 0,994 | 0,901 | 34,0 |

### Rysunki

![v2a i v2c na klatkach walidacji](img/c4_detektor_v2_kartony.jpg)

**Rysunek 1.** v2a i v2c na dwóch klatkach walidacji, na których v2a rysuje najwięcej kartonów na paletach (KA-101_f0118
i KA-084_f0219, po 9 i 8). v2a obrysowuje paczki płytek na paletach jako kartony z niską pewnością (liczby przy
ramkach), v2c rysuje tylko
palety. Niska pewność tych ramek tłumaczy, dlaczego mAP prawie tego nie widzi: ramki są na końcu rankingu
(obserwacja z rysunku, niesprawdzona na całym zbiorze).

![Klatka testu i treningu z tego samego nagrania w podziale losowym](img/c4_detektor_v2_przeciek.jpg)

**Rysunek 2.** Podział losowy: klatka testu v2b (KA-049_f0537) i klatka treningu v2b z tego samego nagrania
(KA-049_f0375). 5 z 11 ramek testu ma w tej klatce treningu ramkę w tym samym miejscu (stosy kartonów po bokach bramy
stoją przez całe nagranie). Obie klatki pochodzą z części `trening` podziału grupowego; klatek testu podziału
grupowego nie pokazuję.

## Dlaczego wynik v2b nic nie mówi o pracy przy doku

1. **Przy doku detektor zawsze ogląda nowe nagranie.** Każdy przejazd to inny dzień, przewoźnik, ładunek i ustawienie
   palet. Podział po nagraniu odtwarza tę sytuację: 18 nagrań testu nie ma ani jednej klatki w treningu.
2. **W podziale losowym test to w większości nagrania już widziane.** Każde nagranie ma 5 klatek, a losowanie klatek
   rozrzuca je po częściach: 86 z 90 klatek testu v2b ma w treningu średnio 2,82 klatki z tego samego nagrania, a
   trening
   v2b obejmuje 119 ze 120 nagrań. Model zdaje więc egzamin z przejazdów, które oglądał.
3. **Klatki jednego nagrania pokazują tę samą scenę.** 138 z 595 ramek testu v2b ma w klatce treningu tego samego
   nagrania
   ramkę w tym samym miejscu (rysunek 2). Model może je „pamiętać” zamiast rozpoznawać.
4. **Z samej liczby nie da się poznać, ile w niej pamięci.** Tutaj na tych samych klatkach v2b nie wypadł lepiej niż v2c
   (tabela 6), bo sceny przy dokach powtarzają się także między nagraniami: 410 z 584 ramek testu grupowego ma
   powtórzoną ramkę w treningu z innych nagrań (stała kamera, palety w tych samych miejscach). Tę informację daje jednak
   dopiero model uczony z podziałem po nagraniu (v2c). Wynik v2b sam w sobie (0,901) mógłby być równie dobrze
   zawyżony o kilka punktów, a nikt by tego nie zauważył.
5. **Przedział v2b jest fałszywie wąski.** 0,891-0,913 przy v2b wobec 0,851-0,907 przy v2c: test v2b ma klatki
   z 63 nagrań, ale nagrania te są w treningu, więc mniejszy rozrzut nie oznacza większej pewności co do nowych
   nagrań.
6. **To miara klatki, a nie liczenia.** Nawet v2c mierzy tu ramki na pojedynczych klatkach. Pytanie Glazurexu brzmi
   „ile palet i kartonów przejechało przez próg”; na to odpowie dopiero licznik na klipach porównany z
   `klipy_walidacja_gt`.

## SQL i kod

Raport nie ma zapytań SQL: wszystkie liczby pochodzą z kodu na plikach z `data/wideo/klatki_anotacja/` (przez adapter
`api/api/adapters/pliki/wideo.py`, tylko odczyt) i z `data_work/labels_v2/`. Kolejność poleceń z katalogu głównego
(Ultralytics trzyma ustawienia, wagi startowe i przebiegi w `data_work/ultralytics/`):

```bash
# 1. Zbiory a, b, c w data_work/yolo/zbiory/ (najpierw anotacje_v2, docs/c4_anotacje_v2.md)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zbiory_yolo
# 2. Uczenie (każda wersja ok. 35 min na MPS); drugi przebieg: --ziarno 1
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2a_zespol.trening
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2b_losowy.trening
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2c_grupowy.trening
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2a_zespol.trening --ziarno 1
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2c_grupowy.trening --ziarno 1
# 3. Ocena na testach, sprawdziany D1-D5 (ok. 30 s)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.porownanie
# 4. Rysunki, tabela uczenia, kartony na paletach na walidacji
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_detektor_v2
# 5. MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow
```

Testy: `poetry run pytest api/tests/test_c4_detektor_v2.py` (podział losowy, miary i bootstrap na sztucznych wynikach
zdjęć, przeciek, odczyt `results.csv`).

- **Zbiory** (`zbiory_yolo.py`): `podzial_losowy` (permutacja 600 klatek, ziarno 2026, liczności 420/90/90), `zbuduj`
  (dowiązania do klatek, etykiety skopiowane bajt w bajt, `dataset.yaml`, `podzial.csv`). Tabela „Co porównuję”:
  `podzial.csv` każdego zbioru.
- **Uczenie** (`yolo_v2.py`, `ucz`): przepis `PRZEPIS`, artefakty `best.pt`, `results.csv`, `args.yaml` i opis
  `artefakty.json` z sumami SHA-256 i historią epok (tabela 8 z `c4_detektor_v2.tabela_uczenia`).
- **Tabele 1-4** (`porownanie.py`): `ocen` (walidator Ultralytics `model.val`, podklasa `WalidatorZapisujacy` zachowuje
  dopasowania, pewność i klasy każdego zdjęcia), `miary` (`ultralytics.utils.metrics.ap_per_class`), `bootstrap_par`
  (2 000 losowań nagrań, ziarno 2026), `sprawdziany` (D1-D5).
- **Tabela 5**: `przeciek`. **Tabela 6**: `sprawdziany`, klucze `para_v2b_minus_v2c` i
  `para_v2b_minus_v2c_tylko_czesc_test` w `wyniki_porownanie.json`.
- **Tabela 7 i rysunek 1**: `c4_detektor_v2.rysunek_kartony` (`DetektorYolo.wykryj`, pewność ≥ 0,25).
  **Rysunek 2**: `c4_detektor_v2.rysunek_przeciek`.
- **Kontrakt**: `api/api/ai/detektor_dok/base.py` (`Detektor.wykryj(obraz_rgb, prog_pewnosci)` → lista `Ramka`),
  wersje przez `versions/<wersja>/model.py` (`wczytaj()`).

## Decyzje podjęte bez właściciela danych

- **YOLO26n jako wariant n.** To domyślny model wariantu n w Ultralytics 8.4.232 (`cfg/default.yaml`); wagi COCO
  `yolo26n.pt` z repozytorium `ultralytics/assets`, suma SHA-256 w `artefakty.json`.
- **Ultralytics dodany do projektu** (`poetry add ultralytics`, licencja AGPL-3.0, o którą pytałem wcześniej; polecenie
  wprost wskazało tę bibliotekę). Instaluje `opencv-python` obok `opencv-python-headless`; wszystkie 453 wcześniejsze
  testy przechodzą. Wbudowane logowanie Ultralytics do MLflow i synchronizację wyłączyłem, a ustawienia, wagi
  i przebiegi trzymam w `data_work/ultralytics/`.
- **Ustawienia uczenia** poza podanymi (partia 16, ziarno 0, augmentacja i optymalizator domyślne, wybór epoki po
  mAP50-95
  na walidacji) są domyślne dla Ultralytics; niczego nie stroiłem. Na MPS uczenie nie jest w pełni powtarzalne
  (Ultralytics ostrzega o niedeterministycznych operacjach), dlatego D3 sprawdza drugie ziarno.
- **Zbiory poza `data/`.** Ultralytics zapisuje plik `.cache` obok etykiet, więc zbiór v2a używa kopii ramek zespołu
  w `data_work/yolo/zbiory/`, a nie `labels_zespol`.
- **Podział losowy na wszystkich 600 klatkach**, tak jak brzmi polecenie (te same liczności co podział grupowy). Przez
  to
  v2b uczył się na klatkach części `test` podziału grupowego, więc v2b nie oceniam na teście grupowym, a wersja jest
  tylko pokazowa.
- **v2a oceniona na dwóch wersjach ramek testu.** Główne porównanie to ramki v2 (zatwierdzona instrukcja); ramki zespołu
  dają osobną linię bazową (tabela 3), żeby pokazać, że kolejność zależy od zbioru oceny.
- **Tabela 7 na walidacji, nie na teście.** Liczbę kartonów na paletach przy pewności 0,25 dopisałem po obejrzeniu
  wyników, więc nie oceniałem jej na teście.
- **`current.yaml` bez zmian (`null`).** v2c to kandydat, ale aktywną wersję wybiera się po ocenie licznika na klipach.
- **Kontrakt `base.py` ustalony teraz** (to pierwsza douczona wersja): wejście to klatka RGB, wyjście to ramki z klasą,
  pewnością i pikselami.

## Pytania

- Czy aktywować v2c w `current.yaml`, czy najpierw zbudować licznik przejazdów przez próg (śledzenie ramek między
  klatkami klipu i linia licząca z `klipy_metadane`) i ocenić go na 40 klipach walidacyjnych wobec `klipy_walidacja_gt`?
  Polecam to drugie.
- Czy przegląd pozostałych zasad v2 (ładunek na widłach, obiekty ucięte kadrem) ma się odbyć przed kolejną wersją
  detektora? Obecne ramki v2 mają poprawione tylko kartony na paletach.
- Czy licencja AGPL-3.0 Ultralytics jest akceptowalna przy wdrożeniu modelu na kamerze przy doku, czy do wdrożenia mamy
  szukać innej biblioteki? To pytanie do IT.
