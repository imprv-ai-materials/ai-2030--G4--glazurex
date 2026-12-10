"""C3: ekran kontrolera i raport jakości: sprawdziany na pokazie z prawdziwą stacją (docs/c3_kontroler.md).

Pokaz (instrukcja w docs/c3_kontroler.md, „SQL i kod”). Osobna baza i osobne katalogi w /tmp, żeby nic nie trafiło do
`jakosc_operacje.duckdb`, `sortownia_zdjecia/` ani do Label Studio:
- stacja `edge/sortownia` (GLAZUREX_SORTOWNIA_DANE=/tmp/demo_stacja) ocenia 3000 zdjęć z taśmy (pula);
- serwer zabiera wyniki samą `synchronizuj_stacje` (bez zadań Label Studio) do GLAZUREX_JAKOSC_OPERACJE=/tmp/...;
- API (port 8101) i panel (`pnpm start`, port 3100) na tej bazie;
- 21 kliknięć pokazowych przez trasę panelu `/kontroler/korekta`: 20 płytek, wzór ustalony z góry (15 zgodnych
  z modelem, 3 × „to nie wada”, 1 zmiana zdania, 1 × „inna wada”). To nie są oceny prawdziwego kontrolera, więc ich
  liczb nie podajemy jako wyniku. Służą tylko do sprawdzenia, czy ekran i raport liczą to, co zapisano.

Uruchomienie (API i panel muszą działać na bazie pokazu):

    GLAZUREX_JAKOSC_OPERACJE=/tmp/demo_jakosc.duckdb PYTHONPATH=api poetry run python -m \
        api.ai.wady_model.evals.c3_kontroler --api http://127.0.0.1:8101 --panel http://127.0.0.1:3100

Sprawdziany: hipoteza, sprawdzian, próg obalenia. Zapisałem je 2026-12-10 po pierwszym obejrzeniu ekranów i
odpowiedzi API na pokazie, ale przed tym skryptem. Liczby raportu z pokazu i z audytu znałem wtedy z ekranu.
- K1. Obowiązuje ostatnie kliknięcie. Sprawdzian: dla każdej płytki z kliknięciem decyzja w widoku
  `kolejka_dogrywania` i w odpowiedzi API = decyzja z najpóźniejszego wiersza `korekty_kontrolera` (niezależne
  zapytanie `arg_max`). Próg obalenia: choć jedna różnica.
- K2. Części 1 i 2 raportu liczą to, co zapisano. Sprawdzian: liczby z GET /jakosc/raport wobec niezależnych zapytań
  na tabelach `sortownia_wyniki` i `korekty_kontrolera` (bez widoku). Próg obalenia: choć jedna różnica.
- K3. Część 3 raportu (audyt) liczy według wzoru z opisu. Sprawdzian: zatrzymane na 100 z API dla 1, 7 i 30 dni
  i każdej linii wobec jednego niezależnego zapytania SQL na MES. Próg obalenia: różnica > 1e-9.
- K4. Stacja na pokazie wysyła do kontrolera te same płytki co ocena offline (`predykcje/v3_al_pula_tasma.csv`, P(ok)
  < próg). Próg obalenia: choć jedna płytka w jednym zbiorze, a nie w drugim (poza płytkami bliżej progu niż 1e-4).
- K5. Równoległe zapytania panelu nie kończą się błędem (po poprawce konfliktu katalogu DuckDB). Sprawdzian: 64
  zapytania naraz (GET /kontroler/plytki i /kontroler/dni). Próg obalenia: choć jedna odpowiedź inna niż 200.
- K6. Ekran pokazuje właściwe zdjęcia. Sprawdzian: dla każdej płytki do kontrolera trasa panelu
  `/kontroler/zdjecie/.../zdjecie` zwraca bajty identyczne z plikiem z puli, a `.../gradcam` zwraca PNG 320 × 320.
  Próg obalenia: choć jedna płytka niezgodna.
Wyniki: `wyniki_c3_kontroler.json`, `tabele_c3_kontroler.md`.
"""

import argparse
import io
import json
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from PIL import Image

from api.adapters.db.polaczenie import KATALOG_GLOWNY, polacz, polacz_jakosc
from api.ai.wady_model.evals.porownanie import _l, tabela_md

KATALOG = Path(__file__).resolve().parent
SCIEZKA_WYNIKOW = KATALOG / "wyniki_c3_kontroler.json"
SCIEZKA_TABEL = KATALOG / "tabele_c3_kontroler.md"
MARGINES_K4 = 1e-4
ZAPYTANIA_K5 = 64


