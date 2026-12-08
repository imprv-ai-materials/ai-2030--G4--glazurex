"""Zapis ocenionych wersji Nadużyć w MLflow: eksperyment `fraud`, przebieg o nazwie katalogu z `versions/`.

Uruchomienie z katalogu głównego repozytorium. Serwer musi działać (`poetry run pypyr start_mlflow`), a pliki
wyników muszą być aktualne (`evals/porownanie.py`, `evals/c2_reguly.py`, `evals/c2_blokady.py`, `evals/c2_anomalie.py`,
`evals/c2_hybryda.py`, `evals/c2_lgbm.py`), a wersje z uczonym modelem (v2, v3) muszą mieć zapisane artefakty, których
kopia trafia do MLflow pod `model/`:

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow                      # wszystkie wersje
    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.zapis_mlflow --wersja v0_reguly

Liczby bierzemy z plików wyników oceny (`wyniki_*.json` obok), więc MLflow pokazuje dokładnie to, co
`evals/porownanie.md` obok, `docs/c2_reguly.md` i `evals/porownanie.md` w katalogu głównym. Metryki z prefiksem
`top100/` pochodzą ze wspólnego okresu testowego i tylko je porównujemy między wersjami. Prefiks `c2/` to miary
RULES-22 z raportu `docs/c2_reguly.md` (alerty, blokady przy koszcie K), które mają sens tylko dla reguł.

Przebieg dostaje tag `wyniki_sha256`, czyli skrót użytych plików wyników. Ponowne uruchomienie z tymi samymi wynikami
niczego nie dubluje, a nowe wyniki tej samej wersji dają nowy przebieg o tej samej nazwie.
Nowa wersja potrzebuje tu własnej funkcji w `WERSJE` (CLAUDE.md, zasada 4).
"""

import argparse
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from api.adapters.mlflow.sledzenie import KATALOG_GLOWNY, eksperyment, mlflow
from api.ai.fraud_model.evals.c2_blokady import wczytaj_k

EKSPERYMENT = "fraud"
KATALOG = Path(__file__).resolve().parent
KATALOG_MODELU = KATALOG.parent
WYNIKI_POROWNANIA = KATALOG / "wyniki_porownanie.json"


@dataclass
class Zapis:
    nazwa_w_porownaniu: str
    opis: str
    parametry: dict[str, object]
    metryki: dict[str, float]
    tagi: dict[str, str] = field(default_factory=dict)
    pliki: list[Path] = field(default_factory=list)
    raport: str = "docs/c2_reguly.md"
    # pliki modelu (artefakty.json i artefakty/ wersji): kopia w MLflow pod `model/`, wchodzą też do skrótu wyników
    model: list[Path] = field(default_factory=list)


def _czytaj(sciezka: Path) -> dict:
    return json.loads(sciezka.read_text(encoding="utf-8"))


def _werdykty(sprawdziany: dict) -> dict[str, str]:
    """Tagi `sprawdzian/<nazwa>` (albo `sprawdzian/<nazwa>/<część>`, gdy sprawdzian ma kilka werdyktów, np. R7)."""
    tagi = {}
    for nazwa, s in sorted(sprawdziany.items()):
        if "werdykt" in s:
            tagi[f"sprawdzian/{nazwa}"] = s["werdykt"]
        else:
            tagi.update(
                {f"sprawdzian/{nazwa}/{czesc}": c["werdykt"] for czesc, c in sorted(s.items()) if "werdykt" in c}
            )
    return tagi


def _top100(wersja: str) -> tuple[dict, dict[str, float], dict[str, str]]:
    """Wspólne miary z wyniki_porownanie.json: parametry okresu, metryki `top100/` i werdykty sprawdzianów T."""
    wyniki = _czytaj(WYNIKI_POROWNANIA)
    w = wyniki["wersje"][wersja]
    m = w["miary"]
    parametry = {
        "okres_od": wyniki["okres"]["od"],
        "okres_do_wylacznie": wyniki["okres"]["do_wylacznie"],
        "etykiety_na": wyniki["okres"]["etykiety_na"],
        "top_n_dziennie": wyniki["top_n"],
    }
    metryki = {
        "top100/zlapane": m["zlapane"],
        "top100/recall": m["recall"],
        "top100/precyzja": m["precyzja"],
        "top100/recall_wartosc": m["recall_wartosc"],
        "top100/uczciwe_blokady": m["uczciwe_blokady"],
        "top100/zlapana_wartosc_pln": m["zlapana_wartosc_pln"],
        "top100/wybrane": m["wybrane"],
        "top100/blokady": m["blokady"],
        "okres/zdarzenia": m["zdarzenia"],
        "okres/dni": m["dni"],
        "okres/naduzycia": m["naduzycia"],
        "okres/wartosc_naduzyc_pln": m["wartosc_naduzyc_pln"],
        "top100/losowo_srednia": w["sprawdziany"]["T2"]["losowo"]["srednia"],
        "top100/losowo_p97_5": w["sprawdziany"]["T2"]["losowo"]["p97_5"],
    }
    return parametry, metryki, _werdykty(w["sprawdziany"])


