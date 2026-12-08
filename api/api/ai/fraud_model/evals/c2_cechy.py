"""Sprawdziany i tabele raportu docs/c2_cechy.md: cechy zdarzeń ryzyka (tabela `cechy_zdarzen`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.cechy.zapis
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_cechy

Skrypt czyta bazę tylko do odczytu. Sprawdziany S2 i S3 liczą cechy jeszcze raz na zmienionych kopiach tabel źródłowych
w bazie w pamięci (nic nie zapisują w glazurex.duckdb). Wszystkie liczby raportu trafiają do `wyniki_c2_cechy.json`,
a tabele raportu, które ten kod generuje z tych wyników, do `tabele_c2_cechy.md`.

Sprawdziany zapisane 2026-12-08 przed pierwszym uruchomieniem tego skryptu. Tabela `cechy_zdarzen` była już zapisana
(1 304 030 wierszy), ale jej wartości nie oglądałem. Z wcześniejszych zapytań znałem: kod 59 występuje tylko
w próbach płatności zamówień zablokowanych przez reguły, a zablokowane zamówienia nie mają żadnej próby `ok`;
operacje punktowe mają `id_konta` dzisiejszego konta członka; weryfikacja poleceń z 2025 roku przychodziła najpóźniej
po 45,63 dnia; testy jednostkowe na miniaturze bazy (api/tests/test_cechy_zdarzen.py) przechodzą.

S1. Hipoteza: tabela ma po jednym wierszu na każde zdarzenie od 2024-01-01 (czas lokalny), a cechy są puste dokładnie
    wtedy, kiedy przewiduje katalog.yaml, i mieszczą się w zakresie. Sprawdzian: liczba wierszy i kluczy wobec
    `ryzyko_zdarzenia`; dla każdej reguły pustości liczba zdarzeń, które ją łamią; zakresy (liczniki >= 0, wiek
    >= 0, godzina 0-23, zamówienia w 1 h <= zamówienia w 24 h, iloraz kwoty > 0). Obala: choć jedno naruszenie.
S2. Hipoteza: żadna cecha nie korzysta z danych z chwili późniejszej niż zdarzenie. Sprawdzian: cechy policzone od nowa
    na kopii danych obciętej w chwili C (każda tabela tylko z wierszami sprzed C, daty z kartoteki późniejsze niż dzień
    C wyczyszczone, powiązanie polecenia z transakcją weryfikującą z chwili C lub późniejszej usunięte) wobec tabeli
    `cechy_zdarzen` dla zdarzeń sprzed C. Cztery chwile C: 2024-03-15 18:00, 2025-05-15 12:00, 2026-01-01 00:00,
    2026-09-30 12:00 (czas lokalny). Obala: inna liczba zdarzeń sprzed C albo choć jedna różna wartość (liczby
    rzeczywiste: różnica względna ponad 1e-9).
S3. Hipoteza: żadna cecha nie korzysta z decyzji o zdarzeniu ani z tego, co wiadomo dopiero po nim. Sprawdzian:
    (a) cechy policzone od nowa na kopii, w której wyczyszczono reguły trafione, decyzje reguł i analityków, statusy
    zamówień, kont i członków, saldo punktów, datę blokady, dane przyjęcia zwrotu, usunięto `ryzyko_etykiety`,
    a każdą próbę płatności z kodem 59 zamieniono na próbę przyjętą (`ok`, bez kodu), wobec `cechy_zdarzen` dla
    wszystkich zdarzeń; (b) nazwy tych kolumn i tabel w zapytaniach cech poza komentarzami. Obala: choć jedna różna
    wartość albo choć jedno użycie takiej nazwy.
S4. Hipoteza: zapytania liczą cechy tak, jak opisuje je katalog. Sprawdzian: niezależne przeliczenie w pandas (własne
    przeliczenie UTC na czas lokalny, okna i warunki z opisu katalogu, zdarzenie po zdarzeniu) dla 3 000 losowych
    zdarzeń (po 1 000 każdego typu) i 1 000 losowych zdarzeń spośród tych, które mają choć jedną rzadką wartość (odmowa
    banku, co najmniej 2 karty albo 2 konta, zamówienie z urządzenia w ostatniej godzinie, zmiana adresu na paczkomat,
    polecenie bez weryfikacji, wymiana w 24 h), ziarno 0. Obala: choć jedna różna wartość.
S5. Hipoteza: cechy prędkości i wieku konta mierzą to samo, co bramka liczyła dla reguł RULES-22 (niezależne źródło:
    `reguly_trafione` zapisane w chwili zdarzenia, czytane tylko tutaj). Sprawdzian: zdarzenie trafione regułą wobec
    zdarzenia spełniającego jej warunek na cechach: R01 (kwota > 2 000 zł i wiek konta < 7 dni), R05 (co najmniej
    3 odmowy z urządzenia w 60 min), R06 (co najmniej 2 karty na koncie w 24 h), R12 (raty, wiek konta < 30 dni
    i kwota > 3 000 zł). Liczymy, jaka część trafień reguły spełnia warunek (czułość) i jaka część zdarzeń
    spełniających warunek ma trafienie (precyzja). Obala dla reguły: czułość albo precyzja poniżej 95%.
S6. Hipoteza: liczenie w czasie lokalnym nie zmienia kolejności zdarzeń w żadnej cesze. Ryzyko jest tylko w godzinie
    02:00-02:59 w dniu zmiany czasu na zimowy (ta godzina zdarza się dwa razy, a czas lokalny ich nie rozróżnia) i
    w godzinie 02:00-03:00 w dniu zmiany na letni (godzina, której nie ma; bramka zapisała takie zdarzenia jako 01:00
    UTC, czyli 03:00 czasu lokalnego). Sprawdzian: zdarzenia z tych godzin, dla których w tej samej godzinie tego dnia
    jest inny wiersz dziennika albo próba płatności z tego samego urządzenia albo konta. Obala: choć jedno takie
    zdarzenie (wtedy jego cechy mogą liczyć coś w złej kolejności).
S7. Hipoteza: historia kont w pierwszych tygodniach 2024 jest tak samo pełna jak rok później, choć dziennik zaczyna się
    2023-01-01 (konta e-sklepu) i 2024-01-01 (operacje punktowe). Sprawdzian: odsetek zamówień i odsetek operacji
    punktowych bez wcześniejszej aktywności konta (`wczesniejsze_zdarzenia_konta = 0`) w styczniu 2024 wobec stycznia
    2025 (ten sam miesiąc, bez sezonowości). Obala dla typu: różnica ponad 5 punktów procentowych.

Sprawdzian dopisany po pierwszym uruchomieniu, gdy S6 obalił (20 zdarzeń), więc jego próg zapisałem, znając już
wynik S6; z wydruku par wiedziałem, że wszystkie wyglądają na próby płatności za samo zamówienie:
S6b. Hipoteza: w zdarzeniach wskazanych przez S6 czas lokalny nie zmienia żadnej cechy, bo jedyne wiersze z tej samej
    godziny to próby płatności za samo zamówienie, a te zawsze poprzedzają zapis zamówienia (docs/c2_dane.md, D5).
    Sprawdzian: pary z S6 (zdarzenie, wiersz z tej samej godziny). Obala: choć jedna para, w której wiersz nie jest
    próbą za samo zamówienie zdarzenia, albo choć jedna taka próba, która w czasie lokalnym nie jest wcześniejsza niż
    zamówienie.
Rozbicie zdarzeń spełniających warunek reguły bez jej trafienia (S5, typ i metoda płatności) i przebieg miesięczny
w S7 dopisałem po pierwszym uruchomieniu jako opis; nie zmieniają progów ani werdyktów.
"""

import json
import re
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import SCIEZKA_BAZY, polacz
from api.ai.fraud_model.cechy import zapis as cechy
from api.ai.fraud_model.cechy.zapis import KOLUMNY, opis_kolumn, zapisz_cechy

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_cechy.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_cechy.md"

LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"
CIECIA = ("2024-03-15 18:00:00", "2025-05-15 12:00:00", "2026-01-01 00:00:00", "2026-09-30 12:00:00")
ZIARNO = 0
PROBA_NA_TYP, PROBA_RZADKICH = 1_000, 1_000
PROG_REGUL = 0.95
PROG_POCZATKU_PP = 5.0
DNI_WERYFIKACJI = 46
TABELE_ZRODLOWE = (
    "ryzyko_zdarzenia",
    "club_punkty_operacje",
    "esklep_zamowienia",
    "zwroty",
    "platnosci",
    "esklep_konta",
    "club_czlonkowie",
    "esklep_adresy",
    "sprzedaz_transakcje",
)
# Kolumny i tabele z decyzją o zdarzeniu albo z wiedzą, która przychodzi po nim (S3).
ZAKAZANE = (
    "reguly_trafione",
    "decyzja_regul",
    "przegladniete",
    "decyzja_analityka",
    "id_analityka",
    "czas_przegladu_min",
    "status_zamowienia",
    "status",
    "punkty_saldo",
    "data_blokady",
    "data_przyjecia",
    "waga_zwrotu_kg",
    "wynik_inspekcji",
    "ryzyko_etykiety",
)
KOLUMNY_RZECZYWISTE = ("kwota_pln", "kwota_do_mediany_konta")
REGULY = {
    "R01": "c.kwota_pln > 2000 AND c.wiek_konta_dni < 7",
    "R05": "c.odmowy_urzadzenia_60min >= 3",
    "R06": "c.karty_konta_24h >= 2",
    "R12": "c.metoda_platnosci = 'raty' AND c.wiek_konta_dni < 30 AND c.kwota_pln > 3000",
}


