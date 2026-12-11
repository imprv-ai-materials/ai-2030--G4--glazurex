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
- `GET /kontroler/plytki?dzien=RRRR-MM-DD`: płytki dnia, które stacja na sortowni skierowała do kontrolera, z werdyktem
  modelu i obowiązującą decyzją kontrolera (`jakosc_bc/kontroler.py`); `GET /kontroler/dni`: dni z płytkami;
  `GET /kontroler/plytki/{stacja}/{id}/zdjecie` i `.../gradcam`: zdjęcie i zdjęcie z mapą uwagi.
- `POST /kontroler/plytki/{stacja}/{id}/korekta`: kliknięcie kontrolera (`ok`, pięć wad z instrukcji albo
  `inna_wada`) jako nowy wiersz `korekty_kontrolera` w `jakosc_operacje.duckdb`. Obowiązuje ostatnie kliknięcie
  (widok `kolejka_dogrywania`, z którego douczanie modelu bierze etykiety).
- `GET /jakosc/raport?dzien=…&dzien_audytu=…`: raport dla kierownika jakości. Zawiera płytki do kontrolera w każdej
  godzinie zmiany wobec limitu z `zalozenia.yaml`, korekty kontrolerów oraz wady krytyczne zatrzymane na sortowni
  według audytu wyjściowego MES (1, 7 i 30 dni).
- `GET /doki`: stan każdego doku z modułów przy dokach (`doki_bc/ekran.py`): operacja, która trwa (albo ostatnia),
  licznik palet i kartonów, dokument, ostatnia korekta; `GET /doki/{id_doku}`: jeden dok z listą magazynierów
  i powodów korekty; `GET /doki/operacje/{nr}/podglad`: ostatnia klatka z ramkami i identyfikatorami (JPEG z modułu);
  `POST /doki/operacje/{nr}/korekta`: korekta magazyniera (nowa liczba palet i kartonów, powód, kto) zapisana na
  module razem z paczką do dogrywania danych (klip, klatki).
- `GET /spory`: operacje z niezgodnością z dokumentem, ze sporem w WMS albo z korektą (dane na serwerze po
  synchronizacji); `GET /spory/{nr}`: widok sporu dla kierownika centrum dystrybucyjnego z tekstem dla przewoźnika;
  `GET /spory/{nr}/kolaz`: kolaż klatek dowodowych (JPEG).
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
import fastapi.responses
import inngest.fast_api
from pydantic import BaseModel, Field

from api import inngest_app
from api.contexts_boundaries.doki_bc import ekran as doki
from api.contexts_boundaries.jakosc_bc import kontroler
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


# ----------------------------------------------------------------------------------------------------------------------
# Jakość: ekran kontrolera na sortowni i raport dla kierownika jakości (jakosc_bc/kontroler.py)
# ----------------------------------------------------------------------------------------------------------------------

DecyzjaKontrolera = Literal[
    "ok", "pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie", "inna_wada"
]
WZOR_STACJI = r"^[A-Za-z0-9_-]{1,64}$"
WZOR_WYNIKU = r"^[0-9a-f]{32}$"


class DecyzjaNaPlytce(BaseModel):
    decyzja: DecyzjaKontrolera
    kontroler: str
    kiedy: datetime
    klikniecia: int = Field(description="ile razy kliknięto na tej płytce; obowiązuje ostatnie kliknięcie")


class Plytka(BaseModel):
    stacja: str
    id: str = Field(description="numer wyniku na stacji")
    czas_przyjecia: datetime = Field(description="kiedy stacja oceniła zdjęcie (czas lokalny stacji)")
    id_zdjecia: str | None
    linia: int | None
    id_partii: str | None
    klasa: str = Field(description="werdykt modelu: najbardziej prawdopodobna klasa")
    pewnosc: float = Field(description="p tej klasy")
    p_ok: float
    prawdopodobienstwa: dict[str, float]
    klasa_gradcam: str | None = Field(description="wada, której dotyczy mapa uwagi")
    prog_p_ok: float
    prog_zatwierdzony: bool
    wersja_modelu: str
    ma_zdjecie: bool
    ma_mape: bool
    decyzja: DecyzjaNaPlytce | None = Field(description="obowiązująca decyzja kontrolera (ostatnie kliknięcie)")


