"""Sprawdziany grafu powiązań i największe komponenty Q1 2026 (raport docs/c2_graf.md).

Uruchomienie z katalogu głównego repozytorium, gdy jest tabela `cechy_grafu`
(`PYTHONPATH=api poetry run python -m api.ai.fraud_model.graf.zapis`):

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.evals.c2_graf

Skrypt czyta bazę tylko do odczytu, zapisuje wyniki do `wyniki_c2_graf.json`, tabele do `tabele_c2_graf.md` i rysuje
`docs/img/c2_graf_komponenty.svg`.

Komponenty Q1 2026 to składowe spójności jednego grafu ze wszystkich użyć z 2026-01-01 – 2026-03-31 (czas lokalny),
bez krawędzi do paczkomatów. To obraz całego kwartału naraz, a nie cecha zdarzenia: cechy zdarzeń widzą 30 dni przed
zdarzeniem i paczkomat z ostatnich 7 dni (`graf/budowa.py`), a kwartał nie ma jednej „chwili”, od której liczyć
7 dni. Nadużycia komponentu to zdarzenia jego kont z Q1 2026 z etykietą z eksportu (etykiety Q1 2026 są kompletne,
docs/c2_dojrzalosc.md). Q1 2026 jest okresem testowym Nadużyć: tabele komponentów to opis na prośbę zespołu, nie
podstawa do strojenia następnej wersji.

Sprawdziany zapisane 2026-12-08 przed pierwszym uruchomieniem tego skryptu. Wcześniej oglądałem tylko opis rozkładu
cech na pierwszych 100 tys. zdarzeniach (styczeń-luty 2024) i liczności z zapytań rozpoznawczych (np. jeden paczkomat
obsłużył 4 413 kont w całym okresie), więc próg G3 ustaliłem, znając tę liczbę.
G0. Konto grafu nie pochodzi z przyszłości: żadna operacja punktowa nie jest przypisana do konta e-sklepu założonego
    po dniu operacji, a każde konto zdarzenia ma węzeł w `gr_konta`. Obala: choć jeden taki przypadek.
G1. Graf przesuwany w czasie liczy to samo co graf zbudowany od zera z samych użyć sprzed zdarzenia. Sprawdzian: dla
    600 zdarzeń (300 losowych, ziarno 0; 100 z największym komponentem; 100 z sąsiadem z etykietą; 100 z poleceniem
    w komponencie, jeśli tyle jest) budujemy nowy graf NetworkX tylko z użyć z t − okno ≤ czas < t (paczkomat 7 dni,
    reszta 30) i użyć samego zdarzenia oraz zdarzeń z tą samą chwilą przed nim, i liczymy osiem cech osobnym kodem.
    Obala: choć jedna różnica w którejkolwiek cesze.
G3. Krawędzie do paczkomatów bez ograniczenia sklejają niezwiązane konta. Sprawdzian: graf Q1 2026 z krawędziami do
    paczkomatów z całego kwartału wobec grafu bez nich. Obala: największy komponent z paczkomatami ma mniej niż 5 razy
    więcej kont niż największy bez nich.
G4. Cechy grafu niosą sygnał nadużyć poza okresem testowym. Sprawdzian na zdarzeniach 2025-01-01 – 2025-09-30
    (etykiety z eksportu, dojrzałe): stopa nadużyć zdarzeń
    (a) z co najmniej jednym sąsiadem z etykietą wobec zdarzeń bez takiego sąsiada;
    (b) w komponencie z co najmniej 3 kontami wobec komponentu z jednym kontem;
    (c) na urządzeniu z co najmniej 2 kontami w 30 dni wobec urządzenia z jednym kontem.
    Obala (osobno dla a, b, c): stopa w grupie nie wyższa albo jednostronny test Fishera p ≥ 0,01.
"""

