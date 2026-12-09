# C3: Skrót „światło = wada”: dlaczego v1 gubi wady spod ciepłego światła, normalizacja kolorów i ablacja v2

Data raportu: 2026-12-09 (uzupełniony tego samego dnia o normalizację kolorów i ablację v2) · Wersje: Wady płytek v1
(`versions/v1_transfer`), test_B oceniony raz; sonda skrótu (regresja logistyczna na kolorach taśmy i karty, nie
wersja modelu); normalizacja kolorów `api/api/ai/wady_model/kolor.py` (tylko trening); ablacja Wad płytek v2: cztery
warianty `versions/v2_ablacja_*` i pełna v2, każdy z dwoma przebiegami uczenia, oceniane raz na test_B · Stan danych:
eksport z 2026-09-30

## Wnioski

v1 gubił wady spod ciepłego światła, bo zamiast wad nauczył się tła: w treningu 85% zdjęć wad pochodzi z linii 1, gdzie
płytka leży na ciemnej taśmie pod zimną lampą, a dobre płytki głównie z linii 2 i 3 (beżowa taśma, ciepła lampa), więc
sam kolor taśmy i karty szarości, bez patrzenia na płytkę, przewiduje wadę prawie tak trafnie jak znajomość linii (AUC
0,784 wobec 0,798; S1b, S2 i S4 nie obaliły), a zamiana taśmy na taką o przeciwnej jasności zmienia decyzję v1 na 55%
zdjęć (docs/c3_v2_augmentacja.md, A4). Skutek: na liniach 2 i 3 (test_B, wrzesień 2026) v1 nazywa wadą tylko 36-39%
zdjęć wad i 64-69% pęknięć i odprysków (dwa przebiegi uczenia), a pod zimnym światłem linii 1 na test_A 82% wad (T6
obalił „światło nie ma znaczenia”). Ablacja v2 (tabela 23, po dwa przebiegi na etap) pokazuje, co to naprawia: sama
normalizacja kolorów kartą szarości nic nie daje (36,3% wad; E1 obalił), największy wkład ma zasłonięcie prawdziwej
taśmy losowym tłem (+7,2 pp; E2 nie obalił w żadnym przebiegu), drugi odbicie, perspektywa i szum (+6,3 pp; E5 nie
obalił), a zmiana barwy (+3,7 pp) i wyrównanie linii w losowaniu zdjęć (−0,2 pp) nie mają potwierdzonego wkładu (E3
i E4 obaliły), przy czym żaden element nie pogorszył ogólnej jakości ani nie zwiększył odesłań do kontrolera ponad próg
(J1-J5 i K1-K5 nie obaliły). Pełna v2 nazywa wadą 53% wad spod ciepłego światła i 86% pęknięć i odprysków, ale
odchyłki odcienia i wypaczenia pod ciepłym światłem nie rozpoznaje ani v1, ani żaden etap v2 (czułość najwyżej 0,05
i 0,10), a walidacja, w której 85% wad jest spod zimnego światła, źle wskazuje najlepszy wariant dla linii 2 i 3
(najwyższe macro-F1 na walidacji ma etap 2, na test_B pełna v2). Dla wdrożenia znaczy to, że v1 nie może sprawdzać
płytek z linii 2 i 3, bo przepuściłby prawie dwie z trzech wad, v2 też jeszcze nie, bo przepuszcza prawie połowę wad,
w tym prawie każdą odchyłkę odcienia i wypaczenie, a przed następną wersją trzeba zdobyć zdjęcia wad z linii 2 i 3 do
uczenia i walidacji, ujednolicić tło i lampy stacji na liniach (albo dalej zasłaniać tło w modelu) i ustalić
z kierownikiem jakości próg odbioru dla wad krytycznych.

## Tabele

Liczby pochodzą z dwóch skryptów (ścieżki względem `api/api/ai/wady_model/evals/`):
- `c3_skrot.py`: maska płytki, kolory, sonda skrótu, podział test_A i test_B na linie. Wyniki: `wyniki_c3_skrot.json`,
  cechy każdego zdjęcia treningu: `cechy_c3_skrot.csv`, tabele w tej samej postaci co niżej: `tabele_c3_skrot.md`,
  nakładki masek: `docs/img/c3_skrot_maski.jpg`.
- `porownanie.py`: ocena `v1_transfer` na test_B. Wyniki: `wyniki_porownanie.json`, przewidywania dla każdego
  zdjęcia: `predykcje/v1_transfer_test_B.csv`, tabele: `porownanie.md` i `tabele_porownanie.md`.
- `c3_normalizacja.py`: normalizacja kolorów (tabele 13-22, rysunek 2), tylko trening. Wyniki:
  `wyniki_c3_normalizacja.json`, pomiary każdego zdjęcia: `cechy_c3_normalizacja.csv`, tabele:
  `tabele_c3_normalizacja.md`, rysunek: `docs/img/c3_normalizacja.jpg`. Samą normalizację i ΔE liczy
  `api/api/ai/wady_model/kolor.py`.
- `c3_ablacja.py`: ablacja v2 na test_B (tabele 23-26, sprawdziany E, J, K, Z). Wyniki: `wyniki_c3_ablacja.json`,
  tabele: `tabele_c3_ablacja.md`; czyta przewidywania `predykcje/<model>_test_B.csv` i walidację
  z `wyniki_porownanie.json`, zapisane przez `porownanie.py` przy jedynej ocenie każdego modelu.

**Jak liczę.** **Maska płytki**: OpenCV oddziela piksele, których kolor odbiega od koloru ramki kadru (taśmy), bierze
największy obszar i upraszcza jego obrys do czworokąta. **Kolor taśmy** to średnie R, G, B pikseli poza maską, co
najmniej 7 px od płytki i poza rogiem z kartą. **Kolor karty** to średnie R, G, B stałego kwadratu 16 × 16 px wewnątrz
karty szarości (ten sam co w docs/c3_zbiory.md, tabela 11). **Sonda skrótu** to regresja logistyczna „wada / ok” na
tych sześciu liczbach. **AUC** to szansa, że losowe zdjęcie wady dostanie wyższy wynik niż losowe zdjęcie dobrej
płytki: 0,5 to rzut monetą, 1 to bezbłędne rozdzielenie. Dla `v1_transfer` wynikiem jest p wady = 1 − p(`ok`).
**Wady nazwane wadą**: zdjęcia dowolnej wady, którym model dał dowolną klasę wady (płytka nie przejdzie jako dobra).
**Ok do kontrolera**: dobre płytki oznaczone jako wada. Pozostałe miary jak w docs/c3_test_a.md. W nawiasach przedział
95% z bootstrapu po zdjęciach (1000 losowań, ziarno 2026).

