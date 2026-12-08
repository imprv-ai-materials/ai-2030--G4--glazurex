"""Wiadomości strumienia zdarzeń ryzyka: rodzaje, czas, kolejność i budowa z glazurex.duckdb.

Strumień to jeden temat Kafki z jedną partycją (`TEMAT`), więc wszystkie wiadomości mają jedną, globalną kolejność
czasu. Wiadomość to słownik JSON z polami `wiadomosc` (rodzaj) i `czas`: chwila w czasie lokalnym Europe/Warsaw,
w mikrosekundach od 1970-01-01 00:00 czasu lokalnego (bez strefy, jak `czas_lokalny` w `cechy_zdarzen`). Czasy w danych
mają mikrosekundy, a w Q1 2026 1 489 chwil ma więcej niż jedno zdarzenie, więc mikrosekundy są potrzebne.

Rodzaje wiadomości (kolejność przy tej samej chwili jak w `RANGA`):
- `etykieta`: potwierdzone nadużycie konta grafu, o 00:00 dnia `data_etykiety` (tylko dla grafu w tle);
- `uzycie`: konto grafu użyło obiektu (urządzenia, karty, telefonu, adresu, paczkomatu): krawędź z `graf/uzycia.sql`;
- `weryfikacja`: transakcja weryfikująca polecenie Club (`id_zamowienia_weryfikujacego`) w chwili tej transakcji;
- `platnosc`: próba autoryzacji z `platnosci` z kontem i urządzeniem zamówienia (`cechy/proby_platnosci.sql`);
- `zdarzenie`: zdarzenie ryzyka z polami znanymi w chwili decyzji; `czas` liczy producent, a konsument sprawdza go,
  przeliczając `data_czas_utc` na czas lokalny;
- `koniec`: producent skończył.
Rozruch (`rozruch.py`) używa jeszcze rodzaju `historia`: wiersz dziennika aktywności konta sprzed początku strumienia
(też zamówienia i zwroty z 2023 roku, które nie są zdarzeniami ryzyka), ale go nie wysyła.

Zapytania czytają tabele tymczasowe z `ai/fraud_model/cechy` (`cz_*`) i z `ai/fraud_model/graf` (`gr_*`), więc
wiadomości mają te same pola i to samo „konto” co tabele `cechy_zdarzen` i `cechy_grafu`.
"""

import heapq
from collections.abc import Iterable, Iterator
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pandas as pd

from api.ai.fraud_model.cechy import zapis as cechy_zapis
from api.ai.fraud_model.graf import zapis as graf_zapis

TEMAT = "ryzyko.strumien"
STREFA = ZoneInfo("Europe/Warsaw")
US = 1_000_000
GODZINA_US = 3_600 * US
DZIEN_US = 86_400 * US
SLOT_US = 15 * 60 * US  # graf w tle przelicza cechy co 15 minut czasu zdarzeń
RANGA = {"etykieta": 0, "uzycie": 1, "weryfikacja": 2, "platnosc": 3, "historia": 4, "zdarzenie": 4, "koniec": 9}
POCZATEK = datetime(1970, 1, 1)

# Q1 2026 w czasie lokalnym: okres, który odtwarza producent
OD_Q1, DO_Q1 = "2026-01-01 00:00:00", "2026-04-01 00:00:00"


# ----------------------------------------------------------------------------- czas


def us(chwila: datetime | pd.Timestamp) -> int:
    """Mikrosekundy od 1970-01-01 dla czasu bez strefy (lokalnego)."""
    return (pd.Timestamp(chwila) - pd.Timestamp(POCZATEK)) // pd.Timedelta(microseconds=1)


def us_serii(czasy: pd.Series) -> pd.Series:
    return pd.to_datetime(czasy).astype("datetime64[us]").astype("int64")


def chwila(mikrosekundy: int) -> pd.Timestamp:
    return pd.Timestamp(POCZATEK) + pd.Timedelta(microseconds=int(mikrosekundy))


def lokalny_z_utc(tekst_utc: str) -> int:
    """`data_czas_utc` (ISO, UTC bez strefy) -> czas lokalny Europe/Warsaw w mikrosekundach (jak `timezone(...)`)."""
    utc = datetime.fromisoformat(tekst_utc).replace(tzinfo=UTC)
    return us(utc.astimezone(STREFA).replace(tzinfo=None))


