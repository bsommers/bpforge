import imageio_ffmpeg
import numpy as np
import pytest
from pydantic import ValidationError

from bpforge.domain import Failure
from bpforge.scene import Plate, Scene, compose
from bpforge.storage import ROOT, artifact

polygon = [[0.25, 0.25], [0.75, 0.25], [0.75, 0.75], [0.25, 0.75]]


@pytest.mark.parametrize("style", ["navy", "draft"])
@pytest.mark.parametrize("size", [(640, 360), (320, 480), (400, 300)])
def test_alignment(scene, style, size):
    s = Scene(
        **(
            scene
            | {
                "style": style,
                "width": size[0],
                "height": size[1],
                "highlights": [{"polygon": polygon, "start_ms": 0, "end_ms": 150}],
            }
        )
    )
    p = Plate(s)
    a, b, c = (np.array(p.frame(n)) for n in [0, 2, 5])
    assert np.array_equal(a, c)
    y, x = np.where(np.any(a != b, axis=2))
    assert abs((x.min() + x.max()) / 2 - size[0] / 2) <= 1
    assert abs((y.min() + y.max()) / 2 - size[1] / 2) <= 1


@pytest.mark.parametrize(
    "shape",
    [
        polygon[:2],
        [[0, 0], [0, 1], [0, 0.5]],
        [[0, 0], [1, 1], [0, 1], [0.8, 0]],
        [[0, 0], [0, 1], [2, 1]],
    ],
)
def test_invalid_polygon(scene, shape):
    with pytest.raises(ValidationError):
        Scene(**scene, highlights=[{"polygon": shape, "start_ms": 0, "end_ms": 20}])


@pytest.mark.parametrize("fps", [24, 30, 60])
def test_clock(scene, fps):
    s = Scene(
        **(
            scene
            | {
                "duration_ms": 8000,
                "fps": fps,
                "cues": [{"text": "Tower", "start_ms": 1500, "end_ms": 7500}],
            }
        )
    )
    assert s.frames == fps * 8
    p = Plate(s)
    blank = p.frame(0).tobytes()
    for n in [fps * 3 // 2 - 1, fps * 15 // 2]:
        assert p.frame(n).tobytes() == blank
    for n in [fps * 3 // 2, fps * 15 // 2 - 1]:
        assert p.frame(n).tobytes() != blank


def test_layout_and_overlap(scene):
    c = {"text": "x", "start_ms": 0, "end_ms": 120}
    with pytest.raises(ValidationError):
        Scene(**scene, cues=[c, c])
    with pytest.raises(Failure, match="ERR_LAYOUT"):
        compose(Scene(**scene, title="W" * 120))
    with pytest.raises(Failure):
        compose(Scene(**scene), frame=6)


def test_real_video(scene):
    s = Scene(
        **scene, cues=[{"text": "Wall", "start_ms": 0, "end_ms": 200}], drift=True
    )
    r = compose(s, video=True)["artifacts"]
    assert "00:00:00.200" in artifact(r["captions.vtt"]).read_text()
    frames = imageio_ffmpeg.read_frames(str(artifact(r["clip.mp4"])))
    assert next(frames)["size"] == (400, 240)
    assert len(list(frames)) == 6


@pytest.mark.parametrize("cancel", [True, False])
def test_interrupted(scene, monkeypatch, cancel):
    if not cancel:
        monkeypatch.setattr(imageio_ffmpeg, "get_ffmpeg_exe", lambda: "/usr/bin/false")
    before = set(ROOT.iterdir())
    with pytest.raises(Failure, match="ERR_CANCELLED" if cancel else "ERR_ENCODER"):
        compose(Scene(**scene), True, cancel=lambda: cancel)
    assert set(ROOT.iterdir()) == before


def test_detail_strip(scene):
    detail = {"x": 0.5, "y": 0.5, "radius": 0.1, "label": "Arch"}
    a = Plate(Scene(**scene, details=[detail])).frame(0)
    b = Plate(Scene(**scene, details=[detail | {"x": 0.05}])).frame(0)
    assert (
        a.crop((310, 105, 345, 135)).tobytes() != b.crop((310, 105, 345, 135)).tobytes()
    )
    with pytest.raises(ValidationError):
        Scene(**scene, details=[detail] * 4)


def test_all_palettes(scene):
    from bpforge.scene import PALETTES

    schema = Scene.model_json_schema()
    assert set(schema["properties"]["style"]["enum"]) == set(PALETTES)
    images = set()
    for style in PALETTES:
        spec = Scene(
            **scene,
            style=style,
            details=[{"label": "Window", "radius": 0.1, "x": 0.4, "y": 0.3}],
        )
        images.add(Plate(spec).frame(0).tobytes())
    assert len(images) == len(PALETTES)
