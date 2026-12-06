# Task Factory judge guide

This is the **Innodata AI Hackathon Track 1 — Coding Task Factory** submission. The starter repository is `pallets/click` (Python and pytest), pinned to release `8.5.1` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`. The submitted packages, evidence and finished walkthrough are indexed in [the submission checklist](submission/README.md).

| What you want to evaluate | Entry point | What you need |
| --- | --- | --- |
| Inspect the submitted artifacts and recorded results | `bash scripts/track1.sh status click` | Project dependencies installed |
| Rebuild the five submitted tasks from their committed drafts | `bash scripts/track1.sh click` | Git, Docker with Compose v2, Python, uv, Harbor 0.25.x |
| Validate the packaged tasks independently | `uv run factory harbor-check submission/click/harbor --out workdir/judge-harbor` | Docker, Harbor 0.25.x |
| Generate fresh tasks from Click | `uv run factory run --config configs/click-hackathon.toml --count 5 --once --no-benchmark` | Docker, Harbor, MongoDB, model credentials and network access |
| Operate the factory from Claude Code | `factory-mcp` over local stdio | Claude Code login, Python MCP extra, and the dependencies of the operation you choose |

## 1. Set up the environment

Use Linux or an Ubuntu WSL2 shell with Docker running. On Windows, enable Docker Desktop's WSL integration for that distribution and install the project dependencies inside WSL. A fresh clone in the Linux filesystem, such as `~/task-factory`, keeps the virtual environment and mounts in the same environment. Plan for about 8 GB of RAM and space for Docker images and test logs. The first build downloads the upstream source, Docker layers and language dependencies. [Docker Engine installation](https://docs.docker.com/engine/install/) · [Docker Desktop WSL integration](https://docs.docker.com/desktop/features/wsl/)

Install Git and `uv` in that shell. Use Python 3.12 for the host setup. Task Factory supports Python 3.11+, and the Harbor 0.25.0 release used for the submission requires Python 3.12+. The packaged Click environment has its own Python version in its Dockerfile. [uv installation](https://docs.astral.sh/uv/getting-started/installation/) · [Harbor 0.25.0](https://pypi.org/project/harbor/0.25.0/)

```bash
git clone https://github.com/sreenivasivbieb/task-factory.git
cd task-factory

uv python install 3.12
uv sync --locked --python 3.12
uv tool install --python 3.12 'harbor==0.25.0'
export PATH="$(uv tool dir --bin):$PATH"
export HARBOR_BIN="$(command -v harbor)"

