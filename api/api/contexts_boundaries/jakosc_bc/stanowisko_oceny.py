"""Stanowisko oceny zdjęć płytek w Label Studio: projekt „Wady płytek”, zadania z podpowiedzią modelu i odczyt ocen.

Oceniający wybiera jedną z ośmiu odpowiedzi: `ok` i pięć wad z instrukcji wad (`KLASY` z `ai/wady_model/base.py`),
`inna_wada` (wada spoza instrukcji, np. nakłucie szkliwa) albo `nie_wiem`. Na ekranie widzi polskie nazwy, a w wyniku
zostaje kod (`alias`), ten sam co w `etykieta_haliny` symulacji anotatora i w `KLASY`. Do douczania modelu nadają się
tylko odpowiedzi z `KLASY`; `inna_wada` i `nie_wiem` zostają w Label Studio i w bazie operacyjnej, ale nie uczą modelu.

Podgląd predykcji: każde zadanie dostaje predykcję Label Studio (klasa o najwyższym p, `score` = to p, `model_version`
= model, który ocenił pulę w tej rundzie; widać ją w tabeli zadań i w panelu predykcji) oraz pole tekstowe z p trzech
najbardziej prawdopodobnych klas i entropią. Ocena należy do człowieka: predykcja nie wypełnia odpowiedzi za niego.

Uruchomienie z katalogu głównego (zakłada projekt, magazyn zdjęć puli i konto Haliny, jeśli ich nie ma):

    PYTHONPATH=api poetry run python -m api.contexts_boundaries.jakosc_bc.stanowisko_oceny
"""

import math

from api.adapters.label_studio.klient import KlientLabelStudio, adres_pliku
from api.ai.wady_model.base import KLASY

TYTUL = "Wady płytek"
NAZWY = {
    "ok": "dobra (ok)",
    "pekniecie": "pęknięcie",
    "odprysk": "odprysk",
    "plama_szkliwa": "plama szkliwa",
    "odchylka_odcienia": "odchyłka odcienia",
    "wypaczenie": "wypaczenie",
    "inna_wada": "inna wada (spoza instrukcji)",
    "nie_wiem": "nie wiem",
}
WERDYKTY: tuple[str, ...] = (*KLASY, "inna_wada", "nie_wiem")
POLE_OCENY, POLE_ZDJECIA = "klasa", "zdjecie"
HALINA = {"email": "halina.mazur@glazurex.local", "nazwa": "halina.mazur", "imie": "Halina", "nazwisko": "Mazur"}

KONFIGURACJA = f"""<View>
  <Header value="$naglowek" size="5"/>
  <Image name="{POLE_ZDJECIA}" value="$obraz" zoom="true" zoomControl="true" brightnessControl="true"
         contrastControl="true" maxWidth="640px"/>
  <Choices name="{POLE_OCENY}" toName="{POLE_ZDJECIA}" choice="single-radio" showInline="true" required="true">
{chr(10).join(f'    <Choice value="{NAZWY[k]}" alias="{k}" hotkey="{i}"/>' for i, k in enumerate(WERDYKTY))}
  </Choices>
  <Header value="Podpowiedź modelu (tylko podgląd, nie zastępuje oceny)" size="6"/>
  <Text name="podpowiedz" value="$podpowiedz"/>
</View>"""

INSTRUKCJA = (
    "Oceń płytkę według instrukcji wad działu jakości (data/docs/instrukcja_wad_jakosc.md). Karta szarości 18% "
    "w lewym dolnym rogu to wzorzec do oceny odcienia. „Inna wada”: płytka ma wadę, której nie ma w instrukcji. "
    "„Nie wiem”: nie da się ocenić ze zdjęcia. Podpowiedź modelu to tylko podgląd."
)


def wynik_wyboru(kod: str) -> list[dict]:
    """Wynik Label Studio (anotacja albo predykcja) z jedną odpowiedzią `kod` z `WERDYKTY`."""
    if kod not in WERDYKTY:
        raise ValueError(f"Nieznana odpowiedź {kod!r}; dozwolone: {WERDYKTY}.")
    return [{"from_name": POLE_OCENY, "to_name": POLE_ZDJECIA, "type": "choices", "value": {"choices": [kod]}}]


def entropia(p: dict[str, float]) -> float:
    return float(-sum(v * math.log(v) for v in p.values() if v > 0))


