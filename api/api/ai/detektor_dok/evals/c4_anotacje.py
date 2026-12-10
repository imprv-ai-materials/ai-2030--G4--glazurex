"""C4: spójność anotacji zespołu na klatkach `klatki_anotacja` (raport `docs/c4_anotacje.md`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` musi istnieć):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_anotacje

Skrypt niczego nie trenuje. Czyta ramki zespołu (`zespol_coco.json` i pliki YOLO TXT z `labels_zespol/`) przez adapter
`api.adapters.pliki.wideo`, tylko z części `trening` i `walidacja` podziału grupowego. Część `test` jest zamknięta jak
zbiór testowy (docs/c4_dane.md), więc adapter jej ramek nie zwraca, a skrypt nie otwiera jej plików YOLO. Każde
nagranie (5 klatek) oznaczał jeden anotator, A albo B. Anotatorów porównuję więc między nagraniami, a różnicę sprawdzam
testem permutacyjnym po nagraniach: anotatora losuję od nowa całym nagraniom, a liczba nagrań A i B się nie zmienia.

Z bazy skrypt czyta tylko `klipy_walidacja_gt` i `klipy_metadane` (sprawdzian A8). Zapisuje `wyniki_c4_anotacje.json`
i `tabele_c4_anotacje.md` obok tego pliku oraz 6 przykładów rozbieżności `docs/img/c4_anotacje_<n>.jpg`.

Pojęcia (ramki w pikselach klatki 1280 × 720, z COCO):
- karton „w całości w palecie”: ramka kartonu leży cała w ramce jakiejś palety tej samej klatki, bez tolerancji
  (osobno podaję wynik z tolerancją 2 px);
- karton „na palecie”: co najmniej połowa pola ramki kartonu leży w ramce jednej palety; pozostałe kartony to „luźne”;
- paleta „z kartonami”: paleta, na której leży co najmniej jeden karton „na palecie” (w jej ramce jest ≥ 50% jego pola);
- kartony „przypisane” palecie: każdy karton „na palecie” liczę raz, przy palecie, w której ramce leży największa część
  jego pola (palety piętrowane mają nachodzące na siebie ramki, więc bez tego ten sam karton liczyłby się dwa razy).

Sprawdziany: hipoteza, sprawdzian i próg obalenia. Progi zapisałem po zapytaniach rozpoznawczych (liczby ramek
w klasach u A i B, odsetek kartonów w paletach, podgląd kilkudziesięciu klatek), więc są słabsze niż progi ustalone
przed spojrzeniem na dane. Test permutacyjny: 10 000 permutacji, ziarno 2026, p dwustronne = (1 + liczba permutacji
z |różnicą| ≥ |różnicy obserwowanej|) / 10 001.

- A1. Pliki YOLO TXT i COCO zespołu mają te same ramki: w każdej klatce tyle samo ramek, a każdej ramce COCO odpowiada
  ramka YOLO tej samej klasy o współrzędnych różnych najwyżej o 1 px. Próg: choć jedna klatka niezgodna.
- A2. B rysuje więcej kartonów na klatkę niż A, i to jest różnica anotatorów, a nie nagrań. Sprawdzian: średnia liczba
  kartonów na klatkę, B − A, test permutacyjny. Próg obalenia: B ≤ A albo p ≥ 0,01.
- A3. Różnica z A2 występuje w każdym oświetleniu (podpróby). Próg obalenia: w którymkolwiek oświetleniu B ≤ A.
- A4. Różnica w kartonach to kartony na paletach: luźne kartony A i B rysują podobnie. Sprawdzian: luźne kartony na
  klatkę, B − A, test permutacyjny. Próg obalenia: p < 0,01 albo |B − A| > 1 karton na klatkę.
- A5. To, czy karton leży w całości w ramce palety, zależy od anotatora. Sprawdzian: odsetek kartonów w całości
  w palecie, B − A, test permutacyjny. Próg obalenia: p ≥ 0,01.
- A6. W pozostałych klasach A i B są zgodni: palety, wózki widłowe i osoby na klatkę. Sprawdzian: test permutacyjny.
  Próg obalenia: p < 0,01 (werdykt osobno w każdej klasie).
- A7. B stosuje jedną zasadę do palet w nagraniu: w nagraniu albo każda paleta ma kartony, albo żadna. Sprawdzian:
  nagrania B z co najmniej dwiema ramkami palet (w 5 klatkach). Próg obalenia: ponad 10% tych nagrań ma zarówno paletę
  z kartonami, jak i paletę bez kartonów.
- A8 (niezależne źródło). Ręczne liczenie z nagrań (`klipy_walidacja_gt`, prawda licznika) liczy karton na palecie jako
  karton, tak jak B. Gdyby tak było, kartonów policzonych w 40 klipach byłoby co najmniej tyle, ile wynosi suma palet
  × liczba kartonów B na paletach na jedną paletę B (każdy karton liczony raz). To dolna granica: dochodzą do niej
  luźne kartony i kartony zasłonięte na klatce. Próg obalenia: suma `kartony_gt` mniejsza niż ta liczba.
- A9. Na paletach B rysuje widoczne części kartonów (reguła 4 instrukcji v1). Sprawdzian: odsetek kartonów B na
  paletach, których ponad połowę pola zakrywa ramka innego kartonu (ramki widocznych części kartonów stojących obok
  siebie prawie się nie nakładają). Próg obalenia: ponad 50% kartonów B na paletach.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import wideo
from api.ai.detektor_dok.evals.c4_dane import _liczba, _na_json, _proc, _werdykt, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_anotacje.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_anotacje.md"
KATALOG_RYSUNKOW = KATALOG_GLOWNY / "docs" / "img"
KATALOG_KLATEK = "data/wideo/klatki_anotacja/images"
KATALOG_YOLO = "data/wideo/klatki_anotacja/labels_zespol"

CZESCI = ("trening", "walidacja")
KLASY = ["paleta", "karton", "wozek_widlowy", "osoba"]
NAZWY_KLAS = {"paleta": "palety", "karton": "kartony", "wozek_widlowy": "wózki widłowe", "osoba": "osoby"}
ANOTATORZY = ["A", "B"]
OSWIETLENIA = ["dzien", "noc", "pod_slonce", "mokra_posadzka"]
SZEROKOSC, WYSOKOSC = 1280, 720

ZIARNO = 2026
PERMUTACJE = 10_000
PROG_P = 0.01
TOLERANCJA_PX = 2.0
PROG_NA_PALECIE = 0.5  # karton „na palecie”: co najmniej połowa pola w ramce palety
PROG_YOLO_PX = 1.0  # A1
PROG_A4_ROZNICA = 1.0  # A4: |B − A| luźnych kartonów na klatkę
PROG_A7 = 0.10  # A7: udział nagrań B mieszanych
PROG_A9 = 0.50  # A9: udział kartonów B na paletach zakrytych w ponad połowie przez inny karton
PROG_ZAKRYCIA = 0.5  # karton „zakryty” przez inny karton: ponad połowa pola w ramce innego kartonu
PROG_PALETA_W_WOZKU = 0.9  # ładunek w ramce wózka: co najmniej 90% pola palety w ramce wózka
PROG_OSOBA_W_WOZKU = 0.5  # operator: co najmniej połowa pola osoby w ramce wózka
PROG_PALETA_NA_PALECIE = 0.3  # paleta piętrowana: ponad 30% pola palety w ramce innej palety
MARGINES_KRAWEDZI_PX = 1.0

KOLORY = {"paleta": "#2a78d6", "karton": "#eb6834", "wozek_widlowy": "#1baf7a", "osoba": "#e87ba4"}
NAZWY_OSWIETLEN = {"dzien": "dzień", "noc": "noc", "pod_slonce": "pod słońce", "mokra_posadzka": "mokra posadzka"}

# Sześć przykładów rozbieżności. Klatki wybrałem po obejrzeniu kilkudziesięciu klatek z ramkami (opis w raporcie);
# przykłady ilustrują rozbieżności, których skalę mierzą tabele. Wycinek: (x0, y0, x1, y1) w pikselach klatki.
PRZYKLADY = [
    {
        "nr": 1,
        "tytul": "Przykład 1. Karton na palecie: A rysuje tylko paletę, B także kartony na niej",
        "panele": [("KA-053_f0151.jpg", None), ("KA-012_f0249.jpg", None)],
    },
    {
        "nr": 2,
        "tytul": "Przykład 2. B w jednym nagraniu: raz kartony na paletach, raz podobne palety bez kartonów",
        "panele": [("KA-018_f0159.jpg", None), ("KA-018_f0299.jpg", None)],
    },
    {
        "nr": 3,
        "tytul": "Przykład 3. Kartony zasłonięte: na palecie B rysuje całe kartony nachodzące na siebie (wycinki)",
        "panele": [("KA-119_f0162.jpg", (350, 140, 670, 460)), ("KA-045_f0059.jpg", (570, 400, 890, 720))],
    },
    {
        "nr": 4,
        "tytul": "Przykład 4. Wózek ucięty dolną krawędzią kadru: A w jednym nagraniu raz go oznacza, raz nie",
        "panele": [("KA-025_f0305.jpg", None), ("KA-025_f0257.jpg", None)],
    },
    {
        "nr": 5,
        "tytul": "Przykład 5. Ładunek na widłach: ramka wózka u A raz obejmuje paletę, raz kończy się na niej",
        "panele": [("KA-022_f0091.jpg", None), ("KA-015_f0202.jpg", None)],
    },
    {
        "nr": 6,
        "tytul": "Przykład 6. Paleta na widłach przy dolnej krawędzi kadru: B raz ją oznacza, raz nie",
        "panele": [("KA-019_f0078.jpg", None), ("KA-049_f0235.jpg", None)],
    },
]

# Sprawdzian A8: prawda licznika z 40 klipów walidacyjnych i liczby z dokumentu WMS.
ZAPYTANIE_A8 = """
SELECT count(*) AS klipy,
       sum(g.palety_gt) AS palety_gt,
       sum(g.kartony_gt) AS kartony_gt,
       sum(m.palety_wg_dokumentu) AS palety_dokument,
       sum(m.kartony_wg_dokumentu) AS kartony_dokument,
       count(*) FILTER (WHERE g.palety_gt = m.palety_wg_dokumentu) AS palety_jak_dokument,
       count(*) FILTER (WHERE g.kartony_gt = m.kartony_wg_dokumentu) AS kartony_jak_dokument,
       count(*) FILTER (WHERE g.kartony_gt < g.palety_gt) AS mniej_kartonow_niz_palet,
       count(*) FILTER (WHERE g.kartony_gt = 0) AS bez_kartonow
