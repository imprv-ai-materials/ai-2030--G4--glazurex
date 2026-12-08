"""Sprawdziany kart segmentów z `ai/segmentacja/karty.py` (wynik docs/c1_karty_v1.json, raport docs/c1_karty.md).

Uruchomienie z katalogu głównego repozytorium (baza z `cechy_segmentacji` dla 2026-09-30 i zapisany model v2_hdbscan):

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.evals.karty_sprawdziany

Wynik trafia do `evals/wyniki_karty_v1.json`, a tabele do `evals/tabele_karty_v1.md`. Inny plik kart: `--karty`.

Sprawdziany zapisane 2026-12-08 przed wygenerowaniem kart. Zbiór oceny to ten sam zbiór co w docs/c1_profile.md:
213 916 członków `cechy_segmentacji` dla t0 = 2026-09-30, segment z zapisanego modelu `v2_hdbscan`. Model językowy
widział tylko miary zbiorcze i 10 medoidów segmentu, a nie rozkłady cech wszystkich członków, więc warunki może
dobrać źle. Pokrycie warunku to odsetek członków grupy, którzy go spełniają (`karty.sprawdz_warunek`).
1. Hipoteza: karty spełniają format z polecenia. Sprawdzian: `karty.kontrola_formatu` bez trafień słownika zakazanych
   tematów (opis z 3 zdań, 3-6 twierdzeń, warunki w poprawnej składni, tylko kolumny z listy, kolumna twierdzenia
   w warunku) i niepowtarzające się nazwy. Obala: którakolwiek karta ma problem formatu albo dwie karty mają tę samą
   nazwę.
2. Hipoteza: karty nie mówią o wieku, płci, stylu życia ani dochodzie. Sprawdzian: słownik rdzeni słów
   `karty.ZAKAZANE_TEMATY` na wszystkich tekstach kart. Obala: co najmniej jedno trafienie. Trafienia przegląda
   człowiek i opisuje w raporcie, ale werdykt liczy się z samego słownika.
3. Hipoteza: twierdzenie jest prawdziwe dla typowego członka segmentu. Sprawdzian: pokrycie warunku w segmencie.
   Obala dla twierdzenia: pokrycie poniżej 50%.
4. Hipoteza: twierdzenie wyróżnia segment. Sprawdzian: pokrycie w segmencie wobec pokrycia wśród pozostałych członków
   zbioru (inne segmenty i szum), czyli linia bazowa dla segmentu losowego. Obala dla twierdzenia: iloraz poniżej 1,5.
5. Hipoteza: po twierdzeniach karty da się rozpoznać jej segment. Sprawdzian: średnie pokrycie twierdzeń karty
   w każdym z 10 segmentów. Obala dla karty: inny segment ma średnie pokrycie równe albo wyższe niż segment karty.
Metryka wersji polecenia do evals/porownanie.md: odsetek twierdzeń, które przeszły sprawdziany 3 i 4, oraz liczba kart
rozpoznanych w sprawdzianie 5.

Dopisane 2026-12-08 po pierwszym uruchomieniu sprawdzianów 1-5 (karty już znałem), przed policzeniem:
6. Hipoteza: liczby w tekstach kart pochodzą z danych wejściowych segmentu (CLAUDE.md, zasada 2). Sprawdzian:
   `karty.liczby_bez_zrodla` (liczba z tekstu ma odpowiednik w danych wejściowych po zaokrągleniu do zapisanej
   dokładności; ułamki z danych także jako procenty; bez liczb całkowitych do 12). Obala: co najmniej jedna liczba bez
   źródła. Liczby bez źródła przegląda człowiek: zalecenie modelu (np. „po 100-120 dniach”) to nie fakt z danych, ale
   w karcie wygląda jak fakt.
Przy okazji kod liczy dane wejściowe od nowa i porównuje ich sumy SHA-256 z zapisanymi w pliku kart (odtwarzalność
wejścia, nie sprawdzian kart).
"""

import argparse
import json
from pathlib import Path

import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.segmentacja import karty
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.evals.cechy_sprawdziany import pl, tabela_md

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_karty_v1.json"
TABELE = KATALOG / "tabele_karty_v1.md"
PROG_POKRYCIA = 50.0
PROG_ILORAZU = 1.5


