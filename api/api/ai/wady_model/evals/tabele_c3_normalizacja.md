# Tabele C3: normalizacja kolorów (generuje api/api/ai/wady_model/evals/c3_normalizacja.py)

### Kolor karty, pierścienia karty i taśmy przed i po normalizacji (średnie R; G; B)

| Światło | Etap | Zdjęcia | Kwadrat karty | Pierścień karty | Taśma |
|---|---|---|---|---|---|
| zimne (linia 1) | przed | 1150 | 117,2; 117,8; 117,5 | 116,8; 117,5; 118,4 | 58,2; 59,4; 63,5 |
| zimne (linia 1) | po | 1150 | 118,0; 118,0; 118,0 | 117,7; 117,6; 118,9 | 58,5; 59,5; 63,7 |
| ciepłe (linie 2, 3) | przed | 1050 | 91,9; 83,9; 72,6 | 93,4; 83,9; 69,9 | 163,3; 140,7; 108,0 |
| ciepłe (linie 2, 3) | po | 1050 | 118,0; 118,0; 118,0 | 119,9; 117,9; 113,6 | 209,7; 197,8; 175,5 |

### Czy kolor przewiduje linię 1 (zimne) wobec linii 2-3 (N2, N2b, N3)

| Cechy | Etap | AUC krzyżowa | Największe odchylenie kanału między zdjęciami | Reguła progu jasności: trafność | Jasność zimne (min; mediana; max) | Jasność ciepłe (min; mediana; max) |
|---|---|---|---|---|---|---|
| kwadrat karty (z niego mnożniki) | przed | 1,000 | 22,43 | 100,0% | 116,8; 117,6; 118,3 | 84,3; 85,0; 85,7 |
| kwadrat karty (z niego mnożniki) | po | 0,559 | 0,20 | 57,8% | 117,5; 118,0; 118,5 | 117,9; 118,0; 118,1 |
| pierścień karty (N2) | przed | 1,000 | 24,25 | 100,0% | 116,7; 117,4; 118,0 | 84,3; 85,1; 85,8 |
| pierścień karty (N2) | po | 1,000 | 2,81 | 67,5% | 116,9; 117,7; 118,8 | 116,8; 118,0; 119,2 |
| prawa połowa kwadratu, mnożniki z lewej (N2b) | przed | 1,000 | 22,39 | 100,0% | 116,9; 117,6; 118,6 | 84,6; 85,4; 86,3 |
| prawa połowa kwadratu, mnożniki z lewej (N2b) | po | 0,972 | 1,59 | 90,0% | 116,8; 118,0; 119,4 | 117,8; 119,2; 121,1 |
| taśma (N3) | przed | 1,000 | 52,56 | 100,0% | 59,3; 59,5; 61,9 | 141,6; 143,9; 147,0 |
| taśma (N3) | po | 1,000 | 75,58 | 100,0% | 59,3; 59,6; 61,9 | 195,7; 198,9; 204,4 |

### Karta po normalizacji według odległości od krawędzi karty (średnie R; G; B)

