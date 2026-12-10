"""C3: stacja wizyjna na sortowni (`edge/sortownia/`): czas odpowiedzi, zgodność decyzji, Grad-CAM i synchronizacja
(docs/c3_sortownia.md).

Uruchomienie z katalogu głównego repozytorium, etapami (każdy dopisuje swoją część do `wyniki_c3_sortownia.json`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap gradcam
    # stacja lokalnie, na osobnym katalogu danych:
    GLAZUREX_SORTOWNIA_DANE=/tmp/c3_sortownia GLAZUREX_STACJA=pomiar-lokalnie PYTHONPATH=api \
        poetry run python -m edge.sortownia &
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap lokalnie
    docker build -f edge/sortownia/Dockerfile -t glazurex/sortownia:pomiar .
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap docker
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia --etap synchronizacja   # stacja lokalnie
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_sortownia                         # tabele

Zdjęcia do pomiaru (z puli, żadne z walidacji ani testów): te same 500 losowych zdjęć z taśmy co w docs/c3_edge.md
(`c3_edge.zdjecia_czasu`). Do nich dochodzą wszystkie pozostałe zdjęcia z taśmy, którym `v3_al` dał P(ok) poniżej
progu (`predykcje/v3_al_pula_tasma.csv` z docs/c3_prog.md). Dzięki temu ścieżkę z Grad-CAM mierzymy na
kilkudziesięciu płytkach, a nie na kilku. Wysyłamy je jedno po drugim przez HTTP z tego samego komputera
(`edge/sortownia/pomiar.py`), po 20 żądaniach rozgrzewki.
- `lokalnie`: serwis uruchomiony bezpośrednio na macOS (Apple M4), klient na tym samym komputerze.
- `docker`: obraz `edge/sortownia/Dockerfile` (linux/arm64) z `--network none` (bez żadnej sieci) i `--cpus 4`.
  Klient działa w tym samym kontenerze (`docker exec`), bo bez sieci nie da się wejść do kontenera z zewnątrz.
- `synchronizacja`: serwer zabiera wyniki stacji lokalnej po etapie `lokalnie`
  (`jakosc_bc/synchronizacja_sortowni.py`): zapis do tymczasowej bazy (nie do `jakosc_operacje.duckdb`), zdjęcia do
  `sortownia_zdjecia/<stacja>/` i zadania w prawdziwym Label Studio (dev). Po sprawdzeniu skrypt sprząta:
  usuwa projekt Label Studio, jeśli to on go założył, i katalog zdjęć tej stacji.
- `gradcam`: 30 zdjęć z wadą z walidacji (po kolei według `id_zdjecia`). Grad-CAM z ONNX
  (`v4_onnx`, `Model.gradcam`) przeskalowany jak w pytorch-grad-cam (cv2.resize) porównany z pytorch-grad-cam
  (`GradCAM`, warstwa `bn2` `v3_al` w PyTorch) dla tej samej klasy, czyli najbardziej prawdopodobnej klasy ≠ `ok`.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed pomiarem. Znałem wtedy czasy z
próbnego uruchomienia (2 zdjęcia lokalnie: 16 i 10 ms; 30 zdjęć w kontenerze: p99 24 ms) i różnice Grad-CAM na 5
zdjęciach z próby (najwięcej 0,0099).
- S1. Od przyjęcia zdjęcia do odpowiedzi mija najwyżej `BUDZET_MS` ms. Sprawdzian: p99 czasu klienta (wysłanie zdjęcia
  → cała odpowiedź) osobno dla płytek przepuszczonych i do kontrolera (z Grad-CAM), w każdym przebiegu. Próg
  obalenia: p99 > `BUDZET_MS` w którejkolwiek grupie któregokolwiek przebiegu. Po pierwszych przebiegach (jeden
  lokalnie, dwa w Dockerze) wyniki zmieniały się między przebiegami razem z obciążeniem komputera. Każdy przebieg
  zostawiał w pliku wyników tylko ostatni wynik, więc tamtych liczb nie podaję. Od tej chwili każdy przebieg zostaje
  w pliku z obciążeniem komputera przed i po pomiarze (`os.getloadavg`), a sprawdzian ocenia najgorszy z 3 przebiegów
  lokalnie i 3 w Dockerze.
- S2. Serwis decyduje tak samo jak ocena offline: dla zdjęć z |P(ok) offline − próg| > `MARGINES_S2` decyzja serwisu =
  (P(ok) offline < próg). P(ok) offline pochodzi z `v3_al` w PyTorch. Próg obalenia: choć jedna niezgodność.
- S3. Grad-CAM z ONNX bez gradientów to ten sam Grad-CAM co w pytorch-grad-cam. Próg obalenia: korelacja map
  < `PROG_S3_KORELACJA` albo największa różnica > `PROG_S3_ROZNICA` przy którymkolwiek z 30 zdjęć.
- S4. Stacja działa bez sieci: kontener z `--network none` wczytuje model i odpowiada na `/inspect`. Próg obalenia:
  kontener nie osiąga stanu `healthy` albo choć jedno żądanie kończy się błędem. Po pierwszym pomiarze w Dockerze
  dopisałem drugi warunek: obala też udana próba połączenia z 1.1.1.1:443 z wnętrza kontenera. Lista interfejsów
  sieciowych z pierwszego pomiaru nie dowodziła braku sieci, a nowy warunek tylko zaostrza sprawdzian.
- S5. Synchronizacja jest pełna i powtarzalna. Po jednym przebiegu serwer ma tyle wyników, ile stacja, oraz zdjęcie
  i zadanie Label Studio każdej płytki do kontrolera; stacja nie ma oczekujących wyników; Label Studio serwuje
  zdjęcie bajt w bajt takie jak na stacji. Drugi przebieg niczego nie dodaje. Nieosiągalna stacja daje
  `brak_polaczenia` bez wyjątku. Próg obalenia: którykolwiek warunek niespełniony.
"""

