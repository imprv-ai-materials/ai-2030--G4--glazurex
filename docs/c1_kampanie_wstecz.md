# C1: Kampanie Mailo z Q3 2026 wstecz: czy segmenty reagują inaczej

Data raportu: 2026-12-08 · Wersja: Segmentacja v4 (`versions/v2_hdbscan`, od dziś aktywna w `current.yaml`),
segmenty odbiorców na 2026-08-31, 7 kart zatwierdzonych przez Agnieszkę Wróbel (`docs/c1_karty_zatwierdzone.json`)
· Stan danych: eksport z 2026-09-30

## Wnioski

Segmenty reagują na tematy kampanii bardzo różnie, a zatwierdzone karty w większości trafiają: w Q3 mail dopasowany
według karty przyniósł 0,755 PLN, niedopasowany 0,152 PLN, a po odjęciu różnic między segmentami i kampaniami
przewaga wynosi 0,661 PLN na mail (95%: 0,632-0,695). Mapowanie z kart wypadło lepiej niż 994 z 1000 losowych mapowań
i utrzymało się na kampaniach wrześniowych, wysłanych już po dniu, z którego pochodzą segmenty (sprawdziany 1-4 nie
obaliły). Trafiają jednak nierówno: karta S6 kieruje do akcesoriów, na których S6 zarabia mniej niż na kampaniach
ogólnych (0,021 wobec 0,140 PLN), a polityka „bez karty tylko kampanie ogólne” odcina S8 od remontu, najlepszej pary
segment-temat w całym Q3 (2,463 PLN na mail), i S7 od akcesoriów, trzeciej najlepszej (1,527 PLN); te maile były
warte 374 315 i 228 209 PLN (sprawdzian 5 nie obalił). Dla Glazurexu znaczy to: wysyłkę według kart warto
wprowadzić, ale S7 i S8 nie odcinać od remontu i akcesoriów, póki ich karty nie przejdą weryfikacji, mapowanie S6
poprawić, a przed pełną zmianą zrobić test z grupą kontrolną. Od razu opłaca się tylko przestać wysyłać kampanie
tematyczne 38 745 odbiorcom bez zakupu od 24 miesięcy: każdy taki mail traci 0,052 PLN.

### Czego ta analiza nie dowodzi

- **Że mail spowodował zakup.** Nie było grupy kontrolnej bez maila. Zakup z UTM kampanii w ciągu 7 dni to zakup
  przypisany do maila, a nie zakup, którego bez maila by nie było. S8 mógł kupić płytki w sezonie remontów i tak.
  Kwoty w tabeli 8 to wartość maili według wzoru, a nie strata, którą polityka na pewno by przyniosła. Rozstrzygnie
  to dopiero test: losowa część każdego segmentu dostaje kampanie po staremu, reszta według kart.
- **Jak zadziała nowa polityka.** Każdy z 141 156 ze 160 091 odbiorców dostał w Q3 wszystkie 39 maili, czyli około
  trzech na tydzień. Mniej maili może zmienić otwarcia i wypisy przy pozostałych, a tego historia nie pokazuje.
- **Że karty są dobre.** Sprawdziliśmy moje odczytanie kart, czyli mapowanie tematów (tabela 3), a nie same karty.
  Agnieszka Wróbel zatwierdziła karty, a nie to mapowanie. Inne odczytanie tej samej karty daje inny wynik: S6 lepiej
  reaguje na remont (0,509 PLN), którego jego karta nie proponuje.
- **Że segmenty z 2026-08-31 nie znały przyszłości.** Członków przypisał model dopasowany na danych do 2026-09-30, więc
  granice segmentów widziały wrzesień. Sprawdzian 3 wyklucza tylko echo zakupów z lipca i sierpnia w cechach członka,
  a nie to.
- **Że UTM liczy wszystkie zakupy po mailu.** Zakup bez kodu kampanii, np. w salonie, nie ma UTM. Udział zakupów
  z UTM w salonie waha się od 8,5% (S4) do 95,2% (S3), więc niedoliczenie może być w segmentach różne.
- **Że wartość maila jest dokładna.** 180 PLN marży na zakup to jedna kwota dla wszystkich. Faktyczna marża zakupów
  z UTM wynosi od 148,23 PLN (S5) do 190,22 PLN (szum). Wartości 180, 67 i 0,004 PLN dał prowadzący projekt, a
  właściciel w marketingu ich jeszcze nie potwierdził (`marketing_bc/zalozenia.yaml`).
- **Że tak będzie w innym sezonie.** To tylko Q3: lato i sezon remontów, 39 kampanii w sześciu tematach.

## Tabele

**Jak liczymy.**

- **Kampanie**: 39 kampanii z `mail_kampanie` wysłanych od 2026-07-01 do 2026-09-28; wysyłki z `mail_wysylki_2026q3`
  (5 834 205 maili do 160 091 członków).
- **Zakup z maila**: transakcja odbiorcy w `sprzedaz_transakcje` z `utm_kampania` równym kampanii, zrobiona od chwili
  wysyłki do 7 dni po niej. Każdy mail ma co najwyżej jeden taki zakup. Zakupów z UTM w oknie jest 11 140. Pominęliśmy
  52 zakupy z UTM sprzed wysyłki, czyli błąd zapisu, i 905 zakupów później niż 7 dni po wysyłce.
- **Pełne okno**: dane kończą się 2026-09-30, więc kampanie M26-178 (25 września) i M26-179 (28 września) mają tylko
  5,6 i 2,6 dnia okna. Są w tabelach 5, 6 i 9 z oznaczeniem, ale nie w sprawdzianach ani w tabelach 2, 7 i 8.
- **Wartość maila** = 180 PLN × zakupy − 67 PLN × wypisy − 0,004 PLN, liczona na grupę maili i dzielona przez liczbę
  maili. Wartości są w `api/api/contexts_boundaries/marketing_bc/zalozenia.yaml`.
- **Segment odbiorcy**: zapisany model `v2_hdbscan` przypisuje członków na cechach z 2026-08-31 (te same numery
  segmentów co w kartach). „Szum” to członkowie poza segmentami (−1). „Bez segmentu” to odbiorcy bez wiersza
  w `cechy_segmentacji` na 2026-08-31, czyli bez zakupu przez 24 miesiące (1 332 886 maili do 38 745 odbiorców).
- **Dopasowany** to mail, który nowa polityka by wysłała. Kampanię ogólną (`ogolny`) dostają wszyscy. Kampanię
  tematyczną dostaje segment z zatwierdzoną kartą, jeśli temat jest dopasowany w tabeli 3. Segmenty bez zatwierdzonej
  karty (S5, S7, S8), szum i odbiorcy bez segmentu dostają tylko kampanie ogólne.
- **Mapowanie** (tabela 3): temat jest dopasowany, gdy pole `co_wysylac` karty proponuje mail o treści tematu, a pole
  `czego_nie_wysylac` go nie wyklucza. Treść tematów wzięliśmy z tytułów kampanii: promocja to kod albo rabat jako
  główny argument; remont to płytki standard, plan remontu i zestaw płytki + ceramika + armatura; akcesoria to
  akcesoria, armatura (baterie), meble i lustra; premium to płytki premium; fachowiec to oferta dla wykonawców. Przy
  każdej parze stoi cytat, a kod sprawdza, że cytat jest w zatwierdzonej karcie. Mapowanie zapisałem w kodzie przed
  pierwszym policzeniem czegokolwiek w podziale na segmenty. Znałem wtedy tylko wyniki całych kampanii z
  `mail_kampanie`.
- **Efekt dopasowania** (sprawdziany 1-3, tabela 2): regresja na komórkach kampania × segment, ważona liczbą maili,
  z osobnym poziomem dla każdej kampanii i każdego segmentu. Liczymy ją na 7 segmentach z kartą i 32 kampaniach
  tematycznych z pełnym oknem: 2 362 299 maili, w tym 917 528 dopasowanych. Efekt mówi, o ile PLN więcej daje mail
  dopasowany od niedopasowanego, gdy odjąć to, że np. S2 kupuje po każdym mailu więcej, a kampanie remontowe sprzedają
  lepiej u wszystkich. Przedziały 95%: bootstrap członków (200 losowań z wagami Poissona, ziarno 20261208).
- **Rozbicie** (tabele 2a i 2b) liczymy wprost, bez regresji. W regresji współczynnik pojedynczego segmentu zależał
  od mapowania pozostałych i był nieczytelny: S6 wychodził na plus, choć akcesoria to jego najsłabszy temat. Tę zmianę
  i sprawdzian 5 dopisałem po pierwszym uruchomieniu, po obejrzeniu tabeli 7.
- **Decyzje bez właściciela**: (1) segmenty z kartą dostają poza swoimi tematami także kampanie ogólne; (2) mapowanie
  tematów to moje odczytanie kart; (3) okno 7 dni liczymy od chwili wysyłki, a liczbę zakupów, nie kupujących.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Mail dopasowany według zatwierdzonych kart daje więcej wartości niż niedopasowany | efekt dopasowania na wartości maila (7 segmentów z kartą × 32 kampanii tematycznych z pełnym oknem), bootstrap członków | dolna granica 95% ≤ 0 | 0,661 (95%: 0,632 do 0,695) PLN na mail | nie obalił |
| 2 | To zasługa mapowania z kart, a nie dowolnego przypisania tematów | 1000 losowych mapowań o tej samej liczbie segmentów na temat | p ≥ 0,05 | wyższych lub równych: 6 z 1000 (p = 0,007); 95. percentyl losowych 0,502 | nie obalił |
| 3 | Wynik nie jest echem zakupów z lipca i sierpnia w cechach segmentu z 2026-08-31 | ten sam efekt na kampaniach tematycznych od 2026-09-01 (M26-168, M26-169, M26-170, M26-172, M26-174, M26-176) | efekt ≤ 0 | 0,643 (95%: 0,567 do 0,716) PLN na mail | nie obalił |
| 4 | Liczenie z wysyłek zgadza się z Mailo | odbiorcy, otwarcia, kliknięcia, wypisy, zamówienia i przychód z UTM bez okna wobec `mail_kampanie` | jakakolwiek różnica | różnic: 0 w 39 kampaniach | nie obalił |
| 5 | Segment bez karty (S5, S7, S8) ma temat, który daje mu więcej niż kampanie ogólne (dopisany po pierwszym uruchomieniu) | temat o najwyższej wartości maila w lipcu i sierpniu; na wrześniu wartość maila tego tematu wobec kampanii ogólnych, bootstrap członków | dolna granica 95% różnicy ≤ 0 dla któregokolwiek segmentu | S5 (remont): 0,458 wobec −0,030, różnica 0,488 (95%: 0,353 do 0,623); S7 (akcesoria): 1,321 wobec 0,090, różnica 1,231 (95%: 1,004 do 1,460); S8 (remont): 1,182 wobec 0,077, różnica 1,105 (95%: 0,944 do 1,279) (PLN na mail) | nie obalił |

### Tabela 2. Efekt dopasowania: wszystkie miary

| Efekt dopasowania | Wartość (przedział 95%, bootstrap członków) |
|---|---|
| główny: wartość maila, PLN | 0,661 (95%: 0,632 do 0,695) |
| główny: otwarcia, punkty proc. | 6,188 (95%: 6,061 do 6,316) |
| główny: kliknięcia, punkty proc. | 1,616 (95%: 1,574 do 1,651) |
| główny: zakupy z UTM na 1000 maili | 3,565 (95%: 3,422 do 3,743) |
| główny: wypisy na 1000 maili | −0,282 (95%: −0,351 do −0,204) |
| wrzesień (sprawdzian 3): wartość maila, PLN | 0,643 (95%: 0,567 do 0,716) |
| bez wyrównania na segment i kampanię: wartość maila, PLN | 0,603 (95%: 0,579 do 0,632) |

Bez wyrównania: mail dopasowany 0,755 PLN, niedopasowany 0,152 PLN (ten sam zbiór co efekt główny).

### Tabela 2a. Segmenty z kartą: wartość maila (PLN) na kampaniach z pełnym oknem

| Segment | Tematy dopasowane | Dopasowane tematyczne | Niedopasowane tematyczne | Ogólne | Różnica dopasowane − niedopasowane (95%) |
|---|---|---|---|---|---|
| S9: Promocyjne e-koszyki | akcesoria, promocja | 0,882 | 0,146 | 0,078 | 0,736 (95%: 0,696 do 0,781) |
| S1: Salonowe zakupy wykonawcze | fachowiec, remont | 0,679 | 0,142 | 0,125 | 0,537 (95%: 0,484 do 0,584) |
| S6: Jednorazowy salonowy koszyk | akcesoria | 0,021 | 0,163 | 0,140 | −0,142 (95%: −0,173 do −0,106) |
| S2: Salonowe koszyki premium | premium | 1,420 | 0,132 | 0,100 | 1,288 (95%: 1,119 do 1,456) |
| S4: Rzadcy kupujący online | akcesoria, remont | 0,847 | 0,211 | 0,094 | 0,636 (95%: 0,532 do 0,713) |
| S3: Promocyjne koszyki salonowe | promocja, remont | 0,799 | 0,200 | 0,210 | 0,600 (95%: 0,492 do 0,730) |
| S0: Zwroty po zakupie | promocja, remont | 0,271 | 0,096 | 0,189 | 0,174 (95%: 0,082 do 0,303) |

### Tabela 2b. Tematy: przewaga nad kampanią ogólną w tym samym segmencie (PLN na mail)

| Temat | Segmenty dopasowane | Przewaga: segmenty dopasowane (średnia) | Przewaga: pozostałe segmenty z kartą (średnia) | Różnica (95%) |
|---|---|---|---|---|
| promocja | S9, S3, S0 | 0,468 | 0,019 | 0,449 (95%: 0,384 do 0,525) |
| remont | S1, S4, S3, S0 | 0,510 | 0,178 | 0,332 (95%: 0,254 do 0,424) |
| akcesoria | S9, S6, S4 | 0,275 | 0,009 | 0,266 (95%: 0,186 do 0,341) |
| premium | S2 | 1,320 | −0,018 | 1,339 (95%: 1,164 do 1,530) |
| fachowiec | S1 | 1,659 | −0,058 | 1,717 (95%: 1,565 do 1,870) |

### Tabela 3. Mapowanie tematów na segmenty z zatwierdzonych kart