| Odległość od krawędzi (px) | Zimne | Ciepłe | Ciepłe − zimne (R; G; B) |
|---|---|---|---|
| 0 | 102,0; 102,0; 104,4 | 133,7; 128,2; 115,2 | 31,7; 26,2; 10,7 |
| 1 | 119,1; 119,0; 120,6 | 122,3; 117,5; 107,5 | 3,2; -1,5; -13,2 |
| 2 | 117,1; 117,0; 118,5 | 120,2; 117,9; 111,4 | 3,1; 0,9; -7,1 |
| 3 | 118,1; 118,0; 119,3 | 118,6; 117,3; 114,4 | 0,6; -0,7; -4,9 |
| 4 | 117,7; 117,7; 118,8 | 118,5; 118,5; 117,8 | 0,8; 0,8; -0,9 |
| 5 | 118,1; 118,1; 118,3 | 117,4; 117,8; 118,7 | -0,7; -0,3; 0,4 |
| 6 | 117,9; 118,0; 118,1 | 117,5; 118,5; 119,2 | -0,4; 0,5; 1,1 |
| 7 | 118,0; 118,0; 118,0 | 117,9; 118,0; 118,8 | -0,1; 0,0; 0,8 |
| 8 | 118,0; 118,0; 117,8 | 118,1; 118,0; 117,6 | 0,2; 0,0; -0,2 |
| 9 | 118,1; 117,9; 117,2 | 118,7; 117,9; 116,6 | 0,6; -0,0; -0,6 |
| 10 | 118,1; 117,9; 117,4 | 119,1; 117,8; 115,7 | 1,0; -0,2; -1,7 |
| 11 | 118,3; 117,7; 118,6 | 119,7; 117,5; 114,7 | 1,4; -0,2; -3,9 |
| 12 | 118,3; 117,7; 118,7 | 120,0; 117,3; 113,5 | 1,7; -0,4; -5,1 |

### Sonda „wada / ok” na walidacji przed i po normalizacji (N6)

| Cechy | Etap | AUC na walidacji (95%) |
|---|---|---|
| taśma i pierścień karty | przed | 0,814 (0,770–0,859) |
| taśma i pierścień karty | po | 0,819 (0,773–0,863) |
| sam pierścień karty | przed | 0,813 (0,769–0,858) |
| sam pierścień karty | po | 0,792 (0,740–0,842) |
| sama taśma | przed | 0,795 (0,745–0,844) |
| sama taśma | po | 0,775 (0,724–0,828) |

### ΔE od wzorca kolekcji według światła: mediana (25.–75. percentyl)

| Klasa | Światło | Zdjęcia | ΔE przed | ΔE po | ΔE po, bez przycięcia do 255 | Średnia przed; po |
|---|---|---|---|---|---|---|
| odchylka_odcienia | zimne (linia 1) | 170 | 10,4 (6,2–13,2) | 5,5 (4,0–7,3) | 6,9 (4,8–8,7) | 10,0; 5,8 |
| odchylka_odcienia | ciepłe (linie 2, 3) | 28 | 3,7 (2,8–7,3) | 3,6 (3,3–5,2) | 5,0 (3,5–6,2) | 5,1; 4,1 |
| ok | zimne (linia 1) | 300 | 9,9 (8,4–13,0) | 4,2 (2,7–5,4) | 5,7 (4,2–7,4) | 9,1; 3,8 |
| ok | ciepłe (linie 2, 3) | 848 | 0,8 (0,5–7,4) | 1,5 (0,9–2,9) | 1,5 (0,9–4,2) | 3,5; 1,9 |

### ΔE od wzorca kolekcji według kolekcji i światła: mediana (25.–75. percentyl)

