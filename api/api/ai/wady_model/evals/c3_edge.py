"""C3: Wady płytek na stacji przy linii: v3_al w ONNX fp32 i int8, rozmiar, czas na zdjęcie, jakość (docs/c3_edge.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, artefakty `v3_al` i `v4_onnx`):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_edge --etap walidacja   # E1-E4 i decyzja
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_edge --etap test_B      # E5, E6 po ocenie test_B
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_edge                    # tabele z pliku wyników

Kolejność: najpierw `--etap walidacja`, czyli porównanie i decyzja fp32 albo int8 na walidacji. Potem wpis decyzji
w `versions/v4_onnx/model.py` (`WYBRANY`). Potem jedyna ocena obu wariantów na test_B przez
`porownanie.py --zbior test_B --wersja v4_onnx --wersja v4_onnx_<drugi wariant>`. Na końcu `--etap test_B`, który
czyta tylko przewidywania zapisane przez `porownanie.py` i zdjęć test_B nie otwiera.

Co liczymy:
- **Rozmiar pliku**: bajty `model_fp32.onnx` i `model_int8.onnx` z `artefakty.json` wersji. Dla porównania
  `model.safetensors` z `v3_al` (PyTorch).
- **Czas na zdjęcie**: 500 losowych zdjęć z taśmy (pula, `strumien = 'tasma'`, ziarno `ZIARNO`; nie walidacja i nie
  test), wczytanych do pamięci przed pomiarem. Mierzymy jedno zdjęcie naraz na CPU tego komputera, `WATKI` wątki
  (ONNX Runtime: `intra_op_num_threads`; PyTorch: `torch.set_num_threads`), po `ROZGRZEWKA` przebiegach rozgrzewki.
  Czas na zdjęcie = przygotowanie (karta szarości, ImageNet) + sieć + softmax. Osobno podajemy samo przygotowanie
  i samą sieć. Raportujemy medianę, p99 (`np.quantile(…, 0.99)`) i maksimum. Budżet: `BUDZET_MS`. Linia bazowa to
  `v3_al` w PyTorch na tym samym CPU.
- **Jakość**: klasa o najwyższym p, jak w `porownanie.py`: accuracy, recall wad krytycznych (pęknięcia i odpryski
  nazwane dowolną wadą) i dobre płytki do kontrolera. Do tego „zgubione wady krytyczne”: pęknięcia i odpryski, które
  fp32 nazywa wadą, a int8 nazywa `ok`.

Reguła wyboru wariantu z polecenia: int8 idzie na linię tylko wtedy, gdy na walidacji traci najwyżej `PROG_ACC_PP` pp
accuracy wobec fp32 i nie gubi żadnej wady krytycznej. Inaczej zostaje fp32.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed pierwszym uruchomieniem ONNX na
walidacji i na test_B. Znałem wtedy wyniki `v3_al` (PyTorch) na walidacji i test_B (docs/c3_nowa_wada.md), rozmiary
obu plików ONNX z eksportu i to, że powtórny eksport daje te same sumy SHA-256. Wyników ONNX na zdjęciach nie znałem.
Jeśli E1 nie obali, wynik fp32 na test_B jest znany z góry, bo to ta sama sieć co `v3_al`.
- E1. Eksport jest wierny: ONNX fp32 daje na walidacji tę samą klasę co `v3_al` w PyTorch (zapisane przewidywania,
  p z dokładnością do 6 miejsc) dla każdego zdjęcia. Próg obalenia: inna klasa choć raz albo największa różnica p
  > `PROG_E1_P`.
- E2. Int8 jest na walidacji tak dobry jak fp32 (reguła z polecenia). Próg obalenia: accuracy niższa o ponad
  `PROG_ACC_PP` pp albo co najmniej jedna zgubiona wada krytyczna. Obalenie oznacza, że na linii zostaje fp32.
- E3. Int8 działa tak samo w obu oświetleniach. Sprawdzian: spadek accuracy int8 wobec fp32 na walidacji osobno pod
  zimnym (linia 1) i pod ciepłym światłem (linie 2-3). Próg obalenia: w którymkolwiek świetle spadek > `PROG_E3_PP` pp.
- E4. Wybrany wariant mieści się w budżecie czasu. Próg obalenia: mediana albo p99 czasu na zdjęcie > `BUDZET_MS` ms.
- E5. Test_B potwierdza wniosek z walidacji: ta sama reguła (spadek accuracy ≤ `PROG_ACC_PP` pp i 0 zgubionych wad
  krytycznych) daje na test_B ten sam werdykt co na walidacji (E2). Próg obalenia: inny werdykt.
- E6. Eksport jest wierny także na test_B: ONNX fp32 daje tę samą klasę co `v3_al` (zapisane przewidywania z jego
  jedynej oceny) dla każdego z 600 zdjęć. Próg obalenia: inna klasa choć raz.
Wyniki: `wyniki_c3_edge.json`, `tabele_c3_edge.md`. Przewidywania na walidacji: `c3_edge_walidacja.csv`.
"""

