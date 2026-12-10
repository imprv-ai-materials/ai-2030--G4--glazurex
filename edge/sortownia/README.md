# Stacja wizyjna na sortowni: serwis `POST /inspect` na mini-PC przy linii

Serwis dostaje zdjęcie płytki ze stacji wizyjnej i odpowiada:
- **klasą** (dobra płytka albo jedna z wad, w tym nakłucie szkliwa jako kandydat),
- **pewnością** modelu,
- **decyzją**: `przepusc` albo `do_kontrolera`,
- **mapą Grad-CAM** (PNG), czyli gdzie model widzi wadę, tylko dla płytek do kontrolera.

Działa bez internetu i bez serwera:
- wszystkie wyniki zapisuje w lokalnej bazie SQLite;
- zdjęcia płytek do kontrolera zapisuje w lokalnym katalogu;
- serwer firmy zabiera je sam, gdy jest sieć (co 5 minut, funkcja Inngest `jakosc-synchronizacja-sortowni`), a potem
  zakłada zadania oceny w Label Studio.

> **Uwaga: progu nie zatwierdzono.** Próg P(ok) w `api/api/contexts_boundaries/jakosc_bc/zalozenia.yaml` (0,05182)
> łapie na wrześniowych zdjęciach z linii 2 i 3 tylko 102 ze 120 pęknięć i odprysków, a wymóg to 97%
> (docs/c3_prog.md). Grzegorz Lis go nie zatwierdził: każda odpowiedź ma `"prog_zatwierdzony": false`, a `/health`
> podaje stan progu. Dopóki tak jest, stacja może pracować obok kontrolera, ale jej decyzja nie może go zastąpić.

Pomiary czasu, zgodności decyzji, Grad-CAM i synchronizacji: `docs/c3_sortownia.md`.

## Co jest w obrazie

| Element | Skąd |
|---|---|
| Model | `api/api/ai/wady_model/versions/v4_onnx/` (ONNX fp32, sprawdzana suma SHA-256; docs/c3_edge.md) |
| Normalizacja zdjęcia | ta sama co w treningu: karta szarości 18% w lewym dolnym rogu, potem ImageNet (`v4_onnx/model.py`, `przygotuj`) |
| Próg P(ok) | `jakosc_bc/zalozenia.yaml`, wpis `prog_kontrolera.prog_p_ok` |
| Serwis | `edge/sortownia/*.py` (FastAPI, uvicorn, jeden proces, port 8104) |
| Biblioteki | `edge/sortownia/requirements.txt`: bez PyTorch, pandas i DuckDB |

Serwis nie wystartuje, gdy próg dotyczy innego modelu niż ten w obrazie (wpis `model` w `zalozenia.yaml` wobec
`zrodlo` w `artefakty.json`). Telemetria ONNX Runtime jest wyłączona.

## 1. Budowa obrazu (komputer z internetem i z repozytorium)

Plik `versions/v4_onnx/artefakty/model_fp32.onnx` jest poza gitem. Odtwarza go
`PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v4_onnx.eksport`; jego kopia jest też w MLflow
(eksperyment `wady`, przebieg `v4_onnx`). Z katalogu głównego repozytorium:

```bash
TAG=$(git rev-parse --short HEAD)
# mini-PC z procesorem Intel/AMD (x86_64):
docker buildx build --platform linux/amd64 -f edge/sortownia/Dockerfile -t glazurex/sortownia:$TAG --load .
# mini-PC z procesorem ARM (np. Raspberry Pi 5, Jetson): --platform linux/arm64
docker save glazurex/sortownia:$TAG | gzip > sortownia_$TAG.tar.gz
```

Kontekst budowy ogranicza `edge/sortownia/Dockerfile.dockerignore`: do obrazu trafia tylko to, czego serwis
potrzebuje, bez `data/`.

## 2. Instalacja na mini-PC przy linii (bez internetu)

Wymagania:
- Linux z Docker Engine i wtyczką `docker compose`;
- co najmniej 4 rdzenie, bo serwis liczy na 4 wątkach (`GLAZUREX_WATKI`);
- zegar synchronizowany z serwerem czasu firmy (NTP), bo wyniki mają czas przyjęcia zdjęcia.

```bash
# przenieś na mini-PC: sortownia_<TAG>.tar.gz i edge/sortownia/compose.yaml (pendrive albo scp w sieci zakładu)
gunzip -c sortownia_<TAG>.tar.gz | docker load
cat > .env <<'EOF'
WERSJA_OBRAZU=<TAG>
GLAZUREX_STACJA=sortownia-l1
GLAZUREX_SORTOWNIA_TOKEN=<ten sam sekret co na serwerze>
EOF
docker compose up -d
docker compose ps                                  # STATUS: healthy
curl -s http://localhost:8104/health               # stacja, model, próg i czy zatwierdzony, liczniki
```

Nazwa stacji (`GLAZUREX_STACJA`) może mieć tylko litery, cyfry, `-` i `_`, bo serwer tworzy z niej katalog.
`restart: unless-stopped` uruchamia serwis po restarcie komputera. Logi: `docker compose logs -f`; mają limit
5 plików po 10 MB.

## 3. Wysyłanie zdjęć ze stacji wizyjnej

Treść żądania to samo zdjęcie (JPEG albo PNG), a dane płytki idą w adresie:

```bash
curl -s -X POST --data-binary @IMG-000139.jpg -H 'Content-Type: image/jpeg' \
  'http://localhost:8104/inspect?id_zdjecia=IMG-000139&linia=3&id_partii=P-260919-L3-C'
```

Odpowiedź:

| Pole | Znaczenie |
|---|---|
| `klasa`, `pewnosc` | najbardziej prawdopodobna klasa i jej p |
| `p_ok`, `prawdopodobienstwa` | p dobrej płytki i p każdej z 7 klas |
| `decyzja` | `do_kontrolera`, gdy `p_ok < prog_p_ok`; inaczej `przepusc` |
| `prog_p_ok`, `prog_zatwierdzony` | próg z `zalozenia.yaml` i to, czy go zatwierdzono |
| `gradcam` | `null` dla `przepusc`; dla `do_kontrolera`: `klasa` (wada, której dotyczy mapa) i `png_base64` |
| `id`, `czas_ms` | numer wyniku na stacji i czas od przyjęcia żądania do gotowego wyniku (też nagłówek `X-Czas-Ms`) |

Serwis ocenia jedno zdjęcie naraz, a kolejne żądania czekają w kolejce. Opis wszystkich punktów:
http://localhost:8104/docs.

## 4. Pomiar czasu na mini-PC

Cel: najwyżej 300 ms od wysłania zdjęcia do odpowiedzi. Czasy w docs/c3_sortownia.md zmierzyliśmy na komputerze
zespołu (Apple M4), a nie na mini-PC, więc przed wdrożeniem trzeba je powtórzyć na mini-PC.

Mierz osobną instancją z osobnym wolumenem i bez tokenu w sieci serwera, żeby zdjęcia z pomiaru nie trafiły na serwer
ani do Label Studio:

```bash
docker run -d --name pomiar --network none --cpus 4 -e GLAZUREX_STACJA=pomiar \
  -v "$PWD/proba:/proba:ro" glazurex/sortownia:<TAG>       # proba/: kilkaset zdjęć z kamery stacji (JPEG)
sleep 20 && docker exec pomiar python -m edge.sortownia.pomiar --katalog /proba --ile 500
docker rm -f -v pomiar                                    # -v: usuwa też wolumen z wynikami pomiaru
```

Wynik to mediana, p99 i maksimum czasu, razem i osobno dla płytek przepuszczonych i do kontrolera (z Grad-CAM).
Gdy p99 przekracza 300 ms, sprawdź, czy kontener dostał 4 rdzenie (`docker stats`) i czy na mini-PC nie działa nic
innego. Odpowiedzi nie skrócisz przez wyłączenie Grad-CAM, bo liczy się go tylko dla płytek do kontrolera.

## 5. Synchronizacja z serwerem i Label Studio

Na serwerze (API z funkcjami Inngest, `api/api/main.py`) ustaw:

```bash
GLAZUREX_STACJE_SORTOWNI=http://sortownia-l1:8104,http://sortownia-l2:8104   # adresy stacji w sieci zakładu
GLAZUREX_SORTOWNIA_TOKEN=<ten sam sekret co na stacjach>
GLAZUREX_SORTOWNIA_ZDJECIA=/sciezka/do/sortownia_zdjecia   # domyślnie sortownia_zdjecia/ w katalogu repozytorium
```

Funkcja `jakosc-synchronizacja-sortowni` (co 5 minut albo na zdarzenie `jakosc/sortownia.synchronizuj`) robi dwie
rzeczy:
1. Zabiera ze stacji niepotwierdzone wyniki do `jakosc_operacje.duckdb` (`sortownia_wyniki`), a zdjęcia płytek do
   kontrolera i ich mapy uwagi (Grad-CAM) do katalogu centralnego. Potem potwierdza je stacji. Kontroler ogląda je
   na ekranie „Płytki do kontrolera” w panelu (`ui/app/kontroler`, docs/c3_kontroler.md).
2. Zakłada dla tych zdjęć zadania w projekcie Label Studio „Wady płytek: sortownia”. Label Studio widzi katalog
   centralny tylko do odczytu (`dev/label_studio/compose.yaml`).

Stacja bez sieci to wynik `brak_polaczenia`, a nie błąd: zabierzemy wszystko, gdy sieć wróci. Ręcznie, bez Inngest:
`PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni`. Port 8104 na mini-PC
otwórz tylko dla serwera: `/inspect` nie wymaga tokenu, bo wysyła do niego stacja wizyjna z tego samego komputera.

## 6. Zmiana progu albo modelu, aktualizacja

- **Nowy próg** (np. zatwierdzony przez Grzegorza Lisa) to nowy wpis w `zalozenia.yaml` i nowy obraz. Na czas prób
  możesz podpiąć plik z zewnątrz: w `compose.yaml` dodaj wolumen
  `./zalozenia.yaml:/app/api/api/contexts_boundaries/jakosc_bc/zalozenia.yaml:ro`.
- **Nowy model** to nowa wersja w `versions/` (ONNX z Grad-CAM jak `v4_onnx`) i nowy obraz.
- **Aktualizacja**: `docker load` nowego archiwum, zmiana `WERSJA_OBRAZU` w `.env`, potem `docker compose up -d`.
  Wolumen `dane` z wynikami zostaje.
- **Kopia danych stacji**:
  `docker run --rm -v glazurex-sortownia_dane:/dane -v "$PWD":/kopia alpine tar czf /kopia/dane.tgz -C /dane .`
  Wyniki i zdjęcia zostają na stacji także po synchronizacji. Jak długo je trzymać, ustala dział jakości.

## Uruchomienie bez Dockera (na komputerze z repozytorium)

```bash
PYTHONPATH=api poetry run python -m edge.sortownia      # http://localhost:8104/docs, dane w edge/sortownia/dane/
```

Zmienne środowiskowe opisuje `edge/sortownia/ustawienia.py`.