def zapis_v0_reguly() -> Zapis:
    parametry, metryki, tagi = _top100("v0_reguly")
    reguly = _czytaj(KATALOG / "wyniki_c2_reguly.json")
    blokady = _czytaj(KATALOG / "wyniki_c2_blokady.json")
    odniesienie = reguly["punkt_odniesienia"]
    podsumowanie = blokady["11_podsumowanie"][0]
    k = wczytaj_k()
    metryki.update(
        {
            "c2/alerty": odniesienie["alerty"],
            "c2/precyzja_alertow_pct": odniesienie["precyzja_alertow_pct"],
            "c2/kolejka": odniesienie["kolejka"],
            "c2/przejrzane": odniesienie["przejrzane"],
            "c2/zatrzymane": odniesienie["zatrzymane"],
            "c2/zatrzymane_pct": odniesienie["zatrzymane_pct"],
            "c2/kwota_przeszla_pln": odniesienie["kwota_przeszla_pln"],
            "c2/koszt_uczciwych_blokad_pln": podsumowanie["koszt_uczciwych_blokad_pln"],
            "c2/bilans_blokad_pln": podsumowanie["bilans_wszystkich_blokad_pln"],
        }
    )
    tagi.update(_werdykty(reguly["sprawdziany"]))
    tagi.update(_werdykty(blokady["sprawdziany"]))
    tagi.update({f"rekomendacja/{r['kod']}": r["rekomendacja"] for r in blokady["18_rekomendacje"]})
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v0",
        opis="Reguły RULES-22 z 2022-03-14 w takiej postaci, w jakiej działały: decyzje zapisane w ryzyko_zdarzenia. "
        "Priorytet do top 100 dziennie: blokada > kolejka > przepuść, kolejność w remisie losowa (wartość oczekiwana). "
        "Raport: docs/c2_reguly.md; porównanie: api/api/ai/fraud_model/evals/porownanie.md.",
        parametry={
            **parametry,
            "reguly": len(blokady["16_bilans"]),
            "reguly_data_wdrozenia": "2022-03-14",
            "priorytet": "blokada=2, kolejka=1, przepusc=0",
            "koszt_uczciwej_blokady_pln": k["wartosc"],
            "koszt_uczciwej_blokady_podal": k["podal"],
        },
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_reguly.json", KATALOG / "wyniki_c2_blokady.json"],
    )


