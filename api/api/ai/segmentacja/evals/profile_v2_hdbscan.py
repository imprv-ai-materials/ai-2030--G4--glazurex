"""Profile segmentów Segmentacji v4 (`v2_hdbscan`) i opis szumu na migawce 2026-09-30 (raport docs/c1_profile.md).

Uruchomienie z katalogu głównego repozytorium. W bazie muszą być `konta_techniczne` i `cechy_segmentacji` dla
2026-09-30, a w `versions/v2_hdbscan/artefakty/` zapisany model.

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.profile_v2_hdbscan

Wynik trafia do `evals/wyniki_profile.json`, a tabele do `evals/tabele_profile.md`.

Definicje zapisane 2026-12-08 przed pierwszym uruchomieniem. Okno to 24 miesiące kończące się w dniu t0 (jak w tabeli
`cechy_segmentacji`), a członkowie to 213 916 członków tej tabeli. Segment to `segmenty_uczace()` zapisanego modelu.
- AOV: suma wartości netto transakcji z okna / liczba transakcji (przed zwrotami), dla całego segmentu.
- Marża: suma `marza_pln` transakcji z okna / suma ich wartości netto (przed zwrotami); obok marża w zł na członka.
- Udział online: wartość netto zamówień e-sklepu / wartość netto wszystkich zakupów segmentu.
- Stopa zwrotów: wartość netto zwrotów zakupów z okna zgłoszonych do t0 / wartość netto zakupów segmentu.
- Udział promocji: transakcje z kodem promocji / wszystkie transakcje segmentu.
- Kanał pozyskania i karta wykonawcy: z `club_czlonkowie` (cechy opisowe, nie wchodziły do grupowania).
- Top 5 kategorii: udział kategorii (siedem, z meblami) w wartości netto pozycji segmentu.
- Medoidy: 5 członków segmentu o najmniejszej sumie odległości euklidesowych do wszystkich członków segmentu
  w przestrzeni 12 cech po standaryzacji (skaler zapisanego modelu). Historia zakupów: transakcje z okna z kategoriami
  pozycji i zwrotami zgłoszonymi do t0.
- Szum: te same miary oraz cechy kont: status członka Club i konta e-sklepu (stan na dzień eksportu, czyli na t0),
  e-mail jednorazowy, urządzenie współdzielone (członek łączy się z urządzeniem przez zamówienia e-sklepu, operacje
  punktowe albo zdarzenia ryzyka; urządzenie jest współdzielone, gdy łączy się z co najmniej 2 członkami albo
  co najmniej 2 kontami e-sklepu), operacje punktowe z okna według typu (polecenie, opinia, korekta, wymiana)
  i potwierdzona etykieta nadużycia (`ryzyko_etykiety` przez `ryzyko_zdarzenia.id_czlonka`, wszystkie dotychczasowe).

Sprawdziany zapisane przed pierwszym uruchomieniem. Z docs/c1_hdbscan.md znałem już profil szumu na 12 cechach
(średnio 0,260 płytek premium i 0,260 zwrotów, 23,0% członków z jednym zakupem), ale nie cechy kont.
1. Hipoteza: miary segmentów liczone z surowych tabeli są zgodne z tabelą `cechy_segmentacji`. Sprawdzian: AOV, udział
   online, stopa zwrotów i udział promocji każdego segmentu i szumu policzone dwiema drogami (zapytanie do
   `sprzedaz_transakcje` i `zwroty` oraz sumy kolumn `cechy_segmentacji`). Obala: różnica ponad 0,01 punktu
   procentowego albo ponad 0,01 zł.
2. Hipoteza: segmenty różnią się także miarami spoza grupowania i takimi, które grupowanie widziało tylko pośrednio.
   Sprawdzian: dla AOV, marży, udziału online, stopy zwrotów, udziału promocji, odsetka pozyskanych online i odsetka
   kart wykonawcy rozpiętość między segmentami (maks. minus min.) wobec rozpiętości przy losowo przemieszanych
   segmentach (200 razy, członkowie spoza szumu). Obala dla danej miary: rozpiętość <= najwyższa z losowych.
3. Hipoteza: medoidy to typowi członkowie swoich segmentów. Sprawdzian: ile z 12 cech medoidu leży między 25.
   a 75. percentylem cechy w jego segmencie. Obala: którykolwiek z 50 medoidów ma mniej niż 6 z 12.
4. Hipoteza: szum różni się od członków z segmentem cechami kont. Sprawdzian: dla każdej cechy konta odsetek w szumie
   wobec 1 000 losowych grup tej samej wielkości spośród członków z segmentem (ziarno 0). Obala dla danej cechy: odsetek
   w szumie leży między 0,5. a 99,5. percentylem losowych grup.
5. Hipoteza: szum skupia konta z sygnałem ryzyka. Sygnał ryzyka: status członka różny od `aktywny`, konto e-sklepu
   różne od `aktywne`, urządzenie współdzielone albo etykieta nadużycia. Obala: odsetek takich kont w szumie mniejszy
   niż dwukrotność odsetka wśród członków z segmentem.
"""

