# Tabele do docs/c4_wms.md (generuje c4_wms.py)

## Miary na operację

| miara | wszystkie | walidacja | test | dzien | noc | PZ | WZ |
|---|---|---|---|---|---|---|---|
| operacje | 200 | 40 | 160 | 130 | 70 | 100 | 100 |
| zgloszenia | 30 | 5 | 25 | 20 | 10 | 16 | 14 |
| zgloszenia_prawdziwe | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| zgloszenia_prawdziwe_w_tej_klasie | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| falszywe_alarmy | 6 | 1 | 5 | 3 | 3 | 6 | 0 |
| dokument_zly | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| dokument_zly_o_2 | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| dokument_zly_o_2_zgloszone | 24 | 4 | 20 | 17 | 7 | 10 | 14 |
| dokument_zly_o_1_niezgloszone | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pominiete | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| licznik_zly | 42 | 3 | 39 | 25 | 17 | 34 | 8 |
| licznik_dokladny | 158 | 37 | 121 | 105 | 53 | 66 | 92 |
| magazynier_zly | 17 | 3 | 14 | 10 | 7 | 8 | 9 |
| magazynier_zly_palety | 13 | 2 | 11 | 8 | 5 | 6 | 7 |
| magazynier_zly_kartony | 4 | 1 | 3 | 2 | 2 | 2 | 2 |
| magazynier_zly_przepisal_dokument | 8 | 2 | 6 | 5 | 3 | 3 | 5 |
| magazynier_zly_licznik_dobry | 15 | 3 | 12 | 8 | 7 | 6 | 9 |
| licznik_zly_magazynier_dobry | 40 | 3 | 37 | 23 | 17 | 32 | 8 |
| oba_zle | 2 | 0 | 2 | 2 | 0 | 2 | 0 |
| dokument_zly_magazynier_zly | 8 | 2 | 6 | 5 | 3 | 3 | 5 |

## Zgłoszenia

