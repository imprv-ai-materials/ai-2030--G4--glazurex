// Widok sporu dla kierownika centrum dystrybucyjnego: operacja, dokument, licznik, korekta magazyniera, spór w WMS,
// kolaż klatek dowodowych i gotowy tekst do wysłania przewoźnikowi razem z kolażem.
import { kartony, nazwaPowodu, opisRoznicy, palety, rodzajOperacji } from "@/lib/doki";
import { data, dataCzas, liczba, zl } from "@/lib/format";
import type { SporSzczegoly } from "@/lib/typy";

import { KopiujTekst, Drukuj } from "./PrzyciskiSporu";

const STRONY: Record<string, string> = { przewoznik: "przewoźnik", glazurex: "Glazurex", odbiorca: "odbiorca" };
const WYNIKI_SPORU: Record<string, string> = {
  w_toku: "w toku",
  na_korzysc_glazurex: "na korzyść Glazurexu",
  na_korzysc_przewoznika: "na korzyść przewoźnika",
};

function Roznica({ x, dok }: { x: number | null; dok: number | null }) {
  if (x === null || dok === null || x === dok) return null;
  return <span className="roznica-liczby">{opisRoznicy(x - dok)}</span>;
}

export function WidokSporu({ s }: { s: SporSzczegoly }) {
  const niezgodnosc = s.wynik_licznika === "niezgodnosc_do_potwierdzenia";
  return (
    <article className="widok-sporu">
      <header className="naglowek-strony">
        <h1>Operacja {s.nr_operacji}</h1>
        <p>
          {rodzajOperacji(s.typ)} · {s.data ? dataCzas(s.data) : "data nieznana"} · dok {s.id_doku ?? "?"} · dokument{" "}
          {s.nr_dokumentu ?? "bez numeru"} · przewoźnik {s.przewoznik ?? s.id_przewoznika ?? "nieznany"}
        </p>
        {niezgodnosc ? (
          <p className="porownanie-doku roznica" role="alert">
            Kamera policzyła inaczej niż dokument (różnica od {liczba(s.prog_niezgodnosci)} szt.). Sprawdź kolaż, zanim
            wyślesz go przewoźnikowi.
          </p>
        ) : null}
      </header>

      <table className="tabela-sporu">
        <thead>
          <tr>
            <th scope="col">Skąd liczba</th>
            <th scope="col">Palety</th>
            <th scope="col">Kartony</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Dokument WMS</th>
            <td>{liczba(s.palety_wg_dokumentu)}</td>
            <td>{liczba(s.kartony_wg_dokumentu)}</td>
          </tr>
          <tr>
            <th scope="row">Kamera nad bramą (licznik)</th>
            <td>
              {liczba(s.palety_licznik)} <Roznica x={s.palety_licznik} dok={s.palety_wg_dokumentu} />
            </td>
            <td>
              {liczba(s.kartony_licznik)} <Roznica x={s.kartony_licznik} dok={s.kartony_wg_dokumentu} />
            </td>
          </tr>
          {s.korekta ? (
            <tr>
              <th scope="row">
                Korekta magazyniera {s.korekta.kto} ({dataCzas(s.korekta.kiedy)})
              </th>
              <td>
                {liczba(s.korekta.palety)} <Roznica x={s.korekta.palety} dok={s.palety_wg_dokumentu} />
              </td>
              <td>
                {liczba(s.korekta.kartony)} <Roznica x={s.korekta.kartony} dok={s.kartony_wg_dokumentu} />
              </td>
            </tr>
          ) : null}
          <tr>
            <th scope="row">Wpis magazyniera w WMS</th>
            <td>{liczba(s.palety_wpisane)}</td>
            <td>{liczba(s.kartony_wpisane)}</td>
          </tr>
        </tbody>
      </table>
      {s.korekta ? (
        <p className="przypis">
          Powód korekty: {nazwaPowodu(s.korekta.powod)}
          {s.korekta.opis_powodu ? ` (${s.korekta.opis_powodu})` : ""}.
        </p>
      ) : null}

      {s.spor_wms ? (
        <section aria-label="Spór w WMS" className="spor-wms">
          <h2>Spór w WMS ({s.spor_wms.id_sporu})</h2>
          <p>
            Zgłosił: {STRONY[s.spor_wms.strona_zglaszajaca] ?? s.spor_wms.strona_zglaszajaca}
            {s.spor_wms.data_zgloszenia ? `, ${data(s.spor_wms.data_zgloszenia)}` : ""}. Różnica według zgłoszenia:{" "}
            {palety(s.spor_wms.roznica_palet)}, {kartony(s.spor_wms.roznica_kartonow)}. Stan:{" "}
            {WYNIKI_SPORU[s.spor_wms.wynik] ?? s.spor_wms.wynik}
            {s.spor_wms.kwota_noty_pln !== null ? `, nota ${zl(s.spor_wms.kwota_noty_pln, 2)}` : ""}.
          </p>
        </section>
      ) : null}

      <section aria-label="Kolaż klatek dowodowych" className="kolaz-sporu">
        <h2>Kolaż klatek dowodowych</h2>
        {s.ma_kolaz ? (
          <>
            <p className="przypis">
              Każde zdjęcie to chwila, w której sztuka przejechała przez próg bramy, z datą i godziną. Zielona ramka: sztuka
              liczy się do wyniku kamery ({liczba(s.przekroczenia_zaliczone)} z {liczba(s.przekroczenia)} zdjęć).
            </p>
            <a href={`/spory/kolaz/${s.nr_operacji}`} target="_blank" rel="noreferrer">
              <img src={`/spory/kolaz/${s.nr_operacji}`} alt={`Kolaż klatek dowodowych operacji ${s.nr_operacji}`} />
            </a>
            <p>
              <a className="przycisk-pobierz" href={`/spory/kolaz/${s.nr_operacji}?pobierz=1`} download>
                Pobierz kolaż do wysłania przewoźnikowi
              </a>
            </p>
            {s.sha256_kolazu ? (
              <p className="przypis skrot">SHA-256 pliku kolażu: {s.sha256_kolazu}</p>
            ) : null}
          </>
        ) : (
          <p className="info">Serwer nie ma jeszcze kolażu tej operacji (moduł przy doku odda go przy najbliższej synchronizacji).</p>
        )}
      </section>

      <section aria-label="Tekst dla przewoźnika" className="tekst-przewoznika">
        <h2>Tekst do wysłania przewoźnikowi</h2>
        <p>{s.tekst_dla_przewoznika}</p>
        <div className="przyciski-korekty nie-drukuj">
          <KopiujTekst tekst={s.tekst_dla_przewoznika} />
          <Drukuj />
        </div>
      </section>
      <p className="przypis">
        Liczenie: moduł {s.modul}, model {s.wersja_modelu ?? "?"}
        {s.koniec_liczenia ? `, zakończone ${dataCzas(s.koniec_liczenia)}` : ""}.
      </p>
    </article>
  );
}
