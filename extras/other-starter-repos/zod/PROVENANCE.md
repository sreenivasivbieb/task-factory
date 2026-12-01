# colinhacks/zod: provenance and manual fixes

- **Starting commit:** `d40c329910436e528d3c26cb1b9179e05abebf05`, baseline 8472 tests passing (with the
  configuration below).
- **Author of all 5 tasks:** `claude-opus-5-5` (Claude Code agent via task-factory MCP tools), see
  `../PROVENANCE.md`. The model designed the features by reading `packages/zod/src/v4`.

| Task | Feature |
|---|---|
| `zod-d40c329-zodarray-unique-reject-duplicate-006` | `ZodArray.unique({ by?, message? })` |
| `zod-d40c329-zodnumber-decimals-limit-fractio-002` | `ZodNumber.decimals(max)` |
| `zod-d40c329-zodobject-exclusive-mutually-exc-003` | `ZodObject.exclusive(keys, { required? })` |
| `zod-d40c329-z-issuesbypath-group-error-issue-004` | `z.issuesByPath(error, mapper?)` (classic and mini) |
| `zod-d40c329-zodobject-renamekeys-typed-outpu-005` | `ZodObject.renameKeys(map)` (typed transform) |

## Environment / configuration fixes (`configs/zod-hackathon.toml`)

1. **Nub install.** The repository pins `packageManager: nub@0.8.3`, and the npm package called `nub` is an
   unrelated library, so `npm install -g nub@0.8.3` failed. The v0.8.3 GitHub release binary is now installed
   and pinned by SHA-256 (`249b0649…`), as zod's `CONTRIBUTING.md` installer does. `nub install
   --frozen-lockfile` runs afterwards.
2. **`@zod/treeshaking` excluded from the test command** (`--project '!@zod/treeshaking'`). Its 4 tests need a
   prebuilt `dist/` that is newer than `src/`. Every task patches `src/`, so these tests could never pass under
   the gates. They are bundle-size checks, not behaviour tests.
3. **`NODE_OPTIONS=--max-old-space-size=1792`** (`[env] env_vars`). The operator lowered the sandbox memory to
   2 GB to stop WSL2 running out of memory. At 2 GB, `tsc` (vitest's type-check) crashed (exit 134), and vitest
   then reported "no type errors", so type-level assertions passed vacuously. 1792 MB lets `tsc` finish inside
   2 GB (measured peak about 1.85 GB).
4. **Re-inspection.** After each `[env]` change, the cached `env_config.json` / `inspect.json` were moved aside
   (kept as `*.prev`, `*.prev2`) so that `prepare_repo` would re-inspect.
5. **`[gates] workers = 1`** (operator), so that the gates do not run out of memory under WSL2.
6. **mini-gemini agent:** the base image `node:24-slim` has no Python or pip, so the install step now installs
   `python3`/`python3-pip` first. `MSWEA_MODEL_RETRY_STOP_AFTER_ATTEMPT` was raised from 6 to 20 so that the
   agent waits out Gemini's per-minute free-tier limit.

## Gate / Harbor rejections and how they were fixed

1. **array-unique, G3 (twice):** every type-check case passed without the patch. The cause was environment
   item 3 above (`tsc` running out of memory), not the tests. Fixed by `NODE_OPTIONS`, with no test change.
2. **array-unique, Harbor oracle = 0.0 (task `-001`):** under Harbor's 4 GB limit, `tsc` completes and found a
   real type error in the reference (TS2525: `by` destructured without a default). The 2 GB gate type-check had
   missed it. The reference was fixed, re-validated as **`-006`** (all gates passed), and **`-001` was deleted**
   with the reason recorded in the review log.
3. **number-decimals, G6** (`off_by_one#2` survived): the mutant hit an unreachable `Number.isFinite` guard,
   since `z.number()` already rejects non-finite values. The dead guard was removed from the reference.
4. **exclusive, issuesByPath, renameKeys:** passed all gates on the first submission.

Drafts were also adjusted during local test runs before their first submission:
- tests expected `input` on issues, which zod only includes with `reportInput: true`, so the specs were
  clarified;
- a test used a required `z.any()` key;
- `Object.hasOwn` is not in the repo's TS lib;
- `renameKeys` needed `| undefined` under `exactOptionalPropertyTypes`.

Two validations started at the same time were killed by a WSL2 out-of-memory freeze, and were re-run one at a
time.

## Results

- **Harbor 0.25:** 5/5 pass (nop 0.0, oracle 1.0) on the final set (`harbor-check/summary.md`). The earlier
  run that included `-001` was 4/5.
- **oracle:** 5/5 resolved. **noop:** 0/5 resolved.
- **mini-gemini (`gemini-3.5-flash-lite`), incomplete:**
  - resolved `issuesByPath`, `array-unique-006` and `number-decimals`;
  - `exclusive` came back `wrong_behaviour`;
  - `renameKeys` was not run, because the session ended while the job was running.
  - An earlier run stopped after per-minute HTTP 429 errors.
