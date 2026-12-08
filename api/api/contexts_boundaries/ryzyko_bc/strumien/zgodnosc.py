"""Zgodność cech liczonych online (Redis, `konsument.py`) z tabelami `cechy_zdarzen` i `cechy_grafu`.

Uruchomienie z katalogu głównego po odtworzeniu Q1 2026 (`odtworzenie.py`; Redis z cechami musi działać):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.zgodnosc

Wynik: `wyniki_zgodnosci.json` i `tabele_zgodnosci.md` obok; raport `docs/c2_strumien.md`.

Porównujemy każdą kolumnę `cechy_zdarzen` poza `id_zdarzenia` (`czas_lokalny` osobno, z mikrosekundami): liczby
całkowite, teksty i wartości logiczne muszą być równe, liczby z ułamkiem równe z tolerancją względną 10⁻⁹ (mediana
w DuckDB i w Pythonie może się różnić na ostatnim bicie), puste z pustymi.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym odtworzeniem:
- S1. Cechy online 20 losowych zdarzeń Q1 2026 (ziarno 0, losowanie z `cechy_zdarzen`) są takie same jak
  w `cechy_zdarzen`. Próg: choć jedna różna wartość albo chwila.
- S2. To samo dla wszystkich zdarzeń Q1 2026. Próg: choć jedna różna wartość albo chwila.
- S3. Kontrola negatywna (test `api/tests/test_strumien.py::test_bez_rozruchu_porownanie_wykrywa_roznice`): bez
  rozruchu porównanie wykrywa różnice w historii konta. Próg: test przechodzi bez różnic.
- S4. Cechy grafu z migawki co 15 minut zgadzają się z `cechy_grafu` co do wartości w co najmniej 90% zdarzeń Q1 2026,
  osobno dla każdej z 8 cech. Próg: którakolwiek cecha poniżej 90%.
- S5. Migawka grafu co 15 minut nie psuje wykrywania: aktywny model (`v3_lgbm_graf`) na cechach online łapie w top 100
  dziennie (miara `ai/fraud_model/evals/porownanie.py`) tyle samo nadużyć co na cechach z tabel, z różnicą mniejszą niż
  5. Próg: różnica 5 albo więcej.
- S6. Konsument przelicza `data_czas_utc` na czas lokalny tak jak DuckDB. Próg: choć jedno zdarzenie z inną chwilą.
- S7. Każde zdarzenie Q1 2026 ma cechy w Redis. Próg: choć jednego brakuje.
"""

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.adapters.strumien import redis_cechy as magazyn
from api.ai.fraud_model.cechy.zapis import KOLUMNY
from api.ai.fraud_model.graf.budowa import CECHY as CECHY_GRAFU
from api.contexts_boundaries.ryzyko_bc.strumien.konsument import STATYSTYKI, odczytaj_cechy
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import DO_Q1, OD_Q1, US, us, us_serii

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_zgodnosci.json"
SCIEZKA_TABEL = KATALOG / "tabele_zgodnosci.md"
CECHY_POROWNYWANE = tuple(k for k in KOLUMNY if k not in ("id_zdarzenia", "czas_lokalny"))
ZIARNO, LOSOWE = 0, 20
PROG_GRAFU = 0.90
PROG_MODELU = 5
TOLERANCJA = 1e-9


def _pusta(x) -> bool:
    return x is None or (isinstance(x, float) and math.isnan(x)) or x is pd.NA


def rozne(online, offline) -> bool:
    """Czy dwie wartości cechy się różnią (puste równe pustym, liczby z ułamkiem z tolerancją względną)."""
    if _pusta(online) or _pusta(offline):
        return not (_pusta(online) and _pusta(offline))
    if isinstance(online, str) or isinstance(offline, str):
        return online != offline
    if isinstance(online, (bool, np.bool_)) or isinstance(offline, (bool, np.bool_)):
        return bool(online) != bool(offline)
    return not math.isclose(float(online), float(offline), rel_tol=TOLERANCJA, abs_tol=1e-12)


def _python(x):
    if _pusta(x):
        return None
    return x.item() if hasattr(x, "item") else x


