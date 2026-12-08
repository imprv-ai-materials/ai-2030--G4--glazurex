"""Ocena jednego zdarzenia na żywo (POST /score w api/api/main.py): cechy z Redis, p modelu, decyzja i trzy powody.

1. **Cechy** liczy ta sama logika co konsument strumienia (`strumien/stan.py`, `strumien/konsument.py`), jednym
   potokiem Redis: liczniki prędkości i historia konta ze stanu, który zapisuje konsument, oraz cechy grafu z ostatniej
   migawki grafu w tle. API tylko czyta stan; dopisuje go konsument, gdy zdarzenie przejdzie przez strumień.
2. **Model**: aktywna wersja z `ai/fraud_model/current.yaml` przez kontrakt `ai/fraud_model/base.py` (`Model.wczytaj`,
   `priorytet`, `wplyw_cech`); tylko wersja, której priorytet to prawdopodobieństwo (`PRAWDOPODOBIENSTWO`).
3. **Decyzja**: `decyzja.decyduj_jedno` z progami K / (L + K) i warunkiem kosztu przeglądu (`parametry.py`); kolejka
   przyjmuje najwyżej `kolejka_dziennie` (95) zdarzeń dnia w kolejności przyjścia (licznik `ryzyko:kolejka:{dzień}`).
4. **Powody**: trzy cechy o największym wkładzie w wynik (`powody.py`).

Limit czasu: ocena biegnie w puli wątków; jeśli nie skończy się w 100 ms od wejścia do endpointu (z zapasem 5 ms na
wysłanie odpowiedzi) albo skończy się błędem, endpoint zwraca decyzję samych reguł R05 i R14 (blokada, gdy któraś
trafiła) i oznacza zdarzenie do kolejki analityka. Reguły liczy bramka płatności przed wywołaniem API i podaje je
w polu `reguly_trafione`; czarnej listy R14 nie ma w danych, więc API ich samo nie liczy. Model nigdy ich nie dostaje.
"""

import asyncio
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime
from functools import partial
from typing import Any, Literal

import pandas as pd
from pydantic import BaseModel, Field

from api.contexts_boundaries.ryzyko_bc import powody as pw
from api.contexts_boundaries.ryzyko_bc.decyzja import decyduj_jedno, progi_blokady, progi_kolejki
from api.contexts_boundaries.ryzyko_bc.parametry import ParametryDecyzji
from api.contexts_boundaries.ryzyko_bc.strumien import stan
from api.contexts_boundaries.ryzyko_bc.strumien.konsument import (
    CECHY_ONLINE,
    GRAF_MIGAWKA,
    cechy_grafu_z_odczytow,
    zaplanuj_graf,
)
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import chwila, lokalny_z_utc

LIMIT_S = 0.100
ZAPAS_S = 0.005  # na zbudowanie i wysłanie odpowiedzi po ocenie
KOLEJKA_DNIA = "ryzyko:kolejka:"
# Ocena to głównie kod Pythona (pandas, przygotowanie wejścia), który trzyma blokadę interpretera (GIL), więc więcej
# wątków nie przyspiesza, a tylko wydłuża każdą ocenę (docs/c2_latencja.md). Równoległość dają procesy uvicorn.
WATKI = 2
PONOW_BUDOWE_S = 30
# Opisy reguł z data/docs/reguly_RULES-22.md (deklaracja dokumentu z 2022 roku).
REGULY_AWARYJNE = {
    "R05": "co najmniej 3 odmowy autoryzacji z tego urządzenia w ciągu 60 minut",
    "R14": "karta, e-mail albo urządzenie na czarnej liście",
}


# ----------------------------------------------------------------------------- wejście i wyjście