FROM klipy_walidacja_gt g
JOIN klipy_metadane m USING (id_klipu)
"""


# --------------------------------------------------------------------------------------------------------------------
# Ramki
# --------------------------------------------------------------------------------------------------------------------


def wczytaj_ramki(czesci: tuple[str, ...] = CZESCI) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Opisy klatek (klatka, nagranie, oświetlenie, anotator, część) i ramki z COCO w pikselach (x0, y0, x1, y1)."""
    coco = wideo.coco_zespolu(czesci)
    klatki = pd.DataFrame(coco["images"]).rename(
        columns={"id": "id_obrazu", "file_name": "klatka", "id_klipu": "nagranie"}
    )
    nazwy = {k["id"]: k["name"] for k in coco["categories"]}
    a = pd.DataFrame(coco["annotations"])
    xywh = np.array(a["bbox"].tolist(), dtype=float)
    ramki = pd.DataFrame(
        {
            "id_ramki": a["id"],
            "id_obrazu": a["image_id"],
            "nr_klasy": a["category_id"],
            "klasa": a["category_id"].map(nazwy),
            "x0": xywh[:, 0],
            "y0": xywh[:, 1],
            "x1": xywh[:, 0] + xywh[:, 2],
            "y1": xywh[:, 1] + xywh[:, 3],
        }
    ).merge(klatki[["id_obrazu", "klatka", "nagranie", "oswietlenie", "anotator", "podzial"]], on="id_obrazu")
    return klatki, ramki


def ramki_yolo(klatki: pd.DataFrame) -> pd.DataFrame:
    """Ramki z plików YOLO TXT zespołu dla podanych klatek, w pikselach klatki."""
    wiersze = []
    for k in klatki["klatka"]:
        for nr_klasy, xc, yc, w, h in wideo.ramki_yolo(f"{KATALOG_YOLO}/{k.removesuffix('.jpg')}.txt"):
            wiersze.append(
                {
                    "klatka": k,
                    "nr_klasy": nr_klasy,
                    "x0": (xc - w / 2) * SZEROKOSC,
                    "y0": (yc - h / 2) * WYSOKOSC,
                    "x1": (xc + w / 2) * SZEROKOSC,
                    "y1": (yc + h / 2) * WYSOKOSC,
                }
            )
    return pd.DataFrame(wiersze, columns=["klatka", "nr_klasy", "x0", "y0", "x1", "y1"])


def zgodnosc_yolo_coco(klatki: pd.DataFrame, coco: pd.DataFrame, yolo: pd.DataFrame) -> pd.DataFrame:
    """Sprawdzian A1: w każdej klatce liczba ramek i ramki COCO wobec YOLO (ta sama klasa, różnica ≤ 1 px)."""
    wiersze = []
    for k in klatki["klatka"]:
        c = coco[coco["klatka"] == k]
        y = yolo[yolo["klatka"] == k]
        bez_pary = 0
        najwieksza = 0.0
        for r in c.itertuples():
            kandydaci = y[y["nr_klasy"] == r.nr_klasy]
            if kandydaci.empty:
                bez_pary += 1
                continue
            roznice = np.abs(kandydaci[["x0", "y0", "x1", "y1"]].to_numpy() - [r.x0, r.y0, r.x1, r.y1]).max(axis=1)
            najwieksza = max(najwieksza, float(roznice.min()))
            bez_pary += int(roznice.min() > PROG_YOLO_PX)
        wiersze.append(
            {
                "klatka": k,
                "ramki_coco": len(c),
                "ramki_yolo": len(y),
                "coco_bez_pary": bez_pary,
                "najwieksza_roznica_px": najwieksza,
            }
        )
    df = pd.DataFrame(wiersze)
    df["zgodna"] = (df["ramki_coco"] == df["ramki_yolo"]) & (df["coco_bez_pary"] == 0)
    return df


