"""Ekran kontrolera i raport dla kierownika jakości.

API: `api/api/main.py`; ekrany: `ui/app/kontroler` i `ui/app/jakosc`.

Skąd dane:
- `sortownia_wyniki` (`jakosc_operacje.duckdb`): wyniki stacji na sortowni zabrane przez serwer
  (`synchronizacja_sortowni.py`, co 5 minut). Każde zdjęcie ma klasę, pewność, P(ok), decyzję stacji, a płytka do
  kontrolera także zdjęcie i nakładkę Grad-CAM w `sortownia_zdjecia/`.
- `korekty_kontrolera` (`jakosc_operacje.duckdb`): każde kliknięcie kontrolera to nowy wiersz. Zapisujemy kto
  (numer kontrolera z MES), kiedy (czas lokalny serwera), które zdjęcie, werdykt modelu (klasa, pewność, P(ok),
  decyzja stacji, wersja modelu) i decyzję kontrolera. Niczego nie nadpisujemy.
- widok `kolejka_dogrywania`: obowiązuje ostatnie kliknięcie na zdjęciu, niezależnie od tego, kto kliknął. Kontroler,
  który zmienił zdanie, zmienia tym wynik, a historia zostaje w `korekty_kontrolera`. `etykieta_do_uczenia` to decyzja
  z instrukcji wad (`ok` albo jedna z pięciu wad). „Inna wada” nie ma klasy, więc nie uczy modelu, tak jak w Label
  Studio (`stanowisko_oceny.py`). Z tego widoku douczanie modelu bierze dane.
- `glazurex.duckdb` (MES): numery kontrolerów (`mes_sortownia_godz.id_kontrolera`), podział godzin zegara na zmiany
  (`zmiana`, `godzina_zmiany`), odrzuty sortowni i audyt wyjściowy.
- `zalozenia.yaml`: limit kontrolera (odsetek płytek) od Grzegorza Lisa.

Raport (`raport`):
1. **Płytki do kontrolera w każdej godzinie zmiany**: ile zdjęć oceniła stacja i ile z nich poszło do kontrolera,
   wobec limitu z `zalozenia.yaml`. Godziny dzielimy na zmiany jak MES.
2. **Korekty**: płytki dnia skierowane do kontrolera i co z nimi zrobił: zgodził się z modelem, uznał, że to nie
   wada, wskazał inną wadę z listy albo wadę spoza instrukcji; ile czeka; ile razy zmienił zdanie.
3. **Wady krytyczne zatrzymane na sortowni** (audyt wyjściowy z MES, za 1, 7 i 30 dni do dnia audytu). Sortownia
   odrzuciła Z pęknięć i odprysków. Audyt sprawdził S płytek spośród tych, które sortownię przeszły, i znalazł w nich
   A wad krytycznych. Szacunek przepuszczonych: P = A / S × płytki, które przeszły sortownię. Zatrzymane na 100 =
   100 × Z / (Z + P). To recall wad krytycznych całej sortowni (kontroler i stacja razem), a nie samego modelu.
"""

import json
import os
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path

import duckdb
import yaml

from api.adapters.db.polaczenie import polacz, polacz_jakosc
from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as sync

DECYZJE = ("ok", "pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie", "inna_wada")
KRYTYCZNE = ("pekniecie", "odprysk")
ZGODNE_Z_MODELEM = {"naklucie_szkliwa": "inna_wada"}  # nakłucia nie ma w instrukcji, więc kontroler wybiera „inna wada”
OKRESY_AUDYTU = (1, 7, 30)
SCIEZKA_ZALOZEN = Path(__file__).resolve().with_name("zalozenia.yaml")

