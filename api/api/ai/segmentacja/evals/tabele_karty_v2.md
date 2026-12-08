### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Karty spełniają format polecenia | `kontrola_formatu` (3 zdania opisu, 3-6 twierdzeń, składnia i kolumny warunków), różne nazwy | którakolwiek karta z problemem | 0 z 10 kart z problemem | nie obalił |
| 2 | Karty nie mówią o wieku, płci, stylu życia ani dochodzie | słownik rdzeni słów `ZAKAZANE_TEMATY` na wszystkich tekstach kart | co najmniej 1 trafienie | 0 trafień | nie obalił |
| 3 | Twierdzenie jest prawdziwe dla typowego członka segmentu | pokrycie warunku w segmencie | pokrycie < 50% | obalone 0 z 59 | obalił dla 0, nie obalił dla 59 |
| 4 | Twierdzenie wyróżnia segment | pokrycie w segmencie / pokrycie wśród pozostałych członków | iloraz < 1,5 | obalone 21 z 59 | obalił dla 21, nie obalił dla 38 |
| 5 | Po twierdzeniach karty da się rozpoznać jej segment | średnie pokrycie twierdzeń karty w każdym z 10 segmentów | inny segment ma średnie pokrycie ≥ segmentu karty | obalone 2 z 10 kart | obalił dla 2, nie obalił dla 8 |
| 6 | Liczby w tekstach kart pochodzą z danych wejściowych (dopisany po pierwszym uruchomieniu) | `liczby_bez_zrodla`: liczba ma odpowiednik w danych wejściowych segmentu po zaokrągleniu | co najmniej 1 liczba bez źródła | 3 z 168 liczb bez źródła, w 3 kartach | obalił |

Twierdzenia, które przeszły sprawdziany 3 i 4: 38 z 59 (64,41%). Karty rozpoznane w sprawdzianie 5: 8 z 10. Dane wejściowe policzone od nowa mają te same sumy SHA-256 co zapisane w pliku kart: 10 z 10 segmentów.

### Tabela 2. Karty w skrócie

| Segment | Członkowie | Nazwa z karty | Twierdzenia po spr. 3 i 4 | Rozpoznawalność (spr. 5) |
|---|---|---|---|---|
| S9 | 50 586 | Promocyjne e-koszyki | 3 z 5 | nie obalił (87,84% wobec S4 71,25%) |
| S7 | 28 053 | Armatura wielokanałowo | 3 z 6 | nie obalił (78,30% wobec S9 76,40%) |
| S1 | 27 750 | Salonowe zakupy wykonawcze | 5 z 6 | nie obalił (81,73% wobec S6 51,87%) |
| S6 | 25 398 | Jednorazowy salonowy koszyk | 4 z 6 | nie obalił (90,25% wobec S5 68,07%) |
| S8 | 20 818 | Salonowe koszyki płytek | 3 z 6 | obalił (73,73% wobec S3 82,74%) |
| S5 | 18 440 | Salonowe duże koszyki | 4 z 6 | obalił (81,18% wobec S6 84,40%) |
| S2 | 16 181 | Salonowe koszyki premium | 4 z 6 | nie obalił (84,25% wobec S6 62,83%) |
| S4 | 10 940 | Rzadcy kupujący online | 4 z 6 | nie obalił (91,82% wobec S6 67,07%) |
| S3 | 5 934 | Promocyjne koszyki salonowe | 4 z 6 | nie obalił (88,22% wobec S6 74,95%) |
| S0 | 4 054 | Zwroty po zakupie | 4 z 6 | nie obalił (88,59% wobec S6 56,53%) |

### Tabela 3. Karty segmentów i sprawdziany twierdzeń

#### S9: Promocyjne e-koszyki (50 586 członków)

**Opis.** Ta grupa kupuje głównie w e-sklepie, a w wartości zakupów największy udział mają akcesoria i armatura. Wyróżnia się niską średnią wartością pojedynczego zakupu, bardzo częstym użyciem kodów promocji i małym udziałem płytek premium w koszyku. Dla Glazurexu to duży segment do kampanii online, ale z ofertami pilnującymi marży i ograniczającymi ryzyko zwrotów na poziomie całej grupy.