def _zapis_v2(wersja: str) -> Zapis:
    """Nadużycia v2 (`v2_if`, `v2_ae`): miary top 100, sprawdziany A z docs/c2_anomalie.md i zapisany model."""
    parametry, metryki, tagi = _top100(wersja)
    anomalie = _czytaj(KATALOG / "wyniki_c2_anomalie.json")
    katalog = KATALOG_MODELU / "versions" / wersja
    artefakty = _czytaj(katalog / "artefakty.json")
    parametry.update(
        {
            "okres_uczenia_od": artefakty["okres_uczenia"]["od"],
            "okres_uczenia_do_wylacznie": artefakty["okres_uczenia"]["do_wylacznie"],
            "ziarno": artefakty["ziarno"],
            "normalizacja": "percentyl wyniku wśród zdarzeń uczących tego samego typu",
            **{f"detektor_{k}": json.dumps(v, ensure_ascii=False) for k, v in artefakty["parametry_detektora"].items()},
            **{f"cechy_{t}": v["liczba_cech"] for t, v in artefakty["typy"].items()},
            **{f"zdarzenia_uczace_{t}": v["zdarzenia_uczace"] for t, v in artefakty["typy"].items()},
            **{f"biblioteka_{b}": v for b, v in artefakty["biblioteki"].items()},
        }
    )
    for typ, t in anomalie["wedlug_typu"][wersja].items():
        metryki[f"typ/{typ}/zlapane"] = t["zlapane"]
        metryki[f"typ/{typ}/wybrane"] = t["wybrane"]
    metryki["a2/linia_kwoty_zlapane"] = anomalie["a2_linia_kwoty"]["zlapane"]
    for ziarno, s in anomalie["a3_ziarna"][wersja].items():
        metryki[f"a3/wspolne_ziarno_{ziarno}"] = s["srednio"]
    for typ, v in anomalie["a4_kalibracja"][wersja].items():
        metryki[f"a4/q4_powyzej_0_99/{typ}"] = v
    if wersja == "v2_ae":
        for typ, v in anomalie["a5_waskie_gardlo"]["r2_q4"].items():
            metryki[f"a5/r2_q4/{typ}"] = v
        for typ, v in anomalie["a6_domyslne_warstwy"]["r2_q4"].items():
            metryki[f"a6/r2_q4_warstwy_64_32/{typ}"] = v
    for s in anomalie["sprawdziany"]:
        kod, w = s["id"].split(" ", 1)
        if w == wersja:
            tagi[f"sprawdzian/{kod}"] = s["werdykt"]
    modul = {"v2_if": "Isolation Forest", "v2_ae": "autoenkoder"}[wersja]
    return Zapis(
        nazwa_w_porownaniu=f"Nadużycia v2, {modul}",
        opis=f"{modul} osobno dla zamówień, zwrotów i operacji punktowych, bez etykiet; priorytet = percentyl wyniku "
        "wśród zdarzeń uczących tego samego typu; top 100 dziennie w Q1 2026. Raport: docs/c2_anomalie.md; "
        "porównanie: api/api/ai/fraud_model/evals/porownanie.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_anomalie.json"],
        raport="docs/c2_anomalie.md",
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / plik for plik in artefakty["pliki"])],
    )


def zapis_v2_if() -> Zapis:
    return _zapis_v2("v2_if")


def zapis_v2_ae() -> Zapis:
    return _zapis_v2("v2_ae")


def zapis_v2_hybryda() -> Zapis:
    """Nadużycia v2, hybryda: blokady R05 i R14, kolejka z `v2_if`; model to artefakty `v2_if` (nic nowego nie uczy)."""
    parametry, metryki, tagi = _top100("v2_hybryda")
    hyb = _czytaj(KATALOG / "wyniki_c2_hybryda.json")
    katalog_if = KATALOG_MODELU / "versions" / "v2_if"
    artefakty = _czytaj(katalog_if / "artefakty.json")
    h = hyb["hybryda"]
    parametry.update(
        {
            "reguly_blokujace": "R05,R14",
            "kolejka": "priorytet v2_if (percentyl wyniku Isolation Forest w swoim typie)",
            "model_kolejki": "v2_if",
            "model_kolejki_sha256": artefakty["pliki"]["model.joblib"]["sha256"],
        }
    )
    metryki.update(
        {
            "hybryda/blokady_z_etykieta": h["blokady"]["z_etykieta"],
            "hybryda/blokady_odsetek_naduzyc": h["blokady"]["odsetek_naduzyc"],
            "hybryda/kolejka_zlapane": h["kolejka"]["zlapane"],
            "hybryda/kolejka_odsetek_naduzyc": h["kolejka"]["odsetek_naduzyc"],
            **{f"hybryda/uczciwe_blokady_{kod}": x["uczciwe"] for kod, x in h["blokady"]["wedlug_reguly"].items()},
        }
    )
    tagi.update({f"sprawdzian/{s['id']}": s["werdykt"] for s in hyb["sprawdziany"] if s["id"].startswith("H")})
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v2, hybryda",
        opis="Blokady tylko z reguł R05 i R14 (jak dziś), kolejka do 100 zdarzeń dziennie z priorytetu v2_if "
        "(Isolation Forest). Raport: docs/c2_anomalie.md (tabele 11-13); porównanie: "
        "api/api/ai/fraud_model/evals/porownanie.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_hybryda.json"],
        raport="docs/c2_anomalie.md",
        model=[katalog_if / "artefakty.json", *(katalog_if / "artefakty" / plik for plik in artefakty["pliki"])],
    )


