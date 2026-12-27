# Installation and operations

## Supported environment

Use a POSIX workspace on local disk with uv and CPython 3.13. CI exercises macOS 15 on Intel and Apple Silicon and Ubuntu 24.04 on x86-64 and ARM64. Other Linux distributions, older macOS and Windows are unverified. The current reader relies on directory-relative file descriptors and no-follow flags. The supervisor uses process groups. Windows needs equivalent filesystem and process controls before support.

Run from the checkout root. The first sync can download Python, dependencies and build tools. Source builds on Intel macOS may need the native compiler, Rust and OpenSSL toolchain. A GPU, web browser, cloud credentials and a separately managed database are unnecessary. The locked imageio-ffmpeg distribution provides the encoder on the tested hosts.

```sh
uv sync --locked --python 3.13
uv run --offline --locked bpforge --version
uv run --offline --locked bpforge presets
uv run --offline --locked python examples/demo.py
```

A healthy smoke test returns a local path to a watchtower on a navy grid with an amber upper window. If the shell cannot find bpforge, use uv run from the project. If the script cannot import its package, repeat locked sync. For an isolated job workspace, invoke the absolute path to the installed .venv/bin/bpforge with that workspace as the process working directory.

## Process model

| Process | Lifecycle | Responsibilities |
|---|---|---|
| CLI | One invocation | Read one JSON request, validate it and return JSON |
| MCP | One local stdio session per client | Serve typed tools, prompts and read-only resources |
| Worker | Start independently and keep alive for bulk work | Claim one item at a time, supervise rendering, update queue state |
| Item process | One queued operation | Check source fingerprints, render layers or a scene |
| FFmpeg | One video export | Encode streamed RGB frames to silent H.264 MP4 |

For interactive conversion a worker is unnecessary. For durable jobs, launch `uv run --offline --locked bpforge worker` under the same user with the same working directory. Do not point multiple unrelated operators at one workspace. Start with one worker. A second worker increases memory use and can render duplicate rows concurrently.

For a service manager use the absolute executable and explicit working directory, restart on failure and capture stderr. For a controlled drain, stop new submissions and poll outstanding IDs to completion before stopping the worker. An idle worker sleeps between claims. worker --once returns a JSON claimed flag. The job status contains success or failure. A successful worker exit alone says nothing about the render.

## Storage and privacy

| Path | Ownership and handling |
|---|---|
| inputs/ | Local source images, masks and subtitle files. Renderers read them. The demo creates its own named pair. |
| .artifacts/queue.sqlite | Job IDs, keys, requests, input digests, attempts and results. Captions can be present as plain text. |
| .artifacts/&lt;id&gt;/ | Generated assets and manifest. URI resolution is local to the workspace. |
| .harness/evidence/ | Local engineering verification reports |
| uv.lock | Committed dependency versions. Re-sync after a checkout change. |

Keep the workspace private and use a separate OS account or isolated environment for untrusted input. The worker process boundary limits crash propagation. It does not restrict network or filesystem privileges. Interactive renders run in the caller. Source overlays may contain the photo. Treat masks, logs, filenames, queues and manifests as potentially confidential. No automatic cleanup runs. Check available memory and disk before large batches. Resource limits in SECURITY are design targets wherever they exceed documented behavior.

## Recovery and maintenance

- **Queued with no progress.** Confirm both processes use the same working directory and virtual environment. Start a worker. Inspect an item with status before retrying.
- **Worker interrupted.** Restart it. The next claim requeues expired work once. A second expiry produces ERR_TIMEOUT. An item timeout or renderer crash may need a new submission. Inspect the actual item result first.
- **Disk full.** Pause submissions, stop workers after draining when possible, preserve source data and back up the queue and referenced artifact directories together. Restore free space outside active jobs. Check manifests before retiring any output. Deleting a referenced directory breaks its URI.
- **Backup and restore.** Quiesce writers and copy the whole private workspace, including SQLite auxiliary files, original inputs and lockfile. Restore into a separate root, sync the corresponding revision and verify a known status, a resolved PNG hash and one new demo before switching clients.
- **Upgrade.** Record the commit and uv.lock digest, take a backup and run the [verification procedure](VERIFICATION.md). Queue migrations are not automated. For incompatible versions use a new workspace. Roll back with the matching workspace snapshot.

No inbound port is needed. Do not expose the local server as a shared HTTP service. See [automation](AUTOMATION.md) for the stdio configuration, request limits and job lifecycle.
