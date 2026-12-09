"""C3: Wady płytek v1 (`v1_transfer`) na walidacji: miary, sprawdziany i krzywe uczenia (`docs/c3_v1_transfer.md`).

Uruchomienie z katalogu głównego repozytorium, gdy model jest wytrenowany (`versions/v1_transfer/trening.py`, do
sprawdzianu W4 także `--ziarno 1`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_v1_transfer

Wszystko liczymy na walidacji: 330 zdjęć wydzielonych z treningu (`evals/podzial_walidacji.json`, warstwy klasa × linia,
ziarno 2026). Zbiorów testowych skrypt nie czyta (CLAUDE.md, zasada 1); ocena na test_A i test_B to osobny krok.
Przewidywania liczymy na CPU, żeby ten sam model dawał przy każdym uruchomieniu te same liczby (MPS nie gwarantuje
powtarzalności). Wyniki: `wyniki_c3_v1_transfer.json`, przewidywania dla każdego zdjęcia walidacji:
`predykcje_v1_transfer_walidacja.csv`, tabele: `tabele_c3_v1_transfer.md` (obok), krzywe: `docs/img/c3_v1_krzywe.svg`.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je w trakcie uczenia, zanim zobaczyłem jakikolwiek wynik
walidacji. „Wada” w W2 i W5 to każda z pięciu klas wad, czyli pytanie „czy płytka jest dobra”, bez rodzaju wady.

- W1. Model rozpoznaje klasy lepiej niż linia bazowa „zawsze najczęstsza klasa części uczącej” (`ok`). Sprawdzian:
  macro-F1 na walidacji. Próg obalenia: macro-F1 modelu nie większe niż macro-F1 linii bazowej + 0,10.
- W2a. Model odróżnia wadę od `ok` lepiej niż sama linia. Linia bazowa: w każdej linii najczęstsza odpowiedź wada/ok
  części uczącej (linia 1: wada, linie 2 i 3: ok; docs/c3_zbiory.md, tabela 4a). Sprawdzian: trafność wada/ok na
  walidacji. Próg obalenia: trafność modelu nie większa niż trafność reguły linii + 5 punktów procentowych.
- W2b. Model wykrywa wady tak samo pod ciepłym światłem (linie 2 i 3) jak pod zimnym (linia 1). Sprawdzian: odsetek
  zdjęć wad uznanych za wadę (dowolną) w każdym świetle. Próg obalenia: pod ciepłym światłem o ponad 20 punktów
  procentowych mniej niż pod zimnym. Pod ciepłym światłem walidacja ma tylko 23 zdjęcia wad, więc próg jest szeroki.
- W2c. Model nie alarmuje częściej przy płytkach `ok` pod zimnym światłem. Sprawdzian: odsetek zdjęć `ok` uznanych za
  wadę w każdym świetle. Próg obalenia: pod zimnym światłem o ponad 10 punktów procentowych więcej niż pod ciepłym.
- W3. Wynik walidacji nie zależy od tego, czy partia zdjęcia ma zdjęcie w części uczącej. Sprawdzian: trafność
  (6 klas) na zdjęciach z partii obecnych w części uczącej i na pozostałych. Próg obalenia: różnica ponad 10 punktów
  procentowych.
- W4. Wynik nie zależy od ziarna uczenia. Sprawdzian: ten sam podział i te same ustawienia, ziarno 1 zamiast 0
  (`artefakty/ziarno_1/`). Próg obalenia: macro-F1 na walidacji różni się o ponad 0,05.
- W5. Decyzja wada/ok nie zależy od barwy i jasności światła. Sprawdzian (zdjęcia przerobione, nie prawdziwe):
  zdjęcia walidacji z linii 1 mnożę w każdym kanale RGB przez stosunek średniego koloru karty szarości pod ciepłym
  i pod zimnym światłem (docs/c3_zbiory.md, tabela 11; `wyniki_c3_zbiory.json`, klucz `k4`), a zdjęcia z linii 2 i 3
  przez odwrotność. Próg obalenia: ponad 10% zdjęć wad z linii 1 zmienia decyzję z wady na `ok` albo ponad 10% zdjęć
  `ok` z linii 2 i 3 zmienia decyzję z `ok` na wadę. Przeróbka zmienia barwę płytki i karty, ale nie tło (taśmę),
  więc sprawdza tylko część możliwego skrótu „światło = wada”.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "c3_v1_transfer"  # stałe id w SVG: ten sam plik przy każdym uruchomieniu
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402
from sklearn.metrics import precision_recall_fscore_support  # noqa: E402
from sklearn.metrics import balanced_accuracy_score, confusion_matrix, f1_score  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.adapters.pliki import zdjecia  # noqa: E402
from api.ai.wady_model.base import KLASY, KRYTYCZNE  # noqa: E402
from api.ai.wady_model.dane import wczytaj_podzial  # noqa: E402
from api.ai.wady_model.versions.v1_transfer.model import KATALOG as KATALOG_WERSJI  # noqa: E402
from api.ai.wady_model.versions.v1_transfer.model import KATALOG_ARTEFAKTOW, Model  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_v1_transfer.json"
SCIEZKA_PREDYKCJI = KATALOG / "predykcje_v1_transfer_walidacja.csv"
SCIEZKA_TABEL = KATALOG / "tabele_c3_v1_transfer.md"
SCIEZKA_WYKRESU = KATALOG_GLOWNY / "docs" / "img" / "c3_v1_krzywe.svg"
WYNIKI_C3_ZBIORY = KATALOG / "wyniki_c3_zbiory.json"
ZIARNO_STABILNOSCI = 1

PROG_W1 = 0.10
PROG_W2A_PP = 5.0
PROG_W2B_PP = 20.0
PROG_W2C_PP = 10.0
PROG_W3_PP = 10.0
PROG_W4 = 0.05
PROG_W5 = 0.10

# Kolory jak w palecie referencyjnej skilla dataviz (sloty 1 i 2, sprawdzone validate_palette.js, tryb jasny).
KOLOR_UCZACA = "#2a78d6"
KOLOR_WALIDACJA = "#eb6834"
TEKST = "#0b0b0b"
TEKST_WYCISZONY = "#52514e"
OSIE = "#c3c2b7"
POWIERZCHNIA = "#fcfcfb"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _swiatlo(linia: int) -> str:
    return "zimne (linia 1)" if int(linia) == 1 else "ciepłe (linie 2, 3)"


# --------------------------------------------------------------------------------------------------------------------
# Przewidywania i miary
# --------------------------------------------------------------------------------------------------------------------


def przewiduj(model: Model, obrazy: list[np.ndarray]) -> np.ndarray:
    return model.prawdopodobienstwa(obrazy)


def tabela_predykcji(walidacja: pd.DataFrame, p: np.ndarray, partie_uczace: set[str]) -> pd.DataFrame:
    wynik = walidacja[["id_zdjecia", "etykieta", "linia", "id_partii", "rodzina_kolekcji"]].copy()
    wynik["przewidziana"] = [KLASY[i] for i in p.argmax(axis=1)]
    wynik["partia_w_czesci_uczacej"] = wynik["id_partii"].isin(partie_uczace)
    for i, klasa in enumerate(KLASY):
        wynik[f"p_{klasa}"] = p[:, i].round(6)
    return wynik


def miary(pred: pd.DataFrame) -> dict:
    y, p = pred["etykieta"], pred["przewidziana"]
    precyzja, czulosc, f1, liczba = precision_recall_fscore_support(y, p, labels=list(KLASY), zero_division=0)
    return {
        "zdjecia": len(pred),
        "trafnosc": float((y == p).mean()),
        "macro_f1": float(f1_score(y, p, labels=list(KLASY), average="macro", zero_division=0)),
        "trafnosc_zrownowazona": float(balanced_accuracy_score(y, p)),
        "klasy": [
            {"klasa": k, "zdjecia": int(n), "precyzja": float(pr), "czulosc": float(cz), "f1": float(f)}
            for k, pr, cz, f, n in zip(KLASY, precyzja, czulosc, f1, liczba)
        ],
        "macierz_pomylek": confusion_matrix(y, p, labels=list(KLASY)).tolist(),
    }


def wada_ok(pred: pd.DataFrame) -> pd.DataFrame:
    """Pytanie „czy płytka ma wadę” w każdym świetle: czułość na wady, fałszywe alarmy, wady krytyczne uznane za ok."""
    p = pred.assign(
        wada=pred["etykieta"] != "ok",
        alarm=pred["przewidziana"] != "ok",
        swiatlo=pred["linia"].map(_swiatlo),
    )
    wiersze = []
    for swiatlo, c in [*p.groupby("swiatlo", sort=False), ("razem", p)]:
        wady, ok = c[c["wada"]], c[~c["wada"]]
        krytyczne = c[c["etykieta"].isin(KRYTYCZNE)]
        wiersze.append(
            {
                "swiatlo": swiatlo,
                "zdjecia": len(c),
                "trafnosc_6_klas": float((c["etykieta"] == c["przewidziana"]).mean()),
                "trafnosc_wada_ok": float((c["wada"] == c["alarm"]).mean()),
                "zdjecia_wad": len(wady),
                "wady_uznane_za_wade": int(wady["alarm"].sum()),
                "czulosc_wad": float(wady["alarm"].mean()) if len(wady) else float("nan"),
                "zdjecia_ok": len(ok),
                "ok_uznane_za_wade": int(ok["alarm"].sum()),
                "falszywe_alarmy": float(ok["alarm"].mean()) if len(ok) else float("nan"),
                "zdjecia_wad_krytycznych": len(krytyczne),
                "krytyczne_uznane_za_ok": int((krytyczne["przewidziana"] == "ok").sum()),
            }
        )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def sprawdzian_w1(pred: pd.DataFrame, uczaca: pd.DataFrame) -> dict:
    najczestsza = uczaca["etykieta"].value_counts().idxmax()
    bazowa = float(f1_score(pred["etykieta"], [najczestsza] * len(pred), labels=list(KLASY), average="macro"))
    model = float(f1_score(pred["etykieta"], pred["przewidziana"], labels=list(KLASY), average="macro"))
    return {
        "najczestsza_klasa": najczestsza,
        "macro_f1_bazowej": bazowa,
        "macro_f1_modelu": model,
        "werdykt": _werdykt(model <= bazowa + PROG_W1),
    }


def regula_linii(uczaca: pd.DataFrame) -> dict[int, bool]:
    """Dla każdej linii: czy w części uczącej więcej jest zdjęć wad niż `ok` (wtedy reguła mówi „wada”)."""
    return {int(linia): bool((c["etykieta"] != "ok").mean() > 0.5) for linia, c in uczaca.groupby("linia")}


def sprawdzian_w2(pred: pd.DataFrame, uczaca: pd.DataFrame, tabela: pd.DataFrame) -> dict:
    regula = regula_linii(uczaca)
    wada = pred["etykieta"] != "ok"
    trafnosc_reguly = float((pred["linia"].map(regula) == wada).mean())
    trafnosc_modelu = float(((pred["przewidziana"] != "ok") == wada).mean())
    t = tabela.set_index("swiatlo")
    zimne, cieple = t.loc["zimne (linia 1)"], t.loc["ciepłe (linie 2, 3)"]
    roznica_czulosci = 100 * (zimne["czulosc_wad"] - cieple["czulosc_wad"])
    roznica_alarmow = 100 * (zimne["falszywe_alarmy"] - cieple["falszywe_alarmy"])
    return {
        "W2a": {
            "regula": {f"linia {k}": "wada" if v else "ok" for k, v in regula.items()},
            "trafnosc_reguly": trafnosc_reguly,
            "trafnosc_modelu": trafnosc_modelu,
            "werdykt": _werdykt(100 * (trafnosc_modelu - trafnosc_reguly) <= PROG_W2A_PP),
        },
        "W2b": {
            "czulosc_zimne": float(zimne["czulosc_wad"]),
            "czulosc_cieple": float(cieple["czulosc_wad"]),
            "roznica_pp": float(roznica_czulosci),
            "werdykt": _werdykt(roznica_czulosci > PROG_W2B_PP),
        },
        "W2c": {
            "alarmy_zimne": float(zimne["falszywe_alarmy"]),
            "alarmy_cieple": float(cieple["falszywe_alarmy"]),
            "roznica_pp": float(roznica_alarmow),
            "werdykt": _werdykt(roznica_alarmow > PROG_W2C_PP),
        },
    }


def sprawdzian_w3(pred: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Trafność według tego, czy partia jest w części uczącej; drugi wynik to te same grupy w warstwach
    światło × wada/ok (wyjaśnienie składu grup, bez progu)."""
    p = pred.assign(
        trafne=pred["etykieta"] == pred["przewidziana"],
        wada=pred["etykieta"] != "ok",
        linia_1=pred["linia"] == 1,
        swiatlo=pred["linia"].map(_swiatlo),
    )
    tab = (
        p.groupby("partia_w_czesci_uczacej")
        .agg(
            zdjecia=("trafne", "size"),
            zdjecia_wad=("wada", "sum"),
            zdjecia_linii_1=("linia_1", "sum"),
            trafne=("trafne", "sum"),
            trafnosc=("trafne", "mean"),
        )
        .reset_index()
    )
    warstwy = (
        p.assign(rodzaj=np.where(p["wada"], "wada", "ok"))
        .groupby(["swiatlo", "rodzaj", "partia_w_czesci_uczacej"])
        .agg(zdjecia=("trafne", "size"), trafne=("trafne", "sum"), trafnosc=("trafne", "mean"))
        .reset_index()
    )
    t = tab.set_index("partia_w_czesci_uczacej")["trafnosc"]
    roznica = 100 * (float(t.get(True, np.nan)) - float(t.get(False, np.nan)))
    return tab, warstwy, {"roznica_pp": roznica, "werdykt": _werdykt(abs(roznica) > PROG_W3_PP)}


