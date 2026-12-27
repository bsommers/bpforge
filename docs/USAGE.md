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
