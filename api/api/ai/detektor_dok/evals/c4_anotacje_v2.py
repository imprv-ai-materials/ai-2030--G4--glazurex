"""C4: sprawdzenie ramek według instrukcji v2 w `data_work/labels_v2/` (raport `docs/c4_anotacje_v2.md`).

Uruchomienie z katalogu głównego repozytorium, po `PYTHONPATH=api poetry run python -m api.ai.detektor_dok.anotacje_v2`:

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_anotacje_v2

Skrypt porównuje ramki zespołu (`data/wideo/klatki_anotacja/labels_zespol/`) z ramkami po poprawce
(`data_work/labels_v2/`), liczy sprawdziany, rysuje 10 przykładów przed i po (`docs/img/c4_anotacje_v2_<nn>.jpg`)
i zapisuje `wyniki_c4_anotacje_v2.json` oraz `tabele_c4_anotacje_v2.md` obok tego pliku. Część `test` podziału
grupowego sprawdzam tylko automatycznie (sprawdziany L1-L4 i liczniki): nie liczę na niej porównań A i B, nie rysuję jej
klatek i nie pokazuję jej ramek.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem tego skryptu. Znałem już
liczbę usuniętych ramek w każdej części (wypisuje ją `anotacje_v2`) i wyniki raportu docs/c4_anotacje.md.

- L1. Poprawka usuwa tylko kartony B stojące na paletach, a reszty nie rusza. Sprawdzian we wszystkich 600 klatkach:
  (a) wiersze pliku v2 to wiersze pliku zespołu w tej samej kolejności, bez zmian; (b) każdy usunięty wiersz to
  `karton` z klatki B, z co najmniej połową pola w ramce palety; (c) w plikach v2 żaden karton z klatki B nie ma co
  najmniej połowy pola w ramce palety (reguła liczona od nowa na zapisanych plikach). Próg: choć jeden wyjątek.
- L2. Klatki A są bez zmian. Sprawdzian: plik v2 bajt w bajt równy plikowi zespołu. Próg: choć jedna różnica.
- L3. Pliki YOLO v2 i `zespol_coco_v2.json` mają te same ramki: w każdej klatce tyle samo ramek, a każdej ramce COCO
  odpowiada ramka YOLO tej samej klasy o współrzędnych różnych najwyżej o 1 px. Próg: choć jedna klatka niezgodna.
- L4. Zbiór YOLO jest kompletny i podzielony po nagraniu: każda z 600 klatek ma jedno dowiązanie w `images/<część>`
  i jeden plik w `labels/<część>`, część zgadza się z `podzial_grupowy`, dowiązanie wskazuje istniejącą klatkę, plik
  etykiety leży tam, gdzie wskaże go reguła Ultralytics (ostatnie `/images/` w ścieżce zdjęcia zamienione na
  `/labels/`), żadne nagranie nie ma klatek w dwóch częściach, a `dataset.yaml` wskazuje istniejące katalogi i cztery
  klasy w kolejności instrukcji. Próg: choć jedna niezgodność.
- L5. Po poprawce A i B rysują podobnie dużo kartonów na klatkę (trening i walidacja). Sprawdzian: kartony na klatkę,
  B − A, test permutacyjny po nagraniach (10 000 permutacji, ziarno 2026). Próg obalenia: p < 0,01 albo |B − A| > 1
  karton na klatkę.
- L6. U B nie zostały ramki w stylu „karton na palecie” (wysokie ramki przez cały ładunek). Sprawdzian: pole każdej
  ramki kartonu B po poprawce wobec największego pola ramki kartonu A (trening i walidacja). Próg: choć jedna ramka B
  większa.
- L8 (dopisany po obejrzeniu tabeli 3 i 4, więc próg słabszy). Wynik nie zależy od tego, że próg to akurat 50%:
  na treningu i walidacji między największym udziałem pola w palecie wśród kartonów, które zostają, a najmniejszym wśród
  usuniętych jest szeroka przerwa, a w części `test` żaden karton nie wpada w tę przerwę. Próg obalenia: przerwa węższa
  niż 20 punktów procentowych albo choć jeden karton testu w przerwie (liczę tylko, ile ich jest).
- L7 (ocena wzrokowa). W 10 przykładach każda usunięta ramka to karton stojący na palecie, a po poprawce na paletach nie
  zostaje żaden karton; kartony graniczne, które zostają (0-50% pola w palecie), nie stoją na palecie. Próg: choć jeden
  kontrprzykład. Werdykt wpisuję do raportu po obejrzeniu rysunków; kod go nie liczy.

Wybór 10 przykładów (tylko klatki B z części trening i walidacja, każda klatka raz; ziarno 2026):
- 2 klatki z usuniętym kartonem, który najbardziej wystaje poza ramkę palety,
- 2 klatki z usuniętym kartonem o najmniejszym udziale pola w palecie (najbliżej progu 50%),
- 2 klatki z kartonem B, który zostaje, choć część jego pola leży w ramce palety (0-50%), od największego udziału,
- 1 klatka z największą liczbą usuniętych kartonów,
- 3 klatki losowe spośród pozostałych klatek z co najmniej jednym usuniętym kartonem, z różnych nagrań.
"""

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok import anotacje_v2 as v2
from api.ai.detektor_dok.evals.c4_anotacje import permutacja_nagran
from api.ai.detektor_dok.evals.c4_dane import _liczba, _na_json, _proc, _werdykt, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_anotacje_v2.json"
SCIEZKA_TABEL = KATALOG / "tabele_c4_anotacje_v2.md"
KATALOG_RYSUNKOW = KATALOG_GLOWNY / "docs" / "img"
CZESCI_JAWNE = ("trening", "walidacja")
ANOTATORZY = ["A", "B"]
ZIARNO = 2026
PROG_P = 0.01
PROG_L5_ROZNICA = 1.0
PROG_YOLO_PX = 1.0
MARGINES_WYCINKA = 90
WYCINEK_MIN = 420

