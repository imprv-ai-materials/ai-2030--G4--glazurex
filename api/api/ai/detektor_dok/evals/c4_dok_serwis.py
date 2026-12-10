"""Ocena serwisu modułu przy doku (`edge/dok/`) przez HTTP, jak w zakładzie (raport `docs/c4_dok_serwis.md`).

Najpierw uruchom serwis (w osobnym terminalu, z katalogu głównego), potem kroki po kolei:

    GLAZUREX_MODUL_DOKU=dok-symulacja GLAZUREX_DOK_DANE=data_work/dok_serwis/dane \\
        PYTHONPATH=api poetry run python -m edge.dok
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis walidacja       # K1-K3
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis na_zywo         # K7
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis synchronizacja  # K6
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis regula          # K4, K5
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis ilustracje      # docs/img/c4_dok_*
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_dok_serwis tabele

- `walidacja`: 40 operacji walidacyjnych (klipy KL-001…KL-040) przez `POST /operacje` (plik MP4, numer operacji;
  dokument z lokalnej kopii WMS, linia z metadanych klipu), parami naraz, jak moduł na 2 doki (2 wątki ONNX Runtime
  na operację). Po zamknięciu: wynik, przekroczenia, kolaż i klatki dowodowe pobrane przez HTTP ze sprawdzeniem SHA-256.
- `na_zywo`: KL-001 i KL-002 jako dwa strumienie na żywo naraz: `ffmpeg -re` nadaje klip w tempie nagrania jako
  MPEG-TS przez HTTP, a moduł odbiera go dekoderem FFmpeg (tak samo jak RTSP; serwera RTSP na tym komputerze nie ma).
  Koniec strumienia nie zamyka operacji, więc skrypt zamyka ją `POST /operacje/{nr}/zamknij`.
- `synchronizacja`: `doki_bc/synchronizacja_dokow.synchronizuj_modul` przez HTTP do `liczenia_dok` w `glazurex.duckdb`
  (symulacja WMS), dwa razy; potem to samo do wyłączonego adresu (brak sieci).
- `regula`: reguła niezgodności z `doki_bc/zalozenia.yaml` (|licznik − dokument| ≥ 2 szt. dla palet albo kartonów)
  wobec liczenia ręcznego: na walidacji (wyniki serwisu) i na 160 operacjach testowych z zapisanych przewidywań
  licznika v3b strojonego (`wyniki_c4_licznik_v3_test.json`; prawdy testowej nie otwieram ponownie).

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed pierwszym uruchomieniem. „Dokument zły” znaczy, że
liczba z dokumentu różni się od liczenia ręcznego (`klipy_*_gt`) w paletach albo kartonach.
- K1. Serwis liczy to samo co oceniony licznik v4 (docs/c4_edge.md, ONNX, każda klatka). Sprawdzian: palety i kartony
  z serwisu wobec `wyniki_c4_edge.json` (`onnx_co_1`), 40 operacji. Próg obalenia: inna liczba w którejkolwiek.
- K2. Dowody pokrywają wynik i nie zmieniły się po drodze. Sprawdzian: w każdym liczeniu suma zaliczonych przekroczeń
  ze znakiem kierunku operacji = wynik licznika (palety i kartony); SHA-256 każdego kolażu i każdej klatki dowodowej
  pobranej przez HTTP = skrót zapisany przy liczeniu. Próg obalenia: choć jedno liczenie albo jeden plik niezgodny.
- K3. Moduł nadąża za dwiema kamerami razem z zapisem dowodów. Sprawdzian: FPS każdego z 40 liczeń przy 2 operacjach
  naraz. Próg obalenia: którekolwiek < 15.
- K4. Niezgodność od 2 sztuk wskazuje raczej błąd dokumentu niż błąd licznika. Sprawdzian: wśród operacji
  walidacyjnych oznaczonych jako niezgodne odsetek tych, w których dokument jest zły. Próg obalenia: < 50%.
- K5. To samo na 160 operacjach testowych (licznik v3b strojony; ONNX dał na walidacji te same liczby, E2 w
  docs/c4_edge.md). Próg obalenia: < 50%.
- K6. Synchronizacja przenosi każde zamknięte liczenie raz i bez zmian. Sprawdzian: po synchronizacji przez HTTP
  w `liczenia_dok` jest tyle wierszy modułu, ile zamkniętych liczeń na module, SHA-256 kolaży na serwerze = skróty
  z modułu, a drugie uruchomienie nie dodaje wierszy; adres bez modułu daje `brak_polaczenia`. Próg obalenia: inna
  liczba wierszy, niezgodny skrót, nowe wiersze przy drugim uruchomieniu albo inny stan bez sieci.
- K7. Strumień na żywo liczy tak samo jak plik. Sprawdzian: KL-001 i KL-002 na żywo naraz wobec ich liczeń z pliku
  w kroku `walidacja`. Próg obalenia: inna liczba palet albo kartonów.

Wyniki: `wyniki_c4_dok_serwis.json` i `tabele_c4_dok_serwis.md` obok.
"""