| Segment | Temat | Dopasowany | Pole karty | Cytat |
|---|---|---|---|---|
| S9: Promocyjne e-koszyki | promocja | tak | `co_wysylac` | „Mailo z kodem sezonowym do e-sklepu na akcesoria i armaturę” |
| S9: Promocyjne e-koszyki | remont | nie | – | karta nie proponuje tej treści |
| S9: Promocyjne e-koszyki | akcesoria | tak | `co_wysylac` | „Mailo z kodem sezonowym do e-sklepu na akcesoria i armaturę” |
| S9: Promocyjne e-koszyki | premium | nie | `czego_nie_wysylac` | „Kampanii nastawionych głównie na płytki premium” |
| S9: Promocyjne e-koszyki | fachowiec | nie | `czego_nie_wysylac` | „Ofert kierowanych do wykonawców” |
| S1: Salonowe zakupy wykonawcze | promocja | nie | `czego_nie_wysylac` | „Nie wysyłać kampanii opartych głównie na dużych kodach sezonowych” |
| S1: Salonowe zakupy wykonawcze | remont | tak | `co_wysylac` | „Uzupełnij chemię i płytki standard w salonie” |
| S1: Salonowe zakupy wykonawcze | akcesoria | nie | `czego_nie_wysylac` | „Nie robić z płytek premium i mebli głównego tematu kampanii” |
| S1: Salonowe zakupy wykonawcze | premium | nie | `czego_nie_wysylac` | „Nie robić z płytek premium i mebli głównego tematu kampanii” |
| S1: Salonowe zakupy wykonawcze | fachowiec | tak | `co_wysylac` | „Cykliczny mailing salonowy dla posiadaczy karty wykonawcy” |
| S6: Jednorazowy salonowy koszyk | promocja | nie | `czego_nie_wysylac` | „Komunikacji opartej głównie na kodach WIOSNA20, LATO20 albo BLACK30” |
| S6: Jednorazowy salonowy koszyk | remont | nie | – | karta nie proponuje tej treści |
| S6: Jednorazowy salonowy koszyk | akcesoria | tak | `co_wysylac` | „Kampania uzupełniająca na chemię, kleje i akcesoria” |
| S6: Jednorazowy salonowy koszyk | premium | nie | – | karta nie proponuje tej treści |
| S6: Jednorazowy salonowy koszyk | fachowiec | nie | `czego_nie_wysylac` | „Ofert dla wykonawców i częstych zakupów hurtowych” |
| S2: Salonowe koszyki premium | promocja | nie | `czego_nie_wysylac` | „Nie wysyłać masowych kampanii, w których głównym argumentem jest kod sezonowy” |
| S2: Salonowe koszyki premium | remont | nie | – | karta nie proponuje tej treści |
| S2: Salonowe koszyki premium | akcesoria | nie | `czego_nie_wysylac` | „Nie robić z chemii, klejów i akcesoriów głównego tematu kampanii” |
| S2: Salonowe koszyki premium | premium | tak | `co_wysylac` | „przegląd kolekcji płytek premium” |
| S2: Salonowe koszyki premium | fachowiec | nie | `czego_nie_wysylac` | „Nie kierować głównej komunikacji na kartę wykonawcy ani ofertę wykonawczą” |
| S4: Rzadcy kupujący online | promocja | nie | `czego_nie_wysylac` | „Nie wysyłać kampanii, w której głównym argumentem jest kod rabatowy” |
| S4: Rzadcy kupujący online | remont | tak | `co_wysylac` | „zestawami z płytek standard, armatury i ceramiki sanitarnej” |
| S4: Rzadcy kupujący online | akcesoria | tak | `co_wysylac` | „propozycje produktów uzupełniających z armatury, ceramiki sanitarnej, akcesoriów i mebli” |
| S4: Rzadcy kupujący online | premium | nie | `czego_nie_wysylac` | „Nie wysyłać domyślnie kampanii na płytki premium” |
| S4: Rzadcy kupujący online | fachowiec | nie | `czego_nie_wysylac` | „Nie wysyłać komunikacji typowo wykonawczej do całej grupy” |
| S3: Promocyjne koszyki salonowe | promocja | tak | `co_wysylac` | „Mailo przed akcjami sezonowymi z kodem do realizacji w salonie” |
| S3: Promocyjne koszyki salonowe | remont | tak | `co_wysylac` | „na zestaw: płytki standard + ceramika sanitarna + armatura” |
| S3: Promocyjne koszyki salonowe | akcesoria | nie | `czego_nie_wysylac` | „Nie robić głównego tematu z akcesoriów ani chemii i klejów” |
| S3: Promocyjne koszyki salonowe | premium | nie | – | karta nie proponuje tej treści |
| S3: Promocyjne koszyki salonowe | fachowiec | nie | `czego_nie_wysylac` | „Nie kierować szeroko komunikacji dla wykonawców” |
| S0: Zwroty po zakupie | promocja | tak | `co_wysylac` | „Kod sezonowy na ponowny zakup po zwrocie” |
| S0: Zwroty po zakupie | remont | tak | `co_wysylac` | „Dobierzemy inny zestaw płytek i wyposażenia” |
| S0: Zwroty po zakupie | akcesoria | nie | – | karta nie proponuje tej treści |
| S0: Zwroty po zakupie | premium | nie | – | karta nie proponuje tej treści |
| S0: Zwroty po zakupie | fachowiec | nie | `czego_nie_wysylac` | „Komunikacji dla wykonawców” |

### Tabela 4. Odbiorcy według segmentu z 2026-08-31

| Grupa | Odbiorcy | Maile Q3 | Faktyczna marża na zakup z UTM, PLN | Zakupy z UTM w salonie, % |
|---|---|---|---|---|
| S0: Zwroty po zakupie | 2 191 | 79 252 | 182,18 | 59,8 |
| S1: Salonowe zakupy wykonawcze | 15 794 | 588 823 | 175,89 | 36,9 |
| S2: Salonowe koszyki premium | 8 789 | 326 917 | 182,61 | 48,9 |
| S3: Promocyjne koszyki salonowe | 3 986 | 148 323 | 182,82 | 95,2 |
| S4: Rzadcy kupujący online | 6 521 | 236 268 | 170,95 | 8,5 |
| S5 (bez karty) | 8 553 | 312 483 | 148,23 | 21,0 |
| S6: Jednorazowy salonowy koszyk | 12 349 | 446 529 | 182,43 | 89,6 |
| S7 (bez karty) | 15 886 | 593 550 | 175,51 | 39,9 |
| S8 (bez karty) | 14 910 | 565 456 | 175,91 | 93,4 |
| S9: Promocyjne e-koszyki | 28 582 | 1 064 098 | 174,33 | 33,6 |
| szum | 3 785 | 139 620 | 190,22 | 48,8 |
| bez segmentu | 38 745 | 1 332 886 | 161,48 | 62,9 |

### Tabela 5. Kampanie Q3 2026: wszyscy odbiorcy

| Kampania | Wysłana | Temat | Tytuł | Okno 7 dni | Segmenty dopasowane | Maile | Otwarcia, % | Kliknięcia, % | Zakupy z UTM na 1000 | Wypisy na 1000 | Wartość maila, PLN |
|---|---|---|---|---|---|---|---|---|---|---|---|
| M26-141 | 2026-07-01 | promocja | Wyprzedaż kolekcji | pełne | S0, S3, S9 | 145 304 | 14,84 | 1,66 | 2,00 | 0,56 | 0,319 |
| M26-142 | 2026-07-03 | remont | Ile płytek kupić? Poradnik | pełne | S0, S1, S3, S4 | 145 475 | 16,20 | 2,01 | 2,89 | 0,74 | 0,466 |
| M26-143 | 2026-07-06 | akcesoria | Lustra z oświetleniem LED | pełne | S4, S6, S9 | 145 710 | 14,75 | 1,63 | 1,89 | 0,80 | 0,284 |
| M26-144 | 2026-07-08 | remont | Ile płytek kupić? Poradnik | pełne | S0, S1, S3, S4 | 145 845 | 15,84 | 1,92 | 2,90 | 0,68 | 0,473 |
| M26-145 | 2026-07-10 | akcesoria | Odśwież łazienkę: baterie i akcesoria | pełne | S4, S6, S9 | 146 007 | 14,54 | 1,60 | 2,08 | 0,83 | 0,315 |
| M26-146 | 2026-07-13 | akcesoria | Lustra z oświetleniem LED | pełne | S4, S6, S9 | 146 277 | 14,40 | 1,53 | 2,00 | 0,84 | 0,299 |
| M26-147 | 2026-07-15 | remont | Remont bez niespodzianek: kalkulator płytek | pełne | S0, S1, S3, S4 | 146 428 | 15,96 | 1,99 | 2,80 | 0,64 | 0,457 |
| M26-148 | 2026-07-17 | premium | Kolekcja Carrara Lux — wielki format | pełne | S2 | 146 578 | 13,17 | 1,25 | 1,41 | 0,84 | 0,193 |
| M26-149 | 2026-07-20 | ogolny | Co nowego w salonach | pełne | wszyscy | 146 842 | 13,30 | 1,12 | 0,86 | 0,84 | 0,094 |
| M26-150 | 2026-07-22 | promocja | −25% na akcesoria tylko do niedzieli | pełne | S0, S3, S9 | 146 998 | 14,38 | 1,63 | 2,20 | 0,67 | 0,348 |
| M26-151 | 2026-07-24 | premium | Grafit Noir: premiera | pełne | S2 | 147 167 | 13,06 | 1,32 | 1,36 | 0,79 | 0,188 |
| M26-152 | 2026-07-27 | premium | Kolekcja Carrara Lux — wielki format | pełne | S2 | 147 470 | 13,08 | 1,29 | 1,44 | 0,85 | 0,199 |
| M26-153 | 2026-07-29 | premium | Projektant łazienki w salonie | pełne | S2 | 147 627 | 13,01 | 1,25 | 1,42 | 0,80 | 0,197 |
| M26-154 | 2026-07-31 | promocja | Kod rabatowy dla członków Club | pełne | S0, S3, S9 | 147 800 | 14,20 | 1,54 | 2,31 | 0,72 | 0,364 |
| M26-155 | 2026-08-03 | akcesoria | Meble łazienkowe — nowości | pełne | S4, S6, S9 | 148 086 | 14,09 | 1,54 | 1,99 | 0,71 | 0,307 |
| M26-156 | 2026-08-05 | promocja | Wyprzedaż kolekcji | pełne | S0, S3, S9 | 148 255 | 14,20 | 1,58 | 2,01 | 0,77 | 0,306 |
| M26-157 | 2026-08-07 | fachowiec | Strefa fachowca: dostawa na budowę | pełne | S1 | 148 434 | 13,62 | 1,38 | 1,70 | 0,71 | 0,254 |
| M26-158 | 2026-08-10 | remont | Nowe kolekcje do remontu łazienki | pełne | S0, S1, S3, S4 | 148 781 | 15,27 | 1,90 | 2,64 | 0,67 | 0,427 |
| M26-159 | 2026-08-12 | akcesoria | Meble łazienkowe — nowości | pełne | S4, S6, S9 | 148 963 | 13,91 | 1,52 | 2,01 | 0,77 | 0,307 |
| M26-160 | 2026-08-14 | promocja | −25% na akcesoria tylko do niedzieli | pełne | S0, S3, S9 | 149 128 | 14,04 | 1,51 | 1,92 | 0,78 | 0,289 |
| M26-161 | 2026-08-17 | remont | Ile płytek kupić? Poradnik | pełne | S0, S1, S3, S4 | 149 469 | 15,31 | 1,85 | 2,64 | 0,63 | 0,430 |
| M26-162 | 2026-08-19 | akcesoria | Nowe baterie termostatyczne | pełne | S4, S6, S9 | 149 656 | 13,81 | 1,50 | 1,91 | 0,58 | 0,301 |
| M26-163 | 2026-08-21 | fachowiec | Kleje i fugi w cenie hurtowej | pełne | S1 | 149 882 | 13,37 | 1,39 | 1,70 | 0,83 | 0,246 |
| M26-164 | 2026-08-24 | remont | Łazienka od podstaw — plan w 5 krokach | pełne | S0, S1, S3, S4 | 150 271 | 15,08 | 1,84 | 2,62 | 0,84 | 0,412 |
| M26-165 | 2026-08-26 | promocja | Kod rabatowy dla członków Club | pełne | S0, S3, S9 | 150 460 | 13,86 | 1,54 | 2,16 | 0,76 | 0,334 |
| M26-166 | 2026-08-28 | fachowiec | Strefa fachowca: dostawa na budowę | pełne | S1 | 150 691 | 13,37 | 1,33 | 1,59 | 0,85 | 0,225 |
| M26-167 | 2026-08-31 | promocja | Kod rabatowy dla członków Club | pełne | S0, S3, S9 | 151 087 | 14,00 | 1,57 | 1,99 | 0,71 | 0,306 |
| M26-168 | 2026-09-02 | promocja | Weekend cenowy: kody do −30% | pełne | S0, S3, S9 | 151 321 | 13,87 | 1,53 | 1,96 | 0,88 | 0,290 |
| M26-169 | 2026-09-04 | promocja | Black Week w Glazurex | pełne | S0, S3, S9 | 151 538 | 14,05 | 1,53 | 1,97 | 0,74 | 0,302 |
| M26-170 | 2026-09-07 | remont | Nowe kolekcje do remontu łazienki | pełne | S0, S1, S3, S4 | 151 990 | 15,18 | 1,87 | 2,70 | 0,66 | 0,439 |
| M26-171 | 2026-09-09 | ogolny | Inspiracje miesiąca | pełne | wszyscy | 152 303 | 12,82 | 1,02 | 0,65 | 0,89 | 0,054 |
| M26-172 | 2026-09-11 | remont | Nowe kolekcje do remontu łazienki | pełne | S0, S1, S3, S4 | 152 556 | 15,18 | 1,84 | 2,93 | 0,75 | 0,473 |
| M26-173 | 2026-09-14 | ogolny | Inspiracje miesiąca | pełne | wszyscy | 153 051 | 12,94 | 1,07 | 0,72 | 0,93 | 0,063 |
| M26-174 | 2026-09-16 | fachowiec | Ceny dla wykonawców — nowy cennik | pełne | S1 | 153 354 | 13,39 | 1,38 | 1,59 | 0,72 | 0,234 |
| M26-175 | 2026-09-18 | ogolny | Inspiracje miesiąca | pełne | wszyscy | 153 715 | 12,90 | 1,03 | 0,66 | 0,90 | 0,055 |
| M26-176 | 2026-09-21 | akcesoria | Nowe baterie termostatyczne | pełne | S4, S6, S9 | 154 240 | 13,92 | 1,47 | 1,89 | 0,80 | 0,282 |
| M26-177 | 2026-09-23 | ogolny | Co nowego w salonach | pełne | wszyscy | 154 610 | 12,82 | 0,99 | 0,67 | 0,74 | 0,066 |
| M26-178 | 2026-09-25 | premium | Statuario 60×120 w salonach | niepełne (5,6 dnia) | S2 | 155 065 | 12,74 | 1,20 | 1,44 | 0,70 | 0,208 |
| M26-179 | 2026-09-28 | remont | Remont bez niespodzianek: kalkulator płytek | niepełne (2,6 dnia) | S0, S1, S3, S4 | 155 771 | 15,20 | 1,85 | 2,95 | 0,67 | 0,483 |

### Tabela 6. Kampanie Q3 2026: dopasowane i niedopasowane

