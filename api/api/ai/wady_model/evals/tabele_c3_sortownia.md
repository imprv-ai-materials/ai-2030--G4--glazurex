# Tabele C3: stacja na sortowni (generuje api/api/ai/wady_model/evals/c3_sortownia.py)

### 1. Czas od wysłania zdjęcia do odpowiedzi (jedno zdjęcie naraz, po 20 rozgrzewkach)

| Przebieg | Obciążenie komputera przed / po (1 min) | Zdjęcia | Liczba | Klient: mediana | Klient: p99 | Klient: maks. | Serwer: mediana | Serwer: p99 |
|---|---|---|---|---|---|---|---|---|
| lokalnie 1 | 9,6 / 9,6 | wszystkie | 577 | 12,9 ms | 33,6 ms | 57,7 ms | – | – |
| lokalnie 1 | 9,6 / 9,6 | przepuszczone | 485 | 12,4 ms | 32,6 ms | 57,7 ms | 11,2 ms | 30,8 ms |
| lokalnie 1 | 9,6 / 9,6 | do kontrolera | 92 | 16,5 ms | 47,7 ms | 53,1 ms | 15,0 ms | 45,9 ms |
| lokalnie 2 | 9,6 / 10,7 | wszystkie | 577 | 13,0 ms | 31,2 ms | 57,5 ms | – | – |
| lokalnie 2 | 9,6 / 10,7 | przepuszczone | 485 | 12,7 ms | 29,4 ms | 57,5 ms | 11,3 ms | 24,7 ms |
| lokalnie 2 | 9,6 / 10,7 | do kontrolera | 92 | 17,0 ms | 33,6 ms | 34,8 ms | 15,2 ms | 30,5 ms |
| lokalnie 3 | 12,8 / 12,9 | wszystkie | 577 | 13,0 ms | 31,7 ms | 39,6 ms | – | – |
| lokalnie 3 | 12,8 / 12,9 | przepuszczone | 485 | 12,7 ms | 26,2 ms | 34,9 ms | 11,5 ms | 23,2 ms |
| lokalnie 3 | 12,8 / 12,9 | do kontrolera | 92 | 17,1 ms | 33,5 ms | 39,6 ms | 15,6 ms | 31,2 ms |
| docker 1 | 12,9 / 11,8 | wszystkie | 577 | 21,3 ms | 88,4 ms | 117,1 ms | – | – |
| docker 1 | 12,9 / 11,8 | przepuszczone | 485 | 20,2 ms | 83,4 ms | 117,1 ms | 17,6 ms | 70,5 ms |
| docker 1 | 12,9 / 11,8 | do kontrolera | 92 | 28,9 ms | 91,0 ms | 113,7 ms | 25,2 ms | 85,3 ms |
| docker 2 | 12,7 / 11,7 | wszystkie | 577 | 16,2 ms | 43,6 ms | 59,6 ms | – | – |
| docker 2 | 12,7 / 11,7 | przepuszczone | 485 | 15,6 ms | 41,4 ms | 48,8 ms | 13,5 ms | 36,4 ms |
| docker 2 | 12,7 / 11,7 | do kontrolera | 92 | 23,4 ms | 45,0 ms | 59,6 ms | 20,5 ms | 41,4 ms |
| docker 3 | 11,7 / 10,4 | wszystkie | 577 | 17,2 ms | 54,2 ms | 68,1 ms | – | – |
| docker 3 | 11,7 / 10,4 | przepuszczone | 485 | 16,3 ms | 48,8 ms | 68,1 ms | 14,0 ms | 44,1 ms |
| docker 3 | 11,7 / 10,4 | do kontrolera | 92 | 24,3 ms | 61,6 ms | 62,7 ms | 21,1 ms | 54,1 ms |

### 2. Zgodność decyzji z oceną offline (S2) i rozmiar odpowiedzi z Grad-CAM

| Przebieg | Zdjęcia | Porównane (dalej od progu niż 0,0001) | Niezgodne | Do kontrolera | Największa różnica P(ok) | Odpowiedź z Grad-CAM: mediana |
|---|---|---|---|---|---|---|
| lokalnie 1 | 577 | 577 | 0 | 92 | 0,000010 | 186 kB |
| lokalnie 2 | 577 | 577 | 0 | 92 | 0,000010 | 186 kB |
| lokalnie 3 | 577 | 577 | 0 | 92 | 0,000010 | 186 kB |
| docker 1 | 577 | 577 | 0 | 92 | 0,000011 | 129 kB |
| docker 2 | 577 | 577 | 0 | 92 | 0,000011 | 129 kB |
| docker 3 | 577 | 577 | 0 | 92 | 0,000011 | 129 kB |

