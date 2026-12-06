# Task Factory walkthrough

[Watch on YouTube](https://youtu.be/9SsNq0JPmi0) · [Download MP4](demo/task-factory-demo.mp4?raw=1) · [Captions](demo/task-factory-demo.srt) · [Architecture diagram](demo/architecture.png) · [Media verification](demo/verification.json)

The **5:05** walkthrough follows subcommand aliases through the Task Factory CLI and OpenCode-based TUI. It shows the Tavily adapter, critic, the Claude Code author connected over MCP, the pipeline architecture, and the complete 167-line reference diff. The recorded Click build, gate logs and saved Harbor and Gemini results show how the package was evaluated. The audio contains only Sarvam Manan narration.

| Time | Chapter |
| --- | --- |
| 0:00 | Task Factory opening |
| 0:06 | Pin Click and verify the recorded baseline |
| 0:28 | Tavily's feature search and query inputs |
| 0:52 | Critic policy, refinement, duplicate checks and author/test-writer wiring |
| 1:21 | The submitted author, Claude Code with Opus 5.5 via MCP |
| 1:46 | Recorded Click build from validation to publication |
| 2:12 | Architecture from discovery to independent grading |
| 2:30 | Subcommand aliases instruction and test package |
| 2:55 | Full reference diff, shown in file order |
| 3:30 | All eight validation gates, mutation testing and validator self-test |
| 4:06 | Harbor's independent `nop` and `oracle` results |
| 4:29 | OpenCode TUI `/tasks` and `/results` with the saved Gemini benchmark |
| 5:01 | Thank-you card |

## Follow the terminal walkthrough

After [setup](../../agent.md), run these commands from the repository root.

```bash
bash scripts/track1.sh status click
bash scripts/track1.sh click --replay submission/click/track1_build.log
uv run factory harbor-check submission/click/harbor --out workdir/judge-harbor
```

The first command reads the saved results and the second replays the committed log. The third starts new Docker validation and saves its own results. [Recorded evidence](REPORT.md) · [Independent Harbor matrix](harbor-check/summary.md)

## Open the same task in the TUI

For an interactive review, build the TUI engine, prepare a separate Click clone at the base commit, and launch Task Factory from that clone. [Terminal installation](../../docs/terminal.md)

```bash
factory_root="$PWD"
mkdir -p workdir/tui-demo
uv run python scripts/build_terminal.py workdir/tui-demo/opencode-engine
git clone https://github.com/pallets/click.git workdir/tui-demo/click
git -C workdir/tui-demo/click checkout --detach cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
cp configs/click-hackathon.toml workdir/tui-demo/click/factory.toml

cd "$factory_root/workdir/tui-demo/click"
"$factory_root/.venv/bin/task-factory" chat
```

The TUI reads a per-project task store. To open the aliases task, copy its native package into the demo project's store from a separate shell at the Task Factory root. The review actions apply to the demo copy.

```bash
task_id=click-cf19179-subcommand-aliases-for-click-com-005
tui_workdir=$(uv run python -c 'from pathlib import Path; from factory.terminal_ops import project_workdir; print(project_workdir(Path("workdir/tui-demo/click")).root)')
mkdir -p "$tui_workdir/tasks"
cp -a "submission/click/tasks/$task_id" "$tui_workdir/tasks/"
```

Open `/tasks`, select **Subcommand aliases for click commands and groups**, then choose **Show details**. The page displays the public instruction, base commit and test counts. To try a model attempt, run `/setup` with Docker, connect a provider with `/connect`, then use `/run-task` and inspect the verdict in `/results`. [TUI commands](../../docs/terminal.md#commands)
