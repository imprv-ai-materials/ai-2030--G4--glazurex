"""Tabele raportu docs/c1_profile.md z wyniku `profile_v2_hdbscan.py` (plik `evals/tabele_profile.md`)."""

from pathlib import Path

from api.ai.segmentacja.evals.cechy_sprawdziany import pl, tabela_md

SZUM = "-1"
KATEGORIE = {
    "plytki_standard": "płytki standard",
    "plytki_premium": "płytki premium",
    "ceramika_sanitarna": "ceramika sanitarna",
    "armatura": "armatura",
    "chemia_kleje": "chemia i kleje",
    "akcesoria": "akcesoria",
    "meble": "meble",
}
KANALY = {
    "salon": "salon",
    "e-sklep": "e-sklep",
    "polecenie": "polecenie",
    "kampania_social": "kampania social",
    "targi_budowlane": "targi budowlane",
    "aplikacja": "aplikacja",
}
MIARY = [
    ("czlonkowie", "Członkowie", 0),
    ("aov_netto", "AOV netto, zł (suma netto / transakcje)", 2),
    ("aov_mediana_czlonka", "AOV netto, mediana członka, zł", 2),
    ("marza_pct", "Marża, % wartości netto", 2),
    ("marza_na_czlonka", "Marża na członka, zł", 2),
    ("sprzedaz_na_czlonka", "Sprzedaż netto na członka, zł", 2),
    ("transakcje_na_czlonka", "Transakcje na członka", 2),
    ("online_pct", "Udział e-sklepu w wartości, %", 2),
    ("zwroty_pct", "Stopa zwrotów (wartość), %", 2),
    ("promocje_pct", "Transakcje z kodem promocji, %", 2),
    ("pozyskany_online_pct", "Pozyskani online (e-sklep, kampania social, aplikacja), %", 2),
    ("wykonawca_pct", "Karta wykonawcy, %", 2),
    ("r_mediana", "R, mediana, dni", 0),
    ("f_mediana", "F, mediana", 0),
    ("m_mediana", "M, mediana, zł", 2),
]


def _nazwa(segment) -> str:
    return "szum" if str(segment) == SZUM else f"S{segment}"


def _kategorie(tekst: str | None) -> str:
    if not tekst:
        return "–"
    czesci = []
    for wpis in tekst.split("; "):
        kategoria, wartosc = wpis.rsplit(" ", 1)
        czesci.append(f"{KATEGORIE.get(kategoria, kategoria)} {pl(float(wartosc), 2)}")
    return "; ".join(czesci)


def tabela_zbiorcza(w: dict) -> str:
    kolejnosc = [str(s) for s in w["kolejnosc"]]
    naglowki = ["Miara"] + [_nazwa(s) for s in kolejnosc] + ["Wszyscy z segmentem"]
    wiersze = []
    for klucz, nazwa, miejsca in MIARY:
        wiersze.append(
            [nazwa]
            + [pl(w["segmenty"][s]["miary"][klucz], miejsca) for s in kolejnosc]
            + [pl(w["wszyscy_z_segmentem"]["miary"][klucz], miejsca)]
        )
    return tabela_md(naglowki, wiersze)


def tabela_kanalow(w: dict) -> str:
    kolejnosc = [str(s) for s in w["kolejnosc"]]
    wiersze = []
    for s in kolejnosc:
        k = w["segmenty"][s]["miary"]["kanaly_pct"]
        wiersze.append([_nazwa(s)] + [pl(k[kanal], 1) for kanal in KANALY])
    k = w["wszyscy_z_segmentem"]["miary"]["kanaly_pct"]
    wiersze.append(["wszyscy z segmentem"] + [pl(k[kanal], 1) for kanal in KANALY])
    return tabela_md(["Segment"] + [f"{n}, %" for n in KANALY.values()], wiersze)