import hashlib
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA, wczytaj_cechy
from api.ai.segmentacja.versions.v2_hdbscan import model as v4

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_profile.json"
TABELE = KATALOG / "tabele_profile.md"
T0 = date(2026, 9, 30)
MEDOIDY = 5
LOSOWANIA_SZUMU = 1_000
PERMUTACJE_SEGMENTOW = 200
MIN_CECH_W_IQR = 6
KATEGORIE = (
    "plytki_standard",
    "plytki_premium",
    "ceramika_sanitarna",
    "armatura",
    "chemia_kleje",
    "akcesoria",
    "meble",
)
KANALY = ("salon", "e-sklep", "polecenie", "kampania_social", "targi_budowlane", "aplikacja")
TYPY_PUNKTOW = ("polecenie", "opinia", "korekta", "wymiana")

OKNO = """
okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
transakcje AS (
    SELECT t.*
    FROM sprzedaz_transakcje t, okno o
    WHERE t.data_czas >= o.od AND t.data_czas < o.do_
      AND t.id_czlonka NOT IN (SELECT id_czlonka FROM konta_techniczne)
),
zwroty_transakcji AS (
    SELECT id_transakcji, sum(wartosc_netto) AS zwrot, min(data_zgloszenia) AS data_zwrotu
    FROM zwroty
    WHERE data_zgloszenia <= CAST($t0 AS DATE) AND id_transakcji IS NOT NULL
    GROUP BY id_transakcji
)"""

ZAPYTANIE_CZLONKOWIE = f"""
-- Zakupy członków w oknie: jeden wiersz na członka (podstawa AOV, marży, udziału online, zwrotów i promocji).
-- Sumy zaokrąglamy do groszy, bo kolejność sumowania w DuckDB zmienia ostatnie cyfry i wyniki na granicy zaokrąglenia.
WITH {OKNO}
SELECT t.id_czlonka,
       count(*) AS transakcje,
       round(sum(t.wartosc_netto), 2) AS sprzedaz_netto,
       round(sum(t.marza_pln), 2) AS marza,
       round(coalesce(sum(t.wartosc_netto) FILTER (WHERE t.kanal = 'e-sklep'), 0), 2) AS esklep_netto,
       count(*) FILTER (WHERE t.kod_promocji IS NOT NULL) AS z_kodem,
       round(coalesce(sum(z.zwrot), 0), 2) AS zwroty_netto
FROM transakcje t
LEFT JOIN zwroty_transakcji z USING (id_transakcji)
GROUP BY t.id_czlonka
"""

ZAPYTANIE_KATEGORIE = f"""
-- Wartość netto pozycji członka w oknie według kategorii (kategoria z dnia sprzedaży).
WITH {OKNO}
SELECT t.id_czlonka, p.kategoria, round(sum(p.wartosc_netto), 2) AS wartosc
FROM transakcje t
JOIN sprzedaz_pozycje p USING (id_transakcji)
GROUP BY ALL
"""