def main() -> None:
    con = polacz()
    wyniki = {
        "s1_kompletnosc": s1_kompletnosc(con),
        "s3b_nazwy_w_zapytaniach": s3b_nazwy_w_zapytaniach(),
        "s4_przeliczenie": s4_przeliczenie(con),
        "s5_reguly": s5_reguly(con),
        "s6_czas_lokalny": s6_czas_lokalny(con),
        "s7_poczatek_danych": s7_poczatek_danych(con),
        "uzasadnienia": uzasadnienia(con),
        "rozklady": rozklady(con),
        "sygnaly": sygnaly(con),
        "kategorie": kategorie(con),
    }
    con.close()
    wyniki["s2_obciecie"] = [s2_obciecie(c) for c in CIECIA]
    wyniki["s3a_bez_decyzji"] = s3a_bez_decyzji()
    wyniki["sprawdziany"] = werdykty(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele_markdown(wyniki), encoding="utf-8")
    for s in wyniki["sprawdziany"]:
        print(f"{s['id']}: {s['werdykt']} ({s['wynik']})")
    print(f"Wyniki: {SCIEZKA_WYNIKOW}, tabele: {SCIEZKA_TABEL}")


# ---------------------------------------------------------------------------------------------------------- S1


def s1_kompletnosc(con) -> dict:
    zdarzenia = con.execute(
        f"SELECT count(*) FROM ryzyko_zdarzenia r WHERE {LOKALNY} >= TIMESTAMP '2024-01-01'"
    ).fetchone()[0]
    wiersze, klucze = con.execute("SELECT count(*), count(DISTINCT id_zdarzenia) FROM cechy_zdarzen").fetchone()
    urz = "r.id_urzadzenia IS NULL"
    pkt = "c.typ_zdarzenia = 'punkty'"
    czl = "r.id_czlonka IS NULL"
    reguly = {
        "metoda_platnosci pusta <=> nie zamówienie": "(c.metoda_platnosci IS NULL) "
        "<> (c.typ_zdarzenia <> 'zamowienie')",
        "zamowienia_urzadzenia_1h pusta <=> brak urządzenia": f"(c.zamowienia_urzadzenia_1h IS NULL) <> ({urz})",
        "zamowienia_urzadzenia_24h pusta <=> brak urządzenia": f"(c.zamowienia_urzadzenia_24h IS NULL) <> ({urz})",
        "konta_urzadzenia_7d pusta <=> brak urządzenia": f"(c.konta_urzadzenia_7d IS NULL) <> ({urz})",
        "odmowy_urzadzenia_60min pusta <=> brak urządzenia": f"(c.odmowy_urzadzenia_60min IS NULL) <> ({urz})",
        "karty_konta_24h pusta <=> operacja punktowa": f"(c.karty_konta_24h IS NULL) <> ({pkt})",
        "zwroty_konta_90d pusta <=> operacja punktowa": f"(c.zwroty_konta_90d IS NULL) <> ({pkt})",
        "polecenia_czlonka_bez_weryfikacji pusta <=> brak członka": "(c.polecenia_czlonka_bez_weryfikacji IS NULL) "
        f"<> ({czl})",
        "wymiany_punktow_czlonka_24h pusta <=> brak członka": f"(c.wymiany_punktow_czlonka_24h IS NULL) <> ({czl})",
        "nowe_urzadzenie_konta pusta <=> brak urządzenia albo historii": "(c.nowe_urzadzenie_konta IS NULL) <> "
        f"({urz} OR c.wczesniejsze_zdarzenia_konta = 0)",
        "zmiana_adresu_na_paczkomat niepusta poza zamówieniem": "c.zmiana_adresu_na_paczkomat IS NOT NULL "
        "AND c.typ_zdarzenia <> 'zamowienie'",
        "kwota_do_mediany_konta niepusta bez historii": "c.kwota_do_mediany_konta IS NOT NULL "
        "AND c.wczesniejsze_zdarzenia_konta = 0",
        "wiek_konta_dni pusty albo ujemny": "c.wiek_konta_dni IS NULL OR c.wiek_konta_dni < 0",
        "wczesniejsze_zdarzenia_konta pusta": "c.wczesniejsze_zdarzenia_konta IS NULL",
        "licznik ujemny": "least(c.zamowienia_urzadzenia_1h, c.zamowienia_urzadzenia_24h, c.konta_urzadzenia_7d, "
        "c.karty_konta_24h, c.odmowy_urzadzenia_60min, c.wczesniejsze_zdarzenia_konta, c.zwroty_konta_90d, "
        "c.polecenia_czlonka_bez_weryfikacji, c.wymiany_punktow_czlonka_24h) < 0",
        "zamówienia w 1 h ponad zamówienia w 24 h": "c.zamowienia_urzadzenia_1h > c.zamowienia_urzadzenia_24h",
        "godzina poza 0-23": "c.godzina_lokalna NOT BETWEEN 0 AND 23",
        "iloraz kwoty niedodatni": "c.kwota_do_mediany_konta <= 0",
        "konto zamówienia albo zwrotu bez konta (konta_urzadzenia_7d = 0)": "c.konta_urzadzenia_7d = 0 "
        "AND c.typ_zdarzenia <> 'punkty'",
    }
    naruszenia = {}
    for opis, warunek in reguly.items():
        naruszenia[opis] = con.execute(
            f"SELECT count(*) FROM cechy_zdarzen c JOIN ryzyko_zdarzenia r USING (id_zdarzenia) WHERE {warunek}"
        ).fetchone()[0]
    return {"zdarzenia_od_2024": zdarzenia, "wiersze": wiersze, "klucze": klucze, "naruszenia": naruszenia}


# ---------------------------------------------------------------------------------------------------------- S2 i S3a


def _kopia(zmiany: dict[str, str]) -> duckdb.DuckDBPyConnection:
    """Baza w pamięci z kopiami tabel źródłowych (domyślnie bez zmian) i z dołączoną glazurex.duckdb jako `g`."""
    con = duckdb.connect()
    con.execute(f"ATTACH '{SCIEZKA_BAZY}' AS g (READ_ONLY)")
    for tabela in TABELE_ZRODLOWE:
        con.execute(f"CREATE TABLE {tabela} AS {zmiany.get(tabela, f'SELECT * FROM g.{tabela}')}")
    return con


def _porownanie(con, tabela: str, warunek_g: str) -> dict:
    """Porównuje `tabela` (kopia) z `g.cechy_zdarzen` ograniczoną warunkiem; różnice kolumna po kolumnie."""

    def rozna(k: str) -> str:
        if k in KOLUMNY_RZECZYWISTE:
            return f"((a.{k} IS NULL) <> (b.{k} IS NULL) OR abs(a.{k} - b.{k}) > 1e-9 * greatest(1, abs(b.{k})))"
        return f"(a.{k} IS DISTINCT FROM b.{k})"

    kolumny = [k for k in KOLUMNY if k != "id_zdarzenia"]
    rozne = ", ".join(f"count(*) FILTER (WHERE {rozna(k)}) AS {k}" for k in kolumny)
    wynik = con.execute(f"""
        WITH b AS (SELECT * FROM g.cechy_zdarzen WHERE {warunek_g})
        SELECT (SELECT count(*) FROM {tabela}) AS w_kopii,
               (SELECT count(*) FROM b) AS w_tabeli,
               count(*) AS sparowane,
               {rozne}
        FROM {tabela} a JOIN b USING (id_zdarzenia)
    """).df().iloc[0]
    roznice = {k: int(wynik[k]) for k in kolumny if wynik[k]}
    return {
        "w_kopii": int(wynik["w_kopii"]),
        "w_tabeli": int(wynik["w_tabeli"]),
        "sparowane": int(wynik["sparowane"]),
        "roznice": roznice,
    }


