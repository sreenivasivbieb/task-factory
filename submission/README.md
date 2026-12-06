# Innodata AI Hackathon 2026 · Track 1 submission

- **Project** · Task Factory
- **Starter repository** · `pallets/click`, release `8.5.1` (Python, pytest)
- **Base commit** · `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Packages** · Five new feature-development tasks compatible with Harbor `0.25.x`

[Watch the walkthrough on YouTube](https://youtu.be/9SsNq0JPmi0) · [Set up the factory](../agent.md) · [Read the technical explanation](click/TECHNICAL_EXPLANATION.md)

## Submission checklist

| Participant guide deliverable | Where to review it |
| --- | --- |
| Runnable source and setup | [Factory source](../factory/), [judge setup guide](../agent.md), [one-command runner](../scripts/track1.sh) and [Click pipeline config](../configs/pipeline-click.toml) |
| Sample outputs pinned to the starter commit | [Five Harbor packages](click/harbor/) and [native packages with checksums and per-gate logs](click/tasks/) |
| Validation evidence and manual fixes | [Evidence report](click/REPORT.md), [gate matrix](click/evidence/validation_matrix.csv), [self-test](click/evidence/gate_selftest.json), [Harbor validation and trial logs](click/harbor-check/), and [authorship, rejections and interventions](click/PROVENANCE.md) |
| Technical explanation | [Architecture, assumptions, model choices, variation and limitations](click/TECHNICAL_EXPLANATION.md) |
| Walkthrough demo | [Watch on YouTube](https://youtu.be/9SsNq0JPmi0), [download MP4](click/demo/task-factory-demo.mp4?raw=1), [captions](click/demo/task-factory-demo.srt) and [chapter guide](click/DEMO.md) |

## The five tasks

| Feature | What changes in Click | Harbor package |
| --- | --- | --- |
| Chained parameter callbacks | Transform a value through an ordered sequence of callbacks | [Parameter callback pipelines](click/harbor/click-cf19179-parameter-callback-pipelines-001/) |
| Callable defaults | Compute an option or argument's default when needed | [Default factory](click/harbor/click-cf19179-default-factory-for-options-and-002/) |
| Mutually exclusive options | Enforce at-most-one or exactly-one rules across options | [Mutually exclusive option groups](click/harbor/click-cf19179-mutually-exclusive-option-groups-003/) |
| Grouped help rendering | Render options under named headings in command help | [Option help sections](click/harbor/click-cf19179-group-options-into-named-section-004/) |
| Subcommand aliases | Resolve alternate command names in dispatch, help and completion | [Subcommand aliases](click/harbor/click-cf19179-subcommand-aliases-for-click-com-005/) |

Each Harbor package includes `instruction.md`, `solution/`, `tests/`, `environment/` and `task.toml`. The environment carries a clean archive of the pinned commit. The tests directory includes separate `fail_to_pass.json` and `pass_to_pass.json` lists. The model under test receives the instruction and the baseline repository. The verifier supplies the hidden tests, and the oracle supplies the reference patch. [Package and scoring details](../agent.md#3-independently-validate-the-harbor-packages)

## Recorded results

| Check | Result | Evidence |
| --- | --- | --- |
| Click baseline | **2,434 passed**, 25 platform skips | [Provenance](click/PROVENANCE.md) |
| G0–G7 and stability | **5/5 valid**, three repeats | [Gate matrix](click/evidence/validation_matrix.csv) |
| Mutation testing | **55/55 caught** | [Evidence report](click/REPORT.md#1-validity-every-task-is-proven-by-executed-tests) |
| Gate self-test | **8/8 expected outcomes**, including seven intended rejections | [Self-test results](click/evidence/gate_selftest.json) |
| Harbor 0.25.0 | **5/5** passing both checks (`nop = 0.0`, `oracle = 1.0`) | [Harbor matrix](click/harbor-check/summary.md) |
| Agent benchmark | Gemini 3.5 Flash Lite resolved **5/5** with one attempt per task. An earlier run resolved 4/5 | [Leaderboard](click/benchmark/leaderboard.csv) · [Run comparison](click/TECHNICAL_EXPLANATION.md#9-results-and-findings) |

## Reproduce or inspect

Use the [judge setup guide](../agent.md) to install the project, Docker and Harbor. Run these commands from the repository root.

```bash
bash scripts/track1.sh status click
bash scripts/track1.sh click --replay submission/click/track1_build.log
uv run factory harbor-check submission/click/harbor --out workdir/judge-harbor
```

To rebuild the full submission, run `bash scripts/track1.sh click` in a fresh checkout. The command validates and packages the five model-authored drafts in `examples/click/drafts/`. For fresh feature generation, follow the reference-guided workflow in the judge guide. [Clean rebuild](../agent.md#2-rebuild-the-track-1-submission) · [Fresh generation](../agent.md#5-generate-new-click-tasks-from-the-pinned-repo)

## Submission folders

```text
submission/
├── README.md                 Submission checklist and task index
└── click/
    ├── demo/                 Final video, captions, visuals and media verification
    ├── harbor/               Five standalone Harbor packages
    ├── tasks/                Five native packages and per-gate logs
    ├── harbor-check/         Harbor matrix and verifier trial logs
    ├── evidence/             Validation matrix, self-test and rejection records
    ├── benchmark/            Agent attempts, leaderboard and failure modes
    ├── diversity/            Task variation measurements
    ├── REPORT.md             Results and evidence index
    ├── PROVENANCE.md         Authorship and manual fixes
    └── TECHNICAL_EXPLANATION.md
```

Click is the sole Track 1 starter in this submission. The Harbor evidence includes the latest complete `nop` and `oracle` trials for all five tasks. The run history preserves timings from the earlier clean build. Recorded executable and trial paths use portable labels. [Harbor evidence](click/harbor-check/) · [Run history](click/track1_runs.jsonl)