import argparse
import hashlib
import json
import os
import subprocess
import time
from datetime import date
from pathlib import Path

import httpx
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.ai.detektor_dok.evals import c4_licznik_v3 as v3
from api.contexts_boundaries.doki_bc import synchronizacja_dokow as sync

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_c4_dok_serwis.json"
TABELE = KATALOG / "tabele_c4_dok_serwis.md"
WYNIKI_EDGE = KATALOG / "wyniki_c4_edge.json"
WYNIKI_TESTU_V3 = KATALOG / "wyniki_c4_licznik_v3_test.json"
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"
ADRES = os.environ.get("GLAZUREX_DOK_ADRES", "http://127.0.0.1:8105")
KLIPY_NA_ZYWO = ("KL-001", "KL-002")
PORT_NA_ZYWO = 8090
FPS_KAMERY = 15.0
KLASY = (("paleta", "palety"), ("karton", "kartony"))


def _wczytaj() -> dict:
    return json.loads(WYNIKI.read_text(encoding="utf-8")) if WYNIKI.exists() else {}


def _zapisz(klucz: str, wartosc) -> None:
    w = _wczytaj()
    w[klucz], w["data"] = wartosc, date.today().isoformat()
    WYNIKI.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")


def _czekaj(k: httpx.Client, nr: str, stany=("zamkniete",), limit_s: float = 900) -> dict:
    koniec = time.time() + limit_s
    while time.time() < koniec:
        w = k.get(f"/operacje/{nr}").json()
        if w["stan"] in stany:
            return w
        if w["stan"] == "blad":
            raise RuntimeError(f"{nr}: {w.get('blad')}")
        time.sleep(0.5)
    raise TimeoutError(nr)


def _sprawdz_dowody(k: httpx.Client, w: dict) -> dict:
    """Kolaż i klatki dowodowe przez HTTP: SHA-256 wobec zapisanych; suma zaliczonych przekroczeń wobec wyniku."""
    nr = w["nr_operacji"]
    zly = []
    if hashlib.sha256(k.get(f"/operacje/{nr}/kolaz").content).hexdigest() != w["sha256_kolazu"]:
        zly.append("kolaz")
    przekroczenia = k.get(f"/operacje/{nr}/przekroczenia").json()
    for p in przekroczenia:
        tresc = k.get(f"/operacje/{nr}/przekroczenia/{p['id']}/klatka").content
        if hashlib.sha256(tresc).hexdigest() != p["sha256"]:
            zly.append(f"klatka-{p['id']}")
    return {
        "przekroczenia": len(przekroczenia),
        "zaliczone": sum(1 for p in przekroczenia if p["zaliczone"]),
        "pliki_sprawdzone": 1 + len(przekroczenia),
        "pliki_niezgodne": zly,
        "zgodne_z_wynikiem": bool(w["szczegoly"]["przekroczenia_zgodne_z_wynikiem"]),
    }


