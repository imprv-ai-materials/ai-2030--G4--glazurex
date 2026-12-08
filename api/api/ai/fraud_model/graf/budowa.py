"""Graf powiązań kont (NetworkX) przesuwany w czasie i cechy grafowe każdego zdarzenia ryzyka.

Graf jest dwudzielny: z jednej strony konta (konto e-sklepu albo członek Club bez konta, `zdarzenia.sql`), z drugiej
obiekty, których konta używają: urządzenia, karty, telefony, adresy i paczkomaty. Krawędź konto - obiekt istnieje,
dopóki ostatnie użycie mieści się w oknie: 30 dni przed zdarzeniem, a dla paczkomatu 7 dni (paczkomat obsługuje
setki niezwiązanych klientów, docs/c2_graf.md, sprawdzian G3).

Dla zdarzenia w chwili t graf zawiera dokładnie te krawędzie, których ostatnie użycie spełnia
t − okno ≤ czas użycia < t, oraz użycia samego zdarzenia (chwila t) i zdarzeń z tą samą chwilą, które w kolejności
(czas, id_zdarzenia) są przed nim. Późniejszych użyć graf nie zna, więc cechy nie zaglądają w przyszłość
(sprawdzian G1 porównuje to z grafem budowanym od zera dla każdego zdarzenia osobno).

Cechy zdarzenia (opis każdej: `katalog.yaml`):
- konta na urządzeniu i na karcie zdarzenia (stopień węzła obiektu, z kontem zdarzenia);
- komponent spójności konta zdarzenia: liczba węzłów i liczba kont;
- polecenia Club z okna (z poleceniem samego zdarzenia), których polecający i polecany leżą w tym komponencie;
- wiek najmłodszego konta komponentu w dniach (od założenia do dnia zdarzenia);
- sąsiedzi: inne konta, które w oknie użyły choć jednego obiektu konta zdarzenia, i ilu z nich ma etykietę nadużycia
  z `data_etykiety` wcześniejszą niż dzień zdarzenia.

Czas liczymy w sekundach od 1970-01-01 na czasie lokalnym (bez strefy), a dzień jako czas // 86 400.
"""

import heapq
from bisect import bisect_right
from collections import defaultdict
from dataclasses import dataclass

import networkx as nx
import numpy as np
import pandas as pd

DZIEN = 86_400
OKNO_DNI = 30
OKNO_PACZKOMATU_DNI = 7
BRAK_ETYKIETY = 1 << 40
RODZAJE_OBIEKTOW = ("urzadzenie", "karta", "telefon", "adres", "paczkomat")
CECHY = (
    "konta_urzadzenia_30d",
    "konta_karty_30d",
    "wezly_komponentu",
    "konta_komponentu",
    "polecenia_w_komponencie",
    "wiek_najmlodszego_konta_dni",
    "sasiedzi_30d",
    "sasiedzi_z_etykieta",
)


def sekundy(czas: pd.Series) -> np.ndarray:
    return pd.to_datetime(czas).to_numpy().astype("datetime64[s]").astype(np.int64)


def dni(daty: pd.Series) -> np.ndarray:
    return pd.to_datetime(daty).to_numpy().astype("datetime64[D]").astype(np.int64)


def rodzaj_wezla(nazwa: str) -> str:
    """Rodzaj węzła z przedrostka nazwy obiektu (`urzadzenie:D…`); konto nie ma przedrostka."""
    przedrostek = nazwa.split(":", 1)[0] if ":" in nazwa else ""
    return przedrostek if przedrostek in RODZAJE_OBIEKTOW else "konto"


@dataclass
class DaneGrafu:
    """Wejście grafu jako listy liczb (kody węzłów), posortowane tak, jak graf je czyta."""

    nazwy: list[str]  # nazwa węzła dla kodu
    rodzaje: list[str]  # rodzaj węzła dla kodu
    # użycia (krawędzie z chwilą), rosnąco po czasie; poz = miejsce zdarzenia albo −1
    u_czas: list[int]
    u_konto: list[int]
    u_obiekt: list[int]
    u_poz: list[int]
    # zdarzenia w kolejności przetwarzania (poz = 0, 1, …); urządzenie i karta: kod albo −1
    z_id: list[str]
    z_czas: list[int]
    z_konto: list[int]
    z_urzadzenie: list[int]
    z_karta: list[int]
    # polecenia: polecający -> (pozycje rosnąco, czasy, polecani)
    polecenia: dict[int, tuple[list[int], list[int], list[int]]]
    # dla kodu konta: dzień założenia i dzień pierwszej etykiety (BRAK_ETYKIETY, gdy brak)
    zalozenie: dict[int, int]
    etykieta: dict[int, int]


