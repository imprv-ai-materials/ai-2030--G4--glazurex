"""C4: dane z kamer nad dokami: klipy, klatki i ich metadane (raport `docs/c4_dane.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dane

Skrypt niczego nie trenuje. Wykonuje zapytania z `ZAPYTANIA` (numery jak tabele w raporcie), przegląda wszystkie
pliki w `data/wideo/` przez adapter `api.adapters.pliki.wideo` (nagłówki klipów, odczyt wszystkich klatek każdego
klipu, nagłówki i skróty MD5 klatek JPEG), liczy werdykty sprawdzianów, rysuje siatkę przykładów
`docs/img/c4_przyklady.jpg`, zapisuje wyniki do `wyniki_c4_dane.json` i tabele do `tabele_c4_dane.md` obok tego pliku.
W `data/` ani w bazie niczego nie zapisuje (połączenie tylko do odczytu).

Prawdy do oceny końcowej skrypt nie otwiera: ani `zamkniete.klipy_test_gt`, ani anotacji `test_noc/labels/`
i `test_noc/coco.json` (adapter tego nie pozwala). Klipy testowe to klipy z `klipy_metadane` bez wiersza
w `klipy_walidacja_gt`; z tej tabeli skrypt czyta tylko `id_klipu`. Klipy testowe i klatki `test_noc` służą tylko
do oceny wersji (CLAUDE.md, zasada 1), a część `test` podziału grupowego `klatki_anotacja` traktuję tak samo: liczę
w nich pliki, czytam nagłówki i metadane, ale nie liczę statystyk pikseli i nie biorę z nich przykładów do siatki.
Z `zespol_coco.json` skrypt czyta tylko opisy klatek (`images`), bez ramek.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Progi zapisałem po zapytaniach rozpoznawczych (liczba klipów
w oświetleniu i typie operacji, liczności podziału grupowego i gęstości `klatki_v1`, numery klipów walidacyjnych),
więc są słabsze niż progi ustalone przed spojrzeniem na dane.

- W1. Każdy wiersz `klipy_metadane` ma dokładnie jeden plik MP4 w `data/wideo/klipy/`, a każdy plik MP4 ma dokładnie
  jeden wiersz. Próg: choć jedna niezgodność albo powtórzony `id_klipu`.
- W2. Każdy klip to H.264, 640 × 360 px, 15 fps (data/README.md); liczba klatek w nagłówku, liczba klatek odczytanych
  z pliku i kolumna `klatek` są równe, a `klatek` / 15 różni się od `czas_s` najwyżej o 0,05 s (zaokrąglenie do
  0,1 s). Próg: choć jeden klip inny.
- W3. Klip i operacja WMS wskazują się nawzajem (`klipy_metadane.nr_operacji`, `wms_operacje.id_klipu`) i mają ten
  sam typ, dok oraz liczby palet i kartonów według dokumentu i wpisane. Próg: choć jedna niezgodność.
- W4. Klip jest krótszy niż jego operacja w WMS (data/README.md). Próg: choć jeden klip dłuższy niż
  `data_czas_koniec` − `data_czas_start`.
- W5. Oświetlenie klipu odpowiada porze operacji (data/README.md). Sprawdzian: godzina rozpoczęcia operacji w WMS
  (czas lokalny). Próg: choć jeden klip `noc` z operacją rozpoczętą między 10:00 a 15:59 albo choć jeden klip `dzien`
  lub `pod_slonce` rozpoczęty między 0:00 a 3:59 (w Polsce o tych porach przez cały rok jest odpowiednio jasno
  i ciemno). `mokra_posadzka` opisuje posadzkę, nie porę, więc jej nie oceniam.
- W6. Linia licząca leży w kadrze klipu (0-640 × 0-360 px), a `kierunek_do_hali` to (0, 1) w każdym klipie
  (data/README.md). Próg: choć jeden wyjątek.
- W7. Walidacja (40 klipów z `klipy_walidacja_gt`) ma każde z czterech oświetleń i oba typy operacji. Próg: brak
  któregokolwiek.
- W8. Każda klatka (`klatki_v1`, `klatki_anotacja`, `test_noc`) to JPEG 1280 × 720 px w RGB (data/README.md),
  a wymiary w COCO zespołu zgadzają się z plikiem. Próg: choć jedna inna.
- W9. Zbiory klatek są kompletne: `klatki_v1` ma po jednym wierszu `liczby_obiektow` na plik; każda klatka
  `klatki_anotacja` ma jeden plik YOLO TXT i jeden opis w COCO zespołu, jej nagranie (przedrostek nazwy) jest
  w `podzial_grupowy` w dokładnie jednej części, a każde nagranie z podziału ma klatki; każda klatka `test_noc` ma
  plik anotacji o tej samej nazwie (sprawdzam same nazwy). Próg: choć jedna niezgodność.
- W10. Żaden klip ani żadna klatka nie powtarza się bajt w bajt (MD5) w zbiorze ani między zbiorami. Próg: choć jedna
  para.
- W11. `liczby_obiektow` jest spójna: `obiektow` = `palety` + `kartony`, a `gestosc` odpowiada `obiektow` (≤ 5, 6-15,
  > 15). Próg: choć jeden wyjątek.
- W12. Część treningowa `klatki_anotacja` ma każde z czterech oświetleń, które są w klipach. Próg: brak
  któregokolwiek.
- W13. Klipy to próba operacji WMS podobna do całości: udział przyjęć (PZ), udział operacji, w których magazynier
  wpisał inne liczby niż dokument, i udział operacji ze sporem z przewoźnikiem (`wms_spory`) nie różnią się od
  wszystkich operacji WMS. Sprawdzian: dwustronny dokładny test dwumianowy liczby klipów z cechą wobec udziału cechy
  we wszystkich operacjach. Próg: p < 0,01 (werdykt osobno dla każdej cechy).
- K1. Oświetlenie `noc` widać w pikselach: klatki nocne są ciemniejsze niż dzienne. Sprawdzian: średnia jasność
  klatki w dwóch źródłach: klatki części treningowej `klatki_anotacja` (oświetlenie z COCO zespołu) i klipy
  walidacyjne (mediana jasności klatek co 1 s); reguła: próg w połowie między medianami `noc` i `dzien`. Próg
  obalenia: w którymkolwiek źródle mediana `noc` nie jest niższa niż `dzien` albo reguła przypisuje właściwe
  oświetlenie mniej niż 90% klatek (klipów) `noc` i `dzien`.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import binomtest  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.adapters.pliki import wideo  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_dane.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_dane.md"
SCIEZKA_SIATKI = KATALOG_GLOWNY / "docs" / "img" / "c4_przyklady.jpg"

OSWIETLENIA = ["dzien", "noc", "pod_slonce", "mokra_posadzka"]
TYPY = ["PZ", "WZ"]
PODZIALY_KLIPOW = ["walidacja", "test"]
PODZIALY_KLATEK = ["trening", "walidacja", "test"]
GESTOSCI = ["<=5", "6-15", ">15"]
# Parametry z data/README.md, które sprawdzają W2, W6 i W8.
KODEK = "h264"
KLIP_SZEROKOSC, KLIP_WYSOKOSC, FPS = 640, 360, 15
KLATKA_SZEROKOSC, KLATKA_WYSOKOSC = 1280, 720
TOLERANCJA_CZASU_S = 0.05 + 1e-9
# Jasność klipu: jedna klatka na sekundę (co 15. klatka), mediana z tych klatek.
CO_ILE_KLATEK = FPS
ZIARNO = 2026
PROG_P = 0.01
PROG_K1 = 0.90

ZBIORY_KLATEK = {
    "klatki_v1": ("klatki_v1", "*.jpg"),
    "klatki_anotacja": ("klatki_anotacja/images", "*.jpg"),
    "test_noc": ("test_noc/images", "*.jpg"),
}

# Klipy testowe = klipy bez wiersza w klipy_walidacja_gt; z tej tabeli czytamy tylko id_klipu, a tabeli
# zamkniete.klipy_test_gt nie otwieramy wcale.
KLIPY_SQL = """
WITH klipy AS (
    SELECT m.*, CASE WHEN w.id_klipu IS NULL THEN 'test' ELSE 'walidacja' END AS podzial
    FROM klipy_metadane m
    LEFT JOIN (SELECT id_klipu FROM klipy_walidacja_gt) w ON w.id_klipu = m.id_klipu
)"""

ZAPYTANIA: dict[str, str] = {
    "2_klipy": f"""{KLIPY_SQL}
SELECT id_klipu, sciezka, podzial, typ, oswietlenie, id_doku, czas_s, fps, klatek,
       linia_x1, linia_y1, linia_x2, linia_y2