import argparse
import json
import os
import platform
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from api.adapters.db.polaczenie import polacz
from api.adapters.pliki import zdjecia
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KRYTYCZNE
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.evals import porownanie
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md
from api.ai.wady_model.versions.v1_transfer.model import PLIK_WAG
from api.ai.wady_model.versions.v2_augmentacja import model as v2
from api.ai.wady_model.versions.v4_onnx import model as v4

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_edge.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_edge.md"
SCIEZKA_WALIDACJI = KATALOG / "c3_edge_walidacja.csv"
WARIANTY = ("fp32", "int8")
WATKI = 4
ZDJECIA_CZASU = 500
ROZGRZEWKA = 20
ZIARNO = 2026
BUDZET_MS = 300.0
PROG_ACC_PP = 1.0
PROG_E1_P = 1e-4
PROG_E3_PP = 2.0


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _mala(x: float) -> str:
    """Mała liczba w zapisie naukowym z przecinkiem, np. 1,3·10⁻⁵ jako „1,3e-05”."""
    return f"{x:.1e}".replace(".", ",")


def klucz(wariant: str) -> str:
    """Klucz wariantu w `porownanie.py`: wybrany to `v4_onnx`, drugi `v4_onnx_<wariant>`."""
    return "v4_onnx" if wariant == v4.WYBRANY else f"v4_onnx_{wariant}"


# --------------------------------------------------------------------------------------------------------------------
# Jakość i reguła wyboru
# --------------------------------------------------------------------------------------------------------------------


def jakosc(pred: pd.DataFrame) -> dict:
    """Miary jak w `porownanie.py` (klasa o najwyższym p) i accuracy w każdym świetle."""
    y, p = pred["etykieta"].to_numpy(), pred["przewidziana"].to_numpy()
    krytyczne = np.isin(y, list(KRYTYCZNE))
    swiatla = pred["linia"].map(porownanie._swiatlo).to_numpy()
    return {
        **porownanie.miary_glowne(y, p),
        "zdjecia": len(y),
        "trafione": int((y == p).sum()),
        "krytyczne_nazwane_wada": [int((p[krytyczne] != "ok").sum()), int(krytyczne.sum())],
        "ok_do_kontrolera": [int((p[y == "ok"] != "ok").sum()), int((y == "ok").sum())],
        "swiatla": {
            s: {"trafnosc": float((y[swiatla == s] == p[swiatla == s]).mean()), "zdjecia": int((swiatla == s).sum())}
            for s in (porownanie.ZIMNE, porownanie.CIEPLE)
            if (swiatla == s).any()
        },
    }


