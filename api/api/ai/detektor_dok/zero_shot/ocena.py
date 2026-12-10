"""Ocena zero-shot (docs/c4_zero_shot.md): odpowiedzi modelu wizyjno-językowego wobec `liczby_obiektow`.

Uruchomienie z katalogu głównego (bez zapytań do API; zapisane odpowiedzi z `wyniki/<WERSJA>/przebieg_*.jsonl`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zero_shot.liczenie_vlm --tylko-ocena

Wynik wersji to przebieg 1. Przebieg 2 (to samo polecenie, ten sam model) służy tylko do sprawdzianu S3. Przedziały
gęstości to kolumna `liczby_obiektow.gestosc` (≤ 5, 6-15, > 15 obiektów = palety + kartony; zgodność kolumny
z `obiektow` sprawdził W11 w docs/c4_dane.md). Błąd = liczba modelu − prawdziwa liczba; MAE = średni błąd
bezwzględny. Liczba obiektów modelu to jego palety + kartony.

Koszt liczy się z cen w `cennik.yaml` (USD za 1 mln tokenów, z adresem cennika i datą odczytu). Gdy cen nie ma,
koszt ma wartość „nie policzono”, a tokeny na klatkę zostają (one pochodzą z odpowiedzi API).

Sprawdziany: hipoteza, sprawdzian, próg obalenia (zapisane przed pierwszym przebiegiem).

- S1. Model liczy lepiej niż linia bazowa, która zna przedział gęstości klatki, a nie widzi obrazu: mediana liczby
  palet (kartonów) z pozostałych klatek tego samego przedziału (bez klatki ocenianej). Werdykt osobno dla palet
  i kartonów w każdym przedziale. Próg obalenia: MAE modelu ≥ MAE linii bazowej.
- S2. Odpowiedzi modelu rosną razem z prawdziwą liczbą (obiekty razem, palety, kartony osobno). Sprawdzian:
  współczynnik Spearmana ρ na 80 klatkach wobec 10 000 permutacji odpowiedzi (ziarno 2026), test jednostronny. Próg
  obalenia: p ≥ 0,01.
- S3. Wynik jest powtarzalny: przebieg 2 daje w każdym przedziale MAE obiektów bliskie przebiegowi 1. Próg obalenia:
  |MAE₁ − MAE₂| > max(0,25 obiektu; 25% MAE₁) w którymkolwiek przedziale.
- S4. Błąd bezwzględny rośnie z liczbą obiektów na klatce: ρ Spearmana (|błąd obiektów|, prawdziwa liczba
  obiektów) > 0, permutacje jak w S2, test jednostronny. Próg obalenia: p ≥ 0,01.
- S5. Model nie ma błędu systematycznego w przedziale (tyle samo klatek z nadwyżką co z niedoborem obiektów).
  Sprawdzian: dwustronny test znaków (klatki z błędem 0 pomijam). Próg obalenia: p < 0,01 (werdykt osobno w każdym
  przedziale).
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from scipy.stats import binomtest, spearmanr  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.ai.detektor_dok.zero_shot import liczenie_vlm as lv  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_CENNIKA = KATALOG / "cennik.yaml"
SCIEZKA_WYKRESU = KATALOG_GLOWNY / "docs" / "img" / "c4_zero_shot_blad.png"
GESTOSCI = ["<=5", "6-15", ">15"]
NAZWY_GESTOSCI = {"<=5": "≤ 5", "6-15": "6-15", ">15": "> 15", "razem": "razem"}
PERMUTACJE = 10_000
ZIARNO = 2026
PROG_P = 0.01
KLASY = ["palety", "kartony"]

ZAPYTANIE_PRAWDY = """
SELECT plik, palety, kartony, obiektow, gestosc
FROM liczby_obiektow
ORDER BY plik
"""

# Kolory z palety referencyjnej skilla dataviz (sloty 1-2 kategorii, tekst i siatka), tło białe raportu.
KOLOR_1, KOLOR_2 = "#2a78d6", "#eb6834"
TEKST, TEKST_2, SIATKA = "#0b0b0b", "#52514e", "#e4e3df"


# --------------------------------------------------------------------------------------------------------------------
# Dane
# --------------------------------------------------------------------------------------------------------------------


def prawda() -> pd.DataFrame:
    con = polacz()
    try:
        return con.execute(ZAPYTANIE_PRAWDY).df()
    finally:
        con.close()


def zestaw(prawdziwe: pd.DataFrame, odpowiedzi: list[dict]) -> pd.DataFrame:
    """Klatki z prawdziwymi liczbami i odpowiedzią modelu; błąd = model − prawda."""
    if not odpowiedzi:
        raise RuntimeError("Brak odpowiedzi modelu: najpierw uruchom liczenie_vlm bez --tylko-ocena.")
    odp = pd.DataFrame(odpowiedzi).rename(columns={"palety": "palety_vlm", "kartony": "kartony_vlm"})
    if odp["plik"].duplicated().any():
        raise RuntimeError("Ta sama klatka ma w przebiegu dwie odpowiedzi.")
    df = prawdziwe.merge(odp, on="plik", how="left", validate="one_to_one")
    df["obiekty_vlm"] = df["palety_vlm"] + df["kartony_vlm"]
    df["blad_palet"] = df["palety_vlm"] - df["palety"]
    df["blad_kartonow"] = df["kartony_vlm"] - df["kartony"]
    df["blad_obiektow"] = df["obiekty_vlm"] - df["obiektow"]
    return df


def linia_bazowa(df: pd.DataFrame) -> pd.DataFrame:
    """Mediana z pozostałych klatek tego samego przedziału gęstości (bez klatki ocenianej)."""
    wynik = df.copy()
    for kolumna in ["palety", "kartony", "obiektow"]:
        wartosci = []
        for i, r in df.iterrows():
            inne = df.loc[(df["gestosc"] == r["gestosc"]) & (df.index != i), kolumna]
            wartosci.append(float(inne.median()))
        wynik[f"{kolumna}_bazowa"] = wartosci
    return wynik


def _grupy(df: pd.DataFrame):
    for g in GESTOSCI:
        yield g, df[df["gestosc"] == g]
    yield "razem", df


# --------------------------------------------------------------------------------------------------------------------
# Miary
# --------------------------------------------------------------------------------------------------------------------


def miary(df: pd.DataFrame) -> pd.DataFrame:
    """MAE, błąd średni ze znakiem i trafienia w każdym przedziale gęstości (tylko klatki z odpowiedzią)."""
    wiersze = []
    for g, c in _grupy(df):
        z = c.dropna(subset=["palety_vlm"])
        wiersze.append(
            {
                "gestosc": g,
                "klatki": len(c),
                "z_odpowiedzia": len(z),
                "srednio_obiektow": z["obiektow"].mean(),
                "srednio_palet": z["palety"].mean(),
                "srednio_kartonow": z["kartony"].mean(),
                "mae_palety": z["blad_palet"].abs().mean(),
                "mae_kartony": z["blad_kartonow"].abs().mean(),
                "mae_obiekty": z["blad_obiektow"].abs().mean(),
                "mae_wzgledny_obiekty": z["blad_obiektow"].abs().sum() / z["obiektow"].sum(),
                "blad_sredni_palety": z["blad_palet"].mean(),
                "blad_sredni_kartony": z["blad_kartonow"].mean(),
                "blad_sredni_obiekty": z["blad_obiektow"].mean(),
                "trafione_dokladnie": int(((z["blad_palet"] == 0) & (z["blad_kartonow"] == 0)).sum()),
                "wiecej_palet_mniej_kartonow": int(((z["blad_palet"] > 0) & (z["blad_kartonow"] < 0)).sum()),
                "mae_bazowa_palety": (z["palety_bazowa"] - z["palety"]).abs().mean(),
                "mae_bazowa_kartony": (z["kartony_bazowa"] - z["kartony"]).abs().mean(),
                "mae_bazowa_obiekty": (z["obiektow_bazowa"] - z["obiektow"]).abs().mean(),
            }
        )
    return pd.DataFrame(wiersze)


def czasy_i_tokeny(df: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for g, c in _grupy(df):
        z = c.dropna(subset=["czas_s"])
        wiersze.append(
            {
                "gestosc": g,
                "klatki": len(z),
                "czas_mediana_s": z["czas_s"].median(),
                "czas_p90_s": z["czas_s"].quantile(0.9),
                "czas_max_s": z["czas_s"].max(),
                "czas_sredni_s": z["czas_s"].mean(),
                "tokeny_wejscia_srednio": z["tokeny_wejscia"].mean(),
                "tokeny_z_cache_srednio": z["tokeny_z_cache"].mean(),
                "tokeny_wyjscia_srednio": z["tokeny_wyjscia"].mean(),
                "tokeny_rozumowania_srednio": z["tokeny_rozumowania"].mean(),
                "proby_powtorzone": int((z["proby"] > 1).sum()),
            }
        )
    return pd.DataFrame(wiersze)


def wczytaj_cennik(sciezka: Path = SCIEZKA_CENNIKA) -> dict:
    return yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}


def koszt(df: pd.DataFrame, cennik: dict) -> dict:
    """Koszt z liczby tokenów i cen z cennika; bez cen: „nie policzono”."""
    ceny = [cennik.get(k) for k in ("cena_wejscia_za_mln", "cena_wejscia_z_cache_za_mln", "cena_wyjscia_za_mln")]
    tokeny = {
        "klatki": int(df["tokeny_wejscia"].notna().sum()),
        "tokeny_wejscia": int(df["tokeny_wejscia"].sum()),
        "tokeny_z_cache": int(df["tokeny_z_cache"].sum()),
        "tokeny_wyjscia": int(df["tokeny_wyjscia"].sum()),
        "tokeny_rozumowania": int(df["tokeny_rozumowania"].sum()),
    }
    if any(c is None for c in ceny) or cennik.get("model") != lv.MODEL:
        return {**tokeny, "policzono": False, "powod": "brak cen modelu w cennik.yaml (ceny null albo inny model)"}
    wejscie, cache, wyjscie = (float(c) for c in ceny)
    kwota = (
        (tokeny["tokeny_wejscia"] - tokeny["tokeny_z_cache"]) * wejscie
        + tokeny["tokeny_z_cache"] * cache
        + tokeny["tokeny_wyjscia"] * wyjscie
    ) / 1e6
    return {
        **tokeny,
        "policzono": True,
        "waluta": cennik.get("waluta"),
        "zrodlo": cennik.get("zrodlo"),
        "data_odczytu": cennik.get("data_odczytu"),
        "koszt_razem": kwota,
        "koszt_na_klatke": kwota / tokeny["klatki"],
        "koszt_na_1000_klatek": 1000 * kwota / tokeny["klatki"],
    }


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def spearman_permutacje(x, y, permutacje: int = PERMUTACJE, ziarno: int = ZIARNO) -> dict:
    """ρ Spearmana i jednostronne p (ρ dodatnie) z permutacji `y`; p = (1 + liczba ρ_perm ≥ ρ) / (1 + permutacje)."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if len(np.unique(x)) < 2 or len(np.unique(y)) < 2:
        # Stała kolumna: ρ nieokreślone, więc nie ma dowodu związku (p = 1, sprawdzian obala).
        return {"rho": float("nan"), "p": 1.0}
    rho = float(spearmanr(x, y).statistic)
    rng = np.random.default_rng(ziarno)
    rx = pd.Series(x).rank().to_numpy()
    ry = pd.Series(y).rank().to_numpy()
    wieksze = 0
    for _ in range(permutacje):
        if np.corrcoef(rx, rng.permutation(ry))[0, 1] >= rho - 1e-12:
            wieksze += 1
    return {"rho": rho, "p": (1 + wieksze) / (1 + permutacje)}


