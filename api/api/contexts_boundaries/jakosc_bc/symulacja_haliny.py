"""Symulacja oceniającej: Halina Mazur (brygadzistka) ocenia w Label Studio zdjęcia wybrane w rundzie active learningu.

Prawdziwa Halina oceniałaby zdjęcia na ekranie Label Studio. W kursie jej odpowiedzi są zapisane z góry w
`data/symulacja_anotatora/oceny_haliny_pula.parquet` (w bazie: `zamkniete.oceny_haliny_pula`), razem z jej pomyłkami
i odpowiedziami `nie_wiem` i `inna_wada`. Ten moduł robi to, co zrobiłaby ona: dla każdego zadania rundy bez oceny
wpisuje w Label Studio anotację z jej odpowiedzią, jako jej użytkownik. Pętla czyta potem oceny z Label Studio, a nie
z tego pliku, tak samo jak przy prawdziwej ocenie.

Zasada 1 (CLAUDE.md): plik czytamy tylko dla zdjęć wybranych w bieżącej rundzie, filtrem po `id_zdjecia` w samym
zapytaniu; `oceny_haliny` odmawia, gdy lista zdjęć jest pusta albo dłuższa niż jedna runda.
"""

from api.adapters.db.polaczenie import polacz
from api.adapters.label_studio.klient import KlientLabelStudio
from api.contexts_boundaries.jakosc_bc.stanowisko_oceny import WERDYKTY, werdykt, wynik_wyboru

NAJWIECEJ_W_RUNDZIE = 100


def oceny_haliny(id_zdjec: list[str], con=None) -> dict[str, str]:
    """Odpowiedzi Haliny dla zdjęć `id_zdjec` (jednej rundy); filtr po id w zapytaniu, nigdy cały plik."""
    id_zdjec = sorted(set(id_zdjec))
    if not id_zdjec or len(id_zdjec) > NAJWIECEJ_W_RUNDZIE:
        raise ValueError(
            f"Oceny Haliny czytamy tylko dla jednej rundy (1-{NAJWIECEJ_W_RUNDZIE} zdjęć): {len(id_zdjec)}."
        )
    con = con or polacz()
    wiersze = con.execute(
        "SELECT id_zdjecia, etykieta_haliny FROM zamkniete.oceny_haliny_pula WHERE list_contains(?, id_zdjecia)",
        [id_zdjec],
    ).fetchall()
    oceny = dict(wiersze)
    brak = [i for i in id_zdjec if i not in oceny]
    if brak:
        raise ValueError(f"Brak oceny Haliny dla {len(brak)} zdjęć, np. {brak[:3]}.")
    zle = sorted({v for v in oceny.values() if v not in WERDYKTY})
    if zle:
        raise ValueError(f"Odpowiedzi Haliny spoza WERDYKTY: {zle}.")
    return oceny


def ocen_w_label_studio(klient: KlientLabelStudio, zadania: list[dict], id_haliny: int, con=None) -> int:
    """Halina ocenia zadania rundy, które nie mają jeszcze oceny; zwraca liczbę nowych anotacji.

    `zadania`: zadania Label Studio jednej rundy (pole `data.id_zdjecia`), np. z `klient.zadania`.
    """
    bez_oceny = [z for z in zadania if werdykt(z) is None]
    if not bez_oceny:
        return 0
    oceny = oceny_haliny([z["data"]["id_zdjecia"] for z in bez_oceny], con)
    for z in bez_oceny:
        klient.dodaj_anotacje(z["id"], wynik_wyboru(oceny[z["data"]["id_zdjecia"]]), id_haliny)
    return len(bez_oceny)
