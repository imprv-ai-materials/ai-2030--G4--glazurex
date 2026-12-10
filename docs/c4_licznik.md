# C4: Licznik palet i kartonów ze śledzeniem i linią liczącą (v3a, v3b)

Data raportu: 2026-12-10 · Wersja: Liczenie palet v3a (unikalne identyfikatory ByteTrack) i v3b (linia licząca), obie
na detektorze v2c (`v2c_grupowy`) · Stan danych: eksport z 2026-09-30

## Wnioski

Licznik, który śledzi każdą paletę i każdy karton przez kolejne klatki i liczy je raz, gdy przejadą próg bramy (v3b),
na 40 klipach walidacyjnych myli się średnio o 0,15 palety i 0,10 kartonu na klip. Dokładną liczbę palet daje
w 35 klipach, a kartonów w 37. To kilkanaście razy mniej niż najlepszy naiwny licznik z docs/c4_liczenie.md
(2,19 palety; T1 nie obalił) i mniej niż samo liczenie identyfikatorów bez linii (v3a: 1,60 palety; T3 nie obalił).
W paletach licznik nie jest gorszy od dokumentu WMS (0,15 wobec 0,25; T2 nie obalił), a we wszystkich 4 klipach,
w których dokument WMS podaje złą liczbę palet, licznik jest bliżej liczenia ręcznego (T4 nie obalił). W kartonach
dokument WMS na tych klipach się nie myli, a licznik gubi 4 kartony w 3 klipach (T2 obalił). Dla Glazurexu znaczy to
tyle: nagranie z licznikiem v3b może być niezależnym świadkiem w sporach o palety z przewoźnikami. Zanim stanie się
podstawą decyzji, potrzebna jest jednorazowa ocena na 160 klipach testowych i zgoda kierownika centrum
dystrybucyjnego.

## Tabele