**Jak kupuje.** Kupuje średnio 4,33 razy w oknie, z medianą 4 zakupów, czyli zwykle kilka mniejszych transakcji. Średnia wartość zakupu netto wynosi 249,29 zł, a mediana średniej wartości zakupu członka to 218,95 zł, wyraźnie mniej niż w całej bazie z segmentacją. 71,56% wartości zakupów przypada na e-sklep, a 74,7% zakupów ma kod promocji. Na poziomie segmentu stopa zwrotów wynosi 15,75%, więc komunikacja powinna pomagać dobrze dobrać produkt przed zakupem.

**Co wysyłać.**

- Mailo z kodem sezonowym do e-sklepu na akcesoria i armaturę, bo e-sklep odpowiada za 71,56% wartości zakupów, a kody promocji pojawiają się w 74,7% zakupów.
- Kampanię około 100-120 dni po ostatnim zakupie z krótką ofertą online, bo mediana dni od ostatniego zakupu wynosi 118, a zakupy są głównie w e-sklepie.
- E-mail po zakupie z propozycją dodatków z akcesoriów, armatury lub chemii i klejów, bo medoidy często kupują te kategorie w osobnych transakcjach o niewysokiej wartości.
- Komunikację produktową z jasnymi informacjami o parametrach i zasadach zwrotu, bo stopa zwrotów segmentu wynosi 15,75% wobec 4,12% w całej bazie z segmentacją.

**Czego nie wysyłać.**

- Kampanii nastawionych głównie na płytki premium, bo ich udział w wartości zakupów segmentu to tylko 3,22% wobec 14,84% u wszystkich członków z segmentem.
- Komunikacji salonowej jako głównego kanału, bo tylko 28,44% wartości zakupów przypada na salony.
- Ofert kierowanych do wykonawców, bo kartę wykonawcy ma tylko 0,23% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje głównie przez e-sklep. | `udzial_esklepu >= 0.5` | 80,89 | 12,28 | 6,59 | nie obalił | nie obalił |
| 2 | Typowy członek segmentu często używa kodów promocji przy zakupach. | `udzial_transakcji_z_promocja >= 0.5` | 89,13 | 19,26 | 4,63 | nie obalił | nie obalił |
| 3 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,77 | 87,76 | 1,14 | nie obalił | obalił |
| 4 | Typowy członek segmentu ma niską średnią wartość pojedynczego zakupu. | `aov_netto_pln <= 350.0` | 80,42 | 29,06 | 2,77 | nie obalił | nie obalił |
| 5 | Typowy członek segmentu ma bardzo mały udział płytek premium w zakupach. | `udzial_plytki_premium <= 0.05` | 89,01 | 71,30 | 1,25 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S9 87,84%, najwyższe w innym segmencie S4 71,25%: nie obalił.

#### S7: Armatura wielokanałowo (28 053 członków)

**Opis.** Kupują głównie armaturę, akcesoria, ceramikę sanitarną i meble, przede wszystkim w salonach, ale z wyższym udziałem e-sklepu niż ogół członków. Na tle bazy mają dużo mniej płytek i chemii, mniej zakupów z kodem promocji, niższą sprzedaż na członka, ale wyższy udział marży. Dla Glazurexu to segment do rozwijania zakupów łazienkowych poza płytkami i do łączenia komunikacji salonowej z e-sklepem.

**Jak kupuje.** W oknie robią średnio 3.76 zakupu na członka, a mediana liczby zakupów w segmencie wynosi 4. Średni zakup netto wynosi 491.59 zł, a sprzedaż netto na członka w oknie to 1848.77 zł, poniżej wyniku ogółu. 78.16% wartości zakupów przypada na salony, a 21.84% na e-sklep; udział e-sklepu jest wyższy niż w bazie. Kody promocji pojawiają się w 19.01% zakupów, mniej niż u ogółu, a stopa zwrotów wynosi 5.14% wartości zakupów.

**Co wysyłać.**

- Mailo: temat „Uzupełnij łazienkę: armatura, akcesoria i meble” z ofertą tych kategorii, bo armatura ma 36.85% wartości zakupów, akcesoria 20.96%, a meble 13.99%.
- Mailo z linkiem do e-sklepu i informacją o dostępności w salonie, bo 21.84% wartości zakupów przypada na e-sklep, ale głównym kanałem pozostaje salon z 78.16% wartości.
- Komunikację po zakupie armatury z propozycją akcesoriów, ceramiki sanitarnej lub mebli, bo te kategorie często współtworzą koszyk segmentu i mają wyższe udziały niż u ogółu członków.
- Kampanie z kodem jako dodatkiem, nie głównym komunikatem, np. krótki kod na akcesoria do armatury, bo zakupy z kodem to 19.01% transakcji, mniej niż w całej bazie.

