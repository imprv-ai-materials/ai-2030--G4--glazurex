import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { KLUCZ_ANALITYKA } from "@/components/DecyzjaAnalityka";
import { opisGrafu, rozmiesc } from "@/components/MiniGraf";
import { WyborAnalityka } from "@/components/WyborAnalityka";
import { ZgloszenieKolejki } from "@/components/ZgloszenieKolejki";
import { formaLiczby } from "@/lib/format";
import type { GrafPowiazan, Zgloszenie } from "@/lib/typy";

const tekst = (el: HTMLElement) => (el.textContent ?? "").replace(/[\u00a0\u202f]/g, " ");

// Dane w kształcie odpowiedzi GET /kolejka; wymyślone na potrzeby testu.
const GRAF: GrafPowiazan = {
  wezly: [
    { id: "K1", rodzaj: "konto", zdarzenie: true, etykieta: false },
    { id: "urzadzenie:D1", rodzaj: "urzadzenie", zdarzenie: false, etykieta: false },
    { id: "karta:P1", rodzaj: "karta", zdarzenie: false, etykieta: false },
    { id: "K2", rodzaj: "konto", zdarzenie: false, etykieta: true },
    { id: "K3", rodzaj: "konto", zdarzenie: false, etykieta: false },
  ],
  krawedzie: [
    ["K1", "urzadzenie:D1"],
    ["K1", "karta:P1"],
    ["K2", "urzadzenie:D1"],
    ["K3", "karta:P1"],
  ],
  obciete: false,
};

const ZGLOSZENIE: Zgloszenie = {
  pozycja: 3,
  id_zdarzenia: "E0000042",
  typ_zdarzenia: "zamowienie",
  rodzaj_zdarzenia: "zamowienie",
  kwota_pln: 2346.79,
  metoda_platnosci: "blik",
  czas_lokalny: "2026-09-30T21:15:00",
  powody: ["kwota 2 346,79 zł", "płatność BLIK-iem", "7 kont na tym urządzeniu w 7 dni"],
  graf: GRAF,
  decyzja: null,
};

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("zgłoszenie w kolejce analityka", () => {
  it("pokazuje typ, kwotę, trzy powody, mini-graf i przyciski, ale nie p ani oczekiwanej straty", () => {
    render(<ZgloszenieKolejki zgloszenie={ZGLOSZENIE} />);
    const karta = screen.getByRole("article");
    const t = tekst(karta);
    expect(screen.getByRole("heading", { level: 2 }).textContent).toContain("Zamówienie, płatność BLIK-iem");
    expect(t).toContain("2346,79 zł");
    const powody = within(karta).getAllByRole("listitem");
    expect(powody.map((li) => li.textContent)).toEqual(ZGLOSZENIE.powody);
    expect(within(karta).getByRole("img").getAttribute("aria-label")).toContain("Powiązane konta");
    expect(within(karta).getByRole("button", { name: "Oszustwo" })).toBeTruthy();
    expect(within(karta).getByRole("button", { name: "Uczciwe" })).toBeTruthy();
    // ekran nie zdradza liczb modelu ani tego, że zgłoszenie jest z eksploracji
    expect(t).not.toMatch(/prawdopodob|oczekiwan|strat|eksplor|losow/i);
    expect(t).not.toMatch(/\bp\s*=/);
  });

  it("operacja punktowa ma swój rodzaj zamiast metody płatności", () => {
    render(
      <ZgloszenieKolejki
        zgloszenie={{ ...ZGLOSZENIE, typ_zdarzenia: "punkty", rodzaj_zdarzenia: "wymiana", metoda_platnosci: null }}
      />,
    );
    expect(screen.getByRole("heading", { level: 2 }).textContent).toContain("Operacja punktowa Club: wymiana punktów");
  });
});

