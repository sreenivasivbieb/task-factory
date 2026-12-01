# Coding Task Factory: evidence report

## Headline

- **5 validated feature tasks** across 1 repository and 1 language(s); 5/5 passed all 8 gates.
- **Reference solves every task, an empty patch solves none:** oracle 100%, noop 0% (graded by the same harness the models use).
- **Tests catch wrong solutions, not only missing ones:** 48 plausible-but-wrong mutants run, mean mutation score 100%.
- **The gates reject broken tasks:** gate self-test 0/0 fixtures got the expected verdict (0 known-bad drafts rejected with their exact reject code, 0 known-good accepted); 0 draft(s) rejected during generation.
- **Benchmark:** 1 model(s) under test, hidden tests, no internet except the model API.

**Reproduce everything:**

```sh
uv run factory run --config configs/zod-hackathon.toml
```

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
| zod-d40c329-z-issuesbypath-group-error-issue-004 | zod | L | 3 | 27 | 8472 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | ✅ | ✅ |
| zod-d40c329-zodarray-unique-reject-duplicate-006 | zod | L | 1 | 42 | 8472 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 8/8 | ✅ | ✅ |
| zod-d40c329-zodnumber-decimals-limit-fractio-002 | zod | L | 1 | 36 | 8472 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 12/12 | ✅ | ✅ |
| zod-d40c329-zodobject-exclusive-mutually-exc-003 | zod | L | 1 | 33 | 8472 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |
| zod-d40c329-zodobject-renamekeys-typed-outpu-005 | zod | L | 1 | 36 | 8472 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |

oracle ✅ = the reference solution resolves the task in the harness; noop ✅ = an empty solution does not.

## 2. Variation

| dimension | distribution |
|---|---|
| repositories | {'zod': 5} |
| languages | {'node': 5} |
| kinds | {'feature': 5} |
| size tier (S/M/L) | {'L': 5} |
| author | {'model': 5} |
| multi-file tasks | 1/5 |
| files touched | {'min': 1, 'median': 1, 'max': 3} |
| lines changed | {'min': 13, 'median': 25, 'max': 40} |
| hidden F2P tests | {'min': 27, 'median': 36, 'max': 42} |
| instruction similarity (Jaccard) | mean 0.233, max 0.333 |
| near-duplicates (≥ 0.6) | 0 |

Tags: error handling (3), api design (3), validation rule (3), data transformation (2), edge-case handling (2), cross-feature interaction (1), config or flag (1)

## 3. Benchmark

| model | tasks | resolved@k | pass@1 | hidden tests passed (mean) | wrong behaviour | regression | no change | timeout | edited tests | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-gemini:gemini/gemini-3.5-flash-lite | 5 | 60% | 60% | 95% | 2 | 0 | 0 | 0 | 5 |  |

### Per task (share of attempts resolved)

| task | mini-gemini:gemini/gemini-3.5-flash-lite | solved by |
|---|---|---|
| zod-d40c329-z-issuesbypath-group-error-issue-004 | 100% | 1/1 |
| zod-d40c329-zodarray-unique-reject-duplicate-006 | 100% | 1/1 |
| zod-d40c329-zodnumber-decimals-limit-fractio-002 | 100% | 1/1 |
| zod-d40c329-zodobject-exclusive-mutually-exc-003 | 0% | 0/1 |
| zod-d40c329-zodobject-renamekeys-typed-outpu-005 | 0% | 0/1 |

Unsolved by every model (2): zod-d40c329-zodobject-exclusive-mutually-exc-003, zod-d40c329-zodobject-renamekeys-typed-outpu-005

### Failure modes

- **mini-gemini:gemini/gemini-3.5-flash-lite:** wrong_behaviour: partial × 2; edited the tests (restored before grading) × 2

## 4. Files

- `evidence/validation_matrix.csv` — one row per task, every gate
- `evidence/gate_selftest.json`
- `evidence/rejections.jsonl`
- `diversity/stats.json`
- `benchmark/leaderboard.csv`, `benchmark/per_task.csv`, `benchmark/results.jsonl`, `benchmark/failure_modes.json`
- `tasks/<task_id>/` — the packages (instruction, hidden tests, reference solution, environment, validation logs)
