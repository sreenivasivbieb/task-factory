"""Correct the authorship provenance of agent-written task packages.

The 15 click/zod/jsoncpp tasks were written by Claude (claude-opus-5-5) driving the
task-factory MCP tools (scaffold_task -> write files -> validate_draft). scaffold_task
never set task.json "model", so add_task fell back to generated_by.model = "human".
This rewrites only the [generated_by] block of each stored task.toml, updates that
file's checksum, verifies the package metadata + checksums, records a disclosed
"note" review event, and sets "model" in the source drafts' task.json.

usage: python fix_provenance.py [--apply]
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, "/home/gireesh/task-factory")
from factory.models import TaskPackage  # noqa: E402
from factory.packaging.verify import verify_checksums  # noqa: E402
from factory.packaging.writer import CHECKSUMS, sha256_file  # noqa: E402
from factory.review.store import TaskStore  # noqa: E402

APPLY = "--apply" in sys.argv
MODEL = "claude-opus-5-5"
AUTHOR = "Claude Code agent (claude-opus-5-5) via task-factory MCP tools"
REVIEWER = "claude-code (claude-opus-5-5)"
ROOT = Path("/home/gireesh/task-factory/workdir")
REQUEST = {
    "click": ("Operator asked the agent to produce 5 new-feature tasks for pallets/click via the task-factory "
              "MCP tools. Feature idea chosen by the model from the factory's automated proposal research "
              "(MongoDB proposals); requirements, reference solution and hidden tests written by the model; "
              "validity decided by the factory's executed gates."),
    "zod": ("Operator asked the agent to produce 5 new-feature tasks for colinhacks/zod via the task-factory "
            "MCP tools. Feature designed by the model; requirements, reference solution and hidden tests "
            "written by the model; validity decided by the factory's executed gates."),
    "jsoncpp": ("Operator asked the agent to produce 5 new-feature tasks for open-source-parsers/jsoncpp via "
                "the task-factory MCP tools. Feature designed by the model; requirements, reference solution "
                "and hidden tests written by the model; validity decided by the factory's executed gates."),
}
NOTE = ("provenance corrected: written by {model} (Claude Code agent via task-factory MCP), not by a human; "
        "the earlier 'human-authored' label came from scaffold_task leaving task.json \"model\" unset. "
        "Only [generated_by] in task.toml changed (checksum updated); task content and gate results unchanged.")


def toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)  # a JSON string is a valid TOML basic string


def fix_toml(text: str, request: str) -> str:
    m = re.search(r"(?ms)^\[generated_by\]\n(.*?)(?=^\[|\Z)", text)
    if m is None:
        raise SystemExit("no [generated_by] block")
    body = m.group(1)
    keep = [ln for ln in body.splitlines() if not re.match(r"^(model|author|request|prompt_hash)\s*=", ln)]
    prompt_hash = hashlib.sha256(request.encode()).hexdigest()[:16]
    new_lines = [f"model = {toml_str(MODEL)}", f"author = {toml_str(AUTHOR)}",
                 f"request = {toml_str(request)}", f"prompt_hash = {toml_str(prompt_hash)}"]
    # keep schema_version first, then the corrected fields, then the rest (repair_attempts, blank line)
    head = [ln for ln in keep if ln.startswith("schema_version")]
    rest = [ln for ln in keep if not ln.startswith("schema_version")]
    new_body = "\n".join(head + new_lines + rest) + "\n"
    return text[: m.start(1)] + new_body + text[m.end(1):]


def update_checksum(pkg: Path) -> None:
    path = pkg / CHECKSUMS
    lines = path.read_text(encoding="utf-8").splitlines()
    new = sha256_file(pkg / "task.toml")
    out = [f"{new}  task.toml" if ln.endswith("  task.toml") else ln for ln in lines]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")


for repo, request in REQUEST.items():
    store_root = ROOT / repo / "tasks"
    pkgs = sorted(p.parent for p in store_root.glob("*/task.toml")) + \
        sorted(p.parent for p in (store_root / ".trash").glob("*/task.toml"))
    store = TaskStore(store_root, reviewer=REVIEWER)
    for pkg in pkgs:
        toml_path = pkg / "task.toml"
        old = toml_path.read_text(encoding="utf-8")
        before = TaskPackage.model_validate(tomllib.loads(old)).generated_by
        new = fix_toml(old, request)
        after = TaskPackage.model_validate(tomllib.loads(new)).generated_by  # must still parse
        assert verify_checksums(pkg) == [], f"{pkg.name}: checksums already broken before edit"
        print(f"{repo:8} {pkg.name:58} model {before.model!r} -> {after.model!r}"
              f"{'  [trash]' if pkg.parent.name == '.trash' else ''}")
        if APPLY:
            toml_path.write_text(new, encoding="utf-8")
            update_checksum(pkg)
            bad = verify_checksums(pkg)
            assert bad == [], f"{pkg.name}: checksum mismatch after edit: {bad}"
            if pkg.parent.name != ".trash":
                store.record(pkg.name, "note", NOTE.format(model=MODEL))
    for tj in sorted((ROOT / repo / "drafts").glob("*/task.json")):
        meta = json.loads(tj.read_text(encoding="utf-8"))
        print(f"{repo:8} draft {tj.parent.name}: model {meta.get('model')!r} -> {MODEL!r}")
        if APPLY:
            meta["model"] = MODEL
            meta["author"] = AUTHOR
            meta["request"] = request
            tj.write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

print("APPLIED" if APPLY else "dry run (pass --apply to write)")
