# C3: Nowa wada na linii 3 po zmianie szkliwa: nakłucie szkliwa, protokół nowej klasy i Wady płytek v3_al

Data raportu: 2026-12-10 · Wersje: Wady płytek v3, nakłucie szkliwa (`api/api/ai/wady_model/versions/v3_al`, ziarno 0
i 1, start od `v3_aktywne_uczenie` z tym samym ziarnem), punkt odniesienia `v3_aktywne_uczenie`; oceny na test_nowa
i test_B, każdy model raz · Rundy oceny w Label Studio: 5 rund celowanych i 2 kontrolne · Stan danych: eksport
z 2026-09-30

## Wnioski

„Inna wada” Haliny Mazur to jedna nowa wada linii 3 od zmiany szkliwa: dała tę odpowiedź przy 34 z 500 zdjęć
z pojemnika „do decyzji” na linii 3 od 1 sierpnia (szkliwo SZ-3), a przy 0 ze 100 na linii 3 w lipcu (SZ-2) i 0 ze 100
na liniach 1 i 2 w tym samym okresie (D1 nie obalił), w każdej kolekcji, formacie i zmianie i bez słabnięcia we
wrześniu (D3, D4 nie obaliły). Wygląda zawsze tak samo, jako kilkanaście do kilkudziesięciu drobnych, okrągłych,
ciemnych punktów rozsianych po płytce, czyli nakłucie szkliwa (licznik punktów rozdziela z AUC 0,999; D5 dopisany po
obejrzeniu zdjęć), a w MES trafia do „plam”: od sierpnia linia 3 odrzuca jako plamę o 0,244 pp płytek więcej ponad
zmianę na liniach 1 i 2, a pozostałe odrzuty się nie zmieniły (D2, D2b nie obaliły). Obecny model (v3) przepuszcza
wszystkie 30 nakłuć z test_nowa jako dobre płytki, a douczony z nową klasą na 26 przykładach `v3_al` rozpoznaje 30
z 30 i 29 z 30 (N1, N2 nie obaliły), na partiach odłożonych do walidacji 8 z 8 (V1), a według sondy liniowej wystarcza
już 10 przykładów (L1). Stare klasy ogółem nie spadły (macro-F1 na test_B 0,660 wobec 0,652; S1, S2 nie obaliły), ale
`v3_al` z ziarnem 0 odsyła do kontrolera 20 z 300 dobrych płytek zamiast 2 (S3 obalił), a z ziarnem 1 nazywa wadą 96
zamiast 107 ze 120 pęknięć i odprysków. Dla Glazurexu znaczy to, że nową wadę trzeba przedstawić Grzegorzowi Lisowi do
zatwierdzenia według protokołu na końcu raportu i sprawdzić szkliwo SZ-3 z dostawcą (związek jest wyraźny, choć na
linii 3 zmiana dostawcy zbiega się z datą), a `v3_al` nie awansuje (`current.yaml` zostaje `null`), dopóki klasa nie
jest zatwierdzona, a wpływ douczania na stare klasy zależy od przebiegu uczenia.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_nowa_wada.py` (wyniki: `wyniki_c3_nowa_wada.json`, tabele w tej
samej postaci co niżej: `tabele_c3_nowa_wada.md`, rysunek: `docs/img/c3_nowa_wada.jpg`). Pozostałe źródła:
- oceny na test_nowa i test_B: `porownanie.py` (`wyniki_porownanie.json`, `porownanie.md`, przewidywania
  `predykcje/<model>_<zbiór>.csv`);
- rundy oceny: `jakosc_bc/rundy_celowane.py`, oceny odczytane z Label Studio do `jakosc_operacje.duckdb`
  (`al_anotacje`);
- douczanie: `versions/v3_al/trening.py` (`artefakty.json`).

Ścieżki ewaluacji podaję względem `api/api/ai/wady_model/evals/`.

**Co zrobiłem.**
- **Rundy celowane w Label Studio** (projekt „Wady płytek”). Halina oceniła wszystkie 500 zdjęć z linii 3 z pojemnika
  „do decyzji” od 2026-08-01, poza partiami test_nowa, po 100 na rundę, według czasu zdjęcia. Na tych samych zasadach
  co w pętli active learningu: jej odpowiedzi z symulacji trafiły tylko dla zdjęć rundy do Label Studio jako jej
  anotacje, a analiza czyta oceny z Label Studio.
- **Dwie rundy kontrolne po 100 losowych zdjęć**, bez których nie da się sprawdzić, co łączy „inną wadę”:
  - K1: linia 3 w lipcu, szkliwo SZ-2;
  - K2: linie 1 i 2 od sierpnia, szkliwo SZ-1;
  - obie spoza partii test_B i test_nowa.
- **Opis wady**: linia, data, kolekcja, format, zmiana, dostawca szkliwa z `erp_partie`, MES i wygląd.
- **Nowa klasa** `naklucie_szkliwa` w kontrakcie modelu (`base.NOWE_KLASY`, `ModelWad.klasy`; stare wersje bez zmian).
- **Wersja `v3_al`**: douczanie i ocena raz na test_nowa i test_B.

**Jak liczę.**
- **Kandydat na nakłucie** to zdjęcie z linii 3 od 2026-08-01, spoza partii test_nowa, któremu Halina dała „inną
  wadę”. Regułę ustaliłem przed rundami.
- **Partie walidacyjne nakłucia**: 25% partii z kandydatami, losowanie partii z ziarnem 2026. Wszystkie ocenione
  zdjęcia z tych partii są poza uczeniem.
- **Licznik punktów** (D5): ciemne plamki na płytce o polu 3-40 px i boku do 8 px. Progi ciemności i kształtu dobrałem
  na rundach celowanych 1-2, a AUC liczę na rundach 3-5 i kontrolach.
- **Sonda liniowa** (L1): regresja logistyczna „nakłucie / reszta” na cechach z zamrożonej sieci v3, uczona na k
  losowych przykładach (50 losowań).
- **Miary na test_B** jak w poprzednich raportach (macro-F1 sześciu klas z instrukcji, czułość, dobre płytki do
  kontrolera). Na test_nowa liczę, ile z 30 nakłuć model nazwał nakłuciem i ile dowolną wadą oraz ile z 30 dobrych
  płytek nazwał wadą.
- **Bootstrap**: 1000 losowań, ziarno 2026. Średnie podaję z dwóch ziaren.

**Jak użyłem zbiorów testowych.**
- Partie test_nowa są całkowicie poza nowymi danymi uczenia. Starych klas nie uczyłem na partiach test_B. Nakłucia
  z partii test_B zostały w uczeniu (14 z 26), bo test_B nie ma nakłuć (tabela 10).
- Model startowy (v3) widział w douczaniu 7 (ziarno 0) i 2 (ziarno 1) zdjęcia z partii test_nowa z oceną z instrukcji,
  bo pętla active learningu wykluczała tylko partie test_B. Tego w odziedziczonych wagach nie da się cofnąć.
- Kod oceny przeszedł próbę na walidacji (`--proba`). Potem jedno uruchomienie na test_nowa oceniło cztery modele: v3
  i `v3_al` z obu ziaren. Jedno uruchomienie na test_B oceniło tylko `v3_al`. Wcześniejsze wyniki na test_A i test_B są
  bez zmian (porównanie pliku wyników sprzed i po ocenie).
- Na testach niczego nie stroiłem: epoki, lr, próbkowanie i reguła kandydatów są ustalone przed uczeniem.

### Tabela 1. Sprawdziany

D1-D4, L1, V1, N1-N3, S1-S4 i Z1 zapisałem w opisie `c3_nowa_wada.py` przed pierwszą rundą celowaną, przed uczeniem
v3_al i przed otwarciem test_nowa. D5 dopisałem po obejrzeniu zdjęć, więc jest słabszy. Werdykty liczy kod
(`sprawdziany` w `wyniki_c3_nowa_wada.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| D1 | „Inna wada” wiąże się z linią 3 po zmianie szkliwa | odsetek „inna wada” w rundach celowanych wobec K1 i K2, jednostronny test Fishera | p ≥ 0,05 w którymkolwiek porównaniu | 34 z 500 (6,8%) wobec 0 ze 100 (K1, p = 0,0017) i 0 ze 100 (K2, p = 0,0017) | nie obalił |
| D2 | MES: od sierpnia linia 3 odrzuca więcej „plam”, linie 1 i 2 nie | dzienny odsetek odrzutów „plama”: (linia 3 po − przed) − średnia linii 1 i 2, bootstrap po dniach | > 5% losowań ≤ 0 | +0,244 pp (95%: 0,227 – 0,262); 0,0% losowań ≤ 0 | nie obalił |
| D2b | Wzrost dotyczy tylko „plam” | pozostałe odrzuty linii 3, po − przed | wzrost > 0,1 pp | +0,007 pp | nie obalił |
| D3 | Wada nie dotyczy jednej kolekcji | chi-kwadrat kolekcja × „inna wada” w rundach celowanych, 5000 permutacji | p < 0,05 | chi-kwadrat 1,29; p = 0,7532 | nie obalił |
| D4 | Wada utrzymuje się we wrześniu | wrzesień wobec sierpnia, jednostronny test Fishera | p < 0,05 | sierpień 14 z 247 (5,7%), wrzesień 20 z 253 (7,9%); p = 0,8794 | nie obalił |
| D5 (po obejrzeniu zdjęć) | Wygląd „innej wady” to drobne ciemne punkty | AUC licznika punktów (progi z rund 1-2) na rundach 3-5 i kontrolach | AUC < 0,9 | 0,999 (22 „inna wada”, 425 `ok`) | nie obalił |
| L1 | 20 przykładów wystarcza do nauczenia nowej klasy | sonda liniowa: mediana recall na 8 nakłuciach z partii walidacyjnych przy 20 przykładach wobec wszystkich 26 | < 0,9 × recall z 26 | 1,000 wobec 1,000; już przy 10 przykładach 1,000 | nie obalił |
| V1 | v3_al rozpoznaje nakłucie na partiach walidacyjnych | recall nakłucia (8 nakłuć), każde ziarno | < 0,5 | 1,000 i 1,000 | nie obalił |
| N1 | v3_al rozpoznaje nakłucie na test_nowa | nakłucia nazwane nakłuciem, średnio z dwóch ziaren | < 50% | 30 z 30 i 29 z 30: 98,3% | nie obalił |
| N2 | Nowa klasa zwiększa wychwyt nakłuć | nakłucia nazwane wadą, v3_al − v3, bootstrap par | średnia ≤ 0 albo > 5% losowań ≤ 0 | +98,3 pp; 0,0% losowań ≤ 0 w obu ziarnach | nie obalił |
| N3 | Nowa klasa nie odsyła więcej dobrych płytek z linii 3 | dobre płytki test_nowa nazwane wadą, v3_al − v3 | > +10 pp | +5,0 pp (3 z 30 i 0 z 30 wobec 0 i 0) | nie obalił |
| S1 | Stare klasy nie spadły | macro-F1 sześciu klas na test_B, v3 − v3_al | spadek > 0,02 | −0,008 (0,660 wobec 0,652) | nie obalił |
| S2 | Żadna stara klasa nie spadła wyraźnie | czułość każdej klasy na test_B, średnio z dwóch ziaren | spadek > 10 pp w którejkolwiek | największy: odprysk 7,5 pp (ziarno 1: z 0,900 na 0,750) | nie obalił |
| S3 | Na test_B nie ma więcej dobrych płytek do kontrolera | ok nazwane wadą, v3_al − v3 | wzrost > 3 pp | +3,5 pp (ziarno 0: 20 zamiast 2 z 300; ziarno 1: 3 zamiast 0); nakłuciem nie nazwano żadnej płytki | obalił |
| S4 | Walidacja nie spada | macro-F1 walidacji (330), każde ziarno | spadek > 0,05 | −0,048 (wzrost) i +0,039 | nie obalił |
| Z1 | Recall nakłucia nie zależy od ziarna | różnica recall na test_nowa | > 0,20 | 0,033 | nie obalił |
| – | Nakłucie to wina szkliwa SZ-3 | brak: na linii 3 zmiana dostawcy i data zmiany są tym samym dniem | – | – | niesprawdzony |
| – | Wpływ na stare klasy jest stały | brak: dwa przebiegi zmieniają stare klasy w różny sposób (S3, S2 w ziarnie 1) | – | – | niesprawdzony |