| Klasa | Kolekcja | Światło | Zdjęcia | ΔE przed | ΔE po | ΔE po, bez przycięcia do 255 |
|---|---|---|---|---|---|---|
| odchylka_odcienia | Beton Loft | ciepłe (linie 2, 3) | 4 | 6,7 (5,9–7,3) | 6,7 (5,7–6,9) | 6,7 (5,8–6,9) |
| odchylka_odcienia | Beton Loft | zimne (linia 1) | 51 | 9,1 (7,7–10,0) | 6,5 (4,9–7,8) | 6,4 (4,9–7,8) |
| odchylka_odcienia | Carrara | ciepłe (linie 2, 3) | 5 | 9,0 (8,9–9,5) | 3,5 (3,5–3,5) | 6,6 (6,1–8,4) |
| odchylka_odcienia | Carrara | zimne (linia 1) | 40 | 12,9 (11,1–14,4) | 7,2 (6,1–8,2) | 8,1 (7,2–9,3) |
| odchylka_odcienia | Dąb Natura | ciepłe (linie 2, 3) | 8 | 3,1 (2,7–3,5) | 4,9 (4,2–5,2) | 4,9 (4,1–5,1) |
| odchylka_odcienia | Grafit | zimne (linia 1) | 39 | 3,8 (2,9–5,1) | 3,8 (3,1–5,2) | 3,8 (3,0–5,1) |
| odchylka_odcienia | Mono Biały | ciepłe (linie 2, 3) | 2 | 10,5 (9,6–11,4) | 2,3 (2,3–2,3) | 6,2 (5,9–6,6) |
| odchylka_odcienia | Mono Biały | zimne (linia 1) | 40 | 13,8 (11,1–15,3) | 5,1 (3,6–6,2) | 8,4 (6,6–9,6) |
| odchylka_odcienia | Terra | ciepłe (linie 2, 3) | 9 | 2,9 (2,5–3,1) | 3,7 (3,3–4,0) | 3,7 (3,3–3,9) |
| ok | Beton Loft | ciepłe (linie 2, 3) | 132 | 5,6 (5,3–5,7) | 3,2 (2,9–3,6) | 3,2 (2,9–3,7) |
| ok | Beton Loft | zimne (linia 1) | 82 | 8,9 (8,8–9,2) | 4,9 (4,7–5,2) | 4,9 (4,7–5,2) |
| ok | Carrara | ciepłe (linie 2, 3) | 115 | 7,8 (7,6–8,3) | 3,5 (3,5–3,5) | 4,6 (4,2–5,0) |
| ok | Carrara | zimne (linia 1) | 69 | 13,2 (12,8–13,7) | 5,9 (5,6–6,2) | 7,3 (7,1–7,6) |
| ok | Dąb Natura | ciepłe (linie 2, 3) | 228 | 0,6 (0,5–0,7) | 1,0 (0,7–1,3) | 1,0 (0,7–1,3) |
| ok | Grafit | zimne (linia 1) | 70 | 0,9 (0,7–1,1) | 0,9 (0,7–1,2) | 0,9 (0,6–1,1) |
| ok | Mono Biały | ciepłe (linie 2, 3) | 113 | 9,1 (8,7–9,5) | 2,3 (2,3–2,3) | 5,4 (5,0–5,7) |
| ok | Mono Biały | zimne (linia 1) | 79 | 13,0 (12,6–13,2) | 3,5 (3,2–3,8) | 7,5 (7,2–7,8) |
| ok | Terra | ciepłe (linie 2, 3) | 260 | 0,5 (0,3–0,7) | 0,9 (0,6–1,2) | 0,9 (0,6–1,2) |

### Dobre płytki tej samej kolekcji pod zimnym i ciepłym światłem (N4, N4b)

| Kolekcja | Etap | Zdjęcia (zimne; ciepłe) | L*; a*; b* zimne | L*; a*; b* ciepłe | ΔE zimne – ciepłe |
|---|---|---|---|---|---|
| Beton Loft | przed | 82; 132 | 60,6; -0,8; 1,2 | 50,6; 1,5; 11,4 | 14,4 |
| Beton Loft | po | 82; 132 | 60,7; -0,4; 1,1 | 68,6; -0,3; 1,6 | 7,8 |
| Beton Loft | po, bez przycięcia do 255 | 82; 132 | 60,7; -0,4; 1,1 | 68,6; -0,2; 1,6 | 7,8 |
| Carrara | przed | 69; 115 | 90,6; -0,4; 1,6 | 76,6; 2,5; 16,9 | 20,9 |
| Carrara | po | 69; 115 | 90,9; 0,1; 1,4 | 100,0; -0,0; 0,1 | 9,2 |
| Carrara | po, bez przycięcia do 255 | 69; 115 | 90,8; 0,1; 1,4 | 102,4; 0,1; 2,4 | 11,6 |
| Mono Biały | przed | 79; 113 | 94,2; -0,4; 0,5 | 79,8; 2,2; 16,8 | 21,8 |
| Mono Biały | po | 79; 113 | 94,4; 0,2; 0,2 | 100,0; -0,0; 0,0 | 5,6 |
| Mono Biały | po, bez przycięcia do 255 | 79; 113 | 94,4; 0,2; 0,2 | 106,8; -0,5; 1,7 | 12,5 |

