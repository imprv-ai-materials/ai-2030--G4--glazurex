-- Polecenia Club jako para kont grafu (tabela tymczasowa gr_polecenia).
--
-- Polecenie to operacja punktowa `typ = 'polecenie'`, czyli zdarzenie ryzyka; polecający to konto grafu tego zdarzenia
-- (gr_zdarzenia), a polecany (`id_polecanego`, członek Club) to jego konto e-sklepu, jeśli istniało w dniu polecenia,
-- a inaczej sam członek. Polecenie nie łączy kont w grafie; cecha liczy tylko polecenia, których obie strony leżą
-- w tym samym komponencie.
SELECT g.czas,
       g.poz,
       g.konto AS polecajacy,
       CASE WHEN kc.zalozenie <= g.czas::DATE THEN kc.id_konta ELSE o.id_polecanego END AS polecany
FROM gr_zdarzenia g
JOIN club_punkty_operacje o
  ON g.typ_zdarzenia = 'punkty'
 AND o.id_operacji = g.id_zrodla
 AND o.typ = 'polecenie'
LEFT JOIN gr_konto_czlonka kc
       ON kc.id_czlonka = o.id_polecanego
