"""Funkcje Inngest: zadania w tle uruchamiane przez serwer Inngest.

Serwer Inngest z devcontainera szuka funkcji pod `http://app:8101/api/inngest`. Udostępnia je aplikacja FastAPI
`app` z `main.py` (`inngest.fast_api.serve` z klientem i listą `FUNKCJE` stąd), którą uruchamia
`poetry run pypyr start_api` (uvicorn na porcie 8101). W devcontainerze zmienna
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
- `naduzycia-kolejka-dnia`: codziennie o 00:30 czasu Europe/Warsaw albo na zdarzenie `ryzyko/kolejka.zbuduj`
  z `{"dzien": "RRRR-MM-DD", "nadpisz": false}`: kolejka analityka za wczoraj (nie później niż ostatni dzień danych),
  `contexts_boundaries/ryzyko_bc/kolejka.py`. Dzień z kolejką zostaje bez zmian; kolejki z decyzjami analityków
  nie podmieniamy nigdy.
- `naduzycia-dojrzalosc-etykiet`: codziennie o 06:00 albo na zdarzenie `ryzyko/dojrzalosc.policz`: raport dojrzałości
  etykiet na wczoraj (`ryzyko_bc/dojrzalosc.py`), zapis w `ryzyko_operacje.duckdb`.
- `naduzycia-retrening-miesieczny`: 1. dnia miesiąca o 03:00 albo na zdarzenie `ryzyko/naduzycia.retrening`
  z `{"miesiac": "RRRR-MM", "nadpisz": false}`: retrening `v4_retrening` na zdarzeniach starszych niż 120 dni
  (`ryzyko_bc/retrening.py`; uczenie w osobnym procesie). Model nie staje się sam aktywny (`current.yaml`).
Funkcje nadużyć nie ponawiają błędu, którego ponawianie nie naprawi (brak zdarzeń dnia, kolejka z decyzjami).
- `jakosc-synchronizacja-sortowni`: co 5 minut albo na zdarzenie `jakosc/sortownia.synchronizuj`. Zabiera wyniki
  i zdjęcia płytek do kontrolera ze stacji na sortowni (`GLAZUREX_STACJE_SORTOWNI`, `edge/sortownia/`) do
  `jakosc_operacje.duckdb` i katalogu centralnego. Potem zakłada dla nich zadania w Label Studio
  (`jakosc_bc/synchronizacja_sortowni.py`). Każda stacja to osobny krok. Stacja albo Label Studio bez sieci to
  wynik `brak_polaczenia`, a nie błąd: następne uruchomienie zabierze resztę. Stacja działa bez serwera.
- `doki-synchronizacja-liczen`: co 5 minut albo na zdarzenie `doki/liczenia.synchronizuj`. Zabiera zamknięte liczenia
  z modułów przy dokach (`GLAZUREX_MODULY_DOKOW`, `edge/dok/`), sprawdza SHA-256 kolażu i klatek dowodowych, zapisuje
  je w `liczenia_dok` i `liczenia_dok_przekroczenia` w `glazurex.duckdb` (symulacja WMS) i dopiero wtedy potwierdza
  modułowi (`doki_bc/synchronizacja_dokow.py`). Każdy moduł to osobny krok; moduł bez sieci to `brak_polaczenia`.
  Naraz działa jedna synchronizacja, bo DuckDB przyjmuje jednego piszącego.
"""

import logging
from datetime import date
from typing import Any, Callable

import inngest

from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as przeliczenie

HARMONOGRAM_SEGMENTOW = "TZ=Europe/Warsaw 0 2 1 * *"
HARMONOGRAM_KOLEJKI = "TZ=Europe/Warsaw 30 0 * * *"
HARMONOGRAM_DOJRZALOSCI = "TZ=Europe/Warsaw 0 6 * * *"
HARMONOGRAM_RETRENINGU = "TZ=Europe/Warsaw 0 3 1 * *"
HARMONOGRAM_SORTOWNI = "*/5 * * * *"
ZDARZENIE_SORTOWNI = "jakosc/sortownia.synchronizuj"
HARMONOGRAM_DOKOW = "*/5 * * * *"
ZDARZENIE_DOKOW = "doki/liczenia.synchronizuj"
ZDARZENIE_KOLEJKI = "ryzyko/kolejka.zbuduj"
ZDARZENIE_DOJRZALOSCI = "ryzyko/dojrzalosc.policz"
ZDARZENIE_RETRENINGU = "ryzyko/naduzycia.retrening"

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


def _bez_ponawiania(funkcja: Callable[[], Any], *bledy: type[Exception]) -> Callable[[], Any]:
    """Krok, którego błędy z listy kończą przebieg bez ponawiania (ponowienie ich nie naprawi)."""

    def krok() -> Any:
        try:
            return funkcja()
        except bledy as blad:
            raise inngest.NonRetriableError(str(blad)) from blad

    return krok


