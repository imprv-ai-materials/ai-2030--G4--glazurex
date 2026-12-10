# Wady płytek: porównanie wersji na zbiorach testowych

Generuje `api/api/ai/wady_model/evals/porownanie.py` z `wyniki_porownanie.json` (nie edytować ręcznie). Każdą wersję
oceniamy na zbiorze testowym raz (CLAUDE.md, zasada 1). Klasa zdjęcia to klasa o najwyższym p, bez progu. W nawiasach
przedział 95% z bootstrapu po zdjęciach (1000 losowań, ziarno 2026).

- **Accuracy**: odsetek zdjęć z właściwą klasą (6 klas).
- **Macro-F1**: średnia F1 sześciu klas; każda klasa waży tyle samo.
- **Recall krytycznych**: ile zdjęć pęknięć i odprysków model nazwał dowolną wadą (nie `ok`).
- **Odsetek do kontrolera**: ile płytek dobrych (`ok`) model oznaczył jako wadę, czyli odesłał do kontrolera bez
  potrzeby. Na taśmie dobre płytki to zdecydowana większość, więc ta liczba wyznacza obciążenie kontrolera.

Accuracy, macro-F1 i recall krytycznych liczymy zawsze na sześciu klasach z instrukcji (`KLASY`), także dla wersji
z nową klasą (`v3_al`). Na test_nowa (linia 3: dobre płytki i nakłucia szkliwa) te miary nic nie mówią; nową klasę
opisują tabele szczegółowe i `docs/c3_nowa_wada.md`.

Raporty: `docs/c3_test_a.md` (v1, test_A), `docs/c3_skrot.md` (v1, test_B), `docs/c3_v2_augmentacja.md` (v2),
`docs/c3_aktywne_uczenie.md` (v3 i kontrola losowa), `docs/c3_nowa_wada.md` (v3_al, test_nowa), `docs/c3_edge.md`
(v4_onnx: v3_al w ONNX fp32 i int8). Wiersze wszystkich produktów: `evals/porownanie.md` w katalogu głównym.

