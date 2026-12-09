# C3: Na co patrzy model wad płytek: Grad-CAM v1 i v2 na zdjęciach wad z test_B

Data raportu: 2026-12-09 · Wersje: Wady płytek v1 (`api/api/ai/wady_model/versions/v1_transfer`) i v2
(`versions/v2_augmentacja`), obie z drugim przebiegiem uczenia (ziarno 1); modele bez zmian, opis ich uwagi, a nie
nowa wersja · Zbiór: 300 zdjęć wad z test_B (linie 2 i 3, wrzesień 2026) · Stan danych: eksport z 2026-09-30

## Wnioski

Na zdjęciach wad z linii 2 i 3 v1 kieruje poza płytkę (na taśmę, kartę szarości i krawędź kadru) 41,6% swojej uwagi,
czyli nie mniej niż model, który patrzyłby po równo na cały kadr (39,1%; G0 obalił „v1 patrzy bardziej na płytkę niż
na tło”), a v2 tylko 24,5% (G0 nie obalił). Przewaga v1 nad v2 w patrzeniu na tło (17,0 pp) przeszła wszystkie sprawdziany:
utrzymuje się w drugim przebiegu uczenia (9,1 pp), przy mapie dla prawdziwej klasy wady (7,5 pp) i daleko od krawędzi
płytki, gdzie mapa nie może się „rozlać” z wady (7,0 pp), a mapy opisują wyuczony model, a nie samą sieć (G5: brak
korelacji z mapami sieci o losowych wagach). Najwięcej poza płytkę v1 patrzy wtedy, gdy przepuszcza wadę jako dobrą
płytkę, co robi z 191 z 300 wad: 51,1% uwagi poza płytką wobec 24,8%, gdy nazywa ją wadą (G6 nie obalił); v2 też
patrzy wtedy nieco bardziej na tło (27,5% wobec 21,9%), ale różnica jest dużo mniejsza (5,6 pp wobec 26,3 pp). Przy
pęknięciach i plamach szkliwa v2 kieruje poza płytkę 11,5% uwagi wobec 29,5% i 28,7% w v1, a przy odpryskach obie
wersje mają poza maską prawie połowę uwagi (48,5% i 45,0%), bo odprysk leży na krawędzi płytki. Dla Glazurexu to drugie, niezależne od wyników na zbiorach
potwierdzenie diagnozy z docs/c3_skrot.md: v1 decyduje „dobra płytka” na podstawie tła, a v2 dzięki podmianie taśmy
w uczeniu patrzy na płytkę. Decyzji o wdrożeniu to nie zmienia (`current.yaml` zostaje `null`), bo v2 nadal przepuszcza
141 z 300 wad z linii 2 i 3.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_gradcam.py` (ścieżki niżej względem `api/api/ai/wady_model/evals/`).
Udziały każdego zdjęcia, modelu i mapy: `udzialy_c3_gradcam.csv` (2 700 wierszy: 300 zdjęć × 8 map i mapa
równomierna), wyniki i sprawdziany: `wyniki_c3_gradcam.json`, tabele w tej samej postaci co niżej:
`tabele_c3_gradcam.md`, rysunek: `docs/img/c3_gradcam_pary.jpg`. Tabele i plik wyników powstają z samego pliku
udziałów, bez zdjęć.

**Jak liczę.** **Mapa Grad-CAM** (biblioteka pytorch-grad-cam 1.5.7, klasa `GradCAM`) pokazuje, które miejsca zdjęcia
podniosły wynik wybranej klasy. Liczę ją z ostatniej warstwy cech EfficientNet-B0 (`bn2`): sieć widzi tam zdjęcie jako
10 × 10 pól po 32 × 32 px, więc mapa jest zgrubna i przy krawędzi płytki może wychodzić na taśmę. Biblioteka skaluje
mapę do 0-1 i powiększa do 320 × 320. Główna mapa jest dla **klasy przewidzianej**, czyli tej, którą model wybrał (dla
przepuszczonej wady to klasa `ok`); dla sprawdzianu G3 także dla **klasy prawdziwej** z etykiety. Wejście sieci jak przy
ocenie wersji: v1 dostaje zdjęcie po normalizacji ImageNet, v2 najpierw po normalizacji kartą szarości. **Maska płytki**
to czworokąt z `ai/wady_model/maska.py` (ten sam algorytm co w docs/c3_skrot.md, S3), liczony na zdjęciu przed
normalizacją, ten sam dla obu wersji. **Udział poza maską** to suma mapy poza maską podzielona przez sumę całej mapy.
**Dalej niż 32 px od płytki**: to samo dla pikseli oddalonych od maski o więcej niż jedno pole mapy. **Strefa karty**:
róg 36 × 35 px z kartą szarości (`maska.STREFA_KARTY`). **Mapa równomierna** daje udział równy odsetkowi powierzchni
kadru: tyle uwagi poza płytką miałby model, który patrzy wszędzie po równo. **Bootstrap**: 1000 losowań zdjęć ze
zwracaniem, ziarno 2026; w parach te same losowania dla obu modeli. Wszystko na CPU.

**Jak użyłem zbiorów testowych.** Test_B otworzyłem raz, w jednym przebiegu `--zbior test_B`, po próbie całego kodu na
pierwszych 40 zdjęciach wad walidacji (`--proba --ile 40`, wyniki w katalogu tymczasowym). Wersje zostały ocenione na
test_B wcześniej (`porownanie.py`); tu ich nie oceniam ponownie i niczego nie stroję: przebieg sprawdza tylko, że
klasa przewidziana w przebiegu Grad-CAM jest ta sama co w przewidywaniach zapisanych przy jedynej ocenie (K0, 300 z 300
dla każdego modelu). Rysunek powstał w tym samym przebiegu.

### Tabela 1. Sprawdziany

G0-G6 zapisałem w opisie `c3_gradcam.py` przed próbą na walidacji i przed przebiegiem na test_B. Znałem wtedy tylko
wstępny wynik biblioteki na 48 zdjęciach wad walidacji (udział poza maską: v1 0,292, v2 0,196, powierzchnia 0,404).
Werdykty liczy kod (`sprawdziany` w `wyniki_c3_gradcam.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| G0 v1 | v1 patrzy bardziej na płytkę niż mapa równomierna | powierzchnia poza maską − udział mapy v1 poza maską, klasa przewidziana, bootstrap par | w > 5% losowań różnica ≤ 0 | 39,1% wobec 41,6%: −2,5 pp (95%: −5,1 – 0,4); 95,7% losowań ≤ 0 | obalił |
| G0 v2 | v2 patrzy bardziej na płytkę niż mapa równomierna | jak G0 v1 dla v2 | jak G0 v1 | 39,1% wobec 24,5%: 14,5 pp (95%: 12,1 – 16,9); 0,0% losowań ≤ 0 | nie obalił |
| G1 | v1 kieruje poza płytkę większą część uwagi niż v2 | udział poza maską v1 − v2, klasa przewidziana, ziarno 0, bootstrap par | w > 5% losowań różnica ≤ 0 | 41,6% wobec 24,5%: 17,0 pp (95%: 14,9 – 19,3); 0,0% losowań ≤ 0 | nie obalił |
| G2 | G1 nie zależy od ziarna uczenia | jak G1 dla przebiegów z ziarnem 1 | jak G1 | 32,8% wobec 23,8%: 9,1 pp (95%: 7,1 – 11,2); 0,0% losowań ≤ 0 | nie obalił |
| G3 | G1 nie zależy od wyboru klasy mapy | jak G1 dla map klasy prawdziwej | jak G1 | 29,8% wobec 22,3%: 7,5 pp (95%: 5,9 – 9,0); 0,0% losowań ≤ 0 | nie obalił |
| G4 | G1 nie bierze się z rozlania mapy przy krawędzi płytki | jak G1 dla udziału dalej niż 32 px od płytki | jak G1 | 13,5% wobec 6,4%: 7,0 pp (95%: 5,8 – 8,3); 0,0% losowań ≤ 0 | nie obalił |
| G5 | Mapy opisują wyuczony model, a nie samą sieć i zdjęcie (sprawdzian losowych wag) | korelacja Spearmana pól 10 × 10: mapa modelu wobec mapy tej samej sieci z losowymi wagami, ta sama klasa | mediana > 0,5 dla v1 albo v2 | v1: mediana −0,07 (kwartyle −0,24 – 0,13); v2: 0,07 (−0,11 – 0,29; 9 map sieci losowej z samych zer pominięte) | nie obalił |
| G6 v1 | Gdy v1 przepuszcza wadę jako `ok`, patrzy poza płytkę bardziej niż wtedy, gdy nazywa ją wadą | udział poza maską w obu grupach, bootstrap osobno w każdej grupie | w > 5% losowań różnica ≤ 0 | 191 i 109 zdjęć; 51,1% wobec 24,8%: 26,3 pp (95%: 21,5 – 30,9); 0,0% losowań ≤ 0 | nie obalił |
| G6 v2 | to samo dla v2 | jak G6 v1 | jak G6 v1 | 141 i 159 zdjęć; 27,5% wobec 21,9%: 5,6 pp (95%: 1,5 – 9,4); 0,4% losowań ≤ 0 | nie obalił |
| K0 | Przebieg Grad-CAM liczy te same modele co ocena wersji | klasa przewidziana wobec `predykcje/<model>_test_B.csv` | jakakolwiek różnica (skrypt przerywa) | 300 z 300 dla każdego z czterech modeli (tabela 5) | nie obalił |
| – | Przy decyzji „ok” model czyta światło z karty szarości | brak sprawdzianu (tabela 4 to tylko opis) | – | strefa karty: v1 7,0%, v2 6,3% uwagi przy przepuszczonych wadach; karta zajmuje 1,2% kadru | niesprawdzony |

