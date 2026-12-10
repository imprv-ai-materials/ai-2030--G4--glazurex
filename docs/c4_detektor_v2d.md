# C4: Detektor przy doku nocą, augmentacja oświetlenia (v2d) i progi pod liczbę obiektów

Data raportu: 2026-12-10 · Wersja: Liczenie palet v2c (`v2c_grupowy`) i v2d (`v2d_augmentacja`); progi detektora
w `api/api/contexts_boundaries/doki_bc/zalozenia.yaml` (niezatwierdzone) · Stan danych: eksport z 2026-09-30

## Wnioski

Detektor v2c, uczony bez żadnych zabiegów nocnych, na 60 klatkach nocnych `test_noc` (12 nagrań) osiąga mAP50-95 0,924
(przedział 95% od 0,900 do 0,945), nie mniej niż na klatkach dziennych testu grupowego (0,886). Augmentacja oświetlenia
w v2d tego nie poprawiła, tylko pogorszyła: nocą mAP50-95 0,904, czyli −0,020 wobec v2c (od −0,030 do −0,010; przy
drugim
ziarnie −0,011), najbardziej w kartonach i osobach, a w dzień różnica jest bez znaczenia (−0,001). Sprawdziany D6 i D8
obaliły więc hipotezę, że v2d lepiej działa nocą, a D7 nie obalił braku szkody w dzień. Progi wybrane na walidacji pod
liczbę obiektów na klatkę zmniejszają błąd nocą (suma MAE 0,300 wobec 0,383 przy ustawieniach domyślnych), ale nie
w dzień (0,256 wobec 0,244), a sam wybór progów pewności jest niestabilny (P1 i P3 obaliły). Pewne z danych jest
tylko to,
że NMS powinien pracować z IoU 0,7-0,8 zamiast domyślnego 0,5, bo przy niższym zlewa palety i kartony stojące jeden
przy drugim. Dla Glazurexu znaczy to tyle: kandydatem zostaje v2c z progami zapisanymi w `zalozenia.yaml` jako
propozycja, v2d odrzucamy, a o progach powinien rozstrzygnąć test licznika na klipach, nie klatki.

## Tabele

Liczby pochodzą z kodu (sekcja „SQL i kod”): mAP i sprawdziany D4-D8 z `api/api/ai/detektor_dok/evals/porownanie.py`
(`wyniki_porownanie.json`, `porownanie.md` obok), progi i sprawdziany P1-P4 z `evals/c4_progi.py`
(`wyniki_c4_progi.json`, `tabele_c4_progi.md` obok), uczenie z `versions/v2d_augmentacja/artefakty.json`. Te same
liczby są w MLflow (eksperyment `detektor_dok`) i w `evals/porownanie.md`.

**Zbiory oceny.** `test_noc` to 60 klatek nocnych z 12 nagrań z dokładnymi ramkami: prawda do oceny końcowej. Czytam
ją jawną funkcją adaptera (`wideo.prawda_test_noc_do_oceny_koncowej(ocena_koncowa=True)`) do kopii w
`data_work/yolo/zbiory/test_noc/`. Każdy model oceniłem na nim raz, a niczego na nim nie stroiłem. „Test dzienny” to
60 klatek z 12 nagrań oznaczonych `dzien` w teście podziału grupowego (ramki v2): to podzbiór tej samej oceny co
w docs/c4_detektor_v2.md, policzony z zapisanych wyników zdjęć, bez ponownej oceny.

**v2d.** Ten sam zbiór, przepis i ziarno co v2c, plus przekształcenia Albumentations (`versions/v2d_augmentacja/
augmentacja.py`). Ich parametry ustaliłem przed pierwszą oceną czegokolwiek na `test_noc`:

| Przekształcenie | Ustawienia | Prawdopodobieństwo |
|---|---|---|
| jasność i kontrast | jasność od −0,5 do +0,25, kontrast od −0,5 do +0,25 | 0,5 |
| gamma | 0,7-2,5 | 0,3 |
| losowe cienie | 1-3 cienie w całym kadrze, siła 0,3-0,7 | 0,3 |
| prześwietlenie | rozbłysk w górnej połowie kadru (od strony bramy) | 0,1 |
| odbicia na mokrej posadzce | `OdbiciePosadzki`: rozmyte, odwrócone odbicie wtopione w dolne 45% kadru z siłą 0,15-0,4 | 0,2 |
| domyślne Ultralytics | rozmycie, mediana, szarość, CLAHE | po 0,01 |

### Tabela 1. Sprawdziany

Hipotezy i progi D6-D8 zapisałem w opisie `porownanie.py`, a P1-P4 w opisie `c4_progi.py`, przed pierwszym uruchomieniem
na teście. Bootstrap: 2 000 losowań nagrań ze zwracaniem (P3: 500 losowań nagrań walidacji).

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| D6 | v2d lepiej niż v2c wykrywa obiekty nocą | mAP50-95 na `test_noc`, v2d − v2c, bootstrap parami po 12 nagraniach | dolna granica ≤ 0 | −0,020 (−0,030 do −0,010) | obalił |
| D7 | Augmentacja nie psuje wyniku w dzień | mAP50-95 na klatkach `dzien` testu grupowego, v2d − v2c, bootstrap po 12 nagraniach | górna granica < 0 | −0,001 (−0,010 do 0,006) | nie obalił |
| D8 | D6 nie zależy od ziarna | v2d − v2c na `test_noc` dla modeli z ziarnem 1 | różnica ≤ 0 | 0,910 − 0,921 = −0,011 | obalił |
| D4 | Miary walidatora = zachowane wyniki zdjęć | jak w docs/c4_detektor_v2.md, we wszystkich 14 ocenach | różnica > 0,001 albo inna liczba zdjęć | różnica 0, liczby zdjęć zgodne | nie obalił |
| P1 | Progi z walidacji zmniejszają błąd liczby obiektów na nowych nagraniach | suma MAE czterech klas na klatkę, test grupowy, wybrane − domyślne (0,25 / NMS 0,5), bootstrap po 18 nagraniach | różnica ≥ 0 | v2c +0,011 (−0,067 do 0,089); v2d 0,000 (−0,078 do 0,078) | obalił (obie wersje) |
| P2 | To samo nocą | jak P1 na `test_noc` | różnica ≥ 0 | v2c −0,083 (−0,150 do −0,017); v2d −0,100 (−0,234 do 0,033) | nie obalił (obie) |
| P3 | Wybór progów jest stabilny | 500 losowań nagrań walidacji, wybór od nowa | dla palety albo kartonu < 70% losowań z progiem w odległości ≤ 0,1 | v2c: paleta 63,6%, karton 43,8%; v2d: paleta 33,4%, karton 75,6% | obalił (obie) |
| P4 | Detektor liczy lepiej niż stała | suma MAE z wybranymi progami wobec mediany z treningu | wybrane ≥ stała na którymkolwiek teście | v2c 0,256 i 0,300 wobec 4,689 i 4,067 | nie obalił (obie) |

### Tabela 2. Noc: `test_noc` (60 klatek, 12 nagrań, dokładne ramki)

| Wersja | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wózek | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wózek | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|
| v2c (`v2c_grupowy`) | 0,989 (0,976 do 0,999) | 0,924 (0,900 do 0,945) | 0,995 | 0,969 | 0,991 | 1,000 | 0,981 | 0,863 | 0,966 | 0,887 |
| v2c, ziarno 1 | 0,984 (0,972 do 0,997) | 0,921 (0,901 do 0,940) | 0,990 | 0,972 | 0,978 | 0,998 | 0,978 | 0,848 | 0,969 | 0,890 |
| v2d (`v2d_augmentacja`) | 0,987 (0,973 do 0,997) | 0,904 (0,882 do 0,926) | 0,988 | 0,969 | 0,991 | 1,000 | 0,975 | 0,833 | 0,959 | 0,848 |
| v2d, ziarno 1 | 0,983 (0,962 do 0,998) | 0,910 (0,882 do 0,932) | 0,995 | 0,963 | 0,980 | 0,996 | 0,977 | 0,829 | 0,970 | 0,866 |