FROM klipy
ORDER BY id_klipu
""",
    "3a_klipy_parametry": f"""{KLIPY_SQL}
SELECT coalesce(podzial, typ, 'razem') AS grupa,
       count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       string_agg(DISTINCT fps::VARCHAR, ', ') AS fps,
       min(klatek) AS klatek_min,
       median(klatek) AS klatek_mediana,
       max(klatek) AS klatek_max,
       min(czas_s) AS czas_min,
       quantile_cont(czas_s, 0.25) AS czas_p25,
       median(czas_s) AS czas_mediana,
       quantile_cont(czas_s, 0.75) AS czas_p75,
       max(czas_s) AS czas_max,
       sum(czas_s) / 60 AS minut_nagran,
       count(*) FILTER (WHERE czas_s BETWEEN 30 AND 120) AS klipy_30_120
FROM klipy
GROUP BY GROUPING SETS ((podzial), (typ), ())
""",
    "3b_klipy_dlugosc": f"""{KLIPY_SQL}
SELECT podzial,
       CASE WHEN czas_s < 30 THEN 'poniżej 30 s'
            WHEN czas_s < 60 THEN '30-60 s'
            WHEN czas_s < 90 THEN '60-90 s'
            WHEN czas_s <= 120 THEN '90-120 s'
            ELSE 'powyżej 120 s' END AS wartosc,
       count(*) AS klipy
FROM klipy
GROUP BY ALL
ORDER BY ALL
""",
    "3c_doki_typ": f"""{KLIPY_SQL}
SELECT typ,
       count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       array_to_string(list_sort(list_distinct(list(id_doku))), ', ') AS numery_dokow,
       count(DISTINCT id_doku) FILTER (WHERE podzial = 'walidacja') AS doki_w_walidacji
FROM klipy
GROUP BY 1
ORDER BY 1
""",
    "4_oswietlenie_typ": f"""{KLIPY_SQL}
SELECT podzial, oswietlenie, typ, count(*) AS klipy
FROM klipy
GROUP BY ALL
ORDER BY ALL
""",
    "5a_oswietlenie_godzina": f"""{KLIPY_SQL}
SELECT k.oswietlenie,
       CASE WHEN hour(o.data_czas_start) < 4 THEN '00:00-03:59'
            WHEN hour(o.data_czas_start) < 10 THEN '04:00-09:59'
            WHEN hour(o.data_czas_start) < 16 THEN '10:00-15:59'
            WHEN hour(o.data_czas_start) < 20 THEN '16:00-19:59'
            ELSE '20:00-23:59' END AS wartosc,
       count(*) AS klipy
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
GROUP BY ALL
ORDER BY ALL
""",
    "5b_oswietlenie_zakres": f"""{KLIPY_SQL}
SELECT k.oswietlenie,
       count(*) AS klipy,
       left(min(o.data_czas_start::TIME)::VARCHAR, 5) AS najwczesniej,
       left(max(o.data_czas_start::TIME)::VARCHAR, 5) AS najpozniej,
       min(o.data_czas_start)::DATE::VARCHAR AS od,
       max(o.data_czas_start)::DATE::VARCHAR AS "do"
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
GROUP BY 1
ORDER BY 1
""",
    "5c_oswietlenie_miesiac": f"""{KLIPY_SQL}
SELECT month(o.data_czas_start) AS miesiac,
       k.oswietlenie,
       count(*) AS klipy,
       left(min(o.data_czas_start::TIME)::VARCHAR, 5) AS najwczesniej,
       left(max(o.data_czas_start::TIME)::VARCHAR, 5) AS najpozniej
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
WHERE k.oswietlenie IN ('dzien', 'noc')
GROUP BY ALL
ORDER BY ALL
""",
    "5d_w5_wyjatki": f"""{KLIPY_SQL}
SELECT k.id_klipu, k.podzial, k.typ, k.oswietlenie,
       strftime(o.data_czas_start, '%Y-%m-%d %H:%M') AS start_operacji,
       strftime(o.data_czas_koniec, '%Y-%m-%d %H:%M') AS koniec_operacji
FROM klipy k
JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
WHERE (k.oswietlenie = 'noc' AND hour(o.data_czas_start) BETWEEN 10 AND 15)
   OR (k.oswietlenie IN ('dzien', 'pod_slonce') AND hour(o.data_czas_start) BETWEEN 0 AND 3)
ORDER BY o.data_czas_start
""",
    "6a_klipy_wms": f"""{KLIPY_SQL},
pary AS (
    SELECT k.*,
           o.nr_operacji AS nr_wms,
           o.id_klipu AS klip_wms,
           o.typ AS typ_wms,
           o.id_doku AS dok_wms,
           o.palety_wg_dokumentu AS palety_dok_wms,
           o.kartony_wg_dokumentu AS kartony_dok_wms,
           o.palety_wpisane AS palety_wpis_wms,
           o.kartony_wpisane AS kartony_wpis_wms,
           o.data_czas_start,
           epoch(o.data_czas_koniec - o.data_czas_start) AS operacja_s
    FROM klipy k
    LEFT JOIN wms_operacje o ON o.nr_operacji = k.nr_operacji
)
SELECT coalesce(podzial, 'razem') AS grupa,
       count(*) AS klipy,
       count(nr_wms) AS z_operacja_wms,
       count(*) FILTER (WHERE klip_wms = id_klipu) AS operacja_wskazuje_klip,
       count(*) FILTER (WHERE typ_wms = typ AND dok_wms = id_doku) AS typ_i_dok_zgodne,
       count(*) FILTER (WHERE palety_dok_wms = palety_wg_dokumentu AND kartony_dok_wms = kartony_wg_dokumentu
                        AND palety_wpis_wms = palety_wpisane AND kartony_wpis_wms = kartony_wpisane) AS liczby_zgodne,
       count(*) FILTER (WHERE czas_s > operacja_s) AS klipy_dluzsze_niz_operacja,
       min(operacja_s) / 60 AS operacja_min_min,
       median(operacja_s) / 60 AS operacja_mediana_min,
       max(operacja_s) / 60 AS operacja_max_min,
       median(czas_s / operacja_s) AS klip_do_operacji_mediana,
       max(czas_s / operacja_s) AS klip_do_operacji_max,
       min(data_czas_start)::DATE::VARCHAR AS od,
       max(data_czas_start)::DATE::VARCHAR AS "do"
FROM pary
GROUP BY GROUPING SETS ((podzial), ())
""",
    "6b_wms_klipy": """
SELECT count(*) AS operacje_wms_z_klipem,
       count(*) FILTER (WHERE m.id_klipu IS NULL) AS klip_spoza_metadanych,
       count(*) FILTER (WHERE m.nr_operacji <> o.nr_operacji) AS klip_wskazuje_inna_operacje
FROM wms_operacje o
LEFT JOIN klipy_metadane m ON m.id_klipu = o.id_klipu
WHERE o.id_klipu IS NOT NULL
""",
    "7a_liczby_w_klipach": f"""{KLIPY_SQL}
SELECT coalesce(typ, 'razem') AS typ,
       count(*) AS klipy,
       min(palety_wg_dokumentu) AS palety_min,
       median(palety_wg_dokumentu) AS palety_mediana,
       max(palety_wg_dokumentu) AS palety_max,
       sum(palety_wg_dokumentu) AS palety_suma,
       min(kartony_wg_dokumentu) AS kartony_min,
       median(kartony_wg_dokumentu) AS kartony_mediana,
       max(kartony_wg_dokumentu) AS kartony_max,
       sum(kartony_wg_dokumentu) AS kartony_suma,
       count(*) FILTER (WHERE palety_wg_dokumentu = 0) AS klipy_bez_palet,
       count(*) FILTER (WHERE kartony_wg_dokumentu = 0) AS klipy_bez_kartonow,
       count(*) FILTER (WHERE palety_wpisane <> palety_wg_dokumentu) AS palety_wpisane_inne,
       count(*) FILTER (WHERE kartony_wpisane <> kartony_wg_dokumentu) AS kartony_wpisane_inne,
       min(palety_wpisane - palety_wg_dokumentu) AS roznica_palet_min,
       max(palety_wpisane - palety_wg_dokumentu) AS roznica_palet_max,
       min(kartony_wpisane - kartony_wg_dokumentu) AS roznica_kartonow_min,
       max(kartony_wpisane - kartony_wg_dokumentu) AS roznica_kartonow_max
FROM klipy
GROUP BY GROUPING SETS ((typ), ())
""",
    "7b_klipy_a_operacje": """
