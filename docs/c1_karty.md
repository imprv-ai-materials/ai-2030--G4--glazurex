# C1: Karty segmentów Segmentacji v4 pisane przez LLM (polecenie `karty_v1`)

Data raportu: 2026-12-08 · Wersja: Segmentacja v4 (`versions/v2_hdbscan`), karty `karty_v1` (model
`gpt-5.5-2026-04-23`, wysiłek rozumowania `medium`) · Stan danych: eksport z 2026-09-30, migawka t0 = 2026-09-30

## Wnioski

Model `gpt-5.5-2026-04-23` z poleceniem `karty_v1` nazwał i opisał wszystkie 10 segmentów v4 w formacie z polecenia,
bez słów o wieku, płci, stylu życia czy dochodzie (sprawdziany 1 i 2 nie obaliły), a z 176 liczb w tekstach kart
tylko 5 nie ma źródła w danych i wszystkie to proponowane terminy wysyłki zaokrąglone z mediany dni od zakupu, np.
„po 100-120 dniach” przy medianie 118 (sprawdzian 6 formalnie obalił). Z 60 twierdzeń 59 spełnia ponad połowa członków
ich segmentu (sprawdzian 3), ale 18 nie wyróżnia segmentu (sprawdzian 4), np. „nie ma karty wykonawcy” w 6 kartach
i „nie zwraca” w 4, bo to prawda także dla większości pozostałych członków, więc oba sprawdziany przeszły 42
twierdzenia (70,00%). Po twierdzeniach rozpoznajemy 7 z 10 kart, a karty S7, S8 i S5 pasują tak samo albo lepiej do
S9, S3 i S6 (sprawdzian 5), więc po samych kartach marketing tych segmentów nie odróżni. Dla Glazurexu znaczy to, że
7 kart (S9, S1, S6, S2, S4, S3, S0) nadaje się na szkic do przeglądu z marketingiem, a S7, S8 i S5 trzeba poprawić
w kolejnej wersji polecenia. Pomysły „co wysyłać” i „czego nie wysyłać” pozostają niesprawdzone, dopóki nie zestawimy
ich z wynikami kampanii Mailo.

## Tabele

**Jak liczymy.** Dla każdego z 10 segmentów v4 (szum nie jest segmentem, więc karty nie dostaje) kod wysyła do modelu
jedno zapytanie. Zawiera ono profil segmentu w liczbach i rozkłady kategorii, kanału zakupu i kanału pozyskania, za
każdym razem obok wartości dla wszystkich członków z segmentem. Liczby pochodzą z `evals/wyniki_profile.json`, czyli
z tego samego pliku co tabele docs/c1_profile.md. Do tego dochodzi 10 medoidów segmentu z cechami i historią zakupów
z okna 2024-10-01 - 2026-09-30. Medoidy liczy ta sama funkcja co w docs/c1_profile.md. Pierwszych 5 to medoidy
z tamtego raportu, co kod sprawdza przed wysłaniem. Medoidy idą do modelu jako „klient 1-10”, bez numerów członków.
Zapytania idą przez endpoint UE i nie są zapisywane po stronie dostawcy (`store=False`). Model zwraca kartę w ścisłym
schemacie JSON (`docs/c1_karty_v1.json`, tam także pełne polecenie, model i sumy SHA-256 wejścia).

- **Twierdzenie** to zdanie z karty z kolumną, z której wynika, i warunkiem na jednym członku, np.
  `udzial_esklepu >= 0.5`. Warunek używa tylko kolumn z listy w poleceniu: cech z tabeli `cechy_segmentacji`, kanału
  pozyskania z kartoteki Club oraz trzech cech pochodnych (`udzial_meble`, `aov_netto_pln`, `udzial_marzy`).
- **Pokrycie** to odsetek członków grupy, którzy spełniają warunek. Liczymy je na 213 916 członkach z
  docs/c1_profile.md: w segmencie karty i wśród pozostałych członków (inne segmenty i szum).
- **Iloraz** to pokrycie w segmencie podzielone przez pokrycie wśród pozostałych. Iloraz 1 oznacza, że twierdzenie
  opisuje segment nie lepiej niż losową grupę członków.
- **Rozpoznawalność** to średnie pokrycie wszystkich twierdzeń karty w każdym z 10 segmentów (tabela 5). Karta jest
  rozpoznawalna, gdy jej segment ma najwyższą średnią.
- Sprawdziany 1-5 z progami zapisałem w `evals/karty_sprawdziany.py` przed wygenerowaniem kart. Sprawdzian 6 (liczby
  ze źródła) dopisałem po pierwszym uruchomieniu sprawdzianów 1-5, a przed jego policzeniem.
- Twierdzenia oceniamy na tych samych danych, z których model widział profil i medoidy. Nie ma tu podziału czasowego,
  więc sprawdziany 3-5 mówią, czy model dobrze przeczytał dane, a nie, czy segmenty zachowają te cechy w przyszłości.
  Trwałość segmentów v4 sprawdza docs/c1_stabilnosc.md.
- Teksty kart (tabela 3) to odpowiedź modelu bez poprawek, także z zapisem liczb, który model wybrał: w części kart
  kropka, w części przecinek dziesiętny. Każdą liczbę z tych tekstów sprawdza sprawdzian 6.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Karty spełniają format polecenia | `kontrola_formatu` (3 zdania opisu, 3-6 twierdzeń, składnia i kolumny warunków), różne nazwy | którakolwiek karta z problemem | 0 z 10 kart z problemem | nie obalił |
| 2 | Karty nie mówią o wieku, płci, stylu życia ani dochodzie | słownik rdzeni słów `ZAKAZANE_TEMATY` na wszystkich tekstach kart | co najmniej 1 trafienie | 0 trafień | nie obalił |
| 3 | Twierdzenie jest prawdziwe dla typowego członka segmentu | pokrycie warunku w segmencie | pokrycie < 50% | obalone 1 z 60 | obalił dla 1, nie obalił dla 59 |
| 4 | Twierdzenie wyróżnia segment | pokrycie w segmencie / pokrycie wśród pozostałych członków | iloraz < 1,5 | obalone 18 z 60 | obalił dla 18, nie obalił dla 42 |
| 5 | Po twierdzeniach karty da się rozpoznać jej segment | średnie pokrycie twierdzeń karty w każdym z 10 segmentów | inny segment ma średnie pokrycie ≥ segmentu karty | obalone 3 z 10 kart | obalił dla 3, nie obalił dla 7 |
| 6 | Liczby w tekstach kart pochodzą z danych wejściowych (dopisany po pierwszym uruchomieniu) | `liczby_bez_zrodla`: liczba ma odpowiednik w danych wejściowych segmentu po zaokrągleniu | co najmniej 1 liczba bez źródła | 5 z 176 liczb bez źródła, w 4 kartach | obalił |

Twierdzenia, które przeszły sprawdziany 3 i 4: 42 z 60 (70,00%). Karty rozpoznane w sprawdzianie 5: 7 z 10. Dane wejściowe policzone od nowa mają te same sumy SHA-256 co zapisane w pliku kart: 10 z 10 segmentów.

