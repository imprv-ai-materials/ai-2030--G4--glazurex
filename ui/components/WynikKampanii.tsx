import { data, liczba, procent, przedzial, zeZnakiem, zl } from "@/lib/format";
import type { Werdykt, WynikKampanii as Wynik } from "@/lib/typy";

const WERDYKTY: Record<Werdykt, { ikona: string; tytul: string; wyjasnienie: string; klasa: string }> = {
  wzrost: {
    ikona: "✓",
    tytul: "Mail zwiększył marżę",
    wyjasnienie: "Cały przedział 95% różnicy marży jest powyżej zera: grupa z mailem zostawiła więcej marży.",
    klasa: "werdykt-wzrost",
  },
  spadek: {
    ikona: "✕",
    tytul: "Mail obniżył marżę",
    wyjasnienie: "Cały przedział 95% różnicy marży jest poniżej zera: grupa z mailem zostawiła mniej marży.",
    klasa: "werdykt-spadek",
  },
  brak_pewnej_roznicy: {
    ikona: "○",
    tytul: "Nie widać pewnej różnicy",
    wyjasnienie:
      "Przedział 95% różnicy marży obejmuje zero: na tych danych nie da się powiedzieć, czy mail coś zmienił.",
    klasa: "werdykt-brak",
  },
};

export function WynikKampanii({ wynik }: { wynik: Wynik }) {
  const k = wynik.kampania;
  return (
    <section className="kampania">
      <h3>
        Wynik ostatniej kampanii <span className="przypis">zakupy i marża w {wynik.okno_dni} dni po wysyłce</span>
      </h3>
      {k ? (
        <p className="kampania-nazwa">
          {k.id_kampanii} „{k.tytul}” (temat: {k.temat}), wysłana {data(k.data_wysylki)}
        </p>
      ) : null}
      {wynik.status === "wynik" ? <Liczby wynik={wynik} /> : <BrakWyniku wynik={wynik} />}
    </section>
  );
}

function Liczby({ wynik }: { wynik: Wynik }) {
  const m = wynik.z_mailem!;
  const kontr = wynik.kontrolna!;
  const rm = wynik.roznica_marzy_na_czlonka!;
  const rk = wynik.roznica_kupujacych_pkt!;
  const w = WERDYKTY[wynik.werdykt!];
  return (
    <>
      <p className={`werdykt ${w.klasa}`}>
        <span className="werdykt-ikona" aria-hidden="true">
          {w.ikona}
        </span>
        <strong>{w.tytul}</strong> <span>{w.wyjasnienie}</span>
      </p>
      <table className="tabela-liczb">
        <thead>
          <tr>
            <th scope="col">Miara</th>
            <th scope="col">Grupa z mailem</th>
            <th scope="col">Grupa kontrolna (bez maila)</th>
            <th scope="col">Różnica (przedział 95%)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Kupiło</th>
            <td>
              {procent(m.kupujacy_pct)} <span className="przypis">({liczba(m.kupujacy)} z {liczba(m.czlonkowie)})</span>
            </td>
            <td>
              {procent(kontr.kupujacy_pct)}{" "}
              <span className="przypis">
                ({liczba(kontr.kupujacy)} z {liczba(kontr.czlonkowie)})
              </span>
            </td>
            <td>
              {zeZnakiem(rk.wartosc, 1, "pkt proc.")} <span className="przypis">({przedzial(rk, 1, "pkt proc.")})</span>
            </td>
          </tr>
          <tr>
            <th scope="row">Marża na członka</th>
            <td>{zl(m.marza_na_czlonka, 2)}</td>
            <td>{zl(kontr.marza_na_czlonka, 2)}</td>
            <td>
              {zeZnakiem(rm.wartosc, 2, "zł")} <span className="przypis">({przedzial(rm, 2, "zł")})</span>
            </td>
          </tr>
        </tbody>
      </table>
      <p className="wypisy">
        Wypisy z newslettera: <strong>{liczba(wynik.wypisy_na_1000_maili ?? null, 1)}</strong> na 1000 wysłanych
        maili ({liczba(m.maile ?? null)} maili).
      </p>
    </>
  );
}

function BrakWyniku({ wynik }: { wynik: Wynik }) {
  return (
    <>
      <p className="brak-wyniku">
        <span className="werdykt-ikona" aria-hidden="true">
          i
        </span>
        <strong>Jeszcze nie ma wyniku.</strong> <span>{wynik.powod}</span>
      </p>
      <p className="przypis">
        Wynik pojawi się tu sam po pierwszej kampanii wysłanej z listy z grupą kontrolną, gdy minie {wynik.okno_dni}{" "}
        dni. Karta pokaże wtedy:
      </p>
      <table className="tabela-liczb tabela-pusta" aria-label="Układ wyniku kampanii, jeszcze bez liczb">
        <thead>
          <tr>
            <th scope="col">Miara</th>
            <th scope="col">Grupa z mailem</th>
            <th scope="col">Grupa kontrolna (bez maila)</th>
            <th scope="col">Różnica (przedział 95%)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <th scope="row">Kupiło</th>
            <td>—</td>
            <td>—</td>
            <td>—</td>
          </tr>
          <tr>
            <th scope="row">Marża na członka</th>
            <td>—</td>
            <td>—</td>
            <td>—</td>
          </tr>
        </tbody>
      </table>
      <p className="przypis">Wypisy z newslettera na 1000 wysłanych maili: —</p>
    </>
  );
}
