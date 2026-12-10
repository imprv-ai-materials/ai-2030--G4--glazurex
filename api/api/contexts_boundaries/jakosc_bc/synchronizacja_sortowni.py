"""Synchronizacja stacji wizyjnych na sortowni z serwerem i kolejką Label Studio (funkcja Inngest w `inngest_app.py`).

Stacja (`edge/sortownia/`) działa bez sieci: wyniki trzyma w SQLite, a zdjęcia płytek do kontrolera w katalogu.
Łączy się z nią serwer, gdy jest sieć, w dwóch krokach. Każdy krok można powtórzyć bez skutków ubocznych:

1. `synchronizuj_stacje(adres)`: zabiera ze stacji wyniki bez potwierdzenia (porcjami). Zdjęcia płytek do kontrolera
   i ich nakładki Grad-CAM zapisuje w katalogu centralnym (`GLAZUREX_SORTOWNIA_ZDJECIA`, domyślnie
   `sortownia_zdjecia/` w katalogu głównym; `<stacja>/<id>.<jpg|png>` i `<stacja>/<id>_gradcam.png`; nakładkę
   pokazuje ekran kontrolera w `ui/`). Wyniki zapisuje w `jakosc_operacje.duckdb` (`sortownia_wyniki`; wynik już
   zapisany jest pomijany). Dopiero potem potwierdza je stacji. Gdy stacja nie odpowiada, zwraca
   `stan: brak_polaczenia` bez błędu, a następne uruchomienie zabierze resztę.
2. `utworz_zadania_ls()`: dla zdjęć płytek do kontrolera, które nie mają jeszcze zadania (`sortownia_zadania_ls`),
   zakłada zadania w projekcie Label Studio „Wady płytek: sortownia”. Etykiety i konfiguracja są te same co
   w „Wady płytek” (`stanowisko_oceny.py`), a podpowiedź modelu to tylko podgląd. Label Studio widzi katalog centralny
   tylko do odczytu jako `/label-studio/files/sortownia` (`dev/label_studio/compose.yaml`). Gdy Label Studio nie
   odpowiada, zwraca `stan: brak_polaczenia`, a zadania powstaną przy następnym uruchomieniu.

Nakłucie szkliwa (7. klasa modelu, kandydat) nie ma przycisku w Label Studio. Predykcja pokazuje je jako `inna_wada`,
tak jak odpowiada wtedy Halina (docs/c3_nowa_wada.md).
"""

import json
import os
import re
import threading
import urllib.error
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz_jakosc
from api.adapters.label_studio.klient import BladLabelStudio, KlientLabelStudio, adres_pliku
from api.adapters.sortownia.klient import BrakPolaczenia, KlientStacji, adresy_stacji
from api.contexts_boundaries.jakosc_bc import stanowisko_oceny as so

TYTUL_PROJEKTU = "Wady płytek: sortownia"
PODKATALOG_LS = "sortownia"
NAZWY = {**so.NAZWY, "naklucie_szkliwa": "nakłucie szkliwa (kandydat; oceniaj jako „inna wada”)"}
NA_ODPOWIEDZ = {"naklucie_szkliwa": "inna_wada"}
POPRAWNA_STACJA = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SCHEMAT = """
CREATE TABLE IF NOT EXISTS sortownia_wyniki (
    stacja VARCHAR NOT NULL,
    id VARCHAR NOT NULL,
    czas_przyjecia TIMESTAMP,
    id_zdjecia VARCHAR,
    linia INTEGER,
    id_partii VARCHAR,
    klasa VARCHAR,
    pewnosc DOUBLE,
    p_ok DOUBLE,
    prawdopodobienstwa VARCHAR,
    decyzja VARCHAR,
    klasa_gradcam VARCHAR,
    prog_p_ok DOUBLE,
    prog_zatwierdzony BOOLEAN,
    wersja_modelu VARCHAR,
    sha256_modelu VARCHAR,
    czas_ms DOUBLE,
    plik_centralny VARCHAR,
    odebrano TIMESTAMP,
    PRIMARY KEY (stacja, id)
);
ALTER TABLE sortownia_wyniki ADD COLUMN IF NOT EXISTS plik_gradcam_centralny VARCHAR;
CREATE TABLE IF NOT EXISTS sortownia_zadania_ls (
    stacja VARCHAR NOT NULL,
    id VARCHAR NOT NULL,
    id_projektu INTEGER,
    id_zadania_ls INTEGER,
    utworzono TIMESTAMP,
    PRIMARY KEY (stacja, id)
);
"""
KOLUMNY = (
    "id",
    "czas_przyjecia",
    "id_zdjecia",
    "linia",
    "id_partii",
    "klasa",
    "pewnosc",
    "p_ok",
    "prawdopodobienstwa",
    "decyzja",
    "klasa_gradcam",
    "prog_p_ok",
    "prog_zatwierdzony",
    "wersja_modelu",
    "sha256_modelu",
    "czas_ms",
)