| Kampania | Temat | Grupa | Maile | Otwarcia, % | Kliknięcia, % | Zakupy z UTM na 1000 | Wypisy na 1000 | Wartość maila, PLN |
|---|---|---|---|---|---|---|---|---|
| M26-141 | promocja | dopasowane | 32 392 | 22,59 | 3,62 | 6,17 | 0,22 | 1,093 |
| M26-141 | promocja | niedopasowane | 112 912 | 12,62 | 1,09 | 0,81 | 0,66 | 0,097 |
| M26-142 | remont | dopasowane | 26 329 | 18,82 | 2,06 | 2,62 | 0,76 | 0,417 |
| M26-142 | remont | niedopasowane | 119 146 | 15,62 | 2,00 | 2,95 | 0,74 | 0,477 |
| M26-143 | akcesoria | dopasowane | 43 587 | 14,15 | 1,42 | 1,67 | 0,73 | 0,248 |
| M26-143 | akcesoria | niedopasowane | 102 123 | 15,01 | 1,73 | 1,99 | 0,82 | 0,299 |
| M26-144 | remont | dopasowane | 26 399 | 18,25 | 1,91 | 3,11 | 0,87 | 0,497 |
| M26-144 | remont | niedopasowane | 119 446 | 15,30 | 1,92 | 2,85 | 0,64 | 0,467 |
| M26-145 | akcesoria | dopasowane | 43 676 | 13,99 | 1,42 | 1,81 | 0,64 | 0,279 |
| M26-145 | akcesoria | niedopasowane | 102 331 | 14,77 | 1,68 | 2,20 | 0,91 | 0,331 |
| M26-146 | akcesoria | dopasowane | 43 768 | 14,00 | 1,42 | 2,01 | 0,64 | 0,315 |
| M26-146 | akcesoria | niedopasowane | 102 509 | 14,57 | 1,58 | 1,99 | 0,93 | 0,292 |
| M26-147 | remont | dopasowane | 26 503 | 18,67 | 2,15 | 2,60 | 0,42 | 0,437 |
| M26-147 | remont | niedopasowane | 119 925 | 15,36 | 1,95 | 2,84 | 0,68 | 0,462 |
| M26-148 | premium | dopasowane | 8 273 | 30,53 | 4,87 | 8,70 | 0,24 | 1,546 |
| M26-148 | premium | niedopasowane | 138 305 | 12,13 | 1,04 | 0,97 | 0,87 | 0,112 |
| M26-149 | ogolny | dopasowane | 146 842 | 13,30 | 1,12 | 0,86 | 0,84 | 0,094 |
| M26-150 | promocja | dopasowane | 32 687 | 21,84 | 3,75 | 7,25 | 0,31 | 1,281 |
| M26-150 | promocja | niedopasowane | 114 311 | 12,25 | 1,03 | 0,76 | 0,78 | 0,081 |
| M26-151 | premium | dopasowane | 8 291 | 29,35 | 4,98 | 7,60 | 0,12 | 1,356 |
| M26-151 | premium | niedopasowane | 138 876 | 12,09 | 1,10 | 0,99 | 0,83 | 0,118 |
| M26-152 | premium | dopasowane | 8 311 | 29,58 | 5,08 | 8,78 | 0,72 | 1,529 |
| M26-152 | premium | niedopasowane | 139 159 | 12,10 | 1,06 | 1,01 | 0,86 | 0,119 |
| M26-153 | premium | dopasowane | 8 316 | 28,43 | 4,67 | 7,09 | 0,36 | 1,249 |
| M26-153 | premium | niedopasowane | 139 311 | 12,09 | 1,04 | 1,08 | 0,83 | 0,135 |
| M26-154 | promocja | dopasowane | 32 841 | 21,73 | 3,44 | 7,34 | 0,40 | 1,290 |
| M26-154 | promocja | niedopasowane | 114 959 | 12,05 | 1,00 | 0,88 | 0,82 | 0,099 |
| M26-155 | akcesoria | dopasowane | 44 379 | 13,79 | 1,44 | 1,94 | 0,65 | 0,301 |
| M26-155 | akcesoria | niedopasowane | 103 707 | 14,21 | 1,58 | 2,02 | 0,73 | 0,310 |
| M26-156 | promocja | dopasowane | 32 942 | 21,37 | 3,48 | 6,31 | 0,27 | 1,114 |
| M26-156 | promocja | niedopasowane | 115 313 | 12,15 | 1,04 | 0,78 | 0,91 | 0,075 |
| M26-157 | fachowiec | dopasowane | 15 037 | 33,78 | 5,75 | 10,84 | 0,20 | 1,934 |
| M26-157 | fachowiec | niedopasowane | 133 397 | 11,35 | 0,89 | 0,67 | 0,76 | 0,065 |
| M26-158 | remont | dopasowane | 26 902 | 18,07 | 2,03 | 2,60 | 0,71 | 0,417 |
| M26-158 | remont | niedopasowane | 121 879 | 14,65 | 1,87 | 2,65 | 0,66 | 0,429 |
| M26-159 | akcesoria | dopasowane | 44 669 | 13,25 | 1,38 | 1,81 | 0,72 | 0,274 |
| M26-159 | akcesoria | niedopasowane | 104 294 | 14,19 | 1,57 | 2,10 | 0,80 | 0,321 |
| M26-160 | promocja | dopasowane | 33 096 | 21,24 | 3,41 | 6,31 | 0,54 | 1,096 |
| M26-160 | promocja | niedopasowane | 116 032 | 11,99 | 0,97 | 0,66 | 0,84 | 0,059 |
| M26-161 | remont | dopasowane | 27 001 | 17,24 | 1,84 | 2,56 | 0,48 | 0,424 |
| M26-161 | remont | niedopasowane | 122 468 | 14,89 | 1,85 | 2,66 | 0,66 | 0,431 |
| M26-162 | akcesoria | dopasowane | 44 886 | 13,34 | 1,37 | 1,78 | 0,74 | 0,268 |
| M26-162 | akcesoria | niedopasowane | 104 770 | 14,02 | 1,56 | 1,97 | 0,52 | 0,315 |
| M26-163 | fachowiec | dopasowane | 15 136 | 32,80 | 5,52 | 10,04 | 0,33 | 1,781 |
| M26-163 | fachowiec | niedopasowane | 134 746 | 11,19 | 0,93 | 0,76 | 0,89 | 0,074 |
| M26-164 | remont | dopasowane | 27 152 | 17,59 | 2,03 | 2,65 | 0,92 | 0,412 |
| M26-164 | remont | niedopasowane | 123 119 | 14,52 | 1,80 | 2,62 | 0,82 | 0,412 |
| M26-165 | promocja | dopasowane | 33 294 | 21,11 | 3,51 | 6,85 | 0,36 | 1,205 |
| M26-165 | promocja | niedopasowane | 117 166 | 11,81 | 0,98 | 0,83 | 0,87 | 0,087 |
| M26-166 | fachowiec | dopasowane | 15 172 | 33,27 | 5,44 | 10,15 | 0,59 | 1,783 |
| M26-166 | fachowiec | niedopasowane | 135 519 | 11,14 | 0,87 | 0,63 | 0,88 | 0,050 |
| M26-167 | promocja | dopasowane | 33 394 | 21,22 | 3,46 | 6,14 | 0,39 | 1,075 |
| M26-167 | promocja | niedopasowane | 117 693 | 11,95 | 1,03 | 0,81 | 0,80 | 0,088 |
| M26-168 | promocja | dopasowane | 33 441 | 20,91 | 3,43 | 6,13 | 0,36 | 1,075 |
| M26-168 | promocja | niedopasowane | 117 880 | 11,88 | 0,99 | 0,78 | 1,03 | 0,068 |
| M26-169 | promocja | dopasowane | 33 478 | 21,26 | 3,51 | 6,18 | 0,30 | 1,089 |
| M26-169 | promocja | niedopasowane | 118 060 | 12,01 | 0,97 | 0,78 | 0,86 | 0,078 |
| M26-170 | remont | dopasowane | 27 372 | 17,78 | 2,06 | 3,32 | 0,44 | 0,565 |
| M26-170 | remont | niedopasowane | 124 618 | 14,61 | 1,82 | 2,57 | 0,71 | 0,411 |
| M26-171 | ogolny | dopasowane | 152 303 | 12,82 | 1,02 | 0,65 | 0,89 | 0,054 |
| M26-172 | remont | dopasowane | 27 446 | 17,74 | 2,01 | 4,26 | 0,77 | 0,712 |
| M26-172 | remont | niedopasowane | 125 110 | 14,62 | 1,80 | 2,64 | 0,74 | 0,421 |
| M26-173 | ogolny | dopasowane | 153 051 | 12,94 | 1,07 | 0,72 | 0,93 | 0,063 |
| M26-174 | fachowiec | dopasowane | 15 292 | 32,85 | 5,57 | 9,22 | 0,20 | 1,643 |
| M26-174 | fachowiec | niedopasowane | 138 062 | 11,23 | 0,92 | 0,75 | 0,78 | 0,078 |
| M26-175 | ogolny | dopasowane | 153 715 | 12,90 | 1,03 | 0,66 | 0,90 | 0,055 |
| M26-176 | akcesoria | dopasowane | 46 066 | 13,42 | 1,47 | 2,43 | 0,80 | 0,380 |
| M26-176 | akcesoria | niedopasowane | 108 174 | 14,13 | 1,47 | 1,65 | 0,80 | 0,241 |
| M26-177 | ogolny | dopasowane | 154 610 | 12,82 | 0,99 | 0,67 | 0,74 | 0,066 |
| M26-178 | premium | dopasowane | 8 535 | 28,35 | 4,30 | 7,62 | 0,12 | 1,359 |
| M26-178 | premium | niedopasowane | 146 530 | 11,83 | 1,02 | 1,08 | 0,73 | 0,141 |
| M26-179 | remont | dopasowane | 27 745 | 17,82 | 2,01 | 4,25 | 0,65 | 0,718 |
| M26-179 | remont | niedopasowane | 128 026 | 14,63 | 1,81 | 2,67 | 0,67 | 0,432 |

### Tabela 7. Temat × segment (kampanie z pełnym oknem); pogrubione: dopasowane


**wartość maila, PLN**

| Temat (kampanie) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| promocja (9) | **0,347** | 0,137 | 0,094 | **0,194** | 0,283 | −0,030 | 0,018 | 0,192 | 0,203 | **1,338** | 0,167 | −0,046 |
| remont (8) | **0,184** | **0,122** | 0,186 | **1,483** | **0,870** | 0,293 | 0,509 | 0,170 | 2,463 | 0,158 | 0,844 | −0,053 |
| akcesoria (7) | 0,158 | 0,155 | 0,139 | 0,205 | **0,821** | −0,033 | **0,021** | 1,527 | 0,289 | **0,294** | 0,434 | −0,057 |
| premium (4) | 0,044 | 0,129 | **1,420** | 0,287 | 0,148 | −0,013 | −0,059 | 0,147 | 0,378 | 0,176 | 0,888 | −0,060 |
| fachowiec (4) | 0,040 | **1,785** | 0,095 | 0,104 | 0,112 | −0,012 | 0,019 | 0,171 | 0,188 | 0,093 | 0,215 | −0,049 |
| ogolny (5) | **0,189** | **0,125** | **0,100** | **0,210** | **0,094** | **−0,028** | **0,140** | **0,113** | **0,100** | **0,078** | **0,193** | **−0,054** |

**zakupy z UTM na 1000 maili**

| Temat (kampanie) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| promocja (9) | **2,19** | 1,06 | 0,86 | **1,40** | 1,93 | 0,18 | 0,46 | 1,39 | 1,49 | **7,56** | 1,31 | 0,07 |
| remont (8) | **1,30** | **1,01** | 1,36 | **8,35** | **5,05** | 1,74 | 2,99 | 1,32 | 13,84 | 1,19 | 4,87 | 0,07 |
| akcesoria (7) | 1,35 | 1,17 | 1,11 | 1,47 | **4,77** | 0,20 | **0,39** | 8,66 | 1,95 | **1,94** | 2,73 | 0,01 |
| premium (4) | 0,50 | 1,07 | **8,04** | 2,06 | 1,27 | 0,32 | 0,00 | 1,11 | 2,43 | 1,30 | 5,24 | 0,00 |
| fachowiec (4) | 0,61 | **10,06** | 0,86 | 0,91 | 0,86 | 0,28 | 0,41 | 1,26 | 1,40 | 0,89 | 1,53 | 0,04 |
| ogolny (5) | **1,25** | **1,00** | **0,88** | **1,46** | **0,81** | **0,20** | **1,09** | **0,98** | **0,92** | **0,79** | **1,32** | **0,08** |

**wypisy na 1000 maili**

| Temat (kampanie) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| promocja (9) | **0,66** | 0,74 | 0,85 | **0,82** | 0,90 | 0,88 | 0,91 | 0,80 | 0,90 | **0,26** | 0,96 | 0,82 |
| remont (8) | **0,68** | **0,84** | 0,82 | **0,23** | **0,52** | 0,25 | 0,38 | 0,95 | 0,36 | 0,77 | 0,42 | 0,91 |
| akcesoria (7) | 1,21 | 0,76 | 0,86 | 0,83 | **0,50** | 0,97 | **0,68** | 0,42 | 0,87 | **0,76** | 0,80 | 0,83 |
| premium (4) | 0,63 | 0,89 | **0,36** | 1,20 | 1,14 | 0,99 | 0,83 | 0,73 | 0,83 | 0,80 | 0,78 | 0,84 |
| fachowiec (4) | 0,97 | **0,33** | 0,83 | 0,85 | 0,57 | 0,87 | 0,76 | 0,77 | 0,88 | 0,96 | 0,83 | 0,78 |
| ogolny (5) | **0,48** | **0,75** | **0,80** | **0,73** | **0,71** | **0,88** | **0,78** | **0,87** | **0,94** | **0,91** | **0,61** | **0,96** |

**otwarcia, %**

| Temat (kampanie) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| promocja (9) | **17,5** | 16,3 | 15,2 | **12,6** | 13,7 | 11,7 | 11,6 | 14,0 | 12,1 | **23,0** | 13,8 | 8,3 |
| remont (8) | **18,5** | **16,4** | 16,5 | **22,3** | **19,2** | 22,9 | 22,5 | 13,8 | 24,0 | 12,1 | 19,8 | 8,5 |
| akcesoria (7) | 16,4 | 16,9 | 15,8 | 12,6 | **18,0** | 12,8 | **12,6** | 27,0 | 12,9 | **13,2** | 14,9 | 8,3 |
| premium (4) | 16,0 | 16,4 | **29,5** | 13,2 | 12,9 | 12,2 | 11,9 | 13,5 | 12,5 | 12,1 | 18,1 | 8,2 |
| fachowiec (4) | 15,3 | **33,2** | 14,7 | 11,7 | 12,4 | 11,8 | 11,4 | 13,2 | 11,8 | 11,5 | 13,4 | 8,1 |
| ogolny (5) | **16,1** | **17,6** | **16,6** | **12,9** | **13,6** | **13,1** | **12,9** | **14,5** | **13,1** | **12,7** | **14,5** | **9,0** |

**kliknięcia, %**

| Temat (kampanie) | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| promocja (9) | **1,91** | 1,31 | 1,22 | **1,16** | 1,32 | 0,86 | 0,87 | 1,29 | 1,05 | **3,96** | 1,19 | 0,69 |
| remont (8) | **1,88** | **1,30** | 1,60 | **3,86** | **2,66** | 3,32 | 3,43 | 1,23 | 4,70 | 1,08 | 2,62 | 0,72 |
| akcesoria (7) | 1,46 | 1,38 | 1,30 | 1,16 | **2,39** | 1,11 | **1,10** | 4,65 | 1,29 | **1,33** | 1,76 | 0,67 |
| premium (4) | 1,25 | 1,36 | **4,90** | 1,44 | 1,10 | 1,00 | 0,91 | 1,14 | 1,24 | 1,06 | 2,49 | 0,66 |
| fachowiec (4) | 1,26 | **5,57** | 1,09 | 1,01 | 1,01 | 0,93 | 0,92 | 1,08 | 0,99 | 0,88 | 1,12 | 0,67 |
| ogolny (5) | **1,26** | **1,44** | **1,36** | **1,00** | **1,04** | **0,88** | **1,11** | **1,23** | **1,05** | **1,00** | **1,15** | **0,75** |

### Tabela 8. Maile, których nowa polityka by nie wysłała (kampanie z pełnym oknem)

| Nowa polityka | Maile | Zakupy z UTM | Wypisy | Wartość razem, PLN | Wartość maila, PLN |
|---|---|---|---|---|---|
| wysłałaby (dopasowane) | 1 678 049 | 4 595 | 1 153 | 743 137 | 0,443 |
| nie wysłałaby (niedopasowane) | 3 845 320 | 5 862 | 3 059 | 834 826 | 0,217 |
| – w tym segmenty z kartą | 1 444 771 | 1 683 | 1 163 | 219 240 | 0,152 |
| – w tym S5, S7, S8, szum i bez segmentu | 2 400 549 | 4 179 | 1 896 | 615 586 | 0,256 |

**Maile, których polityka by nie wysłała, według grupy**

| Grupa | Maile | Zakupy z UTM | Wypisy | Wartość razem, PLN | Wartość maila, PLN (95%) |
|---|---|---|---|---|---|
| S0: Zwroty po zakupie | 30 220 | 28 | 30 | 2 909 | 0,096 (95%: 0,022 do 0,159) |
| S1: Salonowe zakupy wykonawcze | 300 799 | 331 | 234 | 42 699 | 0,142 (95%: 0,121 do 0,165) |
| S2: Salonowe koszyki premium | 234 367 | 250 | 197 | 30 864 | 0,132 (95%: 0,106 do 0,158) |
| S3: Promocyjne koszyki salonowe | 56 838 | 84 | 53 | 11 342 | 0,200 (95%: 0,147 do 0,256) |
| S4: Rzadcy kupujący online | 102 501 | 156 | 90 | 21 640 | 0,211 (95%: 0,167 do 0,265) |
| S5 (bez karty) | 255 025 | 154 | 192 | 13 836 | 0,054 (95%: 0,036 do 0,075) |
| S6: Jednorazowy salonowy koszyk | 284 688 | 338 | 200 | 46 301 | 0,163 (95%: 0,140 do 0,185) |
| S7 (bez karty) | 485 968 | 1 413 | 361 | 228 209 | 0,470 (95%: 0,440 do 0,500) |
| S8 (bez karty) | 463 974 | 2 219 | 347 | 374 315 | 0,807 (95%: 0,778 do 0,843) |
| S9: Promocyjne e-koszyki | 435 358 | 496 | 359 | 63 486 | 0,146 (95%: 0,127 do 0,162) |
| szum | 114 108 | 345 | 86 | 55 882 | 0,490 (95%: 0,426 do 0,550) |
| bez segmentu | 1 081 474 | 48 | 910 | −56 656 | −0,052 (95%: −0,056 do −0,048) |

### Tabela 9. Wartość maila (PLN): kampania × segment; pogrubione: dopasowane