def s2_obciecie(chwila: str) -> dict:
    c = f"TIMESTAMP '{chwila}'"
    dzien = f"{c}::DATE"
    zmiany = {
        "ryzyko_zdarzenia": f"SELECT * FROM g.ryzyko_zdarzenia r WHERE {LOKALNY} < {c}",
        "esklep_zamowienia": f"SELECT * FROM g.esklep_zamowienia WHERE data_czas < {c}",
        "platnosci": f"SELECT * FROM g.platnosci WHERE data_czas < {c}",
        "zwroty": f"SELECT * FROM g.zwroty WHERE data_zgloszenia < {dzien}",
        "sprzedaz_transakcje": f"SELECT * FROM g.sprzedaz_transakcje WHERE data_czas < {c}",
        "club_punkty_operacje": f"""
            SELECT o.* REPLACE (CASE WHEN t.data_czas < {c} THEN o.id_zamowienia_weryfikujacego END
                                AS id_zamowienia_weryfikujacego)
            FROM g.club_punkty_operacje o
            LEFT JOIN g.sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
            WHERE o.data_czas < {c}""",
        "esklep_konta": f"""SELECT * REPLACE (CASE WHEN data_zalozenia <= {dzien} THEN data_zalozenia END
                                              AS data_zalozenia) FROM g.esklep_konta""",
        "club_czlonkowie": f"""SELECT * REPLACE (CASE WHEN data_rejestracji <= {dzien} THEN data_rejestracji END
                                                 AS data_rejestracji) FROM g.club_czlonkowie""",
    }
    con = _kopia(zmiany)
    try:
        zapisz_cechy(con, "cechy_obciete")
        wynik = _porownanie(con, "cechy_obciete", f"czas_lokalny < {c}")
        wynik["w_ostatnich_24h"] = con.execute(
            f"SELECT count(*) FROM cechy_obciete WHERE czas_lokalny >= {c} - INTERVAL 24 HOUR"
        ).fetchone()[0]
    finally:
        con.close()
    return {"chwila": chwila, **wynik}


def s3a_bez_decyzji() -> dict:
    zmiany = {
        "ryzyko_zdarzenia": """SELECT * REPLACE (NULL::VARCHAR AS reguly_trafione, NULL::VARCHAR AS decyzja_regul,
            NULL::BOOLEAN AS przegladniete, NULL::VARCHAR AS decyzja_analityka, NULL::VARCHAR AS id_analityka,
            NULL::DOUBLE AS czas_przegladu_min) FROM g.ryzyko_zdarzenia""",
        "platnosci": """SELECT * REPLACE (CASE WHEN kod_odmowy = '59' THEN 'ok' ELSE wynik END AS wynik,
            CASE WHEN kod_odmowy = '59' THEN NULL ELSE kod_odmowy END AS kod_odmowy) FROM g.platnosci""",
        "esklep_zamowienia": "SELECT * REPLACE (NULL::VARCHAR AS status_zamowienia) FROM g.esklep_zamowienia",
        "esklep_konta": "SELECT * REPLACE (NULL::VARCHAR AS status) FROM g.esklep_konta",
        "club_czlonkowie": """SELECT * REPLACE (NULL::VARCHAR AS status, NULL::BIGINT AS punkty_saldo,
            NULL::DATE AS data_blokady) FROM g.club_czlonkowie""",
        "zwroty": """SELECT * REPLACE (NULL::DATE AS data_przyjecia, NULL::DOUBLE AS waga_zwrotu_kg,
            NULL::VARCHAR AS wynik_inspekcji) FROM g.zwroty""",
    }
    con = _kopia(zmiany)
    try:
        zmienione_proby = con.execute("SELECT count(*) FROM g.platnosci WHERE kod_odmowy = '59'").fetchone()[0]
        zapisz_cechy(con, "cechy_bez_decyzji")
        wynik = _porownanie(con, "cechy_bez_decyzji", "true")
    finally:
        con.close()
    return {"proby_59_zamienione_na_ok": zmienione_proby, **wynik}


def s3b_nazwy_w_zapytaniach() -> dict:
    uzycia = {}
    for plik in sorted(cechy.KATALOG.glob("*.sql")):
        kod = "\n".join(linia.split("--", 1)[0] for linia in plik.read_text(encoding="utf-8").splitlines())
        for nazwa in ZAKAZANE:
            n = len(re.findall(rf"\b{nazwa}\b", kod))
            if n:
                uzycia[f"{plik.name}: {nazwa}"] = n
    return {"pliki": sorted(p.name for p in cechy.KATALOG.glob("*.sql")), "uzycia": uzycia}


# ---------------------------------------------------------------------------------------------------------- S4


def _lokalny(utc: pd.Series) -> pd.Series:
    return utc.dt.tz_localize("UTC").dt.tz_convert("Europe/Warsaw").dt.tz_localize(None)


def s4_przeliczenie(con) -> dict:
    rng = np.random.default_rng(ZIARNO)
    tabela = con.execute("SELECT * FROM cechy_zdarzen").df()
    proba = []
    for typ in sorted(tabela["typ_zdarzenia"].unique()):
        ids = tabela.loc[tabela["typ_zdarzenia"] == typ, "id_zdarzenia"].to_numpy()
        proba.extend(rng.choice(np.sort(ids), size=PROBA_NA_TYP, replace=False))
    rzadkie = tabela[
        (tabela["odmowy_urzadzenia_60min"] > 0)
        | (tabela["karty_konta_24h"] >= 2)
        | (tabela["konta_urzadzenia_7d"] >= 2)
        | (tabela["zamowienia_urzadzenia_1h"] > 0)
        | (tabela["zmiana_adresu_na_paczkomat"].fillna(False).astype(bool))
        | (tabela["polecenia_czlonka_bez_weryfikacji"] > 0)
        | (tabela["wymiany_punktow_czlonka_24h"] > 0)
    ]
    pula = np.setdiff1d(np.sort(rzadkie["id_zdarzenia"].to_numpy()), np.array(proba))
    proba.extend(rng.choice(pula, size=PROBA_RZADKICH, replace=False))
    oczekiwane = tabela.set_index("id_zdarzenia").loc[proba]
    policzone = _przelicz_w_pandas(con, set(proba)).loc[proba]

    roznice, przyklady = {}, {}
    for k in [k for k in KOLUMNY if k != "id_zdarzenia"]:
        a, b = policzone[k], oczekiwane[k]
        puste_a, puste_b = a.isna(), b.isna()
        if k in KOLUMNY_RZECZYWISTE:
            inne = (puste_a != puste_b) | (
                ~puste_a
                & ~puste_b
                & ((a.astype(float) - b.astype(float)).abs() > 1e-9 * np.maximum(1, b.astype(float).abs()))
            )
        else:
            inne = (puste_a != puste_b) | (~puste_a & ~puste_b & (a.astype(object) != b.astype(object)))
        if inne.any():
            roznice[k] = int(inne.sum())
            przyklady[k] = [
                {"id_zdarzenia": i, "pandas": str(a[i]), "tabela": str(b[i])} for i in list(inne[inne].index)[:3]
            ]
    return {
        "zdarzenia": len(proba),
        "losowe_na_typ": PROBA_NA_TYP,
        "z_rzadkimi_wartosciami": PROBA_RZADKICH,
        "pula_rzadkich": int(len(rzadkie)),
        "roznice": roznice,
        "przyklady": przyklady,
    }


