"""Track 1 in one command: the task factory on a starter repository, with a live terminal dashboard.

    bash scripts/track1.sh click                 # or zod, jsoncpp, all
    bash scripts/track1.sh click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite
    bash scripts/track1.sh status                # the submission's task matrix (click), from the files on disk
    bash scripts/track1.sh status all            # every configured repository: valid tasks, self-test, Harbor
    bash scripts/track1.sh click --replay workdir/logs/track1-click-<time>.log   # replay a saved run

Stages (each one is a plain ``factory`` command; the full output is kept in
``workdir/logs/track1-<repo>-<time>.log``, so any stage can be redone by hand):

  0 preflight   Docker, Harbor 0.25.x, git, memory, API keys (names only, never values)
  1 pipeline    factory pipeline configs/pipeline-<repo>.toml
                clone + pin commit -> build image + baseline (G0) -> drafts through gates G0-G7
                -> gate self-test (known-bad drafts) -> publish native + Harbor -> oracle / noop
  2 harbor      factory harbor-check <out>/harbor   (nop must be 0.0, oracle 1.0)
  3 benchmark   factory harness run --agent A --model M   (only with --benchmark)
  4 evidence    factory pipeline ... --only evidence   (REPORT.md, validation matrix, leaderboard)

The dashboard has one row per task: the gates it passed, its hidden tests and mutants, the oracle and
noop checks, the Harbor matrix and every benchmarked model. Data comes from the factory's own report files
(``validation/report.json``, ``selftest.json``, ``harbor-check/summary.json``, ``benchmark/results.jsonl``),
with the command output as a live fallback. At the end the final dashboard is saved as
``<out>/dashboard.svg`` and ``<out>/dashboard.txt``.

The factory itself is unchanged: this script only runs its commands in order and shows what they do.
A run is resumable: finished work is skipped and shown as cached.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from rich import box
from rich.console import Console, Group
from rich.live import Live
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.rule import Rule
from rich.spinner import Spinner
from rich.table import Table
from rich.text import Text

ROOT = Path(__file__).resolve().parent.parent
REPOS = {
    "click": ("pallets/click", "Python · pytest"),
    "zod": ("colinhacks/zod", "TypeScript · vitest"),
    "jsoncpp": ("open-source-parsers/jsoncpp", "C++ · CMake/CTest"),
}
SUBMISSION = "click"  # the starter repository of the hackathon submission; the others are extras
GATES = ("G0", "G1", "G7", "G2", "G3", "G4", "G6", "G5")
GATE_LEGEND = ("gates in order: G0 baseline · G1 patch applies · G7 spec names every API · G2 tests pass with "
               "the patch · G3 fail without it · G4 no regression · G6 mutants caught · G5 stable ×3")
SANITY = ("oracle", "noop")
BOX_CHARS = set("─━═│┃║┏┓┗┛┡┩└┘┌┐├┤┼╇╈┳┻╋╭╮╰╯╔╗╚╝┬┴╞╡╪╤╧ ")
ACCENT = "cyan"
c = Console(highlight=False)

RE_CMD = re.compile(r"^\$ factory (.*)$")
RE_BASELINE = re.compile(r"baseline: \{'passed': (\d+), 'failed': (\d+)")
RE_VERDICT = re.compile(r"INFO\s+(\S+): (valid|rejected)(?: \[(\w+)\])? \(([\d.]+)s\)")
RE_ADDED = re.compile(r"^added (\S+) \((\w+)\) -> (\S+)")
RE_GATE = re.compile(r"^\s+(G\d)\s+(pass|fail|FAIL|skip|SKIP)\b")
RE_SELF = re.compile(r"selftest (ok|BAD)\s+(\S+)\s+expected\s+(\S+)\s+got\s+(\S+)")
RE_SELF_TOTAL = re.compile(r"(\d+)/(\d+) fixtures got the expected verdict")
RE_HARBOR = re.compile(r"^(pass|FAIL)\s+nop=(\S+)\s+oracle=(\S+)\s+(\S+)$")
RE_OUTCOME = re.compile(r"^\s+([a-z_]+)\s+(\S+-\d{3}) \(attempt (\d+), agent ([\d.]+|None)s\)")
RE_RATE = re.compile(r"([\w.:/-]+) · resolved@(\d+) (\d+%)")


def fmt_s(s: float | None) -> str:
    if s is None:
        return ""
    m, s = divmod(int(round(s)), 60)
    h, m = divmod(m, 60)
    return f"{h}h{m:02d}m" if h else f"{m}m{s:02d}s" if m else f"{s}s"


def short_id(task_id: str) -> str:
    """click-cf19179-subcommand-aliases-for-click-com-005 -> subcommand-aliases-for-click-com-005"""
    parts = task_id.split("-", 2)
    return parts[2] if len(parts) == 3 and re.fullmatch(r"[0-9a-f]{7}", parts[1]) else task_id


def pipeline_cfg(repo: str) -> tuple[Path, dict]:
    pfile = Path(f"configs/pipeline-{repo}.toml")
    return pfile, tomllib.loads((ROOT / pfile).read_text(encoding="utf-8"))["pipeline"]


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# --------------------------------------------------------------------------- model


@dataclass
class Stage:
    key: str
    name: str
    detail: str
    command: str = ""
    state: str = "pending"  # pending | running | ok | warn | failed | skipped
    started: float | None = None
    seconds: float | None = None
    exit: int | None = None
    note: str = ""


@dataclass
class TaskRow:
    name: str  # draft folder name, or the task id when the task has no draft here
    task_id: str = ""
    state: str = "queued"  # queued | running | valid | rejected
    cached: bool = False
    code: str = ""
    started: float | None = None
    seconds: float | None = None
    gates: dict = field(default_factory=dict)
    from_report: bool = False
    caught: int | None = None
    mutants: int | None = None
    f2p: int | None = None
    cells: dict = field(default_factory=dict)  # column -> (ok, text)


@dataclass
class Fixture:
    name: str
    expect: str
    got: str = ""
    ok: bool | None = None
    cached: bool = False


class Board:
    """Everything the dashboard shows; fed line by line and from the factory's files."""

    def __init__(self, repo: str, *, track_stages: bool = False):
        self.repo = repo
        self.slug, self.lang = REPOS[repo]
        self.pfile, pc = pipeline_cfg(repo)
        self.job = pc["repos"][0]
        self.commit = self.job.get("commit", "")
        self.out, self.root = Path(pc["out"]), Path(pc["root"])
        self.store = ROOT / self.root / repo / "tasks"
        self.runs = ROOT / self.root / repo / "runs"
        self.stages: list[Stage] = []
        self.rows: list[TaskRow] = []
        self.fixtures: list[Fixture] = []
        self.agents: list[str] = []  # benchmark columns, in order of appearance
        self.rates: dict[str, str] = {}
        self.baseline = ""
        self.phase = ""
        self.item = ""
        self.active_col = ""
        self.selftest_running = False
        self.tail: deque[str] = deque(maxlen=60)
        self.started = time.monotonic()
        self.ended: float | None = None
        self.live_mode = False
        self.final = False
        self.log_path: str = ""
        self.subtitle = ""
        self.track_stages = track_stages
        self.lock = threading.RLock()
        self._g6 = False
        self.width = 150

    # ---------------------------------------------------------------- loading
    def row_for_draft(self, name: str, create: bool = True) -> TaskRow | None:
        row = next((r for r in self.rows if r.name == name), None)
        if row is None and create:
            row = TaskRow(name)
            self.rows.append(row)
        return row

    def row_for_task(self, task_id: str) -> TaskRow:
        row = next((r for r in self.rows if r.task_id == task_id), None)
        if row is None:
            idea = None
            for store in (self.store, ROOT / self.out / "tasks"):
                meta = store / task_id / "task.toml"
                if meta.exists():
                    idea = tomllib.loads(meta.read_text(encoding="utf-8")).get("idea_id")
                    break
            row = self.row_for_draft(idea or task_id)
            row.task_id = task_id
        return row

    def load_drafts(self) -> None:
        for pattern in self.job.get("drafts", []):
            for p in sorted(ROOT.glob(pattern)):
                if (p / "task.json").exists():
                    self.row_for_draft(p.name)
        st = self.job.get("selftest")
        if st and (ROOT / st).is_dir():
            for d in sorted((ROOT / st).iterdir()):
                meta = read_json(d / "task.json") if (d / "task.json").exists() else None
                if meta and meta.get("expect"):
                    self.fixtures.append(Fixture(d.name, meta["expect"]))

    def load_disk(self) -> None:
        """Fill in what earlier runs already proved (never overwrites what this run found)."""
        stores = [self.store] if self.live_mode else [self.store, ROOT / self.out / "tasks"]
        for store in stores:
            if not store.exists():
                continue
            for toml_path in sorted(store.glob("*/task.toml")):
                meta = tomllib.loads(toml_path.read_text(encoding="utf-8"))
                tid = meta.get("task_id", toml_path.parent.name)
                row = next((r for r in self.rows if r.task_id == tid), None) or \
                    self.row_for_draft(meta.get("idea_id") or tid)
                if row.state in ("queued", "valid"):
                    if row.state == "queued":
                        row.state, row.cached = "valid", True
                    row.task_id = tid
                    if not row.from_report:
                        self._apply_report(row, toml_path.parent / "validation" / "report.json")
        state = read_json(ROOT / self.root / self.repo / "pipeline_state.json") or {}
        for key in state.get("rejected", {}):
            row = self.row_for_draft(Path(key).name, create=False)
            if row and row.state == "queued":
                row.state, row.cached, row.code = "rejected", True, "rejected earlier"
        selftest_rows = read_json(ROOT / self.root / self.repo / "selftest.json")
        if selftest_rows is None and not self.live_mode:
            selftest_rows = read_json(ROOT / self.out / "evidence" / "gate_selftest.json")
        for r in selftest_rows or []:
            fx = next((f for f in self.fixtures if f.name == r.get("fixture")), None)
            if fx is None:
                fx = Fixture(r.get("fixture", "?"), r.get("expected", "?"))
                self.fixtures.append(fx)
            if fx.ok is None:
                fx.got, fx.ok, fx.cached = r.get("got", ""), bool(r.get("ok")), True
        results = ROOT / self.out / "benchmark" / "results.jsonl"
        if results.exists():
            for line in results.read_text(encoding="utf-8").splitlines():
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                row = self.row_for_task(r.get("task_id", "?"))
                col = r.get("agent", "?")
                if col not in row.cells:
                    cat = r.get("category") or ("resolved" if r.get("resolved") else "unresolved")
                    self._set_result(row, col, cat, r.get("agent_duration_s"))
        summary = read_json(ROOT / self.out / "harbor-check" / "summary.json")
        for r in (summary or {}).get("rows", []):
            row = self.row_for_task(r["task_id"])
            if "harbor" not in row.cells:
                self._set_harbor(row, r.get("ok", False), r["nop"].get("reward"), r["oracle"].get("reward"))

    def _apply_report(self, row: TaskRow, path: Path) -> None:
        rep = read_json(path)
        if not rep:
            return
        row.gates = {g["gate"]: ("pass" if g.get("passed") else "fail") for g in rep.get("gates", [])}
        row.from_report = True
        if row.seconds is None:  # time spent in the gates, from the report
            row.seconds = sum(float(g.get("duration_s") or 0) for g in rep.get("gates", [])) or None
        if rep.get("mutants_run") is not None:
            row.mutants, row.caught = int(rep["mutants_run"]), int(rep.get("mutants_caught") or 0)
        if rep.get("fail_to_pass"):
            row.f2p = len(rep["fail_to_pass"])
        if rep.get("verdict") != "valid" and rep.get("reject_code"):
            row.code = str(rep["reject_code"]).split(".")[-1]

    def _set_result(self, row: TaskRow, col: str, cat: str, secs) -> None:
        if col not in SANITY and col not in self.agents:
            self.agents.append(col)
        if col == "noop":
            ok = cat != "resolved"
            row.cells[col] = (ok, "✔" if ok else "✘ resolved")
        elif col == "oracle":
            ok = cat == "resolved"
            row.cells[col] = (ok, "✔" if ok else f"✘ {cat}")
        else:
            ok = cat == "resolved"
            try:
                t = fmt_s(float(secs))
            except (TypeError, ValueError):
                t = ""
            row.cells[col] = (ok, f"✔ {t}".strip() if ok else f"✘ {cat}")

    @staticmethod
    def _set_harbor(row: TaskRow, ok: bool, nop, oracle) -> None:
        def f(v):
            return "crash" if v in (None, "None") else f"{float(v):g}"
        row.cells["harbor"] = (bool(ok), f"{'✔' if ok else '✘'} {f(nop)} / {f(oracle)}")

    # ---------------------------------------------------------------- parsing
    def feed(self, raw: str) -> None:
        with self.lock:
            self._feed(raw.rstrip("\n"))

    def _feed(self, line: str) -> None:
        s = line.strip()
        if not s or set(s) <= BOX_CHARS:
            return
        self.tail.append(line[:300])
        if s.startswith("=== "):  # markers written by wrapper scripts
            return
        if m := RE_CMD.match(s):
            self._command(shlex.split(m[1]))
            return
        if m := RE_BASELINE.search(s):
            self.baseline = f"{m[1]} passed" + (f", {m[2]} failed" if m[2] != "0" else "")
        if m := RE_VERDICT.search(s):
            self._verdict(m[1], m[2], m[3] or "", float(m[4]))
            return
        if m := RE_ADDED.match(s):
            row = next((r for r in self.rows if r.task_id == m[1]), None)
            if row:
                self._apply_report(row, ROOT / m[3] / "validation" / "report.json")
                if not row.from_report:
                    self._apply_report(row, ROOT / self.out / "tasks" / m[1] / "validation" / "report.json")
            return
        if m := RE_GATE.match(line):
            row = self._gate_row()
            self._g6 = False
            if row and not row.from_report:
                row.gates[m[1]] = "pass" if m[2].lower() == "pass" else "fail" if m[2].lower() == "fail" else "skip"
                self._g6 = m[1] == "G6"
                self._count_mutants(row, s)
            return
        if self._g6 and not s.startswith(("added ", "INFO", "WARNING", "ERROR")):
            row = self._gate_row()
            if row:
                self._count_mutants(row, s)
            return
        self._g6 = False
        if m := RE_SELF.search(s):
            fx = next((f for f in self.fixtures if f.name == m[2]), None)
            if fx is None:
                fx = Fixture(m[2], m[3])
                self.fixtures.append(fx)
            fx.got, fx.ok, fx.cached = m[4], m[1] == "ok", False
            return
        if RE_SELF_TOTAL.search(s):
            self.selftest_running = False
            return
        if m := RE_HARBOR.match(s):
            self._set_harbor(self.row_for_task(m[4]), m[1] == "pass", m[2], m[3])
            return
        if m := RE_OUTCOME.match(line):
            if self.active_col:
                self._set_result(self.row_for_task(m[2]), self.active_col, m[1], m[4])
            return
        if m := RE_RATE.search(s):
            self.rates[m[1]] = m[3]

    def _gate_row(self) -> TaskRow | None:
        if self.phase != "gates G0-G7":
            return None
        return next((r for r in reversed(self.rows) if r.started and r.state in ("running", "valid", "rejected")
                     and not r.cached), None)

    @staticmethod
    def _count_mutants(row: TaskRow, text: str) -> None:
        caught = len(re.findall(r"\bcaught\b", text))
        survived = len(re.findall(r"\bsurvived\b|\bSURVIVED\b", text))
        if caught or survived:
            row.caught = (row.caught or 0) + caught
            row.mutants = (row.mutants or 0) + caught + survived

    def _command(self, argv: list[str]) -> None:
        sub = argv[0] if argv else ""

        def opt(flag: str) -> str:
            return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else ""

        for r in self.rows:  # a command started while a draft was still "running": its run ended abnormally
            if r.state == "running":
                r.state, r.code = "rejected", "error (see log)"
        self.item, self.active_col, self._g6 = "", "", False
        self.selftest_running = sub == "selftest"
        if sub == "pipeline":
            if opt("--only") == "evidence":
                self.phase = "evidence"
                self._stage("evidence")
            else:
                self.phase = "pipeline"
                self._stage("pipeline")
        elif sub == "load":
            self.phase = "clone + pin commit"
            self._stage("pipeline", only_if_idle=True)
        elif sub == "inspect":
            self.phase = "build image + baseline (G0)"
        elif sub == "tasks" and argv[1:2] == ["add"]:
            self.phase = "gates G0-G7"
            name = Path(argv[2]).name
            row = self.row_for_draft(name)
            row.state, row.cached, row.code, row.gates, row.from_report = "running", False, "", {}, False
            row.caught = row.mutants = row.f2p = row.seconds = None
            row.started = time.monotonic()
            self.item = name
        elif sub == "selftest":
            self.phase = "gate self-test"
            for f in self.fixtures:
                f.got, f.ok, f.cached = "", None, False
        elif sub == "tasks" and argv[1:2] == ["publish"]:
            self.phase = f"publish {opt('--format') or 'packages'}"
        elif sub == "harness":
            agent = opt("--agent")
            self.phase = f"{'sanity' if agent in SANITY else 'benchmark'}: {agent}"
            if agent not in SANITY:
                if agent not in self.agents:
                    self.agents.append(agent)
                self._stage(f"bench:{agent}", label=f"{agent}{':' + opt('--model') if opt('--model') else ''}")
            for r in self.rows:
                r.cells.pop(agent, None)
            self.active_col = agent
        elif sub == "harbor-check":
            self.phase = "Harbor nop / oracle"
            for r in self.rows:
                r.cells.pop("harbor", None)
            self.active_col = "harbor"
            self._stage("harbor")
        else:
            self.phase = sub

    def _verdict(self, tid: str, verdict: str, code: str, secs: float) -> None:
        if self.phase == "gates G0-G7":
            row = next((r for r in self.rows if r.state == "running"), None)
            if row:
                row.task_id, row.state, row.code, row.seconds = tid, verdict, code, secs
                self._apply_report(row, self.runs / tid / "report.json")
                if not row.from_report:
                    self._apply_report(row, ROOT / self.out / "tasks" / tid / "validation" / "report.json")
        elif self.phase == "gate self-test":
            fx = next((f for f in self.fixtures if f.ok is None and not f.got), None)
            if fx:
                fx.got = code or "valid"

    def _stage(self, key: str, label: str = "", only_if_idle: bool = False) -> None:
        """Replay only: derive the stage list from the commands in the log."""
        if not self.track_stages:
            return
        running = [s for s in self.stages if s.state == "running"]
        if only_if_idle and running:
            return
        target = next((s for s in self.stages if s.key == key), None)
        if target is None:
            target = Stage(key, "benchmark", label or key.split(":", 1)[-1])
            idx = next((i for i, s in enumerate(self.stages) if s.key == "evidence"), len(self.stages))
            self.stages.insert(idx, target)
        if target in running:
            return
        now = time.monotonic()
        for s in running:
            s.state, s.seconds = "ok", now - (s.started or now)
            s.note = self.stage_note(s)
        target.state, target.started = "running", now

    def stage_note(self, s: Stage) -> str:
        valid = [r for r in self.rows if r.state == "valid"]
        if s.key == "pipeline":
            parts = []
            if self.rows:
                parts.append(f"{len(valid)}/{len(self.rows)} valid")
            done = [f for f in self.fixtures if f.ok is not None]
            if done:
                parts.append(f"self-test {sum(f.ok for f in done)}/{len(done)}")
            for col in SANITY:  # resolve rate: oracle must be 100 %, noop 0 %
                vals = [r.cells[col][0] for r in valid if col in r.cells]
                if vals:
                    resolved = sum(vals) if col == "oracle" else len(vals) - sum(vals)
                    parts.append(f"{col} {resolved / len(vals):.0%}")
            return " · ".join(parts)
        if s.key == "harbor":
            vals = [r.cells["harbor"][0] for r in self.rows if "harbor" in r.cells]
            return f"{sum(vals)}/{len(vals)} pass" if vals else ""
        if s.key.startswith("bench:"):
            col = s.key.split(":", 1)[1]
            vals = [r.cells[col][0] for r in self.rows if col in r.cells]
            return f"{sum(vals)}/{len(vals)} resolved" if vals else ""
        return ""

    # ---------------------------------------------------------------- rendering
    def render(self, *, tail: bool = True, height: int | None = None, footer: bool = True,
               width: int | None = None) -> Group:
        with self.lock:
            self.width = width or c.width  # narrow terminals (< 120 columns) get a compact layout
            parts: list = [self._header()]
            if self.stages:
                parts.append(self._stage_table())
            if self.rows:
                parts.append(self._matrix())
            st = self._selftest_view()
            if st is not None:
                parts.append(st)
            foot = None
            if footer and self.live_mode and not self.final:
                foot = Text.assemble(("ctrl-c", "bold"), (" stops safely · rerun resumes (finished work is "
                                                          "skipped) · full log: ", "dim"), (self.log_path, "dim"))
            if tail and not self.final and height:
                used = sum(len(c.render_lines(p, c.options, pad=False)) for p in parts) + (1 if foot else 0)
                n = min(height - used - 3, 14)
                if n >= 2:
                    lines = list(self.tail)[-n:]
                    parts.append(Panel(Text("\n".join(lines), style="grey58", no_wrap=True, overflow="ellipsis"),
                                       title="[grey58]live output[/]", title_align="left", border_style="grey30",
                                       box=box.ROUNDED, height=n + 2, padding=(0, 1)))
            if foot is not None:
                parts.append(foot)
            return Group(*parts)

    def _header(self) -> Panel:
        t = Text()
        t.append(self.slug, style=f"bold {ACCENT}")
        t.append(f"  ·  {self.lang}  ·  commit ", style="grey70")
        t.append(self.commit[:12], style="magenta")
        if self.baseline:
            t.append("  ·  baseline ", style="grey70")
            t.append(self.baseline, style="green")
        if self.phase and not self.final:
            t.append("\nnow ▸ ", style="bold yellow")
            t.append(self.phase, style="yellow")
            if self.item:
                t.append(f" · {self.item}", style="yellow")
        if self.live_mode:
            sub = f"{'total' if self.final else 'elapsed'} {fmt_s((self.ended or time.monotonic()) - self.started)}"
        else:
            sub = self.subtitle
        return Panel(t, title=f"[bold {ACCENT}]TASK FACTORY[/] [grey70]· Track 1 · Coding Task Factory[/]",
                     title_align="left", subtitle=f"[grey70]{sub}[/]" if sub else None, subtitle_align="right",
                     box=box.HEAVY, border_style=ACCENT, padding=(0, 1))

    def _progress(self, s: Stage):
        """(done, total, label) for the running stage, or None."""
        valid = [r for r in self.rows if r.state == "valid"]
        if s.key == "pipeline":
            if self.phase == "gates G0-G7":
                return sum(r.state in ("valid", "rejected") for r in self.rows), len(self.rows), "gates"
            if self.phase == "gate self-test":
                return sum(f.ok is not None for f in self.fixtures), len(self.fixtures), "self-test"
            if self.active_col in SANITY:
                return sum(self.active_col in r.cells for r in valid), len(valid), self.active_col
            return None
        col = "harbor" if s.key == "harbor" else s.key.split(":", 1)[1] if s.key.startswith("bench:") else ""
        if col:
            return sum(col in r.cells for r in valid), len(valid), "tasks"
        return None

    def _stage_table(self) -> Table:
        wide = self.width >= 120
        t = Table(box=box.SIMPLE_HEAD, show_edge=False, expand=True, header_style="bold grey70", pad_edge=False)
        t.add_column("", width=1, no_wrap=True)
        t.add_column("stage", width=10, no_wrap=True)
        if wide:
            t.add_column("what it does", ratio=5, no_wrap=True, overflow="ellipsis")
        t.add_column("time", justify="right", width=7, no_wrap=True)
        t.add_column("result", ratio=4, no_wrap=True, overflow="ellipsis")
        icons = {"ok": "[green]✔[/]", "warn": "[yellow]▲[/]", "failed": "[bold red]✘[/]", "skipped": "[grey50]–[/]",
                 "pending": "[grey50]○[/]"}
        for s in self.stages:
            running = s.state == "running"
            icon = Spinner("dots", style="yellow") if running else icons[s.state]
            secs = (time.monotonic() - s.started) if running and s.started else s.seconds
            name_style = "bold yellow" if running else ("grey50" if s.state in ("pending", "skipped") else "bold")
            if running and (p := self._progress(s)) and p[1]:
                done, total, label = p
                result = Table.grid(padding=(0, 1))
                result.add_column(width=16)
                result.add_column()
                result.add_row(ProgressBar(total=total, completed=done, width=16, complete_style="yellow",
                                           finished_style="green"), Text(f"{label} {done}/{total}", style="yellow"))
            elif running:
                result = Text(self.phase, style="yellow")
            else:
                result = Text(s.note, style="red" if s.state == "failed" else "green" if s.state == "ok" else "grey70")
            detail = [Text(s.detail, style="default" if running else "grey70")] if wide else []
            t.add_row(icon, Text(s.name, style=name_style), *detail, fmt_s(secs), result)
        return t

    def _matrix(self) -> Table:
        valid = sum(r.state == "valid" for r in self.rows)
        title = Text.assemble(("tasks ", "bold"), (f"{valid}/{len(self.rows)} valid", "bold green" if valid == len(
            self.rows) else "bold yellow"))
        wide = self.width >= 120  # narrow: compact gates, oracle+noop in one column, no test count
        t = Table(title=title, title_justify="left", box=box.ROUNDED, expand=True, header_style="bold",
                  border_style="grey37", caption=GATE_LEGEND + " · oracle must resolve, noop must not · "
                  "Harbor shows nop / oracle reward (expect 0 / 1)", caption_justify="left", caption_style="grey50")
        t.add_column("task", ratio=4, no_wrap=True, overflow="ellipsis", min_width=14)
        t.add_column("gates", no_wrap=True, width=15 if wide else 8)
        if wide:
            t.add_column("tests", justify="right", width=5)
        t.add_column("mutants", justify="center", width=7)
        t.add_column("verdict", ratio=3, no_wrap=True, overflow="ellipsis", min_width=7)
        if wide:
            t.add_column("oracle", justify="center", width=6, no_wrap=True)
            t.add_column("noop", justify="center", width=6, no_wrap=True)
        else:
            t.add_column("o/n", justify="center", width=4, no_wrap=True)
        t.add_column("Harbor", justify="center", width=9 if wide else 7, no_wrap=True)
        for a in self.agents:
            t.add_column(a, justify="center", ratio=2, no_wrap=True, overflow="ellipsis")
        for r in self.rows:
            label = r.name[len(self.repo) + 1:] if r.name.startswith(self.repo + "-") else short_id(r.name)
            gates = Text()
            for i, g in enumerate(GATES):
                v = r.gates.get(g)
                gates.append({"pass": "✔", "fail": "✘", "skip": "–"}.get(v, "·"),
                             style={"pass": "green", "fail": "bold red", "skip": "grey50"}.get(v, "grey35"))
                if wide and i < len(GATES) - 1:
                    gates.append(" ")
            mut = Text("")
            if r.mutants:
                mut = Text(f"{r.caught}/{r.mutants}", style="green" if r.caught == r.mutants else "bold red")
            if r.state == "running":
                verdict = Spinner("dots", text=Text(f" validating {fmt_s(time.monotonic() - (r.started or 0))}",
                                                    style="yellow"), style="yellow")
            elif r.state == "valid":
                note = " · cached" if (r.cached and self.live_mode and not self.final) else \
                    f" {fmt_s(r.seconds)}" if r.seconds else ""
                verdict = Text.assemble(("valid", "bold green"), (note, "grey50"))
            elif r.state == "rejected":
                verdict = Text(r.code or "rejected", style="bold red")
            else:
                verdict = Text("queued", style="grey50")
            if wide:
                cells = [self._cell(r, col) for col in (*SANITY, "harbor", *self.agents)]
                t.add_row(Text(label, style="bold" if r.state == "running" else ""), gates,
                          Text(str(r.f2p) if r.f2p else "", style="grey70"), mut, verdict, *cells)
            else:
                on = Text()
                for col in SANITY:
                    if col in r.cells:
                        on.append("✔" if r.cells[col][0] else "✘", style="green" if r.cells[col][0] else "bold red")
                    else:
                        on.append("·", style="grey35")
                cells = [on, *[self._cell(r, col) for col in ("harbor", *self.agents)]]
                t.add_row(Text(label, style="bold" if r.state == "running" else ""), gates, mut, verdict, *cells)
        return t

    def _cell(self, r: TaskRow, col: str):
        if col in r.cells:
            ok, text = r.cells[col]
            return Text(text, style="green" if ok else "bold red")
        if col == self.active_col and r.state == "valid" and not self.final:
            return Spinner("dots", style="yellow")
        return Text("·", style="grey35")

    def _selftest_view(self):
        if not self.fixtures:
            return None
        done = [f for f in self.fixtures if f.ok is not None]
        bad = [f for f in done if not f.ok]
        n_ok = len(done) - len(bad)
        if not done and not self.selftest_running:
            return Text(f"gate self-test · {len(self.fixtures)} fixtures (known-bad drafts) waiting", style="grey50")
        if self.selftest_running or bad or len(done) < len(self.fixtures):
            t = Table(title=Text.assemble(("gate self-test ", "bold"), (f"{n_ok}/{len(self.fixtures)}", "bold green" if
                      not bad else "bold red"), ("  each known-bad draft must be rejected with its own code",
                                                  "grey50")), title_justify="left", box=box.ROUNDED, expand=True,
                      header_style="bold", border_style="grey37")
            t.add_column("", width=1)
            t.add_column("fixture", ratio=2, no_wrap=True, overflow="ellipsis")
            t.add_column("expected", ratio=3, no_wrap=True, overflow="ellipsis")
            t.add_column("got", ratio=3, no_wrap=True, overflow="ellipsis")
            current = next((f for f in self.fixtures if f.ok is None), None) if self.selftest_running else None
            for f in self.fixtures:
                if f.ok is None:
                    icon = Spinner("dots", style="yellow") if f is current else Text("○", style="grey50")
                    got = Text(f.got or ("validating" if f is current else ""), style="yellow")
                else:
                    icon = Text("✔", style="green") if f.ok else Text("✘", style="bold red")
                    got = Text(f.got, style="green" if f.ok else "bold red")
                t.add_row(icon, f.name, Text(f.expect, style="grey70"), got)
            return t
        chips = Text.assemble(("gate self-test ", "bold"), (f"{n_ok}/{len(self.fixtures)} ✔", "bold green"),
                              ("  every known-bad draft rejected with its expected code: ", "grey50"))
        for f in self.fixtures:
            chips.append("✔ ", style="green")
            chips.append(f"{f.name.removeprefix('bad_')}  ", style="grey70")
        if any(f.cached for f in self.fixtures):
            chips.append("(cached)", style="grey50")
        return chips

    def result_panel(self, extra_rows: list[tuple[str, str]] | None = None, failed: str | None = None) -> Panel:
        valid = [r for r in self.rows if r.state == "valid"]
        g = Table.grid(padding=(0, 3))
        g.add_column(style="bold", no_wrap=True)
        g.add_column()
        g.add_row("tasks", f"{len(valid)}/{len(self.rows)} passed all 8 gates G0-G7")
        muts = [r for r in valid if r.mutants]
        if muts:
            caught, run = sum(r.caught or 0 for r in muts), sum(r.mutants or 0 for r in muts)
            g.add_row("mutants", f"{caught}/{run} caught (mutation score {caught / run:.0%})")
        done = [f for f in self.fixtures if f.ok is not None]
        if done:
            g.add_row("gate self-test", f"{sum(f.ok for f in done)}/{len(self.fixtures)} fixtures got the expected verdict")
        for col in (*SANITY, "harbor", *self.agents):
            vals = [r.cells[col][0] for r in valid if col in r.cells]
            if vals:
                what = {"oracle": "resolved (expect all)", "noop": "unresolved (expect all)",
                        "harbor": "pass nop 0.0 / oracle 1.0"}.get(col, "resolved")
                g.add_row({"harbor": "Harbor 0.25"}.get(col, col), f"{sum(vals)}/{len(vals)} {what}")
        for k, v in extra_rows or []:
            g.add_row(k, v)
        ok = failed is None
        return Panel(g, title=f"[bold]{self.slug}[/] {'[green]done[/]' if ok else '[red]stopped[/]'}",
                     title_align="left", border_style="green" if ok else "red", box=box.HEAVY, expand=False)


