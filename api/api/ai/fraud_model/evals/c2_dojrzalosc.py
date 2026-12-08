"""C2: opóźnienie etykiet, krzywe dojrzałości i szacunek prawdziwej stopy nadużyć (raport `docs/c2_dojrzalosc.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_dojrzalosc

Skrypt czyta bazę tylko do odczytu, zapisuje wyniki do `wyniki_c2_dojrzalosc.json` obok tego pliku, rysuje
`docs/img/c2_krzywe_dojrzalosci.svg` i `docs/img/c2_stopa_szacowana.svg` i wypisuje tabele Markdown do raportu.

Pojęcia (wszystkie dni liczone od lokalnego dnia zdarzenia, Europe/Warsaw, jak w `docs/c2_dane.md`, tabela 4):

- Opóźnienie etykiety = `data_etykiety` minus lokalny dzień zdarzenia, w dniach.
- Odcięcie = dzień, na który patrzymy. Dziś to eksport, 2026-09-30. W sprawdzianie wstecz udajemy, że jest
  wcześniejszy dzień, i bierzemy tylko etykiety z `data_etykiety` nie późniejszą niż odcięcie.
- Kohorty bazowe = zdarzenia z 365 dni kończących się 183 dni przed odcięciem (dla eksportu: 2025-04-01 - 2026-03-31).
  Każde z nich miało co najmniej 183 dni na etykietę, więc ich etykiety uznajemy za kompletne (sprawdzian S3).
- Krzywa dojrzałości F_typ(d) = odsetek etykiet kohort bazowych danego typu, które przyszły w ciągu d dni (d = 0-183).
- Kompletność miesiąca π(miesiąc, typ) = średnia F_typ(odcięcie - dzień zdarzenia) ważona liczbą zdarzeń tego typu
  w każdym dniu miesiąca, czyli oczekiwana część nadużyć miesiąca, których etykieta zdążyła dojść do odcięcia. Zdarzenia
  typu: `blik`, `karta`, `raty` to zamówienia z tą metodą płatności, `zwrot` to zwroty, `punkty` to operacje punktowe.
- Szacunek liczby nadużyć (próg zapisany przed obliczeniami):
  - gdy π ≥ 0,5: etykiety obserwowane / π („z etykiet miesiąca”, metoda chain-ladder z ubezpieczeń);
  - gdy π < 0,5: etykiety obserwowane + (1 - π) × stopa typu z ostatnich 90 dni kohort bazowych × zdarzenia typu
    („z założenia”, metoda Bornhuettera-Fergusona): brakującą część bierzemy z dojrzałego okresu, bo etykiety miesiąca
    mówią o niej za mało. Ta część jest wykazana osobno i nie może służyć do wniosku, że nadużyć było mniej albo więcej.
  - Typ, który w kohortach bazowych ma mniej niż 30 etykiet, nie dostaje krzywej („nie policzono”).
- Szacowana stopa = suma szacunków pięciu typów / wszystkie zdarzenia miesiąca (ten sam mianownik co w tabeli 14a
  `docs/c2_dane.md`).
- Przedział 90%: 2 000 losowań (ziarno 0). W każdym losowaniu krzywa z próby bootstrapowej etykiet bazowych, brakujące
  etykiety z rozkładu ujemnego dwumianowego (N obserwowanych + 0,5, π) albo, dla części „z założenia”, z rozkładu
  Poissona ze stopą typu losowaną z rozkładu gamma (K + 0,5). Granice to 5. percentyl zaokrąglony w dół i 95. w górę
  do wyniku któregoś losowania (liczby całkowite). Przedział dotyczy liczby nadużyć, które naprawdę zdarzyły
  się w miesiącu (a nie stopy „w długim okresie”).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Progi S1-S5 zapisałem przed uruchomieniem tego skryptu. S1 to
sprawdzian zaproponowany w `docs/c2_dane.md` (pytanie P1) przed obecną analizą. Znałem wtedy już tabele 4, 14a i 15
z `docs/c2_dane.md` (rozkład opóźnień i miesięczne liczby etykiet), więc S3 i S5b są słabsze niż progi ustalone przed
spojrzeniem na dane.

- S0. Każda etykieta należy do zdarzenia ze swojej grupy (blik, karta, raty: zamówienie z tą metodą; zwrot: zwrot;
  punkty: operacja punktowa), więc kompletność można ważyć zdarzeniami tej grupy. Próg: choć jedna etykieta spoza grupy.
- S1 (P1 z `docs/c2_dane.md`). Spadek obserwowanej stopy na końcu okresu to skutek opóźnienia etykiet. Sprawdzian:
  stan etykiet na 2025-12-31 i obserwowana stopa (wszystkie zdarzenia) za 2025-12 wobec średniej z 2025-06 - 2025-11,
  liczonych tak samo na ten dzień. Próg: stopa 2025-12 co najmniej 90% tej średniej (brak spadku) → obalił
  wyjaśnienie „to opóźnienie”. Dla porównania te same liczby dla odcięć 2025-09-30, 2026-03-31 i eksportu.
- S2. Korekta odtwarza liczbę nadużyć, którą znamy dziś. Sprawdzian wstecz: odcięcia 2025-09-30, 2025-12-31,
  2026-03-31; krzywe, stopy „z założenia” i etykiety tylko ze stanu na odcięcie; szacunek dla 9 miesięcy kończących się
  odcięciem; prawda = etykiety tych samych zdarzeń znane w dniu eksportu (wszystkie te miesiące mają co najmniej 183 dni
  do eksportu, S3). Liczymy tylko typy, które na dane odcięcie mają krzywą. Progi:
  - S2a: w którymkolwiek odcięciu suma szacunku z 3 ostatnich miesięcy różni się od prawdy o więcej niż 20% → obalił;
  - S2b: prawda poza przedziałem 90% w więcej niż 6 z 27 miesięcy (9 miesięcy × 3 odcięcia) → obalił;
  - S2c (linia bazowa „bez korekty”): w którymkolwiek odcięciu błąd szacunku 3 ostatnich miesięcy nie jest mniejszy niż
    błąd samych etykiet obserwowanych → obalił. Drugą linię bazową („sama stopa z założenia”, bez etykiet miesiąca)
    tylko raportujemy.
- S3. Po 183 dniach etykiety już prawie nie przychodzą. Sprawdzian: etykiety zdarzeń z dni do 2025-09-30 (co najmniej
  365 dni do eksportu). Próg: w którymkolwiek typie co najmniej 1% z nich przyszło po ponad 183 dniach.
- S4. Krzywa dojrzałości jest stała w czasie. Sprawdzian: opóźnienia (do 183 dni) kohort 2024-04-01 - 2025-03-31
  wobec kohort bazowych 2025-04-01 - 2026-03-31, test Kołmogorowa-Smirnowa dla dwóch prób. Próg: p < 0,01 w danym
  typie → obalił dla tego typu. `punkty` nie mają etykiet przed 2025-05 → niesprawdzony.
- S5. W lipcu - wrześniu 2026 nadużyć nie było naprawdę mniej (niezależnie od korekty). Dwa sprawdziany:
  - S5a: odsetek odrzuconych przez analityków wśród przejrzanych zdarzeń z kolejki (decyzja zapada w 24 h, bez
    opóźnienia etykiet). Próg: w 2026-07, 2026-08 albo 2026-09 mniej niż 70% średniej z 2026-01 - 2026-06 → obalił.
  - S5b: typy z krótkim opóźnieniem (blik, najwięcej 30 dni; zwrot, najwięcej 21 dni) mają w lipcu i sierpniu 2026
    kompletne etykiety. Próg: stopa któregoś z nich w 2026-07 albo 2026-08 mniej niż 70% jego średniej
    z 2026-01 - 2026-06 → obalił.
"""

