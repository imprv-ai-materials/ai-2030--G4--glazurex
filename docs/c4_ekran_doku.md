# C4: Ekran przy doku dla magazyniera i widok sporu dla kierownika centrum dystrybucyjnego

Data raportu: 2026-12-11 · Wersja: panel `ui/` (ekrany `/dok` i `/spory`) na module `edge/dok/` z Liczeniem palet v4
(detektor `v4_onnx`, licznik v3b strojony, próg niezgodności 2 szt. z `doki_bc/zalozenia.yaml`) · Stan danych: eksport
z 2026-09-30 (klipy i WMS); próba na żywo 2026-12-11 na komputerze zespołu

## Wnioski

Magazynier wybiera swój dok i widzi trzy rzeczy:
- obraz z kamery z ramkami i numerami palet (P) i kartonów (K) oraz zieloną linią progu bramy;
- dwie duże liczby (palety, kartony), a pod każdą liczbę z dokumentu;
- jedno zdanie, co z tego wynika.

Czerwony alert pojawia się dopiero po zakończeniu operacji, gdy różnica sięga 2 sztuk. W trakcie operacji licznik
zwykle jest poniżej dokumentu, bo towar jeszcze jedzie, więc ekran pisze wtedy, ile brakuje do zgodności. Wyjątek: gdy
przejechało już o 2 sztuki więcej, niż jest w dokumencie, alert pojawia się od razu. Przycisk „Koryguj” działa po
zakończeniu operacji: magazynier ustawia liczby przyciskami +/−, wybiera powód z listy i swój numer. Korekta nie
zmienia wyniku kamery ani dowodów, tylko zapisuje się obok. Moduł składa przy niej paczkę do dogrywania danych:
nagranie, surowe klatki i ramki modelu jako podpowiedź. Serwer zabiera ją do kolejki, a ta eksportuje się do anotacji
w układzie YOLO.

Kierownik widzi listę operacji, w których kamera różni się od dokumentu, magazynier poprawił liczbę albo przewoźnik
zgłosił spór. Po kliknięciu dostaje dokument, licznik, korektę, wpis magazyniera, kolaż klatek do pobrania ze
skrótem SHA-256 i gotowy tekst do wysłania przewoźnikowi.

Wszystko sprawdziłem testami i próbą na żywo (tabela 1). Tego, czy magazynier zrozumie ekran bez szkolenia, nie
sprawdziłem na ludziach (niesprawdzone).

## Tabele

### Tabela 1. Co sprawdziłem

Sprawdziany funkcjonalne zapisałem jako testy przed uruchomieniem na module (`api/tests/test_dok_serwis.py`,
`api/tests/test_doki_ekran.py`, `ui/tests/dok.test.tsx`). Próbę na żywo zrobiłem na module `dok-modul-1` z klipami
KL-001, KL-011, KL-015 i KL-018, z API i panelem (polecenia w „SQL i kod”).

| Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|
| Ekran pokazuje obraz na żywo z ramkami i numerami | podgląd z modułu w trakcie liczenia (test i próba na żywo KL-001 w tempie kamery) | brak obrazu albo obraz bez linii i ramek | JPEG 640 × 360 z linią, ramkami P/K i licznikiem; obraz zmienia się w trakcie operacji | nie obalił |
| W trakcie operacji nie ma fałszywego alarmu | ekran przy liczbie poniżej dokumentu w trakcie (test, KL-001: 10 z 25 palet) | czerwony alert | „Liczę na bieżąco … brakuje jeszcze 15 palet i 12 kartonów” | nie obalił |
| Po zakończeniu różnica od 2 szt. daje czerwony alert, mniejsza nie | testy porównania; KL-018 (20 palet wobec 22 w dokumencie) | inny poziom niż w regule z `zalozenia.yaml` | alert „Palet jest o 2 mniej niż w dokumencie”; różnica 1 szt. bez alarmu | nie obalił |
| Korekty nie da się zrobić w trakcie operacji | korekta przed zamknięciem (test modułu i ekranu) | korekta przyjęta | moduł odpowiada 409, przycisk „Koryguj” nieaktywny z wyjaśnieniem | nie obalił |
| Korekta wymaga powodu i numeru, a „inny” także opisu | testy formularza | zapis bez nich | komunikaty „Wybierz…”, „Napisz krótko…” i brak zapisu | nie obalił |
| Korekta zapisuje klip i klatki do kolejki dogrywania | korekta KL-018 na żywo przez panel (22 palety, „dwie palety na jednym wózku”) | brak paczki albo inne liczby | paczka: klip, 129 surowych klatek, 129 plików z ramkami modelu, opis (260 plików); po korekcie „Zgadza się z dokumentem”, wynik kamery widoczny obok | nie obalił |
| Paczka dochodzi na serwer bez zmian i raz | synchronizacja przez HTTP z modułu, dwa razy | inna liczba plików, niezgodny SHA-256, druga synchronizacja coś dodaje | 260 plików ze zgodnym SHA-256, 1 korekta w `korekty_dok`; drugi raz 0 nowych | nie obalił |
| Eksport do anotacji ma każdą klatkę z podpowiedzią | eksport z kolejki dogrywania (test i próba) | mniej etykiet niż klatek albo powtórny eksport tych samych korekt | 129 klatek, 129 plików etykiet, `manifest.csv` i `klasy.txt`; drugi eksport 0 korekt | nie obalił |
| Widok sporu ma wszystko do wysłania przewoźnikowi | spór OP0043293 (KL-011) w panelu | brak dokumentu, licznika, kolażu, skrótu albo tekstu | wszystkie są; kolaż do pobrania jako plik (943 kB) | nie obalił |
| Magazynier rozumie ekran bez szkolenia | – | – | nie sprawdzono na ludziach | niesprawdzone |