class ZdarzenieDoOceny(BaseModel):
    """Zdarzenie ryzyka w chwili decyzji: pola, które znają e-sklep, Club i bramka płatności."""

    id_zdarzenia: str = Field(examples=["E01000123"])
    typ_zdarzenia: Literal["zamowienie", "zwrot", "punkty"]
    data_czas_utc: datetime = Field(description="chwila zdarzenia w UTC (jak ryzyko_zdarzenia.data_czas_utc)")
    id_zrodla: str = Field(description="numer zamówienia, zwrotu albo operacji punktowej", examples=["Z1014000"])
    kwota_pln: float = Field(description="kwota brutto albo wartość punktów (0,05 zł za punkt)")
    id_konta: str | None = Field(default=None, description="konto e-sklepu (zamówienie, zwrot)")
    id_czlonka: str | None = Field(default=None, description="członek Glazurex Club")
    rodzaj_zdarzenia: str | None = Field(
        default=None, description="przy operacji punktowej: wymiana, polecenie albo opinia; inaczej jak typ"
    )
    metoda_platnosci: str | None = None
    id_urzadzenia: str | None = None
    id_adresu_dostawy: str | None = None
    typ_adresu_dostawy: str | None = Field(default=None, description="np. dom, firma, paczkomat")
    id_karty: str | None = Field(default=None, description="skrót karty płatniczej zamówienia")
    zalozenie_konta: date | None = Field(
        default=None, description="założenie konta e-sklepu albo rejestracja w Club (kartoteka)"
    )
    konto_grafu: str | None = Field(
        default=None, description="konto w grafie powiązań; domyślnie konto e-sklepu, a przy punktach członek"
    )
    zalozenie_konta_grafu: date | None = None
    reguly_trafione: list[str] = Field(
        default_factory=list, description="reguły RULES-22 policzone przez bramkę; tylko do trybu awaryjnego"
    )

    def wiadomosc(self) -> dict:
        """Zdarzenie w kształcie wiadomości strumienia (`strumien/wiadomosci.py`)."""
        utc = self.data_czas_utc
        if utc.tzinfo is not None:
            utc = utc.astimezone(UTC).replace(tzinfo=None)
        typ = self.typ_zdarzenia
        konto = self.id_czlonka if typ == "punkty" else self.id_konta
        return {
            "wiadomosc": "zdarzenie",
            "id_zdarzenia": self.id_zdarzenia,
            "czas": lokalny_z_utc(utc.isoformat()),
            "data_czas_utc": utc.isoformat(),
            "typ_zdarzenia": typ,
            "rodzaj_zdarzenia": self.rodzaj_zdarzenia or typ,
            "konto": konto,
            "id_czlonka": self.id_czlonka,
            "id_zrodla": self.id_zrodla,
            "id_urzadzenia": self.id_urzadzenia,
            "id_adresu_dostawy": self.id_adresu_dostawy,
            "typ_adresu_dostawy": self.typ_adresu_dostawy,
            "kwota_pln": self.kwota_pln,
            "metoda_platnosci": self.metoda_platnosci,
            "zalozenie_konta": None if self.zalozenie_konta is None else self.zalozenie_konta.isoformat(),
            "konto_grafu": self.konto_grafu or konto,
            "zalozenie_konta_grafu": (
                None if self.zalozenie_konta_grafu is None else self.zalozenie_konta_grafu.isoformat()
            ),
            "id_karty": self.id_karty,
        }


class Powod(BaseModel):
    cecha: str = Field(description="cecha modelu albo reguła (tryb awaryjny)")
    wartosc: Any = None
    wplyw: float | None = Field(default=None, description="wkład w surowy wynik modelu (logit); dodatni = ryzyko")
    kierunek: str | None = None
    tekst: str


class OcenaOdpowiedz(BaseModel):
    id_zdarzenia: str
    decyzja: Literal["blokada", "kolejka", "przepusc"]
    zrodlo: Literal["model", "reguly_r05_r14"] = Field(description="model albo tryb awaryjny: same reguły R05 i R14")
    do_kolejki: bool = Field(description="czy zdarzenie trafia do przeglądu analityka")
    p: float | None = Field(default=None, description="prawdopodobieństwo nadużycia z aktywnej wersji modelu")
    wersja_modelu: str | None = None
    progi: dict[str, float] | None = Field(
        default=None, description="progi p dla typu zdarzenia: blokada (K / (L + K)) i kolejka (koszt przeglądu)"
    )
    powody: list[str] = Field(description="trzy powody prostym językiem")
    powody_szczegoly: list[Powod]
    cechy: dict[str, Any] | None = None
    czas_lokalny: datetime | None = None
    migawka_grafu: datetime | None = Field(default=None, description="chwila migawki grafu, z której są cechy grafu")
    czas_ms: float = Field(description="czas obsługi w endpoincie")
    czasy_ms: dict[str, float] | None = Field(default=None, description="cechy, model, decyzja i powody")
    uwagi: str | None = None


