"""Skutek modułu przy doku dla WMS: 200 operacji przez serwis, dokument, magazynier i efekt w PLN (`docs/c4_wms.md`).

Najpierw uruchom serwis (osobny terminal, z katalogu głównego), potem kroki po kolei:

    GLAZUREX_MODUL_DOKU=dok-wms GLAZUREX_DOK_DANE=data_work/wms/dane PYTHONPATH=api poetry run python -m edge.dok
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms serwis       # 200 klipów, bez prawdy
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms porownanie   # prawda: walidacja i test
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms z_zapisu     # uzupełnienie bez prawdy
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms efekt        # PLN z zalozenia.yaml i wms_spory
    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.evals.c4_wms tabele

**Serwis** (krok `serwis`): wszystkie 200 klipów (`klipy_metadane`) przez `POST /operacje` jak w docs/c4_dok_serwis.md:
plik MP4 i numer operacji, dokument z lokalnej kopii WMS, linia z metadanych klipu, 2 operacje naraz, wznawialnie.
Ten krok nie dotyka prawdy. Ustawienia licznika i próg niezgodności (2 szt.) są takie jak w `doki_bc/zalozenia.yaml`,
bez zmian.

**Prawda** (krok `porownanie`): liczenie ręczne z `klipy_walidacja_gt.parquet` (40) i `klipy_test_gt.parquet` (160).
Prawdę testową otwieram drugi raz (pierwszy: ocena końcowa w `c4_licznik_v3.py`), za zgodą prowadzącego projekt
z 2026-12-11. To pomiar skutku działającego serwisu, a nie ocena nowej wersji: niczego tu nie stroję, a ustawienia
serwisu zostały zamknięte przed otwarciem prawdy. Wpis magazyniera: `palety_wpisane`, `kartony_wpisane`
z `klipy_metadane`; dokument: `palety_wg_dokumentu`, `kartony_wg_dokumentu` z `klipy_metadane` (te same co w WMS).

Definicje (na operację, palety i kartony razem):
- zgłoszenie: serwis zwrócił `niezgodnosc_do_potwierdzenia` (|licznik − dokument| ≥ 2 szt. palet albo kartonów);
- dokument zły: dokument różni się od liczenia ręcznego w paletach albo kartonach;
- prawdziwe zgłoszenie: zgłoszenie przy złym dokumencie; fałszywy alarm: zgłoszenie przy dobrym dokumencie;
- pominięte: zły dokument bez zgłoszenia (osobno: dokument zły o ≥ 2 szt. i o 1 szt.);
- magazynier wpisał złą liczbę: wpis różni się od liczenia ręcznego w paletach albo kartonach.

**Efekt w PLN** (krok `efekt`, sekcja `efekt_wms` w `doki_bc/zalozenia.yaml`). Liczby sporów, notę, odsetek przegranych
i minuty przeglądu liczę z `wms_spory` (adapter `pliki/wms.spory`) i na nich liczę rachunek. Przegrane przy dowodzie
(8%) i stawkę przeglądu (85 PLN/h) podał Marek Dudek, a koszt sprzętu (35 000 PLN) Kamil Nowicki.
- Koszt roczny dziś = spory × (przegrane bez dowodu × nota + minuty przeglądu / 60 × stawka).
- Wariant A (dowód w każdym sporze): przegrane = przegrane przy dowodzie.
- Wariant B (ostrożny): dowód działa tylko w udziale q sporów, gdzie q = odsetek z 200 operacji, w których licznik
  zgadza się z liczeniem ręcznym w paletach i kartonach; w pozostałych przegrane jak dziś.
- Minut przeglądu przy dowodzie nikt nie podał, więc w obu wariantach zostają jak dziś (bez oszczędności czasu).
- Korzyść roczna = koszt dziś − koszt wariantu; zwrot sprzętu = koszt sprzętu / korzyść × 12 miesięcy.
- Próg opłacalności: odsetek przegranych przy dowodzie, przy którym sprzęt zwraca się dokładnie w 12 miesięcy.
Przegrany spór liczę jako całą notę (tak jest zbudowany rachunek z polecenia). Kosztów montażu, energii, serwisu
i oglądania kolaży nikt nie podał: nie policzono.

Sprawdziany (hipoteza, sprawdzian, próg obalenia), zapisane przed uruchomieniem serwisu i otwarciem prawdy:
- W1. Serwis jest powtarzalny. Sprawdzian: palety i kartony 40 operacji walidacyjnych wobec przebiegu z
  docs/c4_dok_serwis.md (`wyniki_c4_dok_serwis.json`). Próg obalenia: inna liczba w którejkolwiek.
- W2. Serwis (ONNX) liczy na teście to samo co oceniony licznik v3b strojony (PyTorch, `wyniki_c4_licznik_v3_test.json`,
  liczone przed tym krokiem). Próg obalenia: inna liczba w którejkolwiek ze 160 operacji.
- W3. Zgłoszenia częściej trafiają, niż chybiają. Sprawdzian: prawdziwe / wszystkie zgłoszenia, 200 operacji. Próg
  obalenia: < 50%.
- W4. Serwis nie przepuszcza dużych błędów dokumentu. Sprawdzian: zgłoszone / dokumenty złe o ≥ 2 szt., 200 operacji.
  Próg obalenia: < 90%.
- W5. Licznik myli się w mniejszej liczbie operacji niż magazynier. Sprawdzian: operacje z liczbą licznika ≠ liczeniu
  ręcznemu wobec operacji z wpisem magazyniera ≠ liczeniu ręcznemu, 200 operacji. Próg obalenia: licznik w większej
  liczbie operacji.
- W6. Wartości z polecenia zgadzają się z `wms_spory`. Sprawdzian: liczba sporów, nota, odsetek przegranych i minuty
  z danych zaokrąglone jak w `zalozenia.yaml` (do sztuki, PLN, punktu procentowego, minuty). Próg obalenia: inna
  wartość po zaokrągleniu.
- W7. Sprzęt zwraca się w ciągu roku także w wariancie ostrożnym. Sprawdzian: zwrot w wariancie B. Próg obalenia:
  > 12 miesięcy.

Wyniki: `wyniki_c4_wms.json` i `tabele_c4_wms.md` obok.
"""

