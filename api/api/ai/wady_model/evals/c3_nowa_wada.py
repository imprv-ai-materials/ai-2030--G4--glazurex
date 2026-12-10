"""C3: nowa wada spoza instrukcji („inna wada” Haliny) na linii 3 po zmianie szkliwa i klasa `naklucie_szkliwa`
w Wadach płytek v3_al (docs/c3_nowa_wada.md).

Uruchomienie z katalogu głównego repozytorium, gdy rundy celowane i kontrolne są ocenione w Label Studio
(`contexts_boundaries/jakosc_bc/rundy_celowane.py`), v3_al jest douczona (oba ziarna) i oceniona raz na test_nowa
i test_B przez `porownanie.py`:

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_nowa_wada              # analiza i tabele
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_nowa_wada --krzywa     # sonda liniowa (L1)

Źródła: oceny Haliny odczytane z Label Studio (`al_anotacje` w `jakosc_operacje.duckdb`) dla zdjęć z rund celowanych
i kontrolnych (nigdy plik symulacji), `metadane_zdjec` i `erp_partie` (linia, data, kolekcja, dostawca szkliwa), MES
(`mes_sortownia_godz`), przewidywania zapisane przez `porownanie.py` przy jedynej ocenie modeli na test_nowa i test_B.

Rundy (`rundy_celowane.py`; wszystkie z pojemnika „do decyzji” w puli, po 100 zdjęć na rundę):
- celowane: linia 3 od 2026-08-01 (szkliwo SZ-3), wszystkie zdjęcia poza partiami test_nowa, po kolei według czasu;
- kontrola K1: linia 3 w lipcu 2026 (szkliwo SZ-2), 100 losowych spoza partii test_B i test_nowa;
- kontrola K2: linie 1 i 2 od 2026-08-01 (szkliwo SZ-1), 100 losowych spoza partii test_B i test_nowa.

Przykłady nowej klasy (ustalone przed rundami): kandydat na nakłucie to zdjęcie z linii 3 od 2026-08-01, spoza partii
test_nowa, któremu Halina dała w Label Studio `inna_wada` (w dowolnej rundzie, także active learningu). `inna_wada`
spoza linii 3 albo sprzed sierpnia nie uczy nowej klasy. Partie walidacyjne nakłucia: 25% partii kandydatów (losowanie
partii, ziarno 2026); wszystkie ocenione zdjęcia z tych partii są poza uczeniem v3_al i poza sondą L1 uczącą.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed pierwszą rundą celowaną, czyli przed
jakąkolwiek oceną Haliny w tych rundach, przed uczeniem v3_al i przed otwarciem test_nowa. Znałem wtedy: liczbę zdjęć
w rundach, daty zmiany dostawcy szkliwa na linii 3 (SZ-2 do 2026-07-31, SZ-3 od 2026-08-01, `erp_partie`), miesięczne
odsetki odrzutów „plama” w MES (linia 3: 0,69% w lipcu, 0,94% w sierpniu), skład test_nowa z metadanych (linia 3,
30 `naklucie_szkliwa` i 30 `ok`) i oceny Haliny z rund active learningu (docs/c3_aktywne_uczenie.md).
Bootstrap: 1000 losowań ze zwracaniem, ziarno 2026.
- D1. „Inna wada” wiąże się z linią 3 po zmianie szkliwa. Sprawdzian: odsetek odpowiedzi `inna_wada` w rundach
  celowanych wobec K1 i wobec K2, jednostronny test Fishera, osobno. Próg obalenia: p ≥ 0,05 w którymkolwiek
  porównaniu. D1 nie oddziela dostawcy SZ-3 od innych zmian na linii 3 z 1 sierpnia (ten sam dzień).
- D2. MES: od sierpnia linia 3 odrzuca więcej płytek jako „plama”, a linie 1 i 2 nie. Sprawdzian: dzienny odsetek
  odrzutów „plama”, średnia sierpień-wrzesień minus średnia kwiecień-lipiec 2026, linia 3 minus średnia linii 1 i 2,
  bootstrap po dniach. Próg obalenia: w ponad 5% losowań różnica ≤ 0. D2b: wzrost dotyczy tylko „plam”: suma
  pozostałych typów odrzutów na linii 3 (ta sama różnica okresów) rośnie o więcej niż 0,1 pp → obalił.
- D3. Wada nie dotyczy jednej kolekcji: w rundach celowanych odsetek `inna_wada` nie zależy od kolekcji. Sprawdzian:
  statystyka chi-kwadrat tablicy kolekcja × (inna_wada, reszta) wobec 5000 permutacji odpowiedzi (ziarno 2026). Próg
  obalenia: p < 0,05.
- D4. Wada utrzymuje się we wrześniu. Sprawdzian: odsetek `inna_wada` w rundach celowanych we wrześniu wobec sierpnia,
  jednostronny test Fishera (wrzesień niższy). Próg obalenia: p < 0,05.
- L1. 20 przykładów wystarcza, żeby model nauczył się nowej klasy. Sprawdzian: sonda liniowa (regresja logistyczna
  nakłucie / reszta na cechach 1280 z zamrożonej sieci `v3_aktywne_uczenie`, ziarno 0) uczona na 20 losowych
  przykładach z partii uczących (50 losowań), recall nakłucia na partiach walidacyjnych (próg p 0,5). Próg obalenia:
  mediana recall z 20 przykładów niższa niż 0,9 × recall sondy uczonej na wszystkich przykładach z partii uczących.
- V1. Przed testem: v3_al rozpoznaje nakłucie na partiach walidacyjnych nakłucia (oceny Haliny, partie odłożone
  przed uczeniem). Sprawdzian: recall `naklucie_szkliwa` każdego ziarna. Próg obalenia: < 0,5 w którymkolwiek ziarnie.
- N1. v3_al rozpoznaje nakłucie na test_nowa. Sprawdzian: odsetek 30 nakłuć nazwanych `naklucie_szkliwa`, średnio
  z dwóch ziaren. Próg obalenia: < 50%.
- N2. Nowa klasa zwiększa wychwyt nakłuć: v3_al nazywa wadą (dowolną klasą poza `ok`) więcej nakłuć z test_nowa niż
  model startowy (`v3_aktywne_uczenie`, to samo ziarno). Sprawdzian: średnia z dwóch ziaren różnicy i bootstrap par
  w każdym ziarnie. Próg obalenia: średnia różnica ≤ 0 albo w którejkolwiek parze ponad 5% losowań ≤ 0.
- N3. Nowa klasa nie odsyła do kontrolera więcej dobrych płytek z linii 3: odsetek 30 płytek `ok` z test_nowa nazwanych
  wadą, v3_al − model startowy, średnio z dwóch ziaren. Próg obalenia: wzrost o ponad 10 pp.
- S1. Stare klasy nie spadły: macro-F1 sześciu starych klas na test_B, model startowy − v3_al, średnio z dwóch ziaren.
  Próg obalenia: spadek o ponad 0,02.
- S2. Żadna stara klasa nie spadła wyraźnie: czułość każdej z sześciu klas na test_B, średnio z dwóch ziaren. Próg
  obalenia: spadek o ponad 10 pp w którejkolwiek klasie.
- S3. Na test_B (bez nakłuć) nowa klasa nie odsyła więcej dobrych płytek do kontrolera. Sprawdzian: odsetek `ok`
  nazwanych wadą, v3_al − model startowy, średnio z dwóch ziaren. Próg obalenia: wzrost o ponad 3 pp.
- S4. Walidacja (330 zdjęć, 6 klas) nie spada: macro-F1 v3_al wobec modelu startowego w każdym ziarnie. Próg
  obalenia: spadek o ponad 0,05.
- Z1. Recall nakłucia na test_nowa nie zależy od ziarna. Próg obalenia: różnica między ziarnami ponad 0,20.
"""

