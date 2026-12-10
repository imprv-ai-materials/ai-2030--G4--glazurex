# C3: Ekran kontrolera na sortowni i raport jakości dla kierownika jakości

Data raportu: 2026-12-10 · Wersja: ekran `ui/app/kontroler`, raport `ui/app/jakosc`, API `jakosc_bc/kontroler.py`
(model stacji: Wady płytek v4, ONNX, `v4_onnx`; próg P(ok) < 0,05182, niezatwierdzony) · Pokaz: prawdziwa stacja
`edge/sortownia` na 3000 zdjęciach z taśmy (pula), 21 kliknięć pokazowych · Audyt: MES do 2026-09-30 · Stan danych:
eksport z 2026-09-30

## Wnioski

Kontroler ma w panelu ekran z dużym zdjęciem płytki, mapą uwagi modelu, werdyktem i pewnością. Ma też przyciski „to
nie wada”, pięć wad z instrukcji i „inna wada”. Każde kliknięcie zapisujemy jako korektę (kto, kiedy, zdjęcie, werdykt
modelu, decyzja kontrolera), a do danych do douczenia modelu trafia jego ostatnie kliknięcie. Kierownik jakości
i brygadzistka mają raport prostym językiem: ile płytek na 100 poszło do kontrolera w każdej godzinie zmiany, ile razy
kontroler poprawił model i ile pęknięć i odprysków zatrzymała sortownia według audytu wyjściowego. Na pokazie
z prawdziwą stacją (3000 zdjęć z taśmy, pełna droga: stacja, serwer, API, panel) żaden z sześciu sprawdzianów nie
obalił wyników (K1-K6):
- obowiązuje ostatnie kliknięcie;
- raport liczy dokładnie to, co zapisano;
- stacja wysyła do kontrolera te same 92 płytki co ocena offline;
- ekran pokazuje właściwe zdjęcie przy każdej z nich.

Pokaz wykrył też błąd, przez który dwa jednoczesne zapytania panelu wywracały API (19 z 32 prób); jest naprawiony.
Według prawdziwego audytu MES we wrześniu 2026 sortownia zatrzymała 99,5 na 100 pęknięć i odprysków (linie
99,3-99,7). To powyżej wymogu 97 i tego poziomu stacja nie może obniżyć. Kliknięcia z pokazu są wymyślone, więc
o tym, jak często kontrolerzy poprawiają model, powie dopiero próba przy linii.

## Tabele

Liczby pochodzą z `api/api/ai/wady_model/evals/c3_kontroler.py` (wyniki: `wyniki_c3_kontroler.json`, tabele:
`tabele_c3_kontroler.md`; ścieżki względem `api/api/ai/wady_model/evals/`) i z GET /jakosc/raport.

**Co zbudowałem.**
- **Zapis korekt** (`api/api/contexts_boundaries/jakosc_bc/kontroler.py`, tabela `korekty_kontrolera`
  w `jakosc_operacje.duckdb`). Każde kliknięcie to nowy wiersz, niczego nie nadpisujemy. Wiersz zawiera:
  - kto: numer kontrolera z MES (KT01-KT12);
  - kiedy;
  - które zdjęcie;
  - werdykt modelu skopiowany w chwili kliknięcia: klasa, pewność, P(ok), decyzja stacji, wersja modelu;
  - decyzję kontrolera.

  Widok `kolejka_dogrywania` to kolejka dogrywania danych. Bierze ostatnie kliknięcie każdej płytki, a
  `etykieta_do_uczenia` to ta decyzja, gdy jest z instrukcji wad. „Inna wada” nie ma klasy, więc nie uczy modelu,
  tak jak w Label Studio.
- **Ekran kontrolera** (`ui/app/kontroler`, rysunek 1). Płytki dnia, które stacja wysłała do kontrolera, od
  najstarszej. Każda ma:
  - duże zdjęcie z mapą uwagi i przełącznik na samo zdjęcie;
  - werdykt modelu i znacznik „wada krytyczna”;
  - pewność („ponad 99%” zamiast mylącego „100%”);
  - duże przyciski;
  - potwierdzenie zapisu ze zdaniem, czy to korekta;
  - przycisk „Następna płytka bez decyzji”;
  - listę płytek dnia z decyzją kontrolera.

  Kontroler wybiera swój numer raz, a przeglądarka go pamięta.