def slot(mikrosekundy: int) -> int:
    """Początek 15-minutowego przedziału, do którego należy chwila (graf w tle liczy migawkę na ten początek)."""
    return mikrosekundy - mikrosekundy % SLOT_US


def dzien(mikrosekundy: int) -> int:
    return mikrosekundy // DZIEN_US


# ----------------------------------------------------------------------------- zapytania

# Kartoteka konta cech (historia_konta.sql): konto e-sklepu albo członek Club.
ZALOZENIE = """
    SELECT id_konta AS konto, data_zalozenia AS dzien FROM esklep_konta
    UNION ALL
    SELECT id_czlonka, data_rejestracji FROM club_czlonkowie
"""

ZAPYTANIE_ZDARZEN = f"""
SELECT z.id_zdarzenia, z.czas_lokalny AS czas, r.data_czas_utc, z.typ_zdarzenia, z.rodzaj_zdarzenia, z.konto,
       z.id_czlonka, z.id_zrodla, z.id_urzadzenia, z.id_adresu_dostawy, a.typ AS typ_adresu_dostawy, z.kwota_pln,
       z.metoda_platnosci, zal.dzien AS zalozenie_konta
FROM cz_zdarzenia z
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
LEFT JOIN esklep_adresy a ON a.id_adresu = z.id_adresu_dostawy
LEFT JOIN ({ZALOZENIE}) zal ON zal.konto = z.konto
WHERE z.czas_lokalny >= $od::TIMESTAMP AND z.czas_lokalny < $do::TIMESTAMP
"""

# Pola grafu zdarzenia (graf/zdarzenia.sql, konta.sql, polecenia.sql): konto grafu, karta, polecany przy poleceniu.
ZAPYTANIE_POL_GRAFU = """
SELECT g.id_zdarzenia, g.konto AS konto_grafu, k.zalozenie AS zalozenie_konta_grafu, g.id_karty,
       p.polecany AS polecany_grafu
FROM gr_zdarzenia g
LEFT JOIN gr_konta k ON k.konto = g.konto
LEFT JOIN gr_polecenia p ON p.poz = g.poz
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
"""

ZAPYTANIE_PROB = """
SELECT id_platnosci, czas, id_zamowienia, id_karty, wynik, kod_odmowy, id_urzadzenia, konto
FROM cz_proby_platnosci
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP
"""

ZAPYTANIE_WERYFIKACJI = """
SELECT o.id_operacji, t.data_czas AS czas
FROM club_punkty_operacje o
JOIN sprzedaz_transakcje t ON t.id_transakcji = o.id_zamowienia_weryfikujacego
WHERE o.typ = 'polecenie' AND t.data_czas >= $od::TIMESTAMP AND t.data_czas < $do::TIMESTAMP
"""

ZAPYTANIE_HISTORII = """
SELECT czas, rodzaj AS rodzaj_zdarzenia, konto, id_urzadzenia, id_zrodla, kwota_pln, id_adresu_dostawy
FROM cz_dziennik
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP
"""

ZAPYTANIE_UZYC = """
SELECT czas, konto, obiekt
FROM gr_uzycia
WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP AND konto IS NOT NULL AND obiekt IS NOT NULL
"""

ZAPYTANIE_ETYKIET = """
SELECT e.data_etykiety::TIMESTAMP AS czas, g.konto
FROM ryzyko_etykiety e
JOIN gr_zdarzenia g USING (id_zdarzenia)
WHERE e.data_etykiety >= $od::TIMESTAMP::DATE AND e.data_etykiety < $do::TIMESTAMP::DATE AND g.konto IS NOT NULL
"""


def _jest_tabela(con, nazwa: str) -> bool:
    return bool(con.execute("SELECT count(*) FROM duckdb_tables() WHERE table_name = $n", {"n": nazwa}).fetchone()[0])


