import type { Metadata } from "next";
import { connection } from "next/server";

import { JakCzytac } from "@/components/JakCzytac";
import { KartaSegmentu } from "@/components/KartaSegmentu";
import { pobierzKarty } from "@/lib/api";
import { data, dataCzas, liczba, procent } from "@/lib/format";

export const metadata: Metadata = { title: "Karty segmentów · Glazurex" };

export default async function KartySegmentow() {
  await connection(); // dane zmieniają się co miesiąc, więc stronę składamy przy każdym wejściu, a nie przy budowaniu
  const pobranie = await pobierzKarty();
  if (!pobranie.ok) {
    return (
      <main className="strona">
        <h1>Karty segmentów</h1>
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać kart segmentów.</strong> {pobranie.komunikat}
          </p>
          <p>
            Odśwież stronę za minutę. Jeśli komunikat się powtarza, przekaż go zespołowi danych razem ze szczegółami
            poniżej.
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

  const d = pobranie.dane;
  const zatwierdzone = d.segmenty.filter((s) => s.karta_zatwierdzona);
  const bezKarty = d.segmenty.filter((s) => !s.karta_zatwierdzona);
  const wspolne = { srednio: d.srednio_w_club, okno: d.okno_miesiecy, grupaKontrolnaPct: d.grupa_kontrolna_pct };

  return (
    <main className="strona">
      <header className="naglowek-strony">
        <h1>Karty segmentów Glazurex Club</h1>
        <p>
          Stan na <strong>{data(d.stan_na)}</strong> (zakupy z ostatnich {d.okno_miesiecy} miesięcy). Przeliczono{" "}
          {dataCzas(d.przeliczono)}; nowe karty pojawiają się 1. dnia każdego miesiąca.
        </p>
        <p>
          W Club jest {liczba(d.czlonkowie_club)} członków, z czego {liczba(d.kupujacy_w_oknie)} kupiło coś w ostatnich{" "}
          {d.okno_miesiecy} miesiącach i tylko oni są w segmentach. {liczba(d.szum)} z nich (
          {procent((100 * d.szum) / d.kupujacy_w_oknie)}) nie pasuje do żadnego segmentu (tzw. szum).
        </p>
      </header>

      <nav className="spis" aria-label="Segmenty na tej stronie">
        <ul>
          {d.segmenty.map((s) => (
            <li key={s.kod}>
              <a href={`#${s.kod}`}>
                <span className="kod">{s.kod}</span> {s.nazwa ?? "bez zatwierdzonej karty"}{" "}
                <span className="przypis">{liczba(s.czlonkowie)}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>

      <JakCzytac okno={d.okno_miesiecy} oknoKampanii={d.okno_kampanii_dni} grupaKontrolnaPct={d.grupa_kontrolna_pct} />

      <section aria-labelledby="zatwierdzone">
        <h2 id="zatwierdzone" className="sekcja">
          Segmenty z zatwierdzoną kartą ({zatwierdzone.length})
        </h2>
        {zatwierdzone.map((s) => (
          <KartaSegmentu key={s.kod} karta={s} {...wspolne} />
        ))}
      </section>

      {bezKarty.length > 0 ? (
        <section aria-labelledby="bez-karty">
          <h2 id="bez-karty" className="sekcja">
            Segmenty bez zatwierdzonej karty ({bezKarty.length})
          </h2>
          <p className="polityka">{d.polityka_wysylki}</p>
          {bezKarty.map((s) => (
            <KartaSegmentu key={s.kod} karta={s} {...wspolne} />
          ))}
        </section>
      ) : null}

      <footer className="stopka przypis">
        Dane: eksport systemów Glazurex, przeliczenie segmentów model {d.wersja_modelu}. Kwoty netto (bez VAT), w
        złotych. Definicje liczb: „Jak czytać kartę segmentu” na górze strony.
      </footer>
    </main>
  );
}