WITH spory AS (SELECT DISTINCT nr_operacji FROM wms_spory),
operacje AS (
    SELECT m.id_klipu IS NOT NULL AS z_klipem,
           o.typ = 'PZ' AS przyjecie_pz,
           o.palety_wpisane <> o.palety_wg_dokumentu
               OR o.kartony_wpisane <> o.kartony_wg_dokumentu AS wpisane_inne_niz_dokument,
           s.nr_operacji IS NOT NULL AS spor_z_przewoznikiem
    FROM wms_operacje o
    LEFT JOIN klipy_metadane m ON m.nr_operacji = o.nr_operacji
    LEFT JOIN spory s ON s.nr_operacji = o.nr_operacji
)
SELECT cecha,
       count(*) FILTER (WHERE z_klipem) AS klipy,
       count(*) FILTER (WHERE z_klipem AND wartosc) AS klipy_z_cecha,
       count(*) AS operacje,
       count(*) FILTER (WHERE wartosc) AS operacje_z_cecha
FROM (UNPIVOT operacje ON przyjecie_pz, wpisane_inne_niz_dokument, spor_z_przewoznikiem
      INTO NAME cecha VALUE wartosc)
GROUP BY cecha
ORDER BY cecha
""",
    "8_linia": """
SELECT count(*) AS klipy,
       count(DISTINCT id_doku) AS doki,
       count(DISTINCT (linia_x1, linia_y1, linia_x2, linia_y2)) AS rozne_linie,
       min(least(linia_x1, linia_x2)) AS x_min,
       max(greatest(linia_x1, linia_x2)) AS x_max,
       min(least(linia_y1, linia_y2)) AS y_min,
       max(greatest(linia_y1, linia_y2)) AS y_max,
       max(abs(linia_y2 - linia_y1)) AS pochylenie_max_px,
       min(abs(linia_x2 - linia_x1)) AS dlugosc_min_px,
       max(abs(linia_x2 - linia_x1)) AS dlugosc_max_px,
       count(*) FILTER (WHERE least(linia_x1, linia_x2) < 0 OR greatest(linia_x1, linia_x2) > 640
                        OR least(linia_y1, linia_y2) < 0 OR greatest(linia_y1, linia_y2) > 360) AS poza_kadrem,
       string_agg(DISTINCT kierunek_do_hali, ' | ') AS kierunki,
       count(*) FILTER (WHERE kierunek_do_hali <> '0,1') AS inny_kierunek
FROM klipy_metadane
""",
    "9a_klatki_v1": """
SELECT coalesce(gestosc, 'razem') AS gestosc,
       count(*) AS klatki,
       min(obiektow) AS obiektow_min,
       median(obiektow) AS obiektow_mediana,
       max(obiektow) AS obiektow_max,
       sum(palety) AS palety,
       sum(kartony) AS kartony,
       count(*) FILTER (WHERE palety > 0) AS z_paletami,
       count(*) FILTER (WHERE kartony > 0) AS z_kartonami,
       count(*) FILTER (WHERE obiektow <> palety + kartony) AS suma_niezgodna,
       count(*) FILTER (WHERE gestosc <> CASE WHEN obiektow <= 5 THEN '<=5'
                                              WHEN obiektow <= 15 THEN '6-15'
                                              ELSE '>15' END) AS gestosc_niezgodna
FROM liczby_obiektow
GROUP BY GROUPING SETS ((gestosc), ())
""",
    "9b_pliki_v1": """
SELECT plik, gestosc FROM liczby_obiektow ORDER BY plik
""",
    "10_podzial_grupowy": """
SELECT id_klipu, podzial FROM podzial_grupowy ORDER BY id_klipu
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


def _z_udzialem(n: int, razem: int) -> str:
    return f"{_liczba(n)} ({_proc(n / razem)})" if razem else _liczba(n)


def tabela_md(df: pd.DataFrame) -> str:
    naglowek = "| " + " | ".join(str(k) for k in df.columns) + " |"
    linia = "|" + "---|" * len(df.columns)
    wiersze = ["| " + " | ".join(w if isinstance(w, str) else _liczba(w) for w in r) + " |" for r in df.to_numpy()]
    return "\n".join([naglowek, linia, *wiersze])


def _na_json(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False, date_format="iso"))


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _nazwa(sciezka: str) -> str:
    return sciezka.rsplit("/", 1)[-1]


def _nagranie(nazwa: str) -> str:
    """Nagranie klatki z nazwy pliku: `KA-001_f0035.jpg` → `KA-001` (klatki_v1 nie mają numeru nagrania)."""
    return nazwa.split("_f", 1)[0] if "_f" in nazwa else ""


# --------------------------------------------------------------------------------------------------------------------
# Pliki: klipy i klatki
# --------------------------------------------------------------------------------------------------------------------


def przeglad_klipow(klipy: pd.DataFrame) -> pd.DataFrame:
    """Nagłówek, liczba odczytanych klatek i MD5 każdego pliku MP4 zestawione z wierszami `klipy_metadane`."""
    na_dysku = wideo.pliki("klipy", "*.mp4")
    opisy = []
    for sciezka in na_dysku:
        opis = wideo.naglowek_klipu(sciezka)
        opis["klatek_odczytanych"] = wideo.policz_klatki(sciezka)
        opis["md5"] = wideo.md5_pliku(sciezka)
        opisy.append(opis)
    pliki = pd.DataFrame(opisy).rename(columns={"fps": "fps_naglowek"})
    pliki["id_klipu"] = pliki["sciezka"].map(lambda s: _nazwa(s).removesuffix(".mp4"))
    wynik = klipy.merge(pliki.drop(columns="sciezka"), on="id_klipu", how="outer", indicator=True)
    wynik["w_metadanych"] = wynik["_merge"] != "right_only"
    wynik["plik_istnieje"] = wynik["_merge"] != "left_only"
    return wynik.drop(columns="_merge").sort_values("id_klipu").reset_index(drop=True)


def sprawdz_klipy(przeglad: pd.DataFrame) -> pd.DataFrame:
    """Kolumny prawda/fałsz dla W2 w każdym klipie z plikiem i wierszem metadanych."""
    p = przeglad[przeglad["w_metadanych"] & przeglad["plik_istnieje"]].copy()
    p["kodek_ok"] = p["kodek"] == KODEK
    p["wymiary_ok"] = (p["szerokosc"] == KLIP_SZEROKOSC) & (p["wysokosc"] == KLIP_WYSOKOSC)
    p["fps_ok"] = np.isclose(p["fps_naglowek"], FPS) & (p["fps"] == FPS)
    p["klatki_ok"] = (p["klatek_w_naglowku"] == p["klatek"]) & (p["klatek_odczytanych"] == p["klatek"])
    p["czas_ok"] = (p["klatek"] / FPS - p["czas_s"]).abs() <= TOLERANCJA_CZASU_S
    p["zgodny"] = p[["kodek_ok", "wymiary_ok", "fps_ok", "klatki_ok", "czas_ok"]].all(axis=1)
    return p


def przeglad_klatek() -> pd.DataFrame:
    """Nagłówek, rozmiar i MD5 każdej klatki JPEG w trzech zbiorach klatek."""
    opisy = []
    for zbior, (podkatalog, wzorzec) in ZBIORY_KLATEK.items():
        for sciezka in wideo.pliki(podkatalog, wzorzec):
            opis = wideo.opis_jpeg(sciezka)
            opis["zbior"] = zbior
            opis["nazwa"] = _nazwa(sciezka)
            opis["nagranie"] = _nagranie(opis["nazwa"])
            opisy.append(opis)
    return pd.DataFrame(opisy)


def _bez_pary(a: set[str], b: set[str]) -> tuple[int, int]:
    return len(a - b), len(b - a)