PROG_BOOTSTRAP = 0.05
PROG_FISHER = 0.05
PROG_D2B_PP = 0.1
PROG_D3 = 0.05
PERMUTACJE_D3 = 5000
PRZYKLADY_L1 = 20
LOSOWANIA_L1 = 50
UDZIAL_L1 = 0.9
PROG_V1 = 0.5
PROG_N1 = 0.5
PROG_N3_PP = 10.0
PROG_S1 = 0.02
PROG_S2_PP = 10.0
PROG_S3_PP = 3.0
PROG_S4 = 0.05
PROG_Z1 = 0.20
PROG_D5_AUC = 0.9

import argparse  # noqa: E402
import json  # noqa: E402
from pathlib import Path  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import cv2  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from scipy.stats import chi2_contingency, fisher_exact  # noqa: E402
from sklearn.linear_model import LogisticRegression  # noqa: E402
from sklearn.metrics import f1_score, roc_auc_score  # noqa: E402
from sklearn.preprocessing import StandardScaler  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz, polacz_jakosc  # noqa: E402
from api.adapters.pliki import zdjecia  # noqa: E402
from api.ai.wady_model import wczytanie  # noqa: E402
from api.ai.wady_model.base import KLASY  # noqa: E402
from api.ai.wady_model.dane import wczytaj_podzial  # noqa: E402
from api.ai.wady_model.evals import c3_skrot, porownanie  # noqa: E402
from api.ai.wady_model.evals.c3_zbiory import NAZWY_KLAS  # noqa: E402
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md  # noqa: E402
from api.ai.wady_model.maska import maska_plytki  # noqa: E402
from api.ai.wady_model.versions.v2_augmentacja.model import przygotuj  # noqa: E402
from api.ai.wady_model.versions.v3_al import trening as v3al  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_nowa_wada.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_nowa_wada.md"
SCIEZKA_RYSUNKU = KATALOG_GLOWNY / "docs" / "img" / "c3_nowa_wada.jpg"
ZIARNO = 2026
LOSOWANIA = 1000
ZIARNA = (0, 1)
NOWA = v3al.NOWA_KLASA
CELOWANE, K1, K2 = "celowane_l3_od_2026-08-01", "kontrola_l3_lipiec", "kontrola_l12_od_2026-08-01"
NAZWY_ZESTAWOW = {
    CELOWANE: "linia 3 od 2026-08-01 (SZ-3)",
    K1: "kontrola K1: linia 3, lipiec (SZ-2)",
    K2: "kontrola K2: linie 1 i 2 od 2026-08-01 (SZ-1)",
}
START = {0: "v3_aktywne_uczenie", 1: "v3_aktywne_uczenie_ziarno_1"}
NOWY = {0: "v3_al", 1: "v3_al_ziarno_1"}
OKRES_PRZED, OKRES_PO = ("2026-04-01", "2026-07-31"), ("2026-08-01", "2026-09-30")
SIATKA_D5 = [(p, w) for p in (18, 25, 32, 40) for w in (0.0, 0.5, 0.6)]
PRZYKLADY_L = (3, 5, 10, 15, 20)


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Oceny z rund i metadane
# --------------------------------------------------------------------------------------------------------------------


def oceny_rund() -> pd.DataFrame:
    """Każda ocena odczytana z Label Studio (przebieg, runda, zdjęcie, odpowiedź) z metadanymi i dostawcą szkliwa."""
    con = polacz_jakosc(tylko_odczyt=True)
    if con is None:
        raise FileNotFoundError("Brak jakosc_operacje.duckdb: najpierw rundy w Label Studio.")
    with con:
        oceny = con.execute("SELECT przebieg, runda, id_zdjecia, werdykt FROM al_anotacje").df()
    meta = polacz().execute("""
        SELECT m.id_zdjecia, m.sciezka, m.linia, m.data_czas, m.zmiana, m.kamera, m.id_partii, m.rodzina_kolekcji,
               m.format, m.strumien, p.dostawca_szkliwa,
               m.id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_B') AS partia_test_b,
               m.id_partii IN (SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_nowa') AS partia_test_nowa
        FROM metadane_zdjec m LEFT JOIN erp_partie p USING (id_partii)
        WHERE m.zbior = 'pula'
        """).df()
    return oceny.merge(meta, on="id_zdjecia", how="left", validate="many_to_one")


def zdjecia_unikalne(o: pd.DataFrame) -> pd.DataFrame:
    """Jedno zdjęcie raz (symulacja daje temu samemu zdjęciu zawsze tę samą odpowiedź; sprawdzamy to)."""
    if (o.groupby("id_zdjecia")["werdykt"].nunique() > 1).any():
        raise ValueError("To samo zdjęcie ma różne odpowiedzi w różnych rundach.")
    return o.drop_duplicates("id_zdjecia").reset_index(drop=True)


def _inna(d: pd.DataFrame) -> tuple[int, int]:
    return int((d["werdykt"] == "inna_wada").sum()), int(len(d))


# --------------------------------------------------------------------------------------------------------------------
# D1-D4: linia, okres, dostawca, kolekcja, MES
# --------------------------------------------------------------------------------------------------------------------


def sprawdzian_d1(o: pd.DataFrame) -> dict:
    c = _inna(o[o["przebieg"] == CELOWANE])
    wynik: dict = {"celowane": {"inna_wada": c[0], "zdjecia": c[1]}}
    for k in (K1, K2):
        n = _inna(o[o["przebieg"] == k])
        _, p = fisher_exact([[c[0], c[1] - c[0]], [n[0], n[1] - n[0]]], alternative="greater")
        wynik[k] = {"inna_wada": n[0], "zdjecia": n[1], "p": float(p)}
    return wynik | {"werdykt": _werdykt(any(wynik[k]["p"] >= PROG_FISHER for k in (K1, K2)))}


def mes_dzienne() -> pd.DataFrame:
    return (
        polacz()
        .execute(f"""
            SELECT linia, data, sum(plytek) AS plytek, sum(odrzut_plama) AS plama,
                   sum(odrzut_pekniecie + odrzut_odprysk + odrzut_odcien + odrzut_wypaczenie) AS inne
            FROM mes_sortownia_godz
            WHERE data BETWEEN DATE '{OKRES_PRZED[0]}' AND DATE '{OKRES_PO[1]}'
            GROUP BY ALL ORDER BY ALL
            """)
        .df()
        .assign(
            plama_proc=lambda d: 100 * d["plama"] / d["plytek"],
            inne_proc=lambda d: 100 * d["inne"] / d["plytek"],
            po=lambda d: d["data"] >= pd.Timestamp(OKRES_PO[0]),
        )
    )


def _roznica_okresow(tab: pd.DataFrame, dni_przed: np.ndarray, dni_po: np.ndarray) -> float:
    """(linia 3: po − przed) − średnia linii 1 i 2 (po − przed), średnie dziennych odsetków w pp."""
    zmiana = tab.loc[dni_po].mean() - tab.loc[dni_przed].mean()
    return float(zmiana[3] - (zmiana[1] + zmiana[2]) / 2)


