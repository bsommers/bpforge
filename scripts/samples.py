"""Render both local prompt pairs. Targets and prompt notes stay out of the renderer."""

from pathlib import Path

from PIL import Image

from bpforge.cli import execute
from bpforge.storage import artifact


def sample(index, preset, title, features):
    prefix = f"prompt{index}"
    items = {
        "schema_version": 1,
        "input_uri": f"input://local/{prefix}-gemini-input.jpeg",
        "preset": preset,
    }
    result = execute("convert", items)
    if "error" in result:
        raise RuntimeError(result)
    details = [
        {"label": name, "x": x, "y": y, "radius": 0.085} for name, x, y in features
    ]
    scene = {
        "schema_version": 1,
        "diagram_uri": result["artifacts"]["ink.png"],
        "style": "draft",
        "title": title,
        "label": "PHOTO STUDY    /    NOT TO SCALE",
        "details": details,
    }
    plate = execute("plate", scene)
    if "error" in plate:
        raise RuntimeError(plate)
    path = artifact(plate["artifacts"]["preview.png"])
    print(prefix, path, result["warnings"])
    with Image.open(path) as im:
        im.thumbnail((800, 450))
        im.save(Path(".artifacts") / (prefix + "-preview.png"))


if __name__ == "__main__":
    sample(
        1,
        "clean_facade",
        "01    /    TAPE DISPENSER",
        [
            ("CUTTING EDGE", 0.79, 0.335),
            ("ROLL CORE", 0.415, 0.36),
            ("BASE", 0.71, 0.91),
        ],
    )
    sample(
        2,
        "aerial_monument",
        "02    /    CASTLE",
        [("BATTLEMENTS", 0.496, 0.16), ("GATE", 0.65, 0.55), ("MOAT EDGE", 0.49, 0.68)],
    )