### Tabela 2. Ekrany

| Ekran | Kto | Co widać | Co można zrobić |
|---|---|---|---|
| `/dok` | magazynier | kafel na każdy dok: stan (liczy, zakończona, różnica), palety i kartony | wybrać dok |
| `/dok?dok=N` | magazynier | obraz z kamery na żywo (ok. 3 klatki na sekundę), duże liczby, dokument obok, alert | „Koryguj”: nowa liczba (+/−), powód, numer magazyniera |
| `/spory` | kierownik centrum dystrybucyjnego | operacje z różnicą, korektą albo sporem w WMS, z przewoźnikiem i datą | otworzyć operację |
| `/spory/{nr}` | kierownik | dokument, licznik, korekta, wpis magazyniera, spór w WMS, kolaż, SHA-256, tekst dla przewoźnika | pobrać kolaż, skopiować tekst, wydrukować albo zapisać jako PDF |

![Wybór doku](img/c4_ekran_doki.jpg)

![Dok w trakcie operacji](img/c4_ekran_dok_11_na_zywo.jpg)

![Różnica z dokumentem po zakończeniu](img/c4_ekran_dok_14_roznica.jpg)

![Po korekcie magazyniera](img/c4_ekran_dok_14_po_korekcie.jpg)

![Lista sporów](img/c4_ekran_spory.jpg)

![Widok sporu](img/c4_ekran_spor_OP0043293.jpg)

## SQL i kod

Gdzie co jest:
- `ui/app/dok/`, `ui/components/EkranDoku.tsx`, `ui/lib/doki.ts` (porównanie z dokumentem prostymi słowami);
- `ui/app/spory/`, `ui/components/WidokSporu.tsx`;
- API: `api/api/main.py` (`/doki…`, `/spory…`) i `api/api/contexts_boundaries/doki_bc/ekran.py`;
- moduł: `edge/dok/operacja.py` (podgląd, nagranie strumienia) i `edge/dok/korekty.py` (korekta i paczka);
- serwer: `api/api/contexts_boundaries/doki_bc/dogrywanie.py` (korekty, kolejka, eksport).

Próba na żywo (z katalogu głównego; bazę korekt i paczki kieruję do `data_work/ekran/`, żeby próba nie trafiła do
danych pracy):

```bash
E=$PWD/data_work/ekran
GLAZUREX_MODUL_DOKU=dok-modul-1 GLAZUREX_DOK_DANE=$E/dane PYTHONPATH=api poetry run python -m edge.dok
INNGEST_DEV=1 GLAZUREX_MODULY_DOKOW=http://127.0.0.1:8105 GLAZUREX_DOKI_OPERACJE=$E/doki_operacje.duckdb \
    poetry run uvicorn api.main:app --app-dir api --port 8101
pnpm --dir ui dev                                                         # http://localhost:3100/dok
curl -X POST localhost:8105/operacje -H 'Content-Type: application/json' \
     -d '{"nr_operacji":"OP0077112","zrodlo":"data/wideo/klipy/KL-018.mp4"}'
curl -X POST localhost:3100/dok/korekta -H 'Content-Type: application/json' \
     -d '{"nr_operacji":"OP0077112","palety":22,"kartony":26,"powod":"paleta_pietrowa","kto":"MG05"}'
GLAZUREX_DOKI_OPERACJE=$E/doki_operacje.duckdb GLAZUREX_DOKI_DOGRYWANIE=$E/doki_dogrywanie PYTHONPATH=api poetry run \
    python -c "from api.adapters.dok.klient import KlientModulu; from api.contexts_boundaries.doki_bc import dogrywanie;
print(dogrywanie.synchronizuj_korekty(KlientModulu('http://127.0.0.1:8105'), 'dok-modul-1')); print(dogrywanie.eksportuj())"
```

