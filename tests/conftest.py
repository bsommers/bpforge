import numpy as np
import pytest
from PIL import Image

from bpforge.domain import Conversion
from bpforge.imaging import convert


@pytest.fixture
def recipe(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = tmp_path / "inputs"
    root.mkdir()
    y, x = np.indices((120, 180))
    subject = ((y > 15) & (y < 110) & (x > 5) & (x < 175)) | (
        (x == 90) & (y > 1) & (y < 20)
    )
    arch = subject & (y < 40)
    holes = arch & ((x % 35) < 10) & ((y % 12) < 6)
    for k, m in [("subject", subject), ("architecture", arch), ("openings", holes)]:
        Image.fromarray(m).save(root / f"{k}.png")
    Image.fromarray(np.select([x < 60, x < 120], [70, 140], 215).astype("uint8")).save(
        root / "photo.png"
    )
    return {
        "schema_version": 1,
        "input_uri": "input://local/photo.png",
        "subject": "input://local/subject.png",
        "architecture": "input://local/architecture.png",
    }


@pytest.fixture
def scene(recipe):
    ink = convert(Conversion(**recipe))["artifacts"]["ink.png"]
    return {
        "schema_version": 1,
        "diagram_uri": ink,
        "width": 400,
        "height": 240,
        "duration_ms": 200,
    }