KOLORY = {0: "#2a78d6", 1: "#eb6834", 2: "#1baf7a", 3: "#e87ba4"}
KOLOR_USUNIETEJ = "#d62728"
KOLOR_GRANICZNEJ = "#f2c200"
NAZWY_OSWIETLEN = {"dzien": "dzień", "noc": "noc", "pod_slonce": "pod słońce", "mokra_posadzka": "mokra posadzka"}
NAZWY_KLAS = {0: "palety", 1: "kartony", 2: "wózki widłowe", 3: "osoby"}


# --------------------------------------------------------------------------------------------------------------------
# Ramki po poprawce
# --------------------------------------------------------------------------------------------------------------------


def wiersze_v2(klatka: str, podzial: str, katalog: Path = v2.KATALOG_WYJSCIA) -> list[str]:
    tekst = (katalog / "labels" / podzial / f"{klatka.removesuffix('.jpg')}.txt").read_text(encoding="utf-8")
    return [w for w in tekst.splitlines() if w.strip()]


def ramki_v2(klatki: pd.DataFrame, katalog: Path = v2.KATALOG_WYJSCIA) -> pd.DataFrame:
    """Ramki z plików YOLO v2 z położeniem kartonów wobec palet (reguła liczona od nowa)."""
    czesci = []
    for k in klatki.itertuples():
        wiersze = wiersze_v2(k.klatka, k.podzial, katalog)
        if not wiersze:
            continue
        klasy, ramki = zip(*(v2.ramka_z_wiersza(w) for w in wiersze))
        df = v2.kartony_na_paletach(np.array(klasy), np.stack(ramki))
        df.insert(0, "klatka", k.klatka)
        df.insert(1, "nagranie", k.nagranie)
        df.insert(2, "podzial", k.podzial)
        df.insert(3, "anotator", k.anotator)
        df.insert(4, "wiersz", wiersze)
        df.insert(5, "klasa", klasy)
        df[["x0", "y0", "x1", "y1"]] = np.stack(ramki)
        czesci.append(df)
    return pd.concat(czesci, ignore_index=True)


def sprawdzian_l1(klatki: pd.DataFrame, plan: pd.DataFrame, po: pd.DataFrame) -> dict:
    zmienione_kolejnosci = 0
    for k in klatki.itertuples():
        oczekiwane = plan.loc[(plan["klatka"] == k.klatka) & ~plan["usun"], "wiersz"].tolist()
        if wiersze_v2(k.klatka, k.podzial) != oczekiwane:
            zmienione_kolejnosci += 1
    usuniete = plan[plan["usun"]]
    zle_usuniete = int(
        (
            (usuniete["klasa"] != v2.KARTON)
            | (usuniete["anotator"] != v2.ANOTATOR_DO_POPRAWY)
            | ~(usuniete["udzial_w_palecie"] >= v2.PROG_NA_PALECIE)
        ).sum()
    )
    # Wiersze v2, których nie ma wśród wierszy zespołu tej klatki (np. zmieniona liczba po przecinku).
    obce = 0
    for klatka, d in po.groupby("klatka"):
        obce += int((~d["wiersz"].isin(set(plan.loc[plan["klatka"] == klatka, "wiersz"]))).sum())
    zostaly_na_paletach = int((po["na_palecie"] & (po["anotator"] == v2.ANOTATOR_DO_POPRAWY)).sum())
    niezgodnosci = zmienione_kolejnosci + zle_usuniete + obce + zostaly_na_paletach
    return {
        "klatki_z_innymi_wierszami_niz_plan": zmienione_kolejnosci,
        "usuniete_spoza_reguly": zle_usuniete,
        "wiersze_v2_spoza_zespolu": obce,
        "kartony_B_na_paletach_po_poprawce": zostaly_na_paletach,
        "werdykt": _werdykt(niezgodnosci > 0),
    }


