import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";

import { KartaSegmentu } from "@/components/KartaSegmentu";
import { WynikKampanii } from "@/components/WynikKampanii";

import { BEZ_WYNIKU, KARTA, SREDNIO, Z_WYNIKIEM } from "./dane";

const tekst = (el: HTMLElement) => (el.textContent ?? "").replace(/[  ]/g, " ");

afterEach(cleanup);

describe("karta segmentu", () => {
  it("pokazuje nazwę, liczby z porównaniem do Club, przykładowych klientów i listę do Mailo", () => {
    render(<KartaSegmentu karta={KARTA} srednio={SREDNIO} okno={24} grupaKontrolnaPct={10} />);

    expect(screen.getByRole("heading", { level: 2, name: "Promocyjne e-koszyki" })).toBeTruthy();
    const karta = tekst(screen.getByRole("article"));
    expect(karta).toContain("50 586");
    expect(karta).toContain("249 zł");
    expect(karta).toContain("średnio w Club 566 zł");
    expect(karta).toContain("21,6%");
    expect(karta).toContain("71,6%");
    expect(karta).toContain("45 527 do wysyłki");
    expect(karta).toContain("5059 w grupie kontrolnej"); // pl-PL nie dzieli liczb czterocyfrowych
    const klienci = screen.getAllByRole("table")[0];
    expect(tekst(within(klienci).getByRole("row", { name: /C0151100/ }))).toContain("106 dni temu");
    const przycisk = screen.getByRole("link", { name: "Pobierz listę do Mailo (CSV)" });
    expect(przycisk.getAttribute("href")).toBe("/lista/S9");
  });

  it("segment bez zatwierdzonej karty mówi, czemu nie ma nazwy", () => {
    render(
      <KartaSegmentu
        karta={{ ...KARTA, kod: "S7", nazwa: null, opis: null, karta_zatwierdzona: false }}
        srednio={SREDNIO}
        okno={24}
        grupaKontrolnaPct={10}
      />,
    );

    expect(screen.getByRole("heading", { level: 2, name: "Segment S7 (bez zatwierdzonej karty)" })).toBeTruthy();
    expect(tekst(screen.getByRole("article"))).toContain("nie przeszła weryfikacji");
  });

  it("lista niegotowa nie ma przycisku pobierania", () => {
    render(
      <KartaSegmentu
        karta={{ ...KARTA, lista: { ...KARTA.lista, gotowa: false } }}
        srednio={SREDNIO}
        okno={24}
        grupaKontrolnaPct={10}
      />,
    );

    expect(screen.queryByRole("link", { name: /Pobierz listę/ })).toBeNull();
    expect(tekst(screen.getByRole("article"))).toContain("Lista nie jest jeszcze gotowa");
  });
});

describe("wynik ostatniej kampanii", () => {
  it("bez wyniku pokazuje powód i układ, który się pojawi", () => {
    render(<WynikKampanii wynik={BEZ_WYNIKU} />);

    const sekcja = tekst(document.body);
    expect(sekcja).toContain("Jeszcze nie ma wyniku.");
    expect(sekcja).toContain("Lista z grupą kontrolną powstała po wysyłce kampanii.");
    expect(sekcja).toContain("K1 „Testowa kampania”");
    expect(screen.getByRole("table", { name: "Układ wyniku kampanii, jeszcze bez liczb" })).toBeTruthy();
  });

  it("z wynikiem pokazuje obie grupy, różnicę z przedziałem 95%, werdykt słowami i wypisy", () => {
    render(<WynikKampanii wynik={Z_WYNIKIEM} />);

    const sekcja = tekst(document.body);
    expect(sekcja).toContain("Mail zwiększył marżę");
    expect(sekcja).toContain("25,0% (90 z 360)");
    expect(sekcja).toContain("10,0% (4 z 40)");
    expect(sekcja).toContain("+4,50 zł (od 1,37 do 7,63 zł)");
    expect(sekcja).toContain("+15,0 pkt proc.");
    expect(sekcja).toContain("8,3 na 1000 wysłanych maili");
  });

  it("przedział obejmujący zero to brak pewnej różnicy", () => {
    render(<WynikKampanii wynik={{ ...Z_WYNIKIEM, werdykt: "brak_pewnej_roznicy" }} />);

    expect(tekst(document.body)).toContain("Nie widać pewnej różnicy");
  });
});
