# C2: Graf powiązań kont: cechy grafowe zdarzeń i największe komponenty Q1 2026

Data raportu: 2026-12-08 · Wersja: graf v1 (`api/api/ai/fraud_model/graf/`, tabela `cechy_grafu`). To cechy dla
następnej wersji modelu, a nie nowa wersja, więc nie ma wiersza w `evals/porownanie.md` ani przebiegu w MLflow ·
Stan danych: eksport z 2026-09-30

## Wnioski

Graf łączy konta z urządzeniami, kartami, telefonami i adresami, których używały, i każdemu z 1 304 030 zdarzeń daje
8 cech policzonych tylko z krawędzi z 30 dni przed zdarzeniem (paczkomat: 7 dni). Ten sam graf zbudowany od zera
osobno dla 560 zdarzeń dał identyczne wartości we wszystkich 4 480 porównaniach (G1 nie obalił), a paczkomaty bez
ograniczenia skleiłyby niezwiązanych klientów w komponent z 559 kontami zamiast 36 (G3 nie obalił). Poza okresem
testowym (2025-01 – 2025-09) cechy wyraźnie wskazują nadużycia: zdarzenie z sąsiadem, który miał już etykietę, to
w 18,98% nadużycie wobec 0,165% pozostałych, a urządzenie kilku kont daje 3,46% wobec 0,185% (G4 nie obalił). W Q1 2026
największy komponent to 36 kont połączonych 5 wspólnymi urządzeniami (na jednym 8 kont) i 96 zdarzeń, z których 32 to
nadużycia z etykietą (18 punktowych); RULES-22 nie zablokowały żadnego z nich, a analitycy odrzucili 2. Dla Glazurexu
znaczy to, że konta dzielące urządzenie z innymi kontami, zwłaszcza z kontem już oznaczonym jako nadużycie, są wyraźnym
śladem zorganizowanych nadużyć, głównie punktowych, które v3 łapie najsłabiej; cechy grafu są gotowe do wersji v4, którą
trzeba ocenić jak dotąd na Q1 2026, bez strojenia na nim.

## Tabele

**Jak liczę.**

- **Węzły**:
  - konta: konto e-sklepu, a przy operacji punktowej członek Club bez konta albo z kontem założonym dopiero po
    operacji;
  - obiekty: urządzenia, karty, telefony, adresy (dom, firma) i paczkomaty.

  Każdy obiekt ma w nazwie węzła przedrostek rodzaju, bo skróty kart i telefonów mają ten sam zapis.
- **Krawędź**: konto użyło obiektu w danej chwili (czas lokalny):
  - zamówienie: urządzenie, adres dostawy, adres rozliczeniowy, telefon konta;
  - próba płatności kartą (także odrzucona): karta;
  - zwrot i operacja punktowa: urządzenie i telefon;
  - założenie konta: telefon.

  Telefon to pole kartoteki konta i nie ma daty użycia, więc liczy się jako użyty przy każdej aktywności konta.
- **Okno**: krawędź żyje 30 dni od ostatniego użycia, krawędź do paczkomatu 7 dni. Dla zdarzenia w chwili t graf ma
  krawędzie z t − okno ≤ czas < t i użycia samego zdarzenia. Zdarzenia z tą samą sekundą widzą się w kolejności numerów
  zdarzeń.
- **Cechy** (jedno zdanie na cechę w `graf/katalog.yaml`):
  - liczba kont na urządzeniu i karcie zdarzenia;
  - wielkość komponentu (węzły i konta);
  - polecenia Club z okna, których obie strony leżą w komponencie;
  - wiek najmłodszego konta komponentu;
  - liczba sąsiadów, czyli innych kont na wspólnym obiekcie, i ilu z nich miało etykietę nadużycia
    z `data_etykiety` wcześniejszą niż dzień zdarzenia.
- **Komponenty Q1 2026**: jeden graf ze wszystkich użyć z 2026-01-01 – 2026-03-31, bez paczkomatów. To obraz całego
  kwartału, a nie cecha zdarzenia. Nadużycia komponentu to zdarzenia jego kont z Q1 2026 z etykietą z eksportu;
  etykiety Q1 są kompletne (`docs/c2_dojrzalosc.md`). Q1 2026 to okres testowy Nadużyć, więc tabele 5 i 6 opisują go
  na prośbę zespołu i nie służą do strojenia.

### Tabela 1. Sprawdziany

