# CLAUDE.md: Glazurex S.A., „Druga para oczu”

Dla Glazurex S.A. budujemy cztery produkty na danych, do których nikt nie zna gotowych odpowiedzi (kurs „Dostrzegaj to,
czego inni nie widzą w danych”). Dane i opis tabel: `data/`, [data/README.md](data/README.md). Projekt prowadzimy
po polsku: raporty, komentarze, nazwy plików i kolumn.

## Firma

Glazurex S.A. z Końskich produkuje płytki ceramiczne i sprzedaje je razem z asortymentem łazienkowym: w salonach,
w e-sklepie i klientom B2B. Towar wychodzi przez własne centrum dystrybucyjne.

| Obszar | Co wiemy | Gdzie w danych |
|---|---|---|
| Produkcja | 3 linie (1, 2, 3); partia = linia × doba × zmiana; MES ma sortownię i audyt wyjściowy, który obejmuje 4,7% płytek z sortowni | `erp_partie`, `mes_*` |
| Asortyment | 6 800 SKU: płytki z własnej produkcji (`plytki_standard`, `plytki_premium`) i towar handlowy (armatura, akcesoria, ceramika sanitarna, chemia i kleje, meble) | `erp_kartoteka` |
| Sprzedaż detaliczna | 42 salony i e-sklep | `erp_salony`, `sprzedaz_*`, `esklep_*` |
| Glazurex Club | 380 000 członków; karty `standard`, `wykonawca`, `salonowa` (salonowa nie zbiera punktów); kampanie e-mail w Mailo | `club_*`, `mail_*` |
| B2B | sklepy budowlane, firmy wykonawcze, hurtownie, deweloperzy, dystrybutorzy eksportowi, hotele, sieci marketów | `erp_klienci_b2b`, `erp_reklamacje` |
| Ryzyko e-commerce | 14 reguł RULES-22 wdrożonych 2022-03-14 i od tamtej pory niezmienianych; 4 analityków | `ryzyko_*`, `data/docs/reguly_RULES-22.md` |
| Centrum dystrybucyjne | 20 doków, 64 przewoźników, kamery nad dokami (VMS) | `wms_*`, `wideo/` |

Osoby z dokumentów firmowych: Grzegorz Lis (kierownik jakości, właściciel instrukcji wad), Halina Mazur (brygadzistka,
w symulacji ocenia zdjęcia z puli), Robert Malinowski i Kamil Nowicki (właściciele części reguł RULES-22).

Liczby z tej sekcji sprawdziłem zapytaniami DuckDB do Parquetów z `data/` (2026-12-07). Dane kończą się 2026-09-30,
w dniu eksportu. Jedyny wyjątek to jeden zwrot z `data_przyjecia` 2026-10-02 (`docs/pierwsze_zapytanie.md`).

## Cztery produkty

| Produkt | Kontekst | Pytanie robocze | Główne dane | Dokument firmowy (to hipoteza, nie prawda) |
|---|---|---|---|---|
| Segmentacja | marketing | Jakie grupy członków Club naprawdę widać w zakupach i jak do nich mówić? | `club_*`, `sprzedaz_*`, `zwroty`, `mail_*`, `erp_kartoteka` | `persony_warsztat_2023.md`: 12 person z warsztatu, bez reguł przypisania |
| Nadużycia | ryzyko | Które zamówienia, zwroty i operacje punktowe zatrzymać albo dać do przejrzenia 4 analitykom? | `ryzyko_*`, `esklep_*`, `platnosci`, `karty_platnicze`, `urzadzenia` | `reguly_RULES-22.md`: reguły i uzasadnienia z 2022 |
| Wady płytek | jakość | Która płytka ma wadę (pęknięcie, odprysk, plama, odcień, wypaczenie) i czy wada krytyczna może dojść do klienta? | `obrazy/`, `mes_*`, `erp_partie`, `erp_reklamacje`, `symulacja_anotatora/` | `instrukcja_wad_jakosc.md` |
| Liczenie palet | doki | Ile palet i kartonów naprawdę przejechało przez bramę i kto ma rację w sporze z przewoźnikiem? | `wideo/`, `wms_*` | `instrukcja_anotacji_doki_v1.md`: wersja 1, którą IT napisało na przykładach z innych projektów |

## Mapa folderów

