"""Compile and run C/C++ hidden test files on CMake/CTest repos (e.g. jsoncpp) and emit JUnit XML.

Usage (from repo root inside the sandbox):
    python3 .factory/cpp_junit_runner.py --report <xml_path> -- [<test_file.cpp> ...]

Modes:
- Selected files given: rebuild the CMake project, compile and run only the selected test
  file(s) against the built library, and emit JUnit XML with ``file=<relpath>`` on each
  ``<testcase>`` so task-factory maps IDs as ``<relpath>::<test_name>``.
- No files given (full suite): rebuild the CMake project, run ``ctest --output-junit``,
  compile and run any hidden ``tests/test_*.{c,cc,cpp,cxx}`` or ``tests/*_test.{c,cc,cpp,cxx}``
  files on disk, and merge all ``<testcase>`` elements into ``<report>``.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

_CPP_EXTS = {".c", ".cc", ".cpp", ".cxx"}
_MARKER_RE = re.compile(r"^\[(PASS|FAIL|SKIP)\]\s+(.+?)\s*$")


def _relpath(path: Path) -> str:
    try:
        return path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix().lstrip("./")


def _ensure_built() -> int:
    build = Path("build")
    if not (build / "CMakeCache.txt").is_file():
        cfg = subprocess.run(
            [
                "cmake", "-S", ".", "-B", "build",
                "-DCMAKE_BUILD_TYPE=Release",
                "-DBUILD_STATIC_LIBS=ON",
                "-DJSONCPP_WITH_TESTS=ON",
            ],
            capture_output=True,
            text=True,
        )
        if cfg.returncode != 0:
            sys.stderr.write(cfg.stdout + cfg.stderr)
            return cfg.returncode or 1
    bld = subprocess.run(["cmake", "--build", "build", "-j2"], capture_output=True, text=True)
    if bld.returncode != 0:
        sys.stderr.write(bld.stdout + bld.stderr)
        return bld.returncode or 1
    return 0


def _find_lib_flags() -> list[str]:
    build = Path("build")
    static_libs = sorted(
        build.rglob("*jsoncpp*.a"),
        key=lambda p: (p.name not in ("libjsoncpp.a", "libjsoncpp_static.a"), len(str(p))),
    )
    if static_libs:
        return [str(static_libs[0])]
    shared_libs = sorted(build.rglob("libjsoncpp*.so*"), key=lambda p: (len(p.name), str(p)))
    if shared_libs:
        so = shared_libs[0]
        rpath = f"-Wl,-rpath,{so.parent.resolve()}"
        if so.name == "libjsoncpp.so":
            return [f"-L{so.parent}", "-ljsoncpp", rpath]
        return [str(so), rpath]
    objs = sorted(
        p for p in (build / "src" / "lib_json").rglob("*.o") if p.is_file()
    ) if (build / "src" / "lib_json").is_dir() else []
    return [str(o) for o in objs]


def _compiler_for(test_file: Path) -> tuple[str, str]:
    if test_file.suffix == ".c":
        return os.environ.get("CC") or shutil.which("gcc") or shutil.which("clang") or "gcc", "-std=c11"
    return os.environ.get("CXX") or shutil.which("g++") or shutil.which("clang++") or "g++", "-std=c++17"


def _testcase_el(classname: str, name: str, file_attr: str | None, elapsed: float,
                 status: str = "passed", message: str = "") -> ET.Element:
    attrib = {"classname": classname, "name": name, "time": f"{elapsed:.4f}"}
    if file_attr:
        attrib["file"] = file_attr
    el = ET.Element("testcase", attrib)
    clean_msg = " ".join(message.split())[:500]
    if status == "failed":
        ET.SubElement(el, "failure", {"message": clean_msg or "failed"})
    elif status == "error":
        ET.SubElement(el, "error", {"message": clean_msg or "error"})
    elif status == "skipped":
        ET.SubElement(el, "skipped")
    return el


def _parse_marker_output(stdout: str, rel: str, duration: float, exit_code: int, stderr: str) -> list[ET.Element]:
    cases: list[ET.Element] = []
    has_bad = False
    for raw in stdout.splitlines():
        m = _MARKER_RE.match(raw.strip())
        if not m:
            continue
        kind, rest = m.group(1), m.group(2)
        if kind == "PASS":
            cases.append(_testcase_el(rel, rest, rel, 0.0, "passed"))
        elif kind == "SKIP":
            cases.append(_testcase_el(rel, rest, rel, 0.0, "skipped"))
        elif kind == "FAIL":
            name, _, msg = rest.partition(":")
            has_bad = True
            cases.append(_testcase_el(rel, name.strip(), rel, 0.0, "failed", msg.strip()))
    if not cases:
        tail = (stderr or stdout).strip()[-400:]
        status = "passed" if exit_code == 0 else "failed"
        msg = f"exit code {exit_code}: {tail}" if exit_code != 0 else ""
        cases.append(_testcase_el(rel, "main", rel, duration, status, msg))
    elif exit_code != 0 and not has_bad:
        tail = (stderr or stdout).strip()[-400:]
        cases.append(_testcase_el(rel, "process_exit", rel, 0.0, "error", f"exit code {exit_code}: {tail}"))
    return cases


def _compile_and_run(test_file: Path, tmp_dir: Path, lib_flags: list[str]) -> tuple[int, list[ET.Element]]:
    rel = _relpath(test_file)
    cc, std = _compiler_for(test_file)
    inc = ["-Iinclude"]
    if Path("build/include").is_dir():
        inc.append("-Ibuild/include")
    exe = tmp_dir / (re.sub(r"[^A-Za-z0-9_.-]+", "_", rel) + ".out")
    comp = subprocess.run(
        [cc, std, "-O2", *inc, str(test_file), *lib_flags, "-pthread", "-o", str(exe)],
        capture_output=True,
        text=True,
    )
    if comp.returncode != 0:
        sys.stderr.write(f"[cpp_junit_runner] compile failed for {rel}:\n{comp.stdout}{comp.stderr}")
        return comp.returncode or 1, []
    t0 = time.monotonic()
    run = subprocess.run([str(exe)], capture_output=True, text=True)
    dur = time.monotonic() - t0
    if run.stdout:
        sys.stdout.write(run.stdout)
    if run.stderr:
        sys.stderr.write(run.stderr)
    cases = _parse_marker_output(run.stdout, rel, dur, run.returncode, run.stderr)
    bad = any(tc.find("failure") is not None or tc.find("error") is not None for tc in cases)
    rc = 0 if (run.returncode == 0 and not bad) else (run.returncode or 1)
    return rc, cases


def _normalize_ctest_case(tc: ET.Element) -> ET.Element:
    attrib = {k: " ".join(v.split()) for k, v in tc.attrib.items() if k in ("name", "classname", "file", "time")}
    out = ET.Element("testcase", attrib)
    status = (tc.get("status") or "").lower()
    copied = False
    for child in tc:
        if child.tag in ("failure", "error", "skipped"):
            c_attrib = {k: " ".join(v.split())[:500] for k, v in child.attrib.items()}
            if child.tag in ("failure", "error") and "message" not in c_attrib and child.text and child.text.strip():
                c_attrib["message"] = " ".join(child.text.split())[:500]
            out.append(ET.Element(child.tag, c_attrib))
            copied = True
    if not copied:
        if status in ("fail", "failed"):
            ET.SubElement(out, "failure", {"message": "ctest failed"})
        elif status in ("notrun", "disabled", "skipped"):
            ET.SubElement(out, "skipped")
    return out


def _run_ctest(tmp_dir: Path) -> tuple[int, list[ET.Element]]:
    ctest_xml = tmp_dir / "ctest.xml"
    proc = subprocess.run(
        ["ctest", "--test-dir", "build", "--output-on-failure", "--output-junit", str(ctest_xml)],
        capture_output=True,
        text=True,
    )
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)
    cases: list[ET.Element] = []
    if ctest_xml.is_file():
        root = ET.fromstring(ctest_xml.read_text(encoding="utf-8", errors="replace"))
        cases = [_normalize_ctest_case(tc) for tc in root.iter("testcase")]
    return proc.returncode, cases


def _discover_extra_tests() -> list[Path]:
    root = Path("tests")
    if not root.is_dir():
        return []
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix in _CPP_EXTS and (p.name.startswith("test_") or p.stem.endswith("_test"))
    )


def _write_junit(report_path: Path, cases: list[ET.Element]) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    # Keep each <testcase> on a single line so both ElementTree and Harbor's line-based grep
    # (grep -cE '<(failure|error|skipped)[ >/]') parse exact pass/fail counts.
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<testsuites>"]
    for tc in cases:
        xml_line = " ".join(ET.tostring(tc, encoding="unicode").splitlines())
        lines.append(xml_line)
    lines.append("</testsuites>")
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compile/run C++ tests and emit JUnit XML.")
    parser.add_argument("--report", required=True, help="Output JUnit XML path")
    parser.add_argument("files", nargs="*", help="Selected test files (empty = full suite)")
    args = parser.parse_args(argv)

    build_rc = _ensure_built()
    if build_rc != 0:
        return build_rc

    report_path = Path(args.report)
    lib_flags = _find_lib_flags()

    with tempfile.TemporaryDirectory(prefix="factory-cpp-") as tmp:
        tmp_dir = Path(tmp)
        if args.files:
            all_cases: list[ET.Element] = []
            overall_rc = 0
            for raw_file in args.files:
                tf = Path(raw_file)
                if not tf.is_file():
                    sys.stderr.write(f"[cpp_junit_runner] missing test file: {raw_file}\n")
                    return 1
                rc, cases = _compile_and_run(tf, tmp_dir, lib_flags)
                if not cases:
                    return rc or 1
                all_cases.extend(cases)
                if rc != 0:
                    overall_rc = rc
            _write_junit(report_path, all_cases)
            return overall_rc

        ctest_rc, ctest_cases = _run_ctest(tmp_dir)
        extra_cases: list[ET.Element] = []
        overall_rc = ctest_rc
        for tf in _discover_extra_tests():
            rc, cases = _compile_and_run(tf, tmp_dir, lib_flags)
            if not cases:
                rel = _relpath(tf)
                extra_cases.append(_testcase_el(rel, "compile_error", rel, 0.0, "error", "compile failed"))
                overall_rc = rc or 1
            else:
                extra_cases.extend(cases)
                if rc != 0:
                    overall_rc = rc
        combined = [*ctest_cases, *extra_cases]
        if combined:
            _write_junit(report_path, combined)
        return overall_rc


if __name__ == "__main__":
    sys.exit(main())
