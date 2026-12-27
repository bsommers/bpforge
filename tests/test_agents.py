import json
import subprocess
import sys
from pathlib import Path

import pytest

from bpforge.cli import TOOLS, execute
from bpforge.jobs import db, work
from bpforge.storage import artifact


def submit(items, key="a"):
    return execute(
        "batch", {"schema_version": 1, "idempotency_key": key, "items": items}
    )


def test_mixed(recipe):
    Path("inputs/bad").write_bytes(b"bad")
    items = [recipe, recipe | {"input_uri": "input://local/bad"}, recipe]
    job = submit(items)
    assert submit(items) == job
    assert submit([recipe])["error"]["code"] == "ERR_CONFLICT"
    assert work() and work() and work() and not work()
    got = execute("status", job)
    assert got["state"] == "partial"
    assert got["counts"] == {"succeeded": 2, "failed": 1}
    assert got["items"][1]["result"]["error"]["code"] == "ERR_DECODE"
    assert execute("cancel", job) == got


def test_changed(recipe):
    job = submit([recipe])
    Path("inputs/photo.png").write_bytes(b"changed")
    assert work()
    assert (
        execute("status", job)["items"][0]["result"]["error"]["code"] == "ERR_CONFLICT"
    )


def test_queue(recipe):
    job = submit([recipe] * 100)
    submit([recipe] * 100, "b")
    assert submit([recipe], "c")["error"]["code"] == "ERR_QUEUE_FULL"
    assert execute("status", job)["next_cursor"] == 50
    assert execute("status", job | {"cursor": 50})["next_cursor"] is None
    assert execute("cancel", job) == execute("cancel", job)
    assert execute("status", job)["counts"] == {"cancelled": 100}


def test_lease(recipe):
    job = submit([recipe, recipe])
    with db() as c:
        c.execute("UPDATE items SET state='running',expires=0,attempt=idx+1")
    assert work() and not work()
    assert execute("status", job)["counts"] == {"succeeded": 1, "failed": 1}


def test_worker_disconnect(recipe):
    job = submit([recipe])
    subprocess.run(
        [sys.executable, "-c", "from bpforge.jobs import work; assert work()"],
        check=True,
        timeout=20,
    )
    assert execute("status", job)["state"] == "succeeded"


@pytest.mark.parametrize("cmd", ["animate", "annotate-batch"])
def test_queued_scene(scene, cmd):
    job = execute(
        cmd, scene if cmd == "animate" else {"schema_version": 1, "items": [scene]}
    )
    assert work()
    result = execute("status", job)["items"][0]["result"]
    assert ("clip.mp4" in result["artifacts"]) == (cmd == "animate")


def cli(command, recipe):
    Path("request.json").write_text(json.dumps(recipe))
    return subprocess.run(
        [
            sys.executable,
            "-c",
            "from bpforge.cli import main;raise SystemExit(main())",
            command,
            "--request",
            "request.json",
        ],
        text=True,
        check=False,
        capture_output=True,
        timeout=20,
    )


def test_cli_errors(recipe):
    for data, code in [({}, 2), (recipe | {"input_uri": "file:///etc/passwd"}, 1)]:
        p = cli("convert", data)
        assert p.returncode == code
        assert "error" in json.loads(p.stdout)


