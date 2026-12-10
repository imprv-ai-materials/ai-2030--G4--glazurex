"use client";

// Kto ogląda płytki: numer kontrolera z MES (np. KT08). Wybór zapamiętuje przeglądarka, żeby nie wybierać przy każdej
// płytce. To nie jest logowanie: panel ufa wyborowi (pytanie o logowanie w docs/c3_kontroler.md).
import { useEffect, useState } from "react";

export const KLUCZ_KONTROLERA = "glazurex-kontroler";

export function WyborKontrolera({ kontrolerzy }: { kontrolerzy: string[] }) {
  const [wybrany, ustawWybrany] = useState("");

  useEffect(() => {
    ustawWybrany(window.localStorage.getItem(KLUCZ_KONTROLERA) ?? "");
  }, []);

  function zmien(id: string) {
    ustawWybrany(id);
    if (id) window.localStorage.setItem(KLUCZ_KONTROLERA, id);
    else window.localStorage.removeItem(KLUCZ_KONTROLERA);
  }

  return (
    <label className="wybor-analityka">
      Kontroler:{" "}
      <select value={wybrany} onChange={(e) => zmien(e.target.value)}>
        <option value="">wybierz swój numer</option>
        {kontrolerzy.map((k) => (
          <option key={k} value={k}>
            {k}
          </option>
        ))}
      </select>
    </label>
  );
}