### Tabela 2. Odpowiedzi Haliny w zestawach (oceny odczytane z Label Studio)

| Zestaw | inna_wada | nie_wiem | odchylka_odcienia | odprysk | ok | pekniecie | plama_szkliwa | wypaczenie |
|---|---|---|---|---|---|---|---|---|
| linia 3 od 2026-08-01 (SZ-3) | 34 | 7 | 9 | 5 | 422 | 2 | 10 | 11 |
| kontrola K1: linia 3, lipiec (SZ-2) | 0 | 4 | 1 | 3 | 87 | 2 | 1 | 2 |
| kontrola K2: linie 1 i 2 od 2026-08-01 (SZ-1) | 0 | 5 | 1 | 1 | 88 | 0 | 2 | 3 |

### Tabela 3. Co łączy zdjęcia z „inną wadą”

Wszystkie ocenione zdjęcia puli: każde raz, z rund active learningu, celowanych i kontrolnych.

| Linia | Okres | Zdjęcia | Inna wada |
|---|---|---|---|
| 1 | przed 2026-08-01 | 173 | 0 (0,0%) |
| 1 | od 2026-08-01 | 463 | 0 (0,0%) |
| 2 | przed 2026-08-01 | 121 | 0 (0,0%) |
| 2 | od 2026-08-01 | 136 | 0 (0,0%) |
| 3 | przed 2026-08-01 | 203 | 0 (0,0%) |
| 3 | od 2026-08-01 | 579 | 38 (6,6%) |

