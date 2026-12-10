"""Licznik ze śledzeniem (v3a: unikalne identyfikatory ByteTrack, v3b: linia licząca) na 40 klipach walidacyjnych
i nagrania pokazowe (raport `docs/c4_licznik.md`).

Uruchomienie z katalogu głównego repozytorium (po `c4_liczenie.py`, który zapisuje ramki detektora z każdej klatki):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_licznik --bez-wideo   # bez nagrań i T0

Licznik to `api/api/contexts_boundaries/doki_bc/licznik.py` z ustawieniami domyślnymi (`Ustawienia()`: ramki od
pewności 0,1, ByteTrack z wartościami domyślnymi pakietu `trackers` 2.7 przy 15 fps, `min_dlugosc_toru` = 5 klatek).
Wszystkie ustawienia, także 5 klatek, wybrałem przed pierwszym uruchomieniem na klipach; przegląd innych długości toru
(1-30 klatek) pokazuję tylko jako wrażliwość, bez zmiany wyboru.

Ramki biorę z zapisu `c4_liczenie.py` (`data_work/liczenie/v2c_grupowy/nms_iou_0.50/`: detektor v2c, pewność ≥ 0,05,
NMS z IoU 0,5, jak `DetektorYolo.wykryj`), więc 40 klipów nie trzeba drugi raz przepuszczać przez detektor. Że to
daje ten sam wynik co detektor na żywo przez kontrakt `base.Detektor`, sprawdza T0 na trzech klipach pokazowych.

Prawda: liczenie ręczne `klipy_walidacja_gt.parquet` (40 klipów, KL-001 do KL-040). Prawdy testowej skrypt nie
otwiera. Linie bazowe: dokument WMS, wpis magazyniera, stała bez nagrania (mediana pozostałych 39 klipów) i najlepszy
naiwny licznik z docs/c4_liczenie.md (suma ramek / k, k z pozostałych 39 klipów, pewność 0,25).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem:
- T0. Ocena z zapisanych ramek odpowiada licznikowi na żywo (detektor przez kontrakt, klatka po klatce). Sprawdzian:
  na 3 klipach pokazowych porównuję unikalne id i saldo obu klas. Próg obalenia: którakolwiek liczba inna.
- T1. Licznik z linią (v3b) liczy lepiej niż najlepszy naiwny licznik. Sprawdzian: MAE v3b − MAE sumy / k, osobno dla
  palet i kartonów, przedział 95% z bootstrapu po klipach (2 000, ziarno 2026). Próg obalenia: różnica ≥ 0.
- T2. v3b liczy nie gorzej niż dokument WMS. Sprawdzian: MAE v3b − MAE dokumentu. Próg obalenia: różnica > 0.
- T3. Linia pomaga wobec samych identyfikatorów (zerwane tory i obiekty, które nie przejechały, zawyżają v3a).
  Sprawdzian: MAE v3b − MAE v3a. Próg obalenia: różnica ≥ 0.
- T4. Tam, gdzie dokument WMS myli się w paletach, v3b jest bliżej prawdy niż dokument. Sprawdzian: klipy z
  `palety_wg_dokumentu` ≠ prawda; liczę, w ilu |v3b − prawda| < |dokument − prawda|. Próg obalenia: w mniej niż 3/4
  tych klipów.
- T5. Werdykty T1-T3 nie zależą od NMS detektora. Sprawdzian: te same werdykty na ramkach z NMS 0,8 (zapis
  `nms_iou_0.80`). Próg obalenia: którykolwiek werdykt inny.

Nagrania pokazowe (licznik na żywo, `docs/video/c4_licznik_<klip>.mp4`): KL-011 (PZ, dzień), KL-013 (WZ, noc) i KL-025
(WZ, mokra posadzka): trzy krótkie klipy w różnych warunkach, z czego dwa z niezgodnością dokumentu WMS z liczeniem
ręcznym (wybrane przed uruchomieniem licznika, na podstawie tabeli 5 w docs/c4_liczenie.md).

Wyniki: `wyniki_c4_licznik.json` i `tabele_c4_licznik.md` obok.
"""

