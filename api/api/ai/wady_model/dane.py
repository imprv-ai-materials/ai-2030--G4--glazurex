"""Zbiór danych PyTorch ze zdjęć płytek i podział treningu na część uczącą i walidację.

- `metadane_zbioru(con, zbior)`: wiersze `metadane_zdjec` jednego zbioru (id, ścieżka, etykieta, linia, partia).
- `ZdjeciaPlytek`: `torch.utils.data.Dataset`; element to para (tensor 3 × 320 × 320 po normalizacji ImageNet, numer
  klasy w `KLASY` z `base.py`, a dla zdjęcia bez etykiety -1). Zdjęcia czyta adapter `api.adapters.pliki.zdjecia`.
- `podzial_walidacji(trening)`: 15% treningu do walidacji, warstwowo po klasie i linii, ziarno `ZIARNO_PODZIALU`.
- `zapisz_podzial(con)` i `wczytaj_podzial(con)`: podział zapisany w `evals/podzial_walidacji.json` (lista zdjęć
  walidacji). Każda wersja ocenia się na tym samym pliku, więc wyniki wersji na walidacji są porównywalne.

Zbiory testowe (`test_A`, `test_B`, `test_nowa`) służą tylko do oceny wersji, którą wpisujemy do `evals/porownanie.md`
(CLAUDE.md, zasada 1). Do uczenia i strojenia służy tylko zbiór `trening` z wydzieloną walidacją.

Podział zapisujemy też jako plik, a nie tylko ziarno, bo inna wersja scikit-learn mogłaby z tym samym ziarnem wylosować
inne zdjęcia. Ponowne utworzenie pliku: `PYTHONPATH=api poetry run python -m api.ai.wady_model.dane --nadpisz`.
"""

import argparse
import json
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.model_selection import train_test_split
from torch.utils.data import Dataset

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model.base import KLASY, ROZMIAR_WEJSCIA

SREDNIA_IMAGENET = (0.485, 0.456, 0.406)
ODCHYLENIE_IMAGENET = (0.229, 0.224, 0.225)
UDZIAL_WALIDACJI = 0.15
ZIARNO_PODZIALU = 2026
SCIEZKA_PODZIALU = Path(__file__).resolve().parent / "evals" / "podzial_walidacji.json"

KOLUMNY = ("id_zdjecia", "sciezka", "etykieta", "linia", "warunki", "id_partii", "rodzina_kolekcji", "format")


def metadane_zbioru(con, zbior: str) -> pd.DataFrame:
    """Wiersze `metadane_zdjec` jednego zbioru, posortowane po `id_zdjecia`."""
    return con.execute(
        f"SELECT {', '.join(KOLUMNY)} FROM metadane_zdjec WHERE zbior = ? ORDER BY id_zdjecia", [zbior]
    ).df()


def na_tensor(obraz: np.ndarray, rozmiar: int = ROZMIAR_WEJSCIA) -> torch.Tensor:
    """Zdjęcie RGB uint8 (wys., szer., 3) jako tensor 3 × rozmiar × rozmiar po normalizacji ImageNet."""
    if obraz.shape[:2] != (rozmiar, rozmiar):
        obraz = np.asarray(Image.fromarray(obraz).resize((rozmiar, rozmiar), Image.Resampling.BILINEAR))
    tensor = torch.from_numpy(np.array(obraz, dtype=np.uint8)).permute(2, 0, 1).float().div_(255.0)
    srednia = torch.tensor(SREDNIA_IMAGENET).view(3, 1, 1)
    odchylenie = torch.tensor(ODCHYLENIE_IMAGENET).view(3, 1, 1)
    return (tensor - srednia) / odchylenie


def numer_klasy(etykieta) -> int:
    """Numer klasy w `KLASY`; -1 dla zdjęcia bez etykiety (pula). Klasa spoza `KLASY` to błąd."""
    if etykieta is None or (isinstance(etykieta, float) and np.isnan(etykieta)) or etykieta is pd.NA:
        return -1
    if etykieta not in KLASY:
        raise ValueError(f"Klasa {etykieta!r} nie należy do KLASY z base.py.")
    return KLASY.index(etykieta)


