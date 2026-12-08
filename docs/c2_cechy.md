# C2: Cechy zdarzeń ryzyka: co wiadomo o zdarzeniu w chwili decyzji

Data raportu: 2026-12-08 · Wersja: tabela `cechy_zdarzen` (zapytania `api/api/ai/fraud_model/cechy/*.sql`, opis
każdej cechy w `api/api/ai/fraud_model/cechy/katalog.yaml`). To cechy dla pierwszego modelu nadużyć, a nie nowa
wersja, więc nie ma wiersza w `evals/porownanie.md` ani przebiegu w MLflow · Stan danych: eksport z 2026-09-30

## Wnioski

Tabela `cechy_zdarzen` daje każdemu z 1 304 030 zdarzeń ryzyka od 2024-01-01 osiemnaście cech: pola samego zdarzenia
(typ, kwota, metoda płatności, godzina), prędkość na urządzeniu i koncie, odstępstwo od historii konta i trzy cechy
typów nadużyć, każdą opisaną jednym zdaniem w `katalog.yaml` (tabela 2). Cechy nie zaglądają w przyszłość ani
w decyzje: przeliczone na danych obciętych w czterech chwilach, na danych z wyczyszczonymi decyzjami reguł
i analityków, statusami i etykietami (z 5 634 próbami z kodem 59 zamienionymi na przyjęte) i niezależnie w pandas
dla 4 000 zdarzeń dają 0 różnic (S2-S4 nie obaliły), a warunki reguł R01, R05, R06 i R12 odtwarzają z czułością 100%
i precyzją co najmniej 99,77%, przy czym 19 rozbieżności to zwroty i zamówienia płacone inaczej niż kartą (S5 nie
obalił, tabela 8). Zwykłe zdarzenie jest spokojne: najczęstsza odstająca wartość zamówienia to odmowa banku na tym
samym urządzeniu w ostatniej godzinie (2,788% zamówień), a nowe urządzenie konta ma 3,644%, zmianę adresu na paczkomat
1,586%, co najmniej dwie karty w 24 h 0,828% i co najmniej trzy odmowy 0,071% zamówień (tabela 6). Dwa sprawdziany
obaliły założenia: historia kont na początku 2024 roku jest wyraźnie krótsza niż rok później (bez wcześniejszej
aktywności 56,19% wobec 40,84% zamówień i 97,27% wobec 55,80% operacji punktowych, S7, tabela 10), a w godzinach
zmiany czasu 20 zdarzeń ma inny wiersz z tej samej godziny (S6), choć dopisany sprawdzian pokazał, że to tylko ich
własne próby płatności, więc żadna cecha się nie zmienia (S6b nie obalił). Dla Glazurexu znaczy to, że zespół ryzyka
może uczyć model „zwykłego zdarzenia” na cechach, które da się policzyć w chwili decyzji, ale musi wybrać początek
okresu uczenia tak, by brak historii z 2023 roku i sprzed startu programu punktowego nie udawał „nowych kont”
(pytanie w odpowiedzi, a nie wniosek).

## Tabele

**Jak liczymy.**

- **Chwila zdarzenia** to `ryzyko_zdarzenia.data_czas_utc` przeliczone na czas lokalny Europe/Warsaw, bo reszta bazy
  jest w czasie lokalnym. Każda cecha bierze tylko wiersze z czasem wcześniejszym niż ta chwila. Okno „w ciągu 24 h
  przed zdarzeniem” to przedział od chwili minus 24 h (włącznie) do chwili zdarzenia (bez niej), w czasie zegarowym,
  więc w dniach zmiany czasu obejmuje 23 albo 25 godzin rzeczywistych.
- **Konto zdarzenia** to konto e-sklepu przy zamówieniu i zwrocie, a członek Glazurex Club przy operacji punktowej.
  `ryzyko_zdarzenia.id_konta` przy operacji punktowej to dzisiejsze konto e-sklepu członka: 16 800 z 316 574 takich
  operacji wskazuje konto założone po dniu operacji i bez żadnego wcześniejszego zamówienia (tabela 3a), więc ta
  kolumna przemycałaby przyszłość. Historia konta e-sklepu to jego zamówienia i zwroty, historia członka to jego
  operacje punktowe (bez korekt, które nie są zdarzeniami).
- **Historia sięga przed 2024.** Zdarzeń ryzyka sprzed 2024 roku nie ma, więc historię kont e-sklepu uzupełniamy
  zamówieniami i zwrotami e-sklepu z 2023 roku. Zwrot z 2023 roku ma tylko dzień zgłoszenia (liczymy go od północy)
  i nie ma urządzenia. Operacje punktowe zaczynają się 2024-01-01, więc historia członka też.
- **Bez decyzji o zdarzeniu.** Zapytania nie czytają trafionych reguł, decyzji reguł i analityków, etykiet, statusu
  zamówienia, konta ani członka, salda punktów ani danych przyjęcia zwrotu. Bramka zapisuje blokadę reguł jako próbę
  płatności odrzuconą z kodem 59: taka próba jest w każdym z 5 634 zablokowanych zamówień z próbami płatności i w żadnym
  innym, a żadne zablokowane zamówienie nie ma próby przyjętej (tabela 3b). Dlatego odmowy banku liczymy bez kodu 59,
  a karty z każdej próby, także zablokowanej, bo numer karty podaje klient, zanim reguły cokolwiek zdecydują.