import argparse
import gzip
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.request
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.ai.wady_model.evals.porownanie import _l, tabela_md
from edge.sortownia import pomiar
from edge.sortownia.inspekcja import wczytaj_prog
from edge.sortownia.ustawienia import ZALOZENIA

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_sortownia.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_sortownia.md"
PULA = KATALOG_GLOWNY / "data" / "obrazy" / "pula"
BUDZET_MS = pomiar.BUDZET_MS
MARGINES_S2 = 1e-4
PROG_S3_KORELACJA = 0.99
PROG_S3_ROZNICA = 0.05
ZDJECIA_S3 = 30
ROZGRZEWKA = 20
OBRAZ = "glazurex/sortownia:pomiar"
KONTENER = "c3-sortownia-pomiar"
ADRES_LOKALNY = "http://127.0.0.1:8104"
NIEOSIAGALNA = "http://127.0.0.1:9"
# próba połączenia z internetem z wnętrza kontenera (S4): bez sieci kończy się błędem
PROBA_INTERNETU = (
    "import socket\n"
    "try:\n    socket.create_connection(('1.1.1.1', 443), timeout=3); print('połączono z 1.1.1.1:443')\n"
    "except OSError as b:\n    print(f'brak połączenia z 1.1.1.1:443 ({b.strerror or b})')"
)


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _wczytaj() -> dict:
    return json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8")) if SCIEZKA_WYNIKOW.exists() else {}


# --------------------------------------------------------------------------------------------------------------------
# Zdjęcia do pomiaru i zgodność decyzji
# --------------------------------------------------------------------------------------------------------------------


def zdjecia_pomiaru() -> pd.DataFrame:
    """500 zdjęć czasu z c3_edge i pozostałe zdjęcia taśmy z P(ok) offline < próg; z P(ok) offline."""
    from api.ai.wady_model.evals.c3_edge import zdjecia_czasu

    prog = wczytaj_prog(ZALOZENIA).wartosc
    offline = pd.read_csv(KATALOG / "predykcje" / "v3_al_pula_tasma.csv")[["id_zdjecia", "linia", "p_ok"]]
    losowe = zdjecia_czasu(polacz())[["id_zdjecia"]].assign(zrodlo="500 losowych z taśmy")
    dodatkowe = offline.loc[
        (offline["p_ok"] < prog) & ~offline["id_zdjecia"].isin(losowe["id_zdjecia"]), ["id_zdjecia"]
    ]
    wybor = pd.concat([losowe, dodatkowe.assign(zrodlo="taśma, P(ok) offline < próg")], ignore_index=True)
    return wybor.merge(offline, on="id_zdjecia").sort_values("id_zdjecia").reset_index(drop=True)


