"""Serwis modułu przy doku (FastAPI): liczenie palet i kartonów na żywo, klatki dowodowe, kolaż, porównanie z WMS.

Uruchomienie z katalogu głównego repozytorium (artefakty `ai/detektor_dok/versions/v4_onnx`):

    PYTHONPATH=api poetry run python -m edge.dok                                     # http://localhost:8105/docs

Moduł działa bez sieci: model, ustawienia licznika, próg niezgodności, lokalna kopia WMS i magazyn wyników są na jego
dysku. Z serwerem łączy się tylko serwer: funkcja Inngest `doki-synchronizacja-liczen` (`api/api/inngest_app.py`)
zabiera zamknięte liczenia przez `/sync/*` do tabeli `liczenia_dok` w `glazurex.duckdb`, gdy jest sieć.

- `POST /operacje` (JSON): `nr_operacji`, `zrodlo` (plik MP4 albo `rtsp://…`), opcjonalnie dane z WMS (`typ`,
  `nr_dokumentu`, `id_doku`, `palety_wg_dokumentu`, `kartony_wg_dokumentu`), `linia` (`x1`, `y1`, `x2`, `y2`,
  `kierunek_do_hali`), `czas_poczatku`, `tempo_rzeczywiste`, `zamknij_po_koncu`. Brakujące dane bierze z lokalnej
  kopii WMS i metadanych klipu (`operacja.ustal_dane`). Odpowiedź 202 z identyfikatorem liczenia.
- `GET /operacje`, `GET /operacje/{nr_operacji}`: stan na żywo (liczy) albo wynik (zamknięte) ostatniego liczenia
  operacji; `POST /operacje/{nr_operacji}/zamknij`: zamknięcie, kolaż, SHA-256, porównanie z dokumentem.
- `GET /operacje/{nr_operacji}/kolaz`, `GET /operacje/{nr_operacji}/przekroczenia`,
  `GET /operacje/{nr_operacji}/przekroczenia/{id}/klatka`: dowody.
- `POST /count`: pojedyncza klatka (`image/jpeg`, `image/png`; ramki i liczba obiektów każdej klasy) albo klip
  (`video/mp4`; licznik v3b z linią z parametrów albo z danych operacji `nr_operacji`, bez zapisu dowodów).
- `GET /health`; `GET /sync/oczekujace`, `GET /sync/plik/{id}/{kolaz|klatka-<id>}`, `POST /sync/potwierdz`
  (`{"id": [...]}`) dla serwera; gdy ustawiony `GLAZUREX_DOK_TOKEN`, wymagają nagłówka `X-Token`.
"""

import logging
import tempfile
import threading
import time
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable

import cv2
import numpy as np
import yaml
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from api.adapters.kamera.strumien import BladStrumienia, Strumien
from api.ai.detektor_dok.base import KLASY, Ramka
from api.contexts_boundaries.doki_bc.licznik import KIERUNEK_OCZEKIWANY, Licznik, Ustawienia
from edge.dok import dowody
from edge.dok import korekty as kor
from edge.dok.magazyn import Magazyn
from edge.dok.operacja import (
    BrakDanychOperacji,
    LiczenieOperacji,
    linia_z_slownika,
    przeskaluj_linie,
    ustal_dane,
    wczytaj_linie_dokow,
)
from edge.dok.ustawienia import Ustawienia as UstawieniaModulu

logger = logging.getLogger("uvicorn.error")
LICZNIK = "linia_z_kierunkiem"
PROG_KLATKI = 0.25  # domyślny próg Ultralytics; progi klas z zalozenia.yaml są niezatwierdzone i dla NMS 0,8
OPIS_COUNT = {
    "requestBody": {
        "required": True,
        "content": {
            t: {"schema": {"type": "string", "format": "binary"}} for t in ("image/jpeg", "image/png", "video/mp4")
        },
    }
}


class Linia(BaseModel):
    x1: float
    y1: float
    x2: float
    y2: float
    kierunek_do_hali: str = Field("0,1", description="wektor „do hali” w układzie obrazu, np. `0,1` (w dół kadru)")


