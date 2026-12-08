"""Karty segmentów dla marketingu: dane ekranu `ui/` (GET /segmenty) i lista segmentu do Mailo (GET /segmenty/{kod}).

Stan to ostatnie przeliczenie, czyli najpóźniejszy t0 w `segmenty_historia`. Nazwę i krótki opis segmentu daje
kontrakt segmentacji (`ai/segmentacja/aktywny.opisy_segmentow` dla wersji modelu z historii).

Miary karty: te same definicje co w docs/c1_profile.md, więc na 2026-09-30 dają liczby z kart.
- Okno: 24 miesiące kończące się w t0; transakcje członków segmentu z `sprzedaz_transakcje`, przed zwrotami.
- AOV: suma wartości netto / liczba transakcji.
- Marża: suma `marza_pln` / suma wartości netto (%), obok marża w zł na członka w oknie.
- Udział online: wartość netto zamówień e-sklepu / wartość netto wszystkich zakupów.
- Średnio w Club: te same miary dla wszystkich członków z segmentem albo szumem na t0, czyli kupujących w oknie.

Przykładowi klienci: 3 członkowie segmentu najbliżsi mediany segmentu w przestrzeni 12 cech grupowania
(`cechy_segmentacji` na t0) i udziału mebli, po standaryzacji na wszystkich członkach z cechami (odległość
euklidesowa). Sprawdziany (tests/test_karty_segmentow.py, na bazie z 2026-09-30): każdy przykład ma co najmniej 6 z 12
cech w przedziale międzykwartylowym swojego segmentu i główną kategorię wśród dwóch najczęstszych w segmencie.

Wynik ostatniej kampanii, okno 14 dni od pierwszej wysyłki (`zalozenia.yaml`, `ekran_kart_segmentow`):
- Kampania: najpóźniejsza kampania z wysyłek (`mail_wysylki_2026q3`), której całe okno mieści się w danych sprzedaży
  i która trafiła do grupy testowej segmentu.
- Lista: przeliczenie na ostatni dzień miesiąca przed wysyłką, czyli lista, z której Mailo wysyłał w tym miesiącu.
- Wynik liczymy tylko wtedy, gdy lista powstała przed wysyłką i nikt z grupy kontrolnej nie dostał maila. Inaczej
  karta podaje powód. Przeliczenie wsteczne (`--miesiac`) nadpisuje datę listy, więc wtedy też podaje powód.
- Grupa z mailem: cała grupa testowa segmentu z listy, także osoby, do których mail nie doszedł (np. bez zgody na
  e-mail). Grupę kontrolną losowano z całego segmentu, więc porównanie samych odbiorców maila byłoby nieuczciwe.
- Zakupy: odsetek członków grupy z co najmniej jedną transakcją w oknie (wszystkie zakupy, nie tylko z UTM, bo grupa
  kontrolna nie ma UTM). Marża: suma `marza_pln` tych transakcji na członka grupy.
- Różnica (z mailem − kontrolna) z przedziałem 95% z rozkładu normalnego, dla marży z wariancjami obu grup osobno.
  Werdykt: `wzrost`, gdy cały przedział jest powyżej zera; `spadek`, gdy poniżej; inaczej `brak_pewnej_roznicy`.
- Wypisy: wypisy / wysłane maile w grupie testowej × 1000.
"""

import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Callable, Mapping

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import SCIEZKA_BAZY
from api.adapters.mailo.lista_segmentow import tekst_listy
from api.ai.segmentacja.aktywny import opisy_segmentow
from api.ai.segmentacja.base import SEGMENT_POZA, OpisSegmentu
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA
from api.contexts_boundaries.marketing_bc.przeliczenie_miesieczne import (
    KONTROLNA,
    TESTOWA,
    ZALOZENIA,
    etykieta,
    wartosci_wlasciciela,
)
from api.contexts_boundaries.marketing_bc.segment_czlonka import SegmentyNiedostepne, czytaj