ZAPYTANIE_KONTA = """
-- Cechy kont: kartoteka Club i konto e-sklepu (stan na dzień eksportu), operacje punktowe z okna, urządzenia, etykiety.
WITH okno AS (
    SELECT CAST($t0 AS DATE) + INTERVAL 1 DAY - INTERVAL 24 MONTH AS od, CAST($t0 AS DATE) + INTERVAL 1 DAY AS do_
),
punkty AS (
    SELECT id_czlonka,
           count(*) FILTER (WHERE typ = 'polecenie') AS polecenia,
           count(*) FILTER (WHERE typ = 'opinia') AS opinie,
           count(*) FILTER (WHERE typ = 'korekta') AS korekty,
           count(*) FILTER (WHERE typ = 'wymiana') AS wymiany
    FROM club_punkty_operacje, okno
    WHERE data_czas >= okno.od AND data_czas < okno.do_
    GROUP BY id_czlonka
),
czlonek_urzadzenie AS (
    SELECT DISTINCT k.id_czlonka, z.id_urzadzenia
    FROM esklep_zamowienia z JOIN esklep_konta k USING (id_konta)
    WHERE k.id_czlonka IS NOT NULL AND z.id_urzadzenia IS NOT NULL AND z.data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_czlonka, id_urzadzenia FROM club_punkty_operacje
    WHERE id_urzadzenia IS NOT NULL AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_czlonka, id_urzadzenia FROM ryzyko_zdarzenia
    WHERE id_urzadzenia IS NOT NULL AND id_czlonka IS NOT NULL
),
konto_urzadzenie AS (
    SELECT DISTINCT id_konta, id_urzadzenia FROM esklep_zamowienia
    WHERE id_urzadzenia IS NOT NULL AND data_czas < CAST($t0 AS DATE) + INTERVAL 1 DAY
    UNION
    SELECT DISTINCT id_konta, id_urzadzenia FROM ryzyko_zdarzenia
    WHERE id_urzadzenia IS NOT NULL AND id_konta IS NOT NULL
),
czlonkow_na_urzadzeniu AS (
    SELECT id_urzadzenia, count(DISTINCT id_czlonka) AS czlonkowie FROM czlonek_urzadzenie GROUP BY id_urzadzenia
),
kont_na_urzadzeniu AS (
    SELECT id_urzadzenia, count(DISTINCT id_konta) AS konta FROM konto_urzadzenie GROUP BY id_urzadzenia
),
urzadzenia AS (
    SELECT cu.id_czlonka,
           count(*) AS urzadzenia,
           max(n.czlonkowie) AS max_czlonkow_na_urzadzeniu,
           max(coalesce(k.konta, 0)) AS max_kont_na_urzadzeniu
    FROM czlonek_urzadzenie cu
    JOIN czlonkow_na_urzadzeniu n USING (id_urzadzenia)
    LEFT JOIN kont_na_urzadzeniu k USING (id_urzadzenia)
    GROUP BY cu.id_czlonka
),
etykiety AS (
    SELECT z.id_czlonka, count(*) AS etykiety
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia z USING (id_zdarzenia)
    WHERE z.id_czlonka IS NOT NULL
    GROUP BY z.id_czlonka
)
SELECT c.id_czlonka, c.kanal_pozyskania, c.typ_karty, c.status AS status_czlonka,
       c.id_konta_esklep IS NOT NULL AS ma_konto_esklep,
       k.status AS status_konta_esklep,
       coalesce(k.email_jednorazowy, false) AS email_jednorazowy,
       coalesce(p.polecenia, 0) AS polecenia, coalesce(p.opinie, 0) AS opinie,
       coalesce(p.korekty, 0) AS korekty, coalesce(p.wymiany, 0) AS wymiany,
       coalesce(u.urzadzenia, 0) AS urzadzenia,
       coalesce(u.max_czlonkow_na_urzadzeniu, 0) AS max_czlonkow_na_urzadzeniu,
       coalesce(u.max_kont_na_urzadzeniu, 0) AS max_kont_na_urzadzeniu,
       coalesce(e.etykiety, 0) AS etykiety
FROM club_czlonkowie c
LEFT JOIN esklep_konta k ON k.id_konta = c.id_konta_esklep
LEFT JOIN punkty p ON p.id_czlonka = c.id_czlonka
LEFT JOIN urzadzenia u ON u.id_czlonka = c.id_czlonka
LEFT JOIN etykiety e ON e.id_czlonka = c.id_czlonka
WHERE c.id_czlonka IN (SELECT id_czlonka FROM wybrani)
"""