**Jak użyłem zbiorów testowych.** Kolory i sondę liczę tylko na treningu (2 200 zdjęć: 1 870 w części uczącej,
330 na walidacji). Test_B otworzyłem raz: najpierw cały kod oceny przeszedł próbę na walidacji (`--proba`) i odtworzył
znany wynik `v1_transfer` (macro-F1 0,807, 54 z 61, 8 z 180). Potem jedno uruchomienie `--zbior test_B --wersja
v1_transfer` oceniło tylko tę wersję. Test_A nie był otwierany ponownie: podział na linie liczę z przewidywań zapisanych
przy jego jedynej ocenie. Na testach niczego nie stroiłem ani nie dobierałem progów.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi S1-S5, L1, L2, T6 i T7 zapisałem w opisach `c3_skrot.py` i `porownanie.py` przed oceną
test_B i przed pierwszym uruchomieniem sondy. Znałem wtedy wyniki walidacji i test_A w podziale na światło, ale nie
na linię. S1b i S6 dopisałem po pierwszym uruchomieniu, czyli po wynikach, więc są słabsze. N1-N6 zapisałem w opisie
`c3_normalizacja.py` przed jego pierwszym uruchomieniem, znając średnie kolory taśmy i karty (tabela 3), a N2b i N4b
dopisałem po tym uruchomieniu. E1-E5, J1-J5, K1-K5 i Z0-Z5 (ablacja) zapisałem w opisie `c3_ablacja.py` przed
uczeniem wariantów ablacji; znałem wtedy wynik v1 i pełnej v2 (ziarno 0) na test_B. Werdykty liczy kod (klucze
`sprawdziany_treningu` i `test.zbiory.*.sprawdzian` w `wyniki_c3_skrot.json`, `zbiory.test_B.sprawdziany`
w `wyniki_porownanie.json`, `sprawdziany` w `wyniki_c3_normalizacja.json` i w `wyniki_c3_ablacja.json`).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Sam kolor taśmy i karty (bez płytki) odróżnia wadę od `ok`, czyli trening ma skrót | AUC sondy na walidacji wobec 1000 permutacji etykiet części uczącej (tabela 2) | AUC < 0,70 albo nie większe niż 99. percentyl permutacji | AUC 0,784; permutacje: mediana 0,515, 99. percentyl 0,821; 190 z 1000 permutacji ≥ 0,784 | obalił |
| S1b | Jak S1, z poprawionym punktem odniesienia (dopisany po S1) | 1000 permutacji, w których tasuję niezależnie etykiety części uczącej i walidacji | AUC nie większe niż 99. percentyl permutacji | permutacje: mediana 0,501, 99. percentyl 0,568, max 0,607; 0 z 1000 ≥ 0,784 (p = 0,001) | nie obalił |
| S2 | Cała informacja kolorów to światło linii | osobna sonda w każdym świetle, AUC z 5-krotnej walidacji krzyżowej po partiach (tabela 2) | AUC > 0,60 w którymkolwiek świetle | zimne 0,499; ciepłe 0,517 | nie obalił |
| S3 | Maska oddziela płytkę od taśmy | na każdym zdjęciu treningu: czworokąt, odchylenie jasności taśmy, liczba pikseli taśmy (tabela 4) | czworokąt < 95% zdjęć albo odchylenie > 10 na > 1% zdjęć albo zdjęcie z < 1 000 pikseli taśmy | czworokąt 2 137 z 2 200 (97,1%); odchylenie > 10 na 0 zdjęć (max 6,4); najmniej 16 219 pikseli taśmy | nie obalił |
| S4 | AUC sondy nie zależy od wylosowanej walidacji | AUC z 5-krotnej walidacji krzyżowej po partiach na całym treningu wobec walidacji | różnica > 0,05 | 0,788 wobec 0,784 (+0,004) | nie obalił |
| S5 | Położenie płytki w kadrze nie jest drugim skrótem (poza zadaniem) | jak S2, sonda na udziale płytki w kadrze, dotknięciu krawędzi i środku maski | AUC > 0,60 w którymkolwiek świetle | zimne 0,462; ciepłe 0,495 | nie obalił |
| T1 | `v1_transfer` rozpoznaje klasy test_B lepiej niż „zawsze `ok`” | macro-F1 na test_B (tabela 5) | macro-F1 ≤ 0,111 + 0,10 | 0,501 | nie obalił |
| T2 | Walidacja przewiduje wynik test_B | macro-F1 test_B wobec walidacji (tabela 5) | różnica > 0,10 | 0,501 wobec 0,807 (−0,306) | obalił |
| T4, T5 | Wykrywanie wad i odesłania do kontrolera nie zależą od światła (w obrębie zbioru) | jak na test_A | jak na test_A | test_B nie ma zdjęć spod zimnego światła | nie dotyczy |
| T6 | Pod ciepłym światłem wersja wykrywa wady tak samo jak pod zimnym | wady nazwane wadą na test_B (samo ciepłe) wobec zimnego światła test_A (tabela 8) | na test_B o > 20 pp mniej | 109 z 300 (36,3%) wobec 140 ze 170 (82,4%): 46,0 pp mniej | obalił |
| T7 | Wynik pod ciepłym światłem nie zależy od okresu (test_A przewiduje wrzesień 2026) | ciepłe światło test_B wobec ciepłego test_A (tabela 8) | wady różnią się o > 20 pp albo odesłania o > 10 pp | wady 36,3% wobec 40,0% (−3,7 pp); do kontrolera 0,7% wobec 1,1% (−0,4 pp) | nie obalił |
| L1 | Na test_A linie 2 i 3 (to samo światło i kamera) dają ten sam wynik | wady nazwane wadą i ok do kontrolera, linia 2 wobec linii 3 (tabela 9) | wady różnią się o > 20 pp albo odesłania o > 10 pp | wady 40,0% i 40,0% (0 pp); do kontrolera 2,5% i 0,0% (2,5 pp) | nie obalił |
| L2 | To samo na test_B | jak L1 (tabela 11) | jak L1 | wady 38,3% i 34,6% (3,7 pp); do kontrolera 1,4% i 0,0% (1,4 pp) | nie obalił |
| S6 | `v1_transfer` porządkuje wady wyżej niż dobre płytki także pod ciepłym światłem (dopisany po wynikach) | AUC wada / ok (1 − p `ok`) na test_B (tabela 11) | AUC ≤ 0,70 | 0,772 (95%: 0,736–0,808) | nie obalił |
| N1 | Normalizacja ustawia kartę na (118, 118, 118), a pierścień leży w karcie | po normalizacji średnia kwadratu karty; przed normalizacją odchylenie jasności pierścienia (tabela 13) | choć jedno zdjęcie z kanałem kwadratu dalej niż 1,0 od 118 albo z odchyleniem pierścienia > 6 | najdalej 0,49 od 118; odchylenie pierścienia najwyżej 3,4 | nie obalił |
| N2 | Po normalizacji kolor karty szarości nie przewiduje linii | regresja logistyczna „linia 1 / linie 2-3” na kolorze pierścienia karty (piksele karty poza kwadratem, z którego liczę mnożniki), AUC z 5-krotnej walidacji krzyżowej po partiach (tabela 14) | AUC > 0,60 | AUC 1,000 (przed normalizacją też 1,000); reguła progu samej jasności 67,5% | obalił |
| N2b | Wnętrze karty po normalizacji nie przewiduje linii (dopisany po N2) | mnożniki z lewej połowy kwadratu karty, kolor prawej połowy (co najmniej 5 px od krawędzi karty), jak N2 (tabela 14) | AUC > 0,60 | AUC 0,972; reguła progu samej jasności 90,0% | obalił |
| N3 | Normalizacja usuwa informację o linii także z koloru taśmy | jak N2 na kolorze taśmy (tabela 14) | AUC > 0,60 | AUC 1,000; reguła progu jasności 100,0% | obalił |
| N4 | Po normalizacji dobra płytka tej samej kolekcji ma ten sam kolor pod oboma światłami | ΔE między średnim kolorem dobrych płytek pod zimnym i pod ciepłym światłem w trzech kolekcjach z obu świateł (tabela 19) | ΔE > 3,0 w którejkolwiek kolekcji | Beton Loft 7,8; Carrara 9,2; Mono Biały 5,6 (przed: 14,4; 20,9; 21,8) | obalił |
| N4b | Jak N4, bez przycięcia do 255 (dopisany po N4) | jak N4 na zdjęciu przemnożonym bez zaokrąglenia i przycięcia (tabela 19) | ΔE > 3,0 w którejkolwiek kolekcji | Beton Loft 7,8; Carrara 11,6; Mono Biały 12,5 | obalił |
| N5 | Po normalizacji ΔE od wzorca kolekcji odróżnia odchyłkę odcienia od dobrej płytki tak samo pod oboma światłami | AUC „odchyłka / ok” wyniku ΔE wśród zdjęć linii 1 i osobno linii 2-3 (tabela 20) | AUC < 0,70 w którymkolwiek świetle albo pod ciepłym o ponad 0,10 niższe niż pod zimnym | linia 1: 0,716; linie 2-3: 0,862 (przed: 0,535; 0,674) | nie obalił |
| N6 | Po normalizacji sonda skrótu nie odróżnia wady od `ok` | regresja logistyczna „wada / ok” na kolorze taśmy i pierścienia karty po normalizacji, AUC na walidacji (tabela 16) | AUC > 0,60 | 0,819 (95%: 0,773–0,863); przed normalizacją 0,814 | obalił |
| E1 | Sama normalizacja kartą szarości zwiększa odsetek wad nazwanych wadą na test_B (wobec v1) | bootstrap par po zdjęciach test_B, osobno w parze przebiegów z ziarnem 0 i z ziarnem 1 (tabela 25) | w którejkolwiek parze w > 5% losowań brak wzrostu | ziarno 0: +1,7 pp (15,3% losowań bez wzrostu); ziarno 1: −4,3 pp (99,7%) | obalił |
| E2 | Podmiana taśmy zwiększa odsetek wad nazwanych wadą | jak E1 (tabela 25) | jak E1 | +7,3 pp i +7,0 pp (0,0% i 0,0%) | nie obalił |
| E3 | Zmiana barwy i jasności zwiększa odsetek wad nazwanych wadą | jak E1 (tabela 25) | jak E1 | +3,0 pp (5,7%) i +4,3 pp (0,6%) | obalił |
| E4 | Balans linii w losowaniu zdjęć zwiększa odsetek wad nazwanych wadą | jak E1 (tabela 25) | jak E1 | +1,3 pp (27,1%) i −1,7 pp (89,8%) | obalił |
| E5 | Odbicie, perspektywa i szum zwiększają odsetek wad nazwanych wadą | jak E1 (tabela 25) | jak E1 | +3,3 pp (2,8%) i +9,3 pp (0,0%) | nie obalił |
| J1-J5 | Żaden element nie psuje ogólnej jakości | macro-F1 na test_B, średnia z dwóch przebiegów, etap wobec poprzedniego (tabela 23) | spadek > 0,05 | zmiany: −0,014; +0,060; +0,019; −0,002; +0,041 | nie obalił (wszystkie) |
| K1-K5 | Żaden element nie odsyła więcej dobrych płytek do kontrolera | odsetek `ok` nazwanych wadą na test_B, średnia z dwóch przebiegów (tabela 23) | wzrost > 5 pp | zmiany: −0,5; +1,5; +1,7; −1,3; +1,2 pp | nie obalił (wszystkie) |
| Z0-Z5 | Wynik etapu na test_B nie zależy od ziarna uczenia | macro-F1 przy ziarnie 0 i 1 (tabela 24) | różnica > 0,05 | największa różnica 0,035 (etap 1) | nie obalił (wszystkie) |
| – | Recall wad krytycznych wystarcza do wdrożenia | brak: potrzebne koszty od kierownika jakości (`jakosc_bc/zalozenia.yaml` jest pusty) | – | test_B: v1 77 ze 120 (64,2%); pełna v2 102 i 104 ze 120 | niesprawdzony |

**Dlaczego S1 obalił, a S1b nie.** Kolory tworzą dwa wyraźne skupiska (zimne i ciepłe światło, tabela 3). Sonda uczona
na przetasowanych etykietach i tak wybiera oś „jasność taśmy i karty”, tylko z losowym znakiem. Na walidacji
z prawdziwymi etykietami, w której wady też pochodzą głównie z linii 1, daje wtedy AUC około 0,8 albo około 0,2. Taki
punkt odniesienia mierzy więc przypadkowy znak, a nie brak związku. S1b tasuje też etykiety walidacji i zrywa związek
w obu częściach: wtedy AUC po permutacjach skupia się wokół 0,5. Werdykt S1 zostawiam, bo progu nie wolno zmieniać po
wyniku. Wniosek o skrócie opieram na S1b, S2 i S4 oraz na przedziale 95% AUC (0,734–0,832, w całości powyżej 0,70).

### Tabela 2. Sonda skrótu: AUC „wada / ok” na treningu

„Walidacja” to sonda uczona na części uczącej i oceniona na 330 zdjęciach walidacji. „Krzyżowa” to 5-krotna walidacja
krzyżowa po partiach na całym treningu. Kolumny „w świetle” liczą AUC tylko wśród zdjęć z jednego światła. Pod ciepłym
światłem walidacja ma tylko 23 zdjęcia wad, więc liczby z tej kolumny są niepewne; osobna sonda w świetle (S2, S5)
korzysta ze wszystkich 2 200 zdjęć (zimne: 850 wad i 300 `ok`, ciepłe: 150 wad i 900 `ok`; docs/c3_zbiory.md,
tabela 4b). Reguła linii daje każdemu zdjęciu z jednego światła ten sam wynik, więc w świetle ma AUC 0,500.

| Cechy | AUC na walidacji (95%) | AUC krzyżowa (cały trening) | Walidacja: AUC pod zimnym | Walidacja: AUC pod ciepłym | Osobna sonda w świetle, krzyżowa: zimne | Osobna sonda w świetle, krzyżowa: ciepłe |
|---|---|---|---|---|---|---|
| kolory taśmy i karty | 0,784 (0,734–0,832) | 0,788 | 0,422 | 0,515 | 0,499 | 0,517 |
| sam kolor taśmy | 0,795 (0,745–0,844) | 0,789 | 0,465 | 0,538 | 0,438 | 0,526 |
| sam kolor karty | 0,782 (0,733–0,832) | 0,790 | 0,418 | 0,512 | 0,529 | 0,510 |
| położenie płytki (S5) | 0,557 (0,482–0,620) | 0,545 | 0,524 | 0,525 | 0,462 | 0,495 |
| reguła „linia 1 = wada” | 0,798 (0,754–0,839) | – | 0,500 | 0,500 | – | – |
| `v1_transfer`: p wady = 1 − p(`ok`) | 0,939 (0,911–0,963) | – | 0,922 | 0,816 | – | – |

