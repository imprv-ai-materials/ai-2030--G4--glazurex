"""Tabele raportu docs/c1_hdbscan.md z wyniku `ocena_v2_hdbscan.py` (plik `evals/tabele_v2_hdbscan.md`)."""

from pathlib import Path

from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA
from api.ai.segmentacja.evals.cechy_sprawdziany import SKROTY, pl, tabela_md

SZUM = "-1"


def _nazwa(segment) -> str:
    return "szum" if str(segment) == SZUM else f"S{segment}"


def _liczebnosci(liczebnosci: dict[str, int]) -> str:
    return " / ".join(pl(n, 0) for k, n in liczebnosci.items() if k != SZUM)


def _sil(x) -> str:
    return "nie policzono (mniej niż 2 klastry)" if x is None else pl(x, 3)


def _werdykt(obalil) -> str:
    return "–" if obalil is None else "obalił" if obalil else "nie obalił"


def _profil(profil: list[dict]) -> str:
    wiersze = []
    for p in profil:
        wiersze.append(
            [
                _nazwa(p["segment"]),
                pl(p["czlonkowie"], 0),
                pl(p["pct"], 2),
                pl(p["r_mediana"], 0),
                pl(p["f_mediana"], 0),
                pl(p["m_mediana"], 2),
            ]
            + [pl(p[c], 3) for c in CECHY_GRUPOWANIA[3:]]
            + [pl(p["jeden_zakup_pct"], 1), pl(p["online_pct"], 1), pl(p["wykonawca_pct"], 1)]
        )
    return tabela_md(
        ["Segment", "Członkowie", "%", "R mediana, dni", "F mediana", "M mediana, zł"]
        + [SKROTY[c] for c in CECHY_GRUPOWANIA[3:]]
        + ["% z jednym zakupem", "% pozyskanych online", "% z kartą wykonawcy"],
        wiersze,
    )


