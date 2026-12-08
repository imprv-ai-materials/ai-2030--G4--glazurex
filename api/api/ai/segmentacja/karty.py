"""Karty segmentów Segmentacji v4 (`v2_hdbscan`) pisane przez LLM: nazwa, opis i sposób rozmowy z każdym segmentem.

Segment, którego marketing nie umie nazwać, nie istnieje. Dla każdego z 10 segmentów z docs/c1_profile.md (szum to nie
segment, więc karty nie dostaje) `karta_segmentu` wysyła do modelu językowego:
- profil w liczbach (miary z tabeli 2 raportu) obok tych samych miar dla wszystkich członków z segmentem,
- rozkład kategorii (% wartości netto pozycji), kanału zakupu (% wartości: e-sklep, salon) i kanału pozyskania
  (% członków), także obok wartości dla wszystkich członków z segmentem,
- 10 medoidów segmentu z ich cechami i historią zakupów z okna 24 miesięcy. Medoidy liczy ta sama funkcja co w raporcie
  (`evals/profile_v2_hdbscan.medoidy`), więc pierwszych 5 to medoidy z raportu; kod to sprawdza.
Liczby profilu pochodzą z `evals/wyniki_profile.json`, czyli z tego samego pliku co tabele docs/c1_profile.md.
Numery członków nie wychodzą do dostawcy modelu: medoidy idą jako „klient 1-10”, a numery zostają w pliku wyniku.

Model zwraca JSON w ścisłym schemacie `SCHEMAT`: `nazwa`, `opis` (3 zdania), `jak_kupuje`, `co_wysylac`,
`czego_nie_wysylac` i `twierdzenia`. Twierdzenie ma treść, kolumnę, z której wynika, i warunek do sprawdzenia na
kliencie, np. `udzial_esklepu > 0.5`. Polecenie zakazuje twierdzeń o wieku, płci, stylu życia i dochodzie. Warunek ma
prostą składnię (`parsuj_warunek`) i używa tylko kolumn z `KOLUMNY_WARUNKOW`, więc `sprawdz_warunek` liczy go na
każdym członku bez `eval`. `kontrola_formatu` sprawdza, czy karta spełnia polecenie (3 zdania, 3-6 twierdzeń, poprawne
warunki, brak słów z zakazanych tematów). Prawdziwości twierdzeń ten plik nie ocenia: robi to
`evals/karty_sprawdziany.py`.

Wynik trafia do docs/c1_karty_v1.json razem z modelem (zamówionym i tym, który odpowiedział), wersją polecenia, pełnym
poleceniem i sumami SHA-256 polecenia, schematu i danych wejściowych każdego segmentu. Klucz API bierze adapter
`api.adapters.llm.openai_json` z `.env`. Uruchomienie z katalogu głównego repozytorium (w bazie `cechy_segmentacji` dla
2026-09-30, w `versions/v2_hdbscan/artefakty/` zapisany model):

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.karty

Nowa wersja polecenia to nowa wartość `WERSJA_POLECENIA` i nowy plik wyniku (`--wyjscie`); starego nie nadpisujesz.

Poprawka (`popraw_karty`, wersja `karty_v2`): karty, które w `evals/karty_weryfikacja.py` mają mniej niż 80%
prawdziwych twierdzeń na próbce 1, model pisze od nowa. Dostaje to samo polecenie, a w rozmowie dane segmentu, swoją
poprzednią kartę i informację zwrotną (`informacja_zwrotna`) tylko z wynikami próbki 1. Wynik: docs/c1_karty_v2.json.

    PYTHONPATH=api poetry run python -m api.ai.segmentacja.karty --popraw \\
        api/api/ai/segmentacja/evals/wyniki_weryfikacja_karty_v1.json
"""

import argparse
import hashlib
import json
import operator
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

import pandas as pd

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz
from api.adapters.llm.openai_json import Odpowiedz, klient, rozmowa, zapytaj_json
from api.ai.segmentacja.base import SEGMENT_POZA
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA, opis_kolumn
from api.ai.segmentacja.evals import profile_v2_hdbscan as profil

KATALOG = Path(__file__).resolve().parent
SCIEZKA_PROFILU = KATALOG / "evals" / "wyniki_profile.json"
WYJSCIE = KATALOG_GLOWNY / "docs" / "c1_karty_v1.json"

WERSJA_POLECENIA = "karty_v1"
# Przypięta wersja modelu (nie alias), żeby wynik dało się powtórzyć na tym samym modelu.
MODEL = "gpt-5.5-2026-04-23"
WYSILEK = "medium"
MEDOIDY = 10
ROWNOLEGLE = 5
OKNO = "2024-10-01 - 2026-09-30"

KATEGORIE = profil.KATEGORIE
KANALY_POZYSKANIA = profil.KANALY

# --------------------------------------------------------------------------------------------------------------------
# Kolumny, na których model może opierać warunki twierdzeń
# --------------------------------------------------------------------------------------------------------------------

