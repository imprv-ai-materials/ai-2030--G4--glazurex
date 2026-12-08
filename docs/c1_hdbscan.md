# C1: Segmentacja v3 i v4 na 12 cechach zachowania (k-means, UMAP i HDBSCAN)

Data raportu: 2026-12-08 · Wersje: Segmentacja v3 (`versions/v2_kmeans`, k-means k = 5) i Segmentacja v4
(`versions/v2_hdbscan`, UMAP do 10 wymiarów i HDBSCAN, min_cluster_size = 4 000) na tabeli `cechy_segmentacji` dla
t0 = 2026-09-30 · Stan danych: eksport z 2026-09-30

## Wnioski

Na 12 cechach zachowania 213 916 członków Club HDBSCAN po UMAP znalazł przy min_cluster_size = 4 000 (wybór według
reguły zapisanej przed uruchomieniem) 10 segmentów i 2,69% szumu, które według naszych opisów (tabela 8) sięgają od
wykonawców kupujących często chemię i kleje, przez kupujących w e-sklepie z kodami promocji, klientów płytek premium
i jednorazowych klientów salonów, po 1,90% członków, którzy oddali wszystko. To pierwsza segmentacja Glazurexu, która
przeszła sprawdziany stabilności: inne ziarno UMAP daje ARI 0,955 i 0,946, min_samples = 50 daje 0,998, model uczony na
połowie członków 0,822, a model z migawki sprzed roku 0,823, podczas gdy Segmentacja v2 miała w tym ostatnim
sprawdzianie 0,491, a k-means na tych samych 12 cechach (v3) przy innym ziarnie spada do 0,456. Wersja v4 obaliła
jednak hipotezę, którą miała wygrać: silhouette na cechach po standaryzacji bez szumu wynosi 0,113, a k-means na tych
samych członkach 0,226, więc tą miarą k-means lepiej rozdziela grupy (ta miara z natury premiuje okrągłe grupy, jakie
buduje k-means, ale próg zapisaliśmy przed uruchomieniem i wynik zostaje obalony). Dlatego wersję zapisaliśmy
w `versions/v2_hdbscan/` (skaler, UMAP i HDBSCAN z `prediction_data=True`), ale `current.yaml` zostaje `null`.
Marketing może już testować kampanie na stabilnych segmentach, np. wykonawców (S1) i kupujących w e-sklepie z kodami
(S9), ale przed wdrożeniem właściciel segmentacji musi zdecydować, co jest ważniejsze: rozdzielenie grup w silhouette
(wygrywa k-means) czy stabilność i czytelność segmentów (wygrywa HDBSCAN).

## Tabele

**Jak liczymy.** Zbiór oceny to tabela `cechy_segmentacji` dla t0 = 2026-09-30: 213 916 członków bez kont
technicznych i 12 cech z rolą `grupowanie` w `cechy.yaml` (log R, log F, log M, udział e-sklepu, udziały sześciu
kategorii, stopa zwrotów, udział zakupów z kodem promocji; docs/c1_cechy.md). Dwie cechy opisowe z kartoteki (pozyskany
online, karta wykonawcy) nie wchodzą do grupowania ani do miar, tylko do opisu segmentów. Wszystkie 12 cech
standaryzujemy (średnia 0, odchylenie 1).

- **Segmentacja v3** to zwykły k-means z k = 5 na tych 12 cechach (ziarno 0, domyślne ustawienia scikit-learn).
- **Segmentacja v4** najpierw przenosi członków do 10 wymiarów metodą UMAP, która zachowuje sąsiedztwa: kto był blisko
  w 12 cechach, zostaje blisko w 10 wymiarach. Potem HDBSCAN szuka w tych 10 wymiarach gęstych skupisk. Członek spoza
  wszystkich skupisk to **szum** i nie dostaje segmentu (segment −1). UMAP: 30 sąsiadów, `min_dist` = 0,0 (zalecenie
  dokumentacji UMAP do klastrowania), metryka euklidesowa, ziarno 0. HDBSCAN: `min_samples` = 10 dla całej siatki,
  `prediction_data=True`, więc zapisany model może dać segment nowemu członkowi.
