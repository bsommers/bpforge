# Blueprint Forge · bpforge

Create editable monochrome ink, illustrated blueprint plates and silent annotated clips from local photographs or authored masks. Use the CLI from a terminal or pipeline, or connect an agent through the local MCP server.

[Resume on another machine](docs/CHECKPOINT.md) · [Purpose](docs/PURPOSE.md) · [User guide](docs/USAGE.md) · [Worked examples](docs/EXAMPLES.md) · [Agent guide](docs/AUTOMATION.md)

## Rendered examples

[Browse all 77 plates in the gallery](examples/gallery/README.md) or open `examples/gallery/index.html` after cloning to switch between seven paper styles and compare **Original edges** with guided detail. See [detail controls](docs/USAGE.md#preserve-fine-structure) and the [vision-agent workflow](docs/AUTOMATION.md#vision-guided-conversion).

Castle · Navy | French horn · Tan | Grand piano · Graphite
--- | --- | ---
[![Castle](examples/gallery/1-navy.png)](examples/gallery/1-navy.png) | [![French horn](examples/gallery/5-tan.png)](examples/gallery/5-tan.png) | [![Grand piano](examples/gallery/11-graphite.png)](examples/gallery/11-graphite.png)

## First render

From the repository root with uv installed, run

```sh
uv sync --locked
uv run --locked python examples/demo.py
```

Open the PNG named by the returned `path`. The demo generates a tower and mask in `inputs/`, renders a plate and leaves its layers in `.artifacts/`. It needs no private images, hosted model or API key.

To try another photo, place it in `inputs/` and replace `castle.jpg` below.

```sh
echo '{"schema_version":1,"input_uri":"input://local/castle.jpg"}' |
  uv run --locked bpforge convert --request -
```

- [Purpose](docs/PURPOSE.md) describes the production workflow and its limits.
- [Examples](docs/EXAMPLES.md) cover mask review, clips, batch polling and layer export.
- [System guide](docs/SYSTEM.md) covers installation, supervision, backup and recovery.
- [Architecture](docs/ARCHITECTURE.md) maps the processes and data flow.
- [Compositor handoff](docs/INTEROP.md) discusses using the output with HyperFrames.
- [Illustrator guide](docs/USAGE.md) covers presets, masks, detail sheets and animation.
- [Automation guide](docs/AUTOMATION.md) covers CLI, MCP, job recovery and errors.
- [Agent skill](.agents/skills/bpforge/SKILL.md) gives coding agents the operating workflow.
- [Engineering guide](docs/INDEX.md) tracks requirements, design and verification.

**Development preview.** Native checks target Python 3.13 on macOS 15+ and Linux on Intel/AMD and ARM64. Windows is planned. Review automatic masks before production use. Images preserve the visible projection. Accurate measurements and hidden geometry require independent evidence.