def sprawdzian_s1(m: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for r in m[m["gestosc"].isin(GESTOSCI)].itertuples():
        for klasa in KLASY:
            vlm, bazowa = getattr(r, f"mae_{klasa}"), getattr(r, f"mae_bazowa_{klasa}")
            wiersze.append(
                {"gestosc": r.gestosc, "klasa": klasa, "mae_vlm": vlm, "mae_bazowa": bazowa, "obalil": vlm >= bazowa}
            )
    return pd.DataFrame(wiersze)


def sprawdzian_s2(df: pd.DataFrame) -> pd.DataFrame:
    z = df.dropna(subset=["palety_vlm"])
    wiersze = []
    for nazwa, x, y in [
        ("obiekty", z["obiektow"], z["obiekty_vlm"]),
        ("palety", z["palety"], z["palety_vlm"]),
        ("kartony", z["kartony"], z["kartony_vlm"]),
    ]:
        wynik = spearman_permutacje(x, y)
        wiersze.append({"co": nazwa, **wynik, "obalil": wynik["p"] >= PROG_P})
    return pd.DataFrame(wiersze)


def sprawdzian_s3(m1: pd.DataFrame, m2: pd.DataFrame, df1: pd.DataFrame, df2: pd.DataFrame) -> pd.DataFrame:
    para = df1[["plik", "gestosc", "palety_vlm", "kartony_vlm"]].merge(
        df2[["plik", "palety_vlm", "kartony_vlm"]], on="plik", suffixes=("_1", "_2")
    )
    para = para.dropna()
    para["takie_same"] = (para["palety_vlm_1"] == para["palety_vlm_2"]) & (
        para["kartony_vlm_1"] == para["kartony_vlm_2"]
    )
    wiersze = []
    for g in GESTOSCI + ["razem"]:
        a = m1.set_index("gestosc").loc[g, "mae_obiekty"]
        b = m2.set_index("gestosc").loc[g, "mae_obiekty"]
        prog = max(0.25, 0.25 * a)
        p = para if g == "razem" else para[para["gestosc"] == g]
        wiersze.append(
            {
                "gestosc": g,
                "mae_1": a,
                "mae_2": b,
                "roznica": abs(a - b),
                "prog": prog,
                "klatki_w_obu": len(p),
                "takie_same_odpowiedzi": int(p["takie_same"].sum()),
                "obalil": bool(abs(a - b) > prog) if g != "razem" else None,
            }
        )
    return pd.DataFrame(wiersze)


def sprawdzian_s4(df: pd.DataFrame) -> dict:
    z = df.dropna(subset=["palety_vlm"])
    wynik = spearman_permutacje(z["obiektow"], z["blad_obiektow"].abs())
    return {**wynik, "obalil": wynik["p"] >= PROG_P}


def sprawdzian_s5(df: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for g, c in _grupy(df):
        z = c.dropna(subset=["palety_vlm"])
        nadwyzka = int((z["blad_obiektow"] > 0).sum())
        niedobor = int((z["blad_obiektow"] < 0).sum())
        n = nadwyzka + niedobor
        p = binomtest(nadwyzka, n, 0.5).pvalue if n else 1.0
        wiersze.append(
            {
                "gestosc": g,
                "nadwyzka": nadwyzka,
                "niedobor": niedobor,
                "bez_bledu": int((z["blad_obiektow"] == 0).sum()),
                "p": p,
                "obalil": bool(p < PROG_P) if g != "razem" else None,
            }
        )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Wykres
# --------------------------------------------------------------------------------------------------------------------


def _przesuniecie(n: int, ziarno: int) -> np.ndarray:
    """Małe przesunięcie w poziomie (± 0,18), żeby punkty o tej samej liczbie obiektów się nie zasłaniały."""
    return np.random.default_rng(ziarno).uniform(-0.18, 0.18, n)


def _granice_przedzialow(ax, y_tekst: float) -> None:
    for x in (5.5, 15.5):
        ax.axvline(x, color=TEKST_2, linewidth=1, linestyle=(0, (4, 3)), zorder=1)
    for x, etykieta in [(3, "≤ 5"), (10.5, "6-15"), (18.5, "> 15")]:
        ax.text(x, y_tekst, etykieta, ha="center", va="top", fontsize=9, color=TEKST_2)


def rysuj_wykres(df1: pd.DataFrame, df2: pd.DataFrame | None, m1: pd.DataFrame, sciezka: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.5, 5.0), dpi=130, sharex=True)
    z1 = df1.dropna(subset=["palety_vlm"])
    x1 = z1["obiektow"].to_numpy() + _przesuniecie(len(z1), 1)

    # Lewy: błąd liczby obiektów (palety + kartony) ze znakiem, oba przebiegi, średni błąd w przedziale.
    ax1.axhline(0, color=TEKST, linewidth=1, zorder=1)
    if df2 is not None:
        z2 = df2.dropna(subset=["palety_vlm"])
        x2 = z2["obiektow"].to_numpy() + _przesuniecie(len(z2), 2)
        ax1.scatter(
            x2, z2["blad_obiektow"], s=46, facecolors="none", edgecolors=KOLOR_2, linewidths=1.6, label="przebieg 2"
        )
    ax1.scatter(x1, z1["blad_obiektow"], s=46, color=KOLOR_1, edgecolors="white", linewidths=1.0, label="przebieg 1")
    zakresy = {"<=5": (0.5, 5.5), "6-15": (5.5, 15.5), ">15": (15.5, 20.5)}
    for r in m1[m1["gestosc"].isin(GESTOSCI)].itertuples():
        a, b = zakresy[r.gestosc]
        ax1.plot([a + 0.2, b - 0.2], [r.blad_sredni_obiekty] * 2, color=TEKST, linewidth=2, zorder=3)
    ax1.plot([], [], color=TEKST, linewidth=2, label="średni błąd w przedziale (przebieg 1)")
    ax1.set_title("Palety + kartony: błąd (model − prawda)", fontsize=11, color=TEKST, loc="left")
    ax1.set_ylabel("błąd liczby obiektów na klatce", color=TEKST_2)

    # Prawy: błąd bezwzględny osobno dla palet i kartonów (przebieg 1) i MAE w przedziale.
    ax2.scatter(
        x1, z1["blad_palet"].abs(), s=46, marker="o", color=KOLOR_1, edgecolors="white", linewidths=1.0, label="palety"
    )
    ax2.scatter(
        x1,
        z1["blad_kartonow"].abs(),
        s=46,
        marker="s",
        color=KOLOR_2,
        edgecolors="white",
        linewidths=1.0,
        label="kartony",
    )
    for r in m1[m1["gestosc"].isin(GESTOSCI)].itertuples():
        a, b = zakresy[r.gestosc]
        ax2.plot([a + 0.2, b - 0.2], [r.mae_palety] * 2, color=KOLOR_1, linewidth=2)
        ax2.plot([a + 0.2, b - 0.2], [r.mae_kartony] * 2, color=KOLOR_2, linewidth=2, linestyle=(0, (5, 2)))
    ax2.plot([], [], color=TEKST_2, linewidth=2, label="MAE w przedziale (linia w kolorze klasy)")
    ax2.set_title("Błąd bezwzględny osobno: palety i kartony (przebieg 1)", fontsize=11, color=TEKST, loc="left")
    ax2.set_ylabel("|błąd| na klatce", color=TEKST_2)

    for ax in (ax1, ax2):
        ax.set_xlabel("prawdziwa liczba obiektów na klatce (palety + kartony, liczby_obiektow)", color=TEKST_2)
        ax.grid(True, color=SIATKA, linewidth=0.8)
        ax.set_axisbelow(True)
        for brzeg in ("top", "right"):
            ax.spines[brzeg].set_visible(False)
        ax.tick_params(colors=TEKST_2)
        ax.set_xlim(0, 21)
        ax.set_xticks(range(0, 22, 2))
        gora = ax.get_ylim()[1]
        _granice_przedzialow(ax, gora)
        uchwyty, etykiety = ax.get_legend_handles_labels()
        kolejnosc = sorted(range(len(etykiety)), key=lambda i: (etykiety[i] != "przebieg 1", i))
        ax.legend(
            [uchwyty[i] for i in kolejnosc],
            [etykiety[i] for i in kolejnosc],
            fontsize=8.5,
            frameon=False,
            loc="upper left",
            bbox_to_anchor=(0, -0.16),
            ncol=2,
        )
    fig.suptitle(
        f"Zero-shot {lv.MODEL}: błąd liczenia na 80 klatkach klatki_v1 w funkcji liczby obiektów",
        fontsize=12,
        color=TEKST,
    )
    fig.text(
        0.01,
        0.005,
        "Punkty przesunięte w poziomie o najwyżej 0,18, żeby się nie zasłaniały. Przerywane pionowe linie: granice"
        " przedziałów gęstości. Kod: api/api/ai/detektor_dok/zero_shot/ocena.py.",
        fontsize=8,
        color=TEKST_2,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.96))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="png", metadata={"Software": None})
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _liczba(x, miejsca: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (bool, np.bool_)):
        return "tak" if x else "nie"
    if isinstance(x, (int, np.integer)) or miejsca == 0:
        return f"{int(round(float(x))):,}".replace(",", " ")
    tekst = f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return tekst.replace("-", "−") if tekst.startswith("-") else tekst


