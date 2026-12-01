"""Build the click gate self-test fixtures from the valid subcommand-aliases draft.

Every fixture is the valid draft with ONE deliberate defect. ``factory selftest`` (and the
``selftest`` step of ``factory pipeline configs/pipeline-click.toml``) must reject each with the
code in its task.json ``expect``; the unchanged copy must come out ``valid``. This proves the gates
catch broken tasks on the real starter repository, not only on toy fixtures.

usage: python examples/click/make_selftest.py      (rewrites examples/click/selftest/)
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "drafts" / "click-subcommand-aliases"
OUT = HERE / "selftest"
TEST = Path("tests/tests/test_command_aliases.py")
CORE = Path("after/src/click/core.py")
TAGS = ["new endpoint or command", "api design"]


def fixture(name: str, expect: str, title: str, src: Path = SRC) -> Path:
    d = OUT / name
    shutil.copytree(src, d, ignore=shutil.ignore_patterns("__pycache__"))
    base = json.loads((src / "task.json").read_text(encoding="utf-8"))["title"]
    meta = {"title": f"{base} ({title})", "kind": "feature", "tags": TAGS, "expect": expect,
            "model": "claude-opus-5-5", "author": "self-test fixture derived from a valid draft"}
    (d / "task.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return d


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert text.count(old) >= 1, f"{path}: {old!r} not found"
    path.write_text(text.replace(old, new), encoding="utf-8")


def main() -> None:
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()

    fixture("good_subcommand_aliases", "valid", "valid copy")

    # G2: a hidden test expects the wrong value (duplicates are dropped, the test keeps one).
    d = fixture("bad_fails_with_patch", "FEATURE_TESTS_FAIL_WITH_PATCH", "test expects wrong dedupe")
    edit(d / TEST, 'assert cmd.aliases == ["rm", "del", "erase"]', 'assert cmd.aliases == ["rm", "del", "rm", "erase"]')

    # G3: the hidden tests only check behaviour click already has.
    d = fixture("bad_passes_without_patch", "FEATURE_TESTS_PASS_WITHOUT_PATCH", "tests check old behaviour")
    (d / TEST).write_text('''import click


def _cli():
    @click.group()
    def cli():
        pass

    @cli.command()
    def remove():
        click.echo("remove")

    return cli


def test_registered_name_still_works(runner):
    assert runner.invoke(_cli(), ["remove"]).output == "remove\\n"


def test_unknown_name_still_fails(runner):
    result = runner.invoke(_cli(), ["rmx"])
    assert result.exit_code == 2
    assert "No such command 'rmx'" in result.output
''', encoding="utf-8")

    # G7: the tests use click.MutuallyExclusiveGroup, but the requirements never name the class
    # (from the valid mutually-exclusive-options draft, with the class name removed from requirements.md).
    d = fixture("bad_underspecified", "UNDERSPECIFIED", "requirements never name the new class",
                src=HERE / "drafts" / "click-mutually-exclusive-options")
    req = (d / "requirements.md").read_text(encoding="utf-8")
    req = re.sub(r"`?(click\.)?MutuallyExclusiveGroup`?", "a new option-group class", req)
    assert "MutuallyExclusiveGroup" not in req
    (d / "requirements.md").write_text(req, encoding="utf-8")

    # G1: the reference also edits the repository's test configuration.
    d = fixture("bad_touches_protected", "SOLUTION_TOUCHES_PROTECTED", "reference edits tests/conftest.py")
    (d / "after/tests").mkdir(parents=True)
    (d / "after/tests/conftest.py").write_text('''import pytest

from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner(request):
    return CliRunner(catch_exceptions=False)
''', encoding="utf-8")

    # G4: the reference also changes existing help output ("[default: x]" -> "[default= x]").
    d = fixture("bad_regression", "REGRESSION", "reference breaks the default help text")
    edit(d / CORE, '_("default: {default}")', '_("default= {default}")')

    # G6: tests only check the empty default, so wrong implementations (e.g. a dropped error branch) survive.
    d = fixture("bad_weak_tests", "NEG_CONTROL_PASSED", "weak tests")
    (d / TEST).write_text('''import click


def test_aliases_default_is_empty_list():
    assert click.Command("x").aliases == []
''', encoding="utf-8")

    # G1: a stale reference patch whose context does not exist in click 8.5.1.
    d = fixture("bad_patch_apply", "PATCH_APPLY_FAIL", "stale patch")
    shutil.rmtree(d / "after")
    (d / "solution.diff").write_text('''diff --git a/src/click/core.py b/src/click/core.py
--- a/src/click/core.py
+++ b/src/click/core.py
@@ -1,3 +1,4 @@
-this line is not in click 8.5.1
+this patch was written against another version
 and so it cannot apply
 to the pinned commit
''', encoding="utf-8")

    for p in sorted(OUT.iterdir()):
        print(f"{p.name:28} expect {json.loads((p / 'task.json').read_text())['expect']}")


if __name__ == "__main__":
    main()