- **Raport jakości** (`ui/app/jakosc`, rysunek 2). Trzy części, każda z jednym zdaniem podsumowania i wyjaśnieniem,
  co liczby znaczą, bez słów „recall” i „próg”. Na dole jest „Skąd te liczby”.
- **API**: GET /kontroler/plytki, /kontroler/dni, /kontroler/plytki/{stacja}/{id}/{zdjecie|gradcam},
  POST /kontroler/plytki/{stacja}/{id}/korekta, GET /jakosc/raport. Serwer zabiera ze stacji także nakładkę Grad-CAM
  (`synchronizacja_sortowni.py`), bo panel bierze dane tylko z API.

**Jak liczę raport.**
- **Część 1:** zdjęcia ocenione przez stację i płytki do kontrolera w każdej godzinie zegara stacji. Godziny dzielę na
  zmiany jak MES: rano A 6-14, po południu B 14-22, w nocy C 22-6. Limit 10 na 100 pochodzi z `zalozenia.yaml`
  (Grzegorz Lis).
- **Część 2:** płytki dnia skierowane do kontrolera i ostatnia decyzja kontrolera przy każdej. Korekta to decyzja
  inna niż werdykt modelu. Nakłucie szkliwa nie ma przycisku, więc „inna wada” przy nim to zgoda z modelem.
- **Część 3:** za 1, 7 i 30 dni do ostatniego dnia audytu, razem i w każdej linii.
  - Z = pęknięcia i odpryski odrzucone na sortowni.
  - Audyt sprawdził S płytek spośród tych, które przeszły sortownię, i znalazł w nich A wad krytycznych.
  - Szacunek przepuszczonych: P = A / S × płytki, które przeszły sortownię.
  - Zatrzymane na 100 = 100 × Z / (Z + P).

  To wynik całej sortowni (dziś kontroler, później kontroler i stacja), a nie samego modelu.

**Zastrzeżenia.**
- Sprawdziany zapisałem po pierwszym obejrzeniu ekranów i odpowiedzi API na pokazie, ale przed skryptem, który je
  liczy.
- Kliknięcia z pokazu są pokazowe, według wzoru ustalonego z góry: 15 zgodnych, 3 × „to nie wada”, 1 zmiana zdania,
  1 × „inna wada”. Liczb korekt z pokazu nie podaję jako wyniku.
- Stacja oceniła 3000 zdjęć w niecałą minutę, więc część 1 na pokazie ma jedną godzinę.
- Kontroler widzi płytkę po synchronizacji, czyli do 5 minut po tym, jak stacja ją oceniła.

### Tabela 1. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| K1 | Obowiązuje ostatnie kliknięcie | widok `kolejka_dogrywania` i API wobec niezależnego `arg_max` po czasie kliknięcia | choć jedna różnica | 0 różnic na 20 płytkach (w tym 1 z kilkoma kliknięciami) | nie obalił |
| K2 | Części 1 i 2 raportu liczą to, co zapisano | API wobec niezależnych zapytań na tabelach, bez widoku | choć jedna różnica | godziny i wszystkie liczby korekt zgodne | nie obalił |
| K3 | Część 3 liczy według wzoru | 6 okresów i linii: API wobec jednego niezależnego zapytania SQL na MES | różnica > 1e-9 | największa różnica 0 | nie obalił |
| K4 | Stacja wysyła do kontrolera te same płytki co ocena offline | decyzje stacji na pokazie wobec P(ok) < próg z docs/c3_prog.md | choć jedna różna płytka (poza bliższymi progu niż 0,0001) | stacja 92, offline 92 z 3000; różnych 0 | nie obalił |
| K5 | Równoległe zapytania panelu nie kończą się błędem | 64 zapytania naraz (płytki i dni) | choć jedna odpowiedź inna niż 200 | 0 | nie obalił |
| K6 | Ekran pokazuje właściwe zdjęcie i mapę uwagi | trasa panelu: zdjęcie bajt w bajt jak w puli, mapa PNG 320 × 320, każda płytka | choć jedna płytka niezgodna | 0 z 92 | nie obalił |

K5 to sprawdzian poprawki. Przed nią każde połączenie zakładało widok `kolejka_dogrywania` od nowa, a równoległe
`CREATE OR REPLACE VIEW` DuckDB przerywa konfliktem katalogu. Ten sam scenariusz na starym kodzie dał 19 błędów na 32
zapytania (`TransactionException`). Teraz schemat powstaje raz na proces i plik bazy, a test
`test_rownolegle_zapytania_nie_koliduja_przy_zakladaniu_widoku` tego pilnuje.

