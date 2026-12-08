"""Stan cech w Redis: aktualizacja po każdej wiadomości i cechy zdarzenia liczone tak jak w `cechy_zdarzen`.

Zasada „tylko dane sprzed chwili zdarzenia” (`ai/fraud_model/cechy/katalog.yaml`). Konsument przetwarza wiadomości
w grupach o tej samej chwili `czas` (w Q1 2026 1 489 chwil ma kilka zdarzeń): najpierw liczy cechy zdarzeń grupy
ze stanu, który zawiera wyłącznie wiadomości z chwilą wcześniejszą, a dopiero potem dopisuje do stanu całą grupę.
Dzięki temu każde okno to [chwila − okno, chwila), jak w SQL, a zdarzenia z tej samej chwili nie liczą się nawzajem.

Klucze (przedrostek `ryzyko:`; „konto” jak w `cechy/zdarzenia.sql`: konto e-sklepu albo członek Club):
- `k:{konto}` (hash): `n` liczba wcześniejszych aktywności, `t0` pierwsza aktywność, `dostawy` liczba zamówień
  z adresem dostawy, `u:{urządzenie}` i `a:{adres dostawy}` = 1, gdy konto ich już używało;
- `k:{konto}:kw:{rodzaj}` (lista): kwoty wcześniejszych aktywności danego rodzaju (do mediany);
- `k:{konto}:zwroty`, `k:{konto}:wymiany` (zbiory z czasem): zwroty z 90 dni i wymiany punktów z 24 h;
- `k:{konto}:proby` (zbiór z czasem, 24 h): próby płatności za zamówienia konta, element `zamówienie|karta|próba`;
- `k:{członek}:polecenia` (hash): polecenie -> chwila polecenia;
- `u:{urządzenie}:zam` (24 h), `u:{urządzenie}:konta` (7 dni, konto -> ostatnie użycie), `u:{urządzenie}:odmowy`
  (60 min, odmowy banku bez kodu 59, element `zamówienie|próba`);
- `zamowienia` (zbiór z czasem, 2 dni): zamówienia już złożone; próba za zamówienie złożone później niż zdarzenie się
  nie liczy (`cechy/predkosc.sql`), chyba że to zamówienie samego zdarzenia;
- `weryfikacje` (hash): polecenie -> chwila transakcji weryfikującej;
- `cechy:{id_zdarzenia}` (hash): cechy zdarzenia policzone online (brak pola = pusta cecha).
Zbiory z oknem czasu przycinamy przy każdym dopisaniu.
"""

from statistics import median

from api.contexts_boundaries.ryzyko_bc.strumien.wiadomosci import DZIEN_US, GODZINA_US, US, dzien

P = "ryzyko:"
K = P + "k:"
U = P + "u:"
ZAMOWIENIA = P + "zamowienia"
WERYFIKACJE = P + "weryfikacje"
CECHY = P + "cechy:"

OKNO_1H = GODZINA_US
OKNO_60MIN = 60 * 60 * US
OKNO_24H = 24 * GODZINA_US
OKNO_7D = 7 * DZIEN_US
OKNO_90D = 90 * DZIEN_US
OKNO_ZAMOWIEN = 2 * DZIEN_US
PRZERWA_WERYFIKACJI = 46 * DZIEN_US
NAJDLUZSZE_OKNO = OKNO_90D

# Cechy `cechy_zdarzen` liczone online (bez id_zdarzenia i czas_lokalny) i ich typy.
CECHY_CALKOWITE = (
    "godzina_lokalna",
    "zamowienia_urzadzenia_1h",
    "zamowienia_urzadzenia_24h",
    "konta_urzadzenia_7d",
    "karty_konta_24h",
    "odmowy_urzadzenia_60min",
    "wiek_konta_dni",
    "wczesniejsze_zdarzenia_konta",
    "zwroty_konta_90d",
    "polecenia_czlonka_bez_weryfikacji",
    "wymiany_punktow_czlonka_24h",
)
CECHY_LICZBOWE = ("kwota_pln", "kwota_do_mediany_konta")
CECHY_LOGICZNE = ("nowe_urzadzenie_konta", "zmiana_adresu_na_paczkomat")
CECHY_TEKSTOWE = ("typ_zdarzenia", "rodzaj_zdarzenia", "metoda_platnosci")


# ----------------------------------------------------------------------------- aktualizacja


def _przytnij(p, klucz: str, granica: int) -> None:
    p.zremrangebyscore(klucz, "-inf", f"({granica}")


