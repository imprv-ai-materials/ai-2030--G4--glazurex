"""Funkcje Inngest: zadania w tle uruchamiane przez serwer Inngest.

Serwer Inngest z devcontainera szuka funkcji pod `http://app:8101/api/inngest`. Udostępnia je aplikacja FastAPI
`app` z tego pliku, którą uruchamia `poetry run pypyr start_api` (uvicorn na porcie 8101). W devcontainerze zmienna
`INNGEST_DEV` wskazuje serwer Inngest, więc SDK działa w trybie deweloperskim bez klucza podpisu. Bez niej SDK
zakłada chmurę Inngest i potrzebuje `INNGEST_SIGNING_KEY` oraz `INNGEST_EVENT_KEY` (tylko w `.env`).

Funkcje:
- `segmenty-przeliczenie-miesieczne`: 1. dnia miesiąca o 02:00 czasu Europe/Warsaw albo na zdarzenie
  `marketing/segmenty.przelicz` z `{"miesiac": "RRRR-MM"}` (ręczne przeliczenie, zaległy miesiąc). Każdy krok
  z `marketing_bc/przeliczenie_miesieczne.py` to osobny `step.run`, więc po błędzie Inngest powtarza tylko ten krok,
  a wyniki wcześniejszych bierze z pamięci. Błąd, którego ponawianie nie naprawi (`PrzeliczenieNiemozliwe`, np. dane
  nie sięgają końca miesiąca), kończy przebieg bez ponawiania. Alert (stabilność < 80% albo szum > 12%) to krok
  `alert`, który wysyła zdarzenie `marketing/segmenty.alert` z podsumowaniem. Naraz działa jedno przeliczenie, bo
  DuckDB przyjmuje jednego piszącego.
"""

import logging
from typing import Any, Callable

import fastapi
import inngest
import inngest.fast_api

from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as przeliczenie

HARMONOGRAM_SEGMENTOW = "TZ=Europe/Warsaw 0 2 1 * *"

logger = logging.getLogger("uvicorn")
klient = inngest.Inngest(app_id="glazurex", logger=logger)


class KrokiInngest:
    """Kroki przeliczenia jako kroki Inngest (`step.run`, `step.send_event`)."""

    def __init__(self, step: inngest.StepSync) -> None:
        self._step = step

    def run(self, nazwa: str, funkcja: Callable[..., Any], *argumenty: Any) -> Any:
        def krok() -> Any:
            try:
                return funkcja(*argumenty)
            except przeliczenie.PrzeliczenieNiemozliwe as blad:
                raise inngest.NonRetriableError(str(blad)) from blad

        return self._step.run(nazwa, krok)

    def wyslij(self, nazwa: str, zdarzenie: str, dane: dict) -> None:
        self._step.send_event(nazwa, inngest.Event(name=zdarzenie, data=dane))


@klient.create_function(
    fn_id="segmenty-przeliczenie-miesieczne",
    name="Segmenty: przeliczenie miesięczne i lista dla Mailo",
    trigger=[
        inngest.TriggerCron(cron=HARMONOGRAM_SEGMENTOW),
        inngest.TriggerEvent(event=przeliczenie.ZDARZENIE_PRZELICZ),
    ],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=3,
)
def przeliczenie_segmentow(ctx: inngest.ContextSync) -> dict:
    return przeliczenie.uruchom(KrokiInngest(ctx.step), ctx.event.data, ctx.logger)


FUNKCJE = [przeliczenie_segmentow]

app = fastapi.FastAPI(title="Glazurex API")
inngest.fast_api.serve(app, klient, FUNKCJE)