def tabela_kategorii(w: dict) -> str:
    kolejnosc = [str(s) for s in w["kolejnosc"]]
    wiersze = []
    for s in kolejnosc:
        top = w["segmenty"][s]["kategorie"][:5]
        wiersze.append([_nazwa(s)] + [f"{KATEGORIE[k]} {pl(v, 1)}%" for k, v in top])
    top = w["wszyscy_z_segmentem"]["kategorie"][:5]
    wiersze.append(["wszyscy z segmentem"] + [f"{KATEGORIE[k]} {pl(v, 1)}%" for k, v in top])
    return tabela_md(["Segment", "1.", "2.", "3.", "4.", "5."], wiersze)


def sekcja_segmentu(w: dict, s: str) -> str:
    seg = w["segmenty"][s]
    m = seg["miary"]
    czesci = [
        f"Członkowie: {pl(m['czlonkowie'], 0)} ({pl(100 * m['czlonkowie'] / w['czlonkowie'], 2)}% zbioru). "
        f"AOV {pl(m['aov_netto'], 2)} zł netto, marża {pl(m['marza_pct'], 2)}%, e-sklep {pl(m['online_pct'], 2)}% "
        f"wartości, zwroty {pl(m['zwroty_pct'], 2)}%, kod promocji w {pl(m['promocje_pct'], 2)}% transakcji, "
        f"karta wykonawcy {pl(m['wykonawca_pct'], 2)}%, pozyskani online {pl(m['pozyskany_online_pct'], 2)}%.",
        "",
        "Top 5 kategorii (udział w wartości netto pozycji): "
        + "; ".join(f"{KATEGORIE[k]} {pl(v, 1)}%" for k, v in seg["kategorie"][:5])
        + ".",
    ]
    if "medoidy" not in seg:
        return "\n".join(czesci)
    czesci.append("\nMedoidy (od najbardziej typowego):\n")
    czesci.append(
        tabela_md(
            [
                "Medoid",
                "Członek",
                "Śr. odległość",
                "Cechy w IQR (z 12)",
                "R, dni",
                "F",
                "M, zł",
                "AOV, zł",
                "Marża, %",
                "E-sklep, %",
                "Zwroty, %",
                "Kod, % transakcji",
                "Kanał pozyskania",
                "Karta",
            ],
            [
                [
                    str(i + 1),
                    f"`{d['id_czlonka']}`",
                    pl(d["srednia_odleglosc"], 3),
                    str(d["cechy_w_iqr"]),
                    pl(d["r_dni"], 0),
                    pl(d["f_transakcje"], 0),
                    pl(d["m_netto_pln"], 2),
                    pl(d["aov_netto"], 2),
                    pl(d["marza_pct"], 1),
                    pl(d["online_pct"], 1),
                    pl(d["zwroty_pct"], 1),
                    pl(d["promocje_pct"], 1),
                    KANALY.get(d["kanal_pozyskania"], d["kanal_pozyskania"]),
                    d["typ_karty"],
                ]
                for i, d in enumerate(seg["medoidy"])
            ],
        )
    )
    ids = [d["id_czlonka"] for d in seg["medoidy"]]
    numer = {c: i + 1 for i, c in enumerate(ids)}
    historia = [h for h in w["historia_medoidow"] if h["id_czlonka"] in numer]
    historia.sort(key=lambda h: (numer[h["id_czlonka"]], h["data_czas"]))
    czesci.append("\nHistoria zakupów medoidów w oknie 2024-10-01 - 2026-09-30:\n")
    czesci.append(
        tabela_md(
            [
                "Medoid",
                "Data",
                "Kanał",
                "Salon",
                "Netto, zł",
                "Marża, zł",
                "Kod",
                "Kategorie (netto, zł)",
                "Zwrot, zł (zgłoszony)",
            ],
            [
                [
                    str(numer[h["id_czlonka"]]),
                    h["data_czas"][:16].replace("T", " "),
                    h["kanal"],
                    h["id_salonu"] or "–",
                    pl(h["wartosc_netto"], 2),
                    pl(h["marza_pln"], 2),
                    h["kod_promocji"] or "–",
                    _kategorie(h["kategorie"]),
                    f"{pl(h['zwrot'], 2)} ({h['data_zwrotu'][:10]})" if h["zwrot"] is not None else "–",
                ]
                for h in historia
            ],
        )
    )
    return "\n".join(czesci)


