import type { Metadata } from "next";
import { connection } from "next/server";

import { WidokSporu } from "@/components/WidokSporu";
import { pobierzSpor } from "@/lib/api";

export const metadata: Metadata = { title: "Spór z przewoźnikiem · Glazurex" };

type Parametry = { params: Promise<{ nr: string }> };

export default async function Spor({ params }: Parametry) {
  await connection();
  const { nr } = await params;
  const pobranie = await pobierzSpor(nr);
  return (
    <main className="strona strona-szeroka">
      <p className="nie-drukuj">
        <a href="/spory">← Lista operacji do sprawdzenia</a>
      </p>
      {pobranie.ok ? (
        <WidokSporu s={pobranie.dane} />
      ) : (
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać operacji {nr}.</strong> {pobranie.komunikat}
          </p>
        </div>
      )}
    </main>
  );
}