def aktualizuj(p, w: dict, od_okien: int | None = None) -> None:
    """Dopisuje wiadomość do stanu (same zapisy, więc działa w potoku `p`).

    `od_okien`: w rozruchu pomija zbiory z oknem czasu dla wiadomości starszych niż ta chwila (i tak by wypadły).
    """
    rodzaj = w["wiadomosc"]
    t = w["czas"]
    okna = od_okien is None or t >= od_okien
    if rodzaj in ("zdarzenie", "historia"):
        _aktywnosc(p, w, t, okna)
    elif rodzaj == "platnosc":
        if okna:
            _proba(p, w, t)
    elif rodzaj == "weryfikacja":
        p.hset(WERYFIKACJE, w["id_operacji"], t)


def _aktywnosc(p, w: dict, t: int, okna: bool) -> None:
    konto, rodzaj, urz, zrodlo = w["konto"], w["rodzaj_zdarzenia"], w["id_urzadzenia"], w["id_zrodla"]
    if konto is not None:
        kk = K + konto
        p.hincrby(kk, "n", 1)
        p.hsetnx(kk, "t0", t)
        if urz is not None:
            p.hsetnx(kk, "u:" + urz, 1)
        if rodzaj == "zamowienie" and w["id_adresu_dostawy"] is not None:
            p.hsetnx(kk, "a:" + w["id_adresu_dostawy"], 1)
            p.hincrby(kk, "dostawy", 1)
        if w["kwota_pln"] is not None:
            p.rpush(f"{kk}:kw:{rodzaj}", repr(float(w["kwota_pln"])))
        if rodzaj == "polecenie":
            p.hset(kk + ":polecenia", zrodlo, t)
        if okna and rodzaj == "zwrot":
            p.zadd(kk + ":zwroty", {zrodlo: t})
            _przytnij(p, kk + ":zwroty", t - OKNO_90D)
        if okna and rodzaj == "wymiana":
            p.zadd(kk + ":wymiany", {zrodlo: t})
            _przytnij(p, kk + ":wymiany", t - OKNO_24H)
    if okna and urz is not None:
        if rodzaj == "zamowienie":
            p.zadd(f"{U}{urz}:zam", {zrodlo: t})
            _przytnij(p, f"{U}{urz}:zam", t - OKNO_24H)
        if rodzaj in ("zamowienie", "zwrot") and konto is not None:
            p.zadd(f"{U}{urz}:konta", {konto: t}, gt=True)
            _przytnij(p, f"{U}{urz}:konta", t - OKNO_7D)
    if okna and rodzaj == "zamowienie":
        p.zadd(ZAMOWIENIA, {zrodlo: t})
        _przytnij(p, ZAMOWIENIA, t - OKNO_ZAMOWIEN)


def _proba(p, w: dict, t: int) -> None:
    zam, karta, konto, urz = w["id_zamowienia"], w["id_karty"], w["konto"], w["id_urzadzenia"]
    if konto is not None:
        p.zadd(f"{K}{konto}:proby", {f"{zam}|{karta or ''}|{w['id_platnosci']}": t})
        _przytnij(p, f"{K}{konto}:proby", t - OKNO_24H)
    # kod 59 to blokada reguł zapisana przez bramkę, a nie odmowa banku (cechy/predkosc.sql)
    if urz is not None and w["wynik"] == "odmowa" and w["kod_odmowy"] != "59":
        p.zadd(f"{U}{urz}:odmowy", {f"{zam}|{w['id_platnosci']}": t})
        _przytnij(p, f"{U}{urz}:odmowy", t - OKNO_60MIN)


# ----------------------------------------------------------------------------- cechy


class Potok:
    """Potok poleceń Redis z nazwanymi wynikami dla każdego zdarzenia.

    Może zacząć się od zapisów czekających w potoku `p` (np. stan po poprzedniej grupie): Redis wykona je przed
    odczytami, a ich wyniki pomijamy. Jedna podróż do Redis zamiast dwóch.
    """

    def __init__(self, r, p=None):
        self.p = p if p is not None else r.pipeline(transaction=False)
        self.pominiete = len(self.p.command_stack)
        self.nazwy: list[tuple[int, str]] = []

    def dodaj(self, i: int, nazwa: str, polecenie: str, *argumenty, **opcje) -> None:
        getattr(self.p, polecenie)(*argumenty, **opcje)
        self.nazwy.append((i, nazwa))

    def wykonaj(self, n: int) -> list[dict]:
        wyniki = [dict() for _ in range(n)]
        if not self.nazwy and not self.pominiete:
            return wyniki
        for (i, nazwa), wynik in zip(self.nazwy, self.p.execute()[self.pominiete :]):
            wyniki[i][nazwa] = wynik
        return wyniki


def _dzien_z_tekstu(tekst: str | None) -> int | None:
    if tekst is None:
        return None
    from datetime import date

    return (date.fromisoformat(tekst[:10]) - date(1970, 1, 1)).days


