# Examples and expected results

Run commands from the checkout root after `uv sync --locked`. The examples use generated shapes and no private fixtures. CLI examples send the inner request object directly. For MCP use the same data inside arguments.request.

## 1. Render a tower in one command

```sh
uv run python examples/demo.py
```

[demo.py](../examples/demo.py) generates a transparent tower and a binary architecture mask. It reads [convert.json](../examples/convert.json), calls convert and passes the ink URI to plate. Open the returned path. The upper window should glow amber, the terrain should be speckled and the sky should be empty except for the grid and titles. The demo preserves conflicting user files.

## 2. Check a mask before a large batch

```sh
uv run bpforge masks --request examples/convert.json
uv run bpforge schema convert
echo '{"schema_version":1,"input_uri":"input://local/demo.png","architecture":"input://local/demo-building.png","overrides":{"stipple_density":0}}' |
  uv run bpforge convert --request -
```

Use resolve or MCP resources/read on overlay.png. Confirm that the spire is within the subject and the slope is terrain. In the last response the grain layer should be empty. Compare the result with the demo ink before changing line weight. Do not edit generated files in place.

## 3. Produce an annotated clip

This shell example uses the demo to obtain a real URI. It needs no jq. Run a worker in another terminal first with `uv run bpforge worker`.

```sh
uv run python - <<'PY'
import json, subprocess
from pathlib import Path

def call(name, payload):
    data = subprocess.check_output(
        ["bpforge", name, "--request", "-"],
        input=json.dumps(payload), text=True
    )
    return json.loads(data)

recipe = json.loads(Path("examples/convert.json").read_text())
ink = call("convert", recipe)["artifacts"]["ink.png"]
region = call("select", {
    "schema_version": 1, "diagram_uri": ink, "bbox": [0.43, 0.19, 0.57, 0.32]
})
scene = {
    "schema_version": 1, "diagram_uri": ink, "title": "Watchtower",
    "duration_ms": 3000, "fps": 30, "drift": True,
    "highlights": [{"mask_uri": region["artifacts"]["selection.png"],
                    "start_ms": 0, "end_ms": 2500}],
    "cues": [{"start_ms": 500, "end_ms": 2500, "text": "The upper window"}]
}
print(call("plate", scene | {"frame": 30}))
print(call("animate", scene))
PY
```

The first line of output contains preview.png. The second contains job_id. Poll using the returned ID.

```sh
echo '{"job_id":"REPLACE_WITH_JOB_ID"}' | uv run bpforge status --request -
```

On success inspect items[0].result.artifacts. Expect a silent 90-frame MP4, a WebVTT sidecar and a frame-zero preview. The preview inside the queued result may differ from the selected frame at one second.

## 4. Run an unattended comparison

Keep the worker running. In a second terminal run

```sh
uv run python examples/pipeline.py .artifacts/tower-export
```

The [pipeline](../examples/pipeline.py) generates demo inputs, submits two variants, uses a stable key and polls with bounded backoff. It validates terminal item states and follows pagination. It copies only the first variant's ink, contour, grain and lines to a **new** directory and verifies their SHA-256 hashes against the manifest. Treat layers.json as the completion marker. The JSON result retains both variant URIs.

Use another destination for a repeat. The parent must exist, so run the first example before using .artifacts/ as parent. A changed recipe needs a new key. A timeout retains the job for inspection. This example never cancels unrelated work.

## 5. Exercise a failure without writing output

```sh
echo '{"schema_version":1,"input_uri":"input://local/demo.png","overrides":{"dot_px":0}}' |
  uv run bpforge convert --dry-run --request -
```

Expect exit 2, ERR_INVALID and field overrides.dot_px. Set it to 1 and repeat. The valid result confirms the schema only. Run convert without --dry-run to exercise the file reader.

## Further examples

For the locally supplied tape dispenser and castle, see [the sample guide](USAGE.md). For the full set of named tools use `uv run bpforge schema`. For a direct MCP request and server launch see [automation](AUTOMATION.md).

## Browse the private plate collection

[Browse all 77 plates](../examples/gallery/README.md) on GitHub. For the interactive version open `examples/gallery/index.html` from a checkout. Use **Original edges** to compare each plate with the baseline. **View settings** opens the reviewed regions and controls. No server or source images are required.

To regenerate on the original Mac with both prompt photos and the frozen v1 dev corpus, run the generator once into a fresh .artifacts/showcase directory.

```sh
uv run --locked python scripts/showcase.py
uv run --locked python -m http.server 8765 --bind 127.0.0.1 --directory .artifacts/showcase
```

Open <http://127.0.0.1:8765/> or open .artifacts/showcase/index.html directly. Select a paper style to switch all eleven subjects together. Open any plate at full size. Keep the source photos and development corpus local. If the session service is already running, skip the server command. Stop that service with `launchctl remove local.bpforge.showcase`.

## Check a newly cloned workspace

After the [demo](../examples/demo.py), run the following in the same directory.

```sh
uv run --offline --locked bpforge schema convert
uv run --offline --locked bpforge convert --dry-run --request examples/convert.json
uv run --offline --locked bpforge masks --request examples/convert.json
```

The first command describes request fields. The second checks the recipe shape. The third reads the generated inputs and produces mask diagnostics. If schema validation passes but the last command cannot find the image, check the working directory and the demo output before changing the recipe.