import json
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from scipy.stats import fisher_exact  # noqa: E402

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz  # noqa: E402
from api.ai.fraud_model.evals.c2_dane import tabela_md  # noqa: E402
from api.ai.fraud_model.graf import zapis  # noqa: E402
from api.ai.fraud_model.graf.budowa import (  # noqa: E402
    CECHY,
    DZIEN,
    OKNO_DNI,
    OKNO_PACZKOMATU_DNI,
    dni,
    rodzaj_wezla,
    sekundy,
)

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c2_graf.json"
SCIEZKA_TABEL = KATALOG / "tabele_c2_graf.md"
SCIEZKA_WYKRESU = KATALOG_GLOWNY / "docs" / "img" / "c2_graf_komponenty.svg"

Q1 = ("2026-01-01", "2026-04-01")
OKRES_G4 = ("2025-01-01", "2025-10-01")
ZIARNO = 0
PROBKA_G1 = {"losowe": 300, "najwiekszy_komponent": 100, "sasiad_z_etykieta": 100, "polecenie": 100}
PROG_G3 = 5.0
PROG_G4 = 0.01
TOP_KOMPONENTOW = 15
RYSOWANE = 6

ZAPYTANIE_ZDARZEN_Q1 = """
SELECT g.id_zdarzenia, g.konto, g.typ_zdarzenia, g.czas,
       e.typ_naduzycia, e.data_etykiety, e.kwota_straty_pln,
       r.decyzja_regul, r.decyzja_analityka
FROM gr_zdarzenia g
JOIN ryzyko_zdarzenia r USING (id_zdarzenia)
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
"""

ZAPYTANIE_G0 = """
SELECT count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto = kc.id_konta AND kc.zalozenie > g.czas::DATE)
           AS konto_z_przyszlosci,
       count(*) FILTER (WHERE k.konto IS NULL) AS bez_wezla_konta,
       count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto LIKE 'K%') AS punkty_na_koncie_esklepu,
       count(*) FILTER (WHERE g.typ_zdarzenia = 'punkty' AND g.konto LIKE 'C%') AS punkty_na_czlonku
FROM gr_zdarzenia g
LEFT JOIN gr_konto_czlonka kc ON kc.id_konta = g.konto
LEFT JOIN gr_konta k ON k.konto = g.konto
"""

ZAPYTANIE_G4 = """
SELECT c.*, e.id_zdarzenia IS NOT NULL AS z_etykieta
FROM cechy_grafu c
JOIN gr_zdarzenia g USING (id_zdarzenia)
LEFT JOIN ryzyko_etykiety e USING (id_zdarzenia)
WHERE g.czas >= $od::TIMESTAMP AND g.czas < $do::TIMESTAMP
"""


# ----------------------------------------------------------------------------- G1: graf od zera dla jednego zdarzenia


