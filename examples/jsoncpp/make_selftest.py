"""Build the jsoncpp gate self-test fixtures from the valid value-stats draft.

Every fixture is the valid draft with ONE deliberate defect. ``factory selftest`` (and the
``selftest`` step of ``factory pipeline configs/pipeline-jsoncpp.toml``) must reject each with the
code in its task.json ``expect``; the unchanged copy must come out ``valid``.
(G7 / UNDERSPECIFIED has no fixture here: the static spec check covers Python and JavaScript only.)

usage: python examples/jsoncpp/make_selftest.py [path/to/pristine/jsoncpp/checkout]
       (default checkout: workdir/pipeline-jsoncpp/jsoncpp/repos/jsoncpp, created by 'factory load')
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
SRC = HERE / "drafts" / "jsoncpp-value-stats"
OUT = HERE / "selftest"
TEST = Path("tests/tests/test_value_stats.cpp")


def fixture(name: str, expect: str, title: str) -> Path:
    d = OUT / name
    shutil.copytree(SRC, d)
    base = json.loads((SRC / "task.json").read_text(encoding="utf-8"))["title"]
    meta = {"title": f"{base} ({title})", "kind": "feature", "tags": ["api design", "edge-case handling"],
            "expect": expect, "model": "claude-opus-5-5", "author": "self-test fixture derived from a valid draft"}
    (d / "task.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return d


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{path}: {old!r} not found"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


MINI = '''// {what}
#include <json/json.h>

#include <cstdio>
#include <stdexcept>
#include <string>

#define CHECK(cond)                                                            \\
  do {{                                                                         \\
    if (!(cond))                                                               \\
      throw std::runtime_error(std::string("CHECK failed: ") + #cond);         \\
  }} while (0)

{body}

int main() {{
  int failed = 0;
  for (auto t : {{{names}}}) {{
    try {{
      t.fn();
      std::printf("[PASS] %s\\n", t.name);
    }} catch (const std::exception& e) {{
      std::printf("[FAIL] %s: %s\\n", t.name, e.what());
      ++failed;
    }}
  }}
  return failed ? 1 : 0;
}}
'''


def mini(what: str, tests: dict[str, str]) -> str:
    body = "struct T { const char* name; void (*fn)(); };\n\n" + "\n\n".join(
        f"static void {n}() {{\n{b}\n}}" for n, b in tests.items())
    return MINI.format(what=what, body=body, names=", ".join(f'T{{"{n}", {n}}}' for n in tests))


def main() -> None:
    checkout = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "workdir/pipeline-jsoncpp/jsoncpp/repos/jsoncpp"
    if not (checkout / "src/lib_json/json_writer.cpp").is_file():
        sys.exit(f"no pristine jsoncpp checkout at {checkout} (run 'factory load' first or pass a path)")
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()

    fixture("good_value_stats", "valid", "valid copy")

    # G2: a hidden test expects the wrong count.
    d = fixture("bad_fails_with_patch", "FEATURE_TESTS_FAIL_WITH_PATCH", "test expects a wrong count")
    edit(d / TEST, "CHECK_EQ(Json::computeStats(Json::Value()).nulls, 1u);",
         "CHECK_EQ(Json::computeStats(Json::Value()).nulls, 2u);")

    # G3: the hidden tests only check behaviour jsoncpp already has.
    d = fixture("bad_passes_without_patch", "FEATURE_TESTS_PASS_WITHOUT_PATCH", "tests check old behaviour")
    (d / TEST).write_text(mini("Tests of existing Json::Value behaviour only.", {
        "test_array_size": "  Json::Value v(Json::arrayValue);\n  v.append(1);\n  v.append(2);\n  CHECK(v.size() == 2u);",
        "test_object_member": '  Json::Value v;\n  v["a"] = 1;\n  CHECK(v.isMember("a"));',
    }), encoding="utf-8")

    # G1: the reference also edits the repository's own unit tests.
    d = fixture("bad_touches_protected", "SOLUTION_TOUCHES_PROTECTED", "reference edits src/test_lib_json")
    dest = d / "after/src/test_lib_json/main.cpp"
    dest.parent.mkdir(parents=True)
    dest.write_text((checkout / "src/test_lib_json/main.cpp").read_text(encoding="utf-8")
                    + "\n// edited by the reference solution\n", encoding="utf-8")

    # G4: the reference also changes jsontestrunner's value-tree output (null -> nil), which only the
    # existing CTest suites (jsoncpp_readerwriter*) check. A library change would not reach G4: jsoncpp
    # runs its unit tests as a post-build step (JSONCPP_WITH_POST_BUILD_UNITTEST), so the build itself
    # fails and the gate rejects the draft earlier, at G2, as a build failure.
    d = fixture("bad_regression", "REGRESSION", "reference breaks jsontestrunner output")
    dest = d / "after/src/jsontestrunner/main.cpp"
    dest.parent.mkdir(parents=True)
    dest.write_text((checkout / "src/jsontestrunner/main.cpp").read_text(encoding="utf-8"), encoding="utf-8")
    edit(dest, '"%s=null\\n"', '"%s=nil\\n"')

    # G6: one shallow test, so wrong implementations survive.
    d = fixture("bad_weak_tests", "NEG_CONTROL_PASSED", "weak tests")
    (d / TEST).write_text(mini("Weak hidden test: only checks that computeStats exists.", {
        "test_exists": "  const Json::ValueStats s = Json::computeStats(Json::Value());\n  (void)s;\n  CHECK(true);",
    }), encoding="utf-8")

    # G1: a stale reference patch.
    d = fixture("bad_patch_apply", "PATCH_APPLY_FAIL", "stale patch")
    shutil.rmtree(d / "after")
    (d / "solution.diff").write_text('''diff --git a/include/json/json.h b/include/json/json.h
--- a/include/json/json.h
+++ b/include/json/json.h
@@ -1,3 +1,4 @@
-this line is not in jsoncpp 1.10.0
+this patch was written against another version
 and so it cannot apply
 to the pinned commit
''', encoding="utf-8")

    for p in sorted(OUT.iterdir()):
        print(f"{p.name:28} expect {json.loads((p / 'task.json').read_text())['expect']}")


if __name__ == "__main__":
    main()
