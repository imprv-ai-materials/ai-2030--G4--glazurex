# RULES-22 — reguły antyfraudowe e-sklepu Glazurex

Wdrożone 14 marca 2022 roku w bramce płatności po fali oszustw kartowych w weekendowe wieczory (luty–marzec 2022). Reguły działają na każdym zdarzeniu: zamówieniu, zwrocie i operacji punktowej Glazurex Club. Akcja „blokada” zatrzymuje zdarzenie, akcja „kolejka” wysyła alert do zespołu ryzyka (alerty nieprzejrzane w ciągu 24 h są automatycznie przepuszczane). Czas w warunkach reguł: lokalny (Europe/Warsaw).

| Kod | Warunek | Akcja | Właściciel |
|---|---|---|---|
| R01 | zamówienie > 2 000 PLN i konto młodsze niż 7 dni | blokada | Robert Malinowski |
| R02 | adres dostawy ≠ adres rozliczeniowy i kwota > 1 000 PLN | kolejka | Robert Malinowski |
| R03 | piątek lub sobota 18:00–24:00 (czas lokalny), kwota > 1 500 PLN, pierwsze zamówienie z tego urządzenia | blokada | Robert Malinowski |
| R04 | karta z BIN spoza PL i dostawa w PL | kolejka | Bramka płatności (dostawca) |
| R05 | ≥ 3 odmowy autoryzacji z urządzenia w 60 min | blokada | Bramka płatności (dostawca) |
| R06 | ≥ 2 różne karty na koncie w 24 h | kolejka | Robert Malinowski |
| R07 | e-mail z domeny jednorazowej | kolejka | Kamil Nowicki |
| R08 | zwrot > 80% wartości zamówienia w ciągu 3 dni od dostawy | kolejka | Dział obsługi zwrotów |
| R09 | zwrot bez numeru przesyłki zwrotnej | kolejka | Dział obsługi zwrotów |
| R10 | wymiana > 5 000 pkt w jednej operacji | kolejka | Zespół Glazurex Club |
| R11 | > 3 polecenia z jednego konta w 24 h | kolejka | Zespół Glazurex Club |
| R12 | raty, konto młodsze niż 30 dni i kwota > 3 000 PLN | kolejka | Robert Malinowski |
| R13 | IP spoza PL | kolejka | Kamil Nowicki |
| R14 | karta, e-mail lub urządzenie na czarnej liście | blokada | Robert Malinowski |

## Uzasadnienie (marzec 2022)

- **R01** — W lutym i marcu 2022 większość strat kartowych pochodziła z kont założonych w dniu zamówienia i z koszyków powyżej 2 000 PLN.
- **R02** — Oszuści zamawiali na adres inny niż adres płatnika karty (punkty odbioru, adresy „słupów”).
- **R03** — Fala oszustw kartowych w weekendowe wieczory: zamówienia składane w piątek i sobotę po 18:00, gdy zespół nie pracuje, z urządzeń widzianych pierwszy raz.
- **R04** — Część kradzionych kart pochodziła od wydawców spoza Polski, a dostawy kierowano na adresy w kraju.
- **R05** — Testowanie kradzionych kart: kilka odmów autoryzacji z jednego urządzenia w krótkim czasie.
- **R06** — Sprawcy zmieniali karty na jednym koncie, aż któraś przeszła autoryzację.
- **R07** — Konta zakładane na adresy z jednorazowych skrzynek pocztowych.
- **R08** — Zwroty pełnej wartości zaraz po dostawie przy zamówieniach opłaconych kradzioną kartą.
- **R09** — Zwroty zgłaszane bez numeru przesyłki zwrotnej, których nie dało się potem odnaleźć.
- **R10** — Pojedyncze wymiany bardzo dużej liczby punktów po przejęciu kont członków Club.
- **R11** — Seryjne polecenia z jednego konta w ciągu doby.
- **R12** — Pierwsze zamówienia na raty o wysokiej wartości z kont założonych kilka dni wcześniej.
- **R13** — Zamówienia składane z adresów IP spoza Polski przy dostawie w kraju.
- **R14** — Karty, adresy e-mail i urządzenia, które wcześniej brały udział w potwierdzonym oszustwie.

Zmiany reguł zatwierdza kierownik zespołu ryzyka e-commerce. Od wdrożenia reguły nie były modyfikowane.
