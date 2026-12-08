"""Kolejka analityka na dzień: 100 zgłoszeń, decyzje analityków (etykiety do retreningu) w bazie operacyjnej.

Budowa (`zbuduj`, codziennie po końcu dnia; funkcja Inngest `naduzycia-kolejka-dnia`; dzień z kolejką zostaje,
a kolejki z decyzjami analityków nie podmieniamy nigdy):
1. p, surowy wynik i wkłady cech aktywnej wersji modelu (`ai/fraud_model/current.yaml`, kontrakt `base.py`) dla
   każdego zdarzenia dnia (czas lokalny), z cech w glazurex.duckdb (`cechy_zdarzen`, `cechy_grafu`);
2. decyzja z `decyzja.py`: blokady poza kolejką, 95 zdarzeń z najwyższym p × L (oczekiwaną stratą), remis rozstrzyga
   surowy wynik modelu; warunek kosztu przeglądu tylko raportujemy;
3. eksploracja: 5 zdarzeń wylosowanych spośród przepuszczonych (nie zablokowanych i nie z rankingu), ziarno = dzień
   (RRRRMMDD), wstawionych na losowe miejsca listy; w bazie `eksploracja = true`, na ekranie nic ich nie wyróżnia;
4. dla każdego zgłoszenia trzy powody (`powody.py`) i mini-graf powiązanych kont: konto zdarzenia, obiekty, których
   używało w 30 dniach przed zdarzeniem (paczkomat 7 dni, jak w `ai/fraud_model/graf`), i inne konta, które używały
   tych obiektów w tym samym oknie; konto z etykietą nadużycia sprzed dnia zdarzenia jest oznaczone.

Tabele w `ryzyko_operacje.duckdb` (`adapters/db/polaczenie.polacz_operacje`):
- `kolejka_analityka`: dzień, miejsce na liście, zdarzenie, pola do ekranu i pola tylko do oceny (`eksploracja`,
  `p`, `oczekiwana_strata`, `miejsce_w_rankingu`, `wynik_surowy`), których API nie wydaje;
- `decyzje_analitykow`: kto (analityk z `ryzyko_analitycy`), kiedy (czas lokalny), decyzja (`oszustwo` albo
  `uczciwe`) i powód podany przez analityka; każda decyzja to nowy wiersz, obowiązuje ostatnia.
"""

import json
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz, polacz_operacje
from api.contexts_boundaries.ryzyko_bc import powody as pw
from api.contexts_boundaries.ryzyko_bc.decyzja import decyduj, zdarzenia_okresu
from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji, parametry_decyzji

DECYZJE_ANALITYKA = ("oszustwo", "uczciwe")
STREFA = ZoneInfo("Europe/Warsaw")
OKNO_DNI, OKNO_PACZKOMATU_DNI = 30, 7
MAKS_OBIEKTOW, MAKS_KONT_NA_OBIEKT = 8, 5

SCHEMAT = """
CREATE TABLE IF NOT EXISTS kolejka_analityka (
    dzien DATE NOT NULL,
    pozycja INTEGER NOT NULL,
    id_zdarzenia VARCHAR NOT NULL,
    eksploracja BOOLEAN NOT NULL,
    miejsce_w_rankingu INTEGER,
    p DOUBLE,
    oczekiwana_strata DOUBLE,
    wynik_surowy DOUBLE,
    oplaca_sie_przeglad BOOLEAN,
    typ_zdarzenia VARCHAR,
    rodzaj_zdarzenia VARCHAR,
    kwota_pln DOUBLE,
    metoda_platnosci VARCHAR,
    czas_lokalny TIMESTAMP,
    powody VARCHAR,
    graf VARCHAR,
    wersja_modelu VARCHAR,
    ziarno_eksploracji BIGINT,
    zbudowano TIMESTAMP,
    PRIMARY KEY (dzien, pozycja)
);
CREATE SEQUENCE IF NOT EXISTS decyzje_analitykow_id;
CREATE TABLE IF NOT EXISTS decyzje_analitykow (
    id_decyzji BIGINT PRIMARY KEY DEFAULT nextval('decyzje_analitykow_id'),
    id_zdarzenia VARCHAR NOT NULL,
    dzien_kolejki DATE,
    analityk VARCHAR NOT NULL,
    kiedy TIMESTAMP NOT NULL,
    decyzja VARCHAR NOT NULL CHECK (decyzja IN ('oszustwo', 'uczciwe')),
    powod VARCHAR
);
"""