import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402
from scipy.stats import ks_2samp  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.ai.fraud_model.evals.c2_dane import _na_json, _werdykt, tabela_md  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_dojrzalosc.json"
SCIEZKA_KRZYWYCH = KATALOG_GLOWNY / "docs" / "img" / "c2_krzywe_dojrzalosci.svg"
SCIEZKA_STOPY = KATALOG_GLOWNY / "docs" / "img" / "c2_stopa_szacowana.svg"

EKSPORT = date(2026, 9, 30)
HORYZONT = 183
DNI_BAZY = 365
DNI_PRIORU = 90
MIESIECY = 9
PROG_KOMPLETNOSCI = 0.5
MIN_ETYKIET_BAZY = 30
ODCIECIA_WSTECZ = (date(2025, 9, 30), date(2025, 12, 31), date(2026, 3, 31))
ZIARNO, LOSOWANIA = 0, 2_000
TYPY = ("blik", "karta", "punkty", "raty", "zwrot")
PUNKTY_KRZYWEJ = (7, 14, 21, 30, 45, 60, 90, 120, 150, 183)

LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"
GRUPA = """CASE WHEN r.typ_zdarzenia = 'zamowienie' AND r.metoda_platnosci IN ('blik', 'karta', 'raty')
                 THEN r.metoda_platnosci
            WHEN r.typ_zdarzenia IN ('zwrot', 'punkty') THEN r.typ_zdarzenia END"""