def porownaj_warianty(fp32: pd.DataFrame, int8: pd.DataFrame) -> dict:
    """Reguła z polecenia na jednym zbiorze: spadek accuracy int8 wobec fp32 i zgubione wady krytyczne."""
    a = fp32.set_index("id_zdjecia")
    b = int8.set_index("id_zdjecia").loc[a.index]
    krytyczne = a["etykieta"].isin(list(KRYTYCZNE))
    zgubione = krytyczne & (a["przewidziana"] != "ok") & (b["przewidziana"] == "ok")
    odzyskane = krytyczne & (a["przewidziana"] == "ok") & (b["przewidziana"] != "ok")
    spadek_pp = 100 * ((a["etykieta"] == a["przewidziana"]).mean() - (b["etykieta"] == b["przewidziana"]).mean())
    return {
        "spadek_accuracy_pp": float(spadek_pp),
        "zgubione_krytyczne": sorted(a.index[zgubione].tolist()),
        "odzyskane_krytyczne": sorted(a.index[odzyskane].tolist()),
        "zmienione_klasy": int((a["przewidziana"] != b["przewidziana"]).sum()),
        "max_roznica_p_ok": float((a["p_ok"] - b["p_ok"]).abs().max()),
        "int8_spelnia_regule": bool(spadek_pp <= PROG_ACC_PP and not zgubione.any()),
    }


def spadek_w_swiatlach(m_fp32: dict, m_int8: dict) -> dict[str, float]:
    return {s: 100 * (m_fp32["swiatla"][s]["trafnosc"] - m_int8["swiatla"][s]["trafnosc"]) for s in m_fp32["swiatla"]}


# --------------------------------------------------------------------------------------------------------------------
# Czas na zdjęcie
# --------------------------------------------------------------------------------------------------------------------


def zmierz(przygotowanie: Callable, siec: Callable, obrazy: list[np.ndarray], rozgrzewka: int = ROZGRZEWKA) -> dict:
    """Czas (ms) przygotowania, sieci i razem dla każdego zdjęcia, jedno zdjęcie naraz, po rozgrzewce."""
    for obraz in obrazy[:rozgrzewka]:
        siec(przygotowanie(obraz))
    czasy = []
    for obraz in obrazy:
        t0 = time.perf_counter()
        x = przygotowanie(obraz)
        t1 = time.perf_counter()
        siec(x)
        t2 = time.perf_counter()
        czasy.append((1000 * (t1 - t0), 1000 * (t2 - t1), 1000 * (t2 - t0)))
    c = np.array(czasy)
    return {
        nazwa: {
            "mediana_ms": float(np.median(c[:, i])),
            "p99_ms": float(np.quantile(c[:, i], 0.99)),
            "max_ms": float(c[:, i].max()),
        }
        for i, nazwa in enumerate(("przygotowanie", "siec", "razem"))
    } | {"zdjecia": len(obrazy), "rozgrzewka": rozgrzewka}


def zdjecia_czasu(con) -> pd.DataFrame:
    tasma = con.execute(
        "SELECT id_zdjecia, sciezka, linia FROM metadane_zdjec WHERE zbior = 'pula' AND strumien = 'tasma'"
        " ORDER BY id_zdjecia"
    ).df()
    wybrane = np.sort(np.random.default_rng(ZIARNO).choice(len(tasma), size=ZDJECIA_CZASU, replace=False))
    return tasma.iloc[wybrane].reset_index(drop=True)


def czasy(con) -> dict:
    meta = zdjecia_czasu(con)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in meta["sciezka"]]
    wynik = {"zdjecia_wg_linii": meta["linia"].value_counts().sort_index().to_dict()}
    for wariant in WARIANTY:
        model = v4.Model.wczytaj(wariant=wariant, watki=WATKI)
        wynik[f"onnx_{wariant}"] = zmierz(v4.przygotuj, lambda x, m=model: v4.softmax(m.logity(x)), obrazy)
    torch.set_num_threads(WATKI)
    siec = wczytanie.wczytaj("v3_al", 0, urzadzenie=torch.device("cpu")).siec.eval()

    @torch.no_grad()
    def siec_pytorch(x: torch.Tensor) -> np.ndarray:
        return torch.softmax(siec(x[None]), dim=1).numpy()

    wynik["pytorch_v3_al"] = zmierz(v2.przygotuj, siec_pytorch, obrazy)
    wynik["sprzet"] = sprzet()
    return wynik