docker info --format '{{.ServerVersion}}'
docker compose version
harbor --version
uv run factory --help
```

Run the remaining commands from the repository root in that shell. For a source-code test pass without Docker tests or live model calls, use `uv run pytest -m 'not docker and not slow'`. The toy pipeline can also exercise the packaging and grading flow with `uv run factory pipeline configs/hackathon.toml --backend local`. Its outputs go to `workdir/toy-smoke/`. Use Docker for the submitted Click tasks. [Getting started](docs/getting-started.md)

## 2. Rebuild the Track 1 submission

```bash
bash scripts/track1.sh status click
bash scripts/track1.sh click
```

The status command reads the saved results. The build clones Click at the pinned commit, builds its Docker image, runs the upstream pytest baseline, validates the five committed drafts in `examples/click/drafts/`, runs the gate self-test, exports Harbor packages, runs the factory's `oracle` and `noop` checks, then runs Harbor's own `nop` and `oracle` matrix. The build uses `configs/pipeline-click.toml` and `configs/click-hackathon.toml`. A recorded clean build took about 14 minutes. Allow extra time for cold downloads and slower hosts. The rebuild works without model credentials, MongoDB or Claude Code. [Submission walkthrough](docs/hackathon.md)

The build writes `submission/click/`, with live logs in `workdir/logs/` and intermediate state in `workdir/pipeline-click/`. It refreshes the checked-in output directory, so use a separate fresh checkout if you want to compare the rebuild with the submitted files. Rerun the same command to resume and reuse completed pipeline work. Use `--force` to rerun pipeline stages and add `--plain` for CI or narrow terminals. Check the Harbor summary for the verdict on all five tasks. [Pipeline configuration](configs/pipeline-click.toml) · [Saved run record](submission/click/track1_run.json)

After installing the project dependencies, replay the recorded build with this command.

```bash
bash scripts/track1.sh click --replay submission/click/track1_build.log
```

## 3. Independently validate the Harbor packages

The following command runs both validation passes against all five submitted packages and writes a fresh matrix under `workdir/`.

```bash
uv run factory harbor-check submission/click/harbor --out workdir/judge-harbor
cat workdir/judge-harbor/summary.md
```

To grade one task independently, run Harbor directly.

```bash
task=submission/click/harbor/click-cf19179-subcommand-aliases-for-click-com-005
harbor run -p "$task" -a nop -k 1 -o workdir/judge-harbor-direct/nop --no-delete -y
harbor run -p "$task" -a oracle -k 1 -o workdir/judge-harbor-direct/oracle --no-delete -y
```

| Check | Expected reward | What to confirm in the verifier log |
| --- | --- | --- |
| `nop` | `0.0` | Existing tests pass on the baseline and new feature tests fail |
| `oracle` | `1.0` | The reference patch applies and regression and feature tests pass |

Any regression failure sets the reward to `0.0`. Otherwise the score is the fraction of feature tests that pass. A `null` reward indicates an environment or execution failure. Check `result.json`, the trial log and `verifier/test-stdout.txt` before interpreting a zero reward, since a failed regression also produces zero. [Recorded Harbor summary and trial logs](submission/click/harbor-check/)

Each Harbor task has `instruction.md`, `solution/solution.diff` and `solution/solve.sh`, `tests/`, `environment/`, and `task.toml`. The `tests/` directory contains the verifier script, hidden feature tests, and the `fail_to_pass.json` and `pass_to_pass.json` lists. The Dockerfile builds from `environment/repo.tar`, a clean archive of the pinned commit that is already in each package. The coding agent receives the baseline repository and the instruction. The verifier gets the hidden tests, and the Oracle gets the reference patch. [Example package](submission/click/harbor/click-cf19179-subcommand-aliases-for-click-com-005/)

## 4. Start MongoDB for fresh generation and records

The release rebuild and Harbor validation work from local files. The reference pipeline requires a reachable MongoDB instance for profiles, proposals, run state and queued benchmark jobs. With `TASK_FACTORY_MONGO_URI` set, the standard file-based flows also mirror task records, review events and harness results into MongoDB. Packages remain on disk in both workflows. [Deployment](docs/deployment.md) · [Reference state store](factory/reference/store.py)

```bash
docker compose up -d --wait mongo
export TASK_FACTORY_MONGO_URI=mongodb://127.0.0.1:27017/task_factory
docker compose exec -T mongo mongosh --quiet task_factory --eval 'db.runCommand({ ping: 1 }).ok'
uv run factory db status
```

The ping should print `1`. A new database can have zero records. After a rebuild, use `uv run factory db sync --path workdir/pipeline-click/click` and then `uv run factory db status` to inspect the mirrored data. Sync uses stable record IDs and can be repeated. The Compose service binds to `127.0.0.1:27017` for local evaluation and persists state in its `mongo-data` volume. Stop it with `docker compose stop mongo` when finished. [Compose configuration](docker-compose.yml)

### Run the factory in its own container

For a containerized CLI with Python, Node, Git, `gh`, Docker CLI and Harbor already installed, use the wrapper on Linux or WSL2. It starts Compose's `factory` service on demand, uses `mongodb://mongo:27017/task_factory` inside Compose and shares the host Docker daemon and checkout with task containers.

```bash
bash scripts/factory-docker factory --help
bash scripts/factory-docker bash scripts/track1.sh click
```

Use the host/WSL CLI in the following sections for Gemini and Claude Code. The Compose service passes a specific list of environment variables and does not forward `GEMINI_API_KEY` by default. [Container wrapper](scripts/factory-docker) · [Compose environment](docker-compose.yml)

## 5. Generate new Click tasks from the pinned repo

Complete the Docker, Harbor and MongoDB setup above. Use an authorized provider key within the event's limits. The committed Click config uses the `gemini/gemini-3.5-flash-lite` model ID. Confirm access to the configured model with your account, or set the relevant `[reference.models]` entries in a local copy of `configs/click-hackathon.toml` to an accessible model. `--model` supplies defaults for roles without explicit configuration and can also supply quota fallbacks. Keep provider keys in the shell environment. A GitHub token (`GH_TOKEN` or `GITHUB_TOKEN`) helps with API rate limits, and `TAVILY_API_KEY`, `BRAVE_SEARCH_API_KEY` or `SERPAPI_API_KEY` can enable web research. [Click config](configs/click-hackathon.toml) · [Reference pipeline](docs/reference-pipeline.md)