def sprawdzian_l2(klatki: pd.DataFrame) -> dict:
    a = klatki[klatki["anotator"] == "A"]
    rozne = 0
    for k in a.itertuples():
        nazwa = k.klatka.removesuffix(".jpg")
        zespol = wideo.wczytaj_bajty(f"{v2.KATALOG_YOLO}/{nazwa}.txt")
        if (v2.KATALOG_WYJSCIA / "labels" / k.podzial / f"{nazwa}.txt").read_bytes() != zespol:
            rozne += 1
    return {"klatki_A": len(a), "pliki_rozne": rozne, "werdykt": _werdykt(rozne > 0)}


def sprawdzian_l3(klatki: pd.DataFrame, po: pd.DataFrame) -> dict:
    coco = json.loads((v2.KATALOG_WYJSCIA / "zespol_coco_v2.json").read_text(encoding="utf-8"))
    nazwa_obrazu = {o["id"]: o["file_name"] for o in coco["images"]}
    wiersze = []
    for a in coco["annotations"]:
        x, y, w, h = a["bbox"]
        wiersze.append((nazwa_obrazu[a["image_id"]], a["category_id"], x, y, x + w, y + h))
    c = pd.DataFrame(wiersze, columns=["klatka", "klasa", "x0", "y0", "x1", "y1"])
    niezgodne = 0
    najwieksza = 0.0
    for k in klatki["klatka"]:
        ck, yk = c[c["klatka"] == k], po[po["klatka"] == k]
        if len(ck) != len(yk):
            niezgodne += 1
            continue
        for r in ck.itertuples():
            kand = yk[yk["klasa"] == r.klasa]
            if kand.empty:
                niezgodne += 1
                break
            roznica = float(
                np.abs(kand[["x0", "y0", "x1", "y1"]].to_numpy() - [r.x0, r.y0, r.x1, r.y1]).max(axis=1).min()
            )
            najwieksza = max(najwieksza, roznica)
            if roznica > PROG_YOLO_PX:
                niezgodne += 1
                break
    wersje = {o.get("wersja_instrukcji") for o in coco["images"]}
    return {
        "ramki_coco": len(c),
        "ramki_yolo": len(po),
        "klatki_niezgodne": niezgodne,
        "najwieksza_roznica_px": najwieksza,
        "wersje_instrukcji_w_coco": sorted(str(w) for w in wersje),
        "werdykt": _werdykt(niezgodne > 0 or wersje != {v2.WERSJA_INSTRUKCJI}),
    }


def _etykieta_ultralytics(sciezka_zdjecia: str) -> str:
    """Reguła `img2label_paths` z Ultralytics 8.4: ostatnie `/images/` → `/labels/`, rozszerzenie → `.txt`."""
    sa, sb = f"{os.sep}images{os.sep}", f"{os.sep}labels{os.sep}"
    return sb.join((os.sep + sciezka_zdjecia).rsplit(sa, 1))[1:].rsplit(".", 1)[0] + ".txt"


def sprawdzian_l4(klatki: pd.DataFrame, katalog: Path = v2.KATALOG_WYJSCIA) -> tuple[dict, pd.DataFrame]:
    niezgodnosci = []
    konfiguracja = yaml.safe_load((katalog / "dataset.yaml").read_text(encoding="utf-8"))
    for czesc in v2.CZESCI:
        sciezka = konfiguracja.get(v2.KLUCZE_YOLO[czesc])
        if sciezka != f"images/{czesc}" or not (katalog / sciezka).is_dir():
            niezgodnosci.append(f"dataset.yaml: {v2.KLUCZE_YOLO[czesc]}")
    if konfiguracja.get("names") != dict(enumerate(v2.KLASY)) or "path" in konfiguracja:
        niezgodnosci.append("dataset.yaml: names albo path")
    wiersze = []
    for czesc in v2.CZESCI:
        oczekiwane = set(klatki.loc[klatki["podzial"] == czesc, "klatka"])
        zdjecia = sorted((katalog / "images" / czesc).iterdir())
        etykiety = sorted((katalog / "labels" / czesc).iterdir())
        nazwy_zdjec = {p.name for p in zdjecia}
        nazwy_etykiet = {p.name.removesuffix(".txt") + ".jpg" for p in etykiety}
        if nazwy_zdjec != oczekiwane:
            niezgodnosci.append(f"{czesc}: zdjęcia inne niż podział")
        if nazwy_etykiet != oczekiwane:
            niezgodnosci.append(f"{czesc}: etykiety inne niż podział")
        for p in zdjecia:
            if not p.is_symlink() or not p.resolve().is_file():
                niezgodnosci.append(f"{p.name}: brak dowiązania albo klatki")
            elif p.resolve() != wideo.sciezka_pliku(f"{v2.KATALOG_KLATEK}/{p.name}"):
                niezgodnosci.append(f"{p.name}: dowiązanie do innej klatki")
            if not Path(_etykieta_ultralytics(str(p.absolute()))).is_file():
                niezgodnosci.append(f"{p.name}: Ultralytics nie znajdzie etykiety")
        puste = sum(1 for p in etykiety if not p.read_text(encoding="utf-8").strip())
        d = klatki[klatki["podzial"] == czesc]
        wiersze.append(
            {
                "Część": czesc,
                "Klucz w dataset.yaml": v2.KLUCZE_YOLO[czesc],
                "Nagrania": d["nagranie"].nunique(),
                "Klatki w podziale": len(d),
                "Dowiązania w images/": len(zdjecia),
                "Pliki w labels/": len(etykiety),
                "Puste pliki etykiet": puste,
            }
        )
    nagrania_w_wielu = int((klatki.groupby("nagranie")["podzial"].nunique() > 1).sum())
    if nagrania_w_wielu:
        niezgodnosci.append(f"nagrania w wielu częściach: {nagrania_w_wielu}")
    return {"niezgodnosci": niezgodnosci, "werdykt": _werdykt(bool(niezgodnosci))}, pd.DataFrame(wiersze)