def zgodnosc(zdjecia: pd.DataFrame, prog: float) -> dict:
    """S2: decyzja serwisu wobec P(ok) offline < próg (zdjęcia dalej od progu niż `MARGINES_S2`)."""
    z = zdjecia.assign(oczekiwana=np.where(zdjecia["p_ok_offline"] < prog, "do_kontrolera", "przepusc"))
    pewne = (z["p_ok_offline"] - prog).abs() > MARGINES_S2
    niezgodne = z[pewne & (z["decyzja"] != z["oczekiwana"])]
    return {
        "zdjecia": len(z),
        "porownane": int(pewne.sum()),
        "niezgodne": niezgodne["id_zdjecia"].tolist(),
        "do_kontrolera": int((z["decyzja"] == "do_kontrolera").sum()),
        "max_roznica_p_ok": float((z["p_ok"] - z["p_ok_offline"]).abs().max()),
    }


def _podsumowanie_pomiaru(wynik: dict, wybor: pd.DataFrame, prog: float) -> dict:
    zdjecia = pd.DataFrame(wynik["zdjecia"]).assign(id_zdjecia=lambda d: d["plik"].str.removesuffix(".jpg"))
    zdjecia = zdjecia.merge(wybor.rename(columns={"p_ok": "p_ok_offline"}), on="id_zdjecia")
    return {
        "podsumowanie": wynik["podsumowanie"],
        "zgodnosc": zgodnosc(zdjecia, prog),
        "bajty_odpowiedzi_do_kontrolera": pomiar.podsumuj(
            zdjecia.loc[zdjecia["decyzja"] == "do_kontrolera", "bajty_odpowiedzi"].tolist()
        ),
        "zdjecia_wg_zrodla": wybor["zrodlo"].value_counts().to_dict(),
    }, zdjecia


# --------------------------------------------------------------------------------------------------------------------
# Etapy
# --------------------------------------------------------------------------------------------------------------------


def etap_lokalnie(adres: str = ADRES_LOKALNY, nr: int = 1) -> dict:
    with urllib.request.urlopen(adres + "/health", timeout=5) as o:
        zdrowie = json.loads(o.read())
    prog = wczytaj_prog(ZALOZENIA).wartosc
    wybor = zdjecia_pomiaru()
    pliki = [PULA / f"{i}.jpg" for i in wybor["id_zdjecia"]]
    parametry = {f"{r.id_zdjecia}.jpg": {"id_zdjecia": r.id_zdjecia, "linia": int(r.linia)} for r in wybor.itertuples()}
    wynik = pomiar.zmierz(adres, pliki, ROZGRZEWKA, parametry)
    podsumowanie, zdjecia = _podsumowanie_pomiaru(wynik, wybor, prog)
    zdjecia.to_csv(KATALOG / f"c3_sortownia_lokalnie_{nr}.csv", index=False)
    return {"stacja": zdrowie["stacja"], "model": zdrowie["model"], "sprzet": _sprzet(), **podsumowanie}


def _docker(*argumenty: str, sprawdz: bool = True) -> str:
    return subprocess.run(["docker", *argumenty], capture_output=True, text=True, check=sprawdz).stdout.strip()