### AUC „odchyłka odcienia / ok” wyniku ΔE w każdym świetle (N5)

| Światło | Odchyłka; ok | AUC przed (95%) | AUC po (95%) | AUC po, bez przycięcia do 255 (95%) |
|---|---|---|---|---|
| zimne (linia 1) | 170; 300 | 0,535 (0,476–0,588) | 0,716 (0,666–0,765) | 0,643 (0,587–0,693) |
| ciepłe (linie 2, 3) | 28; 848 | 0,674 (0,608–0,737) | 0,862 (0,804–0,917) | 0,823 (0,763–0,882) |

### Piksele płytki przycięte do 255 (średnio; najwięcej na jednym zdjęciu)

| Światło | Kolekcja | Zdjęcia | Przed | Po |
|---|---|---|---|---|
| ciepłe (linie 2, 3) | Beton Loft | 160 | 0,0%; 0,0% | 0,0%; 0,0% |
| ciepłe (linie 2, 3) | Carrara | 132 | 1,3%; 1,9% | 80,9%; 98,2% |
| ciepłe (linie 2, 3) | Dąb Natura | 265 | 0,0%; 0,0% | 0,0%; 0,2% |
| ciepłe (linie 2, 3) | Mono Biały | 128 | 1,7%; 2,0% | 98,4%; 100,0% |
| ciepłe (linie 2, 3) | Terra | 302 | 0,0%; 0,0% | 0,0%; 0,1% |
| zimne (linia 1) | Beton Loft | 330 | 0,0%; 0,0% | 0,0%; 0,0% |
| zimne (linia 1) | Carrara | 279 | 2,9%; 5,0% | 3,5%; 7,5% |
| zimne (linia 1) | Grafit | 281 | 0,0%; 0,0% | 0,0%; 0,0% |
| zimne (linia 1) | Mono Biały | 260 | 3,7%; 7,2% | 4,6%; 17,5% |

### Zdjęcia pominięte w ΔE (maska bez czworokąta)

| Światło | Klasa | Zdjęcia |
|---|---|---|
| ciepłe (linie 2, 3) | odchylka_odcienia | 2 |
| ciepłe (linie 2, 3) | odprysk | 2 |
| ciepłe (linie 2, 3) | ok | 52 |
| ciepłe (linie 2, 3) | pekniecie | 3 |
| ciepłe (linie 2, 3) | plama_szkliwa | 4 |

### Sprawdziany N1-N6 (N2b i N4b dopisane po wynikach)

| # | Wynik | Werdykt |
|---|---|---|
| N1 | {"karta_po_max_odchylka_od_118": 0.48828125, "zdjecia_z_karta_dalej_niz_prog": 0, "odchylenie_jasnosci_pierscienia_max": 3.393305861221712} | nie obalił |
| N2 | {"auc_przed": 1.0, "auc_po": 1.0, "regula_progu_po": 0.675} | obalił |
| N2b | {"auc_przed": 1.0, "auc_po": 0.9720455486542443, "regula_progu_po": 0.8995454545454545} | obalił |
| N3 | {"auc_przed": 1.0, "auc_po": 1.0, "regula_progu_po": 1.0} | obalił |
| N4 | {"delta_e_po": {"Beton Loft": 7.843483129556655, "Carrara": 9.23122464037347, "Mono Biały": 5.634587212147453}} | obalił |
| N4b | {"delta_e_bez_przyciecia": {"Beton Loft": 7.838304837007887, "Carrara": 11.629560369827582, "Mono Biały": 12.524256199082902}} | obalił |
| N5 | {"auc_po": {"zimne (linia 1)": 0.7162549019607843, "ciepłe (linie 2, 3)": 0.8623652291105122}} | nie obalił |
| N6 | {"auc_walidacja_po": 0.819037037037037} | obalił |