import argparse
import json
import os
from datetime import date
from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import yaml

from api.adapters.db.polaczenie import KATALOG_GLOWNY
from api.adapters.pliki import wideo, wms
from api.ai.detektor_dok.evals import c4_licznik_v3 as v3
from api.ai.detektor_dok.evals.c4_dok_serwis import _czekaj

KATALOG = Path(__file__).resolve().parent
WYNIKI = KATALOG / "wyniki_c4_wms.json"
TABELE = KATALOG / "tabele_c4_wms.md"
WYNIKI_DOK_SERWIS = KATALOG / "wyniki_c4_dok_serwis.json"
WYNIKI_TESTU_V3 = KATALOG / "wyniki_c4_licznik_v3_test.json"
ZALOZENIA = KATALOG_GLOWNY / "api" / "api" / "contexts_boundaries" / "doki_bc" / "zalozenia.yaml"
ADRES = os.environ.get("GLAZUREX_DOK_ADRES", "http://127.0.0.1:8105")
PRAWDA = {"paleta": "palety_gt", "karton": "kartony_gt"}
DOKUMENT = {"paleta": "palety_wg_dokumentu", "karton": "kartony_wg_dokumentu"}
WPIS = {"paleta": "palety_wpisane", "karton": "kartony_wpisane"}
LICZNIK = {"paleta": "palety", "karton": "kartony"}
PROG_W3, PROG_W4, PROG_W7 = 0.5, 0.9, 12.0


def _wczytaj() -> dict:
    return json.loads(WYNIKI.read_text(encoding="utf-8")) if WYNIKI.exists() else {}


def _zapisz(klucz: str, wartosc) -> None:
    w = _wczytaj()
    w[klucz], w["data"] = wartosc, date.today().isoformat()
    WYNIKI.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=_json) + "\n", encoding="utf-8")


def _json(x):
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    return str(x)