def _tablica(ramki: pd.DataFrame) -> np.ndarray:
    return ramki[["x0", "y0", "x1", "y1"]].to_numpy(dtype=float).reshape(-1, 4)


def pole_wspolne(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Pole części wspólnej każdej ramki z `a` z każdą ramką z `b` (ramki jako wiersze x0, y0, x1, y1)."""
    szer = np.minimum(a[:, None, 2], b[None, :, 2]) - np.maximum(a[:, None, 0], b[None, :, 0])
    wys = np.minimum(a[:, None, 3], b[None, :, 3]) - np.maximum(a[:, None, 1], b[None, :, 1])
    return np.clip(szer, 0, None) * np.clip(wys, 0, None)


def udzial_pola(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Jaka część pola każdej ramki z `a` leży w każdej ramce z `b`."""
    pole = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    return pole_wspolne(a, b) / pole[:, None]


def w_calosci(a: np.ndarray, b: np.ndarray, tolerancja: float = 0.0) -> np.ndarray:
    """Czy ramka z `a` leży cała w ramce z `b` (ramka `b` poszerzona o `tolerancja` px z każdej strony)."""
    return (
        (b[None, :, 0] - tolerancja <= a[:, None, 0])
        & (b[None, :, 1] - tolerancja <= a[:, None, 1])
        & (a[:, None, 2] <= b[None, :, 2] + tolerancja)
        & (a[:, None, 3] <= b[None, :, 3] + tolerancja)
    )


def _max_wiersza(m: np.ndarray, domyslna=0.0) -> np.ndarray:
    return m.max(axis=1) if m.shape[1] else np.full(m.shape[0], domyslna)


def cechy_ramek(ramki: pd.DataFrame) -> pd.DataFrame:
    """Do każdej ramki dopisuje, jak leży wobec ramek innych klas tej samej klatki (pojęcia w opisie modułu)."""
    czesci = []
    for _, r in ramki.groupby("klatka", sort=True):
        r = r.copy()
        klasa = r["klasa"].to_numpy()
        tab = _tablica(r)
        pal, kar, woz = tab[klasa == "paleta"], tab[klasa == "karton"], tab[klasa == "wozek_widlowy"]
        r["przy_krawedzi"] = (
            (tab[:, 0] <= MARGINES_KRAWEDZI_PX)
            | (tab[:, 1] <= MARGINES_KRAWEDZI_PX)
            | (tab[:, 2] >= SZEROKOSC - MARGINES_KRAWEDZI_PX)
            | (tab[:, 3] >= WYSOKOSC - MARGINES_KRAWEDZI_PX)
        )
        r["pole"] = (tab[:, 2] - tab[:, 0]) * (tab[:, 3] - tab[:, 1])
        for kolumna in ["udzial_w_palecie", "zakryty_przez_karton", "udzial_w_wozku", "udzial_w_innej_palecie"]:
            r[kolumna] = np.nan
        for kolumna in ["w_calosci", "w_calosci_tol"]:
            r[kolumna] = False
        r["kartonow_na_palecie"] = 0
        r["kartonow_przypisanych"] = 0

        m_kar = klasa == "karton"
        if m_kar.any():
            u = udzial_pola(kar, pal)
            r.loc[m_kar, "udzial_w_palecie"] = _max_wiersza(u)
            r.loc[m_kar, "w_calosci"] = w_calosci(kar, pal).any(axis=1) if len(pal) else False
            r.loc[m_kar, "w_calosci_tol"] = w_calosci(kar, pal, TOLERANCJA_PX).any(axis=1) if len(pal) else False
            kk = udzial_pola(kar, kar)
            np.fill_diagonal(kk, 0.0)
            r.loc[m_kar, "zakryty_przez_karton"] = _max_wiersza(kk)
        m_pal = klasa == "paleta"
        if m_pal.any():
            if len(kar):
                u = udzial_pola(kar, pal)
                r.loc[m_pal, "kartonow_na_palecie"] = (u >= PROG_NA_PALECIE).sum(axis=0)
                na_palecie = u.max(axis=1) >= PROG_NA_PALECIE
                r.loc[m_pal, "kartonow_przypisanych"] = np.bincount(u[na_palecie].argmax(axis=1), minlength=len(pal))
            pp = udzial_pola(pal, pal)
            np.fill_diagonal(pp, 0.0)
            r.loc[m_pal, "udzial_w_innej_palecie"] = _max_wiersza(pp)
            r.loc[m_pal, "udzial_w_wozku"] = _max_wiersza(udzial_pola(pal, woz))
        m_os = klasa == "osoba"
        if m_os.any():
            r.loc[m_os, "udzial_w_wozku"] = _max_wiersza(udzial_pola(tab[m_os], woz))
        czesci.append(r)
    wynik = pd.concat(czesci, ignore_index=True)
    wynik["na_palecie"] = (wynik["klasa"] == "karton") & (wynik["udzial_w_palecie"] >= PROG_NA_PALECIE)
    wynik["luzny"] = (wynik["klasa"] == "karton") & ~wynik["na_palecie"]
    return wynik


def liczby_na_klatke(klatki: pd.DataFrame, ramki: pd.DataFrame) -> pd.DataFrame:
    """Jedna klatka na wiersz: ramki w klasach (także zera) i kartony według położenia wobec palet."""
    df = klatki[["klatka", "nagranie", "oswietlenie", "anotator", "podzial"]].copy().set_index("klatka")
    for k in KLASY:
        df[k] = ramki[ramki["klasa"] == k].groupby("klatka").size()
    kartony = ramki[ramki["klasa"] == "karton"]
    df["karton_na_palecie"] = kartony[kartony["na_palecie"]].groupby("klatka").size()
    df["karton_luzny"] = kartony[kartony["luzny"]].groupby("klatka").size()
    df["karton_w_calosci"] = kartony[kartony["w_calosci"]].groupby("klatka").size()
    df["karton_w_calosci_tol"] = kartony[kartony["w_calosci_tol"]].groupby("klatka").size()
    liczby = [*KLASY, "karton_na_palecie", "karton_luzny", "karton_w_calosci", "karton_w_calosci_tol"]
    df[liczby] = df[liczby].fillna(0).astype(int)
    df["klatki"] = 1
    return df.reset_index()


def na_nagranie(liczby: pd.DataFrame) -> pd.DataFrame:
    """Sumy na nagranie; nagranie ma jednego anotatora i jedno oświetlenie (sprawdza to `main`)."""
    kolumny = [c for c in liczby.columns if c not in ("klatka", "nagranie", "oswietlenie", "anotator", "podzial")]
    sumy = liczby.groupby("nagranie")[kolumny].sum()
    opis = liczby.groupby("nagranie")[["anotator", "oswietlenie", "podzial"]].first()
    return opis.join(sumy).reset_index()


# --------------------------------------------------------------------------------------------------------------------
# Test permutacyjny
# --------------------------------------------------------------------------------------------------------------------


def permutacja_nagran(
    nagrania: pd.DataFrame, licznik: str, mianownik: str, n: int = PERMUTACJE, ziarno: int = ZIARNO
) -> dict:
    """Iloraz sum (np. kartony / klatki) u A i B, różnica B − A i p dwustronne z permutacji anotatora między nagraniami.

    Liczba nagrań A i B zostaje taka jak w danych. p = (1 + liczba permutacji z |różnicą| ≥ |obserwowanej|) / (n + 1).
    Gdy jeden z anotatorów nie ma ani jednego elementu mianownika (np. A nie ma kartonów na paletach), ilorazu nie da
    się policzyć: wtedy jego iloraz, różnica i p to NaN.
    """
    b = (nagrania["anotator"] == "B").to_numpy()
    licz = nagrania[licznik].to_numpy(dtype=float)
    mian = nagrania[mianownik].to_numpy(dtype=float)
    if mian[b].sum() == 0 or mian[~b].sum() == 0:
        iloraz = {a: (licz[m].sum() / mian[m].sum() if mian[m].sum() else np.nan) for a, m in [("A", ~b), ("B", b)]}
        return {**iloraz, "roznica": np.nan, "p": np.nan, "nagrania_A": int((~b).sum()), "nagrania_B": int(b.sum())}

    def roznica(maski: np.ndarray) -> np.ndarray:
        with np.errstate(invalid="ignore", divide="ignore"):
            return (maski @ licz) / (maski @ mian) - ((~maski) @ licz) / ((~maski) @ mian)

    obserwowana = float(roznica(b[None, :])[0])
    rng = np.random.default_rng(ziarno)
    maski = np.argsort(rng.random((n, len(b))), axis=1) < b.sum()
    perm = roznica(maski)
    p = (1 + int(np.sum(np.abs(perm) >= abs(obserwowana) - 1e-12))) / (n + 1)
    return {
        "A": float(licz[~b].sum() / mian[~b].sum()),
        "B": float(licz[b].sum() / mian[b].sum()),
        "roznica": obserwowana,
        "p": p,
        "nagrania_A": int((~b).sum()),
        "nagrania_B": int(b.sum()),
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _p(p: float) -> str:
    if np.isnan(p):
        return "–"
    return "< 0,001" if p < 0.001 else _liczba(p, 3)


def _udzial(licz: int, mian: int, iloraz: float) -> str:
    return f"{_liczba(licz)} z {_liczba(mian)} ({_proc(iloraz)})" if mian else "0 z 0"


def _znak(x: float, miejsca: int = 2) -> str:
    return ("+" if x > 0 else "−" if x < 0 else "") + _liczba(abs(x), miejsca)


def tabela_ramek(liczby: pd.DataFrame) -> pd.DataFrame:
    """Tabela 2: ramki na klasę u każdego anotatora, w częściach podziału i razem."""
    wiersze = []
    grupy = [(c, a) for c in CZESCI for a in ANOTATORZY] + [("razem", a) for a in ANOTATORZY] + [("razem", "A i B")]
    for czesc, anotator in grupy:
        d = liczby
        if czesc != "razem":
            d = d[d["podzial"] == czesc]
        if anotator != "A i B":
            d = d[d["anotator"] == anotator]
        wiersz = {"Część": czesc, "Anotator": anotator, "Nagrania": d["nagranie"].nunique(), "Klatki": len(d)}
        for k in KLASY:
            wiersz[NAZWY_KLAS[k].capitalize()] = int(d[k].sum())
        wiersz["Razem"] = int(d[KLASY].to_numpy().sum())
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


MIARY_NA_KLATKE = [
    ("paleta", "palety"),
    ("karton", "kartony (wszystkie)"),
    ("karton_na_palecie", "kartony na paletach (≥ 50% pola w ramce palety)"),
    ("karton_luzny", "kartony luźne"),
    ("wozek_widlowy", "wózki widłowe"),
    ("osoba", "osoby"),
]


def testy_na_klatke(nagrania: pd.DataFrame) -> dict[str, dict]:
    return {kol: permutacja_nagran(nagrania, kol, "klatki") for kol, _ in MIARY_NA_KLATKE}


def tabela_na_klatke(liczby: pd.DataFrame, testy: dict[str, dict]) -> pd.DataFrame:
    """Tabela 3: średnio ramek na klatkę u A i B, mediana, różnica i p z testu permutacyjnego."""
    wiersze = []
    for kol, nazwa in MIARY_NA_KLATKE:
        t = testy[kol]
        med = liczby.groupby("anotator")[kol].median()
        zero = liczby.groupby("anotator")[kol].apply(lambda s: (s > 0).mean())
        wiersze.append(
            {
                "Ramki na klatkę": nazwa,
                "A: średnio": _liczba(t["A"], 2),
                "B: średnio": _liczba(t["B"], 2),
                "B − A": _znak(t["roznica"]),
                "p (permutacja nagrań)": _p(t["p"]),
                "A: mediana": _liczba(med["A"], 1),
                "B: mediana": _liczba(med["B"], 1),
                "A: klatki z ≥ 1": _proc(zero["A"]),
                "B: klatki z ≥ 1": _proc(zero["B"]),
            }
        )
    return pd.DataFrame(wiersze)


def tabela_kartonow_w_paletach(ramki: pd.DataFrame, test_a5: dict) -> pd.DataFrame:
    """Tabela 4: kartony a ramki palet: w całości, z tolerancją, według udziału pola."""
    kartony = ramki[ramki["klasa"] == "karton"]
    wiersze = []
    for anotator in [*ANOTATORZY, "A i B"]:
        d = kartony if anotator == "A i B" else kartony[kartony["anotator"] == anotator]
        n = len(d)
        u = d["udzial_w_palecie"]
        wiersze.append(
            {
                "Anotator": anotator,
                "Kartony": n,
                "W całości w ramce palety (0 px)": f"{_liczba(int(d['w_calosci'].sum()))} "
                f"({_proc(d['w_calosci'].mean())})",
                "W całości, tolerancja 2 px": f"{_liczba(int(d['w_calosci_tol'].sum()))} "
                f"({_proc(d['w_calosci_tol'].mean())})",
                "≥ 90% pola w palecie": f"{_liczba(int((u >= 0.9).sum()))} ({_proc((u >= 0.9).mean())})",
                "≥ 50% pola (na palecie)": f"{_liczba(int((u >= 0.5).sum()))} ({_proc((u >= 0.5).mean())})",
                "0-50% pola": f"{_liczba(int(((u > 0) & (u < 0.5)).sum()))}",
                "Poza paletami (0%)": f"{_liczba(int((u == 0).sum()))} ({_proc((u == 0).mean())})",
            }
        )
    df = pd.DataFrame(wiersze)
    df["p (A5: B − A w całości, permutacja nagrań)"] = ["", _p(test_a5["p"]), ""]
    return df


def wysuniecie_kartonow(ramki: pd.DataFrame) -> dict:
    """O ile px ramka kartonu na palecie wystaje poza ramkę palety, w której leży jego największa część."""
    wyniki = []
    for _, r in ramki.groupby("klatka"):
        kar = r[(r["klasa"] == "karton") & r["na_palecie"]]
        pal = r[r["klasa"] == "paleta"]
        if kar.empty:
            continue
        a, b = _tablica(kar), _tablica(pal)
        najlepsza = b[udzial_pola(a, b).argmax(axis=1)]
        wyst = np.max(
            np.stack(
                [
                    najlepsza[:, 0] - a[:, 0],
                    najlepsza[:, 1] - a[:, 1],
                    a[:, 2] - najlepsza[:, 2],
                    a[:, 3] - najlepsza[:, 3],
                ]
            ),
            axis=0,
        )
        wyniki += [(an, w) for an, w in zip(kar["anotator"], wyst)]
    df = pd.DataFrame(wyniki, columns=["anotator", "wysuniecie_px"])
    opis = {}
    for anotator, d in df.groupby("anotator"):
        w = d["wysuniecie_px"].clip(lower=0)
        opis[anotator] = {
            "kartony": int(len(d)),
            "wystaje": int((w > 0).sum()),
            "mediana_px": float(w.median()),
            "p90_px": float(w.quantile(0.9)),
            "max_px": float(w.max()),
        }
    return opis


def tabela_oswietlen(nagrania: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabela 5 (A3): kartony na klatkę i odsetek kartonów w całości w palecie w oświetleniach."""
    wiersze = []
    a3 = {}
    for osw in OSWIETLENIA:
        d = nagrania[nagrania["oswietlenie"] == osw]
        miary = {}
        for anotator in ANOTATORZY:
            x = d[d["anotator"] == anotator]
            miary[anotator] = {
                "nagrania": len(x),
                "klatki": int(x["klatki"].sum()),
                "kartony": x["karton"].sum() / x["klatki"].sum() if len(x) else np.nan,
                "luzne": x["karton_luzny"].sum() / x["klatki"].sum() if len(x) else np.nan,
                "w_calosci": x["karton_w_calosci"].sum() / x["karton"].sum() if x["karton"].sum() else np.nan,
            }
        a3[osw] = {
            "kartony_A": miary["A"]["kartony"],
            "kartony_B": miary["B"]["kartony"],
            "obalil": bool(not miary["B"]["kartony"] > miary["A"]["kartony"]),
        }
        wiersze.append(
            {
                "Oświetlenie": NAZWY_OSWIETLEN[osw],
                "Nagrania A / B": f"{miary['A']['nagrania']} / {miary['B']['nagrania']}",
                "Klatki A / B": f"{miary['A']['klatki']} / {miary['B']['klatki']}",
                "Kartony na klatkę: A": _liczba(miary["A"]["kartony"], 2),
                "Kartony na klatkę: B": _liczba(miary["B"]["kartony"], 2),
                "Luźne kartony na klatkę: A": _liczba(miary["A"]["luzne"], 2),
                "Luźne kartony na klatkę: B": _liczba(miary["B"]["luzne"], 2),
                "Kartony w całości w palecie: A": _proc(miary["A"]["w_calosci"]),
                "Kartony w całości w palecie: B": _proc(miary["B"]["w_calosci"]),
                "A3: B > A": "tak" if not a3[osw]["obalil"] else "nie",
            }
        )
    return pd.DataFrame(wiersze), a3


def palety_z_kartonami(ramki: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabela 6 (A7): palety z kartonami u A i B i nagrania, w których anotator traktuje palety różnie."""
    palety = ramki[ramki["klasa"] == "paleta"].copy()
    palety["z_kartonami"] = palety["kartonow_na_palecie"] > 0
    wiersze = []
    a7 = {}
    for anotator in ANOTATORZY:
        d = palety[palety["anotator"] == anotator]
        z = d[d["z_kartonami"]]
        przypisane = d.loc[d["kartonow_przypisanych"] > 0, "kartonow_przypisanych"]
        na_nagranie = d.groupby("nagranie").agg(palety=("z_kartonami", "size"), z_kartonami=("z_kartonami", "sum"))
        oceniane = na_nagranie[na_nagranie["palety"] >= 2]
        mieszane = oceniane[(oceniane["z_kartonami"] > 0) & (oceniane["z_kartonami"] < oceniane["palety"])]
        tylko_z = oceniane[oceniane["z_kartonami"] == oceniane["palety"]]
        a7[anotator] = {
            "nagrania_z_2_paletami": len(oceniane),
            "mieszane": len(mieszane),
            "udzial_mieszanych": len(mieszane) / len(oceniane) if len(oceniane) else np.nan,
            "obalil": bool(len(oceniane) and len(mieszane) / len(oceniane) > PROG_A7),
        }
        wiersze.append(
            {
                "Anotator": anotator,
                "Palety": len(d),
                "Palety z kartonami": f"{_liczba(len(z))} ({_proc(len(z) / len(d))})",
                "Kartony na paletach (każdy raz)": int(d["kartonow_przypisanych"].sum()),
                "Palety z przypisanym kartonem": len(przypisane),
                "Kartonów przypisanych na taką paletę: średnio": (
                    _liczba(przypisane.mean(), 2) if len(przypisane) else "–"
                ),
                "mediana": _liczba(przypisane.median(), 1) if len(przypisane) else "–",
                "max": _liczba(przypisane.max()) if len(przypisane) else "–",
                "Nagrania z ≥ 2 paletami": len(oceniane),
                "w tym: każda paleta z kartonami": len(tylko_z),
                "w tym: żadna": len(oceniane) - len(tylko_z) - len(mieszane),
                "w tym: mieszane (A7)": f"{_liczba(len(mieszane))} ({_proc(a7[anotator]['udzial_mieszanych'])})",
            }
        )
    return pd.DataFrame(wiersze), a7


def sprawdzian_a8(gt: pd.Series, ramki: pd.DataFrame) -> dict:
    palety_b = ramki[(ramki["klasa"] == "paleta") & (ramki["anotator"] == "B")]
    na_palete = float(palety_b["kartonow_przypisanych"].sum()) / len(palety_b)
    przypisane = palety_b.loc[palety_b["kartonow_przypisanych"] > 0, "kartonow_przypisanych"]
    oczekiwane = float(gt["palety_gt"]) * na_palete
    return {
        "klipy": int(gt["klipy"]),
        "palety_gt": int(gt["palety_gt"]),
        "kartony_gt": int(gt["kartony_gt"]),
        "palety_B": len(palety_b),
        "kartony_B_na_paletach": int(palety_b["kartonow_przypisanych"].sum()),
        "kartonow_B_na_paletach_na_palete": na_palete,
        "udzial_palet_B_z_przypisanym_kartonem": len(przypisane) / len(palety_b),
        "kartonow_na_palecie_z_przypisanym_kartonem": float(przypisane.mean()),
        "oczekiwane_kartony_na_paletach_wg_B": oczekiwane,
        # Na jakiej części palet mogłyby stać kartony liczone jak u B, gdyby wszystkie kartony_gt stały na paletach.
        "najwyzszy_mozliwy_udzial_palet_z_kartonami": float(gt["kartony_gt"])
        / (float(gt["palety_gt"]) * float(przypisane.mean())),
        "obalil": bool(gt["kartony_gt"] < oczekiwane),
    }


def tabela_a8(gt: pd.Series, a8: dict) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Klipy walidacyjne": int(gt["klipy"]),
                "Palety: ręczne liczenie (palety_gt)": int(gt["palety_gt"]),
                "Kartony: ręczne liczenie (kartony_gt)": int(gt["kartony_gt"]),
                "Kartony B na paletach / palety B": f"{_liczba(a8['kartony_B_na_paletach'])} / "
                f"{_liczba(a8['palety_B'])} = {_liczba(a8['kartonow_B_na_paletach_na_palete'], 2)}",
                "Palety B z przypisanym kartonem": _proc(a8["udzial_palet_B_z_przypisanym_kartonem"]),
                "Kartonów na takiej palecie": _liczba(a8["kartonow_na_palecie_z_przypisanym_kartonem"], 2),
                "Kartony na paletach, gdyby liczyć jak B (dolna granica)": _liczba(
                    a8["oczekiwane_kartony_na_paletach_wg_B"]
                ),
                "Najwyższy możliwy udział palet z kartonami w klipach": _proc(
                    a8["najwyzszy_mozliwy_udzial_palet_z_kartonami"]
                ),
                "Klipy: kartony_gt = dokument WMS": f"{int(gt['kartony_jak_dokument'])} z {int(gt['klipy'])}",
                "Klipy: palety_gt = dokument WMS": f"{int(gt['palety_jak_dokument'])} z {int(gt['klipy'])}",
                "Klipy z mniej kartonami niż paletami": int(gt["mniej_kartonow_niz_palet"]),
                "Klipy bez kartonów": int(gt["bez_kartonow"]),
            }
        ]
    )


