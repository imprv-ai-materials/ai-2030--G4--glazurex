// Stan doku do odświeżania ekranu (GET /doki/{id_doku}?szczegoly=false); przeglądarka nie łączy się z API sama.
import { adresApi } from "@/lib/api";

type Parametry = { params: Promise<{ dok: string }> };

export async function GET(_zadanie: Request, { params }: Parametry) {
  const { dok } = await params;
  if (!/^\d{1,2}$/.test(dok)) return Response.json({ detail: "Zły numer doku." }, { status: 404 });
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/doki/${dok}?szczegoly=false`, { cache: "no-store" });
  } catch {
    return Response.json({ detail: "Serwer nie odpowiada." }, { status: 503 });
  }
  const tresc = await odpowiedz.json().catch(() => ({ detail: `Serwer odpowiedział błędem ${odpowiedz.status}.` }));
  return Response.json(tresc, { status: odpowiedz.status, headers: { "Cache-Control": "no-store" } });
}
