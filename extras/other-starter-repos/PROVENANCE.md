# Provenance and manual-intervention disclosure (Track 1)

This file states how the 15 submitted task packages (5 each for `pallets/click`,
`colinhacks/zod`, `open-source-parsers/jsoncpp`) were produced, and lists every
manual fix, as the participant guide requires ("documented manual fixes").
Per-repository details: `click/PROVENANCE.md`, `zod/PROVENANCE.md`,
`jsoncpp/PROVENANCE.md`.

## Who wrote the tasks

**All 15 tasks were written by a model, not by a human.** Model:
**`claude-opus-5-5` (Anthropic Claude Opus 5.5)**, running as a Claude Code agent
that drove this repository's task-factory **MCP tools** (`prepare_repo`,
`repo_context`, `scaffold_task`, `validate_draft`, `gate_report`,
`review_task`, `publish_tasks`, `harbor_check`, `run_benchmark`,
`build_evidence`).

For every task the model:

1. chose the feature (for click, from the factory's automated proposal research
   stored in MongoDB; for zod and jsoncpp, by reading the source itself);
2. wrote `requirements.md` (published as `instruction.md`), the reference
   solution (`after/` files, published as `solution/solution.diff`) and the
   hidden tests;
3. submitted the draft to the factory's executed gates (G0-G7), read the gate
   report on rejection, and fixed the draft.

The **human operator** gave the instructions (which repositories, how many
tasks, which steps), supplied the Gemini API key, restarted the MCP server, and
changed sandbox resource limits to stop WSL2 running out of memory. The human did
not write task requirements, solutions or tests.

**Validity was decided only by executed checks**, not by the author: every task
passed G0-G7 (baseline, patch applies, spec names every API, feature tests pass
with the patch and fail without it, no regression, all mutants caught = mutation
score 1.0, stable over 3 repeats), and the Harbor 0.25 validation matrix
(nop = 0.0, oracle = 1.0).

### How this relates to the "automated task factory" requirement

These packages were produced by an **LLM agent operating the factory's tools
interactively**, one draft at a time, not by an unattended `factory run`
(`run_reference_pipeline`). Gating, packaging, Harbor checks, benchmarking and
evidence are fully automated; authoring and fixing were done by the agent in a
supervised session. The disclosures below list every place where the agent or
the operator intervened.

## Correction of the "human" label (2026-11-30)

Until 2026-11-30 the packages, `list_tasks` and the evidence reports said
`model = "human"` / `author: human (claude-code (mcp))`. **That was wrong.** It
came from a tool default: `scaffold_task` does not write a `"model"` field into
the draft's `task.json`, and `factory/review/authoring.py` then falls back to
`generated_by.model = "human"`.

Correction applied (script: `submission/provenance_fix/fix_provenance.py`; backup at
`provenance-backup-20261130-100214.tgz` in the project root):

- `[generated_by]` in every stored `workdir/<repo>/tasks/<id>/task.toml` now says
  `model = "claude-opus-5-5"`, `author = "Claude Code agent (claude-opus-5-5)
  via task-factory MCP tools"`, plus a `request` describing how it was made; the
  `task.toml` line of each `checksums.txt` was updated, and every package still
  passes `verify_checksums`;
- a `note` event was appended to each task's review log
  (`workdir/<repo>/tasks/.review/log.jsonl`) recording the correction;
- every draft `task.json` now carries `"model": "claude-opus-5-5"`, so
  re-adding a draft reproduces the correct label;
- all three repos were republished to `submission/<repo>/harbor`. A file-hash
  comparison before and after shows that only `task.toml` (metadata) and
  `review_summary.json` changed; every `instruction.md`, solution, test and
  environment file is byte-identical, so earlier Harbor and benchmark results
  still apply to the same task content.

No task content, test, solution or gate result was changed by this correction.

## Terminal reproduction (2026-12-01)

To show that the result does not depend on the interactive session, the 15 drafts were committed to
`examples/<repo>/drafts/`. Each repository was then rebuilt from the terminal with one command:
`bash scripts/track1.sh <repo>`, which wraps `factory pipeline configs/pipeline-<repo>.toml` and
`factory harbor-check`.

- **What the run does:** it runs the gates again on a fresh clone, runs the gate self-test, publishes the
  packages, runs the oracle/noop checks and the Harbor matrix, and writes `submission/<repo>/pipeline/`.
- **Gate self-test fixtures:** they are new. Each one is a valid draft of that repository with one deliberate
  defect, and the gates must reject it with the matching code. The fixtures are built by
  `examples/<repo>/make_selftest.py`.
- **Results:** recorded in each repo's `PROVENANCE.md` and in `pipeline/track1_run.json`.

## Known gaps (stated, not hidden)

- The `gate_selftest` line in `submission/<repo>/evidence/REPORT.md` (original session) is 0/0. The gate
  self-test on the starter repositories is in `submission/<repo>/pipeline/REPORT.md` (see above).
- The factory's own unit tests: 241 pass and 1 fails (`test_run_script_runs_hidden_tests`), on a host without
  a `python` command (WSL only has `python3`). This is an environment issue (`apt install
  python-is-python3`), not a code change.
- The reports say "0 draft(s) rejected during generation" because the
  `validate_draft` path does not log to `rejections.jsonl`. In fact several
  drafts were rejected and fixed; every rejection is listed in the per-repo
  files.
- Model benchmark (mini-swe-agent + `gemini-3.5-flash-lite`, free tier) is
  incomplete for zod and jsoncpp (click: 4/5 resolved on 2026-12-01) because of Gemini free-tier rate and daily
  quota limits; see per-repo files. Oracle (100%) and noop (0%) controls are
  complete for all 15 tasks.
