"""Wady płytek v3 (`v3_aktywne_uczenie`): v2 (`v2_augmentacja`) douczona w trzech rundach active learningu.

W każdej rundzie pętla z kontekstu jakosc_bc (`contexts_boundaries/jakosc_bc/aktywne_uczenie.py`) ocenia pulę
modelem z poprzedniej rundy, wysyła do oceny w Label Studio 100 zdjęć o najwyższej entropii p, a po ocenie douczamy
model na części uczącej treningu i wszystkich dotychczas ocenionych zdjęciach puli (`trening.py` obok). Przebieg
z ziarnem 0 startuje od v2 z ziarnem 0, przebieg z ziarnem 1 od v2 z ziarnem 1 (`artefakty/ziarno_1/`). Sieć, wejście
(normalizacja kartą szarości z zapasem) i ocena jak w v2, więc klasa `Model` to model v2.

Artefakty: model po rundzie r w `artefakty/runda_<r>/` (ziarno 1: `artefakty/ziarno_1/runda_<r>/`), model wersji (po
ostatniej rundzie) w `artefakty/model.safetensors` z opisem `artefakty.json` w gicie (ziarno 1: `artefakty/ziarno_1/`).
"""

from pathlib import Path

import torch

from api.ai.wady_model.versions.v2_augmentacja import model as v2

NAZWA = "Wady płytek v3"
OPIS = (
    "v2 douczona w 3 rundach active learningu: w każdej rundzie 100 zdjęć puli o najwyższej entropii p (spoza partii"
    " test_B) ocenia Halina Mazur w Label Studio, potem 3 epoki całej sieci (lr 0,0001) na części uczącej treningu"
    " i wszystkich ocenionych zdjęciach puli z klasą z instrukcji, z augmentacją i próbkowaniem v2."
)
STRATEGIA = "entropia"
KATALOG = Path(__file__).resolve().parent
KATALOG_ARTEFAKTOW = KATALOG / "artefakty"
POLECENIE = (
    "PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.aktywne_uczenie --strategia {strategia}"
    " --ziarno {ziarno} --symulacja-haliny"
)


class Model(v2.Model):
    @classmethod
    def wczytaj(
        cls,
        katalog: Path = KATALOG_ARTEFAKTOW,
        sciezka_opisu: Path = KATALOG / "artefakty.json",
        urzadzenie: torch.device | None = None,
    ) -> "Model":
        if not (katalog / "model.safetensors").exists():
            raise FileNotFoundError(
                f"Brak {katalog / 'model.safetensors'}. Model powstaje w pętli active learningu: "
                + POLECENIE.format(strategia=STRATEGIA, ziarno="0")
            )
        return super(v2.Model, cls).wczytaj(katalog, sciezka_opisu, urzadzenie)
