import type { Metadata } from "next";
import { connection } from "next/server";

import { RaportJakosci } from "@/components/RaportJakosci";
import { pobierzRaport } from "@/lib/api";

export const metadata: Metadata = { title: "Raport jakości · Glazurex" };

type Parametry = { searchParams: Promise<{ dzien?: string }> };

export default async function Jakosc({ searchParams }: Parametry) {
  await connection();
  const { dzien } = await searchParams;
  const pobranie = await pobierzRaport(dzien && /^\d{4}-\d{2}-\d{2}$/.test(dzien) ? dzien : undefined);
  return (
    <main className="strona">
      <header className="naglowek-strony">
        <h1>Raport jakości: sortownia</h1>
        <p>
          Trzy pytania: ile płytek stacja wizyjna wysyła do kontrolera, ile razy kontroler poprawił stację i ile pęknięć
          i odprysków zatrzymaliśmy, zanim płytki wyjechały do klientów.
        </p>
      </header>
      {pobranie.ok ? (
        <RaportJakosci raport={pobranie.dane} />
      ) : (
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać raportu.</strong> {pobranie.komunikat}
          </p>
          {pobranie.szczegoly ? (
            <details>
              <summary>Szczegóły techniczne</summary>
              <code>{pobranie.szczegoly}</code>
            </details>
          ) : null}
        </div>
      )}
    </main>
  );
}