- **min_samples.** Domyślnie HDBSCAN przyjmuje `min_samples` równe `min_cluster_size`. Przy 214 tys. członków oznacza
  to tysiące sąsiadów dla każdego członka, więc ustaliłem jedną wartość, 10 (przykład z dokumentacji UMAP o klastrowaniu).
  Sprawdzian 8 pokazuje, że 50 daje prawie to samo.
- **Silhouette** (od −1 do 1, im wyżej, tym wyraźniej rozdzielone grupy) liczymy na 12 cechach po standaryzacji, na
  losowej próbce 20 000 członków (ziarno 0). Dla v4 próbkę losujemy spośród członków spoza szumu, tak jak w poleceniu.
  Dlatego silhouette v4 porównujemy z v3 policzonym na tej samej próbce (kolumna „Silhouette v3 na tych samych
  członkach” i sprawdzian 4), a nie z silhouette v3 na wszystkich członkach.
- **ARI** porównuje dwa podziały tych samych członków: 1 to te same grupy, 0 to zgodność przypadkowa. Szum liczymy
  jako osobną grupę.
- **Reguła wyboru** (zapisana przed uruchomieniem): spośród wariantów z co najmniej 3 klastrami i szumem najwyżej 20%
  bierzemy ten z najwyższym silhouette. Awans do `current.yaml` tylko wtedy, gdy żaden ze sprawdzianów 3-11 nie obali
  wybranej wersji.
- Numer segmentu nadaje algorytm i sam nic nie znaczy. Segmenty v3 i v4 o tym samym numerze to różne grupy.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany, progi, regułę wyboru i regułę awansu zapisałem w opisie
`api/api/ai/segmentacja/evals/ocena_v2_hdbscan.py`, zanim uruchomiłem cokolwiek na tych danych. Wcześniej sprawdziłem
tylko czas i powtarzalność samego UMAP na 30 000 losowych członkach, bez klastrowania. Sprawdzian 3 dotyczy każdego
wariantu siatki, a 4-11 wybranego. Sprawdziany 4-11 uruchomiłem po wpisaniu min_cluster_size = 4 000 w kodzie wersji.

| # | Wersja | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|---|
| 1 | v3 | k-means znajduje strukturę lepszą niż losowy podział | silhouette tej samej próbki z etykietami losowo przemieszanymi, 20 razy (tabela 4) | silhouette v3 ≤ najwyższe z losowych | 0,223 wobec najwyżej −0,003 | nie obalił |
| 2 | v3 | Podział v3 nie zależy od ziarna | ziarna 1-5, ARI z v3 (tabela 5) | którekolwiek ARI < 0,8 | 0,724 / 0,998 / 0,456 / 0,997 / 0,724 | obalił |
| 3 | v4, każdy wariant | Wariant znajduje strukturę lepszą niż losowy podział | silhouette tej samej próbki bez szumu z etykietami losowo przemieszanymi, 20 razy (tabela 2) | silhouette ≤ najwyższe z losowych | od 0,047 do 0,113 wobec najwyżej od −0,019 do −0,006 | nie obalił (każdy wariant) |
| 4 | v4 | HDBSCAN dzieli członków spoza szumu lepiej niż k-means | silhouette v4 i v3 na tej samej próbce członków spoza szumu (tabela 9) | silhouette v4 ≤ silhouette v3 | 0,113 wobec 0,226 | obalił |
| 5 | v4 | Segmenty to coś więcej niż prosta reguła z docs/c1_cechy.md: jeden zakup w salonie, jeden zakup w e-sklepie, co najmniej dwa zakupy | ARI z tym podziałem (tabela 9) | ARI ≥ 0,8 | 0,110 | nie obalił |
| 6 | v4 | Podział nie zależy od ziarna UMAP | cała wersja z ziarnami 1 i 2, ARI z wybraną (tabele 9 i 10) | którekolwiek ARI < 0,8 | 0,955 i 0,946 | nie obalił |
| 7 | v4 | Podział nie zależy od tego, na których członkach model się uczył | model uczony na losowej połowie (106 958 członków) przypisuje wszystkich, ARI z wybraną (tabele 9 i 10) | ARI < 0,8 | 0,822 | nie obalił (blisko progu) |
| 8 | v4 | Podział nie zależy od przyjętego min_samples = 10 | HDBSCAN z min_samples = 50 na tych samych 10 wymiarach, ARI z wybraną (tabele 9 i 10) | ARI < 0,8 | 0,998 | nie obalił |
| 9 | v4 | Segmenty są trwałe w czasie (podział czasowy) | model uczony na migawce 2025-09-30 (213 887 członków, własna standaryzacja i UMAP) przypisuje członków z 2026-09-30, ARI z wybraną (tabele 9 i 10) | ARI < 0,8 | 0,823 | nie obalił (blisko progu) |
| 10 | v4 | Zapisany model daje członkom te same segmenty co dopasowanie | model wczytany z artefaktów przypisuje członków z 2026-09-30, ARI z segmentami z dopasowania (tabela 9) | ARI < 0,9 | 1,000; 100,00% członków w tym samym segmencie | nie obalił, ale słabszy, niż planowałem (niżej) |
| 11 | v4 | Każdy segment to grupa, do której marketing może osobno mówić | liczebności segmentów (tabela 7) | którykolwiek segment poniżej 1% członków | najmniejszy: 4 054 członków, 1,90% | nie obalił |