class PlytkiKontrolera(BaseModel):
    dzien: date | None
    plytki: list[Plytka]
    sprawdzone: int
    ostatni_odbior: datetime | None = Field(description="kiedy serwer ostatnio zabrał wyniki ze stacji")
    kontrolerzy: list[str]


class DzienKontrolera(BaseModel):
    dzien: date
    plytki: int
    sprawdzone: int


class NowaKorekta(BaseModel):
    kontroler: str = Field(examples=["KT08"])
    decyzja: DecyzjaKontrolera


class ZapisanaKorekta(BaseModel):
    id_korekty: int
    stacja: str
    id: str
    kontroler: str
    kiedy: datetime
    decyzja: DecyzjaKontrolera
    klasa_modelu: str
    obowiazujaca: DecyzjaKontrolera
    klikniecia: int
    zgodna_z_modelem: bool


class GodzinaZmiany(BaseModel):
    zmiana: str
    godzina_zmiany: int
    od: str
    do: str
    plytki: int
    do_kontrolera: int
    odsetek: float


class KolejkaDogrywania(BaseModel):
    zdjecia: int
    z_etykieta_do_uczenia: int


class KorektyDnia(BaseModel):
    do_kontrolera: int
    sprawdzone: int
    czeka: int
    zgodne: int
    korekty: int
    nie_wada: int
    inna_wada_z_listy: int
    wada_spoza: int
    zmiany_zdania: int
    krytyczne_wg_kontrolera: int
    kolejka_dogrywania: KolejkaDogrywania


class AudytOkresu(BaseModel):
    od: date
    do: date
    dni: int
    linia: int | None
    brak_danych: bool
    plytki: int | None = None
    zatrzymane: int | None = None
    przeszly_sortownie: int | None = None
    skontrolowane_w_audycie: int | None = None
    krytyczne_w_audycie: int | None = None
    co_ktora_plytka_w_audycie: float | None = None
    przepuszczone_szacunek: float | None = None
    zatrzymane_na_100: float | None = None


class LimitKontrolera(BaseModel):
    odsetek: float
    podal: str
    data: str


class RaportJakosci(BaseModel):
    dzien: date | None = Field(description="dzień danych stacji (czas lokalny)")
    limit_kontrolera: LimitKontrolera | None = Field(description="najwyżej tyle płytek może sprawdzić kontroler")
    wymog_krytycznych: LimitKontrolera | None = Field(description="co najmniej tyle wad krytycznych trzeba zatrzymać")
    godziny: list[GodzinaZmiany]
    korekty: KorektyDnia | None
    dzien_audytu: date | None = Field(description="ostatni dzień danych audytu wyjściowego z MES")
    audyt: list[AudytOkresu]
    audyt_linie: list[AudytOkresu]


def zrodlo_kontrolera() -> kontroler.ZrodloKontrolera:
    return kontroler.ZrodloKontrolera()


def _blad_kontrolera(blad: Exception) -> fastapi.HTTPException:
    if isinstance(blad, kontroler.BrakPlytki):
        return fastapi.HTTPException(status_code=404, detail=str(blad))
    if isinstance(blad, ValueError):
        return fastapi.HTTPException(status_code=422, detail=str(blad))
    return fastapi.HTTPException(
        status_code=503,
        detail="Baza działu jakości jest chwilowo zajęta (zapis innego procesu). Spróbuj za kilka sekund.",
        headers={"Retry-After": "5"},
    )


@app.get(
    "/kontroler/plytki",
    response_model=PlytkiKontrolera,
    responses={503: {"model": Blad}},
    summary="Płytki skierowane przez stację do kontrolera (jeden dzień)",
    tags=["jakość"],
)
def plytki_kontrolera(
    zrodlo: Annotated[kontroler.ZrodloKontrolera, fastapi.Depends(zrodlo_kontrolera)],
    dzien: Annotated[date | None, fastapi.Query(description="dzień (czas lokalny); domyślnie najnowszy")] = None,
    stacja: Annotated[str | None, fastapi.Query(pattern=WZOR_STACJI)] = None,
) -> dict:
    try:
        return zrodlo.plytki(dzien, stacja)
    except duckdb.IOException as blad:
        raise _blad_kontrolera(blad) from blad


