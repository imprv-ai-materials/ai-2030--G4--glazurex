"""C3: próg P(ok) do kontrolera dla Wad płytek v3_al: wybór na walidacji, sprawdzenie na test_B, obciążenie kontrolera
na taśmie (docs/c3_prog.md).

Uruchomienie z katalogu głównego repozytorium (baza `glazurex.duckdb`, artefakty `v3_al` z ziarnem 0 i 1):

    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_prog             # P(ok) taśmy z pliku, gdy jest
    PYTHONPATH=api poetry run python -m api.ai.wady_model.evals.c3_prog --przelicz  # P(ok) taśmy od nowa

Dane:
- wartości od właściciela (Grzegorz Lis): `contexts_boundaries/jakosc_bc/zalozenia.yaml`, sekcja `kontroler`:
  pojemność kontrolera (odsetek płytek) i minimalny recall wad krytycznych;
- P(ok) na walidacji (`evals/podzial_walidacji.json`, 330 zdjęć) i na test_B: przewidywania zapisane przy jedynej
  ocenie `v3_al` na test_B (`porownanie.py`, `predykcje/v3_al[_ziarno_1]_{walidacja,test_B}.csv`). Skrypt nie otwiera
  zdjęć test_B i niczego na test_B nie dobiera (CLAUDE.md, zasada 1);
- P(ok) na taśmie: 3 000 zdjęć puli ze `strumien = 'tasma'` (zdjęcia losowe z taśmy, bez etykiet; drugie 3 000 to
  pojemnik „do decyzji”, który nie jest próbą losową). Liczone tu na CPU tym samym modelem i zapisane w
  `predykcje/v3_al[_ziarno_1]_pula_tasma.csv`. Najpierw skrypt sprawdza, że model daje na walidacji te same P(ok) co
  zapisane przewidywania (różnica najwyżej `TOLERANCJA_ODTWORZENIA`);
- zdjęcia taśmy, które Halina oceniła w przebiegach, na których uczył się model (`entropia_ziarno_<n>` i rundy celowane
  i kontrolne; `al_anotacje` w `jakosc_operacje.duckdb`): odsetek do kontrolera podajemy też bez nich;
- MES: `mes_sortownia_godz` i `mes_audyt_wyjsciowy` z lipca-września 2026 (okres puli).

Reguła progu, ustalona przed liczeniem P(ok) na taśmie. Na walidacji jest n wad krytycznych (pęknięcia i odpryski
razem). Model może przepuścić m = ⌊n × (1 − recall_min)⌋ z nich. Sortujemy ich P(ok) malejąco. v to P(ok) (m + 1)-szej
wady, czyli najwyższe P(ok), które kontroler musi jeszcze dostać. u to najmniejsze P(ok) wady krytycznej większe od v.
Próg = (v + u) / 2, w połowie między ostatnią wadą, którą trzeba złapać, a pierwszą, którą wolno przepuścić. Gdy
takiej nie ma, próg = v + 0,000001. Płytka idzie do kontrolera, gdy P(ok) < próg. Na walidacji reguła daje więc recall
≥ recall_min, a przy remisach na v łapie wszystkie wady o tym P(ok). Wymóg recall liczymy łącznie dla pęknięć
i odprysków (zalozenia.yaml); każdą klasę osobno sprawdza P1b.

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 przed policzeniem P(ok) na taśmie. Znałem
wtedy P(ok) wszystkich zdjęć walidacji i, z przeglądu plików przed zapisaniem sprawdzianów, osiem najwyższych P(ok)
pęknięć i odprysków na test_B obu ziaren (ziarno 0: od 0,728 do 0,9997). P1, P1b i P6 znałem więc z góry w
przybliżeniu. Reguły progu ten podgląd nie zmienił: korzysta tylko z walidacji (docs/c3_prog.md).
- P1. Próg z walidacji daje na test_B recall pęknięć i odprysków (łącznie, 120 zdjęć) co najmniej recall_min.
  Próg obalenia: recall < recall_min.
- P1b. To samo dla pęknięć i dla odprysków osobno (po 60 zdjęć). Próg obalenia: którakolwiek klasa < recall_min.
- P2. Przy tym progu kontroler dostaje najwyżej `pojemnosc_kontrolera` płytek z taśmy. Sprawdzian: odsetek 3 000 zdjęć
  taśmy z P(ok) < próg. Próg obalenia: odsetek > pojemność. Obok jednostronna górna granica 95% (Clopper-Pearson).
- P3. Drugi przebieg uczenia (ziarno 1) prowadzi do tych samych wniosków. Sprawdzian: ta sama reguła na walidacji
  `v3_al` z ziarnem 1, potem P1 i P2 dla tego modelu. Próg obalenia: werdykt P1 albo P2 inny niż przy ziarnie 0 albo
  odsetek taśmy do kontrolera różny o ponad `PROG_P3_PP` pp.
- P4. Próg nie zależy od pojedynczych zdjęć walidacji. Sprawdzian: `LOSOWANIA` losowań ze zwracaniem wad krytycznych
  walidacji (ziarno `ZIARNO`), próg z każdego losowania tą samą regułą, odsetek taśmy przy tym progu. Próg obalenia:
  w ponad `PROG_P4` losowań odsetek taśmy > pojemność.
- P5 (niezależne źródło, sprawdzian słaby). Kontroler dostaje z taśmy co najmniej tyle płytek, ile jest na niej wad
  krytycznych według MES. Oszacowanie z MES (lipiec-wrzesień 2026, linie 1-3): odrzuty pęknięć i odprysków na sortowni
  / płytki + (1 − wszystkie odrzuty / płytki) × wady krytyczne w audycie wyjściowym / płytki skontrolowane. Próg
  obalenia: odsetek taśmy do kontrolera < oszacowanie. Model, który odsyła mniej płytek, niż jest wad krytycznych,
  na pewno przepuszcza część z nich. Odwrotnie to nic nie dowodzi.
- P6. Przy pełnym wykorzystaniu kontrolera recall na test_B wystarcza. Sprawdzian: próg budżetu = największy próg,
  przy którym taśma daje najwyżej pojemność do kontrolera (z samej taśmy, bez etykiet). Potem recall pęknięć i
  odprysków na test_B przy tym progu. Próg obalenia: recall < recall_min.
Opis bez werdyktu, którego nie wolno brać za wybór progu: próg, jakiego ta sama reguła wymagałaby na test_B, i odsetek
taśmy przy nim. Taki próg byłby dobrany na teście (CLAUDE.md, zasada 1), więc pokazuje tylko, czy jakikolwiek próg
v3_al spełnia oba wymagania naraz.
Potwierdzenie statystyczne: ile wad krytycznych bez żadnej przepuszczonej trzeba, żeby jednostronna dolna granica 95%
(Clopper-Pearson) recall była ≥ recall_min.
"""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import yaml
from scipy.stats import beta

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz, polacz_jakosc
from api.adapters.pliki import zdjecia
from api.ai.wady_model import wczytanie
from api.ai.wady_model.base import KLASY, KRYTYCZNE
from api.ai.wady_model.dane import wczytaj_podzial
from api.ai.wady_model.evals.porownanie import _l, _proc, tabela_md
from api.ai.wady_model.versions.v3_al.trening import PRZEBIEGI_CELOWANE

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_prog.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_prog.md"
SCIEZKA_ZALOZEN = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "jakosc_bc" / "zalozenia.yaml"
WERSJA = "v3_al"
ZIARNA = (0, 1)
OKRES_PULI = ("2026-07-01", "2026-09-30")
LOSOWANIA = 1000
ZIARNO = 2026
PROG_P3_PP = 5.0
PROG_P4 = 0.05
DOPELNIENIE = 1e-6
TOLERANCJA_ODTWORZENIA = 1e-5
PARTIA_ZDJEC = 500
KRYTYCZNE_KLASY = tuple(k for k in KLASY if k in KRYTYCZNE)
SIATKA = (0.01, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.7, 0.8, 0.9, 0.95, 0.99, 0.999)
CPU = torch.device("cpu")