def _ze_znakiem(x, miejsca: int = 2) -> str:
    return ("+" if x > 0 else "") + _liczba(x, miejsca)


def _proc(x: float, miejsca: int = 1) -> str:
    return _liczba(100 * x, miejsca) + "%"


def _p(p: float) -> str:
    return "< 0,001" if p < 0.001 else _liczba(p, 3)


def _werdykt(obalil) -> str:
    return "–" if obalil is None else ("obalił" if obalil else "nie obalił")


def tabela_md(df: pd.DataFrame) -> str:
    naglowek = "| " + " | ".join(str(k) for k in df.columns) + " |"
    linia = "|" + "---|" * len(df.columns)
    wiersze = ["| " + " | ".join(w if isinstance(w, str) else _liczba(w) for w in r) + " |" for r in df.to_numpy()]
    return "\n".join([naglowek, linia, *wiersze])


def tabela_mae(m: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": m["gestosc"].map(NAZWY_GESTOSCI),
            "Klatki": m["klatki"],
            "Z odpowiedzią": m["z_odpowiedzia"],
            "Prawdziwe obiekty: średnio": [_liczba(x, 1) for x in m["srednio_obiektow"]],
            "MAE palety": [_liczba(x, 2) for x in m["mae_palety"]],
            "MAE kartony": [_liczba(x, 2) for x in m["mae_kartony"]],
            "MAE obiekty (palety + kartony)": [_liczba(x, 2) for x in m["mae_obiekty"]],
            "Błąd bezwzględny / prawdziwe obiekty": [_proc(x) for x in m["mae_wzgledny_obiekty"]],
            "Klatki trafione dokładnie": [f"{t} z {n}" for t, n in zip(m["trafione_dokladnie"], m["z_odpowiedzia"])],
        }
    )


