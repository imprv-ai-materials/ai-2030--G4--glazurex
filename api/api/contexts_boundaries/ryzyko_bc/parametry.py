"""Parametry decyzji Nadużyć v4: wartości od właścicieli (`zalozenia.yaml`) i wartości liczone z danych ich wzorami.

Z `zalozenia.yaml` (każda z właścicielem i datą): koszt etatu analityka, obsługa BOK na blokadę, pojemność
przeglądów, skuteczność analityka i liczba zdarzeń w kolejce dziennie. Z danych, wzorami zapisanymi w sekcji `wzory`:
- koszt przeglądu = suma etatów (`ryzyko_analitycy.etat`) × 12 × koszt etatu / przeglądy w roku (`przegladniete`);
- K, koszt zablokowania uczciwego zamówienia (wzór Joanny Pietrzak) = średnia wartość netto zamówień zablokowanych
  przez RULES-22 (`decyzja_regul = 'blokada'`) bez etykiety nadużycia × marża e-sklepu (suma `marza_pln` / suma
  `wartosc_netto` w `sprzedaz_transakcje`, kanał `e-sklep`) + obsługa BOK;
- L, strata z przeoczonego nadużycia w typie zdarzenia (Robert Malinowski) = średnia `kwota_straty_pln` etykiet
  nadużyć tego typu.
Domyślne okresy z polecenia: K i L z Q1 2026 (czas lokalny), przeglądy z 2025 roku. Sprawdzian D3 w
`ai/fraud_model/evals/c2_decyzja.py` liczy K i L także z okresu kalibracji modelu, z etykietami znanymi w dniu
wdrożenia (`etykiety_przed`).

Wszystkie zapytania czytają bazę przez połączenie z `adapters/db/polaczenie.py`; czas lokalny jak w CLAUDE.md.
"""

from dataclasses import asdict, dataclass, field
from pathlib import Path

import yaml

SCIEZKA_ZALOZEN = Path(__file__).resolve().with_name("zalozenia.yaml")
TYPY = ("zamowienie", "zwrot", "punkty")
LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"
OKRES_Q1_2026 = ("2026-01-01", "2026-04-01")
ROK_PRZEGLADOW = 2025
# Dzień po eksporcie: liczą się wszystkie etykiety, które do niego dotarły.
PO_EKSPORCIE = "2026-10-01"
# Remis p × L na granicy kolejki: `wynik` = surowy wynik modelu (od 2026-12-09), `czas` = wcześniejsze zdarzenie.
REMISY = ("wynik", "czas")
REMISY_Z_ZALOZEN = {"surowy_wynik": "wynik", "czas": "czas"}
WARUNKI_KOSZTU = ("tylko_raport", "ogranicza_kolejke")


class BrakZalozenia(KeyError):
    """W `zalozenia.yaml` brakuje wartości od właściciela; trzeba o nią zapytać, a nie ją wymyślać."""


def wczytaj_zalozenia(sciezka: Path = SCIEZKA_ZALOZEN) -> dict:
    return yaml.safe_load(sciezka.read_text(encoding="utf-8")) or {}


def wartosc(zalozenia: dict, sekcja: str, klucz: str) -> float:
    """Liczba z `zalozenia.yaml` razem z wymaganym właścicielem (`podal`) i datą."""
    wpis = (zalozenia.get(sekcja) or {}).get(klucz)
    if not wpis or wpis.get("wartosc") is None:
        raise BrakZalozenia(f"Brak {sekcja}.{klucz} w {SCIEZKA_ZALOZEN.name}: zapytaj właściciela kontekstu ryzyko_bc.")
    if not wpis.get("podal") or not wpis.get("data"):
        raise BrakZalozenia(f"{sekcja}.{klucz} nie ma podanego właściciela albo daty.")
    return float(wpis["wartosc"])


def ustawienie(zalozenia: dict, sekcja: str, klucz: str, dozwolone: tuple[str, ...]) -> str:
    """Ustawienie tekstowe z `zalozenia.yaml` (np. `warunek_kosztu`), z właścicielem i datą, z listy dozwolonych."""
    wpis = (zalozenia.get(sekcja) or {}).get(klucz)
    if not wpis or wpis.get("wartosc") is None or not wpis.get("podal") or not wpis.get("data"):
        raise BrakZalozenia(f"Brak {sekcja}.{klucz} z właścicielem i datą w {SCIEZKA_ZALOZEN.name}.")
    if wpis["wartosc"] not in dozwolone:
        raise ValueError(f"{sekcja}.{klucz} = {wpis['wartosc']!r}; dozwolone: {dozwolone}")
    return str(wpis["wartosc"])


