// Ekran przy doku i widok sporu: liczby, porównanie z dokumentem i opisy prostymi słowami (dla magazyniera).
import { formaLiczby, liczba } from "./format";
import type { OperacjaDoku } from "./typy";

export const TRWA = new Set(["liczy", "zrodlo_zakonczone"]);

export function palety(n: number | null | undefined): string {
  return n === null || n === undefined ? "—" : `${liczba(n)} ${formaLiczby(n, "paleta", "palety", "palet")}`;
}

export function kartony(n: number | null | undefined): string {
  return n === null || n === undefined ? "—" : `${liczba(n)} ${formaLiczby(n, "karton", "kartony", "kartonów")}`;
}

export function rodzajOperacji(typ: string | null): string {
  return typ === "PZ" ? "Przyjęcie (PZ): towar wjeżdża do hali" : typ === "WZ" ? "Wydanie (WZ): towar wyjeżdża do naczepy" : "—";
}

export function trwa(op: Pick<OperacjaDoku, "stan">): boolean {
  return op.stan !== null && TRWA.has(op.stan);
}

/** Liczby, które teraz obowiązują: po ostatniej korekcie magazyniera albo z licznika. */
export function obowiazujace(op: OperacjaDoku): { palety: number | null; kartony: number | null; zKorekty: boolean } {
  if (op.po_korekcie && op.po_korekcie.zrodlo === "korekta") {
    return { palety: op.po_korekcie.palety, kartony: op.po_korekcie.kartony, zKorekty: true };
  }
  return { palety: op.palety, kartony: op.kartony, zKorekty: false };
}

/** „o 3 mniej niż w dokumencie”, „o 1 więcej niż w dokumencie”. */
export function opisRoznicy(roznica: number): string {
  return roznica < 0 ? `o ${liczba(-roznica)} mniej niż w dokumencie` : `o ${liczba(roznica)} więcej niż w dokumencie`;
}

export type Porownanie = {
  poziom: "trwa" | "zgodne" | "roznica" | "brak_dokumentu";
  tytul: string;
  zdania: string[];
};

/**
 * Porównanie z dokumentem prostymi słowami. W trakcie operacji licznik zwykle jest poniżej dokumentu (towar jeszcze
 * jedzie), więc czerwony alert pokazujemy wtedy tylko, gdy przejechało już o próg więcej niż w dokumencie. Po
 * zakończeniu: alert, gdy w paletach albo kartonach różnica sięga progu (domyślnie 2 szt., `doki_bc/zalozenia.yaml`).
 */
export function porownaj(op: OperacjaDoku): Porownanie {
  const prog = op.prog_niezgodnosci ?? 2;
  const teraz = obowiazujace(op);
  const pary: [string, number | null, number | null, (n: number) => string][] = [
    ["Palet", teraz.palety, op.palety_wg_dokumentu, palety],
    ["Kartonów", teraz.kartony, op.kartony_wg_dokumentu, kartony],
  ];
  const znane = pary.filter(([, x, dok]) => x !== null && dok !== null) as [string, number, number, (n: number) => string][];
  if (znane.length === 0) {
    return { poziom: "brak_dokumentu", tytul: "Brak liczb w dokumencie", zdania: ["Nie ma z czym porównać licznika."] };
  }
  if (trwa(op)) {
    const ponad = znane.filter(([, x, dok]) => x - dok >= prog);
    if (ponad.length) {
      return {
        poziom: "roznica",
        tytul: "Przejechało więcej, niż jest w dokumencie",
        zdania: ponad.map(([n, x, dok]) => `${n} jest już ${opisRoznicy(x - dok)}.`),
      };
    }
    const brakuje = znane.filter(([, x, dok]) => dok > x).map(([, x, dok, f]) => f(dok - x));
    return {
      poziom: "trwa",
      tytul: "Liczę na bieżąco",
      zdania: [brakuje.length ? `Do zgodności z dokumentem brakuje jeszcze: ${brakuje.join(" i ")}.` : "Na razie zgadza się z dokumentem."],
    };
  }
  const duze = znane.filter(([, x, dok]) => Math.abs(x - dok) >= prog);
  if (duze.length) {
    return {
      poziom: "roznica",
      tytul: "Różnica z dokumentem",
      zdania: [
        ...duze.map(([n, x, dok]) => `${n} jest ${opisRoznicy(x - dok)}.`),
        teraz.zKorekty
          ? "Tak wpisał magazynier po sprawdzeniu. Kierownik zobaczy tę operację na liście sporów."
          : "Sprawdź towar. Jeśli licznik się pomylił, kliknij „Koryguj” i wpisz, ile było naprawdę.",
      ],
    };
  }
  const male = znane.filter(([, x, dok]) => x !== dok);
  return {
    poziom: "zgodne",
    tytul: "Zgadza się z dokumentem",
    zdania: male.length
      ? male.map(([n, x, dok]) => `${n} jest ${opisRoznicy(x - dok)}: to mniej niż ${liczba(prog)} szt., więc bez alarmu.`)
      : ["Licznik i dokument podają te same liczby."],
  };
}

export const NAZWY_POWODOW_DOMYSLNE: Record<string, string> = {
  paleta_pietrowa: "dwie palety na jednym wózku (jedna na drugiej)",
  zasloniety: "towar był zasłonięty (wózek, człowiek, drugi wózek)",
  nie_przejechalo: "licznik policzył coś, co nie przejechało przez bramę",
  zawrocil: "towar wjechał i wrócił",
  inny: "inny powód (opisz)",
};

export function nazwaPowodu(kod: string, powody: Record<string, string> = NAZWY_POWODOW_DOMYSLNE): string {
  return powody[kod] ?? NAZWY_POWODOW_DOMYSLNE[kod] ?? kod;
}