**Czego nie wysyłać.**

- Kampanii skupionych na płytkach premium, płytkach standard i chemii budowlanej, bo ich udziały w wartości zakupów są niskie: 1.91%, 7.12% i 4.74%.
- Komunikacji kierowanej głównie do wykonawców, bo kartę wykonawcy ma tylko 1.74% członków segmentu.
- Maili opartych wyłącznie na dużym kodzie rabatowym, bo udział zakupów z kodem promocji jest niższy niż u ogółu członków.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Armatura jest główną kategorią w koszyku typowego członka tego segmentu. | `udzial_armatura >= 0.3` | 57,18 | 15,25 | 3,75 | nie obalił | nie obalił |
| 2 | Akcesoria mają zauważalny udział w zakupach typowego członka segmentu. | `udzial_akcesoria >= 0.1` | 58,99 | 29,36 | 2,01 | nie obalił | nie obalił |
| 3 | Płytki standard mają ograniczony udział w zakupach typowego członka segmentu. | `udzial_plytki_standard <= 0.2` | 87,74 | 39,37 | 2,23 | nie obalił | nie obalił |
| 4 | Płytki premium mają marginalny udział w zakupach typowego członka segmentu. | `udzial_plytki_premium <= 0.05` | 89,92 | 73,31 | 1,23 | nie obalił | obalił |
| 5 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 98,26 | 89,44 | 1,10 | nie obalił | obalił |
| 6 | E-sklep jest zauważalną częścią ścieżki zakupowej tego segmentu. | `udzial_esklepu > 0.05` | 77,69 | 54,55 | 1,42 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S7 78,30%, najwyższe w innym segmencie S9 76,40%: nie obalił.

#### S1: Salonowe zakupy wykonawcze (27 750 członków)

**Opis.** To grupa kupująca głównie w salonach, z największym udziałem chemii budowlanej i klejów oraz płytek standard w wartości zakupów segmentu. Na tle wszystkich członków ma niższy koszyk, niższy udział e-sklepu, rzadziej używa kodów promocji i znacznie częściej ma kartę wykonawcy. Dla Glazurexu to segment do regularnej komunikacji salonowej o produktach powtarzalnych, bo sprzedaż netto i marża na członka są wyższe niż w całej bazie członków z segmentem.

**Jak kupuje.** Segment kupuje dużo częściej niż cała baza członków z segmentem: średnio 14,68 zakupów na członka w oknie wobec 4,49, a mediana liczby zakupów wynosi 15 wobec 3. Pojedynczy koszyk jest niższy: średnia wartość zakupu netto to 292,85 zł, a mediana średniej wartości zakupu członka to 244,36 zł. Zakupy są głównie salonowe, bo 89,15% wartości przypada na salony, a e-sklep ma 10,85% wartości. Kody promocji pojawiają się rzadko, w 4,8% zakupów, a stopa zwrotów wynosi 2,29% i jest niższa niż dla wszystkich członków z segmentem.

**Co wysyłać.**

- E-mail Mailo po zakupie płytek standard: temat „Dobierz kleje i chemię do kolejnego zakupu”, z kierowaniem do salonu; uzasadnienie: chemia i kleje to 41,71% wartości segmentu, płytki standard 34,9%, a salony 89,15% wartości zakupów.
- Cykliczny mailing salonowy dla posiadaczy karty wykonawcy: temat „Produkty do regularnych zakupów w Glazurex Club”, z ofertą chemii, klejów i płytek standard bez kodu jako głównego elementu; uzasadnienie: 65,5% segmentu ma kartę wykonawcy, a tylko 4,8% zakupów ma kod promocji.
- Przypomnienie po dłuższej przerwie od zakupu: temat „Uzupełnij chemię i płytki standard w salonie”, wysyłane przez Mailo z CTA do salonu; uzasadnienie: mediana dni od ostatniego zakupu wynosi 42 dni wobec 159 dla wszystkich członków z segmentem.
- Komunikacja o punktach Club za powtarzalne zakupy: temat „Zbieraj punkty za chemię, kleje i płytki standard”, kanał Mailo; uzasadnienie: segment ma wysoką liczbę zakupów oraz wyższą sprzedaż netto na członka niż cała baza członków z segmentem.

