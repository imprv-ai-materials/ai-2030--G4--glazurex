# C4: Licznik palet na module przy doku: ONNX, szybkość całej ścieżki i detekcja co 2. klatkę (Liczenie palet v4)

Data raportu: 2026-12-10 · Wersja: Liczenie palet v4 (`api/api/ai/detektor_dok/versions/v4_onnx`): detektor
`v2c_grupowy` w ONNX Runtime na CPU i licznik v3b strojony (`doki_bc/licznik.py`, `licznik_v3.linia_z_kierunkiem`);
wariant „detekcja co 2. klatkę” odrzucony · Zbiory: 40 klipów walidacyjnych KL-001…KL-040 z liczeniem ręcznym (błąd
liczenia i czas), test podziału grupowego (90 klatek, 18 nagrań; jakość detekcji, oceniona raz) · Stan danych: eksport
z 2026-09-30 · Właściciel decyzji o sprzęcie: Kamil Nowicki

## Wnioski

Detektor `v2c_grupowy` w ONNX liczy dokładnie to samo co w PyTorch. Daje te same 91 352 ramki na 39 133 klatkach
walidacji (E1), tę samą liczbę palet i kartonów w każdym z 40 klipów (E2) i to samo mAP50-95 na teście (0,881
wobec 0,883; D9). Każdy z tych trzech sprawdzianów mógł obalić wierność eksportu i żaden jej nie obalił. Cała ścieżka
przy doku (dekodowanie wideo, detektor, ByteTrack i linia licząca) przetwarza na 4 wątkach komputera zespołu
110,5 klatki na sekundę przy kamerze dającej 15, a dwa doki naraz na tych samych 4 wątkach po 73,4 i 73,6 klatki na
sekundę każdy (E3, E4 nie obaliły). Sieć zajmuje 90% czasu klatki. Wariant „detekcja co 2. klatkę” przyspiesza ścieżkę
1,93 raza (E7), ale psuje liczenie kartonów: MAE rośnie z 0,025 do 2,250, a liczba kartonów jest zaniżona w 19 z 40
klipów (E5 obalił, tak samo na ramkach z PyTorch, E6). Nie wdrażamy go, bo szybkości i tak mamy w nadmiarze.
**Rekomendacja dla Kamila Nowickiego:** moduł na 2 doki bez GPU, z procesorem 4-rdzeniowym, ONNX fp32, detekcja na
każdej klatce. Przed zakupem wszystkich modułów trzeba sprawdzić jeden egzemplarz testem dwóch doków z tego raportu.
Komputer zespołu (Apple M4) nadąża z zapasem 4,7 raza, ale nie wiemy, ile wolniejszy będzie procesor modułu. TensorRT
nie zmierzono, bo na tym komputerze nie ma karty NVIDIA.

## Tabele

Liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_edge.py`. Wyniki są w `wyniki_c4_edge.json`, a tabele
w `tabele_c4_edge.md` (ścieżki względem `api/api/ai/detektor_dok/evals/`). Czasy każdej klatki i ramki ONNX leżą
w `data_work/edge/`. Ocenę na teście zrobił `porownanie.py` (`wyniki_porownanie.json`, `porownanie.md`), a opis
eksportu z sumą SHA-256 jest w `versions/v4_onnx/artefakty.json`. Te same liczby są w MLflow (eksperyment
`detektor_dok`, przebieg `v4_onnx`, metryki `edge/…`, tagi `sprawdzian/E1`…`E9` i `D9`).

**Co zrobiłem.**
- **Eksport** (`versions/v4_onnx/eksport.py`): `best.pt` wersji v2c przez Ultralytics 8.4 do ONNX (opset 18), bez zmian
  w sieci.
  - Wejście ma stały rozmiar 1 × 3 × 384 × 640. Klatka klipu ma 640 × 360, a Ultralytics w PyTorch i tak dopełnia ją
    szarym paskiem do 640 × 384, więc sieć dostaje te same piksele, a pikseli jest o 40% mniej niż w kwadracie
    640 × 640.
  - Plik ma 9,74 MB. NMS (IoU 0,5, z uwzględnieniem klasy, najwyżej 300 ramek, jak w Ultralytics) i dopełnienie
    klatki liczy `versions/v4_onnx/model.py` w numpy.
  - Moduł przy doku nie potrzebuje więc PyTorch ani Ultralytics, tylko numpy, OpenCV i ONNX Runtime 1.32.
- **Detekcja co 2. klatkę** (`doki_bc/licznik.py`, `co_ile_detekcja`): detektor liczy na klatkach 0, 2, 4, … ByteTrack
  dostaje znacznik czasu klatki, więc jego filtr Kalmana przewiduje ruch na odstęp 2 klatek. Na klatkach pomiędzy
  tory dostają ramkę przewidzianą przez ten filtr, a ta liczy się do długości toru i do przecięcia linii.
  - Ustawienia licznika są te same co przy każdej klatce. Pod nowy wariant niczego nie stroiłem.
- **Pomiar.** Ścieżka to dekodowanie klatki H.264 z pliku klipu (1 wątek dekodera), detektor ONNX i licznik.
  - Mierzę czas ściany każdego klipu i każdego etapu na każdej klatce, po rozgrzewce detektora.
  - FPS to liczba klatek podzielona przez czas ściany. Moduł nadąża, gdy FPS ≥ 15 na dok.
  - „4 wątki” to ONNX Runtime z 4 wątkami, dekoder i OpenCV z 1 wątkiem, wszystko po kolei w jednym procesie.
  - Dwa doki to dwa procesy uruchomione jednocześnie, każdy z 2 wątkami ONNX Runtime, na tych samych 10 klipach
    (drugi w odwrotnej kolejności).
- **Linia bazowa szybkości**: ten sam licznik z detektorem v2c w PyTorch przez Ultralytics na CPU (4 wątki).

**Zastrzeżenia.**
- Wszystkie czasy pochodzą z komputera zespołu (Apple M4: 4 rdzenie wydajne i 6 energooszczędnych, 34,4 GB pamięci),
  a nie z modułu przy doku. Na którym rdzeniu liczy dany wątek, decyduje system.
- Dekodowanie mierzę z pliku MP4 640 × 360, a nie ze strumienia kamery przez sieć zakładu.
- Ocenę `v2c` na teście grupowym znałem przed zapisaniem D9. Wynik ONNX na teście był nieznany.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia E1-E9 zapisałem w opisie `c4_edge.py` przed pierwszym pomiarem, a D9
w `porownanie.py` przed oceną `v4_onnx` na teście. „Błąd operacji” to |błąd palet| + |błąd kartonów| na klip wobec
liczenia ręcznego. Przedziały 95% pochodzą z bootstrapu po klipach (2 000 losowań, ziarno 2026).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| E1 | Eksport jest wierny co do ramek | ramki palet i kartonów (pewność ≥ 0,1) ONNX wobec zapisanych ramek PyTorch na wszystkich klatkach 40 klipów; pary: ta sama klasa i klatka, IoU ≥ 0,9 | parę ma < 99% ramek PyTorch albo ONNX | pary: 91 352 z 91 352 (100%) po obu stronach; różnica pewności: mediana 0,0000002, największa 0,000027 | nie obalił |
| E2 | Eksport jest wierny co do wyniku licznika | liczba palet i kartonów (v3b strojony, każda klatka): ONNX wobec ramek PyTorch, 40 klipów | inna liczba w którymkolwiek klipie | inna w 0 z 40 klipów | nie obalił |
| D9 | Eksport nie zmienia jakości detekcji | mAP50-95 na teście grupowym (90 klatek), v4_onnx − v2c, walidator Ultralytics | \|różnica\| > 0,005 | 0,881 wobec 0,883: −0,002 | nie obalił |
| E3 | Cała ścieżka nadąża za jedną kamerą | ONNX, każda klatka, 4 wątki, 40 klipów (39 133 klatki) | FPS < 15 albo najwolniejszy klip < 15 | 110,5 FPS; najwolniejszy klip 101,9 (KL-019) | nie obalił |
| E4 | Moduł z 4 wątkami obsłuży 2 doki przy każdej klatce | 2 strumienie naraz po 2 wątki, każda klatka, 10 klipów (9 800 klatek na strumień) | którykolwiek strumień < 15 FPS albo jego najwolniejszy klip < 15 | dok A 73,4 (najwolniejszy klip 70,4); dok B 73,6 (72,2) | nie obalił |
| E5 | Detekcja co 2. klatkę nie psuje liczenia | średni błąd operacji co 2 − każda klatka, ONNX, 40 klipów | różnica > 0 | +2,425 (od 1,400 do 3,600) | **obalił** |
| E6 | Werdykt E5 nie zależy od ścieżki detektora | to samo na zapisanych ramkach PyTorch | inny werdykt niż E5 | +2,425 (od 1,400 do 3,600): też obalił | nie obalił |
| E7 | Detekcja co 2. klatkę wyraźnie przyspiesza ścieżkę | FPS co 2 / FPS każdej klatki, 40 klipów, 4 wątki | iloraz < 1,5 | 213,7 / 110,5 = 1,93 | nie obalił |
| E8 | Pomiar czasu jest powtarzalny | FPS (4 wątki) na 10 klipach w osobnym przebiegu wobec tych samych klipów w przebiegu z E3 | różnica > 10% | każda klatka −0,3%; co 2 +0,7% | nie obalił |
| E9 | ONNX jest szybszy od PyTorch na tym samym procesorze | FPS całej ścieżki (każda klatka, 4 wątki), te same 5 klipów | ONNX ≤ PyTorch | 109,9 wobec 53,0: 2,07 raza | nie obalił |

TensorRT FP16: **nie policzono**, bo eksport i pomiar wymagają karty NVIDIA z CUDA, a komputer zespołu jej nie ma.
Kod eksportu (`eksport.py --tensorrt`) jest przygotowany, ale nieuruchomiony, więc nie wiem nawet, czy działa.

### Tabela 2. Czas całej ścieżki (Apple M4)

FPS to klatki na sekundę z całego przebiegu. Etapy podaję jako średnie milisekundy na klatkę. Przy co 2. klatkę
średnia obejmuje też klatki bez detekcji, a na klatce z detekcją sieć liczy tyle samo co zwykle. Czas poza etapami
wyszedł 0,00 ms na klatkę we wszystkich przebiegach.

| Przebieg | Klatki | FPS | Najwolniejszy klip | Klatka: mediana / p99 / maks. [ms] | Dekodowanie | Przygotowanie | Sieć | NMS | ByteTrack + linia |
|---|---|---|---|---|---|---|---|---|---|
| **ONNX, każda klatka, 4 wątki, 40 klipów** | 39 133 | **110,5** | 101,9 | 8,5 / 18,7 / 55,6 | 0,26 | 0,28 | 8,16 | 0,12 | 0,22 |
| ONNX, co 2. klatkę, 4 wątki, 40 klipów | 39 133 | 213,7 | 199,6 | 7,7 / 15,1 / 64,4 | 0,21 | 0,14 | 4,08 | 0,06 | 0,18 |
| ONNX, każda klatka, 1 wątek, 10 klipów | 9 800 | 78,8 | 77,8 | 12,3 / 22,8 / 51,8 | 0,25 | 0,27 | 11,85 | 0,11 | 0,20 |
| ONNX, każda klatka, 2 wątki, 10 klipów | 9 800 | 98,2 | 97,1 | 9,8 / 18,2 / 49,6 | 0,25 | 0,27 | 9,34 | 0,11 | 0,20 |
| ONNX, każda klatka, 4 wątki, 10 klipów | 9 800 | 109,8 | 106,4 | 8,6 / 17,7 / 55,1 | 0,26 | 0,28 | 8,24 | 0,11 | 0,20 |
| ONNX, co 2. klatkę, 1 / 2 / 4 wątki, 10 klipów | 9 800 | 154,6 / 191,5 / 213,4 | 149,8 / 185,7 / 205,9 | – | – | – | 5,92 / 4,67 / 4,11 | – | – |
| **2 doki naraz, każda klatka, 2 wątki na dok** | 9 800 na dok | **73,4 i 73,6** | 70,4 i 72,2 | 12,7 / 32,0 / 60,0 (dok A) | 0,29 | 0,31 | 12,64 | 0,13 | 0,24 |
| 2 doki naraz, co 2. klatkę, 2 wątki na dok | 9 800 na dok | 145,0 i 144,4 | 135,5 i 136,3 | 10,8 / 23,2 / 51,7 (dok A) | 0,23 | 0,16 | 6,25 | 0,06 | 0,19 |
| PyTorch (Ultralytics) na CPU, każda klatka, 4 wątki, 5 klipów | 5 700 | 53,0 | 52,7 | 17,6 / 40,3 / 64,2 | 0,27 | (w sieci) | 18,32 | (w sieci) | 0,27 |

Jak to czytać:
- Przy każdej klatce sieć zajmuje 8,16 z 9,04 ms klatki (90%). Dekodowanie, przygotowanie, NMS i ByteTrack z linią
  razem zajmują 0,88 ms.
- Szybszy detektor albo rzadsza detekcja przyspiesza więc całą ścieżkę prawie proporcjonalnie. Pozostałych etapów
  nie warto optymalizować.
- Z 1 do 4 wątków FPS rośnie tylko z 78,8 do 109,8, czyli 1,39 raza. Mała sieć na klatce 640 × 384 słabo dzieli się
  na wątki.
- Jeden rdzeń M4 przetwarza 78,8 klatki na sekundę, czyli ponad 5 kamer po 15 klatek.
- Dwa doki naraz to razem 147,0 klatek na sekundę przy potrzebnych 30. Pojedynczy strumień dostaje mniej niż przy
  2 wątkach w pojedynkę (73,4 wobec 98,2), bo dwa procesy dzielą pamięć podręczną i magistralę.
- Najdłuższa pojedyncza klatka trwała 64,4 ms. To mniej niż odstęp między klatkami kamery (66,7 ms), więc nawet
  najwolniejsza klatka nie opóźnia kolejnych.
- Pamięć szczytowa jednego procesu strumienia (licznik z detektorem) wyniosła od 353,2 do 354,8 MB.

### Tabela 3. Błąd liczenia na 40 klipach walidacyjnych (licznik v3b strojony)

Na tych klipach liczenie ręczne daje razem 557 palet i 701 kartonów. Zawyżone i zaniżone to liczba klipów, w których
licznik podał więcej albo mniej niż liczenie ręczne.

| Licznik | Palety: MAE | Palety: dokładnie | Palety: zawyż. / zaniż. | Kartony: MAE | Kartony: dokładnie | Kartony: zawyż. / zaniż. | Błąd operacji |
|---|---|---|---|---|---|---|---|
| **ONNX, każda klatka (v4)** | 0,075 | 38 z 40 | 0 / 2 | 0,025 | 39 z 40 | 0 / 1 | 0,100 |
| ONNX, co 2. klatkę (odrzucony) | 0,275 | 31 z 40 | 1 / 8 | 2,250 | 21 z 40 | 0 / 19 | 2,525 |
| PyTorch (zapisane ramki), każda klatka | 0,075 | 38 z 40 | 0 / 2 | 0,025 | 39 z 40 | 0 / 1 | 0,100 |
| PyTorch (zapisane ramki), co 2. klatkę | 0,275 | 31 z 40 | 1 / 8 | 2,250 | 21 z 40 | 0 / 19 | 2,525 |
| wpis magazyniera (odniesienie) | 0,125 | 38 z 40 | 1 / 1 | 0,050 | 39 z 40 | 0 / 1 | 0,175 |
| dokument WMS (odniesienie) | 0,250 | 36 z 40 | 2 / 2 | 0,000 | 40 z 40 | 0 / 0 | 0,250 |

Na tych samych 40 klipach dobierano ustawienia licznika (docs/c4_licznik_v3.md), więc 0,075 / 0,025 przy każdej
klatce jest wynikiem zawyżonym. Na 160 operacjach testowych ten sam licznik miał 0,200 / 0,094. Ten wiersz służy tu
tylko do porównania wariantów ze sobą i z PyTorch na tych samych klipach. Przy co 2. klatkę licznik podał w sumie
548 palet i 611 kartonów, przy każdej klatce 554 i 700. Kartony gubi w klipach z wieloma kartonami, w dzień i w nocy:
KL-010 policzył 3 zamiast 15, KL-022 14 zamiast 24, KL-023 18 zamiast 28, KL-035 20 zamiast 29. Pełna lista 23 klipów,
w których co 2. klatkę liczy inaczej, jest w `tabele_c4_edge.md`.

### Tabela 4. Dlaczego co 2. klatkę gubi kartony (diagnoza po wyniku, niesprawdzona)

Diagnozę dopisałem po obaleniu E5. To obserwacja na zapisanych ramkach PyTorch z 40 klipów, a nie sprawdzian.
IoU toru to nakładanie się ramek tego samego toru (przy każdej klatce) na klatkach n i n + 1 albo n i n + 2.
ByteTrack w ustawieniach strojonych łączy ramkę z torem dopiero przy IoU ≥ 0,3.

| Klasa | IoU, odstęp 1 klatki: mediana / poniżej 0,3 | IoU, odstęp 2 klatek: mediana / poniżej 0,3 | Każda klatka: tory / tory ≥ 8 klatek / suma salda | Co 2. klatkę: tory / tory ≥ 8 klatek / suma salda |
|---|---|---|---|---|
| paleta | 0,894 / 0,0% (26 709 par) | 0,803 / 0,0% (26 056 par) | 678 / 608 / 554 | 651 / 603 / 548 |
| karton | 0,684 / 0,1% (39 968 par) | 0,458 / 6,6% (38 449 par) | 1 529 / 1 103 / 700 | 1 750 / 1 063 / 611 |

Karton jest mały wobec drogi, jaką przejeżdża między klatkami. Po 2 klatkach jego ramka nakłada się z poprzednią
w medianie tylko w 0,458, a w 6,6% par poniżej progu dopasowania (przy 1 klatce w 0,1%). Torów kartonów jest wtedy
więcej (1 750 wobec 1 529), a długich mniej (1 063 wobec 1 103). Wygląda to na rwanie się torów, przez które przejazd
przez linię nie zostaje zaliczony. Paleta jest duża, więc po 2 klatkach nadal nakłada się w 0,803 i licznik palet
prawie się nie zmienia. Że to rwanie torów jest przyczyną, nie sprawdziłem. Można by to zrobić w osobnej wersji,
np. z niższym progiem IoU dopasowania albo z dopasowaniem po odległości środków, strojonym od nowa na walidacji.
Przy obecnym zapasie szybkości nie ma jednak takiej potrzeby.

### Tabela 5. Rekomendacja sprzętu: moduł na 2 doki

| Pytanie | Odpowiedź | Na czym stoi |
|---|---|---|
| Czy potrzebna jest karta graficzna (np. NVIDIA z TensorRT)? | Nie, jeśli procesor modułu przejdzie test dwóch doków (niżej) | 2 doki na 4 wątkach M4: 73,4 i 73,6 FPS przy potrzebnych 15 (E4); TensorRT nie zmierzony |
| Ile rdzeni? | 4: tyle wymaga test E4 (2 procesy po 2 wątki) | E4; ta sama liczba co na stacji sortowni (edge/sortownia/README.md) |
| Jak wolny może być procesor? | Najwolniejszy klip strumienia musi mieć ≥ 15 FPS; na M4 ma 70,4, czyli 4,7 raza więcej | E4; ile wolniejszy jest konkretny procesor, trzeba zmierzyć na nim |
| Pamięć? | Proponuję co najmniej 4 GB | 2 procesy po ok. 354 MB (zmierzone) + system i zapis wyników (niezmierzone; decyzja do potwierdzenia) |
| Detekcja co 2. klatkę, żeby kupić słabszy procesor? | Nie: psuje liczenie kartonów | E5 obalił, E6 |
| Format modelu? | ONNX fp32 (`versions/v4_onnx`), bez int8 | E1, E2, D9; int8 przy modelu wad popsuł wynik (docs/c3_edge.md), a tu zapas szybkości go nie wymaga |
| Sieć zakładu? | Do liczenia niepotrzebna: model, ByteTrack i linia działają na module | ścieżka w tym raporcie nie używa sieci; serwis przy doku (`edge/dok/`) z zapisem wyników bez sieci jeszcze nie powstał |

**Jak sprawdzić egzemplarz przed zakupem.** Na próbnym module z zainstalowanym repozytorium (albo samym `numpy`,
`opencv` i `onnxruntime` z modelem `model.onnx`) trzeba uruchomić krok `dwa_doki`. Moduł się nadaje, gdy oba
strumienie mają ≥ 15 FPS w najwolniejszym klipie. Warto przy tym dodać zapas na odbiór obrazu z kamery przez sieć
zakładu, którego tu nie mierzyłem.

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge dwa_doki
```

