# C1: Cechy zachowania członków Glazurex Club do segmentacji

Data raportu: 2026-12-08 · Wersja: tabela `cechy_segmentacji` dla t0 = 2026-08-31 i 2026-09-30 (zapytanie
`api/api/ai/segmentacja/cechy_segmentacji.sql`, opisy cech `api/api/ai/segmentacja/cechy.yaml`). To cechy dla następnej
wersji segmentacji, a nie nowa wersja · Stan danych: eksport z 2026-09-30

## Wnioski

Tabela `cechy_segmentacji` opisuje 213 916 członków Club na 2026-09-30 i 217 641 na 2026-08-31 (bez kont technicznych)
dwunastoma cechami: do log R, F i M doszło, gdzie członek kupuje, co kupuje, ile oddaje i czy używa kodów promocji,
a niezależne przeliczenie w pandas i porównanie z tabelą `rfm` nie obaliły definicji (jedyny błąd, udziały kategorii
większe od 1 o 10⁻¹⁶ przez zaokrąglenia, poprawiliśmy). Nowe cechy mówią to, czego RFM nie mówi: żadna para się nie
dubluje (najsilniejsza korelacja to −0,63 między log M a stopą zwrotów, próg 0,7), R, F i M wyjaśniają najwyżej 45%
zmienności stopy zwrotów i najwyżej 26% każdej z pozostałych cech, a zależności między cechami prawie nie zmieniły się od
sierpnia 2026 ani od września 2025, choć tuż pod progami (0,045 przy 0,05 i 0,099 przy 0,10). Kartoteka nie zastępuje
zachowania: z członków pozyskanych online tylko 47,9% wydaje w e-sklepie więcej niż w salonie, a karta wykonawcy wiąże się
najmocniej z częstością zakupów (r = 0,55) i z udziałem chemii i klejów (r = 0,51; średnio 42% wartości zakupów wobec 8%
u pozostałych), więc obie cechy dobrze opisują grupy, ale ich nie wyznaczają. Dwa sprawdziany obaliły jednak założenie,
że prosta korelacja dobrze opisuje te cechy: korelacja liniowa (Pearson) i korelacja kolejności (Spearman) różnią się
o 0,38-0,40, częściowo dlatego, że 22,39% członków ma jeden zakup, a 1,9% oddało wszystko, i bez tych dwóch grup różnica
spada tylko do 0,26. Dla Glazurexu znaczy to, że marketing ma już cechy mówiące, gdzie i co klient kupuje, ale
grupowanie na nich trzeba w następnej wersji segmentacji sprawdzić także osobno na członkach z co najmniej dwoma
zakupami, bo inaczej może dzielić ludzi według miejsca jedynego zakupu.

## Tabele

**Jak liczymy.** Migawka obejmuje cały dzień t0. Okno to 24 miesiące kończące się tego dnia, tak jak w tabeli `rfm`
(docs/c1_rfm.md). Wiersz to członek z co najmniej jednym zakupem w oknie. Zakup to paragon z kartą Club albo zamówienie
e-sklepu. Konta techniczne z tabeli `konta_techniczne` (kasy salonów, a nie klienci) są wyłączone. Na 2026-09-30 to 84
karty salonowe, a na 2026-08-31 jeszcze konto C0159410, które ma w tym oknie pięć zakupów z jednego dnia.

- **log R, log F, log M** to ln(1 + x) z R, F i M liczonych dokładnie jak w tabeli `rfm`. Logarytm skraca długie ogony.
  Polecenie mówi „log R, F, M”, więc logarytm dostało też R. Segmentacja v2 używała R w dniach (tabela 15).
- **Udział e-sklepu** to wartość netto zamówień e-sklepu podzielona przez wartość netto wszystkich zakupów członka.
- **Udziały kategorii** to wartość netto pozycji danej kategorii podzielona przez wartość netto wszystkich pozycji.
  Liczymy sześć kategorii: płytki standard, płytki premium, ceramikę sanitarną, armaturę, chemię i kleje oraz akcesoria.
  Udziału mebli nie liczymy, bo to 1 minus suma sześciu pozostałych udziałów.
- **Stopa zwrotów** to wartość netto zwrotów zakupów z okna, zgłoszonych do t0, podzielona przez wartość netto tych zakupów.
- **Udział transakcji z promocją** to liczba zakupów z kodem promocji podzielona przez liczbę wszystkich zakupów. Liczy
  się każdy kod: sezonowy (np. WIOSNA20) i z maila Mailo (MAIL-…). Rabat bez kodu się nie liczy (tabela 18).
- Udziały liczymy od wartości zakupów przed zwrotami, bo zwrot nie ma pozycji ani kategorii.
- **Cechy opisowe** pochodzą z kartoteki Club. „Pozyskany online” oznacza kanał pozyskania e-sklep, kampanię w mediach
  społecznościowych albo aplikację. „Karta wykonawcy” oznacza typ karty `wykonawca`. Kartoteka to stan na dzień eksportu
  bez historii zmian, więc dla t0 = 2026-08-31 typ karty może pochodzić z dnia późniejszego niż t0. Te dwie cechy nie
  wchodzą do grupowania.
- **Korelacja** (r) mierzy, czy dwie cechy rosną razem: 1 oznacza, że zawsze razem, −1, że jedna rośnie, gdy druga
  spada, a 0 brak związku. Pearson mierzy związek liniowy na samych wartościach. Spearman robi to samo na kolejności
  członków, więc nie przejmuje się długimi ogonami. Parę z |r| ≥ 0,7 uznajemy za dublującą się informację.

Jedno zdanie o każdej kolumnie leży w `api/api/ai/segmentacja/cechy.yaml`. Z tego pliku kod bierze listę 12 cech do
grupowania i 2 opisowych, a baza komentarze kolumn. To nie jest nowa wersja segmentacji, więc nie ma wiersza
w `evals/porownanie.md` ani przebiegu w MLflow. Dostanie je pierwsza wersja, która pogrupuje członków na tych cechach.

### Tabela 1. Sprawdziany