def _przelicz_w_pandas(con, proba: set[str]) -> pd.DataFrame:
    """Cechy wybranych zdarzeń policzone wprost z opisu w katalogu, bez zapytań z katalogu cech."""
    zd = con.execute("""
        SELECT r.id_zdarzenia, r.typ_zdarzenia, r.id_zrodla, r.id_konta, r.id_czlonka, r.data_czas_utc, r.kwota_pln,
               r.metoda_platnosci, r.id_urzadzenia, r.id_adresu_dostawy, o.typ AS typ_operacji
        FROM ryzyko_zdarzenia r LEFT JOIN club_punkty_operacje o ON o.id_operacji = r.id_zrodla
    """).df()
    zd["czas"] = _lokalny(zd["data_czas_utc"])
    zd = zd[zd["czas"] >= pd.Timestamp("2024-01-01")].copy()
    punkty = zd["typ_zdarzenia"] == "punkty"
    zd["rodzaj"] = np.where(punkty, zd["typ_operacji"], zd["typ_zdarzenia"])
    zd["konto"] = np.where(punkty, zd["id_czlonka"], zd["id_konta"])

    stare_zam = con.execute("""
        SELECT data_czas AS czas, 'zamowienie' AS rodzaj, id_konta AS konto, id_urzadzenia, id_zamowienia AS id_zrodla,
               wartosc_brutto AS kwota_pln, id_adresu_dostawy
        FROM esklep_zamowienia WHERE data_czas < TIMESTAMP '2024-01-01'
    """).df()
    stare_zw = con.execute("""
        SELECT z.data_zgloszenia, z.id_zwrotu AS id_zrodla, z.wartosc_netto, m.id_konta AS konto
        FROM zwroty z JOIN esklep_zamowienia m ON m.id_zamowienia = z.id_zamowienia
        WHERE z.kanal = 'e-sklep' AND z.data_zgloszenia < DATE '2024-01-01'
    """).df()
    stare_zw = pd.DataFrame(
        {
            "czas": pd.to_datetime(stare_zw["data_zgloszenia"]),
            "rodzaj": "zwrot",
            "konto": stare_zw["konto"],
            "id_urzadzenia": None,
            "id_zrodla": stare_zw["id_zrodla"],
            "kwota_pln": (stare_zw["wartosc_netto"] * 1.23).round(2),
            "id_adresu_dostawy": None,
        }
    )
    kolumny_dziennika = ["czas", "rodzaj", "konto", "id_urzadzenia", "id_zrodla", "kwota_pln", "id_adresu_dostawy"]
    dziennik = pd.concat([zd[kolumny_dziennika], stare_zam, stare_zw], ignore_index=True)

    proby = con.execute("SELECT id_zamowienia, id_karty, data_czas AS czas, wynik, kod_odmowy FROM platnosci").df()
    zam = zd[zd["typ_zdarzenia"] == "zamowienie"][["id_zrodla", "id_urzadzenia", "konto", "czas"]]
    proby = proby.merge(
        zam.rename(columns={"id_zrodla": "id_zamowienia", "czas": "czas_zamowienia"}), on="id_zamowienia"
    )
    polecenia = con.execute("""
        SELECT o.id_operacji AS id_zrodla, t.data_czas AS czas_weryfikacji
        FROM club_punkty_operacje o LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
        WHERE o.typ = 'polecenie'
    """).df()
    zalozenie = dict(con.execute("SELECT id_konta, data_zalozenia FROM esklep_konta").fetchall())
    zalozenie.update(dict(con.execute("SELECT id_czlonka, data_rejestracji FROM club_czlonkowie").fetchall()))
    typ_adresu = dict(con.execute("SELECT id_adresu, typ FROM esklep_adresy").fetchall())

    wybrane = zd[zd["id_zdarzenia"].isin(proba)]
    urzadzenia = set(wybrane["id_urzadzenia"].dropna())
    konta = set(wybrane["konto"].dropna()) | set(wybrane["id_czlonka"].dropna())
    d_urz = {k: g for k, g in dziennik[dziennik["id_urzadzenia"].isin(urzadzenia)].groupby("id_urzadzenia")}
    d_konta = {k: g for k, g in dziennik[dziennik["konto"].isin(konta)].groupby("konto")}
    p_urz = {k: g for k, g in proby[proby["id_urzadzenia"].isin(urzadzenia)].groupby("id_urzadzenia")}
    p_konta = {k: g for k, g in proby[proby["konto"].isin(konta)].groupby("konto")}
    pusty_d, pusty_p = dziennik.iloc[0:0], proby.iloc[0:0]
    weryfikacja = polecenia.set_index("id_zrodla")["czas_weryfikacji"]

    wiersze = []
    for e in wybrane.itertuples(index=False):
        t = e.czas
        urz = e.id_urzadzenia if isinstance(e.id_urzadzenia, str) else None
        czlonek = e.id_czlonka if isinstance(e.id_czlonka, str) else None
        konto_esklepu = e.typ_zdarzenia in ("zamowienie", "zwrot")
        w = {
            "id_zdarzenia": e.id_zdarzenia,
            "czas_lokalny": t,
            "typ_zdarzenia": e.typ_zdarzenia,
            "rodzaj_zdarzenia": e.rodzaj,
            "kwota_pln": e.kwota_pln,
            "metoda_platnosci": e.metoda_platnosci,
            "godzina_lokalna": t.hour,
        }

        def przed(df, okno=None):
            maska = df["czas"] < t
            if okno is not None:
                maska &= df["czas"] >= t - okno
            return df[maska]

        def proby_przed(df, okno):
            df = przed(df, okno)
            return df[(df["czas_zamowienia"] < t) | (df["id_zamowienia"] == e.id_zrodla)]

        if urz is None:
            for k in (
                "zamowienia_urzadzenia_1h",
                "zamowienia_urzadzenia_24h",
                "konta_urzadzenia_7d",
                "odmowy_urzadzenia_60min",
            ):
                w[k] = None
        else:
            du = d_urz.get(urz, pusty_d)
            zam_u = du[du["rodzaj"] == "zamowienie"]
            w["zamowienia_urzadzenia_1h"] = len(przed(zam_u, pd.Timedelta(hours=1)))
            w["zamowienia_urzadzenia_24h"] = len(przed(zam_u, pd.Timedelta(hours=24)))
            konta_u = set(przed(du[du["rodzaj"].isin(["zamowienie", "zwrot"])], pd.Timedelta(days=7))["konto"])
            if konto_esklepu:
                konta_u.add(e.konto)
            w["konta_urzadzenia_7d"] = len(konta_u)
            pu = proby_przed(p_urz.get(urz, pusty_p), pd.Timedelta(minutes=60))
            w["odmowy_urzadzenia_60min"] = int(((pu["wynik"] == "odmowa") & (pu["kod_odmowy"] != "59")).sum())
        if konto_esklepu:
            pk = proby_przed(p_konta.get(e.konto, pusty_p), pd.Timedelta(hours=24))
            w["karty_konta_24h"] = pk["id_karty"].dropna().nunique()
        else:
            w["karty_konta_24h"] = None

        dk = d_konta.get(e.konto, pusty_d)
        historia = przed(dk)
        zal = zalozenie.get(e.konto)
        pierwsza = dk["czas"].min().date()
        start = min(zal, pierwsza) if zal is not None and not pd.isna(zal) else pierwsza
        w["wiek_konta_dni"] = (t.date() - start).days
        w["wczesniejsze_zdarzenia_konta"] = len(historia)
        ten_rodzaj = historia[historia["rodzaj"] == e.rodzaj]["kwota_pln"]
        w["kwota_do_mediany_konta"] = e.kwota_pln / ten_rodzaj.median() if len(ten_rodzaj) else None
        if urz is None or len(historia) == 0:
            w["nowe_urzadzenie_konta"] = None
        else:
            w["nowe_urzadzenie_konta"] = not (historia["id_urzadzenia"] == urz).any()
        dostawy = historia[(historia["rodzaj"] == "zamowienie") & historia["id_adresu_dostawy"].notna()]
        if e.typ_zdarzenia != "zamowienie" or len(dostawy) == 0:
            w["zmiana_adresu_na_paczkomat"] = None
        else:
            adres = e.id_adresu_dostawy if isinstance(e.id_adresu_dostawy, str) else None
            w["zmiana_adresu_na_paczkomat"] = (
                typ_adresu.get(adres) == "paczkomat" and not (dostawy["id_adresu_dostawy"] == adres).any()
            )
        if konto_esklepu:
            w["zwroty_konta_90d"] = len(przed(dk[dk["rodzaj"] == "zwrot"], pd.Timedelta(days=90)))
        else:
            w["zwroty_konta_90d"] = None
        if czlonek is None:
            w["polecenia_czlonka_bez_weryfikacji"] = None
            w["wymiany_punktow_czlonka_24h"] = None
        else:
            dc = d_konta.get(czlonek, pusty_d)
            pol = dc[(dc["rodzaj"] == "polecenie") & (dc["czas"] < t - pd.Timedelta(days=DNI_WERYFIKACJI))]
            wer = weryfikacja.reindex(pol["id_zrodla"])
            w["polecenia_czlonka_bez_weryfikacji"] = int((wer.isna() | (wer >= t)).sum())
            w["wymiany_punktow_czlonka_24h"] = len(przed(dc[dc["rodzaj"] == "wymiana"], pd.Timedelta(hours=24)))
        wiersze.append(w)
    return pd.DataFrame(wiersze, columns=list(KOLUMNY)).set_index("id_zdarzenia")


# ---------------------------------------------------------------------------------------------------------- S5-S7


def s5_reguly(con) -> dict:
    wyniki = {}
    for kod, warunek in REGULY.items():
        trafiona = f"list_contains(string_split(coalesce(r.reguly_trafione, ''), ';'), '{kod}')"
        wiersze = con.execute(f"""
            SELECT c.typ_zdarzenia,
                   count(*) FILTER (WHERE {trafiona}) AS regula,
                   count(*) FILTER (WHERE coalesce({warunek}, false)) AS warunek,
                   count(*) FILTER (WHERE {trafiona} AND coalesce({warunek}, false)) AS oba
            FROM cechy_zdarzen c JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
            GROUP BY ALL ORDER BY ALL
        """).df()
        regula, war, oba = (int(wiersze[k].sum()) for k in ("regula", "warunek", "oba"))
        # zdarzenia, które spełniają warunek na cechach, a reguła ich nie trafiła: typ i metoda płatności
        warunek_bez_reguly = con.execute(f"""
            SELECT c.typ_zdarzenia, coalesce(c.metoda_platnosci, '-') AS metoda_platnosci, count(*) AS zdarzenia
            FROM cechy_zdarzen c JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
            WHERE coalesce({warunek}, false) AND NOT {trafiona}
            GROUP BY ALL ORDER BY ALL
        """).df()
        wyniki[kod] = {
            "warunek": warunek,
            "trafienia_reguly": regula,
            "spelnia_warunek": war,
            "oba": oba,
            "czulosc": round(oba / regula, 4) if regula else None,
            "precyzja": round(oba / war, 4) if war else None,
            "wedlug_typu": wiersze.to_dict("records"),
            "warunek_bez_reguly": warunek_bez_reguly.to_dict("records"),
        }
    return wyniki


DNI_ZMIANY_CZASU = {
    "zimowy": ("2024-10-27", "2025-10-26"),
    "letni": ("2024-03-31", "2025-03-30", "2026-03-29"),
}


