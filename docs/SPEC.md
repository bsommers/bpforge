# Blueprint Forge · product specification

A documentary illustrator should be able to isolate a landmark, tune how stone and foliage read, and deliver both clean ink and a finished blueprint plate. An agent should be able to inspect the same intermediate work, apply an approved treatment across a folder and recover individual failures.

FR-001 · How to read the references
--------------------

| Evidence | What to reproduce | What to avoid |
|---|---|---|
| Source (`image-1.jpg`) | Keep the spire, repeated buttresses, wooded slope and visible stone boundaries. Exclude the distant fields, water and sky. | The portrait capture includes a large dark lower border. Warn and offer a crop. Never assume all dark pixels are empty. |
| Perspective (`image-0.jpg`) | Long roof ridges, narrow open windows, fine irregular grain, strong vertical retaining walls and sparse curved approach lines | Tracing every brick or leaf, solid white roofs, automatic invention of missing walls |
| Callout (`image-2.jpg`) | Local amber patch on the left ledge below the church, luminous edge, readable adjacent white strokes, two short caption lines above | Tinting the whole hill or baking text into the ink |
| Section (`image-3.jpg`) and large capture (`3rd-ref-cross-section-elevation-rendering.jpeg`) | Stepped skyline, two rows of open arches, bright grain near the cut, thinning toward a level datum, detached lower-right structure, fine hatch below the datum and in selected voids | Filling vaults, dropping small intentional components or copying screen skew, black bars and compression artifacts |

These are style references. Camera angles, silhouette and framing differ. Never score the source against the plate by pixel subtraction. Keep the source viewpoint. Label user-drawn additions separately in provenance. No survey accuracy, inferred floor plans or automatic reconstruction of hidden rooms.

FR-002 · From photo to ink
--------------------

1. Decode one still JPEG, PNG, WebP or TIFF, orient it, convert to sRGB and show a crop preview. Keep original dimensions after orientation unless cropped. Warn below 1024 px on the long edge. Preserve source alpha as a hard exclusion where zero.
2. Preview subject, architecture and terrain as separate masks and a color overlay. Offer automatic suggestions, allow import of corrected masks and protect narrow spires and detached structures. Show uncertain areas for correction. A user can bypass automation entirely.
3. Smooth masonry before tracing. Join short collinear gaps and retain negative space between windows. On terrain, map local brightness to seeded dots with sparse shadows and brighter clusters. Preserve long ledges, shoreline and ramparts on an independent contour layer. Suppress grain immediately under ink. Never despeckle intentional dots.
4. Export separate line, grain and contour PNGs and their binary union. Default ink is opaque white on transparent black, with black paper or inverted black ink on white or transparent available. No intermediate alpha in ink. Inspect against navy and white mattes. Keep all effects in the plate.

FR-003 · Section and elevation
--------------------

Accept a registered elevation drawing or authored subject, terrain and opening masks plus optional paths for floors, arches and detached details. Require supplied section evidence for interior cuts. A photo alone can yield an explicitly labeled exterior silhouette only. Simplify the outer profile while preserving marked corners, holes and components. Render a 5 px outer stroke at 1080p and finer interior paths. Fade grain toward a user-set horizontal datum. Keep openings free of grain. Allow independent hatch masks for voids, exterior band and below datum.

FR-004 · Compose and revise
--------------------

Default to a 1920 × 1080 canvas with aspect-preserving fit, adjustable placement and a 5% text margin. Support portrait and 4:3 layouts. Stack navy radial wash (#0B2A4A to #051324), cyan grid at 15%, optional 45° hatching, ink, named callouts, titles and cues. Section plates default to four white square registration marks inset 4%. All framing switches are independent.

Draw one or more polygons or import masks. Default to an 80% amber fill (#FF9D2E to #FFB84D), optional internal hatch and 18 px glow at 1080p. Allow ink above fill. Keep glow separate. Show a keyframe before bulk rendering. Offer a point or box as a selection aid with a reviewable mask. Never silently select a historical feature by guesswork.

Provide right-aligned serif kicker, subtitle and headline, bottom-center title and lower-left view label. Use a licensed, pinned font with measured glyph bounds. Wrap captions to two lines of white sans on tight dark per-line backplates. Prefer top for perspective and bottom for sections. Try the opposite safe slot on collision with titles or a protected region, then flag overflow for editing. Never truncate.

FR-005 · Motion and handoff
--------------------

Support still PNG, editable layer directory with JSON scene and manifest, and silent H.264 MP4 at 24, 30 or 60 fps. Provide SRT, WebVTT or inline cues, optional burn-in and a separately usable subtitle sidecar. Fade callouts over 500 ms by default. Optional gentle glow pulse and camera drift from 1× to 1.08× move art and selections together while typography stays fixed. Reuse one ink render across frames. Preview and export use the same frame evaluator.

FR-006 · Agent workflow
--------------------

List presets → inspect masks on representative samples → adjust or replace masks → review stills → submit a bounded batch → poll or cancel → collect artifacts and retry failures. Support both conversion and annotation batches. No agent needs raw image bytes in a tool response. See [contracts](CONTRACTS.md).

## Quality targets

NFR-001 Repeat offline with fixed inputs, seed, dependencies, fonts and backend. Compare decoded ink pixels on the same platform. Compare decoded video frames with tolerance.
NFR-002 Target CPU p95 ≤30 s for one warm 1080p conversion and ≤2 GiB peak worker RSS on the recorded reference host. Measure before enabling parallel defaults.
NFR-003 A title edit must reuse ink. A cancelled or interrupted export must never expose a partial deliverable.

Release scope runs through Phase 09. Optional extensions in Phase 10 require separate evidence. A GUI, generative view synthesis, audio production and publishing are outside this build.

## Drafting sheets

The local dispenser and castle pairs add cream gridded paper, blue linework and labeled circular detail views. A detail is a registered crop from the same image. Supplied photographs do not justify invented dimensions, plans, elevations or scales. The current sample plates explicitly identify themselves as unscaled photo studies.