def tabela_znak(m: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": m["gestosc"].map(NAZWY_GESTOSCI),
            "Prawdziwe palety: średnio": [_liczba(x, 1) for x in m["srednio_palet"]],
            "Prawdziwe kartony: średnio": [_liczba(x, 1) for x in m["srednio_kartonow"]],
            "Średni błąd palety": [_ze_znakiem(x) for x in m["blad_sredni_palety"]],
            "Średni błąd kartony": [_ze_znakiem(x) for x in m["blad_sredni_kartony"]],
            "Średni błąd obiekty": [_ze_znakiem(x) for x in m["blad_sredni_obiekty"]],
            "Klatki: model ma więcej palet i mniej kartonów niż prawda": [
                f"{w} z {n}" for w, n in zip(m["wiecej_palet_mniej_kartonow"], m["z_odpowiedzia"])
            ],
        }
    )


def tabela_bazowa(m: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": m["gestosc"].map(NAZWY_GESTOSCI),
            "MAE palety: model": [_liczba(x, 2) for x in m["mae_palety"]],
            "MAE palety: linia bazowa": [_liczba(x, 2) for x in m["mae_bazowa_palety"]],
            "MAE kartony: model": [_liczba(x, 2) for x in m["mae_kartony"]],
            "MAE kartony: linia bazowa": [_liczba(x, 2) for x in m["mae_bazowa_kartony"]],
            "MAE obiekty: model": [_liczba(x, 2) for x in m["mae_obiekty"]],
            "MAE obiekty: linia bazowa": [_liczba(x, 2) for x in m["mae_bazowa_obiekty"]],
        }
    )


