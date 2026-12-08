// Dane testowe w kształcie odpowiedzi GET /segmenty; liczby są wymyślone na potrzeby testów, nie pokazujemy ich nigdzie.
import type { KartaSegmentu, Miary, WynikKampanii } from "@/lib/typy";

export const SREDNIO: Miary = { aov_netto: 566.4, marza_pct: 30.44, marza_na_czlonka: 762.99, online_pct: 15.59 };

export const BEZ_WYNIKU: WynikKampanii = {
  status: "brak_wyniku",
  okno_dni: 14,
  kod_powodu: "lista_po_wysylce",
  powod: "Lista z grupą kontrolną powstała po wysyłce kampanii.",
  kampania: { id_kampanii: "K1", tytul: "Testowa kampania", temat: "remont", data_wysylki: "2026-09-16" },
};

export const Z_WYNIKIEM: WynikKampanii = {
  status: "wynik",
  okno_dni: 14,
  kampania: { id_kampanii: "K2", tytul: "Druga kampania", temat: "promocja", data_wysylki: "2026-10-05" },
  z_mailem: { czlonkowie: 360, kupujacy: 90, kupujacy_pct: 25, marza_na_czlonka: 7.5, maile: 360 },
  kontrolna: { czlonkowie: 40, kupujacy: 4, kupujacy_pct: 10, marza_na_czlonka: 3 },
  roznica_marzy_na_czlonka: { wartosc: 4.5, ci95: [1.372, 7.628] },
  roznica_kupujacych_pkt: { wartosc: 15, ci95: [5.2, 24.8] },
  wypisy_na_1000_maili: 8.333,
  werdykt: "wzrost",
};

export const KARTA: KartaSegmentu = {
  kod: "S9",
  numer: 9,
  nazwa: "Promocyjne e-koszyki",
  opis: "Ta grupa kupuje głównie w e-sklepie.",
  karta_zatwierdzona: true,
  czlonkowie: 50586,
  udzial_w_kupujacych_pct: 23.65,
  aov_netto: 249.29,
  marza_pct: 21.63,
  marza_na_czlonka: 233.59,
  online_pct: 71.56,
  lista: { czlonkowie: 50586, testowa: 45527, kontrolna: 5059, gotowa: true, adres: "/segmenty/S9/lista.csv" },
  przykladowi_klienci: [
    {
      id_czlonka: "C0151100",
      zakupy: 4,
      sredni_koszyk: 204.63,
      online_pct: 100,
      dni_od_zakupu: 106,
      glowna_kategoria: "akcesoria",
      glowna_kategoria_pct: 44.4,
    },
  ],
  ostatnia_kampania: BEZ_WYNIKU,
};
