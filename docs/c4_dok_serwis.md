# C4: Serwis przy doku: liczenie na żywo, klatki dowodowe, kolaż i niezgodność z dokumentem WMS

Data raportu: 2026-12-11 · Wersja: serwis `edge/dok/` z Liczeniem palet v4 (detektor `v4_onnx`, licznik v3b strojony)
i regułą niezgodności „|licznik − dokument| ≥ 2 szt.” z `doki_bc/zalozenia.yaml` · Zbiory: 40 operacji walidacyjnych
KL-001…KL-040 (przez serwis), 160 operacji testowych (zapisane przewidywania licznika, prawda otwarta wcześniej raz) ·
Stan danych: eksport z 2026-09-30

## Wnioski

Moduł przy doku działa w całości bez sieci. Liczy na żywo z pliku albo strumienia, przy każdym przekroczeniu linii
zapisuje klatkę dowodową z dokiem, numerem dokumentu i czasem, a po zamknięciu operacji tworzy kolaż ze skrótem SHA-256
i porównuje wynik z dokumentem WMS. Na 40 operacjach walidacyjnych serwis podał te same liczby co oceniony wcześniej
licznik v4 (K1). Wszystkie 1 360 kolaży i klatek dowodowych pobranych przez HTTP miały niezmieniony skrót, a zaliczone
przekroczenia na kolażu sumują się do wyniku w każdej operacji (K2). Liczył przy tym dwie operacje naraz co najmniej
60,1 klatki na sekundę każdą przy 15 z kamery (K3), a strumień nadawany na żywo w tempie kamery dał te same liczby co
plik (K7). Reguła „niezgodność od 2 sztuk” wskazała wszystkie 20 operacji testowych, w których dokument WMS różnił się
od liczenia ręcznego (każdy z tych dokumentów mylił się o co najmniej 2). Spośród 25 operacji testowych oznaczonych
regułą 20 miało zły dokument (80%), a 5 to pomyłki licznika, prawie zawsze przy palecie piętrowej (K5, na walidacji
też 4 z 5, K4). Synchronizacja przeniosła wszystkie 42 liczenia do `liczenia_dok` w `glazurex.duckdb` dokładnie raz
i bez zmian w plikach (K6). Dla Glazurexu: zgłoszenie z modułu warto traktować jako mocny sygnał do sprawdzenia
dokumentu, ale nie jako rozstrzygnięcie. Co piąte zgłoszenie to błąd licznika, a kolaż pozwala to rozpoznać w kilka
sekund.

## Tabele

Liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_dok_serwis.py`, który rozmawia z działającym serwisem przez HTTP
tak jak WMS i serwer w zakładzie. Wyniki są w `wyniki_c4_dok_serwis.json`, a tabele w `tabele_c4_dok_serwis.md`
(ścieżki względem `api/api/ai/detektor_dok/evals/`). Te same liczby są w MLflow (eksperyment `detektor_dok`, przebieg
`v4_onnx`, metryki `dok_serwis/…`, tagi `sprawdzian/K1`…`K7`).

**Jak działa moduł** (`edge/dok/`, opis i przykłady w `edge/dok/README.md`):
1. **Start.** WMS (albo człowiek) wysyła `POST /operacje` z numerem operacji i źródłem obrazu: plikiem MP4 albo
   `rtsp://…`.
   - Numer dokumentu, dok, typ PZ/WZ i liczby z dokumentu moduł bierze z treści żądania, a gdy ich brak, z lokalnej
     kopii WMS. W symulacji jest to `data/wms/wms_operacje.parquet`, czytany tylko do odczytu.
   - Linię liczącą bierze z żądania, z metadanych klipu operacji (symulacja) albo z pliku linii doków.
   - Każde pole ma zapisane źródło.
2. **Liczenie na żywo.** Działa w osobnym wątku na operację: detektor `v4_onnx` z 2 wątkami, ByteTrack i linia
   (licznik v3b strojony, detekcja na każdej klatce). `GET /operacje/{nr}` pokazuje bieżące saldo palet i kartonów.
