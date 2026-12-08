// Jedno zgłoszenie z kolejki analityka: co to za zdarzenie, trzy powody, powiązane konta i decyzja.
// Celowo bez p i oczekiwanej straty: analityk ocenia zdarzenie, a nie liczbę modelu.
import { dataCzas, zl } from "@/lib/format";
import type { Zgloszenie } from "@/lib/typy";

import { DecyzjaAnalityka } from "./DecyzjaAnalityka";
import { MiniGraf } from "./MiniGraf";

const TYPY: Record<string, string> = {
  zamowienie: "Zamówienie",
  zwrot: "Zwrot",
  punkty: "Operacja punktowa Club",
};
const RODZAJE_PUNKTOW: Record<string, string> = {
  wymiana: "wymiana punktów",
  polecenie: "polecenie",
  opinia: "punkty za opinię",
};
const METODY: Record<string, string> = {
  karta: "kartą",
  blik: "BLIK-iem",
  przelew: "przelewem",
  raty: "na raty",
  pobranie: "przy odbiorze",
};

export function opisTypu(z: Zgloszenie): string {
  const typ = TYPY[z.typ_zdarzenia] ?? z.typ_zdarzenia;
  if (z.typ_zdarzenia === "punkty" && z.rodzaj_zdarzenia) {
    return `${typ}: ${RODZAJE_PUNKTOW[z.rodzaj_zdarzenia] ?? z.rodzaj_zdarzenia}`;
  }
  return z.metoda_platnosci ? `${typ}, płatność ${METODY[z.metoda_platnosci] ?? z.metoda_platnosci}` : typ;
}

export function ZgloszenieKolejki({ zgloszenie: z }: { zgloszenie: Zgloszenie }) {
  const tytul = `zgloszenie-${z.id_zdarzenia}`;
  return (
    <article className="zgloszenie" aria-labelledby={tytul}>
      <header className="zgloszenie-naglowek">
        <span className="numer">{z.pozycja}</span>
        <h2 id={tytul}>
          {opisTypu(z)} <span className="kwota">{zl(z.kwota_pln, 2)}</span>
        </h2>
        <p className="przypis">
          {dataCzas(z.czas_lokalny)} · zdarzenie {z.id_zdarzenia}
        </p>
      </header>
      <div className="zgloszenie-tresc">
        <section aria-label="Powody">
          <h3>Dlaczego w kolejce</h3>
          <ol className="powody">
            {z.powody.map((p) => (
              <li key={p}>{p}</li>
            ))}
          </ol>
        </section>
        <MiniGraf graf={z.graf} />
        <DecyzjaAnalityka idZdarzenia={z.id_zdarzenia} poprzednia={z.decyzja} />
      </div>
    </article>
  );
}