TABELA_WYSYLEK = "mail_wysylki_2026q3"
OKNO_MIESIECY = 24
MIN_KONTROLNA = 30
Z95 = 1.959964
KATEGORIE = {
    "udzial_plytki_standard": "płytki standard",
    "udzial_plytki_premium": "płytki premium",
    "udzial_ceramika_sanitarna": "ceramika sanitarna",
    "udzial_armatura": "armatura",
    "udzial_chemia_kleje": "chemia i kleje",
    "udzial_akcesoria": "akcesoria",
}


MIESIACE = (
    "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
    "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
)  # fmt: skip


def data_pl(d) -> str:
    """Data w komunikacie dla marketingu, np. „31 sierpnia 2026” (tak jak na reszcie ekranu)."""
    d = pd.Timestamp(d)
    return f"{d.day} {MIESIACE[d.month - 1]} {d.year}"


class NieznanySegment(LookupError):
    """W ostatnim przeliczeniu nie ma segmentu o tym kodzie."""


@dataclass(frozen=True)
class ZrodloKart:
    """Skąd czytamy: baza, wartości właściciela i opisy segmentów według wersji (testy podają własne)."""

    baza: Path = SCIEZKA_BAZY
    zalozenia: Path = ZALOZENIA
    opisy: Callable[[str], Mapping[int, OpisSegmentu]] = opisy_segmentow

    def karty(self) -> dict:
        return karty_segmentow(self)

    def lista(self, kod: str) -> tuple[str, str]:
        return lista_segmentu(self, kod)


def ustawienia_ekranu(sciezka: Path = ZALOZENIA) -> dict[str, Any]:
    z = yaml.safe_load(Path(sciezka).read_text(encoding="utf-8"))
    ekran = z["ekran_kart_segmentow"]
    return {
        "okno_dni": int(ekran["okno_wyniku_kampanii_dni"]["wartosc"]),
        "przykladowi_klienci": int(ekran["przykladowi_klienci"]["wartosc"]),
        "polityka_wysylki": " ".join(z["polityka_wysylki"]["dla_marketingu"].split()),
        "grupa_kontrolna_pct": wartosci_wlasciciela(sciezka)["grupa_kontrolna_pct"],
    }


# --------------------------------------------------------------------------------------------------------------------
# Stan przeliczenia
# --------------------------------------------------------------------------------------------------------------------


def _stan(con) -> dict:
    jest = con.execute(
        "SELECT count(*) FROM information_schema.tables WHERE table_name = 'segmenty_historia'"
    ).fetchone()[0]
    t0 = con.execute("SELECT max(t0) FROM segmenty_historia").fetchone()[0] if jest else None
    if t0 is None:
        raise SegmentyNiedostepne("Segmenty nie zostały jeszcze przeliczone, więc nie ma kart do pokazania.")
    wersje = con.execute(
        "SELECT wersja_modelu, max(przeliczono) FROM segmenty_historia WHERE t0 = $t0 GROUP BY 1", {"t0": t0}
    ).fetchall()
    if len(wersje) != 1:
        raise SegmentyNiedostepne(f"Przeliczenie na {t0} ma kilka wersji modelu naraz: {[w[0] for w in wersje]}.")
    return {"t0": t0, "wersja_modelu": wersje[0][0], "przeliczono": wersje[0][1]}


# --------------------------------------------------------------------------------------------------------------------
# Miary segmentów
# --------------------------------------------------------------------------------------------------------------------