| Dostawca szkliwa (`erp_partie`) | Zdjęcia | Inna wada |
|---|---|---|
| SZ-1 (linie 1 i 2) | 893 | 0 (0,0%) |
| SZ-2 (linia 3 do 2026-07-31) | 204 | 0 (0,0%) |
| SZ-3 (linia 3 od 2026-08-01) | 578 | 38 (6,6%) |

Rundy celowane (500 zdjęć, linia 3 od sierpnia):

| Kolekcja | Zdjęcia | Inna wada | | Format | Zdjęcia | Inna wada | | Zmiana | Zdjęcia | Inna wada |
|---|---|---|---|---|---|---|---|---|---|---|
| Carrara | 160 | 13 (8,1%) | | 20x120 | 67 | 4 (6,0%) | | A | 168 | 11 (6,5%) |
| Dąb Natura | 106 | 5 (4,7%) | | 30x60 | 125 | 10 (8,0%) | | B | 162 | 10 (6,2%) |
| Mono Biały | 122 | 9 (7,4%) | | 60x120 | 115 | 5 (4,3%) | | C | 170 | 13 (7,6%) |
| Terra | 112 | 7 (6,2%) | | 60x60 | 193 | 15 (7,8%) | | | | |

Daty: pierwsze zdjęcie z „inną wadą” to 2026-08-01 22:47, ostatnie 2026-09-30 10:01 (`opis` w pliku wyników).
38 zdjęć z „inną wadą” pochodzi z 34 partii, 20 z nich z partii test_B i 4 z partii test_nowa. Te 4 trafiły do rund
active learningu i nie uczą modelu. W SZ-3 jest 578 zdjęć, a z linii 3 od 2026-08-01 579, bo jedno zdjęcie z 1 sierpnia
(02:05) pochodzi z partii nocnej zmiany 31 lipca, która ma jeszcze szkliwo SZ-2 (zapytanie w „SQL i kod”).

