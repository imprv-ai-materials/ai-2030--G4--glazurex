"""Trzy powody decyzji o zdarzeniu prostym językiem (POST /score), np. „7 kont na tym urządzeniu w 7 dni”.

Powody to cechy z największym wkładem w wynik modelu (`wplyw_cech` z kontraktu `ai/fraud_model/base.py`):
- przy blokadzie i kolejce: trzy cechy, które najmocniej pchały wynik w stronę nadużycia;
- przy przepuszczeniu: trzy cechy, które najmocniej go obniżały.
Cechy z wartością idą przed pustymi (pusta cecha, np. karty przy operacji punktowej, rzadko coś wyjaśnia). Gdy cech
o właściwym znaku jest mniej niż trzy, dochodzą kolejne według wielkości wkładu. Cechy o zerowym wkładzie pomijamy.
Gdy wkładów brak (wersja bez `wplyw_cech`) albo niezerowych jest mniej niż trzy, resztę uzupełniają cechy z listy
`BEZ_WKLADOW` (najpierw te z wartością), więc powody są zawsze trzy.

Tekst opisuje wartość cechy, a pole `kierunek` mówi, czy podnosiła, czy obniżała ryzyko.
"""

from collections.abc import Callable

KIERUNKI = {True: "zwiększa ryzyko", False: "zmniejsza ryzyko"}


def liczebnik(n: int, jeden: str, kilka: str, wiele: str) -> str:
    """„1 konto”, „2 konta”, „5 kont”, „22 konta”, „12 kont” (polska odmiana po liczebniku)."""
    n = abs(int(n))
    if n == 1:
        return jeden
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return kilka
    return wiele


def _l(n: int, jeden: str, kilka: str, wiele: str) -> str:
    """„7 kont”, a przy zerze „brak kont”."""
    if int(n) == 0:
        return f"brak {wiele}"
    return f"{_liczba(n)} {liczebnik(n, jeden, kilka, wiele)}"


def _liczba(x: float, miejsca: int = 0) -> str:
    return f"{x:,.{miejsca}f}".replace(",", " ").replace(".", ",")


def _dni(n: int) -> str:
    return "1 dzień" if int(n) == 1 else f"{_liczba(n)} dni"


RODZAJE = {
    "zamowienie": "zamówienie",
    "zwrot": "zwrot",
    "punkty": "operacja punktowa Club",
    "wymiana": "wymiana punktów",
    "polecenie": "polecenie Club",
    "opinia": "punkty za opinię",
}
METODY = {"karta": "kartą", "blik": "BLIK-iem", "przelew": "przelewem", "raty": "na raty", "pobranie": "przy odbiorze"}


def _wiek_konta(n: int) -> str:
    return "konto założone dziś" if n == 0 else f"konto założone {_dni(n)} temu"


def _wczesniejsze(n: int) -> str:
    if n == 0:
        return "pierwsza aktywność tego konta"
    forma = liczebnik(n, "wcześniejsza aktywność", "wcześniejsze aktywności", "wcześniejszych aktywności")
    return f"{_liczba(n)} {forma} konta (zakupy, zwroty, operacje punktowe)"


def _mediana(v: float) -> str:
    if v >= 1:
        return f"kwota {_liczba(v, 1)} razy wyższa niż zwykle na tym koncie"
    return f"kwota niższa niż zwykle na tym koncie ({_liczba(v, 2)} zwykłej kwoty)"


def _sasiedzi(n: int) -> str:
    if n == 0:
        return "żadne inne konto nie używa tych samych urządzeń, kart ani adresów"
    return f"wspólne urządzenia, karty lub adresy z {_liczba(n)} {'innym kontem' if n == 1 else 'innymi kontami'}"


def _konta_komponentu(n: int) -> str:
    if n <= 1:
        return "konto bez powiązań z innymi kontami"
    return f"{_l(n, 'konto', 'konta', 'kont')} w jednej sieci powiązań (wspólne urządzenia, karty, adresy)"


