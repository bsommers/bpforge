# What Blueprint Forge is for

Blueprint Forge helps an illustrator or an automated production pipeline turn an existing image into reusable technical artwork. A photographer supplies the view, an editor chooses what to emphasize and bpforge renders the same decisions again from a recipe.

## Who uses it

| User | Task | Useful output |
|---|---|---|
| Illustrator | Separate masonry, foliage and outlines, then adjust a weak boundary | Binary masks, transparent PNGs and review overlay |
| Editor | Show a tower or gate during narration | Labeled still, timed callout, caption sidecar and silent clip |
| Coding agent | Test a preset before applying it to a collection | Typed requests, machine-readable warnings, status and artifact URIs |
| Pipeline operator | Reproduce a render and isolate individual failures | Locked environment, recipe, source fingerprints, result hashes and durable job IDs |

## Choosing the right workflow

Use the [single-image workflow](USAGE.md) for an unfamiliar photograph. Start with the subject boundary. If the background is wrong, fix the mask before adjusting strokes. If the visible structure is right but depth is weak, change grain density or shadow cutoff. A label edit only requires recomposing the existing ink.

Use [automation](AUTOMATION.md) after reviewing representative images. Keep the same preset and seed when evaluating a new algorithm. Compare the masks and layers individually so a classification error is distinguishable from a rendering error.

Use a [layer export](EXAMPLES.md) when another system owns the editorial timeline. A finished MP4 is useful for immediate review. Transparent components allow an editor to time a reveal or replace a title later.

## Boundaries

The result is an illustration. The tool cannot determine a hidden floor plan, exact scale or dimensions from a single image. A crop magnifies visible evidence. A section needs aligned masks authored from independent information. There is no prompt-to-image generator or automated historical identification. The sample Markdown prompts are design references.

Good output preserves important silhouettes and apertures, keeps grain out of empty areas, reads at presentation size and can be regenerated. Quality review includes a human judgment. The acceptance register distinguishes measurable behavior from visual goals.

## Choose the right starting point

Use the [gallery](../examples/gallery/README.md) to compare treatments without setting up a workspace. Use [the demo](EXAMPLES.md) to check a new machine. Use [the photo workflow](USAGE.md) when you have an original and need reusable ink. For many inputs, use [the automation interface](AUTOMATION.md) and keep a durable record of requests and results. A successful build checks the software. Review the actual artwork before accepting fine lines, boundaries or annotations.