def _werdykt(obalil: bool) -> str:
    return "obalił" if obalil else "nie obalił"


def _json(url: str):
    with urllib.request.urlopen(url, timeout=30) as o:
        return json.loads(o.read())


def k1(con, plytki_api: list[dict]) -> dict:
    ostatnie = con.execute("""
        SELECT stacja, id, arg_max(decyzja_kontrolera, (kiedy, id_korekty)) AS ostatnia, count(*) AS klikniecia
        FROM korekty_kontrolera GROUP BY ALL
        """).df()
    widok = con.execute("SELECT stacja, id, decyzja_kontrolera FROM kolejka_dogrywania").df()
    z_api = {(p["stacja"], p["id"]): p["decyzja"]["decyzja"] for p in plytki_api if p["decyzja"]}
    razem = ostatnie.merge(widok, on=["stacja", "id"], how="outer")
    razem["api"] = [z_api.get((s, i)) for s, i in zip(razem["stacja"], razem["id"])]
    rozne = razem[(razem["ostatnia"] != razem["decyzja_kontrolera"]) | (razem["ostatnia"] != razem["api"])]
    return {
        "plytki_z_kliknieciem": len(razem),
        "z_wieloma_kliknieciami": int((razem["klikniecia"] > 1).sum()),
        "rozne": len(rozne),
    }


def k2(con, raport: dict) -> dict:
    godziny = con.execute("""
        SELECT hour(czas_przyjecia) AS g, count(*) AS plytki, sum((decyzja = 'do_kontrolera')::INT) AS do_kontrolera
        FROM sortownia_wyniki WHERE CAST(czas_przyjecia AS DATE) = $d GROUP BY 1 ORDER BY 1
        """, {"d": raport["dzien"]}).fetchall()  # fmt: skip
    z_api = sorted((int(g["od"][:2]), g["plytki"], g["do_kontrolera"]) for g in raport["godziny"])
    niezalezne = con.execute(
        """
        WITH ostatnie AS (
            SELECT stacja, id, arg_max(decyzja_kontrolera, (kiedy, id_korekty)) AS d,
                   count(DISTINCT decyzja_kontrolera) AS rozne
            FROM korekty_kontrolera GROUP BY ALL
        ), plytki AS (
            SELECT w.klasa, o.d, o.rozne FROM sortownia_wyniki w LEFT JOIN ostatnie o USING (stacja, id)
            WHERE w.decyzja = 'do_kontrolera' AND CAST(w.czas_przyjecia AS DATE) = $d
        )
        SELECT count(*), count(d),
               sum((d = klasa OR (klasa = 'naklucie_szkliwa' AND d = 'inna_wada'))::INT),
               sum((d = 'ok')::INT),
               sum((d NOT IN ('ok', 'inna_wada') AND d <> klasa)::INT),
               sum((d = 'inna_wada' AND klasa <> 'naklucie_szkliwa')::INT),
               sum((rozne > 1)::INT),
               sum((d IN ('pekniecie', 'odprysk'))::INT)
        FROM plytki
        """,
        {"d": raport["dzien"]},
    ).fetchone()
    klucze = ("do_kontrolera", "sprawdzone", "zgodne", "nie_wada", "inna_wada_z_listy", "wada_spoza", "zmiany_zdania",
              "krytyczne_wg_kontrolera")  # fmt: skip
    niez = dict(zip(klucze, (int(x or 0) for x in niezalezne)))
    rozne = [kl for kl in klucze if niez[kl] != raport["korekty"][kl]]
    return {
        "godziny_api": z_api,
        "godziny_sql": [tuple(int(x) for x in g) for g in godziny],
        "godziny_zgodne": z_api == [tuple(int(x) for x in g) for g in godziny],
        "korekty_sql": niez,
        "rozne_korekty": rozne,
    }