Każda z trzech sond na kolorach daje tyle co reguła linii, a w obrębie światła nic. `v1_transfer` widzi więcej niż
światło: w obrębie każdego światła porządkuje wady wyżej niż dobre płytki (0,922 i 0,816), ale pod ciepłym słabiej.

### Tabela 3. Średni kolor taśmy i karty w świetle i grupie (trening)

W obrębie jednego światła zdjęcia wad i dobrych płytek mają ten sam kolor taśmy i karty (różnice średnich najwyżej
0,17 na 255). Między światłami średnie różnią się o 25 do 105, zależnie od kanału. Kolor niesie więc tylko informację
o świetle. Wiąże się
z wadą dlatego, że w treningu 850 z 1 000 zdjęć wad pochodzi spod zimnego światła, a dobrych płytek tylko 300 z 1 200.

| Światło | Grupa | Zdjęcia | Taśma (R; G; B) | Karta (R; G; B) |
|---|---|---|---|---|
| zimne (linia 1) | ok | 300 | 58,2; 59,4; 63,5 | 117,2; 117,8; 117,4 |
| zimne (linia 1) | wada | 850 | 58,2; 59,4; 63,5 | 117,2; 117,8; 117,5 |
| ciepłe (linie 2, 3) | ok | 900 | 163,3; 140,7; 107,9 | 91,9; 83,9; 72,6 |
| ciepłe (linie 2, 3) | wada | 150 | 163,5; 140,8; 108,1 | 91,9; 83,9; 72,5 |

### Tabela 4. Jakość maski płytki (sprawdzian S3)

Odchylenie jasności to rozrzut jasności pikseli taśmy na jednym zdjęciu (0-255). Taśma ma drobną fakturę, więc
odchylenie jest małe; gdyby do taśmy trafiły piksele płytki albo cienia, wzrosłoby. Obrys niebędący czworokątem mają
63 zdjęcia (61 pięciokątów i 2 sześciokąty), wszystkie spod ciepłego światła. Na 16 obejrzanych z nich obrys obejmuje
płytkę razem z przylegającą do niej plamą taśmy o innym odcieniu. Plama wypada wtedy z taśmy razem z płytką, więc kolor
taśmy liczy się z mniejszej liczby pikseli, ale nadal bez płytki.

| Światło | Zdjęcia | Czworokąt | Odchylenie jasności taśmy: mediana | Odchylenie jasności taśmy: max | Piksele taśmy: mediana | Piksele taśmy: min | Udział płytki w kadrze: mediana |
|---|---|---|---|---|---|---|---|
| zimne (linia 1) | 1150 | 1150 (100,0%) | 2,6 | 4,1 | 31 970 | 17719 | 60,7% |
| ciepłe (linie 2, 3) | 1050 | 987 (94,0%) | 5,3 | 6,4 | 31 989 | 16219 | 59,6% |

| Klasa | Zdjęcia | Czworokąt | Płytka dotyka krawędzi kadru | Odchylenie jasności taśmy: mediana |
|---|---|---|---|---|
| ok | 1200 | 1148 (95,7%) | 798 (66,5%) | 5,0 |
| pekniecie | 200 | 197 (98,5%) | 143 (71,5%) | 2,7 |
| odprysk | 200 | 198 (99,0%) | 144 (72,0%) | 2,6 |
| plama_szkliwa | 200 | 196 (98,0%) | 149 (74,5%) | 2,7 |
| odchylka_odcienia | 200 | 198 (99,0%) | 136 (68,0%) | 2,7 |
| wypaczenie | 200 | 200 (100,0%) | 136 (68,0%) | 2,7 |

Różnice między `ok` a wadami w drugiej tabeli to znów światło: `ok` pochodzi głównie spod ciepłego światła, gdzie
taśma ma grubszą fakturę i gdzie maska częściej nie jest czworokątem.

**Rysunek 1.** Nakładki maski na 18 zdjęciach treningu, po jednym losowym (ziarno 2026) z każdej pary linia × klasa.
Czerwony obrys to maska płytki, niebieski kolor to piksele liczone jako taśma, żółty kwadrat to pole karty szarości.

![Nakładki maski płytki](img/c3_skrot_maski.jpg)

### Tabela 5. Wady płytek v1 na test_B, test_A i walidacji

Wiersze test_A i walidacji pochodzą z wcześniejszej oceny (docs/c3_test_a.md) i się nie zmieniły. Test_B ma 600 zdjęć:
300 `ok` i po 60 każdej wady, wszystkie z linii 2 i 3, z września 2026, bez partii wspólnych z treningiem
(docs/c3_zbiory.md, tabele 2, 3, 7a i 14).

| Wersja | Zbiór | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | walidacja (330) | 0,848 | 0,807 | 54 z 61 (88,5%) | 8 z 180 (4,4%) | 0,939 (0,911–0,963) |
| Wady płytek v1 (`v1_transfer`) | test_A (440) | 0,820 (0,784–0,855) | 0,772 (0,723–0,814) | 73 z 80: 91,2% (85,0%–97,1%) | 18 z 240: 7,5% (4,4%–11,2%) | 0,931 (0,906–0,952) |
| Wady płytek v1 (`v1_transfer`) | test_B (600) | 0,675 (0,638–0,712) | 0,501 (0,467–0,535) | 77 z 120: 64,2% (55,8%–72,9%) | 2 z 300: 0,7% (0,0%–1,7%) | 0,772 (0,736–0,808) |
| linia bazowa: zawsze `ok` | test_B (600) | 0,500 (0,460–0,538) | 0,111 (0,105–0,117) | 0 z 120: 0,0% | 0 z 300: 0,0% | – |

### Tabela 6. Macierz pomyłek `v1_transfer` na test_B

Wiersz to prawdziwa klasa, kolumna to klasa wskazana przez model. Prawie wszystkie pomyłki trafiają do kolumny „→ ok”:
model nie myli rodzajów wad, tylko ich nie zauważa. Wszystkie 60 wypaczeń i 58 z 60 odchyłek odcienia uznał za dobre
płytki. Te dwie wady widać na zdjęciu jako zmianę całej płytki (kształtu albo barwy względem karty szarości), a w
treningu 170 z 200 przykładów każdej z nich pochodzi spod zimnego światła.

| Prawdziwa klasa | → ok | → pekniecie | → odprysk | → plama_szkliwa | → odchylka_odcienia | → wypaczenie |
|---|---|---|---|---|---|---|
| ok | 298 | 0 | 0 | 0 | 1 | 1 |
| pekniecie | 27 | 33 | 0 | 0 | 0 | 0 |
| odprysk | 16 | 2 | 42 | 0 | 0 | 0 |
| plama_szkliwa | 30 | 0 | 0 | 30 | 0 | 0 |
| odchylka_odcienia | 58 | 0 | 0 | 0 | 2 | 0 |
| wypaczenie | 60 | 0 | 0 | 0 | 0 | 0 |

### Tabela 7. Czułość i F1 każdej klasy na test_B

| Klasa | Zdjęcia | Czułość | F1 |
|---|---|---|---|
| ok | 300 | 0,993 | 0,755 |
| pekniecie | 60 | 0,550 | 0,695 |
| odprysk | 60 | 0,700 | 0,824 |
| plama_szkliwa | 60 | 0,500 | 0,667 |
| odchylka_odcienia | 60 | 0,033 | 0,063 |
| wypaczenie | 60 | 0,000 | 0,000 |

### Tabela 8. Wyniki według światła na trzech zbiorach (sprawdziany T6 i T7)

Pod ciepłym światłem wynik jest podobny na wszystkich trzech zbiorach, mimo różnych okresów (34,8-40,0% wad nazwanych
wadą); pod zimnym model nazywa wadą ponad dwa razy większą część wad (82,4-82,7%). Test_B daje tę samą odpowiedź co
walidacja i test_A, ale na 300 zdjęciach wad zamiast 23 i 30.

| Zbiór | Światło | Zdjęcia | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok |
|---|---|---|---|---|---|---|
| walidacja | zimne (linia 1) | 172 | 105 ze 127 (82,7%) | 48 z 51 (94,1%) | 7 z 45 (15,6%) | 0,922 |
| walidacja | ciepłe (linie 2, 3) | 158 | 8 z 23 (34,8%) | 6 z 10 (60,0%) | 1 ze 135 (0,7%) | 0,816 |
| test_A | zimne (linia 1) | 230 | 140 ze 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) | 0,875 (0,828–0,914) |
| test_A | ciepłe (linie 2, 3) | 210 | 12 z 30 (40,0%) | 10 z 12 (83,3%) | 2 ze 180 (1,1%) | 0,823 (0,709–0,914) |
| test_B | ciepłe (linie 2, 3) | 600 | 109 z 300 (36,3%) | 77 ze 120 (64,2%) | 2 z 300 (0,7%) | 0,772 (0,736–0,808) |

### Tabela 9. Test_A według linii (sprawdzian L1)

Linie 2 i 3 mają na test_A tylko 20 i 10 zdjęć wad, więc ich odsetki są niepewne. Macro-F1 liczę tylko z klas obecnych
w linii (linia 3 nie ma na test_A ani jednego wypaczenia), więc nie porównuję go z macro-F1 całego zbioru.

| Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|
| 1 (zimne światło) | 230 | 74,8% | 0,766 | 140 z 170 (82,4%) | 63 z 68 (92,6%) | 16 z 60 (26,7%) | 0,875 (0,828–0,914) |
| 2 (ciepłe światło) | 99 | 84,8% | 0,495 | 8 z 20 (40,0%) | 7 z 8 (87,5%) | 2 z 79 (2,5%) | 0,737 (0,581–0,880) |
| 3 (ciepłe światło) | 111 | 94,6% | 0,661 | 4 z 10 (40,0%) | 3 z 4 (75,0%) | 0 z 101 (0,0%) | 0,940 (0,873–0,988) |

