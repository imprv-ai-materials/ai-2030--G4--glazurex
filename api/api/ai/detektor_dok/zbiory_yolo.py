"""Zbiory YOLO do Liczenia palet v2 (docs/c4_detektor_v2.md): trzy kombinacje ramek i podziału klatek `klatki_anotacja`.

Uruchomienie z katalogu głównego repozytorium (najpierw `PYTHONPATH=api poetry run python -m
api.ai.detektor_dok.anotacje_v2`, bo zbiory b i c biorą ramki z `data_work/labels_v2/`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zbiory_yolo

- `a_zespol_grupowy` (wersja v2a_zespol): ramki zespołu według instrukcji v1
  (`data/wideo/klatki_anotacja/labels_zespol/`), podział po nagraniu z `podzial_grupowy.parquet`;
- `b_v2_losowy` (v2b_losowy): ramki po poprawce v2 (`data_work/labels_v2/`), podział losowy po klatkach
  420 / 90 / 90 (ziarno 2026);
- `c_v2_grupowy` (v2c_grupowy): ramki po poprawce v2, podział po nagraniu z `podzial_grupowy.parquet`.

Każdy zbiór leży w `data_work/yolo/zbiory/<zbiór>/` (poza gitem; katalog powstaje od nowa): `images/<część>/` to
względne dowiązania do klatek w `data/wideo/klatki_anotacja/images/`, `labels/<część>/` to pliki YOLO przepisane bajt
w bajt ze źródła, `dataset.yaml` (bez `path`, więc Ultralytics liczy ścieżki od katalogu pliku) i `podzial.csv` (klatka,
nagranie, oświetlenie, anotator, część z podziału grupowego i część w tym zbiorze). Ramek zespołu nie wskazuję wprost
w `data/`, bo Ultralytics zapisuje plik `.cache` obok katalogu etykiet, a w `data/` nic nie zapisujemy (CLAUDE.md,
zasada 1).

Podział losowy (b) to celowo zły podział: klatki tego samego nagrania (5 klatek z jednego przejazdu przy doku) trafiają
do treningu i testu jednocześnie, także klatki z części `test` podziału grupowego. Służy tylko do pokazania, ile
zawyża ocenę; model v2b nie jest kandydatem do wdrożenia i nie oceniamy go na teście grupowym.
"""

import os
import shutil

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok import anotacje_v2 as v2

KATALOG_ZBIOROW = KATALOG_GLOWNY / "data_work" / "yolo" / "zbiory"
CZESCI = ("trening", "walidacja", "test")
KLUCZE_YOLO = {"trening": "train", "walidacja": "val", "test": "test"}
ZIARNO_PODZIALU = 2026
ZBIORY = {
    "a_zespol_grupowy": {"ramki": "zespol", "podzial": "grupowy"},
    "b_v2_losowy": {"ramki": "v2", "podzial": "losowy"},
    "c_v2_grupowy": {"ramki": "v2", "podzial": "grupowy"},
}


def sciezka_yaml(zbior: str) -> str:
    return str(KATALOG_ZBIOROW / zbior / "dataset.yaml")


def etykieta_zrodlowa(klatka: str, podzial_grupowy: str, ramki: str) -> bytes:
    """Zawartość pliku YOLO klatki: ramki zespołu (`zespol`) albo po poprawce v2 (`v2`)."""
    nazwa = klatka.removesuffix(".jpg")
    if ramki == "zespol":
        return wideo.wczytaj_bajty(f"{v2.KATALOG_YOLO}/{nazwa}.txt")
    if ramki == "v2":
        return (v2.KATALOG_WYJSCIA / "labels" / podzial_grupowy / f"{nazwa}.txt").read_bytes()
    raise ValueError(f"Nieznane ramki: {ramki}")


def podzial_losowy(klatki: pd.DataFrame, ziarno: int = ZIARNO_PODZIALU) -> pd.Series:
    """Losowy podział po klatkach w tych samych licznościach co podział grupowy (bez patrzenia na nagrania)."""
    licznosci = klatki["podzial"].value_counts()
    kolejnosc = np.random.default_rng(ziarno).permutation(len(klatki))
    czesci = np.concatenate([np.repeat(c, licznosci[c]) for c in CZESCI])
    wynik = pd.Series(index=klatki.index, dtype=object)
    wynik.iloc[kolejnosc] = czesci
    return wynik


def podzial_zbioru(klatki: pd.DataFrame, podzial: str) -> pd.Series:
    if podzial == "grupowy":
        return klatki["podzial"].copy()
    if podzial == "losowy":
        return podzial_losowy(klatki)
    raise ValueError(f"Nieznany podział: {podzial}")


def tekst_yaml(zbior: str, opis: pd.DataFrame) -> str:
    licz = opis.groupby("czesc").agg(nagrania=("nagranie", "nunique"), klatki=("klatka", "size"))
    cfg = ZBIORY[zbior]
    naglowek = [
        f"# Zbiór YOLO `{zbior}`: ramki {cfg['ramki']}, podział {cfg['podzial']} (docs/c4_detektor_v2.md).",
        "# Wygenerowany przez: PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zbiory_yolo (nie edytować).",
        "# Brak klucza `path`: ścieżki są względem katalogu tego pliku.",
        "# Części (nagrania / klatki): "
        + ", ".join(f"{c} {licz.loc[c, 'nagrania']} / {licz.loc[c, 'klatki']}" for c in CZESCI)
        + ".",
        "",
    ]
    dane = {KLUCZE_YOLO[c]: f"images/{c}" for c in CZESCI}
    dane["names"] = dict(enumerate(v2.KLASY))
    return "\n".join(naglowek) + yaml.safe_dump(dane, allow_unicode=True, sort_keys=False)


