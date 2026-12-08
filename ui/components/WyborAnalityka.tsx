"use client";

// Kto decyduje: analityk z ryzyko_analitycy. Wybór zapisujemy w przeglądarce, żeby nie wybierać przy każdym zgłoszeniu.
// To nie jest logowanie: panel ufa wyborowi (pytanie o logowanie w docs/c2_kolejka.md).
import { useEffect, useState } from "react";

import type { Analityk } from "@/lib/typy";

import { KLUCZ_ANALITYKA } from "./DecyzjaAnalityka";

export function WyborAnalityka({ analitycy }: { analitycy: Analityk[] }) {
  const [wybrany, ustawWybrany] = useState("");

  useEffect(() => {
    ustawWybrany(window.localStorage.getItem(KLUCZ_ANALITYKA) ?? "");
  }, []);

  function zmien(id: string) {
    ustawWybrany(id);
    if (id) window.localStorage.setItem(KLUCZ_ANALITYKA, id);
    else window.localStorage.removeItem(KLUCZ_ANALITYKA);
  }

  return (
    <label className="wybor-analityka">
      Decyduje:{" "}
      <select value={wybrany} onChange={(e) => zmien(e.target.value)}>
        <option value="">wybierz siebie</option>
        {analitycy.map((a) => (
          <option key={a.id_analityka} value={a.id_analityka}>
            {a.imie} ({a.id_analityka})
          </option>
        ))}
      </select>
    </label>
  );
}