# --------------------------------------------------------------------------- running commands


class Runner:
    """Runs factory commands, streams their output into the board and a full log file."""

    def __init__(self, board: Board, log_path: Path, plain: bool):
        self.board, self.plain = board, plain
        log_path.parent.mkdir(parents=True, exist_ok=True)
        self.log = log_path.open("a", encoding="utf-8")
        self.proc: subprocess.Popen | None = None

    def run(self, stage: Stage, argv: list[str], ok=(0,)) -> int:
        stage.command = "factory " + shlex.join(argv)
        stage.state, stage.started = "running", time.monotonic()
        self._emit(f"$ {stage.command}")
        env = {**os.environ, "PYTHONUNBUFFERED": "1", "COLUMNS": "250", "NO_COLOR": "1"}
        self.proc = subprocess.Popen([sys.executable, "-m", "factory", *argv], cwd=ROOT, env=env, text=True,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8",
                                     errors="replace", bufsize=1)
        assert self.proc.stdout
        for line in self.proc.stdout:
            self._emit(line.rstrip("\n"))
        code = self.proc.wait()
        self.proc = None
        stage.exit, stage.seconds = code, time.monotonic() - stage.started
        stage.state = "ok" if code == 0 else ("warn" if code in ok else "failed")
        stage.note = self.board.stage_note(stage) or ("" if code == 0 else f"exit {code}")
        if code not in ok:
            stage.note = f"exit {code} · {stage.note}".rstrip(" ·")
        return code

    def _emit(self, line: str) -> None:
        self.log.write(line + "\n")
        self.log.flush()
        self.board.feed(line)
        if self.plain:
            print(line, flush=True)

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.send_signal(signal.SIGINT)
            try:
                self.proc.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.proc.kill()


