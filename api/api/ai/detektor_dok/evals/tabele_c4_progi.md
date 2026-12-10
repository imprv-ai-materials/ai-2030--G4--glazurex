# Tabele progów detektora (docs/c4_detektor_v2d.md)

Wygenerowane przez `c4_progi.py`.

## v2c_grupowy: tryby na walidacji (najlepsze progi w trybie)

| Tryb | Suma MAE na klatkę | Próg paleta | Próg karton | Próg wozek_widlowy | Próg osoba |
|---|---|---|---|---|---|
| NMS, IoU 0,3 | 0,289 | 0,55 | 0,10 | 0,85 | 0,55 |
| NMS, IoU 0,4 | 0,222 | 0,40 | 0,10 | 0,85 | 0,55 |
| NMS, IoU 0,5 | 0,189 | 0,40 | 0,30 | 0,85 | 0,55 |
| NMS, IoU 0,6 | 0,144 | 0,40 | 0,30 | 0,85 | 0,60 |
| NMS, IoU 0,7 | 0,133 | 0,40 | 0,25 | 0,85 | 0,60 |
| NMS, IoU 0,8 | 0,122 | 0,40 | 0,45 | 0,85 | 0,60 |
| NMS, IoU 0,9 | 0,256 | 0,40 | 0,65 | 0,85 | 0,60 |
| bez NMS | 0,289 | 0,35 | 0,35 | 0,70 | 0,65 |

## v2c_grupowy: błąd liczby obiektów na klatkę

| Zbiór | Ustawienia | Suma MAE | MAE paleta | MAE karton | MAE wozek_widlowy | MAE osoba |
|---|---|---|---|---|---|---|
| walidacja | wybrane | 0,122 | 0,022 | 0,089 | 0,000 | 0,011 |
| walidacja | domyslne | 0,278 | 0,078 | 0,122 | 0,033 | 0,044 |
| walidacja | stala | 5,133 | 0,944 | 2,867 | 0,811 | 0,511 |
| test_grupowy_v2 | wybrane | 0,256 | 0,067 | 0,078 | 0,067 | 0,044 |
| test_grupowy_v2 | domyslne | 0,244 | 0,067 | 0,067 | 0,067 | 0,044 |
| test_grupowy_v2 | stala | 4,689 | 0,867 | 2,478 | 0,911 | 0,433 |
| test_noc | wybrane | 0,300 | 0,100 | 0,133 | 0,067 | 0,000 |
| test_noc | domyslne | 0,383 | 0,150 | 0,117 | 0,100 | 0,017 |
| test_noc | stala | 4,067 | 0,850 | 2,067 | 0,767 | 0,383 |

## v2d_augmentacja: tryby na walidacji (najlepsze progi w trybie)

| Tryb | Suma MAE na klatkę | Próg paleta | Próg karton | Próg wozek_widlowy | Próg osoba |
|---|---|---|---|---|---|
| NMS, IoU 0,3 | 0,322 | 0,55 | 0,15 | 0,80 | 0,60 |
| NMS, IoU 0,4 | 0,256 | 0,50 | 0,15 | 0,80 | 0,60 |
| NMS, IoU 0,5 | 0,211 | 0,50 | 0,20 | 0,80 | 0,60 |
| NMS, IoU 0,6 | 0,167 | 0,50 | 0,15 | 0,80 | 0,60 |
| NMS, IoU 0,7 | 0,178 | 0,50 | 0,25 | 0,80 | 0,60 |
| NMS, IoU 0,8 | 0,233 | 0,50 | 0,60 | 0,80 | 0,60 |
| NMS, IoU 0,9 | 0,456 | 0,60 | 0,65 | 0,80 | 0,60 |
| bez NMS | 0,433 | 0,40 | 0,55 | 0,50 | 0,40 |

## v2d_augmentacja: błąd liczby obiektów na klatkę

| Zbiór | Ustawienia | Suma MAE | MAE paleta | MAE karton | MAE wozek_widlowy | MAE osoba |
|---|---|---|---|---|---|---|
| walidacja | wybrane | 0,167 | 0,033 | 0,111 | 0,011 | 0,011 |
| walidacja | domyslne | 0,300 | 0,067 | 0,156 | 0,033 | 0,044 |
| walidacja | stala | 5,133 | 0,944 | 2,867 | 0,811 | 0,511 |
| test_grupowy_v2 | wybrane | 0,233 | 0,033 | 0,078 | 0,078 | 0,044 |
| test_grupowy_v2 | domyslne | 0,233 | 0,044 | 0,067 | 0,089 | 0,033 |
| test_grupowy_v2 | stala | 4,689 | 0,867 | 2,478 | 0,911 | 0,433 |
| test_noc | wybrane | 0,400 | 0,083 | 0,217 | 0,083 | 0,017 |
| test_noc | domyslne | 0,500 | 0,217 | 0,167 | 0,100 | 0,017 |
| test_noc | stala | 4,067 | 0,850 | 2,067 | 0,767 | 0,383 |