def zapis_v3_lgbm() -> Zapis:
    """Nadużycia v3, LightGBM: miary top 100 (Q1 2026), wybór wariantu na kalibracji, sprawdziany L i celowy błąd.

    Wynik „ewaluacji na wczoraj” (wrzesień 2026 z etykietami z eksportu) ma prefiks `bledna_ewaluacja_na_wczoraj/`,
    żeby nikt nie wziął go za miarę modelu; porównujemy tylko metryki `top100/`.
    """
    parametry, metryki, tagi = _top100("v3_lgbm")
    lgbm = _czytaj(KATALOG / "wyniki_c2_lgbm.json")
    katalog = KATALOG_MODELU / "versions" / "v3_lgbm"
    artefakty = _czytaj(katalog / "artefakty.json")
    wybrany = artefakty["wybor_wariantu"]["wybrany"]
    parametry.update(
        {
            "dzien_wdrozenia_T": artefakty["dzien_wdrozenia_T"],
            "okres_uczenia": f"{artefakty['okres_uczenia']['od']} - {artefakty['okres_uczenia']['do_wylacznie']}",
            "okres_kalibracji": f"{artefakty['okres_kalibracji']['od']} - "
            f"{artefakty['okres_kalibracji']['do_wylacznie']}",
            "embargo": f"{artefakty['embargo']['od']} - {artefakty['embargo']['do_wylacznie']}",
            "etykiety_uczace": artefakty["etykiety"],
            "wariant": wybrany,
            "wariant_odrzucony": artefakty["wybor_wariantu"]["odrzucony"],
            "regula_wyboru": artefakty["wybor_wariantu"]["regula"],
            "uczciwe_na_naduzycie_w_probkowaniu": artefakty["uczciwe_na_naduzycie_w_probkowaniu"],
            "ziarno": artefakty["ziarno"],
            "platt_a": artefakty["warianty"][wybrany]["kalibracja"]["a"],
            "platt_b": artefakty["warianty"][wybrany]["kalibracja"]["b"],
            **{f"lgbm_{k}": v for k, v in artefakty["parametry_lgbm"].items()},
            **{f"biblioteka_{b}": v for b, v in artefakty["biblioteki"].items()},
        }
    )
    for wariant, m in artefakty["wybor_wariantu"]["miary_kalibracji"].items():
        metryki[f"kalibracja/{wariant}/zlapane"] = m["zlapane"]
        metryki[f"kalibracja/{wariant}/precyzja"] = m["precyzja"]
    q1 = lgbm["q1"]
    metryki["q1/wariant_odrzucony_zlapane"] = q1["v3_odrzucony"]["zlapane"]
    metryki["q1/linia_kwoty_zlapane"] = q1["kolejka_kwoty"]["zlapane"]
    for typ, t in lgbm["q1_wedlug_typu"]["v3_lgbm"].items():
        metryki[f"typ/{typ}/zlapane"] = t["zlapane"]
        metryki[f"typ/{typ}/wybrane"] = t["wybrane"]
    metryki["l3/zlapane"] = lgbm["l3"]["zlapane"]
    metryki["l3/suma_priorytetow"] = lgbm["l3"]["suma_priorytetow"]
    for ziarno, s in lgbm["l4"].items():
        metryki[f"l4/wspolne_ziarno_{ziarno}"] = s["srednio"]
    marzec = lgbm["marzec"]
    metryki["marzec/precyzja_eksport"] = marzec["v3_eksport"]["precyzja"]
    metryki["marzec/precyzja_na_wczoraj"] = marzec["v3_na_wczoraj"]["precyzja"]
    metryki["marzec/precyzja_skorygowana"] = marzec["precyzja_skorygowana"]
    wrzesien = lgbm["wrzesien"]
    for k in ("zlapane", "naduzycia", "precyzja", "recall"):
        metryki[f"bledna_ewaluacja_na_wczoraj/wrzesien_{k}"] = wrzesien["v3_lgbm"][k]
    metryki["bledna_ewaluacja_na_wczoraj/wrzesien_precyzja_skorygowana"] = wrzesien["precyzja_skorygowana"]
    tagi.update({f"sprawdzian/{s['id']}": s["werdykt"] for s in lgbm["sprawdziany"]})
    tagi["bledna_ewaluacja_na_wczoraj"] = "wrzesień 2026 z etykietami z eksportu: celowy błąd, nie miara modelu"
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v3, LightGBM",
        opis="LightGBM uczony na etykietach w symulacji wdrożenia 2026-01-01 (uczenie 2024-01-01 - 2025-06-30 "
        "z etykietami sprzed T, wybór wariantu i kalibracja Platta na 2025-07 - 2025-09, Q4 2025 embargo); top 100 "
        "dziennie w Q1 2026. Raport: docs/c2_lgbm.md; porównanie: api/api/ai/fraud_model/evals/porownanie.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_lgbm.json"],
        raport="docs/c2_lgbm.md",
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / plik for plik in artefakty["pliki"])],
    )


