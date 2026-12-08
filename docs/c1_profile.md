# C1: Profile segmentów Segmentacji v4 (`v2_hdbscan`) i opis szumu

Data raportu: 2026-12-08 · Wersja: Segmentacja v4 (`versions/v2_hdbscan`, min_cluster_size = 4 000), segmenty zapisanego
modelu na tabeli `cechy_segmentacji` dla t0 = 2026-09-30 · Stan danych: eksport z 2026-09-30

## Wnioski

Dziesięć segmentów v4 (213 916 członków) różni się każdą badaną miarą znacznie bardziej niż segmenty losowe
(sprawdzian 2): AOV od 249,29 zł (S9) do 2 270,00 zł (S2) przy rozpiętości losowej najwyżej 50,35 zł, marża od 21,63%
(S9) do 40,51% (S2), udział e-sklepu od 0,19% (S6) do 99,11% (S4), a cechy spoza grupowania także: karta wykonawcy od
0,23% (S9) do 65,50% (S1), pozyskani online od 9,11% (S1) do 81,61% (S9). Marża na członka sięga od 158,40 zł (S4) do
2 745,08 zł (S2) przy 764,62 zł średnio dla członków z segmentem, a 5 medoidów każdego segmentu to członkowie typowi:
każdy ma co najmniej 9 z 12 cech w rozstępie międzykwartylowym swojego segmentu (sprawdzian 3). Szum (5 762 członków,
2,69%) nie skupia kont z sygnałem ryzyka: ma je 6,53% członków szumu wobec 5,86% członków z segmentem (sprawdzian 5
obalił), choć zablokowanych członków jest w nim 1,06% wobec 0,28%, a etykiet nadużyć 0,62% wobec 0,36% (sprawdzian 4).
Szum wyróżniają zakupy: 57,32% jego członków zwróciło część wartości (wobec 21,58%), u 23,50% płytki premium to ponad
połowa wartości (wobec 5,43%), a stopa zwrotów wynosi 37,08% (wobec 4,12%). Dla Glazurexu znaczy to, że szum to
głównie konta z nietypowym koszykiem i częściowymi zwrotami, a nie konta do blokowania, a najwięcej sygnałów ryzyka
ma S4 (13,03% członków), czego nie sprawdzaliśmy osobnym sprawdzianem i co warto przekazać zespołowi ryzyka.

## Tabele

**Jak liczymy.** Członkowie to 213 916 członków z tabeli `cechy_segmentacji` dla t0 = 2026-09-30 (bez kont
technicznych), a segment to przypisanie zapisanego modelu `v2_hdbscan` (docs/c1_hdbscan.md). Zakupy to transakcje
z okna 2024-10-01 - 2026-09-30, a zwroty to zwroty tych transakcji zgłoszone do t0.

- **AOV** to suma wartości netto transakcji segmentu podzielona przez liczbę transakcji (przed zwrotami). Obok mediana
  AOV członka.
- **Marża** to suma `marza_pln` transakcji podzielona przez ich wartość netto (przed zwrotami). Obok marża w zł na
  członka.
- **Udział e-sklepu** (online) to wartość netto zamówień e-sklepu podzielona przez wartość netto wszystkich zakupów
  segmentu. **Stopa zwrotów** to wartość netto zwrotów podzielona przez wartość netto zakupów. **Udział promocji** to
  odsetek transakcji z kodem promocji.
- **Kanał pozyskania i karta wykonawcy** pochodzą z kartoteki Club (stan na dzień eksportu, czyli na t0) i nie
  wchodziły do grupowania.
- **Top 5 kategorii** to udział kategorii w wartości netto pozycji segmentu (siedem kategorii, z meblami).
- **Medoid** to członek o najmniejszej sumie odległości do wszystkich członków swojego segmentu, liczonej na 12 cechach
  po standaryzacji (tej samej co w modelu). Pięć medoidów to pięciu najbardziej typowych członków. „Śr. odległość” to
  ich średnia odległość od członków segmentu, a „cechy w IQR” to liczba cech (z 12) między 25. a 75. percentylem
  segmentu.
- **Szum** to członkowie, których HDBSCAN nie przypisał do żadnego segmentu. Opisujemy go tymi samymi miarami oraz
  cechami kont: status członka Club i konta e-sklepu (stan na dzień eksportu), e-mail jednorazowy, urządzenie
  współdzielone, operacje punktowe z okna i potwierdzona etykieta nadużycia. Członek łączy się z urządzeniem przez
  zamówienia e-sklepu, operacje punktowe albo zdarzenia ryzyka. Urządzenie jest współdzielone, gdy łączy się z co
  najmniej dwoma członkami albo dwoma kontami e-sklepu. **Sygnał ryzyka** to którekolwiek z: status członka inny niż
  aktywny, konto e-sklepu inne niż aktywne, urządzenie współdzielone, etykieta nadużycia.
- Segmenty mają tylko numery nadane przez model (te same co w docs/c1_hdbscan.md), bez nazw.

### Tabela 1. Sprawdziany

Definicje miar, sposób liczenia medoidów i hipotezy 1-5 z progami zapisałem w opisie
`api/api/ai/segmentacja/evals/profile_v2_hdbscan.py` przed pierwszym uruchomieniem. Z docs/c1_hdbscan.md znałem już
profil szumu na 12 cechach, ale nie cechy kont. Po pierwszym uruchomieniu dopisałem do kodu tylko opis typów kont
(status, konto, karta) i krzyżówkę dwóch wzorców zakupów w szumie. To opis, a nie sprawdzian, i nie zmienia liczb
sprawdzianów.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Miary liczone z surowych tabel zgadzają się z tabelą `cechy_segmentacji` | AOV, udział e-sklepu, stopa zwrotów i udział promocji każdego segmentu i szumu liczone dwiema drogami (tabela 16) | różnica ponad 0,01 pp albo 0,01 zł | największa różnica 0,000000 | nie obalił |
| 2 | Segmenty różnią się miarami, także spoza grupowania | rozpiętość miary między segmentami wobec 200 losowych przemieszań segmentów (tabela 16) | rozpiętość ≤ najwyższa z losowych, dla danej miary | dla każdej z 7 miar rozpiętość wielokrotnie większa od najwyższej losowej, np. AOV 2 020,71 zł wobec 50,35 zł, karta wykonawcy 65,27 pp wobec 1,92 pp | nie obalił (każda miara) |
| 3 | Medoidy to typowi członkowie swoich segmentów | liczba cech medoidu (z 12) między 25. a 75. percentylem segmentu, 50 medoidów (tabele 5-14) | którykolwiek medoid ma mniej niż 6 z 12 | najmniej 9, mediana 11,5 | nie obalił |
| 4 | Szum różni się od członków z segmentem cechami kont | odsetek cechy w szumie wobec 1 000 losowych grup po 5 762 członków z segmentem (tabela 15) | odsetek w szumie między 0,5. a 99,5. percentylem losowych grup, osobno dla każdej cechy | szum wyróżnia się 8 z 11 cech (więcej zablokowanych członków, nieaktywnych kont e-sklepu i etykiet nadużyć; mniej kont e-sklepu i operacji punktowych każdego typu); nie wyróżnia się e-mailem jednorazowym, urządzeniem współdzielonym ani łącznym sygnałem ryzyka | nie obalił dla 8 cech, obalił dla 3 |
| 5 | Szum skupia konta z sygnałem ryzyka | odsetek kont z sygnałem ryzyka w szumie wobec członków z segmentem (tabela 15) | odsetek w szumie mniejszy niż dwukrotność odsetka wśród członków z segmentem | 6,53% wobec 5,86% (iloraz 1,11) | obalił |


### Tabela 2. Segmenty w liczbach

| Miara | S9 | S7 | S1 | S6 | S8 | S5 | S2 | S4 | S3 | S0 | szum | Wszyscy z segmentem |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Członkowie | 50 586 | 28 053 | 27 750 | 25 398 | 20 818 | 18 440 | 16 181 | 10 940 | 5 934 | 4 054 | 5 762 | 208 154 |
| AOV netto, zł (suma netto / transakcje) | 249,29 | 491,59 | 292,85 | 1 616,10 | 1 174,82 | 1 440,06 | 2 270,00 | 321,62 | 1 279,45 | 803,05 | 979,73 | 560,73 |
| AOV netto, mediana członka, zł | 218,95 | 428,20 | 244,36 | 1 334,91 | 996,59 | 1 239,95 | 2 050,99 | 242,12 | 1 140,19 | 383,54 | 692,63 | 447,70 |
| Marża, % wartości netto | 21,63 | 32,56 | 23,25 | 31,68 | 30,49 | 31,46 | 40,51 | 31,47 | 28,19 | 30,81 | 32,32 | 30,40 |
| Marża na członka, zł | 233,59 | 601,99 | 999,69 | 531,87 | 908,55 | 1 073,40 | 2 745,08 | 158,40 | 539,90 | 281,68 | 704,15 | 764,62 |
| Sprzedaż netto na członka, zł | 1 079,85 | 1 848,77 | 4 299,34 | 1 679,03 | 2 979,54 | 3 412,10 | 6 776,76 | 503,33 | 1 915,51 | 914,18 | 2 178,98 | 2 515,54 |
| Transakcje na członka | 4,33 | 3,76 | 14,68 | 1,04 | 2,54 | 2,37 | 2,99 | 1,56 | 1,50 | 1,14 | 2,22 | 4,49 |
| Udział e-sklepu w wartości, % | 71,56 | 21,84 | 10,85 | 0,19 | 3,30 | 4,33 | 6,40 | 99,11 | 1,24 | 16,64 | 16,90 | 15,55 |
| Stopa zwrotów (wartość), % | 15,75 | 5,14 | 2,29 | 0,02 | 0,40 | 0,28 | 3,07 | 0,66 | 0,19 | 100,00 | 37,08 | 4,12 |
| Transakcje z kodem promocji, % | 74,70 | 19,01 | 4,80 | 0,02 | 49,18 | 0,14 | 12,27 | 0,41 | 99,92 | 32,37 | 22,34 | 26,31 |
| Pozyskani online (e-sklep, kampania social, aplikacja), % | 81,61 | 49,20 | 9,11 | 24,42 | 25,97 | 23,65 | 29,93 | 40,07 | 30,06 | 45,02 | 30,44 | 41,52 |
| Karta wykonawcy, % | 0,23 | 1,74 | 65,50 | 1,39 | 1,63 | 1,84 | 0,26 | 0,92 | 0,69 | 0,27 | 1,80 | 9,61 |
| R, mediana, dni | 118 | 125 | 42 | 351 | 179 | 331 | 162 | 252 | 255 | 363 | 234 | 159 |
| F, mediana | 4 | 4 | 15 | 1 | 2 | 2 | 3 | 1 | 1 | 1 | 2 | 3 |
| M, mediana, zł | 750,86 | 1 430,32 | 3 464,11 | 1 356,95 | 2 383,22 | 2 817,21 | 5 237,40 | 323,28 | 1 549,78 | 0,00 | 923,54 | 1 543,05 |

