# Coding Task Factory: evidence report

## Headline

- **5 validated feature tasks** across 1 repository and 1 language(s); 5/5 passed all 8 gates.
- **Reference solves every task, an empty patch solves none:** oracle 100%, noop 0% (graded by the same harness the models use).
- **Tests catch wrong solutions, not only missing ones:** 72 plausible-but-wrong mutants run, mean mutation score 100%.
- **The gates reject broken tasks:** gate self-test 0/0 fixtures got the expected verdict (0 known-bad drafts rejected with their exact reject code, 0 known-good accepted); 0 draft(s) rejected during generation.
- **Benchmark:** 1 model(s) under test, hidden tests, no internet except the model API.

**Reproduce everything:**

```sh
uv run factory run --config configs/jsoncpp-hackathon.toml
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
| jsoncpp-93acc7b-json-applymergepatch-createmerge-002 | jsoncpp | L | 2 | 20 | 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 12/12 | ✅ | ✅ |
| jsoncpp-93acc7b-json-computestats-structural-sta-004 | jsoncpp | L | 2 | 18 | 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 12/12 | ✅ | ✅ |
| jsoncpp-93acc7b-json-flatten-unflatten-nested-va-003 | jsoncpp | L | 2 | 20 | 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 17/17 | ✅ | ✅ |
| jsoncpp-93acc7b-json-parsejsonlines-writejsonlin-005 | jsoncpp | L | 2 | 21 | 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 14/14 | ✅ | ✅ |
| jsoncpp-93acc7b-json-pointer-rfc-6901-json-point-001 | jsoncpp | L | 2 | 22 | 3 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 17/17 | ✅ | ✅ |

oracle ✅ = the reference solution resolves the task in the harness; noop ✅ = an empty solution does not.

## 2. Variation

| dimension | distribution |
|---|---|
| repositories | {'jsoncpp': 5} |
| languages | {'cpp': 5} |
| kinds | {'feature': 5} |
| size tier (S/M/L) | {'L': 5} |
| author | {'model': 5} |
| multi-file tasks | 5/5 |
| files touched | {'min': 2, 'median': 2, 'max': 2} |
| lines changed | {'min': 84, 'median': 112, 'max': 188} |
| hidden F2P tests | {'min': 18, 'median': 20, 'max': 22} |
| instruction similarity (Jaccard) | mean 0.248, max 0.317 |
| near-duplicates (≥ 0.6) | 0 |

Tags: error handling (3), edge-case handling (3), data transformation (2), api design (2), new endpoint or command (2), cross-feature interaction (1), performance or caching (1), validation rule (1)

## 3. Benchmark

| model | tasks | resolved@k | pass@1 | hidden tests passed (mean) | wrong behaviour | regression | no change | timeout | edited tests | cost $ |
|---|---|---|---|---|---|---|---|---|---|---|
| mini-gemini:gemini/gemini-3.5-flash-lite | 2 | 100% | 100% | 100% | 0 | 0 | 0 | 0 | 1 |  |

### Per task (share of attempts resolved)

| task | mini-gemini:gemini/gemini-3.5-flash-lite | solved by |
|---|---|---|
| jsoncpp-93acc7b-json-applymergepatch-createmerge-002 | 100% | 1/1 |
| jsoncpp-93acc7b-json-computestats-structural-sta-004 | 100% | 1/1 |
| jsoncpp-93acc7b-json-flatten-unflatten-nested-va-003 | - | 0/1 |
| jsoncpp-93acc7b-json-parsejsonlines-writejsonlin-005 | - | 0/1 |
| jsoncpp-93acc7b-json-pointer-rfc-6901-json-point-001 | - | 0/1 |

Unsolved by every model (3): jsoncpp-93acc7b-json-flatten-unflatten-nested-va-003, jsoncpp-93acc7b-json-parsejsonlines-writejsonlin-005, jsoncpp-93acc7b-json-pointer-rfc-6901-json-point-001

## 4. Files

- `evidence/validation_matrix.csv` — one row per task, every gate
- `evidence/gate_selftest.json`
- `evidence/rejections.jsonl`
- `diversity/stats.json`
- `benchmark/leaderboard.csv`, `benchmark/per_task.csv`, `benchmark/results.jsonl`, `benchmark/failure_modes.json`
- `tasks/<task_id>/` — the packages (instruction, hidden tests, reference solution, environment, validation logs)