class ZdjeciaPlytek(Dataset):
    """Zdjęcia płytek z wierszy `metadane_zdjec` (kolumny `sciezka` i `etykieta`), bez augmentacji.

    `pamiec=True` trzyma odczytane zdjęcia (uint8) w pamięci po pierwszym odczycie, żeby kolejne epoki nie dekodowały
    JPEG od nowa (2 200 zdjęć 320 × 320 to ok. 680 MB).
    """

    def __init__(self, wiersze: pd.DataFrame, katalog_glowny: Path = KATALOG_GLOWNY, pamiec: bool = False) -> None:
        self.sciezki = wiersze["sciezka"].tolist()
        self.klasy = [numer_klasy(e) for e in wiersze["etykieta"]] if "etykieta" in wiersze else [-1] * len(wiersze)
        self.katalog_glowny = katalog_glowny
        self._pamiec: dict[int, np.ndarray] | None = {} if pamiec else None

    def __len__(self) -> int:
        return len(self.sciezki)

    def obraz(self, i: int) -> np.ndarray:
        if self._pamiec is not None and i in self._pamiec:
            return self._pamiec[i]
        obraz = zdjecia.wczytaj_rgb(self.sciezki[i], self.katalog_glowny)
        if self._pamiec is not None:
            self._pamiec[i] = obraz
        return obraz

    def __getitem__(self, i: int) -> tuple[torch.Tensor, int]:
        return na_tensor(self.obraz(i)), self.klasy[i]


def podzial_walidacji(
    trening: pd.DataFrame, udzial: float = UDZIAL_WALIDACJI, ziarno: int = ZIARNO_PODZIALU
) -> list[str]:
    """Identyfikatory zdjęć walidacji: `udzial` treningu, warstwy klasa × linia, losowanie z ziarnem `ziarno`."""
    trening = trening.sort_values("id_zdjecia")
    warstwy = trening["etykieta"].astype(str) + "|linia " + trening["linia"].astype(str)
    _, walidacja = train_test_split(
        trening["id_zdjecia"].to_numpy(), test_size=udzial, stratify=warstwy.to_numpy(), random_state=ziarno
    )
    return sorted(walidacja.tolist())


def zapisz_podzial(con, sciezka: Path = SCIEZKA_PODZIALU) -> dict:
    trening = metadane_zbioru(con, "trening")
    walidacja = set(podzial_walidacji(trening))
    trening = trening.assign(czesc=np.where(trening["id_zdjecia"].isin(walidacja), "walidacja", "uczaca"))
    liczby = trening.groupby(["etykieta", "linia", "czesc"]).size().unstack("czesc", fill_value=0)
    opis = {
        "zbior": "trening",
        "udzial_walidacji": UDZIAL_WALIDACJI,
        "ziarno": ZIARNO_PODZIALU,
        "warstwy": "etykieta × linia",
        "metoda": "sklearn.model_selection.train_test_split(test_size=udzial_walidacji, stratify=warstwy, "
        "random_state=ziarno) na id_zdjecia posortowanych rosnąco",
        "scikit-learn": version("scikit-learn"),
        "zdjecia": {"trening": len(trening), "uczaca": len(trening) - len(walidacja), "walidacja": len(walidacja)},
        "warstwy_liczby": [
            {"etykieta": e, "linia": int(linia), "uczaca": int(w["uczaca"]), "walidacja": int(w["walidacja"])}
            for (e, linia), w in liczby.iterrows()
        ],
        "walidacja": sorted(walidacja),
    }
    sciezka.write_text(json.dumps(opis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return opis


def wczytaj_podzial(con, sciezka: Path = SCIEZKA_PODZIALU) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Część ucząca i walidacja treningu według zapisanego podziału."""
    if not sciezka.exists():
        raise FileNotFoundError(
            f"Brak {sciezka}. Utwórz go z katalogu głównego: PYTHONPATH=api poetry run python -m api.ai.wady_model.dane"
        )
    walidacja = set(json.loads(sciezka.read_text(encoding="utf-8"))["walidacja"])
    trening = metadane_zbioru(con, "trening")
    brakujace = walidacja - set(trening["id_zdjecia"])
    if brakujace:
        raise ValueError(f"{len(brakujace)} zdjęć walidacji nie ma w zbiorze trening, np. {sorted(brakujace)[:3]}.")
    czy_walidacja = trening["id_zdjecia"].isin(walidacja)
    return trening[~czy_walidacja].reset_index(drop=True), trening[czy_walidacja].reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapis podziału treningu na część uczącą i walidację.")
    parser.add_argument("--nadpisz", action="store_true", help="utwórz plik podziału od nowa")
    argumenty = parser.parse_args()
    if SCIEZKA_PODZIALU.exists() and not argumenty.nadpisz:
        print(f"{SCIEZKA_PODZIALU} już jest; --nadpisz tworzy go od nowa.")
        return
    opis = zapisz_podzial(polacz())
    print(f"Zapisano {SCIEZKA_PODZIALU}: {opis['zdjecia']}")


if __name__ == "__main__":
    main()