class StartOperacji(BaseModel):
    nr_operacji: str
    zrodlo: str = Field(..., description="plik MP4 (względem katalogu głównego) albo adres rtsp://…")
    typ: str | None = None
    nr_dokumentu: str | None = None
    id_doku: int | None = None
    palety_wg_dokumentu: int | None = None
    kartony_wg_dokumentu: int | None = None
    linia: Linia | None = None
    rozmiar_linii: tuple[int, int] | None = Field(
        None, description="szerokość i wysokość klatki, w której podano linię"
    )
    czas_poczatku: datetime | None = None
    tempo_rzeczywiste: bool = False
    zamknij_po_koncu: bool = Field(True, description="plik: zamknij operację po ostatniej klatce")


class Potwierdzenie(BaseModel):
    id: list[str]


class PotwierdzenieKorekt(BaseModel):
    id: list[int]


class Korekta(BaseModel):
    palety: int = Field(..., ge=0, le=kor.MAKS_SZTUK)
    kartony: int = Field(..., ge=0, le=kor.MAKS_SZTUK)
    powod: str = Field(..., description=", ".join(kor.POWODY))
    opis_powodu: str | None = None
    kto: str = Field(..., description="numer magazyniera z WMS, np. MG05")


def wczytaj_zalozenia(sciezka: Path) -> tuple[Ustawienia, int, dict]:
    """Ustawienia licznika (`licznik_v3.linia_z_kierunkiem`) i próg niezgodności z `doki_bc/zalozenia.yaml`."""
    z = yaml.safe_load(Path(sciezka).read_text(encoding="utf-8")) or {}
    if LICZNIK not in (z.get("licznik_v3") or {}):
        raise KeyError(f"Brak licznik_v3.{LICZNIK} w {sciezka}")
    niezgodnosc = z.get("niezgodnosc_z_dokumentem") or {}
    if "prog_sztuk" not in niezgodnosc:
        raise KeyError(f"Brak niezgodnosc_z_dokumentem.prog_sztuk w {sciezka}")
    return Ustawienia(**z["licznik_v3"][LICZNIK]["ustawienia"]), int(niezgodnosc["prog_sztuk"]), niezgodnosc


def detektor_v4(watki: int):
    """Detektor `versions/v4_onnx` z SHA-256 pliku modelu (do zapisu przy każdym liczeniu)."""
    from api.ai.detektor_dok.versions.v4_onnx.model import SCIEZKA_MODELU, DetektorOnnx

    detektor = DetektorOnnx(watki=watki)
    detektor.sha256 = dowody.sha256_pliku(SCIEZKA_MODELU)
    return detektor