| Kampania | Temat | S0 | S1 | S2 | S3 | S4 | S5 | S6 | S7 | S8 | S9 | szum | bez segmentu |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| M26-141 | promocja | **0,241** | 0,080 | 0,095 | **0,287** | 0,240 | −0,050 | −0,035 | 0,301 | 0,263 | **1,266** | 0,474 | −0,051 |
| M26-142 | remont | **0,182** | **0,098** | 0,253 | **1,673** | **0,507** | 0,297 | −0,006 | 0,237 | 2,891 | 0,195 | 1,215 | −0,074 |
| M26-143 | akcesoria | 0,078 | 0,119 | 0,204 | 0,250 | **0,671** | −0,015 | **−0,028** | 1,399 | 0,434 | **0,269** | 0,196 | −0,057 |
| M26-144 | remont | **0,020** | **0,069** | 0,215 | **1,832** | **0,894** | 0,202 | −0,041 | 0,244 | 2,932 | 0,139 | 1,366 | −0,053 |
| M26-145 | akcesoria | 0,180 | 0,117 | 0,076 | 0,195 | **0,773** | −0,142 | **−0,053** | 1,901 | 0,277 | **0,307** | 0,369 | −0,072 |
| M26-146 | akcesoria | 0,111 | 0,190 | 0,173 | 0,327 | **0,690** | −0,018 | **−0,040** | 1,383 | 0,257 | **0,379** | 0,605 | −0,069 |
| M26-147 | remont | **−0,004** | **0,189** | 0,065 | **1,500** | **0,535** | 0,265 | −0,040 | 0,267 | 2,947 | 0,199 | 0,951 | −0,065 |
| M26-148 | premium | −0,072 | 0,126 | **1,546** | 0,201 | 0,256 | −0,015 | −0,070 | 0,116 | 0,322 | 0,193 | 0,860 | −0,069 |
| M26-149 | ogolny | **0,087** | **0,269** | **0,162** | **0,284** | **0,012** | **−0,021** | **−0,064** | **0,210** | **0,190** | **0,117** | **0,227** | **−0,057** |
| M26-150 | promocja | **0,325** | 0,132 | 0,070 | **0,068** | 0,286 | −0,041 | −0,046 | 0,193 | 0,273 | **1,520** | 0,163 | −0,049 |
| M26-151 | premium | 0,019 | 0,162 | **1,356** | 0,278 | 0,107 | 0,017 | −0,046 | 0,122 | 0,327 | 0,127 | 1,146 | −0,042 |
| M26-152 | premium | −0,038 | 0,048 | **1,529** | 0,265 | 0,110 | −0,043 | −0,070 | 0,166 | 0,504 | 0,196 | 0,639 | −0,058 |
| M26-153 | premium | 0,267 | 0,181 | **1,249** | 0,402 | 0,118 | −0,009 | −0,052 | 0,184 | 0,359 | 0,188 | 0,906 | −0,070 |
| M26-154 | promocja | **0,526** | 0,310 | 0,150 | **0,312** | 0,076 | 0,016 | −0,063 | 0,247 | 0,251 | **1,483** | 0,041 | −0,056 |
| M26-155 | akcesoria | 0,232 | 0,140 | 0,042 | 0,163 | **0,773** | −0,049 | **−0,051** | 1,619 | 0,350 | **0,344** | 0,308 | −0,052 |
| M26-156 | promocja | **0,265** | 0,146 | 0,223 | **0,198** | 0,211 | −0,080 | −0,093 | 0,195 | 0,288 | **1,305** | −0,010 | −0,061 |
| M26-157 | fachowiec | 0,108 | **1,934** | 0,026 | 0,115 | 0,146 | −0,018 | −0,057 | 0,201 | 0,322 | 0,058 | 0,129 | −0,062 |
| M26-158 | remont | **0,019** | **0,082** | 0,115 | **1,371** | **0,790** | 0,318 | −0,016 | 0,065 | 2,781 | 0,224 | 1,005 | −0,060 |
| M26-159 | akcesoria | −0,014 | 0,174 | 0,139 | 0,150 | **0,860** | 0,050 | **−0,063** | 1,573 | 0,296 | **0,286** | 0,746 | −0,064 |
| M26-160 | promocja | **0,052** | 0,175 | −0,027 | **0,050** | 0,321 | −0,032 | −0,057 | 0,175 | 0,150 | **1,320** | 0,104 | −0,054 |
| M26-161 | remont | **0,019** | **0,095** | 0,186 | **1,557** | **0,669** | 0,234 | −0,039 | 0,228 | 2,865 | 0,122 | 0,931 | −0,057 |
| M26-162 | akcesoria | −0,014 | 0,196 | 0,267 | 0,162 | **1,031** | 0,016 | **−0,041** | 1,499 | 0,279 | **0,228** | 0,478 | −0,043 |
| M26-163 | fachowiec | −0,069 | **1,781** | 0,184 | 0,149 | 0,026 | −0,073 | −0,033 | 0,181 | 0,169 | 0,154 | 0,241 | −0,044 |
| M26-164 | remont | **−0,037** | **0,062** | 0,234 | **1,014** | **1,053** | 0,099 | 0,035 | 0,209 | 2,923 | 0,102 | 0,489 | −0,076 |
| M26-165 | promocja | **0,106** | 0,057 | 0,079 | **0,290** | 0,400 | −0,062 | 0,041 | 0,219 | 0,246 | **1,415** | 0,234 | −0,046 |
| M26-166 | fachowiec | −0,036 | **1,783** | 0,053 | 0,084 | 0,150 | −0,062 | 0,010 | 0,196 | 0,175 | 0,035 | 0,321 | −0,061 |
| M26-167 | promocja | **0,659** | 0,081 | 0,098 | **0,155** | 0,347 | −0,023 | 0,118 | 0,162 | 0,165 | **1,235** | 0,258 | −0,025 |
| M26-168 | promocja | **0,678** | 0,112 | 0,111 | **0,190** | 0,226 | 0,079 | 0,168 | 0,060 | 0,097 | **1,229** | 0,202 | −0,049 |
| M26-169 | promocja | **0,256** | 0,143 | 0,052 | **0,195** | 0,434 | −0,080 | 0,112 | 0,178 | 0,093 | **1,276** | 0,040 | −0,026 |
| M26-170 | remont | **0,104** | **0,162** | 0,259 | **1,241** | **1,293** | 0,559 | 2,133 | 0,102 | 1,091 | 0,093 | 0,238 | −0,041 |
| M26-171 | ogolny | **0,276** | **0,098** | **0,148** | **0,131** | **0,137** | **−0,037** | **0,168** | **0,056** | **0,040** | **0,080** | **0,108** | **−0,064** |
| M26-172 | remont | **1,134** | **0,219** | 0,158 | **1,689** | **1,172** | 0,358 | 1,892 | 0,011 | 1,272 | 0,189 | 0,601 | 0,000 |
| M26-173 | ogolny | **0,339** | **0,089** | **0,084** | **0,241** | **0,154** | **−0,023** | **0,249** | **0,064** | **0,090** | **0,039** | **0,206** | **−0,053** |
| M26-174 | fachowiec | 0,157 | **1,643** | 0,118 | 0,066 | 0,125 | 0,103 | 0,152 | 0,107 | 0,088 | 0,122 | 0,169 | −0,032 |
| M26-175 | ogolny | **0,103** | **0,036** | **0,092** | **0,177** | **0,050** | **−0,025** | **0,197** | **0,105** | **0,071** | **0,073** | **0,340** | **−0,058** |
| M26-176 | akcesoria | 0,517 | 0,152 | 0,073 | 0,194 | **0,934** | −0,077 | **0,397** | 1,321 | 0,130 | **0,247** | 0,333 | −0,044 |
| M26-177 | ogolny | **0,134** | **0,138** | **0,015** | **0,217** | **0,110** | **−0,033** | **0,137** | **0,135** | **0,107** | **0,080** | **0,088** | **−0,039** |
| M26-178 * | premium | 0,717 | 0,141 | **1,359** | 0,240 | 0,266 | 0,005 | 0,394 | 0,090 | 0,196 | 0,132 | 0,730 | −0,027 |
| M26-179 * | remont | **1,032** | **0,116** | 0,154 | **1,579** | **1,542** | 0,448 | 2,066 | 0,104 | 1,232 | 0,152 | 0,430 | 0,002 |

\* niepełne okno 7 dni (dane kończą się 2026-09-30).

### Tabela 10. Kampania × segment: wszystkie miary

