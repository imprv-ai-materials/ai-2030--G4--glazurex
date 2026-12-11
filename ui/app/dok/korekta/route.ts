// Korekta magazyniera: przeglądarka wysyła ją do panelu, a panel do API (POST /doki/operacje/{nr}/korekta), które
// przekazuje ją modułowi przy doku (zapis z nagraniem i klatkami do kolejki dogrywania).
import { adresApi } from "@/lib/api";

type Wejscie = { nr_operacji?: unknown; palety?: unknown; kartony?: unknown; powod?: unknown; opis_powodu?: unknown; kto?: unknown };

export async function POST(zadanie: Request) {
  const w = (await zadanie.json().catch(() => null)) as Wejscie | null;
  const nr = typeof w?.nr_operacji === "string" ? w.nr_operacji : "";
  if (!/^OP[0-9A-Za-z_-]{1,30}$/.test(nr)) return Response.json({ detail: "Brak albo zły numer operacji." }, { status: 422 });
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/doki/operacje/${nr}/korekta`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ palety: w?.palety, kartony: w?.kartony, powod: w?.powod, opis_powodu: w?.opis_powodu, kto: w?.kto }),
      cache: "no-store",
    });
  } catch {
    return Response.json({ detail: "Panel nie może połączyć się z serwerem. Spróbuj jeszcze raz za chwilę." }, { status: 503 });
  }
  const tresc = (await odpowiedz.json().catch(() => null)) as { detail?: unknown } | null;
  if (odpowiedz.status === 422 && Array.isArray(tresc?.detail)) {
    return Response.json({ detail: "Sprawdź liczby: palety i kartony od 0 do 999, wybrany powód i numer." }, { status: 422 });
  }
  return Response.json(tresc ?? { detail: `Serwer odpowiedział błędem ${odpowiedz.status}.` }, { status: odpowiedz.status });
}
