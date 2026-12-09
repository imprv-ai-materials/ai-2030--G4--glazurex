"""C3: normalizacja kolorów do karty szarości: karta, taśma i odcień płytki przed i po (docs/c3_skrot.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_normalizacja

Wszystko liczymy na 2 200 zdjęciach zbioru `trening`; zdjęć testowych skrypt nie czyta (CLAUDE.md, zasada 1).
Normalizacja to `api.ai.wady_model.kolor.normalizuj`: każdy kanał R, G, B mnożony tak, żeby kwadrat karty szarości
(x 10-25, y 294-309) miał średnio (118, 118, 118). Na każdym zdjęciu skrypt mierzy przed i po normalizacji:
- kolor kwadratu karty (z niego liczymy mnożniki, więc po normalizacji jest stały z założenia);
- kolor pierścienia karty: piksele karty poza tym kwadratem (x 7-28, y 291-312 bez kwadratu, 228 px), czyli piksele
  tej samej karty, których normalizacja nie użyła; na nich sprawdzamy, czy karta wciąż zdradza linię;
- kolor taśmy: piksele taśmy z maski płytki `c3_skrot.maska_plytki` liczonej na zdjęciu przed normalizacją;
- kolor płytki: mediana L*, a*, b* (CIELAB, `kolor.na_lab`) pikseli maski płytki zwężonej o `ZWEZENIE` px (bez
  krawędzi i cienia); mediana, a nie średnia, żeby odblask lampy (jasny pas przez płytkę) nie przesuwał wyniku.
  Płytki bez czworokąta (maska z doklejoną plamą taśmy, docs/c3_skrot.md, tabela 4) pomijamy w ΔE;
- odsetek pikseli płytki przyciętych do 255 w którymkolwiek kanale (po normalizacji jasne płytki pod ciepłym
  światłem mogą wyjść poza skalę).

ΔE to ΔE*ab (CIE 1976, `kolor.delta_e76`) koloru płytki od wzorca kolekcji: średniego koloru dobrych płytek (`ok`) tej
samej kolekcji ze wszystkich linii, liczonego osobno przed i po normalizacji. Dobra płytka mierzona jest od średniej
pozostałych dobrych płytek kolekcji (bez siebie samej). Linie dają światło: 1 zimne, 2 i 3 ciepłe (docs/c3_zbiory.md,
Z6). Kolekcje z obu świateł: Beton Loft (linie 1, 2), Carrara i Mono Biały (linie 1, 3); Grafit jest tylko na linii 1,
Dąb Natura i Terra tylko na liniach 2 i 3 (docs/c3_zbiory.md, tabela 6b).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-09 przed pierwszym uruchomieniem. Znałem wtedy
średnie kolory taśmy i karty w każdym świetle (docs/c3_skrot.md, tabela 3), ale żadnej liczby po normalizacji ani
żadnego ΔE. Progi ΔE i AUC przyjąłem sam.
- N1. Normalizacja ustawia kartę na (118, 118, 118), a pierścień leży w karcie. Sprawdzian: po normalizacji (zdjęcie
  uint8) średnia kwadratu karty w każdym kanale; przed normalizacją odchylenie jasności pikseli pierścienia. Próg
  obalenia: choć jedno zdjęcie z kanałem kwadratu dalej niż 1,0 od 118 albo z odchyleniem jasności pierścienia ponad 6.
- N2. Po normalizacji kolor karty szarości nie przewiduje linii. Sprawdzian: regresja logistyczna (jak sonda skrótu,
  `c3_skrot.sonda`) „linia 1 / linie 2-3” na kolorze pierścienia karty (R, G, B) po normalizacji, AUC z 5-krotnej
  walidacji krzyżowej po partiach na całym treningu (ziarno 2026); obok to samo przed normalizacją i trafność reguły
  progu jasności pierścienia w połowie między medianami obu świateł (jak K4 w docs/c3_zbiory.md). Próg obalenia: AUC po
  normalizacji powyżej 0,60.
- N3. Normalizacja usuwa informację o linii także z koloru taśmy. Sprawdzian: jak N2 na kolorze taśmy (R, G, B). Próg
  obalenia: AUC po normalizacji powyżej 0,60. Spodziewam się obalenia: pod zimnym światłem taśma jest ciemniejsza od
  karty, a pod ciepłym jaśniejsza (docs/c3_skrot.md, tabela 3), więc to raczej dwie różne taśmy, a nie jedno światło.
- N4. Po normalizacji dobra płytka tej samej kolekcji ma ten sam kolor pod oboma światłami. Sprawdzian: ΔE między
  średnim kolorem dobrych płytek kolekcji pod zimnym i pod ciepłym światłem, w trzech kolekcjach z obu świateł. Próg
  obalenia: ΔE po normalizacji powyżej 3,0 w którejkolwiek z nich.
- N5. Po normalizacji ΔE od wzorca kolekcji odróżnia odchyłkę odcienia od dobrej płytki tak samo pod oboma światłami.
  Sprawdzian: AUC „odchyłka / ok” wyniku ΔE wśród zdjęć linii 1 i osobno linii 2-3 (wady innych klas pomijamy).
  Próg obalenia: AUC poniżej 0,70 w którymkolwiek świetle albo AUC pod ciepłym światłem niższe o ponad 0,10 niż pod
  zimnym. Pod ciepłym światłem trening ma tylko 30 zdjęć odchyłki odcienia, więc AUC w tym świetle jest niepewne.
- N6. Po normalizacji sonda skrótu nie odróżnia wady od `ok`. Sprawdzian: regresja logistyczna „wada / ok” na kolorze
  taśmy i pierścienia karty po normalizacji (6 liczb), uczona na części uczącej, AUC na wspólnej walidacji (ta sama
  miara i ten sam zbiór co sonda skrótu w docs/c3_skrot.md). Próg obalenia: AUC powyżej 0,60.

Dwa sprawdziany i jeden opis dopisałem 2026-12-09 po pierwszym uruchomieniu, czyli po wynikach N1-N6, więc są słabsze.
N2 obalił (pierścień karty po normalizacji: AUC 1,000), a w N4 jasne płytki pod ciepłym światłem wyszły po
normalizacji przycięte do 255:
- N2b. Wnętrze karty po normalizacji nie przewiduje linii, a N2 obaliły piksele blisko krawędzi karty. Sprawdzian:
  mnożniki z lewej połowy kwadratu karty (x 10-17), kolor mierzony na prawej połowie (x 18-25, y 294-309), czyli na
  pikselach co najmniej 5 px od krawędzi karty, których mnożniki nie użyły; regresja logistyczna i AUC jak w N2. Próg
  obalenia: AUC powyżej 0,60.
- N4b. Bez przycięcia do 255 dobra płytka tej samej kolekcji ma ten sam kolor pod oboma światłami. Sprawdzian: jak
  N4, ale kolor płytki ze zdjęcia przemnożonego bez zaokrąglenia i przycięcia (wartości ponad 255 zostają). Próg
  obalenia: ΔE powyżej 3,0 w którejkolwiek z trzech kolekcji.
- Opis bez progu: średni kolor pikseli karty po normalizacji według odległości od krawędzi karty (0-12 px), osobno
  w każdym świetle; pokazuje, gdzie na karcie zostaje różnica między światłami.
"""

