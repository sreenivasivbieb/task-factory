# Task Factory documentation

## Start here

- **Hackathon judges:** [the submission (pallets/click)](../submission/README.md) ·
  [Track 1 guide](hackathon.md) · [technical explanation](../submission/click/TECHNICAL_EXPLANATION.md).
  Run it with `bash scripts/track1.sh click`.
- [Getting started](getting-started.md) — install, make your first task, run an agent
- [Concepts](concepts.md) — the vocabulary used everywhere else

## Guides

| Guide | Read it when you want to… |
|---|---|
| [Reference-guided pipeline](reference-pipeline.md) | Make tasks from features real peer projects shipped (`factory run`, v2.2) |
| [Gated pipeline](gated-pipeline.md) | Create tasks from your own repository and prove them valid |
| [SWE miner](swe-miner.md) | Turn a GitHub repository's history into SWE-bench style tasks |
| [Coding harness](harness.md) | Run AI agents on tasks and compare models |
| [Terminal](terminal.md) | Do everything from the Task Factory terminal |
| [Security model](security.md) | Understand how tasks are protected from leaks and cheating |
| [Deployment](deployment.md) | Use MongoDB, run in containers, manage disk space |

## Reference

| Reference | Contents |
|---|---|
| [CLI reference](cli-reference.md) | Every `factory` and `swe` command and option |
| [Configuration](configuration.md) | Every `factory.toml` key, language definitions |
| [Architecture](architecture.md) | Modules, data layout, reproducibility, how it is tested |
| [Decisions](decisions.md) | Every design decision and known limitation |
