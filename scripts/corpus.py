"""Package generated source/reference grids without mixing family or variant splits."""

import argparse
import json
import math
import tempfile
from collections import Counter
from contextlib import chdir
from pathlib import Path

from gallery import gallery

from bpforge.domain import Conversion
from bpforge.imaging import convert
from bpforge.scene import PALETTES, Plate, Scene
from bpforge.storage import artifact, decode, digest, read_input

SPLITS = ("train", "dev", "test", "holdout")


def box(size, n, index):
    if not 0 <= index < n * n:
        raise ValueError("invalid cell")
    row, col = divmod(index, n)
    w, h = size
    return (
        round(col * w / n),
        round(row * h / n),
        round((col + 1) * w / n),
        round((row + 1) * h / n),
    )


def cells(split, meta, source, target):
    subjects = meta["subjects"]
    if not isinstance(subjects, list) or any(
        not isinstance(meta.get(k), str) or not meta[k].strip()
        for k in ("source_prompt", "target_prompt", "style")
    ):
        raise ValueError("missing sheet prompts or style")
    n = math.isqrt(len(subjects))
    if (
        split not in SPLITS
        or meta.get("split", split) != split
        or not n
        or n * n != len(subjects)
    ):
        raise ValueError("invalid grid or split")
    for i, subject in enumerate(subjects):
        if not isinstance(subject, str) or not subject.strip():
            raise ValueError("invalid subject")
        crops = []
        for image in (source, target):
            coords = box(image.size, n, i)
            cell = image.crop(coords).convert("RGB")
            if min(cell.size) < 128 or all(b - a < 10 for a, b in cell.getextrema()):
                raise ValueError("empty or undersized cell")
            crops.append(cell)
        yield i, subject, crops


def load_sheet(folder):
    def read(name):
        return read_input(
            "input://local/" + (folder / name).relative_to("inputs").as_posix()
        )

    meta = json.loads(read("metadata.json"))
    raw = []
    for stem in ("source", "target"):
        files = [
            f.name
            for f in folder.glob(stem + ".*")
            if f.suffix in (".png", ".jpg", ".jpeg")
        ]
        if len(files) != 1:
            raise ValueError("expected one " + stem + " sheet")
        raw.append(read(files[0]))
    return meta, raw


def render(source, folder, seed):
    # Only the source reaches bpforge. Discard the temporary queue and intermediate masks.
    with tempfile.TemporaryDirectory() as tmp, chdir(tmp):
        recipe = Conversion(
            schema_version=1,
            input_uri="input://local/source.png",
            seed=seed,
            overrides={"line_weight_px": 1, "edge_sensitivity": 72},
        )
        result = convert(recipe, reader=lambda _: source)
        ink = result["artifacts"]["ink.png"]
        (folder / "ink.png").write_bytes(artifact(ink).read_bytes())
        for style in PALETTES:
            scene = Scene(
                schema_version=1, diagram_uri=ink, width=640, height=640, style=style
            )
            Plate(scene).frame(0).save(folder / (style + ".png"))
        return result["warnings"], recipe.model_dump(exclude_unset=True)


def package(destination, include_holdout=False):
    destination = destination.absolute()
    if destination.exists():
        raise FileExistsError(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    counts = Counter()
    families = set()
    seen = set()
    with tempfile.TemporaryDirectory(dir=destination.parent) as tmp:
        root = Path(tmp) / "dataset"
        for split in SPLITS:
            if split == "holdout" and not include_holdout:
                continue
            records = []
            for path in sorted(
                (Path("inputs/synthetic") / split).glob("*/metadata.json")
            ):
                family = path.parent.name
                if family.casefold() in families:
                    raise ValueError("family crosses splits")
                families.add(family.casefold())
                meta, raw = load_sheet(path.parent)
                sheets = [decode(data) for data in raw]
                sheet_dir = root / split / family
                sheet_dir.mkdir(parents=True)
                (sheet_dir / "provenance.json").write_text(
                    json.dumps(
                        {"metadata": meta, "sheet_hashes": [digest(x) for x in raw]},
                        indent=2,
                    )
                )
                for i, subject, (photo, reference) in cells(split, meta, *sheets):
                    key = f"{family}/{i + 1:02}"
                    folder = root / split / key
                    folder.mkdir()
                    for name, im in [("source", photo), ("reference", reference)]:
                        fingerprint = digest(im.tobytes())
                        if fingerprint in seen:
                            raise ValueError("duplicate image")
                        seen.add(fingerprint)
                        im.save(folder / (name + ".png"))
                    seed = int(digest(key.encode())[:8], 16)
                    warnings, recipe = render(
                        (folder / "source.png").read_bytes(), folder, seed
                    )
                    prompt = f"Create a {meta['style']} technical illustration of the supplied {subject}. Preserve visible geometry and camera angle. Do not infer dimensions."
                    (folder / "prompt.md").write_text(prompt + "\n")
                    entry = {
                        "id": key,
                        "split": split,
                        "subject": subject,
                        "source": "source.png",
                        "style_reference": "reference.png",
                        "reference_style": meta["style"],
                        "prompt": prompt,
                        "source_size": photo.size,
                        "cell_index": i,
                        "recipe": recipe,
                        "warnings": warnings,
                        "regression_only": [style + ".png" for style in PALETTES],
                        "hashes": {
                            file.name: digest(file.read_bytes())
                            for file in sorted(folder.iterdir())
                        },
                    }
                    records.append(entry)
                    counts[split] += 1
            if not records:
                raise ValueError("no completed grids for " + split)
            (root / split / "index.html").write_text(
                gallery(split, records, PALETTES), encoding="utf8"
            )
            (root / split / "manifest.jsonl").write_text(
                "".join(json.dumps(r, sort_keys=True) + "\n" for r in records)
            )
        summary = {
            "version": 1,
            "subjects": dict(counts),
            "references": sum(counts.values()),
            "styles": list(PALETTES),
            "plates": sum(counts.values()) * len(PALETTES),
        }
        (root / "summary.json").write_text(json.dumps(summary, indent=2))
        root.rename(destination)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, help="New local output directory")
    parser.add_argument(
        "--include-holdout",
        action="store_true",
        help="Also package the isolated evaluation split",
    )
    args = parser.parse_args()
    print(json.dumps(package(args.destination, args.include_holdout)))