### Tabela 4. MES: odrzuty na sortowni (% płytek)

| Linia | Plama: kwiecień-lipiec | Plama: sierpień-wrzesień | Pozostałe wady: kwiecień-lipiec | Pozostałe wady: sierpień-wrzesień |
|---|---|---|---|---|
| 1 | 0,700 | 0,692 | 2,776 | 2,775 |
| 2 | 0,693 | 0,702 | 2,770 | 2,799 |
| 3 | 0,693 | 0,937 | 2,773 | 2,780 |

Średnie dziennych odsetków (122 dni przed, 61 dni po). Miesięcznie linia 3 to 0,691% plam w lipcu, 0,943% w sierpniu
i 0,932% we wrześniu (`tabele_c3_nowa_wada.md`). MES nie ma typu odrzutu dla nakłucia, więc kontrolerzy wpisują je
najpewniej jako plamę. To wyjaśnienie wzrostu jest niesprawdzone: MES nie mówi, co było na płytce.

### Tabela 5. Wygląd: licznik drobnych ciemnych punktów (D5) i rysunek 1

| Odpowiedź Haliny | Zdjęcia | Punkty: mediana | Min | Max |
|---|---|---|---|---|
| inna_wada | 34 | 20,5 | 5 | 36 |
| ok | 597 | 0,0 | 0 | 7 |
| plama_szkliwa | 13 | 0,0 | 0 | 6 |
| pekniecie | 4 | 3,0 | 2 | 6 |
| odprysk | 9 | 0,0 | 0 | 1 |
| odchylka_odcienia | 11 | 0,0 | 0 | 3 |
| wypaczenie | 16 | 0,0 | 0 | 2 |
| nie_wiem | 16 | 0,0 | 0 | 3 |

Osiem zdjęć ma co najmniej
6 punktów, czyli tyle, ile miało najsłabsze nakłucie w rundach 1-2, a Halina nie dała im „innej wady”: 6 `ok`,
1 pęknięcie i 1 plama. Sześć z nich jest z kontroli K2 (linie 1 i 2), gdzie nakłuć nie ma, więc przy tak niskim
progu licznik daje też fałszywe alarmy. To lista do ponownego przeglądu, a nie poprawione etykiety.

![Nakłucia i dobre płytki z rund celowanych](img/c3_nowa_wada.jpg)

**Rysunek 1.** Wiersze 1-2: 8 losowych nakłuć (całe zdjęcie i środek płytki). Wiersz 3: 4 losowe dobre płytki z tych
samych rund. Nakłucie to rozsiane, okrągłe, ciemne punkty o średnicy kilku pikseli: na marmurze Carrara mniejsze
i rzadsze, na Terrze i Mono Białym wyraźne. Na żadnym z 10 zdjęć z „plamą” z rund celowanych nie było takich punktów
(przegląd wzrokowy, niesprawdzony).

### Tabela 6. Ile przykładów (L1): sonda liniowa na zamrożonej sieci v3, 50 losowań

| Przykłady nakłucia | Recall na 8 nakłuciach z partii walidacyjnych (mediana) | Kwartyle | Pozostałe zdjęcia walidacji nazwane nakłuciem (mediana) |
|---|---|---|---|
| 3 | 0,750 | 0,625 – 0,875 | 0,0% |
| 5 | 0,875 | 0,875 – 1,000 | 0,0% |
| 10 | 1,000 | 1,000 – 1,000 | 0,0% |
| 15 | 1,000 | 1,000 – 1,000 | 0,0% |
| 20 | 1,000 | 1,000 – 1,000 | 0,0% |
| 26 | 1,000 | – | 0,0% |

Pozostałe zdjęcia walidacji to 330 zdjęć wspólnej walidacji i 28 zdjęć bez nakłucia z partii walidacyjnych. Przy 8
nakłuciach walidacyjnych krok recall to 0,125, więc krzywa jest zgrubna.

### Tabela 7. Modele na test_nowa (30 nakłuć, 30 dobrych płytek z linii 3)

