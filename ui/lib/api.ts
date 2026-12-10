// Dostęp do API Glazurex (api/api/main.py) po stronie serwera Next.js. Przeglądarka nie łączy się z API sama.
import type {
  DzienKolejki,
  DzienKontrolera,
  KartySegmentow,
  KolejkaDnia,
  PlytkiKontrolera,
  RaportJakosci,
} from "./typy";

export function adresApi(): string {
  return (process.env.GLAZUREX_API_URL ?? "http://127.0.0.1:8101").replace(/\/$/, "");
}

export type Pobranie = { ok: true; dane: KartySegmentow } | { ok: false; komunikat: string; szczegoly?: string };

export async function pobierzKarty(): Promise<Pobranie> {
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/segmenty`, { cache: "no-store" });
  } catch (blad) {
    return {
      ok: false,
      komunikat: "Panel nie może połączyć się z API Glazurex, więc nie ma skąd wziąć danych segmentów.",
      szczegoly: `${adresApi()}/segmenty: ${String(blad)}`,
    };
  }
  if (!odpowiedz.ok) {
    const tresc = (await odpowiedz.json().catch(() => null)) as { detail?: unknown } | null;
    return {
      ok: false,
      komunikat: typeof tresc?.detail === "string" ? tresc.detail : `API odpowiedziało błędem ${odpowiedz.status}.`,
      szczegoly: `${adresApi()}/segmenty: HTTP ${odpowiedz.status}`,
    };
  }
  return { ok: true, dane: (await odpowiedz.json()) as KartySegmentow };
}

export type PobranieKolejki =
  | { ok: true; dane: KolejkaDnia; dni: DzienKolejki[] }
  | { ok: false; komunikat: string; szczegoly?: string };

/** Kolejka analityka na dzień (`dzien` RRRR-MM-DD; bez niego najnowsza) i lista dni z kolejką. */
export async function pobierzKolejke(dzien?: string): Promise<PobranieKolejki> {
  const adres = `${adresApi()}/kolejka${dzien ? `?dzien=${encodeURIComponent(dzien)}` : ""}`;
  let odpowiedz: Response;
  let dni: Response;
  try {
    [odpowiedz, dni] = await Promise.all([
      fetch(adres, { cache: "no-store" }),
      fetch(`${adresApi()}/kolejka/dni`, { cache: "no-store" }),
    ]);
  } catch (blad) {
    return {
      ok: false,
      komunikat: "Panel nie może połączyć się z API Glazurex, więc nie ma skąd wziąć kolejki.",
      szczegoly: `${adres}: ${String(blad)}`,
    };
  }
  if (!odpowiedz.ok) {
    const tresc = (await odpowiedz.json().catch(() => null)) as { detail?: unknown } | null;
    return {
      ok: false,
      komunikat: typeof tresc?.detail === "string" ? tresc.detail : `API odpowiedziało błędem ${odpowiedz.status}.`,
      szczegoly: `${adres}: HTTP ${odpowiedz.status}`,
    };
  }
  return {
    ok: true,
    dane: (await odpowiedz.json()) as KolejkaDnia,
    dni: dni.ok ? ((await dni.json()) as DzienKolejki[]) : [],
  };
}

async function pobierzJson<T>(sciezka: string, czego: string): Promise<{ ok: true; dane: T } | BladPobrania> {
  const adres = `${adresApi()}${sciezka}`;
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(adres, { cache: "no-store" });
  } catch (blad) {
    return {
      ok: false,
      komunikat: `Panel nie może połączyć się z API Glazurex, więc nie ma skąd wziąć ${czego}.`,
      szczegoly: `${adres}: ${String(blad)}`,
    };
  }
  if (!odpowiedz.ok) {
    const tresc = (await odpowiedz.json().catch(() => null)) as { detail?: unknown } | null;
    return {
      ok: false,
      komunikat: typeof tresc?.detail === "string" ? tresc.detail : `API odpowiedziało błędem ${odpowiedz.status}.`,
      szczegoly: `${adres}: HTTP ${odpowiedz.status}`,
    };
  }
  return { ok: true, dane: (await odpowiedz.json()) as T };
}

type BladPobrania = { ok: false; komunikat: string; szczegoly?: string };

export type PobraniePlytek = { ok: true; dane: PlytkiKontrolera; dni: DzienKontrolera[] } | BladPobrania;

/** Płytki dnia skierowane do kontrolera (`dzien` RRRR-MM-DD; bez niego najnowszy) i dni z płytkami. */
export async function pobierzPlytki(dzien?: string): Promise<PobraniePlytek> {
  const [plytki, dni] = await Promise.all([
    pobierzJson<PlytkiKontrolera>(`/kontroler/plytki${dzien ? `?dzien=${encodeURIComponent(dzien)}` : ""}`, "płytek"),
    pobierzJson<DzienKontrolera[]>("/kontroler/dni", "dni"),
  ]);
  if (!plytki.ok) return plytki;
  return { ok: true, dane: plytki.dane, dni: dni.ok ? dni.dane : [] };
}

/** Raport dla kierownika jakości (`dzien` danych stacji; bez niego najnowszy). */
export async function pobierzRaport(dzien?: string): Promise<{ ok: true; dane: RaportJakosci } | BladPobrania> {
  return pobierzJson<RaportJakosci>(`/jakosc/raport${dzien ? `?dzien=${encodeURIComponent(dzien)}` : ""}`, "raportu");
}