# Pola zgłoszenia, które widzi analityk (bez p, oczekiwanej straty, miejsca w rankingu i oznaczenia eksploracji).
POLA_EKRANU = (
    "pozycja",
    "id_zdarzenia",
    "typ_zdarzenia",
    "rodzaj_zdarzenia",
    "kwota_pln",
    "metoda_platnosci",
    "czas_lokalny",
    "powody",
    "graf",
)


class BrakKolejki(LookupError):
    """Dla tego dnia nie zbudowano kolejki albo zdarzenia nie ma w żadnej kolejce."""


def utworz_tabele(con) -> None:
    con.execute(SCHEMAT)


def teraz_lokalnie() -> datetime:
    return datetime.now(STREFA).replace(tzinfo=None, microsecond=0)


# ----------------------------------------------------------------------------- budowa


def ziarno_dnia(dzien: date) -> int:
    return int(dzien.strftime("%Y%m%d"))


def wybierz(zdarzenia: pd.DataFrame, par: ParametryDecyzji, dzien: date) -> pd.DataFrame:
    """Lista dnia z decyzji: ranking (95 z najwyższym p × L) i eksploracja na losowych miejscach; kolumna `pozycja`.

    `zdarzenia` ma kolumny wejścia `decyzja.decyduj` (z `wynik_surowy`) i jest z jednego dnia.
    """
    df = decyduj(zdarzenia, par)
    ranking = df[df["decyzja"] == "kolejka"].sort_values("miejsce_w_rankingu")
    rng = np.random.default_rng(ziarno_dnia(dzien))
    przepuszczone = df[df["decyzja"] == "przepusc"].sort_values("id_zdarzenia")
    ile = min(par.eksploracja_dziennie, len(przepuszczone))
    eksploracja = przepuszczone.iloc[np.sort(rng.choice(len(przepuszczone), size=ile, replace=False))]
    n = len(ranking) + ile
    miejsca = set(rng.choice(n, size=ile, replace=False).tolist()) if ile else set()
    kolejne_z_rankingu, kolejne_z_eksploracji = iter(ranking.index), iter(eksploracja.index)
    porzadek = [next(kolejne_z_eksploracji) if i in miejsca else next(kolejne_z_rankingu) for i in range(n)]
    lista = df.loc[porzadek].copy()
    lista["pozycja"] = np.arange(1, n + 1)
    lista["eksploracja"] = lista.index.isin(eksploracja.index)
    return lista