def klucz(ziarno: int) -> str:
    return WERSJA if ziarno == 0 else f"{WERSJA}_ziarno_{ziarno}"


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


# --------------------------------------------------------------------------------------------------------------------
# Wartości od właściciela
# --------------------------------------------------------------------------------------------------------------------


class BrakZalozenia(KeyError):
    """W `zalozenia.yaml` brakuje wartości od właściciela; trzeba o nią zapytać, a nie ją wymyślać."""


def wczytaj_zalozenia(sciezka: Path = SCIEZKA_ZALOZEN) -> dict:
    return yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}


def wartosc(zalozenia: dict, sekcja: str, nazwa: str) -> dict:
    """Wpis z `zalozenia.yaml` z liczbą (`wartosc`), właścicielem (`podal`) i datą."""
    wpis = (zalozenia.get(sekcja) or {}).get(nazwa)
    if not wpis or wpis.get("wartosc") is None or not wpis.get("podal") or not wpis.get("data"):
        raise BrakZalozenia(f"zalozenia.yaml: brak {sekcja}.{nazwa} z wartością, właścicielem i datą.")
    return {"wartosc": float(wpis["wartosc"]), "podal": str(wpis["podal"]), "data": str(wpis["data"])}


# --------------------------------------------------------------------------------------------------------------------
# Reguła progu i miary
# --------------------------------------------------------------------------------------------------------------------


def dozwolone_przepuszczenia(n: int, recall_min: float) -> int:
    """Ile z n wad krytycznych można przepuścić, żeby recall był ≥ recall_min."""
    return math.floor(n * (1 - recall_min) + 1e-9)


def prog_z_walidacji(p_ok_krytycznych, recall_min: float) -> dict:
    """Próg P(ok) z reguły z opisu modułu: w połowie między ostatnią wadą do złapania a pierwszą do przepuszczenia."""
    a = np.sort(np.asarray(p_ok_krytycznych, dtype=float))[::-1]
    n = len(a)
    if n == 0:
        raise ValueError("Brak wad krytycznych: progu nie da się wyznaczyć.")
    m = dozwolone_przepuszczenia(n, recall_min)
    v = float(a[m])
    wyzsze = a[a > v]
    u = float(wyzsze.min()) if len(wyzsze) else None
    prog = (v + u) / 2 if u is not None else v + DOPELNIENIE
    return {
        "wady_krytyczne": n,
        "dozwolone_przepuszczenia": m,
        "p_ok_ostatniej_do_zlapania": v,
        "p_ok_pierwszej_do_przepuszczenia": u,
        "prog": prog,
        "zlapane": int((a < prog).sum()),
    }


def odsetek(k: int, n: int) -> dict:
    """k z n z jednostronnymi granicami 95% Clopper-Pearsona (dolna dla recall, górna dla obciążenia)."""
    k, n = int(k), int(n)
    return {
        "trafione": k,
        "zdjecia": n,
        "wartosc": k / n if n else None,
        "dolna_95": (float(beta.ppf(0.05, k, n - k + 1)) if k > 0 else 0.0) if n else None,
        "gorna_95": (float(beta.ppf(0.95, k + 1, n - k)) if k < n else 1.0) if n else None,
    }


