"""Konsument strumienia: po każdym zdarzeniu cechy aktywnego modelu w Redis (`ryzyko:cechy:{id_zdarzenia}`).

Uruchomienie z katalogu głównego (Redpanda i Redis: `poetry run pypyr start_strumien`; stan po rozruchu, `rozruch.py`;
graf w tle, `graf_w_tle.py`):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.ryzyko_bc.strumien.konsument

Konsument czyta temat `ryzyko.strumien` po kolei i grupuje wiadomości o tej samej chwili. Dla grupy:
1. jeśli w grupie są zdarzenia, czeka na migawkę grafu dla 15-minutowego przedziału tej chwili (`graf_w_tle.py`);
2. liczy cechy każdego zdarzenia: cechy `cechy_zdarzen` ze stanu sprzed tej chwili (`stan.cechy_grupy`) i cechy grafu
   z migawki (`cechy_grafu`); zapisuje je w Redis;
3. dopisuje do stanu wszystkie wiadomości grupy (zdarzenia, próby płatności, weryfikacje poleceń): liczniki prędkości
   (okna 1 h, 24 h, 7 dni, też 60 min i 90 dni) i historię konta.
Gdy zaczyna nowy 15-minutowy przedział, zapisuje `ryzyko:konsument:gotowy_do` (wszystkie zdarzenia sprzed niego są
policzone), bo dopiero wtedy graf w tle może podmienić migawkę: przy przyspieszonym odtwarzaniu graf mógłby wyprzedzić
konsumenta i pokazać mu krawędzie z przyszłości.

Konsument sprawdza na starcie, że umie policzyć każdą cechę aktywnej wersji modelu (`ai/fraud_model/current.yaml`).
"""

import argparse
import json
import time

from api.adapters.strumien import kafka
from api.adapters.strumien import redis_cechy as magazyn
from api.ai.fraud_model.aktywny import modul_wersji
from api.ai.fraud_model.graf.budowa import CECHY as CECHY_GRAFU
from api.contexts_boundaries.ryzyko_bc.strumien import stan
from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import TEMAT, dzien, lokalny_z_utc, slot

GRUPA = "ryzyko-cechy"
GOTOWY_DO = "ryzyko:konsument:gotowy_do"
STATYSTYKI = "ryzyko:konsument:statystyki"
GRAF_MIGAWKA = "ryzyko:graf:migawka"
GRAF_KONTA = "ryzyko:graf:konta"
GRAF_OBIEKTY = "ryzyko:graf:obiekty"
KONIEC = 1 << 62
RELEWANTNE = ("zdarzenie", "platnosc", "weryfikacja")

CECHY_ONLINE = stan.CECHY_TEKSTOWE + stan.CECHY_LICZBOWE + stan.CECHY_CALKOWITE + stan.CECHY_LOGICZNE + CECHY_GRAFU


def cechy_modelu(wersja: str | None = None) -> tuple[str, ...]:
    """Cechy wejścia wersji modelu (domyślnie aktywnej): liczbowe i kategorialne klasy `Model`."""
    modul = modul_wersji(wersja)
    liczbowe = getattr(modul.Model, "LICZBOWE", None) or getattr(modul, "LICZBOWE")
    kategorie = getattr(modul.Model, "KATEGORIE", None) or getattr(modul, "KATEGORIE")
    return tuple(liczbowe) + tuple(kategorie)


def sprawdz_cechy_modelu(wersja: str | None = None) -> tuple[str, ...]:
    potrzebne = cechy_modelu(wersja)
    brak = sorted(set(potrzebne) - set(CECHY_ONLINE))
    if brak:
        raise ValueError(f"Konsument nie liczy cech {brak}, których potrzebuje model; dopisz je, zanim go wdrożysz.")
    return potrzebne


# ----------------------------------------------------------------------------- graf z migawki


def zaplanuj_graf(potok: stan.Potok, zdarzenia: list[dict]) -> None:
    """Odczyty migawki grafu dla zdarzeń grupy: konto grafu oraz urządzenie i karta zdarzenia."""
    for i, w in enumerate(zdarzenia):
        obiekty = [f"urzadzenie:{w['id_urzadzenia']}" if w["id_urzadzenia"] else "", ""]
        if w.get("id_karty"):
            obiekty[1] = f"karta:{w['id_karty']}"
        potok.dodaj(i, "graf_konto", "hget", GRAF_KONTA, w.get("konto_grafu") or "")
        potok.dodaj(i, "graf_obiekty", "hmget", GRAF_OBIEKTY, obiekty)