def k3(raport: dict) -> dict:
    con = polacz()
    wyniki = []
    for a in raport["audyt"] + raport["audyt_linie"]:
        w = con.execute(
            """
            WITH s AS (
                SELECT sum(plytek) AS p, sum(odrzut_pekniecie + odrzut_odprysk) AS z,
                       sum(odrzut_pekniecie + odrzut_odprysk + odrzut_plama + odrzut_odcien + odrzut_wypaczenie) AS o
                FROM mes_sortownia_godz WHERE data BETWEEN $od AND $do AND ($l IS NULL OR linia = $l)
            ), a AS (
                SELECT sum(plytek_skontrolowanych) AS sk, sum(wady_pekniecie + wady_odprysk) AS kr
                FROM mes_audyt_wyjsciowy WHERE data BETWEEN $od AND $do AND ($l IS NULL OR linia = $l)
            )
            SELECT 100.0 * z / (z + (p - o) * kr / sk) FROM s, a
            """,
            {"od": a["od"], "do": a["do"], "l": a["linia"]},
        ).fetchone()[0]
        wyniki.append({"dni": a["dni"], "linia": a["linia"], "api": a["zatrzymane_na_100"], "sql": float(w)})
    return {"okresy": wyniki, "max_roznica": max(abs(w["api"] - w["sql"]) for w in wyniki)}


def k4(con, prog: float) -> dict:
    offline = pd.read_csv(KATALOG / "predykcje" / "v3_al_pula_tasma.csv")[["id_zdjecia", "p_ok"]]
    stacja = con.execute("SELECT id_zdjecia, decyzja FROM sortownia_wyniki").df()
    razem = offline.merge(stacja, on="id_zdjecia", how="inner")
    daleko = (razem["p_ok"] - prog).abs() > MARGINES_K4
    oczekiwana = razem["p_ok"] < prog
    rozne = razem[daleko & (oczekiwana != (razem["decyzja"] == "do_kontrolera"))]
    return {
        "zdjecia_na_stacji": len(stacja),
        "dopasowane_do_offline": len(razem),
        "do_kontrolera_stacja": int((razem["decyzja"] == "do_kontrolera").sum()),
        "do_kontrolera_offline": int(oczekiwana.sum()),
        "rozne": rozne["id_zdjecia"].tolist(),
    }


def k5(api: str) -> dict:
    def jedno(i: int) -> int:
        try:
            with urllib.request.urlopen(f"{api}/kontroler/{'plytki' if i % 2 else 'dni'}", timeout=60) as o:
                return o.status
        except urllib.error.HTTPError as b:
            return b.code

    with ThreadPoolExecutor(max_workers=16) as pula:
        statusy = list(pula.map(jedno, range(ZAPYTANIA_K5)))
    return {"zapytania": len(statusy), "inne_niz_200": sum(s != 200 for s in statusy)}


def k6(api: str, panel: str) -> dict:
    plytki = _json(f"{api}/kontroler/plytki")["plytki"]
    zle = []
    for p in plytki:
        baza = f"{panel}/kontroler/zdjecie/{p['stacja']}/{p['id']}"
        with urllib.request.urlopen(f"{baza}/zdjecie", timeout=30) as o:
            zdjecie = o.read()
        with urllib.request.urlopen(f"{baza}/gradcam", timeout=30) as o:
            mapa = o.read()
        oryginal = (KATALOG_GLOWNY / "data" / "obrazy" / "pula" / f"{p['id_zdjecia']}.jpg").read_bytes()
        obraz = Image.open(io.BytesIO(mapa))
        if zdjecie != oryginal or obraz.format != "PNG" or obraz.size != (320, 320):
            zle.append(p["id_zdjecia"])
    return {"plytki": len(plytki), "niezgodne": zle}


