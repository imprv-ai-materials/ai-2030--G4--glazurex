"""Zero-shot: model wizyjno-językowy liczy palety i luźne kartony na klatkach `data/wideo/klatki_v1`.

Uruchomienie z katalogu głównego repozytorium (klucz `OPENAI_API_KEY` i adres `OPENAI_BASE_URL` w `.env`):

    PYTHONPATH=api poetry run python -m api.ai.detektor_dok.zero_shot.liczenie_vlm

Skrypt wysyła każdą z 80 klatek osobno (jedno zapytanie = jedna klatka) z poleceniem `POLECENIE` i odbiera JSON
`{"palety": …, "kartony": …}` w trybie ścisłym (Structured Outputs). Robi `PRZEBIEGI` przebiegi tego samego polecenia:
przebieg 1 to wynik wersji, przebieg 2 służy tylko do sprawdzianu powtarzalności. Każda odpowiedź od razu trafia
jako wiersz do `wyniki/<WERSJA>/przebieg_<n>.jsonl` (klatka, liczby, model, który odpowiedział, tokeny, czas), więc
przerwany przebieg wznawia się od brakujących klatek i nie płaci drugi raz. Model, polecenie, schemat i ustawienia
leżą obok w `wyniki/<WERSJA>/konfiguracja.json`; gdy się zmienią, skrypt odmawia dopisania do starych wyników
(zmiana polecenia albo modelu to nowa wersja: nowa `WERSJA`). Na końcu woła `ocena.main()`, która porównuje odpowiedzi
z `liczby_obiektow` i pisze tabele, wykres i wyniki do raportu.

Klatki czyta adapter `api.adapters.pliki.wideo` (tylko `data/wideo/`), model woła adapter
`api.adapters.llm.openai_json` (odpowiedzi nie są zapisywane po stronie OpenAI: `store=False`). Polecenie napisałem
raz, przed pierwszym przebiegiem, i nie stroiłem go na tych klatkach: `klatki_v1` z `liczby_obiektow` to zbiór oceny.

Opcje: `--tylko-ocena` (bez zapytań do API, tylko ocena zapisanych odpowiedzi), `--limit N` (pierwsze N klatek, do
próby), `--przebiegi K`.
"""

import argparse
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from api.adapters.llm.openai_json import klient, wiadomosc_z_obrazem, zapytaj_json
from api.adapters.pliki import wideo

KATALOG = Path(__file__).resolve().parent
WERSJA = "zero_shot_v1"
KATALOG_WYNIKOW = KATALOG / "wyniki" / WERSJA

# Przypięta wersja modelu (nie alias), ta sama co w kartach segmentów, żeby wynik dało się powtórzyć.
MODEL = "gpt-5.5-2026-04-23"
WYSILEK = "medium"
# `high`: w próbie na jednej klatce 1280 × 720 `high`, `auto` i `original` dały po 1 117 tokenów wejścia, `low` 185.
DETAIL = "high"
ROWNOLEGLE = 5
PRZEBIEGI = 2
PROBY = 3

INSTRUKCJA = (
    "Liczysz towar na zdjęciach z kamery w centrum dystrybucyjnym producenta płytek ceramicznych. Kamera wisi w hali "
    "nad bramą doku i patrzy w dół: u góry zdjęcia jest wnętrze naczepy, pośrodku próg bramy, na dole posadzka hali. "
    "Odpowiadasz tylko liczbami w formacie JSON."
)
POLECENIE = (
    "Policz na tym zdjęciu palety i luźne kartony.\n"
    "- palety: każda paleta to jedna paleta, także paleta z kartonami albo płytkami ułożonymi na niej (paleta "
    "z kartonami to jedna paleta; kartonów stojących na palecie nie licz osobno);\n"
    "- kartony: tylko luźne kartony, które nie stoją na palecie (np. na posadzce, na wózku platformowym, w rękach "
    "człowieka).\n"
    "Licz w całym kadrze: w naczepie, na progu i w hali. Nie licz wózków widłowych ani ludzi.\n"
    'Zwróć JSON {"palety": liczba palet, "kartony": liczba luźnych kartonów}.'
)
SCHEMAT = {
    "type": "object",
    "properties": {"palety": {"type": "integer"}, "kartony": {"type": "integer"}},
    "required": ["palety", "kartony"],
    "additionalProperties": False,
}


def konfiguracja() -> dict:
    """Wszystko, co wyznacza odpowiedź modelu; zapisywane obok wyników i porównywane przy wznowieniu."""
    return {
        "wersja": WERSJA,
        "model": MODEL,
        "wysilek_rozumowania": WYSILEK,
        "detail_obrazu": DETAIL,
        "instrukcja": INSTRUKCJA,
        "polecenie": POLECENIE,
        "schemat": SCHEMAT,
        "zbior": "data/wideo/klatki_v1/*.jpg",
        "rownolegle_zapytania": ROWNOLEGLE,
    }


