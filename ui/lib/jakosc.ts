// Nazwy wad po polsku i proste reguły ekranu kontrolera (podział wad jak w instrukcji wad działu jakości).
import { procent } from "./format";
import type { DecyzjaKontrolera, Plytka } from "./typy";

/** Pięć wad z instrukcji, w kolejności przycisków: najpierw krytyczne. */
export const WADY_Z_INSTRUKCJI = ["pekniecie", "odprysk", "plama_szkliwa", "odchylka_odcienia", "wypaczenie"] as const;

export const KRYTYCZNE: ReadonlySet<string> = new Set(["pekniecie", "odprysk"]);

const NAZWY: Record<string, string> = {
  ok: "dobra płytka",
  pekniecie: "pęknięcie",
  odprysk: "odprysk",
  plama_szkliwa: "plama szkliwa",
  odchylka_odcienia: "odchyłka odcienia",
  wypaczenie: "wypaczenie",
  naklucie_szkliwa: "nakłucie szkliwa",
  inna_wada: "inna wada",
};

/** Nazwa klasy modelu albo decyzji kontrolera, np. „pęknięcie”. */
export function nazwa(kod: string): string {
  return NAZWY[kod] ?? kod;
}

/** Decyzja kontrolera w zdaniu: „to nie wada”, „pęknięcie”, „inna wada (spoza instrukcji)”. */
export function opisDecyzji(decyzja: DecyzjaKontrolera): string {
  if (decyzja === "ok") return "to nie wada";
  if (decyzja === "inna_wada") return "inna wada (spoza instrukcji)";
  return nazwa(decyzja);
}

/** Czy kontroler potwierdził werdykt modelu. Nakłucia nie ma w instrukcji, więc „inna wada” to zgoda z modelem. */
export function zgodnaZModelem(klasaModelu: string, decyzja: DecyzjaKontrolera): boolean {
  return decyzja === klasaModelu || (klasaModelu === "naklucie_szkliwa" && decyzja === "inna_wada");
}

export function kluczPlytki(p: Pick<Plytka, "stacja" | "id">): string {
  return `${p.stacja}~${p.id}`;
}

/** Następna płytka bez decyzji kontrolera po pozycji `od` (z zawinięciem na początek); null, gdy wszystkie mają. */
export function nastepnaBezDecyzji(plytki: Plytka[], od: number): number | null {
  for (let krok = 1; krok <= plytki.length; krok += 1) {
    const i = (od + krok) % plytki.length;
    if (!plytki[i].decyzja) return i;
  }
  return null;
}

/** Pewność do pokazania: model nigdy nie jest pewny na 100%, więc „ponad 99%” zamiast zaokrąglonego „100%”. */
export function pewnosc(p: number): string {
  return p >= 0.995 ? "ponad 99%" : procent(100 * p, 0);
}

/** Szansa, że to dobra płytka: „mniej niż 0,1%” zamiast „0,0%”. */
export function szansaDobrej(p: number): string {
  return p < 0.001 ? "mniej niż 0,1%" : procent(100 * p, 1);
}
