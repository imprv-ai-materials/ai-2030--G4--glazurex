"""API Glazurex S.A. (FastAPI): endpointy dla systemów firmy i funkcje Inngest pod `/api/inngest`.

Uruchomienie z katalogu głównego repozytorium: `poetry run pypyr start_api` (uvicorn, port 8101). Opis endpointów:
http://localhost:8101/docs. Funkcje Inngest są w `inngest_app.py`; SDK potrzebuje zmiennej `INNGEST_DEV`
(devcontainer) albo kluczy chmury Inngest, inaczej import tej aplikacji kończy się błędem.

Endpointy:
- `GET /segment/{id_czlonka}`: segment członka Club z ostatniego miesięcznego przeliczenia (`segmenty_historia`),
  z nazwą i krótkim opisem z zatwierdzonej karty (`marketing_bc/segment_czlonka.py`). Członek bez segmentu (szum,
  brak zakupów w 24 miesiącach, konto techniczne) dostaje 200 ze statusem i komunikatem, a nie błąd. Nieznany numer
  daje 404, numer w złym formacie 422, a brak przeliczenia albo baza zajęta zapisem 503 z nagłówkiem Retry-After.
- `GET /segmenty`: karty segmentów dla ekranu marketingu w `ui/` (`marketing_bc/karty_segmentow.py`): nazwa, opis,
  liczebność, AOV, marża, udział online, przykładowi klienci, lista do Mailo i wynik ostatniej kampanii (grupa z mailem
  wobec grupy kontrolnej, 14 dni) albo powód, dla którego go nie ma.
- `GET /segmenty/{kod}/lista.csv`: lista segmentu (np. S9) z ostatniego przeliczenia w formacie importu Mailo
  (`id_czlonka`, `segment`, `grupa`) jako plik do pobrania.
- `GET /kolejka?dzien=RRRR-MM-DD`: kolejka analityka na dzień (domyślnie najnowsza), 100 zgłoszeń w kolejności listy:
  typ, kwota, trzy powody, mini-graf powiązanych kont i ostatnia decyzja analityka (`ryzyko_bc/kolejka.py`). Bez p,
  oczekiwanej straty i oznaczenia eksploracji: te są tylko w bazie operacyjnej. `GET /kolejka/dni`: dni z kolejką.
- `POST /kolejka/{id_zdarzenia}/decyzja`: decyzja analityka (`oszustwo` albo `uczciwe`, powód) zapisana w
  `decyzje_analitykow` w `ryzyko_operacje.duckdb`; to etykiety do retreningu. Zajęta baza daje 503 z Retry-After.
- `POST /score`: ocena zdarzenia ryzyka na żywo (`ryzyko_bc/ocena.py`): cechy z Redis (stan konsumenta strumienia
  i migawka grafu), p aktywnej wersji modelu nadużyć z `ai/fraud_model/current.yaml`, decyzja z `ryzyko_bc/decyzja.py`
  (blokada, kolejka albo przepuść) i trzy powody prostym językiem. Gdy odpowiedź nie powstanie w 100 ms albo ocena się
  nie uda, decydują same reguły R05 i R14 z pola `reguly_trafione`, a zdarzenie trafia do kolejki. Redis musi działać
  (`poetry run pypyr start_strumien`) i mieć stan cech (`ryzyko_bc/strumien/`). Przy starcie API wczytuje model
  i parametry decyzji z glazurex.duckdb (`GLAZUREX_SCORE_ROZGRZEJ=0` wyłącza to rozgrzewanie).
"""

import asyncio
import os
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date, datetime
from typing import Annotated, Literal

import duckdb
import fastapi
import inngest.fast_api
from pydantic import BaseModel, Field

from api import inngest_app
from api.contexts_boundaries.marketing_bc import karty_segmentow as ks
from api.contexts_boundaries.marketing_bc import segment_czlonka as sc
from api.contexts_boundaries.ryzyko_bc import kolejka as kol
from api.contexts_boundaries.ryzyko_bc import ocena

WZOR_ID_CZLONKA = r"^C\d{7}$"
WZOR_KODU_SEGMENTU = r"^S\d{1,3}$"


@asynccontextmanager
async def start_api(app: fastapi.FastAPI):
    """Przed pierwszym zapytaniem: model nadużyć, parametry decyzji i jedno próbne zdarzenie (POST /score)."""
    if os.environ.get("GLAZUREX_SCORE_ROZGRZEJ", "1") == "1":
        await asyncio.to_thread(ocena.SERWIS.rozgrzej)
    yield


