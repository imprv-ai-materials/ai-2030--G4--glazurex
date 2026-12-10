"""Ramki zespołu według instrukcji anotacji v2 i zbiór YOLO do douczania detektora (raport `docs/c4_anotacje_v2.md`).

Uruchomienie z katalogu głównego repozytorium:

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.anotacje_v2

Instrukcja v2 (projekt z docs/c4_anotacje.md, wariant a, zatwierdzony przez właściciela 2026-12-10): karton stojący na
palecie nie dostaje ramki `karton`, bo jest częścią palety. Rysował je anotator B, a A nie (docs/c4_anotacje.md).
Moduł usuwa z klatek B każdą ramkę `karton`, której co najmniej połowa pola leży w ramce jednej palety tej samej klatki.
Próg połowy pola obejmuje też kartony wystające kilka pikseli poza ramkę palety; ustaliłem go na treningu i walidacji,
gdzie tylko 6 z 2 759 kartonów ma w ramce palety od 0 do 50% pola (docs/c4_anotacje.md, tabela 4).

Pozostałych zasad v2 (ładunek na widłach z własną ramką, próg 30% dla obiektów uciętych kadrem, stosy luźnych kartonów)
nie da się zastosować bez człowieka; ten moduł ich nie dotyka.

Źródło: pliki YOLO TXT z `data/wideo/klatki_anotacja/labels_zespol/` i COCO zespołu, czytane przez adapter tylko do
odczytu. Zostawione wiersze YOLO przepisuję dosłownie, więc ramki poza usuniętymi są bajt w bajt takie jak u zespołu.
Wynik w `data_work/labels_v2/` (poza gitem; katalog powstaje od nowa przy każdym uruchomieniu):

- `labels/<część>/<klatka>.txt`: ramki YOLO według v2, części `trening`, `walidacja` i `test` z `podzial_grupowy`;
- `images/<część>/<klatka>.jpg`: względne dowiązania symboliczne do klatek w `data/wideo/klatki_anotacja/images/`
  (Ultralytics 8.4 szuka etykiety, zamieniając ostatnie `/images/` w ścieżce zdjęcia na `/labels/`, a zdjęcia z katalogu
  zbiera globem, bez rozwijania dowiązań);
- `dataset.yaml`: konfiguracja zbioru YOLO; bez klucza `path`, więc Ultralytics liczy ścieżki od katalogu tego pliku;
- `zespol_coco_v2.json`: te same ramki w COCO; opis klatki ma pola `podzial`, `wersja_instrukcji` i `zakres_poprawki`;
- `zmiany.csv`: każda usunięta ramka (klatka, część, anotator, wiersz YOLO, ramka w pikselach, udział pola w palecie,
  wysunięcie poza paletę);
- `README.md`: opis zbioru.

Część `test` przenoszę do v2 tą samą regułą, bez oglądania jej ramek: bez tego ocena końcowa karałaby detektor za to,
że nie wykrywa kartonów, których v2 nie każe rysować. Raport pokazuje z niej tylko liczniki.
"""

import json
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo

KATALOG_WYJSCIA = KATALOG_GLOWNY / "data_work" / "labels_v2"
KATALOG_KLATEK = "data/wideo/klatki_anotacja/images"
KATALOG_YOLO = "data/wideo/klatki_anotacja/labels_zespol"
CZESCI = ("trening", "walidacja", "test")
KLUCZE_YOLO = {"trening": "train", "walidacja": "val", "test": "test"}
KLASY = ["paleta", "karton", "wozek_widlowy", "osoba"]
PALETA, KARTON = 0, 1
ANOTATOR_DO_POPRAWY = "B"
PROG_NA_PALECIE = 0.5
SZEROKOSC, WYSOKOSC = 1280, 720
WERSJA_INSTRUKCJI = "v2"
ZAKRES_POPRAWKI = "kartony_na_paletach_usuniete_automatycznie"


# --------------------------------------------------------------------------------------------------------------------
# Reguła
# --------------------------------------------------------------------------------------------------------------------


def ramka_z_wiersza(wiersz: str) -> tuple[int, np.ndarray]:
    """Klasa i ramka (x0, y0, x1, y1) w pikselach klatki 1280 × 720 z wiersza YOLO `klasa xc yc w h`."""
    pola = wiersz.split()
    xc, yc, w, h = (float(p) for p in pola[1:5])
    ramka = np.array(
        [(xc - w / 2) * SZEROKOSC, (yc - h / 2) * WYSOKOSC, (xc + w / 2) * SZEROKOSC, (yc + h / 2) * WYSOKOSC]
    )
    return int(pola[0]), ramka


