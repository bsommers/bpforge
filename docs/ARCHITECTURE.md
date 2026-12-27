# Proposed architecture

Use a modular Python package under src/bpforge. Dependencies point inward. CLI and MCP call the same application functions. Domain types depend only on the standard library. Adapters implement ports owned by the application. Wire concrete dependencies in one composition module. Keep the renderer usable in a test without a database or server.

| Boundary | Responsibility and test seam |
|---|---|
| domain | Immutable recipe, scene, mask metadata, frame clock, transforms and job transitions. Test with tiny arrays and exact timestamps. |
| application | Validate and resolve requests, orchestrate preview, conversion and export. Inject image reader, segmenter, artifact store, queue, clock and encoder. |
| imaging | Pillow decode and orientation → NumPy luminance → OpenCV edge-preserving smoothing, multiscale edges, connected contours. Separate mask generation from ink. |
| composition | Rasterize paths and text with pinned fonts, evaluate layer order and camera per frame, composite in premultiplied alpha, stream frames to encoder. |
| infrastructure | Local filesystem, SQLite, process workers and FFmpeg. Replace with fakes for disk-full, timeout and crash tests. |
| adapters | CLI and MCP translate requests and responses only. Generate tool schemas from the same validated models. |

## Rendering

Start with supplied masks. Next use foreground seeds and local texture plus long straight edges to propose classes. Flag ambiguous regions. Keep semantic models behind the segmenter port and compare on held-out examples before adopting. Preserve untouched pixels outside corrections. Use a distance field for line width and hatch bands. Generate a seeded threshold field in art coordinates, compare against contrast-normalized terrain brightness and clip to terrain. Combine binary layers by OR and intersect with subject. Store uncropped source digest and transforms.

Cache by stage using content digest, upstream keys, relevant settings and implementation version. A new cue invalidates composition only. A new seed invalidates grain and downstream merges. Avoid mutable shared arrays. Write temporary assets on the destination volume, verify and atomically rename before committing the manifest. Readers see committed records only. Reconcile orphan files on restart.

## Jobs and recovery

Run a separate local worker so jobs survive stdio disconnect. Start with one CPU process, bounded native threads and a SQLite transaction per claim. Snapshot immutable inputs under quota. Uniquely bind caller and idempotency_key to canonical ordered input digests and resolved request. Identical replay returns the job, changed content returns ERR_CONFLICT. Deduplicate successful artifacts without losing repeated list positions.

Items go queued → running → succeeded, failed or cancelled. Renew expiring leases with attempt tokens. Requeue expired leases once, reject stale commits and mark exhausted items failed. Cancellation prevents new claims, checks between stages and frames, retains completed results and wins against uncommitted work. Repeated cancellation is safe. Terminal jobs are cancelled if cancellation took effect, otherwise succeeded, partial or failed according to item counts. Pollable counts must sum to submitted size.

Log local job IDs, stage duration, queue depth, cache hits, peak RSS and error codes. No outbound telemetry. Use a shared service only after measured queue contention justifies the additional deployment and recovery tests.