def generuj(w: dict) -> str:
    czesci = []
    czesci.append("### Siatka min_cluster_size (Segmentacja v4)\n")
    wiersze = []
    for s in w["siatka"]:
        lic = s["liczebnosci"]
        klastry = [n for k, n in lic.items() if k != SZUM]
        spelnia = s["liczba_klastrow"] >= 3 and s["szum_pct"] <= 20.0
        wiersze.append(
            [
                pl(s["min_cluster_size"], 0),
                pl(s["liczba_klastrow"], 0),
                f"{pl(s['szum'], 0)} ({pl(s['szum_pct'], 2)}%)",
                f"{pl(max(klastry), 0)} / {pl(min(klastry), 0)}" if klastry else "–",
                _sil(s["silhouette"]),
                pl(max(s["losowe"]), 3) if s["losowe"] else "–",
                pl(s["silhouette_v3_te_same_osoby"], 3) if s["silhouette_v3_te_same_osoby"] is not None else "–",
                pl(s["ari_z_v3"], 3),
                "tak" if spelnia else "nie",
                _werdykt(s["sprawdzian_3_obalil"]),
                pl(s["sekundy"], 0),
            ]
        )
    czesci.append(
        tabela_md(
            [
                "min_cluster_size",
                "Klastry",
                "Szum",
                "Największy / najmniejszy klaster",
                "Silhouette bez szumu",
                "Najwyższe z 20 losowych",
                "Silhouette v3 na tych samych członkach",
                "ARI z v3",
                "≥ 3 klastry i szum ≤ 20%",
                "Sprawdzian 3",
                "Czas HDBSCAN, s",
            ],
            wiersze,
        )
    )
    wb = w["wybor"]
    czesci.append(
        f"\nWybrany min_cluster_size: {pl(wb['min_cluster_size'], 0)}. Warunki spełniają: "
        + (", ".join(pl(m, 0) for m in wb["spelniaja_warunki"]) if wb["regula_spelniona"] else "żaden wariant")
        + f". UMAP do 10 wymiarów: {pl(w['umap_sekundy'], 0)} s."
    )
    czesci.append("\n### Klastry w siatce: liczebności od największego\n")
    czesci.append(
        tabela_md(
            ["min_cluster_size", "Liczebności klastrów (bez szumu)"],
            [[pl(s["min_cluster_size"], 0), _liczebnosci(s["liczebnosci"])] for s in w["siatka"]],
        )
    )

    v2, v3 = w["v2"], w["v3"]
    s3 = v3["sprawdziany"]
    czesci.append("\n### Linie bazowe: Segmentacja v2 i v3 na 12 cechach\n")
    czesci.append(
        tabela_md(
            [
                "Wersja",
                "Klastry",
                "Liczebności od największego",
                "Silhouette (próbka 20 000 wszystkich)",
                "Najwyższe z 20 losowych",
            ],
            [
                [
                    "Segmentacja v2 (`v1_rfm_log`), segmenty z R, F, M",
                    pl(v2["liczba_klastrow"], 0),
                    _liczebnosci(v2["liczebnosci"]),
                    pl(v2["silhouette"], 3),
                    "–",
                ],
                [
                    "Segmentacja v3 (`v2_kmeans`), k-means k = 5 na 12 cechach",
                    pl(v3["liczba_klastrow"], 0),
                    _liczebnosci(v3["liczebnosci"]),
                    pl(v3["silhouette"], 3),
                    pl(max(s3["1_lepsza_niz_losowa"]["losowe"]), 3),
                ],
            ],
        )
    )
    czesci.append(f"\nARI między v2 a v3: {pl(v2['ari_z_v3'], 3)}.")
    czesci.append("\n### Segmentacja v3: inne ziarna (sprawdzian 2)\n")
    czesci.append(
        tabela_md(
            ["Ziarno", "ARI z v3", "Liczebności od największego"],
            [
                [z, pl(d["ari"], 3), _liczebnosci(d["liczebnosci"])]
                for z, d in s3["2_stabilnosc_ziarna"]["ziarna"].items()
            ],
        )
    )
    czesci.append("\n### Segmentacja v3: profil segmentów\n")
    czesci.append(_profil(v3["profil"]))

    if "wybrana" not in w:
        return "\n".join(czesci) + "\n"

    wy = w["wybrana"]
    s = wy["sprawdziany"]
    s11 = s["11_wielkosc_klastrow"]
    czesci.append(f"\n### Segmentacja v4 (`v2_hdbscan`, min_cluster_size = {pl(wy['min_cluster_size'], 0)}): profil\n")
    czesci.append(_profil(wy["profil"]))
    czesci.append(
        "\nTe same segmenty co w siatce (suma SHA-256 etykiet): "
        + ("tak." if wy["te_same_etykiety_co_w_siatce"] else "nie.")
    )

    czesci.append("\n### Segmentacja v4: sprawdziany 4-11\n")
    zi = s["6_stabilnosc_ziarna"]["ziarna"]
    wiersze = [
        [
            "4",
            "silhouette v4 / v3 na tej samej próbce bez szumu",
            f"{pl(s['4_lepsza_niz_kmeans']['silhouette_v4'], 3)} / {pl(s['4_lepsza_niz_kmeans']['silhouette_v3'], 3)}",
            _werdykt(s["4_lepsza_niz_kmeans"]["obalil"]),
        ],
        [
            "5",
            "ARI z prostą regułą (jeden zakup w salonie / w e-sklepie / co najmniej dwa)",
            pl(s["5_nie_prosta_regula"]["ari"], 3),
            _werdykt(s["5_nie_prosta_regula"]["obalil"]),
        ],
    ]
    for z, d in zi.items():
        wiersze.append(
            [
                "6",
                f"ziarno UMAP {z}: ARI; klastry; szum",
                f"{pl(d['ari'], 3)}; {pl(d['liczba_klastrow'], 0)}; {pl(d['szum_pct'], 2)}%",
                _werdykt(s["6_stabilnosc_ziarna"]["obalil"]),
            ]
        )
    for nr, klucz, co in (
        ("7", "7_polowa_czlonkow", "uczony na losowej połowie, przypisuje wszystkich: ARI; klastry; szum"),
        ("8", "8_min_samples_50", "min_samples = 50: ARI; klastry; szum"),
        ("9", "9_trwalosc_w_czasie", "uczony na 2025-09-30, przypisuje członków z 2026-09-30: ARI; klastry; szum"),
        ("10", "10_zapisany_model", "model wczytany z artefaktów: ARI; klastry; szum"),
    ):
        d = s[klucz]
        wiersze.append(
            [
                nr,
                co,
                f"{pl(d['ari'], 3)}; {pl(d['liczba_klastrow'], 0)}; {pl(d['szum_pct'], 2)}%",
                _werdykt(d["obalil"]),
            ]
        )
    wiersze.append(
        [
            "10",
            "członkowie z tym samym segmentem po wczytaniu, %",
            pl(s["10_zapisany_model"]["te_same_segmenty_pct"], 2),
            _werdykt(s["10_zapisany_model"]["obalil"]),
        ]
    )
    wiersze.append(
        [
            "11",
            "najmniejszy klaster (członkowie, % zbioru oceny)",
            f"{pl(s11['najmniejszy'], 0)} ({pl(s11['najmniejszy_pct'], 2)}%)",
            _werdykt(s["11_wielkosc_klastrow"]["obalil"]),
        ]
    )
    czesci.append(tabela_md(["Sprawdzian", "Co", "Wynik", "Werdykt"], wiersze))

    czesci.append("\n### Segmentacja v4: liczebności w sprawdzianach stabilności\n")
    wiersze = [["wybrana (ziarno 0)", _liczebnosci(wy["liczebnosci"])]]
    wiersze += [[f"ziarno UMAP {z}", _liczebnosci(d["liczebnosci"])] for z, d in zi.items()]
    for klucz, co in (
        ("7_polowa_czlonkow", "uczona na połowie"),
        ("8_min_samples_50", "min_samples = 50"),
        ("9_trwalosc_w_czasie", "uczona na 2025-09-30"),
        ("10_zapisany_model", "wczytana z artefaktów"),
    ):
        wiersze.append([co, _liczebnosci(s[klucz]["liczebnosci"])])
    czesci.append(tabela_md(["Wariant", "Liczebności od największego (bez szumu)"], wiersze))

    a = wy["artefakty"]
    czesci.append("\n### Artefakty wybranej wersji\n")
    czesci.append(
        tabela_md(
            ["Plik", "Rozmiar, MB", "SHA-256 (początek)"],
            [[f"`{p}`", pl(d["bajty"] / 1e6, 1), d["sha256"][:16]] for p, d in a["pliki"].items()],
        )
    )
    if "odtworzenie" in wy:
        o = wy["odtworzenie"]
        czesci.append("\n### Kontrola dodatkowa: model uczony od nowa a zapisany\n")
        czesci.append(
            tabela_md(
                ["Co", "Wynik"],
                [["Te same segmenty członków uczących (SHA-256)", "tak" if o["te_same_segmenty_uczace"] else "nie"]]
                + [
                    [f"Plik `{p}` identyczny co do bajtu", "tak" if t else "nie"]
                    for p, t in o["pliki_identyczne"].items()
                ]
                + [
                    [
                        f"Największa różnica współrzędnych UMAP dla {pl(o['nowi_czlonkowie'], 0)} członków "
                        "z 2026-08-31",
                        pl(o["najwieksza_roznica_wspolrzednych"], 6),
                    ],
                    [
                        "Ci sami członkowie z 2026-08-31 w tym samym segmencie, %",
                        pl(o["te_same_segmenty_nowych_pct"], 2),
                    ],
                ],
            )
        )
    mp = wy["mapa"]
    czesci.append(
        f"\nMapa: `{mp['plik']}`, {pl(mp['bajty'] / 1e6, 1)} MB, {pl(mp['punkty_widok_ogolny'], 0)} punktów w widoku "
        f"ogólnym i próbka {pl(mp['punkty_panele'], 0)} w panelach."
    )
    return "\n".join(czesci) + "\n"


def zapisz_tabele(w: dict, sciezka: Path) -> None:
    sciezka.write_text(
        "# Tabele raportu docs/c1_hdbscan.md\n\nWygenerowane przez "
        "`api/api/ai/segmentacja/evals/ocena_v2_hdbscan.py`. Nie edytuj ręcznie.\n\n" + generuj(w),
        encoding="utf-8",
    )
