# Blueprint Forge documentation

| Goal | Read |
|---|---|
| Decide whether this tool fits a task | [Purpose and boundaries](PURPOSE.md) |
| Install and make the first image | [Quick start](../README.md) |
| Tune photographs, masks, sections and motion | [User guide](USAGE.md) |
| Follow complete workflows | [Examples](EXAMPLES.md) |
| Integrate a coding agent, CLI or MCP client | [Automation](AUTOMATION.md) and [agent skill](../.agents/skills/bpforge/SKILL.md) |
| Operate a workspace, recover jobs and back up data | [System guide](SYSTEM.md) |
| Hand artwork to a video project | [HyperFrames and other compositors](INTEROP.md) |
| Understand component boundaries and failure recovery | [Implementation architecture](ARCHITECTURE.md) |

## Engineering order

1. Review the [specification](SPEC.md), [security requirements](SECURITY.md) and [target contracts](CONTRACTS.md). Check current support in the guides above and the live command schemas.
2. Consult the [architecture](ARCHITECTURE.md), [decisions](DECISIONS.md) and [build plan](PLAN.md).
3. Reconcile [state](STATE.md) with Git, [acceptance](ACCEPTANCE.md), [verification](VERIFICATION.md) and [governance](GOVERNANCE.md).

The original conversation and images under raw-spec/ are local references. Preserve them unchanged. Tests use generated fixtures.

For synthetic training and held-out evaluation, see [corpus management](CORPUS.md).

Resume from the [session checkpoint](CHECKPOINT.md) for the latest cross-repository handoff.