```
api/
  api/                         pakiet Pythona: logika biznesowa, modele, dostęp do danych
    contexts_boundaries/       konteksty biznesowe (bounded contexts), jeden katalog na kontekst
      marketing_bc/            segmenty Glazurex Club, kampanie Mailo         → model ai/segmentacja
        przeliczenie_miesieczne.py  co miesiąc: cechy, segmenty aktywnym modelem, stabilność, grupa kontrolna,
                               lista dla Mailo; tabele segmenty_historia i segmenty_przeliczenia (uruchamia Inngest)
        segment_czlonka.py     segment jednego członka z ostatniego przeliczenia (dla GET /segment/{id_czlonka})
        karty_segmentow.py     karty segmentów dla ekranu ui/ (GET /segmenty) i lista segmentu do Mailo (CSV)
      ryzyko_bc/               zamówienia, zwroty, operacje punktowe, kolejka → model ai/fraud_model
        decyzja.py             blokada / kolejka / przepuść z p aktywnej wersji (tylko wersja z `PRAWDOPODOBIENSTWO`):
                               blokada, gdy p > K / (L + K) w typie; kolejka: 95 dziennie po p × L, remis rozstrzyga
                               surowy wynik modelu, warunek kosztu przeglądu tylko w raporcie (od 2026-12-09;
                               docs/c2_decyzja.md, docs/c2_kolejka.md)
        parametry.py           K, L i koszt przeglądu liczone z danych wzorami właścicieli z zalozenia.yaml (`wzory`);
                               ustawienia decyzji (sekcja `decyzja`: kolejka, eksploracja, remis, warunek kosztu)
        kolejka.py             kolejka analityka dnia: 95 z rankingu + 5 losowych spośród przepuszczonych (eksploracja,
                               ziarno = dzień, oznaczona tylko w bazie), trzy powody, mini-graf powiązanych kont;
                               decyzje analityków (GET /kolejka, POST /kolejka/{id}/decyzja); tabele w ryzyko_operacje.duckdb
        retrening.py           comiesięczny retrening (dzień T, uruchomienie versions/v4_retrening w osobnym procesie)
        dojrzalosc.py          codzienny raport dojrzałości etykiet (metoda c2_dojrzalosc) w ryzyko_operacje.duckdb
        ocena.py               ocena jednego zdarzenia dla POST /score: cechy z Redis (stan strumienia i migawka grafu),
                               p aktywnej wersji przez base.py, blokada albo przepuść i p × L (kolejkę układa
                               kolejka.py), limit 100 ms z trybem awaryjnym reguł R05 i R14
        powody.py              trzy powody decyzji prostym językiem z wkładów cech (`wplyw_cech` z base.py)
        obciazenie.py          test obciążenia POST /score locustem (dev/obciazenie/locustfile.py), docs/c2_latencja.md
        strumien/              cechy aktywnego modelu online (docs/c2_strumien.md): producent odtwarza zdarzenia do
                               Redpandy (temat `ryzyko.strumien`), konsument po każdym zdarzeniu liczy w Redis liczniki
                               prędkości i historię konta (stan.py), graf_w_tle.py co 15 minut czasu zdarzeń zapisuje
                               migawkę cech grafu, rozruch.py wpisuje historię sprzed początku strumienia, zgodnosc.py
                               porównuje cechy online z `cechy_zdarzen` i `cechy_grafu`; całość: odtworzenie.py
      jakosc_bc/               wady płytek, partie, MES, reklamacje           → model ai/wady_model
        stanowisko_oceny.py    projekt „Wady płytek” w Label Studio: 6 klas + `inna_wada` + `nie_wiem` (kody jako
                               `alias`), zadania z podglądem predykcji modelu (klasa, p trzech klas, entropia), odczyt
                               ocen, konto Haliny Mazur; zakłada brakujące (`pypyr start_label_studio`)
        aktywne_uczenie.py     active learning (docs/c3_aktywne_uczenie.md): model rundy ocenia pulę 6 000 zdjęć, 100
                               o najwyższej entropii (kontrola: 100 losowych) spośród zdjęć spoza partii test_B trafia
                               do Label Studio, oceny wracają z Label Studio, douczanie versions/v3_* w osobnym procesie;
                               3 rundy, przebiegi strategia × ziarno; każdy krok wznawialny; stan w jakosc_operacje.duckdb
        symulacja_haliny.py    Halina ocenia zadania rundy w Label Studio odpowiedziami z zamkniete.oceny_haliny_pula
                               (tylko zdjęcia rundy, filtr po id w zapytaniu; `--symulacja-haliny` w pętli)
        rundy_celowane.py      rundy oceny zbioru wskazanego regułą (docs/c3_nowa_wada.md): linia 3 z pojemnika od
                               2026-08-01 bez partii test_nowa (5 × 100) i kontrole K1 (linia 3, lipiec) i K2 (linie 1-2
                               od sierpnia) po 100; oceny jak w pętli, tabele al_* z przebiegiem = nazwa zestawu
        synchronizacja_sortowni.py  serwer zabiera ze stacji na sortowni (edge/sortownia/) wyniki i zdjęcia płytek do
                               kontrolera (jakosc_operacje.duckdb, sortownia_zdjecia/), potwierdza je stacji i zakłada
                               zadania w projekcie Label Studio „Wady płytek: sortownia”; powtarzalne, brak sieci to
                               `brak_polaczenia` (funkcja Inngest `jakosc-synchronizacja-sortowni`)
        kontroler.py           ekran kontrolera i raport jakości: płytki dnia do kontrolera z werdyktem modelu, każde
                               kliknięcie jako nowy wiersz `korekty_kontrolera` (kto z MES, kiedy, zdjęcie, werdykt
                               modelu, decyzja), widok `kolejka_dogrywania` (ostatnie kliknięcie, etykieta do douczania),
                               raport: płytki do kontrolera na godzinę zmiany, korekty, wady krytyczne zatrzymane wg
                               audytu wyjściowego MES (docs/c3_kontroler.md)
        zalozenia.yaml         wymagania Grzegorza Lisa (najwyżej 10% płytek do kontrolera, recall pęknięć i odprysków
                               ≥ 0,97) i niezatwierdzony próg P(ok) do kontrolera dla v3_al (wylicza i sprawdza go
                               ai/wady_model/evals/c3_prog.py, docs/c3_prog.md; nie wdrażać: na test_B nie spełnia wymogu)
      doki_bc/                 operacje PZ/WZ, spory z przewoźnikami          → model ai/detektor_dok
                               zalozenia.yaml: `progi_detektora` (wyliczone przez evals/c4_progi.py) i `licznik_v3`
                               (evals/c4_licznik_v3.py); obie wyliczone z danych, niezatwierdzone;
                               `niezgodnosc_z_dokumentem.prog_sztuk` (2, od prowadzącego, niezatwierdzony); `efekt_wms`
                               (założenia rachunku w PLN: z wms_spory albo od Marka Dudka i Kamila Nowickiego)
        licznik.py             licznik palet i kartonów w klipie (docs/c4_licznik.md): detektor przez base.py →
                               ByteTrack (pakiet `trackers`) osobno na klasę → v3a: liczba torów, v3b: przejazdy środka
                               dolnej krawędzi ramki przez linię z klipy_metadane, saldo wg typu (PZ do hali, WZ do
                               naczepy), linia bez kierunku, `min_dlugosc_toru`; ustawienia dobrane na walidacji:
                               `ustawienia_strojone()` / `--strojone` (zalozenia.yaml, `licznik_v3`); nagranie MP4
                               z ramkami, id i linią (`--wideo`); detektor co N-tą klatkę (`co_ile_detekcja`,
                               `--co-ile`): ByteTrack ze znacznikiem czasu, na klatkach bez detekcji ramka z filtru
                               Kalmana (`krok_bez_detekcji`; docs/c4_edge.md)
        synchronizacja_dokow.py  serwer zabiera z modułów przy dokach (edge/dok/) zamknięte liczenia, kolaże i klatki
                               dowodowe (sprawdza SHA-256; doki_dowody/), zapisuje `liczenia_dok` i
                               `liczenia_dok_przekroczenia` w glazurex.duckdb (symulacja WMS) i potwierdza modułowi;
                               brak sieci to `brak_polaczenia` (funkcja Inngest `doki-synchronizacja-liczen`); zabiera
                               też korekty magazynierów z paczkami (dogrywanie.py)
        dogrywanie.py          korekty magazynierów z ekranu przy doku: paczki do dogrywania (klip, klatki, ramki
                               modelu) z modułów do doki_dogrywanie/ ze sprawdzeniem SHA-256, tabela `korekty_dok`
                               i widok `kolejka_dogrywania_dok` w doki_operacje.duckdb, eksport do anotacji w YOLO
                               (`python -m …doki_bc.dogrywanie eksport`; docs/c4_ekran_doku.md)
        ekran.py               ekran przy doku (stan doków z modułów na żywo, podgląd, korekta przekazywana modułowi)
                               i spory dla kierownika centrum dystrybucyjnego (liczenia_dok, WMS, wms_spory, korekty,
                               kolaż, tekst dla przewoźnika); API: /doki…, /spory…
        zalozenia.yaml         (w każdym _bc) wartości od właściciela kontekstu, na start pusty
    ai/                        modele, jeden katalog na model
      segmentacja/  fraud_model/  wady_model/  detektor_dok/
        base.py                (w każdym modelu) kontrakt, od którego zależy kontekst; nie łamiesz go
        versions/              wersje v1, v2, …; każda spełnia base.py
          <wersja>/artefakty/  zapisany model wersji (np. skaler, UMAP, HDBSCAN); poza gitem, kopia w MLflow,
                               w gicie tylko <wersja>/artefakty.json z sumami SHA-256; odtwarza je kod wersji;
                               (fraud_model/versions/v4_retrening) artefakty/<T>/ na każdy comiesięczny retrening
        evals/                 ocena wersji: kod, zbiory oceny, wyniki
        current.yaml           aktywna wersja (`version: vN`; `null`, póki żadnej nie ma)
        aktywny.py             (segmentacja) model aktywnej wersji z artefaktów (bez uczenia) i opisy segmentów
                               z zatwierdzonych kart, przez kontrakt base.py; (fraud_model) moduł aktywnej wersji
                               z current.yaml (bez wersji z przeciekiem) i znacznik `PRAWDOPODOBIENSTWO` z base.py
        kalibracja.py          (fraud_model) kalibracja surowego wyniku: Platt albo izotoniczna, wspólna albo osobna
                               w każdym typie zdarzenia (porównanie: evals/c2_kalibracja.py; wybór w v4_kalibracja_typow)
        cechy/                 (fraud_model) zapytania SQL cech zdarzeń ryzyka tylko z danych sprzed zdarzenia,
                               katalog.yaml (jedno zdanie na cechę) i zapis.py, który zapisuje tabelę cechy_zdarzen
                               (`PYTHONPATH=api poetry run python -m api.ai.fraud_model.cechy.zapis`)
        anomalie_typow.py      (fraud_model) wspólna część Nadużyć v2 (versions/v2_if, v2_ae): macierz cech każdego
                               typu zdarzenia, osobny detektor na typ, priorytet = percentyl wśród zdarzeń uczących;
                               należy do v2, więc inna macierz to nowa wersja z własnym modułem
        graf/                  (fraud_model) graf powiązań kont z urządzeniami, kartami, telefonami i adresami
                               (NetworkX; krawędzie z 30 dni przed zdarzeniem, paczkomat 7 dni), katalog.yaml i zapis.py,
                               który zapisuje tabelę cechy_grafu (`PYTHONPATH=api poetry run python -m
                               api.ai.fraud_model.graf.zapis`)
        dane.py                (wady_model) Dataset PyTorch ze zdjęć z metadane_zdjec (320 × 320, normalizacja
                               ImageNet, bez augmentacji) i podział treningu: 15% walidacji warstwami klasa × linia,
                               ziarno 2026, zapisany w evals/podzial_walidacji.json (wspólna walidacja wszystkich wersji)
        kolor.py               (wady_model) normalizacja kolorów do karty szarości (każdy kanał R, G, B tak, żeby
                               kwadrat karty miał średnio 118; wynik uint8, przycięty do 255; `normalizuj_z_zapasem`:
                               karta = 59, bez przycinania jasnych płytek), CIELAB i ΔE*ab (docs/c3_skrot.md);
                               wersje mogą go używać, więc inna normalizacja to nowa funkcja
        maska.py               (wady_model) maska płytki OpenCV (największy czworokąt), taśma i strefa karty
                               (docs/c3_skrot.md, S3); używają jej evals/c3_*.py i versions/v2_augmentacja
        wczytanie.py           (wady_model) model dowolnej wersji, ziarna i rundy douczania jako `ModelWad` z base.py
                               (dla pętli active learningu, która ocenia pulę modelem poprzedniej rundy)
        versions/v1_transfer/  (wady_model) EfficientNet-B0 z timm: model.py (kontrakt base.py, wagi
                               artefakty/model.safetensors) i trening.py (5 epok głowicy + 15 epok całej sieci;
                               `--ziarno 1` zapisuje model do sprawdzianu stabilności w artefakty/ziarno_1/)
        versions/v1_linear_probe/  (wady_model) sama głowica na zamrożonej sieci: faza głowicy v1_transfer jako osobny
                               model (trening.py woła `ucz` z v1_transfer z `epoki_calosci=0`)
        versions/v2_augmentacja/  (wady_model) schemat uczenia v1 na zdjęciach po `normalizuj_z_zapasem`, z augmentacją
                               Albumentations (augmentacja.py: losowa taśma przez maskę płytki, temperatura barwowa
                               i jasność poza odchylka_odcienia, odbicie lewo-prawo, perspektywa ±5°, szum) i
                               próbkowaniem z linią 1 w 50% każdej klasy; ocena: evals/c3_v2_augmentacja.py
                               (docs/c3_v2_augmentacja.md); `trening.Konfiguracja` włącza i wyłącza elementy
        versions/v2_ablacja_1_normalizacja/, v2_ablacja_2_tlo/, v2_ablacja_3_barwa/, v2_ablacja_4_balans/
                               (wady_model) warianty ablacji v2: kolejne elementy v2 dokładane po jednym (uczenie
                               `ucz` z v2 z inną `Konfiguracja`, ziarno 0 i `artefakty/ziarno_1/`); ocena na test_B:
                               evals/c3_ablacja.py (docs/c3_skrot.md, ablacja)
        versions/v3_aktywne_uczenie/, v3_kontrola_losowa/
                               (wady_model) v2 douczona w 3 rundach active learningu (wybór po entropii) i wersja
                               kontrolna (wybór losowy); model.py = model v2, trening.py (wspólny, w v3_aktywne_uczenie):
                               runda r startuje od modelu rundy r − 1 (runda 1: v2 z tym samym ziarnem), 3 epoki całej
                               sieci na części uczącej i ocenionych zdjęciach puli; artefakty/[ziarno_1/]runda_<r>/;
                               ocena: evals/c3_aktywne_uczenie.py (docs/c3_aktywne_uczenie.md)
        versions/v3_al/        (wady_model) v3 (`v3_aktywne_uczenie`, to samo ziarno) z 7. klasą `naklucie_szkliwa`
                               (kandydat z `base.NOWE_KLASY`, czeka na zatwierdzenie Grzegorza Lisa; `Model.klasy` ma 7
                               klas, nowa na końcu): trening.py (kandydaci = `inna_wada` z linii 3 od 2026-08-01, 25%
                               partii do walidacji, stare klasy bez partii test_B i test_nowa, 3 epoki głowicy + 3 całej
                               sieci); ocena: evals/c3_nowa_wada.py (docs/c3_nowa_wada.md, protokół nowej klasy)
        versions/v4_onnx/      (wady_model) v3_al (ziarno 0) w ONNX dla stacji przy linii: eksport.py (fp32 eksporterem
                               dynamo i statyczna kwantyzacja int8 w ONNX Runtime, kalibracja 100 + 100 zdjęć części
                               uczącej z obu oświetleń), model.py (przygotowanie zdjęcia w numpy przed modelem, bez
                               PyTorch; `WYBRANY` = wariant na linię: fp32, bo int8 traci na walidacji 36 pp;
                               `wczytaj(z_gradcam=True)`: mapa cech bn2 jako drugie wyjście i Grad-CAM bez gradientów);
                               artefakty/model_fp32.onnx i model_int8.onnx; ocena: evals/c3_edge.py (docs/c3_edge.md:
                               rozmiar, czas na zdjęcie przy 4 wątkach, jakość; `porownanie.py`: v4_onnx i v4_onnx_int8)
        evals/porownanie.py    (wady_model) ocena wersji na zbiorach testowych, raz na wersję (`--zbior test_A`;
                               `--wersja` ogranicza ocenę do wskazanej wersji; próba kodu na walidacji: `--proba`),
                               wyniki w wyniki_porownanie.json, przewidywania w
                               evals/predykcje/, tabela evals/porownanie.md (accuracy, macro-F1, recall wad krytycznych,
                               odsetek do kontrolera); klucz `<wersja>_ziarno_1` to drugi przebieg wersji
                               (`artefakty/ziarno_1/`), oceniany jak osobna wersja; klasy przewidywań z `model.klasy`;
                               macro-F1 zawsze na sześciu `KLASY`, nowe klasy w `nowe_klasy`; test_nowa (nakłucia):
                               T1 i T2 „nie dotyczy”, nową klasę ocenia evals/c3_nowa_wada.py
        zero_shot/             (detektor_dok) liczenie palet i kartonów bez trenowania (docs/c4_zero_shot.md):
                               liczenie_vlm.py wysyła każdą klatkę klatki_v1 do modelu wizyjno-językowego (adapter
                               llm/openai_json.py), wznawialnie, odpowiedzi w wyniki/<wersja>/przebieg_<n>.jsonl, model
                               i polecenie w wyniki/<wersja>/konfiguracja.json (inne polecenie = nowa wersja); ocena.py:
                               MAE w przedziałach gęstości wobec liczby_obiektow, czas, tokeny, koszt z cennik.yaml (ceny
                               wpisuje człowiek ze źródłem), wykres docs/img/c4_zero_shot_blad.png
        prelabel/              (detektor_dok) szkic ramek dla zespołu anotacji, nie wersja licznika (docs/c4_prelabel.md):
                               szkic.py liczy Grounding DINO (transformers, wagi przypięte rewizją, MPS albo CPU) na 400
                               klatkach klatki_anotacja (trening i walidacja, lista docs/c4_prelabel_lista.txt) i zapisuje
                               YOLO w data_work/prelabel/; ocena.py porównuje z labels_zespol (ocena.json, tabele.md obok)
        anotacje_v2.py         (detektor_dok) ramki zespołu według instrukcji anotacji v2 (docs/c4_anotacje_v2.md): usuwa
                               z klatek anotatora B kartony z ≥ 50% pola w ramce palety (wiersze YOLO przepisane bez
                               zmian), wszystkie części z podzial_grupowy (test bez oglądania, jawny parametr adaptera)
                               i zapisuje zbiór YOLO w data_work/labels_v2/; sprawdziany: evals/c4_anotacje_v2.py
        zbiory_yolo.py         (detektor_dok) trzy zbiory YOLO w data_work/yolo/zbiory/ (docs/c4_detektor_v2.md):
                               a_zespol_grupowy (ramki zespołu, podział po nagraniu), b_v2_losowy (ramki v2, losowo po
                               klatkach 420/90/90, ziarno 2026; celowo zły podział), c_v2_grupowy (ramki v2, po nagraniu);
                               dowiązania do klatek z data/, etykiety skopiowane, dataset.yaml, podzial.csv
        yolo_v2.py             (detektor_dok) wspólna część Liczenia palet v2: Ultralytics z ustawieniami w
                               data_work/ultralytics/ (bez sync i wbudowanego MLflow), uczenie YOLO26n (yolo26n.pt, COCO,
                               640 px, 100 epok, partia 16, ziarno 0, MPS), artefakty i `DetektorYolo` (kontrakt base.py)
        versions/v2a_zespol/, v2b_losowy/, v2c_grupowy/
                               (detektor_dok) YOLO26n na zbiorach a, b, c: model.py (`wczytaj()`), trening.py
                               (`--ziarno 1`: drugi przebieg w artefakty/ziarno_1/); artefakty/best.pt, results.csv,
                               args.yaml; v2b tylko do pokazania przecieku, nie wdrażać
        versions/v2d_augmentacja/  (detektor_dok) v2c (zbiór c, ten sam przepis) z augmentacją oświetlenia Albumentations
                               (augmentacja.py: jasność i kontrast, gamma, cienie, prześwietlenie, `OdbiciePosadzki`
                               dla mokrej posadzki; obok domyślnego zestawu Ultralytics); docs/c4_detektor_v2d.md
        versions/v4_onnx/      (detektor_dok) v2c w ONNX dla modułu przy doku (docs/c4_edge.md): eksport.py (Ultralytics,
                               wejście stałe 1 × 3 × 384 × 640, bez NMS w grafie; `--tensorrt`: FP16 na GPU NVIDIA,
                               nieuruchomione), model.py (`DetektorOnnx`, kontrakt base.py bez PyTorch: dopełnienie
                               klatki i NMS w numpy jak w Ultralytics, ONNX Runtime na CPU, `wczytaj(watki=4)`);
                               artefakty/model.onnx
        evals/porownanie.py    (detektor_dok) ocena wersji na test_grupowy_v2, test_grupowy_zespol i test_losowy_v2
                               walidatorem Ultralytics z zachowaniem wyników zdjęć (bootstrap po nagraniach, sprawdziany
                               D1-D5); wyniki_porownanie.json i porownanie.md obok; zapis_mlflow.py: eksperyment
                               detektor_dok; c4_detektor_v2.py: rysunki i tabela uczenia do docs/c4_detektor_v2.md;
                               test_noc tylko przez `wideo.prawda_test_noc_do_oceny_koncowej(ocena_koncowa=True)`
        evals/c4_progi.py      (detektor_dok) progi pewności klas i tryb NMS (IoU 0,3-0,9 albo bez NMS) wybrane na
                               walidacji pod błąd liczby obiektów na klatkę (nie pod mAP), sprawdziany P1-P4 na teście;
                               zapisuje sekcję `progi_detektora` w contexts_boundaries/doki_bc/zalozenia.yaml
        evals/c4_liczenie.py   (detektor_dok) naiwne liczniki z v2c bez śledzenia (suma ramek ze wszystkich klatek,
                               maksimum na klatce, średnia na klatkę) na 40 klipach walidacyjnych wobec liczenia
                               ręcznego i dokumentu WMS, sprawdziany L1-L4 (docs/c4_liczenie.md); ramki z każdej klatki
                               w data_work/liczenie/
        evals/c4_licznik.py    (detektor_dok) licznik doki_bc/licznik.py (v3a, v3b) na 40 klipach walidacyjnych z ramek
                               data_work/liczenie/, sprawdziany T0-T5, nagrania pokazowe docs/video/c4_licznik_*.mp4
        evals/c4_licznik_v3.py (detektor_dok) Liczenie palet v3 strojone: siatka ByteTracka i długości toru na 40 klipach
                               walidacyjnych (sekcja `licznik_v3` w doki_bc/zalozenia.yaml), ocena końcowa raz na 160
                               klipach testowych (wszystkie liczniki, dzień/noc, wpis magazyniera; S1-S7; blokada
                               drugiego otwarcia klipy_test_gt), przyczyny błędów i ilustracje docs/img/c4_licznik_v3_*.jpg
        evals/c4_edge.py       (detektor_dok) moduł przy doku: FPS całej ścieżki (dekodowanie + v4_onnx + ByteTrack +
                               linia) na CPU z 4 wątkami, 1-2-4 wątki, 2 doki naraz, PyTorch na CPU jako linia bazowa,
                               detekcja co 2. klatkę i błąd liczenia na 40 klipach walidacyjnych, wierność eksportu
                               (E1-E9); czasy klatek i ramki ONNX w data_work/edge/
        evals/c4_dok_serwis.py (detektor_dok) ocena serwisu edge/dok/ przez HTTP: 40 operacji walidacyjnych po 2 naraz,
                               dwa strumienie na żywo (ffmpeg HTTP), synchronizacja do liczenia_dok, reguła niezgodności
                               wobec liczenia ręcznego (walidacja i zapisane przewidywania testu), K1-K7
                               (docs/c4_dok_serwis.md)
        evals/c4_wms.py        (detektor_dok) skutek modułu dla WMS (docs/c4_wms.md): 200 operacji przez serwis, potem
                               liczenie ręczne (walidacja i test; test otwarty drugi raz za zgodą prowadzącego, pomiar
                               skutku, bez strojenia) wobec dokumentu i wpisu magazyniera, W1-W7; efekt w PLN z sekcji
                               `efekt_wms` w doki_bc/zalozenia.yaml i wms_spory
    data_platform/             budowa glazurex.duckdb z data/ (budowa_bazy.py), wspólne zapytania i kontrole danych
    adapters/                  połączenia ze światem: baza DuckDB (db/polaczenie.py), MLflow (mlflow/sledzenie.py),
                               kamera (kamera/strumien.py: obraz z rtsp:// albo pliku MP4 klatka po klatce, tempo
                               nagrania na życzenie), WMS (pliki/wms.py: operacja z wms_operacje i spory z wms_spory,
                               tylko odczyt; GLAZUREX_WMS_OPERACJE), moduły przy dokach (dok/klient.py: GLAZUREX_MODULY_DOKOW,
                               GLAZUREX_DOK_TOKEN),
                               LLM (llm/openai_json.py: OpenAI przez endpoint UE, klucz z .env; tekst albo tekst
                               z obrazem JPEG, `wiadomosc_z_obrazem`), Mailo
                               (mailo/lista_segmentow.py: CSV importu list), strumień (strumien/kafka.py: Redpanda przez
                               API Kafki, GLAZUREX_KAFKA; strumien/redis_cechy.py: Redis z cechami, GLAZUREX_REDIS),
                               pliki (pliki/zdjecia.py: zdjęcia płytek z data/obrazy/, tylko odczyt; pliki/wideo.py:
                               klipy i klatki z data/wideo/, tylko odczyt (`klatki_klipu`: co N-tą klatkę, pominięte jako
                               `None`, liczba wątków dekodera), nie otwiera klipy_test_gt (wyjątek: jawne
                               `prawda_klipow_test_do_oceny_koncowej(ocena_koncowa=True)`) ani anotacji test_noc; `coco_zespolu` zwraca ramki zespołu bez części `test` klatki_anotacja, chyba
                               że jawnie `przenosze_test_do_nowej_instrukcji=True`),
                               Label Studio
                               (label_studio/klient.py: REST przez urllib, GLAZUREX_LABEL_STUDIO, token LABEL_STUDIO_TOKEN
                               z .env), stacje na sortowni (sortownia/klient.py: /health i /sync/* stacji,
                               GLAZUREX_STACJE_SORTOWNI, GLAZUREX_SORTOWNIA_TOKEN), API modeli, systemy firmy
    main.py                    API FastAPI (`pypyr start_api`, port 8101): endpointy, np. GET /segment/{id_czlonka},
                               POST /score (decyzja o zdarzeniu ryzyka), GET /kolejka i POST /kolejka/{id}/decyzja
                               (kolejka analityka), GET /kontroler/plytki, POST /kontroler/plytki/{stacja}/{id}/korekta
                               i GET /jakosc/raport (sortownia), GET /doki, GET /doki/{id}, GET /doki/operacje/{nr}/
                               podglad, POST /doki/operacje/{nr}/korekta (ekran przy doku), GET /spory, /spory/{nr},
                               /spory/{nr}/kolaz (spory), i funkcje Inngest pod /api/inngest
    inngest_app.py             funkcje Inngest (zadania w tle); serwuje je main.py, serwer Inngest woła
                               app:8101/api/inngest; segmenty co miesiąc, kolejka analityka codziennie o 00:30,
                               raport dojrzałości etykiet o 06:00, retrening nadużyć 1. dnia miesiąca o 03:00,
                               synchronizacja stacji na sortowni i kolejki Label Studio co 5 minut, liczeń z modułów
                               przy dokach co 5 minut
  tests/                       testy pytest (`pypyr test`); `from api.…` działa dzięki `pythonpath` w pyproject.toml
edge/                          kod przy urządzeniach, poza API
  sortownia/                   stacja wizyjna na sortowni                     → model ai/wady_model
                               serwis FastAPI (`python -m edge.sortownia`, port 8104; Docker: Dockerfile, compose.yaml,
                               README.md): POST /inspect (zdjęcie → klasa, pewność, decyzja przepuść / do kontrolera
                               z progiem z jakosc_bc/zalozenia.yaml, Grad-CAM PNG tylko dla płytek do kontrolera; model
                               versions/v4_onnx z Grad-CAM bez gradientów); działa bez sieci: wyniki w SQLite, zdjęcia
                               do kontrolera w katalogu (magazyn.py; poza Dockerem w sortownia/dane/, poza gitem),
                               /sync/* dla serwera; pomiar.py mierzy czas odpowiedzi (docs/c3_sortownia.md)
  dok/                         moduł przy doku (kamera nad dokiem)            → model ai/detektor_dok
                               serwis FastAPI (`python -m edge.dok`, port 8105; README.md): POST /operacje (plik MP4
                               albo rtsp:// i numer operacji; dane z lokalnej kopii WMS, linia z żądania, klipu albo
                               pliku linii doków) liczy na żywo (operacja.py: v4_onnx, licznik v3b strojony), przy
                               każdym przekroczeniu linii zapisuje klatkę dowodową (dowody.py), po zamknięciu kolaż,
                               SHA-256 i porównanie z dokumentem (niezgodność od progu z doki_bc/zalozenia.yaml);
                               POST /count (klatka albo klip); GET /operacje/{nr}/podglad (klatka z ramkami dla ekranu
                               przy doku), POST /operacje/{nr}/korekta (korekta magazyniera po zakończeniu z paczką do
                               dogrywania: korekty.py); działa bez sieci: SQLite i pliki w magazyn.py (edge/dok/dane/,
                               poza gitem), /sync/* dla serwera (liczenia, korekty, paczki); bez Dockera
ui/                            panel Next.js (pnpm, `ui/package.json`, port 3100); dane tylko z API
  app/segmenty/                ekran kart segmentów; app/lista/[kod]/ pobiera listę do Mailo przez API
  app/kolejka/                 kolejka analityka ryzyka (100 zgłoszeń dnia, bez p i oznaczenia eksploracji);
                               app/kolejka/decyzja/ przekazuje decyzję analityka do API
  app/kontroler/               ekran kontrolera sortowni: duże zdjęcie z mapą uwagi, werdykt i pewność modelu, przyciski
                               decyzji (korekta/ zapisuje kliknięcie, zdjecie/ przekazuje zdjęcia z API)
  app/jakosc/                  raport dla kierownika jakości i brygadzistki prostym językiem
  app/dok/                     ekran przy doku dla magazyniera (EkranDoku.tsx, lib/doki.ts): wybór doku, obraz na żywo
                               z ramkami i numerami, duże liczby palet i kartonów, dokument obok, czerwony alert przy
                               różnicy od progu, „Koryguj” (liczba, powód, numer); stan/, podglad/, korekta/ przekazują
                               dane z API i do API (docs/c4_ekran_doku.md)
  app/spory/                   spory z przewoźnikami dla kierownika centrum dystrybucyjnego (WidokSporu.tsx): lista,
                               widok operacji z kolażem do pobrania (kolaz/), SHA-256 i tekstem dla przewoźnika
  components/  lib/  tests/    komponenty, typy odpowiedzi API i formatowanie po polsku, testy vitest
dev/                           pipeline'y pypyr (install, format, lint, test, precommit, start_mlflow, start_api,
                               start_strumien, stop_strumien, start_label_studio, stop_label_studio)
  mlflow/                      baza przebiegów i artefakty MLflow (`pypyr start_mlflow`); lokalnie, poza gitem
  strumien/compose.yaml        Redpanda (localhost:19092) i Redis (localhost:16379) w Docker Compose
                               (`pypyr start_strumien`); bez trwałych wolumenów
  obciazenie/locustfile.py     locust dla POST /score; obciazenie/dane/ (zapytania i czasy) lokalnie, poza gitem
  label_studio/compose.yaml    Label Studio 1.23.0 (localhost:8103) w Docker Compose (`pypyr start_label_studio`);
                               zdjęcia puli i sortownia_zdjecia/ podpięte tylko do odczytu; baza Label Studio
                               w label_studio/dane/, poza gitem
docs/                          raporty (zasada 5)
  img/                         wykresy do raportów (np. mapa segmentów w HTML z Plotly)
  video/                       nagrania do raportów (MP4 H.264 w Git LFS, np. licznik przy doku: c4_licznik_<klip>.mp4)
evals/porownanie.md            porównanie wszystkich wersji wszystkich modeli (zasada 4)
data/                          dane kursowe, tylko do odczytu (zasada 1)
data_work/                     robocze wyniki na danych, poza data/ i poza gitem, odtwarzane kodem; prelabel/: szkic
                               ramek YOLO Grounding DINO dla zespołu anotacji (labels/, ramki.csv, czasy.csv, podglad/);
                               labels_v2/: zbiór YOLO według instrukcji v2 (images/<część>/ to dowiązania do klatek
                               z data/, labels/<część>/, dataset.yaml bez `path`, zespol_coco_v2.json, zmiany.csv);
                               yolo/zbiory/: zbiory a, b, c i test_noc (tylko ocena) detektora (zbiory_yolo.py);
                               ultralytics/: ustawienia
                               Ultralytics (YOLO_CONFIG_DIR), wagi startowe, przebiegi uczenia, wyniki zdjęć z oceny;
                               liczenie/: ramki detektora z każdej klatki 200 klipów (c4_liczenie.ramki_klipu);
                               licznik_v3/: logi i nagrania licznika dla ilustracji (c4_licznik_v3.py);
                               edge/: czasy każdej klatki i ramki detektora ONNX z pomiaru modułu przy doku (c4_edge.py);
                               dok_serwis/: dane modułu `dok-symulacja` i logi z oceny serwisu (c4_dok_serwis.py);
                               wms/: dane modułu `dok-wms` (200 operacji) i logi (c4_wms.py); ekran/: próba ekranu
                               przy doku (dane modułu, baza korekt, zrzuty ekranu)
eksport/mailo/                 listy segmentów dla Mailo (segmenty_RRRR-MM.csv); lokalnie, poza gitem
glazurex.duckdb                tabela na każdy Parquet z data/ (schematy main i zamkniete) i tabele pochodne (np. cechy,
                               cechy_zdarzen, cechy_grafu, segmenty_historia, liczenia_dok i liczenia_dok_przekroczenia
                               z modułów przy dokach); budowana lokalnie, poza gitem; budowa od zera usuwa tabele pochodne
doki_dowody/                   kolaże i klatki dowodowe zabrane z modułów przy dokach (<moduł>/<id liczenia>/); poza
                               gitem (GLAZUREX_DOKI_DOWODY)
doki_operacje.duckdb           dane pracy ludzi przy dokach: korekty magazynierów (korekty_dok), widok
                               kolejka_dogrywania_dok i eksport_dogrywania; poza gitem, budowa glazurex.duckdb go nie
                               rusza (`polacz_doki`, inny plik: GLAZUREX_DOKI_OPERACJE)
doki_dogrywanie/               paczki do dogrywania z modułów (<moduł>/<id korekty>/) i eksporty do anotacji
                               (eksport/<znacznik>/: images, labels YOLO, manifest.csv); poza gitem (GLAZUREX_DOKI_DOGRYWANIE)
ryzyko_operacje.duckdb         dane pracy zespołu ryzyka, których nie da się odtworzyć z data/: kolejka_analityka,
                               decyzje_analitykow (etykiety do retreningu), dojrzalosc_*; poza gitem, budowa
                               glazurex.duckdb go nie rusza (`polacz_operacje`, inny plik: GLAZUREX_OPERACJE)
jakosc_operacje.duckdb         dane pracy działu jakości: oceny puli w rundach active learningu (al_oceny_puli), zdjęcia
                               wysłane do Label Studio (al_wybrane), oceny odczytane z Label Studio (al_anotacje) i
                               douczanie (al_rundy); wyniki stacji na sortowni zabrane przez serwer (sortownia_wyniki)
                               i ich zadania Label Studio (sortownia_zadania_ls), kliknięcia kontrolerów
                               (korekty_kontrolera, widok kolejka_dogrywania); poza gitem (`polacz_jakosc`, inny plik:
                               GLAZUREX_JAKOSC_OPERACJE)
sortownia_zdjecia/             zdjęcia płytek do kontrolera zabrane ze stacji na sortowni (<stacja>/<id>.jpg); Label
                               Studio widzi je tylko do odczytu; poza gitem (GLAZUREX_SORTOWNIA_ZDJECIA)
```

