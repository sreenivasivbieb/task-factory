# pallets/click: inputs of the Track 1 submission

`bash scripts/track1.sh click` (`configs/pipeline-click.toml`) builds the whole submission from this folder:

| Folder | What it is |
|---|---|
| `drafts/<task>/` | The 5 task drafts, written by `claude-opus-5-5` through the factory's MCP tools. Each has `requirements.md` (published as `instruction.md`), `after/` (the changed source files; the factory derives `solution.diff` from them), `tests/` (the hidden tests) and `task.json` (title, kind, tags, author model). |
| `selftest/<fixture>/` | Gate self-test: one valid draft and 7 known-bad drafts, each with one deliberate defect and the reject code it must get (`"expect"` in `task.json`) |
| `make_selftest.py` | Rebuilds `selftest/` from the valid drafts (`python examples/click/make_selftest.py`) |
| `factory.toml` | An earlier example configuration for click (not used by the submission) |

Rules the drafts follow:
- They target click 8.5.1 (`cf19179`).
- They change only `src/click/`.
- Their hidden tests are new files under `tests/`.
- They never edit an existing test.
- Any change to a draft is re-validated by every gate on the next run.