**Czego nie wysyłać.**

- Nie wysyłać kampanii opartych głównie na dużych kodach sezonowych, bo w segmencie tylko 4,8% zakupów ma kod promocji wobec 26,31% dla wszystkich członków z segmentem.
- Nie kierować głównego przekazu na e-sklep, bo e-sklep odpowiada za 10,85% wartości zakupów, a 89,15% wartości pochodzi z salonów.
- Nie robić z płytek premium i mebli głównego tematu kampanii, bo ich udziały w wartości są niskie: 2,74% dla płytek premium i 1,05% dla mebli.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu ma niższą średnią wartość pojedynczego zakupu niż przeciętnie w bazie członków z segmentem. | `aov_netto_pln <= 400.0` | 89,12 | 39,44 | 2,26 | nie obalił | nie obalił |
| 2 | Ostatni zakup typowego członka jest relatywnie niedawny na tle całej bazy członków z segmentem. | `r_dni <= 120` | 72,14 | 37,28 | 1,94 | nie obalił | nie obalił |
| 3 | Zakupy typowego członka są skoncentrowane w salonach, a nie w e-sklepie. | `udzial_esklepu <= 0.25` | 87,42 | 57,38 | 1,52 | nie obalił | nie obalił |
| 4 | Płytki premium mają niski udział w koszyku typowego członka tego segmentu. | `udzial_plytki_premium <= 0.1` | 92,80 | 78,73 | 1,18 | nie obalił | obalił |
| 5 | Typowy członek rzadko korzysta z kodów promocji. | `udzial_transakcji_z_promocja <= 0.1` | 83,37 | 47,08 | 1,77 | nie obalił | nie obalił |
| 6 | Karta wykonawcy jest w tym segmencie dużo częstsza niż w całej bazie członków z segmentem. | `karta_wykonawcy == true` | 65,50 | 1,04 | 62,95 | nie obalił | nie obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S1 81,73%, najwyższe w innym segmencie S6 51,87%: nie obalił.

#### S6: Jednorazowy salonowy koszyk (25 398 członków)

**Opis.** Ta grupa kupuje prawie wyłącznie w salonach, zwykle jednokrotnie w oknie, a w wartości zakupów największy udział mają płytki standard, ceramika sanitarna i armatura. Na tle pozostałych członków ma wyższą średnią wartość jednego zakupu, mniej transakcji, mniejszy udział e-sklepu, kodów promocyjnych i zwrotów oraz dłuższy czas od ostatniego zakupu. Dla Glazurexu to segment do reaktywacji i ofert uzupełniających po zakupie salonowym, bez opierania komunikacji głównie na e-sklepie lub kodach rabatowych.

**Jak kupuje.** Najczęściej kupuje raz w oknie: średnia liczba zakupów na członka to 1.04, a mediana to 1. Średnia wartość jednego zakupu wynosi 1616.1 zł netto, a mediana średniej wartości zakupu członka to 1334.91 zł. 99.81% wartości zakupów przypada na salony, a e-sklep ma tylko 0.19%; 67.02% członków trafiło do Club przez salon. Kody promocji i zwroty prawie nie występują: zakupy z kodem to 0.02% zakupów, a stopa zwrotów wynosi 0.02%.

**Co wysyłać.**

- Mailo po dłuższej przerwie od zakupu: temat „Wróć do salonu Glazurex po uzupełnienia” z zaproszeniem do salonu, bo mediana dni od ostatniego zakupu to 351, a 99.81% wartości zakupów przypada na salony.
- E-mail po zakupie salonowym: temat „Dobierz ceramikę i armaturę do zakupionych płytek” z propozycją wizyty w salonie, bo w wartości zakupów dominują płytki standard, a kolejne duże kategorie to ceramika sanitarna i armatura.
- Kampania uzupełniająca na chemię, kleje i akcesoria: temat „Sprawdź materiały do kompletu” wysłana do osób po jednej transakcji, bo segment kupuje średnio 1.04 razy w oknie, a udziały chemii, klejów i akcesoriów są niższe niż u wszystkich członków.
- Komunikacja Club bez głównego nacisku na kod rabatowy: temat „Oferta w salonie dla członków Club” z punktami i przypomnieniem kategorii, bo tylko 0.02% zakupów w segmencie było z kodem promocji.

