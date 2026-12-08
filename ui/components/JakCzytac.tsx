import { liczba } from "@/lib/format";

type Wlasciwosci = { okno: number; oknoKampanii: number; grupaKontrolnaPct: number };

export function JakCzytac({ okno, oknoKampanii, grupaKontrolnaPct }: Wlasciwosci) {
  return (
    <details className="jak-czytac" open>
      <summary>Jak czytać kartę segmentu</summary>
      <dl>
        <dt>Segment</dt>
        <dd>
          Grupa członków Glazurex Club, którzy kupują podobnie: gdzie (salon czy e-sklep), co, jak często, za ile i czy
          z kodem promocji. Członków przypisuje model raz w miesiącu, na ostatni dzień miesiąca. Nazwę i opis ma tylko
          segment, którego karta przeszła weryfikację i którą zatwierdził marketing.
        </dd>
        <dt>Liczebność</dt>
        <dd>
          Ilu członków jest w segmencie i jaka to część wszystkich, którzy kupili coś w ostatnich {okno} miesiącach.
        </dd>
        <dt>Średni koszyk (AOV)</dt>
        <dd>Wartość wszystkich zakupów netto (bez VAT) z {okno} miesięcy podzielona przez liczbę zakupów.</dd>
        <dt>Marża</dt>
        <dd>
          Marża ze sprzedaży jako procent wartości netto; obok marża w złotych na jednego członka segmentu w {okno}{" "}
          miesiącach.
        </dd>
        <dt>Udział online</dt>
        <dd>Jaka część wartości zakupów segmentu przeszła przez e-sklep; reszta to salony.</dd>
        <dt>Średnio w Club</dt>
        <dd>Ta sama miara dla wszystkich członków, którzy kupowali w {okno} miesiącach. Pomaga ocenić, czy segment się wyróżnia.</dd>
        <dt>Przykładowi klienci</dt>
        <dd>
          Trzech członków najbardziej podobnych do środka segmentu, żeby zobaczyć „typowego” klienta. Numer członka
          można wyszukać w systemie Club.
        </dd>
        <dt>Lista do Mailo i grupa kontrolna</dt>
        <dd>
          Plik CSV z członkami segmentu do importu w Mailo. Co miesiąc losowo {liczba(grupaKontrolnaPct)}% segmentu
          trafia do grupy kontrolnej, która nie dostaje kampanii. Tylko porównanie z nią pokazuje, ile sprzedaży dał
          sam mail, a ile ludzie kupiliby i tak.
        </dd>
        <dt>Wynik ostatniej kampanii</dt>
        <dd>
          Zakupy i marża w {oknoKampanii} dni po wysyłce: cała grupa z mailem wobec grupy kontrolnej. Liczymy wszystkie
          zakupy, nie tylko te z linku w mailu. Przedział 95% pokazuje, w jakim zakresie najpewniej leży prawdziwa
          różnica; jeśli obejmuje zero, nie wiadomo, czy mail coś dał. Wypisy liczymy na 1000 wysłanych maili.
        </dd>
      </dl>
    </details>
  );
}
