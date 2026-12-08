// Zapis decyzji analityka: przeglądarka wysyła ją do panelu, a panel do API (POST /kolejka/{id}/decyzja).
// Przeglądarka nie łączy się z API sama (lib/api.ts).
import { adresApi } from "@/lib/api";

type Wejscie = { id_zdarzenia?: unknown; analityk?: unknown; decyzja?: unknown; powod?: unknown };

export async function POST(zadanie: Request) {
  const wejscie = (await zadanie.json().catch(() => null)) as Wejscie | null;
  const id = typeof wejscie?.id_zdarzenia === "string" ? wejscie.id_zdarzenia : "";
  if (!/^E\d+$/.test(id)) {
    return Response.json({ detail: "Brak albo zły numer zdarzenia." }, { status: 422 });
  }
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/kolejka/${id}/decyzja`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ analityk: wejscie?.analityk, decyzja: wejscie?.decyzja, powod: wejscie?.powod ?? null }),
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: "Panel nie może połączyć się z API Glazurex. Spróbuj za chwilę." }, { status: 503 });
  }
  const tresc = await odpowiedz.json().catch(() => ({ detail: `API odpowiedziało błędem ${odpowiedz.status}.` }));
  return Response.json(tresc, { status: odpowiedz.status });
}