def opis_z_etykietami(pred: pd.DataFrame, prog: float) -> dict:
    """Zbiór z etykietami (walidacja, test_B): co trafia do kontrolera przy P(ok) < prog."""
    y, do_k = pred["etykieta"].to_numpy(), pred["p_ok"].to_numpy() < prog
    krytyczne, ok = np.isin(y, KRYTYCZNE_KLASY), y == "ok"

    def czesc(maska: np.ndarray) -> dict:
        return {
            "krytyczne": odsetek(do_k[maska & krytyczne].sum(), (maska & krytyczne).sum()),
            **{k: odsetek(do_k[maska & (y == k)].sum(), (maska & (y == k)).sum()) for k in KRYTYCZNE_KLASY},
            "wady": odsetek(do_k[maska & ~ok].sum(), (maska & ~ok).sum()),
            "ok_do_kontrolera": odsetek(do_k[maska & ok].sum(), (maska & ok).sum()),
            "wszystkie_do_kontrolera": odsetek(do_k[maska].sum(), maska.sum()),
        }

    linie = pred["linia"].to_numpy()
    return czesc(np.ones(len(y), dtype=bool)) | {
        "linie": {str(int(li)): czesc(linie == li) for li in sorted(set(linie.tolist()))}
    }


def bez_progu(pred: pd.DataFrame) -> dict:
    """Linia bazowa: model bez progu (do kontrolera, gdy klasa o najwyższym p to nie `ok`)."""
    p = pred["przewidziana"].to_numpy()
    if "etykieta" not in pred:
        return {"wszystkie_do_kontrolera": odsetek((p != "ok").sum(), len(p))}
    y = pred["etykieta"].to_numpy()
    krytyczne, ok = np.isin(y, KRYTYCZNE_KLASY), y == "ok"
    return {
        "krytyczne": odsetek((p[krytyczne] != "ok").sum(), krytyczne.sum()),
        "ok_do_kontrolera": odsetek((p[ok] != "ok").sum(), ok.sum()),
        "wszystkie_do_kontrolera": odsetek((p != "ok").sum(), len(p)),
    }


def opis_tasmy(pred: pd.DataFrame, prog: float, w_uczeniu: set[str] | None) -> dict:
    """Taśma (bez etykiet): odsetek płytek z P(ok) < prog, razem, bez zdjęć z uczenia, w liniach i miesiącach."""
    do_k = pred["p_ok"].to_numpy() < prog
    wynik = {"wszystkie": odsetek(do_k.sum(), len(do_k))}
    if w_uczeniu is None:
        wynik["bez_zdjec_z_uczenia"] = None
    else:
        poza = ~pred["id_zdjecia"].isin(w_uczeniu).to_numpy()
        wynik["bez_zdjec_z_uczenia"] = odsetek(do_k[poza].sum(), poza.sum())
        wynik["zdjecia_z_uczenia"] = odsetek(do_k[~poza].sum(), (~poza).sum())
    for kolumna, nazwa in (("linia", "linie"), ("miesiac", "miesiace")):
        grupy = pred[kolumna].astype(str).to_numpy()
        wynik[nazwa] = {g: odsetek(do_k[grupy == g].sum(), (grupy == g).sum()) for g in sorted(set(grupy.tolist()))}
    para = (pred["linia"].astype(str) + " / " + pred["miesiac"].astype(str)).to_numpy()
    wynik["linia_miesiac"] = {g: odsetek(do_k[para == g].sum(), (para == g).sum()) for g in sorted(set(para.tolist()))}
    return wynik


def prog_budzetu(p_ok_tasmy: np.ndarray, pojemnosc: float) -> float:
    """Największy próg, przy którym P(ok) < próg ma najwyżej `pojemnosc` zdjęć taśmy."""
    s = np.sort(np.asarray(p_ok_tasmy, dtype=float))
    return float(s[math.floor(pojemnosc * len(s) + 1e-9)])


def odsetki_przy_progach(p_ok: np.ndarray, progi: np.ndarray) -> np.ndarray:
    """Odsetek P(ok) < próg dla każdego progu (posortowane P(ok), bez pętli po zdjęciach)."""
    s = np.sort(np.asarray(p_ok, dtype=float))
    return np.searchsorted(s, progi, side="left") / len(s)


def bootstrap_progu(p_ok_krytycznych: np.ndarray, recall_min: float, p_ok_tasmy: np.ndarray, pojemnosc: float) -> dict:
    """P4: próg z losowań wad krytycznych walidacji ze zwracaniem i odsetek taśmy przy każdym z nich."""
    p = np.asarray(p_ok_krytycznych, dtype=float)
    indeksy = np.random.default_rng(ZIARNO).integers(0, len(p), size=(LOSOWANIA, len(p)))
    progi = np.array([prog_z_walidacji(p[i], recall_min)["prog"] for i in indeksy])
    odsetki = odsetki_przy_progach(p_ok_tasmy, progi)
    return {
        "losowania": LOSOWANIA,
        "ziarno": ZIARNO,
        "prog_95": [float(np.quantile(progi, 0.025)), float(np.quantile(progi, 0.975))],
        "prog_min_max": [float(progi.min()), float(progi.max())],
        "odsetek_tasmy_95": [float(np.quantile(odsetki, 0.025)), float(np.quantile(odsetki, 0.975))],
        "odsetek_tasmy_max": float(odsetki.max()),
        "losowania_ponad_pojemnosc": float((odsetki > pojemnosc).mean()),
    }


def potrzebne_wady(recall_min: float) -> int:
    """Najmniej wad krytycznych bez przepuszczonej, przy których dolna granica 95% recall ≥ recall_min."""
    return math.ceil(math.log(0.05) / math.log(recall_min))


# --------------------------------------------------------------------------------------------------------------------
# Dane
# --------------------------------------------------------------------------------------------------------------------


def _pred(nazwa: str) -> pd.DataFrame:
    sciezka = KATALOG / "predykcje" / f"{nazwa}.csv"
    if not sciezka.exists():
        raise FileNotFoundError(f"Brak {sciezka}: najpierw `porownanie.py --zbior test_B --wersja {WERSJA}`.")
    return pd.read_csv(sciezka).sort_values("id_zdjecia").reset_index(drop=True)


