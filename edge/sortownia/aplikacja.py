"""Serwis stacji wizyjnej na sortowni (FastAPI): `POST /inspect` i punkty synchronizacji z serwerem.

Uruchomienie z katalogu głównego repozytorium (artefakty `v4_onnx`), poza Dockerem:

    PYTHONPATH=api poetry run python -m edge.sortownia                      # http://localhost:8104/docs

W Dockerze: `edge/sortownia/README.md`. Serwis działa bez sieci. Wszystko, czego potrzebuje (model, próg, magazyn),
jest na dysku stacji, a z serwerem łączy się tylko serwer: funkcja Inngest `jakosc-synchronizacja-sortowni`
(`api/api/inngest_app.py`) zabiera wyniki przez `/sync/*`, gdy jest sieć.

- `POST /inspect`: treść żądania to samo zdjęcie (JPEG albo PNG, nagłówek `Content-Type: image/jpeg` lub `image/png`),
  opcjonalnie `?id_zdjecia=…&linia=…&id_partii=…`. Odpowiedź opisuje `inspekcja.py`. Nagłówek `X-Czas-Ms` podaje czas
  od przyjęcia żądania do gotowego wyniku, z odczytem treści i zapisem w magazynie.
- `GET /health`: stacja, model, próg (i czy zatwierdzony), liczniki wyników.
- `GET /sync/oczekujace?limit=200`, `GET /sync/plik/{id}/{zdjecie|gradcam}`, `POST /sync/potwierdz` (`{"id": [...]}`):
  dla serwera; gdy ustawiony `GLAZUREX_SORTOWNIA_TOKEN`, wymagają nagłówka `X-Token`.
"""

import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from edge.sortownia.inspekcja import BladZdjecia, Inspektor
from edge.sortownia.ustawienia import Ustawienia

logger = logging.getLogger("uvicorn.error")
OPIS_TRESCI = {
    "requestBody": {
        "required": True,
        "content": {
            "image/jpeg": {"schema": {"type": "string", "format": "binary"}},
            "image/png": {"schema": {"type": "string", "format": "binary"}},
        },
    }
}


class Potwierdzenie(BaseModel):
    id: list[str]


def utworz_aplikacje(ustawienia: Ustawienia | None = None) -> FastAPI:
    ustawienia = ustawienia or Ustawienia.ze_srodowiska()
    stan: dict = {}

    @asynccontextmanager
    async def cykl_zycia(_: FastAPI):
        inspektor = Inspektor(ustawienia)
        inspektor.rozgrzej()
        stan["inspektor"] = inspektor
        p = inspektor.prog
        logger.info(
            "Stacja %s: model %s, próg P(ok) < %s (%s).",
            ustawienia.stacja,
            inspektor.wersja,
            p.wartosc,
            "zatwierdzony" if p.zatwierdzony else f"NIEZATWIERDZONY: {p.stan}",
        )
        yield
        stan.clear()

    app = FastAPI(
        title="Glazurex: stacja wizyjna na sortowni",
        description="Ocena zdjęcia płytki: klasa, pewność, decyzja (przepuść / do kontrolera) i Grad-CAM.",
        version="1",
        lifespan=cykl_zycia,
    )

    def token(x_token: str | None = Header(default=None)) -> None:
        if ustawienia.token and x_token != ustawienia.token:
            raise HTTPException(status_code=401, detail="Brak albo zły nagłówek X-Token.")

    @app.post("/inspect", summary="Ocena zdjęcia płytki", openapi_extra=OPIS_TRESCI)
    async def inspect(
        request: Request, id_zdjecia: str | None = None, linia: int | None = None, id_partii: str | None = None
    ) -> JSONResponse:
        start = time.perf_counter()
        tresc = await request.body()
        if not tresc:
            raise HTTPException(status_code=400, detail="Pusta treść: wyślij zdjęcie JPEG albo PNG.")
        metadane = {"id_zdjecia": id_zdjecia, "linia": linia, "id_partii": id_partii}
        try:
            wynik = await run_in_threadpool(stan["inspektor"].ocen, tresc, metadane, start)
        except BladZdjecia as blad:
            raise HTTPException(status_code=415, detail=str(blad)) from blad
        return JSONResponse(wynik, headers={"X-Czas-Ms": str(wynik["czas_ms"])})

    @app.get("/health", summary="Stan stacji")
    def health() -> dict:
        i = stan["inspektor"]
        return {
            "stacja": ustawienia.stacja,
            "model": i.wersja,
            "sha256_modelu": i.sha256,
            "klasy": list(i.model.klasy),
            "prog_p_ok": i.prog.wartosc,
            "prog_dla_modelu": i.prog.model,
            "prog_zatwierdzony": i.prog.zatwierdzony,
            "stan_progu": i.prog.stan,
            **i.magazyn.liczniki(),
        }

    @app.get(
        "/sync/oczekujace", summary="Wyniki, których serwer jeszcze nie potwierdził", dependencies=[Depends(token)]
    )
    def oczekujace(limit: int = 200) -> list[dict]:
        return stan["inspektor"].magazyn.oczekujace(max(1, min(limit, 1000)))

    @app.get("/sync/plik/{id_wyniku}/{rodzaj}", summary="Zdjęcie albo Grad-CAM wyniku", dependencies=[Depends(token)])
    def plik(id_wyniku: str, rodzaj: str) -> FileResponse:
        sciezka = stan["inspektor"].magazyn.plik(id_wyniku, rodzaj)
        if sciezka is None:
            raise HTTPException(status_code=404, detail="Nie ma takiego pliku.")
        return FileResponse(sciezka)

    @app.post("/sync/potwierdz", summary="Serwer zapisał te wyniki u siebie", dependencies=[Depends(token)])
    def potwierdz(potwierdzenie: Potwierdzenie) -> dict:
        return {"potwierdzone": stan["inspektor"].magazyn.potwierdz(potwierdzenie.id)}

    return app