- **Próby płatności** poprzedzają zapis swojego zamówienia, a urządzenie i konto znamy tylko z zamówienia. Liczymy
  więc próby za zamówienia złożone przed zdarzeniem i za samo zamówienie zdarzenia, a pomijamy próby za zamówienia
  złożone później. Ta ostrożność nie zmienia liczby odmów żadnego zdarzenia, a pomija próbę z kartą w 5 zdarzeniach
  (tabela 3d).
- **Polecenia.** Zamówienie weryfikujące polecenie przychodzi zwykle po poleceniu: w 2025 roku tylko 318 z 25 253
  poleceń miało weryfikację przed samym poleceniem (tabela 3c). „To polecenie nie ma zamówienia weryfikującego” jest
  więc w chwili polecenia prawdą prawie zawsze i nic nie mówi. Znane jest co innego: ile wcześniejszych poleceń członka
  nadal nie ma weryfikacji, choć powinna była już przyjść. W 2025 roku weryfikacja przychodziła najpóźniej po
  45,63 dnia, więc liczymy polecenia złożone co najmniej 46 dni przed zdarzeniem. Próg opiera się na 2025 roku, czyli
  na okresie przed testowym Q1 2026; najdłuższe oczekiwanie w 2026 roku (45,76 dnia, widziałem je w tym samym
  zapytaniu) też mieści się w 46 dniach.
- **Wiek konta** liczymy od daty założenia z kartoteki. Gdy kartoteka podaje datę późniejszą niż pierwsza aktywność
  konta (36 zamówień i 30 zwrotów kont założonych „po” zamówieniu, 15 operacji członków zarejestrowanych „po”
  operacji, tabela 3d), liczymy od dnia tej aktywności, bo późniejszej daty w chwili zdarzenia jeszcze nie było.
- **Dwie kolumny spoza polecenia.** `rodzaj_zdarzenia` rozbija operację punktową na wymianę, polecenie i opinię, bo
  bez tego mediana kwot konta mieszałaby opinie (zawsze 10 zł), polecenia (zawsze 50 zł) i wymiany (mediana 33 zł,
  tabela 4). `wczesniejsze_zdarzenia_konta` mówi, ile historii stoi za cechami odstępstwa; bez niej puste
  `nowe_urzadzenie_konta` i `kwota_do_mediany_konta` byłyby nieczytelne.
- **Cechy puste** (NULL) to cechy bez sensu dla danego zdarzenia, np. cechy urządzenia przy operacji w salonie bez
  urządzenia albo karty przy operacji punktowej. Kiedy która cecha jest pusta, mówi kolumna „Pusta, gdy” w tabeli 2,
  a S1 sprawdza to na całej tabeli.

Tabele 1 i 3-11 generuje `api/api/ai/fraud_model/evals/c2_cechy.py` (plik `tabele_c2_cechy.md` obok skryptu), tabelę 2
z `katalog.yaml`. Hipotezy i progi S1-S7 zapisałem w opisie skryptu przed jego pierwszym uruchomieniem. S6b dopisałem
po wyniku S6, znając już ten wynik.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Tabela ma jeden wiersz na każde zdarzenie od 2024-01-01, a cechy są puste dokładnie wtedy, kiedy mówi katalog, i mieszczą się w zakresie | liczba wierszy i kluczy wobec `ryzyko_zdarzenia`; 19 reguł pustości i zakresu (tabela 11) | inna liczba wierszy albo choć jedno naruszenie | 1 304 030 wierszy i 1 304 030 kluczy na 1 304 030 zdarzeń; 0 naruszeń | nie obalił |
| S2 | Żadna cecha nie korzysta z danych późniejszych niż zdarzenie | cechy policzone od nowa na danych obciętych w chwili C wobec tabeli, dla zdarzeń sprzed C; 4 chwile C (tabela 7) | inna liczba zdarzeń albo choć jedna różna wartość | 2024-03-15 18:00: 69 100 zdarzeń, 0 różnic; 2025-05-15 12:00: 540 375 zdarzeń, 0 różnic; 2026-01-01 00:00: 872 936 zdarzeń, 0 różnic; 2026-09-30 12:00: 1 302 736 zdarzeń, 0 różnic | nie obalił |
| S3 | Żadna cecha nie korzysta z decyzji o zdarzeniu ani z tego, co wiadomo dopiero po nim | cechy policzone od nowa po wyczyszczeniu decyzji reguł i analityków, statusów, etykiet i danych przyjęcia zwrotu oraz po zamianie prób z kodem 59 na próby przyjęte; nazwy tych kolumn w zapytaniach poza komentarzami | choć jedna różna wartość albo choć jedno użycie nazwy | 1 304 030 z 1 304 030 zdarzeń sparowanych, 0 różnic (5 634 prób z kodem 59 zamienionych); 0 użyć nazw | nie obalił |
| S4 | Zapytania liczą cechy tak, jak opisuje je katalog | niezależne przeliczenie w pandas, zdarzenie po zdarzeniu, dla losowej próby (ziarno 0) | choć jedna różna wartość | 4 000 zdarzeń (1 000 każdego typu i 1 000 z puli 41 960 z rzadką wartością), 0 różnic | nie obalił |
| S5 R01 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 99,85% | nie obalił |
| S5 R05 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 100,00% | nie obalił |
| S5 R06 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 99,77% | nie obalił |
| S5 R12 | Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło) | zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8) | czułość albo precyzja poniżej 95% | czułość 100,00%, precyzja 100,00% | nie obalił |
| S6 | Liczenie w czasie lokalnym nie zmienia kolejności zdarzeń w żadnej cesze | zdarzenia z godziny zmiany czasu, które mają w tej samej godzinie inny wiersz z tego samego urządzenia albo konta (tabela 9) | choć jedno takie zdarzenie | 20 z 25 zdarzeń z godzin zmiany czasu | obalił |
| S6b | W zdarzeniach z S6 czas lokalny nie zmienia żadnej cechy, bo jedyne wiersze z tej samej godziny to próby płatności za samo zamówienie (dopisany po wyniku S6) | pary z S6: czy wiersz to próba za samo zamówienie i czy w czasie lokalnym jest przed zamówieniem (tabela 9) | choć jedna inna para albo próba nie przed zamówieniem | 21 par; 0 innych niż próba za samo zamówienie; 0 prób nie przed zamówieniem | nie obalił |
| S7 zamówienie | Historia kont na początku 2024 jest tak samo pełna jak rok później | odsetek zdarzeń bez wcześniejszej aktywności konta w styczniu 2024 wobec stycznia 2025 (tabela 10) | różnica ponad 5 punktów procentowych | 56,19% wobec 40,84% (różnica 15,35 pp) | obalił |
| S7 operacja punktowa | Historia kont na początku 2024 jest tak samo pełna jak rok później | odsetek zdarzeń bez wcześniejszej aktywności konta w styczniu 2024 wobec stycznia 2025 (tabela 10) | różnica ponad 5 punktów procentowych | 97,27% wobec 55,80% (różnica 41,47 pp) | obalił |