### Tabela 2. Karty w skrócie

| Segment | Członkowie | Nazwa z karty | Twierdzenia po spr. 3 i 4 | Rozpoznawalność (spr. 5) |
|---|---|---|---|---|
| S9 | 50 586 | Promocyjni e-kupujący | 5 z 6 | nie obalił (77,27% wobec S0 57,72%) |
| S7 | 28 053 | Armatura wielokanałowo | 1 z 6 | obalił (70,59% wobec S9 70,61%) |
| S1 | 27 750 | Częste zakupy wykonawcze | 6 z 6 | nie obalił (70,32% wobec S6 36,16%) |
| S6 | 25 398 | Jednorazowy salonowy koszyk | 5 z 6 | nie obalił (81,15% wobec S5 65,09%) |
| S8 | 20 818 | Salonowe koszyki płytek | 3 z 6 | obalił (73,73% wobec S3 82,74%) |
| S5 | 18 440 | Duże koszyki salonowe | 5 z 6 | obalił (72,77% wobec S6 80,80%) |
| S2 | 16 181 | Salonowe koszyki premium | 5 z 6 | nie obalił (77,16% wobec S5 63,04%) |
| S4 | 10 940 | Rzadcy kupujący online | 4 z 6 | nie obalił (91,82% wobec S6 67,07%) |
| S3 | 5 934 | Promocyjne koszyki salonowe | 4 z 6 | nie obalił (88,22% wobec S6 74,95%) |
| S0 | 4 054 | Zwroty po zakupie | 4 z 6 | nie obalił (80,94% wobec S6 54,21%) |

### Tabela 3. Karty segmentów i sprawdziany twierdzeń

#### S9: Promocyjni e-kupujący (50 586 członków)

**Opis.** Ta grupa kupuje głównie w e-sklepie, najczęściej akcesoria i armaturę, a płytki premium mają mały udział w koszyku. Wyróżnia się bardzo wysokim udziałem zakupów z kodem promocji, częstym pozyskaniem online i wyższą stopą zwrotów niż pozostali członkowie Club. Dla Glazurexu to duża grupa do kampanii online, ale z ofertami kontrolującymi zwroty i marżę.

**Jak kupuje.** Kupuje średnio 4,33 razy w oknie, z medianą 4 zakupów, czyli raczej kilka mniejszych koszyków niż jeden duży zakup. Średnia wartość zakupu netto wynosi 249,29 zł, a sprzedaż netto na członka 1079,85 zł, czyli mniej niż wśród wszystkich członków z segmentem. 71,56% wartości zakupów przypada na e-sklep, a 74,7% zakupów ma kod promocji. Stopa zwrotów wynosi 15,75%, wyraźnie więcej niż 4,12% dla wszystkich członków z segmentem.

**Co wysyłać.**

- Mailo z kodem sezonowym na akcesoria i armaturę do e-sklepu, bo akcesoria mają 38,16% wartości zakupów, armatura 19,64%, a 74,7% zakupów odbywa się z kodem promocji.
- Kampanię reaktywacyjną około 100-120 dni po ostatnim zakupie z krótką ofertą online, bo mediana dni od ostatniego zakupu wynosi 118 i 71,56% wartości zakupów jest w e-sklepie.
- E-mail po zakupie z dopasowanymi dodatkami z kategorii akcesoria, armatura lub chemia i kleje, bo medoidy często kupują te kategorie w osobnych, niewielkich transakcjach.
- Komunikację z jasnymi zasadami zwrotu i informacją pomagającą dobrać produkt przed zakupem, bo stopa zwrotów w segmencie wynosi 15,75%, znacznie powyżej poziomu całej bazy z segmentacją.

**Czego nie wysyłać.**

- Kampanii nastawionych głównie na płytki premium, bo ich udział w wartości zakupów segmentu to tylko 3,22% wobec 14,84% u wszystkich członków z segmentem.
- Komunikacji salonowej jako głównego kanału, bo tylko 28,44% wartości zakupów przypada na salony, a 81,61% członków segmentu pozyskano online.
- Ofert kierowanych do wykonawców, bo kartę wykonawcy ma tylko 0,23% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje głównie przez e-sklep. | `udzial_esklepu >= 0.5` | 80,89 | 12,28 | 6,59 | nie obalił | nie obalił |
| 2 | Typowy członek segmentu często używa kodów promocji przy zakupach. | `udzial_transakcji_z_promocja >= 0.5` | 89,13 | 19,26 | 4,63 | nie obalił | nie obalił |
| 3 | Typowy członek segmentu ma istotny udział akcesoriów w wartości zakupów. | `udzial_akcesoria >= 0.25` | 60,37 | 9,55 | 6,32 | nie obalił | nie obalił |
| 4 | Typowy członek segmentu ma wyższą niż bazowa skłonność do zwrotów. | `stopa_zwrotow > 0.05` | 51,83 | 12,39 | 4,18 | nie obalił | nie obalił |
| 5 | Typowy członek segmentu został pozyskany online. | `pozyskany_online == true` | 81,61 | 28,71 | 2,84 | nie obalił | nie obalił |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,77 | 87,76 | 1,14 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S9 77,27%, najwyższe w innym segmencie S0 57,72%: nie obalił.

#### S7: Armatura wielokanałowo (28 053 członków)

**Opis.** Kupują głównie armaturę, akcesoria, ceramikę sanitarną i meble, przede wszystkim w salonach, ale z wyższym udziałem e-sklepu niż ogół członków. Na tle bazy mają dużo mniej płytek i chemii, mniej zakupów z kodem promocji, niższą sprzedaż na członka, ale wyższy udział marży. Dla Glazurexu to segment do utrzymywania częstych zakupów łazienkowych i do łączenia komunikacji salonowej z e-sklepem.

**Jak kupuje.** W oknie robią średnio 3.76 zakupu na członka, a mediana liczby zakupów to 4, czyli więcej niż w całej bazie członków z segmentem. Średni zakup netto wynosi 491.59 zł, a sprzedaż netto na członka w oknie to 1848.77 zł, poniżej wyniku ogółu. 78.16% wartości zakupów przypada na salony, a 21.84% na e-sklep; udział e-sklepu jest wyższy niż w bazie. Kody promocji pojawiają się w 19.01% zakupów, mniej niż u ogółu, a stopa zwrotów wynosi 5.14% wartości zakupów.

**Co wysyłać.**

- Mailo: temat „Uzupełnij łazienkę: armatura, akcesoria i meble” z ofertą tych kategorii, bo armatura ma 36.85% wartości zakupów, akcesoria 20.96%, a meble 13.99%.
- Mailo z linkiem do e-sklepu i informacją o dostępności w salonie, wysyłany po wejściu klienta w komunikację online, bo 49.2% członków segmentu pozyskano online, a jednocześnie 78.16% wartości zakupów robią w salonach.
- Przypomnienie po około 90-120 dniach od ostatniego zakupu z propozycją kolejnego zakupu łazienkowego, bo mediana dni od ostatniego zakupu w segmencie wynosi 125.
- Kampanie z kodem jako dodatkiem, nie głównym komunikatem, np. krótki kod na akcesoria do armatury, bo zakupy z kodem to 19.01% transakcji, mniej niż w całej bazie.

