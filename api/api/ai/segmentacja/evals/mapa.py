"""Mapa 2D segmentów (UMAP do 2 wymiarów) jako samodzielna strona HTML z wykresami Plotly.

Strona ma dwie części. Widok ogólny pokazuje wszystkich członków, kolor według segmentu (stała kolejność kolorów:
segmenty od największego), szum na szaro i numer segmentu wypisany przy jego środku, więc segmentu nie rozpoznaje się
tylko po kolorze. Panele pokazują po jednym segmencie na tle próbki wszystkich członków: przy więcej niż trzech
kolorach na wykresie punktowym część par kolorów jest trudna do odróżnienia przy zaburzeniach widzenia barw, a panel
z jednym kolorem nie ma tego problemu. Pod wykresami jest tabela segmentów. Kolory pochodzą z palety referencyjnej
skilla dataviz (jasny i ciemny wariant); tryb ciemny włącza się według ustawień systemu.
"""

import html
import json
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

SEGMENT_POZA = -1
KOLORY = {
    "jasny": ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"],
    "ciemny": ["#3987e5", "#d95926", "#199e70", "#c98500", "#d55181", "#008300", "#9085e9", "#e66767"],
}
MOTYW = {
    "jasny": {"tlo": "#fcfcfb", "tekst": "#0b0b0b", "tekst2": "#52514e", "szum": "#b9b7b0", "siatka": "#e6e5e0"},
    "ciemny": {"tlo": "#1a1a19", "tekst": "#f0efec", "tekst2": "#c3c2b7", "szum": "#55544f", "siatka": "#2c2c2a"},
}
PROBKA_PANELI = 30_000


def _pl(x: float, miejsca: int = 0) -> str:
    """Liczba po polsku z twardą spacją tysięcy, żeby kwota nie łamała się w tabeli."""
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _nazwa(segment: int) -> str:
    return "szum" if segment == SEGMENT_POZA else f"S{segment}"


def zapisz_mape(wspolrzedne: np.ndarray, etykiety: np.ndarray, profil: list[dict], sciezka: Path, mcs: int) -> dict:
    """Zapisuje stronę HTML z mapą i zwraca opis (plik, liczba punktów, rozmiar)."""
    wspolrzedne = np.asarray(wspolrzedne, dtype="float32")
    segmenty = [p for p in profil if p["segment"] != SEGMENT_POZA]
    szum = next((p for p in profil if p["segment"] == SEGMENT_POZA), None)
    kolor = {p["segment"]: i for i, p in enumerate(segmenty)}  # numer slotu koloru: od największego segmentu
    m = MOTYW["jasny"]

    # Widok ogólny: szum pod spodem, potem segmenty od największego.
    ogolny = go.Figure()
    kolejnosc = ([szum] if szum else []) + segmenty
    for p in kolejnosc:
        s = p["segment"]
        maska = etykiety == s
        slot = kolor.get(s)
        barwa = m["szum"] if slot is None else KOLORY["jasny"][slot % 8] if slot < 8 else m["tekst2"]
        ogolny.add_trace(
            go.Scattergl(
                x=wspolrzedne[maska, 0],
                y=wspolrzedne[maska, 1],
                mode="markers",
                name=f"{_nazwa(s)}: {_pl(p['czlonkowie'])} ({_pl(p['pct'], 1)}%)",
                marker={"size": 2.5, "color": barwa, "opacity": 0.45 if slot is None else 0.6},
                hovertemplate=f"<b>{_nazwa(s)}</b><br>{_pl(p['czlonkowie'])} członków ({_pl(p['pct'], 1)}%)"
                "<extra></extra>",
            )
        )
    for p in segmenty:
        srodek = np.median(wspolrzedne[etykiety == p["segment"]], axis=0)
        ogolny.add_annotation(
            x=float(srodek[0]),
            y=float(srodek[1]),
            text=f"<b>{_nazwa(p['segment'])}</b>",
            showarrow=False,
            font={"size": 14, "color": m["tekst"]},
            bgcolor=m["tlo"],
            opacity=0.9,
        )
    _uklad(ogolny, m, wysokosc=640, legenda=True)

    # Panele: jeden segment na panel, na tle losowej próbki wszystkich członków (ziarno 0).
    rng = np.random.default_rng(0)
    proba = rng.choice(len(etykiety), size=min(PROBKA_PANELI, len(etykiety)), replace=False)
    kolumny = 3
    wiersze = int(np.ceil(len(segmenty) / kolumny))
    panele = make_subplots(
        rows=wiersze,
        cols=kolumny,
        subplot_titles=[f"{_nazwa(p['segment'])}: {_pl(p['czlonkowie'])} ({_pl(p['pct'], 1)}%)" for p in segmenty],
        horizontal_spacing=0.03,
        vertical_spacing=0.08,
    )
    for i, p in enumerate(segmenty):
        w, k = i // kolumny + 1, i % kolumny + 1
        tlo = proba[etykiety[proba] != p["segment"]]
        swoje = proba[etykiety[proba] == p["segment"]]
        panele.add_trace(
            go.Scattergl(
                x=wspolrzedne[tlo, 0],
                y=wspolrzedne[tlo, 1],
                mode="markers",
                marker={"size": 2, "color": m["szum"], "opacity": 0.35},
                hoverinfo="skip",
                showlegend=False,
            ),
            row=w,
            col=k,
        )
        panele.add_trace(
            go.Scattergl(
                x=wspolrzedne[swoje, 0],
                y=wspolrzedne[swoje, 1],
                mode="markers",
                marker={"size": 2.5, "color": KOLORY["jasny"][0], "opacity": 0.7},
                hovertemplate=f"<b>{_nazwa(p['segment'])}</b><extra></extra>",
                showlegend=False,
            ),
            row=w,
            col=k,
        )
    _uklad(panele, m, wysokosc=300 * wiersze, legenda=False)

    sciezka.parent.mkdir(parents=True, exist_ok=True)
    strona = _strona(ogolny, panele, profil, mcs, len(etykiety), len(proba))
    sciezka.write_text(strona, encoding="utf-8")
    return {
        "plik": str(sciezka.relative_to(sciezka.parents[2])),
        "punkty_widok_ogolny": len(etykiety),
        "punkty_panele": len(proba),
        "bajty": sciezka.stat().st_size,
        "segmenty_z_kolorem": min(len(segmenty), 8),
    }


