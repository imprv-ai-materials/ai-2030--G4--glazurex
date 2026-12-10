"""Zapis ocenionych wersji detektora przy doku w MLflow: eksperyment `detektor_dok`, przebieg o nazwie katalogu wersji.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), wersja musi mieć
zapisane artefakty, a wyniki oceny muszą być aktualne (`evals/porownanie.py`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow                    # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.zapis_mlflow --wersja v2c_grupowy

Liczby bierzemy z `wyniki_porownanie.json` i z `artefakty.json` wersji, więc MLflow pokazuje to samo co raport
(docs/c4_detektor_v2.md), `evals/porownanie.md` obok i `evals/porownanie.md` w katalogu głównym. Metryki
`<zbiór oceny>/…` pochodzą z oceny na tym zbiorze (porównujemy tylko metryki z tym samym przedrostkiem), `walidacja/…`
to najlepsza epoka na walidacji zbioru wersji, `ziarno_1/…` drugi przebieg uczenia, `epoka/…` przebieg uczenia (krok =
numer epoki). Tag `sprawdzian/<nazwa>` to werdykt sprawdzianu. Kopia artefaktów wersji trafia pod `model/`. Tag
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
WERSJE = {
    "v2a_zespol": "Liczenie palet v2a",
    "v2b_losowy": "Liczenie palet v2b",
    "v2c_grupowy": "Liczenie palet v2c",
}
SPRAWDZIANY_WERSJI = {
    "v2a_zespol": ("D1", "D2", "D3", "D4"),
    "v2b_losowy": ("D4", "D5"),
    "v2c_grupowy": ("D1", "D2", "D3", "D4", "D5"),
}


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


def zapis_wersji(wersja: str) -> dict:
    katalog = KATALOG_MODELU / "versions" / wersja
    opis = _czytaj(katalog / "artefakty.json")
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
    tagi = {
        f"sprawdzian/{s}": wyniki["sprawdziany"][s]["werdykt"]
        for s in SPRAWDZIANY_WERSJI[wersja]
        if s in wyniki["sprawdziany"]
    }
    parametry = {
        "architektura": opis["architektura"],
        "wagi_startowe": opis["wagi_startowe"]["plik"],
        "wagi_startowe_sha256": opis["wagi_startowe"]["sha256"],
        "zbior": opis["zbior"]["nazwa"],
        "ramki": opis["zbior"]["ramki"],
        "podzial": opis["zbior"]["podzial"],
        **{f"zbior/klatki/{c}": n for c, n in opis["zbior"]["klatki"].items()},
        **{f"zbior/nagrania/{c}": n for c, n in opis["zbior"]["nagrania"].items()},
        **{f"uczenie/{k}": v for k, v in opis["uczenie"].items() if k not in ("sekundy",) and not k.startswith("map")},
        **{f"biblioteki/{k}": v for k, v in opis["biblioteki"].items()},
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
        "pliki": [WYNIKI_POROWNANIA, KATALOG / "porownanie.md"],
        "model": model,
    }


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
        "raport": RAPORT,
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
