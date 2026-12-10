"""Liczenie palet v2 (docs/c4_detektor_v2.md): podział losowy, miary z wyników zdjęć, bootstrap, przeciek, historia."""

import numpy as np
import pandas as pd
import pytest

from api.ai.detektor_dok import zbiory_yolo
from api.ai.detektor_dok.evals import porownanie
from api.ai.detektor_dok.yolo_v2 import historia


def _klatki(n_nagran: int = 20, na_nagranie: int = 5) -> pd.DataFrame:
    wiersze = []
    for n in range(n_nagran):
        czesc = "trening" if n < 14 else ("walidacja" if n < 17 else "test")
        for f in range(na_nagranie):
            wiersze.append({"klatka": f"KA-{n:03d}_f{f:04d}.jpg", "nagranie": f"KA-{n:03d}", "podzial": czesc})
    return pd.DataFrame(wiersze)


def test_podzial_losowy_ma_liczności_grupowego_i_miesza_nagrania():
    klatki = _klatki()
    los = zbiory_yolo.podzial_losowy(klatki)
    assert los.value_counts().to_dict() == klatki["podzial"].value_counts().to_dict()
    assert los.equals(zbiory_yolo.podzial_losowy(klatki))  # to samo ziarno, ten sam podział
    czesci_nagrania = klatki.assign(czesc=los).groupby("nagranie")["czesc"].nunique()
    assert (czesci_nagrania > 1).any()  # klatki jednego nagrania trafiają do różnych części


def _zdjecie(klatka: str, trafne: bool, klasa: int = 1) -> dict:
    tp = np.ones((1, 10), dtype=bool) if trafne else np.zeros((1, 10), dtype=bool)
    return {
        "klatka": klatka,
        "tp": tp,
        "conf": np.array([0.9]),
        "pred_cls": np.array([float(klasa)]),
        "target_cls": np.array([float(klasa)]),
    }


def test_miary_trafnych_i_chybionych_przewidywan():
    trafne = porownanie.miary([_zdjecie(f"k{i}.jpg", True) for i in range(5)])
    assert trafne["klasy"]["karton"]["ap50_95"] > 0.99
    chybione = porownanie.miary([_zdjecie(f"k{i}.jpg", False) for i in range(5)])
    assert chybione["klasy"]["karton"]["ap50_95"] == pytest.approx(0.0)


def test_bootstrap_parami_te_same_wyniki_daja_zero_a_lepszy_model_dodatnia_roznice():
    nagranie = {f"KA-{n:03d}_f{f}.jpg": f"KA-{n:03d}" for n in range(6) for f in range(3)}
    klatki = sorted(nagranie)
    slabszy = [_zdjecie(k, i % 2 == 0) for i, k in enumerate(klatki)]
    lepszy = [_zdjecie(k, True) for k in klatki]
    zero = porownanie.bootstrap_par(slabszy, slabszy, nagranie, ["map50_95"], losowania=50)["map50_95"]
    assert zero["wartosc"] == 0 and zero["od"] == 0 and zero["do"] == 0
    roznica = porownanie.bootstrap_par(slabszy, lepszy, nagranie, ["karton/ap50_95"], losowania=50)["karton/ap50_95"]
    assert roznica["wartosc"] > 0 and roznica["nagrania"] == 6 and roznica["klatki"] == 18
    with pytest.raises(ValueError):
        porownanie.bootstrap_par(slabszy[:-1], lepszy, nagranie, ["map50"], losowania=5)