def sprawdzian_d2(mes: pd.DataFrame) -> dict:
    plama = mes.pivot(index="data", columns="linia", values="plama_proc")
    inne = mes.pivot(index="data", columns="linia", values="inne_proc")
    po = plama.index >= pd.Timestamp(OKRES_PO[0])
    dni_przed, dni_po = plama.index[~po].to_numpy(), plama.index[po].to_numpy()
    los = np.random.default_rng(ZIARNO)
    roznice = np.array(
        [
            _roznica_okresow(
                plama,
                los.choice(dni_przed, size=len(dni_przed), replace=True),
                los.choice(dni_po, size=len(dni_po), replace=True),
            )
            for _ in range(LOSOWANIA)
        ]
    )
    zmiana_inne = float(inne.loc[dni_po, 3].mean() - inne.loc[dni_przed, 3].mean())
    zmiany = {
        int(linia): {
            "plama_przed": float(plama.loc[dni_przed, linia].mean()),
            "plama_po": float(plama.loc[dni_po, linia].mean()),
            "inne_przed": float(inne.loc[dni_przed, linia].mean()),
            "inne_po": float(inne.loc[dni_po, linia].mean()),
        }
        for linia in plama.columns
    }
    return {
        "dni_przed": len(dni_przed),
        "dni_po": len(dni_po),
        "linie": zmiany,
        "roznica_roznic_pp": _roznica_okresow(plama, dni_przed, dni_po),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
        "werdykt": _werdykt(float((roznice <= 0).mean()) > PROG_BOOTSTRAP),
        "D2b": {"zmiana_inne_linia_3_pp": zmiana_inne, "werdykt": _werdykt(zmiana_inne > PROG_D2B_PP)},
    }


def mes_miesiecznie(mes: pd.DataFrame) -> list[dict]:
    m = mes.assign(miesiac=mes["data"].dt.strftime("%Y-%m")).groupby(["linia", "miesiac"])[["plytek", "plama", "inne"]]
    m = m.sum().reset_index()
    return [
        {
            "linia": int(r.linia),
            "miesiac": r.miesiac,
            "plytek": int(r.plytek),
            "plama_proc": float(100 * r.plama / r.plytek),
            "inne_proc": float(100 * r.inne / r.plytek),
        }
        for r in m.itertuples()
    ]


def sprawdzian_d3(o: pd.DataFrame) -> dict:
    c = o[o["przebieg"] == CELOWANE]
    inna = (c["werdykt"] == "inna_wada").to_numpy()
    kolekcje = c["rodzina_kolekcji"].to_numpy()

    def stat(maska: np.ndarray) -> float:
        tab = pd.crosstab(kolekcje, maska)
        return float(chi2_contingency(tab.to_numpy(), correction=False)[0])

    obserwowana = stat(inna)
    los = np.random.default_rng(ZIARNO)
    perm = np.array([stat(los.permutation(inna)) for _ in range(PERMUTACJE_D3)])
    p = float((1 + (perm >= obserwowana).sum()) / (1 + PERMUTACJE_D3))
    tabela = (
        c.groupby("rodzina_kolekcji")
        .agg(zdjecia=("id_zdjecia", "size"), inna_wada=("werdykt", lambda s: int((s == "inna_wada").sum())))
        .reset_index()
        .to_dict(orient="records")
    )
    return {"chi2": obserwowana, "p_permutacji": p, "kolekcje": tabela, "werdykt": _werdykt(p < PROG_D3)}


def sprawdzian_d4(o: pd.DataFrame) -> dict:
    c = o[o["przebieg"] == CELOWANE]
    sie = _inna(c[c["data_czas"].dt.month == 8])
    wrz = _inna(c[c["data_czas"].dt.month == 9])
    _, p = fisher_exact([[wrz[0], wrz[1] - wrz[0]], [sie[0], sie[1] - sie[0]]], alternative="less")
    return {
        "sierpien": {"inna_wada": sie[0], "zdjecia": sie[1]},
        "wrzesien": {"inna_wada": wrz[0], "zdjecia": wrz[1]},
        "p": float(p),
        "werdykt": _werdykt(p < PROG_FISHER),
    }


def opis_innej_wady(o: pd.DataFrame) -> dict:
    """Rozkłady (bez sprawdzianu): wszystkie ocenione zdjęcia raz i zdjęcia z rund celowanych."""
    u = zdjecia_unikalne(o)
    u = u.assign(okres=np.where(u["data_czas"] >= pd.Timestamp(OKRES_PO[0]), "od 2026-08-01", "przed 2026-08-01"))
    inna = u[u["werdykt"] == "inna_wada"]

    def rozklad(d: pd.DataFrame, kolumny: list[str]) -> list[dict]:
        g = d.groupby(kolumny, dropna=False).agg(
            zdjecia=("id_zdjecia", "size"), inna_wada=("werdykt", lambda s: int((s == "inna_wada").sum()))
        )
        return [
            {**dict(zip(kolumny, k if isinstance(k, tuple) else (k,))), **v}
            for k, v in g.reset_index(drop=False).set_index(kolumny).to_dict(orient="index").items()
        ]

    c = o[o["przebieg"] == CELOWANE].assign(miesiac=lambda d: d["data_czas"].dt.strftime("%Y-%m"))
    return {
        "ocenione_zdjecia": int(len(u)),
        "inna_wada_zdjecia": int(len(inna)),
        "inna_wada_partie": int(inna["id_partii"].nunique()),
        "inna_wada_pierwsza": str(inna["data_czas"].min()),
        "inna_wada_ostatnia": str(inna["data_czas"].max()),
        "inna_wada_w_partiach_test_nowa": int(inna["partia_test_nowa"].sum()),
        "inna_wada_w_partiach_test_b": int(inna["partia_test_b"].sum()),
        "wg_linii_i_okresu": rozklad(u, ["linia", "okres"]),
        "wg_dostawcy": rozklad(u, ["dostawca_szkliwa"]),
        "celowane_wg_formatu": rozklad(c, ["format"]),
        "celowane_wg_miesiaca": rozklad(c, ["miesiac"]),
        "celowane_wg_zmiany": rozklad(c, ["zmiana"]),
        "celowane_wg_strumienia": rozklad(c, ["strumien"]),
        "odpowiedzi_wg_zestawu": {
            z: o[o["przebieg"] == z]["werdykt"].value_counts().sort_index().to_dict() for z in (CELOWANE, K1, K2)
        },
    }


# --------------------------------------------------------------------------------------------------------------------
# D5: wygląd jako liczba drobnych ciemnych punktów (dopisany po obejrzeniu zdjęć)
# --------------------------------------------------------------------------------------------------------------------


def skladowe_punktow(obraz: np.ndarray, prog: int) -> np.ndarray:
    """Ciemne plamki na płytce (x, y, szer., wys., pole): piksel ciemniejszy od mediany 11 × 11 o `prog`."""
    maska = cv2.erode(maska_plytki(obraz)["maska"].astype(np.uint8), np.ones((9, 9), np.uint8))
    szare = cv2.cvtColor(obraz, cv2.COLOR_RGB2GRAY).astype(np.int16)
    tlo = cv2.medianBlur(szare.astype(np.uint8), 11).astype(np.int16)
    ciemne = ((tlo - szare) > prog).astype(np.uint8) & maska
    return cv2.connectedComponentsWithStats(ciemne, 8)[2][1:]


