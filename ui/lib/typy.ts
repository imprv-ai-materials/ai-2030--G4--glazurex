// Typy odpowiedzi GET /segmenty z API Glazurex (modele w api/api/main.py: KartySegmentow i pochodne).

export type Miary = {
  aov_netto: number | null;
  marza_pct: number | null;
  marza_na_czlonka: number | null;
  online_pct: number | null;
};

export type Lista = {
  czlonkowie: number;
  testowa: number;
  kontrolna: number;
  gotowa: boolean;
  adres: string;
};

export type Klient = {
  id_czlonka: string;
  zakupy: number;
  sredni_koszyk: number | null;
  online_pct: number;
  dni_od_zakupu: number;
  glowna_kategoria: string;
  glowna_kategoria_pct: number;
};

export type Kampania = {
  id_kampanii: string;
  tytul: string;
  temat: string;
  data_wysylki: string;
};

export type GrupaKampanii = {
  czlonkowie: number;
  kupujacy: number;
  kupujacy_pct: number;
  marza_na_czlonka: number;
  maile?: number | null;
};

export type Roznica = {
  wartosc: number;
  ci95: [number, number];
};

export type Werdykt = "wzrost" | "spadek" | "brak_pewnej_roznicy";

export type WynikKampanii = {
  status: "wynik" | "brak_wyniku";
  okno_dni: number;
  kampania: Kampania | null;
  kod_powodu?: string | null;
  powod?: string | null;
  z_mailem?: GrupaKampanii | null;
  kontrolna?: GrupaKampanii | null;
  roznica_marzy_na_czlonka?: Roznica | null;
  roznica_kupujacych_pkt?: Roznica | null;
  wypisy_na_1000_maili?: number | null;
  werdykt?: Werdykt | null;
};

export type KartaSegmentu = Miary & {
  kod: string;
  numer: number;
  nazwa: string | null;
  opis: string | null;
  karta_zatwierdzona: boolean;
  czlonkowie: number;
  udzial_w_kupujacych_pct: number;
  lista: Lista;
  przykladowi_klienci: Klient[];
  ostatnia_kampania: WynikKampanii;
};

export type KartySegmentow = {
  stan_na: string;
  przeliczono: string;
  wersja_modelu: string;
  okno_miesiecy: number;
  okno_kampanii_dni: number;
  grupa_kontrolna_pct: number;
  polityka_wysylki: string;
  czlonkowie_club: number;
  kupujacy_w_oknie: number;
  szum: number;
  srednio_w_club: Miary;
  segmenty: KartaSegmentu[];
};

// Typy odpowiedzi GET /kolejka i GET /kolejka/dni (modele KolejkaDnia, DzienKolejki w api/api/main.py).
// Odpowiedź celowo nie ma p, oczekiwanej straty ani oznaczenia eksploracji: analityk ocenia zgłoszenie bez nich.

export type WezelGrafu = {
  id: string;
  rodzaj: "konto" | "urzadzenie" | "karta" | "telefon" | "adres" | "paczkomat" | string;
  zdarzenie: boolean;
  etykieta: boolean;
};

export type GrafPowiazan = { wezly: WezelGrafu[]; krawedzie: [string, string][]; obciete: boolean };

export type DecyzjaAnalityka = {
  analityk: string;
  kiedy: string;
  decyzja: "oszustwo" | "uczciwe";
  powod: string | null;
};

export type Zgloszenie = {
  pozycja: number;
  id_zdarzenia: string;
  typ_zdarzenia: string;
  rodzaj_zdarzenia: string | null;
  kwota_pln: number | null;
  metoda_platnosci: string | null;
  czas_lokalny: string;
  powody: string[];
  graf: GrafPowiazan;
  decyzja: DecyzjaAnalityka | null;
};

export type Analityk = { id_analityka: string; imie: string };

export type KolejkaDnia = {
  dzien: string;
  zbudowano: string;
  zdecydowane: number;
  zgloszenia: Zgloszenie[];
  analitycy: Analityk[];
};

export type DzienKolejki = { dzien: string; zgloszenia: number; zdecydowane: number };