# --------------------------------------------------------------------------------------------------------------------
# Krok 1: 200 operacji przez serwis (bez prawdy)
# --------------------------------------------------------------------------------------------------------------------


def krok_serwis() -> list[dict]:
    meta = v3.metadane().sort_values("id_klipu").to_dict(orient="records")
    gotowe = {o["id_klipu"]: o for o in _wczytaj().get("serwis", {}).get("operacje", [])}
    with httpx.Client(base_url=ADRES, timeout=120) as k:
        zdrowie = k.get("/health").json()
        do_zrobienia = [m for m in meta if m["id_klipu"] not in gotowe]
        for i in range(0, len(do_zrobienia), 2):
            para = do_zrobienia[i : i + 2]
            for m in para:
                r = k.post(
                    "/operacje",
                    json={"nr_operacji": m["nr_operacji"], "zrodlo": f"data/wideo/klipy/{m['id_klipu']}.mp4"},
                )
                r.raise_for_status()
            for m in para:
                w = _czekaj(k, m["nr_operacji"])
                gotowe[m["id_klipu"]] = {
                    "id_klipu": m["id_klipu"],
                    "nr_operacji": m["nr_operacji"],
                    "typ": w["typ"],
                    "oswietlenie": m["oswietlenie"],
                    "palety": w["palety"],
                    "kartony": w["kartony"],
                    "palety_wg_dokumentu": w["palety_wg_dokumentu"],
                    "kartony_wg_dokumentu": w["kartony_wg_dokumentu"],
                    "wynik": w["wynik"],
                    "klatki": w["klatki"],
                    "fps": w["fps"],
                    "sha256_kolazu": w["sha256_kolazu"],
                    "przekroczenia_zgodne_z_wynikiem": w["szczegoly"]["przekroczenia_zgodne_z_wynikiem"],
                }
                print(f"{m['id_klipu']}: {w['palety']} / {w['kartony']}, {w['wynik']}, {w['fps']} fps", flush=True)
            _zapisz("serwis", {"modul": zdrowie, "operacje": sorted(gotowe.values(), key=lambda o: o["id_klipu"])})
    return list(gotowe.values())


# --------------------------------------------------------------------------------------------------------------------
# Krok 2: porównanie z dokumentem, magazynierem i liczeniem ręcznym
# --------------------------------------------------------------------------------------------------------------------


def prawda_wszystkich() -> pd.DataFrame:
    """Liczenie ręczne 200 klipów; prawda testowa: drugie otwarcie za zgodą prowadzącego (pomiar skutku)."""
    walidacja = wideo.wczytaj_parquet(v3.PRAWDA_WALIDACJI).assign(zbior="walidacja")
    test = wideo.prawda_klipow_test_do_oceny_koncowej(ocena_koncowa=True).assign(zbior="test")
    return pd.concat([walidacja, test], ignore_index=True)[["id_klipu", "palety_gt", "kartony_gt", "zbior"]]


def _zly(d: pd.DataFrame, kolumny: dict) -> pd.Series:
    return np.logical_or.reduce([d[kolumny[kl]] != d[PRAWDA[kl]] for kl in PRAWDA])