Hipotezy i progi sprawdzianów 1-8 zapisałem w opisie `api/api/ai/segmentacja/evals/cechy_sprawdziany.py`, zanim
policzyłem cechy i korelacje na danych. Wcześniej znałem tylko strukturę danych (tabela 2) i wynik sprawdzianu 5
z docs/c1_rfm.md: zwroty zgłasza się do 20 dni po zakupie. Sprawdzian 3 obalił pierwszą wersję zapytania, więc zmieniłem
mianownik udziałów kategorii i uruchomiłem go ponownie z tym samym progiem. Oba wyniki są w tabeli 19. Sprawdzian 9
dopisałem dopiero po wyniku sprawdzianu 6, więc jego próg ustaliłem, znając już ten wynik.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Tabela `cechy_segmentacji` liczy cechy zgodnie z definicją | niezależne przeliczenie w pandas z surowych tabel (okno filtrowane po dniu, a nie po chwili; kategorie z pozycji złączonych w pandas), członek po członku, oba t0 (tabela 19) | inny zbiór członków albo choć jedna różnica: udziału lub stopy ponad 1e-9, logarytmu ponad 1e-6, kwoty ponad 0,01 zł, R, F albo cechy opisowej w ogóle | ci sami członkowie (217 641 i 213 916), 0 różnic ponad tolerancję; największa różnica udziału 5,6e-16 | nie obalił |
| 2 | log R, log F i log M to logarytmy tych samych R, F i M, na których stały Segmentacje v1 i v2 | porównanie z `rfm.sql` po wyłączeniu kont technicznych, oba t0 (tabela 19) | inny zbiór członków, choć jedna różnica R, F albo M, albo logarytm różny od ln(1 + x) o ponad 1e-12 | ci sami członkowie, 0 różnic R, F i M, największa różnica logarytmu 1,8e-15 | nie obalił |
| 3 | Wartości mieszczą się w zakresie | udziały i stopa w [0, 1], suma sześciu udziałów kategorii najwyżej 1 + 1e-9, brak kont technicznych, liczba wierszy równa liczbie członków z zakupem policzonej osobnym zapytaniem (tabela 19) | choć jedno naruszenie | pierwsza wersja zapytania: 602 (2026-08-31) i 559 (2026-09-30) udziałów kategorii większych od 1, najwyżej o 4,4e-16; po zmianie mianownika na sumę pozycji 0 naruszeń | pierwsza wersja: obalił; po poprawce: nie obalił |
| 4 | Żadna para z 12 cech nie niesie prawie tej samej informacji | macierz korelacji Pearsona, oba t0 (tabele 7-9) | \|r\| ≥ 0,7 dla którejkolwiek pary | najwyżej 0,627 (log M i stopa zwrotów); linia bazowa z przemieszanych cech najwyżej 0,0076 (tabela 10) | nie obalił |
| 5 | 9 nowych cech zachowania nie wynika z R, F i M | R² regresji liniowej każdej z nich na log R, log F i log M, oba t0 (tabela 11) | R² ≥ 0,5 dla którejkolwiek cechy | najwyżej 0,449 (stopa zwrotów, 2026-08-31); pozostałe najwyżej 0,259 | nie obalił |
| 6 | Macierz Pearsona nie jest zniekształcona przez długie ogony i nadmiar zer w udziałach | macierz korelacji Spearmana na tych samych danych, oba t0 (tabela 12) | \|Pearson − Spearman\| > 0,2 dla którejkolwiek pary | 0,395 (2026-08-31) i 0,383 (2026-09-30), w obu przypadkach log M i stopa zwrotów; ponad progiem 6 i 5 par | obalił |
| 7 | Zależności między cechami nie są cechą jednej migawki | macierz 2026-08-31 i 2025-09-30 wobec 2026-09-30 (tabela 14) | różnica w którejkolwiek komórce ponad 0,05 dla miesiąca albo ponad 0,10 dla roku | 0,045 i 0,099, w obu przypadkach log R i log F | nie obalił (na granicy) |
| 8 | Kartoteka mówi, kim klient jest, a nie jak kupuje, więc żadna cecha opisowa nie zastępuje cechy zachowania | korelacja cechy opisowej (0/1) z każdą z 12 cech, oba t0 (tabela 16) | \|r\| ≥ 0,7 dla którejkolwiek pary | najwyżej 0,552 (karta wykonawcy i log F) | nie obalił |
| 9 | Różnice ze sprawdzianu 6 biorą się z członków z jednym zakupem i z tych, którzy oddali wszystko | obie macierze na członkach z F ≥ 2 i stopą zwrotów poniżej 1, oba t0 (tabela 13) | \|Pearson − Spearman\| > 0,2 dla którejkolwiek pary także w tej grupie | 0,262 i 0,264 (log F i udział akcesoriów); ponad progiem nadal 4 pary | obalił |

### Tabela 2. Kontrole danych przed liczeniem cech

Cała historia sprzedaży, bez ograniczenia do okna.

| Co | Wartość |
|---|---|
| Transakcje członków | 1 856 474 |
| Transakcje bez pozycji | 0 |
| Transakcje, w których suma pozycji różni się od wartości o ponad 0,01 zł | 0 |
| Największa różnica sumy pozycji i wartości transakcji, zł | 7,3e-12 |
| Najmniejsza wartość netto transakcji, zł | 4,10 |
| Pozycje z kategorią inną niż w dzisiejszej kartotece | 0 |
| Pozycje bez kategorii | 0 |
| Zwroty bez numeru transakcji | 38 835 |
| Z nich pasujące numerem zamówienia do transakcji członka | 0 |
| Transakcje z pustym (ale nie null) kodem promocji | 0 |

Każdy członek z tabeli ma więc wartość zakupów większą od zera i udziały są dobrze określone. Kategoria z pozycji
sprzedaży (z dnia sprzedaży) zgadza się dziś z kartoteką, więc wybór źródła kategorii nie zmienia wyniku. Zwroty bez
numeru transakcji dotyczą zamówień osób spoza Club i nie wchodzą do stopy zwrotów.

### Tabela 3. Cechy i ich skróty w tabelach