### Tabela 3. Kanał pozyskania, % członków

| Segment | salon, % | e-sklep, % | polecenie, % | kampania social, % | targi budowlane, % | aplikacja, % |
|---|---|---|---|---|---|---|
| S9 | 14,2 | 55,8 | 4,0 | 21,4 | 0,2 | 4,4 |
| S7 | 41,0 | 38,5 | 9,4 | 1,6 | 0,4 | 9,0 |
| S1 | 76,6 | 7,9 | 5,4 | 0,7 | 8,9 | 0,4 |
| S6 | 67,0 | 17,5 | 5,8 | 4,5 | 2,7 | 2,4 |
| S8 | 65,4 | 18,5 | 5,8 | 5,1 | 2,8 | 2,4 |
| S5 | 67,9 | 16,6 | 5,5 | 4,8 | 2,9 | 2,2 |
| S2 | 52,7 | 28,0 | 16,8 | 1,1 | 0,6 | 0,9 |
| S4 | 49,6 | 29,4 | 8,9 | 4,9 | 1,5 | 5,8 |
| S3 | 60,4 | 20,8 | 6,8 | 6,4 | 2,7 | 2,8 |
| S0 | 46,2 | 32,5 | 6,9 | 9,1 | 1,9 | 3,4 |
| szum | 58,2 | 23,9 | 9,4 | 4,3 | 1,9 | 2,3 |
| wszyscy z segmentem | 49,2 | 30,2 | 6,8 | 7,7 | 2,4 | 3,6 |

### Tabela 4. Top 5 kategorii, % wartości netto pozycji

| Segment | 1. | 2. | 3. | 4. | 5. |
|---|---|---|---|---|---|
| S9 | akcesoria 38,2% | armatura 19,6% | płytki standard 15,1% | chemia i kleje 9,8% | ceramika sanitarna 8,3% |
| S7 | armatura 36,8% | akcesoria 21,0% | ceramika sanitarna 14,4% | meble 14,0% | płytki standard 7,1% |
| S1 | chemia i kleje 41,7% | płytki standard 34,9% | armatura 8,5% | ceramika sanitarna 5,7% | akcesoria 5,4% |
| S6 | płytki standard 52,0% | ceramika sanitarna 18,8% | armatura 10,9% | meble 5,6% | płytki premium 5,4% |
| S8 | płytki standard 51,2% | ceramika sanitarna 19,6% | armatura 9,5% | płytki premium 6,2% | meble 5,6% |
| S5 | płytki standard 54,3% | ceramika sanitarna 18,4% | armatura 9,9% | meble 5,5% | chemia i kleje 5,2% |
| S2 | płytki premium 55,5% | ceramika sanitarna 13,8% | płytki standard 10,6% | armatura 9,8% | meble 6,7% |
| S4 | płytki standard 34,4% | armatura 20,0% | ceramika sanitarna 16,8% | akcesoria 11,4% | meble 9,1% |
| S3 | płytki standard 48,4% | ceramika sanitarna 19,2% | płytki premium 11,4% | armatura 9,7% | meble 5,2% |
| S0 | płytki standard 39,1% | ceramika sanitarna 15,7% | płytki premium 12,8% | armatura 12,8% | akcesoria 7,1% |
| szum | płytki standard 44,9% | ceramika sanitarna 16,5% | płytki premium 15,0% | armatura 9,7% | meble 6,0% |
| wszyscy z segmentem | płytki standard 31,0% | płytki premium 14,8% | armatura 13,4% | ceramika sanitarna 13,3% | chemia i kleje 13,1% |

Kolumna „wszyscy z segmentem” liczy 208 154 członków bez szumu. Udziały kanałów i kategorii w wierszu sumują się do 100%
(w tabeli 4 tylko pięć największych kategorii).

### Tabela 5. Segment S9

Członkowie: 50 586 (23,65% zbioru). AOV 249,29 zł netto, marża 21,63%, e-sklep 71,56% wartości, zwroty 15,75%, kod promocji w 74,70% transakcji, karta wykonawcy 0,23%, pozyskani online 81,61%.

Top 5 kategorii (udział w wartości netto pozycji): akcesoria 38,2%; armatura 19,6%; płytki standard 15,1%; chemia i kleje 9,8%; ceramika sanitarna 8,3%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0277947` | 2,989 | 12 | 123 | 5 | 784,13 | 185,83 | 21,4 | 80,9 | 15,6 | 60,0 | e-sklep | standard |
| 2 | `C0058089` | 3,045 | 11 | 75 | 5 | 973,26 | 223,35 | 15,7 | 72,9 | 12,8 | 80,0 | e-sklep | standard |
| 3 | `C0171574` | 3,074 | 11 | 119 | 6 | 1 109,73 | 230,86 | 20,6 | 85,3 | 19,9 | 66,7 | e-sklep | standard |
| 4 | `C0117075` | 3,082 | 12 | 96 | 4 | 833,61 | 230,04 | 19,2 | 66,2 | 9,4 | 75,0 | e-sklep | standard |
| 5 | `C0256175` | 3,084 | 12 | 145 | 5 | 638,68 | 157,07 | 24,0 | 76,7 | 18,7 | 60,0 | kampania social | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-04-15 16:23 | e-sklep | – | 145,04 | 26,38 | REMONT25 | płytki standard 145,04 | 145,04 (2025-04-30) |
| 1 | 2025-06-08 08:22 | e-sklep | – | 64,90 | 5,64 | LATO20 | ceramika sanitarna 64,90 | – |
| 1 | 2025-09-01 18:36 | e-sklep | – | 120,81 | 1,03 | JESIEN20 | chemia i kleje 120,81 | – |
| 1 | 2026-03-25 13:16 | salon | S42 | 177,22 | 39,51 | – | armatura 177,22 | – |
| 1 | 2026-05-30 07:03 | e-sklep | – | 421,20 | 126,36 | – | akcesoria 421,20 | – |
| 2 | 2024-12-07 21:18 | e-sklep | – | 143,49 | 10,94 | SWIETA10 | ceramika sanitarna 143,49 | 143,49 (2024-12-16) |
| 2 | 2025-03-19 18:04 | salon | S38 | 302,71 | 20,98 | WIOSNA20 | armatura 302,71 | – |
| 2 | 2025-04-26 11:15 | e-sklep | – | 241,11 | 41,74 | REMONT25 | akcesoria 241,11 | – |
| 2 | 2026-07-11 22:11 | e-sklep | – | 307,13 | 64,78 | WAKACJE15 | akcesoria 307,13 | – |
| 2 | 2026-07-17 20:55 | e-sklep | – | 122,31 | 37,42 | – | płytki standard 122,31 | – |
| 3 | 2025-05-16 12:19 | salon | S39 | 203,55 | 37,90 | MAJOWKA15 | płytki standard 203,55 | – |
| 3 | 2025-09-12 22:49 | e-sklep | – | 142,46 | 7,93 | JESIEN20 | ceramika sanitarna 142,46 | – |
| 3 | 2025-09-15 21:10 | e-sklep | – | 377,39 | 90,62 | JESIEN20 | akcesoria 377,39 | – |
| 3 | 2026-02-21 13:22 | e-sklep | – | 289,72 | 63,71 | – | armatura 289,72 | – |
| 3 | 2026-04-02 19:59 | e-sklep | – | 96,61 | 32,55 | – | płytki standard 96,61 | – |
| 3 | 2026-06-03 14:18 | e-sklep | – | 275,41 | 52,79 | LATO20 | akcesoria 275,41 | 275,41 (2026-06-12) |
| 4 | 2025-06-16 14:45 | e-sklep | – | 267,98 | 44,40 | LATO20 | meble 267,98 | – |
| 4 | 2025-09-23 19:06 | e-sklep | – | 254,56 | 52,92 | – | armatura 254,56 | – |
| 4 | 2026-02-20 18:42 | salon | S02 | 311,07 | 64,42 | ZIMA15 | akcesoria 311,07 | – |
| 4 | 2026-06-26 10:16 | e-sklep | – | 86,56 | 14,65 | LATO20 | akcesoria 86,56 | 86,56 (2026-07-03) |
| 5 | 2025-08-23 18:35 | salon | S33 | 183,33 | 32,72 | LATO25 | płytki standard 183,33 | – |
| 5 | 2025-11-27 20:54 | e-sklep | – | 146,68 | 18,74 | BLACK30 | armatura 146,68 | 146,68 (2025-12-03) |
| 5 | 2025-12-30 14:48 | e-sklep | – | 142,75 | 60,65 | – | akcesoria 142,75 | – |
| 5 | 2026-02-07 12:16 | e-sklep | – | 202,81 | 34,94 | ZIMA15 | meble 202,81 | – |
| 5 | 2026-05-08 19:56 | e-sklep | – | 109,79 | 41,05 | – | akcesoria 109,79 | – |

### Tabela 6. Segment S7

Członkowie: 28 053 (13,11% zbioru). AOV 491,59 zł netto, marża 32,56%, e-sklep 21,84% wartości, zwroty 5,14%, kod promocji w 19,01% transakcji, karta wykonawcy 1,74%, pozyskani online 49,20%.

Top 5 kategorii (udział w wartości netto pozycji): armatura 36,8%; akcesoria 21,0%; ceramika sanitarna 14,4%; meble 14,0%; płytki standard 7,1%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0084743` | 2,379 | 12 | 74 | 4 | 1 504,90 | 376,23 | 35,1 | 18,9 | 0,0 | 25,0 | e-sklep | standard |
| 2 | `C0331571` | 2,389 | 11 | 113 | 4 | 1 424,86 | 356,21 | 31,3 | 12,8 | 0,0 | 25,0 | e-sklep | standard |
| 3 | `C0081499` | 2,403 | 12 | 100 | 4 | 1 516,17 | 379,04 | 31,7 | 23,0 | 0,0 | 25,0 | salon | wykonawca |
| 4 | `C0319189` | 2,408 | 12 | 109 | 4 | 1 501,82 | 375,45 | 33,2 | 8,1 | 0,0 | 25,0 | aplikacja | standard |
| 5 | `C0301785` | 2,415 | 11 | 79 | 4 | 2 209,97 | 552,49 | 31,8 | 19,6 | 0,0 | 25,0 | e-sklep | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2024-11-02 09:36 | salon | S28 | 458,82 | 181,69 | – | akcesoria 230,56; armatura 207,16; ceramika sanitarna 21,10 | – |
| 1 | 2025-07-17 21:15 | e-sklep | – | 64,16 | 25,84 | WAKACJE15 | akcesoria 64,16 | – |
| 1 | 2025-10-04 09:30 | e-sklep | – | 220,17 | 64,28 | – | armatura 220,17 | – |
| 1 | 2026-07-18 17:46 | salon | S28 | 761,75 | 256,28 | – | meble 388,95; armatura 194,05; ceramika sanitarna 178,75 | – |
| 2 | 2024-12-09 16:44 | salon | S26 | 524,37 | 194,54 | – | akcesoria 230,68; ceramika sanitarna 198,61; meble 95,08 | – |
| 2 | 2025-10-23 02:10 | e-sklep | – | 182,53 | 54,76 | – | meble 88,67; płytki premium 47,14; ceramika sanitarna 27,99; armatura 18,73 | – |
| 2 | 2026-04-03 17:18 | salon | S26 | 454,01 | 103,05 | REMONT25 | armatura 393,28; meble 60,73 | – |
| 2 | 2026-06-09 14:18 | salon | S26 | 263,95 | 93,55 | – | meble 158,59; armatura 105,36 | – |
| 3 | 2024-11-13 09:39 | e-sklep | – | 149,67 | 47,78 | – | armatura 149,67 | – |
| 3 | 2025-09-06 18:32 | e-sklep | – | 198,96 | 78,76 | – | ceramika sanitarna 105,13; akcesoria 93,83 | – |
| 3 | 2026-01-12 10:35 | salon | S11 | 446,12 | 152,07 | – | armatura 283,54; akcesoria 162,58 | – |
| 3 | 2026-06-22 17:26 | salon | S11 | 721,42 | 202,70 | LATO20 | meble 449,05; armatura 260,47; akcesoria 11,90 | – |
| 4 | 2024-10-17 14:10 | salon | S01 | 430,34 | 104,82 | REMONT15 | armatura 430,34 | – |
| 4 | 2025-03-31 15:42 | e-sklep | – | 121,60 | 36,50 | – | ceramika sanitarna 121,60 | – |
| 4 | 2026-02-16 18:34 | salon | S27 | 547,55 | 178,59 | – | meble 353,08; armatura 139,72; ceramika sanitarna 47,69; chemia i kleje 7,06 | – |
| 4 | 2026-06-13 15:58 | salon | S27 | 402,33 | 178,20 | – | akcesoria 400,34; armatura 1,99 | – |
| 5 | 2025-01-09 22:44 | e-sklep | – | 432,72 | 145,47 | – | armatura 432,72 | – |
| 5 | 2025-03-07 12:22 | salon | S39 | 858,26 | 220,82 | WIOSNA20 | armatura 399,64; ceramika sanitarna 261,97; płytki standard 196,65 | – |
| 5 | 2025-07-07 12:30 | salon | S23 | 516,47 | 189,64 | – | akcesoria 292,31; armatura 224,16 | – |
| 5 | 2026-07-13 10:13 | salon | S39 | 402,52 | 146,89 | – | meble 318,32; akcesoria 84,20 | – |