def _wiersz(w: dict, dowody: dict, klip: dict) -> dict:
    return {
        "id_klipu": klip["id_klipu"],
        "nr_operacji": w["nr_operacji"],
        "typ": w["typ"],
        "oswietlenie": klip["oswietlenie"],
        "palety": w["palety"],
        "kartony": w["kartony"],
        "palety_wg_dokumentu": w["palety_wg_dokumentu"],
        "kartony_wg_dokumentu": w["kartony_wg_dokumentu"],
        "roznica_palet": w["roznica_palet"],
        "roznica_kartonow": w["roznica_kartonow"],
        "wynik": w["wynik"],
        "klatki": w["klatki"],
        "fps": w["fps"],
        "sha256_kolazu": w["sha256_kolazu"],
        "zrodla_danych": w["zrodla_danych"],
        **dowody,
    }


def krok_walidacja() -> dict:
    klipy = v3.klipy_walidacji().to_dict(orient="records")
    wiersze = []
    with httpx.Client(base_url=ADRES, timeout=120) as k:
        zdrowie = k.get("/health").json()
        for i in range(0, len(klipy), 2):
            para = klipy[i : i + 2]
            start = time.perf_counter()
            for klip in para:
                r = k.post(
                    "/operacje",
                    json={"nr_operacji": klip["nr_operacji"], "zrodlo": f"data/wideo/klipy/{klip['id_klipu']}.mp4"},
                )
                r.raise_for_status()
            wyniki = [_czekaj(k, klip["nr_operacji"]) for klip in para]
            sciana = time.perf_counter() - start
            for klip, w in zip(para, wyniki):
                wiersze.append(_wiersz(w, _sprawdz_dowody(k, w), klip) | {"sciana_pary_s": round(sciana, 2)})
                print(f"{klip['id_klipu']}: palety {w['palety']}, kartony {w['kartony']}, {w['wynik']}, {w['fps']} fps")
    _zapisz("walidacja", {"modul": zdrowie, "operacje": wiersze})
    return wiersze


def krok_na_zywo() -> dict:
    klipy = {k["id_klipu"]: k for k in v3.klipy_walidacji().to_dict(orient="records")}
    nadajniki, wiersze = [], []
    with httpx.Client(base_url=ADRES, timeout=120) as k:
        for j, id_klipu in enumerate(KLIPY_NA_ZYWO):
            adres = f"http://127.0.0.1:{PORT_NA_ZYWO + j}/{id_klipu}.ts"
            nadajniki.append(
                subprocess.Popen(
                    [
                        "ffmpeg",
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-re",
                        "-i",
                        f"data/wideo/klipy/{id_klipu}.mp4",
                        "-c",
                        "copy",
                        "-f",
                        "mpegts",
                        "-listen",
                        "1",
                        adres,
                    ],
                    cwd=KATALOG_GLOWNY,
                )
            )
            time.sleep(1.0)
            r = k.post("/operacje", json={"nr_operacji": klipy[id_klipu]["nr_operacji"], "zrodlo": adres})
            r.raise_for_status()
            print(f"{id_klipu}: na żywo z {adres}")
        for id_klipu in KLIPY_NA_ZYWO:
            nr = klipy[id_klipu]["nr_operacji"]
            _czekaj(k, nr, stany=("zrodlo_zakonczone",))
            w = k.post(f"/operacje/{nr}/zamknij").json()
            wiersze.append(
                _wiersz(w, _sprawdz_dowody(k, w), klipy[id_klipu]) | {"zrodlo": w["zrodlo"], "sekundy": w["sekundy"]}
            )
            print(f"{id_klipu}: palety {w['palety']}, kartony {w['kartony']}, {w['klatki']} klatek w {w['sekundy']} s")
    for n in nadajniki:
        n.wait(timeout=30)
    _zapisz("na_zywo", wiersze)
    return wiersze


