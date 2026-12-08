"""PRZECIEK - NIE WDRAŻAĆ. Cecha „sąsiedzi z etykietą” z etykiet z eksportu (tabela `przeciek_sasiedzi_eksport`).

Ten sam graf co `ai/fraud_model/graf/` (krawędzie z 30 dni przed zdarzeniem, paczkomat 7 dni), ale sąsiad liczy się
jako „z etykietą”, jeśli którekolwiek jego zdarzenie ma etykietę w `ryzyko_etykiety` w dniu eksportu, także etykietę,
która przyszła po zdarzeniu, a nawet etykietę zdarzenia późniejszego niż oceniane. W chwili decyzji tej wiedzy nie
było, więc cecha istnieje tylko po to, żeby pokazać przeciek (docs/c2_przecieki.md). Uczciwa wersja tej cechy to
`cechy_grafu.sasiedzi_z_etykieta` (`data_etykiety` < dzień zdarzenia).

    PYTHONPATH=api poetry run python -m api.ai.fraud_model.versions.v3_lgbm_przeciek_sasiedzi.cecha
"""

import dataclasses

import pandas as pd

from api.adapters.db.polaczenie import polacz
from api.ai.fraud_model.graf import zapis as graf_zapis
from api.ai.fraud_model.graf.budowa import DaneGrafu, policz_cechy

TABELA = "przeciek_sasiedzi_eksport"
ZAWSZE = -(1 << 40)


def z_etykietami_z_eksportu(d: DaneGrafu) -> DaneGrafu:
    """Te same dane grafu, ale każda etykieta z eksportu jest „znana” od zawsze (przeciek)."""
    return dataclasses.replace(d, etykieta={konto: ZAWSZE for konto in d.etykieta})


def policz(con) -> pd.DataFrame:
    cechy = policz_cechy(z_etykietami_z_eksportu(graf_zapis.wczytaj_dane(con)), co_ile_raport=200_000)
    return cechy[["id_zdarzenia", "sasiedzi_z_etykieta"]].rename(
        columns={"sasiedzi_z_etykieta": "sasiedzi_z_etykieta_eksport"}
    )


def main() -> None:
    con = polacz()
    try:
        cecha = policz(con)
    finally:
        con.close()
    con = polacz(tylko_odczyt=False)
    try:
        con.register("_przeciek", cecha)
        con.execute(f"CREATE OR REPLACE TABLE {TABELA} AS SELECT * FROM _przeciek")
        con.execute(
            f"COMMENT ON TABLE {TABELA} IS 'PRZECIEK - NIE WDRAŻAĆ: sąsiedzi z etykietą z eksportu (także etykiety "
            "z przyszłości). Tylko do docs/c2_przecieki.md; kod: versions/v3_lgbm_przeciek_sasiedzi/cecha.py.'"
        )
        print(f"{TABELA}: {con.execute(f'SELECT count(*) FROM {TABELA}').fetchone()[0]} zdarzeń")
    finally:
        con.close()


if __name__ == "__main__":
    main()