3. **Klatka dowodowa przy każdym przekroczeniu linii.** To pełna klatka z linią, ramką i identyfikatorem obiektu
   („P2 do hali”) oraz paskiem z dokiem, numerem dokumentu i operacji, czasem i numerem klatki.
   - Zapisuje ją razem z SHA-256 i wierszem w lokalnej bazie SQLite.
   - Czas przekroczenia to czas startu liczenia (albo `czas_poczatku` z żądania) plus numer klatki / fps.
4. **Zamknięcie.** Następuje po końcu pliku albo przez `POST /operacje/{nr}/zamknij`. Koniec strumienia na żywo sam
   operacji nie zamyka, bo mógł to być zanik sieci.
   - Każde przekroczenie dostaje ocenę: zaliczone (ostatnie przekroczenie toru w kierunku jego wyniku) albo nie,
     z powodem: tor za krótki, przejazd tam i z powrotem albo inne przekroczenie tego samego toru.
   - Kolaż: nagłówek z wynikiem i dokumentem, potem miniatury, najpierw zaliczone (zielone), potem pozostałe (szare).
   - SHA-256 kolażu i porównanie z dokumentem. Różnica od 2 sztuk palet albo kartonów to
     `niezgodnosc_do_potwierdzenia`, mniejsza to `zgodne`, brak liczb w dokumencie to `brak_dokumentu`.
5. **`POST /count`**: liczba obiektów każdej klasy na jednej klatce (JPEG/PNG) albo wynik licznika dla klipu (MP4)
   z linią z parametrów albo z danych operacji, bez zapisu dowodów.
6. **Synchronizacja.** Funkcja Inngest `doki-synchronizacja-liczen` (co 5 minut) zabiera zamknięte liczenia
   (`/sync/*`), pobiera kolaż i klatki do `doki_dowody/` i sprawdza ich SHA-256.
   - Zapisuje liczenia w `liczenia_dok`, a przekroczenia w `liczenia_dok_przekroczenia` (`glazurex.duckdb`), i dopiero
     wtedy potwierdza modułowi.
   - Liczenia z niezgodnym skrótem nie zapisuje ani nie potwierdza. Moduł bez sieci to `brak_polaczenia`, a nie błąd.

![Kolaż operacji OP0043293 (KL-011)](img/c4_dok_kolaz_KL-011.jpg)

Kolaż operacji OP0043293 (KL-011): licznik 4 palety, dokument 7, więc niezgodność do potwierdzenia. Liczenie ręczne
z nagrania też daje 4 palety, więc tu myli się dokument. Pojedyncza klatka dowodowa:
![Klatka dowodowa](img/c4_dok_klatka_KL-011.jpg)

**Zastrzeżenia.**
- Pomiar był na komputerze zespołu (Apple M4; docs/c4_edge.md), a serwis działał poza Dockerem.
- Strumień na żywo nadawałem przez HTTP (MPEG-TS z `ffmpeg -re`, w tempie nagrania). Prawdziwej kamery RTSP nie
  sprawdziłem: moduł czyta RTSP tym samym dekoderem FFmpeg, ale serwera RTSP na tym komputerze nie ma.
- Ustawienia licznika dobierano na tych samych 40 operacjach walidacyjnych (docs/c4_licznik_v3.md), więc K4 jest
  optymistyczny. K5 (test) tej wady nie ma.
- Krok synchronizacji uruchomiłem dwa razy. Pierwszy przebieg przeniósł dane, ale skrypt wywrócił się przy końcowym
  wydruku (typ liczby w JSON). Wyzerowałem więc znaczniki synchronizacji na module, usunąłem 42 wiersze tego modułu
  z `liczenia_dok` i katalog dowodów centralnych i powtórzyłem krok od czystego stanu. Liczby K6 są z tego drugiego,
  pełnego przebiegu.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w opisie `c4_dok_serwis.py` przed pierwszym uruchomieniem.