def sekcja_szumu(w: dict) -> str:
    sz = w["szum"]
    s4 = w["sprawdziany"]["4_szum_cechy_kont"]
    from api.ai.segmentacja.evals.profile_v2_hdbscan import CECHY_KONT

    opisy = {**CECHY_KONT, "sygnal_ryzyka": "sygnał ryzyka (status, konto, urządzenie albo etykieta)"}
    czesci = ["#### Cechy kont w szumie i poza nim\n"]
    czesci.append(
        tabela_md(
            [
                "Cecha konta",
                "Szum: konta",
                "Szum, %",
                "Członkowie z segmentem, %",
                "Losowe grupy: 0,5.-99,5. percentyl, %",
                "Sprawdzian 4",
            ],
            [
                [
                    opisy[c],
                    pl(sz["liczby_cech_kont"][c], 0),
                    pl(d["szum_pct"], 2),
                    pl(d["z_segmentem_pct"], 2),
                    f"{pl(d['losowe_p0_5'], 2)}-{pl(d['losowe_p99_5'], 2)}",
                    "obalił (szum się nie wyróżnia)" if d["obalil"] else "nie obalił (szum się wyróżnia)",
                ]
                for c, d in s4.items()
            ],
        )
    )
    czesci.append("\n#### Typy kont: status członka, status konta e-sklepu i typ karty\n")
    wiersze = []
    for nazwa, opis in (
        ("status_czlonka", "status członka Club"),
        ("status_konta_esklep", "konto e-sklepu"),
        ("typ_karty", "typ karty"),
    ):
        for wartosc, d in sz["typy_kont_pct"][nazwa].items():
            wiersze.append([opis, wartosc, pl(d["szum_liczba"], 0), pl(d["szum"], 2), pl(d["z_segmentem"], 2)])
    czesci.append(tabela_md(["Cecha", "Wartość", "Szum: członkowie", "Szum, %", "Członkowie z segmentem, %"], wiersze))
    czesci.append("\n#### Szum według dwóch wzorców zakupów\n")
    czesci.append(
        tabela_md(
            [
                "Część wartości zwrócona",
                "Płytki premium ponad połowę wartości",
                "Szum: członkowie",
                "Szum, %",
                "Członkowie z segmentem, %",
            ],
            [
                [
                    "tak" if k["czesciowy_zwrot"] else "nie",
                    "tak" if k["premium_ponad_polowa"] else "nie",
                    pl(k["szum_liczba"], 0),
                    pl(k["szum_pct"], 2),
                    pl(k["z_segmentem_pct"], 2),
                ]
                for k in sz["krzyzowka_zwrot_premium"]
            ],
        )
    )
    czesci.append("\n#### Cechy kont w segmentach, %\n")
    kolejnosc = [str(s) for s in w["kolejnosc"]]
    kolumny = list(s4)
    czesci.append(
        tabela_md(
            ["Segment"] + [opisy[c] for c in kolumny],
            [[_nazwa(s)] + [pl(sz["kont_w_segmentach_pct"][s][c], 2) for c in kolumny] for s in kolejnosc],
        )
    )
    czesci.append("\n#### Operacje punktowe w oknie: średnio na członka\n")
    czesci.append(
        tabela_md(
            ["Typ operacji", "Szum", "Członkowie z segmentem"],
            [
                [t, pl(sz["srednio_operacji_szum"][t], 3), pl(sz["srednio_operacji_z_segmentem"][t], 3)]
                for t in ("polecenia", "opinie", "korekty", "wymiany")
            ],
        )
    )
    czesci.append(
        "\nNajwięcej członków na jednym urządzeniu wśród członków szumu: "
        f"{pl(sz['max_czlonkow_na_urzadzeniu_szum'], 0)}."
    )
    nazwy = {
        "jeden_zakup": "jeden zakup w oknie",
        "tylko_esklep": "całe zakupy w e-sklepie",
        "tylko_salon": "całe zakupy w salonie",
        "czesciowy_zwrot": "część wartości zwrócona (stopa zwrotów między 0 a 1)",
        "calkowity_zwrot": "wszystko zwrócone",
        "premium_ponad_polowa": "płytki premium ponad połowę wartości",
        "kody_czesciowo": "kod promocji przy części zakupów (między 0 a 1)",
    }
    czesci.append("\n#### Wzorce zakupów w szumie i poza nim, % członków\n")
    czesci.append(
        tabela_md(
            ["Wzorzec", "Szum", "Członkowie z segmentem"],
            [[nazwy[k], pl(v["szum"], 2), pl(v["z_segmentem"], 2)] for k, v in sz["wzorce_zakupow_pct"].items()],
        )
    )
    return "\n".join(czesci)


