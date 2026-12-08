// Dostęp do API Glazurex (api/api/main.py) po stronie serwera Next.js. Przeglądarka nie łączy się z API sama.
import type { KartySegmentow } from "./typy";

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