def zestawienie_klatek(
    klatki: pd.DataFrame, coco: pd.DataFrame, podzial: pd.DataFrame, pliki_v1: pd.DataFrame
) -> pd.DataFrame:
    """Niezgodności plików klatek z ich opisami (sprawdzian W9), osobno dla każdego zbioru klatek."""
    wiersze = []

    v1 = set(klatki.loc[klatki["zbior"] == "klatki_v1", "nazwa"])
    tabela_v1 = list(pliki_v1["plik"])
    a, b = _bez_pary(v1, set(tabela_v1))
    wiersze.append(
        {
            "zbior": "klatki_v1",
            "klatki": len(v1),
            "opis": "liczby_obiektow",
            "opisy": len(tabela_v1),
            "klatki_bez_opisu": a,
            "opisy_bez_klatki": b,
            "powtorzone_opisy": len(tabela_v1) - len(set(tabela_v1)),
            "inne_niezgodnosci": 0,
        }
    )

    ka = klatki[klatki["zbior"] == "klatki_anotacja"]
    obrazy = set(ka["nazwa"])
    txt = {_nazwa(s).removesuffix(".txt") + ".jpg" for s in wideo.pliki("klatki_anotacja/labels_zespol", "*.txt")}
    nazwy_coco = list(coco["file_name"])
    a_txt, b_txt = _bez_pary(obrazy, txt)
    a_coco, b_coco = _bez_pary(obrazy, set(nazwy_coco))
    klip_coco_inny = int((coco["id_klipu"] != coco["file_name"].map(_nagranie)).sum())
    nagrania = set(ka["nagranie"])
    podzial_ids = list(podzial["id_klipu"])
    nagrania_bez_podzialu, podzial_bez_klatek = _bez_pary(nagrania, set(podzial_ids))
    wiersze.append(
        {
            "zbior": "klatki_anotacja",
            "klatki": len(obrazy),
            "opis": "YOLO TXT",
            "opisy": len(txt),
            "klatki_bez_opisu": a_txt,
            "opisy_bez_klatki": b_txt,
            "powtorzone_opisy": 0,
            "inne_niezgodnosci": 0,
        }
    )
    wiersze.append(
        {
            "zbior": "klatki_anotacja",
            "klatki": len(obrazy),
            "opis": "COCO zespołu (images)",
            "opisy": len(nazwy_coco),
            "klatki_bez_opisu": a_coco,
            "opisy_bez_klatki": b_coco,
            "powtorzone_opisy": len(nazwy_coco) - len(set(nazwy_coco)),
            "inne_niezgodnosci": klip_coco_inny,
        }
    )
    wiersze.append(
        {
            "zbior": "klatki_anotacja",
            "klatki": len(nagrania),
            "opis": "podzial_grupowy (nagrania)",
            "opisy": len(podzial_ids),
            "klatki_bez_opisu": nagrania_bez_podzialu,
            "opisy_bez_klatki": podzial_bez_klatek,
            "powtorzone_opisy": len(podzial_ids) - len(set(podzial_ids)),
            "inne_niezgodnosci": 0,
        }
    )

    noc = set(klatki.loc[klatki["zbior"] == "test_noc", "nazwa"])
    # Same nazwy plików anotacji; zawartości (prawdy do oceny końcowej) nie otwieramy.
    etykiety = {_nazwa(s).removesuffix(".txt") + ".jpg" for s in wideo.pliki("test_noc/labels", "*.txt")}
    a, b = _bez_pary(noc, etykiety)
    wiersze.append(
        {
            "zbior": "test_noc",
            "klatki": len(noc),
            "opis": "labels (same nazwy plików)",
            "opisy": len(etykiety),
            "klatki_bez_opisu": a,
            "opisy_bez_klatki": b,
            "powtorzone_opisy": 0,
            "inne_niezgodnosci": 0,
        }
    )
    return pd.DataFrame(wiersze)


def klatki_anotacja_z_opisem(klatki: pd.DataFrame, coco: pd.DataFrame, podzial: pd.DataFrame) -> pd.DataFrame:
    """Klatki `klatki_anotacja` z częścią podziału grupowego, oświetleniem i anotatorem z COCO zespołu."""
    ka = klatki[klatki["zbior"] == "klatki_anotacja"]
    opis = coco[["file_name", "oswietlenie", "anotator", "width", "height"]].rename(columns={"file_name": "nazwa"})
    return (
        ka.merge(opis, on="nazwa", how="left")
        .merge(podzial.rename(columns={"id_klipu": "nagranie"}), on="nagranie", how="left")
        .sort_values("nazwa")
        .reset_index(drop=True)
    )


def duplikaty(klipy: pd.DataFrame, klatki: pd.DataFrame) -> pd.DataFrame:
    """Pliki z identyczną kopią (MD5) w tym samym zbiorze i w innym zbiorze (sprawdzian W10)."""
    pliki = pd.concat(
        [
            pd.DataFrame({"zbior": "klipy: " + klipy["podzial"].fillna("bez metadanych"), "md5": klipy["md5"]}),
            klatki[["zbior", "md5"]],
        ],
        ignore_index=True,
    )
    wiersze = []
    for zbior, grupa in pliki.groupby("zbior", sort=False):
        inne = set(pliki.loc[pliki["zbior"] != zbior, "md5"])
        wiersze.append(
            {
                "zbior": zbior,
                "pliki": len(grupa),
                "z_kopia_w_zbiorze": int(grupa["md5"].duplicated(keep=False).sum()),
                "z_kopia_w_innym_zbiorze": int(grupa["md5"].isin(inne).sum()),
            }
        )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany K1 i W13
# --------------------------------------------------------------------------------------------------------------------


def jasnosc_klipow(klipy: pd.DataFrame) -> pd.DataFrame:
    """Mediana jasności klatek co 1 s w każdym klipie (tylko klipy, które dostanie ta funkcja)."""
    wiersze = []
    for r in klipy.itertuples():
        wartosci = [wideo.jasnosc(obraz) for _, obraz in wideo.klatki_klipu(r.sciezka, CO_ILE_KLATEK)]
        wiersze.append({"id_klipu": r.id_klipu, "oswietlenie": r.oswietlenie, "jasnosc": float(np.median(wartosci))})
    return pd.DataFrame(wiersze)


def jasnosc_klatek(klatki: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "nazwa": klatki["nazwa"].to_numpy(),
            "oswietlenie": klatki["oswietlenie"].to_numpy(),
            "jasnosc": [wideo.jasnosc(wideo.wczytaj_rgb(s)) for s in klatki["sciezka"]],
        }
    )


