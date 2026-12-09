"""C3: zbiory zdjęć płytek: liczności w zbiorach i klasach, warunki zdjęć w klasach (raport `docs/c3_zbiory.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_zbiory

Skrypt niczego nie trenuje. Wykonuje zapytania z `ZAPYTANIA` (numery jak tabele w raporcie), przegląda wszystkie pliki
JPEG w `data/obrazy/` (adapter `api.adapters.pliki.zdjecia`), liczy werdykty sprawdzianów, rysuje siatkę przykładów
`docs/img/c3_przyklady.png`, zapisuje wyniki do `wyniki_c3_zbiory.json` i tabele do `tabele_c3_zbiory.md` obok tego
pliku. W `data/` ani w bazie niczego nie zapisuje (połączenie tylko do odczytu).

Zbiory testowe (`test_A`, `test_B`, `test_nowa`) służą tylko do oceny wersji (CLAUDE.md, zasada 1). Dlatego liczę
w nich zdjęcia w klasach (o to prosi zadanie) i opisuję warunki zdjęć całego zbioru, ale nie krzyżuję etykiet testowych
z warunkami, nie biorę z nich przykładów do siatki i nie liczę na nich statystyk pikseli. Pula nie ma etykiet; ocen
Haliny (`zamkniete.oceny_haliny_pula`) skrypt nie czyta.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Progi zapisałem po zapytaniach rozpoznawczych, które pokazały mi
liczności zbiorów i rozkład linii w klasach treningu, więc są słabsze niż progi ustalone przed spojrzeniem na dane.

- Z1. Każdy wiersz `metadane_zdjec` ma dokładnie jeden plik w podkatalogu swojego zbioru, a każdy plik JPEG
  w `data/obrazy/` ma dokładnie jeden wiersz. Próg: choć jedna niezgodność albo powtórzony `id_zdjecia`.
- Z2. Wszystkie zdjęcia to JPEG 320 × 320 px w RGB (data/README.md). Próg: choć jedno inne.
- Z3. Etykietę ma każde zdjęcie zbiorów trening, test_A, test_B i test_nowa i żadne zdjęcie puli; `strumien` ma każde
  zdjęcie puli i żadne inne. Próg: choć jeden wyjątek.
- Z4. `krytyczna` jest prawdą dokładnie dla pęknięcia i odprysku (instrukcja wad: wady krytyczne). Próg: choć jedno
  zdjęcie z sześciu klas instrukcji z inną wartością.
- Z5. Partia zdjęcia zgadza się z `erp_partie` (linia, zmiana, kolekcja, format) i z MES (linia, dzień i godzina
  zdjęcia wskazują w `mes_sortownia_godz` tę samą partię i zmianę). Próg: choć jedna niezgodność albo brak partii.
- Z6. Linia wyznacza warunki oświetlenia i kamerę. Próg: choć jedna linia z dwiema wartościami warunków albo kamery.
- Z7. Żaden plik nie powtarza się bajt w bajt (MD5) w obrębie zbioru ani między zbiorami. Próg: choć jedna para.
- Z8. Zbiory testowe i pula nie mają partii wspólnych z treningiem. Próg: choć jedno zdjęcie z partii, z której jest
  też zdjęcie treningowe (werdykt osobno dla każdego zbioru).
- K1. W treningu klasa nie zależy od warunków zdjęcia (linia, warunki, kamera, zmiana, kolekcja, format, źródło
  etykiety, kwartał). Sprawdzian: V Craméra klasa × kolumna wobec 1000 permutacji etykiet (ziarno 2026). Próg:
  p < 0,01, czyli V z danych wyższe niż w ponad 99% permutacji (werdykt osobno dla każdej kolumny).
- K2. Przewaga linii 1 wśród zdjęć wad w treningu bierze się stąd, że linia 1 ma więcej wad na sortowni. Sprawdzian:
  udział linii 1 w odrzutach MES każdego typu wady w okresie treningu (niezależne źródło) wobec udziału linii 1 wśród
  zdjęć tej klasy w treningu. Próg: różnica ponad 10 punktów procentowych w którejkolwiek klasie.
- K3. Związek klasy z kolekcją wynika tylko z linii (każdą kolekcję robi się na jednej albo dwóch liniach).
  Sprawdzian: V Craméra klasa × kolekcja osobno w każdej linii, permutacje etykiet w obrębie linii. Próg: p < 0,01
  w którejkolwiek linii.
- K4. Warunki oświetlenia widać w samych pikselach, bez modelu. Sprawdzian: jasność karty szarości 18% (kwadrat
  `KARTA_SZAROSCI`) na zdjęciach treningu; reguła: próg w połowie między medianami jasności karty w obu warunkach.
  Próg obalenia: reguła przypisuje właściwe warunki mniej niż 95% zdjęć.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.adapters.pliki import zdjecia  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_zbiory.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_zbiory.md"
SCIEZKA_SIATKI = KATALOG_GLOWNY / "docs" / "img" / "c3_przyklady.png"

KLASY = ["ok", "pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie"]
WADY = KLASY[1:]
KRYTYCZNE = {"pekniecie", "odprysk"}
NAZWY_KLAS = {
    "ok": "ok",
    "pekniecie": "pęknięcie",
    "odprysk": "odprysk",
    "plama_szkliwa": "plama szkliwa",
    "odchylka_odcienia": "odchyłka odcienia",
    "wypaczenie": "wypaczenie",
}
# Zbiory w kolejności raportu; pulę dzielę według `strumien` (taśma to próba losowa, pojemnik „do decyzji” nie).
ZBIORY = ["trening", "test_A", "test_B", "test_nowa", "pula: tasma", "pula: pojemnik_do_decyzji"]
ZBIORY_TESTOWE = ["test_A", "test_B", "test_nowa"]
# Kwadrat wewnątrz karty szarości 18% w lewym dolnym rogu zdjęcia 320 × 320 (kolumny x i wiersze y, koniec bez
# wliczenia). Karta zajmuje mniej więcej x 6-29, y 290-315 (odczyt pikseli kilku zdjęć treningu); biorę środek
# z marginesem 4 px. Odchylenie jasności wewnątrz kwadratu pokazuje, czy trafia w samą kartę (tabela 11).
KARTA_SZAROSCI = {"x": (10, 26), "y": (294, 310)}
PERMUTACJE = 1000
ZIARNO = 2026
PROG_P = 0.01
PROG_PP_MES = 10.0
PROG_K4 = 0.95

ZBIOR_SQL = "CASE WHEN zbior = 'pula' THEN 'pula: ' || strumien ELSE zbior END"
LINIA_SQL = "'linia ' || linia || ' · ' || warunki || ' · kamera ' || kamera"


def _w_treningu(kolumna: str) -> str:
    return f"""