def etap_docker(nr: int = 1) -> dict:
    prog = wczytaj_prog(ZALOZENIA).wartosc
    wybor = zdjecia_pomiaru()
    _docker("rm", "-f", KONTENER, sprawdz=False)
    with tempfile.TemporaryDirectory(prefix="c3_sortownia_") as tymczasowy:
        Path(tymczasowy, "lista.txt").write_text("\n".join(f"{i}.jpg" for i in wybor["id_zdjecia"]), encoding="utf-8")
        _docker(
            "run", "-d", "--name", KONTENER, "--network", "none", "--cpus", "4",
            "-e", "GLAZUREX_STACJA=pomiar-docker",
            "-v", f"{PULA}:/pula:ro", "-v", f"{tymczasowy}:/lista:ro", OBRAZ,
        )  # fmt: skip
        try:
            stan = ""
            for _ in range(60):
                stan = _docker("inspect", "-f", "{{.State.Health.Status}}", KONTENER)
                if stan == "healthy":
                    break
                time.sleep(1)
            if stan != "healthy":
                return {
                    "s4": {"healthy": False, "stan": stan, "logi": _docker("logs", KONTENER, sprawdz=False)[-2000:]}
                }
            _docker(
                "exec", KONTENER, "python", "-m", "edge.sortownia.pomiar", "--katalog", "/pula",
                "--lista", "/lista/lista.txt", "--ile", str(len(wybor)), "--rozgrzewka", str(ROZGRZEWKA),
                "--wynik", "/dane/pomiar.json",
            )  # fmt: skip
            wynik = json.loads(_docker("exec", KONTENER, "cat", "/dane/pomiar.json"))
            siec = _docker("inspect", "-f", "{{.HostConfig.NetworkMode}}", KONTENER)
            internet = _docker("exec", KONTENER, "python", "-c", PROBA_INTERNETU, sprawdz=False)
            obraz = _docker("image", "inspect", "-f", "{{.Id}} {{.Architecture}}", OBRAZ)
            vm = _docker("info", "-f", "{{.NCPU}} {{.MemTotal}} {{.OperatingSystem}}")
        finally:
            _docker("rm", "-f", KONTENER, sprawdz=False)
        archiwum = subprocess.run(["docker", "save", OBRAZ], capture_output=True, check=True).stdout
    podsumowanie, zdjecia = _podsumowanie_pomiaru(wynik, wybor, prog)
    zdjecia.to_csv(KATALOG / f"c3_sortownia_docker_{nr}.csv", index=False)
    id_obrazu, architektura = obraz.split()
    procesory, pamiec, system = vm.split(" ", 2)
    return {
        **podsumowanie,
        "s4": {"healthy": True, "siec": siec, "proba_internetu": internet, "odpowiedzi": len(wynik["zdjecia"])},
        "obraz": {
            "id": id_obrazu,
            "architektura": architektura,
            "docker_save_bajty": len(archiwum),
            "docker_save_gzip_bajty": len(gzip.compress(archiwum, compresslevel=6)),
        },
        "docker_vm": {"procesory": int(procesory), "pamiec_bajty": int(pamiec), "system": system},
        "cpus_kontenera": 4,
    }


def etap_gradcam() -> dict:
    import cv2
    import torch
    from pytorch_grad_cam import GradCAM
    from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

    from api.adapters.pliki import zdjecia
    from api.ai.wady_model import wczytanie
    from api.ai.wady_model.dane import wczytaj_podzial
    from api.ai.wady_model.versions.v2_augmentacja import model as v2
    from api.ai.wady_model.versions.v4_onnx import model as v4

    _, walidacja = wczytaj_podzial(polacz())
    wady = walidacja[walidacja["etykieta"] != "ok"].sort_values("id_zdjecia").head(ZDJECIA_S3)
    onnx_model = v4.Model.wczytaj(z_gradcam=True)
    siec = wczytanie.wczytaj("v3_al", 0, urzadzenie=torch.device("cpu")).siec.eval()
    wiersze = []
    with GradCAM(model=siec, target_layers=[siec.bn2]) as cam:
        for r in wady.itertuples():
            obraz = zdjecia.wczytaj_rgb(r.sciezka)
            p, cechy = onnx_model.ocen_z_cechami(obraz)
            klasa = max((k for k in v4.KLASY_WERSJI if k != "ok"), key=lambda k: p[v4.KLASY_WERSJI.index(k)])
            moja = cv2.resize(onnx_model.gradcam(cechy, klasa), (obraz.shape[1], obraz.shape[0]))
            wzor = cam(
                input_tensor=v2.przygotuj(obraz)[None], targets=[ClassifierOutputTarget(v4.KLASY_WERSJI.index(klasa))]
            )[0]
            wiersze.append(
                {
                    "id_zdjecia": r.id_zdjecia,
                    "etykieta": r.etykieta,
                    "klasa": klasa,
                    "korelacja": float(np.corrcoef(moja.ravel(), wzor.ravel())[0, 1]),
                    "max_roznica": float(np.abs(moja - wzor).max()),
                }
            )
    df = pd.DataFrame(wiersze)
    df.to_csv(KATALOG / "c3_sortownia_gradcam.csv", index=False)
    return {
        "zdjecia": len(df),
        "min_korelacja": float(df["korelacja"].min()),
        "mediana_korelacji": float(df["korelacja"].median()),
        "max_roznica": float(df["max_roznica"].max()),
        "mediana_max_roznicy": float(df["max_roznica"].median()),
        "wg_etykiety": df["etykieta"].value_counts().sort_index().to_dict(),
    }