## SQL i kod

Wszystko uruchamiam z katalogu głównego repozytorium, w tej kolejności (serwer MLflow: `poetry run pypyr start_mlflow`):

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v4_onnx.eksport          # artefakty/model.onnx
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge sciezka     # E3, E7; tabela 2 (40 klipów)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge watki       # E8; tabela 2 (1, 2, 4 wątki)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge dwa_doki    # E4; tabela 2, pamięć
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge pytorch     # E9; linia bazowa
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge wiernosc    # E1, E2, E5, E6; tabela 3
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_edge przyczyny   # tabela 4
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.porownanie          # D9 (v4_onnx na teście, raz)
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v4_onnx
poetry run pytest api/tests/test_detektor_v4_onnx.py api/tests/test_doki_licznik.py api/tests/test_c4_dane.py
# TensorRT FP16 (tylko z GPU NVIDIA; nieuruchomione):
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v4_onnx.eksport --tensorrt
# licznik na jednym klipie z detektorem ONNX, co 2. klatkę:
PYTHONPATH=api poetry run python -m api.contexts_boundaries.doki_bc.licznik KL-011 --wersja v4_onnx \
    --strojone linia_z_kierunkiem --co-ile 2
```

Eksport (`v4_onnx/eksport.py`):

```python
YOLO("versions/v2c_grupowy/artefakty/best.pt").export(
    format="onnx", imgsz=[384, 640], dynamic=False, simplify=False, half=False, batch=1, device="cpu")
