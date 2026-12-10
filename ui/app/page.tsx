import { redirect } from "next/navigation";

// Strona startowa panelu to karty segmentów; pozostałe ekrany są w pasku nawigacji (app/layout.tsx).
export default function Start() {
  redirect("/segmenty");
}