ZAPYTANIE_MIARY = f"""
WITH h AS (SELECT id_czlonka, segment, grupa FROM segmenty_historia WHERE t0 = $t0),
czlonkowie AS (
    SELECT t.id_czlonka, count(*) AS transakcje, sum(t.wartosc_netto) AS netto, sum(t.marza_pln) AS marza,
           coalesce(sum(t.wartosc_netto) FILTER (WHERE t.kanal = 'e-sklep'), 0) AS esklep
    FROM sprzedaz_transakcje t
    WHERE t.data_czas >= CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL {OKNO_MIESIECY} MONTH
      AND t.data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
      AND t.id_czlonka IN (SELECT id_czlonka FROM h)
    GROUP BY 1
)
SELECT h.segment, count(*) AS czlonkowie,
       count(*) FILTER (WHERE h.grupa = '{TESTOWA}') AS testowa,
       count(*) FILTER (WHERE h.grupa = '{KONTROLNA}') AS kontrolna,
       coalesce(sum(c.transakcje), 0) AS transakcje, coalesce(sum(c.netto), 0) AS netto,
       coalesce(sum(c.marza), 0) AS marza, coalesce(sum(c.esklep), 0) AS esklep
FROM h LEFT JOIN czlonkowie c USING (id_czlonka)
GROUP BY 1
ORDER BY 1
"""


def _miary(sumy: Mapping[str, float]) -> dict[str, float | None]:
    def iloraz(a: float, b: float, mnoznik: float = 1.0) -> float | None:
        return float(mnoznik * a / b) if b else None

    return {
        "aov_netto": iloraz(sumy["netto"], sumy["transakcje"]),
        "marza_pct": iloraz(sumy["marza"], sumy["netto"], 100),
        "marza_na_czlonka": iloraz(sumy["marza"], sumy["czlonkowie"]),
        "online_pct": iloraz(sumy["esklep"], sumy["netto"], 100),
    }


# --------------------------------------------------------------------------------------------------------------------
# Przykładowi klienci
# --------------------------------------------------------------------------------------------------------------------


def udzial_mebli(cechy: pd.DataFrame) -> pd.Series:
    """Meble to reszta do 100% z sześciu udziałów kategorii (te same pozycje, co w docs/c1_weryfikacja.md)."""
    return (1.0 - cechy[list(KATEGORIE)].sum(axis=1)).clip(lower=0.0)


def przykladowi_klienci(cechy: pd.DataFrame, segment: pd.Series, ile: int) -> dict[int, list[dict]]:
    """Dla każdego segmentu `ile` członków najbliżej mediany segmentu w 12 cechach i udziale mebli po standaryzacji.

    Udział mebli dokładamy, bo nie jest cechą grupowania: bez niego najbliżej mediany wypadali członkowie z niskimi
    sześcioma udziałami kategorii, czyli z dużym udziałem mebli, choć meble nie są główną kategorią w żadnym segmencie.
    """
    x = np.column_stack([cechy[list(CECHY_GRUPOWANIA)].to_numpy(dtype=float), udzial_mebli(cechy).to_numpy()])
    odchylenie = x.std(axis=0)
    z = (x - x.mean(axis=0)) / np.where(odchylenie > 0, odchylenie, 1.0)
    numery = segment.reindex(cechy.index).to_numpy()
    wynik = {}
    for s in sorted({int(v) for v in numery if not pd.isna(v) and int(v) != SEGMENT_POZA}):
        wiersze = np.flatnonzero(numery == s)
        odleglosc = np.sqrt(((z[wiersze] - np.median(z[wiersze], axis=0)) ** 2).sum(axis=1))
        kolejnosc = np.lexsort((cechy.index.to_numpy()[wiersze], odleglosc))[:ile]
        wynik[s] = [_opis_klienta(cechy.iloc[wiersze[i]], str(cechy.index[wiersze[i]])) for i in kolejnosc]
    return wynik


def _opis_klienta(c: pd.Series, id_czlonka: str) -> dict:
    udzialy = {nazwa: float(c[kolumna]) for kolumna, nazwa in KATEGORIE.items()}
    udzialy["meble"] = max(0.0, 1.0 - sum(udzialy.values()))
    glowna = max(udzialy, key=udzialy.get)
    return {
        "id_czlonka": id_czlonka,
        "zakupy": int(c["f_transakcje"]),
        "sredni_koszyk": float(c["sprzedaz_netto_pln"] / c["f_transakcje"]) if c["f_transakcje"] else None,
        "online_pct": float(100 * c["udzial_esklepu"]),
        "dni_od_zakupu": int(c["r_dni"]),
        "glowna_kategoria": glowna,
        "glowna_kategoria_pct": float(100 * udzialy[glowna]),
    }


