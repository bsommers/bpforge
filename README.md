# Blueprint Forge · bpforge

Turn photographs and authored sections into editable architectural illustrations for documentary graphics. Planned interfaces include a local CLI and an MCP server for agents.

**Design stage.** The uv workspace and engineering harness are initialized. Rendering and server commands are proposed.

Start with the [project guide](docs/INDEX.md). With uv, Python 3.13 and codex-harness on PATH, run

```sh
uv sync --locked
uv run --locked codex-harness validate
uv run --locked codex-harness verify
```

Place development, test and benchmark images in [inputs/](inputs/README.md). Originals stay local by default.