ZAPYTANIE_HISTORIA = f"""
-- Historia zakupów medoidów: transakcje z okna z kategoriami pozycji i zwrotami zgłoszonymi do t0.
WITH {OKNO},
pozycje AS (
    SELECT p.id_transakcji,
           string_agg(p.kategoria || ' ' || printf('%.2f', p.wartosc), '; ' ORDER BY p.wartosc DESC) AS kategorie
    FROM (
        SELECT id_transakcji, kategoria, sum(wartosc_netto) AS wartosc
        FROM sprzedaz_pozycje
        WHERE id_transakcji IN (
            SELECT id_transakcji FROM transakcje WHERE id_czlonka IN (SELECT id_czlonka FROM medoidy)
        )
        GROUP BY ALL
    ) p
    GROUP BY p.id_transakcji
)
SELECT t.id_czlonka, t.data_czas, t.kanal, t.id_salonu, t.wartosc_netto, t.marza_pln, t.kod_promocji, t.rabat_pct,
       ps.kategorie, z.zwrot, z.data_zwrotu
FROM transakcje t
JOIN pozycje ps USING (id_transakcji)
LEFT JOIN zwroty_transakcji z USING (id_transakcji)
WHERE t.id_czlonka IN (SELECT id_czlonka FROM medoidy)
ORDER BY t.id_czlonka, t.data_czas
"""


# --------------------------------------------------------------------------------------------------------------------
# Miary segmentów
# --------------------------------------------------------------------------------------------------------------------


def miary_segmentu(t: pd.DataFrame) -> dict:
    """Miary z sum członków segmentu (kolumny z `ZAPYTANIE_CZLONKOWIE` i kartoteki)."""
    s = t[["transakcje", "sprzedaz_netto", "marza", "esklep_netto", "z_kodem", "zwroty_netto"]].sum()
    return {
        "czlonkowie": len(t),
        "aov_netto": float(s["sprzedaz_netto"] / s["transakcje"]),
        "aov_mediana_czlonka": float((t["sprzedaz_netto"] / t["transakcje"]).median()),
        "marza_pct": float(100 * s["marza"] / s["sprzedaz_netto"]),
        "marza_na_czlonka": float(s["marza"] / len(t)),
        "sprzedaz_na_czlonka": float(s["sprzedaz_netto"] / len(t)),
        "online_pct": float(100 * s["esklep_netto"] / s["sprzedaz_netto"]),
        "zwroty_pct": float(100 * s["zwroty_netto"] / s["sprzedaz_netto"]),
        "promocje_pct": float(100 * s["z_kodem"] / s["transakcje"]),
        "transakcje_na_czlonka": float(s["transakcje"] / len(t)),
        "wykonawca_pct": float(100 * (t["typ_karty"] == "wykonawca").mean()),
        "pozyskany_online_pct": float(
            100 * t["kanal_pozyskania"].isin(["e-sklep", "kampania_social", "aplikacja"]).mean()
        ),
        "kanaly_pct": {k: float(100 * (t["kanal_pozyskania"] == k).mean()) for k in KANALY},
        "r_mediana": float(t["r_dni"].median()),
        "f_mediana": float(t["f_transakcje"].median()),
        "m_mediana": float(t["m_netto_pln"].median()),
    }


def kategorie_segmentu(t: pd.DataFrame) -> list[tuple[str, float]]:
    wartosci = t[[f"kat_{k}" for k in KATEGORIE]].sum()
    udzialy = 100 * wartosci / wartosci.sum()
    return [(k.removeprefix("kat_"), float(v)) for k, v in udzialy.sort_values(ascending=False).items()]


def miary_z_cech(t: pd.DataFrame) -> dict:
    """Te same miary z kolumn `cechy_segmentacji` (druga droga do sprawdzianu 1)."""
    sprzedaz = t["sprzedaz_netto_pln"].sum()
    return {
        "aov_netto": float(sprzedaz / t["f_transakcje"].sum()),
        "online_pct": float(100 * (t["udzial_esklepu"] * t["sprzedaz_netto_pln"]).sum() / sprzedaz),
        "zwroty_pct": float(100 * t["zwroty_netto_pln"].sum() / sprzedaz),
        "promocje_pct": float(
            100 * (t["udzial_transakcji_z_promocja"] * t["f_transakcje"]).sum() / t["f_transakcje"].sum()
        ),
    }