def sprawdzian_l8(plan: pd.DataFrame) -> dict:
    kartony = plan[plan["klasa"] == v2.KARTON]
    tv = kartony[kartony["podzial"].isin(CZESCI_JAWNE)]
    max_zostaje = float(tv.loc[~tv["usun"], "udzial_w_palecie"].max())
    min_usuniety = float(tv.loc[tv["usun"], "udzial_w_palecie"].min())
    test = kartony[kartony["podzial"] == "test"]
    przerwa = test[(test["udzial_w_palecie"] > max_zostaje) & (test["udzial_w_palecie"] < min_usuniety)]
    w_przerwie = len(przerwa)
    # Tylko nazwa klatki, anotator, udział i decyzja: do ręcznego sprawdzenia przez zespół (bez rysunku).
    do_sprawdzenia = [
        {
            "klatka": r.klatka,
            "anotator": r.anotator,
            "udzial_w_palecie": float(r.udzial_w_palecie),
            "decyzja_reguly": "usunięty" if r.usun else "zostaje",
        }
        for r in przerwa.itertuples()
    ]
    return {
        "max_udzial_kartonu_ktory_zostaje": max_zostaje,
        "min_udzial_kartonu_usunietego": min_usuniety,
        "przerwa_pp": 100 * (min_usuniety - max_zostaje),
        "kartony_testu_w_przerwie": w_przerwie,
        "do_recznego_sprawdzenia": do_sprawdzenia,
        "werdykt": _werdykt(min_usuniety - max_zostaje < 0.20 or w_przerwie > 0),
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def tabela_przed_po(klatki: pd.DataFrame, plan: pd.DataFrame) -> pd.DataFrame:
    """Tabela 2: ramki przed i po poprawce. Część `test`: tylko liczba ramek razem i usuniętych kartonów."""
    wiersze = []
    for czesc in v2.CZESCI:
        for anotator in ANOTATORZY:
            k = klatki[(klatki["podzial"] == czesc) & (klatki["anotator"] == anotator)]
            p = plan[(plan["podzial"] == czesc) & (plan["anotator"] == anotator)]
            jawna = czesc in CZESCI_JAWNE
            kart = p["klasa"] == v2.KARTON
            wiersze.append(
                {
                    "Część": czesc,
                    "Anotator": anotator,
                    "Nagrania": k["nagranie"].nunique(),
                    "Klatki": len(k),
                    "Ramki przed": len(p),
                    "Ramki po": int((~p["usun"]).sum()),
                    "Usunięte kartony": int(p["usun"].sum()),
                    "Klatki z usuniętym kartonem": p.loc[p["usun"], "klatka"].nunique(),
                    "Kartony przed": int(kart.sum()) if jawna else "–",
                    "Kartony po": int((kart & ~p["usun"]).sum()) if jawna else "–",
                    "Palety, wózki, osoby (bez zmian)": int((~kart).sum()) if jawna else "–",
                }
            )
    return pd.DataFrame(wiersze)


PRZEDZIALY_UDZIALU = [(0.5, 0.9, "50-90%"), (0.9, 0.999, "90-99,9%"), (0.999, 1.01, "99,9-100%")]
PRZEDZIALY_WYSUNIECIA = [
    (0.0, 0.0, "0 px (w całości)"),
    (0.0, 2.0, "do 2 px"),
    (2.0, 5.0, "2-5 px"),
    (5.0, 1e9, "ponad 5 px"),
]


def tabela_usunietych(plan: pd.DataFrame) -> pd.DataFrame:
    """Tabela 3: usunięte kartony (trening i walidacja) według udziału pola w palecie i wysunięcia poza nią."""
    u = plan[plan["usun"] & plan["podzial"].isin(CZESCI_JAWNE)]
    wiersze = []
    for od, do, nazwa in PRZEDZIALY_UDZIALU:
        d = u[(u["udzial_w_palecie"] >= od) & (u["udzial_w_palecie"] < do)]
        wiersz = {"Udział pola w ramce palety": nazwa, "Usunięte kartony": len(d)}
        for w_od, w_do, w_nazwa in PRZEDZIALY_WYSUNIECIA:
            if w_do == 0.0:
                n = int((d["wysuniecie_px"] <= 0).sum())
            else:
                n = int(((d["wysuniecie_px"] > w_od) & (d["wysuniecie_px"] <= w_do)).sum())
            wiersz[f"Wysunięcie {w_nazwa}"] = n
        wiersz["Wysunięcie max (px)"] = _liczba(d["wysuniecie_px"].max(), 1) if len(d) else "–"
        wiersze.append(wiersz)
    razem = {"Udział pola w ramce palety": "razem", "Usunięte kartony": len(u)}
    for kol in list(wiersze[0])[2:-1]:
        razem[kol] = sum(w[kol] for w in wiersze)
    razem["Wysunięcie max (px)"] = _liczba(u["wysuniecie_px"].max(), 1)
    wiersze.append(razem)
    return pd.DataFrame(wiersze)


def tabela_granicznych(plan: pd.DataFrame) -> pd.DataFrame:
    """Tabela 4: kartony (trening i walidacja), których część pola, ale mniej niż połowa, leży w ramce palety."""
    d = plan[
        plan["podzial"].isin(CZESCI_JAWNE)
        & (plan["udzial_w_palecie"] > 0)
        & (plan["udzial_w_palecie"] < v2.PROG_NA_PALECIE)
    ]
    d = d.sort_values(["anotator", "udzial_w_palecie"], ascending=[True, False])
    return pd.DataFrame(
        {
            "Klatka": d["klatka"].str.removesuffix(".jpg"),
            "Część": d["podzial"],
            "Anotator": d["anotator"],
            "Udział pola w ramce palety": [_proc(x) for x in d["udzial_w_palecie"]],
            "Ramka (x0, y0, x1, y1 px)": [
                ", ".join(_liczba(v) for v in r) for r in d[["x0", "y0", "x1", "y1"]].to_numpy()
            ],
            "Decyzja reguły": "zostaje",
        }
    )


def tabela_kartonow_na_klatke(klatki: pd.DataFrame, plan: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabela 5 (L5): kartony na klatkę u A i B przed i po poprawce (trening i walidacja), test permutacyjny."""
    k = klatki[klatki["podzial"].isin(CZESCI_JAWNE)].set_index("klatka")
    kart = plan[(plan["klasa"] == v2.KARTON) & plan["podzial"].isin(CZESCI_JAWNE)]
    k["przed"] = kart.groupby("klatka").size()
    k["po"] = kart[~kart["usun"]].groupby("klatka").size()
    k[["przed", "po"]] = k[["przed", "po"]].fillna(0)
    k["klatki"] = 1
    nagrania = k.groupby("nagranie").agg(
        anotator=("anotator", "first"), przed=("przed", "sum"), po=("po", "sum"), klatki=("klatki", "sum")
    )
    testy = {s: permutacja_nagran(nagrania.reset_index(), s, "klatki") for s in ["przed", "po"]}
    wiersze = [
        {
            "Kartony na klatkę": nazwa,
            "A": _liczba(t["A"], 2),
            "B": _liczba(t["B"], 2),
            "B − A": ("+" if t["roznica"] > 0 else "−" if t["roznica"] < 0 else "") + _liczba(abs(t["roznica"]), 2),
            "p (permutacja nagrań)": "< 0,001" if t["p"] < 0.001 else _liczba(t["p"], 3),
        }
        for nazwa, t in [("przed poprawką (labels_zespol)", testy["przed"]), ("po poprawce (labels_v2)", testy["po"])]
    ]
    t = testy["po"]
    l5 = {**t, "werdykt": _werdykt(t["p"] < PROG_P or abs(t["roznica"]) > PROG_L5_ROZNICA)}
    return pd.DataFrame(wiersze), {"testy": testy, "L5": l5}


def tabela_wielkosci(plan: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Tabela 6 (L6): pole ramek kartonów (px²) przed i po poprawce, trening i walidacja."""
    k = plan[(plan["klasa"] == v2.KARTON) & plan["podzial"].isin(CZESCI_JAWNE)].copy()
    k["pole"] = (k["x1"] - k["x0"]) * (k["y1"] - k["y0"])
    grupy = [
        ("A (bez zmian)", k[k["anotator"] == "A"]),
        ("B po poprawce (zostają)", k[(k["anotator"] == "B") & ~k["usun"]]),
        ("B usunięte (na paletach)", k[k["usun"]]),
    ]
    wiersze = [
        {
            "Kartony": nazwa,
            "Ramki": len(d),
            "Pole min (px²)": _liczba(d["pole"].min()),
            "Mediana (px²)": _liczba(d["pole"].median()),
            "Max (px²)": _liczba(d["pole"].max()),
        }
        for nazwa, d in grupy
    ]
    max_a = float(grupy[0][1]["pole"].max())
    wieksze = int((grupy[1][1]["pole"] > max_a).sum())
    return pd.DataFrame(wiersze), {
        "max_pole_A": max_a,
        "kartony_B_po_wieksze_niz_max_A": wieksze,
        "werdykt": _werdykt(wieksze > 0),
    }


# --------------------------------------------------------------------------------------------------------------------
# Przykłady
# --------------------------------------------------------------------------------------------------------------------


def wybierz_przyklady(plan: pd.DataFrame) -> list[dict]:
    """10 klatek B z treningu i walidacji według reguły z opisu modułu; każda klatka raz."""
    b = plan[(plan["anotator"] == "B") & plan["podzial"].isin(CZESCI_JAWNE)]
    usuniete = b[b["usun"]]
    wybrane: list[dict] = []

    def dodaj(kandydaci: pd.DataFrame, n: int, powod: str) -> None:
        for r in kandydaci.itertuples():
            if sum(p["powod"] == powod for p in wybrane) >= n:
                break
            if r.klatka in {p["klatka"] for p in wybrane}:
                continue
            nr = int(r.nr_wiersza)
            wybrane.append({"klatka": r.klatka, "powod": powod, "nr_wiersza": None if nr < 0 else nr})

    dodaj(
        usuniete.sort_values(["wysuniecie_px", "klatka"], ascending=[False, True]),
        2,
        "usunięty karton najbardziej wystaje poza paletę",
    )
    dodaj(usuniete.sort_values(["udzial_w_palecie", "klatka"]), 2, "usunięty karton najbliżej progu 50% pola")
    graniczne = b[(b["udzial_w_palecie"] > 0) & (b["udzial_w_palecie"] < v2.PROG_NA_PALECIE)]
    dodaj(graniczne.sort_values(["udzial_w_palecie", "klatka"], ascending=[False, True]), 2, "karton graniczny zostaje")
    najwiecej = usuniete.groupby("klatka").size().sort_values(ascending=False, kind="stable")
    po_liczbie = usuniete.drop_duplicates("klatka").set_index("klatka").loc[najwiecej.index].reset_index()
    po_liczbie["nr_wiersza"] = -1  # cała klatka, bez wyróżnionego kartonu
    dodaj(po_liczbie, 1, "najwięcej usuniętych kartonów na klatce")
    wybrane_nagrania = {k.split("_f")[0] for k in (p["klatka"] for p in wybrane)}
    pozostale = usuniete[~usuniete["klatka"].isin({p["klatka"] for p in wybrane})].drop_duplicates("klatka")
    pozostale = pozostale.sample(frac=1.0, random_state=ZIARNO)
    for r in pozostale.itertuples():
        if sum(p["powod"] == "losowa klatka z poprawką" for p in wybrane) >= 3:
            break
        if r.nagranie in wybrane_nagrania:
            continue
        wybrane.append({"klatka": r.klatka, "powod": "losowa klatka z poprawką", "nr_wiersza": None})
        wybrane_nagrania.add(r.nagranie)
    return wybrane


def _czcionka(rozmiar: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans")), rozmiar)


def _rgb(kolor: str) -> tuple[int, int, int]:
    return tuple(int(kolor[i : i + 2], 16) for i in (1, 3, 5))


def _wycinek(r: pd.Series, d: pd.DataFrame) -> tuple[int, int, int, int]:
    """Wycinek wokół kartonu i palety, w której leży największa część jego pola (z marginesem, w kadrze)."""
    x0, y0, x1, y1 = r["x0"], r["y0"], r["x1"], r["y1"]
    palety = d[d["klasa"] == v2.PALETA]
    if len(palety):
        u = v2.udzial_pola(np.array([x0, y0, x1, y1]), palety[["x0", "y0", "x1", "y1"]].to_numpy())[0]
        if u.max() > 0:
            p = palety.iloc[int(u.argmax())]
            x0, y0, x1, y1 = min(x0, p["x0"]), min(y0, p["y0"]), max(x1, p["x1"]), max(y1, p["y1"])
    x0, y0, x1, y1 = x0 - MARGINES_WYCINKA, y0 - MARGINES_WYCINKA, x1 + MARGINES_WYCINKA, y1 + MARGINES_WYCINKA
    szer, wys = max(x1 - x0, WYCINEK_MIN), max(y1 - y0, WYCINEK_MIN)
    sx, sy = (x0 + x1) / 2, (y0 + y1) / 2
    x0, x1 = sx - szer / 2, sx + szer / 2
    y0, y1 = sy - wys / 2, sy + wys / 2
    przesun_x = max(0, -x0) - max(0, x1 - v2.SZEROKOSC)
    przesun_y = max(0, -y0) - max(0, y1 - v2.WYSOKOSC)
    x0, x1, y0, y1 = x0 + przesun_x, x1 + przesun_x, y0 + przesun_y, y1 + przesun_y
    return int(max(0, x0)), int(max(0, y0)), int(min(v2.SZEROKOSC, x1)), int(min(v2.WYSOKOSC, y1))


def _panel(
    klatka: str, d: pd.DataFrame, przed: bool, wycinek, wyroznij: int | None, szer: int = 900, wys: int = 506
) -> Image.Image:
    obraz = Image.fromarray(wideo.wczytaj_rgb(f"{v2.KATALOG_KLATEK}/{klatka}"))
    rys = ImageDraw.Draw(obraz)
    ramki = d if przed else d[~d["usun"]]
    for r in ramki.itertuples():
        kolor = KOLORY[r.klasa]
        grubosc = 3
        if przed and r.usun:
            kolor, grubosc = KOLOR_USUNIETEJ, 4
        if wyroznij is not None and r.nr_wiersza == wyroznij and not r.usun:
            kolor, grubosc = KOLOR_GRANICZNEJ, 5
        rys.rectangle([r.x0, r.y0, r.x1, r.y1], outline=_rgb(kolor), width=grubosc)
    if wycinek is not None:
        obraz = obraz.crop(wycinek)
    skala = min(szer / obraz.width, wys / obraz.height)
    obraz = obraz.resize((round(obraz.width * skala), round(obraz.height * skala)), Image.LANCZOS)
    wynik = Image.new("RGB", (szer, wys + 40), (255, 255, 255))
    wynik.paste(obraz, ((szer - obraz.width) // 2, 40))
    kart = d["klasa"] == v2.KARTON
    if przed:
        tekst = f"PRZED (labels_zespol): kartony {int(kart.sum())}, do usunięcia {int(d['usun'].sum())} (czerwone)"
    else:
        tekst = f"PO (labels_v2): kartony {int((kart & ~d['usun']).sum())}"
    if wycinek is not None:
        tekst += " · wycinek"
    ImageDraw.Draw(wynik).text((6, 8), tekst, fill=(20, 20, 20), font=_czcionka(21))
    return wynik


def rysuj_przyklad(nr: int, przyklad: dict, plan: pd.DataFrame, klatki: pd.DataFrame, sciezka: Path) -> dict:
    klatka = przyklad["klatka"]
    d = plan[plan["klatka"] == klatka]
    opis = klatki.set_index("klatka").loc[klatka]
    wycinek, wyroznij, szczegol = None, None, ""
    if przyklad["nr_wiersza"] is not None:
        r = d[d["nr_wiersza"] == przyklad["nr_wiersza"]].iloc[0]
        wycinek = _wycinek(r, d)
        szczegol = (
            f" · ten karton: {_proc(r['udzial_w_palecie'])} pola w ramce palety, wysunięcie "
            f"{_liczba(r['wysuniecie_px'], 1)} px"
        )
        if not r["usun"]:
            wyroznij = int(r["nr_wiersza"])
    przed = _panel(klatka, d, True, wycinek, wyroznij)
    po = _panel(klatka, d, False, wycinek, wyroznij)
    odstep = 16
    calosc = Image.new("RGB", (przed.width + po.width + 3 * odstep, przed.height + 120), (255, 255, 255))
    rys = ImageDraw.Draw(calosc)
    tytul = f"Przykład {nr}. {przyklad['powod'].capitalize()}"
    rys.text((odstep, 10), tytul, fill=(0, 0, 0), font=_czcionka(27))
    podtytul = (
        f"{klatka.removesuffix('.jpg')} · anotator {opis['anotator']} · {NAZWY_OSWIETLEN[opis['oswietlenie']]}"
        f" · {opis['podzial']}{szczegol}"
    )
    rys.text((odstep, 46), podtytul, fill=(60, 60, 60), font=_czcionka(20))
    calosc.paste(przed, (odstep, 76))
    calosc.paste(po, (2 * odstep + przed.width, 76))
    x, y = odstep, calosc.height - 36
    czcionka = _czcionka(19)
    legenda = [(KOLORY[0], "paleta"), (KOLORY[1], "karton"), (KOLORY[2], "wózek widłowy"), (KOLORY[3], "osoba")]
    legenda += [(KOLOR_USUNIETEJ, "karton usunięty (tylko PRZED)"), (KOLOR_GRANICZNEJ, "karton graniczny, zostaje")]
    for kolor, tekst in legenda:
        rys.rectangle([x, y + 3, x + 26, y + 20], outline=_rgb(kolor), width=3)
        x += 33
        rys.text((x, y), tekst, fill=(40, 40, 40), font=czcionka)
        x += int(rys.textlength(tekst, font=czcionka)) + 24
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    calosc.save(sciezka, format="JPEG", quality=88)
    return {
        "nr": nr,
        "klatka": klatka,
        "nagranie": opis["nagranie"],
        "podzial": opis["podzial"],
        "oswietlenie": opis["oswietlenie"],
        "powod": przyklad["powod"],
        "kartony_przed": int((d["klasa"] == v2.KARTON).sum()),
        "usuniete": int(d["usun"].sum()),
        "wycinek": list(wycinek) if wycinek else None,
        "karton": (
            None
            if przyklad["nr_wiersza"] is None
            else {
                "nr_wiersza": int(przyklad["nr_wiersza"]),
                "udzial_w_palecie": float(d.loc[d["nr_wiersza"] == przyklad["nr_wiersza"], "udzial_w_palecie"].iloc[0]),
                "wysuniecie_px": float(d.loc[d["nr_wiersza"] == przyklad["nr_wiersza"], "wysuniecie_px"].iloc[0]),
                "usuniety": bool(d.loc[d["nr_wiersza"] == przyklad["nr_wiersza"], "usun"].iloc[0]),
            }
        ),
        "plik": str(sciezka.relative_to(KATALOG_GLOWNY)),
    }


def tabela_przykladow(przyklady: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "Przykład": p["nr"],
                "Klatka": p["klatka"].removesuffix(".jpg"),
                "Część": p["podzial"],
                "Oświetlenie": NAZWY_OSWIETLEN[p["oswietlenie"]],
                "Dlaczego wybrana": p["powod"],
                "Kartony przed": p["kartony_przed"],
                "Usunięte": p["usuniete"],
                "Kartony po": p["kartony_przed"] - p["usuniete"],
                "Karton z wyboru: udział pola w palecie": (
                    _proc(p["karton"]["udzial_w_palecie"]) if p["karton"] else "–"
                ),
                "wysunięcie (px)": _liczba(p["karton"]["wysuniecie_px"], 1) if p["karton"] else "–",
                "Rysunek": p["plik"].removeprefix("docs/"),
            }
            for p in przyklady
        ]
    )


# --------------------------------------------------------------------------------------------------------------------
# Główny przebieg
# --------------------------------------------------------------------------------------------------------------------


def main() -> None:
    klatki = v2.opisy_klatek()
    plan = v2.plan_poprawki(klatki)
    po = ramki_v2(klatki)

    l1 = sprawdzian_l1(klatki, plan, po)
    l2 = sprawdzian_l2(klatki)
    l3 = sprawdzian_l3(klatki, po)
    l4, tab_zbioru = sprawdzian_l4(klatki)
    tab_na_klatke, l5 = tabela_kartonow_na_klatke(klatki, plan)
    tab_wielkosci, l6 = tabela_wielkosci(plan)
    kartony_a_na_paletach = int((plan["na_palecie"] & (plan["anotator"] == "A")).sum())
    l8 = sprawdzian_l8(plan)

    przyklady = [
        rysuj_przyklad(i, p, plan, klatki, KATALOG_RYSUNKOW / f"c4_anotacje_v2_{i:02d}.jpg")
        for i, p in enumerate(wybierz_przyklady(plan), start=1)
    ]

    sprawdziany = {
        "L1": l1,
        "L2": {**l2, "kartony_A_spelniajace_regule": kartony_a_na_paletach},
        "L3": l3,
        "L4": l4,
        "L5": l5["L5"],
        "L6": l6,
        "L7": {"werdykt": "ocena wzrokowa w raporcie"},
        "L8": l8,
    }
    tabele = {
        "Tabela 2. Ramki przed i po poprawce": tabela_przed_po(klatki, plan),
        "Tabela 3. Usunięte kartony: udział pola w palecie i wysunięcie poza nią (trening i walidacja)": (
            tabela_usunietych(plan)
        ),
        "Tabela 4. Kartony graniczne: mniej niż połowa pola w ramce palety (trening i walidacja)": tabela_granicznych(
            plan
        ),
        "Tabela 5. Kartony na klatkę u A i B przed i po poprawce (sprawdzian L5)": tab_na_klatke,
        "Tabela 6. Wielkość ramek kartonów (sprawdzian L6)": tab_wielkosci,
        "Tabela 7. Zbiór YOLO w data_work/labels_v2 (sprawdzian L4)": tab_zbioru,
        "Tabela 8. Przykłady na rysunkach 1-10": tabela_przykladow(przyklady),
    }
    wyniki = {
        "sprawdziany": sprawdziany,
        "testy_kartonow_na_klatke": l5["testy"],
        "przyklady": przyklady,
        "tabele": {t: _na_json(df) for t, df in tabele.items()},
        "usuniete_w_czesciach": plan[plan["usun"]].groupby("podzial").size().to_dict(),
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tekst = ["# Tabele raportu C4 (docs/c4_anotacje_v2.md)", "", "Wygenerowane przez `c4_anotacje_v2.py`.", ""]
    for tytul, df in tabele.items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += [
        "### Sprawdziany",
        "",
        "```json",
        json.dumps(sprawdziany, ensure_ascii=False, indent=1, default=str),
        "```",
        "",
    ]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    for nazwa, v in sprawdziany.items():
        print(nazwa, json.dumps(v, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
