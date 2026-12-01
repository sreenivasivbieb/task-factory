# Submission: Track 1 · Coding Task Factory · pallets/click

**Starter repository:** [`pallets/click`](https://github.com/pallets/click) (Python, pytest).
**Starting commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, release tag 8.5.1; 2434 existing tests pass.
**Tasks:** 5 new-feature tasks in Harbor 0.25 format, each tagged with the commit as `base_commit` in
`task.toml`.

| Deliverable (participant guide) | Where |
|---|---|
| Runnable source code with setup and run instructions | the repository; [README](../README.md#run-the-submission-in-one-command); `bash scripts/track1.sh click` |
| Sample outputs: task packages tagged to the starting commit | [`click/harbor/`](click/harbor/) (Harbor) and [`click/tasks/`](click/tasks/) (native, with gate logs and checksums) |
| Validation evidence: test logs, execution metrics, failure cases, manual fixes, mutation testing | [`click/REPORT.md`](click/REPORT.md), [`click/harbor-check/`](click/harbor-check/), [`click/evidence/`](click/evidence/), [`click/PROVENANCE.md`](click/PROVENANCE.md) |
| Technical explanation | [`click/TECHNICAL_EXPLANATION.md`](click/TECHNICAL_EXPLANATION.md) |
| Walkthrough demo | [`click/DEMO.md`](click/DEMO.md) (script of the video; the video link goes there) |

## The five tasks

| Task ID | Feature |
|---|---|
| `click-cf19179-parameter-callback-pipelines-001` | `callback=[f, g, …]`: ordered chains of parameter callbacks |
| `click-cf19179-default-factory-for-options-and-002` | `default_factory=` for options and arguments |
| `click-cf19179-mutually-exclusive-option-groups-003` | `click.MutuallyExclusiveGroup`: "at most / exactly one of these options" |
| `click-cf19179-group-options-into-named-section-004` | `Option(help_group=…)`: titled option sections in `--help` |
| `click-cf19179-subcommand-aliases-for-click-com-005` | `Command(aliases=…)`: subcommand aliases in dispatch, help and completion |

## Results at a glance

| Check | Result |
|---|---|
| Executed gates G0–G7 (fail-to-pass per test, 2434 pass-to-pass, mutation score 1.0, 3× stable) | **5/5 tasks**, **55/55 mutants caught** |
| Gate self-test on click (7 known-bad drafts + 1 good) | **8/8** expected verdicts |
| Grader sanity: oracle / noop | **100 % / 0 %** |
| Harbor 0.25 validation matrix | **5/5** (nop 0.0, oracle 1.0) |
| Model under test: mini-swe-agent + `gemini-3.5-flash-lite` | **5/5** resolved (4/5 in an earlier independent run; failure analysed in TECHNICAL_EXPLANATION §9) |
| Clean build from an empty work folder | one command, 13 min 52 s |

## Check it yourself

```sh
uv sync
bash scripts/track1.sh status click                          # the matrix below, from the files on disk
harbor run -p submission/click/harbor/<task> -a nop -k 1 -o /tmp/h --no-delete -y      # expect reward 0.0
harbor run -p submission/click/harbor/<task> -a oracle -k 1 -o /tmp/h --no-delete -y   # expect reward 1.0
bash scripts/track1.sh click                                 # rebuild everything (resumable)
```

![dashboard](click/dashboard.svg)

Outputs of the toy smoke test (`configs/hackathon.toml`) now go to `workdir/toy-smoke/`. The other two
starter repositories, tried during development, are in [`extras/`](../extras/README.md) and are not part of
the submission.