### 3. Grad-CAM z ONNX wobec pytorch-grad-cam (S3)

| Zdjęcia | Korelacja: najmniejsza | Korelacja: mediana | Różnica: największa | Różnica: mediana największych | Klasy zdjęć |
|---|---|---|---|---|---|
| 30 | 1,0000 | 1,0000 | 0,0127 | 0,0056 | odchylka_odcienia 8, odprysk 7, pekniecie 5, plama_szkliwa 3, wypaczenie 7 |

### 4. Synchronizacja stacji z serwerem i Label Studio (S5)

| Miara | Wartość |
|---|---|
| stacja przed synchronizacją: wyniki / do kontrolera / oczekujące | 2388 / 376 / 2388 |
| pierwszy przebieg: pobrane / nowe / zdjęcia / potwierdzone | 2388 / 2388 / 376 / 2388 |
| serwer: wyniki / do kontrolera / zdjęcia | 2388 / 376 / 376 |
| zadania Label Studio (pierwszy przebieg / w projekcie) | 376 / 376 |
| stacja po synchronizacji: oczekujące | 0 |
| drugi przebieg: pobrane / nowe zadania | 0 / 0 |
| stacja nieosiągalna | brak_polaczenia |
| sprzątanie | projekt Label Studio usunięty |

### 5. Sprawdziany

| # | Hipoteza | Sprawdzian | Próg obalenia | Wynik | Werdykt |
|---|---|---|---|---|---|
| S1 | Od przyjęcia zdjęcia do odpowiedzi mija najwyżej 300 ms | p99 czasu klienta, osobno przepuszczone i do kontrolera, w każdym z 6 przebiegów (lokalnie i w Dockerze) | p99 > 300 ms w którejkolwiek grupie któregokolwiek przebiegu | najgorsze p99: 91,0 ms (docker 1, do_kontrolera); najlepsze: 26,2 ms | nie obalił |
| S2 | Serwis decyduje tak samo jak ocena offline (v3_al w PyTorch, ten sam próg) | zdjęcia, których P(ok) offline leży dalej od progu niż 0,0001, każdy przebieg | choć jedna niezgodność | 0 niezgodnych z 3462 porównań w 6 przebiegach | nie obalił |
| S3 | Grad-CAM z ONNX bez gradientów = Grad-CAM pytorch-grad-cam (bn2, v3_al) | 30 zdjęć z wadą z walidacji, ta sama klasa | korelacja < 0,99 albo różnica > 0,05 | najmniejsza korelacja 1,0000; największa różnica 0,0127 | nie obalił |
| S4 | Stacja działa bez sieci | kontener z --network none, 3 uruchomienia: stan healthy, odpowiedzi na /inspect, próba połączenia z 1.1.1.1:443 z wnętrza | brak stanu healthy, błąd żądania albo udane połączenie z internetem | healthy: 3 z 3; odpowiedzi 200: 1731; brak połączenia z 1.1.1.1:443 (Network is unreachable) | nie obalił |
| S5 | Synchronizacja jest pełna i powtarzalna | stacja lokalna po pomiarze → serwer (baza tymczasowa) → Label Studio (dev) | którykolwiek warunek niespełniony | serwer_ma_wszystkie_wyniki: tak; stacja_bez_oczekujacych: tak; zdjecie_kazdej_do_kontrolera: tak; zadanie_ls_kazdej_do_kontrolera: tak; label_studio_serwuje_to_samo_zdjecie: tak; drugi_przebieg_nic_nie_dodaje: tak; nieosiagalna_stacja_to_brak_polaczenia: tak | nie obalił |

Lokalnie: Apple M4 (arm64), macOS-26.6.2-arm64-arm-64bit.

Docker: obraz arm64, archiwum `docker save` 131 MB (po gzip 130 MB); maszyna Dockera 10 procesorów, 8,3 GB, Docker Desktop; kontener --cpus 4, --network none.