Co znaczą te sprawdziany razem:
- **G1 miesza miejsce uwagi z decyzją.** v1 częściej niż v2 wybiera `ok` (191 wobec 141 z 300 wad), a mapy klasy `ok`
  leżą bardziej na tle (tabela 4). Dlatego G3 liczy mapy dla tej samej klasy w obu wersjach: różnica spada z 17,0 do
  7,5 pp, ale zostaje. Także G6 porównuje mapy różnych klas (`ok` wobec wady), więc mówi o decyzji razem z mapą tej
  decyzji, a nie o samym miejscu uwagi.
- **Wielkość różnicy zależy od przebiegu uczenia v1.** v1 z ziarnem 1 patrzy poza płytkę w 32,8%, mniej niż v1
  z ziarnem 0 (41,6%) i mniej niż powierzchnia tła (39,1%); G0 sprawdzałem tylko dla wersji z ziarnem 0. Kierunek
  różnicy v1 − v2 jest ten sam w obu przebiegach (G2).
- **G5 nie obalił**, więc mapy nie są obrazem samej architektury: sieć z losowymi wagami patrzy w zupełnie inne miejsca
  (mediana korelacji bliska 0). Sieć losowa kieruje poza maskę 34,0% i 35,9% uwagi (tabela 2), mniej niż v1.

