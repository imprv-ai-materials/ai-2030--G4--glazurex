"""C3: skrót „światło = wada” w Wadach płytek v1: kolory tła i karty, linie test_A i test_B (docs/c3_skrot.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`; ocena `v1_transfer` na test_A i test_B zapisana
wcześniej przez `porownanie.py --zbior …`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_skrot

Część 1: sam trening. Na każdym z 2 200 zdjęć zbioru `trening` OpenCV wyznacza maskę płytki: rozmywa zdjęcie
(Gauss, sigma `ROZMYCIE`), liczy w przestrzeni Lab odległość każdego piksela od mediany koloru ramki kadru (pas
`RAMKA` px przy krawędziach, bez rogu z kartą), progiem Otsu na logarytmie tej odległości oddziela piksele „inne niż
taśma”, czyści wynik otwarciem i zamknięciem, bierze największy kontur i upraszcza go (`cv2.approxPolyDP`) do
czworokąta, zwiększając dokładność uproszczenia aż do `EPSILONY[-1]` obwodu. Taśma to piksele poza maską płytki i poza
pikselami „innymi niż taśma”, oddalone od nich o co najmniej `MARGINES_TASMY` px, i poza strefą karty szarości
(`STREFA_KARTY`). Cechy zdjęcia: średni kolor taśmy (R, G, B) i średni kolor karty szarości (R, G, B) w stałym kwadracie
`KARTA_SZAROSCI` z docs/c3_zbiory.md (tabela 11). Sonda skrótu to regresja logistyczna „wada / ok” (standaryzacja,
`LogisticRegression` z domyślnym C = 1) na samych tych sześciu liczbach, uczona na części uczącej treningu; AUC liczymy
na wspólnej walidacji (`evals/podzial_walidacji.json`) i w 5-krotnej walidacji krzyżowej po partiach na całym treningu.
Zdjęć testowych ta część nie czyta (CLAUDE.md, zasada 1): kolory liczymy tylko na treningu i sondy nie oceniamy na
testach, bo nie jest wersją modelu.

Część 2: zbiory testowe. Skrypt nie liczy przewidywań i nie otwiera zdjęć testowych. Czyta przewidywania `v1_transfer`
zapisane przez `porownanie.py` przy jedynej ocenie każdego zbioru (`predykcje/v1_transfer_test_A.csv`,
`predykcje/v1_transfer_test_B.csv`) i dzieli je według linii tym samym kodem miar (`porownanie.miary`). Macierz
pomyłek i miary całego test_B pochodzą z `wyniki_porownanie.json`.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-09 przed uruchomieniem tego skryptu i przed
oceną test_B. Znałem wtedy wyniki walidacji i test_A w podziale na światło (docs/c3_v1_transfer.md, docs/c3_test_a.md),
ale nie w podziale na linię, i nie znałem żadnego AUC sondy. Parametry maski ustaliłem, oglądając nakładki na 85
zdjęciach treningu (siatki 33 i 48 zdjęć oraz 4 zdjęcia kolekcji Grafit, ciemnej płytki na ciemnej taśmie). Nakładki
miały podpisaną klasę i na kilku zdjęciach wad płytka wychodziła poza kadr; stąd dodatkowy sprawdzian S5.
- S1. Sam kolor taśmy i karty szarości, bez jednego piksela płytki, odróżnia w treningu wadę od `ok` (trening ma
  skrót). Sprawdzian: AUC sondy na walidacji wobec AUC tej samej sondy po `PERMUTACJE` permutacjach etykiet części
  uczącej (ziarno `ZIARNO`). Próg obalenia: AUC poniżej 0,70 albo nie większe niż 99. percentyl AUC po permutacjach.
- S2. Cały sygnał kolorów to światło linii: w obrębie jednego światła kolory nie odróżniają wady od `ok`. Sprawdzian:
  sonda uczona osobno w każdym świetle, AUC z 5-krotnej walidacji krzyżowej po partiach (`StratifiedGroupKFold`,
  grupy = `id_partii`, ziarno `ZIARNO`) na całym treningu. Próg obalenia: AUC powyżej 0,60 w którymkolwiek świetle.
- S3. Maska oddziela płytkę od taśmy, więc kolor taśmy nie zawiera pikseli płytki. Sprawdzian: na każdym zdjęciu
  treningu: czy kontur dał się uprościć do czworokąta, odchylenie jasności pikseli taśmy (taśma ma drobną, jednolitą
  fakturę; piksele płytki albo cienia podniosłyby je) i liczba pikseli taśmy. Próg obalenia: czworokąt na mniej niż
  95% zdjęć albo odchylenie jasności taśmy powyżej 10 na więcej niż 1% zdjęć albo choć jedno zdjęcie z mniej niż
  1 000 pikseli taśmy.
- S4. AUC sondy nie zależy od wylosowanej walidacji. Sprawdzian: AUC z 5-krotnej walidacji krzyżowej po partiach na
  całym treningu wobec AUC na walidacji. Próg obalenia: różnica ponad 0,05.
- S5 (poza zadaniem). Położenie płytki w kadrze nie jest drugim skrótem. Sprawdzian: jak S2, ale sonda na udziale
  płytki w kadrze, dotknięciu krawędzi kadru i środku maski (x, y). Próg obalenia: AUC powyżej 0,60 w którymkolwiek
  świetle.
- L1. Na test_A linie 2 i 3 (to samo ciepłe światło i ta sama kamera B) dają ten sam wynik `v1_transfer`, czyli
  wynik zależy od światła, a nie od linii. Sprawdzian: odsetek wad nazwanych dowolną wadą i odsetek `ok` odesłanych do
  kontrolera w linii 2 wobec linii 3. Próg obalenia: wady różnią się o ponad 20 punktów procentowych albo odesłania
  o ponad 10. Linie 2 i 3 mają na test_A po kilkanaście zdjęć wad, więc L1 wykryje tylko dużą różnicę.
- L2. To samo na test_B (tylko linie 2 i 3, po 300 zdjęć wad i `ok` razem). Próg obalenia jak w L1.
Sprawdziany test_B jako całości (T1, T2, T4-T7) liczy i zapisuje `porownanie.py`; ten skrypt je tylko przepisuje.

Dwa sprawdziany dopisałem 2026-12-09 po pierwszym uruchomieniu, czyli po wynikach S1-S5, L1, L2 i test_B, więc są
słabsze niż te powyżej:
- S1b. To samo pytanie co S1 z poprawionym punktem odniesienia. W S1 tasowałem tylko etykiety części uczącej, a etykiety
  walidacji zostawały prawdziwe. Kolory tworzą dwa skupiska (dwa światła), więc sonda z przetasowanymi etykietami
  i tak wskazuje oś światła, raz w jedną, raz w drugą stronę, i na prawdziwej walidacji daje AUC około 0,8 albo 0,2.
  Sprawdzian: `PERMUTACJE` razy tasuję niezależnie etykiety części uczącej i walidacji (ziarno `ZIARNO`), czyli
  zrywam związek kolorów z etykietą w obu częściach. Próg obalenia: AUC sondy nie większe niż 99. percentyl AUC po
  permutacjach.
- S6. `v1_transfer` odróżnia wadę od `ok` także pod ciepłym światłem, czyli porządkuje zdjęcia wad wyżej niż dobre
  płytki, a skrót przesuwa tylko próg decyzji (klasa o najwyższym p). Sprawdzian: AUC „wada / ok” wyniku
  p wady = 1 − p(`ok`) z zapisanych przewidywań `v1_transfer` na test_B (samo ciepłe światło). AUC na test_B policzyłem
  dopiero po zapisaniu tego progu; AUC pod ciepłym światłem na walidacji (23 zdjęcia wad) znałem już wcześniej. Próg
  obalenia: AUC na test_B nie większe niż 0,70. Progu decyzji na test_B nie dobieram (zasada 1).
"""