def s6_czas_lokalny(con) -> dict:
    wynik = {}
    for rodzaj, dni in DNI_ZMIANY_CZASU.items():
        for dzien in dni:
            od = f"TIMESTAMP '{dzien} 02:00:00'"
            # dzień zmiany na letni: zdarzenia z godziny, której nie ma, dostają 03:00:00 czasu lokalnego
            do = f"TIMESTAMP '{dzien} 03:00:00'" if rodzaj == "zimowy" else f"TIMESTAMP '{dzien} 03:00:01'"
            wiersz = con.execute(f"""
                WITH z AS (
                    SELECT r.id_zdarzenia, r.id_zrodla, {LOKALNY} AS czas, r.id_urzadzenia,
                           CASE WHEN r.typ_zdarzenia = 'punkty' THEN r.id_czlonka ELSE r.id_konta END AS konto
                    FROM ryzyko_zdarzenia r
                    WHERE {LOKALNY} >= {od} AND {LOKALNY} < {do}
                ),
                inne AS (
                    SELECT z2.id_zdarzenia AS id_inne, NULL AS id_zamowienia, z2.czas, z2.id_urzadzenia, z2.konto
                    FROM z z2
                    UNION ALL
                    SELECT p.id_platnosci, p.id_zamowienia, p.data_czas, m.id_urzadzenia, m.id_konta
                    FROM platnosci p JOIN esklep_zamowienia m USING (id_zamowienia)
                    WHERE p.data_czas >= {od} AND p.data_czas < {do}
                ),
                pary AS (
                    SELECT z.id_zdarzenia, i.id_zamowienia IS NOT DISTINCT FROM z.id_zrodla AS wlasna_proba,
                           i.czas < z.czas AS wczesniej_w_czasie_lokalnym
                    FROM z JOIN inne i
                      ON i.id_inne <> z.id_zdarzenia
                     AND (i.id_urzadzenia = z.id_urzadzenia OR i.konto = z.konto)
                )
                SELECT (SELECT count(*) FROM z),
                       count(DISTINCT id_zdarzenia),
                       count(*),
                       count(*) FILTER (WHERE NOT wlasna_proba),
                       count(*) FILTER (WHERE wlasna_proba AND NOT wczesniej_w_czasie_lokalnym)
                FROM pary
            """).fetchone()
            wynik[dzien] = dict(
                zip(
                    (
                        "zdarzenia_w_godzinie",
                        "z_innym_wierszem",
                        "pary",
                        "pary_inne_niz_wlasna_proba",
                        "wlasne_proby_nie_wczesniej",
                    ),
                    wiersz,
                )
            )
            wynik[dzien]["zmiana_na"] = rodzaj
    return wynik


def s7_poczatek_danych(con) -> dict:
    wiersze = con.execute("""
        SELECT strftime(czas_lokalny, '%Y-%m') AS miesiac, typ_zdarzenia,
               count(*) AS zdarzenia,
               count(*) FILTER (WHERE wczesniejsze_zdarzenia_konta = 0) AS bez_historii
        FROM cechy_zdarzen
        GROUP BY ALL ORDER BY ALL
    """).df()
    wiersze["bez_historii_pct"] = (100 * wiersze["bez_historii"] / wiersze["zdarzenia"]).round(2)
    # sprawdzian porównuje tylko styczeń; pozostałe miesiące to tło do wyboru początku okresu uczenia
    return {
        "wiersze": wiersze[wiersze["miesiac"].str.endswith("-01")].to_dict("records"),
        "miesiecznie": wiersze.to_dict("records"),
    }


# ---------------------------------------------------------------------------------------------------------- tło


def uzasadnienia(con) -> dict:
    """Liczby, na których stoją definicje cech (tabela uzasadnień w raporcie)."""
    u = {}
    u["punkty_konto_zalozone_pozniej"] = dict(
        zip(
            ("operacje_punktowe_z_id_konta", "konto_zalozone_po_dniu_operacji", "w_tym_bez_zamowienia_konta_wczesniej"),
            con.execute(f"""
            WITH pierwsze AS (SELECT id_konta, min(data_czas) AS t FROM esklep_zamowienia GROUP BY id_konta)
            SELECT count(*),
                   count(*) FILTER (WHERE k.data_zalozenia > {LOKALNY}::DATE),
                   count(*) FILTER (WHERE k.data_zalozenia > {LOKALNY}::DATE
                                      AND (p.t IS NULL OR p.t >= {LOKALNY}))
            FROM ryzyko_zdarzenia r
            JOIN esklep_konta k USING (id_konta)
            LEFT JOIN pierwsze p USING (id_konta)
            WHERE r.typ_zdarzenia = 'punkty'
        """).fetchone(),
        )
    )
    u["kod_59"] = con.execute("""
        WITH na_zamowienie AS (
            SELECT p.id_zamowienia,
                   count(*) FILTER (WHERE p.kod_odmowy = '59') AS proby_59,
                   count(*) FILTER (WHERE p.wynik = 'ok') AS proby_ok
            FROM platnosci p GROUP BY p.id_zamowienia
        )
        SELECT r.decyzja_regul, count(*) AS zamowienia_z_probami,
               count(*) FILTER (WHERE n.proby_59 > 0) AS z_proba_59,
               count(*) FILTER (WHERE n.proby_ok > 0) AS z_proba_ok
        FROM na_zamowienie n
        JOIN ryzyko_zdarzenia r ON r.typ_zdarzenia = 'zamowienie' AND r.id_zrodla = n.id_zamowienia
        GROUP BY ALL ORDER BY ALL
    """).df().to_dict("records")
    u["weryfikacja_polecen"] = con.execute("""
        SELECT year(o.data_czas) AS rok, count(*) AS polecenia,
               count(t.id_transakcji) AS zweryfikowane,
               count(*) FILTER (WHERE t.data_czas > o.data_czas) AS weryfikacja_po_poleceniu,
               round(max(date_diff('second', o.data_czas, t.data_czas)) / 86400.0, 2) AS najdluzej_dni,
               count(*) FILTER (WHERE t.data_czas < o.data_czas) AS weryfikacja_przed_poleceniem
        FROM club_punkty_operacje o
        LEFT JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
        WHERE o.typ = 'polecenie'
        GROUP BY ALL ORDER BY ALL
    """).df().to_dict("records")
    # Ile zdarzeń dostałoby inną wartość, gdyby liczyć także próby za zamówienia złożone już po zdarzeniu.
    u["proby_za_pozniejsze_zamowienia"] = dict(
        zip(
            ("zdarzenia_z_wieksza_liczba_odmow", "zdarzenia_z_pominieta_proba_z_karta"),
            con.execute(f"""
            WITH z AS (
                SELECT r.id_zdarzenia, r.typ_zdarzenia, r.id_zrodla, r.id_urzadzenia, r.id_konta,
                       {LOKALNY} AS czas
                FROM ryzyko_zdarzenia r
            ),
            p AS (
                SELECT p.*, m.id_urzadzenia, m.id_konta, {LOKALNY} AS czas_zamowienia
                FROM platnosci p
                JOIN esklep_zamowienia m USING (id_zamowienia)
                JOIN ryzyko_zdarzenia r ON r.typ_zdarzenia = 'zamowienie' AND r.id_zrodla = p.id_zamowienia
            ),
            odmowy AS (
                SELECT z.id_zdarzenia FROM z JOIN p
                  ON p.id_urzadzenia = z.id_urzadzenia AND p.data_czas >= z.czas - INTERVAL 60 MINUTE
                 AND p.data_czas < z.czas AND p.wynik = 'odmowa' AND p.kod_odmowy IS DISTINCT FROM '59'
                 AND p.czas_zamowienia >= z.czas AND p.id_zamowienia <> z.id_zrodla
                GROUP BY z.id_zdarzenia
            ),
            karty AS (
                SELECT z.id_zdarzenia FROM z JOIN p
                  ON p.id_konta = z.id_konta AND z.typ_zdarzenia <> 'punkty'
                 AND p.data_czas >= z.czas - INTERVAL 24 HOUR AND p.data_czas < z.czas
                 AND p.czas_zamowienia >= z.czas AND p.id_zamowienia <> z.id_zrodla
                 AND p.id_karty IS NOT NULL
                GROUP BY z.id_zdarzenia
            )
            SELECT (SELECT count(*) FROM odmowy), (SELECT count(*) FROM karty)
        """).fetchone(),
        )
    )
    u["wiek_od_pierwszej_aktywnosci"] = con.execute(f"""
        WITH pierwsze AS (SELECT id_konta, min(data_czas) AS t FROM esklep_zamowienia GROUP BY id_konta)
        SELECT r.typ_zdarzenia,
               count(*) FILTER (WHERE r.typ_zdarzenia <> 'punkty' AND k.data_zalozenia > {LOKALNY}::DATE)
                   AS konto_esklepu_zalozone_po_dniu_zdarzenia,
               count(*) FILTER (WHERE r.typ_zdarzenia = 'punkty' AND c.data_rejestracji > {LOKALNY}::DATE)
                   AS czlonek_zarejestrowany_po_dniu_zdarzenia
        FROM ryzyko_zdarzenia r
        LEFT JOIN esklep_konta k ON k.id_konta = r.id_konta
        LEFT JOIN club_czlonkowie c ON c.id_czlonka = r.id_czlonka
        GROUP BY ALL ORDER BY ALL
    """).df().to_dict("records")
    return u


