import importlib

import inngest
import pytest
from inngest.experimental import mocked

from api.contexts_boundaries.marketing_bc import przeliczenie_miesieczne as pm


@pytest.fixture
def inngest_app(monkeypatch):
    # Tryb deweloperski jak w devcontainerze (compose.yaml ustawia INNGEST_DEV); bez niego SDK chce klucza podpisu.
    monkeypatch.setenv("INNGEST_DEV", "1")
    import api.inngest_app as modul

    return importlib.reload(modul)


class _KlientNagrywajacy(mocked.Inngest):
    def __init__(self) -> None:
        super().__init__(app_id="test", is_production=False)
        self.wyslane: list[inngest.Event] = []

    def send_sync(self, events, *, skip_middleware=False):
        self.wyslane += events if isinstance(events, list) else [events]
        return super().send_sync(events, skip_middleware=skip_middleware)


def test_harmonogram_1_dnia_miesiaca_o_2_czasu_warszawy_i_zdarzenie_reczne(inngest_app):
    f = inngest_app.przeliczenie_segmentow

    assert [t.cron for t in f._triggers if isinstance(t, inngest.TriggerCron)] == ["TZ=Europe/Warsaw 0 2 1 * *"]
    assert [t.event for t in f._triggers if isinstance(t, inngest.TriggerEvent)] == [pm.ZDARZENIE_PRZELICZ]
    assert [c.limit for c in f._opts.concurrency] == [1]
    import api.main as main

    assert "/api/inngest" in {r.path for r in importlib.reload(main).app.routes}


def _stuby(alert: bool) -> dict:
    return {
        "miesiac": "2026-09",
        "cechy": {"czlonkowie": 3},
        "przypisanie": {"szum_pct": 20.0},
        "porownanie": {"stabilnosc_pct": 90.0},
        "grupa-kontrolna": {"kontrolna": 1},
        "eksport-mailo": {"plik": "x.csv"},
        "podsumowanie": {"miesiac": "2026-09", "alert": alert, "powody_alertu": ["szum 20.00% > 12%"] if alert else []},
    }


@pytest.mark.parametrize("alert", [True, False])
def test_funkcja_przechodzi_kroki_i_wysyla_zdarzenie_alertu(inngest_app, alert):
    klient = _KlientNagrywajacy()

    wynik = mocked.trigger(
        inngest_app.przeliczenie_segmentow,
        inngest.Event(name=pm.ZDARZENIE_PRZELICZ, data={"miesiac": "2026-09"}),
        klient,
        step_stubs=_stuby(alert),
    )

    assert wynik.status is mocked.Status.COMPLETED, wynik.error
    assert wynik.output["alert"] is alert
    assert [e.name for e in klient.wyslane] == ([pm.ZDARZENIE_ALERTU] if alert else [])


def test_blad_bez_szans_na_naprawe_nie_jest_ponawiany(inngest_app):
    class _Krok:
        def run(self, nazwa, funkcja):
            return funkcja()

    def krok():
        raise pm.PrzeliczenieNiemozliwe("dane sprzedaży kończą się 2026-09-30")

    with pytest.raises(inngest.NonRetriableError, match="2026-09-30"):
        inngest_app.KrokiInngest(_Krok()).run("cechy", krok)
