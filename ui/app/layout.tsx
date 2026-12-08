import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Panel marketingu · Glazurex",
  description: "Karty segmentów Glazurex Club dla marketingu",
};

export default function Uklad({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pl">
      <body>
        <div className="pasek">
          <span className="marka">Glazurex</span> <span className="przypis">Panel marketingu</span>
        </div>
        {children}
      </body>
    </html>
  );
}
