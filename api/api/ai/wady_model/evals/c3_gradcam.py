"""C3: na co patrzy model wad płytek: mapy Grad-CAM Wad płytek v1 (`v1_transfer`) i v2 (`v2_augmentacja`) na zdjęciach
wad z test_B i udział uwagi poza maską płytki (docs/c3_gradcam.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, artefakty obu wersji z ziarnem 0 i 1):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --proba         # próba kodu na walidacji
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --zbior test_B  # jedyny przebieg na teście
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam                 # tabele z pliku udziałów
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_gradcam --rysunek       # sam rysunek od nowa

**Mapa Grad-CAM** (biblioteka pytorch-grad-cam, klasa `GradCAM`) z warstwy `bn2` EfficientNet-B0, czyli ostatniej mapy
cech (1280 kanałów, 10 × 10 pól po 32 px) przed uśrednieniem i głowicą. Waga kanału to średni gradient logitu wybranej
klasy po polach tego kanału; mapa to suma kanałów z tymi wagami, po ReLU, przeskalowana przez bibliotekę do 0-1
i powiększona do 320 × 320 (dwuliniowo). Wejście sieci jak przy ocenie wersji: v1 normalizacja ImageNet
(`dane.na_tensor`), v2 najpierw normalizacja kartą szarości z zapasem (`versions/v2_augmentacja/model.przygotuj`).
Liczymy na CPU, jak `porownanie.py`.

**Maska płytki**: `maska.maska_plytki` na zdjęciu przed normalizacją (ta sama dla obu wersji, bo v2 zmienia kolory,
a nie geometrię zdjęcia). **Udział** mapy w obszarze to suma mapy w obszarze podzielona przez sumę całej mapy:
- `poza`: poza maską płytki (taśma, karta szarości i pas przy krawędzi płytki);
- `daleko`: dalej niż `PAS_PX` = 32 px od płytki (jedno pole mapy), czyli bez pasa, w który mapa może „rozlać się”
  z krawędzi płytki przy powiększaniu z 10 × 10 do 320 × 320;
- `karta`: strefa karty szarości (`maska.STREFA_KARTY`) poza maską.
Punkt odniesienia to mapa równomierna (`MAPA_ROWNOMIERNA`): jej udział w obszarze to odsetek powierzchni kadru.

**Modele i mapy.** Cztery modele: v1 i v2 z ziarnem 0 (wersje z `evals/porownanie.md`) i ich drugie przebiegi uczenia
(ziarno 1, `artefakty/ziarno_1/`). Główna mapa jest dla klasy przewidzianej przez model (na co model patrzy, gdy
podejmuje decyzję); dla ziarna 0 liczymy też mapę klasy prawdziwej (etykiety). Do sprawdzianu G5 dochodzi ta sama
sieć z losowymi wagami (ziarno `ZIARNO`), z wejściem każdej wersji i klasą przewidzianą przez wyuczony model.

**Zbiory.** Test_B (300 zdjęć wad: linie 2 i 3, wrzesień 2026) otwieramy raz, w przebiegu `--zbior test_B`; tabele
powstają potem z samego pliku udziałów (`udzialy_c3_gradcam.csv`), bez zdjęć. To opis wersji już ocenionych przez
`porownanie.py`, a nie ocena nowej wersji: niczego tu nie stroimy, nie wybieramy wersji ani progów i nie dopisujemy
wiersza do `evals/porownanie.md`. Kod przeszedł najpierw próbę na zdjęciach wad walidacji (`--proba`, wyniki
w katalogu tymczasowym). Przebieg sprawdza, czy klasa przewidziana w przebiegu Grad-CAM zgadza się
z `predykcje/<model>_<zbiór>.csv` zapisanymi przy jedynej ocenie modelu (K0); przy niezgodności przerywa, zanim
cokolwiek zapisze. `--rysunek` liczy mapy od nowa tylko dla 12 zdjęć z rysunku (`PRZYKLADY`, losowanie warstwami po
klasie, ziarno `ZIARNO`).

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-09 przed próbą `--proba --ile 40` i przed
przebiegiem na test_B. Znałem wtedy tylko wynik wstępnej próby biblioteki na 48 zdjęciach wad walidacji (średni udział
poza maską: v1 0,292, v2 0,196, powierzchnia 0,404); żadnej mapy z test_B nie widziałem. Bootstrap: `LOSOWANIA`
losowań zdjęć ze zwracaniem, ziarno `ZIARNO`, w parach te same losowania dla obu modeli.
- G0. Oba modele patrzą bardziej na płytkę niż mapa równomierna. Sprawdzian: średni udział powierzchni poza maską minus
  średni udział mapy poza maską (klasa przewidziana, ziarno 0), bootstrap par, osobno v1 i v2. Próg obalenia: w ponad
  5% losowań różnica ≤ 0.
- G1. v1 kieruje poza płytkę większą część uwagi niż v2 (v2 uczono z losową taśmą wokół płytki, a v1 zmienia decyzję
  na 55% zdjęć walidacji po zamianie taśmy, docs/c3_v2_augmentacja.md, A4). Sprawdzian: średni udział poza maską
  v1 − v2, mapy klasy przewidzianej, ziarno 0, bootstrap par. Próg obalenia: w ponad 5% losowań różnica ≤ 0.
- G2. G1 nie zależy od ziarna uczenia. Sprawdzian jak G1 dla przebiegów z ziarnem 1. Próg jak G1.
- G3. G1 nie zależy od wyboru klasy mapy. Sprawdzian jak G1 dla map klasy prawdziwej. Próg jak G1.
- G4. G1 nie bierze się z rozlania mapy przy krawędzi płytki. Sprawdzian jak G1 dla udziału dalej niż 32 px od płytki.
  Próg jak G1.
- G5. Mapy opisują wyuczony model, a nie samą architekturę i zdjęcie (sprawdzian losowych wag, Adebayo i in. 2018,
  „Sanity Checks for Saliency Maps”). Sprawdzian: korelacja Spearmana pól 10 × 10 mapy modelu z polami mapy tej samej
  sieci z losowymi wagami (ta sama klasa), dla każdego zdjęcia. Próg obalenia: mediana korelacji powyżej 0,5 dla v1
  albo v2.
- G6. Gdy model przepuszcza wadę (nazywa ją `ok`), patrzy poza płytkę bardziej niż wtedy, gdy nazywa ją wadą.
  Sprawdzian: średni udział poza maską w obu grupach (klasa przewidziana, ziarno 0), bootstrap osobno w każdej grupie.
  Próg obalenia: w ponad 5% losowań różnica (przepuszczone − nazwane wadą) ≤ 0; osobno v1 i v2. Grupy mają różne klasy
  mapy (`ok` wobec wady), więc werdykt dotyczy decyzji razem z klasą mapy, a nie samego miejsca uwagi.
"""

