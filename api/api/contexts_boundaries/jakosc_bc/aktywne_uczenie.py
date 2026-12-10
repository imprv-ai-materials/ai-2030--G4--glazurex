"""Active learning modelu wad płytek: rundy wyboru zdjęć z puli, ocena w Label Studio i douczanie (kontekst jakosc_bc).

Uruchomienie z katalogu głównego repozytorium (Label Studio: `poetry run pypyr start_label_studio`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie \\
        --strategia entropia --ziarno 0 --symulacja-haliny
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie --wszystkie --symulacja-haliny
    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie --stan

Przebieg to strategia wyboru × ziarno: `entropia` (active learning, wersja `v3_aktywne_uczenie`) albo `losowo`
(wersja kontrolna `v3_kontrola_losowa`), z ziarnem 0 albo 1; przebieg z ziarnem n startuje od `v2_augmentacja`
z ziarnem n. Każdy przebieg ma `RUNDY` rund po `NA_RUNDE` zdjęć. Runda r:
1. Model po rundzie r − 1 (runda 1: v2 z tym ziarnem) ocenia całą pulę (6 000 zdjęć, p każdej klasy i entropia p);
   zapis w `al_oceny_puli`.
2. Wybór `NA_RUNDE` zdjęć spośród kandydatów: zdjęcia puli spoza partii test_B (`partia_test_b`), jeszcze niewybrane
   w tym przebiegu. `entropia`: najwyższa entropia (remis rozstrzyga `id_zdjecia`); `losowo`: losowanie bez zwracania
   z ziarnem (2026, ziarno, runda). Zapis w `al_wybrane`. Zdjęć z partii test_B nie wybieramy, bo wszystkie 176 partii
   test_B mają też zdjęcia w puli, a douczanie na tych samych partiach zawyżyłoby ocenę na test_B.
3. Zadania w projekcie „Wady płytek” (`stanowisko_oceny.py`) z podpowiedzią modelu z kroku 1.
4. Ocena w Label Studio. Z `--symulacja-haliny` zadania ocenia od razu Halina Mazur (`symulacja_haliny.py`); bez niej
   pętla kończy się komunikatem, dopóki wszystkie zadania rundy nie mają oceny, i wznawia przy kolejnym uruchomieniu.
5. Odczyt ocen z Label Studio do `al_anotacje` (dla obu trybów: model uczy się z tego, co jest w Label Studio).
6. Douczanie w osobnym procesie (`versions/<wersja>/trening.py`) na ocenach z rund 1..r z klasą z `KLASY`
   (`inna_wada` i `nie_wiem` nie uczą); wynik w `al_rundy`, model w artefaktach wersji.
Każdy krok sprawdza, czy już się odbył, więc ponowne uruchomienie kończy przerwany przebieg bez powtarzania kroków.
Tabele leżą w `jakosc_operacje.duckdb` (`polacz_jakosc`), poza gitem.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz, polacz_jakosc
from api.adapters.label_studio.klient import KlientLabelStudio
from api.adapters.pliki import zdjecia
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY, ModelWad
from api.contexts_boundaries.jakosc_bc import stanowisko_oceny as stanowisko
from api.contexts_boundaries.jakosc_bc.symulacja_haliny import ocen_w_label_studio

RUNDY = 3
NA_RUNDE = 100
ZIARNA = (0, 1)
ZIARNO_LOSOWANIA = 2026
PARTIA_OCENY = 256
WERSJA_STARTOWA = "v2_augmentacja"
STRATEGIE = {"entropia": "v3_aktywne_uczenie", "losowo": "v3_kontrola_losowa"}
KOLUMNY_P = [f"p_{k}" for k in KLASY]

SCHEMAT = f"""
CREATE TABLE IF NOT EXISTS al_oceny_puli (
    przebieg VARCHAR, runda INTEGER, model VARCHAR, id_zdjecia VARCHAR,
    {", ".join(f"{k} DOUBLE" for k in KOLUMNY_P)}, entropia DOUBLE,
    PRIMARY KEY (przebieg, runda, id_zdjecia));
CREATE TABLE IF NOT EXISTS al_wybrane (
    przebieg VARCHAR, runda INTEGER, pozycja INTEGER, id_zdjecia VARCHAR, entropia DOUBLE, id_zadania_ls INTEGER,
    wybrano TIMESTAMP, PRIMARY KEY (przebieg, id_zdjecia));
