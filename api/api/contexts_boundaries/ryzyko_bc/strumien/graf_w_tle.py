"""Graf powiązań kont w tle: co 15 minut czasu zdarzeń migawka cech grafu w Redis dla konsumenta.

Uruchomienie z katalogu głównego (Redpanda i Redis: `poetry run pypyr start_strumien`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.graf_w_tle --poczatek "2026-01-01"

Graf jest ten sam co w `ai/fraud_model/graf/budowa.py`: konto - obiekt (urządzenie, karta, telefon, adres, paczkomat),
krawędź żyje 30 dni od ostatniego użycia (paczkomat 7 dni). Proces:
1. rozruch z glazurex.duckdb (tabele `gr_*`): użycia z 30 dni przed początkiem strumienia, polecenia z tego okna,
   pierwsza etykieta każdego konta sprzed początku i dzień założenia każdego konta (kartoteka);
2. czyta temat `ryzyko.strumien` (własna grupa konsumentów) i zmienia graf po każdej wiadomości `uzycie`, `etykieta`
   i `zdarzenie` z poleceniem;
3. gdy wiadomość zaczyna nowy 15-minutowy przedział s, liczy migawkę na chwilę s z krawędzi sprzed s: przelicza tylko
   komponenty, w których coś się zmieniło (nowa albo wygasła krawędź, polecenie, etykieta, która od dziś się liczy),
   czeka, aż konsument policzy wszystkie zdarzenia sprzed s (`ryzyko:konsument:gotowy_do`), i zapisuje w Redis tylko
   zmienione wartości oraz `ryzyko:graf:migawka` = s.

Migawka w Redis (`ryzyko:graf:konta`, `ryzyko:graf:obiekty`):
- konto -> „węzły,konta,polecenia,najpóźniejsze założenie (dzień),sąsiedzi,sąsiedzi z etykietą”; wiek najmłodszego
  konta liczy konsument z dnia zdarzenia, a etykieta liczy się od dnia po `data_etykiety` (jak w budowa.py);
- urządzenie albo karta -> konta, które go użyły w oknie (konsument dopisuje konto zdarzenia).
"""

import argparse
import heapq
import json
import time
from collections import defaultdict

import networkx as nx
import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.adapters.strumien import kafka
from api.adapters.strumien import redis_cechy as magazyn
from api.ai.fraud_model.graf.budowa import (
    BRAK_ETYKIETY,
    DZIEN,
    OKNO_DNI,
    OKNO_PACZKOMATU_DNI,
    dni,
    rodzaj_wezla,
    sekundy,
)
from api.contexts_boundaries.ryzyko_bc.strumien.konsument import GOTOWY_DO, GRAF_KONTA, GRAF_MIGAWKA, GRAF_OBIEKTY
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import (
    OD_Q1,
    TEMAT,
    US,
    ZAPYTANIE_UZYC,
    przygotuj_tabele_grafu,
    slot,
)

GRUPA = "ryzyko-graf"
GOTOWY = "ryzyko:graf:gotowy"
STATYSTYKI = "ryzyko:graf:statystyki"
OBIEKTY_Z_KONTAMI = ("urzadzenie", "karta")


