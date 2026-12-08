### sprawdziany

| id | werdykt |
|---|---|
| G0 | nie obalił |
| G1 | nie obalił |
| G3 | nie obalił |
| G4a | nie obalił |
| G4b | nie obalił |
| G4c | nie obalił |

### g0

| konto_z_przyszlosci | bez_wezla_konta | punkty_na_koncie_esklepu | punkty_na_czlonku |
|---|---|---|---|
| 0 | 0 | 299 774 | 109 144 |

### g1

| zdarzenia | porownane_wartosci | roznice | obalil |
|---|---|---|---|
| 560 | 4 480 | 0 | nie |

### g3

| najwiekszy_bez_paczkomatow | najwiekszy_z_paczkomatami | komponenty_bez | komponenty_z | iloraz | obalil |
|---|---|---|---|---|---|
| 36 | 559 | 102 391 | 95 131 | 15,53 | nie |

### g4

| porownanie | zdarzenia_w_grupie | naduzycia_w_grupie | stopa_w_grupie_pct | zdarzenia_odniesienia | naduzycia_odniesienia | stopa_odniesienia_pct | iloraz_stop | p_fisher | obalil |
|---|---|---|---|---|---|---|---|---|---|
| a: co najmniej 1 sąsiad z etykietą wobec 0 | 295 | 56 | 18,983 | 372 616 | 614 | 0,165 | 115,2 | 1,23e-94 | nie |
| b: komponent z co najmniej 3 kontami wobec 1 konta | 10 443 | 65 | 0,622 | 353 277 | 578 | 0,164 | 3,8 | 5,1e-18 | nie |
| c: urządzenie z co najmniej 2 kontami w 30 dni wobec 1 konta | 1 761 | 61 | 3,464 | 321 724 | 596 | 0,185 | 18,7 | 1,03e-53 | nie |

### rozkład cech (wszystkie zdarzenia)

| index | count | mean | std | min | 50% | 90% | 99% | max |
|---|---|---|---|---|---|---|---|---|
| konta_urzadzenia_30d | 1 128 644 | 1,006022271 | 0,0878279401 | 1 | 1 | 1 | 1 | 8 |
| konta_karty_30d | 243 740 | 1,0001476984 | 0,0143218591 | 1 | 1 | 1 | 1 | 3 |
| wezly_komponentu | 1 304 030 | 5,3323474153 | 14,0103873107 | 1 | 4 | 5 | 29 | 294 |
| konta_komponentu | 1 304 030 | 1,3414929104 | 3,2362271499 | 1 | 1 | 1 | 7 | 68 |
| polecenia_w_komponencie | 1 304 030 | 5,36797e-05 | 0,007733805 | 0 | 0 | 0 | 0 | 2 |
| wiek_najmlodszego_konta_dni | 1 304 030 | 726,3554143693 | 734,1553719829 | 0 | 596 | 1 405 | 4 002 | 6 798 |
| sasiedzi_30d | 1 304 030 | 0,3368917893 | 3,2024737958 | 0 | 0 | 0 | 5 | 67 |
| sasiedzi_z_etykieta | 1 304 030 | 0,0008964518 | 0,0359779511 | 0 | 0 | 0 | 0 | 6 |

### niezerowe

| konta_urzadzenia_30d | konta_karty_30d | wezly_komponentu | konta_komponentu | polecenia_w_komponencie | wiek_najmlodszego_konta_dni | sasiedzi_30d | sasiedzi_z_etykieta |
|---|---|---|---|---|---|---|---|
| 6 238 | 29 | 1 304 030 | 68 435 | 66 | 1 288 569 | 68 435 | 985 |

### Q1 2026 według wielkości komponentu