def mini_grafy(con, lista: pd.DataFrame) -> dict[str, dict]:
    """Mini-graf każdego zgłoszenia z tabel `gr_*` (`ai/fraud_model/graf`); wymaga `przygotuj_tabele_grafu`."""
    q = lista[["id_zdarzenia", "czas_lokalny"]].copy()
    con.register("_kolejka", q)
    try:
        konta = con.execute(
            "SELECT q.id_zdarzenia, g.konto FROM _kolejka q JOIN gr_zdarzenia g USING (id_zdarzenia)"
        ).df()
        con.register("_kolejka_konta", konta.merge(q, on="id_zdarzenia"))
        okno = (
            f"CASE WHEN u.rodzaj_obiektu = 'paczkomat' THEN INTERVAL {OKNO_PACZKOMATU_DNI} DAY "
            f"ELSE INTERVAL {OKNO_DNI} DAY END"
        )
        wlasne = con.execute(f"""
            SELECT k.id_zdarzenia, u.obiekt, u.rodzaj_obiektu, max(u.czas) AS ostatnio
            FROM _kolejka_konta k
            JOIN gr_uzycia u ON u.konto = k.konto AND u.czas <= k.czas_lokalny AND u.czas >= k.czas_lokalny - {okno}
            GROUP BY ALL
            """).df()
        con.register("_wlasne", wlasne)
        sasiedzi = con.execute(f"""
            SELECT w.id_zdarzenia, w.obiekt, u.konto, max(u.czas) AS ostatnio
            FROM _wlasne w
            JOIN _kolejka_konta k USING (id_zdarzenia)
            JOIN gr_uzycia u ON u.obiekt = w.obiekt AND u.konto <> k.konto
                 AND u.czas <= k.czas_lokalny AND u.czas >= k.czas_lokalny - {okno}
            GROUP BY ALL
            """).df()
    finally:
        for nazwa in ("_kolejka", "_kolejka_konta", "_wlasne"):
            con.unregister(nazwa)
    oznaczone = _oznaczone_etykiety(con, lista, sasiedzi, konta)
    grafy = {}
    for _, z in konta.iterrows():
        i, konto = z["id_zdarzenia"], z["konto"]
        obiekty = wlasne[wlasne["id_zdarzenia"] == i].sort_values("ostatnio", ascending=False)
        obciete = len(obiekty) > MAKS_OBIEKTOW
        obiekty = obiekty.head(MAKS_OBIEKTOW)
        wezly = [{"id": konto, "rodzaj": "konto", "zdarzenie": True, "etykieta": konto in oznaczone.get(i, set())}]
        krawedzie, widziane = [], {konto}
        for _, o in obiekty.iterrows():
            wezly.append({"id": o["obiekt"], "rodzaj": o["rodzaj_obiektu"], "zdarzenie": False, "etykieta": False})
            krawedzie.append([konto, o["obiekt"]])
            inni = sasiedzi[(sasiedzi["id_zdarzenia"] == i) & (sasiedzi["obiekt"] == o["obiekt"])].sort_values(
                "ostatnio", ascending=False
            )
            obciete = obciete or len(inni) > MAKS_KONT_NA_OBIEKT
            for _, s in inni.head(MAKS_KONT_NA_OBIEKT).iterrows():
                if s["konto"] not in widziane:
                    widziane.add(s["konto"])
                    wezly.append(
                        {
                            "id": s["konto"],
                            "rodzaj": "konto",
                            "zdarzenie": False,
                            "etykieta": s["konto"] in oznaczone.get(i, set()),
                        }
                    )
                krawedzie.append([s["konto"], o["obiekt"]])
        grafy[i] = {"wezly": wezly, "krawedzie": krawedzie, "obciete": bool(obciete)}
    return grafy


def _oznaczone_etykiety(con, lista: pd.DataFrame, sasiedzi: pd.DataFrame, konta: pd.DataFrame) -> dict[str, set]:
    """Dla każdego zgłoszenia: konta grafu (zdarzenia i sąsiednie) z etykietą nadużycia sprzed dnia zdarzenia."""
    pary = pd.concat([konta[["id_zdarzenia", "konto"]], sasiedzi[["id_zdarzenia", "konto"]]]).drop_duplicates()
    pary = pary.merge(lista[["id_zdarzenia", "czas_lokalny"]], on="id_zdarzenia")
    con.register("_pary", pary)
    try:
        z_etykieta = con.execute("""
            SELECT DISTINCT p.id_zdarzenia, p.konto
            FROM _pary p
            JOIN gr_zdarzenia g ON g.konto = p.konto
            JOIN ryzyko_etykiety e ON e.id_zdarzenia = g.id_zdarzenia AND e.data_etykiety < p.czas_lokalny::DATE
            """).df()
    finally:
        con.unregister("_pary")
    wynik: dict[str, set] = {}
    for i, k in z_etykieta.itertuples(index=False):
        wynik.setdefault(i, set()).add(k)
    return wynik