- Kontekst zależy od kontraktu `ai/<model>/base.py`, a nie od konkretnej wersji. Wersję wybiera `current.yaml`,
  więc awans i wycofanie wersji to zmiana jednej linii.
- Do bazy i plików kontekst i model sięgają przez `adapters/` i `data_platform/`, a nie bezpośrednio.
- Nowa wersja modelu to nowy katalog w `versions/`. Starej wersji nie nadpisujesz, bo jej wiersz
  w `evals/porownanie.md` musi dać się odtworzyć.
- Gdy dodajesz, przenosisz albo usuwasz folder, poprawiasz tę mapę.

## Zasady

### 1. `data/` jest tylko do odczytu

- W `data/` niczego nie zapisujesz, nie zmieniasz, nie przenosisz ani nie usuwasz. Dotyczy to też plików tymczasowych,
  cache, konwersji i wyciętych klatek.
- Bazę `glazurex.duckdb`, modele, klatki, wyniki i raporty zapisujesz poza `data/`.
- Zbiorów testowych nie używasz do strojenia. `wideo/klipy_test_gt.parquet` otwierasz jeden raz, do oceny końcowej.
  Tak samo traktujesz zdjęcia `test_A`, `test_B` i `test_nowa` oraz klatki `wideo/test_noc`: służą tylko do oceny
  wersji, którą wpisujesz do `evals/porownanie.md`. Do strojenia wydzielasz walidację ze zbioru treningowego.