| Model | Nakłucia nazwane nakłuciem | Nakłucia nazwane wadą | Klasy nadane nakłuciom | Dobre płytki nazwane wadą |
|---|---|---|---|---|
| v3 (`v3_aktywne_uczenie`), ziarno 0 | 0 z 30 | 0 z 30 | ok 30 | 0 z 30 |
| v3, ziarno 1 | 0 z 30 | 0 z 30 | ok 30 | 0 z 30 |
| v3_al, ziarno 0 | 30 z 30 | 30 z 30 | nakłucie 30 | 3 z 30 |
| v3_al, ziarno 1 | 29 z 30 | 29 z 30 | nakłucie 29, ok 1 | 0 z 30 |

Żadna dobra płytka z test_nowa nie została nazwana nakłuciem. Trzy dobre płytki, które `v3_al` z ziarnem 0 odsyła do
kontrolera, dostały starą klasę wady.

### Tabela 8. Stare klasy: test_B i walidacja

| Model | Macro-F1 (6 klas) | Wady nazwane wadą | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Przewidziane nakłuciem | Macro-F1 walidacji |
|---|---|---|---|---|---|---|
| v3, ziarno 0 | 0,657 | 56,7% | 110 ze 120 | 2 z 300 (0,7%) | 0 | 0,812 |
| v3_al, ziarno 0 | 0,672 | 60,0% | 107 ze 120 | 20 z 300 (6,7%) | 0 | 0,860 |
| v3, ziarno 1 | 0,646 | 55,7% | 107 ze 120 | 0 z 300 (0,0%) | 0 | 0,890 |
| v3_al, ziarno 1 | 0,648 | 53,7% | 96 ze 120 | 3 z 300 (1,0%) | 0 | 0,851 |

| Model | ok | pęknięcie | odprysk | plama szkliwa | odchyłka odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| v3, ziarno 0 | 0,993 | 0,917 | 0,917 | 0,817 | 0,017 | 0,167 |
| v3_al, ziarno 0 | 0,933 | 0,850 | 0,917 | 0,850 | 0,033 | 0,300 |
| v3, ziarno 1 | 1,000 | 0,867 | 0,900 | 0,783 | 0,033 | 0,150 |
| v3_al, ziarno 1 | 0,990 | 0,833 | 0,750 | 0,833 | 0,033 | 0,217 |

Pęknięcia i odpryski nazwane wadą pochodzą z `porownanie.md` (recall krytycznych), pozostałe kolumny
z `tabele_c3_nowa_wada.md`. Walidacja nadal przecenia wynik na liniach 2 i 3 (T2 obalił: −0,188 i −0,203).

### Tabela 9. Douczanie v3_al: walidacja po epokach

| Ziarno | Epoka | Faza | Macro-F1 walidacji | Recall nakłucia (8) | Pozostałe nazwane nakłuciem |
|---|---|---|---|---|---|
| 0 | 0 | start | 0,812 | 0,000 | 0,0% |
| 0 | 3 | sama głowica | 0,813 | 1,000 | 0,0% |
| 0 | 6 | cała sieć | 0,860 | 1,000 | 0,0% |
| 1 | 0 | start | 0,890 | 0,000 | 0,0% |
| 1 | 3 | sama głowica | 0,850 | 1,000 | 0,0% |
| 1 | 6 | cała sieć | 0,851 | 1,000 | 0,0% |

Wszystkie epoki: `tabele_c3_nowa_wada.md`. Po samej głowicy (epoka 3, reszta sieci nietknięta) nowa klasa jest już
rozpoznawana. Macro-F1 starych klas na walidacji jest wtedy prawie bez zmian w ziarnie 0 (0,812 → 0,813), a w ziarnie 1
niższe (0,890 → 0,850).

### Tabela 10. Dane uczenia v3_al

| Ziarno | Część ucząca treningu | Pula: stare klasy (bez partii test_B i test_nowa) | Pula: nakłucia (z partii test_B) | Partie walidacyjne nakłucia | Walidacja nowej klasy |
|---|---|---|---|---|---|
| 0 | 1 870 | 673 | 26 (14) | 8 | 8 nakłuć, 26 ok, 1 plama, 1 wypaczenie |
| 1 | 1 870 | 688 | 26 (14) | 8 | jak w ziarnie 0 |

Nakłucie dostaje w losowaniu tyle, ile średnio jedna stara wada (6,6% losowań w ziarnie 0, `artefakty.json`).

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (Label Studio: `poetry run pypyr start_label_studio`):

```bash
# 1. rundy celowane (5 × 100) i kontrolne (K1, K2) w Label Studio, oceny Haliny (symulacja) tylko dla zdjęć rundy
PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.rundy_celowane --symulacja-haliny
# 2. douczanie v3_al (MPS), oba ziarna
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_al.trening --ziarno 0
PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v3_al.trening --ziarno 1
# 3. próba kodu oceny, potem jedyna ocena na test_nowa (v3 i v3_al) i na test_B (v3_al)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v3_al --wersja v3_al_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_nowa --wersja v3_aktywne_uczenie \
    --wersja v3_aktywne_uczenie_ziarno_1 --wersja v3_al --wersja v3_al_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v3_al --wersja v3_al_ziarno_1
# 4. sprawdziany, tabele 1-10, rysunek 1 (bez zdjęć testowych)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_nowa_wada
# 5. MLflow (serwer: poetry run pypyr start_mlflow)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v3_al
# testy
poetry run pytest api/tests/test_wady_v3_al.py api/tests/test_jakosc_aktywne_uczenie.py
```