def zdjecia_tasmy(con) -> pd.DataFrame:
    return con.execute("""
        SELECT id_zdjecia, sciezka, linia, strftime(data_czas, '%Y-%m') AS miesiac, id_partii
        FROM metadane_zdjec
        WHERE zbior = 'pula' AND strumien = 'tasma'
        ORDER BY id_zdjecia
        """).df()


def _prawdopodobienstwa(model, sciezki: list[str]) -> np.ndarray:
    return np.concatenate(
        [
            model.prawdopodobienstwa([zdjecia.wczytaj_rgb(s) for s in sciezki[i : i + PARTIA_ZDJEC]])
            for i in range(0, len(sciezki), PARTIA_ZDJEC)
        ]
    )


def sprawdz_odtworzenie(model, walidacja: pd.DataFrame, zapisane: pd.DataFrame) -> float:
    """Największa różnica P(ok) modelu na walidacji i zapisanych przewidywań; błąd, gdy ponad tolerancję."""
    p_ok = _prawdopodobienstwa(model, walidacja["sciezka"].tolist())[:, list(model.klasy).index("ok")]
    zapis = zapisane.set_index("id_zdjecia").loc[walidacja["id_zdjecia"], "p_ok"].to_numpy()
    roznica = float(np.abs(p_ok - zapis).max())
    if roznica > TOLERANCJA_ODTWORZENIA:
        raise ValueError(f"Model daje na walidacji inne P(ok) niż zapisane przewidywania (różnica {roznica}).")
    return roznica


def _poprzednie_odtworzenie(ziarno: int) -> float | None:
    """Różnica odtworzenia walidacji zapisana przy liczeniu P(ok) taśmy (gdy taśmę bierzemy z pliku)."""
    if not SCIEZKA_WYNIKOW.exists():
        return None
    poprzednie = json.loads(SCIEZKA_WYNIKOW.read_text(encoding="utf-8"))
    return (poprzednie.get("przebiegi", {}).get(str(ziarno)) or {}).get("odtworzenie_walidacji_max_roznica_p_ok")


def przewidywania_tasmy(ziarno: int, con, przelicz: bool) -> tuple[pd.DataFrame, float | None]:
    """P(ok) i p klas na taśmie (z pliku albo od nowa, na CPU) i różnica odtworzenia walidacji przy ich liczeniu."""
    sciezka = KATALOG / "predykcje" / f"{klucz(ziarno)}_pula_tasma.csv"
    if sciezka.exists() and not przelicz:
        pred = pd.read_csv(sciezka, dtype={"miesiac": str}).sort_values("id_zdjecia").reset_index(drop=True)
        return pred, _poprzednie_odtworzenie(ziarno)
    model = wczytanie.wczytaj(WERSJA, ziarno, urzadzenie=CPU)
    _, walidacja = wczytaj_podzial(con)
    roznica = sprawdz_odtworzenie(model, walidacja, _pred(f"{klucz(ziarno)}_walidacja"))
    meta = zdjecia_tasmy(con)
    p = _prawdopodobienstwa(model, meta["sciezka"].tolist())
    wynik = meta[["id_zdjecia", "linia", "miesiac", "id_partii"]].copy()
    wynik["przewidziana"] = [model.klasy[i] for i in p.argmax(axis=1)]
    for i, klasa in enumerate(model.klasy):
        wynik[f"p_{klasa}"] = p[:, i].round(6)
    wynik.to_csv(sciezka, index=False)
    return wynik, roznica


def zdjecia_z_uczenia(ziarno: int) -> set[str] | None:
    """Zdjęcia ocenione przez Halinę w przebiegach, na których uczył się v3_al z tym ziarnem (nadzbiór uczących)."""
    con = polacz_jakosc(tylko_odczyt=True)
    if con is None:
        return None
    przebiegi = [f"entropia_ziarno_{ziarno}", *PRZEBIEGI_CELOWANE]
    with con:
        wiersze = con.execute(
            f"SELECT DISTINCT id_zdjecia FROM al_anotacje WHERE przebieg IN ({', '.join('?' * len(przebiegi))})",
            przebiegi,
        ).fetchall()
    return {w[0] for w in wiersze}


def mes(con) -> dict:
    """Odrzuty sortowni i wady z audytu wyjściowego w okresie puli; oszacowanie odsetka wad krytycznych na taśmie."""
    s = con.execute(
        """
        SELECT sum(plytek), sum(odrzut_pekniecie + odrzut_odprysk),
               sum(odrzut_pekniecie + odrzut_odprysk + odrzut_plama + odrzut_odcien + odrzut_wypaczenie)
        FROM mes_sortownia_godz WHERE data BETWEEN ? AND ?
        """,
        list(OKRES_PULI),
    ).fetchone()
    a = con.execute(
        """
        SELECT sum(plytek_skontrolowanych), sum(wady_pekniecie + wady_odprysk), sum(wad_znalezionych)
        FROM mes_audyt_wyjsciowy WHERE data BETWEEN ? AND ?
        """,
        list(OKRES_PULI),
    ).fetchone()
    plytek, odrzut_kryt, odrzut = (int(x) for x in s)
    skontrolowane, audyt_kryt, audyt_wady = (int(x) for x in a)
    oszacowanie = odrzut_kryt / plytek + (1 - odrzut / plytek) * audyt_kryt / skontrolowane
    return {
        "okres": list(OKRES_PULI),
        "sortownia": {"plytek": plytek, "odrzut_krytyczne": odrzut_kryt, "odrzut_wszystkie": odrzut},
        "audyt": {"skontrolowane": skontrolowane, "wady_krytyczne": audyt_kryt, "wady_wszystkie": audyt_wady},
        "odsetek_odrzutow_krytycznych": odrzut_kryt / plytek,
        "odsetek_odrzutow": odrzut / plytek,
        "odsetek_krytycznych_w_audycie": audyt_kryt / skontrolowane,
        "krytyczne_na_tasmie_oszacowanie": oszacowanie,
    }