- `symulacja_anotatora/oceny_haliny_pula.parquet` czytasz tylko dla zdjęć wybranych w bieżącej rundzie active
  learningu (filtr po `id_zdjecia` w samym zapytaniu), nigdy w całości.
- W `glazurex.duckdb` oba te pliki leżą w schemacie `zamkniete` (`zamkniete.klipy_test_gt`,
  `zamkniete.oceny_haliny_pula`). Sięgasz do nich tylko w sytuacjach opisanych wyżej. Liczenie wierszy jest dozwolone,
  oglądanie wartości nie.

### 2. Liczby tylko z zapytań do danych

- Każda liczba w raporcie, tabeli, wykresie, `evals/porownanie.md` i odpowiedzi pochodzi z zapytania SQL albo kodu
  uruchomionego na danych. To zapytanie leży obok liczby: w raporcie albo w repozytorium.
- Nie podajesz liczb z pamięci, z szacunku ani przepisanych z README i dokumentów bez sprawdzenia. Liczby z dokumentów
  firmowych (progi RULES-22, tempo 25 płytek na minutę, 12 person) cytujesz jako deklarację dokumentu. Jeśli wniosek
  na nich stoi, najpierw sprawdzasz je w danych.
- Jedyny wyjątek to wartości od właścicieli w `contexts_boundaries/<kontekst>_bc/zalozenia.yaml`, np. koszt
  przeoczonego nadużycia albo minuty pracy analityka. Każda wartość ma tam podane, kto ją dał i kiedy. Tych wartości
  nie wymyślasz: gdy brakuje potrzebnej, zadajesz pytanie właścicielowi, a w raporcie piszesz, że jej nie ma.