def rozpietosci(t: pd.DataFrame, etykiety: np.ndarray) -> dict[str, float]:
    """Rozpiętość (maks. minus min.) miar między segmentami; `etykiety` to numery segmentów (bez szumu)."""
    numery, idx = np.unique(etykiety, return_inverse=True)

    def suma(kolumna):
        return np.bincount(idx, weights=t[kolumna].to_numpy(dtype=float), minlength=len(numery))

    licz = np.bincount(idx, minlength=len(numery))
    netto, trans = suma("sprzedaz_netto"), suma("transakcje")
    miary = {
        "aov_netto": netto / trans,
        "marza_pct": 100 * suma("marza") / netto,
        "online_pct": 100 * suma("esklep_netto") / netto,
        "zwroty_pct": 100 * suma("zwroty_netto") / netto,
        "promocje_pct": 100 * suma("z_kodem") / trans,
        "pozyskany_online_pct": 100 * suma("_pozyskany_online") / licz,
        "wykonawca_pct": 100 * suma("_wykonawca") / licz,
    }
    return {k: float(v.max() - v.min()) for k, v in miary.items()}


# --------------------------------------------------------------------------------------------------------------------
# Medoidy
# --------------------------------------------------------------------------------------------------------------------


def medoidy(x: np.ndarray, ile: int = MEDOIDY, blok: int = 256) -> tuple[np.ndarray, np.ndarray]:
    """Numery wierszy `ile` członków o najmniejszej sumie odległości do wszystkich (i te sumy)."""
    kwadraty = (x**2).sum(axis=1)
    sumy = np.empty(len(x))
    for i in range(0, len(x), blok):
        d2 = kwadraty[i : i + blok, None] + kwadraty[None, :] - 2 * x[i : i + blok] @ x.T
        sumy[i : i + blok] = np.sqrt(np.clip(d2, 0, None)).sum(axis=1)
    kolejnosc = np.argsort(sumy, kind="stable")[:ile]
    return kolejnosc, sumy[kolejnosc]


def cechy_w_iqr(medoid: pd.Series, segment: pd.DataFrame) -> int:
    p25, p75 = segment[list(CECHY_GRUPOWANIA)].quantile(0.25), segment[list(CECHY_GRUPOWANIA)].quantile(0.75)
    wartosci = medoid[list(CECHY_GRUPOWANIA)]
    return int(((wartosci >= p25 - 1e-12) & (wartosci <= p75 + 1e-12)).sum())


# --------------------------------------------------------------------------------------------------------------------
# Szum: cechy kont
# --------------------------------------------------------------------------------------------------------------------


CECHY_KONT = {
    "status_czlonka_nieaktywny": "status członka Club inny niż `aktywny`",
    "ma_konto_esklep": "ma konto e-sklepu",
    "konto_esklep_nieaktywne": "konto e-sklepu inne niż `aktywne`",
    "email_jednorazowy": "e-mail jednorazowy na koncie e-sklepu",
    "urzadzenie_wspoldzielone": "urządzenie współdzielone (co najmniej 2 członków albo 2 konta e-sklepu)",
    "polecenie": "co najmniej jedno polecenie w oknie",
    "opinia": "co najmniej jedna opinia w oknie",
    "korekta": "co najmniej jedna korekta punktów w oknie",
    "wymiana": "co najmniej jedna wymiana punktów w oknie",
    "etykieta_naduzycia": "potwierdzona etykieta nadużycia",
}


def cechy_kont(t: pd.DataFrame) -> pd.DataFrame:
    k = pd.DataFrame(index=t.index)
    k["status_czlonka_nieaktywny"] = t["status_czlonka"] != "aktywny"
    k["ma_konto_esklep"] = t["ma_konto_esklep"].astype(bool)
    k["konto_esklep_nieaktywne"] = t["status_konta_esklep"].notna() & (t["status_konta_esklep"] != "aktywne")
    k["email_jednorazowy"] = t["email_jednorazowy"].astype(bool)
    k["urzadzenie_wspoldzielone"] = (t["max_czlonkow_na_urzadzeniu"] >= 2) | (t["max_kont_na_urzadzeniu"] >= 2)
    for typ, kolumna in (
        ("polecenie", "polecenia"),
        ("opinia", "opinie"),
        ("korekta", "korekty"),
        ("wymiana", "wymiany"),
    ):
        k[typ] = t[kolumna] > 0
    k["etykieta_naduzycia"] = t["etykiety"] > 0
    k["sygnal_ryzyka"] = (
        k["status_czlonka_nieaktywny"]
        | k["konto_esklep_nieaktywne"]
        | k["urzadzenie_wspoldzielone"]
        | k["etykieta_naduzycia"]
    )
    return k