def _cechy_wersji(modul, con, od: str, do: str) -> pd.DataFrame:
    if hasattr(modul.Model, "wczytaj_cechy"):
        return modul.Model.wczytaj_cechy(con, od, do)
    from api.ai.fraud_model.cechy.zapis import wczytaj_cechy

    return wczytaj_cechy(con, od, do)


def dzien_kolejki(dzis: date, koniec_danych: date) -> date:
    """Dzień, którego kolejkę budujemy dziś: wczoraj, ale nie później niż ostatni dzień danych (eksport)."""
    return min(dzis - timedelta(days=1), koniec_danych)


def stan_dnia(operacje, dzien: date) -> dict:
    """Czy kolejka dnia już jest i ile ma decyzji analityków."""
    utworz_tabele(operacje)
    zgloszenia = operacje.execute("SELECT count(*) FROM kolejka_analityka WHERE dzien = $d", {"d": dzien}).fetchone()[0]
    decyzje = operacje.execute(
        "SELECT count(*) FROM decyzje_analitykow WHERE dzien_kolejki = $d", {"d": dzien}
    ).fetchone()[0]
    return {"zgloszenia": int(zgloszenia), "decyzje": int(decyzje)}


def zbuduj(
    dzien: date,
    wersja: str | None = None,
    par: ParametryDecyzji | None = None,
    con=None,
    operacje=None,
    nadpisz: bool = False,
) -> dict:
    """Buduje kolejkę dnia `dzien` i zapisuje ją w `kolejka_analityka`.

    Dzień, który już ma kolejkę, zostaje bez zmian (`pominieto`), chyba że `nadpisz`. Kolejki z decyzjami analityków
    nie podmieniamy nigdy: decyzje dotyczą tej listy, a ukryte pola (eksploracja, p) są potrzebne do oceny.
    """
    from api.ai.fraud_model.aktywny import BrakAktywnegoModelu, aktywna_wersja, daje_prawdopodobienstwo, modul_wersji
    from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import przygotuj_tabele_grafu

    wlasne_operacje = operacje is None
    operacje = operacje or polacz_operacje()
    try:
        stan = stan_dnia(operacje, dzien)
    finally:
        if wlasne_operacje:
            operacje.close()
    if stan["decyzje"]:
        if nadpisz:
            raise ValueError(f"Kolejka {dzien} ma {stan['decyzje']} decyzji analityków; jej nie podmieniamy.")
        return {"dzien": str(dzien), "pominieto": True, "powod": "kolejka z decyzjami analityków", **stan}
    if stan["zgloszenia"] and not nadpisz:
        return {"dzien": str(dzien), "pominieto": True, "powod": "kolejka tego dnia już jest", **stan}

    wersja = wersja or aktywna_wersja()
    modul = modul_wersji(wersja)
    if not daje_prawdopodobienstwo(modul):
        raise BrakAktywnegoModelu(f"{wersja}: priorytet nie jest prawdopodobieństwem, kolejki nie da się ułożyć.")
    wlasne_polaczenie = con is None
    con = con or polacz()
    try:
        par = par or parametry_decyzji(con)
        od, do = str(dzien), str(dzien + timedelta(days=1))
        cechy = _cechy_wersji(modul, con, od, do)
        if cechy.empty:
            raise BrakKolejki(f"W dniu {dzien} nie ma zdarzeń ryzyka (dane kończą się w dniu eksportu).")
        model = modul.Model.wczytaj()
        zdarzenia = zdarzenia_okresu(con, od, do).set_index("id_zdarzenia").loc[cechy.index].reset_index()
        zdarzenia["p"] = model.priorytet(cechy).to_numpy()
        zdarzenia["wynik_surowy"] = model.wynik_surowy(cechy).to_numpy()
        lista = wybierz(zdarzenia, par, dzien)
        lista_cech = cechy.loc[lista["id_zdarzenia"]]
        try:
            wplywy = model.wplyw_cech(lista_cech)
        except NotImplementedError:
            wplywy = None
        przygotuj_tabele_grafu(con)
        grafy = mini_grafy(con, lista)
    finally:
        if wlasne_polaczenie:
            con.close()

    zbudowano = teraz_lokalnie()
    wiersze = []
    for _, z in lista.iterrows():
        i = z["id_zdarzenia"]
        c = {k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in lista_cech.loc[i].items()}
        wplyw = None if wplywy is None else wplywy.loc[i].to_dict()
        powody = [p["tekst"] for p in pw.trzy_powody(c, wplyw, "kolejka")]
        wiersze.append(
            {
                "dzien": dzien,
                "pozycja": int(z["pozycja"]),
                "id_zdarzenia": i,
                "eksploracja": bool(z["eksploracja"]),
                "miejsce_w_rankingu": None if z["eksploracja"] else int(z["miejsce_w_rankingu"]),
                "p": float(z["p"]),
                "oczekiwana_strata": float(z["p_razy_l"]),
                "wynik_surowy": float(z["wynik_surowy"]),
                "oplaca_sie_przeglad": bool(z["oplaca_sie_przeglad"]),
                "typ_zdarzenia": z["typ_zdarzenia"],
                "rodzaj_zdarzenia": c["rodzaj_zdarzenia"],
                "kwota_pln": c["kwota_pln"],
                "metoda_platnosci": c["metoda_platnosci"],
                "czas_lokalny": pd.Timestamp(z["czas_lokalny"]).to_pydatetime(),
                "powody": json.dumps(powody, ensure_ascii=False),
                "graf": json.dumps(grafy.get(i, {"wezly": [], "krawedzie": [], "obciete": False}), ensure_ascii=False),
                "wersja_modelu": wersja,
                "ziarno_eksploracji": ziarno_dnia(dzien),
                "zbudowano": zbudowano,
            }
        )
    tabela = pd.DataFrame(wiersze)
    operacje = operacje if not wlasne_operacje else polacz_operacje()
    try:
        utworz_tabele(operacje)
        operacje.execute("BEGIN TRANSACTION")
        try:
            if stan_dnia(operacje, dzien)["decyzje"]:
                raise ValueError(f"W czasie budowy kolejki {dzien} doszły decyzje analityków; jej nie podmieniamy.")
            operacje.execute("DELETE FROM kolejka_analityka WHERE dzien = $d", {"d": dzien})
            operacje.register("_nowa_kolejka", tabela)
            operacje.execute("INSERT INTO kolejka_analityka BY NAME SELECT * FROM _nowa_kolejka")
            operacje.unregister("_nowa_kolejka")
            operacje.execute("COMMIT")
        except Exception:
            operacje.execute("ROLLBACK")
            raise
    finally:
        if wlasne_operacje:
            operacje.close()
    return {
        "pominieto": False,
        "dzien": str(dzien),
        "wersja_modelu": wersja,
        "zdarzenia_dnia": int(len(zdarzenia)),
        "blokady": int((decyduj(zdarzenia, par)["decyzja"] == "blokada").sum()),
        "z_rankingu": int((~tabela["eksploracja"]).sum()),
        "eksploracja": int(tabela["eksploracja"].sum()),
        "zbudowano": str(zbudowano),
    }