def inne_zasady(ramki: pd.DataFrame, nagrania_ramki: pd.DataFrame) -> pd.DataFrame:
    """Tabela 7: inne zasady rysowania u A i B, z testem permutacyjnym po nagraniach (opis, bez hipotez)."""

    def miara(nazwa: str, maska_mianownika: pd.Series, maska_licznika: pd.Series, kolumna: str) -> dict:
        d = pd.DataFrame(
            {
                "nagranie": ramki["nagranie"],
                "licz": (maska_mianownika & maska_licznika).astype(int),
                "mian": maska_mianownika.astype(int),
            }
        )
        sumy = d.groupby("nagranie")[["licz", "mian"]].sum()
        n = nagrania_ramki.set_index("nagranie")[["anotator"]].join(sumy).fillna(0).reset_index()
        t = permutacja_nagran(n, "licz", "mian")
        licz_a = int(n.loc[n["anotator"] == "A", "licz"].sum())
        licz_b = int(n.loc[n["anotator"] == "B", "licz"].sum())
        mian_a = int(n.loc[n["anotator"] == "A", "mian"].sum())
        mian_b = int(n.loc[n["anotator"] == "B", "mian"].sum())
        return {
            "Co": nazwa,
            "Wśród": kolumna,
            "A": _udzial(licz_a, mian_a, t["A"]),
            "B": _udzial(licz_b, mian_b, t["B"]),
            "p (permutacja nagrań)": _p(t["p"]),
        }

    klasa = ramki["klasa"]
    wiersze = []
    for k in KLASY:
        wiersze.append(
            miara("ramka styka się z krawędzią kadru (≤ 1 px)", klasa == k, ramki["przy_krawedzi"], NAZWY_KLAS[k])
        )
    kart = klasa == "karton"
    wiersze += [
        miara(
            "ponad połowa pola w ramce innego kartonu",
            kart & ramki["na_palecie"],
            ramki["zakryty_przez_karton"] > PROG_ZAKRYCIA,
            "kartony na paletach",
        ),
        miara(
            "ponad połowa pola w ramce innego kartonu",
            kart & ramki["luzny"],
            ramki["zakryty_przez_karton"] > PROG_ZAKRYCIA,
            "kartony luźne",
        ),
        miara(
            "operator: co najmniej połowa pola w ramce wózka",
            klasa == "osoba",
            ramki["udzial_w_wozku"] >= PROG_OSOBA_W_WOZKU,
            "osoby",
        ),
        miara(
            "ładunek: co najmniej 90% pola w ramce wózka",
            klasa == "paleta",
            ramki["udzial_w_wozku"] >= PROG_PALETA_W_WOZKU,
            "palety",
        ),
        miara(
            "piętrowanie: ponad 30% pola w ramce innej palety",
            klasa == "paleta",
            ramki["udzial_w_innej_palecie"] > PROG_PALETA_NA_PALECIE,
            "palety",
        ),
    ]
    return pd.DataFrame(wiersze)