import argparse
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import cv2  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from pytorch_grad_cam import GradCAM  # noqa: E402
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.adapters.pliki import zdjecia  # noqa: E402
from api.ai.wady_model.base import KLASY  # noqa: E402
from api.ai.wady_model.dane import metadane_zbioru, na_tensor, wczytaj_podzial  # noqa: E402
from api.ai.wady_model.evals import c3_skrot, porownanie  # noqa: E402
from api.ai.wady_model.evals.c3_zbiory import NAZWY_KLAS  # noqa: E402
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md  # noqa: E402
from api.ai.wady_model.maska import STREFA_KARTY, maska_plytki  # noqa: E402
from api.ai.wady_model.versions.v1_transfer import model as v1_transfer  # noqa: E402
from api.ai.wady_model.versions.v2_augmentacja import model as v2_augmentacja  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_UDZIALOW = KATALOG / "udzialy_c3_gradcam.csv"
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_gradcam.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_gradcam.md"
SCIEZKA_RYSUNKU = KATALOG_GLOWNY / "docs" / "img" / "c3_gradcam_pary.jpg"
ZBIOR = "test_B"
ZIARNO = 2026
LOSOWANIA = 1000
PROG_BOOTSTRAP = 0.05
PROG_G5 = 0.5
PAS_PX = 32
PARTIA = 25
OBSZARY = ("poza", "daleko", "karta")
CPU = torch.device("cpu")

PRZEWIDZIANA, PRAWDZIWA, LOSOWE_WAGI, POWIERZCHNIA = "przewidziana", "prawdziwa", "losowe_wagi", "powierzchnia"
MAPA_ROWNOMIERNA = "mapa_rownomierna"
V1, V2 = "v1_transfer", "v2_augmentacja"
V1_Z1, V2_Z1 = f"{V1}_ziarno_1", f"{V2}_ziarno_1"
# model (klucz jak w `porownanie.WERSJE`) → (wersja, ziarno uczenia, wejście sieci przy ocenie wersji)
MODELE: dict[str, tuple[str, int, Callable[[np.ndarray], torch.Tensor]]] = {
    V1: ("v1_transfer", 0, na_tensor),
    V2: ("v2_augmentacja", 0, v2_augmentacja.przygotuj),
    V1_Z1: ("v1_transfer", 1, na_tensor),
    V2_Z1: ("v2_augmentacja", 1, v2_augmentacja.przygotuj),
}
MODULY = {"v1_transfer": v1_transfer, "v2_augmentacja": v2_augmentacja}
# (model, mapa) w kolejności liczenia; mapa klasy prawdziwej i losowych wag potrzebuje mapy klasy przewidzianej
WARIANTY = [
    (V1, PRZEWIDZIANA),
    (V2, PRZEWIDZIANA),
    (V1, PRAWDZIWA),
    (V2, PRAWDZIWA),
    (V1_Z1, PRZEWIDZIANA),
    (V2_Z1, PRZEWIDZIANA),
    (V1, LOSOWE_WAGI),
    (V2, LOSOWE_WAGI),
]
# liczba zdjęć każdej klasy na rysunku (12 par), losowanie z ziarnem ZIARNO
PRZYKLADY = {"pekniecie": 3, "odprysk": 3, "plama_szkliwa": 2, "odchylka_odcienia": 2, "wypaczenie": 2}

# kolory jak w pozostałych rysunkach C3 (docs/img/c3_v1_krzywe.svg); mapa: jeden odcień niebieskiego, jasny → ciemny
TEKST = "#0b0b0b"
TEKST_WYCISZONY = "#52514e"
POWIERZCHNIA_RYSUNKU = "#fcfcfb"
OBRYS = "#eb6834"
MAPA_KOLOROW = LinearSegmentedColormap.from_list("gradcam_niebieski", ["#cde2fb", "#6da7ec", "#256abf", "#0d366b"])


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Obszary i udziały
# --------------------------------------------------------------------------------------------------------------------


def obszary_maski(maska: np.ndarray) -> dict[str, np.ndarray]:
    """Obszary kadru z maski płytki (bool): poza płytką, dalej niż `PAS_PX` od płytki i strefa karty poza płytką."""
    poza = ~maska
    odleglosc = cv2.distanceTransform(poza.astype(np.uint8), cv2.DIST_L2, 5)  # odległość od najbliższego piksela płytki
    karta = np.zeros_like(maska)
    karta[STREFA_KARTY] = True
    return {"poza": poza, "daleko": poza & (odleglosc > PAS_PX), "karta": poza & karta}


def udzialy(mapa: np.ndarray, obszary: dict[str, np.ndarray]) -> dict[str, float]:
    """Udział mapy w każdym obszarze: suma mapy w obszarze / suma całej mapy (NaN dla mapy z samych zer)."""
    suma = float(mapa.sum())
    return {k: float(mapa[obszary[k]].sum()) / suma if suma > 0 else float("nan") for k in OBSZARY}


def powierzchnia(obszary: dict[str, np.ndarray]) -> dict[str, float]:
    """Udziały mapy równomiernej, czyli odsetek powierzchni kadru w każdym obszarze."""
    return udzialy(np.ones(obszary["poza"].shape, np.float32), obszary)


