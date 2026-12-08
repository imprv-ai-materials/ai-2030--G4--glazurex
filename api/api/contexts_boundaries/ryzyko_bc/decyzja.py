"""Decyzja o zdarzeniu ryzyka (Nadużycia v4): blokada, kolejka do analityka albo przepuść.

Wejście: dla każdego zdarzenia typ (`zamowienie`, `zwrot`, `punkty`), dzień i czas lokalny oraz p, czyli
prawdopodobieństwo nadużycia z aktywnej wersji modelu (`ai/fraud_model/current.yaml`; tylko wersja ze znacznikiem
`PRAWDOPODOBIENSTWO`, kontrakt `ai/fraud_model/base.py`). Parametry: `parametry.ParametryDecyzji`.

Reguła (polecenie Nadużyć v4):
1. **Blokada**, gdy p > K / (L + K), gdzie L to strata z przeoczonego nadużycia w typie zdarzenia, a K koszt
   zablokowania uczciwego zdarzenia. Na tym progu oczekiwana strata z przepuszczenia (p × L) równa się oczekiwanemu
   kosztowi blokady ((1 − p) × K). Blokada nie zajmuje miejsca w kolejce.
2. **Kolejka**: z niezablokowanych zdarzeń dnia (czas lokalny) najwyżej `kolejka_dziennie` (95) o najwyższym p × L,
   o ile p × L × skuteczność analityka (0,92) > koszt jednego przeglądu. Remis rozstrzyga wcześniejszy czas zdarzenia,
   potem `id_zdarzenia`, więc decyzja jest powtarzalna.
3. **Przepuść**: wszystko inne.

Kolejka „z najwyższym p × L w dniu” to ocena po fakcie, tak jak top 100 dziennie w `evals/porownanie.py`: na żywo
dzień się jeszcze nie skończył. Do porównania ta sama funkcja układa kolejkę według samego p (`porzadek="p"`) i może
pominąć warunek kosztu (`warunek_kosztu=False`).
"""

import numpy as np
import pandas as pd

from api.contexts_boundaries.ryzyko_bc.parametry import LOKALNY, TYPY, ParametryDecyzji

DECYZJE = ("blokada", "kolejka", "przepusc")
PORZADKI = ("p_razy_l", "p")
KOLUMNY_WEJSCIA = ("id_zdarzenia", "typ_zdarzenia", "dzien", "czas_lokalny", "p")


def progi_blokady(par: ParametryDecyzji) -> dict[str, float]:
    """K / (L + K) dla każdego typu zdarzenia: blokada, gdy p jest od progu większe."""
    return {t: par.k_pln / (par.l_pln[t] + par.k_pln) for t in TYPY}


def progi_kolejki(par: ParametryDecyzji) -> dict[str, float]:
    """Najmniejsze p, przy którym przegląd się opłaca: p × L × skuteczność > koszt przeglądu ⇔ p > koszt / (L × s)."""
    return {t: par.koszt_przegladu_pln / (par.l_pln[t] * par.skutecznosc) for t in TYPY}


def decyduj_jedno(p: float, typ: str, par: ParametryDecyzji, kolejka_pelna: bool = False) -> str:
    """Decyzja o jednym zdarzeniu na żywo (POST /score): te same progi co `decyduj`, ale bez rankingu dnia.

    Na żywo dzień się jeszcze nie skończył, więc kolejka przyjmuje zdarzenia w kolejności przyjścia, dopóki ma miejsce
    (`kolejka_pelna` liczy `ocena.py` licznikiem dnia w Redis). W Q1 2026 warunek kosztu przepuszczał do kolejki
    średnio 15,6 zdarzenia dziennie, więc limit 95 nie działał i obie wersje kolejki dają to samo (docs/c2_decyzja.md).
    """
    if typ not in TYPY:
        raise ValueError(f"Nieznany typ zdarzenia {typ}")
    if not 0 <= p <= 1:
        raise ValueError("p musi być prawdopodobieństwem z przedziału [0, 1].")
    if p > progi_blokady(par)[typ]:
        return "blokada"
    if p * par.l_pln[typ] * par.skutecznosc > par.koszt_przegladu_pln and not kolejka_pelna:
        return "kolejka"
    return "przepusc"