NAZWY_RODZINY_V3 = {
    "v3_lgbm_graf": "Nadużycia v3, LightGBM z cechami grafu",
    "v3_lgbm_przeciek_sasiedzi": "Nadużycia v3, przeciek (a): sąsiedzi z etykietą z eksportu (PRZECIEK - nie wdrażać)",
    "v3_lgbm_przeciek_status": "Nadużycia v3, przeciek (b): status zamówienia z eksportu (PRZECIEK - nie wdrażać)",
}


def _zapis_v3_rodzina(wersja: str) -> Zapis:
    """v3 z cechami grafu i dwie wersje z celowym przeciekiem (docs/c2_przecieki.md).

    Wersje z przeciekiem dostają tag `przeciek = nie wdrażać` i metrykę `przeciek/bez_przecieku_zlapane`: tyle łapie ten
    sam model z wejściem, jakie miałby w chwili decyzji.
    """
    parametry, metryki, tagi = _top100(wersja)
    wyniki = _czytaj(KATALOG / "wyniki_c2_przecieki.json")
    katalog = KATALOG_MODELU / "versions" / wersja
    artefakty = _czytaj(katalog / "artefakty.json")
    wybrany = artefakty["wybor_wariantu"]["wybrany"]
    parametry.update(
        {
            "dzien_wdrozenia_T": artefakty["dzien_wdrozenia_T"],
            "okres_uczenia": f"{artefakty['okres_uczenia']['od']} - {artefakty['okres_uczenia']['do_wylacznie']}",
            "okres_kalibracji": f"{artefakty['okres_kalibracji']['od']} - "
            f"{artefakty['okres_kalibracji']['do_wylacznie']}",
            "wariant": wybrany,
            "cechy_liczbowe": ",".join(artefakty["cechy_liczbowe"]),
            "cechy_kategorialne": ",".join(artefakty["cechy_kategorialne"]),
            "platt_a": artefakty["warianty"][wybrany]["kalibracja"]["a"],
            "platt_b": artefakty["warianty"][wybrany]["kalibracja"]["b"],
            **{f"lgbm_{k}": v for k, v in artefakty["parametry_lgbm"].items()},
            **{f"biblioteka_{b}": v for b, v in artefakty["biblioteki"].items()},
        }
    )
    for wariant, m in artefakty["wybor_wariantu"]["miary_kalibracji"].items():
        metryki[f"kalibracja/{wariant}/zlapane"] = m["zlapane"]
    for rodzaj, r in wyniki["q1_wedlug_rodzaju"][wersja].items():
        metryki[f"rodzaj/{rodzaj}/zlapane"] = r["zlapane"]
    if wersja == "v3_lgbm_graf":
        metryki["q1/wariant_odrzucony_zlapane"] = wyniki["q1"]["v3_lgbm_graf_odrzucony"]["zlapane"]
        tagi.update({f"sprawdzian/{s['id']}": s["werdykt"] for s in wyniki["sprawdziany"] if s["id"].startswith("P")})
    else:
        metryki["przeciek/bez_przecieku_zlapane"] = wyniki["q1"][f"{wersja}_bez_przecieku"]["zlapane"]
        tagi["przeciek"] = "nie wdrażać"
        tagi.update({f"sprawdzian/{s['id']}": s["werdykt"] for s in wyniki["sprawdziany"] if s["id"].startswith("Z")})
    return Zapis(
        nazwa_w_porownaniu=NAZWY_RODZINY_V3[wersja],
        opis=f"{NAZWY_RODZINY_V3[wersja]}: symulacja wdrożenia 2026-01-01 jak v3_lgbm; top 100 dziennie w Q1 2026. "
        "Raport: docs/c2_przecieki.md; porównanie: api/api/ai/fraud_model/evals/porownanie.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_przecieki.json"],
        raport="docs/c2_przecieki.md",
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / plik for plik in artefakty["pliki"])],
    )