class OdZera:
    """Cechy jednego zdarzenia z grafu zbudowanego od nowa z użyć w oknie (kod niezależny od `budowa.py`)."""

    def __init__(self, uzycia: pd.DataFrame, polecenia: pd.DataFrame, konta: pd.DataFrame):
        u = uzycia.assign(_czas=sekundy(uzycia["czas"])).sort_values("_czas", kind="stable")
        self.czas = u["_czas"].to_numpy()
        self.poz = u["poz"].fillna(-1).astype(int).to_numpy()
        self.okno = np.where(u["rodzaj_obiektu"] == "paczkomat", OKNO_PACZKOMATU_DNI, OKNO_DNI) * DZIEN
        self.konto = u["konto"].to_numpy()
        self.obiekt = u["obiekt"].to_numpy()
        self.pol = polecenia.assign(_czas=sekundy(polecenia["czas"]))
        self.zalozenie = dict(zip(konta["konto"], dni(konta["zalozenie"])))
        z_et = konta[konta["pierwsza_etykieta"].notna()]
        self.etykieta = dict(zip(z_et["konto"], dni(z_et["pierwsza_etykieta"])))

    def cechy(self, poz: int, czas: int, konto: str, urzadzenie: str | None, karta: str | None) -> tuple:
        # Użycia z okna: najdłuższe okno to 30 dni, więc wystarczy wycinek czasu [t − 30 dni, t].
        od = np.searchsorted(self.czas, czas - OKNO_DNI * DZIEN, side="left")
        do = np.searchsorted(self.czas, czas, side="right")
        c, p_ = self.czas[od:do], self.poz[od:do]
        w_oknie = (c >= czas - self.okno[od:do]) & ((c < czas) | ((p_ >= 0) & (p_ <= poz) & (c == czas)))
        konta_okna, obiekty_okna = self.konto[od:do][w_oknie], self.obiekt[od:do][w_oknie]
        # Komponent konta: dokładamy krawędzie dotykające znanych węzłów, aż zbiór przestanie rosnąć.
        wezly, krawedzie = {konto}, np.zeros(len(konta_okna), dtype=bool)
        while True:
            lista = list(wezly)
            krawedzie = np.isin(konta_okna, lista) | np.isin(obiekty_okna, lista)
            nowe = set(konta_okna[krawedzie]) | set(obiekty_okna[krawedzie])
            if nowe <= wezly:
                break
            wezly |= nowe
        g = nx.Graph()
        g.add_node(konto)
        g.add_edges_from(zip(konta_okna[krawedzie], obiekty_okna[krawedzie]))
        dzien = czas // DZIEN
        komponent = nx.node_connected_component(g, konto) if konto in g else {konto}
        konta = [n for n in komponent if rodzaj_wezla(n) == "konto"]
        p = self.pol
        p = p[(p["poz"] <= poz) & (p["_czas"] >= czas - OKNO_DNI * DZIEN)]
        polecenia = int((p["polecajacy"].isin(komponent) & p["polecany"].isin(komponent)).sum())
        sasiedzi = set()
        if konto in g:
            for obiekt in g.neighbors(konto):
                sasiedzi |= set(g.neighbors(obiekt))
        sasiedzi.discard(konto)
        u = "urzadzenie:" + urzadzenie if isinstance(urzadzenie, str) else None
        k = "karta:" + karta if isinstance(karta, str) else None

        def konta_obiektu(obiekt: str) -> int:
            return len(set(konta_okna[obiekty_okna == obiekt]))

        return (
            None if u is None else konta_obiektu(u),
            None if k is None else konta_obiektu(k),
            len(komponent),
            len(konta),
            polecenia,
            int(min(dzien - self.zalozenie[n] for n in konta)),
            len(sasiedzi),
            sum(1 for n in sasiedzi if self.etykieta.get(n, 1 << 40) < dzien),
        )