| Cecha | Skrót | Rola | Na jakie pytanie odpowiada |
|---|---|---|---|
| `log_r_dni` | log R | grupowanie | Jak dawno kupił? |
| `log_f_transakcje` | log F | grupowanie | Jak często kupuje? |
| `log_m_netto_pln` | log M | grupowanie | Ile u nas zostawił po zwrotach? |
| `udzial_esklepu` | e-sklep | grupowanie | Gdzie kupuje: w salonie czy w e-sklepie? |
| `udzial_plytki_standard` | pł. std | grupowanie | Co kupuje: płytki standard |
| `udzial_plytki_premium` | pł. prem | grupowanie | Co kupuje: płytki premium |
| `udzial_ceramika_sanitarna` | ceram. | grupowanie | Co kupuje: ceramikę sanitarną |
| `udzial_armatura` | armat. | grupowanie | Co kupuje: armaturę |
| `udzial_chemia_kleje` | chemia | grupowanie | Co kupuje: chemię i kleje |
| `udzial_akcesoria` | akces. | grupowanie | Co kupuje: akcesoria |
| `stopa_zwrotow` | zwroty | grupowanie | Ile oddaje? |
| `udzial_transakcji_z_promocja` | promo | grupowanie | Czy kupuje z kodem promocji? |
| `pozyskany_online` | online | opis | Czy trafił do Club przez internet? |
| `karta_wykonawcy` | wykonawca | opis | Czy ma kartę wykonawcy? |

### Tabela 4. Liczba członków

| t0 | Członkowie w `cechy_segmentacji` | Członkowie z zakupem w oknie (bez kont technicznych) |
|---|---|---|
| 2026-08-31 | 217 641 | 217 641 |
| 2026-09-30 | 213 916 | 213 916 |

### Tabela 5. Rozkłady cech, t0 = 2026-09-30

Kolumny pomocnicze `r_dni`, `f_transakcje` i `m_netto_pln` to R, F i M przed logarytmem. Mediana i percentyle są
liczone z interpolacją liniową.

| Cecha | Min. | p25 | Mediana | Średnia | p75 | p99 | Maks. | % równych 0 | % równych 1 |
|---|---|---|---|---|---|---|---|---|---|
| `log_r_dni` | 0,000 | 4,025 | 5,088 | 4,806 | 5,930 | 6,574 | 6,593 | 1,2 | 0,0 |
| `log_f_transakcje` | 0,693 | 1,099 | 1,386 | 1,433 | 1,792 | 3,178 | 4,934 | 0,0 | 0,0 |
| `log_m_netto_pln` | 0,000 | 6,603 | 7,328 | 7,146 | 7,997 | 9,494 | 12,601 | 1,9 | 0,0 |
| `udzial_esklepu` | 0,000 | 0,000 | 0,113 | 0,318 | 0,616 | 1,000 | 1,000 | 39,0 | 19,0 |
| `udzial_plytki_standard` | 0,000 | 0,000 | 0,243 | 0,299 | 0,508 | 1,000 | 1,000 | 26,8 | 1,4 |
| `udzial_plytki_premium` | 0,000 | 0,000 | 0,000 | 0,081 | 0,046 | 0,862 | 1,000 | 66,9 | 0,3 |
| `udzial_ceramika_sanitarna` | 0,000 | 0,000 | 0,048 | 0,133 | 0,202 | 0,825 | 1,000 | 38,0 | 0,5 |
| `udzial_armatura` | 0,000 | 0,000 | 0,071 | 0,166 | 0,250 | 1,000 | 1,000 | 33,2 | 1,2 |
| `udzial_chemia_kleje` | 0,000 | 0,000 | 0,000 | 0,112 | 0,155 | 0,780 | 1,000 | 58,2 | 0,4 |
| `udzial_akcesoria` | 0,000 | 0,000 | 0,000 | 0,143 | 0,197 | 1,000 | 1,000 | 51,0 | 1,9 |
| `stopa_zwrotow` | 0,000 | 0,000 | 0,000 | 0,074 | 0,000 | 1,000 | 1,000 | 75,6 | 1,9 |
| `udzial_transakcji_z_promocja` | 0,000 | 0,000 | 0,059 | 0,302 | 0,500 | 1,000 | 1,000 | 48,1 | 11,8 |
| `r_dni` | 0,0 | 55,0 | 161,0 | 231,3 | 375,0 | 715,0 | 729,0 | 1,2 | – |
| `f_transakcje` | 1,00 | 2,00 | 3,00 | 4,43 | 5,00 | 23,00 | 138,00 | 0,0 | 22,4 |
| `m_netto_pln` | 0,00 | 736,17 | 1 520,76 | 2 383,93 | 2 969,76 | 13 278,71 | 296 974,83 | 1,9 | – |

| Cecha opisowa | Tak, 2026-08-31 | % tak, 2026-08-31 | Tak, 2026-09-30 | % tak, 2026-09-30 |
|---|---|---|---|---|
| `pozyskany_online` | 88 699 | 40,75 | 88 170 | 41,22 |
| `karta_wykonawcy` | 19 901 | 9,14 | 20 113 | 9,40 |

Udział mebli (1 minus suma sześciu udziałów), 2026-09-30: średnia 0,065, mediana 0,000.

Jak czytać udziały: 39,0% członków nie kupiło nic w e-sklepie, a 19,0% kupowało tylko tam. 75,6% nic nie oddało,
a 1,9% oddało wszystko. 48,1% nigdy nie użyło kodu promocji, a 11,8% używało go przy każdym zakupie. Płytek premium
nie kupiło 66,9% członków.

### Tabela 6. Średnie i mediany: 2026-08-31 wobec 2026-09-30

| Cecha | Średnia 2026-08-31 | Średnia 2026-09-30 | Mediana 2026-08-31 | Mediana 2026-09-30 |
|---|---|---|---|---|
| `log_r_dni` | 4,894 | 4,806 | 5,130 | 5,088 |
| `log_f_transakcje` | 1,413 | 1,433 | 1,386 | 1,386 |
| `log_m_netto_pln` | 7,110 | 7,146 | 7,297 | 7,328 |
| `udzial_esklepu` | 0,312 | 0,318 | 0,104 | 0,113 |
| `udzial_plytki_standard` | 0,298 | 0,299 | 0,239 | 0,243 |
| `udzial_plytki_premium` | 0,081 | 0,081 | 0,000 | 0,000 |
| `udzial_ceramika_sanitarna` | 0,132 | 0,133 | 0,046 | 0,048 |
| `udzial_armatura` | 0,166 | 0,166 | 0,069 | 0,071 |
| `udzial_chemia_kleje` | 0,113 | 0,112 | 0,000 | 0,000 |
| `udzial_akcesoria` | 0,144 | 0,143 | 0,000 | 0,000 |
| `stopa_zwrotow` | 0,074 | 0,074 | 0,000 | 0,000 |
| `udzial_transakcji_z_promocja` | 0,298 | 0,302 | 0,045 | 0,059 |

### Tabela 7. Macierz korelacji Pearsona, t0 = 2026-09-30