def liczba_punktow(skladowe: np.ndarray, wypelnienie: float) -> int:
    """Punkty: pole 3-40 px, bok do 8 px, wypełnienie prostokąta otaczającego ≥ `wypelnienie`."""
    return int(
        sum(1 for _, _, w, h, pole in skladowe if 3 <= pole <= 40 and max(w, h) <= 8 and pole / (w * h) >= wypelnienie)
    )


def sprawdzian_d5(o: pd.DataFrame) -> dict:
    """Progi licznika dobrane na rundach celowanych 1-2, AUC inna_wada / ok na rundach 3-5 i kontrolach."""
    d = o[o["przebieg"].isin([CELOWANE, K1, K2])].copy()
    d["czesc"] = np.where((d["przebieg"] == CELOWANE) & (d["runda"] <= 2), "strojenie", "ocena")
    obrazy = {i: zdjecia.wczytaj_rgb(s) for i, s in zip(d["id_zdjecia"], d["sciezka"])}
    skladowe = {
        p: {i: skladowe_punktow(obr, p) for i, obr in obrazy.items()} for p in sorted({p for p, _ in SIATKA_D5})
    }
    para = d["werdykt"].isin(["ok", "inna_wada"])

    def punkty(p: int, w: float) -> np.ndarray:
        return np.array([liczba_punktow(skladowe[p][i], w) for i in d["id_zdjecia"]])

    auc_strojenia = {}
    for p, w in SIATKA_D5:
        s = para & (d["czesc"] == "strojenie")
        auc_strojenia[(p, w)] = float(roc_auc_score(d.loc[s, "werdykt"] == "inna_wada", punkty(p, w)[s.to_numpy()]))
    najlepsze = max(SIATKA_D5, key=lambda pw: auc_strojenia[pw])
    d["punkty"] = punkty(*najlepsze)
    ocena = para & (d["czesc"] == "ocena")
    auc = float(roc_auc_score(d.loc[ocena, "werdykt"] == "inna_wada", d.loc[ocena, "punkty"]))
    prog = int(d.loc[(d["czesc"] == "strojenie") & (d["werdykt"] == "inna_wada"), "punkty"].min())
    przeglad = d[(d["werdykt"] != "inna_wada") & (d["punkty"] >= prog)]
    return {
        "siatka_auc_strojenia": [{"prog": p, "wypelnienie": w, "auc": a} for (p, w), a in auc_strojenia.items()],
        "wybrane": {"prog": najlepsze[0], "wypelnienie": najlepsze[1]},
        "auc_oceny": auc,
        "zdjecia_oceny": {
            "inna_wada": int((ocena & (d["werdykt"] == "inna_wada")).sum()),
            "ok": int((ocena & (d["werdykt"] == "ok")).sum()),
        },
        "punkty_wg_odpowiedzi": {
            k: {"mediana": float(g.median()), "min": int(g.min()), "max": int(g.max()), "zdjecia": int(len(g))}
            for k, g in d.groupby("werdykt")["punkty"]
        },
        "punkty_ok_wg_kolekcji": {
            k: {"mediana": float(g.median()), "max": int(g.max())}
            for k, g in d[d["werdykt"] == "ok"].groupby("rodzina_kolekcji")["punkty"]
        },
        "prog_przegladu": prog,
        "do_ponownego_przegladu": przeglad.groupby("werdykt").size().to_dict(),
        "do_ponownego_przegladu_zdjecia": przeglad[["id_zdjecia", "przebieg", "werdykt", "punkty"]].to_dict(
            orient="records"
        ),
        "werdykt": _werdykt(auc < PROG_D5_AUC),
        "uwaga": "dopisany po obejrzeniu zdjęć z inną wadą; progi dobrane na rundach 1-2, ocena na pozostałych",
    }


# --------------------------------------------------------------------------------------------------------------------
# L1: ile przykładów (sonda liniowa na zamrożonej sieci)
# --------------------------------------------------------------------------------------------------------------------


@torch.no_grad()
def cechy(siec: torch.nn.Module, sciezki: list[str], urzadzenie: torch.device, partia: int = 64) -> np.ndarray:
    siec.eval()
    wynik = []
    for start in range(0, len(sciezki), partia):
        x = torch.stack([przygotuj(zdjecia.wczytaj_rgb(s)) for s in sciezki[start : start + partia]]).to(urzadzenie)
        wynik.append(siec.forward_head(siec.forward_features(x), pre_logits=True).float().cpu().numpy())
    return np.concatenate(wynik)


def sprawdzian_l1() -> dict:
    oceny = v3al.oceny_haliny()
    d = v3al.podzial(oceny, 0)
    uczaca, walidacja = wczytaj_podzial(polacz())
    model = wczytanie.wczytaj(v3al.WERSJA_STARTOWA, 0)
    neg = pd.concat([uczaca[["sciezka", "etykieta"]], d["stare"][["sciezka", "etykieta"]]], ignore_index=True)
    poz = d["nowe"][["sciezka"]].reset_index(drop=True)
    wal = pd.concat(
        [d["walidacja_nowej"][["sciezka", "etykieta"]], walidacja[["sciezka", "etykieta"]]], ignore_index=True
    )
    x_neg, x_poz, x_wal = (cechy(model.siec, t["sciezka"].tolist(), model.urzadzenie) for t in (neg, poz, wal))
    y_wal = (wal["etykieta"] == NOWA).to_numpy()

    def sonda(indeksy: np.ndarray) -> tuple[float, float]:
        x = np.vstack([x_neg, x_poz[indeksy]])
        y = np.r_[np.zeros(len(x_neg)), np.ones(len(indeksy))]
        skaler = StandardScaler().fit(x)
        lr = LogisticRegression(class_weight="balanced", max_iter=2000, C=1.0).fit(skaler.transform(x), y)
        p = lr.predict(skaler.transform(x_wal)).astype(bool)
        return float(p[y_wal].mean()), float(p[~y_wal].mean())

    los = np.random.default_rng(ZIARNO)
    krzywa = []
    for k in [k for k in PRZYKLADY_L if k < len(x_poz)]:
        wyniki = np.array([sonda(los.choice(len(x_poz), size=k, replace=False)) for _ in range(LOSOWANIA_L1)])
        krzywa.append(
            {
                "przyklady": k,
                "recall_mediana": float(np.median(wyniki[:, 0])),
                "recall_kwartyle": [float(np.quantile(wyniki[:, 0], 0.25)), float(np.quantile(wyniki[:, 0], 0.75))],
                "falszywe_mediana": float(np.median(wyniki[:, 1])),
            }
        )
    wszystkie = sonda(np.arange(len(x_poz)))
    krzywa.append(
        {
            "przyklady": len(x_poz),
            "recall_mediana": wszystkie[0],
            "recall_kwartyle": None,
            "falszywe_mediana": wszystkie[1],
        }
    )
    przy_20 = next(k for k in krzywa if k["przyklady"] == PRZYKLADY_L1)["recall_mediana"]
    return {
        "krzywa": krzywa,
        "nakluc_uczacych": int(len(x_poz)),
        "nakluc_walidacyjnych": int(y_wal.sum()),
        "pozostalych_walidacyjnych": int((~y_wal).sum()),
        "negatywow_uczacych": int(len(x_neg)),
        "werdykt": _werdykt(przy_20 < UDZIAL_L1 * wszystkie[0]),
    }


# --------------------------------------------------------------------------------------------------------------------
# Model: V1, N1-N3, S1-S4, Z1
# --------------------------------------------------------------------------------------------------------------------


