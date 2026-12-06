# Track 1 guide: one command, and where the evidence is

The submission is **pallets/click** at release 8.5.1 (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). It has 5
new-feature tasks in Harbor 0.25 format. The full write-up is
[`submission/click/TECHNICAL_EXPLANATION.md`](../submission/click/TECHNICAL_EXPLANATION.md), and every
manual fix is in [`submission/click/PROVENANCE.md`](../submission/click/PROVENANCE.md). [Judge setup](../agent.md) · [Finished walkthrough](../submission/click/demo/task-factory-demo.mp4)

## Reproduce everything

```sh
uv sync --locked --python 3.12
bash scripts/track1.sh click                    # live dashboard; ~15 min from scratch; writes submission/click/
bash scripts/track1.sh status click             # look at the results without running anything
```

- **Requirements:**
  - Linux or WSL2;
  - Docker Engine with Compose v2;
  - git;
  - Python 3.12 with uv for the submission environment;
  - Harbor 0.25.0 on `PATH` (`uv tool install --python 3.12 'harbor==0.25.0'`).
  - The preflight step checks each of these and says what is missing.
- **Model under test:** add `--benchmark mini-gemini:gemini/gemini-3.5-flash-lite` (`GEMINI_API_KEY`). Any
  other agent works the same way: `factory harness agents`.
- **Underneath:** the dashboard wraps `factory pipeline configs/pipeline-click.toml`,
  `factory harbor-check submission/click/harbor` and `factory pipeline … --only evidence`. Each is a normal
  command that can be run by hand. The full output of every command is kept in
  `workdir/logs/track1-click-<time>.log`.
- **Resuming:** finished steps are skipped, and `--force` redoes them.
- **Windows:** run everything inside WSL (Ubuntu). Never run `uv` for this folder from a Windows shell: Windows
  `uv` replaces the Linux `.venv`.
- **Containers only:** `scripts/factory-docker bash scripts/track1.sh click` runs the factory in its own image,
  which includes Harbor 0.25. Sandboxes are sibling containers on the host's Docker.

## What one run does

```mermaid
flowchart LR
    R[("pallets/click<br/>@ cf19179 (8.5.1)")] --> L[load + pin<br/>inspect + baseline G0]
    D(["examples/click/drafts<br/>5 task drafts"]) --> G{{"Gates G0–G7<br/>mutation score 1.0"}}
    L --> G
    G -- valid --> S[("task store")]
    F(["examples/click/selftest<br/>7 known-bad + 1 good"]) --> ST{{"gate self-test"}}
    S --> P["publish<br/>native + Harbor 0.25"]
    P --> O["oracle 100 %<br/>noop 0 %"]
    P --> H["Harbor nop 0.0<br/>oracle 1.0"]
    P --> B["models under test"]
    O & H & B & ST --> E["REPORT.md · evidence/<br/>diversity/ · benchmark/"]
```