# ----------------------------------------------------------------------------- ocena


def odpowiedz_awaryjna(z: ZdarzenieDoOceny, przyczyna: str) -> dict:
    """Decyzja samych reguł R05 i R14 (blokada, gdy któraś trafiła), zdarzenie zawsze oznaczone do kolejki."""
    trafione = [r for r in REGULY_AWARYJNE if r in z.reguly_trafione]
    szczegoly = [
        {
            "cecha": r,
            "wartosc": r in trafione,
            "tekst": f"reguła {r} {'trafiła' if r in trafione else 'nie trafiła'}: {opis}",
        }
        for r, opis in REGULY_AWARYJNE.items()
    ]
    szczegoly.append(
        {
            "cecha": "limit_czasu",
            "wartosc": przyczyna,
            "tekst": "model nie odpowiedział na czas, więc decydują same reguły R05 i R14, a zdarzenie trafia do "
            "przeglądu analityka",
        }
    )
    return {
        "id_zdarzenia": z.id_zdarzenia,
        "decyzja": "blokada" if trafione else "kolejka",
        "zrodlo": "reguly_r05_r14",
        "do_kolejki": True,
        "powody": [s["tekst"] for s in szczegoly],
        "powody_szczegoly": szczegoly,
        "uwagi": przyczyna,
    }


def _modul_aktywnego(wersja: str | None):
    from api.ai.fraud_model.aktywny import BrakAktywnegoModelu, aktywna_wersja, daje_prawdopodobienstwo, modul_wersji

    wersja = wersja or aktywna_wersja()
    modul = modul_wersji(wersja)
    if not daje_prawdopodobienstwo(modul):
        raise BrakAktywnegoModelu(f"{wersja}: priorytet nie jest prawdopodobieństwem, progi decyzji nie działają.")
    return wersja, modul