def _pred(klucz: str, zbior: str) -> pd.DataFrame | None:
    sciezka = KATALOG / "predykcje" / f"{klucz}_{zbior}.csv"
    return pd.read_csv(sciezka).sort_values("id_zdjecia").reset_index(drop=True) if sciezka.exists() else None


def _opis_v3al(ziarno: int) -> dict:
    return json.loads(wczytanie.katalog_artefaktow("v3_al", ziarno)[1].read_text(encoding="utf-8"))


def _bootstrap_par(a: np.ndarray, b: np.ndarray) -> dict:
    indeksy = porownanie.losowania(len(a), ZIARNO, LOSOWANIA)
    roznice = a[indeksy].mean(axis=1) - b[indeksy].mean(axis=1)
    return {
        "roznica": float(a.mean() - b.mean()),
        "przedzial_95": [float(np.quantile(roznice, 0.025)), float(np.quantile(roznice, 0.975))],
        "odsetek_losowan_bez_wzrostu": float((roznice <= 0).mean()),
    }


def analiza_modelu() -> dict | None:
    potrzebne = [(k, z) for k in (*START.values(), *NOWY.values()) for z in ("test_nowa",)]
    potrzebne += [(k, "test_B") for k in (*START.values(), *NOWY.values())]
    pred = {(k, z): _pred(k, z) for k, z in potrzebne}
    brak = [f"{k}_{z}" for (k, z), p in pred.items() if p is None]
    if brak:
        print(f"Model: nie policzono, brak przewidywań {brak} (najpierw porownanie.py --zbior …).")
        return None
    wp = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    w: dict = {"modele": {}}
    for z in ZIARNA:
        for rola, k in (("start", START[z]), ("v3_al", NOWY[z])):
            tn, tb = pred[(k, "test_nowa")], pred[(k, "test_B")]
            yn, pn = tn["etykieta"].to_numpy(), tn["przewidziana"].to_numpy()
            yb, pb = tb["etykieta"].to_numpy(), tb["przewidziana"].to_numpy()
            w["modele"][k] = {
                "rola": rola,
                "ziarno": z,
                "test_nowa": {
                    "nakluc": int((yn == NOWA).sum()),
                    "nakluc_nazwanych_nakluciem": int(((yn == NOWA) & (pn == NOWA)).sum()),
                    "nakluc_nazwanych_wada": int(((yn == NOWA) & (pn != "ok")).sum()),
                    "ok": int((yn == "ok").sum()),
                    "ok_nazwanych_wada": int(((yn == "ok") & (pn != "ok")).sum()),
                    "ok_nazwanych_nakluciem": int(((yn == "ok") & (pn == NOWA)).sum()),
                    "klasy_nakluc": pd.Series(pn[yn == NOWA]).value_counts().sort_index().to_dict(),
                },
                "test_B": {
                    "macro_f1": float(f1_score(yb, pb, labels=list(KLASY), average="macro", zero_division=0)),
                    "czulosc": {k2: float((pb[yb == k2] == k2).mean()) for k2 in KLASY},
                    "ok_do_kontrolera": float((pb[yb == "ok"] != "ok").mean()),
                    "wady_nazwane_wada": float((pb[yb != "ok"] != "ok").mean()),
                    "przewidziane_nakluciem": int((pb == NOWA).sum()),
                },
                "walidacja_macro_f1": wp["walidacja"][k]["macro_f1"],
            }
    s: dict = {}
    opisy = {z: _opis_v3al(z) for z in ZIARNA}
    recall_v1 = {z: opisy[z]["historia"][-1]["recall_nowej"] for z in ZIARNA}
    s["V1"] = {
        "recall_walidacji_nowej": recall_v1,
        "nakluc_walidacyjnych": opisy[0]["historia"][-1]["nakluc"],
        "pozostale_nazwane_nakluciem": {z: opisy[z]["historia"][-1]["pozostale_nazwane_nowa"] for z in ZIARNA},
        "werdykt": _werdykt(any(r < PROG_V1 for r in recall_v1.values())),
    }
    m = w["modele"]
    rec = {z: m[NOWY[z]]["test_nowa"]["nakluc_nazwanych_nakluciem"] / m[NOWY[z]]["test_nowa"]["nakluc"] for z in ZIARNA}
    s["N1"] = {
        "recall": rec,
        "srednio": float(np.mean(list(rec.values()))),
        "werdykt": _werdykt(np.mean(list(rec.values())) < PROG_N1),
    }
    pary = {}
    for z in ZIARNA:
        a, b = pred[(NOWY[z], "test_nowa")], pred[(START[z], "test_nowa")]
        maska = (a["etykieta"] == NOWA).to_numpy()
        pary[z] = _bootstrap_par(
            (a["przewidziana"].to_numpy()[maska] != "ok").astype(float),
            (b["przewidziana"].to_numpy()[maska] != "ok").astype(float),
        )
    srednia = float(np.mean([p["roznica"] for p in pary.values()]))
    s["N2"] = {
        "pary": pary,
        "srednia_roznica": srednia,
        "werdykt": _werdykt(
            srednia <= 0 or any(p["odsetek_losowan_bez_wzrostu"] > PROG_BOOTSTRAP for p in pary.values())
        ),
    }
    n3 = float(
        np.mean(
            [
                100
                * (m[NOWY[z]]["test_nowa"]["ok_nazwanych_wada"] - m[START[z]]["test_nowa"]["ok_nazwanych_wada"])
                / m[NOWY[z]]["test_nowa"]["ok"]
                for z in ZIARNA
            ]
        )
    )
    s["N3"] = {"zmiana_pp": n3, "werdykt": _werdykt(n3 > PROG_N3_PP)}
    s1 = float(np.mean([m[START[z]]["test_B"]["macro_f1"] - m[NOWY[z]]["test_B"]["macro_f1"] for z in ZIARNA]))
    s["S1"] = {"spadek_macro_f1": s1, "werdykt": _werdykt(s1 > PROG_S1)}
    spadki = {
        k: float(
            np.mean([100 * (m[START[z]]["test_B"]["czulosc"][k] - m[NOWY[z]]["test_B"]["czulosc"][k]) for z in ZIARNA])
        )
        for k in KLASY
    }
    s["S2"] = {"spadek_czulosci_pp": spadki, "werdykt": _werdykt(max(spadki.values()) > PROG_S2_PP)}
    s3 = float(
        np.mean(
            [
                100 * (m[NOWY[z]]["test_B"]["ok_do_kontrolera"] - m[START[z]]["test_B"]["ok_do_kontrolera"])
                for z in ZIARNA
            ]
        )
    )
    s["S3"] = {
        "zmiana_pp": s3,
        "przewidziane_nakluciem": {z: m[NOWY[z]]["test_B"]["przewidziane_nakluciem"] for z in ZIARNA},
        "werdykt": _werdykt(s3 > PROG_S3_PP),
    }
    s4 = {z: m[START[z]]["walidacja_macro_f1"] - m[NOWY[z]]["walidacja_macro_f1"] for z in ZIARNA}
    s["S4"] = {"spadek_macro_f1_walidacji": s4, "werdykt": _werdykt(any(v > PROG_S4 for v in s4.values()))}
    s["Z1"] = {"recall": rec, "roznica": abs(rec[0] - rec[1]), "werdykt": _werdykt(abs(rec[0] - rec[1]) > PROG_Z1)}
    w["sprawdziany"] = s
    w["historia"] = {z: opisy[z]["historia"] for z in ZIARNA}
    w["dane_uczenia"] = {z: {k: v for k, v in opisy[z]["dane"].items() if k != "zdjecia_nowej_klasy"} for z in ZIARNA}
    return w