def sprawdzian_k1(jasnosci: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """Jasność w oświetleniach i reguła progu noc/dzień osobno w każdym źródle."""
    tabela, wyniki = [], {}
    for zrodlo, df in jasnosci.items():
        mediany = df.groupby("oswietlenie")["jasnosc"].median()
        prog = (mediany["noc"] + mediany["dzien"]) / 2
        nd = df[df["oswietlenie"].isin(["noc", "dzien"])]
        trafne = ((nd["jasnosc"] < prog) == (nd["oswietlenie"] == "noc")).mean()
        obalil = bool(mediany["noc"] >= mediany["dzien"] or trafne < PROG_K1)
        wyniki[zrodlo] = {"prog": float(prog), "trafnie": float(trafne), "obalil": obalil}
        for osw in OSWIETLENIA:
            g = df.loc[df["oswietlenie"] == osw, "jasnosc"]
            tabela.append(
                {
                    "zrodlo": zrodlo,
                    "oswietlenie": osw,
                    "n": len(g),
                    "min": g.min() if len(g) else np.nan,
                    "mediana": g.median() if len(g) else np.nan,
                    "max": g.max() if len(g) else np.nan,
                    "prog": prog if osw in ("noc", "dzien") else np.nan,
                    "trafnie": trafne if osw in ("noc", "dzien") else np.nan,
                }
            )
    return pd.DataFrame(tabela), wyniki


def sprawdzian_w13(cechy: pd.DataFrame) -> pd.DataFrame:
    """Dokładny test dwumianowy udziału cechy w klipach wobec udziału we wszystkich operacjach WMS."""
    wynik = cechy.copy()
    wynik["udzial_klipy"] = wynik["klipy_z_cecha"] / wynik["klipy"]
    wynik["udzial_operacje"] = wynik["operacje_z_cecha"] / wynik["operacje"]
    wynik["p"] = [
        binomtest(int(r.klipy_z_cecha), int(r.klipy), float(r.udzial_operacje)).pvalue for r in wynik.itertuples()
    ]
    wynik["obalil"] = wynik["p"] < PROG_P
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Siatka przykładów
# --------------------------------------------------------------------------------------------------------------------


def wybierz_przyklady(klipy: pd.DataFrame, ka: pd.DataFrame, v1: pd.DataFrame) -> list[dict]:
    """Sześć klatek: po jednej z klipu walidacyjnego w każdym oświetleniu (środkowa klatka losowego klipu; typ operacji
    na przemian PZ i WZ, żeby siatka pokazała oba), jedna losowa klatka `klatki_v1` z gęstością > 15 i jedna losowa
    klatka części treningowej `klatki_anotacja`."""
    rng = np.random.default_rng(ZIARNO)
    wybrane = []
    for i, osw in enumerate(OSWIETLENIA):
        kandydaci = klipy[(klipy["podzial"] == "walidacja") & (klipy["oswietlenie"] == osw)].sort_values("id_klipu")
        if (kandydaci["typ"] == TYPY[i % 2]).any():
            kandydaci = kandydaci[kandydaci["typ"] == TYPY[i % 2]]
        if len(kandydaci):
            r = kandydaci.iloc[int(rng.integers(len(kandydaci)))]
            wybrane.append(
                {
                    "rodzaj": "klip",
                    "id": r["id_klipu"],
                    "sciezka": r["sciezka"],
                    "nr_klatki": int(r["klatek"]) // 2,
                    "klatek": int(r["klatek"]),
                    "typ": r["typ"],
                    "oswietlenie": osw,
                    "linia": [float(r[k]) for k in ("linia_x1", "linia_y1", "linia_x2", "linia_y2")],
                }
            )
        else:  # w walidacji nie ma klipu w tym oświetleniu: klatka treningowa klatki_anotacja w tym oświetleniu
            kandydaci = ka[(ka["podzial"] == "trening") & (ka["oswietlenie"] == osw)].sort_values("nazwa")
            r = kandydaci.iloc[int(rng.integers(len(kandydaci)))]
            wybrane.append({"rodzaj": "klatki_anotacja", "id": r["nazwa"], "sciezka": r["sciezka"], "oswietlenie": osw})
    gesta = v1[v1["gestosc"] == ">15"].sort_values("nazwa")
    r = gesta.iloc[int(rng.integers(len(gesta)))]
    wybrane.append({"rodzaj": "klatki_v1", "id": r["nazwa"], "sciezka": r["sciezka"], "gestosc": r["gestosc"]})
    trening = ka[ka["podzial"] == "trening"].sort_values("nazwa")
    r = trening.iloc[int(rng.integers(len(trening)))]
    wybrane.append(
        {"rodzaj": "klatki_anotacja", "id": r["nazwa"], "sciezka": r["sciezka"], "oswietlenie": r["oswietlenie"]}
    )
    return wybrane


def _opis_panelu(p: dict) -> str:
    if p["rodzaj"] == "klip":
        sekunda = _liczba(p["nr_klatki"] / FPS, 1)
        return (
            f"{p['id']} · klip walidacyjny · {p['typ']} · {p['oswietlenie']}\n"
            f"klatka {p['nr_klatki']} z {p['klatek']} ({sekunda} s), 640 × 360"
        )
    if p["rodzaj"] == "klatki_v1":
        return (
            f"{p['id'].removesuffix('.jpg')} · klatki_v1 · gęstość {p['gestosc'].replace('>', '> ')}\nklatka 1280 × 720"
        )
    return f"{p['id'].removesuffix('.jpg')} · klatki_anotacja\ntrening · {p['oswietlenie']} · klatka 1280 × 720"


def rysuj_siatke(przyklady: list[dict], sciezka: Path) -> None:
    fig, osie = plt.subplots(2, 3, figsize=(15.0, 8.0), dpi=110)
    for ax, p in zip(osie.flat, przyklady):
        if p["rodzaj"] == "klip":
            ax.imshow(wideo.klatka_klipu(p["sciezka"], p["nr_klatki"]))
            x1, y1, x2, y2 = p["linia"]
            ax.plot([x1, x2], [y1, y2], color="#e0301e", linewidth=2.0)
        else:
            ax.imshow(wideo.wczytaj_rgb(p["sciezka"]))
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_title(_opis_panelu(p), fontsize=10)
    fig.suptitle("Glazurex, doki: przykładowe klatki z kamer nad bramą", fontsize=14)
    fig.text(
        0.01,
        0.01,
        "Górny rząd i pierwszy panel dolnego: środkowa klatka losowego klipu walidacyjnego w każdym oświetleniu, typ"
        " operacji na przemian PZ i WZ (ziarno 2026); czerwona linia to linia licząca z klipy_metadane (próg bramy)."
        "\nDwa ostatnie panele: losowa klatka"
        " klatki_v1 z gęstością powyżej 15 obiektów i losowa klatka części treningowej klatki_anotacja. Bez klatek"
        " testowych (test_noc, klipy testowe).\nKod: api/api/ai/detektor_dok/evals/c4_dane.py.",
        fontsize=9,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.96), h_pad=2.5)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="jpg", pil_kwargs={"quality": 88})
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------------
# Tabele raportu
# --------------------------------------------------------------------------------------------------------------------


def _zbior(wartosci) -> str:
    return ", ".join(sorted({str(w) for w in wartosci if pd.notna(w) and w != ""})) or "–"


def _zakres(wartosci: pd.Series) -> str:
    if not len(wartosci):
        return "–"
    od, do = wartosci.min(), wartosci.max()
    return _liczba(od) if od == do else f"{_liczba(od)}-{_liczba(do)}"


def tabela_zbiorow(klipy: pd.DataFrame, ka: pd.DataFrame, klatki: pd.DataFrame, wal_gt: int) -> pd.DataFrame:
    """Tabela 2: każdy zbiór w data/wideo z liczbą plików, formatem, rozdzielczością, nagraniami i oświetleniem."""
    wiersze = []
    for podzial in PODZIALY_KLIPOW:
        k = klipy[klipy["podzial"] == podzial]
        wiersze.append(
            {
                "Zbiór": f"klipy: {podzial}",
                "Pliki": f"{_liczba(len(k))} MP4",
                "Format": _zbior(k["kodek"].str.upper().str.replace("H264", "H.264")),
                "Rozdzielczość (px)": _zbior(k["szerokosc"].astype(str) + " × " + k["wysokosc"].astype(str)),
                "fps": _zbior(k["fps_naglowek"].map(lambda x: _liczba(x, 0))),
                "Nagrania": _liczba(k["id_klipu"].nunique()),
                "Klatek na nagranie": _zakres(k["klatek"]),
                "Oświetlenie": _zbior(k["oswietlenie"]),
                "Prawda (liczenie ręczne, anotacje)": (
                    f"klipy_walidacja_gt: {_liczba(wal_gt)} wierszy"
                    if podzial == "walidacja"
                    else "klipy_test_gt: zamknięte, nieotwierane"
                ),
                "MB": _liczba(k["bajty"].sum() / 1e6, 1),
            }
        )
    for zbior in ZBIORY_KLATEK:
        z = klatki[klatki["zbior"] == zbior]
        czesci = [(zbior, z)]
        if zbior == "klatki_anotacja":
            czesci = [(f"klatki_anotacja: {p}", ka[ka["podzial"] == p]) for p in PODZIALY_KLATEK]
        for nazwa, c in czesci:
            na_nagranie = c.groupby("nagranie").size() if c["nagranie"].ne("").any() else pd.Series(dtype=int)
            if zbior == "klatki_v1":
                prawda, oswietlenie = "liczby_obiektow: palety i kartony na klatce", "brak w danych"
            elif zbior == "test_noc":
                prawda, oswietlenie = "labels, coco.json: zamknięte, nieotwierane", "noc według nazwy, niesprawdzone"
            else:
                prawda, oswietlenie = "labels_zespol: YOLO TXT i COCO", _zbior(c["oswietlenie"])
            wiersze.append(
                {
                    "Zbiór": nazwa,
                    "Pliki": f"{_liczba(len(c))} JPEG",
                    "Format": _zbior(c["format"]),
                    "Rozdzielczość (px)": _zbior(c["szerokosc"].astype(str) + " × " + c["wysokosc"].astype(str)),
                    "fps": "–",
                    "Nagrania": _liczba(len(na_nagranie)) if len(na_nagranie) else "brak w danych",
                    "Klatek na nagranie": _zakres(na_nagranie),
                    "Oświetlenie": oswietlenie,
                    "Prawda (liczenie ręczne, anotacje)": prawda,
                    "MB": _liczba(c["bajty"].sum() / 1e6, 1),
                }
            )
    return pd.DataFrame(wiersze)


def tabela_parametrow(w: pd.DataFrame) -> pd.DataFrame:
    kolejnosc = PODZIALY_KLIPOW + TYPY + ["razem"]
    df = w.set_index("grupa").loc[kolejnosc].reset_index()
    return pd.DataFrame(
        {
            "Klipy": df["grupa"],
            "Liczba": df["klipy"],
            "Doki": df["doki"],
            "fps": df["fps"],
            "Klatki: min": df["klatek_min"],
            "Klatki: mediana": df["klatek_mediana"],
            "Klatki: max": df["klatek_max"],
            "Długość (s): min": [_liczba(x, 1) for x in df["czas_min"]],
            "Długość (s): 1. kwartyl": [_liczba(x, 1) for x in df["czas_p25"]],
            "Długość (s): mediana": [_liczba(x, 1) for x in df["czas_mediana"]],
            "Długość (s): 3. kwartyl": [_liczba(x, 1) for x in df["czas_p75"]],
            "Długość (s): max": [_liczba(x, 1) for x in df["czas_max"]],
            "Nagrania razem (min)": [_liczba(x, 1) for x in df["minut_nagran"]],
            "Klipy 30-120 s": [_z_udzialem(n, k) for n, k in zip(df["klipy_30_120"], df["klipy"])],
        }
    )