Wyższa trafność linii 2 i 3 nie znaczy, że model działa na nich lepiej. Te linie mają na test_A głównie dobre płytki
(79 z 99 i 101 ze 111), a dobre płytki model prawie zawsze nazywa `ok`.

### Tabela 10. Test_A: czułość klas według linii

W nawiasie liczba zdjęć klasy w linii.

| Klasa | linia 1 | linia 2 | linia 3 |
|---|---|---|---|
| ok | 0,733 (z 60) | 0,975 (z 79) | 1,000 (z 101) |
| pekniecie | 0,706 (z 34) | 1,000 (z 4) | 1,000 (z 2) |
| odprysk | 1,000 (z 34) | 0,500 (z 4) | 0,500 (z 2) |
| plama_szkliwa | 0,882 (z 34) | 0,000 (z 4) | 0,500 (z 2) |
| odchylka_odcienia | 0,529 (z 34) | 0,500 (z 2) | 0,000 (z 4) |
| wypaczenie | 0,647 (z 34) | 0,000 (z 6) | – |

### Tabela 11. Test_B według linii (sprawdziany L2 i S6)

| Linia | Zdjęcia | Trafność (6 klas) | Macro-F1 (klasy obecne) | Wady nazwane wadą | Krytyczne nazwane wadą | Ok do kontrolera | AUC wada / ok (95%) |
|---|---|---|---|---|---|---|---|
| 2 (ciepłe światło) | 286 | 68,5% | 0,495 | 54 ze 141 (38,3%) | 38 z 57 (66,7%) | 2 ze 145 (1,4%) | 0,783 (0,725–0,832) |
| 3 (ciepłe światło) | 314 | 66,6% | 0,496 | 55 ze 159 (34,6%) | 39 z 63 (61,9%) | 0 ze 155 (0,0%) | 0,764 (0,712–0,816) |
| razem (cały test_B) | 600 | 67,5% | 0,501 | 109 z 300 (36,3%) | 77 ze 120 (64,2%) | 2 z 300 (0,7%) | 0,772 (0,736–0,808) |

### Tabela 12. Test_B: czułość klas według linii

| Klasa | linia 2 | linia 3 |
|---|---|---|
| ok | 0,986 (z 145) | 1,000 (z 155) |
| pekniecie | 0,700 (z 30) | 0,400 (z 30) |
| odprysk | 0,593 (z 27) | 0,788 (z 33) |
| plama_szkliwa | 0,485 (z 33) | 0,519 (z 27) |
| odchylka_odcienia | 0,000 (z 24) | 0,056 (z 36) |
| wypaczenie | 0,000 (z 27) | 0,000 (z 33) |

### Normalizacja kolorów do karty szarości

**Jak liczę.** **Normalizacja** (`kolor.normalizuj`) mnoży każdy kanał R, G, B całego zdjęcia przez 118 / średnia
tego kanału w kwadracie karty szarości (x 10-25, y 294-309), zaokrągla i przycina do 0-255. Pod zimnym światłem
mnożniki wynoszą 0,990-1,020, pod ciepłym średnio 1,284 (R), 1,406 (G) i 1,626 (B) (kolumny `mnoznik_*`
w `cechy_c3_normalizacja.csv`). **Pierścień karty** to piksele karty poza tym kwadratem (x 7-28, y 291-312, 228 px),
czyli piksele tej samej karty, których normalizacja nie użyła. **Kolor płytki** to mediana L\*, a\*, b\* (CIELAB, biel
D65) pikseli maski płytki zwężonej o 6 px. Mediana, bo przez płytkę biegnie jasny pas odblasku lampy. **ΔE** to
odległość barw w CIELAB (ΔE\*ab, CIE 1976): im większa, tym bardziej różnią się barwy. Instrukcja wad nie podaje
progu ΔE dla odchyłki odcienia, więc żadnego progu tu nie stosuję. **Wzorzec kolekcji** to średni kolor dobrych płytek tej kolekcji ze wszystkich linii, liczony osobno przed i po
normalizacji. Dobra płytka jest mierzona od średniej pozostałych dobrych płytek kolekcji, bez siebie samej. Wszystko na
2 200 zdjęciach treningu. ΔE pomija 63 zdjęcia z maską bez czworokąta (tabela 22).

**Czy po normalizacji kolor karty szarości wciąż przewiduje linię? Tak.** Kwadrat, z którego liczę mnożniki, ma po
normalizacji na każdym zdjęciu 118 ± 0,49 w każdym kanale i sam linii nie zdradza (AUC 0,559, reguła progu jasności
57,8%; tabela 14). Każdy inny fragment tej samej karty nadal ją zdradza: pierścień przy krawędzi z AUC 1,000 (N2) i
prawa połowa kwadratu przeskalowana mnożnikami z lewej z AUC 0,972, gdzie sama jasność wskazuje światło na 90,0%
zdjęć (N2b). Pod zimnym światłem karta po normalizacji jest prawie jednolita (każdy kanał 117,0-120,6 w odległości
1-12 px od krawędzi). Pod ciepłym ma kanał niebieski niższy
o 4,9-13,2 w odległości 1-3 px od krawędzi i o 3,9-5,1 w środku karty (11-12 px), a wyższy o 0,4-1,1 w odległości
5-7 px (tabela 15). To kilka jednostek na 255: dla oka mało, dla modelu wystarczy. Przyczyny nie ustaliłem. Możliwe
są nierówne światło na karcie albo kompresja JPEG, która miesza barwę karty z barwą sąsiedniej taśmy (beżowej pod
ciepłym światłem); to niesprawdzone.

### Tabela 13. Kolor karty, pierścienia karty i taśmy przed i po normalizacji (średnie R; G; B)

Kwadrat karty po normalizacji jest równy 118 z założenia. Taśma po normalizacji jest pod zimnym światłem ciemnoszara,
a pod ciepłym jasnobeżowa: to dwie różne taśmy albo dwa różne tła, a nie jedno tło pod dwoma światłami.

| Światło | Etap | Zdjęcia | Kwadrat karty | Pierścień karty | Taśma |
|---|---|---|---|---|---|
| zimne (linia 1) | przed | 1150 | 117,2; 117,8; 117,5 | 116,8; 117,5; 118,4 | 58,2; 59,4; 63,5 |
| zimne (linia 1) | po | 1150 | 118,0; 118,0; 118,0 | 117,7; 117,6; 118,9 | 58,5; 59,5; 63,7 |
| ciepłe (linie 2, 3) | przed | 1050 | 91,9; 83,9; 72,6 | 93,4; 83,9; 69,9 | 163,3; 140,7; 108,0 |
| ciepłe (linie 2, 3) | po | 1050 | 118,0; 118,0; 118,0 | 119,9; 117,9; 113,6 | 209,7; 197,8; 175,5 |

### Tabela 14. Czy kolor przewiduje linię 1 (zimne światło) wobec linii 2-3 (sprawdziany N2, N2b, N3)

AUC z 5-krotnej walidacji krzyżowej po partiach na całym treningu (regresja logistyczna na R, G, B). Reguła progu
jasności: próg w połowie między medianami jasności obu świateł, jak sprawdzian K4 w docs/c3_zbiory.md. Ostatnie dwie
kolumny to jasność (0-255) minimum; mediana; maksimum.

| Cechy | Etap | AUC krzyżowa | Reguła progu jasności: trafność | Jasność zimne | Jasność ciepłe |
|---|---|---|---|---|---|
| kwadrat karty (z niego mnożniki) | przed | 1,000 | 100,0% | 116,8; 117,6; 118,3 | 84,3; 85,0; 85,7 |
| kwadrat karty (z niego mnożniki) | po | 0,559 | 57,8% | 117,5; 118,0; 118,5 | 117,9; 118,0; 118,1 |
| pierścień karty (N2) | przed | 1,000 | 100,0% | 116,7; 117,4; 118,0 | 84,3; 85,1; 85,8 |
| pierścień karty (N2) | po | 1,000 | 67,5% | 116,9; 117,7; 118,8 | 116,8; 118,0; 119,2 |
| prawa połowa kwadratu, mnożniki z lewej (N2b) | przed | 1,000 | 100,0% | 116,9; 117,6; 118,6 | 84,6; 85,4; 86,3 |
| prawa połowa kwadratu, mnożniki z lewej (N2b) | po | 0,972 | 90,0% | 116,8; 118,0; 119,4 | 117,8; 119,2; 121,1 |
| taśma (N3) | przed | 1,000 | 100,0% | 59,3; 59,5; 61,9 | 141,6; 143,9; 147,0 |
| taśma (N3) | po | 1,000 | 100,0% | 59,3; 59,6; 61,9 | 195,7; 198,9; 204,4 |

### Tabela 15. Karta po normalizacji według odległości od krawędzi karty (średnie R; G; B)

Odległość 0 to brzeg karty, gdzie piksele mieszają się z taśmą. Kwadrat, z którego liczę mnożniki, to odległości 5-12,
więc jego średnia wynosi 118 z założenia, ale w jego środku (11-12 px) pod ciepłym światłem zostaje różnica.

| Odległość od krawędzi (px) | Zimne | Ciepłe | Ciepłe − zimne (R; G; B) |
|---|---|---|---|
| 0 | 102,0; 102,0; 104,4 | 133,7; 128,2; 115,2 | 31,7; 26,2; 10,7 |
| 1 | 119,1; 119,0; 120,6 | 122,3; 117,5; 107,5 | 3,2; -1,5; -13,2 |
| 2 | 117,1; 117,0; 118,5 | 120,2; 117,9; 111,4 | 3,1; 0,9; -7,1 |
| 3 | 118,1; 118,0; 119,3 | 118,6; 117,3; 114,4 | 0,6; -0,7; -4,9 |
| 4 | 117,7; 117,7; 118,8 | 118,5; 118,5; 117,8 | 0,8; 0,8; -0,9 |
| 5 | 118,1; 118,1; 118,3 | 117,4; 117,8; 118,7 | -0,7; -0,3; 0,4 |
| 6 | 117,9; 118,0; 118,1 | 117,5; 118,5; 119,2 | -0,4; 0,5; 1,1 |
| 7 | 118,0; 118,0; 118,0 | 117,9; 118,0; 118,8 | -0,1; 0,0; 0,8 |
| 8 | 118,0; 118,0; 117,8 | 118,1; 118,0; 117,6 | 0,2; 0,0; -0,2 |
| 9 | 118,1; 117,9; 117,2 | 118,7; 117,9; 116,6 | 0,6; -0,0; -0,6 |
| 10 | 118,1; 117,9; 117,4 | 119,1; 117,8; 115,7 | 1,0; -0,2; -1,7 |
| 11 | 118,3; 117,7; 118,6 | 119,7; 117,5; 114,7 | 1,4; -0,2; -3,9 |
| 12 | 118,3; 117,7; 118,7 | 120,0; 117,3; 113,5 | 1,7; -0,4; -5,1 |