SCHEMAT = f"""
CREATE SEQUENCE IF NOT EXISTS korekty_kontrolera_id;
CREATE TABLE IF NOT EXISTS korekty_kontrolera (
    id_korekty BIGINT PRIMARY KEY DEFAULT nextval('korekty_kontrolera_id'),
    stacja VARCHAR NOT NULL,
    id VARCHAR NOT NULL,
    id_zdjecia VARCHAR,
    kontroler VARCHAR NOT NULL,
    kiedy TIMESTAMP NOT NULL,
    klasa_modelu VARCHAR NOT NULL,
    pewnosc_modelu DOUBLE NOT NULL,
    p_ok_modelu DOUBLE NOT NULL,
    decyzja_stacji VARCHAR NOT NULL,
    wersja_modelu VARCHAR,
    decyzja_kontrolera VARCHAR NOT NULL CHECK (decyzja_kontrolera IN ({", ".join(f"'{d}'" for d in DECYZJE)}))
);
CREATE OR REPLACE VIEW kolejka_dogrywania AS
SELECT
    k.stacja, k.id, k.id_zdjecia, w.plik_centralny, k.kontroler, k.kiedy, k.klasa_modelu, k.pewnosc_modelu,
    k.wersja_modelu, k.decyzja_kontrolera,
    CASE WHEN k.decyzja_kontrolera = 'inna_wada' THEN NULL ELSE k.decyzja_kontrolera END AS etykieta_do_uczenia,
    k.decyzja_kontrolera = k.klasa_modelu
        OR (k.klasa_modelu = 'naklucie_szkliwa' AND k.decyzja_kontrolera = 'inna_wada') AS zgodna_z_modelem,
    k.klikniecia, k.rozne_odpowiedzi
FROM (
    SELECT *,
        count(*) OVER (PARTITION BY stacja, id) AS klikniecia,
        count(DISTINCT decyzja_kontrolera) OVER (PARTITION BY stacja, id) AS rozne_odpowiedzi,
        row_number() OVER (PARTITION BY stacja, id ORDER BY kiedy DESC, id_korekty DESC) AS kolejnosc
    FROM korekty_kontrolera
) k
LEFT JOIN sortownia_wyniki w USING (stacja, id)
WHERE k.kolejnosc = 1;
"""


class BrakPlytki(LookupError):
    """Serwer nie ma takiego wyniku stacji (`sortownia_wyniki`)."""


def polacz_operacje(sciezka: Path | None = None) -> duckdb.DuckDBPyConnection:
    con = polacz_jakosc(sciezka)
    sync.przygotuj_schemat(con, sync.SCHEMAT)
    sync.przygotuj_schemat(con, SCHEMAT)
    return con


def teraz_lokalnie() -> datetime:
    return datetime.now().replace(microsecond=0)


# --------------------------------------------------------------------------------------------------------------------
# MES i założenia
# --------------------------------------------------------------------------------------------------------------------


def kontrolerzy(con_glazurex) -> list[str]:
    """Numery kontrolerów sortowni z MES (np. KT08)."""
    return [r[0] for r in con_glazurex.execute(
        "SELECT DISTINCT id_kontrolera FROM mes_sortownia_godz WHERE id_kontrolera IS NOT NULL ORDER BY 1"
    ).fetchall()]  # fmt: skip


def zmiany(con_glazurex) -> dict[int, tuple[str, int]]:
    """Godzina zegara → (zmiana, godzina zmiany 1-8), tak jak dzieli je MES; błąd, gdy MES jest niejednoznaczny."""
    wiersze = con_glazurex.execute(
        "SELECT DISTINCT godzina, zmiana, godzina_zmiany FROM mes_sortownia_godz ORDER BY 1"
    ).fetchall()
    wynik = {int(g): (z, int(gz)) for g, z, gz in wiersze}
    if len(wynik) != len(wiersze):
        raise ValueError("MES przypisuje tę samą godzinę zegara do różnych zmian.")
    return wynik


def _zalozenie(nazwa: str, sciezka: Path = SCIEZKA_ZALOZEN) -> dict | None:
    """Wartość z sekcji `kontroler` w zalozenia.yaml (liczba, kto podał, kiedy); None, gdy jej nie ma."""
    wpis = ((yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}).get("kontroler") or {}).get(nazwa)
    if not wpis or wpis.get("wartosc") is None:
        return None
    return {"wartosc": float(wpis["wartosc"]), "podal": str(wpis.get("podal")), "data": str(wpis.get("data"))}