# --------------------------------------------------------------------------------------------------------------------
# Rysunek
# --------------------------------------------------------------------------------------------------------------------

TEKST, TEKST_WYCISZONY, POWIERZCHNIA, OBRYS = "#0b0b0b", "#52514e", "#fcfcfb", "#eb6834"
WYCINEK = 96  # bok wycinka ze środka płytki (px), powiększony na rysunku


def rysuj(o: pd.DataFrame, sciezka: Path = SCIEZKA_RYSUNKU) -> list[dict]:
    """8 nakłuć (kandydaci z części uczącej, losowanie ziarno 2026) i 4 dobre płytki z rund celowanych: całe zdjęcie
    i powiększony środek."""
    nowe = v3al.podzial(v3al.oceny_haliny(), 0)["nowe"].sort_values("id_zdjecia")
    nakl = nowe.sample(n=8, random_state=ZIARNO).sort_values(["rodzina_kolekcji", "id_zdjecia"])
    ok = (
        o[(o["przebieg"] == CELOWANE) & (o["werdykt"] == "ok")]
        .drop_duplicates("id_zdjecia")
        .sort_values("id_zdjecia")
        .sample(n=4, random_state=ZIARNO)
        .sort_values(["rodzina_kolekcji", "id_zdjecia"])
    )
    fig, osie = plt.subplots(3, 8, figsize=(16, 7.8), facecolor=POWIERZCHNIA)
    pokazane = []

    def panel(ax, obraz, tytul, wycinek=False):
        if wycinek:
            s = obraz.shape[0] // 2 - WYCINEK // 2
            obraz = obraz[s : s + WYCINEK, s : s + WYCINEK]
        ax.imshow(obraz, interpolation="nearest")
        if not wycinek:
            s = obraz.shape[0] // 2 - WYCINEK // 2
            ax.add_patch(plt.Rectangle((s, s), WYCINEK, WYCINEK, fill=False, edgecolor=OBRYS, linewidth=1.2))
        ax.set_title(tytul, fontsize=8, color=TEKST, pad=3)
        ax.set_axis_off()

    for j, (_, r) in enumerate(nakl.iterrows()):
        obraz = zdjecia.wczytaj_rgb(r["sciezka"])
        panel(osie[0, j], obraz, f"{r['id_zdjecia']}\n{r['rodzina_kolekcji']} · {str(r['data_czas'])[:10]}")
        panel(osie[1, j], obraz, "środek płytki (wycinek)", wycinek=True)
        pokazane.append({"id_zdjecia": r["id_zdjecia"], "odpowiedz": "inna_wada", "kolekcja": r["rodzina_kolekcji"]})
    for j, (_, r) in enumerate(ok.iterrows()):
        obraz = zdjecia.wczytaj_rgb(r["sciezka"])
        panel(osie[2, 2 * j], obraz, f"{r['id_zdjecia']} (ok)\n{r['rodzina_kolekcji']} · {str(r['data_czas'])[:10]}")
        panel(osie[2, 2 * j + 1], obraz, "środek płytki (wycinek)", wycinek=True)
        pokazane.append({"id_zdjecia": r["id_zdjecia"], "odpowiedz": "ok", "kolekcja": r["rodzina_kolekcji"]})
    fig.suptitle(
        "„Inna wada” Haliny Mazur na linii 3 od zmiany szkliwa: wiersze 1-2 nakłucia (całe zdjęcie i środek),"
        " wiersz 3 dobre płytki z tych samych rund",
        fontsize=11.5,
        color=TEKST,
        x=0.01,
        ha="left",
    )
    fig.text(
        0.01,
        0.01,
        "Zdjęcia wylosowane (ziarno 2026): 8 z 26 kandydatów na nakłucie w części uczącej, 4 z dobrych płytek rund"
        " celowanych. Pomarańczowy kwadrat: wycinek 96 × 96 px pokazany pod zdjęciem (nakłucia) albo obok (ok).\n"
        "Liczby i kod: docs/c3_nowa_wada.md, api/api/ai/wady_model/evals/c3_nowa_wada.py.",
        fontsize=8.3,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.94), h_pad=2.2)
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="jpg", dpi=100, facecolor=POWIERZCHNIA, pil_kwargs={"quality": 90})
    plt.close(fig)
    return pokazane


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _ile(n: int, z: int) -> str:
    return f"{n} z {z} ({_proc(n / z if z else None)})"


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    d, s = w["dane"], w["dane"]["sprawdziany"]
    d1 = s["D1"]
    t["Sprawdziany: dane"] = pd.DataFrame(
        [
            {
                "#": "D1",
                "Wynik": f"celowane {_ile(d1['celowane']['inna_wada'], d1['celowane']['zdjecia'])}; K1 "
                f"{_ile(d1[K1]['inna_wada'], d1[K1]['zdjecia'])}, p = {_l(d1[K1]['p'], 4)}; K2 "
                f"{_ile(d1[K2]['inna_wada'], d1[K2]['zdjecia'])}, p = {_l(d1[K2]['p'], 4)}",
                "Werdykt": d1["werdykt"],
            },
            {
                "#": "D2",
                "Wynik": f"różnica różnic {_l(s['D2']['roznica_roznic_pp'], 3)} pp"
                f" (95%: {_l(s['D2']['przedzial_95'][0], 3)}"
                f" – {_l(s['D2']['przedzial_95'][1], 3)}); {_proc(s['D2']['odsetek_losowan_bez_wzrostu'])} losowań ≤ 0",
                "Werdykt": s["D2"]["werdykt"],
            },
            {
                "#": "D2b",
                "Wynik": f"pozostałe odrzuty linii 3: {_l(s['D2']['D2b']['zmiana_inne_linia_3_pp'], 3)} pp",
                "Werdykt": s["D2"]["D2b"]["werdykt"],
            },
            {
                "#": "D3",
                "Wynik": f"chi-kwadrat {_l(s['D3']['chi2'], 2)}, p permutacji {_l(s['D3']['p_permutacji'], 4)}",
                "Werdykt": s["D3"]["werdykt"],
            },
            {
                "#": "D4",
                "Wynik": f"sierpień {_ile(s['D4']['sierpien']['inna_wada'], s['D4']['sierpien']['zdjecia'])}, wrzesień "
                f"{_ile(s['D4']['wrzesien']['inna_wada'], s['D4']['wrzesien']['zdjecia'])}, p = {_l(s['D4']['p'], 4)}",
                "Werdykt": s["D4"]["werdykt"],
            },
            {
                "#": "D5 (po obejrzeniu zdjęć)",
                "Wynik": f"AUC licznika punktów na rundach 3-5 i kontrolach {_l(s['D5']['auc_oceny'], 3)}"
                f" ({s['D5']['zdjecia_oceny']['inna_wada']} inna_wada, {s['D5']['zdjecia_oceny']['ok']} ok);"
                f" progi z rund 1-2: ciemniejsze o {s['D5']['wybrane']['prog']},"
                f" wypełnienie ≥ {_l(s['D5']['wybrane']['wypelnienie'], 1)}",
                "Werdykt": s["D5"]["werdykt"],
            },
            {
                "#": "L1",
                "Wynik": "; ".join(
                    f"{k['przyklady']} przykł.: recall {_l(k['recall_mediana'], 2)}" for k in w["dane"]["L1"]["krzywa"]
                )
                + f" ({w['dane']['L1']['nakluc_walidacyjnych']} nakłuć walidacyjnych)",
                "Werdykt": w["dane"]["L1"]["werdykt"],
            },
        ]
    )
    odpowiedzi = pd.DataFrame(
        [
            {"Zestaw": NAZWY_ZESTAWOW[z]} | {k: v for k, v in o.items()}
            for z, o in d["opis"]["odpowiedzi_wg_zestawu"].items()
        ]
    )
    odpowiedzi = odpowiedzi.fillna(0).astype({k: int for k in odpowiedzi.columns if k != "Zestaw"})
    t["Odpowiedzi Haliny w zestawach (oceny odczytane z Label Studio)"] = odpowiedzi
    for klucz, tytul in (
        ("wg_linii_i_okresu", "Wszystkie ocenione zdjęcia puli (każde raz): inna wada według linii i okresu"),
        ("wg_dostawcy", "Wszystkie ocenione zdjęcia puli: inna wada według dostawcy szkliwa (erp_partie)"),
        ("celowane_wg_formatu", "Rundy celowane: według formatu"),
        ("celowane_wg_miesiaca", "Rundy celowane: według miesiąca"),
        ("celowane_wg_zmiany", "Rundy celowane: według zmiany"),
    ):
        t[tytul] = pd.DataFrame(
            [
                {
                    **{k: v for k, v in r.items() if k not in ("zdjecia", "inna_wada")},
                    "Zdjęcia": r["zdjecia"],
                    "Inna wada": _ile(r["inna_wada"], r["zdjecia"]),
                }
                for r in d["opis"][klucz]
            ]
        )
    t["Rundy celowane: według kolekcji (D3)"] = pd.DataFrame(
        [
            {
                "Kolekcja": r["rodzina_kolekcji"],
                "Zdjęcia": r["zdjecia"],
                "Inna wada": _ile(r["inna_wada"], r["zdjecia"]),
            }
            for r in s["D3"]["kolekcje"]
        ]
    )
    t["MES: odrzuty na sortowni według miesiąca (% płytek)"] = pd.DataFrame(
        [
            {
                "Linia": r["linia"],
                "Miesiąc": r["miesiac"],
                "Płytek": _l(r["plytek"]),
                "Plama": _l(r["plama_proc"], 3),
                "Pozostałe wady": _l(r["inne_proc"], 3),
            }
            for r in d["mes_miesiecznie"]
        ]
    )
    t["MES: średni dzienny odsetek odrzutów, kwiecień-lipiec wobec sierpnia-września 2026 (D2)"] = pd.DataFrame(
        [
            {
                "Linia": linia,
                "Plama przed": _l(v["plama_przed"], 3),
                "Plama po": _l(v["plama_po"], 3),
                "Pozostałe przed": _l(v["inne_przed"], 3),
                "Pozostałe po": _l(v["inne_po"], 3),
            }
            for linia, v in s["D2"]["linie"].items()
        ]
    )
    d5 = s["D5"]
    t["D5: licznik drobnych ciemnych punktów według odpowiedzi Haliny (rundy celowane i kontrolne)"] = pd.DataFrame(
        [
            {"Odpowiedź": k, "Zdjęcia": v["zdjecia"], "Mediana": _l(v["mediana"], 1), "Min": v["min"], "Max": v["max"]}
            for k, v in d5["punkty_wg_odpowiedzi"].items()
        ]
    )
    t["D5: dobre płytki według kolekcji"] = pd.DataFrame(
        [
            {"Kolekcja": k, "Mediana": _l(v["mediana"], 1), "Max": v["max"]}
            for k, v in d5["punkty_ok_wg_kolekcji"].items()
        ]
    )
    t["D5: zdjęcia bez odpowiedzi „inna wada” z liczbą punktów ≥ najmniejszej wśród nakłuć z rund 1-2"] = pd.DataFrame(
        [{"Odpowiedź Haliny": k, "Zdjęcia": v} for k, v in d5["do_ponownego_przegladu"].items()]
        or [{"Odpowiedź Haliny": "–", "Zdjęcia": 0}]
    )
    t["L1: sonda liniowa na zamrożonej sieci v3 (50 losowań na liczbę przykładów)"] = pd.DataFrame(
        [
            {
                "Przykłady nakłucia": k["przyklady"],
                "Recall na partiach walidacyjnych (mediana)": _l(k["recall_mediana"], 3),
                "Kwartyle": (
                    "–"
                    if k["recall_kwartyle"] is None
                    else f"{_l(k['recall_kwartyle'][0], 3)} – {_l(k['recall_kwartyle'][1], 3)}"
                ),
                "Pozostałe zdjęcia walidacji nazwane nakłuciem (mediana)": _proc(k["falszywe_mediana"]),
            }
            for k in w["dane"]["L1"]["krzywa"]
        ]
    )
    u = d["uczenie_a_partie_testowe"]
    t["Dane uczenia a partie zbiorów testowych"] = pd.DataFrame(
        [
            {
                "Co": "nakłucia do uczenia v3_al (z nich z partii test_B)",
                "Liczba": f"{u['nakluc_uczacych']} ({u['nakluc_uczacych_z_partii_test_b']})",
            },
            {"Co": "nakłucia na partiach walidacyjnych", "Liczba": u["nakluc_walidacyjnych"]},
            *[
                {
                    "Co": f"model startowy, ziarno {z}: zdjęcia puli w douczaniu (z partii test_nowa)",
                    "Liczba": f"{v['zdjecia_puli']} ({v['z_partii_test_nowa']})",
                }
                for z, v in u["model_startowy"].items()
            ],
        ]
    )
    m = w.get("model")
    if m is None:
        t["Sprawdziany: model"] = pd.DataFrame(
            [{"#": "V1, N1-N3, S1-S4, Z1", "Wynik": "nie policzono: brak ocen modeli"}]
        )
        return t
    sm = m["sprawdziany"]
    t["Sprawdziany: model"] = pd.DataFrame(
        [
            {
                "#": "V1",
                "Wynik": f"recall nakłucia na partiach walidacyjnych ({sm['V1']['nakluc_walidacyjnych']} nakłuć): "
                + "; ".join(f"ziarno {z}: {_l(r, 3)}" for z, r in sm["V1"]["recall_walidacji_nowej"].items()),
                "Werdykt": sm["V1"]["werdykt"],
            },
            {
                "#": "N1",
                "Wynik": "nakłucia test_nowa nazwane nakłuciem: "
                + "; ".join(f"ziarno {z}: {_proc(r)}" for z, r in sm["N1"]["recall"].items())
                + f"; średnio {_proc(sm['N1']['srednio'])}",
                "Werdykt": sm["N1"]["werdykt"],
            },
            {
                "#": "N2",
                "Wynik": "nakłucia nazwane wadą, v3_al − start: średnio"
                + f" {_l(100 * sm['N2']['srednia_roznica'], 1)} pp; "
                + "; ".join(
                    f"ziarno {z}: {_l(100 * p['roznica'], 1)} pp, {_proc(p['odsetek_losowan_bez_wzrostu'])} losowań ≤ 0"
                    for z, p in sm["N2"]["pary"].items()
                ),
                "Werdykt": sm["N2"]["werdykt"],
            },
            {
                "#": "N3",
                "Wynik": f"dobre płytki test_nowa nazwane wadą, v3_al − start: {_l(sm['N3']['zmiana_pp'], 1)} pp",
                "Werdykt": sm["N3"]["werdykt"],
            },
            {
                "#": "S1",
                "Wynik": f"macro-F1 6 klas na test_B, start − v3_al: {_l(sm['S1']['spadek_macro_f1'], 3)}",
                "Werdykt": sm["S1"]["werdykt"],
            },
            {
                "#": "S2",
                "Wynik": "spadek czułości (pp): "
                + "; ".join(f"{NAZWY_KLAS[k]} {_l(v, 1)}" for k, v in sm["S2"]["spadek_czulosci_pp"].items()),
                "Werdykt": sm["S2"]["werdykt"],
            },
            {
                "#": "S3",
                "Wynik": f"ok do kontrolera na test_B, v3_al − start: {_l(sm['S3']['zmiana_pp'], 1)} pp;"
                + " przewidziane nakłuciem: "
                + "; ".join(f"ziarno {z}: {n}" for z, n in sm["S3"]["przewidziane_nakluciem"].items()),
                "Werdykt": sm["S3"]["werdykt"],
            },
            {
                "#": "S4",
                "Wynik": "spadek macro-F1 walidacji: "
                + "; ".join(f"ziarno {z}: {_l(v, 3)}" for z, v in sm["S4"]["spadek_macro_f1_walidacji"].items()),
                "Werdykt": sm["S4"]["werdykt"],
            },
            {
                "#": "Z1",
                "Wynik": f"różnica recall nakłucia między ziarnami {_l(sm['Z1']['roznica'], 3)}",
                "Werdykt": sm["Z1"]["werdykt"],
            },
        ]
    )
    t["Modele na test_nowa (30 nakłuć, 30 dobrych płytek z linii 3)"] = pd.DataFrame(
        [
            {
                "Model": k,
                "Nakłucia nazwane nakłuciem": _ile(
                    v["test_nowa"]["nakluc_nazwanych_nakluciem"], v["test_nowa"]["nakluc"]
                ),
                "Nakłucia nazwane wadą": _ile(v["test_nowa"]["nakluc_nazwanych_wada"], v["test_nowa"]["nakluc"]),
                "Klasy nadane nakłuciom": ", ".join(
                    f"{NAZWY_KLAS.get(c, c)} {n}" for c, n in v["test_nowa"]["klasy_nakluc"].items()
                ),
                "Dobre płytki nazwane wadą": _ile(v["test_nowa"]["ok_nazwanych_wada"], v["test_nowa"]["ok"]),
                "Dobre płytki nazwane nakłuciem": _ile(v["test_nowa"]["ok_nazwanych_nakluciem"], v["test_nowa"]["ok"]),
            }
            for k, v in m["modele"].items()
        ]
    )
    t["Modele na test_B (stare klasy) i walidacji"] = pd.DataFrame(
        [
            {
                "Model": k,
                "Macro-F1 (6 klas)": _l(v["test_B"]["macro_f1"]),
                "Wady nazwane wadą": _proc(v["test_B"]["wady_nazwane_wada"]),
                "Ok do kontrolera": _proc(v["test_B"]["ok_do_kontrolera"]),
                "Przewidziane nakłuciem": v["test_B"]["przewidziane_nakluciem"],
                "Macro-F1 walidacji": _l(v["walidacja_macro_f1"]),
            }
            for k, v in m["modele"].items()
        ]
    )
    t["Czułość starych klas na test_B"] = pd.DataFrame(
        [{"Model": k} | {NAZWY_KLAS[c]: _l(v["test_B"]["czulosc"][c]) for c in KLASY} for k, v in m["modele"].items()]
    )
    t["Douczanie v3_al: walidacja po epokach (wspólna 330 zdjęć i nowa klasa)"] = pd.DataFrame(
        [
            {
                "Ziarno": z,
                "Epoka": h["epoka"],
                "Faza": h.get("faza", ""),
                "Macro-F1 walidacji": _l(h["macro_f1_walidacji"]),
                "Recall nakłucia": _l(h["recall_nowej"]),
                "Pozostałe nazwane nakłuciem": _proc(h["pozostale_nazwane_nowa"]),
            }
            for z, hist in m["historia"].items()
            for h in hist
        ]
    )
    t["Dane douczania v3_al"] = pd.DataFrame(
        [
            {
                "Ziarno": z,
                "Część ucząca treningu": v["trening_czesc_uczaca"],
                "Pula: stare klasy": v["pula_stare_klasy"],
                "Pula: nakłucia": v["pula_nowa_klasa"],
                "Partie walidacyjne nakłucia": len(v["partie_walidacyjne_nowej"]),
                "Walidacja nowej klasy": ", ".join(f"{k2} {n}" for k2, n in v["walidacja_nowej_wg_klasy"].items()),
            }
            for z, v in m["dane_uczenia"].items()
        ]
    )
    return t