def cechy_z_tabel(con) -> pd.DataFrame:
    """`cechy_zdarzen` i `cechy_grafu` zdarzeń Q1 2026 (czas lokalny), z czasem w mikrosekundach."""
    df = con.execute(
        "SELECT c.*, " + ", ".join(f"g.{k}" for k in CECHY_GRAFU) + " FROM cechy_zdarzen c "
        "JOIN cechy_grafu g USING (id_zdarzenia) "
        "WHERE c.czas_lokalny >= $od::TIMESTAMP AND c.czas_lokalny < $do::TIMESTAMP ORDER BY c.id_zdarzenia",
        {"od": OD_Q1, "do": DO_Q1},
    ).df()
    df["czas_us"] = us_serii(df["czas_lokalny"])
    return df.set_index("id_zdarzenia")


def porownaj(online: dict[str, dict], offline: pd.DataFrame, cechy: tuple[str, ...]) -> pd.DataFrame:
    """Dla każdego zdarzenia i cechy: czy wartości się różnią (DataFrame bool, indeks id_zdarzenia)."""
    wiersze = {}
    for i, c in online.items():
        o = offline.loc[i]
        wiersze[i] = {k: rozne(c[k], _python(o[k])) for k in cechy}
    return pd.DataFrame.from_dict(wiersze, orient="index")


def ocena_modelu(con, online: dict[str, dict], offline: pd.DataFrame) -> dict:
    """S5: top 100 dziennie aktywnego modelu na cechach online i na cechach z tabel (ten sam zapisany model)."""
    from api.ai.fraud_model.aktywny import aktywna_wersja, modul_wersji
    from api.ai.fraud_model.evals.porownanie import grupy_wyboru, miary, zbior_oceny

    wersja = aktywna_wersja()
    modul = modul_wersji(wersja)
    model = modul.Model.wczytaj()
    kolumny = list(model.LICZBOWE) + list(model.KATEGORIE)
    df_online = pd.DataFrame.from_dict({i: {k: c[k] for k in kolumny} for i, c in online.items()}, orient="index")
    df_online.index.name = "id_zdarzenia"
    for k in model.KATEGORIE:
        df_online[k] = df_online[k].astype(object)
    zbior = zbior_oceny(con, OD_Q1, DO_Q1)
    wynik = {"wersja": wersja}
    for nazwa, cechy in (("online", df_online), ("tabele", offline[kolumny])):
        p = model.priorytet(cechy.loc[sorted(cechy.index)])
        ranking = pd.DataFrame({"id_zdarzenia": p.index, "priorytet": p.to_numpy(), "blokada": False})
        wynik[nazwa] = miary(grupy_wyboru(zbior, ranking))
    wynik["roznica_zlapanych"] = round(wynik["online"]["zlapane"] - wynik["tabele"]["zlapane"], 2)
    wynik["roznica_wartosci_pln"] = round(
        wynik["online"]["zlapana_wartosc_pln"] - wynik["tabele"]["zlapana_wartosc_pln"], 2
    )
    return wynik