### Tabela 2. Kolumny tabeli `cechy_zdarzen` (z `katalog.yaml`)

| Kolumna | Grupa | Co znaczy | Pusta, gdy |
|---|---|---|---|
| `id_zdarzenia` | klucz | Numer zdarzenia z `ryzyko_zdarzenia`. | nigdy |
| `czas_lokalny` | klucz | Chwila zdarzenia w czasie lokalnym Europe/Warsaw, przeliczona z `data_czas_utc`; każda cecha liczy tylko dane sprzed tej chwili. | nigdy |
| `typ_zdarzenia` | zdarzenie | Typ zdarzenia z `ryzyko_zdarzenia`, czyli zamówienie e-sklepu (`zamowienie`), zwrot e-sklepu (`zwrot`) albo operacja punktowa Club (`punkty`). | nigdy |
| `rodzaj_zdarzenia` | zdarzenie | Typ zdarzenia z operacją punktową rozbitą według `club_punkty_operacje.typ` na wymianę, polecenie i opinię, bo te trzy operacje mają zupełnie inne kwoty. | nigdy |
| `kwota_pln` | zdarzenie | Kwota zdarzenia w złotych, czyli wartość brutto zamówienia albo zwrotu, a przy operacji punktowej wartość punktów po 0,05 zł za punkt. | nigdy |
| `metoda_platnosci` | zdarzenie | Metoda płatności zamówienia (karta, blik, przelew, raty, pobranie). | zdarzenie nie jest zamówieniem |
| `godzina_lokalna` | zdarzenie | Godzina zdarzenia w czasie lokalnym, od 0 do 23. | nigdy |
| `zamowienia_urzadzenia_1h` | predkosc | Ile zamówień złożono z tego samego urządzenia w ciągu godziny przed zdarzeniem, bez samego zdarzenia. | zdarzenie nie ma urządzenia |
| `zamowienia_urzadzenia_24h` | predkosc | Ile zamówień złożono z tego samego urządzenia w ciągu 24 h przed zdarzeniem, bez samego zdarzenia. | zdarzenie nie ma urządzenia |
| `konta_urzadzenia_7d` | predkosc | Ile różnych kont e-sklepu złożyło z tego urządzenia zamówienie albo zwrot w ciągu 7 dni przed zdarzeniem, licząc też konto samego zdarzenia, jeśli to zamówienie albo zwrot. | zdarzenie nie ma urządzenia |
| `karty_konta_24h` | predkosc | Ile różnych kart płatniczych pojawiło się w próbach płatności za zamówienia konta e-sklepu w ciągu 24 h przed zdarzeniem, z próbami za samo zamówienie i z próbami zablokowanymi, bo kartę podaje klient, a nie reguły. | zdarzenie jest operacją punktową |
| `odmowy_urzadzenia_60min` | predkosc | Ile prób płatności za zamówienia z tego urządzenia bank odrzucił w ciągu 60 minut przed zdarzeniem, z próbami za samo zamówienie, ale bez kodu 59, którym bramka zapisuje blokadę reguł. | zdarzenie nie ma urządzenia |
| `wiek_konta_dni` | historia_konta | Ile dni minęło od założenia konta zdarzenia (konta e-sklepu albo rejestracji w Club) do dnia zdarzenia, a gdy kartoteka podaje datę późniejszą niż pierwsza aktywność konta, to od dnia tej aktywności. | nigdy |
| `wczesniejsze_zdarzenia_konta` | historia_konta | Ile aktywności miało konto zdarzenia przed tym zdarzeniem, czyli zamówień i zwrotów konta e-sklepu albo operacji punktowych członka Club. | nigdy |
| `kwota_do_mediany_konta` | historia_konta | Kwota zdarzenia podzielona przez medianę kwot wcześniejszych zdarzeń tego samego rodzaju na koncie zdarzenia (1 to kwota typowa dla konta, 5 to pięć razy więcej niż zwykle). | konto nie ma wcześniejszych zdarzeń tego samego rodzaju |
| `nowe_urzadzenie_konta` | historia_konta | Czy konto zdarzenia ma wcześniejszą aktywność, ale żadnej z tego urządzenia. | zdarzenie nie ma urządzenia albo konto nie ma wcześniejszej aktywności |
| `zmiana_adresu_na_paczkomat` | historia_konta | Czy zamówienie idzie do paczkomatu, do którego konto wcześniej nie wysyłało, choć miało już wcześniejsze dostawy. | zdarzenie nie jest zamówieniem albo konto nie ma wcześniejszych zamówień z adresem dostawy |
| `zwroty_konta_90d` | typ | Ile zwrotów zgłosiło konto e-sklepu w ciągu 90 dni przed zdarzeniem. | zdarzenie jest operacją punktową |
| `polecenia_czlonka_bez_weryfikacji` | typ | Ile poleceń członka Club złożonych co najmniej 46 dni przed zdarzeniem nie miało do chwili zdarzenia zamówienia weryfikującego, choć w 2025 roku weryfikacja przychodziła najpóźniej po 45,63 dnia. | zdarzenie nie ma członka Club |
| `wymiany_punktow_czlonka_24h` | typ | Ile wymian punktów zrobił członek Club w ciągu 24 h przed zdarzeniem. | zdarzenie nie ma członka Club |

