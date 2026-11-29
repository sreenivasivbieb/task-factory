# Coding Task Factory: evidence report

## Headline

- **12 validated feature tasks** across 2 repositories and 2 language(s); 12/12 passed all 8 gates.
- **Reference solves every task, an empty patch solves none:** oracle 100%, noop 0% (graded by the same harness the models use).
- **Tests catch wrong solutions, not only missing ones:** 115 plausible-but-wrong mutants run, mean mutation score 100%.
- **The gates reject broken tasks:** gate self-test 16/16 fixtures got the expected verdict (14 known-bad drafts rejected with their exact reject code, 2 known-good accepted); 0 draft(s) rejected during generation.
- **Benchmark:** 0 model(s) under test, hidden tests, no internet except the model API.

**Reproduce everything:**

```sh
uv run factory pipeline configs/hackathon.toml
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
| toy-node-repo-074e964-filters-in-template-placeholders-003 | toy-node-repo | M | 1 | 5 | 22 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 4/4 | ✅ | ✅ |
| toy-node-repo-074e964-reading-time-estimate-004 | toy-node-repo | S | 1 | 4 | 22 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| toy-node-repo-074e964-sentence-splitting-and-average-s-001 | toy-node-repo | M | 2 | 5 | 22 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| toy-node-repo-074e964-slug-separator-and-length-option-002 | toy-node-repo | S | 1 | 4 | 22 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 10/10 | ✅ | ✅ |
| toy-python-repo-88c7462-amounts-with-a-currency-sign-and-004 | toy-python-repo | M | 1 | 5 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 11/11 | ✅ | ✅ |
| toy-python-repo-88c7462-bulk-discount-on-cart-lines-008 | toy-python-repo | S | 1 | 3 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| toy-python-repo-88c7462-buy-one-get-one-free-on-sku-b2-001 | toy-python-repo | M | 2 | 6 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 9/9 | ✅ | ✅ |
| toy-python-repo-88c7462-checkout-with-stock-reservation-003 | toy-python-repo | L | 5 | 9 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 16/16 | ✅ | ✅ |
| toy-python-repo-88c7462-regional-sales-tax-on-the-order-005 | toy-python-repo | L | 4 | 8 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 12/12 | ✅ | ✅ |
| toy-python-repo-88c7462-reject-tampered-quantities-amoun-007 | toy-python-repo | L | 3 | 27 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 13/13 | ✅ | ✅ |
| toy-python-repo-88c7462-save-and-restore-carts-as-plain-002 | toy-python-repo | M | 1 | 6 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 8/8 | ✅ | ✅ |
| toy-python-repo-88c7462-tag-lookups-that-scale-with-larg-006 | toy-python-repo | S | 1 | 4 | 28 | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | 5/5 | ✅ | ✅ |

oracle ✅ = the reference solution resolves the task in the harness; noop ✅ = an empty solution does not.

### Gate self-test: known-bad tasks must be rejected

| fixture | expected | got | ok |
|---|---|---|---|
| bad_fails_with_patch | FEATURE_TESTS_FAIL_WITH_PATCH | FEATURE_TESTS_FAIL_WITH_PATCH | ✅ |
| bad_flaky | FLAKY | FLAKY | ✅ |
| bad_passes_without_patch | FEATURE_TESTS_PASS_WITHOUT_PATCH | FEATURE_TESTS_PASS_WITHOUT_PATCH | ✅ |
| bad_patch_apply | PATCH_APPLY_FAIL | PATCH_APPLY_FAIL | ✅ |
| bad_regression | REGRESSION | REGRESSION | ✅ |
| bad_touches_protected | SOLUTION_TOUCHES_PROTECTED | SOLUTION_TOUCHES_PROTECTED | ✅ |
| bad_underspecified | UNDERSPECIFIED | UNDERSPECIFIED | ✅ |
| bad_weak_tests | NEG_CONTROL_PASSED | NEG_CONTROL_PASSED | ✅ |
| good_bulk_discount | valid | valid | ✅ |
| bad_fails_with_patch | FEATURE_TESTS_FAIL_WITH_PATCH | FEATURE_TESTS_FAIL_WITH_PATCH | ✅ |
| bad_flaky | FLAKY | FLAKY | ✅ |
| bad_passes_without_patch | FEATURE_TESTS_PASS_WITHOUT_PATCH | FEATURE_TESTS_PASS_WITHOUT_PATCH | ✅ |
| bad_patch_apply | PATCH_APPLY_FAIL | PATCH_APPLY_FAIL | ✅ |
| bad_regression | REGRESSION | REGRESSION | ✅ |
| bad_weak_tests | NEG_CONTROL_PASSED | NEG_CONTROL_PASSED | ✅ |
| good_reading_time | valid | valid | ✅ |

## 2. Variation

| dimension | distribution |
|---|---|
| repositories | {'toy-node-repo': 4, 'toy-python-repo': 8} |
| languages | {'node': 4, 'python': 8} |
| kinds | {'behavior_change': 2, 'feature': 10} |
| size tier (S/M/L) | {'L': 3, 'M': 5, 'S': 4} |
| author | {'human': 11, 'model': 1} |
| multi-file tasks | 5/12 |
| files touched | {'min': 1, 'median': 1.0, 'max': 5} |
| lines changed | {'min': 10, 'median': 23.5, 'max': 89} |
| hidden F2P tests | {'min': 3, 'median': 5.0, 'max': 27} |
| instruction similarity (Jaccard) | mean 0.088, max 0.19 |
| near-duplicates (≥ 0.6) | 0 |

Tags: API design (3), backward compatibility (3), data transformation (3), input validation (3), validation rule (3), edge-case handling (3), parsing (2), string formatting (2), cross-feature interaction (2), error handling (2), security-sensitive input (1), new module (1), text parsing (1), edge cases (1), public API export (1), new endpoint or command (1), cross-module feature (1), money and rounding (1), receipt output (1), security (1), serialization (1), scalability (1), performance or caching (1)

## 3. Benchmark

No model has been benchmarked yet: run `factory pipeline` with `[pipeline.benchmark] agents` set.

## 4. Files

- `evidence/validation_matrix.csv` — one row per task, every gate
- `evidence/gate_selftest.json`
- `evidence/rejections.jsonl`
- `diversity/stats.json`
- `benchmark/leaderboard.csv`, `benchmark/per_task.csv`, `benchmark/results.jsonl`, `benchmark/failure_modes.json`
- `tasks/<task_id>/` — the packages (instruction, hidden tests, reference solution, environment, validation logs)
