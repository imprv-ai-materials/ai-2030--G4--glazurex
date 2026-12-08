"""Redpanda przez API Kafki (biblioteka confluent-kafka): temat, producent i konsument wiadomości JSON.

Adres brokera bierzemy z `GLAZUREX_KAFKA` (domyślnie localhost:19092, port z `dev/strumien/compose.yaml`). Wiadomość to
słownik zapisany jako JSON w UTF-8.
"""

import json
import os
import time
from collections.abc import Iterator

from confluent_kafka import Consumer, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic

ADRES = os.environ.get("GLAZUREX_KAFKA", "localhost:19092")


def admin(adres: str = ADRES) -> AdminClient:
    return AdminClient({"bootstrap.servers": adres})


def sprawdz(adres: str = ADRES, limit_s: float = 10) -> None:
    """Rzuca błąd, gdy broker nie odpowiada (np. nie uruchomiono `pypyr start_strumien`)."""
    try:
        admin(adres).list_topics(timeout=limit_s)
    except KafkaException as blad:
        raise RuntimeError(f"Redpanda pod {adres} nie odpowiada: uruchom `poetry run pypyr start_strumien`.") from blad


def utworz_temat_od_nowa(temat: str, partycje: int = 1, adres: str = ADRES, limit_s: float = 30) -> None:
    """Usuwa temat (jeśli jest) i zakłada go od nowa, pusty."""
    a = admin(adres)
    if temat in a.list_topics(timeout=limit_s).topics:
        for f in a.delete_topics([temat], operation_timeout=limit_s).values():
            f.result()
        koniec = time.monotonic() + limit_s
        while temat in a.list_topics(timeout=limit_s).topics:
            if time.monotonic() > koniec:
                raise TimeoutError(f"Temat {temat} nie zniknął po usunięciu.")
            time.sleep(0.2)
    for f in a.create_topics([NewTopic(temat, num_partitions=partycje, replication_factor=1)]).values():
        f.result()


def producent(adres: str = ADRES) -> Producer:
    # Kolejność wiadomości w partycji musi się zgadzać z kolejnością wysyłania: idempotencja to gwarantuje.
    return Producer(
        {
            "bootstrap.servers": adres,
            "enable.idempotence": True,
            "linger.ms": 20,
            "compression.type": "lz4",
            "queue.buffering.max.messages": 500_000,
        }
    )


def wyslij(p: Producer, temat: str, wiadomosc: dict) -> None:
    """Wysyła wiadomość JSON; gdy bufor producenta jest pełny, czeka na doręczenie części wiadomości."""
    dane = json.dumps(wiadomosc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    while True:
        try:
            p.produce(temat, value=dane)
            break
        except BufferError:
            p.poll(0.05)
    p.poll(0)


def konsument(grupa: str, adres: str = ADRES) -> Consumer:
    return Consumer(
        {
            "bootstrap.servers": adres,
            "group.id": grupa,
            "auto.offset.reset": "earliest",
            "enable.auto.commit": True,
        }
    )


def czytaj(c: Consumer, temat: str, limit_ciszy_s: float | None = None, paczka: int = 1000) -> Iterator[dict]:
    """Wiadomości JSON z tematu po kolei; kończy się po `limit_ciszy_s` sekundach bez wiadomości (None: nigdy)."""
    c.subscribe([temat])
    ostatnia = time.monotonic()
    try:
        while True:
            wiadomosci = c.consume(num_messages=paczka, timeout=0.5)
            if not wiadomosci:
                if limit_ciszy_s is not None and time.monotonic() - ostatnia > limit_ciszy_s:
                    return
                continue
            ostatnia = time.monotonic()
            for w in wiadomosci:
                if w.error():
                    raise KafkaException(w.error())
                yield json.loads(w.value())
    finally:
        c.close()
