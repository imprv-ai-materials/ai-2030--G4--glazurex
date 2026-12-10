"""Rundy celowane oceny zdjęć w Label Studio: Halina ocenia zbiór wskazany regułą (linia, okres, strumień), a nie
wybrany przez model (kontekst jakosc_bc; docs/c3_nowa_wada.md).

Uruchomienie z katalogu głównego repozytorium (Label Studio: `poetry run pypyr start_label_studio`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.rundy_celowane --symulacja-haliny
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.rundy_celowane --stan

Zestawy (`ZESTAWY`), wszystkie z pojemnika „do decyzji” w puli, po `NA_RUNDE` zdjęć na rundę:
- `celowane_l3_od_2026-08-01`: wszystkie zdjęcia z linii 3 od 2026-08-01 (od tego dnia linia 3 ma szkliwo dostawcy
  SZ-3, `erp_partie`) poza partiami test_nowa, według czasu zdjęcia; ten zestaw sprawdza zgłoszenie „linia 3 od
  zmiany szkliwa odrzuca więcej plam”. Zdjęcia z partii test_B oceniamy, ale douczanie bierze z nich tylko nową klasę;
- `kontrola_l3_lipiec`: 100 losowych z linii 3 w lipcu 2026 (szkliwo SZ-2), spoza partii test_B i test_nowa;
- `kontrola_l12_od_2026-08-01`: 100 losowych z linii 1 i 2 od 2026-08-01 (szkliwo SZ-1), spoza partii test_B
  i test_nowa. Obie kontrole są punktem odniesienia dla odsetka „inna wada” (sprawdzian D1).
Runda: zdjęcia rundy → p modelu podpowiedzi (`MODEL_PODPOWIEDZI`, tylko podgląd w zadaniu) → zadania w projekcie „Wady
płytek” → ocena (z `--symulacja-haliny` odpowiedzi Haliny tylko dla zdjęć tej rundy, `symulacja_haliny.py`) → odczyt
ocen z Label Studio do `al_anotacje` w `jakosc_operacje.duckdb`, tak samo jak w pętli active learningu. Przebieg
w tabelach `al_*` to nazwa zestawu. Każdy krok sprawdza, czy już się odbył.
"""

import argparse
from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.adapters.label_studio.klient import KlientLabelStudio
from api.ai.wady_model import wczytanie
from api.contexts_boundaries.jakosc_bc import aktywne_uczenie as al
from api.contexts_boundaries.jakosc_bc import stanowisko_oceny as stanowisko

NA_RUNDE = 100
ZIARNO_LOSOWANIA = 2026
MODEL_PODPOWIEDZI = ("v3_aktywne_uczenie", 0, None)
DATA_ZMIANY_SZKLIWA = "2026-08-01"


@dataclass(frozen=True)
class Zestaw:
    opis: str
    warunek: str  # warunek SQL na metadane_zdjec (alias m) w puli, pojemnik „do decyzji”
    bez_partii: tuple[str, ...]  # zbiory testowe, których partie wykluczamy
    losowo: int | None = None  # None: wszystkie zdjęcia według czasu; liczba: tyle losowych


ZESTAWY: dict[str, Zestaw] = {
    "celowane_l3_od_2026-08-01": Zestaw(
        "linia 3 od 2026-08-01 (szkliwo SZ-3), wszystkie, poza partiami test_nowa",
        f"m.linia = 3 AND m.data_czas >= DATE '{DATA_ZMIANY_SZKLIWA}'",
        ("test_nowa",),
    ),
    "kontrola_l3_lipiec": Zestaw(
        "linia 3 w lipcu 2026 (szkliwo SZ-2), 100 losowych, poza partiami test_B i test_nowa",
        f"m.linia = 3 AND m.data_czas < DATE '{DATA_ZMIANY_SZKLIWA}'",
        ("test_B", "test_nowa"),
        losowo=NA_RUNDE,
    ),
    "kontrola_l12_od_2026-08-01": Zestaw(
        "linie 1 i 2 od 2026-08-01 (szkliwo SZ-1), 100 losowych, poza partiami test_B i test_nowa",
        f"m.linia IN (1, 2) AND m.data_czas >= DATE '{DATA_ZMIANY_SZKLIWA}'",
        ("test_B", "test_nowa"),
        losowo=NA_RUNDE,
    ),
}


def zdjecia_zestawu(nazwa: str, con=None) -> pd.DataFrame:
    """Zdjęcia zestawu w kolejności ocen: według czasu zdjęcia albo w kolejności losowania (ziarno 2026)."""
    z = ZESTAWY[nazwa]
    con = con or polacz()
    wykluczone = ", ".join(f"'{s}'" for s in z.bez_partii)
    wiersze = con.execute(f"""
        SELECT m.id_zdjecia, m.sciezka, m.linia, m.strumien, m.id_partii, m.data_czas
        FROM metadane_zdjec m
        WHERE m.zbior = 'pula' AND m.strumien = 'pojemnik_do_decyzji' AND {z.warunek}
          AND m.id_partii NOT IN (SELECT id_partii FROM metadane_zdjec WHERE zbior IN ({wykluczone}))
        ORDER BY m.data_czas, m.id_zdjecia
        """).df()
    if z.losowo is not None:
        los = np.random.default_rng(ZIARNO_LOSOWANIA)
        wiersze = wiersze.iloc[los.choice(len(wiersze), size=z.losowo, replace=False)]
    return wiersze.reset_index(drop=True)