**Sprawdzian 10 jest słabszy, niż planowałem.** `UMAP.transform` rozpoznaje dane uczące po skrócie (`joblib.hash`)
i zwraca ich zapisane współrzędne bez przeliczania, więc ten sprawdzian potwierdza tylko zapis i odczyt artefaktów.
Przypisywanie nowych członków sprawdzają sprawdziany 7 i 9, w których model przypisuje członków, których nie widział,
oraz kontrola dodatkowa w tabeli 11 (20 000 członków z migawki 2026-08-31, model wczytany z artefaktów).

### Tabela 2. Siatka min_cluster_size (Segmentacja v4)

| min_cluster_size | Klastry | Szum | Największy / najmniejszy klaster | Silhouette bez szumu | Najwyższe z 20 losowych | Silhouette v3 na tych samych członkach | ARI z v3 | ≥ 3 klastry i szum ≤ 20% | Sprawdzian 3 | Czas HDBSCAN, s |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 000 | 19 | 2 325 (1,09%) | 46 287 / 1 214 | 0,047 | −0,019 | 0,226 | 0,326 | tak | nie obalił | 9 |
| 2 000 | 13 | 2 884 (1,35%) | 50 586 / 2 000 | 0,077 | −0,010 | 0,227 | 0,344 | tak | nie obalił | 3 |
| 3 000 | 12 | 2 851 (1,33%) | 50 586 / 3 182 | 0,083 | −0,009 | 0,226 | 0,345 | tak | nie obalił | 3 |
| 4 000 | 10 | 5 762 (2,69%) | 50 586 / 4 054 | 0,113 | −0,008 | 0,226 | 0,353 | tak | nie obalił | 6 |
| 6 000 | 8 | 15 750 (7,36%) | 50 586 / 10 940 | 0,113 | −0,006 | 0,225 | 0,349 | tak | nie obalił | 3 |

Wybrany min_cluster_size: 4 000. Warunki spełniają: 1 000, 2 000, 3 000, 4 000, 6 000. UMAP do 10 wymiarów: 41 s.

Warunki reguły spełniają wszystkie warianty, bo szumu jest mało (1,09-7,36%). Najwyższe silhouette ma
min_cluster_size = 4 000 (0,1132), ale 6 000 ma prawie tyle samo (0,1130) przy prawie trzy razy większym szumie.
Wybór między nimi to w praktyce remis, a 4 000 ma do tego mniej szumu. Każdy wariant ma silhouette niższe niż k-means
na tych samych członkach: dwa razy przy 4 000 i 6 000, prawie pięć razy przy 1 000.

### Tabela 3. Segmenty w siatce: liczebności od największego

