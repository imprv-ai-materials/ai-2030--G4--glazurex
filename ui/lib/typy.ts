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

// Typy odpowiedzi GET /kontroler/plytki, POST /kontroler/plytki/{stacja}/{id}/korekta i GET /jakosc/raport
// (modele PlytkiKontrolera, ZapisanaKorekta, RaportJakosci w api/api/main.py).

export type DecyzjaKontrolera =
  | "ok"
  | "pekniecie"
  | "odprysk"
  | "plama_szkliwa"
  | "odchylka_odcienia"
  | "wypaczenie"
  | "inna_wada";

export type DecyzjaNaPlytce = { decyzja: DecyzjaKontrolera; kontroler: string; kiedy: string; klikniecia: number };

export type Plytka = {
  stacja: string;
  id: string;
  czas_przyjecia: string;
  id_zdjecia: string | null;
  linia: number | null;
  id_partii: string | null;
  klasa: string;
  pewnosc: number;
  p_ok: number;
  prawdopodobienstwa: Record<string, number>;
  klasa_gradcam: string | null;
  prog_p_ok: number;
  prog_zatwierdzony: boolean;
  wersja_modelu: string;
  ma_zdjecie: boolean;
  ma_mape: boolean;
  decyzja: DecyzjaNaPlytce | null;
};

export type PlytkiKontrolera = {
  dzien: string | null;
  plytki: Plytka[];
  sprawdzone: number;
  ostatni_odbior: string | null;
  kontrolerzy: string[];
};

export type DzienKontrolera = { dzien: string; plytki: number; sprawdzone: number };

export type ZapisanaKorekta = {
  id_korekty: number;
  stacja: string;
  id: string;
  kontroler: string;
  kiedy: string;
  decyzja: DecyzjaKontrolera;
  klasa_modelu: string;
  obowiazujaca: DecyzjaKontrolera;
  klikniecia: number;
  zgodna_z_modelem: boolean;
};

export type GodzinaZmiany = {
  zmiana: string;
  godzina_zmiany: number;
  od: string;
  do: string;
  plytki: number;
  do_kontrolera: number;
  odsetek: number;
};

export type KorektyDnia = {
  do_kontrolera: number;
  sprawdzone: number;
  czeka: number;
  zgodne: number;
  korekty: number;
  nie_wada: number;
  inna_wada_z_listy: number;
  wada_spoza: number;
  zmiany_zdania: number;
  krytyczne_wg_kontrolera: number;
  kolejka_dogrywania: { zdjecia: number; z_etykieta_do_uczenia: number };
};

export type AudytOkresu = {
  od: string;
  do: string;
  dni: number;
  linia: number | null;
  brak_danych: boolean;
  plytki?: number | null;
  zatrzymane?: number | null;
  przeszly_sortownie?: number | null;
  skontrolowane_w_audycie?: number | null;
  krytyczne_w_audycie?: number | null;
  co_ktora_plytka_w_audycie?: number | null;
  przepuszczone_szacunek?: number | null;
  zatrzymane_na_100?: number | null;
};

export type ZalozenieWlasciciela = { odsetek: number; podal: string; data: string };

export type RaportJakosci = {
  dzien: string | null;
  limit_kontrolera: ZalozenieWlasciciela | null;
  wymog_krytycznych: ZalozenieWlasciciela | null;
  godziny: GodzinaZmiany[];
  korekty: KorektyDnia | null;
  dzien_audytu: string | null;
  audyt: AudytOkresu[];
  audyt_linie: AudytOkresu[];
};