def cechy_grupy(r, zdarzenia: list[dict]) -> list[dict]:
    """Cechy `cechy_zdarzen` zdarzeń z tej samej chwili ze stanu sprzed tej chwili (dwa potoki Redis)."""
    if not zdarzenia:
        return []
    p1 = Potok(r)
    zaplanuj_odczyty(p1, zdarzenia)
    return dokoncz(r, zdarzenia, p1.wykonaj(len(zdarzenia)))


def zaplanuj_odczyty(p1: Potok, zdarzenia: list[dict]) -> None:
    """Pierwsze odczyty stanu dla zdarzeń grupy (wynik `Potok.wykonaj` przekazujesz do `dokoncz`)."""
    t = zdarzenia[0]["czas"]
    if any(w["czas"] != t for w in zdarzenia):
        raise ValueError("Grupa musi mieć jedną chwilę.")
    for i, w in enumerate(zdarzenia):
        konto, urz, czlonek, typ = w["konto"], w["id_urzadzenia"], w["id_czlonka"], w["typ_zdarzenia"]
        if konto is not None:
            pola = ["n", "t0", "dostawy"]
            if urz is not None:
                pola.append("u:" + urz)
            if w["id_adresu_dostawy"] is not None:
                pola.append("a:" + w["id_adresu_dostawy"])
            p1.dodaj(i, "konto", "hmget", K + konto, pola)
            p1.dodaj(i, "kwoty", "lrange", f"{K}{konto}:kw:{w['rodzaj_zdarzenia']}", 0, -1)
        if urz is not None:
            p1.dodaj(i, "zam_1h", "zcount", f"{U}{urz}:zam", t - OKNO_1H, "+inf")
            p1.dodaj(i, "zam_24h", "zcount", f"{U}{urz}:zam", t - OKNO_24H, "+inf")
            p1.dodaj(i, "konta_7d", "zcount", f"{U}{urz}:konta", t - OKNO_7D, "+inf")
            if konto is not None:
                p1.dodaj(i, "konto_na_urz", "zscore", f"{U}{urz}:konta", konto)
            p1.dodaj(i, "odmowy", "zrangebyscore", f"{U}{urz}:odmowy", t - OKNO_60MIN, "+inf")
        if typ in ("zamowienie", "zwrot") and konto is not None:
            p1.dodaj(i, "proby", "zrangebyscore", f"{K}{konto}:proby", t - OKNO_24H, "+inf")
            p1.dodaj(i, "zwroty", "zcount", f"{K}{konto}:zwroty", t - OKNO_90D, "+inf")
        if czlonek is not None:
            p1.dodaj(i, "polecenia", "hgetall", f"{K}{czlonek}:polecenia")
            p1.dodaj(i, "wymiany", "zcount", f"{K}{czlonek}:wymiany", t - OKNO_24H, "+inf")


def dokoncz(r, zdarzenia: list[dict], s1: list[dict]) -> list[dict]:
    """Drugie odczyty (tylko gdy potrzebne) i cechy zdarzeń z wyników `zaplanuj_odczyty`."""
    t = zdarzenia[0]["czas"]
    # Drugi potok: czy zamówienia prób już złożono i czy stare polecenia mają weryfikację.
    p2 = Potok(r)
    for i, (w, s) in enumerate(zip(zdarzenia, s1)):
        zamowienia = {e.split("|", 1)[0] for e in s.get("proby", []) + s.get("odmowy", [])} - {w["id_zrodla"]}
        if zamowienia:
            s["_zamowienia"] = sorted(zamowienia)
            p2.dodaj(i, "zlozone", "zmscore", ZAMOWIENIA, s["_zamowienia"])
        stare = sorted(op for op, czas in s.get("polecenia", {}).items() if int(czas) < t - PRZERWA_WERYFIKACJI)
        if stare:
            s["_stare"] = stare
            p2.dodaj(i, "weryfikacje", "hmget", WERYFIKACJE, stare)
    s2 = p2.wykonaj(len(zdarzenia))
    return [_cechy(w, a, b) for w, a, b in zip(zdarzenia, s1, s2)]