def ocen() -> dict:
    con = polacz()
    r = magazyn.polacz()
    try:
        offline = cechy_z_tabel(con)
        ids = list(offline.index)
        online = odczytaj_cechy(r, ids)
        brak = [i for i, c in online.items() if "_czas" not in c]
        obecne = {i: c for i, c in online.items() if "_czas" in c}
        roznice = porownaj(obecne, offline, CECHY_POROWNYWANE)
        rozne_czasy = [i for i, c in obecne.items() if c["_czas"] != offline.at[i, "czas_us"]]
        losowe = sorted(np.random.default_rng(ZIARNO).choice(np.array(ids), size=LOSOWE, replace=False).tolist())
        graf = porownaj(obecne, offline, CECHY_GRAFU)
        model = ocena_modelu(con, obecne, offline)
    finally:
        con.close()

    statystyki = json.loads(r.get(STATYSTYKI) or "{}")
    statystyki_grafu = json.loads(r.get("ryzyko:graf:statystyki") or "{}")
    przetworzono = [c["_przetworzono"] for c in obecne.values()]

    def wiersz_losowy(i: str) -> dict:
        c, o = obecne.get(i), offline.loc[i]
        return {
            "id_zdarzenia": i,
            "typ": o["typ_zdarzenia"],
            "rodzaj": o["rodzaj_zdarzenia"],
            "czas_lokalny": str(o["czas_lokalny"]),
            "czas_zgodny": c is not None and c["_czas"] == o["czas_us"],
            "cechy": len(CECHY_POROWNYWANE),
            "rozne": [k for k in CECHY_POROWNYWANE if roznice.at[i, k]] if c else ["brak cech"],
            "niepuste": sum(1 for k in CECHY_POROWNYWANE if not _pusta(_python(o[k]))),
            "przyklad": {
                k: {"online": c[k] if c else None, "tabela": _python(o[k])}
                for k in ("wczesniejsze_zdarzenia_konta", "wiek_konta_dni", "kwota_do_mediany_konta")
            },
            "rozne_cechy_grafu": [k for k in CECHY_GRAFU if graf.at[i, k]] if c else [],
        }

    tabela_losowych = [wiersz_losowy(i) for i in losowe]
    zgodnosc_grafu = {k: round(float(1 - graf[k].mean()), 4) for k in CECHY_GRAFU}
    pokrycie = {
        k: {
            "niepuste": int(offline[k].notna().sum()),
            "niezerowe": int(((offline[k].notna()) & (offline[k].astype(object) != 0)).sum()),
            "rozne": int(roznice[k].sum()),
        }
        for k in CECHY_POROWNYWANE
    }
    sprawdziany = {
        "S1": {
            "zdarzenia": LOSOWE,
            "rozne_wartosci": int(sum(len(w["rozne"]) for w in tabela_losowych)),
            "rozne_czasy": int(sum(not w["czas_zgodny"] for w in tabela_losowych)),
        },
        "S2": {
            "zdarzenia": len(obecne),
            "rozne_wartosci": int(roznice.to_numpy().sum()),
            "zdarzenia_z_roznica": int(roznice.any(axis=1).sum()),
            "rozne_czasy": len(rozne_czasy),
        },
        "S4": {"zgodnosc": zgodnosc_grafu, "prog": PROG_GRAFU},
        "S5": {"roznica_zlapanych": model["roznica_zlapanych"], "prog": PROG_MODELU},
        "S6": {"rozny_czas_utc": statystyki.get("rozny_czas_utc"), "rozne_czasy_z_tabela": len(rozne_czasy)},
        "S7": {"zdarzenia_q1": len(ids), "bez_cech": len(brak)},
    }
    sprawdziany["S1"]["obalil"] = bool(sprawdziany["S1"]["rozne_wartosci"] or sprawdziany["S1"]["rozne_czasy"])
    sprawdziany["S2"]["obalil"] = bool(sprawdziany["S2"]["rozne_wartosci"] or sprawdziany["S2"]["rozne_czasy"])
    sprawdziany["S4"]["obalil"] = bool(min(zgodnosc_grafu.values()) < PROG_GRAFU)
    sprawdziany["S5"]["obalil"] = bool(abs(model["roznica_zlapanych"]) >= PROG_MODELU)
    sprawdziany["S6"]["obalil"] = bool(statystyki.get("rozny_czas_utc") or rozne_czasy)
    sprawdziany["S7"]["obalil"] = bool(brak)
    for s in sprawdziany.values():
        s["werdykt"] = "obalił" if s["obalil"] else "nie obalił"

    return {
        "okres": {"od": OD_Q1, "do_wylacznie": DO_Q1},
        "losowe": tabela_losowych,
        "pokrycie": pokrycie,
        "graf": {
            "zgodnosc": zgodnosc_grafu,
            "srednia_roznica": {
                k: round(
                    float(
                        np.nanmean(
                            [
                                abs(float(obecne[i][k]) - float(offline.at[i, k]))
                                for i in obecne
                                if obecne[i][k] is not None and not _pusta(_python(offline.at[i, k]))
                            ]
                        )
                    ),
                    4,
                )
                for k in CECHY_GRAFU
            },
            "zdarzenia_z_roznica": int(graf.any(axis=1).sum()),
            "wezly_rozne": int(graf["wezly_komponentu"].sum()),
            "wezly_rozne_konto_spoza_migawki": int(
                sum(1 for i in graf.index[graf["wezly_komponentu"]] if obecne[i]["wezly_komponentu"] == 1)
            ),
            "wezly_rozne_online_mniej": int(
                sum(
                    1
                    for i in graf.index[graf["wezly_komponentu"]]
                    if obecne[i]["wezly_komponentu"] < offline.at[i, "wezly_komponentu"]
                )
            ),
        },
        "model": model,
        "konsument": statystyki,
        "graf_w_tle": statystyki_grafu,
        "przepustowosc": przepustowosc(przetworzono),
        "sprawdziany": sprawdziany,
    }