def sprzet() -> dict:
    try:
        procesor = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        procesor = platform.processor()
    return {
        "procesor": procesor,
        "architektura": platform.machine(),
        "system": platform.platform(),
        "rdzenie": os.cpu_count(),
        "watki_pomiaru": WATKI,
    }


# --------------------------------------------------------------------------------------------------------------------
# Etapy
# --------------------------------------------------------------------------------------------------------------------


def _pred(nazwa: str) -> pd.DataFrame:
    return pd.read_csv(KATALOG / "predykcje" / f"{nazwa}.csv").sort_values("id_zdjecia").reset_index(drop=True)


def wiernosc(onnx_fp32: pd.DataFrame, pytorch: pd.DataFrame) -> dict:
    a = onnx_fp32.set_index("id_zdjecia")
    b = pytorch.set_index("id_zdjecia").loc[a.index]
    kolumny = [k for k in a.columns if k.startswith("p_")]
    return {
        "inne_klasy": int((a["przewidziana"] != b["przewidziana"]).sum()),
        "max_roznica_p": float((a[kolumny].round(6) - b[kolumny]).abs().to_numpy().max()),
        "zdjecia": len(a),
    }


def etap_walidacja() -> dict:
    con = polacz()
    _, walidacja = wczytaj_podzial(con)
    obrazy = [zdjecia.wczytaj_rgb(s) for s in walidacja["sciezka"]]
    pred = {w: porownanie.przewidywania(v4.Model.wczytaj(wariant=w), walidacja, obrazy) for w in WARIANTY}
    pytorch = _pred("v3_al_walidacja")
    zapis = pred["fp32"][["id_zdjecia", "etykieta", "linia"]].merge(
        pytorch[["id_zdjecia", "przewidziana", "p_ok"]].rename(
            columns=lambda k: f"{k}_pytorch" if k != "id_zdjecia" else k
        )
    )
    for w in WARIANTY:
        zapis = zapis.merge(
            pred[w][["id_zdjecia", "przewidziana", "p_ok"]].rename(
                columns=lambda k, w=w: f"{k}_{w}" if k != "id_zdjecia" else k
            )
        )
    zapis.to_csv(SCIEZKA_WALIDACJI, index=False)
    opis_v4 = json.loads((v4.KATALOG / "artefakty.json").read_text(encoding="utf-8"))
    zrodlo = wczytanie.katalog_artefaktow("v3_al", 0)[0] / PLIK_WAG
    wynik = {
        "rozmiary_bajty": {
            "pytorch_v3_al (model.safetensors)": zrodlo.stat().st_size,
            **{f"onnx_{w}": opis_v4["pliki"][v4.PLIKI[w]]["bajty"] for w in WARIANTY},
        },
        "kalibracja": {k: opis_v4["kalibracja"][k] for k in ("wg_warunkow", "wg_klasy", "ziarno")},
        "kwantyzacja": opis_v4["kwantyzacja"],
        "walidacja": {
            "pytorch_v3_al": jakosc(pytorch),
            **{f"onnx_{w}": jakosc(pred[w]) for w in WARIANTY},
            "wiernosc_fp32": wiernosc(pred["fp32"], pytorch),
            "int8_wobec_fp32": porownaj_warianty(pred["fp32"], pred["int8"]),
        },
        "czasy": czasy(con),
    }
    wynik["decyzja"] = "int8" if wynik["walidacja"]["int8_wobec_fp32"]["int8_spelnia_regule"] else "fp32"
    return wynik