# cecha -> (tekst dla wartości, tekst dla pustej wartości)
TEKSTY: dict[str, tuple[Callable, str]] = {
    "kwota_pln": (lambda v: f"kwota {_liczba(v, 2)} zł", "brak kwoty"),
    "godzina_lokalna": (lambda v: f"zdarzenie między {int(v)}:00 a {int(v)}:59", "brak godziny"),
    "typ_zdarzenia": (lambda v: f"rodzaj zdarzenia: {RODZAJE.get(v, v)}", "brak typu"),
    "rodzaj_zdarzenia": (lambda v: f"rodzaj zdarzenia: {RODZAJE.get(v, v)}", "brak rodzaju"),
    "metoda_platnosci": (lambda v: f"płatność {METODY.get(v, v)}", "zdarzenie bez płatności"),
    "zamowienia_urzadzenia_1h": (
        lambda v: f"{_l(v, 'zamówienie', 'zamówienia', 'zamówień')} z tego urządzenia w ostatniej godzinie",
        "zdarzenie bez urządzenia",
    ),
    "zamowienia_urzadzenia_24h": (
        lambda v: f"{_l(v, 'zamówienie', 'zamówienia', 'zamówień')} z tego urządzenia w ostatnich 24 godzinach",
        "zdarzenie bez urządzenia",
    ),
    "konta_urzadzenia_7d": (
        lambda v: f"{_l(v, 'konto', 'konta', 'kont')} na tym urządzeniu w 7 dni",
        "zdarzenie bez urządzenia",
    ),
    "karty_konta_24h": (
        lambda v: f"{_l(v, 'karta płatnicza', 'karty płatnicze', 'kart płatniczych')} na koncie w ostatnich 24 h",
        "nie dotyczy operacji punktowej",
    ),
    "odmowy_urzadzenia_60min": (
        lambda v: f"{_l(v, 'odmowa', 'odmowy', 'odmów')} płatności przez bank na tym urządzeniu w ostatniej godzinie",
        "zdarzenie bez urządzenia",
    ),
    "wiek_konta_dni": (_wiek_konta, "nieznany wiek konta"),
    "wczesniejsze_zdarzenia_konta": (_wczesniejsze, "brak historii konta"),
    "kwota_do_mediany_konta": (_mediana, "brak wcześniejszych kwot tego rodzaju na koncie"),
    "nowe_urzadzenie_konta": (
        lambda v: "nowe urządzenie dla tego konta" if v else "urządzenie znane z wcześniejszej aktywności konta",
        "bez urządzenia albo bez historii konta",
    ),
    "zmiana_adresu_na_paczkomat": (
        lambda v: (
            "dostawa do paczkomatu, do którego konto wcześniej nie wysyłało" if v else "bez zmiany na nowy paczkomat"
        ),
        "nie dotyczy (to nie zamówienie albo pierwsza dostawa konta)",
    ),
    "zwroty_konta_90d": (
        lambda v: f"{_l(v, 'zwrot', 'zwroty', 'zwrotów')} na koncie w ostatnich 90 dniach",
        "nie dotyczy operacji punktowej",
    ),
    "polecenia_czlonka_bez_weryfikacji": (
        lambda v: f"{_l(v, 'polecenie', 'polecenia', 'poleceń')} Club bez zakupu weryfikującego mimo 46 dni",
        "zdarzenie bez członka Club",
    ),
    "wymiany_punktow_czlonka_24h": (
        lambda v: f"{_l(v, 'wymiana', 'wymiany', 'wymian')} punktów w ostatnich 24 godzinach",
        "zdarzenie bez członka Club",
    ),
    "konta_urzadzenia_30d": (
        lambda v: f"{_l(v, 'konto', 'konta', 'kont')} na tym urządzeniu w 30 dni",
        "zdarzenie bez urządzenia",
    ),
    "konta_karty_30d": (
        lambda v: f"karta użyta przez {_l(v, 'konto', 'konta', 'kont')} w 30 dni",
        "zdarzenie bez karty",
    ),
    "wezly_komponentu": (
        lambda v: (
            "konto bez powiązań w grafie z ostatnich 30 dni"
            if v <= 1
            else f"sieć powiązań konta: {_l(v, 'element', 'elementy', 'elementów')} (konta, urządzenia, karty, adresy)"
        ),
        "brak sieci powiązań",
    ),
    "konta_komponentu": (_konta_komponentu, "brak sieci powiązań"),
    "polecenia_w_komponencie": (
        lambda v: f"{_l(v, 'polecenie', 'polecenia', 'poleceń')} Club w sieci powiązanych kont w 30 dni",
        "brak sieci powiązań",
    ),
    "wiek_najmlodszego_konta_dni": (
        lambda v: f"najmłodsze konto w sieci powiązań ma {_dni(v)}",
        "nieznany wiek kont w sieci",
    ),
    "sasiedzi_30d": (_sasiedzi, "brak sieci powiązań"),
    "sasiedzi_z_etykieta": (
        lambda v: f"{_l(v, 'powiązane konto', 'powiązane konta', 'powiązanych kont')} z potwierdzonym nadużyciem",
        "brak sieci powiązań",
    ),
}

# Kolejność powodów dla wersji bez `wplyw_cech`: cechy, które zwykle najwięcej mówią analitykowi.
BEZ_WKLADOW = (
    "odmowy_urzadzenia_60min",
    "konta_urzadzenia_7d",
    "karty_konta_24h",
    "sasiedzi_z_etykieta",
    "nowe_urzadzenie_konta",
    "kwota_do_mediany_konta",
    "wiek_konta_dni",
    "kwota_pln",
)


def tekst(cecha: str, wartosc) -> str:
    opis, pusta = TEKSTY[cecha]
    return pusta if wartosc is None else opis(wartosc)


def trzy_powody(cechy: dict, wplyw: dict[str, float] | None, decyzja: str) -> list[dict]:
    """Trzy powody: cecha, jej wartość, wkład w wynik modelu, kierunek i tekst."""
    wybrane: list[tuple[str, float | None]] = []
    if wplyw is not None:
        niezerowe = [(k, v) for k, v in wplyw.items() if k in TEKSTY and v != 0]
        w_strone_naduzycia = decyzja != "przepusc"

        # cechy z wartością przed pustymi (np. „nie dotyczy operacji punktowej”), potem według wielkości wkładu
        def kolejnosc(kv):
            return (cechy.get(kv[0]) is None, -abs(kv[1]))

        zgodne = sorted((kv for kv in niezerowe if (kv[1] > 0) == w_strone_naduzycia), key=kolejnosc)
        reszta = sorted((kv for kv in niezerowe if kv not in zgodne), key=kolejnosc)
        wybrane = (zgodne + reszta)[:3]
    # Gdy wkładów brak albo jest ich mniej niż trzy: cechy z listy BEZ_WKLADOW, najpierw te z wartością.
    uzyte = {k for k, _ in wybrane}
    zapas = [k for k in BEZ_WKLADOW if cechy.get(k) not in (None, 0, False)] + list(BEZ_WKLADOW)
    for k in zapas:
        if len(wybrane) == 3:
            break
        if k not in uzyte:
            wybrane.append((k, None if wplyw is None else wplyw.get(k)))
            uzyte.add(k)
    return [
        {
            "cecha": k,
            "wartosc": cechy.get(k),
            "wplyw": None if v is None else round(float(v), 4),
            "kierunek": None if not v else KIERUNKI[v > 0],
            "tekst": tekst(k, cechy.get(k)),
        }
        for k, v in wybrane
    ]
