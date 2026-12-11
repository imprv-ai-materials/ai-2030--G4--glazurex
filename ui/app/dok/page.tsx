import type { Metadata } from "next";
import { connection } from "next/server";

import { EkranDoku } from "@/components/EkranDoku";
import { pobierzDok, pobierzDoki } from "@/lib/api";
import { kartony, obowiazujace, palety, porownaj, trwa } from "@/lib/doki";
import { liczba } from "@/lib/format";

export const metadata: Metadata = { title: "Ekran przy doku · Glazurex" };

type Parametry = { searchParams: Promise<{ dok?: string }> };

function Blad({ tytul, komunikat, szczegoly }: { tytul: string; komunikat: string; szczegoly?: string }) {
  return (
    <main className="strona">
      <h1>{tytul}</h1>
      <div className="blad" role="alert">
        <p>
          <strong>Nie udało się wczytać danych.</strong> {komunikat}
        </p>
        {szczegoly ? (
          <details>
            <summary>Szczegóły techniczne</summary>
            <code>{szczegoly}</code>
          </details>
        ) : null}
      </div>
      <p>
        <a href="/dok">← Wszystkie doki</a>
      </p>
    </main>
  );
}

export default async function EkranPrzyDoku({ searchParams }: Parametry) {
  await connection(); // licznik zmienia się co chwilę, więc stronę składamy przy każdym wejściu
  const { dok } = await searchParams;
  const numer = dok && /^\d{1,2}$/.test(dok) ? Number(dok) : null;

  if (numer !== null) {
    const pobranie = await pobierzDok(numer);
    if (!pobranie.ok) return <Blad tytul={`Dok ${numer}`} komunikat={pobranie.komunikat} szczegoly={pobranie.szczegoly} />;
    return (
      <main className="strona strona-szeroka">
        <header className="naglowek-strony naglowek-doku">
          <h1>Dok {numer}</h1>
          <a href="/dok">← Wszystkie doki</a>
        </header>
        <EkranDoku dok={pobranie.dane} />
      </main>
    );
  }

  const pobranie = await pobierzDoki();
  if (!pobranie.ok) return <Blad tytul="Ekran przy doku" komunikat={pobranie.komunikat} szczegoly={pobranie.szczegoly} />;
  const { doki, niedostepne_moduly, moduly } = pobranie.dane;
  return (
    <main className="strona strona-szeroka">
      <header className="naglowek-strony">
        <h1>Ekran przy doku</h1>
        <p>Wybierz swój dok. Ekran pokaże obraz z kamery, licznik palet i kartonów i liczby z dokumentu.</p>
        {moduly === 0 ? (
          <p className="ostrzezenie" role="note">
            Serwer nie zna żadnego modułu przy doku (zmienna GLAZUREX_MODULY_DOKOW). Zgłoś to kierownikowi.
          </p>
        ) : null}
        {niedostepne_moduly > 0 ? (
          <p className="ostrzezenie" role="note">
            {liczba(niedostepne_moduly)} z {liczba(moduly)} modułów przy dokach nie odpowiada: ich doków nie widać.
          </p>
        ) : null}
      </header>
      {doki.length === 0 ? (
        <p className="info">Moduły nie liczyły jeszcze żadnej operacji.</p>
      ) : (
        <ul className="kafle-dokow">
          {doki.map((d) => {
            const p = porownaj(d);
            const teraz = obowiazujace(d);
            return (
              <li key={d.id_doku}>
                <a href={`/dok?dok=${d.id_doku}`} className={`kafel-doku ${p.poziom}`}>
                  <span className="numer">Dok {d.id_doku}</span>
                  <span className="stan">{trwa(d) ? "● liczy" : p.poziom === "roznica" ? "⚠ różnica" : "zakończona"}</span>
                  <span>{palety(teraz.palety)}</span>
                  <span>{kartony(teraz.kartony)}</span>
                  <span className="przypis">{d.nr_operacji}</span>
                </a>
              </li>
            );
          })}
        </ul>
      )}
    </main>
  );
}