import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import kolor
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.evals import c3_skrot
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_normalizacja.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_normalizacja.md"
SCIEZKA_CECH = KATALOG / "cechy_c3_normalizacja.csv"
SCIEZKA_RYSUNKU = KATALOG_GLOWNY / "docs" / "img" / "c3_normalizacja.jpg"

PIERSCIEN = {"x": (7, 29), "y": (291, 313)}  # karta: x 5-29, y 289-314 (profil jasności, c3_skrot.STREFA_KARTY)
ZWEZENIE = 6
KLASA_ODCIENIA = "odchylka_odcienia"
KOLEKCJE_WSPOLNE = ("Beton Loft", "Carrara", "Mono Biały")
ZIMNE, CIEPLE = c3_skrot.ZIMNE, c3_skrot.CIEPLE
SWIATLA = (ZIMNE, CIEPLE)
FOLDY = 5
ZIARNO = 2026
PROG_N1_KARTA = 1.0
PROG_N1_PIERSCIEN = 6.0
PROG_N2_AUC = 0.60
PROG_N4_DE = 3.0
PROG_N5_AUC = 0.70
PROG_N5_ROZNICA = 0.10
PROG_N6_AUC = 0.60
ETAPY = ("przed", "po")
ETAPY_PLYTKI = ("przed", "po", "bez_przyciecia")
KANALY = ("r", "g", "b")


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _maska_pierscienia() -> np.ndarray:
    maska = np.zeros((320, 320), bool)
    (x0, x1), (y0, y1) = PIERSCIEN["x"], PIERSCIEN["y"]
    maska[y0:y1, x0:x1] = True
    (kx0, kx1), (ky0, ky1) = kolor.KARTA_SZAROSCI["x"], kolor.KARTA_SZAROSCI["y"]
    maska[ky0:ky1, kx0:kx1] = False
    return maska


MASKA_PIERSCIENIA = _maska_pierscienia()
KARTA_CALA = {"x": (5, 30), "y": (289, 315)}  # cała karta z profilu jasności (c3_skrot.STREFA_KARTY)
POLOWY = {"lewa": (slice(294, 310), slice(10, 18)), "prawa": (slice(294, 310), slice(18, 26))}


def _odleglosc_od_krawedzi() -> np.ndarray:
    """Odległość (px) każdego piksela karty od jej krawędzi, najmniejsza w poziomie i pionie."""
    (x0, x1), (y0, y1) = KARTA_CALA["x"], KARTA_CALA["y"]
    xs, ys = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    return np.minimum.reduce([xs - x0, x1 - 1 - xs, ys - y0, y1 - 1 - ys])