# --------------------------------------------------------------------------- preflight


def preflight(need_keys: list[str], harbor: bool) -> bool:
    t = Table(title="preflight", title_justify="left", title_style="bold", box=box.ROUNDED,
              header_style="bold", border_style="grey37")
    t.add_column("", width=1)
    t.add_column("check")
    t.add_column("detail", overflow="fold")
    good = True

    def row(name, ok, detail, required=True):
        nonlocal good
        good &= ok or not required
        t.add_row("[green]✔[/]" if ok else ("[bold red]✘[/]" if required else "[yellow]▲[/]"), name, detail)

    d = subprocess.run(["docker", "info", "--format", "{{.ServerVersion}}"], capture_output=True, text=True) \
        if shutil.which("docker") else None
    row("docker daemon", bool(d and d.returncode == 0),
        f"Docker {d.stdout.strip()}" if d and d.returncode == 0 else "start Docker: every gate and Harbor run in containers")
    hb = os.environ.get("HARBOR_BIN") or shutil.which("harbor")
    hv = subprocess.run([hb, "--version"], capture_output=True, text=True).stdout.strip() if hb else ""
    row("harbor 0.25.x", hv.startswith("0.25"), f"harbor {hv}" if hb else 'pip install "harbor==0.25.*"',
        required=harbor)
    row("git", bool(shutil.which("git")), "clones the starter repository" if shutil.which("git") else "install git")
    try:
        mem = int(next(ln for ln in Path("/proc/meminfo").read_text().splitlines()
                       if ln.startswith("MemTotal")).split()[1]) / 1024 / 1024
        row("memory", mem >= 6, f"{mem:.1f} GB · gates run one container at a time", required=False)
    except (OSError, StopIteration):
        pass
    for k in need_keys:
        row(f"${k}", bool(os.environ.get(k)), "set (value never shown)" if os.environ.get(k) else "needed by --benchmark")
    c.print(t)
    return good