def przygotuj(zdarzenia: pd.DataFrame, uzycia: pd.DataFrame, polecenia: pd.DataFrame, konta: pd.DataFrame) -> DaneGrafu:
    """Zamienia wyniki zapytań `gr_*` na kody węzłów i listy w kolejności przetwarzania."""
    zdarzenia = zdarzenia.sort_values("poz").reset_index(drop=True)
    if not (zdarzenia["poz"].to_numpy() == np.arange(len(zdarzenia))).all():
        raise ValueError("Pozycje zdarzeń muszą być kolejnymi liczbami od 0.")
    urz = ("urzadzenie:" + zdarzenia["id_urzadzenia"]).where(zdarzenia["id_urzadzenia"].notna())
    karta = ("karta:" + zdarzenia["id_karty"]).where(zdarzenia["id_karty"].notna())
    wszystkie = pd.concat(
        [
            uzycia["konto"],
            uzycia["obiekt"],
            zdarzenia["konto"],
            urz,
            karta,
            polecenia["polecajacy"],
            polecenia["polecany"],
            konta["konto"],
        ]
    ).dropna()
    indeks = pd.Index(pd.unique(wszystkie))

    def kody(s: pd.Series) -> np.ndarray:
        wynik = indeks.get_indexer(s.fillna("\0brak"))
        return np.where(s.isna().to_numpy(), -1, wynik)

    uzycia = uzycia.assign(_czas=sekundy(uzycia["czas"])).sort_values("_czas", kind="stable")
    pol = polecenia.assign(_poz=polecenia["poz"].astype(int)).sort_values("_poz")
    pol_kody = (kody(pol["polecajacy"]), kody(pol["polecany"]), sekundy(pol["czas"]), pol["_poz"].to_numpy())
    slownik_polecen: dict[int, tuple[list[int], list[int], list[int]]] = defaultdict(lambda: ([], [], []))
    for polecajacy, polecany, czas, poz in zip(*(a.tolist() for a in pol_kody)):
        lista = slownik_polecen[polecajacy]
        lista[0].append(poz)
        lista[1].append(czas)
        lista[2].append(polecany)
    k = kody(konta["konto"])
    zalozenie = dict(zip(k.tolist(), dni(konta["zalozenie"]).tolist()))
    maska = konta["pierwsza_etykieta"].notna().to_numpy()
    etykieta = dict(zip(k[maska].tolist(), dni(konta.loc[maska, "pierwsza_etykieta"]).tolist()))
    nazwy = indeks.tolist()
    return DaneGrafu(
        nazwy=nazwy,
        rodzaje=[rodzaj_wezla(n) for n in nazwy],
        u_czas=uzycia["_czas"].tolist(),
        u_konto=kody(uzycia["konto"]).tolist(),
        u_obiekt=kody(uzycia["obiekt"]).tolist(),
        u_poz=uzycia["poz"].fillna(-1).astype(int).tolist(),
        z_id=zdarzenia["id_zdarzenia"].tolist(),
        z_czas=sekundy(zdarzenia["czas"]).tolist(),
        z_konto=kody(zdarzenia["konto"]).tolist(),
        z_urzadzenie=kody(urz).tolist(),
        z_karta=kody(karta).tolist(),
        polecenia=dict(slownik_polecen),
        zalozenie=zalozenie,
        etykieta=etykieta,
    )