def probka_g1(cechy: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(ZIARNO)
    wybrane = [cechy.iloc[rng.choice(len(cechy), PROBKA_G1["losowe"], replace=False)]]
    wybrane.append(cechy.nlargest(PROBKA_G1["najwiekszy_komponent"], ["konta_komponentu", "wezly_komponentu"]))
    for kolumna, klucz in (("sasiedzi_z_etykieta", "sasiad_z_etykieta"), ("polecenia_w_komponencie", "polecenie")):
        kandydaci = cechy[cechy[kolumna] > 0]
        ile = min(PROBKA_G1[klucz], len(kandydaci))
        if ile:
            wybrane.append(kandydaci.iloc[rng.choice(len(kandydaci), ile, replace=False)])
    return pd.concat(wybrane).drop_duplicates("id_zdarzenia")


# ----------------------------------------------------------------------------- komponenty Q1 2026


def graf_okresu(uzycia: pd.DataFrame, od: str, do: str, z_paczkomatami: bool) -> nx.Graph:
    czas = pd.to_datetime(uzycia["czas"])
    m = (czas >= pd.Timestamp(od)) & (czas < pd.Timestamp(do))
    if not z_paczkomatami:
        m &= uzycia["rodzaj_obiektu"] != "paczkomat"
    g = nx.Graph()
    g.add_edges_from(zip(uzycia.loc[m, "konto"], uzycia.loc[m, "obiekt"]))
    return g


def komponenty_wg_kont(g: nx.Graph) -> list[set]:
    """Składowe spójności od największej liczby kont (remis: więcej węzłów, potem najmniejsza nazwa węzła)."""
    return sorted(
        nx.connected_components(g),
        key=lambda c: (-sum(rodzaj_wezla(n) == "konto" for n in c), -len(c), min(c)),
    )


def opis_komponentow(
    g: nx.Graph, komponenty: list[set], zdarzenia: pd.DataFrame, polecenia: pd.DataFrame, konta: pd.DataFrame
) -> pd.DataFrame:
    """Jeden wiersz na komponent: węzły każdego rodzaju, co łączy konta, zdarzenia i nadużycia jego kont.

    „Wspólne” obiekty to te, których w kwartale użyły co najmniej dwa konta komponentu (stopień węzła ≥ 2); to one
    sklejają konta w komponent.
    """
    zalozenie = dict(zip(konta["konto"], pd.to_datetime(konta["zalozenie"])))
    nr = {}
    wiersze = []
    for i, komp in enumerate(komponenty):
        rodzaje = Counter(rodzaj_wezla(n) for n in komp)
        wspolne = Counter(rodzaj_wezla(n) for n in komp if rodzaj_wezla(n) != "konto" and g.degree(n) >= 2)
        obiekty = [(g.degree(n), rodzaj_wezla(n)) for n in komp if rodzaj_wezla(n) != "konto"]
        najwiecej = max(obiekty, default=(0, "–"))
        konta_k = [n for n in komp if rodzaj_wezla(n) == "konto"]
        for n in konta_k:
            nr[n] = i
        wiersze.append(
            {
                "komponent": i,
                "konta": rodzaje["konto"],
                "urzadzenia": rodzaje["urzadzenie"],
                "karty": rodzaje["karta"],
                "telefony": rodzaje["telefon"],
                "adresy": rodzaje["adres"],
                "wspolne_urzadzenia": wspolne["urzadzenie"],
                "wspolne_karty": wspolne["karta"],
                "wspolne_telefony": wspolne["telefon"],
                "wspolne_adresy": wspolne["adres"],
                "najwiecej_kont_na_obiekcie": najwiecej[0],
                "obiekt_z_najwieksza_liczba_kont": najwiecej[1] if najwiecej[0] >= 2 else "–",
                "najmlodsze_konto_zalozone": max(zalozenie[n] for n in konta_k).date().isoformat(),
            }
        )
    opis = pd.DataFrame(wiersze).set_index("komponent")
    z = zdarzenia.assign(komponent=zdarzenia["konto"].map(nr))
    z = z[z["komponent"].notna()].astype({"komponent": int})
    z["etykieta"] = z["typ_naduzycia"].notna()
    z["zablokowane"] = (z["decyzja_regul"] == "blokada") & z["etykieta"]
    z["odrzucone"] = (z["decyzja_analityka"] == "odrzuc") & z["etykieta"]
    z["znana"] = pd.to_datetime(z["data_etykiety"]) <= pd.Timestamp("2026-03-31")
    agregat = z.groupby("komponent").agg(
        zdarzenia=("id_zdarzenia", "size"),
        naduzycia=("etykieta", "sum"),
        strata_pln=("kwota_straty_pln", "sum"),
        zablokowane_naduzycia=("zablokowane", "sum"),
        odrzucone_przez_analityka=("odrzucone", "sum"),
        etykieta_znana_2026_03_31=("znana", "sum"),
    )
    typy = (
        z[z["etykieta"]]
        .groupby("komponent")["typ_naduzycia"]
        .agg(lambda s: ", ".join(f"{t} {n}" for t, n in s.value_counts().sort_index().items()))
        .rename("typy_naduzyc")
    )
    pol = polecenia.assign(k1=polecenia["polecajacy"].map(nr), k2=polecenia["polecany"].map(nr))
    pol = pol[pol["k1"].notna() & (pol["k1"] == pol["k2"])].groupby("k1").size().rename("polecenia_wewnatrz")
    pol.index = pol.index.astype(int)
    opis = opis.join(agregat).join(typy).join(pol)
    liczby = [
        "zdarzenia",
        "naduzycia",
        "zablokowane_naduzycia",
        "odrzucone_przez_analityka",
        "etykieta_znana_2026_03_31",
        "polecenia_wewnatrz",
    ]
    opis[liczby] = opis[liczby].fillna(0).astype(int)
    opis["strata_pln"] = opis["strata_pln"].fillna(0).round(2)
    return opis


def przedzialy(opis: pd.DataFrame) -> pd.DataFrame:
    """Komponenty Q1 2026 według liczby kont: ile ich jest, zdarzenia i nadużycia."""
    granice = [(1, 1, "1"), (2, 2, "2"), (3, 5, "3-5"), (6, 10, "6-10"), (11, 10**9, "11 i więcej")]
    wiersze = []
    for od, do, nazwa in granice:
        o = opis[(opis["konta"] >= od) & (opis["konta"] <= do)]
        wiersze.append(
            {
                "konta_w_komponencie": nazwa,
                "komponenty": len(o),
                "konta": int(o["konta"].sum()),
                "zdarzenia": int(o["zdarzenia"].sum()),
                "naduzycia": int(o["naduzycia"].sum()),
                "naduzycia_na_1000_zdarzen": round(1000 * o["naduzycia"].sum() / max(o["zdarzenia"].sum(), 1), 2),
                "komponenty_z_naduzyciem": int((o["naduzycia"] > 0).sum()),
            }
        )
    return pd.DataFrame(wiersze)


# ----------------------------------------------------------------------------- G4


def porownanie_grup(df: pd.DataFrame, grupa: pd.Series, odniesienie: pd.Series, nazwa: str) -> dict:
    a, b = df[grupa], df[odniesienie]
    tabela = [
        [int(a["z_etykieta"].sum()), int((~a["z_etykieta"]).sum())],
        [int(b["z_etykieta"].sum()), int((~b["z_etykieta"]).sum())],
    ]
    _, p = fisher_exact(tabela, alternative="greater")
    stopa_a, stopa_b = a["z_etykieta"].mean(), b["z_etykieta"].mean()
    return {
        "porownanie": nazwa,
        "zdarzenia_w_grupie": len(a),
        "naduzycia_w_grupie": tabela[0][0],
        "stopa_w_grupie_pct": round(100 * stopa_a, 3),
        "zdarzenia_odniesienia": len(b),
        "naduzycia_odniesienia": tabela[1][0],
        "stopa_odniesienia_pct": round(100 * stopa_b, 3),
        "iloraz_stop": round(stopa_a / stopa_b, 2) if stopa_b else None,
        "p_fisher": float(f"{p:.3g}"),
        "obalil": bool(not (stopa_a > stopa_b) or p >= PROG_G4),
    }


# ----------------------------------------------------------------------------- wykres

KOLORY = {
    "konto": "#2a78d6",
    "urzadzenie": "#eb6834",
    "karta": "#1baf7a",
    "telefon": "#eda100",
    "adres": "#e87ba4",
}
NADUZYCIE = "#d03b3b"  # paleta statusów dataviz: critical; zawsze z opisem w legendzie
POWIERZCHNIA, TEKST, TEKST_2, TEKST_WYCISZONY = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
NAZWY_RODZAJOW = {
    "konto": "konto",
    "urzadzenie": "urządzenie",
    "karta": "karta",
    "telefon": "telefon",
    "adres": "adres",
}


def rysuj(g: nx.Graph, komponenty: list[set], opis: pd.DataFrame, konta_z_naduzyciem: set, sciezka: Path) -> None:
    plt.rcParams.update(
        {"font.family": ["Helvetica", "Arial", "DejaVu Sans"], "svg.fonttype": "none", "svg.hashsalt": "c2_graf"}
    )
    fig, osie = plt.subplots(2, 3, figsize=(13, 8.6), facecolor=POWIERZCHNIA)
    for i, os_ in enumerate(osie.flat[:RYSOWANE]):
        # Stała kolejność węzłów i krawędzi: układ sprężynowy zależy od niej, a kolejność w zbiorze nie jest stała.
        h = nx.Graph()
        h.add_nodes_from(sorted(komponenty[i]))
        h.add_edges_from(sorted(tuple(sorted(e)) for e in g.subgraph(komponenty[i]).edges()))
        pozycje = nx.spring_layout(h, seed=ZIARNO, k=1.2 / np.sqrt(h.number_of_nodes()))
        os_.set_facecolor(POWIERZCHNIA)
        nx.draw_networkx_edges(h, pozycje, ax=os_, edge_color="#c3c2b7", width=0.8)
        for rodzaj, kolor in KOLORY.items():
            wezly = [n for n in h if rodzaj_wezla(n) == rodzaj]
            obwodki = [NADUZYCIE if n in konta_z_naduzyciem else POWIERZCHNIA for n in wezly]
            grubosc = [2.6 if n in konta_z_naduzyciem else 0.8 for n in wezly]
            nx.draw_networkx_nodes(
                h,
                pozycje,
                nodelist=wezly,
                ax=os_,
                node_color=kolor,
                node_size=70 if rodzaj == "konto" else 40,
                edgecolors=obwodki,
                linewidths=grubosc,
            )
        o = opis.loc[i]
        os_.set_title(
            f"Komponent {i + 1}: {o['konta']} kont, {o['zdarzenia']} zdarzeń,\n{o['naduzycia']} z etykietą nadużycia",
            loc="left",
            fontsize=10.5,
            color=TEKST,
        )
        os_.axis("off")
    uchwyty = [
        Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=8,
            markerfacecolor=k,
            markeredgecolor=POWIERZCHNIA,
            label=NAZWY_RODZAJOW[r],
        )
        for r, k in KOLORY.items()
    ]
    uchwyty.append(
        Line2D(
            [],
            [],
            marker="o",
            linestyle="",
            markersize=9,
            markerfacecolor=KOLORY["konto"],
            markeredgecolor=NADUZYCIE,
            markeredgewidth=2.6,
            label="konto z etykietą nadużycia w Q1 2026",
        )
    )
    fig.legend(
        handles=uchwyty,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.03),
        ncol=6,
        frameon=False,
        fontsize=9.5,
        labelcolor=TEKST_2,
    )
    fig.suptitle(
        "Sześć największych komponentów grafu powiązań w Q1 2026 (bez paczkomatów)",
        x=0.01,
        ha="left",
        fontsize=13,
        color=TEKST,
    )
    fig.text(
        0.01,
        0.005,
        "Krawędź: konto użyło urządzenia, karty, telefonu albo adresu w 2026-01-01 – 2026-03-31."
        " Liczby: docs/c2_graf.md, tabela 5; kod: api/api/ai/fraud_model/evals/c2_graf.py.",
        fontsize=8.5,
        color=TEKST_WYCISZONY,
    )
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    sciezka.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(sciezka, format="svg", facecolor=POWIERZCHNIA, metadata={"Date": None})
    plt.close(fig)