| Kampania | Temat | Grupa | Dopasowany | Maile | Otwarcia, % | Kliknięcia, % | Zakupy z UTM na 1000 | Wypisy na 1000 | Wartość maila, PLN |
|---|---|---|---|---|---|---|---|---|---|
| M26-141 | promocja | S0: Zwroty po zakupie | tak | 1 928 | 18,62 | 1,56 | 1,56 | 0,52 | 0,241 |
| M26-141 | promocja | S1: Salonowe zakupy wykonawcze | nie | 14 847 | 17,28 | 1,37 | 0,74 | 0,74 | 0,080 |
| M26-141 | promocja | S2: Salonowe koszyki premium | nie | 8 219 | 16,10 | 1,27 | 0,73 | 0,49 | 0,095 |
| M26-141 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 715 | 12,76 | 1,13 | 1,62 | 0,00 | 0,287 |
| M26-141 | promocja | S4: Rzadcy kupujący online | nie | 5 809 | 14,25 | 1,36 | 1,55 | 0,52 | 0,240 |
| M26-141 | promocja | S5 (bez karty) | nie | 7 703 | 12,36 | 0,82 | 0,13 | 1,04 | −0,050 |
| M26-141 | promocja | S6: Jednorazowy salonowy koszyk | nie | 10 895 | 11,82 | 1,10 | 0,00 | 0,46 | −0,035 |
| M26-141 | promocja | S7 (bez karty) | nie | 14 976 | 14,43 | 1,33 | 1,87 | 0,47 | 0,301 |
| M26-141 | promocja | S8 (bez karty) | nie | 14 501 | 12,65 | 1,19 | 1,79 | 0,83 | 0,263 |
| M26-141 | promocja | S9: Promocyjne e-koszyki | tak | 26 749 | 24,24 | 4,11 | 7,14 | 0,22 | 1,266 |
| M26-141 | promocja | szum | nie | 3 485 | 14,89 | 1,23 | 2,87 | 0,57 | 0,474 |
| M26-141 | promocja | bez segmentu | nie | 32 477 | 8,55 | 0,77 | 0,00 | 0,71 | −0,051 |
| M26-142 | remont | S0: Zwroty po zakupie | tak | 1 935 | 18,60 | 2,12 | 1,03 | 0,00 | 0,182 |
| M26-142 | remont | S1: Salonowe zakupy wykonawcze | tak | 14 858 | 17,16 | 1,34 | 0,94 | 1,01 | 0,098 |
| M26-142 | remont | S2: Salonowe koszyki premium | nie | 8 228 | 17,46 | 1,79 | 1,70 | 0,73 | 0,253 |
| M26-142 | remont | S3: Promocyjne koszyki salonowe | tak | 3 717 | 23,19 | 3,90 | 9,42 | 0,27 | 1,673 |
| M26-142 | remont | S4: Rzadcy kupujący online | tak | 5 819 | 20,35 | 2,72 | 3,09 | 0,69 | 0,507 |
| M26-142 | remont | S5 (bez karty) | nie | 7 713 | 24,06 | 3,66 | 1,82 | 0,39 | 0,297 |
| M26-142 | remont | S6: Jednorazowy salonowy koszyk | nie | 10 913 | 22,78 | 3,23 | 0,09 | 0,27 | −0,006 |
| M26-142 | remont | S7 (bez karty) | nie | 14 992 | 14,61 | 1,39 | 1,73 | 1,07 | 0,237 |
| M26-142 | remont | S8 (bez karty) | nie | 14 498 | 25,07 | 5,33 | 16,21 | 0,34 | 2,891 |
| M26-142 | remont | S9: Promocyjne e-koszyki | nie | 26 785 | 12,72 | 1,09 | 1,38 | 0,75 | 0,195 |
| M26-142 | remont | szum | nie | 3 489 | 20,87 | 3,10 | 6,88 | 0,29 | 1,215 |
| M26-142 | remont | bez segmentu | nie | 32 528 | 8,82 | 0,68 | 0,00 | 1,05 | −0,074 |
| M26-143 | akcesoria | S0: Zwroty po zakupie | nie | 1 945 | 15,73 | 1,54 | 1,03 | 1,54 | 0,078 |
| M26-143 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 14 874 | 17,51 | 1,55 | 1,01 | 0,87 | 0,119 |
| M26-143 | akcesoria | S2: Salonowe koszyki premium | nie | 8 238 | 16,63 | 1,38 | 1,34 | 0,49 | 0,204 |
| M26-143 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 723 | 13,43 | 1,34 | 1,61 | 0,54 | 0,250 |
| M26-143 | akcesoria | S4: Rzadcy kupujący online | tak | 5 834 | 18,75 | 2,26 | 3,94 | 0,51 | 0,671 |
| M26-143 | akcesoria | S5 (bez karty) | nie | 7 737 | 13,30 | 1,10 | 0,13 | 0,52 | −0,015 |
| M26-143 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 10 944 | 13,08 | 1,07 | 0,00 | 0,37 | −0,028 |
| M26-143 | akcesoria | S7 (bez karty) | nie | 14 999 | 28,15 | 4,98 | 8,07 | 0,73 | 1,399 |
| M26-143 | akcesoria | S8 (bez karty) | nie | 14 503 | 13,35 | 1,53 | 2,90 | 1,24 | 0,434 |
| M26-143 | akcesoria | S9: Promocyjne e-koszyki | tak | 26 809 | 13,58 | 1,37 | 1,87 | 0,93 | 0,269 |
| M26-143 | akcesoria | szum | nie | 3 496 | 15,10 | 1,43 | 1,43 | 0,86 | 0,196 |
| M26-143 | akcesoria | bez segmentu | nie | 32 608 | 8,70 | 0,71 | 0,00 | 0,80 | −0,057 |
| M26-144 | remont | S0: Zwroty po zakupie | tak | 1 948 | 18,69 | 1,64 | 0,51 | 1,03 | 0,020 |
| M26-144 | remont | S1: Salonowe zakupy wykonawcze | tak | 14 882 | 16,62 | 1,30 | 0,81 | 1,08 | 0,069 |
| M26-144 | remont | S2: Salonowe koszyki premium | nie | 8 249 | 16,46 | 1,65 | 1,58 | 0,97 | 0,215 |
| M26-144 | remont | S3: Promocyjne koszyki salonowe | tak | 3 726 | 23,16 | 3,70 | 10,20 | 0,00 | 1,832 |
| M26-144 | remont | S4: Rzadcy kupujący online | tak | 5 843 | 19,15 | 2,40 | 5,31 | 0,86 | 0,894 |
| M26-144 | remont | S5 (bez karty) | nie | 7 746 | 23,39 | 3,11 | 1,29 | 0,39 | 0,202 |
| M26-144 | remont | S6: Jednorazowy salonowy koszyk | nie | 10 970 | 22,65 | 3,37 | 0,00 | 0,55 | −0,041 |
| M26-144 | remont | S7 (bez karty) | nie | 15 003 | 14,09 | 1,19 | 1,60 | 0,60 | 0,244 |
| M26-144 | remont | S8 (bez karty) | nie | 14 492 | 25,21 | 5,00 | 16,49 | 0,48 | 2,932 |
| M26-144 | remont | S9: Promocyjne e-koszyki | nie | 26 815 | 12,58 | 1,16 | 1,04 | 0,67 | 0,139 |
| M26-144 | remont | szum | nie | 3 498 | 19,81 | 2,72 | 7,72 | 0,29 | 1,366 |
| M26-144 | remont | bez segmentu | nie | 32 673 | 8,54 | 0,74 | 0,00 | 0,73 | −0,053 |
| M26-145 | akcesoria | S0: Zwroty po zakupie | nie | 1 952 | 16,75 | 0,92 | 1,02 | 0,00 | 0,180 |
| M26-145 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 14 888 | 17,13 | 1,34 | 1,07 | 1,07 | 0,117 |
| M26-145 | akcesoria | S2: Salonowe koszyki premium | nie | 8 256 | 15,02 | 1,43 | 0,85 | 1,09 | 0,076 |
| M26-145 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 735 | 13,31 | 1,23 | 1,61 | 1,34 | 0,195 |
| M26-145 | akcesoria | S4: Rzadcy kupujący online | tak | 5 851 | 18,78 | 2,46 | 4,44 | 0,34 | 0,773 |
| M26-145 | akcesoria | S5 (bez karty) | nie | 7 762 | 13,42 | 1,37 | 0,00 | 2,06 | −0,142 |
| M26-145 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 10 995 | 12,11 | 0,91 | 0,00 | 0,73 | −0,053 |
| M26-145 | akcesoria | S7 (bez karty) | nie | 15 013 | 28,08 | 4,92 | 10,66 | 0,20 | 1,901 |
| M26-145 | akcesoria | S8 (bez karty) | nie | 14 493 | 13,28 | 1,38 | 1,79 | 0,62 | 0,277 |
| M26-145 | akcesoria | S9: Promocyjne e-koszyki | tak | 26 830 | 13,71 | 1,40 | 1,98 | 0,67 | 0,307 |
| M26-145 | akcesoria | szum | nie | 3 503 | 15,13 | 2,03 | 2,28 | 0,57 | 0,369 |
| M26-145 | akcesoria | bez segmentu | nie | 32 729 | 8,52 | 0,68 | 0,00 | 1,01 | −0,072 |
| M26-146 | akcesoria | S0: Zwroty po zakupie | nie | 1 960 | 17,09 | 1,84 | 1,02 | 1,02 | 0,111 |
| M26-146 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 14 907 | 17,43 | 1,41 | 1,48 | 1,07 | 0,190 |
| M26-146 | akcesoria | S2: Salonowe koszyki premium | nie | 8 268 | 15,95 | 1,32 | 1,21 | 0,60 | 0,173 |
| M26-146 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 738 | 12,44 | 1,04 | 2,14 | 0,80 | 0,327 |
| M26-146 | akcesoria | S4: Rzadcy kupujący online | tak | 5 871 | 19,01 | 2,30 | 3,92 | 0,17 | 0,690 |
| M26-146 | akcesoria | S5 (bez karty) | nie | 7 781 | 12,67 | 1,02 | 0,26 | 0,90 | −0,018 |
| M26-146 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 11 037 | 12,70 | 1,26 | 0,00 | 0,54 | −0,040 |
| M26-146 | akcesoria | S7 (bez karty) | nie | 15 041 | 27,33 | 4,49 | 7,98 | 0,73 | 1,383 |
| M26-146 | akcesoria | S8 (bez karty) | nie | 14 495 | 13,27 | 1,39 | 1,86 | 1,10 | 0,257 |
| M26-146 | akcesoria | S9: Promocyjne e-koszyki | tak | 26 860 | 13,44 | 1,30 | 2,42 | 0,78 | 0,379 |
| M26-146 | akcesoria | szum | nie | 3 511 | 14,73 | 1,77 | 3,70 | 0,85 | 0,605 |
| M26-146 | akcesoria | bez segmentu | nie | 32 808 | 8,17 | 0,63 | 0,00 | 0,98 | −0,069 |
| M26-147 | remont | S0: Zwroty po zakupie | tak | 1 964 | 18,38 | 1,93 | 0,00 | 0,00 | −0,004 |
| M26-147 | remont | S1: Salonowe zakupy wykonawcze | tak | 14 913 | 16,84 | 1,35 | 1,27 | 0,54 | 0,189 |
| M26-147 | remont | S2: Salonowe koszyki premium | nie | 8 273 | 16,90 | 1,67 | 0,97 | 1,57 | 0,065 |
| M26-147 | remont | S3: Promocyjne koszyki salonowe | tak | 3 741 | 23,47 | 4,62 | 8,55 | 0,53 | 1,500 |
| M26-147 | remont | S4: Rzadcy kupujący online | tak | 5 885 | 20,36 | 2,65 | 3,06 | 0,17 | 0,535 |
| M26-147 | remont | S5 (bez karty) | nie | 7 795 | 23,18 | 3,12 | 1,54 | 0,13 | 0,265 |
| M26-147 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 071 | 23,08 | 3,26 | 0,00 | 0,54 | −0,040 |
| M26-147 | remont | S7 (bez karty) | nie | 15 053 | 13,96 | 1,33 | 1,73 | 0,60 | 0,267 |
| M26-147 | remont | S8 (bez karty) | nie | 14 489 | 24,53 | 5,05 | 16,50 | 0,28 | 2,947 |
| M26-147 | remont | S9: Promocyjne e-koszyki | nie | 26 875 | 12,70 | 1,21 | 1,38 | 0,67 | 0,199 |
| M26-147 | remont | szum | nie | 3 512 | 20,42 | 3,16 | 5,41 | 0,28 | 0,951 |
| M26-147 | remont | bez segmentu | nie | 32 857 | 8,76 | 0,71 | 0,00 | 0,91 | −0,065 |
| M26-148 | premium | S0: Zwroty po zakupie | nie | 1 971 | 15,83 | 1,22 | 0,00 | 1,01 | −0,072 |
| M26-148 | premium | S1: Salonowe zakupy wykonawcze | nie | 14 922 | 17,00 | 1,42 | 1,07 | 0,94 | 0,126 |
| M26-148 | premium | S2: Salonowe koszyki premium | tak | 8 273 | 30,53 | 4,87 | 8,70 | 0,24 | 1,546 |
| M26-148 | premium | S3: Promocyjne koszyki salonowe | nie | 3 748 | 12,30 | 1,33 | 2,13 | 2,67 | 0,201 |
| M26-148 | premium | S4: Rzadcy kupujący online | nie | 5 893 | 13,07 | 1,41 | 1,70 | 0,68 | 0,256 |
| M26-148 | premium | S5 (bez karty) | nie | 7 812 | 12,26 | 1,08 | 0,13 | 0,51 | −0,015 |
| M26-148 | premium | S6: Jednorazowy salonowy koszyk | nie | 11 091 | 11,75 | 0,83 | 0,00 | 0,99 | −0,070 |
| M26-148 | premium | S7 (bez karty) | nie | 15 064 | 13,91 | 1,12 | 1,06 | 1,06 | 0,116 |
| M26-148 | premium | S8 (bez karty) | nie | 14 498 | 11,77 | 1,03 | 2,07 | 0,69 | 0,322 |
| M26-148 | premium | S9: Promocyjne e-koszyki | nie | 26 894 | 12,40 | 1,05 | 1,30 | 0,56 | 0,193 |
| M26-148 | premium | szum | nie | 3 519 | 17,50 | 2,16 | 5,12 | 0,85 | 0,860 |
| M26-148 | premium | bez segmentu | nie | 32 893 | 8,18 | 0,64 | 0,00 | 0,97 | −0,069 |
| M26-149 | ogolny | S0: Zwroty po zakupie | tak | 1 978 | 15,52 | 1,62 | 0,51 | 0,00 | 0,087 |
| M26-149 | ogolny | S1: Salonowe zakupy wykonawcze | tak | 14 947 | 18,12 | 1,59 | 1,74 | 0,60 | 0,269 |
| M26-149 | ogolny | S2: Salonowe koszyki premium | tak | 8 284 | 16,62 | 1,67 | 1,33 | 1,09 | 0,162 |
| M26-149 | ogolny | S3: Promocyjne koszyki salonowe | tak | 3 749 | 13,84 | 1,20 | 1,60 | 0,00 | 0,284 |
| M26-149 | ogolny | S4: Rzadcy kupujący online | tak | 5 902 | 14,00 | 1,05 | 0,34 | 0,68 | 0,012 |
| M26-149 | ogolny | S5 (bez karty) | tak | 7 828 | 12,98 | 0,91 | 0,38 | 1,28 | −0,021 |
| M26-149 | ogolny | S6: Jednorazowy salonowy koszyk | tak | 11 125 | 13,44 | 1,01 | 0,00 | 0,90 | −0,064 |
| M26-149 | ogolny | S7 (bez karty) | tak | 15 086 | 14,64 | 1,29 | 1,46 | 0,73 | 0,210 |
| M26-149 | ogolny | S8 (bez karty) | tak | 14 507 | 13,59 | 1,08 | 1,52 | 1,17 | 0,190 |
| M26-149 | ogolny | S9: Promocyjne e-koszyki | tak | 26 928 | 13,18 | 1,13 | 1,00 | 0,89 | 0,117 |
| M26-149 | ogolny | szum | tak | 3 517 | 15,67 | 1,45 | 1,71 | 1,14 | 0,227 |
| M26-149 | ogolny | bez segmentu | tak | 32 991 | 9,11 | 0,75 | 0,00 | 0,79 | −0,057 |
| M26-150 | promocja | S0: Zwroty po zakupie | tak | 1 984 | 17,29 | 1,71 | 2,02 | 0,50 | 0,325 |
| M26-150 | promocja | S1: Salonowe zakupy wykonawcze | nie | 14 956 | 16,88 | 1,26 | 1,00 | 0,67 | 0,132 |
| M26-150 | promocja | S2: Salonowe koszyki premium | nie | 8 287 | 15,16 | 1,35 | 0,72 | 0,84 | 0,070 |
| M26-150 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 757 | 12,11 | 1,14 | 0,80 | 1,06 | 0,068 |
| M26-150 | promocja | S4: Rzadcy kupujący online | nie | 5 912 | 13,73 | 1,37 | 1,86 | 0,68 | 0,286 |
| M26-150 | promocja | S5 (bez karty) | nie | 7 840 | 11,95 | 0,83 | 0,13 | 0,89 | −0,041 |
| M26-150 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 148 | 11,84 | 0,72 | 0,00 | 0,63 | −0,046 |
| M26-150 | promocja | S7 (bez karty) | nie | 15 095 | 14,02 | 1,38 | 1,39 | 0,79 | 0,193 |
| M26-150 | promocja | S8 (bez karty) | nie | 14 505 | 12,26 | 1,23 | 2,00 | 1,24 | 0,273 |
| M26-150 | promocja | S9: Promocyjne e-koszyki | tak | 26 946 | 23,53 | 4,26 | 8,54 | 0,19 | 1,520 |
| M26-150 | promocja | szum | nie | 3 519 | 13,87 | 1,36 | 1,14 | 0,57 | 0,163 |
| M26-150 | promocja | bez segmentu | nie | 33 049 | 8,39 | 0,65 | 0,00 | 0,67 | −0,049 |
| M26-151 | premium | S0: Zwroty po zakupie | nie | 1 985 | 16,68 | 1,36 | 0,50 | 1,01 | 0,019 |
| M26-151 | premium | S1: Salonowe zakupy wykonawcze | nie | 14 961 | 16,18 | 1,32 | 1,07 | 0,40 | 0,162 |
| M26-151 | premium | S2: Salonowe koszyki premium | tak | 8 291 | 29,35 | 4,98 | 7,60 | 0,12 | 1,356 |
| M26-151 | premium | S3: Promocyjne koszyki salonowe | nie | 3 759 | 14,15 | 1,60 | 1,86 | 0,80 | 0,278 |
| M26-151 | premium | S4: Rzadcy kupujący online | nie | 5 924 | 12,76 | 0,89 | 1,18 | 1,52 | 0,107 |
| M26-151 | premium | S5 (bez karty) | nie | 7 854 | 12,31 | 0,97 | 0,64 | 1,40 | 0,017 |
| M26-151 | premium | S6: Jednorazowy salonowy koszyk | nie | 11 184 | 11,93 | 1,14 | 0,00 | 0,63 | −0,046 |
| M26-151 | premium | S7 (bez karty) | nie | 15 101 | 13,30 | 1,22 | 0,99 | 0,79 | 0,122 |
| M26-151 | premium | S8 (bez karty) | nie | 14 494 | 12,62 | 1,25 | 2,28 | 1,17 | 0,327 |
| M26-151 | premium | S9: Promocyjne e-koszyki | nie | 26 987 | 12,01 | 1,12 | 1,07 | 0,93 | 0,127 |
| M26-151 | premium | szum | nie | 3 522 | 18,00 | 2,75 | 6,81 | 1,14 | 1,146 |
| M26-151 | premium | bez segmentu | nie | 33 105 | 8,28 | 0,69 | 0,00 | 0,57 | −0,042 |
| M26-152 | premium | S0: Zwroty po zakupie | nie | 1 989 | 16,09 | 1,06 | 0,00 | 0,50 | −0,038 |
| M26-152 | premium | S1: Salonowe zakupy wykonawcze | nie | 14 989 | 16,03 | 1,33 | 0,73 | 1,20 | 0,048 |
| M26-152 | premium | S2: Salonowe koszyki premium | tak | 8 311 | 29,58 | 5,08 | 8,78 | 0,72 | 1,529 |
| M26-152 | premium | S3: Promocyjne koszyki salonowe | nie | 3 767 | 13,38 | 1,57 | 1,59 | 0,27 | 0,265 |
| M26-152 | premium | S4: Rzadcy kupujący online | nie | 5 935 | 12,15 | 0,99 | 1,01 | 1,01 | 0,110 |
| M26-152 | premium | S5 (bez karty) | nie | 7 872 | 12,65 | 1,16 | 0,25 | 1,27 | −0,043 |
| M26-152 | premium | S6: Jednorazowy salonowy koszyk | nie | 11 226 | 12,22 | 0,86 | 0,00 | 0,98 | −0,070 |
| M26-152 | premium | S7 (bez karty) | nie | 15 118 | 13,43 | 1,06 | 1,19 | 0,66 | 0,166 |
| M26-152 | premium | S8 (bez karty) | nie | 14 500 | 12,66 | 1,36 | 3,10 | 0,76 | 0,504 |
| M26-152 | premium | S9: Promocyjne e-koszyki | nie | 27 018 | 12,17 | 1,04 | 1,44 | 0,89 | 0,196 |
| M26-152 | premium | szum | nie | 3 533 | 18,96 | 2,66 | 3,68 | 0,28 | 0,639 |
| M26-152 | premium | bez segmentu | nie | 33 212 | 8,11 | 0,64 | 0,00 | 0,81 | −0,058 |
| M26-153 | premium | S0: Zwroty po zakupie | nie | 1 995 | 15,29 | 1,35 | 1,50 | 0,00 | 0,267 |
| M26-153 | premium | S1: Salonowe zakupy wykonawcze | nie | 14 990 | 16,43 | 1,37 | 1,40 | 1,00 | 0,181 |
| M26-153 | premium | S2: Salonowe koszyki premium | tak | 8 316 | 28,43 | 4,67 | 7,09 | 0,36 | 1,249 |
| M26-153 | premium | S3: Promocyjne koszyki salonowe | nie | 3 778 | 12,84 | 1,27 | 2,65 | 1,06 | 0,402 |
| M26-153 | premium | S4: Rzadcy kupujący online | nie | 5 947 | 13,75 | 1,11 | 1,18 | 1,35 | 0,118 |
| M26-153 | premium | S5 (bez karty) | nie | 7 882 | 11,71 | 0,80 | 0,25 | 0,76 | −0,009 |
| M26-153 | premium | S6: Jednorazowy salonowy koszyk | nie | 11 234 | 11,73 | 0,79 | 0,00 | 0,71 | −0,052 |
| M26-153 | premium | S7 (bez karty) | nie | 15 132 | 13,17 | 1,14 | 1,19 | 0,40 | 0,184 |
| M26-153 | premium | S8 (bez karty) | nie | 14 501 | 13,10 | 1,32 | 2,28 | 0,69 | 0,359 |
| M26-153 | premium | S9: Promocyjne e-koszyki | nie | 27 045 | 11,95 | 1,04 | 1,37 | 0,81 | 0,188 |
| M26-153 | premium | szum | nie | 3 538 | 17,92 | 2,40 | 5,37 | 0,85 | 0,906 |
| M26-153 | premium | bez segmentu | nie | 33 269 | 8,32 | 0,68 | 0,00 | 0,99 | −0,070 |
| M26-154 | promocja | S0: Zwroty po zakupie | tak | 1 997 | 19,33 | 1,95 | 3,51 | 1,50 | 0,526 |
| M26-154 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 001 | 16,68 | 1,43 | 2,07 | 0,87 | 0,310 |
| M26-154 | promocja | S2: Salonowe koszyki premium | nie | 8 329 | 15,14 | 1,19 | 1,08 | 0,60 | 0,150 |
| M26-154 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 780 | 12,41 | 1,16 | 1,85 | 0,26 | 0,312 |
| M26-154 | promocja | S4: Rzadcy kupujący online | nie | 5 957 | 13,01 | 1,31 | 1,01 | 1,51 | 0,076 |
| M26-154 | promocja | S5 (bez karty) | nie | 7 893 | 11,15 | 0,70 | 0,25 | 0,38 | 0,016 |
| M26-154 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 263 | 12,18 | 0,85 | 0,00 | 0,89 | −0,063 |
| M26-154 | promocja | S7 (bez karty) | nie | 15 149 | 13,93 | 1,37 | 1,72 | 0,86 | 0,247 |
| M26-154 | promocja | S8 (bez karty) | nie | 14 500 | 11,92 | 1,05 | 1,72 | 0,83 | 0,251 |
| M26-154 | promocja | S9: Promocyjne e-koszyki | tak | 27 064 | 23,20 | 3,87 | 8,39 | 0,33 | 1,483 |
| M26-154 | promocja | szum | nie | 3 543 | 12,42 | 1,04 | 0,56 | 0,85 | 0,041 |
| M26-154 | promocja | bez segmentu | nie | 33 324 | 8,34 | 0,62 | 0,00 | 0,78 | −0,056 |
| M26-155 | akcesoria | S0: Zwroty po zakupie | nie | 2 002 | 16,58 | 1,70 | 1,50 | 0,50 | 0,232 |
| M26-155 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 15 021 | 16,65 | 1,25 | 1,00 | 0,53 | 0,140 |
| M26-155 | akcesoria | S2: Salonowe koszyki premium | nie | 8 342 | 16,18 | 1,25 | 0,48 | 0,60 | 0,042 |
| M26-155 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 788 | 11,93 | 1,14 | 1,32 | 1,06 | 0,163 |
| M26-155 | akcesoria | S4: Rzadcy kupujący online | tak | 5 966 | 17,73 | 2,46 | 4,69 | 1,01 | 0,773 |
| M26-155 | akcesoria | S5 (bez karty) | nie | 7 926 | 12,84 | 1,14 | 0,13 | 1,01 | −0,049 |
| M26-155 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 11 291 | 12,77 | 1,08 | 0,00 | 0,71 | −0,051 |
| M26-155 | akcesoria | S7 (bez karty) | nie | 15 157 | 26,58 | 4,66 | 9,24 | 0,59 | 1,619 |
| M26-155 | akcesoria | S8 (bez karty) | nie | 14 497 | 12,26 | 1,32 | 2,28 | 0,83 | 0,350 |
| M26-155 | akcesoria | S9: Promocyjne e-koszyki | tak | 27 122 | 13,35 | 1,36 | 2,14 | 0,55 | 0,344 |
| M26-155 | akcesoria | szum | nie | 3 547 | 14,60 | 1,64 | 2,26 | 1,41 | 0,308 |
| M26-155 | akcesoria | bez segmentu | nie | 33 427 | 8,26 | 0,68 | 0,00 | 0,72 | −0,052 |
| M26-156 | promocja | S0: Zwroty po zakupie | tak | 2 005 | 16,16 | 2,04 | 1,50 | 0,00 | 0,265 |
| M26-156 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 036 | 16,38 | 1,46 | 1,13 | 0,80 | 0,146 |
| M26-156 | promocja | S2: Salonowe koszyki premium | nie | 8 345 | 15,18 | 1,33 | 1,44 | 0,48 | 0,223 |
| M26-156 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 790 | 12,45 | 1,08 | 1,32 | 0,53 | 0,198 |
| M26-156 | promocja | S4: Rzadcy kupujący online | nie | 5 973 | 13,03 | 1,04 | 1,51 | 0,84 | 0,211 |
| M26-156 | promocja | S5 (bez karty) | nie | 7 937 | 11,47 | 0,86 | 0,00 | 1,13 | −0,080 |
| M26-156 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 321 | 11,45 | 0,72 | 0,00 | 1,32 | −0,093 |
| M26-156 | promocja | S7 (bez karty) | nie | 15 163 | 14,08 | 1,21 | 1,45 | 0,92 | 0,195 |
| M26-156 | promocja | S8 (bez karty) | nie | 14 497 | 12,24 | 1,11 | 1,93 | 0,83 | 0,288 |
| M26-156 | promocja | S9: Promocyjne e-koszyki | tak | 27 147 | 23,00 | 3,93 | 7,37 | 0,26 | 1,305 |
| M26-156 | promocja | szum | nie | 3 549 | 13,52 | 1,41 | 0,28 | 0,85 | −0,010 |
| M26-156 | promocja | bez segmentu | nie | 33 492 | 8,67 | 0,77 | 0,03 | 0,93 | −0,061 |
| M26-157 | fachowiec | S0: Zwroty po zakupie | nie | 2 010 | 15,77 | 1,44 | 1,00 | 1,00 | 0,108 |
| M26-157 | fachowiec | S1: Salonowe zakupy wykonawcze | tak | 15 037 | 33,78 | 5,75 | 10,84 | 0,20 | 1,934 |
| M26-157 | fachowiec | S2: Salonowe koszyki premium | nie | 8 358 | 15,10 | 0,91 | 0,48 | 0,84 | 0,026 |
| M26-157 | fachowiec | S3: Promocyjne koszyki salonowe | nie | 3 792 | 11,97 | 1,08 | 1,05 | 1,05 | 0,115 |
| M26-157 | fachowiec | S4: Rzadcy kupujący online | nie | 5 987 | 12,16 | 1,05 | 0,84 | 0,00 | 0,146 |
| M26-157 | fachowiec | S5 (bez karty) | nie | 7 947 | 12,07 | 0,81 | 0,25 | 0,88 | −0,018 |
| M26-157 | fachowiec | S6: Jednorazowy salonowy koszyk | nie | 11 339 | 11,50 | 0,90 | 0,00 | 0,79 | −0,057 |
| M26-157 | fachowiec | S7 (bez karty) | nie | 15 166 | 13,38 | 1,08 | 1,38 | 0,66 | 0,201 |
| M26-157 | fachowiec | S8 (bez karty) | nie | 14 497 | 11,90 | 1,08 | 2,07 | 0,69 | 0,322 |
| M26-157 | fachowiec | S9: Promocyjne e-koszyki | nie | 27 184 | 11,65 | 0,86 | 0,66 | 0,85 | 0,058 |
| M26-157 | fachowiec | szum | nie | 3 553 | 13,43 | 1,13 | 0,84 | 0,28 | 0,129 |
| M26-157 | fachowiec | bez segmentu | nie | 33 564 | 8,11 | 0,66 | 0,00 | 0,86 | −0,062 |
| M26-158 | remont | S0: Zwroty po zakupie | tak | 2 023 | 18,59 | 1,68 | 0,49 | 0,99 | 0,019 |
| M26-158 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 070 | 16,76 | 1,41 | 0,80 | 0,86 | 0,082 |
| M26-158 | remont | S2: Salonowe koszyki premium | nie | 8 369 | 16,33 | 1,55 | 0,84 | 0,48 | 0,115 |
| M26-158 | remont | S3: Promocyjne koszyki salonowe | tak | 3 796 | 22,15 | 3,69 | 7,64 | 0,00 | 1,371 |
| M26-158 | remont | S4: Rzadcy kupujący online | tak | 6 013 | 18,63 | 2,64 | 4,66 | 0,67 | 0,790 |
| M26-158 | remont | S5 (bez karty) | nie | 7 972 | 22,47 | 3,29 | 1,88 | 0,25 | 0,318 |
| M26-158 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 372 | 22,02 | 3,32 | 0,00 | 0,18 | −0,016 |
| M26-158 | remont | S7 (bez karty) | nie | 15 188 | 13,63 | 1,20 | 0,72 | 0,92 | 0,065 |
| M26-158 | remont | S8 (bez karty) | nie | 14 501 | 23,07 | 4,67 | 15,65 | 0,48 | 2,781 |
| M26-158 | remont | S9: Promocyjne e-koszyki | nie | 27 230 | 11,76 | 1,11 | 1,58 | 0,84 | 0,224 |
| M26-158 | remont | szum | nie | 3 569 | 20,34 | 2,55 | 5,60 | 0,00 | 1,005 |
| M26-158 | remont | bez segmentu | nie | 33 678 | 8,46 | 0,75 | 0,00 | 0,83 | −0,060 |
| M26-159 | akcesoria | S0: Zwroty po zakupie | nie | 2 026 | 15,55 | 1,14 | 0,49 | 1,48 | −0,014 |
| M26-159 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 15 076 | 16,39 | 1,29 | 1,26 | 0,73 | 0,174 |
| M26-159 | akcesoria | S2: Salonowe koszyki premium | nie | 8 380 | 15,47 | 1,29 | 1,19 | 1,07 | 0,139 |
| M26-159 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 803 | 12,65 | 1,03 | 1,05 | 0,53 | 0,150 |
| M26-159 | akcesoria | S4: Rzadcy kupujący online | tak | 6 020 | 16,88 | 2,18 | 4,98 | 0,50 | 0,860 |
| M26-159 | akcesoria | S5 (bez karty) | nie | 7 990 | 13,20 | 1,10 | 0,63 | 0,88 | 0,050 |
| M26-159 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 11 400 | 12,75 | 0,96 | 0,00 | 0,88 | −0,063 |
| M26-159 | akcesoria | S7 (bez karty) | nie | 15 196 | 26,72 | 4,81 | 8,88 | 0,33 | 1,573 |
| M26-159 | akcesoria | S8 (bez karty) | nie | 14 500 | 12,41 | 1,08 | 2,00 | 0,90 | 0,296 |
| M26-159 | akcesoria | S9: Promocyjne e-koszyki | tak | 27 249 | 12,65 | 1,38 | 1,87 | 0,70 | 0,286 |
| M26-159 | akcesoria | szum | nie | 3 574 | 14,49 | 1,99 | 4,48 | 0,84 | 0,746 |
| M26-159 | akcesoria | bez segmentu | nie | 33 749 | 8,32 | 0,68 | 0,00 | 0,89 | −0,064 |
| M26-160 | promocja | S0: Zwroty po zakupie | tak | 2 028 | 16,62 | 1,68 | 0,49 | 0,49 | 0,052 |
| M26-160 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 084 | 15,53 | 1,13 | 1,19 | 0,53 | 0,175 |
| M26-160 | promocja | S2: Salonowe koszyki premium | nie | 8 385 | 15,31 | 1,22 | 0,36 | 1,31 | −0,027 |
| M26-160 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 806 | 13,03 | 1,18 | 0,79 | 1,31 | 0,050 |
| M26-160 | promocja | S4: Rzadcy kupujący online | nie | 6 033 | 14,11 | 1,39 | 1,99 | 0,50 | 0,321 |
| M26-160 | promocja | S5 (bez karty) | nie | 8 007 | 11,75 | 1,05 | 0,12 | 0,75 | −0,032 |
| M26-160 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 419 | 11,49 | 0,92 | 0,00 | 0,79 | −0,057 |
| M26-160 | promocja | S7 (bez karty) | nie | 15 218 | 14,06 | 1,26 | 1,31 | 0,85 | 0,175 |
| M26-160 | promocja | S8 (bez karty) | nie | 14 498 | 12,11 | 0,94 | 1,24 | 1,03 | 0,150 |
| M26-160 | promocja | S9: Promocyjne e-koszyki | tak | 27 262 | 22,72 | 3,85 | 7,52 | 0,44 | 1,320 |
| M26-160 | promocja | szum | nie | 3 578 | 14,48 | 1,17 | 1,12 | 1,40 | 0,104 |
| M26-160 | promocja | bez segmentu | nie | 33 810 | 8,20 | 0,62 | 0,03 | 0,83 | −0,054 |
| M26-161 | remont | S0: Zwroty po zakupie | tak | 2 036 | 18,47 | 1,62 | 0,49 | 0,98 | 0,019 |
| M26-161 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 110 | 15,49 | 1,17 | 0,79 | 0,66 | 0,095 |
| M26-161 | remont | S2: Salonowe koszyki premium | nie | 8 398 | 16,12 | 1,49 | 1,19 | 0,36 | 0,186 |
| M26-161 | remont | S3: Promocyjne koszyki salonowe | tak | 3 806 | 21,18 | 3,52 | 8,67 | 0,00 | 1,557 |
| M26-161 | remont | S4: Rzadcy kupujący online | tak | 6 049 | 18,73 | 2,53 | 3,80 | 0,17 | 0,669 |
| M26-161 | remont | S5 (bez karty) | nie | 8 025 | 22,97 | 3,33 | 1,37 | 0,12 | 0,234 |
| M26-161 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 463 | 22,18 | 3,06 | 0,00 | 0,52 | −0,039 |
| M26-161 | remont | S7 (bez karty) | nie | 15 237 | 13,96 | 1,25 | 1,71 | 1,12 | 0,228 |
| M26-161 | remont | S8 (bez karty) | nie | 14 500 | 23,63 | 4,79 | 16,07 | 0,34 | 2,865 |
| M26-161 | remont | S9: Promocyjne e-koszyki | nie | 27 312 | 12,03 | 1,04 | 0,99 | 0,77 | 0,122 |
| M26-161 | remont | szum | nie | 3 588 | 19,45 | 2,84 | 5,30 | 0,28 | 0,931 |
| M26-161 | remont | bez segmentu | nie | 33 945 | 8,71 | 0,72 | 0,00 | 0,80 | −0,057 |
| M26-162 | akcesoria | S0: Zwroty po zakupie | nie | 2 042 | 16,55 | 1,18 | 0,49 | 1,47 | −0,014 |
| M26-162 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 15 122 | 16,62 | 1,43 | 1,26 | 0,40 | 0,196 |
| M26-162 | akcesoria | S2: Salonowe koszyki premium | nie | 8 402 | 15,01 | 1,26 | 1,90 | 1,07 | 0,267 |
| M26-162 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 814 | 12,24 | 1,21 | 1,31 | 1,05 | 0,162 |
| M26-162 | akcesoria | S4: Rzadcy kupujący online | tak | 6 065 | 16,88 | 2,64 | 5,94 | 0,49 | 1,031 |
| M26-162 | akcesoria | S5 (bez karty) | nie | 8 046 | 12,74 | 1,11 | 0,25 | 0,37 | 0,016 |
| M26-162 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 11 487 | 12,37 | 1,02 | 0,09 | 0,78 | −0,041 |
| M26-162 | akcesoria | S7 (bez karty) | nie | 15 241 | 26,32 | 4,58 | 8,40 | 0,13 | 1,499 |
| M26-162 | akcesoria | S8 (bez karty) | nie | 14 505 | 12,80 | 1,31 | 1,72 | 0,41 | 0,279 |
| M26-162 | akcesoria | S9: Promocyjne e-koszyki | tak | 27 334 | 12,97 | 1,24 | 1,57 | 0,77 | 0,228 |
| M26-162 | akcesoria | szum | nie | 3 594 | 13,97 | 1,47 | 2,78 | 0,28 | 0,478 |
| M26-162 | akcesoria | bez segmentu | nie | 34 004 | 7,97 | 0,63 | 0,00 | 0,59 | −0,043 |
| M26-163 | fachowiec | S0: Zwroty po zakupie | nie | 2 048 | 14,45 | 1,22 | 0,00 | 0,98 | −0,069 |
| M26-163 | fachowiec | S1: Salonowe zakupy wykonawcze | tak | 15 136 | 32,80 | 5,52 | 10,04 | 0,33 | 1,781 |
| M26-163 | fachowiec | S2: Salonowe koszyki premium | nie | 8 405 | 15,06 | 1,25 | 1,31 | 0,71 | 0,184 |
| M26-163 | fachowiec | S3: Promocyjne koszyki salonowe | nie | 3 818 | 12,10 | 1,00 | 1,05 | 0,52 | 0,149 |
| M26-163 | fachowiec | S4: Rzadcy kupujący online | nie | 6 082 | 12,25 | 0,92 | 0,66 | 1,32 | 0,026 |
| M26-163 | fachowiec | S5 (bez karty) | nie | 8 053 | 11,61 | 0,86 | 0,12 | 1,37 | −0,073 |
| M26-163 | fachowiec | S6: Jednorazowy salonowy koszyk | nie | 11 514 | 10,99 | 0,91 | 0,00 | 0,43 | −0,033 |
| M26-163 | fachowiec | S7 (bez karty) | nie | 15 264 | 12,85 | 1,02 | 1,44 | 1,11 | 0,181 |
| M26-163 | fachowiec | S8 (bez karty) | nie | 14 503 | 12,16 | 1,05 | 1,45 | 1,31 | 0,169 |
| M26-163 | fachowiec | S9: Promocyjne e-koszyki | nie | 27 355 | 11,45 | 0,94 | 1,21 | 0,88 | 0,154 |
| M26-163 | fachowiec | szum | nie | 3 595 | 13,49 | 1,06 | 1,67 | 0,83 | 0,241 |
| M26-163 | fachowiec | bez segmentu | nie | 34 109 | 8,11 | 0,74 | 0,03 | 0,67 | −0,044 |
| M26-164 | remont | S0: Zwroty po zakupie | tak | 2 054 | 17,77 | 1,90 | 0,00 | 0,49 | −0,037 |
| M26-164 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 162 | 15,87 | 1,27 | 0,86 | 1,32 | 0,062 |
| M26-164 | remont | S2: Salonowe koszyki premium | nie | 8 424 | 16,17 | 1,51 | 1,54 | 0,59 | 0,234 |
| M26-164 | remont | S3: Promocyjne koszyki salonowe | tak | 3 826 | 22,22 | 4,08 | 5,75 | 0,26 | 1,014 |
| M26-164 | remont | S4: Rzadcy kupujący online | tak | 6 110 | 18,92 | 2,67 | 6,06 | 0,49 | 1,053 |
| M26-164 | remont | S5 (bez karty) | nie | 8 083 | 22,91 | 3,29 | 0,62 | 0,12 | 0,099 |
| M26-164 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 560 | 21,83 | 2,83 | 0,35 | 0,35 | 0,035 |
| M26-164 | remont | S7 (bez karty) | nie | 15 279 | 13,31 | 1,26 | 1,57 | 1,05 | 0,209 |
| M26-164 | remont | S8 (bez karty) | nie | 14 498 | 24,12 | 4,90 | 16,42 | 0,41 | 2,923 |
| M26-164 | remont | S9: Promocyjne e-koszyki | nie | 27 391 | 11,50 | 1,04 | 0,99 | 1,06 | 0,102 |
| M26-164 | remont | szum | nie | 3 605 | 19,03 | 2,27 | 3,05 | 0,83 | 0,489 |
| M26-164 | remont | bez segmentu | nie | 34 279 | 8,11 | 0,65 | 0,00 | 1,08 | −0,076 |
| M26-165 | promocja | S0: Zwroty po zakupie | tak | 2 061 | 16,64 | 1,70 | 0,97 | 0,97 | 0,106 |
| M26-165 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 162 | 15,82 | 1,20 | 0,66 | 0,86 | 0,057 |
| M26-165 | promocja | S2: Salonowe koszyki premium | nie | 8 436 | 14,75 | 1,14 | 0,95 | 1,30 | 0,079 |
| M26-165 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 831 | 12,97 | 1,28 | 1,83 | 0,52 | 0,290 |
| M26-165 | promocja | S4: Rzadcy kupujący online | nie | 6 129 | 13,48 | 1,11 | 2,61 | 0,98 | 0,400 |
| M26-165 | promocja | S5 (bez karty) | nie | 8 100 | 11,52 | 0,88 | 0,00 | 0,86 | −0,062 |
| M26-165 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 589 | 11,63 | 0,71 | 0,60 | 0,95 | 0,041 |
| M26-165 | promocja | S7 (bez karty) | nie | 15 284 | 13,59 | 1,34 | 1,50 | 0,72 | 0,219 |
| M26-165 | promocja | S8 (bez karty) | nie | 14 501 | 11,96 | 1,06 | 1,72 | 0,90 | 0,246 |
| M26-165 | promocja | S9: Promocyjne e-koszyki | tak | 27 402 | 22,58 | 3,96 | 7,99 | 0,29 | 1,415 |
| M26-165 | promocja | szum | nie | 3 609 | 12,94 | 0,94 | 1,94 | 1,66 | 0,234 |
| M26-165 | promocja | bez segmentu | nie | 34 356 | 8,16 | 0,74 | 0,03 | 0,70 | −0,046 |
| M26-166 | fachowiec | S0: Zwroty po zakupie | nie | 2 065 | 15,16 | 1,31 | 0,00 | 0,48 | −0,036 |
| M26-166 | fachowiec | S1: Salonowe zakupy wykonawcze | tak | 15 172 | 33,27 | 5,44 | 10,15 | 0,59 | 1,783 |
| M26-166 | fachowiec | S2: Salonowe koszyki premium | nie | 8 442 | 14,45 | 1,08 | 0,71 | 1,07 | 0,053 |
| M26-166 | fachowiec | S3: Promocyjne koszyki salonowe | nie | 3 836 | 11,05 | 0,94 | 0,78 | 0,78 | 0,084 |
| M26-166 | fachowiec | S4: Rzadcy kupujący online | nie | 6 134 | 12,32 | 0,96 | 0,98 | 0,33 | 0,150 |
| M26-166 | fachowiec | S5 (bez karty) | nie | 8 117 | 11,72 | 1,03 | 0,00 | 0,86 | −0,062 |
| M26-166 | fachowiec | S6: Jednorazowy salonowy koszyk | nie | 11 611 | 11,30 | 0,79 | 0,43 | 0,95 | 0,010 |
| M26-166 | fachowiec | S7 (bez karty) | nie | 15 301 | 13,26 | 1,10 | 1,31 | 0,52 | 0,196 |
| M26-166 | fachowiec | S8 (bez karty) | nie | 14 499 | 11,25 | 0,93 | 1,17 | 0,48 | 0,175 |
| M26-166 | fachowiec | S9: Promocyjne e-koszyki | nie | 27 442 | 11,43 | 0,89 | 0,69 | 1,28 | 0,035 |
| M26-166 | fachowiec | szum | nie | 3 605 | 13,56 | 1,11 | 2,22 | 1,11 | 0,321 |
| M26-166 | fachowiec | bez segmentu | nie | 34 467 | 8,24 | 0,59 | 0,03 | 0,93 | −0,061 |
| M26-167 | promocja | S0: Zwroty po zakupie | tak | 2 072 | 17,66 | 2,12 | 3,86 | 0,48 | 0,659 |
| M26-167 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 199 | 15,77 | 1,30 | 0,79 | 0,86 | 0,081 |
| M26-167 | promocja | S2: Salonowe koszyki premium | nie | 8 446 | 14,66 | 1,21 | 0,83 | 0,71 | 0,098 |
| M26-167 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 843 | 12,05 | 1,22 | 1,56 | 1,82 | 0,155 |
| M26-167 | promocja | S4: Rzadcy kupujący online | nie | 6 155 | 13,26 | 1,38 | 1,95 | 0,00 | 0,347 |
| M26-167 | promocja | S5 (bez karty) | nie | 8 150 | 11,99 | 0,91 | 0,12 | 0,61 | −0,023 |
| M26-167 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 660 | 11,55 | 0,97 | 1,03 | 0,94 | 0,118 |
| M26-167 | promocja | S7 (bez karty) | nie | 15 323 | 14,44 | 1,34 | 1,24 | 0,85 | 0,162 |
| M26-167 | promocja | S8 (bez karty) | nie | 14 505 | 11,67 | 0,96 | 1,17 | 0,62 | 0,165 |
| M26-167 | promocja | S9: Promocyjne e-koszyki | tak | 27 479 | 22,77 | 3,88 | 6,95 | 0,18 | 1,235 |
| M26-167 | promocja | szum | nie | 3 616 | 14,60 | 1,27 | 1,66 | 0,55 | 0,258 |
| M26-167 | promocja | bez segmentu | nie | 34 639 | 8,23 | 0,72 | 0,26 | 1,01 | −0,025 |
| M26-168 | promocja | S0: Zwroty po zakupie | tak | 2 080 | 16,44 | 2,26 | 4,33 | 1,44 | 0,678 |
| M26-168 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 209 | 16,07 | 1,25 | 0,99 | 0,92 | 0,112 |
| M26-168 | promocja | S2: Salonowe koszyki premium | nie | 8 454 | 15,47 | 1,14 | 0,95 | 0,83 | 0,111 |
| M26-168 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 840 | 12,45 | 1,07 | 1,56 | 1,30 | 0,190 |
| M26-168 | promocja | S4: Rzadcy kupujący online | nie | 6 174 | 14,50 | 1,36 | 1,94 | 1,78 | 0,226 |
| M26-168 | promocja | S5 (bez karty) | nie | 8 163 | 11,28 | 0,98 | 0,74 | 0,74 | 0,079 |
| M26-168 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 680 | 11,16 | 0,86 | 1,37 | 1,11 | 0,168 |
| M26-168 | promocja | S7 (bez karty) | nie | 15 327 | 13,54 | 1,20 | 0,72 | 0,98 | 0,060 |
| M26-168 | promocja | S8 (bez karty) | nie | 14 507 | 12,07 | 1,08 | 0,90 | 0,90 | 0,097 |
| M26-168 | promocja | S9: Promocyjne e-koszyki | tak | 27 521 | 22,43 | 3,85 | 6,90 | 0,15 | 1,229 |
| M26-168 | promocja | szum | nie | 3 622 | 14,16 | 1,49 | 1,66 | 1,38 | 0,202 |
| M26-168 | promocja | bez segmentu | nie | 34 744 | 8,03 | 0,65 | 0,14 | 1,06 | −0,049 |
| M26-169 | promocja | S0: Zwroty po zakupie | tak | 2 078 | 18,62 | 2,17 | 1,44 | 0,00 | 0,256 |
| M26-169 | promocja | S1: Salonowe zakupy wykonawcze | nie | 15 222 | 16,52 | 1,37 | 0,99 | 0,46 | 0,143 |
| M26-169 | promocja | S2: Salonowe koszyki premium | nie | 8 462 | 15,09 | 1,16 | 0,71 | 1,06 | 0,052 |
| M26-169 | promocja | S3: Promocyjne koszyki salonowe | tak | 3 842 | 13,48 | 1,17 | 1,30 | 0,52 | 0,195 |
| M26-169 | promocja | S4: Rzadcy kupujący online | nie | 6 180 | 13,75 | 1,54 | 2,91 | 1,29 | 0,434 |
| M26-169 | promocja | S5 (bez karty) | nie | 8 176 | 11,58 | 0,75 | 0,12 | 1,47 | −0,080 |
| M26-169 | promocja | S6: Jednorazowy salonowy koszyk | nie | 11 704 | 11,46 | 1,00 | 1,03 | 1,03 | 0,112 |
| M26-169 | promocja | S7 (bez karty) | nie | 15 327 | 13,77 | 1,17 | 1,30 | 0,78 | 0,178 |
| M26-169 | promocja | S8 (bez karty) | nie | 14 500 | 11,95 | 0,83 | 0,90 | 0,97 | 0,093 |
| M26-169 | promocja | S9: Promocyjne e-koszyki | tak | 27 558 | 22,54 | 3,93 | 7,22 | 0,29 | 1,276 |
| M26-169 | promocja | szum | nie | 3 623 | 13,47 | 0,77 | 0,55 | 0,83 | 0,040 |
| M26-169 | promocja | bez segmentu | nie | 34 866 | 8,36 | 0,69 | 0,14 | 0,72 | −0,026 |
| M26-170 | remont | S0: Zwroty po zakupie | tak | 2 088 | 17,53 | 1,53 | 0,96 | 0,96 | 0,104 |
| M26-170 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 240 | 16,35 | 1,38 | 1,12 | 0,52 | 0,162 |
| M26-170 | remont | S2: Salonowe koszyki premium | nie | 8 469 | 17,01 | 1,64 | 1,77 | 0,83 | 0,259 |
| M26-170 | remont | S3: Promocyjne koszyki salonowe | tak | 3 850 | 22,13 | 3,95 | 7,01 | 0,26 | 1,241 |
| M26-170 | remont | S4: Rzadcy kupujący online | tak | 6 194 | 18,66 | 2,76 | 7,27 | 0,16 | 1,293 |
| M26-170 | remont | S5 (bez karty) | nie | 8 189 | 21,90 | 3,26 | 3,17 | 0,12 | 0,559 |
| M26-170 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 752 | 22,66 | 4,25 | 12,00 | 0,34 | 2,133 |
| M26-170 | remont | S7 (bez karty) | nie | 15 355 | 13,59 | 1,12 | 0,98 | 1,04 | 0,102 |
| M26-170 | remont | S8 (bez karty) | nie | 14 502 | 23,05 | 3,97 | 6,14 | 0,14 | 1,091 |
| M26-170 | remont | S9: Promocyjne e-koszyki | nie | 27 616 | 11,90 | 1,06 | 0,83 | 0,80 | 0,093 |
| M26-170 | remont | szum | nie | 3 634 | 18,79 | 1,90 | 1,65 | 0,83 | 0,238 |
| M26-170 | remont | bez segmentu | nie | 35 101 | 8,30 | 0,74 | 0,14 | 0,94 | −0,041 |
| M26-171 | ogolny | S0: Zwroty po zakupie | tak | 2 092 | 17,83 | 1,10 | 1,91 | 0,96 | 0,276 |
| M26-171 | ogolny | S1: Salonowe zakupy wykonawcze | tak | 15 251 | 17,73 | 1,36 | 0,79 | 0,59 | 0,098 |
| M26-171 | ogolny | S2: Salonowe koszyki premium | tak | 8 473 | 16,12 | 1,39 | 1,06 | 0,59 | 0,148 |
| M26-171 | ogolny | S3: Promocyjne koszyki salonowe | tak | 3 854 | 13,41 | 0,96 | 1,04 | 0,78 | 0,131 |
| M26-171 | ogolny | S4: Rzadcy kupujący online | tak | 6 216 | 13,32 | 1,01 | 0,97 | 0,48 | 0,137 |
| M26-171 | ogolny | S5 (bez karty) | tak | 8 211 | 13,12 | 0,91 | 0,00 | 0,49 | −0,037 |
| M26-171 | ogolny | S6: Jednorazowy salonowy koszyk | tak | 11 799 | 12,46 | 1,13 | 1,27 | 0,85 | 0,168 |
| M26-171 | ogolny | S7 (bez karty) | tak | 15 368 | 13,99 | 1,15 | 0,65 | 0,85 | 0,056 |
| M26-171 | ogolny | S8 (bez karty) | tak | 14 505 | 13,27 | 1,08 | 0,76 | 1,38 | 0,040 |
| M26-171 | ogolny | S9: Promocyjne e-koszyki | tak | 27 638 | 12,59 | 0,96 | 0,83 | 0,98 | 0,080 |
| M26-171 | ogolny | szum | tak | 3 637 | 13,64 | 1,18 | 0,82 | 0,55 | 0,108 |
| M26-171 | ogolny | bez segmentu | tak | 35 259 | 8,89 | 0,74 | 0,06 | 1,05 | −0,064 |
| M26-172 | remont | S0: Zwroty po zakupie | tak | 2 096 | 19,61 | 2,62 | 6,68 | 0,95 | 1,134 |
| M26-172 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 257 | 16,18 | 1,22 | 1,51 | 0,72 | 0,219 |
| M26-172 | remont | S2: Salonowe koszyki premium | nie | 8 481 | 15,55 | 1,49 | 1,30 | 1,06 | 0,158 |
| M26-172 | remont | S3: Promocyjne koszyki salonowe | tak | 3 855 | 20,99 | 3,40 | 9,60 | 0,52 | 1,689 |
| M26-172 | remont | S4: Rzadcy kupujący online | tak | 6 238 | 18,90 | 2,89 | 6,89 | 0,96 | 1,172 |
| M26-172 | remont | S5 (bez karty) | nie | 8 217 | 22,60 | 3,47 | 2,19 | 0,49 | 0,358 |
| M26-172 | remont | S6: Jednorazowy salonowy koszyk | nie | 11 823 | 22,56 | 4,04 | 10,66 | 0,34 | 1,892 |
| M26-172 | remont | S7 (bez karty) | nie | 15 381 | 13,56 | 1,11 | 0,52 | 1,17 | 0,011 |
| M26-172 | remont | S8 (bez karty) | nie | 14 494 | 23,44 | 3,88 | 7,24 | 0,41 | 1,272 |
| M26-172 | remont | S9: Promocyjne e-koszyki | nie | 27 665 | 11,91 | 0,94 | 1,30 | 0,61 | 0,189 |
| M26-172 | remont | szum | nie | 3 646 | 19,86 | 2,44 | 3,57 | 0,55 | 0,601 |
| M26-172 | remont | bez segmentu | nie | 35 403 | 8,34 | 0,80 | 0,37 | 0,93 | 0,000 |
| M26-173 | ogolny | S0: Zwroty po zakupie | tak | 2 102 | 15,18 | 1,57 | 1,90 | 0,00 | 0,339 |
| M26-173 | ogolny | S1: Salonowe zakupy wykonawcze | tak | 15 280 | 17,60 | 1,44 | 0,98 | 1,24 | 0,089 |
| M26-173 | ogolny | S2: Salonowe koszyki premium | tak | 8 486 | 17,20 | 1,46 | 0,71 | 0,59 | 0,084 |
| M26-173 | ogolny | S3: Promocyjne koszyki salonowe | tak | 3 863 | 12,45 | 1,01 | 1,55 | 0,52 | 0,241 |
| M26-173 | ogolny | S4: Rzadcy kupujący online | tak | 6 263 | 12,53 | 0,97 | 1,12 | 0,64 | 0,154 |
| M26-173 | ogolny | S5 (bez karty) | tak | 8 235 | 13,45 | 0,91 | 0,12 | 0,61 | −0,023 |
| M26-173 | ogolny | S6: Jednorazowy salonowy koszyk | tak | 11 862 | 12,97 | 1,22 | 1,69 | 0,76 | 0,249 |
| M26-173 | ogolny | S7 (bez karty) | tak | 15 396 | 14,91 | 1,22 | 0,71 | 0,91 | 0,064 |
| M26-173 | ogolny | S8 (bez karty) | tak | 14 501 | 12,94 | 1,02 | 0,83 | 0,83 | 0,090 |
| M26-173 | ogolny | S9: Promocyjne e-koszyki | tak | 27 728 | 12,67 | 1,01 | 0,61 | 1,01 | 0,039 |
| M26-173 | ogolny | szum | tak | 3 656 | 14,88 | 1,01 | 1,37 | 0,55 | 0,206 |
| M26-173 | ogolny | bez segmentu | tak | 35 679 | 8,95 | 0,79 | 0,17 | 1,18 | −0,053 |
| M26-174 | fachowiec | S0: Zwroty po zakupie | nie | 2 108 | 15,65 | 1,09 | 1,42 | 1,42 | 0,157 |
| M26-174 | fachowiec | S1: Salonowe zakupy wykonawcze | tak | 15 292 | 32,85 | 5,57 | 9,22 | 0,20 | 1,643 |
| M26-174 | fachowiec | S2: Salonowe koszyki premium | nie | 8 491 | 14,14 | 1,12 | 0,94 | 0,71 | 0,118 |
| M26-174 | fachowiec | S3: Promocyjne koszyki salonowe | nie | 3 867 | 11,48 | 1,01 | 0,78 | 1,03 | 0,066 |
| M26-174 | fachowiec | S4: Rzadcy kupujący online | nie | 6 277 | 13,02 | 1,10 | 0,96 | 0,64 | 0,125 |
| M26-174 | fachowiec | S5 (bez karty) | nie | 8 249 | 11,76 | 1,03 | 0,73 | 0,36 | 0,103 |
| M26-174 | fachowiec | S6: Jednorazowy salonowy koszyk | nie | 11 886 | 11,69 | 1,07 | 1,18 | 0,84 | 0,152 |
| M26-174 | fachowiec | S7 (bez karty) | nie | 15 406 | 13,11 | 1,14 | 0,91 | 0,78 | 0,107 |
| M26-174 | fachowiec | S8 (bez karty) | nie | 14 500 | 12,05 | 0,90 | 0,90 | 1,03 | 0,088 |
| M26-174 | fachowiec | S9: Promocyjne e-koszyki | nie | 27 744 | 11,52 | 0,85 | 1,01 | 0,83 | 0,122 |
| M26-174 | fachowiec | szum | nie | 3 659 | 12,98 | 1,20 | 1,37 | 1,09 | 0,169 |
| M26-174 | fachowiec | bez segmentu | nie | 35 875 | 8,14 | 0,67 | 0,08 | 0,64 | −0,032 |
| M26-175 | ogolny | S0: Zwroty po zakupie | tak | 2 111 | 15,87 | 0,95 | 0,95 | 0,95 | 0,103 |
| M26-175 | ogolny | S1: Salonowe zakupy wykonawcze | tak | 15 321 | 17,48 | 1,41 | 0,59 | 0,98 | 0,036 |
| M26-175 | ogolny | S2: Salonowe koszyki premium | tak | 8 502 | 16,31 | 1,15 | 0,71 | 0,47 | 0,092 |
| M26-175 | ogolny | S3: Promocyjne koszyki salonowe | tak | 3 866 | 12,44 | 0,96 | 1,29 | 0,78 | 0,177 |
| M26-175 | ogolny | S4: Rzadcy kupujący online | tak | 6 288 | 13,98 | 1,13 | 0,48 | 0,48 | 0,050 |
| M26-175 | ogolny | S5 (bez karty) | tak | 8 269 | 13,47 | 0,87 | 0,24 | 0,97 | −0,025 |
| M26-175 | ogolny | S6: Jednorazowy salonowy koszyk | tak | 11 909 | 12,76 | 1,13 | 1,43 | 0,84 | 0,197 |
| M26-175 | ogolny | S7 (bez karty) | tak | 15 415 | 14,86 | 1,27 | 1,04 | 1,17 | 0,105 |
| M26-175 | ogolny | S8 (bez karty) | tak | 14 498 | 12,96 | 1,10 | 0,62 | 0,55 | 0,071 |
| M26-175 | ogolny | S9: Promocyjne e-koszyki | tak | 27 770 | 12,81 | 1,01 | 0,83 | 1,08 | 0,073 |
| M26-175 | ogolny | szum | tak | 3 660 | 13,33 | 0,85 | 1,91 | 0,00 | 0,340 |
| M26-175 | ogolny | bez segmentu | tak | 36 106 | 8,91 | 0,73 | 0,08 | 1,02 | −0,058 |
| M26-176 | akcesoria | S0: Zwroty po zakupie | nie | 2 122 | 16,64 | 1,89 | 3,77 | 2,36 | 0,517 |
| M26-176 | akcesoria | S1: Salonowe zakupy wykonawcze | nie | 15 333 | 16,48 | 1,40 | 1,11 | 0,65 | 0,152 |
| M26-176 | akcesoria | S2: Salonowe koszyki premium | nie | 8 531 | 16,14 | 1,20 | 0,82 | 1,05 | 0,073 |
| M26-176 | akcesoria | S3: Promocyjne koszyki salonowe | nie | 3 872 | 11,91 | 1,16 | 1,29 | 0,52 | 0,194 |
| M26-176 | akcesoria | S4: Rzadcy kupujący online | tak | 6 311 | 17,98 | 2,39 | 5,39 | 0,48 | 0,934 |
| M26-176 | akcesoria | S5 (bez karty) | nie | 8 288 | 11,62 | 0,93 | 0,00 | 1,09 | −0,077 |
| M26-176 | akcesoria | S6: Jednorazowy salonowy koszyk | tak | 11 955 | 12,69 | 1,39 | 2,51 | 0,75 | 0,397 |
| M26-176 | akcesoria | S7 (bez karty) | nie | 15 419 | 26,12 | 4,10 | 7,46 | 0,26 | 1,321 |
| M26-176 | akcesoria | S8 (bez karty) | nie | 14 501 | 13,00 | 1,05 | 1,10 | 0,97 | 0,130 |
| M26-176 | akcesoria | S9: Promocyjne e-koszyki | tak | 27 800 | 12,70 | 1,29 | 1,73 | 0,90 | 0,247 |
| M26-176 | akcesoria | szum | nie | 3 674 | 16,14 | 2,01 | 2,18 | 0,82 | 0,333 |
| M26-176 | akcesoria | bez segmentu | nie | 36 434 | 8,50 | 0,68 | 0,08 | 0,82 | −0,044 |
| M26-177 | ogolny | S0: Zwroty po zakupie | tak | 2 119 | 16,28 | 1,09 | 0,94 | 0,47 | 0,134 |
| M26-177 | ogolny | S1: Salonowe zakupy wykonawcze | tak | 15 356 | 17,26 | 1,42 | 0,91 | 0,33 | 0,138 |
| M26-177 | ogolny | S2: Salonowe koszyki premium | tak | 8 534 | 16,89 | 1,15 | 0,59 | 1,29 | 0,015 |
| M26-177 | ogolny | S3: Promocyjne koszyki salonowe | tak | 3 875 | 12,52 | 0,90 | 1,81 | 1,55 | 0,217 |
| M26-177 | ogolny | S4: Rzadcy kupujący online | tak | 6 328 | 14,29 | 1,01 | 1,11 | 1,26 | 0,110 |
| M26-177 | ogolny | S5 (bez karty) | tak | 8 292 | 12,59 | 0,82 | 0,24 | 1,09 | −0,033 |
| M26-177 | ogolny | S6: Jednorazowy salonowy koszyk | tak | 11 986 | 13,09 | 1,04 | 1,00 | 0,58 | 0,137 |
| M26-177 | ogolny | S7 (bez karty) | tak | 15 433 | 14,29 | 1,23 | 1,04 | 0,71 | 0,135 |
| M26-177 | ogolny | S8 (bez karty) | tak | 14 491 | 12,82 | 0,97 | 0,90 | 0,76 | 0,107 |
| M26-177 | ogolny | S9: Promocyjne e-koszyki | tak | 27 826 | 12,44 | 0,89 | 0,68 | 0,58 | 0,080 |
| M26-177 | ogolny | szum | tak | 3 674 | 14,94 | 1,25 | 0,82 | 0,82 | 0,088 |
| M26-177 | ogolny | bez segmentu | tak | 36 696 | 9,00 | 0,77 | 0,08 | 0,74 | −0,039 |
| M26-178 | premium | S0: Zwroty po zakupie | nie | 2 124 | 15,30 | 1,69 | 4,71 | 1,88 | 0,717 |
| M26-178 | premium | S1: Salonowe zakupy wykonawcze | nie | 15 365 | 15,54 | 1,15 | 0,98 | 0,46 | 0,141 |
| M26-178 | premium | S2: Salonowe koszyki premium | tak | 8 535 | 28,35 | 4,30 | 7,62 | 0,12 | 1,359 |
| M26-178 | premium | S3: Promocyjne koszyki salonowe | nie | 3 875 | 13,01 | 1,39 | 1,55 | 0,52 | 0,240 |
| M26-178 | premium | S4: Rzadcy kupujący online | nie | 6 342 | 12,68 | 1,29 | 1,73 | 0,63 | 0,266 |
| M26-178 | premium | S5 (bez karty) | nie | 8 305 | 12,19 | 0,99 | 0,36 | 0,84 | 0,005 |
| M26-178 | premium | S6: Jednorazowy salonowy koszyk | nie | 12 014 | 11,58 | 1,09 | 2,58 | 1,00 | 0,394 |
| M26-178 | premium | S7 (bez karty) | nie | 15 442 | 13,36 | 1,12 | 0,91 | 1,04 | 0,090 |
| M26-178 | premium | S8 (bez karty) | nie | 14 490 | 12,42 | 1,04 | 1,24 | 0,35 | 0,196 |
| M26-178 | premium | S9: Promocyjne e-koszyki | nie | 27 852 | 11,74 | 1,01 | 1,08 | 0,86 | 0,132 |
| M26-178 | premium | szum | nie | 3 680 | 18,18 | 2,23 | 4,08 | 0,00 | 0,730 |
| M26-178 | premium | bez segmentu | nie | 37 041 | 8,40 | 0,65 | 0,13 | 0,70 | −0,027 |
| M26-179 | remont | S0: Zwroty po zakupie | tak | 2 129 | 18,18 | 2,25 | 6,11 | 0,94 | 1,032 |
| M26-179 | remont | S1: Salonowe zakupy wykonawcze | tak | 15 375 | 16,03 | 1,18 | 0,91 | 0,65 | 0,116 |
| M26-179 | remont | S2: Salonowe koszyki premium | nie | 8 545 | 15,85 | 1,42 | 1,05 | 0,47 | 0,154 |
| M26-179 | remont | S3: Promocyjne koszyki salonowe | tak | 3 882 | 22,62 | 3,76 | 9,27 | 1,29 | 1,579 |
| M26-179 | remont | S4: Rzadcy kupujący online | tak | 6 359 | 19,12 | 2,86 | 8,65 | 0,16 | 1,542 |
| M26-179 | remont | S5 (bez karty) | nie | 8 318 | 23,65 | 3,46 | 2,64 | 0,36 | 0,448 |
| M26-179 | remont | S6: Jednorazowy salonowy koszyk | nie | 12 037 | 22,22 | 3,95 | 11,71 | 0,58 | 2,066 |
| M26-179 | remont | S7 (bez karty) | nie | 15 442 | 13,51 | 1,20 | 0,84 | 0,65 | 0,104 |
| M26-179 | remont | S8 (bez karty) | nie | 14 490 | 22,69 | 3,67 | 6,97 | 0,28 | 1,232 |
| M26-179 | remont | S9: Promocyjne e-koszyki | nie | 27 866 | 11,82 | 1,14 | 1,15 | 0,75 | 0,152 |
| M26-179 | remont | szum | nie | 3 688 | 20,63 | 2,52 | 2,71 | 0,81 | 0,430 |
| M26-179 | remont | bez segmentu | nie | 37 640 | 8,78 | 0,82 | 0,37 | 0,90 | 0,002 |

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium, w tej kolejności. W bazie musi być `cechy_segmentacji` dla
2026-08-31, a w `versions/v2_hdbscan/artefakty/` zapisany model.