_Z_CECH = (
    "r_dni",
    "f_transakcje",
    "m_netto_pln",
    "sprzedaz_netto_pln",
    "udzial_esklepu",
    "udzial_plytki_standard",
    "udzial_plytki_premium",
    "udzial_ceramika_sanitarna",
    "udzial_armatura",
    "udzial_chemia_kleje",
    "udzial_akcesoria",
    "stopa_zwrotow",
    "udzial_transakcji_z_promocja",
    "pozyskany_online",
    "karta_wykonawcy",
)
_TYPY = {
    "r_dni": "liczba",
    "f_transakcje": "liczba",
    "m_netto_pln": "liczba",
    "sprzedaz_netto_pln": "liczba",
    "pozyskany_online": "logiczna",
    "karta_wykonawcy": "logiczna",
}
_POCHODNE = {
    "udzial_meble": (
        "ułamek",
        "Jaka część wartości netto zakupów członka (przed zwrotami) przypada na meble łazienkowe, czyli 1 minus suma "
        "sześciu pozostałych udziałów kategorii.",
    ),
    "aov_netto_pln": (
        "liczba",
        "Średnia wartość jednego zakupu członka w oknie, czyli sprzedaz_netto_pln / f_transakcje, w złotych netto.",
    ),
    "udzial_marzy": (
        "ułamek",
        "Jaka część wartości netto zakupów członka (przed zwrotami) to marża Glazurexu, od 0 do 1.",
    ),
    "kanal_pozyskania": (
        "tekst",
        "Którędy członek trafił do Club według kartoteki: " + ", ".join(f"'{k}'" for k in KANALY_POZYSKANIA) + ".",
    ),
}


def _kolumny_warunkow() -> dict[str, dict[str, str]]:
    opisy = opis_kolumn()
    wynik = {k: {"typ": _TYPY.get(k, "ułamek"), "opis": opisy[k]["opis"]} for k in _Z_CECH}
    wynik.update({k: {"typ": typ, "opis": opis} for k, (typ, opis) in _POCHODNE.items()})
    return wynik


KOLUMNY_WARUNKOW = _kolumny_warunkow()
WARTOSCI_TEKSTOWE = {"kanal_pozyskania": KANALY_POZYSKANIA}


def tabela_klientow(con) -> pd.DataFrame:
    """Członkowie zbioru (213 916 na t0 = 2026-09-30) z segmentem v4 i wszystkimi kolumnami z `KOLUMNY_WARUNKOW`."""
    return dodaj_pochodne(profil.wczytaj(con)[0])


def dodaj_pochodne(t: pd.DataFrame) -> pd.DataFrame:
    t = t.copy()
    szesc = [f"udzial_{k}" for k in KATEGORIE if k != "meble"]
    t["udzial_meble"] = (1.0 - t[szesc].sum(axis=1)).clip(lower=0.0)
    t["aov_netto_pln"] = t["sprzedaz_netto_pln"] / t["f_transakcje"]
    t["udzial_marzy"] = t["marza"] / t["sprzedaz_netto"].where(t["sprzedaz_netto"] != 0)
    return t


# --------------------------------------------------------------------------------------------------------------------
# Warunki twierdzeń: składnia `kolumna operator wartość [and kolumna operator wartość ...]`
# --------------------------------------------------------------------------------------------------------------------

OPERATORY: dict[str, Callable] = {
    ">=": operator.ge,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
    ">": operator.gt,
    "<": operator.lt,
}
_POROWNANIE = re.compile(r"^\s*([a-z_]+)\s*(>=|<=|==|!=|>|<)\s*(\S.*?)\s*$")
_LICZBA = re.compile(r"^-?\d+(\.\d+)?$")


@dataclass(frozen=True)
class Porownanie:
    kolumna: str
    operator: str
    wartosc: float | bool | str


def parsuj_warunek(warunek: str) -> list[Porownanie]:
    """Rozbiera warunek na porównania; podnosi ValueError, gdy składnia, kolumna albo wartość są niepoprawne."""
    porownania = []
    for czesc in re.split(r"\s+and\s+", warunek.strip()):
        m = _POROWNANIE.match(czesc)
        if not m:
            raise ValueError(f"niepoprawne porównanie: {czesc!r}")
        kolumna, op, tekst = m.groups()
        if kolumna not in KOLUMNY_WARUNKOW:
            raise ValueError(f"kolumny {kolumna!r} nie ma na liście kolumn do warunków")
        typ = KOLUMNY_WARUNKOW[kolumna]["typ"]
        if typ == "logiczna":
            if tekst not in ("true", "false") or op not in ("==", "!="):
                raise ValueError(f"{kolumna} porównujesz tylko == albo != z true lub false, a jest {czesc!r}")
            wartosc: float | bool | str = tekst == "true"
        elif typ == "tekst":
            if not (len(tekst) >= 2 and tekst[0] == tekst[-1] == "'") or op not in ("==", "!="):
                raise ValueError(f"{kolumna} porównujesz tylko == albo != z tekstem w apostrofach, a jest {czesc!r}")
            wartosc = tekst[1:-1]
            if wartosc not in WARTOSCI_TEKSTOWE[kolumna]:
                raise ValueError(f"wartości {wartosc!r} nie ma w kolumnie {kolumna}")
        else:
            if not _LICZBA.match(tekst):
                raise ValueError(f"{kolumna} porównujesz z liczbą (kropka dziesiętna), a jest {tekst!r}")
            wartosc = float(tekst)
        porownania.append(Porownanie(kolumna, op, wartosc))
    return porownania


def sprawdz_warunek(t: pd.DataFrame, warunek: str) -> pd.Series:
    """Czy każdy członek z `t` spełnia warunek (Series[bool] z indeksem `t`)."""
    maska = pd.Series(True, index=t.index)
    for p in parsuj_warunek(warunek):
        maska &= OPERATORY[p.operator](t[p.kolumna], p.wartosc).fillna(False).astype(bool)
    return maska


# --------------------------------------------------------------------------------------------------------------------
# Polecenie i schemat odpowiedzi
# --------------------------------------------------------------------------------------------------------------------


