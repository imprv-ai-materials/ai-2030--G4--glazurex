"""Ekran przy doku i widok sporu dla kierownika centrum dystrybucyjnego (API: `api/api/main.py`, ekrany: `ui/app/dok`,
`ui/app/spory`).

**Ekran przy doku** (dane na żywo z modułów, `GLAZUREX_MODULY_DOKOW`): moduł liczy operację i trzyma ostatnią klatkę
z ramkami. API pyta wszystkie moduły o ich ostatnie liczenia (`/operacje`) i dla każdego doku wybiera to, które
trwa, a jeśli żadne nie trwa, ostatnie. Korekta magazyniera idzie do modułu, który liczył operację: tam zostaje
zapisana razem z paczką do dogrywania (klip i klatki), a serwer zabiera ją przy synchronizacji (`dogrywanie.py`).
Moduł bez sieci jest na liście `niedostepne_moduly`, a jego doki nie mają stanu.

**Spory** (dane na serwerze, po synchronizacji): ostatnie liczenie każdej operacji z `liczenia_dok` i kolaż
z `doki_dowody/` (`glazurex.duckdb`), dokument i przewoźnik z WMS (`wms_operacje`, `wms_przewoznicy`), spór z
`wms_spory` i korekty magazynierów z `korekty_dok` (`doki_operacje.duckdb`). Na liście są operacje z niezgodnością
z dokumentem, ze sporem w WMS albo z korektą. Widok sporu składa też krótki tekst dla przewoźnika do wysłania razem
z kolażem.
"""

import os
from collections.abc import Callable
from pathlib import Path

import duckdb

from api.adapters.db.polaczenie import SCIEZKA_BAZY, polacz, polacz_doki
from api.adapters.dok.klient import BladStacji, BrakPolaczenia, KlientModulu, adresy_modulow
from api.contexts_boundaries.doki_bc import synchronizacja_dokow as sync

TRWA = ("liczy", "zrodlo_zakonczone")
TYPY = {"PZ": "przyjęcie (PZ)", "WZ": "wydanie (WZ)"}


class BladDokow(Exception):
    """Błąd dla panelu: `status` HTTP i komunikat zrozumiały dla magazyniera."""

    def __init__(self, status: int, komunikat: str) -> None:
        super().__init__(komunikat)
        self.status, self.komunikat = status, komunikat


def widok_operacji(op: dict) -> dict:
    """Pola liczenia potrzebne ekranowi przy doku (bez szczegółów technicznych modułu)."""
    po = op.get("po_korekcie")
    return {
        "id_doku": op.get("id_doku"),
        "modul": op.get("modul"),
        "nr_operacji": op["nr_operacji"],
        "nr_dokumentu": op.get("nr_dokumentu"),
        "typ": op.get("typ"),
        "stan": op.get("stan"),
        "palety": op.get("palety"),
        "kartony": op.get("kartony"),
        "palety_wg_dokumentu": op.get("palety_wg_dokumentu"),
        "kartony_wg_dokumentu": op.get("kartony_wg_dokumentu"),
        "prog_niezgodnosci": op.get("prog_niezgodnosci"),
        "wynik": op.get("wynik"),
        "po_korekcie": po,
        "korekta": op.get("korekta"),
        "liczba_korekt": op.get("liczba_korekt", 0),
        "klatki": op.get("klatki"),
        "start": op.get("start"),
        "koniec": op.get("koniec"),
        "przerwane": op.get("przerwane"),
        "blad": op.get("blad"),
    }