| Cecha | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log R (`log_r_dni`) | 1,00 | −0,43 | −0,15 | −0,04 | 0,10 | 0,04 | 0,08 | −0,01 | −0,19 | −0,06 | 0,02 | −0,05 |
| log F (`log_f_transakcje`) | −0,43 | 1,00 | 0,38 | 0,03 | −0,16 | −0,11 | −0,18 | −0,02 | 0,48 | 0,10 | −0,03 | 0,02 |
| log M (`log_m_netto_pln`) | −0,15 | 0,38 | 1,00 | −0,46 | 0,10 | 0,18 | 0,01 | −0,11 | 0,09 | −0,21 | −0,63 | −0,20 |
| e-sklep (`udzial_esklepu`) | −0,04 | 0,03 | −0,46 | 1,00 | −0,29 | −0,10 | −0,08 | 0,14 | −0,06 | 0,40 | 0,26 | 0,36 |
| pł. std (`udzial_plytki_standard`) | 0,10 | −0,16 | 0,10 | −0,29 | 1,00 | −0,20 | −0,14 | −0,36 | −0,10 | −0,39 | −0,10 | −0,17 |
| pł. prem (`udzial_plytki_premium`) | 0,04 | −0,11 | 0,18 | −0,10 | −0,20 | 1,00 | −0,05 | −0,15 | −0,17 | −0,19 | −0,04 | −0,13 |
| ceram. (`udzial_ceramika_sanitarna`) | 0,08 | −0,18 | 0,01 | −0,08 | −0,14 | −0,05 | 1,00 | −0,17 | −0,20 | −0,21 | −0,03 | −0,07 |
| armat. (`udzial_armatura`) | −0,01 | −0,02 | −0,11 | 0,14 | −0,36 | −0,15 | −0,17 | 1,00 | −0,18 | −0,07 | 0,04 | 0,07 |
| chemia (`udzial_chemia_kleje`) | −0,19 | 0,48 | 0,09 | −0,06 | −0,10 | −0,17 | −0,20 | −0,18 | 1,00 | −0,14 | −0,03 | −0,10 |
| akces. (`udzial_akcesoria`) | −0,06 | 0,10 | −0,21 | 0,40 | −0,39 | −0,19 | −0,21 | −0,07 | −0,14 | 1,00 | 0,16 | 0,37 |
| zwroty (`stopa_zwrotow`) | 0,02 | −0,03 | −0,63 | 0,26 | −0,10 | −0,04 | −0,03 | 0,04 | −0,03 | 0,16 | 1,00 | 0,17 |
| promo (`udzial_transakcji_z_promocja`) | −0,05 | 0,02 | −0,20 | 0,36 | −0,17 | −0,13 | −0,07 | 0,07 | −0,10 | 0,37 | 0,17 | 1,00 |

### Tabela 8. Macierz korelacji Pearsona, t0 = 2026-08-31

| Cecha | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| log R (`log_r_dni`) | 1,00 | −0,47 | −0,18 | −0,06 | 0,10 | 0,04 | 0,08 | −0,01 | −0,18 | −0,06 | 0,01 | −0,07 |
| log F (`log_f_transakcje`) | −0,47 | 1,00 | 0,39 | 0,04 | −0,15 | −0,10 | −0,17 | −0,02 | 0,45 | 0,10 | −0,02 | 0,03 |
| log M (`log_m_netto_pln`) | −0,18 | 0,39 | 1,00 | −0,44 | 0,09 | 0,18 | 0,02 | −0,10 | 0,08 | −0,21 | −0,63 | −0,18 |
| e-sklep (`udzial_esklepu`) | −0,06 | 0,04 | −0,44 | 1,00 | −0,28 | −0,10 | −0,08 | 0,13 | −0,06 | 0,39 | 0,26 | 0,35 |
| pł. std (`udzial_plytki_standard`) | 0,10 | −0,15 | 0,09 | −0,28 | 1,00 | −0,20 | −0,14 | −0,36 | −0,10 | −0,39 | −0,09 | −0,16 |
| pł. prem (`udzial_plytki_premium`) | 0,04 | −0,10 | 0,18 | −0,10 | −0,20 | 1,00 | −0,05 | −0,15 | −0,17 | −0,19 | −0,04 | −0,12 |
| ceram. (`udzial_ceramika_sanitarna`) | 0,08 | −0,17 | 0,02 | −0,08 | −0,14 | −0,05 | 1,00 | −0,17 | −0,20 | −0,21 | −0,03 | −0,07 |
| armat. (`udzial_armatura`) | −0,01 | −0,02 | −0,10 | 0,13 | −0,36 | −0,15 | −0,17 | 1,00 | −0,18 | −0,08 | 0,03 | 0,07 |
| chemia (`udzial_chemia_kleje`) | −0,18 | 0,45 | 0,08 | −0,06 | −0,10 | −0,17 | −0,20 | −0,18 | 1,00 | −0,14 | −0,03 | −0,10 |
| akces. (`udzial_akcesoria`) | −0,06 | 0,10 | −0,21 | 0,39 | −0,39 | −0,19 | −0,21 | −0,08 | −0,14 | 1,00 | 0,16 | 0,36 |
| zwroty (`stopa_zwrotow`) | 0,01 | −0,02 | −0,63 | 0,26 | −0,09 | −0,04 | −0,03 | 0,03 | −0,03 | 0,16 | 1,00 | 0,17 |
| promo (`udzial_transakcji_z_promocja`) | −0,07 | 0,03 | −0,18 | 0,35 | −0,16 | −0,12 | −0,07 | 0,07 | −0,10 | 0,36 | 0,17 | 1,00 |

### Tabela 9. Pary cech z największym |r|

| Para | Pearson 2026-09-30 | Spearman 2026-09-30 | Pearson 2026-08-31 |
|---|---|---|---|
| log M – zwroty | −0,627 | −0,243 | −0,626 |
| log F – chemia | 0,476 | 0,409 | 0,455 |
| log M – e-sklep | −0,460 | −0,455 | −0,440 |
| log R – log F | −0,425 | −0,449 | −0,470 |
| e-sklep – akces. | 0,397 | 0,386 | 0,386 |
| pł. std – akces. | −0,392 | −0,406 | −0,389 |
| log F – log M | 0,379 | 0,361 | 0,385 |
| akces. – promo | 0,373 | 0,336 | 0,356 |
| pł. std – armat. | −0,365 | −0,310 | −0,363 |
| e-sklep – promo | 0,364 | 0,311 | 0,355 |
| e-sklep – pł. std | −0,290 | −0,388 | −0,281 |
| e-sklep – zwroty | 0,259 | 0,337 | 0,257 |

