"""Run the demo as a retry-safe batch and copy reviewed layers to a fresh directory."""

import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path

from demo import prepare, run


def collect(job, timeout=60):
    deadline = time.monotonic() + timeout
    delay = 1
    while True:
        result = run("status", job)
        if result["state"] not in ("queued", "running"):
            break
        if time.monotonic() >= deadline:
            raise SystemExit(
                f"Timed out polling {job['job_id']}. Check the worker and resume with status."
            )
        time.sleep(delay)
        delay = min(8, delay * 2)
    items = result["items"]
    while result["next_cursor"] is not None:
        result = run("status", job | {"cursor": result["next_cursor"]})
        items.extend(result["items"])
    if any(item["state"] != "succeeded" for item in items):
        raise SystemExit(json.dumps({"job_id": job["job_id"], "items": items}))
    return [item["result"] for item in items]


def export(result, folder):
    def resolve(name):
        return Path(run("resolve", {"uri": result["artifacts"][name]})["path"])

    manifest = json.loads(resolve("manifest.json").read_text())
    folder.mkdir()
    files = {}
    for layer in ("ink", "lines", "contour", "grain"):
        name = layer + ".png"
        target = folder / name
        shutil.copyfile(resolve(name), target)
        with target.open("rb") as f:
            actual = hashlib.file_digest(f, "sha256").hexdigest()
        if actual != manifest["hashes"][name]:
            raise SystemExit("Digest mismatch for " + name)
        files[name] = actual
    (folder / "layers.json").write_text(
        json.dumps({"schema_version": 1, "hashes": files}, indent=2)
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "destination", type=Path, help="New directory with an existing parent"
    )
    args = parser.parse_args()
    if args.destination.exists() or not args.destination.parent.is_dir():
        parser.error("Choose a new directory under an existing parent.")
    prepare()
    recipe = json.loads(Path(__file__).with_name("convert.json").read_text())
    job = run(
        "batch",
        {
            "schema_version": 1,
            "items": [
                recipe,
                recipe | {"preset": "clean_facade", "overrides": {"line_weight_px": 2}},
            ],
            "idempotency_key": "demo-tower-compare-v1",
        },
    )
    results = collect(job)
    export(results[0], args.destination)
    print(json.dumps(job | {"directory": str(args.destination), "variants": results}))


if __name__ == "__main__":
    main()