### Tabela 3a. Operacje punktowe a konto e-sklepu w `ryzyko_zdarzenia.id_konta`

| Operacje punktowe z `id_konta` | Konto założone po dniu operacji | W tym konto bez zamówienia przed operacją |
|---|---|---|
| 316 574 | 16 800 | 16 800 |

### Tabela 3b. Próby płatności z kodem 59 według decyzji reguł

| Decyzja reguł | Zamówienia z próbami płatności | Z próbą z kodem 59 | Z próbą przyjętą (`ok`) |
|---|---|---|---|
| blokada | 5 634 | 5 634 | 0 |
| kolejka | 56 676 | 0 | 56 676 |
| przepusc | 681 613 | 0 | 681 613 |

### Tabela 3c. Polecenia i ich transakcje weryfikujące według roku polecenia

| Rok | Polecenia | Z transakcją weryfikującą | Weryfikacja po poleceniu | Weryfikacja przed poleceniem | Najdłuższe oczekiwanie (dni) |
|---|---|---|---|---|---|
| 2025 | 25 253 | 23 211 | 22 893 | 318 | 45,63 |
| 2026 | 29 408 | 27 083 | 26 528 | 555 | 45,76 |

### Tabela 3d. Ile zdarzeń dotyczą dwie ostrożne decyzje

| Decyzja | Zdarzenia, których dotyczy |
|---|---|
| próby płatności za zamówienia złożone po zdarzeniu pomijamy: zdarzenia, którym przybyłaby odmowa | 0 |
| to samo: zdarzenia z pominiętą próbą z kartą | 5 |
| wiek konta od pierwszej aktywności: zamówienia konta założonego w kartotece po dniu zamówienia | 36 |
| to samo: zwroty | 30 |
| to samo: operacje punktowe członka zarejestrowanego po dniu operacji | 15 |

### Tabela 4. Zdarzenia w tabeli według rodzaju i metody płatności

| Typ zdarzenia | Rodzaj zdarzenia | Zdarzenia | Kwota (zł): najmniej | mediana | najwięcej |
|---|---|---|---|---|---|
| operacja punktowa | opinia | 101 077 | 10,00 | 10,00 | 10,00 |
| operacja punktowa | polecenie | 54 661 | 50,00 | 50,00 | 50,00 |
| operacja punktowa | wymiana | 253 180 | 1,50 | 33,00 | 1 399,00 |
| zamówienie | zamowienie | 795 222 | 5,97 | 174,27 | 33 039,60 |
| zwrot | zwrot | 99 890 | 3,68 | 161,47 | 20 923,44 |

| Metoda płatności zamówienia | Zamówienia |
|---|---|
| blik | 289 551 |
| karta | 243 740 |
| pobranie | 51 299 |
| przelew | 199 932 |
| raty | 10 700 |

### Tabela 5. Rozkład cech według typu zdarzenia