ZAPYTANIA: dict[str, str] = {
    # Jedna etykieta = jeden wiersz: typ, lokalny dzień zdarzenia, dzień etykiety, opóźnienie i grupa zdarzenia.
    "etykiety": f"""
SELECT e.id_zdarzenia, e.typ_naduzycia, {LOKALNY}::DATE AS dzien, e.data_etykiety,
       datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni,
       {GRUPA} AS grupa_zdarzenia
FROM ryzyko_etykiety e
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
ORDER BY dzien, e.id_zdarzenia
""",
    # Liczba zdarzeń w każdym lokalnym dniu i grupie; grupa NULL = zamówienia za pobraniem i przelewem.
    "ekspozycja": f"""
SELECT {LOKALNY}::DATE AS dzien, {GRUPA} AS grupa, count(*) AS zdarzenia
FROM ryzyko_zdarzenia r
GROUP BY ALL
ORDER BY ALL
""",
    # Tabela 2: rozkład opóźnień wszystkich etykiet, które dotarły do eksportu (jak tabela 4 w docs/c2_dane.md).
    "2_opoznienia_wszystkie": f"""
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
""",
    # Tabela 2: to samo tylko dla kohort bazowych (zdarzenia 2025-04-01 - 2026-03-31, każde z ≥ 183 dniami do eksportu).
    "2_opoznienia_baza": f"""
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
    WHERE {LOKALNY}::DATE BETWEEN DATE '2025-04-01' AND DATE '2026-03-31'
)
SELECT coalesce(typ_naduzycia, 'razem') AS typ_naduzycia,
       count(*) AS etykiety,
       min(dni) AS dni_min,
       quantile_disc(dni, 0.5) AS dni_mediana,
       quantile_disc(dni, 0.9) AS dni_p90,
       max(dni) AS dni_max,
       round(avg(dni), 1) AS dni_srednio
FROM e
GROUP BY ROLLUP (typ_naduzycia)
ORDER BY typ_naduzycia = 'razem', typ_naduzycia
""",
    # Sprawdzian S3: etykiety zdarzeń z co najmniej 365 dniami do eksportu, które przyszły po ponad 183 dniach.
    "9_s3_ogon": f"""
WITH e AS (
    SELECT e.typ_naduzycia, datediff('day', {LOKALNY}::DATE, e.data_etykiety) AS dni
    FROM ryzyko_etykiety e JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
    WHERE {LOKALNY}::DATE <= DATE '2025-09-30'
)
SELECT typ_naduzycia,
       count(*) AS etykiety,
       count(*) FILTER (WHERE dni > {HORYZONT}) AS po_183_dniach,
       round(100 * count(*) FILTER (WHERE dni > {HORYZONT}) / count(*), 2) AS po_183_dniach_pct,
       max(dni) AS dni_max
FROM e
GROUP BY 1
ORDER BY 1
""",
    # Sprawdzian S5a: decyzje analityków w miesiącach (bez opóźnienia etykiet).
    "11_s5a_analitycy": f"""
SELECT strftime({LOKALNY}, '%Y-%m') AS miesiac,
       count(*) AS zdarzenia,
       count(*) FILTER (WHERE decyzja_regul = 'kolejka') AS kolejka,
       count(*) FILTER (WHERE przegladniete) AS przejrzane,
       count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') AS odrzucone,
       round(100 * count(*) FILTER (WHERE decyzja_analityka = 'odrzuc')
             / count(*) FILTER (WHERE przegladniete), 2) AS odrzucone_wsrod_przejrzanych_pct,
       round(10000 * count(*) FILTER (WHERE decyzja_analityka = 'odrzuc') / count(*), 2) AS odrzucone_na_10_tys
FROM ryzyko_zdarzenia r
WHERE {LOKALNY} >= TIMESTAMP '2026-01-01'
GROUP BY 1
ORDER BY 1
""",
}


@dataclass(frozen=True)
class Okna:
    """Okna dni dla jednego odcięcia: kohorty bazowe, okres stopy „z założenia” i miesiące szacunku."""

    odciecie: date
    baza_od: date
    baza_do: date
    prior_od: date
    miesiace: tuple[str, ...]


def okna(odciecie: date) -> Okna:
    baza_do = odciecie - timedelta(days=HORYZONT)
    miesiace = []
    rok, mies = odciecie.year, odciecie.month
    for _ in range(MIESIECY):
        miesiace.append(f"{rok:04d}-{mies:02d}")
        rok, mies = (rok, mies - 1) if mies > 1 else (rok - 1, 12)
    return Okna(
        odciecie=odciecie,
        baza_od=baza_do - timedelta(days=DNI_BAZY - 1),
        baza_do=baza_do,
        prior_od=baza_do - timedelta(days=DNI_PRIORU - 1),
        miesiace=tuple(reversed(miesiace)),
    )


def krzywa(dni: np.ndarray, horyzont: int = HORYZONT) -> np.ndarray:
    """F[d] = odsetek opóźnień nie dłuższych niż d dni, dla d = 0 … horyzont."""
    dni = np.sort(np.asarray(dni))
    return np.searchsorted(dni, np.arange(horyzont + 1), side="right") / len(dni)


def kompletnosc(dni_do_odciecia: np.ndarray, zdarzenia: np.ndarray, f: np.ndarray) -> np.ndarray | float:
    """Średnia F(dni do odcięcia) ważona zdarzeniami dnia; `f` jedną krzywą (wektor) albo wiele (macierz B × d)."""
    dni_do_odciecia = np.asarray(dni_do_odciecia)
    zdarzenia = np.asarray(zdarzenia, dtype=float)
    indeks = np.clip(dni_do_odciecia, 0, f.shape[-1] - 1)
    waga = np.where(dni_do_odciecia >= 0, zdarzenia, 0.0)
    return (f[..., indeks] @ waga) / zdarzenia.sum()


def szacunek_punktowy(obserwowane: int, pi: float, stopa_prioru: float, zdarzenia: int) -> tuple[float, str]:
    """Szacunek liczby nadużyć miesiąca i typu: chain-ladder przy π ≥ progu, inaczej Bornhuetter-Ferguson."""
    if pi >= PROG_KOMPLETNOSCI:
        return obserwowane / pi, "z etykiet miesiąca"
    return obserwowane + (1 - pi) * stopa_prioru * zdarzenia, "z założenia"


def _miesiac(dni: pd.Series) -> pd.Series:
    return pd.to_datetime(dni).dt.strftime("%Y-%m")