def _cechy(w: dict, s: dict, s2: dict) -> dict:
    t, typ, urz, konto, czlonek = w["czas"], w["typ_zdarzenia"], w["id_urzadzenia"], w["konto"], w["id_czlonka"]
    zlozone = {z for z, wynik in zip(s.get("_zamowienia", []), s2.get("zlozone", [])) if wynik is not None}
    zlozone.add(w["id_zrodla"])  # próby za samo zamówienie zdarzenia też się liczą

    c: dict = {
        "typ_zdarzenia": typ,
        "rodzaj_zdarzenia": w["rodzaj_zdarzenia"],
        "kwota_pln": None if w["kwota_pln"] is None else float(w["kwota_pln"]),
        "metoda_platnosci": w["metoda_platnosci"],
        "godzina_lokalna": (t // GODZINA_US) % 24,
    }
    # prędkość
    if urz is not None:
        c["zamowienia_urzadzenia_1h"] = int(s["zam_1h"])
        c["zamowienia_urzadzenia_24h"] = int(s["zam_24h"])
        konta = int(s["konta_7d"])
        wlasne = s.get("konto_na_urz")
        if typ in ("zamowienie", "zwrot") and konto is not None and (wlasne is None or wlasne < t - OKNO_7D):
            konta += 1
        c["konta_urzadzenia_7d"] = konta
        c["odmowy_urzadzenia_60min"] = sum(1 for e in s["odmowy"] if e.split("|", 1)[0] in zlozone)
    else:
        for k in ("zamowienia_urzadzenia_1h", "zamowienia_urzadzenia_24h", "konta_urzadzenia_7d"):
            c[k] = None
        c["odmowy_urzadzenia_60min"] = None
    if typ in ("zamowienie", "zwrot"):
        karty = set()
        for e in s.get("proby", []):
            zam, karta, _ = e.split("|", 2)
            if zam in zlozone and karta:
                karty.add(karta)
        c["karty_konta_24h"] = len(karty)
        c["zwroty_konta_90d"] = int(s.get("zwroty", 0))
    else:
        c["karty_konta_24h"] = None
        c["zwroty_konta_90d"] = None

    # historia konta
    if konto is not None:
        n_txt, t0_txt, dostawy_txt, *reszta = s["konto"]
        n = int(n_txt or 0)
        znane_urz = reszta.pop(0) is not None if urz is not None else None
        znany_adres = reszta.pop(0) is not None if w["id_adresu_dostawy"] is not None else False
        pierwsza = dzien(min(int(t0_txt), t) if t0_txt is not None else t)
        zalozenie = _dzien_z_tekstu(w.get("zalozenie_konta"))
        c["wiek_konta_dni"] = dzien(t) - (pierwsza if zalozenie is None else min(zalozenie, pierwsza))
        c["wczesniejsze_zdarzenia_konta"] = n
        kwoty = [float(k) for k in s["kwoty"]]
        mediana = median(kwoty) if kwoty else None
        c["kwota_do_mediany_konta"] = (
            None if mediana is None or mediana == 0 or c["kwota_pln"] is None else c["kwota_pln"] / mediana
        )
        c["nowe_urzadzenie_konta"] = None if urz is None or n == 0 else not znane_urz
        dostawy = int(dostawy_txt or 0)
        c["zmiana_adresu_na_paczkomat"] = (
            None
            if typ != "zamowienie" or dostawy == 0
            else (w.get("typ_adresu_dostawy") == "paczkomat") and not znany_adres
        )
    else:
        c.update(
            wiek_konta_dni=None,
            wczesniejsze_zdarzenia_konta=0,
            kwota_do_mediany_konta=None,
            nowe_urzadzenie_konta=None,
            zmiana_adresu_na_paczkomat=None,
        )

    # cechy typów nadużyć
    if czlonek is not None:
        stare = s.get("_stare", [])
        weryfikacje = s2.get("weryfikacje", [None] * len(stare))
        c["polecenia_czlonka_bez_weryfikacji"] = sum(1 for v in weryfikacje if v is None)
        c["wymiany_punktow_czlonka_24h"] = int(s["wymiany"])
    else:
        c["polecenia_czlonka_bez_weryfikacji"] = None
        c["wymiany_punktow_czlonka_24h"] = None
    return c


# ----------------------------------------------------------------------------- zapis i odczyt cech


def na_tekst(wartosc) -> str:
    if isinstance(wartosc, bool):
        return "1" if wartosc else "0"
    if isinstance(wartosc, float):
        return repr(wartosc)
    return str(wartosc)


def z_tekstu(nazwa: str, tekst: str | None):
    if tekst is None:
        return None
    if nazwa in CECHY_LOGICZNE:
        return tekst == "1"
    if nazwa in CECHY_LICZBOWE:
        return float(tekst)
    if nazwa in CECHY_TEKSTOWE:
        return tekst
    return int(tekst)


def zapisz_cechy(p, id_zdarzenia: str, cechy: dict) -> None:
    """Cechy zdarzenia do `cechy:{id}`; pusta cecha (None) to brak pola."""
    pola = {k: na_tekst(v) for k, v in cechy.items() if v is not None}
    p.delete(CECHY + id_zdarzenia)
    if pola:
        p.hset(CECHY + id_zdarzenia, mapping=pola)