def limit_kontrolera(sciezka: Path = SCIEZKA_ZALOZEN) -> dict | None:
    """Limit kontrolera: najwyżej taki odsetek płytek może sprawdzić (Grzegorz Lis)."""
    wpis = _zalozenie("pojemnosc_kontrolera", sciezka)
    return None if wpis is None else {"odsetek": wpis["wartosc"], "podal": wpis["podal"], "data": wpis["data"]}


def wymog_krytycznych(sciezka: Path = SCIEZKA_ZALOZEN) -> dict | None:
    """Wymóg: co najmniej taki odsetek pęknięć i odprysków ma zostać zatrzymany (Grzegorz Lis)."""
    wpis = _zalozenie("minimalny_recall_wad_krytycznych", sciezka)
    return None if wpis is None else {"odsetek": wpis["wartosc"], "podal": wpis["podal"], "data": wpis["data"]}


# --------------------------------------------------------------------------------------------------------------------
# Ekran kontrolera
# --------------------------------------------------------------------------------------------------------------------


def dni(con) -> list[dict]:
    """Dni z płytkami do kontrolera (najnowsze najpierw): ile płytek, ile z decyzją kontrolera."""
    return con.execute("""
        SELECT CAST(w.czas_przyjecia AS DATE) AS dzien, count(*) AS plytki, count(d.id) AS sprawdzone
        FROM sortownia_wyniki w LEFT JOIN kolejka_dogrywania d USING (stacja, id)
        WHERE w.decyzja = 'do_kontrolera'
        GROUP BY 1 ORDER BY 1 DESC
        """).df().to_dict("records")


def plytki(con, dzien: date | None = None, stacja: str | None = None) -> dict:
    """Płytki dnia skierowane do kontrolera, od najstarszej, z obowiązującą decyzją kontrolera (albo bez niej)."""
    if dzien is None:
        dzien = con.execute(
            "SELECT max(CAST(czas_przyjecia AS DATE)) FROM sortownia_wyniki WHERE decyzja = 'do_kontrolera'"
        ).fetchone()[0]
    ostatni_odbior = con.execute("SELECT max(odebrano) FROM sortownia_wyniki").fetchone()[0]
    if dzien is None:
        return {"dzien": None, "plytki": [], "sprawdzone": 0, "ostatni_odbior": ostatni_odbior}
    df = con.execute(
        """
        SELECT w.stacja, w.id, w.czas_przyjecia, w.id_zdjecia, w.linia, w.id_partii, w.klasa, w.pewnosc, w.p_ok,
               w.prawdopodobienstwa, w.klasa_gradcam, w.prog_p_ok, w.prog_zatwierdzony, w.wersja_modelu,
               w.plik_centralny IS NOT NULL AS ma_zdjecie, w.plik_gradcam_centralny IS NOT NULL AS ma_mape,
               d.decyzja_kontrolera, d.kontroler, d.kiedy, d.klikniecia
        FROM sortownia_wyniki w LEFT JOIN kolejka_dogrywania d USING (stacja, id)
        WHERE w.decyzja = 'do_kontrolera' AND CAST(w.czas_przyjecia AS DATE) = $dzien
          AND ($stacja IS NULL OR w.stacja = $stacja)
        ORDER BY w.czas_przyjecia, w.id
        """,
        {"dzien": dzien, "stacja": stacja},
    ).df()
    wiersze = []
    for r in df.astype(object).where(df.notna(), None).to_dict("records"):
        r["prawdopodobienstwa"] = json.loads(r["prawdopodobienstwa"]) if r["prawdopodobienstwa"] else {}
        r["decyzja"] = (
            {"decyzja": r["decyzja_kontrolera"], "kontroler": r["kontroler"], "kiedy": r["kiedy"],
             "klikniecia": int(r["klikniecia"])}
            if r["decyzja_kontrolera"] else None
        )  # fmt: skip
        for k in ("decyzja_kontrolera", "kontroler", "kiedy", "klikniecia"):
            r.pop(k)
        r["linia"] = None if r["linia"] is None else int(r["linia"])
        wiersze.append(r)
    return {
        "dzien": dzien,
        "plytki": wiersze,
        "sprawdzone": sum(1 for w in wiersze if w["decyzja"]),
        "ostatni_odbior": ostatni_odbior,
    }