### Tabela 16. Sonda „wada / ok” na walidacji przed i po normalizacji (sprawdzian N6)

Ta sama miara i ta sama walidacja co sonda skrótu w tabeli 2. Kartę mierzę tu na pierścieniu, bo kwadrat po
normalizacji jest stały. Normalizacja nie zmienia AUC sondy: skrót zostaje w taśmie i w pierścieniu karty.

| Cechy | Etap | AUC na walidacji (95%) |
|---|---|---|
| taśma i pierścień karty | przed | 0,814 (0,770–0,859) |
| taśma i pierścień karty | po | 0,819 (0,773–0,863) |
| sam pierścień karty | przed | 0,813 (0,769–0,858) |
| sam pierścień karty | po | 0,792 (0,740–0,842) |
| sama taśma | przed | 0,795 (0,745–0,844) |
| sama taśma | po | 0,775 (0,724–0,828) |

### Tabela 17. ΔE płytki od wzorca kolekcji: odchyłka odcienia i dobre płytki według światła

Mediana (25.–75. percentyl). Przed normalizacją w linii 1 odchyłka (10,4) ma takie samo ΔE jak dobra płytka (9,9):
ΔE mierzy wtedy światło, a nie odcień, bo wzorzec kolekcji składa się głównie z dobrych płytek spod ciepłego światła.
Po normalizacji odchyłka w linii 1 odstaje od dobrych płytek (5,5 wobec 4,2). W liniach 2-3 mediana ΔE odchyłki prawie
się nie zmienia (3,7 i 3,6), a dobrych płytek rośnie (0,8 i 1,5). Kolumna „bez przycięcia” liczy kolor ze zdjęcia
przemnożonego bez zaokrąglenia i przycięcia do 255 (sprawdzian N4b).

| Klasa | Światło | Zdjęcia | ΔE przed | ΔE po | ΔE po, bez przycięcia do 255 | Średnia przed; po |
|---|---|---|---|---|---|---|
| odchylka_odcienia | linia 1 (zimne) | 170 | 10,4 (6,2–13,2) | 5,5 (4,0–7,3) | 6,9 (4,8–8,7) | 10,0; 5,8 |
| odchylka_odcienia | linie 2-3 (ciepłe) | 28 | 3,7 (2,8–7,3) | 3,6 (3,3–5,2) | 5,0 (3,5–6,2) | 5,1; 4,1 |
| ok | linia 1 (zimne) | 300 | 9,9 (8,4–13,0) | 4,2 (2,7–5,4) | 5,7 (4,2–7,4) | 9,1; 3,8 |
| ok | linie 2-3 (ciepłe) | 848 | 0,8 (0,5–7,4) | 1,5 (0,9–2,9) | 1,5 (0,9–4,2) | 3,5; 1,9 |

### Tabela 18. ΔE od wzorca kolekcji według kolekcji i światła

Mediana (25.–75. percentyl). Kolekcje tylko z jednego światła (Grafit; Dąb Natura i Terra) zmieniają się po
normalizacji mało, bo ich wzorzec pochodzi z tego samego światła. Duże zmiany mają kolekcje z obu świateł. Carrara
i Mono Biały pod ciepłym światłem mają po normalizacji identyczne ΔE wszystkich płytek (np. 3,5 (3,5–3,5)), bo prawie
cała płytka jest przycięta do bieli (tabela 21). Pod ciepłym światłem trening ma tylko 2-9 zdjęć odchyłki w kolekcji.

| Klasa | Kolekcja | Światło | Zdjęcia | ΔE przed | ΔE po | ΔE po, bez przycięcia do 255 |
|---|---|---|---|---|---|---|
| odchylka_odcienia | Beton Loft | ciepłe (linie 2, 3) | 4 | 6,7 (5,9–7,3) | 6,7 (5,7–6,9) | 6,7 (5,8–6,9) |
| odchylka_odcienia | Beton Loft | zimne (linia 1) | 51 | 9,1 (7,7–10,0) | 6,5 (4,9–7,8) | 6,4 (4,9–7,8) |
| odchylka_odcienia | Carrara | ciepłe (linie 2, 3) | 5 | 9,0 (8,9–9,5) | 3,5 (3,5–3,5) | 6,6 (6,1–8,4) |
| odchylka_odcienia | Carrara | zimne (linia 1) | 40 | 12,9 (11,1–14,4) | 7,2 (6,1–8,2) | 8,1 (7,2–9,3) |
| odchylka_odcienia | Dąb Natura | ciepłe (linie 2, 3) | 8 | 3,1 (2,7–3,5) | 4,9 (4,2–5,2) | 4,9 (4,1–5,1) |
| odchylka_odcienia | Grafit | zimne (linia 1) | 39 | 3,8 (2,9–5,1) | 3,8 (3,1–5,2) | 3,8 (3,0–5,1) |
| odchylka_odcienia | Mono Biały | ciepłe (linie 2, 3) | 2 | 10,5 (9,6–11,4) | 2,3 (2,3–2,3) | 6,2 (5,9–6,6) |
| odchylka_odcienia | Mono Biały | zimne (linia 1) | 40 | 13,8 (11,1–15,3) | 5,1 (3,6–6,2) | 8,4 (6,6–9,6) |
| odchylka_odcienia | Terra | ciepłe (linie 2, 3) | 9 | 2,9 (2,5–3,1) | 3,7 (3,3–4,0) | 3,7 (3,3–3,9) |
| ok | Beton Loft | ciepłe (linie 2, 3) | 132 | 5,6 (5,3–5,7) | 3,2 (2,9–3,6) | 3,2 (2,9–3,7) |
| ok | Beton Loft | zimne (linia 1) | 82 | 8,9 (8,8–9,2) | 4,9 (4,7–5,2) | 4,9 (4,7–5,2) |
| ok | Carrara | ciepłe (linie 2, 3) | 115 | 7,8 (7,6–8,3) | 3,5 (3,5–3,5) | 4,6 (4,2–5,0) |
| ok | Carrara | zimne (linia 1) | 69 | 13,2 (12,8–13,7) | 5,9 (5,6–6,2) | 7,3 (7,1–7,6) |
| ok | Dąb Natura | ciepłe (linie 2, 3) | 228 | 0,6 (0,5–0,7) | 1,0 (0,7–1,3) | 1,0 (0,7–1,3) |
| ok | Grafit | zimne (linia 1) | 70 | 0,9 (0,7–1,1) | 0,9 (0,7–1,2) | 0,9 (0,6–1,1) |
| ok | Mono Biały | ciepłe (linie 2, 3) | 113 | 9,1 (8,7–9,5) | 2,3 (2,3–2,3) | 5,4 (5,0–5,7) |
| ok | Mono Biały | zimne (linia 1) | 79 | 13,0 (12,6–13,2) | 3,5 (3,2–3,8) | 7,5 (7,2–7,8) |
| ok | Terra | ciepłe (linie 2, 3) | 260 | 0,5 (0,3–0,7) | 0,9 (0,6–1,2) | 0,9 (0,6–1,2) |

### Tabela 19. Dobre płytki tej samej kolekcji pod zimnym i ciepłym światłem (sprawdziany N4, N4b)

Średni kolor dobrych płytek (L\* jasność 0-100, a\* zielony–czerwony, b\* niebieski–żółty). Normalizacja usuwa żółte
zabarwienie ciepłego światła (b\* Beton Loft z 11,4 na 1,6, tak jak pod zimnym 1,1), ale nie wyrównuje jasności:
po normalizacji płytka spod ciepłego światła jest jaśniejsza o 7,9 (Beton Loft) do 12,4 (Mono Biały, bez przycięcia)
jednostki L\*. Przy przycięciu do 255 Carrara i Mono Biały pod ciepłym światłem stają się czystą bielą (L\* 100).

| Kolekcja | Etap | Zdjęcia (zimne; ciepłe) | L\*; a\*; b\* zimne | L\*; a\*; b\* ciepłe | ΔE zimne – ciepłe |
|---|---|---|---|---|---|
| Beton Loft | przed | 82; 132 | 60,6; -0,8; 1,2 | 50,6; 1,5; 11,4 | 14,4 |
| Beton Loft | po | 82; 132 | 60,7; -0,4; 1,1 | 68,6; -0,3; 1,6 | 7,8 |
| Beton Loft | po, bez przycięcia do 255 | 82; 132 | 60,7; -0,4; 1,1 | 68,6; -0,2; 1,6 | 7,8 |
| Carrara | przed | 69; 115 | 90,6; -0,4; 1,6 | 76,6; 2,5; 16,9 | 20,9 |
| Carrara | po | 69; 115 | 90,9; 0,1; 1,4 | 100,0; -0,0; 0,1 | 9,2 |
| Carrara | po, bez przycięcia do 255 | 69; 115 | 90,8; 0,1; 1,4 | 102,4; 0,1; 2,4 | 11,6 |
| Mono Biały | przed | 79; 113 | 94,2; -0,4; 0,5 | 79,8; 2,2; 16,8 | 21,8 |
| Mono Biały | po | 79; 113 | 94,4; 0,2; 0,2 | 100,0; -0,0; 0,0 | 5,6 |
| Mono Biały | po, bez przycięcia do 255 | 79; 113 | 94,4; 0,2; 0,2 | 106,8; -0,5; 1,7 | 12,5 |

### Tabela 20. AUC „odchyłka odcienia / ok” wyniku ΔE w każdym świetle (sprawdzian N5)

AUC to szansa, że losowa płytka z odchyłką ma większe ΔE niż losowa dobra płytka z tego samego światła. Pod ciepłym
światłem jest tylko 28 zdjęć odchyłki, w tym 7 z kolekcji Carrara i Mono Biały, które po normalizacji są prawie całe
białe, więc ten wynik jest niepewny.

| Światło | Odchyłka; ok | AUC przed (95%) | AUC po (95%) | AUC po, bez przycięcia do 255 (95%) |
|---|---|---|---|---|
| linia 1 (zimne) | 170; 300 | 0,535 (0,476–0,588) | 0,716 (0,666–0,765) | 0,643 (0,587–0,693) |
| linie 2-3 (ciepłe) | 28; 848 | 0,674 (0,608–0,737) | 0,862 (0,804–0,917) | 0,823 (0,763–0,882) |