def krok_synchronizacja() -> dict:
    with httpx.Client(base_url=ADRES, timeout=60) as k:
        zdrowie_przed = k.get("/health").json()
    pierwsza = sync.synchronizuj_modul(ADRES)
    druga = sync.synchronizuj_modul(ADRES)
    bez_sieci = sync.synchronizuj_modul("http://127.0.0.1:9")
    with httpx.Client(base_url=ADRES, timeout=60) as k:
        zamkniete = [lc for lc in k.get("/operacje", params={"limit": 500}).json() if lc["stan"] == "zamkniete"]
        zdrowie_po = k.get("/health").json()
    modul = zdrowie_przed["modul"]
    katalog = sync.katalog_dowodow()
    with sync.polacz_baze() as con:
        baza = con.execute(
            "SELECT id, sha256_kolazu, plik_kolazu_centralny, wynik FROM liczenia_dok WHERE modul = ?", [modul]
        ).fetchall()
        przekroczenia = con.execute(
            "SELECT count(*) FROM liczenia_dok_przekroczenia WHERE modul = ?", [modul]
        ).fetchone()[0]
    niezgodne = [
        i
        for i, sha, plik, _ in baza
        if not (katalog / plik).exists() or hashlib.sha256((katalog / plik).read_bytes()).hexdigest() != sha
    ]
    w = {
        "modul": modul,
        "baza": str(sync.sciezka_bazy().relative_to(KATALOG_GLOWNY)),
        "zamkniete_na_module": len(zamkniete),
        "wiersze_liczenia_dok": len(baza),
        "wiersze_przekroczen": int(przekroczenia),
        "kolaze_niezgodne": niezgodne,
        "pierwsza": pierwsza,
        "druga": druga,
        "bez_sieci": bez_sieci,
        "oczekujace_po": zdrowie_po["oczekujace_na_serwer"],
        "wyniki_w_bazie": {k: int(v) for k, v in pd.Series([r[3] for r in baza]).value_counts().items()},
    }
    w["obalil"] = bool(
        w["wiersze_liczenia_dok"] != w["zamkniete_na_module"]
        or niezgodne
        or druga["nowe"] != 0
        or bez_sieci["stan"] != "brak_polaczenia"
    )
    _zapisz("synchronizacja", w)
    print(
        json.dumps(
            {k: v for k, v in w.items() if k not in ("pierwsza", "druga", "bez_sieci")}, ensure_ascii=False, default=str
        )
    )
    return w


def ocena_reguly(d: pd.DataFrame, prog: int, kol_licznika: dict) -> dict:
    """Reguła niezgodności wobec liczenia ręcznego. `d` ma prawdę, dokument i licznik dla palet i kartonów."""
    dok_zly = (d["palety_wg_dokumentu"] != d["palety_gt"]) | (d["kartony_wg_dokumentu"] != d["kartony_gt"])
    dok_zly_o_prog = ((d["palety_wg_dokumentu"] - d["palety_gt"]).abs() >= prog) | (
        (d["kartony_wg_dokumentu"] - d["kartony_gt"]).abs() >= prog
    )
    oznaczone = ((d[kol_licznika["paleta"]] - d["palety_wg_dokumentu"]).abs() >= prog) | (
        (d[kol_licznika["karton"]] - d["kartony_wg_dokumentu"]).abs() >= prog
    )
    trafne = int((oznaczone & dok_zly).sum())
    return {
        "operacje": int(len(d)),
        "oznaczone": int(oznaczone.sum()),
        "oznaczone_dokument_zly": trafne,
        "oznaczone_dokument_dobry": int((oznaczone & ~dok_zly).sum()),
        "udzial_trafnych": trafne / int(oznaczone.sum()) if oznaczone.sum() else None,
        "dokument_zly": int(dok_zly.sum()),
        "dokument_zly_o_prog": int(dok_zly_o_prog.sum()),
        "dokument_zly_o_prog_nieoznaczone": int((dok_zly_o_prog & ~oznaczone).sum()),
        "oznaczone_operacje": d.loc[oznaczone, "id_klipu"].tolist(),
        "falszywe_alarmy": d.loc[
            oznaczone & ~dok_zly,
            [
                "id_klipu",
                "typ",
                "palety_gt",
                "palety_wg_dokumentu",
                kol_licznika["paleta"],
                "kartony_gt",
                "kartony_wg_dokumentu",
                kol_licznika["karton"],
            ],
        ].to_dict(orient="records"),
        "obalil": bool(not oznaczone.sum() or trafne / oznaczone.sum() < 0.5),
    }


