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


def github_gallery():
    lines = [
        "# Rendered examples",
        "",
        (
            "Choose a paper style or select any plate to inspect the full image. "
            "For interactive switching, open `examples/gallery/index.html` in a browser after cloning."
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


def build(out):
    out = out.absolute()
    out.mkdir(parents=True, exist_ok=False)
    (out / "README.md").write_text(github_gallery())
    cards = []
    for i, (name, raw, recipe) in enumerate(examples(), 1):
        with tempfile.TemporaryDirectory() as work, chdir(work):
            result = convert(recipe, reader=lambda _, data=raw: data)
            size = (1440, 960) if i <= 2 else (840, 840)
            for style in PALETTES:
                scene = Scene(
                    schema_version=1,
                    diagram_uri=result["artifacts"]["ink.png"],
                    width=size[0],
                    height=size[1],
                    style=style,
                )
                Plate(scene).frame(0).save(out / f"{i}-{style}.png")
        cards.append(
            f'<a data-id="{i}" href="{i}-navy.png"><img src="{i}-navy.png" alt="{name}" width="{size[0]}" height="{size[1]}"><span>{i:02} &nbsp; / &nbsp; {name}</span></a>'
        )
    buttons = "".join(
        f'<button aria-pressed="{str(s == "navy").lower()}" data-style="{s}">{s.title()}</button>'
        for s in PALETTES
    )
    page = Path(__file__).with_suffix(".html").read_text()
    (out / "index.html").write_text(
        page.replace("<!--styles-->", buttons).replace("<!--cards-->", "".join(cards))
    )


if __name__ == "__main__":
    build(Path(".artifacts/showcase"))