def test_przeciek_liczy_nagrania_i_powtorzone_ramki(tmp_path, monkeypatch):
    monkeypatch.setattr(zbiory_yolo, "KATALOG_ZBIOROW", tmp_path)
    katalog = tmp_path / "z"
    podzial = pd.DataFrame(
        {
            "klatka": ["KA-001_f1.jpg", "KA-001_f2.jpg", "KA-002_f1.jpg", "KA-003_f1.jpg"],
            "nagranie": ["KA-001", "KA-001", "KA-002", "KA-003"],
            "czesc": ["trening", "test", "trening", "test"],
        }
    )
    katalog.mkdir()
    podzial.to_csv(katalog / "podzial.csv", index=False)
    ramka = "0 0.5 0.5 0.2 0.2\n"
    for r in podzial.itertuples():
        (katalog / "labels" / r.czesc).mkdir(parents=True, exist_ok=True)
        inna = "0 0.1 0.1 0.05 0.05\n" if r.klatka == "KA-003_f1.jpg" else ramka
        (katalog / "labels" / r.czesc / f"{r.klatka.removesuffix('.jpg')}.txt").write_text(inna)
    p = porownanie.przeciek("z")
    assert p["klatki_testu"] == 2 and p["klatki_testu_z_nagraniem_w_treningu"] == 1
    assert p["ramki_testu"] == 2
    assert p["ramki_powtorzone_w_tym_samym_nagraniu"] == 1 and p["ramki_powtorzone_w_dowolnym_nagraniu"] == 1


def test_historia_z_results_csv(tmp_path):
    plik = tmp_path / "results.csv"
    plik.write_text(
        "epoch,time,train/box_loss,train/cls_loss,train/l1_loss,metrics/precision(B),metrics/recall(B),"
        "metrics/mAP50(B),metrics/mAP50-95(B),val/box_loss,val/cls_loss,val/l1_loss,lr/pg0,lr/pg1,lr/pg2\n"
        "1,26.3,1.2,10.6,0.008,0.88,0.74,0.84,0.58,1.12,3.8,0.01,0.0012,0.0012,0.0012\n"
    )
    h = historia(plik)
    assert h[0]["epoka"] == 1 and h[0]["map50_95_walidacji"] == pytest.approx(0.58)
    assert "lr_pg0" in h[0] and "strata_l1_uczaca" in h[0]


def test_wybor_progow_pod_liczbe_obiektow():
    from api.ai.detektor_dok.evals import c4_progi

    klatki = pd.Index(["k1", "k2"])
    prawda = pd.DataFrame({"paleta": [2, 1], "karton": [0, 3], "wozek_widlowy": [1, 0], "osoba": [0, 0]}, index=klatki)
    przew = pd.DataFrame(
        [("k1", "paleta", 0.9), ("k1", "paleta", 0.8), ("k1", "paleta", 0.2), ("k2", "paleta", 0.7)]
        + [("k2", "karton", p) for p in (0.9, 0.6, 0.55)]
        + [("k1", "wozek_widlowy", 0.95), ("k2", "osoba", 0.1)],
        columns=["klatka", "klasa", "pewnosc"],
    )
    liczby = {("nms", 0.5): c4_progi.liczby_przy_progach(przew, klatki)}
    wybor = c4_progi.wybierz(liczby, prawda, list(klatki))
    assert wybor["suma_mae"] == 0
    assert 0.2 < wybor["progi"]["paleta"] <= 0.7 and 0.15 <= wybor["progi"]["osoba"]
    ustawione = c4_progi.liczby_z_ustawieniami(przew, klatki, wybor["progi"])
    assert c4_progi.mae(ustawione, prawda)["suma"] == 0


def test_odbicie_posadzki_zmienia_tylko_dol_kadru():
    from api.ai.detektor_dok.versions.v2d_augmentacja.augmentacja import OdbiciePosadzki

    obraz = np.zeros((100, 60, 3), dtype=np.uint8)
    obraz[:30] = 200
    wynik = OdbiciePosadzki(granica=0.55, alpha_range=(0.4, 0.4), p=1.0)(image=obraz)["image"]
    assert (wynik[:55] == obraz[:55]).all()
    assert wynik[55:].sum() > 0  # w dół kadru wtopione odbicie jasnej części


def test_prawda_test_noc_tylko_jawnie(tmp_path):
    from api.adapters.pliki import wideo

    with pytest.raises(ValueError):
        wideo.prawda_test_noc_do_oceny_koncowej(katalog_glowny=tmp_path)
