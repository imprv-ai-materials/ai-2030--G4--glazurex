"""Strumień zdarzeń ryzyka: cechy aktywnego modelu liczone online w Redis (opis: docs/c2_strumien.md).

- `wiadomosci.py`: rodzaje wiadomości, czas w mikrosekundach, budowa wiadomości z glazurex.duckdb;
- `stan.py`: stan cech w Redis (liczniki prędkości, historia konta) i cechy zdarzenia ze stanu sprzed jego chwili;
- `rozruch.py`: stan na początek strumienia z historii w hurtowni;
- `konsument.py`: konsument tematu `ryzyko.strumien`, zapisuje cechy każdego zdarzenia;
- `graf_w_tle.py`: graf powiązań kont, migawka cech grafu co 15 minut czasu zdarzeń;
- `producent.py`: odtwarza zdarzenia z wybranego okresu (domyślnie Q1 2026) w przyspieszonym tempie;
- `odtworzenie.py`: całość po kolei (rozruch, graf, konsument, producent, porównanie);
- `zgodnosc.py`: porównanie cech online z tabelami `cechy_zdarzen` i `cechy_grafu`.
"""