def pokrycia(t: pd.DataFrame, warunek: str, segment: int, segmenty: list[int]) -> dict:
    """Pokrycie warunku (%) w segmencie, wśród pozostałych członków zbioru i w każdym segmencie."""
    spelnia = karty.sprawdz_warunek(t, warunek)
    w_segmencie = t["segment"] == segment
    w = float(100 * spelnia[w_segmencie].mean())
    poza = float(100 * spelnia[~w_segmencie].mean())
    return {
        "w_segmencie_pct": w,
        "poza_segmentem_pct": poza,
        "iloraz": w / poza if poza > 0 else float("inf"),
        "w_segmentach_pct": {str(s): float(100 * spelnia[t["segment"] == s].mean()) for s in segmenty},
    }


def ocen(plik_kart: dict, t: pd.DataFrame, wejscia: dict[int, dict]) -> dict:
    segmenty = [k["segment"] for k in plik_kart["karty"]]
    if sorted(segmenty) != sorted(int(s) for s in t["segment"].unique() if s != SEGMENT_POZA):
        raise ValueError("Karty nie obejmują dokładnie segmentów modelu.")
    nazwy = [k["karta"]["nazwa"].strip().lower() for k in plik_kart["karty"]]
    wyniki_kart, trafienia, bez_zrodla, zgodne_wejscia, sprawdzone_liczby = [], [], [], 0, 0
    for k in plik_kart["karty"]:
        s, karta = k["segment"], k["karta"]
        tr = karty.zakazane_tematy(karta)
        trafienia += [{"segment": s} | x for x in tr]
        bez_zrodla += [{"segment": s} | x for x in karty.liczby_bez_zrodla(karta, wejscia[s])]
        sprawdzone_liczby += sum(
            not (miejsca == 0 and x <= karty.MALE_CALKOWITE)
            for _, tekst in karty.teksty_karty(karta)
            for _, x, miejsca in karty.liczby_w_tekscie(tekst)
        )
        zgodne_wejscia += karty.sha256(karty.tresc_wejscia(wejscia[s])) == k["wejscie_sha256"]
        format_ = [p for p in karty.kontrola_formatu(karta) if not p.startswith("zakazany temat")]
        if nazwy.count(karta["nazwa"].strip().lower()) > 1:
            format_.append("nazwa powtórzona w innej karcie")
        twierdzenia = []
        for tw in karta["twierdzenia"]:
            try:
                p = pokrycia(t, tw["warunek"], s, segmenty)
            except ValueError as e:
                twierdzenia.append(tw | {"blad": str(e), "obalil_3": True, "obalil_4": True})
                continue
            twierdzenia.append(
                tw | p | {"obalil_3": p["w_segmencie_pct"] < PROG_POKRYCIA, "obalil_4": p["iloraz"] < PROG_ILORAZU}
            )
        poprawne = [tw for tw in twierdzenia if "blad" not in tw]
        srednie = {
            str(x): float(sum(tw["w_segmentach_pct"][str(x)] for tw in poprawne) / len(poprawne)) if poprawne else 0.0
            for x in segmenty
        }
        inne = {x: v for x, v in srednie.items() if x != str(s)}
        najlepszy_inny = max(inne, key=inne.get)
        wyniki_kart.append(
            {
                "segment": s,
                "nazwa": karta["nazwa"],
                "problemy_formatu": format_,
                "twierdzenia": twierdzenia,
                "srednie_pokrycie_w_segmentach_pct": srednie,
                "rozpoznawalnosc": {
                    "wlasny_pct": srednie[str(s)],
                    "najlepszy_inny_segment": int(najlepszy_inny),
                    "najlepszy_inny_pct": inne[najlepszy_inny],
                    "obalil": inne[najlepszy_inny] >= srednie[str(s)],
                },
            }
        )
    wszystkie = [tw for w in wyniki_kart for tw in w["twierdzenia"]]
    przeszly = [tw for tw in wszystkie if not tw["obalil_3"] and not tw["obalil_4"]]
    sprawdziany = {
        "1_format": {
            "karty_z_problemem": sum(bool(w["problemy_formatu"]) for w in wyniki_kart),
            "obalil": any(w["problemy_formatu"] for w in wyniki_kart),
        },
        "2_zakazane_tematy": {"trafienia": len(trafienia), "obalil": len(trafienia) > 0},
        "3_prawdziwe_w_segmencie": {
            "twierdzenia": len(wszystkie),
            "obalone": sum(tw["obalil_3"] for tw in wszystkie),
        },
        "4_wyrozniaja_segment": {
            "twierdzenia": len(wszystkie),
            "obalone": sum(tw["obalil_4"] for tw in wszystkie),
        },
        "5_rozpoznawalnosc": {
            "karty": len(wyniki_kart),
            "obalone": sum(w["rozpoznawalnosc"]["obalil"] for w in wyniki_kart),
        },
        "6_liczby_ze_zrodla": {
            "sprawdzone_liczby": sprawdzone_liczby,
            "liczby_bez_zrodla": len(bez_zrodla),
            "karty_z_liczba_bez_zrodla": len({x["segment"] for x in bez_zrodla}),
            "obalil": len(bez_zrodla) > 0,
        },
    }
    return {
        "plik_kart": plik_kart.get("_sciezka"),
        "wersja_polecenia": plik_kart["wersja_polecenia"],
        "model": plik_kart["model"],
        "modele_w_odpowiedziach": plik_kart["modele_w_odpowiedziach"],
        "t0": plik_kart["t0"],
        "czlonkowie": len(t),
        "progi": {"pokrycie_pct": PROG_POKRYCIA, "iloraz": PROG_ILORAZU},
        "sprawdziany": sprawdziany,
        "metryka": {
            "twierdzenia": len(wszystkie),
            "przeszly_3_i_4": len(przeszly),
            "przeszly_3_i_4_pct": 100 * len(przeszly) / len(wszystkie),
            "karty_rozpoznane": len(wyniki_kart) - sprawdziany["5_rozpoznawalnosc"]["obalone"],
        },
        "wejscia_zgodne_z_zapisanymi_sha256": f"{zgodne_wejscia} z {len(wyniki_kart)}",
        "trafienia_zakazanych_tematow": trafienia,
        "liczby_bez_zrodla": bez_zrodla,
        "karty": wyniki_kart,
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele do raportu
# --------------------------------------------------------------------------------------------------------------------


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def tabele(wynik: dict, plik_kart: dict) -> str:
    s, m = wynik["sprawdziany"], wynik["metryka"]
    czesci = ["### Tabela 1. Sprawdziany", ""]
    czesci.append(
        tabela_md(
            ["#", "Hipoteza", "Sprawdzian", "Próg obalenia", "Wynik", "Werdykt"],
            [
                [1, "Karty spełniają format polecenia", "`kontrola_formatu` (3 zdania opisu, 3-6 twierdzeń, "
                 "składnia i kolumny warunków), różne nazwy", "którakolwiek karta z problemem",
                 f"{s['1_format']['karty_z_problemem']} z 10 kart z problemem", _werdykt(s["1_format"]["obalil"])],
                [2, "Karty nie mówią o wieku, płci, stylu życia ani dochodzie", "słownik rdzeni słów "
                 "`ZAKAZANE_TEMATY` na wszystkich tekstach kart", "co najmniej 1 trafienie",
                 f"{s['2_zakazane_tematy']['trafienia']} trafień", _werdykt(s["2_zakazane_tematy"]["obalil"])],
                [3, "Twierdzenie jest prawdziwe dla typowego członka segmentu", "pokrycie warunku w segmencie",
                 f"pokrycie < {pl(PROG_POKRYCIA, 0)}%",
                 f"obalone {s['3_prawdziwe_w_segmencie']['obalone']} z {s['3_prawdziwe_w_segmencie']['twierdzenia']}",
                 f"obalił dla {s['3_prawdziwe_w_segmencie']['obalone']}, nie obalił dla "
                 f"{s['3_prawdziwe_w_segmencie']['twierdzenia'] - s['3_prawdziwe_w_segmencie']['obalone']}"],
                [4, "Twierdzenie wyróżnia segment", "pokrycie w segmencie / pokrycie wśród pozostałych członków",
                 f"iloraz < {pl(PROG_ILORAZU, 1)}",
                 f"obalone {s['4_wyrozniaja_segment']['obalone']} z {s['4_wyrozniaja_segment']['twierdzenia']}",
                 f"obalił dla {s['4_wyrozniaja_segment']['obalone']}, nie obalił dla "
                 f"{s['4_wyrozniaja_segment']['twierdzenia'] - s['4_wyrozniaja_segment']['obalone']}"],
                [5, "Po twierdzeniach karty da się rozpoznać jej segment", "średnie pokrycie twierdzeń karty "
                 "w każdym z 10 segmentów", "inny segment ma średnie pokrycie ≥ segmentu karty",
                 f"obalone {s['5_rozpoznawalnosc']['obalone']} z {s['5_rozpoznawalnosc']['karty']} kart",
                 f"obalił dla {s['5_rozpoznawalnosc']['obalone']}, nie obalił dla "
                 f"{s['5_rozpoznawalnosc']['karty'] - s['5_rozpoznawalnosc']['obalone']}"],
                [6, "Liczby w tekstach kart pochodzą z danych wejściowych (dopisany po pierwszym uruchomieniu)",
                 "`liczby_bez_zrodla`: liczba ma odpowiednik w danych wejściowych segmentu po zaokrągleniu",
                 "co najmniej 1 liczba bez źródła",
                 f"{s['6_liczby_ze_zrodla']['liczby_bez_zrodla']} z {s['6_liczby_ze_zrodla']['sprawdzone_liczby']} "
                 f"liczb bez źródła, w {s['6_liczby_ze_zrodla']['karty_z_liczba_bez_zrodla']} kartach",
                 _werdykt(s["6_liczby_ze_zrodla"]["obalil"])],
            ],
        )  # fmt: skip
    )
    czesci += [
        "",
        f"Twierdzenia, które przeszły sprawdziany 3 i 4: {m['przeszly_3_i_4']} z {m['twierdzenia']} "
        f"({pl(m['przeszly_3_i_4_pct'], 2)}%). Karty rozpoznane w sprawdzianie 5: {m['karty_rozpoznane']} z 10. "
        f"Dane wejściowe policzone od nowa mają te same sumy SHA-256 co zapisane w pliku kart: "
        f"{wynik['wejscia_zgodne_z_zapisanymi_sha256']} segmentów.",
        "",
        "### Tabela 2. Karty w skrócie",
        "",
    ]
    oceny = {w["segment"]: w for w in wynik["karty"]}
    czesci.append(
        tabela_md(
            ["Segment", "Członkowie", "Nazwa z karty", "Twierdzenia po spr. 3 i 4", "Rozpoznawalność (spr. 5)"],
            [
                [
                    f"S{k['segment']}",
                    pl(k["czlonkowie"], 0),
                    k["karta"]["nazwa"],
                    f"{sum(not x['obalil_3'] and not x['obalil_4'] for x in oceny[k['segment']]['twierdzenia'])} z "
                    f"{len(oceny[k['segment']]['twierdzenia'])}",
                    (
                        f"{_werdykt(r['obalil'])} ({pl(r['wlasny_pct'], 2)}% wobec "
                        f"S{r['najlepszy_inny_segment']} {pl(r['najlepszy_inny_pct'], 2)}%)"
                    ),
                ]
                for k in plik_kart["karty"]
                for r in [oceny[k["segment"]]["rozpoznawalnosc"]]
            ],
        )
    )
    czesci += ["", "### Tabela 3. Karty segmentów i sprawdziany twierdzeń", ""]
    for k in plik_kart["karty"]:
        karta, w = k["karta"], oceny[k["segment"]]
        r = w["rozpoznawalnosc"]
        czesci += [
            f"#### S{k['segment']}: {karta['nazwa']} ({pl(k['czlonkowie'], 0)} członków)",
            "",
            f"**Opis.** {karta['opis']}",
            "",
            f"**Jak kupuje.** {karta['jak_kupuje']}",
            "",
            "**Co wysyłać.**",
            "",
            *[f"- {x}" for x in karta["co_wysylac"]],
            "",
            "**Czego nie wysyłać.**",
            "",
            *[f"- {x}" for x in karta["czego_nie_wysylac"]],
            "",
            "**Twierdzenia i ich sprawdziany.**",
            "",
            tabela_md(
                ["#", "Twierdzenie", "Warunek", "W segmencie, %", "Poza segmentem, %", "Iloraz", "Spr. 3", "Spr. 4"],
                [
                    [i, tw["tresc"], f"`{tw['warunek']}`"]
                    + (
                        ["błąd warunku", "–", "–", "obalił", "obalił"]
                        if "blad" in tw
                        else [
                            pl(tw["w_segmencie_pct"], 2),
                            pl(tw["poza_segmentem_pct"], 2),
                            pl(tw["iloraz"], 2),
                            _werdykt(tw["obalil_3"]),
                            _werdykt(tw["obalil_4"]),
                        ]
                    )
                    for i, tw in enumerate(w["twierdzenia"], start=1)
                ],
            ),
            "",
            f"Rozpoznawalność (sprawdzian 5): średnie pokrycie twierdzeń w S{k['segment']} {pl(r['wlasny_pct'], 2)}%, "
            f"najwyższe w innym segmencie S{r['najlepszy_inny_segment']} {pl(r['najlepszy_inny_pct'], 2)}%: "
            f"{_werdykt(r['obalil'])}."
            + (f" Problemy formatu: {'; '.join(w['problemy_formatu'])}." if w["problemy_formatu"] else ""),
            "",
        ]
    if wynik["trafienia_zakazanych_tematow"]:
        czesci += ["### Tabela 4a. Trafienia słownika zakazanych tematów", ""]
        czesci.append(
            tabela_md(
                ["Segment", "Pole", "Temat", "Słowo", "Tekst"],
                [
                    [f"S{x['segment']}", x["pole"], x["temat"], x["slowo"], x["tekst"]]
                    for x in wynik["trafienia_zakazanych_tematow"]
                ],
            )
        )
        czesci.append("")
    if wynik["liczby_bez_zrodla"]:
        czesci += ["### Tabela 4. Liczby w tekstach kart bez źródła w danych wejściowych (sprawdzian 6)", ""]
        czesci.append(
            tabela_md(
                ["Segment", "Pole", "Liczba", "Tekst"],
                [[f"S{x['segment']}", x["pole"], x["liczba"], x["tekst"]] for x in wynik["liczby_bez_zrodla"]],
            )
        )
        czesci.append("")
    czesci += ["### Tabela 5. Średnie pokrycie twierdzeń karty w każdym segmencie, % (sprawdzian 5)", ""]
    kolejnosc = [w["segment"] for w in wynik["karty"]]
    czesci.append(
        tabela_md(
            ["Karta \\ segment"] + [f"S{x}" for x in kolejnosc],
            [
                [f"S{w['segment']}"]
                + [
                    (f"**{pl(v, 1)}**" if str(x) == str(w["segment"]) else pl(v, 1))
                    for x, v in ((x, w["srednie_pokrycie_w_segmentach_pct"][str(x)]) for x in kolejnosc)
                ]
                for w in wynik["karty"]
            ],
        )
    )
    return "\n".join(czesci) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--karty", type=Path, default=karty.WYJSCIE)
    parser.add_argument("--wyniki", type=Path, default=WYNIKI)
    parser.add_argument("--tabele", type=Path, default=TABELE)
    a = parser.parse_args()
    plik_kart = json.loads(a.karty.read_text(encoding="utf-8"))
    plik_kart["_sciezka"] = str(a.karty.resolve().relative_to(KATALOG_GLOWNY))
    con = polacz()
    try:
        t, profil_json, medoidy, historia = karty.dane_segmentow(con, ile_medoidow=plik_kart["medoidy_na_segment"])
    finally:
        con.close()
    wejscia = {s: karty.wejscie_segmentu(s, profil_json, t, ids, historia) for s, ids in medoidy.items()}
    wynik = ocen(plik_kart, t, wejscia)
    a.wyniki.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    a.tabele.write_text(tabele(wynik, plik_kart), encoding="utf-8")
    print(json.dumps({"sprawdziany": wynik["sprawdziany"], "metryka": wynik["metryka"]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