### Tabela 2. Średnie udziały mapy na 300 zdjęciach wad z test_B

W nawiasach przedział 95% z bootstrapu po zdjęciach. Strefa karty bez przedziału.

| Model | Mapa | Zdjęcia | Poza maską płytki | Dalej niż 32 px od płytki | Strefa karty szarości |
|---|---|---|---|---|---|
| mapa równomierna (powierzchnia kadru) | – | 300 | 39,1% (38,1%–40,1%) | 14,7% (13,5%–15,9%) | 1,2% |
| v1 (`v1_transfer`) | klasa przewidziana | 300 | 41,6% (38,9%–43,9%) | 13,5% (12,0%–15,1%) | 4,8% |
| v2 (`v2_augmentacja`) | klasa przewidziana | 300 | 24,5% (22,6%–26,6%) | 6,4% (5,7%–7,2%) | 3,3% |
| v1 (`v1_transfer`) | klasa prawdziwa | 300 | 29,8% (27,5%–32,0%) | 8,3% (7,1%–9,5%) | 1,9% |
| v2 (`v2_augmentacja`) | klasa prawdziwa | 300 | 22,3% (20,3%–24,5%) | 4,6% (4,0%–5,3%) | 1,1% |
| v1, ziarno 1 | klasa przewidziana | 300 | 32,8% (30,7%–35,0%) | 11,9% (10,5%–13,3%) | 4,0% |
| v2, ziarno 1 | klasa przewidziana | 300 | 23,8% (22,0%–25,7%) | 6,5% (5,8%–7,2%) | 2,5% |
| v1 (`v1_transfer`) | ta sama sieć z losowymi wagami | 300 | 34,0% (31,7%–36,4%) | 13,4% (11,4%–15,6%) | 0,7% |
| v2 (`v2_augmentacja`) | ta sama sieć z losowymi wagami | 291 | 35,9% (33,2%–39,2%) | 15,3% (12,7%–18,3%) | 0,6% |