describe("mini-graf powiązanych kont", () => {
  it("opisuje powiązania słowami, z poprawną odmianą, i zaznacza konto z nadużyciem znakiem ×", () => {
    expect(opisGrafu(GRAF)).toBe(
      "Konto używało w 30 dniach: urządzenie, karta. Tych samych używają 2 inne konta. " +
        "× 1 konto z nadużyciem potwierdzonym przed dniem zgłoszenia.",
    );
    render(<ZgloszenieKolejki zgloszenie={ZGLOSZENIE} />);
    expect(screen.getByText("×")).toBeTruthy();
  });

  it("rozmieszcza każdy węzeł, a konto zgłoszenia stoi w środku", () => {
    const pozycje = rozmiesc(GRAF);
    expect(pozycje.size).toBe(GRAF.wezly.length);
    expect(pozycje.get("K1")).toEqual({ x: 120, y: 85 });
  });

  it("konto bez powiązań", () => {
    const sam: GrafPowiazan = { wezly: [GRAF.wezly[0]], krawedzie: [], obciete: false };
    expect(opisGrafu(sam)).toBe("Konto bez powiązań w ostatnich 30 dniach.");
  });

  it("odmiana liczebników", () => {
    const f = (n: number) => `${n} ${formaLiczby(n, "konto", "konta", "kont")}`;
    expect([1, 2, 4, 5, 12, 14, 22, 25].map(f)).toEqual([
      "1 konto",
      "2 konta",
      "4 konta",
      "5 kont",
      "12 kont",
      "14 kont",
      "22 konta",
      "25 kont",
    ]);
  });
});

describe("decyzja analityka", () => {
  beforeEach(() => window.localStorage.clear());

  it("bez wybranego analityka nie wysyła decyzji i mówi, co zrobić", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<ZgloszenieKolejki zgloszenie={ZGLOSZENIE} />);
    fireEvent.click(screen.getByRole("button", { name: "Oszustwo" }));
    expect((await screen.findByRole("alert")).textContent).toContain("wybierz siebie");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("wysyła analityka, decyzję i powód do panelu i pokazuje zapisaną decyzję", async () => {
    window.localStorage.setItem(KLUCZ_ANALITYKA, "A02");
    const fetchMock = vi.fn(async (_adres: string, _opcje: RequestInit) =>
      Response.json(
        { analityk: "A02", kiedy: "2026-12-09T10:15:00", decyzja: "uczciwe", powod: "klient znany od lat" },
        { status: 201 },
      ),
    );
    vi.stubGlobal("fetch", fetchMock);
    render(<ZgloszenieKolejki zgloszenie={ZGLOSZENIE} />);
    fireEvent.change(screen.getByLabelText(/Powód/), { target: { value: "  klient znany od lat " } });
    fireEvent.click(screen.getByRole("button", { name: "Uczciwe" }));
    const status = await screen.findByRole("status");
    expect(tekst(status)).toContain("Zapisano: uczciwe (A02, 9 grudnia 2026");
    expect(tekst(status)).toContain("klient znany od lat");
    const [adres, opcje] = fetchMock.mock.calls[0];
    expect(adres).toBe("/kolejka/decyzja");
    expect(JSON.parse(String(opcje.body))).toEqual({
      id_zdarzenia: "E0000042",
      analityk: "A02",
      decyzja: "uczciwe",
      powod: "klient znany od lat",
    });
  });

  it("błąd API pokazuje komunikat z API", async () => {
    window.localStorage.setItem(KLUCZ_ANALITYKA, "A99");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => Response.json({ detail: "Nieznany analityk A99." }, { status: 422 })),
    );
    render(<ZgloszenieKolejki zgloszenie={ZGLOSZENIE} />);
    fireEvent.click(screen.getByRole("button", { name: "Oszustwo" }));
    expect((await screen.findByRole("alert")).textContent).toBe("Nieznany analityk A99.");
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("zgłoszenie z wcześniejszą decyzją pokazuje ją od razu", () => {
    render(
      <ZgloszenieKolejki
        zgloszenie={{
          ...ZGLOSZENIE,
          decyzja: { analityk: "A01", kiedy: "2026-12-08T08:00:00", decyzja: "oszustwo", powod: null },
        }}
      />,
    );
    expect(tekst(screen.getByRole("status"))).toContain("Zapisano: oszustwo (A01");
  });
});

describe("wybór analityka", () => {
  it("pamięta wybór w przeglądarce", async () => {
    render(<WyborAnalityka analitycy={[{ id_analityka: "A01", imie: "Ewa" }, { id_analityka: "A02", imie: "Piotr" }]} />);
    const lista = screen.getByRole("combobox");
    fireEvent.change(lista, { target: { value: "A02" } });
    await waitFor(() => expect(window.localStorage.getItem(KLUCZ_ANALITYKA)).toBe("A02"));
    fireEvent.change(lista, { target: { value: "" } });
    expect(window.localStorage.getItem(KLUCZ_ANALITYKA)).toBeNull();
  });
});