def sprawdz_konfiguracje(katalog: Path = KATALOG_WYNIKOW) -> None:
    """Zapisuje konfigurację przy pierwszym przebiegu; przy kolejnym wymaga tej samej (inaczej nowa WERSJA)."""
    plik = katalog / "konfiguracja.json"
    teraz = konfiguracja()
    if plik.exists():
        zapisana = json.loads(plik.read_text(encoding="utf-8"))
        rozne = sorted(k for k in teraz if zapisana.get(k) != teraz[k])
        if rozne:
            raise RuntimeError(
                f"Konfiguracja różni się od zapisanej w {plik} ({', '.join(rozne)}). Zmiana modelu albo polecenia to "
                "nowa wersja: zmień WERSJA, zamiast dopisywać do starych wyników."
            )
        return
    katalog.mkdir(parents=True, exist_ok=True)
    zapis = {**teraz, "utworzono": datetime.now().isoformat(timespec="seconds")}
    plik.write_text(json.dumps(zapis, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def plik_przebiegu(przebieg: int, katalog: Path = KATALOG_WYNIKOW) -> Path:
    return katalog / f"przebieg_{przebieg}.jsonl"


def wczytaj_przebieg(przebieg: int, katalog: Path = KATALOG_WYNIKOW) -> list[dict]:
    plik = plik_przebiegu(przebieg, katalog)
    if not plik.exists():
        return []
    return [json.loads(w) for w in plik.read_text(encoding="utf-8").splitlines() if w.strip()]


def policz_klatke(sciezka: str, przebieg: int, klient_openai, zapytaj=zapytaj_json) -> dict:
    """Jedno zapytanie o jedną klatkę; do `PROBY` prób przy błędzie API. Czas to czas udanej próby."""
    tresc = wiadomosc_z_obrazem(POLECENIE, wideo.wczytaj_bajty(sciezka), DETAIL)
    for proba in range(1, PROBY + 1):
        start = time.perf_counter()
        try:
            odp = zapytaj(INSTRUKCJA, tresc, SCHEMAT, MODEL, "liczby", WYSILEK, klient_openai=klient_openai)
        except Exception:  # noqa: BLE001 - błąd sieci albo API: ponawiamy, po ostatniej próbie przekazujemy dalej
            if proba == PROBY:
                raise
            time.sleep(2**proba)
            continue
        czas = time.perf_counter() - start
        return {
            "plik": sciezka.rsplit("/", 1)[-1],
            "przebieg": przebieg,
            "palety": int(odp.dane["palety"]),
            "kartony": int(odp.dane["kartony"]),
            "czas_s": round(czas, 3),
            "proby": proba,
            "data_czas": datetime.now().isoformat(timespec="seconds"),
            **odp.metadane(),
        }
    raise AssertionError("nieosiągalne")


def uruchom_przebieg(
    przebieg: int, klatki: list[str], klient_openai, katalog: Path = KATALOG_WYNIKOW, zapytaj=zapytaj_json
) -> dict:
    """Wysyła klatki, których jeszcze nie ma w pliku przebiegu; zwraca liczbę nowych odpowiedzi i błędów."""
    gotowe = {w["plik"] for w in wczytaj_przebieg(przebieg, katalog)}
    brakujace = [s for s in klatki if s.rsplit("/", 1)[-1] not in gotowe]
    zamek = threading.Lock()
    nowe, bledy = 0, []
    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        zadania = {pula.submit(policz_klatke, s, przebieg, klient_openai, zapytaj): s for s in brakujace}
        for zadanie in as_completed(zadania):
            try:
                wiersz = zadanie.result()
            except Exception as e:  # noqa: BLE001 - zapisujemy błąd do raportu przebiegu, klatka zostaje brakująca
                bledy.append({"plik": zadania[zadanie], "blad": f"{type(e).__name__}: {e}"[:300]})
                continue
            with zamek:
                with plik_przebiegu(przebieg, katalog).open("a", encoding="utf-8") as plik:
                    plik.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
                nowe += 1
    return {
        "przebieg": przebieg,
        "klatki": len(klatki),
        "juz_gotowe": len(gotowe),
        "nowe": nowe,
        "bledy": bledy,
        "czas_scienny_s": round(time.perf_counter() - start, 1),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--tylko-ocena", action="store_true", help="bez zapytań do API, tylko ocena zapisanych")
    parser.add_argument("--limit", type=int, default=None, help="tylko pierwsze N klatek (próba)")
    parser.add_argument("--przebiegi", type=int, default=PRZEBIEGI)
    argumenty = parser.parse_args()

    if not argumenty.tylko_ocena:
        sprawdz_konfiguracje()
        klatki = wideo.pliki("klatki_v1", "*.jpg")[: argumenty.limit]
        c = klient()
        for przebieg in range(1, argumenty.przebiegi + 1):
            raport = uruchom_przebieg(przebieg, klatki, c)
            print(json.dumps(raport, ensure_ascii=False))
            plik = KATALOG_WYNIKOW / "przebiegi_log.jsonl"
            with plik.open("a", encoding="utf-8") as log:
                log.write(json.dumps({**raport, "data_czas": datetime.now().isoformat(timespec="seconds")}) + "\n")

    from api.ai.detektor_dok.zero_shot import ocena

    ocena.main()


if __name__ == "__main__":
    main()
