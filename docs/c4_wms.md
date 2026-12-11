# C4: Moduł przy doku a WMS: 200 operacji, dokument, magazynier i efekt w PLN

Data raportu: 2026-12-11 · Wersja: serwis `edge/dok/` z Liczeniem palet v4 (detektor `v4_onnx`, licznik v3b strojony)
i regułą niezgodności „|licznik − dokument| ≥ 2 szt.” · Zbiory: wszystkie 200 operacji z klipami (40 walidacyjnych
i 160 testowych), prawda z liczenia ręcznego; spory: `wms_spory` (360) · Stan danych: eksport z 2026-09-30

## Wnioski

Na wszystkich 200 operacjach z nagraniem serwis zgłosił 30 niezgodności z dokumentem WMS:
- 24 były prawdziwe, bo dokument naprawdę różnił się od liczenia ręcznego;
- 6 to fałszywe alarmy, w których pomylił się licznik.

Zgłoszenia trafiają częściej, niż chybiają (W3). Serwis nie pominął żadnego z 24 złych dokumentów (W4). Każdy z nich
mylił się o co najmniej 2 sztuki.

Magazynier wpisał złą liczbę w 17 operacjach. W 8 z nich przepisał błędną liczbę z dokumentu, więc jego wpis tego
błędu nie ujawnił. Licznik myli się w większej liczbie operacji niż magazynier, 42 wobec 17, więc W5 obalił. Błędy
licznika są jednak prawie zawsze o 1 sztukę i w paletach zawsze w dół, a błędy magazyniera zwykle o 2 i więcej.

Na danych `wms_spory` (360 sporów rocznie, średnia nota 1 835 PLN, 40% przegranych) i założeniach właścicieli
(8% przegranych przy dowodzie od Marka Dudka, sprzęt 35 000 PLN od Kamila Nowickiego) korzyść wynosi:
- 211 000 PLN rocznie, gdy dowód jest w każdym sporze; sprzęt zwraca się wtedy w 2,0 miesiąca;
- 166 690 PLN rocznie w wariancie ostrożnym, z dowodem tylko w 79% sporów, w których licznik liczy dokładnie; zwrot
  w 2,5 miesiąca (W7).

Dla Glazurexu: zgłoszenie z modułu warto traktować jako mocny sygnał, ale jego sedno to 8% przegranych przy dowodzie.
Tej liczby nie da się sprawdzić w danych: dziś przegląd nagrania nie obniża odsetka przegranych. Sprzęt zwraca się
w roku nawet wtedy, gdy przegrane spadną tylko do 33%.

## Tabele

Liczby pochodzą z `api/api/ai/detektor_dok/evals/c4_wms.py`. Wyniki są w `wyniki_c4_wms.json`, a tabele
w `tabele_c4_wms.md` (ścieżki względem `api/api/ai/detektor_dok/evals/`). Założenia rachunku są w
`api/api/contexts_boundaries/doki_bc/zalozenia.yaml`, w sekcji `efekt_wms`: przy każdej wartości jest źródło albo osoba,
która ją podała.

**Jak liczyłem.**
- **Serwis.** Wszystkie 200 klipów przeszło przez działający serwis (`POST /operacje`, 2 operacje naraz, moduł
  `dok-wms`) z ustawieniami takimi jak w docs/c4_dok_serwis.md. Dokument pochodził z lokalnej kopii WMS, linia
  z metadanych klipu. Ten krok skończył się, zanim otworzyłem prawdę.
- **Prawda.** Liczenie ręczne z `klipy_walidacja_gt.parquet` i `klipy_test_gt.parquet`.
  - Prawdę testową otworzyłem drugi raz (pierwszy raz przy ocenie końcowej, docs/c4_licznik_v3.md), za zgodą
    prowadzącego projekt. To pomiar skutku serwisu, a nie ocena nowej wersji: niczego nie stroiłem.
  - Liczby z dokumentu i wpis magazyniera wziąłem z `klipy_metadane`. Liczby z dokumentu są tam te same co w WMS,
    skrypt to sprawdza.
- **Definicje** (na operację, palety i kartony razem):
  - zgłoszenie: serwis zwrócił „niezgodność do potwierdzenia”;
  - dokument zły: dokument różni się od liczenia ręcznego;
  - prawdziwe zgłoszenie: zgłoszenie przy złym dokumencie;
  - fałszywy alarm: zgłoszenie przy dobrym dokumencie;
  - magazynier wpisał złą liczbę: wpis różni się od liczenia ręcznego.

### Tabela 1. Sprawdziany

