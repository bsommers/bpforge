# Project state · 2027-01-02

Development preview on master in public bsommers/bpforge. Approved gallery renders are tracked. Personal inputs, workspace outputs and reference material remain local. The January 2 handoff verified the demo and 119 tests on macOS at implementation revision 43134bc. See [the checkpoint](CHECKPOINT.md) for portable setup and the next evaluation tasks.

## Evidence

- Inspected the Gemini export, all five original references and two additional local prompt, source and target triples. The large section JPEG also exists under spec/ with identical bytes. Source perspectives differ from target diagrams. The sample scripts never use target pixels to generate results.
- The [native workflow](https://github.com/bsommers/bpforge/actions/runs/52059842219) passed all four runners at 4021d93. The harness requires structure, product tests and lint. Evidence records live under .harness/evidence/. The bpforge skill passed quick_validate.
- On Apple Silicon CPython 3.13.18, the local 1080p experiment at 2a7ff39 measured p95 of 0.536 s for the dispenser and 0.643 s for the castle over 20 warm conversions each. Peak process RSS was 329 MiB. Both images informed tuning. This is exploratory evidence only.
- Manual review showed the bright roll initially disappeared. The uniform-background branch recovered its outline. A regression test distinguishes bright clouds from a uniform backdrop. Review the remaining cast shadow and distant terrain before final art.

## Current coverage and gaps

- Ink and section layers, preset controls and mask overlays work. Automatic masks are heuristic. Held-out ground truth, segmentation accuracy, color-managed profiles, authored floor paths and protected corner tests are outstanding.
- CLI and MCP share typed inputs. SQLite records item status and source fingerprints. No distributed queue, cache, worker sandbox, persistent artifact quota or guaranteed orphan cleanup. Use trusted local inputs. The [security requirements](SECURITY.md) describe intended protections beyond this preview.
- Still and motion composition support detail bubbles, normalized callouts, basic title and label, plain subtitles, VTT and silent MP4. Full hatch control, protected-region text layout, font coverage and portable packaged projects remain open.
- Next prioritize crash recovery, storage limits, labeled evaluation and visual QA before release. Phase 09 remains open. Windows work follows the current POSIX matrix. No publishing or deployment beyond the authorized private Git pushes.

## Queue reliability update

The worker supervises an isolated Python process per queued item, renews leases, rejects stale completions and enforces a 15-minute deadline. Matching completed work within an ordered batch can be reused. A real subprocess exit, timeouts, cancellation and duplicate items are covered by tests. Process separation is not a security sandbox. A crash after publishing files but before the SQLite commit can still leave unreferenced output.

At c687858 all 84 tests passed locally and [the four native CI jobs passed](https://github.com/bsommers/bpforge/actions/runs/52060324568). A 1080p worker smoke test produced 90 frames over 3 seconds. CI reported deprecated action runtimes, so the workflow now pins Node 24 action revisions. GitHub hosts the private code and generated fixture tests only. Local sample art and benchmark outputs remain outside Git.

The example pipeline now exercises two-variant submission, bounded polling, URI resolution, a fresh export directory and file digest verification. HyperFrames interoperability is documented at the asset level only. Browser rendering has not been verified.

## Fleet and synthetic studies

The pinned 3a7d3b4 revision passed 86 product tests, lint, formatting and demo rendering on three independently addressed machines via the Linux relay, including a verified Git bundle for the second Linux host. Remote harness executables were unavailable. These results precede the palette additions. Synthetic v1 contains 70 pairs with seven regression palettes per case. The holdout remains separate. No model training, ground-truth accuracy measurement or release approval is implied.

## Session handoff · 2026-12-27

See [CHECKPOINT](CHECKPOINT.md) for the verified 556133d fleet results, companion repository revisions, local data boundary and next work.

## Phase 09 studio masks · 2026-12-27

Replayed all nine dev recipes after auditing 770 corpus files. Neutral studio backgrounds now use local contrast and top-edge connectivity to follow smooth shadows. The foliage rule protects cream surfaces after visual review caught excess drumhead texture. Some guitar shadow noise remains. No training or holdout tuning occurred.

Across four generated scenes with known masks, IoU ranged from 0.9949 to 0.9981, background leakage stayed below 0.17% and tip recall was 100%. Three of these scenes missed the IoU target before the change. Independent real-world accuracy remains open. On the Mac, 20 warm 1080p runs per development image measured p95 of 0.496 s and 0.604 s respectively for dispenser and castle. Peak process RSS reached 380 MiB. The historical 329 MiB measurement came from an earlier revision under separate conditions.

At d26c15d Monster, om1 and bigmac each passed 103 tests through the relay. External codex-harness was unavailable on om1 and bigmac. Local harness structure, product and lint passed. See [native checks](https://github.com/bsommers/bpforge/actions/runs/52115657504).

The additional mixed-batch regression injects ENOSPC during manifest publication in the inline child entry point. It verifies cleanup, preservation of earlier output, successful later rendering of the same variant, partial status and idempotent resubmission. SQLite remains writable in this experiment. Whole-volume exhaustion and abrupt death after publication remain open.

The private showcase on the original Mac contains eleven subjects in seven styles. All 77 HTTP responses matched local PNGs. The [examples guide](EXAMPLES.md) includes regeneration and local serving instructions. The session service ends at logout. The static page works offline.

The user authorized including the rendered showcase in the repository before it became public. The root README links to a GitHub Markdown gallery, and examples/gallery/index.html switches styles offline. The 77 approved plates are an exception to local-only artifact storage. Source images, generated datasets and intermediate masks remain local.

## Structure-guided gallery

Vision review identified regions for eleven subjects. High global sensitivity picked up grain on the tape dispenser and guitar. The reviewed recipes use local recovery, connected-pixel filtering and thinner base strokes. All 77 baseline PNGs reproduced byte for byte before the gallery refresh. The interactive gallery compares 77 guided plates with these originals. The parallel-strand fixture tests weak-edge separation, and blank regions produce no recovered strokes. The controls cannot recover absent evidence or guarantee the right number of strings. Independent visual assessment remains open.
