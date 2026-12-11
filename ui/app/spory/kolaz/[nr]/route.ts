// Kolaż klatek dowodowych operacji (GET /spory/{nr}/kolaz); `?pobierz=1` zapisuje plik zamiast pokazać go w oknie.
import { adresApi } from "@/lib/api";

type Parametry = { params: Promise<{ nr: string }> };

export async function GET(zadanie: Request, { params }: Parametry) {
  const { nr } = await params;
  if (!/^OP[0-9A-Za-z_-]{1,30}$/.test(nr)) return new Response("Nie ma takiej operacji.", { status: 404 });
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/spory/${nr}/kolaz`, { cache: "no-store" });
  } catch {
    return new Response("Serwer nie odpowiada.", { status: 503 });
  }
  if (!odpowiedz.ok) return new Response("Serwer nie ma kolażu tej operacji.", { status: odpowiedz.status });
  const pobierz = new URL(zadanie.url).searchParams.get("pobierz") === "1";
  return new Response(odpowiedz.body, {
    headers: {
      "Content-Type": "image/jpeg",
      "Cache-Control": "private, max-age=3600",
      ...(pobierz ? { "Content-Disposition": `attachment; filename="kolaz_${nr}.jpg"` } : {}),
    },
  });
}