# --------------------------------------------------------------------------------------------------------------------
# Grad-CAM
# --------------------------------------------------------------------------------------------------------------------


def siec_modelu(model: str) -> torch.nn.Module:
    wersja, ziarno, _ = MODELE[model]
    return porownanie._wczytanie(MODULY[wersja], ziarno)().siec


def siec_losowa() -> torch.nn.Module:
    """EfficientNet-B0 jak w v1 i v2, z losowymi wagami (inicjalizacja timm, ziarno `ZIARNO`)."""
    torch.manual_seed(ZIARNO)
    return v1_transfer.utworz_siec(wagi_imagenet=False).to(CPU)


def przebieg(
    siec: torch.nn.Module,
    obrazy: list[np.ndarray],
    przygotuj: Callable[[np.ndarray], torch.Tensor],
    klasy: np.ndarray | None = None,
) -> dict:
    """Grad-CAM dla każdego zdjęcia: mapa klasy `klasy[i]` (None: klasa przewidziana przez sieć).

    Zwraca klasę przewidzianą przez sieć (numer w `KLASY`), mapy 320 × 320 z biblioteki (słownik indeks → mapa) i pola
    10 × 10 tej samej mapy przed skalowaniem 0-1 i powiększeniem (po ReLU): do G5 i do sprawdzenia, że skalowanie
    biblioteki nie zmienia udziału.
    """
    przewidziane, pola, mapy = [], [], {}
    with GradCAM(model=siec, target_layers=[siec.bn2]) as cam:
        for start in range(0, len(obrazy), PARTIA):
            wejscie = torch.stack([przygotuj(o) for o in obrazy[start : start + PARTIA]])
            cele = None if klasy is None else [ClassifierOutputTarget(int(k)) for k in klasy[start : start + PARTIA]]
            partia = cam(input_tensor=wejscie, targets=cele)
            aktywacje = cam.activations_and_grads.activations[0].numpy()
            gradienty = cam.activations_and_grads.gradients[0].numpy()
            pola.append(np.maximum((gradienty.mean(axis=(2, 3))[:, :, None, None] * aktywacje).sum(axis=1), 0))
            przewidziane.append(cam.outputs.detach().argmax(dim=1).numpy())
            for j, mapa in enumerate(partia):
                mapy[start + j] = mapa
    return {"przewidziane": np.concatenate(przewidziane), "pola": np.concatenate(pola), "mapy": mapy}


def policz(wiersze: pd.DataFrame, obrazy: list[np.ndarray], zachowaj: frozenset[int] = frozenset()) -> dict:
    """Udziały wszystkich `WARIANTY` dla zdjęć `wiersze` (kolumny `id_zdjecia`, `etykieta`, `linia`).

    Zwraca tabelę udziałów (wiersz = zdjęcie × model × mapa, plus mapa równomierna), maski i mapy 320 × 320 zdjęć
    z `zachowaj` (modele ziarna 0, klasa przewidziana).
    """
    maski = [maska_plytki(o) for o in obrazy]
    obszary = [obszary_maski(m["maska"]) for m in maski]
    baza = wiersze[["id_zdjecia", "etykieta", "linia"]].reset_index(drop=True)
    czworokat = np.array([len(m["wielokat"]) == 4 for m in maski])
    tabele = [
        baza.assign(
            model=MAPA_ROWNOMIERNA, mapa=POWIERZCHNIA, klasa_mapy=None, przewidziana=None, czworokat=czworokat
        ).join(pd.DataFrame([powierzchnia(o) for o in obszary]).add_prefix("udzial_"))
    ]
    przewidziane: dict[str, np.ndarray] = {}
    pola: dict[str, np.ndarray] = {}
    mapy_przykladow: dict[str, dict[int, np.ndarray]] = {}
    for model, mapa in WARIANTY:
        przygotuj = MODELE[model][2]
        if mapa == PRZEWIDZIANA:
            wynik = przebieg(siec_modelu(model), obrazy, przygotuj)
            przewidziane[model], pola[model] = wynik["przewidziane"], wynik["pola"]
            klasy = wynik["przewidziane"]
            mapy_przykladow[model] = {i: wynik["mapy"][i] for i in zachowaj}
        elif mapa == PRAWDZIWA:
            klasy = np.array([KLASY.index(e) for e in baza["etykieta"]])
            wynik = przebieg(siec_modelu(model), obrazy, przygotuj, klasy)
        else:
            klasy = przewidziane[model]
            wynik = przebieg(siec_losowa(), obrazy, przygotuj, klasy)
        u = pd.DataFrame([udzialy(wynik["mapy"][i], obszary[i]) for i in range(len(obrazy))]).add_prefix("udzial_")
        surowe = [cv2.resize(p.astype(np.float32), obszary[0]["poza"].shape[::-1]) for p in wynik["pola"]]
        tabela = baza.assign(
            model=model,
            mapa=mapa,
            klasa_mapy=[KLASY[int(k)] for k in klasy],
            przewidziana=[KLASY[int(k)] for k in przewidziane[model]],
            czworokat=czworokat,
        ).join(u)
        tabela["udzial_poza_bez_skalowania"] = [udzialy(s, o)["poza"] for s, o in zip(surowe, obszary)]
        tabela["minimum_pol_dodatnie"] = [bool(p.min() > 0) for p in wynik["pola"]]
        if mapa == LOSOWE_WAGI:
            tabela["spearman_z_wyuczonym"] = [
                _spearman(a, b) for a, b in zip(wynik["pola"], pola[model])  # pola 10 × 10, bez powiększania
            ]
        tabele.append(tabela)
        print(f"{model} / {mapa}: {len(obrazy)} map, średni udział poza maską {tabela['udzial_poza'].mean():.3f}")
    return {
        "udzialy": pd.concat(tabele, ignore_index=True),
        "maski": {i: maski[i] for i in zachowaj},
        "mapy": {m: mapy_przykladow[m] for m in (V1, V2)},
    }


