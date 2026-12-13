# ai-2030--G4--glazurex

Repozytorium do kursu „Dostrzegaj to, czego inni nie widzą w danych”. Budujemy w nim dla Glazurex S.A. (producent
płytek ceramicznych z Końskich: 3 linie produkcyjne, 42 salony, e-sklep, centrum dystrybucyjne z 20 dokami) cztery
produkty Drugiej pary oczu: segmenty członków Glazurex Club, wykrywanie nadużyć przy płatności, kontrolę jakości ze
zdjęć płytek i liczenie palet z kamer nad dokami.

Na start repozytorium ma tylko dane i narzędzia. Kod, bazę i raporty buduje agent, lekcja po lekcji.

## Strona firmy Glazurex

**[imprv-ai-materials.github.io/ai-2030--G4--glazurex](https://imprv-ai-materials.github.io/ai-2030--G4--glazurex/)**

Zanim napiszesz pierwszy prompt, poznaj firmę. Strona to wewnętrzny katalog wiedzy Glazurexu:

- ludzie i ich role;
- cztery projekty;
- systemy i katalog danych z opisem tabel;
- salony, reguły antyfraudowe i przewoźnicy;
- historia firmy;
- film „Kurs w dwie i pół minuty”.

To ta sama wiedza, którą ma pracownik firmy. Firma, ludzie i systemy są fikcyjne.

Strona leży w `website/`: jeden plik `index.html`, bez budowania i bez serwera, więc możesz też otworzyć go lokalnie w przeglądarce. Workflow `.github/workflows/pages.yml` publikuje ją w GitHub Pages przy każdym pushu do `main`, który zmienia `website/`. Folder jest generowany z materiałów kursu, więc nie edytuj go ręcznie.

## Co tu jest

| Co | Gdzie |
|---|---|
| Strona firmy Glazurex (GitHub Pages) | `website/`, `.github/workflows/pages.yml` |
| Dane Glazurexu (Parquet, zdjęcia płytek, klipy z doków), opis tabel | `data/`, [data/README.md](data/README.md) |
| Skille dla Claude Code (praca krok po kroku, TDD, przegląd kodu, modelowanie domeny…) | `.claude/skills/` |
| Devcontainer: Python 3.12, Poetry, Node 20, pnpm, ffmpeg, Claude Code, serwer Inngest | `.devcontainer/` |
| Zadania pypyr: instalacja, formatowanie, lint, testy | `dev/`, [dev/README.md](dev/README.md) |
| Zależności i ustawienia narzędzi | `pyproject.toml` |

## Budujesz razem ze mną: punkt startowy i własna gałąź

Stan repozytorium sprzed pierwszej lekcji praktycznej oznacza tag **`start`**. Gałąź `main` rośnie razem z kursem:
trafia na nią to, co buduję na nagraniach. Tag `start` się nie zmienia, więc zawsze możesz od niego zacząć.

Pobranie repozytorium i własna gałąź od punktu startowego (dane leżą w Git LFS):

```bash
git clone https://github.com/imprv-ai-materials/ai-2030--G4--glazurex.git
cd ai-2030--G4--glazurex
git lfs install && git lfs pull
git switch -c moja-praca start
```

Pracujesz i robisz commity na gałęzi `moja-praca`. Gałęzi `main` nie zmieniaj: służy do podglądania, jak ten sam
krok wyszedł u mnie.

```bash
git fetch origin                          # pobierz moje najnowsze zmiany
git diff moja-praca origin/main           # porównaj swoją wersję z moją
git switch main && git pull               # obejrzyj moją wersję; z powrotem: git switch moja-praca
```

Każdy prompt z lekcji ma na `main` własny commit, np. `Segmentacja - v1/prompt2`. Stan projektu zaraz po nim:

```bash
git switch --detach ':/Segmentacja - v1/prompt2'
git switch moja-praca                     # z powrotem do swojej pracy
```

Powrót do punktu startowego:

| Chcę… | Polecenie |
|---|---|
| zacząć od nowa i zachować dotychczasową próbę | `git switch -c proba-2 start` |
| wyrzucić zmiany, których nie zapisałem commitem | `git restore . && git clean -fd` |
| cofnąć swoją gałąź do startu, tracąc jej commity | `git reset --hard start && git clean -fd` |

`git clean -fd` usuwa nowe pliki, których git jeszcze nie śledzi (np. wygenerowany kod), ale nie rusza plików
z `.gitignore` (`.venv`, `.env`, baza `glazurex.duckdb`). Najbezpieczniejsza jest pierwsza opcja: nic nie ginie, a do
starej próby wracasz przez `git switch moja-praca`. Jeśli chcesz trzymać swoją pracę na GitHubie, zrób fork
repozytorium i wypchnij do niego swoją gałąź.

## Uruchomienie

Najpierw pobierz repozytorium i dane z Git LFS (polecenia w sekcji wyżej).

**W devcontainerze (zalecane).** Wymagania: Docker Desktop, VS Code z rozszerzeniem Dev Containers.
Otwórz repozytorium w VS Code i wybierz **Dev Containers: Reopen in Container**. Szczegóły i problemy na Windowsie:
[.devcontainer/README.md](.devcontainer/README.md).

**Na hoście.** Wymagania: Python 3.12 z Poetry, ffmpeg (klipy z doków); Node 20+ z pnpm przyda się, gdy powstaną
ekrany w `ui/`.

```bash
poetry install
poetry run pypyr install     # zależności + hooki pre-commit
```

Potem w katalogu repozytorium uruchom `claude`.

Klucze API (model językowy w projekcie Segmentacja, model wizyjno-językowy w projekcie Liczenie palet) trzymaj
w pliku `.env` w katalogu głównym. Plik jest w `.gitignore` i nigdy nie trafia do repozytorium.

## Pierwsza lekcja praktyczna: środowisko i pierwsze zapytanie

W tej lekcji agent przygotowuje wszystko, na czym pracują cztery projekty kursu:

1. `CLAUDE.md`: opis firmy i zasady pracy z danymi;
2. struktura repozytorium: cztery konteksty biznesowe (marketing, ryzyko, jakość, doki), cztery modele (segmentacja,
   nadużycia, wady płytek, detektor przy doku), kod przy urządzeniach w `edge/`, ekrany w `ui/` oraz biblioteki do
   danych (DuckDB, pandas, pyarrow, scikit-learn);
3. `glazurex.duckdb`: jedna baza ze wszystkimi tabelami z `data/` i metadanymi zdjęć i klipów;
4. `docs/pierwsze_zapytanie.md`: liczba wierszy i zakres dat każdej tabeli oraz liczba zdjęć i klipów w każdym zbiorze.

Jedna zasada obowiązuje od pierwszego promptu: **`data/` jest tylko do odczytu**. Wyniki, bazy i raporty
zapisujemy poza tym katalogiem.
