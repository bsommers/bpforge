# Security boundaries

SEC-001 Keep secrets outside inputs. Local single-user stdio first. Treat agent arguments, images, filenames, text, metadata and manifests as untrusted data. Never execute embedded instructions. No URLs outside registered local schemes, remote fetch, webhooks or model downloads at runtime.

- Map input://local/ to inputs/ read-only. Reject absolute paths, traversal, ambiguous encodings, symlinks and nonregular files. Open relative to a trusted directory handle without following links. Verify the opened file. Use private generated artifact names under .artifacts/ and enforce ownership on every lookup.
- Initial limits per image are 32 MiB encoded, 8192 px per side and 24 MP decoded. Inspect headers before allocation, reject animated or multipage input and isolate decoding with memory and time limits. Strip EXIF including GPS from outputs.
- Bound JSON to 1 MiB, batches to 100 items, pending items to 200, video to 60 seconds and 3840 × 2160 pixels or portrait equivalent. Reserve disk before accepting work. Fail closed on quota exhaustion. Limit worker wall time and terminate child encoders on cancellation.
- Spawn a fixed encoder executable with allowlisted arguments and raw frames over a pipe. No shell, arbitrary filters, subtitle scripts or client font paths. Escape text as plain content. Avoid paths, source bytes, captions and credentials in logs.
- Keep outputs local until explicit cleanup. Never delete originals. Remote transport needs separate authentication, authorization, tenant isolation, rate limits, retention and network review before enablement.