Sieć z losowymi wagami z wejściem v2 dała 9 map z samych zer (udział nieokreślony), stąd 291 zdjęć.

### Tabela 3. Według klasy wady (klasa przewidziana, ziarno 0)

| Klasa | Zdjęcia | Powierzchnia poza maską | v1: poza maską | v2: poza maską | v1: dalej niż 32 px | v2: dalej niż 32 px | v1: nazwane wadą | v2: nazwane wadą |
|---|---|---|---|---|---|---|---|---|
| pęknięcie | 60 | 39,2% | 29,5% | 11,5% | 7,6% | 1,8% | 55,0% | 80,0% |
| odprysk | 60 | 40,5% | 48,5% | 45,0% | 11,3% | 8,0% | 73,3% | 90,0% |
| plama szkliwa | 60 | 39,0% | 28,7% | 11,5% | 11,0% | 3,4% | 50,0% | 73,3% |
| odchyłka odcienia | 60 | 37,7% | 49,5% | 27,5% | 18,9% | 10,5% | 3,3% | 5,0% |
| wypaczenie | 60 | 39,0% | 51,8% | 27,2% | 18,7% | 8,6% | 0,0% | 16,7% |

Odprysk leży na krawędzi płytki, więc mapa obu wersji wychodzi tam na taśmę; po odjęciu pasa 32 px przy płytce zostaje
11,3% i 8,0%. Odchyłki odcienia i wypaczenia obie wersje prawie nie rozpoznają (kolumny „nazwane wadą”), więc ich mapy
to w większości mapy klasy `ok`. Tabela jest opisem: osobnych sprawdzianów w klasach nie robiłem.

### Tabela 4. Według decyzji modelu (klasa przewidziana, ziarno 0; sprawdzian G6)

| Model | Wada | Zdjęcia | Poza maską | Dalej niż 32 px | Strefa karty |
|---|---|---|---|---|---|
| v1 (`v1_transfer`) | przepuszczona jako ok | 191 | 51,1% | 18,7% | 7,0% |
| v1 (`v1_transfer`) | nazwana wadą | 109 | 24,8% | 4,4% | 1,0% |
| v2 (`v2_augmentacja`) | przepuszczona jako ok | 141 | 27,5% | 9,5% | 6,3% |
| v2 (`v2_augmentacja`) | nazwana wadą | 159 | 21,9% | 3,8% | 0,6% |

Przy przepuszczonych wadach obie wersje kierują na róg z kartą szarości 6-7% uwagi, choć karta zajmuje 1,2% kadru
(tabela 2, mapa równomierna). To obserwacja bez sprawdzianu (tabela 1, ostatni wiersz): v2 dostaje zdjęcie, na którym
karta zawsze ma tę samą szarość, więc nie można z tego wnioskować, że czyta z niej światło.

### Tabela 5. Kontrole techniczne

| Kontrola | Wynik |
|---|---|
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v1_transfer_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v2_augmentacja_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v1_transfer_ziarno_1_test_B.csv | 300 z 300 (100,0%) |
| K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/v2_augmentacja_ziarno_1_test_B.csv | 300 z 300 (100,0%) |
| maska płytki to czworokąt | 296 z 300 (98,7%) |
| mapy z samych zer (udział nieokreślony), wszystkie warianty | 9 |
| mapy bez pola zerowego (skalowanie 0-1 biblioteki odejmuje minimum), wszystkie warianty | 2 |
| największa różnica udziału poza maską: mapa biblioteki wobec pól bez skalowania 0-1 | 0,0025 |

Wszystkie mapy z samych zer i bez pola zerowego pochodzą z sieci z losowymi wagami; mapy wyuczonych modeli takich nie
mają (`wyniki_c3_gradcam.json`, klucz `srednie`). Skalowanie mapy przez bibliotekę zmienia udział najwyżej o 0,0025,
więc wyniki nie zależą od niego. Cztery zdjęcia z maską bez czworokąta zostały w obliczeniach (maska to wtedy
największy wielokąt).

### Tabela 6. Zdjęcia na rysunku 1

Zdjęcia losowane w każdej klasie (3 pęknięcia, 3 odpryski, po 2 z pozostałych klas, ziarno 2026), bez wybierania
przykładów pod tezę.