class ZrodloDokow:
    """Moduły przy dokach i bazy serwera; w testach podmieniamy klienta modułu i ścieżki baz."""

    def __init__(
        self,
        adresy: list[str] | None = None,
        klient: Callable[[str], KlientModulu] = KlientModulu,
        baza: Path | None = None,
        baza_dokow: Path | None = None,
        katalog_dowodow: Path | None = None,
    ) -> None:
        self.adresy = adresy if adresy is not None else adresy_modulow()
        self.klient = klient
        self.baza = Path(baza or os.environ.get("GLAZUREX_BAZA_LICZEN_DOK") or SCIEZKA_BAZY)
        self.baza_dokow = baza_dokow
        self.katalog_dowodow = Path(katalog_dowodow or sync.katalog_dowodow())

    # --- moduły na żywo ---

    def _operacje_modulow(self) -> tuple[list[dict], list[str]]:
        operacje, niedostepne = [], []
        for adres in self.adresy:
            try:
                for op in self.klient(adres).operacje(200):
                    operacje.append(op | {"_adres": adres})
            except BrakPolaczenia:
                niedostepne.append(adres)
        return operacje, niedostepne

    def _adres_operacji(self, nr_operacji: str) -> str:
        operacje, niedostepne = self._operacje_modulow()
        trafione = sorted(
            (op for op in operacje if op["nr_operacji"] == nr_operacji), key=lambda o: o.get("start") or ""
        )
        if trafione:
            return trafione[-1]["_adres"]
        if niedostepne:
            raise BladDokow(503, "Moduł przy doku nie odpowiada. Sprawdź, czy ma prąd i sieć, i spróbuj za chwilę.")
        raise BladDokow(404, f"Żaden moduł przy doku nie liczył operacji {nr_operacji}.")

    def magazynierzy(self) -> list[str]:
        try:
            with polacz(self.baza) as con:
                return [r[0] for r in con.execute(
                    "SELECT DISTINCT id_magazyniera FROM wms_operacje WHERE id_magazyniera IS NOT NULL ORDER BY 1"
                ).fetchall()]  # fmt: skip
        except (FileNotFoundError, duckdb.Error):
            return []

    def powody(self) -> dict:
        for adres in self.adresy:
            try:
                return self.klient(adres).powody_korekty()
            except (BrakPolaczenia, BladStacji):
                continue
        return {}

    def doki(self) -> dict:
        operacje, niedostepne = self._operacje_modulow()
        wybrane: dict[int, dict] = {}
        for op in sorted(operacje, key=lambda o: o.get("start") or ""):
            if op.get("id_doku") is None:
                continue
            dok = int(op["id_doku"])
            obecna = wybrane.get(dok)
            if obecna is None or op.get("stan") in TRWA or obecna.get("stan") not in TRWA:
                wybrane[dok] = op
        return {
            "doki": [widok_operacji(wybrane[d]) for d in sorted(wybrane)],
            "niedostepne_moduly": len(niedostepne),
            "moduly": len(self.adresy),
        }

    def dok(self, id_doku: int, szczegoly: bool = True) -> dict:
        lista = self.doki()
        dok = next((d for d in lista["doki"] if d["id_doku"] == id_doku), None)
        if dok is None:
            komunikat = (
                f"Na doku {id_doku} moduł nie liczył jeszcze żadnej operacji."
                if not lista["niedostepne_moduly"]
                else f"Nie widać doku {id_doku}: część modułów nie odpowiada."
            )
            raise BladDokow(404, komunikat)
        return dok | ({"magazynierzy": self.magazynierzy(), "powody": self.powody()} if szczegoly else {})

    def podglad(self, nr_operacji: str) -> bytes:
        try:
            return self.klient(self._adres_operacji(nr_operacji)).podglad(nr_operacji)
        except BrakPolaczenia as blad:
            raise BladDokow(503, "Moduł przy doku nie odpowiada.") from blad
        except BladStacji as blad:
            raise BladDokow(blad.status or 502, blad.szczegol or "Moduł nie ma podglądu tej operacji.") from blad

    def korekta(self, nr_operacji: str, dane: dict) -> dict:
        try:
            wynik = self.klient(self._adres_operacji(nr_operacji)).korekta(nr_operacji, dane)
        except BrakPolaczenia as blad:
            raise BladDokow(
                503, "Moduł przy doku nie odpowiada. Korekta nie została zapisana, spróbuj za chwilę."
            ) from blad
        except BladStacji as blad:
            raise BladDokow(blad.status or 502, blad.szczegol or "Moduł nie przyjął korekty.") from blad
        return widok_operacji(wynik) | {"zapisana_korekta": wynik.get("zapisana_korekta")}

    # --- spory (dane na serwerze) ---

    def _korekty(self) -> dict[tuple[str, str], dict]:
        con = polacz_doki(self.baza_dokow, tylko_odczyt=True)
        if con is None:
            return {}
        with con:
            if not con.execute("SELECT 1 FROM duckdb_views() WHERE view_name = 'kolejka_dogrywania_dok'").fetchone():
                return {}
            kursor = con.execute(
                "SELECT modul, id_liczenia, kto, kiedy, palety, kartony, powod, opis_powodu, liczba_korekt"
                " FROM kolejka_dogrywania_dok"
            )
            kolumny = [k[0] for k in kursor.description]
            return {(r[0], r[1]): dict(zip(kolumny, r)) for r in kursor.fetchall()}

    def _liczenia(self, nr_operacji: str | None = None) -> list[dict]:
        if not self.baza.exists():
            raise BladDokow(503, "Serwer nie ma jeszcze bazy z liczeniami.")
        with polacz(self.baza) as con:
            if not con.execute("SELECT 1 FROM duckdb_tables() WHERE table_name = 'liczenia_dok'").fetchone():
                return []
            warunek = "WHERE l.n = 1" + (" AND l.nr_operacji = ?" if nr_operacji else "")
            kursor = con.execute(
                f"""
                SELECT l.*, o.data_czas_start, o.data_czas_koniec, o.id_przewoznika, p.nazwa AS przewoznik,
                       o.palety_wpisane, o.kartony_wpisane, o.id_magazyniera,
                       s.id_sporu, s.strona_zglaszajaca, s.data_zgloszenia, s.roznica_palet AS spor_roznica_palet,
                       s.roznica_kartonow AS spor_roznica_kartonow, s.wynik AS spor_wynik, s.kwota_noty_pln
                FROM (SELECT *, row_number() OVER (PARTITION BY nr_operacji ORDER BY koniec DESC, odebrano DESC) AS n
                      FROM liczenia_dok) l
                LEFT JOIN wms_operacje o USING (nr_operacji)
                LEFT JOIN wms_przewoznicy p USING (id_przewoznika)
                LEFT JOIN wms_spory s USING (nr_operacji)
                {warunek}
                """,
                [nr_operacji] if nr_operacji else [],
            )
            kolumny = [k[0] for k in kursor.description]
            return [dict(zip(kolumny, r)) for r in kursor.fetchall()]

    def _spor(self, lc: dict, korekty: dict) -> dict:
        korekta = korekty.get((lc["modul"], lc["id"]))
        palety = korekta["palety"] if korekta else lc["palety"]
        kartony = korekta["kartony"] if korekta else lc["kartony"]
        return {
            "nr_operacji": lc["nr_operacji"],
            "nr_dokumentu": lc["nr_dokumentu"],
            "typ": lc["typ"],
            "id_doku": lc["id_doku"],
            "data": lc["data_czas_start"].isoformat() if lc.get("data_czas_start") else None,
            "przewoznik": lc.get("przewoznik"),
            "id_przewoznika": lc.get("id_przewoznika"),
            "palety_wg_dokumentu": lc["palety_wg_dokumentu"],
            "kartony_wg_dokumentu": lc["kartony_wg_dokumentu"],
            "palety_licznik": lc["palety"],
            "kartony_licznik": lc["kartony"],
            "palety": palety,
            "kartony": kartony,
            "palety_wpisane": lc.get("palety_wpisane"),
            "kartony_wpisane": lc.get("kartony_wpisane"),
            "wynik_licznika": lc["wynik"],
            "prog_niezgodnosci": lc["prog_niezgodnosci"],
            "korekta": korekta,
            "spor_wms": (
                {
                    "id_sporu": lc["id_sporu"],
                    "strona_zglaszajaca": lc["strona_zglaszajaca"],
                    "data_zgloszenia": str(lc["data_zgloszenia"]) if lc.get("data_zgloszenia") else None,
                    "roznica_palet": lc["spor_roznica_palet"],
                    "roznica_kartonow": lc["spor_roznica_kartonow"],
                    "wynik": lc["spor_wynik"],
                    "kwota_noty_pln": lc["kwota_noty_pln"],
                }
                if lc.get("id_sporu")
                else None
            ),
            "przekroczenia": lc["przekroczenia"],
            "przekroczenia_zaliczone": lc["przekroczenia_zaliczone"],
            "sha256_kolazu": lc["sha256_kolazu"],
            "ma_kolaz": bool(lc.get("plik_kolazu_centralny"))
            and (self.katalog_dowodow / lc["plik_kolazu_centralny"]).exists(),
            "modul": lc["modul"],
            "koniec_liczenia": lc["koniec"].isoformat() if lc.get("koniec") else None,
            "wersja_modelu": lc["wersja_modelu"],
        }

    def spory(self) -> dict:
        korekty = self._korekty()
        wszystkie = [self._spor(lc, korekty) for lc in self._liczenia()]
        wybrane = [
            s
            for s in wszystkie
            if s["wynik_licznika"] == "niezgodnosc_do_potwierdzenia" or s["spor_wms"] or s["korekta"]
        ]
        wybrane.sort(key=lambda s: s["data"] or "", reverse=True)  # najnowsze najpierw,
        wybrane.sort(key=lambda s: s["wynik_licznika"] != "niezgodnosc_do_potwierdzenia")  # a niezgodności na górze
        return {"spory": wybrane, "policzone_operacje": len(wszystkie)}

    def spor(self, nr_operacji: str) -> dict:
        liczenia = self._liczenia(nr_operacji)
        if not liczenia:
            raise BladDokow(404, f"Serwer nie ma liczenia operacji {nr_operacji} (moduł mógł go jeszcze nie oddać).")
        s = self._spor(liczenia[0], self._korekty())
        return s | {"tekst_dla_przewoznika": tekst_dla_przewoznika(s)}

    def kolaz(self, nr_operacji: str) -> Path:
        liczenia = self._liczenia(nr_operacji)
        plik = liczenia[0].get("plik_kolazu_centralny") if liczenia else None
        sciezka = (self.katalog_dowodow / plik).resolve() if plik else None
        if sciezka is None or not sciezka.is_relative_to(self.katalog_dowodow.resolve()) or not sciezka.exists():
            raise BladDokow(404, "Serwer nie ma kolażu tej operacji.")
        return sciezka