SELECT etykieta AS klasa, {kolumna} AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY ALL
ORDER BY ALL
"""


def _w_zbiorach(kolumna: str) -> str:
    return f"""
SELECT {ZBIOR_SQL} AS zbior, {kolumna} AS wartosc, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
"""


ZAPYTANIA: dict[str, str] = {
    "2_zbiory": f"""
SELECT {ZBIOR_SQL} AS zbior,
       count(*) AS zdjecia,
       count(etykieta) AS z_etykieta,
       count(DISTINCT etykieta) AS klasy,
       min(data_czas)::DATE::VARCHAR AS od,
       max(data_czas)::DATE::VARCHAR AS "do",
       array_to_string(list_sort(list_distinct(list(linia::VARCHAR))), ', ') AS linie,
       count(DISTINCT rodzina_kolekcji) AS kolekcje,
       count(DISTINCT id_partii) AS partie
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
""",
    "3_klasy": """
SELECT zbior, coalesce(etykieta, '(bez etykiety)') AS klasa, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY ALL
ORDER BY ALL
""",
    "4a_trening_linia": _w_treningu(LINIA_SQL),
    "4b_trening_warunki": _w_treningu("warunki"),
    "5_trening_zmiana": _w_treningu("zmiana"),
    "6_trening_kolekcja": _w_treningu("rodzina_kolekcji"),
    "6b_kolekcja_linie": """
SELECT rodzina_kolekcji, array_to_string(list_sort(list_distinct(list(linia::VARCHAR))), ', ') AS linie
FROM metadane_zdjec
WHERE zbior = 'trening'
GROUP BY 1
ORDER BY 1
""",
    "7a_zbiory_linia": _w_zbiorach(LINIA_SQL),
    "7b_zbiory_zmiana": _w_zbiorach("zmiana"),
    "7c_zbiory_kolekcja": _w_zbiorach("rodzina_kolekcji"),
    "8_trening": """
SELECT id_zdjecia, sciezka, etykieta AS klasa, linia::VARCHAR AS linia, warunki, kamera, zmiana, rodzina_kolekcji,
       format, zrodlo_etykiety, year(data_czas) || '-Q' || quarter(data_czas) AS kwartal
FROM metadane_zdjec
WHERE zbior = 'trening'
ORDER BY id_zdjecia
""",
    "9_mes_linie": """
WITH okres AS (
    SELECT min(data_czas)::DATE AS od, max(data_czas)::DATE AS "do" FROM metadane_zdjec WHERE zbior = 'trening'
),
mes AS (
    SELECT linia,
           sum(plytek) AS plytki,
           sum(odrzut_pekniecie) AS pekniecie,
           sum(odrzut_odprysk) AS odprysk,
           sum(odrzut_plama) AS plama_szkliwa,
           sum(odrzut_odcien) AS odchylka_odcienia,
           sum(odrzut_wypaczenie) AS wypaczenie
    FROM mes_sortownia_godz, okres
    WHERE data BETWEEN okres.od AND okres."do"
    GROUP BY linia
)
SELECT linia::VARCHAR AS linia, klasa, odrzuty, plytki, (SELECT od::VARCHAR FROM okres) AS od,
       (SELECT "do"::VARCHAR FROM okres) AS "do"
FROM (UNPIVOT mes ON pekniecie, odprysk, plama_szkliwa, odchylka_odcienia, wypaczenie INTO NAME klasa VALUE odrzuty)
ORDER BY klasa, linia
""",
    "12_metadane_plikow": """
SELECT id_zdjecia, zbior, sciezka FROM metadane_zdjec ORDER BY id_zdjecia
""",
    "13a_etykiety_w_zbiorach": """
SELECT zbior, count(*) AS zdjecia, count(etykieta) AS z_etykieta, count(strumien) AS ze_strumieniem,
       count(zrodlo_etykiety) AS ze_zrodlem_etykiety, count(krytyczna) AS z_polem_krytyczna
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
""",
    "13b_krytyczna": """
SELECT etykieta AS klasa, krytyczna, count(*) AS zdjecia
FROM metadane_zdjec
WHERE etykieta IS NOT NULL
GROUP BY ALL
ORDER BY ALL
""",
    "13c_partie": """
SELECT count(*) AS zdjecia,
       count(p.id_partii) AS z_partia_w_erp,
       count(*) FILTER (WHERE p.linia <> m.linia OR p.zmiana <> m.zmiana
                        OR p.rodzina_kolekcji <> m.rodzina_kolekcji OR p.format <> m.format) AS niezgodne_z_erp,
       count(s.id_partii) AS z_godzina_w_mes,
       count(*) FILTER (WHERE s.id_partii <> m.id_partii OR s.zmiana <> m.zmiana) AS niezgodne_z_mes
