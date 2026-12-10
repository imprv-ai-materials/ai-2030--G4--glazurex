"""Zapis ocenionych wersji Wad płytek w MLflow: eksperyment `wady`, przebieg o nazwie katalogu z `versions/`.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), wersja musi mieć
zapisane artefakty, a pliki wyników oceny muszą być aktualne (`evals/porownanie.py`; dla `v1_transfer` także
`evals/c3_v1_transfer.py`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow                       # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v1_linear_probe

Liczby bierzemy z plików wyników oceny i z `artefakty.json` wersji, więc MLflow pokazuje to samo co raporty,
`evals/porownanie.md` obok i `evals/porownanie.md` w katalogu głównym. Metryki `walidacja/*` pochodzą ze wspólnej
walidacji (`evals/podzial_walidacji.json`), a `test_A/*` (i kolejne zbiory testowe) z `wyniki_porownanie.json`; między
wersjami porównujemy tylko metryki z tym samym przedrostkiem. Tag `sprawdzian/<zbiór>/<nazwa>` to werdykt sprawdzianu
z oceny na zbiorze testowym. `epoka/*` to przebieg uczenia (krok = numer epoki). Kopia artefaktów wersji trafia
pod `model/`. Przebieg dostaje tag `wyniki_sha256` (skrót plików wyników i modelu), więc ponowne uruchomienie z tymi
samymi plikami niczego nie dubluje. Nowa wersja potrzebuje własnej funkcji w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow

EKSPERYMENT = "wady"
KATALOG = Path(__file__).resolve().parent
KATALOG_MODELU = KATALOG.parent
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"
SWIATLA = {"zimne (linia 1)": "zimne", "ciepłe (linie 2, 3)": "cieple"}


@dataclass
class Zapis:
    nazwa_w_porownaniu: str
    opis: str
    raport: str
    parametry: dict[str, object]
    metryki: dict[str, float]
    metryki_epok: list[dict[str, float]] = field(default_factory=list)
    tagi: dict[str, str] = field(default_factory=dict)
    pliki: list[Path] = field(default_factory=list)
    model: list[Path] = field(default_factory=list)


def _czytaj(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def _werdykty(sprawdziany: dict) -> dict[str, str]:
    return {f"sprawdzian/{nazwa}": s["werdykt"] for nazwa, s in sorted(sprawdziany.items()) if "werdykt" in s}


def _liczba(x) -> bool:
    return x is not None and x == x


def metryki_porownania(przedrostek: str, m: dict) -> dict[str, float]:
    """Metryki jednej wersji na jednym zbiorze z `wyniki_porownanie.json` (miary, klasy, światła, przedziały 95%)."""
    metryki = {
        f"{przedrostek}/{k}": m[k] for k in ("trafnosc", "macro_f1", "recall_krytycznych", "odsetek_do_kontrolera")
    }
    metryki |= {f"{przedrostek}/czulosc/{k['klasa']}": k["czulosc"] for k in m["klasy"]}
    metryki |= {f"{przedrostek}/f1/{k['klasa']}": k["f1"] for k in m["klasy"]}
    for s in m["swiatla"]:
        nazwa = SWIATLA[s["swiatlo"]]
        for klucz in ("wady_nazwane_wada", "krytyczne_nazwane_wada", "ok_do_kontrolera"):
            metryki[f"{przedrostek}/{klucz}/{nazwa}"] = s[klucz]["wartosc"]
    for k in m.get("nowe_klasy", []):
        for miara in ("czulosc", "precyzja", "f1"):
            metryki[f"{przedrostek}/nowa_klasa/{k['klasa']}/{miara}"] = k[miara]
        metryki[f"{przedrostek}/nowa_klasa/{k['klasa']}/nazwane_wada"] = k["nazwane_wada"]["wartosc"]
        metryki[f"{przedrostek}/nowa_klasa/{k['klasa']}/ok_nazwane_ta_klasa"] = k["przewidziane_przy_ok"]["wartosc"]
    for klucz, (dol, gora) in m.get("przedzialy_95", {}).items():
        metryki[f"{przedrostek}/{klucz}/przedzial_95_od"] = dol
        metryki[f"{przedrostek}/{klucz}/przedzial_95_do"] = gora
    return {k: float(v) for k, v in metryki.items() if _liczba(v)}


def _z_porownania(wersja: str) -> tuple[dict[str, float], dict[str, str], list[Path]]:
    """Metryki, werdykty i pliki wersji z `wyniki_porownanie.json`: walidacja i każdy zbiór testowy."""
    if not WYNIKI_POROWNANIA.exists():
        return {}, {}, []
    wyniki = _czytaj(WYNIKI_POROWNANIA)
    metryki, tagi, pliki = {}, {}, []
    if wersja in wyniki.get("walidacja", {}):
        metryki |= metryki_porownania("walidacja", wyniki["walidacja"][wersja])
    for zbior, z in wyniki["zbiory"].items():
        if wersja not in z["wersje"]:
            continue
        metryki |= metryki_porownania(zbior, z["wersje"][wersja])
        for nazwa, s in z["sprawdziany"].get(wersja, {}).items():
            tagi[f"sprawdzian/{zbior}/{nazwa}"] = s["werdykt"]
        para = z["sprawdziany"].get("T3")
        if para and wersja in para["wersje"]:
            tagi[f"sprawdzian/{zbior}/T3"] = para["werdykt"]
        pliki += [KATALOG / "predykcje" / f"{wersja}_{zbior}.csv", KATALOG / "predykcje" / f"{wersja}_walidacja.csv"]
    if pliki:
        pliki += [WYNIKI_POROWNANIA, KATALOG / "porownanie.md", KATALOG / "tabele_porownanie.md"]
    return metryki, tagi, pliki


def _z_ziarna_1(wersja: str) -> tuple[dict[str, float], dict[str, str], list[Path]]:
    """Jak `_z_porownania` dla drugiego przebiegu wersji (klucz `<wersja>_ziarno_1`), z przedrostkiem `ziarno_1/`."""
    metryki, tagi, pliki = _z_porownania(f"{wersja}_ziarno_1")
    return (
        {f"ziarno_1/{k}": v for k, v in metryki.items()},
        {k.replace("sprawdzian/", "sprawdzian/ziarno_1/", 1): v for k, v in tagi.items()},
        pliki,
    )


def _z_ablacji() -> tuple[dict[str, str], list[Path]]:
    """Werdykty i pliki ablacji v2 (`c3_ablacja.py`), gdy jest policzona."""
    sciezka = KATALOG / "wyniki_c3_ablacja.json"
    if not sciezka.exists():
        return {}, []
    tagi = {f"sprawdzian/ablacja/{k}": v["werdykt"] for k, v in _czytaj(sciezka)["sprawdziany"].items()}
    return tagi, [sciezka, KATALOG / "tabele_c3_ablacja.md"]


def _parametry(opis: dict) -> dict[str, object]:
    return {
        "architektura": opis["architektura"],
        "wagi_startowe": opis["wagi_startowe"],
        "rozmiar_wejscia": opis["wejscie"]["rozmiar"],
        "augmentacja": opis["wejscie"]["augmentacja"],
        "podzial": opis["podzial"]["plik"],
        **{f"uczenie/{k}": v for k, v in opis["uczenie"].items() if k != "fazy"},
        **{f"uczenie/{f['faza']}/{k}": v for f in opis["uczenie"]["fazy"] for k, v in f.items() if k != "faza"},
    }


def zapis_v1_transfer() -> Zapis:
    katalog = KATALOG_MODELU / "versions" / "v1_transfer"
    opis = _czytaj(katalog / "artefakty.json")
    wyniki = _czytaj(KATALOG / "wyniki_c3_v1_transfer.json")
    m = wyniki["miary"]
    metryki = {
        "walidacja/trafnosc": m["trafnosc"],
        "walidacja/macro_f1": m["macro_f1"],
        "walidacja/trafnosc_zrownowazona": m["trafnosc_zrownowazona"],
        **{f"walidacja/czulosc/{k['klasa']}": k["czulosc"] for k in m["klasy"]},
        **{f"walidacja/precyzja/{k['klasa']}": k["precyzja"] for k in m["klasy"]},
    }
    for w in wyniki["wada_ok"]:
        nazwa = {"zimne (linia 1)": "zimne", "ciepłe (linie 2, 3)": "cieple", "razem": "razem"}[w["swiatlo"]]
        metryki[f"walidacja/czulosc_wad/{nazwa}"] = w["czulosc_wad"]
        metryki[f"walidacja/falszywe_alarmy/{nazwa}"] = w["falszywe_alarmy"]
        metryki[f"walidacja/krytyczne_uznane_za_ok/{nazwa}"] = w["krytyczne_uznane_za_ok"]
    metryki_testu, tagi_testu, pliki_testu = _z_porownania("v1_transfer")
    metryki_z1, tagi_z1, pliki_z1 = _z_ziarna_1("v1_transfer")
    tagi_ablacji, pliki_ablacji = _z_ablacji()
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_v1_transfer.md, docs/c3_test_a.md, docs/c3_skrot.md",
        parametry=_parametry(opis),
        metryki=metryki | metryki_testu | metryki_z1,
        metryki_epok=opis["historia"],
        tagi=_werdykty(wyniki["sprawdziany"]) | tagi_testu | tagi_z1 | tagi_ablacji,
        pliki=[
            KATALOG / "wyniki_c3_v1_transfer.json",
            KATALOG / "predykcje_v1_transfer_walidacja.csv",
            KATALOG / "podzial_walidacji.json",
            KATALOG_GLOWNY / "docs" / "img" / "c3_v1_krzywe.svg",
            *pliki_testu,
            *pliki_z1,
            *pliki_ablacji,
        ],
        model=[katalog / "artefakty.json", *sorted((katalog / "artefakty").glob("*.safetensors"))],
    )


def zapis_v1_linear_probe() -> Zapis:
    katalog = KATALOG_MODELU / "versions" / "v1_linear_probe"
    opis = _czytaj(katalog / "artefakty.json")
    metryki, tagi, pliki = _z_porownania("v1_linear_probe")
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_test_a.md",
        parametry=_parametry(opis),
        metryki=metryki,
        metryki_epok=opis["historia"],
        tagi=tagi,
        pliki=[KATALOG / "podzial_walidacji.json", *pliki],
        model=[katalog / "artefakty.json", *sorted((katalog / "artefakty").glob("*.safetensors"))],
    )


def zapis_v2_augmentacja() -> Zapis:
    katalog = KATALOG_MODELU / "versions" / "v2_augmentacja"
    opis = _czytaj(katalog / "artefakty.json")
    metryki, tagi, pliki = _z_porownania("v2_augmentacja")
    metryki_z1, tagi_z1, pliki_z1 = _z_ziarna_1("v2_augmentacja")
    tagi_ablacji, pliki_ablacji = _z_ablacji()
    metryki, tagi, pliki = metryki | metryki_z1, tagi | tagi_z1 | tagi_ablacji, pliki + pliki_z1 + pliki_ablacji
    sciezka_c3 = KATALOG / "wyniki_c3_v2_augmentacja.json"
    if sciezka_c3.exists():
        wyniki = _czytaj(sciezka_c3)
        tagi |= _werdykty(wyniki["sprawdziany"])
        pliki += [sciezka_c3, KATALOG / "tabele_c3_v2_augmentacja.md"]
    parametry = _parametry(opis) | {
        "normalizacja_koloru": opis["wejscie"]["normalizacja_koloru"],
        "probkowanie": opis["probkowanie"]["metoda"],
        **{f"augmentacja/{k}": str(v) for k, v in opis["augmentacja_parametry"].items()},
    }
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_v2_augmentacja.md, docs/c3_skrot.md",
        parametry=parametry,
        metryki=metryki,
        metryki_epok=opis["historia"],
        tagi=tagi,
        pliki=[KATALOG / "podzial_walidacji.json", *pliki],
        model=[katalog / "artefakty.json", *sorted((katalog / "artefakty").glob("*.safetensors"))],
    )


def zapis_v2_ablacji(wersja: str) -> Callable[[], Zapis]:
    """Wariant ablacji v2 (`versions/v2_ablacja_*`): metryki modelu z ziarnem 0 i (`ziarno_1/…`) z ziarnem 1."""

    def zapis() -> Zapis:
        katalog = KATALOG_MODELU / "versions" / wersja
        opis = _czytaj(katalog / "artefakty.json")
        metryki, tagi, pliki = _z_porownania(wersja)
        metryki_z1, tagi_z1, pliki_z1 = _z_ziarna_1(wersja)
        tagi_ablacji, pliki_ablacji = _z_ablacji()
        parametry = _parametry(opis) | {
            "normalizacja_koloru": opis["wejscie"]["normalizacja_koloru"],
            "probkowanie": opis["probkowanie"]["metoda"],
            **{f"konfiguracja/{k}": v for k, v in opis["konfiguracja"].items()},
        }
        return Zapis(
            nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
            opis=opis["opis"],
            raport="docs/c3_skrot.md",
            parametry=parametry,
            metryki=metryki | metryki_z1,
            metryki_epok=opis["historia"],
            tagi=tagi | tagi_z1 | tagi_ablacji,
            pliki=[KATALOG / "podzial_walidacji.json", *pliki, *pliki_z1, *pliki_ablacji],
            model=[
                katalog / "artefakty.json",
                *sorted((katalog / "artefakty").glob("*.safetensors")),
                katalog / "artefakty" / "ziarno_1" / "artefakty.json",
                *sorted((katalog / "artefakty" / "ziarno_1").glob("*.safetensors")),
            ],
        )

    return zapis


def zapis_v3(wersja: str) -> Callable[[], Zapis]:
    """Wersja active learningu (`versions/v3_*`): model po ostatniej rundzie z ziarnem 0 i (`ziarno_1/…`) z ziarnem 1.

    Epoki wszystkich rund idą jednym ciągiem kroków: krok = (runda − 1) × (epoki + 1) + epoka, gdzie epoka 0 to model
    przed douczaniem w tej rundzie (walidacja modelu startowego rundy).
    """

    def zapis() -> Zapis:
        katalog = KATALOG_MODELU / "versions" / wersja
        opis = _czytaj(katalog / "artefakty.json")
        metryki, tagi, pliki = _z_porownania(wersja)
        metryki_z1, tagi_z1, pliki_z1 = _z_ziarna_1(wersja)
        sciezka_al = KATALOG / "wyniki_c3_aktywne_uczenie.json"
        if sciezka_al.exists():
            tagi |= {
                f"sprawdzian/aktywne_uczenie/{k}": v["werdykt"] for k, v in _czytaj(sciezka_al)["sprawdziany"].items()
            }
            pliki += [sciezka_al, KATALOG / "tabele_c3_aktywne_uczenie.md"]
        na_runde = opis["uczenie"]["epoki"] + 1
        epoki = [
            {**e, "runda": r["runda"], "epoka": (r["runda"] - 1) * na_runde + e["epoka"]}
            for r in opis["przebieg_rund"]
            for e in r["historia"]
        ]
        parametry = {
            "strategia": opis["strategia"],
            "rundy": opis["rundy"],
            "model_startowy_rundy_1": "v2_augmentacja",
            "zdjecia_puli_z_klasa": opis["dane"]["pula"],
            **{f"uczenie/{k}": v for k, v in opis["uczenie"].items()},
        }
        z1 = katalog / "artefakty" / "ziarno_1"
        return Zapis(
            nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
            opis=opis["opis"],
            raport="docs/c3_aktywne_uczenie.md",
            parametry=parametry,
            metryki=metryki | metryki_z1,
            metryki_epok=epoki,
            tagi=tagi | tagi_z1,
            pliki=[KATALOG / "podzial_walidacji.json", *pliki, *pliki_z1],
            model=[
                katalog / "artefakty.json",
                *sorted((katalog / "artefakty").glob("*.safetensors")),
                z1 / "artefakty.json",
                *sorted(z1.glob("*.safetensors")),
            ],
        )

    return zapis


def zapis_v3_al() -> Zapis:
    """Wady płytek v3 z nową klasą `naklucie_szkliwa` (`versions/v3_al`): ziarno 0 i (`ziarno_1/…`) ziarno 1."""
    katalog = KATALOG_MODELU / "versions" / "v3_al"
    opis = _czytaj(katalog / "artefakty.json")
    metryki, tagi, pliki = _z_porownania("v3_al")
    metryki_z1, tagi_z1, pliki_z1 = _z_ziarna_1("v3_al")
    sciezka = KATALOG / "wyniki_c3_nowa_wada.json"
    if sciezka.exists():
        wyniki = _czytaj(sciezka)
        tagi |= {f"sprawdzian/nowa_wada/{k}": v["werdykt"] for k, v in wyniki["dane"]["sprawdziany"].items()}
        if wyniki.get("model"):
            tagi |= {f"sprawdzian/nowa_wada/{k}": v["werdykt"] for k, v in wyniki["model"]["sprawdziany"].items()}
        pliki += [sciezka, KATALOG / "tabele_c3_nowa_wada.md"]
    parametry = {
        "klasy": ", ".join(opis["klasy"]),
        "nowa_klasa": opis["nowa_klasa"],
        "model_startowy": opis["model_startowy"]["wersja"],
        "pula_nowa_klasa": opis["dane"]["pula_nowa_klasa"],
        "pula_stare_klasy": opis["dane"]["pula_stare_klasy"],
        "partie_walidacyjne_nowej": len(opis["dane"]["partie_walidacyjne_nowej"]),
        **{f"uczenie/{k}": v for k, v in opis["uczenie"].items() if k != "fazy"},
        **{f"uczenie/{f['faza']}/{k}": v for f in opis["uczenie"]["fazy"] for k, v in f.items() if k != "faza"},
    }
    z1 = katalog / "artefakty" / "ziarno_1"
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_nowa_wada.md",
        parametry=parametry,
        metryki=metryki | metryki_z1,
        metryki_epok=opis["historia"],
        tagi=tagi | tagi_z1,
        pliki=[KATALOG / "podzial_walidacji.json", *pliki, *pliki_z1],
        model=[
            katalog / "artefakty.json",
            *sorted((katalog / "artefakty").glob("*.safetensors")),
            z1 / "artefakty.json",
            *sorted(z1.glob("*.safetensors")),
        ],
    )


def zapis_v4_onnx() -> Zapis:
    """Wady płytek v4 (`versions/v4_onnx`): v3_al w ONNX; wybrany wariant i (`<wariant>/…`) drugi wariant.

    Metryki drugiego wariantu (klucz `v4_onnx_<wariant>` w `porownanie.py`) mają przedrostek `<wariant>/`, a rozmiar
    pliku i czas na zdjęcie obu wariantów pochodzą z `wyniki_c3_edge.json` (przedrostki `rozmiar/` i `czas/`).
    """
    katalog = KATALOG_MODELU / "versions" / "v4_onnx"
    opis = _czytaj(katalog / "artefakty.json")
    edge = _czytaj(KATALOG / "wyniki_c3_edge.json")
    wybrany = edge["decyzja"]
    drugi = next(w for w in ("fp32", "int8") if w != wybrany)
    metryki, tagi, pliki = _z_porownania("v4_onnx")
    m2, t2, p2 = _z_porownania(f"v4_onnx_{drugi}")
    metryki |= {f"{drugi}/{k}": v for k, v in m2.items()}
    tagi |= {k.replace("sprawdzian/", f"sprawdzian/{drugi}/", 1): v for k, v in t2.items()}
    for wariant in ("fp32", "int8"):
        metryki[f"rozmiar/{wariant}_bajty"] = edge["rozmiary_bajty"][f"onnx_{wariant}"]
        for czesc, c in edge["czasy"][f"onnx_{wariant}"].items():
            if isinstance(c, dict):
                metryki |= {f"czas/{wariant}/{czesc}/{k}": v for k, v in c.items()}
    tagi |= {f"sprawdzian/edge/{s['id']}": s["werdykt"] for s in edge["sprawdziany"]}
    tagi["wybrany_wariant"] = wybrany
    parametry = {
        "zrodlo": f"{opis['zrodlo']['wersja']}, ziarno {opis['zrodlo']['ziarno']}",
        "wejscie": "x".join(map(str, opis["wejscie"]["ksztalt"])),
        "przygotowanie": opis["wejscie"]["przygotowanie"],
        "eksporter": opis["eksport"]["eksporter"],
        "opset": opis["eksport"]["opset"][0]["wersja"],
        **{f"kwantyzacja/{k}": v for k, v in opis["kwantyzacja"].items()},
        **{f"kalibracja/{k}": v for k, v in opis["kalibracja"]["wg_warunkow"].items()},
        **{f"biblioteki/{k}": v for k, v in opis["biblioteki"].items()},
        "wybrany_wariant": wybrany,
    }
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_edge.md",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[
            KATALOG / "podzial_walidacji.json",
            KATALOG / "wyniki_c3_edge.json",
            KATALOG / "tabele_c3_edge.md",
            KATALOG / "c3_edge_walidacja.csv",
            *dict.fromkeys([*pliki, *p2]),
        ],
        model=[katalog / "artefakty.json", *sorted((katalog / "artefakty").glob("*.onnx"))],
    )


WERSJE = {
    "v1_transfer": zapis_v1_transfer,
    "v1_linear_probe": zapis_v1_linear_probe,
    "v2_augmentacja": zapis_v2_augmentacja,
    **{
        w: zapis_v2_ablacji(w)
        for w in ("v2_ablacja_1_normalizacja", "v2_ablacja_2_tlo", "v2_ablacja_3_barwa", "v2_ablacja_4_balans")
    },
    **{w: zapis_v3(w) for w in ("v3_aktywne_uczenie", "v3_kontrola_losowa")},
    "v3_al": zapis_v3_al,
    "v4_onnx": zapis_v4_onnx,
}


def zapisz(wersja: str, adres: str | None = None, katalog_artefaktow: Path | None = None) -> tuple[str, bool]:
    """Zapisuje wersję jako przebieg o nazwie `wersja`; zwraca (id przebiegu, czy powstał nowy)."""
    if wersja not in WERSJE:
        raise KeyError(f"Nie znam wersji {wersja}. Znane: {', '.join(WERSJE)}")
    zapis = WERSJE[wersja]()
    skrot = _skrot([*zapis.pliki, *zapis.model])
    id_eksperymentu = eksperyment(EKSPERYMENT, adres, katalog_artefaktow)
    juz_sa = mlflow.search_runs(
        experiment_ids=[id_eksperymentu],
        filter_string=f"tags.wersja = '{wersja}' and tags.wyniki_sha256 = '{skrot}'",
        output_format="list",
    )
    if juz_sa:
        return juz_sa[0].info.run_id, False
    tagi = {
        "wersja": wersja,
        "nazwa_w_porownaniu": zapis.nazwa_w_porownaniu,
        "raport": zapis.raport,
        "aktywna_w_current_yaml": "tak" if _aktywna_wersja() == wersja else "nie",
        "wyniki_sha256": skrot,
        "git_commit": _git_commit(),
        **zapis.tagi,
    }
    with mlflow.start_run(experiment_id=id_eksperymentu, run_name=wersja, tags=tagi, description=zapis.opis) as run:
        mlflow.log_params(zapis.parametry)
        mlflow.log_metrics({k: float(v) for k, v in zapis.metryki.items()})
        for epoka in zapis.metryki_epok:
            mlflow.log_metrics(
                {f"epoka/{k}": float(v) for k, v in epoka.items() if isinstance(v, (int, float)) and k != "epoka"},
                step=int(epoka["epoka"]),
            )
        for plik in zapis.pliki:
            mlflow.log_artifact(str(plik), artifact_path="wyniki")
        for plik in zapis.model:
            mlflow.log_artifact(str(plik), artifact_path="model")
        return run.info.run_id, True


def _skrot(pliki: list[Path]) -> str:
    h = hashlib.sha256()
    for plik in pliki:
        h.update(plik.read_bytes())
    return h.hexdigest()


def _aktywna_wersja() -> str | None:
    for linia in (KATALOG_MODELU / "current.yaml").read_text(encoding="utf-8").splitlines():
        if linia.startswith("version:"):
            wartosc = linia.split(":", 1)[1].split("#")[0].strip()
            return None if wartosc in ("", "null", "~") else wartosc
    return None


def _git_commit() -> str:
    try:
        wynik = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=KATALOG_GLOWNY, capture_output=True, text=True, check=True, timeout=10
        )
        return wynik.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "nieznany"


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapis wersji Wad płytek w MLflow (eksperyment wady).")
    parser.add_argument(
        "--wersja", action="append", choices=list(WERSJE), help="katalog z versions/; domyślnie wszystkie"
    )
    for wersja in parser.parse_args().wersja or list(WERSJE):
        id_przebiegu, nowy = zapisz(wersja)
        print(f"{wersja}: {'zapisano przebieg' if nowy else 'już był przebieg'} {id_przebiegu}")


if __name__ == "__main__":
    main()