def _spearman(a: np.ndarray, b: np.ndarray) -> float:
    if np.ptp(a) == 0 or np.ptp(b) == 0:
        return float("nan")
    return float(spearmanr(a.ravel(), b.ravel()).statistic)


def zgodnosc_z_predykcjami(udzialy_df: pd.DataFrame, zbior: str, katalog: Path = KATALOG) -> dict[str, dict]:
    """K0: klasa przewidziana w przebiegu Grad-CAM wobec `predykcje/<model>_<zbiór>.csv` z jedynej oceny modelu."""
    wynik = {}
    for model in MODELE:
        u = udzialy_df[(udzialy_df["model"] == model) & (udzialy_df["mapa"] == PRZEWIDZIANA)]
        zapis = pd.read_csv(katalog / "predykcje" / f"{model}_{zbior}.csv").set_index("id_zdjecia")
        zgodne = int((u["przewidziana"].to_numpy() == zapis.loc[u["id_zdjecia"], "przewidziana"].to_numpy()).sum())
        wynik[model] = porownanie._odsetek(zgodne, len(u))
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Analiza (z samego pliku udziałów)
# --------------------------------------------------------------------------------------------------------------------


def _kolumna(udzialy_df: pd.DataFrame, model: str, mapa: str, miara: str = "udzial_poza") -> pd.Series:
    u = udzialy_df[(udzialy_df["model"] == model) & (udzialy_df["mapa"] == mapa)]
    return u.set_index("id_zdjecia")[miara].sort_index()