def tabela_dlugosci(w: pd.DataFrame) -> pd.DataFrame:
    przedzialy = ["poniżej 30 s", "30-60 s", "60-90 s", "90-120 s", "powyżej 120 s"]
    tab = w.pivot_table(index="wartosc", columns="podzial", values="klipy", aggfunc="sum", fill_value=0)
    tab = tab.reindex(index=przedzialy, columns=PODZIALY_KLIPOW, fill_value=0)
    tab["razem"] = tab.sum(axis=1)
    sumy = tab.sum()
    wynik = pd.DataFrame({"Długość klipu": przedzialy})
    for kol in tab.columns:
        wynik[kol] = [_z_udzialem(int(n), int(sumy[kol])) for n in tab[kol]]
    return wynik


def tabela_oswietlenia(w: pd.DataFrame) -> pd.DataFrame:
    tab = w.pivot_table(index="oswietlenie", columns=["podzial", "typ"], values="klipy", aggfunc="sum", fill_value=0)
    wynik = pd.DataFrame({"Oświetlenie": OSWIETLENIA + ["razem"]})
    razem = pd.Series(0, index=OSWIETLENIA)
    for podzial in PODZIALY_KLIPOW:
        suma_podzialu = pd.Series(0, index=OSWIETLENIA)
        for typ in TYPY:
            kol = tab.get((podzial, typ), pd.Series(dtype=int)).reindex(OSWIETLENIA, fill_value=0).astype(int)
            wynik[f"{podzial}: {typ}"] = [*kol.to_numpy(), int(kol.sum())]
            suma_podzialu += kol
        n = int(suma_podzialu.sum())
        wynik[f"{podzial}: razem"] = [*(_z_udzialem(int(x), n) for x in suma_podzialu), _liczba(n)]
        razem += suma_podzialu
    n = int(razem.sum())
    wynik["razem"] = [*(_z_udzialem(int(x), n) for x in razem), _liczba(n)]
    return wynik


def tabela_godzin(w: pd.DataFrame, zakres: pd.DataFrame) -> pd.DataFrame:
    przedzialy = ["00:00-03:59", "04:00-09:59", "10:00-15:59", "16:00-19:59", "20:00-23:59"]
    tab = w.pivot_table(index="oswietlenie", columns="wartosc", values="klipy", aggfunc="sum", fill_value=0)
    tab = tab.reindex(index=OSWIETLENIA, columns=przedzialy, fill_value=0)
    z = zakres.set_index("oswietlenie").reindex(OSWIETLENIA)
    wynik = pd.DataFrame({"Oświetlenie": OSWIETLENIA, "Klipy": z["klipy"].to_numpy()})
    for kol in przedzialy:
        wynik[f"Start {kol}"] = tab[kol].to_numpy()
    wynik["Najwcześniejszy start"] = z["najwczesniej"].to_numpy()
    wynik["Najpóźniejszy start"] = z["najpozniej"].to_numpy()
    wynik["Operacje od"] = z["od"].to_numpy()
    wynik["Operacje do"] = z["do"].to_numpy()
    return wynik


MIESIACE = [
    "styczeń",
    "luty",
    "marzec",
    "kwiecień",
    "maj",
    "czerwiec",
    "lipiec",
    "sierpień",
    "wrzesień",
    "październik",
    "listopad",
    "grudzień",
]


def tabela_miesiecy(w: pd.DataFrame) -> pd.DataFrame:
    """Pora rozpoczęcia operacji klipów `noc` i `dzien` w każdym miesiącu (najwcześniej-najpóźniej)."""
    wiersze = []
    for m in range(1, 13):
        wiersz = {"Miesiąc": MIESIACE[m - 1]}
        for osw in ["noc", "dzien"]:
            r = w[(w["miesiac"] == m) & (w["oswietlenie"] == osw)]
            wiersz[f"{osw}: klipy"] = int(r["klipy"].sum())
            wiersz[f"{osw}: start operacji"] = (
                f"{r['najwczesniej'].iloc[0]}-{r['najpozniej'].iloc[0]}" if len(r) else "–"
            )
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def tabela_wyjatkow_w5(w: pd.DataFrame, jasnosc_walidacji: pd.DataFrame) -> pd.DataFrame:
    """Klipy, przez które W5 obalił; jasność tylko dla klipów walidacyjnych (testowych nie mierzymy)."""
    df = w.merge(jasnosc_walidacji[["id_klipu", "jasnosc"]], on="id_klipu", how="left")
    return pd.DataFrame(
        {
            "Klip": df["id_klipu"],
            "Część": df["podzial"],
            "Typ": df["typ"],
            "Oświetlenie": df["oswietlenie"],
            "Start operacji": df["start_operacji"],
            "Koniec operacji": df["koniec_operacji"],
            "Jasność klipu (mediana)": [
                _liczba(j, 1) if pd.notna(j) else "nie mierzono (klip testowy)" for j in df["jasnosc"]
            ],
        }
    )


def tabela_wms(w: pd.DataFrame) -> pd.DataFrame:
    df = w.set_index("grupa").loc[PODZIALY_KLIPOW + ["razem"]].reset_index()
    return pd.DataFrame(
        {
            "Klipy": df["grupa"],
            "Liczba": df["klipy"],
            "Z operacją w WMS": df["z_operacja_wms"],
            "Operacja wskazuje ten klip": df["operacja_wskazuje_klip"],
            "Typ i dok zgodne": df["typ_i_dok_zgodne"],
            "Liczby palet i kartonów zgodne": df["liczby_zgodne"],
            "Klip dłuższy niż operacja": df["klipy_dluzsze_niz_operacja"],
            "Operacja (min): min": [_liczba(x, 1) for x in df["operacja_min_min"]],
            "Operacja (min): mediana": [_liczba(x, 1) for x in df["operacja_mediana_min"]],
            "Operacja (min): max": [_liczba(x, 1) for x in df["operacja_max_min"]],
            "Klip / operacja: mediana": [_proc(x) for x in df["klip_do_operacji_mediana"]],
            "Klip / operacja: max": [_proc(x) for x in df["klip_do_operacji_max"]],
            "Operacje od": df["od"],
            "Operacje do": df["do"],
        }
    )


def tabela_liczb(w: pd.DataFrame) -> pd.DataFrame:
    df = w.set_index("typ").loc[TYPY + ["razem"]].reset_index()

    def _roznica(a, b) -> str:
        return f"od {_liczba(a)} do {_liczba(b)}".replace("od -", "od −").replace("do -", "do −")

    return pd.DataFrame(
        {
            "Typ": df["typ"],
            "Klipy": df["klipy"],
            "Palety wg dokumentu: min / mediana / max": [
                f"{_liczba(a)} / {_liczba(b, 1)} / {_liczba(c)}"
                for a, b, c in zip(df["palety_min"], df["palety_mediana"], df["palety_max"])
            ],
            "Palety wg dokumentu: suma": df["palety_suma"],
            "Kartony wg dokumentu: min / mediana / max": [
                f"{_liczba(a)} / {_liczba(b, 1)} / {_liczba(c)}"
                for a, b, c in zip(df["kartony_min"], df["kartony_mediana"], df["kartony_max"])
            ],
            "Kartony wg dokumentu: suma": df["kartony_suma"],
            "Klipy bez palet": df["klipy_bez_palet"],
            "Klipy bez kartonów": df["klipy_bez_kartonow"],
            "Palety wpisane ≠ dokument": [_z_udzialem(n, k) for n, k in zip(df["palety_wpisane_inne"], df["klipy"])],
            "Wpisane − dokument (palety)": [
                _roznica(a, b) for a, b in zip(df["roznica_palet_min"], df["roznica_palet_max"])
            ],
            "Kartony wpisane ≠ dokument": [_z_udzialem(n, k) for n, k in zip(df["kartony_wpisane_inne"], df["klipy"])],
            "Wpisane − dokument (kartony)": [
                _roznica(a, b) for a, b in zip(df["roznica_kartonow_min"], df["roznica_kartonow_max"])
            ],
        }
    )


NAZWY_CECH = {
    "przyjecie_pz": "przyjęcie (PZ)",
    "wpisane_inne_niz_dokument": "magazynier wpisał inne liczby niż dokument",
    "spor_z_przewoznikiem": "spór z przewoźnikiem w wms_spory",
}


def tabela_w13(w13: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Cecha operacji": w13["cecha"].map(NAZWY_CECH),
            "Klipy z cechą": [_z_udzialem(int(n), int(k)) for n, k in zip(w13["klipy_z_cecha"], w13["klipy"])],
            "Operacje WMS z cechą": [
                _z_udzialem(int(n), int(k)) for n, k in zip(w13["operacje_z_cecha"], w13["operacje"])
            ],
            "p (test dwumianowy)": [_liczba(p, 3) if p >= 0.001 else "< 0,001" for p in w13["p"]],
            "Werdykt": [_werdykt(o) for o in w13["obalil"]],
        }
    )