def miary(d: pd.DataFrame) -> dict:
    zgloszone = d["wynik"] == "niezgodnosc_do_potwierdzenia"
    dok_zly = _zly(d, DOKUMENT)
    dok_zly_o2 = np.logical_or.reduce([(d[DOKUMENT[kl]] - d[PRAWDA[kl]]).abs() >= 2 for kl in PRAWDA])
    licznik_zly, wpis_zly = _zly(d, LICZNIK), _zly(d, WPIS)
    # zgłoszenie trafne także co do klasy: klasa z różnicą ≥ 2 to klasa, w której dokument się myli
    trafne_klasa = np.logical_or.reduce(
        [((d[LICZNIK[kl]] - d[DOKUMENT[kl]]).abs() >= 2) & (d[DOKUMENT[kl]] != d[PRAWDA[kl]]) for kl in PRAWDA]
    )
    return {
        "operacje": int(len(d)),
        "zgloszenia": int(zgloszone.sum()),
        "zgloszenia_prawdziwe": int((zgloszone & dok_zly).sum()),
        "zgloszenia_prawdziwe_w_tej_klasie": int((zgloszone & trafne_klasa).sum()),
        "falszywe_alarmy": int((zgloszone & ~dok_zly).sum()),
        "dokument_zly": int(dok_zly.sum()),
        "dokument_zly_o_2": int(dok_zly_o2.sum()),
        "dokument_zly_o_2_zgloszone": int((dok_zly_o2 & zgloszone).sum()),
        "dokument_zly_o_1_niezgloszone": int((dok_zly & ~dok_zly_o2 & ~zgloszone).sum()),
        "pominiete": int((dok_zly & ~zgloszone).sum()),
        "licznik_zly": int(licznik_zly.sum()),
        "licznik_dokladny": int((~licznik_zly).sum()),
        "magazynier_zly": int(wpis_zly.sum()),
        "magazynier_zly_palety": int((d["palety_wpisane"] != d["palety_gt"]).sum()),
        "magazynier_zly_kartony": int((d["kartony_wpisane"] != d["kartony_gt"]).sum()),
        "magazynier_zly_przepisal_dokument": int(
            (
                wpis_zly
                & (d["palety_wpisane"] == d["palety_wg_dokumentu"])
                & (d["kartony_wpisane"] == d["kartony_wg_dokumentu"])
            ).sum()
        ),
        "magazynier_zly_licznik_dobry": int((wpis_zly & ~licznik_zly).sum()),
        "licznik_zly_magazynier_dobry": int((licznik_zly & ~wpis_zly).sum()),
        "oba_zle": int((licznik_zly & wpis_zly).sum()),
        "dokument_zly_magazynier_zly": int((dok_zly & wpis_zly).sum()),
    }


