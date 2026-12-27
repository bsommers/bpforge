import argparse
import json
import sqlite3
import time
from pathlib import Path

from .domain import PRESETS, Conversion, Failure, Settings
from .imaging import convert
from .jobs import Batch, status, submit, work
from .scene import Scene, compose
from .storage import artifact

TOOLS = {
    "convert": "convert_image_to_diagram",
    "masks": "preview_segmentation_masks",
    "presets": "list_style_presets",
    "plate": "render_annotated_diagram",
    "animate": "render_diagram_animation",
    "batch": "submit_batch_diagrams",
    "annotate-batch": "submit_batch_annotations",
    "status": "get_batch_status",
    "cancel": "cancel_batch_job",
}


def execute(command, request):
    try:
        if (
            not isinstance(request, dict)
            or len(json.dumps(request, allow_nan=False)) > 1048576
        ):
            raise Failure("ERR_INVALID")
        if command == "presets":
            return {k: Settings(**v).model_dump() for k, v in PRESETS.items()}
        if command in ("status", "cancel"):
            if (
                not isinstance(request.get("job_id"), str)
                or type(request.get("cursor", 0)) != int
                or request.get("cursor", 0) < 0
            ):
                raise Failure("ERR_INVALID")
            return status(
                request["job_id"], command == "cancel", request.get("cursor", 0)
            )
        if command in ("convert", "masks"):
            return convert(Conversion(**request), command == "masks")
        if command == "plate":
            args = request.copy()
            frame = args.pop("frame", 0)
            if type(frame) != int:
                raise Failure("ERR_INVALID")
            return compose(Scene(**args), frame=frame)
        if command == "animate":
            return submit(Batch(schema_version=1, items=[Scene(**request)], video=True))
        batch = Batch(**request)
        if any(
            isinstance(i, Conversion) != (command == "batch") for i in batch.items
        ) or (command == "batch" and batch.video):
            raise Failure("ERR_INVALID")
        return submit(batch)
    except Failure as e:
        return e.result()
    except (ValueError, TypeError, RecursionError):
        return Failure("ERR_INVALID").result()
    except (sqlite3.Error, OSError):
        return Failure("ERR_IO").result()


def serve():
    from mcp.server.mcpserver import MCPServer

    app = MCPServer("bpforge")

    def bind(cmd):
        def run(request: dict) -> dict[str, object]:
            return execute(cmd, request)

        app.tool(
            name=TOOLS[cmd],
            structured_output=True,
            description="Local bpforge " + cmd + " operation with a v1 JSON request.",
        )(run)

    for command in TOOLS:
        bind(command)

    @app.resource("diagram://artifacts/{key}/{asset}")
    def fetch(key: str, asset: str) -> bytes:
        return artifact(f"diagram://artifacts/{key}/{asset}").read_bytes()

    app.run()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=[*TOOLS, "worker", "mcp"])
    parser.add_argument("--request", type=Path)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.command == "mcp":
        return serve()
    if args.command == "worker":
        while True:
            busy = work()
            if args.once:
                return
            if not busy:
                time.sleep(0.5)
    try:
        data = {}
        if args.request:
            with args.request.open("rb") as f:
                raw = f.read(1048577)
            if len(raw) > 1048576:
                raise ValueError()
            data = json.loads(raw)
        result = execute(args.command, data)
    except (ValueError, OSError, RecursionError):
        result = Failure("ERR_INVALID").result()
    print(json.dumps(result))
    if "error" in result:
        return 2 if result["error"]["code"] == "ERR_INVALID" else 1