def tabela_pol(ramki: pd.DataFrame) -> pd.DataFrame:
    """Tabela 8: wielkość ramek (pole w px²) w klasach u A i B; kartony osobno na paletach i luźne."""
    grupy = [(NAZWY_KLAS[k], ramki["klasa"] == k) for k in KLASY]
    grupy.insert(2, ("kartony na paletach", ramki["na_palecie"]))
    grupy.insert(3, ("kartony luźne", ramki["luzny"]))
    wiersze = []
    for nazwa, maska in grupy:
        wiersz = {"Ramki": nazwa}
        for anotator in ANOTATORZY:
            d = ramki.loc[maska & (ramki["anotator"] == anotator), "pole"]
            wiersz[f"{anotator}: ramki"] = len(d)
            wiersz[f"{anotator}: pole min"] = _liczba(d.min()) if len(d) else "–"
            wiersz[f"{anotator}: mediana"] = _liczba(d.median()) if len(d) else "–"
            wiersz[f"{anotator}: max"] = _liczba(d.max()) if len(d) else "–"
        wiersze.append(wiersz)
    return pd.DataFrame(wiersze)


def typowe_wielkosci(ramki: pd.DataFrame) -> pd.DataFrame:
    """Tabela 12: wielkość obiektu widocznego w całości (ramki A i B, które nie stykają się z krawędzią kadru).

    Punkt odniesienia dla progu widoczności 30% w propozycji instrukcji v2. Kartony: tylko luźne.
    """
    d = ramki[~ramki["przy_krawedzi"]].assign(
        szer=lambda x: x["x1"] - x["x0"], wys=lambda x: x["y1"] - x["y0"], pole=lambda x: x["pole"]
    )
    grupy = [
        ("palety", d["klasa"] == "paleta"),
        ("kartony luźne", d["luzny"]),
        ("wózki widłowe", d["klasa"] == "wozek_widlowy"),
        ("osoby", d["klasa"] == "osoba"),
    ]
    wiersze = []
    for nazwa, maska in grupy:
        x = d[maska]
        wiersze.append(
            {
                "Ramki (nie stykają się z krawędzią kadru)": nazwa,
                "Ramki": len(x),
                "Szerokość: mediana (px)": _liczba(x["szer"].median()),
                "Wysokość: mediana (px)": _liczba(x["wys"].median()),
                "Pole: mediana (px²)": _liczba(x["pole"].median()),
                "30% mediany pola (px²)": _liczba(0.3 * x["pole"].median()),
            }
        )
    return pd.DataFrame(wiersze)