Hipotezy, sprawdziany i progi obalenia zapisałem w opisie `c4_wms.py` przed uruchomieniem serwisu i przed otwarciem
prawdy.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| W1 | Serwis jest powtarzalny | palety i kartony 40 operacji walidacyjnych wobec przebiegu z docs/c4_dok_serwis.md | inna liczba w którejkolwiek | inna w 0 z 40 | nie obalił |
| W2 | Serwis liczy na teście to samo co oceniony licznik v3b (PyTorch) | 160 operacji testowych wobec `wyniki_c4_licznik_v3_test.json` | inna liczba w którejkolwiek | inna w 0 ze 160 | nie obalił |
| W3 | Zgłoszenia częściej trafiają, niż chybiają | prawdziwe / wszystkie zgłoszenia, 200 operacji | < 50% | 24 z 30 (80%) | nie obalił |
| W4 | Serwis nie przepuszcza dużych błędów dokumentu | zgłoszone / dokumenty złe o ≥ 2 szt. | < 90% | 24 z 24 (100%) | nie obalił |
| W5 | Licznik myli się w mniejszej liczbie operacji niż magazynier | operacje z błędem licznika wobec operacji z błędnym wpisem | licznik w większej liczbie | licznik 42, magazynier 17 | **obalił** |
| W6 | Wartości z polecenia zgadzają się z `wms_spory` | liczba sporów, nota, przegrane i minuty z danych po zaokrągleniu | inna wartość | 360, 1 835 PLN, 40%, 46 min: wszystkie zgodne | nie obalił |
| W7 | Sprzęt zwraca się w ciągu roku także w wariancie ostrożnym | zwrot w wariancie B | > 12 miesięcy | 2,5 miesiąca | nie obalił |

W2 rozszerza wcześniejszy sprawdzian E2 (docs/c4_edge.md) z walidacji na test: ONNX w serwisie liczy na 160
operacjach testowych dokładnie to samo co licznik oceniony w PyTorch.

### Tabela 2. Zgłoszenia, dokumenty i magazynier

| Miara | Wszystkie (200) | Walidacja (40) | Test (160) | Dzień (130) | Noc (70) | PZ (100) | WZ (100) |
|---|---|---|---|---|---|---|---|
| zgłoszenia niezgodności z dokumentem | 30 | 5 | 25 | 20 | 10 | 16 | 14 |
| w tym prawdziwe (dokument zły) | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| w tym fałszywe alarmy | 6 | 1 | 5 | 3 | 3 | 6 | 0 |
| złe dokumenty | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| złe dokumenty bez zgłoszenia | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| operacje z błędem licznika | 42 | 3 | 39 | 25 | 17 | 34 | 8 |
| operacje ze złym wpisem magazyniera | 17 | 3 | 14 | 10 | 7 | 8 | 9 |
| w tym magazynier przepisał zły dokument | 8 | 2 | 6 | 5 | 3 | 3 | 5 |
| magazynier zły, licznik dokładny | 15 | 3 | 12 | 8 | 7 | 6 | 9 |
| licznik zły, magazynier dobry | 40 | 3 | 37 | 23 | 17 | 32 | 8 |

Kilka rzeczy wynika z tej tabeli i z pełnej listy zgłoszeń w `tabele_c4_wms.md`:
- **Prawdziwe zgłoszenia** dotyczą zawsze tej samej klasy, w której myli się dokument (24 z 24). W 22 z nich licznik
  podał dokładną liczbę. W KL-041 i KL-124 sam też się pomylił: o 2 i o 1 paletę. W obu przypadkach był bliżej
  liczenia ręcznego niż dokument (18 wobec 20 i 23; 14 wobec 15 i 12).
- **Fałszywe alarmy** to same przyjęcia (PZ): KL-018, KL-057, KL-065, KL-075, KL-076 i KL-181. W pięciu licznik
  zaniżył palety o 2 (palety piętrowe, docs/c4_licznik_v3.md), a w KL-181 kartony o 3. Przy wydaniu (WZ) fałszywych
  alarmów nie było.
- **Charakter błędów jest inny u licznika i u magazyniera:**

  | | Operacje z błędem | Zaniżone / zawyżone | Błąd o ≥ 2 szt. | Suma błędów (szt.) |
  |---|---|---|---|---|
  | licznik, palety | 29 | 29 / 0 | 6 | 35 |
  | licznik, kartony | 14 | 10 / 4 | 1 | 16 |
  | magazynier, palety | 13 | 6 / 7 | 12 | 33 |
  | magazynier, kartony | 4 | 3 / 1 | 3 | 8 |

  Licznik palet nigdy nie zawyżył, a jego błędy to zwykle 1 paleta. Magazynier myli się rzadziej, ale w obie strony
  i zwykle o 2 i więcej. Dlatego W5 obalił: w liczbie błędnych operacji licznik nie jest lepszy od magazyniera.
