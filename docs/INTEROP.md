# HyperFrames and other compositors

**Recommendation** — Keep bpforge and HyperFrames independently installable. Share a small set of local files. The working export example is renderer-independent. A dedicated HyperFrames adapter is a proposal.

## What each project owns

bpforge owns source orientation, mask correction, feature extraction, deterministic stippling and transparent layers. Use its preview or MP4 for a fast review. Use HyperFrames when a production needs a reusable HTML composition, custom typography, scene changes or an editorial timeline spanning multiple illustrations. Its [composition guide](https://hyperframes.heygen.com/concepts/compositions) describes timed elements, sub-compositions and relative asset loading.

A coding agent can call bpforge via MCP for artwork and use the [HyperFrames local skills](https://hyperframes.heygen.com/guides/skills) in the video project. This keeps the browser toolchain outside the Python runtime. Do not start another server or transfer assets to a hosted service automatically.

## Handoff available today

1. Run the [comparison example](EXAMPLES.md) in the bpforge workspace. Review both variants, then use the exported first variant if suitable. For custom work, reuse the export function with the desired conversion result.
2. Copy the completed folder to the editor's asset directory. Use only relative paths in the destination. A diagram URI is meaningful only to the originating bpforge workspace.
3. Use ink.png as a single image or stack contour.png, grain.png and lines.png in one common rectangle. All four are registered. Apply one scale and translation to the group. Do not add the merged image on top of the component stack.
4. For a reveal, animate layer opacity while retaining the original grain. Keep captions, editorial framing and camera motion under one timeline owner. A baked clip already contains those effects when enabled.
5. Verify a start, middle and final frame in the destination project. Check dot stability, transparent edges, labels and registration. Run the destination's [lint checks](https://hyperframes.heygen.com/packages/lint). The repository tests the file export. It does not run a HyperFrames browser render.

## Proposed optional adapter

Only add this when repeated production work justifies it. Extend a separately versioned portable manifest with native dimensions, layer roles, safe relative paths, hashes, normalized selections and cues in integer milliseconds. Exclude source pixels outside selected deliverables, absolute paths and local job metadata. Convert time to seconds once at the HyperFrames boundary. Emit a reusable composition with locally scoped styles and editable titles. Keep scripts static, treat titles as plain text and avoid interpolating raw captions into HTML.

Require a pinned consumer version, example project, offline asset check, lint and rendered-frame comparison before advertising compatibility. The core CLI and MCP must remain usable without Node or a browser. Do not duplicate segmentation or queue logic in the adapter.