FROM metadane_zdjec m
LEFT JOIN erp_partie p ON p.id_partii = m.id_partii
LEFT JOIN mes_sortownia_godz s ON s.linia = m.linia AND s.data = m.data_czas::DATE AND s.godzina = hour(m.data_czas)
""",
    "13d_linia_warunki": """
SELECT linia, count(DISTINCT warunki) AS rozne_warunki, min(warunki) AS warunki, count(DISTINCT kamera) AS rozne_kamery,
       min(kamera) AS kamera, count(*) AS zdjecia
FROM metadane_zdjec
GROUP BY 1
ORDER BY 1
""",
    "14_partie_wspolne": """
WITH tr AS (SELECT DISTINCT id_partii FROM metadane_zdjec WHERE zbior = 'trening')
SELECT CASE WHEN m.zbior = 'pula' THEN 'pula: ' || m.strumien ELSE m.zbior END AS zbior,
       count(*) AS zdjecia,
       count(tr.id_partii) AS z_partii_treningu,
       count(DISTINCT m.id_partii) AS partie,
       count(DISTINCT tr.id_partii) AS partie_wspolne
FROM metadane_zdjec m
LEFT JOIN tr ON tr.id_partii = m.id_partii
WHERE m.zbior <> 'trening'
GROUP BY 1
ORDER BY 1
""",
}


# --------------------------------------------------------------------------------------------------------------------
# Liczby po polsku i tabele Markdown
# --------------------------------------------------------------------------------------------------------------------


def _liczba(x, miejsca: int = 0) -> str:
    if x is None or x is pd.NA or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (bool, np.bool_)):
        return "tak" if x else "nie"
    if isinstance(x, (int, np.integer)) or miejsca == 0:
        return f"{int(round(float(x))):,}".replace(",", " ")
    return f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _proc(x: float, miejsca: int = 1) -> str:
    return _liczba(100 * x, miejsca) + "%"


def tabela_md(df: pd.DataFrame) -> str:
    naglowek = "| " + " | ".join(str(k) for k in df.columns) + " |"
    linia = "|" + "---|" * len(df.columns)
    wiersze = ["| " + " | ".join(w if isinstance(w, str) else _liczba(w) for w in r) + " |" for r in df.to_numpy()]
    return "\n".join([naglowek, linia, *wiersze])


def _na_json(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False, date_format="iso"))


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Tabele rozkładów
# --------------------------------------------------------------------------------------------------------------------


def _zbior_sortuj(df: pd.DataFrame, kolumna: str = "zbior") -> pd.DataFrame:
    return df.assign(_k=df[kolumna].map(ZBIORY.index)).sort_values("_k").drop(columns="_k").reset_index(drop=True)


def tabela_zbiorow(w: pd.DataFrame) -> pd.DataFrame:
    df = _zbior_sortuj(w)
    return df.rename(
        columns={
            "zbior": "Zbiór",
            "zdjecia": "Zdjęcia",
            "z_etykieta": "Z etykietą",
            "klasy": "Klasy",
            "od": "Od",
            "do": "Do",
            "linie": "Linie",
            "kolekcje": "Kolekcje",
            "partie": "Partie",
        }
    )


def tabela_klas(w: pd.DataFrame) -> pd.DataFrame:
    """Zdjęcia w zbiorach (kolumny) i klasach (wiersze); w nawiasie udział w zbiorze."""
    tab = w.pivot_table(index="klasa", columns="zbior", values="zdjecia", aggfunc="sum", fill_value=0)
    kolejnosc_klas = KLASY + sorted(set(tab.index) - set(KLASY))
    tab = tab.reindex(index=kolejnosc_klas, columns=["trening", "test_A", "test_B", "test_nowa", "pula"], fill_value=0)
    razem = tab.sum()
    wynik = pd.DataFrame({"Klasa": tab.index})
    for zbior in tab.columns:
        wynik[zbior] = [
            f"{_liczba(n)} ({_proc(n / razem[zbior])})" if n else "–" for n in tab[zbior].to_numpy(dtype=int)
        ]
    wynik["razem"] = [_liczba(n) for n in tab.sum(axis=1)]
    wynik.loc[len(wynik)] = ["razem", *[_liczba(razem[z]) for z in tab.columns], _liczba(razem.sum())]
    return wynik


def tabela_rozkladu(w: pd.DataFrame, indeks: str, kolejnosc: list[str], z_wadami: bool) -> pd.DataFrame:
    """Rozkład wartości kolumny w każdym wierszu (klasie albo zbiorze): liczba i udział w wierszu."""
    tab = w.pivot_table(index=indeks, columns="wartosc", values="zdjecia", aggfunc="sum", fill_value=0)
    tab = tab.reindex(index=kolejnosc, fill_value=0)
    tab = tab[sorted(tab.columns, key=str)]
    if z_wadami:
        tab.loc["wady razem"] = tab.loc[WADY].sum()
    tab.loc["razem"] = tab.loc[kolejnosc].sum()
    wynik = pd.DataFrame({"Klasa" if indeks == "klasa" else "Zbiór": tab.index, "Zdjęcia": tab.sum(axis=1).to_numpy()})
    for kolumna in tab.columns:
        wynik[str(kolumna)] = [
            f"{_liczba(n)} ({_proc(n / s)})" for n, s in zip(tab[kolumna].to_numpy(dtype=int), tab.sum(axis=1))
        ]
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany K1, K3: V Craméra i permutacje etykiet
# --------------------------------------------------------------------------------------------------------------------


def v_cramera(x: np.ndarray, y: np.ndarray) -> float:
    """V Craméra dla dwóch zmiennych zakodowanych liczbami 0..k-1 (0 = brak związku, 1 = jedna wyznacza drugą)."""
    nx, ny = int(x.max()) + 1, int(y.max()) + 1
    tab = np.bincount(x * ny + y, minlength=nx * ny).reshape(nx, ny).astype(float)
    tab = tab[tab.sum(axis=1) > 0][:, tab.sum(axis=0) > 0]
    k = min(tab.shape) - 1
    if k == 0:
        return 0.0
    n = tab.sum()
    oczekiwane = np.outer(tab.sum(axis=1), tab.sum(axis=0)) / n
    chi2 = ((tab - oczekiwane) ** 2 / oczekiwane).sum()
    return float(np.sqrt(chi2 / (n * k)))


def permutacje_etykiet(
    klasa: pd.Series, cecha: pd.Series, permutacje: int = PERMUTACJE, ziarno: int = ZIARNO
) -> dict[str, float]:
    """V Craméra z danych i rozkład V po losowym przetasowaniu etykiet (hipoteza zerowa: brak związku)."""
    x = pd.factorize(klasa, sort=True)[0]
    y = pd.factorize(cecha, sort=True)[0]
    v = v_cramera(x, y)
    rng = np.random.default_rng(ziarno)
    zerowe = np.array([v_cramera(rng.permutation(x), y) for _ in range(permutacje)])
    nie_mniejsze = int((zerowe >= v).sum())
    return {
        "v": v,
        "v_permutacje_mediana": float(np.median(zerowe)),
        "v_permutacje_p99": float(np.quantile(zerowe, 0.99)),
        "permutacje_z_v_nie_mniejszym": nie_mniejsze,
        "p": (1 + nie_mniejsze) / (permutacje + 1),
    }


def sprawdzian_k1(trening: pd.DataFrame) -> pd.DataFrame:
    kolumny = ["linia", "warunki", "kamera", "zmiana", "rodzina_kolekcji", "format", "zrodlo_etykiety", "kwartal"]
    wiersze = []
    for kolumna in kolumny:
        t = permutacje_etykiet(trening["klasa"], trening[kolumna])
        wiersze.append({"kolumna": kolumna, "wartosci": trening[kolumna].nunique(), **t, "obalil": t["p"] < PROG_P})
    return pd.DataFrame(wiersze)


def sprawdzian_k3(trening: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for linia, czesc in trening.groupby("linia", sort=True):
        t = permutacje_etykiet(czesc["klasa"], czesc["rodzina_kolekcji"])
        wady = czesc[czesc["klasa"] != "ok"]
        wiersze.append(
            {
                "linia": linia,
                "zdjecia": len(czesc),
                "zdjecia_wad": len(wady),
                "kolekcje": ", ".join(sorted(czesc["rodzina_kolekcji"].unique())),
                **t,
                "obalil": t["p"] < PROG_P,
            }
        )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Sprawdzian K2: linia 1 wśród zdjęć wad a odrzuty MES
# --------------------------------------------------------------------------------------------------------------------


def sprawdzian_k2(mes: pd.DataFrame, trening: pd.DataFrame) -> pd.DataFrame:
    zdj = trening[trening["klasa"] != "ok"].groupby(["klasa", "linia"]).size().rename("zdjecia").reset_index()
    wiersze = []
    for klasa in [*WADY, "wady razem"]:
        m = mes if klasa == "wady razem" else mes[mes["klasa"] == klasa]
        z = zdj if klasa == "wady razem" else zdj[zdj["klasa"] == klasa]
        odrzuty = m.groupby("linia")["odrzuty"].sum()
        zdjecia = z.groupby("linia")["zdjecia"].sum()
        udzial_mes = float(odrzuty.get("1", 0) / odrzuty.sum())
        udzial_zdj = float(zdjecia.get("1", 0) / zdjecia.sum())
        wiersze.append(
            {
                "klasa": klasa,
                "odrzuty_mes": int(odrzuty.sum()),
                "mes_linia_1": udzial_mes,
                "mes_linia_2": float(odrzuty.get("2", 0) / odrzuty.sum()),
                "mes_linia_3": float(odrzuty.get("3", 0) / odrzuty.sum()),
                "zdjecia": int(zdjecia.sum()),
                "zdjecia_linia_1": udzial_zdj,
                "zdjecia_linia_2": float(zdjecia.get("2", 0) / zdjecia.sum()),
                "zdjecia_linia_3": float(zdjecia.get("3", 0) / zdjecia.sum()),
                "roznica_pp": 100 * (udzial_zdj - udzial_mes),
                "obalil": abs(100 * (udzial_zdj - udzial_mes)) > PROG_PP_MES,
            }
        )
    return pd.DataFrame(wiersze)


def odrzuty_mes_w_liniach(mes: pd.DataFrame, trening: pd.DataFrame) -> pd.DataFrame:
    """Odsetek odrzuconych płytek w każdej linii (MES) obok udziału zdjęć wad wśród zdjęć treningu z tej linii."""
    plytki = mes.drop_duplicates("linia").set_index("linia")["plytki"]
    odrzuty = mes.groupby("linia")["odrzuty"].sum()
    zdj = trening.groupby("linia")["klasa"].agg(zdjecia="size", zdjecia_wad=lambda s: int((s != "ok").sum()))
    wynik = pd.DataFrame({"plytki_mes": plytki, "odrzuty_mes": odrzuty}).join(zdj)
    wynik.loc["razem"] = wynik.sum()
    wynik["odsetek_odrzutow_mes"] = wynik["odrzuty_mes"] / wynik["plytki_mes"]
    wynik["odsetek_wad_na_zdjeciach"] = wynik["zdjecia_wad"] / wynik["zdjecia"]
    return wynik.reset_index(names="linia")


# --------------------------------------------------------------------------------------------------------------------
# Pliki (Z1, Z2, Z7) i karta szarości (K4)
# --------------------------------------------------------------------------------------------------------------------


def przeglad_plikow(metadane: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Zestawienie plików na dysku z metadanymi; zwraca tabelę w zbiorach i opis każdego pliku."""
    opisy = pd.DataFrame([zdjecia.opis_pliku(s) for s in zdjecia.pliki_na_dysku()])
    opisy["zbior"] = opisy["sciezka"].str.split("/").str[2]
    opisy["inny_niz_jpeg_320_rgb"] = ~(
        (opisy["format"] == "JPEG")
        & (opisy["szerokosc"] == 320)
        & (opisy["wysokosc"] == 320)
        & (opisy["tryb"] == "RGB")
    )
    grupy_md5 = opisy.groupby("md5")["zbior"]
    opisy["kopie_w_zbiorze"] = opisy.groupby(["md5", "zbior"])["sciezka"].transform("size") - 1
    opisy["kopie_w_innych_zbiorach"] = grupy_md5.transform("size") - 1 - opisy["kopie_w_zbiorze"]
    pliki = set(opisy["sciezka"])
    meta = metadane.assign(
        ma_plik=metadane["sciezka"].isin(pliki),
        inny_katalog=metadane["sciezka"].str.split("/").str[2] != metadane["zbior"],
    )
    wiersze = []
    for zbior in zdjecia.ZBIORY:
        m = meta[meta["zbior"] == zbior]
        o = opisy[opisy["zbior"] == zbior]
        wiersze.append(
            {
                "zbior": zbior,
                "wiersze_metadanych": len(m),
                "powtorzone_id": int(len(m) - m["id_zdjecia"].nunique()),
                "pliki_w_katalogu": len(o),
                "wiersze_bez_pliku": int((~m["ma_plik"]).sum()),
                "wiersze_w_innym_katalogu": int(m["inny_katalog"].sum()),
                "pliki_bez_wiersza": int((~o["sciezka"].isin(set(m["sciezka"]))).sum()),
                "inne_niz_jpeg_320_rgb": int(o["inny_niz_jpeg_320_rgb"].sum()),
                "pliki_z_kopia_w_zbiorze": int((o["kopie_w_zbiorze"] > 0).sum()),
                "pliki_z_kopia_w_innym_zbiorze": int((o["kopie_w_innych_zbiorach"] > 0).sum()),
            }
        )
    tab = pd.DataFrame(wiersze)
    tab.loc[len(tab)] = ["razem", *tab.drop(columns="zbior").sum().tolist()]
    tab.loc[tab.index[-1], "powtorzone_id"] = int(len(metadane) - metadane["id_zdjecia"].nunique())
    return tab, opisy


