"""Nadużycia v2, hybryda (katalog `v2_hybryda`): blokady RULES-22 tylko z R05 i R14, kolejka z Isolation Forest.

Wersja niczego nie uczy. Bierze dwa gotowe elementy:
- blokady: zdarzenia, w których trafiła reguła R05 (co najmniej 3 odmowy autoryzacji z urządzenia w 60 min) albo
  R14 (karta, e-mail lub urządzenie na czarnej liście), tak jak dziś zapisała je bramka
  (`ryzyko_zdarzenia.reguly_trafione`);
  pozostałe reguły blokujące (R01, R03) i wszystkie reguły kolejkowe nie działają;
- kolejka: priorytet zapisanego modelu Nadużycia v2, Isolation Forest (`versions/v2_if`, percentyl wyniku anomalii
  wśród zdarzeń uczących tego samego typu).
Ocena w `evals/porownanie.py` bierze wszystkie blokady i do tego zdarzenia o najwyższym priorytecie, aż razem będzie
ich 100 dziennie (blokada zajmuje jedno ze 100 miejsc, jak przy RULES-22). O tym, które blokady zostawić, zdecydujemy
na pieniądzach w kolejnej wersji; tu zostają takie, jak dziś.

Wersja potrzebuje zapisanych artefaktów `v2_if` (`python -m api.ai.fraud_model.versions.v2_if.model`).
"""

import pandas as pd

from api.ai.fraud_model.anomalie_typow import priorytety_wersji
from api.ai.fraud_model.cechy.zapis import wczytaj_cechy
from api.ai.fraud_model.versions.v2_if import model as v2_if

NAZWA = "Nadużycia v2, hybryda"
OPIS = (
    "Blokady tylko z reguł R05 i R14 (jak zapisała je bramka), kolejka do 100 zdarzeń dziennie według priorytetu "
    "Nadużyć v2, Isolation Forest (v2_if); pozostałe reguły RULES-22 nie działają; nic nie jest uczone od nowa."
)
REGULY_BLOKUJACE = ("R05", "R14")

LOKALNY = "timezone('Europe/Warsaw', r.data_czas_utc AT TIME ZONE 'UTC')"


def blokady(con, od: str, do: str) -> pd.Series:
    """Czy w zdarzeniu z czasem lokalnym w [od, do) trafiła któraś z `REGULY_BLOKUJACE` (indeks `id_zdarzenia`)."""
    trafiona = " OR ".join(
        f"list_contains(string_split(coalesce(r.reguly_trafione, ''), ';'), '{kod}')" for kod in REGULY_BLOKUJACE
    )
    df = con.execute(
        f"""
        SELECT r.id_zdarzenia, ({trafiona}) AS blokada
        FROM ryzyko_zdarzenia r
        WHERE {LOKALNY} >= $od::TIMESTAMP AND {LOKALNY} < $do::TIMESTAMP
        """,
        {"od": od, "do": do},
    ).df()
    return df.set_index("id_zdarzenia")["blokada"].astype(bool)


def priorytety(con, od: str, do: str) -> pd.DataFrame:
    """Priorytet z `v2_if` i blokada z R05 albo R14 dla każdego zdarzenia z czasem lokalnym w [od, do)."""
    wynik = priorytety_wersji(v2_if.Model.wczytaj(), wczytaj_cechy(con, od, do))
    blok = blokady(con, od, do)
    if set(blok.index) != set(wynik["id_zdarzenia"]):
        raise ValueError("Zdarzenia z ryzyko_zdarzenia i z cechy_zdarzen nie zgadzają się: przelicz cechy_zdarzen.")
    wynik["blokada"] = wynik["id_zdarzenia"].map(blok).to_numpy()
    return wynik