# --------------------------------------------------------------------------------------------------------------------
# Ocena jednego przebiegu uczenia i sprawdziany
# --------------------------------------------------------------------------------------------------------------------


def ocen_przebieg(ziarno: int, recall_min: float, pojemnosc: float, con, przelicz: bool) -> dict:
    walidacja, test_b = _pred(f"{klucz(ziarno)}_walidacja"), _pred(f"{klucz(ziarno)}_test_B")
    tasma, roznica = przewidywania_tasmy(ziarno, con, przelicz)
    w_uczeniu = zdjecia_z_uczenia(ziarno)
    p_kryt_walidacji = walidacja.loc[walidacja["etykieta"].isin(KRYTYCZNE_KLASY), "p_ok"].to_numpy()
    prog = prog_z_walidacji(p_kryt_walidacji, recall_min)
    t = prog["prog"]
    # opis wariantu „wymóg dla każdej klasy osobno”: ta sama reguła w każdej klasie, większy z dwóch progów
    progi_klas = {
        k: prog_z_walidacji(walidacja.loc[walidacja["etykieta"] == k, "p_ok"].to_numpy(), recall_min)
        for k in KRYTYCZNE_KLASY
    }
    t_klas = max(p["prog"] for p in progi_klas.values())
    t_budzetu = prog_budzetu(tasma["p_ok"].to_numpy(), pojemnosc)
    # opis (bez werdyktu, nie do wyboru progu): próg, jakiego ta sama reguła wymagałaby na test_B
    p_kryt_testu = test_b.loc[test_b["etykieta"].isin(KRYTYCZNE_KLASY), "p_ok"].to_numpy()
    t_testu = prog_z_walidacji(p_kryt_testu, recall_min)
    krzywa = []
    for prog_siatki in SIATKA:
        w, b = opis_z_etykietami(walidacja, prog_siatki), opis_z_etykietami(test_b, prog_siatki)
        krzywa.append(
            {
                "prog": prog_siatki,
                "walidacja_krytyczne": w["krytyczne"],
                "walidacja_ok_do_kontrolera": w["ok_do_kontrolera"],
                "test_B_krytyczne": b["krytyczne"],
                "test_B_ok_do_kontrolera": b["ok_do_kontrolera"],
                "tasma": odsetek((tasma["p_ok"] < prog_siatki).sum(), len(tasma)),
            }
        )
    return {
        "klucz": klucz(ziarno),
        "odtworzenie_walidacji_max_roznica_p_ok": roznica,
        "zdjecia_tasmy_z_uczenia": None if w_uczeniu is None else int(tasma["id_zdjecia"].isin(w_uczeniu).sum()),
        "prog": prog,
        "walidacja": opis_z_etykietami(walidacja, t),
        "test_B": opis_z_etykietami(test_b, t),
        "tasma": opis_tasmy(tasma, t, w_uczeniu),
        "bez_progu": {"walidacja": bez_progu(walidacja), "test_B": bez_progu(test_b), "tasma": bez_progu(tasma)},
        "prog_kazdej_klasy": {
            "uwaga": "opis wariantu: wymóg recall dla pęknięć i odprysków osobno (zalozenia.yaml: łącznie)",
            "klasy": progi_klas,
            "prog": t_klas,
            "tasma": odsetek((tasma["p_ok"] < t_klas).sum(), len(tasma)),
            "walidacja": opis_z_etykietami(walidacja, t_klas),
            "test_B": opis_z_etykietami(test_b, t_klas),
        },
        "prog_budzetu": {
            "prog": t_budzetu,
            "tasma": odsetek((tasma["p_ok"] < t_budzetu).sum(), len(tasma)),
            "walidacja": opis_z_etykietami(walidacja, t_budzetu),
            "test_B": opis_z_etykietami(test_b, t_budzetu),
        },
        "opis_prog_wymagany_przez_test_B": {
            **t_testu,
            "uwaga": "opis, nie wybór progu: dobrany na teście (CLAUDE.md, zasada 1)",
            "tasma": odsetek((tasma["p_ok"] < t_testu["prog"]).sum(), len(tasma)),
            "test_B_ok_do_kontrolera": opis_z_etykietami(test_b, t_testu["prog"])["ok_do_kontrolera"],
        },
        "bootstrap": bootstrap_progu(p_kryt_walidacji, recall_min, tasma["p_ok"].to_numpy(), pojemnosc),
        "krzywa": krzywa,
    }


def _o(o: dict) -> str:
    return f"{o['trafione']} z {o['zdjecia']} ({_proc(o['wartosc'])})"