def katalog_zdjec() -> Path:
    return Path(os.environ.get("GLAZUREX_SORTOWNIA_ZDJECIA") or KATALOG_GLOWNY / "sortownia_zdjecia")


_przygotowane: set[tuple[str, str]] = set()
_blokada_schematu = threading.Lock()


def przygotuj_schemat(con: duckdb.DuckDBPyConnection, schemat: str) -> None:
    """Tabele i widoki raz na proces i plik bazy, pod blokadą.

    Równoległe `CREATE OR REPLACE VIEW` albo `ALTER TABLE` w tej samej bazie (np. dwa zapytania panelu naraz) DuckDB
    przerywa konfliktem katalogu (`TransactionException: Catalog write-write conflict`).
    """
    sciezka = con.execute("SELECT path FROM duckdb_databases() WHERE database_name = current_database()").fetchone()[0]
    klucz = (str(sciezka), schemat)
    with _blokada_schematu:
        if klucz not in _przygotowane:
            con.execute(schemat)
            _przygotowane.add(klucz)


def polacz() -> duckdb.DuckDBPyConnection:
    con = polacz_jakosc()
    przygotuj_schemat(con, SCHEMAT)
    return con


def zapisz_wyniki(con: duckdb.DuckDBPyConnection, stacja: str, wiersze: list[dict]) -> int:
    """Wyniki stacji w `sortownia_wyniki`; już zapisane pomija. Zwraca liczbę nowych."""
    juz = {
        r[0]
        for r in con.execute(
            "SELECT id FROM sortownia_wyniki WHERE stacja = ? AND id IN (SELECT unnest(?))",
            [stacja, [w["id"] for w in wiersze]],
        ).fetchall()
    }
    nowe = [w for w in wiersze if w["id"] not in juz]
    teraz = datetime.now()
    for w in nowe:
        wartosci = [w.get(k) for k in KOLUMNY]
        wartosci[KOLUMNY.index("prawdopodobienstwa")] = json.dumps(w["prawdopodobienstwa"])
        con.execute(
            f"INSERT OR IGNORE INTO sortownia_wyniki (stacja, {', '.join(KOLUMNY)}, plik_centralny,"
            f" plik_gradcam_centralny, odebrano) VALUES (?, {', '.join('?' * len(KOLUMNY))}, ?, ?, ?)",
            [stacja, *wartosci, w.get("plik_centralny"), w.get("plik_gradcam_centralny"), teraz],
        )
    return len(nowe)


def synchronizuj_stacje(
    adres: str,
    klient: KlientStacji | None = None,
    polaczenie: Callable[[], duckdb.DuckDBPyConnection] = polacz,
    katalog: Path | None = None,
    porcja: int = 200,
    max_porcji: int = 50,
) -> dict:
    """Krok 1: wyniki i zdjęcia niepewne ze stacji na serwer, potem potwierdzenie stacji."""
    klient = klient or KlientStacji(adres)
    katalog = katalog or katalog_zdjec()
    wynik = {"adres": adres, "stacja": None, "pobrane": 0, "nowe": 0, "zdjecia": 0, "potwierdzone": 0}
    try:
        stacja = klient.zdrowie()["stacja"]
        if not POPRAWNA_STACJA.match(stacja):
            raise ValueError(f"Nazwa stacji {stacja!r} spoza [A-Za-z0-9_-]: nie użyjemy jej jako katalogu.")
        wynik["stacja"] = stacja
        for _ in range(max_porcji):
            wiersze = klient.oczekujace(porcja)
            if not wiersze:
                break
            for w in wiersze:
                if w["decyzja"] != "do_kontrolera" or not w.get("plik_zdjecia"):
                    continue
                cel = katalog / stacja / f"{w['id']}{Path(w['plik_zdjecia']).suffix}"
                if not cel.exists():
                    cel.parent.mkdir(parents=True, exist_ok=True)
                    cel.write_bytes(klient.plik(w["id"], "zdjecie"))
                    wynik["zdjecia"] += 1
                w["plik_centralny"] = cel.relative_to(katalog).as_posix()
                if w.get("plik_gradcam"):
                    mapa = katalog / stacja / f"{w['id']}_gradcam.png"
                    if not mapa.exists():
                        mapa.write_bytes(klient.plik(w["id"], "gradcam"))
                    w["plik_gradcam_centralny"] = mapa.relative_to(katalog).as_posix()
            with polaczenie() as con:
                wynik["nowe"] += zapisz_wyniki(con, stacja, wiersze)
            wynik["pobrane"] += len(wiersze)
            wynik["potwierdzone"] += klient.potwierdz([w["id"] for w in wiersze])
            if len(wiersze) < porcja:
                break
    except BrakPolaczenia as blad:
        return wynik | {"stan": "brak_polaczenia", "blad": str(blad)}
    return wynik | {"stan": "ok"}


