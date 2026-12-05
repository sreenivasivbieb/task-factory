<div align="center">

# Task Factory

**Turn any software repository into validated coding tasks for evaluating AI coding agents.**

[![Python](https://img.shields.io/badge/python-3.11%2B-3776AB)](pyproject.toml)
[![Docker](https://img.shields.io/badge/runs%20in-Docker-2496ED)](docs/deployment.md)
[![Track 1](https://img.shields.io/badge/Track%201-5%2F5%20tasks%20·%2055%2F55%20mutants-brightgreen)](submission/click/REPORT.md)
[![Harbor](https://img.shields.io/badge/Harbor%200.25-5%2F5%20nop%200.0%20·%20oracle%201.0-6f42c1)](submission/click/harbor-check/summary.md)

Innodata AI Hackathon 2026 · Track 1: Coding Task Factory · **Submission: [pallets/click](submission/README.md)**

**[Run it in one command](#run-the-submission-in-one-command)** ·
[Submission](submission/README.md) ·
[Technical explanation](submission/click/TECHNICAL_EXPLANATION.md) ·
[Evidence report](submission/click/REPORT.md) ·
[Provenance](submission/click/PROVENANCE.md) ·
[Demo script](submission/click/DEMO.md) ·
[Documentation](docs/README.md)

</div>

---

## Why Task Factory

- **Measuring a coding agent needs good tasks:** a real repository, a clear request, and tests that decide pass or fail.
- **Writing those tasks by hand is slow**, and a weak task (vague request, tests that pass anyway) gives a misleading score.
- **Task Factory automates it** and **proves each task is valid by running code**, so a broken task never reaches a benchmark.

## Run the submission in one command

**Requirements:**
- Linux or WSL2 (Ubuntu), about 8 GB RAM;
- Docker Engine with Compose v2;
- git;
- Python 3.11+ with [uv](https://docs.astral.sh/uv/);
- Harbor 0.25 (`uv tool install "harbor==0.25.*"`).

```sh
git clone https://github.com/sreenivasivbieb/task-factory && cd task-factory
uv sync
bash scripts/track1.sh click                                  # ~15 min clean build; writes submission/click/
bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite   # + model under test
bash scripts/track1.sh status click                           # inspect saved submission results offline
bash scripts/track1.sh click --replay submission/click/track1_build.log             # ~20s live build simulation
```

![Track 1 dashboard](submission/click/dashboard.svg)

### Submission results at a glance (`submission/click/`)

| Metric / Deliverable | Verified Result | Source |
|---|---|---|
| Starter repository & base commit | `pallets/click` @ `cf19179e8e2f` (8.5.1, 2,434 baseline tests) | [submission/README.md](submission/README.md) |
| Executed validation gates (`G0–G7`) | **5/5** feature tasks valid (`5×` 3-repeat `G5` stable) | [validation_matrix.csv](submission/click/evidence/validation_matrix.csv) |
| Mutation testing (`G6`) | **55/55** mutants caught (`100%` mean mutation score, 10 operators) | [REPORT.md](submission/click/REPORT.md) |
| Gate self-test | **8/8** expected verdicts (`7` known-bad rejected + `1` good accepted) | [gate_selftest.json](submission/click/evidence/gate_selftest.json) |
| Harbor `0.25.0` validation matrix | **5/5** pass (`nop` reward `0.0`, `oracle` reward `1.0`) | [harbor-check/summary.md](submission/click/harbor-check/summary.md) |
| Model under test (`k = 1`, offline sandbox) | `mini-gemini:gemini/gemini-3.5-flash-lite`: **5/5** resolved (`100%`) | [leaderboard.csv](submission/click/benchmark/leaderboard.csv) |
| Authorship & integrity | Authored by `claude-opus-5-5` via MCP tools (`manual_edit = false`) | [PROVENANCE.md](submission/click/PROVENANCE.md) |

**What the one command does**, shown live as one row per task:
1. clones `pallets/click` and pins the 40-character commit `cf19179…` (release 8.5.1);
2. builds the pinned environment and runs click's 2434 tests as the baseline;
3. puts the 5 committed task drafts (`examples/click/drafts/`) through the eight executed gates G0–G7, which
   include mutation testing at score 1.0;
4. runs the gate self-test: 7 known-bad click drafts must each be rejected with their own code;
5. publishes Harbor 0.25 packages;
6. checks oracle 100 % and noop 0 % with the factory's grader;
7. runs **Harbor's own** `nop` and `oracle` agents (expecting reward 0.0 and 1.0);
8. benchmarks models (optional);
9. writes `submission/click/REPORT.md`.

**More detail:**
- **Underneath:** it is plain `factory pipeline configs/pipeline-click.toml` plus `factory harbor-check`. The
  full log of every command is kept, and a rerun is resumable.
- **Submission documents:** [submission index](submission/README.md) ·
  [technical explanation](submission/click/TECHNICAL_EXPLANATION.md) ·
  [evidence report](submission/click/REPORT.md) · [provenance and manual fixes](submission/click/PROVENANCE.md) ·
  [demo script](submission/click/DEMO.md).
- **In the factory container:** `scripts/factory-docker bash scripts/track1.sh click`. The image includes
  Harbor 0.25 and the Docker CLI.
- **Cross-language reference artifacts:** verified Harbor packages and gate runs on `colinhacks/zod` (TypeScript, 5/5 Harbor, 48/48 mutants) and `open-source-parsers/jsoncpp` (C++17, 5/5 Harbor, 72/72 mutants) are preserved in [`extras/`](extras/README.md) alongside [`configs/pipeline-zod.toml`](configs/pipeline-zod.toml) and [`configs/pipeline-jsoncpp.toml`](configs/pipeline-jsoncpp.toml).
- **Toy-repo smoke test:** `uv run factory pipeline configs/hackathon.toml`. It needs no network and writes
  `workdir/toy-smoke/`.
- **Claude Code:** drive the factory over MCP, see [Claude Code (MCP server)](docs/mcp.md).

## Features

- **Three ways to create tasks, one package format**
  - **Reference-guided pipeline (`factory run`):** research agents find features similar projects have, a critic checks each against the real code, and a panel of models builds the package.
  - **Gated pipeline:** a person, a model or Claude Code (MCP) writes the task; eight gates prove it valid, including mutation testing and a spec-coverage check.
  - **SWE miner:** turns merged GitHub pull requests that close an issue into SWE-bench style tasks at the exact base commit.
- **Validity is proven, not claimed**
  - Every check runs real tests in fresh, offline Docker containers.
  - The tests must fail without the change, pass with it, and catch deliberately wrong versions of it
    (10 mutation operators modelled on coding-model mistakes).
  - The tests may only call names that exist or that the requirements give (no guessing games).
  - The validator tests itself: known-bad tasks must be rejected with the expected code.
- **Human review is built in**
  - Every valid task waits as `pending`; only approved tasks are published.
  - Deletions need a reason; manual edits are re-validated and disclosed.
- **A coding harness for real agents**
  - Runs the Task Factory engine, Claude Code, Codex, Aider, mini-swe-agent or any command.
  - Grades with hidden tests; every passing solution becomes a git branch.
- **Leak-proof evaluation**
  - The agent's sandbox can reach only the model's API (allowlist proxy); web tools are off.
  - Hidden tests and the reference solution never enter the agent's sandbox.
- **Any language, as data**
  - Built-in presets live in `factory/ecosystems.toml` (Python, JavaScript/TypeScript, Java, Go, Rust, C++) and can be customized per project in `factory.toml`.
- **A terminal for the whole loop**
  - Set up, generate, review, run, compare models, inspect diffs: all from slash commands.
- **Portable and shareable**
  - Exports to [Harbor](https://github.com/laude-institute/harbor) and SWE-bench JSONL.
  - Records go to MongoDB (optional); the whole pipeline runs in containers.

## How it works

```mermaid
flowchart LR
    R[("Repository<br/>path · git URL · zip")] --> L[Pin a commit +<br/>build the environment]
    GH[("GitHub PRs<br/>+ issues")] --> SW[SWE miner]
    L --> W["Write a task<br/>(you or a model)"]
    W --> V{{"Gates G0–G7"}}
    SW --> X{{"Before/after<br/>test runs"}}
    V -- valid --> S[("Task store<br/>pending")]
    X -- valid --> S
    S --> H{"Human review"}
    H -- approved --> P[("Published tasks<br/>native · Harbor · SWE-bench")]
    P --> HN["Coding harness<br/>agents graded by hidden tests"]
```

- **Each task is a package:** requirements (visible), reference diff (hidden), hidden tests, a pinned Docker environment, validation evidence and checksums.
- **Details:** [Concepts](docs/concepts.md) · [Gated pipeline](docs/gated-pipeline.md) · [SWE miner](docs/swe-miner.md) · [Harness](docs/harness.md)

## Quick start

### Requirements

- Python 3.11+ and [uv](https://docs.astral.sh/uv/)
- Docker (or Podman)
- Optional: Node 22.18+ and the [GitHub CLI](https://cli.github.com) for the SWE miner
- Optional: Bun, to build the Task Factory terminal

### Install

```sh
git clone https://github.com/sreenivasivbieb/task-factory && cd task-factory
uv sync
uv run pytest -m "not docker"    # fast check; drop the marker to run the Docker tests too
```

### Make and run a task (toy repository)

```sh
cp -r tests/fixtures/toy_python_repo /tmp/toyshop
git -C /tmp/toyshop init -q && git -C /tmp/toyshop add -A && git -C /tmp/toyshop commit -qm init

uv run factory load --repo /tmp/toyshop                                  # pin the repository
uv run factory inspect                                                   # build the environment, run the baseline
uv run factory tasks add tests/fixtures/tasks/python/good_bulk_discount  # every gate must pass
uv run factory harness run --agent oracle                                # sanity check: resolves 100%
```

### Mine SWE-bench style tasks from GitHub

```sh
gh auth login
node swe/cli.ts mine https://github.com/pallets/click --max 5
```

### More ways to run

- **Terminal (recommended):** [Getting started → terminal](docs/getting-started.md#use-the-terminal)
- **Containers:** `docker compose up -d mongo` and `scripts/factory-docker …` → [Deployment](docs/deployment.md)

## Common commands

| Goal | Command |
|---|---|
| The submission: pallets/click end to end, with a live dashboard | `bash scripts/track1.sh click` |
| Replay the recorded full build (~20s, no Docker/API keys needed) | `bash scripts/track1.sh click --replay submission/click/track1_build.log` |
| Inspect the saved submission results offline | `bash scripts/track1.sh status click` |
| Validate Harbor 0.25 packages with `nop` (0.0) and `oracle` (1.0) | `factory harbor-check DIR --out DIR` |
| Toy smoke test: tasks, gates, self-test, publish, oracle/noop, report | `factory pipeline configs/hackathon.toml` |
| Rebuild the evidence report from the logs | `factory evidence --tasks DIR --out DIR` |
| Prove the gates reject known-bad tasks | `factory selftest --fixtures tests/fixtures/tasks/python` |
| Pin a repository and build its environment | `factory load --repo SRC` · `factory inspect` |
| Add your own task (all gates run) | `factory tasks new NAME` · `factory tasks add DRAFT` |
| Review tasks | `factory review` · `factory tasks approve|delete|restore ID` |
| Publish approved tasks | `factory tasks publish --out DIR [--format harbor]` |
| Run agents on tasks | `factory harness run --agent AGENT --model PROVIDER/MODEL` |
| Research and build tasks from peer projects | `factory run --count N --once` |
| Mine tasks from GitHub | `node swe/cli.ts mine URL --max N` |
| Sync records to MongoDB | `factory db sync` |
| Free disk space | `factory images prune [--all]` |

- Full list: [CLI reference](docs/cli-reference.md)
- Terminal slash commands: [Terminal guide](docs/terminal.md)

## Documentation

| Guide | What it covers |
|---|---|
| [Track 1 technical explanation](submission/click/TECHNICAL_EXPLANATION.md) | pallets/click: design decisions, assumptions, reused components, model choices, variation strategy, evidence map |
| [Track 1 guide](docs/hackathon.md) | One command, the gates, where each judging criterion is answered |
| [Claude Code (MCP server)](docs/mcp.md) | Drive the factory from Claude Code: pipeline, authoring, review |
| [Getting started](docs/getting-started.md) | Install, first task, terminal, SWE miner, containers |
| [Concepts](docs/concepts.md) | Tasks, packages, gates, review states, glossary |
| [Gated pipeline](docs/gated-pipeline.md) | Loading, inspection, generation, the seven gates, mutation testing |
| [Reference pipeline](docs/reference-pipeline.md) | Automated peer research, critic checks, and multi-model building (`factory run`) |
| [SWE miner](docs/swe-miner.md) | Mining pull requests, environments, test extraction, quality flags |
| [Coding harness](docs/harness.md) | Agents, models, grading, solution branches, parallel runs, Harbor |
| [Terminal](docs/terminal.md) | Every slash command and page |
| [Security model](docs/security.md) | Isolation, the egress allowlist, leakage checks, open risks |
| [Deployment](docs/deployment.md) | MongoDB records, Docker Compose, disk usage |
| [Configuration](docs/configuration.md) | Every `factory.toml` key and language settings |
| [CLI reference](docs/cli-reference.md) | Every command and option |
| [Architecture](docs/architecture.md) | Modules, data layout, reproducibility, testing |
| [Decisions](docs/decisions.md) | Architecture decisions and implementation log |

## Project status

| Deliverable / Component | Status | Reference |
|---|---|---|
| Track 1 submission: `pallets/click` (5 validated tasks, 55/55 mutants, 8/8 self-test) | ✅ Complete | [`submission/click/REPORT.md`](submission/click/REPORT.md) |
| Harbor `0.25.0` package export & verification matrix (`5/5` pass, `nop 0.0` / `oracle 1.0`) | ✅ Complete | [`submission/click/harbor-check/summary.md`](submission/click/harbor-check/summary.md) |
| One-command reproducible pipeline, live dashboard & recorded replay (`track1.sh`) | ✅ Complete | [`scripts/track1.sh`](scripts/track1.sh) · [`configs/pipeline-click.toml`](configs/pipeline-click.toml) |
| Execution gates `G0–G7` & 10 mutation operators | ✅ Complete | [`docs/gated-pipeline.md`](docs/gated-pipeline.md) |
| Automated authoring & MCP server (`factory produce`, `factory run`, `factory-mcp`) | ✅ Complete | [`docs/mcp.md`](docs/mcp.md) · [`docs/reference-pipeline.md`](docs/reference-pipeline.md) |
| Model benchmark harness & leak-proof sandbox (egress allowlist proxy, `mini-gemini` 5/5) | ✅ Complete | [`submission/click/benchmark/leaderboard.csv`](submission/click/benchmark/leaderboard.csv) · [`docs/security.md`](docs/security.md) |
| Review workflow, audit provenance & package SHA-256 checksums | ✅ Complete | [`submission/click/PROVENANCE.md`](submission/click/PROVENANCE.md) · [`submission/click/DEMO.md`](submission/click/DEMO.md) |
| Interactive Terminal UI (`factory chat`) & MongoDB / Docker deployment | ✅ Complete | [`docs/terminal.md`](docs/terminal.md) · [`docs/deployment.md`](docs/deployment.md) |
| Python GitHub SWE-bench miner (`node swe/cli.ts mine`) & exporters | ✅ Complete | [`docs/swe-miner.md`](docs/swe-miner.md) |
| Multi-language verification: TypeScript (`zod`), C++17 (`jsoncpp`), Python & JS smoke tests | ✅ Complete | [`configs/hackathon.toml`](configs/hackathon.toml) · [`extras/`](extras/README.md) |

## Acknowledgements

- The terminal engine is a rebranded build of [OpenCode](https://github.com/sst/opencode); its license ships next to the binary as `THIRD-PARTY-LICENSE`.
- Inspired by [SWE-bench](https://www.swebench.com), [SWE-rebench](https://swe-rebench.com) and [Harbor](https://github.com/laude-institute/harbor).