def krok_porownanie() -> dict:
    serwis = pd.DataFrame(_wczytaj()["serwis"]["operacje"])
    if len(serwis) != 200:
        raise RuntimeError(f"Serwis policzył {len(serwis)} z 200 operacji: najpierw krok `serwis`")
    meta = v3.metadane()[
        ["id_klipu", "palety_wpisane", "kartony_wpisane", "palety_wg_dokumentu", "kartony_wg_dokumentu", "pora"]
    ]
    d = serwis.merge(meta, on="id_klipu", suffixes=("", "_meta"), validate="one_to_one")
    if not (
        (d["palety_wg_dokumentu"] == d["palety_wg_dokumentu_meta"])
        & (d["kartony_wg_dokumentu"] == d["kartony_wg_dokumentu_meta"])
    ).all():
        raise ValueError("Dokument w serwisie (WMS) różni się od klipy_metadane")
    d = d.merge(prawda_wszystkich(), on="id_klipu", validate="one_to_one")
    regula = np.logical_or.reduce([(d[LICZNIK[kl]] - d[DOKUMENT[kl]]).abs() >= 2 for kl in PRAWDA])
    if not (regula == (d["wynik"] == "niezgodnosc_do_potwierdzenia")).all():
        raise ValueError("Wynik serwisu nie zgadza się z regułą ≥ 2 szt.")

    wynik = {
        "wszystkie": miary(d),
        "walidacja": miary(d[d["zbior"] == "walidacja"]),
        "test": miary(d[d["zbior"] == "test"]),
        "dzien": miary(d[d["pora"] == "dzien"]),
        "noc": miary(d[d["pora"] == "noc"]),
        "PZ": miary(d[d["typ"] == "PZ"]),
        "WZ": miary(d[d["typ"] == "WZ"]),
    }
    # sprawdziany W1-W5
    poprzedni = pd.DataFrame(json.loads(WYNIKI_DOK_SERWIS.read_text(encoding="utf-8"))["walidacja"]["operacje"])
    p = d.merge(poprzedni[["id_klipu", "palety", "kartony"]], on="id_klipu", suffixes=("", "_poprzednio"))
    inne_w1 = p[(p["palety"] != p["palety_poprzednio"]) | (p["kartony"] != p["kartony_poprzednio"])][
        "id_klipu"
    ].tolist()
    test_v3 = pd.DataFrame(json.loads(WYNIKI_TESTU_V3.read_text(encoding="utf-8"))["operacje"])
    t = d.merge(test_v3[["id_klipu", "paleta_linia_z_kierunkiem", "karton_linia_z_kierunkiem"]], on="id_klipu")
    inne_w2 = t[(t["palety"] != t["paleta_linia_z_kierunkiem"]) | (t["kartony"] != t["karton_linia_z_kierunkiem"])]
    m = wynik["wszystkie"]
    wynik["sprawdziany"] = {
        "W1": {"operacje": int(len(p)), "inne": inne_w1, "obalil": bool(inne_w1)},
        "W2": {
            "operacje": int(len(t)),
            "inne": inne_w2[
                ["id_klipu", "palety", "paleta_linia_z_kierunkiem", "kartony", "karton_linia_z_kierunkiem"]
            ].to_dict(orient="records"),
            "obalil": bool(len(inne_w2)),
        },
        "W3": {
            "udzial": m["zgloszenia_prawdziwe"] / m["zgloszenia"] if m["zgloszenia"] else None,
            "obalil": bool(not m["zgloszenia"] or m["zgloszenia_prawdziwe"] / m["zgloszenia"] < PROG_W3),
        },
        "W4": {
            "udzial": m["dokument_zly_o_2_zgloszone"] / m["dokument_zly_o_2"] if m["dokument_zly_o_2"] else None,
            "obalil": bool(m["dokument_zly_o_2"] and m["dokument_zly_o_2_zgloszone"] / m["dokument_zly_o_2"] < PROG_W4),
        },
        "W5": {
            "licznik_zly": m["licznik_zly"],
            "magazynier_zly": m["magazynier_zly"],
            "obalil": bool(m["licznik_zly"] > m["magazynier_zly"]),
        },
    }
    kolumny = [
        "id_klipu",
        "nr_operacji",
        "zbior",
        "typ",
        "oswietlenie",
        "palety_gt",
        "palety",
        "palety_wg_dokumentu",
        "palety_wpisane",
        "kartony_gt",
        "kartony",
        "kartony_wg_dokumentu",
        "kartony_wpisane",
        "wynik",
    ]
    zgl = d["wynik"] == "niezgodnosc_do_potwierdzenia"
    wynik["zgloszenia"] = d.loc[zgl, kolumny].to_dict(orient="records")
    wynik["pominiete"] = d.loc[_zly(d, DOKUMENT) & ~zgl, kolumny].to_dict(orient="records")
    wynik["operacje"] = d[kolumny].to_dict(orient="records")
    wynik["prawda_testowa"] = "drugie otwarcie klipy_test_gt za zgodą prowadzącego (2026-12-11), pomiar skutku"
    _zapisz("porownanie", wynik)
    return wynik


def krok_z_zapisu() -> dict:
    """Uzupełnienie z zapisanych operacji (bez ponownego otwierania prawdy): dokładność licznika w prawdziwych
    zgłoszeniach i linia bazowa bez kamery, czyli zgłoszenie, gdy wpis magazyniera różni się od dokumentu."""
    d = pd.DataFrame(_wczytaj()["porownanie"]["operacje"])
    dok_zly = _zly(d, DOKUMENT)
    licznik_dobry = ~_zly(d, LICZNIK)
    zgl = d["wynik"] == "niezgodnosc_do_potwierdzenia"
    wynik = {
        "zgloszenia_prawdziwe_licznik_dokladny": int((zgl & dok_zly & licznik_dobry).sum()),
        "zgloszenia_prawdziwe_licznik_niedokladny": d.loc[zgl & dok_zly & ~licznik_dobry, "id_klipu"].tolist(),
        "falszywe_alarmy_operacje": d.loc[zgl & ~dok_zly, "id_klipu"].tolist(),
    }
    for nazwa, kolumny in (("licznik", LICZNIK), ("magazynier", WPIS)):
        for kl in PRAWDA:
            blad = d[kolumny[kl]] - d[PRAWDA[kl]]
            wynik[f"bledy_{nazwa}_{kl}"] = {
                "operacje_z_bledem": int((blad != 0).sum()),
                "zanizone": int((blad < 0).sum()),
                "zawyzone": int((blad > 0).sum()),
                "blad_o_2_i_wiecej": int((blad.abs() >= 2).sum()),
                "suma_bezwzgledna": int(blad.abs().sum()),
            }
    for prog in (1, 2):
        zgl_wpis = np.logical_or.reduce([(d[WPIS[kl]] - d[DOKUMENT[kl]]).abs() >= prog for kl in PRAWDA])
        wynik[f"wpis_wobec_dokumentu_prog_{prog}"] = {
            "zgloszenia": int(zgl_wpis.sum()),
            "prawdziwe": int((zgl_wpis & dok_zly).sum()),
            "falszywe": int((zgl_wpis & ~dok_zly).sum()),
            "pominiete_zle_dokumenty": int((dok_zly & ~zgl_wpis).sum()),
        }
    _zapisz("z_zapisu", wynik)
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Krok 3: efekt w PLN
# --------------------------------------------------------------------------------------------------------------------