@app.get(
    "/kontroler/dni", response_model=list[DzienKontrolera], summary="Dni z płytkami do kontrolera", tags=["jakość"]
)
def dni_kontrolera(zrodlo: Annotated[kontroler.ZrodloKontrolera, fastapi.Depends(zrodlo_kontrolera)]) -> list[dict]:
    try:
        return zrodlo.dni()
    except duckdb.IOException as blad:
        raise _blad_kontrolera(blad) from blad


@app.get(
    "/kontroler/plytki/{stacja}/{id_wyniku}/{rodzaj}",
    response_class=fastapi.responses.FileResponse,
    responses={404: {"model": Blad}},
    summary="Zdjęcie płytki (`zdjecie`) albo zdjęcie z mapą uwagi Grad-CAM (`gradcam`)",
    tags=["jakość"],
)
def plik_plytki(
    stacja: Annotated[str, fastapi.Path(pattern=WZOR_STACJI)],
    id_wyniku: Annotated[str, fastapi.Path(pattern=WZOR_WYNIKU)],
    rodzaj: Literal["zdjecie", "gradcam"],
    zrodlo: Annotated[kontroler.ZrodloKontrolera, fastapi.Depends(zrodlo_kontrolera)],
) -> fastapi.responses.FileResponse:
    try:
        sciezka = zrodlo.plik(stacja, id_wyniku, rodzaj)
    except duckdb.IOException as blad:
        raise _blad_kontrolera(blad) from blad
    if sciezka is None:
        raise fastapi.HTTPException(
            status_code=404, detail="Serwer nie ma tego pliku (jeszcze nie zabrał go ze stacji)."
        )
    return fastapi.responses.FileResponse(sciezka, headers={"Cache-Control": "private, max-age=86400"})


@app.post(
    "/kontroler/plytki/{stacja}/{id_wyniku}/korekta",
    response_model=ZapisanaKorekta,
    status_code=201,
    responses={404: {"model": Blad}, 422: {"model": Blad}, 503: {"model": Blad}},
    summary="Decyzja kontrolera o płytce (każde kliknięcie to nowy wiersz; obowiązuje ostatnie)",
    tags=["jakość"],
)
def korekta_kontrolera(
    stacja: Annotated[str, fastapi.Path(pattern=WZOR_STACJI)],
    id_wyniku: Annotated[str, fastapi.Path(pattern=WZOR_WYNIKU)],
    nowa: NowaKorekta,
    zrodlo: Annotated[kontroler.ZrodloKontrolera, fastapi.Depends(zrodlo_kontrolera)],
) -> dict:
    try:
        return zrodlo.zapisz(stacja, id_wyniku, nowa.kontroler, nowa.decyzja)
    except (kontroler.BrakPlytki, ValueError, duckdb.IOException) as blad:
        raise _blad_kontrolera(blad) from blad


@app.get(
    "/jakosc/raport",
    response_model=RaportJakosci,
    responses={503: {"model": Blad}},
    summary="Raport dla kierownika jakości: płytki do kontrolera, korekty, wady krytyczne z audytu wyjściowego",
    tags=["jakość"],
)
def raport_jakosci(
    zrodlo: Annotated[kontroler.ZrodloKontrolera, fastapi.Depends(zrodlo_kontrolera)],
    dzien: Annotated[date | None, fastapi.Query(description="dzień danych stacji; domyślnie najnowszy")] = None,
    dzien_audytu: Annotated[date | None, fastapi.Query(description="dzień audytu; domyślnie najnowszy w MES")] = None,
) -> dict:
    try:
        return zrodlo.raport(dzien, dzien_audytu)
    except duckdb.IOException as blad:
        raise _blad_kontrolera(blad) from blad


# --------------------------------------------------------------------------------------------------------------------
# Doki: ekran przy doku i widok sporu (doki_bc/ekran.py)
# --------------------------------------------------------------------------------------------------------------------

WZOR_OPERACJI = r"^OP[0-9A-Za-z_-]{1,30}$"