Liczby to mediana, 90. percentyl, 99. percentyl i największa wartość wśród niepustych wartości; „puste” to odsetek
zdarzeń danego typu z pustą cechą, a przy cechach tak/nie podajemy odsetek „tak” wśród niepustych. Zwrot zawsze
pochodzi z urządzenia, którego konto już używało (nowe urządzenie: 0,00%), więc dla zwrotów ta cecha nic nie mówi.

| Cecha | zamówienie: mediana / 90. perc. / 99. perc. / najwięcej | zwrot: mediana / 90. perc. / 99. perc. / najwięcej | operacja punktowa: mediana / 90. perc. / 99. perc. / najwięcej |
|---|---|---|---|
| `kwota_pln` | 174,27 / 625,85 / 2 349,05 / 33 039,60 | 161,47 / 534,51 / 1 861,41 / 20 923,44 | 28,00 / 77,50 / 404,50 / 1 399,00 |
| `godzina_lokalna` | 16 / 21 / 23 / 23 | 14 / 19 / 21 / 23 | 15 / 20 / 23 / 23 |
| `zamowienia_urzadzenia_1h` | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1; puste 42,89% |
| `zamowienia_urzadzenia_24h` | 0 / 0 / 0 / 2 | 0 / 0 / 0 / 2 | 0 / 0 / 0 / 2; puste 42,89% |
| `konta_urzadzenia_7d` | 1 / 1 / 1 / 4 | 1 / 1 / 1 / 3 | 0 / 0 / 1 / 2; puste 42,89% |
| `karty_konta_24h` | 0 / 1 / 1 / 3 | 0 / 0 / 0 / 2 | pusta |
| `odmowy_urzadzenia_60min` | 0 / 0 / 1 / 4 | 0 / 0 / 0 / 1 | 0 / 0 / 0 / 1; puste 42,89% |
| `wiek_konta_dni` | 507 / 1 248 / 2 060 / 3 858 | 577 / 1 269 / 2 038 / 3 814 | 1 896 / 4 425 / 5 845 / 6 798 |
| `wczesniejsze_zdarzenia_konta` | 1 / 7 / 13 / 204 | 3 / 9 / 15 / 203 | 1 / 4 / 79 / 163 |
| `kwota_do_mediany_konta` | 1,01 / 3,43 / 20,74 / 498,31; puste 38,46% | 1,02 / 3,32 / 11,86 / 569,82; puste 67,25% | 1,00 / 3,33 / 16,35 / 132,00; puste 60,81% |
| `nowe_urzadzenie_konta` | tak: 5,92%; puste 38,46% | tak: 0,00% | tak: 15,85%; puste 63,37% |
| `zmiana_adresu_na_paczkomat` | tak: 2,64%; puste 39,81% | pusta | pusta |
| `zwroty_konta_90d` | 0 / 0 / 1 / 5 | 0 / 0 / 1 / 5 | pusta |
| `polecenia_czlonka_bez_weryfikacji` | 0 / 0 / 0 / 4; puste 44,63% | 0 / 0 / 0 / 3; puste 30,89% | 0 / 0 / 0 / 4 |
| `wymiany_punktow_czlonka_24h` | 0 / 0 / 0 / 2; puste 44,63% | 0 / 0 / 0 / 1; puste 30,89% | 0 / 0 / 0 / 2 |

### Tabela 6. Jak rzadkie są wartości odbiegające od zwykłego zdarzenia

Odsetek liczony od wszystkich zdarzeń danego typu; „–” znaczy, że cecha jest dla tego typu zawsze pusta. Progi
„5 razy” i „7 dni” (z R01) tylko opisują rozkład, a nie proponują nowych reguł. To opis danych, a nie wniosek
o nadużyciach: tabela nie patrzy na etykiety.

| Wartość cechy | zamówienie: zdarzenia (% typu) | zwrot: zdarzenia (% typu) | operacja punktowa: zdarzenia (% typu) |
|---|---|---|---|
| zamówienie z tego urządzenia w ostatniej godzinie | 141 (0,018%) | 20 (0,020%) | 109 (0,027%) |
| co najmniej 2 zamówienia z urządzenia w 24 h | 9 (0,001%) | 2 (0,002%) | 7 (0,002%) |
| co najmniej 2 konta e-sklepu na urządzeniu w 7 dniach | 725 (0,091%) | 107 (0,107%) | 23 (0,006%) |
| co najmniej 2 karty na koncie w 24 h | 6 586 (0,828%) | 1 (0,001%) | – |
| odmowa banku z urządzenia w 60 min | 22 171 (2,788%) | 1 (0,001%) | 3 (0,001%) |
| co najmniej 3 odmowy banku z urządzenia w 60 min | 562 (0,071%) | 0 (0,000%) | 0 (0,000%) |
| konto młodsze niż 7 dni | 103 515 (13,017%) | 989 (0,990%) | 90 (0,022%) |
| konto bez wcześniejszej aktywności | 305 857 (38,462%) | 0 (0,000%) | 175 740 (42,977%) |
| kwota co najmniej 5 razy wyższa niż mediana konta | 29 322 (3,687%) | 1 590 (1,592%) | 10 759 (2,631%) |
| nowe urządzenie konta | 28 981 (3,644%) | 0 (0,000%) | 23 741 (5,806%) |
| zmiana adresu na paczkomat | 12 613 (1,586%) | – | – |
| zwrot konta w 90 dniach | 31 619 (3,976%) | 6 451 (6,458%) | – |
| polecenie członka bez weryfikacji | 2 099 (0,264%) | 282 (0,282%) | 2 755 (0,674%) |
| wymiana punktów członka w 24 h | 669 (0,084%) | 120 (0,120%) | 623 (0,152%) |