- Jeśli czegoś nie da się policzyć, piszesz „nie policzono” i dlaczego, zamiast wstawiać przybliżenie.
- Po zmianie kodu albo danych przeliczasz liczby od nowa, a nie kopiujesz ich ze starszego raportu.

### 3. Każdy wynik ma sprawdzian, który mógłby go obalić

- Zanim uruchomisz sprawdzian, zapisz hipotezę, sam sprawdzian i próg obalenia, czyli wynik, przy którym wniosek upada.
- Przykłady sprawdzianów: ocena na późniejszym okresie niż trening (podział czasowy); porównanie z prostą linią bazową
  (RULES-22, liczba z dokumentu WMS, najczęstsza klasa, losowy podział); permutacja etykiet albo losowe segmenty;
  stabilność przy innym ziarnie i na podpróbie; niezależne źródło (reklamacje kontra MES, nagranie kontra WMS,
  decyzje analityków kontra etykiety).
- Sprawdzian w raporcie kończy się werdyktem „nie obalił” albo „obalił”. Obalony wynik też zostaje w raporcie
  i w `evals/porownanie.md`.
- Wynik bez sprawdzianu podpisujesz „niesprawdzony” i nie podajesz go jako wniosku.

### 4. Każda wersja trafia do `evals/porownanie.md`