def losowe_grupy(k: pd.DataFrame, szum: np.ndarray, ile: int = LOSOWANIA_SZUMU) -> dict:
    """Odsetki cech kont w szumie wobec losowych grup tej samej wielkości spośród członków z segmentem."""
    pula = k[~szum].to_numpy(dtype=float)
    rng = np.random.default_rng(0)
    n = int(szum.sum())
    losowe = np.array([pula[rng.choice(len(pula), size=n, replace=False)].mean(axis=0) for _ in range(ile)]) * 100
    wynik = {}
    for j, kolumna in enumerate(k.columns):
        w_szumie = float(100 * k.loc[szum, kolumna].mean())
        p_lo, p_hi = np.percentile(losowe[:, j], [0.5, 99.5])
        wynik[kolumna] = {
            "szum_pct": w_szumie,
            "z_segmentem_pct": float(100 * k.loc[~szum, kolumna].mean()),
            "losowe_p0_5": float(p_lo),
            "losowe_p99_5": float(p_hi),
            "obalil": bool(p_lo <= w_szumie <= p_hi),
        }
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Główny przebieg
# --------------------------------------------------------------------------------------------------------------------


def wczytaj(con) -> tuple[pd.DataFrame, v4.Model]:
    cechy = wczytaj_cechy(con, T0)
    model = v4.Model.wczytaj()
    segment = model.segmenty_uczace().reindex(cechy.index)
    opis = json.loads(v4.OPIS_ARTEFAKTOW.read_text(encoding="utf-8"))
    if hashlib.sha256(segment.to_numpy(dtype="int64").tobytes()).hexdigest() != opis["etykiety_sha256"]:
        raise ValueError("Zapisany model v2_hdbscan daje inne segmenty niż w artefakty.json.")
    con.register("wybrani", pd.DataFrame({"id_czlonka": cechy.index}))
    zakupy = con.execute(ZAPYTANIE_CZLONKOWIE, {"t0": T0}).df().set_index("id_czlonka")
    kategorie = con.execute(ZAPYTANIE_KATEGORIE, {"t0": T0}).df()
    kategorie = kategorie.pivot_table(index="id_czlonka", columns="kategoria", values="wartosc", fill_value=0.0)
    kategorie = kategorie.reindex(columns=list(KATEGORIE), fill_value=0.0).add_prefix("kat_")
    konta = con.execute(ZAPYTANIE_KONTA, {"t0": T0}).df().set_index("id_czlonka")
    t = cechy.join(zakupy).join(kategorie).join(konta[[c for c in konta.columns if c not in cechy.columns]])
    t["segment"] = segment
    if t[["transakcje", "segment", "kanal_pozyskania"]].isna().any().any():
        raise ValueError("Brak zakupów, segmentu albo kartoteki dla części członków.")
    t["_pozyskany_online"] = t["kanal_pozyskania"].isin(["e-sklep", "kampania_social", "aplikacja"]).astype(float)
    t["_wykonawca"] = (t["typ_karty"] == "wykonawca").astype(float)
    return t, model


def kolejnosc_segmentow(t: pd.DataFrame) -> list[int]:
    rozmiary = t.loc[t["segment"] != SEGMENT_POZA, "segment"].value_counts()
    return [int(s) for s in rozmiary.index] + [SEGMENT_POZA]