def tabela_czasu(t: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": t["gestosc"].map(NAZWY_GESTOSCI),
            "Klatki": t["klatki"],
            "Czas (s): mediana": [_liczba(x, 1) for x in t["czas_mediana_s"]],
            "Czas (s): 90. percentyl": [_liczba(x, 1) for x in t["czas_p90_s"]],
            "Czas (s): max": [_liczba(x, 1) for x in t["czas_max_s"]],
            "Czas (s): średnio": [_liczba(x, 1) for x in t["czas_sredni_s"]],
            "Tokeny wejścia: średnio": [_liczba(x) for x in t["tokeny_wejscia_srednio"]],
            "w tym z cache": [_liczba(x) for x in t["tokeny_z_cache_srednio"]],
            "Tokeny wyjścia: średnio": [_liczba(x) for x in t["tokeny_wyjscia_srednio"]],
            "w tym rozumowanie": [_liczba(x) for x in t["tokeny_rozumowania_srednio"]],
            "Zapytania ponowione": t["proby_powtorzone"],
        }
    )


def tabela_kosztu(k: dict) -> pd.DataFrame:
    wiersze = [
        ("Klatki", _liczba(k["klatki"])),
        ("Tokeny wejścia razem (w tym z cache)", f"{_liczba(k['tokeny_wejscia'])} ({_liczba(k['tokeny_z_cache'])})"),
        (
            "Tokeny wyjścia razem (w tym rozumowanie)",
            f"{_liczba(k['tokeny_wyjscia'])} ({_liczba(k['tokeny_rozumowania'])})",
        ),
    ]
    if k["policzono"]:
        waluta = k["waluta"]
        wiersze += [
            (f"Koszt 80 klatek ({waluta})", _liczba(k["koszt_razem"], 4)),
            (f"Koszt na klatkę ({waluta})", _liczba(k["koszt_na_klatke"], 5)),
            (f"Koszt na 1 000 klatek ({waluta})", _liczba(k["koszt_na_1000_klatek"], 2)),
            ("Cennik", f"{k['zrodlo']}, odczyt {k['data_odczytu']}"),
        ]
    else:
        wiersze += [("Koszt", f"nie policzono: {k['powod']}")]
    return pd.DataFrame(wiersze, columns=["Pozycja", "Wartość"])


