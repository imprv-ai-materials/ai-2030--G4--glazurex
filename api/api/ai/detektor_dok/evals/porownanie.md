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
| Liczenie palet v2d (`v2d_augmentacja`) | test_grupowy_v2 | 0,987 (0,973 do 0,997) | 0,879 (0,847 do 0,903) | 0,996 | 0,993 | 0,997 | 0,964 | 0,958 | 0,754 | 0,972 | 0,832 |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | test_grupowy_v2 | 0,987 (0,972 do 0,997) | 0,884 (0,856 do 0,905) | 0,994 | 0,991 | 0,997 | 0,966 | 0,957 | 0,753 | 0,980 | 0,845 |
| Liczenie palet v4 (`v4_onnx`) | test_grupowy_v2 | 0,988 (0,973 do 0,997) | 0,881 (0,848 do 0,906) | 0,994 | 0,993 | 0,996 | 0,968 | 0,966 | 0,765 | 0,959 | 0,834 |

## test_grupowy_zespol: test podziału grupowego (90 klatek, 18 nagrań), ramki zespołu (v1)

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2a (`v2a_zespol`) | test_grupowy_zespol | 0,907 (0,868 do 0,954) | 0,814 (0,774 do 0,862) | 0,996 | 0,677 | 0,996 | 0,960 | 0,957 | 0,481 | 0,976 | 0,844 |
| Liczenie palet v2c (`v2c_grupowy`) | test_grupowy_zespol | 0,863 (0,808 do 0,937) | 0,786 (0,733 do 0,853) | 0,995 | 0,491 | 0,997 | 0,969 | 0,965 | 0,379 | 0,964 | 0,838 |

## test_losowy_v2: test podziału losowego (90 klatek z 63 nagrań), ramki v2

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2b (`v2b_losowy`) | test_losowy_v2 | 0,993 (0,987 do 0,999) | 0,901 (0,891 do 0,913) | 0,999 | 0,975 | 1,000 | 0,999 | 0,965 | 0,747 | 0,995 | 0,899 |

## test_noc: test nocny `data/wideo/test_noc` (60 klatek, 12 nagrań), dokładne ramki

| Wersja | Zbiór oceny | mAP50 (95%) | mAP50-95 (95%) | AP50 paleta | AP50 karton | AP50 wozek_widlowy | AP50 osoba | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2c (`v2c_grupowy`) | test_noc | 0,989 (0,976 do 0,999) | 0,924 (0,900 do 0,945) | 0,995 | 0,969 | 0,991 | 1,000 | 0,981 | 0,863 | 0,966 | 0,887 |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | test_noc | 0,984 (0,972 do 0,997) | 0,921 (0,901 do 0,940) | 0,990 | 0,972 | 0,978 | 0,998 | 0,978 | 0,848 | 0,969 | 0,890 |
| Liczenie palet v2d (`v2d_augmentacja`) | test_noc | 0,987 (0,973 do 0,997) | 0,904 (0,882 do 0,926) | 0,988 | 0,969 | 0,991 | 1,000 | 0,975 | 0,833 | 0,959 | 0,848 |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | test_noc | 0,983 (0,962 do 0,998) | 0,910 (0,882 do 0,932) | 0,995 | 0,963 | 0,980 | 0,996 | 0,977 | 0,829 | 0,970 | 0,866 |

## test_grupowy_v2 według oświetlenia nagrania (te same wyniki zdjęć)