Różnica v2d − v2c w klasach (AP50-95, bootstrap parami): paleta −0,006 (−0,014 do 0,001), karton −0,030 (−0,048
do −0,016), wózek −0,007 (−0,017 do 0,005), osoba −0,039 (−0,066 do −0,010).

### Tabela 3. Test grupowy (ramki v2) według oświetlenia nagrania

To ten sam test co w docs/c4_detektor_v2.md. Oświetlenie pochodzi z opisu nagrania. Klatek pod słońce (5, 1 nagranie)
i z mokrą posadzką (10, 2 nagrania) jest za mało na wniosek.

| Wersja | Oświetlenie | Klatki | Nagrania | mAP50 | mAP50-95 | AP50-95 paleta | AP50-95 karton | AP50-95 wózek | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|
| v2c | dzien | 60 | 12 | 0,985 | 0,886 | 0,962 | 0,749 | 0,983 | 0,850 |
| v2c | noc | 15 | 3 | 0,999 | 0,886 | 0,960 | 0,782 | 0,942 | 0,861 |
| v2c | pod_slonce | 5 | 1 | 0,994 | 0,938 | 0,979 | 0,853 | 0,983 | – |
| v2c | mokra_posadzka | 10 | 2 | 1,000 | 0,847 | 0,987 | 0,778 | 0,879 | 0,744 |
| v2d | dzien | 60 | 12 | 0,984 | 0,885 | 0,963 | 0,741 | 0,988 | 0,846 |
| v2d | noc | 15 | 3 | 0,998 | 0,878 | 0,927 | 0,756 | 0,959 | 0,872 |
| v2d | pod_slonce | 5 | 1 | 1,000 | 0,932 | 0,945 | 0,851 | 1,000 | – |
| v2d | mokra_posadzka | 10 | 2 | 1,000 | 0,835 | 0,985 | 0,775 | 0,888 | 0,692 |

Cały test grupowy: v2c mAP50-95 0,883 (0,851 do 0,907), v2d 0,879 (0,847 do 0,903); przy ziarnie 1 v2c 0,882, v2d 0,884.

### Tabela 4. Tryb NMS na walidacji (najlepsze progi pewności w każdym trybie, suma MAE liczby ramek na klatkę)

Walidacja podziału grupowego: 90 klatek, 18 nagrań, ramki v2. Liczba ramek na klatce to to, czego potrzebuje licznik;
mAP przy tym wyborze nie gra roli.

| Tryb | v2c: suma MAE | v2d: suma MAE |
|---|---|---|
| NMS, IoU 0,3 | 0,289 | 0,322 |
| NMS, IoU 0,4 | 0,222 | 0,256 |
| NMS, IoU 0,5 (domyślne Ultralytics) | 0,189 | 0,211 |
| NMS, IoU 0,6 | 0,144 | 0,167 |
| NMS, IoU 0,7 | 0,133 | 0,178 |
| NMS, IoU 0,8 | 0,122 | 0,233 |
| NMS, IoU 0,9 | 0,256 | 0,456 |
| bez NMS (głowica jeden do jednego, `nms=False`) | 0,289 | 0,433 |

Przy niskim IoU NMS usuwa ramki sąsiadujących palet i kartonów w stosie (za mało obiektów), przy 0,9 zostawia podwójne
ramki (za dużo). Głowica YOLO26 bez NMS liczy gorzej niż NMS z IoU 0,6-0,8 w obu wersjach.

### Tabela 5. Wybrane progi (zapisane w `doki_bc/zalozenia.yaml`)