ZAPYTANIE_PRZEGLADOW = f"""
SELECT (SELECT sum(etat) FROM ryzyko_analitycy) AS etaty,
       count(*) FILTER (WHERE r.przegladniete) AS przeglady,
       count(DISTINCT {LOKALNY}::DATE) AS dni
FROM ryzyko_zdarzenia r
WHERE year({LOKALNY}) = $rok
"""

ZAPYTANIE_K = f"""
WITH zablokowane AS (
    SELECT z.wartosc_netto
    FROM ryzyko_zdarzenia r
    JOIN esklep_zamowienia z ON z.id_zamowienia = r.id_zrodla
    LEFT JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
    WHERE r.typ_zdarzenia = 'zamowienie' AND r.decyzja_regul = 'blokada' AND e.id_zdarzenia IS NULL
      AND {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
), marza AS (
    SELECT sum(marza_pln) / sum(wartosc_netto) AS marza, count(*) AS transakcje
    FROM sprzedaz_transakcje
    WHERE kanal = 'e-sklep' AND data_czas >= $od::TIMESTAMP AND data_czas < $do::TIMESTAMP
)
SELECT (SELECT count(*) FROM zablokowane) AS zablokowane_bez_etykiety,
       (SELECT avg(wartosc_netto) FROM zablokowane) AS srednia_netto,
       marza.marza, marza.transakcje
FROM marza
"""

ZAPYTANIE_L = f"""
SELECT r.typ_zdarzenia, count(*) AS naduzycia, avg(e.kwota_straty_pln) AS srednia_strata,
       sum(e.kwota_straty_pln) AS suma_strat
FROM ryzyko_zdarzenia r
JOIN ryzyko_etykiety e ON e.id_zdarzenia = r.id_zdarzenia AND e.data_etykiety < $przed::DATE
WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
GROUP BY 1
ORDER BY 1
"""


def koszt_przegladu(con, zalozenia: dict, rok: int = ROK_PRZEGLADOW) -> dict:
    """Koszt jednego przeglądu: etaty × 12 × miesięczny koszt etatu / przeglądy w roku `rok`."""
    etaty, przeglady, dni = con.execute(ZAPYTANIE_PRZEGLADOW, {"rok": rok}).fetchone()
    etat = wartosc(zalozenia, "koszty", "koszt_etatu_analityka_pln_miesiecznie")
    if not przeglady:
        raise ValueError(f"W {rok} roku nie ma przeglądów: kosztu przeglądu nie da się policzyć.")
    roczny = float(etaty) * 12 * etat
    return {
        "rok": rok,
        "etaty": float(etaty),
        "koszt_etatu_miesiecznie_pln": etat,
        "koszt_roczny_pln": roczny,
        "przeglady": int(przeglady),
        "dni": int(dni),
        "przeglady_dziennie": przeglady / dni,
        "koszt_przegladu_pln": roczny / przeglady,
    }


def koszt_uczciwej_blokady(con, zalozenia: dict, od: str, do: str, etykiety_przed: str = PO_EKSPORCIE) -> dict:
    """K (wzór Joanny Pietrzak) z zamówień zablokowanych w [od, do) bez etykiety i marży e-sklepu z tego okresu."""
    zablokowane, srednia, marza, transakcje = con.execute(
        ZAPYTANIE_K, {"od": od, "do": do, "przed": etykiety_przed}
    ).fetchone()
    if not zablokowane or marza is None:
        raise ValueError(f"W [{od}, {do}) brak blokad bez etykiety albo sprzedaży e-sklepu: K nie do policzenia.")
    bok = wartosc(zalozenia, "koszty", "obsluga_bok_na_blokade_pln")
    return {
        "okres": {"od": od, "do_wylacznie": do, "etykiety_przed": etykiety_przed},
        "zablokowane_bez_etykiety": int(zablokowane),
        "srednia_netto_pln": float(srednia),
        "marza_esklepu": float(marza),
        "transakcje_esklepu": int(transakcje),
        "obsluga_bok_pln": bok,
        "k_pln": float(srednia) * float(marza) + bok,
    }