def statystyki_karty(trening: pd.DataFrame) -> pd.DataFrame:
    """Średni kolor i jasność kwadratu w karcie szarości na każdym zdjęciu treningu (bez etykiet testowych)."""
    (x0, x1), (y0, y1) = KARTA_SZAROSCI["x"], KARTA_SZAROSCI["y"]
    wiersze = []
    for r in trening.itertuples():
        kwadrat = zdjecia.wczytaj_rgb(r.sciezka)[y0:y1, x0:x1].astype(float)
        jasnosc = kwadrat @ np.array([0.299, 0.587, 0.114])
        sr = kwadrat.reshape(-1, 3).mean(axis=0)
        wiersze.append(
            {
                "id_zdjecia": r.id_zdjecia,
                "warunki": r.warunki,
                "linia": r.linia,
                "r": sr[0],
                "g": sr[1],
                "b": sr[2],
                "jasnosc": float(jasnosc.mean()),
                "odchylenie_jasnosci": float(jasnosc.std()),
            }
        )
    return pd.DataFrame(wiersze)


def sprawdzian_k4(karta: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    mediany = karta.groupby("warunki")["jasnosc"].median()
    prog = float(mediany.mean())
    jasniejsze = mediany.idxmax()
    przypisane = np.where(karta["jasnosc"] > prog, jasniejsze, mediany.idxmin())
    trafne = float((przypisane == karta["warunki"]).mean())
    tab = (
        karta.groupby("warunki")
        .agg(
            zdjecia=("jasnosc", "size"),
            jasnosc_min=("jasnosc", "min"),
            jasnosc_mediana=("jasnosc", "median"),
            jasnosc_max=("jasnosc", "max"),
            r=("r", "mean"),
            g=("g", "mean"),
            b=("b", "mean"),
            odchylenie_w_kwadracie_mediana=("odchylenie_jasnosci", "median"),
            odchylenie_w_kwadracie_max=("odchylenie_jasnosci", "max"),
        )
        .reset_index()
    )
    tab["trafnie_przypisane"] = [
        float((przypisane[(karta["warunki"] == w).to_numpy()] == w).mean()) for w in tab["warunki"]
    ]
    return tab, {"prog_jasnosci": prog, "trafnie_przypisane": trafne, "obalil": trafne < PROG_K4}


# --------------------------------------------------------------------------------------------------------------------
# Siatka przykładów
# --------------------------------------------------------------------------------------------------------------------


def wybierz_przyklady(trening: pd.DataFrame) -> pd.DataFrame:
    """Po jednym losowym zdjęciu treningu z każdej linii w każdej klasie (ziarno `ZIARNO`)."""
    rng = np.random.default_rng(ZIARNO)
    wybrane = []
    for klasa in KLASY:
        for linia in ["1", "2", "3"]:
            kandydaci = trening[(trening["klasa"] == klasa) & (trening["linia"] == linia)].sort_values("id_zdjecia")
            wybrane.append(kandydaci.iloc[int(rng.integers(len(kandydaci)))])
    return pd.DataFrame(wybrane).reset_index(drop=True)


def rysuj_siatke(przyklady: pd.DataFrame, udzial_linii_1_wad: float, sciezka: Path) -> None:
    fig, osie = plt.subplots(len(KLASY), 3, figsize=(10.2, 23.2), dpi=125)
    for i, klasa in enumerate(KLASY):
        for j, linia in enumerate(["1", "2", "3"]):
            r = przyklady[(przyklady["klasa"] == klasa) & (przyklady["linia"] == linia)].iloc[0]
            ax = osie[i, j]
            ax.imshow(zdjecia.wczytaj_rgb(r["sciezka"]))
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_title(f"{r['id_zdjecia']} · {r['rodzina_kolekcji']} {r['format']}", fontsize=9)
            if i == 0:
                ax.text(
                    0.5,
                    1.17,
                    f"Linia {linia} · {r['warunki']} · kamera {r['kamera']}",
                    transform=ax.transAxes,
                    ha="center",
                    fontsize=12,
                    fontweight="bold",
                )
            if j == 0:
                ax.set_ylabel(NAZWY_KLAS[klasa], fontsize=13, fontweight="bold")
    fig.suptitle("Glazurex: przykładowe zdjęcia płytek ze zbioru treningowego", fontsize=15, y=0.995)
    fig.text(
        0.01,
        0.004,
        "Po jednym losowym zdjęciu (ziarno 2026) z każdej linii w każdej klasie, tylko zbiór treningowy. Dobór po linii"
        " pokazuje oba oświetlenia,\nale nie proporcje: w treningu"
        f" {_proc(udzial_linii_1_wad)} zdjęć wad pochodzi z linii 1 (docs/c3_zbiory.md, tabela 4). Szary kwadrat"
        " w lewym dolnym rogu to karta szarości 18%.\nKod: api/api/ai/wady_model/evals/c3_zbiory.py.",
        fontsize=9,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0.025, 1, 0.985), h_pad=1.2)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="png", metadata={"Software": None})
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------------
# Werdykty i zapis
# --------------------------------------------------------------------------------------------------------------------