Wszystkie liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_licznik.py` (sekcja „SQL i kod”), zapisane
w `wyniki_c4_licznik.json` i `tabele_c4_licznik.md` obok. Te same liczby są w MLflow (eksperyment `detektor_dok`,
przebieg `v2c_grupowy`, metryki `licznik/…`, tagi `sprawdzian/T0`…`T5`).

### 1. Jak liczy licznik

Licznik to `api/api/contexts_boundaries/doki_bc/licznik.py`. Na każdej klatce klipu:

1. **Detektor** (tu v2c, przez kontrakt `base.Detektor`, więc wersję można podmienić) zwraca ramki palet i kartonów
   z pewnością od 0,1.
2. **ByteTrack** łączy ramki z kolejnych klatek w tory, osobno dla palet i kartonów. Każdy tor dostaje identyfikator
   (na nagraniach: P3 to trzecia paleta, K12 dwunasty karton). ByteTrack pochodzi z pakietu `trackers` Roboflow,
   bo od `supervision` 0.32 nie ma go już w `supervision`. `supervision` służy do ramek, etykiet i śladów na nagraniach.
3. **v3a, unikalne identyfikatory**: liczba torów klasy w klipie.
4. **v3b, linia licząca**: przejazd liczy się wtedy, gdy przez linię z `klipy_metadane` (próg bramy, `linia_x1…y2`)
   przejdzie punkt obiektu na posadzce, czyli środek dolnej krawędzi ramki. Przejście obok bramy, poza odcinkiem
   linii, się nie liczy. Kierunek „do hali” to `kierunek_do_hali`. Saldo: przy przyjęciu (PZ) +1 za przejazd do hali
   i −1 za przejazd do naczepy, przy wydaniu (WZ) odwrotnie. Obiekt, który przejedzie tam i z powrotem, wnosi 0.
   Tor liczy się dopiero od minimalnej długości (`min_dlugosc_toru`, w klatkach z ramką), żeby chwilowe fałszywe
   ramki nie dawały przejazdów.

Licznik w klatce `n` korzysta tylko z klatek do `n`, więc ten sam kod może liczyć na bieżąco przy kamerze.

Ustawienia wybrałem przed pierwszym uruchomieniem na klipach i nie zmieniałem ich po obejrzeniu wyników:

| Parametr | Wartość | Skąd |
|---|---|---|
| próg pewności ramek podawanych do ByteTrack | 0,1 | niższe ramki ByteTrack wykorzystuje w drugim etapie dopasowania |
| minimalna długość toru (v3b) | 5 klatek (1/3 s przy 15 fps) | wybór przed oceną; inne długości tylko w tabeli 4 |
| ByteTrack: bufor zgubionego toru, próg nowego toru, kolejne klatki do potwierdzenia, minimalne IoU, próg pewnej ramki | 30 klatek przy 30 fps (1 s), 0,7, 2, 0,1, 0,6 | wartości domyślne `trackers` 2.7.1 |
| detektor | v2c, NMS z IoU 0,5 | ustawienia domyślne `DetektorYolo.wykryj` |

### 2. Błędy na 40 klipach walidacyjnych

Prawda to liczby palet i kartonów policzone ręcznie z nagrań (`klipy_walidacja_gt.parquet`, KL-001 do KL-040). Detektor
tych klipów nie widział przy uczeniu. Prawdy testowej (160 klipów) nie otwierałem. MAE to średni błąd bezwzględny
w sztukach na klip, MAPE średni błąd względny (kartony bez 2 klipów z zerową prawdą).

| Klasa | Licznik | MAE (szt.) | MAPE | Średni błąd ze znakiem | Klipy dokładnie (z 40) |
|---|---|---|---|---|---|
| paleta | v3a: unikalne id ByteTrack | 1,60 | 15,9% | +1,60 | 19 |
| paleta | **v3b: linia licząca** | **0,15** | **1,7%** | −0,10 | **35** |
| paleta | suma ramek / k (najlepszy naiwny, docs/c4_liczenie.md) | 2,19 | 16,9% | −0,18 | – |
| paleta | dokument WMS | 0,25 | 5,0% | 0,00 | – |
| paleta | wpisane przez magazyniera | 0,12 | 2,9% | +0,03 | – |
| paleta | stała bez nagrania | 7,38 | 73,8% | −1,43 | – |
| karton | v3a: unikalne id ByteTrack | 3,83 | 28,4% | +3,83 | 23 |
| karton | **v3b: linia licząca** | **0,10** | **0,4%** | −0,10 | **37** |
| karton | suma ramek / k (najlepszy naiwny) | 5,06 | 44,6% | +3,28 | – |
| karton | dokument WMS | 0,00 | 0,0% | 0,00 | – |
| karton | wpisane przez magazyniera | 0,05 | 0,3% | −0,05 | – |
| karton | stała bez nagrania | 8,28 | 71,8% | −2,52 | – |

v3a zawsze zawyża (średni błąd ze znakiem +1,60 palety, +3,83 kartonu), bo zerwany tor dostaje nowy identyfikator,
a tor ma też obiekt, który był w kadrze, ale nie przejechał przez bramę. v3b raczej zaniża (−0,10), bo obiekt
zasłonięty akurat na progu przejeżdża bez przejazdu.

Kierunki przejazdów v3b, zsumowane po 40 klipach:

| Klasa | Przejazdy zgodne z operacją (PZ do hali, WZ do naczepy) | Przejazdy przeciwne | Prawda razem |
|---|---|---|---|
| paleta | 554 | 1 | 557 |
| karton | 697 | 0 | 701 |

Błędy v3b według klipów (pełna tabela 40 klipów: `tabele_c4_licznik.md`, sekcja „Klipy po kolei”):

| Klip | Typ | Oświetlenie | Palety: prawda | v3b | Kartony: prawda | v3b |
|---|---|---|---|---|---|---|
| KL-003 | WZ | noc | 12 | 11 | 9 | 9 |
| KL-013 | WZ | noc | 5 | 6 | 11 | 11 |
| KL-014 | PZ | dzień | 8 | 8 | 35 | 34 |
| KL-016 | PZ | noc | 4 | 3 | 10 | 10 |
| KL-018 | PZ | pod słońce | 22 | 20 | 26 | 25 |
| KL-027 | PZ | noc | 15 | 15 | 22 | 20 |
| KL-037 | PZ | dzień | 21 | 20 | 32 | 32 |

W pozostałych 33 klipach obie liczby są dokładne. W KL-013 (wydanie, noc) licznik ma jedną paletę za dużo. Na
nagraniu `docs/video/c4_licznik_KL-013.mp4` widać, skąd: ok. klatek 227-236 detektor rysuje ramkę palety na ciemnym
progu bramy, gdzie na nagraniu nie widać palety, a jej punkt na posadzce przecina linię. To obserwacja z jednego
nagrania, niesprawdzona na innych klipach.

### 3. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w nagłówku `c4_licznik.py` przed pierwszym uruchomieniem. Przedziały
95% różnicy MAE z bootstrapu po klipach (2 000 losowań, ziarno 2026).

| Sprawdzian | Hipoteza | Klasa | Wynik | Próg obalenia | Werdykt |
|---|---|---|---|---|---|
| T0 | ocena z zapisanych ramek daje to samo co licznik na żywo (detektor przez kontrakt, klatka po klatce) | obie | na 3 klipach pokazowych unikalne id i saldo obu klas identyczne (tabela 5) | którakolwiek liczba inna | nie obalił |
| T1 | v3b liczy lepiej niż najlepszy naiwny licznik (suma / k) | paleta | MAE v3b − MAE sumy / k: −2,04 (od −2,67 do −1,49) | różnica ≥ 0 | nie obalił |
| T1 | jw. | karton | −4,96 (od −6,84 do −3,11) | różnica ≥ 0 | nie obalił |
| T2 | v3b liczy nie gorzej niż dokument WMS | paleta | MAE v3b − MAE dokumentu: −0,10 (od −0,40 do 0,15) | różnica > 0 | nie obalił |
| T2 | jw. | karton | +0,10 (od 0,00 do 0,23) | różnica > 0 | obalił |
| T3 | linia pomaga wobec samych identyfikatorów | paleta | MAE v3b − MAE v3a: −1,45 (od −2,27 do −0,75) | różnica ≥ 0 | nie obalił |
| T3 | jw. | karton | −3,73 (od −5,53 do −1,85) | różnica ≥ 0 | nie obalił |
| T4 | tam, gdzie dokument WMS myli się w paletach, v3b jest bliżej prawdy | paleta | v3b bliżej w 4 z 4 klipów (tabela 6) | mniej niż 3 z 4 | nie obalił |
| T5 | werdykty T1-T3 nie zależą od NMS detektora | obie | przy NMS 0,8 żaden z 6 werdyktów się nie zmienia (tabela 7) | którykolwiek inny | nie obalił |

T2 dla palet nie obalił, ale nie dowodzi też, że licznik jest lepszy od dokumentu: przedział różnicy (od −0,40 do 0,15)
obejmuje zero. Na 40 klipach licznik i dokument mylą się w paletach podobnie rzadko, ale w innych klipach.

### 4. Wrażliwość na minimalną długość toru

Tylko do wglądu: wybór (5 klatek) zrobiłem przed oceną i go nie zmieniam. Wybieranie długości na tych samych 40 klipach
zawyżyłoby wynik.

| Min. długość toru (klatki) | Palety: MAE / klipy dokładnie | Kartony: MAE / klipy dokładnie |
|---|---|---|
| 1 | 0,15 / 35 | 0,10 / 37 |
| 2 | 0,15 / 35 | 0,10 / 37 |
| 3 | 0,15 / 35 | 0,10 / 37 |
| 5 (wybrana) | 0,15 / 35 | 0,10 / 37 |
| 8 | 0,12 / 36 | 0,10 / 37 |
| 10 | 0,12 / 36 | 0,10 / 37 |
| 15 | 0,10 / 37 | 0,12 / 36 |
| 20 | 0,10 / 37 | 0,12 / 36 |
| 30 | 0,60 / 23 | 0,72 / 31 |

Od 1 do 20 klatek wynik prawie się nie zmienia. Przy 30 klatkach (2 s) licznik zaczyna gubić obiekty, które są
w kadrze krótko.

### 5. Nagrania pokazowe (T0)

Trzy klipy wybrane przed uruchomieniem licznika: krótkie, w różnych warunkach, dwa z niezgodnością dokumentu WMS
z liczeniem ręcznym (tabela 5 w docs/c4_liczenie.md). Licznik liczył je na żywo: detektor przez kontrakt, klatka po
klatce, z zapisem nagrania. Na nagraniu: ramki palet (niebieskie, P…) i kartonów (pomarańczowe, K…) z identyfikatorem
toru, ślad punktu na posadzce, linia licząca ze strzałką „do hali” (zielona w klatce, w której licznik zaliczył
przejazd), u góry liczniki v3a i v3b na bieżąco oraz prawda i liczby z WMS. Nagrania mają format H.264, 640 × 360,
15 fps.

| Nagranie | Operacja | Klasa | Prawda | v3a na żywo / z zapisu | v3b na żywo / z zapisu | Dokument WMS |
|---|---|---|---|---|---|---|
| [`docs/video/c4_licznik_KL-011.mp4`](video/c4_licznik_KL-011.mp4) | PZ, dzień | paleta | 4 | 4 / 4 | 4 / 4 | 7 |
| | | karton | 36 | 36 / 36 | 36 / 36 | 36 |
| [`docs/video/c4_licznik_KL-013.mp4`](video/c4_licznik_KL-013.mp4) | WZ, noc | paleta | 5 | 9 / 9 | 6 / 6 | 3 |
| | | karton | 11 | 16 / 16 | 11 / 11 | 11 |
| [`docs/video/c4_licznik_KL-025.mp4`](video/c4_licznik_KL-025.mp4) | WZ, mokra posadzka | paleta | 5 | 5 / 5 | 5 / 5 | 5 |
| | | karton | 15 | 15 / 15 | 15 / 15 | 15 |

### 6. Klipy, w których dokument WMS myli się w paletach (T4)

| Klip | Prawda | Dokument WMS | Wpisane | v3a | v3b |
|---|---|---|---|---|---|
| KL-011 | 4 | 7 | 7 | 4 | 4 |
| KL-013 | 5 | 3 | 3 | 9 | 6 |
| KL-015 | 5 | 2 | 5 | 5 | 5 |
| KL-036 | 8 | 10 | 8 | 8 | 8 |

### 7. Ten sam licznik na ramkach z NMS 0,8 (T5)

| Klasa | Licznik | MAE (szt.) | MAPE | Klipy dokładnie |
|---|---|---|---|---|
| paleta | v3a | 2,50 | 23,3% | 18 |
| paleta | v3b | 0,15 | 1,3% | 34 |
| karton | v3a | 4,97 | 34,6% | 7 |
| karton | v3b | 0,28 | 1,5% | 31 |

Przy NMS 0,8 (z propozycji progów w `doki_bc/zalozenia.yaml`) v3b w kartonach jest gorszy niż przy 0,5 (0,28 wobec
0,10), a sumarycznie liczy o 5 kartonów za dużo (706 przejazdów zgodnych z operacją przy 701 w prawdzie; tabela
w `tabele_c4_licznik.md`). Przy liczeniu przejazdów lepsze jest więc domyślne NMS 0,5, wbrew wnioskowi z klatek
w docs/c4_detektor_v2d.md (tam 0,7-0,8). To obserwacja z walidacji, niesprawdzona na teście.

## SQL i kod

Z katalogu głównego repozytorium. Licznik czyta ramki detektora z każdej klatki zapisane przez `c4_liczenie.py`
(`data_work/liczenie/v2c_grupowy/nms_iou_0.50/` i `nms_iou_0.80/`), więc najpierw trzeba uruchomić tamten skrypt.

```bash
# ramki detektora v2c z każdej klatki 40 klipów (raz, ok. 8 min na MPS)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_liczenie
# tabele 1-7, nagrania docs/video/c4_licznik_KL-011/013/025.mp4 (wyniki_c4_licznik.json, tabele_c4_licznik.md)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik
# licznik na jednym klipie (na żywo, przez kontrakt detektora), opcjonalnie z nagraniem
PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-011 --wersja v2c_grupowy \
    --min-dlugosc-toru 5 --wideo docs/video/c4_licznik_KL-011.mp4