def zbuduj(zbior: str, klatki: pd.DataFrame) -> pd.DataFrame:
    """Zapisuje zbiór w `data_work/yolo/zbiory/<zbiór>/` i zwraca jego podział (jeden wiersz na klatkę)."""
    cfg = ZBIORY[zbior]
    katalog = KATALOG_ZBIOROW / zbior
    v2._czysc_katalog(katalog)
    opis = klatki.copy()
    opis["czesc"] = podzial_zbioru(klatki, cfg["podzial"]).to_numpy()
    for c in CZESCI:
        (katalog / "images" / c).mkdir(parents=True)
        (katalog / "labels" / c).mkdir(parents=True)
    for k in opis.itertuples():
        nazwa = k.klatka.removesuffix(".jpg")
        (katalog / "labels" / k.czesc / f"{nazwa}.txt").write_bytes(
            etykieta_zrodlowa(k.klatka, k.podzial, cfg["ramki"])
        )
        zrodlo = wideo.sciezka_pliku(f"{v2.KATALOG_KLATEK}/{k.klatka}")
        dowiazanie = katalog / "images" / k.czesc / k.klatka
        os.symlink(os.path.relpath(zrodlo, dowiazanie.parent), dowiazanie)
    (katalog / "dataset.yaml").write_text(tekst_yaml(zbior, opis), encoding="utf-8")
    opis = opis.rename(columns={"podzial": "podzial_grupowy"})
    opis[["klatka", "nagranie", "oswietlenie", "anotator", "podzial_grupowy", "czesc"]].to_csv(
        katalog / "podzial.csv", index=False
    )
    return opis


def zbuduj_test_noc() -> pd.DataFrame:
    """Zbiór oceny `test_noc` (60 klatek nocnych z 12 nagrań, dokładne ramki) w `data_work/yolo/zbiory/test_noc/`.

    Tylko do oceny końcowej wersji (CLAUDE.md, zasada 1): `dataset.yaml` wskazuje te same klatki we wszystkich
    częściach,
    bo Ultralytics wymaga kluczy `train` i `val`; tego zbioru nie wolno podać do uczenia. Etykiety to kopie plików YOLO
    z `data/wideo/test_noc/labels/` (Ultralytics zapisuje `.cache` obok etykiet, a w `data/` nic nie zapisujemy).
    """
    prawda = wideo.prawda_test_noc_do_oceny_koncowej(ocena_koncowa=True)
    katalog = KATALOG_ZBIOROW / "test_noc"
    v2._czysc_katalog(katalog)
    (katalog / "images" / "test").mkdir(parents=True)
    (katalog / "labels" / "test").mkdir(parents=True)
    wiersze = []
    for opis in sorted(prawda["obrazy"], key=lambda o: o["file_name"]):
        klatka = opis["file_name"]
        (katalog / "labels" / "test" / f"{klatka.removesuffix('.jpg')}.txt").write_bytes(prawda["etykiety"][klatka])
        zrodlo = wideo.KATALOG_GLOWNY / "data" / "wideo" / "test_noc" / "images" / klatka
        dowiazanie = katalog / "images" / "test" / klatka
        os.symlink(os.path.relpath(zrodlo, dowiazanie.parent), dowiazanie)
        wiersze.append(
            {
                "klatka": klatka,
                "nagranie": opis["id_klipu"],
                "oswietlenie": opis["oswietlenie"],
                "anotator": "dokladne",
                "podzial_grupowy": "test_noc",
                "czesc": "test",
            }
        )
    naglowek = [
        "# Zbiór oceny `test_noc` (docs/c4_detektor_v2d.md): TYLKO do oceny końcowej, nie do uczenia ani strojenia.",
        "# Wygenerowany przez: PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zbiory_yolo (nie edytować).",
        "# train i val wskazują te same klatki tylko dlatego, że Ultralytics wymaga tych kluczy.",
        "",
    ]
    dane = {"train": "images/test", "val": "images/test", "test": "images/test", "names": dict(enumerate(v2.KLASY))}
    (katalog / "dataset.yaml").write_text("\n".join(naglowek) + yaml.safe_dump(dane, sort_keys=False), encoding="utf-8")
    opis = pd.DataFrame(wiersze)
    opis.to_csv(katalog / "podzial.csv", index=False)
    return opis


def wczytaj_podzial(zbior: str) -> pd.DataFrame:
    return pd.read_csv(KATALOG_ZBIOROW / zbior / "podzial.csv")


def main() -> None:
    klatki = v2.opisy_klatek()
    if not (v2.KATALOG_WYJSCIA / "dataset.yaml").exists():
        raise FileNotFoundError("Brak data_work/labels_v2/: najpierw python -m api.ai.detektor_dok.anotacje_v2")
    for zbior in ZBIORY:
        opis = zbuduj(zbior, klatki)
        licz = opis.groupby("czesc").agg(nagrania=("nagranie", "nunique"), klatki=("klatka", "size"))
        print(zbior, licz.reindex(list(CZESCI)).to_dict("index"))
    noc = zbuduj_test_noc()
    print("test_noc", {"nagrania": noc["nagranie"].nunique(), "klatki": len(noc)})
    shutil.rmtree(KATALOG_ZBIOROW / "__pycache__", ignore_errors=True)


if __name__ == "__main__":
    main()
