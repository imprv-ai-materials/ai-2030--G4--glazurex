"""Zapis ocenionych wersji Wad płytek w MLflow: eksperyment `wady`, przebieg o nazwie katalogu z `versions/`.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), wersja musi mieć
zapisane artefakty, a plik wyników oceny musi być aktualny (dla v1: `evals/c3_v1_transfer.py`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.zapis_mlflow --wersja v1_transfer

Liczby bierzemy z pliku wyników oceny i z `artefakty.json` wersji, więc MLflow pokazuje to samo co raport
i `evals/porownanie.md`. Metryki `walidacja/*` pochodzą ze wspólnej walidacji (`evals/podzial_walidacji.json`) i tylko
je porównujemy między wersjami; `epoka/*` to przebieg uczenia (krok = numer epoki). Kopia artefaktów wersji trafia
pod `model/`. Przebieg dostaje tag `wyniki_sha256` (skrót plików wyników i modelu), więc ponowne uruchomienie z tymi
samymi plikami niczego nie dubluje. Nowa wersja potrzebuje własnej funkcji w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow

EKSPERYMENT = "wady"
KATALOG = Path(__file__).resolve().parent
KATALOG_MODELU = KATALOG.parent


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
    parametry = {
        "architektura": opis["architektura"],
        "wagi_startowe": opis["wagi_startowe"],
        "rozmiar_wejscia": opis["wejscie"]["rozmiar"],
        "augmentacja": opis["wejscie"]["augmentacja"],
        "podzial": opis["podzial"]["plik"],
        **{f"uczenie/{k}": v for k, v in opis["uczenie"].items() if k != "fazy"},
        **{f"uczenie/{f['faza']}/{k}": v for f in opis["uczenie"]["fazy"] for k, v in f.items() if k != "faza"},
    }
    return Zapis(
        nazwa_w_porownaniu=f"{opis['nazwa']} (`{opis['wersja']}`)",
        opis=opis["opis"],
        raport="docs/c3_v1_transfer.md",
        parametry=parametry,
        metryki=metryki,
        metryki_epok=opis["historia"],
        tagi=_werdykty(wyniki["sprawdziany"]),
        pliki=[
            KATALOG / "wyniki_c3_v1_transfer.json",
            KATALOG / "predykcje_v1_transfer_walidacja.csv",
            KATALOG / "podzial_walidacji.json",
            KATALOG_GLOWNY / "docs" / "img" / "c3_v1_krzywe.svg",
        ],
        model=[katalog / "artefakty.json", *sorted((katalog / "artefakty").glob("*.safetensors"))],
    )


WERSJE = {"v1_transfer": zapis_v1_transfer}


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
