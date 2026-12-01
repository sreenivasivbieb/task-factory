# open-source-parsers/jsoncpp: provenance and manual fixes

- **Starting commit:** `93acc7b155048f1a66c43235cc205519f1e7a6ea` (version 1.10.0); baseline: 3 CTest suites
  passing.
- **Author of all 5 tasks:** `claude-opus-5-5` (Claude Code agent via task-factory MCP tools), see
  `../PROVENANCE.md`. The model designed the features after reading `include/json/*.h`, `src/lib_json/*.cpp`
  and `src/test_lib_json/main.cpp`.
- **Constraints followed:** each feature is a new header-only file in `include/json/`, plus one `#include` in
  `json.h`. No build file, `test/`, `tests/` or `src/test_lib_json/` file was changed. Every header compiles
  cleanly with `-Wall -Wextra -Wconversion -Wshadow -Wpedantic -Werror`.

| Task | Feature |
|---|---|
| `jsoncpp-93acc7b-json-pointer-rfc-6901-json-point-001` | `Json::Pointer` (RFC 6901) |
| `jsoncpp-93acc7b-json-applymergepatch-createmerge-002` | `applyMergePatch` / `createMergePatch` (RFC 7386) |
| `jsoncpp-93acc7b-json-flatten-unflatten-nested-va-003` | `flatten` / `unflatten` |
| `jsoncpp-93acc7b-json-computestats-structural-sta-004` | `computeStats` / `ValueStats` |
| `jsoncpp-93acc7b-json-parsejsonlines-writejsonlin-005` | `parseJsonLines` / `writeJsonLines` |

## Gate rejections

**None.** All 5 drafts passed G0-G7 on their first gate run (72/72 mutants caught).

Each draft was first checked locally in the factory image. These checks changed the drafts before their
first submission:
- **pointer:** error-message substrings were added to the spec and the tests, because a `RuntimeError`-only
  check could not tell "dangling `~`" from "invalid escape" (an `i + 1` → `i - 1` mutant);
- **flatten:** a reference bug was fixed, where `unflatten` silently turned a `null` leaf into an object;
- **stats:** one wrong expected value in a test was corrected.

## Terminal reproduction (2026-12-02, partial)

`bash scripts/track1.sh jsoncpp` (one CLI command, drafts from `examples/jsoncpp/drafts/`):
- **Gates:** clone and pin `93acc7b`; baseline: 3 CTest suites pass; **5/5 drafts valid again on their first
  gate run.**
- **Gate self-test, first run: 6/7.**
  - Six known-bad or good fixtures got their expected verdict.
  - The `bad_regression` fixture was rejected, but at G2 (build failure) instead of G4 (`REGRESSION`). It
    changed `json_writer.cpp`, and jsoncpp runs its unit tests as a post-build step
    (`JSONCPP_WITH_POST_BUILD_UNITTEST`), so the build itself failed.
  - The fixture now breaks only the `jsontestrunner` output, which only the CTest suites check.
  - Because the self-test step failed, the pipeline stopped before publish. Re-run with
    `rm workdir/pipeline-jsoncpp/jsoncpp/selftest.json && bash scripts/track1.sh jsoncpp`.

## Environment

The provided `configs/jsoncpp-hackathon.toml` was used unchanged (`[gates] workers = 1` was already set).

## Results

- **Harbor 0.25:** 5/5 pass (nop 0.0, oracle 1.0), `harbor-check/summary.md`.
- **oracle:** 5/5 resolved. **noop:** 0/5 resolved.
- **mini-gemini (`gemini-3.5-flash-lite`, timeout 900 s), incomplete:**
  - resolved `merge-patch` and `value-stats`;
  - `flatten` and `json-lines` hit `agent_error`: HTTP 429, the free-tier **daily** request quota (500
    requests per day) was exhausted;
  - after two errors in a row the harness stopped, so `json-pointer` was not run.
  - The report counts these three as "unsolved by every model", but they were not attempted to completion.
  - The leaderboard records `edited tests: 1` for one solved run. The verifier restores protected test files
    before grading, so it does not change the result.