# --------------------------------------------------------------------------- snapshot


def export_snapshot(board: Board, panel: Panel | None, out_dir: Path) -> Path:
    """Save the final dashboard as SVG (for the README / demo) and as plain text."""
    rec = Console(record=True, width=150, file=io.StringIO(), force_terminal=True, color_system="truecolor",
                  highlight=False)
    rec.print(board.render(tail=False, footer=False, width=150))
    if panel is not None:
        rec.print(panel)
    out_dir.mkdir(parents=True, exist_ok=True)
    svg = out_dir / "dashboard.svg"
    svg.write_text(rec.export_svg(title=f"bash scripts/track1.sh {board.repo}", clear=False), encoding="utf-8")
    (out_dir / "dashboard.txt").write_text(rec.export_text(clear=True), encoding="utf-8")
    return svg


# --------------------------------------------------------------------------- one repository


def run_repo(repo: str, args) -> dict:
    board = Board(repo)
    board.load_drafts()
    board.load_disk()
    board.live_mode = True
    out, root, cfg, pfile = board.out, board.root, pipeline_cfg(repo)[1]["config"], board.pfile
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = ROOT / "workdir" / "logs" / f"track1-{repo}-{stamp}.log"
    board.log_path = str(log_path.relative_to(ROOT))
    stages = [Stage("pipeline", "pipeline", "clone + pin → baseline → gates G0-G7 → self-test → publish → oracle/noop"),
              Stage("harbor", "harbor", "Harbor 0.25 matrix: nop must score 0.0, oracle 1.0")]
    for spec in args.benchmark:
        stages.append(Stage(f"bench:{spec.partition(':')[0]}", "benchmark", spec))
    stages.append(Stage("evidence", "evidence", "REPORT.md · validation matrix · diversity · leaderboard"))
    board.stages = stages
    plain = args.plain or not c.is_terminal
    runner = Runner(board, log_path, plain)
    live = None if plain else Live(console=c, refresh_per_second=8, transient=False, redirect_stdout=False,
                                   redirect_stderr=False,
                                   get_renderable=lambda: board.render(height=c.size.height))
    if plain:
        c.print(Rule(f"[bold]{board.slug}[/]  ·  {board.lang}  ·  {board.commit[:12]}"))

    def by_key(k):
        return next(s for s in stages if s.key == k)

    failed = None
    try:
        if live:
            live.start()
        pipe = ["pipeline", str(pfile), "--skip", "benchmark", "--skip", "evidence", *(["--force"] if args.force else [])]
        if runner.run(by_key("pipeline"), pipe) != 0:
            failed = "pipeline"
        else:
            h = by_key("harbor")
            if args.skip_harbor:
                h.state, h.note = "skipped", "--skip-harbor"
            else:
                runner.run(h, ["harbor-check", str(out / "harbor"), "--out", str(out / "harbor-check")], ok=(0, 4))
            for spec in args.benchmark:
                agent, _, model = spec.partition(":")
                argv = ["harness", "run", "--agent", agent, "--tasks", str(out / "tasks"), "--k", str(args.k),
                        "--timeout", str(args.timeout), "--workers", "1", "--workdir", str(root / "_bench"),
                        "--config", cfg, *(["--model", model] if model else [])]
                runner.run(by_key(f"bench:{agent}"), argv, ok=(0, 1, 4))
            if runner.run(by_key("evidence"), ["pipeline", str(pfile), "--only", "evidence"]) != 0:
                failed = "evidence"
        with board.lock:
            for s in stages:
                if s.state == "pending":
                    s.state = "skipped"
            board.load_disk()  # fill in anything the output did not show (never overwrites this run)
            board.ended, board.final = time.monotonic(), True
    except KeyboardInterrupt:
        runner.stop()
        with board.lock:
            for s in stages:
                if s.state == "running":
                    s.state, s.note = "failed", "interrupted"
            board.ended, board.final = time.monotonic(), True
        if live:
            live.stop()
        c.print(f"[yellow]interrupted[/]: rerun the same command to resume (finished work is skipped) · "
                f"log: {board.log_path}")
        raise SystemExit(130)
    finally:
        if live and live.is_started:
            live.stop()

    harbor_dir = ROOT / out / "harbor-check"
    hs = read_json(harbor_dir / "summary.json")
    if hs:  # keep the Harbor matrix next to the rest of the evidence
        (ROOT / out / "evidence").mkdir(parents=True, exist_ok=True)
        for ext in ("md", "json"):
            shutil.copyfile(harbor_dir / f"summary.{ext}", ROOT / out / "evidence" / f"harbor_check.{ext}")
    run = read_json(ROOT / out / "pipeline_run.json") or {}
    total = sum(s.seconds or 0 for s in stages)
    extra = [("time", fmt_s(total)), ("report", f"{out}/REPORT.md"), ("dashboard", f"{out}/dashboard.svg"),
             ("full log", board.log_path)]
    if failed:
        extra.append(("[red]stopped at[/]", f"[red]{failed}[/]: see the log, fix, rerun (finished work is skipped)"))
    panel = board.result_panel(extra, failed)
    if plain:
        c.print(board.render(tail=False, footer=False))
    c.print(panel)
    export_snapshot(board, panel, ROOT / out)
    result = {"repo": board.slug, "commit": board.commit, "out": str(out), "log": board.log_path,
              "stages": [{"stage": s.key, "command": s.command, "exit": s.exit, "state": s.state,
                          "seconds": round(s.seconds or 0, 1), "note": s.note} for s in stages],
              "harbor": hs, "summary": run.get("summary", {}), "failed": failed,
              "finished": datetime.now(timezone.utc).isoformat()}
    (ROOT / out / "track1_run.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    with (ROOT / out / "track1_runs.jsonl").open("a", encoding="utf-8") as history:  # every run, oldest first
        history.write(json.dumps({**result, "argv": sys.argv[1:]}) + "\n")
    return result


# --------------------------------------------------------------------------- status / replay


def status_all() -> int:
    t = Table(title="Track 1 status · from the files on disk", title_justify="left", title_style="bold",
              box=box.ROUNDED, header_style="bold", border_style="grey37")
    for col in ("repository", "commit", "valid tasks", "mutants", "self-test", "oracle / noop", "Harbor", "models",
                "last run"):
        t.add_column(col, no_wrap=True)
    for repo in REPOS:
        b = Board(repo)
        b.load_drafts()
        b.load_disk()
        valid = [r for r in b.rows if r.state == "valid"]

        def frac(n, d):
            return f"[{'green' if n == d and d else 'red'}]{n}/{d}[/]" if d else "[grey50]–[/]"

        muts = [r for r in valid if r.mutants]
        done = [f for f in b.fixtures if f.ok is not None]
        sanity = [r for r in valid if "oracle" in r.cells and "noop" in r.cells]
        harbor = [r for r in valid if "harbor" in r.cells]
        models = ", ".join(f"{a} {sum(r.cells[a][0] for r in valid if a in r.cells)}/"
                           f"{sum(a in r.cells for r in valid)}" for a in b.agents) or "[grey50]–[/]"
        tr = ROOT / b.out / "track1_run.json"
        last = datetime.fromtimestamp(tr.stat().st_mtime).strftime("%Y-%m-%d %H:%M") if tr.exists() else "[grey50]never[/]"
        role = "[bold green]submission[/]" if repo == SUBMISSION else "[grey50]extra, not submitted[/]"
        t.add_row(f"[bold]{b.slug}[/]\n{role}", b.commit[:12], frac(len(valid), len(b.rows)),
                  frac(sum(r.caught or 0 for r in muts), sum(r.mutants or 0 for r in muts)),
                  frac(sum(f.ok for f in done), len(b.fixtures)) if done else
                  ("[grey50]not run[/]" if b.fixtures else "[grey50]–[/]"),
                  frac(sum(r.cells["oracle"][0] and r.cells["noop"][0] for r in sanity), len(valid)) if sanity else "[grey50]–[/]",
                  frac(sum(r.cells["harbor"][0] for r in harbor), len(valid)) if harbor else "[grey50]not run[/]",
                  models, last)
    c.print(t)
    c.print(f"[grey50]details:[/] bash scripts/track1.sh status <repo>   [grey50]run:[/] bash scripts/track1.sh <repo>   "
            f"[grey50]the submission is[/] {REPOS[SUBMISSION][0]}")
    return 0


def status_repo(repo: str) -> int:
    b = Board(repo)
    b.load_drafts()
    b.load_disk()
    run = read_json(ROOT / b.out / "track1_run.json")
    if run:
        names = {"pipeline": ("pipeline", "clone + pin → baseline → gates G0-G7 → self-test → publish → oracle/noop"),
                 "harbor": ("harbor", "Harbor 0.25 matrix: nop must score 0.0, oracle 1.0"),
                 "evidence": ("evidence", "REPORT.md · validation matrix · diversity · leaderboard")}
        for s in run.get("stages", []):
            key = s["stage"] if s["stage"] in names or s["stage"].startswith("bench:") else \
                next((k for k in names if s["stage"].lstrip("1234 ").startswith(k)), "bench:" + s["stage"])
            name, detail = names.get(key, ("benchmark", key.split(":", 1)[-1]))
            b.stages.append(Stage(key, name, detail, state=s.get("state") or ("ok" if s.get("exit") == 0 else "warn"),
                                  seconds=s.get("seconds"), note=s.get("note", "")))
        b.subtitle = f"last run {run.get('finished', '')[:16].replace('T', ' ')} UTC"
    c.print(b.render(tail=False, footer=False))
    c.print(f"[grey50]report:[/] {b.out}/REPORT.md   [grey50]dashboard:[/] {b.out}/dashboard.svg   "
            f"[grey50]run:[/] bash scripts/track1.sh {repo}")
    return 0


def replay(repo: str, log: Path, delay: float | None) -> int:
    lines = log.read_text(encoding="utf-8", errors="replace").splitlines()
    b = Board(repo, track_stages=True)
    b.load_drafts()
    b.live_mode = True
    b.log_path = str(log)
    b.stages = [Stage("pipeline", "pipeline", "clone + pin → baseline → gates G0-G7 → self-test → publish → oracle/noop"),
                Stage("harbor", "harbor", "Harbor 0.25 matrix: nop must score 0.0, oracle 1.0"),
                Stage("evidence", "evidence", "REPORT.md · validation matrix · diversity · leaderboard")]
    b.stages[0].state, b.stages[0].started = "running", time.monotonic()
    step = delay if delay is not None else min(0.08, max(0.004, 20 / max(len(lines), 1)))
    with Live(console=c, refresh_per_second=12, redirect_stdout=False, redirect_stderr=False,
              get_renderable=lambda: b.render(height=c.size.height)) as live:
        for line in lines:
            b.feed(line)
            if step:
                time.sleep(step)
        with b.lock:
            now = time.monotonic()
            for s in b.stages:
                if s.state == "running":
                    s.state, s.seconds, s.note = "ok", now - (s.started or now), b.stage_note(s)
                elif s.state == "pending":
                    s.state = "skipped"
            b.ended, b.final = now, True
        live.refresh()
    if not c.is_terminal:
        c.line()
    return 0


# --------------------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(prog="track1", description="Track 1 in one command, with a live dashboard.",
                                 epilog="examples: track1 click · track1 all · track1 status · track1 status zod · "
                                        "track1 click --benchmark mini-gemini:gemini/gemini-3.5-flash-lite")
    ap.add_argument("target", choices=[*REPOS, "all", "status"], help="repository to run, all of them, or status")
    ap.add_argument("status_repo", nargs="?", choices=[*REPOS, "all"],
                    help=f"with status: a repository's task matrix (default {SUBMISSION}), or 'all'")
    ap.add_argument("--benchmark", action="append", default=[], metavar="AGENT:MODEL",
                    help="AI under test, e.g. mini-gemini:gemini/gemini-3.5-flash-lite (repeatable)")
    ap.add_argument("--k", type=int, default=1, help="attempts per task for --benchmark (default 1)")
    ap.add_argument("--timeout", type=int, default=900, help="seconds per benchmark attempt (default 900)")
    ap.add_argument("--skip-harbor", action="store_true", help="skip the Harbor nop/oracle matrix")
    ap.add_argument("--force", action="store_true", help="redo finished pipeline steps")
    ap.add_argument("--plain", action="store_true", help="plain streaming output instead of the live dashboard")
    ap.add_argument("--no-preflight", action="store_true")
    ap.add_argument("--replay", type=Path, metavar="LOG", help="replay a saved run log in the dashboard (no work)")
    ap.add_argument("--replay-delay", type=float, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()
    os.chdir(ROOT)
    if args.target == "status":
        return status_all() if args.status_repo == "all" else status_repo(args.status_repo or SUBMISSION)
    if args.status_repo:
        ap.error("a second repository name is only valid after 'status'")
    if args.replay:
        if args.target == "all":
            ap.error("--replay needs one repository")
        return replay(args.target, args.replay, args.replay_delay)

    c.print(Panel(Text.assemble(
        ("TASK FACTORY", f"bold {ACCENT}"), ("  ·  Innodata AI Hackathon  ·  Track 1: Coding Task Factory\n", "bold"),
        ("repository @ pinned commit → environment + baseline → task drafts → executed gates G0-G7 "
         "(mutation score 1.0)\n→ Harbor 0.25 packages → nop 0.0 / oracle 1.0 → benchmark → evidence", "grey70")),
        box=box.DOUBLE, border_style=ACCENT, expand=False))
    keys = sorted({"GEMINI_API_KEY" for b in args.benchmark if "gemini" in b} |
                  {"ANTHROPIC_API_KEY" for b in args.benchmark if "anthropic/" in b} |
                  {"OPENROUTER_API_KEY" for b in args.benchmark if "openrouter/" in b})
    if not args.no_preflight and not preflight(keys, not args.skip_harbor):
        c.print("[bold red]preflight failed[/]: fix the rows marked ✘ (or pass --no-preflight)")
        return 2
    repos = list(REPOS) if args.target == "all" else [args.target]
    started = time.monotonic()
    results = []
    for r in repos:
        results.append(run_repo(r, args))
        if results[-1].get("failed"):
            break
    if len(results) > 1:
        t = Table(title="all repositories", title_justify="left", title_style="bold", box=box.ROUNDED,
                  header_style="bold", border_style="grey37")
        for col in ("repository", "tasks valid", "Harbor", "time", "result"):
            t.add_column(col)
        for r in results:
            h, s = r["harbor"], r["summary"]
            t.add_row(r["repo"], f"{s.get('all_gates_passed', '–')}/{s.get('tasks', '–')}",
                      f"{h['passed']}/{h['tasks']}" if h else "–", fmt_s(sum(x["seconds"] for x in r["stages"])),
                      "[red]stopped[/]" if r.get("failed") else "[green]done[/]")
        c.print(t)
    if len(repos) > 1:
        c.print(f"[bold]total[/] {fmt_s(time.monotonic() - started)}")
    if any(r.get("failed") for r in results):
        return 1
    return 0 if all(not r["harbor"] or r["harbor"]["passed"] == r["harbor"]["tasks"] for r in results) else 4


if __name__ == "__main__":
    sys.exit(main())