def _sztuki(n: int | None, jeden: str, kilka: str, wiele: str) -> str:
    if n is None:
        return f"brak liczby {wiele}"
    m = abs(n)
    forma = jeden if m == 1 else kilka if m % 10 in (2, 3, 4) and m % 100 not in (12, 13, 14) else wiele
    return f"{n} {forma}"


def tekst_dla_przewoznika(s: dict) -> str:
    """Krótki opis do wysłania przewoźnikowi razem z kolażem (bez szczegółów technicznych)."""
    palety = lambda n: _sztuki(n, "paleta", "palety", "palet")  # noqa: E731
    kartony = lambda n: _sztuki(n, "karton", "kartony", "kartonów")  # noqa: E731
    data = (s.get("data") or "")[:10]
    zdania = [
        f"Dotyczy operacji {s['nr_operacji']}: {TYPY.get(s['typ'], s['typ'] or '')}"
        + (f" z dnia {data}" if data else "")
        + (f", dok {s['id_doku']}" if s.get("id_doku") is not None else "")
        + f", dokument {s['nr_dokumentu'] or 'bez numeru'}.",
        f"Według dokumentu: {palety(s['palety_wg_dokumentu'])} i {kartony(s['kartony_wg_dokumentu'])}.",
        f"Kamera nad bramą policzyła: {palety(s['palety_licznik'])} i {kartony(s['kartony_licznik'])}.",
    ]
    if s.get("korekta"):
        k = s["korekta"]
        zdania.append(f"Magazynier sprawdził nagranie i potwierdził: {palety(k['palety'])} i {kartony(k['kartony'])}.")
    zdania.append(
        "W załączniku kolaż zdjęć z chwil, w których kolejne sztuki przejeżdżały przez bramę, z datą i godziną na"
        f" każdym zdjęciu; {s['przekroczenia_zaliczone']} z nich (w zielonej ramce) składa się na wynik kamery."
        + (f" Skrót SHA-256 pliku kolażu: {s['sha256_kolazu']} (pozwala sprawdzić, że plik nie był zmieniany)."
           if s.get("sha256_kolazu") else "")
    )  # fmt: skip
    return " ".join(zdania)
