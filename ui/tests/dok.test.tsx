import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { EkranDoku, KLUCZ_MAGAZYNIERA } from "@/components/EkranDoku";
import { WidokSporu } from "@/components/WidokSporu";
import { kartony, opisRoznicy, palety, porownaj } from "@/lib/doki";
import type { Dok, OperacjaDoku, SporSzczegoly } from "@/lib/typy";

const tekst = (el: HTMLElement) => (el.textContent ?? "").replace(/[  ]/g, " ");
const bladFormularza = () => within(screen.getByRole("form", { name: "Korekta liczby" })).getByRole("alert");

// Dane w kształcie odpowiedzi GET /doki/{id_doku}; wymyślone na potrzeby testu.
function operacja(zmiany: Partial<OperacjaDoku> = {}): OperacjaDoku {
  return {
    id_doku: 17,
    modul: "dok-modul-1",
    nr_operacji: "OP0043293",
    nr_dokumentu: "PZ/2026/043293",
    typ: "PZ",
    stan: "zamkniete",
    palety: 4,
    kartony: 36,
    palety_wg_dokumentu: 7,
    kartony_wg_dokumentu: 36,
    prog_niezgodnosci: 2,
    wynik: "niezgodnosc_do_potwierdzenia",
    po_korekcie: null,
    korekta: null,
    liczba_korekt: 0,
    klatki: 587,
    start: "2026-12-11T08:00:00",
    koniec: "2026-12-11T08:01:00",
    ...zmiany,
  };
}

const POWODY = {
  paleta_pietrowa: "dwie palety na jednym wózku (jedna na drugiej)",
  inny: "inny powód (opisz)",
};

function dok(zmiany: Partial<OperacjaDoku> = {}): Dok {
  return { ...operacja(zmiany), magazynierzy: ["MG05", "MG06"], powody: POWODY };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("porównanie z dokumentem", () => {
  it("odmienia liczby i opisuje kierunek różnicy", () => {
    expect([palety(1), palety(3), palety(5), palety(22)]).toEqual(["1 paleta", "3 palety", "5 palet", "22 palety"]);
    expect([kartony(1), kartony(2), kartony(12)]).toEqual(["1 karton", "2 kartony", "12 kartonów"]);
    expect(opisRoznicy(-3)).toBe("o 3 mniej niż w dokumencie");
    expect(opisRoznicy(2)).toBe("o 2 więcej niż w dokumencie");
  });

  it("po zakończeniu: alert od progu, mała różnica bez alarmu", () => {
    expect(porownaj(operacja()).poziom).toBe("roznica");
    expect(porownaj(operacja()).zdania[0]).toBe("Palet jest o 3 mniej niż w dokumencie.");
    const mala = porownaj(operacja({ palety: 6 }));
    expect(mala.poziom).toBe("zgodne");
    expect(mala.zdania[0]).toContain("mniej niż 2 szt., więc bez alarmu");
    expect(porownaj(operacja({ palety_wg_dokumentu: null, kartony_wg_dokumentu: null })).poziom).toBe("brak_dokumentu");
  });

  it("w trakcie: bez alarmu, gdy brakuje do dokumentu; alarm, gdy przejechało za dużo", () => {
    const w_trakcie = porownaj(operacja({ stan: "liczy", palety: 2, kartony: 30 }));
    expect(w_trakcie.poziom).toBe("trwa");
    expect(w_trakcie.zdania[0]).toBe("Do zgodności z dokumentem brakuje jeszcze: 5 palet i 6 kartonów.");
    expect(porownaj(operacja({ stan: "liczy", palety: 9 })).poziom).toBe("roznica");
  });

  it("liczy się ostatnia korekta magazyniera", () => {
    const op = operacja({
      po_korekcie: { palety: 7, kartony: 36, roznica_palet: 0, roznica_kartonow: 0, wynik: "zgodne", zrodlo: "korekta" },
    });
    expect(porownaj(op).poziom).toBe("zgodne");
  });
});

describe("ekran przy doku", () => {
  it("pokazuje obraz, duże liczniki, dokument obok i czerwony alert", () => {
    render(<EkranDoku dok={dok()} odswiezanieMs={0} />);
    const obraz = screen.getByRole("img") as HTMLImageElement;
    expect(obraz.getAttribute("src")).toBe("/dok/podglad/OP0043293?k=0");
    const liczniki = screen.getByRole("region", { name: "Licznik i dokument" });
    expect(screen.getByLabelText("Palety: 4")).toBeTruthy();
    expect(tekst(liczniki)).toContain("w dokumencie: 7");
    const alert = screen.getByRole("alert");
    expect(tekst(alert)).toContain("Różnica z dokumentem");
    expect(tekst(alert)).toContain("Palet jest o 3 mniej niż w dokumencie.");
  });

  it("w trakcie operacji nie pozwala korygować", () => {
    render(<EkranDoku dok={dok({ stan: "liczy", palety: 2 })} odswiezanieMs={0} />);
    expect((screen.getByRole("button", { name: "Koryguj" }) as HTMLButtonElement).disabled).toBe(true);
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.getByText("Poprawić liczby można po zakończeniu operacji.")).toBeTruthy();
  });

  it("korekta: wymaga powodu i numeru, wysyła liczby i pokazuje nowy wynik", async () => {
    const zapisana = {
      ...operacja({
        po_korekcie: { palety: 6, kartony: 36, roznica_palet: -1, roznica_kartonow: 0, wynik: "zgodne", zrodlo: "korekta" },
        korekta: { kto: "MG05", kiedy: "2026-12-11T08:05:00", palety: 6, kartony: 36, powod: "paleta_pietrowa", opis_powodu: null },
        liczba_korekt: 1,
      }),
      zapisana_korekta: { id: 1, kto: "MG05", kiedy: "2026-12-11T08:05:00", palety: 6, kartony: 36, powod: "paleta_pietrowa", opis_powodu: null, blad_paczki: null },
    };
    const fetchMock = vi.fn().mockResolvedValue({ ok: true, status: 200, json: async () => zapisana });
    vi.stubGlobal("fetch", fetchMock);
    render(<EkranDoku dok={dok()} odswiezanieMs={0} />);
    fireEvent.click(screen.getByRole("button", { name: "Koryguj" }));
    fireEvent.click(screen.getByRole("button", { name: "Palety: o jeden więcej" }));
    fireEvent.click(screen.getByRole("button", { name: "Palety: o jeden więcej" }));
    fireEvent.click(screen.getByRole("button", { name: "Zapisz korektę" }));
    expect(tekst(bladFormularza())).toBe("Wybierz swój numer magazyniera.");
    fireEvent.change(screen.getByRole("combobox"), { target: { value: "MG05" } });
    fireEvent.click(screen.getByRole("button", { name: "Zapisz korektę" }));
    expect(tekst(bladFormularza())).toBe("Wybierz, dlaczego poprawiasz liczbę.");
    fireEvent.click(screen.getByLabelText(/dwie palety na jednym wózku/));
    fireEvent.click(screen.getByRole("button", { name: "Zapisz korektę" }));
    await waitFor(() => expect(fetchMock).toHaveBeenCalledTimes(1));
    const [adres, opcje] = fetchMock.mock.calls[0];
    expect(adres).toBe("/dok/korekta");
    expect(JSON.parse(opcje.body)).toEqual({
      nr_operacji: "OP0043293", palety: 6, kartony: 36, powod: "paleta_pietrowa", opis_powodu: null, kto: "MG05",
    });  // prettier-ignore
    await waitFor(() => expect(screen.getByText(/Zapisano korektę: 6 palet i 36 kartonów/)).toBeTruthy());
    expect(screen.getByLabelText("Palety: 6")).toBeTruthy();
    expect(window.localStorage.getItem(KLUCZ_MAGAZYNIERA)).toBe("MG05");
    expect(screen.queryByRole("form", { name: "Korekta liczby" })).toBeNull();
  });

  it("korekta „inny” wymaga opisu, a błąd serwera pokazuje jego komunikat", async () => {
    const fetchMock = vi.fn().mockResolvedValue({
      ok: false,
      status: 503,
      json: async () => ({ detail: "Moduł przy doku nie odpowiada. Korekta nie została zapisana, spróbuj za chwilę." }),
    });
    vi.stubGlobal("fetch", fetchMock);
    window.localStorage.setItem(KLUCZ_MAGAZYNIERA, "MG06");
    render(<EkranDoku dok={dok()} odswiezanieMs={0} />);
    fireEvent.click(screen.getByRole("button", { name: "Koryguj" }));
    fireEvent.click(screen.getByLabelText(/inny powód/));
    fireEvent.click(screen.getByRole("button", { name: "Zapisz korektę" }));
    expect(tekst(bladFormularza())).toBe("Napisz krótko, co się stało.");
    fireEvent.change(screen.getByLabelText("Co się stało?"), { target: { value: "wózek zawrócił po paletę" } });
    fireEvent.click(screen.getByRole("button", { name: "Zapisz korektę" }));
    await waitFor(() => expect(tekst(bladFormularza())).toContain("Moduł przy doku nie odpowiada"));
  });
});

