# Build plan

The phases M01 and M02 are the existing harness milestones. M03 and later phases are proposed implementation slices. Register each with its required executable checks before starting it. Keep structure required. Stop a slice on failed acceptance, unapproved contract changes or unsafe input handling.

M01 Discovery
--------------------

No dependencies

Check AC-001 inventory, reference analysis and baseline

Stop on missing source or unresolved reference.

M02 Design
--------------------

Dependencies — M01

Check AC-002 contracts, decision record, fixture policy and dependency review

Stop on unresolved geometry assumptions.

M03 First usable ink
--------------------

Dependencies — M02 and design approval

Check AC-003 package CLI, decode one masked photo, export layers, union and manifest. Add synthetic fixture tests first.

Stop on alpha leak or irreproducible grain.

M04 Assisted conversion
--------------------

Dependencies — M03

Check AC-004 inspect and correct masks, tune presets, compare against manual baseline

Stop on silent loss of narrow landmarks.

M05 Agent and bulk workflow
--------------------

Dependencies — M03

Check AC-005 stdio tools, worker, manifests and recovery integration tests using supplied masks first. Integrate M04 previews when ready.

Stop on duplicate commit, unsafe path or lost completed item.

M06 Section plates
--------------------

Dependencies — M03

Check AC-006 authored openings, paths, datum and section CLI fixture

Stop on fabricated interior or lost opening.

M07 Editorial stills
--------------------

Dependencies — M04, M05, M06

Check AC-007 both modes, overlays, selection preview, typography, layer pack and MCP batch stills

Stop on misregistration or clipped captions.

M08 Motion
--------------------

Dependencies — M07

Check AC-008 frame evaluation, cue import, sidecars, MP4 and batch clips

Stop on timing drift or orphan encoder.

Phase 09 Release evaluation
--------------------

Dependencies — M08

Check AC-009 clean offline replay, held-out review, stress and benchmark report

Stop on missing evidence or unmet release target.

Phase 10 Optional extensions
--------------------

Dependencies — Phase 09

Check AC-010 evaluate one capability at a time

Stop on quality regression, licensing gap or new trust boundary without review.


## Integration sequence

The critical dependency is M03 → longest of M04/M05/M06 → M07 → M08 → Phase 09. Stabilize mask coordinates and manifest fixtures in M03 before splitting work. M04 owns segmentation, M05 owns job storage and transport, M06 owns geometry. Coordinate shared schema changes centrally.

First demonstration uses a generated tower with two apertures and a sloping brightness ramp. Render from supplied masks twice, change only density, compare layer hashes and composite on navy. Then repeat with a development photo. Defer model selection until this isolates rendering errors from classification errors.