ODLEGLOSC_KARTY = _odleglosc_od_krawedzi()
ODLEGLOSCI = tuple(range(int(ODLEGLOSC_KARTY.max()) + 1))


# --------------------------------------------------------------------------------------------------------------------
# Pomiary na jednym zdjęciu
# --------------------------------------------------------------------------------------------------------------------


def _srednia(obraz: np.ndarray, maska: np.ndarray) -> np.ndarray:
    return obraz[maska].astype(float).mean(axis=0)


def pomiary(obraz: np.ndarray) -> dict:
    """Kolor karty, pierścienia, taśmy i płytki przed i po normalizacji oraz jakość maski."""
    m = c3_skrot.maska_plytki(obraz)
    plytka = cv2.erode(m["maska"].astype(np.uint8), np.ones((2 * ZWEZENIE + 1,) * 2, np.uint8)) > 0
    plytka[c3_skrot.STREFA_KARTY] = False
    wynik: dict = {"czworokat": bool(len(m["wielokat"]) == 4), "piksele_plytki": int(plytka.sum())}
    wynik |= {f"mnoznik_{k}": float(v) for k, v in zip(KANALY, kolor.mnozniki(obraz))}
    jasnosc_pierscienia = obraz[MASKA_PIERSCIENIA].astype(float) @ c3_skrot.WAGI_JASNOSCI
    wynik["odchylenie_jasnosci_pierscienia"] = float(jasnosc_pierscienia.std())
    for etap, o in zip(ETAPY, (obraz, kolor.normalizuj(obraz))):
        for nazwa, wartosci in (
            ("karta", kolor.kolor_karty(o)),
            ("pierscien", _srednia(o, MASKA_PIERSCIENIA)),
            ("tasma", _srednia(o, m["tasma"])),
        ):
            wynik |= {f"{nazwa}_{k}_{etap}": float(v) for k, v in zip(KANALY, wartosci)}
        piksele = o[plytka]
        lab = np.median(kolor.na_lab(piksele), axis=0) if len(piksele) else np.full(3, np.nan)
        wynik |= {f"plytka_{k}_{etap}": float(v) for k, v in zip(("L", "a", "b"), lab)}
        wynik[f"przyciete_{etap}"] = float((piksele == 255).any(axis=1).mean()) if len(piksele) else np.nan
    # N4b: zdjęcie przemnożone bez zaokrąglenia i przycięcia do 255
    bez_przyciecia = obraz[plytka].astype(float) * kolor.mnozniki(obraz)
    lab = np.median(kolor.na_lab(bez_przyciecia), axis=0) if len(bez_przyciecia) else np.full(3, np.nan)
    wynik |= {f"plytka_{k}_bez_przyciecia": float(v) for k, v in zip(("L", "a", "b"), lab)}
    # N2b: mnożniki z lewej połowy kwadratu karty, kolor prawej połowy
    lewa, prawa = (obraz[POLOWY[p]].reshape(-1, 3).astype(float).mean(axis=0) for p in ("lewa", "prawa"))
    wynik |= {f"polowa_{k}_przed": float(v) for k, v in zip(KANALY, prawa)}
    wynik |= {f"polowa_{k}_po": float(v) for k, v in zip(KANALY, prawa * kolor.CEL_KARTY / lewa)}
    # opis: kolor karty po normalizacji według odległości od krawędzi karty
    (x0, x1), (y0, y1) = KARTA_CALA["x"], KARTA_CALA["y"]
    karta_po = kolor.normalizuj(obraz)[y0:y1, x0:x1].astype(float)
    for d in ODLEGLOSCI:
        wynik |= {f"profil_{d}_{k}": float(v) for k, v in zip(KANALY, karta_po[ODLEGLOSC_KARTY == d].mean(axis=0))}
    return wynik


def pomiary_treningu(con) -> pd.DataFrame:
    uczaca, walidacja = wczytaj_podzial(con)
    trening = pd.concat([uczaca.assign(czesc="uczaca"), walidacja.assign(czesc="walidacja")], ignore_index=True)
    wiersze = [pomiary(zdjecia.wczytaj_rgb(s)) for s in trening["sciezka"]]
    cechy = pd.concat([trening.reset_index(drop=True), pd.DataFrame(wiersze)], axis=1)
    cechy["wada"] = (cechy["etykieta"] != "ok").astype(int)
    cechy["swiatlo"] = cechy["linia"].map(c3_skrot._swiatlo)
    cechy["linia_1"] = (cechy["linia"] == 1).astype(int)
    return cechy.sort_values("id_zdjecia").reset_index(drop=True)


# --------------------------------------------------------------------------------------------------------------------
# Karta i taśma: czy przewidują linię (N1, N2, N3) i wadę (N6)
# --------------------------------------------------------------------------------------------------------------------


