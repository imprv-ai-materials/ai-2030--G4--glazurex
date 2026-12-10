# C3: Stacja wizyjna na sortowni: serwis `POST /inspect` przy linii, czas odpowiedzi i synchronizacja

Data raportu: 2026-12-10 · Wersja: serwis `edge/sortownia/` z modelem Wady płytek v4, ONNX (`versions/v4_onnx`, fp32)
i progiem P(ok) < 0,05182 z `jakosc_bc/zalozenia.yaml` (niezatwierdzony, docs/c3_prog.md) · Zdjęcia: 577 zdjęć
z taśmy (pula), 30 zdjęć z walidacji (Grad-CAM) · Stan danych: eksport z 2026-09-30

## Wnioski

Stacja (`edge/sortownia/`) odpowiada na zdjęcie płytki szybciej niż w budżecie 300 ms. Zmierzyliśmy 6 przebiegów po
577 zdjęć, lokalnie i w kontenerze Docker bez sieci. Najgorsze p99 to 91,0 ms (kontener, płytki do kontrolera
z Grad-CAM), a mediana wynosiła od 12,4 do 28,9 ms (S1 nie obalił). Mierzyliśmy jednak na komputerze zespołu (Apple
M4), który był w tym czasie zajęty inną pracą, a nie na mini-PC przy linii. Decyzje serwisu są takie same jak
w ocenie modelu offline (0 niezgodności w 3462 porównaniach, S2). Grad-CAM liczony z ONNX bez gradientów pokrywa się
z biblioteką pytorch-grad-cam (najmniejsza korelacja 1,0000 na 30 zdjęciach, S3). Kontener bez żadnej sieci działa
i odpowiada (S4). Synchronizacja przeniosła na serwer wszystkie 2388 wyników i 376 zdjęć płytek do kontrolera,
założyła 376 zadań w Label Studio, a przy powtórzeniu niczego nie zdublowała (S5). Dla Glazurexu znaczy to, że
technicznie stacja jest gotowa do próby przy linii, ale nie do samodzielnych decyzji. Próg P(ok) z `zalozenia.yaml` nie
spełnia wymogu dla wad krytycznych i nie jest zatwierdzony, więc na razie stacja może pracować obok kontrolera i
zbierać zdjęcia do oceny.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_sortownia.py`. Wyniki są w `wyniki_c3_sortownia.json`, a te same
tabele w `tabele_c3_sortownia.md` (ścieżki względem `api/api/ai/wady_model/evals/`). Wynik każdego zdjęcia zapisują
`c3_sortownia_<uruchomienie>_<nr>.csv` i `c3_sortownia_gradcam.csv`. Instrukcja uruchomienia na mini-PC:
`edge/sortownia/README.md`.

**Co zbudowałem.**
- **Serwis stacji** (`edge/sortownia/`, FastAPI, port 8104). `POST /inspect` przyjmuje zdjęcie JPEG albo PNG jako
  treść żądania i przepuszcza je przez:
  - normalizację kartą szarości jak w treningu (`v4_onnx`, `przygotuj`);
  - model ONNX z `versions/v4_onnx/`;
  - próg z `zalozenia.yaml`.

  Odpowiada klasą, pewnością (p klasy), P(ok), decyzją `przepusc` albo `do_kontrolera` i, tylko dla płytek do
  kontrolera, Grad-CAM jako PNG w base64.
  - Każdy wynik trafia do lokalnej bazy SQLite. Zdjęcie płytki do kontrolera i jej Grad-CAM trafiają do lokalnego
    katalogu.
  - `GET /health` pokazuje model, próg, to, czy próg zatwierdzono, i liczniki.
  - `/sync/*` służą serwerowi.
- **Grad-CAM bez gradientów.** Po warstwie `bn2` sieć ma już tylko uśrednienie po pikselach i klasyfikator liniowy.
  Dlatego Grad-CAM tej warstwy (tej samej co w docs/c3_gradcam.md) liczy się dokładnie z mapy cech i wag
  klasyfikatora, w tym samym przebiegu sieci co klasa.
  - `v4_onnx` dostał opcję `Model.wczytaj(z_gradcam=True)`: ten sam plik ONNX i ta sama suma SHA-256, a sesja ma
    mapę cech jako drugie wyjście.
  - Domyślne wczytanie i wyniki wersji się nie zmieniły.
- **Synchronizacja** (`jakosc_bc/synchronizacja_sortowni.py`, funkcja Inngest `jakosc-synchronizacja-sortowni` co
  5 minut). Serwer, gdy jest sieć, robi dwa kroki:
  1. zabiera ze stacji niepotwierdzone wyniki i zdjęcia płytek do kontrolera, zapisuje je w `jakosc_operacje.duckdb`
     i katalogu `sortownia_zdjecia/`, a potem potwierdza je stacji;
  2. zakłada zadania w projekcie Label Studio „Wady płytek: sortownia”. Label Studio widzi ten katalog tylko do
     odczytu.

  Brak sieci do stacji albo Label Studio to wynik `brak_polaczenia`, a nie błąd.
- **Docker**: `edge/sortownia/Dockerfile` (bez PyTorch), `compose.yaml` na mini-PC i README.

**Jak liczę.**
- **Czas** to czas klienta: od wysłania zdjęcia do odczytania całej odpowiedzi (z Grad-CAM), przez HTTP na tym
  samym komputerze. Mierzy go `edge/sortownia/pomiar.py`; ten sam skrypt jest w obrazie, żeby powtórzyć pomiar przy
  linii. Obok podaję czas serwera, czyli nagłówek `X-Czas-Ms`: od przyjęcia żądania do gotowego wyniku, z zapisem
  w SQLite i na dysku.
  - Zdjęcia idą jedno po drugim, po 20 żądaniach rozgrzewki.
  - Zdjęcia: 500 losowych z taśmy (te same co w docs/c3_edge.md) i 77 pozostałych zdjęć z taśmy, którym model dał
    P(ok) poniżej progu. Razem 577, z czego do kontrolera idą 92, więc ścieżkę z Grad-CAM mierzę na 92 płytkach.
- **Uruchomienia:**
  - „lokalnie”: serwis wprost na macOS;
  - „docker”: obraz linux/arm64 z `--network none` i `--cpus 4`; klient działa w tym samym kontenerze, bo bez sieci
    nie da się do niego wejść z zewnątrz.

  Każde uruchomienie powtórzyłem 3 razy. Przy każdym przebiegu zapisałem obciążenie komputera (średnia liczba
  procesów gotowych do pracy z ostatniej minuty, `os.getloadavg`). Wynosiło od 9,6 do 12,9 przy 10 rdzeniach:
  na komputerze działały w tym czasie m.in. interfejs Docker Desktop i przeglądarka.
- **Zgodność decyzji** (S2): decyzja serwisu wobec P(ok) `v3_al` w PyTorch z docs/c3_prog.md
  (`predykcje/v3_al_pula_tasma.csv`) i tego samego progu.
- **Grad-CAM** (S3): mapa z ONNX przeskalowana do 320 × 320 tak samo jak w pytorch-grad-cam, wobec `GradCAM`
  z pytorch-grad-cam na `v3_al` w PyTorch, dla tej samej klasy (najbardziej prawdopodobna wada).

**Zastrzeżenia.**
- Przed zapisaniem sprawdzianów znałem czasy z próbnego uruchomienia (2 zdjęcia lokalnie i 30 w kontenerze) i różnice
  Grad-CAM na 5 zdjęciach z próby.
- Pierwsze przebiegi (jeden lokalnie, dwa w Dockerze) zostawiały w pliku wyników tylko ostatni wynik, więc ich liczb
  nie podaję. Widać było jednak, że czasy zmieniają się między przebiegami. Dlatego S1 dotyczy teraz każdego z 6
  przebiegów, a każdy przebieg zostaje w pliku.
- Warunek S4 zaostrzyłem po pierwszym pomiarze w Dockerze: doszła próba połączenia z internetem z wnętrza kontenera.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Od przyjęcia zdjęcia do odpowiedzi mija najwyżej 300 ms | p99 czasu klienta, osobno płytki przepuszczone i do kontrolera, w każdym z 6 przebiegów | p99 > 300 ms w którejkolwiek grupie któregokolwiek przebiegu | najgorsze p99: 91,0 ms (docker 1, do kontrolera); najlepsze: 26,2 ms | nie obalił |
| S2 | Serwis decyduje tak samo jak ocena offline | zdjęcia, których P(ok) offline leży dalej od progu niż 0,0001, każdy przebieg | choć jedna niezgodność | 0 niezgodnych z 3462 porównań | nie obalił |
| S3 | Grad-CAM z ONNX bez gradientów to ten sam Grad-CAM co w pytorch-grad-cam | 30 zdjęć z wadą z walidacji, ta sama klasa | korelacja < 0,99 albo różnica > 0,05 przy którymkolwiek zdjęciu | najmniejsza korelacja 1,0000; największa różnica 0,0127 | nie obalił |
| S4 | Stacja działa bez sieci | kontener z `--network none`, 3 uruchomienia: stan healthy, odpowiedzi, próba połączenia z 1.1.1.1:443 | brak stanu healthy, błąd żądania albo udane połączenie z internetem | healthy 3 z 3; 1731 odpowiedzi 200; połączenie: „Network is unreachable” | nie obalił |
| S5 | Synchronizacja jest pełna i powtarzalna | stacja lokalna po pomiarach, serwer (baza tymczasowa), Label Studio (dev) | którykolwiek warunek z tabeli 5 niespełniony | wszystkie 7 warunków spełnione | nie obalił |

### Tabela 2. Czas od wysłania zdjęcia do odpowiedzi (jedno zdjęcie naraz, po 20 rozgrzewkach)

| Przebieg | Obciążenie przed / po | Zdjęcia | Liczba | Klient: mediana | Klient: p99 | Klient: maks. | Serwer: mediana | Serwer: p99 |
|---|---|---|---|---|---|---|---|---|
| lokalnie 1 | 9,6 / 9,6 | przepuszczone | 485 | 12,4 ms | 32,6 ms | 57,7 ms | 11,2 ms | 30,8 ms |
| lokalnie 1 | 9,6 / 9,6 | do kontrolera | 92 | 16,5 ms | 47,7 ms | 53,1 ms | 15,0 ms | 45,9 ms |
| lokalnie 2 | 9,6 / 10,7 | przepuszczone | 485 | 12,7 ms | 29,4 ms | 57,5 ms | 11,3 ms | 24,7 ms |
| lokalnie 2 | 9,6 / 10,7 | do kontrolera | 92 | 17,0 ms | 33,6 ms | 34,8 ms | 15,2 ms | 30,5 ms |
| lokalnie 3 | 12,8 / 12,9 | przepuszczone | 485 | 12,7 ms | 26,2 ms | 34,9 ms | 11,5 ms | 23,2 ms |
| lokalnie 3 | 12,8 / 12,9 | do kontrolera | 92 | 17,1 ms | 33,5 ms | 39,6 ms | 15,6 ms | 31,2 ms |
| docker 1 | 12,9 / 11,8 | przepuszczone | 485 | 20,2 ms | 83,4 ms | 117,1 ms | 17,6 ms | 70,5 ms |
| docker 1 | 12,9 / 11,8 | do kontrolera | 92 | 28,9 ms | 91,0 ms | 113,7 ms | 25,2 ms | 85,3 ms |
| docker 2 | 12,7 / 11,7 | przepuszczone | 485 | 15,6 ms | 41,4 ms | 48,8 ms | 13,5 ms | 36,4 ms |
| docker 2 | 12,7 / 11,7 | do kontrolera | 92 | 23,4 ms | 45,0 ms | 59,6 ms | 20,5 ms | 41,4 ms |
| docker 3 | 11,7 / 10,4 | przepuszczone | 485 | 16,3 ms | 48,8 ms | 68,1 ms | 14,0 ms | 44,1 ms |
| docker 3 | 11,7 / 10,4 | do kontrolera | 92 | 24,3 ms | 61,6 ms | 62,7 ms | 21,1 ms | 54,1 ms |

Wiersze „wszystkie zdjęcia” są w `tabele_c3_sortownia.md`. Płytki do kontrolera trwają dłużej o Grad-CAM i jego
PNG oraz o zapis zdjęcia na dysk. Kontener na macOS działa w maszynie wirtualnej Docker Desktop i jest wolniejszy niż
serwis uruchomiony wprost. Na Linuksie przy linii tej warstwy nie będzie, ale mini-PC może mieć słabszy procesor niż
M4. Najdłuższe pojedyncze żądanie trwało 117,1 ms.

### Tabela 3. Zgodność decyzji z oceną offline (S2) i rozmiar odpowiedzi

| Przebieg | Zdjęcia | Porównane | Niezgodne | Do kontrolera | Największa różnica P(ok) | Odpowiedź z Grad-CAM (mediana) |
|---|---|---|---|---|---|---|
| lokalnie 1-3 | po 577 | po 577 | 0 | po 92 | 0,000010 | 186 kB |
| docker 1-3 | po 577 | po 577 | 0 | po 92 | 0,000011 | 129 kB |

Odpowiedź z Grad-CAM jest w kontenerze mniejsza niż na macOS, choć obraz i mapa są te same. Prawdopodobnie Pillow na
Linuksie i na macOS kompresuje PNG inną biblioteką zlib; tego nie sprawdzałem.

### Tabela 4. Grad-CAM z ONNX wobec pytorch-grad-cam (S3)

| Zdjęcia | Korelacja: najmniejsza | Korelacja: mediana | Różnica: największa | Różnica: mediana największych | Klasy zdjęć |
|---|---|---|---|---|---|
| 30 | 1,0000 | 1,0000 | 0,0127 | 0,0056 | odchyłka odcienia 8, odprysk 7, wypaczenie 7, pęknięcie 5, plama szkliwa 3 |

### Tabela 5. Synchronizacja stacji z serwerem i Label Studio (S5)

| Warunek | Wynik |
|---|---|
| stacja przed synchronizacją: wyniki / do kontrolera / oczekujące | 2388 / 376 / 2388 |
| pierwszy przebieg: pobrane / nowe na serwerze / zdjęcia / potwierdzone | 2388 / 2388 / 376 / 2388 |
| serwer: wyniki / do kontrolera / zdjęcia | 2388 / 376 / 376 |
| zadania Label Studio: założone / w projekcie | 376 / 376 |
| Label Studio serwuje zdjęcie identyczne bajt w bajt ze zdjęciem na stacji | tak |
| stacja po synchronizacji: oczekujące | 0 |
| drugi przebieg: pobrane / nowe zadania | 0 / 0 |
| stacja nieosiągalna | `brak_polaczenia`, bez wyjątku |
| sprzątanie po teście | projekt Label Studio usunięty, katalog zdjęć stacji usunięty, baza tymczasowa |

Stacja miała 2388 wyników, bo zebrała zdjęcia ze wszystkich czterech przebiegów lokalnych (po 577 i 20 rozgrzewek),
także z pierwszego, którego czasów nie podaję. Obraz Dockera: linux/arm64, archiwum `docker save` 131 MB (po gzip
130 MB). Maszyna Dockera: 10 procesorów, 8,3 GB pamięci, kontener ograniczony do 4 procesorów.

## SQL i kod

Wszystko uruchamiam z katalogu głównego repozytorium, w kolejności tabel:

```bash
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap gradcam          # S3, tabela 4
GLAZUREX_SORTOWNIA_DANE=/tmp/c3_sortownia_stacja GLAZUREX_STACJA=pomiar-lokalnie PYTHONPATH=api \
    poetry run python -m edge.sortownia &                                                         # stacja lokalnie
for i in 1 2 3; do PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap lokalnie; done
docker build -f edge/sortownia/Dockerfile -t glazurex/sortownia:pomiar .
for i in 1 2 3; do PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap docker; done
docker compose --env-file .env -f dev/label_studio/compose.yaml up -d --wait   # Label Studio z katalogiem sortowni
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap synchronizacja   # S5, tabela 5
poetry run pytest api/tests/test_sortownia.py api/tests/test_jakosc_synchronizacja_sortowni.py api/tests/test_inngest_app.py
```

Zdjęcia do pomiaru (tabele 2-3; `c3_sortownia.zdjecia_pomiaru`): 500 zdjęć z `c3_edge.zdjecia_czasu` (losowanie
z ziarnem 2026 spośród tych niżej) i zdjęcia z `predykcje/v3_al_pula_tasma.csv` z `p_ok` < 0,05182, których nie ma
wśród tych 500.

```sql
SELECT id_zdjecia, sciezka, linia FROM metadane_zdjec
WHERE zbior = 'pula' AND strumien = 'tasma' ORDER BY id_zdjecia;
```

Decyzja i Grad-CAM na stacji (`edge/sortownia/inspekcja.py`, `versions/v4_onnx/model.py`):

```python
p, cechy = model.ocen_z_cechami(obraz)            # jeden przebieg ONNX: logity i mapa cech bn2 (1280 × 10 × 10)
decyzja = "do_kontrolera" if p[ok] < prog else "przepusc"
klasa = max(klasy != "ok", key=p)                 # Grad-CAM tylko dla do_kontrolera
mapa = relu(sum_k (W[klasa, k] / 100) * cechy[k]) # W: wagi klasyfikatora (Gemm) z grafu ONNX
mapa = (mapa - mapa.min()) / (mapa.max() + 1e-7)  # jak scale_cam_image w pytorch-grad-cam
```

Pomiar czasu (tabela 2; `edge/sortownia/pomiar.py`): `time.perf_counter()` przed wysłaniem treści i po odczytaniu
całej odpowiedzi; mediana, `np.quantile(…, 0.99)` i maksimum osobno dla `decyzja` = `przepusc` i `do_kontrolera`.

Zgodność decyzji (tabela 3; `c3_sortownia.zgodnosc`):

```python
pewne = abs(p_ok_offline - prog) > 0.0001
niezgodne = pewne & (decyzja_serwisu != np.where(p_ok_offline < prog, "do_kontrolera", "przepusc"))
```

Synchronizacja (tabela 5; `c3_sortownia.etap_synchronizacja`): `synchronizuj_stacje(adres)` i `utworz_zadania_ls()`
z `jakosc_bc/synchronizacja_sortowni.py`. Do sprawdzenia warunków służą zapytania do bazy serwera:

```sql
SELECT count(*), count(*) FILTER (WHERE decyzja = 'do_kontrolera'), count(plik_centralny)
FROM sortownia_wyniki WHERE stacja = ?;
SELECT count(*) FROM sortownia_zadania_ls WHERE stacja = ?;
```

Do tego `GET /health` stacji przed i po, lista zadań projektu Label Studio i pobranie jednego zdjęcia z Label Studio
(`/data/local-files/?d=sortownia/<stacja>/<id>.jpg`) oraz ze stacji (`/sync/plik/<id>/zdjecie`).

## Decyzje podjęte bez właściciela

- **„Zdjęcie niepewne” to płytka do kontrolera (P(ok) < próg).** Tylko te zdjęcia stacja zapisuje i serwer wysyła do
  Label Studio. To ten sam dobór co pojemnik „do decyzji”, który najlepiej sprawdził się przy szukaniu wad
  (docs/c3_koszt_danych.md). Zdjęć przepuszczonych stacja nie zapisuje, więc przepuszczonych wad nie da się
  policzyć. Dlatego w pytaniach jest próbka kontrolna.
- **Grad-CAM pokazuje najbardziej prawdopodobną wadę** (klasa ≠ `ok`), bo mapa ma pokazać kontrolerowi, gdzie szukać.
- **Zdjęcie w treści żądania, nie w formularzu (multipart).** To mniej pracy dla stacji wizyjnej i serwisu i jedna
  biblioteka mniej. Dane płytki idą w adresie (`?id_zdjecia=…&linia=…&id_partii=…`).
- **Synchronizację zaczyna serwer, nie stacja.** Funkcja Inngest działa na serwerze (`inngest_app.py`), więc to ona
  łączy się ze stacjami, gdy jest sieć. Stacja niczego nie wysyła sama i nie musi znać adresu serwera.
- **Osobny projekt Label Studio „Wady płytek: sortownia”** z tą samą konfiguracją co „Wady płytek”. Dzięki temu
  zdjęcia z linii nie mieszają się z rundami active learningu. Nakłucie szkliwa ma w predykcji odpowiedź
  `inna_wada`, bo tak odpowiada Halina.
- **Stacja używa niezatwierdzonego progu, ale to widać.** Polecenie kazało wziąć próg z `zalozenia.yaml`, więc stacja
  go używa. Każda odpowiedź ma `prog_zatwierdzony: false`, a `/health` i log startu podają stan progu. Stacja nie
  wystartuje z progiem innego modelu.
- **`/inspect` bez tokenu, `/sync/*` z tokenem** (`GLAZUREX_SORTOWNIA_TOKEN`), bo stacja wizyjna wysyła zdjęcia
  z tego samego komputera.
- **Jedno zdjęcie naraz** (blokada wokół modelu), żeby 4 wątki ONNX Runtime nie konkurowały o rdzenie.
  **Telemetria ONNX Runtime wyłączona.**
- **Nie dopisałem wiersza w `evals/porownanie.md`.** Model (`v4_onnx`) i próg (0,05182) mają już swoje wiersze, a ta
  praca nie tworzy nowej wersji modelu ani progu.
- **pytest widzi katalog główny** (`pythonpath = ["api", "."]` w `pyproject.toml`), żeby testy mogły importować
  `edge.sortownia`.

## Pytania

1. Jaki mini-PC stoi przy linii: procesor (x86_64 czy ARM), liczba rdzeni, pamięć? Od tego zależy platforma obrazu
   (README, krok 1). Pomiar czasu trzeba tam powtórzyć (README, krok 4).
2. Czy stacja ma też zapisywać i wysyłać do oceny losową próbkę przepuszczonych płytek, np. kilka na zmianę? Bez niej
   nie zmierzymy przy linii, ile wad krytycznych stacja przepuszcza. Ile ich ma być, decyduje Grzegorz Lis.
3. Jak długo trzymać wyniki i zdjęcia na stacji i na serwerze po synchronizacji?
4. Czy sieć zakładu pozwoli serwerowi łączyć się ze stacjami na porcie 8104? Jeśli nie, trzeba odwrócić kierunek:
   stacja wysyła na serwer, gdy ma sieć.
5. Do Grzegorza Lisa: czy stacja może iść na próbę przy linii obok kontrolera z niezatwierdzonym progiem, tylko po to,
   żeby zbierać zdjęcia do oceny?