def cechy_grafu_z_odczytow(zdarzenia: list[dict], wyniki: list[dict]) -> list[dict]:
    """Cechy grafu zdarzeń z odczytów migawki (`zaplanuj_graf`).

    Migawka nie zna użyć z bieżącego 15-minutowego przedziału, więc konto zdarzenia dopisujemy do kont jego urządzenia
    i karty, a konto, którego nie ma w migawce, traktujemy jak konto bez powiązań.
    """
    cechy = []
    for w, s in zip(zdarzenia, wyniki):
        konto_graf, (urz, karta) = s["graf_konto"], s["graf_obiekty"]
        d = dzien(w["czas"])
        wlasne = w.get("konto_grafu")
        if konto_graf is not None:
            wezly, konta, polecenia, max_zal, sasiedzi, z_etykieta = (int(x) for x in konto_graf.split(","))
            wiek = d - max_zal
        else:
            zal = stan._dzien_z_tekstu(w.get("zalozenie_konta_grafu"))
            wezly, konta, polecenia, sasiedzi, z_etykieta = 1, 1, 0, 0, 0
            wiek = None if zal is None else d - zal

        def konta_obiektu(tekst: str | None) -> int:
            zbior = set(tekst.split(",")) if tekst else set()
            if wlasne:
                zbior.add(wlasne)
            return len(zbior)

        cechy.append(
            {
                "konta_urzadzenia_30d": konta_obiektu(urz) if w["id_urzadzenia"] else None,
                "konta_karty_30d": konta_obiektu(karta) if w.get("id_karty") else None,
                "wezly_komponentu": wezly,
                "konta_komponentu": konta,
                "polecenia_w_komponencie": polecenia,
                "wiek_najmlodszego_konta_dni": wiek,
                "sasiedzi_30d": sasiedzi,
                "sasiedzi_z_etykieta": z_etykieta,
            }
        )
    return cechy


def cechy_grafu(r, zdarzenia: list[dict]) -> tuple[list[dict], int | None]:
    """Cechy grafu zdarzeń z migawki w Redis i chwila tej migawki (osobny potok)."""
    potok = stan.Potok(r)
    zaplanuj_graf(potok, zdarzenia)
    migawka = r.get(GRAF_MIGAWKA)
    return cechy_grafu_z_odczytow(zdarzenia, potok.wykonaj(len(zdarzenia))), None if migawka is None else int(migawka)


# ----------------------------------------------------------------------------- przetwarzanie