app = fastapi.FastAPI(
    title="Glazurex API",
    description="Endpointy dla systemów Glazurex S.A. i funkcje Inngest (zadania w tle).",
    lifespan=start_api,
)
inngest.fast_api.serve(app, inngest_app.klient, inngest_app.FUNKCJE)


class SegmentOdpowiedz(BaseModel):
    id_czlonka: str = Field(examples=["C0000004"])
    status: str = Field(description="przypisany, szum, nieaktywny albo konto_techniczne")
    segment: str | None = Field(description="kod segmentu, np. S9; brak dla członka bez segmentu")
    nazwa: str | None = Field(description="nazwa z zatwierdzonej karty segmentu")
    opis: str | None = Field(description="krótki opis: pierwsze zdanie opisu z karty")
    karta_zatwierdzona: bool
    stan_na: date = Field(description="dzień danych ostatniego przeliczenia (ostatni dzień miesiąca)")
    data_przypisania: datetime | None = Field(description="kiedy model przypisał segment (czas lokalny)")
    wersja_modelu: str | None
    status_w_club: str | None = Field(description="status konta w Club w dniu eksportu danych")
    komunikat: str


class Blad(BaseModel):
    detail: str


def zrodlo_segmentow() -> sc.ZrodloSegmentow:
    return sc.ZrodloSegmentow()


@app.get(
    "/segment/{id_czlonka}",
    response_model=SegmentOdpowiedz,
    responses={404: {"model": Blad}, 503: {"model": Blad}},
    summary="Segment członka Glazurex Club",
    tags=["segmentacja"],
)
def segment(
    id_czlonka: Annotated[str, fastapi.Path(pattern=WZOR_ID_CZLONKA, description="numer członka, np. C0000004")],
    zrodlo: Annotated[sc.ZrodloSegmentow, fastapi.Depends(zrodlo_segmentow)],
) -> SegmentOdpowiedz:
    try:
        return SegmentOdpowiedz(**asdict(zrodlo.czlonek(id_czlonka)))
    except sc.NieznanyCzlonek as blad:
        raise fastapi.HTTPException(status_code=404, detail=str(blad)) from blad
    except sc.SegmentyNiedostepne as blad:
        raise _niedostepne(blad) from blad


def _niedostepne(blad: sc.SegmentyNiedostepne) -> fastapi.HTTPException:
    naglowki = {"Retry-After": str(blad.ponow_po)} if blad.ponow_po else None
    return fastapi.HTTPException(status_code=503, detail=str(blad), headers=naglowki)


# --------------------------------------------------------------------------------------------------------------------
# Karty segmentów dla marketingu
# --------------------------------------------------------------------------------------------------------------------


class Miary(BaseModel):
    aov_netto: float | None = Field(description="średnia wartość jednej transakcji netto w oknie, zł")
    marza_pct: float | None = Field(description="marża / wartość netto zakupów, %")
    marza_na_czlonka: float | None = Field(description="marża w oknie na członka, zł")
    online_pct: float | None = Field(description="udział e-sklepu w wartości netto zakupów, %")


class Lista(BaseModel):
    czlonkowie: int
    testowa: int = Field(description="członkowie do wysyłki")
    kontrolna: int = Field(description="członkowie grupy kontrolnej (bez maila)")
    gotowa: bool = Field(description="czy każdy członek ma wylosowaną grupę")
    adres: str = Field(description="ścieżka pliku CSV w tym API")


class Klient(BaseModel):
    id_czlonka: str
    zakupy: int
    sredni_koszyk: float | None
    online_pct: float
    dni_od_zakupu: int
    glowna_kategoria: str
    glowna_kategoria_pct: float


class Kampania(BaseModel):
    id_kampanii: str
    tytul: str
    temat: str
    data_wysylki: date


class GrupaKampanii(BaseModel):
    czlonkowie: int
    kupujacy: int
    kupujacy_pct: float
    marza_na_czlonka: float
    maile: int | None = Field(default=None, description="wysłane maile (tylko grupa z mailem)")


class Roznica(BaseModel):
    wartosc: float
    ci95: list[float] = Field(description="przedział 95%: [dolna, górna]")