def main() -> None:
    con = polacz()
    try:
        t, model = wczytaj(con)
        kolejnosc = kolejnosc_segmentow(t)
        x = model.skaler.transform(t[list(CECHY_GRUPOWANIA)].to_numpy(dtype=float))

        segmenty, med_ids = {}, []
        for s in kolejnosc:
            maska = (t["segment"] == s).to_numpy()
            grupa = t[maska]
            wpis = {
                "miary": miary_segmentu(grupa),
                "kategorie": kategorie_segmentu(grupa),
                "z_cech": miary_z_cech(grupa),
            }
            if s != SEGMENT_POZA:
                numery, sumy = medoidy(x[maska])
                wpis["medoidy"] = []
                for numer, suma in zip(numery, sumy):
                    czlonek = grupa.iloc[numer]
                    wpis["medoidy"].append(
                        {
                            "id_czlonka": czlonek.name,
                            "srednia_odleglosc": float(suma / len(grupa)),
                            "cechy_w_iqr": cechy_w_iqr(czlonek, grupa),
                            "r_dni": int(czlonek["r_dni"]),
                            "f_transakcje": int(czlonek["f_transakcje"]),
                            "m_netto_pln": float(czlonek["m_netto_pln"]),
                            "aov_netto": float(czlonek["sprzedaz_netto"] / czlonek["transakcje"]),
                            "marza_pct": float(100 * czlonek["marza"] / czlonek["sprzedaz_netto"]),
                            "online_pct": float(100 * czlonek["udzial_esklepu"]),
                            "zwroty_pct": float(100 * czlonek["stopa_zwrotow"]),
                            "promocje_pct": float(100 * czlonek["udzial_transakcji_z_promocja"]),
                            "kanal_pozyskania": czlonek["kanal_pozyskania"],
                            "typ_karty": czlonek["typ_karty"],
                        }
                    )
                    med_ids.append(czlonek.name)
            segmenty[str(s)] = wpis
        wszyscy = t[t["segment"] != SEGMENT_POZA]
        odniesienie = {"miary": miary_segmentu(wszyscy), "kategorie": kategorie_segmentu(wszyscy)}

        con.register("medoidy", pd.DataFrame({"id_czlonka": med_ids}))
        historia = con.execute(ZAPYTANIE_HISTORIA, {"t0": T0}).df()
    finally:
        con.close()

    # Sprawdzian 1: dwie drogi liczenia miar.
    roznice = []
    for s, wpis in segmenty.items():
        for miara, wartosc in wpis["z_cech"].items():
            roznice.append(abs(wartosc - wpis["miary"][miara]))
    s1 = {"najwieksza_roznica": float(max(roznice)), "obalil": max(roznice) > 0.01}

    # Sprawdzian 2: rozpiętość miar między segmentami wobec losowo przemieszanych segmentów.
    z_seg = t[t["segment"] != SEGMENT_POZA]
    etykiety = z_seg["segment"].to_numpy()
    obserwowane = rozpietosci(z_seg, etykiety)
    rng = np.random.default_rng(0)
    losowe = [rozpietosci(z_seg, rng.permutation(etykiety)) for _ in range(PERMUTACJE_SEGMENTOW)]
    s2 = {
        m: {"rozpietosc": v, "losowa_max": max(r[m] for r in losowe), "obalil": v <= max(r[m] for r in losowe)}
        for m, v in obserwowane.items()
    }

    # Sprawdzian 3: medoidy w rozstępie międzykwartylowym.
    w_iqr = [m["cechy_w_iqr"] for w in segmenty.values() for m in w.get("medoidy", [])]
    s3 = {"min": min(w_iqr), "mediana": float(np.median(w_iqr)), "obalil": min(w_iqr) < MIN_CECH_W_IQR}

    # Szum: cechy kont, sprawdziany 4 i 5.
    k = cechy_kont(t)
    szum = (t["segment"] == SEGMENT_POZA).to_numpy()
    s4 = losowe_grupy(k, szum)
    s5 = {
        "szum_pct": s4["sygnal_ryzyka"]["szum_pct"],
        "z_segmentem_pct": s4["sygnal_ryzyka"]["z_segmentem_pct"],
        "iloraz": s4["sygnal_ryzyka"]["szum_pct"] / s4["sygnal_ryzyka"]["z_segmentem_pct"],
    }
    s5["obalil"] = s5["iloraz"] < 2
    kont_w_segmentach = {
        str(s): {c: float(100 * k.loc[(t["segment"] == s).to_numpy(), c].mean()) for c in k.columns} for s in kolejnosc
    }
    szum_t = t[szum]
    opis_szumu = {
        "czlonkowie": int(szum.sum()),
        "liczby_cech_kont": {c: int(k.loc[szum, c].sum()) for c in k.columns},
        "kont_w_segmentach_pct": kont_w_segmentach,
        "srednio_operacji_szum": {c: float(szum_t[c].mean()) for c in ("polecenia", "opinie", "korekty", "wymiany")},
        "srednio_operacji_z_segmentem": {
            c: float(t.loc[~szum, c].mean()) for c in ("polecenia", "opinie", "korekty", "wymiany")
        },
        "max_czlonkow_na_urzadzeniu_szum": int(szum_t["max_czlonkow_na_urzadzeniu"].max()),
        "wzorce_zakupow_pct": wzorce(t, szum),
        "typy_kont_pct": typy_kont(t, szum),
        "krzyzowka_zwrot_premium": krzyzowka(t, szum),
    }

    wynik = {
        "t0": str(T0),
        "czlonkowie": len(t),
        "kolejnosc": kolejnosc,
        "segmenty": segmenty,
        "wszyscy_z_segmentem": odniesienie,
        "szum": opis_szumu,
        "sprawdziany": {
            "1_dwie_drogi": s1,
            "2_rozpietosc": s2,
            "3_medoidy_w_iqr": s3,
            "4_szum_cechy_kont": s4,
            "5_sygnal_ryzyka": s5,
        },
        "historia_medoidow": json.loads(historia.to_json(orient="records", date_format="iso", double_precision=6)),
    }
    WYNIKI.write_text(json.dumps(wynik, ensure_ascii=False, indent=2, default=_json) + "\n", encoding="utf-8")
    from api.ai.segmentacja.evals.tabele_profile import zapisz_tabele

    zapisz_tabele(wynik, TABELE)
    print(json.dumps({k: v.get("obalil") for k, v in wynik["sprawdziany"].items() if isinstance(v, dict)}, default=str))