| min_cluster_size | Liczebności klastrów (bez szumu) |
|---|---|
| 1 000 | 46 287 / 28 053 / 25 963 / 25 398 / 18 440 / 16 991 / 14 853 / 10 940 / 5 934 / 3 556 / 2 021 / 2 000 / 1 999 / 1 785 / 1 781 / 1 635 / 1 507 / 1 234 / 1 214 |
| 2 000 | 50 586 / 28 053 / 27 750 / 25 398 / 18 440 / 16 991 / 16 181 / 10 940 / 5 934 / 3 556 / 3 182 / 2 021 / 2 000 |
| 3 000 | 50 586 / 28 053 / 27 750 / 25 398 / 18 440 / 16 991 / 16 181 / 10 940 / 5 934 / 4 054 / 3 556 / 3 182 |
| 4 000 | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |
| 6 000 | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 |

Większe min_cluster_size nie tworzy nowych segmentów, tylko łączy albo odrzuca małe: segmenty liczące 50 586, 28 053,
25 398, 18 440 i 10 940 członków powtarzają się w kilku wariantach. Struktura jest więc zagnieżdżona.

### Tabela 4. Linie bazowe: Segmentacja v2 i v3 na 12 cechach

| Wersja | Klastry | Liczebności od największego | Silhouette (próbka 20 000 wszystkich) | Najwyższe z 20 losowych |
|---|---|---|---|---|
| Segmentacja v2 (`v1_rfm_log`), segmenty z R, F, M | 5 | 60 363 / 56 230 / 54 781 / 38 422 / 4 120 | 0,059 | – |
| Segmentacja v3 (`v2_kmeans`), k-means k = 5 na 12 cechach | 5 | 86 059 / 69 651 / 31 200 / 20 767 / 6 239 | 0,223 | −0,003 |

ARI między v2 a v3: 0,174.

Segmentacja v2 dzieliła członków tylko według R, F i M, więc na 12 cechach ma silhouette 0,059. To nowa linia bazowa
dla tego zbioru oceny i tej miary.

### Tabela 5. Segmentacja v3: inne ziarna (sprawdzian 2)

| Ziarno | ARI z v3 | Liczebności od największego |
|---|---|---|
| 1 | 0,724 | 80 249 / 45 217 / 37 034 / 30 900 / 20 516 |
| 2 | 0,998 | 85 997 / 69 660 / 31 196 / 20 763 / 6 300 |
| 3 | 0,456 | 77 372 / 43 528 / 33 921 / 30 850 / 28 245 |
| 4 | 0,997 | 86 238 / 69 494 / 31 193 / 20 761 / 6 230 |
| 5 | 0,724 | 80 259 / 45 217 / 37 024 / 30 900 / 20 516 |

Tak jak Segmentacja v2 (docs/c1_rfm.md, tabela 24), k-means z jednym startem wybiera przy różnych ziarnach różne,
podobnie dobre podziały.

### Tabela 6. Segmentacja v3: profil segmentów

Udziały i stopa zwrotów to średnie, R, F i M to mediany. Skróty kolumn jak w docs/c1_cechy.md, tabela 3.

| Segment | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z jednym zakupem | % pozyskanych online | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | 86 059 | 40,23 | 263 | 2 | 1 761,05 | 0,135 | 0,507 | 0,037 | 0,204 | 0,106 | 0,048 | 0,031 | 0,018 | 0,208 | 36,8 | 27,7 | 2,0 |
| S1 | 69 651 | 32,56 | 119 | 4 | 886,80 | 0,628 | 0,098 | 0,017 | 0,082 | 0,300 | 0,063 | 0,354 | 0,103 | 0,548 | 10,0 | 71,6 | 0,4 |
| S3 | 31 200 | 14,59 | 41 | 14 | 3 247,05 | 0,160 | 0,304 | 0,022 | 0,053 | 0,083 | 0,468 | 0,054 | 0,024 | 0,098 | 3,2 | 15,2 | 57,6 |
| S2 | 20 767 | 9,71 | 170 | 2 | 3 917,90 | 0,198 | 0,111 | 0,574 | 0,121 | 0,090 | 0,018 | 0,025 | 0,030 | 0,159 | 22,0 | 31,4 | 0,4 |
| S4 | 6 239 | 2,92 | 301 | 1 | 0,00 | 0,564 | 0,288 | 0,065 | 0,139 | 0,166 | 0,090 | 0,179 | 0,915 | 0,360 | 59,3 | 50,7 | 0,4 |