| Stage | Command it runs | Output (under `submission/click/`) |
|---|---|---|
| Prepare | `factory load` and `factory inspect` | Pinned repository, environment and baseline under `workdir/pipeline-click/` |
| Validate drafts | the gates inside `factory tasks add` on the five committed drafts; `factory selftest` on the validation fixtures | `tasks/<id>/validation/`, `evidence/gate_selftest.json` |
| Publish | `factory tasks publish` (native and Harbor) | `tasks/`, `harbor/` |
| Sanity | `factory harness run --agent oracle` and `--agent noop` | must be 100 % and 0 % |
| Harbor | `factory harbor-check` (Harbor's own `nop` and `oracle` agents) | `harbor-check/` |
| Benchmark | `factory harness run --agent A --model M` | `benchmark/` |
| Report | `factory pipeline … --only evidence` | `REPORT.md`, `evidence/`, `diversity/` |

## Where each judging criterion is answered

| Criterion (participant guide) | Evidence | Mechanism |
|---|---|---|
| Implementation and repeatability | `scripts/track1.sh`, `configs/pipeline-click.toml`, `submission/click/track1_run.json`, `dashboard.svg` | One command from committed inputs. Each step is a file-to-file `factory` command. Pinned commit, base image by digest and pinned pytest. Deterministic task IDs, checksums, and a resumable run. |
| Validity and validation evidence | `submission/click/REPORT.md`, `harbor-check/`, `evidence/validation_matrix.csv`, `evidence/gate_selftest.json`, `tasks/<id>/validation/logs/` | Eight executed gates, including fail-to-pass per test, full pass-to-pass and mutation score 1.0. The self-test rejects 7 known-bad click drafts with their exact codes. oracle/noop run through the models' grader, plus Harbor's own nop/oracle. |
| Task quality and novelty | `harbor/<id>/instruction.md`, `diversity/stats.json`, TECHNICAL_EXPLANATION.md §3 and §8 | Five features absent upstream, each in a different part of click. G7 makes each instruction name every API. Instruction similarity is 0.22 on average, with no near-duplicates. |

## The gates

| Gate | Proves | Reject code |
|---|---|---|
| G0 | The starting commit's whole suite passes | `BASELINE_FAIL` |
| G1 | The reference applies and touches no test or test config | `PATCH_APPLY_FAIL`, `SOLUTION_TOUCHES_PROTECTED` |
| **G7** | Every name the hidden tests use on an imported repository module exists before the change or is named in the requirements (static, no container) | `UNDERSPECIFIED` |
| G2 | The hidden tests pass with the reference | `FEATURE_TESTS_FAIL_WITH_PATCH` |
| G3 | **Every** hidden test fails without it (fail-to-pass) | `FEATURE_TESTS_PASS_WITHOUT_PATCH` |
| G4 | No existing test breaks (pass-to-pass) | `REGRESSION` |
| G6 | Plausible-but-wrong versions of the reference are caught (10 operators) | `NEG_CONTROL_PASSED` |
| G5 | Identical results on repeated runs | `FLAKY` |

### Anti-shortcut design

- **Mutants model the mistakes coding models make:**
  - off-by-one boundaries;
  - a flipped comparison;
  - an arithmetic operator swapped;
  - a condition negated;
  - `and`/`or` (or `True`/`False`) swapped;
  - an error branch dropped;
  - a hard-coded expected value;
  - half the change missing;
  - arguments swapped;
  - no change at all.
  - A task is kept only when its tests catch all of them (`min_mutation_score = 1.0`).
- **What mutants skip:** comment lines, definitions, and string literals on the same line.
  - Limitation: a word inside a *multi-line* docstring is not masked.
  - This happened once on click (`swap_boolean` changed an "or" in a docstring), and the draft was fixed by
    rewording. A surviving mutant can therefore also mean an equivalent change, so each survivor is read
    before the draft is fixed.
- **G7 stops ambiguous tasks:** a solver cannot be expected to guess a name such as
  `click.MutuallyExclusiveGroup` if the requirements never give it. The self-test fixture
  `bad_underspecified` shows this rejection.
- **Grading cannot be gamed from the sandbox:**
  - hidden tests and the reference never enter the agent's sandbox;
  - test files and test configs the agent adds or edits are removed or restored before grading, and
    reported as `tests_tampered`;
  - the agent can reach only the model API.

## Benchmark models

```sh
bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite
bash scripts/track1.sh click --benchmark claude-code:anthropic/claude-sonnet-4-5    # any agent, repeatable
```

- Agents are defined in `configs/click-hackathon.toml` (`[harness.agents.*]`), or are built in. List them
  with `uv run factory harness agents`.
- Export the provider key first (`GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY`, …).
  Details: [Coding harness](harness.md).
- **OpenCode agent:** `[harness.agents.opencode]` runs the OpenCode CLI with OpenCode Zen models. The free Zen
  models stopped routing after about 10 requests in testing, so use it with a Zen key.

## Toy smoke test

`uv run factory pipeline configs/hackathon.toml` builds tasks on two small bundled repositories (Python and
JavaScript) and writes `workdir/toy-smoke/`.
- It needs Docker, or add `--backend local` to run without isolation.
- It needs no network and no API key.

## Drive it from Claude Code

- Run `uv sync --extra mcp`, then `claude mcp add task-factory -- uv run --extra mcp factory-mcp`.
- Claude Code can then run the pipeline, write new tasks and fix rejected drafts through the gates. This is
  how the five click drafts were written: [Claude Code (MCP server)](mcp.md).