| konta_w_komponencie | komponenty | konta | zdarzenia | naduzycia | naduzycia_na_1000_zdarzen | komponenty_z_naduzyciem |
|---|---|---|---|---|---|---|
| 1 | 101 571 | 101 571 | 124 720 | 158 | 1,27 | 158 |
| 2 | 803 | 1 606 | 2 253 | 11 | 4,88 | 8 |
| 3-5 | 14 | 45 | 60 | 10 | 166,67 | 3 |
| 6-10 | 2 | 15 | 52 | 14 | 269,23 | 2 |
| 11 i więcej | 1 | 36 | 96 | 32 | 333,33 | 1 |

### 15 największych komponentów Q1 2026

| komponent | konta | urzadzenia | karty | telefony | adresy | wspolne_urzadzenia | wspolne_karty | wspolne_telefony | wspolne_adresy | najwiecej_kont_na_obiekcie | obiekt_z_najwieksza_liczba_kont | najmlodsze_konto_zalozone | zdarzenia | naduzycia | strata_pln | zablokowane_naduzycia | odrzucone_przez_analityka | etykieta_znana_2026_03_31 | typy_naduzyc | polecenia_wewnatrz |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 36 | 26 | 13 | 27 | 27 | 5 | 0 | 2 | 1 | 8 | urzadzenie | 2026-02-09 | 96 | 32 | 10 618,66 | 0 | 2 | 20 | blik 6, punkty 18, zwrot 8 | 8 |
| 2 | 8 | 7 | 3 | 7 | 7 | 1 | 0 | 0 | 0 | 8 | urzadzenie | 2026-02-09 | 27 | 7 | 960,95 | 0 | 0 | 3 | blik 1, punkty 6 | 0 |
| 3 | 7 | 6 | 2 | 6 | 6 | 1 | 0 | 0 | 0 | 7 | urzadzenie | 2026-01-28 | 25 | 7 | 2 134,98 | 0 | 0 | 4 | blik 1, punkty 6 | 1 |
| 4 | 4 | 2 | 0 | 4 | 2 | 1 | 0 | 0 | 1 | 3 | urzadzenie | 2025-12-29 | 5 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 5 | 4 | 2 | 1 | 4 | 1 | 1 | 0 | 0 | 1 | 3 | urzadzenie | 2025-03-03 | 8 | 4 | 2 999,7 | 0 | 1 | 3 | punkty 2, zwrot 2 | 0 |
| 6 | 4 | 1 | 0 | 3 | 3 | 1 | 0 | 1 | 0 | 3 | urzadzenie | 2026-01-18 | 4 | 3 | 772,6 | 0 | 0 | 3 | blik 2, zwrot 1 | 0 |
| 7 | 3 | 3 | 1 | 3 | 2 | 1 | 0 | 0 | 1 | 2 | urzadzenie | 2025-05-11 | 6 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 8 | 3 | 3 | 1 | 3 | 1 | 0 | 0 | 0 | 1 | 3 | adres | 2025-11-14 | 3 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 9 | 3 | 3 | 1 | 3 | 1 | 0 | 0 | 0 | 1 | 3 | adres | 2025-04-18 | 3 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 10 | 3 | 2 | 1 | 3 | 2 | 1 | 0 | 0 | 1 | 2 | urzadzenie | 2025-11-28 | 4 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 11 | 3 | 2 | 0 | 3 | 2 | 1 | 0 | 0 | 1 | 2 | urzadzenie | 2026-03-18 | 4 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 12 | 3 | 2 | 0 | 3 | 2 | 1 | 0 | 0 | 1 | 2 | urzadzenie | 2026-01-09 | 3 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 13 | 3 | 1 | 0 | 2 | 3 | 1 | 0 | 0 | 0 | 3 | urzadzenie | 2026-03-16 | 4 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 14 | 3 | 1 | 1 | 2 | 2 | 1 | 0 | 0 | 0 | 3 | urzadzenie | 2026-01-25 | 4 | 0 | 0 | 0 | 0 | 0 | – | 0 |
| 15 | 3 | 2 | 0 | 2 | 2 | 1 | 0 | 0 | 1 | 2 | urzadzenie | 2026-03-05 | 3 | 0 | 0 | 0 | 0 | 0 | – | 0 |