**Czego nie wysyłać.**

- Kampanii skupionych na płytkach premium, płytkach standard i chemii budowlanej, bo ich udziały w wartości zakupów są niskie: 1.91%, 7.12% i 4.74%.
- Komunikacji kierowanej głównie do wykonawców, bo kartę wykonawcy ma tylko 1.74% członków segmentu.
- Maili opartych wyłącznie na dużym kodzie rabatowym, bo udział zakupów z kodem promocji jest niższy niż u ogółu członków.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi co najmniej cztery zakupy w analizowanym oknie. | `f_transakcje >= 4` | 50,42 | 35,14 | 1,43 | nie obalił | obalił |
| 2 | Segment ma relatywnie świeży ostatni zakup względem ogółu członków. | `r_dni <= 125` | 50,10 | 41,76 | 1,20 | nie obalił | obalił |
| 3 | Armatura jest główną kategorią w koszyku typowego członka tego segmentu. | `udzial_armatura >= 0.3` | 57,18 | 15,25 | 3,75 | nie obalił | nie obalił |
| 4 | Płytki premium mają marginalny udział w zakupach typowego członka segmentu. | `udzial_plytki_premium <= 0.05` | 89,92 | 73,31 | 1,23 | nie obalił | obalił |
| 5 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 98,26 | 89,44 | 1,10 | nie obalił | obalił |
| 6 | E-sklep jest zauważalną częścią ścieżki zakupowej tego segmentu. | `udzial_esklepu > 0.05` | 77,69 | 54,55 | 1,42 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S7 70,59%, najwyższe w innym segmencie S9 70,61%: obalił.

#### S1: Częste zakupy wykonawcze (27 750 członków)

**Opis.** To grupa, która kupuje głównie w salonach, przede wszystkim chemię budowlaną i kleje oraz płytki standard. Na tle wszystkich członków robi dużo więcej zakupów, ma niższą wartość pojedynczego koszyka, rzadko używa kodów promocji i dużo częściej ma kartę wykonawcy. Dla Glazurexu to segment do regularnej komunikacji salonowej o chemii i płytkach standard, bo mimo niższej marży procentowej daje wysoką sprzedaż i marżę na członka.

**Jak kupuje.** Kupuje często: średnio 14,68 razy na członka w oknie, przy medianie 15 zakupów i medianie 42 dni od ostatniego zakupu. Pojedynczy koszyk jest niższy niż w całej bazie członków z segmentem: średnio 292,85 zł netto, a mediana średniej wartości zakupu członka to 244,36 zł. Zakupy są głównie salonowe, bo 89,15% wartości przypada na salony, a e-sklep ma 10,85% wartości. Kody promocji pojawiają się rzadko, tylko w 4,8% zakupów, a stopa zwrotów wynosi 2,29% i jest niższa niż dla wszystkich członków z segmentem.

**Co wysyłać.**

- E-mail Mailo po zakupie płytek standard: temat „Dobierz kleje i chemię do kolejnego zakupu”, z kierowaniem do salonu; uzasadnienie: chemia i kleje to 41,71% wartości segmentu, płytki standard 34,9%, a salony 89,15% wartości zakupów.
- Cykliczny mailing salonowy dla posiadaczy karty wykonawcy: temat „Produkty do regularnych zakupów w Glazurex Club”, z ofertą chemii, klejów i płytek standard bez stawiania kodu rabatowego jako głównego bodźca; uzasadnienie: 65,5% segmentu ma kartę wykonawcy, a tylko 4,8% zakupów ma kod promocji.
- Przypomnienie przy dłuższej przerwie od zakupu: temat „Uzupełnij chemię i płytki standard w salonie”, wysyłane do osób z ostatnim zakupem około progu typowego dla segmentu; uzasadnienie: mediana dni od ostatniego zakupu wynosi 42 dni, czyli segment kupuje relatywnie niedawno i często.
- Komunikacja o punktach Club za zakupy powtarzalnych kategorii: temat „Zbieraj punkty za chemię, kleje i płytki standard”, kanał Mailo z CTA do salonu; uzasadnienie: segment ma wysoką liczbę zakupów i wysoką sprzedaż netto na członka, a Club jest wspólnym mechanizmem dla tej grupy.

**Czego nie wysyłać.**

- Nie wysyłać kampanii opartych głównie na dużych kodach sezonowych, bo w segmencie tylko 4,8% zakupów ma kod promocji wobec 26,31% dla wszystkich członków z segmentem.
- Nie kierować głównego przekazu na e-sklep, bo e-sklep odpowiada za 10,85% wartości zakupów, a 89,15% wartości pochodzi z salonów.
- Nie robić z płytek premium i mebli głównego tematu kampanii, bo ich udziały w wartości są niskie: 2,74% dla płytek premium i 1,05% dla mebli.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje w oknie wiele razy. | `f_transakcje >= 10` | 76,20 | 0,69 | 110,92 | nie obalił | nie obalił |
| 2 | Ostatni zakup typowego członka jest relatywnie niedawny. | `r_dni <= 60` | 58,41 | 21,76 | 2,68 | nie obalił | nie obalił |
| 3 | Zakupy typowego członka są skoncentrowane w salonach, a nie w e-sklepie. | `udzial_esklepu <= 0.25` | 87,42 | 57,38 | 1,52 | nie obalił | nie obalił |
| 4 | Koszyk typowego członka opiera się na chemii i klejach oraz płytkach standard. | `udzial_chemia_kleje >= 0.3 and udzial_plytki_standard >= 0.25` | 51,04 | 1,91 | 26,76 | nie obalił | nie obalił |
| 5 | Typowy członek rzadko korzysta z kodów promocji. | `udzial_transakcji_z_promocja <= 0.1` | 83,37 | 47,08 | 1,77 | nie obalił | nie obalił |
| 6 | Karta wykonawcy jest w tym segmencie dużo częstsza niż w całej bazie członków z segmentem. | `karta_wykonawcy == true` | 65,50 | 1,04 | 62,95 | nie obalił | nie obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S1 70,32%, najwyższe w innym segmencie S6 36,16%: nie obalił.

#### S6: Jednorazowy salonowy koszyk (25 398 członków)

**Opis.** To grupa robiąca głównie jednorazowy, większy zakup w salonie, z przewagą płytek standard i dodatkiem ceramiki sanitarnej oraz armatury. Na tle pozostałych członków ma wyraźnie wyższą średnią wartość zakupu, dużo mniej transakcji, prawie brak e-sklepu, kodów promocyjnych i zwrotów. Dla Glazurexu to segment do reaktywacji i uzupełnień po zakupie salonowym, a nie do masowych akcji e-commerce ani promocji kodowych.