### Tabela 7. Segment S1

Członkowie: 27 750 (12,97% zbioru). AOV 292,85 zł netto, marża 23,25%, e-sklep 10,85% wartości, zwroty 2,29%, kod promocji w 4,80% transakcji, karta wykonawcy 65,50%, pozyskani online 9,11%.

Top 5 kategorii (udział w wartości netto pozycji): chemia i kleje 41,7%; płytki standard 34,9%; armatura 8,5%; ceramika sanitarna 5,7%; akcesoria 5,4%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0032858` | 1,883 | 12 | 33 | 15 | 3 652,14 | 243,48 | 21,1 | 3,3 | 0,0 | 6,7 | polecenie | wykonawca |
| 2 | `C0183855` | 1,894 | 12 | 49 | 15 | 3 660,13 | 244,01 | 21,1 | 17,0 | 0,0 | 6,7 | salon | standard |
| 3 | `C0079334` | 1,895 | 12 | 34 | 15 | 3 250,62 | 216,71 | 22,1 | 16,5 | 0,0 | 0,0 | targi budowlane | wykonawca |
| 4 | `C0147871` | 1,895 | 11 | 40 | 13 | 2 541,39 | 195,49 | 22,3 | 14,9 | 0,0 | 7,7 | salon | wykonawca |
| 5 | `C0004457` | 1,908 | 12 | 51 | 15 | 3 011,29 | 200,75 | 21,5 | 9,6 | 0,0 | 0,0 | polecenie | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-03-22 10:48 | salon | S01 | 354,47 | 74,15 | – | chemia i kleje 242,33; akcesoria 105,49; płytki standard 6,65 | – |
| 1 | 2025-03-26 13:01 | salon | S01 | 277,84 | 68,22 | – | płytki standard 187,01; chemia i kleje 60,80; armatura 30,03 | – |
| 1 | 2025-05-15 14:36 | salon | S01 | 188,33 | 60,16 | – | płytki standard 186,68; armatura 1,65 | – |
| 1 | 2025-06-24 09:41 | salon | S41 | 232,00 | 47,20 | – | chemia i kleje 129,87; płytki standard 102,13 | – |
| 1 | 2025-06-28 14:50 | salon | S05 | 264,28 | 41,19 | – | chemia i kleje 253,82; armatura 10,46 | – |
| 1 | 2025-07-21 10:00 | salon | S41 | 295,08 | 58,46 | – | chemia i kleje 144,74; armatura 103,96; ceramika sanitarna 46,38 | – |
| 1 | 2025-08-08 15:11 | salon | S01 | 266,29 | 29,02 | LATO25 | chemia i kleje 266,29 | – |
| 1 | 2025-09-11 11:07 | salon | S01 | 164,85 | 36,56 | – | płytki standard 91,13; chemia i kleje 65,22; armatura 8,50 | – |
| 1 | 2026-03-03 10:23 | salon | S01 | 378,00 | 100,16 | – | płytki standard 378,00 | – |
| 1 | 2026-03-30 16:10 | e-sklep | – | 122,07 | 32,44 | – | ceramika sanitarna 56,77; płytki premium 41,52; chemia i kleje 23,78 | – |
| 1 | 2026-05-18 16:48 | salon | S01 | 153,00 | 32,93 | – | ceramika sanitarna 73,00; chemia i kleje 42,00; płytki standard 38,00 | – |
| 1 | 2026-06-23 11:23 | salon | S01 | 341,32 | 81,74 | – | płytki standard 209,61; armatura 131,71 | – |
| 1 | 2026-07-29 17:30 | salon | S38 | 97,93 | 17,16 | – | chemia i kleje 97,43; ceramika sanitarna 0,50 | – |
| 1 | 2026-07-29 19:34 | salon | S01 | 363,72 | 53,54 | – | chemia i kleje 363,72 | – |
| 1 | 2026-08-28 17:36 | salon | S01 | 152,96 | 39,46 | – | płytki standard 90,17; akcesoria 33,12; chemia i kleje 15,34; armatura 14,33 | – |
| 2 | 2024-10-01 17:31 | salon | S27 | 382,24 | 78,76 | – | chemia i kleje 254,96; płytki standard 127,28 | – |
| 2 | 2024-10-05 10:37 | e-sklep | – | 84,22 | 10,10 | REMONT15 | chemia i kleje 78,18; płytki standard 6,04 | – |
| 2 | 2024-10-23 18:33 | salon | S27 | 207,27 | 46,43 | – | płytki standard 130,02; chemia i kleje 77,25 | – |
| 2 | 2025-01-16 15:04 | salon | S27 | 266,06 | 64,20 | – | ceramika sanitarna 154,03; płytki standard 91,48; chemia i kleje 20,55 | – |
| 2 | 2025-02-10 09:05 | salon | S14 | 245,74 | 72,39 | – | płytki standard 122,74; akcesoria 85,40; chemia i kleje 37,60 | – |
| 2 | 2025-05-10 18:00 | salon | S36 | 259,74 | 70,81 | – | płytki standard 242,51; chemia i kleje 17,23 | – |
| 2 | 2025-09-29 11:34 | salon | S36 | 207,81 | 57,49 | – | płytki standard 207,20; chemia i kleje 0,61 | – |
| 2 | 2025-10-24 18:04 | e-sklep | – | 359,70 | 45,38 | – | chemia i kleje 333,12; płytki standard 26,58 | – |
| 2 | 2025-11-12 14:41 | salon | S36 | 253,14 | 48,61 | – | armatura 152,72; chemia i kleje 100,42 | – |
| 2 | 2026-02-14 14:21 | salon | S27 | 299,60 | 63,55 | – | płytki standard 121,48; chemia i kleje 105,48; armatura 72,64 | – |
| 2 | 2026-03-02 17:40 | e-sklep | – | 177,35 | 39,23 | – | płytki standard 93,03; chemia i kleje 84,32 | – |
| 2 | 2026-04-01 18:50 | salon | S31 | 271,67 | 57,42 | – | płytki standard 159,09; chemia i kleje 112,58 | – |
| 2 | 2026-04-17 16:14 | salon | S27 | 243,17 | 39,63 | – | chemia i kleje 243,17 | – |
| 2 | 2026-06-02 15:43 | salon | S27 | 193,96 | 45,20 | – | płytki standard 96,72; chemia i kleje 88,50; akcesoria 8,74 | – |
| 2 | 2026-08-12 17:46 | salon | S27 | 208,46 | 33,06 | – | chemia i kleje 208,46 | – |
| 3 | 2024-10-19 17:32 | salon | S32 | 236,78 | 51,11 | – | chemia i kleje 108,63; płytki standard 105,18; armatura 22,97 | – |
| 3 | 2024-11-08 11:39 | salon | S35 | 341,92 | 49,69 | – | chemia i kleje 341,92 | – |
| 3 | 2025-02-09 16:25 | e-sklep | – | 159,38 | 17,39 | – | chemia i kleje 159,38 | – |
| 3 | 2025-02-19 16:09 | e-sklep | – | 100,98 | 19,35 | – | chemia i kleje 66,85; płytki standard 34,13 | – |
| 3 | 2025-03-05 15:14 | salon | S32 | 99,08 | 27,02 | – | płytki standard 85,33; ceramika sanitarna 8,36; chemia i kleje 5,39 | – |
| 3 | 2025-03-29 12:44 | salon | S28 | 237,25 | 63,77 | – | akcesoria 92,91; ceramika sanitarna 53,79; armatura 47,47; chemia i kleje 27,70; płytki standard 15,38 | – |
| 3 | 2025-04-09 17:04 | e-sklep | – | 276,63 | 81,87 | – | płytki standard 276,63 | – |
| 3 | 2025-06-18 16:07 | salon | S32 | 149,28 | 39,08 | – | armatura 65,75; ceramika sanitarna 31,82; akcesoria 30,13; płytki standard 21,58 | – |
| 3 | 2025-07-09 11:53 | salon | S32 | 95,23 | 24,27 | – | płytki standard 68,00; ceramika sanitarna 15,96; chemia i kleje 11,27 | – |
| 3 | 2025-07-28 15:18 | salon | S32 | 369,35 | 71,65 | – | chemia i kleje 254,03; płytki standard 115,32 | – |
| 3 | 2026-01-17 13:56 | salon | S32 | 306,59 | 76,30 | – | płytki standard 179,69; chemia i kleje 126,90 | – |
| 3 | 2026-01-17 16:18 | salon | S32 | 180,79 | 28,93 | – | chemia i kleje 180,79 | – |
| 3 | 2026-06-19 11:34 | salon | S01 | 273,28 | 66,37 | – | płytki standard 246,32; armatura 16,91; chemia i kleje 10,05 | – |
| 3 | 2026-07-01 12:54 | salon | S01 | 276,65 | 54,20 | – | armatura 172,68; chemia i kleje 103,97 | – |
| 3 | 2026-08-27 10:06 | salon | S01 | 147,43 | 47,40 | – | płytki standard 147,43 | – |
| 4 | 2024-11-20 13:40 | salon | S22 | 255,54 | 64,87 | – | płytki standard 153,68; chemia i kleje 56,64; armatura 45,22 | – |
| 4 | 2025-05-11 18:22 | e-sklep | – | 180,85 | 31,30 | – | chemia i kleje 151,07; płytki standard 29,78 | – |
| 4 | 2025-05-19 13:03 | salon | S26 | 67,72 | 16,83 | – | płytki standard 33,56; armatura 13,29; chemia i kleje 9,70; akcesoria 7,32; płytki premium 3,85 | – |
| 4 | 2025-06-30 18:00 | salon | S22 | 155,93 | 32,64 | – | płytki standard 86,34; chemia i kleje 69,59 | – |
| 4 | 2026-03-09 16:35 | salon | S22 | 254,65 | 50,63 | – | chemia i kleje 138,44; ceramika sanitarna 116,21 | – |
| 4 | 2026-03-31 17:34 | salon | S26 | 174,61 | 39,01 | – | płytki standard 92,28; chemia i kleje 82,33 | – |
| 4 | 2026-05-09 18:02 | salon | S26 | 199,71 | 36,25 | – | chemia i kleje 134,04; armatura 65,67 | – |
| 4 | 2026-05-18 18:42 | e-sklep | – | 60,82 | 9,58 | – | chemia i kleje 54,72; płytki standard 6,10 | – |
| 4 | 2026-05-21 13:46 | salon | S22 | 229,72 | 61,57 | – | płytki standard 208,08; chemia i kleje 21,64 | – |
| 4 | 2026-05-29 10:46 | salon | S32 | 215,09 | 59,70 | – | akcesoria 149,65; chemia i kleje 65,44 | – |
| 4 | 2026-06-08 13:06 | salon | S26 | 280,76 | 81,21 | LATO20 | płytki standard 280,76 | – |
| 4 | 2026-06-22 13:07 | e-sklep | – | 137,28 | 35,99 | – | płytki standard 97,70; chemia i kleje 39,58 | – |
| 4 | 2026-08-21 15:32 | salon | S26 | 328,71 | 46,57 | – | chemia i kleje 319,63; armatura 9,08 | – |
| 5 | 2024-12-18 12:25 | salon | S15 | 174,00 | 28,82 | – | chemia i kleje 165,96; ceramika sanitarna 4,71; płytki standard 3,33 | – |
| 5 | 2025-01-18 13:22 | salon | S15 | 200,81 | 56,59 | – | płytki standard 176,45; płytki premium 24,36 | – |
| 5 | 2025-01-18 18:26 | salon | S15 | 239,00 | 64,32 | – | płytki standard 193,71; chemia i kleje 45,29 | – |
| 5 | 2025-02-01 13:41 | salon | S15 | 102,94 | 21,93 | – | płytki standard 68,62; chemia i kleje 34,32 | – |
| 5 | 2025-02-10 12:10 | salon | S15 | 196,29 | 42,01 | – | chemia i kleje 109,01; płytki standard 87,28 | – |
| 5 | 2025-03-15 14:10 | salon | S12 | 199,72 | 51,85 | – | płytki standard 142,01; armatura 57,71 | – |
| 5 | 2025-04-18 18:10 | salon | S15 | 206,21 | 40,44 | – | chemia i kleje 123,37; płytki standard 82,84 | – |
| 5 | 2025-05-12 20:03 | e-sklep | – | 173,17 | 38,78 | – | meble 118,68; płytki standard 31,52; chemia i kleje 22,97 | – |
| 5 | 2025-07-31 09:51 | salon | S15 | 263,70 | 63,23 | – | płytki standard 152,98; chemia i kleje 110,72 | – |
| 5 | 2025-10-06 19:08 | e-sklep | – | 115,33 | 18,49 | – | chemia i kleje 114,62; ceramika sanitarna 0,71 | – |
| 5 | 2026-03-02 15:08 | salon | S15 | 380,62 | 75,16 | – | chemia i kleje 219,57; płytki standard 161,05 | – |
| 5 | 2026-03-13 16:14 | salon | S12 | 77,94 | 16,52 | – | chemia i kleje 47,85; płytki standard 30,09 | – |
| 5 | 2026-03-14 17:04 | salon | S15 | 207,47 | 36,12 | – | chemia i kleje 145,33; płytki standard 62,14 | – |
| 5 | 2026-06-18 15:46 | salon | S15 | 384,97 | 75,08 | – | chemia i kleje 170,56; ceramika sanitarna 131,87; płytki standard 70,97; armatura 11,57 | – |
| 5 | 2026-08-10 18:09 | salon | S15 | 89,12 | 17,15 | – | armatura 83,69; chemia i kleje 5,43 | – |

### Tabela 8. Segment S6

Członkowie: 25 398 (11,87% zbioru). AOV 1 616,10 zł netto, marża 31,68%, e-sklep 0,19% wartości, zwroty 0,02%, kod promocji w 0,02% transakcji, karta wykonawcy 1,39%, pozyskani online 24,42%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 52,0%; ceramika sanitarna 18,8%; armatura 10,9%; meble 5,6%; płytki premium 5,4%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0059684` | 2,158 | 12 | 268 | 1 | 1 585,26 | 1 585,26 | 31,5 | 0,0 | 0,0 | 0,0 | salon | standard |
| 2 | `C0195120` | 2,159 | 12 | 298 | 1 | 1 113,37 | 1 113,37 | 30,2 | 0,0 | 0,0 | 0,0 | salon | standard |
| 3 | `C0291485` | 2,165 | 11 | 299 | 1 | 1 463,36 | 1 463,36 | 31,2 | 0,0 | 0,0 | 0,0 | e-sklep | standard |
| 4 | `C0201449` | 2,170 | 11 | 334 | 1 | 1 550,72 | 1 550,72 | 30,9 | 0,0 | 0,0 | 0,0 | salon | standard |
| 5 | `C0243453` | 2,174 | 11 | 249 | 1 | 1 604,07 | 1 604,07 | 32,1 | 0,0 | 0,0 | 0,0 | e-sklep | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-01-05 10:43 | salon | S31 | 1 585,26 | 499,84 | – | płytki standard 1 007,81; ceramika sanitarna 291,93; meble 149,20; armatura 110,45; chemia i kleje 25,87 | – |
| 2 | 2025-12-06 13:27 | salon | S23 | 1 113,37 | 336,33 | – | płytki standard 621,23; ceramika sanitarna 211,97; meble 149,62; armatura 130,55 | – |
| 3 | 2025-12-05 12:24 | salon | S10 | 1 463,36 | 456,10 | – | płytki standard 936,61; ceramika sanitarna 244,49; armatura 153,72; chemia i kleje 128,54 | – |
| 4 | 2025-10-31 14:17 | salon | S26 | 1 550,72 | 479,86 | – | płytki standard 924,55; ceramika sanitarna 277,86; armatura 235,28; płytki premium 113,03 | – |
| 5 | 2026-01-24 16:38 | salon | S38 | 1 604,07 | 514,12 | – | płytki standard 1 074,63; ceramika sanitarna 274,68; armatura 204,45; akcesoria 38,00; płytki premium 12,31 | – |

