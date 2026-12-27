# Implementation architecture

The Python package has two entry points for clients and a third for background processing. All share the same request models and workspace. The CLI, local MCP server and worker can be started independently.

```mermaid
flowchart TD
    Human[Terminal or pipeline] --> CLI[CLI]
    Agent[Agent] --> MCP[MCP stdio]
    MCP --> Dispatch[Validate and dispatch]
    CLI --> Dispatch
    Dispatch -->|sync| Render[Conversion or composition]
    Dispatch -->|async| DB[(SQLite queue)]
    DB <--> Worker[Worker supervisor]
    Worker --> Item[Short-lived process]
    Item --> Render
    Input[Local inputs] --> Render
    Render -->|video frames| Encoder[FFmpeg]
    Encoder --> Store[Artifact directory]
    Render --> Store
    Store -->|resolve| CLI
    Store -->|resources/read| MCP
```

## Boundaries in the source tree

| Code | Responsibility | Change it when |
|---|---|---|
| [domain.py](../src/bpforge/domain.py) | Strict Pydantic models, defaults, preset resolution and failures | Adding a conversion control or error |
| [requests.py](../src/bpforge/requests.py) and [cli.py](../src/bpforge/cli.py) | Operation registry, wire models, schema discovery, CLI and MCP dispatch | Adding a capability that should be available to both clients |
| [storage.py](../src/bpforge/storage.py) | Input URI handling, bounded reads, still decoding, artifact staging and manifests | Adding an input format or output type |
| [imaging.py](../src/bpforge/imaging.py) | Registered masks, architecture edges, contours and stippling | Changing how ink is made |
| [selection.py](../src/bpforge/selection.py) | Normalized boxes, polygons and enclosed-cell selection | Changing how a region is identified |
| [scene.py](../src/bpforge/scene.py), [drafting.py](../src/bpforge/drafting.py) and [subtitles.py](../src/bpforge/subtitles.py) | Scene validation, time sampling, layer placement, text, detail circles and encoding | Changing editorial presentation |
| [jobs.py](../src/bpforge/jobs.py) and [item.py](../src/bpforge/item.py) | Claims, leases, child processes, result publication and recovery | Changing scheduling or execution isolation |

## Data flow and invariants

1. A client submits an object. The shared registry maps command to tool, input model and help. MCP wraps the object in request. The CLI reads a JSON file or stdin. The dispatcher validates before selecting synchronous execution or queue submission. External subtitles resolve into cues before queueing.
2. The reader opens each path component under inputs/ with no-follow protection. Pillow handles orientation. Grayscale binary masks must match the oriented image. One integer crop applies to source and masks. The subject excludes fully transparent pixels. Supplied architecture takes precedence over automatic classification. Openings are removed from terrain and architecture.
3. For opaque photos without masks, a top-edge connected-region heuristic proposes background. Color and local texture suggest terrain. Uncertain classifications produce warnings. Review and replace masks when needed. No model weights are loaded.
4. The ink renderer applies bilateral smoothing and Canny edges, closes gaps and thickens lines. The section preset uses mask boundaries. A distance transform defines interior border strokes. Long edges can anchor terrain. A seeded random field is compared with a brightness-dependent coverage map. Grain excludes line and contour pixels. The final binary union is lines OR grain OR contour.
5. Transparent ink supplies alpha for plate colors. The compositor fits art to the canvas, transforms callouts with the art and keeps labels fixed. Timing uses milliseconds, half-open intervals and the zero-based sample 1000 × frame / fps. The same frame function feeds PNG preview and the FFmpeg pipe. Presentation antialiasing never modifies the original binary ink.
6. Outputs are staged on the destination filesystem. Each manifest records hashes for its companion files. Renaming the staged directory exposes the complete result. A job commit is separate from this filesystem operation. A crash between the two can leave an orphan, so artifact presence alone is insufficient evidence of job success.

## State and concurrency

Submission binds an optional key to ordered serialized requests, source fingerprints and video mode. Keys are workspace-wide. A replay can conflict if explicit defaults or source contents change. Files are rechecked at worker read time. A prior successful matching row in the same batch may supply an artifact set to later rows. Each original position still has a result.

SQLite BEGIN IMMEDIATE serializes claims. No transaction is held throughout rendering. Each claim has a unique token, attempt count and lease. The parent checks ownership during long renders, kills the process group on cancellation or deadline, and accepts completion only for the active unexpired token. Cancellation and stale tokens cannot overwrite a terminal row. See [system operations](SYSTEM.md) for recovery.

## Extension rules

Add the schema and dispatcher together, then exercise the installed command and MCP tool against the same fixture. Keep defaults explicit in manifests. Test invalid input, interrupted output and repeatability before tuning quality. Re-run the native matrix when changing image, font or encoder dependencies.

Future work includes stage caching, stronger decoding isolation, quota admission, orphan reconciliation and a held-out quality corpus. A distributed queue or hosted backend would need a separate security design. The [HyperFrames handoff](INTEROP.md) uses files to keep browser rendering outside the core.