```bash
# Export TASK_FACTORY_MONGO_URI as shown above first.
read -rsp 'Gemini API key: ' GEMINI_API_KEY; echo
export GEMINI_API_KEY

click_base=cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
click_config=configs/click-hackathon.toml

uv run factory load --repo https://github.com/pallets/click --commit "$click_base" --config "$click_config"
uv run factory inspect --config "$click_config"
uv run factory run --config "$click_config" --count 5 --once --no-benchmark
uv run factory proposals list --config "$click_config"
uv run factory report --config "$click_config" --print
```

To supply a local Click clone, check it out at `click_base` and pass its absolute path to `--repo`. Use a clean checkout with Git history. `load` makes a separate pinned copy and `inspect` builds the image and runs the baseline. [Repository loader](factory/repo/loader.py)

The reference pipeline profiles Click, researches peer capabilities, checks novelty and testability, writes a reference patch and separate hidden tests, repairs rejected drafts within its run limits, and validates the survivors with the gates and Harbor. The target is five distinct feature packages. Yield depends on the model, research and validation results, so use `report.md` and `proposals list` to diagnose a short run. The output is `workdir/click/reference-out/`, with research and model-response snapshots under `workdir/click/reference/snapshots/`. `[reference] continuous = true` in a local config with `--once` omitted keeps the factory producing batches until interrupted. [Reference pipeline stages and output](docs/reference-pipeline.md)

The optional benchmark of the submitted five tasks uses the same Gemini credential and the repository's `mini-gemini` harness adapter. It records a separate evaluation of the solver after task validation. The saved leaderboard includes one attempt per task. [Harness](docs/harness.md) · [Recorded leaderboard](submission/click/benchmark/leaderboard.csv)

```bash
bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite
```

## 6. Connect Claude Code over MCP

