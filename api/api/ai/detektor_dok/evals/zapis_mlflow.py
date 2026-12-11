"""Zapis ocenionych wersji detektora przy doku w MLflow: eksperyment `detektor_dok`, przebieg o nazwie katalogu wersji.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), wersja musi mieć
zapisane artefakty, a wyniki oceny muszą być aktualne (`evals/porownanie.py`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow                    # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v2c_grupowy

Liczby bierzemy z `wyniki_porownanie.json` i z `artefakty.json` wersji, więc MLflow pokazuje to samo co raport
(docs/c4_detektor_v2.md), `evals/porownanie.md` obok i `evals/porownanie.md` w katalogu głównym. Metryki
`<zbiór oceny>/…` pochodzą z oceny na tym zbiorze (porównujemy tylko metryki z tym samym przedrostkiem), `walidacja/…`
to najlepsza epoka na walidacji zbioru wersji, `ziarno_1/…` drugi przebieg uczenia, `epoka/…` przebieg uczenia (krok =
numer epoki), `liczenie/…` progi pod liczbę obiektów (`wyniki_c4_progi.json`), `licznik_naiwny/…` naiwne liczniki
na klipach walidacyjnych (`wyniki_c4_liczenie.json`, docs/c4_liczenie.md), `licznik/…` licznik ze śledzeniem v3a i v3b
(`wyniki_c4_licznik.json`, docs/c4_licznik.md), `edge/…` moduł przy doku (v4_onnx: FPS całej ścieżki, błąd
liczenia co 1 i co 2 klatkę, `wyniki_c4_edge.json`, docs/c4_edge.md), `dok_serwis/…` serwis modułu przy doku
(FPS przy 2 operacjach, reguła niezgodności, `wyniki_c4_dok_serwis.json`, docs/c4_dok_serwis.md), `wms/…` skutek
dla WMS na 200 operacjach i efekt w PLN (`wyniki_c4_wms.json`, docs/c4_wms.md). Tag
`sprawdzian/<nazwa>` to werdykt sprawdzianu. Kopia artefaktów wersji trafia pod `model/`. Tag
`wyniki_sha256` (skrót plików wyników i modelu) sprawia, że ponowne uruchomienie z tymi samymi plikami niczego nie
dubluje. Nowa wersja potrzebuje wpisu w `WERSJE` tutaj i w `OCENY` w `porownanie.py` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow

EKSPERYMENT = "detektor_dok"
KATALOG = Path(__file__).resolve().parent
KATALOG_MODELU = KATALOG.parent
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"
RAPORT = "docs/c4_detektor_v2.md"
RAPORTY = {"v4_onnx": "docs/c4_edge.md"}
WERSJE = {
    "v2a_zespol": "Liczenie palet v2a",
    "v2b_losowy": "Liczenie palet v2b",
    "v2c_grupowy": "Liczenie palet v2c",
    "v2d_augmentacja": "Liczenie palet v2d",
    "v4_onnx": "Liczenie palet v4",
}
SPRAWDZIANY_WERSJI = {
    "v2a_zespol": ("D1", "D2", "D3", "D4"),
    "v2b_losowy": ("D4", "D5"),
    "v2c_grupowy": ("D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"),
    "v2d_augmentacja": ("D4", "D6", "D7", "D8"),
    "v4_onnx": ("D4", "D9"),
}
WYNIKI_EDGE = KATALOG / "wyniki_c4_edge.json"
WYNIKI_DOK_SERWIS = KATALOG / "wyniki_c4_dok_serwis.json"
WYNIKI_WMS = KATALOG / "wyniki_c4_wms.json"
WYNIKI_PROGOW = KATALOG / "wyniki_c4_progi.json"
WYNIKI_LICZENIA = KATALOG / "wyniki_c4_liczenie.json"
WYNIKI_LICZNIKA = KATALOG / "wyniki_c4_licznik.json"


def z_progow(wersja: str) -> tuple[dict[str, float], dict[str, str], dict[str, object], list[Path]]:
    """Wybrane progi (parametry), błąd liczby obiektów (metryki) i sprawdziany P1-P4 z `wyniki_c4_progi.json`."""
    if not WYNIKI_PROGOW.exists():
        return {}, {}, {}, []
    wyniki = _czytaj(WYNIKI_PROGOW)
    if wersja not in wyniki:
        return {}, {}, {}, []
    w = wyniki[wersja]
    parametry = {
        "progi/tryb": w["wybor"]["tryb"],
        "progi/iou_nms": w["wybor"]["iou"],
        **{f"progi/pewnosc/{kl}": v for kl, v in w["wybor"]["progi"].items()},
    }
    metryki = {}
    for zbior in ("walidacja", "test_grupowy_v2", "test_noc"):
        for ustawienia in ("wybrane", "domyslne", "stala"):
            if zbior in w:
                for miara, v in w[zbior][ustawienia].items():
                    metryki[f"liczenie/{zbior}/{ustawienia}/mae_{miara}"] = v
    tagi = {f"sprawdzian/{s}": w[s]["werdykt"] for s in ("P1", "P2", "P3", "P4") if s in w}
    return metryki, tagi, parametry, [WYNIKI_PROGOW, KATALOG / "tabele_c4_progi.md"]


def z_liczenia(wersja: str) -> tuple[dict[str, float], dict[str, str], list[Path]]:
    """Naiwne liczniki na klipach walidacyjnych (metryki) i sprawdziany L1-L4 z `wyniki_c4_liczenie.json`."""
    if not WYNIKI_LICZENIA.exists():
        return {}, {}, []
    w = _czytaj(WYNIKI_LICZENIA)
    if w["wersja_detektora"] != wersja:
        return {}, {}, []
    metryki, tagi = {}, {}
    for ustawienie, ocena in w["oceny"].items():
        for klasa, liczniki in ocena["bledy"].items():
            for licznik, b in liczniki.items():
                for miara in ("mae", "mape", "sredni_blad_ze_znakiem"):
                    metryki[f"licznik_naiwny/klipy_walidacja/{ustawienie}/{klasa}/{licznik}/{miara}"] = b[miara]
        if ustawienie == "domyslne":
            for test in ("L1", "L2"):
                for klasa, liczniki in ocena[test].items():
                    for licznik, r in liczniki.items():
                        tagi[f"sprawdzian/{test}_{klasa}_{licznik}"] = "obalił" if r["obalil"] else "nie obalił"
            for klasa, r in ocena["L3"].items():
                tagi[f"sprawdzian/L3_{klasa}"] = "obalił" if r["obalil"] else "nie obalił"
    tagi["sprawdzian/L4"] = "obalił" if w["L4"]["obalil"] else "nie obalił"
    return metryki, tagi, [WYNIKI_LICZENIA, KATALOG / "tabele_c4_liczenie.md"]


WYNIKI_LICZNIKA_V3 = KATALOG / "wyniki_c4_licznik_v3_test.json"
STROJENIE_LICZNIKA_V3 = KATALOG / "wyniki_c4_licznik_v3_strojenie.json"


def z_licznika_v3(wersja: str) -> tuple[dict[str, float], dict[str, str], dict[str, object], list[Path]]:
    """Liczenie palet v3 strojone (walidacja) i ocena końcowa na 160 klipach testowych (`wyniki_c4_licznik_v3_*`)."""
    if not (WYNIKI_LICZNIKA_V3.exists() and STROJENIE_LICZNIKA_V3.exists()):
        return {}, {}, {}, []
    st, test = _czytaj(STROJENIE_LICZNIKA_V3), _czytaj(WYNIKI_LICZNIKA_V3)
    if st["wersja_detektora"] != wersja or "miary" not in test:
        return {}, {}, {}, []
    metryki, tagi, parametry = {}, {}, {}
    for licznik, w in st["wybor"].items():
        for kl, v in w["mae_walidacji"].items():
            metryki[f"licznik_v3/walidacja/{kl}/{licznik}/mae"] = v
        for k, v in w["ustawienia"].items():
            parametry[f"licznik_v3/{licznik}/{k}"] = v
    for m in test["miary"]:
        for miara in ("mae", "dokladnie", "blad_do_1", "sredni_blad_ze_znakiem"):
            metryki[f"licznik_v3/test/{m['pora']}/{m['klasa']}/{m['licznik']}/{miara}"] = m[miara]
    for nazwa, s in test["sprawdziany"].items():
        if "obalil" in s:
            tagi[f"sprawdzian/{nazwa}"] = "obalił" if s["obalil"] else "nie obalił"
        else:
            for kl, r in s.items():
                tagi[f"sprawdzian/{nazwa}_{kl}"] = "obalił" if r["obalil"] else "nie obalił"
    pliki = [STROJENIE_LICZNIKA_V3, WYNIKI_LICZNIKA_V3, KATALOG / "tabele_c4_licznik_v3.md"]
    przyczyny = KATALOG / "wyniki_c4_licznik_v3_przyczyny.json"
    return metryki, tagi, parametry, pliki + ([przyczyny] if przyczyny.exists() else [])


def z_licznika(wersja: str) -> tuple[dict[str, float], dict[str, str], list[Path]]:
    """Licznik ze śledzeniem (v3a, v3b) na klipach walidacyjnych i sprawdziany T0-T5 z `wyniki_c4_licznik.json`."""
    if not WYNIKI_LICZNIKA.exists():
        return {}, {}, []
    w = _czytaj(WYNIKI_LICZNIKA)
    if w["wersja_detektora"] != wersja:
        return {}, {}, []
    metryki, tagi = {}, {}
    for nms, ocena in w["oceny"].items():
        for klasa, liczniki in ocena["bledy"].items():
            for licznik, b in liczniki.items():
                for miara in ("mae", "mape", "sredni_blad_ze_znakiem", "dokladnie"):
                    if miara in b:
                        metryki[f"licznik/klipy_walidacja/{nms}/{klasa}/{licznik}/{miara}"] = b[miara]
        if nms == "nms_0.5":
            for test in ("T1", "T2", "T3"):
                for klasa, r in ocena[test].items():
                    tagi[f"sprawdzian/{test}_{klasa}"] = "obalił" if r["obalil"] else "nie obalił"
    for test in ("T0", "T4", "T5"):
        if "obalil" in w[test]:
            tagi[f"sprawdzian/{test}"] = "obalił" if w[test]["obalil"] else "nie obalił"
    return metryki, tagi, [WYNIKI_LICZNIKA, KATALOG / "tabele_c4_licznik.md"]


def _czytaj(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def metryki_oceny(przedrostek: str, o: dict, przedzialy: dict | None) -> dict[str, float]:
    metryki = {f"{przedrostek}/{k}": o[k] for k in ("map50", "map50_95", "precyzja", "czulosc")}
    for klasa, d in o["klasy"].items():
        for miara, wartosc in d.items():
            metryki[f"{przedrostek}/{miara}/{klasa}"] = wartosc
    for miara, p in (przedzialy or {}).items():
        nazwa = miara.replace("/", "_")
        metryki[f"{przedrostek}/{nazwa}/przedzial_95_od"] = p["od"]
        metryki[f"{przedrostek}/{nazwa}/przedzial_95_do"] = p["do"]
    return {k: float(v) for k, v in metryki.items() if v == v}


def z_edge() -> tuple[dict[str, float], dict[str, str], dict[str, object], list[Path]]:
    """Moduł przy doku (v4_onnx): FPS całej ścieżki, błąd liczenia i sprawdziany E1-E9 z `wyniki_c4_edge.json`."""
    if not WYNIKI_EDGE.exists():
        return {}, {}, {}, []
    w = _czytaj(WYNIKI_EDGE)
    metryki, tagi = {}, {}
    przebiegi = {}
    if "sciezka" in w:
        przebiegi |= {f"sciezka/co_{c}": w["sciezka"][f"co_{c}"]["podsumowanie"] for c in (1, 2)}
    if "watki" in w:
        przebiegi |= {f"watki/{k}": v["podsumowanie"] for k, v in w["watki"].items()}
    if "dwa_doki" in w:
        przebiegi |= {
            f"dwa_doki/co_{c}/{x['strumien']}": x["podsumowanie"] for c in (1, 2) for x in w["dwa_doki"][f"co_{c}"]
        }
    if "pytorch" in w:
        przebiegi["pytorch_cpu/co_1"] = w["pytorch"]["podsumowanie"]
    for nazwa, p in przebiegi.items():
        metryki[f"edge/{nazwa}/fps"] = p["fps"]
        metryki[f"edge/{nazwa}/fps_najwolniejszego_klipu"] = p["fps_najwolniejszego_klipu"]
        metryki[f"edge/{nazwa}/ms_klatki_p99"] = p["ms_klatki"]["p99"]
    for nazwa, m in w.get("wiernosc", {}).get("liczenie", {}).items():
        for kl in ("paleta", "karton"):
            metryki[f"edge/liczenie/{nazwa}/{kl}/mae"] = m[kl]["mae"]
        metryki[f"edge/liczenie/{nazwa}/blad_operacji"] = m["blad_operacji"]
    spr = {
        **w.get("sprawdziany_czasu", {}),
        **{k: w["wiernosc"][k] for k in ("E1", "E2", "E5", "E6") if "wiernosc" in w},
    }
    for nazwa, v in spr.items():
        tagi[f"sprawdzian/{nazwa}"] = "obalił" if v["obalil"] else "nie obalił"
    tagi["sprawdzian/tensorrt_fp16"] = "nie policzono: brak GPU NVIDIA"
    parametry = {f"edge/srodowisko/{k}": v for k, v in w.get("srodowisko", {}).items()}
    pliki = [WYNIKI_EDGE, KATALOG / "tabele_c4_edge.md"]
    if WYNIKI_DOK_SERWIS.exists():
        d = _czytaj(WYNIKI_DOK_SERWIS)
        s = d.get("sprawdziany", {})
        if "K3" in s:
            metryki["dok_serwis/fps_min_2_operacje"] = s["K3"]["fps_min"]
            metryki["dok_serwis/fps_mediana_2_operacje"] = s["K3"]["fps_mediana"]
        for nazwa in ("K4", "K5"):
            if nazwa in s and s[nazwa].get("udzial_trafnych") is not None:
                metryki[f"dok_serwis/{nazwa}/oznaczone"] = s[nazwa]["oznaczone"]
                metryki[f"dok_serwis/{nazwa}/udzial_trafnych"] = s[nazwa]["udzial_trafnych"]
        for nazwa, v in s.items():
            tagi[f"sprawdzian/{nazwa}"] = "obalił" if v["obalil"] else "nie obalił"
        if "regula" in d:
            parametry["dok_serwis/prog_niezgodnosci_sztuk"] = d["regula"]["prog_sztuk"]
        pliki += [WYNIKI_DOK_SERWIS, KATALOG / "tabele_c4_dok_serwis.md"]
    if WYNIKI_WMS.exists():
        d = _czytaj(WYNIKI_WMS)
        if "porownanie" in d:
            m = d["porownanie"]["wszystkie"]
            for k in (
                "zgloszenia",
                "zgloszenia_prawdziwe",
                "falszywe_alarmy",
                "pominiete",
                "licznik_zly",
                "magazynier_zly",
            ):
                metryki[f"wms/{k}"] = m[k]
            for nazwa, v in d["porownanie"]["sprawdziany"].items():
                tagi[f"sprawdzian/{nazwa}"] = "obalił" if v["obalil"] else "nie obalił"
        if "efekt" in d:
            for wariant in ("A", "B"):
                r = d["efekt"][f"wariant_{wariant}"]
                metryki[f"wms/pln/{wariant}/korzysc_roczna"] = r["korzysc_roczna_pln"]
                metryki[f"wms/pln/{wariant}/zwrot_miesiecy"] = r["zwrot_miesiecy"]
            for nazwa, v in d["efekt"]["sprawdziany"].items():
                tagi[f"sprawdzian/{nazwa}"] = "obalił" if v["obalil"] else "nie obalił"
        pliki += [WYNIKI_WMS, KATALOG / "tabele_c4_wms.md"]
    return metryki, tagi, parametry, pliki


def zapis_wersji_onnx(wersja: str) -> dict:
    """Wersja wyeksportowana (bez uczenia): opis eksportu, ocena na teście i pomiary modułu przy doku."""
    katalog = KATALOG_MODELU / "versions" / wersja
    opis = _czytaj(katalog / "artefakty.json")
    wyniki = _czytaj(WYNIKI_POROWNANIA)
    metryki: dict[str, float] = {"model/rozmiar_bajtow": float(sum(opis["rozmiar_bajtow"].values()))}
    for k, o in wyniki["oceny"].items():
        nazwa_wersji, zbior_oceny = k.split("/")
        if nazwa_wersji == wersja:
            metryki |= metryki_oceny(zbior_oceny, o, wyniki["sprawdziany"]["przedzialy_95"].get(k))
    metryki_edge, tagi_edge, parametry_edge, pliki_edge = z_edge()
    metryki |= metryki_edge
    tagi = tagi_edge | {
        f"sprawdzian/{s}": wyniki["sprawdziany"][s]["werdykt"]
        for s in SPRAWDZIANY_WERSJI[wersja]
        if s in wyniki["sprawdziany"]
    }
    parametry = {
        "zrodlo": opis["zrodlo"]["wersja"],
        "zrodlo_sha256": opis["zrodlo"]["sha256"],
        "wejscie": "x".join(str(d) for d in opis["wejscie"]["ksztalt"]),
        "wyjscie": "x".join(str(d) for d in opis["wyjscie"]["ksztalt"]),
        "nms": f"IoU {opis['nms']['iou']}, najwyżej {opis['nms']['maks_ramek']} ramek, {opis['nms']['gdzie']}",
        "eksport": opis["eksport"]["narzedzie"],
        "opset": ", ".join(f"{o['domena']} {o['wersja']}" for o in opis["eksport"]["opset"]),
        **{f"biblioteki/{k}": v for k, v in opis["biblioteki"].items()},
        **parametry_edge,
    }
    return {
        "nazwa_w_porownaniu": f"{WERSJE[wersja]} (`{wersja}`)",
        "opis": opis["opis"],
        "parametry": parametry,
        "metryki": metryki,
        "historia": [],
        "tagi": tagi,
        "pliki": [WYNIKI_POROWNANIA, KATALOG / "porownanie.md", *pliki_edge],
        "model": [katalog / "artefakty.json", *(katalog / "artefakty" / p for p in opis["pliki"])],
    }


def zapis_wersji(wersja: str) -> dict:
    katalog = KATALOG_MODELU / "versions" / wersja
    opis = _czytaj(katalog / "artefakty.json")
    if "uczenie" not in opis:
        return zapis_wersji_onnx(wersja)
    wyniki = _czytaj(WYNIKI_POROWNANIA)
    metryki: dict[str, float] = {
        "walidacja/map50": opis["uczenie"]["map50_walidacji_najlepszej"],
        "walidacja/map50_95": opis["uczenie"]["map50_95_walidacji_najlepszej"],
        "walidacja/najlepsza_epoka": opis["uczenie"]["najlepsza_epoka"],
        "uczenie/sekundy": opis["uczenie"]["sekundy"],
    }
    for k, o in wyniki["oceny"].items():
        nazwa_wersji, zbior_oceny = k.split("/")
        if nazwa_wersji == wersja:
            metryki |= metryki_oceny(zbior_oceny, o, wyniki["sprawdziany"]["przedzialy_95"].get(k))
        elif nazwa_wersji == f"{wersja}_ziarno_1":
            metryki |= metryki_oceny(f"ziarno_1/{zbior_oceny}", o, wyniki["sprawdziany"]["przedzialy_95"].get(k))
    metryki_progow, tagi_progow, parametry_progow, pliki_progow = z_progow(wersja)
    metryki |= metryki_progow
    metryki_liczenia, tagi_liczenia, pliki_liczenia = z_liczenia(wersja)
    metryki |= metryki_liczenia
    metryki_licznika, tagi_licznika, pliki_licznika = z_licznika(wersja)
    metryki_v3, tagi_v3, parametry_v3, pliki_v3 = z_licznika_v3(wersja)
    metryki |= metryki_v3
    metryki |= metryki_licznika
    tagi = (
        tagi_progow
        | tagi_liczenia
        | tagi_licznika
        | tagi_v3
        | {
            f"sprawdzian/{s}": wyniki["sprawdziany"][s]["werdykt"]
            for s in SPRAWDZIANY_WERSJI[wersja]
            if s in wyniki["sprawdziany"]
        }
    )
    parametry = {
        "architektura": opis["architektura"],
        "wagi_startowe": opis["wagi_startowe"]["plik"],
        "wagi_startowe_sha256": opis["wagi_startowe"]["sha256"],
        "zbior": opis["zbior"]["nazwa"],
        "ramki": opis["zbior"]["ramki"],
        "podzial": opis["zbior"]["podzial"],
        **{f"zbior/klatki/{c}": n for c, n in opis["zbior"]["klatki"].items()},
        **{f"zbior/nagrania/{c}": n for c, n in opis["zbior"]["nagrania"].items()},
        **{
            f"uczenie/{k}": v
            for k, v in opis["uczenie"].items()
            if k not in ("sekundy", "albumentations") and not k.startswith("map")
        },
        "uczenie/albumentations": _albumentations(opis["uczenie"].get("albumentations")),
        **{f"biblioteki/{k}": v for k, v in opis["biblioteki"].items()},
        **parametry_progow,
        **parametry_v3,
    }
    artefakty = katalog / "artefakty"
    model = [katalog / "artefakty.json", *(artefakty / p for p in ("best.pt", "results.csv", "args.yaml"))]
    ziarno_1 = artefakty / "ziarno_1"
    if ziarno_1.exists():
        model += [ziarno_1 / p for p in ("artefakty.json", "best.pt", "results.csv", "args.yaml")]
    return {
        "nazwa_w_porownaniu": f"{WERSJE[wersja]} (`{wersja}`)",
        "opis": opis["opis"],
        "parametry": parametry,
        "metryki": metryki,
        "historia": opis["historia"],
        "tagi": tagi,
        "pliki": [
            WYNIKI_POROWNANIA,
            KATALOG / "porownanie.md",
            *pliki_progow,
            *pliki_liczenia,
            *pliki_licznika,
            *pliki_v3,
        ],
        "model": model,
    }


def _albumentations(opis: object) -> str:
    """Nazwy przekształceń Albumentations z `artefakty.json` (pełny opis jest w artefakcie wersji)."""
    if isinstance(opis, list):
        return ", ".join(t["__class_fullname__"].rsplit(".", 1)[-1] for t in opis)
    return str(opis or "domyślne Ultralytics")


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


def zapisz(wersja: str, adres: str | None = None, katalog_artefaktow: Path | None = None) -> tuple[str, bool]:
    """Zapisuje wersję jako przebieg o nazwie `wersja`; zwraca (id przebiegu, czy powstał nowy)."""
    if wersja not in WERSJE:
        raise KeyError(f"Nie znam wersji {wersja}. Znane: {', '.join(WERSJE)}")
    zapis = zapis_wersji(wersja)
    skrot = _skrot([*zapis["pliki"], *zapis["model"]])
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
        "nazwa_w_porownaniu": zapis["nazwa_w_porownaniu"],
        "raport": RAPORTY.get(wersja, RAPORT),
        "aktywna_w_current_yaml": "tak" if _aktywna_wersja() == wersja else "nie",
        "wyniki_sha256": skrot,
        "git_commit": _git_commit(),
        **zapis["tagi"],
    }
    with mlflow.start_run(experiment_id=id_eksperymentu, run_name=wersja, tags=tagi, description=zapis["opis"]) as run:
        mlflow.log_params(zapis["parametry"])
        mlflow.log_metrics(zapis["metryki"])
        for epoka in zapis["historia"]:
            mlflow.log_metrics(
                {f"epoka/{k}": float(v) for k, v in epoka.items() if isinstance(v, (int, float)) and k != "epoka"},
                step=int(epoka["epoka"]),
            )
        for plik in zapis["pliki"]:
            mlflow.log_artifact(str(plik), artifact_path="wyniki")
        for plik in zapis["model"]:
            sciezka = "model/ziarno_1" if plik.parent.name == "ziarno_1" else "model"
            mlflow.log_artifact(str(plik), artifact_path=sciezka)
        return run.info.run_id, True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Zapis wersji detektora przy doku w MLflow (eksperyment detektor_dok)."
    )
    parser.add_argument(
        "--wersja", action="append", choices=list(WERSJE), help="katalog z versions/; domyślnie wszystkie"
    )
    for wersja in parser.parse_args().wersja or list(WERSJE):
        id_przebiegu, nowy = zapisz(wersja)
        print(f"{wersja}: {'zapisano przebieg' if nowy else 'już był przebieg'} {id_przebiegu}")


if __name__ == "__main__":
    main()
