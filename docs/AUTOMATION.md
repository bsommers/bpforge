# Automating bpforge

## CLI contract

Use one trusted workspace per operator. Run uv sync --locked once. Start commands there with `uv run --offline --locked bpforge`. The working directory determines inputs/, .artifacts/ and the queue. The input URI input://local/subdir/photo.jpg refers to inputs/subdir/photo.jpg. Absolute paths, symlinks, traversal and network URIs are rejected. Do not allow untrusted clients to set the CLI request filename. Send JSON over stdin instead.

```sh
uv run bpforge schema
uv run bpforge schema batch
uv run bpforge convert --dry-run --request examples/convert.json
cat examples/convert.json | uv run bpforge convert --request -
```

Schema and dry runs perform no image reads. Dry runs check the request model only. Runtime validation still checks paths, image dimensions, subtitle contents and artwork registration. Use one JSON object up to 1 MiB. stdout carries one result. Parse it before interpreting the exit code. Argument syntax failures use stderr. Exit 0 means the operation succeeded, including job acceptance. Exit 2 means invalid request or usage. Exit 1 means processing failed. Large binary assets stay out of JSON. Local resolve accepts a URI and returns a workspace-relative path.

## MCP over stdio

After syncing, configure the client to launch the following process. Replace the absolute directory. Adapt the outer configuration key to your client.

```json
{
  "mcpServers": {
    "bpforge": {
      "command": "uv",
      "args": ["--directory", "/absolute/path/to/bpforge", "run", "--offline", "--locked", "bpforge", "mcp"]
    }
  }
}
```

Use tools/list for live input schemas. Each tool takes one argument named request. For example, after running the demo, send this tools/call parameter object.

```json
{
  "name": "convert_image_to_diagram",
  "arguments": {
    "request": {
      "schema_version": 1,
      "input_uri": "input://local/demo.png",
      "architecture": "input://local/demo-building.png"
    }
  }
}
```

Handle JSON-RPC errors, tool isError and structuredContent.error. On success read structuredContent.artifacts. Request image bytes explicitly with resources/read using a returned diagram://artifacts/ URI. Read diagram://presets/clean_facade for settings or diagram://jobs/{job_id}/manifest for all results. Use prompts/get with batch_convert_with_qa for the sample review workflow. MCP has no remote listener and does not start a worker.

## Durable jobs

In a separate process run `uv run bpforge worker`. Keep one worker per workspace initially. For a controlled test, worker --once claims at most one item from the entire queue. Create batch.json with the following content after running the demo.

```json
{
  "schema_version": 1,
  "idempotency_key": "tower-study-v1",
  "items": [
    {"schema_version": 1, "input_uri": "input://local/demo.png", "seed": 42},
    {"schema_version": 1, "input_uri": "input://local/demo.png", "preset": "clean_facade"}
  ]
}
```

1. Submit with batch or submit_batch_diagrams. Use annotate-batch or submit_batch_annotations for scene items, with video true for MP4. Keep batches homogeneous. Limits are 100 items per request and 200 unfinished items per workspace.
2. Persist the job_id. Retry an uncertain batch submission with the same key and identical payload. A changed input or recipe can cause ERR_CONFLICT. For retry-safe video use a one-item annotation batch. Keep source files unchanged until completion.
3. Send `{"job_id":"REPLACE"}` to status or get_batch_status. Poll queued or running work with bounded backoff, for example 1, 2, 4 then 8 seconds. On timeout return the ID and check the worker before resubmitting. Add cursor from next_cursor until null.
4. Terminal states are succeeded, partial, failed and cancelled. Preserve item index and inspect every result. Use a new key and failed items only for a partial retry. Cancel with cancel or cancel_batch_job and the job ID. Finished results remain available.
5. Each queued item runs in a separate process with a 15-minute deadline. A healthy supervisor renews its 60-second claim every two seconds. Inspect attempt and lease_until (Unix seconds) for progress. A crashed supervisor leaves a claim for up to 60 seconds. Restart the worker in the same workspace. The queue retries an expired claim once. Monitor disk space and quarantine unexpected inputs. Use reviewed local data until resource isolation and quotas are complete.

## Error handling

| Code | Response |
|---|---|
| ERR_INVALID | Inspect field and message, compare with schema and repair the request. |
| ERR_ACCESS | Verify workspace, URI and regular file. Never retry against another root automatically. |
| ERR_LIMIT, ERR_DECODE | Check format, single-frame encoding, 32 MiB, 8192 px per side and 24 MP limits. |
| ERR_MASK_EMPTY | Inspect overlay and correct masks or provide a box. |
| ERR_LAYOUT | Shorten captions, increase canvas width or remove competing labels. |
| ERR_CONFLICT | Compare payload and input digests before choosing a new key. |
| ERR_QUEUE_FULL, ERR_IO, ERR_TIMEOUT | Check worker health and storage. Retry only with a bounded policy. |
| ERR_WORKER | Inspect the input and worker environment before resubmission. |
| ERR_ENCODER | Check the bundled FFmpeg executable and output disk. |

Keep artifacts, originals and prompt text out of CI logs. No automatic cleanup, tenant separation, hosted API or remote storage is provided.

## Vision-guided conversion

Request the MCP prompt `preserve_visible_structure` from a vision-capable client. The calling agent identifies visible parts from the authorized image and preview, compares baseline ink, proposes named regions, then inspects the result. If the client lacks vision, supply reviewed regions directly. See the [request example](USAGE.md#preserve-fine-structure). The same fields work in masks, convert and batch. A part label documents intent. Geometry, direction and strength control recovery. The renderer uses local image gradients and never sends images to a model. Ordinary CLI conversions do not run a vision agent.

## Agent handoff across machines

Record the Git revision, schema version, permitted request file, working directory convention, input fingerprints and last completed operation in the private project record. For batches include the original job ID and idempotency key. On the next machine inspect [the checkpoint](CHECKPOINT.md), sync the lock and run the generated demo. Confirm the original workspace is available before resolving an old URI or polling an existing job. If the workspace is missing, report that dependency explicitly. Avoid submitting a replacement job until the first outcome is known.