„Dokument zły” znaczy, że liczba z dokumentu WMS różni się od liczenia ręcznego z nagrania w paletach albo kartonach.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| K1 | Serwis liczy to samo co oceniony licznik v4 | palety i kartony z serwisu wobec ONNX z docs/c4_edge.md (każda klatka), 40 operacji | inna liczba w którejkolwiek | inna w 0 z 40 | nie obalił |
| K2 | Dowody pokrywają wynik i nie zmieniły się po drodze | suma zaliczonych przekroczeń ze znakiem = wynik; SHA-256 kolaży i klatek pobranych przez HTTP = zapisane | choć jedno liczenie albo plik niezgodny | 40 z 40 liczeń zgodnych; 1 360 plików, 0 niezgodnych (1 320 przekroczeń, 1 254 zaliczone) | nie obalił |
| K3 | Moduł nadąża za dwiema kamerami razem z zapisem dowodów | FPS każdego liczenia przy 2 operacjach naraz (po 2 wątki) | którekolwiek < 15 | najmniej 60,1 (KL-039), mediana 69,1 | nie obalił |
| K4 | Niezgodność od 2 szt. wskazuje raczej błąd dokumentu niż licznika (walidacja) | odsetek oznaczonych operacji ze złym dokumentem | < 50% | 4 z 5 (80%) | nie obalił |
| K5 | To samo na 160 operacjach testowych | jw., licznik v3b strojony z zapisanych przewidywań | < 50% | 20 z 25 (80%) | nie obalił |
| K6 | Synchronizacja przenosi każde zamknięte liczenie raz i bez zmian | wiersze `liczenia_dok` wobec liczeń na module, SHA-256 kolaży na serwerze, drugie uruchomienie, adres bez modułu | inna liczba, niezgodny skrót, nowe wiersze przy drugim razie albo inny stan bez sieci | 42 wiersze z 42 liczeń; 0 niezgodnych; drugi raz 0 nowych; bez sieci `brak_polaczenia` | nie obalił |
| K7 | Strumień na żywo liczy tak samo jak plik | KL-001 i KL-002 na żywo naraz wobec liczeń z pliku | inna liczba | KL-001: 25 palet, 12 kartonów w obu; KL-002: 8 i 2 w obu | nie obalił |

### Tabela 2. Reguła niezgodności (≥ 2 szt.) wobec liczenia ręcznego

| Zbiór | Operacje | Dokument zły | W tym o ≥ 2 szt. | Oznaczone przez moduł | Oznaczone, dokument zły | Oznaczone, dokument dobry (fałszywy alarm) | Zły dokument o ≥ 2 szt., nieoznaczony |
|---|---|---|---|---|---|---|---|
| walidacja (serwis) | 40 | 4 | 4 | 5 | 4 | 1 | 0 |
| test (zapisane przewidywania) | 160 | 20 | 20 | 25 | 20 | 5 | 0 |

W obu zbiorach każdy zły dokument mylił się o co najmniej 2 sztuki. Moduł oznaczył je wszystkie. Fałszywe alarmy to
same przyjęcia (PZ), w których licznik zaniżył:
- KL-018 (walidacja): 20 palet zamiast 22;
- na teście KL-057, KL-065, KL-075 i KL-076: po 2 palety mniej, czyli przypadek palet piętrowych opisany
  w docs/c4_licznik_v3.md (KL-065 i KL-075 to te same operacje co na ilustracjach tam);
- KL-181: 24 kartony zamiast 27.

Licznik nigdzie nie zawyżył, więc zgłoszenie „licznik mniej niż dokument” przy przyjęciu warto sprawdzać
na kolażu ostrożniej.

### Tabela 3. Operacje walidacyjne oznaczone jako niezgodne

| Klip | Operacja | Typ | Palety: licznik / dokument / ręcznie | Kartony: licznik / dokument / ręcznie | Kto się myli |
|---|---|---|---|---|---|
| KL-011 | OP0043293 | PZ | 4 / 7 / 4 | 36 / 36 / 36 | dokument |
| KL-013 | OP0013401 | WZ | 5 / 3 / 5 | 11 / 11 / 11 | dokument |
| KL-015 | OP0028001 | PZ | 5 / 2 / 5 | 0 / 0 / 0 | dokument |
| KL-018 | OP0077112 | PZ | 20 / 22 / 22 | 26 / 26 / 26 | licznik |
| KL-036 | OP0061816 | WZ | 8 / 10 / 8 | 0 / 0 / 0 | dokument |

