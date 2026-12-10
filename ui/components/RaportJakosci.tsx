// Raport dla kierownika jakości i brygadzistki: trzy pytania prostym językiem, liczby z GET /jakosc/raport.
// Bez słów „recall”, „p99” i „model progowy”: każda liczba ma obok zdanie, co znaczy.
import { data, formaLiczby, liczba, procent } from "@/lib/format";
import type { AudytOkresu, GodzinaZmiany, KorektyDnia, RaportJakosci as Raport } from "@/lib/typy";

const NAZWY_ZMIAN: Record<string, string> = { A: "rano (A)", B: "po południu (B)", C: "w nocy (C)" };

function naSto(x: number | null | undefined, cyfry = 1): string {
  return x === null || x === undefined ? "—" : `${liczba(x, cyfry)} na 100`;
}

function okres(a: AudytOkresu): string {
  if (a.linia !== null) return `Linia ${a.linia}, te same ${liczba(a.dni)} dni`;
  return a.dni === 1 ? data(a.do) : `${liczba(a.dni)} dni: od ${data(a.od)} do ${data(a.do)}`;
}

function Godziny({ godziny, limit }: { godziny: GodzinaZmiany[]; limit: number | null }) {
  const plytki = godziny.reduce((s, g) => s + g.plytki, 0);
  const doKontrolera = godziny.reduce((s, g) => s + g.do_kontrolera, 0);
  const ponad = limit === null ? [] : godziny.filter((g) => g.odsetek > limit);
  return (
    <>
      <p className="podsumowanie">
        Stacja oceniła {liczba(plytki)} {formaLiczby(plytki, "płytkę", "płytki", "płytek")} i wysłała do kontrolera{" "}
        {liczba(doKontrolera)}, czyli <strong>{naSto(plytki ? (100 * doKontrolera) / plytki : null)}</strong>.{" "}
        {limit === null
          ? "Limitu dla kontrolera nikt jeszcze nie ustalił."
          : ponad.length === 0
            ? `Żadna godzina nie przekroczyła limitu ${naSto(100 * limit, 0)}.`
            : `${liczba(ponad.length)} ${formaLiczby(ponad.length, "godzina przekroczyła", "godziny przekroczyły", "godzin przekroczyło")} limit ${naSto(100 * limit, 0)} (zaznaczone na czerwono).`}
      </p>
      <table className="tabela-raportu">
        <caption>Płytki do kontrolera w każdej godzinie zmiany</caption>
        <thead>
          <tr>
            <th scope="col">Zmiana</th>
            <th scope="col">Godzina zmiany</th>
            <th scope="col">Zegar</th>
            <th scope="col" className="liczba">
              Oceniła stacja
            </th>
            <th scope="col" className="liczba">
              Do kontrolera
            </th>
            <th scope="col" className="liczba">
              Na 100 płytek
            </th>
          </tr>
        </thead>
        <tbody>
          {godziny.map((g) => {
            const zaDuzo = limit !== null && g.odsetek > limit;
            return (
              <tr key={`${g.zmiana}-${g.godzina_zmiany}`} className={zaDuzo ? "ponad-limit" : undefined}>
                <td className="tekst">{NAZWY_ZMIAN[g.zmiana] ?? g.zmiana}</td>
                <td className="tekst">{liczba(g.godzina_zmiany)}.</td>
                <td className="tekst">
                  {g.od}–{g.do}
                </td>
                <td>{liczba(g.plytki)}</td>
                <td>{liczba(g.do_kontrolera)}</td>
                <td>
                  {liczba(100 * g.odsetek, 1)}
                  {zaDuzo ? " — powyżej limitu" : ""}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </>
  );
}

function Korekty({ k }: { k: KorektyDnia }) {
  return (
    <>
      <ul className="kafelki">
        <li>
          <span className="kafelek-liczba">{liczba(k.do_kontrolera)}</span>
          płytek stacja wysłała do kontrolera
        </li>
        <li>
          <span className="kafelek-liczba">{liczba(k.sprawdzone)}</span>
          ma decyzję kontrolera{k.czeka ? `, ${liczba(k.czeka)} czeka` : ""}
        </li>
        <li>
          <span className="kafelek-liczba">{liczba(k.korekty)}</span>
          razy kontroler poprawił model
        </li>
        <li>
          <span className="kafelek-liczba">{liczba(k.zmiany_zdania)}</span>
          razy kontroler zmienił zdanie
        </li>
      </ul>
      <table className="tabela-raportu">
        <caption>Co kontroler uznał (liczy się jego ostatnie kliknięcie)</caption>
        <tbody>
          <tr>
            <th scope="row">Zgodził się z modelem</th>
            <td>{liczba(k.zgodne)}</td>
          </tr>
          <tr>
            <th scope="row">„To nie wada”: model niepotrzebnie zatrzymał dobrą płytkę</th>
            <td>{liczba(k.nie_wada)}</td>
          </tr>
          <tr>
            <th scope="row">Inna wada z instrukcji niż ta, którą wskazał model</th>
            <td>{liczba(k.inna_wada_z_listy)}</td>
          </tr>
          <tr>
            <th scope="row">Wada, której nie ma w instrukcji („inna wada”)</th>
            <td>{liczba(k.wada_spoza)}</td>
          </tr>
          <tr>
            <th scope="row">W tym pęknięcia i odpryski według kontrolera</th>
            <td>{liczba(k.krytyczne_wg_kontrolera)}</td>
          </tr>
        </tbody>
      </table>
      <p className="przypis">
        Korekta to płytka, przy której kontroler nie zgodził się z modelem. Nowa wada z linii 3 (nakłucie szkliwa) nie
        ma jeszcze przycisku, więc „inna wada” przy takiej płytce to zgoda z modelem. Wszystkie decyzje kontrolerów
        trafiają do danych do douczenia modelu: czeka tam {liczba(k.kolejka_dogrywania.zdjecia)}{" "}
        {formaLiczby(k.kolejka_dogrywania.zdjecia, "zdjęcie", "zdjęcia", "zdjęć")}, z czego model nauczy się na{" "}
        {liczba(k.kolejka_dogrywania.z_etykieta_do_uczenia)} („inna wada” go nie uczy, bo nie mówi, jaka to wada).
      </p>
    </>
  );
}

function Audyt({ audyt, linie, wymog }: { audyt: AudytOkresu[]; linie: AudytOkresu[]; wymog: number | null }) {
  const dzien = audyt.find((a) => a.dni === 1);
  const najdluzszy = audyt.reduce<AudytOkresu | null>((m, a) => (!a.brak_danych && (!m || a.dni > m.dni) ? a : m), null);
  return (
    <>
      {najdluzszy && !najdluzszy.brak_danych ? (
        <p className="podsumowanie">
          W ostatnich {liczba(najdluzszy.dni)} dniach na każde 100 płytek z pęknięciem albo odpryskiem sortownia
          zatrzymała <strong>{liczba(najdluzszy.zatrzymane_na_100, 1)}</strong>.
          {wymog !== null
            ? ` Wymóg kierownika jakości: co najmniej ${liczba(100 * wymog, 0)} na 100${
                (najdluzszy.zatrzymane_na_100 ?? 0) >= 100 * wymog ? ", więc jest spełniony." : ", więc NIE jest spełniony."
              }`
            : ""}
        </p>
      ) : null}
      <table className="tabela-raportu">
        <caption>Pęknięcia i odpryski: zatrzymane na sortowni i szacunek tych, które przeszły</caption>
        <thead>
          <tr>
            <th scope="col">Okres</th>
            <th scope="col" className="liczba">
              Odrzucone na sortowni
            </th>
            <th scope="col" className="liczba">
              Audyt: sprawdzone płytki
            </th>
            <th scope="col" className="liczba">
              Audyt: znalezione pęknięcia i odpryski
            </th>
            <th scope="col" className="liczba">
              Szacunek: przeszło do klientów
            </th>
            <th scope="col" className="liczba">
              Zatrzymaliśmy
            </th>
          </tr>
        </thead>
        <tbody>
          {[...audyt, ...linie].map((a) => (
            <tr key={`${a.dni}-${a.linia ?? "razem"}`}>
              <th scope="row">{okres(a)}</th>
              {a.brak_danych ? (
                <td colSpan={5}>brak danych z audytu</td>
              ) : (
                <>
                  <td>{liczba(a.zatrzymane)}</td>
                  <td>{liczba(a.skontrolowane_w_audycie)}</td>
                  <td>{liczba(a.krytyczne_w_audycie)}</td>
                  <td>ok. {liczba(a.przepuszczone_szacunek, 0)}</td>
                  <td>
                    <strong>{naSto(a.zatrzymane_na_100)}</strong>
                  </td>
                </>
              )}
            </tr>
          ))}
        </tbody>
      </table>
      {dzien && !dzien.brak_danych ? (
        <p className="przypis">
          Audyt sprawdza mniej więcej co {liczba(dzien.co_ktora_plytka_w_audycie, 0)}. płytkę spośród tych, które przeszły
          sortownię. W jednym dniu to {liczba(dzien.skontrolowane_w_audycie)} płytek i zwykle zero albo jedno pęknięcie
          lub odprysk, więc wynik jednego dnia mocno skacze. Na decyzje patrz na wynik z 30 dni.
        </p>
      ) : null}
    </>
  );
}

export function RaportJakosci({ raport }: { raport: Raport }) {
  const limit = raport.limit_kontrolera?.odsetek ?? null;
  const wymog = raport.wymog_krytycznych?.odsetek ?? null;
  return (
    <div className="raport-jakosci">
      <section aria-labelledby="r1">
        <h2 id="r1">1. Ile płytek stacja wysłała do kontrolera{raport.dzien ? `: ${data(raport.dzien)}` : ""}</h2>
        <p className="przypis">
          Stacja wizyjna ocenia zdjęcie każdej płytki. Płytkę, której nie jest pewna, wysyła do kontrolera.
          {raport.limit_kontrolera
            ? ` Kontroler może sprawdzić najwyżej ${naSto(100 * raport.limit_kontrolera.odsetek, 0)} płytek (ustalił: ${raport.limit_kontrolera.podal.split(";")[0]}).`
            : ""}
        </p>
        {raport.godziny.length ? (
          <Godziny godziny={raport.godziny} limit={limit} />
        ) : (
          <p className="info">Ze stacji nie dotarły jeszcze żadne wyniki z tego dnia.</p>
        )}
      </section>

      <section aria-labelledby="r2">
        <h2 id="r2">2. Co kontrolerzy zrobili z tymi płytkami{raport.dzien ? `: ${data(raport.dzien)}` : ""}</h2>
        {raport.korekty ? <Korekty k={raport.korekty} /> : <p className="info">Brak płytek do kontrolera.</p>}
      </section>

      <section aria-labelledby="r3">
        <h2 id="r3">
          3. Ile pęknięć i odprysków zatrzymaliśmy, zanim płytki wyjechały
          {raport.dzien_audytu ? ` (audyt do ${data(raport.dzien_audytu)})` : ""}
        </h2>
        <p className="przypis">
          Po sortowni audyt wyjściowy sprawdza jeszcze raz część płytek. Jeśli znajduje pęknięcia i odpryski, to znaczy,
          że takie płytki przechodzą przez sortownię. Z tego szacujemy, ile ich przeszło do klientów, i liczymy, ile na
          każde 100 płytek z pęknięciem albo odpryskiem sortownia zatrzymała. Liczba dotyczy całej sortowni: kontrolera
          i stacji razem.
        </p>
        {raport.audyt.length ? (
          <Audyt audyt={raport.audyt} linie={raport.audyt_linie} wymog={wymog} />
        ) : (
          <p className="info">Brak danych audytu wyjściowego w MES.</p>
        )}
      </section>

      <details className="jak-czytac">
        <summary>Skąd te liczby</summary>
        <dl>
          <dt>Część 1 i 2</dt>
          <dd>
            Wyniki stacji wizyjnej i kliknięcia kontrolerów na ekranie „Płytki do kontrolera”. Serwer zabiera wyniki ze
            stacji co 5 minut. Godzinę liczymy według zegara stacji, a zmiany dzielimy tak jak MES: rano 6–14, po
            południu 14–22, w nocy 22–6.
          </dd>
          <dt>Część 3</dt>
          <dd>
            MES: odrzuty sortowni (pęknięcia i odpryski) i audyt wyjściowy. Szacunek przepuszczonych = pęknięcia i
            odpryski znalezione w audycie ÷ płytki sprawdzone w audycie × płytki, które przeszły sortownię.
          </dd>
          <dt>Limit i wymóg</dt>
          <dd>
            Ustalił kierownik jakości{raport.limit_kontrolera ? ` (${raport.limit_kontrolera.data})` : ""}: kontroler
            sprawdza najwyżej {limit === null ? "—" : procent(100 * limit, 0)} płytek, a sortownia ma zatrzymać co
            najmniej {wymog === null ? "—" : procent(100 * wymog, 0)} pęknięć i odprysków.
          </dd>
        </dl>
      </details>
    </div>
  );
}
