import json
from pathlib import Path

import numpy as np
import pytest
from PIL import Image
from pydantic import ValidationError

from bpforge.domain import Conversion, Failure
from bpforge.imaging import convert
from bpforge.storage import artifact, decode, read_input


def arrays(recipe):
    files = convert(Conversion(**recipe))["artifacts"]
    return {
        k: np.asarray(Image.open(artifact(files[k + ".png"])).getchannel("A"))
        for k in ["ink", "grain", "lines", "contour"]
    }


def test_binary_union_and_tone(recipe):
    a = arrays(recipe)
    assert set(np.unique(a["ink"])) == {0, 255}
    assert np.array_equal(a["ink"], a["lines"] | a["grain"] | a["contour"])
    assert not a["ink"][~np.asarray(Image.open("inputs/subject.png"))].any()
    means = [p.mean() for p in np.split(a["grain"][45:100], 3, axis=1)]
    assert 0 < means[0] < means[1] < means[2]
    assert a["ink"][2, 90] == 255
    assert np.array_equal(a["ink"], arrays(recipe)["ink"])
    for change in [{"seed": 2}, {"overrides": {"stipple_density": 0}}]:
        b = arrays(recipe | change)
        assert not np.array_equal(a["grain"], b["grain"])
        for layer in ["lines", "contour"]:
            assert np.array_equal(a[layer], b[layer])
    assert not b["grain"].any()


@pytest.mark.parametrize(
    "key,value",
    [
        ("seed", -1),
        ("seed", 2**32),
        ("seed", True),
        ("paper", "white"),
        ("preset", "other"),
        ("schema_version", 2),
        ("unexpected", 0),
        ("overrides", {"dot_px": 0}),
        ("overrides", {"line_weight_px": 11}),
        ("overrides", {"stipple_density": 101}),
        ("overrides", {"arch_threshold": float("nan")}),
    ],
)
def test_invalid(recipe, key, value):
    with pytest.raises(ValidationError):
        Conversion(**(recipe | {key: value}))


@pytest.mark.parametrize(
    "path",
    [
        "../photo.png",
        "/etc/passwd",
        "a/../x",
        "%2e%2e",
        "a\\b",
        "photo.png?x",
        "photo.png#x",
        "foo:bar",
        "a//b",
        "a\x00",
        "link",
        "dir/photo.png",
        "",
    ],
)
def test_access(recipe, path):
    Path("inputs/link").symlink_to("photo.png")
    Path("inputs/dir").symlink_to(".")
    with pytest.raises(Failure, match="ERR_ACCESS"):
        read_input("input://local/" + path)


@pytest.mark.parametrize(
    "size,value,code",
    [
        ((2, 2), 255, "ERR_INVALID"),
        ((180, 120), 100, "ERR_INVALID"),
        ((180, 120), 0, "ERR_MASK_EMPTY"),
    ],
)
def test_masks(recipe, size, value, code):
    Image.new("L", size, value).save("inputs/subject.png")
    with pytest.raises(Failure, match=code):
        arrays(recipe)
    assert not Path(".artifacts").exists()


@pytest.mark.parametrize("fmt", ["JPEG", "PNG", "WEBP", "TIFF"])
def test_formats(recipe, fmt):
    im = Image.new("RGB", (15, 10), "red")
    exif = Image.Exif()
    exif[274] = 6
    im.save("inputs/image", format=fmt, exif=exif)
    out = decode(Path("inputs/image").read_bytes())
    assert out.size == (10, 15)
    assert not out.info


def test_limits(recipe):
    with pytest.raises(Failure, match="ERR_DECODE"):
        decode(b"corrupt")
    with Path("inputs/big").open("wb") as f:
        f.truncate(33554433)
    with pytest.raises(Failure, match="ERR_LIMIT"):
        read_input("input://local/big")
    for size, frames in [((8193, 1), 1), ((20, 20), 2)]:
        im = Image.new("L", size)
        im.save("inputs/x.tiff", save_all=True, append_images=[im] * (frames - 1))
        with pytest.raises(Failure, match="ERR_LIMIT"):
            decode(Path("inputs/x.tiff").read_bytes())


def test_crop_alpha(recipe):
    im = Image.new("RGBA", (180, 120), "red")
    im.paste((0, 0, 0, 0), (0, 0, 50, 120))
    im.save("inputs/photo.png")
    ink = arrays(recipe | {"crop": [20, 10, 100, 80]})["ink"]
    assert ink.shape == (80, 100) and not ink[:, :30].any()
    with pytest.raises(Failure):
        arrays(recipe | {"crop": [0, 0, 200, 120]})


def test_atomic(recipe, monkeypatch):
    def full(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(Image.Image, "save", full)
    with pytest.raises(OSError):
        arrays(recipe)
    assert not list(Path(".artifacts").iterdir())


def test_section(recipe):
    req = recipe | {
        "preset": "cross_section_foundation",
        "openings": "input://local/openings.png",
    }
    assert not arrays(req)["grain"][np.asarray(Image.open("inputs/openings.png"))].any()
    with pytest.raises(ValidationError):
        Conversion(**(recipe | {"preset": "cross_section_foundation"}))


def test_preview(recipe):
    r = convert(
        Conversion(schema_version=1, input_uri=recipe["input_uri"]), preview=True
    )
    assert "review_subject" in r["warnings"] and "review_architecture" in r["warnings"]
    assert "ink.png" not in r["artifacts"]
    assert "overlay.png" in r["artifacts"]
    assert json.loads(artifact(r["artifacts"]["manifest.json"]).read_text())["inputs"][
        "input_uri"
    ]


def test_bright_clouds_differ_from_uniform_backdrop():
    from bpforge.domain import Settings
    from bpforge.imaging import masks

    rgba = np.full((100, 160, 4), 255, dtype=np.uint8)
    rgba[:, :, :3] = 225
    rgba[10:70, 30:90, :3] = 190
    rgba[75:, :, :3] = 70
    subject = masks({"input_uri": rgba}, Settings())[1]["subject"]
    assert subject[30, 50]
    rgba[:10, ::2, :3] = 195
    subject = masks({"input_uri": rgba}, Settings())[1]["subject"]
    assert not subject[30, 50]