def decyduj(
    zdarzenia: pd.DataFrame,
    par: ParametryDecyzji,
    porzadek: str = "p_razy_l",
    warunek_kosztu: bool = True,
) -> pd.DataFrame:
    """Kopia `zdarzenia` z kolumnami `p_razy_l`, `prog_blokady`, `oplaca_sie_przeglad` i `decyzja`."""
    brak = [k for k in KOLUMNY_WEJSCIA if k not in zdarzenia.columns]
    if brak:
        raise ValueError(f"Brak kolumn {brak}")
    if porzadek not in PORZADKI:
        raise ValueError(f"Nieznany porządek kolejki {porzadek}; znane: {PORZADKI}")
    nieznane = sorted(set(zdarzenia["typ_zdarzenia"]) - set(TYPY))
    if nieznane:
        raise ValueError(f"Nieznane typy zdarzeń: {nieznane}")
    p = zdarzenia["p"].to_numpy(dtype=float)
    if np.isnan(p).any() or (p < 0).any() or (p > 1).any():
        raise ValueError("p musi być prawdopodobieństwem z przedziału [0, 1] dla każdego zdarzenia.")
    if zdarzenia["id_zdarzenia"].duplicated().any():
        raise ValueError("Każde zdarzenie może wystąpić tylko raz.")

    df = zdarzenia.copy()
    l_typu = df["typ_zdarzenia"].map(par.l_pln).astype(float)
    df["p_razy_l"] = df["p"] * l_typu
    df["prog_blokady"] = df["typ_zdarzenia"].map(progi_blokady(par)).astype(float)
    df["oplaca_sie_przeglad"] = df["p_razy_l"] * par.skutecznosc > par.koszt_przegladu_pln
    blokada = df["p"] > df["prog_blokady"]
    kandydat = ~blokada & (df["oplaca_sie_przeglad"] if warunek_kosztu else True)

    klucz = "p_razy_l" if porzadek == "p_razy_l" else "p"
    kandydaci = df[kandydat].sort_values(
        ["dzien", klucz, "czas_lokalny", "id_zdarzenia"], ascending=[True, False, True, True], kind="stable"
    )
    miejsce = kandydaci.groupby("dzien").cumcount()
    w_kolejce = kandydaci.index[miejsce < par.kolejka_dziennie]

    df["decyzja"] = "przepusc"
    df.loc[w_kolejce, "decyzja"] = "kolejka"
    df.loc[blokada, "decyzja"] = "blokada"
    return df


def zdarzenia_okresu(con, od: str, do: str) -> pd.DataFrame:
    """Typ, dzień i czas lokalny każdego zdarzenia z czasem lokalnym w [od, do) (`ryzyko_zdarzenia`)."""
    return con.execute(
        f"""
        SELECT r.id_zdarzenia, r.typ_zdarzenia, {LOKALNY}::DATE AS dzien, {LOKALNY} AS czas_lokalny
        FROM ryzyko_zdarzenia r
        WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
        ORDER BY r.id_zdarzenia
        """,
        {"od": od, "do": do},
    ).df()


def z_prawdopodobienstwem(zdarzenia: pd.DataFrame, priorytety: pd.DataFrame) -> pd.DataFrame:
    """Dołącza p (`priorytet` wersji z kontraktu) do zdarzeń; każde zdarzenie musi mieć dokładnie jedno p."""
    df = zdarzenia.merge(
        priorytety[["id_zdarzenia", "priorytet"]].rename(columns={"priorytet": "p"}), on="id_zdarzenia", how="left"
    )
    if len(df) != len(zdarzenia) or df["p"].isna().any():
        raise ValueError("Wersja modelu musi dać p każdemu zdarzeniu okresu.")
    return df


def decyzje_okresu(con, od: str, do: str, par: ParametryDecyzji, wersja: str | None = None, **opcje) -> pd.DataFrame:
    """Decyzje dla zdarzeń z [od, do) z p aktywnej wersji modelu (albo wersji `wersja`)."""
    from api.ai.fraud_model.aktywny import BrakAktywnegoModelu, daje_prawdopodobienstwo, modul_wersji

    modul = modul_wersji(wersja)
    if not daje_prawdopodobienstwo(modul):
        raise BrakAktywnegoModelu(
            f"{modul.NAZWA}: priorytet nie jest prawdopodobieństwem, progi K / (L + K) nie działają."
        )
    zdarzenia = z_prawdopodobienstwem(zdarzenia_okresu(con, od, do), modul.priorytety(con, od, do))
    return decyduj(zdarzenia, par, **opcje)