class WynikKampanii(BaseModel):
    status: Literal["wynik", "brak_wyniku"]
    okno_dni: int
    kampania: Kampania | None
    kod_powodu: str | None = None
    powod: str | None = None
    z_mailem: GrupaKampanii | None = None
    kontrolna: GrupaKampanii | None = None
    roznica_marzy_na_czlonka: Roznica | None = None
    roznica_kupujacych_pkt: Roznica | None = None
    wypisy_na_1000_maili: float | None = None
    werdykt: Literal["wzrost", "spadek", "brak_pewnej_roznicy"] | None = None


class KartaSegmentu(Miary):
    kod: str = Field(examples=["S9"])
    numer: int
    nazwa: str | None = Field(description="nazwa z zatwierdzonej karty; brak, gdy karta nie przeszła weryfikacji")
    opis: str | None
    karta_zatwierdzona: bool
    czlonkowie: int
    udzial_w_kupujacych_pct: float
    lista: Lista
    przykladowi_klienci: list[Klient]
    ostatnia_kampania: WynikKampanii


class KartySegmentow(BaseModel):
    stan_na: date
    przeliczono: datetime
    wersja_modelu: str
    okno_miesiecy: int
    okno_kampanii_dni: int
    grupa_kontrolna_pct: float
    polityka_wysylki: str
    czlonkowie_club: int
    kupujacy_w_oknie: int
    szum: int
    srednio_w_club: Miary
    segmenty: list[KartaSegmentu]


def zrodlo_kart() -> ks.ZrodloKart:
    return ks.ZrodloKart()


@app.get(
    "/segmenty",
    response_model=KartySegmentow,
    responses={503: {"model": Blad}},
    summary="Karty segmentów dla marketingu",
    tags=["segmentacja"],
)
def segmenty(zrodlo: Annotated[ks.ZrodloKart, fastapi.Depends(zrodlo_kart)]) -> dict:
    try:
        return zrodlo.karty()
    except sc.SegmentyNiedostepne as blad:
        raise _niedostepne(blad) from blad


@app.get(
    "/segmenty/{kod}/lista.csv",
    response_class=fastapi.Response,
    responses={200: {"content": {"text/csv": {}}}, 404: {"model": Blad}, 503: {"model": Blad}},
    summary="Lista segmentu do importu w Mailo (CSV)",
    tags=["segmentacja"],
)
def lista_segmentu(
    kod: Annotated[str, fastapi.Path(pattern=WZOR_KODU_SEGMENTU, description="kod segmentu, np. S9")],
    zrodlo: Annotated[ks.ZrodloKart, fastapi.Depends(zrodlo_kart)],
) -> fastapi.Response:
    try:
        nazwa, tresc = zrodlo.lista(kod)
    except ks.NieznanySegment as blad:
        raise fastapi.HTTPException(status_code=404, detail=str(blad)) from blad
    except sc.SegmentyNiedostepne as blad:
        raise _niedostepne(blad) from blad
    return fastapi.Response(
        content=tresc,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nazwa}"'},
    )


# --------------------------------------------------------------------------------------------------------------------
# Ocena zdarzenia ryzyka na żywo
# --------------------------------------------------------------------------------------------------------------------


def serwis_oceny() -> ocena.Serwis:
    return ocena.SERWIS


@app.post(
    "/score",
    response_model=ocena.OcenaOdpowiedz,
    summary="Decyzja o zdarzeniu ryzyka (blokada, kolejka, przepuść) z trzema powodami",
    tags=["nadużycia"],
)
async def score(
    zdarzenie: ocena.ZdarzenieDoOceny,
    serwis: Annotated[ocena.Serwis, fastapi.Depends(serwis_oceny)],
) -> dict:
    return await serwis.ocen(zdarzenie)


# --------------------------------------------------------------------------------------------------------------------
# Kolejka analityka ryzyka
# --------------------------------------------------------------------------------------------------------------------


class WezelGrafu(BaseModel):
    id: str = Field(description="konto (K…, C…) albo obiekt z przedrostkiem rodzaju, np. urzadzenie:D…")
    rodzaj: str = Field(description="konto, urzadzenie, karta, telefon, adres albo paczkomat")
    zdarzenie: bool = Field(description="konto, którego dotyczy zgłoszenie")
    etykieta: bool = Field(description="konto z potwierdzonym nadużyciem sprzed dnia zdarzenia")


class GrafPowiazan(BaseModel):
    wezly: list[WezelGrafu]
    krawedzie: list[list[str]] = Field(description="pary [konto, obiekt]")
    obciete: bool = Field(description="czy pokazano tylko część powiązań (najwyżej 8 obiektów i 5 kont na obiekt)")