import argparse
import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.detektor_dok.base import Ramka
from api.ai.detektor_dok.evals.c4_dane import _liczba, _werdykt, tabela_md
from api.ai.detektor_dok.evals.c4_liczenie import (
    KOLUMNA_DOKUMENTU,
    KOLUMNA_PRAWDY,
    KOLUMNA_WPISANA,
    _katalog_ramek,
    bledy,
    bootstrap_mae,
    klipy_walidacji,
    liczniki_klipu,
    stala_bez_klipu,
    suma_skalowana,
)
from api.contexts_boundaries.doki_bc.licznik import (
    KLASY_LICZONE,
    Licznik,
    Linia,
    Ustawienia,
    policz_klip,
    wczytaj_detektor,
)

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_licznik.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_licznik.md"
KATALOG_WIDEO = KATALOG_GLOWNY / "docs" / "video"
WERSJA_DETEKTORA = "v2c_grupowy"
KLIPY_POKAZOWE = ["KL-011", "KL-013", "KL-025"]
IOU_GLOWNE, IOU_T5 = 0.5, 0.8
PROG_NAIWNY = {"paleta": 0.25, "karton": 0.25}
DLUGOSCI = [1, 2, 3, 5, 8, 10, 15, 20, 30]
NAZWY = {
    "v3a": "v3a: unikalne id ByteTrack",
    "v3b": "v3b: linia licząca (saldo)",
    "suma_k": "suma ramek / k (najlepszy naiwny)",
    "dokument": "dokument WMS",
    "wpisane": "wpisane przez magazyniera",
    "stala": "stała bez nagrania",
}


# --------------------------------------------------------------------------------------------------------------------
# Licznik na zapisanych ramkach
# --------------------------------------------------------------------------------------------------------------------


def zapisane_ramki(id_klipu: str, iou: float) -> tuple[pd.DataFrame, int]:
    katalog = _katalog_ramek(iou)
    plik, opis = katalog / f"{id_klipu}.parquet", katalog / f"{id_klipu}.json"
    if not plik.exists():
        raise FileNotFoundError(f"Brak {plik}: najpierw uruchom evals/c4_liczenie.py")
    return pd.read_parquet(plik), int(json.loads(opis.read_text(encoding="utf-8"))["klatek"])


def licznik_z_ramek(klip: dict, ramki: pd.DataFrame, klatek: int, ustawienia: Ustawienia) -> Licznik:
    licznik = Licznik(klip["typ"], Linia.z_metadanych(klip), float(klip["fps"]), ustawienia)
    po_klatkach = {nr: g for nr, g in ramki.groupby("nr_klatki")}
    for nr in range(klatek):
        g = po_klatkach.get(nr)
        lista = (
            []
            if g is None
            else [
                Ramka(k, float(p), float(a), float(b), float(c), float(d))
                for k, p, a, b, c, d in g[["klasa", "pewnosc", "x0", "y0", "x1", "y1"]].itertuples(index=False)
            ]
        )
        licznik.krok(nr, lista)
    return licznik