def sprawdziany(przebiegi: dict, mes_: dict, recall_min: float, pojemnosc: float) -> list[dict]:
    z0, z1 = przebiegi["0"], przebiegi["1"]
    rm, poj = _l(recall_min, 2), _proc(pojemnosc)

    def p1(z: dict) -> bool:
        return z["test_B"]["krytyczne"]["wartosc"] < recall_min

    def p2(z: dict) -> bool:
        return z["tasma"]["wszystkie"]["wartosc"] > pojemnosc

    klasy_b = {k: z0["test_B"][k] for k in KRYTYCZNE_KLASY}
    roznica_p3 = 100 * abs(z1["tasma"]["wszystkie"]["wartosc"] - z0["tasma"]["wszystkie"]["wartosc"])
    obalil_p3 = p1(z0) != p1(z1) or p2(z0) != p2(z1) or roznica_p3 > PROG_P3_PP
    b = z0["bootstrap"]
    kryt_mes = mes_["krytyczne_na_tasmie_oszacowanie"]
    budzet_b = z0["prog_budzetu"]["test_B"]["krytyczne"]
    return [
        {
            "id": "P1",
            "hipoteza": f"Próg z walidacji daje na test_B recall pęknięć i odprysków ≥ {rm}",
            "sprawdzian": f"pęknięcia i odpryski test_B z P(ok) < {_l(z0['prog']['prog'], 4)}",
            "prog_obalenia": f"recall < {rm}",
            "wynik": f"{_o(z0['test_B']['krytyczne'])}; dolna granica 95%:"
            f" {_proc(z0['test_B']['krytyczne']['dolna_95'])}",
            "werdykt": _werdykt(p1(z0)),
        },
        {
            "id": "P1b",
            "hipoteza": f"To samo dla każdej klasy osobno (≥ {rm})",
            "sprawdzian": "jak P1, osobno pęknięcia i odpryski",
            "prog_obalenia": f"którakolwiek klasa < {rm}",
            "wynik": "; ".join(f"{k}: {_o(o)}" for k, o in klasy_b.items()),
            "werdykt": _werdykt(any(o["wartosc"] < recall_min for o in klasy_b.values())),
        },
        {
            "id": "P2",
            "hipoteza": f"Przy tym progu kontroler dostaje najwyżej {poj} płytek z taśmy",
            "sprawdzian": "zdjęcia taśmy (pula, strumień `tasma`) z P(ok) < próg",
            "prog_obalenia": f"odsetek > {poj}",
            "wynik": f"{_o(z0['tasma']['wszystkie'])}; górna granica 95%:"
            f" {_proc(z0['tasma']['wszystkie']['gorna_95'])}",
            "werdykt": _werdykt(p2(z0)),
        },
        {
            "id": "P3",
            "hipoteza": "Drugi przebieg uczenia (ziarno 1) prowadzi do tych samych wniosków",
            "sprawdzian": "ta sama reguła na walidacji v3_al z ziarnem 1, potem P1 i P2",
            "prog_obalenia": f"inny werdykt P1 albo P2 albo odsetek taśmy różny o > {_l(PROG_P3_PP, 0)} pp",
            "wynik": f"próg {_l(z1['prog']['prog'], 4)}; test_B {_o(z1['test_B']['krytyczne'])}"
            f" (P1: {_werdykt(p1(z1))}); taśma {_o(z1['tasma']['wszystkie'])} (P2: {_werdykt(p2(z1))});"
            f" różnica taśmy {_l(roznica_p3, 1)} pp",
            "werdykt": _werdykt(obalil_p3),
        },
        {
            "id": "P4",
            "hipoteza": "Próg nie zależy od pojedynczych zdjęć walidacji",
            "sprawdzian": f"{b['losowania']} losowań wad krytycznych walidacji ze zwracaniem, próg z każdego,"
            " odsetek taśmy przy nim",
            "prog_obalenia": f"w > {_proc(PROG_P4)} losowań odsetek taśmy > {poj}",
            "wynik": f"próg (95% losowań) {_l(b['prog_95'][0], 4)}–{_l(b['prog_95'][1], 4)}; taśma"
            f" {_proc(b['odsetek_tasmy_95'][0])}–{_proc(b['odsetek_tasmy_95'][1])}; ponad {poj}:"
            f" {_proc(b['losowania_ponad_pojemnosc'])} losowań",
            "werdykt": _werdykt(b["losowania_ponad_pojemnosc"] > PROG_P4),
        },
        {
            "id": "P5",
            "hipoteza": "Kontroler dostaje z taśmy co najmniej tyle płytek, ile jest na niej wad krytycznych (MES)",
            "sprawdzian": "odsetek taśmy do kontrolera wobec oszacowania z MES (sortownia + audyt, lipiec-wrzesień"
            " 2026)",
            "prog_obalenia": "odsetek taśmy < oszacowanie",
            "wynik": f"{_proc(z0['tasma']['wszystkie']['wartosc'])} wobec {_l(100 * kryt_mes, 2)}%",
            "werdykt": _werdykt(z0["tasma"]["wszystkie"]["wartosc"] < kryt_mes),
        },
        {
            "id": "P6",
            "hipoteza": f"Przy pełnym wykorzystaniu kontrolera ({poj} taśmy) recall na test_B ≥ {rm}",
            "sprawdzian": f"próg budżetu z samej taśmy ({_l(z0['prog_budzetu']['prog'], 4)}), recall pęknięć i"
            " odprysków na test_B",
            "prog_obalenia": f"recall < {rm}",
            "wynik": f"{_o(budzet_b)}; taśma {_o(z0['prog_budzetu']['tasma'])}",
            "werdykt": _werdykt(budzet_b["wartosc"] < recall_min),
        },
    ]


def zgodnosc_z_zalozeniami(zalozenia: dict, prog: float) -> dict:
    """Czy `zalozenia.yaml` ma ten sam próg co wyliczony (do 6 miejsc, jak P(ok) w przewidywaniach)."""
    wpis = ((zalozenia.get("prog_kontrolera") or {}).get("prog_p_ok")) or {}
    zapisany = wpis.get("wartosc")
    return {
        "zapisany": zapisany,
        "wyliczony": round(prog, 6),
        "zgodny": zapisany is not None and round(float(zapisany), 6) == round(prog, 6),
    }


def policz(przelicz: bool = False) -> dict:
    zalozenia = wczytaj_zalozenia()
    pojemnosc = wartosc(zalozenia, "kontroler", "pojemnosc_kontrolera")
    recall = wartosc(zalozenia, "kontroler", "minimalny_recall_wad_krytycznych")
    con = polacz()
    przebiegi = {str(z): ocen_przebieg(z, recall["wartosc"], pojemnosc["wartosc"], con, przelicz) for z in ZIARNA}
    mes_ = mes(con)
    return {
        "wersja": WERSJA,
        "zalozenia": {"pojemnosc_kontrolera": pojemnosc, "minimalny_recall_wad_krytycznych": recall},
        "przebiegi": przebiegi,
        "mes": mes_,
        "potrzebne_wady_bez_pomylki": potrzebne_wady(recall["wartosc"]),
        "sprawdziany": sprawdziany(przebiegi, mes_, recall["wartosc"], pojemnosc["wartosc"]),
        "zalozenia_yaml": zgodnosc_z_zalozeniami(zalozenia, przebiegi["0"]["prog"]["prog"]),
    }


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def _ou(o: dict | None, granica: str | None = None) -> str:
    if o is None:
        return "nie policzono"
    tekst = _o(o)
    return tekst + (f"; {'dolna' if granica == 'dolna_95' else 'górna'} 95%: {_proc(o[granica])}" if granica else "")