### Tabela 7. Obcięcie danych w chwili C (S2)

| Chwila C (czas lokalny) | Zdarzenia sprzed C w kopii | W tabeli | Sparowane | Z nich w 24 h przed C | Różne wartości |
|---|---|---|---|---|---|
| 2024-03-15 18:00 | 69 100 | 69 100 | 69 100 | 1 175 | 0 |
| 2025-05-15 12:00 | 540 375 | 540 375 | 540 375 | 1 649 | 0 |
| 2026-01-01 00:00 | 872 936 | 872 936 | 872 936 | 1 019 | 0 |
| 2026-09-30 12:00 | 1 302 736 | 1 302 736 | 1 302 736 | 1 541 | 0 |

### Tabela 8. Reguły RULES-22 wobec cech (S5)

Czułość to część trafień reguły, które spełniają warunek na cechach, a precyzja to część zdarzeń spełniających
warunek, które reguła trafiła. Wszystkie 19 zdarzeń spełniających warunek bez trafienia to zwroty (R01: 4, R06: 1)
albo zamówienia płacone inaczej niż kartą (R06: 14). Wygląda to tak, jakby bramka sprawdzała R01 tylko przy
zamówieniach, a R06 tylko przy płatności kartą; dokument RULES-22 tego nie mówi, więc to niesprawdzone.

| Reguła | Warunek na cechach | Trafienia reguły | Spełnia warunek | Jedno i drugie | Czułość | Precyzja | Spełnia warunek bez trafienia: typ i metoda płatności |
|---|---|---|---|---|---|---|---|
| R01 | `c.kwota_pln > 2000 AND c.wiek_konta_dni < 7` | 2 733 | 2 737 | 2 733 | 100,00% | 99,85% | zwrot -: 4 |
| R05 | `c.odmowy_urzadzenia_60min >= 3` | 562 | 562 | 562 | 100,00% | 100,00% | – |
| R06 | `c.karty_konta_24h >= 2` | 6 572 | 6 587 | 6 572 | 100,00% | 99,77% | zamówienie blik: 5; zamówienie pobranie: 1; zamówienie przelew: 7; zamówienie raty: 1; zwrot -: 1 |
| R12 | `c.metoda_platnosci = 'raty' AND c.wiek_konta_dni < 30 AND c.kwota_pln > 3000` | 142 | 142 | 142 | 100,00% | 100,00% | – |

### Tabela 9. Zdarzenia z godzin zmiany czasu (S6 i S6b)

Godzina to 02:00-02:59 czasu lokalnego w dniu zmiany na czas zimowy (zdarza się dwa razy) i 02:00-03:00 w dniu
zmiany na letni (bramka zapisała zdarzenia z godziny, której nie ma, jako 03:00). Para to zdarzenie i inny wiersz
dziennika albo próba płatności z tej samej godziny, z tego samego urządzenia albo konta.

| Dzień | Zmiana na czas | Zdarzenia w godzinie | Z innym wierszem w tej godzinie | Pary | Pary inne niż próba za samo zamówienie | Próby za samo zamówienie nie przed zamówieniem |
|---|---|---|---|---|---|---|
| 2024-10-27 | zimowy | 6 | 5 | 5 | 0 | 0 |
| 2025-10-26 | zimowy | 5 | 3 | 3 | 0 | 0 |
| 2024-03-31 | letni | 6 | 6 | 7 | 0 | 0 |
| 2025-03-30 | letni | 0 | 0 | 0 | 0 | 0 |
| 2026-03-29 | letni | 8 | 6 | 6 | 0 | 0 |

### Tabela 10. Zdarzenia bez wcześniejszej aktywności konta w miesiącach (S7)

Sprawdzian porównuje tylko styczeń 2024 ze styczniem 2025; pozostałe miesiące są tłem. Odsetek zdarzeń bez historii
spada przez cały okres, dla operacji punktowych z 97,27% do 25,86% we wrześniu 2026. Z tych danych nie da się
oddzielić krótkiej historii od zmiany składu klientów, więc nie wskazuję miesiąca, od którego historia jest
„pełna”. Zwrot zawsze ma wcześniejsze zamówienie swojego konta, stąd 0,00%.

