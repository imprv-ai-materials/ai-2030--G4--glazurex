# Porównanie wersji Nadużyć

Plik generuje `api/api/ai/fraud_model/evals/porownanie.py` (nie edytuj ręcznie). Raporty: `docs/c2_reguly.md` (v0, v1), `docs/c2_anomalie.md` (v2), `docs/c2_lgbm.md` (v3), `docs/c2_przecieki.md` (v3 z grafem i wersje z przeciekiem: nie wdrażać), `docs/c2_decyzja.md` (v4: kalibracja w typach; decyzja kosztowa z `ryzyko_bc` ma własne miary w `wyniki_c2_decyzja.json`).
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
| Nadużycia v2, Isolation Forest (`v2_if`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 65,00 z 225 | 28,9% | 0,72% | 75,7% | 0 |
| Nadużycia v2, autoenkoder (`v2_ae`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 82,00 z 225 | 36,4% | 0,91% | 74,5% | 0 |
| Nadużycia v2, hybryda (`v2_hybryda`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 66,00 z 225 | 29,3% | 0,73% | 75,8% | 95 |
| Nadużycia v3, LightGBM (`v3_lgbm`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 145,00 z 225 | 64,4% | 1,61% | 94,1% | 0 |
| Nadużycia v3, LightGBM z cechami grafu (`v3_lgbm_graf`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 161,00 z 225 | 71,6% | 1,79% | 94,7% | 0 |
| Nadużycia v3, przeciek (a): sąsiedzi z etykietą z eksportu (PRZECIEK - nie wdrażać) (`v3_lgbm_przeciek_sasiedzi`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 160,00 z 225 | 71,1% | 1,78% | 94,4% | 0 |
| Nadużycia v3, przeciek (b): status zamówienia z eksportu (PRZECIEK - nie wdrażać) (`v3_lgbm_przeciek_status`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 173,00 z 225 | 76,9% | 1,92% | 96,1% | 0 |
| Nadużycia v4, LightGBM z grafem, kalibracja izotoniczna w typach (`v4_kalibracja_typow`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 189,48 z 225 | 84,2% | 2,10% | 94,6% | 0 |
| Nadużycia v4, comiesięczny retrening na zdarzeniach starszych niż 120 dni (`v4_retrening`) | Q1 2026 (2026-01-01 – 2026-03-31, czas lokalny) | 190,82 z 225 | 84,8% | 2,12% | 96,0% | 0 |

## Sprawdziany

- **Nadużycia v0 (`v0_reguly`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 564; złapana wartość: 96 451,94 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 41,850 wobec 41,86 (błąd standardowy 0,0631; przedział 2,5.-97,5. percentyla 38-46): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 41,86 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
  - T3, zgodność z prawdziwymi przeglądami: zdarzenia naprawdę zablokowane albo przejrzane w okresie (blokady: 564, przeglądy: 8 474, razem: 9 038) zawierają nadużycia z etykietą: 41, wobec przedziału 38-46 z T1: nie obalił.
- **Nadużycia v2, Isolation Forest (`v2_if`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 244 910,07 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 65,000 wobec 65,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 65-65): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 65,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v2, autoenkoder (`v2_ae`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 241 211,22 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 82,000 wobec 82,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 82-82): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 82,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v2, hybryda (`v2_hybryda`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 102; złapana wartość: 245 246,28 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 66,000 wobec 66,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 66-66): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 66,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v3, LightGBM (`v3_lgbm`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 304 416,52 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 145,000 wobec 145,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 145-145): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 145,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v3, LightGBM z cechami grafu (`v3_lgbm_graf`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 306 357,10 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 161,000 wobec 161,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 161-161): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 161,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v3, przeciek (a): sąsiedzi z etykietą z eksportu (PRZECIEK - nie wdrażać) (`v3_lgbm_przeciek_sasiedzi`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 305 597,30 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 160,000 wobec 160,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 160-160): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 160,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v3, przeciek (b): status zamówienia z eksportu (PRZECIEK - nie wdrażać) (`v3_lgbm_przeciek_status`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 311 051,90 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 173,000 wobec 173,00 (błąd standardowy 0,0000; przedział 2,5.-97,5. percentyla 173-173): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 173,00 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v4, LightGBM z grafem, kalibracja izotoniczna w typach (`v4_kalibracja_typow`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 306 184,19 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 189,457 wobec 189,48 (błąd standardowy 0,0349; przedział 2,5.-97,5. percentyla 188-192): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 189,48 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
- **Nadużycia v4, comiesięczny retrening na zdarzeniach starszych niż 120 dni (`v4_retrening`)**: wybrane zdarzenia: 9 000 (100,00 dziennie), w tym blokady: 0; złapana wartość: 310 675,11 zł.
  - T1, wartość oczekiwana zgodna z losowaniami: średnia z 1 000 losowań 190,773 wobec 190,82 (błąd standardowy 0,0290; przedział 2,5.-97,5. percentyla 189-192): nie obalił.
  - T2, lepiej niż 100 losowych zdarzeń dziennie: 190,82 wobec średnio 15,96 i 97,5. percentyla 24 przy losowym wyborze: nie obalił.
