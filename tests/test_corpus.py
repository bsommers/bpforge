import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/corpus.py"


def sheets(root):
    for i, split in enumerate(("train", "dev", "test", "holdout")):
        folder = root / "inputs" / "synthetic" / split / f"group{i}"
        folder.mkdir(parents=True)
        meta = {
            "split": split,
            "subjects": ["<script>test</script>"],
            "style": "vellum",
            "source_prompt": "camera",
            "target_prompt": "render",
        }
        (folder / "metadata.json").write_text(json.dumps(meta))
        for j, stem in enumerate(["source", "target"]):
            image = Image.new("RGB", (144, 144), "white")
            ImageDraw.Draw(image).rectangle(
                (12, 12, 115, 119), fill=(30 + i * 20, 50 + j * 40, 80)
            )
            image.save(folder / (stem + ".png"))


def pack(root, *args):
    return subprocess.run(
        [sys.executable, SCRIPT, "dataset", *args],
        cwd=root,
        capture_output=True,
        text=True,
        timeout=35,
        check=False,
    )


@pytest.mark.parametrize("include", [True, False])
def test_package(tmp_path, include):
    sheets(tmp_path)
    if not include:
        (tmp_path / "inputs/synthetic/holdout/group3/metadata.json").write_text(
            "invalid"
        )
    p = pack(tmp_path, *(["--include-holdout"] if include else []))
    assert p.returncode == 0, p.stderr
    data = json.loads(p.stdout)
    out = tmp_path / "dataset"
    assert (out / "holdout").exists() == include
    assert data["plates"] == (28 if include else 21)
    for split in data["subjects"]:
        row = json.loads((out / split / "manifest.jsonl").read_text())
        page = (out / split / "index.html").read_text()
        assert "<script>" not in page and "&lt;script&gt;" in page
        for name, digest in row["hashes"].items():
            assert (
                hashlib.sha256(
                    (out / split / row["id"] / name).read_bytes()
                ).hexdigest()
                == digest
            )
    assert pack(tmp_path).returncode != 0


@pytest.mark.parametrize("failure", ["duplicate", "family", "grid", "split", "source"])
def test_reject_bad_dataset(tmp_path, failure):
    sheets(tmp_path)
    root = tmp_path / "inputs/synthetic"
    dev = root / "dev/group1"
    if failure == "duplicate":
        (dev / "source.png").write_bytes(
            (root / "train/group0/source.png").read_bytes()
        )
    elif failure == "family":
        dev.rename(dev.with_name("group0"))
    elif failure == "source":
        (dev / "source.png").write_bytes(b"bad")
    else:
        path = dev / "metadata.json"
        meta = json.loads(path.read_text())
        if failure == "grid":
            meta["subjects"].append("another")
        else:
            meta["split"] = "train"
        path.write_text(json.dumps(meta))
    assert pack(tmp_path).returncode != 0
    assert not (tmp_path / "dataset").exists()


def test_audit_detects_modified_asset(tmp_path):
    sheets(tmp_path)
    assert pack(tmp_path).returncode == 0
    root = tmp_path / "dataset"
    cmd = [sys.executable, SCRIPT.with_name("audit_corpus.py"), root]
    result = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=10)
    assert json.loads(result.stdout)["verified_files"] == 33
    (root / "train/group0/01/blue.png").write_bytes(b"changed")
    result = subprocess.run(
        cmd, capture_output=True, text=True, check=False, timeout=10
    )
    assert result.returncode and "checksum mismatch" in result.stderr


def test_compare_dev(tmp_path):
    sheets(tmp_path)
    assert pack(tmp_path, "--include-holdout").returncode == 0
    dataset = tmp_path / "dataset"
    (dataset / "holdout/manifest.jsonl").write_text("unreadable")

    def review(dest):
        return subprocess.run(
            [sys.executable, SCRIPT.with_name("compare_dev.py"), dataset, dest],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=35,
            check=False,
        )

    out = tmp_path / "review"
    result = review(out)
    assert result.returncode == 0, result.stderr
    [row] = json.loads((out / "changes.json").read_text())
    assert row["unchanged"] and row["added"] == row["removed"] == 0
    assert (out / row["panel"]).exists()
    assert review(out).returncode != 0
    alias = tmp_path / "alias"
    alias.symlink_to(dataset, target_is_directory=True)
    assert review(alias / "nested").returncode != 0
    (dataset / "dev" / row["id"] / "ink.png").write_bytes(b"bad")
    failed = tmp_path / "failed"
    assert "baseline changed" in review(failed).stderr
    assert not failed.exists()
