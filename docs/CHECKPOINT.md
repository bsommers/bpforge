---
status: in_progress
next: "uv sync --locked && uv run --locked python -m pytest -q"
date: 2027-01-02
---

# Session checkpoint · Blueprint Forge and build farm

**Status:** IN PROGRESS — development preview. Resume at Phase 09 evaluation. No active implementation session needs reattaching.

## Start here

Read [INDEX](INDEX.md), [STATE](STATE.md) and [the build plan](PLAN.md). Check git status -sb before editing. From an updated checkout of master run

```sh
uv sync --locked
uv run --offline --locked python -m pytest -q
uv run --offline --locked python examples/demo.py
```

When codex-harness is on PATH also run uv run --locked codex-harness verify. Preserve required checks. Commit and push between verified phases. Keep tools, skills and human and agent guides current.

## Resume on a new workstation

Use Git and uv with Python 3.13. From a directory that does not already contain a bpforge checkout run

```sh
git clone https://github.com/bsommers/bpforge.git
cd bpforge
git status -sb
git log -1 --oneline
uv sync --locked --python 3.13
uv run --offline --locked python examples/demo.py
uv run --offline --locked bpforge schema convert
```

Open the returned preview path. Compare the [gallery](../examples/gallery/README.md) or open examples/gallery/index.html offline. To work on an existing checkout, inspect uncommitted changes before switching to master and pulling with --ff-only. Never reset someone else's work.

The January 2 checkpoint used implementation 43134bc. The generated tower produced both ink and a preview. All 119 product tests passed on macOS. CI checks Linux and macOS on Intel and ARM. The [verification guide](VERIFICATION.md) lists the gates. A development preview makes no guarantee of release readiness.

## Which state moves with you?

| Need | Source of truth |
|---|---|
| Source, schemas, tests, examples and documentation | Git master |
| A new render | [User guide](USAGE.md) and [examples](EXAMPLES.md) |
| A local batch, source photograph or artifact URI | Original workspace or a coordinated private restore following [the system guide](SYSTEM.md) |
| An agent integration | [Automation](AUTOMATION.md) and the checked-in bpforge skill |
| Farm workflow, placement or receipt | Authorized manager and its private operator handbook |

Blueprint Forge runs independently of the farm. The farm's Linux and Apple silicon smoke tests check their execution environments. They do not establish product correctness. The approved wheel recipe has its own source pin. Keep that pin independent of documentation merges. Do not copy service credentials, build history or private topology into this public project.

## Next work

1. Phase 09 now has a studio mask regression suite and a reproducible [development comparison](VERIFICATION.md). The original Mac has nine comparison panels in .artifacts/phase09-reviewed/. Preserve the frozen corpus. Use only dev for tuning.
2. Mixed-batch manifest exhaustion is covered. Next exercise SQLite write failures and orphan recovery after publication. Continue reviewing residual guitar shadows and distant terrain. Independent labeled real photos and human review are still needed for accuracy claims.
3. Keep HyperFrames optional via [layer export](INTEROP.md). Browser-side rendering is untested.

## Local assets

The original Mac retains inputs/, raw-spec/, spec/ and .artifacts/. A fresh clone supplies the synthetic tower demo and tests. The private corpus has 43 train, 9 dev, 9 test and 9 holdout cases, 490 regression plates and 770 verified files. Keep families together. No training or holdout tuning was performed. See [corpus instructions](CORPUS.md). Never commit private photos, generated datasets, live inventory or machine credentials.