| Miesiąc | Zamówienia bez historii (%) | Zwroty bez historii (%) | Operacje punktowe bez historii (%) |
|---|---|---|---|
| 2024-01 | 56,19 | 0,00 | 97,27 |
| 2024-02 | 53,65 | 0,00 | 92,75 |
| 2024-03 | 52,60 | 0,00 | 86,15 |
| 2024-04 | 50,17 | 0,00 | 80,96 |
| 2024-05 | 48,88 | 0,00 | 77,14 |
| 2024-06 | 47,20 | 0,00 | 71,89 |
| 2024-07 | 45,45 | 0,00 | 67,90 |
| 2024-08 | 44,58 | 0,00 | 66,31 |
| 2024-09 | 43,39 | 0,00 | 63,88 |
| 2024-10 | 34,86 | 0,00 | 60,97 |
| 2024-11 | 34,87 | 0,00 | 58,85 |
| 2024-12 | 34,91 | 0,00 | 57,63 |
| 2025-01 | 40,84 | 0,00 | 55,80 |
| 2025-02 | 39,90 | 0,00 | 53,86 |
| 2025-03 | 39,30 | 0,00 | 53,41 |
| 2025-04 | 39,75 | 0,00 | 52,09 |
| 2025-05 | 39,12 | 0,00 | 45,59 |
| 2025-06 | 38,65 | 0,00 | 41,13 |
| 2025-07 | 36,82 | 0,00 | 38,75 |
| 2025-08 | 35,50 | 0,00 | 37,14 |
| 2025-09 | 35,51 | 0,00 | 35,55 |
| 2025-10 | 34,80 | 0,00 | 33,40 |
| 2025-11 | 32,16 | 0,00 | 32,90 |
| 2025-12 | 31,41 | 0,00 | 33,29 |
| 2026-01 | 32,46 | 0,00 | 32,16 |
| 2026-02 | 34,01 | 0,00 | 31,36 |
| 2026-03 | 33,91 | 0,00 | 30,18 |
| 2026-04 | 33,89 | 0,00 | 28,58 |
| 2026-05 | 33,07 | 0,00 | 28,40 |
| 2026-06 | 32,13 | 0,00 | 27,14 |
| 2026-07 | 31,03 | 0,00 | 26,41 |
| 2026-08 | 30,28 | 0,00 | 26,10 |
| 2026-09 | 31,47 | 0,00 | 25,86 |

### Tabela 11. Reguły pustości i zakresu (S1)

| Reguła | Zdarzenia, które ją łamią |
|---|---|
| metoda_platnosci pusta <=> nie zamówienie | 0 |
| zamowienia_urzadzenia_1h pusta <=> brak urządzenia | 0 |
| zamowienia_urzadzenia_24h pusta <=> brak urządzenia | 0 |
| konta_urzadzenia_7d pusta <=> brak urządzenia | 0 |
| odmowy_urzadzenia_60min pusta <=> brak urządzenia | 0 |
| karty_konta_24h pusta <=> operacja punktowa | 0 |
| zwroty_konta_90d pusta <=> operacja punktowa | 0 |
| polecenia_czlonka_bez_weryfikacji pusta <=> brak członka | 0 |
| wymiany_punktow_czlonka_24h pusta <=> brak członka | 0 |
| nowe_urzadzenie_konta pusta <=> brak urządzenia albo historii | 0 |
| zmiana_adresu_na_paczkomat niepusta poza zamówieniem | 0 |
| kwota_do_mediany_konta niepusta bez historii | 0 |
| wiek_konta_dni pusty albo ujemny | 0 |
| wczesniejsze_zdarzenia_konta pusta | 0 |
| licznik ujemny | 0 |
| zamówienia w 1 h ponad zamówienia w 24 h | 0 |
| godzina poza 0-23 | 0 |
| iloraz kwoty niedodatni | 0 |
| konto zamówienia albo zwrotu bez konta (konta_urzadzenia_7d = 0) | 0 |

## SQL i kod