- **Linia bazowa bez kamery.** WMS mógłby już dziś zgłaszać niezgodność, gdy wpis magazyniera różni się od dokumentu
  o ≥ 2 szt. Na tych 200 operacjach dałoby to 23 zgłoszenia, 16 prawdziwych, 7 fałszywych i 8 pominiętych złych
  dokumentów (te, w których magazynier przepisał dokument). Serwis: 30 zgłoszeń, 24 prawdziwe, 6 fałszywych,
  0 pominiętych. Tego porównania nie zapisałem przed otwarciem prawdy jako sprawdzianu, więc jest niesprawdzone.

### Tabela 3. Założenia rachunku w PLN (`doki_bc/zalozenia.yaml`, sekcja `efekt_wms`)

| Założenie | Wartość w poleceniu | Wartość z danych (użyta w rachunku) | Źródło albo właściciel |
|---|---|---|---|
| spory rocznie | 360 | 360 | `wms_spory`, zgłoszone 2025-10-02…2026-09-30 (12 miesięcy WMS) |
| średnia nota | 1 835 PLN | 1 834,85 PLN | `wms_spory`, 353 spory rozstrzygnięte (7 w toku nie ma noty) |
| przegrane bez dowodu | 40% | 39,94% (141 z 353) | `wms_spory`, `wynik = na_korzysc_przewoznika` |
| minuty przeglądu na spór | 46 | 45,78 | `wms_spory`, wszystkie 360 sporów (46 bez przeglądu nagrania liczy się jako 0) |
| przegrane przy dowodzie | 8% | – | Marek Dudek (przekazał prowadzący, 2026-12-11), niezatwierdzone |
| stawka przeglądu | 85 PLN/h | – | Marek Dudek (jw.) |
| koszt sprzętu | 35 000 PLN | – | Kamil Nowicki (jw.); nie podano, ilu doków dotyczy ani czy obejmuje montaż |
| minuty przeglądu przy dowodzie | brak | – | nikt nie podał: oszczędności czasu nie liczę |

### Tabela 4. Efekt w PLN rocznie

Koszt dziś = spory × (przegrane × nota + minuty / 60 × stawka). Z dowodem zmienia się tylko odsetek przegranych.
Czas przeglądu zostaje taki sam, bo nikt nie podał, ile trwa przegląd z kolażem. Przegrany spór liczę jako całą notę,
tak jak w poleceniu.
- Wariant A: dowód w każdym sporze.
- Wariant B (ostrożny): dowód działa tylko w 79% sporów, czyli w udziale operacji, w których licznik zgodził się
  z liczeniem ręcznym w paletach i kartonach (158 z 200). W pozostałych przegrane jak dziś.

| | Dziś | Wariant A | Wariant B |
|---|---|---|---|
| przegrane spory | 263 844 PLN | 52 844 PLN | 97 154 PLN |
| przegląd nagrań | 23 350 PLN | 23 350 PLN | 23 350 PLN |
| **koszt roczny** | **287 194 PLN** | **76 193 PLN** | **120 503 PLN** |
| **korzyść roczna** | – | **211 000 PLN** | **166 690 PLN** |
| zwrot sprzętu (35 000 PLN) | – | 2,0 miesiąca | 2,5 miesiąca |
| przegrane przy dowodzie, przy których zwrot trwa 12 miesięcy | – | 34,6% | 33,2% |

Ostatni wiersz to margines bezpieczeństwa: 8% od Marka Dudka może okazać się wielokrotnie za optymistyczne, a sprzęt
i tak zwróci się w roku. Wystarczy, że przegrane spadną z 40% do 33%.

**Czego ten rachunek nie wie.**
- **8% przegranych przy dowodzie nie ma w danych.** Dziś przegląd nagrania nie zmniejsza przegranych: spory
  z przeglądanym nagraniem przegrywamy w 40,8% (309 sporów), bez przeglądu w 34,1% (44). Nagranie bez licznika nie
  daje więc dowodu, który wygrywa spór. Czy kolaż z klatkami i SHA-256 da, sprawdzi dopiero próba: na przykład kilka
  miesięcy sporów z kolażem na części doków.
- **Wariant B nie uwzględnia szkody ze złego dowodu.** Gdy licznik się myli (fałszywy alarm), kolaż może podważyć
  rację Glazurexu. Takiego kosztu nikt nie podał, więc nie policzono.
- **Reprezentatywność.** Tylko 3 z 360 sporów dotyczą operacji, które mają klip (wszystkie trzy wygrał Glazurex),
  więc skuteczności licznika w samych spornych operacjach nie da się zmierzyć. Wariant B zakłada, że sporne operacje
  są takie jak te 200.
- **Koszty pominięte, bo nikt ich nie podał:** montaż, energia, serwis modułów, czas oglądania kolaży i potwierdzania
  zgłoszeń (30 zgłoszeń na 200 operacji). Nie policzono.

## SQL i kod

Z katalogu głównego, serwis w osobnym terminalu:

```bash
GLAZUREX_MODUL_DOKU=dok-wms GLAZUREX_DOK_DANE=data_work/wms/dane PYTHONPATH=api poetry run python -m edge.dok
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms serwis       # 200 operacji, bez prawdy
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms porownanie   # prawda, tabele 1-2, W1-W5
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms z_zapisu     # błędy wg klasy, linia bazowa
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms efekt        # tabele 3-4, W6-W7
poetry run pytest api/tests/test_c4_wms.py
```

Spory (tabela 3 i „czego rachunek nie wie”):

```sql
SELECT count(*), min(data_zgloszenia), max(data_zgloszenia) FROM 'data/wms/wms_spory.parquet';      -- 360
SELECT count(*) FILTER (WHERE wynik = 'na_korzysc_przewoznika') * 1.0 / count(*),                    -- 0,3994
       avg(kwota_noty_pln)                                                                           -- 1 834,85
FROM 'data/wms/wms_spory.parquet' WHERE wynik <> 'w_toku';
SELECT avg(minuty_przegladu) FROM 'data/wms/wms_spory.parquet';                                     -- 45,78
SELECT przegladano_nagranie, count(*), avg((wynik = 'na_korzysc_przewoznika')::int)
FROM 'data/wms/wms_spory.parquet' WHERE wynik <> 'w_toku' GROUP BY 1;                                -- 40,8% / 34,1%
SELECT count(*) FROM 'data/wms/wms_spory.parquet' s
JOIN 'data/wideo/klipy_metadane.parquet' m USING (nr_operacji);                                      -- 3
```

Rachunek (`c4_wms.rachunek`):

```python
przeglad = n * minuty / 60 * stawka
dzis = n * p0 * nota + przeglad
wariant = n * (q * p1 + (1 - q) * p0) * nota + przeglad        # A: q = 1; B: q = 158 / 200
zwrot_miesiecy = 12 * sprzet / (dzis - wariant)
prog_oplacalnosci = p0 - sprzet / (n * q * nota)               # p1, przy którym zwrot = 12 miesięcy
```

Miary operacji (`c4_wms.miary`): zgłoszenie = `wynik == 'niezgodnosc_do_potwierdzenia'` (skrypt sprawdza, że to to
samo co |licznik − dokument| ≥ 2 szt.). Dokument zły, licznik zły i wpis zły oznaczają różnicę z liczeniem ręcznym
w paletach albo kartonach.

## Decyzje podjęte bez właściciela

- **W rachunku użyłem wartości z danych, a nie zaokrąglonych z polecenia.** Po zaokrągleniu są te same (W6).
- **Minuty przeglądu: średnia ze wszystkich 360 sporów**, także tych bez przeglądu nagrania (46 sporów, 0 minut).
  Tak wychodzi 46 z polecenia. Średnia samych przeglądanych sporów to 52,49 minuty.
- **Czas przeglądu przy dowodzie jak dziś.** Nikt nie podał innej wartości, więc korzyść liczę tylko z przegranych.
  Dlatego stawka 85 PLN/h wpływa na koszt dziś, ale nie na korzyść.
- **Wariant ostrożny B** z udziałem dokładnych liczeń (79%). To zmierzona wielkość, nie założenie. Licznik o 1 sztukę
  od prawdy traktuję tam tak, jakby nie dawał dowodu.
- **Prawdę testową otworzyłem drugi raz**, jak pozwoliłeś. Krok `porownanie` zapisuje prawdę każdej operacji
  w `wyniki_c4_wms.json`, więc kolejne kroki (`z_zapisu`, `efekt`) czytają ją z pliku i nie otwierają
  `klipy_test_gt` ponownie.
- **Wiersz w `evals/porownanie.md`** dla nowego zbioru oceny (200 operacji) jako osobna linia bazowa. Wersja licznika
  się nie zmieniła.

## Pytania

1. Marek Dudek: skąd pochodzi 8% przegranych przy dowodzie? W danych przegląd nagrania nie obniża dziś przegranych
   (40,8% wobec 34,1%). Czy możemy zrobić próbę na części doków, żeby zmierzyć to na kolażach z modułu? Ile trwa
   przegląd sporu z kolażem zamiast nagrania? Bez tej liczby nie liczę oszczędności czasu.
2. Kamil Nowicki: czego dotyczy 35 000 PLN? Ilu modułów i doków (centrum ma 20 doków), czy z montażem i czy
   z rocznym utrzymaniem?
3. Kto jest właścicielem decyzji w `efekt_wms`? Marka Dudka nie ma w dokumentach firmy, które znamy. Jaką ma rolę?
4. Czy rachunek ma liczyć koszt złego dowodu (fałszywy alarm, który osłabia rację Glazurexu)? Jeśli tak, kto poda
   jego wartość?
5. Przegrany spór liczę jako całą notę. Czy przy przegranej Glazurex płaci pełną kwotę noty?