Nasz opis, niesprawdzony: S0 to klienci salonów kupujący głównie płytki standard, S1 kupujący w e-sklepie z kodami
(akcesoria, armatura), S3 wykonawcy (chemia i kleje), S2 klienci płytek premium, a S4 ci, którzy oddali prawie wszystko.

### Tabela 7. Segmentacja v4 (`v2_hdbscan`, min_cluster_size = 4 000): profil segmentów

Udziały i stopa zwrotów to średnie, R, F i M to mediany. Segmenty są ułożone od największego, szum na końcu.

| Segment | Członkowie | % | R mediana, dni | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z jednym zakupem | % pozyskanych online | % z kartą wykonawcy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S9 | 50 586 | 23,65 | 118 | 4 | 750,86 | 0,769 | 0,150 | 0,031 | 0,084 | 0,201 | 0,098 | 0,376 | 0,153 | 0,747 | 8,9 | 81,6 | 0,2 |
| S7 | 28 053 | 13,11 | 125 | 4 | 1 430,32 | 0,241 | 0,065 | 0,016 | 0,141 | 0,374 | 0,049 | 0,210 | 0,049 | 0,182 | 4,1 | 49,2 | 1,7 |
| S1 | 27 750 | 12,97 | 42 | 15 | 3 464,11 | 0,117 | 0,339 | 0,023 | 0,052 | 0,079 | 0,449 | 0,050 | 0,020 | 0,050 | 1,6 | 9,1 | 65,5 |
| S6 | 25 398 | 11,87 | 351 | 1 | 1 356,95 | 0,002 | 0,509 | 0,048 | 0,186 | 0,123 | 0,049 | 0,025 | 0,000 | 0,000 | 96,9 | 24,4 | 1,4 |
| S8 | 20 818 | 9,73 | 179 | 2 | 2 383,22 | 0,047 | 0,511 | 0,053 | 0,193 | 0,097 | 0,060 | 0,027 | 0,004 | 0,496 | 0,0 | 26,0 | 1,6 |
| S5 | 18 440 | 8,62 | 331 | 2 | 2 817,21 | 0,065 | 0,545 | 0,041 | 0,186 | 0,099 | 0,053 | 0,023 | 0,002 | 0,001 | 0,1 | 23,6 | 1,8 |
| S2 | 16 181 | 7,56 | 162 | 3 | 5 237,40 | 0,082 | 0,110 | 0,559 | 0,129 | 0,099 | 0,013 | 0,025 | 0,025 | 0,113 | 12,9 | 29,9 | 0,3 |
| S4 | 10 940 | 5,11 | 252 | 1 | 323,28 | 0,997 | 0,331 | 0,023 | 0,164 | 0,204 | 0,061 | 0,125 | 0,003 | 0,002 | 59,6 | 40,1 | 0,9 |
| S3 | 5 934 | 2,77 | 255 | 1 | 1 549,78 | 0,024 | 0,491 | 0,089 | 0,204 | 0,097 | 0,047 | 0,021 | 0,002 | 1,000 | 62,2 | 30,1 | 0,7 |
| S0 | 4 054 | 1,90 | 363 | 1 | 0,00 | 0,503 | 0,307 | 0,077 | 0,136 | 0,164 | 0,088 | 0,162 | 1,000 | 0,297 | 88,0 | 45,0 | 0,3 |
| szum | 5 762 | 2,69 | 234 | 2 | 923,54 | 0,415 | 0,350 | 0,260 | 0,149 | 0,102 | 0,045 | 0,032 | 0,260 | 0,192 | 23,0 | 30,4 | 1,8 |

Te same segmenty co w siatce (suma SHA-256 etykiet): tak.

### Tabela 8. Segmentacja v4: nasze opisy segmentów

Opisy to nasza interpretacja liczb z tabeli 7, a nie sprawdzone etykiety ani persony z warsztatu 2023.

