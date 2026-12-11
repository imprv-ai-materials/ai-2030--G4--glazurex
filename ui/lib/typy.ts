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

// --- Doki: ekran przy doku (GET /doki, GET /doki/{id_doku}) i spory (GET /spory, GET /spory/{nr}) ---

export type StanOperacji = "liczy" | "zrodlo_zakonczone" | "zamkniete" | "blad";
export type WynikPorownania = "zgodne" | "niezgodnosc_do_potwierdzenia" | "brak_dokumentu";

export type KorektaDoku = {
  id?: number;
  id_korekty?: number;
  kto: string;
  kiedy: string;
  palety: number;
  kartony: number;
  powod: string;
  opis_powodu: string | null;
  palety_licznik?: number;
  kartony_licznik?: number;
  blad_paczki?: string | null;
  klatki_paczki?: number | null;
};

export type PoKorekcie = {
  palety: number | null;
  kartony: number | null;
  roznica_palet: number | null;
  roznica_kartonow: number | null;
  wynik: WynikPorownania;
  zrodlo: "korekta" | "licznik";
};

export type OperacjaDoku = {
  id_doku: number | null;
  modul: string | null;
  nr_operacji: string;
  nr_dokumentu: string | null;
  typ: "PZ" | "WZ" | null;
  stan: StanOperacji | null;
  palety: number | null;
  kartony: number | null;
  palety_wg_dokumentu: number | null;
  kartony_wg_dokumentu: number | null;
  prog_niezgodnosci: number | null;
  wynik: WynikPorownania | null;
  po_korekcie: PoKorekcie | null;
  korekta: KorektaDoku | null;
  liczba_korekt: number;
  klatki: number | null;
  start: string | null;
  koniec: string | null;
  przerwane?: boolean | null;
  blad?: string | null;
};

export type StanDokow = { doki: OperacjaDoku[]; niedostepne_moduly: number; moduly: number };

export type Dok = OperacjaDoku & { magazynierzy: string[]; powody: Record<string, string> };

export type ZapisanaKorektaDoku = OperacjaDoku & { zapisana_korekta: KorektaDoku | null };

export type SporWms = {
  id_sporu: string;
  strona_zglaszajaca: string;
  data_zgloszenia: string | null;
  roznica_palet: number | null;
  roznica_kartonow: number | null;
  wynik: string;
  kwota_noty_pln: number | null;
};

export type Spor = {
  nr_operacji: string;
  nr_dokumentu: string | null;
  typ: "PZ" | "WZ" | null;
  id_doku: number | null;
  data: string | null;
  przewoznik: string | null;
  id_przewoznika: string | null;
  palety_wg_dokumentu: number | null;
  kartony_wg_dokumentu: number | null;
  palety_licznik: number | null;
  kartony_licznik: number | null;
  palety: number | null;
  kartony: number | null;
  palety_wpisane: number | null;
  kartony_wpisane: number | null;
  wynik_licznika: WynikPorownania | null;
  prog_niezgodnosci: number | null;
  korekta: (KorektaDoku & { liczba_korekt?: number }) | null;
  spor_wms: SporWms | null;
  przekroczenia: number;
  przekroczenia_zaliczone: number;
  sha256_kolazu: string | null;
  ma_kolaz: boolean;
  modul: string;
  koniec_liczenia: string | null;
  wersja_modelu: string | null;
};

export type Spory = { spory: Spor[]; policzone_operacje: number };

export type SporSzczegoly = Spor & { tekst_dla_przewoznika: string };
