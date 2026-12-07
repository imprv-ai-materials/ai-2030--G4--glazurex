# Glazurex S.A. — dane kursowe („Dostrzegaj to, czego inni nie widzą w danych”)

Syntetyczne dane producenta płytek ceramicznych Glazurex S.A. (Końskie). Okresy zależą od systemu
(najwcześniej 2023-01-01), wszystko kończy się **2026-09-30** — dzień eksportu (tabele „stan na eksport”
odpowiadają temu dniu, godz. 23:59). Dane są powtarzalne: to samo ziarno daje bajt w bajt te same pliki.

## Pliki

Wszystkie tabele są w formacie **Parquet** (zstd; typy kolumn zapisane w pliku; braki jako null).

| Katalog | Plik | 1 wiersz = |
|---|---|---|
| `club/` | `club_czlonkowie.parquet` | członek Glazurex Club (380 000, stan na eksport) |
| | `club_punkty_operacje.parquet` | operacja punktowa: wymiana, polecenie, opinia, korekta (od 2024-01-01) |
| `sprzedaz/` | `sprzedaz_transakcje.parquet` | transakcja członka Club: paragon z kartą albo zamówienie e-sklepu (od 2023-01-01) |
| | `sprzedaz_pozycje.parquet` | pozycja transakcji (kategoria z kartoteki w dniu sprzedaży) |
| | `zwroty.parquet` | zwrot w salonie albo w e-sklepie |
| `erp/` | `erp_kartoteka.parquet` | SKU (6 800) |
| | `erp_salony.parquet` | salon (42) |
| | `erp_klienci_b2b.parquet` | kontrahent B2B (hurtownia, sieć marketów, sklep budowlany, firma wykonawcza, dystrybutor eksportowy, deweloper, hotel) |
| | `erp_partie.parquet` | partia produkcyjna = linia × doba × zmiana (od 2025-01-01) |
| | `erp_reklamacje.parquet` | reklamacja jakościowa (od 2025-01-01) |
| `esklep/` | `esklep_konta.parquet` | konto klienta e-sklepu (stan na eksport) |
| | `esklep_zamowienia.parquet` | zamówienie (status — stan na eksport) |
| | `esklep_adresy.parquet` | adres dostawy lub rozliczeniowy (dom, firma, paczkomat) |
| | `urzadzenia.parquet` | odcisk urządzenia |
| | `karty_platnicze.parquet` | odcisk karty (skrót PAN) |
| | `platnosci.parquet` | próba autoryzacji w bramce (od 2024-01-01) |
| `ryzyko/` | `ryzyko_zdarzenia.parquet` | zdarzenie ryzyka: zamówienie, zwrot e-sklepu, operacja punktowa (od 2024-01-01) |
| | `ryzyko_etykiety.parquet` | potwierdzone nadużycie (tylko etykiety, które dotarły do dnia eksportu) |
| | `ryzyko_reguly.parquet` | reguła RULES-22 (14) |
| | `ryzyko_analitycy.parquet` | analityk ryzyka (4); decyzje analityków w kolejce (`decyzja_analityka`) to też etykiety |
| `mailing/` | `mail_kampanie.parquet` | kampania Mailo (agregat, 179 od 2025-07-01) |
| | `mail_wysylki_2026q3.parquet` | wysyłka kampanii do członka (Q3 2026) |
| `mes/` | `mes_sortownia_godz.parquet` | linia × godzina sortowni |
| | `mes_audyt_wyjsciowy.parquet` | linia × godzina audytu wyjściowego (ok. 5% spakowanych płytek) |
| `obrazy/` | `metadane_zdjec.parquet` | zdjęcie płytki ze stacji wizyjnej |
| | `trening/`, `test_A/`, `test_B/`, `pula/`, `test_nowa/` | `IMG-xxxxxx.jpg` (klasa tylko w metadanych; w puli brak etykiet) |
| `wms/` | `wms_przewoznicy.parquet` | przewoźnik (64) |
| | `wms_operacje.parquet` | operacja PZ/WZ przy doku (od 2025-10-01) |
| | `wms_pozycje_dokumentu.parquet` | pozycja dokumentu PZ/WZ |
| | `wms_spory.parquet` | spór z przewoźnikiem |
| `wideo/` | `klipy/KL-xxx.mp4`, `klipy_metadane.parquet` | klip operacji przy doku (200) |
| | `klipy_walidacja_gt.parquet` | liczby palet i kartonów policzone ręcznie z nagrań dla 40 klipów walidacyjnych |
| | `klipy_test_gt.parquet` | to samo dla 160 klipów testowych - otwierać dopiero do oceny końcowej, raz |
| | `klatki_v1/` (+ `liczby_obiektow.parquet`) | klatka do liczenia zero-shot (80) |
| | `klatki_anotacja/images/`, `labels_zespol/` (YOLO TXT + `zespol_coco.json`), `podzial_grupowy.parquet` | klatka do anotacji (600 z 120 klipów) z anotacjami zespołu |
| | `test_noc/images/`, `labels/`, `coco.json` | klatka nocna z dokładnymi anotacjami (60) |
| `symulacja_anotatora/` | `oceny_haliny_pula.parquet` | ocena zdjęcia z puli przez brygadzistkę Halinę Mazur (`etykieta_haliny`: klasa wady, `ok`, `nie_wiem`, `inna_wada`; z jej pomyłkami) - do czytania tylko dla zdjęć wybranych w danej rundzie active learningu, tak jakby Halina oceniała je na bieżąco |
| `docs/` | `persony_warsztat_2023.md`, `reguly_RULES-22.md`, `instrukcja_wad_jakosc.md`, `instrukcja_anotacji_doki_v1.md` | dokumenty firmowe |