**Jak kupuje.** Najczęściej kupuje raz w oknie: średnio 1.04 zakupu na członka, mediana 1, przy średniej wartości zakupu 1616.1 zł netto i medianie średniej wartości zakupu członka 1334.91 zł. 99.81% wartości zakupów przypada na salony, a e-sklep ma tylko 0.19%; 67.02% członków trafiło do Club przez salon. W koszyku dominują płytki standard, które dają 52.04% wartości zakupów, dalej ceramika sanitarna 18.82% i armatura 10.9%. Kody promocji i zwroty prawie nie występują: 0.02% zakupów z kodem oraz 0.02% stopy zwrotów.

**Co wysyłać.**

- Mailo po dłuższej przerwie od zakupu: temat „Uzupełnij zakup z salonu Glazurex” z zaproszeniem do salonu i propozycją płytek standard, ceramiki sanitarnej oraz armatury, bo mediana dni od ostatniego zakupu to 351, a zakupy są prawie wyłącznie salonowe.
- E-mail po zakupie płytek standard w salonie: temat „Dobierz ceramikę i armaturę do płytek standard” z linkiem do umówienia wizyty w salonie, bo płytki standard mają 52.04% wartości, ceramika 18.82%, a armatura 10.9%.
- Kampania uzupełniająca na chemię, kleje i akcesoria: temat „Sprawdź materiały do kompletu” wysłana do osób z jedną transakcją, bo te kategorie mają w segmencie niższe udziały niż u wszystkich członków.
- Komunikacja bez głównego nacisku na kod rabatowy: temat „Oferta Club w salonie” z punktami Club i prezentacją kategorii, bo tylko 0.02% zakupów w segmencie było z kodem promocji.

**Czego nie wysyłać.**

- Kampanii kierujących wyłącznie do e-sklepu, bo e-sklep odpowiada tylko za 0.19% wartości zakupów w segmencie.
- Komunikacji opartej głównie na kodach WIOSNA20, LATO20 albo BLACK30, bo zakupy z kodem to tylko 0.02% transakcji.
- Ofert dla wykonawców i częstych zakupów hurtowych, bo kartę wykonawcy ma 1.39% członków, a średnia liczba zakupów na członka to 1.04.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi jeden zakup o relatywnie wysokiej wartości. | `aov_netto_pln >= 1000.0 and f_transakcje == 1` | 65,04 | 3,35 | 19,44 | nie obalił | nie obalił |
| 2 | Zakupy tego segmentu są salonowe, a e-sklep prawie nie bierze udziału w wartości koszyka. | `udzial_esklepu == 0.0` | 98,97 | 30,90 | 3,20 | nie obalił | nie obalił |
| 3 | W koszyku zwykle przeważają płytki standard. | `udzial_plytki_standard >= 0.5` | 52,87 | 21,96 | 2,41 | nie obalił | nie obalił |
| 4 | Typowy zakup odbywa się bez kodu promocji. | `udzial_transakcji_z_promocja == 0.0` | 99,98 | 41,15 | 2,43 | nie obalił | nie obalił |
| 5 | Zwroty w tym segmencie zwykle nie występują. | `stopa_zwrotow == 0.0` | 99,92 | 72,28 | 1,38 | nie obalił | obalił |
| 6 | Ostatni zakup jest zwykle dalszy w czasie niż u ogółu członków z segmentacją. | `r_dni >= 180.0` | 70,12 | 43,76 | 1,60 | nie obalił | nie obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S6 81,15%, najwyższe w innym segmencie S5 65,09%: nie obalił.

#### S8: Salonowe koszyki płytek (20 818 członków)

**Opis.** Grupa kupuje głównie w salonach, a największą część wartości stanowią płytki standard oraz ceramika sanitarna. Na tle pozostałych członków ma mniej zakupów w oknie, ale wyższą średnią wartość jednego zakupu, częściej korzysta z kodów promocji i prawie nie zwraca. Dla Glazurexu to segment do komunikacji salonowej z ofertą na większy koszyk remontowy, szczególnie wokół płytek standard i elementów łazienki.

**Jak kupuje.** Typowy członek robi około 2 zakupy w oknie, przy średniej wartości zakupu 1174,82 zł netto i medianie średniej wartości zakupu 996,59 zł. 96,7% wartości zakupów pochodzi z salonów, a tylko 3,3% z e-sklepu. Wartość koszyka opiera się na płytkach standard, ceramice sanitarnej i armaturze, z mniejszym udziałem płytek premium, chemii, akcesoriów i mebli. Kody promocji pojawiają się często, bo obejmują 49,18% zakupów, a stopa zwrotów jest bardzo niska: 0,4%.

**Co wysyłać.**

- E-mail z kodem do wykorzystania w salonie na płytki standard i ceramikę sanitarną, wysłany przed sezonową akcją; segment ma 51,23% wartości w płytkach standard, 19,59% w ceramice i 49,18% zakupów z kodem promocji.
- Przypomnienie Mailo po większym zakupie w salonie z ofertą uzupełniającą na armaturę lub chemię i kleje; medoidy często mają dwa zakupy, z czego drugi bywa mniejszy i z kodem, a zakupy są prawie wyłącznie salonowe.
- Komunikacja „skompletuj łazienkę w salonie” z pakietem płytki standard + ceramika + armatura; te trzy kategorie razem dominują w wartości segmentu, a udział e-sklepu jest niski.
- Kupon salonowy reaktywacyjny po kilku miesiącach od ostatniego zakupu; mediana dni od ostatniego zakupu to 179, więc warto wracać z ofertą po dłuższej przerwie.

**Czego nie wysyłać.**

- Nie wysyłać komunikacji nastawionej głównie na e-sklep, bo tylko 3,3% wartości zakupów segmentu pochodzi z e-sklepu.
- Nie opierać kampanii na akcesoriach jako głównej kategorii, bo mają niski udział w wartości zakupów segmentu: 2,52%.
- Nie kierować przekazu do wykonawców jako podstawowego wariantu, bo kartę wykonawcy ma tylko 1,63% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Segment kupuje przede wszystkim poza e-sklepem. | `udzial_esklepu == 0.0` | 77,90 | 34,79 | 2,24 | nie obalił | nie obalił |
| 2 | Typowy członek ma niewiele transakcji w oknie zakupowym. | `f_transakcje <= 2` | 60,65 | 45,91 | 1,32 | nie obalił | obalił |
| 3 | Płytki standard stanowią dużą część wartości zakupów typowego członka. | `udzial_plytki_standard >= 0.45` | 61,66 | 26,54 | 2,32 | nie obalił | nie obalił |
| 4 | Zakupy z kodem promocji są dla tej grupy częste. | `udzial_transakcji_z_promocja >= 0.5` | 80,10 | 31,00 | 2,58 | nie obalił | nie obalił |
| 5 | Typowy członek nie zgłasza zwrotów w analizowanym oknie. | `stopa_zwrotow == 0.0` | 96,66 | 73,29 | 1,32 | nie obalił | obalił |
| 6 | Większość segmentu została pozyskana do Club w salonie. | `kanal_pozyskania == 'salon'` | 65,41 | 47,76 | 1,37 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S8 73,73%, najwyższe w innym segmencie S3 82,74%: obalił.