```bash
# 1. Karty zatwierdzone: wybór z weryfikacji kart v2 -> docs/c1_karty_zatwierdzone.json (sekunda)
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz --zatwierdz
# 2. Segmenty na 2026-08-31, komórki kampania × segment, sprawdziany, bootstrap -> evals/wyniki_kampanie_wstecz.json (ok. 1 min)
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz
# 3. Tabele raportu -> api/api/ai/segmentacja/evals/tabele_kampanie_wstecz.md
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.kampanie_wstecz --tabele
```

Kod: `api/api/ai/segmentacja/evals/kampanie_wstecz.py` (ustawienia, hipotezy i progi w nagłówku pliku, mapowanie
w `MAPOWANIE`). Testy: `api/tests/test_kampanie_wstecz.py`. Każde uruchomienie daje te same liczby: model jest
zapisany, a losowanie ma stałe ziarno. Segmenty z 2026-08-31 mają skrót SHA-256 etykiet `8bd16fbe…` (klucz
`segmenty` w wynikach).

**Skąd pochodzi każda liczba.**

| Tabela | Funkcja w `kampanie_wstecz.py` |
|---|---|
| 1 | `ocen`: sprawdziany 1-3 z `efekty` i `bootstrap`, 2 z `permutacje`, 4 z `sprawdzian_zgodnosci`, 5 z `wybierz_tematy` i `efekty` |
| 2, 2a, 2b | `efekty` (regresja `efekt`, rozbicie `_wartosc`), przedziały z `bootstrap` |
| 3 | `MAPOWANIE`, sprawdzone przez `sprawdz_mapowanie` na `docs/c1_karty_zatwierdzone.json` |
| 4 | `opis_grup` |
| 5, 6, 9, 10 | `opis_kampanii` |
| 7 | `opis_tematow` |
| 8 | `polityka`, przedziały z `bootstrap` (klucze `polityka/…`) |
| wnioski i „Jak liczymy” | tabele 2, 2a, 7, 8; liczby wysyłek i zakupów: klucz `jakosc_danych` w wynikach; 141 156 ze 160 091 odbiorców ze wszystkimi 39 mailami: zapytanie na końcu |