def bootstrap_par(a: np.ndarray, b: np.ndarray) -> dict:
    """Średnia a − b na tych samych zdjęciach: wynik, przedział 95% i odsetek losowań z różnicą ≤ 0."""
    indeksy = porownanie.losowania(len(a), ZIARNO, LOSOWANIA)
    roznice = a[indeksy].mean(axis=1) - b[indeksy].mean(axis=1)
    return {
        "a": float(a.mean()),
        "b": float(b.mean()),
        "roznica": float(a.mean() - b.mean()),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def bootstrap_grup(a: np.ndarray, b: np.ndarray) -> dict:
    """Średnia a − średnia b dla dwóch rozłącznych grup zdjęć: losowania osobno w każdej grupie."""
    los = np.random.default_rng(ZIARNO)
    srednie_a = a[los.integers(0, len(a), size=(LOSOWANIA, len(a)))].mean(axis=1)
    srednie_b = b[los.integers(0, len(b), size=(LOSOWANIA, len(b)))].mean(axis=1)
    roznice = srednie_a - srednie_b
    return {
        "a": float(a.mean()),
        "b": float(b.mean()),
        "zdjecia_a": int(len(a)),
        "zdjecia_b": int(len(b)),
        "roznica": float(a.mean() - b.mean()),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def _sprawdzian_par(a: pd.Series, b: pd.Series) -> dict:
    wynik = bootstrap_par(a.to_numpy(), b.loc[a.index].to_numpy())
    return wynik | {"werdykt": _werdykt(wynik["odsetek_losowan_bez_wzrostu"] > PROG_BOOTSTRAP)}


def srednia_z_przedzialem(x: np.ndarray) -> dict:
    x = x[~np.isnan(x)]
    srednie = x[porownanie.losowania(len(x), ZIARNO, LOSOWANIA)].mean(axis=1)
    return {
        "srednia": float(x.mean()),
        "przedzial_95": [float(np.quantile(srednie, 0.025)), float(np.quantile(srednie, 0.975))],
        "zdjecia": int(len(x)),
    }


def analiza(udzialy_df: pd.DataFrame, zbior: str = ZBIOR, katalog: Path = KATALOG) -> dict:
    u = udzialy_df
    rownomierna = {k: _kolumna(u, MAPA_ROWNOMIERNA, POWIERZCHNIA, f"udzial_{k}") for k in OBSZARY}
    srednie = []
    for (model, mapa), grupa in u.groupby(["model", "mapa"], sort=False):
        wiersz = {"model": model, "mapa": mapa}
        for k in OBSZARY:
            wiersz[k] = srednia_z_przedzialem(grupa[f"udzial_{k}"].to_numpy(dtype=float))
        if mapa != POWIERZCHNIA:
            wiersz["puste_mapy"] = int(grupa["udzial_poza"].isna().sum())
            wiersz["maks_roznica_bez_skalowania"] = float(
                (grupa["udzial_poza"] - grupa["udzial_poza_bez_skalowania"]).abs().max()
            )
            wiersz["mapy_z_minimum_dodatnim"] = int(grupa["minimum_pol_dodatnie"].astype(bool).sum())
        if mapa == LOSOWE_WAGI:
            s = grupa["spearman_z_wyuczonym"].to_numpy(dtype=float)
            wiersz["spearman"] = {
                "mediana": float(np.nanmedian(s)),
                "kwartyle": [float(np.nanquantile(s, 0.25)), float(np.nanquantile(s, 0.75))],
                "bez_korelacji_stala_mapa": int(np.isnan(s).sum()),
            }
        srednie.append(wiersz)

    sprawdziany: dict = {}
    for nazwa, model in (("v1", V1), ("v2", V2)):
        sprawdziany[f"G0 {nazwa}"] = _sprawdzian_par(rownomierna["poza"], _kolumna(u, model, PRZEWIDZIANA))
    sprawdziany["G1"] = _sprawdzian_par(_kolumna(u, V1, PRZEWIDZIANA), _kolumna(u, V2, PRZEWIDZIANA))
    sprawdziany["G2"] = _sprawdzian_par(_kolumna(u, V1_Z1, PRZEWIDZIANA), _kolumna(u, V2_Z1, PRZEWIDZIANA))
    sprawdziany["G3"] = _sprawdzian_par(_kolumna(u, V1, PRAWDZIWA), _kolumna(u, V2, PRAWDZIWA))
    sprawdziany["G4"] = _sprawdzian_par(
        _kolumna(u, V1, PRZEWIDZIANA, "udzial_daleko"), _kolumna(u, V2, PRZEWIDZIANA, "udzial_daleko")
    )
    mediany = {
        m: float(np.nanmedian(_kolumna(u, m, LOSOWE_WAGI, "spearman_z_wyuczonym").to_numpy(dtype=float)))
        for m in (V1, V2)
    }
    sprawdziany["G5"] = {
        "mediana_spearmana": mediany,
        "werdykt": _werdykt(any(v > PROG_G5 for v in mediany.values())),
    }
    for nazwa, model in (("v1", V1), ("v2", V2)):
        g = u[(u["model"] == model) & (u["mapa"] == PRZEWIDZIANA)]
        przepuszczone = g.loc[g["przewidziana"] == "ok", "udzial_poza"].to_numpy(dtype=float)
        nazwane = g.loc[g["przewidziana"] != "ok", "udzial_poza"].to_numpy(dtype=float)
        wynik = bootstrap_grup(przepuszczone, nazwane)
        sprawdziany[f"G6 {nazwa}"] = wynik | {
            "werdykt": _werdykt(wynik["odsetek_losowan_bez_wzrostu"] > PROG_BOOTSTRAP)
        }

    klasy = []
    for klasa in KLASY[1:]:
        k = u[u["etykieta"] == klasa]
        if k.empty:
            continue
        wiersz = {"klasa": klasa, "zdjecia": int(k["id_zdjecia"].nunique())}
        for model, mapa in ((MAPA_ROWNOMIERNA, POWIERZCHNIA), (V1, PRZEWIDZIANA), (V2, PRZEWIDZIANA)):
            km = k[(k["model"] == model) & (k["mapa"] == mapa)]
            wiersz[model] = {o: float(km[f"udzial_{o}"].mean()) for o in OBSZARY}
            if mapa == PRZEWIDZIANA:
                wiersz[model]["nazwane_wada"] = float((km["przewidziana"] != "ok").mean())
        klasy.append(wiersz)

    decyzje = []
    for model in (V1, V2):
        g = u[(u["model"] == model) & (u["mapa"] == PRZEWIDZIANA)]
        for decyzja, maska in (("przepuszczona jako ok", g["przewidziana"] == "ok"), ("nazwana wadą", None)):
            maska = maska if maska is not None else g["przewidziana"] != "ok"
            gg = g[maska]
            decyzje.append(
                {
                    "model": model,
                    "decyzja": decyzja,
                    "zdjecia": int(len(gg)),
                    **{o: float(gg[f"udzial_{o}"].mean()) for o in OBSZARY},
                    "trafna_klasa": int((gg["przewidziana"] == gg["etykieta"]).sum()),
                }
            )

    zdjecia = u[u["model"] == MAPA_ROWNOMIERNA]
    return {
        "zbior": zbior,
        "zdjecia": int(len(zdjecia)),
        "maska_czworokat": porownanie._odsetek(int(zdjecia["czworokat"].sum()), len(zdjecia)),
        "zgodnosc_z_predykcjami": zgodnosc_z_predykcjami(u, zbior, katalog),
        "srednie": srednie,
        "sprawdziany": sprawdziany,
        "klasy": klasy,
        "decyzje": decyzje,
        "przyklady": przyklady_z_udzialow(u),
    }


def wybierz_przyklady(wiersze: pd.DataFrame) -> pd.DataFrame:
    """12 zdjęć wad do rysunku: losowanie bez zwracania w każdej klasie (`PRZYKLADY`), ziarno `ZIARNO`.

    Klasa z mniejszą liczbą zdjęć (tylko w próbie `--ile`) daje wszystkie swoje zdjęcia.
    """
    wiersze = wiersze.sort_values("id_zdjecia")
    wybrane = []
    for klasa, ile in PRZYKLADY.items():
        w_klasie = wiersze[wiersze["etykieta"] == klasa]
        wybrane.append(w_klasie.sample(n=min(ile, len(w_klasie)), random_state=ZIARNO).sort_values("id_zdjecia"))
    return pd.concat(wybrane, ignore_index=True)


def przyklady_z_udzialow(u: pd.DataFrame) -> list[dict]:
    zdjecia = u[u["model"] == MAPA_ROWNOMIERNA][["id_zdjecia", "etykieta", "linia"]]
    wynik = []
    for _, w in wybierz_przyklady(zdjecia).iterrows():
        wiersz = {"id_zdjecia": w["id_zdjecia"], "etykieta": w["etykieta"], "linia": int(w["linia"])}
        for model in (V1, V2):
            m = u[(u["model"] == model) & (u["mapa"] == PRZEWIDZIANA) & (u["id_zdjecia"] == w["id_zdjecia"])].iloc[0]
            wiersz[model] = {"przewidziana": m["przewidziana"], "poza": float(m["udzial_poza"])}
        wynik.append(wiersz)
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------

NAZWY_MODELI = {
    V1: "v1 (`v1_transfer`)",
    V2: "v2 (`v2_augmentacja`)",
    V1_Z1: "v1, ziarno 1",
    V2_Z1: "v2, ziarno 1",
    MAPA_ROWNOMIERNA: "mapa równomierna (powierzchnia kadru)",
}
NAZWY_MAP = {
    PRZEWIDZIANA: "klasa przewidziana",
    PRAWDZIWA: "klasa prawdziwa",
    LOSOWE_WAGI: "ta sama sieć z losowymi wagami",
    POWIERZCHNIA: "–",
}


def _z_przedzialem(s: dict) -> str:
    return f"{_proc(s['srednia'])} ({_proc(s['przedzial_95'][0])}–{_proc(s['przedzial_95'][1])})"


def _wynik_par(s: dict) -> str:
    return (
        f"{_proc(s['a'])} wobec {_proc(s['b'])}: {_l(100 * s['roznica'], 1)} pp"
        f" (95%: {_l(100 * s['przedzial_95'][0], 1)} – {_l(100 * s['przedzial_95'][1], 1)});"
        f" {_proc(s['odsetek_losowan_bez_wzrostu'])} losowań ≤ 0"
    )


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    s = w["sprawdziany"]
    opisy = {
        "G0 v1": "v1: powierzchnia poza maską − udział mapy poza maską",
        "G0 v2": "v2: powierzchnia poza maską − udział mapy poza maską",
        "G1": "poza maską, v1 − v2, klasa przewidziana, ziarno 0",
        "G2": "poza maską, v1 − v2, ziarno 1",
        "G3": "poza maską, v1 − v2, klasa prawdziwa",
        "G4": "dalej niż 32 px od płytki, v1 − v2",
        "G6 v1": "v1: wady przepuszczone jako ok − wady nazwane wadą",
        "G6 v2": "v2: wady przepuszczone jako ok − wady nazwane wadą",
    }
    wiersze = []
    for k, v in s.items():
        if k == "G5":
            losowe = {r["model"]: r["spearman"] for r in w["srednie"] if r["mapa"] == LOSOWE_WAGI}
            wynik = "mediana Spearmana (kwartyle; mapy stałe, bez korelacji): " + "; ".join(
                f"{NAZWY_MODELI[m].split(' ')[0]} {_l(x, 2)} ({_l(losowe[m]['kwartyle'][0], 2)} –"
                f" {_l(losowe[m]['kwartyle'][1], 2)}; {losowe[m]['bez_korelacji_stala_mapa']})"
                for m, x in v["mediana_spearmana"].items()
            )
        elif k.startswith("G6"):
            wynik = f"{v['zdjecia_a']} i {v['zdjecia_b']} zdjęć; " + _wynik_par(v)
        else:
            wynik = _wynik_par(v)
        wiersze.append(
            {"#": k, "Co porównuję": opisy.get(k, "pola 10 × 10: model wobec losowych wag")}
            | {
                "Wynik": wynik,
                "Werdykt": v["werdykt"],
            }
        )
    t["Sprawdziany"] = pd.DataFrame(wiersze)
    t["Średnie udziały mapy na zdjęciach wad (w nawiasie przedział 95%, bootstrap po zdjęciach)"] = pd.DataFrame(
        [
            {
                "Model": NAZWY_MODELI[r["model"]],
                "Mapa": NAZWY_MAP[r["mapa"]],
                "Zdjęcia": r["poza"]["zdjecia"],
                "Poza maską płytki": _z_przedzialem(r["poza"]),
                "Dalej niż 32 px od płytki": _z_przedzialem(r["daleko"]),
                "Strefa karty szarości": _proc(r["karta"]["srednia"]),
            }
            for r in w["srednie"]
        ]
    )
    t["Według klasy wady: średni udział poza maską (klasa przewidziana, ziarno 0)"] = pd.DataFrame(
        [
            {
                "Klasa": NAZWY_KLAS[r["klasa"]],
                "Zdjęcia": r["zdjecia"],
                "Powierzchnia poza maską": _proc(r[MAPA_ROWNOMIERNA]["poza"]),
                "v1: poza maską": _proc(r[V1]["poza"]),
                "v2: poza maską": _proc(r[V2]["poza"]),
                "v1: dalej niż 32 px": _proc(r[V1]["daleko"]),
                "v2: dalej niż 32 px": _proc(r[V2]["daleko"]),
                "v1: nazwane wadą": _proc(r[V1]["nazwane_wada"]),
                "v2: nazwane wadą": _proc(r[V2]["nazwane_wada"]),
            }
            for r in w["klasy"]
        ]
    )
    t["Według decyzji modelu (klasa przewidziana, ziarno 0; sprawdzian G6)"] = pd.DataFrame(
        [
            {
                "Model": NAZWY_MODELI[r["model"]],
                "Wada": r["decyzja"],
                "Zdjęcia": r["zdjecia"],
                "Poza maską": _proc(r["poza"]),
                "Dalej niż 32 px": _proc(r["daleko"]),
                "Strefa karty": _proc(r["karta"]),
            }
            for r in w["decyzje"]
        ]
    )
    t["Kontrole techniczne"] = pd.DataFrame(
        [
            {
                "Kontrola": f"K0: klasa przewidziana w przebiegu Grad-CAM = predykcje/{m}_{w['zbior']}.csv",
                "Wynik": porownanie._ulamek(o),
            }
            for m, o in w["zgodnosc_z_predykcjami"].items()
        ]
        + [
            {"Kontrola": "maska płytki to czworokąt", "Wynik": porownanie._ulamek(w["maska_czworokat"])},
            {
                "Kontrola": "mapy z samych zer (udział nieokreślony), wszystkie warianty",
                "Wynik": _l(sum(r.get("puste_mapy", 0) for r in w["srednie"])),
            },
            {
                "Kontrola": "mapy bez pola zerowego (skalowanie 0-1 biblioteki odejmuje minimum), wszystkie warianty",
                "Wynik": _l(sum(r.get("mapy_z_minimum_dodatnim", 0) for r in w["srednie"])),
            },
            {
                "Kontrola": "największa różnica udziału poza maską: mapa biblioteki wobec pól bez skalowania 0-1",
                "Wynik": _l(max(r.get("maks_roznica_bez_skalowania", 0.0) for r in w["srednie"]), 4),
            },
        ]
    )
    t["Zdjęcia na rysunku (docs/img/c3_gradcam_pary.jpg)"] = pd.DataFrame(
        [
            {
                "Zdjęcie": p["id_zdjecia"],
                "Klasa": NAZWY_KLAS[p["etykieta"]],
                "Linia": p["linia"],
                "v1: klasa": NAZWY_KLAS[p[V1]["przewidziana"]],
                "v1: poza maską": _proc(p[V1]["poza"]),
                "v2: klasa": NAZWY_KLAS[p[V2]["przewidziana"]],
                "v2: poza maską": _proc(p[V2]["poza"]),
            }
            for p in w["przyklady"]
        ]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: Grad-CAM Wad płytek v1 i v2 (generuje api/api/ai/wady_model/evals/c3_gradcam.py)", ""]
    tekst += [f"Zbiór: {w['zbior']}, {w['zdjecia']} zdjęć wad.", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


# --------------------------------------------------------------------------------------------------------------------
# Rysunek
# --------------------------------------------------------------------------------------------------------------------


def _jasnosc(obraz: np.ndarray) -> np.ndarray:
    """Zdjęcie w odcieniach szarości (0-1), rozjaśnione, żeby niebieska mapa była widoczna na ciemnych płytkach."""
    szare = (obraz.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)) / 255.0
    return 0.25 + 0.75 * szare


def _obrys(ax, wielokat: np.ndarray) -> None:
    if len(wielokat) == 0:
        return
    punkty = np.vstack([wielokat[:, 0, :], wielokat[:1, 0, :]])
    ax.plot(punkty[:, 0], punkty[:, 1], color=OBRYS, linewidth=1.3)


def rysuj(przyklady: list[dict], sciezka: Path, zbior: str) -> None:
    """Siatka: dla każdego zdjęcia trzy panele (zdjęcie z obrysem maski, mapa v1, mapa v2), dwa zdjęcia w wierszu."""
    wiersze_siatki = (len(przyklady) + 1) // 2
    fig = plt.figure(figsize=(13.2, 2.45 * wiersze_siatki + 1.5), facecolor=POWIERZCHNIA_RYSUNKU)
    siatka = fig.add_gridspec(
        wiersze_siatki,
        7,
        width_ratios=[1, 1, 1, 0.12, 1, 1, 1],
        wspace=0.05,
        hspace=0.42,
        left=0.01,
        right=0.99,
        top=1 - 0.95 / fig.get_figheight(),
        bottom=1.05 / fig.get_figheight(),
    )
    for i, p in enumerate(przyklady):
        wiersz, kolumna = i // 2, 4 * (i % 2)
        szare = _jasnosc(p["obraz"])
        panele = [
            (None, f"{p['id_zdjecia']} · linia {p['linia']}\n{NAZWY_KLAS[p['etykieta']]}"),
            (V1, None),
            (V2, None),
        ]
        for j, (model, tytul) in enumerate(panele):
            ax = fig.add_subplot(siatka[wiersz, kolumna + j])
            if model is None:
                ax.imshow(p["obraz"])
            else:
                mapa = p["modele"][model]["mapa"]
                ax.imshow(szare, cmap="gray", vmin=0, vmax=1)
                ax.imshow(mapa, cmap=MAPA_KOLOROW, vmin=0, vmax=1, alpha=0.85 * mapa)
                wersja = "v1" if model == V1 else "v2"
                przewidziana = p["modele"][model]["przewidziana"]
                if przewidziana == p["etykieta"]:
                    trafnie = "trafnie"
                else:
                    trafnie = "przepuszcza" if przewidziana == "ok" else "inna wada"
                tytul = (
                    f"{wersja}: {NAZWY_KLAS[przewidziana]} ({trafnie})\n"
                    f"poza płytką {_proc(p['modele'][model]['poza'])}"
                )
            _obrys(ax, p["wielokat"])
            ax.set_title(tytul, fontsize=8.5, color=TEKST, pad=3)
            ax.set_xticks([])
            ax.set_yticks([])
            for strona in ax.spines.values():
                strona.set_visible(False)
    fig.suptitle(
        f"Na co patrzy model: Grad-CAM klasy przewidzianej, Wady płytek v1 i v2, {len(przyklady)} zdjęć wad z {zbior}",
        fontsize=12.5,
        color=TEKST,
        x=0.01,
        ha="left",
        y=1 - 0.3 / fig.get_figheight(),
    )
    wys = fig.get_figheight()
    os_skali = fig.add_axes((0.015, 0.62 / wys, 0.2, 0.13 / wys))
    os_skali.imshow(np.linspace(0, 1, 256)[None, :], cmap=MAPA_KOLOROW, aspect="auto", extent=(0, 1, 0, 1))
    os_skali.set_axis_off()
    for x, napis, wyrownanie in ((0, "0: brak wkładu", "left"), (1, "1: największy wkład", "right")):
        os_skali.text(
            x, -0.5, napis, ha=wyrownanie, va="top", fontsize=8, color=TEKST_WYCISZONY, transform=os_skali.transAxes
        )
    fig.text(
        0.24,
        0.6 / wys,
        "Niebieski: mapa Grad-CAM klasy, którą model wybrał (warstwa bn2, pola 32 × 32 px); im ciemniej, tym większy"
        " wkład tego miejsca w decyzję.\nPomarańczowa linia: obrys maski płytki. „Poza płytką”: suma mapy poza maską"
        " podzielona przez sumę całej mapy.\nZdjęcia wylosowane w każdej klasie (3 pęknięcia, 3 odpryski, po 2 z"
        " pozostałych klas, ziarno 2026), bez wybierania przykładów.\nLiczby i kod: docs/c3_gradcam.md,"
        " api/api/ai/wady_model/evals/c3_gradcam.py.",
        fontsize=8.3,
        color=TEKST_WYCISZONY,
        va="center",
        linespacing=1.4,
    )
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="jpg", dpi=110, facecolor=POWIERZCHNIA_RYSUNKU, pil_kwargs={"quality": 90})
    plt.close(fig)


def przyklady_do_rysunku(wiersze: pd.DataFrame, obrazy: list[np.ndarray], wynik: dict) -> list[dict]:
    u = wynik["udzialy"]
    przyklady = []
    for _, w in wybierz_przyklady(wiersze).iterrows():
        i = int(wiersze.index[wiersze["id_zdjecia"] == w["id_zdjecia"]][0])
        modele = {}
        for model in (V1, V2):
            m = u[(u["model"] == model) & (u["mapa"] == PRZEWIDZIANA) & (u["id_zdjecia"] == w["id_zdjecia"])].iloc[0]
            modele[model] = {
                "mapa": wynik["mapy"][model][i],
                "przewidziana": m["przewidziana"],
                "poza": m["udzial_poza"],
            }
        przyklady.append(
            {
                "id_zdjecia": w["id_zdjecia"],
                "etykieta": w["etykieta"],
                "linia": int(w["linia"]),
                "obraz": obrazy[i],
                "wielokat": wynik["maski"][i]["wielokat"],
                "modele": modele,
            }
        )
    return przyklady


# --------------------------------------------------------------------------------------------------------------------
# Uruchomienie
# --------------------------------------------------------------------------------------------------------------------


def zdjecia_wad(con, zbior: str, ile: int | None = None) -> pd.DataFrame:
    """Zdjęcia wad zbioru (bez `ok`), po `id_zdjecia`; `walidacja` to część treningu z `podzial_walidacji.json`."""
    wiersze = wczytaj_podzial(con)[1] if zbior == "walidacja" else metadane_zbioru(con, zbior)
    wiersze = wiersze[wiersze["etykieta"] != "ok"].sort_values("id_zdjecia").reset_index(drop=True)
    return wiersze.head(ile).reset_index(drop=True) if ile else wiersze


def uruchom(zbior: str, katalog: Path, sciezka_rysunku: Path, ile: int | None = None) -> dict:
    wiersze = zdjecia_wad(polacz(), zbior, ile)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in wiersze["sciezka"]]
    przyklady = wybierz_przyklady(wiersze)
    zachowaj = frozenset(int(i) for i in wiersze.index[wiersze["id_zdjecia"].isin(przyklady["id_zdjecia"])])
    wynik = policz(wiersze, obrazy, zachowaj)
    zgodnosc = zgodnosc_z_predykcjami(wynik["udzialy"], zbior)
    niezgodne = {m: o for m, o in zgodnosc.items() if o["trafione"] != o["zdjecia"]}
    if niezgodne:
        raise RuntimeError(
            f"K0: klasa przewidziana różni się od zapisanych przewidywań: {niezgodne}. Nic nie zapisuję."
        )
    katalog.mkdir(parents=True, exist_ok=True)
    wynik["udzialy"].to_csv(katalog / SCIEZKA_UDZIALOW.name, index=False, float_format="%.6f")
    rysuj(przyklady_do_rysunku(wiersze, obrazy, wynik), sciezka_rysunku, zbior)
    return zapisz(wynik["udzialy"], zbior, katalog)


def zapisz(udzialy_df: pd.DataFrame, zbior: str, katalog: Path) -> dict:
    w = c3_skrot._na_json(analiza(udzialy_df, zbior))
    (katalog / SCIEZKA_WYNIKOW.name).write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    zapisz_tabele(w, katalog / SCIEZKA_TABEL.name)
    return w


def tylko_rysunek() -> None:
    """Rysunek od nowa: mapy tylko dla 12 zdjęć z rysunku; udziały muszą się zgadzać z plikiem udziałów."""
    u = pd.read_csv(SCIEZKA_UDZIALOW)
    wybrane = set(wybierz_przyklady(u[u["model"] == MAPA_ROWNOMIERNA])["id_zdjecia"])
    wiersze = zdjecia_wad(polacz(), ZBIOR)
    wiersze = wiersze[wiersze["id_zdjecia"].isin(wybrane)].reset_index(drop=True)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in wiersze["sciezka"]]
    maski = [maska_plytki(o) for o in obrazy]
    wynik = {"udzialy": u, "maski": dict(enumerate(maski)), "mapy": {}}
    for model in (V1, V2):
        mapy = przebieg(siec_modelu(model), obrazy, MODELE[model][2])["mapy"]
        wynik["mapy"][model] = mapy
        zapisane = _kolumna(u, model, PRZEWIDZIANA).loc[wiersze["id_zdjecia"]].to_numpy()
        policzone = np.array([udzialy(mapy[i], obszary_maski(maski[i]["maska"]))["poza"] for i in range(len(obrazy))])
        if not np.allclose(zapisane, policzone, atol=1e-5):
            raise RuntimeError(f"{model}: udziały 12 zdjęć różnią się od {SCIEZKA_UDZIALOW.name}.")
    rysuj(przyklady_do_rysunku(wiersze, obrazy, wynik), SCIEZKA_RYSUNKU, ZBIOR)
    print(f"Zapisano {SCIEZKA_RYSUNKU}")