### Tabela 9. Segment S8

Członkowie: 20 818 (9,73% zbioru). AOV 1 174,82 zł netto, marża 30,49%, e-sklep 3,30% wartości, zwroty 0,40%, kod promocji w 49,18% transakcji, karta wykonawcy 1,63%, pozyskani online 25,97%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 51,2%; ceramika sanitarna 19,6%; armatura 9,5%; płytki premium 6,2%; meble 5,6%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0375264` | 1,905 | 12 | 160 | 2 | 2 507,77 | 1 253,88 | 30,1 | 0,0 | 0,0 | 50,0 | salon | standard |
| 2 | `C0053397` | 1,908 | 11 | 184 | 2 | 2 290,04 | 1 145,02 | 30,6 | 0,0 | 0,0 | 50,0 | salon | standard |
| 3 | `C0114878` | 1,917 | 11 | 198 | 2 | 2 495,98 | 1 247,99 | 29,2 | 0,0 | 0,0 | 50,0 | salon | standard |
| 4 | `C0187369` | 1,918 | 10 | 187 | 2 | 2 584,89 | 1 292,44 | 32,2 | 0,0 | 0,0 | 50,0 | targi budowlane | standard |
| 5 | `C0217893` | 1,926 | 12 | 137 | 2 | 1 990,30 | 995,15 | 32,4 | 0,0 | 0,0 | 50,0 | salon | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-10-18 19:24 | salon | S13 | 2 126,83 | 640,08 | – | płytki standard 1 347,71; armatura 365,93; ceramika sanitarna 328,53; chemia i kleje 84,66 | – |
| 1 | 2026-04-23 12:12 | salon | S13 | 380,94 | 114,29 | MAIL-M26-111 | ceramika sanitarna 127,76; płytki premium 106,63; płytki standard 75,61; meble 70,94 | – |
| 2 | 2025-11-22 14:58 | salon | S06 | 1 558,33 | 481,87 | – | płytki standard 983,52; ceramika sanitarna 313,65; armatura 123,63; chemia i kleje 80,38; meble 57,15 | – |
| 2 | 2026-03-30 17:42 | salon | S06 | 731,71 | 219,51 | MAIL-M26-098 | płytki standard 271,99; płytki premium 160,75; chemia i kleje 131,16; ceramika sanitarna 98,86; armatura 68,95 | – |
| 3 | 2026-03-10 13:39 | salon | S20 | 1 158,31 | 339,72 | – | płytki standard 597,65; ceramika sanitarna 359,38; armatura 112,02; chemia i kleje 69,52; płytki premium 19,74 | – |
| 3 | 2026-03-16 12:05 | salon | S20 | 1 337,67 | 389,76 | WIOSNA20 | płytki standard 647,46; meble 295,81; płytki premium 150,57; armatura 137,70; chemia i kleje 106,13 | – |
| 4 | 2025-01-25 16:23 | salon | S13 | 1 831,13 | 605,54 | – | płytki standard 1 200,40; ceramika sanitarna 212,74; płytki premium 199,75; akcesoria 148,12; chemia i kleje 70,12 | – |
| 4 | 2026-03-27 11:04 | salon | S31 | 753,76 | 226,13 | MAIL-M26-097 | płytki standard 326,39; ceramika sanitarna 208,85; armatura 181,63; płytki premium 19,34; meble 17,55 | – |
| 5 | 2026-02-03 13:59 | salon | S17 | 284,09 | 85,24 | MAIL-M26-077 | armatura 158,03; ceramika sanitarna 71,52; chemia i kleje 29,48; płytki standard 25,06 | – |
| 5 | 2026-05-16 12:14 | salon | S17 | 1 706,21 | 560,59 | – | płytki standard 1 152,48; meble 307,51; ceramika sanitarna 245,15; armatura 1,07 | – |

### Tabela 10. Segment S5

Członkowie: 18 440 (8,62% zbioru). AOV 1 440,06 zł netto, marża 31,46%, e-sklep 4,33% wartości, zwroty 0,28%, kod promocji w 0,14% transakcji, karta wykonawcy 1,84%, pozyskani online 23,65%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 54,3%; ceramika sanitarna 18,4%; armatura 9,9%; meble 5,5%; chemia i kleje 5,2%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0313827` | 1,695 | 12 | 237 | 2 | 2 462,32 | 1 231,16 | 30,7 | 0,0 | 0,0 | 0,0 | salon | standard |
| 2 | `C0326911` | 1,714 | 12 | 288 | 3 | 2 273,85 | 757,95 | 30,4 | 0,0 | 0,0 | 0,0 | salon | standard |
| 3 | `C0148030` | 1,717 | 12 | 338 | 2 | 3 389,45 | 1 694,72 | 29,4 | 0,0 | 0,0 | 0,0 | salon | standard |
| 4 | `C0030767` | 1,719 | 12 | 239 | 2 | 2 735,83 | 1 367,91 | 31,3 | 0,0 | 0,0 | 0,0 | e-sklep | standard |
| 5 | `C0371390` | 1,720 | 11 | 196 | 2 | 2 770,83 | 1 385,41 | 32,5 | 0,0 | 0,0 | 0,0 | salon | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2026-02-04 09:36 | salon | S05 | 737,55 | 248,60 | – | płytki standard 589,32; armatura 64,09; płytki premium 63,60; chemia i kleje 20,54 | – |
| 1 | 2026-02-05 14:29 | salon | S05 | 1 724,77 | 507,02 | – | płytki standard 924,46; ceramika sanitarna 425,33; armatura 249,06; chemia i kleje 125,92 | – |
| 2 | 2025-11-18 13:44 | salon | S23 | 758,28 | 240,45 | – | płytki standard 614,88; ceramika sanitarna 120,81; meble 22,59 | – |
| 2 | 2025-11-29 15:36 | salon | S23 | 704,99 | 218,01 | – | płytki standard 246,63; armatura 233,61; ceramika sanitarna 125,45; płytki premium 87,15; meble 12,15 | – |
| 2 | 2025-12-16 12:07 | salon | S23 | 810,58 | 233,16 | – | płytki standard 451,87; ceramika sanitarna 224,45; chemia i kleje 131,61; płytki premium 2,65 | – |
| 3 | 2025-10-25 10:05 | salon | S28 | 1 335,74 | 396,23 | – | meble 574,14; płytki standard 495,00; ceramika sanitarna 266,60 | – |
| 3 | 2025-10-27 15:40 | salon | S28 | 2 053,71 | 599,72 | – | płytki standard 1 237,50; ceramika sanitarna 345,59; armatura 258,73; chemia i kleje 211,89 | – |
| 4 | 2026-01-24 18:24 | salon | S05 | 1 614,16 | 507,87 | – | płytki standard 737,62; meble 455,32; ceramika sanitarna 256,11; armatura 165,11 | – |
| 4 | 2026-02-03 17:29 | salon | S05 | 1 121,67 | 348,64 | – | płytki standard 840,90; armatura 150,77; ceramika sanitarna 121,95; meble 8,05 | – |
| 5 | 2026-03-05 17:37 | salon | S22 | 1 185,00 | 365,79 | – | płytki standard 607,86; ceramika sanitarna 444,24; armatura 132,90 | – |
| 5 | 2026-03-18 15:44 | salon | S22 | 1 585,83 | 535,23 | – | płytki standard 940,59; płytki premium 179,25; meble 170,25; ceramika sanitarna 152,53; chemia i kleje 143,21 | – |