def sprawdziany_metadanych(w: dict[str, pd.DataFrame], pliki: pd.DataFrame) -> dict[str, dict]:
    razem = pliki[pliki["zbior"] == "razem"].iloc[0]
    z1 = int(
        razem["powtorzone_id"]
        + razem["wiersze_bez_pliku"]
        + razem["wiersze_w_innym_katalogu"]
        + razem["pliki_bez_wiersza"]
    )
    etyk = w["13a_etykiety_w_zbiorach"].set_index("zbior")
    z_etykieta = etyk.drop(index="pula")
    z3 = int(
        (z_etykieta["zdjecia"] - z_etykieta["z_etykieta"]).sum()
        + etyk.loc["pula", "z_etykieta"]
        + (etyk.loc["pula", "zdjecia"] - etyk.loc["pula", "ze_strumieniem"])
        + z_etykieta["ze_strumieniem"].sum()
    )
    kryt = w["13b_krytyczna"]
    kryt6 = kryt[kryt["klasa"].isin(KLASY)]
    z4 = int(kryt6.loc[kryt6["krytyczna"] != kryt6["klasa"].isin(KRYTYCZNE), "zdjecia"].sum())
    p = w["13c_partie"].iloc[0]
    z5 = int(
        (p["zdjecia"] - p["z_partia_w_erp"])
        + p["niezgodne_z_erp"]
        + (p["zdjecia"] - p["z_godzina_w_mes"])
        + p["niezgodne_z_mes"]
    )
    lw = w["13d_linia_warunki"]
    z6 = int(((lw["rozne_warunki"] > 1) | (lw["rozne_kamery"] > 1)).sum())
    z7 = int(razem["pliki_z_kopia_w_zbiorze"] + razem["pliki_z_kopia_w_innym_zbiorze"])
    wspolne = _zbior_sortuj(w["14_partie_wspolne"])
    z8 = {r.zbior: int(r.z_partii_treningu) for r in wspolne.itertuples()}
    return {
        "Z1": {"niezgodnosci": z1, "werdykt": _werdykt(z1 > 0)},
        "Z2": {
            "inne_pliki": int(razem["inne_niz_jpeg_320_rgb"]),
            "werdykt": _werdykt(razem["inne_niz_jpeg_320_rgb"] > 0),
        },
        "Z3": {"wyjatki": z3, "werdykt": _werdykt(z3 > 0)},
        "Z4": {"niezgodne": z4, "werdykt": _werdykt(z4 > 0)},
        "Z5": {"niezgodne_albo_bez_partii": z5, "werdykt": _werdykt(z5 > 0)},
        "Z6": {"linie_z_kilkoma_warunkami_albo_kamerami": z6, "werdykt": _werdykt(z6 > 0)},
        "Z7": {"pliki_z_kopia": z7, "werdykt": _werdykt(z7 > 0)},
        "Z8": {zbior: {"zdjecia_z_partii_treningu": n, "werdykt": _werdykt(n > 0)} for zbior, n in z8.items()},
    }