| Segment | Członkowie | Nasz opis (niesprawdzony) | Liczby, na których stoi opis (tabela 7) |
|---|---|---|---|
| S9 | 50 586 | e-sklep z kodami promocji: akcesoria, częste zwroty | e-sklep 0,769, kody 0,747, akcesoria 0,376, zwroty 0,153; 81,6% pozyskanych online |
| S7 | 28 053 | armatura i akcesoria, głównie w salonie | armatura 0,374, akcesoria 0,210, e-sklep 0,241 |
| S1 | 27 750 | wykonawcy: częste zakupy, chemia i kleje | F 15, chemia 0,449, R 42 dni; 65,5% z kartą wykonawcy |
| S6 | 25 398 | jeden zakup w salonie bez kodu, płytki standard, dawno | 96,9% z jednym zakupem, e-sklep 0,002, kody 0,000, płytki standard 0,509, R 351 dni |
| S8 | 20 818 | wracający klienci salonów, co drugi zakup z kodem | F 2, 0,0% z jednym zakupem, kody 0,496, e-sklep 0,047 |
| S5 | 18 440 | wracający klienci salonów bez kodów, dawno | F 2, kody 0,001, płytki standard 0,545, R 331 dni |
| S2 | 16 181 | płytki premium, największy koszyk | płytki premium 0,559, M 5 237,40 zł |
| S4 | 10 940 | drobne zakupy wyłącznie w e-sklepie, bez kodu | e-sklep 0,997, M 323,28 zł, kody 0,002 |
| S3 | 5 934 | zawsze z kodem promocji, w salonie | kody 1,000, e-sklep 0,024 |
| S0 | 4 054 | oddali wszystko | stopa zwrotów 1,000, M 0,00 zł |
| szum | 5 762 | bez segmentu | mieszanka; płytek premium więcej ma tylko S2 (0,260 wobec 0,559), a zwrotów tylko S0 (0,260 wobec 1,000) |

Według naszego odczytu tabeli 7 segmenty S6, S8, S5 i S3 różnią się głównie tym, czy członek kupił raz i jak często
używa kodu (nigdy, mniej więcej co drugi raz albo zawsze), czyli cechami o kilku możliwych wartościach, przed którymi
ostrzegał docs/c1_cechy.md. Sprawdzian 5 pokazuje jednak, że segmenty nie sprowadzają się do prostej reguły „jeden
zakup w salonie / w e-sklepie / więcej zakupów” (ARI 0,110). Z Segmentacją v3 v4 zgadza się w ARI 0,353 (tabela 2).
Jak segmenty jednej wersji rozkładają się na segmenty drugiej, nie sprawdzaliśmy.

### Tabela 9. Segmentacja v4: sprawdziany 4-11

| Sprawdzian | Co | Wynik | Werdykt |
|---|---|---|---|
| 4 | silhouette v4 / v3 na tej samej próbce bez szumu | 0,113 / 0,226 | obalił |
| 5 | ARI z prostą regułą (jeden zakup w salonie / w e-sklepie / co najmniej dwa) | 0,110 | nie obalił |
| 6 | ziarno UMAP 1: ARI; klastry; szum | 0,955; 10; 3,74% | nie obalił |
| 6 | ziarno UMAP 2: ARI; klastry; szum | 0,946; 10; 1,97% | nie obalił |
| 7 | uczony na losowej połowie, przypisuje wszystkich: ARI; klastry; szum | 0,822; 8; 9,42% | nie obalił |
| 8 | min_samples = 50: ARI; klastry; szum | 0,998; 10; 2,65% | nie obalił |
| 9 | uczony na 2025-09-30, przypisuje członków z 2026-09-30: ARI; klastry; szum | 0,823; 11; 4,64% | nie obalił |
| 10 | model wczytany z artefaktów: ARI; klastry; szum | 1,000; 10; 2,69% | nie obalił |
| 10 | członkowie z tym samym segmentem po wczytaniu, % | 100,00 | nie obalił |
| 11 | najmniejszy klaster (członkowie, % zbioru oceny) | 4 054 (1,90%) | nie obalił |

### Tabela 10. Segmentacja v4: liczebności w sprawdzianach stabilności

