"use client";

// Przyciski „Oszustwo” / „Uczciwe” z krótkim powodem. Decyzja idzie przez panel (POST /kolejka/decyzja, trasa
// app/kolejka/decyzja/route.ts) do API, które zapisuje ją w tabeli decyzje_analitykow (etykiety do retreningu).
// Analityka wybiera się raz u góry strony (WyborAnalityka); wybór pamięta przeglądarka.
import { useState } from "react";

import { dataCzas } from "@/lib/format";
import type { DecyzjaAnalityka as Decyzja } from "@/lib/typy";

export const KLUCZ_ANALITYKA = "glazurex-analityk";

const NAZWY = { oszustwo: "oszustwo", uczciwe: "uczciwe" } as const;

type Wlasciwosci = { idZdarzenia: string; poprzednia: Decyzja | null };

export function DecyzjaAnalityka({ idZdarzenia, poprzednia }: Wlasciwosci) {
  const [zapisana, ustawZapisana] = useState<Decyzja | null>(poprzednia);
  const [powod, ustawPowod] = useState("");
  const [blad, ustawBlad] = useState<string | null>(null);
  const [wysylanie, ustawWysylanie] = useState(false);

  async function zapisz(decyzja: Decyzja["decyzja"]) {
    const analityk = window.localStorage.getItem(KLUCZ_ANALITYKA);
    if (!analityk) {
      ustawBlad("Najpierw wybierz siebie z listy analityków u góry strony.");
      return;
    }
    ustawBlad(null);
    ustawWysylanie(true);
    try {
      const odpowiedz = await fetch("/kolejka/decyzja", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id_zdarzenia: idZdarzenia, analityk, decyzja, powod: powod.trim() || null }),
      });
      const tresc = (await odpowiedz.json().catch(() => null)) as (Decyzja & { detail?: unknown }) | null;
      if (!odpowiedz.ok || !tresc) {
        ustawBlad(
          typeof tresc?.detail === "string" ? tresc.detail : `Nie zapisano decyzji (błąd ${odpowiedz.status}).`,
        );
        return;
      }
      ustawZapisana(tresc);
    } catch {
      ustawBlad("Nie zapisano decyzji: panel nie połączył się z API. Spróbuj jeszcze raz.");
    } finally {
      ustawWysylanie(false);
    }
  }

  const idPowodu = `powod-${idZdarzenia}`;
  return (
    <div className="decyzja">
      <label htmlFor={idPowodu}>Powód (krótko, co przesądziło)</label>
      <textarea
        id={idPowodu}
        rows={2}
        maxLength={500}
        value={powod}
        onChange={(e) => ustawPowod(e.target.value)}
        disabled={wysylanie}
      />
      <div className="przyciski-decyzji">
        <button type="button" className="przycisk-oszustwo" onClick={() => zapisz("oszustwo")} disabled={wysylanie}>
          Oszustwo
        </button>
        <button type="button" className="przycisk-uczciwe" onClick={() => zapisz("uczciwe")} disabled={wysylanie}>
          Uczciwe
        </button>
      </div>
      {zapisana ? (
        <p role="status" className="zapisana">
          Zapisano: <strong>{NAZWY[zapisana.decyzja]}</strong> ({zapisana.analityk}, {dataCzas(zapisana.kiedy)})
          {zapisana.powod ? ` — ${zapisana.powod}` : ""}
        </p>
      ) : null}
      {blad ? (
        <p role="alert" className="blad-decyzji">
          {blad}
        </p>
      ) : null}
    </div>
  );
}