def krok_regula() -> dict:
    prog = int(yaml.safe_load(ZALOZENIA.read_text(encoding="utf-8"))["niezgodnosc_z_dokumentem"]["prog_sztuk"])
    w = _wczytaj()
    serwis = pd.DataFrame(w["walidacja"]["operacje"])
    prawda = v3.klipy_walidacji()[["id_klipu", "palety_gt", "kartony_gt"]]
    d_val = serwis.merge(prawda, on="id_klipu", validate="one_to_one")
    k4 = ocena_reguly(d_val, prog, {"paleta": "palety", "karton": "kartony"})
    oznaczone_serwis = set(d_val.loc[d_val["wynik"] == "niezgodnosc_do_potwierdzenia", "id_klipu"])
    k4["zgodne_z_oznaczeniem_serwisu"] = oznaczone_serwis == set(k4["oznaczone_operacje"])
    test = pd.DataFrame(json.loads(WYNIKI_TESTU_V3.read_text(encoding="utf-8"))["operacje"])
    k5 = ocena_reguly(
        test.rename(columns={"paleta_dokument": "palety_wg_dokumentu", "karton_dokument": "kartony_wg_dokumentu"}),
        prog,
        {"paleta": "paleta_linia_z_kierunkiem", "karton": "karton_linia_z_kierunkiem"},
    )
    wynik = {"prog_sztuk": prog, "K4_walidacja": k4, "K5_test": k5}
    _zapisz("regula", wynik)
    print(json.dumps(wynik, ensure_ascii=False, indent=1))
    return wynik


KLIP_ILUSTRACJI = "KL-011"


def krok_ilustracje() -> None:
    """Kolaż i pierwsza klatka dowodowa operacji KL-011 z modułu (HTTP) do docs/img/ (kolaż zmniejszony)."""
    import cv2
    import numpy as np

    nr = next(
        k["nr_operacji"] for k in v3.klipy_walidacji().to_dict(orient="records") if k["id_klipu"] == KLIP_ILUSTRACJI
    )
    katalog = KATALOG_GLOWNY / "docs" / "img"
    with httpx.Client(base_url=ADRES, timeout=60) as k:
        kolaz = cv2.imdecode(np.frombuffer(k.get(f"/operacje/{nr}/kolaz").content, np.uint8), cv2.IMREAD_COLOR)
        pierwsze = k.get(f"/operacje/{nr}/przekroczenia").json()[0]
        klatka = k.get(f"/operacje/{nr}/przekroczenia/{pierwsze['id']}/klatka").content
    skala = 1400 / kolaz.shape[1]
    cv2.imwrite(
        str(katalog / f"c4_dok_kolaz_{KLIP_ILUSTRACJI}.jpg"),
        cv2.resize(kolaz, (1400, int(kolaz.shape[0] * skala)), interpolation=cv2.INTER_AREA),
        [cv2.IMWRITE_JPEG_QUALITY, 85],
    )
    (katalog / f"c4_dok_klatka_{KLIP_ILUSTRACJI}.jpg").write_bytes(klatka)