Hipotezy i progi zapisałem w opisie `evals/c2_graf.py` przed jego pierwszym uruchomieniem. Próg G3 ustaliłem, znając
z zapytania rozpoznawczego jedną liczbę: najczęściej używany paczkomat obsłużył w całym okresie 4 413 kont.

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| G0 | Konto grafu nie pochodzi z przyszłości | operacje punktowe przypisane do konta e-sklepu założonego po dniu operacji; zdarzenia bez węzła konta | choć jeden przypadek | 0 i 0 (299 774 operacji punktowych na koncie e-sklepu, 109 144 na członku Club) | nie obalił |
| G1 | Graf przesuwany w czasie liczy to samo co graf budowany od zera z samych użyć sprzed zdarzenia | 560 zdarzeń: 300 losowych, 100 z największym komponentem, 100 z sąsiadem z etykietą, 66 z poleceniem (wszystkie takie), bez powtórzeń; osobny kod buduje graf od nowa i liczy 8 cech | choć jedna różnica | 0 różnic w 4 480 wartościach | nie obalił |
| G3 | Paczkomaty bez ograniczenia sklejają niezwiązane konta | graf Q1 2026 z krawędziami do paczkomatów z całego kwartału wobec grafu bez nich (tabela 7) | największy komponent z paczkomatami ma mniej niż 5 razy więcej kont | 559 wobec 36 kont (15,53 razy) | nie obalił |
| G4a | Sąsiad z etykietą wskazuje nadużycie | stopa nadużyć 2025-01 – 2025-09: co najmniej 1 sąsiad z etykietą wobec 0 (tabela 4) | stopa nie wyższa albo test Fishera p ≥ 0,01 | 18,983% wobec 0,165%, p = 1,23e-94 | nie obalił |
| G4b | Duży komponent wskazuje nadużycie | jak wyżej: komponent z co najmniej 3 kontami wobec 1 konta | jak wyżej | 0,622% wobec 0,164%, p = 5,1e-18 | nie obalił |
| G4c | Urządzenie wielu kont wskazuje nadużycie | jak wyżej: urządzenie z co najmniej 2 kontami w 30 dni wobec 1 konta | jak wyżej | 3,464% wobec 0,185%, p = 1,03e-53 | nie obalił |

### Tabela 2. Krawędzie grafu: użycia według rodzaju obiektu i źródła

„W zdarzeniu” to użycia, które należą do zdarzenia ryzyka (od 2024-01-01). Pozostałe to próby płatności, zamówienia
z 2023 roku i założenia kont.

| Rodzaj obiektu | Źródło | Użycia | W zdarzeniu |
|---|---|---|---|
| urządzenie | zamówienie | 1 014 396 | 795 222 |
| urządzenie | zwrot | 99 890 | 99 890 |
| urządzenie | operacja punktowa | 233 532 | 233 532 |
| karta | próba płatności | 254 532 | 0 |
| telefon | zamówienie | 1 014 396 | 795 222 |
| telefon | zwrot | 99 890 | 99 890 |
| telefon | operacja punktowa | 299 774 | 299 774 |
| telefon | założenie konta | 519 625 | 0 |
| adres | zamówienie | 1 034 117 | 814 061 |
| paczkomat | zamówienie | 138 521 | 108 194 |

### Tabela 3. Cechy grafu na wszystkich 1 304 030 zdarzeniach

„Ponad zwykłą wartość” to zdarzenia, w których cecha pokazuje jakiekolwiek powiązanie: dla liczby kont na urządzeniu,
karcie i w komponencie więcej niż 1 (samo konto zdarzenia), dla pozostałych więcej niż 0.

| Cecha | Zdarzenia z wartością | Mediana | 99. percentyl | Najwięcej | Ponad zwykłą wartość |
|---|---|---|---|---|---|
| konta_urzadzenia_30d | 1 128 644 | 1 | 1 | 8 | 6 238 |
| konta_karty_30d | 243 740 | 1 | 1 | 3 | 29 |
| wezly_komponentu | 1 304 030 | 4 | 29 | 294 | – |
| konta_komponentu | 1 304 030 | 1 | 7 | 68 | 68 435 |
| polecenia_w_komponencie | 1 304 030 | 0 | 0 | 2 | 66 |
| wiek_najmlodszego_konta_dni | 1 304 030 | 596 | 4 002 | 6 798 | – |
| sasiedzi_30d | 1 304 030 | 0 | 5 | 67 | 68 435 |
| sasiedzi_z_etykieta | 1 304 030 | 0 | 0 | 6 | 985 |