def rozklady(con) -> list[dict]:
    """Rozkład każdej cechy liczbowej i logicznej według typu zdarzenia: tak wygląda zwykłe zdarzenie."""
    opisy = opis_kolumn()
    wiersze = []
    for k, opis in opisy.items():
        if opis["grupa"] == "klucz" or k in ("typ_zdarzenia", "rodzaj_zdarzenia", "metoda_platnosci"):
            continue
        typ_kolumny = con.execute(
            "SELECT data_type FROM information_schema.columns WHERE table_name = 'cechy_zdarzen' AND column_name = ?",
            [k],
        ).fetchone()[0]
        if typ_kolumny == "BOOLEAN":
            miary = f"""round(100.0 * count(*) FILTER (WHERE {k}) / nullif(count({k}), 0), 2) AS prawda_pct,
                        NULL AS mediana, NULL AS p90, NULL AS p99, NULL AS najwiecej"""
        else:
            miary = f"""NULL AS prawda_pct, quantile_disc({k}, 0.5) AS mediana, quantile_disc({k}, 0.9) AS p90,
                        quantile_disc({k}, 0.99) AS p99, max({k}) AS najwiecej"""
        for w in con.execute(f"""
            SELECT typ_zdarzenia, count(*) AS zdarzenia,
                   round(100.0 * count(*) FILTER (WHERE {k} IS NULL) / count(*), 2)
                   AS puste_pct, {miary}
            FROM cechy_zdarzen GROUP BY typ_zdarzenia ORDER BY typ_zdarzenia
        """).df().to_dict("records"):
            wiersze.append({"cecha": k, "grupa": opis["grupa"], **w})
    return wiersze


SYGNALY = {
    "zamówienie z tego urządzenia w ostatniej godzinie": "zamowienia_urzadzenia_1h >= 1",
    "co najmniej 2 zamówienia z urządzenia w 24 h": "zamowienia_urzadzenia_24h >= 2",
    "co najmniej 2 konta e-sklepu na urządzeniu w 7 dniach": "konta_urzadzenia_7d >= 2",
    "co najmniej 2 karty na koncie w 24 h": "karty_konta_24h >= 2",
    "odmowa banku z urządzenia w 60 min": "odmowy_urzadzenia_60min >= 1",
    "co najmniej 3 odmowy banku z urządzenia w 60 min": "odmowy_urzadzenia_60min >= 3",
    "konto młodsze niż 7 dni": "wiek_konta_dni < 7",
    "konto bez wcześniejszej aktywności": "wczesniejsze_zdarzenia_konta = 0",
    "kwota co najmniej 5 razy wyższa niż mediana konta": "kwota_do_mediany_konta >= 5",
    "nowe urządzenie konta": "nowe_urzadzenie_konta",
    "zmiana adresu na paczkomat": "zmiana_adresu_na_paczkomat",
    "zwrot konta w 90 dniach": "zwroty_konta_90d >= 1",
    "polecenie członka bez weryfikacji": "polecenia_czlonka_bez_weryfikacji >= 1",
    "wymiana punktów członka w 24 h": "wymiany_punktow_czlonka_24h >= 1",
}


def sygnaly(con) -> list[dict]:
    """Jak często zdarzenie danego typu ma wartość odbiegającą od zera albo „tak”; reszta to zwykłe zdarzenia."""
    wiersze = []
    for opis, warunek in SYGNALY.items():
        for typ, zdarzenia, z_sygnalem, z_cecha in con.execute(f"""
            SELECT typ_zdarzenia, count(*), count(*) FILTER (WHERE coalesce({warunek}, false)),
                   count({warunek.split()[0]})
            FROM cechy_zdarzen GROUP BY typ_zdarzenia ORDER BY typ_zdarzenia
        """).fetchall():
            wiersze.append(
                {
                    "sygnal": opis,
                    "warunek": warunek,
                    "typ_zdarzenia": typ,
                    "zdarzenia": zdarzenia,
                    "z_cecha": z_cecha,
                    "z_sygnalem": z_sygnalem,
                    "z_sygnalem_pct": round(100 * z_sygnalem / zdarzenia, 3),
                }
            )
    return wiersze


def kategorie(con) -> dict:
    return {
        "rodzaj_zdarzenia": con.execute(
            "SELECT typ_zdarzenia, rodzaj_zdarzenia, count(*) AS zdarzenia, min(kwota_pln) AS kwota_min, "
            "median(kwota_pln) AS kwota_mediana, max(kwota_pln) AS kwota_max "
            "FROM cechy_zdarzen GROUP BY ALL ORDER BY ALL"
        )
        .df()
        .to_dict("records"),
        "metoda_platnosci": con.execute(
            "SELECT metoda_platnosci, count(*) AS zdarzenia FROM cechy_zdarzen WHERE typ_zdarzenia = 'zamowienie' "
            "GROUP BY ALL ORDER BY ALL"
        )
        .df()
        .to_dict("records"),
        "od_do": con.execute(
            "SELECT min(czas_lokalny)::VARCHAR, max(czas_lokalny)::VARCHAR FROM cechy_zdarzen"
        ).fetchone(),
    }


# ---------------------------------------------------------------------------------------------------------- werdykty


def werdykty(w: dict) -> list[dict]:
    def wpis(id_, obalil: bool, wynik: str) -> dict:
        return {"id": id_, "werdykt": "obalił" if obalil else "nie obalił", "wynik": wynik}

    s1 = w["s1_kompletnosc"]
    naruszenia = sum(s1["naruszenia"].values())
    s2_roznice = sum(sum(c["roznice"].values()) for c in w["s2_obciecie"])
    s2_liczby = all(c["w_kopii"] == c["w_tabeli"] == c["sparowane"] for c in w["s2_obciecie"])
    s3a = w["s3a_bez_decyzji"]
    s3_roznice = sum(s3a["roznice"].values())
    s3_liczby = s3a["w_kopii"] == s3a["w_tabeli"] == s3a["sparowane"]
    s4 = w["s4_przeliczenie"]
    s6 = sum(d["z_innym_wierszem"] for d in w["s6_czas_lokalny"].values())
    lista = [
        wpis(
            "S1",
            naruszenia > 0 or s1["wiersze"] != s1["zdarzenia_od_2024"] or s1["klucze"] != s1["wiersze"],
            f"{s1['wiersze']} wierszy, {s1['klucze']} kluczy, {s1['zdarzenia_od_2024']} zdarzeń; "
            f"naruszenia: {naruszenia}",
        ),
        wpis(
            "S2",
            s2_roznice > 0 or not s2_liczby,
            "różne wartości: " + ", ".join(f"{c['chwila']}: {sum(c['roznice'].values())}" for c in w["s2_obciecie"]),
        ),
        wpis(
            "S3",
            s3_roznice > 0 or not s3_liczby or bool(w["s3b_nazwy_w_zapytaniach"]["uzycia"]),
            f"różne wartości: {s3_roznice} na {s3a['sparowane']} zdarzeń; użycia nazw: "
            f"{sum(w['s3b_nazwy_w_zapytaniach']['uzycia'].values())}",
        ),
        wpis("S4", bool(s4["roznice"]), f"różne wartości: {sum(s4['roznice'].values())} na {s4['zdarzenia']} zdarzeń"),
    ]
    for kod, r in w["s5_reguly"].items():
        obalil = (r["czulosc"] or 0) < PROG_REGUL or (r["precyzja"] or 0) < PROG_REGUL
        lista.append(wpis(f"S5 {kod}", obalil, f"czułość {r['czulosc']}, precyzja {r['precyzja']}"))
    lista.append(wpis("S6", s6 > 0, f"zdarzenia z innym wierszem w tej samej godzinie: {s6}"))
    s6_dni = w["s6_czas_lokalny"].values()
    inne_pary = sum(d["pary_inne_niz_wlasna_proba"] for d in s6_dni)
    zle_strony = sum(d["wlasne_proby_nie_wczesniej"] for d in s6_dni)
    lista.append(
        wpis(
            "S6b",
            inne_pary > 0 or zle_strony > 0,
            f"pary: {sum(d['pary'] for d in s6_dni)}; inne niż próba za samo zamówienie: {inne_pary}; "
            f"próby za samo zamówienie nie wcześniej niż zamówienie: {zle_strony}",
        )
    )
    s7 = pd.DataFrame(w["s7_poczatek_danych"]["wiersze"])
    for typ in ("zamowienie", "punkty"):
        pct = s7[s7["typ_zdarzenia"] == typ].set_index("miesiac")["bez_historii_pct"]
        roznica = round(float(pct["2024-01"] - pct["2025-01"]), 2)
        lista.append(
            wpis(
                f"S7 {typ}",
                abs(roznica) > PROG_POCZATKU_PP,
                f"bez historii: 2024-01 {pct['2024-01']}%, 2025-01 {pct['2025-01']}% (różnica {roznica} pp)",
            )
        )
    return lista