| id_klipu | nr_operacji | zbior | typ | oswietlenie | palety_gt | palety | palety_wg_dokumentu | palety_wpisane | kartony_gt | kartony | kartony_wg_dokumentu | kartony_wpisane | wynik |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| KL-011 | OP0043293 | walidacja | PZ | dzien | 4 | 4 | 7 | 7 | 36 | 36 | 36 | 36 | niezgodnosc_do_potwierdzenia |
| KL-013 | OP0013401 | walidacja | WZ | noc | 5 | 5 | 3 | 3 | 11 | 11 | 11 | 11 | niezgodnosc_do_potwierdzenia |
| KL-015 | OP0028001 | walidacja | PZ | pod_slonce | 5 | 5 | 2 | 5 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-018 | OP0077112 | walidacja | PZ | pod_slonce | 22 | 20 | 22 | 22 | 26 | 26 | 26 | 26 | niezgodnosc_do_potwierdzenia |
| KL-036 | OP0061816 | walidacja | WZ | dzien | 8 | 8 | 10 | 8 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-041 | OP0068409 | test | PZ | dzien | 20 | 18 | 23 | 23 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-045 | OP0089216 | test | WZ | pod_slonce | 8 | 8 | 10 | 8 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-051 | OP0065124 | test | WZ | dzien | 4 | 4 | 2 | 4 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-057 | OP0038994 | test | PZ | noc | 25 | 23 | 25 | 25 | 2 | 2 | 2 | 2 | niezgodnosc_do_potwierdzenia |
| KL-065 | OP0029061 | test | PZ | noc | 18 | 16 | 18 | 18 | 6 | 6 | 6 | 6 | niezgodnosc_do_potwierdzenia |
| KL-071 | OP0003694 | test | WZ | mokra_posadzka | 8 | 8 | 10 | 10 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-075 | OP0083355 | test | PZ | dzien | 24 | 22 | 24 | 24 | 19 | 19 | 19 | 19 | niezgodnosc_do_potwierdzenia |
| KL-076 | OP0027734 | test | PZ | pod_slonce | 23 | 21 | 23 | 23 | 16 | 16 | 16 | 16 | niezgodnosc_do_potwierdzenia |
| KL-082 | OP0015690 | test | WZ | pod_slonce | 7 | 7 | 4 | 4 | 6 | 6 | 6 | 6 | niezgodnosc_do_potwierdzenia |
| KL-084 | OP0079911 | test | PZ | dzien | 7 | 7 | 7 | 7 | 3 | 3 | 1 | 3 | niezgodnosc_do_potwierdzenia |
| KL-089 | OP0067694 | test | WZ | dzien | 10 | 10 | 12 | 10 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-106 | OP0027740 | test | WZ | noc | 13 | 13 | 13 | 13 | 0 | 0 | 2 | 0 | niezgodnosc_do_potwierdzenia |
| KL-109 | OP0074443 | test | PZ | dzien | 8 | 8 | 11 | 8 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-115 | OP0040156 | test | WZ | noc | 4 | 4 | 6 | 6 | 19 | 19 | 19 | 19 | niezgodnosc_do_potwierdzenia |
| KL-124 | OP0036482 | test | PZ | noc | 15 | 14 | 12 | 15 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-126 | OP0060879 | test | WZ | dzien | 7 | 7 | 7 | 7 | 10 | 10 | 12 | 10 | niezgodnosc_do_potwierdzenia |
| KL-129 | OP0034248 | test | WZ | dzien | 4 | 4 | 7 | 4 | 12 | 12 | 12 | 12 | niezgodnosc_do_potwierdzenia |
| KL-133 | OP0067334 | test | PZ | mokra_posadzka | 5 | 5 | 7 | 5 | 13 | 13 | 13 | 13 | niezgodnosc_do_potwierdzenia |
| KL-140 | OP0044879 | test | PZ | noc | 11 | 11 | 14 | 11 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-147 | OP0010926 | test | PZ | dzien | 5 | 5 | 5 | 5 | 11 | 11 | 13 | 11 | niezgodnosc_do_potwierdzenia |
| KL-171 | OP0074089 | test | WZ | pod_slonce | 7 | 7 | 4 | 4 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-181 | OP0090807 | test | PZ | noc | 19 | 19 | 19 | 19 | 27 | 24 | 27 | 27 | niezgodnosc_do_potwierdzenia |
| KL-182 | OP0024456 | test | WZ | noc | 5 | 5 | 8 | 5 | 32 | 32 | 32 | 32 | niezgodnosc_do_potwierdzenia |
| KL-185 | OP0033779 | test | PZ | noc | 20 | 20 | 18 | 18 | 0 | 0 | 0 | 0 | niezgodnosc_do_potwierdzenia |
| KL-192 | OP0069360 | test | WZ | dzien | 5 | 5 | 5 | 5 | 8 | 8 | 10 | 8 | niezgodnosc_do_potwierdzenia |

## Złe dokumenty bez zgłoszenia

(brak)

## Sprawdziany W1-W5

```json
{
 "W1": {
  "operacje": 40,
  "inne": [],
  "obalil": false
 },
 "W2": {
  "operacje": 160,
  "inne": [],
  "obalil": false
 },
 "W3": {
  "udzial": 0.8,
  "obalil": false
 },
 "W4": {
  "udzial": 1.0,
  "obalil": false
 },
 "W5": {
  "licznik_zly": 42,
  "magazynier_zly": 17,
  "obalil": true
 }
}
```

## Uzupełnienie z zapisanych operacji (dokładność w zgłoszeniach, linia bazowa: wpis wobec dokumentu)