def sprawdzian_w4(pred: pd.DataFrame, pred_ziarno: pd.DataFrame | None) -> dict:
    if pred_ziarno is None:
        return {"werdykt": "niesprawdzony", "powod": f"brak modelu artefakty/ziarno_{ZIARNO_STABILNOSCI}"}
    f1_0 = float(f1_score(pred["etykieta"], pred["przewidziana"], labels=list(KLASY), average="macro"))
    f1_1 = float(f1_score(pred_ziarno["etykieta"], pred_ziarno["przewidziana"], labels=list(KLASY), average="macro"))
    return {
        "macro_f1_ziarno_0": f1_0,
        f"macro_f1_ziarno_{ZIARNO_STABILNOSCI}": f1_1,
        "roznica": f1_1 - f1_0,
        "zgodne_przewidywania": float(
            (pred["przewidziana"].to_numpy() == pred_ziarno["przewidziana"].to_numpy()).mean()
        ),
        "werdykt": _werdykt(abs(f1_1 - f1_0) > PROG_W4),
    }


def wspolczynniki_swiatla() -> dict[str, np.ndarray]:
    """Mnożniki RGB z kart szarości (docs/c3_zbiory.md, tabela 11): zimne → ciepłe i ciepłe → zimne."""
    k4 = {w["warunki"]: np.array([w["r"], w["g"], w["b"]]) for w in json.loads(WYNIKI_C3_ZBIORY.read_text())["k4"]}
    return {"zimne_na_cieple": k4["L23_cieple"] / k4["L1_zimne"], "cieple_na_zimne": k4["L1_zimne"] / k4["L23_cieple"]}