| Wersja | Oświetlenie | Klatki | Nagrania | mAP50 | mAP50-95 | AP50-95 paleta | AP50-95 karton | AP50-95 wozek_widlowy | AP50-95 osoba |
|---|---|---|---|---|---|---|---|---|---|
| Liczenie palet v2a (`v2a_zespol`) | dzien | 60 | 12 | 0,983 | 0,885 | 0,958 | 0,726 | 0,988 | 0,867 |
| Liczenie palet v2a (`v2a_zespol`) | noc | 15 | 3 | 1,000 | 0,878 | 0,939 | 0,750 | 0,942 | 0,883 |
| Liczenie palet v2a (`v2a_zespol`) | pod_slonce | 5 | 1 | 1,000 | 0,936 | 0,984 | 0,823 | 1,000 | – |
| Liczenie palet v2a (`v2a_zespol`) | mokra_posadzka | 10 | 2 | 1,000 | 0,839 | 0,975 | 0,718 | 0,959 | 0,703 |
| Liczenie palet v2c (`v2c_grupowy`) | dzien | 60 | 12 | 0,985 | 0,886 | 0,962 | 0,749 | 0,983 | 0,850 |
| Liczenie palet v2c (`v2c_grupowy`) | noc | 15 | 3 | 0,999 | 0,886 | 0,960 | 0,782 | 0,942 | 0,861 |
| Liczenie palet v2c (`v2c_grupowy`) | pod_slonce | 5 | 1 | 0,994 | 0,938 | 0,979 | 0,853 | 0,983 | – |
| Liczenie palet v2c (`v2c_grupowy`) | mokra_posadzka | 10 | 2 | 1,000 | 0,847 | 0,987 | 0,778 | 0,879 | 0,744 |
| Liczenie palet v2a (`v2a_zespol`, ziarno 1) | dzien | 60 | 12 | 0,980 | 0,870 | 0,961 | 0,733 | 0,971 | 0,815 |
| Liczenie palet v2a (`v2a_zespol`, ziarno 1) | noc | 15 | 3 | 0,997 | 0,862 | 0,933 | 0,735 | 0,950 | 0,830 |
| Liczenie palet v2a (`v2a_zespol`, ziarno 1) | pod_slonce | 5 | 1 | 1,000 | 0,938 | 0,946 | 0,868 | 1,000 | – |
| Liczenie palet v2a (`v2a_zespol`, ziarno 1) | mokra_posadzka | 10 | 2 | 1,000 | 0,852 | 0,980 | 0,761 | 0,979 | 0,688 |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | dzien | 60 | 12 | 0,982 | 0,885 | 0,966 | 0,748 | 0,980 | 0,847 |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | noc | 15 | 3 | 1,000 | 0,884 | 0,953 | 0,777 | 0,961 | 0,847 |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | pod_slonce | 5 | 1 | 1,000 | 0,932 | 0,956 | 0,839 | 1,000 | – |
| Liczenie palet v2c (`v2c_grupowy`, ziarno 1) | mokra_posadzka | 10 | 2 | 1,000 | 0,839 | 0,991 | 0,751 | 0,945 | 0,669 |
| Liczenie palet v2d (`v2d_augmentacja`) | dzien | 60 | 12 | 0,984 | 0,885 | 0,963 | 0,741 | 0,988 | 0,846 |
| Liczenie palet v2d (`v2d_augmentacja`) | noc | 15 | 3 | 0,998 | 0,878 | 0,927 | 0,756 | 0,959 | 0,872 |
| Liczenie palet v2d (`v2d_augmentacja`) | pod_slonce | 5 | 1 | 1,000 | 0,932 | 0,945 | 0,851 | 1,000 | – |
| Liczenie palet v2d (`v2d_augmentacja`) | mokra_posadzka | 10 | 2 | 1,000 | 0,835 | 0,985 | 0,775 | 0,888 | 0,692 |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | dzien | 60 | 12 | 0,983 | 0,879 | 0,961 | 0,729 | 0,984 | 0,840 |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | noc | 15 | 3 | 0,999 | 0,894 | 0,924 | 0,773 | 0,972 | 0,908 |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | pod_slonce | 5 | 1 | 1,000 | 0,943 | 0,963 | 0,867 | 1,000 | – |
| Liczenie palet v2d (`v2d_augmentacja`, ziarno 1) | mokra_posadzka | 10 | 2 | 1,000 | 0,888 | 0,976 | 0,784 | 0,953 | 0,841 |
| Liczenie palet v4 (`v4_onnx`) | dzien | 60 | 12 | 0,985 | 0,886 | 0,964 | 0,751 | 0,981 | 0,846 |
| Liczenie palet v4 (`v4_onnx`) | noc | 15 | 3 | 1,000 | 0,885 | 0,962 | 0,785 | 0,933 | 0,859 |
| Liczenie palet v4 (`v4_onnx`) | pod_slonce | 5 | 1 | 0,997 | 0,927 | 0,960 | 0,831 | 0,991 | – |
| Liczenie palet v4 (`v4_onnx`) | mokra_posadzka | 10 | 2 | 1,000 | 0,837 | 0,988 | 0,781 | 0,860 | 0,718 |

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
 },
 "D6": {
  "wartosc": -0.020460751709311498,
  "od": -0.02975625661062931,
  "do": -0.010186945265666202,
  "nagrania": 12,
  "klatki": 60,
  "werdykt": "obalił"
 },
 "D7": {
  "wartosc": -0.0013884410717152074,
  "od": -0.010237457120784197,
  "do": 0.006244168795597199,
  "nagrania": 12,
  "klatki": 60,
  "werdykt": "nie obalił"
 },
 "D8": {
  "v2c": 0.9210318551421611,
  "v2d": 0.9103210445325558,
  "roznica": -0.010710810609605326,
  "werdykt": "obalił"
 },
 "D9": {
  "v2c": 0.8827503226412622,
  "v4_onnx": 0.8810480492933135,
  "roznica": -0.0017022733479487018,
  "werdykt": "nie obalił"
 }
}
```