def zapisz_tabele(w: dict, sciezka: Path = SCIEZKA_TABEL) -> None:
    tekst = ["# Tabele C3: nowa wada i Wady płytek v3_al (generuje api/api/ai/wady_model/evals/c3_nowa_wada.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    sciezka.write_text("\n".join(tekst), encoding="utf-8")


def uczenie_a_partie_testowe() -> dict:
    """Nakłucia do uczenia v3_al z partii test_B (dozwolone) i zdjęcia z partii test_nowa w douczaniu modelu startowego
    (`zdjecia_puli` z `artefakty.json` v3_aktywne_uczenie: oceny z klasą, które uczyły model)."""
    oceny = v3al.oceny_haliny()
    d = v3al.podzial(oceny, 0)
    partie_test_nowa = set(
        r[0] for r in polacz().execute("SELECT id_partii FROM metadane_zdjec WHERE zbior = 'test_nowa'").fetchall()
    )
    partia = polacz().execute("SELECT id_zdjecia, id_partii FROM metadane_zdjec WHERE zbior = 'pula'").df()
    partia = dict(zip(partia["id_zdjecia"], partia["id_partii"]))
    start = {}
    for z in ZIARNA:
        opis = json.loads(wczytanie.katalog_artefaktow(v3al.WERSJA_STARTOWA, z)[1].read_text(encoding="utf-8"))
        start[z] = {
            "zdjecia_puli": len(opis["zdjecia_puli"]),
            "z_partii_test_nowa": sum(partia[i] in partie_test_nowa for i in opis["zdjecia_puli"]),
        }
    return {
        "nakluc_uczacych": int(len(d["nowe"])),
        "nakluc_uczacych_z_partii_test_b": int(d["nowe"]["partia_test_b"].sum()),
        "nakluc_walidacyjnych": int((d["walidacja_nowej"]["etykieta"] == NOWA).sum()),
        "model_startowy": start,
    }


def main() -> None:
    argparse.ArgumentParser(description="C3: nowa wada i v3_al.").parse_args()
    o = oceny_rund()
    mes = mes_dzienne()
    dane = {
        "sprawdziany": {
            "D1": sprawdzian_d1(o),
            "D2": sprawdzian_d2(mes),
            "D3": sprawdzian_d3(o),
            "D4": sprawdzian_d4(o),
            "D5": sprawdzian_d5(o),
        },
        "opis": opis_innej_wady(o),
        "mes_miesiecznie": mes_miesiecznie(mes),
        "L1": sprawdzian_l1(),
        "rysunek": rysuj(o),
        "uczenie_a_partie_testowe": uczenie_a_partie_testowe(),
    }
    wyniki = c3_skrot._na_json({"dane": dane, "model": analiza_modelu()})
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    zapisz_tabele(wyniki)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