def etap_synchronizacja(adres: str = ADRES_LOKALNY) -> dict:
    from api.adapters.label_studio.klient import KlientLabelStudio
    from api.adapters.sortownia.klient import KlientStacji
    from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as sync

    stacja = KlientStacji(adres)
    przed = stacja.zdrowie()
    nazwa = przed["stacja"]
    ls = KlientLabelStudio()
    istnial = any(p["title"] == sync.TYTUL_PROJEKTU for p in ls.projekty())
    katalog_stacji = sync.katalog_zdjec() / nazwa
    with tempfile.TemporaryDirectory(prefix="c3_sortownia_sync_") as tymczasowy:
        os.environ["GLAZUREX_JAKOSC_OPERACJE"] = str(Path(tymczasowy) / "jakosc_operacje_test.duckdb")
        try:
            pierwsza = sync.synchronizuj_stacje(adres)
            zadania_1 = sync.utworz_zadania_ls()
            po = stacja.zdrowie()
            with sync.polacz() as con:
                centralnie = con.execute(
                    "SELECT count(*), count(*) FILTER (WHERE decyzja = 'do_kontrolera'),"
                    " count(plik_centralny) FROM sortownia_wyniki WHERE stacja = ?",
                    [nazwa],
                ).fetchone()
                zadania_w_bazie = con.execute(
                    "SELECT count(*) FROM sortownia_zadania_ls WHERE stacja = ?", [nazwa]
                ).fetchone()[0]
                przyklad = con.execute(
                    "SELECT id, plik_centralny FROM sortownia_wyniki WHERE stacja = ? AND plik_centralny IS NOT NULL"
                    " ORDER BY id LIMIT 1",
                    [nazwa],
                ).fetchone()
            id_projektu = next(p["id"] for p in ls.projekty() if p["title"] == sync.TYTUL_PROJEKTU)
            zadania_ls = [z for z in ls.zadania(id_projektu) if z["data"].get("stacja") == nazwa]
            zadanie_przykladu = next(z for z in zadania_ls if z["data"]["id_wyniku"] == przyklad[0])
            z_ls = ls.pobierz(zadanie_przykladu["data"]["obraz"])
            ze_stacji = stacja.plik(przyklad[0], "zdjecie")
            druga = sync.synchronizuj_stacje(adres)
            zadania_2 = sync.utworz_zadania_ls()
            bez_sieci = sync.synchronizuj_stacje(NIEOSIAGALNA)
            pliki = len(list(katalog_stacji.iterdir())) if katalog_stacji.exists() else 0
        finally:
            os.environ.pop("GLAZUREX_JAKOSC_OPERACJE", None)
            if not istnial:
                for p in ls.projekty():
                    if p["title"] == sync.TYTUL_PROJEKTU:
                        ls.zapytanie("DELETE", f"/api/projects/{p['id']}")
            shutil.rmtree(katalog_stacji, ignore_errors=True)
    warunki = {
        "serwer_ma_wszystkie_wyniki": centralnie[0] == po["wyniki"],
        "stacja_bez_oczekujacych": po["oczekujace_na_serwer"] == 0,
        "zdjecie_kazdej_do_kontrolera": centralnie[2] == po["do_kontrolera"] == pliki,
        "zadanie_ls_kazdej_do_kontrolera": zadania_w_bazie == len(zadania_ls) == po["do_kontrolera"],
        "label_studio_serwuje_to_samo_zdjecie": z_ls == ze_stacji,
        "drugi_przebieg_nic_nie_dodaje": druga["pobrane"] == 0 and zadania_2["nowe_zadania"] == 0,
        "nieosiagalna_stacja_to_brak_polaczenia": bez_sieci["stan"] == "brak_polaczenia",
    }
    return {
        "stacja": nazwa,
        "przed": {k: przed[k] for k in ("wyniki", "do_kontrolera", "oczekujace_na_serwer")},
        "po": {k: po[k] for k in ("wyniki", "do_kontrolera", "oczekujace_na_serwer")},
        "pierwsza": pierwsza,
        "zadania_ls_1": zadania_1,
        "centralnie": {"wyniki": centralnie[0], "do_kontrolera": centralnie[1], "zdjecia": centralnie[2]},
        "pliki_w_katalogu": pliki,
        "zadania_ls_w_projekcie": len(zadania_ls),
        "druga": {k: druga[k] for k in ("stan", "pobrane", "nowe")},
        "zadania_ls_2": zadania_2,
        "nieosiagalna": {k: bez_sieci[k] for k in ("adres", "stan")},
        "projekt_ls_istnial_wczesniej": istnial,
        "sprzatanie": "projekt Label Studio usunięty" if not istnial else "projekt Label Studio zostawiony",
        "warunki": warunki,
    }