| Wersja | Tryb | IoU w NMS | Pewność: paleta | karton | wózek | osoba | Suma MAE na walidacji |
|---|---|---|---|---|---|---|---|
| v2c | NMS | 0,8 | 0,40 | 0,45 | 0,85 | 0,60 | 0,122 |
| v2d | NMS | 0,6 | 0,50 | 0,15 | 0,80 | 0,60 | 0,167 |

Na walidacji błąd v2c przy progach od 0,25 do 0,65 wynosi dla kartonu 0,089-0,167, a dla palety 0,022-0,044
(krzywe w `wyniki_c4_progi.json`, klucz `krzywe_mae_walidacji`). Krzywa jest płaska, więc 90 klatek nie wskazuje jednego
progu (P3), a zmiana progu w tym zakresie zmienia błąd o setne części obiektu na klatkę.

### Tabela 6. Błąd liczby obiektów na klatkę na teście (suma MAE czterech klas)

„Domyślne” to ustawienia Ultralytics do przewidywania: pewność 0,25, NMS z IoU 0,5. „Stała” to mediana liczby ramek
klasy na klatce treningu (paleta 2, karton 1, wózek 1, osoba 0).

| Wersja | Zbiór | Wybrane | Domyślne | Stała | Klatki z dokładną liczbą: wybrane / domyślne |
|---|---|---|---|---|---|
| v2c | test grupowy (90 klatek) | 0,256 | 0,244 | 4,689 | 68 / 70 |
| v2c | `test_noc` (60 klatek) | 0,300 | 0,383 | 4,067 | 48 / 43 |
| v2d | test grupowy | 0,233 | 0,233 | 4,689 | 72 / 71 |
| v2d | `test_noc` | 0,400 | 0,500 | 4,067 | 40 / 37 |

v2c z wybranymi progami na teście grupowym: 206 palet wobec 202 w ramkach, 218 kartonów wobec 211, 130 wózków wobec 132,
39 osób wobec 39; na `test_noc`: 147 / 141, 128 / 132, 82 / 80, 23 / 23.

### Tabela 7. Uczenie v2d

| Ziarno | Najlepsza epoka | Walidacja: mAP50 | Walidacja: mAP50-95 | Sekundy |
|---|---|---|---|---|
| 0 | 72 | 0,994 | 0,900 | 2 244 |
| 1 | 67 | 0,993 | 0,898 | 2 105 |

Walidacja v2d to ta sama walidacja co v2c (0,993 i 0,899 przy ziarnie 0, docs/c4_detektor_v2.md): augmentacja nie
zmieniła wyniku na walidacji, na której nocy jest mało.

## Co z tego wynika

- **Noc nie jest dla v2c słabym punktem.** Na `test_noc` v2c ma wyższe mAP50-95 niż na dziennych klatkach testu
  grupowego. To inne klatki i inne ramki (dokładne zamiast poprawionych automatycznie), więc liczb nie zestawiam jako
  sprawdzianu, ale nie ma śladu, że noc psuje detekcję.
- **Augmentacja oświetlenia szkodzi nocą.** Dlaczego, nie sprawdzałem. Możliwe, że cienie i przyciemnienie zacierają
  krawędzie kartonów i postaci, których nocą i tak słabo widać (niesprawdzone).
- **Progi.** Uczciwie: wybór pod liczbę obiektów dał mniejszy błąd nocą, a w dzień żadnej poprawy, a progów pewności
  dane nie wyznaczają (płaska krzywa). Jedyna mocna zmiana to IoU w NMS 0,7-0,8 zamiast 0,5. Progi są w
  `zalozenia.yaml` z polem `stan`, które to mówi wprost.

## SQL i kod

Raport nie ma zapytań SQL: liczby pochodzą z kodu na plikach z `data/wideo/` (adapter `api/api/adapters/pliki/wideo.py`,
tylko odczyt) i z `data_work/`. Polecenia z katalogu głównego:

```bash
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zbiory_yolo            # zbiory a, b, c i test_noc
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2d_augmentacja.trening            # ok. 37 min
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.versions.v2d_augmentacja.trening --ziarno 1
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.porownanie       # zapisane oceny bierze z plików
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_progi         # ok. 2 min; pisze zalozenia.yaml
PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow     # serwer: pypyr start_mlflow
```

Testy: `poetry run pytest api/tests/test_c4_detektor_v2.py` (m.in. wybór progów na sztucznych danych, `OdbiciePosadzki`,
odmowa wydania anotacji `test_noc` bez `ocena_koncowa=True`).

- **Tabela 1, D4-D8; tabele 2 i 3**: `porownanie.py`: `ocen`, `miary`, `bootstrap_par`, `oceny_oswietlen`,
  `sprawdziany` (klucze `D6`, `D7`, `D8`, `oswietlenie` w `wyniki_porownanie.json`).
- **Tabela 1, P1-P4; tabele 4-6**: `c4_progi.py`: `przewidywania` (jeden przebieg na tryb z pewnością ≥ 0,01; przy NMS
  odcięcie po NMS daje to samo co próg przed NMS), `liczby_przy_progach`, `wybierz` (próg klasy z najmniejszym MAE,
  przy remisie środkowy; tryb z najmniejszą sumą), `bootstrap_roznicy`, `stala_treningu`, `zapisz_zalozenia`.
- **Augmentacja**: `versions/v2d_augmentacja/augmentacja.py` (`przeksztalcenia`, `OdbiciePosadzki`), uczenie
  `yolo_v2.ucz(..., augmentacje=...)` (argument `augmentations` Ultralytics zastępuje domyślny zestaw, dlatego lista go
  zawiera). **Tabela 7**: `versions/v2d_augmentacja/artefakty.json` i `artefakty/ziarno_1/artefakty.json`.

## Decyzje podjęte bez właściciela danych

- **„Test dzienny” = klatki `dzien` testu grupowego** (60 klatek, 12 nagrań), bo osobnego zbioru dziennego w danych nie
  ma; obok podaję cały test grupowy i pozostałe oświetlenia.
- **Parametry augmentacji ustalone z góry**, bez strojenia: przewaga przyciemniania (noc), cienie w całym kadrze,
  rozbłysk od strony bramy, odbicie w dolnej części kadru. Albumentations nie ma przekształcenia „odbicie na mokrej
  posadzce”, więc napisałem własne (`OdbiciePosadzki`). Inny zestaw to nowa wersja.
- **Drugie ziarno dla v2d i ocena v2c z ziarnem 1 na `test_noc`**, żeby D6 nie zależał od jednego uczenia.
- **Progi osobno dla każdej klasy i jeden tryb NMS**, kryterium: suma MAE liczby ramek czterech klas na klatkę
  (licznik potrzebuje liczby, a nie rankingu). Progi pewności 0,05-0,95 co 0,05, IoU 0,3-0,9 co 0,1 i głowica bez NMS.
- **Progi zapisane w `zalozenia.yaml` mimo obalonych P1 i P3**, bo o to prosiło polecenie. Plik mówi wprost, że to
  wartości wyliczone, a nie od właściciela, i podaje werdykty (pole `stan`). Zapisałem obie wersje, a kandydatem
  w raporcie jest v2c.
- **`current.yaml` bez zmian (`null`).**

## Pytania

- Czy przyjąć dla v2c tylko IoU w NMS 0,8 i zostać przy domyślnej pewności 0,25, dopóki progi nie zostaną sprawdzone na
  liczeniu przejazdów w klipach walidacyjnych? To jedyna zmiana, którą dane wspierają w dzień i w nocy.
- Czy `test_noc` był oznaczany według instrukcji v2 (karton na palecie bez ramki)? Nie oglądałem jego ramek. Jeśli
  według innej konwencji, liczby z tabeli 2 trzeba czytać ostrożnie.
- Czy budujemy teraz licznik przejazdów przez próg na klipach (śledzenie ramek i linia licząca)? Tam rozstrzygnie się,
  które progi są naprawdę potrzebne.