class Ocena:
    """Ocena zdarzeń jednym modelem i jednym zestawem parametrów decyzji (tworzona raz, przy starcie API)."""

    def __init__(
        self,
        r,
        model=None,
        wersja: str | None = None,
        par: ParametryDecyzji | None = None,
        limit_s: float = LIMIT_S,
        opoznienie_s: float = 0.0,
        watki: int = WATKI,
        pomijaj_spoznione: bool = True,
    ):
        self.r = r
        if model is None:
            wersja, modul = _modul_aktywnego(wersja)
            model = modul.Model.wczytaj()
        self.model = model
        self.wersja = wersja or type(model).__name__
        self.kolumny = tuple(model.LICZBOWE) + tuple(model.KATEGORIE)
        brak = sorted(set(self.kolumny) - set(CECHY_ONLINE))
        if brak:
            raise ValueError(f"API nie liczy cech {brak}, których potrzebuje model {self.wersja}.")
        if par is None:
            from api.adapters.db.polaczenie import polacz
            from api.contexts_boundaries.ryzyko_bc.parametry import parametry_decyzji

            con = polacz()
            try:
                par = parametry_decyzji(con)
            finally:
                con.close()
        self.par = par
        self.progi = {t: {"blokada": progi_blokady(par)[t], "kolejka": progi_kolejki(par)[t]} for t in par.l_pln}
        self.limit_s = limit_s
        self.opoznienie_s = opoznienie_s  # tylko do sprawdzianu trybu awaryjnego (GLAZUREX_SCORE_OPOZNIENIE_MS)
        # Ocena, której endpoint już nie czeka (odpowiedział trybem awaryjnym), przerywa pracę zamiast zajmować CPU.
        self.pomijaj_spoznione = pomijaj_spoznione
        self.pula = ThreadPoolExecutor(max_workers=watki, thread_name_prefix="ocena")

    def cechy(self, w: dict) -> tuple[dict, int | None]:
        """Cechy zdarzenia ze stanu w Redis (jeden potok, drugi tylko przy próbach płatności albo poleceniach)."""
        potok = stan.Potok(self.r)
        stan.zaplanuj_odczyty(potok, [w])
        zaplanuj_graf(potok, [w])
        potok.dodaj(0, "migawka", "get", GRAF_MIGAWKA)
        odczyty = potok.wykonaj(1)
        cechy = stan.dokoncz(self.r, [w], odczyty)[0]
        cechy.update(cechy_grafu_z_odczytow([w], odczyty)[0])
        migawka = odczyty[0]["migawka"]
        return cechy, None if migawka is None else int(migawka)

    def _sprawdz_termin(self, termin: float | None) -> None:
        if self.pomijaj_spoznione and termin is not None and time.perf_counter() > termin:
            raise TimeoutError("ocena spóźniona: endpoint odpowiedział już trybem awaryjnym")

    def ocen(self, z: ZdarzenieDoOceny, rezerwuj_kolejke: bool = True, termin: float | None = None) -> dict:
        """Pełna ocena (biegnie w wątku puli); po `termin` przerywa przed kolejnym etapem."""
        start = time.perf_counter()
        self._sprawdz_termin(termin)
        if self.opoznienie_s:
            time.sleep(self.opoznienie_s)
        w = z.wiadomosc()
        cechy, migawka = self.cechy(w)
        t_cechy = time.perf_counter()
        self._sprawdz_termin(termin)

        wejscie = pd.DataFrame([{k: cechy[k] for k in self.kolumny}], index=pd.Index([z.id_zdarzenia]))
        p = float(self.model.priorytet(wejscie).iloc[0])
        try:
            wplyw = self.model.wplyw_cech(wejscie).iloc[0].to_dict()
        except NotImplementedError:
            wplyw = None
        t_model = time.perf_counter()

        typ = z.typ_zdarzenia
        decyzja = decyduj_jedno(p, typ, self.par)
        uwagi = None
        self._sprawdz_termin(termin)  # spóźniona ocena nie zajmuje miejsca w kolejce dnia
        if decyzja == "kolejka" and rezerwuj_kolejke:
            klucz = KOLEJKA_DNIA + chwila(w["czas"]).date().isoformat()
            p_redis = self.r.pipeline(transaction=False)
            p_redis.incr(klucz)
            p_redis.expire(klucz, 3 * 86_400)
            zajete = p_redis.execute()[0]
            if zajete > self.par.kolejka_dziennie:
                decyzja = decyduj_jedno(p, typ, self.par, kolejka_pelna=True)
                uwagi = (
                    f"kolejka na ten dzień jest pełna ({self.par.kolejka_dziennie} zdarzeń), zdarzenie przepuszczone"
                )
        t_decyzja = time.perf_counter()

        szczegoly = pw.trzy_powody(cechy, wplyw, decyzja)
        t_powody = time.perf_counter()
        return {
            "id_zdarzenia": z.id_zdarzenia,
            "decyzja": decyzja,
            "zrodlo": "model",
            "do_kolejki": decyzja == "kolejka",
            "p": p,
            "wersja_modelu": self.wersja,
            "progi": self.progi[typ],
            "powody": [s["tekst"] for s in szczegoly],
            "powody_szczegoly": szczegoly,
            "cechy": {k: cechy[k] for k in self.kolumny},
            "czas_lokalny": chwila(w["czas"]).to_pydatetime(),
            "migawka_grafu": None if migawka is None else chwila(migawka).to_pydatetime(),
            "czasy_ms": {
                "cechy": round(1000 * (t_cechy - start), 2),
                "model": round(1000 * (t_model - t_cechy), 2),
                "decyzja": round(1000 * (t_decyzja - t_model), 2),
                "powody": round(1000 * (t_powody - t_decyzja), 2),
            },
            "uwagi": uwagi,
        }

    async def ocen_z_limitem(self, z: ZdarzenieDoOceny, start: float | None = None) -> dict:
        """Ocena z limitem 100 ms od `start`; po przekroczeniu albo błędzie decyzja samych reguł R05 i R14."""
        start = time.perf_counter() if start is None else start
        termin = start + self.limit_s - ZAPAS_S
        petla = asyncio.get_running_loop()
        try:
            zadanie = petla.run_in_executor(self.pula, partial(self.ocen, z, termin=termin))
            wynik = await asyncio.wait_for(zadanie, timeout=max(termin - time.perf_counter(), 0))
        except TimeoutError:
            wynik = odpowiedz_awaryjna(z, f"przekroczony limit {round(1000 * self.limit_s)} ms")
        except Exception as blad:  # błąd Redis, modelu albo danych zdarzenia: decyzja nie może czekać
            wynik = odpowiedz_awaryjna(z, f"błąd oceny: {type(blad).__name__}: {blad}")
        wynik["czas_ms"] = round(1000 * (time.perf_counter() - start), 2)
        return wynik