### Zapytania: zestawy rund (tabela 2)

`jakosc_bc/rundy_celowane.py` (`zdjecia_zestawu`); kontrole: 100 losowych, `default_rng(2026)`:

```sql
SELECT m.id_zdjecia, m.sciezka, m.linia, m.strumien, m.id_partii, m.data_czas
FROM metadane_zdjec m
WHERE m.zbior = 'pula' AND m.strumien = 'pojemnik_do_decyzji'
  AND m.linia = 3 AND m.data_czas >= DATE '2026-08-01'            -- K1: m.linia = 3 AND m.data_czas < DATE '2026-08-01'
                                                                   -- K2: m.linia IN (1, 2) AND m.data_czas >= …
  AND m.id_partii NOT IN (SELECT id_partii FROM metadane_zdjec WHERE zbior IN ('test_nowa'))  -- K1, K2: 'test_B', 'test_nowa'
ORDER BY m.data_czas, m.id_zdjecia
```

Oceny Haliny tylko dla zdjęć rundy (`symulacja_haliny.oceny_haliny`, najwyżej 100 id):

```sql
SELECT id_zdjecia, etykieta_haliny FROM zamkniete.oceny_haliny_pula WHERE list_contains(?, id_zdjecia)
```

### Zapytania: co łączy (tabela 3) i MES (tabela 4)

`c3_nowa_wada.py` (`oceny_rund`, `mes_dzienne`):

```sql
-- oceny z Label Studio (jakosc_operacje.duckdb) z metadanymi i dostawcą szkliwa
SELECT przebieg, runda, id_zdjecia, werdykt FROM al_anotacje;
SELECT m.id_zdjecia, m.linia, m.data_czas, m.zmiana, m.id_partii, m.rodzina_kolekcji, m.format, m.strumien,
       p.dostawca_szkliwa
FROM metadane_zdjec m LEFT JOIN erp_partie p USING (id_partii) WHERE m.zbior = 'pula';
-- MES: dzienne odrzuty
SELECT linia, data, sum(plytek) AS plytek, sum(odrzut_plama) AS plama,
       sum(odrzut_pekniecie + odrzut_odprysk + odrzut_odcien + odrzut_wypaczenie) AS inne
FROM mes_sortownia_godz WHERE data BETWEEN DATE '2026-04-01' AND DATE '2026-09-30' GROUP BY ALL;
-- dostawca szkliwa na liniach
SELECT linia, dostawca_szkliwa, min(data), max(data), count(*) FROM erp_partie GROUP BY ALL;
-- zdjęcie z linii 3 od 2026-08-01 z partią SZ-2 (różnica 579 / 578 w tabeli 3): wynik IMG-004092,
-- zdjęcie 2026-08-01 02:05, partia P-260731-L3-C (2026-07-31, zmiana C, SZ-2)
SELECT m.id_zdjecia, m.data_czas, m.id_partii, p.data, p.zmiana, p.dostawca_szkliwa
FROM metadane_zdjec m JOIN erp_partie p USING (id_partii)
WHERE m.zbior = 'pula' AND list_contains(?, m.id_zdjecia)            -- ? = zdjęcia ocenione w Label Studio
  AND m.linia = 3 AND m.data_czas >= '2026-08-01' AND p.dostawca_szkliwa <> 'SZ-3';
```

D1 i D4: `scipy.stats.fisher_exact`; D3: `chi2_contingency` i 5000 permutacji odpowiedzi; D2: bootstrap dni
w każdym okresie.

### Kod: licznik punktów (tabela 5), sonda (tabela 6), rysunek

```python
maska = erode(maska_plytki(obraz)["maska"], 9 × 9)                  # api/api/ai/wady_model/maska.py
ciemne = (medianBlur(szare, 11) − szare > prog) & maska             # prog z siatki 18/25/32/40, wybrany 32
punkty = składowe o polu 3-40 px, boku ≤ 8 px i wypełnieniu ≥ w     # w z siatki 0/0,5/0,6, wybrane 0,6
cechy = siec.forward_head(siec.forward_features(x), pre_logits=True) # v3_aktywne_uczenie, ziarno 0, 1280 cech
LogisticRegression(class_weight="balanced", C=1).fit(cechy_negatywów ∪ k nakłuć)
```

### Kod: douczanie v3_al (tabele 9 i 10) i sprawdziany modelu (tabele 1, 7, 8)

