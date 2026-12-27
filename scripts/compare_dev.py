"""Replay only development recipes against frozen ink. Never rewrite the corpus."""

import argparse
import json
import tempfile
from contextlib import chdir
from pathlib import Path

import numpy as np
from PIL import Image

from bpforge.domain import Conversion
from bpforge.imaging import convert
from bpforge.storage import artifact, digest


def compare(root, destination):
    dev = root.resolve() / "dev"
    if dev.is_symlink() or (dev / "manifest.jsonl").is_symlink():
        raise ValueError("invalid development directory")
    out = destination.absolute()
    if out.exists() or out.resolve().is_relative_to(root.resolve()):
        raise ValueError("choose a fresh destination outside the corpus")
    out.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp) / "review"
        stage.mkdir()
        for index, line in enumerate((dev / "manifest.jsonl").read_text().splitlines()):
            row = json.loads(line)
            case = (dev / row["id"]).resolve()
            if (
                row["split"] != "dev"
                or not case.is_relative_to(dev)
                or case.relative_to(dev).as_posix() != row["id"]
            ):
                raise ValueError("invalid development sample")
            for name in ("source.png", "ink.png", "reference.png"):
                path = case / name
                if (
                    path.is_symlink()
                    or digest(path.read_bytes()) != row["hashes"][name]
                ):
                    raise ValueError("source or baseline changed")
            source = (case / "source.png").read_bytes()
            recipe = Conversion(**row["recipe"])
            if any((recipe.subject, recipe.architecture, recipe.openings)):
                raise ValueError("requires a source-only recipe")
            with tempfile.TemporaryDirectory(dir=tmp) as work, chdir(work):
                result = convert(recipe, reader=lambda _, data=source: data)
                with Image.open(artifact(result["artifacts"]["ink.png"])) as im:
                    new = im.copy()
            with Image.open(case / "ink.png") as im:
                old = im.copy()
            a, b = (np.asarray(img.getchannel("A")) > 0 for img in (old, new))
            if old.size != new.size:
                raise ValueError("registration changed")
            w, h = old.size
            panel = Image.new("RGB", (4 * w, h), "#092643")
            for j, name in enumerate(("source.png", "reference.png")):
                with Image.open(case / name) as im:
                    panel.paste(im.resize((w, h)), (j * w, 0))
            for j, ink in enumerate((old, new), 2):
                panel.paste(ink, (j * w, 0), ink)
            filename = f"{index:03}.png"
            panel.save(stage / filename)
            rows.append(
                {
                    "id": row["id"],
                    "panel": filename,
                    "added": int((b & ~a).sum()),
                    "removed": int((a & ~b).sum()),
                    "unchanged": bool(np.array_equal(a, b)),
                    "warnings": result["warnings"],
                }
            )
        if not rows:
            raise ValueError("empty dev set")
        (stage / "changes.json").write_text(json.dumps(rows, indent=2))
        stage.rename(out)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.root, args.destination)))
