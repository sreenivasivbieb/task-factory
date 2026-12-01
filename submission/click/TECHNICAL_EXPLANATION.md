# Task Factory · Track 1 · pallets/click — Technical Explanation

Innodata AI Hackathon, Track 1 (Coding Task Factory). This is the "Technical Explanation" deliverable:
design decisions, core assumptions, reused components, model choices and the task-variation strategy, for
the five task packages built on **pallets/click**.
Every manual intervention is listed in [PROVENANCE.md](PROVENANCE.md). The numbers come from
[REPORT.md](REPORT.md).

## 0. At a glance

| | |
|---|---|
| Starter repository | [`pallets/click`](https://github.com/pallets/click), Python CLI toolkit, pytest |
| Starting commit | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, release tag **8.5.1**. 2434 existing tests pass (G0). The commit is recorded as `base_commit` in every `task.toml`. |
| Tasks | **5 new-feature tasks**, none of which exists upstream (checked against click `main` at `08b803c`, 2026-11-16) |
| Validity gates | each task passes all **8 executed gates (G0-G7)**, with **55/55 mutants caught** (mutation score 1.0) |
| Validator self-test | **8/8**: 7 known-bad click drafts were each rejected with their exact reject code, and 1 valid draft was accepted |
| Harbor 0.25 matrix | **5/5**: `nop` = 0.0, `oracle` = 1.0 (run with `harbor run -a nop/oracle`) |
| Grader sanity | oracle 100 %, noop 0 % (the same grader the models use) |
| Model under test | mini-swe-agent + `gemini-3.5-flash-lite`: **5/5** resolved (run B, REPORT.md) and 4/5 in an earlier independent run; the one failure is analysed in [§9](#9-results-and-findings) |
| Reproduce | `bash scripts/track1.sh click`: one command; a clean build took 13 min 52 s (plus about 25 min for a model benchmark) |

## 1. Reproduce it

Requirements:
- Linux or WSL2 (Ubuntu);
- Docker Engine with Compose v2 (Harbor needs `docker compose`);
- git;
- Python 3.11+ and [uv](https://docs.astral.sh/uv/);
- Harbor 0.25 on `PATH` (`uv tool install "harbor==0.25.*"`).

```sh
git clone https://github.com/sreenivasivbieb/task-factory && cd task-factory
uv sync
bash scripts/track1.sh click                                   # live dashboard; writes submission/click/
bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite    # + Gemini (GEMINI_API_KEY)
bash scripts/track1.sh status click                            # the task matrix from the files on disk
```

| Stage | What runs (each a plain `factory` command, logged in full) | Output |
|---|---|---|
| 0 preflight | checks Docker, Harbor 0.25.x, git, memory, API key names (never values) | terminal |
| 1 pipeline | `factory pipeline configs/pipeline-click.toml`, see the steps below | `tasks/`, `harbor/` |
| 2 harbor | `factory harbor-check submission/click/harbor` (Harbor's own `nop` and `oracle` agents) | `harbor-check/` |
| 3 benchmark | `factory harness run --agent A --model M` (only with `--benchmark`) | `benchmark/` |
| 4 evidence | `factory pipeline … --only evidence` | `REPORT.md`, `evidence/`, `diversity/` |

The pipeline stage (1) does the following:
1. clones the repository and pins the commit;
2. builds the environment image;
3. runs the full baseline suite (G0);
4. runs the gates on every draft in `examples/click/drafts/`;
5. runs the gate self-test on `examples/click/selftest/`;
6. publishes the native and Harbor packages;
7. runs the oracle/noop sanity check.

The dashboard has one row per task. It shows:
- each task's gates, hidden tests and mutants;
- the oracle, noop and Harbor results;
- each model's outcome.

At the end the dashboard is saved as `dashboard.svg` and `dashboard.txt`, and the stage timings as
`track1_run.json`. A rerun is resumable: finished work is skipped and shown as cached. To use the factory
container instead of a local Python, run `scripts/factory-docker bash scripts/track1.sh click`; that image
includes Harbor 0.25.

## 2. Architecture: what is automated, and what a model did

```
 pallets/click @ cf19179 ──► factory load (clone, pin) ──► factory inspect (pinned image, baseline G0)
                                                                  │
 examples/click/drafts/<task>/            ┌───────────────────────┘
   requirements.md   (→ instruction.md)   ▼
   after/<changed files> (→ solution.diff) ──► gates G0 G1 G7 G2 G3 G4 G6 G5 ──► task store (approved)
   tests/<hidden tests>                        (fresh offline containers;          │
                                                first failure rejects)             │
 examples/click/selftest/ (known-bad) ──► same gates: must be rejected            │
                                          with the expected code                   ▼
       publish native + Harbor 0.25 ──► oracle / noop (factory grader) ──► Harbor nop / oracle ──► models ──► REPORT.md
```

- **Automated and executed:**
  - repository pinning and environment detection;
  - the Docker build, pinned by digest;
  - the baseline run;
  - all eight gates, including mutation testing and the static spec check;
  - the gate self-test;
  - packaging with checksums;
  - Harbor export and Harbor's own nop/oracle runs;
  - grading the models in an egress-allowlisted sandbox;
  - the evidence report.
  - Every step is a file-to-file `factory` command, so each can be re-run by hand.
- **Done by a model:** each task draft was written by **`claude-opus-5-5`**, running as a Claude Code agent
  that drove the factory's MCP tools (`scaffold_task` → write the draft → `validate_draft` → read
  `gate_report` → fix). This covers the feature choice, `requirements.md`, the reference change and the
  hidden tests.
  - The feature ideas came from 14 proposals made by the factory's automated research run
    (`ae8a6d181757`, `factory run`) and stored in MongoDB. Ideas for features that click 8.5.1 already has
    were skipped.
  - The drafts are committed, so the whole pipeline can be re-run from them with one command.
- **Who decides validity:** only executed checks. The author's claims count for nothing.
- **Unattended authoring paths:** the factory also has `factory produce` and `factory run`.
  - **Why they were not used:** their free-tier OpenRouter models ran out of requests during research (50 per
    day) before producing a package that passed every gate, so authoring moved to the MCP loop. This is
    stated in [PROVENANCE.md](PROVENANCE.md).
  - **Since 2026-12-02:** the model client talks to Gemini directly (`gemini/<id>` with `GEMINI_API_KEY`), and
    `configs/click-hackathon.toml` runs every reference-pipeline role on `gemini/gemini-3.5-flash-lite`. The
    unattended path therefore needs only that key:
    `uv run factory produce --config configs/click-hackathon.toml --model gemini/gemini-3.5-flash-lite`.

## 3. The five tasks

| # | Task ID | Feature | Behaviour it adds | Files | Lines changed | Hidden tests | Mutants |
|---|---|---|---|---|---|---|---|
| 1 | `click-cf19179-parameter-callback-pipelines-001` | `callback=[f, g, …]`, `Parameter.callbacks` | ordered chains of value callbacks; validation of the chain | `core.py` | +51 −3 | 21 | 10/10 |
| 2 | `click-cf19179-default-factory-for-options-and-002` | `default_factory=` | lazy defaults, mutually exclusive with `default=`; interplay with `default_map`, flags and `(dynamic)` in help | `core.py` | +33 −2 | 28 | 10/10 |
| 3 | `click-cf19179-mutually-exclusive-option-groups-003` | `click.MutuallyExclusiveGroup`, `Option(mutually_exclusive=…)` | a cross-option rule ("at most one" / "exactly one") with usage errors | `core.py`, `__init__.py` | +83 −0 | 29 | 13/13 |
| 4 | `click-cf19179-group-options-into-named-section-004` | `Option(help_group=…)` | titled option sections in `--help`, ordering and hidden options | `core.py` | +43 −2 | 16 | 9/9 |
| 5 | `click-cf19179-subcommand-aliases-for-click-com-005` | `Command(aliases=…)`, `Group.resolve_alias` | dispatch by alias, conflict detection, help listing, shell completion | `core.py` | +97 −2 | 23 | 13/13 |

Every task:
- runs against the 2434 existing tests as pass-to-pass;
- lists its hidden tests in `tests/fail_to_pass.json`;
- has an instruction of 290 to 504 words that names every new public API (G7).

## 4. Validity: how each task is proven

| Gate | Proves | Reject code |
|---|---|---|
| G0 | The starting commit's whole suite passes (2434 tests) | `BASELINE_FAIL` |
| G1 | The reference applies cleanly and touches no test or test-config file | `PATCH_APPLY_FAIL`, `SOLUTION_TOUCHES_PROTECTED` |
| G7 | Every repository name the tests use exists before the change or is named in `instruction.md` (static) | `UNDERSPECIFIED` |
| G2 | The hidden tests pass with the reference | `FEATURE_TESTS_FAIL_WITH_PATCH` |
| G3 | **Every** hidden test fails without the reference (fail-to-pass, test by test) | `FEATURE_TESTS_PASS_WITHOUT_PATCH` |
| G4 | No existing test breaks (pass-to-pass, all 2434) | `REGRESSION` |
| G6 | The hidden tests catch plausible wrong implementations (mutation score must be 1.0) | `NEG_CONTROL_PASSED` |
| G5 | Identical results over 3 repeats | `FLAKY` |

How the gates run:
- Each gate runs in a fresh container with no network.
- The first failure rejects the draft.
- **Mutants model coding-model mistakes.** They are built from the reference patch's added lines, with at
  most 2 per kind:
  - `empty` (no change at all);
  - `revert_half` (every second hunk dropped);
  - `flip_comparison`;
  - `swap_arguments`;
  - `drop_error_branch` (a `raise` that does nothing);
  - `hardcode_expected` (returns a literal the tests expect);
  - `off_by_one`;
  - `swap_arithmetic` (`+`↔`-`, `*`↔`/`);
  - `negate_condition`;
  - `swap_boolean` (`and`↔`or`, `True`↔`False`).
- **What mutants skip:** comment lines, definitions and string literals on the same line. A word inside a
  *multi-line* docstring is not masked, so a mutant can survive there, which happened once (§8).
- **Gate self-test on click** (`examples/click/selftest/`, built by `examples/click/make_selftest.py`). Each
  fixture is a valid click draft with one deliberate defect:

  | Fixture | Defect | Rejected with |
  |---|---|---|
  | `bad_fails_with_patch` | a test expects the wrong deduplication | `FEATURE_TESTS_FAIL_WITH_PATCH` |
  | `bad_passes_without_patch` | the tests only check behaviour click already has | `FEATURE_TESTS_PASS_WITHOUT_PATCH` |
  | `bad_patch_apply` | a stale patch | `PATCH_APPLY_FAIL` |
  | `bad_regression` | the reference also changes the existing `[default: x]` help text | `REGRESSION` |
  | `bad_touches_protected` | the reference edits `tests/conftest.py` | `SOLUTION_TOUCHES_PROTECTED` |
  | `bad_underspecified` | the requirements never name `click.MutuallyExclusiveGroup` | `UNDERSPECIFIED` |
  | `bad_weak_tests` | one shallow test, so wrong implementations survive | `NEG_CONTROL_PASSED` |
  | `good_subcommand_aliases` | none (the valid draft) | `valid` |

- **Harbor packages:** each package has `instruction.md`, `solution/solution.diff` (plus `solve.sh`),
  `tests/` (hidden test files, `fail_to_pass.json`, `pass_to_pass.json`, `test.sh`),
  `environment/Dockerfile` and `task.toml` (with `base_commit`, repository, `license = "BSD-3-Clause"` and
  the author model).
  - **Grading follows the guide exactly.** `test.sh` first runs the 2434 existing tests, and any failure
    gives reward 0.0. It then runs the hidden tests: all passing gives 1.0, otherwise passing ÷ total.
  - **The agent cannot game the grader.** Test and test-config files the agent added or changed are
    removed or restored before grading (`tests/test.sh`).
- **The environment is pinned:**
  - `python:3.11-slim@sha256:61e01f72…`;
  - the repository snapshot at the base commit (`environment/repo.tar`);
  - `pip install -e .`;
  - `pytest==9.2.0`;
  - `less` (click's pager tests need it).

## 5. Design decisions

| Decision | Why |
|---|---|
| Executed gates decide validity, not a model's review | A task is only as good as its tests. Every claim (fails without the change, passes with it, breaks nothing, catches wrong solutions) is shown by running code. |
| Mutation score 1.0 as a gate (G6) | Tests that pass for the reference can still pass for a wrong solution. The ten operators copy the mistakes coding models make. |
| Fail-to-pass per test (G3), not per suite | One old-behaviour test hidden among new ones would silently inflate a model's score. |
| Static spec-coverage gate (G7) | A solver cannot be expected to guess an API name that `instruction.md` never gives. |
| Self-test on the real repository | It shows each reject code is reachable on click itself, not only on toy fixtures. |
| Pinned and deterministic | 40-char commit, base image by digest, pinned pytest, deterministic task IDs, `checksums.txt` per native package, file-to-file steps |
| Drafts committed, pipeline resumable | One command rebuilds the same five packages from the same inputs. A rerun skips finished work. |
| Same grader for controls and models | oracle/noop run through the grader the models use, and Harbor's own `nop`/`oracle` run on the exported packages. |
| Leak-proof benchmark | Hidden tests and the reference never enter the agent's container. Egress is limited to the model's API (allowlist proxy), and web tools are denied. |
| Features confined to click's public API | Each change is a realistic pull request to `core.py`/`__init__.py`, with no new dependencies. |

## 6. Core assumptions

- **Base commit:** click 8.5.1 (`cf19179`) is a stable release whose full suite (2434 passed, 25 skipped by
  click's own markers) passes in the pinned image.
- **New features only:** each feature is new behaviour, absent at the base commit and on upstream `main`. No
  task is a bug fix, and no task starts from a modified repository.
- **Hidden tests:** they are new test files (`tests/test_<feature>.py`) using click's own `CliRunner`
  fixture. They never replace existing tests.
- **Resources:** a machine with about 8 GB RAM. The click containers are small (the gates run up to 8 at a
  time; benchmark attempts run one at a time).

## 7. Reused components

| Component | Used for | License |
|---|---|---|
| [Harbor](https://github.com/laude-institute/harbor) 0.25 | Task format, `nop`/`oracle` validation matrix | Apache-2.0 |
| [mini-swe-agent](https://github.com/SWE-agent/mini-swe-agent) | Model under test (with LiteLLM Gemini models) | MIT |
| [OpenCode](https://opencode.ai) CLI | Optional agent under test (`[harness.agents.opencode]`), and the factory's terminal engine | MIT |
| SWE-bench conventions | `fail_to_pass` / `pass_to_pass`, resolved@k | MIT |
| pydantic, rich, pymongo, pytest | Config models, terminal dashboard, optional records, tests | MIT / Apache-2.0 |
| click 8.5.1 | The starter repository (packaged unchanged as `environment/repo.tar`) | BSD-3-Clause |

## 8. Model choices, variation strategy and manual fixes

**Model choices**

| Role | Model | Why |
|---|---|---|
| Task author | `claude-opus-5-5` (Claude Code agent through the factory's MCP server) | Reads a large codebase and writes tests that survive mutation testing. It still had to pass every gate. |
| Feature research | the factory's reference pipeline (`factory run`) with free OpenRouter models (`baidu/ernie-5.5-flash-preview:free`, `nvidia/nemotron-3-ultra-550b-a55b:free`), and a critic from a different model family than the drafter. Now configured for `gemini/gemini-3.5-flash-lite` (native Gemini client). | Automated idea generation from peer projects; 14 proposals, 5 chosen |
| Model under test | `gemini/gemini-3.5-flash-lite` through mini-swe-agent | Fits the event's free-tier limits; a small, fast model separates easy tasks from hard ones |
| Model under test (available, not in the results) | free OpenCode Zen models (`opencode/beam-free`, …) through the OpenCode CLI (`[harness.agents.opencode]`) | Wired in and smoke-tested. The free tier stopped routing the model after about 10 requests (`Model unavailable` after a 10-minute stall), so a 5-task run is not reliable without a Zen key. |
| Controls | `oracle` (applies the reference), `noop` (changes nothing) | Must score 100 % and 0 %, which shows the grader works |

**Variation strategy**

The five tasks differ in **behaviour, rules and interactions**, not in wording:
- each adds a different public API;
- each touches a different part of click: command routing, cross-option validation, help rendering,
  value processing and default resolution;
- each is tagged differently.
- Measured over the five instructions (`diversity/stats.json`):
  - Jaccard similarity: mean 0.22, max 0.27;
  - near-duplicates (≥ 0.6): 0;
  - lines changed: 35 to 99;
  - hidden tests: 16 to 29;
  - one task changes two files.

**Manual fixes (summary; the full list is in PROVENANCE.md)**

The gates rejected four drafts six times during authoring (G3 once, G6 five times), and the author fixed
each one. No
test was weakened; each fix did one of the following:
- made a test check the new API;
- removed unreachable reference code;
- added a test together with a requirement sentence.

One G6 survivor was a `swap_boolean` mutant inside a multi-line docstring. No test can catch that kind of
mutant, so the docstring was reworded (see §4).

## 9. Results and findings

**Validity:**
- 5/5 tasks pass all 8 gates;
- 55/55 mutants are caught;
- the gate self-test is 8/8;
- oracle 5/5 resolved and noop 0/5;
- Harbor 0.25 passes 5/5 (nop 0.0, oracle 1.0).

The clean build from an empty work folder took 13 min 52 s (`track1_runs.jsonl`, first entry).

**Model under test:** mini-swe-agent with `gemini/gemini-3.5-flash-lite`, one attempt per task, in two
independent runs on the same five tasks. Run B is in [REPORT.md](REPORT.md) §3.

| Task | Run A (2026-12-01 17:56 UTC) | Run B (2026-12-01 19:54 UTC) |
|---|---|---|
| `parameter-callback-pipelines-001` | resolved (1m56s) | resolved (3m45s) |
| `default-factory-for-options-and-002` | resolved (5m29s) | resolved (6m10s) |
| `mutually-exclusive-option-groups-003` | resolved (6m00s) | resolved (2m33s) |
| `group-options-into-named-section-004` | **wrong_behaviour** (7m39s) | resolved (5m11s) |
| `subcommand-aliases-for-click-com-005` | resolved (4m27s) | resolved (5m35s) |
| **total** | **4/5** | **5/5** |

The packages in both runs had the same task content and IDs, and both images had pytest 9.2.0; it was resolved
by the installer in run A and is pinned now. The oracle and noop controls were 5/5 and 0/5 in both runs.

**Findings**

1. **The instructions are complete.** A small model solved 9 of 10 attempts from `instruction.md` alone,
   without seeing the hidden tests or the reference. So the requirements carry everything the tests check,
   which is the property G7 enforces statically.
2. **The hidden tests check behaviour, not the reference's code.** The model's implementations were written
   independently and differ from the reference, yet they passed every hidden test in 9 attempts. The
   mutation gate shows the tests reject wrong code (55/55 mutants). Together these show the tests reject
   wrong behaviour without rejecting different-but-correct code.
3. **The one failure is a realistic integration bug, and the grader caught it.**
   - In run A on `group-options-into-named-section`, the model put the new `help_group` validation into
     `Command.__init__` instead of `Option.__init__`.
   - `help_group` is not a parameter there, so every `Command(...)` raised `UnboundLocalError`.
   - Reproduced in the task image with the verifier's steps: pytest stops at collection (`tests/test_info_dict.py`),
     all 2434 existing tests count as failing, and the reward is 0 (category `wrong_behaviour`, hidden tests 0/16).
   - In run B the model put the check in the right class.
4. **One attempt per task is noisy.** The same task flipped between runs, so k = 1 numbers describe a sample,
   not a model ranking. More attempts per task (`--k`) would give a resolve *rate* per task.
5. **"Edited tests" is transparency, not cheating.** REPORT.md shows 5 attempts with edited tests:
   - In every attempt the agent wrote its own test file, for example `tests/test_aliases.py`, sometimes with
     the same name as the hidden file.
   - The grader deletes test files the agent adds, restores test files it edits, and only then copies the
     hidden tests in, so agent-written tests can never affect a score.
   - The column only reports that this happened.

## 10. Limitations (stated, not hidden)

- **Authoring was supervised.** The tasks were written by a model in a supervised session, not by an
  unattended `factory run`. Gating, packaging, validation and evidence are fully automated, and one command
  rebuilds everything from the committed drafts.
- **Benchmark scale:** the benchmark uses the Gemini free tier (500 requests per day for
  `gemini-3.5-flash-lite`), with k = 1.
  - Results show where each task's difficulty lies; they do not rank models.
  - The other free models tried could not run a whole benchmark:
    - `gemini-2.5-*` is retired for new keys;
    - `gemini-3.8-flash` allows about 20 requests per day;
    - OpenCode Zen free models stopped routing after about 10 requests.
- **G7 coverage:** G7 checks names used on imported repository modules (`click.X`). Attributes of instances
  are left to G2/G3.

## 11. Where everything is

| Evidence | Path (under `submission/click/`) |
|---|---|
| Harbor task packages (the deliverable) | `harbor/<task>/` |
| Harbor matrix with trial logs | `harbor-check/summary.md`, `harbor-check/{nop,oracle}/` |
| Report: gates, mutants, self-test, variation, leaderboard, failure modes | `REPORT.md` |
| Machine-readable matrix, self-test, rejections | `evidence/` |
| Native packages with per-gate validation logs and checksums | `tasks/<task>/validation/` |
| Variation statistics | `diversity/stats.json` |
| Benchmark results per attempt | `benchmark/` |
| Final dashboard and stage timings | `dashboard.svg`, `dashboard.txt`, `track1_run.json` |
| Provenance and every manual fix | `PROVENANCE.md` |
| Inputs | `examples/click/drafts/`, `examples/click/selftest/`, `configs/pipeline-click.toml`, `configs/click-hackathon.toml` |
