import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Panel · Glazurex",
  description:
    "Karty segmentów, kolejka analityków ryzyka, ekran kontrolera sortowni, raport jakości, ekran przy doku i spory z przewoźnikami",
};

export default function Uklad({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pl">
      <body>
        <div className="pasek">
          <span className="marka">Glazurex</span>
          <nav aria-label="Ekrany panelu" className="nawigacja">
            <a href="/segmenty">Karty segmentów (marketing)</a>
            <a href="/kolejka">Kolejka analityka (ryzyko)</a>
            <a href="/kontroler">Płytki do kontrolera (sortownia)</a>
            <a href="/jakosc">Raport jakości</a>
            <a href="/dok">Ekran przy doku</a>
            <a href="/spory">Spory z przewoźnikami</a>
          </nav>
        </div>
        {children}
      </body>
    </html>
  );
}
