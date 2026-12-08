# C1: Weryfikacja kart segmentów na próbce członków i poprawka kart

Data raportu: 2026-12-08 · Wersja: karty `karty_v1` (`docs/c1_karty_v1.json`) i po poprawce `karty_v2`
(`docs/c1_karty_v2.json`) dla Segmentacji v4 (`versions/v2_hdbscan`), model `gpt-5.5-2026-04-23` · Stan danych: eksport
z 2026-09-30, migawka t0 = 2026-09-30

## Wnioski

Na próbce 30 członków każdego segmentu (ziarno 20261208) co najmniej 80% prawdziwych twierdzeń miały 3 z 10 kart v1,
więc 7 kart (S9, S7, S1, S6, S5, S2, S0) dostało poprawkę z informacją zwrotną i po niej wszystkie 10 przechodzi na
tej próbce (55 z 59 twierdzeń prawdziwych). Próbka 30 członków to jednak za mało, żeby rozstrzygać o pojedynczym
twierdzeniu: jej werdykt różni się od werdyktu na wszystkich członkach segmentu dla 11 z 60 twierdzeń v1 (18,33%,
sprawdzian 1 obalił), np. przez próbkę karta S9 straciła prawdziwe twierdzenie „pozyskany online” (19 z 30, a w całym
segmencie 81,61%). Poprawka nie przeszła też w całości sprawdzianu na danych, których model nie widział: na całym
segmencie S7 i S5 mają po 66,7% prawdziwych twierdzeń (sprawdzian 2 obalił), a twierdzeń wyróżniających segment jest
w poprawionych kartach mniej, 65,85% wobec 73,81% przed poprawką (sprawdzian 3 obalił). Żadne twierdzenie nie opiera
się na kolumnie wypełnionej poniżej 50%, bo warunki biorą z `club_czlonkowie` tylko `kanal_pozyskania` i `typ_karty`
(po 100%), a rzadkie są tam kolumny z zakazanych tematów: `rok_urodzenia` (29,04%) i `plec` (40,86%). Dla Glazurexu
znaczy to, że marketing może dostać 7 kart (S9, S1, S6, S2, S4, S3, S0), które przeszły obie próbki i cały segment,
a karty S7, S5 i S8 wymagają kolejnej wersji, którą warto sprawdzać na wszystkich członkach segmentu, a nie na
30 osobach.

## Tabele

**Jak liczymy.**

- **Karty v1** to 10 kart z `docs/c1_karty_v1.json` (60 twierdzeń, raport docs/c1_karty.md).
- **Próbka 1**: z każdego segmentu 30 członków losowanych bez zwracania, ziarno 20261208. Losowanie to
  `numpy.random.default_rng([ziarno, numer segmentu])` na liście członków segmentu posortowanej po numerze członka.
  Wylosowane numery są w `api/api/ai/segmentacja/evals/wyniki_weryfikacja_karty_v1.json` (klucz `probki`).
- **Twierdzenie jest prawdziwe**, gdy jego warunek spełnia co najmniej 70% próbki, czyli co najmniej 21 z 30 członków.
  Członek bez wartości w kolumnie warunku liczy się jako niespełniający; takich członków w próbkach nie było.
- **Karta przechodzi**, gdy prawdziwych jest co najmniej 80% jej twierdzeń, czyli 5 z 6 albo 4 z 5.
- Przy każdym wyniku z próbki podajemy 95% przedział ufności (Wilsona). Przy 30 członkach jest szeroki: dla 21 z 30
  wynosi 52-83%, więc twierdzenie „prawdziwe” na granicy progu może w całym segmencie dotyczyć połowy członków.
- **Poprawka.** Kartę poniżej 80% na próbce 1 model pisze od nowa w nowym wywołaniu. Dostaje to samo polecenie
  `karty_v1`, a w rozmowie dane segmentu, swoją poprzednią kartę i informację zwrotną z wynikami próbki 1 (tabela 5).
  Wyników próbki 2 ani całego segmentu model nie widzi. Karty po poprawce, razem z 3 kartami bez zmian, są
  w `docs/c1_karty_v2.json`.
- **Ponowna weryfikacja** odbywa się na tej samej próbce 1, tak jak w poleceniu, a także na próbce 2 (ziarno 20261209),
  której wyników model nie widział, i na wszystkich członkach segmentu (213 916 członków jak w docs/c1_profile.md).
- **Decyzja o twierdzeniu** wynika z próbki 1, tak jak w poleceniu. Gdy cały segment daje inny werdykt, przy decyzji
  stoi uwaga. **Decyzja o karcie** brzmi „przekazać marketingowi” tylko wtedy, gdy karta przechodzi na próbce 1, na
  próbce 2 i na całym segmencie.
- **Oznaczenie**: twierdzenie, którego warunek używa kolumny wypełnionej u mniej niż 50% członków. Wypełnienie kolumn
  kartoteki liczymy w `club_czlonkowie` (wszyscy członkowie, obok zbiór segmentacji), a cech zakupów w ich źródłach
  (tabela 7).
- Reguły z polecenia, sprawdziany 1-4 z progami i regułę decyzji zapisałem w
  `api/api/ai/segmentacja/evals/karty_weryfikacja.py` przed pierwszym uruchomieniem. Tabela 8 to sprawdziany
  z docs/c1_karty.md, zapisane wcześniej, policzone także dla kart v2.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| 1 | Próbka 30 członków daje ten sam werdykt co cały segment | werdykt twierdzenia (≥ 70%) na próbce 1 wobec wszystkich członków segmentu, karty v1 | różne werdykty dla > 10% twierdzeń | różne dla 11 z 60 (18,33%) | obalił |
| 2 | Poprawione karty są prawdziwe poza próbką, którą model widział | poprawione karty (S9, S7, S1, S6, S5, S2, S0) na próbce 2 i na całym segmencie | którakolwiek < 80% prawdziwych twierdzeń | nie przeszły: S7, S5 | obalił |
| 3 | Poprawka nie kupuje prawdziwości twierdzeniami pasującymi do wszystkich | odsetek twierdzeń poprawionych kart z ilorazem ≥ 1,5 (cała populacja) przed i po poprawce | po < przed | przed 31 z 42 (73,81%), po 27 z 41 (65,85%) | obalił |
| 4 | Poprawione karty spełniają format i zakazy polecenia | `kontrola_formatu` z zakazanymi tematami | którakolwiek karta z problemem | z problemem: żadna | nie obalił |

### Tabela 1a. Obie wersje kart w liczbach

| Wersja | Próbka 1: karty ≥ 80%; twierdzenia ≥ 70% | Próbka 2 | Cały segment | Decyzja „przekazać marketingowi” |
|---|---|---|---|---|
| karty v1 | 3 z 10 kart; 42 z 60 twierdzeń | 5 z 10 kart; 44 z 60 twierdzeń | 2 z 10 kart; 37 z 60 twierdzeń | 2 z 10 |
| karty v2 (po poprawce) | 10 z 10 kart; 55 z 59 twierdzeń | 9 z 10 kart; 52 z 59 twierdzeń | 7 z 10 kart; 47 z 59 twierdzeń | 7 z 10 |

### Tabela 2. Karty: wynik weryfikacji i decyzja