class Przetwarzanie:
    """Grupy wiadomości o tej samej chwili: cechy zdarzeń ze stanu sprzed chwili, potem aktualizacja stanu.

    Zapisy grupy (cechy i stan) czekają w potoku i idą do Redis razem z odczytami następnej grupy: Redis wykonuje
    polecenia po kolei, więc odczyty widzą już stan po poprzedniej grupie, a grupa kosztuje jedną podróż do Redis.
    Przed czekaniem na migawkę grafu konsument wysyła czekające zapisy, w tym `gotowy_do`, na który czeka graf.
    """

    LIMIT_ZAPISOW = 5_000

    def __init__(self, r, graf: bool = True, limit_czekania_s: float = 600):
        self.r = r
        self.graf = graf
        self.limit_czekania_s = limit_czekania_s
        self.grupa: list[dict] = []
        self.czas_grupy: int | None = None
        self.slot: int | None = None
        self.migawka: int | None = None  # ostatnia znana chwila migawki grafu
        self.zapisy = r.pipeline(transaction=False)
        self.statystyki = {"wiadomosci": 0, "zdarzenia": 0, "grupy": 0, "rozny_czas_utc": 0, "czekanie_na_graf_s": 0.0}

    def obsluz(self, w: dict) -> None:
        t = w["czas"]
        if self.czas_grupy is not None and t < self.czas_grupy:
            raise ValueError(f"Wiadomość z przeszłości: {t} < {self.czas_grupy} ({w}).")
        if self.czas_grupy is not None and t != self.czas_grupy:
            self._grupa()
        s = slot(t)
        if self.slot is None or s > self.slot:
            # wszystkie zdarzenia sprzed przedziału s są już policzone: graf może podmienić migawkę
            self.zapisy.set(GOTOWY_DO, s)
            self.slot = s
        self.czas_grupy = t
        self.statystyki["wiadomosci"] += 1
        if w["wiadomosc"] in RELEWANTNE:
            self.grupa.append(w)

    def zakoncz(self) -> dict:
        self._grupa()
        self.zapisy.set(GOTOWY_DO, KONIEC)
        self.zapisy.set(STATYSTYKI, json.dumps(self.statystyki))
        self.zapisy.execute()
        return self.statystyki

    def _czekaj_na_migawke(self, s: int) -> None:
        if self.migawka is not None and self.migawka >= s:
            return
        self.zapisy.execute()
        start = time.monotonic()
        while True:
            m = self.r.get(GRAF_MIGAWKA)
            if m is not None and int(m) >= s:
                self.migawka = int(m)
                break
            if time.monotonic() - start > self.limit_czekania_s:
                raise TimeoutError(f"Brak migawki grafu dla {s} po {self.limit_czekania_s} s: czy działa graf_w_tle?")
            time.sleep(0.001)
        self.statystyki["czekanie_na_graf_s"] += time.monotonic() - start

    def _grupa(self) -> None:
        if not self.grupa:
            return
        grupa, self.grupa = self.grupa, []
        zdarzenia = [w for w in grupa if w["wiadomosc"] == "zdarzenie"]
        if zdarzenia:
            for w in zdarzenia:
                if "data_czas_utc" in w and lokalny_z_utc(w["data_czas_utc"]) != w["czas"]:
                    self.statystyki["rozny_czas_utc"] += 1
            if self.graf:
                self._czekaj_na_migawke(slot(zdarzenia[0]["czas"]))
            potok = stan.Potok(self.r, self.zapisy)  # najpierw czekające zapisy, potem odczyty tej grupy
            stan.zaplanuj_odczyty(potok, zdarzenia)
            if self.graf:
                zaplanuj_graf(potok, zdarzenia)
            odczyty = potok.wykonaj(len(zdarzenia))
            self.zapisy = self.r.pipeline(transaction=False)
            cechy = stan.dokoncz(self.r, zdarzenia, odczyty)
            if self.graf:
                for c, g in zip(cechy, cechy_grafu_z_odczytow(zdarzenia, odczyty)):
                    c.update(g)
            for w, c in zip(zdarzenia, cechy):
                stan.zapisz_cechy(self.zapisy, w["id_zdarzenia"], c)
                meta = {"_czas": w["czas"], "_przetworzono": time.time()}
                if self.graf:
                    meta["_migawka_grafu"] = self.migawka
                self.zapisy.hset(stan.CECHY + w["id_zdarzenia"], mapping=meta)
            self.statystyki["zdarzenia"] += len(zdarzenia)
        for w in grupa:
            stan.aktualizuj(self.zapisy, w)
        if len(self.zapisy.command_stack) > self.LIMIT_ZAPISOW:
            self.zapisy.execute()
        self.statystyki["grupy"] += 1


def odczytaj_cechy(r, ids: list[str]) -> dict[str, dict]:
    """Cechy zdarzeń zapisane przez konsumenta: id -> {cecha: wartość} (brak pola = None) i pola `_…`."""
    p = r.pipeline(transaction=False)
    for i in ids:
        p.hgetall(stan.CECHY + i)
    wynik = {}
    for i, pola in zip(ids, p.execute()):
        c = {k: stan.z_tekstu(k, pola.get(k)) for k in CECHY_ONLINE}
        c.update({k: float(v) if k == "_przetworzono" else int(v) for k, v in pola.items() if k.startswith("_")})
        wynik[i] = c
    return wynik


def main() -> None:
    parser = argparse.ArgumentParser(description="Konsument strumienia: cechy zdarzeń w Redis.")
    parser.add_argument("--bez-grafu", action="store_true", help="bez cech grafu (nie czeka na graf w tle)")
    parser.add_argument("--limit-ciszy", type=float, default=None, help="kończy po tylu sekundach bez wiadomości")
    parser.add_argument("--grupa", default=GRUPA, help="grupa konsumentów Kafki (nowa grupa czyta temat od początku)")
    argumenty = parser.parse_args()
    potrzebne = sprawdz_cechy_modelu()
    print(f"Aktywny model potrzebuje {len(potrzebne)} cech; konsument liczy {len(CECHY_ONLINE)}.", flush=True)
    r = magazyn.polacz()
    przetwarzanie = Przetwarzanie(r, graf=not argumenty.bez_grafu)
    start = time.monotonic()
    for w in kafka.czytaj(kafka.konsument(argumenty.grupa), TEMAT, limit_ciszy_s=argumenty.limit_ciszy):
        if w["wiadomosc"] == "koniec":
            break
        przetwarzanie.obsluz(w)
        if przetwarzanie.statystyki["wiadomosci"] % 100_000 == 0:
            print(f"konsument: {przetwarzanie.statystyki} po {time.monotonic() - start:.0f} s", flush=True)
    statystyki = przetwarzanie.zakoncz()
    print(f"konsument: koniec, {statystyki}, {time.monotonic() - start:.0f} s", flush=True)


if __name__ == "__main__":
    main()
