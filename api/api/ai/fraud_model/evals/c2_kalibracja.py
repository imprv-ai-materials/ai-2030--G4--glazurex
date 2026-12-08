"""Nadużycia v4, część 1: kalibracja wyniku `v3_lgbm_graf` wspólna czy osobna w każdym typie zdarzenia.

Uruchomienie z katalogu głównego (baza z tabelami `cechy_zdarzen` i `cechy_grafu`, artefakty `v3_lgbm_graf`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_kalibracja

Wynik: `wyniki_c2_kalibracja.json` i `tabele_c2_kalibracja.md` obok; raport `docs/c2_decyzja.md`.

Surowy wynik to prawdopodobieństwo z LightGBM zapisanego modelu `v3_lgbm_graf` przed kalibracją (`Model.wynik`).
Kalibrujemy go na okresie kalibracji wersji v3, 2025-07-01 – 2025-09-30 (czas lokalny), z etykietami znanymi
w dniu wdrożenia T = 2026-01-01 (`data_etykiety` < T), tak jak `v3_lgbm_graf`. Warianty: `ai/fraud_model/kalibracja.py`
(Platt i izotoniczna, wspólna i w typach). Q1 2026 z etykietami z eksportu służy tylko do oceny wybranego wariantu,
nie do wyboru.

Miary:
- **Brier**: średni kwadrat różnicy p − etykieta (0/1); im niższy, tym lepsze p. Na okresie kalibracji liczony poza
  próbą (OOF): dni okresu dzielimy losowo (ziarno 0) na 5 części, kalibrator uczy się na 4, p dostaje piąta.
- **Kolejność**: AUC (szansa, że losowe nadużycie ma wyższe p niż losowe uczciwe zdarzenie) i, względem surowego
  wyniku, odsetek par zdarzeń zamienionych miejscami oraz odsetek par, które kalibracja zrównała (remis), choć surowy
  wynik je rozróżniał (rozkład tau-b Kendalla).
- **Suma p / nadużycia** w typie: ile nadużyć model zapowiada wobec ilu jest z etykietą (1 = zgodnie).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem:
- K1. Platt w typach daje lepsze p niż wspólna Platt (obecna kalibracja `v3_lgbm_graf`). Sprawdzian: różnica Brier OOF
  (w typach − wspólna) na okresie kalibracji, 95% przedział z 1 000 losowań dni ze zwracaniem (ziarno 0). Próg:
  górna granica przedziału ≥ 0.
- K2. To samo dla izotonicznej w typach wobec wspólnej Platta. Próg jak w K1.
- K3. To samo dla izotonicznej wspólnej wobec wspólnej Platta. Próg jak w K1.
- K4. Kalibracja nie psuje kolejności. Sprawdzian: AUC OOF wariantu wobec AUC OOF wspólnej Platta. Próg: spadek
  o więcej niż 0,01 (osobny werdykt dla każdego wariantu).
- Reguła wyboru: najniższy Brier OOF wśród wariantów, dla których K1-K3 i K4 nie obaliły; gdy żadnego takiego nie
  ma, zostaje wspólna Platt (czyli `v3_lgbm_graf` bez zmian).
- K5. Wybór powtarza się na Q1 2026 (etykiety z eksportu; tylko ocena). Sprawdzian: różnica Brier każdego wariantu
  i wspólnej Platta (kalibratory dopasowane na całym okresie kalibracji), 95% przedział z losowań dni jak w K1.
  Próg: wybrany wariant gorszy od wspólnej Platta z przedziałem w całości powyżej 0, albo (gdy wybrano wspólną
  Platta) inny wariant lepszy z przedziałem w całości poniżej 0.
- K6. p wybranego wariantu to prawdopodobieństwo także w Q1 2026, w każdym typie (od tego zależą progi decyzji
  K / (L + K)). Sprawdzian: liczba nadużyć z etykietą w typie wobec sumy p ± 1,96 odchylenia (suma p(1 − p),
  rozkład Poissona-dwumianowy). Próg: liczba poza przedziałem w którymkolwiek typie.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau
from sklearn.metrics import roc_auc_score

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.base import TYPY_ZDARZEN
from api.ai.fraud_model.evals.c2_dane import tabela_md
from api.ai.fraud_model.evals.porownanie import zbior_oceny
from api.ai.fraud_model.kalibracja import OPISY, WARIANTY, Kalibracja
from api.ai.fraud_model.versions.v3_lgbm import model as v3

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_kalibracja.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_kalibracja.md"
OKRES_TESTU = ("2026-01-01", "2026-04-01")
CZESCI, ZIARNO, LOSOWANIA = 5, 0, 1_000
SPADEK_AUC = 0.01
BAZOWY = "platt_wspolna"


# ----------------------------------------------------------------------------- dane


def dane_okresu(con, od: str, do: str, etykiety_przed: str) -> pd.DataFrame:
    """Surowy wynik `v3_lgbm_graf`, typ, dzień i etykieta (sprzed `etykiety_przed`) każdego zdarzenia z [od, do)."""
    from api.ai.fraud_model.versions.v3_lgbm_graf import model as graf

    cechy = graf.Model.wczytaj_cechy(con, od, do)
    model = graf.Model.wczytaj()
    zbior = zbior_oceny(con, od, do, etykiety_przed=etykiety_przed).set_index("id_zdarzenia")
    df = pd.DataFrame(
        {
            "wynik": model.wynik(cechy),
            "p_v3_lgbm_graf": model.priorytet(cechy),
            "typ": cechy["typ_zdarzenia"].astype(str),
        }
    )
    df = df.join(zbior[["dzien", "z_etykieta", "wartosc"]], how="left")
    if df["dzien"].isna().any():
        raise ValueError("Cechy i ryzyko_zdarzenia nie zgadzają się: przelicz cechy_zdarzen.")
    df["y"] = df["z_etykieta"].astype(int)
    return df.drop(columns="z_etykieta")


# ----------------------------------------------------------------------------- miary


def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((np.asarray(p) - np.asarray(y)) ** 2))


def czesci_dni(dni: pd.Series, czesci: int = CZESCI, ziarno: int = ZIARNO) -> pd.Series:
    """Numer części (0..czesci-1) dla każdego zdarzenia: dni okresu losowo rozdzielone po równo."""
    unikalne = np.sort(dni.unique())
    kolejnosc = np.random.default_rng(ziarno).permutation(len(unikalne))
    numer = {d: int(i % czesci) for d, i in zip(unikalne[kolejnosc], range(len(unikalne)))}
    return dni.map(numer)


def p_poza_proba(df: pd.DataFrame, wariant: str) -> np.ndarray:
    """p z kalibratora uczonego na pozostałych częściach (OOF)."""
    czesc = czesci_dni(df["dzien"]).to_numpy()
    p = np.empty(len(df))
    for c in range(CZESCI):
        uczace, oceniane = czesc != c, czesc == c
        kal = Kalibracja(wariant).dopasuj(
            df["wynik"].to_numpy()[uczace], df["y"].to_numpy()[uczace], df["typ"].to_numpy()[uczace]
        )
        p[oceniane] = kal.p(df["wynik"].to_numpy()[oceniane], df["typ"].to_numpy()[oceniane])
    return p


def kolejnosc(wynik: np.ndarray, p: np.ndarray) -> dict:
    """Pary zamienione miejscami i pary zrównane przez kalibrację względem surowego wyniku (rozkład tau-b)."""
    n = len(wynik)
    n0 = n * (n - 1) / 2

    def pary_remisow(*kolumny) -> float:
        licz = pd.DataFrame({f"k{i}": k for i, k in enumerate(kolumny)}).value_counts().to_numpy(dtype=float)
        return float((licz * (licz - 1) / 2).sum())

    n1, n2, n3 = pary_remisow(wynik), pary_remisow(p), pary_remisow(wynik, p)
    tau = float(kendalltau(wynik, p).statistic)
    zgodne_minus = tau * np.sqrt((n0 - n1) * (n0 - n2))
    zgodne_plus = n0 - n1 - n2 + n3
    zamienione = max((zgodne_plus - zgodne_minus) / 2, 0.0)
    return {
        "tau_b": round(tau, 6),
        "pary": n0,
        "pary_zamienione": round(zamienione),
        "pary_zamienione_pct": round(100 * zamienione / n0, 4),
        "pary_zrownane": round(n2 - n3),
        "pary_zrownane_pct": round(100 * (n2 - n3) / n0, 4),
        "rozne_p": int(len(np.unique(p))),
        "rozne_wyniki": int(len(np.unique(wynik))),
    }


def suma_p_w_typach(df: pd.DataFrame, p: np.ndarray) -> dict:
    wynik = {}
    for t in TYPY_ZDARZEN:
        m = (df["typ"] == t).to_numpy()
        suma, odch = float(p[m].sum()), float(np.sqrt((p[m] * (1 - p[m])).sum()))
        naduzycia = int(df["y"].to_numpy()[m].sum())
        wynik[t] = {
            "zdarzenia": int(m.sum()),
            "naduzycia": naduzycia,
            "suma_p": round(suma, 2),
            "od": round(suma - 1.96 * odch, 2),
            "do": round(suma + 1.96 * odch, 2),
            "suma_p_do_naduzyc": round(suma / naduzycia, 3) if naduzycia else None,
            "brier": round(brier(p[m], df["y"].to_numpy()[m]), 7),
            "w_przedziale": bool(suma - 1.96 * odch <= naduzycia <= suma + 1.96 * odch),
        }
    return wynik


def miary_p(df: pd.DataFrame, p: np.ndarray) -> dict:
    return {
        "brier": round(brier(p, df["y"]), 8),
        "auc": round(float(roc_auc_score(df["y"], p)), 5),
        "suma_p": round(float(p.sum()), 2),
        "naduzycia": int(df["y"].sum()),
        "typy": suma_p_w_typach(df, p),
    }


def przedzial_roznicy(df: pd.DataFrame, p_a: np.ndarray, p_b: np.ndarray) -> dict:
    """Różnica Brier (a − b) i jej 95% przedział z losowań dni ze zwracaniem."""
    y = df["y"].to_numpy()
    dzienne = pd.DataFrame({"dzien": df["dzien"].to_numpy(), "a": (p_a - y) ** 2, "b": (p_b - y) ** 2, "n": 1})
    dzienne = dzienne.groupby("dzien")[["a", "b", "n"]].sum()
    rng = np.random.default_rng(ZIARNO)
    los = rng.integers(0, len(dzienne), size=(LOSOWANIA, len(dzienne)))
    a, b, n = (dzienne[k].to_numpy()[los].sum(axis=1) for k in ("a", "b", "n"))
    roznice = (a - b) / n
    return {
        "roznica": float((dzienne["a"].sum() - dzienne["b"].sum()) / dzienne["n"].sum()),
        "p2_5": float(np.percentile(roznice, 2.5)),
        "p97_5": float(np.percentile(roznice, 97.5)),
    }


# ----------------------------------------------------------------------------- ocena


def ocen(kal: pd.DataFrame, test: pd.DataFrame) -> dict:
    stala = float(kal["y"].mean())
    oof = {w: p_poza_proba(kal, w) for w in WARIANTY}
    pelne = {w: Kalibracja(w).dopasuj(kal["wynik"], kal["y"], kal["typ"]) for w in WARIANTY}
    p_test = {w: k.p(test["wynik"], test["typ"]) for w, k in pelne.items()}

    # Zgodność: wspólna Platt dopasowana tu na całym okresie to ta sama kalibracja co w artefaktach v3_lgbm_graf.
    zgodnosc = float(np.max(np.abs(p_test[BAZOWY] - test["p_v3_lgbm_graf"].to_numpy())))

    kalibracja = {
        "okres": {"od": v3.OKRES_KALIBRACJI[0], "do_wylacznie": v3.OKRES_KALIBRACJI[1], "etykiety_przed": v3.T},
        "zdarzenia": int(len(kal)),
        "naduzycia": int(kal["y"].sum()),
        "naduzycia_w_typach": {t: int(kal.loc[kal["typ"] == t, "y"].sum()) for t in TYPY_ZDARZEN},
        "zdarzenia_w_typach": {t: int((kal["typ"] == t).sum()) for t in TYPY_ZDARZEN},
        "brier_stalej": round(brier(np.full(len(kal), stala), kal["y"]), 8),
        "brier_bez_kalibracji": round(brier(kal["wynik"], kal["y"]), 8),
        "warianty": {w: miary_p(kal, oof[w]) for w in WARIANTY},
    }
    sprawdziany = {}
    for kod, w in (("K1", "platt_w_typach"), ("K2", "izotoniczna_w_typach"), ("K3", "izotoniczna_wspolna")):
        s = przedzial_roznicy(kal, oof[w], oof[BAZOWY])
        s.update({"wariant": w, "obalil": bool(s["p97_5"] >= 0)})
        sprawdziany[kod] = s
    auc_bazowe = kalibracja["warianty"][BAZOWY]["auc"]
    sprawdziany["K4"] = {
        w: {
            "auc": kalibracja["warianty"][w]["auc"],
            "auc_wspolnej_platta": auc_bazowe,
            "obalil": bool(auc_bazowe - kalibracja["warianty"][w]["auc"] > SPADEK_AUC),
        }
        for w in WARIANTY
        if w != BAZOWY
    }
    dopuszczone = [BAZOWY] + [
        sprawdziany[kod]["wariant"]
        for kod in ("K1", "K2", "K3")
        if not sprawdziany[kod]["obalil"] and not sprawdziany["K4"][sprawdziany[kod]["wariant"]]["obalil"]
    ]
    wybrany = min(dopuszczone, key=lambda w: kalibracja["warianty"][w]["brier"])

    stala_test = brier(np.full(len(test), stala), test["y"])
    q1 = {
        "okres": {"od": OKRES_TESTU[0], "do_wylacznie": OKRES_TESTU[1], "etykiety": "eksport 2026-09-30"},
        "zdarzenia": int(len(test)),
        "naduzycia": int(test["y"].sum()),
        "brier_stalej": round(stala_test, 8),
        "brier_bez_kalibracji": round(brier(test["wynik"], test["y"]), 8),
        "zgodnosc_z_v3_lgbm_graf_max_roznica_p": zgodnosc,
        "warianty": {
            w: {**miary_p(test, p_test[w]), "kolejnosc": kolejnosc(test["wynik"].to_numpy(), p_test[w])}
            for w in WARIANTY
        },
        "roznice_brier": {w: przedzial_roznicy(test, p_test[w], p_test[BAZOWY]) for w in WARIANTY if w != BAZOWY},
    }
    if wybrany == BAZOWY:
        lepsze = [w for w, r in q1["roznice_brier"].items() if r["p97_5"] < 0]
        k5 = {"wybrany": wybrany, "inne_lepsze_na_q1": lepsze, "obalil": bool(lepsze)}
    else:
        r = q1["roznice_brier"][wybrany]
        k5 = {"wybrany": wybrany, **r, "obalil": bool(r["p2_5"] > 0)}
    sprawdziany["K5"] = k5
    typy = q1["warianty"][wybrany]["typy"]
    sprawdziany["K6"] = {
        "wybrany": wybrany,
        "typy": {t: {k: typy[t][k] for k in ("naduzycia", "suma_p", "od", "do", "w_przedziale")} for t in TYPY_ZDARZEN},
        "obalil": bool(not all(typy[t]["w_przedziale"] for t in TYPY_ZDARZEN)),
    }
    for kod, s in sprawdziany.items():
        if kod == "K4":
            for v in s.values():
                v["werdykt"] = "obalił" if v["obalil"] else "nie obalił"
        else:
            s["werdykt"] = "obalił" if s["obalil"] else "nie obalił"
    return {
        "kalibracja": kalibracja,
        "q1": q1,
        "sprawdziany": sprawdziany,
        "wybor": {
            "regula": "najniższy Brier OOF wśród wariantów z nieobalonymi K1-K3 i K4; inaczej wspólna Platt",
            "dopuszczone": dopuszczone,
            "wybrany": wybrany,
        },
        "kalibratory": {w: k.opis() for w, k in pelne.items()},
    }


# ----------------------------------------------------------------------------- tabele


def _l(x: float, miejsca: int = 0) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def tabele(w: dict) -> str:
    k, q = w["kalibracja"], w["q1"]
    wiersze = []
    for nazwa, okres in (("okres kalibracji 2025-07 – 2025-09, poza próbą (OOF)", k), ("Q1 2026 (test)", q)):
        for war in WARIANTY:
            m = okres["warianty"][war]
            wiersze.append(
                {
                    "Zbiór": nazwa,
                    "Kalibracja": OPISY[war],
                    "Brier × 1000": _l(1000 * m["brier"], 4),
                    "AUC": _l(m["auc"], 4),
                    "Suma p / nadużycia": f"{_l(m['suma_p'], 1)} / {m['naduzycia']}",
                    **{f"Brier × 1000: {t}": _l(1000 * m["typy"][t]["brier"], 4) for t in TYPY_ZDARZEN},
                }
            )
    t1 = tabela_md(pd.DataFrame(wiersze))
    wiersze = []
    for nazwa, okres in (("kalibracja (OOF)", k), ("Q1 2026", q)):
        for war in WARIANTY:
            for t in TYPY_ZDARZEN:
                m = okres["warianty"][war]["typy"][t]
                wiersze.append(
                    {
                        "Zbiór": nazwa,
                        "Kalibracja": OPISY[war],
                        "Typ": t,
                        "Zdarzenia": _l(m["zdarzenia"]),
                        "Nadużycia": _l(m["naduzycia"]),
                        "Suma p": _l(m["suma_p"], 2),
                        "Przedział 95%": f"{_l(m['od'], 1)} – {_l(m['do'], 1)}",
                        "Suma p / nadużycia": _l(m["suma_p_do_naduzyc"], 3) if m["suma_p_do_naduzyc"] else "–",
                    }
                )
    t2 = tabela_md(pd.DataFrame(wiersze))
    t3 = tabela_md(
        pd.DataFrame(
            [
                {
                    "Kalibracja": OPISY[war],
                    "Tau-b Kendalla": _l(q["warianty"][war]["kolejnosc"]["tau_b"], 4),
                    "Pary zamienione miejscami": f"{_l(q['warianty'][war]['kolejnosc']['pary_zamienione_pct'], 4)}%",
                    "Pary zrównane (remis)": f"{_l(q['warianty'][war]['kolejnosc']['pary_zrownane_pct'], 4)}%",
                    "Różnych p": _l(q["warianty"][war]["kolejnosc"]["rozne_p"]),
                    "Różnych surowych wyników": _l(q["warianty"][war]["kolejnosc"]["rozne_wyniki"]),
                }
                for war in WARIANTY
            ]
        )
    )
    return (
        f"### Brier i AUC\n\nBrier stałej (odsetek nadużyć z okresu kalibracji) × 1000: kalibracja "
        f"{_l(1000 * k['brier_stalej'], 4)}, Q1 2026 {_l(1000 * q['brier_stalej'], 4)}; bez kalibracji: "
        f"{_l(1000 * k['brier_bez_kalibracji'], 4)} i {_l(1000 * q['brier_bez_kalibracji'], 4)}.\n\n{t1}\n"
        f"### Suma p wobec nadużyć w typach\n\n{t2}\n### Kolejność na Q1 2026 względem surowego wyniku\n\n{t3}"
    )


def na_json(obj) -> str:
    """JSON z liczbami numpy zamienionymi na zwykłe liczby Pythona."""
    return json.dumps(obj, ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))


def main() -> None:
    con = polacz()
    try:
        kal = dane_okresu(con, *v3.OKRES_KALIBRACJI, etykiety_przed=v3.T)
        test = dane_okresu(con, *OKRES_TESTU, etykiety_przed="2026-10-01")
    finally:
        con.close()
    wyniki = ocen(kal, test)
    SCIEZKA_WYNIKOW.write_text(na_json(wyniki) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
    print(na_json({"wybor": wyniki["wybor"], "sprawdziany": wyniki["sprawdziany"]}))
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