def zapis_v4_kalibracja_typow() -> Zapis:
    """Nadużycia v4: top 100 (Q1 2026), porównanie kalibracji (`c2_kalibracja.py`) i decyzja kosztowa `ryzyko_bc`.

    Metryki `kalibracja/` pochodzą z okresu kalibracji (poza próbą) i z Q1 2026, `decyzja/` z decyzji kontekstu na
    p tej wersji w Q1 2026 (`c2_decyzja.py`); między wersjami porównujemy tylko metryki `top100/`.
    """
    wersja = "v4_kalibracja_typow"
    parametry, metryki, tagi = _top100(wersja)
    kal = _czytaj(KATALOG / "wyniki_c2_kalibracja.json")
    dec = _czytaj(KATALOG / "wyniki_c2_decyzja.json")
    katalog = KATALOG_MODELU / "versions" / wersja
    artefakty = _czytaj(katalog / "artefakty.json")
    par = dec["parametry"]
    parametry.update(
        {
            "model_bazowy": artefakty["model_bazowy"]["wersja"],
            "model_bazowy_sha256": artefakty["model_bazowy"]["sha256"],
            "kalibracja": artefakty["kalibracja"]["wariant"],
            "okres_kalibracji": f"{artefakty['okres_kalibracji']['od']} - "
            f"{artefakty['okres_kalibracji']['do_wylacznie']}",
            "etykiety_kalibracji": artefakty["etykiety_kalibracji"],
            "regula_wyboru_kalibracji": kal["wybor"]["regula"],
            "decyzja_k_pln": round(par["k_pln"], 2),
            **{f"decyzja_l_pln_{t}": round(v, 2) for t, v in par["l_pln"].items()},
            "decyzja_koszt_przegladu_pln": round(par["koszt_przegladu_pln"], 4),
            "decyzja_skutecznosc": par["skutecznosc"],
            "decyzja_kolejka_dziennie": par["kolejka_dziennie"],
            **{f"biblioteka_{b}": v for b, v in artefakty["biblioteki"].items()},
        }
    )
    for okres, wyniki in (("oof", kal["kalibracja"]), ("q1", kal["q1"])):
        for wariant, m in wyniki["warianty"].items():
            metryki[f"kalibracja/{okres}/{wariant}/brier"] = m["brier"]
            metryki[f"kalibracja/{okres}/{wariant}/auc"] = m["auc"]
    for klucz, m in dec["warianty"].items():
        for miara in ("zatrzymane", "recall_wartosc", "koszt_calkowity_pln", "koszt_przy_stalym_zespole_pln"):
            metryki[f"decyzja/{klucz}/{miara}"] = m[miara]
    glowny = dec["warianty"][f"{dec['kalibracja_wybrana']}/decyzja"]
    for miara in (
        "blokady",
        "blokady_naduzycia",
        "uczciwe_blokady",
        "piatek_18_24_blokady",
        "piatek_18_24_uczciwe",
        "kolejka",
        "kolejka_naduzycia",
        "kolejka_zlapane",
        "recall",
        "recall_wartosc",
        "koszt_calkowity_pln",
    ):
        metryki[f"decyzja/{miara}"] = glowny[miara]
    metryki["decyzja/rules22_koszt_calkowity_pln"] = dec["rules22"]["koszt_calkowity_pln"]
    tagi.update({f"sprawdzian/{kod}": s["werdykt"] for kod, s in kal["sprawdziany"].items() if "werdykt" in s})
    tagi.update({f"sprawdzian/K4/{w}": s["werdykt"] for w, s in kal["sprawdziany"]["K4"].items()})
    tagi.update({f"sprawdzian/{kod}": s["werdykt"] for kod, s in dec["sprawdziany"].items()})
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v4, LightGBM z grafem, kalibracja izotoniczna w typach",
        opis="Klasyfikator v3_lgbm_graf bez zmian, kalibracja izotoniczna osobno w typach zdarzeń (2025-07 - 2025-09, "
        "etykiety sprzed 2026-01-01); top 100 dziennie w Q1 2026 i decyzja kosztowa ryzyko_bc (blokada p > K/(L+K), "
        "kolejka 95 dziennie po p × L z warunkiem kosztu przeglądu). Raport: docs/c2_decyzja.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_kalibracja.json", KATALOG / "wyniki_c2_decyzja.json"],
        raport="docs/c2_decyzja.md",
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / plik for plik in artefakty["pliki"])],
    )