def przygotuj_projekt(klient: KlientLabelStudio) -> int:
    """Projekt „Wady płytek: sortownia” z magazynem zdjęć z katalogu centralnego; zakłada brakujące."""
    projekt = next((p for p in klient.projekty() if p["title"] == TYTUL_PROJEKTU), None)
    if projekt is None:
        projekt = klient.utworz_projekt(
            {
                "title": TYTUL_PROJEKTU,
                "description": "Płytki, które stacja na sortowni skierowała do kontrolera (kontekst jakosc_bc).",
                "label_config": so.KONFIGURACJA,
                "expert_instruction": so.INSTRUKCJA,
                "show_instruction": True,
                "maximum_annotations": 1,
            }
        )
    if not any(m["path"].endswith(f"/{PODKATALOG_LS}") for m in klient.magazyny_lokalne(projekt["id"])):
        klient.utworz_magazyn_lokalny(projekt["id"], PODKATALOG_LS, "Zdjęcia ze stacji na sortowni (tylko do odczytu)")
    return int(projekt["id"])


def podpowiedz(p: dict[str, float], model: str) -> str:
    najlepsze = sorted(p.items(), key=lambda kv: -kv[1])[:3]
    return f"Model {model}: " + " · ".join(f"{NAZWY.get(k, k)} {round(100 * v)}%" for k, v in najlepsze)


def zadanie_ls(w: dict) -> dict:
    """Zadanie Label Studio dla wyniku stacji (wiersz `sortownia_wyniki`) z podpowiedzią modelu."""
    p = json.loads(w["prawdopodobienstwa"]) if isinstance(w["prawdopodobienstwa"], str) else w["prawdopodobienstwa"]
    odpowiedz = NA_ODPOWIEDZ.get(w["klasa"], w["klasa"])
    linia = "?" if w.get("linia") is None else int(w["linia"])
    return {
        "data": {
            "obraz": adres_pliku(f"{PODKATALOG_LS}/{w['plik_centralny']}"),
            "stacja": w["stacja"],
            "id_wyniku": w["id"],
            "id_zdjecia": w.get("id_zdjecia"),
            "linia": linia,
            "naglowek": f"{w['stacja']} · linia {linia} · {w.get('id_zdjecia') or w['id']} · {w['czas_przyjecia']}",
            "podpowiedz": podpowiedz(p, w["wersja_modelu"]),
        },
        "predictions": [
            {
                "model_version": w["wersja_modelu"],
                "score": round(float(w["pewnosc"]), 6),
                "result": so.wynik_wyboru(odpowiedz),
            }
        ],
    }


def _brak_polaczenia(blad: BladLabelStudio) -> bool:
    przyczyna = blad.__cause__
    return isinstance(przyczyna, urllib.error.URLError) and not isinstance(przyczyna, urllib.error.HTTPError)


def utworz_zadania_ls(
    klient: KlientLabelStudio | None = None,
    polaczenie: Callable[[], duckdb.DuckDBPyConnection] = polacz,
    limit: int = 500,
) -> dict:
    """Krok 2: zadania Label Studio dla zdjęć płytek do kontrolera, które jeszcze ich nie mają."""
    with polaczenie() as con:
        brak = con.execute(
            """
            SELECT w.* FROM sortownia_wyniki w
            LEFT JOIN sortownia_zadania_ls z USING (stacja, id)
            WHERE w.decyzja = 'do_kontrolera' AND w.plik_centralny IS NOT NULL AND z.id IS NULL
            ORDER BY w.czas_przyjecia, w.id LIMIT ?
            """,
            [limit],
        ).df()
    if brak.empty:
        return {"stan": "ok", "nowe_zadania": 0}
    wiersze = brak.astype(object).where(brak.notna(), None).to_dict("records")
    try:
        klient = klient or KlientLabelStudio()
        id_projektu = przygotuj_projekt(klient)
        ids = klient.importuj(id_projektu, [zadanie_ls(w) for w in wiersze])
    except BladLabelStudio as blad:
        if _brak_polaczenia(blad):
            return {"stan": "brak_polaczenia", "blad": str(blad), "nowe_zadania": 0}
        raise
    teraz = datetime.now()
    with polaczenie() as con:
        con.executemany(
            "INSERT OR IGNORE INTO sortownia_zadania_ls VALUES (?, ?, ?, ?, ?)",
            [[w["stacja"], w["id"], id_projektu, int(i), teraz] for w, i in zip(wiersze, ids)],
        )
    return {"stan": "ok", "nowe_zadania": len(ids), "projekt": id_projektu}


def synchronizuj_wszystkie() -> dict:
    """Obie części po kolei, bez Inngest (ręcznie): `python -m api.contexts_boundaries.jakosc_bc.synchronizacja_…`."""
    return {"stacje": [synchronizuj_stacje(a) for a in adresy_stacji()], "label_studio": utworz_zadania_ls()}


if __name__ == "__main__":
    print(json.dumps(synchronizuj_wszystkie(), ensure_ascii=False, indent=1, default=str))