### Tabela 21. Piksele płytki przycięte do 255 (średnio; najwięcej na jednym zdjęciu)

Przycięty piksel to piksel z wartością 255 w którymkolwiek kanale: jego prawdziwa barwa jest nieznana.

| Światło | Kolekcja | Zdjęcia | Przed | Po |
|---|---|---|---|---|
| ciepłe (linie 2, 3) | Beton Loft | 160 | 0,0%; 0,0% | 0,0%; 0,0% |
| ciepłe (linie 2, 3) | Carrara | 132 | 1,3%; 1,9% | 80,9%; 98,2% |
| ciepłe (linie 2, 3) | Dąb Natura | 265 | 0,0%; 0,0% | 0,0%; 0,2% |
| ciepłe (linie 2, 3) | Mono Biały | 128 | 1,7%; 2,0% | 98,4%; 100,0% |
| ciepłe (linie 2, 3) | Terra | 302 | 0,0%; 0,0% | 0,0%; 0,1% |
| zimne (linia 1) | Beton Loft | 330 | 0,0%; 0,0% | 0,0%; 0,0% |
| zimne (linia 1) | Carrara | 279 | 2,9%; 5,0% | 3,5%; 7,5% |
| zimne (linia 1) | Grafit | 281 | 0,0%; 0,0% | 0,0%; 0,0% |
| zimne (linia 1) | Mono Biały | 260 | 3,7%; 7,2% | 4,6%; 17,5% |

### Tabela 22. Zdjęcia pominięte w ΔE (maska bez czworokąta, tabela 4)

| Światło | Klasa | Zdjęcia |
|---|---|---|
| ciepłe (linie 2, 3) | odchylka_odcienia | 2 |
| ciepłe (linie 2, 3) | odprysk | 2 |
| ciepłe (linie 2, 3) | ok | 52 |
| ciepłe (linie 2, 3) | pekniecie | 3 |
| ciepłe (linie 2, 3) | plama_szkliwa | 4 |

**Rysunek 2.** Zdjęcia treningu przed i po normalizacji: dobra płytka trzech kolekcji z obu świateł i odchyłka
odcienia Beton Loft (po jednym losowym zdjęciu, ziarno 2026; identyfikatory w `wyniki_c3_normalizacja.json`, klucz
`rysunek`). Kolumny: linia 1 przed, linia 1 po, linia 2 albo 3 przed, linia 2 albo 3 po. Pod zimnym światłem
normalizacja prawie nic nie zmienia. Pod ciepłym usuwa żółte zabarwienie, ale płytki wychodzą jaśniejsze niż pod
zimnym, Mono Biały staje się jednolicie biały (znika pas odblasku), a taśma zostaje beżowa.

![Przed i po normalizacji do karty szarości](img/c3_normalizacja.jpg)


### Ablacja v2 na test_B: co naprawia wady spod ciepłego światła

**Dlaczego v1 gubił wady spod ciepłego światła.** Kamera na linii 1 widzi płytkę na ciemnej taśmie pod zimną lampą,
a na liniach 2 i 3 na beżowej taśmie pod ciepłą lampą. W treningu 85% zdjęć wad pochodzi z linii 1, a dobre płytki
głównie z linii 2 i 3 (docs/c3_zbiory.md, tabela 4a). v1 nauczył się więc prostszej reguły niż wada: „ciemne tło
i zimne światło to wada”. Widać to na trzy sposoby. Sam kolor taśmy i karty, bez płytki, przewiduje wadę prawie tak
trafnie jak znajomość linii (tabela 2). Zamiana taśmy na jasną albo ciemną zmienia decyzję v1 na 181 z 330 zdjęć
walidacji (docs/c3_v2_augmentacja.md, tabela 11). Na liniach 2 i 3 v1 nazywa wadą 36-39% wad (tabela 23), a pod
zimnym światłem linii 1 82% (tabela 8).

**Jak liczę ablację.** Każdy etap dokłada do poprzedniego jeden element v2; schemat uczenia (EfficientNet-B0, 5 epok
głowicy i 15 epok całej sieci) jest wszędzie ten sam. Każdy etap uczyłem dwa razy (ziarno 0 i 1), bo dwa przebiegi
pełnej v2 różniły się na walidacji o 0,094 macro-F1. Każdy z 12 modeli oceniłem raz na test_B (600 zdjęć z linii 2 i 3,
wrzesień 2026, 300 zdjęć wad). **Wady nazwane wadą**: odsetek zdjęć wad, którym model dał dowolną klasę wady, czyli
płytka nie przeszłaby jako dobra. Wkład elementu uznaję za potwierdzony (sprawdzian E), gdy wzrost widać w obu parach
przebiegów w co najmniej 95% z 1000 losowań zdjęć.

### Tabela 23. Ablacja: wkład każdego elementu v2 na test_B

Średnio z dwóch przebiegów uczenia, w nawiasie przebieg z ziarnem 0 i z ziarnem 1. Test_B ma tylko ciepłe światło
linii 2 i 3.

| Etap | Co dochodzi | Wady nazwane wadą | Zmiana wobec poprzedniego etapu (pp) | Pęknięcia i odpryski nazwane wadą | Dobre płytki do kontrolera | Macro-F1 | Czułość: odchyłka odcienia; wypaczenie | Wkład potwierdzony (E) |
|---|---|---|---|---|---|---|---|---|
| 0 | v1: bez normalizacji i bez augmentacji | 37,7% (36,3%; 39,0%) | – | 66,7% (64,2%; 69,2%) | 0,7% (0,7%; 0,7%) | 0,511 (0,501; 0,521) | 0,050; 0,000 | – |
| 1 | sama normalizacja kartą szarości | 36,3% (38,0%; 34,7%) | −1,3 | 65,4% (70,0%; 60,8%) | 0,2% (0,0%; 0,3%) | 0,497 (0,515; 0,479) | 0,025; 0,000 | nie (E1 obalił) |
| 2 | + podmiana taśmy wokół płytki | 43,5% (45,3%; 41,7%) | +7,2 | 71,7% (75,8%; 67,5%) | 1,7% (2,0%; 1,3%) | 0,557 (0,572; 0,543) | 0,008; 0,067 | tak (E2 nie obalił) |
| 3 | + temperatura barwowa i jasność | 47,2% (48,3%; 46,0%) | +3,7 | 78,8% (80,8%; 76,7%) | 3,3% (1,3%; 5,3%) | 0,577 (0,593; 0,560) | 0,000; 0,100 | nie (E3 obalił) |
| 4 | + balans linii w próbkowaniu | 47,0% (49,7%; 44,3%) | −0,2 | 76,2% (77,5%; 75,0%) | 2,0% (3,7%; 0,3%) | 0,574 (0,590; 0,558) | 0,008; 0,083 | nie (E4 obalił) |
| 5 | + odbicie, perspektywa i szum (pełna v2) | 53,3% (53,0%; 53,7%) | +6,3 | 85,8% (85,0%; 86,7%) | 3,2% (3,3%; 3,0%) | 0,615 (0,619; 0,612) | 0,042; 0,092 | tak (E5 nie obalił) |

Jak to czytać: od v1 do pełnej v2 odsetek wad wychwyconych na liniach 2 i 3 rośnie z 37,7% do 53,3%, a pęknięć
i odprysków z 66,7% do 85,8%. Potwierdzony wkład mają dwa elementy: zasłonięcie prawdziwej taśmy oraz odbicie,
perspektywa i szum. Moje wyjaśnienie, niesprawdzone osobno: po zasłonięciu taśmy model nie rozpozna już linii po tle,
a odbicie, perspektywa i szum pokazują mu każdą płytkę na wiele sposobów, więc mniej zapamiętuje pojedyncze zdjęcia
(na części uczącej v1 dochodzi do trafności 0,998, pełna v2 do 0,888; docs/c3_v2_augmentacja.md, tabela 13). Sama
normalizacja kolorów nie pomaga; zgadza się to z tym, że po niej taśma i reszta karty nadal zdradzają linię (tabele 13
i 14). Wyrównanie linii w losowaniu nic nie dokłada w tej kolejności, czyli gdy taśma jest już zasłonięta; czy
pomogłoby bez podmiany taśmy, nie sprawdzałem. Zmiana barwy daje wzrost w obu przebiegach, ale w jednym za mały, żeby
przejść próg. Odchyłki odcienia i wypaczenia pod ciepłym światłem nie rozpoznaje żaden etap; nie jest to skutek
augmentacji, bo v1 też ich tu nie rozpoznaje.

### Tabela 24. Każdy model osobno: test_B i walidacja

Walidacja to 330 zdjęć z treningu, w tym 127 zdjęć wad spod zimnego i 23 spod ciepłego światła. Najwyższe macro-F1
na walidacji ma etap 2 (0,837), a na test_B pełna v2: walidacja, zdominowana przez linię 1, źle wybiera wariant dla
linii 2 i 3 (opis, bez osobnego sprawdzianu).

| Etap | Ziarno | test_B: wady nazwane wadą | test_B: krytyczne nazwane wadą | test_B: ok do kontrolera | test_B: macro-F1 | test_B: AUC wada / ok | walidacja: macro-F1 | walidacja: wady nazwane wadą, zimne; ciepłe |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 109 z 300 (36,3%) | 64,2% | 0,7% | 0,501 | 0,772 | 0,807 | 82,7%; 34,8% |
| 0 | 1 | 117 z 300 (39,0%) | 69,2% | 0,7% | 0,521 | 0,780 | 0,767 | 74,8%; 39,1% |
| 1 | 0 | 114 z 300 (38,0%) | 70,0% | 0,0% | 0,515 | 0,754 | 0,741 | 77,2%; 34,8% |
| 1 | 1 | 104 z 300 (34,7%) | 60,8% | 0,3% | 0,479 | 0,763 | 0,775 | 75,6%; 34,8% |
| 2 | 0 | 136 z 300 (45,3%) | 75,8% | 2,0% | 0,572 | 0,773 | 0,837 | 88,2%; 43,5% |
| 2 | 1 | 125 z 300 (41,7%) | 67,5% | 1,3% | 0,543 | 0,776 | 0,818 | 79,5%; 47,8% |
| 3 | 0 | 145 z 300 (48,3%) | 80,8% | 1,3% | 0,593 | 0,786 | 0,797 | 83,5%; 47,8% |
| 3 | 1 | 138 z 300 (46,0%) | 76,7% | 5,3% | 0,560 | 0,778 | 0,805 | 78,7%; 39,1% |
| 4 | 0 | 149 z 300 (49,7%) | 77,5% | 3,7% | 0,590 | 0,795 | 0,782 | 81,9%; 47,8% |
| 4 | 1 | 133 z 300 (44,3%) | 75,0% | 0,3% | 0,558 | 0,786 | 0,784 | 79,5%; 43,5% |
| 5 | 0 | 159 z 300 (53,0%) | 85,0% | 3,3% | 0,619 | 0,793 | 0,722 | 67,7%; 56,5% |
| 5 | 1 | 161 z 300 (53,7%) | 86,7% | 3,0% | 0,612 | 0,803 | 0,816 | 77,2%; 60,9% |