def etap_test_b(wynik: dict) -> dict:
    """Test_B z przewidywań zapisanych przez `porownanie.py` (zdjęć nie otwieramy)."""
    pred = {w: _pred(f"{klucz(w)}_test_B") for w in WARIANTY}
    pytorch = _pred("v3_al_test_B")
    wyniki_porownania = json.loads((KATALOG / "wyniki_porownanie.json").read_text(encoding="utf-8"))
    walidacja_porownania = {w: wyniki_porownania["walidacja"][klucz(w)]["trafnosc"] for w in WARIANTY}
    wynik["test_B"] = {
        "klucze": {w: klucz(w) for w in WARIANTY},
        "pytorch_v3_al": jakosc(pytorch),
        **{f"onnx_{w}": jakosc(pred[w]) for w in WARIANTY},
        "wiernosc_fp32": wiernosc(pred["fp32"], pytorch),
        "int8_wobec_fp32": porownaj_warianty(pred["fp32"], pred["int8"]),
        "zgodnosc_walidacji_z_porownaniem": {
            w: walidacja_porownania[w] == wynik["walidacja"][f"onnx_{w}"]["trafnosc"] for w in WARIANTY
        },
    }
    return wynik


def sprawdziany(w: dict) -> list[dict]:
    wal = w["walidacja"]
    e1, e2 = wal["wiernosc_fp32"], wal["int8_wobec_fp32"]
    e3 = spadek_w_swiatlach(wal["onnx_fp32"], wal["onnx_int8"])
    wybrany = w["czasy"][f"onnx_{w['decyzja']}"]
    cz = wybrany["razem"]
    wynik = [
        {
            "id": "E1",
            "hipoteza": "ONNX fp32 daje na walidacji tę samą klasę co v3_al w PyTorch",
            "sprawdzian": "klasa i p wszystkich 7 klas, 330 zdjęć walidacji, wobec zapisanych przewidywań v3_al",
            "prog_obalenia": f"inna klasa choć raz albo różnica p > {_mala(PROG_E1_P)}",
            "wynik": f"inne klasy: {e1['inne_klasy']} z {e1['zdjecia']}; największa różnica p:"
            f" {_mala(e1['max_roznica_p'])}",
            "werdykt": _werdykt(e1["inne_klasy"] > 0 or e1["max_roznica_p"] > PROG_E1_P),
        },
        {
            "id": "E2",
            "hipoteza": "Int8 jest na walidacji tak dobry jak fp32 (reguła z polecenia)",
            "sprawdzian": "accuracy int8 wobec fp32 i pęknięcia lub odpryski nazwane wadą przez fp32,"
            " a `ok` przez int8",
            "prog_obalenia": f"spadek > {_l(PROG_ACC_PP, 0)} pp albo ≥ 1 zgubiona wada krytyczna",
            "wynik": f"spadek {_l(e2['spadek_accuracy_pp'], 2)} pp; zgubione: {len(e2['zgubione_krytyczne'])}"
            f" ({', '.join(e2['zgubione_krytyczne']) or '–'}); klasa zmieniona przy {e2['zmienione_klasy']} zdjęciach",
            "werdykt": _werdykt(not e2["int8_spelnia_regule"]),
        },
        {
            "id": "E3",
            "hipoteza": "Int8 działa tak samo w obu oświetleniach",
            "sprawdzian": "spadek accuracy int8 wobec fp32 na walidacji w każdym świetle",
            "prog_obalenia": f"spadek > {_l(PROG_E3_PP, 0)} pp w którymkolwiek świetle",
            "wynik": "; ".join(f"{s}: {_l(v, 2)} pp" for s, v in e3.items()),
            "werdykt": _werdykt(any(v > PROG_E3_PP for v in e3.values())),
        },
        {
            "id": "E4",
            "hipoteza": f"Wybrany wariant ({w['decyzja']}) mieści się w budżecie {_l(BUDZET_MS, 0)} ms na zdjęcie",
            "sprawdzian": f"{wybrany['zdjecia']} zdjęć z taśmy, jedno naraz, {WATKI} wątki, przygotowanie + sieć +"
            " softmax",
            "prog_obalenia": f"mediana albo p99 > {_l(BUDZET_MS, 0)} ms",
            "wynik": f"mediana {_l(cz['mediana_ms'], 1)} ms; p99 {_l(cz['p99_ms'], 1)} ms",
            "werdykt": _werdykt(cz["mediana_ms"] > BUDZET_MS or cz["p99_ms"] > BUDZET_MS),
        },
    ]
    if "test_B" in w:
        t = w["test_B"]
        e5 = t["int8_wobec_fp32"]
        wynik += [
            {
                "id": "E5",
                "hipoteza": "Test_B potwierdza wniosek z walidacji (ten sam werdykt reguły)",
                "sprawdzian": "reguła z polecenia na test_B (600 zdjęć)",
                "prog_obalenia": "inny werdykt niż na walidacji",
                "wynik": f"spadek {_l(e5['spadek_accuracy_pp'], 2)} pp; zgubione: {len(e5['zgubione_krytyczne'])};"
                f" int8 spełnia regułę: {'tak' if e5['int8_spelnia_regule'] else 'nie'} (walidacja:"
                f" {'tak' if e2['int8_spelnia_regule'] else 'nie'})",
                "werdykt": _werdykt(e5["int8_spelnia_regule"] != e2["int8_spelnia_regule"]),
            },
            {
                "id": "E6",
                "hipoteza": "ONNX fp32 daje na test_B tę samą klasę co v3_al",
                "sprawdzian": "klasa każdego z 600 zdjęć wobec zapisanych przewidywań v3_al",
                "prog_obalenia": "inna klasa choć raz",
                "wynik": f"inne klasy: {t['wiernosc_fp32']['inne_klasy']} z {t['wiernosc_fp32']['zdjecia']};"
                f" największa różnica p: {_mala(t['wiernosc_fp32']['max_roznica_p'])}",
                "werdykt": _werdykt(t["wiernosc_fp32"]["inne_klasy"] > 0),
            },
        ]
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _jakosc_wiersz(nazwa: str, zbior: str, m: dict) -> dict:
    return {
        "Model": nazwa,
        "Zbiór": zbior,
        "Accuracy": f"{m['trafione']} z {m['zdjecia']} ({_proc(m['trafnosc'])})",
        "Macro-F1": _l(m["macro_f1"]),
        "Recall krytycznych": f"{m['krytyczne_nazwane_wada'][0]} z {m['krytyczne_nazwane_wada'][1]}"
        f" ({_proc(m['recall_krytycznych'])})",
        "Dobre do kontrolera": f"{m['ok_do_kontrolera'][0]} z {m['ok_do_kontrolera'][1]}"
        f" ({_proc(m['odsetek_do_kontrolera'])})",
        **{
            f"Accuracy: {s}": _proc(m["swiatla"][s]["trafnosc"]) if s in m["swiatla"] else "–"
            for s in (porownanie.ZIMNE, porownanie.CIEPLE)
        },
    }


