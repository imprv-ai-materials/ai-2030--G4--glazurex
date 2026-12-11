"use client";

// Ekran przy doku dla magazyniera: obraz z kamery na żywo z ramkami i numerami, duży licznik palet i kartonów, liczby
// z dokumentu obok, czerwony alert przy różnicy i przycisk „Koryguj”. Dane idą przez panel (trasy app/dok/*) do API,
// a stamtąd do modułu przy doku. Korekta zapisuje się na module razem z nagraniem i klatkami do kolejki dogrywania.
import { useEffect, useRef, useState } from "react";

import { kartony, nazwaPowodu, obowiazujace, palety, porownaj, rodzajOperacji, trwa } from "@/lib/doki";
import { godzina, liczba } from "@/lib/format";
import type { Dok, OperacjaDoku, ZapisanaKorektaDoku } from "@/lib/typy";

export const KLUCZ_MAGAZYNIERA = "glazurex-magazynier";

type Wlasciwosci = {
  dok: Dok;
  /** co ile milisekund pytać o stan i odświeżać obraz; 0 wyłącza (testy) */
  odswiezanieMs?: number;
};

export function EkranDoku({ dok, odswiezanieMs = 1000 }: Wlasciwosci) {
  const [op, ustawOp] = useState<OperacjaDoku>(dok);
  const [klatka, ustawKlatke] = useState(0);
  const [polaczenie, ustawPolaczenie] = useState(true);
  const [korekta, ustawKorekta] = useState(false);
  const [komunikat, ustawKomunikat] = useState<string | null>(null);

  const liczy = trwa(op);
  useEffect(() => {
    if (!odswiezanieMs) return;
    let aktywny = true;
    const stan = window.setInterval(async () => {
      try {
        const odpowiedz = await fetch(`/dok/stan/${dok.id_doku}`, { cache: "no-store" });
        if (!odpowiedz.ok) throw new Error(String(odpowiedz.status));
        const nowy = (await odpowiedz.json()) as OperacjaDoku;
        if (aktywny) {
          ustawOp(nowy);
          ustawPolaczenie(true);
        }
      } catch {
        if (aktywny) ustawPolaczenie(false);
      }
    }, odswiezanieMs);
    return () => {
      aktywny = false;
      window.clearInterval(stan);
    };
  }, [dok.id_doku, odswiezanieMs]);

  useEffect(() => {
    if (!odswiezanieMs || !liczy) return;
    const obraz = window.setInterval(() => ustawKlatke((k) => k + 1), Math.max(250, odswiezanieMs / 3));
    return () => window.clearInterval(obraz);
  }, [liczy, odswiezanieMs]);

  const teraz = obowiazujace(op);
  const p = porownaj(op);

  return (
    <div className="ekran-doku">
      <section className="obraz-doku" aria-label="Obraz z kamery na żywo">
        <img
          src={`/dok/podglad/${encodeURIComponent(op.nr_operacji)}?k=${klatka}`}
          alt={`Kamera nad dokiem ${op.id_doku}: palety i kartony w ramkach z numerami`}
        />
        <p className="przypis">
          Ramka z napisem <strong>P12</strong> to paleta nr 12, <strong>K7</strong> to karton nr 7. Zielona linia to próg
          bramy: liczy się dopiero to, co ją przejedzie.
          {liczy ? " Obraz odświeża się sam." : " Operacja zakończona: widać ostatnią klatkę."}
        </p>
        {!polaczenie ? (
          <p className="ostrzezenie" role="status">
            Brak połączenia z serwerem. Liczby mogą być nieaktualne; ekran spróbuje znowu za chwilę.
          </p>
        ) : null}
      </section>

      <section className="liczniki-doku" aria-label="Licznik i dokument">
        <p className="przypis">
          Dok {op.id_doku} · {rodzajOperacji(op.typ)}
          <br />
          Operacja {op.nr_operacji} · dokument {op.nr_dokumentu ?? "bez numeru"}
          {op.start ? ` · od godz. ${godzina(op.start)}` : ""}
        </p>
        <p className={`stan-operacji ${liczy ? "trwa" : "koniec"}`}>{liczy ? "● Liczę na żywo" : "Operacja zakończona"}</p>

        <div className="liczniki-para">
          <Licznik nazwa="Palety" wartosc={teraz.palety} dokument={op.palety_wg_dokumentu} />
          <Licznik nazwa="Kartony" wartosc={teraz.kartony} dokument={op.kartony_wg_dokumentu} />
        </div>
        {teraz.zKorekty && op.korekta ? (
          <p className="przypis">
            Po korekcie: {op.korekta.kto}, godz. {godzina(op.korekta.kiedy)} ({nazwaPowodu(op.korekta.powod, dok.powody)}).
            Kamera policzyła {palety(op.palety)} i {kartony(op.kartony)}.
          </p>
        ) : null}

        <div className={`porownanie-doku ${p.poziom}`} role={p.poziom === "roznica" ? "alert" : "status"}>
          <p className="tytul">{p.poziom === "roznica" ? "⚠ " : p.poziom === "zgodne" ? "✓ " : ""}{p.tytul}</p>
          {p.zdania.map((z) => (
            <p key={z}>{z}</p>
          ))}
        </div>

        {komunikat ? (
          <p role="status" className="zapisana">
            {komunikat}
          </p>
        ) : null}

        {korekta ? (
          <FormularzKorekty
            op={op}
            dok={dok}
            onAnuluj={() => ustawKorekta(false)}
            onZapisano={(wynik) => {
              ustawOp(wynik);
              ustawKorekta(false);
              const k = wynik.zapisana_korekta;
              ustawKomunikat(
                k
                  ? `Zapisano korektę: ${palety(k.palety)} i ${kartony(k.kartony)}. Nagranie tej operacji trafiło do sprawdzenia przez zespół danych${k.blad_paczki ? " (z błędem przy kopiowaniu nagrania: zgłoś kierownikowi)" : ""}.`
                  : "Zapisano korektę.",
              );
            }}
          />
        ) : (
          <div className="koryguj">
            <button type="button" className="przycisk-koryguj" disabled={liczy} onClick={() => ustawKorekta(true)}>
              Koryguj
            </button>
            <p className="przypis">
              {liczy
                ? "Poprawić liczby można po zakończeniu operacji."
                : "Kliknij, jeśli licznik pokazuje inną liczbę niż ta, która naprawdę przejechała."}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}

function Licznik({ nazwa, wartosc, dokument }: { nazwa: string; wartosc: number | null; dokument: number | null }) {
  return (
    <div className="licznik-doku">
      <p className="nazwa">{nazwa}</p>
      <p className="wartosc" aria-label={`${nazwa}: ${wartosc ?? "brak"}`}>
        {liczba(wartosc)}
      </p>
      <p className="dokument">w dokumencie: {liczba(dokument)}</p>
    </div>
  );
}

type Formularz = {
  op: OperacjaDoku;
  dok: Dok;
  onAnuluj: () => void;
  onZapisano: (wynik: ZapisanaKorektaDoku) => void;
};

function FormularzKorekty({ op, dok, onAnuluj, onZapisano }: Formularz) {
  const teraz = obowiazujace(op);
  const [p, ustawP] = useState(teraz.palety ?? 0);
  const [k, ustawK] = useState(teraz.kartony ?? 0);
  const [powod, ustawPowod] = useState("");
  const [opis, ustawOpis] = useState("");
  const [kto, ustawKto] = useState("");
  const [wysylanie, ustawWysylanie] = useState(false);
  const [blad, ustawBlad] = useState<string | null>(null);
  const pierwsze = useRef<HTMLInputElement>(null);

  useEffect(() => {
    ustawKto(window.localStorage.getItem(KLUCZ_MAGAZYNIERA) ?? "");
    pierwsze.current?.focus();
  }, []);

  const powody = Object.keys(dok.powody).length ? dok.powody : null;

  async function zapisz(e: React.FormEvent) {
    e.preventDefault();
    if (!kto) return ustawBlad("Wybierz swój numer magazyniera.");
    if (!powod) return ustawBlad("Wybierz, dlaczego poprawiasz liczbę.");
    if (powod === "inny" && !opis.trim()) return ustawBlad("Napisz krótko, co się stało.");
    ustawBlad(null);
    ustawWysylanie(true);
    window.localStorage.setItem(KLUCZ_MAGAZYNIERA, kto);
    try {
      const odpowiedz = await fetch("/dok/korekta", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nr_operacji: op.nr_operacji,
          palety: p,
          kartony: k,
          powod,
          opis_powodu: opis.trim() || null,
          kto,
        }),
      });
      const tresc = (await odpowiedz.json().catch(() => null)) as (ZapisanaKorektaDoku & { detail?: unknown }) | null;
      if (!odpowiedz.ok || !tresc) {
        ustawBlad(typeof tresc?.detail === "string" ? tresc.detail : `Nie zapisano (błąd ${odpowiedz.status}). Spróbuj jeszcze raz.`);
        return;
      }
      onZapisano(tresc);
    } catch {
      ustawBlad("Nie zapisano: brak połączenia z serwerem. Spróbuj jeszcze raz.");
    } finally {
      ustawWysylanie(false);
    }
  }

  return (
    <form className="formularz-korekty" onSubmit={zapisz} aria-label="Korekta liczby">
      <h2>Ile przejechało naprawdę?</h2>
      <div className="liczniki-para">
        <Liczba nazwa="Palety" wartosc={p} ustaw={ustawP} wejscie={pierwsze} />
        <Liczba nazwa="Kartony" wartosc={k} ustaw={ustawK} />
      </div>
      <fieldset>
        <legend>Dlaczego poprawiasz?</legend>
        {Object.entries(powody ?? {}).map(([kod, nazwa]) => (
          <label key={kod} className="powod">
            <input type="radio" name="powod" value={kod} checked={powod === kod} onChange={() => ustawPowod(kod)} /> {nazwa}
          </label>
        ))}
        {!powody ? <p className="przypis">Nie udało się pobrać listy powodów z modułu.</p> : null}
      </fieldset>
      {powod === "inny" ? (
        <label className="opis-powodu">
          Co się stało?
          <textarea value={opis} onChange={(e) => ustawOpis(e.target.value)} rows={2} maxLength={500} />
        </label>
      ) : null}
      <label className="wybor-analityka">
        Twój numer:{" "}
        <select value={kto} onChange={(e) => ustawKto(e.target.value)}>
          <option value="">wybierz</option>
          {dok.magazynierzy.map((m) => (
            <option key={m} value={m}>
              {m}
            </option>
          ))}
        </select>
      </label>
      {blad ? (
        <p role="alert" className="blad-decyzji">
          {blad}
        </p>
      ) : null}
      <div className="przyciski-korekty">
        <button type="submit" className="przycisk-zapisz" disabled={wysylanie}>
          {wysylanie ? "Zapisuję…" : "Zapisz korektę"}
        </button>
        <button type="button" onClick={onAnuluj} disabled={wysylanie}>
          Anuluj
        </button>
      </div>
      <p className="przypis">
        Wynik kamery zostaje zapisany obok. Twoja liczba i nagranie trafią do kierownika i do zespołu, który uczy kamerę
        na jej pomyłkach.
      </p>
    </form>
  );
}

type PoleLiczby = {
  nazwa: string;
  wartosc: number;
  ustaw: (n: number) => void;
  wejscie?: React.RefObject<HTMLInputElement | null>;
};

function Liczba({ nazwa, wartosc, ustaw, wejscie }: PoleLiczby) {
  const zmien = (n: number) => ustaw(Math.max(0, Math.min(999, n)));
  return (
    <div className="licznik-doku pole-liczby">
      <label className="nazwa" htmlFor={`liczba-${nazwa}`}>
        {nazwa}
      </label>
      <div className="plus-minus">
        <button type="button" aria-label={`${nazwa}: o jeden mniej`} onClick={() => zmien(wartosc - 1)}>
          −
        </button>
        <input
          id={`liczba-${nazwa}`}
          ref={wejscie}
          type="number"
          inputMode="numeric"
          min={0}
          max={999}
          value={wartosc}
          onChange={(e) => zmien(Number.parseInt(e.target.value || "0", 10))}
        />
        <button type="button" aria-label={`${nazwa}: o jeden więcej`} onClick={() => zmien(wartosc + 1)}>
          +
        </button>
      </div>
    </div>
  );
}