# ---------------------------------------------------------------------------------------------------------- tabele

TYPY = ("zamowienie", "zwrot", "punkty")
NAZWY_TYPOW = {"zamowienie": "zamówienie", "zwrot": "zwrot", "punkty": "operacja punktowa"}

OPISY_SPRAWDZIANOW = {
    "S1": (
        "Tabela ma jeden wiersz na każde zdarzenie od 2024-01-01, a cechy są puste dokładnie wtedy, kiedy mówi "
        "katalog, i mieszczą się w zakresie",
        "liczba wierszy i kluczy wobec `ryzyko_zdarzenia`; 19 reguł " "pustości i zakresu (tabela 11)",
        "inna liczba wierszy albo choć jedno naruszenie",
    ),
    "S2": (
        "Żadna cecha nie korzysta z danych późniejszych niż zdarzenie",
        "cechy policzone od nowa na danych "
        "obciętych w chwili C wobec tabeli, dla zdarzeń sprzed C; 4 chwile C (tabela 7)",
        "inna liczba zdarzeń albo choć jedna różna wartość",
    ),
    "S3": (
        "Żadna cecha nie korzysta z decyzji o zdarzeniu ani z tego, co wiadomo dopiero po nim",
        "cechy policzone "
        "od nowa po wyczyszczeniu decyzji reguł i analityków, statusów, etykiet i danych przyjęcia zwrotu oraz po "
        "zamianie prób z kodem 59 na próby przyjęte; nazwy tych kolumn w zapytaniach poza komentarzami",
        "choć jedna różna wartość albo choć jedno użycie nazwy",
    ),
    "S4": (
        "Zapytania liczą cechy tak, jak opisuje je katalog",
        "niezależne przeliczenie w pandas, zdarzenie po " "zdarzeniu, dla losowej próby (ziarno 0)",
        "choć jedna różna wartość",
    ),
    "S5": (
        "Cechy mierzą to samo, co bramka liczyła dla reguły RULES-22 w chwili zdarzenia (niezależne źródło)",
        "zdarzenia trafione regułą wobec zdarzeń spełniających jej warunek na cechach (tabela 8)",
        "czułość albo precyzja poniżej 95%",
    ),
    "S6": (
        "Liczenie w czasie lokalnym nie zmienia kolejności zdarzeń w żadnej cesze",
        "zdarzenia z godziny "
        "zmiany czasu, które mają w tej samej godzinie inny wiersz z tego samego urządzenia albo konta (tabela 9)",
        "choć jedno takie zdarzenie",
    ),
    "S6b": (
        "W zdarzeniach z S6 czas lokalny nie zmienia żadnej cechy, bo jedyne wiersze z tej samej godziny to próby "
        "płatności za samo zamówienie (dopisany po wyniku S6)",
        "pary z S6: czy wiersz to próba za samo "
        "zamówienie i czy w czasie lokalnym jest przed zamówieniem (tabela 9)",
        "choć jedna inna para albo próba nie przed zamówieniem",
    ),
    "S7": (
        "Historia kont na początku 2024 jest tak samo pełna jak rok później",
        "odsetek zdarzeń bez wcześniejszej " "aktywności konta w styczniu 2024 wobec stycznia 2025 (tabela 10)",
        "różnica ponad 5 punktów procentowych",
    ),
}


def _l(x, miejsca: int = 0) -> str:
    """Liczba po polsku: spacja między tysiącami, przecinek dziesiętny; pusta wartość jako „–”."""
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    tekst = f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return tekst


def _tabela(naglowki: list[str], wiersze: list[list]) -> str:
    linie = ["| " + " | ".join(naglowki) + " |", "|" + "---|" * len(naglowki)]
    linie += ["| " + " | ".join(str(k) for k in w) + " |" for w in wiersze]
    return "\n".join(linie)