def z_danych_spory() -> dict:
    s = wms.spory()
    rozstrzygniete = s[s["wynik"] != "w_toku"]
    return {
        "spory": int(len(s)),
        "od": str(s["data_zgloszenia"].min()),
        "do": str(s["data_zgloszenia"].max()),
        "w_toku": int((s["wynik"] == "w_toku").sum()),
        "rozstrzygniete": int(len(rozstrzygniete)),
        "przegrane": int((rozstrzygniete["wynik"] == "na_korzysc_przewoznika").sum()),
        "przegrane_udzial": float((rozstrzygniete["wynik"] == "na_korzysc_przewoznika").mean()),
        "srednia_nota_pln": float(rozstrzygniete["kwota_noty_pln"].mean()),
        "minuty_przegladu": float(s["minuty_przegladu"].mean()),
        "przegladano_nagranie": int(s["przegladano_nagranie"].sum()),
        "minuty_gdy_przegladano": float(s.loc[s["przegladano_nagranie"], "minuty_przegladu"].mean()),
        "przegrane_wg_przegladu_nagrania": {
            ("przegladano" if k else "nie_przegladano"): {
                "rozstrzygniete": int(len(g)),
                "przegrane_udzial": float((g["wynik"] == "na_korzysc_przewoznika").mean()),
            }
            for k, g in rozstrzygniete.groupby("przegladano_nagranie")
        },
    }


def rachunek(
    n: float, nota: float, p0: float, p1: float, q: float, minuty: float, stawka: float, sprzet: float
) -> dict:
    przeglad = n * minuty / 60 * stawka
    dzis = n * p0 * nota + przeglad
    wariant = n * (q * p1 + (1 - q) * p0) * nota + przeglad
    korzysc = dzis - wariant
    return {
        "q": q,
        "koszt_dzis_pln": dzis,
        "w_tym_przegrane_dzis_pln": n * p0 * nota,
        "w_tym_przeglad_pln": przeglad,
        "koszt_z_dowodem_pln": wariant,
        "korzysc_roczna_pln": korzysc,
        "zwrot_miesiecy": 12 * sprzet / korzysc if korzysc > 0 else None,
        "prog_oplacalnosci_przegranych_przy_dowodzie": p0 - sprzet / (n * q * nota) if q > 0 else None,
    }