# --------------------------------------------------------------------------------------------------------------------
# Wynik ostatniej kampanii
# --------------------------------------------------------------------------------------------------------------------

ZAPYTANIE_KAMPANIE = f"""
WITH koniec AS (SELECT max(data_czas) AS koniec FROM sprzedaz_transakcje),
kampanie AS (SELECT id_kampanii, min(wyslano) AS start FROM {TABELA_WYSYLEK} GROUP BY 1),
pelne AS (
    SELECT k.id_kampanii, k.start, last_day(CAST(k.start AS DATE) - INTERVAL 1 MONTH) AS t0_listy
    FROM kampanie k, koniec
    WHERE k.start + to_days($okno) <= koniec.koniec
)
SELECT p.id_kampanii, p.start, p.t0_listy, m.tytul, m.temat_kampanii AS temat, h.segment,
       count(h.id_czlonka) FILTER (WHERE h.grupa = '{TESTOWA}') AS testowa_z_mailem,
       count(h.id_czlonka) FILTER (WHERE h.grupa = '{KONTROLNA}') AS kontrolna_z_mailem
FROM pelne p
JOIN mail_kampanie m USING (id_kampanii)
LEFT JOIN {TABELA_WYSYLEK} w USING (id_kampanii)
LEFT JOIN segmenty_historia h ON h.id_czlonka = w.id_czlonka AND h.t0 = p.t0_listy
GROUP BY ALL
ORDER BY p.start DESC, p.id_kampanii, h.segment
"""

ZAPYTANIE_GRUPY = f"""
WITH lista AS (SELECT id_czlonka, grupa FROM segmenty_historia WHERE t0 = $t0 AND segment = $segment),
mail AS (SELECT id_czlonka, wypis FROM {TABELA_WYSYLEK} WHERE id_kampanii = $kampania),
zakupy AS (
    SELECT id_czlonka, count(*) AS zakupy, sum(marza_pln) AS marza
    FROM sprzedaz_transakcje
    WHERE data_czas >= $start AND data_czas < $start + to_days($okno)
      AND id_czlonka IN (SELECT id_czlonka FROM lista)
    GROUP BY 1
)
SELECT l.id_czlonka, l.grupa, m.id_czlonka IS NOT NULL AS dostal, coalesce(m.wypis, false) AS wypis,
       coalesce(z.zakupy, 0) AS zakupy, coalesce(z.marza, 0) AS marza
FROM lista l
LEFT JOIN mail m USING (id_czlonka)
LEFT JOIN zakupy z USING (id_czlonka)
"""


def _kampania(w: pd.Series) -> dict:
    return {
        "id_kampanii": w["id_kampanii"],
        "tytul": w["tytul"],
        "temat": w["temat"],
        "data_wysylki": pd.Timestamp(w["start"]).date().isoformat(),
    }


def _brak(powod: str, kod: str, kampania: dict | None, okno: int) -> dict:
    return {"status": "brak_wyniku", "kod_powodu": kod, "powod": powod, "kampania": kampania, "okno_dni": okno}


