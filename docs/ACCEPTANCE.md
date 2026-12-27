# Acceptance register

The harness maps AC-001 through AC-008 to shared checks. A green run proves the executed assertions only. Consult [state](STATE.md) for open qualitative and operational criteria.

AC-001 FR-001 · Inventory documents exist, local links resolve and all five images are accounted for.

AC-002 CON-001 · Plan dependencies validate, each phase maps to a check and failure case.

AC-003 FR-002, NFR-001 · Identical decoded ink on replay, binary alpha, zero ink outside subject, union equals layers, increasing coverage across three brightness bands. Density zero removes grain only. Reject corrupt input and wrong mask size without output.

AC-004 FR-002 · On labeled fixtures report subject IoU, thin-feature recall and leakage separately. Require ≥0.90 median subject IoU and all marked spire tips retained or flagged for review. Reimport corrections and verify exact exclusion.

AC-005 FR-006, SEC-001 · Run real stdio client and CLI on same request. Match ink hashes. Mix valid, corrupt and duplicate items, kill worker after write, replay key, change payload, cancel twice. Assert ordered outcomes and one commit per item. Reject traversal, symlinks, oversize and queue overflow.

AC-006 FR-003 · Synthetic section retains both arch rows, detached tower and stepped apex. No dots in voids. Reject interior mode without supplied geometry.

AC-007 FR-004, NFR-003 · Inspect 16:9, 4:3 and portrait frames. Selection landmarks within 1 px of expected transform. No glyph clipping or protected overlap. Long text triggers fallback or ERR_LAYOUT. Title change preserves ink hash.

AC-008 FR-005 · At 30 fps an 8 s scene yields 240 frames. A cue at [1500,7500) appears on frames 45–224 only. Check all frame rates, sidecar round trip and stable grain. Kill encoder and assert no published clip.

AC-009 NFR-001–003 · Record environment, performance distribution, peak memory and human review per verification protocol. Simulate disk exhaustion and resume mixed batch offline.

AC-010 FR-006 · Compare optional backend with baseline on same split. Verify explicit fallback or actionable unavailable error when dependency is absent.