def sprawdziany(w: dict) -> list[dict]:
    return [
        {"id": "K1", "hipoteza": "Obowiązuje ostatnie kliknięcie",
         "sprawdzian": "widok i API wobec niezależnego arg_max po czasie kliknięcia",
         "prog_obalenia": "choć jedna różnica",
         "wynik": f"{w['K1']['rozne']} różnic na {w['K1']['plytki_z_kliknieciem']} płytkach (w tym"
                  f" {w['K1']['z_wieloma_kliknieciami']} z kilkoma kliknięciami)",
         "werdykt": _werdykt(w["K1"]["rozne"] > 0)},
        {"id": "K2", "hipoteza": "Części 1 i 2 raportu liczą to, co zapisano",
         "sprawdzian": "API wobec niezależnych zapytań na tabelach (bez widoku)",
         "prog_obalenia": "choć jedna różnica",
         "wynik": f"godziny zgodne: {'tak' if w['K2']['godziny_zgodne'] else 'NIE'}; różne liczby korekt:"
                  f" {', '.join(w['K2']['rozne_korekty']) or 'brak'}",
         "werdykt": _werdykt(not w["K2"]["godziny_zgodne"] or bool(w["K2"]["rozne_korekty"]))},
        {"id": "K3", "hipoteza": "Część 3 (audyt) liczy według wzoru",
         "sprawdzian": f"{len(w['K3']['okresy'])} okresów i linii: API wobec jednego niezależnego zapytania SQL",
         "prog_obalenia": "różnica > 1e-9",
         "wynik": f"największa różnica {w['K3']['max_roznica']:.1e}".replace(".", ","),
         "werdykt": _werdykt(w["K3"]["max_roznica"] > 1e-9)},
        {"id": "K4", "hipoteza": "Stacja wysyła do kontrolera te same płytki co ocena offline",
         "sprawdzian": "decyzje stacji na pokazie wobec P(ok) < próg z predykcje/v3_al_pula_tasma.csv",
         "prog_obalenia": "choć jedna płytka różna (poza bliższymi progu niż 1e-4)",
         "wynik": f"stacja {w['K4']['do_kontrolera_stacja']}, offline {w['K4']['do_kontrolera_offline']} z"
                  f" {w['K4']['dopasowane_do_offline']}; różne: {len(w['K4']['rozne'])}",
         "werdykt": _werdykt(bool(w["K4"]["rozne"]))},
        {"id": "K5", "hipoteza": "Równoległe zapytania panelu nie kończą się błędem",
         "sprawdzian": f"{w['K5']['zapytania']} zapytań naraz (płytki i dni)",
         "prog_obalenia": "choć jedna odpowiedź inna niż 200",
         "wynik": f"inne niż 200: {w['K5']['inne_niz_200']}",
         "werdykt": _werdykt(w["K5"]["inne_niz_200"] > 0)},
        {"id": "K6", "hipoteza": "Ekran pokazuje właściwe zdjęcie i mapę uwagi",
         "sprawdzian": "trasa panelu: zdjęcie bajt w bajt jak w puli, mapa PNG 320 × 320, każda płytka",
         "prog_obalenia": "choć jedna płytka niezgodna",
         "wynik": f"niezgodne: {len(w['K6']['niezgodne'])} z {w['K6']['plytki']}",
         "werdykt": _werdykt(bool(w["K6"]["niezgodne"]))},
    ]  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(description="C3: sprawdziany ekranu kontrolera i raportu jakości na pokazie.")
    parser.add_argument("--api", default="http://127.0.0.1:8101")
    parser.add_argument("--panel", default="http://127.0.0.1:3100")
    a = parser.parse_args()
    # Najpierw API, potem baza tylko do odczytu: DuckDB pozwala pisać do pliku jednemu procesowi naraz, więc otwarta
    # tu baza zablokowałaby API (503).
    raport = _json(f"{a.api}/jakosc/raport")
    plytki_api = _json(f"{a.api}/kontroler/plytki")["plytki"]
    w = {"K5": k5(a.api), "K6": k6(a.api, a.panel), "K3": k3(raport), "raport_audyt": raport["audyt"]}
    with polacz_jakosc(tylko_odczyt=True) as con:
        w |= {"K1": k1(con, plytki_api), "K2": k2(con, raport), "K4": k4(con, plytki_api[0]["prog_p_ok"])}
    w["sprawdziany"] = sprawdziany(w)
    SCIEZKA_WYNIKOW.write_text(json.dumps(w, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    tabela = pd.DataFrame(
        [
            {"#": s["id"], "Hipoteza": s["hipoteza"], "Sprawdzian": s["sprawdzian"],
             "Próg obalenia": s["prog_obalenia"], "Wynik": s["wynik"], "Werdykt": s["werdykt"]}
            for s in w["sprawdziany"]
        ]
    )  # fmt: skip
    audyt = pd.DataFrame(
        [
            {"Okres (dni)": o["dni"], "Linia": o["linia"] or "wszystkie", "Zatrzymane na 100 (API)": _l(o["api"], 2),
             "Zatrzymane na 100 (SQL)": _l(o["sql"], 2)}
            for o in w["K3"]["okresy"]
        ]
    )  # fmt: skip
    SCIEZKA_TABEL.write_text(
        "# Tabele C3: ekran kontrolera i raport jakości (generuje api/api/ai/wady_model/evals/c3_kontroler.py)\n\n"
        f"### Sprawdziany\n\n{tabela_md(tabela)}\n\n### Audyt wyjściowy: API wobec SQL (K3)\n\n{tabela_md(audyt)}\n",
        encoding="utf-8",
    )
    print(SCIEZKA_TABEL.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