def straty_typow(con, od: str, do: str, etykiety_przed: str = PO_EKSPORCIE) -> dict[str, dict]:
    """L dla każdego typu zdarzenia: średnia strata z etykiet nadużyć ze zdarzeń w [od, do)."""
    df = con.execute(ZAPYTANIE_L, {"od": od, "do": do, "przed": etykiety_przed}).df()
    wynik = {
        w.typ_zdarzenia: {
            "naduzycia": int(w.naduzycia),
            "suma_strat_pln": float(w.suma_strat),
            "l_pln": float(w.srednia_strata),
        }
        for w in df.itertuples()
    }
    brak = [t for t in TYPY if t not in wynik]
    if brak:
        raise ValueError(f"W [{od}, {do}) nie ma etykiet typów {brak}: L dla nich nie do policzenia.")
    return {t: wynik[t] for t in TYPY}


@dataclass(frozen=True)
class ParametryDecyzji:
    """Liczby, od których zależy decyzja: K, L w typach, koszt przeglądu, skuteczność i długość kolejki."""

    k_pln: float
    l_pln: dict[str, float]
    koszt_przegladu_pln: float
    skutecznosc: float
    kolejka_dziennie: int
    pojemnosc_dziennie: int
    zrodla: dict = field(default_factory=dict, compare=False)
    # Od 2026-12-09 (Robert Malinowski i Joanna Pietrzak, prowadzący): warunek kosztu tylko w raporcie, remis na
    # granicy kolejki rozstrzyga surowy wynik modelu, 5 miejsc dziennie na eksplorację.
    warunek_kosztu: bool = False
    remis: str = "wynik"
    eksploracja_dziennie: int = 0

    def __post_init__(self) -> None:
        if set(self.l_pln) != set(TYPY) or min(self.l_pln.values()) <= 0:
            raise ValueError(f"L musi być dodatnie dla każdego typu {TYPY}: {self.l_pln}")
        if self.k_pln <= 0 or self.koszt_przegladu_pln <= 0 or not 0 < self.skutecznosc <= 1:
            raise ValueError("K, koszt przeglądu i skuteczność muszą być dodatnie (skuteczność najwyżej 1).")
        if not 0 <= self.kolejka_dziennie <= self.pojemnosc_dziennie:
            raise ValueError("Kolejka dziennie nie może przekraczać pojemności przeglądów.")
        if not 0 <= self.kolejka_dziennie + self.eksploracja_dziennie <= self.pojemnosc_dziennie:
            raise ValueError("Kolejka z eksploracją nie może przekraczać pojemności przeglądów.")
        if self.remis not in REMISY:
            raise ValueError(f"Nieznany sposób rozstrzygania remisu {self.remis}; znane: {REMISY}")

    def opis(self) -> dict:
        return asdict(self)


def parametry_decyzji(
    con,
    okres_k: tuple[str, str] = OKRES_Q1_2026,
    okres_l: tuple[str, str] = OKRES_Q1_2026,
    rok_przegladow: int = ROK_PRZEGLADOW,
    etykiety_przed: str = PO_EKSPORCIE,
    zalozenia: dict | None = None,
) -> ParametryDecyzji:
    """Parametry z `zalozenia.yaml` i z danych (domyślnie jak w poleceniu: K i L z Q1 2026, przeglądy z 2025)."""
    zalozenia = wczytaj_zalozenia() if zalozenia is None else zalozenia
    przeglad = koszt_przegladu(con, zalozenia, rok_przegladow)
    k = koszt_uczciwej_blokady(con, zalozenia, *okres_k, etykiety_przed=etykiety_przed)
    straty = straty_typow(con, *okres_l, etykiety_przed=etykiety_przed)
    return ParametryDecyzji(
        k_pln=k["k_pln"],
        l_pln={t: s["l_pln"] for t, s in straty.items()},
        koszt_przegladu_pln=przeglad["koszt_przegladu_pln"],
        skutecznosc=wartosc(zalozenia, "analitycy", "skutecznosc_analityka"),
        kolejka_dziennie=int(wartosc(zalozenia, "decyzja", "kolejka_dziennie")),
        pojemnosc_dziennie=int(wartosc(zalozenia, "analitycy", "pojemnosc_przegladow_dziennie")),
        zrodla={"koszt_przegladu": przeglad, "k": k, "l": straty},
        warunek_kosztu=ustawienie(zalozenia, "decyzja", "warunek_kosztu", WARUNKI_KOSZTU) == "ogranicza_kolejke",
        remis=REMISY_Z_ZALOZEN[ustawienie(zalozenia, "decyzja", "remis_na_granicy", tuple(REMISY_Z_ZALOZEN))],
        eksploracja_dziennie=int(wartosc(zalozenia, "decyzja", "eksploracja_dziennie")),
    )