def tabela_linii(w: pd.DataFrame) -> pd.DataFrame:
    r = w.iloc[0]
    return pd.DataFrame(
        {
            "Klipy": [r["klipy"]],
            "Doki": [r["doki"]],
            "Różne linie": [r["rozne_linie"]],
            "x (px): od-do": [f"{_liczba(r['x_min'], 1)}-{_liczba(r['x_max'], 1)}"],
            "y (px): od-do": [f"{_liczba(r['y_min'], 1)}-{_liczba(r['y_max'], 1)}"],
            "Długość linii (px): od-do": [f"{_liczba(r['dlugosc_min_px'], 1)}-{_liczba(r['dlugosc_max_px'], 1)}"],
            "Największe pochylenie (px)": [_liczba(r["pochylenie_max_px"], 1)],
            "Linie poza kadrem": [r["poza_kadrem"]],
            "Kierunek do hali": [r["kierunki"]],
            "Inny kierunek": [r["inny_kierunek"]],
        }
    )


def tabela_v1(w: pd.DataFrame) -> pd.DataFrame:
    df = w.set_index("gestosc").loc[GESTOSCI + ["razem"]].reset_index()
    return pd.DataFrame(
        {
            "Gęstość (obiekty na klatce)": df["gestosc"].str.replace("<=", "≤ ").str.replace(">", "> "),
            "Klatki": df["klatki"],
            "Obiekty: min / mediana / max": [
                f"{_liczba(a)} / {_liczba(b, 1)} / {_liczba(c)}"
                for a, b, c in zip(df["obiektow_min"], df["obiektow_mediana"], df["obiektow_max"])
            ],
            "Palety razem": df["palety"],
            "Kartony razem": df["kartony"],
            "Klatki z paletami": df["z_paletami"],
            "Klatki z kartonami": df["z_kartonami"],
            "obiektow ≠ palety + kartony": df["suma_niezgodna"],
            "Gęstość niezgodna z obiektow": df["gestosc_niezgodna"],
        }
    )


def tabela_klatek_anotacji(ka: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for podzial in PODZIALY_KLATEK + ["razem"]:
        c = ka if podzial == "razem" else ka[ka["podzial"] == podzial]
        wiersz = {"Część": podzial, "Nagrania": c["nagranie"].nunique(), "Klatki": len(c)}
        for osw in OSWIETLENIA:
            g = c[c["oswietlenie"] == osw]
            wiersz[osw] = f"{_z_udzialem(len(g), len(c))}; nagrań {_liczba(g['nagranie'].nunique())}"
        wiersz["Anotatorzy"] = _zbior(c["anotator"])
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def tabela_k1(k1: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Źródło": k1["zrodlo"],
            "Oświetlenie": k1["oswietlenie"],
            "Klatki albo klipy": k1["n"],
            "Jasność: min": [_liczba(x, 1) for x in k1["min"]],
            "Jasność: mediana": [_liczba(x, 1) for x in k1["mediana"]],
            "Jasność: max": [_liczba(x, 1) for x in k1["max"]],
            "Próg noc/dzień": [_liczba(x, 1) for x in k1["prog"]],
            "Reguła trafnie (noc i dzień)": ["–" if pd.isna(x) else _proc(x) for x in k1["trafnie"]],
        }
    )


def tabela_plikow_klipow(przeglad: pd.DataFrame, sprawdzone: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Wiersze klipy_metadane": [int(przeglad["w_metadanych"].sum())],
            "Powtórzone id_klipu": [int(przeglad.loc[przeglad["w_metadanych"], "id_klipu"].duplicated().sum())],
            "Pliki MP4": [int(przeglad["plik_istnieje"].sum())],
            "Wiersze bez pliku": [int((przeglad["w_metadanych"] & ~przeglad["plik_istnieje"]).sum())],
            "Pliki bez wiersza": [int((~przeglad["w_metadanych"] & przeglad["plik_istnieje"]).sum())],
            "Kodek inny niż H.264": [int((~sprawdzone["kodek_ok"]).sum())],
            "Inne niż 640 × 360": [int((~sprawdzone["wymiary_ok"]).sum())],
            "fps inne niż 15": [int((~sprawdzone["fps_ok"]).sum())],
            "Klatki: nagłówek, odczyt i klatek różne": [int((~sprawdzone["klatki_ok"]).sum())],
            "klatek / 15 różne od czas_s o ponad 0,05 s": [int((~sprawdzone["czas_ok"]).sum())],
        }
    )