def zapisz_korekte(con, stacja: str, id_wyniku: str, kontroler: str, decyzja: str, znani: set[str]) -> dict:
    """Nowy wiersz `korekty_kontrolera` z werdyktem modelu skopiowanym z `sortownia_wyniki`."""
    if decyzja not in DECYZJE:
        raise ValueError(f"Decyzja musi być jedną z {DECYZJE}.")
    if kontroler not in znani:
        raise ValueError(f"Nieznany kontroler {kontroler}; znani z MES: {sorted(znani)}.")
    model = con.execute(
        "SELECT id_zdjecia, klasa, pewnosc, p_ok, decyzja, wersja_modelu FROM sortownia_wyniki"
        " WHERE stacja = $s AND id = $i",
        {"s": stacja, "i": id_wyniku},
    ).fetchone()
    if model is None:
        raise BrakPlytki(f"Serwer nie ma wyniku {id_wyniku} ze stacji {stacja}.")
    kiedy = teraz_lokalnie()
    id_korekty = con.execute(
        """
        INSERT INTO korekty_kontrolera (stacja, id, id_zdjecia, kontroler, kiedy, klasa_modelu, pewnosc_modelu,
                                        p_ok_modelu, decyzja_stacji, wersja_modelu, decyzja_kontrolera)
        VALUES ($s, $i, $z, $k, $t, $km, $pm, $po, $ds, $w, $d) RETURNING id_korekty
        """,
        {
            "s": stacja, "i": id_wyniku, "z": model[0], "k": kontroler, "t": kiedy, "km": model[1],
            "pm": model[2], "po": model[3], "ds": model[4], "w": model[5], "d": decyzja,
        },
    ).fetchone()[0]  # fmt: skip
    obowiazuje = con.execute(
        "SELECT decyzja_kontrolera, klikniecia, zgodna_z_modelem FROM kolejka_dogrywania WHERE stacja = $s AND id = $i",
        {"s": stacja, "i": id_wyniku},
    ).fetchone()
    return {
        "id_korekty": int(id_korekty),
        "stacja": stacja,
        "id": id_wyniku,
        "kontroler": kontroler,
        "kiedy": kiedy,
        "decyzja": decyzja,
        "klasa_modelu": model[1],
        "obowiazujaca": obowiazuje[0],
        "klikniecia": int(obowiazuje[1]),
        "zgodna_z_modelem": bool(obowiazuje[2]),
    }


def plik(con, stacja: str, id_wyniku: str, rodzaj: str) -> Path | None:
    """Zdjęcie (`zdjecie`) albo nakładka Grad-CAM (`gradcam`) z katalogu centralnego; None, gdy go nie ma."""
    kolumna = {"zdjecie": "plik_centralny", "gradcam": "plik_gradcam_centralny"}.get(rodzaj)
    if kolumna is None:
        return None
    w = con.execute(
        f"SELECT {kolumna} FROM sortownia_wyniki WHERE stacja = $s AND id = $i", {"s": stacja, "i": id_wyniku}
    ).fetchone()
    if w is None or w[0] is None:
        return None
    katalog = sync.katalog_zdjec().resolve()
    sciezka = (katalog / w[0]).resolve()
    return sciezka if sciezka.is_relative_to(katalog) and sciezka.exists() else None


# --------------------------------------------------------------------------------------------------------------------
# Raport dla kierownika jakości
# --------------------------------------------------------------------------------------------------------------------


def godziny_zmian(con, con_glazurex, dzien: date) -> list[dict]:
    """Część 1: zdjęcia ocenione przez stację i płytki do kontrolera w każdej godzinie dnia (zmiany jak w MES)."""
    podzial = zmiany(con_glazurex)
    wiersze = con.execute(
        """
        SELECT hour(czas_przyjecia) AS godzina, count(*) AS plytki,
               count(*) FILTER (WHERE decyzja = 'do_kontrolera') AS do_kontrolera
        FROM sortownia_wyniki WHERE CAST(czas_przyjecia AS DATE) = $d GROUP BY 1
        """,
        {"d": dzien},
    ).fetchall()
    wynik = []
    for godzina, plytki_, do_kontrolera in wiersze:
        zmiana, godzina_zmiany = podzial[int(godzina)]
        wynik.append(
            {
                "zmiana": zmiana,
                "godzina_zmiany": godzina_zmiany,
                "od": f"{int(godzina):02d}:00",
                "do": f"{(int(godzina) + 1) % 24:02d}:00",
                "plytki": int(plytki_),
                "do_kontrolera": int(do_kontrolera),
                "odsetek": do_kontrolera / plytki_,
            }
        )
    return sorted(wynik, key=lambda w: (w["zmiana"], w["godzina_zmiany"]))


