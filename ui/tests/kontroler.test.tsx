import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { EkranKontrolera } from "@/components/EkranKontrolera";
import { RaportJakosci } from "@/components/RaportJakosci";
import { KLUCZ_KONTROLERA } from "@/components/WyborKontrolera";
import { nastepnaBezDecyzji, pewnosc, szansaDobrej, zgodnaZModelem } from "@/lib/jakosc";
import type { Plytka, RaportJakosci as Raport, ZapisanaKorekta } from "@/lib/typy";

const tekst = (el: HTMLElement) => (el.textContent ?? "").replace(/[  ]/g, " ");

// Dane w kształcie odpowiedzi GET /kontroler/plytki; wymyślone na potrzeby testu.
function plytka(i: number, klasa: string, decyzja: Plytka["decyzja"] = null): Plytka {
  return {
    stacja: "sortownia-l3",
    id: i.toString(16).padStart(32, "0"),
    czas_przyjecia: `2026-12-10T07:1${i}:00`,
    id_zdjecia: `IMG-00000${i}`,
    linia: 3,
    id_partii: "P-261210-L3-A",
    klasa,
    pewnosc: 0.94,
    p_ok: 0.012,
    prawdopodobienstwa: { ok: 0.012, [klasa]: 0.94 },
    klasa_gradcam: klasa,
    prog_p_ok: 0.05182,
    prog_zatwierdzony: false,
    wersja_modelu: "v4_onnx (fp32)",
    ma_zdjecie: true,
    ma_mape: true,
    decyzja,
  };
}

const PLYTKI = [
  plytka(1, "pekniecie"),
  plytka(2, "wypaczenie", { decyzja: "wypaczenie", kontroler: "KT08", kiedy: "2026-12-10T07:30:00", klikniecia: 1 }),
  plytka(3, "naklucie_szkliwa"),
];

function zapisana(decyzja: ZapisanaKorekta["decyzja"], klikniecia: number): ZapisanaKorekta {
  return {
    id_korekty: klikniecia,
    stacja: "sortownia-l3",
    id: PLYTKI[0].id,
    kontroler: "KT08",
    kiedy: "2026-12-10T07:40:00",
    decyzja,
    klasa_modelu: "pekniecie",
    obowiazujaca: decyzja,
    klikniecia,
    zgodna_z_modelem: decyzja === "pekniecie",
  };
}

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.localStorage.clear();
});

