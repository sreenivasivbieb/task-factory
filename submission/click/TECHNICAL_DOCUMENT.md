# Automated Coding Task Factory: Technical Document

## Innodata AI Hackathon — Track 1

**Repository under test:** [pallets/click](https://github.com/pallets/click) at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (v8.5.1)
**Pipeline:** `task-factory` — automated reference-guided coding task generation
**Date:** November 28, 2026

---

## 1. Executive Summary

We built and ran an **automated pipeline** that generates validated, benchmark-ready coding tasks from an open-source repository. Starting from `pallets/click` (the Python CLI framework), the pipeline:

1. **Profiled** the repository's architecture, test suite, and design patterns
2. **Scouted** peer projects (Typer, rich-click, Textual) to identify capability gaps
3. **Researched** 14 distinct feature proposals through multi-lane exploration
4. **Authored** 5 high-quality feature tasks with reference solutions and hidden test suites
5. **Validated** every task through 8 automated Docker-isolated gates (G0–G7)
6. **Exported** to Harbor schema 1.4 format for standardized benchmarking
7. **Benchmarked** with oracle (100%) and noop (0%) sanity checks

**Result:** 5 validated tasks, all passing all 8 gates with **100% mutation score** (55 mutants across 10 operators), zero near-duplicates, and correct oracle/noop separation.

---

## 2. Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    AUTOMATED PIPELINE                           │
│                                                                 │
│  P1 Profile ──► P2 Scout ──► P5 Research ──► P6-P8 Author      │
│  (repo map)    (3 peers)    (14 proposals)   (5 tasks)         │
│                                                                 │
│  ┌──────────────────────────────────────────────────────┐       │
│  │           VALIDATION (Docker-isolated)                │       │
│  │  G0 Baseline → G1 Patch → G7 Spec → G2 Pass →       │       │
│  │  G3 Fail → G4 No-regress → G6 Mutation → G5 Stable  │       │
│  └──────────────────────────────────────────────────────┘       │
│                              │                                   │
│                              ▼                                   │
│  Harbor Export ──► Benchmark (oracle/noop) ──► Evidence Report  │
└─────────────────────────────────────────────────────────────────┘
```

### 2.1 Stage Details

| Stage | Purpose | Implementation |
|-------|---------|---------------|
| **P1 Profile** | Map repo structure, test framework, entry points, design patterns | LLM-driven analysis of `click/` source tree, `pytest` config, `__init__.py` exports |
| **P2 Scout** | Find peer projects for gap analysis | GitHub search + scoring (capability overlap, design fit, maturity, ecosystem); selected `fastapi/typer`, `simonw/click-app`, `Textualize/textual` |
| **P5 Research** | Generate diverse feature proposals | 3 research lanes × multiple rounds → 14 proposals exploring CLI aliases, option groups, callbacks, help formatting, default handling |
| **P6–P8 Author** | Write requirements, reference solution, hidden tests | Claude Code via MCP `scaffold_task` → `validate_draft` loop with iterative gate repairs |
| **G0–G7 Gates** | Validate in offline Docker containers | Each gate is an independent container run; first failure rejects the draft |
| **Harbor Export** | Package for standardized benchmarking | Schema 1.4 `task.toml` + instruction.md + solution/ + tests/ + environment/ |
| **Benchmark** | Verify oracle resolves, noop doesn't | Built-in harness with configurable agents |

### 2.2 Gate Definitions

| Gate | What it proves | How |
|------|---------------|-----|
| **G0** | Baseline suite passes on unmodified repo | Run all 2,434 existing tests |
| **G1** | Reference patch applies cleanly, touches no test files | `git apply` + file-path check |
| **G7** | Spec names every API symbol the hidden tests import | Static analysis of test imports vs. spec |
| **G2** | Hidden tests pass with the reference solution applied | pytest on feature tests + reference patch |
| **G3** | Hidden tests fail without the reference solution | pytest on feature tests only (no patch) |
| **G4** | No existing test breaks after applying the reference | Full suite re-run with patch |
| **G6** | Plausible-but-wrong mutants are caught by hidden tests | 10 mutation operators × reference code |
| **G5** | Same results on repeated runs (stability) | 3× deterministic re-runs of G2 |

### 2.3 Mutation Operators (G6)

All 10 operators applied to every task; 100% kill rate required:

1. `empty` — delete the patch entirely
2. `revert_half` — revert half the hunks
3. `flip_comparison` — `<` ↔ `>`, `<=` ↔ `>=`, `==` ↔ `!=`
4. `swap_arguments` — swap function call arguments
5. `drop_error_branch` — remove error-handling blocks
6. `hardcode_expected` — replace computed values with constants
7. `off_by_one` — ±1 on numeric literals/indices
8. `swap_arithmetic` — `+` ↔ `-`, `*` ↔ `/`
9. `negate_condition` — `if cond` → `if not cond`
10. `swap_boolean` — `True` ↔ `False`

---

## 3. The 5 Validated Tasks

### Task 1: Subcommand Aliases
**ID:** `click-cf19179-subcommand-aliases-for-click-com-001`
**Feature:** Add `aliases=["rm", "delete"]` parameter to `Command`/`Group` so multiple names dispatch to the same handler. Includes alias conflict detection, completion support, help display, and token normalization compatibility.
- **Files changed:** 1 (`src/click/core.py`) — 97 lines added, 2 removed
- **Hidden tests:** 23 fail-to-pass, 2,434 pass-to-pass
- **Mutants:** 13/13 killed (100%)

### Task 2: Mutually Exclusive Option Groups
**ID:** `click-cf19179-mutually-exclusive-option-groups-002`
**Feature:** New `MutuallyExclusiveGroup` class allowing commands to declare option sets where at most one (or exactly one) may be given. Integrates with `Command.parse_args` for validation.
- **Files changed:** 2 (`src/click/core.py`, `src/click/__init__.py`) — 83 lines added
- **Hidden tests:** 29 fail-to-pass, 2,434 pass-to-pass
- **Mutants:** 13/13 killed (100%)

### Task 3: Group Options into Named Help Sections
**ID:** `click-cf19179-group-options-into-named-section-003`
**Feature:** Add `help_group="Authentication"` to options so `--help` shows them under titled sections instead of one flat list. Purely visual; no parsing changes.
- **Files changed:** 1 (`src/click/core.py`) — 43 lines added, 2 removed
- **Hidden tests:** 16 fail-to-pass, 2,434 pass-to-pass
- **Mutants:** 9/9 killed (100%)

### Task 4: `default_factory` for Options and Arguments
**ID:** `click-cf19179-default-factory-for-options-and-004`
**Feature:** Explicit `default_factory=callable` parameter to distinguish "this callable IS the default" from "call this to GET the default". Mutual exclusion with `default=`.
- **Files changed:** 1 (`src/click/core.py`) — 33 lines added, 2 removed
- **Hidden tests:** 28 fail-to-pass, 2,434 pass-to-pass
- **Mutants:** 10/10 killed (100%)

### Task 5: Parameter Callback Pipelines
**ID:** `click-cf19179-parameter-callback-pipelines-004`
**Feature:** Allow `callback=` to accept a list of callables executed in order, each receiving `(ctx, param, value)` and passing its return as the next's input.
- **Files changed:** 1 (`src/click/core.py`) — 51 lines added, 3 removed
- **Hidden tests:** 21 fail-to-pass, 2,434 pass-to-pass
- **Mutants:** 10/10 killed (100%)

### Variation Analysis

| Dimension | Distribution |
|-----------|-------------|
| Tags | api design (4), config/flag (2), data transform (2), validation (2), error handling (2), edge-case (1), cross-feature (1), new endpoint (1) |
| Multi-file tasks | 1/5 (20%) |
| Lines changed | min 35, median 54, max 99 |
| Hidden test count | min 16, median 23, max 29 |
| Instruction similarity (Jaccard) | mean 0.222, max 0.274 |
| Near-duplicates (≥0.6) | 0 |

---

## 4. Technology Stack

| Component | Technology |
|-----------|-----------|
| **Pipeline framework** | `task-factory` (Python 3.14, MongoDB, Docker) |
| **Research models** | OpenRouter free tier: `baidu/ernie-5.5-flash-preview:free`, `nvidia/nemotron-3-ultra-550b-a55b:free` |
| **Authoring agent** | Claude Code + MCP (task-factory MCP server with `scaffold_task`, `validate_draft` tools) |
| **Validation sandbox** | Docker containers (offline, 4GB RAM, 2 CPUs) |
| **Mutation testing** | Built-in AST-level mutation engine (10 operators) |
| **Export format** | Harbor schema 1.4 |
| **Benchmark harness** | Built-in harness with oracle/noop agents |
| **Database** | MongoDB 8.0 (proposal/task state management) |

### 4.1 MCP Server Integration

The `task-factory` MCP server exposes the pipeline as tool calls for Claude Code:

| MCP Tool | Purpose |
|----------|---------|
| `factory_overview` | Pipeline status and configuration summary |
| `scaffold_task` | Create a new task draft (requirements + solution + tests) |
| `validate_draft` | Run G0–G7 gates in Docker on a draft |
| `review_task` | Approve or delete a validated task |
| `list_proposals` | Read research proposals from MongoDB |
| `publish_tasks` | Export approved tasks to Harbor format |
| `harbor_check` | Verify Harbor `nop=0.0` and `oracle=1.0` |
| `run_benchmark` | Execute oracle/noop/model benchmarks |
| `build_evidence` | Generate `REPORT.md` with validation matrix |

---

## 5. Proposal Selection Strategy

The automated research phase (P1–P5) generated **14 proposals**. Five were selected for task authoring based on:

1. **Feasibility:** Changes confined to `src/click/core.py` (and `src/click/__init__.py`), no breaking changes to public API
2. **Testability:** Features can be thoroughly tested with deterministic assertions (no flaky timing/network tests)
3. **Diversity:** Each task exercises a different aspect of click's architecture:
   - Command dispatch (aliases)
   - Argument validation (mutual exclusion)
   - Help rendering (option groups)
   - Value processing (default_factory, callback pipelines)
4. **Peer-inspired:** Proposals informed by capability gaps identified in Typer, rich-click, and Textual
5. **Mutation resilience:** Features that produce measurable, killable code changes (not just config/docstring tweaks)

---

## 6. Validation Results

### Full Gate Matrix

| Task | G0 | G1 | G7 | G2 | G3 | G4 | G6 | G5 | Mutants | Oracle | Noop |
|------|----|----|----|----|----|----|----|----|---------|--------|------|
| subcommand-aliases-001 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |
| mutually-exclusive-002 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |
| option-help-groups-003 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| default-factory-004 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |
| callback-pipelines-004 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |

**Totals:** 5/5 tasks pass all 8 gates. 55/55 mutants killed (100%).

### Harbor Validation Matrix (Harbor 0.25.0)

| Task | nop (expect 0.0) | oracle (expect 1.0) | Result |
|------|-------------------|---------------------|--------|
| default-factory-004 | 0.0 | 1.0 | ✅ pass |
| option-help-groups-003 | 0.0 | 1.0 | ✅ pass |
| mutually-exclusive-002 | 0.0 | 1.0 | ✅ pass |
| callback-pipelines-004 | 0.0 | 1.0 | ✅ pass |
| subcommand-aliases-001 | 0.0 | 1.0 | ✅ pass |

### Benchmark Leaderboard

| Agent | Sanity | Tasks | Resolved@k=1 | pass@1 | Mean Hidden Tests Passed |
|-------|--------|-------|---------------|--------|--------------------------|
| oracle | ✅ | 5 | 100% | 1.0 | 100% |
| noop | ✅ | 5 | 0% | 0.0 | 0% |

---

## 7. Reproducibility

```bash
# Prerequisites
export TASK_FACTORY_MONGO_URI=mongodb://127.0.0.1:27017/task_factory
docker run -d --name task-factory-mongo -p 127.0.0.1:27017:27017 mongo:8.0

# Full pipeline
cd ~/task-factory
uv run factory load --repo https://github.com/pallets/click \
  --commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
  --config configs/click-hackathon.toml
uv run factory inspect --config configs/click-hackathon.toml
uv run factory run --config configs/click-hackathon.toml --count 5 --once --wait

# Or via MCP (Claude Code)
claude mcp add task-factory -- wsl -d Ubuntu --cd ~/task-factory -- \
  env TASK_FACTORY_MONGO_URI=mongodb://127.0.0.1:27017/task_factory \
  .venv/bin/python -m factory.mcp_server
```

---

## 8. Code Contributions

### Files Modified in `task-factory`

| File | Change |
|------|--------|
| `factory/model_client.py` | Added exponential-backoff retry (4 attempts) for HTTP 429/5xx errors with `Retry-After` support; trimmed whitespace on URL/key env vars |
| `factory/mcp_server.py` | Added 6 new MCP tools: `run_reference_pipeline`, `list_proposals`, `publish_tasks`, `harbor_check`, enhanced `run_benchmark` and `build_evidence` |
| `factory/config.py` | Added `generativelanguage.googleapis.com` to `MODEL_API_HOSTS` egress allowlist |
| `factory/harness/agents.py` | Added `GEMINI_API_KEY`, `MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT=6`, and `LITELLM_LOCAL_MODEL_COST_MAP=True` to `mini-swe-agent` |
| `factory/harness/runner.py` | Stripped leading/trailing whitespace from forwarded secret environment variables |
| `factory/reference/harbor.py` | Fallback lookup for `~/.local/bin/harbor` when `HARBOR_BIN` and `PATH` omit it (enables MCP `harbor_check`) |
| `factory/commands.py` | Flushed console stream per task during `harness run` so piped output updates live |
| `tests/test_mcp_server.py`, `tests/test_harness.py`, `tests/test_reference.py` | Updated MCP tool assertions and added tests for Gemini config, stripped secrets, and Harbor binary fallback |
| `configs/click-hackathon.toml` | Full hackathon configuration: sandbox, gates, harness (`mini-gemini` env/allowlist), reference models, benchmark |

### Test Suite Status

- **244 passed**, 44 deselected (Docker-dependent tests skipped outside containers)
- All MCP server tests pass: `uv run --extra mcp pytest tests/test_mcp_server.py -v` → 2 passed

---

## 9. Lessons Learned

1. **Free-tier API limits are real constraints.** OpenRouter's 50 requests/day on free models exhausted during P5 Research, requiring a pivot to Claude Code MCP authoring for P6–P8.

2. **Mutation testing catches weak tests.** Initial drafts had tests that passed without the feature (G3 failures) or didn't catch all mutants (G6 failures). The gate-repair loop required 6 iterations across all 5 tasks.

3. **Cross-family critic matters.** Using different model families (ERNIE for drafting, Nemotron for critique) catches more issues than self-review with the same model.

4. **Harbor needs Docker Compose V2.** The `harbor` CLI requires `docker compose` (not `docker-compose`), which isn't installed by default in many Docker setups.

5. **MCP as a pipeline interface works.** Exposing the pipeline through MCP tools let an AI agent (Claude Code) drive the full generation + validation loop interactively, compensating for model API limitations.

---

## 10. Deliverables

| Deliverable | Location |
|-------------|----------|
| 5 Harbor task packages | `submission/click/harbor/` |
| Validation matrix CSV | `submission/click/evidence/evidence/validation_matrix.csv` |
| Diversity statistics | `submission/click/evidence/diversity/stats.json` |
| Benchmark leaderboard | `submission/click/evidence/benchmark/leaderboard.csv` |
| Evidence report | `submission/click/evidence/REPORT.md` |
| Technical document | `submission/click/TECHNICAL_DOCUMENT.md` |
| Configuration | `configs/click-hackathon.toml` |