`versions/v3_al/trening.py`: `oceny_haliny` (każde zdjęcie raz), `kandydaci`, `partie_walidacyjne`, `podzial`,
`wagi`, `rozszerz_glowice` (stare wiersze głowicy bez zmian, nowy N(0; 0,01)), `ucz`. Fazy: 3 epoki samej głowicy
(lr 0,001), 3 epoki całej sieci (lr 0,0001). `c3_nowa_wada.analiza_modelu` czyta `predykcje/<model>_test_nowa.csv`,
`predykcje/<model>_test_B.csv`, `wyniki_porownanie.json` (walidacja) i `artefakty.json` v3_al (V1).

## Protokół dodawania nowej klasy wady

Propozycja z 2026-12-10, oparta na tym przypadku. Liczby progów to propozycje do zatwierdzenia przez Grzegorza Lisa.
Po zatwierdzeniu trafiają do `contexts_boundaries/jakosc_bc/zalozenia.yaml` z podpisem kto i kiedy.

1. **Zgłoszenie (kto zgłasza).**
   - Kontroler sortowni odkłada płytkę, której nie umie zakwalifikować, do pojemnika „do decyzji” (instrukcja wad,
     zasada 4).
   - Brygadzista (Halina Mazur) ocenia pojemnik w Label Studio i przy wadzie spoza instrukcji wybiera „inna wada”.
   - Zgłoszeniem jest też sygnał z danych: odpowiedzi „inna wada” skupione na jednej linii albo nagły wzrost jednego
     typu odrzutu w MES bez zmiany pozostałych (jak +0,244 pp „plam” na linii 3).
   - Analityk jakości zbiera zgłoszenia i zakłada sprawę.
2. **Rundy celowane (analityk).**
   - Brygadzista ocenia w Label Studio wszystkie zdjęcia z pojemnika z linii i okresu zgłoszenia, po 100 na rundę.
   - Dochodzą dwie rundy kontrolne po 100: ta sama linia przed zmianą oraz inne linie w tym samym okresie.
   - Partie zbiorów testowych są poza rundami (tu: test_nowa).
3. **Opis wady (analityk).** Analityk sprawdza, co łączy zdjęcia z „inną wadą”: linię, datę, kolekcję, format, zmianę,
   dostawcę i surowce z `erp_partie` i MES. Do tego siatka zdjęć i, jeśli się da, prosta miara wyglądu (tu licznik
   punktów). Każdy związek musi mieć sprawdzian z progiem zapisanym przed rundami (tu D1-D4).
4. **Wniosek do kierownika jakości.** Analityk przedstawia:
   - nazwę i definicję w stylu instrukcji (1-2 zdania i przykład);
   - propozycję kategorii (krytyczna albo główna), decyzji na sortowni i typu odrzutu w MES;
   - przykłady: **co najmniej 20 potwierdzonych zdjęć z co najmniej 5 partii**, z czego 25% partii idzie do walidacji.
     Według sondy L1 recall na partiach walidacyjnych przestaje rosnąć przy 10 przykładach (1,000 wobec 0,875 przy
     5), więc 20 daje dwukrotny zapas. Partie chronią przed nauczeniem się jednej partii zamiast wady;
   - listę zdjęć do ponownego przeglądu: miara wyglądu wysoka, a odpowiedź inna niż „inna wada” (tu 8 zdjęć).
5. **Zatwierdzenie: Grzegorz Lis.**
   - Przegląda przykłady i definicję.
   - Decyduje o kategorii, decyzji na sortowni i typie odrzutu w MES.
   - Wydaje nową wersję instrukcji wad.
   - Bez tego nowa klasa jest tylko kandydatem (`base.NOWE_KLASY`, stan „kandydat”), a wersja z nią nie może
     awansować.
6. **Stanowisko oceny.**
   - Nowa odpowiedź trafia do projektu „Wady płytek” w Label Studio (`stanowisko_oceny.KONFIGURACJA`).
   - Brygadzista albo kierownik jakości przegląda wcześniejsze odpowiedzi „inna wada” z okresu zgłoszenia i listę
     z kroku 4, zapisując nową odpowiedź jako nową anotację. Starych anotacji się nie nadpisuje.
7. **Douczanie bez psucia starych klas (właściciel modelu).**
   - Nowa wersja w `versions/`. Klasa idzie na koniec `klasy`, a pierwsze kolumny znaczą to samo co wcześniej.
   - Nowy wiersz głowicy, stare wiersze bez zmian. Najpierw uczy się sama głowica, potem cała sieć.
   - W uczeniu są wszystkie stare dane (część ucząca treningu i dotychczasowe oceny), żeby model nie zapomniał starych
     klas.
   - Nowa klasa dostaje w losowaniu tyle, ile średnio jedna stara wada.
   - Partie zbiorów testowych są poza uczeniem. Starych klas nie uczy się na partiach zbioru, na którym są oceniane;
     nową klasę wolno, jeśli ten zbiór jej nie ma.
   - Uczy się co najmniej dwa ziarna.