| Wariant | Liczebności od największego (bez szumu) |
|---|---|
| wybrana (ziarno 0) | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |
| ziarno UMAP 1 | 50 040 / 26 977 / 26 450 / 24 815 / 20 527 / 18 656 / 17 503 / 10 399 / 6 538 / 4 021 |
| ziarno UMAP 2 | 50 546 / 28 254 / 27 635 / 24 492 / 19 689 / 18 427 / 17 114 / 12 969 / 6 523 / 4 054 |
| uczona na połowie | 48 094 / 28 524 / 28 492 / 23 281 / 20 563 / 18 038 / 15 231 / 11 547 |
| min_samples = 50 | 50 586 / 28 187 / 27 750 / 25 398 / 20 790 / 18 440 / 16 182 / 10 931 / 5 934 / 4 054 |
| uczona na 2025-09-30 | 47 135 / 29 375 / 26 115 / 24 641 / 19 428 / 17 738 / 13 531 / 11 388 / 6 880 / 4 086 / 3 667 |
| wczytana z artefaktów | 50 586 / 28 053 / 27 750 / 25 398 / 20 818 / 18 440 / 16 181 / 10 940 / 5 934 / 4 054 |

Model uczony na połowie członków albo na migawce sprzed roku odtwarza 8-11 segmentów o podobnych liczebnościach,
ale ma więcej szumu (9,42% i 4,64% wobec 2,69%). Oba ARI (0,822 i 0,823) leżą tuż nad progiem 0,8.

### Tabela 11. Artefakty wybranej wersji i kontrola odtworzenia

Artefakty leżą w `api/api/ai/segmentacja/versions/v2_hdbscan/artefakty/` (poza gitem, bo mają ponad 200 MB) i w MLflow
(eksperyment `segmentacja`, przebieg `v2_hdbscan`, katalog `model`). Sumy SHA-256 i liczebności segmentów zapisuje
`versions/v2_hdbscan/artefakty.json` (w gicie).

| Plik | Rozmiar, MB | SHA-256 (początek) |
|---|---|---|
| `skaler.joblib` | 0,0 | 5dec19c8e6db00f1 |
| `umap_10d.joblib` | 164,7 | f7896993d7f2adfb |
| `hdbscan.joblib` | 38,6 | af332e95985a7239 |
| `indeks_uczacy.joblib` | 0,8 | ca291849b22cbafb |

Kontrola dodatkowa, dopisana po etapie 2 i niebędąca sprawdzianem: model uczony od nowa tym samym kodem porównany
z zapisanym.

| Co | Wynik |
|---|---|
| Te same segmenty członków uczących (SHA-256) | tak |
| Plik `skaler.joblib` identyczny co do bajtu | tak |
| Plik `umap_10d.joblib` identyczny co do bajtu | nie |
| Plik `hdbscan.joblib` identyczny co do bajtu | tak |
| Plik `indeks_uczacy.joblib` identyczny co do bajtu | tak |
| Największa różnica współrzędnych UMAP dla 20 000 członków z 2026-08-31 | 0,000000 |
| Ci sami członkowie z 2026-08-31 w tym samym segmencie, % | 100,00 |

Odtworzony plik UMAP różni się w bajtach, ale daje dla nowych członków te same współrzędne i segmenty, więc artefakty
można bezpiecznie odtworzyć kodem wersji.

### Mapa 2D

Mapa: [`docs/img/c1_hdbscan_mapa_2d.html`](img/c1_hdbscan_mapa_2d.html), 6,3 MB, 213 916 punktów w widoku ogólnym
i próbka 30 000 w panelach. Stronę otwierasz w przeglądarce. Wykresy Plotly ładują bibliotekę z sieci (CDN), więc bez
internetu mapa się nie wyświetli, a tabela tak.

Mapa to osobny UMAP do 2 wymiarów z tymi samymi ustawieniami i ziarnem. Kolory segmentów pochodzą z HDBSCAN na
10 wymiarach, więc na mapie segmenty mogą się częściowo nakładać (S2, S5, S6). Widać na niej, że wykonawcy (S1),
kupujący w e-sklepie z kodami (S9), drobni klienci e-sklepu (S4), „zawsze z kodem” (S3) i ci, którzy oddali wszystko
(S0), leżą osobno, a klienci salonów (S2, S5, S6, S8) razem z S7 tworzą jeden ciągły obszar.