import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import kolor
from api.ai.wady_model.base import KLASY, KRYTYCZNE
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.evals import porownanie
from api.ai.wady_model.evals.porownanie import _l, _proc, _ulamek, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_skrot.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_skrot.md"
SCIEZKA_CECH = KATALOG / "cechy_c3_skrot.csv"
SCIEZKA_NAKLADEK = KATALOG_GLOWNY / "docs" / "img" / "c3_skrot_maski.jpg"
SCIEZKA_PREDYKCJI = KATALOG / "predykcje"
WERSJA = "v1_transfer"
ZBIORY_TESTOWE = ("test_A", "test_B")

# Maska płytki
ROZMYCIE = 3.0
RAMKA = 8
STREFA_KARTY = (slice(284, 320), slice(0, 35))  # y, x: karta zajmuje x 5-29 i y 289-314 (profil jasności), +5 px
KARTA_SZAROSCI = kolor.KARTA_SZAROSCI  # kwadrat wewnątrz karty, jak w c3_zbiory.py (sprawdzian K4)
OTWARCIE = 7
ZAMKNIECIE = 11
EPSILONY = (0.01, 0.02, 0.03, 0.04, 0.05)
MARGINES_TASMY = 7
WAGI_JASNOSCI = np.array([0.299, 0.587, 0.114])

# Sonda i sprawdziany
KOLORY = ["tasma_r", "tasma_g", "tasma_b", "karta_r", "karta_g", "karta_b"]
POLOZENIE = ["udzial_plytki", "dotyka_krawedzi", "srodek_x", "srodek_y"]
ZESTAWY = {
    "kolory taśmy i karty": KOLORY,
    "sam kolor taśmy": KOLORY[:3],
    "sam kolor karty": KOLORY[3:],
    "położenie płytki (S5)": POLOZENIE,
}
ZESTAW_GLOWNY = "kolory taśmy i karty"
ZESTAW_POLOZENIA = "położenie płytki (S5)"
REGULA_LINII = "reguła „linia 1 = wada”"
ZIMNE, CIEPLE = porownanie.ZIMNE, porownanie.CIEPLE
PERMUTACJE = 1000
LOSOWANIA = 1000
FOLDY = 5
ZIARNO = 2026
PROG_S1_AUC = 0.70
PROG_S2_AUC = 0.60
PROG_S3_CZWOROKAT = 0.95
PROG_S3_ODCHYLENIE = 10.0
PROG_S3_UDZIAL_ODCHYLENIA = 0.01
PROG_S3_PIKSELE = 1000
PROG_S4 = 0.05
PROG_L_WADY_PP = 20.0
PROG_L_KONTROLER_PP = 10.0
PROG_S6_AUC = 0.70


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _swiatlo(linia: int) -> str:
    return ZIMNE if int(linia) == 1 else CIEPLE