def policz_walidacje(klipy: pd.DataFrame, iou: float, ustawienia: Ustawienia) -> pd.DataFrame:
    """Na klip: v3a, v3b przy każdej długości toru z DLUGOSCI, przejazdy w obu kierunkach i naiwna suma ramek."""
    wiersze = []
    for klip in klipy.to_dict(orient="records"):
        ramki, klatek = zapisane_ramki(klip["id_klipu"], iou)
        licznik = licznik_z_ramek(klip, ramki, klatek, ustawienia)
        wiersz = {"id_klipu": klip["id_klipu"], "klatki": klatek}
        naiwne = liczniki_klipu(ramki, klatek, PROG_NAIWNY)
        for kl in KLASY_LICZONE:
            wiersz[f"{kl}_suma"] = naiwne[f"{kl}_suma"]
            for dl in DLUGOSCI:
                stan = licznik.stan(min_dlugosc_toru=dl)[kl]
                wiersz[f"{kl}_v3b_dl{dl}"] = stan["saldo"]
                if dl == ustawienia.min_dlugosc_toru:
                    wiersz[f"{kl}_v3a"] = stan["unikalne_id"]
                    wiersz[f"{kl}_v3b"] = stan["saldo"]
                    wiersz[f"{kl}_do_hali"] = stan["do_hali"]
                    wiersz[f"{kl}_do_naczepy"] = stan["do_naczepy"]
        wiersze.append(wiersz)
        print(
            f"nms {iou} {klip['id_klipu']}: "
            + ", ".join(f"{k}={wiersz[k]}" for k in wiersz if "_v3" in k and "dl" not in k),
            flush=True,
        )
    return pd.DataFrame(wiersze, index=klipy.index)


# --------------------------------------------------------------------------------------------------------------------
# Ocena
# --------------------------------------------------------------------------------------------------------------------


def ocen(klipy: pd.DataFrame, wyniki: pd.DataFrame, min_dl: int) -> dict:
    ocena = {"bledy": {}, "T1": {}, "T2": {}, "T3": {}, "dlugosci": {}, "kierunki": {}}
    for kl in KLASY_LICZONE:
        prawda = klipy[KOLUMNA_PRAWDY[kl]].astype(float)
        skal, _ = suma_skalowana(wyniki[f"{kl}_suma"].astype(float), prawda)
        serie = {
            "v3a": wyniki[f"{kl}_v3a"].astype(float),
            "v3b": wyniki[f"{kl}_v3b"].astype(float),
            "suma_k": skal,
            "dokument": klipy[KOLUMNA_DOKUMENTU[kl]].astype(float),
            "wpisane": klipy[KOLUMNA_WPISANA[kl]].astype(float),
            "stala": stala_bez_klipu(prawda),
        }
        b = {n: bledy(s, prawda) for n, s in serie.items()}
        b["v3b"]["dokladnie"] = int((serie["v3b"] == prawda).sum())
        b["v3a"]["dokladnie"] = int((serie["v3a"] == prawda).sum())
        ocena["bledy"][kl] = b
        for test, wzor, ostro in (("T1", "suma_k", True), ("T2", "dokument", False), ("T3", "v3a", True)):
            r = bootstrap_mae(serie["v3b"], serie[wzor], prawda)
            obalil = r["wartosc"] >= 0 if ostro else r["wartosc"] > 0
            ocena[test][kl] = {"wzor": wzor, "roznica_mae": r, "obalil": bool(obalil)}
        ocena["dlugosci"][kl] = {
            dl: {
                "mae": bledy(wyniki[f"{kl}_v3b_dl{dl}"].astype(float), prawda)["mae"],
                "dokladnie": int((wyniki[f"{kl}_v3b_dl{dl}"] == prawda).sum()),
                "wybrana": dl == min_dl,
            }
            for dl in DLUGOSCI
        }
        oczekiwany = {"PZ": "do_hali", "WZ": "do_naczepy"}
        zgodne = sum(int(wyniki.loc[i, f"{kl}_{oczekiwany[t]}"]) for i, t in klipy["typ"].items())
        przeciwne = sum(
            int(wyniki.loc[i, f"{kl}_{'do_naczepy' if t == 'PZ' else 'do_hali'}"]) for i, t in klipy["typ"].items()
        )
        ocena["kierunki"][kl] = {"zgodne_z_operacja": zgodne, "przeciwne": przeciwne, "prawda": int(prawda.sum())}
    return ocena


