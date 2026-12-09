"""Uczenie Wad płytek v1, sama głowica (`v1_linear_probe`).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb` i podział `ai/wady_model/evals/
podzial_walidacji.json`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.versions.v1_linear_probe.trening

Uczenie to funkcja `ucz` z `versions/v1_transfer/trening.py` z `epoki_calosci=0`: te same zdjęcia, podział, ziarno 0,
kolejność partii i ustawienia fazy głowicy co w `v1_transfer` (5 epok, AdamW, lr 0,001), bez fazy całej sieci. Na MPS
wynik może się nieznacznie różnić od pierwszych 5 epok `v1_transfer`, bo część operacji nie jest deterministyczna;
przebieg obu wersji jest w ich `artefakty.json` (klucz `historia`).
"""

from api.ai.wady_model.versions.v1_linear_probe.model import KATALOG, KATALOG_ARTEFAKTOW, NAZWA, OPIS, Model
from api.ai.wady_model.versions.v1_transfer.trening import ZIARNO, ucz


def main() -> None:
    model, opis = ucz(ZIARNO, epoki_calosci=0, wersja=KATALOG.name, nazwa=NAZWA, opis_wersji=OPIS)
    Model(model.siec, model.urzadzenie).zapisz(KATALOG_ARTEFAKTOW, opis, KATALOG / "artefakty.json")
    print(f"Zapisano {KATALOG_ARTEFAKTOW} i {KATALOG / 'artefakty.json'}")


if __name__ == "__main__":
    main()
