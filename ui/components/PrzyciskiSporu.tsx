"use client";

// Przyciski widoku sporu: skopiowanie tekstu dla przewoźnika do schowka i druk (albo zapis do PDF z okna druku).
import { useState } from "react";

export function KopiujTekst({ tekst }: { tekst: string }) {
  const [skopiowano, ustawSkopiowano] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        await navigator.clipboard.writeText(tekst);
        ustawSkopiowano(true);
      }}
    >
      {skopiowano ? "Skopiowano ✓" : "Kopiuj tekst"}
    </button>
  );
}

export function Drukuj() {
  return (
    <button type="button" onClick={() => window.print()}>
      Drukuj albo zapisz jako PDF
    </button>
  );
}