def t4(klipy: pd.DataFrame, wyniki: pd.DataFrame) -> dict:
    sporne = klipy["palety_wg_dokumentu"] != klipy["palety_gt"]
    wiersze = []
    for i in klipy.index[sporne]:
        prawda = int(klipy.loc[i, "palety_gt"])
        dok, v3b = int(klipy.loc[i, "palety_wg_dokumentu"]), int(wyniki.loc[i, "paleta_v3b"])
        wiersze.append(
            {
                "id_klipu": klipy.loc[i, "id_klipu"],
                "prawda": prawda,
                "dokument": dok,
                "wpisane": int(klipy.loc[i, "palety_wpisane"]),
                "v3a": int(wyniki.loc[i, "paleta_v3a"]),
                "v3b": v3b,
                "v3b_blizej": abs(v3b - prawda) < abs(dok - prawda),
            }
        )
    blizej = sum(w["v3b_blizej"] for w in wiersze)
    return {"klipy": wiersze, "blizej": blizej, "razem": len(wiersze), "obalil": blizej < 0.75 * len(wiersze)}


def t0(klipy: pd.DataFrame, wyniki: pd.DataFrame, bez_wideo: bool) -> dict:
    """Licznik na żywo (detektor przez kontrakt) na klipach pokazowych; przy okazji nagrania do docs/video/."""
    if bez_wideo:
        return {"uruchomiony": False}
    detektor = wczytaj_detektor(WERSJA_DETEKTORA)
    porownanie = []
    for id_klipu in KLIPY_POKAZOWE:
        k = klipy[klipy["id_klipu"] == id_klipu].iloc[0]
        napisy = [
            f"prawda (liczenie reczne): palety {k['palety_gt']}, kartony {k['kartony_gt']}  |  "
            f"WMS dokument: {k['palety_wg_dokumentu']} / {k['kartony_wg_dokumentu']}, "
            f"wpisane: {k['palety_wpisane']} / {k['kartony_wpisane']}"
        ]
        sciezka = KATALOG_WIDEO / f"c4_licznik_{id_klipu}.mp4"
        zywo = policz_klip(detektor, id_klipu, Ustawienia(), wideo_wyjscie=sciezka, napisy_stale=napisy)
        w = wyniki[wyniki["id_klipu"] == id_klipu].iloc[0]
        for kl in KLASY_LICZONE:
            porownanie.append(
                {
                    "id_klipu": id_klipu,
                    "klasa": kl,
                    "zywo_unikalne_id": zywo["wynik"][kl]["unikalne_id"],
                    "zapis_unikalne_id": int(w[f"{kl}_v3a"]),
                    "zywo_saldo": zywo["wynik"][kl]["saldo"],
                    "zapis_saldo": int(w[f"{kl}_v3b"]),
                    "prawda": int(k[KOLUMNA_PRAWDY[kl]]),
                }
            )
        print(f"wideo {sciezka.relative_to(KATALOG_GLOWNY)}: {zywo['wynik']}", flush=True)
    rozne = [
        p for p in porownanie if p["zywo_unikalne_id"] != p["zapis_unikalne_id"] or p["zywo_saldo"] != p["zapis_saldo"]
    ]
    return {
        "uruchomiony": True,
        "porownanie": porownanie,
        "nagrania": [f"docs/video/c4_licznik_{k}.mp4" for k in KLIPY_POKAZOWE],
        "obalil": bool(rozne),
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _l(x, miejsca: int = 2) -> str:
    return _liczba(x, miejsca)


def _p(x) -> str:
    return _liczba(100 * x, 1) + "%"


def _przedzial(r: dict) -> str:
    return f"{_l(r['wartosc'])} (od {_l(r['od'])} do {_l(r['do'])})"


def tabele(w: dict, klipy: pd.DataFrame, wyniki: pd.DataFrame) -> str:
    cz = ["# Tabele do docs/c4_licznik.md (generuje c4_licznik.py)\n", "## Ustawienia licznika\n"]
    cz.append(tabela_md(pd.DataFrame([{"Parametr": k, "Wartość": str(v)} for k, v in w["ustawienia"].items()])))
    for nazwa_iou, ocena in w["oceny"].items():
        cz.append(f"\n## Błędy liczników: {nazwa_iou}\n")
        wiersze = []
        for kl in KLASY_LICZONE:
            for n, b in ocena["bledy"][kl].items():
                wiersze.append(
                    {
                        "Klasa": kl,
                        "Licznik": NAZWY[n],
                        "MAE (szt.)": _l(b["mae"]),
                        "MAPE": _p(b["mape"]),
                        "Średni błąd ze znakiem": _l(b["sredni_blad_ze_znakiem"]),
                        "Klipy dokładnie": _liczba(b["dokladnie"]) if "dokladnie" in b else "",
                    }
                )
        cz.append(tabela_md(pd.DataFrame(wiersze)))
        cz.append(f"\n## Sprawdziany T1-T3: {nazwa_iou}\n")
        wiersze = []
        for test, opis, prog in (
            ("T1", "MAE v3b − MAE sumy / k", "różnica ≥ 0"),
            ("T2", "MAE v3b − MAE dokumentu WMS", "różnica > 0"),
            ("T3", "MAE v3b − MAE v3a", "różnica ≥ 0"),
        ):
            for kl in KLASY_LICZONE:
                r = ocena[test][kl]
                wiersze.append(
                    {
                        "Sprawdzian": test,
                        "Klasa": kl,
                        "Porównanie": opis,
                        "Różnica (95%)": _przedzial(r["roznica_mae"]),
                        "Próg obalenia": prog,
                        "Werdykt": _werdykt(r["obalil"]),
                    }
                )
        cz.append(tabela_md(pd.DataFrame(wiersze)))
        cz.append(f"\n## Wrażliwość v3b na minimalną długość toru: {nazwa_iou}\n")
        cz.append(
            tabela_md(
                pd.DataFrame(
                    [
                        {
                            "Min. długość toru (klatki)": f"{dl}{' (wybrana)' if d['wybrana'] else ''}",
                            **{
                                f"{kl}: MAE / klipy dokładnie": f"{_l(ocena['dlugosci'][kl][dl]['mae'])} / "
                                f"{ocena['dlugosci'][kl][dl]['dokladnie']}"
                                for kl in KLASY_LICZONE
                            },
                        }
                        for dl, d in ocena["dlugosci"]["paleta"].items()
                    ]
                )
            )
        )
        cz.append(f"\n## Kierunki przejazdów v3b (suma po klipach): {nazwa_iou}\n")
        cz.append(
            tabela_md(
                pd.DataFrame(
                    [
                        {
                            "Klasa": kl,
                            "Zgodne z operacją": _liczba(k["zgodne_z_operacja"]),
                            "Przeciwne": _liczba(k["przeciwne"]),
                            "Prawda razem": _liczba(k["prawda"]),
                        }
                        for kl, k in ocena["kierunki"].items()
                    ]
                )
            )
        )
    cz.append("\n## T4: klipy, w których dokument WMS myli się w paletach (NMS 0,5)\n")
    cz.append(
        tabela_md(
            pd.DataFrame(
                [
                    {
                        "Klip": r["id_klipu"],
                        "Prawda": _liczba(r["prawda"]),
                        "Dokument": _liczba(r["dokument"]),
                        "Wpisane": _liczba(r["wpisane"]),
                        "v3a": _liczba(r["v3a"]),
                        "v3b": _liczba(r["v3b"]),
                        "v3b bliżej niż dokument": "tak" if r["v3b_blizej"] else "nie",
                    }
                    for r in w["T4"]["klipy"]
                ]
            )
        )
    )
    cz.append(
        f"\nv3b bliżej w {w['T4']['blizej']} z {w['T4']['razem']}; próg obalenia: mniej niż 3/4; "
        f"werdykt: {_werdykt(w['T4']['obalil'])}\n"
    )
    cz.append("\n## T5: werdykty T1-T3 przy NMS 0,8\n")
    cz.append(f"Inne werdykty: {', '.join(w['T5']['rozne']) or 'żaden'}; werdykt: {_werdykt(w['T5']['obalil'])}\n")
    if w["T0"]["uruchomiony"]:
        cz.append("\n## T0: licznik na żywo (detektor przez kontrakt) a ocena z zapisanych ramek\n")
        cz.append(
            tabela_md(
                pd.DataFrame(
                    [
                        {
                            "Klip": p["id_klipu"],
                            "Klasa": p["klasa"],
                            "Prawda": _liczba(p["prawda"]),
                            "Unikalne id: na żywo / z zapisu": f"{p['zywo_unikalne_id']} / {p['zapis_unikalne_id']}",
                            "Saldo: na żywo / z zapisu": f"{p['zywo_saldo']} / {p['zapis_saldo']}",
                        }
                        for p in w["T0"]["porownanie"]
                    ]
                )
            )
        )
        cz.append(f"\nWerdykt T0: {_werdykt(w['T0']['obalil'])}; nagrania: {', '.join(w['T0']['nagrania'])}\n")
    cz.append("\n## Klipy po kolei (NMS 0,5)\n")
    cz.append(
        tabela_md(
            pd.DataFrame(
                {
                    "Klip": klipy["id_klipu"],
                    "Typ": klipy["typ"],
                    "Oświetlenie": klipy["oswietlenie"],
                    "Palety: prawda": [_liczba(v) for v in klipy["palety_gt"]],
                    "v3a": [_liczba(v) for v in wyniki["paleta_v3a"]],
                    "v3b": [_liczba(v) for v in wyniki["paleta_v3b"]],
                    "dokument": [_liczba(v) for v in klipy["palety_wg_dokumentu"]],
                    "Kartony: prawda": [_liczba(v) for v in klipy["kartony_gt"]],
                    "v3a ": [_liczba(v) for v in wyniki["karton_v3a"]],
                    "v3b ": [_liczba(v) for v in wyniki["karton_v3b"]],
                    "dokument ": [_liczba(v) for v in klipy["kartony_wg_dokumentu"]],
                }
            )
        )
    )
    return "\n".join(cz) + "\n"


# --------------------------------------------------------------------------------------------------------------------
# Główny przebieg
# --------------------------------------------------------------------------------------------------------------------


def werdykty(ocena: dict) -> dict[str, bool]:
    return {f"{t}_{kl}": ocena[t][kl]["obalil"] for t in ("T1", "T2", "T3") for kl in KLASY_LICZONE}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--bez-wideo", action="store_true", help="bez nagrań pokazowych i bez T0")
    args = parser.parse_args()

    ustawienia = Ustawienia()
    klipy = klipy_walidacji()
    wyniki = {iou: policz_walidacje(klipy, iou, ustawienia) for iou in (IOU_GLOWNE, IOU_T5)}
    oceny = {iou: ocen(klipy, w, ustawienia.min_dlugosc_toru) for iou, w in wyniki.items()}
    w_glowne, w_t5 = werdykty(oceny[IOU_GLOWNE]), werdykty(oceny[IOU_T5])
    rozne = [k for k in w_glowne if w_glowne[k] != w_t5[k]]
    w = {
        "data": date.today().isoformat(),
        "wersja_detektora": WERSJA_DETEKTORA,
        "ustawienia": asdict(ustawienia),
        "klipy": int(len(klipy)),
        "oceny": {f"nms_{iou}": o for iou, o in oceny.items()},
        "T4": t4(klipy, wyniki[IOU_GLOWNE]),
        "T5": {"rozne": rozne, "obalil": bool(rozne)},
        "T0": t0(klipy, wyniki[IOU_GLOWNE], args.bez_wideo),
        "klipy_szczegoly": {
            f"nms_{iou}": pd.concat(
                [klipy[["id_klipu", "typ", "palety_gt", "kartony_gt"]], df.drop(columns="id_klipu")], axis=1
            ).to_dict(orient="records")
            for iou, df in wyniki.items()
        },
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    SCIEZKA_TABEL.write_text(tabele(w, klipy, wyniki[IOU_GLOWNE]), encoding="utf-8")
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