Kampanie i okno 7 dni:

```sql
SELECT id_kampanii, data_wysylki, temat_kampanii, tytul, liczba_odbiorcow, otwarcia, klikniecia, wypisy,
       zamowienia_utm, przychod_utm_netto
FROM mail_kampanie
WHERE data_wysylki >= DATE '2026-07-01'
ORDER BY data_wysylki, id_kampanii;

-- pełne okno: max(wyslano) + 7 dni <= 2026-10-01 00:00
SELECT id_kampanii, min(wyslano) AS pierwsza, max(wyslano) AS ostatnia
FROM mail_wysylki_2026q3 GROUP BY 1;
```

Mail z zakupami z UTM w oknie (jeden wiersz na mail). `kampanie_nr` to numer kampanii, a `segmenty_odbiorcow` to
segment z 2026-08-31: ramki z Pythona zarejestrowane w DuckDB. Grupa 10 to szum, 11 to bez segmentu.

```sql
WITH utm AS (
    SELECT w.id_kampanii, w.id_czlonka,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano AND t.data_czas < w.wyslano + to_days(7)) AS zakupy,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano AND t.data_czas < w.wyslano + to_days(7)
                            AND t.kanal = 'salon') AS zakupy_salon,
           coalesce(sum(t.marza_pln) FILTER (WHERE t.data_czas >= w.wyslano
                                             AND t.data_czas < w.wyslano + to_days(7)), 0) AS marza,
           count(*) FILTER (WHERE t.data_czas < w.wyslano) AS przed_wysylka,
           count(*) FILTER (WHERE t.data_czas >= w.wyslano + to_days(7)) AS po_oknie
    FROM mail_wysylki_2026q3 w
    JOIN sprzedaz_transakcje t ON t.utm_kampania = w.id_kampanii AND t.id_czlonka = w.id_czlonka
    GROUP BY 1, 2
)
SELECT k.nr AS kampania, dense_rank() OVER (ORDER BY w.id_czlonka) - 1 AS czlonek, coalesce(s.grupa, 11) AS grupa,
       w.otwarto AS otwarcia, w.kliknieto AS klikniecia, w.wypis AS wypisy,
       coalesce(u.zakupy, 0) AS zakupy, coalesce(u.zakupy_salon, 0) AS zakupy_salon, coalesce(u.marza, 0) AS marza,
       coalesce(u.przed_wysylka, 0) AS przed_wysylka, coalesce(u.po_oknie, 0) AS po_oknie
FROM mail_wysylki_2026q3 w
JOIN kampanie_nr k USING (id_kampanii)
LEFT JOIN segmenty_odbiorcow s USING (id_czlonka)
LEFT JOIN utm u USING (id_kampanii, id_czlonka);
```

