"""Build the zod gate self-test fixtures from the valid number-decimals draft.

Every fixture is the valid draft with ONE deliberate defect. ``factory selftest`` (and the
``selftest`` step of ``factory pipeline configs/pipeline-zod.toml``) must reject each with the code
in its task.json ``expect``; the unchanged copy must come out ``valid``.
(G7 / UNDERSPECIFIED has no fixture here: zod's tests import the package ``zod/v4``, and the static
spec check follows relative JavaScript imports only.)

usage: python examples/zod/make_selftest.py [path/to/pristine/zod/checkout]
       (default checkout: workdir/pipeline-zod/zod/repos/zod, created by 'factory load')
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = HERE / "drafts" / "zod-number-decimals"
OUT = HERE / "selftest"
TEST = Path("tests/packages/zod/src/v4/classic/tests/number-decimals.test.ts")


def fixture(name: str, expect: str, title: str) -> Path:
    d = OUT / name
    shutil.copytree(SRC, d)
    base = json.loads((SRC / "task.json").read_text(encoding="utf-8"))["title"]
    meta = {"title": f"{base} ({title})", "kind": "feature", "tags": ["validation rule", "edge-case handling"],
            "expect": expect, "model": "claude-opus-5-5", "author": "self-test fixture derived from a valid draft"}
    (d / "task.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return d


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path}: {old!r} not found"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def main() -> None:
    checkout = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "workdir/pipeline-zod/zod/repos/zod"
    if not (checkout / "packages/zod/src/v4/locales/en.ts").is_file():
        sys.exit(f"no pristine zod checkout at {checkout} (run 'factory load' first or pass a path)")
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()

    fixture("good_number_decimals", "valid", "valid copy")

    # G2: a hidden test expects the wrong default message.
    d = fixture("bad_fails_with_patch", "FEATURE_TESTS_FAIL_WITH_PATCH", "test expects a wrong message")
    edit(d / TEST, 'message: "Expected at most 2 decimal places"', 'message: "Expected at most 3 decimal places"')

    # G3: the hidden tests only check behaviour zod already has.
    d = fixture("bad_passes_without_patch", "FEATURE_TESTS_PASS_WITHOUT_PATCH", "tests check old behaviour")
    (d / TEST).write_text('''import { expect, test } from "vitest";
import * as z from "zod/v4";

test("numbers still parse", () => {
  expect(z.number().parse(1.25)).toBe(1.25);
});

test("strings are still rejected", () => {
  expect(z.number().safeParse("1").success).toBe(false);
});
''', encoding="utf-8")

    # G1: the reference also edits an existing zod test file.
    d = fixture("bad_touches_protected", "SOLUTION_TOUCHES_PROTECTED", "reference edits number.test.ts")
    rel = Path("packages/zod/src/v4/classic/tests/number.test.ts")
    dest = d / "after" / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text((checkout / rel).read_text(encoding="utf-8") + "\n// edited by the reference solution\n",
                    encoding="utf-8")

    # G4: the reference also rewords zod's generic "Invalid input" message.
    d = fixture("bad_regression", "REGRESSION", "reference rewords existing error messages")
    rel = Path("packages/zod/src/v4/locales/en.ts")
    dest = d / "after" / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    text = (checkout / rel).read_text(encoding="utf-8")
    assert 'return "Invalid input";' in text
    dest.write_text(text.replace('return "Invalid input";', 'return "Bad input";'), encoding="utf-8")

    # G6: one shallow test, so wrong implementations survive.
    d = fixture("bad_weak_tests", "NEG_CONTROL_PASSED", "weak tests")
    (d / TEST).write_text('''import { expect, test } from "vitest";
import * as z from "zod/v4";

test("decimals exists", () => {
  expect(typeof z.number().decimals).toBe("function");
});
''', encoding="utf-8")

    # G1: a stale reference patch.
    d = fixture("bad_patch_apply", "PATCH_APPLY_FAIL", "stale patch")
    shutil.rmtree(d / "after")
    (d / "solution.diff").write_text('''diff --git a/packages/zod/src/v4/classic/schemas.ts b/packages/zod/src/v4/classic/schemas.ts
--- a/packages/zod/src/v4/classic/schemas.ts
+++ b/packages/zod/src/v4/classic/schemas.ts
@@ -1,3 +1,4 @@
-this line is not in zod at d40c329
+this patch was written against another version
 and so it cannot apply
 to the pinned commit
''', encoding="utf-8")

    for p in sorted(OUT.iterdir()):
        print(f"{p.name:28} expect {json.loads((p / 'task.json').read_text())['expect']}")


if __name__ == "__main__":
    main()