| Wersja | Zbiór testowy | Accuracy | Macro-F1 | Recall krytycznych | Odsetek do kontrolera |
|---|---|---|---|---|---|
| Wady płytek v1 (`v1_transfer`) | test_A (440 zdjęć) | 0,820 (0,784–0,855) | 0,772 (0,723–0,814) | 73 z 80: 91,2% (85,0%–97,1%) | 18 z 240: 7,5% (4,4%–11,2%) |
| Wady płytek v1, sama głowica (`v1_linear_probe`) | test_A (440 zdjęć) | 0,648 (0,602–0,693) | 0,523 (0,465–0,574) | 60 z 80: 75,0% (65,5%–84,4%) | 41 z 240: 17,1% (12,1%–21,7%) |
| Wady płytek v2 (`v2_augmentacja`) | test_A (440 zdjęć) | 0,818 (0,782–0,850) | 0,711 (0,667–0,753) | 75 z 80: 93,8% (87,8%–98,7%) | 3 z 240: 1,2% (0,0%–2,7%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_A (440 zdjęć) | 0,859 (0,827–0,891) | 0,811 (0,769–0,846) | 78 z 80: 97,5% (93,7%–100,0%) | 9 z 240: 3,8% (1,3%–6,3%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_A (440 zdjęć) | 0,864 (0,830–0,893) | 0,835 (0,794–0,869) | 78 z 80: 97,5% (93,7%–100,0%) | 17 z 240: 7,1% (3,8%–10,6%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_A (440 zdjęć) | 0,818 (0,784–0,852) | 0,765 (0,718–0,804) | 71 z 80: 88,8% (81,5%–94,8%) | 17 z 240: 7,1% (4,3%–10,5%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_A (440 zdjęć) | 0,827 (0,791–0,859) | 0,756 (0,716–0,794) | 79 z 80: 98,8% (95,8%–100,0%) | 15 z 240: 6,2% (3,3%–9,4%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_A (440 zdjęć) | 0,875 (0,843–0,907) | 0,827 (0,787–0,865) | 78 z 80: 97,5% (93,7%–100,0%) | 6 z 240: 2,5% (0,8%–4,8%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_A (440 zdjęć) | 0,857 (0,823–0,886) | 0,793 (0,754–0,831) | 77 z 80: 96,2% (91,7%–100,0%) | 10 z 240: 4,2% (1,9%–6,9%) |
| linia bazowa: zawsze `ok` | test_A (440 zdjęć) | 0,545 (0,498–0,593) | 0,118 (0,111–0,124) | 0 z 80: 0,0% (0,0%–0,0%) | 0 z 240: 0,0% (0,0%–0,0%) |
| Wady płytek v1 (`v1_transfer`) | test_B (600 zdjęć) | 0,675 (0,638–0,712) | 0,501 (0,467–0,535) | 77 z 120: 64,2% (55,8%–72,9%) | 2 z 300: 0,7% (0,0%–1,7%) |
| Wady płytek v2 (`v2_augmentacja`) | test_B (600 zdjęć) | 0,742 (0,708–0,777) | 0,619 (0,586–0,651) | 102 z 120: 85,0% (78,9%–91,3%) | 10 z 300: 3,3% (1,4%–5,5%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_B (600 zdjęć) | 0,687 (0,650–0,723) | 0,521 (0,483–0,555) | 83 z 120: 69,2% (60,9%–77,1%) | 2 z 300: 0,7% (0,0%–1,8%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_B (600 zdjęć) | 0,745 (0,708–0,780) | 0,612 (0,585–0,639) | 104 z 120: 86,7% (80,2%–92,9%) | 9 z 300: 3,0% (1,3%–5,0%) |
| Wady płytek v2, ablacja 1: sama normalizacja (`v2_ablacja_1_normalizacja`) | test_B (600 zdjęć) | 0,690 (0,652–0,727) | 0,515 (0,483–0,546) | 84 z 120: 70,0% (62,1%–78,1%) | 0 z 300: 0,0% (0,0%–0,0%) |
| Wady płytek v2, ablacja 1: sama normalizacja, ziarno 1 (`v2_ablacja_1_normalizacja_ziarno_1`) | test_B (600 zdjęć) | 0,663 (0,625–0,700) | 0,479 (0,442–0,517) | 73 z 120: 60,8% (52,4%–69,6%) | 1 z 300: 0,3% (0,0%–1,0%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy (`v2_ablacja_2_tlo`) | test_B (600 zdjęć) | 0,712 (0,675–0,747) | 0,572 (0,536–0,606) | 91 z 120: 75,8% (68,6%–83,9%) | 6 z 300: 2,0% (0,6%–3,8%) |
| Wady płytek v2, ablacja 2: normalizacja i podmiana taśmy, ziarno 1 (`v2_ablacja_2_tlo_ziarno_1`) | test_B (600 zdjęć) | 0,698 (0,662–0,733) | 0,543 (0,512–0,576) | 81 z 120: 67,5% (59,5%–76,0%) | 4 z 300: 1,3% (0,3%–2,7%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność (`v2_ablacja_3_barwa`) | test_B (600 zdjęć) | 0,732 (0,695–0,767) | 0,593 (0,558–0,625) | 97 z 120: 80,8% (73,9%–87,7%) | 4 z 300: 1,3% (0,3%–2,7%) |
| Wady płytek v2, ablacja 3: normalizacja, podmiana taśmy, barwa i jasność, ziarno 1 (`v2_ablacja_3_barwa_ziarno_1`) | test_B (600 zdjęć) | 0,695 (0,662–0,730) | 0,560 (0,531–0,592) | 92 z 120: 76,7% (69,8%–84,5%) | 16 z 300: 5,3% (3,0%–8,0%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii (`v2_ablacja_4_balans`) | test_B (600 zdjęć) | 0,720 (0,685–0,755) | 0,590 (0,555–0,622) | 93 z 120: 77,5% (70,2%–84,6%) | 11 z 300: 3,7% (1,6%–6,0%) |
| Wady płytek v2, ablacja 4: normalizacja, podmiana taśmy, barwa i jasność, balans linii, ziarno 1 (`v2_ablacja_4_balans_ziarno_1`) | test_B (600 zdjęć) | 0,717 (0,682–0,752) | 0,558 (0,524–0,590) | 90 z 120: 75,0% (67,2%–83,2%) | 1 z 300: 0,3% (0,0%–1,0%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_B (600 zdjęć) | 0,780 (0,745–0,812) | 0,657 (0,624–0,686) | 110 z 120: 91,7% (86,5%–96,4%) | 2 z 300: 0,7% (0,0%–1,7%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_B (600 zdjęć) | 0,750 (0,715–0,787) | 0,665 (0,630–0,699) | 103 z 120: 85,8% (79,6%–91,7%) | 19 z 300: 6,3% (3,6%–9,4%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_B (600 zdjęć) | 0,773 (0,740–0,807) | 0,646 (0,613–0,677) | 107 z 120: 89,2% (83,6%–94,7%) | 0 z 300: 0,0% (0,0%–0,0%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_B (600 zdjęć) | 0,735 (0,702–0,770) | 0,640 (0,607–0,673) | 99 z 120: 82,5% (75,5%–89,2%) | 23 z 300: 7,7% (4,8%–10,8%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | test_B (600 zdjęć) | 0,762 (0,727–0,793) | 0,672 (0,639–0,702) | 107 z 120: 89,2% (83,8%–94,3%) | 20 z 300: 6,7% (4,0%–10,1%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | test_B (600 zdjęć) | 0,762 (0,728–0,795) | 0,648 (0,612–0,681) | 96 z 120: 80,0% (72,6%–87,0%) | 3 z 300: 1,0% (0,0%–2,3%) |
| Wady płytek v4, ONNX (fp32) (`v4_onnx`) | test_B (600 zdjęć) | 0,762 (0,727–0,793) | 0,672 (0,639–0,702) | 107 z 120: 89,2% (83,8%–94,3%) | 20 z 300: 6,7% (4,0%–10,1%) |
| Wady płytek v4, ONNX, wariant int8 (`v4_onnx_int8`) | test_B (600 zdjęć) | 0,463 (0,425–0,507) | 0,353 (0,319–0,388) | 113 z 120: 94,2% (89,7%–98,2%) | 143 z 300: 47,7% (41,8%–53,0%) |
| linia bazowa: zawsze `ok` | test_B (600 zdjęć) | 0,500 (0,460–0,538) | 0,111 (0,105–0,117) | 0 z 120: 0,0% (0,0%–0,0%) | 0 z 300: 0,0% (0,0%–0,0%) |
| Wady płytek v3 (`v3_aktywne_uczenie`) | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,111 (0,092–0,129) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v3, nakłucie szkliwa (`v3_al`) | test_nowa (60 zdjęć) | 0,950 (0,883–1,000) | 0,158 (0,145–0,167) | 0 z 0: –% (–%––%) | 3 z 30: 10,0% (0,0%–22,6%) |
| Wady płytek v3, ziarno 1 (`v3_aktywne_uczenie_ziarno_1`) | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,111 (0,092–0,129) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v3, nakłucie szkliwa, ziarno 1 (`v3_al_ziarno_1`) | test_nowa (60 zdjęć) | 0,983 (0,933–1,000) | 0,164 (0,156–0,167) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v1 (`v1_transfer`) | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,112 (0,092–0,129) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v2 (`v2_augmentacja`) | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,114 (0,094–0,131) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v3, kontrola losowa (`v3_kontrola_losowa`) | test_nowa (60 zdjęć) | 0,483 (0,367–0,600) | 0,111 (0,092–0,128) | 0 z 0: –% (–%––%) | 1 z 30: 3,3% (0,0%–10,7%) |
| Wady płytek v1, ziarno 1 (`v1_transfer_ziarno_1`) | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,111 (0,092–0,129) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
| Wady płytek v2, ziarno 1 (`v2_augmentacja_ziarno_1`) | test_nowa (60 zdjęć) | 0,467 (0,350–0,583) | 0,107 (0,088–0,125) | 0 z 0: –% (–%––%) | 2 z 30: 6,7% (0,0%–17,7%) |
| Wady płytek v3, kontrola losowa, ziarno 1 (`v3_kontrola_losowa_ziarno_1`) | test_nowa (60 zdjęć) | 0,483 (0,367–0,617) | 0,110 (0,091–0,128) | 0 z 0: –% (–%––%) | 1 z 30: 3,3% (0,0%–11,1%) |
| linia bazowa: zawsze `ok` | test_nowa (60 zdjęć) | 0,500 (0,383–0,633) | 0,111 (0,092–0,129) | 0 z 0: –% (–%––%) | 0 z 30: 0,0% (0,0%–0,0%) |
