import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import adjusted_rand_score

from api.ai.segmentacja.base import SEGMENT_POZA, ModelSegmentacji
from api.ai.segmentacja.cechy import CECHY_GRUPOWANIA
from api.ai.segmentacja.evals.ocena_v2_hdbscan import liczebnosci, prosta_regula, wybierz
from api.ai.segmentacja.versions import v2_hdbscan, v2_kmeans

MCS = 40


@pytest.fixture(scope="module")
def cechy() -> pd.DataFrame:
    """300 członków w trzech wyraźnych grupach na 12 cechach i dwa konta techniczne."""
    rng = np.random.default_rng(0)
    srodki = rng.normal(0, 6, size=(3, len(CECHY_GRUPOWANIA)))
    wiersze = np.vstack([srodek + rng.normal(0, 0.5, size=(100, len(CECHY_GRUPOWANIA))) for srodek in srodki])
    wiersze = np.vstack([wiersze, np.full((2, len(CECHY_GRUPOWANIA)), 50.0)])
    tabela = pd.DataFrame(wiersze, columns=list(CECHY_GRUPOWANIA))
    tabela.index = pd.Index([f"C{i:03d}" for i in range(len(tabela))], name="id_czlonka")
    tabela["grupa"] = [i // 100 for i in range(300)] + [-1, -1]
    tabela["konto_techniczne"] = tabela["grupa"] == -1
    return tabela


@pytest.fixture(scope="module")
def model(cechy) -> v2_hdbscan.Model:
    return v2_hdbscan.Model(ziarno=0, min_cluster_size=MCS).dopasuj(cechy)


def test_obie_wersje_spelniaja_kontrakt_i_uzywaja_12_cech():
    for wersja in (v2_kmeans, v2_hdbscan):
        assert issubclass(wersja.Model, ModelSegmentacji)
        assert wersja.Model.KOLUMNY == CECHY_GRUPOWANIA


def test_kmeans_odklada_konta_techniczne_i_daje_pieciu_segmentom_numery(cechy):
    segment = v2_kmeans.Model().dopasuj(cechy).przypisz(cechy)

    assert (segment[cechy["konto_techniczne"]] == SEGMENT_POZA).all()
    assert sorted(segment[~cechy["konto_techniczne"]].unique()) == [0, 1, 2, 3, 4]


def test_kmeans_bez_kolumny_kont_technicznych_segmentuje_wszystkich(cechy):
    klienci = cechy[~cechy["konto_techniczne"]].drop(columns="konto_techniczne")

    assert (v2_kmeans.Model().dopasuj(klienci).przypisz(klienci) != SEGMENT_POZA).all()


def test_hdbscan_znajduje_trzy_grupy_wsrod_klientow(model, cechy):
    uczace = model.segmenty_uczace()
    klienci = cechy[~cechy["konto_techniczne"]]

    assert list(uczace.index) == list(klienci.index)
    assert adjusted_rand_score(klienci["grupa"], uczace) > 0.95


def test_hdbscan_przypisz_daje_kontom_technicznym_segment_poza(model, cechy):
    segment = model.przypisz(cechy)

    assert (segment[cechy["konto_techniczne"]] == SEGMENT_POZA).all()
    assert segment.name == "segment"
    assert adjusted_rand_score(model.segmenty_uczace(), segment[~cechy["konto_techniczne"]]) > 0.9


def test_hdbscan_z_tym_samym_ziarnem_daje_te_same_segmenty(model, cechy):
    drugi = v2_hdbscan.Model(ziarno=0, min_cluster_size=MCS).dopasuj(cechy)

    assert (drugi.segmenty_uczace() == model.segmenty_uczace()).all()


def test_zapisany_i_wczytany_model_przypisuje_tak_samo_nowych_czlonkow(model, cechy, tmp_path):
    # UMAP.transform rozpoznaje dane uczące po skrócie i zwraca ich zapisane współrzędne, więc lekko zmieniamy cechy,
    # żeby wczytany model naprawdę liczył transform dla nowych członków.
    nowi = cechy.copy()
    nowi[list(CECHY_GRUPOWANIA)] += np.random.default_rng(1).normal(0, 0.05, size=(len(nowi), len(CECHY_GRUPOWANIA)))
    opis = model.zapisz(tmp_path / "artefakty", tmp_path / "artefakty.json")
    wczytany = v2_hdbscan.Model.wczytaj(tmp_path / "artefakty")

    segment = wczytany.przypisz(nowi)
    assert (segment == model.przypisz(nowi)).all()
    assert adjusted_rand_score(nowi.loc[~nowi["konto_techniczne"], "grupa"], segment[~nowi["konto_techniczne"]]) > 0.9
    assert wczytany.hdbscan.prediction_data
    assert opis["min_cluster_size"] == MCS
    assert set(opis["pliki"]) == {"skaler.joblib", "umap_10d.joblib", "hdbscan.joblib", "indeks_uczacy.joblib"}


def test_brak_artefaktow_mowi_jak_je_odtworzyc(tmp_path):
    with pytest.raises(FileNotFoundError, match="v2_hdbscan.model"):
        v2_hdbscan.Model.wczytaj(tmp_path)


def test_niedopasowany_model_jest_bledem(cechy):
    with pytest.raises(RuntimeError, match="nie jest dopasowany"):
        v2_hdbscan.Model(min_cluster_size=MCS).przypisz(cechy)


def _wariant(mcs, klastry, szum_pct, sil):
    return {"min_cluster_size": mcs, "liczba_klastrow": klastry, "szum_pct": szum_pct, "silhouette": sil}


def test_regula_wyboru_bierze_najwyzsze_silhouette_wsrod_spelniajacych_warunki():
    siatka = [
        _wariant(1000, 8, 30.0, 0.50),  # za dużo szumu
        _wariant(2000, 5, 12.0, 0.30),
        _wariant(3000, 4, 10.0, 0.35),
        _wariant(4000, 2, 5.0, 0.60),  # za mało klastrów
    ]

    wybor = wybierz(siatka)

    assert wybor == {"min_cluster_size": 3000, "regula_spelniona": True, "spelniaja_warunki": [2000, 3000]}


def test_gdy_nic_nie_spelnia_warunkow_regula_to_mowi():
    wybor = wybierz([_wariant(1000, 2, 40.0, 0.2), _wariant(2000, 2, 30.0, 0.4), _wariant(3000, 1, 50.0, None)])

    assert wybor == {"min_cluster_size": 2000, "regula_spelniona": False, "spelniaja_warunki": []}


def test_prosta_regula_i_liczebnosci():
    tabela = pd.DataFrame({"f_transakcje": [1, 1, 3, 2], "udzial_esklepu": [0.0, 1.0, 1.0, 0.4]})

    assert prosta_regula(tabela).tolist() == [0, 1, 2, 2]
    assert liczebnosci(np.array([2, 2, -1, 0, 2, 0])) == {"2": 3, "0": 2, "-1": 1}