class GrafPowiazan:
    """Graf konto - obiekt z krawędziami, które wygasają po oknie od ostatniego użycia."""

    def __init__(self, rodzaje: list[str], okno_dni: int = OKNO_DNI, okno_paczkomatu_dni: int = OKNO_PACZKOMATU_DNI):
        self.g = nx.Graph()
        self.rodzaje = rodzaje
        self.okno = okno_dni * DZIEN
        self.okno_paczkomatu = okno_paczkomatu_dni * DZIEN
        self.ostatnie: dict[tuple[int, int], int] = {}
        self.kolejka: list[tuple[int, int, int, int]] = []

    def dodaj(self, czas: int, konto: int, obiekt: int) -> None:
        klucz = (konto, obiekt)
        poprzednie = self.ostatnie.get(klucz)
        if poprzednie is not None and poprzednie >= czas:
            return
        self.ostatnie[klucz] = czas
        self.g.add_edge(konto, obiekt)
        okno = self.okno_paczkomatu if self.rodzaje[obiekt] == "paczkomat" else self.okno
        heapq.heappush(self.kolejka, (czas + okno, konto, obiekt, czas))

    def wygas(self, teraz: int) -> None:
        """Usuwa krawędzie, których ostatnie użycie jest starsze niż okno przed chwilą `teraz`."""
        while self.kolejka and self.kolejka[0][0] < teraz:
            _, konto, obiekt, czas = heapq.heappop(self.kolejka)
            if self.ostatnie.get((konto, obiekt)) != czas:
                continue  # krawędź użyta później; jej nowszy wpis czeka w kolejce
            del self.ostatnie[(konto, obiekt)]
            self.g.remove_edge(konto, obiekt)
            for wezel in (konto, obiekt):
                if self.g.degree(wezel) == 0:
                    self.g.remove_node(wezel)


def cechy_wezla(
    g: nx.Graph,
    d: DaneGrafu,
    konto: int,
    urzadzenie: int,
    karta: int,
    czas: int,
    poz: int,
    okno: int,
) -> tuple:
    """Cechy zdarzenia z grafu w jego chwili (kolejność jak `CECHY`)."""
    dzien = czas // DZIEN
    komponent = nx.node_connected_component(g, konto) if konto in g else {konto}
    konta = [n for n in komponent if d.rodzaje[n] == "konto"]
    wiek = min(dzien - d.zalozenie[n] for n in konta)
    polecenia = 0
    for n in konta:
        lista = d.polecenia.get(n)
        if not lista:
            continue
        pozycje, czasy, polecani = lista
        for j in range(bisect_right(pozycje, poz) - 1, -1, -1):
            if czasy[j] < czas - okno:
                break
            polecenia += polecani[j] in komponent
    sasiedzi: set[int] = set()
    if konto in g:
        for obiekt in g.adj[konto]:
            sasiedzi.update(g.adj[obiekt])
        sasiedzi.discard(konto)
    z_etykieta = sum(1 for n in sasiedzi if d.etykieta.get(n, BRAK_ETYKIETY) < dzien)
    konta_urzadzenia = (g.degree(urzadzenie) if urzadzenie in g else 0) if urzadzenie >= 0 else None
    konta_karty = (g.degree(karta) if karta in g else 0) if karta >= 0 else None
    return (
        konta_urzadzenia,
        konta_karty,
        len(komponent),
        len(konta),
        polecenia,
        wiek,
        len(sasiedzi),
        z_etykieta,
    )


def policz_cechy(
    d: DaneGrafu,
    okno_dni: int = OKNO_DNI,
    okno_paczkomatu_dni: int = OKNO_PACZKOMATU_DNI,
    co_ile_raport: int = 0,
) -> pd.DataFrame:
    """Przechodzi zdarzenia w kolejności (czas, id_zdarzenia) i liczy cechy każdego z grafu w jego chwili."""
    graf = GrafPowiazan(d.rodzaje, okno_dni, okno_paczkomatu_dni)
    wlasne: dict[int, list[int]] = defaultdict(list)
    for i, poz in enumerate(d.u_poz):
        if poz >= 0:
            wlasne[poz].append(i)
    wynik = []
    i, n_uzyc = 0, len(d.u_czas)
    for poz, czas in enumerate(d.z_czas):
        while i < n_uzyc and d.u_czas[i] < czas:
            graf.dodaj(d.u_czas[i], d.u_konto[i], d.u_obiekt[i])
            i += 1
        for j in wlasne.get(poz, ()):
            graf.dodaj(d.u_czas[j], d.u_konto[j], d.u_obiekt[j])
        graf.wygas(czas)
        wynik.append(cechy_wezla(graf.g, d, d.z_konto[poz], d.z_urzadzenie[poz], d.z_karta[poz], czas, poz, graf.okno))
        if co_ile_raport and (poz + 1) % co_ile_raport == 0:
            print(f"{poz + 1} z {len(d.z_czas)} zdarzeń, krawędzi w grafie: {graf.g.number_of_edges()}", flush=True)
    df = pd.DataFrame(wynik, columns=list(CECHY))
    for k in ("konta_urzadzenia_30d", "konta_karty_30d"):
        df[k] = df[k].astype("Int64")
    df.insert(0, "konto", [d.nazwy[k] for k in d.z_konto])
    df.insert(0, "id_zdarzenia", d.z_id)
    return df