def _sprzet() -> dict:
    from api.ai.wady_model.evals.c3_edge import sprzet

    return sprzet()


# --------------------------------------------------------------------------------------------------------------------
# Sprawdziany i tabele
# --------------------------------------------------------------------------------------------------------------------


def _przebiegi(w: dict, nazwa: str | None = None) -> list[dict]:
    """Przebiegi pomiaru (`lokalnie`, `docker`) w kolejności wykonania; każdy z numerem, czasem i obciążeniem."""
    return [p for p in w.get("przebiegi", []) if nazwa is None or p["uruchomienie"] == nazwa]


def _etykieta(p: dict) -> str:
    return f"{p['uruchomienie']} {p['nr']}"


def sprawdziany(w: dict) -> list[dict]:
    wynik = []
    biegi = _przebiegi(w)
    if biegi:
        p99 = {
            f"{_etykieta(b)}, {g}": b["podsumowanie"][g]["p99_ms"]
            for b in biegi
            for g in ("przepusc", "do_kontrolera")
            if b["podsumowanie"][g]["zdjecia"]
        }
        najgorszy = max(p99, key=p99.get)
        wynik.append(
            {
                "id": "S1",
                "hipoteza": f"Od przyjęcia zdjęcia do odpowiedzi mija najwyżej {_l(BUDZET_MS, 0)} ms",
                "sprawdzian": f"p99 czasu klienta, osobno przepuszczone i do kontrolera, w każdym z {len(biegi)}"
                " przebiegów (lokalnie i w Dockerze)",
                "prog_obalenia": f"p99 > {_l(BUDZET_MS, 0)} ms w którejkolwiek grupie któregokolwiek przebiegu",
                "wynik": f"najgorsze p99: {_l(p99[najgorszy], 1)} ms ({najgorszy}); najlepsze:"
                f" {_l(min(p99.values()), 1)} ms",
                "werdykt": _werdykt(any(v > BUDZET_MS for v in p99.values())),
            }
        )
        niezgodne = sum(len(b["zgodnosc"]["niezgodne"]) for b in biegi)
        wynik.append(
            {
                "id": "S2",
                "hipoteza": "Serwis decyduje tak samo jak ocena offline (v3_al w PyTorch, ten sam próg)",
                "sprawdzian": f"zdjęcia, których P(ok) offline leży dalej od progu niż {_l(MARGINES_S2, 4)},"
                " każdy przebieg",
                "prog_obalenia": "choć jedna niezgodność",
                "wynik": f"{niezgodne} niezgodnych z {sum(b['zgodnosc']['porownane'] for b in biegi)} porównań"
                f" w {len(biegi)} przebiegach",
                "werdykt": _werdykt(niezgodne > 0),
            }
        )
    if "gradcam" in w:
        g = w["gradcam"]
        wynik.append(
            {
                "id": "S3",
                "hipoteza": "Grad-CAM z ONNX bez gradientów = Grad-CAM pytorch-grad-cam (bn2, v3_al)",
                "sprawdzian": f"{g['zdjecia']} zdjęć z wadą z walidacji, ta sama klasa",
                "prog_obalenia": f"korelacja < {_l(PROG_S3_KORELACJA, 2)} albo różnica > {_l(PROG_S3_ROZNICA, 2)}",
                "wynik": f"najmniejsza korelacja {_l(g['min_korelacja'], 4)}; największa różnica"
                f" {_l(g['max_roznica'], 4)}",
                "werdykt": _werdykt(g["min_korelacja"] < PROG_S3_KORELACJA or g["max_roznica"] > PROG_S3_ROZNICA),
            }
        )
    dockery = _przebiegi(w, "docker")
    if dockery:
        s4 = [d["s4"] for d in dockery]
        wynik.append(
            {
                "id": "S4",
                "hipoteza": "Stacja działa bez sieci",
                "sprawdzian": f"kontener z --network none, {len(s4)} uruchomienia: stan healthy, odpowiedzi na"
                " /inspect, próba połączenia z 1.1.1.1:443 z wnętrza",
                "prog_obalenia": "brak stanu healthy, błąd żądania albo udane połączenie z internetem",
                "wynik": f"healthy: {sum(s['healthy'] for s in s4)} z {len(s4)}; odpowiedzi 200:"
                f" {sum(s.get('odpowiedzi', 0) for s in s4)}; "
                + "; ".join(sorted({s.get("proba_internetu", "próby nie było") for s in s4})),
                "werdykt": _werdykt(
                    not all(s["healthy"] for s in s4)
                    or any(s.get("proba_internetu", "").startswith("połączono") for s in s4)
                ),
            }
        )
    if "synchronizacja" in w:
        s5 = w["synchronizacja"]["warunki"]
        wynik.append(
            {
                "id": "S5",
                "hipoteza": "Synchronizacja jest pełna i powtarzalna",
                "sprawdzian": "stacja lokalna po pomiarze → serwer (baza tymczasowa) → Label Studio (dev)",
                "prog_obalenia": "którykolwiek warunek niespełniony",
                "wynik": "; ".join(f"{k}: {'tak' if v else 'NIE'}" for k, v in s5.items()),
                "werdykt": _werdykt(not all(s5.values())),
            }
        )
    return wynik


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    wiersze = []
    for b in _przebiegi(w):
        p = b["podsumowanie"]
        for grupa, opis in (("razem", "wszystkie"), ("przepusc", "przepuszczone"), ("do_kontrolera", "do kontrolera")):
            k, s = p[grupa], p.get(f"{grupa}_serwer", {})
            wiersze.append(
                {
                    "Przebieg": _etykieta(b),
                    "Obciążenie komputera przed / po (1 min)": f"{_l(b['obciazenie_przed'][0], 1)} /"
                    f" {_l(b['obciazenie_po'][0], 1)}",
                    "Zdjęcia": opis,
                    "Liczba": k["zdjecia"],
                    "Klient: mediana": _l(k["mediana_ms"], 1) + " ms",
                    "Klient: p99": _l(k["p99_ms"], 1) + " ms",
                    "Klient: maks.": _l(k["max_ms"], 1) + " ms",
                    "Serwer: mediana": _l(s["mediana_ms"], 1) + " ms" if s.get("zdjecia") else "–",
                    "Serwer: p99": _l(s["p99_ms"], 1) + " ms" if s.get("zdjecia") else "–",
                }
            )
    if wiersze:
        t["1. Czas od wysłania zdjęcia do odpowiedzi (jedno zdjęcie naraz, po 20 rozgrzewkach)"] = pd.DataFrame(wiersze)
        t["2. Zgodność decyzji z oceną offline (S2) i rozmiar odpowiedzi z Grad-CAM"] = pd.DataFrame(
            [
                {
                    "Przebieg": _etykieta(b),
                    "Zdjęcia": b["zgodnosc"]["zdjecia"],
                    "Porównane (dalej od progu niż 0,0001)": b["zgodnosc"]["porownane"],
                    "Niezgodne": len(b["zgodnosc"]["niezgodne"]),
                    "Do kontrolera": b["zgodnosc"]["do_kontrolera"],
                    "Największa różnica P(ok)": _l(b["zgodnosc"]["max_roznica_p_ok"], 6),
                    "Odpowiedź z Grad-CAM: mediana": _l(b["bajty_odpowiedzi_do_kontrolera"]["mediana_ms"] / 1000, 0)
                    + " kB",
                }
                for b in _przebiegi(w)
            ]
        )
    if "gradcam" in w:
        g = w["gradcam"]
        t["3. Grad-CAM z ONNX wobec pytorch-grad-cam (S3)"] = pd.DataFrame(
            [
                {
                    "Zdjęcia": g["zdjecia"],
                    "Korelacja: najmniejsza": _l(g["min_korelacja"], 4),
                    "Korelacja: mediana": _l(g["mediana_korelacji"], 4),
                    "Różnica: największa": _l(g["max_roznica"], 4),
                    "Różnica: mediana największych": _l(g["mediana_max_roznicy"], 4),
                    "Klasy zdjęć": ", ".join(f"{k} {v}" for k, v in g["wg_etykiety"].items()),
                }
            ]
        )
    if "synchronizacja" in w:
        s = w["synchronizacja"]
        t["4. Synchronizacja stacji z serwerem i Label Studio (S5)"] = pd.DataFrame(
            [
                {"Miara": "stacja przed synchronizacją: wyniki / do kontrolera / oczekujące", "Wartość": "{wyniki} / {do_kontrolera} / {oczekujace_na_serwer}".format(**s["przed"])},  # noqa: E501
                {"Miara": "pierwszy przebieg: pobrane / nowe / zdjęcia / potwierdzone", "Wartość": "{pobrane} / {nowe} / {zdjecia} / {potwierdzone}".format(**s["pierwsza"])},  # noqa: E501
                {"Miara": "serwer: wyniki / do kontrolera / zdjęcia", "Wartość": "{wyniki} / {do_kontrolera} / {zdjecia}".format(**s["centralnie"])},  # noqa: E501
                {"Miara": "zadania Label Studio (pierwszy przebieg / w projekcie)", "Wartość": f"{s['zadania_ls_1']['nowe_zadania']} / {s['zadania_ls_w_projekcie']}"},  # noqa: E501
                {"Miara": "stacja po synchronizacji: oczekujące", "Wartość": str(s["po"]["oczekujace_na_serwer"])},
                {"Miara": "drugi przebieg: pobrane / nowe zadania", "Wartość": f"{s['druga']['pobrane']} / {s['zadania_ls_2']['nowe_zadania']}"},  # noqa: E501
                {"Miara": "stacja nieosiągalna", "Wartość": s["nieosiagalna"]["stan"]},
                {"Miara": "sprzątanie", "Wartość": s["sprzatanie"]},
            ]
        )  # fmt: skip
    t["5. Sprawdziany"] = pd.DataFrame(
        [
            {
                "#": s["id"],
                "Hipoteza": s["hipoteza"],
                "Sprawdzian": s["sprawdzian"],
                "Próg obalenia": s["prog_obalenia"],
                "Wynik": s["wynik"],
                "Werdykt": s["werdykt"],
            }
            for s in w.get("sprawdziany", [])
        ]
    )
    return t