8. **Sprawdzenie przed wdrożeniem.**
   - Nowa klasa: recall na partiach walidacyjnych (V1), a potem raz na zbiorze testowym nowej klasy (N1-N3, Z1).
   - Stare klasy na ich zbiorze testowym: macro-F1 bez spadku ponad 0,02 (S1), żadna klasa bez spadku ponad 10 pp
     (S2), dobre płytki do kontrolera bez wzrostu ponad 3 pp (S3).
   - Walidacja bez spadku ponad 0,05 (S4).
   - Dodatkowo (wniosek z tego raportu): recall wad krytycznych bez spadku w żadnym ziarnie, bo średnia z dwóch ziaren
     ukryła tu spadek odprysków w ziarnie 1.
   - Wynik każdego sprawdzianu trafia do `evals/porownanie.md`, także obalony.
9. **Wdrożenie i nadzór.**
   - Aktywną wersję w `current.yaml` zmienia się dopiero po zatwierdzeniu klasy (krok 5) i przejściu sprawdzianów
     (krok 8).
   - Po wdrożeniu odsetek nowej klasy na sortowni porównuje się z odrzutami w MES z nowym typem odrzutu.
   - Zgłoszenie do dostawcy (tu SZ-3) idzie równolegle, od kroku 3, bo nie zależy od modelu.

Stan tego przypadku: kroki 1-4 i 7-8 są zrobione (ten raport), kroki 5, 6 i 9 czekają na Grzegorza Lisa. Krok 8 nie
przeszedł S3 i dodatkowego warunku dla wad krytycznych.

## Decyzje podjęte bez użytkownika

- **Dwie rundy kontrolne (K1, K2) po 100 zdjęć.** Bez nich nie da się sprawdzić, czy „inna wada” wiąże się z linią 3
  i szkliwem, a nie z samym pojemnikiem. Halina oceniła je tak samo jak rundy celowane: tylko zdjęcia rundy.
- **Kandydaci na nakłucie to „inna wada” z linii 3 od 1 sierpnia.** Reguła jest ustalona przed rundami i oparta na
  zgłoszeniu. Wszystkie 38 takich zdjęć (34 z rund celowanych i 4 z rund active learningu z partii test_nowa, które
  odpadły) wygląda tak samo (rysunek 1). Innej „innej wady” w puli nie było (tabela 3).
- **Etykiet Haliny nie poprawiałem.** Zdjęcia z wysokim licznikiem punktów i inną odpowiedzią (8) są tylko listą do
  przeglądu (krok 6 protokołu), bo poprawianie ich byłoby moją oceną zamiast jej.
- **Klasa jest kandydatem, nie zatwierdzoną klasą**: `base.NOWE_KLASY` ma stan „czeka na zatwierdzenie Grzegorza
  Lisa”, nie jest krytyczna i nie trafiła jeszcze do konfiguracji Label Studio. Model ją ma, bo o to prosiło zadanie.
- **Rozszerzenie kontraktu zamiast jego zmiany**: `ModelWad.klasy` (domyślnie `KLASY`), nowe klasy na końcu.
  Wcześniejsze wersje, pętla active learningu i stare wyniki działają bez zmian. Pętla dalej przyjmuje tylko modele
  z sześcioma klasami, a `porownanie.py` liczy macro-F1 nadal na sześciu klasach.
- **Start od v3 (active learning), dwa ziarna.** `v3_al` dziedziczy po v3 również 7 i 2 zdjęcia z partii test_nowa
  widziane w douczaniu v3. Nowe dane uczenia partii test_nowa nie mają.
- **Na test_nowa oceniłem też v3 (oba ziarna)** jako punkt odniesienia: to jego pierwsza i jedyna ocena na tym zbiorze.
- **Przepis douczania** (3 + 3 epoki, lr, próbkowanie nowej klasy, 25% partii do walidacji) ustaliłem przed uczeniem
  i nie stroiłem.
- **Protokół zapisałem na końcu tego raportu**, a nie w osobnym pliku, bo opiera się na liczbach z tego raportu.

## Pytania

- Do Grzegorza Lisa: czy zatwierdza nakłucie szkliwa jako nową klasę (definicja z `base.NOWE_KLASY`, rysunek 1)? Jaka
  kategoria (krytyczna czy główna) i decyzja na sortowni (odrzut czy klasa II), i czy MES dostaje osobny typ odrzutu?
- Do Grzegorza Lisa: czy przyjmuje progi protokołu (20 przykładów z 5 partii; S1-S4 i warunek dla wad krytycznych)
  do `jakosc_bc/zalozenia.yaml`?
- Do działu zakupów albo produkcji: czy szkliwo SZ-3 na linii 3 można sprawdzić u dostawcy albo porównać z SZ-2 na
  próbnej partii? Tylko tak da się oddzielić szkliwo od innych zmian z 1 sierpnia.
- Do prowadzącego: czy kolejna wersja ma uczyć więcej ziaren i uśredniać je (zespół), żeby stare klasy po douczaniu nie
  zmieniały się w zależności od przebiegu (S3, odpryski w ziarnie 1)?
- Do prowadzącego: czy dodać nakłucie do konfiguracji projektu w Label Studio od razu, czy dopiero po zatwierdzeniu
  przez Grzegorza Lisa (krok 6 protokołu)?
