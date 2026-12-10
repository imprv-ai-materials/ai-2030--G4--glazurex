"use client";

// Ekran kontrolera na sortowni: duże zdjęcie płytki z mapą uwagi modelu, werdykt i pewność modelu, przyciski decyzji.
// Każde kliknięcie idzie przez panel (POST /kontroler/korekta, trasa app/kontroler/korekta/route.ts) do API, które
// zapisuje je jako nowy wiersz korekty (kto, kiedy, zdjęcie, werdykt modelu, decyzja kontrolera). Obowiązuje ostatnie
// kliknięcie: kontroler może zmienić zdanie, klikając inny przycisk.
import { useState } from "react";

import { godzina, liczba, procent } from "@/lib/format";
import {
  KRYTYCZNE,
  WADY_Z_INSTRUKCJI,
  kluczPlytki,
  nastepnaBezDecyzji,
  nazwa,
  opisDecyzji,
  pewnosc,
  szansaDobrej,
  zgodnaZModelem,
} from "@/lib/jakosc";
import type { DecyzjaKontrolera, Plytka, ZapisanaKorekta } from "@/lib/typy";

import { KLUCZ_KONTROLERA, WyborKontrolera } from "./WyborKontrolera";

type Wlasciwosci = { plytki: Plytka[]; kontrolerzy: string[]; poczatek: number };