def _tabela_k1(k1: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Kolumna": k1["kolumna"],
            "Wartości": k1["wartosci"],
            "V Craméra": [_liczba(v, 3) for v in k1["v"]],
            "V po permutacji: mediana": [_liczba(v, 3) for v in k1["v_permutacje_mediana"]],
            "V po permutacji: 99. percentyl": [_liczba(v, 3) for v in k1["v_permutacje_p99"]],
            "Permutacje z V ≥ danych": k1["permutacje_z_v_nie_mniejszym"],
            "p": [_liczba(v, 3) for v in k1["p"]],
            "Werdykt": [_werdykt(o) for o in k1["obalil"]],
        }
    )


def _tabela_k2(k2: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Klasa": k2["klasa"],
            "Odrzuty MES": k2["odrzuty_mes"],
            "MES: linia 1": [_proc(v) for v in k2["mes_linia_1"]],
            "MES: linia 2": [_proc(v) for v in k2["mes_linia_2"]],
            "MES: linia 3": [_proc(v) for v in k2["mes_linia_3"]],
            "Zdjęcia w treningu": k2["zdjecia"],
            "Zdjęcia: linia 1": [_proc(v) for v in k2["zdjecia_linia_1"]],
            "Zdjęcia: linia 2": [_proc(v) for v in k2["zdjecia_linia_2"]],
            "Zdjęcia: linia 3": [_proc(v) for v in k2["zdjecia_linia_3"]],
            "Różnica linii 1 (pp)": [_liczba(v, 1) for v in k2["roznica_pp"]],
            "Werdykt": [_werdykt(o) for o in k2["obalil"]],
        }
    )


