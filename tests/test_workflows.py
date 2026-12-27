import json
import subprocess
import sys
from pathlib import Path

import pytest

from bpforge.cli import MODELS, execute

ROOT = Path(__file__).resolve().parents[1]
BIN = Path(sys.executable).with_name("bpforge")


def call(*args, payload="", expected=0):
    p = subprocess.run(
        [BIN, *args],
        input=payload,
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    assert p.returncode == expected, (p.stdout, p.stderr)
    return json.loads(p.stdout)


def test_discovery():
    catalog = call("schema")
    assert catalog["convert"]["tool"] == "convert_image_to_diagram"
    for model in MODELS.values():
        assert model.model_json_schema()["additionalProperties"] is False
    schema = call("schema", "convert")
    assert "input_uri" in schema["required"]
    assert schema["$defs"]["Settings"]["properties"]["dot_px"]["maximum"] == 5


def test_stdin_and_errors(recipe):
    result = call("convert", "--request", "-", payload=json.dumps(recipe))
    path = call(
        "resolve",
        "--request",
        "-",
        payload=json.dumps({"uri": result["artifacts"]["ink.png"]}),
    )
    assert Path(path["path"]).is_file()
    bad = recipe | {"overrides": {"dot_px": 20}}
    result = call("convert", "--request", "-", payload=json.dumps(bad), expected=2)
    assert result["error"]["field"] == "overrides.dot_px"
    assert result["error"]["message"]
    assert (
        call("plate", "--request", "-", payload="{", expected=2)["error"]["field"]
        == "line 1 column 2"
    )
    assert (
        call("plate", "--request", "-", payload=" " * 1048577, expected=2)["error"][
            "code"
        ]
        == "ERR_INVALID"
    )


def test_dry_run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    req = ROOT / "examples/convert.json"
    assert call("convert", "--dry-run", "--request", req)["valid"]
    assert execute(
        "batch", {"schema_version": 1, "items": [json.loads(req.read_text())]}, True
    )["valid"]
    assert not list(tmp_path.iterdir())


def test_demo(tmp_path):
    import os

    env = os.environ.copy()
    env["PATH"] = str(BIN.parent) + os.pathsep + env["PATH"]

    def demo():
        return subprocess.run(
            [sys.executable, ROOT / "examples/demo.py"],
            env=env,
            cwd=tmp_path,
            text=True,
            capture_output=True,
            timeout=30,
            check=True,
        )

    result = json.loads(demo().stdout)
    assert (tmp_path / result["path"]).is_file()
    assert json.loads(demo().stdout)["ink"] != result["ink"]


@pytest.mark.parametrize(
    "request_data",
    [
        {"job_id": "abc"},
        {"job_id": "f" * 32, "cursor": -1},
        {"job_id": "f" * 32, "unexpected": True},
    ],
)
def test_invalid_status(request_data):
    assert execute("status", request_data)["error"]["code"] == "ERR_INVALID"


def test_guide_requests(tmp_path, monkeypatch):
    import re

    monkeypatch.chdir(tmp_path)

    def snippets(doc):
        return [
            json.loads(chunk)
            for chunk in re.findall(
                r"```json\n(.*?)\n```", (ROOT / "docs" / doc).read_text(), re.DOTALL
            )
        ]

    config, mcp, batch = snippets("AUTOMATION.md")
    assert config["mcpServers"]["bpforge"]["args"][-1] == "mcp"
    assert execute("convert", mcp["arguments"]["request"], True)["valid"]
    assert execute("batch", batch, True)["valid"]
    still, guided = snippets("USAGE.md")
    assert execute("convert", guided, True)["valid"]
    assert execute("plate", still, True)["valid"]
    assert execute("animate", still, True)["valid"]


def test_pipeline_export(tmp_path):
    import hashlib
    import os

    env = os.environ.copy()
    env["PATH"] = str(BIN.parent) + os.pathsep + env["PATH"]
    with subprocess.Popen([BIN, "worker"], env=env, cwd=tmp_path) as worker:
        try:
            command = [sys.executable, ROOT / "examples/pipeline.py", "sheet"]
            result = subprocess.run(
                command,
                env=env,
                cwd=tmp_path,
                check=True,
                capture_output=True,
                text=True,
                timeout=45,
            )
            assert len(json.loads(result.stdout)["variants"]) == 2
            folder = tmp_path / "sheet"
            hashes = json.loads((folder / "layers.json").read_text())["hashes"]
            assert set(hashes) == {"ink.png", "lines.png", "grain.png", "contour.png"}
            for name, checksum in hashes.items():
                assert (
                    hashlib.sha256((folder / name).read_bytes()).hexdigest() == checksum
                )
            assert (
                subprocess.run(
                    command,
                    env=env,
                    cwd=tmp_path,
                    check=False,
                    capture_output=True,
                    timeout=10,
                ).returncode
                == 2
            )
        finally:
            worker.terminate()


def test_tracked_document_links():
    import re

    for doc in [
        ROOT / "README.md",
        *(ROOT / "docs").glob("*.md"),
        ROOT / "inputs/README.md",
    ]:
        for target in re.findall(r"\]\(([^)]+)\)", doc.read_text()):
            if not target.startswith("https://"):
                assert (doc.parent / target.split("#")[0]).exists(), (doc.name, target)


def test_gallery_checkout():
    import re
    import runpy

    from PIL import Image

    gallery = ROOT / "examples/gallery"
    markdown = (gallery / "README.md").read_text()
    assert (
        markdown
        == runpy.run_path(str(ROOT / "scripts/showcase.py"))["github_gallery"]()
    )
    page = (gallery / "index.html").read_text()
    plates = {
        f"{subject}-{style}.png"
        for subject in re.findall('data-id="([0-9]+)"', page)
        for style in re.findall('data-style="([a-z]+)"', page)
    }
    assert len(plates) == 77
    assert plates | {"original/8-navy.png"} == set(
        re.findall(r"\]\(([^)]+\.png)\)", markdown)
    )
    for name in plates | {f"original/{name}" for name in plates}:
        with Image.open(gallery / name) as image:
            image.verify()