**Czego nie wysyłać.**

- Kampanii kierujących wyłącznie do e-sklepu, bo e-sklep odpowiada tylko za 0.19% wartości zakupów w segmencie.
- Komunikacji opartej głównie na kodach WIOSNA20, LATO20 albo BLACK30, bo zakupy z kodem to tylko 0.02% transakcji.
- Ofert dla wykonawców i częstych zakupów hurtowych, bo kartę wykonawcy ma 1.39% członków, a średnia liczba zakupów na członka to 1.04.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi jeden zakup w oknie. | `f_transakcje == 1` | 96,94 | 12,35 | 7,85 | nie obalił | nie obalił |
| 2 | Zakupy tego segmentu są salonowe, a e-sklep prawie nie bierze udziału w wartości koszyka. | `udzial_esklepu == 0.0` | 98,97 | 30,90 | 3,20 | nie obalił | nie obalił |
| 3 | Większość członków tego segmentu nie została pozyskana online. | `pozyskany_online == false` | 75,58 | 56,52 | 1,34 | nie obalił | obalił |
| 4 | Typowy zakup odbywa się bez kodu promocji. | `udzial_transakcji_z_promocja == 0.0` | 99,98 | 41,15 | 2,43 | nie obalił | nie obalił |
| 5 | Zwroty w tym segmencie zwykle nie występują. | `stopa_zwrotow == 0.0` | 99,92 | 72,28 | 1,38 | nie obalił | obalił |
| 6 | Ostatni zakup jest zwykle dalszy w czasie niż u ogółu członków z segmentacją. | `r_dni >= 180.0` | 70,12 | 43,76 | 1,60 | nie obalił | nie obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S6 90,25%, najwyższe w innym segmencie S5 68,07%: nie obalił.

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

#### S5: Salonowe duże koszyki (18 440 członków)

**Opis.** Wartościowo najwięcej kupują płytek standard, a do tego ceramikę sanitarną i armaturę; 95,67% wartości zakupów segmentu przypada na salony. W porównaniu z pozostałymi członkami mają wyższą średnią wartość zakupu i sprzedaż netto na członka, ale mniej transakcji, znacznie mniej zakupów z kodem i niższy udział e-sklepu. Dla Glazurexu to segment większych koszyków salonowych, który warto prowadzić przez kompletowanie zamówienia i reaktywację po dłuższej przerwie, a nie przez komunikację opartą głównie na kodach promocyjnych.

**Jak kupuje.** W oknie zakupowym robi średnio 2,37 zakupu na członka, przy medianie 2 zakupów, ale pojedynczy zakup jest wysoki: średnio 1440,06 zł netto, a mediana średniej wartości zakupu członka to 1239,95 zł. Wartość zakupów pochodzi głównie z salonów: 95,67%, a e-sklep ma tylko 4,33% udziału w wartości segmentu. W koszyku wartościowo dominują płytki standard: 54,25%, dalej ceramika sanitarna 18,43% i armatura 9,90%. Kody promocji pojawiają się tylko w 0,14% zakupów, stopa zwrotów wynosi 0,28%, a mediana dni od ostatniego zakupu to 331.

**Co wysyłać.**

- E-mail reaktywacyjny z tematem „Wróć do salonu po komplet do płytek” wysyłany po dłuższej przerwie od zakupu, bo mediana recency w segmencie wynosi 331 dni, a 95,67% wartości zakupów pochodzi z salonów.
- Mailo z gotowymi zestawami „płytki standard + ceramika sanitarna + armatura” i CTA do sprawdzenia dostępności w salonie, bo te trzy kategorie mają najwyższe udziały w wartości zakupów segmentu.
- Komunikacja o kompletowaniu większego zamówienia w salonie, np. „dobierz ceramikę i armaturę do płytek”, bo średnia wartość zakupu netto to 1440,06 zł wobec 560,73 zł dla wszystkich członków z segmentem.
- Dla osób pozyskanych w salonie: lokalny e-mail z zaproszeniem do salonu i propozycją kolekcji płytek standard, bo 67,90% członków segmentu trafiło do Club przez salon, a płytki standard stanowią 54,25% wartości zakupów.

**Czego nie wysyłać.**