# ----------------------------------------------------------------------------- odczyt i decyzje (API)


def _ostatnie_decyzje(con, ids: list[str]) -> dict[str, dict]:
    if not ids:
        return {}
    df = con.execute(
        """
        SELECT id_zdarzenia, analityk, kiedy, decyzja, powod
        FROM decyzje_analitykow
        WHERE id_zdarzenia IN (SELECT unnest($ids))
        QUALIFY row_number() OVER (PARTITION BY id_zdarzenia ORDER BY kiedy DESC, id_decyzji DESC) = 1
        """,
        {"ids": ids},
    ).df()
    return {
        w.id_zdarzenia: {
            "analityk": w.analityk,
            "kiedy": w.kiedy.to_pydatetime(),
            "decyzja": w.decyzja,
            "powod": w.powod,
        }
        for w in df.itertuples()
    }


def dni(operacje=None) -> list[dict]:
    """Dni z kolejką: liczba zgłoszeń i ile z nich ma już decyzję analityka (od najnowszego)."""
    wlasne = operacje is None
    operacje = operacje or polacz_operacje()
    try:
        utworz_tabele(operacje)
        df = operacje.execute("""
            SELECT k.dzien, count(*) AS zgloszenia, count(d.id_zdarzenia) AS zdecydowane
            FROM kolejka_analityka k
            LEFT JOIN (SELECT DISTINCT id_zdarzenia FROM decyzje_analitykow) d USING (id_zdarzenia)
            GROUP BY 1
            ORDER BY 1 DESC
            """).df()
    finally:
        if wlasne:
            operacje.close()
    return [
        {"dzien": w.dzien.date(), "zgloszenia": int(w.zgloszenia), "zdecydowane": int(w.zdecydowane)}
        for w in df.itertuples()
    ]