# testy licznika na sztucznych ramkach (kierunek, saldo PZ/WZ, drganie na linii, przejazd obok bramy, długość toru)
poetry run pytest api/tests/test_doki_licznik.py
# MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v2c_grupowy
```

Najważniejsze fragmenty:

- `doki_bc/licznik.py`, `Licznik.krok`: ramki klatki → `sv.Detections` na klasę → `ByteTrackTracker.update` → punkt
  na posadzce (`sv.Position.BOTTOM_CENTER`) dopisany do toru (`Tor.dodaj`).
- `Linia.strona` i `Linia.przeciecie_na_odcinku`: strona linii to znak odległości punktu od prostej wzdłuż normalnej
  skierowanej do hali. Przejazd to zmiana znaku między kolejnymi ramkami toru, jeśli punkt przecięcia leży na odcinku
  linii.
- `Licznik.stan`: v3a = liczba torów, v3b = suma przejazdów netto torów o długości ≥ `min_dlugosc_toru`
  (każdy tor −1, 0 albo +1), przemnożona przez +1 dla PZ i −1 dla WZ.
- `evals/c4_licznik.py`: `policz_walidacje` (licznik na zapisanych ramkach), `ocen` (błędy, T1-T3, tabela 4,
  kierunki), `t4`, `t0` (licznik na żywo i nagrania), linie bazowe z `c4_liczenie.py` (`bledy`, `bootstrap_mae`,
  `stala_bez_klipu`, `suma_skalowana`).

Prawda i liczby WMS dla klipów z tabel 2, 5 i 6 wprost z Parquetów (DuckDB):

```sql
SELECT g.id_klipu, m.typ, m.oswietlenie, g.palety_gt, m.palety_wg_dokumentu, m.palety_wpisane,
       g.kartony_gt, m.kartony_wg_dokumentu, m.kartony_wpisane
FROM 'data/wideo/klipy_walidacja_gt.parquet' g
JOIN 'data/wideo/klipy_metadane.parquet' m USING (id_klipu)
ORDER BY g.id_klipu;
```