- Każda oceniona wersja (model, zestaw reguł, segmentacja, prompt, próg) dostaje w tabeli nowy wiersz. Wpisujesz też
  wersje gorsze i porzucone. Starych wierszy nie zmieniasz ani nie usuwasz.
- Wersje nazywasz `<Produkt> vN`, np. `Segmentacja v1`, `Nadużycia v2`.
- Każdą wersję segmentacji logujemy w MLflow, w eksperymencie `segmentacja`, pod nazwą folderu z `versions/`
  (np. `v1_rfm_log`). Przy działającym serwerze (`poetry run pypyr start_mlflow`) uruchamiasz
  `PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.zapis_mlflow --wersja <folder>`. Nowa wersja
  potrzebuje własnej funkcji w `WERSJE` w tym pliku. Liczby w MLflow pochodzą z plików wyników oceny
  (`ai/segmentacja/evals/wyniki_*.json`), czyli tych samych co w raporcie i w `evals/porownanie.md`.
- Każdą wersję nadużyć oceniasz w `api/api/ai/fraud_model/evals/porownanie.py` (okres testowy Q1 2026, 100 zdarzeń
  dziennie do przeglądu; generuje `porownanie.md` obok) i logujesz w MLflow, w eksperymencie `fraud`, pod nazwą
  folderu z `versions/` (np. `v0_reguly`): `PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow
  --wersja <folder>`. Nowa wersja potrzebuje wpisu w `WERSJE` w obu plikach.
- Każdą wersję wad płytek oceniasz najpierw na wspólnej walidacji (`ai/wady_model/evals/podzial_walidacji.json`),
  a na zbiorze testowym tylko przez `api/api/ai/wady_model/evals/porownanie.py --zbior <zbiór>` (każda wersja raz;
  generuje `porownanie.md` obok), i logujesz w MLflow, w eksperymencie `wady`, pod nazwą folderu z `versions/`:
  `PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja <folder>`. Nowa wersja potrzebuje
  wpisu w `WERSJE` w obu plikach.
- Każdą wersję detektora przy doku oceniasz w `api/api/ai/detektor_dok/evals/porownanie.py` (zbiory oceny z części
  `test` podziału grupowego; generuje `porownanie.md` obok) i logujesz w MLflow, w eksperymencie `detektor_dok`, pod
  nazwą folderu z `versions/`: `PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja
  <folder>`. Nowa wersja potrzebuje wpisu w `OCENY` i `WERSJE` w tych plikach.
- Wersje porównujesz tylko na tym samym zbiorze oceny i tą samą metryką. Zmiana zbioru oceny oznacza nową linię bazową
  w osobnym wierszu.
- Kolumny tabeli:

| Data | Produkt | Wersja | Co się zmieniło | Zbiór oceny | Metryka | Wynik | Linia bazowa | Sprawdzian: werdykt | Decyzja | Raport i kod |
|---|---|---|---|---|---|---|---|---|---|---|

### 5. Raporty w `docs/`

- Raport to plik Markdown w `docs/`, nazwa małymi literami z podkreśleniami, np. `docs/pierwsze_zapytanie.md`.
- Kolejność sekcji:
  1. **Wnioski**: 3-5 zdań na samym początku. Co wyszło, jaki sprawdzian przeszło i co z tego wynika dla Glazurexu.
  2. **Tabele**: liczby, a w nich tabela sprawdzianów (hipoteza, sprawdzian, próg obalenia, werdykt).
  3. **SQL i kod**: zapytania i kod, które odtwarzają każdą liczbę z raportu, w kolejności tabel.
- Pod tytułem: data raportu, wersja i stan danych (eksport z 2026-09-30).
- Piszesz prosto, dla kierownika z Glazurexu, nie dla programisty.

### 6. Odpowiedź

Odpowiedź kończysz listą zmienionych plików i pytaniami do użytkownika. Decyzje podjęte bez niego wypisujesz razem
z uzasadnieniem.

## Pułapki w danych: sprawdź, zanim użyjesz kolumny

- **Czas.** Kolumny `data_czas` zapisano w czasie lokalnym Europe/Warsaw. Wyjątek: `ryzyko_zdarzenia.data_czas_utc` jest
  w UTC, a warunki RULES-22 i analizy typu „piątek 18:00-24:00” liczy się w czasie lokalnym. Przeliczenie w DuckDB:
  `timezone('Europe/Warsaw', data_czas_utc AT TIME ZONE 'UTC')`. Najwcześniejsze zdarzenie ma 2023-12-31 23:10 UTC,
  czyli 2024-01-01 00:10 czasu lokalnego, więc filtr dat na surowym UTC gubi zdarzenia. Czas lokalny to zwykły czas
  z zegara, bez strefy. Zawiera nawet godzinę 02:00-02:59 z dni zmiany czasu na letni, której w Polsce nie ma; bramka
  zapisała takie zamówienia jako równe 01:00:00 UTC.
