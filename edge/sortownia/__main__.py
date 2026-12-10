"""`python -m edge.sortownia`: serwis stacji na porcie `GLAZUREX_SORTOWNIA_PORT` (domyślnie 8104), jeden proces."""

import uvicorn

from edge.sortownia.ustawienia import Ustawienia


def main() -> None:
    ustawienia = Ustawienia.ze_srodowiska()
    uvicorn.run(
        "edge.sortownia.aplikacja:utworz_aplikacje",
        factory=True,
        host="0.0.0.0",
        port=ustawienia.port,
        workers=1,
        access_log=False,
    )


if __name__ == "__main__":
    main()
