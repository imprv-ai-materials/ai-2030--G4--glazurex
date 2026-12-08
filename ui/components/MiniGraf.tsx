// Mini-graf powiązanych kont: konto zgłoszenia w środku, jego urządzenia, karty, telefony i adresy na pierwszym
// okręgu, a inne konta, które ich używały, na zewnątrz. Konto z potwierdzonym nadużyciem ma czerwony kolor i znak ×,
// a pod rysunkiem to samo jest napisane słowami (kolor nigdy nie mówi niczego sam).
import { formaLiczby } from "@/lib/format";
import type { GrafPowiazan, WezelGrafu } from "@/lib/typy";

const SZEROKOSC = 240;
const WYSOKOSC = 170;
const SRODEK = { x: SZEROKOSC / 2, y: WYSOKOSC / 2 };
const PROMIEN_OBIEKTOW = 46;
const PROMIEN_KONT = 76;

export const NAZWY_OBIEKTOW: Record<string, string> = {
  urzadzenie: "urządzenie",
  karta: "karta",
  telefon: "telefon",
  adres: "adres",
  paczkomat: "paczkomat",
};

type Punkt = { x: number; y: number };

export function rozmiesc(graf: GrafPowiazan): Map<string, Punkt> {
  const pozycje = new Map<string, Punkt>();
  const konto = graf.wezly.find((w) => w.zdarzenie);
  if (!konto) return pozycje;
  pozycje.set(konto.id, SRODEK);
  const obiekty = graf.wezly.filter((w) => w.rodzaj !== "konto");
  obiekty.forEach((o, i) => {
    const kat = (2 * Math.PI * i) / Math.max(obiekty.length, 1) - Math.PI / 2;
    pozycje.set(o.id, { x: SRODEK.x + PROMIEN_OBIEKTOW * Math.cos(kat), y: SRODEK.y + PROMIEN_OBIEKTOW * Math.sin(kat) });
  });
  // inne konto stoi na zewnątrz pierwszego obiektu, przez który jest powiązane
  const naObiekcie = new Map<string, number>();
  for (const [a, b] of graf.krawedzie) {
    const [innaStrona, obiekt] = pozycje.has(b) && !pozycje.has(a) ? [a, b] : [b, a];
    if (pozycje.has(innaStrona) || !pozycje.has(obiekt) || obiekt === konto.id) continue;
    const ktore = naObiekcie.get(obiekt) ?? 0;
    naObiekcie.set(obiekt, ktore + 1);
    const p = pozycje.get(obiekt)!;
    const kat = Math.atan2(p.y - SRODEK.y, p.x - SRODEK.x) + (ktore - 1) * 0.35;
    pozycje.set(innaStrona, { x: SRODEK.x + PROMIEN_KONT * Math.cos(kat), y: SRODEK.y + PROMIEN_KONT * Math.sin(kat) });
  }
  return pozycje;
}

export function opisGrafu(graf: GrafPowiazan): string {
  const obiekty = graf.wezly.filter((w) => w.rodzaj !== "konto");
  const inne = graf.wezly.filter((w) => w.rodzaj === "konto" && !w.zdarzenie);
  const zEtykieta = graf.wezly.filter((w) => w.rodzaj === "konto" && w.etykieta);
  if (obiekty.length === 0) return "Konto bez powiązań w ostatnich 30 dniach.";
  const rodzaje = [...new Set(obiekty.map((o) => NAZWY_OBIEKTOW[o.rodzaj] ?? o.rodzaj))].join(", ");
  const n = inne.length;
  const czesci = [
    `Konto używało w 30 dniach: ${rodzaje}.`,
    n === 0
      ? "Żadne inne konto ich nie używało."
      : `Tych samych ${formaLiczby(n, "używa", "używają", "używa")} ${n} ${formaLiczby(n, "inne konto", "inne konta", "innych kont")}.`,
  ];
  if (zEtykieta.length > 0) {
    const k = zEtykieta.length;
    czesci.push(`× ${k} ${formaLiczby(k, "konto", "konta", "kont")} z nadużyciem potwierdzonym przed dniem zgłoszenia.`);
  }
  if (graf.obciete) czesci.push("Pokazano tylko część powiązań.");
  return czesci.join(" ");
}

function Wezel({ wezel, p }: { wezel: WezelGrafu; p: Punkt }) {
  const klasa = wezel.zdarzenie ? "wezel-zgloszenie" : wezel.etykieta ? "wezel-etykieta" : "wezel-konto";
  if (wezel.rodzaj === "konto") {
    return (
      <g>
        <circle cx={p.x} cy={p.y} r={wezel.zdarzenie ? 9 : 6} className={klasa}>
          <title>{`${wezel.zdarzenie ? "konto zgłoszenia" : "inne konto"} ${wezel.id}${wezel.etykieta ? ", potwierdzone nadużycie" : ""}`}</title>
        </circle>
        {wezel.etykieta ? (
          <text x={p.x} y={p.y + 3.5} textAnchor="middle" className="znak-etykiety">
            ×
          </text>
        ) : null}
      </g>
    );
  }
  return (
    <rect x={p.x - 5} y={p.y - 5} width={10} height={10} rx={2} className="wezel-obiekt">
      <title>{NAZWY_OBIEKTOW[wezel.rodzaj] ?? wezel.rodzaj}</title>
    </rect>
  );
}

export function MiniGraf({ graf }: { graf: GrafPowiazan }) {
  const pozycje = rozmiesc(graf);
  const opis = opisGrafu(graf);
  return (
    <figure className="mini-graf">
      <svg viewBox={`0 0 ${SZEROKOSC} ${WYSOKOSC}`} role="img" aria-label={`Powiązane konta. ${opis}`}>
        {graf.krawedzie.map(([a, b]) => {
          const pa = pozycje.get(a);
          const pb = pozycje.get(b);
          return pa && pb ? <line key={`${a}-${b}`} x1={pa.x} y1={pa.y} x2={pb.x} y2={pb.y} className="krawedz" /> : null;
        })}
        {graf.wezly.map((w) => {
          const p = pozycje.get(w.id);
          return p ? <Wezel key={w.id} wezel={w} p={p} /> : null;
        })}
      </svg>
      <figcaption className="przypis">{opis}</figcaption>
    </figure>
  );
}
