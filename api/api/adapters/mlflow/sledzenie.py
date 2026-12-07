"""Połączenie z MLflow: serwer z `poetry run pypyr start_mlflow`, dane w dev/mlflow/ (poza gitem).

Domyślnie zapisujemy przez serwer (`ADRES_SERWERA`). Serwer pośredniczy w zapisie artefaktów, więc działa to tak samo
na hoście i w devcontainerze. Inny adres podajesz w zmiennej `MLFLOW_TRACKING_URI` albo argumentem `adres`. Przy adresie
bez serwera, np. `sqlite:///...` w testach, artefakty trafiają do podanego katalogu, a nie do ./mlruns.
Zanim zaimportujemy bibliotekę, wyłączamy telemetrię i ustawiamy domyślny adres na serwer projektu. Bez tego klient
MLflow utworzony przed `eksperyment()` (np. `mlflow.MlflowClient()`) założyłby plik ./mlflow.db w bieżącym katalogu,
bo to domyślny adres MLflow 3.
"""

import os
import urllib.error
import urllib.request
from pathlib import Path

# Host i port jak w [tool.pypyr.vars] w pyproject.toml (mlflow_host, mlflow_port).
ADRES_SERWERA = "http://127.0.0.1:8102"

os.environ.setdefault("MLFLOW_DISABLE_TELEMETRY", "true")
os.environ.setdefault("MLFLOW_TRACKING_URI", ADRES_SERWERA)

import mlflow  # noqa: E402  (najpierw ustawienia środowiska)

from api.adapters.db.polaczenie import KATALOG_GLOWNY  # noqa: E402

KATALOG_MLFLOW = KATALOG_GLOWNY / "dev" / "mlflow"


def adres_sledzenia() -> str:
    return os.environ.get("MLFLOW_TRACKING_URI", ADRES_SERWERA)


def eksperyment(nazwa: str, adres: str | None = None, katalog_artefaktow: Path | None = None) -> str:
    """Ustawia adres MLflow i zwraca id eksperymentu `nazwa`, tworząc go, gdy go jeszcze nie ma."""
    adres = adres or adres_sledzenia()
    if adres.startswith("http"):
        sprawdz_serwer(adres)
    mlflow.set_tracking_uri(adres)
    istniejacy = mlflow.get_experiment_by_name(nazwa)
    if istniejacy is not None:
        return istniejacy.experiment_id
    if adres.startswith("http"):
        return mlflow.create_experiment(nazwa)
    katalog = (katalog_artefaktow or KATALOG_MLFLOW / "artifacts") / nazwa
    katalog.mkdir(parents=True, exist_ok=True)
    return mlflow.create_experiment(nazwa, artifact_location=katalog.resolve().as_uri())


def sprawdz_serwer(adres: str) -> None:
    try:
        with urllib.request.urlopen(f"{adres.rstrip('/')}/health", timeout=3) as odpowiedz:
            if odpowiedz.status == 200:
                return
    except (urllib.error.URLError, OSError):
        pass
    raise ConnectionError(
        f"Serwer MLflow nie odpowiada pod {adres}. Uruchom go z katalogu głównego: poetry run pypyr start_mlflow"
    )
