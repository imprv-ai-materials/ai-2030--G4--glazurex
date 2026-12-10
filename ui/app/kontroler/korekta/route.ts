// Zapis kliknięcia kontrolera: przeglądarka wysyła je do panelu, a panel do API
// (POST /kontroler/plytki/{stacja}/{id}/korekta). Przeglądarka nie łączy się z API sama (lib/api.ts).
import { adresApi } from "@/lib/api";

type Wejscie = { stacja?: unknown; id?: unknown; kontroler?: unknown; decyzja?: unknown };

export async function POST(zadanie: Request) {
  const wejscie = (await zadanie.json().catch(() => null)) as Wejscie | null;
  const stacja = typeof wejscie?.stacja === "string" ? wejscie.stacja : "";
  const id = typeof wejscie?.id === "string" ? wejscie.id : "";
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(stacja) || !/^[0-9a-f]{32}$/.test(id)) {
    return Response.json({ detail: "Brak albo zły numer płytki." }, { status: 422 });
  }
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/kontroler/plytki/${stacja}/${id}/korekta`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ kontroler: wejscie?.kontroler, decyzja: wejscie?.decyzja }),
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: "Panel nie może połączyć się z serwerem. Kliknij jeszcze raz za chwilę." }, { status: 503 });
  }
  const tresc = await odpowiedz.json().catch(() => ({ detail: `Serwer odpowiedział błędem ${odpowiedz.status}.` }));
  return Response.json(tresc, { status: odpowiedz.status });
}