def _tabela_odrzutow(t: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Linia": t["linia"],
            "Płytki (MES)": t["plytki_mes"],
            "Odrzuty z 5 typów wad (MES)": t["odrzuty_mes"],
            "Odsetek odrzutów (MES)": [_proc(v, 2) for v in t["odsetek_odrzutow_mes"]],
            "Zdjęcia w treningu": t["zdjecia"],
            "Zdjęcia wad": t["zdjecia_wad"],
            "Odsetek wad na zdjęciach": [_proc(v) for v in t["odsetek_wad_na_zdjeciach"]],
        }
    )


def _tabela_k3(k3: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Linia": k3["linia"],
            "Zdjęcia": k3["zdjecia"],
            "Zdjęcia wad": k3["zdjecia_wad"],
            "Kolekcje": k3["kolekcje"],
            "V Craméra klasa × kolekcja": [_liczba(v, 3) for v in k3["v"]],
            "V po permutacji: 99. percentyl": [_liczba(v, 3) for v in k3["v_permutacje_p99"]],
            "p": [_liczba(v, 3) for v in k3["p"]],
            "Werdykt": [_werdykt(o) for o in k3["obalil"]],
        }
    )


def _tabela_k4(k4: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Warunki": k4["warunki"],
            "Zdjęcia": k4["zdjecia"],
            "Jasność karty: min": [_liczba(v, 1) for v in k4["jasnosc_min"]],
            "Jasność karty: mediana": [_liczba(v, 1) for v in k4["jasnosc_mediana"]],
            "Jasność karty: max": [_liczba(v, 1) for v in k4["jasnosc_max"]],
            "Średni kolor karty (R; G; B)": [
                f"{_liczba(r, 1)}; {_liczba(g, 1)}; {_liczba(b, 1)}" for r, g, b in zip(k4["r"], k4["g"], k4["b"])
            ],
            "Odchylenie jasności w kwadracie: mediana": [_liczba(v, 1) for v in k4["odchylenie_w_kwadracie_mediana"]],
            "Odchylenie jasności w kwadracie: max": [_liczba(v, 1) for v in k4["odchylenie_w_kwadracie_max"]],
            "Reguła progu: trafnie": [_proc(v) for v in k4["trafnie_przypisane"]],
        }
    )


def _tabela_kolumny(df: pd.DataFrame, nazwy: dict[str, str]) -> pd.DataFrame:
    return df.rename(columns=nazwy)


