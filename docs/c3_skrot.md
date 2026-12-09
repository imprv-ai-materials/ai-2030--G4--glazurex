# C3: Skrót „światło = wada”: kolory tła i karty, Wady płytek v1 na test_B i w podziale na linie

Data raportu: 2026-12-09 · Wersje: Wady płytek v1 (`versions/v1_transfer`), test_B oceniony raz; sonda skrótu
(regresja logistyczna na kolorach taśmy i karty, nie wersja modelu) · Stan danych: eksport z 2026-09-30

## Wnioski

Trening ma skrót: sam kolor taśmy i karty szarości, bez żadnego piksela płytki, odróżnia na walidacji wadę od dobrej
płytki z AUC 0,784 (95%: 0,734–0,832), prawie tak samo jak reguła „linia 1 = wada” (0,798), a w obrębie jednego
światła nie odróżnia niczego (AUC 0,499 pod zimnym i 0,517 pod ciepłym; S2 nie obalił), więc cała jego informacja to
światło linii. Zaplanowany sprawdzian permutacyjny S1 formalnie ten wniosek obalił, ale przez źle dobrany punkt
odniesienia, a poprawiony po fakcie S1b go nie obalił (0 z 1000 permutacji). Na test_B (wrzesień 2026, tylko linie 2
i 3, oceniony raz) Wady płytek v1 ma macro-F1 0,501 wobec 0,772 na test_A i 0,807 na walidacji (T2 obalił) i nazywa
wadą 77 ze 120 pęknięć i odprysków (64,2% wobec 91,2% na test_A), żadnego z 60 wypaczeń i 2 z 60 odchyłek odcienia,
a do kontrolera odsyła 2 z 300 dobrych płytek (macierz pomyłek: tabela 6). Spadek wynika ze światła, a nie z linii ani
z okresu: na test_A linia 1 ma 140 ze 170 wad nazwanych wadą, a linie 2 i 3 po 40% (L1 nie obalił), na test_B linie
2 i 3 mają 38,3% i 34,6% (L2 nie obalił), a ciepłe światło test_B (36,3%) zgadza się z ciepłym światłem test_A (40,0%;
T7 nie obalił) i odstaje od zimnego (82,4%; T6 obalił). Dla Glazurexu znaczy to, że v1 nie awansuje (`current.yaml`
zostaje `null`), bo na liniach 2 i 3, czyli przy dwóch trzecich płytek na taśmie (docs/c3_zbiory.md, tabela 7a),
przepuściłby jako dobre 191 z 300 zdjęć wad, choć porządkuje wady wyżej niż dobre płytki (AUC 0,772; S6, dopisany po
wynikach, nie obalił), więc następna wersja musi odciąć światło i dobrać próg na walidacji, a nie na test_B.

## Tabele

Liczby pochodzą z dwóch skryptów (ścieżki względem `api/api/ai/wady_model/evals/`):
- `c3_skrot.py`: maska płytki, kolory, sonda skrótu, podział test_A i test_B na linie. Wyniki: `wyniki_c3_skrot.json`,
  cechy każdego zdjęcia treningu: `cechy_c3_skrot.csv`, tabele w tej samej postaci co niżej: `tabele_c3_skrot.md`,
  nakładki masek: `docs/img/c3_skrot_maski.jpg`.
- `porownanie.py`: ocena `v1_transfer` na test_B. Wyniki: `wyniki_porownanie.json`, przewidywania dla każdego
  zdjęcia: `predykcje/v1_transfer_test_B.csv`, tabele: `porownanie.md` i `tabele_porownanie.md`.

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
na linię. S1b i S6 dopisałem po pierwszym uruchomieniu, czyli po wynikach, więc są słabsze. Werdykty liczy kod
(klucze `sprawdziany_treningu` i `test.zbiory.*.sprawdzian` w `wyniki_c3_skrot.json`, `zbiory.test_B.sprawdziany`
w `wyniki_porownanie.json`).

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
| – | Recall wad krytycznych wystarcza do wdrożenia | brak: potrzebne koszty od kierownika jakości (`jakosc_bc/zalozenia.yaml` jest pusty) | – | test_B: 77 ze 120 (64,2%) | niesprawdzony |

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
# testy kodu
poetry run pytest api/tests/test_wady_porownanie.py api/tests/test_wady_c3_skrot.py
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

## Pytania

- Do Grzegorza Lisa: jaki jest koszt wady krytycznej przepuszczonej do klienta, a jaki koszt płytki niepotrzebnie
  odesłanej do kontrolera? Bez tego nie ustalimy progu odbioru recall (na test_B 64,2%) ani progu decyzji osobno dla
  każdego światła.
- Do właściciela zbiorów (pytanie z docs/c3_zbiory.md wciąż otwarte): czy z archiwum stacji są zdjęcia wad z linii 2
  i 3 z okresu treningu? Na test_B wypaczenia i odchyłki odcienia spod ciepłego światła model prawie całkiem przepuszcza
  (0 z 60 i 2 z 60), a w treningu jest po 30 takich zdjęć.
- Do prowadzącego: którą drogę wybrać dla Wad płytek v2? (a) Uczyć na płytce wyciętej maską z tego raportu
  i wyrównać barwę do karty szarości, (b) wyrównać udział linii w treningu (wagi albo losowanie) i przemalowywać
  światło w augmentacji, (c) dobrać próg osobno dla każdego światła na walidacji. Proponuję (a) z (b), a (c) dopiero
  z kosztami od kierownika jakości.