## Liczności

| Plik / katalog | Wierszy / plików |
|---|---|
| `club_czlonkowie` / `club_punkty_operacje` | 380 000 / 454 127 |
| `sprzedaz_transakcje` / `sprzedaz_pozycje` / `zwroty` | 1 856 474 / 5 959 761 / 162 100 |
| `erp_kartoteka` / `erp_salony` / `erp_klienci_b2b` / `erp_partie` / `erp_reklamacje` | 6 800 / 42 / 2 300 / 5 742 / 80 |
| `esklep_konta` / `esklep_zamowienia` / `esklep_adresy` | 519 625 / 1 014 396 / 584 826 |
| `urzadzenia` / `karty_platnicze` / `platnosci` | 653 459 / 244 364 / 767 293 |
| `ryzyko_zdarzenia` / `ryzyko_etykiety` / `ryzyko_reguly` / `ryzyko_analitycy` | 1 304 030 / 2 238 / 14 / 4 |
| `mail_kampanie` / `mail_wysylki_2026q3` | 179 / 5 834 205 |
| `mes_sortownia_godz` / `mes_audyt_wyjsciowy` | 45 936 / 45 936 |
| `wms_przewoznicy` / `wms_operacje` / `wms_pozycje_dokumentu` / `wms_spory` | 64 / 92 100 / 303 082 / 360 |
| `obrazy/` trening / test_A / test_B / pula / test_nowa | 2 200 / 440 / 600 / 6 000 / 60 JPEG (`metadane_zdjec`: 9 300) |
| `wideo/` klipy / klatki_v1 / klatki_anotacja / test_noc | 200 MP4 / 80 / 600 / 60 JPEG |
| `symulacja_anotatora/oceny_haliny_pula` | 6 000 |

## Konwencje systemów

- **Czas:** Europe/Warsaw, kolumny `data_czas` bez strefy, w czasie lokalnym. Wyjątek:
  `ryzyko_zdarzenia.data_czas_utc` — bramka zapisuje UTC (do analiz „piątek 18:00–24:00” trzeba przeliczyć).
- **Kwoty:** PLN; sprzedaż i zamówienia z wartością netto i brutto (VAT 23%); `kwota_pln` w zdarzeniach ryzyka
  to kwota brutto (zamówienie, zwrot) albo wartość punktów (1 pkt = 0,05 PLN; członek dostaje 1 pkt za 2 PLN netto zakupów).