#### S5: Duże koszyki salonowe (18 440 członków)

**Opis.** Kupują głównie płytki standard, z wyraźnym dodatkiem ceramiki sanitarnej i armatury, prawie zawsze w salonach. Na tle pozostałych członków mają wyższą średnią wartość zakupu i sprzedaż na członka, ale robią mniej zakupów, rzadko używają kodów, prawie nie zwracają i rzadziej kupują w e-sklepie. Dla Glazurexu to segment większych, salonowych koszyków, który warto reaktywować i prowadzić przez kompletne zestawy do salonu zamiast przez kampanie kodowe.

**Jak kupuje.** W oknie zakupowym robi średnio 2,37 zakupu na członka, przy medianie 2 zakupów, ale pojedynczy zakup jest wysoki: średnio 1440,06 zł netto, a mediana średniej wartości zakupu członka to 1239,95 zł. 95,67% wartości zakupów przypada na salony, a w koszyku dominują płytki standard: 54,25% wartości, dalej ceramika sanitarna 18,43% i armatura 9,90%. Kody promocji pojawiają się tylko w 0,14% zakupów, a stopa zwrotów wynosi 0,28%, więc typowy zakup jest bez kodu i bez zwrotu. Segment ma dłuższą przerwę od ostatniego zakupu: mediana to 331 dni wobec 159 dni dla wszystkich członków z segmentem.

**Co wysyłać.**

- E-mail reaktywacyjny z tematem „Wróć do salonu po komplet do płytek standard” wysyłany po dłuższej przerwie od zakupu, bo mediana recency w segmencie wynosi 331 dni, a 95,67% wartości zakupów pochodzi z salonów.
- Mailo z gotowymi zestawami „płytki standard + ceramika sanitarna + armatura” i CTA do sprawdzenia dostępności w salonie, bo te trzy kategorie dają łącznie największą część wartości zakupów segmentu.
- Komunikacja o większych koszykach salonowych, np. „skompletuj zamówienie w jednej wizycie w salonie”, bo średnia wartość zakupu netto to 1440,06 zł, wyraźnie powyżej 560,73 zł dla wszystkich członków z segmentem.
- Dla osób pozyskanych w salonie: e-mail z lokalnym zaproszeniem do salonu i propozycją kolekcji płytek standard, bo 67,90% członków segmentu trafiło do Club przez salon, a płytki standard stanowią 54,25% wartości zakupów.

**Czego nie wysyłać.**

- Nie wysyłać kampanii, w których głównym argumentem jest kod typu WIOSNA20, LATO20 lub BLACK30, bo zakupy z kodem to tylko 0,14% zakupów w tym segmencie.
- Nie wysyłać komunikacji wyłącznie e-sklepowej bez ścieżki do salonu, bo e-sklep odpowiada tylko za 4,33% wartości zakupów segmentu.
- Nie kierować standardowo komunikatów dla wykonawców, bo kartę wykonawcy ma tylko 1,84% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje przede wszystkim w salonie, a nie w e-sklepie. | `udzial_esklepu <= 0.1` | 75,53 | 45,94 | 1,64 | nie obalił | nie obalił |
| 2 | Typowy członek segmentu ma duży udział płytek standard w wartości zakupów. | `udzial_plytki_standard >= 0.5` | 58,47 | 22,53 | 2,60 | nie obalił | nie obalił |
| 3 | Typowy członek segmentu robi niewiele zakupów w oknie, najczęściej około dwóch. | `f_transakcje <= 2` | 71,42 | 45,08 | 1,58 | nie obalił | nie obalił |
| 4 | Typowy członek segmentu ma wysoką średnią wartość pojedynczego zakupu. | `aov_netto_pln >= 1000.0` | 63,56 | 25,70 | 2,47 | nie obalił | nie obalił |
| 5 | Typowy członek segmentu nie korzysta z kodów promocji przy zakupach. | `udzial_transakcji_z_promocja == 0.0` | 99,72 | 43,27 | 2,30 | nie obalił | nie obalił |
| 6 | Typowy członek segmentu trafił do Club przez salon. | `kanal_pozyskania == 'salon'` | 67,90 | 47,74 | 1,42 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S5 72,77%, najwyższe w innym segmencie S6 80,80%: obalił.

#### S2: Salonowe koszyki premium (16 181 członków)

**Opis.** Grupa kupuje głównie płytki premium, zwykle w salonach, a uzupełnia koszyk ceramiką sanitarną, armaturą i czasem meblami. Na tle wszystkich członków ma wyższą wartość zakupów i marżę, niższy udział e-sklepu, mniej zakupów z kodem promocji oraz bardzo mały udział kart wykonawcy. Dla Glazurexu to segment wysokiej wartości, który warto prowadzić przez salony i komunikację wokół kompletnych zestawów do płytek premium.

**Jak kupuje.** Wartość zakupów jest wysoka: średnio 6776.76 zł netto na członka w oknie, przy medianie wartości po zwrotach 5237.40 zł. Kupuje rzadziej niż średnia baza, bo średnio 2.99 razy w oknie, ale pojedynczy zakup jest dużo większy: średnio 2270.00 zł netto. 93.6% wartości zakupów przypada na salony, a tylko 6.4% na e-sklep. Kody promocji pojawiają się rzadko, w 12.27% zakupów, a stopa zwrotów jest niska i wynosi 3.07%.

**Co wysyłać.**

- E-mail Mailo po zakupie płytek premium w salonie: propozycja dobrania ceramiki sanitarnej, armatury i mebli do tej samej kompletacji, bo płytki premium mają 55.49% wartości segmentu, a ceramika sanitarna, armatura i meble razem odpowiadają za istotną część koszyka.
- Zaproszenie z Mailo do najbliższego salonu, gdy od ostatniego zakupu mija około 160 dni: przegląd kolekcji płytek premium i produktów uzupełniających, bo mediana recency to 162 dni, a 93.6% wartości zakupów odbywa się w salonach.
- E-mail z linkiem do e-sklepu jako kanału domówienia uzupełnień po zakupie salonowym, bez opierania przekazu na rabacie, bo e-sklep ma tylko 6.4% wartości zakupów, a w historiach typowych członków często pojawia się jako mniejszy zakup dodatkowy.
- Komunikacja polecająca Glazurex Club po udanym zakupie w salonie: prośba o polecenie programu, bo 16.77% członków segmentu trafiło do Club z polecenia wobec 6.84% w całej bazie.

**Czego nie wysyłać.**

