### sprawdziany

| id | werdykt | wynik |
|---|---|---|
| P0 | nie obalił | {'uczenie_zdarzenia': [618369, 618369], 'uczenie_naduzycia': [1110, 1110], 'kalibracja_zdarzenia': [132696, 132696], 'kalibracja_naduzycia': [233, 233]} |
| P1 | nie obalił | 161.0 wobec 145.0 |
| P2 | nie obalił | 45.0 wobec 32.0 |
| P3 | nie obalił | 161.0 wobec 125.5 |
| P4 | nie obalił | 161.0 wobec 151.76-198.81 |
| P5 | nie obalił | ziarno 1: 0.8549; ziarno 2: 0.8528 |
| Z1 | nie obalił | 151.0 wobec 161.0 + 5.0 |
| Z2 | nie obalił | 144.0 wobec 161.0 + 5.0 |
| Z3 | nie obalił | przyrost 12.0, w tym kartowe 7.0 |
| Z4 | nie obalił | AUC statusu dla karty: 1.0 |

### Q1 2026

| wersja | zlapane | naduzycia | recall | precyzja | recall_wartosc |
|---|---|---|---|---|---|
| v3_lgbm_graf | 161 | 225 | 0,7156 | 0,01789 | 0,9467 |
| v3_lgbm_graf_odrzucony | 149 | 225 | 0,6622 | 0,01656 | 0,8978 |
| v3_lgbm_przeciek_sasiedzi | 160 | 225 | 0,7111 | 0,01778 | 0,9444 |
| v3_lgbm_przeciek_sasiedzi_bez_przecieku | 151 | 225 | 0,6711 | 0,01678 | 0,9411 |
| v3_lgbm_przeciek_status | 173 | 225 | 0,7689 | 0,01922 | 0,9613 |
| v3_lgbm_przeciek_status_bez_przecieku | 144 | 225 | 0,64 | 0,016 | 0,8539 |
| kolejka_kwoty | 125,5 | 225 | 0,5578 | 0,01394 | 0,9297 |
| v3_lgbm_porownanie | 145 | 225 | 0,6444 | 0,01611 | 0,9408 |
| v3_lgbm_graf_porownanie | 161 | 225 | 0,7156 | 0,01789 | 0,9467 |
| v3_lgbm_przeciek_sasiedzi_porownanie | 160 | 225 | 0,7111 | 0,01778 | 0,9444 |
| v3_lgbm_przeciek_status_porownanie | 173 | 225 | 0,7689 | 0,01922 | 0,9613 |

### Q1 2026 według rodzaju

| wersja | karta | blik | raty | zwrot | punkty |
|---|---|---|---|---|---|
| v3_lgbm_graf | 23 | 34 | 23 | 36 | 45 |
| v3_lgbm_graf_odrzucony | 19 | 33 | 21 | 32 | 44 |
| v3_lgbm_przeciek_sasiedzi | 23 | 34 | 22 | 36 | 45 |
| v3_lgbm_przeciek_sasiedzi_bez_przecieku | 23 | 32 | 22 | 36 | 38 |
| v3_lgbm_przeciek_status | 30 | 35 | 23 | 36 | 49 |
| v3_lgbm_przeciek_status_bez_przecieku | 0 | 36 | 24 | 36 | 48 |
| kolejka_kwoty | 19 | 24 | 23 | 19 | 40,5 |

### wybór wariantu

| wersja | wybrany | wagi_klas_zlapane | probkowanie_zlapane |
|---|---|---|---|
| v3_lgbm_graf | probkowanie | 173 | 181 |
| v3_lgbm_przeciek_sasiedzi | probkowanie | 178 | 184 |
| v3_lgbm_przeciek_status | probkowanie | 175 | 192 |

### p4

| zlapane | suma_priorytetow | od | do |
|---|---|---|---|
| 161 | 175,28 | 151,76 | 198,81 |

### p5

| ziarno | dni | srednio | najmniej | zlapane_kalibracja |
|---|---|---|---|---|
| 1 | 92 | 0,8549 | 0,79 | 180 |
| 2 | 92 | 0,8528 | 0,79 | 179 |

### skąd zysk

| opis | zdarzenia | nadużycia | wszystkie_nadużycia |
|---|---|---|---|
| q1_sasiedzi_z_etykieta_eksport_powyzej_0 | 305 | 56 | 225 |
| q1_sasiedzi_z_etykieta_powyzej_0 | 140 | 25 | 225 |
| uczenie_sasiedzi_z_etykieta_eksport_powyzej_0 | 1 278 | 82 | 1 110 |
| uczenie_sasiedzi_z_etykieta_powyzej_0 | 162 | 21 | 1 110 |
| q1_status_chargeback | 30 | 30 | 225 |

### statusy Q1