- **Identyfikatory:** `C` członek, `K` konto, `Z` zamówienie, `ZW` zwrot, `PK` operacja punktowa, `E` zdarzenie,
  `D` urządzenie, `A` adres, `PL` płatność, `P-RRMMDD-Ln-Z` partia, `IMG-` zdjęcie, `KL-` klip, `OP` operacja WMS.
  `id_transakcji` i `id_zamowienia_weryfikujacego` to liczby (numer transakcji z `sprzedaz_transakcje`).
- **Dane osobowe:** brak. Telefony, nazwiska i adresy ulic tylko jako skróty SHA-256 z solą (16 znaków hex),
  identyfikatory kart jako skróty PAN. Miasta i kody pocztowe prawdziwe.
- **Stan na eksport:** `club_czlonkowie` (status, zgody, saldo punktów; karta salonowa nie zbiera punktów za zakupy, ale dostaje punkty za opinie), `esklep_konta.status`,
  `esklep_zamowienia.status_zamowienia`, `wms_spory` (spory zgłoszone w ostatnich dniach mają `wynik = w_toku` bez daty rozstrzygnięcia i noty).
- **Wideo:** klipy 640 × 360 px, 15 fps, H.264; klatki JPEG 1280 × 720 px. VMS zapisuje przy doku tylko fragmenty z ruchem w bramie, więc klip operacji (zwykle 30-120 s) jest krótszy niż operacja w WMS (`data_czas_start` - `data_czas_koniec`); oświetlenie klipu (`oswietlenie`: `dzien`, `noc`, `pod_slonce`, `mokra_posadzka`) odpowiada porze operacji.
  Kamera wisi w hali ok. 6 m nad posadzką, przed bramą, i patrzy w dół pod kątem ok. 60°: u góry kadru wnętrze
  naczepy widziane przez otwartą bramę (głębiej w naczepie zasłania je ściana nad bramą), pośrodku próg bramy z mostem
  przeładunkowym, po bokach słupki odbojowe i sąsiednie, zamknięte bramy, w dole kadru ok. 2 m posadzki hali. Wózki
  widłowe wiozą palety widłami do przodu: przy przyjęciu (PZ) paleta jest od strony kamery, przy wydaniu (WZ) między
  kamerą a paletą jedzie wózek z operatorem. Przy przyjęciu wózek wiezie czasem dwie palety piętrowo (jeden przejazd),
  przy wydaniu zawsze jedną (paleta płytek waży 1-1,4 t). Kartony jadą jedną warstwą na wózkach
  platformowych (magazynier pcha wózek z naczepy albo ciągnie go za sobą do naczepy) albo pojedynczo w rękach magazyniera
  (przy przyjęciu niesie karton przed sobą, przy wydaniu na ramieniu);
  po hali chodzą ludzie i przejeżdżają w poprzek inne wózki, a przy dwóch wózkach naraz jadą one obok siebie albo jeden
  czeka. Obiekt jest w kadrze kilka sekund (kilkadziesiąt do ponad stu klatek)
  i często bywa częściowo zasłonięty.
  Linia licząca (`linia_x1…y2`, piksele klipu) to próg bramy; `kierunek_do_hali` = wektor (0, 1) w układzie obrazu
  (w dół kadru). Obiekt przekracza linię, gdy przez próg przechodzi jego punkt na posadzce - w obrazie środek dolnej
  krawędzi ramki, nie środek ramki (ramka palety na widłach sięga wysoko nad posadzkę). Klasy anotacji:
  0 paleta, 1 karton, 2 wozek_widlowy, 3 osoba; anotacje klatek według `docs/instrukcja_anotacji_doki_v1.md` (obiekt
  widoczny co najmniej w 30%, ramka wokół jego widocznej części, ucięta krawędzią kadru).
- **Zdjęcia płytek:** 320 × 320 px JPEG; karta szarości 18% w lewym dolnym rogu; kolumna `strumien` w metadanych
  puli: zdjęcie losowe z taśmy (`tasma`) albo z pojemnika „do decyzji” kontrolera.