NAZWY = {"pytorch_v3_al": "v3_al (PyTorch)", "onnx_fp32": "ONNX fp32", "onnx_int8": "ONNX int8"}


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    t: dict[str, pd.DataFrame] = {}
    cz = w["czasy"]
    t["1. Rozmiar pliku i czas na zdjęcie (CPU, jedno zdjęcie naraz)"] = pd.DataFrame(
        [
            {
                "Model": NAZWY[k],
                "Plik": _l(rozmiar / 1e6, 2) + " MB",
                "Razem: mediana": _l(cz[k]["razem"]["mediana_ms"], 1) + " ms",
                "Razem: p99": _l(cz[k]["razem"]["p99_ms"], 1) + " ms",
                "Razem: maks.": _l(cz[k]["razem"]["max_ms"], 1) + " ms",
                "Sieć: mediana": _l(cz[k]["siec"]["mediana_ms"], 1) + " ms",
                "Sieć: p99": _l(cz[k]["siec"]["p99_ms"], 1) + " ms",
                "Przygotowanie: mediana": _l(cz[k]["przygotowanie"]["mediana_ms"], 1) + " ms",
                "Przygotowanie: p99": _l(cz[k]["przygotowanie"]["p99_ms"], 1) + " ms",
                f"W budżecie {_l(BUDZET_MS, 0)} ms (mediana i p99)": (
                    "tak" if max(cz[k]["razem"]["mediana_ms"], cz[k]["razem"]["p99_ms"]) <= BUDZET_MS else "nie"
                ),
            }
            for k, rozmiar in zip(("pytorch_v3_al", "onnx_fp32", "onnx_int8"), w["rozmiary_bajty"].values())
        ]
    )
    wiersze = [_jakosc_wiersz(NAZWY[k], "walidacja", w["walidacja"][k]) for k in NAZWY]
    if "test_B" in w:
        wiersze += [_jakosc_wiersz(NAZWY[k], "test_B", w["test_B"][k]) for k in NAZWY]
    t["2. Jakość: walidacja (330 zdjęć) i test_B (600 zdjęć)"] = pd.DataFrame(wiersze)
    porownania = [("walidacja", w["walidacja"]["int8_wobec_fp32"])]
    if "test_B" in w:
        porownania.append(("test_B", w["test_B"]["int8_wobec_fp32"]))
    t["3. Int8 wobec fp32 (reguła z polecenia)"] = pd.DataFrame(
        [
            {
                "Zbiór": zbior,
                "Spadek accuracy": _l(p["spadek_accuracy_pp"], 2) + " pp",
                "Zgubione wady krytyczne": f"{len(p['zgubione_krytyczne'])}"
                f" ({', '.join(p['zgubione_krytyczne']) or '–'})",
                "Odzyskane wady krytyczne": f"{len(p['odzyskane_krytyczne'])}"
                f" ({', '.join(p['odzyskane_krytyczne']) or '–'})",
                "Zdjęcia ze zmienioną klasą": p["zmienione_klasy"],
                "Największa różnica P(ok)": _l(p["max_roznica_p_ok"], 4),
                "Int8 spełnia regułę": "tak" if p["int8_spelnia_regule"] else "nie",
            }
            for zbior, p in porownania
        ]
    )
    t["4. Sprawdziany"] = pd.DataFrame(
        [
            {
                "#": s["id"],
                "Hipoteza": s["hipoteza"],
                "Sprawdzian": s["sprawdzian"],
                "Próg obalenia": s["prog_obalenia"],
                "Wynik": s["wynik"],
                "Werdykt": s["werdykt"],
            }
            for s in w["sprawdziany"]
        ]
    )
    return t