# ----------------------------------------------------------------------------- main


def _na_json(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", force_ascii=False, date_format="iso"))


def main() -> None:
    con = polacz()
    try:
        zapis.przygotuj_tabele(con)
        cechy = con.execute(
            "SELECT c.*, g.poz, g.czas, g.id_urzadzenia, g.id_karty FROM cechy_grafu c JOIN gr_zdarzenia g "
            "USING (id_zdarzenia) ORDER BY g.poz"
        ).df()
        uzycia = con.execute("SELECT * FROM gr_uzycia").df()
        polecenia = con.execute("SELECT * FROM gr_polecenia").df()
        konta = con.execute("SELECT * FROM gr_konta").df()
        g0 = con.execute(ZAPYTANIE_G0).df().iloc[0].to_dict()
        zdarzenia_q1 = con.execute(ZAPYTANIE_ZDARZEN_Q1, {"od": Q1[0], "do": Q1[1]}).df()
        okres_g4 = con.execute(ZAPYTANIE_G4, {"od": OKRES_G4[0], "do": OKRES_G4[1]}).df()
    finally:
        con.close()
    wyniki: dict = {"okresy": {"q1": Q1, "g4": OKRES_G4}}

    # G0
    wyniki["g0"] = {k: int(v) for k, v in g0.items()}
    wyniki["g0"]["obalil"] = bool(g0["konto_z_przyszlosci"] > 0 or g0["bez_wezla_konta"] > 0)

    # G1
    od_zera = OdZera(uzycia, polecenia, konta)
    probka = probka_g1(cechy)
    roznice = []
    czasy = sekundy(probka["czas"])
    for (_, w), czas in zip(probka.iterrows(), czasy):
        nowe = od_zera.cechy(int(w["poz"]), int(czas), w["konto"], w["id_urzadzenia"], w["id_karty"])
        stare = tuple(None if pd.isna(w[k]) else int(w[k]) for k in CECHY)
        for k, a, b in zip(CECHY, stare, nowe):
            if a != b:
                roznice.append({"id_zdarzenia": w["id_zdarzenia"], "cecha": k, "przesuwany": a, "od_zera": b})
    wyniki["g1"] = {
        "zdarzenia": len(probka),
        "porownane_wartosci": len(probka) * len(CECHY),
        "roznice": len(roznice),
        "przyklady_roznic": roznice[:20],
        "obalil": bool(roznice),
    }

    # Opis cech na wszystkich zdarzeniach
    wyniki["rozklad_cech"] = _na_json(cechy[list(CECHY)].describe(percentiles=[0.5, 0.9, 0.99]).T.reset_index())
    wyniki["niezerowe"] = {k: int((cechy[k].fillna(0) > (1 if k.startswith("konta_") else 0)).sum()) for k in CECHY}

    # G3 i komponenty Q1 2026
    g_q1 = graf_okresu(uzycia, *Q1, z_paczkomatami=False)
    g_q1_p = graf_okresu(uzycia, *Q1, z_paczkomatami=True)
    # Konto zdarzenia Q1 bez żadnej krawędzi (np. operacja punktowa w salonie) to komponent z jednym kontem.
    g_q1.add_nodes_from(zdarzenia_q1["konto"])
    g_q1_p.add_nodes_from(zdarzenia_q1["konto"])

    def najwiekszy(g: nx.Graph) -> int:
        return max(sum(rodzaj_wezla(n) == "konto" for n in c) for c in nx.connected_components(g))

    wyniki["g3"] = {
        "najwiekszy_bez_paczkomatow": najwiekszy(g_q1),
        "najwiekszy_z_paczkomatami": najwiekszy(g_q1_p),
        "komponenty_bez": nx.number_connected_components(g_q1),
        "komponenty_z": nx.number_connected_components(g_q1_p),
    }
    wyniki["g3"]["iloraz"] = round(
        wyniki["g3"]["najwiekszy_z_paczkomatami"] / wyniki["g3"]["najwiekszy_bez_paczkomatow"], 2
    )
    wyniki["g3"]["obalil"] = bool(wyniki["g3"]["iloraz"] < PROG_G3)
    komponenty_q1 = komponenty_wg_kont(g_q1)
    opis = opis_komponentow(
        g_q1,
        komponenty_q1,
        zdarzenia_q1,
        polecenia[
            pd.to_datetime(polecenia["czas"]).between(pd.Timestamp(Q1[0]), pd.Timestamp(Q1[1]), inclusive="left")
        ],
        konta,
    )
    wyniki["q1_zdarzenia"] = int(len(zdarzenia_q1))
    wyniki["q1_naduzycia"] = int(zdarzenia_q1["typ_naduzycia"].notna().sum())
    wyniki["q1_zdarzenia_w_komponentach"] = int(opis["zdarzenia"].sum())
    wyniki["q1_przedzialy"] = _na_json(przedzialy(opis))
    top = opis.head(TOP_KOMPONENTOW).reset_index()
    top["komponent"] += 1
    wyniki["q1_top"] = _na_json(top)
    konta_z_naduzyciem = set(zdarzenia_q1.loc[zdarzenia_q1["typ_naduzycia"].notna(), "konto"])
    rysuj(g_q1, komponenty_q1, opis, konta_z_naduzyciem, SCIEZKA_WYKRESU)

    # G4
    g4 = okres_g4
    wyniki["g4"] = [
        porownanie_grup(
            g4,
            g4["sasiedzi_z_etykieta"] >= 1,
            g4["sasiedzi_z_etykieta"] == 0,
            "a: co najmniej 1 sąsiad z etykietą wobec 0",
        ),
        porownanie_grup(
            g4,
            g4["konta_komponentu"] >= 3,
            g4["konta_komponentu"] == 1,
            "b: komponent z co najmniej 3 kontami wobec 1 konta",
        ),
        porownanie_grup(
            g4,
            g4["konta_urzadzenia_30d"].fillna(0) >= 2,
            g4["konta_urzadzenia_30d"] == 1,
            "c: urządzenie z co najmniej 2 kontami w 30 dni wobec 1 konta",
        ),
    ]
    wyniki["sprawdziany"] = [
        {"id": "G0", "obalil": wyniki["g0"]["obalil"]},
        {"id": "G1", "obalil": wyniki["g1"]["obalil"]},
        {"id": "G3", "obalil": wyniki["g3"]["obalil"]},
        *({"id": f"G4{s['porownanie'][0]}", "obalil": s["obalil"]} for s in wyniki["g4"]),
    ]
    for s in wyniki["sprawdziany"]:
        s["werdykt"] = "obalił" if s["obalil"] else "nie obalił"
    SCIEZKA_WYNIKOW.write_text(json.dumps(wyniki, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tabele = [
        "### sprawdziany",
        "",
        tabela_md(pd.DataFrame(wyniki["sprawdziany"]).drop(columns="obalil")),
        "",
        "### g0",
        "",
        tabela_md(pd.DataFrame([wyniki["g0"]]).drop(columns="obalil")),
        "",
        "### g1",
        "",
        tabela_md(pd.DataFrame([{k: v for k, v in wyniki["g1"].items() if k != "przyklady_roznic"}])),
        "",
        "### g3",
        "",
        tabela_md(pd.DataFrame([wyniki["g3"]])),
        "",
        "### g4",
        "",
        tabela_md(pd.DataFrame(wyniki["g4"])),
        "",
        "### rozkład cech (wszystkie zdarzenia)",
        "",
        tabela_md(pd.DataFrame(wyniki["rozklad_cech"])),
        "",
        "### niezerowe",
        "",
        tabela_md(pd.DataFrame([wyniki["niezerowe"]])),
        "",
        "### Q1 2026 według wielkości komponentu",
        "",
        tabela_md(pd.DataFrame(wyniki["q1_przedzialy"])),
        "",
        f"### {TOP_KOMPONENTOW} największych komponentów Q1 2026",
        "",
        tabela_md(top),
        "",
    ]
    SCIEZKA_TABEL.write_text("\n".join(tabele), encoding="utf-8")
    print("\n".join(tabele))
    print(
        f"Q1: {wyniki['q1_zdarzenia']} zdarzeń, {wyniki['q1_naduzycia']} nadużyć, "
        f"w komponentach {wyniki['q1_zdarzenia_w_komponentach']}"
    )


if __name__ == "__main__":
    main()
