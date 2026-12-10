# Porównanie wersji detektora przy doku (Liczenie palet v2)

Wygenerowane przez `api/api/ai/detektor_dok/evals/porownanie.py`. Raport: `docs/c4_detektor_v2.md`.
W nawiasie przedział 95% z bootstrapu po nagraniach (2 000 losowań). Wersje porównujemy tylko w obrębie
tego samego zbioru oceny.

## test_grupowy_v2: test podziału grupowego (90 klatek, 18 nagrań), ramki v2

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2a (`v2a_zespol`) | test_grupowy_v2 | 0,986 (0,970 do 0,996) | 0,878 (0,853 do 0,898) | 0,996 | 0,991 | 0,996 | 0,960 | 0,957 | 0,737 | 0,976 | 0,844 |
| Liczenie palet v2c (`v2c_grupowy`) | test_grupowy_v2 | 0,988 (0,974 do 0,998) | 0,883 (0,851 do 0,907) | 0,995 | 0,993 | 0,997 | 0,969 | 0,965 | 0,765 | 0,964 | 0,838 |
| Liczenie palet v2a (`v2a_zespol`, ziarno 1) | test_grupowy_v2 | 0,983 (0,963 do 0,995) | 0,867 (0,835 do 0,892) | 0,995 | 0,992 | 0,989 | 0,954 | 0,957 | 0,745 | 0,968 | 0,799 |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | test_grupowy_v2 | 0,986 (0,969 do 0,996) | 0,882 (0,853 do 0,902) | 0,995 | 0,991 | 0,994 | 0,963 | 0,967 | 0,761 | 0,974 | 0,825 |

## test_grupowy_zespol: test podziału grupowego (90 klatek, 18 nagrań), ramki zespołu (v1)

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2a (`v2a_zespol`) | test_grupowy_zespol | 0,907 (0,868 do 0,954) | 0,814 (0,774 do 0,862) | 0,996 | 0,677 | 0,996 | 0,960 | 0,957 | 0,481 | 0,976 | 0,844 |
| Liczenie palet v2c (`v2c_grupowy`) | test_grupowy_zespol | 0,863 (0,808 do 0,937) | 0,786 (0,733 do 0,853) | 0,995 | 0,491 | 0,997 | 0,969 | 0,965 | 0,379 | 0,964 | 0,838 |

## test_losowy_v2: test podziału losowego (90 klatek z 63 nagrań), ramki v2

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2b (`v2b_losowy`) | test_losowy_v2 | 0,993 (0,987 do 0,999) | 0,901 (0,891 do 0,913) | 0,999 | 0,975 | 1,000 | 0,999 | 0,965 | 0,747 | 0,995 | 0,899 |

## Sprawdziany

```json
{
 "D1": {
  "wartosc": 0.027991195871563734,
  "od": 0.014254182976410842,
  "do": 0.04567979425334098,
  "nagrania": 18,
  "klatki": 90,
  "werdykt": "nie obalił"
 },
 "D2": {
  "paleta": {
   "wartosc": 0.007619986664408662,
   "od": -0.0009707228487777775,
   "do": 0.01617486657060334,
   "nagrania": 18,
   "klatki": 90
  },
  "wozek_widlowy": {
   "wartosc": -0.011655856385795582,
   "od": -0.029052737132080196,
   "do": 0.002778703750388673,
   "nagrania": 18,
   "klatki": 90
  },
  "osoba": {
   "wartosc": -0.006247630980034891,
   "od": -0.051097758441990035,
   "do": 0.0281346538437335,
   "nagrania": 18,
   "klatki": 90
  },
  "werdykt": "nie obalił"
 },
 "D3": {
  "v2a": 0.7451766663704741,
  "v2c": 0.7607542256964113,
  "roznica": 0.015577559325937185,
  "werdykt": "nie obalił"
 },
 "D4": {
  "najwieksza_roznica": 0.0,
  "oceny_z_inna_liczba_zdjec": [],
  "werdykt": "nie obalił"
 },
 "D5": {
  "udzial_klatek_testu_z_nagraniem_w_treningu": 0.9555555555555556,
  "werdykt": "obalił",
  "para_map50_95": {
   "wartosc": 0.0005419320861743682,
   "od": -0.014065684224297732,
   "do": 0.016918760178975104,
   "nagrania": 22,
   "klatki": 28
  }
 }
}
```
