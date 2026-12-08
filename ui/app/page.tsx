import { redirect } from "next/navigation";

// Na razie panel ma jeden ekran: karty segmentów.
export default function Start() {
  redirect("/segmenty");
}
