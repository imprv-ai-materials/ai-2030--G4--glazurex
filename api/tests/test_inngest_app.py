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


# ----------------------------------------------------------------------------- nadużycia


@pytest.mark.parametrize(
    "nazwa, cron, zdarzenie",
    [
        ("kolejka_dnia", "TZ=Europe/Warsaw 30 0 * * *", "ryzyko/kolejka.zbuduj"),
        ("dojrzalosc_etykiet", "TZ=Europe/Warsaw 0 6 * * *", "ryzyko/dojrzalosc.policz"),
        ("retrening_miesieczny", "TZ=Europe/Warsaw 0 3 1 * *", "ryzyko/naduzycia.retrening"),
    ],
)
def test_funkcje_naduzyc_maja_harmonogram_zdarzenie_reczne_i_jedno_uruchomienie_naraz(
    inngest_app, nazwa, cron, zdarzenie
):
    f = getattr(inngest_app, nazwa)

    assert [t.cron for t in f._triggers if isinstance(t, inngest.TriggerCron)] == [cron]
    assert [t.event for t in f._triggers if isinstance(t, inngest.TriggerEvent)] == [zdarzenie]
    assert [c.limit for c in f._opts.concurrency] == [1]
    assert f in inngest_app.FUNKCJE


def test_kolejka_dnia_buduje_kolejke_dnia_z_kroku_dzien(inngest_app):
    wynik = mocked.trigger(
        inngest_app.kolejka_dnia,
        inngest.Event(name=inngest_app.ZDARZENIE_KOLEJKI, data={}),
        _KlientNagrywajacy(),
        step_stubs={"dzien": "2026-09-30", "zbuduj": {"dzien": "2026-09-30", "pominieto": False, "eksploracja": 5}},
    )

    assert wynik.status is mocked.Status.COMPLETED, wynik.error
    assert wynik.output["eksploracja"] == 5


def test_dojrzalosc_i_retrening_oddaja_podsumowanie_kroku(inngest_app):
    raport = mocked.trigger(
        inngest_app.dojrzalosc_etykiet,
        inngest.Event(name=inngest_app.ZDARZENIE_DOJRZALOSCI, data={}),
        _KlientNagrywajacy(),
        step_stubs={"raport": {"odciecie": "2026-09-30"}},
    )
    model = mocked.trigger(
        inngest_app.retrening_miesieczny,
        inngest.Event(name=inngest_app.ZDARZENIE_RETRENINGU, data={"miesiac": "2026-10"}),
        _KlientNagrywajacy(),
        step_stubs={"retrening": {"T": "2026-10-01", "pominieto": False}},
    )

    assert raport.output == {"odciecie": "2026-09-30"}
    assert model.output == {"T": "2026-10-01", "pominieto": False}


def test_brak_zdarzen_dnia_konczy_kolejke_bez_ponawiania(inngest_app):
    from api.contexts_boundaries.ryzyko_bc.kolejka import BrakKolejki

    def krok():
        raise BrakKolejki("W dniu 2026-10-01 nie ma zdarzeń ryzyka")

    with pytest.raises(inngest.NonRetriableError, match="2026-10-01"):
        inngest_app._bez_ponawiania(krok, BrakKolejki)()


def test_synchronizacja_sortowni_co_5_minut_kazda_stacja_osobnym_krokiem(inngest_app):
    f = inngest_app.synchronizacja_sortowni
    assert [t.cron for t in f._triggers if isinstance(t, inngest.TriggerCron)] == ["*/5 * * * *"]
    assert [t.event for t in f._triggers if isinstance(t, inngest.TriggerEvent)] == ["jakosc/sortownia.synchronizuj"]
    assert [c.limit for c in f._opts.concurrency] == [1] and f in inngest_app.FUNKCJE

    wynik = mocked.trigger(
        f,
        inngest.Event(name=inngest_app.ZDARZENIE_SORTOWNI, data={}),
        _KlientNagrywajacy(),
        step_stubs={
            "stacje": ["http://sortownia-l1:8104", "http://sortownia-l2:8104"],
            "stacja-0": {"stan": "ok", "pobrane": 3},
            "stacja-1": {"stan": "brak_polaczenia", "pobrane": 0},
            "label-studio": {"stan": "ok", "nowe_zadania": 1},
        },
    )

    assert wynik.status is mocked.Status.COMPLETED, wynik.error
    assert [s["stan"] for s in wynik.output["stacje"]] == ["ok", "brak_polaczenia"]
    assert wynik.output["label_studio"]["nowe_zadania"] == 1


def test_synchronizacja_dokow_co_5_minut_kazdy_modul_osobnym_krokiem(inngest_app):
    f = inngest_app.synchronizacja_dokow
    assert [t.cron for t in f._triggers if isinstance(t, inngest.TriggerCron)] == ["*/5 * * * *"]
    assert [t.event for t in f._triggers if isinstance(t, inngest.TriggerEvent)] == ["doki/liczenia.synchronizuj"]
    assert [c.limit for c in f._opts.concurrency] == [1] and f in inngest_app.FUNKCJE

    wynik = mocked.trigger(
        f,
        inngest.Event(name=inngest_app.ZDARZENIE_DOKOW, data={}),
        _KlientNagrywajacy(),
        step_stubs={
            "moduly": ["http://dok-modul-1:8105", "http://dok-modul-2:8105"],
            "modul-0": {"stan": "ok", "nowe": 2},
            "modul-1": {"stan": "brak_polaczenia", "nowe": 0},
        },
    )

    assert wynik.status is mocked.Status.COMPLETED, wynik.error
    assert [m["stan"] for m in wynik.output["moduly"]] == ["ok", "brak_polaczenia"]