def tabela_s1(s1: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": s1["gestosc"].map(NAZWY_GESTOSCI),
            "Klasa": s1["klasa"],
            "MAE modelu": [_liczba(x, 2) for x in s1["mae_vlm"]],
            "MAE linii bazowej": [_liczba(x, 2) for x in s1["mae_bazowa"]],
            "Werdykt": [_werdykt(o) for o in s1["obalil"]],
        }
    )


def tabela_s2(s2: pd.DataFrame, s4: dict) -> pd.DataFrame:
    wiersze = [
        (f"S2: odpowiedź modelu a prawda ({r.co})", _liczba(r.rho, 3), _p(r.p), _werdykt(r.obalil))
        for r in s2.itertuples()
    ]
    wiersze.append(
        ("S4: |błąd obiektów| a prawdziwa liczba obiektów", _liczba(s4["rho"], 3), _p(s4["p"]), _werdykt(s4["obalil"]))
    )
    return pd.DataFrame(wiersze, columns=["Sprawdzian", "ρ Spearmana", "p (permutacje)", "Werdykt"])


def tabela_s3(s3: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": s3["gestosc"].map(NAZWY_GESTOSCI),
            "MAE obiekty: przebieg 1": [_liczba(x, 2) for x in s3["mae_1"]],
            "MAE obiekty: przebieg 2": [_liczba(x, 2) for x in s3["mae_2"]],
            "Różnica": [_liczba(x, 2) for x in s3["roznica"]],
            "Próg": [_liczba(x, 2) for x in s3["prog"]],
            "Te same palety i kartony w obu przebiegach": [
                f"{t} z {n}" for t, n in zip(s3["takie_same_odpowiedzi"], s3["klatki_w_obu"])
            ],
            "Werdykt": [_werdykt(o) for o in s3["obalil"]],
        }
    )