def main() -> None:
    parser = argparse.ArgumentParser(description="C3: Grad-CAM Wad płytek v1 i v2 na zdjęciach wad.")
    grupa = parser.add_mutually_exclusive_group()
    grupa.add_argument(
        "--proba", action="store_true", help="próba kodu na zdjęciach wad walidacji (katalog tymczasowy)"
    )
    grupa.add_argument("--zbior", choices=[ZBIOR], help="jedyny przebieg na zbiorze testowym")
    grupa.add_argument("--rysunek", action="store_true", help="sam rysunek od nowa (12 zdjęć)")
    parser.add_argument("--ile", type=int, default=None, help="tylko pierwsze N zdjęć wad (z --proba)")
    argumenty = parser.parse_args()
    if argumenty.proba:
        katalog = Path(tempfile.mkdtemp(prefix="c3_gradcam_proba_"))
        uruchom("walidacja", katalog, katalog / SCIEZKA_RYSUNKU.name, argumenty.ile)
        print((katalog / SCIEZKA_TABEL.name).read_text(encoding="utf-8"))
        print(f"Próba na walidacji: {katalog}")
        return
    if argumenty.zbior:
        if SCIEZKA_UDZIALOW.exists():
            print(f"{SCIEZKA_UDZIALOW} już jest: {ZBIOR} otwieramy raz. Tabele: uruchom bez --zbior.")
            return
        uruchom(argumenty.zbior, KATALOG, SCIEZKA_RYSUNKU)
    elif argumenty.rysunek:
        tylko_rysunek()
        return
    else:
        zapisz(pd.read_csv(SCIEZKA_UDZIALOW), ZBIOR, KATALOG)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