| Segment | Karta v1 | v1: prawdziwe, próbka 1 | Poprawka | Karta po poprawce | Końcowa: próbka 1 | Końcowa: próbka 2 | Końcowa: cały segment | Decyzja |
|---|---|---|---|---|---|---|---|---|
| S9 | Promocyjni e-kupujący | 3 z 6 (50,0%) | tak | Promocyjne e-koszyki | 5 z 5 (100,0%) | 5 z 5 (100,0%) | 5 z 5 (100,0%) | przekazać marketingowi |
| S7 | Armatura wielokanałowo | 4 z 6 (66,7%) | tak | Armatura wielokanałowo | 5 z 6 (83,3%) | 5 z 6 (83,3%) | 4 z 6 (66,7%) | nie przekazywać (poniżej 80% prawdziwych twierdzeń: cały segment) |
| S1 | Częste zakupy wykonawcze | 3 z 6 (50,0%) | tak | Salonowe zakupy wykonawcze | 5 z 6 (83,3%) | 5 z 6 (83,3%) | 5 z 6 (83,3%) | przekazać marketingowi |
| S6 | Jednorazowy salonowy koszyk | 4 z 6 (66,7%) | tak | Jednorazowy salonowy koszyk | 6 z 6 (100,0%) | 6 z 6 (100,0%) | 6 z 6 (100,0%) | przekazać marketingowi |
| S8 | Salonowe koszyki płytek | 5 z 6 (83,3%) | nie | – | 5 z 6 (83,3%) | 4 z 6 (66,7%) | 3 z 6 (50,0%) | nie przekazywać (poniżej 80% prawdziwych twierdzeń: próbka 2; poniżej 80% prawdziwych twierdzeń: cały segment) |
| S5 | Duże koszyki salonowe | 4 z 6 (66,7%) | tak | Salonowe duże koszyki | 6 z 6 (100,0%) | 5 z 6 (83,3%) | 4 z 6 (66,7%) | nie przekazywać (poniżej 80% prawdziwych twierdzeń: cały segment) |
| S2 | Salonowe koszyki premium | 4 z 6 (66,7%) | tak | Salonowe koszyki premium | 6 z 6 (100,0%) | 5 z 6 (83,3%) | 5 z 6 (83,3%) | przekazać marketingowi |
| S4 | Rzadcy kupujący online | 6 z 6 (100,0%) | nie | – | 6 z 6 (100,0%) | 6 z 6 (100,0%) | 5 z 6 (83,3%) | przekazać marketingowi |
| S3 | Promocyjne koszyki salonowe | 5 z 6 (83,3%) | nie | – | 5 z 6 (83,3%) | 5 z 6 (83,3%) | 5 z 6 (83,3%) | przekazać marketingowi |
| S0 | Zwroty po zakupie | 4 z 6 (66,7%) | tak | Zwroty po zakupie | 6 z 6 (100,0%) | 6 z 6 (100,0%) | 5 z 6 (83,3%) | przekazać marketingowi |

Wersja końcowa to karta v1, gdy przeszła weryfikację na próbce 1, albo karta po poprawce (`docs/c1_karty_v2.json`).

### Tabela 3. Twierdzenia kart v1 (karta, twierdzenie, wynik, decyzja)