def utworz_aplikacje(
    ustawienia: UstawieniaModulu | None = None, fabryka_detektora: Callable[[int], object] = detektor_v4
) -> FastAPI:
    ustawienia = ustawienia or UstawieniaModulu.ze_srodowiska()
    stan: dict = {"aktywne": {}}
    blokada = threading.Lock()

    @asynccontextmanager
    async def cykl_zycia(_: FastAPI):
        ust, prog, niezgodnosc = wczytaj_zalozenia(ustawienia.zalozenia)
        stan.update(
            {
                "magazyn": Magazyn(ustawienia.katalog_danych),
                "ustawienia_licznika": ust,
                "prog": prog,
                "niezgodnosc": niezgodnosc,
                "linie_dokow": wczytaj_linie_dokow(ustawienia.linie),
                "detektor_count": fabryka_detektora(ustawienia.watki),
            }
        )
        logger.info(
            "Moduł %s: model %s, próg niezgodności %s szt. (%s).",
            ustawienia.modul,
            getattr(stan["detektor_count"], "wersja", "?"),
            prog,
            "zatwierdzony" if niezgodnosc.get("zatwierdzil") else "niezatwierdzony",
        )
        yield
        for liczenie in list(stan["aktywne"].values()):
            liczenie.strumien.zatrzymaj()
        stan.clear()

    app = FastAPI(
        title="Glazurex: moduł przy doku",
        description="Liczenie palet i kartonów na żywo, klatki dowodowe przekroczeń linii i porównanie z WMS.",
        version="1",
        lifespan=cykl_zycia,
    )

    def token(x_token: str | None = Header(default=None)) -> None:
        if ustawienia.token and x_token != ustawienia.token:
            raise HTTPException(status_code=401, detail="Brak albo zły nagłówek X-Token.")

    def aktywne(nr_operacji: str) -> LiczenieOperacji | None:
        liczenie = stan["aktywne"].get(nr_operacji)
        return liczenie if liczenie is not None and liczenie.stan_liczenia in ("liczy", "zrodlo_zakonczone") else None

    def z_korekta(zapis: dict) -> dict:
        """Zapis liczenia z ostatnią korektą magazyniera i liczbami, które obowiązują po niej."""
        korekty = stan["magazyn"].korekty(zapis["id"])
        ostatnia = korekty[-1] if korekty else None
        return zapis | {
            "korekta": ostatnia,
            "liczba_korekt": len(korekty),
            "po_korekcie": kor.po_korekcie(zapis, ostatnia) if zapis.get("stan") == "zamkniete" else None,
        }

    def wynik_operacji(nr_operacji: str) -> dict:
        liczenie = aktywne(nr_operacji)
        if liczenie is not None:
            return liczenie.stan()
        zapis = stan["magazyn"].ostatnie_liczenie_operacji(nr_operacji)
        if zapis is None:
            raise HTTPException(status_code=404, detail=f"Moduł nie liczył operacji {nr_operacji}.")
        return z_korekta(zapis)

    @app.post("/operacje", status_code=202, summary="Start liczenia operacji na żywo")
    def start(zadanie: StartOperacji) -> dict:
        with blokada:
            if aktywne(zadanie.nr_operacji) is not None:
                raise HTTPException(status_code=409, detail=f"Operacja {zadanie.nr_operacji} jest już liczona.")
            dane_zadania = zadanie.model_dump(
                exclude={"zrodlo", "czas_poczatku", "tempo_rzeczywiste", "zamknij_po_koncu"}
            )
            try:
                dane = ustal_dane(zadanie.nr_operacji, dane_zadania, stan["linie_dokow"])
                liczenie = LiczenieOperacji(
                    stan["magazyn"],
                    ustawienia.modul,
                    dane,
                    zadanie.zrodlo,
                    fabryka_detektora(ustawienia.watki),
                    stan["ustawienia_licznika"],
                    stan["prog"],
                    czas_poczatku=zadanie.czas_poczatku,
                    tempo_rzeczywiste=zadanie.tempo_rzeczywiste,
                    zamknij_po_koncu=zadanie.zamknij_po_koncu,
                )
            except BrakDanychOperacji as blad:
                raise HTTPException(status_code=422, detail=str(blad)) from blad
            except (BladStrumienia, ValueError) as blad:
                raise HTTPException(status_code=400, detail=str(blad)) from blad
            stan["aktywne"][zadanie.nr_operacji] = liczenie.uruchom()
        return {
            "id_liczenia": liczenie.id,
            "nr_operacji": dane.nr_operacji,
            "typ": dane.typ,
            "nr_dokumentu": dane.nr_dokumentu,
            "id_doku": dane.id_doku,
            "palety_wg_dokumentu": dane.palety_wg_dokumentu,
            "kartony_wg_dokumentu": dane.kartony_wg_dokumentu,
            "zrodla_danych": dane.zrodla,
            "fps_zrodla": liczenie.strumien.fps,
            "na_zywo": liczenie.strumien.na_zywo,
        }

    @app.get("/operacje", summary="Ostatnie liczenia modułu")
    def lista(limit: int = 50) -> list[dict]:
        zapisane = [z_korekta(z) for z in stan["magazyn"].liczenia(max(1, min(limit, 500)))]
        for z in zapisane:
            liczenie = aktywne(z["nr_operacji"])
            if liczenie is not None and liczenie.id == z["id"]:
                z |= liczenie.stan()
        return zapisane

    @app.get("/operacje/{nr_operacji}", summary="Stan na żywo albo wynik ostatniego liczenia operacji")
    def operacja(nr_operacji: str) -> dict:
        return wynik_operacji(nr_operacji)

    @app.post("/operacje/{nr_operacji}/zamknij", summary="Zamknięcie operacji: kolaż, SHA-256, porównanie z WMS")
    async def zamknij(nr_operacji: str) -> dict:
        liczenie = stan["aktywne"].get(nr_operacji)
        if liczenie is None:
            zapis = stan["magazyn"].ostatnie_liczenie_operacji(nr_operacji)
            if zapis is not None and zapis["stan"] == "zamkniete":
                return zapis
            raise HTTPException(status_code=404, detail=f"Brak liczenia operacji {nr_operacji} do zamknięcia.")
        try:
            return await run_in_threadpool(liczenie.zamknij)
        except RuntimeError as blad:
            raise HTTPException(status_code=500, detail=f"Liczenie zakończyło się błędem: {blad}") from blad

    def _zapis_operacji(nr_operacji: str) -> dict:
        zapis = stan["magazyn"].ostatnie_liczenie_operacji(nr_operacji)
        if zapis is None:
            raise HTTPException(status_code=404, detail=f"Moduł nie liczył operacji {nr_operacji}.")
        return zapis

    @app.get("/operacje/{nr_operacji}/kolaz", summary="Kolaż przekroczeń (po zamknięciu)")
    def kolaz(nr_operacji: str) -> FileResponse:
        sciezka = stan["magazyn"].plik(_zapis_operacji(nr_operacji)["id"], "kolaz")
        if sciezka is None:
            raise HTTPException(status_code=404, detail="Kolaż powstaje po zamknięciu operacji.")
        return FileResponse(sciezka, media_type="image/jpeg")

    @app.get("/operacje/{nr_operacji}/podglad", summary="Ostatnia klatka z ramkami i identyfikatorami (JPEG)")
    def podglad(nr_operacji: str) -> Response:
        liczenie = stan["aktywne"].get(nr_operacji)
        if liczenie is None or not liczenie.podglad:
            raise HTTPException(status_code=404, detail="Podgląd jest tylko dla operacji liczonej od startu modułu.")
        return Response(liczenie.podglad, media_type="image/jpeg", headers={"Cache-Control": "no-store"})

    @app.post("/operacje/{nr_operacji}/korekta", summary="Korekta magazyniera i paczka do dogrywania danych")
    async def korekta(nr_operacji: str, dane: Korekta) -> dict:
        zapis = _zapis_operacji(nr_operacji)
        try:
            nowa = await run_in_threadpool(
                kor.zapisz_korekte, stan["magazyn"], zapis, dane.model_dump(), stan["detektor_count"]
            )
        except kor.BladKorekty as blad:
            kod = 409 if isinstance(blad, kor.OperacjaNieZamknieta) else 422
            raise HTTPException(status_code=kod, detail=str(blad)) from blad
        return z_korekta(stan["magazyn"].liczenie(zapis["id"])) | {"zapisana_korekta": nowa}

    @app.get("/operacje/{nr_operacji}/korekty", summary="Wszystkie korekty ostatniego liczenia operacji")
    def lista_korekt(nr_operacji: str) -> list[dict]:
        return stan["magazyn"].korekty(_zapis_operacji(nr_operacji)["id"])

    @app.get("/powody-korekty", summary="Powody korekty do wyboru na ekranie przy doku")
    def powody() -> dict:
        return kor.POWODY

    @app.get("/operacje/{nr_operacji}/przekroczenia", summary="Przekroczenia linii z klatkami dowodowymi")
    def przekroczenia(nr_operacji: str) -> list[dict]:
        return stan["magazyn"].przekroczenia(_zapis_operacji(nr_operacji)["id"])

    @app.get("/operacje/{nr_operacji}/przekroczenia/{id_przekroczenia}/klatka", summary="Klatka dowodowa")
    def klatka(nr_operacji: str, id_przekroczenia: int) -> FileResponse:
        sciezka = stan["magazyn"].plik(_zapis_operacji(nr_operacji)["id"], f"klatka-{id_przekroczenia}")
        if sciezka is None:
            raise HTTPException(status_code=404, detail="Nie ma takiej klatki dowodowej.")
        return FileResponse(sciezka, media_type="image/jpeg")

    # --- POST /count ---

    def licz_klatke(tresc: bytes, prog: float) -> dict:
        bgr = cv2.imdecode(np.frombuffer(tresc, dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise HTTPException(status_code=415, detail="Treść nie jest zdjęciem JPEG ani PNG.")
        start = time.perf_counter()
        tablica, _ = stan["detektor_count"].wykryj_tablica(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB), prog)
        ramki = [Ramka(KLASY[int(k)], float(p), float(a), float(b), float(c), float(d)) for a, b, c, d, p, k in tablica]
        liczby = Counter(r.klasa for r in ramki)
        return {
            "rodzaj": "klatka",
            "prog_pewnosci": prog,
            "liczby": {k: int(liczby.get(k, 0)) for k in KLASY},
            "ramki": [r.__dict__ for r in ramki],
            "rozmiar": [int(bgr.shape[1]), int(bgr.shape[0])],
            "czas_ms": round(1000 * (time.perf_counter() - start), 1),
            "uwaga": "liczba obiektów na jednej klatce, a nie przejazdów przez bramę",
        }

    def licz_klip(tresc: bytes, parametry: dict) -> dict:
        with tempfile.TemporaryDirectory(prefix="dok_count_") as katalog:
            plik = Path(katalog) / "klip.mp4"
            plik.write_bytes(tresc)
            try:
                strumien = Strumien(str(plik))
            except BladStrumienia as blad:
                raise HTTPException(status_code=415, detail="Treść nie jest klipem MP4.") from blad
            linia, typ, zrodla = None, parametry.get("typ"), {}
            if parametry.get("nr_operacji"):
                try:
                    dane = ustal_dane(parametry["nr_operacji"], {"typ": typ}, stan["linie_dokow"])
                    linia = przeskaluj_linie(dane.linia, dane.rozmiar_linii, strumien.rozmiar)
                    typ, zrodla = dane.typ, dane.zrodla
                except BrakDanychOperacji as blad:
                    raise HTTPException(status_code=422, detail=str(blad)) from blad
            elif all(parametry.get(k) is not None for k in ("x1", "y1", "x2", "y2")):
                linia = linia_z_slownika(parametry)
                zrodla = {"linia": "zadanie"}
            if linia is not None and typ not in KIERUNEK_OCZEKIWANY:
                raise HTTPException(status_code=422, detail="Z linią licząca potrzebny jest typ operacji PZ albo WZ.")
            ust = stan["ustawienia_licznika"]
            licznik = Licznik(typ or "PZ", linia, strumien.fps, ust)
            detektor, start, klatki = stan["detektor_count"], time.perf_counter(), 0
            for nr, rgb in strumien.klatki():
                tablica, _ = detektor.wykryj_tablica(rgb, ust.prog_detekcji)
                licznik.krok(
                    nr,
                    [
                        Ramka(KLASY[int(k)], float(p), float(a), float(b), float(c), float(d))
                        for a, b, c, d, p, k in tablica
                    ],
                )
                klatki = nr + 1
            sekundy = time.perf_counter() - start
        s = licznik.stan()
        wynik = {
            "rodzaj": "klip",
            "klatki": klatki,
            "fps_zrodla": strumien.fps,
            "sekundy": round(sekundy, 2),
            "fps_liczenia": round(klatki / sekundy, 1) if sekundy else None,
            "zrodla_danych": zrodla,
            "szczegoly": s,
        }
        if linia is None:
            return wynik | {
                "palety": None,
                "kartony": None,
                "tory_palet": s["paleta"]["tory_dlugie"],
                "tory_kartonow": s["karton"]["tory_dlugie"],
                "uwaga": "bez linii liczącej podaję tylko liczbę torów od minimalnej długości (v3a), a nie przejazdy",
            }
        return wynik | {"typ": typ, "palety": s["paleta"]["saldo"], "kartony": s["karton"]["saldo"]}

    @app.post("/count", summary="Liczenie na pojedynczej klatce albo klipie", openapi_extra=OPIS_COUNT)
    async def count(
        request: Request,
        prog: float = PROG_KLATKI,
        nr_operacji: str | None = None,
        typ: str | None = None,
        x1: float | None = None,
        y1: float | None = None,
        x2: float | None = None,
        y2: float | None = None,
        kierunek_do_hali: str = "0,1",
    ) -> JSONResponse:
        tresc = await request.body()
        if not tresc:
            raise HTTPException(status_code=400, detail="Pusta treść: wyślij klatkę JPEG/PNG albo klip MP4.")
        rodzaj = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if rodzaj.startswith("video/") or tresc[4:8] == b"ftyp":
            parametry = {
                "nr_operacji": nr_operacji,
                "typ": typ,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "kierunek_do_hali": kierunek_do_hali,
            }
            wynik = await run_in_threadpool(licz_klip, tresc, parametry)
        else:
            wynik = await run_in_threadpool(licz_klatke, tresc, prog)
        return JSONResponse(wynik)

    # --- stan i synchronizacja ---

    @app.get("/health", summary="Stan modułu")
    def health() -> dict:
        d = stan["detektor_count"]
        return {
            "modul": ustawienia.modul,
            "stacja": ustawienia.modul,  # nazwa pola jak na stacji sortowni (wspólny klient serwera)
            "model": getattr(d, "wersja", "?"),
            "sha256_modelu": getattr(d, "sha256", "?"),
            "watki_na_operacje": ustawienia.watki,
            "ustawienia_licznika": stan["ustawienia_licznika"].__dict__,
            "prog_niezgodnosci": stan["prog"],
            "prog_zatwierdzony": bool(stan["niezgodnosc"].get("zatwierdzil")),
            "liczone_teraz": [n for n in stan["aktywne"] if aktywne(n) is not None],
            **stan["magazyn"].liczniki(),
        }

    @app.get("/sync/oczekujace", summary="Zamknięte liczenia bez potwierdzenia serwera", dependencies=[Depends(token)])
    def oczekujace(limit: int = 20) -> list[dict]:
        return stan["magazyn"].oczekujace(max(1, min(limit, 200)))

    @app.get("/sync/plik/{id_liczenia}/{rodzaj}", summary="Kolaż albo klatka dowodowa", dependencies=[Depends(token)])
    def plik(id_liczenia: str, rodzaj: str) -> FileResponse:
        sciezka = stan["magazyn"].plik(id_liczenia, rodzaj)
        if sciezka is None:
            raise HTTPException(status_code=404, detail="Nie ma takiego pliku.")
        return FileResponse(sciezka, media_type="image/jpeg")

    @app.get("/sync/korekty", summary="Korekty z paczką bez potwierdzenia serwera", dependencies=[Depends(token)])
    def korekty_oczekujace(limit: int = 20) -> list[dict]:
        return stan["magazyn"].korekty_oczekujace(max(1, min(limit, 200)))

    @app.get(
        "/sync/paczka/{id_korekty}/{nazwa:path}", summary="Plik paczki do dogrywania", dependencies=[Depends(token)]
    )
    def plik_paczki(id_korekty: int, nazwa: str) -> FileResponse:
        sciezka = stan["magazyn"].plik_paczki(id_korekty, nazwa)
        if sciezka is None:
            raise HTTPException(status_code=404, detail="Nie ma takiego pliku w paczce.")
        return FileResponse(sciezka)

    @app.post("/sync/korekty/potwierdz", summary="Serwer zapisał te korekty u siebie", dependencies=[Depends(token)])
    def potwierdz_korekty(potwierdzenie: PotwierdzenieKorekt) -> dict:
        return {"potwierdzone": stan["magazyn"].potwierdz_korekty(potwierdzenie.id)}

    @app.post("/sync/potwierdz", summary="Serwer zapisał te liczenia u siebie", dependencies=[Depends(token)])
    def potwierdz(potwierdzenie: Potwierdzenie) -> dict:
        return {"potwierdzone": stan["magazyn"].potwierdz(potwierdzenie.id)}

    return app