def przemaluj(obraz: np.ndarray, mnozniki: np.ndarray) -> np.ndarray:
    return np.clip(np.rint(obraz.astype(np.float64) * mnozniki), 0, 255).astype(np.uint8)


def sprawdzian_w5(model: Model, walidacja: pd.DataFrame, obrazy: list[np.ndarray], pred: pd.DataFrame) -> dict:
    mnozniki = wspolczynniki_swiatla()
    wyniki = {"mnozniki": {k: [round(float(x), 4) for x in v] for k, v in mnozniki.items()}}
    przypadki = [
        ("wady_linii_1_pod_cieplym", (walidacja["linia"] == 1) & (walidacja["etykieta"] != "ok"), "zimne_na_cieple"),
        ("ok_linii_2_3_pod_zimnym", (walidacja["linia"] != 1) & (walidacja["etykieta"] == "ok"), "cieple_na_zimne"),
    ]
    obalil = False
    for nazwa, maska, kierunek in przypadki:
        indeksy = np.flatnonzero(maska.to_numpy())
        przed = pred["przewidziana"].to_numpy()[indeksy] != "ok"
        p = model.prawdopodobienstwa([przemaluj(obrazy[i], mnozniki[kierunek]) for i in indeksy])
        po = np.array([KLASY[i] for i in p.argmax(axis=1)]) != "ok"
        zmienione = int((przed & ~po).sum()) if nazwa.startswith("wady") else int((~przed & po).sum())
        wyniki[nazwa] = {
            "zdjecia": len(indeksy),
            "wada_przed": int(przed.sum()),
            "wada_po": int(po.sum()),
            "zmiana_decyzji": zmienione,
            "odsetek_zmian": zmienione / len(indeksy),
        }
        obalil = obalil or zmienione / len(indeksy) > PROG_W5
    wyniki["werdykt"] = _werdykt(obalil)
    return wyniki