def test_stdio(recipe):
    recipe = recipe | {
        "structure": [{"part": "spire", "box": [0.43, 0, 0.57, 0.45]}],
        "overrides": {"bridge_gaps": False},
    }
    p = cli("convert", recipe)
    assert p.returncode == 0

    def hashes(result):
        return json.loads(artifact(result["artifacts"]["manifest.json"]).read_text())[
            "hashes"
        ]

    messages = [
        {
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "test", "version": "1"},
            },
        },
        {"method": "notifications/initialized"},
        {"id": 2, "method": "tools/list", "params": {}},
        {
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "convert_image_to_diagram",
                "arguments": {"request": recipe},
            },
        },
    ]
    messages.extend(
        [
            {
                "id": 4,
                "method": "resources/read",
                "params": {"uri": "diagram://presets/clean_facade"},
            },
            {"id": 5, "method": "prompts/list", "params": {}},
            {
                "id": 6,
                "method": "resources/read",
                "params": {"uri": json.loads(p.stdout)["artifacts"]["ink.png"]},
            },
            {
                "id": 7,
                "method": "tools/call",
                "params": {
                    "name": "submit_batch_diagrams",
                    "arguments": {"request": {"schema_version": 1, "items": [recipe]}},
                },
            },
        ]
    )
    messages.append(
        {
            "id": 8,
            "method": "prompts/get",
            "params": {"name": "preserve_visible_structure"},
        }
    )
    with subprocess.Popen(
        [sys.executable, "-c", "from bpforge.cli import serve;serve()"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as server:
        try:
            replies = []
            for m in messages:
                server.stdin.write(json.dumps({"jsonrpc": "2.0", **m}) + "\n")
                server.stdin.flush()
                if "id" in m:
                    import select

                    assert select.select([server.stdout], [], [], 20)[0]
                    replies.append(json.loads(server.stdout.readline())["result"])
            assert {t["name"] for t in replies[1]["tools"]} == set(TOOLS.values())
            schema = next(
                t["inputSchema"]
                for t in replies[1]["tools"]
                if t["name"] == "convert_image_to_diagram"
            )
            assert "input_uri" in json.dumps(schema)
            assert json.loads(replies[3]["contents"][0]["text"])["stipple_density"] == 0
            assert replies[4]["prompts"][0]["name"] == "batch_convert_with_qa"
            assert "structure" in schema["$defs"]["Conversion"]["properties"]
            assert "overlay.png" in replies[7]["messages"][0]["content"]["text"]
            assert replies[5]["contents"][0]["blob"].startswith("iVBOR")
            job = replies[6]["structuredContent"]
            assert work() and execute("status", job)["state"] == "succeeded"
            assert hashes(replies[2]["structuredContent"]) == hashes(
                json.loads(p.stdout)
            )
        finally:
            server.stdin.close()


@pytest.mark.parametrize(
    "shape",
    [{"bbox": [0.2, 0.3, 0.6, 0.7]}, {"polygon": [[0, 0], [0, 0.3], [0.4, 0.3]]}],
)
def test_selection(scene, shape):
    req = {"schema_version": 1, "diagram_uri": scene["diagram_uri"]} | shape
    mask = execute("select", req)["artifacts"]["selection.png"]
    data = scene | {
        "highlights": [{"mask_uri": mask, "start_ms": 0, "end_ms": 180, "fade_ms": 0}]
    }
    assert "preview.png" in execute("plate", data)["artifacts"]
    assert (
        execute("select", req | {"point": [0.1, 0.2]})["error"]["code"] == "ERR_INVALID"
    )


def test_point(scene):
    req = {"schema_version": 1, "diagram_uri": scene["diagram_uri"]}
    assert "artifacts" in execute("select", req | {"point": [0.15, 0.23]})
    assert (
        execute("select", req | {"point": [0, 0]})["error"]["code"] == "ERR_MASK_EMPTY"
    )


@pytest.mark.parametrize("header,sep", [("WEBVTT\n\n", "."), ("1\n", ",")])
def test_captions(scene, header, sep):
    path = Path("inputs/cues")
    path.write_text(header + f"00:00:00{sep}000 --> 00:00:00{sep}200\nCastle\nGate\n")
    data = scene | {"captions_uri": "input://local/cues"}
    out = execute("plate", data)
    assert "Castle Gate" in artifact(out["artifacts"]["captions.vtt"]).read_text()
    job = execute("animate", data)
    path.write_text("broken")
    assert work()
    assert execute("status", job)["state"] == "succeeded"
    assert execute("plate", data)["error"]["code"] == "ERR_INVALID"


def test_stale_claim(recipe):
    from bpforge.jobs import claim, complete, renew

    job = submit([recipe])
    old, _ = claim()
    assert renew(old)
    with db() as c:
        c.execute("UPDATE items SET expires=0")
    assert not renew(old)
    assert work()
    assert not complete(old, {"bad": "stale"})
    record = execute("status", job)["items"][0]
    assert record["attempt"] == 2 and record["state"] == "succeeded"


def test_worker_timeout(recipe):
    job = submit([recipe])
    assert work(timeout=0)
    item = execute("status", job)["items"][0]
    assert (
        item["state"] == "failed" and item["result"]["error"]["code"] == "ERR_TIMEOUT"
    )


def test_duplicate_result(recipe):
    job = submit([recipe, recipe])
    assert work() and work()
    a, b = execute("status", job)["items"]
    assert a["result"]["artifacts"] == b["result"]["artifacts"]


def test_cancel_claim(recipe):
    from bpforge.jobs import claim, complete, renew

    job = submit([recipe])
    token, _ = claim()
    execute("cancel", job)
    assert not renew(token) and not complete(token, {"bad": "stale"})
    assert execute("status", job)["state"] == "cancelled"


def test_worker_crash_and_recovery(recipe):
    from bpforge.jobs import claim

    job = submit([recipe])
    process = subprocess.run(
        [
            sys.executable,
            "-c",
            "from bpforge.jobs import claim; import os; claim(); os._exit(7)",
        ],
        check=False,
        timeout=15,
    )
    assert process.returncode == 7
    assert execute("status", job)["state"] == "running"
    assert claim() is None
    with db() as c:
        c.execute("UPDATE items SET expires=0")
    assert work()
    assert execute("status", job)["state"] == "succeeded"


def test_worker_once(recipe):
    job = submit([recipe])
    binary = Path(sys.executable).with_name("bpforge")
    for expected in (True, False):
        result = subprocess.run(
            [binary, "worker", "--once"],
            capture_output=True,
            check=True,
            text=True,
            timeout=20,
        )
        assert json.loads(result.stdout) == {"claimed": expected}
    assert execute("status", job)["state"] == "succeeded"


def test_batch_manifest_disk_full(recipe, monkeypatch):
    import errno

    from bpforge.item import render_item
    from bpforge.jobs import claim, complete
    from bpforge.storage import ROOT

    variant = recipe | {"openings": "input://local/openings.png"}
    job = submit([recipe, variant, variant])
    assert work()
    published = set(ROOT.iterdir())
    assert sum(p.is_dir() for p in published) == 1
    token, row = claim()

    def full(path, *args, **kwargs):
        assert path.name == "manifest.json"
        assert (path.parent / "ink.png").is_file()
        raise OSError(errno.ENOSPC, "no space left")

    # Run the child entry point inline to inject a late write failure.
    with monkeypatch.context() as patch:
        patch.setattr(Path, "write_text", full)
        failure = render_item(row)
    assert failure["error"]["code"] == "ERR_IO"
    assert complete(token, failure)
    assert set(ROOT.iterdir()) == published
    assert work() and not work()
    status = execute("status", job)
    assert status["state"] == "partial"
    first, failed, recovered = [item["result"] for item in status["items"]]
    assert failed == failure
    for result in (first, recovered):
        assert artifact(result["artifacts"]["ink.png"]).stat().st_size > 0
    assert sum(p.is_dir() for p in ROOT.iterdir()) == 2
    assert submit([recipe, variant, variant]) == job
    assert not work()