def zapis_v4_retrening() -> Zapis:
    """Nadużycia v4, comiesięczny retrening: top 100 (Q1 2026) i ocena kolejki, eksploracji i retreningu.

    Metryki `top100/` z `wyniki_porownanie.json` (porównywalne z innymi wersjami), reszta z `wyniki_c2_kolejka.json`:
    `decyzja/` to reguła od 2026-12-09 na p tej wersji, `retrening/` sprawdziany R2-R4, `kolejka/` remisy (D11)
    i eksploracja (E1-E3) na p aktywnej `v4_kalibracja_typow`. Model w MLflow: modele z T oceny (Q1 2026).
    """
    from api.ai.fraud_model.versions.v4_retrening import model as retr

    wersja = "v4_retrening"
    parametry, metryki, tagi = _top100(wersja)
    w = _czytaj(KATALOG / "wyniki_c2_kolejka.json")
    s = w["sprawdziany"]
    katalog = KATALOG_MODELU / "versions" / wersja
    artefakty = _czytaj(katalog / "artefakty.json")
    przepis = artefakty["przepis"]
    oceny = [str(t) for t in retr.T_OCENY]
    parametry.update(
        {
            "dni_dojrzalosci": przepis["dni_dojrzalosci"],
            "dni_kalibracji": przepis["dni_kalibracji"],
            "wariant": przepis["wariant"],
            "kalibracja": przepis["kalibracja"],
            "ziarno": przepis["ziarno"],
            "T_oceny": ", ".join(oceny),
            **{f"T_{t}_sha256": artefakty["modele"][t]["plik"]["sha256"] for t in oceny},
            **{f"T_{t}_etykiety_uczenia": artefakty["modele"][t]["etykiety_uczenia"]["razem"] for t in oceny},
            **{f"decyzja_{k}": v for k, v in w["parametry"].items() if not isinstance(v, dict)},
            **{f"biblioteka_{b}": v for b, v in artefakty["biblioteki"].items()},
        }
    )
    for miara in (
        "blokady",
        "blokady_naduzycia",
        "uczciwe_blokady",
        "kolejka_naduzycia",
        "zatrzymane",
        "recall",
        "recall_wartosc",
        "koszt_calkowity_pln",
    ):
        metryki[f"decyzja/{miara}"] = w["regula_v4_retrening"][miara]
        metryki[f"decyzja_v4_kalibracja_typow/{miara}"] = w["regula_v4"][miara]
    metryki["retrening/roznica_zlapanych"] = s["R2"]["roznica_zlapanych"]["roznica"]
    metryki["retrening/roznica_zlapanych_p2_5"] = s["R2"]["roznica_zlapanych"]["p2_5"]
    metryki["retrening/roznica_zlapanych_p97_5"] = s["R2"]["roznica_zlapanych"]["p97_5"]
    metryki["retrening/brier_e3"] = s["R3"]["v4_retrening"]["brier_e3"]
    metryki["retrening/brier_e3_v4_kalibracja_typow"] = s["R3"]["v4_kalibracja_typow"]["brier_e3"]
    metryki["retrening/iloraz_brier"] = s["R3"]["iloraz_brier"]
    metryki["retrening/etykiety_kalibracji_znane_min_pct"] = min(
        r["znane_pct"] for r in s["R4"]["wiersze"] if r["okres"] == "kalibracja" and r["typ"] == "razem"
    )
    for k in ("surowy_wynik", "czas_zdarzenia", "los_oczekiwane", "miejsca_rozstrzygane_remisem_dziennie"):
        metryki[f"kolejka/remis/{k}"] = s["D11"][k]
    for k in ("strata_naduzycia_pct", "strata_wartosci_pct", "eksploracja_oczekiwane_naduzycia"):
        metryki[f"kolejka/eksploracja/{k}"] = s["E1"][k]
    metryki["kolejka/eksploracja/szansa_zera_pct"] = s["E2"]["szansa_zera_pct"]
    metryki["kolejka/eksploracja/auc_rozpoznania"] = s["E3"]["auc_poza_proba"]
    metryki["kolejka/warunek_kosztu/nie_oplaca_sie_dziennie"] = w["warunek_kosztu_tylko_raport"][
        "nie_oplaca_sie_dziennie"
    ]
    tagi.update({f"sprawdzian/{kod}": v["werdykt"] for kod, v in s.items()})
    return Zapis(
        nazwa_w_porownaniu="Nadużycia v4, comiesięczny retrening na zdarzeniach starszych niż 120 dni",
        opis="Przepis v4_kalibracja_typow uczony od nowa 1. dnia miesiąca na zdarzeniach starszych niż 120 dni, "
        "z etykietami i decyzjami analityków sprzed dnia retreningu; Q1 2026 oceniają modele z 2026-01-01, 02-01 "
        "i 03-01. Raport: docs/c2_kolejka.md.",
        parametry=parametry,
        metryki=metryki,
        tagi=tagi,
        pliki=[WYNIKI_POROWNANIA, KATALOG / "wyniki_c2_kolejka.json"],
        raport="docs/c2_kolejka.md",
        model=[katalog / "artefakty.json", *(katalog / "artefakty" / t / "model.joblib" for t in oceny)],
    )