def czesc_testowa() -> pd.DataFrame:
    """Tabela 13: klatki i nagrania części `test` u każdego anotatora, tylko z opisów klatek (ramek nie otwieram)."""
    opisy = pd.DataFrame(wideo.obrazy_coco_zespolu())
    podzial = wideo.wczytaj_parquet(wideo.PODZIAL_KLATEK)
    d = opisy.merge(podzial, on="id_klipu")
    d = d[d["podzial"] == wideo.CZESC_TESTOWA]
    wynik = d.groupby("anotator").agg(nagrania=("id_klipu", "nunique"), klatki=("file_name", "size")).reset_index()
    return wynik.rename(columns={"anotator": "Anotator", "nagrania": "Nagrania", "klatki": "Klatki"})


def tabela_przykladow(ramki: pd.DataFrame, klatki: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    opis = klatki.set_index("klatka")
    for p in PRZYKLADY:
        for strona, (klatka, wycinek) in zip(["lewa", "prawa"], p["panele"]):
            r = ramki[ramki["klatka"] == klatka]
            wiersze.append(
                {
                    "Przykład": p["nr"],
                    "Strona": strona,
                    "Klatka": klatka.removesuffix(".jpg"),
                    "Część": opis.loc[klatka, "podzial"],
                    "Anotator": opis.loc[klatka, "anotator"],
                    "Oświetlenie": NAZWY_OSWIETLEN[opis.loc[klatka, "oswietlenie"]],
                    "Palety": int((r["klasa"] == "paleta").sum()),
                    "Kartony": int((r["klasa"] == "karton").sum()),
                    "w tym na paletach": int(r["na_palecie"].sum()),
                    "Wózki widłowe": int((r["klasa"] == "wozek_widlowy").sum()),
                    "Osoby": int((r["klasa"] == "osoba").sum()),
                    "Kartony przypisane kolejnym paletom (od lewej)": ", ".join(
                        str(int(n)) for n in r[r["klasa"] == "paleta"].sort_values("x0")["kartonow_przypisanych"]
                    )
                    or "–",
                    "Wycinek (px)": "cała klatka" if wycinek is None else ", ".join(str(v) for v in wycinek),
                }
            )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Rysunki
# --------------------------------------------------------------------------------------------------------------------


def _czcionka(rozmiar: int) -> ImageFont.FreeTypeFont:
    sciezka = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans"))
    return ImageFont.truetype(sciezka, rozmiar)


def _rgb(kolor: str) -> tuple[int, int, int]:
    return tuple(int(kolor[i : i + 2], 16) for i in (1, 3, 5))


def panel(klatka: str, ramki: pd.DataFrame, klatki: pd.DataFrame, wycinek, szer: int = 960, wys: int = 540):
    """Klatka z ramkami zespołu (kolory klas) i dwoma wierszami podpisu nad nią."""
    obraz = Image.fromarray(wideo.wczytaj_rgb(f"{KATALOG_KLATEK}/{klatka}"))
    rys = ImageDraw.Draw(obraz)
    r = ramki[ramki["klatka"] == klatka]
    for w in r.itertuples():
        rys.rectangle([w.x0, w.y0, w.x1, w.y1], outline=_rgb(KOLORY[w.klasa]), width=3)
    if wycinek is not None:
        obraz = obraz.crop(wycinek)
    skala = min(szer / obraz.width, wys / obraz.height)
    obraz = obraz.resize((round(obraz.width * skala), round(obraz.height * skala)), Image.LANCZOS)
    wynik = Image.new("RGB", (szer, wys + 64), (255, 255, 255))
    wynik.paste(obraz, ((szer - obraz.width) // 2, 64))
    opis = klatki.set_index("klatka").loc[klatka]
    rys = ImageDraw.Draw(wynik)
    linia1 = f"{klatka.removesuffix('.jpg')} · anotator {opis['anotator']} · {NAZWY_OSWIETLEN[opis['oswietlenie']]}"
    if wycinek is not None:
        linia1 += " · wycinek"
    linia2 = (
        f"na klatce: palety {int((r['klasa'] == 'paleta').sum())} · kartony {int((r['klasa'] == 'karton').sum())}"
        f" (na paletach {int(r['na_palecie'].sum())}) · wózki {int((r['klasa'] == 'wozek_widlowy').sum())}"
        f" · osoby {int((r['klasa'] == 'osoba').sum())}"
    )
    rys.text((8, 4), linia1, fill=(20, 20, 20), font=_czcionka(22))
    rys.text((8, 34), linia2, fill=(70, 70, 70), font=_czcionka(19))
    return wynik


def rysuj_przyklad(przyklad: dict, ramki: pd.DataFrame, klatki: pd.DataFrame, sciezka: Path) -> None:
    panele = [panel(k, ramki, klatki, w) for k, w in przyklad["panele"]]
    odstep = 16
    szer = sum(p.width for p in panele) + odstep * (len(panele) + 1)
    wys = max(p.height for p in panele) + 60 + 44
    calosc = Image.new("RGB", (szer, wys), (255, 255, 255))
    rys = ImageDraw.Draw(calosc)
    rys.text((odstep, 14), przyklad["tytul"], fill=(0, 0, 0), font=_czcionka(28))
    x = odstep
    for p in panele:
        calosc.paste(p, (x, 60))
        x += p.width + odstep
    x = odstep
    y = wys - 34
    czcionka = _czcionka(20)
    for k in KLASY:
        rys.rectangle([x, y + 3, x + 28, y + 21], outline=_rgb(KOLORY[k]), width=3)
        x += 36
        tekst = {"paleta": "paleta", "karton": "karton", "wozek_widlowy": "wózek widłowy", "osoba": "osoba"}[k]
        rys.text((x, y), tekst, fill=(40, 40, 40), font=czcionka)
        x += int(rys.textlength(tekst, font=czcionka)) + 28
    rys.text((x + 20, y), "ramki zespołu anotacji (labels_zespol)", fill=(110, 110, 110), font=czcionka)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    calosc.save(sciezka, format="JPEG", quality=88)


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany i zapis
# --------------------------------------------------------------------------------------------------------------------


def werdykty(
    a1: pd.DataFrame,
    testy: dict[str, dict],
    a3: dict,
    a5: dict,
    a7: dict,
    a8: dict,
    ramki: pd.DataFrame,
) -> dict:
    kart_b = ramki[(ramki["klasa"] == "karton") & (ramki["anotator"] == "B") & ramki["na_palecie"]]
    a9 = float((kart_b["zakryty_przez_karton"] > PROG_ZAKRYCIA).mean())
    t2, t4 = testy["karton"], testy["karton_luzny"]
    return {
        "A1": {
            "klatki": len(a1),
            "klatki_niezgodne": int((~a1["zgodna"]).sum()),
            "najwieksza_roznica_px": float(a1["najwieksza_roznica_px"].max()),
            "werdykt": _werdykt(bool((~a1["zgodna"]).any())),
        },
        "A2": {**t2, "werdykt": _werdykt(not (t2["roznica"] > 0 and t2["p"] < PROG_P))},
        "A3": {**a3, "werdykt": _werdykt(any(v["obalil"] for v in a3.values()))},
        "A4": {**t4, "werdykt": _werdykt(t4["p"] < PROG_P or abs(t4["roznica"]) > PROG_A4_ROZNICA)},
        "A5": {**a5, "werdykt": _werdykt(a5["p"] >= PROG_P)},
        "A6": {
            k: {**testy[k], "werdykt": _werdykt(testy[k]["p"] < PROG_P)} for k in ["paleta", "wozek_widlowy", "osoba"]
        },
        "A7": {**a7["B"], "werdykt": _werdykt(a7["B"]["obalil"])},
        "A8": {**a8, "werdykt": _werdykt(a8["obalil"])},
        "A9": {
            "kartony_B_na_paletach": len(kart_b),
            "udzial_zakrytych": a9,
            "werdykt": _werdykt(a9 > PROG_A9),
        },
    }


def main() -> None:
    klatki, ramki = wczytaj_ramki()
    assert set(klatki["podzial"]) <= set(CZESCI), "W danych jest część spoza trening i walidacja"
    assert (klatki.groupby("nagranie")["anotator"].nunique() == 1).all(), "Nagranie z dwoma anotatorami"
    assert (klatki.groupby("nagranie")["oswietlenie"].nunique() == 1).all(), "Nagranie z dwoma oświetleniami"
    for p in PRZYKLADY:
        for k, _ in p["panele"]:
            assert k in set(klatki["klatka"]), f"Klatka przykładu spoza trening i walidacja: {k}"

    a1 = zgodnosc_yolo_coco(klatki, ramki, ramki_yolo(klatki))
    ramki = cechy_ramek(ramki)
    liczby = liczby_na_klatke(klatki, ramki)
    nagrania = na_nagranie(liczby)
    testy = testy_na_klatke(nagrania)
    test_a5 = permutacja_nagran(nagrania, "karton_w_calosci", "karton")
    tab_osw, a3 = tabela_oswietlen(nagrania)
    tab_palet, a7 = palety_z_kartonami(ramki)

    con = polacz()
    gt = con.execute(ZAPYTANIE_A8).df().iloc[0]
    con.close()
    a8 = sprawdzian_a8(gt, ramki)
    wer = werdykty(a1, testy, a3, test_a5, a7, a8, ramki)

    for p in PRZYKLADY:
        rysuj_przyklad(p, ramki, klatki, KATALOG_RYSUNKOW / f"c4_anotacje_{p['nr']}.jpg")

    tabele = {
        "Tabela 2. Ramki na klasę u każdego anotatora": tabela_ramek(liczby),
        "Tabela 3. Ramki na klatkę u A i B (sprawdziany A2, A4, A6)": tabela_na_klatke(liczby, testy),
        "Tabela 4. Kartony a ramki palet (sprawdzian A5)": tabela_kartonow_w_paletach(ramki, test_a5),
        "Tabela 5. Kartony w oświetleniach (sprawdzian A3)": tab_osw,
        "Tabela 6. Palety z kartonami (sprawdzian A7)": tab_palet,
        "Tabela 7. Inne zasady rysowania u A i B (opis, sprawdzian A9)": inne_zasady(ramki, nagrania),
        "Tabela 8. Wielkość ramek (pole w px²)": tabela_pol(ramki),
        "Tabela 9. Ręczne liczenie z nagrań a konwencja B (sprawdzian A8)": tabela_a8(gt, a8),
        "Tabela 10. Klatki na rysunkach 1-6": tabela_przykladow(ramki, klatki),
        "Tabela 11. Pliki YOLO TXT a COCO (sprawdzian A1)": pd.DataFrame(
            [
                {
                    "Klatki": len(a1),
                    "Ramki COCO": int(a1["ramki_coco"].sum()),
                    "Ramki YOLO": int(a1["ramki_yolo"].sum()),
                    "Klatki z inną liczbą ramek": int((a1["ramki_coco"] != a1["ramki_yolo"]).sum()),
                    "Ramki COCO bez pary w YOLO (> 1 px)": int(a1["coco_bez_pary"].sum()),
                    "Największa różnica współrzędnych (px)": _liczba(a1["najwieksza_roznica_px"].max(), 2),
                }
            ]
        ),
        "Tabela 12. Typowa wielkość obiektu widocznego w całości": typowe_wielkosci(ramki),
        "Tabela 13. Część test: klatki u anotatorów (opisy klatek, bez ramek)": czesc_testowa(),
    }
    wyniki = {
        "czesci": list(CZESCI),
        "permutacje": PERMUTACJE,
        "ziarno": ZIARNO,
        "testy_na_klatke": testy,
        "test_a5": test_a5,
        "wysuniecie_kartonow_na_paletach": wysuniecie_kartonow(ramki),
        "sprawdziany": wer,
        "tabele": {tytul: _na_json(df) for tytul, df in tabele.items()},
        "zapytanie_a8": _na_json(gt.to_frame().T),
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tekst = [
        "# Tabele raportu C4 (docs/c4_anotacje.md)",
        "",
        "Wygenerowane przez `c4_anotacje.py`. Nie edytować ręcznie.",
        "",
    ]
    for tytul, df in tabele.items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(wer, ensure_ascii=False, indent=1, default=str), "```", ""]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    for nazwa, v in wer.items():
        print(nazwa, json.dumps(v, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