- Nie wysyłać kampanii, w których głównym argumentem jest kod typu WIOSNA20, LATO20 lub BLACK30, bo zakupy z kodem to tylko 0,14% zakupów w tym segmencie.
- Nie wysyłać komunikacji wyłącznie e-sklepowej bez ścieżki do salonu, bo e-sklep odpowiada tylko za 4,33% wartości zakupów segmentu.
- Nie kierować standardowo komunikatów dla wykonawców, bo kartę wykonawcy ma tylko 1,84% członków segmentu.

**Twierdzenia i ich sprawdziany.**

| # | Twierdzenie | Warunek | W segmencie, % | Poza segmentem, % | Iloraz | Spr. 3 | Spr. 4 |
|---|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje większość wartościowo poza e-sklepem. | `udzial_esklepu <= 0.5` | 98,66 | 68,93 | 1,43 | nie obalił | obalił |
| 2 | Typowy członek segmentu ma istotny udział płytek standard w wartości zakupów. | `udzial_plytki_standard >= 0.3` | 85,81 | 40,36 | 2,13 | nie obalił | nie obalił |
| 3 | Typowy członek segmentu robi niewiele zakupów w oknie, najczęściej około dwóch. | `f_transakcje <= 2` | 71,42 | 45,08 | 1,58 | nie obalił | nie obalił |
| 4 | Typowy członek segmentu ma wysoką średnią wartość pojedynczego zakupu. | `aov_netto_pln >= 1000.0` | 63,56 | 25,70 | 2,47 | nie obalił | nie obalił |
| 5 | Typowy członek segmentu nie korzysta z kodów promocji przy zakupach. | `udzial_transakcji_z_promocja == 0.0` | 99,72 | 43,27 | 2,30 | nie obalił | nie obalił |
| 6 | Typowy członek segmentu trafił do Club przez salon. | `kanal_pozyskania == 'salon'` | 67,90 | 47,74 | 1,42 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S5 81,18%, najwyższe w innym segmencie S6 84,40%: obalił.

#### S2: Salonowe koszyki premium (16 181 członków)

**Opis.** Grupa kupuje głównie płytki premium, zwykle w salonach, a uzupełnia koszyk ceramiką sanitarną, armaturą i czasem meblami. Na tle wszystkich członków ma wyższą średnią wartość zakupu i wyższy udział marży, niższy udział e-sklepu, mniej zakupów z kodem promocji oraz bardzo mały udział kart wykonawcy. Dla Glazurexu to segment wysokiej wartości w pojedynczym koszyku, który warto prowadzić przez salony i komunikację wokół kompletnych zestawów do płytek premium.

**Jak kupuje.** Kupuje rzadziej niż średnia baza, bo średnio 2.99 razy w oknie, ale pojedynczy zakup jest dużo większy: średnio 2270.00 zł netto. 93.6% wartości zakupów przypada na salony, a tylko 6.4% na e-sklep. Kody promocji pojawiają się rzadziej niż w całej bazie: w 12.27% zakupów wobec 26.31% u wszystkich członków. Stopa zwrotów jest niska i wynosi 3.07%.

**Co wysyłać.**

- E-mail Mailo po zakupie płytek premium w salonie: propozycja dobrania ceramiki sanitarnej, armatury i mebli do tej samej kompletacji, bo płytki premium mają 55.49% wartości segmentu, a ceramika sanitarna, armatura i meble razem odpowiadają za istotną część koszyka.
- Zaproszenie z Mailo do najbliższego salonu, gdy od ostatniego zakupu mija około 160 dni: przegląd kolekcji płytek premium i produktów uzupełniających, bo mediana recency to 162 dni, a 93.6% wartości zakupów odbywa się w salonach.
- E-mail z linkiem do e-sklepu jako kanału domówienia uzupełnień po zakupie salonowym, bez opierania przekazu głównie na kodzie rabatowym, bo e-sklep ma tylko 6.4% wartości zakupów, a zakupy z kodem to 12.27% zakupów segmentu.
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
| 4 | Typowy członek segmentu ma wysoki udział marży w wartości zakupów. | `udzial_marzy >= 0.35` | 87,73 | 9,89 | 8,87 | nie obalił | nie obalił |
| 5 | U typowego członka segmentu kody promocyjne obejmują najwyżej około jedną trzecią zakupów. | `udzial_transakcji_z_promocja <= 0.34` | 87,57 | 61,17 | 1,43 | nie obalił | obalił |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,74 | 89,85 | 1,11 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S2 84,25%, najwyższe w innym segmencie S6 62,83%: nie obalił.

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

