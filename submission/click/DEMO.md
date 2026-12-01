# Walkthrough demo: script for the video (about 5 minutes)

The participant guide asks for "a video demonstration showing the pipeline operating end-to-end". The script
below shows the pipeline from a clean state to finished evidence. Record it in a WSL/Linux terminal at least
150 columns wide. Every command is real and can be repeated.

**Video link:** _add the link here after uploading_

## 0:00 · What it is (20 s)

Show the top of `README.md`:

> "Task Factory turns a repository into validated feature tasks. One command builds 5 Harbor tasks on
> pallets/click 8.5.1. Every task is proven by executed tests, including mutation testing, and Harbor's own
> nop/oracle runs."

## 0:20 · Inputs (40 s)

```sh
cat configs/pipeline-click.toml                 # repo + pinned 40-char commit + drafts + self-test fixtures
ls examples/click/drafts/                       # the 5 task drafts
ls examples/click/drafts/click-subcommand-aliases/   # requirements.md, after/ (reference), tests/ (hidden)
ls examples/click/selftest/                     # 7 known-bad drafts + 1 good one
```

## 1:00 · One command, live (2 min)

```sh
rm -rf workdir/pipeline-click                   # start from nothing
bash scripts/track1.sh click
```

Point at these while it runs:
- **preflight:** Docker, Harbor 0.25, git, memory.
- **stage 1:**
  - clone and pin, then the baseline run (2434 tests);
  - each task row filling in G0 … G5, its hidden tests and its mutants (for example "13/13");
  - the self-test table: each known-bad draft rejected with its own code.
- **stage 2:** the Harbor column filling with `✔ 0 / 1` (nop reward 0, oracle reward 1).
- **the final panel:** 5/5 tasks, 55/55 mutants, self-test 8/8, oracle 100 %, noop 0 %, Harbor 5/5.

For a shorter video, replay a recorded run at full speed:
`bash scripts/track1.sh click --replay workdir/logs/track1-click-<time>.log`.

## 3:00 · Open one package (1 min)

```sh
P=submission/click/harbor/click-cf19179-subcommand-aliases-for-click-com-005
cat $P/task.toml | head -20                     # base_commit, repository, license, author model
sed -n 1,25p $P/instruction.md                  # the only file the AI under test sees
head -30 $P/tests/test.sh                       # grader: 0 if a regression fails, else share of feature tests
cat $P/environment/Dockerfile                   # base image pinned by digest, pytest pinned
```

## 4:00 · Evidence and a model under test (1 min)

```sh
bash scripts/track1.sh status click             # the task matrix from the files on disk
sed -n 1,40p submission/click/REPORT.md         # headline, validity matrix, leaderboard
```

Optionally show the benchmark stage:
`bash scripts/track1.sh click --skip-harbor --benchmark mini-gemini:gemini/gemini-3.5-flash-lite`.
Then show which tasks the model solved and how it failed the others (REPORT.md §4–5).

## 4:40 · Close (20 s)

Show `submission/click/PROVENANCE.md` and say:

> "The tasks were written by a model (claude-opus-5-5), and every rejection and manual fix is listed. Only
> executed checks decide validity, and the whole build reruns from one command."
