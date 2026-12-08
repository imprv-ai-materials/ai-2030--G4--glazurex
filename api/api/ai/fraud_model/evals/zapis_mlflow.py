"""Zapis ocenionych wersji Nadużyć w MLflow: eksperyment `fraud`, przebieg o nazwie katalogu z `versions/`.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), a pliki
wyników muszą być aktualne (`evals/porownanie.py`, `evals/c2_reguly.py`, `evals/c2_blokady.py`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow                      # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v0_reguly

Liczby bierzemy z plików wyników oceny (`wyniki_*.json` obok), więc MLflow pokazuje dokładnie to, co
`evals/porownanie.md` obok, `docs/c2_reguly.md` i `evals/porownanie.md` w katalogu głównym. Metryki z prefiksem
`top100/` pochodzą ze wspólnego okresu testowego i tylko je porównujemy między wersjami. Prefiks `c2/` to miary
RULES-22 z raportu `docs/c2_reguly.md` (alerty, blokady przy koszcie K), które mają sens tylko dla reguł.

Przebieg dostaje tag `wyniki_sha256`, czyli skrót użytych plików wyników. Ponowne uruchomienie z tymi samymi wynikami
niczego nie dubluje, a nowe wyniki tej samej wersji dają nowy przebieg o tej samej nazwie.
Nowa wersja potrzebuje tu własnej funkcji w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow
from api.ai.fraud_model.evals.c2_blokady import wczytaj_k

EKSPERYMENT = "fraud"
KATALOG = Path(__file__).resolve().parent
KATALOG_MODELU = KATALOG.parent
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"


@dataclass
class Zapis:
    nazwa_w_porownaniu: str
    opis: str
    parametry: dict[str, object]
    metryki: dict[str, float]
    tagi: dict[str, str] = field(default_factory=dict)
    pliki: list[Path] = field(default_factory=list)
    raport: str = "docs/c2_reguly.md"


def _czytaj(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def _werdykty(sprawdziany: dict) -> dict[str, str]:
    """Tagi `sprawdzian/<nazwa>` (albo `sprawdzian/<nazwa>/<część>`, gdy sprawdzian ma kilka werdyktów, np. R7)."""
    tagi = {}
    for nazwa, s in sorted(sprawdziany.items()):
        if "werdykt" in s:
            tagi[f"sprawdzian/{nazwa}"] = s["werdykt"]
        else:
            tagi.update(
                {f"sprawdzian/{nazwa}/{czesc}": c["werdykt"] for czesc, c in sorted(s.items()) if "werdykt" in c}
            )
    return tagi


def _top100(wersja: str) -> tuple[dict, dict[str, float], dict[str, str]]:
    """Wspólne miary z wyniki_porownanie.json: parametry okresu, metryki `top100/` i werdykty sprawdzianów T."""
    wyniki = _czytaj(WYNIKI_POROWNANIA)
    w = wyniki["wersje"][wersja]
    m = w["miary"]
    parametry = {
        "okres_od": wyniki["okres"]["od"],
        "okres_do_wylacznie": wyniki["okres"]["do_wylacznie"],
        "etykiety_na": wyniki["okres"]["etykiety_na"],
        "top_n_dziennie": wyniki["top_n"],
    }
    metryki = {
        "top100/zlapane": m["zlapane"],
        "top100/recall": m["recall"],
        "top100/precyzja": m["precyzja"],
        "top100/recall_wartosc": m["recall_wartosc"],
        "top100/uczciwe_blokady": m["uczciwe_blokady"],
        "top100/zlapana_wartosc_pln": m["zlapana_wartosc_pln"],
        "top100/wybrane": m["wybrane"],
        "top100/blokady": m["blokady"],
        "okres/zdarzenia": m["zdarzenia"],
        "okres/dni": m["dni"],
        "okres/naduzycia": m["naduzycia"],
        "okres/wartosc_naduzyc_pln": m["wartosc_naduzyc_pln"],
        "top100/losowo_srednia": w["sprawdziany"]["T2"]["losowo"]["srednia"],
        "top100/losowo_p97_5": w["sprawdziany"]["T2"]["losowo"]["p97_5"],
    }
    return parametry, metryki, _werdykty(w["sprawdziany"])


def zapis_v0_reguly() -> Zapis:
    parametry, metryki, tagi = _top100("v0_reguly")
    reguly = _czytaj(KATALOG / "wyniki_c2_reguly.json")
    blokady = _czytaj(KATALOG / "wyniki_c2_blokady.json")
    odniesienie = reguly["punkt_odniesienia"]
    podsumowanie = blokady["11_podsumowanie"][0]
    k = wczytaj_k()
    metryki.update(
        {
            "c2/alerty": odniesienie["alerty"],
            "c2/precyzja_alertow_pct": odniesienie["precyzja_alertow_pct"],
            "c2/kolejka": odniesienie["kolejka"],
            "c2/przejrzane": odniesienie["przejrzane"],
            "c2/zatrzymane": odniesienie["zatrzymane"],
            "c2/zatrzymane_pct": odniesienie["zatrzymane_pct"],
            "c2/kwota_przeszla_pln": odniesienie["kwota_przeszla_pln"],
            "c2/koszt_uczciwych_blokad_pln": podsumowanie["koszt_uczciwych_blokad_pln"],
            "c2/bilans_blokad_pln": podsumowanie["bilans_wszystkich_blokad_pln"],
        }
    )
    tagi.update(_werdykty(reguly["sprawdziany"]))
    tagi.update(_werdykty(blokady["sprawdziany"]))
    tagi.update({f"rekomendacja/{r['kod']}": r["rekomendacja"] for r in blokady["18_rekomendacje"]})
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v0",
        opis="Reguły RULES-22 z 2022-03-14 w takiej postaci, w jakiej działały: decyzje zapisane w ryzyko_zdarzenia. "
        "Priorytet do top 100 dziennie: blokada > kolejka > przepuść, kolejność w remisie losowa (wartość oczekiwana). "
        "Raport: docs/c2_reguly.md; porównanie: api/api/ai/fraud_model/evals/porownanie.md.",
        parametry={
            **parametry,
            "reguly": len(blokady["16_bilans"]),
            "reguly_data_wdrozenia": "2022-03-14",
            "priorytet": "blokada=2, kolejka=1, przepusc=0",
            "koszt_uczciwej_blokady_pln": k["wartosc"],
            "koszt_uczciwej_blokady_podal": k["podal"],
        },
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_reguly.json", KATALOG / "wyniki_c2_blokady.json"],
    )


WERSJE = {"v0_reguly": zapis_v0_reguly}


def zapisz(wersja: str, adres: str | None = None, katalog_artefaktow: Path | None = None) -> tuple[str, bool]:
    """Zapisuje wersję jako przebieg o nazwie `wersja`; zwraca (id przebiegu, czy powstał nowy)."""
    if wersja not in WERSJE:
        raise KeyError(f"Nie znam wersji {wersja}. Znane: {', '.join(WERSJE)}")
    if not (KATALOG_MODELU / "versions" / wersja).is_dir():
        raise FileNotFoundError(f"Brak katalogu versions/{wersja}")
    zapis = WERSJE[wersja]()
    skrot = _skrot(zapis.pliki)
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
        "zrodlo_wynikow": ", ".join(p.name for p in zapis.pliki),
        "git_commit": _git_commit(),
        **zapis.tagi,
    }
    with mlflow.start_run(experiment_id=id_eksperymentu, run_name=wersja, tags=tagi, description=zapis.opis) as run:
        mlflow.log_params(zapis.parametry)
        mlflow.log_metrics({k: float(v) for k, v in zapis.metryki.items()})
        for plik in zapis.pliki:
            mlflow.log_artifact(str(plik), artifact_path="wyniki")
        mlflow.log_artifact(str(KATALOG / "porownanie.md"), artifact_path="wyniki")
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
    parser = argparse.ArgumentParser(description="Zapis wersji Nadużyć w MLflow (eksperyment fraud).")
    parser.add_argument(
        "--wersja", action="append", choices=list(WERSJE), help="katalog z versions/; domyślnie wszystkie"
    )
    for wersja in parser.parse_args().wersja or list(WERSJE):
        id_przebiegu, nowy = zapisz(wersja)
        print(f"{wersja}: {'zapisano przebieg' if nowy else 'już był przebieg'} {id_przebiegu}")


if __name__ == "__main__":
    main()