Wszystko odtwarzają trzy polecenia z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć; budowa
od zera: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.cechy.zapis      # tabela cechy_zdarzen (ok. 3 s)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_cechy   # sprawdziany i tabele raportu (ok. 30 s)
poetry run pytest api/tests/test_cechy_zdarzen.py                       # 17 testów na miniaturze bazy
```

**Cechy.** `api/api/ai/fraud_model/cechy/zapis.py` wykonuje po kolei zapytania z tego samego katalogu. Każde zapisuje
tabelę tymczasową `cz_<nazwa>`, a ostatnie składa tabelę `cechy_zdarzen` i dostaje komentarze kolumn z `katalog.yaml`:

| Kolejność | Plik | Co liczy |
|---|---|---|
| 1 | `zdarzenia.sql` | zdarzenia od 2024-01-01 z czasem lokalnym, rodzajem, kontem zdarzenia i polami znanymi w chwili decyzji |
| 2 | `dziennik.sql` | dziennik aktywności: zdarzenia od 2024 roku oraz zamówienia i zwroty e-sklepu z 2023 roku |
| 3 | `proby_platnosci.sql` | próby płatności z urządzeniem, kontem i chwilą zamówienia, za które płacono |
| 4 | `predkosc.sql` | `zamowienia_urzadzenia_1h`, `zamowienia_urzadzenia_24h`, `konta_urzadzenia_7d`, `karty_konta_24h`, `odmowy_urzadzenia_60min` |
| 5 | `historia_konta.sql` | `wiek_konta_dni`, `wczesniejsze_zdarzenia_konta`, `kwota_do_mediany_konta`, `nowe_urzadzenie_konta`, `zmiana_adresu_na_paczkomat` |
| 6 | `typ.sql` | `zwroty_konta_90d`, `polecenia_czlonka_bez_weryfikacji`, `wymiany_punktow_czlonka_24h` |
| 7 | `cechy_zdarzen.sql` | złożenie tabeli w kolejności kolumn z `katalog.yaml` i `godzina_lokalna` |

**Sprawdziany i tabele.** `api/api/ai/fraud_model/evals/c2_cechy.py` zapisuje wszystkie liczby do
`wyniki_c2_cechy.json`, a tabele 1 i 3-11 do `tabele_c2_cechy.md` (obok skryptu). Funkcje według tabel:

| Tabela | Funkcja w `c2_cechy.py` | Klucz w `wyniki_c2_cechy.json` |
|---|---|---|
| 1 | `werdykty` (z wyników S1-S7) | `sprawdziany` |
| 3a, 3b, 3c, 3d | `uzasadnienia` | `uzasadnienia` |
| 4 | `kategorie` | `kategorie` |
| 5 | `rozklady` | `rozklady` |
| 6 | `sygnaly` (warunki w słowniku `SYGNALY`) | `sygnaly` |
| 7 | `s2_obciecie` | `s2_obciecie` |
| 8 | `s5_reguly` (warunki w słowniku `REGULY`) | `s5_reguly` |
| 9 | `s6_czas_lokalny` | `s6_czas_lokalny` |
| 10 | `s7_poczatek_danych` | `s7_poczatek_danych` |
| 11 | `s1_kompletnosc` | `s1_kompletnosc` |
| S3 | `s3a_bez_decyzji`, `s3b_nazwy_w_zapytaniach` | `s3a_bez_decyzji`, `s3b_nazwy_w_zapytaniach` |
| S4 | `s4_przeliczenie`, `_przelicz_w_pandas` | `s4_przeliczenie` |

Zapytania, na których stoją definicje cech (tabele 3a-3c), w całości. `LOKALNY` to
`timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')`.

### Zapytanie do tabeli 3a: operacje punktowe a konto e-sklepu

```sql
WITH pierwsze AS (SELECT id_konta, min(data_czas) AS t FROM esklep_zamowienia GROUP BY id_konta)
SELECT count(*),
       count(*) FILTER (WHERE k.data_zalozenia > LOKALNY::DATE),
       count(*) FILTER (WHERE k.data_zalozenia > LOKALNY::DATE AND (p.t IS NULL OR p.t >= LOKALNY))
FROM ryzyko_zdarzenia r
JOIN esklep_konta k USING (id_konta)
LEFT JOIN pierwsze p USING (id_konta)
WHERE r.typ_zdarzenia = 'punkty'
```

### Zapytanie do tabeli 3b: próby z kodem 59 według decyzji reguł

```sql
WITH na_zamowienie AS (
    SELECT p.id_zamowienia,
           count(*) FILTER (WHERE p.kod_odmowy = '59') AS proby_59,
           count(*) FILTER (WHERE p.wynik = 'ok') AS proby_ok
    FROM platnosci p GROUP BY p.id_zamowienia
)
SELECT r.decyzja_regul, count(*) AS zamowienia_z_probami,
       count(*) FILTER (WHERE n.proby_59 > 0) AS z_proba_59,
       count(*) FILTER (WHERE n.proby_ok > 0) AS z_proba_ok
FROM na_zamowienie n
JOIN ryzyko_zdarzenia r ON r.typ_zdarzenia = 'zamowienie' AND r.id_zrodla = n.id_zamowienia
GROUP BY ALL ORDER BY ALL
```

### Zapytanie do tabeli 3c: polecenia i transakcje weryfikujące

```sql
SELECT year(o.data_czas) AS rok, count(*) AS polecenia,
       count(t.id_transakcji) AS zweryfikowane,
       count(*) FILTER (WHERE t.data_czas > o.data_czas) AS weryfikacja_po_poleceniu,
       round(max(date_diff('second', o.data_czas, t.data_czas)) / 86400.0, 2) AS najdluzej_dni,
       count(*) FILTER (WHERE t.data_czas < o.data_czas) AS weryfikacja_przed_poleceniem
FROM club_punkty_operacje o
LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
WHERE o.typ = 'polecenie'
GROUP BY ALL ORDER BY ALL
```

### Zapytanie do tabeli 8: reguła wobec warunku na cechach (tu R05; R01, R06 i R12 tak samo z warunkami z tabeli 8)

```sql
SELECT c.typ_zdarzenia,
       count(*) FILTER (WHERE list_contains(string_split(coalesce(r.reguly_trafione, ''), ';'), 'R05')) AS regula,
       count(*) FILTER (WHERE coalesce(c.odmowy_urzadzenia_60min >= 3, false)) AS warunek,
       count(*) FILTER (WHERE list_contains(string_split(coalesce(r.reguly_trafione, ''), ';'), 'R05')
                          AND coalesce(c.odmowy_urzadzenia_60min >= 3, false)) AS oba
FROM cechy_zdarzen c JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
GROUP BY ALL ORDER BY ALL
```

`reguly_trafione` czyta tylko ten sprawdzian, nigdy zapytania cech (S3).
