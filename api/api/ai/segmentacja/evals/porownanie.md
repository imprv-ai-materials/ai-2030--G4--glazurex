# Porównanie wersji segmentacji

Plik generuje `api/api/ai/segmentacja/evals/porownanie.py` (nie edytuj ręcznie). Raport: `docs/c1_rfm.md`.
Wiersze w `evals/porownanie.md` w katalogu głównym repozytorium to oficjalna historia wersji (zasada 4).

Silhouette (od −1 do 1, wyżej lepiej) liczymy na losowej próbce 20 000 członków (ziarno 0), a Davies-Bouldina
(od 0 w górę, niżej lepiej) na całym zbiorze. Liczby da się porównać tylko w obrębie jednej kolumny:
`surowe` to R, F, M w swoich jednostkach (przestrzeń v1), a `log_std` to R, log1p(F), log1p(M)
po standaryzacji (przestrzeń v2). Każda wersja wypada lepiej w przestrzeni, w której się uczyła.

Wspólny zbiór oceny: `rfm` t0 = 2026-09-30 bez kont technicznych: 213 916 członków (wszystkich w `rfm`: 214 000, kont technicznych: 84).

| Wersja | Katalog | Cechy | Konta techniczne | Zbiór oceny | Silhouette, surowe | Silhouette, log_std | Davies-Bouldin, surowe | Davies-Bouldin, log_std | Liczebności klastrów (od największego) |
|---|---|---|---|---|---|---|---|---|---|
| Segmentacja v1 | `v1_rfm_surowe` | R, F, M bez skalowania | w klastrach (wszystkie 84) | własny: wszystkie 214 000 członków | 0,727 | – | – | – | 191 173 / 22 678 / 62 / 45 / 42 |
| Segmentacja v1 | `v1_rfm_surowe` | R, F, M bez skalowania | w klastrach; tu pominięte | wspólny | 0,726 | 0,156 | 0,466 | 1,499 | 191 173 / 22 678 / 62 / 3 |
| Segmentacja v2 | `v1_rfm_log` | R, log1p(F), log1p(M), standaryzacja | odłożone, segment −1 (84) | wspólny | −0,102 | 0,307 | 10,313 | 0,999 | 60 363 / 56 230 / 54 781 / 38 422 / 4 120 |
