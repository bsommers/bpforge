# Decision record · proposed baseline

| Decision | Reason and cost |
|---|---|
| D01 Blueprint Forge, internal bpforge, uv with Python 3.13 | Matches the source naming and project tooling. Pin a local interpreter for reproducibility. Recheck image library wheels before locking runtime packages. |
| D02 Editable masks before automatic segmentation | Gives a controllable quality baseline and offline fallback. Manual preparation costs time. Model weights add licensing, memory and reproducibility checks. |
| D03 Preserve photo viewpoint and require supplied section geometry | Reference views differ. A silhouette cannot establish hidden vaults. Authored paths require registration. |
| D04 Binary ink plus independent presentation layers | Resolves binary output versus glow, gradient and antialiasing. More files allow clean recomposition. Start with PNG. Evaluate hybrid SVG later for path editing and stipple size. |
| D05 One local package, shared CLI and MCP operations | Avoids divergent defaults. Separate network services would need additional compatibility and authentication tests. |
| D06 SQLite and a bounded worker before distributed queues | Durable local recovery without a broker. Single-host throughput must be measured. Defer shared HTTP, object storage and GPU pools. |
| D07 Millisecond cues and one frame evaluator | Avoids inconsistent seconds and milliseconds in the draft. Pin fonts and test layout independently of codecs. Defer alpha WebM until downstream compatibility is tested. |
| D08 Local originals and frozen evaluation splits | Protects source material and avoids tuning against tests. Synthetic fixtures keep clean checkouts verifiable. |
| D09 Reviewable selections | Point and box helpers return candidates. Defer language grounding until ambiguous selections and model provenance can be evaluated. |

## Implementation updates

- D10 Target CPython 3.13 on macOS 15 Intel and ARM64 plus Ubuntu 24.04 x86-64 and ARM64. Windows needs a safe alternative to directory-relative file descriptors and portable subprocess tests.
- D11 Use one validated request model per operation across terminal, stdin, JSON Schema and MCP. Keep artifact resolution local to the CLI. Run a separate durable worker so disconnects do not lose queued items.
- D12 Add a cream drafting style and magnified details from the two local prompt pairs. Preserve visible projection and label the sample plates as unscaled. Treat the pairs as development data because they influenced tuning.
- D13 Keep HyperFrames optional. Export registered transparent PNGs with verified hashes. A renderer-specific composition adapter should follow a demonstrated production need and a consumer-side render test.