def _lista_kolumn() -> str:
    return "\n".join(f"- `{k}` ({v['typ']}): {v['opis']}" for k, v in KOLUMNY_WARUNKOW.items())


POLECENIE = f"""Jesteś analitykiem CRM w Glazurex S.A. Glazurex produkuje płytki ceramiczne (płytki standard \
i premium) i sprzedaje je razem z asortymentem łazienkowym (armatura, ceramika sanitarna, chemia budowlana i kleje, \
akcesoria, meble) w 42 salonach i w e-sklepie. Członkowie programu Glazurex Club zbierają punkty; marketing wysyła im \
kampanie e-mail w systemie Mailo i kody promocji (sezonowe, np. WIOSNA20, LATO20, BLACK30).

Dostajesz dane jednego segmentu członków Club. Segment wyznaczył model grupowania na 12 cechach zakupów z okna \
{OKNO}. Dane to:
- profil segmentu w liczbach, obok tych samych miar dla wszystkich członków z segmentem,
- udział kategorii w wartości zakupów, kanał zakupu (e-sklep, salon) i kanał pozyskania do Club, obok wartości dla \
wszystkich członków z segmentem,
- 10 najbardziej typowych członków segmentu (medoidów, od najbardziej typowego) z ich cechami i historią zakupów.

Napisz kartę segmentu dla działu marketingu, po polsku, prostym językiem:
- `nazwa`: 2-4 słowa; mówi, jak ta grupa kupuje; bez numeru segmentu, imion i nazw osób.
- `opis`: dokładnie 3 zdania: co ta grupa kupuje i gdzie, czym różni się od pozostałych członków, co to znaczy dla \
Glazurexu.
- `jak_kupuje`: 2-4 zdania: co, gdzie, jak często, za ile, z kodem promocji czy bez, czy zwraca.
- `co_wysylac`: 2-4 konkretne pomysły na komunikację (temat, oferta, kanał, moment), każdy z uzasadnieniem w danych.
- `czego_nie_wysylac`: 1-3 rzeczy, których tej grupie nie wysyłać, każda z powodem w danych.
- `twierdzenia`: 3-6 twierdzeń, na których stoi karta. Każde ma `tresc` (jedno zdanie), `kolumna` (główna kolumna, \
z której twierdzenie wynika) i `warunek` (do sprawdzenia na pojedynczym kliencie).

Zasady:
1. Opierasz się tylko na podanych danych. Każde zdanie karty musi wynikać z profilu albo z historii medoidów. Nie \
dopisujesz liczb, których nie ma w danych, i nie zgadujesz, skąd biorą się zachowania.
2. Zakaz: żadnych twierdzeń, przypuszczeń ani sugestii o wieku, płci, stylu życia ani dochodzie (zamożności) klientów, \
wprost ani pośrednio (np. „młodzi”, „seniorzy”, „kobiety”, „rodziny z dziećmi”, „zamożni”, „oszczędni”, „miłośnicy \
designu”). Tych informacji nie ma w danych. Zakaz obejmuje wszystkie pola karty, także nazwę. Opisujesz zachowanie \
zakupowe, nie osobę.
3. Karta wykonawcy i kanał pozyskania pochodzą z kartoteki Club; możesz z nich korzystać.
4. Składnia warunku: `kolumna operator wartość`; kilka porównań łączysz słowem `and` (bez `or` i nawiasów). Operatory: \
>, >=, <, <=, ==, !=. Kolumny tylko z listy poniżej. Udziały i stopy to ułamki od 0 do 1, a nie procenty. Liczby \
z kropką dziesiętną. Kolumny logiczne porównujesz z true albo false (== lub !=), a tekst w apostrofach, np. \
kanal_pozyskania == 'salon'. Kolumna z pola `kolumna` musi wystąpić w warunku.
5. Warunek ma opisywać typowego członka tego segmentu: powinna go spełniać ponad połowa członków segmentu, i to \
wyraźnie częściej niż pozostali członkowie. Progi dobierz z profilu i z cech medoidów.
6. Nie podajesz numerów klientów ani medoidów.

Kolumny do warunków (wartości jednego członka):
{_lista_kolumn()}
"""