def podpowiedz(p: dict[str, float], model: str) -> str:
    """Tekst podglądu: trzy najbardziej prawdopodobne klasy i entropia (0 = model pewny, ln 6 ≈ 1,79 = zgaduje)."""
    najlepsze = sorted(p.items(), key=lambda kv: -kv[1])[:3]
    klasy = " · ".join(f"{NAZWY[k]} {round(100 * v)}%" for k, v in najlepsze)
    return f"Model {model}: {klasy}; niepewność (entropia) {entropia(p):.2f} z {math.log(len(KLASY)):.2f}".replace(
        ".", ","
    )


def zadanie(wiersz: dict, p: dict[str, float], model: str, przebieg: str, runda: int) -> dict:
    """Zadanie Label Studio dla zdjęcia puli (`wiersz`: id_zdjecia, sciezka, linia, strumien) z predykcją modelu."""
    sciezka = wiersz["sciezka"].removeprefix("data/obrazy/")
    klasa = max(p, key=p.get)
    strumien = "pojemnik „do decyzji”" if wiersz["strumien"] == "pojemnik_do_decyzji" else "taśma"
    return {
        "data": {
            "obraz": adres_pliku(sciezka),
            "id_zdjecia": wiersz["id_zdjecia"],
            "linia": int(wiersz["linia"]),
            "strumien": wiersz["strumien"],
            "przebieg": przebieg,
            "runda": int(runda),
            "naglowek": f"{wiersz['id_zdjecia']} · linia {int(wiersz['linia'])} · {strumien}",
            "podpowiedz": podpowiedz(p, model),
        },
        "predictions": [{"model_version": model, "score": round(float(p[klasa]), 6), "result": wynik_wyboru(klasa)}],
    }


def werdykt(zadanie_ls: dict) -> dict | None:
    """Ostatnia nieanulowana anotacja zadania: kod odpowiedzi, numer anotacji i kto ocenił; None, gdy brak oceny."""
    anotacje = [a for a in zadanie_ls.get("annotations", []) if not a.get("was_cancelled")]
    if not anotacje:
        return None
    ostatnia = max(anotacje, key=lambda a: (a.get("updated_at") or "", a["id"]))
    wybory = [r["value"]["choices"] for r in ostatnia["result"] if r.get("from_name") == POLE_OCENY]
    if len(wybory) != 1 or len(wybory[0]) != 1 or wybory[0][0] not in WERDYKTY:
        raise ValueError(f"Zadanie {zadanie_ls['id']}: anotacja {ostatnia['id']} nie ma jednej odpowiedzi z WERDYKTY.")
    kto = ostatnia.get("completed_by")
    kto = kto.get("email") if isinstance(kto, dict) else kto
    return {"werdykt": wybory[0][0], "id_anotacji": int(ostatnia["id"]), "anotator": str(kto)}


def przygotuj(klient: KlientLabelStudio | None = None) -> dict[str, int]:
    """Projekt „Wady płytek” z magazynem zdjęć puli i konto Haliny Mazur; zakłada brakujące, zwraca ich numery."""
    klient = klient or KlientLabelStudio()
    projekt = next((p for p in klient.projekty() if p["title"] == TYTUL), None)
    if projekt is None:
        projekt = klient.utworz_projekt(
            {
                "title": TYTUL,
                "description": "Ocena zdjęć płytek z puli (active learning modelu wad, kontekst jakosc_bc).",
                "label_config": KONFIGURACJA,
                "expert_instruction": INSTRUKCJA,
                "show_instruction": True,
                "maximum_annotations": 1,
            }
        )
    elif projekt.get("label_config") != KONFIGURACJA:
        klient.zmien_projekt(projekt["id"], {"label_config": KONFIGURACJA})
    if not any(m["path"].endswith("/pula") for m in klient.magazyny_lokalne(projekt["id"])):
        klient.utworz_magazyn_lokalny(projekt["id"], "pula", "Zdjęcia puli (tylko do odczytu)")
    halina = next((u for u in klient.uzytkownicy() if u["email"] == HALINA["email"]), None)
    if halina is None:
        halina = klient.utworz_uzytkownika(HALINA["email"], HALINA["nazwa"], HALINA["imie"], HALINA["nazwisko"])
    return {"projekt": int(projekt["id"]), "halina": int(halina["id"])}


def main() -> None:
    numery = przygotuj()
    print(f"Projekt „{TYTUL}”: {KlientLabelStudio().adres}/projects/{numery['projekt']} (Halina: {numery['halina']})")


if __name__ == "__main__":
    main()
