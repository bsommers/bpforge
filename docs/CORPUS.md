# Synthetic artwork and evaluation

Version 1 is local. It contains 70 generated photo and blueprint pairs from seven subject families. Source and reference are generated separately with image conditioning. They may differ in silhouette, detail, scale or alignment. They are illustrative targets, unsuitable for exact pixel loss without review and alignment. Individual crops are small, roughly 313–418 pixels square. This is a development corpus for experiments and regression checks. It cannot establish real-world generalization.

| Split | Subjects | Use |
|---|---:|---|
| train | 43 | Four families for experiments and training |
| dev | 9 | Tune settings, inspect masks and collect failures |
| test | 9 | Compare frozen revisions at milestones |
| holdout | 9 | One sealed family reserved for independent final evaluation |

The 490 generated color variants are **regression outputs**. They reuse the same ink and do not count as additional independent examples. Keep every crop, view, prompt, palette and derivative of a subject in the same split. No model has been trained by this procedure.

## Add data

Under inputs/synthetic/ make a directory for each split and a unique directory for each family within it. Put one source.png, target.png and metadata.json in the family folder. JPEG sheets also work. Use a square grid with the same number of rows and columns and one complete object per cell. Request even lighting, equal cells without gutters and generous margins. Inspect seam positions, row order and unintended text. For a single pair use one subject.

```json
{
  "split": "train",
  "subjects": ["mechanical gauge"],
  "source_prompt": "A front-facing studio photograph of a mechanical gauge.",
  "target_prompt": "A graphite technical drawing from the supplied photograph.",
  "style": "graphite"
}
```

Record exact generation prompts, tool, rights and limitations in metadata. Order subjects left to right, top to bottom. Assign families before generating outputs. Reject known near-duplicates by visual review. The packager rejects repeated decoded cells and duplicate family names. It cannot identify all similar objects or detect misplaced seams.

## Package and review

```sh
uv run --locked python scripts/corpus.py .artifacts/review-v2
uv run --locked python scripts/audit_corpus.py .artifacts/review-v2
```

Use a fresh destination. The default builds train, dev and test without reading holdout images. The custodian may add --include-holdout when freezing a complete release. The packager stages output before publishing. Open train/index.html or dev/index.html locally. Each gallery has a source, independent style reference, palette comparison, full-size image links and per-case prompt. Only the original source is passed through bpforge.

Each split's manifest.jsonl records relative case IDs, the synthetic task prompt, recipe, warning flags, image hashes and generated style names. The original generation prompts and sheet digests live in the family's provenance.json. A source.png and reference.png are paired within each case directory. Use only train/manifest.jsonl for a training loader. Do not use a recursive image glob. Keep evaluation media and inventories local. The holdout is a separate directory with a separate manifest, not a permission boundary.

## Improvement loop

1. Freeze the lockfile, renderer revision, manifests and seed. Log which split is opened.
2. On dev, compare the source, reference, ink and presentation. Score lost thin edges, background leakage, open apertures, legible grain and layout according to [verification](VERIFICATION.md).
3. Reproduce each actionable failure with a small generated fixture. Change one stage and rerun the tests and dev comparison. Keep the old manifests and record regressions.
4. Evaluate the chosen configuration on test. If its examples drive tuning, retire that evaluation version and allocate an unseen replacement family. Open holdout only for a predeclared final decision. Replace it before a later optimization round.
5. Add reviewed real photos before making production claims. A larger number of correlated style variants never replaces new subject families.