**S9: Promocyjni e-kupujący** (v1): prawdziwe na próbce 1 3 z 6 (50,0%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje głównie przez e-sklep. | `udzial_esklepu >= 0.5` | 27 z 30 (90,0%; 95%: 74-97%) | 26 z 30 (86,7%; 95%: 70-95%) | 80,9% (iloraz 6,59) | prawdziwe, zostaje |
| 2 | Typowy członek segmentu często używa kodów promocji przy zakupach. | `udzial_transakcji_z_promocja >= 0.5` | 28 z 30 (93,3%; 95%: 79-98%) | 27 z 30 (90,0%; 95%: 74-97%) | 89,1% (iloraz 4,63) | prawdziwe, zostaje |
| 3 | Typowy członek segmentu ma istotny udział akcesoriów w wartości zakupów. | `udzial_akcesoria >= 0.25` | 16 z 30 (53,3%; 95%: 36-70%) | 17 z 30 (56,7%; 95%: 39-73%) | 60,4% (iloraz 6,32) | nieprawdziwe, do poprawki |
| 4 | Typowy członek segmentu ma wyższą niż bazowa skłonność do zwrotów. | `stopa_zwrotow > 0.05` | 15 z 30 (50,0%; 95%: 33-67%) | 21 z 30 (70,0%; 95%: 52-83%) | 51,8% (iloraz 4,18) | nieprawdziwe, do poprawki |
| 5 | Typowy członek segmentu został pozyskany online. | `pozyskany_online == true` | 19 z 30 (63,3%; 95%: 46-78%) | 26 z 30 (86,7%; 95%: 70-95%) | 81,6% (iloraz 2,84) | nieprawdziwe, do poprawki; uwaga: na całym segmencie ≥ 70% |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,8% (iloraz 1,14) | prawdziwe, zostaje |

**S7: Armatura wielokanałowo** (v1): prawdziwe na próbce 1 4 z 6 (66,7%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi co najmniej cztery zakupy w analizowanym oknie. | `f_transakcje >= 4` | 17 z 30 (56,7%; 95%: 39-73%) | 11 z 30 (36,7%; 95%: 22-54%) | 50,4% (iloraz 1,43) | nieprawdziwe, do poprawki |
| 2 | Segment ma relatywnie świeży ostatni zakup względem ogółu członków. | `r_dni <= 125` | 13 z 30 (43,3%; 95%: 27-61%) | 16 z 30 (53,3%; 95%: 36-70%) | 50,1% (iloraz 1,20) | nieprawdziwe, do poprawki |
| 3 | Armatura jest główną kategorią w koszyku typowego członka tego segmentu. | `udzial_armatura >= 0.3` | 21 z 30 (70,0%; 95%: 52-83%) | 22 z 30 (73,3%; 95%: 56-86%) | 57,2% (iloraz 3,75) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 4 | Płytki premium mają marginalny udział w zakupach typowego członka segmentu. | `udzial_plytki_premium <= 0.05` | 29 z 30 (96,7%; 95%: 83-99%) | 28 z 30 (93,3%; 95%: 79-98%) | 89,9% (iloraz 1,23) | prawdziwe, zostaje |
| 5 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 29 z 30 (96,7%; 95%: 83-99%) | 98,3% (iloraz 1,10) | prawdziwe, zostaje |
| 6 | E-sklep jest zauważalną częścią ścieżki zakupowej tego segmentu. | `udzial_esklepu > 0.05` | 28 z 30 (93,3%; 95%: 79-98%) | 25 z 30 (83,3%; 95%: 66-93%) | 77,7% (iloraz 1,42) | prawdziwe, zostaje |

**S1: Częste zakupy wykonawcze** (v1): prawdziwe na próbce 1 3 z 6 (50,0%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje w oknie wiele razy. | `f_transakcje >= 10` | 19 z 30 (63,3%; 95%: 46-78%) | 24 z 30 (80,0%; 95%: 63-90%) | 76,2% (iloraz 110,92) | nieprawdziwe, do poprawki; uwaga: na całym segmencie ≥ 70% |
| 2 | Ostatni zakup typowego członka jest relatywnie niedawny. | `r_dni <= 60` | 19 z 30 (63,3%; 95%: 46-78%) | 15 z 30 (50,0%; 95%: 33-67%) | 58,4% (iloraz 2,68) | nieprawdziwe, do poprawki |
| 3 | Zakupy typowego członka są skoncentrowane w salonach, a nie w e-sklepie. | `udzial_esklepu <= 0.25` | 28 z 30 (93,3%; 95%: 79-98%) | 28 z 30 (93,3%; 95%: 79-98%) | 87,4% (iloraz 1,52) | prawdziwe, zostaje |
| 4 | Koszyk typowego członka opiera się na chemii i klejach oraz płytkach standard. | `udzial_chemia_kleje >= 0.3 and udzial_plytki_standard >= 0.25` | 14 z 30 (46,7%; 95%: 30-64%) | 12 z 30 (40,0%; 95%: 25-58%) | 51,0% (iloraz 26,76) | nieprawdziwe, do poprawki |
| 5 | Typowy członek rzadko korzysta z kodów promocji. | `udzial_transakcji_z_promocja <= 0.1` | 24 z 30 (80,0%; 95%: 63-90%) | 29 z 30 (96,7%; 95%: 83-99%) | 83,4% (iloraz 1,77) | prawdziwe, zostaje |
| 6 | Karta wykonawcy jest w tym segmencie dużo częstsza niż w całej bazie członków z segmentem. | `karta_wykonawcy == true` | 22 z 30 (73,3%; 95%: 56-86%) | 20 z 30 (66,7%; 95%: 49-81%) | 65,5% (iloraz 62,95) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |

**S6: Jednorazowy salonowy koszyk** (v1): prawdziwe na próbce 1 4 z 6 (66,7%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi jeden zakup o relatywnie wysokiej wartości. | `aov_netto_pln >= 1000.0 and f_transakcje == 1` | 18 z 30 (60,0%; 95%: 42-75%) | 22 z 30 (73,3%; 95%: 56-86%) | 65,0% (iloraz 19,44) | nieprawdziwe, do poprawki |
| 2 | Zakupy tego segmentu są salonowe, a e-sklep prawie nie bierze udziału w wartości koszyka. | `udzial_esklepu == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,0% (iloraz 3,20) | prawdziwe, zostaje |
| 3 | W koszyku zwykle przeważają płytki standard. | `udzial_plytki_standard >= 0.5` | 18 z 30 (60,0%; 95%: 42-75%) | 20 z 30 (66,7%; 95%: 49-81%) | 52,9% (iloraz 2,41) | nieprawdziwe, do poprawki |
| 4 | Typowy zakup odbywa się bez kodu promocji. | `udzial_transakcji_z_promocja == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz 2,43) | prawdziwe, zostaje |
| 5 | Zwroty w tym segmencie zwykle nie występują. | `stopa_zwrotow == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,9% (iloraz 1,38) | prawdziwe, zostaje |
| 6 | Ostatni zakup jest zwykle dalszy w czasie niż u ogółu członków z segmentacją. | `r_dni >= 180.0` | 23 z 30 (76,7%; 95%: 59-88%) | 22 z 30 (73,3%; 95%: 56-86%) | 70,1% (iloraz 1,60) | prawdziwe, zostaje |

**S8: Salonowe koszyki płytek** (v1): prawdziwe na próbce 1 5 z 6 (83,3%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Segment kupuje przede wszystkim poza e-sklepem. | `udzial_esklepu == 0.0` | 26 z 30 (86,7%; 95%: 70-95%) | 24 z 30 (80,0%; 95%: 63-90%) | 77,9% (iloraz 2,24) | prawdziwe, zostaje |
| 2 | Typowy członek ma niewiele transakcji w oknie zakupowym. | `f_transakcje <= 2` | 19 z 30 (63,3%; 95%: 46-78%) | 20 z 30 (66,7%; 95%: 49-81%) | 60,6% (iloraz 1,32) | nieprawdziwe, do poprawki |
| 3 | Płytki standard stanowią dużą część wartości zakupów typowego członka. | `udzial_plytki_standard >= 0.45` | 22 z 30 (73,3%; 95%: 56-86%) | 15 z 30 (50,0%; 95%: 33-67%) | 61,7% (iloraz 2,32) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 4 | Zakupy z kodem promocji są dla tej grupy częste. | `udzial_transakcji_z_promocja >= 0.5` | 24 z 30 (80,0%; 95%: 63-90%) | 25 z 30 (83,3%; 95%: 66-93%) | 80,1% (iloraz 2,58) | prawdziwe, zostaje |
| 5 | Typowy członek nie zgłasza zwrotów w analizowanym oknie. | `stopa_zwrotow == 0.0` | 29 z 30 (96,7%; 95%: 83-99%) | 29 z 30 (96,7%; 95%: 83-99%) | 96,7% (iloraz 1,32) | prawdziwe, zostaje |
| 6 | Większość segmentu została pozyskana do Club w salonie. | `kanal_pozyskania == 'salon'` | 21 z 30 (70,0%; 95%: 52-83%) | 25 z 30 (83,3%; 95%: 66-93%) | 65,4% (iloraz 1,37) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |

**S5: Duże koszyki salonowe** (v1): prawdziwe na próbce 1 4 z 6 (66,7%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje przede wszystkim w salonie, a nie w e-sklepie. | `udzial_esklepu <= 0.1` | 20 z 30 (66,7%; 95%: 49-81%) | 23 z 30 (76,7%; 95%: 59-88%) | 75,5% (iloraz 1,64) | nieprawdziwe, do poprawki; uwaga: na całym segmencie ≥ 70% |
| 2 | Typowy członek segmentu ma duży udział płytek standard w wartości zakupów. | `udzial_plytki_standard >= 0.5` | 15 z 30 (50,0%; 95%: 33-67%) | 23 z 30 (76,7%; 95%: 59-88%) | 58,5% (iloraz 2,60) | nieprawdziwe, do poprawki |
| 3 | Typowy członek segmentu robi niewiele zakupów w oknie, najczęściej około dwóch. | `f_transakcje <= 2` | 21 z 30 (70,0%; 95%: 52-83%) | 22 z 30 (73,3%; 95%: 56-86%) | 71,4% (iloraz 1,58) | prawdziwe, zostaje |
| 4 | Typowy członek segmentu ma wysoką średnią wartość pojedynczego zakupu. | `aov_netto_pln >= 1000.0` | 21 z 30 (70,0%; 95%: 52-83%) | 17 z 30 (56,7%; 95%: 39-73%) | 63,6% (iloraz 2,47) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 5 | Typowy członek segmentu nie korzysta z kodów promocji przy zakupach. | `udzial_transakcji_z_promocja == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 2,30) | prawdziwe, zostaje |
| 6 | Typowy członek segmentu trafił do Club przez salon. | `kanal_pozyskania == 'salon'` | 24 z 30 (80,0%; 95%: 63-90%) | 23 z 30 (76,7%; 95%: 59-88%) | 67,9% (iloraz 1,42) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |

**S2: Salonowe koszyki premium** (v1): prawdziwe na próbce 1 4 z 6 (66,7%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu ma ponad połowę wartości zakupów w płytkach premium. | `udzial_plytki_premium > 0.5` | 24 z 30 (80,0%; 95%: 63-90%) | 13 z 30 (43,3%; 95%: 27-61%) | 59,0% (iloraz 37,71) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 2 | Typowy członek segmentu kupuje głównie poza e-sklepem. | `udzial_esklepu < 0.2` | 28 z 30 (93,3%; 95%: 79-98%) | 28 z 30 (93,3%; 95%: 79-98%) | 86,5% (iloraz 1,55) | prawdziwe, zostaje |
| 3 | Typowy członek segmentu ma wysoką średnią wartość jednego zakupu. | `aov_netto_pln >= 1000.0` | 28 z 30 (93,3%; 95%: 79-98%) | 27 z 30 (90,0%; 95%: 74-97%) | 84,9% (iloraz 3,48) | prawdziwe, zostaje |
| 4 | Typowy członek segmentu ma wysoką wartość netto zakupów w oknie po zwrotach. | `m_netto_pln >= 4000.0` | 16 z 30 (53,3%; 95%: 36-70%) | 18 z 30 (60,0%; 95%: 42-75%) | 62,9% (iloraz 5,20) | nieprawdziwe, do poprawki |
| 5 | Typowy członek segmentu nie korzysta z kodów promocyjnych w zakupach z okna. | `udzial_transakcji_z_promocja == 0.0` | 19 z 30 (63,3%; 95%: 46-78%) | 20 z 30 (66,7%; 95%: 49-81%) | 69,9% (iloraz 1,51) | nieprawdziwe, do poprawki |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 1,11) | prawdziwe, zostaje |

**S4: Rzadcy kupujący online** (v1): prawdziwe na próbce 1 6 z 6 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek tego segmentu kupuje prawie wyłącznie w e-sklepie. | `udzial_esklepu >= 0.9` | 28 z 30 (93,3%; 95%: 79-98%) | 30 z 30 (100,0%; 95%: 89-100%) | 98,7% (iloraz 6,65) | prawdziwe, zostaje |
| 2 | Typowy członek robi mało zakupów w badanym oknie. | `f_transakcje <= 2` | 25 z 30 (83,3%; 95%: 66-93%) | 28 z 30 (93,3%; 95%: 79-98%) | 87,4% (iloraz 1,93) | prawdziwe, zostaje |
| 3 | Typowy członek ma niską średnią wartość jednego zakupu na tle bazy. | `aov_netto_pln <= 350.0` | 21 z 30 (70,0%; 95%: 52-83%) | 21 z 30 (70,0%; 95%: 52-83%) | 68,5% (iloraz 1,73) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 4 | Typowy członek nie korzysta z kodów promocji w swoich zakupach. | `udzial_transakcji_z_promocja == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,4% (iloraz 2,19) | prawdziwe, zostaje |
| 5 | Typowy członek nie zwraca zakupów w badanym oknie. | `stopa_zwrotow == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 97,9% (iloraz 1,32) | prawdziwe, zostaje |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,1% (iloraz 1,10) | prawdziwe, zostaje |

**S3: Promocyjne koszyki salonowe** (v1): prawdziwe na próbce 1 5 z 6 (83,3%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek kupuje prawie wyłącznie poza e-sklepem. | `udzial_esklepu == 0.0` | 27 z 30 (90,0%; 95%: 74-97%) | 26 z 30 (86,7%; 95%: 70-95%) | 90,7% (iloraz 2,42) | prawdziwe, zostaje |
| 2 | Typowy członek używa kodu promocji przy wszystkich zakupach w oknie. | `udzial_transakcji_z_promocja == 1.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,9% (iloraz 10,76) | prawdziwe, zostaje |
| 3 | Typowy członek robi mało zakupów w oknie. | `f_transakcje <= 2` | 26 z 30 (86,7%; 95%: 70-95%) | 23 z 30 (76,7%; 95%: 59-88%) | 90,1% (iloraz 1,95) | prawdziwe, zostaje |
| 4 | W koszyku typowego członka dominują płytki standard. | `udzial_plytki_standard >= 0.5` | 10 z 30 (33,3%; 95%: 19-51%) | 14 z 30 (46,7%; 95%: 30-64%) | 51,2% (iloraz 2,06) | nieprawdziwe, do poprawki |
| 5 | Typowy członek nie ma zwrotów w oknie. | `stopa_zwrotow == 0.0` | 28 z 30 (93,3%; 95%: 79-98%) | 29 z 30 (96,7%; 95%: 83-99%) | 98,1% (iloraz 1,31) | prawdziwe, zostaje |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,3% (iloraz 1,10) | prawdziwe, zostaje |

**S0: Zwroty po zakupie** (v1): prawdziwe na próbce 1 4 z 6 (66,7%), karta poniżej 80%.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu zwrócił całą wartość zakupów z okna. | `stopa_zwrotow == 1.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz inf) | prawdziwe, zostaje |
| 2 | Po odjęciu zwrotów typowy członek nie zostawia wartości netto zakupów w oknie. | `m_netto_pln == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz inf) | prawdziwe, zostaje |
| 3 | Typowy członek zrobił tylko jeden zakup w badanym oknie. | `f_transakcje <= 1` | 26 z 30 (86,7%; 95%: 70-95%) | 26 z 30 (86,7%; 95%: 70-95%) | 88,0% (iloraz 4,17) | prawdziwe, zostaje |
| 4 | Zakup typowego członka jest dawny na tle całej bazy z segmentem. | `r_dni >= 300` | 20 z 30 (66,7%; 95%: 49-81%) | 20 z 30 (66,7%; 95%: 49-81%) | 56,5% (iloraz 1,76) | nieprawdziwe, do poprawki |
| 5 | W koszyku typowego członka ważną część stanowią płytki standard. | `udzial_plytki_standard >= 0.3` | 15 z 30 (50,0%; 95%: 33-67%) | 11 z 30 (36,7%; 95%: 22-54%) | 41,5% (iloraz 0,94) | nieprawdziwe, do poprawki |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 1,10) | prawdziwe, zostaje |

### Tabela 4. Twierdzenia kart po poprawce (karta, twierdzenie, wynik, decyzja)

**S9: Promocyjne e-koszyki** (v2): prawdziwe na próbce 1 5 z 5 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje głównie przez e-sklep. | `udzial_esklepu >= 0.5` | 27 z 30 (90,0%; 95%: 74-97%) | 26 z 30 (86,7%; 95%: 70-95%) | 80,9% (iloraz 6,59) | prawdziwe, zostaje |
| 2 | Typowy członek segmentu często używa kodów promocji przy zakupach. | `udzial_transakcji_z_promocja >= 0.5` | 28 z 30 (93,3%; 95%: 79-98%) | 27 z 30 (90,0%; 95%: 74-97%) | 89,1% (iloraz 4,63) | prawdziwe, zostaje |
| 3 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,8% (iloraz 1,14) | prawdziwe, zostaje |
| 4 | Typowy członek segmentu ma niską średnią wartość pojedynczego zakupu. | `aov_netto_pln <= 350.0` | 25 z 30 (83,3%; 95%: 66-93%) | 24 z 30 (80,0%; 95%: 63-90%) | 80,4% (iloraz 2,77) | prawdziwe, zostaje |
| 5 | Typowy członek segmentu ma bardzo mały udział płytek premium w zakupach. | `udzial_plytki_premium <= 0.05` | 26 z 30 (86,7%; 95%: 70-95%) | 25 z 30 (83,3%; 95%: 66-93%) | 89,0% (iloraz 1,25) | prawdziwe, zostaje |

**S7: Armatura wielokanałowo** (v2): prawdziwe na próbce 1 5 z 6 (83,3%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Armatura jest główną kategorią w koszyku typowego członka tego segmentu. | `udzial_armatura >= 0.3` | 21 z 30 (70,0%; 95%: 52-83%) | 22 z 30 (73,3%; 95%: 56-86%) | 57,2% (iloraz 3,75) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 2 | Akcesoria mają zauważalny udział w zakupach typowego członka segmentu. | `udzial_akcesoria >= 0.1` | 17 z 30 (56,7%; 95%: 39-73%) | 13 z 30 (43,3%; 95%: 27-61%) | 59,0% (iloraz 2,01) | nieprawdziwe po poprawce |
| 3 | Płytki standard mają ograniczony udział w zakupach typowego członka segmentu. | `udzial_plytki_standard <= 0.2` | 26 z 30 (86,7%; 95%: 70-95%) | 28 z 30 (93,3%; 95%: 79-98%) | 87,7% (iloraz 2,23) | prawdziwe, zostaje |
| 4 | Płytki premium mają marginalny udział w zakupach typowego członka segmentu. | `udzial_plytki_premium <= 0.05` | 29 z 30 (96,7%; 95%: 83-99%) | 28 z 30 (93,3%; 95%: 79-98%) | 89,9% (iloraz 1,23) | prawdziwe, zostaje |
| 5 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 29 z 30 (96,7%; 95%: 83-99%) | 98,3% (iloraz 1,10) | prawdziwe, zostaje |
| 6 | E-sklep jest zauważalną częścią ścieżki zakupowej tego segmentu. | `udzial_esklepu > 0.05` | 28 z 30 (93,3%; 95%: 79-98%) | 25 z 30 (83,3%; 95%: 66-93%) | 77,7% (iloraz 1,42) | prawdziwe, zostaje |

**S1: Salonowe zakupy wykonawcze** (v2): prawdziwe na próbce 1 5 z 6 (83,3%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu ma niższą średnią wartość pojedynczego zakupu niż przeciętnie w bazie członków z segmentem. | `aov_netto_pln <= 400.0` | 26 z 30 (86,7%; 95%: 70-95%) | 29 z 30 (96,7%; 95%: 83-99%) | 89,1% (iloraz 2,26) | prawdziwe, zostaje |
| 2 | Ostatni zakup typowego członka jest relatywnie niedawny na tle całej bazy członków z segmentem. | `r_dni <= 120` | 19 z 30 (63,3%; 95%: 46-78%) | 21 z 30 (70,0%; 95%: 52-83%) | 72,1% (iloraz 1,94) | nieprawdziwe po poprawce; uwaga: na całym segmencie ≥ 70% |
| 3 | Zakupy typowego członka są skoncentrowane w salonach, a nie w e-sklepie. | `udzial_esklepu <= 0.25` | 28 z 30 (93,3%; 95%: 79-98%) | 28 z 30 (93,3%; 95%: 79-98%) | 87,4% (iloraz 1,52) | prawdziwe, zostaje |
| 4 | Płytki premium mają niski udział w koszyku typowego członka tego segmentu. | `udzial_plytki_premium <= 0.1` | 29 z 30 (96,7%; 95%: 83-99%) | 28 z 30 (93,3%; 95%: 79-98%) | 92,8% (iloraz 1,18) | prawdziwe, zostaje |
| 5 | Typowy członek rzadko korzysta z kodów promocji. | `udzial_transakcji_z_promocja <= 0.1` | 24 z 30 (80,0%; 95%: 63-90%) | 29 z 30 (96,7%; 95%: 83-99%) | 83,4% (iloraz 1,77) | prawdziwe, zostaje |
| 6 | Karta wykonawcy jest w tym segmencie dużo częstsza niż w całej bazie członków z segmentem. | `karta_wykonawcy == true` | 22 z 30 (73,3%; 95%: 56-86%) | 20 z 30 (66,7%; 95%: 49-81%) | 65,5% (iloraz 62,95) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |

**S6: Jednorazowy salonowy koszyk** (v2): prawdziwe na próbce 1 6 z 6 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu robi jeden zakup w oknie. | `f_transakcje == 1` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 96,9% (iloraz 7,85) | prawdziwe, zostaje |
| 2 | Zakupy tego segmentu są salonowe, a e-sklep prawie nie bierze udziału w wartości koszyka. | `udzial_esklepu == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,0% (iloraz 3,20) | prawdziwe, zostaje |
| 3 | Większość członków tego segmentu nie została pozyskana online. | `pozyskany_online == false` | 27 z 30 (90,0%; 95%: 74-97%) | 23 z 30 (76,7%; 95%: 59-88%) | 75,6% (iloraz 1,34) | prawdziwe, zostaje |
| 4 | Typowy zakup odbywa się bez kodu promocji. | `udzial_transakcji_z_promocja == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz 2,43) | prawdziwe, zostaje |
| 5 | Zwroty w tym segmencie zwykle nie występują. | `stopa_zwrotow == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,9% (iloraz 1,38) | prawdziwe, zostaje |
| 6 | Ostatni zakup jest zwykle dalszy w czasie niż u ogółu członków z segmentacją. | `r_dni >= 180.0` | 23 z 30 (76,7%; 95%: 59-88%) | 22 z 30 (73,3%; 95%: 56-86%) | 70,1% (iloraz 1,60) | prawdziwe, zostaje |

**S5: Salonowe duże koszyki** (v2): prawdziwe na próbce 1 6 z 6 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu kupuje większość wartościowo poza e-sklepem. | `udzial_esklepu <= 0.5` | 29 z 30 (96,7%; 95%: 83-99%) | 30 z 30 (100,0%; 95%: 89-100%) | 98,7% (iloraz 1,43) | prawdziwe, zostaje |
| 2 | Typowy członek segmentu ma istotny udział płytek standard w wartości zakupów. | `udzial_plytki_standard >= 0.3` | 29 z 30 (96,7%; 95%: 83-99%) | 26 z 30 (86,7%; 95%: 70-95%) | 85,8% (iloraz 2,13) | prawdziwe, zostaje |
| 3 | Typowy członek segmentu robi niewiele zakupów w oknie, najczęściej około dwóch. | `f_transakcje <= 2` | 21 z 30 (70,0%; 95%: 52-83%) | 22 z 30 (73,3%; 95%: 56-86%) | 71,4% (iloraz 1,58) | prawdziwe, zostaje |
| 4 | Typowy członek segmentu ma wysoką średnią wartość pojedynczego zakupu. | `aov_netto_pln >= 1000.0` | 21 z 30 (70,0%; 95%: 52-83%) | 17 z 30 (56,7%; 95%: 39-73%) | 63,6% (iloraz 2,47) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 5 | Typowy członek segmentu nie korzysta z kodów promocji przy zakupach. | `udzial_transakcji_z_promocja == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 2,30) | prawdziwe, zostaje |
| 6 | Typowy członek segmentu trafił do Club przez salon. | `kanal_pozyskania == 'salon'` | 24 z 30 (80,0%; 95%: 63-90%) | 23 z 30 (76,7%; 95%: 59-88%) | 67,9% (iloraz 1,42) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |

**S2: Salonowe koszyki premium** (v2): prawdziwe na próbce 1 6 z 6 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu ma ponad połowę wartości zakupów w płytkach premium. | `udzial_plytki_premium > 0.5` | 24 z 30 (80,0%; 95%: 63-90%) | 13 z 30 (43,3%; 95%: 27-61%) | 59,0% (iloraz 37,71) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 2 | Typowy członek segmentu kupuje głównie poza e-sklepem. | `udzial_esklepu < 0.2` | 28 z 30 (93,3%; 95%: 79-98%) | 28 z 30 (93,3%; 95%: 79-98%) | 86,5% (iloraz 1,55) | prawdziwe, zostaje |
| 3 | Typowy członek segmentu ma wysoką średnią wartość jednego zakupu. | `aov_netto_pln >= 1000.0` | 28 z 30 (93,3%; 95%: 79-98%) | 27 z 30 (90,0%; 95%: 74-97%) | 84,9% (iloraz 3,48) | prawdziwe, zostaje |
| 4 | Typowy członek segmentu ma wysoki udział marży w wartości zakupów. | `udzial_marzy >= 0.35` | 27 z 30 (90,0%; 95%: 74-97%) | 25 z 30 (83,3%; 95%: 66-93%) | 87,7% (iloraz 8,87) | prawdziwe, zostaje |
| 5 | U typowego członka segmentu kody promocyjne obejmują najwyżej około jedną trzecią zakupów. | `udzial_transakcji_z_promocja <= 0.34` | 25 z 30 (83,3%; 95%: 66-93%) | 25 z 30 (83,3%; 95%: 66-93%) | 87,6% (iloraz 1,43) | prawdziwe, zostaje |
| 6 | Typowy członek segmentu nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 1,11) | prawdziwe, zostaje |

**S0: Zwroty po zakupie** (v2): prawdziwe na próbce 1 6 z 6 (100,0%), karta przechodzi.

| # | Twierdzenie | Warunek | Wynik: próbka 1 | Próbka 2 | Cały segment | Decyzja |
|---|---|---|---|---|---|---|
| 1 | Typowy członek segmentu zwrócił całą wartość zakupów z okna. | `stopa_zwrotow == 1.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz inf) | prawdziwe, zostaje |
| 2 | Po odjęciu zwrotów typowy członek nie zostawia wartości netto zakupów w oknie. | `m_netto_pln == 0.0` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 100,0% (iloraz inf) | prawdziwe, zostaje |
| 3 | Typowy członek zrobił tylko jeden zakup w badanym oknie. | `f_transakcje <= 1` | 26 z 30 (86,7%; 95%: 70-95%) | 26 z 30 (86,7%; 95%: 70-95%) | 88,0% (iloraz 4,17) | prawdziwe, zostaje |
| 4 | Typowy członek ma zakup sprzed dłuższego czasu niż większość bazy z segmentem. | `r_dni >= 250` | 21 z 30 (70,0%; 95%: 52-83%) | 22 z 30 (73,3%; 95%: 56-86%) | 61,1% (iloraz 1,67) | prawdziwe, zostaje; uwaga: na całym segmencie < 70% |
| 5 | U typowego członka chemia budowlana i kleje mają niski udział w wartości zakupów. | `udzial_chemia_kleje <= 0.1` | 25 z 30 (83,3%; 95%: 66-93%) | 26 z 30 (86,7%; 95%: 70-95%) | 82,8% (iloraz 1,18) | prawdziwe, zostaje |
| 6 | Typowy członek nie ma karty wykonawcy. | `karta_wykonawcy == false` | 30 z 30 (100,0%; 95%: 89-100%) | 30 z 30 (100,0%; 95%: 89-100%) | 99,7% (iloraz 1,10) | prawdziwe, zostaje |

### Tabela 5. Informacja zwrotna wysłana do modelu

**S9**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 3 prawdziwych twierdzeń z 6 (50,0%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu kupuje głównie przez e-sklep.” (warunek: udzial_esklepu >= 0.5): spełnia 27 z 30 członków próbki (90,0%) - prawdziwe
- „Typowy członek segmentu często używa kodów promocji przy zakupach.” (warunek: udzial_transakcji_z_promocja >= 0.5): spełnia 28 z 30 członków próbki (93,3%) - prawdziwe
- „Typowy członek segmentu ma istotny udział akcesoriów w wartości zakupów.” (warunek: udzial_akcesoria >= 0.25): spełnia 16 z 30 członków próbki (53,3%) - NIEPRAWDZIWE
- „Typowy członek segmentu ma wyższą niż bazowa skłonność do zwrotów.” (warunek: stopa_zwrotow > 0.05): spełnia 15 z 30 członków próbki (50,0%) - NIEPRAWDZIWE
- „Typowy członek segmentu został pozyskany online.” (warunek: pozyskany_online == true): spełnia 19 z 30 członków próbki (63,3%) - NIEPRAWDZIWE
- „Typowy członek segmentu nie ma karty wykonawcy.” (warunek: karta_wykonawcy == false): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S7**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 4 prawdziwych twierdzeń z 6 (66,7%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu robi co najmniej cztery zakupy w analizowanym oknie.” (warunek: f_transakcje >= 4): spełnia 17 z 30 członków próbki (56,7%) - NIEPRAWDZIWE
- „Segment ma relatywnie świeży ostatni zakup względem ogółu członków.” (warunek: r_dni <= 125): spełnia 13 z 30 członków próbki (43,3%) - NIEPRAWDZIWE
- „Armatura jest główną kategorią w koszyku typowego członka tego segmentu.” (warunek: udzial_armatura >= 0.3): spełnia 21 z 30 członków próbki (70,0%) - prawdziwe
- „Płytki premium mają marginalny udział w zakupach typowego członka segmentu.” (warunek: udzial_plytki_premium <= 0.05): spełnia 29 z 30 członków próbki (96,7%) - prawdziwe
- „Typowy członek segmentu nie ma karty wykonawcy.” (warunek: karta_wykonawcy == false): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „E-sklep jest zauważalną częścią ścieżki zakupowej tego segmentu.” (warunek: udzial_esklepu > 0.05): spełnia 28 z 30 członków próbki (93,3%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S1**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 3 prawdziwych twierdzeń z 6 (50,0%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu kupuje w oknie wiele razy.” (warunek: f_transakcje >= 10): spełnia 19 z 30 członków próbki (63,3%) - NIEPRAWDZIWE
- „Ostatni zakup typowego członka jest relatywnie niedawny.” (warunek: r_dni <= 60): spełnia 19 z 30 członków próbki (63,3%) - NIEPRAWDZIWE
- „Zakupy typowego członka są skoncentrowane w salonach, a nie w e-sklepie.” (warunek: udzial_esklepu <= 0.25): spełnia 28 z 30 członków próbki (93,3%) - prawdziwe
- „Koszyk typowego członka opiera się na chemii i klejach oraz płytkach standard.” (warunek: udzial_chemia_kleje >= 0.3 and udzial_plytki_standard >= 0.25): spełnia 14 z 30 członków próbki (46,7%) - NIEPRAWDZIWE
- „Typowy członek rzadko korzysta z kodów promocji.” (warunek: udzial_transakcji_z_promocja <= 0.1): spełnia 24 z 30 członków próbki (80,0%) - prawdziwe
- „Karta wykonawcy jest w tym segmencie dużo częstsza niż w całej bazie członków z segmentem.” (warunek: karta_wykonawcy == true): spełnia 22 z 30 członków próbki (73,3%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S6**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 4 prawdziwych twierdzeń z 6 (66,7%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu robi jeden zakup o relatywnie wysokiej wartości.” (warunek: aov_netto_pln >= 1000.0 and f_transakcje == 1): spełnia 18 z 30 członków próbki (60,0%) - NIEPRAWDZIWE
- „Zakupy tego segmentu są salonowe, a e-sklep prawie nie bierze udziału w wartości koszyka.” (warunek: udzial_esklepu == 0.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „W koszyku zwykle przeważają płytki standard.” (warunek: udzial_plytki_standard >= 0.5): spełnia 18 z 30 członków próbki (60,0%) - NIEPRAWDZIWE
- „Typowy zakup odbywa się bez kodu promocji.” (warunek: udzial_transakcji_z_promocja == 0.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „Zwroty w tym segmencie zwykle nie występują.” (warunek: stopa_zwrotow == 0.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „Ostatni zakup jest zwykle dalszy w czasie niż u ogółu członków z segmentacją.” (warunek: r_dni >= 180.0): spełnia 23 z 30 członków próbki (76,7%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S5**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 4 prawdziwych twierdzeń z 6 (66,7%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu kupuje przede wszystkim w salonie, a nie w e-sklepie.” (warunek: udzial_esklepu <= 0.1): spełnia 20 z 30 członków próbki (66,7%) - NIEPRAWDZIWE
- „Typowy członek segmentu ma duży udział płytek standard w wartości zakupów.” (warunek: udzial_plytki_standard >= 0.5): spełnia 15 z 30 członków próbki (50,0%) - NIEPRAWDZIWE
- „Typowy członek segmentu robi niewiele zakupów w oknie, najczęściej około dwóch.” (warunek: f_transakcje <= 2): spełnia 21 z 30 członków próbki (70,0%) - prawdziwe
- „Typowy członek segmentu ma wysoką średnią wartość pojedynczego zakupu.” (warunek: aov_netto_pln >= 1000.0): spełnia 21 z 30 członków próbki (70,0%) - prawdziwe
- „Typowy członek segmentu nie korzysta z kodów promocji przy zakupach.” (warunek: udzial_transakcji_z_promocja == 0.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „Typowy członek segmentu trafił do Club przez salon.” (warunek: kanal_pozyskania == 'salon'): spełnia 24 z 30 członków próbki (80,0%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S2**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 4 prawdziwych twierdzeń z 6 (66,7%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu ma ponad połowę wartości zakupów w płytkach premium.” (warunek: udzial_plytki_premium > 0.5): spełnia 24 z 30 członków próbki (80,0%) - prawdziwe
- „Typowy członek segmentu kupuje głównie poza e-sklepem.” (warunek: udzial_esklepu < 0.2): spełnia 28 z 30 członków próbki (93,3%) - prawdziwe
- „Typowy członek segmentu ma wysoką średnią wartość jednego zakupu.” (warunek: aov_netto_pln >= 1000.0): spełnia 28 z 30 członków próbki (93,3%) - prawdziwe
- „Typowy członek segmentu ma wysoką wartość netto zakupów w oknie po zwrotach.” (warunek: m_netto_pln >= 4000.0): spełnia 16 z 30 członków próbki (53,3%) - NIEPRAWDZIWE
- „Typowy członek segmentu nie korzysta z kodów promocyjnych w zakupach z okna.” (warunek: udzial_transakcji_z_promocja == 0.0): spełnia 19 z 30 członków próbki (63,3%) - NIEPRAWDZIWE
- „Typowy członek segmentu nie ma karty wykonawcy.” (warunek: karta_wykonawcy == false): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

**S0**

```text
Sprawdziliśmy twierdzenia tej karty na losowej próbce 30 członków segmentu. Twierdzenie uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej 70% członków próbki. Karta przechodzi, gdy prawdziwych jest co najmniej 80% jej twierdzeń. Ta karta ma 4 prawdziwych twierdzeń z 6 (66,7%), więc wymaga poprawki.

Wyniki na próbce:
- „Typowy członek segmentu zwrócił całą wartość zakupów z okna.” (warunek: stopa_zwrotow == 1.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „Po odjęciu zwrotów typowy członek nie zostawia wartości netto zakupów w oknie.” (warunek: m_netto_pln == 0.0): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe
- „Typowy członek zrobił tylko jeden zakup w badanym oknie.” (warunek: f_transakcje <= 1): spełnia 26 z 30 członków próbki (86,7%) - prawdziwe
- „Zakup typowego członka jest dawny na tle całej bazy z segmentem.” (warunek: r_dni >= 300): spełnia 20 z 30 członków próbki (66,7%) - NIEPRAWDZIWE
- „W koszyku typowego członka ważną część stanowią płytki standard.” (warunek: udzial_plytki_standard >= 0.3): spełnia 15 z 30 członków próbki (50,0%) - NIEPRAWDZIWE
- „Typowy członek nie ma karty wykonawcy.” (warunek: karta_wykonawcy == false): spełnia 30 z 30 członków próbki (100,0%) - prawdziwe

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało co najmniej 70% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie.
```

### Tabela 6. Wypełnienie kolumn `club_czlonkowie`, % niepustych wartości

| Kolumna | Wszyscy członkowie (380 000) | Zbiór segmentacji (213 916) | W warunkach kart |
|---|---|---|---|
| `id_czlonka` | 100,00 | 100,00 | nie |
| `data_rejestracji` | 100,00 | 100,00 | nie |
| `kanal_pozyskania` | 100,00 | 100,00 | tak |
| `id_salonu_macierzystego` | 51,96 | 49,48 | nie |
| `kod_pocztowy` | 100,00 | 100,00 | nie |
| `miasto` | 100,00 | 100,00 | nie |
| `wojewodztwo` | 100,00 | 100,00 | nie |
| `rok_urodzenia` | 29,04 | 29,01 | nie |
| `plec` | 40,86 | 41,00 | nie |
| `typ_karty` | 100,00 | 100,00 | tak |
| `zgoda_email` | 100,00 | 100,00 | nie |
| `data_zgody_email` | 41,58 | 56,54 | nie |
| `zgoda_sms` | 100,00 | 100,00 | nie |
| `status` | 100,00 | 100,00 | nie |
| `data_blokady` | 0,17 | 0,30 | nie |
| `id_konta_esklep` | 45,00 | 67,59 | nie |
| `punkty_saldo` | 100,00 | 100,00 | nie |

### Tabela 7. Wypełnienie kolumn, których używają warunki kart

| Kolumna warunku | Źródło | Wypełnione, % | Oznaczenie (< 50%) |
|---|---|---|---|
| `r_dni` | `cechy_segmentacji.r_dni` | 100,00 | nie |
| `f_transakcje` | `cechy_segmentacji.f_transakcje` | 100,00 | nie |
| `m_netto_pln` | `cechy_segmentacji.m_netto_pln` | 100,00 | nie |
| `sprzedaz_netto_pln` | `cechy_segmentacji.sprzedaz_netto_pln` | 100,00 | nie |
| `udzial_esklepu` | `cechy_segmentacji.udzial_esklepu` | 100,00 | nie |
| `udzial_plytki_standard` | `cechy_segmentacji.udzial_plytki_standard` | 100,00 | nie |
| `udzial_plytki_premium` | `cechy_segmentacji.udzial_plytki_premium` | 100,00 | nie |
| `udzial_ceramika_sanitarna` | `cechy_segmentacji.udzial_ceramika_sanitarna` | 100,00 | nie |
| `udzial_armatura` | `cechy_segmentacji.udzial_armatura` | 100,00 | nie |
| `udzial_chemia_kleje` | `cechy_segmentacji.udzial_chemia_kleje` | 100,00 | nie |
| `udzial_akcesoria` | `cechy_segmentacji.udzial_akcesoria` | 100,00 | nie |
| `stopa_zwrotow` | `cechy_segmentacji.stopa_zwrotow` | 100,00 | nie |
| `udzial_transakcji_z_promocja` | `cechy_segmentacji.udzial_transakcji_z_promocja` | 100,00 | nie |
| `pozyskany_online` | `club_czlonkowie.kanal_pozyskania` | 100,00 | nie |
| `karta_wykonawcy` | `club_czlonkowie.typ_karty` | 100,00 | nie |
| `kanal_pozyskania` | `club_czlonkowie.kanal_pozyskania` | 100,00 | nie |
| `udzial_meble` | `cechy_segmentacji.udzial_plytki_standard`, `cechy_segmentacji.udzial_plytki_premium`, `cechy_segmentacji.udzial_ceramika_sanitarna`, `cechy_segmentacji.udzial_armatura`, `cechy_segmentacji.udzial_chemia_kleje`, `cechy_segmentacji.udzial_akcesoria` | 100,00 | nie |
| `aov_netto_pln` | `cechy_segmentacji.sprzedaz_netto_pln`, `cechy_segmentacji.f_transakcje` | 100,00 | nie |
| `udzial_marzy` | `sprzedaz_transakcje.marza_pln`, `sprzedaz_transakcje.wartosc_netto` | 100,00 | nie |

### Tabela 8. Obie wersje kart na sprawdzianach z docs/c1_karty.md (cała populacja)

| Wersja | Pokrycie w segmencie ≥ 50% (spr. 3) | Iloraz ≥ 1,5 (spr. 4) | Oba (3 i 4) | Karty rozpoznane (spr. 5) | Liczby bez źródła (spr. 6) | Zakazane tematy (spr. 2) |
|---|---|---|---|---|---|---|
| karty v1 | 59 z 60 | 42 z 60 | 42 z 60 (70,00%) | 7 z 10 | 5 z 176 | 0 |
| karty v2 | 59 z 59 | 38 z 59 | 38 z 59 (64,41%) | 8 z 10 | 3 z 168 | 0 |

## SQL i kod

**Uruchomienie** z katalogu głównego repozytorium, w tej kolejności. W bazie muszą być `konta_techniczne`
i `cechy_segmentacji` dla 2026-09-30, a w `versions/v2_hdbscan/artefakty/` zapisany model. Klucz API dla kroku 2 leży
w `.env`.

```bash
# 1. Weryfikacja kart v1 (próbka 1, próbka 2, cały segment, wypełnienie kolumn), ok. 30 s
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --karty docs/c1_karty_v1.json
# 2. Poprawka kart < 80% na próbce 1: 7 wywołań modelu, ok. 75 s -> docs/c1_karty_v2.json
PYTHONPATH=api poetry run python -m api.ai.segmentacja.karty --popraw \
    api/api/ai/segmentacja/evals/wyniki_weryfikacja_karty_v1.json
# 3. Ta sama weryfikacja kart v2
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --karty docs/c1_karty_v2.json
# 4. Sprawdziany z docs/c1_karty.md dla kart v2 (tabela 8)
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_sprawdziany --karty docs/c1_karty_v2.json \
    --wyniki api/api/ai/segmentacja/evals/wyniki_karty_v2.json --tabele api/api/ai/segmentacja/evals/tabele_karty_v2.md
# 5. Tabele raportu -> api/api/ai/segmentacja/evals/tabele_weryfikacja.md
PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_weryfikacja --tabele
```

Krok 2 woła model, więc ponowne uruchomienie da inne karty. Kroki 1, 3, 4 i 5 na zapisanych plikach kart dają za każdym
razem te same liczby. Poprawka zużyła 94 200 tokenów wejścia i 13 978 tokenów wyjścia (suma pól `odpowiedz`
poprawionych kart w `docs/c1_karty_v2.json`). Testy: `api/tests/test_karty_weryfikacja.py`.

**Skąd pochodzi każda liczba.**

| Tabela | Funkcja i plik |
|---|---|
| 1 | `karty_weryfikacja.sprawdziany` na `evals/wyniki_weryfikacja_karty_v1.json` i `..._karty_v2.json` |
| 1a, 2, 3, 4 | `karty_weryfikacja.zweryfikuj`: `probka`, `wynik_na_probce` (próbki), `karty_sprawdziany.pokrycia` (cały segment), `wilson` |
| 5 | `karty.informacja_zwrotna` (szablon `INFORMACJA_ZWROTNA`, SHA-256 `6778d3be…`), zapisana w `docs/c1_karty_v2.json` |
| 6, 7 | `karty_weryfikacja.wypelnienie` (zapytania niżej) i mapa źródeł `ZRODLA_KOLUMN` |
| 8 | `karty_sprawdziany.ocen` na kartach v1 i v2: `evals/wyniki_karty_v1.json`, `evals/wyniki_karty_v2.json` |
| liczby we wnioskach | tabele 1-6; twierdzenie S9 „pozyskany online”: tabela 3 (próbka 1) i wiersz 5 karty S9 w tabeli 3 docs/c1_karty.md (cały segment) |

Wypełnienie kolumn (tabele 6 i 7). Kod składa pierwsze dwa zapytania dla każdej kolumny `club_czlonkowie` z listy
`information_schema.columns`:

```sql
-- club_czlonkowie: wszyscy członkowie (tabela 6, kolumna „Wszyscy członkowie”)
SELECT count(*), count("id_czlonka"), count("data_rejestracji"), count("kanal_pozyskania"), ... FROM club_czlonkowie;
-- club_czlonkowie: zbiór segmentacji (tabela 6, kolumna „Zbiór segmentacji”)
SELECT count(*), count(c."id_czlonka"), ... FROM club_czlonkowie c
WHERE c.id_czlonka IN (SELECT id_czlonka FROM cechy_segmentacji WHERE t0 = $t0);
-- cechy zakupów (tabela 7)
SELECT count(*), count(r_dni), count(f_transakcje), ... FROM cechy_segmentacji WHERE t0 = $t0;
-- marża (tabela 7, udzial_marzy)
SELECT count(*), count(marza_pln), count(wartosc_netto) FROM sprzedaz_transakcje
WHERE data_czas >= CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH
  AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
  AND id_czlonka IN (SELECT id_czlonka FROM cechy_segmentacji WHERE t0 = $t0);
```

Członkowie i ich cechy to ta sama tabela co w docs/c1_karty.md (`karty.tabela_klientow`: `cechy_segmentacji` dla t0,
segment zapisanego modelu, kanał pozyskania i marża z zapytań wypisanych w docs/c1_profile.md). Próbka i wynik
twierdzenia na próbce:

```python
def probka(t, segment, ziarno, n=30):
    czlonkowie = sorted(t.index[t["segment"] == segment])
    rng = np.random.default_rng([ziarno, segment])
    return sorted(czlonkowie[i] for i in rng.choice(len(czlonkowie), size=n, replace=False))

def wynik_na_probce(t, warunek, ids):
    p = t.loc[ids]
    spelnia = karty.sprawdz_warunek(p, warunek)           # ten sam parser warunków co w docs/c1_karty.md
    brak = p[kolumny_warunku].isna().any(axis=1)         # brak wartości = niespełniony
    k = int((spelnia & ~brak).sum())
    return {"spelnia": k, "pct": 100 * k / len(ids), "prawdziwe": 100 * k / len(ids) >= 70}

# karta: odsetek prawdziwych twierdzeń >= 80 -> przechodzi; inaczej karty.popraw_karty (nowe wywołanie modelu)
```

Poprawka (`karty.popraw_karte`) wysyła do modelu to samo polecenie `POLECENIE` (SHA-256 `aeecbd85…`, jak w kartach v1)
i rozmowę z trzech wiadomości: dane segmentu (te same co dla kart v1, kod sprawdza sumę SHA-256), poprzednią kartę jako
odpowiedź modelu i informację zwrotną z tabeli 5.
