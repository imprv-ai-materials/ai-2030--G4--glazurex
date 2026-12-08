"""Model nadużyć (kontrakt: `base.py`, wersje: `versions/`, ocena: `evals/`).

PyTorch (`versions/v2_ae`, przez PyOD) i LightGBM (`versions/v3_lgbm`) przynoszą własne biblioteki OpenMP
(`libomp.dylib`). Na macOS dwie kopie w jednym procesie kończą się naruszeniem pamięci (kod 139) w obu kolejnościach
importu: LightGBM pada, gdy PyTorch był pierwszy, a PyTorch, gdy pierwszy był LightGBM (sprawdzone 2026-12-08: lightgbm
4.7.0, torch 2.15.0). Dlatego `evals/porownanie.py` ładuje moduł wersji dopiero przy jej ocenie, `versions/v3_lgbm`
importuje LightGBM dopiero w funkcjach, a gdy PyTorch jest już w procesie, liczy priorytety w osobnym procesie.
"""
