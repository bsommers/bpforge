# Proposed v1 contracts

CON-001 Preserve documented public behavior. This document describes target v1 behavior. Use [automation](AUTOMATION.md) and bpforge schema for the implemented subset. Requests reject unknown keys. Readers tolerate additive response fields. Breaking changes require approval.

## Shared conversion request

Illustrative request for a future local file in inputs/

```json
{
  "schema_version": 1,
  "input_uri": "input://local/hill.jpg",
  "preset": "aerial_monument",
  "overrides": {"line_weight_px": 3, "stipple_density": 60},
  "seed": 42,
  "output_format": "png"
}
```

Resolve defaults, then preset, then validated overrides. Record the result. Default aerial_monument uses perspective_3d (source projection), edge_sensitivity 55, simplification 40, stipple_density 65, shadow_cutoff 15, anchor_strength 75 (all integers 0–100), arch_threshold 0.5 (0.1–0.9), line_weight_px 3 (1–10), dot_px 1 (1–5), unsigned 32-bit seed 0. Pixel controls refer to native ink size. dense_foliage_cliff raises density to 80, clean_facade sets it to 0, cross_section_foundation selects cross_section_2d and 5 px line weight. Reject mode conflicts. Separate include_blueprint_bg from ink export.

Crop is integer [x,y,width,height] in oriented source pixels. Imported masks are binary grayscale PNGs matching the full oriented source. Apply the same crop to all. Subject bounds all classes, architecture wins overlap, remaining subject becomes terrain. Reject holes in required data, empty subject and mismatched sizes. Openings subtract terrain. Explicit paths can cross openings.

Use normalized coordinates on cropped art for selections, canvas coordinates for titles. Origin upper left, y down, [0,1] maps to image edges. Reject nonfinite, self-intersecting or zero-area polygons. One saved fit and camera transform maps art to canvas. Scene stores canvas size, diagram URI, titles, ordered highlights (unique id, polygon or mask URI, start_ms, end_ms, fade_ms), cues (start_ms, end_ms, text), fps and duration_ms. Intervals are half-open. Reject overlapping cues and out-of-range times. Frame n samples 1000n/fps ms while less than duration_ms. Clamp each fade to half its interval and use smoothstep. Zero fade switches immediately.

## Adapters

Proposed CLI uses uv run bpforge with subcommands below. Accept JSON via --request, emit JSON on stdout, diagnostics on stderr. Exit 0 on successful operation including queue acceptance, 2 on invalid request, 1 on execution failure. Job state conveys asynchronous outcomes.

| CLI | MCP tool | Request → result |
|---|---|---|
| presets | list_style_presets | empty → versioned defaults |
| masks | preview_segmentation_masks | conversion request → masks, overlay and warnings |
| convert | convert_image_to_diagram | conversion request → ink and manifest URIs |
| select | generate_highlight_mask | diagram URI and polygon, point or box → candidate mask URI or needs_review |
| plate | render_annotated_diagram | scene and frame index → PNG URI |
| animate | render_diagram_animation | scene → job ID and preview when ready |
| batch | submit_batch_diagrams | ordered conversion requests or local manifest URI → job ID |
| annotate-batch | submit_batch_annotations | ordered scenes or local manifest URI → job ID |
| status | get_batch_status | job ID and optional cursor → counts, state, next cursor and up to 50 item results |
| cancel | cancel_batch_job | job ID → current state and cancellation flag |

Serve read-only diagram://presets/{name}, diagram://jobs/{id}/manifest and diagram://artifacts/{id}/{asset_id}. Resolve opaque IDs through a registry. Provide batch_convert_with_qa as a reusable sample-first MCP prompt. Thumbnails require opt-in. Keep stdio stdout protocol-only.

Return warnings plus result or error with code, field, retryable and safe message. Distinguish ERR_INVALID, ERR_ACCESS, ERR_LIMIT, ERR_DECODE, ERR_MASK_EMPTY, ERR_LAYOUT, ERR_CONFLICT, ERR_QUEUE_FULL, ERR_TIMEOUT, ERR_ENCODER and ERR_IO. Retry only transient failures. Manifests preserve order, input digest, resolved settings, transforms, backend and font versions, timings, attempts, status, errors and artifact digests. Retry failed items as a new submission referencing the prior job.

## Optional photographic detail controls

Conversion overrides accept bridge_gaps (boolean, default true), detail_recovery (integer 0–100, default 0) and detail_min_pixels (integer 1–512, default 12). The optional top-level structure array accepts up to 32 regions. Each has a nonblank part label of at most 80 characters, a normalized cropped box [left, top, right, bottom] of positive extent, optional direction (any by default, vertical or horizontal) and recovery (integer 0–100, default 75). A zero recovery contributes nothing. Overlaps use the highest applicable strength. Explicit regions can recover strokes in automatically classified terrain. Subject, openings and imported architecture always bound recovery. Section requests reject regions and positive detail_recovery. Box outlines are preview annotations only. Recovered one-pixel strokes enter lines.png before the ink union. Manifest recipes retain supplied guidance.