def tabela_s5(s5: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Gęstość (obiekty)": s5["gestosc"].map(NAZWY_GESTOSCI),
            "Klatki z nadwyżką": s5["nadwyzka"],
            "Klatki z niedoborem": s5["niedobor"],
            "Klatki bez błędu": s5["bez_bledu"],
            "p (test znaków)": [_p(p) for p in s5["p"]],
            "Werdykt": [_werdykt(o) for o in s5["obalil"]],
        }
    )


def tabela_najwiekszych(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    z = df.dropna(subset=["palety_vlm"]).copy()
    z["_klucz"] = z["blad_palet"].abs() + z["blad_kartonow"].abs()
    z = z.sort_values(["_klucz", "plik"], ascending=[False, True]).head(n)
    return pd.DataFrame(
        {
            "Klatka": z["plik"].str.removesuffix(".jpg"),
            "Gęstość": z["gestosc"].map(NAZWY_GESTOSCI),
            "Palety: prawda / model": [f"{int(a)} / {int(b)}" for a, b in zip(z["palety"], z["palety_vlm"])],
            "Kartony: prawda / model": [f"{int(a)} / {int(b)}" for a, b in zip(z["kartony"], z["kartony_vlm"])],
            "|błąd palet| + |błąd kartonów|": z["_klucz"].astype(int),
        }
    )


# --------------------------------------------------------------------------------------------------------------------
# Zapis
# --------------------------------------------------------------------------------------------------------------------


def _na_json(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False))