Co widać w macierzy:

- **log M i stopa zwrotów (−0,63)** to w dużej części arytmetyka, bo M liczymy już po odjęciu zwrotów. Kto oddał
  wszystko, ma M = 0 i stopę 1. Spearman daje tu tylko −0,24 (tabela 12).
- **log F i chemia z klejami (0,48)**: kto kupuje częściej, ma w koszyku więcej chemii i klejów. Tak kupują wykonawcy
  (tabela 17).
- **log M i e-sklep (−0,46)**: kto kupuje głównie w e-sklepie, zostawia mniej.
- **e-sklep, akcesoria i promocje (0,36-0,40 między każdą parą)**: zakupy w e-sklepie, akcesoria i kody promocji
  chodzą razem.
- Udziały kategorii są ze sobą lekko ujemnie związane (−0,05 do −0,39), bo razem z meblami sumują się do 1.

### Tabela 10. Linia bazowa: korelacja cech losowo przemieszanych

Gdy każdą cechę osobno losowo przemieszamy między członkami, związki znikają. Najwyższe |r|, jakie zostaje, pokazuje,
ile wynosi czysty przypadek przy tej liczbie członków.

| t0 | Najwyższe \|r\| poza przekątną, 20 permutacji | Najwyższe \|r\| poza przekątną w danych |
|---|---|---|
| 2026-08-31 | 0,0068 | 0,626 |
| 2026-09-30 | 0,0076 | 0,627 |

### Tabela 11. Sprawdzian 5: ile z nowych cech da się przewidzieć z R, F i M

R² to część zmienności cechy, którą wyjaśnia prosta zależność liniowa od log R, log F i log M (0 = nic, 1 = wszystko).

| Cecha | R², 2026-08-31 | R², 2026-09-30 |
|---|---|---|
| `udzial_esklepu` | 0,248 | 0,259 |
| `udzial_plytki_standard` | 0,052 | 0,054 |
| `udzial_plytki_premium` | 0,067 | 0,067 |
| `udzial_ceramika_sanitarna` | 0,039 | 0,040 |
| `udzial_armatura` | 0,011 | 0,012 |
| `udzial_chemia_kleje` | 0,219 | 0,236 |
| `udzial_akcesoria` | 0,080 | 0,083 |
| `stopa_zwrotow` | 0,449 | 0,445 |
| `udzial_transakcji_z_promocja` | 0,049 | 0,053 |

R, F i M najwięcej wyjaśniają w stopie zwrotów, bo M liczymy po zwrotach. Udział e-sklepu i udział chemii z klejami
wyjaśniają w 22-26%, a udział kodów promocji i pozostałych kategorii w 1-8%.

### Tabela 12. Sprawdzian 6: Pearson a Spearman

| Para | Pearson 2026-09-30 | Spearman 2026-09-30 | Różnica |
|---|---|---|---|
| log M – zwroty | −0,627 | −0,243 | 0,383 |
| log F – zwroty | −0,026 | 0,281 | 0,307 |
| log F – akces. | 0,098 | 0,384 | 0,287 |
| log F – e-sklep | 0,025 | 0,288 | 0,263 |
| log F – promo | 0,020 | 0,221 | 0,201 |
| log F – armat. | −0,019 | 0,180 | 0,199 |
| pł. std – pł. prem | −0,200 | −0,010 | 0,190 |
| log M – ceram. | 0,015 | 0,195 | 0,180 |

| t0 | Największa różnica \|Pearson − Spearman\| | Para | Najwyższe \|r\| Spearmana poza przekątną | Para |
|---|---|---|---|---|
| 2026-08-31 | 0,395 | log M – zwroty | 0,490 | log R – log F |
| 2026-09-30 | 0,383 | log M – zwroty | 0,455 | log M – e-sklep |

Pary z różnicą ponad 0,2 to log M i stopa zwrotów oraz log F z udziałami e-sklepu, akcesoriów, promocji, armatury
(tylko 2026-08-31) i ze stopą zwrotów (pełna lista w `cechy_sprawdziany.json`, klucz `spearman_ponad_prog`). Dla par
z log F Pearson wynosi od −0,03 do 0,10, a Spearman od 0,19 do 0,38. Nasze wyjaśnienie, niesprawdzone: kto
kupuje częściej, ten częściej ma choć jeden zakup w e-sklepie, choć jeden zwrot czy choć jeden kod, ale niekoniecznie
większy udział. Najwyższe |r| Spearmana to 0,490 (2026-08-31), więc w kolejnościach też żadna para się nie dubluje.

### Tabela 13. Sprawdzian 9: bez członków z jednym zakupem i bez tych, którzy oddali wszystko

| t0 | Członkowie z F ≥ 2 i stopą zwrotów < 1 | % członków | Największa różnica | Para | Pearson | Spearman | Pary z różnicą > 0,2 | Pary z różnicą > 0,1 |
|---|---|---|---|---|---|---|---|---|
| 2026-08-31 | 162 830 | 74,82 | 0,262 | log F – akces. | 0,014 | 0,276 | 4 | 15 |
| 2026-09-30 | 165 534 | 77,38 | 0,264 | log F – akces. | 0,019 | 0,283 | 4 | 15 |

Bez tych dwóch grup z listy różnic ponad 0,2 znika para log M i stopa zwrotów. Zostają log F z udziałem e-sklepu,
akcesoriów i ze stopą zwrotów oraz płytki standard z płytkami premium. Członkowie z jednym zakupem i ci, którzy oddali
wszystko, tłumaczą więc tylko część różnicy.

### Tabela 14. Sprawdzian 7: stabilność macierzy korelacji w czasie

Migawkę 2025-09-30 liczy w pamięci ten sam kod (`policz_cechy`). Nie zapisujemy jej w bazie.

| Porównanie | Największa różnica \|Δr\| | Para | r wcześniej | r 2026-09-30 | Próg obalenia |
|---|---|---|---|---|---|
| 2026-08-31 wobec 2026-09-30 | 0,045 | log R – log F | −0,470 | −0,425 | 0,05 |
| 2025-09-30 wobec 2026-09-30 | 0,099 | log R – log F | −0,524 | −0,425 | 0,10 |