Zdarzeń z sąsiadem jest dokładnie tyle, co zdarzeń w komponencie z więcej niż jednym kontem. Tak musi być: graf łączy
tylko konto z obiektem, więc najbliższe inne konto w komponencie zawsze dzieli z kontem zdarzenia jakiś obiekt.
Karty prawie nie łączą kont (29 zdarzeń); najczęstszym łącznikiem jest urządzenie.

### Tabela 4. Czy cechy grafu wskazują nadużycia poza okresem testowym (sprawdzian G4)

Zdarzenia 2025-01-01 – 2025-09-30 z etykietami z eksportu (dojrzałymi). Test Fishera jednostronny.

| Porównanie | Zdarzenia w grupie | Nadużycia | Stopa | Zdarzenia odniesienia | Nadużycia | Stopa | Ile razy więcej | p |
|---|---|---|---|---|---|---|---|---|
| co najmniej 1 sąsiad z etykietą wobec 0 | 295 | 56 | 18,983% | 372 616 | 614 | 0,165% | 115,2 | 1,23e-94 |
| komponent z co najmniej 3 kontami wobec 1 konta | 10 443 | 65 | 0,622% | 353 277 | 578 | 0,164% | 3,8 | 5,1e-18 |
| urządzenie z co najmniej 2 kontami w 30 dni wobec 1 konta | 1 761 | 61 | 3,464% | 321 724 | 596 | 0,185% | 18,7 | 1,03e-53 |

### Tabela 5. Największe komponenty Q1 2026 (bez paczkomatów) i ich nadużycia

„Wspólne” obiekty to te, których w kwartale użyły co najmniej dwa konta komponentu; to one sklejają konta.
„Najwięcej kont” to liczba kont na najczęściej używanym obiekcie komponentu. Nadużycia: zdarzenia Q1 z etykietą;
„zablokowane” i „odrzucone” mówią, ile z tych nadużyć zatrzymały RULES-22 albo analitycy. „Znane 03-31”: ile etykiet
istniało już 2026-03-31. Polecenia: polecenia Club z Q1 z obiema stronami w komponencie.

| Nr | Konta | Urządzenia | Karty | Telefony | Adresy | Wspólne: urządzenia | karty | telefony | adresy | Najwięcej kont (obiekt) | Najmłodsze konto założone | Zdarzenia | Nadużycia | Typy | Strata (zł) | Zablokowane | Odrzucone | Znane 03-31 | Polecenia |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 36 | 26 | 13 | 27 | 27 | 5 | 0 | 2 | 1 | 8 (urządzenie) | 2026-02-09 | 96 | 32 | blik 6, punkty 18, zwrot 8 | 10 618,66 | 0 | 2 | 20 | 8 |
| 2 | 8 | 7 | 3 | 7 | 7 | 1 | 0 | 0 | 0 | 8 (urządzenie) | 2026-02-09 | 27 | 7 | blik 1, punkty 6 | 960,95 | 0 | 0 | 3 | 0 |
| 3 | 7 | 6 | 2 | 6 | 6 | 1 | 0 | 0 | 0 | 7 (urządzenie) | 2026-01-28 | 25 | 7 | blik 1, punkty 6 | 2 134,98 | 0 | 0 | 4 | 1 |
| 4 | 4 | 2 | 0 | 4 | 2 | 1 | 0 | 0 | 1 | 3 (urządzenie) | 2025-12-29 | 5 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 5 | 4 | 2 | 1 | 4 | 1 | 1 | 0 | 0 | 1 | 3 (urządzenie) | 2025-03-03 | 8 | 4 | punkty 2, zwrot 2 | 2 999,70 | 0 | 1 | 3 | 0 |
| 6 | 4 | 1 | 0 | 3 | 3 | 1 | 0 | 1 | 0 | 3 (urządzenie) | 2026-01-18 | 4 | 3 | blik 2, zwrot 1 | 772,60 | 0 | 0 | 3 | 0 |
| 7 | 3 | 3 | 1 | 3 | 2 | 1 | 0 | 0 | 1 | 2 (urządzenie) | 2025-05-11 | 6 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 8 | 3 | 3 | 1 | 3 | 1 | 0 | 0 | 0 | 1 | 3 (adres) | 2025-11-14 | 3 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 9 | 3 | 3 | 1 | 3 | 1 | 0 | 0 | 0 | 1 | 3 (adres) | 2025-04-18 | 3 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 10 | 3 | 2 | 1 | 3 | 2 | 1 | 0 | 0 | 1 | 2 (urządzenie) | 2025-11-28 | 4 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 11 | 3 | 2 | 0 | 3 | 2 | 1 | 0 | 0 | 1 | 2 (urządzenie) | 2026-03-18 | 4 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 12 | 3 | 2 | 0 | 3 | 2 | 1 | 0 | 0 | 1 | 2 (urządzenie) | 2026-01-09 | 3 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 13 | 3 | 1 | 0 | 2 | 3 | 1 | 0 | 0 | 0 | 3 (urządzenie) | 2026-03-16 | 4 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 14 | 3 | 1 | 1 | 2 | 2 | 1 | 0 | 0 | 0 | 3 (urządzenie) | 2026-01-25 | 4 | 0 | – | 0 | 0 | 0 | 0 | 0 |
| 15 | 3 | 2 | 0 | 2 | 2 | 1 | 0 | 0 | 1 | 2 (urządzenie) | 2026-03-05 | 3 | 0 | – | 0 | 0 | 0 | 0 | 0 |

