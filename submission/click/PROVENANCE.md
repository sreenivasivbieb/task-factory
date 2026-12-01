# pallets/click: provenance, manual fixes and interventions

This file is part of the "Validation Evidence: … documented manual fixes" deliverable. It covers:
- who and what produced each task;
- every gate rejection and how it was fixed;
- every manual intervention.

## Summary

- **Starting commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, tag 8.5.1. Baseline: 2434 tests pass
  (25 are skipped by click's own markers).
- **Author of all 5 tasks:** **`claude-opus-5-5`**, running as a Claude Code agent that drove the
  task-factory MCP tools. Each package's `task.toml` records this as `model` / `author`.
  - The author wrote `requirements.md`, the reference change (`after/`) and the hidden tests.
  - **The human operator wrote none of them.** The operator chose the repository, gave the instructions,
    supplied API keys, restarted the MCP server and set the sandbox memory limits.
- **What decided validity:** only the factory's executed gates (G0-G7), the gate self-test and Harbor's
  nop/oracle runs.
- **How the packages in this folder were built:** in one unattended command from the committed drafts
  (`examples/click/drafts/`), `bash scripts/track1.sh click` (`configs/pipeline-click.toml`), on a fresh
  clone of the work folder. See `track1_run.json` and `dashboard.txt`. That run made no manual edits:
  `manual_edit = false` in every `task.toml`, and `review_summary.click.json` lists 0 edits.

## Where the features came from

The feature ideas were chosen by the model from the 14 proposals that the factory's automated research run
`ae8a6d181757` (`factory run`, free OpenRouter models) stored in MongoDB. Proposals for features that click
8.5.1 already has were skipped: hidden parameters, required options, deprecated parameters, argument
completion and argument help. None of the five features exists on click's upstream `main` either (checked at
`08b803c`, 2026-11-16).

| Task | Draft (`examples/click/drafts/`) | Source proposal | Feature |
|---|---|---|---|
| `click-cf19179-parameter-callback-pipelines-001` | `click-callback-pipeline` | `9a8f9ab90b0e` | `callback=[f, g, ...]`, `Parameter.callbacks` |
| `click-cf19179-default-factory-for-options-and-002` | `click-default-factory` | `bb9fa768c6ca` | `default_factory=` for options and arguments |
| `click-cf19179-mutually-exclusive-option-groups-003` | `click-mutually-exclusive-options` | `d5c8fd9bd2ac` | `click.MutuallyExclusiveGroup`, `Option(mutually_exclusive=...)` |
| `click-cf19179-group-options-into-named-section-004` | `click-option-help-groups` | `d37e4cf2e08f` | `Option(help_group=...)` help sections |
| `click-cf19179-subcommand-aliases-for-click-com-005` | `click-subcommand-aliases` | `b27085530d3a` | `Command(aliases=...)`, `Group.resolve_alias` |

## Gate rejections during authoring, and how they were fixed

These happened while the drafts were written (2026-11-28, MCP session). **No test was weakened.** Each fix
did one of the following:
- made a test check the new API;
- removed dead or untested reference code;
- added a test together with a matching requirement sentence.

1. **subcommand-aliases, G3** (`FEATURE_TESTS_PASS_WITHOUT_PATCH`):
   - `test_aliases_string_rejected` passed without the feature, because old click also raises `TypeError`
     for the unknown `aliases=` keyword.
   - The test now also asserts that `Command("x", aliases=["rm"]).aliases == ["rm"]`.
2. **mutually-exclusive, G6** (`NEG_CONTROL_PASSED`, `hardcode_expected#1` survived):
   - The mutant hit an untested `__repr__` in the reference.
   - The `__repr__` was removed; it is not part of the spec.
3. **default-factory, G6, three rounds:**
   - `swap_arguments#1` survived (`attrs.get(UNSET, "default")`). Added a test that a plain `Argument` stays
     required, plus a requirement sentence.
   - `swap_boolean#1` survived (`or` → `and` in `_default_explicit`). Added feature-switch tests (a factory
     default wins over options without a default), plus a requirement sentence.
   - `swap_boolean#2` survived (`and` → `or` in the help `(dynamic)` check). Added a test that `default_map`
     overrides `(dynamic)` in help, plus a requirement sentence.
4. **callback-pipeline, G6** (`swap_boolean#1` survived):
   - The mutant changed the word "or" inside a multi-line docstring of the reference, which no test can
     catch.
   - The docstring was reworded. This is a known limitation of the mutation operators; see
     TECHNICAL_EXPLANATION.md §4.

Before their first gate run, local test runs also led to changes in the callback-pipeline draft:
- a wrong expected value was corrected (`(2+1+2)*3 = 15`);
- a parameter-order assumption was fixed;
- the prompt case was dropped from the tests and the requirements, because click 8.5.1 already runs callbacks
  twice for prompted values, even with a single callback.

## Environment, configuration and tooling interventions

| When | What | Why |
|---|---|---|
| 2026-11-28 | Restarted the MCP server with `~/.local/bin` on `PATH` (operator) | `harbor_check` failed with "Harbor CLI not found" |
| 2026-11-28 | Restored `MSWEA_CONFIGURED=true` in `[harness.agents.mini-gemini]` | mini-swe-agent stopped at its interactive setup wizard |
| 2026-11-30 | Corrected the provenance label: `model = "human"` → `claude-opus-5-5` | `scaffold_task` did not write `"model"` to `task.json`, so the factory fell back to `"human"`. The drafts now carry `"model"`, so the packages built from them are labelled correctly from the start. |
| 2026-12-01 | Pinned `pytest==9.2.0` in `configs/click-hackathon.toml` (it was the unpinned latest) | Reproducibility: a later pytest release cannot change a task's results |
| 2026-12-01 | `[reference] out` moved from `submission/click/harbor` to `workdir/click/reference-out` | `factory run` must never overwrite the submitted packages |
| 2026-12-01 | Added the `opencode` agent (OpenCode CLI with Zen models) and the `opencode.ai` hosts to the egress allowlist; its run command loads the model catalog first | A second agent family. In the smoke test the free Zen model stopped routing after about 10 requests, so it is not in the results. |
| 2026-12-01 | Added gate self-test fixtures for click (`examples/click/selftest/`) | The earlier report had no self-test on the starter repository (0/0) |

## Results of the build in this folder

See `REPORT.md`, `harbor-check/summary.md` and `track1_run.json`. In short:
- 5/5 tasks pass all 8 gates;
- 55/55 mutants are caught;
- the gate self-test is 8/8;
- oracle resolves 100 % and noop 0 %;
- Harbor 0.25 passes 5/5 (nop 0.0, oracle 1.0).
- Benchmark (mini-swe-agent + `gemini-3.5-flash-lite`, k = 1): 5/5 resolved in the run recorded in REPORT.md,
  and 4/5 in an earlier independent run. That one failure is analysed in TECHNICAL_EXPLANATION.md §9.
- Every run is recorded in `track1_runs.jsonl`:
  1. a clean build (pipeline, Harbor, evidence);
  2. the benchmark;
  3. a final full build.