def przygotuj_tabele_cech(con, tylko_brakujace: bool = False) -> None:
    """Tabele tymczasowe `cz_zdarzenia`, `cz_dziennik`, `cz_proby_platnosci` z zapytań `cechy/` (bez liczenia cech)."""
    for nazwa in ("zdarzenia", "dziennik", "proby_platnosci"):
        if not (tylko_brakujace and _jest_tabela(con, f"cz_{nazwa}")):
            con.execute(f"CREATE OR REPLACE TEMP TABLE cz_{nazwa} AS {cechy_zapis.zapytanie(nazwa)}")


def przygotuj_tabele_grafu(con) -> None:
    """Tabele tymczasowe `gr_*` z zapytań `graf/` (bez liczenia grafu)."""
    graf_zapis.przygotuj_tabele(con)


def _rekordy(df: pd.DataFrame, rodzaj: str) -> list[dict]:
    """Wiersze -> wiadomości: `czas` w mikrosekundach, daty i chwile jako tekst ISO, braki jako None."""
    if df.empty:
        return []
    df = df.copy()
    df["czas"] = us_serii(df["czas"])
    for k in df.columns:
        if k == "czas":
            continue
        if pd.api.types.is_datetime64_any_dtype(df[k]):
            df[k] = df[k].map(lambda v: None if pd.isna(v) else pd.Timestamp(v).isoformat())
        elif df[k].dtype == object:
            df[k] = df[k].map(lambda v: v.isoformat() if hasattr(v, "isoformat") else v)
    df = df.astype(object).where(df.notna(), None)
    df.insert(0, "wiadomosc", rodzaj)
    rekordy = df.to_dict("records")
    for w in rekordy:
        w["czas"] = int(w["czas"])
        for k, v in w.items():
            if hasattr(v, "item"):
                w[k] = v.item()
    return rekordy


def wiadomosci_cech(con, od: str, do: str) -> dict[str, list[dict]]:
    """Wiadomości potrzebne konsumentowi cech: zdarzenia, próby płatności i weryfikacje poleceń z [od, do)."""
    przygotuj_tabele_cech(con, tylko_brakujace=True)
    p = {"od": od, "do": do}
    return {
        "zdarzenie": _rekordy(con.execute(ZAPYTANIE_ZDARZEN, p).df(), "zdarzenie"),
        "platnosc": _rekordy(con.execute(ZAPYTANIE_PROB, p).df(), "platnosc"),
        "weryfikacja": _rekordy(con.execute(ZAPYTANIE_WERYFIKACJI, p).df(), "weryfikacja"),
    }


def wiadomosci_grafu(con, od: str, do: str) -> dict[str, list[dict]]:
    """Wiadomości grafu w tle z [od, do): użycia obiektów i etykiety (wymaga `przygotuj_tabele_grafu`)."""
    p = {"od": od, "do": do}
    return {
        "uzycie": _rekordy(con.execute(ZAPYTANIE_UZYC, p).df(), "uzycie"),
        "etykieta": _rekordy(con.execute(ZAPYTANIE_ETYKIET, p).df(), "etykieta"),
    }


def dolacz_pola_grafu(con, zdarzenia: list[dict], od: str, do: str) -> None:
    """Dopisuje do wiadomości `zdarzenie` konto grafu, jego założenie, kartę i polecanego (wymaga tabel `gr_*`)."""
    df = con.execute(ZAPYTANIE_POL_GRAFU, {"od": od, "do": do}).df()
    df["zalozenie_konta_grafu"] = df["zalozenie_konta_grafu"].map(lambda v: None if pd.isna(v) else str(v)[:10])
    pola = df.astype(object).where(df.notna(), None).set_index("id_zdarzenia").to_dict("index")
    for w in zdarzenia:
        w.update(pola.get(w["id_zdarzenia"], {}))


def klucz(w: dict) -> tuple:
    """Kolejność w strumieniu: chwila, rodzaj (`RANGA`), identyfikator."""
    ident = w.get("id_zdarzenia") or w.get("id_platnosci") or w.get("id_operacji") or w.get("obiekt") or ""
    return (w["czas"], RANGA[w["wiadomosc"]], w.get("konto") or "", ident)


def scal(*listy: Iterable[dict]) -> Iterator[dict]:
    """Scala listy wiadomości w jedną kolejność `klucz` (każdą listę sortuje osobno)."""
    return heapq.merge(*(sorted(lista, key=klucz) for lista in listy), key=klucz)