class NowaKorektaDoku(BaseModel):
    palety: int = Field(ge=0, le=999, examples=[20])
    kartony: int = Field(ge=0, le=999, examples=[26])
    powod: str = Field(examples=["paleta_pietrowa"])
    opis_powodu: str | None = Field(default=None, max_length=500)
    kto: str = Field(pattern=r"^[A-Za-z0-9_-]{1,32}$", examples=["MG05"])


def zrodlo_dokow() -> doki.ZrodloDokow:
    return doki.ZrodloDokow()


def _blad_dokow(blad: doki.BladDokow) -> fastapi.HTTPException:
    naglowki = {"Retry-After": "5"} if blad.status == 503 else None
    return fastapi.HTTPException(status_code=blad.status, detail=blad.komunikat, headers=naglowki)


@app.get("/doki", summary="Stan doków: operacja, licznik, dokument (z modułów przy dokach)", tags=["doki"])
def stan_dokow(zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)]) -> dict:
    return zrodlo.doki()


@app.get(
    "/doki/{id_doku}", summary="Jeden dok: operacja na żywo albo ostatnia, magazynierzy, powody korekty", tags=["doki"]
)
def stan_doku(
    id_doku: Annotated[int, fastapi.Path(ge=1, le=99)],
    zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)],
    szczegoly: Annotated[bool, fastapi.Query(description="false: bez magazynierów i powodów (odświeżanie)")] = True,
) -> dict:
    try:
        return zrodlo.dok(id_doku, szczegoly)
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad


@app.get(
    "/doki/operacje/{nr_operacji}/podglad",
    response_class=fastapi.responses.Response,
    responses={200: {"content": {"image/jpeg": {}}}},
    summary="Ostatnia klatka z ramkami i identyfikatorami",
    tags=["doki"],
)
def podglad_doku(
    nr_operacji: Annotated[str, fastapi.Path(pattern=WZOR_OPERACJI)],
    zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)],
) -> fastapi.responses.Response:
    try:
        tresc = zrodlo.podglad(nr_operacji)
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad
    return fastapi.responses.Response(tresc, media_type="image/jpeg", headers={"Cache-Control": "no-store"})


@app.post(
    "/doki/operacje/{nr_operacji}/korekta",
    summary="Korekta magazyniera (zapis na module z paczką do dogrywania)",
    tags=["doki"],
)
def korekta_doku(
    nr_operacji: Annotated[str, fastapi.Path(pattern=WZOR_OPERACJI)],
    nowa: NowaKorektaDoku,
    zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)],
) -> dict:
    try:
        return zrodlo.korekta(nr_operacji, nowa.model_dump())
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad


@app.get("/spory", summary="Operacje do sprawdzenia: niezgodność z dokumentem, spór w WMS albo korekta", tags=["doki"])
def lista_sporow(zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)]) -> dict:
    try:
        return zrodlo.spory()
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad


@app.get(
    "/spory/{nr_operacji}",
    summary="Widok sporu: operacja, dokument, licznik, korekta, tekst dla przewoźnika",
    tags=["doki"],
)
def widok_sporu(
    nr_operacji: Annotated[str, fastapi.Path(pattern=WZOR_OPERACJI)],
    zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)],
) -> dict:
    try:
        return zrodlo.spor(nr_operacji)
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad


@app.get(
    "/spory/{nr_operacji}/kolaz",
    response_class=fastapi.responses.FileResponse,
    responses={200: {"content": {"image/jpeg": {}}}},
    summary="Kolaż klatek dowodowych operacji",
    tags=["doki"],
)
def kolaz_sporu(
    nr_operacji: Annotated[str, fastapi.Path(pattern=WZOR_OPERACJI)],
    zrodlo: Annotated[doki.ZrodloDokow, fastapi.Depends(zrodlo_dokow)],
) -> fastapi.responses.FileResponse:
    try:
        sciezka = zrodlo.kolaz(nr_operacji)
    except doki.BladDokow as blad:
        raise _blad_dokow(blad) from blad
    return fastapi.responses.FileResponse(sciezka, media_type="image/jpeg", filename=f"kolaz_{nr_operacji}.jpg")
