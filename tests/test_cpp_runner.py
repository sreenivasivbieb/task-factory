"""Tests for C++/CMake jsoncpp runner helper and hackathon configuration."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

from factory.config import FactoryConfig
from factory.ecosystems import configure, registry
from factory.models import RepoSpec
from factory.repo.inspector import inspect_repo
from factory.runner import cpp_junit_runner
from factory.runner.parsers import parse_junit
from factory.runner.test_runner import build_command

ROOT = Path(__file__).resolve().parents[1]


def test_jsoncpp_config_loads_and_inspects_cmake_repo(tmp_path):
    cfg = FactoryConfig.load(ROOT / "configs" / "jsoncpp-hackathon.toml")
    configure(cfg.ecosystems)
    try:
        (tmp_path / "CMakeLists.txt").write_text("cmake_minimum_required(VERSION 3.10)\n", encoding="utf-8")
        spec = RepoSpec(
            name="jsoncpp",
            source="https://github.com/open-source-parsers/jsoncpp",
            commit_sha="0" * 40,
            local_path=str(tmp_path),
        )
        res = inspect_repo(spec, cfg.env)
        assert res.status == "ok", res.reasons
        env = res.env
        assert env is not None
        assert env.framework == "ctest"
        assert env.select == "files"
        assert env.report_format == "junit"
        assert env.test_timeout_s == 900
        assert ".factory/cpp_junit_runner.py" in env.helper_files
        assert build_command(env, None) == "python3 .factory/cpp_junit_runner.py --report .factory/report.xml --"
        assert build_command(env, ["tests/test_feat.cpp"]) == (
            "python3 .factory/cpp_junit_runner.py --report .factory/report.xml -- tests/test_feat.cpp"
        )
        rules = registry().mutation_rules()
        assert any("*.h" in r.files for r in rules.error_branch)
        assert any("*.cpp" in r.files for r in rules.error_branch)
    finally:
        configure({})


def test_cpp_junit_runner_marker_parsing_and_xml_serialization(tmp_path):
    stdout = "\n".join([
        "noise before tests",
        "[PASS] basic_merge",
        "[FAIL] null_key: expected throws",
        "[SKIP] optional_perf",
    ])
    cases = cpp_junit_runner._parse_marker_output(stdout, "tests/test_merge.cpp", 0.12, 1, "")
    report = tmp_path / "report.xml"
    cpp_junit_runner._write_junit(report, cases)

    xml_text = report.read_text(encoding="utf-8")
    parsed = {r.test_id: r.status for r in parse_junit(xml_text, ["/repo"])}
    assert parsed == {
        "tests/test_merge.cpp::basic_merge": "passed",
        "tests/test_merge.cpp::null_key": "failed",
        "tests/test_merge.cpp::optional_perf": "skipped",
    }
    # Harbor's test.sh counts <testcase[ >] and <(failure|error|skipped)[ >/] line-by-line.
    tc_lines = [ln for ln in xml_text.splitlines() if "<testcase " in ln]
    assert len(tc_lines) == 3


def test_cpp_junit_runner_crash_and_fallback_and_ctest_normalization():
    crash_cases = cpp_junit_runner._parse_marker_output("[PASS] ok\n", "tests/test_x.cpp", 0.1, -11, "segfault")
    assert [c.get("name") for c in crash_cases] == ["ok", "process_exit"]
    assert crash_cases[1].find("error") is not None

    plain_cases = cpp_junit_runner._parse_marker_output("all assertions ok\n", "tests/test_plain.cpp", 0.2, 0, "")
    assert len(plain_cases) == 1 and plain_cases[0].get("name") == "main"
    assert plain_cases[0].find("failure") is None

    ctest_tc = ET.fromstring('<testcase name="jsoncpp_test" classname="jsoncpp_test" status="fail" time="0.5"/>')
    norm = cpp_junit_runner._normalize_ctest_case(ctest_tc)
    assert norm.find("failure") is not None


def test_gemini_model_client_defaults_and_hackathon_configs(monkeypatch):
    from factory.model_client import ModelClient

    monkeypatch.delenv("FACTORY_MODEL_URL", raising=False)
    monkeypatch.delenv("FACTORY_MODEL_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gem-key")
    client = ModelClient("gemini/gemini-3.5-flash-lite")
    assert client.base_url == "https://generativelanguage.googleapis.com/v1beta/openai"
    assert client.key == "test-gem-key"
    assert client._wire_model == "gemini-3.5-flash-lite"

    for name in ("click-hackathon.toml", "zod-hackathon.toml", "jsoncpp-hackathon.toml"):
        cfg = FactoryConfig.load(ROOT / "configs" / name)
        assert cfg.reference.models.profiler == ["gemini/gemini-3.5-flash-lite"]


def test_model_client_reply_converts_native_tool_calls_and_errors_on_empty(monkeypatch):
    import pytest

    from factory.errors import ModelProviderError
    from factory.model_client import ModelClient

    monkeypatch.setenv("GEMINI_API_KEY", "test-gem-key")
    client = ModelClient("gemini/gemini-3.5-flash-lite")

    monkeypatch.setattr(client, "complete", lambda _m: {
        "role": "assistant",
        "tool_calls": [{"function": {"name": " peers ", "arguments": "{}"}}],
    })
    assert client.reply([{"role": "user", "content": "hi"}]) == '{"tool": "peers", "args": {}}'

    monkeypatch.setattr(client, "complete", lambda _m: {"role": "assistant", "content": ""})
    with pytest.raises(ModelProviderError, match="no text"):
        client.reply([{"role": "user", "content": "hi"}])


def test_openrouter_model_client_defaults_and_key_fallback(monkeypatch):
    from factory.model_client import ModelClient

    monkeypatch.delenv("FACTORY_MODEL_URL", raising=False)
    monkeypatch.delenv("FACTORY_MODEL_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    client = ModelClient("openrouter/qwen/qwen3-coder:free")
    assert client.base_url == "https://openrouter.ai/api/v1"
    assert client.key == "sk-or-test"
    assert client._wire_model == "qwen/qwen3-coder:free"

    monkeypatch.setenv("FACTORY_MODEL_URL", "https://openrouter.ai/api/v1")
    direct = ModelClient("nvidia/nemotron-3-ultra-550b-a55b:free")
    assert direct.base_url == "https://openrouter.ai/api/v1"
    assert direct.key == "sk-or-test"
    assert direct._wire_model == "nvidia/nemotron-3-ultra-550b-a55b:free"