| Zdjęcie | Klasa | Linia | v1: klasa | v1: poza maską | v2: klasa | v2: poza maską |
|---|---|---|---|---|---|---|
| IMG-002149 | pęknięcie | 2 | pęknięcie | 3,4% | pęknięcie | 2,6% |
| IMG-002783 | pęknięcie | 3 | ok | 55,9% | pęknięcie | 47,8% |
| IMG-007617 | pęknięcie | 3 | ok | 52,3% | ok | 9,4% |
| IMG-002052 | odprysk | 2 | ok | 46,7% | odprysk | 38,6% |
| IMG-002493 | odprysk | 3 | pęknięcie | 47,3% | odprysk | 51,0% |
| IMG-007712 | odprysk | 3 | odprysk | 47,1% | odprysk | 51,4% |
| IMG-002848 | plama szkliwa | 2 | ok | 20,4% | ok | 22,6% |
| IMG-007567 | plama szkliwa | 2 | ok | 59,5% | plama szkliwa | 1,7% |
| IMG-002842 | odchyłka odcienia | 2 | ok | 43,1% | ok | 23,2% |
| IMG-007803 | odchyłka odcienia | 2 | ok | 37,1% | ok | 18,3% |
| IMG-002129 | wypaczenie | 3 | ok | 42,0% | ok | 43,4% |
| IMG-007376 | wypaczenie | 2 | ok | 51,6% | wypaczenie | 30,9% |

### Rysunek 1. 12 par map Grad-CAM: v1 i v2 na tych samych zdjęciach

![Grad-CAM v1 i v2 na 12 zdjęciach wad z test_B](img/c3_gradcam_pary.jpg)

Dla każdego zdjęcia trzy panele: zdjęcie z obrysem maski płytki, mapa v1 i mapa v2 (klasa, którą wybrał model, na
zdjęciu w odcieniach szarości). Im ciemniejszy niebieski, tym większy wkład miejsca w decyzję. Przykład IMG-007567
(plama szkliwa): v2 patrzy na plamę i ją rozpoznaje (1,7% uwagi poza płytką), v1 patrzy na brzegi kadru i ją
przepuszcza (59,5%).

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb`, artefakty `v1_transfer`
i `v2_augmentacja` z `artefakty/` i `artefakty/ziarno_1/`; biblioteka dodana do projektu: `poetry add grad-cam`, wersja
1.5.7, import `pytorch_grad_cam`):

```bash
# 1. próba całego kodu na pierwszych 40 zdjęciach wad walidacji (katalog tymczasowy)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --proba --ile 40
# 2. jedyny przebieg na test_B: mapy, udziały, K0, rysunek, tabele 1-6 (CPU)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --zbior test_B
# tabele i plik wyników od nowa z udzialy_c3_gradcam.csv, bez zdjęć
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam
# sam rysunek od nowa (mapy tylko 12 zdjęć, udziały porównane z plikiem udziałów)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --rysunek
# testy kodu
poetry run pytest api/tests/test_wady_c3_gradcam.py
```

### Zapytanie: zdjęcia wad test_B

`api/api/ai/wady_model/dane.py` (`metadane_zbioru`), w skrypcie `zdjecia_wad` odrzuca `ok`; zdjęcia czyta adapter
`api/api/adapters/pliki/zdjecia.py`.

```sql
SELECT id_zdjecia, sciezka, etykieta, linia, warunki, id_partii, rodzina_kolekcji, format
FROM metadane_zdjec
WHERE zbior = 'test_B'
ORDER BY id_zdjecia
-- w Pythonie: etykieta != 'ok' → 300 zdjęć, po 60 z każdej klasy wady
```

### Kod: mapa, obszary i udziały (tabele 2-6)

`evals/c3_gradcam.py`, funkcje `przebieg`, `obszary_maski`, `udzialy` i `policz`, w skrócie:

```python
wejscie = na_tensor(obraz)                      # v1; v2: v2_augmentacja.model.przygotuj(obraz)
with GradCAM(model=siec, target_layers=[siec.bn2]) as cam:
    mapa = cam(input_tensor=wejscie, targets=None)              # None: klasa przewidziana (argmax logitów)
    # G3: targets=[ClassifierOutputTarget(numer klasy z etykiety)]
    przewidziana = cam.outputs.argmax(dim=1)                    # K0: = predykcje/<model>_test_B.csv