**Opis.** Ta grupa kupuje głównie płytki standard oraz elementy łazienki, najczęściej w salonach, a część wartości zakupów przechodzi też przez e-sklep. Od pozostałych członków różni się pełną stopą zwrotów, bardzo niską liczbą zakupów i dłuższym czasem od ostatniego zakupu. Dla Glazurexu to segment do odzyskania po zwrocie, bo sprzedaż netto po zwrotach spada tu do zera mimo wcześniejszego koszyka z płytkami i wyposażeniem łazienki.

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
| 4 | Typowy członek ma zakup sprzed dłuższego czasu niż większość bazy z segmentem. | `r_dni >= 250` | 61,08 | 36,56 | 1,67 | nie obalił | nie obalił |
| 5 | U typowego członka chemia budowlana i kleje mają niski udział w wartości zakupów. | `udzial_chemia_kleje <= 0.1` | 82,83 | 70,15 | 1,18 | nie obalił | obalił |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 99,73 | 90,42 | 1,10 | nie obalił | obalił |

Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S0 88,59%, najwyższe w innym segmencie S6 56,53%: nie obalił.

### Tabela 4. Liczby w tekstach kart bez źródła w danych wejściowych (sprawdzian 6)

| Segment | Pole | Liczba | Tekst |
|---|---|---|---|
| S9 | co_wysylac | 120 | Kampanię około 100-120 dni po ostatnim zakupie z krótką ofertą online, bo mediana dni od ostatniego zakupu wynosi 118, a zakupy są głównie w e-sklepie. |
| S2 | co_wysylac | 160 | Zaproszenie z Mailo do najbliższego salonu, gdy od ostatniego zakupu mija około 160 dni: przegląd kolekcji płytek premium i produktów uzupełniających, bo mediana recency to 162 dni, a 93.6% wartości zakupów odbywa się w salonach. |
| S4 | co_wysylac | 250 | Mailo po około 250 dniach od ostatniego zakupu: temat reaktywacyjny z linkiem do e-sklepu i zestawami z płytek standard, armatury i ceramiki sanitarnej, bo mediana dni od ostatniego zakupu to 252, a 99.11% wartości zakupów jest online. |

### Tabela 5. Średnie pokrycie twierdzeń karty w każdym segmencie, % (sprawdzian 5)

| Karta \ segment | S9 | S7 | S1 | S6 | S8 | S5 | S2 | S4 | S3 | S0 |
|---|---|---|---|---|---|---|---|---|---|---|
| S9 | **87,8** | 50,0 | 40,7 | 36,3 | 51,2 | 35,4 | 23,0 | 71,3 | 56,2 | 62,5 |
| S7 | 76,4 | **78,3** | 37,3 | 36,6 | 36,5 | 37,9 | 40,2 | 64,3 | 36,8 | 54,9 |
| S1 | 39,7 | 49,0 | **81,7** | 51,9 | 36,5 | 50,4 | 34,1 | 49,3 | 35,2 | 45,9 |
| S6 | 19,3 | 39,5 | 44,5 | **90,3** | 49,7 | 68,1 | 54,7 | 63,0 | 63,8 | 54,6 |
| S8 | 31,3 | 29,7 | 33,5 | 70,6 | **73,7** | 61,3 | 39,8 | 45,3 | 82,7 | 43,0 |
| S5 | 13,7 | 35,2 | 48,9 | 84,4 | 59,2 | **81,2** | 60,1 | 47,4 | 63,0 | 55,1 |
| S2 | 20,2 | 43,7 | 36,0 | 62,8 | 43,8 | 59,5 | **84,3** | 36,6 | 43,6 | 44,4 |
| S4 | 50,9 | 47,1 | 41,6 | 67,1 | 43,6 | 61,9 | 50,3 | **91,8** | 49,4 | 60,4 |
| S3 | 36,2 | 36,8 | 25,1 | 75,0 | 64,7 | 65,0 | 45,5 | 53,0 | **88,2** | 50,5 |
| S0 | 34,6 | 35,1 | 9,3 | 56,5 | 35,6 | 39,7 | 40,6 | 49,1 | 49,3 | **88,6** |