def szacuj(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame, odciecie: date) -> dict:
    """Szacunek dla 9 miesięcy kończących się odcięciem, tylko z wiedzy dostępnej w dniu odcięcia.

    Zwraca wiersze miesiąc × typ, sumy miesięcy (z przedziałem 90%) i krzywe typów.
    """
    o = okna(odciecie)
    rng = np.random.default_rng(ZIARNO)
    znane = etykiety[etykiety["data_etykiety"] <= odciecie]
    eksp = ekspozycja[ekspozycja["dzien"] <= odciecie].copy()
    eksp["miesiac"] = _miesiac(eksp["dzien"])
    znane = znane.assign(miesiac=_miesiac(znane["dzien"]))
    wiersze, krzywe, losy_miesiecy = [], {}, {m: np.zeros(LOSOWANIA) for m in o.miesiace}
    for typ in TYPY:
        et = znane[znane["typ_naduzycia"] == typ]
        baza = et[(et["dzien"] >= o.baza_od) & (et["dzien"] <= o.baza_do) & (et["dni"] <= HORYZONT)]["dni"].to_numpy()
        ex = eksp[eksp["grupa"] == typ]
        if len(baza) < MIN_ETYKIET_BAZY:
            krzywe[typ] = None
            for m in o.miesiace:
                wiersze.append(
                    {
                        "miesiac": m,
                        "typ": typ,
                        "obserwowane": int((et["miesiac"] == m).sum()),
                        "metoda": "nie policzono",
                    }
                )
            continue
        f = krzywa(baza)
        f_boot = np.stack([krzywa(rng.choice(baza, len(baza))) for _ in range(LOSOWANIA)])
        krzywe[typ] = {"etykiety_bazy": int(len(baza)), "F": f}
        w_priorze = (ex["dzien"] >= o.prior_od) & (ex["dzien"] <= o.baza_do)
        n_prior = int(ex.loc[w_priorze, "zdarzenia"].sum())
        k_prior = int(((et["dzien"] >= o.prior_od) & (et["dzien"] <= o.baza_do)).sum())
        stopa_prioru = k_prior / n_prior
        stopa_boot = rng.gamma(k_prior + 0.5, 1.0, LOSOWANIA) / n_prior
        for m in o.miesiace:
            dni_m = ex[ex["miesiac"] == m]
            n = int(dni_m["zdarzenia"].sum())
            do_odciecia = np.array([(odciecie - d).days for d in dni_m["dzien"]])
            pi = float(kompletnosc(do_odciecia, dni_m["zdarzenia"].to_numpy(), f))
            pi_b = np.clip(kompletnosc(do_odciecia, dni_m["zdarzenia"].to_numpy(), f_boot), 1e-9, 1.0)
            obs = int((et["miesiac"] == m).sum())
            szac, metoda = szacunek_punktowy(obs, pi, stopa_prioru, n)
            if metoda == "z etykiet miesiąca":
                los = obs + rng.negative_binomial(obs + 0.5, pi_b)
            else:
                los = obs + rng.poisson((1 - pi_b) * stopa_boot * n)
            losy_miesiecy[m] += los
            wiersze.append(
                {
                    "miesiac": m,
                    "typ": typ,
                    "zdarzenia_typu": n,
                    "obserwowane": obs,
                    "kompletnosc": round(pi, 4),
                    "metoda": metoda,
                    "stopa_prioru_pct": round(100 * stopa_prioru, 4),
                    "szacunek": round(szac, 2),
                    "sama_stopa_prioru": round(stopa_prioru * n, 2),
                    "przedzial_od": float(np.percentile(los, 5, method="lower")),
                    "przedzial_do": float(np.percentile(los, 95, method="higher")),
                }
            )
    typy = pd.DataFrame(wiersze)
    wszystkie = eksp.groupby("miesiac")["zdarzenia"].sum()
    miesiace = []
    for m in o.miesiace:
        t = typy[typy["miesiac"] == m]
        policzone = t[t["metoda"] != "nie policzono"]
        szac = float(policzone["szacunek"].sum())
        z_zalozenia = policzone[policzone["metoda"] == "z założenia"]
        n = int(wszystkie[m])
        miesiace.append(
            {
                "miesiac": m,
                "zdarzenia": n,
                "obserwowane": int(t["obserwowane"].sum()),
                "obserwowane_policzonych_typow": int(policzone["obserwowane"].sum()),
                "szacunek": round(szac, 1),
                "przedzial_od": float(np.percentile(losy_miesiecy[m], 5, method="lower")),
                "przedzial_do": float(np.percentile(losy_miesiecy[m], 95, method="higher")),
                "sama_stopa_prioru": round(float(policzone["sama_stopa_prioru"].sum()), 1),
                "z_zalozenia": round(float((z_zalozenia["szacunek"] - z_zalozenia["obserwowane"]).sum()), 1),
                "doszlo_pct": round(100 * float(policzone["obserwowane"].sum()) / szac, 1) if szac else None,
                "stopa_obserwowana_pct": round(100 * t["obserwowane"].sum() / n, 3),
                "stopa_szacowana_pct": round(100 * szac / n, 3),
                "stopa_od_pct": round(100 * float(np.percentile(losy_miesiecy[m], 5, method="lower")) / n, 3),
                "stopa_do_pct": round(100 * float(np.percentile(losy_miesiecy[m], 95, method="higher")) / n, 3),
            }
        )
    return {"okna": o, "typy": typy, "miesiace": pd.DataFrame(miesiace), "krzywe": krzywe}


def prawda(etykiety: pd.DataFrame, miesiace: tuple[str, ...], typy: list[str]) -> pd.Series:
    """Liczba etykiet znanych w dniu eksportu dla zdarzeń z podanych miesięcy i typów."""
    e = etykiety[etykiety["typ_naduzycia"].isin(typy)]
    return _miesiac(e["dzien"]).value_counts().reindex(list(miesiace), fill_value=0)


def stopa_obserwowana(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame, odciecie: date) -> pd.Series:
    """Obserwowana stopa (%) wszystkich zdarzeń w miesiącach do odcięcia, z etykietami znanymi w dniu odcięcia."""
    e = etykiety[etykiety["data_etykiety"] <= odciecie]
    licznik = _miesiac(e["dzien"]).value_counts()
    eksp = ekspozycja[ekspozycja["dzien"] <= odciecie]
    mianownik = eksp.groupby(_miesiac(eksp["dzien"]))["zdarzenia"].sum()
    return (100 * licznik.reindex(mianownik.index, fill_value=0) / mianownik).sort_index()


