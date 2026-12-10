// Liczby, kwoty i daty po polsku. Brak wartości pokazujemy jako „—”.
import type { Roznica } from "./typy";

const BRAK = "—";
const MINUS = "−";

function formatter(cyfry: number): Intl.NumberFormat {
  return new Intl.NumberFormat("pl-PL", { minimumFractionDigits: cyfry, maximumFractionDigits: cyfry });
}

export function liczba(x: number | null | undefined, cyfry = 0): string {
  if (x === null || x === undefined || Number.isNaN(x)) return BRAK;
  return formatter(cyfry).format(x).replace("-", MINUS);
}

export function zl(x: number | null | undefined, cyfry = 0): string {
  const tekst = liczba(x, cyfry);
  return tekst === BRAK ? BRAK : `${tekst} zł`;
}

export function procent(x: number | null | undefined, cyfry = 1): string {
  const tekst = liczba(x, cyfry);
  return tekst === BRAK ? BRAK : `${tekst}%`;
}

/** Wartość ze znakiem, np. „+4,50 zł” albo „−1,2 pkt proc.”; zero bez znaku. */
export function zeZnakiem(x: number, cyfry: number, jednostka: string): string {
  const zaokraglona = Number(x.toFixed(cyfry));
  const znak = zaokraglona > 0 ? "+" : "";
  return `${znak}${liczba(zaokraglona, cyfry)} ${jednostka}`;
}

/** Przedział 95%, np. „od 1,37 do 7,63 zł”. */
export function przedzial(r: Roznica, cyfry: number, jednostka: string): string {
  return `od ${liczba(r.ci95[0], cyfry)} do ${liczba(r.ci95[1], cyfry)} ${jednostka}`;
}

/** Data z API (RRRR-MM-DD albo RRRR-MM-DDTgg:mm:ss, czas lokalny bez strefy), np. „30 września 2026”. */
export function data(iso: string): string {
  return new Intl.DateTimeFormat("pl-PL", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" }).format(
    jakoUtc(iso),
  );
}

export function dataCzas(iso: string): string {
  return new Intl.DateTimeFormat("pl-PL", {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
  }).format(jakoUtc(iso));
}

/** „dziś”, „1 dzień temu”, „106 dni temu”. */
export function dniTemu(dni: number): string {
  if (dni === 0) return "dziś";
  return dni === 1 ? "1 dzień temu" : `${liczba(dni)} dni temu`;
}

// Czas w API jest lokalny i bez strefy, więc czytamy go jako UTC i tak samo formatujemy: zegar się nie przesuwa.
function jakoUtc(iso: string): Date {
  return new Date(iso.length === 10 ? `${iso}T00:00:00Z` : `${iso}Z`);
}

/** Forma rzeczownika po liczbie: 1 konto, 2 konta, 5 kont, 12 kont, 22 konta. */
export function formaLiczby(n: number, jeden: string, kilka: string, wiele: string): string {
  const m = Math.abs(n);
  if (m === 1) return jeden;
  if ([2, 3, 4].includes(m % 10) && ![12, 13, 14].includes(m % 100)) return kilka;
  return wiele;
}

/** Sama godzina z czasu API, np. „7:15”. */
export function godzina(iso: string): string {
  return new Intl.DateTimeFormat("pl-PL", { hour: "numeric", minute: "2-digit", timeZone: "UTC" }).format(jakoUtc(iso));
}