def przepustowosc(przetworzono: list[float]) -> dict:
    """Ile trwało liczenie cech wszystkich zdarzeń okresu i ile razy szybciej niż upływ czasu w danych."""
    if not przetworzono:
        return {}
    sekundy = max(przetworzono) - min(przetworzono)
    okres_s = (us(DO_Q1) - us(OD_Q1)) / US
    return {
        "zdarzenia": len(przetworzono),
        "sekundy": round(sekundy, 1),
        "zdarzenia_na_sekunde": round(len(przetworzono) / sekundy, 1),
        "razy_szybciej_niz_w_danych": round(okres_s / sekundy),
    }


def _l(x, miejsca: int = 0) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def tabele(w: dict) -> str:
    wiersze = [
        "| Zdarzenie | Typ (rodzaj) | Czas lokalny | Cechy porównane | Niepuste w tabeli | Różne | "
        "Wcześniejsze zdarzenia konta: online / tabela | Wiek konta (dni): online / tabela | "
        "Kwota do mediany: online / tabela | Różne cechy grafu |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]

    def para(p: dict, miejsca: int = 0) -> str:
        def f(x):
            return "–" if x is None else (_l(x, 4) if isinstance(x, float) else _l(x, miejsca))

        return f"{f(p['online'])} / {f(p['tabela'])}"

    for r in w["losowe"]:
        p = r["przyklad"]
        wiersze.append(
            f"| {r['id_zdarzenia']} | {r['typ']} ({r['rodzaj']}) | {r['czas_lokalny']} | {r['cechy']} | "
            f"{r['niepuste']} | {', '.join(r['rozne']) or 'brak'} | {para(p['wczesniejsze_zdarzenia_konta'])} | "
            f"{para(p['wiek_konta_dni'])} | {para(p['kwota_do_mediany_konta'])} | "
            f"{', '.join(r['rozne_cechy_grafu']) or 'brak'} |"
        )
    pokrycie = [
        "| Cecha | Zdarzenia z wartością | Z wartością różną od zera | Różne online i w tabeli |",
        "|---|---|---|---|",
    ]
    for k, v in w["pokrycie"].items():
        pokrycie.append(f"| {k} | {_l(v['niepuste'])} | {_l(v['niezerowe'])} | {_l(v['rozne'])} |")
    graf = ["| Cecha grafu | Zgodne zdarzenia | Średnia różnica bezwzględna |", "|---|---|---|"]
    for k in CECHY_GRAFU:
        graf.append(f"| {k} | {_l(100 * w['graf']['zgodnosc'][k], 2)}% | {_l(w['graf']['srednia_roznica'][k], 4)} |")
    m = w["model"]
    model = [
        "| Cechy wejścia | Złapane w top 100 dziennie | Recall | Precyzja | Recall ważony wartością |",
        "|---|---|---|---|---|",
    ]
    for nazwa, opis in (
        ("tabele", "z tabel (`cechy_zdarzen`, `cechy_grafu`)"),
        ("online", "online (Redis, graf co 15 min)"),
    ):
        x = m[nazwa]
        model.append(
            f"| {opis} | {_l(x['zlapane'], 2)} z {x['naduzycia']} | {_l(100 * x['recall'], 1)}% | "
            f"{_l(100 * x['precyzja'], 2)}% | {_l(100 * x['recall_wartosc'], 1)}% |"
        )
    return (
        "### 20 losowych zdarzeń Q1 2026\n\n" + "\n".join(wiersze) + "\n\n### Wszystkie zdarzenia Q1 2026: cechy "
        "`cechy_zdarzen`\n\n"
        + "\n".join(pokrycie)
        + "\n\n### Cechy grafu z migawki co 15 minut wobec `cechy_grafu`\n\n"
        + "\n".join(graf)
        + f"\n\n### Aktywny model (`{m['wersja']}`) na cechach online i z tabel\n\n"
        + "\n".join(model)
        + "\n"
    )


def main() -> None:
    wyniki = ocen()
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(wyniki), encoding="utf-8")
    print(json.dumps(wyniki["sprawdziany"], ensure_ascii=False, indent=1))
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
