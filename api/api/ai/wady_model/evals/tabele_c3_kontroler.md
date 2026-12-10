# Tabele C3: ekran kontrolera i raport jakości (generuje api/api/ai/wady_model/evals/c3_kontroler.py)

### Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| K1 | Obowiązuje ostatnie kliknięcie | widok i API wobec niezależnego arg_max po czasie kliknięcia | choć jedna różnica | 0 różnic na 20 płytkach (w tym 1 z kilkoma kliknięciami) | nie obalił |
| K2 | Części 1 i 2 raportu liczą to, co zapisano | API wobec niezależnych zapytań na tabelach (bez widoku) | choć jedna różnica | godziny zgodne: tak; różne liczby korekt: brak | nie obalił |
| K3 | Część 3 (audyt) liczy według wzoru | 6 okresów i linii: API wobec jednego niezależnego zapytania SQL | różnica > 1e-9 | największa różnica 0,0e+00 | nie obalił |
| K4 | Stacja wysyła do kontrolera te same płytki co ocena offline | decyzje stacji na pokazie wobec P(ok) < próg z predykcje/v3_al_pula_tasma.csv | choć jedna płytka różna (poza bliższymi progu niż 1e-4) | stacja 92, offline 92 z 3000; różne: 0 | nie obalił |
| K5 | Równoległe zapytania panelu nie kończą się błędem | 64 zapytań naraz (płytki i dni) | choć jedna odpowiedź inna niż 200 | inne niż 200: 0 | nie obalił |
| K6 | Ekran pokazuje właściwe zdjęcie i mapę uwagi | trasa panelu: zdjęcie bajt w bajt jak w puli, mapa PNG 320 × 320, każda płytka | choć jedna płytka niezgodna | niezgodne: 0 z 92 | nie obalił |

### Audyt wyjściowy: API wobec SQL (K3)

| Okres (dni) | Linia | Zatrzymane na 100 (API) | Zatrzymane na 100 (SQL) |
|---|---|---|---|
| 1 | wszystkie | 100,00 | 100,00 |
| 7 | wszystkie | 99,67 | 99,67 |
| 30 | wszystkie | 99,51 | 99,51 |
| 30 | 1 | 99,31 | 99,31 |
| 30 | 2 | 99,55 | 99,55 |
| 30 | 3 | 99,66 | 99,66 |
