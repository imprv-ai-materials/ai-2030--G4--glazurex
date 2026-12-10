import type { Metadata } from "next";
import { connection } from "next/server";

import { EkranKontrolera } from "@/components/EkranKontrolera";
import { pobierzPlytki } from "@/lib/api";
import { data, dataCzas, liczba } from "@/lib/format";
import { kluczPlytki } from "@/lib/jakosc";

export const metadata: Metadata = { title: "Kontroler sortowni · Glazurex" };

type Parametry = { searchParams: Promise<{ dzien?: string; plytka?: string }> };

export default async function Kontroler({ searchParams }: Parametry) {
  await connection(); // płytki i decyzje zmieniają się co chwilę, więc stronę składamy przy każdym wejściu
  const { dzien, plytka } = await searchParams;
  const pobranie = await pobierzPlytki(dzien && /^\d{4}-\d{2}-\d{2}$/.test(dzien) ? dzien : undefined);
  if (!pobranie.ok) {
    return (
      <main className="strona">
        <h1>Płytki do kontrolera</h1>
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać płytek.</strong> {pobranie.komunikat}
          </p>
          {pobranie.szczegoly ? (
            <details>
              <summary>Szczegóły techniczne</summary>
              <code>{pobranie.szczegoly}</code>
            </details>
          ) : null}
        </div>
      </main>
    );
  }

  const k = pobranie.dane;
  const odbior = k.ostatni_odbior ? ` Ostatnio serwer zabrał wyniki ze stacji ${dataCzas(k.ostatni_odbior)}.` : "";
  if (!k.dzien || k.plytki.length === 0) {
    return (
      <main className="strona">
        <h1>Płytki do kontrolera</h1>
        <p className="info">
          Nie ma płytek do sprawdzenia{k.dzien ? ` z dnia ${data(k.dzien)}` : ""}. Serwer zabiera wyniki ze stacji na
          sortowni co 5 minut, więc nowe płytki pojawią się tu najpóźniej po kilku minutach.{odbior}
        </p>
      </main>
    );
  }

  const wskazana = k.plytki.findIndex((p) => kluczPlytki(p) === plytka);
  const pierwszaBez = k.plytki.findIndex((p) => !p.decyzja);
  const poczatek = wskazana >= 0 ? wskazana : pierwszaBez >= 0 ? pierwszaBez : 0;
  const progNiezatwierdzony = k.plytki.some((p) => !p.prog_zatwierdzony);

  return (
    <main className="strona strona-szeroka">
      <header className="naglowek-strony">
        <h1>Płytki do kontrolera: {data(k.dzien)}</h1>
        <p>
          Stacja wizyjna skierowała do kontrolera {liczba(k.plytki.length)} płytek, decyzję ma już {liczba(k.sprawdzone)}.
          {odbior}
        </p>
        <p className="przypis">
          Obejrzyj płytkę pod lampą i kliknij, co widzisz. Jeśli model się myli, kliknij to, co jest naprawdę: każda
          decyzja trafia do danych, na których douczamy model. Po pomyłce kliknij jeszcze raz właściwy przycisk, bo liczy
          się ostatnie kliknięcie.
        </p>
        {progNiezatwierdzony ? (
          <p className="ostrzezenie" role="note">
            Próbne działanie stacji: kierownik jakości nie zatwierdził jeszcze, od jakiej pewności płytka idzie do
            kontrolera. Stacja tylko podpowiada, a o płytce decydujesz Ty, tak jak dotąd.
          </p>
        ) : null}
        {pobranie.dni.length > 1 ? (
          <nav aria-label="Inne dni" className="dni-kolejki">
            Inne dni:{" "}
            {pobranie.dni.slice(0, 7).map((d) => (
              <a key={d.dzien} href={`/kontroler?dzien=${d.dzien}`} aria-current={d.dzien === k.dzien ? "page" : undefined}>
                {data(d.dzien)} ({liczba(d.sprawdzone)}/{liczba(d.plytki)})
              </a>
            ))}
          </nav>
        ) : null}
      </header>
      <EkranKontrolera plytki={k.plytki} kontrolerzy={k.kontrolerzy} poczatek={poczatek} />
    </main>
  );
}