CREATE TABLE IF NOT EXISTS al_anotacje (
    przebieg VARCHAR, runda INTEGER, id_zdjecia VARCHAR, id_zadania_ls INTEGER, id_anotacji_ls INTEGER,
    werdykt VARCHAR, anotator VARCHAR, odczytano TIMESTAMP, PRIMARY KEY (przebieg, id_zdjecia));
CREATE TABLE IF NOT EXISTS al_rundy (
    przebieg VARCHAR, runda INTEGER, wersja VARCHAR, zdjecia_puli_z_klasa INTEGER,
    macro_f1_walidacji_przed DOUBLE, macro_f1_walidacji_po DOUBLE, sekundy DOUBLE, zakonczono TIMESTAMP,
    PRIMARY KEY (przebieg, runda));
"""


def nazwa_przebiegu(strategia: str, ziarno: int) -> str:
    return f"{strategia}_ziarno_{ziarno}"


def model_oceniajacy(strategia: str, ziarno: int, runda: int) -> tuple[str, int, int | None]:
    """(wersja, ziarno, runda) modelu, który ocenia pulę w rundzie `runda`: v2 w rundzie 1, potem runda r − 1."""
    return (WERSJA_STARTOWA, ziarno, None) if runda == 1 else (STRATEGIE[strategia], ziarno, runda - 1)


def opis_modelu(wersja: str, ziarno: int, runda: int | None) -> str:
    return f"{wersja}{'' if runda is None else f' po rundzie {runda}'} (ziarno {ziarno})"


def polacz_tabele():
    con = polacz_jakosc()
    con.execute(SCHEMAT)
    return con


# --------------------------------------------------------------------------------------------------------------------
# Pula, ocena i wybór
# --------------------------------------------------------------------------------------------------------------------


def pula(con=None) -> pd.DataFrame:
    """Zdjęcia puli z linią, strumieniem i znacznikiem partii wspólnej z test_B."""
    con = con or polacz()
    return con.execute("""
        SELECT id_zdjecia, sciezka, linia, strumien, id_partii,
               id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_B') AS partia_test_b
        FROM metadane_zdjec WHERE zbior = 'pula' ORDER BY id_zdjecia
        """).df()


def entropia(p: np.ndarray) -> np.ndarray:
    """Entropia rozkładu p w każdym wierszu (logarytm naturalny; 0 = pewność, ln 6 ≈ 1,79 = równo wszystkie klasy)."""
    return -(p * np.log(np.clip(p, 1e-12, 1.0))).sum(axis=1)


def ocen_pule(model: ModelWad, wiersze: pd.DataFrame, partia: int = PARTIA_OCENY) -> pd.DataFrame:
    """p każdej klasy i entropia dla zdjęć `wiersze` (czytane partiami, żeby 6 000 zdjęć nie leżało naraz w pamięci)."""
    wyniki = []
    for start in range(0, len(wiersze), partia):
        sciezki = wiersze["sciezka"].iloc[start : start + partia]
        wyniki.append(model.prawdopodobienstwa([zdjecia.wczytaj_rgb(s) for s in sciezki]))
        print(f"  ocena puli: {min(start + partia, len(wiersze))} z {len(wiersze)}", end="\r", flush=True)
    print()
    p = np.concatenate(wyniki)
    oceny = pd.DataFrame(p, columns=KOLUMNY_P)
    oceny.insert(0, "id_zdjecia", wiersze["id_zdjecia"].to_numpy())
    oceny["entropia"] = entropia(p)
    return oceny


def wybierz(strategia: str, oceny: pd.DataFrame, kandydaci: set[str], ziarno: int, runda: int, n: int) -> pd.DataFrame:
    """`n` zdjęć z `kandydaci`: najwyższa entropia albo losowanie; kolumny id_zdjecia, entropia, pozycja (1..n)."""
    k = oceny[oceny["id_zdjecia"].isin(kandydaci)].sort_values("id_zdjecia").reset_index(drop=True)
    if len(k) < n:
        raise ValueError(f"Za mało kandydatów: {len(k)} < {n}.")
    if strategia == "entropia":
        wybrane = k.sort_values(["entropia", "id_zdjecia"], ascending=[False, True]).head(n)
    elif strategia == "losowo":
        los = np.random.default_rng([ZIARNO_LOSOWANIA, ziarno, runda])
        wybrane = k.iloc[los.choice(len(k), size=n, replace=False)]
    else:
        raise ValueError(f"Nieznana strategia {strategia!r}.")
    return wybrane[["id_zdjecia", "entropia"]].reset_index(drop=True).assign(pozycja=np.arange(1, n + 1))


# --------------------------------------------------------------------------------------------------------------------
# Runda
# --------------------------------------------------------------------------------------------------------------------


def _wybrane(con, przebieg: str, runda: int) -> pd.DataFrame:
    return con.execute(
        "SELECT * FROM al_wybrane WHERE przebieg = ? AND runda = ? ORDER BY pozycja", [przebieg, runda]
    ).df()


def krok_wyboru(strategia: str, ziarno: int, runda: int) -> pd.DataFrame:
    """Kroki 1-2: ocena puli modelem rundy i wybór zdjęć (albo wybór zapisany wcześniej)."""
    przebieg = nazwa_przebiegu(strategia, ziarno)
    with polacz_tabele() as con:
        wybrane = _wybrane(con, przebieg, runda)
    if not wybrane.empty:
        return wybrane
    wiersze = pula()
    model = opis_modelu(*model_oceniajacy(strategia, ziarno, runda))
    print(f"{przebieg}, runda {runda}: {model} ocenia pulę ({len(wiersze)} zdjęć)", flush=True)
    oceny = ocen_pule(wczytanie.wczytaj(*model_oceniajacy(strategia, ziarno, runda)), wiersze)
    with polacz_tabele() as con:
        con.execute("DELETE FROM al_oceny_puli WHERE przebieg = ? AND runda = ?", [przebieg, runda])
        con.register("oceny_df", oceny.assign(przebieg=przebieg, runda=runda, model=model))
        con.execute(
            f"INSERT INTO al_oceny_puli SELECT przebieg, runda, model, id_zdjecia, {', '.join(KOLUMNY_P)}, entropia"
            " FROM oceny_df"
        )
        juz = {r[0] for r in con.execute("SELECT id_zdjecia FROM al_wybrane WHERE przebieg = ?", [przebieg]).fetchall()}
        kandydaci = set(wiersze.loc[~wiersze["partia_test_b"], "id_zdjecia"]) - juz
        wybor = wybierz(strategia, oceny, kandydaci, ziarno, runda, NA_RUNDE)
        con.register(
            "wybor_df", wybor.assign(przebieg=przebieg, runda=runda, wybrano=datetime.now().replace(microsecond=0))
        )
        con.execute(
            "INSERT INTO al_wybrane SELECT przebieg, runda, pozycja, id_zdjecia, entropia, NULL, wybrano FROM wybor_df"
        )
        return _wybrane(con, przebieg, runda)


def krok_zadan(klient: KlientLabelStudio, id_projektu: int, strategia: str, ziarno: int, runda: int) -> pd.DataFrame:
    """Krok 3: zadania w Label Studio dla wybranych zdjęć bez zadania; zwraca wybrane z numerami zadań."""
    model = opis_modelu(*model_oceniajacy(strategia, ziarno, runda))
    return zadania_rundy(klient, id_projektu, nazwa_przebiegu(strategia, ziarno), runda, model)


def zadania_rundy(klient: KlientLabelStudio, id_projektu: int, przebieg: str, runda: int, model: str) -> pd.DataFrame:
    """Zadania Label Studio dla zdjęć rundy z `al_wybrane` bez zadania, z podpowiedzią z `al_oceny_puli` (`model`).

    Wspólne dla pętli active learningu i rund celowanych (`rundy_celowane.py`).
    """
    with polacz_tabele() as con:
        wybrane = _wybrane(con, przebieg, runda)
        bez_zadania = wybrane[wybrane["id_zadania_ls"].isna()]
        if bez_zadania.empty:
            return wybrane
        p = con.execute(
            f"SELECT id_zdjecia, {', '.join(KOLUMNY_P)} FROM al_oceny_puli WHERE przebieg = ? AND runda = ?",
            [przebieg, runda],
        ).df()
    meta = pula().set_index("id_zdjecia")
    p = p.set_index("id_zdjecia")
    zadania = [
        stanowisko.zadanie(
            {"id_zdjecia": i, **meta.loc[i, ["sciezka", "linia", "strumien"]].to_dict()},
            {k: float(p.loc[i, f"p_{k}"]) for k in KLASY},
            model,
            przebieg,
            runda,
        )
        for i in bez_zadania["id_zdjecia"]
    ]
    numery = klient.importuj(id_projektu, zadania)
    with polacz_tabele() as con:
        for i, numer in zip(bez_zadania["id_zdjecia"], numery):
            con.execute(
                "UPDATE al_wybrane SET id_zadania_ls = ? WHERE przebieg = ? AND id_zdjecia = ?", [numer, przebieg, i]
            )
        print(f"{przebieg}, runda {runda}: {len(numery)} zadań w Label Studio", flush=True)
        return _wybrane(con, przebieg, runda)


def krok_oceny(
    klient: KlientLabelStudio, numery: dict[str, int], wybrane: pd.DataFrame, symulacja: bool
) -> dict[int, dict | None]:
    """Kroki 4-5: (symulowana) ocena Haliny i odczyt ocen z Label Studio dla zadań rundy."""
    numery_zadan = set(wybrane["id_zadania_ls"].astype(int))

    def pobierz() -> list[dict]:
        return [z for z in klient.zadania(numery["projekt"]) if z["id"] in numery_zadan]

    zadania = pobierz()
    if symulacja and ocen_w_label_studio(klient, zadania, numery["halina"]):
        zadania = pobierz()
    if len(zadania) != len(numery_zadan):
        raise RuntimeError(f"W Label Studio brakuje {len(numery_zadan) - len(zadania)} zadań rundy.")
    return {z["id"]: stanowisko.werdykt(z) for z in zadania}


def krok_douczania(strategia: str, ziarno: int, runda: int) -> dict:
    """Krok 6: douczanie w osobnym procesie na ocenach z rund 1..r z klasą z `KLASY`; zwraca opis modelu rundy."""
    przebieg = nazwa_przebiegu(strategia, ziarno)
    with polacz_tabele() as con:
        etykiety = con.execute(
            "SELECT id_zdjecia, werdykt AS etykieta, runda FROM al_anotacje"
            " WHERE przebieg = ? AND runda <= ? AND list_contains(?, werdykt) ORDER BY id_zdjecia",
            [przebieg, runda, list(KLASY)],
        ).df()
    wersja = STRATEGIE[strategia]
    with tempfile.TemporaryDirectory(prefix="al_etykiety_") as katalog:
        plik = Path(katalog) / f"{przebieg}_runda_{runda}.csv"
        etykiety.to_csv(plik, index=False)
        sciezka_api = str(KATALOG_GLOWNY / "api")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join(x for x in (sciezka_api, os.environ.get("PYTHONPATH")) if x)}
        polecenie = [sys.executable, "-m", f"api.ai.wady_model.versions.{wersja}.trening"]
        polecenie += ["--ziarno", str(ziarno), "--runda", str(runda), "--etykiety", str(plik)]
        subprocess.run(polecenie, cwd=KATALOG_GLOWNY, env=env, check=True)
    opis = json.loads(wczytanie.katalog_artefaktow(wersja, ziarno, runda)[1].read_text(encoding="utf-8"))
    with polacz_tabele() as con:
        con.execute("DELETE FROM al_rundy WHERE przebieg = ? AND runda = ?", [przebieg, runda])
        con.execute(
            "INSERT INTO al_rundy VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                przebieg,
                runda,
                wersja,
                len(etykiety),
                opis["historia"][0]["macro_f1_walidacji"],
                opis["historia"][-1]["macro_f1_walidacji"],
                opis["uczenie"]["sekundy"],
                datetime.now().replace(microsecond=0),
            ],
        )
    return opis


def runda(
    klient: KlientLabelStudio, numery: dict[str, int], strategia: str, ziarno: int, r: int, symulacja: bool
) -> str:
    """Jedna runda przebiegu; zwraca stan: `gotowa` (już była), `douczona` albo `czeka na ocenę`."""
    przebieg = nazwa_przebiegu(strategia, ziarno)
    with polacz_tabele() as con:
        if con.execute("SELECT count(*) FROM al_rundy WHERE przebieg = ? AND runda = ?", [przebieg, r]).fetchone()[0]:
            return "gotowa"
    krok_wyboru(strategia, ziarno, r)
    wybrane = krok_zadan(klient, numery["projekt"], strategia, ziarno, r)
    oceny = krok_oceny(klient, numery, wybrane, symulacja)
    brak = [n for n, o in oceny.items() if o is None]
    if brak:
        print(f"{przebieg}, runda {r}: czeka na ocenę {len(brak)} z {len(oceny)} zadań w Label Studio.", flush=True)
        return "czeka na ocenę"
    zapis = zapisz_oceny(klient, przebieg, r, wybrane, oceny)
    licznik = zapis["werdykt"].value_counts().to_dict()
    print(f"{przebieg}, runda {r}: oceny z Label Studio {licznik}", flush=True)
    opis = krok_douczania(strategia, ziarno, r)
    print(
        f"{przebieg}, runda {r}: douczona, macro-F1 walidacji {opis['historia'][0]['macro_f1_walidacji']:.3f}"
        f" → {opis['historia'][-1]['macro_f1_walidacji']:.3f}",
        flush=True,
    )
    return "douczona"


def zapisz_oceny(
    klient: KlientLabelStudio, przebieg: str, r: int, wybrane: pd.DataFrame, oceny: dict[int, dict]
) -> pd.DataFrame:
    """Krok 5: oceny rundy odczytane z Label Studio do `al_anotacje` (z adresem e-mail oceniającego)."""
    uzytkownicy = {str(u["id"]): u["email"] for u in klient.uzytkownicy()}
    zapis = wybrane.assign(
        id_zadania_ls=wybrane["id_zadania_ls"].astype(int),
        id_anotacji_ls=[oceny[int(n)]["id_anotacji"] for n in wybrane["id_zadania_ls"]],
        werdykt=[oceny[int(n)]["werdykt"] for n in wybrane["id_zadania_ls"]],
        anotator=[
            uzytkownicy.get(oceny[int(n)]["anotator"], oceny[int(n)]["anotator"]) for n in wybrane["id_zadania_ls"]
        ],
        odczytano=datetime.now().replace(microsecond=0),
    )
    with polacz_tabele() as con:
        con.execute("DELETE FROM al_anotacje WHERE przebieg = ? AND runda = ?", [przebieg, r])
        con.register("zapis_df", zapis)
        con.execute(
            "INSERT INTO al_anotacje SELECT przebieg, runda, id_zdjecia, id_zadania_ls, id_anotacji_ls, werdykt,"
            " anotator, odczytano FROM zapis_df"
        )
    return zapis


def przebieg_rund(strategia: str, ziarno: int, symulacja: bool, klient: KlientLabelStudio | None = None) -> list[str]:
    klient = klient or KlientLabelStudio()
    numery = stanowisko.przygotuj(klient)
    stany = []
    for r in range(1, RUNDY + 1):
        stan = runda(klient, numery, strategia, ziarno, r, symulacja)
        stany.append(stan)
        if stan == "czeka na ocenę":
            break
    return stany


def stan() -> pd.DataFrame:
    with polacz_tabele() as con:
        return con.execute(
            """
            SELECT w.przebieg, w.runda, count(*) AS wybrane, count(w.id_zadania_ls) AS zadania_ls,
                   count(a.werdykt) AS ocenione, count_if(list_contains(?, a.werdykt)) AS z_klasa,
                   any_value(r.macro_f1_walidacji_po) AS macro_f1_walidacji
            FROM al_wybrane w
            LEFT JOIN al_anotacje a USING (przebieg, id_zdjecia)
            LEFT JOIN al_rundy r ON r.przebieg = w.przebieg AND r.runda = w.runda
            GROUP BY ALL ORDER BY ALL
            """,
            [list(KLASY)],
        ).df()


def main() -> None:
    parser = argparse.ArgumentParser(description="Active learning modelu wad płytek (Label Studio).")
    parser.add_argument("--strategia", choices=list(STRATEGIE))
    parser.add_argument("--ziarno", type=int, choices=ZIARNA)
    parser.add_argument("--wszystkie", action="store_true", help="wszystkie strategie i ziarna")
    parser.add_argument("--symulacja-haliny", action="store_true", help="Halina ocenia zadania od razu (symulacja)")
    parser.add_argument("--stan", action="store_true", help="tylko stan przebiegów")
    a = parser.parse_args()
    if a.stan:
        print(stan().to_string(index=False))
        return
    if a.wszystkie:
        przebiegi = [(s, z) for z in ZIARNA for s in STRATEGIE]
    elif a.strategia is not None and a.ziarno is not None:
        przebiegi = [(a.strategia, a.ziarno)]
    else:
        parser.error("podaj --strategia i --ziarno albo --wszystkie")
    for strategia, ziarno in przebiegi:
        print(
            f"{nazwa_przebiegu(strategia, ziarno)}: {przebieg_rund(strategia, ziarno, a.symulacja_haliny)}", flush=True
        )
    print(stan().to_string(index=False))


if __name__ == "__main__":
    main()