def _dane(ctx: inngest.ContextSync) -> dict:
    return dict(ctx.event.data or {}) if ctx.event.name != "inngest/scheduled.timer" else {}


@klient.create_function(
    fn_id="naduzycia-kolejka-dnia",
    name="Nadużycia: kolejka analityka dnia",
    trigger=[inngest.TriggerCron(cron=HARMONOGRAM_KOLEJKI), inngest.TriggerEvent(event=ZDARZENIE_KOLEJKI)],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=2,
)
def kolejka_dnia(ctx: inngest.ContextSync) -> dict:
    from api.contexts_boundaries.ryzyko_bc import kolejka as kol
    from api.contexts_boundaries.ryzyko_bc.retrening import koniec_danych

    dane = _dane(ctx)

    def ustal_dzien() -> str:
        if dane.get("dzien"):
            return str(date.fromisoformat(dane["dzien"]))
        return str(kol.dzien_kolejki(kol.teraz_lokalnie().date(), koniec_danych()))

    dzien = ctx.step.run("dzien", ustal_dzien)
    zbuduj = lambda: kol.zbuduj(date.fromisoformat(dzien), nadpisz=bool(dane.get("nadpisz", False)))  # noqa: E731
    return ctx.step.run("zbuduj", _bez_ponawiania(zbuduj, kol.BrakKolejki, ValueError))


@klient.create_function(
    fn_id="naduzycia-dojrzalosc-etykiet",
    name="Nadużycia: raport dojrzałości etykiet",
    trigger=[inngest.TriggerCron(cron=HARMONOGRAM_DOJRZALOSCI), inngest.TriggerEvent(event=ZDARZENIE_DOJRZALOSCI)],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=2,
)
def dojrzalosc_etykiet(ctx: inngest.ContextSync) -> dict:
    from api.contexts_boundaries.ryzyko_bc import dojrzalosc

    dane = _dane(ctx)
    odciecie = date.fromisoformat(dane["odciecie"]) if dane.get("odciecie") else None
    return ctx.step.run("raport", lambda: dojrzalosc.raport(odciecie=odciecie))


@klient.create_function(
    fn_id="naduzycia-retrening-miesieczny",
    name="Nadużycia: comiesięczny retrening (v4_retrening)",
    trigger=[inngest.TriggerCron(cron=HARMONOGRAM_RETRENINGU), inngest.TriggerEvent(event=ZDARZENIE_RETRENINGU)],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=1,
)
def retrening_miesieczny(ctx: inngest.ContextSync) -> dict:
    from api.contexts_boundaries.ryzyko_bc import retrening

    dane = _dane(ctx)
    return ctx.step.run("retrening", _bez_ponawiania(lambda: retrening.uruchom(dane), ValueError))


@klient.create_function(
    fn_id="jakosc-synchronizacja-sortowni",
    name="Jakość: synchronizacja stacji na sortowni i kolejki Label Studio",
    trigger=[inngest.TriggerCron(cron=HARMONOGRAM_SORTOWNI), inngest.TriggerEvent(event=ZDARZENIE_SORTOWNI)],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=2,
)
def synchronizacja_sortowni(ctx: inngest.ContextSync) -> dict:
    from api.adapters.sortownia.klient import adresy_stacji
    from api.contexts_boundaries.jakosc_bc import synchronizacja_sortowni as sync

    stacje = ctx.step.run("stacje", adresy_stacji)
    wyniki = [
        ctx.step.run(f"stacja-{i}", lambda adres=adres: sync.synchronizuj_stacje(adres))
        for i, adres in enumerate(stacje)
    ]
    return {"stacje": wyniki, "label_studio": ctx.step.run("label-studio", sync.utworz_zadania_ls)}


@klient.create_function(
    fn_id="doki-synchronizacja-liczen",
    name="Doki: liczenia z modułów przy dokach do liczenia_dok",
    trigger=[inngest.TriggerCron(cron=HARMONOGRAM_DOKOW), inngest.TriggerEvent(event=ZDARZENIE_DOKOW)],
    concurrency=[inngest.Concurrency(limit=1)],
    retries=2,
)
def synchronizacja_dokow(ctx: inngest.ContextSync) -> dict:
    from api.adapters.dok.klient import adresy_modulow
    from api.contexts_boundaries.doki_bc import synchronizacja_dokow as sync

    moduly = ctx.step.run("moduly", adresy_modulow)
    return {
        "moduly": [
            ctx.step.run(f"modul-{i}", lambda adres=adres: sync.synchronizuj_modul(adres))
            for i, adres in enumerate(moduly)
        ]
    }


FUNKCJE = [
    przeliczenie_segmentow,
    kolejka_dnia,
    dojrzalosc_etykiet,
    retrening_miesieczny,
    synchronizacja_sortowni,
    synchronizacja_dokow,
]
