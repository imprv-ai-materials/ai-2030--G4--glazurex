# Porównanie wersji Nadużyć

Plik generuje `api/api/ai/fraud_model/evals/porownanie.py` (nie edytuj ręcznie). Raport: `docs/c2_reguly.md`.
Wiersze w `evals/porownanie.md` w katalogu głównym repozytorium to oficjalna historia wersji (zasada 4), a
każda wersja ma przebieg o nazwie swojego katalogu w eksperymencie MLflow `fraud` (`zapis_mlflow.py`).

Okres testowy: Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny), etykiety `ryzyko_etykiety` w stanie na 2026-09-30. W okresie jest 127 181 zdarzeń z 90 dni i 225 nadużyć z etykietą o wartości 323 588,49 zł. Okres służy tylko do oceny, nie do strojenia.

Jak liczymy (szczegóły w opisie `porownanie.py`):

- **Top 100 dziennie**: wszystkie zdarzenia, które wersja blokuje, i do tego w każdym dniu zdarzenia
  o najwyższym priorytecie, aż razem będzie ich 100 (4 analityków po 25 przeglądów).
  Remis na granicy: wartość oczekiwana przy losowej kolejności, stąd ułamki.
- **Złapane nadużycia**: nadużycia z etykietą wśród wybranych zdarzeń, przy założeniu, że analityk rozpoznaje
  każde nadużycie, które dostanie.
- **Recall**: złapane / wszystkie nadużycia okresu. **Precyzja**: złapane / wybrane zdarzenia.
- **Recall ważony wartością**: wartość złapanych / wartość wszystkich nadużyć (`kwota_straty_pln`).
- **Uczciwe blokady**: blokady bez etykiety nadużycia (koszt K każdej: `ryzyko_bc/zalozenia.yaml`).

| Wersja | Okres testowy | Złapane nadużycia w top 100 dziennie | Recall | Precyzja | Recall ważony wartością | Uczciwe blokady |
|---|---|---|---|---|---|---|
| Nadużycia v0 (`v0_reguly`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 41,86 z 225 | 18,6% | 0,46% | 29,8% | 550 |

## Sprawdziany

- **Nadużycia v0 (`v0_reguly`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 564; złapana wartość: 96 451,94 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 41,850 wobec 41,86 (błąd standardowy 0,0631; przedział 2,5.-97,5. percentyla 38-46): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 41,86 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
  - T3, zgodność z prawdziwymi przeglądami: zdarzenia naprawdę zablokowane albo przejrzane w okresie (blokady: 564, przeglądy: 8 474, razem: 9 038) zawierają nadużycia z etykietą: 41, wobec przedziału 38-46 z T1: nie obalił.
