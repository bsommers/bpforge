"""Build a private static gallery from the two local examples and v1 dev instruments."""

import io
import json
import tempfile
from contextlib import chdir
from pathlib import Path

from bpforge.domain import Conversion
from bpforge.imaging import convert
from bpforge.scene import PALETTES, Plate, Scene
from bpforge.storage import decode, digest

NAMES = (
    "Violin",
    "Drum",
    "French horn",
    "Concertina",
    "Acoustic guitar",
    "Harp",
    "Alto saxophone",
    "Glockenspiel",
    "Grand piano",
)


def examples():
    for number, name, preset in [
        (2, "Castle", "aerial_monument"),
        (1, "Tape dispenser", "clean_facade"),
    ]:
        image = decode(Path(f"inputs/prompt{number}-gemini-input.jpeg").read_bytes())
        image.thumbnail((1920, 1080))
        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        yield (
            name,
            buffer.getvalue(),
            Conversion(
                schema_version=1, input_uri="input://local/source.png", preset=preset
            ),
        )
    dev = Path(".artifacts/synthetic-v1/dev")
    for i, (name, line) in enumerate(
        zip(NAMES, (dev / "manifest.jsonl").read_text().splitlines(), strict=True), 1
    ):
        row = json.loads(line)
        path = dev / "instruments" / f"{i:02}" / "source.png"
        raw = path.read_bytes()
        if (
            row["split"] != "dev"
            or row["id"] != f"instruments/{i:02}"
            or digest(raw) != row["hashes"]["source.png"]
        ):
            raise ValueError("Expected frozen v1 development source")
        yield name, raw, Conversion(**row["recipe"])


# Vision review of the visible parts in this particular set of source images.
PARTS = {
    "Castle": [
        ("Battlements and windows", [0.2, 0.09, 0.78, 0.58], 28),
        ("Gateway and bridge", [0.61, 0.45, 0.94, 0.71], 55),
    ],
    "Tape dispenser": [
        ("Roll and spindle", [0.31, 0.11, 0.59, 0.53], 76),
        ("Blade and housing seam", [0.68, 0.26, 0.87, 0.68], 66),
    ],
    "Violin": [("Strings and bridge", [0.38, 0.15, 0.76, 0.65], 57)],
    "Drum": [("Rim and tension rods", [0.1, 0.38, 0.91, 0.84], 40)],
    "French horn": [("Valve tubing", [0.56, 0.32, 0.96, 0.61], 46)],
    "Concertina": [("Folds of bellows", [0.42, 0.16, 0.9, 0.81], 72)],
    "Acoustic guitar": [
        ("Strings, sound hole and frets", [0.27, 0.29, 0.65, 0.68], 74)
    ],
    "Harp": [("Parallel strings", [0.38, 0.24, 0.70, 0.76], 97)],
    "Alto saxophone": [("Keywork", [0.2, 0.16, 0.63, 0.89], 28)],
    "Glockenspiel": [("Bar divisions and fasteners", [0.06, 0.19, 0.95, 0.83], 60)],
    "Grand piano": [
        ("Keyboard", [0.06, 0.48, 0.51, 0.68], 96),
        ("Lid prop and soundboard", [0.31, 0.08, 0.86, 0.49], 83),
    ],
}


def guided(name, recipe):
    data = recipe.model_dump(exclude_unset=True)
    data["structure"] = [
        {
            "part": part,
            "box": box,
            "recovery": value,
            "direction": "vertical" if name == "Harp" else "any",
        }
        for part, box, value in PARTS[name]
    ]
    data.setdefault("overrides", {}).update(
        bridge_gaps=False,
        line_weight_px=2 if name in ("Castle", "Tape dispenser") else 1,
        simplification=40,
        edge_sensitivity=55 if name in ("Castle", "Tape dispenser") else 72,
        detail_recovery=0,
        detail_min_pixels=42 if name in ("Castle", "Tape dispenser") else 15,
    )
    return Conversion(**data)


def github_gallery():
    lines = [
        "# Rendered examples",
        "",
        (
            "Choose a paper style or select any plate to inspect the full image. "
            "For interactive switching, open `examples/gallery/index.html` in a browser after cloning."
        ),
        "",
        (
            "Compare the harp [before](original/8-navy.png) and [after](8-navy.png) "
            "or inspect the [per-subject settings](structure.json)."
        ),
        "",
        " · ".join(f"[{style.title()}](#{style})" for style in PALETTES),
    ]
    for style in PALETTES:
        lines.extend(["", f"## {style.title()}", ""])
        plates = []
        for i, name in enumerate(("Castle", "Tape dispenser", *NAMES), 1):
            path = f"{i}-{style}.png"
            plates.append(f"[![{name} in {style}]({path})]({path})")
        lines.extend(
            ["Castle | Tape dispenser", "--- | ---", " | ".join(plates[:2]), ""]
        )
        for start in range(2, 11, 3):
            lines.extend(
                [
                    " | ".join(NAMES[start - 2 : start + 1]),
                    "--- | --- | ---",
                    " | ".join(plates[start : start + 3]),
                    "",
                ]
            )
    return "\n".join(lines)


def render_set(out, i, raw, recipe, size):
    with tempfile.TemporaryDirectory() as work, chdir(work):
        result = convert(recipe, reader=lambda _: raw)
        for style in PALETTES:
            scene = Scene(
                schema_version=1,
                diagram_uri=result["artifacts"]["ink.png"],
                width=size[0],
                height=size[1],
                style=style,
            )
            Plate(scene).frame(0).save(out / f"{i}-{style}.png")


def build(out):
    out = out.absolute()
    out.mkdir(parents=True, exist_ok=False)
    (out / "README.md").write_text(github_gallery())
    cards = []
    (out / "original").mkdir()
    plans = {}
    for i, (name, raw, recipe) in enumerate(examples(), 1):
        size = (1440, 960) if i <= 2 else (840, 840)
        plan = guided(name, recipe)
        plans[name] = plan.model_dump(
            include={"overrides", "structure"}, exclude_unset=True
        )
        render_set(out / "original", i, raw, recipe, size)
        render_set(out, i, raw, plan, size)
        cards.append(
            f'<a data-id="{i}" href="{i}-navy.png"><img src="{i}-navy.png" alt="{name}" width="{size[0]}" height="{size[1]}"><span>{i:02} &nbsp; / &nbsp; {name}</span></a>'
        )
    (out / "structure.json").write_text(json.dumps(plans, indent=2) + "\n")
    buttons = "".join(
        f'<button aria-pressed="{str(s == "navy").lower()}" data-style="{s}">{s.title()}</button>'
        for s in PALETTES
    )
    page = Path(__file__).with_suffix(".html").read_text()
    (out / "index.html").write_text(
        page.replace("<!--styles-->", buttons).replace("<!--cards-->", "".join(cards))
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, nargs="?", default=Path(".artifacts/showcase")
    )
    build(parser.parse_args().destination)
