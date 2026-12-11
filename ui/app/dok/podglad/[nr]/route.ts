// Ostatnia klatka z kamery nad dokiem z ramkami i numerami (GET /doki/operacje/{nr}/podglad); panel tylko ją przekazuje.
import { adresApi } from "@/lib/api";

type Parametry = { params: Promise<{ nr: string }> };

export async function GET(_zadanie: Request, { params }: Parametry) {
  const { nr } = await params;
  if (!/^OP[0-9A-Za-z_-]{1,30}$/.test(nr)) return new Response("Nie ma takiej operacji.", { status: 404 });
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/doki/operacje/${nr}/podglad`, { cache: "no-store" });
  } catch {
    return new Response("Serwer nie odpowiada.", { status: 503 });
  }
  if (!odpowiedz.ok) return new Response("Brak obrazu z kamery.", { status: odpowiedz.status });
  return new Response(odpowiedz.body, { headers: { "Content-Type": "image/jpeg", "Cache-Control": "no-store" } });
}
