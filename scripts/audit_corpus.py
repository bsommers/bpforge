"""Check corpus manifests, split boundaries and digests without displaying examples."""

import argparse
import hashlib
import json
from pathlib import Path


def audit(root):
    summary = json.loads((root / "summary.json").read_text())
    subjects = summary["subjects"]
    if set(subjects) not in (
        {"train", "dev", "test"},
        {"train", "dev", "test", "holdout"},
    ):
        raise ValueError("unexpected splits")
    seen = set()
    owners = {}
    plates = 0
    total = 0
    files = 0
    for split, count in subjects.items():
        rows = (root / split / "manifest.jsonl").read_text().splitlines()
        if len(rows) != count or count < 1:
            raise ValueError("split count")
        for line in rows:
            item = json.loads(line)
            folder = root / split / item["id"]
            if (
                not folder.resolve().is_relative_to((root / split).resolve())
                or item["split"] != split
            ):
                raise ValueError("wrong split")
            family = item["id"].split("/")[0].casefold()
            if owners.setdefault(family, split) != split:
                raise ValueError("split leak")
            expected = {style + ".png" for style in summary["styles"]}
            if set(item["regression_only"]) != expected or set(
                item["hashes"]
            ) != expected | {"ink.png", "source.png", "reference.png", "prompt.md"}:
                raise ValueError("missing layer")
            for name, checksum in item["hashes"].items():
                path = folder / name
                if name != path.name or path.is_symlink():
                    raise ValueError("invalid asset")
                with path.open("rb") as file:
                    actual = hashlib.file_digest(file, "sha256").hexdigest()
                if actual != checksum:
                    raise ValueError("checksum mismatch")
                if name in ("source.png", "reference.png"):
                    if actual in seen:
                        raise ValueError("repeated example")
                    seen.add(actual)
                files += 1
            total += 1
            plates += len(expected)
    if plates != summary["plates"] or total != summary["references"]:
        raise ValueError("wrong totals")
    return {
        "pairs": total,
        "plates": plates,
        "verified_files": files,
        "families": len(owners),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    print(json.dumps(audit(parser.parse_args().root)))