WERSJE = {
    "v0_reguly": zapis_v0_reguly,
    "v2_if": zapis_v2_if,
    "v2_ae": zapis_v2_ae,
    "v2_hybryda": zapis_v2_hybryda,
    "v3_lgbm": zapis_v3_lgbm,
    **{w: (lambda w=w: _zapis_v3_rodzina(w)) for w in NAZWY_RODZINY_V3},
    "v4_kalibracja_typow": zapis_v4_kalibracja_typow,
    "v4_retrening": zapis_v4_retrening,
}


def zapisz(wersja: str, adres: str | None = None, katalog_artefaktow: Path | None = None) -> tuple[str, bool]:
    """Zapisuje wersję jako przebieg o nazwie `wersja`; zwraca (id przebiegu, czy powstał nowy)."""
    if wersja not in WERSJE:
        raise KeyError(f"Nie znam wersji {wersja}. Znane: {', '.join(WERSJE)}")
    if not (KATALOG_MODELU / "versions" / wersja).is_dir():
        raise FileNotFoundError(f"Brak katalogu versions/{wersja}")
    zapis = WERSJE[wersja]()
    skrot = _skrot([*zapis.pliki, *zapis.model])
    id_eksperymentu = eksperyment(EKSPERYMENT, adres, katalog_artefaktow)
    juz_sa = mlflow.search_runs(
        experiment_ids=[id_eksperymentu],
        filter_string=f"tags.wersja = '{wersja}' and tags.wyniki_sha256 = '{skrot}'",
        output_format="list",
    )
    if juz_sa:
        return juz_sa[0].info.run_id, False
    tagi = {
        "wersja": wersja,
        "nazwa_w_porownaniu": zapis.nazwa_w_porownaniu,
        "raport": zapis.raport,
        "aktywna_w_current_yaml": "tak" if _aktywna_wersja() == wersja else "nie",
        "wyniki_sha256": skrot,
        "zrodlo_wynikow": ", ".join(p.name for p in zapis.pliki),
        "git_commit": _git_commit(),
        **zapis.tagi,
    }
    with mlflow.start_run(experiment_id=id_eksperymentu, run_name=wersja, tags=tagi, description=zapis.opis) as run:
        mlflow.log_params(zapis.parametry)
        mlflow.log_metrics({k: float(v) for k, v in zapis.metryki.items()})
        for plik in zapis.pliki:
            mlflow.log_artifact(str(plik), artifact_path="wyniki")
        mlflow.log_artifact(str(KATALOG / "porownanie.md"), artifact_path="wyniki")
        for plik in zapis.model:
            mlflow.log_artifact(str(plik), artifact_path="model")
        return run.info.run_id, True


def _skrot(pliki: list[Path]) -> str:
    h = hashlib.sha256()
    for plik in pliki:
        h.update(plik.read_bytes())
    return h.hexdigest()


def _aktywna_wersja() -> str | None:
    for linia in (KATALOG_MODELU / "current.yaml").read_text(encoding="utf-8").splitlines():
        if linia.startswith("version:"):
            wartosc = linia.split(":", 1)[1].split("#")[0].strip()
            return None if wartosc in ("", "null", "~") else wartosc
    return None


def _git_commit() -> str:
    try:
        wynik = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=KATALOG_GLOWNY, capture_output=True, text=True, check=True, timeout=10
        )
        return wynik.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "nieznany"


def main() -> None:
    parser = argparse.ArgumentParser(description="Zapis wersji Nadużyć w MLflow (eksperyment fraud).")
    parser.add_argument(
        "--wersja", action="append", choices=list(WERSJE), help="katalog z versions/; domyślnie wszystkie"
    )
    for wersja in parser.parse_args().wersja or list(WERSJE):
        id_przebiegu, nowy = zapisz(wersja)
        print(f"{wersja}: {'zapisano przebieg' if nowy else 'już był przebieg'} {id_przebiegu}")


if __name__ == "__main__":
    main()
