"""API Glazurex S.A. (FastAPI): endpointy dla systemów firmy i funkcje Inngest pod `/api/inngest`.

Uruchomienie z katalogu głównego repozytorium: `poetry run pypyr start_api` (uvicorn, port 8101). Opis endpointów:
http://localhost:8101/docs. Funkcje Inngest są w `inngest_app.py`; SDK potrzebuje zmiennej `INNGEST_DEV`
(devcontainer) albo kluczy chmury Inngest, inaczej import tej aplikacji kończy się błędem.

Endpointy:
- `GET /segment/{id_czlonka}`: segment członka Club z ostatniego miesięcznego przeliczenia (`segmenty_historia`),
  z nazwą i krótkim opisem z zatwierdzonej karty (`marketing_bc/segment_czlonka.py`). Członek bez segmentu (szum,
  brak zakupów w 24 miesiącach, konto techniczne) dostaje 200 ze statusem i komunikatem, a nie błąd. Nieznany numer
  daje 404, numer w złym formacie 422, a brak przeliczenia albo baza zajęta zapisem 503 z nagłówkiem Retry-After.
"""

from dataclasses import asdict
from datetime import date, datetime
from typing import Annotated

import fastapi
import inngest.fast_api
from pydantic import BaseModel, Field

from api import inngest_app
from api.contexts_boundaries.marketing_bc import segment_czlonka as sc

WZOR_ID_CZLONKA = r"^C\d{7}$"

app = fastapi.FastAPI(
    title="Glazurex API",
    description="Endpointy dla systemów Glazurex S.A. i funkcje Inngest (zadania w tle).",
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
        naglowki = {"Retry-After": str(blad.ponow_po)} if blad.ponow_po else None
        raise fastapi.HTTPException(status_code=503, detail=str(blad), headers=naglowki) from blad