def _uklad(fig: go.Figure, m: dict, wysokosc: int, legenda: bool) -> None:
    fig.update_layout(
        height=wysokosc,
        margin={"l": 10, "r": 10, "t": 40, "b": 10},
        paper_bgcolor=m["tlo"],
        plot_bgcolor=m["tlo"],
        font={"family": "system-ui, -apple-system, Segoe UI, sans-serif", "color": m["tekst"], "size": 13},
        showlegend=legenda,
        legend={"itemsizing": "constant", "title": {"text": "Segment"}, "bgcolor": "rgba(0,0,0,0)"},
        hoverlabel={"bgcolor": m["tlo"], "font": {"color": m["tekst"]}},
    )
    fig.update_xaxes(showticklabels=False, showgrid=False, zeroline=False, showline=False)
    fig.update_yaxes(showticklabels=False, showgrid=False, zeroline=False, showline=False, scaleanchor=None)


def _strona(ogolny: go.Figure, panele: go.Figure, profil: list[dict], mcs: int, czlonkowie: int, proba: int) -> str:
    div_ogolny = ogolny.to_html(full_html=False, include_plotlyjs="cdn", div_id="mapa-ogolna")
    div_panele = panele.to_html(full_html=False, include_plotlyjs=False, div_id="mapa-panele")
    wiersze = "\n".join(
        f"<tr><td>{_nazwa(p['segment'])}</td><td>{_pl(p['czlonkowie'])}</td><td>{_pl(p['pct'], 1)}</td>"
        f"<td>{_pl(p['r_mediana'])}</td><td>{_pl(p['f_mediana'])}</td><td>{_pl(p['m_mediana'], 2)}</td>"
        f"<td>{_pl(100 * p['udzial_esklepu'], 1)}</td><td>{_pl(100 * p['udzial_chemia_kleje'], 1)}</td>"
        f"<td>{_pl(100 * p['stopa_zwrotow'], 1)}</td><td>{_pl(100 * p['udzial_transakcji_z_promocja'], 1)}</td>"
        f"<td>{_pl(p['jeden_zakup_pct'], 1)}</td><td>{_pl(p['wykonawca_pct'], 1)}</td></tr>"
        for p in profil
    )
    jasne, ciemne = json.dumps(KOLORY["jasny"]), json.dumps(KOLORY["ciemny"])
    motywy = json.dumps(MOTYW)
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<title>Glazurex Club: mapa segmentów (Segmentacja v4, HDBSCAN)</title>
<style>
.viz-root {{ color-scheme: light; --surface-1: #fcfcfb; --text-primary: #0b0b0b; --text-secondary: #52514e;
  --rule: #e6e5e0; }}
@media (prefers-color-scheme: dark) {{
  .viz-root {{ color-scheme: dark; --surface-1: #1a1a19; --text-primary: #f0efec; --text-secondary: #c3c2b7;
    --rule: #383835; }}
}}
body {{ margin: 0; }}
.viz-root {{ background: var(--surface-1); color: var(--text-primary); font-family: system-ui, -apple-system,
  "Segoe UI", sans-serif; padding: 24px 32px; max-width: 1200px; margin: 0 auto; line-height: 1.45; }}
.viz-root p, .viz-root caption {{ color: var(--text-secondary); }}
table {{ border-collapse: collapse; font-variant-numeric: tabular-nums; margin-top: 8px; }}
th, td {{ border-bottom: 1px solid var(--rule); padding: 4px 10px; text-align: right; }}
td {{ white-space: nowrap; }}
th:first-child, td:first-child {{ text-align: left; }}
caption {{ text-align: left; padding-bottom: 6px; }}
</style>
</head>
<body>
<div class="viz-root">
<h1>Glazurex Club: mapa segmentów</h1>
<p>Segmentacja v4 (katalog <code>v2_hdbscan</code>): 12 cech zachowania po standaryzacji, UMAP do 10 wymiarów,
HDBSCAN (min_cluster_size = {_pl(mcs)}). Migawka 2026-09-30, {_pl(czlonkowie)} członków. Mapa to osobny UMAP do
2 wymiarów z tymi samymi ustawieniami; segmenty pochodzą z 10 wymiarów, więc na mapie mogą się częściowo nakładać.
Odległości na mapie nie mają jednostek. Szum to członkowie, których HDBSCAN nie przypisał do żadnego segmentu.
Raport: <code>docs/c1_hdbscan.md</code>.</p>
<h2>Wszyscy członkowie</h2>
{div_ogolny}
<h2>Po jednym segmencie na panel</h2>
<p>Na szaro losowa próbka {_pl(proba)} członków, na niebiesko członkowie z tej próbki należący do segmentu.</p>
{div_panele}
<h2>Segmenty w liczbach</h2>
<table>
<caption>R, F i M to mediany; pozostałe kolumny to średnie udziały w procentach albo odsetki członków.</caption>
<thead><tr><th>Segment</th><th>Członkowie</th><th>%</th><th>R, dni</th><th>F</th><th>M, zł</th>
<th>% w e-sklepie</th><th>% chemia i kleje</th><th>% zwrotów</th><th>% zakupów z kodem</th>
<th>% z jednym zakupem</th><th>% z kartą wykonawcy</th></tr></thead>
<tbody>
{wiersze}
</tbody>
</table>
<p>{html.escape("Liczby z api/api/ai/segmentacja/evals/ocena_v2_hdbscan.py (wyniki_v2_hdbscan.json).")}</p>
</div>
<script>
(function () {{
  var jasne = {jasne}, ciemne = {ciemne}, motywy = {motywy};
  function motyw(ciemny) {{
    var m = motywy[ciemny ? "ciemny" : "jasny"], z = ciemny ? jasne : ciemne, na = ciemny ? ciemne : jasne;
    var stary = motywy[ciemny ? "jasny" : "ciemny"];
    ["mapa-ogolna", "mapa-panele"].forEach(function (id) {{
      var el = document.getElementById(id);
      if (!el || !el.data) return;
      var kolory = el.data.map(function (t) {{
        var c = t.marker.color, i = z.indexOf(c);
        if (i >= 0) return na[i];
        if (c === stary.szum) return m.szum;
        if (c === stary.tekst2) return m.tekst2;
        return c;
      }});
      Plotly.restyle(el, {{"marker.color": kolory}});
      var uklad = {{paper_bgcolor: m.tlo, plot_bgcolor: m.tlo, "font.color": m.tekst,
        "hoverlabel.bgcolor": m.tlo, "hoverlabel.font.color": m.tekst}};
      (el.layout.annotations || []).forEach(function (a, i) {{
        var a_ = "annotations[" + i + "]";
        if (a.bgcolor) {{ uklad[a_ + ".bgcolor"] = m.tlo; uklad[a_ + ".font.color"] = m.tekst; }}
        else {{ uklad["annotations[" + i + "].font.color"] = m.tekst; }}
      }});
      Plotly.relayout(el, uklad);
    }});
  }}
  var zapytanie = window.matchMedia("(prefers-color-scheme: dark)");
  var teraz = false;
  function ustaw() {{ if (zapytanie.matches !== teraz) {{ teraz = zapytanie.matches; motyw(teraz); }} }}
  window.addEventListener("load", ustaw);
  zapytanie.addEventListener("change", ustaw);
}})();
</script>
</body>
</html>
"""