| status_zamowienia | rodzaj | zdarzenia |
|---|---|---|
| anulowane | blik | 4 |
| anulowane | brak etykiety | 2 303 |
| anulowane | raty | 4 |
| chargeback | karta | 30 |
| zrealizowane | blik | 36 |
| zrealizowane | brak etykiety | 60 680 |
| zrealizowane | raty | 20 |
| zwrot | brak etykiety | 8 819 |
| zwrot | raty | 1 |

### top cech

| v3_lgbm_graf | v3_lgbm_przeciek_sasiedzi | v3_lgbm_przeciek_status |
|---|---|---|
| kwota_pln | kwota_pln | kwota_pln |
| typ_zdarzenia | typ_zdarzenia | status_zamowienia |
| metoda_platnosci | metoda_platnosci | metoda_platnosci |
| kwota_do_mediany_konta | kwota_do_mediany_konta | typ_zdarzenia |
| wiek_najmlodszego_konta_dni | wiek_konta_dni | kwota_do_mediany_konta |
| wiek_konta_dni | wiek_najmlodszego_konta_dni | wiek_konta_dni |
| wezly_komponentu | zwroty_konta_90d | nowe_urzadzenie_konta |
| rodzaj_zdarzenia | sasiedzi_z_etykieta_eksport | zwroty_konta_90d |
| polecenia_czlonka_bez_weryfikacji | nowe_urzadzenie_konta | wiek_najmlodszego_konta_dni |
| wczesniejsze_zdarzenia_konta | karty_konta_24h | karty_konta_24h |

### AUC

| cecha | ogolem | karta | blik | raty | zwrot | punkty | powyzej_0_85 |
|---|---|---|---|---|---|---|---|
| kwota_pln | 0,8808 | 0,9124 | 0,9127 | 0,9725 | 0,7856 | 0,9102 | ogolem, karta, blik, raty, punkty |
| typ_zdarzenia | 0,7341 | 0,5 | 0,5 | 0,5 | 0,5 | 0,5 |  |
| metoda_platnosci | 0,6951 | 0,5 | 0,5 | 0,5 | 0,5 | 0,5 |  |
| kwota_do_mediany_konta | 0,5701 | 0,6893 | 0,8928 | 0,7229 | 0,6228 | 0,5347 | blik |
| wiek_najmlodszego_konta_dni | 0,6331 | 0,8217 | 0,6089 | 0,7395 | 0,6247 | 0,6328 |  |
| wiek_konta_dni | 0,6589 | 0,7849 | 0,6244 | 0,7525 | 0,6099 | 0,6607 |  |
| wezly_komponentu | 0,6351 | 0,8064 | 0,5796 | 0,525 | 0,5147 | 0,7238 |  |
| rodzaj_zdarzenia | 0,7354 | 0,5 | 0,5 | 0,5 | 0,5 | 0,6147 |  |
| polecenia_czlonka_bez_weryfikacji | 0,7032 | 0,7316 | 0,6139 | 0,7699 | 0,6797 | 0,5004 |  |
| wczesniejsze_zdarzenia_konta | 0,583 | 0,7139 | 0,6113 | 0,736 | 0,5248 | 0,679 |  |
| zwroty_konta_90d | 0,6665 | 0,518 | 0,504 | 0,5118 | 0,6601 | 0,5 |  |
| sasiedzi_z_etykieta_eksport | 0,5483 | 0,636 | 0,5332 | 0,5008 | 0,5299 | 0,6388 |  |
| nowe_urzadzenie_konta | 0,6198 | 0,7055 | 0,8279 | 0,7187 | 0,5 | 0,6781 |  |
| karty_konta_24h | 0,5825 | 0,6431 | 0,5004 | 0,5002 | 0,5006 | 0,5 |  |
| status_zamowienia | 0,6907 | 1 | 0,5583 | 0,5796 | 0,5 | 0,5 | karta |

### AUC kierunki

| cecha | ogolem_kierunek | karta_kierunek | blik_kierunek | raty_kierunek | zwrot_kierunek | punkty_kierunek |
|---|---|---|---|---|---|---|
| kwota_pln | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| typ_zdarzenia | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| metoda_platnosci | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| kwota_do_mediany_konta | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| wiek_najmlodszego_konta_dni | niżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie |
| wiek_konta_dni | niżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie |
| wezly_komponentu | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| rodzaj_zdarzenia | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| polecenia_czlonka_bez_weryfikacji | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie |
| wczesniejsze_zdarzenia_konta | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| zwroty_konta_90d | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| sasiedzi_z_etykieta_eksport | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| nowe_urzadzenie_konta | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
| karty_konta_24h | wyżej = nadużycie | wyżej = nadużycie | niżej = nadużycie | niżej = nadużycie | niżej = nadużycie | wyżej = nadużycie |
| status_zamowienia | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie | wyżej = nadużycie |