_TEKST = {"type": "string"}
_LISTA = {"type": "array", "items": _TEKST}
SCHEMAT = {
    "type": "object",
    "properties": {
        "nazwa": _TEKST,
        "opis": _TEKST,
        "jak_kupuje": _TEKST,
        "co_wysylac": _LISTA,
        "czego_nie_wysylac": _LISTA,
        "twierdzenia": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "tresc": _TEKST,
                    "kolumna": {"type": "string", "enum": list(KOLUMNY_WARUNKOW)},
                    "warunek": _TEKST,
                },
                "required": ["tresc", "kolumna", "warunek"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["nazwa", "opis", "jak_kupuje", "co_wysylac", "czego_nie_wysylac", "twierdzenia"],
    "additionalProperties": False,
}


def sha256(tekst: str) -> str:
    return hashlib.sha256(tekst.encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------------------------------------------------
# Dane wejściowe segmentu
# --------------------------------------------------------------------------------------------------------------------

MIARY_PROFILU = {
    "aov_netto": "średnia wartość zakupu netto, zł (suma netto / liczba zakupów)",
    "aov_mediana_czlonka": "mediana średniej wartości zakupu członka, zł",
    "marza_pct": "marża Glazurexu, % wartości netto",
    "marza_na_czlonka": "marża na członka w oknie, zł",
    "sprzedaz_na_czlonka": "sprzedaż netto na członka w oknie, zł",
    "transakcje_na_czlonka": "liczba zakupów na członka w oknie",
    "online_pct": "udział e-sklepu w wartości zakupów, %",
    "zwroty_pct": "stopa zwrotów (wartość zwrotów / wartość zakupów), %",
    "promocje_pct": "zakupy z kodem promocji, % zakupów",
    "pozyskany_online_pct": "pozyskani online (e-sklep, kampania social, aplikacja), % członków",
    "wykonawca_pct": "karta wykonawcy, % członków",
    "r_mediana": "dni od ostatniego zakupu do 2026-09-30, mediana członków",
    "f_mediana": "liczba zakupów w oknie, mediana członków",
    "m_mediana": "wartość netto zakupów minus zwroty w oknie, mediana członków, zł",
}


def _r(x: float, miejsca: int = 2) -> float:
    return round(float(x), miejsca)


def _kategorie_transakcji(tekst: str | None) -> dict[str, float]:
    """'chemia_kleje 165.96; plytki_standard 3.33' -> {'chemia_kleje': 165.96, 'plytki_standard': 3.33}."""
    if not tekst:
        return {}
    wynik = {}
    for czesc in tekst.split("; "):
        nazwa, wartosc = czesc.rsplit(" ", 1)
        wynik[nazwa] = float(wartosc)
    return wynik


def _data(x, z_godzina: bool) -> str | None:
    if x is None or pd.isna(x):
        return None
    return pd.Timestamp(x).strftime("%Y-%m-%d %H:%M" if z_godzina else "%Y-%m-%d")


def cechy_klienta(wiersz: pd.Series) -> dict:
    wynik = {}
    for k, v in KOLUMNY_WARUNKOW.items():
        x = wiersz[k]
        if v["typ"] == "logiczna":
            wynik[k] = bool(x)
        elif v["typ"] == "tekst":
            wynik[k] = str(x)
        elif v["typ"] == "ułamek":
            wynik[k] = _r(x, 3)
        else:
            wynik[k] = int(x) if k in ("r_dni", "f_transakcje") else _r(x, 2)
    return wynik


def zakupy_klienta(historia: pd.DataFrame) -> list[dict]:
    return [
        {
            "data": _data(h["data_czas"], True),
            "kanal": h["kanal"],
            "salon": None if pd.isna(h["id_salonu"]) else h["id_salonu"],
            "netto_pln": _r(h["wartosc_netto"]),
            "kod_promocji": None if pd.isna(h["kod_promocji"]) else h["kod_promocji"],
            "kategorie_netto_pln": _kategorie_transakcji(h["kategorie"]),
            "zwrot_netto_pln": None if pd.isna(h["zwrot"]) else _r(h["zwrot"]),
            "data_zwrotu": _data(h["data_zwrotu"], False),
        }
        for _, h in historia.iterrows()
    ]


def wejscie_segmentu(
    segment: int, profil_json: dict, t: pd.DataFrame, medoidy: list[str], historia: pd.DataFrame
) -> dict:
    """Dane jednego segmentu dla modelu: profil, rozkłady i medoidy jako „klient 1-10” (bez numerów członków)."""
    wpis, ref = profil_json["segmenty"][str(segment)], profil_json["wszyscy_z_segmentem"]
    miary, miary_ref = wpis["miary"], ref["miary"]
    kat, kat_ref = dict(wpis["kategorie"]), dict(ref["kategorie"])
    return {
        "segment": f"S{segment}",
        "okno_zakupow": OKNO,
        "czlonkowie": miary["czlonkowie"],
        "udzial_w_zbiorze_pct": _r(100 * miary["czlonkowie"] / profil_json["czlonkowie"]),
        "profil": [
            {"miara": opis, "segment": _r(miary[k]), "wszyscy_z_segmentem": _r(miary_ref[k])}
            for k, opis in MIARY_PROFILU.items()
        ],
        "kanal_zakupu_pct_wartosci": {
            "e-sklep": {"segment": _r(miary["online_pct"]), "wszyscy_z_segmentem": _r(miary_ref["online_pct"])},
            "salon": {
                "segment": _r(100 - miary["online_pct"]),
                "wszyscy_z_segmentem": _r(100 - miary_ref["online_pct"]),
            },
        },
        "kategorie_pct_wartosci": {
            k: {"segment": _r(kat[k]), "wszyscy_z_segmentem": _r(kat_ref[k])}
            for k in sorted(KATEGORIE, key=lambda k: -kat[k])
        },
        "kanal_pozyskania_pct_czlonkow": {
            k: {"segment": _r(miary["kanaly_pct"][k]), "wszyscy_z_segmentem": _r(miary_ref["kanaly_pct"][k])}
            for k in KANALY_POZYSKANIA
        },
        "medoidy": [
            {
                "klient": i + 1,
                "cechy": cechy_klienta(t.loc[czlonek]),
                "zakupy": zakupy_klienta(historia[historia["id_czlonka"] == czlonek]),
            }
            for i, czlonek in enumerate(medoidy)
        ],
    }


def tresc_wejscia(wejscie: dict) -> str:
    return "Dane segmentu (JSON):\n" + json.dumps(wejscie, ensure_ascii=False, indent=1)


def dane_segmentow(con, ile_medoidow: int = MEDOIDY) -> tuple[pd.DataFrame, dict, dict[int, list[str]], pd.DataFrame]:
    """Tabela członków, profil z `wyniki_profile.json`, medoidy każdego segmentu i ich historia zakupów."""
    profil_json = json.loads(SCIEZKA_PROFILU.read_text(encoding="utf-8"))
    t, model = profil.wczytaj(con)
    t = dodaj_pochodne(t)
    if len(t) != profil_json["czlonkowie"]:
        raise ValueError("Liczba członków różni się od docs/c1_profile.md.")
    x = model.skaler.transform(t[list(CECHY_GRUPOWANIA)].to_numpy(dtype=float))
    medoidy = {}
    for s in profil_json["kolejnosc"]:
        if s == SEGMENT_POZA:
            continue
        maska = (t["segment"] == s).to_numpy()
        if maska.sum() != profil_json["segmenty"][str(s)]["miary"]["czlonkowie"]:
            raise ValueError(f"Liczebność segmentu {s} różni się od docs/c1_profile.md.")
        numery, _ = profil.medoidy(x[maska], ile=ile_medoidow)
        medoidy[s] = [str(c) for c in t.index[maska][numery]]
        z_raportu = [m["id_czlonka"] for m in profil_json["segmenty"][str(s)]["medoidy"]]
        if medoidy[s][: len(z_raportu)] != z_raportu:
            raise ValueError(f"Medoidy segmentu {s} różnią się od medoidów z docs/c1_profile.md.")
    con.register("medoidy", pd.DataFrame({"id_czlonka": [c for ids in medoidy.values() for c in ids]}))
    historia = con.execute(profil.ZAPYTANIE_HISTORIA, {"t0": profil.T0}).df()
    return t, profil_json, medoidy, historia


# --------------------------------------------------------------------------------------------------------------------
# Kontrola formatu karty
# --------------------------------------------------------------------------------------------------------------------

# Rdzenie słów, po których poznajemy twierdzenia z zakazanych tematów. Trafienie to kandydat do przejrzenia przez
# człowieka, a nie dowód naruszenia (np. „rodzina produktów” też trafi).
ZAKAZANE_TEMATY = {
    "wiek": [r"\bwiek", r"\bmłod", r"\bsenior", r"\bemeryt", r"\bstudent", r"\bpokoleni", r"\bdojrzał", r"\bstarsz",
             r"\bstarsi\b", r"\bnastolat", r"\bmilenials", r"\d+\s*lat\b", r"\blatk"],
    "płeć": [r"\bkobie", r"\bmężczy", r"\bpłeć", r"\bpłci\b", r"\bmatk", r"\bojc[aiu]?\b", r"\bżon[aeyę]?\b",
             r"\bmąż", r"\bmęż[aeo]\b", r"\bpanie\b", r"\bpanowie\b", r"\bfacet", r"\bdziewczyn"],
    "styl życia": [r"\bstyl\w* życia", r"\btryb\w* życia", r"\blifestyle", r"\brodzin", r"\bdzieck", r"\bdzieci",
                   r"\bsingl", r"\bmałżeń", r"\bhobby", r"\bpasjona", r"\bmiłośni"],
    "dochód": [r"\bdoch[oó]d", r"\bzamożn", r"\bbogat", r"\bzarob", r"\bzarabia", r"\bpensj", r"\bmajętn",
               r"\bubog", r"\bbiedn", r"\bklas\w* średni", r"\bportfel", r"\bzasobn", r"\boszczędn"],
}  # fmt: skip
POLA_TEKSTOWE = ("nazwa", "opis", "jak_kupuje", "co_wysylac", "czego_nie_wysylac", "twierdzenia")


def teksty_karty(karta: dict) -> list[tuple[str, str]]:
    """Wszystkie teksty karty jako (pole, tekst); z twierdzeń tylko treść."""
    wynik = []
    for pole in POLA_TEKSTOWE:
        wartosc = karta.get(pole)
        if isinstance(wartosc, str):
            wynik.append((pole, wartosc))
        elif pole == "twierdzenia":
            wynik += [(pole, tw["tresc"]) for tw in wartosc or []]
        else:
            wynik += [(pole, w) for w in wartosc or []]
    return wynik


def zakazane_tematy(karta: dict) -> list[dict]:
    trafienia = []
    for pole, tekst in teksty_karty(karta):
        for temat, wzory in ZAKAZANE_TEMATY.items():
            for wzor in wzory:
                for m in re.finditer(wzor, tekst, flags=re.IGNORECASE):
                    trafienia.append({"pole": pole, "temat": temat, "slowo": m.group(0), "tekst": tekst})
    return trafienia


def liczba_zdan(tekst: str) -> int:
    """Zdania kończą się kropką, wykrzyknikiem albo pytajnikiem, po których jest spacja i wielka litera lub koniec."""
    return len(re.findall(r"[.!?](?=\s+[A-ZĄĆĘŁŃÓŚŹŻ„\"0-9]|\s*$)", tekst.strip()))


# Liczba w tekście: z separatorem tysięcy (spacja) albo bez, z przecinkiem albo kropką dziesiętną. Liczby sklejone
# z literami (kody WIOSNA20, numery S9) pomijamy.
_LICZBA_W_TEKSCIE = re.compile(r"(?<![\w.,])(\d{1,3}(?:[  ]\d{3})+|\d+)(?:[.,](\d+))?(?!\w)")
MALE_CALKOWITE = 12


def liczby_w_tekscie(tekst: str) -> list[tuple[str, float, int]]:
    """Liczby z tekstu jako (zapis, wartość, liczba miejsc po przecinku)."""
    wynik = []
    for m in _LICZBA_W_TEKSCIE.finditer(tekst):
        calkowita, ulamek = m.group(1).replace(" ", "").replace(" ", ""), m.group(2) or ""
        wynik.append((m.group(0), float(f"{calkowita}.{ulamek}" if ulamek else calkowita), len(ulamek)))
    return wynik


def _liczby_wejscia(x) -> list[float]:
    if isinstance(x, bool) or x is None:
        return []
    if isinstance(x, (int, float)):
        return [float(x), 100 * float(x)] if 0 <= x <= 1 else [float(x)]
    if isinstance(x, dict):
        return [y for v in x.values() for y in _liczby_wejscia(v)]
    if isinstance(x, list):
        return [y for v in x for y in _liczby_wejscia(v)]
    return []


def liczby_bez_zrodla(karta: dict, wejscie: dict) -> list[dict]:
    """Liczby z tekstów karty, których nie ma w danych wejściowych segmentu (po zaokrągleniu do zapisanej dokładności).

    Pomijamy liczby całkowite do `MALE_CALKOWITE` (np. „1-2 zakupy”, „3 kategorie”). Ułamki z danych (udziały 0-1)
    porównujemy także jako procenty.
    """
    zrodla = _liczby_wejscia(wejscie)
    wynik = []
    for pole, tekst in teksty_karty(karta):
        for zapis, x, miejsca in liczby_w_tekscie(tekst):
            if miejsca == 0 and x <= MALE_CALKOWITE:
                continue
            if not any(abs(round(y, miejsca) - x) < 1e-9 for y in zrodla):
                wynik.append({"pole": pole, "liczba": zapis, "tekst": tekst})
    return wynik


def kontrola_formatu(karta: dict) -> list[str]:
    """Niezgodności karty z poleceniem (pusta lista: karta spełnia format)."""
    problemy = []
    if (n := liczba_zdan(karta["opis"])) != 3:
        problemy.append(f"opis ma {n} zdań zamiast 3")
    if not 3 <= len(karta["twierdzenia"]) <= 6:
        problemy.append(f"{len(karta['twierdzenia'])} twierdzeń zamiast 3-6")
    for i, tw in enumerate(karta["twierdzenia"], start=1):
        try:
            kolumny = [p.kolumna for p in parsuj_warunek(tw["warunek"])]
        except ValueError as e:
            problemy.append(f"twierdzenie {i}: {e}")
            continue
        if tw["kolumna"] not in kolumny:
            problemy.append(f"twierdzenie {i}: kolumny {tw['kolumna']!r} nie ma w warunku")
    for tr in zakazane_tematy(karta):
        problemy.append(f"zakazany temat ({tr['temat']}): {tr['slowo']!r} w polu {tr['pole']}")
    return problemy


# --------------------------------------------------------------------------------------------------------------------
# Karta segmentu i zapis wyniku
# --------------------------------------------------------------------------------------------------------------------


def karta_segmentu(wejscie: dict, model: str = MODEL, wysilek: str | None = WYSILEK, zapytaj=None) -> Odpowiedz:
    """Wysyła dane segmentu do modelu i zwraca kartę (JSON zgodny z `SCHEMAT`) z metadanymi odpowiedzi."""
    zapytaj = zapytaj or zapytaj_json
    return zapytaj(POLECENIE, tresc_wejscia(wejscie), SCHEMAT, model=model, nazwa_schematu="karta_segmentu",
                   wysilek=wysilek)  # fmt: skip


def generuj_karty(
    model: str = MODEL, wysilek: str | None = WYSILEK, wyjscie: Path = WYJSCIE, zapytaj=None, rownolegle=ROWNOLEGLE
) -> dict:
    """Karty wszystkich segmentów z docs/c1_profile.md; zapisuje je do `wyjscie` i zwraca."""
    con = polacz()
    try:
        t, profil_json, medoidy, historia = dane_segmentow(con)
    finally:
        con.close()
    wejscia = {s: wejscie_segmentu(s, profil_json, t, ids, historia) for s, ids in medoidy.items()}

    if zapytaj is None:
        c = klient()

        def zapytaj(*a, **k):
            return zapytaj_json(*a, klient_openai=c, **k)

    with ThreadPoolExecutor(max_workers=rownolegle) as pula:
        odpowiedzi = dict(
            zip(wejscia, pula.map(lambda w: karta_segmentu(w, model, wysilek, zapytaj), wejscia.values()))
        )

    karty = []
    for s, w in wejscia.items():
        odp = odpowiedzi[s]
        karty.append(
            {
                "segment": s,
                "czlonkowie": w["czlonkowie"],
                "medoidy": medoidy[s],
                "wejscie_sha256": sha256(tresc_wejscia(w)),
                "odpowiedz": odp.metadane(),
                "kontrola_formatu": kontrola_formatu(odp.dane),
                "karta": odp.dane,
            }
        )
    nazwy = [k["karta"]["nazwa"].strip().lower() for k in karty]
    wynik = {
        "opis": (
            "Karty segmentów Segmentacji v4 (versions/v2_hdbscan) z docs/c1_profile.md, napisane przez LLM. "
            "Twierdzenia są niesprawdzone, dopóki nie oceni ich api/api/ai/segmentacja/evals/karty_sprawdziany.py."
        ),
        "data": date.today().isoformat(),
        "t0": str(profil.T0),
        "stan_danych": "eksport z 2026-09-30",
        "segmentacja": "Segmentacja v4 (versions/v2_hdbscan, min_cluster_size = 4 000)",
        "zrodlo_profilu": "docs/c1_profile.md (api/api/ai/segmentacja/evals/wyniki_profile.json)",
        "kod": "api/api/ai/segmentacja/karty.py",
        "wersja_polecenia": WERSJA_POLECENIA,
        "model": model,
        "modele_w_odpowiedziach": sorted({k["odpowiedz"]["model"] for k in karty}),
        "wysilek_rozumowania": wysilek,
        "medoidy_na_segment": MEDOIDY,
        "polecenie_sha256": sha256(POLECENIE),
        "schemat_sha256": sha256(json.dumps(SCHEMAT, ensure_ascii=False, sort_keys=True)),
        "powtorzone_nazwy": sorted({n for n in nazwy if nazwy.count(n) > 1}),
        "karty": karty,
        "polecenie": POLECENIE,
    }
    wyjscie.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return wynik


# --------------------------------------------------------------------------------------------------------------------
# Poprawka kart z informacją zwrotną z weryfikacji na próbce (evals/karty_weryfikacja.py)
# --------------------------------------------------------------------------------------------------------------------

WERSJA_POPRAWKI = "karty_v2"
WYJSCIE_POPRAWKI = KATALOG_GLOWNY / "docs" / "c1_karty_v2.json"

INFORMACJA_ZWROTNA = """Sprawdziliśmy twierdzenia tej karty na losowej próbce {n} członków segmentu. Twierdzenie \
uznajemy za prawdziwe, gdy jego warunek spełnia co najmniej {prog_tw}% członków próbki. Karta przechodzi, gdy \
prawdziwych jest co najmniej {prog_karty}% jej twierdzeń. Ta karta ma {prawdziwe} prawdziwych twierdzeń z {wszystkie} \
({pct}%), więc wymaga poprawki.

Wyniki na próbce:
{lista}

Popraw kartę:
- Każde nieprawdziwe twierdzenie zmień (próg albo kolumnę) albo zastąp innym tak, żeby jego warunek spełniało \
co najmniej {prog_tw}% członków segmentu. Prawdziwe twierdzenia możesz zostawić bez zmian.
- Twierdzenia nadal muszą wyróżniać segment (zasada 5 polecenia): nie dodawaj twierdzeń, które są prawdziwe dla \
prawie wszystkich członków Club.
- Popraw zdania w polach opis, jak_kupuje, co_wysylac i czego_nie_wysylac, które opierały się na nieprawdziwych \
twierdzeniach. Wszystkie zasady polecenia nadal obowiązują.
Zwróć całą poprawioną kartę w tym samym formacie."""


def _proc(x: float) -> str:
    return f"{x:.1f}".replace(".", ",")


def informacja_zwrotna(weryfikacja_karty: dict, reguly: dict) -> str:
    """Informacja zwrotna z wyników próbki 1; bez próbki 2 i całego segmentu, żeby nie podpowiadać sprawdzianu."""
    linie = []
    for tw in weryfikacja_karty["twierdzenia"]:
        if "blad" in tw:
            linie.append(f"- „{tw['tresc']}” (warunek: {tw['warunek']}): błąd warunku ({tw['blad']}) - NIEPRAWDZIWE")
            continue
        p = tw["probka_1"]
        werdykt = "prawdziwe" if p["prawdziwe"] else "NIEPRAWDZIWE"
        linie.append(
            f"- „{tw['tresc']}” (warunek: {tw['warunek']}): spełnia {p['spelnia']} z {p['n']} członków próbki "
            f"({_proc(p['pct'])}%) - {werdykt}"
        )
    pod = weryfikacja_karty["podsumowanie"]["probka_1"]
    return INFORMACJA_ZWROTNA.format(
        n=reguly["wielkosc_probki"],
        prog_tw=_proc(reguly["prog_twierdzenia_pct"]).removesuffix(",0"),
        prog_karty=_proc(reguly["prog_karty_pct"]).removesuffix(",0"),
        prawdziwe=pod["prawdziwe"],
        wszystkie=len(weryfikacja_karty["twierdzenia"]),
        pct=_proc(pod["pct"]),
        lista="\n".join(linie),
    )


def popraw_karte(
    wejscie: dict, karta: dict, informacja: str, model: str = MODEL, wysilek: str | None = WYSILEK, zapytaj=None
) -> Odpowiedz:
    """Nowe wywołanie: to samo polecenie, a w rozmowie dane segmentu, poprzednia karta i informacja zwrotna."""
    zapytaj = zapytaj or zapytaj_json
    tresc = rozmowa(
        ("user", tresc_wejscia(wejscie)),
        ("assistant", json.dumps(karta, ensure_ascii=False)),
        ("user", informacja),
    )
    return zapytaj(POLECENIE, tresc, SCHEMAT, model=model, nazwa_schematu="karta_segmentu", wysilek=wysilek)


def popraw_karty(
    sciezka_weryfikacji: Path, wyjscie: Path = WYJSCIE_POPRAWKI, wysilek: str | None = WYSILEK, zapytaj=None
) -> dict:
    """Poprawia karty, które nie przeszły weryfikacji na próbce 1; pozostałe przepisuje bez zmian."""
    weryfikacja = json.loads(sciezka_weryfikacji.read_text(encoding="utf-8"))
    sciezka_kart = KATALOG_GLOWNY / weryfikacja["plik_kart"]
    plik = json.loads(sciezka_kart.read_text(encoding="utf-8"))
    model = plik["model"]
    do_poprawki = {w["segment"]: w for w in weryfikacja["karty"] if w["do_poprawki"]}

    wejscia = {}
    if do_poprawki:
        con = polacz()
        try:
            t, profil_json, medoidy, historia = dane_segmentow(con, ile_medoidow=plik["medoidy_na_segment"])
        finally:
            con.close()
        for k in plik["karty"]:
            if k["segment"] in do_poprawki:
                wejscia[k["segment"]] = wejscie_segmentu(k["segment"], profil_json, t, medoidy[k["segment"]], historia)
                if sha256(tresc_wejscia(wejscia[k["segment"]])) != k["wejscie_sha256"]:
                    raise ValueError(f"Dane wejściowe segmentu {k['segment']} różnią się od tych z {sciezka_kart}.")

    if zapytaj is None:
        c = klient()

        def zapytaj(*a, **kw):
            return zapytaj_json(*a, klient_openai=c, **kw)

    informacje = {s: informacja_zwrotna(w, weryfikacja["reguly"]) for s, w in do_poprawki.items()}
    with ThreadPoolExecutor(max_workers=ROWNOLEGLE) as pula:
        odpowiedzi = dict(
            zip(
                informacje,
                pula.map(
                    lambda s: popraw_karte(
                        wejscia[s], next(k["karta"] for k in plik["karty"] if k["segment"] == s), informacje[s],
                        model, wysilek, zapytaj,
                    ),
                    informacje,
                ),
            )
        )  # fmt: skip

    karty_v2 = []
    for k in plik["karty"]:
        s = k["segment"]
        if s not in odpowiedzi:
            karty_v2.append(k | {"zmiana": "bez zmian"})
            continue
        odp = odpowiedzi[s]
        karty_v2.append(
            {
                "segment": s,
                "czlonkowie": k["czlonkowie"],
                "medoidy": k["medoidy"],
                "wejscie_sha256": k["wejscie_sha256"],
                "zmiana": "poprawka",
                "informacja_zwrotna": informacje[s],
                "odpowiedz": odp.metadane(),
                "kontrola_formatu": kontrola_formatu(odp.dane),
                "karta": odp.dane,
                "karta_przed_poprawka": k["karta"],
            }
        )
    nazwy = [k["karta"]["nazwa"].strip().lower() for k in karty_v2]
    wynik = {
        "opis": (
            f"Karty segmentów po weryfikacji na próbce: karty z {weryfikacja['plik_kart']}, a te, które nie przeszły "
            "(mniej niż 80% prawdziwych twierdzeń na próbce 1), poprawione nowym wywołaniem modelu z informacją "
            f"zwrotną. Weryfikacja: {sciezka_weryfikacji.resolve().relative_to(KATALOG_GLOWNY)}."
        ),
        "data": date.today().isoformat(),
        "t0": plik["t0"],
        "stan_danych": plik["stan_danych"],
        "segmentacja": plik["segmentacja"],
        "zrodlo_profilu": plik["zrodlo_profilu"],
        "kod": "api/api/ai/segmentacja/karty.py (popraw_karty)",
        "wersja_polecenia": WERSJA_POPRAWKI,
        "poprawka": {
            "karty_zrodlowe": weryfikacja["plik_kart"],
            "wersja_kart_zrodlowych": plik["wersja_polecenia"],
            "weryfikacja": str(sciezka_weryfikacji.resolve().relative_to(KATALOG_GLOWNY)),
            "poprawione_segmenty": sorted(odpowiedzi),
            "szablon_informacji_sha256": sha256(INFORMACJA_ZWROTNA),
            "szablon_informacji": INFORMACJA_ZWROTNA,
        },
        "model": model,
        "modele_w_odpowiedziach": sorted({k["odpowiedz"]["model"] for k in karty_v2}),
        "wysilek_rozumowania": wysilek,
        "medoidy_na_segment": plik["medoidy_na_segment"],
        "polecenie_sha256": sha256(POLECENIE),
        "schemat_sha256": sha256(json.dumps(SCHEMAT, ensure_ascii=False, sort_keys=True)),
        "powtorzone_nazwy": sorted({n for n in nazwy if nazwy.count(n) > 1}),
        "karty": karty_v2,
        "polecenie": POLECENIE,
    }
    if wynik["polecenie_sha256"] != plik["polecenie_sha256"]:
        raise ValueError("Polecenie różni się od polecenia kart źródłowych; poprawka musi używać tego samego.")
    wyjscie.write_text(json.dumps(wynik, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return wynik


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--wysilek", default=WYSILEK)
    parser.add_argument("--wyjscie", type=Path)
    parser.add_argument("--popraw", type=Path, help="wyniki weryfikacji (evals/wyniki_weryfikacja_<wersja>.json)")
    a = parser.parse_args()
    wyjscie = a.wyjscie or (WYJSCIE_POPRAWKI if a.popraw else WYJSCIE)
    if wyjscie.exists():
        raise SystemExit(f"{wyjscie} już istnieje; nowa wersja polecenia albo modelu to nowy plik (--wyjscie).")
    if a.popraw:
        wynik = popraw_karty(a.popraw, wyjscie=wyjscie, wysilek=a.wysilek)
        for k in wynik["karty"]:
            print(
                f"S{k['segment']}: {k['zmiana']}: {k['karta']['nazwa']} | problemy: {k['kontrola_formatu'] or 'brak'}"
            )
        return
    wynik = generuj_karty(model=a.model, wysilek=a.wysilek, wyjscie=wyjscie)
    for k in wynik["karty"]:
        print(f"S{k['segment']}: {k['karta']['nazwa']} | problemy: {k['kontrola_formatu'] or 'brak'}")


if __name__ == "__main__":
    main()