describe("widok sporu", () => {
  const spor: SporSzczegoly = {
    nr_operacji: "OP0043293",
    nr_dokumentu: "PZ/2026/043293",
    typ: "PZ",
    id_doku: 17,
    data: "2026-09-01T08:00:00",
    przewoznik: "Szybkopak",
    id_przewoznika: "PR01",
    palety_wg_dokumentu: 7,
    kartony_wg_dokumentu: 36,
    palety_licznik: 4,
    kartony_licznik: 36,
    palety: 4,
    kartony: 36,
    palety_wpisane: 7,
    kartony_wpisane: 36,
    wynik_licznika: "niezgodnosc_do_potwierdzenia",
    prog_niezgodnosci: 2,
    korekta: null,
    spor_wms: null,
    przekroczenia: 40,
    przekroczenia_zaliczone: 40,
    sha256_kolazu: "ab".repeat(32),
    ma_kolaz: true,
    modul: "dok-modul-1",
    koniec_liczenia: "2026-12-11T08:01:00",
    wersja_modelu: "v4_onnx",
    tekst_dla_przewoznika: "Dotyczy operacji OP0043293: przyjęcie (PZ).",
  };

  it("pokazuje dokument, licznik, kolaż do pobrania i tekst dla przewoźnika", () => {
    render(<WidokSporu s={spor} />);
    expect(tekst(screen.getByRole("heading", { level: 1 }))).toBe("Operacja OP0043293");
    expect(tekst(screen.getByRole("alert"))).toContain("Kamera policzyła inaczej niż dokument");
    const tabela = screen.getByRole("table");
    expect(tekst(tabela)).toContain("Kamera nad bramą (licznik)4 o 3 mniej niż w dokumencie");
    const pobierz = screen.getByRole("link", { name: "Pobierz kolaż do wysłania przewoźnikowi" });
    expect(pobierz.getAttribute("href")).toBe("/spory/kolaz/OP0043293?pobierz=1");
    expect(screen.getByText(`SHA-256 pliku kolażu: ${"ab".repeat(32)}`)).toBeTruthy();
    expect(screen.getByText("Dotyczy operacji OP0043293: przyjęcie (PZ).")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Kopiuj tekst" })).toBeTruthy();
  });
});