Kolory: paleta referencyjna ze skilla dataviz w stałej kolejności (segmenty od największego). Walidator palety
odrzuca 8 kolorów na wykresie punktowym, na którym każda para kolorów może leżeć obok siebie (najgorsza para dla
zaburzeń widzenia barw ΔE 3,2, dla zwykłego widzenia 7,1), a przepuszcza pierwsze trzy (ΔE 9,2 i 24,0 w trybie jasnym,
9,4 i 20,9 w ciemnym). Dlatego segmentu na widoku ogólnym nie rozpoznaje się po samym kolorze: numer stoi przy środku
segmentu, jest legenda, opis po najechaniu myszą i osobny panel dla każdego segmentu w jednym kolorze. Dwa najmniejsze
segmenty (S3 i S0) mają szary kolor „pozostałych”. Strona ma tryb ciemny według ustawień systemu.

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium. W bazie muszą być `konta_techniczne`, `rfm` dla 2026-09-30
i `cechy_segmentacji` dla 2026-09-30 (docs/c1_rfm.md i docs/c1_cechy.md):

```bash
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap siatka        # tabele 2-6, ok. 6 min
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap wybrana       # tabele 7-11 i mapa, ok. 11 min
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap odtworzenie   # kontrola w tabeli 11
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.ocena_v2_hdbscan --etap mapa          # sama mapa
PYTHONPATH=api poetry run python -m api.ai.segmentacja.versions.v2_hdbscan.model --t0 2026-09-30   # same artefakty
poetry run pypyr start_mlflow                                                                       # osobny terminal
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.zapis_mlflow --wersja v2_kmeans --wersja v2_hdbscan
```

Etap `wybrana` sprawdza, czy `MIN_CLUSTER_SIZE` w `versions/v2_hdbscan/model.py` jest tym, który wybrała siatka, i czy
dopasowanie od nowa daje te same segmenty co siatka (suma SHA-256 etykiet, tabela 9). Wynik obu etapów trafia do
`api/api/ai/segmentacja/evals/wyniki_v2_hdbscan.json`, tabele do `evals/tabele_v2_hdbscan.md`, a mapa do
`docs/img/c1_hdbscan_mapa_2d.html`. Testy wersji, reguły wyboru i zapisu w MLflow:
`api/tests/test_segmentacja_v2_hdbscan.py` i `api/tests/test_zapis_mlflow.py` (`poetry run pytest api/tests`).

**Skąd pochodzi każda liczba.** Tabela 1 zbiera wyniki tabel 2-11, a tabela 8 cytuje tabelę 7. Pozostałe tabele
generuje `ocena_v2_hdbscan.py` (funkcje z `tabele_v2_hdbscan.py`):

| Tabela | Funkcja w `ocena_v2_hdbscan.py` |
|---|---|
| 2, 3 | `etap_siatka` (pętla po `SIATKA`), `opis_podzialu`, `silhouette`, `silhouette_losowe`, `wybierz` |
| 4, 5, 6 | `etap_siatka` (Segmentacja v3 i v2), `profil` |
| 7, 9, 10 | `etap_wybrana`, `profil`, `prosta_regula`, `opis_podzialu` |
| 11 | `Model.zapisz` w `versions/v2_hdbscan/model.py`, `etap_odtworzenie` |
| mapa | `mapa` i `etap_mapa`; strona: `evals/mapa.py` |

**Walidacja palety** (skill dataviz, `scripts/validate_palette.js`):

```bash
node scripts/validate_palette.js "#2a78d6,#eb6834,#1baf7a,#eda100,#e87ba4,#008300,#6250d6,#e34948" --mode light --pairs all
node scripts/validate_palette.js "#2a78d6,#eb6834,#1baf7a" --mode light --pairs all
node scripts/validate_palette.js "#3987e5,#d95926,#199e70" --mode dark --pairs all
```
