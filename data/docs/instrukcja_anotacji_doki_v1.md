# Instrukcja anotacji klatek z kamer nad dokami — wersja 1

Instrukcja dla zespołu anotacji (projekt licznika palet i kartonów, centrum dystrybucyjne). Wersja 1, przygotowana przez dział IT na podstawie przykładów z innych projektów.

## Klasy

| ID | Klasa | Co oznaczamy |
|---|---|---|
| 0 | paleta | paleta EUR z towarem (płytki, ceramika), owinięta folią, z etykietą Glazurex |
| 1 | karton | karton z towarem (umywalka, wanna, armatura, płytki) |
| 2 | wozek_widlowy | wózek widłowy z operatorem |
| 3 | osoba | pracownik w kamizelce odblaskowej |

## Zasady rysowania ramek

1. Oznaczamy każdy obiekt widoczny w co najmniej 30% powierzchni.
2. Ramka ma być ciasna: przylega do skrajnych widocznych punktów obiektu, bez zapasu.
3. Obiekt ucięty krawędzią kadru oznaczamy — ramka kończy się na krawędzi kadru.
4. Obiekt częściowo zasłonięty oznaczamy ramką obejmującą tylko jego widoczną część, jeśli widać co najmniej 30%.
5. Wózek widłowy oznaczamy razem z masztem, bez ładunku na widłach.
6. Osobę oznaczamy od głowy do stóp (widoczna część).
7. Paleta piętrowana (dwie palety jedna na drugiej) to dwie ramki `paleta`.

## Format

- YOLO TXT: jeden plik na klatkę, wiersz `klasa x_środka y_środka szerokość wysokość` (wartości 0–1 względem rozmiaru klatki).
- COCO JSON: jeden plik na zbiór (pole `anotator` w opisie klatki).

## Kontrola jakości

Po każdej partii 50 klatek drugi anotator sprawdza 5 losowych klatek. Rozbieżności zgłaszamy koordynatorowi.