def _kolumny(nazwa: str, etap: str) -> list[str]:
    return [f"{nazwa}_{k}_{etap}" for k in KANALY]


def auc_krzyzowa(cechy: pd.DataFrame, kolumny: list[str], cel: str) -> float:
    """AUC poza foldem: 5-krotna walidacja krzyżowa po partiach, sonda z `c3_skrot.sonda`."""
    x, y, grupy = cechy[kolumny].to_numpy(), cechy[cel].to_numpy(), cechy["id_partii"].to_numpy()
    wynik = np.full(len(cechy), np.nan)
    for ucz, test in StratifiedGroupKFold(n_splits=FOLDY, shuffle=True, random_state=ZIARNO).split(x, y, grupy):
        wynik[test] = c3_skrot.sonda().fit(x[ucz], y[ucz]).predict_proba(x[test])[:, 1]
    return float(roc_auc_score(y, wynik))


def regula_progu(cechy: pd.DataFrame, kolumny: list[str]) -> dict:
    """Reguła jak K4: próg jasności w połowie między medianami obu świateł; trafność przypisania światła."""
    jasnosc = cechy[kolumny].to_numpy() @ c3_skrot.WAGI_JASNOSCI
    zimne = cechy["linia_1"].to_numpy() == 1
    prog = float((np.median(jasnosc[zimne]) + np.median(jasnosc[~zimne])) / 2)
    gora_zimne = np.median(jasnosc[zimne]) > np.median(jasnosc[~zimne])
    przewidziane = (jasnosc > prog) if gora_zimne else (jasnosc <= prog)
    return {
        "prog_jasnosci": prog,
        "trafnosc": float((przewidziane == zimne).mean()),
        "jasnosc_zimne": [float(jasnosc[zimne].min()), float(np.median(jasnosc[zimne])), float(jasnosc[zimne].max())],
        "jasnosc_cieple": [
            float(jasnosc[~zimne].min()),
            float(np.median(jasnosc[~zimne])),
            float(jasnosc[~zimne].max()),
        ],
    }


def karta_i_tasma(cechy: pd.DataFrame) -> dict:
    wynik: dict = {"kolory": [], "linia": [], "wada_ok": []}
    for (swiatlo, etap), g in [((s, e), cechy[cechy["swiatlo"] == s]) for s in SWIATLA for e in ETAPY]:
        wynik["kolory"].append(
            {"swiatlo": swiatlo, "etap": etap, "zdjecia": len(g)}
            | {
                f"{nazwa}_{k}": float(g[f"{nazwa}_{k}_{etap}"].mean())
                for nazwa in ("karta", "pierscien", "tasma")
                for k in KANALY
            }
        )
    for nazwa in ("karta", "pierscien", "polowa", "tasma"):
        for etap in ETAPY:
            kolumny = _kolumny(nazwa, etap)
            wynik["linia"].append(
                {
                    "cechy": nazwa,
                    "etap": etap,
                    "auc_krzyzowa": auc_krzyzowa(cechy, kolumny, "linia_1"),
                    "rozrzut_kanalow_max": float(cechy[kolumny].std().max()),
                    "regula_progu": regula_progu(cechy, kolumny),
                }
            )
    wynik["profil"] = [
        {"swiatlo": s, "odleglosc_px": d}
        | {k: float(cechy.loc[cechy["swiatlo"] == s, f"profil_{d}_{k}"].mean()) for k in KANALY}
        for s in SWIATLA
        for d in ODLEGLOSCI
    ]
    walidacja = cechy[cechy["czesc"] == "walidacja"]
    for nazwa, kolumny_etapu in (
        ("taśma i pierścień karty", lambda e: _kolumny("tasma", e) + _kolumny("pierscien", e)),
        ("sam pierścień karty", lambda e: _kolumny("pierscien", e)),
        ("sama taśma", lambda e: _kolumny("tasma", e)),
    ):
        for etap in ETAPY:
            w = c3_skrot.wynik_walidacji(cechy, kolumny_etapu(etap))
            y = walidacja["wada"].to_numpy()
            wynik["wada_ok"].append(
                {
                    "cechy": nazwa,
                    "etap": etap,
                    "auc_walidacja": float(roc_auc_score(y, w)),
                    "auc_walidacja_przedzial_95": c3_skrot.przedzial_auc(y, w),
                }
            )
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Odcień płytki: ΔE od wzorca kolekcji (N4, N5)
# --------------------------------------------------------------------------------------------------------------------


