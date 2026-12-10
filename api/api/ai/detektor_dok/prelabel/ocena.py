"""Szkic ramek Grounding DINO wobec ramek zespołu anotacji (docs/c4_prelabel.md).

Uruchamia go `szkic.py` na końcu; sama ocena zapisanych ramek (bez liczenia detektora):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.prelabel.ocena

Porównuje ramki detektora z wynikiem ≥ `szkic.PROG_RAMKI` (te, które trafiły do plików YOLO) z ramkami zespołu
anotacji (`data/wideo/klatki_anotacja/labels_zespol/<klatka>.txt`) na tych samych 400 klatkach. Ramki zespołu nie są
pewną prawdą: zespół rysował według instrukcji v1, której nikt nie sprawdził na tych nagraniach. Dlatego „błąd”
znaczy tu „różnica wobec zespołu”, a przy 10 klatkach z największą różnicą raport opisuje, kto wygląda na mylącego się.

Wyniki: `ocena.json` i `tabele.md` obok tego pliku (małe, w gicie), podgląd 10 klatek w `data_work/prelabel/podglad/`
i siatka `docs/img/c4_prelabel_bledy.jpg`.

Sprawdziany: hipoteza, sprawdzian, próg obalenia (zapisane przed pierwszym uruchomieniem detektora na 400 klatkach).

- P1. Szkic oszczędza pracę zespołu: w każdej klasie detektor znajduje co najmniej połowę ramek zespołu. Sprawdzian:
  recall = ramki zespołu z ramką detektora tej samej klasy przy IoU ≥ 0,5 (dopasowanie zachłanne od najwyższego
  wyniku, jedna ramka detektora do jednej ramki zespołu) / ramki zespołu. Próg obalenia: recall < 0,5 (werdykt osobno
  w każdej klasie).
- P2. Liczba ramek detektora na klatce jest bliższa liczbie zespołu niż stała. Sprawdzian: MAE liczby ramek klasy na
  klatce, detektor wobec stałej = mediana liczby ramek zespołu tej klasy na 400 klatkach. Próg obalenia: MAE detektora
  ≥ MAE stałej (werdykt osobno w każdej klasie).
- P3. Wynik nie zależy od urządzenia: na pierwszych 40 klatkach CPU daje w każdej klasie tę samą liczbę ramek co
  przebieg główny (MPS). Próg obalenia: ta sama liczba ramek we wszystkich klasach na mniej niż 95% klatek.
- P4. Czas na klatkę jest powtarzalny: mediana czasu w drugim pomiarze pierwszych 40 klatek na tym samym urządzeniu
  różni się od mediany przebiegu głównego na tych klatkach najwyżej o 20%. Próg obalenia: różnica > 20%.
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY  # noqa: E402
from api.adapters.pliki import wideo  # noqa: E402
from api.ai.detektor_dok.prelabel import szkic  # noqa: E402

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "ocena.json"
SCIEZKA_TABEL = KATALOG / "tabele.md"
SCIEZKA_SIATKI = KATALOG_GLOWNY / "docs" / "img" / "c4_prelabel_bledy.jpg"
KLASY = szkic.KLASY
NAZWY_KLAS = {"paleta": "palety", "karton": "kartony", "wozek_widlowy": "wózki widłowe", "osoba": "osoby"}
# Klatki klatki_anotacja mają 1280 × 720 px (sprawdzian W8 w docs/c4_dane.md); ramki YOLO są względem tych wymiarów.
SZEROKOSC, WYSOKOSC = 1280, 720
PROG_IOU = 0.5
PROG_P1 = 0.5
PROG_P3 = 0.95
PROG_P4 = 0.20
NAJWIEKSZE = 10
# Kolory klas z palety referencyjnej skilla dataviz (sloty 1, 2, 3 i 5; żółtego nie biorę, bo na zdjęciach są żółte
# słupki i linie).
KOLORY = ["#2a78d6", "#eb6834", "#1baf7a", "#e87ba4"]


# --------------------------------------------------------------------------------------------------------------------
# Dane
# --------------------------------------------------------------------------------------------------------------------


def klatki_z_listy(sciezka: Path = szkic.SCIEZKA_LISTY) -> pd.DataFrame:
    """Klatki z docs/c4_prelabel_lista.txt z częścią podziału i oświetleniem z COCO zespołu."""
    sciezki = [w for w in sciezka.read_text(encoding="utf-8").splitlines() if w.strip()]
    df = pd.DataFrame({"sciezka": sciezki})
    df["klatka"] = df["sciezka"].str.rsplit("/", n=1).str[-1]
    df["nagranie"] = df["klatka"].str.split("_f").str[0]
    podzial = wideo.wczytaj_parquet(szkic.PODZIAL).rename(columns={"id_klipu": "nagranie"})
    coco = pd.DataFrame(wideo.obrazy_coco_zespolu())[["file_name", "oswietlenie"]].rename(
        columns={"file_name": "klatka"}
    )
    df = df.merge(podzial, on="nagranie", how="left", validate="many_to_one")
    return df.merge(coco, on="klatka", how="left", validate="one_to_one")


def ramki_zespolu(klatki: pd.DataFrame) -> pd.DataFrame:
    wiersze = []
    for k in klatki["klatka"]:
        sciezka = f"data/wideo/klatki_anotacja/labels_zespol/{k.removesuffix('.jpg')}.txt"
        for klasa, xc, yc, w, h in wideo.ramki_yolo(sciezka):
            wiersze.append(
                {
                    "klatka": k,
                    "klasa": klasa,
                    "x0": (xc - w / 2) * SZEROKOSC,
                    "y0": (yc - h / 2) * WYSOKOSC,
                    "x1": (xc + w / 2) * SZEROKOSC,
                    "y1": (yc + h / 2) * WYSOKOSC,
                }
            )
    return pd.DataFrame(wiersze, columns=["klatka", "klasa", "x0", "y0", "x1", "y1"])


def ramki_detektora(katalog: Path, przebieg: str = "glowny") -> pd.DataFrame:
    df = pd.read_csv(katalog / "ramki.csv")
    return df[(df["przebieg"] == przebieg) & (df["wynik"] >= szkic.PROG_RAMKI)].reset_index(drop=True)


def liczby(klatki: pd.DataFrame, det: pd.DataFrame, zespol: pd.DataFrame) -> pd.DataFrame:
    """Liczba ramek detektora i zespołu w każdej klasie na każdej klatce (także zera)."""
    siatka = pd.MultiIndex.from_product([klatki["klatka"], range(len(KLASY))], names=["klatka", "klasa"])
    d = det.groupby(["klatka", "klasa"]).size().reindex(siatka, fill_value=0)
    z = zespol.groupby(["klatka", "klasa"]).size().reindex(siatka, fill_value=0)
    wynik = pd.DataFrame({"detektor": d, "zespol": z}).reset_index()
    wynik["roznica"] = wynik["detektor"] - wynik["zespol"]
    return wynik.merge(klatki[["klatka", "podzial", "oswietlenie"]], on="klatka", how="left")


# --------------------------------------------------------------------------------------------------------------------
# Miary
# --------------------------------------------------------------------------------------------------------------------


def iou(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """IoU każdej ramki z `a` z każdą z `b` (ramki x0, y0, x1, y1)."""
    x0 = np.maximum(a[:, None, 0], b[None, :, 0])
    y0 = np.maximum(a[:, None, 1], b[None, :, 1])
    x1 = np.minimum(a[:, None, 2], b[None, :, 2])
    y1 = np.minimum(a[:, None, 3], b[None, :, 3])
    czesc = np.clip(x1 - x0, 0, None) * np.clip(y1 - y0, 0, None)
    pole_a = (a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1])
    pole_b = (b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1])
    return czesc / (pole_a[:, None] + pole_b[None, :] - czesc)


def dopasowanie(det: pd.DataFrame, zespol: pd.DataFrame) -> pd.DataFrame:
    """Trafienia w każdej klasie: ramki detektora od najwyższego wyniku, każda do wolnej ramki zespołu z IoU ≥ 0,5."""
    wiersze = []
    for klasa in range(len(KLASY)):
        trafione, suma_iou = 0, 0.0
        d_k, z_k = det[det["klasa"] == klasa], zespol[zespol["klasa"] == klasa]
        for klatka, z in z_k.groupby("klatka"):
            d = d_k[d_k["klatka"] == klatka].sort_values("wynik", ascending=False)
            if d.empty:
                continue
            macierz = iou(d[["x0", "y0", "x1", "y1"]].to_numpy(float), z[["x0", "y0", "x1", "y1"]].to_numpy(float))
            wolne = np.ones(len(z), dtype=bool)
            for i in range(len(d)):
                kandydaci = np.where(wolne, macierz[i], -1.0)
                j = int(np.argmax(kandydaci))
                if kandydaci[j] >= PROG_IOU:
                    wolne[j] = False
                    trafione += 1
                    suma_iou += float(kandydaci[j])
        wiersze.append(
            {
                "klasa": KLASY[klasa],
                "ramki_zespolu": len(z_k),
                "ramki_detektora": len(d_k),
                "trafione": trafione,
                "recall": trafione / len(z_k) if len(z_k) else np.nan,
                "precision": trafione / len(d_k) if len(d_k) else np.nan,
                "srednie_iou_trafionych": suma_iou / trafione if trafione else np.nan,
            }
        )
    return pd.DataFrame(wiersze)


def miary_liczby(lz: pd.DataFrame) -> pd.DataFrame:
    """MAE liczby ramek na klatce w każdej klasie i razem, z linią bazową (stała = mediana zespołu)."""
    wiersze = []
    obiekty = lz.groupby("klatka")[["detektor", "zespol"]].sum().reset_index()
    for nazwa, c in [*((KLASY[k], lz[lz["klasa"] == k]) for k in range(len(KLASY))), ("razem", obiekty)]:
        mediana = float(c["zespol"].median())
        wiersze.append(
            {
                "klasa": nazwa,
                "klatki": len(c),
                "ramki_zespolu": int(c["zespol"].sum()),
                "ramki_detektora": int(c["detektor"].sum()),
                "mae": float((c["detektor"] - c["zespol"]).abs().mean()),
                "blad_sredni": float((c["detektor"] - c["zespol"]).mean()),
                "klatki_rowne": int((c["detektor"] == c["zespol"]).sum()),
                "stala_mediana": mediana,
                "mae_stalej": float((mediana - c["zespol"]).abs().mean()),
            }
        )
    return pd.DataFrame(wiersze)


def roznica_w_grupach(lz: pd.DataFrame, kolumna: str) -> pd.DataFrame:
    """Suma |różnic| liczby ramek na klatce (wszystkie klasy) w grupach klatek, np. w oświetleniu."""
    na_klatke = lz.assign(bez=lz["roznica"].abs()).groupby(["klatka", kolumna])[["bez", "zespol", "detektor"]].sum()
    na_klatke = na_klatke.reset_index()
    wynik = na_klatke.groupby(kolumna).agg(
        klatki=("klatka", "size"),
        ramki_zespolu=("zespol", "sum"),
        ramki_detektora=("detektor", "sum"),
        mae_obiektow=("bez", "mean"),
    )
    return wynik.reset_index()


def czasy(katalog: Path) -> pd.DataFrame:
    c = pd.read_csv(katalog / "czasy.csv")
    wynik = c.groupby(["przebieg", "urzadzenie"], sort=False)["czas_s"].agg(
        klatki="size",
        mediana="median",
        p90=lambda s: s.quantile(0.9),
        maksimum="max",
        srednio="mean",
        suma="sum",
    )
    return wynik.reset_index()


def najwieksze_roznice(lz: pd.DataFrame, n: int = NAJWIEKSZE) -> pd.DataFrame:
    tab = lz.pivot_table(index="klatka", columns="klasa", values=["detektor", "zespol"], fill_value=0)
    wynik = pd.DataFrame(index=tab.index)
    for k, nazwa in enumerate(KLASY):
        wynik[f"zespol_{nazwa}"] = tab[("zespol", k)]
        wynik[f"detektor_{nazwa}"] = tab[("detektor", k)]
    wynik["roznica"] = sum((wynik[f"detektor_{n_}"] - wynik[f"zespol_{n_}"]).abs() for n_ in KLASY)
    wynik = wynik.astype(int)
    info = lz.drop_duplicates("klatka").set_index("klatka")[["podzial", "oswietlenie"]]
    wynik = wynik.join(info).reset_index()
    return wynik.sort_values(["roznica", "klatka"], ascending=[False, True]).head(n).reset_index(drop=True)


# --------------------------------------------------------------------------------------------------------------------
# Opis różnic (bez progów: liczby do wyjaśnienia, skąd biorą się różnice)
# --------------------------------------------------------------------------------------------------------------------


def pomylenia_klas(det: pd.DataFrame, zespol: pd.DataFrame) -> pd.DataFrame:
    """Każda ramka detektora z ramką zespołu dowolnej klasy o najwyższym IoU, gdy IoU ≥ 0,5: macierz klas."""
    wiersze = []
    for klatka, d in det.groupby("klatka"):
        z = zespol[zespol["klatka"] == klatka]
        if z.empty:
            for r in d.itertuples():
                wiersze.append({"detektor": KLASY[r.klasa], "zespol": "brak ramki z IoU ≥ 0,5"})
            continue
        macierz = iou(d[["x0", "y0", "x1", "y1"]].to_numpy(float), z[["x0", "y0", "x1", "y1"]].to_numpy(float))
        for i, r in enumerate(d.itertuples()):
            j = int(np.argmax(macierz[i]))
            cel = KLASY[int(z.iloc[j]["klasa"])] if macierz[i, j] >= PROG_IOU else "brak ramki z IoU ≥ 0,5"
            wiersze.append({"detektor": KLASY[r.klasa], "zespol": cel})
    df = pd.DataFrame(wiersze)
    tab = pd.crosstab(df["detektor"], df["zespol"]).reindex(index=KLASY, fill_value=0)
    kolumny = [k for k in KLASY + ["brak ramki z IoU ≥ 0,5"] if k in tab.columns]
    return tab.reindex(columns=kolumny, fill_value=0)


def _srodek_w(ramki: pd.DataFrame, pojemniki: pd.DataFrame) -> pd.Series:
    """Czy środek każdej ramki leży w którejś ramce z `pojemniki` na tej samej klatce."""
    wynik = pd.Series(False, index=ramki.index)
    for klatka, r in ramki.groupby("klatka"):
        p = pojemniki[pojemniki["klatka"] == klatka]
        if p.empty:
            continue
        cx = ((r["x0"] + r["x1"]) / 2).to_numpy()[:, None]
        cy = ((r["y0"] + r["y1"]) / 2).to_numpy()[:, None]
        w = (cx >= p["x0"].to_numpy()) & (cx <= p["x1"].to_numpy()) & (cy >= p["y0"].to_numpy())
        w &= cy <= p["y1"].to_numpy()
        wynik.loc[r.index] = w.any(axis=1)
    return wynik


def zawieranie(det: pd.DataFrame, zespol: pd.DataFrame) -> pd.DataFrame:
    """Kartony zespołu na paletach zespołu i osoby (zespołu i detektora) w ramkach wózków zespołu."""
    k_pal, k_kart, k_woz, k_os = range(len(KLASY))
    kartony = zespol[zespol["klasa"] == k_kart]
    palety = zespol[zespol["klasa"] == k_pal]
    wozki = zespol[zespol["klasa"] == k_woz]
    osoby_z = zespol[zespol["klasa"] == k_os]
    osoby_d = det[det["klasa"] == k_os]
    wiersze = [
        ("kartony zespołu ze środkiem w ramce palety zespołu", int(_srodek_w(kartony, palety).sum()), len(kartony)),
        ("osoby detektora ze środkiem w ramce wózka zespołu", int(_srodek_w(osoby_d, wozki).sum()), len(osoby_d)),
        ("osoby zespołu ze środkiem w ramce wózka zespołu", int(_srodek_w(osoby_z, wozki).sum()), len(osoby_z)),
    ]
    return pd.DataFrame(wiersze, columns=["co", "liczba", "z"])


def ramki_w_progach(katalog: Path) -> pd.DataFrame:
    """Ramki przebiegu głównego w klasach: wynik ≥ 0,35 (YOLO) i 0,25-0,35 (tylko ramki.csv)."""
    df = pd.read_csv(katalog / "ramki.csv")
    df = df[df["przebieg"] == "glowny"]
    wiersze = []
    for k, nazwa in enumerate(KLASY):
        d = df[df["klasa"] == k]
        wiersze.append(
            {
                "klasa": nazwa,
                "w_yolo": int((d["wynik"] >= szkic.PROG_RAMKI).sum()),
                "pasmo_025_035": int((d["wynik"] < szkic.PROG_RAMKI).sum()),
                "druga_paleta_025": int(((d["druga_klasa"] == 0) & (d["wynik_drugiej"] >= szkic.PROG_CSV)).sum()),
            }
        )
    return pd.DataFrame(wiersze)


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def sprawdzian_p3(katalog: Path, klatki: pd.DataFrame) -> dict:
    pierwsze = klatki["klatka"].head(szkic.KONTROLA)
    kontrola = klatki[klatki["klatka"].isin(pierwsze)]
    pusty = pd.DataFrame(columns=["klatka", "klasa"])
    glowny = liczby(kontrola, ramki_detektora(katalog, "glowny"), pusty)
    cpu_ramki = ramki_detektora(katalog, "kontrola_cpu")
    if cpu_ramki.empty and not (pd.read_csv(katalog / "czasy.csv")["przebieg"] == "kontrola_cpu").any():
        return {"klatki": 0, "te_same": 0, "udzial": None, "obalil": None}
    cpu = liczby(kontrola, cpu_ramki, pusty)
    rowne = glowny.set_index(["klatka", "klasa"])["detektor"] == cpu.set_index(["klatka", "klasa"])["detektor"]
    na_klatke = rowne.groupby(level="klatka").all()
    udzial = float(na_klatke.mean())
    return {
        "klatki": int(len(na_klatke)),
        "te_same": int(na_klatke.sum()),
        "udzial": udzial,
        "obalil": udzial < PROG_P3,
    }


def sprawdzian_p4(katalog: Path, klatki: pd.DataFrame) -> dict:
    c = pd.read_csv(katalog / "czasy.csv")
    pierwsze = set(klatki["klatka"].head(szkic.KONTROLA))
    a = c[(c["przebieg"] == "glowny") & c["klatka"].isin(pierwsze)]["czas_s"].median()
    b = c[c["przebieg"] == "kontrola_ten_sam"]["czas_s"].median()
    roznica = abs(b - a) / a
    return {"mediana_glowny": float(a), "mediana_powtorka": float(b), "roznica": float(roznica),
            "obalil": bool(roznica > PROG_P4)}  # fmt: skip


def sprawdzian_p_ten_sam(katalog: Path, klatki: pd.DataFrame) -> dict:
    """Opis (bez progu): czy powtórka na tym samym urządzeniu daje te same liczby ramek."""
    kontrola = klatki.head(szkic.KONTROLA)
    pusty = pd.DataFrame(columns=["klatka", "klasa"])
    a = liczby(kontrola, ramki_detektora(katalog, "glowny"), pusty).set_index(["klatka", "klasa"])["detektor"]
    b = liczby(kontrola, ramki_detektora(katalog, "kontrola_ten_sam"), pusty).set_index(["klatka", "klasa"])["detektor"]
    na_klatke = (a == b).groupby(level="klatka").all()
    return {"klatki": int(len(na_klatke)), "te_same": int(na_klatke.sum())}


# --------------------------------------------------------------------------------------------------------------------
# Podgląd
# --------------------------------------------------------------------------------------------------------------------


def _przerywana(rysunek: ImageDraw.ImageDraw, ramka, kolor: str, szerokosc: int = 3, kreska: int = 12) -> None:
    x0, y0, x1, y1 = ramka
    for a, b in [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]:
        dlugosc = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        kroki = max(1, int(dlugosc // kreska))
        for i in range(0, kroki, 2):
            t0, t1 = i / kroki, min(1.0, (i + 1) / kroki)
            rysunek.line(
                [(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1,
                                                                          a[1] + (b[1] - a[1]) * t1)],
                fill=kolor,
                width=szerokosc,
            )  # fmt: skip


def podglad(sciezka: str, det: pd.DataFrame, zespol: pd.DataFrame) -> Image.Image:
    """Klatka z ramkami detektora (linia ciągła, wynik) i zespołu (linia przerywana) w kolorach klas."""
    obraz = wideo.wczytaj_rgb(sciezka)
    pil = Image.fromarray(obraz)
    rysunek = ImageDraw.Draw(pil)
    for r in zespol.itertuples():
        _przerywana(rysunek, (r.x0, r.y0, r.x1, r.y1), KOLORY[r.klasa])
    for r in det.itertuples():
        rysunek.rectangle((r.x0, r.y0, r.x1, r.y1), outline=KOLORY[r.klasa], width=3)
        rysunek.text((r.x0 + 4, r.y0 + 2), f"{r.wynik:.2f}", fill=KOLORY[r.klasa])
    return pil


def zapisz_podglad(
    katalog: Path, najgorsze: pd.DataFrame, klatki: pd.DataFrame, det: pd.DataFrame, zespol: pd.DataFrame
) -> None:
    (katalog / "podglad").mkdir(exist_ok=True)
    sciezki = klatki.set_index("klatka")["sciezka"]
    fig, osie = plt.subplots(5, 2, figsize=(14, 21), dpi=110)
    for ax, r in zip(osie.flat, najgorsze.itertuples()):
        obraz = podglad(sciezki[r.klatka], det[det["klatka"] == r.klatka], zespol[zespol["klatka"] == r.klatka])
        obraz.save(katalog / "podglad" / r.klatka, quality=90)
        ax.imshow(obraz)
        ax.set_xticks([])
        ax.set_yticks([])
        opis = " · ".join(f"{NAZWY_KLAS[k]} {getattr(r, f'zespol_{k}')}/{getattr(r, f'detektor_{k}')}" for k in KLASY)
        ax.set_title(f"{r.klatka.removesuffix('.jpg')} · {r.podzial} · {r.oswietlenie}\n{opis}", fontsize=9)
    uchwyty = [Line2D([], [], color=KOLORY[k], linewidth=3, label=NAZWY_KLAS[n]) for k, n in enumerate(KLASY)]
    uchwyty += [
        Line2D([], [], color="#52514e", linewidth=2, label="detektor (linia ciągła, liczba = wynik)"),
        Line2D([], [], color="#52514e", linewidth=2, linestyle=(0, (3, 3)), label="zespół anotacji (przerywana)"),
    ]
    fig.legend(handles=uchwyty, loc="lower center", ncol=3, frameon=False, fontsize=10)
    fig.suptitle(
        "Szkic Grounding DINO: 10 klatek z największą różnicą liczby ramek wobec zespołu (w tytule: zespół/detektor)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.035, 1, 0.985))
    SCIEZKA_SIATKI.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(SCIEZKA_SIATKI, format="jpg", pil_kwargs={"quality": 85})
    plt.close(fig)


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _liczba(x, miejsca: int = 0) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return "–"
    if isinstance(x, (int, np.integer)) or miejsca == 0:
        return f"{int(round(float(x))):,}".replace(",", " ")
    tekst = f"{float(x):,.{miejsca}f}".replace(",", " ").replace(".", ",")
    return tekst.replace("-", "−", 1) if tekst.startswith("-") else tekst


def _znak(x: float) -> str:
    return ("+" if x > 0 else "") + _liczba(x, 2)


def _proc(x: float) -> str:
    return "–" if x is None or np.isnan(x) else _liczba(100 * x, 1) + "%"


def _werdykt(obalil) -> str:
    return "–" if obalil is None else ("obalił" if obalil else "nie obalił")


def tabela_md(df: pd.DataFrame) -> str:
    naglowek = "| " + " | ".join(str(k) for k in df.columns) + " |"
    linia = "|" + "---|" * len(df.columns)
    wiersze = ["| " + " | ".join(w if isinstance(w, str) else _liczba(w) for w in r) + " |" for r in df.to_numpy()]
    return "\n".join([naglowek, linia, *wiersze])


def _nazwa_klasy(k: str) -> str:
    return NAZWY_KLAS.get(k, k)


def main(katalog: Path = szkic.KATALOG_WYJSCIA) -> None:
    klatki = klatki_z_listy()
    det = ramki_detektora(katalog)
    zespol = ramki_zespolu(klatki)
    lz = liczby(klatki, det, zespol)
    m = miary_liczby(lz)
    dop = dopasowanie(det, zespol)
    osw = roznica_w_grupach(lz, "oswietlenie")
    czes = roznica_w_grupach(lz, "podzial")
    cz = czasy(katalog)
    najgorsze = najwieksze_roznice(lz)
    p3 = sprawdzian_p3(katalog, klatki)
    p4 = sprawdzian_p4(katalog, klatki)
    ten_sam = sprawdzian_p_ten_sam(katalog, klatki)
    pomyl = pomylenia_klas(det, zespol)
    zaw = zawieranie(det, zespol)
    prog = ramki_w_progach(katalog)
    konf = json.loads((katalog / "konfiguracja.json").read_text(encoding="utf-8"))
    zapisz_podglad(katalog, najgorsze, klatki, det, zespol)

    p1 = {r.klasa: {"recall": r.recall, "obalil": bool(r.recall < PROG_P1)} for r in dop.itertuples()}
    p2 = {
        r.klasa: {"mae": r.mae, "mae_stalej": r.mae_stalej, "obalil": bool(r.mae >= r.mae_stalej)}
        for r in m.itertuples()
        if r.klasa in KLASY
    }
    werdykty = {
        "P1": {k: _werdykt(v["obalil"]) for k, v in p1.items()},
        "P2": {k: _werdykt(v["obalil"]) for k, v in p2.items()},
        "P3": _werdykt(p3["obalil"]),
        "P4": _werdykt(p4["obalil"]),
    }

    tabele = {
        "Tabela 2. Wybrane klatki": pd.DataFrame(
            {
                "Część": ["trening", "walidacja", "razem"],
                "Nagrania": [
                    klatki.loc[klatki["podzial"] == "trening", "nagranie"].nunique(),
                    klatki.loc[klatki["podzial"] == "walidacja", "nagranie"].nunique(),
                    klatki["nagranie"].nunique(),
                ],
                "Klatki": [
                    int((klatki["podzial"] == "trening").sum()),
                    int((klatki["podzial"] == "walidacja").sum()),
                    len(klatki),
                ],
                "Pierwsze nagranie": [
                    klatki.loc[klatki["podzial"] == "trening", "nagranie"].min(),
                    klatki.loc[klatki["podzial"] == "walidacja", "nagranie"].min(),
                    klatki["nagranie"].min(),
                ],
                "Ostatnie nagranie": [
                    klatki.loc[klatki["podzial"] == "trening", "nagranie"].max(),
                    klatki.loc[klatki["podzial"] == "walidacja", "nagranie"].max(),
                    klatki["nagranie"].max(),
                ],
            }
        ),
        "Tabela 3. Czas na klatkę": pd.DataFrame(
            {
                "Przebieg": cz["przebieg"],
                "Urządzenie": cz["urzadzenie"],
                "Klatki": cz["klatki"],
                "Mediana (s)": [_liczba(x, 2) for x in cz["mediana"]],
                "90. percentyl (s)": [_liczba(x, 2) for x in cz["p90"]],
                "Max (s)": [_liczba(x, 2) for x in cz["maksimum"]],
                "Średnio (s)": [_liczba(x, 2) for x in cz["srednio"]],
                "Razem (s)": [_liczba(x, 1) for x in cz["suma"]],
            }
        ),
        "Tabela 4. Liczba ramek na klatce: detektor wobec zespołu (sprawdzian P2)": pd.DataFrame(
            {
                "Klasa": m["klasa"].map(_nazwa_klasy),
                "Ramki zespołu": m["ramki_zespolu"],
                "Ramki detektora": m["ramki_detektora"],
                "MAE na klatkę": [_liczba(x, 2) for x in m["mae"]],
                "Średnia różnica (detektor − zespół)": [_znak(x) for x in m["blad_sredni"]],
                "Klatki z równą liczbą": [f"{n} z {k}" for n, k in zip(m["klatki_rowne"], m["klatki"])],
                "Stała: mediana zespołu": [_liczba(x, 1) for x in m["stala_mediana"]],
                "MAE stałej": [_liczba(x, 2) for x in m["mae_stalej"]],
            }
        ),
        "Tabela 5. Ramki detektora trafione w ramki zespołu, IoU ≥ 0,5 (sprawdzian P1)": pd.DataFrame(
            {
                "Klasa": dop["klasa"].map(_nazwa_klasy),
                "Ramki zespołu": dop["ramki_zespolu"],
                "Ramki detektora": dop["ramki_detektora"],
                "Trafione": dop["trafione"],
                "Recall (zespołu znalezione)": [_proc(x) for x in dop["recall"]],
                "Precision (detektora trafione)": [_proc(x) for x in dop["precision"]],
                "Średnie IoU trafionych": [_liczba(x, 2) for x in dop["srednie_iou_trafionych"]],
            }
        ),
        "Tabela 6. Różnica liczby ramek w oświetleniu i części podziału": pd.DataFrame(
            {
                "Grupa": [
                    *(f"oświetlenie: {g}" for g in osw["oswietlenie"]),
                    *(f"część: {g}" for g in czes["podzial"]),
                ],
                "Klatki": [*osw["klatki"], *czes["klatki"]],
                "Ramki zespołu": [*osw["ramki_zespolu"], *czes["ramki_zespolu"]],
                "Ramki detektora": [*osw["ramki_detektora"], *czes["ramki_detektora"]],
                "Suma |różnic| na klatkę: średnio": [
                    _liczba(x, 2) for x in [*osw["mae_obiektow"], *czes["mae_obiektow"]]
                ],
            }
        ),
        "Tabela 7. 10 klatek z największą różnicą liczby ramek (zespół / detektor)": pd.DataFrame(
            {
                "Klatka": najgorsze["klatka"].str.removesuffix(".jpg"),
                "Część": najgorsze["podzial"],
                "Oświetlenie": najgorsze["oswietlenie"],
                **{
                    NAZWY_KLAS[k].capitalize(): [
                        f"{int(a)} / {int(b)}" for a, b in zip(najgorsze[f"zespol_{k}"], najgorsze[f"detektor_{k}"])
                    ]
                    for k in KLASY
                },
                "Suma |różnic|": najgorsze["roznica"].astype(int),
            }
        ),
        "Tabela 8. Sprawdziany P3 i P4": pd.DataFrame(
            [
                (
                    "P3: te same liczby ramek na CPU co na MPS",
                    f"{p3['te_same']} z {p3['klatki']} klatek ({_proc(p3['udzial'])})" if p3["klatki"] else "–",
                    "< 95%",
                    _werdykt(p3["obalil"]),
                ),
                (
                    "P4: mediana czasu w powtórce wobec przebiegu głównego",
                    f"{_liczba(p4['mediana_powtorka'], 3)} s wobec {_liczba(p4['mediana_glowny'], 3)} s "
                    f"(różnica {_proc(p4['roznica'])})",
                    "> 20%",
                    _werdykt(p4["obalil"]),
                ),
                (
                    "opis: te same liczby ramek w powtórce na MPS",
                    f"{ten_sam['te_same']} z {ten_sam['klatki']} klatek",
                    "–",
                    "–",
                ),
            ],
            columns=["Sprawdzian", "Wynik", "Próg obalenia", "Werdykt"],
        ),
        "Tabela 9. Ramka detektora a najbardziej pokrywająca ją ramka zespołu (IoU ≥ 0,5), klasy": (
            pomyl.rename(index=_nazwa_klasy, columns=_nazwa_klasy).rename_axis("Detektor \\ zespół").reset_index()
        ),
        "Tabela 10. Co leży w czym: środek ramki w ramce innej klasy": pd.DataFrame(
            {
                "Co": zaw["co"],
                "Liczba": [f"{a} z {b} ({_proc(a / b) if b else '–'})" for a, b in zip(zaw["liczba"], zaw["z"])],
            }
        ),
        "Tabela 11. Ramki detektora w klasach według wyniku (przebieg główny)": pd.DataFrame(
            {
                "Klasa": prog["klasa"].map(_nazwa_klasy),
                "Wynik ≥ 0,35 (w YOLO)": prog["w_yolo"],
                "Wynik 0,25-0,35 (tylko ramki.csv)": prog["pasmo_025_035"],
                "Z drugą frazą „pallet” ≥ 0,25 (oba pasma)": prog["druga_paleta_025"],
            }
        ),
    }
    wyniki = {
        "pomylenia_klas": json.loads(pomyl.to_json(orient="index", force_ascii=False)),
        "zawieranie": json.loads(zaw.to_json(orient="records", force_ascii=False)),
        "ramki_w_progach": json.loads(prog.to_json(orient="records", force_ascii=False)),
        "konfiguracja_szkicu": konf,
        "miary_liczby": json.loads(m.to_json(orient="records", force_ascii=False)),
        "dopasowanie": json.loads(dop.to_json(orient="records", force_ascii=False)),
        "oswietlenie": json.loads(osw.to_json(orient="records", force_ascii=False)),
        "czesci": json.loads(czes.to_json(orient="records", force_ascii=False)),
        "czasy": json.loads(cz.to_json(orient="records", force_ascii=False)),
        "najwieksze_roznice": json.loads(najgorsze.to_json(orient="records", force_ascii=False)),
        "p1": p1,
        "p2": p2,
        "p3": p3,
        "p4": p4,
        "powtorka_ten_sam": ten_sam,
        "sprawdziany": werdykty,
    }
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tekst = ["# Tabele raportu docs/c4_prelabel.md", "", "Wygenerowane przez `ocena.py`.", ""]
    for tytul, df in tabele.items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += ["### Sprawdziany", "", "```json", json.dumps(werdykty, ensure_ascii=False, indent=1), "```", ""]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")
    print(json.dumps(werdykty, ensure_ascii=False))


if __name__ == "__main__":
    main()
