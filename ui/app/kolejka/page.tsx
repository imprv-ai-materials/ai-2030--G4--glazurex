import type { Metadata } from "next";
import { connection } from "next/server";

import { WyborAnalityka } from "@/components/WyborAnalityka";
import { ZgloszenieKolejki } from "@/components/ZgloszenieKolejki";
import { pobierzKolejke } from "@/lib/api";
import { data, dataCzas, liczba } from "@/lib/format";

export const metadata: Metadata = { title: "Kolejka analityka · Glazurex" };

type Parametry = { searchParams: Promise<{ dzien?: string }> };

export default async function Kolejka({ searchParams }: Parametry) {
  await connection(); // decyzje analityków zmieniają się co chwilę, więc stronę składamy przy każdym wejściu
  const { dzien } = await searchParams;
  const pobranie = await pobierzKolejke(dzien && /^\d{4}-\d{2}-\d{2}$/.test(dzien) ? dzien : undefined);
  if (!pobranie.ok) {
    return (
      <main className="strona">
        <h1>Kolejka analityka</h1>
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać kolejki.</strong> {pobranie.komunikat}
          </p>
          {pobranie.szczegoly ? (
            <details>
              <summary>Szczegóły techniczne</summary>
              <code>{pobranie.szczegoly}</code>
            </details>
          ) : null}
        </div>
      </main>
    );
  }

  const k = pobranie.dane;
  return (
    <main className="strona">
      <header className="naglowek-strony">
        <h1>Kolejka analityka: {data(k.dzien)}</h1>
        <p>
          {liczba(k.zgloszenia.length)} zgłoszeń, od najbardziej ryzykownych. Decyzję ma już {liczba(k.zdecydowane)}.
          Lista ułożona {dataCzas(k.zbudowano)}.
        </p>
        <p className="przypis">
          Oceń każde zgłoszenie: „Oszustwo” albo „Uczciwe” i krótko, co przesądziło. Decyzje uczą model, więc oceniaj
          każde zgłoszenie tak samo uważnie, także te, które wyglądają niewinnie.
        </p>
        <div className="pasek-kolejki">
          <WyborAnalityka analitycy={k.analitycy} />
          {pobranie.dni.length > 1 ? (
            <nav aria-label="Inne dni" className="dni-kolejki">
              Inne dni:{" "}
              {pobranie.dni.slice(0, 7).map((d) => (
                <a key={d.dzien} href={`/kolejka?dzien=${d.dzien}`} aria-current={d.dzien === k.dzien ? "page" : undefined}>
                  {data(d.dzien)} ({liczba(d.zdecydowane)}/{liczba(d.zgloszenia)})
                </a>
              ))}
            </nav>
          ) : null}
        </div>
      </header>
      <ol className="kolejka">
        {k.zgloszenia.map((z) => (
          <li key={z.id_zdarzenia}>
            <ZgloszenieKolejki zgloszenie={z} />
          </li>
        ))}
      </ol>
    </main>
  );
}