Numery wszystkich 40 operacji, wyniki, FPS i liczby przekroczeń są w `tabele_c4_dok_serwis.md`. Pozostałe 35 operacji
walidacyjnych serwis uznał za zgodne z dokumentem.

### Tabela 4. Szybkość i strumień na żywo

| Przebieg | Klatki | Czas | Wynik |
|---|---|---|---|
| 40 operacji z pliku, po 2 naraz (2 wątki na operację), z zapisem dowodów | 39 133 | 337,7 s | 115,9 klatek/s razem; na operację najmniej 60,1, mediana 69,1 |
| KL-001 na żywo (strumień HTTP w tempie nagrania), razem z KL-002 | 1 549 | 101,3 s | 15,3 klatek/s, czyli tempo kamery; te same liczby co z pliku |
| KL-002 na żywo, razem z KL-001 | 614 | 39,0 s | 15,7 klatek/s; te same liczby co z pliku |

Na żywo moduł liczy w tempie kamery, bo szybciej klatki nie przychodzą. Z pliku liczy tak szybko, jak pozwala
procesor. Zapis klatek dowodowych nie spowalnia liczenia w widoczny sposób. Dwie operacje naraz bez dowodów
(docs/c4_edge.md, ta sama liczba wątków) miały po 73,4 i 73,6 klatki na sekundę, a tu mediana wynosi 69,1. To jednak
inne klipy i inny pomiar (wątek w serwisie, a nie osobny proces), więc różnicy nie przypisuję samym dowodom
(niesprawdzone).

## SQL i kod

Serwis i ocena (z katalogu głównego, serwis w osobnym terminalu):

```bash
GLAZUREX_MODUL_DOKU=dok-symulacja GLAZUREX_DOK_DANE=data_work/dok_serwis/dane PYTHONPATH=api poetry run python -m edge.dok
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis walidacja       # K1-K3, tabele 3-4
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis na_zywo         # K7, tabela 4
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis synchronizacja  # K6 (zapis do glazurex.duckdb)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis regula          # K4, K5, tabela 2
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis ilustracje      # docs/img/c4_dok_*.jpg
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v4_onnx
poetry run pytest api/tests/test_dok_serwis.py api/tests/test_inngest_app.py
# synchronizacja ręcznie, bez Inngest:
GLAZUREX_MODULY_DOKOW=http://127.0.0.1:8105 PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.synchronizacja_dokow
```

Strumień na żywo w `na_zywo` (jeden nadajnik na klip, port 8090 i 8091):

```bash
ffmpeg -re -i data/wideo/klipy/KL-001.mp4 -c copy -f mpegts -listen 1 http://127.0.0.1:8090/KL-001.ts
```

Reguła i ocena reguły (`c4_dok_serwis.ocena_reguly`):

```python
oznaczone = (|licznik_palet − palety_wg_dokumentu| ≥ 2) | (|licznik_kartonow − kartony_wg_dokumentu| ≥ 2)
dokument_zly = (palety_wg_dokumentu ≠ palety_gt) | (kartony_wg_dokumentu ≠ kartony_gt)
udzial_trafnych = (oznaczone & dokument_zly).sum() / oznaczone.sum()
```

Zaliczanie przekroczeń (`edge/dok/operacja.ocen_przekroczenia`): tor od `min_dlugosc_toru` klatek z wynikiem netto
±1. Zaliczone jest jego ostatnie przekroczenie w kierunku tego wyniku. Suma zaliczonych ze znakiem kierunku operacji
(PZ: do hali +1, WZ: do naczepy +1) to saldo licznika v3b. Każde zamknięcie zapisuje to porównanie
(`szczegoly.przekroczenia_zgodne_z_wynikiem`).

Prawda walidacyjna i dokument (tabele 2-3):

```sql
SELECT g.id_klipu, m.nr_operacji, g.palety_gt, g.kartony_gt, o.palety_wg_dokumentu, o.kartony_wg_dokumentu
FROM 'data/wideo/klipy_walidacja_gt.parquet' g
JOIN 'data/wideo/klipy_metadane.parquet' m USING (id_klipu)
JOIN 'data/wms/wms_operacje.parquet' o USING (nr_operacji);
```