def delta_e(cechy: pd.DataFrame) -> pd.DataFrame:
    """ΔE każdej płytki (czworokąt) od średniego koloru dobrych płytek kolekcji, przed i po normalizacji."""
    dane = cechy[cechy["czworokat"]].copy()
    for etap in ETAPY_PLYTKI:
        lab = dane[[f"plytka_{k}_{etap}" for k in ("L", "a", "b")]].to_numpy()
        ok = dane["etykieta"].to_numpy() == "ok"
        de = np.full(len(dane), np.nan)
        for kolekcja in dane["rodzina_kolekcji"].unique():
            w_kolekcji = dane["rodzina_kolekcji"].to_numpy() == kolekcja
            wzorce = lab[w_kolekcji & ok]
            suma, n = wzorce.sum(axis=0), len(wzorce)
            de[w_kolekcji & ~ok] = kolor.delta_e76(lab[w_kolekcji & ~ok], suma / n)
            # dobra płytka: od średniej pozostałych dobrych płytek kolekcji
            de[w_kolekcji & ok] = kolor.delta_e76(lab[w_kolekcji & ok], (suma - lab[w_kolekcji & ok]) / (n - 1))
        dane[f"de_{etap}"] = de
    return dane


def _rozklad(x: pd.Series) -> dict:
    return {
        "zdjecia": int(x.notna().sum()),
        "mediana": float(x.median()),
        "p25": float(x.quantile(0.25)),
        "p75": float(x.quantile(0.75)),
        "srednia": float(x.mean()),
    }


def tabele_odcienia(de: pd.DataFrame) -> dict:
    wynik: dict = {"swiatla": [], "kolekcje": [], "n4": [], "n5": [], "przyciete": []}
    for klasa in (KLASA_ODCIENIA, "ok"):
        for swiatlo in SWIATLA:
            g = de[(de["etykieta"] == klasa) & (de["swiatlo"] == swiatlo)]
            wynik["swiatla"].append(
                {"klasa": klasa, "swiatlo": swiatlo} | {etap: _rozklad(g[f"de_{etap}"]) for etap in ETAPY_PLYTKI}
            )
            for kolekcja, gk in g.groupby("rodzina_kolekcji"):
                wynik["kolekcje"].append(
                    {"klasa": klasa, "swiatlo": swiatlo, "kolekcja": kolekcja}
                    | {etap: _rozklad(gk[f"de_{etap}"]) for etap in ETAPY_PLYTKI}
                )
    ok = de[de["etykieta"] == "ok"]
    for kolekcja in KOLEKCJE_WSPOLNE:
        wiersz: dict = {"kolekcja": kolekcja}
        for etap in ETAPY_PLYTKI:
            kol = [f"plytka_{k}_{etap}" for k in ("L", "a", "b")]
            srednie = {s: ok[(ok["rodzina_kolekcji"] == kolekcja) & (ok["swiatlo"] == s)][kol] for s in SWIATLA}
            wiersz[etap] = {
                "zdjecia": {s: len(srednie[s]) for s in SWIATLA},
                "lab": {s: srednie[s].mean().round(3).tolist() for s in SWIATLA},
                "delta_e": float(kolor.delta_e76(srednie[ZIMNE].mean().to_numpy(), srednie[CIEPLE].mean().to_numpy())),
            }
        wynik["n4"].append(wiersz)
    for swiatlo in SWIATLA:
        g = de[(de["swiatlo"] == swiatlo) & de["etykieta"].isin([KLASA_ODCIENIA, "ok"])]
        y = (g["etykieta"] == KLASA_ODCIENIA).astype(int).to_numpy()
        wynik["n5"].append(
            {
                "swiatlo": swiatlo,
                "odchylka": int(y.sum()),
                "ok": int((1 - y).sum()),
                **{
                    etap: {
                        "auc": float(roc_auc_score(y, g[f"de_{etap}"])),
                        "przedzial_95": c3_skrot.przedzial_auc(y, g[f"de_{etap}"].to_numpy()),
                    }
                    for etap in ETAPY_PLYTKI
                },
            }
        )
    for (swiatlo, kolekcja), g in de.groupby(["swiatlo", "rodzina_kolekcji"]):
        wynik["przyciete"].append(
            {"swiatlo": swiatlo, "kolekcja": kolekcja, "zdjecia": len(g)}
            | {f"przyciete_{etap}_srednio": float(g[f"przyciete_{etap}"].mean()) for etap in ETAPY}
            | {f"przyciete_{etap}_max": float(g[f"przyciete_{etap}"].max()) for etap in ETAPY}
        )
    return wynik