def udzial_pola(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Jaka część pola każdej ramki z `a` leży w każdej ramce z `b` (ramki jako wiersze x0, y0, x1, y1)."""
    a, b = a.reshape(-1, 4), b.reshape(-1, 4)
    szer = np.minimum(a[:, None, 2], b[None, :, 2]) - np.maximum(a[:, None, 0], b[None, :, 0])
    wys = np.minimum(a[:, None, 3], b[None, :, 3]) - np.maximum(a[:, None, 1], b[None, :, 1])
    pole = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    return np.clip(szer, 0, None) * np.clip(wys, 0, None) / pole[:, None]


def kartony_na_paletach(klasy: np.ndarray, ramki: np.ndarray) -> pd.DataFrame:
    """Dla każdej ramki klatki: największy udział pola w ramce palety i wysunięcie poza tę paletę (tylko kartony).

    Wysunięcie to największa odległość (px), o jaką ramka kartonu wychodzi poza ramkę palety z największym udziałem
    jego pola; 0, gdy karton leży w niej cały. Karton „na palecie” ma udział ≥ `PROG_NA_PALECIE`.
    """
    klasy, ramki = np.asarray(klasy), np.asarray(ramki, dtype=float).reshape(-1, 4)
    wynik = pd.DataFrame({"udzial_w_palecie": np.nan, "wysuniecie_px": np.nan}, index=range(len(klasy)))
    kartony, palety = np.flatnonzero(klasy == KARTON), ramki[klasy == PALETA]
    if len(kartony):
        if len(palety):
            u = udzial_pola(ramki[kartony], palety)
            najlepsza = palety[u.argmax(axis=1)]
            k = ramki[kartony]
            wyst = np.max(
                np.stack(
                    [
                        najlepsza[:, 0] - k[:, 0],
                        najlepsza[:, 1] - k[:, 1],
                        k[:, 2] - najlepsza[:, 2],
                        k[:, 3] - najlepsza[:, 3],
                    ]
                ),
                axis=0,
            )
            wynik.loc[kartony, "udzial_w_palecie"] = u.max(axis=1)
            wynik.loc[kartony, "wysuniecie_px"] = np.clip(wyst, 0, None)
        else:
            wynik.loc[kartony, "udzial_w_palecie"] = 0.0
    wynik["na_palecie"] = wynik["udzial_w_palecie"] >= PROG_NA_PALECIE
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Plan poprawki
# --------------------------------------------------------------------------------------------------------------------


def opisy_klatek() -> pd.DataFrame:
    """Klatka, nagranie, oświetlenie, anotator i część podziału grupowego każdej z 600 klatek (opisy, bez ramek)."""
    opisy = pd.DataFrame(wideo.obrazy_coco_zespolu())
    podzial = wideo.wczytaj_parquet(wideo.PODZIAL_KLATEK)
    klatki = opisy.merge(podzial, on="id_klipu", how="left", validate="many_to_one")
    klatki = klatki.rename(columns={"file_name": "klatka", "id_klipu": "nagranie"})
    return klatki[["klatka", "nagranie", "oswietlenie", "anotator", "podzial"]].sort_values("klatka", ignore_index=True)


def wiersze_yolo(klatka: str) -> list[str]:
    """Wiersze pliku YOLO TXT zespołu dla klatki, bez znaków końca linii, w kolejności z pliku."""
    return wideo.wczytaj_bajty(f"{KATALOG_YOLO}/{klatka.removesuffix('.jpg')}.txt").decode("utf-8").splitlines()


def plan_poprawki(klatki: pd.DataFrame) -> pd.DataFrame:
    """Jeden wiersz na każdą ramkę YOLO zespołu: położenie wobec palet i decyzja `usun` według v2."""
    czesci = []
    for k in klatki.itertuples():
        wiersze = [w for w in wiersze_yolo(k.klatka) if w.strip()]
        if not wiersze:
            continue
        klasy, ramki = zip(*(ramka_z_wiersza(w) for w in wiersze))
        ramki = np.stack(ramki)
        df = kartony_na_paletach(np.array(klasy), ramki)
        df.insert(0, "klatka", k.klatka)
        df.insert(1, "nagranie", k.nagranie)
        df.insert(2, "podzial", k.podzial)
        df.insert(3, "anotator", k.anotator)
        df.insert(4, "oswietlenie", k.oswietlenie)
        df.insert(5, "nr_wiersza", range(len(wiersze)))
        df.insert(6, "wiersz", wiersze)
        df.insert(7, "klasa", klasy)
        df[["x0", "y0", "x1", "y1"]] = ramki
        df["usun"] = df["na_palecie"] & (df["anotator"] == ANOTATOR_DO_POPRAWY)
        czesci.append(df)
    return pd.concat(czesci, ignore_index=True)


def coco_v2(klatki: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """COCO zespołu po tej samej regule (ramki w pikselach z `bbox`) i lista usuniętych ramek COCO."""
    coco = wideo.coco_zespolu(CZESCI, przenosze_test_do_nowej_instrukcji=True)
    anotator = dict(zip(klatki["klatka"], klatki["anotator"]))
    obrazy = {o["id"]: o for o in coco["images"]}
    po_klatkach: dict[int, list[dict]] = {}
    for a in coco["annotations"]:
        po_klatkach.setdefault(a["image_id"], []).append(a)
    zostaja, usuniete = [], []
    for id_obrazu, ramki in po_klatkach.items():
        xywh = np.array([r["bbox"] for r in ramki], dtype=float)
        px = np.column_stack([xywh[:, 0], xywh[:, 1], xywh[:, 0] + xywh[:, 2], xywh[:, 1] + xywh[:, 3]])
        cechy = kartony_na_paletach(np.array([r["category_id"] for r in ramki]), px)
        klatka = obrazy[id_obrazu]["file_name"]
        usun = cechy["na_palecie"].to_numpy() & (anotator[klatka] == ANOTATOR_DO_POPRAWY)
        for r, u, x in zip(ramki, usun, px):
            if u:
                usuniete.append({"klatka": klatka, "id_ramki": r["id"], "x0": x[0], "y0": x[1], "x1": x[2], "y1": x[3]})
            else:
                zostaja.append(r)
    obrazy_v2 = [
        {**o, "wersja_instrukcji": WERSJA_INSTRUKCJI, "zakres_poprawki": ZAKRES_POPRAWKI}
        for o in sorted(coco["images"], key=lambda o: o["id"])
    ]
    wynik = {
        "info": {
            "opis": "Ramki zespołu anotacji klatek z doków według instrukcji v2: kartony stojące na paletach usunięte "
            "z klatek anotatora B (reguła: ≥ 50% pola kartonu w ramce palety). Pozostałe zasady v2 wymagają "
            "ręcznego przeglądu. Raport: docs/c4_anotacje_v2.md.",
            "zrodlo": "data/wideo/klatki_anotacja/labels_zespol/zespol_coco.json",
        },
        "images": obrazy_v2,
        "annotations": sorted(zostaja, key=lambda a: a["id"]),
        "categories": coco["categories"],
    }
    return wynik, pd.DataFrame(usuniete, columns=["klatka", "id_ramki", "x0", "y0", "x1", "y1"])


# --------------------------------------------------------------------------------------------------------------------
# Zapis
# --------------------------------------------------------------------------------------------------------------------


def _czysc_katalog(katalog: Path) -> None:
    """Usuwa poprzedni wynik, ale tylko wewnątrz `data_work/` (nigdy w `data/`)."""
    katalog = katalog.resolve()
    if not katalog.is_relative_to((KATALOG_GLOWNY / "data_work").resolve()):
        raise ValueError(f"Wynik poprawki zapisuję tylko w data_work/: {katalog}")
    if katalog.exists():
        shutil.rmtree(katalog)


def tekst_yaml(klatki: pd.DataFrame) -> str:
    nagrania = klatki.groupby("podzial")["nagranie"].nunique()
    liczby = klatki.groupby("podzial").size()
    naglowek = [
        "# Zbiór YOLO klatek z kamer nad dokami według instrukcji anotacji v2 (docs/c4_anotacje_v2.md).",
        "# Wygenerowany przez: PYTHONPATH=api poetry run python -m api.ai.detektor_dok.anotacje_v2 (nie edytować).",
        "# Brak klucza `path`: ścieżki są względem katalogu tego pliku.",
        "# Podział po nagraniu z data/wideo/klatki_anotacja/podzial_grupowy.parquet (nagrania / klatki): "
        + ", ".join(f"{c} {nagrania[c]} / {liczby[c]}" for c in CZESCI)
        + ".",
        "# test: tylko do oceny końcowej wersji wpisywanej do evals/porownanie.md (CLAUDE.md, zasada 1).",
        "",
    ]
    dane = {KLUCZE_YOLO[c]: f"images/{c}" for c in CZESCI}
    dane["names"] = dict(enumerate(KLASY))
    return "\n".join(naglowek) + yaml.safe_dump(dane, allow_unicode=True, sort_keys=False)


def tekst_readme(klatki: pd.DataFrame, plan: pd.DataFrame) -> str:
    usuniete = plan[plan["usun"]].groupby("podzial").size().reindex(list(CZESCI), fill_value=0)
    return "\n".join(
        [
            "# Klatki z doków: ramki według instrukcji anotacji v2",
            "",
            "Wygenerowane przez `PYTHONPATH=api poetry run python -m api.ai.detektor_dok.anotacje_v2`. Nie edytować:",
            "każde uruchomienie tworzy ten katalog od nowa. Opis i sprawdziany: `docs/c4_anotacje_v2.md`.",
            "",
            "- Zmiana wobec `data/wideo/klatki_anotacja/labels_zespol/`: z klatek anotatora B usunięte ramki",
            "  `karton`, których co najmniej połowa pola leży w ramce palety (karton na palecie należy do palety).",
            "  Usunięte ramki:",
            "  " + ", ".join(f"{c} {usuniete[c]}" for c in CZESCI) + " (lista w `zmiany.csv`).",
            "- Pozostałych zasad v2 (ładunek na widłach, obiekty ucięte kadrem, stosy luźnych kartonów) nie",
            "  zastosowano: wymagają ręcznego przeglądu.",
            "- `images/<część>/` to dowiązania do `data/wideo/klatki_anotacja/images/`, a `labels/<część>/` to ramki",
            "  YOLO.",
            "- Część `test` służy tylko do oceny końcowej (CLAUDE.md, zasada 1). Przeniesiono ją do v2 tą samą regułą,",
            "  bez oglądania jej ramek.",
            "",
        ]
    )


def zapisz(klatki: pd.DataFrame, plan: pd.DataFrame, coco: dict, katalog: Path = KATALOG_WYJSCIA) -> None:
    _czysc_katalog(katalog)
    for c in CZESCI:
        (katalog / "labels" / c).mkdir(parents=True)
        (katalog / "images" / c).mkdir(parents=True)
    for k in klatki.itertuples():
        zostaja = plan.loc[(plan["klatka"] == k.klatka) & ~plan["usun"], "wiersz"].tolist()
        tekst = "".join(w + "\n" for w in zostaja)
        nazwa = k.klatka.removesuffix(".jpg")
        (katalog / "labels" / k.podzial / f"{nazwa}.txt").write_text(tekst, encoding="utf-8")
        zrodlo = wideo.sciezka_pliku(f"{KATALOG_KLATEK}/{k.klatka}")
        dowiazanie = katalog / "images" / k.podzial / k.klatka
        os.symlink(os.path.relpath(zrodlo, dowiazanie.parent), dowiazanie)
    (katalog / "dataset.yaml").write_text(tekst_yaml(klatki), encoding="utf-8")
    (katalog / "zespol_coco_v2.json").write_text(
        json.dumps(coco, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    kolumny = ["klatka", "nagranie", "podzial", "anotator", "nr_wiersza", "wiersz", "x0", "y0", "x1", "y1"]
    zmiany = plan.loc[plan["usun"], [*kolumny, "udzial_w_palecie", "wysuniecie_px"]]
    zmiany.to_csv(katalog / "zmiany.csv", index=False, float_format="%.4f")
    (katalog / "README.md").write_text(tekst_readme(klatki, plan), encoding="utf-8")


def main() -> None:
    klatki = opisy_klatek()
    assert klatki["podzial"].notna().all(), "Klatka z nagraniem spoza podzial_grupowy"
    assert set(klatki["podzial"]) == set(CZESCI), "Nieznana część podziału grupowego"
    plan = plan_poprawki(klatki)
    coco, usuniete_coco = coco_v2(klatki)
    zapisz(klatki, plan, coco)
    usuniete = plan[plan["usun"]]
    print(f"Zapisano {KATALOG_WYJSCIA.relative_to(KATALOG_GLOWNY)}: {len(klatki)} klatek, {len(plan)} ramek zespołu")
    print(f"Usunięte ramki YOLO: {len(usuniete)}; ramki COCO: {len(usuniete_coco)}")
    print(usuniete.groupby(["podzial", "anotator"]).size().to_string())


if __name__ == "__main__":
    main()
