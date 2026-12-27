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
            assert hashes(replies[2]["structuredContent"]) == hashes(
                json.loads(p.stdout)
            )
        finally:
            server.stdin.close()
