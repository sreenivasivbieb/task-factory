# Task Factory

**From real repositories to verified AI coding tasks.**

Task Factory turns feature requests into runnable evaluation tasks with a pinned repository, a clear instruction, hidden feature tests and a reference implementation. It executes the tests against both the baseline and the proposed change, then checks that the tests catch deliberately broken implementations.

**Innodata AI Hackathon 2026 · Track 1 · Coding Task Factory**

[Watch the 5:05 terminal demo](submission/click/demo/task-factory-demo.mp4) · [Judge setup guide](agent.md) · [Submission index](submission/README.md) · [Technical explanation](submission/click/TECHNICAL_EXPLANATION.md) · [Validation report](submission/click/REPORT.md)

[![Task Factory walkthrough opening card](submission/click/demo/poster.png)](submission/click/demo/task-factory-demo.mp4)

## Track 1 submission

The submission uses **`pallets/click` 8.5.1** at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. The five tasks cover chained callbacks, callable defaults, mutually exclusive options, grouped help, and subcommand aliases. Each package records the same starting commit and uses Click's pytest suite. [Five submitted tasks](submission/README.md#the-five-tasks)

| Recorded check | Result |
| --- | --- |
| Upstream baseline | **2,434 passed**, 25 platform skips |
| Validation gates G0–G7 | **5/5 valid**, stable across three repeats |
| Mutation testing | **55/55 mutants caught** with ten configured operators |
| Validator self-test | **8/8 expected verdicts**, including seven invalid drafts rejected |
| Independent Harbor 0.25.0 | **5/5** tasks with `nop = 0.0` and `oracle = 1.0` |
| Mini-SWE-agent with Gemini 3.5 Flash Lite | **5/5 resolved** in the reported run at one attempt per task. An earlier run resolved 4/5 |

The [validation matrix](submission/click/evidence/validation_matrix.csv), [Harbor logs](submission/click/harbor-check/), [benchmark results](submission/click/benchmark/) and [provenance](submission/click/PROVENANCE.md) are included with the task packages.

## Run the submission in one command

Use Bash on Linux or WSL2 with Git, Docker and Compose v2. Set up Python 3.12 with `uv` and install the Harbor version used for the submission. [Full setup and troubleshooting](agent.md#1-set-up-the-environment)

```bash
git clone https://github.com/sreenivasivbieb/task-factory.git
cd task-factory
uv sync --locked --python 3.12
uv tool install --python 3.12 'harbor==0.25.0'
export PATH="$(uv tool dir --bin):$PATH"
bash scripts/track1.sh click
```

The command rebuilds the five packages from the committed model-authored drafts in `examples/click/drafts/`. It runs the baseline, gates, validator self-test, native grading controls and Harbor checks before writing reports to `submission/click/`. The recorded clean run took **13 minutes 52 seconds**. Use a fresh checkout to keep a separate copy of the original submission evidence. The rebuild uses no model credentials or MongoDB. [Build configuration](configs/pipeline-click.toml) · [Recorded run history](submission/click/track1_runs.jsonl)

### Inspect or verify the shipped packages

```bash
# Read the bundled results without starting Docker.
bash scripts/track1.sh status click

# Replay the recorded build in the terminal dashboard.
bash scripts/track1.sh click --replay submission/click/track1_build.log

# Run independent Docker validation and record new logs under workdir/.
uv run factory harbor-check submission/click/harbor --out workdir/judge-harbor
```

![Recorded Click submission dashboard](submission/click/dashboard.svg)

## How it works

![Task Factory architecture from feature research and the pinned repository through validation, Harbor and agent benchmarking](submission/click/demo/architecture.png)

1. **Prepare the repository.** Pin the commit, build the execution image and record which upstream tests pass.
2. **Author a feature task.** The reference-guided pipeline (`factory run`) researches ideas, checks for overlap and drafts a requirement, patch and tests. Automated research supplied ideas for the submitted tasks, and a model authored the final drafts in a supervised MCP session. [Reference pipeline](docs/reference-pipeline.md) · [Authorship and interventions](submission/click/PROVENANCE.md)
3. **Validate the task.** G0–G7 check the baseline, patch integrity, specification coverage, fail-to-pass tests, regression behavior, resistance to mutants and stability. [Gate details](docs/gated-pipeline.md)
4. **Publish and evaluate.** Approved tasks can be exported to native or Harbor packages. The harness runs agents with model API access through an allowlist and grades their changes separately using hidden tests. Harbor runs its own baseline and oracle checks on the exported packages. [Harness and scoring](docs/harness.md)

## Quick start

| Goal | Entry point |
| --- | --- |
| Run a small local smoke test | `uv run factory pipeline configs/hackathon.toml --backend local` |
| Generate fresh tasks on the pinned Click commit | Set up the repository, MongoDB and a model provider, then run `factory run`. [Commands and credentials](agent.md#5-generate-new-click-tasks-from-the-pinned-repo) |
| Open the interactive terminal | Build the OpenCode-based engine, then run `factory chat`. [Installation and slash commands](docs/terminal.md) |
| Operate the factory from Claude Code | Install the `mcp` extra and register `factory-mcp`. [MCP setup](agent.md#6-connect-claude-code-over-mcp) |
| Benchmark the five Click tasks with Gemini | Set `GEMINI_API_KEY`, then run `bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite`. [Benchmark guide](docs/hackathon.md#benchmark-models) |

## Repository layout

| Path | Contents |
| --- | --- |
| [`factory/`](factory/) | Repository loader, task generation, gate runner, packaging, CLI, TUI plugin and MCP server |
| [`configs/`](configs/) and [`scripts/`](scripts/) | Click build settings, dashboard and development tooling |
| [`examples/click/`](examples/click/) | The five input drafts and eight gate self-test fixtures |
| [`submission/click/`](submission/README.md) | Judge-facing task packages, evidence, benchmark, technical write-up and finished video |
| [`tests/`](tests/) | Factory unit and integration tests |

## Documentation

[Architecture](docs/architecture.md) · [CLI reference](docs/cli-reference.md) · [Configuration](docs/configuration.md) · [Docker and MongoDB](docs/deployment.md) · [SWE-bench miner](docs/swe-miner.md) · [Documentation index](docs/README.md)

The terminal engine is based on [OpenCode](https://github.com/anomalyco/opencode). Its license ships with the built engine as `THIRD-PARTY-LICENSE`. Task Factory draws on [SWE-bench](https://www.swebench.com), [SWE-rebench](https://swe-rebench.com) and [Harbor](https://github.com/laude-institute/harbor).