Wyniki w „WMS” (K6):

```sql
SELECT wynik, count(*) FROM liczenia_dok WHERE modul = 'dok-symulacja' GROUP BY 1;   -- zgodne 37, niezgodności 5
SELECT count(*) FROM liczenia_dok_przekroczenia WHERE modul = 'dok-symulacja';      -- 1 369
```

## Decyzje podjęte bez właściciela

- **Port 8105** (8101-8104 są zajęte przez API, MLflow, Label Studio i stację sortowni).
- **Dane operacji z lokalnej kopii WMS**, a żądanie może je nadpisać. W zakładzie WMS poda je przy otwarciu operacji.
  W symulacji moduł czyta eksport z `data/` (tylko odczyt, adapter `pliki/wms.py`).
- **Linia licząca:** z żądania, potem z metadanych klipu (każdy klip ma tu własną linię), potem z pliku linii doków.
  Współrzędne podane dla 640 × 360 przeliczam proporcjonalnie na rozmiar obrazu z kamery.
- **Klatka dowodowa przy każdym przekroczeniu, także niezaliczonym.** Po zamknięciu dostaje ocenę z powodem, a kolaż
  pokazuje oba rodzaje, odróżnione kolorem ramki. Spór można wtedy rozstrzygnąć z jednego obrazu.
- **Czas na dowodach** to chwila startu liczenia plus czas w nagraniu. Przy pliku to zegar modułu, a nie czas
  operacji z WMS, chyba że żądanie poda `czas_poczatku`. Klip jest krótszy niż operacja w WMS i nie wiadomo, kiedy
  się zaczął.
- **Koniec strumienia na żywo nie zamyka operacji**, bo może to być przerwa w sieci. Zamyka ją `POST …/zamknij`.
- **2 wątki ONNX Runtime na operację**, czyli moduł na 2 doki z 4 rdzeniami (docs/c4_edge.md).
- **`POST /count` dla klatki: próg pewności 0,25.** Progi klas z `zalozenia.yaml` są niezatwierdzone i dobrane dla NMS
  0,8. Klip bez linii zwraca tylko liczbę torów, bo przejazdów bez linii policzyć się nie da.
- **Niezgodny SHA-256 przy synchronizacji:** serwer nie zapisuje liczenia i nie potwierdza go modułowi, więc moduł
  odda je przy następnym razie.
- **Próg 2 sztuk zapisałem w `doki_bc/zalozenia.yaml`** jako wartość od prowadzącego, niezatwierdzoną przez
  kierownika centrum dystrybucyjnego. Jako próg oceniony na danych dostał wiersz w `evals/porownanie.md`.
- **Napisy na obrazach są bez polskich znaków**, bo czcionki OpenCV ich nie mają.
- **Bez Dockera.** Obraz i instalacja na module bez internetu, jak w `edge/sortownia/`, to następny krok.

## Pytania

1. `liczenia_dok` leży w `glazurex.duckdb`, jak w poleceniu, ale budowa tej bazy od zera usuwa tabele pochodne, więc
   zniknęłyby z nią wyniki z modułów. Czy przenieść je do osobnego pliku (np. `doki_operacje.duckdb`, jak
   `ryzyko_operacje.duckdb` i `jakosc_operacje.duckdb`)?
2. Kierownik centrum dystrybucyjnego: czy próg 2 sztuk zostaje? Na teście daje 20 trafnych zgłoszeń na 25 i nie
   pomija żadnego złego dokumentu. Kto i gdzie potwierdza zgłoszenie (pole w WMS, ekran w `ui/`)?
3. Skąd moduł ma brać linię liczącą przy prawdziwej kamerze: z konfiguracji doku (stała kamera) czy z WMS? W danych
   każdy klip ma inną linię nawet na tym samym doku.
4. Czy kamery dają RTSP i w jakiej rozdzielczości? Prawdziwego RTSP nie sprawdziłem.
5. Jak długo moduł ma trzymać klatki dowodowe po synchronizacji? Na 40 operacjach to 1 360 plików.
