# Wady płytek: porównanie wersji na zbiorach testowych

Generuje `api/api/ai/wady_model/evals/porownanie.py` z `wyniki_porownanie.json` (nie edytować ręcznie). Każdą wersję
oceniamy na zbiorze testowym raz (CLAUDE.md, zasada 1). Klasa zdjęcia to klasa o najwyższym p, bez progu. W nawiasach
przedział 95% z bootstrapu po zdjęciach (1000 losowań, ziarno 2026).

- **Accuracy**: odsetek zdjęć z właściwą klasą (6 klas).
- **Macro-F1**: średnia F1 sześciu klas; każda klasa waży tyle samo.
- **Recall krytycznych**: ile zdjęć pęknięć i odprysków model nazwał dowolną wadą (nie `ok`).
- **Odsetek do kontrolera**: ile płytek dobrych (`ok`) model oznaczył jako wadę, czyli odesłał do kontrolera bez
  potrzeby. Na taśmie dobre płytki to zdecydowana większość, więc ta liczba wyznacza obciążenie kontrolera.

Raporty: `docs/c3_test_a.md` (test_A). Wiersze wszystkich produktów: `evals/porownanie.md` w katalogu głównym.

| Wersja | Zbiór testowy | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera |
|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | test_A (440 zdjęć) | 0,820 (0,784–0,855) | 0,772 (0,723–0,814) | 73 z 80: 91,2% (85,0%–97,1%) | 18 z 240: 7,5% (4,4%–11,2%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A (440 zdjęć) | 0,648 (0,602–0,693) | 0,523 (0,465–0,574) | 60 z 80: 75,0% (65,5%–84,4%) | 41 z 240: 17,1% (12,1%–21,7%) |
| linia bazowa: zawsze `ok` | test_A (440 zdjęć) | 0,545 (0,498–0,593) | 0,118 (0,111–0,124) | 0 z 80: 0,0% (0,0%–0,0%) | 0 z 240: 0,0% (0,0%–0,0%) |
