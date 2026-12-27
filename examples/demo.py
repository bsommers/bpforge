"""Create a synthetic input pair and run the installed CLI end to end."""

import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw


def run(command, request):
    result = subprocess.run(
        ["bpforge", command, "--request", "-"],
        input=json.dumps(request),
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise SystemExit(result.stdout or result.stderr)
    return json.loads(result.stdout)


def prepare():
    root = Path("inputs")
    root.mkdir(exist_ok=True)
    tower = Image.new("L", (1200, 720))
    draw = ImageDraw.Draw(tower)
    draw.rectangle((390, 230, 810, 480), 255)
    draw.rectangle((510, 130, 690, 480), 255)
    draw.polygon([(500, 130), (600, 20), (700, 130)], 255)
    scene = Image.new("RGBA", tower.size)
    draw = ImageDraw.Draw(scene)
    draw.polygon(
        [(30, 675), (245, 535), (390, 460), (810, 460), (930, 520), (1170, 675)],
        "#899552",
    )
    scene.paste("#e6e2d3", mask=tower)
    for x in [440, 550, 650, 760]:
        for y in [270, 350]:
            draw.rounded_rectangle(
                (x - 17, y, x + 17, y + 55), radius=12, fill="#223140"
            )
    draw.rounded_rectangle((570, 155, 630, 218), radius=24, fill="#223140")
    for name, image in [("demo.png", scene), ("demo-building.png", tower)]:
        dest = root / name
        if dest.exists():
            with Image.open(dest) as old:
                if (
                    old.mode != image.mode
                    or old.size != image.size
                    or old.tobytes() != image.tobytes()
                ):
                    raise SystemExit(
                        f"Preserving existing {dest}. Use an empty working directory."
                    )
        else:
            with dest.open("xb") as file:
                image.save(file, format="PNG")


def main():
    prepare()
    recipe = json.loads(Path(__file__).with_name("convert.json").read_text())
    ink = run("convert", recipe)["artifacts"]["ink.png"]
    request = {
        "schema_version": 1,
        "diagram_uri": ink,
        "title": "THE WATCHTOWER",
        "label": "01    /    ELEVATION STUDY",
        "highlights": [
            {
                "polygon": [[0.43, 0.19], [0.57, 0.19], [0.57, 0.32], [0.43, 0.32]],
                "start_ms": 0,
                "end_ms": 2500,
            }
        ],
        "frame": 30,
    }
    preview = run("plate", request)["artifacts"]["preview.png"]
    print(
        json.dumps(
            {
                "ink": ink,
                "preview": preview,
                "path": run("resolve", {"uri": preview})["path"],
            }
        )
    )


if __name__ == "__main__":
    main()