### Tabela 2. Wady krytyczne zatrzymane na sortowni według audytu wyjściowego (prawdziwe dane MES)

| Okres | Odrzucone na sortowni (Z) | Przeszły sortownię | Audyt: sprawdzone (S) | Audyt: znalezione (A) | Szacunek przepuszczonych (P) | Zatrzymane na 100 |
|---|---|---|---|---|---|---|
| 30 września 2026 | 1763 | 101 011 | 4917 | 0 | 0 | 100,00 |
| 24-30 września 2026 | 12 426 | 707 603 | 34 713 | 2 | 40,8 | 99,67 |
| 1-30 września 2026 | 53 114 | 3 031 468 | 149 631 | 13 | 263,4 | 99,51 |
| 1-30 września, linia 1 | 17 586 | – | 49 941 | 6 | 121,5 | 99,31 |
| 1-30 września, linia 2 | 17 824 | – | 49 834 | 4 | 81,2 | 99,55 |
| 1-30 września, linia 3 | 17 704 | – | 49 856 | 3 | 60,7 | 99,66 |

Audyt sprawdza mniej więcej co 20. płytkę spośród tych, które przeszły sortownię (30 dni: 3 031 468 / 149 631 =
20,26). 30 września audyt sprawdził 4917 płytek i nie znalazł żadnej wady krytycznej, a w całym tygodniu 24-30 września
znalazł 2, więc wynik jednego dnia mocno skacze. Raport
mówi to brygadzistce wprost. Wymóg Grzegorza Lisa (co najmniej 97 na 100, `zalozenia.yaml`) dotyczył progu stacji;
tu ten sam poziom pokazujemy dla całej sortowni.

### Rysunek 1. Ekran kontrolera po kliknięciu (pokaz: model widział odprysk, kontroler kliknął „odchyłka odcienia”)

![Ekran kontrolera](img/c3_kontroler_ekran.jpg)

### Rysunek 2. Raport jakości (pokaz; część 3 z prawdziwego audytu MES)

![Raport jakości](img/c3_kontroler_raport.jpg)

## SQL i kod

Pokaz, z katalogu głównego. Wszystko idzie na osobną bazę i do osobnych katalogów w /tmp, poza danymi operacyjnymi
i poza Label Studio:

```bash
GLAZUREX_SORTOWNIA_DANE=/tmp/demo_stacja GLAZUREX_STACJA=sortownia-demo PYTHONPATH=api poetry run python -m edge.sortownia &
# 3000 zdjęć z taśmy (pula, strumien = 'tasma', według data_czas) na POST /inspect: edge/sortownia/pomiar.zmierz
GLAZUREX_JAKOSC_OPERACJE=/tmp/demo_jakosc.duckdb GLAZUREX_SORTOWNIA_ZDJECIA=/tmp/demo_zdjecia PYTHONPATH=api \
  poetry run python -c "from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as s; print(s.synchronizuj_stacje('http://127.0.0.1:8104'))"
GLAZUREX_JAKOSC_OPERACJE=/tmp/demo_jakosc.duckdb GLAZUREX_SORTOWNIA_ZDJECIA=/tmp/demo_zdjecia GLAZUREX_SCORE_ROZGRZEJ=0 \
  INNGEST_DEV=1 PYTHONPATH=api poetry run uvicorn api.main:app --port 8101 &
pnpm --dir ui build && pnpm --dir ui start &
# 21 kliknięć przez trasę panelu POST http://127.0.0.1:3100/kontroler/korekta (wzór w opisie c3_kontroler.py)
GLAZUREX_JAKOSC_OPERACJE=/tmp/demo_jakosc.duckdb PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_kontroler
poetry run pytest api/tests/test_jakosc_kontroler.py && pnpm --dir ui test
```

Obowiązująca decyzja (widok `kolejka_dogrywania` w `kontroler.py`) i jej niezależne sprawdzenie (K1):

```sql
-- widok
SELECT * FROM (SELECT *, row_number() OVER (PARTITION BY stacja, id ORDER BY kiedy DESC, id_korekty DESC) AS kolejnosc
               FROM korekty_kontrolera) WHERE kolejnosc = 1;
-- K1
SELECT stacja, id, arg_max(decyzja_kontrolera, (kiedy, id_korekty)) FROM korekty_kontrolera GROUP BY ALL;
```