def tabela_plikow_klatek(klatki: pd.DataFrame, ka: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for zbior in ZBIORY_KLATEK:
        z = klatki[klatki["zbior"] == zbior]
        inne = ~((z["format"] == "JPEG") & (z["szerokosc"] == KLATKA_SZEROKOSC) & (z["wysokosc"] == KLATKA_WYSOKOSC))
        inne |= z["tryb"] != "RGB"
        coco_inne = "–"
        if zbior == "klatki_anotacja":
            coco_inne = int(((ka["width"] != ka["szerokosc"]) | (ka["height"] != ka["wysokosc"])).sum())
        wiersze.append(
            {
                "Zbiór": zbior,
                "Klatki": len(z),
                "Inne niż JPEG 1280 × 720 RGB": int(inne.sum()),
                "Wymiary w COCO inne niż w pliku": coco_inne,
            }
        )
    return pd.DataFrame(wiersze)


def _tabela_kolumny(df: pd.DataFrame, nazwy: dict[str, str]) -> pd.DataFrame:
    return df[list(nazwy)].rename(columns=nazwy)


# --------------------------------------------------------------------------------------------------------------------
# Werdykty i zapis
# --------------------------------------------------------------------------------------------------------------------


def werdykty(
    w: dict[str, pd.DataFrame],
    przeglad: pd.DataFrame,
    sprawdzone: pd.DataFrame,
    zestawienie: pd.DataFrame,
    dupl: pd.DataFrame,
    pliki_klatek: pd.DataFrame,
    ka: pd.DataFrame,
    w13: pd.DataFrame,
    k1: dict,
) -> dict[str, dict]:
    tab_pliki = tabela_plikow_klipow(przeglad, sprawdzone).iloc[0]
    w1 = int(tab_pliki["Powtórzone id_klipu"] + tab_pliki["Wiersze bez pliku"] + tab_pliki["Pliki bez wiersza"])
    w2 = int((~sprawdzone["zgodny"]).sum())
    wms = w["6a_klipy_wms"].set_index("grupa").loc["razem"]
    odwrotnie = w["6b_wms_klipy"].iloc[0]
    w3 = int(
        4 * wms["klipy"]
        - wms["z_operacja_wms"]
        - wms["operacja_wskazuje_klip"]
        - wms["typ_i_dok_zgodne"]
        - wms["liczby_zgodne"]
        + odwrotnie["klip_spoza_metadanych"]
        + odwrotnie["klip_wskazuje_inna_operacje"]
        + abs(int(odwrotnie["operacje_wms_z_klipem"]) - int(wms["klipy"]))
    )
    w4 = int(wms["klipy_dluzsze_niz_operacja"])
    w5 = len(w["5d_w5_wyjatki"])
    linia = w["8_linia"].iloc[0]
    w6 = int(linia["poza_kadrem"] + linia["inny_kierunek"])
    osw_typ = w["4_oswietlenie_typ"]
    wal = osw_typ[osw_typ["podzial"] == "walidacja"]
    brak_osw = [o for o in OSWIETLENIA if o not in set(wal["oswietlenie"])]
    brak_typ = [t for t in TYPY if t not in set(wal["typ"])]
    w8 = int(pliki_klatek["Inne niż JPEG 1280 × 720 RGB"].sum()) + int(
        pliki_klatek.loc[pliki_klatek["Zbiór"] == "klatki_anotacja", "Wymiary w COCO inne niż w pliku"].iloc[0]
    )
    w9 = int(zestawienie[["klatki_bez_opisu", "opisy_bez_klatki", "powtorzone_opisy", "inne_niezgodnosci"]].sum().sum())
    w10 = int(dupl[["z_kopia_w_zbiorze", "z_kopia_w_innym_zbiorze"]].sum().sum())
    v1 = w["9a_klatki_v1"].set_index("gestosc").loc["razem"]
    w11 = int(v1["suma_niezgodna"] + v1["gestosc_niezgodna"])
    brak_trening = [o for o in OSWIETLENIA if o not in set(ka.loc[ka["podzial"] == "trening", "oswietlenie"])]
    wynik = {
        "W1": {"niezgodnosci": w1, "werdykt": _werdykt(w1 > 0)},
        "W2": {"klipy_inne": w2, "werdykt": _werdykt(w2 > 0)},
        "W3": {"niezgodnosci": w3, "werdykt": _werdykt(w3 > 0)},
        "W4": {"klipy_dluzsze": w4, "werdykt": _werdykt(w4 > 0)},
        "W5": {"klipy_niezgodne": w5, "werdykt": _werdykt(w5 > 0)},
        "W6": {"wyjatki": w6, "werdykt": _werdykt(w6 > 0)},
        "W7": {"brak_oswietlen": brak_osw, "brak_typow": brak_typ, "werdykt": _werdykt(bool(brak_osw or brak_typ))},
        "W8": {"klatki_inne": w8, "werdykt": _werdykt(w8 > 0)},
        "W9": {"niezgodnosci": w9, "werdykt": _werdykt(w9 > 0)},
        "W10": {"pliki_z_kopia": w10, "werdykt": _werdykt(w10 > 0)},
        "W11": {"wyjatki": w11, "werdykt": _werdykt(w11 > 0)},
        "W12": {"brak_oswietlen": brak_trening, "werdykt": _werdykt(bool(brak_trening))},
        "W13": {
            r.cecha: {"p": float(r.p), "udzial_klipy": float(r.udzial_klipy), "werdykt": _werdykt(bool(r.obalil))}
            for r in w13.itertuples()
        },
        "K1": {z: {**v, "werdykt": _werdykt(v["obalil"])} for z, v in k1.items()},
    }
    return wynik


def main() -> None:
    con = polacz()
    w = {nazwa: con.execute(sql).df() for nazwa, sql in ZAPYTANIA.items()}
    wal_gt = con.execute("SELECT count(*) FROM klipy_walidacja_gt").fetchone()[0]
    con.close()

    przeglad = przeglad_klipow(w["2_klipy"])
    sprawdzone = sprawdz_klipy(przeglad)
    klatki = przeglad_klatek()
    coco = pd.DataFrame(wideo.obrazy_coco_zespolu())
    podzial = w["10_podzial_grupowy"]
    ka = klatki_anotacja_z_opisem(klatki, coco, podzial)
    zestawienie = zestawienie_klatek(klatki, coco, podzial, w["9b_pliki_v1"])
    dupl = duplikaty(przeglad, klatki)
    pliki_klatek = tabela_plikow_klatek(klatki, ka)
    w13 = sprawdzian_w13(w["7b_klipy_a_operacje"])

    klipy = przeglad[przeglad["w_metadanych"]]
    jasnosci = {
        "klatki_anotacja: trening": jasnosc_klatek(ka[ka["podzial"] == "trening"]),
        "klipy: walidacja": jasnosc_klipow(klipy[klipy["podzial"] == "walidacja"]),
    }
    k1_tab, k1 = sprawdzian_k1(jasnosci)

    v1 = klatki[klatki["zbior"] == "klatki_v1"].merge(
        w["9b_pliki_v1"].rename(columns={"plik": "nazwa"}), on="nazwa", how="left"
    )
    przyklady = wybierz_przyklady(klipy, ka, v1)
    rysuj_siatke(przyklady, SCIEZKA_SIATKI)

    wer = werdykty(w, przeglad, sprawdzone, zestawienie, dupl, pliki_klatek, ka, w13, k1)

    tabele = {
        "Tabela 2. Zbiory w data/wideo": tabela_zbiorow(klipy, ka, klatki, wal_gt),
        "Tabela 3a. Klipy: liczba, fps, klatki i długość": tabela_parametrow(w["3a_klipy_parametry"]),
        "Tabela 3b. Klipy: długość w przedziałach": tabela_dlugosci(w["3b_klipy_dlugosc"]),
        "Tabela 3c. Klipy: doki w typach operacji": _tabela_kolumny(
            w["3c_doki_typ"],
            {
                "typ": "Typ",
                "klipy": "Klipy",
                "doki": "Doki",
                "numery_dokow": "Numery doków",
                "doki_w_walidacji": "Doki z klipem walidacyjnym",
            },
        ),
        "Tabela 4. Klipy: oświetlenie i typ operacji (sprawdzian W7)": tabela_oswietlenia(w["4_oswietlenie_typ"]),
        "Tabela 5. Klipy: oświetlenie a godzina rozpoczęcia operacji w WMS (sprawdzian W5)": tabela_godzin(
            w["5a_oswietlenie_godzina"], w["5b_oswietlenie_zakres"]
        ),
        "Tabela 5b. Klipy noc i dzień: pora rozpoczęcia operacji w miesiącach": tabela_miesiecy(
            w["5c_oswietlenie_miesiac"]
        ),
        "Tabela 5c. Klipy, przez które W5 obalił": tabela_wyjatkow_w5(w["5d_w5_wyjatki"], jasnosci["klipy: walidacja"]),
        "Tabela 6a. Klipy a operacje WMS (sprawdziany W3, W4)": tabela_wms(w["6a_klipy_wms"]),
        "Tabela 6b. Operacje WMS z klipem (sprawdzian W3)": _tabela_kolumny(
            w["6b_wms_klipy"],
            {
                "operacje_wms_z_klipem": "Operacje WMS z id_klipu",
                "klip_spoza_metadanych": "Klip spoza klipy_metadane",
                "klip_wskazuje_inna_operacje": "Klip wskazuje inną operację",
            },
        ),
        "Tabela 7a. Klipy: palety i kartony według dokumentu i wpisane przez magazyniera": tabela_liczb(
            w["7a_liczby_w_klipach"]
        ),
        "Tabela 7b. Klipy a wszystkie operacje WMS (sprawdzian W13)": tabela_w13(w13),
        "Tabela 8. Linia licząca (sprawdzian W6)": tabela_linii(w["8_linia"]),
        "Tabela 9. klatki_v1: obiekty na klatce według liczby_obiektow (sprawdzian W11)": tabela_v1(w["9a_klatki_v1"]),
        "Tabela 10. klatki_anotacja: podział grupowy i oświetlenie (sprawdzian W12)": tabela_klatek_anotacji(ka),
        "Tabela 11. Jasność klatek w oświetleniach (sprawdzian K1)": tabela_k1(k1_tab),
        "Tabela 12a. Pliki klipów a klipy_metadane (sprawdziany W1, W2)": tabela_plikow_klipow(przeglad, sprawdzone),
        "Tabela 12b. Pliki klatek (sprawdzian W8)": pliki_klatek,
        "Tabela 12c. Klatki a ich opisy (sprawdzian W9)": _tabela_kolumny(
            zestawienie,
            {
                "zbior": "Zbiór",
                "opis": "Opis",
                "klatki": "Klatki (nagrania)",
                "opisy": "Opisy",
                "klatki_bez_opisu": "Bez opisu",
                "opisy_bez_klatki": "Opis bez klatki",
                "powtorzone_opisy": "Powtórzone opisy",
                "inne_niezgodnosci": "Nagranie w COCO inne niż w nazwie",
            },
        ),
        "Tabela 12d. Kopie plików bajt w bajt (sprawdzian W10)": _tabela_kolumny(
            dupl,
            {
                "zbior": "Zbiór",
                "pliki": "Pliki",
                "z_kopia_w_zbiorze": "Z kopią w zbiorze",
                "z_kopia_w_innym_zbiorze": "Z kopią w innym zbiorze",
            },
        ),
    }

    wyniki = {
        "zapytania": {nazwa: _na_json(df) for nazwa, df in w.items()},
        "klipy_walidacja_gt_wiersze": int(wal_gt),
        "przeglad_klipow": _na_json(przeglad.drop(columns=["linia_x1", "linia_y1", "linia_x2", "linia_y2"])),
        "przeglad_klatek": _na_json(klatki.drop(columns="md5")),
        "zestawienie_klatek": _na_json(zestawienie),
        "duplikaty": _na_json(dupl),
        "k1": _na_json(k1_tab),
        "jasnosc_klipow_walidacji": _na_json(jasnosci["klipy: walidacja"]),
        "w13": _na_json(w13),
        "przyklady": przyklady,
        "sprawdziany": wer,
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tekst = ["# Tabele raportu C4 (docs/c4_dane.md)", "", "Wygenerowane przez `c4_dane.py`. Nie edytować ręcznie.", ""]
    for tytul, df in tabele.items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(wer, ensure_ascii=False, indent=1), "```", ""]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    for nazwa, v in wer.items():
        print(nazwa, json.dumps(v, ensure_ascii=False))


if __name__ == "__main__":
    main()