def sprawdziany(w: dict) -> dict:
    s = {}
    if "walidacja" in w:
        d = pd.DataFrame(w["walidacja"]["operacje"])
        edge = pd.DataFrame(json.loads(WYNIKI_EDGE.read_text(encoding="utf-8"))["wiernosc"]["operacje"])
        d = d.merge(edge[["id_klipu", "paleta_onnx_co_1", "karton_onnx_co_1"]], on="id_klipu")
        rozne = d[(d["palety"] != d["paleta_onnx_co_1"]) | (d["kartony"] != d["karton_onnx_co_1"])]["id_klipu"].tolist()
        s["K1"] = {"operacje": len(d), "inne": rozne, "obalil": bool(rozne)}
        zle_liczenia = d[~d["zgodne_z_wynikiem"]]["id_klipu"].tolist()
        zle_pliki = sum(len(x) for x in d["pliki_niezgodne"])
        s["K2"] = {
            "liczenia_niezgodne": zle_liczenia,
            "pliki_sprawdzone": int(d["pliki_sprawdzone"].sum()),
            "pliki_niezgodne": int(zle_pliki),
            "przekroczenia": int(d["przekroczenia"].sum()),
            "zaliczone": int(d["zaliczone"].sum()),
            "obalil": bool(zle_liczenia or zle_pliki),
        }
        s["K3"] = {
            "fps_min": float(d["fps"].min()),
            "fps_mediana": float(d["fps"].median()),
            "klip_najwolniejszy": d.loc[d["fps"].idxmin(), "id_klipu"],
            "obalil": bool(d["fps"].min() < FPS_KAMERY),
        }
    if "regula" in w:
        s["K4"] = w["regula"]["K4_walidacja"]
        s["K5"] = w["regula"]["K5_test"]
    if "synchronizacja" in w:
        s["K6"] = {k: v for k, v in w["synchronizacja"].items() if k not in ("pierwsza", "druga", "bez_sieci")}
    if "na_zywo" in w and "walidacja" in w:
        plik = {x["id_klipu"]: x for x in w["walidacja"]["operacje"]}
        porownanie = [
            {
                "id_klipu": x["id_klipu"],
                "na_zywo": (x["palety"], x["kartony"]),
                "plik": (plik[x["id_klipu"]]["palety"], plik[x["id_klipu"]]["kartony"]),
            }
            for x in w["na_zywo"]
        ]
        s["K7"] = {"porownanie": porownanie, "obalil": any(p["na_zywo"] != p["plik"] for p in porownanie)}
    return s


def tabele() -> str:
    w = _wczytaj()
    s = sprawdziany(w)
    cz = ["# Tabele do docs/c4_dok_serwis.md (generuje c4_dok_serwis.py)\n"]
    if "walidacja" in w:
        d = pd.DataFrame(w["walidacja"]["operacje"])
        cz.append("## Operacje walidacyjne przez serwis (2 naraz)\n")
        kol = [
            "id_klipu",
            "nr_operacji",
            "typ",
            "oswietlenie",
            "palety",
            "palety_wg_dokumentu",
            "kartony",
            "kartony_wg_dokumentu",
            "wynik",
            "klatki",
            "fps",
            "przekroczenia",
            "zaliczone",
        ]
        cz.append(v3._tabela(d[kol].to_dict(orient="records")))
        cz.append(f"\nWyniki: {d['wynik'].value_counts().to_dict()}\n")
    if "na_zywo" in w:
        cz.append("## Strumień na żywo\n")
        kol = ["id_klipu", "zrodlo", "palety", "kartony", "wynik", "klatki", "sekundy", "fps"]
        cz.append(v3._tabela(pd.DataFrame(w["na_zywo"])[kol].to_dict(orient="records")))
    cz.append("\n## Sprawdziany\n")
    cz.append("```json\n" + json.dumps(s, ensure_ascii=False, indent=1, default=str) + "\n```")
    tekst = "\n".join(cz) + "\n"
    TABELE.write_text(tekst, encoding="utf-8")
    return tekst


def main() -> None:
    parser = argparse.ArgumentParser(description="Ocena serwisu modułu przy doku przez HTTP.")
    parser.add_argument("krok", choices=["walidacja", "na_zywo", "synchronizacja", "regula", "ilustracje", "tabele"])
    krok = parser.parse_args().krok
    {
        "walidacja": krok_walidacja,
        "na_zywo": krok_na_zywo,
        "synchronizacja": krok_synchronizacja,
        "regula": krok_regula,
        "ilustracje": krok_ilustracje,
        "tabele": lambda: None,
    }[krok]()
    w = _wczytaj()
    if w:
        w["sprawdziany"] = sprawdziany(w)
        WYNIKI.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    print(tabele())


if __name__ == "__main__":
    main()