def zapisz(w: dict) -> None:
    w["sprawdziany"] = sprawdziany(w)
    SCIEZKA_WYNIKOW.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tekst = ["# Tabele C3: stacja na sortowni (generuje api/api/ai/wady_model/evals/c3_sortownia.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    if _przebiegi(w, "lokalnie"):
        s = _przebiegi(w, "lokalnie")[-1]["sprzet"]
        tekst += [f"Lokalnie: {s['procesor']} ({s['architektura']}), {s['system']}.", ""]
    if _przebiegi(w, "docker"):
        d = _przebiegi(w, "docker")[-1]
        tekst += [
            f"Docker: obraz {d['obraz']['architektura']}, archiwum `docker save`"
            f" {_l(d['obraz']['docker_save_bajty'] / 1e6, 0)} MB (po gzip"
            f" {_l(d['obraz']['docker_save_gzip_bajty'] / 1e6, 0)} MB); maszyna Dockera"
            f" {d['docker_vm']['procesory']} procesorów, {_l(d['docker_vm']['pamiec_bajty'] / 1e9, 1)} GB,"
            f" {d['docker_vm']['system']}; kontener --cpus {d['cpus_kontenera']}, --network none.",
            "",
        ]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="C3: stacja na sortowni (czas, decyzje, Grad-CAM, synchronizacja).")
    parser.add_argument("--etap", choices=("gradcam", "lokalnie", "docker", "synchronizacja"))
    parser.add_argument("--adres", default=ADRES_LOKALNY)
    a = parser.parse_args()
    w = _wczytaj()
    if a.etap == "gradcam":
        w["gradcam"] = etap_gradcam()
    elif a.etap in ("lokalnie", "docker"):
        nr = len(_przebiegi(w, a.etap)) + 1
        przed, czas = os.getloadavg(), datetime.now().isoformat(timespec="seconds")
        wynik = etap_lokalnie(a.adres, nr) if a.etap == "lokalnie" else etap_docker(nr)
        w.setdefault("przebiegi", []).append(
            {
                "uruchomienie": a.etap,
                "nr": nr,
                "czas": czas,
                "obciazenie_przed": przed,
                "obciazenie_po": os.getloadavg(),
            }
            | wynik
        )
    elif a.etap == "synchronizacja":
        w["synchronizacja"] = etap_synchronizacja(a.adres)
    zapisz(w)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