# ----------------------------------------------------------------------------- serwis w API


class Serwis:
    """Ocena tworzona raz (przy starcie API); dopóki jej nie ma, endpoint odpowiada trybem awaryjnym."""

    def __init__(self, fabryka=None):
        self.fabryka = fabryka or self._domyslna
        self.ocena: Ocena | None = None
        self.blad: str | None = None
        self._ostatnia_proba = 0.0
        self._zamek = threading.Lock()

    @staticmethod
    def _domyslna() -> Ocena:
        from api.adapters.strumien import redis_cechy

        opoznienie_ms = float(os.environ.get("GLAZUREX_SCORE_OPOZNIENIE_MS", "0"))
        return Ocena(
            redis_cechy.polacz(),
            opoznienie_s=opoznienie_ms / 1000,
            watki=int(os.environ.get("GLAZUREX_SCORE_WATKI", WATKI)),
            pomijaj_spoznione=os.environ.get("GLAZUREX_SCORE_POMIJAJ_SPOZNIONE", "1") == "1",
        )

    def zbuduj(self) -> Ocena | None:
        """Tworzy ocenę (model, parametry z glazurex.duckdb, Redis); błąd zapamiętuje zamiast go rzucać."""
        with self._zamek:
            if self.ocena is not None:
                return self.ocena
            self._ostatnia_proba = time.monotonic()
            try:
                self.ocena = self.fabryka()
                self.blad = None
            except Exception as blad:
                self.blad = f"{type(blad).__name__}: {blad}"
            return self.ocena

    def rozgrzej(self) -> None:
        """Tworzy ocenę i liczy jedno próbne zdarzenie (pierwsze wywołanie modelu i pandas trwa dłużej)."""
        ocena = self.zbuduj()
        if ocena is None:
            return
        proba = ZdarzenieDoOceny(
            id_zdarzenia="rozgrzewka",
            typ_zdarzenia="zamowienie",
            data_czas_utc=datetime(2026, 4, 1, 10),
            id_zrodla="rozgrzewka",
            kwota_pln=100.0,
            id_konta="rozgrzewka",
            metoda_platnosci="karta",
            id_urzadzenia="rozgrzewka",
        )
        try:
            for _ in range(3):
                ocena.ocen(proba, rezerwuj_kolejke=False)
        except Exception as blad:
            self.blad = f"rozgrzewka: {type(blad).__name__}: {blad}"

    async def ocen(self, z: ZdarzenieDoOceny) -> dict:
        start = time.perf_counter()
        ocena = self.ocena
        if ocena is None:
            if time.monotonic() - self._ostatnia_proba > PONOW_BUDOWE_S:
                self._ostatnia_proba = time.monotonic()
                threading.Thread(target=self.zbuduj, daemon=True).start()
            wynik = odpowiedz_awaryjna(z, f"ocena modelem jeszcze niedostępna ({self.blad or 'trwa start'})")
            wynik["czas_ms"] = round(1000 * (time.perf_counter() - start), 2)
            return wynik
        return await ocena.ocen_z_limitem(z, start)


SERWIS = Serwis()