def tabele(w: dict) -> dict[str, pd.DataFrame]:
    z = w["przebiegi"]
    t: dict[str, pd.DataFrame] = {}
    t["1. Wartości od właściciela (zalozenia.yaml)"] = pd.DataFrame(
        [
            {"Wartość": k, "Liczba": _l(v["wartosc"], 2), "Podał": v["podal"], "Data": v["data"]}
            for k, v in w["zalozenia"].items()
        ]
    )
    t["2. Próg z walidacji (330 zdjęć, reguła z opisu c3_prog.py)"] = pd.DataFrame(
        [
            {
                "Przebieg": z[s]["klucz"],
                "Wady krytyczne": z[s]["prog"]["wady_krytyczne"],
                "Wolno przepuścić": z[s]["prog"]["dozwolone_przepuszczenia"],
                "P(ok) ostatniej do złapania": _l(z[s]["prog"]["p_ok_ostatniej_do_zlapania"], 4),
                "P(ok) pierwszej do przepuszczenia": _l(z[s]["prog"]["p_ok_pierwszej_do_przepuszczenia"], 4),
                "Próg": _l(z[s]["prog"]["prog"], 4),
                "Krytyczne do kontrolera": _ou(z[s]["walidacja"]["krytyczne"], "dolna_95"),
                "Dobre do kontrolera": _o(z[s]["walidacja"]["ok_do_kontrolera"]),
                "Wszystkie do kontrolera": _o(z[s]["walidacja"]["wszystkie_do_kontrolera"]),
            }
            for s in z
        ]
    )
    wiersze = []
    for s in z:
        for zbior in ("walidacja", "test_B"):
            o = z[s][zbior]
            wiersze.append(
                {
                    "Przebieg": z[s]["klucz"],
                    "Zbiór": zbior,
                    "Pęknięcia i odpryski": _ou(o["krytyczne"], "dolna_95"),
                    "Pęknięcia": _o(o["pekniecie"]),
                    "Odpryski": _o(o["odprysk"]),
                    "Wszystkie wady": _o(o["wady"]),
                    "Dobre do kontrolera": _o(o["ok_do_kontrolera"]),
                    "Bez progu: krytyczne nazwane wadą": _o(z[s]["bez_progu"][zbior]["krytyczne"]),
                    "Bez progu: dobre do kontrolera": _o(z[s]["bez_progu"][zbior]["ok_do_kontrolera"]),
                }
            )
    t["3. Próg z walidacji na walidacji i test_B"] = pd.DataFrame(wiersze)
    t["4. Według linii przy progu z walidacji"] = pd.DataFrame(
        [
            {
                "Przebieg": z[s]["klucz"],
                "Zbiór": zbior,
                "Linia": li,
                "Pęknięcia i odpryski": _o(o["krytyczne"]),
                "Dobre do kontrolera": _o(o["ok_do_kontrolera"]),
            }
            for s in z
            for zbior in ("walidacja", "test_B")
            for li, o in z[s][zbior]["linie"].items()
        ]
    )
    t["5. Taśma (pula, 3 000 zdjęć losowych z taśmy) przy progu z walidacji"] = pd.DataFrame(
        [
            {
                "Przebieg": z[s]["klucz"],
                "Do kontrolera: wszystkie": _ou(z[s]["tasma"]["wszystkie"], "gorna_95"),
                "Bez zdjęć z uczenia": _ou(z[s]["tasma"]["bez_zdjec_z_uczenia"], "gorna_95"),
                "Zdjęcia z uczenia": _ou(z[s]["tasma"].get("zdjecia_z_uczenia")),
                "Bez progu (klasa ≠ ok)": _o(z[s]["bez_progu"]["tasma"]["wszystkie_do_kontrolera"]),
            }
            for s in z
        ]
    )
    t["6. Taśma według linii i miesiąca (ziarno 0)"] = pd.DataFrame(
        [{"Linia / miesiąc": g, "Do kontrolera": _o(o)} for g, o in z["0"]["tasma"]["linia_miesiac"].items()]
        + [
            {"Linia / miesiąc": f"linia {g}, razem", "Do kontrolera": _o(o)}
            for g, o in z["0"]["tasma"]["linie"].items()
        ]
        + [{"Linia / miesiąc": f"{g}, razem", "Do kontrolera": _o(o)} for g, o in z["0"]["tasma"]["miesiace"].items()]
    )
    wiersze = []
    for s in z:
        for nazwa, p in (
            ("z walidacji (łącznie)", {"prog": z[s]["prog"]["prog"], **{k: z[s][k] for k in ("tasma", "test_B")}}),
            ("z walidacji, każda klasa osobno (opis wariantu)", z[s]["prog_kazdej_klasy"]),
            ("budżetu (pełne 10% taśmy, P6)", z[s]["prog_budzetu"]),
        ):
            tasma = p["tasma"]["wszystkie"] if "wszystkie" in p["tasma"] else p["tasma"]
            wiersze.append(
                {
                    "Przebieg": z[s]["klucz"],
                    "Próg": nazwa,
                    "Wartość": _l(p["prog"], 4),
                    "Taśma do kontrolera": _o(tasma),
                    "test_B: pęknięcia i odpryski": _o(p["test_B"]["krytyczne"]),
                    "test_B: pęknięcia": _o(p["test_B"]["pekniecie"]),
                    "test_B: odpryski": _o(p["test_B"]["odprysk"]),
                    "test_B: dobre do kontrolera": _o(p["test_B"]["ok_do_kontrolera"]),
                }
            )
        q = z[s]["opis_prog_wymagany_przez_test_B"]
        wiersze.append(
            {
                "Przebieg": z[s]["klucz"],
                "Próg": "wymagany przez test_B (opis, nie do przyjęcia: dobrany na teście)",
                "Wartość": _l(q["prog"], 4),
                "Taśma do kontrolera": _o(q["tasma"]),
                "test_B: pęknięcia i odpryski": f"{q['zlapane']} z {q['wady_krytyczne']}"
                f" ({_proc(q['zlapane'] / q['wady_krytyczne'])})",
                "test_B: pęknięcia": "–",
                "test_B: odpryski": "–",
                "test_B: dobre do kontrolera": _o(q["test_B_ok_do_kontrolera"]),
            }
        )
    t["7. Inne progi: wariant dla każdej klasy, próg budżetu i próg wymagany przez test_B"] = pd.DataFrame(wiersze)
    t["7b. Próg z losowań walidacji (bootstrap; P4 dotyczy ziarna 0)"] = pd.DataFrame(
        [
            {
                "Przebieg": z[s]["klucz"],
                "Losowania": z[s]["bootstrap"]["losowania"],
                "Próg: 95% losowań": f"{_l(z[s]['bootstrap']['prog_95'][0], 4)}–"
                f"{_l(z[s]['bootstrap']['prog_95'][1], 4)}",
                "Taśma: 95% losowań": f"{_proc(z[s]['bootstrap']['odsetek_tasmy_95'][0])}–"
                f"{_proc(z[s]['bootstrap']['odsetek_tasmy_95'][1])}",
                "Taśma: najwięcej": _proc(z[s]["bootstrap"]["odsetek_tasmy_max"]),
                "Losowania z taśmą ponad pojemność": _proc(z[s]["bootstrap"]["losowania_ponad_pojemnosc"]),
            }
            for s in z
        ]
    )
    t["8. Krzywa progu (ziarno 0; kolumny test_B to opis, nie wybór progu)"] = pd.DataFrame(
        [
            {
                "Próg P(ok)": _l(k["prog"], 3),
                "Walidacja: krytyczne": _o(k["walidacja_krytyczne"]),
                "Walidacja: dobre do kontrolera": _o(k["walidacja_ok_do_kontrolera"]),
                "test_B: krytyczne": _o(k["test_B_krytyczne"]),
                "test_B: dobre do kontrolera": _o(k["test_B_ok_do_kontrolera"]),
                "Taśma do kontrolera": _o(k["tasma"]),
            }
            for k in z["0"]["krzywa"]
        ]
    )
    m = w["mes"]
    t["9. MES, lipiec-wrzesień 2026 (P5)"] = pd.DataFrame(
        [
            {"Miara": "sortownia: płytki", "Wartość": _l(m["sortownia"]["plytek"])},
            {"Miara": "sortownia: odrzuty pęknięć i odprysków", "Wartość": _l(m["sortownia"]["odrzut_krytyczne"])},
            {"Miara": "sortownia: wszystkie odrzuty", "Wartość": _l(m["sortownia"]["odrzut_wszystkie"])},
            {"Miara": "audyt wyjściowy: płytki skontrolowane", "Wartość": _l(m["audyt"]["skontrolowane"])},
            {"Miara": "audyt wyjściowy: pęknięcia i odpryski", "Wartość": _l(m["audyt"]["wady_krytyczne"])},
            {"Miara": "odsetek odrzutów krytycznych", "Wartość": f"{_l(100 * m['odsetek_odrzutow_krytycznych'], 2)}%"},
            {"Miara": "odsetek wszystkich odrzutów", "Wartość": f"{_l(100 * m['odsetek_odrzutow'], 2)}%"},
            {
                "Miara": "odsetek krytycznych w audycie",
                "Wartość": f"{_l(100 * m['odsetek_krytycznych_w_audycie'], 3)}%",
            },
            {
                "Miara": "oszacowanie wad krytycznych na taśmie",
                "Wartość": f"{_l(100 * m['krytyczne_na_tasmie_oszacowanie'], 2)}%",
            },
        ]
    )
    t["10. Sprawdziany"] = pd.DataFrame(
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
    SCIEZKA_WYNIKOW.write_text(json.dumps(w, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    tekst = ["# Tabele C3: próg P(ok) do kontrolera (generuje api/api/ai/wady_model/evals/c3_prog.py)", ""]
    for tytul, df in tabele(w).items():
        tekst += [f"### {tytul}", "", tabela_md(df), ""]
    tekst += [
        f"Ile pęknięć i odprysków bez żadnego przepuszczonego potwierdza recall ≥"
        f" {_l(w['zalozenia']['minimalny_recall_wad_krytycznych']['wartosc'], 2)} (dolna granica 95%):"
        f" {w['potrzebne_wady_bez_pomylki']}.",
        "",
        f"Próg w zalozenia.yaml: {w['zalozenia_yaml']['zapisany']}, wyliczony: {w['zalozenia_yaml']['wyliczony']}"
        f" ({'zgodny' if w['zalozenia_yaml']['zgodny'] else 'NIEZGODNY'}).",
        "",
    ]
    SCIEZKA_TABEL.write_text("\n".join(tekst), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="C3: próg P(ok) do kontrolera dla Wad płytek v3_al.")
    parser.add_argument("--przelicz", action="store_true", help="P(ok) taśmy od nowa, zamiast z pliku przewidywań")
    w = policz(parser.parse_args().przelicz)
    zapisz(w)
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))
    if not w["zalozenia_yaml"]["zgodny"]:
        print(f"UWAGA: zalozenia.yaml ma inny próg niż wyliczony ({w['zalozenia_yaml']}).")


if __name__ == "__main__":
    main()