```

Detektor bez PyTorch (`v4_onnx/model.py`): `dopelnij` (skala r = min(384 / h, 640 / w), pasek 114 jak LetterBox
w Ultralytics), sesja ONNX Runtime (`intra_op_num_threads = watki`, `inter_op_num_threads = 1`, pełna optymalizacja
grafu), `ramki_z_wyjscia` (najlepsza klasa > próg, NMS z przesunięciem ramek o klasa × 7680, IoU 0,5, najwyżej 300
ramek, powrót do pikseli klatki). Test porównuje ten NMS z `non_max_suppression` z Ultralytics na losowym wyjściu sieci.

Ścieżka na klipie (`c4_edge.przebieg_klipu`), w uproszczeniu:

```python
for nr, rgb in wideo.klatki_klipu(klip, co_ile=c, zwracaj_pominiete=True, watki_dekodowania=1):  # dekodowanie
    if rgb is None:
        licznik.krok_bez_detekcji(nr)                  # ramki z filtru Kalmana ByteTracka
    else:
        ramki, etapy = detektor.wykryj_tablica(rgb, 0.1)   # przygotowanie, sieć, NMS
        licznik.krok(nr, ramki)                        # ByteTrack (znacznik czasu nr / fps przy c > 1) i linia
fps = klatki / czas_sciany
```

Detekcja co 2. klatkę w liczniku (`doki_bc/licznik.py`):

```python
tracker.update(detekcje, timestamp=nr / fps)          # tylko klatki z detekcją, przy co_ile_detekcja > 1
stan = copy.deepcopy(tor.state_estimator)             # klatka bez detekcji: tory potwierdzone i dopasowane
stan.predict(nr - ostatnia_detekcja, fps)             # na ostatniej klatce z detekcją
ramka = stan.state_to_bbox()                          # punkt na posadzce trafia do toru jak zwykły
```

Wierność (E1, `c4_edge.pary_ramek`): w każdej klatce i klasie ramki PyTorch od najpewniejszej, para to wolna ramka
ONNX z IoU ≥ 0,9 i największym IoU. E2, E5 i E6 (`krok_wiernosc`) liczą licznik v3b strojony na ramkach ONNX (z kroku
`sciezka`) i na zapisanych ramkach PyTorch (`data_work/liczenie/v2c_grupowy/nms_iou_0.50/`, co 2: ramki tylko z klatek
parzystych). Błąd operacji i bootstrap różnicy średnich parami po klipach są jak w `c4_licznik_v3.py`.

Klipy i prawda (tabela 3):

```sql
SELECT count(*), sum(palety_gt), sum(kartony_gt) FROM 'data/wideo/klipy_walidacja_gt.parquet';   -- 40, 557, 701
SELECT fps, count(*), sum(klatek) FROM 'data/wideo/klipy_metadane.parquet' GROUP BY 1;           -- 15 fps, 200 klipów
SELECT sum(m.klatek) FROM 'data/wideo/klipy_walidacja_gt.parquet' g
JOIN 'data/wideo/klipy_metadane.parquet' m USING (id_klipu);                                      -- 39 133 klatki
```

## Decyzje podjęte bez właściciela

- **Wejście 384 × 640 zamiast 640 × 640.** Tak samo dopełnia klatkę Ultralytics w PyTorch, więc wynik jest ten sam
  (E1, E2), a pikseli jest mniej. Kamera o innym kadrze niż 16:9 dostanie szersze paski. Inny rozmiar wejścia to nowa
  wersja.
- **NMS poza ONNX, w numpy.** Daje te same ramki co Ultralytics (test i E1) i trwa 0,12 ms na klatkę.
- **fp32, bez int8.** Fp32 nadąża z dużym zapasem, a int8 przy modelu wad popsuł wynik (docs/c3_edge.md).
- **Licznik v3b strojony** (`licznik_v3.linia_z_kierunkiem`), bo jest wpisany w `doki_bc/zalozenia.yaml`. Na teście
  był równy domyślnemu (docs/c4_licznik_v3.md, S1).
- **„4 wątki” = 4 wątki ONNX Runtime i 1 wątek dekodera, a test dwóch doków = 2 procesy po 2 wątki.** Taki podział
  przyjąłem, bo moduł ma obsłużyć 2 doki na 4 rdzeniach.
- **Wariant co 2. klatkę bez strojenia.** Ustawienia licznika zostały te same, żeby porównać sam wpływ rzadszej detekcji.
  Strojenie pod co 2. klatkę byłoby nową wersją, ocenianą od nowa.
- **Ocena v4_onnx na teście tylko na `test_grupowy_v2`**, czyli zbiorze porównań v2c. `test_noc` to prawda do oceny
  końcowej, a eksport, który daje te same ramki (E1), nie wymaga osobnej oceny nocnej.
- **`current.yaml` zostaje `null`.** Progi i ustawienia licznika czekają na zatwierdzenie (doki_bc/zalozenia.yaml).
- **Właściciel decyzji.** Polecenie wskazuje Kamila Nowickiego, a dokumenty firmy znają go jako współwłaściciela reguł
  RULES-22, a `doki_bc/zalozenia.yaml` jako właściciela wskazuje kierownika centrum dystrybucyjnego. Zapisałem
  Kamila Nowickiego, zgodnie z poleceniem.

## Pytania

1. Kamil Nowicki: jaki moduł bierzemy pod uwagę (procesor, liczba rdzeni, pamięć, x86_64 czy ARM) i czy możemy dostać
   jeden egzemplarz na próbę? Dopiero test dwóch doków na nim rozstrzygnie, czy wystarczy bez GPU.
2. Czy moduł ma odbierać obraz z kamery przez sieć zakładu (RTSP), czy kamera jest podłączona wprost? Dekodowania
   strumienia z sieci nie mierzyłem.
3. Czy zatwierdzić Kamila Nowickiego jako właściciela decyzji o sprzęcie przy dokach w `doki_bc/zalozenia.yaml`?
   Dotąd plik wskazywał kierownika centrum dystrybucyjnego.
4. Czy mamy w zakładzie komputer z kartą NVIDIA, na którym można zmierzyć TensorRT FP16? Przy obecnym zapasie
   szybkości CPU nie jest to pilne.