export function EkranKontrolera({ plytki, kontrolerzy, poczatek }: Wlasciwosci) {
  const [lista, ustawListe] = useState(plytki);
  const [biezaca, ustawBiezaca] = useState(poczatek);
  const [zMapa, ustawZMapa] = useState(true);
  const [wysylanie, ustawWysylanie] = useState(false);
  const [blad, ustawBlad] = useState<string | null>(null);
  const [zapisana, ustawZapisana] = useState<ZapisanaKorekta | null>(null);

  const p = lista[biezaca];
  const decyzja = p.decyzja?.decyzja ?? null;
  const sprawdzone = lista.filter((x) => x.decyzja).length;
  const nastepna = nastepnaBezDecyzji(lista, biezaca);
  const pokazMape = zMapa && p.ma_mape;
  const rodzaj = pokazMape ? "gradcam" : "zdjecie";

  function wybierz(i: number) {
    ustawBiezaca(i);
    ustawZapisana(null);
    ustawBlad(null);
    ustawZMapa(true);
    window.history.replaceState(null, "", `?plytka=${encodeURIComponent(kluczPlytki(lista[i]))}`);
  }

  async function kliknij(d: DecyzjaKontrolera) {
    const kontroler = window.localStorage.getItem(KLUCZ_KONTROLERA);
    if (!kontroler) {
      ustawBlad("Najpierw wybierz swój numer kontrolera u góry strony.");
      return;
    }
    ustawBlad(null);
    ustawWysylanie(true);
    try {
      const odpowiedz = await fetch("/kontroler/korekta", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ stacja: p.stacja, id: p.id, kontroler, decyzja: d }),
      });
      const tresc = (await odpowiedz.json().catch(() => null)) as (ZapisanaKorekta & { detail?: unknown }) | null;
      if (!odpowiedz.ok || !tresc) {
        ustawBlad(
          typeof tresc?.detail === "string" ? tresc.detail : `Nie zapisano (błąd ${odpowiedz.status}). Kliknij jeszcze raz.`,
        );
        return;
      }
      ustawZapisana(tresc);
      ustawListe((stara) =>
        stara.map((x, i) =>
          i === biezaca
            ? {
                ...x,
                decyzja: { decyzja: tresc.obowiazujaca, kontroler: tresc.kontroler, kiedy: tresc.kiedy, klikniecia: tresc.klikniecia },
              }
            : x,
        ),
      );
    } catch {
      ustawBlad("Nie zapisano: panel nie połączył się z serwerem. Kliknij jeszcze raz.");
    } finally {
      ustawWysylanie(false);
    }
  }

  const przycisk = (d: DecyzjaKontrolera, tekst: string, klasa: string) => (
    <button
      key={d}
      type="button"
      className={`${klasa}${decyzja === d ? " wybrany" : ""}`}
      aria-pressed={decyzja === d}
      onClick={() => kliknij(d)}
      disabled={wysylanie}
    >
      {tekst}
    </button>
  );

  return (
    <div className="ekran-kontrolera">
      <section className="plytka-duza" aria-label="Zdjęcie płytki">
        <figure>
          <img
            key={`${kluczPlytki(p)}-${rodzaj}`}
            src={`/kontroler/zdjecie/${p.stacja}/${p.id}/${rodzaj}`}
            alt={
              pokazMape
                ? `Płytka ${p.id_zdjecia ?? ""} z mapą uwagi modelu dla wady: ${nazwa(p.klasa_gradcam ?? p.klasa)}`
                : `Płytka ${p.id_zdjecia ?? ""}, samo zdjęcie`
            }
          />
          <figcaption>
            {pokazMape
              ? `Mapa uwagi: im bardziej czerwone miejsce, tym mocniej model patrzył tam, szukając wady „${nazwa(p.klasa_gradcam ?? p.klasa)}”. Niebieskie miejsca nie miały wpływu.`
              : p.ma_mape
                ? "Samo zdjęcie, bez mapy uwagi."
                : "Mapa uwagi dla tej płytki nie dotarła jeszcze ze stacji; widać samo zdjęcie."}
          </figcaption>
        </figure>
        {p.ma_mape ? (
          <div className="przelacznik" role="group" aria-label="Co pokazać">
            <button type="button" aria-pressed={zMapa} onClick={() => ustawZMapa(true)}>
              Zdjęcie z mapą uwagi
            </button>
            <button type="button" aria-pressed={!zMapa} onClick={() => ustawZMapa(false)}>
              Samo zdjęcie
            </button>
          </div>
        ) : null}
      </section>

      <section className="werdykt" aria-label="Werdykt i decyzja">
        <p className="przypis">
          Płytka {liczba(biezaca + 1)} z {liczba(lista.length)} · godz. {godzina(p.czas_przyjecia)}
          {p.linia ? ` · linia ${p.linia}` : ""}
          {p.id_zdjecia ? ` · zdjęcie ${p.id_zdjecia}` : ""}
          {p.id_partii ? ` · partia ${p.id_partii}` : ""}
        </p>
        <h2>
          Model widzi: <strong>{nazwa(p.klasa)}</strong>
          {KRYTYCZNE.has(p.klasa) ? <span className="znacznik-krytyczna">wada krytyczna</span> : null}
          {p.klasa === "naklucie_szkliwa" ? <span className="znacznik-nowa">nowa wada, nie ma jej w instrukcji</span> : null}
        </h2>
        <p className="pewnosc">
          Pewność modelu: <strong>{pewnosc(p.pewnosc)}</strong>
          <span className="pasek-pewnosci" aria-hidden="true">
            <span style={{ width: `${Math.round(100 * p.pewnosc)}%` }} />
          </span>
        </p>
        <p className="przypis">
          Że to dobra płytka, model daje {szansaDobrej(p.p_ok)}. Do kontrolera trafia każda płytka, której model daje
          mniej niż {procent(100 * p.prog_p_ok, 1)}.
        </p>

        <WyborKontrolera kontrolerzy={kontrolerzy} />

        <div className="przyciski-kontrolera">
          {przycisk("ok", "To nie wada", "przycisk-nie-wada")}
          <fieldset>
            <legend>To jest wada:</legend>
            {WADY_Z_INSTRUKCJI.map((w) =>
              przycisk(w, `${nazwa(w)}${KRYTYCZNE.has(w) ? " (krytyczna)" : ""}`, "przycisk-wada"),
            )}
          </fieldset>
          {przycisk("inna_wada", "Inna wada (nie ma jej w instrukcji)", "przycisk-inna")}
        </div>

        {decyzja && p.decyzja ? (
          <p role="status" className="zapisana">
            Zapisano: <strong>{opisDecyzji(decyzja)}</strong> ({p.decyzja.kontroler}, godz. {godzina(p.decyzja.kiedy)}).{" "}
            {zgodnaZModelem(p.klasa, decyzja)
              ? "Zgadzasz się z modelem."
              : `Model wskazał: ${nazwa(p.klasa)}, więc to korekta.`}{" "}
            Możesz zmienić zdanie: liczy się ostatnie kliknięcie.
            {zapisana && zapisana.klikniecia > 1 ? ` Ta płytka ma ${liczba(zapisana.klikniecia)} kliknięć.` : ""}
          </p>
        ) : null}
        {blad ? (
          <p role="alert" className="blad-decyzji">
            {blad}
          </p>
        ) : null}

        <p className="postep">
          Decyzję ma {liczba(sprawdzone)} z {liczba(lista.length)} płytek.{" "}
          {nastepna !== null ? (
            <button type="button" className="przycisk-dalej" onClick={() => wybierz(nastepna)}>
              Następna płytka bez decyzji →
            </button>
          ) : (
            <strong>Wszystkie płytki z tego dnia mają decyzję.</strong>
          )}
        </p>
      </section>

      <nav className="lista-plytek" aria-label="Płytki z tego dnia">
        <ol>
          {lista.map((x, i) => (
            <li key={kluczPlytki(x)}>
              <button type="button" aria-current={i === biezaca ? "true" : undefined} onClick={() => wybierz(i)}>
                <span>
                  {liczba(i + 1)}. godz. {godzina(x.czas_przyjecia)} · model: {nazwa(x.klasa)}
                </span>
                <span className={x.decyzja ? "ma-decyzje" : "bez-decyzji"}>
                  kontroler: {x.decyzja ? opisDecyzji(x.decyzja.decyzja) : "czeka"}
                </span>
              </button>
            </li>
          ))}
        </ol>
      </nav>
    </div>
  );
}