def tabele_markdown(w: dict) -> str:
    werdykt = {s["id"]: s["werdykt"] for s in w["sprawdziany"]}
    s1, s3a, s4 = w["s1_kompletnosc"], w["s3a_bez_decyzji"], w["s4_przeliczenie"]
    s6_dni = list(w["s6_czas_lokalny"].values())
    s7 = pd.DataFrame(w["s7_poczatek_danych"]["miesiecznie"])
    s7p = s7.pivot(index="miesiac", columns="typ_zdarzenia", values="bez_historii_pct")
    czesci = []

    # Tabela 1
    wynik = {
        "S1": f"{_l(s1['wiersze'])} wierszy i {_l(s1['klucze'])} kluczy na {_l(s1['zdarzenia_od_2024'])} zdarzeń; "
        f"{sum(s1['naruszenia'].values())} naruszeń",
        "S2": "; ".join(
            f"{c['chwila'][:16]}: {_l(c['sparowane'])} zdarzeń, {sum(c['roznice'].values())} różnic"
            for c in w["s2_obciecie"]
        ),
        "S3": f"{_l(s3a['sparowane'])} z {_l(s3a['w_tabeli'])} zdarzeń sparowanych, "
        f"{sum(s3a['roznice'].values())} różnic ({_l(s3a['proby_59_zamienione_na_ok'])} prób z kodem 59 zamienionych); "
        f"{sum(w['s3b_nazwy_w_zapytaniach']['uzycia'].values())} użyć nazw",
        "S4": f"{_l(s4['zdarzenia'])} zdarzeń ({_l(s4['losowe_na_typ'])} każdego typu i "
        f"{_l(s4['z_rzadkimi_wartosciami'])} "
        f"z puli {_l(s4['pula_rzadkich'])} z rzadką wartością), {sum(s4['roznice'].values())} różnic",
        "S6": f"{sum(d['z_innym_wierszem'] for d in s6_dni)} z {sum(d['zdarzenia_w_godzinie'] for d in s6_dni)} "
        "zdarzeń z godzin zmiany czasu",
        "S6b": f"{sum(d['pary'] for d in s6_dni)} par; {sum(d['pary_inne_niz_wlasna_proba'] for d in s6_dni)} innych "
        f"niż próba za samo zamówienie; {sum(d['wlasne_proby_nie_wczesniej'] for d in s6_dni)} prób nie przed "
        "zamówieniem",
    }
    wiersze = []
    for id_, (hip, spr, prog) in OPISY_SPRAWDZIANOW.items():
        if id_ == "S5":
            for kod, r in w["s5_reguly"].items():
                wiersze.append(
                    [
                        f"S5 {kod}",
                        hip,
                        spr,
                        prog,
                        f"czułość {_l(100 * r['czulosc'], 2)}%, precyzja " f"{_l(100 * r['precyzja'], 2)}%",
                        werdykt[f"S5 {kod}"],
                    ]
                )
        elif id_ == "S7":
            for typ in ("zamowienie", "punkty"):
                a, b = s7p.loc["2024-01", typ], s7p.loc["2025-01", typ]
                wiersze.append(
                    [
                        f"S7 {NAZWY_TYPOW[typ]}",
                        hip,
                        spr,
                        prog,
                        f"{_l(a, 2)}% wobec {_l(b, 2)}% " f"(różnica {_l(a - b, 2)} pp)",
                        werdykt[f"S7 {typ}"],
                    ]
                )
        else:
            wiersze.append([id_, hip, spr, prog, wynik[id_], werdykt[id_]])
    czesci.append(
        "### Tabela 1. Sprawdziany\n\n"
        + _tabela(["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"], wiersze)
    )

    # Tabela 2
    wiersze = [[f"`{k}`", o["grupa"], o["opis"], o.get("pusta_gdy", "nigdy")] for k, o in opis_kolumn().items()]
    czesci.append(
        "### Tabela 2. Kolumny tabeli `cechy_zdarzen` (z `katalog.yaml`)\n\n"
        + _tabela(["Kolumna", "Grupa", "Co znaczy", "Pusta, gdy"], wiersze)
    )

    # Tabela 3
    u = w["uzasadnienia"]
    pk = u["punkty_konto_zalozone_pozniej"]
    czesci.append(
        "### Tabela 3a. Operacje punktowe a konto e-sklepu w `ryzyko_zdarzenia.id_konta`\n\n"
        + _tabela(
            [
                "Operacje punktowe z `id_konta`",
                "Konto założone po dniu operacji",
                "W tym konto bez zamówienia przed operacją",
            ],
            [
                [
                    _l(pk["operacje_punktowe_z_id_konta"]),
                    _l(pk["konto_zalozone_po_dniu_operacji"]),
                    _l(pk["w_tym_bez_zamowienia_konta_wczesniej"]),
                ]
            ],
        )
    )
    czesci.append(
        "### Tabela 3b. Próby płatności z kodem 59 według decyzji reguł\n\n"
        + _tabela(
            ["Decyzja reguł", "Zamówienia z próbami płatności", "Z próbą z kodem 59", "Z próbą przyjętą (`ok`)"],
            [
                [r["decyzja_regul"], _l(r["zamowienia_z_probami"]), _l(r["z_proba_59"]), _l(r["z_proba_ok"])]
                for r in u["kod_59"]
            ],
        )
    )
    czesci.append(
        "### Tabela 3c. Polecenia i ich transakcje weryfikujące według roku polecenia\n\n"
        + _tabela(
            [
                "Rok",
                "Polecenia",
                "Z transakcją weryfikującą",
                "Weryfikacja po poleceniu",
                "Weryfikacja przed poleceniem",
                "Najdłuższe oczekiwanie (dni)",
            ],
            [
                [
                    r["rok"],
                    _l(r["polecenia"]),
                    _l(r["zweryfikowane"]),
                    _l(r["weryfikacja_po_poleceniu"]),
                    _l(r["weryfikacja_przed_poleceniem"]),
                    _l(r["najdluzej_dni"], 2),
                ]
                for r in u["weryfikacja_polecen"]
            ],
        )
    )
    pp = u["proby_za_pozniejsze_zamowienia"]
    wiek = {r["typ_zdarzenia"]: r for r in u["wiek_od_pierwszej_aktywnosci"]}
    czesci.append(
        "### Tabela 3d. Ile zdarzeń dotyczą dwie ostrożne decyzje\n\n"
        + _tabela(
            ["Decyzja", "Zdarzenia, których dotyczy"],
            [
                [
                    "próby płatności za zamówienia złożone po zdarzeniu pomijamy: zdarzenia, którym przybyłaby odmowa",
                    _l(pp["zdarzenia_z_wieksza_liczba_odmow"]),
                ],
                ["to samo: zdarzenia z pominiętą próbą z kartą", _l(pp["zdarzenia_z_pominieta_proba_z_karta"])],
                [
                    "wiek konta od pierwszej aktywności: zamówienia konta założonego w kartotece po dniu zamówienia",
                    _l(wiek["zamowienie"]["konto_esklepu_zalozone_po_dniu_zdarzenia"]),
                ],
                ["to samo: zwroty", _l(wiek["zwrot"]["konto_esklepu_zalozone_po_dniu_zdarzenia"])],
                [
                    "to samo: operacje punktowe członka zarejestrowanego po dniu operacji",
                    _l(wiek["punkty"]["czlonek_zarejestrowany_po_dniu_zdarzenia"]),
                ],
            ],
        )
    )

    # Tabela 4
    k = w["kategorie"]
    czesci.append(
        "### Tabela 4. Zdarzenia w tabeli według rodzaju i metody płatności\n\n"
        + _tabela(
            ["Typ zdarzenia", "Rodzaj zdarzenia", "Zdarzenia", "Kwota (zł): najmniej", "mediana", "najwięcej"],
            [
                [
                    NAZWY_TYPOW[r["typ_zdarzenia"]],
                    r["rodzaj_zdarzenia"],
                    _l(r["zdarzenia"]),
                    _l(r["kwota_min"], 2),
                    _l(r["kwota_mediana"], 2),
                    _l(r["kwota_max"], 2),
                ]
                for r in k["rodzaj_zdarzenia"]
            ],
        )
        + "\n\n"
        + _tabela(
            ["Metoda płatności zamówienia", "Zamówienia"],
            [[r["metoda_platnosci"], _l(r["zdarzenia"])] for r in k["metoda_platnosci"]],
        )
    )

    # Tabela 5
    r = pd.DataFrame(w["rozklady"])
    wiersze = []
    for cecha in r["cecha"].unique():
        wiersz = [f"`{cecha}`"]
        for typ in TYPY:
            x = r[(r["cecha"] == cecha) & (r["typ_zdarzenia"] == typ)].iloc[0]
            if x["puste_pct"] == 100:
                wiersz.append("pusta")
            elif not pd.isna(x["prawda_pct"]):
                wiersz.append(
                    f"tak: {_l(x['prawda_pct'], 2)}%" + (f"; puste {_l(x['puste_pct'], 2)}%" if x["puste_pct"] else "")
                )
            else:
                miejsca = 2 if cecha in KOLUMNY_RZECZYWISTE else 0
                tekst = " / ".join(_l(x[m], miejsca) for m in ("mediana", "p90", "p99", "najwiecej"))
                wiersz.append(tekst + (f"; puste {_l(x['puste_pct'], 2)}%" if x["puste_pct"] else ""))
        wiersze.append(wiersz)
    czesci.append(
        "### Tabela 5. Rozkład cech według typu zdarzenia\n\n"
        + _tabela(["Cecha"] + [f"{NAZWY_TYPOW[t]}: mediana / 90. perc. / 99. perc. / najwięcej" for t in TYPY], wiersze)
    )

    # Tabela 6
    sg = pd.DataFrame(w["sygnaly"])
    wiersze = []
    for opis in SYGNALY:
        wiersz = [opis]
        for typ in TYPY:
            x = sg[(sg["sygnal"] == opis) & (sg["typ_zdarzenia"] == typ)].iloc[0]
            wiersz.append("–" if x["z_cecha"] == 0 else f"{_l(x['z_sygnalem'])} ({_l(x['z_sygnalem_pct'], 3)}%)")
        wiersze.append(wiersz)
    czesci.append(
        "### Tabela 6. Jak rzadkie są wartości odbiegające od zwykłego zdarzenia\n\n"
        + _tabela(["Wartość cechy"] + [f"{NAZWY_TYPOW[t]}: zdarzenia (% typu)" for t in TYPY], wiersze)
    )

    # Tabela 7
    czesci.append(
        "### Tabela 7. Obcięcie danych w chwili C (S2)\n\n"
        + _tabela(
            [
                "Chwila C (czas lokalny)",
                "Zdarzenia sprzed C w kopii",
                "W tabeli",
                "Sparowane",
                "Z nich w 24 h przed C",
                "Różne wartości",
            ],
            [
                [
                    c["chwila"][:16],
                    _l(c["w_kopii"]),
                    _l(c["w_tabeli"]),
                    _l(c["sparowane"]),
                    _l(c["w_ostatnich_24h"]),
                    sum(c["roznice"].values()),
                ]
                for c in w["s2_obciecie"]
            ],
        )
    )

    # Tabela 8
    wiersze = []
    for kod, x in w["s5_reguly"].items():
        bez = (
            "; ".join(
                f"{NAZWY_TYPOW[b['typ_zdarzenia']]} {b['metoda_platnosci']}: {b['zdarzenia']}"
                for b in x["warunek_bez_reguly"]
            )
            or "–"
        )
        wiersze.append(
            [
                kod,
                f"`{x['warunek']}`",
                _l(x["trafienia_reguly"]),
                _l(x["spelnia_warunek"]),
                _l(x["oba"]),
                f"{_l(100 * x['czulosc'], 2)}%",
                f"{_l(100 * x['precyzja'], 2)}%",
                bez,
            ]
        )
    czesci.append(
        "### Tabela 8. Reguły RULES-22 wobec cech (S5)\n\n"
        + _tabela(
            [
                "Reguła",
                "Warunek na cechach",
                "Trafienia reguły",
                "Spełnia warunek",
                "Jedno i drugie",
                "Czułość",
                "Precyzja",
                "Spełnia warunek bez trafienia: typ i metoda płatności",
            ],
            wiersze,
        )
    )

    # Tabela 9
    czesci.append(
        "### Tabela 9. Zdarzenia z godzin zmiany czasu (S6 i S6b)\n\n"
        + _tabela(
            [
                "Dzień",
                "Zmiana na czas",
                "Zdarzenia w godzinie",
                "Z innym wierszem w tej godzinie",
                "Pary",
                "Pary inne niż próba za samo zamówienie",
                "Próby za samo zamówienie nie przed zamówieniem",
            ],
            [
                [
                    dzien,
                    d["zmiana_na"],
                    d["zdarzenia_w_godzinie"],
                    d["z_innym_wierszem"],
                    d["pary"],
                    d["pary_inne_niz_wlasna_proba"],
                    d["wlasne_proby_nie_wczesniej"],
                ]
                for dzien, d in w["s6_czas_lokalny"].items()
            ],
        )
    )

    # Tabela 10
    czesci.append(
        "### Tabela 10. Zdarzenia bez wcześniejszej aktywności konta w miesiącach (S7)\n\n"
        + _tabela(
            ["Miesiąc", "Zamówienia bez historii (%)", "Zwroty bez historii (%)", "Operacje punktowe bez historii (%)"],
            [[m, _l(x["zamowienie"], 2), _l(x["zwrot"], 2), _l(x["punkty"], 2)] for m, x in s7p.iterrows()],
        )
    )

    # Tabela 11
    czesci.append(
        "### Tabela 11. Reguły pustości i zakresu (S1)\n\n"
        + _tabela(["Reguła", "Zdarzenia, które ją łamią"], [[k, v] for k, v in s1["naruszenia"].items()])
    )
    return "\n\n".join(czesci) + "\n"


if __name__ == "__main__":
    main()
