import pandas as pd
import pytest

from api.ai.segmentacja.base import ModelSegmentacji
from api.ai.segmentacja.evals.ocena import ocen
from api.ai.segmentacja.versions.v1_rfm_surowe import Model


@pytest.fixture
def cechy() -> pd.DataFrame:
    """Pięć wyraźnie oddzielonych grup po 6 członków; piąta to karty salonowe z ogromnym F i M."""
    wiersze = []
    for grupa, (r, f, m) in enumerate(
        [(10, 2, 100.0), (400, 3, 5_000.0), (50, 20, 20_000.0), (700, 1, 60_000.0), (0, 1500, 500_000.0)]
    ):
        for i in range(6):
            wiersze.append((f"C{grupa}{i}", r + i, f + i % 2, m + 10 * i, "salonowa" if grupa == 4 else "standard"))
    return pd.DataFrame(wiersze, columns=["id_czlonka", "r_dni", "f_transakcje", "m_netto_pln", "typ_karty"]).set_index(
        "id_czlonka"
    )


def test_wersja_spelnia_kontrakt_segmentacji():
    assert issubclass(Model, ModelSegmentacji)
    assert Model.KOLUMNY == ("r_dni", "f_transakcje", "m_netto_pln")


def test_przypisuje_kazdemu_czlonkowi_jeden_z_pieciu_segmentow(cechy):
    segment = Model().dopasuj(cechy).przypisz(cechy)

    assert segment.name == "segment"
    assert segment.index.equals(cechy.index)
    assert segment.nunique() == 5


def test_centroidy_sa_w_surowych_jednostkach_bez_skalowania(cechy):
    model = Model().dopasuj(cechy)
    segment = model.przypisz(cechy)

    srednie = cechy.assign(segment=segment).groupby("segment")[list(Model.KOLUMNY)].mean()
    pd.testing.assert_frame_equal(model.centroidy, srednie, check_names=False, check_index_type=False)


def test_przypisz_przed_dopasowaniem_jest_bledem(cechy):
    with pytest.raises(RuntimeError, match="nie jest dopasowany"):
        Model().przypisz(cechy)


def test_ocena_liczy_liczebnosci_srednie_i_sprawdziany(cechy):
    wynik = ocen(cechy, Model)

    assert wynik["czlonkowie"] == 30
    assert sum(k["czlonkowie"] for k in wynik["klastry"]) == 30
    assert -1.0 <= wynik["silhouette"] <= 1.0
    assert set(wynik["sprawdziany"]) == {
        "6_lepszy_niz_losowy",
        "7_nie_tylko_m",
        "8_stabilnosc",
        "9_wielkosc_klastrow",
        "10_silhouette_inne_probki",
    }
    assert sum(k["karty_salonowe"] for k in wynik["klastry"]) == 6