# --------------------------------------------------------------------------------------------------------------------
# Maska płytki i kolory
# --------------------------------------------------------------------------------------------------------------------


def maska_plytki(obraz: np.ndarray) -> dict:
    """Maska płytki (największy czworokąt), piksele „inne niż taśma” i piksele taśmy dla zdjęcia RGB uint8."""
    wys, szer = obraz.shape[:2]
    lab = cv2.cvtColor(cv2.GaussianBlur(obraz.astype(np.float32) / 255.0, (0, 0), ROZMYCIE), cv2.COLOR_RGB2LAB)
    ramka = np.zeros((wys, szer), bool)
    ramka[:RAMKA, :] = ramka[-RAMKA:, :] = ramka[:, :RAMKA] = ramka[:, -RAMKA:] = True
    ramka[STREFA_KARTY] = False
    odleglosc = np.linalg.norm(lab - np.median(lab[ramka], axis=0), axis=2)
    skala = np.log1p(100.0)
    log8 = np.clip(np.log1p(odleglosc) / skala * 255, 0, 255).astype(np.uint8)
    prog, inne = cv2.threshold(log8, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    inne[STREFA_KARTY] = 0
    inne = cv2.morphologyEx(inne, cv2.MORPH_OPEN, np.ones((OTWARCIE, OTWARCIE), np.uint8))
    inne = cv2.morphologyEx(inne, cv2.MORPH_CLOSE, np.ones((ZAMKNIECIE, ZAMKNIECIE), np.uint8))
    kontury, _ = cv2.findContours(inne, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    maska = np.zeros((wys, szer), np.uint8)
    wielokat = np.zeros((0, 1, 2), np.int32)
    if kontury:
        kontur = max(kontury, key=cv2.contourArea)
        obwod = cv2.arcLength(kontur, True)
        for eps in EPSILONY:
            wielokat = cv2.approxPolyDP(kontur, eps * obwod, True)
            if len(wielokat) <= 4:
                break
        cv2.fillPoly(maska, [wielokat], 1)
    zajete = np.maximum(maska, (inne > 0).astype(np.uint8))
    bok = 2 * MARGINES_TASMY + 1
    tasma = cv2.dilate(zajete, np.ones((bok, bok), np.uint8)) == 0
    tasma[STREFA_KARTY] = False
    return {
        "maska": maska.astype(bool),
        "wielokat": wielokat,
        "tasma": tasma,
        "prog_odleglosci": float(np.expm1(prog / 255 * skala)),
    }


def cechy_zdjecia(obraz: np.ndarray) -> dict:
    """Kolor taśmy i karty szarości oraz miary jakości i położenia maski płytki."""
    m = maska_plytki(obraz)
    piksele = obraz.astype(float)
    tasma = piksele[m["tasma"]]
    (x0, x1), (y0, y1) = KARTA_SZAROSCI["x"], KARTA_SZAROSCI["y"]
    karta = piksele[y0:y1, x0:x1].reshape(-1, 3)
    maska = m["maska"]
    ys, xs = np.nonzero(maska)
    brzeg = maska[0, :].any() or maska[-1, :].any() or maska[:, 0].any() or maska[:, -1].any()
    return {
        "tasma_r": float(tasma[:, 0].mean()) if len(tasma) else np.nan,
        "tasma_g": float(tasma[:, 1].mean()) if len(tasma) else np.nan,
        "tasma_b": float(tasma[:, 2].mean()) if len(tasma) else np.nan,
        "karta_r": float(karta[:, 0].mean()),
        "karta_g": float(karta[:, 1].mean()),
        "karta_b": float(karta[:, 2].mean()),
        "wierzcholki": int(len(m["wielokat"])),
        "czworokat": bool(len(m["wielokat"]) == 4),
        "piksele_tasmy": int(m["tasma"].sum()),
        "odchylenie_jasnosci_tasmy": float((tasma @ WAGI_JASNOSCI).std()) if len(tasma) else np.nan,
        "udzial_plytki": float(maska.mean()),
        "dotyka_krawedzi": float(brzeg),
        "srodek_x": float(xs.mean() / maska.shape[1]) if len(xs) else np.nan,
        "srodek_y": float(ys.mean() / maska.shape[0]) if len(ys) else np.nan,
        "prog_odleglosci": m["prog_odleglosci"],
    }


def cechy_treningu(con) -> pd.DataFrame:
    uczaca, walidacja = wczytaj_podzial(con)
    trening = pd.concat([uczaca.assign(czesc="uczaca"), walidacja.assign(czesc="walidacja")], ignore_index=True)
    wiersze = [cechy_zdjecia(zdjecia.wczytaj_rgb(s)) for s in trening["sciezka"]]
    cechy = pd.concat([trening.reset_index(drop=True), pd.DataFrame(wiersze)], axis=1)
    cechy["wada"] = (cechy["etykieta"] != "ok").astype(int)
    cechy["swiatlo"] = cechy["linia"].map(_swiatlo)
    return cechy.sort_values("id_zdjecia").reset_index(drop=True)


# --------------------------------------------------------------------------------------------------------------------
# Sonda skrótu: regresja logistyczna „wada / ok”
# --------------------------------------------------------------------------------------------------------------------


def sonda() -> Pipeline:
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


def _auc(y: np.ndarray, wynik: np.ndarray) -> float | None:
    return float(roc_auc_score(y, wynik)) if len(np.unique(y)) == 2 else None


def przedzial_auc(y: np.ndarray, wynik: np.ndarray) -> list[float]:
    """Przedział 95% AUC: bootstrap po zdjęciach (`LOSOWANIA` losowań, ziarno `ZIARNO`)."""
    rng = np.random.default_rng(ZIARNO)
    probki = []
    for _ in range(LOSOWANIA):
        i = rng.integers(0, len(y), len(y))
        if len(np.unique(y[i])) == 2:
            probki.append(roc_auc_score(y[i], wynik[i]))
    return [float(np.quantile(probki, 0.025)), float(np.quantile(probki, 0.975))]


def wynik_walidacji(cechy: pd.DataFrame, kolumny: list[str]) -> np.ndarray:
    """p(wada) sondy uczonej na części uczącej dla zdjęć walidacji (w kolejności `cechy`)."""
    uczaca, walidacja = cechy[cechy["czesc"] == "uczaca"], cechy[cechy["czesc"] == "walidacja"]
    model = sonda().fit(uczaca[kolumny].to_numpy(), uczaca["wada"].to_numpy())
    return model.predict_proba(walidacja[kolumny].to_numpy())[:, 1]


def wynik_krzyzowy(cechy: pd.DataFrame, kolumny: list[str]) -> np.ndarray:
    """p(wada) poza foldem: 5-krotna walidacja krzyżowa po partiach na wierszach `cechy`."""
    x, y, grupy = cechy[kolumny].to_numpy(), cechy["wada"].to_numpy(), cechy["id_partii"].to_numpy()
    wynik = np.full(len(cechy), np.nan)
    foldy = StratifiedGroupKFold(n_splits=FOLDY, shuffle=True, random_state=ZIARNO)
    for ucz, test in foldy.split(x, y, grupy):
        wynik[test] = sonda().fit(x[ucz], y[ucz]).predict_proba(x[test])[:, 1]
    return wynik


def _auc_w_swietle(cechy: pd.DataFrame, wynik: np.ndarray) -> dict[str, float | None]:
    return {s: _auc(cechy["wada"].to_numpy()[m], wynik[m]) for s in (ZIMNE, CIEPLE) for m in [cechy["swiatlo"] == s]}


def ocena_zestawow(cechy: pd.DataFrame, p_v1_walidacji: pd.Series) -> list[dict]:
    """AUC każdego zestawu cech, reguły linii i `v1_transfer` (p wady = 1 − p_ok) na walidacji i w krzyżowej."""
    walidacja = cechy[cechy["czesc"] == "walidacja"].reset_index(drop=True)
    y = walidacja["wada"].to_numpy()
    wiersze = []
    for nazwa, kolumny in ZESTAWY.items():
        w = wynik_walidacji(cechy, kolumny)
        krzyzowy = wynik_krzyzowy(cechy, kolumny)
        w_swietle = {s: wynik_krzyzowy(cechy[cechy["swiatlo"] == s], kolumny) for s in (ZIMNE, CIEPLE)}
        wiersze.append(
            {
                "zestaw": nazwa,
                "cechy": kolumny,
                "auc_walidacja": _auc(y, w),
                "auc_walidacja_przedzial_95": przedzial_auc(y, w),
                "auc_walidacja_w_swietle": _auc_w_swietle(walidacja, w),
                "auc_krzyzowa": _auc(cechy["wada"].to_numpy(), krzyzowy),
                "auc_krzyzowa_w_swietle_osobna_sonda": {
                    s: _auc(cechy.loc[cechy["swiatlo"] == s, "wada"].to_numpy(), w_swietle[s]) for s in w_swietle
                },
            }
        )
    for nazwa, w in [
        (REGULA_LINII, (walidacja["linia"] == 1).astype(float).to_numpy()),
        (f"`{WERSJA}`: p wady = 1 − p(`ok`)", 1 - walidacja["id_zdjecia"].map(p_v1_walidacji).to_numpy()),
    ]:
        wiersze.append(
            {
                "zestaw": nazwa,
                "cechy": [],
                "auc_walidacja": _auc(y, w),
                "auc_walidacja_przedzial_95": przedzial_auc(y, w),
                "auc_walidacja_w_swietle": _auc_w_swietle(walidacja, w),
                "auc_krzyzowa": None,
                "auc_krzyzowa_w_swietle_osobna_sonda": {},
            }
        )
    return wiersze


def permutacje_s1(cechy: pd.DataFrame, kolumny: list[str], tasuj_walidacje: bool = False) -> np.ndarray:
    """AUC sondy na walidacji po `PERMUTACJE` permutacjach etykiet części uczącej (S1), a z `tasuj_walidacje`
    także, niezależnie, etykiet walidacji (S1b)."""
    uczaca, walidacja = cechy[cechy["czesc"] == "uczaca"], cechy[cechy["czesc"] == "walidacja"]
    x_u, y_u = uczaca[kolumny].to_numpy(), uczaca["wada"].to_numpy()
    x_w, y_w = walidacja[kolumny].to_numpy(), walidacja["wada"].to_numpy()
    rng = np.random.default_rng(ZIARNO)
    wyniki = []
    for _ in range(PERMUTACJE):
        model = sonda().fit(x_u, rng.permutation(y_u))
        y = rng.permutation(y_w) if tasuj_walidacje else y_w
        wyniki.append(roc_auc_score(y, model.predict_proba(x_w)[:, 1]))
    return np.array(wyniki)


def _sprawdzian_permutacji(auc: float, auc_perm: np.ndarray, prog_auc: float | None) -> dict:
    p99 = float(np.quantile(auc_perm, 0.99))
    return {
        "auc_walidacja": auc,
        "auc_permutacje_mediana": float(np.median(auc_perm)),
        "auc_permutacje_p99": p99,
        "auc_permutacje_max": float(auc_perm.max()),
        "permutacje_z_auc_nie_mniejszym": int((auc_perm >= auc).sum()),
        "p": float((1 + (auc_perm >= auc).sum()) / (1 + len(auc_perm))),
        "werdykt": _werdykt((prog_auc is not None and auc < prog_auc) or auc <= p99),
    }


def jakosc_maski(cechy: pd.DataFrame) -> dict:
    odch = cechy["odchylenie_jasnosci_tasmy"]
    return {
        "zdjecia": len(cechy),
        "czworokat": int(cechy["czworokat"].sum()),
        "udzial_czworokat": float(cechy["czworokat"].mean()),
        "wierzcholki": {str(k): int(v) for k, v in cechy["wierzcholki"].value_counts().sort_index().items()},
        "odchylenie_jasnosci_tasmy_ponad_prog": int((odch > PROG_S3_ODCHYLENIE).sum()),
        "udzial_odchylenia_ponad_prog": float((odch > PROG_S3_ODCHYLENIE).mean()),
        "piksele_tasmy_min": int(cechy["piksele_tasmy"].min()),
        "zdjecia_ponizej_progu_pikseli": int((cechy["piksele_tasmy"] < PROG_S3_PIKSELE).sum()),
        "w_swietle": [
            {
                "swiatlo": s,
                "zdjecia": len(g),
                "czworokat": int(g["czworokat"].sum()),
                "odchylenie_jasnosci_tasmy_mediana": float(g["odchylenie_jasnosci_tasmy"].median()),
                "odchylenie_jasnosci_tasmy_max": float(g["odchylenie_jasnosci_tasmy"].max()),
                "piksele_tasmy_mediana": float(g["piksele_tasmy"].median()),
                "piksele_tasmy_min": int(g["piksele_tasmy"].min()),
                "udzial_plytki_mediana": float(g["udzial_plytki"].median()),
            }
            for s in (ZIMNE, CIEPLE)
            for g in [cechy[cechy["swiatlo"] == s]]
        ],
        "w_klasach": [
            {
                "klasa": k,
                "zdjecia": len(g),
                "czworokat": int(g["czworokat"].sum()),
                "dotyka_krawedzi": int(g["dotyka_krawedzi"].sum()),
                "odchylenie_jasnosci_tasmy_mediana": float(g["odchylenie_jasnosci_tasmy"].median()),
            }
            for k in KLASY
            for g in [cechy[cechy["etykieta"] == k]]
        ],
    }


def kolory_w_grupach(cechy: pd.DataFrame) -> list[dict]:
    """Średnie kolory taśmy i karty w każdym świetle osobno dla `ok` i wad (opis, bez modelu)."""
    wiersze = []
    for (swiatlo, wada), g in cechy.groupby(["swiatlo", "wada"], sort=False):
        wiersze.append(
            {"swiatlo": swiatlo, "grupa": "wada" if wada else "ok", "zdjecia": len(g)}
            | {k: float(g[k].mean()) for k in KOLORY}
        )
    kolejnosc = {(ZIMNE, "ok"): 0, (ZIMNE, "wada"): 1, (CIEPLE, "ok"): 2, (CIEPLE, "wada"): 3}
    return sorted(wiersze, key=lambda w: kolejnosc[(w["swiatlo"], w["grupa"])])


def sprawdziany_treningu(zestawy: list[dict], auc_perm: np.ndarray, auc_perm_b: np.ndarray, jakosc: dict) -> dict:
    z = {w["zestaw"]: w for w in zestawy}
    glowny, polozenie = z[ZESTAW_GLOWNY], z[ZESTAW_POLOZENIA]
    auc = glowny["auc_walidacja"]
    w_swietle = glowny["auc_krzyzowa_w_swietle_osobna_sonda"]
    w_swietle_pol = polozenie["auc_krzyzowa_w_swietle_osobna_sonda"]
    return {
        "S1": _sprawdzian_permutacji(auc, auc_perm, PROG_S1_AUC),
        "S1b": _sprawdzian_permutacji(auc, auc_perm_b, None),
        "S2": {"auc_w_swietle": w_swietle, "werdykt": _werdykt(any(v > PROG_S2_AUC for v in w_swietle.values()))},
        "S3": {
            "udzial_czworokat": jakosc["udzial_czworokat"],
            "udzial_odchylenia_ponad_prog": jakosc["udzial_odchylenia_ponad_prog"],
            "piksele_tasmy_min": jakosc["piksele_tasmy_min"],
            "werdykt": _werdykt(
                jakosc["udzial_czworokat"] < PROG_S3_CZWOROKAT
                or jakosc["udzial_odchylenia_ponad_prog"] > PROG_S3_UDZIAL_ODCHYLENIA
                or jakosc["piksele_tasmy_min"] < PROG_S3_PIKSELE
            ),
        },
        "S4": {
            "auc_walidacja": auc,
            "auc_krzyzowa": glowny["auc_krzyzowa"],
            "roznica": glowny["auc_krzyzowa"] - auc,
            "werdykt": _werdykt(abs(glowny["auc_krzyzowa"] - auc) > PROG_S4),
        },
        "S5": {
            "auc_w_swietle": w_swietle_pol,
            "werdykt": _werdykt(any(v > PROG_S2_AUC for v in w_swietle_pol.values())),
        },
    }


# --------------------------------------------------------------------------------------------------------------------
# Część 2: zbiory testowe według linii (z zapisanych przewidywań)
# --------------------------------------------------------------------------------------------------------------------


def auc_v1(pred: pd.DataFrame) -> dict:
    """AUC „wada / ok” wyniku p wady = 1 − p(`ok`) z zapisanych przewidywań, z przedziałem 95% (bootstrap)."""
    y, wynik = (pred["etykieta"] != "ok").astype(int).to_numpy(), 1 - pred["p_ok"].to_numpy()
    return {"auc": _auc(y, wynik), "przedzial_95": przedzial_auc(y, wynik) if _auc(y, wynik) is not None else None}


def miary_linii(pred: pd.DataFrame) -> list[dict]:
    wiersze = []
    for linia, g in pred.groupby("linia"):
        m = porownanie.miary(g)
        y, p = g["etykieta"].to_numpy(), g["przewidziana"].to_numpy()
        wady, krytyczne, ok = y != "ok", np.isin(y, list(KRYTYCZNE)), y == "ok"
        obecne = sorted(set(y))
        wiersze.append(
            {
                "linia": int(linia),
                "swiatlo": _swiatlo(linia),
                "zdjecia": len(g),
                "klasy_obecne": len(obecne),
                "trafnosc": m["trafnosc"],
                "macro_f1_klas_obecnych": float(f1_score(y, p, labels=obecne, average="macro", zero_division=0)),
                "wady_nazwane_wada": porownanie._odsetek((p[wady] != "ok").sum(), wady.sum()),
                "krytyczne_nazwane_wada": porownanie._odsetek((p[krytyczne] != "ok").sum(), krytyczne.sum()),
                "ok_do_kontrolera": porownanie._odsetek((p[ok] != "ok").sum(), ok.sum()),
                "auc_wada_ok": auc_v1(g),
                "czulosc_klas": {k["klasa"]: k["czulosc"] for k in m["klasy"] if k["zdjecia"] > 0},
                "zdjecia_klas": {k["klasa"]: k["zdjecia"] for k in m["klasy"]},
            }
        )
    return wiersze


def sprawdzian_linii(linie: list[dict]) -> dict:
    """L1 / L2: linia 2 wobec linii 3 (to samo ciepłe światło)."""
    lw = {w["linia"]: w for w in linie}
    if 2 not in lw or 3 not in lw:
        return {"werdykt": porownanie.NIE_DOTYCZY, "powod": "brak linii 2 albo 3"}
    wady = porownanie._roznica_pp(lw[2]["wady_nazwane_wada"], lw[3]["wady_nazwane_wada"])
    kontroler = porownanie._roznica_pp(lw[2]["ok_do_kontrolera"], lw[3]["ok_do_kontrolera"])
    return {
        "roznica_wady_pp": wady,
        "roznica_kontroler_pp": kontroler,
        "werdykt": _werdykt(abs(wady) > PROG_L_WADY_PP or abs(kontroler) > PROG_L_KONTROLER_PP),
    }


def czesc_testowa() -> dict:
    wyniki = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    wynik: dict = {"zbiory": {}}
    for zbior, nazwa in zip(ZBIORY_TESTOWE, ("L1", "L2")):
        sciezka = SCIEZKA_PREDYKCJI / f"{WERSJA}_{zbior}.csv"
        if not sciezka.exists() or WERSJA not in wyniki["zbiory"].get(zbior, {}).get("wersje", {}):
            raise FileNotFoundError(f"Brak oceny {WERSJA} na {zbior}: najpierw porownanie.py --zbior {zbior}")
        pred = pd.read_csv(sciezka)
        linie = miary_linii(pred)
        z = wyniki["zbiory"][zbior]
        wynik["zbiory"][zbior] = {
            "linie": linie,
            "auc_wada_ok": auc_v1(pred),
            "auc_wada_ok_w_swietle": {
                s: auc_v1(g)
                for s in (ZIMNE, CIEPLE)
                for g in [pred[pred["linia"].map(_swiatlo) == s]]
                if g["etykieta"].nunique() > 1
            },
            "sprawdzian": {nazwa: sprawdzian_linii(linie)},
            "miary": z["wersje"][WERSJA],
            "zawsze_ok": z[porownanie.ZAWSZE_OK],
            "sprawdziany_porownania": z["sprawdziany"].get(WERSJA, {}),
        }
    auc_b = wynik["zbiory"]["test_B"]["auc_wada_ok"]["auc"]
    wynik["zbiory"]["test_B"]["sprawdzian"]["S6"] = {"auc": auc_b, "werdykt": _werdykt(auc_b <= PROG_S6_AUC)}
    wynik["walidacja"] = wyniki["walidacja"][WERSJA]
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Nakładki masek (tylko trening)
# --------------------------------------------------------------------------------------------------------------------


def rysuj_nakladki(cechy: pd.DataFrame, sciezka: Path, bok: int = 240) -> list[str]:
    """Po jednym losowym zdjęciu treningu z każdej pary linia × klasa: kontur maski, piksele taśmy, kwadrat karty."""
    wybrane = cechy.groupby(["linia", "etykieta"]).sample(1, random_state=ZIARNO)
    wiersze = []
    for linia in (1, 2, 3):
        kafle = []
        for klasa in KLASY:
            r = wybrane[(wybrane["linia"] == linia) & (wybrane["etykieta"] == klasa)].iloc[0]
            obraz = zdjecia.wczytaj_rgb(r["sciezka"])
            m = maska_plytki(obraz)
            v = obraz.astype(float)
            v[m["tasma"]] = v[m["tasma"]] * 0.55 + np.array([0, 200, 255]) * 0.45
            v = v.astype(np.uint8)
            cv2.polylines(v, [m["wielokat"]], True, (255, 0, 0), 2)
            (x0, x1), (y0, y1) = KARTA_SZAROSCI["x"], KARTA_SZAROSCI["y"]
            cv2.rectangle(v, (x0, y0), (x1 - 1, y1 - 1), (255, 255, 0), 1)
            v = cv2.resize(v, (bok, bok), interpolation=cv2.INTER_AREA)
            cv2.rectangle(v, (0, 0), (bok - 1, 18), (0, 0, 0), -1)
            cv2.putText(v, f"linia {linia} | {klasa}", (4, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
            kafle.append(v)
        wiersze.append(np.concatenate(kafle, axis=1))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.concatenate(wiersze, axis=0)).save(sciezka, quality=88)
    return wybrane.sort_values(["linia", "etykieta"])["id_zdjecia"].tolist()


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _auc_txt(x) -> str:
    return "–" if x is None else _l(x)


def _auc_z_przedzialem(a: dict) -> str:
    if a["auc"] is None:
        return "–"
    return f"{_l(a['auc'])} ({_l(a['przedzial_95'][0])}–{_l(a['przedzial_95'][1])})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    s = w["sprawdziany_treningu"]
    t["Sonda skrótu: AUC „wada / ok” (trening)"] = pd.DataFrame(
        [
            {
                "Cechy": z["zestaw"],
                "AUC na walidacji (95%)": f"{_auc_txt(z['auc_walidacja'])} "
                f"({_l(z['auc_walidacja_przedzial_95'][0])}–{_l(z['auc_walidacja_przedzial_95'][1])})",
                "AUC krzyżowa (cały trening)": _auc_txt(z["auc_krzyzowa"]),
                "Walidacja: AUC pod zimnym": _auc_txt(z["auc_walidacja_w_swietle"][ZIMNE]),
                "Walidacja: AUC pod ciepłym": _auc_txt(z["auc_walidacja_w_swietle"][CIEPLE]),
                "Osobna sonda w świetle, krzyżowa: zimne": _auc_txt(
                    z["auc_krzyzowa_w_swietle_osobna_sonda"].get(ZIMNE)
                ),
                "Osobna sonda w świetle, krzyżowa: ciepłe": _auc_txt(
                    z["auc_krzyzowa_w_swietle_osobna_sonda"].get(CIEPLE)
                ),
            }
            for z in w["zestawy"]
        ]
    )
    t["Kolory taśmy i karty: średnie w świetle i grupie (trening)"] = pd.DataFrame(
        [
            {
                "Światło": k["swiatlo"],
                "Grupa": k["grupa"],
                "Zdjęcia": k["zdjecia"],
                "Taśma (R; G; B)": "; ".join(_l(k[c], 1) for c in KOLORY[:3]),
                "Karta (R; G; B)": "; ".join(_l(k[c], 1) for c in KOLORY[3:]),
            }
            for k in w["kolory_w_grupach"]
        ]
    )
    j = w["jakosc_maski"]
    t["Jakość maski (trening, S3)"] = pd.DataFrame(
        [
            {
                "Światło": g["swiatlo"],
                "Zdjęcia": g["zdjecia"],
                "Czworokąt": f"{g['czworokat']} ({_proc(g['czworokat'] / g['zdjecia'])})",
                "Odchylenie jasności taśmy: mediana": _l(g["odchylenie_jasnosci_tasmy_mediana"], 1),
                "Odchylenie jasności taśmy: max": _l(g["odchylenie_jasnosci_tasmy_max"], 1),
                "Piksele taśmy: mediana": _l(g["piksele_tasmy_mediana"], 0),
                "Piksele taśmy: min": g["piksele_tasmy_min"],
                "Udział płytki w kadrze: mediana": _proc(g["udzial_plytki_mediana"]),
            }
            for g in j["w_swietle"]
        ]
    )
    t["Jakość maski w klasach (trening)"] = pd.DataFrame(
        [
            {
                "Klasa": g["klasa"],
                "Zdjęcia": g["zdjecia"],
                "Czworokąt": f"{g['czworokat']} ({_proc(g['czworokat'] / g['zdjecia'])})",
                "Płytka dotyka krawędzi kadru": f"{g['dotyka_krawedzi']}"
                f" ({_proc(g['dotyka_krawedzi'] / g['zdjecia'])})",
                "Odchylenie jasności taśmy: mediana": _l(g["odchylenie_jasnosci_tasmy_mediana"], 1),
            }
            for g in j["w_klasach"]
        ]
    )
    t["Sprawdziany części treningowej"] = pd.DataFrame(
        [
            {
                "#": nazwa,
                "Wynik": json.dumps({k: v for k, v in s[nazwa].items() if k != "werdykt"}, ensure_ascii=False),
                "Werdykt": s[nazwa]["werdykt"],
            }
            for nazwa in ("S1", "S1b", "S2", "S3", "S4", "S5")
        ]
    )
    for zbior, z in w["test"]["zbiory"].items():
        t[f"{zbior}: `{WERSJA}` według linii"] = pd.DataFrame(
            [
                {
                    "Linia": f"{r['linia']} ({'zimne' if r['linia'] == 1 else 'ciepłe'} światło)",
                    "Zdjęcia": r["zdjecia"],
                    "Trafność (6 klas)": _proc(r["trafnosc"]),
                    "Macro-F1 (klasy obecne)": _l(r["macro_f1_klas_obecnych"]),
                    "Wady nazwane wadą": _ulamek(r["wady_nazwane_wada"]),
                    "Krytyczne nazwane wadą": _ulamek(r["krytyczne_nazwane_wada"]),
                    "Ok do kontrolera": _ulamek(r["ok_do_kontrolera"]),
                    "AUC wada / ok (95%)": _auc_z_przedzialem(r["auc_wada_ok"]),
                }
                for r in z["linie"]
            ]
            + [
                {
                    "Linia": f"razem: {s}",
                    "Zdjęcia": "",
                    "Trafność (6 klas)": "",
                    "Macro-F1 (klasy obecne)": "",
                    "Wady nazwane wadą": "",
                    "Krytyczne nazwane wadą": "",
                    "Ok do kontrolera": "",
                    "AUC wada / ok (95%)": _auc_z_przedzialem(a),
                }
                for s, a in [*z["auc_wada_ok_w_swietle"].items(), ("cały zbiór", z["auc_wada_ok"])]
            ]
        )
        t[f"{zbior}: czułość klas według linii"] = pd.DataFrame(
            [
                {"Klasa": k}
                | {
                    f"linia {r['linia']}": (
                        f"{_l(r['czulosc_klas'][k])} (z {r['zdjecia_klas'][k]})" if k in r["czulosc_klas"] else "–"
                    )
                    for r in z["linie"]
                }
                for k in KLASY
            ]
        )
    b = w["test"]["zbiory"]["test_B"]["miary"]
    macierz = pd.DataFrame(b["macierz_pomylek"], columns=[f"→ {k}" for k in KLASY])
    macierz.insert(0, "Prawdziwa klasa", list(KLASY))
    t[f"test_B: macierz pomyłek `{WERSJA}` (wiersz: prawdziwa klasa, kolumna: przewidziana)"] = macierz
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: skrót „światło = wada” (generuje api/api/ai/wady_model/evals/c3_skrot.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany test_A i test_B (L1, L2, S6)", "", "```json"]
    tekst += [json.dumps({z: v["sprawdzian"] for z, v in w["test"]["zbiory"].items()}, ensure_ascii=False, indent=1)]
    tekst += ["```", ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def _na_json(x):
    if isinstance(x, dict):
        return {str(k): _na_json(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_na_json(v) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def main() -> None:
    con = polacz()
    cechy = cechy_treningu(con)
    kolumny_csv = ["id_zdjecia", "czesc", "etykieta", "wada", "linia", "swiatlo", "id_partii", *KOLORY]
    kolumny_csv += [*POLOZENIE, "wierzcholki", "czworokat", "piksele_tasmy", "odchylenie_jasnosci_tasmy"]
    cechy[kolumny_csv].round(4).to_csv(SCIEZKA_CECH, index=False)
    print(f"Cechy {len(cechy)} zdjęć treningu: {SCIEZKA_CECH}", flush=True)

    p_v1 = pd.read_csv(SCIEZKA_PREDYKCJI / f"{WERSJA}_walidacja.csv").set_index("id_zdjecia")["p_ok"]
    zestawy = ocena_zestawow(cechy, p_v1)
    auc_perm = permutacje_s1(cechy, KOLORY)
    auc_perm_b = permutacje_s1(cechy, KOLORY, tasuj_walidacje=True)
    jakosc = jakosc_maski(cechy)
    wyniki = {
        "parametry": {
            "rozmycie_sigma": ROZMYCIE,
            "ramka_px": RAMKA,
            "strefa_karty": {"y": [284, 320], "x": [0, 35]},
            "karta_szarosci": KARTA_SZAROSCI,
            "otwarcie_px": OTWARCIE,
            "zamkniecie_px": ZAMKNIECIE,
            "epsilony": list(EPSILONY),
            "margines_tasmy_px": MARGINES_TASMY,
            "sonda": "StandardScaler + LogisticRegression(max_iter=1000), C = 1",
            "permutacje": PERMUTACJE,
            "losowania_bootstrap": LOSOWANIA,
            "foldy": FOLDY,
            "ziarno": ZIARNO,
        },
        "zdjecia": {
            "trening": len(cechy),
            "uczaca": int((cechy["czesc"] == "uczaca").sum()),
            "walidacja": int((cechy["czesc"] == "walidacja").sum()),
        },
        "zestawy": zestawy,
        "kolory_w_grupach": kolory_w_grupach(cechy),
        "jakosc_maski": jakosc,
        "sprawdziany_treningu": sprawdziany_treningu(zestawy, auc_perm, auc_perm_b, jakosc),
        "nakladki_zdjecia": rysuj_nakladki(cechy, SCIEZKA_NAKLADEK),
        "test": czesc_testowa(),
    }
    wyniki = _na_json(wyniki)
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