Sprawdzian 4: wszystkie transakcje z UTM kampanii, bez okna i bez filtra odbiorców (porównanie z `zamowienia_utm`
i `przychod_utm_netto`):

```sql
SELECT utm_kampania AS id_kampanii, count(*) AS transakcje, sum(wartosc_netto) AS netto,
       count(*) FILTER (WHERE id_czlonka NOT IN (SELECT id_czlonka FROM mail_wysylki_2026q3 w
                                                  WHERE w.id_kampanii = t.utm_kampania)) AS spoza_odbiorcow
FROM sprzedaz_transakcje t
WHERE utm_kampania IN (SELECT id_kampanii FROM mail_kampanie WHERE data_wysylki >= DATE '2026-07-01')
GROUP BY 1;
```

Segment odbiorcy i efekt dopasowania (skrót kodu):

```python
cechy = wczytaj_cechy(con, date(2026, 8, 31))               # cechy_segmentacji dla t0 = 2026-08-31
segment = v2_hdbscan.Model.wczytaj().przypisz(cechy)        # UMAP.transform + hdbscan.approximate_predict

# komórki kampania × grupa: sumy maili, otwarć, kliknięć, zakupów i wypisów (np.bincount); wartość maila:
wartosc = (180 * zakupy - 67 * wypisy) / maile - 0.004

# efekt: regresja ważona liczbą maili, kolumny: stała, poziom każdej kampanii, poziom każdego segmentu, dopasowany
X = [1, kampania_2..kampania_K, segment_2..segment_7, dopasowany]
beta = lstsq(sqrt(maile) * X, sqrt(maile) * wartosc)         # efekt = beta[dopasowany]

# bootstrap: 200 razy waga Poissona(1) dla każdego członka, te same komórki i ta sama regresja
# losowe mapowania: 1000 razy dla każdego tematu losujemy tyle segmentów, ile ma go w MAPOWANIE
# sprawdzian 5: temat = argmax wartości maila segmentu na kampaniach 2026-07-01..2026-08-31 z pełnym oknem,
#               różnica = wartość tego tematu − wartość kampanii ogólnych, obie na kampaniach od 2026-09-01
```

Liczba odbiorców, którzy dostali wszystkie 39 maili:

```sql
SELECT count(*) FILTER (WHERE n = 39), count(*)
FROM (SELECT id_czlonka, count(*) AS n FROM mail_wysylki_2026q3 GROUP BY 1);   -- 141 156, 160 091
```