def liczba_rund(nazwa: str) -> int:
    return -(-len(zdjecia_zestawu(nazwa)) // NA_RUNDE)


def krok_wyboru(nazwa: str, runda: int) -> pd.DataFrame:
    """Zdjęcia rundy (kolejne `NA_RUNDE` z zestawu) z p modelu podpowiedzi w `al_oceny_puli` i `al_wybrane`."""
    with al.polacz_tabele() as con:
        wybrane = al._wybrane(con, nazwa, runda)
    if not wybrane.empty:
        return wybrane
    wiersze = zdjecia_zestawu(nazwa).iloc[(runda - 1) * NA_RUNDE : runda * NA_RUNDE].reset_index(drop=True)
    model = al.opis_modelu(*MODEL_PODPOWIEDZI)
    oceny = al.ocen_pule(wczytanie.wczytaj(*MODEL_PODPOWIEDZI), wiersze)
    with al.polacz_tabele() as con:
        con.execute("DELETE FROM al_oceny_puli WHERE przebieg = ? AND runda = ?", [nazwa, runda])
        con.register("oceny_df", oceny.assign(przebieg=nazwa, runda=runda, model=model))
        con.execute(
            f"INSERT INTO al_oceny_puli SELECT przebieg, runda, model, id_zdjecia, {', '.join(al.KOLUMNY_P)},"
            " entropia FROM oceny_df"
        )
        wybor = oceny[["id_zdjecia", "entropia"]].assign(
            pozycja=np.arange(1, len(oceny) + 1),
            przebieg=nazwa,
            runda=runda,
            wybrano=datetime.now().replace(microsecond=0),
        )
        con.register("wybor_df", wybor)
        con.execute(
            "INSERT INTO al_wybrane SELECT przebieg, runda, pozycja, id_zdjecia, entropia, NULL, wybrano FROM wybor_df"
        )
        return al._wybrane(con, nazwa, runda)


def runda(klient: KlientLabelStudio, numery: dict[str, int], nazwa: str, r: int, symulacja: bool) -> str:
    """Jedna runda zestawu; zwraca `gotowa` (oceny już odczytane), `oceniona` albo `czeka na ocenę`."""
    with al.polacz_tabele() as con:
        if con.execute("SELECT count(*) FROM al_anotacje WHERE przebieg = ? AND runda = ?", [nazwa, r]).fetchone()[0]:
            return "gotowa"
    krok_wyboru(nazwa, r)
    wybrane = al.zadania_rundy(klient, numery["projekt"], nazwa, r, al.opis_modelu(*MODEL_PODPOWIEDZI))
    oceny = al.krok_oceny(klient, numery, wybrane, symulacja)
    brak = [n for n, o in oceny.items() if o is None]
    if brak:
        print(f"{nazwa}, runda {r}: czeka na ocenę {len(brak)} z {len(oceny)} zadań w Label Studio.", flush=True)
        return "czeka na ocenę"
    zapis = al.zapisz_oceny(klient, nazwa, r, wybrane, oceny)
    print(f"{nazwa}, runda {r}: oceny z Label Studio {zapis['werdykt'].value_counts().to_dict()}", flush=True)
    return "oceniona"


def wszystkie(symulacja: bool, klient: KlientLabelStudio | None = None) -> dict[str, list[str]]:
    klient = klient or KlientLabelStudio()
    numery = stanowisko.przygotuj(klient)
    stany: dict[str, list[str]] = {}
    for nazwa in ZESTAWY:
        stany[nazwa] = []
        for r in range(1, liczba_rund(nazwa) + 1):
            stany[nazwa].append(runda(klient, numery, nazwa, r, symulacja))
            if stany[nazwa][-1] == "czeka na ocenę":
                break
    return stany


def stan() -> pd.DataFrame:
    with al.polacz_tabele() as con:
        return con.execute(
            """
            SELECT w.przebieg, w.runda, count(*) AS wybrane, count(w.id_zadania_ls) AS zadania_ls,
                   count(a.werdykt) AS ocenione, count_if(a.werdykt = 'inna_wada') AS inna_wada
            FROM al_wybrane w LEFT JOIN al_anotacje a USING (przebieg, id_zdjecia)
            WHERE list_contains(?, w.przebieg)
            GROUP BY ALL ORDER BY ALL
            """,
            [list(ZESTAWY)],
        ).df()


def main() -> None:
    parser = argparse.ArgumentParser(description="Rundy celowane oceny zdjęć w Label Studio.")
    parser.add_argument("--symulacja-haliny", action="store_true", help="Halina ocenia zadania od razu (symulacja)")
    parser.add_argument("--stan", action="store_true", help="tylko stan rund")
    a = parser.parse_args()
    if not a.stan:
        for nazwa, stany in wszystkie(a.symulacja_haliny).items():
            print(f"{nazwa}: {stany}", flush=True)
    print(stan().to_string(index=False))


if __name__ == "__main__":
    main()