describe("ekran kontrolera", () => {
  it("pokazuje werdykt, pewność, mapę uwagi i przyciski decyzji", () => {
    render(<EkranKontrolera plytki={PLYTKI} kontrolerzy={["KT08", "KT09"]} poczatek={0} />);
    const werdykt = screen.getByRole("region", { name: "Werdykt i decyzja" });
    expect(tekst(werdykt)).toContain("Model widzi: pęknięciewada krytyczna");
    expect(tekst(werdykt)).toContain("Pewność modelu: 94%");
    const zdjecie = screen.getByRole("img") as HTMLImageElement;
    expect(zdjecie.getAttribute("src")).toBe(`/kontroler/zdjecie/sortownia-l3/${PLYTKI[0].id}/gradcam`);
    fireEvent.click(screen.getByRole("button", { name: "Samo zdjęcie" }));
    expect((screen.getByRole("img") as HTMLImageElement).getAttribute("src")).toContain("/zdjecie");
    for (const nazwa of ["To nie wada", "pęknięcie (krytyczna)", "odprysk (krytyczna)", "plama szkliwa", "odchyłka odcienia", "wypaczenie", "Inna wada (nie ma jej w instrukcji)"]) {
      expect(screen.getByRole("button", { name: nazwa })).toBeTruthy();
    }
  });

  it("bez wybranego kontrolera nie zapisuje i prosi o wybór", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    render(<EkranKontrolera plytki={PLYTKI} kontrolerzy={["KT08"]} poczatek={0} />);
    fireEvent.click(screen.getByRole("button", { name: "To nie wada" }));
    expect(screen.getByRole("alert").textContent).toContain("wybierz swój numer kontrolera");
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("zapisuje każde kliknięcie, a obowiązuje ostatnie", async () => {
    window.localStorage.setItem(KLUCZ_KONTROLERA, "KT08");
    const odpowiedzi = [zapisana("odprysk", 1), zapisana("pekniecie", 2)];
    const fetchMock = vi.fn(async () => new Response(JSON.stringify(odpowiedzi.shift()), { status: 201 }));
    vi.stubGlobal("fetch", fetchMock);
    render(<EkranKontrolera plytki={PLYTKI} kontrolerzy={["KT08"]} poczatek={0} />);

    fireEvent.click(screen.getByRole("button", { name: "odprysk (krytyczna)" }));
    await waitFor(() => expect(tekst(screen.getByRole("status"))).toContain("Zapisano: odprysk"));
    expect(tekst(screen.getByRole("status"))).toContain("Model wskazał: pęknięcie, więc to korekta");
    expect(screen.getByRole("button", { name: "odprysk (krytyczna)" }).getAttribute("aria-pressed")).toBe("true");
    const [adres, opcje] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(adres).toBe("/kontroler/korekta");
    expect(JSON.parse(String(opcje.body))).toEqual({
      stacja: "sortownia-l3",
      id: PLYTKI[0].id,
      kontroler: "KT08",
      decyzja: "odprysk",
    });

    fireEvent.click(screen.getByRole("button", { name: "pęknięcie (krytyczna)" }));
    await waitFor(() => expect(tekst(screen.getByRole("status"))).toContain("Zapisano: pęknięcie"));
    expect(tekst(screen.getByRole("status"))).toContain("Zgadzasz się z modelem");
    expect(tekst(screen.getByRole("status"))).toContain("liczy się ostatnie kliknięcie");
    expect(tekst(screen.getByRole("status"))).toContain("2 kliknięć");
    expect(screen.getByRole("button", { name: "odprysk (krytyczna)" }).getAttribute("aria-pressed")).toBe("false");
    expect(fetchMock).toHaveBeenCalledTimes(2);
  });

  it("przechodzi do następnej płytki bez decyzji, pomijając sprawdzone", () => {
    render(<EkranKontrolera plytki={PLYTKI} kontrolerzy={["KT08"]} poczatek={0} />);
    fireEvent.click(screen.getByRole("button", { name: "Następna płytka bez decyzji →" }));
    expect(tekst(screen.getByRole("region", { name: "Werdykt i decyzja" }))).toContain("Model widzi: nakłucie szkliwa");
    expect(tekst(screen.getByRole("region", { name: "Werdykt i decyzja" }))).toContain("nie ma jej w instrukcji");
  });

  it("reguły pomocnicze: następna bez decyzji z zawinięciem i nakłucie jako inna wada", () => {
    expect(nastepnaBezDecyzji(PLYTKI, 2)).toBe(0);
    expect(nastepnaBezDecyzji([PLYTKI[1]], 0)).toBeNull();
    expect(zgodnaZModelem("naklucie_szkliwa", "inna_wada")).toBe(true);
    expect(zgodnaZModelem("pekniecie", "ok")).toBe(false);
  });

  it("nie pokazuje pewności 100% ani szansy 0,0%", () => {
    const bez = (s: string) => s.replace(/[\u00a0\u202f]/g, " ");
    expect(pewnosc(0.9997)).toBe("ponad 99%");
    expect(bez(pewnosc(0.94))).toBe("94%");
    expect(szansaDobrej(0.00003)).toBe("mniej niż 0,1%");
    expect(bez(szansaDobrej(0.0123))).toBe("1,2%");
  });
});

// Dane w kształcie odpowiedzi GET /jakosc/raport; wymyślone na potrzeby testu.
const RAPORT: Raport = {
  dzien: "2026-12-10",
  limit_kontrolera: { odsetek: 0.1, podal: "Grzegorz Lis (kierownik jakości); przekazane", data: "2026-12-10" },
  wymog_krytycznych: { odsetek: 0.97, podal: "Grzegorz Lis (kierownik jakości)", data: "2026-12-10" },
  godziny: [
    { zmiana: "A", godzina_zmiany: 1, od: "06:00", do: "07:00", plytki: 200, do_kontrolera: 8, odsetek: 0.04 },
    { zmiana: "A", godzina_zmiany: 2, od: "07:00", do: "08:00", plytki: 100, do_kontrolera: 15, odsetek: 0.15 },
  ],
  korekty: {
    do_kontrolera: 23,
    sprawdzone: 20,
    czeka: 3,
    zgodne: 14,
    korekty: 6,
    nie_wada: 4,
    inna_wada_z_listy: 1,
    wada_spoza: 1,
    zmiany_zdania: 2,
    krytyczne_wg_kontrolera: 5,
    kolejka_dogrywania: { zdjecia: 20, z_etykieta_do_uczenia: 18 },
  },
  dzien_audytu: "2026-09-30",
  audyt: [
    { od: "2026-09-30", do: "2026-09-30", dni: 1, linia: null, brak_danych: false, zatrzymane: 1800, skontrolowane_w_audycie: 4917, krytyczne_w_audycie: 0, co_ktora_plytka_w_audycie: 21.3, przepuszczone_szacunek: 0, zatrzymane_na_100: 100 },
    { od: "2026-09-01", do: "2026-09-30", dni: 30, linia: null, brak_danych: false, zatrzymane: 54000, skontrolowane_w_audycie: 150000, krytyczne_w_audycie: 14, co_ktora_plytka_w_audycie: 21.2, przepuszczone_szacunek: 290, zatrzymane_na_100: 99.47 },
  ],
  audyt_linie: [],
};

describe("raport jakości", () => {
  it("mówi prostym językiem, ile płytek poszło do kontrolera i zaznacza godzinę powyżej limitu", () => {
    render(<RaportJakosci raport={RAPORT} />);
    const t = tekst(document.body);
    expect(t).toContain("Stacja oceniła 300 płytek i wysłała do kontrolera 23, czyli 7,7 na 100");
    expect(t).toContain("1 godzina przekroczyła limit 10 na 100");
    const wiersz = screen.getByText(/powyżej limitu/).closest("tr")!;
    expect(wiersz.className).toBe("ponad-limit");
    expect(tekst(wiersz)).toContain("07:00–08:00");
  });

  it("pokazuje korekty i wynik audytu wobec wymogu, bez żargonu", () => {
    render(<RaportJakosci raport={RAPORT} />);
    const t = tekst(document.body);
    expect(t).toContain("6razy kontroler poprawił model");
    expect(t).toContain("„To nie wada”: model niepotrzebnie zatrzymał dobrą płytkę4");
    expect(t).toContain("na każde 100 płytek z pęknięciem albo odpryskiem sortownia zatrzymała 99,5");
    expect(t).toContain("co najmniej 97 na 100, więc jest spełniony");
    expect(t).toContain("wynik jednego dnia mocno skacze");
    expect(t.toLowerCase()).not.toMatch(/recall|p99|grad-cam|próg p\(ok\)/);
  });
});
