import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Panel · Glazurex",
  description: "Karty segmentów Glazurex Club dla marketingu i kolejka analityków ryzyka",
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
          </nav>
        </div>
        {children}
      </body>
    </html>
  );
}
