"""Augmentacja oświetlenia Liczenia palet v2d (Albumentations; docs/c4_detektor_v2d.md).

Ultralytics przyjmuje listę przekształceń w argumencie `augmentations`, która zastępuje jego domyślny zestaw
(Blur, MedianBlur, ToGray, CLAHE, każde z p = 0,01). Żeby v2d była „tym samym co v2c plus oświetlenie”, lista zawiera
ten domyślny zestaw i pięć przekształceń oświetlenia. Wszystkie zmieniają tylko piksele, więc ramki zostają bez zmian.
Parametry ustaliłem z góry, przed oceną v2c na `test_noc`, i niczego nie stroiłem na teście:

- jasność i kontrast: częściej w dół niż w górę (noc, ciemna naczepa);
- gamma 0,7-2,5 (powyżej 1 obraz ciemnieje w cieniach bardziej niż w światłach, jak przy oświetleniu hali nocą);
- losowe cienie w całym kadrze (cień wózka, bramy, naczepy);
- prześwietlenie: rozbłysk w górnej połowie kadru, tam gdzie światło wpada przez bramę (pod słońce);
- odbicia: `OdbiciePosadzki`, rozmyte i odwrócone odbicie kadru wtopione w posadzkę w dolnej części (mokra posadzka).

Inne przekształcenia albo inne parametry to nowa wersja z własnym modułem.
"""

import albumentations as A
import cv2
import numpy as np


class OdbiciePosadzki(A.ImageOnlyTransform):
    """Odbicie na mokrej posadzce: pas kadru nad `granica` odwrócony w pionie, rozmyty i wtopiony w dół kadru.

    `granica` to ułamek wysokości obrazu, od którego zaczyna się posadzka hali; `alpha_range` to siła wtopienia odbicia.
    """

    def __init__(self, granica: float = 0.55, alpha_range: tuple[float, float] = (0.15, 0.4), p: float = 0.5):
        super().__init__(p=p)
        self.granica = granica
        self.alpha_range = alpha_range

    def get_params(self) -> dict:
        return {"alpha": self.py_random.uniform(*self.alpha_range)}

    def apply(self, img: np.ndarray, alpha: float = 0.25, **params) -> np.ndarray:
        wys = img.shape[0]
        y0 = int(wys * self.granica)
        dol = wys - y0
        if dol <= 0 or y0 < dol:
            return img
        odbicie = img[y0 - dol : y0][::-1]
        odbicie = cv2.GaussianBlur(odbicie, (0, 0), sigmaX=6, sigmaY=10)
        wynik = img.copy()
        wynik[y0:] = cv2.addWeighted(img[y0:], 1.0 - alpha, odbicie, alpha, 0.0)
        return wynik

    def get_transform_init_args_names(self) -> tuple[str, ...]:
        return ("granica", "alpha_range")


def przeksztalcenia() -> list:
    """Lista dla `augmentations` w Ultralytics: domyślny zestaw Ultralytics i pięć przekształceń oświetlenia."""
    return [
        A.Blur(p=0.01),
        A.MedianBlur(p=0.01),
        A.ToGray(p=0.01),
        A.CLAHE(p=0.01),
        A.RandomBrightnessContrast(brightness_limit=(-0.5, 0.25), contrast_limit=(-0.5, 0.25), p=0.5),
        A.RandomGamma(gamma_limit=(70, 250), p=0.3),
        A.RandomShadow(
            shadow_roi=(0, 0, 1, 1),
            num_shadows_limit=(1, 3),
            shadow_dimension=5,
            shadow_intensity_range=(0.3, 0.7),
            p=0.3,
        ),
        A.RandomSunFlare(flare_roi=(0, 0, 1, 0.5), src_radius=250, num_flare_circles_range=(3, 6), p=0.1),
        OdbiciePosadzki(granica=0.55, alpha_range=(0.15, 0.4), p=0.2),
    ]


def opis() -> list[dict]:
    """Przekształcenia jako słowniki Albumentations (do `artefakty.json`)."""
    return [A.to_dict(t)["transform"] for t in przeksztalcenia()]