maska = maska_plytki(obraz)["maska"]            # czworokąt płytki, zdjęcie przed normalizacją
poza = ~maska
daleko = poza & (cv2.distanceTransform(poza, cv2.DIST_L2, 5) > 32)
karta = poza & STREFA_KARTY
udział[obszar] = mapa[obszar].sum() / mapa.sum()
mapa równomierna: udział[obszar] = obszar.mean()
```

### Kod: sprawdziany (tabela 1)

`evals/c3_gradcam.py`, funkcja `analiza` (czyta tylko `udzialy_c3_gradcam.csv`):

```python
indeksy = porownanie.losowania(300, 2026, 1000)                 # te same losowania dla obu modeli pary
bootstrap_par(a, b): roznice = a[indeksy].mean(1) - b[indeksy].mean(1); obalił, gdy (roznice <= 0).mean() > 0,05
G0: a = powierzchnia poza maską, b = udział v1 (v2) poza maską     G1-G4: a = v1, b = v2 (mapa i obszar jak w tabeli 1)
G5: spearmanr(pola 10 × 10 modelu, pola 10 × 10 sieci z losowymi wagami); obalił, gdy mediana > 0,5
G6: bootstrap_grup(przepuszczone jako ok, nazwane wadą): losowania osobno w każdej grupie, ziarno 2026
```

Sieć z losowymi wagami: `torch.manual_seed(2026)`, potem `v1_transfer.model.utworz_siec(wagi_imagenet=False)`
(inicjalizacja timm), z wejściem danej wersji i klasą przewidzianą przez wyuczony model.

## Decyzje podjęte bez użytkownika

- **Test_B otworzyłem drugi raz, jak prosiło zadanie.** Zasada 1 pozwala używać testów tylko do oceny wersji
  wpisywanej do `evals/porownanie.md`. Grad-CAM opisuje wersje już ocenione, niczego nie stroi i nie wybiera, a K0
  pilnuje, żeby to były te same modele. Rysunek i wszystkie udziały powstały w jednym przebiegu; tabele liczę potem
  z pliku udziałów.
- **Dwa nowe wiersze w `evals/porownanie.md`** (v1 i v2, test_B, metryka: udział uwagi poza maską), bo zasada 4 każe
  zapisywać każdą nową metrykę wersji w osobnym wierszu. To nie są nowe wersje, więc nie dopisywałem ich do `WERSJE`
  w `porownanie.py` ani do MLflow.
- **Warstwa `bn2`**: ostatnia mapa cech przed uśrednieniem i głowicą, standardowy wybór dla Grad-CAM. Wcześniejsze
  warstwy dałyby ostrzejsze mapy, ale słabiej związane z decyzją.
- **Główna mapa dla klasy przewidzianej**, bo pytanie brzmi „na co patrzy model, gdy decyduje”. Mapę klasy prawdziwej
  liczę jako sprawdzian G3.
- **Dodatkowe obszary i modele, o które zadanie nie prosiło**: pas 32 px (G4), strefa karty, drugi przebieg uczenia
  (G2), sieć z losowymi wagami (G5) i mapa równomierna (G0), bo bez nich udziału poza maską nie da się odczytać: mapa
  10 × 10 rozlewa się przy krawędzi, a tło zajmuje 39,1% kadru (tabela 2).
- **12 par losowo w każdej klasie**, a nie najbardziej wymowne przykłady, żeby rysunek nie przesadzał różnicy.
- **Rysunek**: zdjęcie w odcieniach szarości i mapa w jednym odcieniu niebieskiego (jasny → ciemny) zamiast
  domyślnej tęczowej palety biblioteki, w której trudno ocenić, co jest „więcej”.
- **Dokumentacja biblioteki**: Context7 nie miał uprawnień w tej sesji, więc API pytorch-grad-cam (warstwa, cele,
  skalowanie 0-1) sprawdziłem w kodzie źródłowym zainstalowanej wersji 1.5.7.

## Pytania

- Do prowadzącego: czy udział uwagi poza maską ma być stałym sprawdzianem następnych wersji wad płytek (np. na
  walidacji, z progiem „nie więcej niż v2”)? Jaki próg przyjąć?
- Do prowadzącego: czy policzyć to samo na test_A (linia 1, ciemna taśma, zimne światło)? Wymaga ponownego otwarcia
  test_A, więc nie zrobiłem tego bez zgody.
- Do prowadzącego: obie wersje przy przepuszczonych wadach kierują na róg z kartą szarości 7,0% i 6,3% uwagi, choć
  karta zajmuje 1,2% kadru (tabele 2 i 4). Czy sprawdzić to sprawdzianem z zasłoniętą kartą (np. na walidacji)?