### Tabela 11. Segment S2

Członkowie: 16 181 (7,56% zbioru). AOV 2 270,00 zł netto, marża 40,51%, e-sklep 6,40% wartości, zwroty 3,07%, kod promocji w 12,27% transakcji, karta wykonawcy 0,26%, pozyskani online 29,93%.

Top 5 kategorii (udział w wartości netto pozycji): płytki premium 55,5%; ceramika sanitarna 13,8%; płytki standard 10,6%; armatura 9,8%; meble 6,7%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0051074` | 2,104 | 11 | 162 | 3 | 4 491,29 | 1 497,10 | 41,7 | 10,5 | 0,0 | 0,0 | salon | standard |
| 2 | `C0139692` | 2,114 | 12 | 165 | 3 | 6 477,83 | 2 159,28 | 41,5 | 3,2 | 0,0 | 0,0 | salon | standard |
| 3 | `C0171198` | 2,118 | 10 | 157 | 3 | 7 016,80 | 2 338,93 | 41,7 | 13,4 | 0,0 | 0,0 | e-sklep | standard |
| 4 | `C0029222` | 2,129 | 10 | 140 | 3 | 5 144,60 | 1 835,95 | 41,0 | 6,6 | 6,6 | 0,0 | salon | standard |
| 5 | `C0171676` | 2,132 | 12 | 126 | 3 | 6 638,60 | 2 212,87 | 43,4 | 11,3 | 0,0 | 0,0 | e-sklep | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-11-26 16:25 | salon | S32 | 1 950,56 | 718,20 | – | ceramika sanitarna 674,21; płytki premium 574,35; płytki standard 430,37; armatura 271,63 | – |
| 1 | 2026-01-14 18:49 | e-sklep | – | 471,22 | 179,12 | – | płytki standard 459,64; płytki premium 11,58 | – |
| 1 | 2026-04-21 17:58 | salon | S32 | 2 069,51 | 975,00 | – | płytki premium 2 069,51 | – |
| 2 | 2024-11-01 19:09 | e-sklep | – | 204,61 | 96,92 | – | płytki premium 204,61 | – |
| 2 | 2025-05-19 18:28 | salon | S39 | 4 245,00 | 1 663,81 | – | płytki premium 2 119,27; ceramika sanitarna 1 264,24; armatura 533,34; płytki standard 328,15 | – |
| 2 | 2026-04-18 17:51 | salon | S39 | 2 028,22 | 928,93 | – | płytki premium 1 519,75; płytki standard 508,47 | – |
| 3 | 2025-08-14 15:55 | salon | S04 | 3 939,76 | 1 801,32 | – | płytki premium 3 417,74; armatura 522,02 | – |
| 3 | 2026-01-20 19:01 | salon | S04 | 2 133,43 | 767,37 | – | płytki premium 599,45; armatura 576,93; płytki standard 572,09; ceramika sanitarna 384,96 | – |
| 3 | 2026-04-26 17:42 | e-sklep | – | 943,61 | 355,99 | – | ceramika sanitarna 636,30; płytki premium 307,31 | – |
| 4 | 2025-05-30 17:14 | salon | S10 | 2 809,65 | 1 315,37 | – | płytki premium 2 479,14; armatura 330,51 | – |
| 4 | 2026-03-19 15:05 | salon | S10 | 2 334,95 | 835,19 | – | meble 1 303,54; ceramika sanitarna 565,98; płytki premium 465,43 | – |
| 4 | 2026-05-13 16:47 | e-sklep | – | 363,24 | 107,45 | – | chemia i kleje 217,34; meble 99,89; płytki premium 28,43; płytki standard 17,58 | 363,24 (2026-05-15) |
| 5 | 2025-05-15 19:41 | e-sklep | – | 400,92 | 176,39 | – | płytki premium 311,38; armatura 89,54 | – |
| 5 | 2026-04-21 13:08 | salon | S25 | 5 888,80 | 2 553,06 | – | płytki premium 3 661,56; meble 1 044,50; ceramika sanitarna 832,45; płytki standard 350,29 | – |
| 5 | 2026-05-27 07:24 | e-sklep | – | 348,88 | 149,98 | – | płytki premium 227,70; meble 112,20; armatura 8,98 | – |

### Tabela 12. Segment S4

Członkowie: 10 940 (5,11% zbioru). AOV 321,62 zł netto, marża 31,47%, e-sklep 99,11% wartości, zwroty 0,66%, kod promocji w 0,41% transakcji, karta wykonawcy 0,92%, pozyskani online 40,07%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 34,4%; armatura 20,0%; ceramika sanitarna 16,8%; akcesoria 11,4%; meble 9,1%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0054621` | 2,929 | 12 | 176 | 2 | 456,90 | 228,45 | 30,0 | 100,0 | 0,0 | 0,0 | salon | standard |
| 2 | `C0235464` | 2,937 | 11 | 204 | 1 | 452,98 | 452,98 | 29,8 | 100,0 | 0,0 | 0,0 | polecenie | standard |
| 3 | `C0044404` | 2,943 | 10 | 427 | 2 | 387,60 | 193,80 | 30,8 | 100,0 | 0,0 | 0,0 | salon | standard |
| 4 | `C0028635` | 2,950 | 12 | 245 | 2 | 497,82 | 248,91 | 29,9 | 100,0 | 0,0 | 0,0 | salon | standard |
| 5 | `C0187554` | 2,951 | 12 | 210 | 1 | 344,78 | 344,78 | 30,2 | 100,0 | 0,0 | 0,0 | salon | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-09-12 22:52 | e-sklep | – | 212,54 | 63,96 | – | płytki standard 100,67; ceramika sanitarna 83,73; armatura 28,14 | – |
| 1 | 2026-04-07 19:28 | e-sklep | – | 244,36 | 73,31 | – | meble 88,09; płytki standard 79,61; armatura 76,66 | – |
| 2 | 2026-03-10 20:39 | e-sklep | – | 452,98 | 134,96 | – | meble 174,58; płytki standard 125,73; armatura 74,64; ceramika sanitarna 61,18; chemia i kleje 16,85 | – |
| 3 | 2025-06-16 22:38 | e-sklep | – | 210,14 | 73,31 | – | płytki standard 87,20; ceramika sanitarna 73,48; akcesoria 49,46 | – |
| 3 | 2025-07-30 14:52 | e-sklep | – | 177,46 | 46,21 | – | armatura 83,76; płytki standard 61,39; chemia i kleje 32,31 | – |
| 4 | 2025-10-01 11:42 | e-sklep | – | 248,67 | 74,60 | – | płytki standard 179,55; ceramika sanitarna 69,12 | – |
| 4 | 2026-01-28 15:19 | e-sklep | – | 249,15 | 74,45 | – | płytki standard 97,52; armatura 89,81; meble 36,90; akcesoria 24,92 | – |
| 5 | 2026-03-04 19:50 | e-sklep | – | 344,78 | 103,98 | – | płytki standard 181,65; ceramika sanitarna 66,48; armatura 60,76; meble 35,89 | – |