def korekty_dnia(con, dzien: date) -> dict:
    """Część 2: co kontrolerzy zrobili z płytkami dnia skierowanymi do nich (obowiązuje ostatnie kliknięcie)."""
    w = (
        con.execute(
            """
        SELECT count(*) AS do_kontrolera,
               count(d.id) AS sprawdzone,
               count(*) FILTER (WHERE d.zgodna_z_modelem) AS zgodne,
               count(*) FILTER (WHERE d.decyzja_kontrolera = 'ok') AS nie_wada,
               count(*) FILTER (WHERE NOT d.zgodna_z_modelem AND d.decyzja_kontrolera NOT IN ('ok', 'inna_wada'))
                   AS inna_wada_z_listy,
               count(*) FILTER (WHERE NOT d.zgodna_z_modelem AND d.decyzja_kontrolera = 'inna_wada') AS wada_spoza,
               count(*) FILTER (WHERE d.rozne_odpowiedzi > 1) AS zmiany_zdania,
               count(*) FILTER (WHERE d.decyzja_kontrolera IN ('pekniecie', 'odprysk')) AS krytyczne_wg_kontrolera
        FROM sortownia_wyniki w LEFT JOIN kolejka_dogrywania d USING (stacja, id)
        WHERE w.decyzja = 'do_kontrolera' AND CAST(w.czas_przyjecia AS DATE) = $d
        """,
            {"d": dzien},
        )
        .df()
        .iloc[0]
    )
    wynik = {k: int(v) for k, v in w.items()}
    wynik["czeka"] = wynik["do_kontrolera"] - wynik["sprawdzone"]
    wynik["korekty"] = wynik["nie_wada"] + wynik["inna_wada_z_listy"] + wynik["wada_spoza"]
    kolejka = con.execute("SELECT count(*), count(etykieta_do_uczenia) FROM kolejka_dogrywania").fetchone()
    wynik["kolejka_dogrywania"] = {"zdjecia": int(kolejka[0]), "z_etykieta_do_uczenia": int(kolejka[1])}
    return wynik


def audyt(con_glazurex, do: date, dni_okresu: int, linia: int | None = None) -> dict:
    """Część 3: zatrzymane wady krytyczne na sortowni i szacunek przepuszczonych z audytu wyjściowego (MES)."""
    od = do - timedelta(days=dni_okresu - 1)
    parametry = {"od": od, "do": do, "l": linia}
    s = con_glazurex.execute(
        """
        SELECT sum(plytek), sum(odrzut_pekniecie + odrzut_odprysk),
               sum(odrzut_pekniecie + odrzut_odprysk + odrzut_plama + odrzut_odcien + odrzut_wypaczenie)
        FROM mes_sortownia_godz WHERE data BETWEEN $od AND $do AND ($l IS NULL OR linia = $l)
        """,
        parametry,
    ).fetchone()
    a = con_glazurex.execute(
        """
        SELECT sum(plytek_skontrolowanych), sum(wady_pekniecie + wady_odprysk)
        FROM mes_audyt_wyjsciowy WHERE data BETWEEN $od AND $do AND ($l IS NULL OR linia = $l)
        """,
        parametry,
    ).fetchone()
    plytki_, zatrzymane, odrzuty = (int(x or 0) for x in s)
    skontrolowane, w_audycie = (int(x or 0) for x in a)
    przeszly = plytki_ - odrzuty
    if not skontrolowane or not plytki_:
        return {"od": od, "do": do, "dni": dni_okresu, "linia": linia, "brak_danych": True}
    przepuszczone = przeszly * w_audycie / skontrolowane
    return {
        "od": od,
        "do": do,
        "dni": dni_okresu,
        "linia": linia,
        "brak_danych": False,
        "plytki": plytki_,
        "zatrzymane": zatrzymane,
        "przeszly_sortownie": przeszly,
        "skontrolowane_w_audycie": skontrolowane,
        "krytyczne_w_audycie": w_audycie,
        "co_ktora_plytka_w_audycie": przeszly / skontrolowane,
        "przepuszczone_szacunek": przepuszczone,
        "zatrzymane_na_100": 100 * zatrzymane / (zatrzymane + przepuszczone) if zatrzymane + przepuszczone else None,
    }


