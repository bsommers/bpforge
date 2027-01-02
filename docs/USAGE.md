# From photograph to plate

## Start with a preview

Run the [demo](../README.md) first. It creates a pair of files that match [the example recipe](../examples/convert.json). Use the same working directory throughout.

```sh
uv run bpforge presets
uv run bpforge masks --request examples/convert.json
uv run bpforge convert --request examples/convert.json
```

Each operation returns JSON. Find the `overlay.png` URI in `artifacts`. Cyan marks architecture, orange marks terrain. Outside pixels retain the source appearance. To get a local path, replace the URI in this example with one from your response.

```sh
echo '{"uri":"diagram://artifacts/REPLACE/overlay.png"}' | uv run bpforge resolve --request -
```

Review boundaries at full size. Look for pale features disappearing into the sky and shadows included as subject. Open the transparent `ink.png` on a dark background. The other PNGs separate outlines, texture, architecture, openings and subject. The manifest records actual settings, source digests and artifact hashes.

## Tune a recipe

| Goal | Start here |
|---|---|
| Building and landscape | aerial_monument |
| More hillside texture | dense_foliage_cliff |
| Mechanical object or line drawing | clean_facade |
| Supplied architectural section | cross_section_foundation |

For your own image change input_uri and remove demo-specific masks. Set overrides such as `{"edge_sensitivity":65,"line_weight_px":2,"stipple_density":45}`. Raise sensitivity for more edges, reduce line weight for narrow windows and change seed to vary grain. Use `bpforge schema convert` for ranges. Default output is transparent white ink. For a separate black-on-white print use invert true and paper white. Scenes require transparent ink.

To correct a mask, save a binary grayscale PNG under inputs/ and set subject or architecture to its input URI. Use 255 for included pixels and 0 for excluded pixels. Match the oriented image size before crop. An optional crop uses [left, top, width, height] in pixels. For a section provide subject, architecture and openings masks. Mark vaults in openings. Set datum from 0 to 1 for the vertical terrain fade. This renderer does not reconstruct a section from a perspective photograph.

## Compose a still

Save this as scene.json and replace diagram_uri with the transparent ink URI from convert.

```json
{
  "schema_version": 1,
  "diagram_uri": "diagram://artifacts/REPLACE/ink.png",
  "style": "draft",
  "title": "Tower study",
  "label": "View 1",
  "details": [{"x": 0.5, "y": 0.26, "radius": 0.09, "label": "Upper window"}],
  "duration_ms": 3000,
  "fps": 30,
  "highlights": [{"polygon": [[0.43,0.19],[0.57,0.19],[0.57,0.32],[0.43,0.32]], "start_ms": 0, "end_ms": 2000}],
  "cues": [{"start_ms": 500, "end_ms": 2500, "text": "The upper window"}]
}
```

```sh
uv run bpforge plate --request scene.json
```

Add `"frame":30` to preview the highlight one second in. The default frame is zero, when fades start at zero opacity. Choose navy for white ink on blue. Up to three detail circles show enlarged regions of the same artwork. Coordinates refer to the cropped picture, from upper left (0,0) to lower right (1,1). Radius is relative to the shorter side.

For a reusable selection run select with schema_version, diagram_uri and exactly one of point [x,y], bbox [left,top,right,bottom] or polygon. A point selects an enclosed empty cell. Use a box if the boundary leaks. Check selection.png and substitute its mask_uri for polygon in the highlight. Reuse the same diagram URI.

## Export motion

Remove frame from scene.json. Start `uv run bpforge worker` in another terminal at the same root. Run `uv run bpforge animate --request scene.json`. Follow the job instructions in [automation](AUTOMATION.md). The item result contains clip.mp4, preview.png and captions.vtt when cues exist.

Instead of cues, captions_uri accepts a local plain UTF-8 SRT or WebVTT input. Use simple timestamps, no styling, no overlapping cues. Set burn_in false for sidecar only. Set drift true for gentle zoom. Check caption placement manually, especially with a label or detail bubbles.

## Local development references

With the two private prompt pairs in inputs/, run `uv run python scripts/samples.py`. It produces annotated drafting studies and updates .artifacts/prompt1-preview.png and .artifacts/prompt2-preview.png. The prompts and target sheets informed the preset choices. The script processes the source photos only. The generated detail views preserve the camera angle. No hidden orthographic views, measurements, handwritten labels or site plans are inferred.

Available scene styles are navy, blue, black, draft, tan, vellum and graphite. These are ink, paper and grid palettes. Vellum uses warm ivory and subdued gray-green ink. It does not simulate physical translucency. Use [the corpus guide](CORPUS.md) to compare styles.

## Preserve fine structure

Start with a baseline and inspect ink.png at native resolution. Use the same crop and seed while tuning. A missing subject silhouette needs a corrected subject mask. For closely spaced details inside the silhouette, try these controls in `overrides`.

| Control | Default | When to change it |
|---|---|---|
| bridge_gaps | true | Set false to keep small gaps between strings, window frames or railings. |
| line_weight_px | 3 | Try 1 for small images. Wide strokes can still merge after gap bridging is disabled. |
| edge_sensitivity | 55 | Raise toward 75 for weaker primary edges. |
| simplification | 40 | Lower toward 20 to smooth less before tracing. |
| detail_recovery | 0 | Raise to 40–70 to add thin strokes across architecture. Leave at zero to recover detail only in named regions. |
| detail_min_pixels | 12 | Increase to reject small fragments. Decrease for very short features. This counts connected pixels in the added pass only. |

For example, save this request for a harp with strings near the center. Adapt the location to your image.

```json
{
  "schema_version": 1,
  "input_uri": "input://local/harp.png",
  "overrides": {"line_weight_px": 1, "bridge_gaps": false, "detail_min_pixels": 15},
  "structure": [
    {"part": "Parallel strings", "box": [0.38, 0.24, 0.70, 0.76], "direction": "vertical", "recovery": 97}
  ]
}
```

Run `bpforge masks --request harp.json` and inspect the pink boxes in overlay.png. Then run `bpforge convert --request harp.json`. Coordinates are fractions of the cropped image from the top left in left, top, right, bottom order. Use any direction for curves. Pick vertical or horizontal for strokes within roughly 27 degrees of that axis. Lower recovery if wood grain or highlights compete with the part. Check the [gallery settings](../examples/gallery/structure.json) for other examples. The gallery toggle compares complete recipes, so several controls can change together.

## Continue a project elsewhere

For a new workspace follow [the checkpoint](CHECKPOINT.md). For an existing illustration, bring the permitted inputs, masks and recipe together. Keep their relative paths intact. Recreate the preview, compare it at full size with the original and check warnings before committing to a batch. If you need to resume an existing queue, use [the coordinated restore procedure](SYSTEM.md). An artifact URI is meaningful only in the workspace that owns it.
