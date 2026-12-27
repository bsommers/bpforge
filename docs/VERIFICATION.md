# Verification

After uv sync --locked, run these checks from the repository root.

```sh
uv run --offline --locked python -m pytest -q
uv run --offline --locked ruff check src tests examples scripts
uv run --offline --locked ruff format --check src tests examples scripts
uv run --offline --locked codex-harness validate
uv run --offline --locked codex-harness verify
```

The last two commands require codex-harness on PATH. The harness requires structure, product tests and lint. The native CI matrix runs the product tests, lint and formatting independently on macOS 15 and Ubuntu 24.04, both x86-64 and ARM64. Test inputs are generated in temporary workspaces. No secrets, sample photos or network requests are required after dependency installation.

Run uv run python scripts/benchmark.py with the two local development photos for the 1080p timing experiment. Results replace .artifacts/benchmark.json. The first run per case includes filesystem and codec effects in a shared process. Peak RSS covers the whole experiment. Never count missing local samples as a successful benchmark.

## Image intake

Keep originals in [inputs/](../inputs/README.md). For loose files inventory relative ID, content digest, format, oriented dimensions, scene family, lighting, intended use and permission status locally. Assign whole scene families to dev, test or bench before tuning. Keep crops, re-encodes and adjacent frames together. Deduplicate by digest and inspect similar views manually. Freeze a versioned local manifest in .artifacts/ with split, crop, masks, landmarks and expected exclusions. Record exclusions and reasons. If too few independent scenes exist, report exploratory results only.

Use dev for preset changes. Reserve test for frozen comparisons. Review a contact sheet of source, masks, ink, navy composite and previous baseline at presentation size and 100%. Score roof continuity, open apertures, readable terrain depth, background cleanliness and callout legibility from 0 (broken) to 2 (clear), marking irrelevant dimensions explicitly. Require no zero and record reviewer, rationale and changes. Move any test example used for tuning into dev and replace it before the next evaluation.

## Repeatability and performance

Use generated, redistributable fixtures for mandatory tests. Keep local image reports private. Compare the same digest list, seed, preset and environment across revisions. Record CPU, RAM, OS, Python, lock digest, backend, thread count and revision. For bench use fixed aspect-fit 1080p canvases, one worker, one cold run and 20 warm uncached conversions per case. Include decode through durable PNG write. Report cold time, median, nearest-rank p95, peak RSS, failures and batch throughput separately. Run full-resolution stress cases separately. Block promotion on NFR-002 failure or unexplained visual regression.

## Review a mask change

On the machine holding the frozen corpus, choose a new output directory for each run.

```sh
uv run --locked python scripts/compare_dev.py .artifacts/synthetic-v1 .artifacts/review-01
```

Read panels left to right as source, approximate style reference, frozen ink and current ink. Only the source enters conversion. The script checks development image hashes before rendering and publishes the directory after all cases succeed. It rejects existing destinations and paths inside the corpus. The JSON array on stdout and in changes.json maps each ID to its panel, warnings and counts of added and removed nontransparent pixels. Unchanged refers to ink coverage only. These counts locate changes for inspection. The style reference lacks pixel registration and cannot establish segmentation accuracy.

Run `uv run --locked python -m pytest tests/test_subject.py -q` on any checkout for generated masks with known truth. The cases measure subject intersection over union, the fraction of background falsely included and recall on a one-pixel tip.
