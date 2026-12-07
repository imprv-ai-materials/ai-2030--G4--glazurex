# Porównanie wersji modeli

Każda oceniona wersja każdego produktu dostaje tu nowy wiersz, także gorsza i porzucona (CLAUDE.md, zasada 4). Starych
wierszy nie zmieniamy. Wersje porównujemy tylko na tym samym zbiorze oceny i tą samą metryką. Zmiana zbioru oceny albo
metryki to nowa linia bazowa w osobnym wierszu.

| Data | Produkt | Wersja | Co się zmieniło | Zbiór oceny | Metryka | Wynik | Linia bazowa | Sprawdzian: werdykt | Decyzja | Raport i kod |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-07 | Segmentacja | Segmentacja v1 (`v1_rfm_surowe`) | pierwsza wersja: k-means z k = 5 na surowych R, F, M z tabeli `rfm`, bez skalowania i bez wyłączania kont (także 84 kart salonowych); domyślne ustawienia scikit-learn 1.9.1, ziarno 0 | `rfm` dla t0 = 2026-09-30, 214 000 członków; silhouette na losowej próbce 20 000 członków (ziarno 0) | silhouette, odległość euklidesowa w surowych R, F, M (porównywalne tylko z wersjami w tej samej przestrzeni cech) | 0,727 | losowy podział o tych samych liczebnościach (20 permutacji etykiet): najwyżej −0,150 | lepsza niż losowa: nie obalił; klastry to nie tylko przedziały M: obalił (ARI z k-means na samym M 0,984); stabilność: obalił (ARI dla ziaren 1-5 od 0,013 do 0,995); każdy klaster co najmniej 1% członków: obalił (3 z 5 poniżej: 42, 45, 62); silhouette na innych próbkach: nie obalił (0,732 i 0,734) | nie awansować, `current.yaml` zostaje `null`; v1 w praktyce dzieli według M (granica około 4 980 zł), a trzy klastry to kilkadziesiąt kont, głównie karty salonowe | `docs/c1_rfm.md` (tabele 11-14); `api/api/ai/segmentacja/versions/v1_rfm_surowe/`; `api/api/ai/segmentacja/evals/ocena.py`; `api/api/ai/segmentacja/evals/wyniki_v1_rfm_surowe.json` |
