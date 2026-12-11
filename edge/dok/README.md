# Moduł przy doku: liczenie palet i kartonów na żywo (`edge/dok/`)

Serwis FastAPI przy kamerze nad dokiem. Przyjmuje strumień (plik MP4 albo `rtsp://…`) i numer operacji, liczy palety
i kartony na żywo (detektor `ai/detektor_dok/versions/v4_onnx` w ONNX Runtime, licznik `doki_bc/licznik.py` v3b),
przy każdym przekroczeniu linii zapisuje klatkę dowodową, a po zamknięciu operacji tworzy kolaż, liczy jego SHA-256
i porównuje wynik z dokumentem WMS. Działa bez sieci; wyniki zabiera serwer (funkcja Inngest
`doki-synchronizacja-liczen`) do `liczenia_dok` w `glazurex.duckdb`. Raport: `docs/c4_dok_serwis.md`.

## Uruchomienie (z katalogu głównego repozytorium)

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v4_onnx.eksport   # raz: artefakty/model.onnx
GLAZUREX_MODUL_DOKU=dok-modul-1 PYTHONPATH=api poetry run python -m edge.dok      # http://localhost:8105/docs
```

Zmienne środowiskowe opisuje `ustawienia.py` (nazwa modułu, katalog danych, wątki na operację, token `/sync/*`, plik
linii doków, lokalna kopia WMS). Moduł na 2 doki z 4 rdzeniami: 2 wątki ONNX Runtime na operację (domyślnie).

## Przykłady

```bash
# operacja z pliku (dokument i linia z lokalnej kopii WMS i metadanych klipu); zamyka się po ostatniej klatce
curl -X POST localhost:8105/operacje -H 'Content-Type: application/json' \
     -d '{"nr_operacji": "OP0043293", "zrodlo": "data/wideo/klipy/KL-011.mp4"}'
curl localhost:8105/operacje/OP0043293                       # stan na żywo albo wynik
curl -o kolaz.jpg localhost:8105/operacje/OP0043293/kolaz    # kolaż po zamknięciu

# kamera na żywo: linia z żądania albo z pliku linii doków (GLAZUREX_DOK_LINIE); zamknięcie ręczne
curl -X POST localhost:8105/operacje -H 'Content-Type: application/json' \
     -d '{"nr_operacji": "OP0043293", "zrodlo": "rtsp://kamera-dok-17/strumien",
          "linia": {"x1": 192, "y1": 165, "x2": 448, "y2": 165, "kierunek_do_hali": "0,1"}}'
curl -X POST localhost:8105/operacje/OP0043293/zamknij

# ekran przy doku (ui/app/dok) korzysta z: podglądu na żywo i korekty magazyniera po zakończeniu operacji
curl -o podglad.jpg localhost:8105/operacje/OP0043293/podglad
curl -X POST localhost:8105/operacje/OP0043293/korekta -H 'Content-Type: application/json' \
     -d '{"palety": 5, "kartony": 36, "powod": "paleta_pietrowa", "kto": "MG05"}'

# pojedyncza klatka albo klip bez zapisu dowodów
curl -X POST localhost:8105/count -H 'Content-Type: image/jpeg' --data-binary @klatka.jpg
curl -X POST 'localhost:8105/count?nr_operacji=OP0043293' -H 'Content-Type: video/mp4' --data-binary @klip.mp4
```

Plik linii doków (`GLAZUREX_DOK_LINIE`, YAML; współrzędne w pikselach klatki `rozmiar`):

```yaml
17: {x1: 192, y1: 165, x2: 448, y2: 165, kierunek_do_hali: "0,1", rozmiar: [640, 360]}
```

## Dane na module

`GLAZUREX_DOK_DANE` (domyślnie `edge/dok/dane/`, poza gitem): `dok.sqlite` (liczenia i przekroczenia),
`dowody/<id liczenia>/` (klatki dowodowe, `kolaz.jpg`, przy strumieniu na żywo też `nagranie.mp4`),
`dogrywanie/<id korekty>/` (paczka do dogrywania danych: `klip.mp4`, surowe `klatki/`, ramki modelu w YOLO
w `etykiety_modelu/`, `opis.json`; `korekty.py`). Pliki zostają na module także po synchronizacji. Serwer zabiera
korekty i paczki przez `/sync/korekty` i `/sync/paczka/{id}/{plik}` (`doki_bc/dogrywanie.py`).

## Czego jeszcze nie ma

- Obrazu Dockera (jak `edge/sortownia/`) i instalacji na module bez internetu.
- Próby z prawdziwą kamerą RTSP: strumień na żywo sprawdziłem przez HTTP (MPEG-TS z `ffmpeg -re`), który moduł czyta
  tym samym dekoderem FFmpeg; serwera RTSP na komputerze zespołu nie ma.
