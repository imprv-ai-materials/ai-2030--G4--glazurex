// Zdjęcie płytki albo zdjęcie z mapą uwagi (Grad-CAM) z API (GET /kontroler/plytki/{stacja}/{id}/{rodzaj});
// panel tylko je przekazuje, bo przeglądarka nie łączy się z API sama.
import { adresApi } from "@/lib/api";

type Parametry = { params: Promise<{ stacja: string; id: string; rodzaj: string }> };

export async function GET(_zadanie: Request, { params }: Parametry) {
  const { stacja, id, rodzaj } = await params;
  if (!/^[A-Za-z0-9_-]{1,64}$/.test(stacja) || !/^[0-9a-f]{32}$/.test(id) || !["zdjecie", "gradcam"].includes(rodzaj)) {
    return new Response("Nie ma takiego zdjęcia.", { status: 404 });
  }
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/kontroler/plytki/${stacja}/${id}/${rodzaj}`, { cache: "no-store" });
  } catch {
    return new Response("Serwer nie odpowiada.", { status: 503 });
  }
  if (!odpowiedz.ok) return new Response("Serwer nie ma tego zdjęcia.", { status: odpowiedz.status });
  return new Response(odpowiedz.body, {
    headers: {
      "Content-Type": odpowiedz.headers.get("Content-Type") ?? "image/jpeg",
      "Cache-Control": "private, max-age=86400",
    },
  });
}