Testy:

```bash
poetry run pytest api/tests/test_dok_serwis.py api/tests/test_doki_ekran.py api/tests/test_inngest_app.py
pnpm --dir ui test && pnpm --dir ui typecheck && pnpm --dir ui build
```

Reguła alertu na ekranie (`ui/lib/doki.ts`, `porownaj`): po zakończeniu alarm, gdy |obowiązująca liczba − dokument|
≥ próg dla palet albo kartonów. Obowiązująca liczba to ostatnia korekta, a bez korekty licznik. W trakcie operacji
alarm tylko wtedy, gdy liczba − dokument ≥ próg. To ta sama reguła co na module (`edge/dok/korekty.po_korekcie`).

Magazynierzy do wyboru (`doki_bc/ekran.py`):

```sql
SELECT DISTINCT id_magazyniera FROM wms_operacje WHERE id_magazyniera IS NOT NULL ORDER BY 1;   -- MG01…MG20
```

## Decyzje podjęte bez właściciela

- **Obraz na żywo jako odświeżana klatka**, a nie strumień wideo: moduł trzyma ostatnią klatkę z ramkami (co 3. klatkę
  kamery), a ekran pobiera ją przez panel i API kilka razy na sekundę. Panel bierze dane tylko z API, a pojedyncze
  zdjęcia przechodzą przez dwa pośredniki prościej niż strumień i nie zawieszają się po zerwaniu sieci.
- **Korekta dopiero po zakończeniu operacji.** W trakcie licznik nie ma wyniku końcowego, a nagranie strumienia jeszcze
  się zapisuje, więc paczki nie dałoby się złożyć.
- **Korekty i kolejka dogrywania w nowej bazie `doki_operacje.duckdb`**, a nie w `glazurex.duckdb`. To praca ludzi,
  której nie da się odtworzyć z `data/`, a budowa `glazurex.duckdb` od zera usuwa tabele pochodne. Tak samo zrobione
  jest to dla ryzyka i jakości. Liczenia (`liczenia_dok`) zostały w `glazurex.duckdb`, jak w poprzednim poleceniu.
- **Moduł przy strumieniu na żywo nagrywa surowy obraz operacji** (`nagranie.mp4`), bo paczka potrzebuje klipu. Przy
  pliku paczka bierze kopię pliku.
- **Paczka: klatki co 15. klatkę (1 na sekundę) i klatki przekroczeń linii, ramki modelu od pewności 0,25** jako
  podpowiedź do poprawienia według instrukcji v2, a nie prawda.
- **Powody korekty** (lista na module, `edge/dok/korekty.py`): dwie palety na jednym wózku, towar zasłonięty, policzone
  coś, co nie przejechało, towar wjechał i wrócił, inny (z opisem). Ułożyłem je z przyczyn błędów z
  docs/c4_licznik_v3.md; do potwierdzenia z kierownikiem.
- **Kto koryguje:** numer magazyniera z WMS wybrany z listy i zapamiętany w przeglądarce, bez logowania (tak jak przy
  kontrolerze sortowni).
- **Tekst dla przewoźnika** składa API z liczb operacji. Kolaż i tekst kierownik wysyła sam, bo panel niczego nie
  wysyła na zewnątrz.

## Pytania

1. Kierownik centrum dystrybucyjnego: czy lista powodów korekty jest dobra? Czy korekta ma wymagać zgody kierownika,
   zanim zmieni liczbę w sporze?
2. Czy ekran przy doku ma działać na tablecie przy bramie (wtedy potrzebna sieć do serwera), czy na monitorze
   podłączonym do modułu (wtedy panel trzeba by uruchamiać na module)?
3. Czy magazynierzy mają się logować (karta, PIN)? Teraz panel ufa wybranemu numerowi.
4. Kto w zespole danych poprawia klatki z eksportu (`doki_dogrywanie/eksport/`) i w jakim narzędziu (Label Studio,
   CVAT)?
5. Czy możemy pokazać ekran 2-3 magazynierom przed wdrożeniem? Bez tego nie wiem, czy jest zrozumiały bez szkolenia.