def pominiete(cechy: pd.DataFrame) -> list[dict]:
    g = cechy[~cechy["czworokat"]]
    return [
        {"swiatlo": s, "klasa": k, "zdjecia": int(n)} for (s, k), n in g.groupby(["swiatlo", "etykieta"]).size().items()
    ]


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def sprawdziany(cechy: pd.DataFrame, kt: dict, odc: dict) -> dict:
    odchylka_karty = (cechy[_kolumny("karta", "po")] - kolor.CEL_KARTY).abs().max(axis=1)
    linia = {(w["cechy"], w["etap"]): w for w in kt["linia"]}
    n4 = {w["kolekcja"]: w["po"]["delta_e"] for w in odc["n4"]}
    n4b = {w["kolekcja"]: w["bez_przyciecia"]["delta_e"] for w in odc["n4"]}
    n5 = {w["swiatlo"]: w["po"]["auc"] for w in odc["n5"]}
    n6 = {(w["cechy"], w["etap"]): w for w in kt["wada_ok"]}["taśma i pierścień karty", "po"]["auc_walidacja"]
    return {
        "N1": {
            "karta_po_max_odchylka_od_118": float(odchylka_karty.max()),
            "zdjecia_z_karta_dalej_niz_prog": int((odchylka_karty > PROG_N1_KARTA).sum()),
            "odchylenie_jasnosci_pierscienia_max": float(cechy["odchylenie_jasnosci_pierscienia"].max()),
            "werdykt": _werdykt(
                bool((odchylka_karty > PROG_N1_KARTA).any())
                or bool((cechy["odchylenie_jasnosci_pierscienia"] > PROG_N1_PIERSCIEN).any())
            ),
        },
        "N2": {
            "auc_przed": linia["pierscien", "przed"]["auc_krzyzowa"],
            "auc_po": linia["pierscien", "po"]["auc_krzyzowa"],
            "regula_progu_po": linia["pierscien", "po"]["regula_progu"]["trafnosc"],
            "werdykt": _werdykt(linia["pierscien", "po"]["auc_krzyzowa"] > PROG_N2_AUC),
        },
        "N2b": {
            "auc_przed": linia["polowa", "przed"]["auc_krzyzowa"],
            "auc_po": linia["polowa", "po"]["auc_krzyzowa"],
            "regula_progu_po": linia["polowa", "po"]["regula_progu"]["trafnosc"],
            "werdykt": _werdykt(linia["polowa", "po"]["auc_krzyzowa"] > PROG_N2_AUC),
        },
        "N3": {
            "auc_przed": linia["tasma", "przed"]["auc_krzyzowa"],
            "auc_po": linia["tasma", "po"]["auc_krzyzowa"],
            "regula_progu_po": linia["tasma", "po"]["regula_progu"]["trafnosc"],
            "werdykt": _werdykt(linia["tasma", "po"]["auc_krzyzowa"] > PROG_N2_AUC),
        },
        "N4": {"delta_e_po": n4, "werdykt": _werdykt(any(v > PROG_N4_DE for v in n4.values()))},
        "N4b": {"delta_e_bez_przyciecia": n4b, "werdykt": _werdykt(any(v > PROG_N4_DE for v in n4b.values()))},
        "N5": {
            "auc_po": n5,
            "werdykt": _werdykt(
                min(n5.values()) < PROG_N5_AUC or n5[ZIMNE] - n5[CIEPLE] > PROG_N5_ROZNICA,
            ),
        },
        "N6": {"auc_walidacja_po": n6, "werdykt": _werdykt(n6 > PROG_N6_AUC)},
    }


# --------------------------------------------------------------------------------------------------------------------
# Rysunek: przed i po w obu światłach (tylko trening)
# --------------------------------------------------------------------------------------------------------------------