class GrafWTle:
    """Graf konto - obiekt zmieniany przyrostowo i migawka cech tylko dla komponentów, które się zmieniły."""

    def __init__(
        self, zalozenie: dict[str, int], okno_dni: int = OKNO_DNI, okno_paczkomatu_dni: int = OKNO_PACZKOMATU_DNI
    ):
        self.g = nx.Graph()
        self.zalozenie = zalozenie  # konto -> dzień założenia (gr_konta)
        self.okno = okno_dni * DZIEN
        self.okno_paczkomatu = okno_paczkomatu_dni * DZIEN
        self.ostatnie: dict[tuple[str, str], int] = {}
        self.kolejka: list[tuple[int, str, str, int]] = []
        self.polecenia: dict[str, list[tuple[int, str]]] = defaultdict(list)
        self.kolejka_polecen: list[tuple[int, str]] = []
        self.etykiety: dict[str, int] = {}  # konto -> dzień pierwszej znanej etykiety
        self.oczekujace: list[tuple[int, str]] = []  # etykiety, które zaczną się liczyć od następnego dnia
        self.brudne: set[str] = set()
        self.zapisane_konta: dict[str, str] = {}
        self.zapisane_obiekty: dict[str, str] = {}

    # zmiany grafu (czas w sekundach czasu lokalnego, jak w budowa.py)

    def uzycie(self, czas: int, konto: str, obiekt: str) -> None:
        klucz = (konto, obiekt)
        poprzednie = self.ostatnie.get(klucz)
        if poprzednie is not None and poprzednie >= czas:
            return
        self.ostatnie[klucz] = czas
        if poprzednie is None:
            self.g.add_edge(konto, obiekt)
            self.brudne.update(klucz)
        okno = self.okno_paczkomatu if rodzaj_wezla(obiekt) == "paczkomat" else self.okno
        heapq.heappush(self.kolejka, (czas + okno, konto, obiekt, czas))

    def polecenie(self, czas: int, polecajacy: str, polecany: str | None) -> None:
        if polecany is None:
            return
        self.polecenia[polecajacy].append((czas, polecany))
        heapq.heappush(self.kolejka_polecen, (czas + self.okno, polecajacy))
        self.brudne.update((polecajacy, polecany))

    def etykieta(self, dzien: int, konto: str) -> None:
        if dzien < self.etykiety.get(konto, BRAK_ETYKIETY):
            self.etykiety[konto] = dzien
            heapq.heappush(self.oczekujace, (dzien, konto))

    def wygas(self, teraz: int) -> None:
        while self.kolejka and self.kolejka[0][0] < teraz:
            _, konto, obiekt, czas = heapq.heappop(self.kolejka)
            if self.ostatnie.get((konto, obiekt)) != czas:
                continue
            del self.ostatnie[(konto, obiekt)]
            self.g.remove_edge(konto, obiekt)
            self.brudne.update((konto, obiekt))
            for wezel in (konto, obiekt):
                if self.g.degree(wezel) == 0:
                    self.g.remove_node(wezel)

    # migawka

    def migawka(self, s: int) -> tuple[dict[str, str], dict[str, str], set[str], set[str]]:
        """Cechy na chwilę s (sekundy) z krawędzi sprzed s; zwraca tylko zmiany względem poprzedniej migawki."""
        self.wygas(s)
        while self.kolejka_polecen and self.kolejka_polecen[0][0] < s:
            self.brudne.add(heapq.heappop(self.kolejka_polecen)[1])
        dzien = s // DZIEN
        while self.oczekujace and self.oczekujace[0][0] < dzien:
            self.brudne.add(heapq.heappop(self.oczekujace)[1])

        konta_zm: dict[str, str] = {}
        obiekty_zm: dict[str, str] = {}
        usuniete_konta: set[str] = set()
        usuniete_obiekty: set[str] = set()
        odwiedzone: set[str] = set()
        for n in self.brudne:
            if n not in self.g:
                if self.zapisane_konta.pop(n, None) is not None:
                    usuniete_konta.add(n)
                if self.zapisane_obiekty.pop(n, None) is not None:
                    usuniete_obiekty.add(n)
                continue
            if n in odwiedzone:
                continue
            komponent = nx.node_connected_component(self.g, n)
            odwiedzone |= komponent
            self._komponent(komponent, s, dzien, konta_zm, obiekty_zm)
        self.brudne = set()
        return konta_zm, obiekty_zm, usuniete_konta, usuniete_obiekty

    def _komponent(self, komponent: set[str], s: int, dzien: int, konta_zm: dict, obiekty_zm: dict) -> None:
        konta = [x for x in komponent if rodzaj_wezla(x) == "konto"]
        najpozniej = max(self.zalozenie.get(x, dzien) for x in konta)
        polecenia = 0
        for a in konta:
            lista = self.polecenia.get(a)
            if not lista:
                continue
            lista[:] = [(czas, b) for czas, b in lista if czas >= s - self.okno]
            polecenia += sum(1 for czas, b in lista if czas < s and b in komponent)
        for a in konta:
            sasiedzi: set[str] = set()
            for obiekt in self.g.adj[a]:
                sasiedzi.update(self.g.adj[obiekt])
            sasiedzi.discard(a)
            z_etykieta = sum(1 for x in sasiedzi if self.etykiety.get(x, BRAK_ETYKIETY) < dzien)
            wartosc = f"{len(komponent)},{len(konta)},{polecenia},{najpozniej},{len(sasiedzi)},{z_etykieta}"
            if self.zapisane_konta.get(a) != wartosc:
                konta_zm[a] = self.zapisane_konta[a] = wartosc
        for o in komponent:
            if rodzaj_wezla(o) in OBIEKTY_Z_KONTAMI:
                wartosc = ",".join(sorted(self.g.adj[o]))
                if self.zapisane_obiekty.get(o) != wartosc:
                    obiekty_zm[o] = self.zapisane_obiekty[o] = wartosc

    # wiadomości strumienia

    def obsluz(self, w: dict) -> None:
        rodzaj = w["wiadomosc"]
        if rodzaj == "uzycie":
            self.uzycie(w["czas"] // US, w["konto"], w["obiekt"])
        elif rodzaj == "etykieta":
            self.etykieta(w["czas"] // US // DZIEN, w["konto"])
        elif rodzaj == "zdarzenie" and w.get("polecany_grafu") and w.get("konto_grafu"):
            self.polecenie(w["czas"] // US, w["konto_grafu"], w["polecany_grafu"])


def rozruch_grafu(con, poczatek: str = OD_Q1) -> GrafWTle:
    """Graf na początek strumienia: użycia i polecenia z 30 dni przed nim, etykiety sprzed niego, kartoteka kont."""
    przygotuj_tabele_grafu(con)
    konta = con.execute("SELECT konto, zalozenie FROM gr_konta").df()
    graf = GrafWTle(dict(zip(konta["konto"], dni(konta["zalozenie"]).tolist())))
    od = str(pd.Timestamp(poczatek) - pd.Timedelta(days=OKNO_DNI))
    uzycia = con.execute(ZAPYTANIE_UZYC + " ORDER BY czas", {"od": od, "do": poczatek}).df()
    for czas, konto, obiekt in zip(sekundy(uzycia["czas"]).tolist(), uzycia["konto"], uzycia["obiekt"]):
        graf.uzycie(czas, konto, obiekt)
    polecenia = con.execute(
        "SELECT czas, polecajacy, polecany FROM gr_polecenia WHERE czas >= $od::TIMESTAMP AND czas < $do::TIMESTAMP "
        "ORDER BY czas",
        {"od": od, "do": poczatek},
    ).df()
    for czas, a, b in zip(sekundy(polecenia["czas"]).tolist(), polecenia["polecajacy"], polecenia["polecany"]):
        graf.polecenie(czas, a, None if pd.isna(b) else b)
    etykiety = con.execute(
        "SELECT g.konto, min(e.data_etykiety) AS dzien FROM ryzyko_etykiety e JOIN gr_zdarzenia g USING (id_zdarzenia) "
        "WHERE e.data_etykiety < $do::TIMESTAMP::DATE AND g.konto IS NOT NULL GROUP BY 1",
        {"do": poczatek},
    ).df()
    graf.etykiety = dict(zip(etykiety["konto"], dni(etykiety["dzien"]).tolist()))
    return graf


def zapisz_migawke(r, zmiany: tuple, s_us: int) -> None:
    """Zmiany migawki i jej chwila w jednej transakcji Redis."""
    konta_zm, obiekty_zm, usuniete_konta, usuniete_obiekty = zmiany
    p = r.pipeline(transaction=True)
    if konta_zm:
        p.hset(GRAF_KONTA, mapping=konta_zm)
    if usuniete_konta:
        p.hdel(GRAF_KONTA, *usuniete_konta)
    if obiekty_zm:
        p.hset(GRAF_OBIEKTY, mapping=obiekty_zm)
    if usuniete_obiekty:
        p.hdel(GRAF_OBIEKTY, *usuniete_obiekty)
    p.set(GRAF_MIGAWKA, s_us)
    p.execute()


def uruchom(r, wiadomosci, graf: GrafWTle, limit_czekania_s: float = 600) -> dict:
    """Pętla grafu w tle: migawka na początek każdego przedziału, w którym jest jakaś wiadomość."""
    statystyki = {"wiadomosci": 0, "migawki": 0, "zapisy_kont": 0, "liczenie_s": 0.0, "czekanie_na_konsumenta_s": 0.0}
    ostatnia = None
    for w in wiadomosci:
        if w["wiadomosc"] == "koniec":
            break
        s = slot(w["czas"])
        if ostatnia is None or s > ostatnia:
            start = time.monotonic()
            zmiany = graf.migawka(s // US)
            statystyki["liczenie_s"] += time.monotonic() - start
            start = time.monotonic()
            while int(r.get(GOTOWY_DO) or -1) < s:
                if time.monotonic() - start > limit_czekania_s:
                    raise TimeoutError(f"Konsument nie doszedł do {s} po {limit_czekania_s} s.")
                time.sleep(0.001)
            statystyki["czekanie_na_konsumenta_s"] += time.monotonic() - start
            zapisz_migawke(r, zmiany, s)
            statystyki["migawki"] += 1
            statystyki["zapisy_kont"] += len(zmiany[0])
            ostatnia = s
        graf.obsluz(w)
        statystyki["wiadomosci"] += 1
    statystyki["wezly"] = graf.g.number_of_nodes()
    statystyki["krawedzie"] = graf.g.number_of_edges()
    r.set(STATYSTYKI, json.dumps(statystyki))
    return statystyki


def main() -> None:
    parser = argparse.ArgumentParser(description="Graf powiązań kont w tle: migawka cech co 15 minut w Redis.")
    parser.add_argument("--poczatek", default=OD_Q1, help="początek strumienia (czas lokalny)")
    parser.add_argument("--limit-ciszy", type=float, default=None, help="kończy po tylu sekundach bez wiadomości")
    parser.add_argument("--grupa", default=GRUPA, help="grupa konsumentów Kafki (nowa grupa czyta temat od początku)")
    argumenty = parser.parse_args()
    r = magazyn.polacz()
    start = time.monotonic()
    con = polacz()
    try:
        graf = rozruch_grafu(con, argumenty.poczatek)
    finally:
        con.close()
    print(
        f"graf: rozruch {graf.g.number_of_nodes()} węzłów, {graf.g.number_of_edges()} krawędzi, "
        f"{time.monotonic() - start:.0f} s",
        flush=True,
    )
    r.set(GOTOWY, 1)
    statystyki = uruchom(
        r, kafka.czytaj(kafka.konsument(argumenty.grupa), TEMAT, limit_ciszy_s=argumenty.limit_ciszy), graf
    )
    print(f"graf: koniec, {statystyki}", flush=True)


if __name__ == "__main__":
    main()
