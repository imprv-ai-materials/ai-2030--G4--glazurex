"""Lista segmentów do importu w Mailo: plik CSV z kolumnami `id_czlonka`, `segment`, `grupa`.

Format: UTF-8 bez BOM, przecinek, nagłówek w pierwszym wierszu, końce linii LF, jeden członek na wiersz, wiersze
posortowane po `id_czlonka`. Plik zapisujemy obok i podmieniamy na końcu, więc przerwany zapis nie zostawia połowy
listy pod właściwą nazwą. Pliki leżą w `eksport/mailo/` w katalogu głównym repozytorium (poza gitem), nigdy w `data/`.
"""

import hashlib
from pathlib import Path

import pandas as pd

from api.adapters.db.polaczenie import KATALOG_DANYCH, KATALOG_GLOWNY

KOLUMNY = ("id_czlonka", "segment", "grupa")
KATALOG_EKSPORTU = KATALOG_GLOWNY / "eksport" / "mailo"


def sciezka_listy(miesiac: str, katalog: Path = KATALOG_EKSPORTU) -> Path:
    """Plik listy dla miesiąca RRRR-MM, np. eksport/mailo/segmenty_2026-09.csv."""
    return Path(katalog) / f"segmenty_{miesiac}.csv"


def zapisz_liste(lista: pd.DataFrame, sciezka: Path) -> dict:
    """Zapisuje listę w formacie importu Mailo; zwraca ścieżkę, liczbę wierszy i SHA-256 pliku."""
    sciezka = Path(sciezka)
    if KATALOG_DANYCH.resolve() in sciezka.resolve().parents:
        raise ValueError(f"{sciezka}: data/ jest tylko do odczytu (CLAUDE.md, zasada 1).")
    brakujace = [k for k in KOLUMNY if k not in lista.columns]
    if brakujace:
        raise ValueError(f"Lista nie ma kolumn {brakujace}.")
    wiersze = lista[list(KOLUMNY)]
    if wiersze.isna().any().any():
        raise ValueError("Lista ma puste wartości; Mailo wymaga segmentu i grupy dla każdego członka.")
    if wiersze["id_czlonka"].duplicated().any():
        raise ValueError("Członek występuje na liście więcej niż raz.")
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    roboczy = sciezka.with_name(sciezka.name + ".zapis")
    wiersze.sort_values("id_czlonka").to_csv(roboczy, index=False, encoding="utf-8", lineterminator="\n")
    roboczy.replace(sciezka)
    return {"plik": str(sciezka), "wiersze": len(wiersze), "sha256": hashlib.sha256(sciezka.read_bytes()).hexdigest()}