- **Stan na eksport** (2026-09-30 23:59). Dotyczy pól: `club_czlonkowie` (status, zgody, saldo punktów),
  `esklep_konta.status`, `esklep_zamowienia.status_zamowienia`, `wms_spory`. To wartości z dnia eksportu, nie z dnia
  zdarzenia, więc jako cecha do przewidywania przeszłości przemycają przyszłość. Spory z ostatnich dni mają
  `wynik = w_toku`, bez daty rozstrzygnięcia i bez noty. Zamówienia z ostatniego miesiąca przed eksportem mają status
  `wstrzymane` i mniej zwrotów, bo jeszcze trwały. Konta dziś usunięte albo zablokowane mają zrealizowane zamówienia
  z czasu, gdy były aktywne. Status `chargeback` ma każde nadużycie kartowe i żadne inne zamówienie, więc jako cecha
  daje fikcyjny zysk (docs/c2_przecieki.md; wersje `versions/*_przeciek_*` są tylko do porównania, nie wdrażać).
- **Etykiety nadużyć są niepełne i wybiórcze.** `ryzyko_etykiety` ma tylko etykiety, które dotarły do dnia eksportu,
  więc brak etykiety nie znaczy, że zdarzenie było uczciwe, zwłaszcza w ostatnich tygodniach. `decyzja_analityka` to
  także etykieta, ale analitycy przeglądają tylko zdarzenia z `decyzja_regul = 'kolejka'`. Zdarzeń zablokowanych
  ani przepuszczonych przez reguły nikt nie ocenia, a część kolejki przechodzi bez przeglądu (alerty nieprzejrzane
  w 24 h przechodzą automatycznie). Brak decyzji zapisano jako tekst `brak`, a nie null, więc
  `count(decyzja_analityka)` liczy wszystkie zdarzenia. Etykietą jest też `status_zamowienia = 'chargeback'`, ale
  dociera z opóźnieniem: w lipcu i sierpniu 2026 dotyczy 0,015% zamówień, wcześniej 0,038-0,045%. Opóźnienie zależy
  od typu nadużycia (połowa etykiet BLIK po 6 dniach, rat po 74; po 183 dniach żadna), więc obserwowana stopa
  ostatnich miesięcy przed dniem odcięcia jest zaniżona (do eksportu doszło 27,8% etykiet z września 2026). Krzywe
  dojrzałości i korekta: `docs/c2_dojrzalosc.md`, kod `ai/fraud_model/evals/c2_dojrzalosc.py`.
- **Kwoty.** Wszystko w PLN. Sprzedaż i zamówienia mają kwotę netto i brutto (VAT 23%). `ryzyko_zdarzenia.kwota_pln` to
  kwota brutto (zamówienie, zwrot) albo wartość punktów: 1 pkt = 0,05 PLN, członek dostaje 1 pkt za 2 PLN netto zakupów.
- **Sprzedaż to tylko członkowie Club.** `sprzedaz_transakcje` obejmuje paragony z kartą Club i zamówienia e-sklepu
  członków, nie całą sprzedaż firmy. Kategoria w `sprzedaz_pozycje` pochodzi z kartoteki w dniu sprzedaży i może różnić
  się od dzisiejszej `erp_kartoteka.kategoria`.
- **Systemy zaczynają się w różnych dniach.** Pierwsze rekordy: sprzedaż 2023-01-01; punkty, płatności i ryzyko
  2024-01-01 (ryzyko w czasie lokalnym); partie 2025-01-01, pierwsza reklamacja 2025-01-20; pierwsza kampania Mailo
  2025-07-03; WMS 2025-10-01; wysyłki maili do członków tylko za Q3 2026 (2026-07-01 do 2026-09-28). Systemy porównujesz
  tylko na wspólnym okresie.
- **Daty ucięte i spoza okresu.** 13 375 kart (5,47%) ma `pierwsze_uzycie` równe dokładnie 2023-01-01 00:00:00, czyli
  początkowi danych, a nie prawdziwej dacie, więc wiek karty liczony z tej kolumny wychodzi za mały. Daty kartotekowe
  sięgają przed 2023: rejestracje w Club od 2008, konta e-sklepu i urządzenia od 2016, salony od 1999.
- **Persony z 2023** powstały na warsztacie z kilkunastoma klientami i ankiety, bez reguł przypisania. To hipoteza do
  sprawdzenia, a nie etykiety segmentów.
- **RULES-22** od 2022-03-14 działają bez zmian, a ich uzasadnienia opisują oszustwa z lutego i marca 2022.
- **Nowa wada na linii 3.** Od 2026-08-01 linia 3 ma szkliwo dostawcy SZ-3 (`erp_partie`) i nakłucie szkliwa (drobne
  ciemne punkty), którego nie ma w instrukcji wad: Halina odpowiada wtedy `inna_wada`, MES liczy je jako
  `odrzut_plama` (linia 3: 0,69% plam w lipcu, 0,94% w sierpniu), a test_nowa ma 30 takich zdjęć
  (`naklucie_szkliwa`). Kontrakt ma ją jako kandydata (`base.NOWE_KLASY`; docs/c3_nowa_wada.md).
- **Zdjęcia płytek.** Klasa jest tylko w `metadane_zdjec`, pula nie ma etykiet. W puli `strumien` rozróżnia zdjęcia
  losowe z taśmy od zdjęć z pojemnika „do decyzji”, a tych drugich nie wolno traktować jak próby losowej. Oceny Haliny
  mają pomyłki i wartości `nie_wiem` i `inna_wada`. W lewym dolnym rogu zdjęcia jest karta szarości 18% (wzorzec do
  oceny odcienia).
- **Wideo a WMS.** Klip (zwykle 30-120 s, tylko ruch w bramie) jest krótszy niż operacja w WMS. `palety_wpisane` wpisuje
  magazynier, a `palety_wg_dokumentu` pochodzi z dokumentu. Ani jedno, ani drugie nie mówi, co naprawdę przejechało;
  prawdę zawierają tylko `klipy_*_gt` (liczenie ręczne). Linia licząca jest w pikselach klipu 640 × 360, a klatki mają
  1280 × 720. Klatki do anotacji dzielisz według klipów (`podzial_grupowy`), nie według klatek.
- **Ramki zespołu (`labels_zespol`) nie są spójne.** Każde nagranie oznaczał jeden anotator (A albo B). B rysuje też
  kartony stojące na paletach (62,8% jego kartonów ma ≥ 50% pola w ramce palety), a A nigdy. Ręczne liczenie
  z nagrań i dokument WMS takich kartonów nie liczą (docs/c4_anotacje.md). Instrukcja v2 (karton na palecie bez ramki)
  jest zatwierdzona: do treningu bierzesz `data_work/labels_v2/` (`anotacje_v2.py`, docs/c4_anotacje_v2.md), a nie
  `labels_zespol`. Inne zasady v2 (ładunek na widłach, obiekty ucięte kadrem) czekają na ręczny przegląd.
- **Dane osobowe.** Nie ma ich: telefony, nazwiska i adresy ulic występują jako skróty SHA-256 z solą, karty jako skróty
  PAN. Nie próbuj ich odwracać.

## Środowisko

- Python 3.12 i Poetry (`.venv` w katalogu projektu). Biblioteki do danych: DuckDB, pandas, pyarrow, scikit-learn
  (wersje w `poetry.lock`). Kolejną bibliotekę dodajesz `poetry add <pakiet>` dopiero wtedy, gdy jest potrzebna.
- Detektor przy doku uczysz w Ultralytics (`ultralytics` 8.4, licencja AGPL-3.0; obok `opencv-python-headless`
  instaluje `opencv-python` w tej samej wersji). Importujesz go przez `api.ai.detektor_dok.yolo_v2`: ustawia
  `YOLO_CONFIG_DIR` na `data_work/ultralytics/ustawienia` i wyłącza synchronizację oraz wbudowany zapis do MLflow
  (bez tego założyłby bazę MLflow w bieżącym katalogu), a wagi i przebiegi trzyma w `data_work/ultralytics/`.
  Etykiet z `data/` nie podajesz Ultralytics wprost, bo zapisuje obok nich plik `.cache`.