Członkowie w migawce 2025-09-30 (liczonej tylko w pamięci): 213 887.

### Tabela 15. R w dniach a log R

Najbardziej zmienia się w czasie para R i F. Sprawdzamy, czy to skutek logarytmu.

| t0 | r(R, log F) | r(log R, log F) | r(R, log M) | r(log R, log M) | % członków z R < 30 dni |
|---|---|---|---|---|---|
| 2025-09-30 | −0,527 | −0,524 | −0,235 | −0,216 | 15,25 |
| 2026-08-31 | −0,470 | −0,470 | −0,213 | −0,181 | 13,99 |
| 2026-09-30 | −0,438 | −0,425 | −0,182 | −0,152 | 16,15 |

Korelacja R w dniach z log F zmienia się tak samo jak korelacja log R z log F (od −0,527 do −0,438 i od −0,524
do −0,425), więc ruchu nie wywołuje logarytm. Skąd się bierze, nie sprawdzaliśmy. Odsetek członków, którzy kupili
w ostatnich 30 dniach, też się zmienia (od 13,99% do 16,15%), ale związku tego odsetka z ruchem korelacji nie badaliśmy.

### Tabela 16. Sprawdzian 8: cechy opisowe a cechy zachowania

| Cecha opisowa | log R | log F | log M | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pozyskany_online`, 2026-08-31 | −0,03 | 0,00 | −0,18 | 0,36 | −0,24 | −0,07 | −0,05 | 0,13 | −0,12 | 0,32 | 0,15 | 0,36 |
| `pozyskany_online`, 2026-09-30 | −0,02 | −0,01 | −0,20 | 0,37 | −0,25 | −0,08 | −0,05 | 0,14 | −0,12 | 0,34 | 0,15 | 0,37 |
| `karta_wykonawcy`, 2026-08-31 | −0,23 | 0,55 | 0,18 | −0,16 | 0,06 | −0,10 | −0,13 | −0,11 | 0,50 | −0,12 | −0,09 | −0,21 |
| `karta_wykonawcy`, 2026-09-30 | −0,22 | 0,55 | 0,18 | −0,16 | 0,06 | −0,10 | −0,13 | −0,12 | 0,51 | −0,12 | −0,09 | −0,22 |

### Tabela 17. Średnie cech według cech opisowych, t0 = 2026-09-30

R, F i M to mediany, a udziały i stopa to średnie.

| Grupa | Członkowie | R mediana | F mediana | M mediana, zł | e-sklep | pł. std | pł. prem | ceram. | armat. | chemia | akces. | zwroty | promo | % z ponad połową wartości w e-sklepie |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `pozyskany_online` = tak | 88 170 | 147 | 3 | 1 056,82 | 0,490 | 0,214 | 0,064 | 0,121 | 0,202 | 0,084 | 0,241 | 0,108 | 0,462 | 47,9 |
| `pozyskany_online` = nie | 125 746 | 175 | 2 | 1 997,22 | 0,196 | 0,359 | 0,093 | 0,141 | 0,140 | 0,132 | 0,075 | 0,050 | 0,190 | 14,9 |
| `karta_wykonawcy` = tak | 20 113 | 44 | 15 | 3 298,09 | 0,123 | 0,350 | 0,025 | 0,057 | 0,085 | 0,423 | 0,053 | 0,021 | 0,056 | 2,5 |
| `karta_wykonawcy` = nie | 193 803 | 175 | 2 | 1 400,83 | 0,338 | 0,294 | 0,087 | 0,140 | 0,174 | 0,080 | 0,153 | 0,079 | 0,328 | 31,2 |

Pozyskani online wydają w e-sklepie średnio 0,490 wartości zakupów wobec 0,196 u pozostałych, częściej kupują
akcesoria (0,241 wobec 0,075), częściej oddają (0,108 wobec 0,050) i częściej używają kodów (0,462 wobec 0,190). Tylko
47,9% z nich wydaje jednak w e-sklepie więcej niż w salonie; reszta, czyli ponad połowa, wydaje w salonie co najmniej
tyle samo. Wykonawcy kupują częściej (mediana F 15 wobec 2) i więcej chemii i klejów (0,423 wobec 0,080), rzadko oddają
(0,021 wobec 0,079) i rzadko używają kodów (0,056 wobec 0,328).

### Tabela 18. Ograniczenia cech

| Co | 2026-08-31 | 2026-09-30 |
|---|---|---|
| Członkowie z jednym zakupem w oknie (udziały e-sklepu i promocji mogą być tylko 0 albo 1) | 54 320 (24,96%) | 47 898 (22,39%) |
| Członkowie z udziałem e-sklepu równym 0 albo 1, % | 59,10 | 58,00 |
| Członkowie z udziałem transakcji z promocją równym 0 albo 1, % | 61,45 | 59,93 |
| Członkowie z ostatnim zakupem mniej niż 20 dni przed t0 (stopa zwrotów może jeszcze wzrosnąć) | 21 789 (10,01%) | 24 925 (11,65%) |
| Transakcje w oknie (bez kont technicznych) | 945 168 | 946 642 |
| W tym z kodem promocji | 246 551 | 248 544 |
| W tym z kodem z maila Mailo (MAIL-…) | 31 032 | 33 150 |
| Z rabatem, ale bez kodu promocji (nie liczą się do cechy) | 356 547 | 357 283 |
| Różne kody promocji | 179 | 191 |

- Przy jednym zakupie udział e-sklepu i udział transakcji z promocją mogą wynosić tylko 0 albo 1. Takich członków jest
  22,39%, a 58,00% wszystkich członków ma udział e-sklepu równy dokładnie 0 albo 1. Grupowanie może więc dzielić
  członków według tego, gdzie zrobili jedyny zakup.
- Stopa zwrotów członka, który kupił w ostatnich 20 dniach przed t0, może jeszcze wzrosnąć, bo zwroty zgłasza się do
  20 dni po zakupie (docs/c1_rfm.md, tabela 7). Dotyczy to 11,65% członków na 2026-09-30. O ile ich stopa jest
  zaniżona, nie policzono, bo wymagałoby to założenia, ile zakupów jeszcze wróci.
- 357 283 transakcji w oknie 2026-09-30 ma rabat, ale nie ma kodu promocji. Cecha promocji ich nie liczy, bo
  polecenie mówi o kodzie promocji. Skąd te rabaty się biorą, nie sprawdzaliśmy.

### Tabela 19. Sprawdziany 1-3: szczegóły

| t0 | Sprawdzian | Co | Wartość |
|---|---|---|---|
| 2026-08-31 | 1 | członkowie: tabela / pandas / wspólni | 217 641 / 217 641 / 217 641 |
| 2026-08-31 | 1 | różnice ponad tolerancję, wszystkie kolumny razem | 0 |
| 2026-08-31 | 1 | największa różnica udziału albo stopy | 5,6e-16 |
| 2026-08-31 | 1 | największa różnica logarytmu | 1,8e-15 |
| 2026-08-31 | 1 | największa różnica kwoty, zł | 0,00 |
| 2026-08-31 | 1 | suma sprzedaży netto: tabela / pandas, zł | 535 170 343,39 / 535 170 343,39 |
| 2026-08-31 | 2 | członkowie: `rfm.sql` bez kont technicznych / tabela / wspólni | 217 641 / 217 641 / 217 641 |
| 2026-08-31 | 2 | konta techniczne z zakupem w oknie (są w `rfm`, nie ma ich w tabeli) | 85 |
| 2026-08-31 | 2 | członkowie z innym R / F / M | 0 / 0 / 0 |
| 2026-08-31 | 2 | największa różnica log od ln(1 + x) | 1,8e-15 |
| 2026-08-31 | 3 | udziały i stopa poza [0, 1] | 0 |
| 2026-08-31 | 3 | największa suma sześciu udziałów kategorii | 1,000000 |
| 2026-08-31 | 3 | konta techniczne w tabeli / braki danych | 0 / 0 |
| 2026-09-30 | 1 | członkowie: tabela / pandas / wspólni | 213 916 / 213 916 / 213 916 |
| 2026-09-30 | 1 | różnice ponad tolerancję, wszystkie kolumny razem | 0 |
| 2026-09-30 | 1 | największa różnica udziału albo stopy | 5,6e-16 |
| 2026-09-30 | 1 | największa różnica logarytmu | 1,8e-15 |
| 2026-09-30 | 1 | największa różnica kwoty, zł | 0,00 |
| 2026-09-30 | 1 | suma sprzedaży netto: tabela / pandas, zł | 536 175 933,89 / 536 175 933,89 |
| 2026-09-30 | 2 | członkowie: `rfm.sql` bez kont technicznych / tabela / wspólni | 213 916 / 213 916 / 213 916 |
| 2026-09-30 | 2 | konta techniczne z zakupem w oknie (są w `rfm`, nie ma ich w tabeli) | 84 |
| 2026-09-30 | 2 | członkowie z innym R / F / M | 0 / 0 / 0 |
| 2026-09-30 | 2 | największa różnica log od ln(1 + x) | 1,8e-15 |
| 2026-09-30 | 3 | udziały i stopa poza [0, 1] | 0 |
| 2026-09-30 | 3 | największa suma sześciu udziałów kategorii | 1,000000 |
| 2026-09-30 | 3 | konta techniczne w tabeli / braki danych | 0 / 0 |

**Pierwszy przebieg sprawdzianu 3 (obalił).** Pierwsza wersja zapytania dzieliła udziały kategorii przez wartość
transakcji. Suma pozycji różni się od niej o najwyżej 7,3e-12 zł (tabela 2), więc u członków, którzy kupowali tylko
jedną kategorię, udział wychodził czasem minimalnie większy od 1:

| t0 | pł. std | pł. prem | ceram. | armat. | chemia | akces. | Razem |
|---|---|---|---|---|---|---|---|
| 2026-08-31 | 296 | 50 | 22 | 84 | 32 | 118 | 602 |
| 2026-09-30 | 277 | 48 | 23 | 78 | 11 | 122 | 559 |

Liczby pochodzą z pierwszego przebiegu (`api/api/ai/segmentacja/evals/cechy_sprawdziany_przebieg1.json`). Zapytanie 19
odtwarza ten sam błąd, ale liczba naruszeń zmienia się między uruchomieniami (przy jednym z nich 617 i 568), bo DuckDB
sumuje w kilku wątkach w zmiennej kolejności. Nadmiar wynosił najwyżej 4,4e-16. Teraz zapytanie dzieli przez sumę
pozycji liczoną w tym samym przebiegu co licznik, więc udział jednej kategorii nie może przekroczyć 1 niezależnie od
kolejności sumowania. Porównanie obu plików JSON (kod niżej, „Porównanie przebiegów”) pokazuje, że poza
sprawdzianem 3 zmieniły się tylko kolumna „% równych 1” w tabeli 5, bo udziały wynoszące wcześniej 1,0000000000000002
są teraz równe dokładnie 1, i korelacje Spearmana na piątym-szóstym miejscu po przecinku.

## SQL i kod

**Tabela `cechy_segmentacji`.** Zapytanie: `api/api/ai/segmentacja/cechy_segmentacji.sql` (parametr `$t0`). Zapis:
`api/api/ai/segmentacja/cechy.py`, opisy kolumn: `api/api/ai/segmentacja/cechy.yaml`. Kod sprawdza, czy okno mieści się
w danych sprzedaży i czy w bazie jest `konta_techniczne`. Zapis dla danego t0 podmienia tylko wiersze tego dnia.
Uruchomienie z katalogu głównego repozytorium:

```bash
PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy          # tylko gdy bazy nie ma
PYTHONPATH=api poetry run python -m api.data_platform.konta_techniczne
PYTHONPATH=api poetry run python -m api.ai.segmentacja.cechy --t0 2026-08-31 --t0 2026-09-30
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.cechy_sprawdziany   # tabele 4-19, ok. 10 s
```

Testy definicji (okno, zwroty po t0, konto techniczne, meble, kody promocji, udział nie większy niż 1) leżą
w `api/tests/test_cechy_segmentacji.py` (`poetry run pytest api/tests`).

**Skąd pochodzi każda liczba.** Tabela 1 zbiera wyniki tabel 7-19 i nie ma własnego kodu. Tabelę 2 daje zapytanie 2
niżej, a tabela 3 nie ma liczb (opisy cech są w `cechy.yaml`). Tabele 4-19 generuje
`api/api/ai/segmentacja/evals/cechy_sprawdziany.py` do pliku `api/api/ai/segmentacja/evals/cechy_tabele.md`, a wszystkie
liczby zapisuje w `cechy_sprawdziany.json` obok. Wyjątkiem jest tabela pierwszego przebiegu sprawdzianu 3 w tabeli 19:
jej liczby leżą w `cechy_sprawdziany_przebieg1.json`, a błąd odtwarza zapytanie 19. Funkcje w pliku
`cechy_sprawdziany.py`:

| Tabela | Funkcja |
|---|---|
| 4 | `sprawdzian_3` (liczba wierszy i członków z zakupem policzonych osobnym zapytaniem) |
| 5, 6 | `rozklady` |
| 7, 8, 9, 12 | `korelacje` (`DataFrame.corr` Pearsona i Spearmana), `pary` |
| 10 | `linia_bazowa_permutacji` |
| 11 | `r2_na_rfm` |
| 13 | `sprawdzian_9` |
| 14 | `roznica_macierzy`; migawka 2025-09-30 z `policz_cechy` w `cechy.py` |
| 15 | `r_surowe_a_log` |
| 16 | `korelacje` (klucz `opisowe`) |
| 17 | `srednie_wg_opisowych` |
| 18 | `ograniczenia` |
| 19 | `sprawdzian_1` (`przelicz_pandas`), `sprawdzian_2`, `sprawdzian_3`; pierwszy przebieg: zapytanie 19 niżej |

**Uruchomienie zapytania** zapisanego w pliku (z katalogu głównego):

```bash
PYTHONPATH=api poetry run python -c "import sys; from api.adapters.db.polaczenie import polacz; \
polacz().sql(sys.stdin.read()).show(max_rows=100, max_width=200)" < zapytanie.sql
```

### Zapytanie 2 (tabela 2)

```sql
-- Kontrole danych przed liczeniem cech (tabela 2 raportu docs/c1_cechy.md)
WITH pozycje AS (
    SELECT id_transakcji, sum(wartosc_netto) AS suma, count(*) AS liczba FROM sprzedaz_pozycje GROUP BY 1
)
SELECT 'transakcje' AS co, count(*)::DOUBLE AS wartosc FROM sprzedaz_transakcje
UNION ALL
SELECT 'transakcje bez pozycji', count(*) FROM sprzedaz_transakcje t ANTI JOIN pozycje p USING (id_transakcji)
UNION ALL
SELECT 'transakcje, w których suma pozycji różni się od wartości o ponad 0,01 zł', count(*)
FROM sprzedaz_transakcje t JOIN pozycje p USING (id_transakcji) WHERE abs(t.wartosc_netto - p.suma) > 0.01
UNION ALL
SELECT 'największa różnica sumy pozycji i wartości transakcji, zł', max(abs(t.wartosc_netto - p.suma))
FROM sprzedaz_transakcje t JOIN pozycje p USING (id_transakcji)
UNION ALL
SELECT 'najmniejsza wartość netto transakcji, zł', min(wartosc_netto) FROM sprzedaz_transakcje
UNION ALL
SELECT 'pozycje z kategorią inną niż w dzisiejszej kartotece', count(*)
FROM sprzedaz_pozycje p JOIN erp_kartoteka k USING (sku) WHERE p.kategoria <> k.kategoria
UNION ALL
SELECT 'pozycje bez kategorii', count(*) FROM sprzedaz_pozycje WHERE kategoria IS NULL
UNION ALL
SELECT 'zwroty bez numeru transakcji', count(*) FROM zwroty WHERE id_transakcji IS NULL
UNION ALL
SELECT 'z nich pasujące numerem zamówienia do transakcji członka', count(*)
FROM zwroty z JOIN sprzedaz_transakcje t ON z.id_zamowienia = t.id_zamowienia WHERE z.id_transakcji IS NULL
UNION ALL
SELECT 'transakcje z kodem promocji pustym, ale nie null', count(*) FROM sprzedaz_transakcje WHERE kod_promocji = ''
```

### Zapytanie 19 (tabela 19: pierwszy przebieg sprawdzianu 3, mianownik = wartość transakcji)

```sql
-- Sprawdzian 3, pierwszy przebieg: udziały kategorii z mianownikiem = wartość transakcji (pierwsza wersja zapytania)
WITH t0s AS (SELECT * FROM (VALUES (DATE '2026-08-31'), (DATE '2026-09-30')) v(t0)),
transakcje AS (
    SELECT s.t0, t.id_transakcji, t.id_czlonka, t.wartosc_netto
    FROM sprzedaz_transakcje t
    JOIN t0s s ON t.data_czas >= s.t0 + INTERVAL 1 DAY - INTERVAL 24 MONTH AND t.data_czas < s.t0 + INTERVAL 1 DAY
    WHERE t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
sprzedaz AS (SELECT t0, id_czlonka, sum(wartosc_netto) AS sprzedaz FROM transakcje GROUP BY ALL),
kategorie AS (
    SELECT t.t0, t.id_czlonka, p.kategoria, sum(p.wartosc_netto) AS wartosc
    FROM transakcje t JOIN sprzedaz_pozycje p USING (id_transakcji)
    WHERE p.kategoria <> 'meble'
    GROUP BY ALL
)
SELECT k.t0, k.kategoria,
       count(*) FILTER (WHERE k.wartosc / s.sprzedaz > 1) AS udzialy_ponad_1,
       max(k.wartosc / s.sprzedaz) - 1 AS najwiekszy_nadmiar
FROM kategorie k JOIN sprzedaz s USING (t0, id_czlonka)
GROUP BY ALL
ORDER BY k.t0, k.kategoria
```

### Porównanie przebiegów (tabela 19)

Wypisuje każdą liczbę, która w pierwszym przebiegu różni się od obecnej o więcej niż 1e-9.

```bash
PYTHONPATH=api poetry run python - <<'KONIEC'
import json
katalog = "api/api/ai/segmentacja/evals/"
a = json.load(open(katalog + "cechy_sprawdziany_przebieg1.json"))
b = json.load(open(katalog + "cechy_sprawdziany.json"))

def porownaj(x, y, sciezka=""):
    if isinstance(x, dict):
        for k in x:
            porownaj(x[k], y.get(k), f"{sciezka}/{k}")
    elif isinstance(x, list):
        for i, (p, q) in enumerate(zip(x, y)):
            porownaj(p, q, f"{sciezka}[{i}]")
    elif isinstance(x, float) and isinstance(y, float):
        if abs(x - y) > 1e-9:
            print(sciezka, x, y)
    elif x != y:
        print(sciezka, x, y)

porownaj(a, b)
KONIEC
```