def porownaj_grupy(czlonkowie: pd.DataFrame) -> dict:
    """Wynik z wierszy członków (kolumny `grupa`, `dostal`, `wypis`, `zakupy`, `marza`)."""
    t = czlonkowie[czlonkowie["grupa"] == TESTOWA]
    k = czlonkowie[czlonkowie["grupa"] == KONTROLNA]

    def grupa(g: pd.DataFrame) -> dict:
        return {
            "czlonkowie": int(len(g)),
            "kupujacy": int((g["zakupy"] > 0).sum()),
            "kupujacy_pct": float(100 * (g["zakupy"] > 0).mean()),
            "marza_na_czlonka": float(g["marza"].mean()),
        }

    gt, gk = grupa(t), grupa(k)
    roznica_marzy = gt["marza_na_czlonka"] - gk["marza_na_czlonka"]
    blad_marzy = math.sqrt(t["marza"].var(ddof=1) / len(t) + k["marza"].var(ddof=1) / len(k))
    pt, pk = gt["kupujacy_pct"] / 100, gk["kupujacy_pct"] / 100
    roznica_kup = 100 * (pt - pk)
    blad_kup = 100 * math.sqrt(pt * (1 - pt) / len(t) + pk * (1 - pk) / len(k))
    ci_marzy = [roznica_marzy - Z95 * blad_marzy, roznica_marzy + Z95 * blad_marzy]
    werdykt = "wzrost" if ci_marzy[0] > 0 else "spadek" if ci_marzy[1] < 0 else "brak_pewnej_roznicy"
    maile = t[t["dostal"]]
    return {
        "z_mailem": {**gt, "maile": int(len(maile))},
        "kontrolna": gk,
        "roznica_marzy_na_czlonka": {"wartosc": roznica_marzy, "ci95": ci_marzy},
        "roznica_kupujacych_pkt": {
            "wartosc": roznica_kup,
            "ci95": [roznica_kup - Z95 * blad_kup, roznica_kup + Z95 * blad_kup],
        },
        "wypisy_na_1000_maili": float(1000 * maile["wypis"].sum() / len(maile)) if len(maile) else None,
        "werdykt": werdykt,
    }


def wyniki_kampanii(con, segmenty: list[int], okno: int) -> dict[int, dict]:
    kampanie = con.execute(ZAPYTANIE_KAMPANIE, {"okno": okno}).df()
    koniec = con.execute("SELECT max(data_czas) FROM sprzedaz_transakcje").fetchone()[0]
    if kampanie.empty:
        powod = (
            f"Nie ma jeszcze kampanii, od której minęło {okno} dni (dane sprzedaży kończą się " f"{data_pl(koniec)})."
        )
        return {s: _brak(powod, "brak_kampanii", None, okno) for s in segmenty}
    najnowsza = kampanie.iloc[0]
    lista_istnieje = con.execute(
        "SELECT count(*) > 0 FROM segmenty_historia WHERE t0 = $t0", {"t0": najnowsza["t0_listy"]}
    ).fetchone()[0]
    opis_najnowszej = f"{najnowsza['id_kampanii']} z {data_pl(najnowsza['start'])}"
    wynik = {}
    for s in segmenty:
        trafione = kampanie[(kampanie["segment"] == s) & (kampanie["testowa_z_mailem"] > 0)]
        if trafione.empty and not lista_istnieje:
            wynik[s] = _brak(
                f"Ostatnia kampania z pełnymi {okno} dniami ({opis_najnowszej}) poszła bez listy segmentów z grupą "
                f"kontrolną (brak listy na {data_pl(najnowsza['t0_listy'])}), więc nie ma z kim porównać.",
                "brak_listy",
                _kampania(najnowsza),
                okno,
            )
            continue
        if trafione.empty:
            wynik[s] = _brak(
                f"Żadna kampania, od której minęło już {okno} dni, nie trafiła do grupy testowej tego segmentu "
                f"(ostatnia taka kampania to {opis_najnowszej}).",
                "segment_bez_kampanii",
                None,
                okno,
            )
            continue
        w = trafione.iloc[0]
        wynik[s] = _wynik_segmentu(con, s, w, okno)
    return wynik


