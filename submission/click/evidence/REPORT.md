# Coding Task Factory: evidence report

## Headline

- **5 validated feature tasks** across 1 repository and 1 language(s); 5/5 passed all 8 gates.
- **Reference solves every task, an empty patch solves none:** oracle 100%, noop 0% (graded by the same harness the models use).
- **Tests catch wrong solutions, not only missing ones:** 55 plausible-but-wrong mutants run, mean mutation score 100%.
- **The gates reject broken tasks:** gate self-test 0/0 fixtures got the expected verdict (0 known-bad drafts rejected with their exact reject code, 0 known-good accepted); 0 draft(s) rejected during generation.
- **Benchmark:** 1 model(s) under test, hidden tests, no internet except the model API.

## 1. Validity: every task is proven by executed tests

Each gate runs in a fresh offline container; the first failure rejects the task. G7 is static (no container).

| Gate | Proves |
|---|---|
| G0 | baseline suite passes |
| G1 | reference patch applies, touches no tests |
| G7 | spec names every API the tests use |
| G2 | hidden tests pass with the reference |
| G3 | hidden tests fail without it |
| G4 | no existing test breaks |
| G6 | plausible-but-wrong mutants are caught |
| G5 | same results on repeats |

| task | repo | tier | files | F2P | P2P | G0 | G1 | G7 | G2 | G3 | G4 | G6 | G5 | mutants | oracle | noop |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| click-cf19179-default-factory-for-options-and-004 | click | L | 1 | 28 | 2434 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |
| click-cf19179-group-options-into-named-section-003 | click | L | 1 | 16 | 2434 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| click-cf19179-mutually-exclusive-option-groups-002 | click | L | 2 | 29 | 2434 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |
| click-cf19179-parameter-callback-pipelines-004 | click | L | 1 | 21 | 2434 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |
| click-cf19179-subcommand-aliases-for-click-com-001 | click | L | 1 | 23 | 2434 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |

oracle ✅ = the reference solution resolves the task in the harness; noop ✅ = an empty solution does not.

## 2. Variation

| dimension | distribution |
|---|---|
| repositories | {'click': 5} |
| languages | {'python': 5} |
| kinds | {'feature': 5} |
| size tier (S/M/L) | {'L': 5} |
| author | {'claude-code (mcp)': 5} |
| multi-file tasks | 1/5 |
| files touched | {'min': 1, 'median': 1, 'max': 2} |
| lines changed | {'min': 35, 'median': 54, 'max': 99} |
| hidden F2P tests | {'min': 16, 'median': 23, 'max': 29} |
| instruction similarity (Jaccard) | mean 0.222, max 0.274 |
| near-duplicates (≥ 0.6) | 0 |

Tags: api design (4), config or flag (2), data transformation (2), validation rule (2), error handling (2), edge-case handling (1), cross-feature interaction (1), new endpoint or command (1)

## 3. Benchmark

| model | tasks | resolved@k | pass@1 | hidden tests passed (mean) | wrong behaviour | regression | no change | timeout | edited tests | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-gemini:gemini/gemini-3.5-flash-lite | 5 | 60% | 60% | 62% | 1 | 0 | 0 | 0 | 5 |  |

### Per task (share of attempts resolved)

| task | mini-gemini:gemini/gemini-3.5-flash-lite | solved by |
|---|---|---|
| click-cf19179-default-factory-for-options-and-004 | 100% | 1/1 |
| click-cf19179-group-options-into-named-section-003 | 100% | 1/1 |
| click-cf19179-mutually-exclusive-option-groups-002 | 0% | 0/1 |
| click-cf19179-parameter-callback-pipelines-004 | 100% | 1/1 |
| click-cf19179-subcommand-aliases-for-click-com-001 | 0% | 0/1 |

Unsolved by every model (2): click-cf19179-mutually-exclusive-option-groups-002, click-cf19179-subcommand-aliases-for-click-com-001

### Failure modes

- **mini-gemini:gemini/gemini-3.5-flash-lite:** broke existing tests × 2; edited the tests (restored before grading) × 2; wrong_behaviour: partial × 1; build_error × 1

## 4. Files

- `evidence/validation_matrix.csv` — one row per task, every gate
- `evidence/gate_selftest.json`
- `evidence/rejections.jsonl`
- `diversity/stats.json`
- `benchmark/leaderboard.csv`, `benchmark/per_task.csv`, `benchmark/results.jsonl`, `benchmark/failure_modes.json`
- `tasks/<task_id>/` — the packages (instruction, hidden tests, reference solution, environment, validation logs)