### Tabela 13. Segment S3

Członkowie: 5 934 (2,77% zbioru). AOV 1 279,45 zł netto, marża 28,19%, e-sklep 1,24% wartości, zwroty 0,19%, kod promocji w 99,92% transakcji, karta wykonawcy 0,69%, pozyskani online 30,06%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 48,4%; ceramika sanitarna 19,2%; płytki premium 11,4%; armatura 9,7%; meble 5,2%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0141539` | 2,260 | 12 | 166 | 2 | 1 872,31 | 936,15 | 27,0 | 0,0 | 0,0 | 100,0 | salon | standard |
| 2 | `C0116501` | 2,263 | 11 | 243 | 2 | 1 630,87 | 815,43 | 30,2 | 0,0 | 0,0 | 100,0 | e-sklep | standard |
| 3 | `C0262192` | 2,270 | 10 | 184 | 1 | 1 537,63 | 1 537,63 | 27,5 | 0,0 | 0,0 | 100,0 | salon | standard |
| 4 | `C0024256` | 2,273 | 12 | 200 | 1 | 914,13 | 914,13 | 26,3 | 0,0 | 0,0 | 100,0 | salon | standard |
| 5 | `C0277571` | 2,275 | 11 | 214 | 1 | 1 788,24 | 1 788,24 | 30,2 | 0,0 | 0,0 | 100,0 | salon | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-10-14 15:05 | salon | S33 | 1 389,89 | 361,06 | REMONT15 | płytki standard 660,65; ceramika sanitarna 376,83; meble 310,78; płytki premium 28,78; chemia i kleje 12,85 | – |
| 1 | 2026-04-17 13:36 | salon | S33 | 482,42 | 144,71 | MAIL-M26-106 | płytki standard 403,55; armatura 78,87 | – |
| 2 | 2025-01-31 11:37 | salon | S13 | 1 194,27 | 361,20 | NOWYROK10 | płytki standard 918,01; płytki premium 192,22; ceramika sanitarna 84,04 | – |
| 2 | 2026-01-30 10:10 | salon | S07 | 436,60 | 130,98 | MAIL-M26-075 | armatura 244,62; ceramika sanitarna 191,98 | – |
| 3 | 2026-03-30 16:38 | salon | S41 | 1 537,63 | 423,28 | WIOSNA20 | płytki standard 1 016,82; ceramika sanitarna 260,39; armatura 156,40; chemia i kleje 103,23; akcesoria 0,79 | – |
| 4 | 2026-03-14 18:56 | salon | S06 | 914,13 | 240,09 | WIOSNA20 | płytki standard 525,07; meble 163,66; ceramika sanitarna 132,87; armatura 82,05; płytki premium 10,48 | – |
| 5 | 2026-02-28 10:23 | salon | S11 | 1 788,24 | 539,67 | ZIMA15 | płytki standard 1 100,02; ceramika sanitarna 358,31; meble 176,06; płytki premium 153,85 | – |

### Tabela 14. Segment S0

Członkowie: 4 054 (1,90% zbioru). AOV 803,05 zł netto, marża 30,81%, e-sklep 16,64% wartości, zwroty 100,00%, kod promocji w 32,37% transakcji, karta wykonawcy 0,27%, pozyskani online 45,02%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 39,1%; ceramika sanitarna 15,7%; płytki premium 12,8%; armatura 12,8%; akcesoria 7,1%.

Medoidy (od najbardziej typowego):

| Medoid | Członek | Śr. odległość | Cechy w IQR (z 12) | R, dni | F | M, zł | AOV, zł | Marża, % | E-sklep, % | Zwroty, % | Kod, % transakcji | Kanał pozyskania | Karta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | `C0120861` | 3,791 | 11 | 354 | 1 | 0,00 | 975,23 | 28,5 | 0,0 | 100,0 | 0,0 | e-sklep | standard |
| 2 | `C0274992` | 3,813 | 11 | 401 | 1 | 0,00 | 2 044,26 | 30,6 | 0,0 | 100,0 | 0,0 | salon | standard |
| 3 | `C0143373` | 3,826 | 9 | 259 | 1 | 0,00 | 738,90 | 32,7 | 0,0 | 100,0 | 0,0 | e-sklep | standard |
| 4 | `C0343513` | 3,829 | 11 | 490 | 1 | 0,00 | 1 931,48 | 29,6 | 0,0 | 100,0 | 0,0 | salon | standard |
| 5 | `C0078206` | 3,833 | 10 | 480 | 1 | 0,00 | 1 820,68 | 31,0 | 0,0 | 100,0 | 0,0 | e-sklep | standard |

Historia zakupów medoidów w oknie 2024-10-01 - 2026-09-30:

| Medoid | Data | Kanał | Salon | Netto, zł | Marża, zł | Kod | Kategorie (netto, zł) | Zwrot, zł (zgłoszony) |
|---|---|---|---|---|---|---|---|---|
| 1 | 2025-10-11 17:11 | salon | S17 | 975,23 | 277,84 | – | meble 377,60; płytki standard 327,68; armatura 117,33; ceramika sanitarna 100,44; płytki premium 52,18 | 975,23 (2025-10-15) |
| 2 | 2025-08-25 15:40 | salon | S14 | 2 044,26 | 625,91 | – | płytki standard 922,60; akcesoria 420,60; meble 307,99; armatura 245,93; ceramika sanitarna 147,14 | 2 044,26 (2025-09-14) |
| 3 | 2026-01-14 15:19 | salon | S28 | 738,90 | 241,71 | – | płytki standard 368,83; akcesoria 117,58; armatura 103,52; płytki premium 87,31; chemia i kleje 61,66 | 738,90 (2026-01-25) |
| 4 | 2025-05-28 12:44 | salon | S02 | 1 931,48 | 571,38 | – | meble 809,47; płytki standard 526,08; armatura 262,23; ceramika sanitarna 178,90; chemia i kleje 154,80 | 1 931,48 (2025-06-03) |
| 5 | 2025-06-07 17:58 | salon | S39 | 1 820,68 | 564,80 | – | płytki standard 975,83; płytki premium 233,90; armatura 231,32; ceramika sanitarna 201,33; chemia i kleje 152,41; meble 25,89 | 1 820,68 (2025-06-15) |

### Tabela 15. Szum

Członkowie: 5 762 (2,69% zbioru). AOV 979,73 zł netto, marża 32,32%, e-sklep 16,90% wartości, zwroty 37,08%, kod promocji w 22,34% transakcji, karta wykonawcy 1,80%, pozyskani online 30,44%.

Top 5 kategorii (udział w wartości netto pozycji): płytki standard 44,9%; ceramika sanitarna 16,5%; płytki premium 15,0%; armatura 9,7%; meble 6,0%.

#### Cechy kont w szumie i poza nim

| Cecha konta | Szum: konta | Szum, % | Członkowie z segmentem, % | Losowe grupy: 0,5.-99,5. percentyl, % | Sprawdzian 4 |
|---|---|---|---|---|---|
| status członka Club inny niż `aktywny` | 61 | 1,06 | 0,28 | 0,10-0,49 | nie obalił (szum się wyróżnia) |
| ma konto e-sklepu | 3 628 | 62,96 | 67,72 | 66,17-69,19 | nie obalił (szum się wyróżnia) |
| konto e-sklepu inne niż `aktywne` | 108 | 1,87 | 1,09 | 0,73-1,51 | nie obalił (szum się wyróżnia) |
| e-mail jednorazowy na koncie e-sklepu | 104 | 1,80 | 1,79 | 1,32-2,27 | obalił (szum się nie wyróżnia) |
| urządzenie współdzielone (co najmniej 2 członków albo 2 konta e-sklepu) | 282 | 4,89 | 4,66 | 3,99-5,40 | obalił (szum się nie wyróżnia) |
| co najmniej jedno polecenie w oknie | 772 | 13,40 | 18,38 | 17,06-19,73 | nie obalił (szum się wyróżnia) |
| co najmniej jedna opinia w oknie | 1 071 | 18,59 | 28,64 | 27,07-30,08 | nie obalił (szum się wyróżnia) |
| co najmniej jedna korekta punktów w oknie | 470 | 8,16 | 11,58 | 10,53-12,69 | nie obalił (szum się wyróżnia) |
| co najmniej jedna wymiana punktów w oknie | 1 914 | 33,22 | 44,18 | 42,45-45,96 | nie obalił (szum się wyróżnia) |
| potwierdzona etykieta nadużycia | 36 | 0,62 | 0,36 | 0,16-0,57 | nie obalił (szum się wyróżnia) |
| sygnał ryzyka (status, konto, urządzenie albo etykieta) | 376 | 6,53 | 5,86 | 5,12-6,60 | obalił (szum się nie wyróżnia) |

#### Typy kont: status członka, status konta e-sklepu i typ karty

| Cecha | Wartość | Szum: członkowie | Szum, % | Członkowie z segmentem, % |
|---|---|---|---|---|
| status członka Club | aktywny | 5 701 | 98,94 | 99,72 |
| status członka Club | zablokowany | 61 | 1,06 | 0,28 |
| konto e-sklepu | aktywne | 3 520 | 61,09 | 66,63 |
| konto e-sklepu | brak konta e-sklepu | 2 134 | 37,04 | 32,28 |
| konto e-sklepu | usuniete | 47 | 0,82 | 0,81 |
| konto e-sklepu | zablokowane | 61 | 1,06 | 0,28 |
| typ karty | standard | 5 658 | 98,20 | 90,39 |
| typ karty | wykonawca | 104 | 1,80 | 9,61 |

#### Szum według dwóch wzorców zakupów

| Część wartości zwrócona | Płytki premium ponad połowę wartości | Szum: członkowie | Szum, % | Członkowie z segmentem, % |
|---|---|---|---|---|
| tak | tak | 111 | 1,93 | 0,83 |
| tak | nie | 3 192 | 55,40 | 20,75 |
| nie | tak | 1 243 | 21,57 | 4,60 |
| nie | nie | 1 216 | 21,10 | 73,82 |

#### Cechy kont w segmentach, %

| Segment | status członka Club inny niż `aktywny` | ma konto e-sklepu | konto e-sklepu inne niż `aktywne` | e-mail jednorazowy na koncie e-sklepu | urządzenie współdzielone (co najmniej 2 członków albo 2 konta e-sklepu) | co najmniej jedno polecenie w oknie | co najmniej jedna opinia w oknie | co najmniej jedna korekta punktów w oknie | co najmniej jedna wymiana punktów w oknie | potwierdzona etykieta nadużycia | sygnał ryzyka (status, konto, urządzenie albo etykieta) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S9 | 0,02 | 97,96 | 1,12 | 2,64 | 6,69 | 21,59 | 31,46 | 14,07 | 54,38 | 0,62 | 8,29 |
| S7 | 0,01 | 88,63 | 1,04 | 2,17 | 6,10 | 20,29 | 28,58 | 12,89 | 51,22 | 0,27 | 7,28 |
| S1 | 0,00 | 87,96 | 1,11 | 2,27 | 6,05 | 36,94 | 66,58 | 25,07 | 75,47 | 0,36 | 7,42 |
| S6 | 0,00 | 11,11 | 0,18 | 0,26 | 0,51 | 7,00 | 8,72 | 3,98 | 18,78 | 0,03 | 0,71 |
| S8 | 0,02 | 28,18 | 0,44 | 0,71 | 1,96 | 11,90 | 22,63 | 6,88 | 30,31 | 0,09 | 2,45 |
| S5 | 0,00 | 40,70 | 0,57 | 1,15 | 2,65 | 10,84 | 19,75 | 5,56 | 27,38 | 0,07 | 3,22 |
| S2 | 0,00 | 70,98 | 0,78 | 1,97 | 4,75 | 17,50 | 24,23 | 10,64 | 45,07 | 0,23 | 5,68 |
| S4 | 5,16 | 100,00 | 6,31 | 2,78 | 8,25 | 12,72 | 13,78 | 6,56 | 30,03 | 1,57 | 13,03 |
| S3 | 0,00 | 19,53 | 0,25 | 0,59 | 1,15 | 9,30 | 13,30 | 4,94 | 23,54 | 0,05 | 1,42 |
| S0 | 0,00 | 58,26 | 0,84 | 1,53 | 3,70 | 8,83 | 10,38 | 5,45 | 25,65 | 0,32 | 4,81 |
| szum | 1,06 | 62,96 | 1,87 | 1,80 | 4,89 | 13,40 | 18,59 | 8,16 | 33,22 | 0,62 | 6,53 |

#### Operacje punktowe w oknie: średnio na członka

| Typ operacji | Szum | Członkowie z segmentem |
|---|---|---|
| polecenia | 0,146 | 0,214 |
| opinie | 0,215 | 0,424 |
| korekty | 0,086 | 0,128 |
| wymiany | 0,451 | 0,720 |

Najwięcej członków na jednym urządzeniu wśród członków szumu: 7.

#### Wzorce zakupów w szumie i poza nim, % członków

| Wzorzec | Szum | Członkowie z segmentem |
|---|---|---|
| jeden zakup w oknie | 23,03 | 22,37 |
| całe zakupy w e-sklepie | 35,37 | 18,57 |
| całe zakupy w salonie | 41,03 | 38,93 |
| część wartości zwrócona (stopa zwrotów między 0 a 1) | 57,32 | 21,58 |
| wszystko zwrócone | 0,00 | 1,95 |
| płytki premium ponad połowę wartości | 23,50 | 5,43 |
| kod promocji przy części zakupów (między 0 a 1) | 27,07 | 40,43 |

Zablokowany status członka i zablokowane konto e-sklepu mają w szumie po 61 członków, a w danych Club statusu
„usunięty” nie ma żaden z 213 916 członków zbioru. Najwięcej sygnałów ryzyka mają nie szum, ale segment S4: 13,03%
członków, w tym 5,16% z nieaktywnym statusem członka i 1,57% z etykietą nadużycia (tabela „Cechy kont w segmentach”).
Tego nie sprawdzaliśmy osobnym sprawdzianem.

### Tabela 16. Sprawdziany 1-3 i 5: wyniki z kodu

| Sprawdzian | Co | Wynik | Werdykt |
|---|---|---|---|
| 1 | największa różnica między dwiema drogami liczenia (pp albo zł) | 0,000000 | nie obalił |
| 2 | rozpiętość aov_netto / najwyższa z 200 losowych | 2 020,71 / 50,35 | nie obalił |
| 2 | rozpiętość marza_pct / najwyższa z 200 losowych | 18,88 / 0,91 | nie obalił |
| 2 | rozpiętość online_pct / najwyższa z 200 losowych | 98,92 / 2,02 | nie obalił |
| 2 | rozpiętość zwroty_pct / najwyższa z 200 losowych | 99,97 / 0,85 | nie obalił |
| 2 | rozpiętość promocje_pct / najwyższa z 200 losowych | 99,91 / 2,38 | nie obalił |
| 2 | rozpiętość pozyskany_online_pct / najwyższa z 200 losowych | 72,50 / 2,74 | nie obalił |
| 2 | rozpiętość wykonawca_pct / najwyższa z 200 losowych | 65,27 / 1,92 | nie obalił |
| 3 | cechy medoidu w IQR swojego segmentu: najmniej / mediana (z 12) | 9 / 11,5 | nie obalił |
| 5 | sygnał ryzyka: szum / z segmentem, % (iloraz) | 6,53 / 5,86 (1,11) | obalił |

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium (ok. 30 s). W bazie muszą być `konta_techniczne`
i `cechy_segmentacji` dla 2026-09-30, a w `versions/v2_hdbscan/artefakty/` zapisany model (odtwarza go
`PYTHONPATH=api poetry run python -m api.ai.segmentacja.versions.v2_hdbscan.model --t0 2026-09-30`):

```bash
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.profile_v2_hdbscan
```

Kod sprawdza, czy zapisany model daje te same segmenty co w `versions/v2_hdbscan/artefakty.json` (suma SHA-256).
Wyniki trafiają do `api/api/ai/segmentacja/evals/wyniki_profile.json` (z pełną historią zakupów medoidów), a tabele do
`evals/tabele_profile.md` (generuje je `evals/tabele_profile.py`). Testy medoidów, rozpiętości i sygnału ryzyka:
`api/tests/test_profile_v2_hdbscan.py`.

**Skąd pochodzi każda liczba.** Tabela 1 zbiera wyniki tabel 2-16. Funkcje w `profile_v2_hdbscan.py`:

| Tabela | Zapytanie i funkcja |
|---|---|
| 2, 3 i opisy w tabelach 5-15 | `ZAPYTANIE_CZLONKOWIE`, `ZAPYTANIE_KONTA` (kanał, karta), `miary_segmentu` |
| 4 i top 5 w tabelach 5-15 | `ZAPYTANIE_KATEGORIE`, `kategorie_segmentu` |
| medoidy w tabelach 5-14 | `medoidy` (12 cech po standaryzacji skalerem modelu), `cechy_w_iqr` |
| historia zakupów w tabelach 5-14 | `ZAPYTANIE_HISTORIA` |
| 15 (szum) | `ZAPYTANIE_KONTA`, `cechy_kont`, `losowe_grupy`, `typy_kont`, `krzyzowka`, `wzorce` |
| 16 | `miary_z_cech` (sprawdzian 1), `rozpietosci` (sprawdzian 2), `cechy_w_iqr` (sprawdzian 3), `main` (sprawdzian 5) |

Zapytania mają parametr `$t0` (DATE). `ZAPYTANIE_KONTA` czyta tabelę `wybrani` (lista członków zbioru), a
`ZAPYTANIE_HISTORIA` tabelę `medoidy`; kod rejestruje je w DuckDB z pandas (`con.register`).

### Zapytanie: zakupy członków (tabele 2, 5-15)

```sql
-- Zakupy członków w oknie: jeden wiersz na członka (podstawa AOV, marży, udziału online, zwrotów i promocji).
-- Sumy zaokrąglamy do groszy, bo kolejność sumowania w DuckDB zmienia ostatnie cyfry i wyniki na granicy zaokrąglenia.
WITH 
okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
transakcje AS (
    SELECT t.*
    FROM sprzedaz_transakcje t, okno o
    WHERE t.data_czas >= o.od AND t.data_czas < o.do_
      AND t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
zwroty_transakcji AS (
    SELECT id_transakcji, sum(wartosc_netto) AS zwrot, min(data_zgloszenia) AS data_zwrotu
    FROM zwroty
    WHERE data_zgloszenia <= CAST($t0 AS DATE) AND id_transakcji IS NOT NULL
    GROUP BY id_transakcji
)
SELECT t.id_czlonka,
       count(*) AS transakcje,
       round(sum(t.wartosc_netto), 2) AS sprzedaz_netto,
       round(sum(t.marza_pln), 2) AS marza,
       round(coalesce(sum(t.wartosc_netto) FILTER (WHERE t.kanal = 'e-sklep'), 0), 2) AS esklep_netto,
       count(*) FILTER (WHERE t.kod_promocji IS NOT NULL) AS z_kodem,
       round(coalesce(sum(z.zwrot), 0), 2) AS zwroty_netto
FROM transakcje t
LEFT JOIN zwroty_transakcji z USING (id_transakcji)
GROUP BY t.id_czlonka
```

### Zapytanie: kategorie (tabela 4, top 5 w tabelach 5-15)

```sql
-- Wartość netto pozycji członka w oknie według kategorii (kategoria z dnia sprzedaży).
WITH 
okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
transakcje AS (
    SELECT t.*
    FROM sprzedaz_transakcje t, okno o
    WHERE t.data_czas >= o.od AND t.data_czas < o.do_
      AND t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
zwroty_transakcji AS (
    SELECT id_transakcji, sum(wartosc_netto) AS zwrot, min(data_zgloszenia) AS data_zwrotu
    FROM zwroty
    WHERE data_zgloszenia <= CAST($t0 AS DATE) AND id_transakcji IS NOT NULL
    GROUP BY id_transakcji
)
SELECT t.id_czlonka, p.kategoria, round(sum(p.wartosc_netto), 2) AS wartosc
FROM transakcje t
JOIN sprzedaz_pozycje p USING (id_transakcji)
GROUP BY ALL
```

### Zapytanie: kartoteka i cechy kont (tabele 2, 3, 15)

```sql
-- Cechy kont: kartoteka Club i konto e-sklepu (stan na dzień eksportu), operacje punktowe z okna, urządzenia, etykiety.
WITH okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
punkty AS (
    SELECT id_czlonka,
           count(*) FILTER (WHERE typ = 'polecenie') AS polecenia,
           count(*) FILTER (WHERE typ = 'opinia') AS opinie,
           count(*) FILTER (WHERE typ = 'korekta') AS korekty,
           count(*) FILTER (WHERE typ = 'wymiana') AS wymiany
    FROM club_punkty_operacje, okno
    WHERE data_czas >= okno.od AND data_czas < okno.do_
    GROUP BY id_czlonka
),
czlonek_urzadzenie AS (
    SELECT DISTINCT k.id_czlonka, z.id_urzadzenia
    FROM esklep_zamowienia z JOIN esklep_konta k USING (id_konta)
    WHERE k.id_czlonka IS NOT NULL AND z.id_urzadzenia IS NOT NULL AND z.data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_czlonka, id_urzadzenia FROM club_punkty_operacje
    WHERE id_urzadzenia IS NOT NULL AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_czlonka, id_urzadzenia FROM ryzyko_zdarzenia
    WHERE id_urzadzenia IS NOT NULL AND id_czlonka IS NOT NULL
),
konto_urzadzenie AS (
    SELECT DISTINCT id_konta, id_urzadzenia FROM esklep_zamowienia
    WHERE id_urzadzenia IS NOT NULL AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_konta, id_urzadzenia FROM ryzyko_zdarzenia
    WHERE id_urzadzenia IS NOT NULL AND id_konta IS NOT NULL
),
czlonkow_na_urzadzeniu AS (
    SELECT id_urzadzenia, count(DISTINCT id_czlonka) AS czlonkowie FROM czlonek_urzadzenie GROUP BY id_urzadzenia
),
kont_na_urzadzeniu AS (
    SELECT id_urzadzenia, count(DISTINCT id_konta) AS konta FROM konto_urzadzenie GROUP BY id_urzadzenia
),
urzadzenia AS (
    SELECT cu.id_czlonka,
           count(*) AS urzadzenia,
           max(n.czlonkowie) AS max_czlonkow_na_urzadzeniu,
           max(coalesce(k.konta, 0)) AS max_kont_na_urzadzeniu
    FROM czlonek_urzadzenie cu
    JOIN czlonkow_na_urzadzeniu n USING (id_urzadzenia)
    LEFT JOIN kont_na_urzadzeniu k USING (id_urzadzenia)
    GROUP BY cu.id_czlonka
),
etykiety AS (
    SELECT z.id_czlonka, count(*) AS etykiety
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia z USING (id_zdarzenia)
    WHERE z.id_czlonka IS NOT NULL
    GROUP BY z.id_czlonka
)
SELECT c.id_czlonka, c.kanal_pozyskania, c.typ_karty, c.status AS status_czlonka,
       c.id_konta_esklep IS NOT NULL AS ma_konto_esklep,
       k.status AS status_konta_esklep,
       coalesce(k.email_jednorazowy, false) AS email_jednorazowy,
       coalesce(p.polecenia, 0) AS polecenia, coalesce(p.opinie, 0) AS opinie,
       coalesce(p.korekty, 0) AS korekty, coalesce(p.wymiany, 0) AS wymiany,
       coalesce(u.urzadzenia, 0) AS urzadzenia,
       coalesce(u.max_czlonkow_na_urzadzeniu, 0) AS max_czlonkow_na_urzadzeniu,
       coalesce(u.max_kont_na_urzadzeniu, 0) AS max_kont_na_urzadzeniu,
       coalesce(e.etykiety, 0) AS etykiety
FROM club_czlonkowie c
LEFT JOIN esklep_konta k ON k.id_konta = c.id_konta_esklep
LEFT JOIN punkty p ON p.id_czlonka = c.id_czlonka
LEFT JOIN urzadzenia u ON u.id_czlonka = c.id_czlonka
LEFT JOIN etykiety e ON e.id_czlonka = c.id_czlonka
WHERE c.id_czlonka IN (SELECT id_czlonka FROM wybrani)
```

### Zapytanie: historia zakupów medoidów (tabele 5-14)

```sql
-- Historia zakupów medoidów: transakcje z okna z kategoriami pozycji i zwrotami zgłoszonymi do t0.
WITH 
okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
transakcje AS (
    SELECT t.*
    FROM sprzedaz_transakcje t, okno o
    WHERE t.data_czas >= o.od AND t.data_czas < o.do_
      AND t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
zwroty_transakcji AS (
    SELECT id_transakcji, sum(wartosc_netto) AS zwrot, min(data_zgloszenia) AS data_zwrotu
    FROM zwroty
    WHERE data_zgloszenia <= CAST($t0 AS DATE) AND id_transakcji IS NOT NULL
    GROUP BY id_transakcji
),
pozycje AS (
    SELECT p.id_transakcji,
           string_agg(p.kategoria || ' ' || printf('%.2f', p.wartosc), '; ' ORDER BY p.wartosc DESC) AS kategorie
    FROM (
        SELECT id_transakcji, kategoria, sum(wartosc_netto) AS wartosc
        FROM sprzedaz_pozycje
        WHERE id_transakcji IN (
            SELECT id_transakcji FROM transakcje WHERE id_czlonka IN (SELECT id_czlonka FROM medoidy)
        )
        GROUP BY ALL
    ) p
    GROUP BY p.id_transakcji
)
SELECT t.id_czlonka, t.data_czas, t.kanal, t.id_salonu, t.wartosc_netto, t.marza_pln, t.kod_promocji, t.rabat_pct,
       ps.kategorie, z.zwrot, z.data_zwrotu
FROM transakcje t
JOIN pozycje ps USING (id_transakcji)
LEFT JOIN zwroty_transakcji z USING (id_transakcji)
WHERE t.id_czlonka IN (SELECT id_czlonka FROM medoidy)
ORDER BY t.id_czlonka, t.data_czas
```