Install Claude Code and sign in. Run Claude from the same Linux or WSL shell as the factory so the server inherits the Docker context, `PATH`, `HARBOR_BIN` and any provider or database variables you exported. [Claude Code setup](https://code.claude.com/docs/en/setup) · [Claude Code MCP](https://code.claude.com/docs/en/mcp)

```bash
uv sync --locked --python 3.12 --extra mcp
claude mcp add --transport stdio --scope local task-factory -- uv run --locked --extra mcp factory-mcp
claude mcp list
claude
```

In Claude Code, open `/mcp` and confirm `task-factory` is connected. For project-scoped registration, `cp mcp.example.json .mcp.json` provides the same stdio server through the checked-in template. Choose one registration method. Other stdio clients can use the same `uv` command and args, launched from the repository or with `TASK_FACTORY_HOME` set to the absolute checkout path. MCP communicates over stdin/stdout and needs no separate network port or MongoDB MCP server. [MCP configuration template](mcp.example.json) · [MCP guide](docs/mcp.md)

The `task-factory` server supports the following workflows.

| Workflow | Tools and arguments |
| --- | --- |
| Inspect the submission | `read_report(report_path="submission/click/REPORT.md")` |
| Build and grade the five committed drafts | `run_pipeline(pipeline_file="configs/pipeline-click.toml")`, poll `job_status(job_id)`, then run `harbor_check(tasks="submission/click/harbor", out="workdir/mcp-harbor")` and poll again |
| Prepare Click for authoring | `prepare_repo(source="https://github.com/pallets/click", commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1", workdir="workdir/click", config="configs/click-hackathon.toml")`, then poll and call `repo_context(workdir="workdir/click")` |
| Author and publish a new feature | Use the `author_task` prompt or `scaffold_task` with `workdir="workdir/click"`. Write `requirements.md`, `after/` and `tests/` in the returned draft folder. Use `validate_draft` with that workdir and the Click config, inspect `gate_report` if rejected, approve via `review_task`, then call `publish_tasks` with `format="harbor"` and an output under `workdir/` |
| Launch reference-guided generation | After MongoDB, provider and Click preparation, use `run_reference_pipeline(config="configs/click-hackathon.toml", count=5, once=true)`. The configured benchmark also runs by default through this tool. Use the CLI in §5 for a generation-only run |

Pass the Click config and workdir explicitly since several server defaults use the toy fixture. Background job metadata and logs are under `workdir/.mcp-jobs/`. Use MCP only in the judge/operator session. Tools such as `show_task` can read the reference and hidden tests, so keep the server out of the coding agent's evaluation environment. [MCP implementation](factory/mcp_server.py)

## 7. Review the architecture and submitted evidence

| Layer | Responsibilities and entry points |
| --- | --- |
| Ingest and baseline | `factory/repo/` pins and inspects the source. `factory/ecosystems.toml` describes the project's language tools. `factory/sandbox/` and `factory/runner/` build the environment and execute tests |
| Generate and review | `factory/reference/` implements research, proposal review, multi-role authoring and repair. `factory/generation/` is the direct model-driven generator behind `factory produce`. `factory/review/` tracks approvals, edits and rejections |
| Validate and package | `factory/validation/` applies G0–G7 and injects mutations in disposable sandboxes. `factory/packaging/` assembles task bundles, verifies native checksums and exports Harbor packages |
| Evaluate and report | `factory/harness/` grades agents against hidden tests and records attempt outcomes. `factory/evidence.py` builds matrices, diversity statistics and the leaderboard. `scripts/track1.py` orchestrates the submission dashboard and recorded replay |
| Optional interfaces | `factory/mcp_server.py` exposes operator workflows. `factory/records.py` mirrors file records. The [terminal UI](docs/terminal.md) uses a separately built engine. The [SWE miner](docs/swe-miner.md) uses Node 22.18+ and `gh` to mine PR-based tasks independently of the Click submission |

The gates run in order **G0** green baseline, **G1** applicable patch with protected test/configuration files, **G7** specified API coverage, **G2** features pass with the patch, **G3** features fail on the baseline, **G4** regression tests still pass, **G6** tests catch deliberate reference changes, and **G5** results stay stable across repeated runs. The submitted Click configuration requires three stability repeats, zero known baseline failures and a mutation score of 1.0 on the generated variants. [Gated pipeline](docs/gated-pipeline.md)

The five features vary in observable behavior. They cover chained parameter callbacks, callable defaults, mutually exclusive options, grouped help rendering, and alias resolution across dispatch, help and completion. The provenance file records the upstream revision checked for novelty, the link from each proposal to its draft, Claude Code with `claude-opus-5-5` as the draft author, and the human operator's configuration and provenance interventions. [Technical explanation](submission/click/TECHNICAL_EXPLANATION.md) · [Provenance and fixes](submission/click/PROVENANCE.md)

The recorded baseline is **2,434 passing tests** and 25 platform-specific skips. The submission has **5/5 valid packages**, **55/55 detected mutants**, **8/8 expected self-test verdicts**, and **5/5 tasks passing both Harbor checks**. [Evidence report](submission/click/REPORT.md) · [Harbor matrix](submission/click/harbor-check/summary.md)

| Deliverable | Judge's evidence |
| --- | --- |
| Runnable source | [`README.md`](README.md), [`scripts/track1.sh`](scripts/track1.sh), [`configs/pipeline-click.toml`](configs/pipeline-click.toml) |
| Sample output packages | [Harbor-ready tasks](submission/click/harbor/) and [native tasks with gate logs](submission/click/tasks/) |
| Validation, failures and metrics | [Evidence report](submission/click/REPORT.md), [gate matrix](submission/click/evidence/validation_matrix.csv), [gate self-test](submission/click/evidence/gate_selftest.json), [Harbor matrix](submission/click/harbor-check/summary.md), [benchmark results](submission/click/benchmark/results.jsonl) |
| Technical explanation and disclosure | [Design and variation](submission/click/TECHNICAL_EXPLANATION.md) and [authorship and observed fixes](submission/click/PROVENANCE.md) |
| Walkthrough | [Finished walkthrough](submission/click/demo/task-factory-demo.mp4), [captions](submission/click/demo/task-factory-demo.srt), [chapter guide](submission/click/DEMO.md) and [recorded build log](submission/click/track1_build.log) |

## 8. Troubleshooting

| Symptom | What to check |
| --- | --- |
| `docker info` fails or returns a socket permission error | Start Docker and check daemon access from the same shell. On Windows, confirm Docker Desktop integration for your WSL distribution |
| `Harbor CLI not found` or version mismatch | Run `harbor --version`. Put `$(uv tool dir --bin)` on `PATH`, export `HARBOR_BIN` if needed, and restart the MCP client from that shell |
| Port `27017` is occupied or MongoDB is unreachable | Check `docker compose ps` and `docker compose logs mongo`. Use a reachable existing MongoDB URI or change the host port mapping in `docker-compose.yml` and update `TASK_FACTORY_MONGO_URI` to match |
| Build, gate or Harbor run stalls | Read the live log in `workdir/logs/`. Check Docker memory, disk space and registry access. For Harbor, inspect the trial's logs and `result.json`, then rerun the matrix after correcting the environment |
| Provider returns `401`, `429` or a model routing error | Check the key, model ID and available quota. Check the configured per-role models in `configs/click-hackathon.toml`. Committed packages can still be rebuilt and graded offline from model services |
| MCP connects but runs against a toy repo, or cannot find the database | Reopen Claude from the configured shell and pass the Click config and workdir explicitly. Read the corresponding job log under `workdir/.mcp-jobs/` |