class DecyzjaAnalityka(BaseModel):
    analityk: str
    kiedy: datetime
    decyzja: Literal["oszustwo", "uczciwe"]
    powod: str | None


class Zgloszenie(BaseModel):
    pozycja: int
    id_zdarzenia: str
    typ_zdarzenia: str
    rodzaj_zdarzenia: str | None
    kwota_pln: float | None
    metoda_platnosci: str | None
    czas_lokalny: datetime
    powody: list[str] = Field(description="trzy powody prostym językiem")
    graf: GrafPowiazan
    decyzja: DecyzjaAnalityka | None = Field(description="ostatnia decyzja analityka, jeśli już jest")


class Analityk(BaseModel):
    id_analityka: str
    imie: str


class KolejkaDnia(BaseModel):
    dzien: date
    zbudowano: datetime
    zdecydowane: int
    zgloszenia: list[Zgloszenie]
    analitycy: list[Analityk]


class DzienKolejki(BaseModel):
    dzien: date
    zgloszenia: int
    zdecydowane: int


class NowaDecyzja(BaseModel):
    analityk: str = Field(pattern=r"^A\d+$", examples=["A1"])
    decyzja: Literal["oszustwo", "uczciwe"]
    powod: str | None = Field(default=None, max_length=500, description="krótko: co przesądziło")


class ZapisanaDecyzja(DecyzjaAnalityka):
    id_decyzji: int
    id_zdarzenia: str
    dzien_kolejki: date


def zrodlo_kolejki() -> kol.ZrodloKolejki:
    return kol.ZrodloKolejki()


def _blad_kolejki(blad: Exception) -> fastapi.HTTPException:
    if isinstance(blad, kol.BrakKolejki):
        return fastapi.HTTPException(status_code=404, detail=str(blad))
    if isinstance(blad, ValueError):
        return fastapi.HTTPException(status_code=422, detail=str(blad))
    return fastapi.HTTPException(
        status_code=503,
        detail="Baza kolejki jest chwilowo zajęta (zapis innego procesu). Spróbuj za kilka sekund.",
        headers={"Retry-After": "5"},
    )


@app.get(
    "/kolejka",
    response_model=KolejkaDnia,
    responses={404: {"model": Blad}, 503: {"model": Blad}},
    summary="Kolejka analityka ryzyka na dzień",
    tags=["nadużycia"],
)
def kolejka_dnia(
    zrodlo: Annotated[kol.ZrodloKolejki, fastapi.Depends(zrodlo_kolejki)],
    dzien: Annotated[
        date | None, fastapi.Query(description="dzień kolejki (czas lokalny); domyślnie najnowszy")
    ] = None,
) -> dict:
    try:
        return zrodlo.kolejka(dzien)
    except (kol.BrakKolejki, duckdb.IOException) as blad:
        raise _blad_kolejki(blad) from blad


@app.get("/kolejka/dni", response_model=list[DzienKolejki], summary="Dni z kolejką analityka", tags=["nadużycia"])
def dni_kolejki(zrodlo: Annotated[kol.ZrodloKolejki, fastapi.Depends(zrodlo_kolejki)]) -> list[dict]:
    try:
        return zrodlo.dni()
    except duckdb.IOException as blad:
        raise _blad_kolejki(blad) from blad


@app.post(
    "/kolejka/{id_zdarzenia}/decyzja",
    response_model=ZapisanaDecyzja,
    status_code=201,
    responses={404: {"model": Blad}, 422: {"model": Blad}, 503: {"model": Blad}},
    summary="Decyzja analityka o zgłoszeniu z kolejki (etykieta do retreningu)",
    tags=["nadużycia"],
)
def decyzja_analityka(
    id_zdarzenia: Annotated[str, fastapi.Path(pattern=r"^E\d+$", description="numer zdarzenia, np. E01302381")],
    nowa: NowaDecyzja,
    zrodlo: Annotated[kol.ZrodloKolejki, fastapi.Depends(zrodlo_kolejki)],
) -> dict:
    try:
        return zrodlo.zapisz(id_zdarzenia, nowa.analityk, nowa.decyzja, nowa.powod)
    except (kol.BrakKolejki, ValueError, duckdb.IOException) as blad:
        raise _blad_kolejki(blad) from blad
