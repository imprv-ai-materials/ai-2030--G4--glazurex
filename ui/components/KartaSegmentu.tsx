import { dniTemu, liczba, procent, zl } from "@/lib/format";
import type { KartaSegmentu as Karta, Miary } from "@/lib/typy";
import { WynikKampanii } from "./WynikKampanii";

type Wlasciwosci = { karta: Karta; srednio: Miary; okno: number; grupaKontrolnaPct: number };

export function KartaSegmentu({ karta, srednio, okno, grupaKontrolnaPct }: Wlasciwosci) {
  return (
    <article className="karta" id={karta.kod} aria-labelledby={`${karta.kod}-tytul`}>
      <header className="karta-naglowek">
        <span className="kod">{karta.kod}</span>
        <h2 id={`${karta.kod}-tytul`}>{karta.nazwa ?? `Segment ${karta.kod} (bez zatwierdzonej karty)`}</h2>
        {karta.opis ? (
          <p className="opis">{karta.opis}</p>
        ) : (
          <p className="opis przypis">
            Karta tego segmentu nie przeszła weryfikacji, więc nie ma zatwierdzonej nazwy ani opisu.
          </p>
        )}
      </header>

      <dl className="kafelki">
        <Kafelek etykieta="Liczebność" wartosc={liczba(karta.czlonkowie)}>
          członków; {procent(karta.udzial_w_kupujacych_pct)} kupujących w Club
        </Kafelek>
        <Kafelek etykieta="Średni koszyk (AOV)" wartosc={zl(karta.aov_netto)}>
          netto na zakup; średnio w Club {zl(srednio.aov_netto)}
        </Kafelek>
        <Kafelek etykieta="Marża" wartosc={procent(karta.marza_pct)}>
          {zl(karta.marza_na_czlonka)} na członka w {okno} mies.; średnio w Club {procent(srednio.marza_pct)}
        </Kafelek>
        <Kafelek etykieta="Udział online" wartosc={procent(karta.online_pct)} miernik={karta.online_pct}>
          wartości zakupów w e-sklepie; średnio w Club {procent(srednio.online_pct)}
        </Kafelek>
      </dl>

      <section className="przyklady">
        <h3>
          Przykładowi klienci <span className="przypis">najbardziej podobni do środka segmentu</span>
        </h3>
        <table className="tabela-liczb">
          <thead>
            <tr>
              <th scope="col">Numer członka</th>
              <th scope="col">Zakupy w {okno} mies.</th>
              <th scope="col">Średni koszyk</th>
              <th scope="col">Online</th>
              <th scope="col">Ostatni zakup</th>
              <th scope="col">Kupuje głównie</th>
            </tr>
          </thead>
          <tbody>
            {karta.przykladowi_klienci.map((k) => (
              <tr key={k.id_czlonka}>
                <th scope="row">{k.id_czlonka}</th>
                <td>{liczba(k.zakupy)}</td>
                <td>{zl(k.sredni_koszyk)}</td>
                <td>{procent(k.online_pct, 0)}</td>
                <td>{dniTemu(k.dni_od_zakupu)}</td>
                <td>
                  {k.glowna_kategoria} <span className="przypis">({procent(k.glowna_kategoria_pct, 0)} wartości)</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>

      <section className="lista">
        <h3>Lista do Mailo</h3>
        <p>
          {liczba(karta.lista.czlonkowie)} członków: <strong>{liczba(karta.lista.testowa)} do wysyłki</strong> i{" "}
          <strong>{liczba(karta.lista.kontrolna)} w grupie kontrolnej</strong> (losowo {liczba(grupaKontrolnaPct)}%
          segmentu). Grupa kontrolna nie może dostać kampanii, bo to ona pokazuje, ile kupiliby klienci bez maila.
        </p>
        {karta.lista.gotowa ? (
          <a className="przycisk" href={`/lista/${karta.kod}`} download>
            Pobierz listę do Mailo (CSV)
          </a>
        ) : (
          <p className="przypis">Lista nie jest jeszcze gotowa: przeliczenie tego miesiąca nie wylosowało grup.</p>
        )}
        <p className="przypis">
          Plik ma kolumny id_czlonka, segment i grupa (testowa albo kontrolna), w formacie importu Mailo.
        </p>
      </section>

      <WynikKampanii wynik={karta.ostatnia_kampania} />
    </article>
  );
}

function Kafelek({
  etykieta,
  wartosc,
  miernik,
  children,
}: {
  etykieta: string;
  wartosc: string;
  miernik?: number | null;
  children: React.ReactNode;
}) {
  return (
    <div className="kafelek">
      <dt>{etykieta}</dt>
      <dd>
        <span className="wartosc">{wartosc}</span>
        {miernik !== undefined && miernik !== null ? (
          <span className="miernik" aria-hidden="true">
            <span className="miernik-wypelnienie" style={{ width: `${Math.min(100, Math.max(0, miernik))}%` }} />
          </span>
        ) : null}
        <span className="podpis">{children}</span>
      </dd>
    </div>
  );
}