**Wykres.** Sześć największych komponentów (`docs/img/c2_graf_komponenty.svg`, rysuje go `evals/c2_graf.py`).
Komponenty 2 i 3 to „gwiazdy”: jedno urządzenie, z którego korzysta 8 albo 7 kont, które nie dzielą ze sobą telefonów
ani adresów. Komponent 1 to kilka takich gwiazd połączonych wspólnymi urządzeniami, telefonami i adresem. Konto
z czerwoną obwódką ma w Q1 2026 nadużycie z etykietą.

![Sześć największych komponentów grafu powiązań w Q1 2026: trzy największe to grupy kont wokół wspólnego urządzenia, w większości z nadużyciami](img/c2_graf_komponenty.svg)

**Co widać, prostym językiem.** Typowy klient Glazurexu jest w grafie sam: ma swoje urządzenie, telefon i adres, i nikt
inny ich nie używa (w Q1 2026 101 571 komponentów z jednym kontem, tabela 6). Grupy kont na jednym urządzeniu są
rzadkie. Zdarzenie na urządzeniu kilku kont jest nadużyciem 18,7 razy częściej niż zwykle (tabela 4), choć nadal
w mniejszości przypadków. W komponentach z co najmniej 3 kontami nadużyć jest w Q1 2026 od 166,67 do 333,33 na 1 000
zdarzeń, wobec 1,27 u kont samotnych (tabela 6). Żadna z 14 reguł RULES-22 nie liczy kont na wspólnym urządzeniu,
telefonie ani adresie (`ryzyko_reguly`). R14 zatrzyma tylko urządzenie już wpisane na czarną listę, a R06 i R11 patrzą
na jedno konto. W każdym z trzech największych komponentów ponad połowa nadużyć to nadużycia punktowe (18 z 32, 6 z 7,
6 z 7), a te model v3 łapie najsłabiej (32 z 90 w Q1 2026, `docs/c2_lgbm.md`).

### Tabela 6. Q1 2026 według liczby kont w komponencie

Konto zdarzenia bez żadnej krawędzi (np. operacja punktowa w salonie) to komponent z jednym kontem. Wszystkie 127 181
zdarzeń Q1 2026 i 225 nadużyć należą do któregoś komponentu.

| Konta w komponencie | Komponenty | Konta | Zdarzenia | Nadużycia | Nadużycia na 1 000 zdarzeń | Komponenty z nadużyciem |
|---|---|---|---|---|---|---|
| 1 | 101 571 | 101 571 | 124 720 | 158 | 1,27 | 158 |
| 2 | 803 | 1 606 | 2 253 | 11 | 4,88 | 8 |
| 3-5 | 14 | 45 | 60 | 10 | 166,67 | 3 |
| 6-10 | 2 | 15 | 52 | 14 | 269,23 | 2 |
| 11 i więcej | 1 | 36 | 96 | 32 | 333,33 | 1 |

### Tabela 7. Paczkomaty w grafie Q1 2026 (sprawdzian G3)

| Graf Q1 2026 | Komponenty | Największy komponent (konta) |
|---|---|---|
| bez krawędzi do paczkomatów | 102 391 | 36 |
| z krawędziami do paczkomatów z całego kwartału | 95 131 | 559 |

Paczkomat łączy setki klientów, którzy nic o sobie nie wiedzą, więc w cechach zdarzeń paczkomat liczy się tylko
z ostatnich 7 dni, a w obrazie kwartału wcale.

## SQL i kod

Wszystko odtwarzają dwa polecenia z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

```bash
PYTHONPATH=api poetry run python -m api.ai.fraud_model.graf.zapis      # tabela cechy_grafu (ok. 3 min)
PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_graf   # tabele 1 i 3-7, wykres (ok. 7 min)
```

