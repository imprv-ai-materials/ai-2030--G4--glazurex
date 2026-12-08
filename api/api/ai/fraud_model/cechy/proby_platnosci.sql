-- Próby autoryzacji z `platnosci` (od 2024-01-01, czas lokalny) z urządzeniem, kontem e-sklepu i chwilą zamówienia,
-- za które płacono (tabela tymczasowa cz_proby_platnosci).
--
-- Próba poprzedza zapisanie swojego zamówienia (najdłużej o niecałą godzinę, docs/c2_dane.md, tabela 8), a urządzenie
-- i konto znamy tylko z zamówienia. Dlatego predkosc.sql bierze próby za zamówienia złożone przed zdarzeniem i próby za
-- samo zamówienie zdarzenia, a pomija próby za zamówienia złożone później, nawet jeśli sama próba była wcześniej.
-- Kod odmowy 59 to blokada reguł zapisana przez bramkę (decyzja o zamówieniu, a nie odpowiedź banku); takie próby są
-- tu, bo karta, którą podał klient, jest daną klienta, ale predkosc.sql nie liczy ich jako odmów.
SELECT p.id_platnosci,
       p.data_czas AS czas,
       p.id_zamowienia,
       p.id_karty,
       p.wynik,
       p.kod_odmowy,
       z.id_urzadzenia,
       z.konto,
       z.czas_lokalny AS czas_zamowienia
FROM platnosci p
JOIN cz_zdarzenia z
  ON z.typ_zdarzenia = 'zamowienie'
 AND z.id_zrodla = p.id_zamowienia
