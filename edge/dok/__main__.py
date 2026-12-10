"""`python -m edge.dok`: serwis modułu przy doku na porcie `GLAZUREX_DOK_PORT` (domyślnie 8105), jeden proces."""

import uvicorn

from edge.dok.ustawienia import Ustawienia


def main() -> None:
    ustawienia = Ustawienia.ze_srodowiska()
    uvicorn.run(
        "edge.dok.aplikacja:utworz_aplikacje",
        factory=True,
        host="0.0.0.0",
        port=ustawienia.port,
        workers=1,
        access_log=False,
    )


if __name__ == "__main__":
    main()