- Nie wysyłać masowych kampanii, w których głównym argumentem jest kod sezonowy typu WIOSNA20 lub BLACK30, bo tylko 12.27% zakupów segmentu ma kod promocji wobec 26.31% w całej bazie.
- Nie kierować głównej komunikacji na kartę wykonawcy ani ofertę wykonawczą, bo kartę wykonawcy ma tylko 0.26% członków segmentu.
- Nie robić z chemii, klejów i akcesoriów głównego tematu kampanii, bo ich udziały w wartości zakupów segmentu są niskie: 1.3% dla chemii i klejów oraz 2.29% dla akcesoriów.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu ma ponad połowę wartości zakupów w płytkach premium. | `udzial_plytki_premium > 0.5` | 59,04 | 1,57 | 37,71 | nie obalił | nie obalił |
| 2 | Typowy członek segmentu kupuje głównie poza e-sklepem. | `udzial_esklepu < 0.2` | 86,48 | 55,66 | 1,55 | nie obalił | nie obalił |
| 3 | Typowy członek segmentu ma wysoką średnią wartość jednego zakupu. | `aov_netto_pln >= 1000.0` | 84,95 | 24,38 | 3,48 | nie obalił | nie obalił |
| 4 | Typowy członek segmentu ma wysoką wartość netto zakupów w oknie po zwrotach. | `m_netto_pln >= 4000.0` | 62,91 | 12,11 | 5,20 | nie obalił | nie obalił |
| 5 | Typowy członek segmentu nie korzysta z kodów promocyjnych w zakupach z okna. | `udzial_transakcji_z_promocja == 0.0` | 69,87 | 46,36 | 1,51 | nie obalił | nie obalił |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,74 | 89,85 | 1,11 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S2 77,16%, najwyższe w innym segmencie S5 63,04%: nie obalił.

#### S4: Rzadcy kupujący online (10 940 członków)

**Opis.** To grupa, która prawie całą wartość zakupów robi w e-sklepie, głównie na płytkach standard, armaturze i ceramice sanitarnej, przy małym udziale płytek premium. Na tle wszystkich członków ma niższą wartość zakupów i mniej transakcji, dużo rzadziej używa kodów promocji, rzadziej zwraca zakupy i prawie nie ma kart wykonawcy. Dla Glazurexu oznacza to segment do lekkiej reaktywacji i dosprzedaży online, raczej przez trafne zestawy produktów niż przez komunikację opartą na kodach.

**Jak kupuje.** Kupuje prawie wyłącznie w e-sklepie: 99.11% wartości zakupów segmentu pochodzi z tego kanału. W oknie ma średnio 1.56 zakupu, mediana to 1 zakup, a sprzedaż netto na członka wynosi średnio 503.33 zł. Największe udziały w wartości mają płytki standard, armatura i ceramika sanitarna, a płytki premium oraz chemia i kleje mają niższy udział niż u wszystkich członków. Kody promocji pojawiają się tylko w 0.41% zakupów, a stopa zwrotów wynosi 0.66%.

**Co wysyłać.**

- Mailo po około 250 dniach od ostatniego zakupu: temat reaktywacyjny z linkiem do e-sklepu i zestawami z płytek standard, armatury i ceramiki sanitarnej, bo mediana dni od ostatniego zakupu to 252, a 99.11% wartości zakupów jest online.
- E-mail po zakupie online: propozycje produktów uzupełniających z armatury, ceramiki sanitarnej, akcesoriów i mebli, bo medoidy często łączą te kategorie z płytkami standard, a segment ma w nich wyższy udział niż wszyscy członkowie.
- Newsletter e-sklepu bez kodu jako głównego elementu: gotowe koszyki produktowe w średniej wartości zbliżonej do 321.62 zł netto, bo średnia wartość zakupu segmentu jest niska względem wszystkich członków i zakupy z kodem są bardzo rzadkie.

**Czego nie wysyłać.**

- Nie wysyłać kampanii, w której głównym argumentem jest kod rabatowy, bo tylko 0.41% zakupów segmentu miało kod promocji.
- Nie wysyłać domyślnie kampanii na płytki premium, bo ich udział w wartości zakupów segmentu to 2.87% wobec 14.84% u wszystkich członków.
- Nie wysyłać komunikacji typowo wykonawczej do całej grupy, bo kartę wykonawcy ma tylko 0.92% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek tego segmentu kupuje prawie wyłącznie w e-sklepie. | `udzial_esklepu >= 0.9` | 98,66 | 14,85 | 6,65 | nie obalił | nie obalił |
| 2 | Typowy członek robi mało zakupów w badanym oknie. | `f_transakcje <= 2` | 87,36 | 45,19 | 1,93 | nie obalił | nie obalił |
| 3 | Typowy członek ma niską średnią wartość jednego zakupu na tle bazy. | `aov_netto_pln <= 350.0` | 68,55 | 39,73 | 1,73 | nie obalił | nie obalił |
| 4 | Typowy członek nie korzysta z kodów promocji w swoich zakupach. | `udzial_transakcji_z_promocja == 0.0` | 99,39 | 45,37 | 2,19 | nie obalił | nie obalił |
| 5 | Typowy członek nie zwraca zakupów w badanym oknie. | `stopa_zwrotow == 0.0` | 97,92 | 74,36 | 1,32 | nie obalił | obalił |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,08 | 90,14 | 1,10 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S4 91,82%, najwyższe w innym segmencie S6 67,07%: nie obalił.

#### S3: Promocyjne koszyki salonowe (5 934 członków)

**Opis.** Ta grupa kupuje głównie w salonach, przede wszystkim płytki standard, ceramikę sanitarną oraz w mniejszym stopniu płytki premium i armaturę. Wyróżnia się bardzo wysokim użyciem kodów promocji, niską liczbą zakupów w oknie i prawie brakiem e-sklepu w wartości zakupów. Dla Glazurexu to segment dużych koszyków jednorazowych, ale z rzadszymi zakupami i niższą marżą procentową niż średnio.

**Jak kupuje.** Typowy członek robi 1-2 zakupy w oknie, przy średniej wartości zakupu netto 1279,45 zł wobec 560,73 zł dla wszystkich członków z segmentem. Kupuje prawie wyłącznie w salonie: 98,76% wartości zakupów segmentu pochodzi z salonów. Prawie każdy zakup jest z kodem promocji, bo udział zakupów z kodem wynosi 99,92%. Zwroty są marginalne: stopa zwrotów to 0,19% wobec 4,12% u wszystkich członków z segmentem.

**Co wysyłać.**

- Mailo przed akcjami sezonowymi z kodem do realizacji w salonie na zestaw: płytki standard + ceramika sanitarna + armatura, bo 99,92% zakupów ma kod, 98,76% wartości jest w salonie, a te kategorie mają wysokie udziały w segmencie.
- E-mail po zakupie płytek standard z propozycją uzupełnienia koszyka o ceramikę sanitarną, armaturę albo meble z kodem Mailo, bo medoidy często łączą płytki standard z tymi kategoriami, a część z nich robi drugi, mniejszy zakup z kodem.
- Reaktywacja Mailo po dłuższej przerwie od ostatniego zakupu z prostym komunikatem o kodzie sezonowym do salonu, bo mediana dni od ostatniego zakupu wynosi 255 dni, więcej niż 159 dni dla wszystkich członków z segmentem.

**Czego nie wysyłać.**