def _wynik_segmentu(con, s: int, w: pd.Series, okno: int) -> dict:
    kampania = _kampania(w)
    start, t0_listy = pd.Timestamp(w["start"]).to_pydatetime(), w["t0_listy"]
    przeliczono = con.execute(
        "SELECT max(przeliczono) FROM segmenty_historia WHERE t0 = $t0", {"t0": t0_listy}
    ).fetchone()[0]
    if przeliczono > start:
        return _brak(
            f"Lista z grupą kontrolną na {data_pl(t0_listy)} powstała {data_pl(przeliczono)}, czyli po wysyłce "
            f"kampanii {w['id_kampanii']} ({data_pl(start)}). Grupa kontrolna nie była wtedy wyłączona z wysyłki, "
            "więc nie da się zmierzyć, ile dał mail.",
            "lista_po_wysylce",
            kampania,
            okno,
        )
    czlonkowie = con.execute(
        ZAPYTANIE_GRUPY, {"t0": t0_listy, "segment": s, "kampania": w["id_kampanii"], "start": start, "okno": okno}
    ).df()
    kontrolna = czlonkowie[czlonkowie["grupa"] == KONTROLNA]
    if int(w["kontrolna_z_mailem"]) > 0:
        return _brak(
            f"Kampanię {w['id_kampanii']} dostało {int(w['kontrolna_z_mailem'])} z {len(kontrolna)} członków grupy "
            "kontrolnej, więc ta grupa nie pokazuje zakupów bez maila.",
            "kontrolna_dostala_mail",
            kampania,
            okno,
        )
    if len(kontrolna) < MIN_KONTROLNA or (czlonkowie["grupa"] == TESTOWA).sum() < MIN_KONTROLNA:
        return _brak(
            f"Grupa kontrolna ma {len(kontrolna)} członków, za mało, żeby porównanie coś mówiło "
            f"(potrzeba co najmniej {MIN_KONTROLNA}).",
            "za_mala_grupa",
            kampania,
            okno,
        )
    return {"status": "wynik", "kampania": kampania, "okno_dni": okno, **porownaj_grupy(czlonkowie)}


# --------------------------------------------------------------------------------------------------------------------
# Karty i lista
# --------------------------------------------------------------------------------------------------------------------


def _odczyt_kart(con, zrodlo: ZrodloKart) -> dict:
    ust = ustawienia_ekranu(zrodlo.zalozenia)
    stan = _stan(con)
    t0 = stan["t0"]
    sumy = con.execute(ZAPYTANIE_MIARY, {"t0": t0}).df()
    historia = con.execute(
        "SELECT id_czlonka, segment FROM segmenty_historia WHERE t0 = $t0 ORDER BY id_czlonka", {"t0": t0}
    ).df()
    cechy = con.execute(
        "SELECT * FROM cechy_segmentacji WHERE t0 = $t0 AND id_czlonka IN (SELECT id_czlonka FROM segmenty_historia "
        "WHERE t0 = $t0) ORDER BY id_czlonka",
        {"t0": t0},
    ).df()
    if len(cechy) != len(historia):
        raise SegmentyNiedostepne(f"Cechy na {t0} nie zgadzają się z historią segmentów; przelicz miesiąc od nowa.")
    cechy = cechy.set_index("id_czlonka")
    numery = [int(s) for s in sumy["segment"] if int(s) != SEGMENT_POZA]
    przyklady = przykladowi_klienci(cechy, historia.set_index("id_czlonka")["segment"], ust["przykladowi_klienci"])
    kampanie = wyniki_kampanii(con, numery, ust["okno_dni"])
    club = con.execute("SELECT count(*) FROM club_czlonkowie").fetchone()[0]
    return {"stan": stan, "ust": ust, "sumy": sumy, "przyklady": przyklady, "kampanie": kampanie, "club": club}


_PAMIEC: dict[tuple, dict] = {}


def karty_segmentow(zrodlo: ZrodloKart | None = None) -> dict:
    """Dane ekranu kart. Liczenie trwa kilka sekund, więc wynik trzymamy w pamięci do następnego przeliczenia."""
    zrodlo = zrodlo or ZrodloKart()
    stan = czytaj(zrodlo.baza, _stan)
    klucz = (str(zrodlo.baza), str(zrodlo.zalozenia), id(zrodlo.opisy), stan["t0"], stan["przeliczono"])
    if klucz not in _PAMIEC:
        wynik = _karty(zrodlo)
        _PAMIEC.clear()
        _PAMIEC[klucz] = wynik
    return _PAMIEC[klucz]