### Tabela 25. Zmiana odsetka wad nazwanych wadą wobec poprzedniego etapu (sprawdziany E1-E5)

Bootstrap par: te same 1000 losowań zdjęć test_B (ze zwracaniem, ziarno 2026) dla obu modeli pary; przebieg z ziarnem
0 porównuję z przebiegiem z ziarnem 0 poprzedniego etapu, a ziarno 1 z ziarnem 1.

| Etap | Ziarno | Zmiana | Przedział 95% | Losowania bez wzrostu |
|---|---|---|---|---|
| 1 | 0 | +0,017 | −0,014 – 0,048 | 15,3% |
| 1 | 1 | −0,043 | −0,077 – −0,010 | 99,7% |
| 2 | 0 | +0,073 | 0,036 – 0,111 | 0,0% |
| 2 | 1 | +0,070 | 0,029 – 0,115 | 0,0% |
| 3 | 0 | +0,030 | −0,004 – 0,064 | 5,7% |
| 3 | 1 | +0,043 | 0,010 – 0,078 | 0,6% |
| 4 | 0 | +0,013 | −0,029 – 0,054 | 27,1% |
| 4 | 1 | −0,017 | −0,048 – 0,012 | 89,8% |
| 5 | 0 | +0,033 | 0,000 – 0,069 | 2,8% |
| 5 | 1 | +0,093 | 0,054 – 0,134 | 0,0% |

### Tabela 26. Czułość klas na test_B (średnio z dwóch przebiegów)

| Etap | ok | pekniecie | odprysk | plama_szkliwa | odchylka_odcienia | wypaczenie |
|---|---|---|---|---|---|---|
| 0 | 0,993 | 0,592 | 0,700 | 0,500 | 0,050 | 0,000 |
| 1 | 0,998 | 0,583 | 0,692 | 0,475 | 0,025 | 0,000 |
| 2 | 0,983 | 0,658 | 0,750 | 0,650 | 0,008 | 0,067 |
| 3 | 0,967 | 0,700 | 0,850 | 0,650 | 0,000 | 0,100 |
| 4 | 0,980 | 0,708 | 0,775 | 0,708 | 0,008 | 0,083 |
| 5 | 0,968 | 0,817 | 0,875 | 0,767 | 0,042 | 0,092 |

## SQL i kod

Kolejność uruchomienia z katalogu głównego repozytorium (baza `glazurex.duckdb`, `v1_transfer` wytrenowany i oceniony
na test_A wcześniej, docs/c3_v1_transfer.md i docs/c3_test_a.md; OpenCV dodane do projektu: `poetry add
opencv-python-headless`, wersja 5.1.0):

```bash
# 1. próba kodu oceny na walidacji (wyniki w katalogu tymczasowym), potem jedyna ocena test_B (tabele 1, 5-8, 11)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v1_transfer
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v1_transfer
# 2. maska, kolory, sonda, sprawdziany S1-S6, podział na linie (tabele 1-4, 8-12, rysunek 1)
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_skrot
# 3. zapis w MLflow (serwer: poetry run pypyr start_mlflow); przebieg v1_transfer z metrykami test_B
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v1_transfer
# 4. normalizacja kolorów, sprawdziany N1-N6 (tabele 1, 13-22, rysunek 2); tylko trening, ok. 45 s
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_normalizacja
# 5. ablacja v2 (tabele 1, 23-26): uczenie wariantów 1-4 z ziarnem 0 i 1 (MPS, ok. 18 min każdy, gdy jeden naraz;
#    v1 i pełna v2 mają już oba przebiegi), próba na walidacji i jedyna ocena na test_B każdego modelu, analiza
for w in v2_ablacja_1_normalizacja v2_ablacja_2_tlo v2_ablacja_3_barwa v2_ablacja_4_balans; do
  for z in 0 1; do PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.$w.trening --ziarno $z; done
  PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja $w --wersja ${w}_ziarno_1
  PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja $w --wersja ${w}_ziarno_1
done
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --proba --wersja v1_transfer_ziarno_1 \
  --wersja v2_augmentacja_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.porownanie --zbior test_B --wersja v1_transfer_ziarno_1 \
  --wersja v2_augmentacja_ziarno_1
PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_ablacja
for w in v2_ablacja_1_normalizacja v2_ablacja_2_tlo v2_ablacja_3_barwa v2_ablacja_4_balans v1_transfer v2_augmentacja; do
  PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja $w
done
# testy kodu
poetry run pytest api/tests/test_wady_porownanie.py api/tests/test_wady_c3_skrot.py api/tests/test_wady_kolor.py \
  api/tests/test_wady_v2_augmentacja.py api/tests/test_wady_c3_ablacja.py
```

### Zapytanie: zdjęcia zbioru (trening do sondy, test_B do oceny)

`api/api/ai/wady_model/dane.py` (`metadane_zbioru`); trening dzieli na część uczącą i walidację plik
`evals/podzial_walidacji.json` (`wczytaj_podzial`), a zdjęcia czyta adapter `api/api/adapters/pliki/zdjecia.py`.

```sql
SELECT id_zdjecia, sciezka, etykieta, linia, warunki, id_partii, rodzina_kolekcji, format
FROM metadane_zdjec
WHERE zbior = ?          -- 'trening' (c3_skrot.py) albo 'test_B' (porownanie.py --zbior test_B)
ORDER BY id_zdjecia
```

### Kod: maska płytki i kolory (tabele 3 i 4, rysunek 1)

`c3_skrot.py`, funkcje `maska_plytki` i `cechy_zdjecia`, w skrócie:

```python
lab = cv2.cvtColor(cv2.GaussianBlur(obraz / 255.0, (0, 0), 3.0), cv2.COLOR_RGB2LAB)
odleglosc = np.linalg.norm(lab - np.median(lab[ramka_8px_bez_rogu_karty], axis=0), axis=2)  # od koloru taśmy
_, inne = cv2.threshold(log(1 + odleglosc) w skali 0-255, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
inne[strefa_karty] = 0                                     # y 284-319, x 0-34: karta szarości z marginesem 5 px
inne = otwarcie 7 × 7, zamknięcie 11 × 11
kontur = max(cv2.findContours(inne, cv2.RETR_EXTERNAL, ...), key=cv2.contourArea)
wielokat = cv2.approxPolyDP(kontur, eps * obwód)          # eps 0,01 … 0,05, aż wyjdą najwyżej 4 wierzchołki
taśma = poza dylatacją (maska ∪ inne) o 7 px i poza strefą karty
kolor taśmy = średnie R, G, B pikseli taśmy; kolor karty = średnie R, G, B kwadratu x 10-25, y 294-309
```

### Kod: sonda i sprawdziany S1-S5 (tabele 1 i 2)

`c3_skrot.py`, funkcje `sonda`, `wynik_walidacji`, `wynik_krzyzowy`, `ocena_zestawow`, `permutacje_s1`,
`sprawdziany_treningu`:

```python
sonda = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))     # C = 1
auc_walidacja = roc_auc_score(y_walidacji, sonda.fit(x_uczacej, y_uczacej).predict_proba(x_walidacji)[:, 1])
krzyzowa: StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=2026), grupy = id_partii
S2 / S5: ta sama krzyżowa osobno wśród zdjęć z linii 1 i wśród zdjęć z linii 2 i 3
S1: 1000 razy rng.permutation(y_uczacej), AUC na prawdziwych y_walidacji (rng = default_rng(2026))
S1b: 1000 razy rng.permutation(y_uczacej) i rng.permutation(y_walidacji)
przedział 95%: 1000 losowań zdjęć walidacji ze zwracaniem, percentyle 2,5 i 97,5
```

### Kod: test_B i linie (tabele 5-12, sprawdziany T1-T7, L1, L2, S6)

Ocenę test_B liczy `porownanie.py` (`ocen`, `miary`, `sprawdziany`, `sprawdziany_okresu`); odniesieniem T6 i T7 jest
klucz `zbiory.test_A.wersje.v1_transfer.swiatla` w `wyniki_porownanie.json`. Podział na linie i AUC liczy
`c3_skrot.py` (`czesc_testowa`, `miary_linii`, `auc_v1`, `sprawdzian_linii`) z przewidywań zapisanych przy jedynej
ocenie każdego zbioru, tym samym kodem miar (`porownanie.miary`):

```python
pred = pd.read_csv("api/api/ai/wady_model/evals/predykcje/v1_transfer_<zbiór>.csv")   # etykieta, linia, przewidziana, p_*
for linia, g in pred.groupby("linia"):
    wady_nazwane_wada = (g.przewidziana != "ok")[g.etykieta != "ok"]                 # trafione z wszystkich wad
    ok_do_kontrolera = (g.przewidziana != "ok")[g.etykieta == "ok"]
    auc = roc_auc_score(g.etykieta != "ok", 1 - g.p_ok)
L1 / L2: |wady(linia 2) − wady(linia 3)| > 20 pp albo |ok(linia 2) − ok(linia 3)| > 10 pp → obalił
```

### Kod: normalizacja, kolor płytki i ΔE (tabele 13-22, rysunek 2)

`api/api/ai/wady_model/kolor.py` (wspólny moduł, mogą go używać wersje modelu) i `c3_normalizacja.py` (`pomiary`,
`karta_i_tasma`, `delta_e`, `tabele_odcienia`, `sprawdziany`), w skrócie:

```python
mnozniki = 118 / obraz[294:310, 10:26].reshape(-1, 3).mean(axis=0)        # kwadrat karty, osobno R, G, B
po = np.clip(np.rint(obraz * mnozniki), 0, 255).astype(np.uint8)           # kolor.normalizuj
bez_przyciecia = obraz * mnozniki                                           # tylko do N4b

pierscien = piksele x 7-28, y 291-312 bez kwadratu karty                    # N2
polowa = prawa połowa kwadratu (x 18-25) * 118 / lewa połowa (x 10-17)      # N2b
odleglosc_od_krawedzi = min(x − 5, 29 − x, y − 289, 314 − y) dla karty x 5-29, y 289-314   # tabela 15
taśma = c3_skrot.maska_plytki(obraz)["tasma"]                               # maska ze zdjęcia przed normalizacją

płytka = cv2.erode(maska płytki, 13 × 13) bez strefy karty                  # zwężenie o 6 px
lab = mediana(kolor.na_lab(piksele płytki))                                 # sRGB → CIELAB, biel D65
wzorzec[kolekcja] = średnia lab dobrych płytek kolekcji (czworokąt, wszystkie linie)
ΔE wady = kolor.delta_e76(lab, wzorzec); ΔE dobrej = od średniej pozostałych dobrych płytek kolekcji
N2, N2b, N3: auc_krzyzowa(cechy, R G B, cel = linia 1), StratifiedGroupKFold(5, ziarno 2026), grupy = id_partii
N4: delta_e76(średni lab dobrych pod zimnym, średni lab dobrych pod ciepłym) w Beton Loft, Carrara, Mono Biały
N5: roc_auc_score(odchyłka = 1 / ok = 0, ΔE) osobno w linii 1 i w liniach 2-3
N6: c3_skrot.wynik_walidacji(cechy, taśma R G B + pierścień R G B po normalizacji), AUC na walidacji
```

Zdjęcia treningu czyta to samo zapytanie co wyżej (`zbior = 'trening'`).

### Kod: ablacja (tabele 23-26, sprawdziany E, J, K, Z)

Warianty uczy `ucz` z `versions/v2_augmentacja/trening.py` z inną `Konfiguracja` (`versions/v2_ablacja_*/trening.py`);
pełna v2 to `Konfiguracja()` i losuje dokładnie tak jak przed dodaniem konfiguracji (sprawdzone na 60 augmentacjach
wobec wersji z gita). Analiza: `c3_ablacja.py` (`miary_modelu`, `bootstrap_wad`, `analiza`), w skrócie:

```python
Konfiguracja(tlo, barwa, balans, geometria)       # etap 1: wszystko False; 2: tlo; 3: + barwa; 4: + balans; 5: wszystko
wady_nazwane_wada = (przewidziana != "ok")[etykieta != "ok"].mean()                # na test_B, każdy model osobno
E_k: dla ziarna z w (0, 1): indeksy = porownanie.losowania(600, 2026, 1000)        # te same dla obu modeli pary
     różnice = [wady(etap k, z)[i] − wady(etap k − 1, z)[i] for i in indeksy]
     obalił, gdy w którymkolwiek z: odsetek różnic ≤ 0 > 5%
J_k, K_k: średnia z dwóch ziaren macro-F1 i odsetka `ok` nazwanych wadą, etap k − etap k − 1
Z_k: |macro-F1(ziarno 1) − macro-F1(ziarno 0)| > 0,05
```

## Decyzje podjęte bez użytkownika

- **AUC sondy liczę na walidacji i krzyżowo na treningu, a nie na testach.** Sonda nie jest wersją modelu, a zbiory
  testowe służą tylko do oceny wersji (CLAUDE.md, zasada 1). Z tego samego powodu kolorów nie liczyłem na zdjęciach
  testowych.
- **Na test_B oceniłem tylko `v1_transfer`**, tak jak w zadaniu. `porownanie.py` dostał opcję `--wersja`; bez niej
  oceniłby też `v1_linear_probe`. T3 (para wersji) dla test_B więc nie powstał; `v1_linear_probe` nadal można ocenić
  na test_B jeden raz.
- **Podział test_A na linie liczę z zapisanych przewidywań**, bez ponownego otwierania zdjęć test_A.
- **Nowe sprawdziany test_B (T6, T7) i linii (L1, L2)** zapisałem w kodzie przed oceną test_B. T4 i T5 dla zbioru bez
  jednego ze świateł mają teraz werdykt „nie dotyczy” zamiast błędu programu.
- **S1 zostaje „obalił”.** Błąd w punkcie odniesienia zauważyłem po wyniku. Poprawka (S1b) i S6 są dopisane po
  wynikach i tak oznaczone.
- **S5 (położenie płytki) i S6 (AUC `v1_transfer`) wykraczają poza zadanie.** Dodałem je, bo na nakładkach płytki
  wad często wychodziły poza kadr (S5: to nie jest drugi skrót) i bo trzeba było rozróżnić „model nie widzi wady” od
  „model ma przesunięty próg” (S6).
- **Sonda dostała wiersz w `evals/porownanie.md`** jako „linia bazowa”, a nie jako „Wady płytek vN”, bo nie jest
  kandydatem do wdrożenia. Do MLflow trafił tylko nowy przebieg `v1_transfer` z metrykami test_B; sondy nie zapisuję,
  bo nie ma katalogu w `versions/`.
- **OpenCV w wersji bez interfejsu okienkowego** (`opencv-python-headless`), bo kod tylko liczy maski i rysuje
  nakładki do pliku.
- **Normalizacja jako wspólny moduł `ai/wady_model/kolor.py`**, a nie kod w raporcie, bo następna wersja modelu
  będzie jej potrzebować. Zwraca zdjęcie uint8 (jak kontrakt `base.py`), więc przycina wartości ponad 255. Wersja
  bez przycięcia jest w raporcie tylko jako sprawdzian (N4b).
- **ΔE to ΔE\*ab (CIE 1976) z własnego przeliczenia sRGB → CIELAB** (biel D65; test zgodności z OpenCV: różnica
  poniżej 0,5). Instrukcja wad nie podaje miary odcienia, a ΔE 2000 wymagałoby nowej biblioteki.
- **Kolor płytki to mediana pikseli maski zwężonej o 6 px**, żeby pas odblasku lampy i krawędź z cieniem nie
  przesuwały wyniku. **Wzorzec kolekcji liczę ze wszystkich linii**, tak jak w zadaniu („średnia płytek dobrych tej
  samej kolekcji”). Dlatego przed normalizacją ΔE w kolekcjach z obu świateł mierzy głównie światło. Dobre płytki mierzę
  bez nich samych we wzorcu.
- **63 zdjęcia z maską bez czworokąta pomijam w ΔE** (tabela 22), bo maska obejmuje tam też fragment taśmy.
- **Kolor karty po normalizacji sprawdzam na pikselach, których normalizacja nie użyła** (pierścień, a po wyniku N2
  także połowa kwadratu). Sprawdzenie samego kwadratu byłoby puste, bo jest on równy 118 z założenia.
- **Sondy po normalizacji (N6) dostały wiersz w `evals/porownanie.md`** jako linia bazowa, tą samą miarą i na tej samej
  walidacji co sonda skrótu. Samej normalizacji nie wpisuję jako wersji, bo nie oceniałem z nią żadnego modelu.
- **Ablacja z dwoma przebiegami na etap.** Dwa przebiegi pełnej v2 różniły się na walidacji o 0,094 macro-F1, więc
  przy jednym przebiegu różnica między etapami mogłaby być przypadkiem. Dlatego każdy wariant uczyłem z ziarnem 0 i 1,
  a na test_B oceniłem też przebiegi z ziarnem 1 v1 i pełnej v2 (dotąd ocenione tylko na walidacji). Każdy z 12
  modeli trafił na test_B raz.
- **Warianty ablacji to osobne wersje** (`versions/v2_ablacja_1_normalizacja` … `v2_ablacja_4_balans`, wiersze
  w `evals/porownanie.md`, przebiegi w MLflow), a przebieg z ziarnem 1 to klucz `<wersja>_ziarno_1`
  w `porownanie.py`. Kolejność etapów jest taka jak w zadaniu; wkład elementu zależy od tej kolejności (np. balans
  linii oceniłem tylko po podmianie taśmy).
- **Ablacja tylko na test_B**, jak w zadaniu: to zbiór, na którym v1 zawodził. Warianty ocenione najpierw na
  walidacji (`--proba`, potem ta sama walidacja w ocenie test_B).
- **Uczenie dwóch przebiegów naraz na MPS** (dwa procesy), żeby skrócić czas. Nie zmienia to wyników poza zwykłą
  niepowtarzalnością MPS; czasy epok w `artefakty.json` są przez to dłuższe niż przy jednym uczeniu.

## Pytania

- Do Grzegorza Lisa: jaki jest koszt wady krytycznej przepuszczonej do klienta, a jaki koszt płytki niepotrzebnie
  odesłanej do kontrolera? Bez tego nie ustalimy progu odbioru recall (na test_B 64,2%) ani progu decyzji osobno dla
  każdego światła.
- Do właściciela zbiorów (pytanie z docs/c3_zbiory.md wciąż otwarte): czy z archiwum stacji są zdjęcia wad z linii 2
  i 3 z okresu treningu? Na test_B wypaczenia i odchyłki odcienia spod ciepłego światła model prawie całkiem przepuszcza
  (0 z 60 i 2 z 60), a w treningu jest po 30 takich zdjęć.
- Do Grzegorza Lisa: jaką różnicę barwy od wzorca kolekcji kontroler uznaje za odchyłkę odcienia? Instrukcja podaje
  tylko przykład („płytka Terra wyraźnie bardziej czerwona od wzorca”), a bez progu ΔE nie wiadomo, czy mediana 5,5
  (odchyłka w linii 1 po normalizacji) to dużo.
- Do właściciela stacji wizyjnej: czy linie 1 i 2-3 mają inną taśmę (po normalizacji ciemnoszara wobec jasnobeżowej)
  i czy lampa linii 2-3 oświetla kartę słabiej niż środek kadru? Po normalizacji płytki spod ciepłego światła wychodzą
  jaśniejsze o 7,9-12,4 L\* niż te same kolekcje spod zimnego, a karta pod ciepłym światłem nie jest jednolita.
- Do Grzegorza Lisa i właściciela stacji wizyjnej: czy da się ujednolicić tło (taśmę) i lampy stacji na liniach 1, 2
  i 3? Ablacja pokazuje, że model gubi wady tam, gdzie tło i światło różnią się od tych, na których się uczył; wspólne
  tło usunęłoby przyczynę, a nie tylko jej skutek w modelu.
- Do prowadzącego: czy następna wersja ma zostawić podmianę taśmy oraz odbicie, perspektywę i szum, a zmianę barwy
  i balans linii usunąć (nie mają potwierdzonego wkładu na test_B)? Odchyłkę odcienia i wypaczenie trzeba będzie
  wtedy rozwiązać osobno (więcej zdjęć z linii 2 i 3 albo pomiar ΔE od wzorca kolekcji).