Część 1 raportu (`kontroler.godziny_zmian`; zmiany: `SELECT DISTINCT godzina, zmiana, godzina_zmiany FROM
mes_sortownia_godz`):

```sql
SELECT hour(czas_przyjecia) AS godzina, count(*) AS plytki, count(*) FILTER (WHERE decyzja = 'do_kontrolera')
FROM sortownia_wyniki WHERE CAST(czas_przyjecia AS DATE) = $dzien GROUP BY 1;
```

Część 2 raportu (`kontroler.korekty_dnia`): zapytanie na `sortownia_wyniki` złączonej z `kolejka_dogrywania`. K2 liczy
to samo z `arg_max` na `korekty_kontrolera` (`c3_kontroler.k2`).

Część 3 raportu i tabela 2 (`kontroler.audyt`; K3 to samo jednym zapytaniem, `c3_kontroler.k3`):

```sql
WITH s AS (SELECT sum(plytek) AS p, sum(odrzut_pekniecie + odrzut_odprysk) AS z,
                  sum(odrzut_pekniecie + odrzut_odprysk + odrzut_plama + odrzut_odcien + odrzut_wypaczenie) AS o
           FROM mes_sortownia_godz WHERE data BETWEEN $od AND $do AND ($linia IS NULL OR linia = $linia)),
     a AS (SELECT sum(plytek_skontrolowanych) AS sk, sum(wady_pekniecie + wady_odprysk) AS kr
           FROM mes_audyt_wyjsciowy WHERE data BETWEEN $od AND $do AND ($linia IS NULL OR linia = $linia))
SELECT 100.0 * z / (z + (p - o) * kr / sk) AS zatrzymane_na_100 FROM s, a;
```

K4: `sortownia_wyniki.decyzja` wobec `p_ok < 0,05182` z `predykcje/v3_al_pula_tasma.csv` (po `id_zdjecia`). K6: trasa
panelu `/kontroler/zdjecie/<stacja>/<id>/zdjecie` wobec `data/obrazy/pula/<id_zdjecia>.jpg` (tylko odczyt).

## Decyzje podjęte bez właściciela

- **Kontroler wybiera swój numer z listy** z MES (KT01-KT12), a przeglądarka go pamięta, tak jak analityk na ekranie
  kolejki. To nie jest logowanie.
- **Gdy na płytce klika dwóch kontrolerów, liczy się ostatnie kliknięcie**, niezależnie od tego, kto kliknął.
  Historia zostaje w `korekty_kontrolera`.
- **Przyciski: „to nie wada”, pięć wad z instrukcji (krytyczne pierwsze) i „inna wada”.** Nakłucie szkliwa nie ma
  przycisku, dopóki Grzegorz Lis nie zatwierdzi nowej klasy. Kontroler wybiera wtedy „inna wada”, a raport liczy to
  jako zgodę z modelem.
- **„Korekta” w raporcie to tylko płytka, przy której kontroler nie zgodził się z modelem.** Każde kliknięcie i tak
  jest zapisane.
- **Kolejka dogrywania to widok w `jakosc_operacje.duckdb`.** Korekt nie wysyłam do Label Studio, bo decyzja
  kontrolera przy lampie to już ocena. Douczanie może brać etykiety wprost z widoku.
- **Część 3 to wynik całej sortowni z audytu MES, a nie samego modelu**, bo tylko audyt mówi, co przeszło do
  klientów.
- **Schemat bazy zakładam raz na proces** (poprawka błędu z K5).
- **Pokaz szedł na osobnej bazie w /tmp**, a 21 kliknięć było pokazowych. Po pokazie wszystko usunąłem.

## Pytania

1. Do Grzegorza Lisa: czy ostatnie kliknięcie kontrolera ma od razu uczyć model, czy najpierw ktoś (np. Halina Mazur)
   ma przejrzeć korekty, zwłaszcza „to nie wada” przy pęknięciach i odpryskach?
2. Czy kontroler ma się logować? Dziś panel ufa wybranemu numerowi.
3. Jak kontroler ma rozpoznać, które zdjęcie na ekranie to płytka w jego ręku? Ekran pokazuje godzinę, linię, partię
   i numer zdjęcia, a płytka nie ma znacznika. Do 5 minut opóźnienia synchronizacji to też pytanie: czy kontroler
   pracuje partiami z pojemnika, czy na bieżąco przy taśmie?
4. Czy część 3 raportu ma porównywać okres przed stacją i z nią (np. 30 dni przed wdrożeniem i 30 dni po)?