# --------------------------------------------------------------------------------------------------------------------
# Krzywe uczenia
# --------------------------------------------------------------------------------------------------------------------


def rysuj_krzywe(opis: dict, sciezka: Path) -> None:
    h = pd.DataFrame(opis["historia"])
    fazy = [
        {"faza": f, "od": int(c["epoka"].min()), "do": int(c["epoka"].max()), "lr": float(c["lr"].iloc[0])}
        for f, c in h.groupby("faza", sort=False)
    ]
    granica = h.loc[h["faza"] == "glowica", "epoka"].max() + 0.5
    fig, osie = plt.subplots(1, 3, figsize=(13.5, 4.3), facecolor=POWIERZCHNIA)
    panele = [
        ("Strata (entropia krzyżowa)", [("strata_uczaca", "część ucząca"), ("strata_walidacji", "walidacja")]),
        ("Trafność (6 klas)", [("trafnosc_uczaca", "część ucząca"), ("trafnosc_walidacji", "walidacja")]),
        ("Macro-F1 walidacji (6 klas)", [("macro_f1_walidacji", "walidacja")]),
    ]
    for ax, (tytul, serie) in zip(osie, panele):
        ax.set_facecolor(POWIERZCHNIA)
        for kolumna, etykieta in serie:
            kolor = KOLOR_UCZACA if "uczaca" in kolumna else KOLOR_WALIDACJA
            ax.plot(h["epoka"], h[kolumna], color=kolor, linewidth=2, marker="o", markersize=4, label=etykieta)
            ostatnia = h.iloc[-1]
            koncowe = [h.iloc[-1][k] for k, _ in serie]
            przesuniecie = 0 if len(serie) == 1 else (7 if ostatnia[kolumna] == max(koncowe) else -7)
            ax.annotate(
                f"{ostatnia[kolumna]:.3f}".replace(".", ","),
                (ostatnia["epoka"], ostatnia[kolumna]),
                xytext=(6, przesuniecie),
                textcoords="offset points",
                va="center",
                fontsize=8.5,
                color=TEKST,
            )
        ax.axvline(granica, color=TEKST_WYCISZONY, linewidth=1, linestyle="--")
        ax.text(
            granica + 0.2,
            0.97,
            "cała sieć →",
            transform=ax.get_xaxis_transform(),
            fontsize=8.5,
            va="top",
            color=TEKST_WYCISZONY,
        )
        ax.text(
            granica - 0.2,
            0.97,
            "← głowica",
            transform=ax.get_xaxis_transform(),
            fontsize=8.5,
            va="top",
            ha="right",
            color=TEKST_WYCISZONY,
        )
        ax.set_title(tytul, fontsize=11, color=TEKST, loc="left")
        ax.set_xlabel("epoka", fontsize=9, color=TEKST_WYCISZONY)
        ax.set_xlim(0.5, h["epoka"].max() + 2.2)
        ax.set_xticks(range(1, int(h["epoka"].max()) + 1, 2))
        ax.grid(axis="y", color=OSIE, linewidth=0.6, alpha=0.6)
        for strona in ("top", "right"):
            ax.spines[strona].set_visible(False)
        for strona in ("left", "bottom"):
            ax.spines[strona].set_color(OSIE)
        ax.tick_params(colors=TEKST_WYCISZONY, labelsize=8.5)
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _p: f"{v:.2f}".replace(".", ",")))
    osie[0].legend(frameon=False, fontsize=9, loc="upper right", bbox_to_anchor=(1.0, 0.9))
    fig.suptitle(
        "Wady płytek v1 (EfficientNet-B0): krzywe uczenia, ziarno 0", fontsize=12.5, color=TEKST, x=0.01, ha="left"
    )
    fig.text(
        0.01,
        0.01,
        f"Część ucząca: {_l(opis['podzial']['uczaca'])} zdjęć treningu; strata i trafność to średnie z partii w trakcie"
        f" epoki. Walidacja: {_l(opis['podzial']['walidacja'])} zdjęć (warstwy klasa × linia), po epoce.\n"
        + "; ".join(
            f"epoki {f['od']}-{f['do']}: {'uczy się tylko głowica' if f['faza'] == 'glowica' else 'cała sieć'},"
            f" lr {_lr(f['lr'])}"
            for f in fazy
        )
        + ". Liczby: docs/c3_v1_transfer.md; kod: api/api/ai/wady_model/evals/c3_v1_transfer.py.",
        fontsize=8.5,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    format_pliku = sciezka.suffix.lstrip(".")
    metadane = {"Date": None} if format_pliku == "svg" else {"Software": None}
    fig.savefig(sciezka, format=format_pliku, facecolor=POWIERZCHNIA, metadata=metadane)
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------------
# Tabele i zapis
# --------------------------------------------------------------------------------------------------------------------


def _l(x, miejsca: int = 3) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (int, np.integer)):
        return f"{int(x):,}".replace(",", " ")
    return f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _lr(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def _trojka(wartosci) -> str:
    return "; ".join(_l(v) for v in wartosci)


def _proc(x: float) -> str:
    return "–" if np.isnan(x) else _l(100 * x, 1) + "%"


def tabela_md(df: pd.DataFrame) -> str:
    wiersze = ["| " + " | ".join(str(w) for w in r) + " |" for r in df.astype(object).to_numpy()]
    return "\n".join(["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns), *wiersze])


def _tabela_swiatla(wada_ok_wiersze: list[dict]) -> pd.DataFrame:
    wo = pd.DataFrame(wada_ok_wiersze)
    return pd.DataFrame(
        {
            "Światło": wo["swiatlo"],
            "Zdjęcia": wo["zdjecia"],
            "Trafność (6 klas)": [_proc(v) for v in wo["trafnosc_6_klas"]],
            "Trafność wada/ok": [_proc(v) for v in wo["trafnosc_wada_ok"]],
            "Wady uznane za wadę": [
                f"{a} z {b} ({_proc(a / b if b else np.nan)})"
                for a, b in zip(wo["wady_uznane_za_wade"], wo["zdjecia_wad"])
            ],
            "Ok uznane za wadę": [
                f"{a} z {b} ({_proc(a / b if b else np.nan)})"
                for a, b in zip(wo["ok_uznane_za_wade"], wo["zdjecia_ok"])
            ],
            "Wady krytyczne uznane za ok": [
                f"{a} z {b}" for a, b in zip(wo["krytyczne_uznane_za_ok"], wo["zdjecia_wad_krytycznych"])
            ],
        }
    )


def tabele(wyniki: dict, opis: dict, opis_ziarna: dict | None) -> dict[str, pd.DataFrame]:
    h = pd.DataFrame(opis["historia"])
    historia = pd.DataFrame(
        {
            "Epoka": h["epoka"],
            "Faza": h["faza"].map({"glowica": "głowica", "cala_siec": "cała sieć"}),
            "lr": [_lr(v) for v in h["lr"]],
            "Strata: ucząca": [_l(v) for v in h["strata_uczaca"]],
            "Strata: walidacja": [_l(v) for v in h["strata_walidacji"]],
            "Trafność: ucząca": [_l(v) for v in h["trafnosc_uczaca"]],
            "Trafność: walidacja": [_l(v) for v in h["trafnosc_walidacji"]],
            "Macro-F1: walidacja": [_l(v) for v in h["macro_f1_walidacji"]],
        }
    )
    m = wyniki["miary"]
    ogolne = pd.DataFrame(
        [
            {
                "Model": "Wady płytek v1, ziarno 0 (wersja)",
                "Zdjęcia": m["zdjecia"],
                "Trafność": _l(m["trafnosc"]),
                "Macro-F1": _l(m["macro_f1"]),
                "Trafność zrównoważona": _l(m["trafnosc_zrownowazona"]),
            },
            *(
                [
                    {
                        "Model": f"to samo, ziarno {ZIARNO_STABILNOSCI} (sprawdzian W4)",
                        "Zdjęcia": wyniki["miary_ziarno"]["zdjecia"],
                        "Trafność": _l(wyniki["miary_ziarno"]["trafnosc"]),
                        "Macro-F1": _l(wyniki["miary_ziarno"]["macro_f1"]),
                        "Trafność zrównoważona": _l(wyniki["miary_ziarno"]["trafnosc_zrownowazona"]),
                    }
                ]
                if wyniki.get("miary_ziarno")
                else []
            ),
            {
                "Model": f"linia bazowa: zawsze `{wyniki['sprawdziany']['W1']['najczestsza_klasa']}`",
                "Zdjęcia": m["zdjecia"],
                "Trafność": _l(wyniki["bazowa"]["trafnosc"]),
                "Macro-F1": _l(wyniki["sprawdziany"]["W1"]["macro_f1_bazowej"]),
                "Trafność zrównoważona": _l(wyniki["bazowa"]["trafnosc_zrownowazona"]),
            },
        ]
    )
    klasy = pd.DataFrame(
        {
            "Klasa": [k["klasa"] for k in m["klasy"]],
            "Zdjęcia": [k["zdjecia"] for k in m["klasy"]],
            "Precyzja": [_l(k["precyzja"]) for k in m["klasy"]],
            "Czułość": [_l(k["czulosc"]) for k in m["klasy"]],
            "F1": [_l(k["f1"]) for k in m["klasy"]],
        }
    )
    macierz = pd.DataFrame(m["macierz_pomylek"], columns=[f"→ {k}" for k in KLASY])
    macierz.insert(0, "Prawdziwa klasa", list(KLASY))
    swiatla = _tabela_swiatla(wyniki["wada_ok"])
    swiatla_ziarno = _tabela_swiatla(wyniki["wada_ok_ziarno"]) if wyniki.get("wada_ok_ziarno") else None
    w3 = pd.DataFrame(wyniki["w3_tabela"])
    partie = pd.DataFrame(
        {
            "Partia zdjęcia ma zdjęcie w części uczącej": [
                "tak" if v else "nie" for v in w3["partia_w_czesci_uczacej"]
            ],
            "Zdjęcia": w3["zdjecia"],
            "W tym wady": w3["zdjecia_wad"],
            "W tym linia 1": w3["zdjecia_linii_1"],
            "Trafne (6 klas)": w3["trafne"],
            "Trafność": [_proc(v) for v in w3["trafnosc"]],
        }
    )
    w3w = pd.DataFrame(wyniki["w3_warstwy"])
    partie_warstwy = pd.DataFrame(
        {
            "Światło": w3w["swiatlo"],
            "Klasa": w3w["rodzaj"],
            "Partia w części uczącej": ["tak" if v else "nie" for v in w3w["partia_w_czesci_uczacej"]],
            "Zdjęcia": w3w["zdjecia"],
            "Trafne (6 klas)": w3w["trafne"],
            "Trafność": [_proc(v) for v in w3w["trafnosc"]],
        }
    )
    w5 = wyniki["sprawdziany"]["W5"]
    swiatlo_przerobione = pd.DataFrame(
        [
            {
                "Zdjęcia walidacji": "wady z linii 1, przerobione na ciepłe światło",
                "Zdjęcia": w5["wady_linii_1_pod_cieplym"]["zdjecia"],
                "Uznane za wadę: przed": w5["wady_linii_1_pod_cieplym"]["wada_przed"],
                "Uznane za wadę: po": w5["wady_linii_1_pod_cieplym"]["wada_po"],
                "Zmiana decyzji": f"wada → ok: {w5['wady_linii_1_pod_cieplym']['zmiana_decyzji']}"
                f" ({_proc(w5['wady_linii_1_pod_cieplym']['odsetek_zmian'])})",
            },
            {
                "Zdjęcia walidacji": "ok z linii 2 i 3, przerobione na zimne światło",
                "Zdjęcia": w5["ok_linii_2_3_pod_zimnym"]["zdjecia"],
                "Uznane za wadę: przed": w5["ok_linii_2_3_pod_zimnym"]["wada_przed"],
                "Uznane za wadę: po": w5["ok_linii_2_3_pod_zimnym"]["wada_po"],
                "Zmiana decyzji": f"ok → wada: {w5['ok_linii_2_3_pod_zimnym']['zmiana_decyzji']}"
                f" ({_proc(w5['ok_linii_2_3_pod_zimnym']['odsetek_zmian'])})",
            },
        ]
    )
    podzial = pd.DataFrame(json.loads((KATALOG / "podzial_walidacji.json").read_text())["warstwy_liczby"])
    podzial = podzial.pivot_table(index="etykieta", columns="linia", values=["uczaca", "walidacja"]).reindex(KLASY)
    podzial.columns = [f"{'ucząca' if c == 'uczaca' else 'walidacja'}: linia {linia}" for c, linia in podzial.columns]
    podzial = podzial.astype(int).reset_index(names="Klasa")
    u = opis["uczenie"]
    ustawienia = pd.DataFrame(
        [
            ("Sieć i wagi startowe", f"{opis['architektura']}, {opis['wagi_startowe']}"),
            ("Klasy (wyjście)", ", ".join(opis["klasy"])),
            (
                "Wejście",
                f"{opis['wejscie']['rozmiar']} × {opis['wejscie']['rozmiar']} px, normalizacja ImageNet"
                f" (średnia {_trojka(opis['wejscie']['normalizacja']['srednia'])}, odchylenie"
                f" {_trojka(opis['wejscie']['normalizacja']['odchylenie'])}),"
                f" augmentacja: {opis['wejscie']['augmentacja']}",
            ),
            (
                "Podział",
                f"{opis['podzial']['plik']}: ucząca {_l(opis['podzial']['uczaca'])}, walidacja"
                f" {_l(opis['podzial']['walidacja'])}",
            ),
            *[
                (
                    f"Faza: {'sama głowica' if f['faza'] == 'glowica' else 'cała sieć'}",
                    f"{f['epoki']} epok, lr {_lr(f['lr'])}"
                    + (f", reszta sieci {f['reszta_sieci']}" if "reszta_sieci" in f else "")
                    + (f", harmonogram lr: {f['harmonogram_lr']}" if "harmonogram_lr" in f else ""),
                )
                for f in u["fazy"]
            ],
            (
                "Optymalizacja",
                f"{u['optymalizator']}, zanik wag {_l(u['zanik_wag'], 2)}, partia {u['rozmiar_partii']},"
                f" strata: {u['strata']}, ziarno {u['ziarno']}",
            ),
            ("Zapisany model", u["zapisany_model"]),
            ("Urządzenie i czas uczenia", f"{u['urzadzenie']}, {_l(u['sekundy'] / 60, 1)} min"),
            ("Biblioteki", ", ".join(f"{k} {v}" for k, v in opis["biblioteki"].items())),
        ],
        columns=["Ustawienie", "Wartość"],
    )
    return {
        "Ustawienia uczenia (artefakty.json)": ustawienia,
        "Podział treningu (część ucząca i walidacja w warstwach klasa × linia)": podzial,
        "Przebieg uczenia (ziarno 0)": historia,
        "Miary na walidacji": ogolne,
        "Klasy na walidacji (ziarno 0)": klasy,
        "Macierz pomyłek na walidacji (wiersz: prawdziwa klasa, kolumna: przewidziana)": macierz,
        "Wada czy ok według światła (W2)": swiatla,
        **(
            {f"Wada czy ok według światła, ziarno {ZIARNO_STABILNOSCI} (opis, bez progu)": swiatla_ziarno}
            if swiatla_ziarno is not None
            else {}
        ),
        "Trafność według partii (W3)": partie,
        "Trafność według partii w warstwach światło × wada/ok (wyjaśnienie W3, bez progu)": partie_warstwy,
        "Zdjęcia z przerobionym światłem (W5)": swiatlo_przerobione,
    }


def main() -> None:
    torch.manual_seed(0)
    cpu = torch.device("cpu")
    con = polacz()
    uczaca, walidacja = wczytaj_podzial(con)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in walidacja["sciezka"]]
    partie_uczace = set(uczaca["id_partii"])

    model = Model.wczytaj(urzadzenie=cpu)
    opis = json.loads((KATALOG_WERSJI / "artefakty.json").read_text(encoding="utf-8"))
    pred = tabela_predykcji(walidacja, przewiduj(model, obrazy), partie_uczace)

    katalog_ziarna = KATALOG_ARTEFAKTOW / f"ziarno_{ZIARNO_STABILNOSCI}"
    pred_ziarno, opis_ziarna = None, None
    if (katalog_ziarna / "model.safetensors").exists():
        model_ziarna = Model.wczytaj(katalog_ziarna, katalog_ziarna / "artefakty.json", urzadzenie=cpu)
        opis_ziarna = json.loads((katalog_ziarna / "artefakty.json").read_text(encoding="utf-8"))
        pred_ziarno = tabela_predykcji(walidacja, przewiduj(model_ziarna, obrazy), partie_uczace)

    najczestsza = uczaca["etykieta"].value_counts().idxmax()
    tabela_wo = wada_ok(pred)
    w3_tab, w3_warstwy, w3 = sprawdzian_w3(pred)
    sprawdziany = {"W1": sprawdzian_w1(pred, uczaca), **sprawdzian_w2(pred, uczaca, tabela_wo), "W3": w3}
    sprawdziany["W4"] = sprawdzian_w4(pred, pred_ziarno)
    sprawdziany["W5"] = sprawdzian_w5(model, walidacja, obrazy, pred)

    wyniki = {
        "wersja": opis["wersja"],
        "zbior_oceny": "walidacja: 15% treningu (evals/podzial_walidacji.json)",
        "miary": miary(pred),
        "miary_ziarno": miary(pred_ziarno) if pred_ziarno is not None else None,
        "bazowa": {
            "klasa": najczestsza,
            "trafnosc": float((pred["etykieta"] == najczestsza).mean()),
            "trafnosc_zrownowazona": float(balanced_accuracy_score(pred["etykieta"], [najczestsza] * len(pred))),
        },
        "wada_ok": json.loads(tabela_wo.to_json(orient="records", force_ascii=False)),
        "wada_ok_ziarno": (
            json.loads(wada_ok(pred_ziarno).to_json(orient="records", force_ascii=False))
            if pred_ziarno is not None
            else None
        ),
        "w3_tabela": json.loads(w3_tab.to_json(orient="records", force_ascii=False)),
        "w3_warstwy": json.loads(w3_warstwy.to_json(orient="records", force_ascii=False)),
        "sprawdziany": sprawdziany,
        "uczenie": {k: opis["uczenie"][k] for k in ("ziarno", "urzadzenie", "sekundy")},
        "uczenie_ziarno": (
            {k: opis_ziarna["uczenie"][k] for k in ("ziarno", "urzadzenie", "sekundy")} if opis_ziarna else None
        ),
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    pred.to_csv(SCIEZKA_PREDYKCJI, index=False)
    rysuj_krzywe(opis, SCIEZKA_WYKRESU)

    tekst = ["# Tabele raportu docs/c3_v1_transfer.md (generuje api/api/ai/wady_model/evals/c3_v1_transfer.py)", ""]
    for tytul, df in tabele(wyniki, opis, opis_ziarna).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(sprawdziany, ensure_ascii=False, indent=1), "```", ""]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    print("\n".join(tekst))
    print(f"\nWyniki: {SCIEZKA_WYNIKOW}\nPrzewidywania: {SCIEZKA_PREDYKCJI}\nKrzywe: {SCIEZKA_WYKRESU}")


if __name__ == "__main__":
    main()