- Nie wysyłać kampanii „tylko e-sklep”, bo e-sklep odpowiada za 1,24% wartości zakupów tego segmentu.
- Nie robić głównego tematu z akcesoriów ani chemii i klejów, bo ich udziały w wartości zakupów segmentu są niskie: 1,83% i 4,20%.
- Nie kierować szeroko komunikacji dla wykonawców, bo kartę wykonawcy ma tylko 0,69% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek kupuje prawie wyłącznie poza e-sklepem. | `udzial_esklepu == 0.0` | 90,73 | 37,51 | 2,42 | nie obalił | nie obalił |
| 2 | Typowy członek używa kodu promocji przy wszystkich zakupach w oknie. | `udzial_transakcji_z_promocja == 1.0` | 99,88 | 9,28 | 10,76 | nie obalił | nie obalił |
| 3 | Typowy członek robi mało zakupów w oknie. | `f_transakcje <= 2` | 90,09 | 46,13 | 1,95 | nie obalił | nie obalił |
| 4 | W koszyku typowego członka dominują płytki standard. | `udzial_plytki_standard >= 0.5` | 51,23 | 24,90 | 2,06 | nie obalił | nie obalił |
| 5 | Typowy członek nie ma zwrotów w oknie. | `stopa_zwrotow == 0.0` | 98,10 | 74,92 | 1,31 | nie obalił | obalił |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,31 | 90,35 | 1,10 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S3 88,22%, najwyższe w innym segmencie S6 74,95%: nie obalił.

#### S0: Zwroty po zakupie (4 054 członków)

**Opis.** Ta grupa kupuje głównie płytki standard oraz elementy łazienki, najczęściej w salonach, a część wartości zakupów przechodzi też przez e-sklep. Od pozostałych członków różni się pełną stopą zwrotów, bardzo niską liczbą zakupów i długim czasem od ostatniego zakupu. Dla Glazurexu to segment do odzyskania po zwrocie, bo sprzedaż netto po zwrotach spada tu do zera mimo wcześniejszego koszyka z płytkami i wyposażeniem łazienki.

**Jak kupuje.** Typowy członek robi jeden zakup w oknie, a mediana liczby zakupów wynosi 1 wobec 3 u wszystkich członków z segmentem. Wartość sprzedaży przed zwrotem na członka to 914,18 zł netto, ale mediana wartości po zwrotach wynosi 0 zł, bo stopa zwrotów w segmencie to 100%. Zakupy są głównie salonowe: 83,36% wartości przypada na salony, a 16,64% na e-sklep. Kody promocji pojawiają się w 32,37% zakupów, czyli częściej niż u wszystkich członków z segmentem.

**Co wysyłać.**

- Mailo po zwrocie: „Dobierzemy inny zestaw płytek i wyposażenia” z zaproszeniem do najbliższego salonu, bo segment ma 100% stopy zwrotów i 83,36% wartości zakupów w salonach.
- Reaktywacja po dłuższej przerwie: e-mail z przypomnieniem o ofercie płytek standard i ceramiki sanitarnej, bo mediana dni od ostatniego zakupu to 363 dni, a płytki standard mają najwyższy udział w wartości zakupów segmentu.
- Kod sezonowy na ponowny zakup po zwrocie, np. na płytki standard lub zestaw łazienkowy, bo zakupy z kodem promocji stanowią 32,37% zakupów w segmencie i są częstsze niż w całej bazie z segmentem.
- Komunikacja cross-channel: e-mail prowadzący do rezerwacji lub konsultacji w salonie, także dla osób pozyskanych online, bo 45,02% członków pozyskano online, ale zakupy w segmencie są głównie salonowe.

**Czego nie wysyłać.**

- Komunikacji dla wykonawców, bo kartę wykonawcy ma tylko 0,27% członków segmentu wobec 9,61% u wszystkich członków z segmentem.
- Ofert opartych głównie na chemii budowlanej i klejach, bo ich udział w wartości zakupów segmentu to 6,31%, wyraźnie mniej niż 13,13% u wszystkich członków z segmentem.
- Kampanii zakładających regularne zakupy uzupełniające, bo średnia liczba zakupów na członka wynosi 1,14, a mediana liczby zakupów to 1.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu zwrócił całą wartość zakupów z okna. | `stopa_zwrotow == 1.0` | 99,95 | 0,00 | inf | nie obalił | nie obalił |
| 2 | Po odjęciu zwrotów typowy członek nie zostawia wartości netto zakupów w oknie. | `m_netto_pln == 0.0` | 99,95 | 0,00 | inf | nie obalił | nie obalił |
| 3 | Typowy członek zrobił tylko jeden zakup w badanym oknie. | `f_transakcje <= 1` | 88,01 | 21,12 | 4,17 | nie obalił | nie obalił |
| 4 | Zakup typowego członka jest dawny na tle całej bazy z segmentem. | `r_dni >= 300` | 56,54 | 32,05 | 1,76 | nie obalił | nie obalił |
| 5 | W koszyku typowego członka ważną część stanowią płytki standard. | `udzial_plytki_standard >= 0.3` | 41,49 | 44,34 | 0,94 | obalił | obalił |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,73 | 90,42 | 1,10 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S0 80,94%, najwyższe w innym segmencie S6 54,21%: nie obalił.

### Tabela 4. Liczby w tekstach kart bez źródła w danych wejściowych (sprawdzian 6)

| Segment | Pole | Liczba | Tekst |
|---|---|---|---|
| S9 | co_wysylac | 120 | Kampanię reaktywacyjną około 100-120 dni po ostatnim zakupie z krótką ofertą online, bo mediana dni od ostatniego zakupu wynosi 118 i 71,56% wartości zakupów jest w e-sklepie. |
| S7 | co_wysylac | 90 | Przypomnienie po około 90-120 dniach od ostatniego zakupu z propozycją kolejnego zakupu łazienkowego, bo mediana dni od ostatniego zakupu w segmencie wynosi 125. |
| S7 | co_wysylac | 120 | Przypomnienie po około 90-120 dniach od ostatniego zakupu z propozycją kolejnego zakupu łazienkowego, bo mediana dni od ostatniego zakupu w segmencie wynosi 125. |
| S2 | co_wysylac | 160 | Zaproszenie z Mailo do najbliższego salonu, gdy od ostatniego zakupu mija około 160 dni: przegląd kolekcji płytek premium i produktów uzupełniających, bo mediana recency to 162 dni, a 93.6% wartości zakupów odbywa się w salonach. |
| S4 | co_wysylac | 250 | Mailo po około 250 dniach od ostatniego zakupu: temat reaktywacyjny z linkiem do e-sklepu i zestawami z płytek standard, armatury i ceramiki sanitarnej, bo mediana dni od ostatniego zakupu to 252, a 99.11% wartości zakupów jest online. |

### Tabela 5. Średnie pokrycie twierdzeń karty w każdym segmencie, % (sprawdzian 5)