- `graf/*.sql`: krawędzie i węzły jako tabele tymczasowe `gr_*`, w kolejności z `graf/zapis.py`:
  - `konto_czlonka.sql`: konto e-sklepu członka i dzień, od którego istnieje;
  - `zdarzenia.sql`: zdarzenia z kontem grafu i kolejnością;
  - `konta.sql`: założenie konta, telefon, pierwsza etykieta;
  - `uzycia.sql`: krawędzie z chwilą użycia;
  - `polecenia.sql`: polecenia jako pary kont.
- `graf/budowa.py`: graf NetworkX przesuwany w czasie (`GrafPowiazan`: dodawanie krawędzi, wygaszanie po oknie)
  i cechy zdarzenia (`cechy_wezla`). Opisy kolumn: `graf/katalog.yaml`.
- `evals/c2_graf.py`: sprawdziany G0-G4 (G1: klasa `OdZera`, niezależna od `budowa.py`), komponenty Q1 2026
  (`graf_okresu`, `komponenty_wg_kont`, `opis_komponentow`, `przedzialy`) i wykres. Wyniki:
  `evals/wyniki_c2_graf.json`, `evals/tabele_c2_graf.md`.
- Testy: `poetry run pytest api/tests/test_graf.py`. To ręcznie ułożone scenariusze: okno 30 dni, paczkomat 7 dni,
  etykieta sąsiada z dnia zdarzenia się nie liczy, polecenia, zdarzenia z tą samą chwilą.

### Krawędzie według rodzaju obiektu (tabela 2; po `zapis.przygotuj_tabele`)

```sql
SELECT rodzaj_obiektu, zrodlo, count(*) AS uzycia, count(poz) AS w_zdarzeniu
FROM gr_uzycia
GROUP BY ALL
ORDER BY ALL
```

### Sprawdzian G0 (tabela 1)

```sql
SELECT count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto = kc.id_konta AND kc.zalozenie > g.czas::DATE)
           AS konto_z_przyszlosci,
       count(*) FILTER (WHERE k.konto IS NULL) AS bez_wezla_konta,
       count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto LIKE 'K%') AS punkty_na_koncie_esklepu,
       count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto LIKE 'C%') AS punkty_na_czlonku
FROM gr_zdarzenia g
LEFT JOIN gr_konto_czlonka kc ON kc.id_konta = g.konto
LEFT JOIN gr_konta k ON k.konto = g.konto
```

### Zdarzenia do sprawdzianu G4 (tabela 4; `$od` = 2025-01-01, `$do` = 2025-10-01)

```sql
SELECT c.*, e.id_zdarzenia IS NOT NULL AS z_etykieta
FROM cechy_grafu c
JOIN gr_zdarzenia g USING (id_zdarzenia)
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
```

### Zdarzenia Q1 2026 z etykietami i decyzjami (tabele 5 i 6; `$od` = 2026-01-01, `$do` = 2026-04-01)

```sql
SELECT g.id_zdarzenia, g.konto, g.typ_zdarzenia, g.czas,
       e.typ_naduzycia, e.data_etykiety, e.kwota_straty_pln,
       r.decyzja_regul, r.decyzja_analityka
FROM gr_zdarzenia g
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
```

Graf kwartału (tabele 5-7) to `gr_uzycia` z czasem w [2026-01-01, 2026-04-01), bez wierszy z
`rodzaj_obiektu = 'paczkomat'` (w G3 z nimi), plus konto każdego zdarzenia Q1. Tabela 3 to `describe()` na
`cechy_grafu` (klucz `rozklad_cech` i `niezerowe` w `wyniki_c2_graf.json`).

## Ograniczenia i pytania

- Telefon to stan kartoteki na dzień eksportu, bez historii zmian (`docs/c2_dane.md`, W4). Jeśli konto zmieniło
  telefon po zdarzeniu, graf zna już nowy numer. Danymi nie da się tego sprawdzić (niesprawdzone). Pytanie do
  właściciela danych: czy jest historia telefonów kont?
- Polecenia wewnątrz komponentu prawie się nie zdarzają (66 zdarzeń, tabela 3), bo polecany zwykle nie ma
  w 30 dniach wspólnego obiektu z polecającym. W obrazie kwartału największy komponent ma 8 takich poleceń. Czy liczyć
  polecenia z całej historii, a nie tylko z 30 dni? To byłaby nowa wersja cechy.
- Etykieta sąsiada liczy się, gdy `data_etykiety` jest wcześniejsza niż dzień zdarzenia, a nie niż jego godzina:
  etykieta ma tylko datę, więc etykieta z tego samego dnia mogła przyjść po zdarzeniu.