def raport(con, con_glazurex, dzien: date | None = None, dzien_audytu: date | None = None) -> dict:
    if dzien is None:
        dzien = con.execute("SELECT max(CAST(czas_przyjecia AS DATE)) FROM sortownia_wyniki").fetchone()[0]
    if dzien_audytu is None:
        dzien_audytu = con_glazurex.execute("SELECT max(data) FROM mes_audyt_wyjsciowy").fetchone()[0]
    linie = [r[0] for r in con_glazurex.execute("SELECT DISTINCT linia FROM mes_audyt_wyjsciowy ORDER BY 1").fetchall()]
    return {
        "dzien": dzien,
        "limit_kontrolera": limit_kontrolera(),
        "wymog_krytycznych": wymog_krytycznych(),
        "godziny": godziny_zmian(con, con_glazurex, dzien) if dzien else [],
        "korekty": korekty_dnia(con, dzien) if dzien else None,
        "dzien_audytu": dzien_audytu,
        "audyt": [audyt(con_glazurex, dzien_audytu, d) for d in OKRESY_AUDYTU] if dzien_audytu else [],
        "audyt_linie": (
            [audyt(con_glazurex, dzien_audytu, max(OKRESY_AUDYTU), int(li)) for li in linie] if dzien_audytu else []
        ),
    }


# --------------------------------------------------------------------------------------------------------------------
# Źródło dla API
# --------------------------------------------------------------------------------------------------------------------


class ZrodloKontrolera:
    """Połączenia z bazą operacyjną działu jakości i z glazurex.duckdb (MES) dla API; kontrolerzy zapamiętani."""

    def __init__(
        self,
        sciezka_operacji: Path | None = None,
        kontrolerzy_: list[str] | None = None,
        polacz_glazurex: Callable[[], duckdb.DuckDBPyConnection] = polacz,
    ) -> None:
        self.sciezka = sciezka_operacji or (
            Path(os.environ["GLAZUREX_JAKOSC_OPERACJE"]) if os.environ.get("GLAZUREX_JAKOSC_OPERACJE") else None
        )
        self._kontrolerzy = kontrolerzy_
        self._polacz_glazurex = polacz_glazurex

    def _operacje(self) -> duckdb.DuckDBPyConnection:
        return polacz_operacje(self.sciezka)

    def kontrolerzy(self) -> list[str]:
        if self._kontrolerzy is None:
            with self._polacz_glazurex() as con:
                self._kontrolerzy = kontrolerzy(con)
        return self._kontrolerzy

    def plytki(self, dzien: date | None = None, stacja: str | None = None) -> dict:
        with self._operacje() as con:
            wynik = plytki(con, dzien, stacja)
        return wynik | {"kontrolerzy": self.kontrolerzy()}

    def dni(self) -> list[dict]:
        with self._operacje() as con:
            return dni(con)

    def zapisz(self, stacja: str, id_wyniku: str, kontroler: str, decyzja: str) -> dict:
        znani = set(self.kontrolerzy())
        with self._operacje() as con:
            return zapisz_korekte(con, stacja, id_wyniku, kontroler, decyzja, znani)

    def plik(self, stacja: str, id_wyniku: str, rodzaj: str) -> Path | None:
        with self._operacje() as con:
            return plik(con, stacja, id_wyniku, rodzaj)

    def raport(self, dzien: date | None = None, dzien_audytu: date | None = None) -> dict:
        with self._operacje() as con, self._polacz_glazurex() as con_glazurex:
            return raport(con, con_glazurex, dzien, dzien_audytu)