- Śledzenie obiektów przy doku: ByteTrack z pakietu `trackers` (Roboflow, Apache-2.0, `ByteTrackTracker`), bo od
  `supervision` 0.32 nie ma go już w `supervision`; `supervision` (0.33) daje `sv.Detections` i rysowanie ramek, etykiet
  i śladów. Nagrania w `docs/video/` przekodowuje do H.264 systemowy `ffmpeg` (bez niego zostaje MPEG-4 z OpenCV,
  którego nie odtwarzają przeglądarki).
- Model wad dla stacji przy linii działa w ONNX Runtime (`onnxruntime`, eksport z PyTorch: `onnx` i `onnxscript`).
  Czas na zdjęcie mierzy `ai/wady_model/evals/c3_edge.py` na CPU tego komputera, a nie na stacji (docs/c3_edge.md).
  Detektor przy doku też (`ai/detektor_dok/versions/v4_onnx`, eksport przez Ultralytics bez `onnxslim`, bo
  Ultralytics doinstalowałby go poza Poetry); FPS całej ścieżki mierzy `ai/detektor_dok/evals/c4_edge.py`. Na tym
  komputerze nie ma GPU NVIDIA, więc TensorRT nie da się tu wyeksportować ani zmierzyć (docs/c4_edge.md).
- Stacja na sortowni (`edge/sortownia/`): lokalnie `PYTHONPATH=api poetry run python -m edge.sortownia`
  (http://localhost:8104/docs), w Dockerze i na mini-PC: `edge/sortownia/README.md`. Obraz ma własne
  `requirements.txt` (bez PyTorch). Synchronizację ze stacjami robi serwer (`GLAZUREX_STACJE_SORTOWNI`), ręcznie:
  `PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.synchronizacja_sortowni`.
- Moduł przy doku (`edge/dok/`): `PYTHONPATH=api poetry run python -m edge.dok` (http://localhost:8105/docs; zmienne
  w `edge/dok/ustawienia.py`, przykłady w `edge/dok/README.md`). Synchronizację z modułami robi serwer
  (`GLAZUREX_MODULY_DOKOW`), ręcznie: `PYTHONPATH=api poetry run python -m
  api.contexts_boundaries.doki_bc.synchronizacja_dokow`. Strumień na żywo bez kamery: `ffmpeg -re -i <klip>.mp4 -c copy
  -f mpegts -listen 1 http://127.0.0.1:8090/dok.ts` i `zrodlo` = ten adres (serwera RTSP tu nie ma).
- PyTorch i LightGBM nie mogą liczyć w jednym procesie: każda przynosi własne `libomp.dylib` i na macOS proces kończy
  się błędem pamięci (kod 139) w obu kolejnościach importu. Moduły, które ładują obie, rozdzielasz na osobne procesy
  (tak robią `ai/fraud_model/evals/porownanie.py` i `versions/v3_lgbm`; opis w `ai/fraud_model/__init__.py`).
- DuckDB uruchamiasz z `.venv` (`poetry run python`), a nie z systemowego `duckdb`: wersja w systemie może być inna
  niż w projekcie. W duckdb 2.x relacja (`con.sql(...)`) nie ma `fetchone()`, więc używasz
  `con.execute(...).fetchone()` albo `fetchall()`.
- Bazę budujesz od zera z katalogu głównego: `PYTHONPATH=api poetry run python -m api.data_platform.budowa_bazy`.
  Połączenie daje `api.adapters.db.polaczenie.polacz()`, domyślnie tylko do odczytu. Testy:
  `poetry run pytest api/tests`.
- Zadania pypyr: `poetry run pypyr format | lint | test | precommit`. Kod w `api/api`, testy w `api/tests` (zmienne
  w `pyproject.toml`). Black i isort, linia do 120 znaków.
- MLflow: `poetry run pypyr start_mlflow` uruchamia serwer z interfejsem na http://127.0.0.1:8102 (port 5000 na
  macOS zajmuje AirPlay). Dane trzyma w `dev/mlflow/` (baza SQLite i artefakty), poza gitem. Do MLflow sięgasz przez
  `api.adapters.mlflow.sledzenie`: ustawia adres serwera i wyłącza telemetrię, zanim zaimportuje bibliotekę. Bez
  tego MLflow 3 zakłada plik `./mlflow.db` w bieżącym katalogu.
- API i funkcje Inngest: `poetry run pypyr start_api` (uvicorn, port 8101, `api/api/main.py`; opis endpointów:
  http://localhost:8101/docs); panel Inngest z devcontainera: http://localhost:8688. SDK potrzebuje `INNGEST_DEV` (ustawia je `.devcontainer/compose.yaml`),
  bez niej szuka chmury Inngest i klucza podpisu. Przeliczenie segmentów ręcznie, bez Inngest:
  `PYTHONPATH=api poetry run python -m api.contexts_boundaries.marketing_bc.przeliczenie_miesieczne --miesiac RRRR-MM`.
- Panel (`ui/`, Node ≥ 20.19, pnpm): `pnpm --dir ui install`, potem `pnpm --dir ui dev` (http://localhost:3100,
  karty segmentów pod /segmenty, kolejka analityka pod /kolejka, ekran kontrolera pod /kontroler, raport jakości pod
  /jakosc, ekran przy doku pod /dok, spory pod /spory; ekran przy doku potrzebuje API z `GLAZUREX_MODULY_DOKOW`)
  albo `build` i `start`; testy `pnpm --dir ui test`, typy `pnpm --dir ui typecheck`.
  Panel bierze dane z API (`GLAZUREX_API_URL`, domyślnie http://127.0.0.1:8101), więc najpierw `pypyr start_api`.
- Strumień zdarzeń ryzyka: `poetry run pypyr start_strumien` stawia Redpandę (API Kafki, localhost:19092) i Redis
  (localhost:16379); porty hosta nie są domyślne, bo 6379 zajmują usługi innych projektów. Odtworzenie Q1 2026 i
  porównanie cech: `PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.odtworzenie
  --tempo 20000` (rozruch stanu z glazurex.duckdb ok. 2 min; usuwa wcześniejsze klucze `ryzyko:*` w Redis). Testy
  strumienia używają fakeredis, bez Dockera.
- Kolejka analityka, retrening i raport dojrzałości ręcznie, bez Inngest (z katalogu głównego):
  `PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.kolejka --dzien RRRR-MM-DD` (dzień z kolejką
  zostaje; kolejki z decyzjami analityków nie podmienia nawet `--nadpisz`), `...ryzyko_bc.retrening --miesiac RRRR-MM`,
  `...ryzyko_bc.dojrzalosc`. Ekran: `pnpm --dir ui dev`, potem http://localhost:3100/kolejka. Do próby ekranu ustaw
  `GLAZUREX_OPERACJE` na kopię `ryzyko_operacje.duckdb`, żeby próbne decyzje nie trafiły do etykiet.
- POST /score potrzebuje Redis ze stanem cech (strumień albo rozruch) i przy starcie API wczytuje aktywny model
  nadużyć i parametry decyzji z glazurex.duckdb (`GLAZUREX_SCORE_ROZGRZEJ=0` wyłącza). Test obciążenia:
  `PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.obciazenie przygotuj`, potem `uruchom`
  (API na porcie 8111, locust 50 zapytań na sekundę przez 2 min; `przygotuj` usuwa klucze `ryzyko:*` w Redis).
- Label Studio (stanowisko oceny zdjęć płytek): `poetry run pypyr start_label_studio` stawia kontener
  (http://localhost:8103, port hosta niedomyślny) i zakłada projekt „Wady płytek”; zatrzymanie `pypyr stop_label_studio`.
  Konto i token są w `.env` (`LABEL_STUDIO_USERNAME`, `LABEL_STUDIO_PASSWORD`, `LABEL_STUDIO_TOKEN`). Label Studio 1.23
  domyślnie wyłącza stałe tokeny API; compose włącza je zmienną, która działa tylko przy zakładaniu organizacji, więc
  zmiana tokenu w `.env` wymaga pustego `dev/label_studio/dane/` (traci zadania i oceny). Pętla active learningu
  (z katalogu głównego): `PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie
  --wszystkie --symulacja-haliny` (bez `--symulacja-haliny` czeka na oceny ludzi w Label Studio; `--stan` pokazuje rundy).
- Klucze API trzymasz tylko w `.env`, który jest w `.gitignore`.
- Dane leżą w Git LFS. Jeśli Parquet to 3 linie tekstu zamiast danych, brakuje `git lfs pull`.
