// Pobranie listy segmentu do Mailo: panel przekazuje plik CSV z API (GET /segmenty/{kod}/lista.csv),
// a błąd API zamienia na krótką stronę po polsku zamiast surowej odpowiedzi.
import { adresApi } from "@/lib/api";

export async function GET(_zadanie: Request, { params }: { params: Promise<{ kod: string }> }) {
  const { kod } = await params;
  if (!/^S\d{1,3}$/.test(kod)) {
    return strona(404, `Nie ma segmentu o kodzie „${kod}”. Kody segmentów mają postać S0, S1, S2…`);
  }
  let odpowiedz: Response;
  try {
    odpowiedz = await fetch(`${adresApi()}/segmenty/${kod}/lista.csv`, { cache: "no-store" });
  } catch {
    return strona(503, "Panel nie może połączyć się z API Glazurex. Spróbuj za minutę.");
  }
  if (!odpowiedz.ok) {
    const tresc = (await odpowiedz.json().catch(() => null)) as { detail?: unknown } | null;
    const powod = typeof tresc?.detail === "string" ? tresc.detail : `API odpowiedziało błędem ${odpowiedz.status}.`;
    return strona(odpowiedz.status, `Nie udało się pobrać listy ${kod}. ${powod}`);
  }
  return new Response(odpowiedz.body, {
    headers: {
      "Content-Type": "text/csv; charset=utf-8",
      "Content-Disposition": odpowiedz.headers.get("Content-Disposition") ?? `attachment; filename="mailo_${kod}.csv"`,
    },
  });
}

function strona(status: number, komunikat: string): Response {
  const bezpieczny = komunikat.replace(/[&<>"]/g, (z) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[z]!);
  return new Response(
    `<!doctype html><html lang="pl"><meta charset="utf-8"><title>Lista do Mailo</title>` +
      `<body style="font-family:system-ui,sans-serif;max-width:40rem;margin:3rem auto;line-height:1.5">` +
      `<p>${bezpieczny}</p><p><a href="/segmenty">Wróć do kart segmentów</a></p></body></html>`,
    { status, headers: { "Content-Type": "text/html; charset=utf-8" } },
  );
}