def kolejka(dzien: date | None = None, operacje=None) -> dict:
    """Kolejka dnia do ekranu: tylko `POLA_EKRANU` i ostatnia decyzja analityka; domyślnie najnowszy dzień."""
    wlasne = operacje is None
    operacje = operacje or polacz_operacje()
    try:
        utworz_tabele(operacje)
        if dzien is None:
            dzien = operacje.execute("SELECT max(dzien) FROM kolejka_analityka").fetchone()[0]
            if dzien is None:
                raise BrakKolejki("Nie zbudowano jeszcze żadnej kolejki (ryzyko_bc/kolejka.py, funkcja Inngest).")
        df = operacje.execute(
            f"SELECT {', '.join(POLA_EKRANU)}, zbudowano FROM kolejka_analityka WHERE dzien = $d ORDER BY pozycja",
            {"d": dzien},
        ).df()
        if df.empty:
            raise BrakKolejki(f"Dla dnia {dzien} nie ma kolejki.")
        decyzje = _ostatnie_decyzje(operacje, df["id_zdarzenia"].tolist())
    finally:
        if wlasne:
            operacje.close()
    zgloszenia = []
    for w in df.to_dict("records"):
        zgloszenia.append(
            {
                "pozycja": int(w["pozycja"]),
                "id_zdarzenia": w["id_zdarzenia"],
                "typ_zdarzenia": w["typ_zdarzenia"],
                "rodzaj_zdarzenia": w["rodzaj_zdarzenia"],
                "kwota_pln": None if pd.isna(w["kwota_pln"]) else float(w["kwota_pln"]),
                "metoda_platnosci": None if pd.isna(w["metoda_platnosci"]) else w["metoda_platnosci"],
                "czas_lokalny": pd.Timestamp(w["czas_lokalny"]).to_pydatetime(),
                "powody": json.loads(w["powody"]),
                "graf": json.loads(w["graf"]),
                "decyzja": decyzje.get(w["id_zdarzenia"]),
            }
        )
    return {
        "dzien": dzien if isinstance(dzien, date) else pd.Timestamp(dzien).date(),
        "zbudowano": pd.Timestamp(df["zbudowano"].iloc[0]).to_pydatetime(),
        "zgloszenia": zgloszenia,
        "zdecydowane": sum(1 for z in zgloszenia if z["decyzja"]),
    }


def analitycy(con=None) -> list[dict]:
    """Analitycy ryzyka z `ryzyko_analitycy` (glazurex.duckdb)."""
    wlasne = con is None
    con = con or polacz()
    try:
        df = con.execute("SELECT id_analityka, imie FROM ryzyko_analitycy ORDER BY id_analityka").df()
    finally:
        if wlasne:
            con.close()
    return df.to_dict("records")