def _bez_polskich(tekst: str) -> str:
    return tekst.translate(str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ"))


def rysuj(cechy: pd.DataFrame, sciezka: Path, bok: int = 240) -> list[dict]:
    """Wiersze: dobra płytka trzech kolekcji z obu świateł i odchyłka odcienia; kolumny: zimne przed / po, ciepłe."""
    rng = np.random.default_rng(ZIARNO)
    dane = cechy[cechy["czworokat"]]
    wiersze_rys = [(k, "ok") for k in KOLEKCJE_WSPOLNE]
    odchylki = [
        k
        for k in KOLEKCJE_WSPOLNE
        if all(
            ((dane["rodzina_kolekcji"] == k) & (dane["etykieta"] == KLASA_ODCIENIA) & (dane["swiatlo"] == s)).any()
            for s in SWIATLA
        )
    ]
    if odchylki:
        wiersze_rys.append((odchylki[0], KLASA_ODCIENIA))
    wybrane, wiersze = [], []
    for kolekcja, klasa in wiersze_rys:
        kafle = []
        for swiatlo in SWIATLA:
            pula = dane[
                (dane["rodzina_kolekcji"] == kolekcja) & (dane["etykieta"] == klasa) & (dane["swiatlo"] == swiatlo)
            ]
            r = pula.iloc[int(rng.integers(len(pula)))]
            wybrane.append({"kolekcja": kolekcja, "klasa": klasa, "swiatlo": swiatlo, "id_zdjecia": r["id_zdjecia"]})
            obraz = zdjecia.wczytaj_rgb(r["sciezka"])
            for etap, o in zip(ETAPY, (obraz, kolor.normalizuj(obraz))):
                v = cv2.resize(o, (bok, bok), interpolation=cv2.INTER_AREA)
                cv2.rectangle(v, (0, 0), (bok - 1, 18), (0, 0, 0), -1)
                opis = f"linia {r['linia']} | {etap} | {kolekcja} | {klasa}"
                cv2.putText(v, _bez_polskich(opis), (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1)
                kafle.append(v)
        wiersze.append(np.concatenate(kafle, axis=1))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(wiersze, axis=0)).save(sciezka, quality=88)
    return wybrane


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


NAZWY_CECH = {
    "karta": "kwadrat karty (z niego mnożniki)",
    "pierscien": "pierścień karty (N2)",
    "polowa": "prawa połowa kwadratu, mnożniki z lewej (N2b)",
    "tasma": "taśma (N3)",
}
NAZWY_ETAPOW = {"przed": "przed", "po": "po", "bez_przyciecia": "po, bez przycięcia do 255"}


def _trojka(w: dict, nazwa: str) -> str:
    return "; ".join(_l(w[f"{nazwa}_{k}" if nazwa else k], 1) for k in KANALY)


def _rozklad_txt(r: dict) -> str:
    return f"{_l(r['mediana'], 1)} ({_l(r['p25'], 1)}–{_l(r['p75'], 1)})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    kt, odc = w["karta_i_tasma"], w["odcien"]
    t["Kolor karty, pierścienia karty i taśmy przed i po normalizacji (średnie R; G; B)"] = pd.DataFrame(
        [
            {
                "Światło": r["swiatlo"],
                "Etap": r["etap"],
                "Zdjęcia": r["zdjecia"],
                "Kwadrat karty": _trojka(r, "karta"),
                "Pierścień karty": _trojka(r, "pierscien"),
                "Taśma": _trojka(r, "tasma"),
            }
            for r in kt["kolory"]
        ]
    )
    t["Czy kolor przewiduje linię 1 (zimne) wobec linii 2-3 (N2, N2b, N3)"] = pd.DataFrame(
        [
            {
                "Cechy": NAZWY_CECH[r["cechy"]],
                "Etap": r["etap"],
                "AUC krzyżowa": _l(r["auc_krzyzowa"]),
                "Największe odchylenie kanału między zdjęciami": _l(r["rozrzut_kanalow_max"], 2),
                "Reguła progu jasności: trafność": _proc(r["regula_progu"]["trafnosc"]),
                "Jasność zimne (min; mediana; max)": "; ".join(_l(x, 1) for x in r["regula_progu"]["jasnosc_zimne"]),
                "Jasność ciepłe (min; mediana; max)": "; ".join(_l(x, 1) for x in r["regula_progu"]["jasnosc_cieple"]),
            }
            for r in kt["linia"]
        ]
    )
    profil = {(r["swiatlo"], r["odleglosc_px"]): r for r in kt["profil"]}
    t["Karta po normalizacji według odległości od krawędzi karty (średnie R; G; B)"] = pd.DataFrame(
        [
            {
                "Odległość od krawędzi (px)": d,
                "Zimne": _trojka(profil[ZIMNE, d], ""),
                "Ciepłe": _trojka(profil[CIEPLE, d], ""),
                "Ciepłe − zimne (R; G; B)": "; ".join(
                    _l(profil[CIEPLE, d][k] - profil[ZIMNE, d][k], 1) for k in KANALY
                ),
            }
            for d in ODLEGLOSCI
        ]
    )
    t["Sonda „wada / ok” na walidacji przed i po normalizacji (N6)"] = pd.DataFrame(
        [
            {
                "Cechy": r["cechy"],
                "Etap": r["etap"],
                "AUC na walidacji (95%)": f"{_l(r['auc_walidacja'])} ({_l(r['auc_walidacja_przedzial_95'][0])}–"
                f"{_l(r['auc_walidacja_przedzial_95'][1])})",
            }
            for r in kt["wada_ok"]
        ]
    )
    t["ΔE od wzorca kolekcji według światła: mediana (25.–75. percentyl)"] = pd.DataFrame(
        [
            {
                "Klasa": r["klasa"],
                "Światło": r["swiatlo"],
                "Zdjęcia": r["przed"]["zdjecia"],
                "ΔE przed": _rozklad_txt(r["przed"]),
                "ΔE po": _rozklad_txt(r["po"]),
                "ΔE po, bez przycięcia do 255": _rozklad_txt(r["bez_przyciecia"]),
                "Średnia przed; po": f"{_l(r['przed']['srednia'], 1)}; {_l(r['po']['srednia'], 1)}",
            }
            for r in odc["swiatla"]
        ]
    )
    t["ΔE od wzorca kolekcji według kolekcji i światła: mediana (25.–75. percentyl)"] = pd.DataFrame(
        [
            {
                "Klasa": r["klasa"],
                "Kolekcja": r["kolekcja"],
                "Światło": r["swiatlo"],
                "Zdjęcia": r["przed"]["zdjecia"],
                "ΔE przed": _rozklad_txt(r["przed"]),
                "ΔE po": _rozklad_txt(r["po"]),
                "ΔE po, bez przycięcia do 255": _rozklad_txt(r["bez_przyciecia"]),
            }
            for r in sorted(odc["kolekcje"], key=lambda r: (r["klasa"] != KLASA_ODCIENIA, r["kolekcja"], r["swiatlo"]))
        ]
    )
    t["Dobre płytki tej samej kolekcji pod zimnym i ciepłym światłem (N4, N4b)"] = pd.DataFrame(
        [
            {
                "Kolekcja": r["kolekcja"],
                "Etap": NAZWY_ETAPOW[etap],
                "Zdjęcia (zimne; ciepłe)": f"{r[etap]['zdjecia'][ZIMNE]}; {r[etap]['zdjecia'][CIEPLE]}",
                "L*; a*; b* zimne": "; ".join(_l(x, 1) for x in r[etap]["lab"][ZIMNE]),
                "L*; a*; b* ciepłe": "; ".join(_l(x, 1) for x in r[etap]["lab"][CIEPLE]),
                "ΔE zimne – ciepłe": _l(r[etap]["delta_e"], 1),
            }
            for r in odc["n4"]
            for etap in ETAPY_PLYTKI
        ]
    )
    t["AUC „odchyłka odcienia / ok” wyniku ΔE w każdym świetle (N5)"] = pd.DataFrame(
        [
            {
                "Światło": r["swiatlo"],
                "Odchyłka; ok": f"{r['odchylka']}; {r['ok']}",
                **{
                    f"AUC {NAZWY_ETAPOW[etap]} (95%)": f"{_l(r[etap]['auc'])} ({_l(r[etap]['przedzial_95'][0])}–"
                    f"{_l(r[etap]['przedzial_95'][1])})"
                    for etap in ETAPY_PLYTKI
                },
            }
            for r in odc["n5"]
        ]
    )
    t["Piksele płytki przycięte do 255 (średnio; najwięcej na jednym zdjęciu)"] = pd.DataFrame(
        [
            {
                "Światło": r["swiatlo"],
                "Kolekcja": r["kolekcja"],
                "Zdjęcia": r["zdjecia"],
                "Przed": f"{_proc(r['przyciete_przed_srednio'])}; {_proc(r['przyciete_przed_max'])}",
                "Po": f"{_proc(r['przyciete_po_srednio'])}; {_proc(r['przyciete_po_max'])}",
            }
            for r in odc["przyciete"]
        ]
    )
    t["Zdjęcia pominięte w ΔE (maska bez czworokąta)"] = pd.DataFrame(
        [{"Światło": r["swiatlo"], "Klasa": r["klasa"], "Zdjęcia": r["zdjecia"]} for r in w["pominiete"]]
    )
    t["Sprawdziany N1-N6 (N2b i N4b dopisane po wynikach)"] = pd.DataFrame(
        [
            {
                "#": k,
                "Wynik": json.dumps({a: b for a, b in v.items() if a != "werdykt"}, ensure_ascii=False),
                "Werdykt": v["werdykt"],
            }
            for k, v in w["sprawdziany"].items()
        ]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: normalizacja kolorów (generuje api/api/ai/wady_model/evals/c3_normalizacja.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    con = polacz()
    cechy = pomiary_treningu(con)
    kolumny_csv = ["id_zdjecia", "czesc", "etykieta", "linia", "swiatlo", "rodzina_kolekcji", "id_partii", "czworokat"]
    kolumny_csv += [
        c for c in cechy.columns if c.split("_")[0] in ("mnoznik", "karta", "pierscien", "polowa", "tasma", "plytka")
    ]
    kolumny_csv += ["przyciete_przed", "przyciete_po", "odchylenie_jasnosci_pierscienia", "piksele_plytki"]
    de = delta_e(cechy)
    kolumny_de = [f"de_{etap}" for etap in ETAPY_PLYTKI]
    cechy = cechy.merge(de[["id_zdjecia", *kolumny_de]], on="id_zdjecia", how="left")
    cechy[kolumny_csv + kolumny_de].round(4).to_csv(SCIEZKA_CECH, index=False)
    print(f"Pomiary {len(cechy)} zdjęć treningu: {SCIEZKA_CECH}", flush=True)

    kt = karta_i_tasma(cechy)
    odc = tabele_odcienia(de)
    wyniki = c3_skrot._na_json(
        {
            "parametry": {
                "cel_karty": kolor.CEL_KARTY,
                "karta_szarosci": kolor.KARTA_SZAROSCI,
                "pierscien": PIERSCIEN,
                "zwezenie_maski_px": ZWEZENIE,
                "delta_e": "CIE 1976 (ΔE*ab), CIELAB z sRGB, biel D65",
                "kolor_plytki": "mediana L*, a*, b* pikseli maski zwężonej o 6 px",
                "foldy": FOLDY,
                "ziarno": ZIARNO,
            },
            "zdjecia": len(cechy),
            "karta_i_tasma": kt,
            "odcien": odc,
            "pominiete": pominiete(cechy),
            "sprawdziany": sprawdziany(cechy, kt, odc),
            "rysunek": rysuj(cechy, SCIEZKA_RYSUNKU),
        }
    )
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