def main(katalog: Path = lv.KATALOG_WYNIKOW) -> None:
    prawdziwe = prawda()
    df1 = linia_bazowa(zestaw(prawdziwe, lv.wczytaj_przebieg(1, katalog)))
    odp2 = lv.wczytaj_przebieg(2, katalog)
    df2 = linia_bazowa(zestaw(prawdziwe, odp2)) if odp2 else None
    m1 = miary(df1)
    m2 = miary(df2) if df2 is not None else None
    t1 = czasy_i_tokeny(df1)
    t2 = czasy_i_tokeny(df2) if df2 is not None else None
    k1 = koszt(df1, wczytaj_cennik())
    k_oba = koszt(pd.concat([df1, df2]) if df2 is not None else df1, wczytaj_cennik())
    s1 = sprawdzian_s1(m1)
    s2 = sprawdzian_s2(df1)
    s3 = sprawdzian_s3(m1, m2, df1, df2) if df2 is not None else None
    s4 = sprawdzian_s4(df1)
    s5 = sprawdzian_s5(df1)
    rysuj_wykres(df1, df2, m1, SCIEZKA_WYKRESU)

    konf = json.loads((katalog / "konfiguracja.json").read_text(encoding="utf-8"))
    modele = sorted(set(df1["model"].dropna()) | (set(df2["model"].dropna()) if df2 is not None else set()))
    tabele = {
        "Tabela 2. MAE w przedziałach gęstości (przebieg 1)": tabela_mae(m1),
        "Tabela 3. Średni błąd ze znakiem (przebieg 1; minus = model liczy za mało)": tabela_znak(m1),
        "Tabela 4. Model a linia bazowa: mediana przedziału bez oglądania obrazu (sprawdzian S1)": tabela_bazowa(m1),
        "Tabela 5. Czas i tokeny na klatkę (przebieg 1)": tabela_czasu(t1),
        "Tabela 6. Koszt (przebieg 1)": tabela_kosztu(k1),
        "Tabela 7. Sprawdzian S1: model a linia bazowa": tabela_s1(s1),
        "Tabela 8. Sprawdziany S2 i S4: ρ Spearmana": tabela_s2(s2, s4),
        "Tabela 10. Sprawdzian S5: nadwyżka i niedobór obiektów (przebieg 1)": tabela_s5(s5),
        "Tabela 11. Klatki z największym błędem (przebieg 1)": tabela_najwiekszych(df1),
    }
    if s3 is not None:
        tabele["Tabela 9. Sprawdzian S3: powtarzalność (przebieg 2 wobec 1)"] = tabela_s3(s3)
        tabele["Tabela 5b. Czas i tokeny na klatkę (przebieg 2)"] = tabela_czasu(t2)
    werdykty = {
        "S1": {f"{r.gestosc} {r.klasa}": _werdykt(r.obalil) for r in s1.itertuples()},
        "S2": {r.co: {"rho": r.rho, "p": r.p, "werdykt": _werdykt(r.obalil)} for r in s2.itertuples()},
        "S3": None if s3 is None else {r.gestosc: _werdykt(r.obalil) for r in s3.itertuples() if r.gestosc != "razem"},
        "S4": {**s4, "werdykt": _werdykt(s4["obalil"])},
        "S5": {r.gestosc: {"p": r.p, "werdykt": _werdykt(r.obalil)} for r in s5.itertuples() if r.gestosc != "razem"},
    }
    wyniki = {
        "konfiguracja": konf,
        "modele_w_odpowiedziach": modele,
        "zapytanie_prawdy": ZAPYTANIE_PRAWDY.strip(),
        "miary_przebieg_1": _na_json(m1),
        "miary_przebieg_2": None if m2 is None else _na_json(m2),
        "czasy_przebieg_1": _na_json(t1),
        "czasy_przebieg_2": None if t2 is None else _na_json(t2),
        "koszt_przebieg_1": k1,
        "koszt_oba_przebiegi": k_oba,
        "s1": _na_json(s1),
        "s2": _na_json(s2),
        "s3": None if s3 is None else _na_json(s3),
        "s4": s4,
        "s5": _na_json(s5),
        "klatki_przebieg_1": _na_json(df1.drop(columns=["id_odpowiedzi"], errors="ignore")),
        "sprawdziany": werdykty,
    }
    (katalog / "ocena.json").write_text(
        json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8"
    )
    tekst = [f"# Tabele raportu docs/c4_zero_shot.md ({konf['wersja']})", "", "Wygenerowane przez `ocena.py`.", ""]
    for tytul in sorted(tabele, key=lambda t: float(t.split()[1].rstrip(".").replace("b", ".5"))):
        tekst += [f"### {tytul}", "", tabela_md(tabele[tytul]), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(werdykty, ensure_ascii=False, indent=1), "```", ""]
    (katalog / "tabele.md").write_text("\n".join(tekst), encoding="utf-8")
    print(json.dumps(werdykty, ensure_ascii=False))


if __name__ == "__main__":
    main()
