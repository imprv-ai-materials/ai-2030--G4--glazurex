import { describe, expect, it } from "vitest";

import { data, dataCzas, dniTemu, liczba, procent, przedzial, zeZnakiem, zl } from "@/lib/format";

// Intl używa twardej spacji jako separatora tysięcy; w asercjach zamieniamy ją na zwykłą.
const s = (tekst: string) => tekst.replace(/[  ]/g, " ");

describe("format po polsku", () => {
  it("liczby, złote i procenty", () => {
    expect(s(liczba(50586))).toBe("50 586");
    expect(s(zl(249.29))).toBe("249 zł");
    expect(s(zl(7.5, 2))).toBe("7,50 zł");
    expect(procent(71.56)).toBe("71,6%");
    expect(liczba(null)).toBe("—");
    expect(zl(undefined)).toBe("—");
  });

  it("różnice ze znakiem i przedział 95%", () => {
    expect(s(zeZnakiem(4.5, 2, "zł"))).toBe("+4,50 zł");
    expect(s(zeZnakiem(-1.234, 1, "pkt proc."))).toBe("−1,2 pkt proc.");
    expect(s(zeZnakiem(0.001, 2, "zł"))).toBe("0,00 zł");
    expect(s(przedzial({ wartosc: 4.5, ci95: [-1.372, 7.628] }, 2, "zł"))).toBe("od −1,37 do 7,63 zł");
  });

  it("daty z API bez przesunięcia strefy", () => {
    expect(data("2026-09-30")).toBe("30 września 2026");
    expect(dataCzas("2026-12-08T10:41:25")).toContain("10:41");
    expect(dniTemu(1)).toBe("1 dzień temu");
    expect(dniTemu(106)).toBe("106 dni temu");
  });
});