def krok_efekt() -> dict:
    z = yaml.safe_load(ZALOZENIA.read_text(encoding="utf-8"))["efekt_wms"]
    dane = z_danych_spory()
    zgodnosc = {
        "spory_rocznie": (z["spory_rocznie"]["wartosc"], round(dane["spory"])),
        "srednia_nota_pln": (z["srednia_nota_pln"]["wartosc"], round(dane["srednia_nota_pln"])),
        "przegrane_bez_dowodu": (z["przegrane_bez_dowodu"]["wartosc"], round(dane["przegrane_udzial"], 2)),
        "minuty_przegladu_na_spor": (z["minuty_przegladu_na_spor"]["wartosc"], round(dane["minuty_przegladu"])),
    }
    p = _wczytaj()["porownanie"]["wszystkie"]
    q = p["licznik_dokladny"] / p["operacje"]
    wspolne = dict(
        n=dane["spory"],
        nota=dane["srednia_nota_pln"],
        p0=dane["przegrane_udzial"],
        p1=float(z["przegrane_przy_dowodzie"]["wartosc"]),
        minuty=dane["minuty_przegladu"],
        stawka=float(z["stawka_przegladu_pln_h"]["wartosc"]),
        sprzet=float(z["koszt_sprzetu_pln"]["wartosc"]),
    )
    wynik = {
        "z_danych": dane,
        "zalozenia": z,
        "zgodnosc_z_poleceniem": {
            k: {"zalozenia": a, "dane_po_zaokragleniu": b, "zgodne": a == b} for k, (a, b) in zgodnosc.items()
        },
        "wariant_A": rachunek(**wspolne, q=1.0),
        "wariant_B": rachunek(**wspolne, q=q),
        "q_z_operacji": {"licznik_dokladny": p["licznik_dokladny"], "operacje": p["operacje"]},
    }
    b = wynik["wariant_B"]
    wynik["sprawdziany"] = {
        "W6": {"obalil": not all(v["zgodne"] for v in wynik["zgodnosc_z_poleceniem"].values())},
        "W7": {
            "zwrot_miesiecy_B": b["zwrot_miesiecy"],
            "obalil": b["zwrot_miesiecy"] is None or b["zwrot_miesiecy"] > PROG_W7,
        },
    }
    _zapisz("efekt", wynik)
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Tabele
# --------------------------------------------------------------------------------------------------------------------


def tabele() -> str:
    w = _wczytaj()
    cz = ["# Tabele do docs/c4_wms.md (generuje c4_wms.py)\n"]
    if "porownanie" in w:
        p = w["porownanie"]
        grupy = ["wszystkie", "walidacja", "test", "dzien", "noc", "PZ", "WZ"]
        klucze = list(p["wszystkie"])
        cz.append("## Miary na operację\n")
        cz.append(v3._tabela([{"miara": k, **{g: p[g][k] for g in grupy}} for k in klucze]))
        cz.append("\n## Zgłoszenia\n")
        cz.append(v3._tabela(p["zgloszenia"]))
        cz.append("\n## Złe dokumenty bez zgłoszenia\n")
        cz.append(v3._tabela(p["pominiete"]))
        cz.append("\n## Sprawdziany W1-W5\n")
        cz.append("```json\n" + json.dumps(p["sprawdziany"], ensure_ascii=False, indent=1, default=_json) + "\n```")
    if "z_zapisu" in w:
        cz.append(
            "\n## Uzupełnienie z zapisanych operacji (dokładność w zgłoszeniach, linia bazowa: wpis wobec dokumentu)\n"
        )
        cz.append("```json\n" + json.dumps(w["z_zapisu"], ensure_ascii=False, indent=1, default=_json) + "\n```")
    if "efekt" in w:
        e = w["efekt"]
        cz.append("\n## Efekt w PLN\n")
        cz.append(
            "```json\n"
            + json.dumps(
                {
                    k: e[k]
                    for k in (
                        "z_danych",
                        "zgodnosc_z_poleceniem",
                        "wariant_A",
                        "wariant_B",
                        "q_z_operacji",
                        "sprawdziany",
                    )
                },
                ensure_ascii=False,
                indent=1,
                default=_json,
            )
            + "\n```"
        )
    tekst = "\n".join(cz) + "\n"
    TABELE.write_text(tekst, encoding="utf-8")
    return tekst


def main() -> None:
    parser = argparse.ArgumentParser(description="Skutek modułu przy doku dla WMS i efekt w PLN.")
    parser.add_argument("krok", choices=["serwis", "porownanie", "z_zapisu", "efekt", "tabele"])
    krok = parser.parse_args().krok
    kroki = {"serwis": krok_serwis, "porownanie": krok_porownanie, "z_zapisu": krok_z_zapisu, "efekt": krok_efekt}
    kroki.get(krok, lambda: None)()
    print(tabele())


if __name__ == "__main__":
    main()