def generuj(w: dict) -> str:
    czesci = ["### Segmenty w liczbach\n", tabela_zbiorcza(w)]
    czesci += ["\n### Kanał pozyskania, % członków\n", tabela_kanalow(w)]
    czesci += ["\n### Top 5 kategorii, % wartości netto pozycji\n", tabela_kategorii(w)]
    for s in [str(s) for s in w["kolejnosc"] if s != -1]:
        czesci += [f"\n### Segment {_nazwa(s)}\n", sekcja_segmentu(w, s)]
    czesci += ["\n### Szum\n", sekcja_segmentu(w, SZUM), "", sekcja_szumu(w)]
    s = w["sprawdziany"]
    czesci.append("\n### Sprawdziany 1-3 i 5\n")
    wiersze = [
        [
            "1",
            "największa różnica między dwiema drogami liczenia (pp albo zł)",
            pl(s["1_dwie_drogi"]["najwieksza_roznica"], 6),
            _w(s["1_dwie_drogi"]["obalil"]),
        ],
    ]
    for m, d in s["2_rozpietosc"].items():
        wiersze.append(
            [
                "2",
                f"rozpiętość {m} / najwyższa z 200 losowych",
                f"{pl(d['rozpietosc'], 2)} / {pl(d['losowa_max'], 2)}",
                _w(d["obalil"]),
            ]
        )
    wiersze.append(
        [
            "3",
            "cechy medoidu w IQR swojego segmentu: najmniej / mediana (z 12)",
            f"{s['3_medoidy_w_iqr']['min']} / {pl(s['3_medoidy_w_iqr']['mediana'], 1)}",
            _w(s["3_medoidy_w_iqr"]["obalil"]),
        ]
    )
    d = s["5_sygnal_ryzyka"]
    wiersze.append(
        [
            "5",
            "sygnał ryzyka: szum / z segmentem, % (iloraz)",
            f"{pl(d['szum_pct'], 2)} / {pl(d['z_segmentem_pct'], 2)} ({pl(d['iloraz'], 2)})",
            _w(d["obalil"]),
        ]
    )
    czesci.append(tabela_md(["Sprawdzian", "Co", "Wynik", "Werdykt"], wiersze))
    return "\n".join(czesci) + "\n"


def _w(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def zapisz_tabele(w: dict, sciezka: Path) -> None:
    sciezka.write_text(
        "# Tabele raportu docs/c1_profile.md\n\nWygenerowane przez "
        "`api/api/ai/segmentacja/evals/profile_v2_hdbscan.py`. Nie edytuj ręcznie.\n\n" + generuj(w),
        encoding="utf-8",
    )