def zapisz_decyzje(
    id_zdarzenia: str, analityk: str, decyzja: str, powod: str | None, znani_analitycy: set[str], operacje=None
) -> dict:
    """Nowy wiersz `decyzje_analitykow`; zdarzenie musi być w którejś kolejce, analityk w `ryzyko_analitycy`."""
    if decyzja not in DECYZJE_ANALITYKA:
        raise ValueError(f"Decyzja musi być jedną z {DECYZJE_ANALITYKA}.")
    if analityk not in znani_analitycy:
        raise ValueError(f"Nieznany analityk {analityk}; znani: {sorted(znani_analitycy)}.")
    powod = (powod or "").strip() or None
    wlasne = operacje is None
    operacje = operacje or polacz_operacje()
    try:
        utworz_tabele(operacje)
        wiersz = operacje.execute(
            "SELECT max(dzien) FROM kolejka_analityka WHERE id_zdarzenia = $i", {"i": id_zdarzenia}
        ).fetchone()
        if wiersz[0] is None:
            raise BrakKolejki(f"Zdarzenia {id_zdarzenia} nie ma w żadnej kolejce analityka.")
        kiedy = teraz_lokalnie()
        id_decyzji = operacje.execute(
            """
            INSERT INTO decyzje_analitykow (id_zdarzenia, dzien_kolejki, analityk, kiedy, decyzja, powod)
            VALUES ($i, $d, $a, $k, $z, $p)
            RETURNING id_decyzji
            """,
            {"i": id_zdarzenia, "d": wiersz[0], "a": analityk, "k": kiedy, "z": decyzja, "p": powod},
        ).fetchone()[0]
    finally:
        if wlasne:
            operacje.close()
    return {
        "id_decyzji": int(id_decyzji),
        "id_zdarzenia": id_zdarzenia,
        "dzien_kolejki": wiersz[0],
        "analityk": analityk,
        "kiedy": kiedy,
        "decyzja": decyzja,
        "powod": powod,
    }


class ZrodloKolejki:
    """Kolejka i decyzje dla API: baza operacyjna i lista analityków (z glazurex.duckdb, zapamiętana po odczycie)."""

    def __init__(self, sciezka_operacji=None, analitycy: list[dict] | None = None):
        from api.adapters.db.polaczenie import SCIEZKA_OPERACJI

        self.sciezka = sciezka_operacji or SCIEZKA_OPERACJI
        self._analitycy = analitycy

    def _operacje(self):
        return polacz_operacje(self.sciezka)

    def analitycy(self) -> list[dict]:
        if self._analitycy is None:
            self._analitycy = analitycy()
        return self._analitycy

    def kolejka(self, dzien: date | None = None) -> dict:
        with self._operacje() as operacje:
            wynik = kolejka(dzien, operacje)
        wynik["analitycy"] = self.analitycy()
        return wynik

    def dni(self) -> list[dict]:
        with self._operacje() as operacje:
            return dni(operacje)

    def zapisz(self, id_zdarzenia: str, analityk: str, decyzja: str, powod: str | None) -> dict:
        znani = {a["id_analityka"] for a in self.analitycy()}
        with self._operacje() as operacje:
            return zapisz_decyzje(id_zdarzenia, analityk, decyzja, powod, znani, operacje)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Kolejka analityka na dzień (zapis w ryzyko_operacje.duckdb).")
    parser.add_argument("--dzien", required=True, help="RRRR-MM-DD, czas lokalny")
    parser.add_argument("--nadpisz", action="store_true", help="zbuduj od nowa dzień bez decyzji analityków")
    argumenty = parser.parse_args()
    wynik = zbuduj(date.fromisoformat(argumenty.dzien), nadpisz=argumenty.nadpisz)
    print(json.dumps(wynik, ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