| Karta \ segment | S9 | S7 | S1 | S6 | S8 | S5 | S2 | S4 | S3 | S0 |
|---|---|---|---|---|---|---|---|---|---|---|
| S9 | **77,3** | 38,4 | 10,6 | 21,1 | 35,2 | 21,2 | 25,8 | 43,0 | 39,0 | 57,7 |
| S7 | 70,6 | **70,6** | 58,8 | 35,8 | 40,7 | 39,9 | 37,8 | 57,7 | 36,7 | 46,2 |
| S1 | 7,6 | 22,8 | **70,3** | 36,2 | 19,5 | 34,3 | 30,6 | 20,0 | 18,8 | 22,0 |
| S6 | 16,3 | 30,6 | 31,8 | **81,2** | 46,4 | 65,1 | 43,0 | 48,9 | 57,2 | 40,1 |
| S8 | 31,3 | 29,7 | 33,5 | 70,6 | **73,7** | 61,3 | 39,8 | 45,3 | 82,7 | 43,0 |
| S5 | 9,3 | 25,1 | 34,7 | 80,8 | 52,4 | **72,8** | 53,6 | 45,4 | 58,5 | 53,0 |
| S2 | 18,6 | 34,3 | 35,2 | 61,7 | 43,3 | 63,0 | **77,2** | 33,5 | 44,1 | 41,6 |
| S4 | 50,9 | 47,1 | 41,6 | 67,1 | 43,6 | 61,9 | 50,3 | **91,8** | 49,4 | 60,4 |
| S3 | 36,2 | 36,8 | 25,1 | 75,0 | 64,7 | 65,0 | 45,5 | 53,0 | **88,2** | 50,5 |
| S0 | 25,3 | 21,6 | 18,2 | 54,2 | 34,5 | 39,7 | 25,7 | 41,7 | 46,3 | **80,9** |

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium. W bazie muszą być `konta_techniczne` i `cechy_segmentacji` dla
2026-09-30, a w `versions/v2_hdbscan/artefakty/` zapisany model (jak w docs/c1_profile.md). Klucz API
(`OPENAI_API_KEY`) i adres endpointu UE (`OPENAI_BASE_URL`) leżą w `.env`, poza gitem.

```bash
# 1. Karty (10 zapytań do modelu, ok. 2 min); nie nadpisze istniejącego pliku, nowa wersja to --wyjscie
PYTHONPATH=api poetry run python -m api.ai.segmentacja.karty
# 2. Sprawdziany 1-6 bez wywołań modelu (ok. 30 s): evals/wyniki_karty_v1.json i evals/tabele_karty_v1.md
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_sprawdziany
```

Kod: `api/api/ai/segmentacja/karty.py` (dane wejściowe, polecenie `POLECENIE`, schemat `SCHEMAT`, parser warunków,
kontrola formatu, liczby bez źródła), `api/api/adapters/llm/openai_json.py` (wywołanie modelu przez Responses API
w trybie Structured Outputs), `api/api/ai/segmentacja/evals/karty_sprawdziany.py` (sprawdziany i tabele). Testy:
`api/tests/test_karty.py`, `api/tests/test_karty_sprawdziany.py`. Ponowne wygenerowanie kart da inne teksty, bo model
nie jest deterministyczny. Sprawdziany na zapisanym pliku kart dają za każdym razem te same liczby.

**Skąd pochodzi każda liczba.**

| Tabela | Funkcja i dane |
|---|---|
| 1 | `karty_sprawdziany.ocen`: sprawdzian 1 `karty.kontrola_formatu`, 2 `karty.zakazane_tematy`, 3-4 `pokrycia`, 5 średnie pokrycia, 6 `karty.liczby_bez_zrodla` |
| 2, 3 | teksty kart z `docs/c1_karty_v1.json` (pole `karta`); pokrycia i ilorazy z `pokrycia` (`karty.sprawdz_warunek` na tabeli `karty.tabela_klientow`) |
| 4 | `karty.liczby_bez_zrodla` na tekstach kart i danych wejściowych segmentu (`karty.wejscie_segmentu`) |
| 5 | `srednie_pokrycie_w_segmentach_pct` w `evals/wyniki_karty_v1.json` |
| liczby we wnioskach | tabele 1-4; liczba kart z twierdzeniem obalonym w sprawdzianie 4 według warunku: kod niżej |

Tabela członków (`karty.tabela_klientow`) to wynik `profile_v2_hdbscan.wczytaj`: tabela `cechy_segmentacji` dla
t0 = 2026-09-30, segment zapisanego modelu oraz zapytania `ZAPYTANIE_CZLONKOWIE` (marża członka) i `ZAPYTANIE_KONTA`
(kanał pozyskania). Zapytanie `ZAPYTANIE_HISTORIA` daje historię zakupów medoidów. Wszystkie trzy zapytania są
wypisane w docs/c1_profile.md, w sekcji „SQL i kod”. Cechy członków czyta zapytanie:

```sql
SELECT * FROM cechy_segmentacji WHERE t0 = $t0 ORDER BY id_czlonka
```

Cechy pochodne (`karty.dodaj_pochodne`):

```python
t["udzial_meble"] = (1.0 - t[szesc_udzialow_kategorii].sum(axis=1)).clip(lower=0.0)
t["aov_netto_pln"] = t["sprzedaz_netto_pln"] / t["f_transakcje"]
t["udzial_marzy"] = t["marza"] / t["sprzedaz_netto"]  # marża i sprzedaż z ZAPYTANIE_CZLONKOWIE
```

Warunek ma składnię `kolumna operator wartość [and ...]`, operatory `> >= < <= == !=`. Parser (`karty.parsuj_warunek`)
odrzuca kolumny spoza listy, `or`, przecinek dziesiętny i wartości tekstowe spoza kartoteki, a kod liczy warunek bez
`eval`:

```python
def sprawdz_warunek(t, warunek):
    maska = pd.Series(True, index=t.index)
    for p in parsuj_warunek(warunek):
        maska &= OPERATORY[p.operator](t[p.kolumna], p.wartosc).fillna(False).astype(bool)
    return maska

# pokrycia(): segment karty wobec pozostałych członków (inne segmenty i szum)
w_segmencie = 100 * spelnia[t["segment"] == segment].mean()
poza = 100 * spelnia[t["segment"] != segment].mean()
iloraz = w_segmencie / poza
```

Liczba kart z twierdzeniem obalonym w sprawdzianie 4, według warunku (we wnioskach: „karta wykonawcy” 6, „zwroty” 4):

```python
import collections, json
w = json.load(open("api/api/ai/segmentacja/evals/wyniki_karty_v1.json", encoding="utf-8"))
collections.Counter(t["warunek"] for k in w["karty"] for t in k["twierdzenia"] if t["obalil_4"])
# {'karta_wykonawcy == false': 6, 'stopa_zwrotow == 0.0': 4, "kanal_pozyskania == 'salon'": 2, ...}
```

Pełne polecenie `karty_v1` jest w polu `polecenie` pliku `docs/c1_karty_v1.json` (SHA-256 `aeecbd85…`) i w stałej
`POLECENIE` w `karty.py`. Zużycie: 108 533 tokeny wejścia i 26 465 tokenów wyjścia na 10 kart (suma pól `odpowiedz`
w `docs/c1_karty_v1.json`).
