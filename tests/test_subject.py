"""Labeled development fixtures for subject extraction, independent of local images."""

import numpy as np
import pytest

from bpforge.domain import Settings
from bpforge.imaging import masks


def studio_case(background, foreground):
    y, x = np.indices((192, 256))
    # A sloped backdrop and a soft cast shadow touch the lower edge of the object.
    shade = 50 * np.exp(-((x - 185) ** 2 / 1500 + (y - 152) ** 2 / 290))
    gray = (background + 4 * x / 256 - shade).astype("uint8")
    tip = (x == 125) & (y >= 10) & (y < 51)
    truth = tip | ((x >= 68) & (x <= 180) & (y >= 51) & (y <= 154))
    gray[truth] = foreground
    gray[90:106, 90:106] = 45
    rgba = np.full((*gray.shape, 4), 255, dtype="uint8")
    rgba[:, :, :3] = gray[:, :, None]
    return rgba, truth, tip


@pytest.mark.parametrize(
    "background,foreground", [(235, 190), (212, 175), (212, 246), (225, 60)]
)
def test_studio_subject(background, foreground, record_property):
    rgba, truth, tip = studio_case(background, foreground)
    _, layers, warnings = masks({"input_uri": rgba}, Settings())
    mask = layers["subject"]
    iou = (truth & mask).sum() / (truth | mask).sum()
    leakage = (mask & ~truth).sum() / (~truth).sum()
    recall = mask[tip].mean()
    for metric, value in [("iou", iou), ("leakage", leakage), ("thin_recall", recall)]:
        record_property(metric, float(value))
    assert "review_subject" in warnings
    assert iou >= 0.90
    assert recall == 1
    assert leakage < 0.01
    assert mask[52:154, 68:181].all()


def test_low_contrast_ridge_and_spire():
    rgba, truth, tip = studio_case(205, 179)
    rgba[154:, :, :3] = 165
    truth[154:] = True
    _, layers, _ = masks({"input_uri": rgba}, Settings())
    assert layers["subject"][tip].all()
    assert layers["subject"][-1].all()


def test_cream_material_is_not_foliage():
    rgba = np.full((80, 80, 4), 255, dtype=np.uint8)
    rgba[:, :40, :3] = [213, 203, 193]
    rgba[:, 40:, :3] = [137, 149, 82]
    _, layers, _ = masks(
        {"input_uri": rgba, "subject": np.ones((80, 80), bool)}, Settings()
    )
    assert layers["architecture"][20, 20]
    assert layers["terrain"][20, 60]


def test_shadow_plateau_does_not_create_detached_ink():
    rgba, _, _ = studio_case(235, 60)
    rgba[20:29, 20:29, :3] = np.array(
        [224, 220, 216, 216, 216, 216, 216, 220, 224], dtype="uint8"
    )[None, :, None]
    rgba[20:29, 20:29, :3] += np.array([10, 6, 0, 0, 0, 0, 0, 6, 10], dtype="uint8")[
        :, None, None
    ]
    rgba[42, 34, :3] = 65
    _, layers, _ = masks({"input_uri": rgba}, Settings())
    assert layers["subject"][42, 34]
    assert not layers["subject"][20:29, 20:29].any()
