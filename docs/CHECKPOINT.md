---
status: in_progress
next: "uv sync --locked && uv run --locked python -m pytest -q"
date: 2026-12-27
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

## Verified implementation revisions

| Repository | Revision | Evidence |
|---|---|---|
| bpforge | 556133d | 95 tests on Monster and through Monster on om1 and bigmac. [Four native CI runners passed](https://github.com/bsommers/bpforge/actions/runs/52063419818). The Mac harness passed. Farm hosts lacked the external harness. |
| [AI-Dev-Build](https://github.com/bsommers/ai-dev-build) | d4385c8 | 21 tests and relay interface check. Single entry point for inventory, capability planning and registration. |
| [Build Relay](https://github.com/bsommers/build-relay) | 8ac420b | 15 tests. Linux user service enabled and active. Pinned bpforge wheel job 798270a7ff5f425ca0cdd898aa735a6b succeeded. |

The fleet recipe pins the tested application commit. A documentation checkpoint does not require repinning. On Monster, check ai-dev-build doctor and systemctl --user status build-relay-agent. Refresh with ai-dev-build refresh --remote when stale. Last healthy snapshot had three hosts, 16 VMs and 247 registered tools. VM internals remain unverified. Use scripts/verify-bpforge from the AI-Dev-Build checkout with an approved full SHA matching the local bpforge HEAD. This relays a Git bundle to the two authorized hosts. Direct private cloning failed on om1. An intermittent SSH outage recovered. Do not forward credentials.

All three projects have local MCP registrations and skills on Monster. RepoGraph was refreshed, ontology identifiers validated read-only and a Tier 4 snapshot exported locally. Keep the relay running. No permanent om1 installation yet. Windows, FreeBSD and macOS agents are future work. Keep Build Relay private pending history review because earlier commits contain deployment details. Settings and source pins live outside Git.

## Next work

1. Phase 09 now has a studio mask regression suite and a reproducible [development comparison](VERIFICATION.md). The original Mac has nine comparison panels in .artifacts/phase09-reviewed/. Preserve the frozen corpus. Use only dev for tuning.
2. Mixed-batch manifest exhaustion is covered. Next exercise SQLite write failures and orphan recovery after publication. Continue reviewing residual guitar shadows and distant terrain. Independent labeled real photos and human review are still needed for accuracy claims.
3. Keep HyperFrames optional via [layer export](INTEROP.md). Browser-side rendering is untested.

## Local assets

The original Mac retains inputs/, raw-spec/, spec/ and .artifacts/. A fresh clone supplies the synthetic tower demo and tests. The private corpus has 43 train, 9 dev, 9 test and 9 holdout cases, 490 regression plates and 770 verified files. Keep families together. No training or holdout tuning was performed. See [corpus instructions](CORPUS.md). Never commit private photos, generated datasets, live inventory or machine credentials.