def sprawdzian_s1(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for odciecie in (*ODCIECIA_WSTECZ, EKSPORT):
        s = stopa_obserwowana(etykiety, ekspozycja, odciecie)
        ostatni = s.iloc[-1]
        poprzednie = s.iloc[-7:-1]
        wiersze.append(
            {
                "odciecie": odciecie.isoformat(),
                "ostatni_miesiac": s.index[-1],
                "stopa_ostatniego_pct": round(float(ostatni), 3),
                "szesc_poprzednich": f"{poprzednie.index[0]} – {poprzednie.index[-1]}",
                "srednia_szesciu_pct": round(float(poprzednie.mean()), 3),
                "ostatni_wobec_sredniej_pct": round(float(100 * ostatni / poprzednie.mean()), 1),
            }
        )
    return pd.DataFrame(wiersze)


def sprawdzian_s2(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Szacunek wstecz na trzech odcięciach wobec etykiet znanych dziś."""
    miesiace, podsumowanie, szacunki = [], [], {}
    for odciecie in ODCIECIA_WSTECZ:
        s = szacuj(etykiety, ekspozycja, odciecie)
        szacunki[odciecie.isoformat()] = s
        typy = [t for t in TYPY if s["krzywe"][t] is not None]
        p = prawda(etykiety, s["okna"].miesiace, typy)
        m = s["miesiace"].copy()
        m.insert(0, "odciecie", odciecie.isoformat())
        m["prawda"] = p.to_numpy()
        m["stopa_dzis_pct"] = (100 * m["prawda"] / m["zdarzenia"]).round(3)
        m["w_przedziale"] = (m["prawda"] >= m["przedzial_od"]) & (m["prawda"] <= m["przedzial_do"])
        miesiace.append(m)
        ost = m.tail(3)
        pr = float(ost["prawda"].sum())
        podsumowanie.append(
            {
                "odciecie": odciecie.isoformat(),
                "typy": ", ".join(typy),
                "miesiace": f"{ost['miesiac'].iloc[0]} – {ost['miesiac'].iloc[-1]}",
                "prawda": int(pr),
                "obserwowane": int(ost["obserwowane_policzonych_typow"].sum()),
                "szacunek": round(float(ost["szacunek"].sum()), 1),
                "sama_stopa_prioru": round(float(ost["sama_stopa_prioru"].sum()), 1),
                "blad_obserwowanych_pct": round(100 * abs(ost["obserwowane_policzonych_typow"].sum() - pr) / pr, 1),
                "blad_szacunku_pct": round(100 * abs(ost["szacunek"].sum() - pr) / pr, 1),
                "blad_samej_stopy_prioru_pct": round(100 * abs(ost["sama_stopa_prioru"].sum() - pr) / pr, 1),
                "miesiace_w_przedziale": int(m["w_przedziale"].sum()),
            }
        )
    return pd.concat(miesiace, ignore_index=True), pd.DataFrame(podsumowanie), szacunki


def sprawdzian_s4(etykiety: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for typ in TYPY:
        e = etykiety[(etykiety["typ_naduzycia"] == typ) & (etykiety["dni"] <= HORYZONT)]
        wczesne = e[(e["dzien"] >= date(2024, 4, 1)) & (e["dzien"] <= date(2025, 3, 31))]["dni"]
        baza = e[(e["dzien"] >= date(2025, 4, 1)) & (e["dzien"] <= date(2026, 3, 31))]["dni"]
        wiersz = {
            "typ": typ,
            "etykiety_2024_04_2025_03": int(len(wczesne)),
            "mediana_2024_04_2025_03": float(wczesne.median()) if len(wczesne) else None,
            "etykiety_2025_04_2026_03": int(len(baza)),
            "mediana_2025_04_2026_03": float(baza.median()),
            "ks_statystyka": None,
            "p": None,
            "werdykt": "niesprawdzony",
        }
        if len(wczesne) >= MIN_ETYKIET_BAZY:
            test = ks_2samp(wczesne, baza)
            wiersz.update(
                ks_statystyka=round(float(test.statistic), 3),
                p=float(f"{test.pvalue:.3g}"),
                werdykt=_werdykt(test.pvalue < 0.01),
            )
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def sprawdzian_s5b(etykiety: pd.DataFrame, ekspozycja: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for typ in ("blik", "zwrot"):
        e = etykiety[etykiety["typ_naduzycia"] == typ]
        ex = ekspozycja[ekspozycja["grupa"] == typ]
        licznik = _miesiac(e["dzien"]).value_counts()
        mianownik = ex.groupby(_miesiac(ex["dzien"]))["zdarzenia"].sum()
        stopa = 100 * licznik.reindex(mianownik.index, fill_value=0) / mianownik
        srednia = float(stopa.loc["2026-01":"2026-06"].mean())
        for m in ("2026-07", "2026-08"):
            wiersze.append(
                {
                    "typ": typ,
                    "miesiac": m,
                    "zdarzenia_typu": int(mianownik[m]),
                    "etykiety": int(licznik.get(m, 0)),
                    "stopa_pct": round(float(stopa[m]), 3),
                    "srednia_2026_01_06_pct": round(srednia, 3),
                    "wobec_sredniej_pct": round(float(100 * stopa[m] / srednia), 1),
                }
            )
    return pd.DataFrame(wiersze)


def tabela_krzywych(krzywe: dict) -> pd.DataFrame:
    wiersze = []
    for typ in TYPY:
        k = krzywe[typ]
        wiersz = {"typ": typ, "etykiety_bazy": k["etykiety_bazy"]}
        wiersz.update({f"{d} dni": round(100 * float(k["F"][d]), 1) for d in PUNKTY_KRZYWEJ})
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def tabela_typow_szeroka(typy: pd.DataFrame) -> pd.DataFrame:
    """Miesiąc w wierszu, w każdym typie: obserwowane → szacunek (kompletność %), gwiazdka = „z założenia”."""
    wiersze = []
    for m, t in typy.groupby("miesiac", sort=True):
        wiersz = {"miesiac": m}
        for _, w in t.iterrows():
            gw = "*" if w["metoda"] == "z założenia" else ""
            szac = f"{w['szacunek']:.1f}".replace(".", ",")
            pi = f"{100 * w['kompletnosc']:.0f}"
            wiersz[w["typ"]] = f"{w['obserwowane']} → {szac}{gw} ({pi}%)"
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def sprawdziany(s0, s1, s2_podsumowanie, s2_miesiace, s3, s4, s5a, s5b) -> dict:
    s1_ref = s1[s1["odciecie"] == "2025-12-31"].iloc[0]
    s5a_ref = s5a[(s5a["miesiac"] >= "2026-01") & (s5a["miesiac"] <= "2026-06")]["odrzucone_wsrod_przejrzanych_pct"]
    s5a_ost = s5a[s5a["miesiac"] >= "2026-07"].set_index("miesiac")["odrzucone_wsrod_przejrzanych_pct"]
    wynik = {
        "S0": {"etykiety_spoza_grupy": int(s0), "obalil": s0 > 0},
        "S1": {
            "stopa_2025_12_pct": float(s1_ref["stopa_ostatniego_pct"]),
            "srednia_2025_06_11_pct": float(s1_ref["srednia_szesciu_pct"]),
            "wobec_sredniej_pct": float(s1_ref["ostatni_wobec_sredniej_pct"]),
            "obalil": bool(s1_ref["ostatni_wobec_sredniej_pct"] >= 90),
        },
        "S2a": {
            "najwiekszy_blad_szacunku_pct": float(s2_podsumowanie["blad_szacunku_pct"].max()),
            "obalil": bool((s2_podsumowanie["blad_szacunku_pct"] > 20).any()),
        },
        "S2b": {
            "miesiace_poza_przedzialem": int((~s2_miesiace["w_przedziale"]).sum()),
            "miesiace": int(len(s2_miesiace)),
            "obalil": bool((~s2_miesiace["w_przedziale"]).sum() > 6),
        },
        "S2c": {
            "odciecia_bez_poprawy": int(
                (s2_podsumowanie["blad_szacunku_pct"] >= s2_podsumowanie["blad_obserwowanych_pct"]).sum()
            ),
            "obalil": bool((s2_podsumowanie["blad_szacunku_pct"] >= s2_podsumowanie["blad_obserwowanych_pct"]).any()),
        },
        "S3": {
            "etykiety": int(s3["etykiety"].sum()),
            "po_183_dniach": int(s3["po_183_dniach"].sum()),
            "najwiekszy_odsetek_po_183_dniach_pct": float(s3["po_183_dniach_pct"].max()),
            "obalil": bool((s3["po_183_dniach_pct"] >= 1).any()),
        },
        "S4": {w["typ"]: {"p": None if pd.isna(w["p"]) else w["p"], "werdykt": w["werdykt"]} for _, w in s4.iterrows()},
        "S5a": {
            "srednia_2026_01_06_pct": round(float(s5a_ref.mean()), 2),
            **{f"{m}_wobec_sredniej_pct": round(float(100 * v / s5a_ref.mean()), 1) for m, v in s5a_ost.items()},
            "obalil": bool((s5a_ost < 0.7 * s5a_ref.mean()).any()),
        },
        "S5b": {
            "najnizej_wobec_sredniej_pct": float(s5b["wobec_sredniej_pct"].min()),
            "obalil": bool((s5b["wobec_sredniej_pct"] < 70).any()),
        },
    }
    for nazwa, s in wynik.items():
        if "obalil" in s:
            s["obalil"] = bool(s["obalil"])
            s["werdykt"] = _werdykt(s["obalil"])
    return wynik


# Paleta referencyjna skilla dataviz (tryb jasny), sloty w stałej kolejności; sprawdzona validate_palette.js.
KOLORY = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4")
POWIERZCHNIA = "#fcfcfb"
TEKST, TEKST_2, TEKST_WYCISZONY, SIATKA, OS = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"


def _styl() -> None:
    plt.rcParams.update(
        {
            "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
            "svg.fonttype": "none",
            "svg.hashsalt": "c2_dojrzalosc",
            "axes.edgecolor": OS,
            "axes.labelcolor": TEKST_2,
            "xtick.color": TEKST_WYCISZONY,
            "ytick.color": TEKST_WYCISZONY,
        }
    )


def _os(os_) -> None:
    os_.set_facecolor(POWIERZCHNIA)
    os_.grid(axis="y", color=SIATKA, linewidth=0.75)
    os_.set_axisbelow(True)
    for strona in ("top", "right", "left"):
        os_.spines[strona].set_visible(False)
    os_.tick_params(axis="both", length=0, labelsize=9)


def _pct(miejsca: int):
    return FuncFormatter(lambda x, _p=None: f"{x:.{miejsca}f}".replace(".", ",") + "%")


def rysuj_krzywe(krzywe: dict, mediany: dict, sciezka: Path) -> None:
    _styl()
    fig, os_ = plt.subplots(figsize=(10, 5.6), facecolor=POWIERZCHNIA)
    _os(os_)
    d = np.arange(HORYZONT + 1)
    for kolor, typ in zip(KOLORY, TYPY):
        f = 100 * krzywe[typ]["F"]
        os_.step(d, f, where="post", color=kolor, linewidth=2, label=f"{typ} (mediana {mediany[typ]} dni)", zorder=3)
        # Podpis przy linii w miejscu, gdzie dochodzi połowa etykiet.
        x50 = int(np.argmax(f >= 50))
        os_.annotate(typ, (x50, 50), xytext=(5, -4), textcoords="offset points", fontsize=9, color=TEKST_2, ha="left")
    os_.axhline(50, color=OS, linewidth=0.75, linestyle=(0, (3, 3)), zorder=1)
    os_.axvline(30, color=OS, linewidth=0.75, linestyle=(0, (3, 3)), zorder=1)
    os_.annotate(
        "30 dni", (30, 72), xytext=(-4, 0), textcoords="offset points", fontsize=8.5, color=TEKST_WYCISZONY, ha="right"
    )
    os_.set_xlim(0, HORYZONT)
    os_.set_ylim(0, 102)
    os_.set_xticks([0, 30, 60, 90, 120, 150, 183])
    os_.yaxis.set_major_formatter(_pct(0))
    os_.set_xlabel("dni od zdarzenia do etykiety", fontsize=9)
    os_.set_ylabel("% etykiet, które już przyszły", fontsize=9)
    os_.legend(loc="lower right", frameon=False, fontsize=9, labelcolor=TEKST_2)
    os_.set_title(
        "Krzywa dojrzałości: jaka część etykiet przychodzi w ciągu d dni od zdarzenia",
        loc="left",
        fontsize=13,
        color=TEKST,
        pad=12,
    )
    fig.text(
        0.01,
        0.01,
        "Etykiety zdarzeń z 2025-04-01 – 2026-03-31 (każde miało co najmniej 183 dni na etykietę)."
        " Liczby: docs/c2_dojrzalosc.md, tabela 3; kod: api/api/ai/fraud_model/evals/c2_dojrzalosc.py.",
        fontsize=8.5,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="svg", facecolor=POWIERZCHNIA, metadata={"Date": None})
    plt.close(fig)


def _panel(os_, m: pd.DataFrame, tytul: str, prawda_pct: pd.Series | None) -> None:
    _os(os_)
    x = np.arange(len(m))
    obs, szac = m["stopa_obserwowana_pct"].to_numpy(), m["stopa_szacowana_pct"].to_numpy()
    os_.fill_between(x, m["stopa_od_pct"], m["stopa_do_pct"], color=KOLORY[1], alpha=0.16, linewidth=0, zorder=2)
    os_.plot(x, obs, color=KOLORY[0], linewidth=2, marker="o", markersize=5, zorder=4, label="obserwowana")
    os_.plot(x, szac, color=KOLORY[1], linewidth=2, marker="o", markersize=5, zorder=4, label="szacowana (90%)")
    # Punkty, w których ponad 10% szacunku pochodzi „z założenia”, rysujemy pustym kółkiem.
    z_zal = (m["z_zalozenia"] / m["szacunek"] > 0.10).to_numpy()
    os_.scatter(x[z_zal], szac[z_zal], s=46, facecolor=POWIERZCHNIA, edgecolor=KOLORY[1], linewidth=1.8, zorder=5)
    podpisy = [(obs, (0, -14)), (szac, (0, 8))]
    if prawda_pct is not None:
        os_.plot(x, prawda_pct, color=KOLORY[2], linewidth=2, marker="s", markersize=5, zorder=3, label="znana dziś")
        # Linia „znana dziś” leży nad szacunkiem, więc jej podpis idzie nad punkt, a podpis szacunku pod punkt.
        podpisy = [(obs, (0, -14)), (szac, (0, -16)), (np.asarray(prawda_pct), (0, 8))]
    for seria, przes in podpisy:
        os_.annotate(
            f"{seria[-1]:.3f}%".replace(".", ","),
            (x[-1], seria[-1]),
            xytext=przes,
            textcoords="offset points",
            ha="center",
            fontsize=9,
            color=TEKST_2,
        )
    os_.set_xticks(x, [s[2:] for s in m["miesiac"]], fontsize=9)
    os_.yaxis.set_major_formatter(_pct(2))
    os_.set_title(tytul, loc="left", fontsize=11, color=TEKST, pad=10)
    os_.legend(loc="lower left", frameon=False, fontsize=9, labelcolor=TEKST_2)


def rysuj_stope(dzis: pd.DataFrame, wstecz: pd.DataFrame, sciezka: Path) -> None:
    _styl()
    fig, (lewy, prawy) = plt.subplots(1, 2, figsize=(12, 5.4), sharey=True, facecolor=POWIERZCHNIA)
    prawda_pct = 100 * wstecz["prawda"] / wstecz["zdarzenia"]
    _panel(lewy, wstecz, "Sprawdzian wstecz: jak wyglądało to 2026-03-31", prawda_pct.to_numpy())
    _panel(prawy, dzis, "Dziś: stan na eksport 2026-09-30", None)
    gora = max(dzis["stopa_do_pct"].max(), wstecz["stopa_do_pct"].max(), prawda_pct.max())
    lewy.set_ylim(0, gora * 1.12)
    lewy.set_ylabel("% zdarzeń miesiąca z nadużyciem", fontsize=9)
    fig.suptitle(
        "Stopa nadużyć: obserwowana (tylko etykiety, które już przyszły) i szacowana z krzywych dojrzałości",
        x=0.01,
        ha="left",
        fontsize=13,
        color=TEKST,
    )
    fig.text(
        0.01,
        0.01,
        "Miesiąc zdarzenia (rr-mm), czas lokalny. Pas = przedział 90% szacunku. Puste kółko: ponad 10% szacunku"
        " pochodzi z założenia (stopa typu z dojrzałego okresu),\nbo etykiet tego miesiąca jest jeszcze za mało."
        " Liczby: docs/c2_dojrzalosc.md, tabele 4 i 8b; kod: api/api/ai/fraud_model/evals/c2_dojrzalosc.py.",
        fontsize=8.5,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="svg", facecolor=POWIERZCHNIA, metadata={"Date": None})
    plt.close(fig)


def _krzywe_json(krzywe: dict) -> dict:
    return {
        t: None if k is None else {"etykiety_bazy": k["etykiety_bazy"], "F": [round(float(v), 4) for v in k["F"]]}
        for t, k in krzywe.items()
    }


def main() -> None:
    con = polacz()
    w = {nazwa: con.execute(sql).df() for nazwa, sql in ZAPYTANIA.items()}
    etykiety, ekspozycja = w.pop("etykiety"), w.pop("ekspozycja")
    for df in (etykiety, ekspozycja):
        df["dzien"] = pd.to_datetime(df["dzien"]).dt.date
    etykiety["data_etykiety"] = pd.to_datetime(etykiety["data_etykiety"]).dt.date

    s0 = int((etykiety["typ_naduzycia"] != etykiety["grupa_zdarzenia"]).sum())
    dzis = szacuj(etykiety, ekspozycja, EKSPORT)
    s1 = sprawdzian_s1(etykiety, ekspozycja)
    s2_miesiace, s2_podsumowanie, szacunki_wstecz = sprawdzian_s2(etykiety, ekspozycja)
    s4 = sprawdzian_s4(etykiety)
    s5b = sprawdzian_s5b(etykiety, ekspozycja)
    werdykty = sprawdziany(s0, s1, s2_podsumowanie, s2_miesiace, w["9_s3_ogon"], s4, w["11_s5a_analitycy"], s5b)

    krzywe = tabela_krzywych(dzis["krzywe"])
    mediany = w["2_opoznienia_baza"].set_index("typ_naduzycia")["dni_mediana"].to_dict()
    typy_szeroko = tabela_typow_szeroka(dzis["typy"])
    brakujace = (
        dzis["typy"]
        .assign(brakujace=lambda d: (d["szacunek"] - d["obserwowane"]).round(1))
        .pivot(index="miesiac", columns="typ", values="brakujace")
        .reset_index()
    )
    brakujace["razem"] = brakujace[list(TYPY)].sum(axis=1).round(1)
    wstecz_2026_03 = s2_miesiace[s2_miesiace["odciecie"] == "2026-03-31"].reset_index(drop=True)

    rysuj_krzywe(dzis["krzywe"], mediany, SCIEZKA_KRZYWYCH)
    rysuj_stope(dzis["miesiace"], wstecz_2026_03, SCIEZKA_STOPY)

    tabele = {
        "2_opoznienia_wszystkie": w["2_opoznienia_wszystkie"],
        "2_opoznienia_baza": w["2_opoznienia_baza"],
        "3_krzywe": krzywe,
        "4_stopa_szacowana": dzis["miesiace"],
        "5_typy": typy_szeroko,
        "6_brakujace": brakujace,
        "7_s1_odciecia": s1,
        "8_s2_podsumowanie": s2_podsumowanie,
        "8b_s2_miesiace": s2_miesiace,
        "9_s3_ogon": w["9_s3_ogon"],
        "10_s4_stalosc": s4,
        "11_s5a_analitycy": w["11_s5a_analitycy"],
        "12_s5b_szybkie_typy": s5b,
    }
    o = dzis["okna"]
    zapis = {
        "parametry": {
            "eksport": EKSPORT.isoformat(),
            "horyzont_dni": HORYZONT,
            "kohorty_bazowe": [o.baza_od.isoformat(), o.baza_do.isoformat()],
            "okres_stopy_z_zalozenia": [o.prior_od.isoformat(), o.baza_do.isoformat()],
            "prog_kompletnosci": PROG_KOMPLETNOSCI,
            "min_etykiet_bazy": MIN_ETYKIET_BAZY,
            "odciecia_wstecz": [d.isoformat() for d in ODCIECIA_WSTECZ],
            "losowania": LOSOWANIA,
            "ziarno": ZIARNO,
        },
        "sprawdziany": werdykty,
        "krzywe_dzis": _krzywe_json(dzis["krzywe"]),
        "typy_dzis": _na_json(dzis["typy"]),
        "typy_wstecz": {k: _na_json(v["typy"]) for k, v in szacunki_wstecz.items()},
        **{nazwa: _na_json(df) for nazwa, df in tabele.items()},
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for nazwa, df in tabele.items():
        print(f"\n### {nazwa}\n")
        print(tabela_md(df))
    print("\n### sprawdziany\n")
    for nazwa, s in werdykty.items():
        print(f"- {nazwa}: {s}")
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}\nWykresy: {SCIEZKA_KRZYWYCH}, {SCIEZKA_STOPY}")


if __name__ == "__main__":
    main()