def wzorce(t: pd.DataFrame, szum: np.ndarray) -> dict:
    """Proste wzorce zakupów w szumie i wśród członków z segmentem (opis, nie sprawdzian)."""
    w = pd.DataFrame(index=t.index)
    w["jeden_zakup"] = t["f_transakcje"] == 1
    w["tylko_esklep"] = t["udzial_esklepu"] == 1.0
    w["tylko_salon"] = t["udzial_esklepu"] == 0.0
    w["czesciowy_zwrot"] = (t["stopa_zwrotow"] > 0) & (t["stopa_zwrotow"] < 1)
    w["calkowity_zwrot"] = t["stopa_zwrotow"] == 1.0
    w["premium_ponad_polowa"] = t["udzial_plytki_premium"] > 0.5
    w["kody_czesciowo"] = (t["udzial_transakcji_z_promocja"] > 0) & (t["udzial_transakcji_z_promocja"] < 1)
    return {
        c: {"szum": float(100 * w.loc[szum, c].mean()), "z_segmentem": float(100 * w.loc[~szum, c].mean())} for c in w
    }


def typy_kont(t: pd.DataFrame, szum: np.ndarray) -> dict:
    """Rozkład statusu członka, statusu konta e-sklepu i typu karty w szumie i wśród członków z segmentem, %."""
    konto = t["status_konta_esklep"].fillna("brak konta e-sklepu")
    wynik = {}
    for nazwa, kolumna in (
        ("status_czlonka", t["status_czlonka"]),
        ("status_konta_esklep", konto),
        ("typ_karty", t["typ_karty"]),
    ):
        wynik[nazwa] = {
            str(w): {
                "szum": float(100 * (kolumna[szum] == w).mean()),
                "szum_liczba": int((kolumna[szum] == w).sum()),
                "z_segmentem": float(100 * (kolumna[~szum] == w).mean()),
            }
            for w in sorted(kolumna.unique())
        }
    return wynik


def krzyzowka(t: pd.DataFrame, szum: np.ndarray) -> list[dict]:
    """Członkowie według dwóch wzorców najczęstszych w szumie: część wartości zwrócona i premium ponad połowę."""
    zwrot = (t["stopa_zwrotow"] > 0) & (t["stopa_zwrotow"] < 1)
    premium = t["udzial_plytki_premium"] > 0.5
    wynik = []
    for z in (True, False):
        for pr in (True, False):
            maska = ((zwrot == z) & (premium == pr)).to_numpy()
            wynik.append(
                {
                    "czesciowy_zwrot": z,
                    "premium_ponad_polowa": pr,
                    "szum_liczba": int((maska & szum).sum()),
                    "szum_pct": float(100 * maska[szum].mean()),
                    "z_segmentem_pct": float(100 * maska[~szum].mean()),
                }
            )
    return wynik


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return str(o)
    if o is pd.NaT or (isinstance(o, float) and np.isnan(o)):
        return None
    raise TypeError(type(o))


if __name__ == "__main__":
    main()
