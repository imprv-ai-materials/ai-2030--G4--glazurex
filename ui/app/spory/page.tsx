import type { Metadata } from "next";
import { connection } from "next/server";

import { pobierzSpory } from "@/lib/api";
import { kartony, palety } from "@/lib/doki";
import { data, liczba } from "@/lib/format";

export const metadata: Metadata = { title: "Spory z przewoźnikami · Glazurex" };

export default async function Spory() {
  await connection();
  const pobranie = await pobierzSpory();
  if (!pobranie.ok) {
    return (
      <main className="strona">
        <h1>Spory z przewoźnikami</h1>
        <div className="blad" role="alert">
          <p>
            <strong>Nie udało się wczytać listy.</strong> {pobranie.komunikat}
          </p>
        </div>
      </main>
    );
  }
  const { spory, policzone_operacje } = pobranie.dane;
  return (
    <main className="strona strona-szeroka">
      <header className="naglowek-strony">
        <h1>Spory z przewoźnikami: operacje do sprawdzenia</h1>
        <p>
          Kamera nad dokiem policzyła {liczba(policzone_operacje)} operacji. Tu są te, w których licznik różni się od
          dokumentu, magazynier poprawił liczbę albo przewoźnik zgłosił spór w WMS. Kliknij operację, żeby zobaczyć kolaż
          zdjęć z bramy i tekst do wysłania przewoźnikowi.
        </p>
      </header>
      {spory.length === 0 ? (
        <p className="info">Nie ma operacji do sprawdzenia.</p>
      ) : (
        <table className="tabela-sporow">
          <thead>
            <tr>
              <th scope="col">Operacja</th>
              <th scope="col">Data</th>
              <th scope="col">Dok</th>
              <th scope="col">Przewoźnik</th>
              <th scope="col">Dokument</th>
              <th scope="col">Kamera</th>
              <th scope="col">Co jest do zrobienia</th>
            </tr>
          </thead>
          <tbody>
            {spory.map((s) => (
              <tr key={s.nr_operacji} className={s.wynik_licznika === "niezgodnosc_do_potwierdzenia" ? "wiersz-roznica" : undefined}>
                <th scope="row">
                  <a href={`/spory/${s.nr_operacji}`}>{s.nr_operacji}</a>
                </th>
                <td>{s.data ? data(s.data) : "—"}</td>
                <td>{s.id_doku ?? "—"}</td>
                <td>{s.przewoznik ?? s.id_przewoznika ?? "—"}</td>
                <td>
                  {palety(s.palety_wg_dokumentu)}, {kartony(s.kartony_wg_dokumentu)}
                </td>
                <td>
                  {palety(s.palety)}, {kartony(s.kartony)}
                  {s.korekta ? " (po korekcie)" : ""}
                </td>
                <td>
                  {[
                    s.wynik_licznika === "niezgodnosc_do_potwierdzenia" ? "⚠ różnica z dokumentem" : null,
                    s.korekta ? `korekta: ${s.korekta.kto}` : null,
                    s.spor_wms ? `spór w WMS (${s.spor_wms.wynik === "w_toku" ? "w toku" : "rozstrzygnięty"})` : null,
                  ]
                    .filter(Boolean)
                    .join(" · ")}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </main>
  );
}
