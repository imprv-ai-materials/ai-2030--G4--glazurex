"""Rysunki i tabela uczenia do raportu `docs/c4_detektor_v2.md` (Liczenie palet v2: YOLO26n w trzech wersjach).

Uruchomienie z katalogu głównego repozytorium, po uczeniu wersji i `evals/porownanie.py`:

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_detektor_v2

Rysunki biorą klatki tylko z części `trening` i `walidacja` podziału grupowego (klatek testu nie pokazuję):
- `docs/img/c4_detektor_v2_kartony.jpg`: przewidywania v2a i v2c (pewność ≥ 0,25) na dwóch klatkach walidacji, na
  których v2a rysuje najwięcej kartonów leżących na paletach (≥ 50% pola ramki kartonu w ramce palety v2); dwie
  klatki z różnych nagrań;
- `docs/img/c4_detektor_v2_przeciek.jpg`: klatka testu podziału losowego (v2b) z części `trening` podziału grupowego,
  która ma najwięcej ramek powtórzonych (ta sama klasa, IoU ≥ 0,9) w klatce treningu v2b z tego samego nagrania, obok
  tej klatki treningu; ramki v2.
Tabela uczenia pochodzi z `versions/<wersja>/artefakty.json`. Wyniki: `wyniki_c4_detektor_v2.json` obok.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo
from api.ai.detektor_dok import zbiory_yolo
from api.ai.detektor_dok.anotacje_v2 import KATALOG_KLATEK, udzial_pola
from api.ai.detektor_dok.base import KLASY
from api.ai.detektor_dok.evals.porownanie import NAZWY_WERSJI, _iou
from api.ai.detektor_dok.yolo_v2 import KATALOG_WERSJI, DetektorYolo

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c4_detektor_v2.json"
RYSUNEK_KARTONY = KATALOG_GLOWNY / "docs" / "img" / "c4_detektor_v2_kartony.jpg"
RYSUNEK_PRZECIEK = KATALOG_GLOWNY / "docs" / "img" / "c4_detektor_v2_przeciek.jpg"
PROG_PEWNOSCI = 0.25
KOLORY = {"paleta": "#2a78d6", "karton": "#eb6834", "wozek_widlowy": "#1baf7a", "osoba": "#e87ba4"}
NAZWY_KLAS = {"paleta": "paleta", "karton": "karton", "wozek_widlowy": "wózek widłowy", "osoba": "osoba"}
SZER, WYS = 900, 506


def _czcionka(rozmiar: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans")), rozmiar)


def _rgb(kolor: str) -> tuple[int, int, int]:
    return tuple(int(kolor[i : i + 2], 16) for i in (1, 3, 5))


def ramki_v2(zbior: str, czesc: str, klatka: str) -> list[tuple[str, np.ndarray]]:
    """Ramki z pliku YOLO zbioru w pikselach klatki 1280 × 720."""
    tekst = (zbiory_yolo.KATALOG_ZBIOROW / zbior / "labels" / czesc / f"{klatka.removesuffix('.jpg')}.txt").read_text()
    ramki = []
    for linia in tekst.splitlines():
        if linia.strip():
            k, xc, yc, w, h = (float(v) for v in linia.split()[:5])
            ramki.append(
                (
                    KLASY[int(k)],
                    np.array([(xc - w / 2) * 1280, (yc - h / 2) * 720, (xc + w / 2) * 1280, (yc + h / 2) * 720]),
                )
            )
    return ramki


def _panel(klatka: str, ramki: list[tuple[str, np.ndarray, float | None]], podpis: str) -> Image.Image:
    obraz = Image.fromarray(wideo.wczytaj_rgb(f"{KATALOG_KLATEK}/{klatka}"))
    rys = ImageDraw.Draw(obraz)
    for klasa, r, pewnosc in ramki:
        rys.rectangle(list(r), outline=_rgb(KOLORY[klasa]), width=3)
        if pewnosc is not None:
            rys.text((r[0] + 3, r[1] + 2), f"{pewnosc:.2f}", fill=_rgb(KOLORY[klasa]), font=_czcionka(18))
    obraz = obraz.resize((SZER, WYS), Image.LANCZOS)
    wynik = Image.new("RGB", (SZER, WYS + 40), (255, 255, 255))
    wynik.paste(obraz, (0, 40))
    ImageDraw.Draw(wynik).text((6, 8), podpis, fill=(20, 20, 20), font=_czcionka(20))
    return wynik


def _zloz(tytul: str, wiersze: list[list[Image.Image]], sciezka: Path) -> None:
    odstep = 16
    szer = max(sum(p.width for p in w) + odstep * (len(w) + 1) for w in wiersze)
    wys = sum(max(p.height for p in w) for w in wiersze) + odstep * len(wiersze) + 60 + 40
    calosc = Image.new("RGB", (szer, wys), (255, 255, 255))
    rys = ImageDraw.Draw(calosc)
    rys.text((odstep, 12), tytul, fill=(0, 0, 0), font=_czcionka(26))
    y = 60
    for w in wiersze:
        x = odstep
        for p in w:
            calosc.paste(p, (x, y))
            x += p.width + odstep
        y += max(p.height for p in w) + odstep
    x = odstep
    czcionka = _czcionka(19)
    for klasa in KLASY:
        rys.rectangle([x, y + 3, x + 26, y + 20], outline=_rgb(KOLORY[klasa]), width=3)
        x += 33
        rys.text((x, y), NAZWY_KLAS[klasa], fill=(40, 40, 40), font=czcionka)
        x += int(rys.textlength(NAZWY_KLAS[klasa], font=czcionka)) + 24
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    calosc.save(sciezka, format="JPEG", quality=88)


def _kartony_na_paletach(przewidywania: list, palety: list[np.ndarray]) -> int:
    kartony = [r for k, r, _ in przewidywania if k == "karton"]
    if not kartony or not palety:
        return 0
    return int((udzial_pola(np.array(kartony), np.array(palety)).max(axis=1) >= 0.5).sum())


def rysunek_kartony() -> dict:
    """v2a i v2c na klatkach walidacji grupowej: dwie klatki, na których v2a rysuje najwięcej kartonów na paletach."""
    podzial = zbiory_yolo.wczytaj_podzial("c_v2_grupowy")
    walidacja = podzial[podzial["czesc"] == "walidacja"]
    modele = {w: DetektorYolo(w) for w in ("v2a_zespol", "v2c_grupowy")}
    wiersze = []
    for r in walidacja.itertuples():
        obraz = wideo.wczytaj_rgb(f"{KATALOG_KLATEK}/{r.klatka}")
        prawda = ramki_v2("c_v2_grupowy", "walidacja", r.klatka)
        palety = [b for k, b in prawda if k == "paleta"]
        wiersz = {"klatka": r.klatka, "nagranie": r.nagranie}
        for w, m in modele.items():
            p = [(x.klasa, np.array([x.x0, x.y0, x.x1, x.y1]), x.pewnosc) for x in m.wykryj(obraz, PROG_PEWNOSCI)]
            wiersz[w] = p
            wiersz[f"{w}_kartony"] = sum(k == "karton" for k, _, _ in p)
            wiersz[f"{w}_kartony_na_paletach"] = _kartony_na_paletach(p, palety)
        wiersz["kartony_v2"] = sum(k == "karton" for k, _ in prawda)
        wiersze.append(wiersz)
    df = pd.DataFrame(wiersze)
    df = df.sort_values(["v2a_zespol_kartony_na_paletach", "klatka"], ascending=[False, True])
    wybrane = df.drop_duplicates("nagranie").head(2)
    panele = []
    for w in wybrane.itertuples():
        rzad = []
        for wersja in ("v2a_zespol", "v2c_grupowy"):
            p = getattr(w, wersja)
            kartony = sum(k == "karton" for k, _, _ in p)
            podpis = (
                f"{NAZWY_WERSJI[wersja]}: {w.klatka.removesuffix('.jpg')} · kartony {kartony}"
                f" (na paletach {getattr(w, wersja + '_kartony_na_paletach')}) · v2: kartony {w.kartony_v2}"
            )
            rzad.append(_panel(w.klatka, p, podpis))
        panele.append(rzad)
    _zloz(
        "v2a (ramki zespołu) i v2c (ramki v2) na tych samych klatkach walidacji, pewność ≥ 0,25",
        panele,
        RYSUNEK_KARTONY,
    )
    podsumowanie = {
        "klatki_walidacji": len(df),
        "kartony_v2a": int(df["v2a_zespol_kartony"].sum()),
        "kartony_v2a_na_paletach": int(df["v2a_zespol_kartony_na_paletach"].sum()),
        "kartony_v2c": int(df["v2c_grupowy_kartony"].sum()),
        "kartony_v2c_na_paletach": int(df["v2c_grupowy_kartony_na_paletach"].sum()),
        "kartony_v2_prawda": int(df["kartony_v2"].sum()),
        "klatki_z_kartonem_v2a_na_palecie": int((df["v2a_zespol_kartony_na_paletach"] > 0).sum()),
        "klatki_z_kartonem_v2c_na_palecie": int((df["v2c_grupowy_kartony_na_paletach"] > 0).sum()),
    }
    return {
        "podsumowanie_walidacji": podsumowanie,
        "klatki": [
            {
                "klatka": w.klatka,
                **{
                    k: int(getattr(w, k))
                    for k in (
                        "v2a_zespol_kartony",
                        "v2a_zespol_kartony_na_paletach",
                        "v2c_grupowy_kartony",
                        "v2c_grupowy_kartony_na_paletach",
                        "kartony_v2",
                    )
                },
            }
            for w in wybrane.itertuples()
        ],
    }


def rysunek_przeciek(prog_iou: float = 0.9) -> dict:
    """Klatka testu v2b (z części trening podziału grupowego) i najbardziej podobna klatka treningu v2b z nagrania."""
    podzial = zbiory_yolo.wczytaj_podzial("b_v2_losowy")
    test = podzial[(podzial["czesc"] == "test") & (podzial["podzial_grupowy"] == "trening")]
    trening = podzial[podzial["czesc"] == "trening"]
    najlepsza = None
    for t in test.itertuples():
        rt = ramki_v2("b_v2_losowy", "test", t.klatka)
        for u in trening[trening["nagranie"] == t.nagranie].itertuples():
            ru = ramki_v2("b_v2_losowy", "trening", u.klatka)
            powtorzone = 0
            for klasa, r in rt:
                kandydaci = [b for k, b in ru if k == klasa]
                if kandydaci and (_iou(r[None, :], np.array(kandydaci))[0] >= prog_iou).any():
                    powtorzone += 1
            kandydat = (powtorzone, -abs(len(rt) - len(ru)), t.klatka, u.klatka, len(rt))
            if najlepsza is None or kandydat[:2] > najlepsza[:2]:
                najlepsza = kandydat
    powtorzone, _, k_test, k_tren, ramki_testu = najlepsza
    panele = [
        [
            _panel(
                k_test,
                [(k, r, None) for k, r in ramki_v2("b_v2_losowy", "test", k_test)],
                f"TEST v2b: {k_test.removesuffix('.jpg')} · ramek {ramki_testu}, powtórzonych {powtorzone}",
            ),
            _panel(
                k_tren,
                [(k, r, None) for k, r in ramki_v2("b_v2_losowy", "trening", k_tren)],
                f"TRENING v2b: {k_tren.removesuffix('.jpg')} (to samo nagranie)",
            ),
        ]
    ]
    _zloz("Podział losowy: klatka testu i klatka treningu z tego samego nagrania (ramki v2)", panele, RYSUNEK_PRZECIEK)
    return {
        "klatka_testu": k_test,
        "klatka_treningu": k_tren,
        "ramki_testu": ramki_testu,
        "ramki_powtorzone": powtorzone,
        "prog_iou": prog_iou,
    }


def tabela_uczenia() -> list[dict]:
    wiersze = []
    for wersja in ("v2a_zespol", "v2b_losowy", "v2c_grupowy"):
        for ziarno, sciezka in (
            (0, KATALOG_WERSJI / wersja / "artefakty.json"),
            (1, KATALOG_WERSJI / wersja / "artefakty" / "ziarno_1" / "artefakty.json"),
        ):
            if not sciezka.exists():
                continue
            o = json.loads(sciezka.read_text(encoding="utf-8"))
            u = o["uczenie"]
            wiersze.append(
                {
                    "wersja": wersja,
                    "ziarno": ziarno,
                    "zbior": o["zbior"]["nazwa"],
                    "epoki": u["epochs"],
                    "najlepsza_epoka": u["najlepsza_epoka"],
                    "map50_walidacji": u["map50_walidacji_najlepszej"],
                    "map50_95_walidacji": u["map50_95_walidacji_najlepszej"],
                    "minuty": u["sekundy"] / 60,
                    "urzadzenie": u["urzadzenie"],
                }
            )
    return wiersze


def main() -> None:
    wyniki = {"uczenie": tabela_uczenia(), "kartony": rysunek_kartony(), "przeciek": rysunek_przeciek()}
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in wyniki.items() if k != "uczenie"}, ensure_ascii=False, indent=1))
    print(pd.DataFrame(wyniki["uczenie"]).to_string())


if __name__ == "__main__":
    main()