```json
{
 "zgloszenia_prawdziwe_licznik_dokladny": 22,
 "zgloszenia_prawdziwe_licznik_niedokladny": [
  "KL-041",
  "KL-124"
 ],
 "falszywe_alarmy_operacje": [
  "KL-018",
  "KL-057",
  "KL-065",
  "KL-075",
  "KL-076",
  "KL-181"
 ],
 "bledy_licznik_paleta": {
  "operacje_z_bledem": 29,
  "zanizone": 29,
  "zawyzone": 0,
  "blad_o_2_i_wiecej": 6,
  "suma_bezwzgledna": 35
 },
 "bledy_licznik_karton": {
  "operacje_z_bledem": 14,
  "zanizone": 10,
  "zawyzone": 4,
  "blad_o_2_i_wiecej": 1,
  "suma_bezwzgledna": 16
 },
 "bledy_magazynier_paleta": {
  "operacje_z_bledem": 13,
  "zanizone": 6,
  "zawyzone": 7,
  "blad_o_2_i_wiecej": 12,
  "suma_bezwzgledna": 33
 },
 "bledy_magazynier_karton": {
  "operacje_z_bledem": 4,
  "zanizone": 3,
  "zawyzone": 1,
  "blad_o_2_i_wiecej": 3,
  "suma_bezwzgledna": 8
 },
 "wpis_wobec_dokumentu_prog_1": {
  "zgloszenia": 25,
  "prawdziwe": 16,
  "falszywe": 9,
  "pominiete_zle_dokumenty": 8
 },
 "wpis_wobec_dokumentu_prog_2": {
  "zgloszenia": 23,
  "prawdziwe": 16,
  "falszywe": 7,
  "pominiete_zle_dokumenty": 8
 }
}
```

## Efekt w PLN

```json
{
 "z_danych": {
  "spory": 360,
  "od": "2025-10-02",
  "do": "2026-09-30",
  "w_toku": 7,
  "rozstrzygniete": 353,
  "przegrane": 141,
  "przegrane_udzial": 0.39943342776203966,
  "srednia_nota_pln": 1834.8499433427762,
  "minuty_przegladu": 45.78333333333333,
  "przegladano_nagranie": 314,
  "minuty_gdy_przegladano": 52.49044585987261,
  "przegrane_wg_przegladu_nagrania": {
   "nie_przegladano": {
    "rozstrzygniete": 44,
    "przegrane_udzial": 0.3409090909090909
   },
   "przegladano": {
    "rozstrzygniete": 309,
    "przegrane_udzial": 0.4077669902912621
   }
  }
 },
 "zgodnosc_z_poleceniem": {
  "spory_rocznie": {
   "zalozenia": 360,
   "dane_po_zaokragleniu": 360,
   "zgodne": true
  },
  "srednia_nota_pln": {
   "zalozenia": 1835,
   "dane_po_zaokragleniu": 1835,
   "zgodne": true
  },
  "przegrane_bez_dowodu": {
   "zalozenia": 0.4,
   "dane_po_zaokragleniu": 0.4,
   "zgodne": true
  },
  "minuty_przegladu_na_spor": {
   "zalozenia": 46,
   "dane_po_zaokragleniu": 46,
   "zgodne": true
  }
 },
 "wariant_A": {
  "q": 1.0,
  "koszt_dzis_pln": 287193.6448274201,
  "w_tym_przegrane_dzis_pln": 263844.1448274201,
  "w_tym_przeglad_pln": 23349.5,
  "koszt_z_dowodem_pln": 76193.17836827195,
  "korzysc_roczna_pln": 211000.46645914816,
  "zwrot_miesiecy": 1.9905169265647868,
  "prog_oplacalnosci_przegranych_przy_dowodzie": 0.3464469573561272
 },
 "wariant_B": {
  "q": 0.79,
  "koszt_dzis_pln": 287193.6448274201,
  "w_tym_przegrane_dzis_pln": 263844.1448274201,
  "w_tym_przeglad_pln": 23349.5,
  "koszt_z_dowodem_pln": 120503.27632469307,
  "korzysc_roczna_pln": 166690.36850272707,
  "zwrot_miesiecy": 2.5196416791959324,
  "prog_oplacalnosci_przegranych_przy_dowodzie": 0.33236194623556814
 },
 "q_z_operacji": {
  "licznik_dokladny": 158,
  "operacje": 200
 },
 "sprawdziany": {
  "W6": {
   "obalil": false
  },
  "W7": {
   "zwrot_miesiecy_B": 2.5196416791959324,
   "obalil": false
  }
 }
}
```
