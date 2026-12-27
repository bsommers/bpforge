import json

import numpy as np
import pytest
from PIL import Image
from pydantic import ValidationError

from bpforge.cli import execute
from bpforge.domain import Conversion, Settings, StructureRegion
from bpforge.imaging import render
from bpforge.storage import artifact

PART = {
    "part": "strings",
    "box": [0, 0, 0.5, 1],
    "recovery": 96,
    "direction": "vertical",
}


def strands():
    gray = np.full((80, 100), 120, "uint8")
    gray[:, 20:23] = gray[:, 26:29] = gray[:, 75:78] = 133
    solid = np.ones_like(gray, bool)
    return gray, {
        "subject": solid,
        "architecture": solid.copy(),
        "openings": ~solid,
        "terrain": ~solid,
    }


def strokes(gray, masks, regions=(), manual=False, **kwargs):
    return render(gray, masks, Settings(**kwargs), 0, False, 1, regions, manual)[
        "lines"
    ]


def test_directional_strands():
    gray, m = strands()
    guide = StructureRegion(**PART)
    assert not strokes(gray, m).any()
    lines = strokes(gray, m, [guide])
    assert lines[40].sum() == 4 and not lines[:, 50:].any()
    assert not strokes(
        gray, m, [guide.model_copy(update={"direction": "horizontal"})]
    ).any()
    assert not strokes(gray, m, [guide], detail_min_pixels=100).any()
    assert strokes(gray, m, detail_recovery=96)[:, 50:].any()
    assert not strokes(np.full_like(gray, 120), m, [guide]).any()


def test_manual_masks_and_openings_take_priority():
    gray, m = strands()
    m["architecture"][:] = False
    m["terrain"][:] = True
    m["subject"][:20] = False
    m["openings"][60:] = True
    guide = StructureRegion(**PART)
    lines = strokes(gray, m, [guide])
    assert lines[20:60].any() and not lines[:20].any() and not lines[60:].any()
    assert not strokes(gray, m, [guide], True).any()


def test_structure_preview_and_manifest(recipe):
    request = recipe | {
        "structure": [PART],
        "crop": [5, 10, 100, 80],
        "overrides": {"bridge_gaps": False},
    }
    result = execute("masks", request)
    with Image.open(artifact(result["artifacts"]["overlay.png"])) as im:
        assert im.getpixel((49, 40)) == (255, 60, 180, 255)
    rendered = execute("convert", request)
    info = json.loads(artifact(rendered["artifacts"]["manifest.json"]).read_text())
    assert info["recipe"]["structure"] == [PART]
    assert not info["settings"]["bridge_gaps"]


@pytest.mark.parametrize(
    "change",
    [
        {"structure": [PART] * 33},
        {"structure": [PART | {"box": [0, 0, 0, 1]}]},
        {"structure": [PART | {"box": [0, 0, 1, 1.1]}]},
        {"structure": [PART | {"direction": "diagonal"}]},
        {"structure": [PART | {"part": " "}]},
        {"structure": [PART | {"recovery": 101}]},
        {"overrides": {"detail_min_pixels": 0}},
        {"overrides": {"detail_recovery": 101}},
        {"overrides": {"bridge_gaps": 1}},
        {
            "preset": "cross_section_foundation",
            "openings": "input://local/openings.png",
            "structure": [PART],
        },
    ],
)
def test_reject_bad_guidance(recipe, change):
    with pytest.raises(ValidationError):
        Conversion(**(recipe | change))


def test_bridge_switch_leaves_space_between_edges():
    gray, m = strands()
    gray[:] = 0
    gray[:, 25] = 255
    separate = strokes(gray, m, line_weight_px=1, bridge_gaps=False)
    joined = strokes(gray, m, line_weight_px=1)
    assert separate[40].sum() == 2
    assert joined[40].sum() > separate[40].sum()