def _karty(zrodlo: ZrodloKart) -> dict:
    d = czytaj(zrodlo.baza, lambda con: _odczyt_kart(con, zrodlo))
    stan, ust, sumy = d["stan"], d["ust"], d["sumy"]
    opisy = zrodlo.opisy(stan["wersja_modelu"])
    wszyscy = sumy[["czlonkowie", "transakcje", "netto", "marza", "esklep"]].sum()
    szum = sumy[sumy["segment"] == SEGMENT_POZA]
    karty = []
    for w in sumy[sumy["segment"] != SEGMENT_POZA].itertuples():
        s = int(w.segment)
        opis = opisy.get(s)
        kod = etykieta(s)
        karty.append(
            {
                "kod": kod,
                "numer": s,
                "nazwa": opis.nazwa if opis else None,
                "opis": opis.opis if opis else None,
                "karta_zatwierdzona": opis is not None,
                "czlonkowie": int(w.czlonkowie),
                "udzial_w_kupujacych_pct": float(100 * w.czlonkowie / wszyscy["czlonkowie"]),
                **_miary({k: getattr(w, k) for k in ("czlonkowie", "transakcje", "netto", "marza", "esklep")}),
                "lista": {
                    "czlonkowie": int(w.czlonkowie),
                    "testowa": int(w.testowa),
                    "kontrolna": int(w.kontrolna),
                    "gotowa": int(w.testowa + w.kontrolna) == int(w.czlonkowie),
                    "adres": f"/segmenty/{kod}/lista.csv",
                },
                "przykladowi_klienci": d["przyklady"].get(s, []),
                "ostatnia_kampania": d["kampanie"][s],
            }
        )
    # Najpierw karty zatwierdzone, potem pozostałe; w obu grupach od największego segmentu.
    karty.sort(key=lambda k: (not k["karta_zatwierdzona"], -k["czlonkowie"], k["numer"]))
    return {
        "stan_na": stan["t0"].isoformat(),
        "przeliczono": stan["przeliczono"].isoformat(),
        "wersja_modelu": stan["wersja_modelu"],
        "okno_miesiecy": OKNO_MIESIECY,
        "okno_kampanii_dni": ust["okno_dni"],
        "grupa_kontrolna_pct": ust["grupa_kontrolna_pct"],
        "polityka_wysylki": ust["polityka_wysylki"],
        "czlonkowie_club": int(d["club"]),
        "kupujacy_w_oknie": int(wszyscy["czlonkowie"]),
        "szum": int(szum["czlonkowie"].sum()),
        "srednio_w_club": _miary(wszyscy.to_dict()),
        "segmenty": karty,
    }


def lista_segmentu(zrodlo: ZrodloKart | None, kod: str) -> tuple[str, str]:
    """Nazwa pliku i treść CSV w formacie importu Mailo dla segmentu `kod` (np. S9) z ostatniego przeliczenia."""
    zrodlo = zrodlo or ZrodloKart()
    trafienie = re.fullmatch(r"S(\d{1,3})", kod)
    if not trafienie:
        raise NieznanySegment(f"Nie ma segmentu o kodzie {kod}; kody mają postać S0, S1, …")
    numer = int(trafienie.group(1))

    def odczyt(con) -> tuple[date, pd.DataFrame]:
        t0 = _stan(con)["t0"]
        wiersze = con.execute(
            "SELECT id_czlonka, segment, grupa FROM segmenty_historia WHERE t0 = $t0 AND segment = $s",
            {"t0": t0, "s": numer},
        ).df()
        return t0, wiersze

    t0, wiersze = czytaj(zrodlo.baza, odczyt)
    if wiersze.empty:
        raise NieznanySegment(f"W przeliczeniu na {t0} nie ma segmentu {kod}.")
    if wiersze["grupa"].isna().any():
        raise SegmentyNiedostepne("Lista nie jest jeszcze gotowa: przeliczenie tego miesiąca nie wylosowało grup.", 60)
    wiersze["segment"] = wiersze["segment"].map(etykieta)
    return f"mailo_{kod}_{t0.isoformat()}.csv", tekst_listy(wiersze)