def main() -> None:
    con = polacz()
    w = {nazwa: con.execute(sql).df() for nazwa, sql in ZAPYTANIA.items()}
    trening = w["8_trening"]

    pliki, opisy = przeglad_plikow(w["12_metadane_plikow"])
    karta = statystyki_karty(trening)
    k1 = sprawdzian_k1(trening)
    k2 = sprawdzian_k2(w["9_mes_linie"], trening)
    k3 = sprawdzian_k3(trening)
    k4_tab, k4 = sprawdzian_k4(karta)
    odrzuty = odrzuty_mes_w_liniach(w["9_mes_linie"], trening)
    przyklady = wybierz_przyklady(trening)
    udzial_linii_1_wad = float(k2.loc[k2["klasa"] == "wady razem", "zdjecia_linia_1"].iloc[0])
    rysuj_siatke(przyklady, udzial_linii_1_wad, SCIEZKA_SIATKI)

    werdykty = sprawdziany_metadanych(w, pliki)
    werdykty["K1"] = {r.kolumna: {"v": r.v, "p": r.p, "werdykt": _werdykt(r.obalil)} for r in k1.itertuples()}
    werdykty["K2"] = {r.klasa: {"roznica_pp": r.roznica_pp, "werdykt": _werdykt(r.obalil)} for r in k2.itertuples()}
    werdykty["K3"] = {f"linia {r.linia}": {"v": r.v, "p": r.p, "werdykt": _werdykt(r.obalil)} for r in k3.itertuples()}
    werdykty["K4"] = {**k4, "werdykt": _werdykt(k4["obalil"])}

    okres_mes = f"{w['9_mes_linie']['od'].iloc[0]} – {w['9_mes_linie']['do'].iloc[0]}"
    tabele = {
        "Tabela 2. Zbiory zdjęć": tabela_zbiorow(w["2_zbiory"]),
        "Tabela 3. Zdjęcia w zbiorach i klasach": tabela_klas(w["3_klasy"]),
        "Tabela 4a. Trening: linia, oświetlenie i kamera w klasach": tabela_rozkladu(
            w["4a_trening_linia"], "klasa", KLASY, True
        ),
        "Tabela 4b. Trening: warunki oświetlenia w klasach": tabela_rozkladu(
            w["4b_trening_warunki"], "klasa", KLASY, True
        ),
        "Tabela 5. Trening: zmiana w klasach": tabela_rozkladu(w["5_trening_zmiana"], "klasa", KLASY, True),
        "Tabela 6a. Trening: kolekcja w klasach": tabela_rozkladu(w["6_trening_kolekcja"], "klasa", KLASY, True),
        "Tabela 6b. Trening: na których liniach jest kolekcja": _tabela_kolumny(
            w["6b_kolekcja_linie"].sort_values("rodzina_kolekcji"), {"rodzina_kolekcji": "Kolekcja", "linie": "Linie"}
        ),
        "Tabela 7a. Zbiory: linia, oświetlenie i kamera (bez podziału na klasę)": tabela_rozkladu(
            w["7a_zbiory_linia"], "zbior", ZBIORY, False
        ),
        "Tabela 7b. Zbiory: zmiana (bez podziału na klasę)": tabela_rozkladu(
            w["7b_zbiory_zmiana"], "zbior", ZBIORY, False
        ),
        "Tabela 7c. Zbiory: kolekcja (bez podziału na klasę)": tabela_rozkladu(
            w["7c_zbiory_kolekcja"], "zbior", ZBIORY, False
        ),
        "Tabela 8. Trening: siła związku klasy z warunkami zdjęcia (sprawdzian K1)": _tabela_k1(k1),
        f"Tabela 9a. Linie wśród zdjęć wad w treningu a odrzuty na sortowni w MES {okres_mes} (sprawdzian K2)": (
            _tabela_k2(k2)
        ),
        "Tabela 9b. Odsetek odrzutów w MES i odsetek wad na zdjęciach treningu w każdej linii": _tabela_odrzutow(
            odrzuty
        ),
        "Tabela 10. Trening: klasa a kolekcja w obrębie jednej linii (sprawdzian K3)": _tabela_k3(k3),
        "Tabela 11. Trening: karta szarości według warunków oświetlenia (sprawdzian K4)": _tabela_k4(k4_tab),
        "Tabela 12. Pliki zdjęć a metadane (sprawdziany Z1, Z2, Z7)": _tabela_kolumny(
            pliki,
            {
                "zbior": "Zbiór",
                "wiersze_metadanych": "Wiersze metadanych",
                "powtorzone_id": "Powtórzone id",
                "pliki_w_katalogu": "Pliki w katalogu",
                "wiersze_bez_pliku": "Wiersze bez pliku",
                "wiersze_w_innym_katalogu": "Plik w innym katalogu",
                "pliki_bez_wiersza": "Pliki bez wiersza",
                "inne_niz_jpeg_320_rgb": "Inne niż JPEG 320×320 RGB",
                "pliki_z_kopia_w_zbiorze": "Z identyczną kopią w zbiorze",
                "pliki_z_kopia_w_innym_zbiorze": "Z identyczną kopią w innym zbiorze",
            },
        ),
        "Tabela 13a. Etykiety, strumień i źródło etykiety w zbiorach (sprawdzian Z3)": _tabela_kolumny(
            w["13a_etykiety_w_zbiorach"],
            {
                "zbior": "Zbiór",
                "zdjecia": "Zdjęcia",
                "z_etykieta": "Z etykietą",
                "ze_strumieniem": "Ze strumieniem",
                "ze_zrodlem_etykiety": "Ze źródłem etykiety",
                "z_polem_krytyczna": "Z polem krytyczna",
            },
        ),
        "Tabela 13b. Klasa a pole krytyczna (sprawdzian Z4)": _tabela_kolumny(
            w["13b_krytyczna"], {"klasa": "Klasa", "krytyczna": "Krytyczna", "zdjecia": "Zdjęcia"}
        ),
        "Tabela 13c. Partia zdjęcia w ERP i MES (sprawdzian Z5)": _tabela_kolumny(
            w["13c_partie"],
            {
                "zdjecia": "Zdjęcia",
                "z_partia_w_erp": "Z partią w erp_partie",
                "niezgodne_z_erp": "Linia, zmiana, kolekcja albo format inne niż w erp_partie",
                "z_godzina_w_mes": "Z godziną w mes_sortownia_godz",
                "niezgodne_z_mes": "Partia albo zmiana inna niż w MES",
            },
        ),
        "Tabela 13d. Linia, warunki oświetlenia i kamera (sprawdzian Z6)": _tabela_kolumny(
            w["13d_linia_warunki"],
            {
                "linia": "Linia",
                "rozne_warunki": "Różne warunki",
                "warunki": "Warunki",
                "rozne_kamery": "Różne kamery",
                "kamera": "Kamera",
                "zdjecia": "Zdjęcia",
            },
        ),
        "Tabela 14. Zdjęcia z partii, z których są też zdjęcia treningowe (sprawdzian Z8)": _tabela_kolumny(
            _zbior_sortuj(w["14_partie_wspolne"]),
            {
                "zbior": "Zbiór",
                "zdjecia": "Zdjęcia",
                "z_partii_treningu": "Zdjęcia z partii obecnej w treningu",
                "partie": "Partie",
                "partie_wspolne": "Partie wspólne z treningiem",
            },
        ),
        "Siatka przykładów (docs/img/c3_przyklady.png)": przyklady[
            ["klasa", "linia", "id_zdjecia", "warunki", "kamera", "rodzina_kolekcji", "format"]
        ],
    }

    zapis = {
        "sprawdziany": werdykty,
        "k4_prog_jasnosci": k4["prog_jasnosci"],
        **{nazwa: _na_json(df) for nazwa, df in w.items() if nazwa not in ("8_trening", "12_metadane_plikow")},
        "k1": _na_json(k1),
        "k2": _na_json(k2),
        "k3": _na_json(k3),
        "k4": _na_json(k4_tab),
        "odrzuty_mes_w_liniach": _na_json(odrzuty),
        "pliki": _na_json(pliki),
        "przyklady": _na_json(przyklady.drop(columns=["sciezka"])),
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tekst = ["# Tabele raportu docs/c3_zbiory.md (generuje api/api/ai/wady_model/evals/c3_zbiory.py)", ""]
    for tytul, df in tabele.items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(werdykty, ensure_ascii=False, indent=1), "```", ""]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    print("\n".join(tekst))
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}\nTabele: {SCIEZKA_TABEL}\nSiatka: {SCIEZKA_SIATKI}")


if __name__ == "__main__":
    main()