def zapisz(w: dict) -> None:
    w["sprawdziany"] = sprawdziany(w)
    SCIEZKA_WYNIKOW.write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tekst = ["# Tabele C3: v3_al w ONNX fp32 i int8 (generuje api/api/ai/wady_model/evals/c3_edge.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    s = w["czasy"]["sprzet"]
    tekst += [
        f"Sprzęt pomiaru: {s['procesor']} ({s['architektura']}, {s['rdzenie']} rdzeni), {s['system']};"
        f" {s['watki_pomiaru']} wątki. Zdjęcia czasu wg linii: {w['czasy']['zdjecia_wg_linii']}.",
        "",
        f"Decyzja z walidacji: {w['decyzja']}; `versions/v4_onnx/model.py` WYBRANY = {v4.WYBRANY}"
        f" ({'zgodny' if v4.WYBRANY == w['decyzja'] else 'NIEZGODNY'}).",
        "",
    ]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="C3: v3_al w ONNX fp32 i int8 na stacji przy linii.")
    parser.add_argument("--etap", choices=("walidacja", "test_B"), help="bez etapu: tabele z pliku wyników")
    etap = parser.parse_args().etap
    if etap == "walidacja":
        w = etap_walidacja()
    else:
        w = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))
        if etap == "test_B":
            w = etap_test_b(w)
    zapisz(w)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))
    if v4.WYBRANY != w["decyzja"]:
        print(f"UWAGA: decyzja z walidacji to {w['decyzja']}, a versions/v4_onnx/model.py ma WYBRANY = {v4.WYBRANY}.")


if __name__ == "__main__":
    main()
