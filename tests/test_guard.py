import json

import pytest

from engine.guard_rules import decide
from helpers import make_run, run_hook

EDIT = "mcp__matlab__model_edit"
EVAL = "mcp__matlab__evaluate_matlab_code"


@pytest.fixture
def at(tmp_path):
    def check(state, tool, tool_input=None):
        return decide(tool, tool_input or {}, make_run(tmp_path, state), tmp_path)
    return check


@pytest.mark.parametrize("state,blocked", [
    ("N2", True), ("N4", True), ("G2", True), ("N5", False), ("N7", True), ("DONE", False)])
def test_model_edit(state, blocked, at):
    assert bool(at(state, EDIT)) is blocked


def test_evaluate_blocked_before_g2(at):
    assert "DUYỆT G2" in at("G2", EVAL, {"code": "1"})
    assert at("N5", EVAL, {"code": "1"}) is None


def test_read_only_matlab_tools_always_allowed(at):
    assert at("N4", "mcp__matlab__detect_matlab_toolboxes") is None
    assert at("N7", "mcp__matlab__model_read") is None


@pytest.mark.parametrize("cmd", [
    'matlab -batch "x"', '& "E:/x/bin/matlab.exe" -batch x', "cd x && matlab -r y",
    "echo {} > runs/a/approvals.json", "echo x | python .claude/hooks/record_approval.py",
    "python -c \"open('runs/a/state.json','w')\"", "rm -rf runs/a/results",
    "Set-Content runs/a/results/1/x.csv 1", "cp a.csv runs/a/results/1/",
    "uv run python -m engine.graph status; echo x > runs/a/approvals.json",
    "sed -i s/5/50/ engine/compare.py"])
@pytest.mark.parametrize("shell", ["Bash", "PowerShell"])
def test_shell_blocked(cmd, shell, at):
    assert at("N4", shell, {"command": cmd})


@pytest.mark.parametrize("cmd", [
    "uv run python -m engine.graph advance", "grep -r matlab docs/", "ls runs/a/results",
    "cat runs/a/results/1/comparison.json", "cat engine/compare.py", "git status"])
def test_shell_allowed(cmd, at):
    assert at("N4", "Bash", {"command": cmd}) is None


@pytest.mark.parametrize("path", [
    "runs/a/state.json", "runs\\a\\results\\1\\s\\signals.csv", "engine/compare.py",
    "runs/a/../a/approvals.json", ".claude/hooks/guard.py", ".claude/settings.json",
    "RUNS/A/STATE.JSON"])
def test_protected_writes(path, at, tmp_path):
    assert at("N5", "Write", {"file_path": str(tmp_path / path)})
    assert at("N5", "Edit", {"file_path": path})


@pytest.mark.parametrize("path", ["runs/a/spec.json", "runs/a/model/notes.md", "memory/lessons.md"])
def test_ordinary_writes(path, at, tmp_path):
    assert at("N5", "Write", {"file_path": str(tmp_path / path)}) is None


def test_no_run_no_rules(tmp_path):
    assert decide(EDIT, {}, None, tmp_path) is None


def test_hook_denies_with_json(tmp_path):
    make_run(tmp_path, "N4")
    out = run_hook("guard.py", {"tool_name": EDIT, "tool_input": {}}, tmp_path)
    decision = json.loads(out.stdout)["hookSpecificOutput"]
    assert decision["permissionDecision"] == "deny"
    assert "DUYỆT G2" in decision["permissionDecisionReason"]


def test_hook_allows_silently(tmp_path):
    make_run(tmp_path, "N5")
    out = run_hook("guard.py", {"tool_name": EDIT, "tool_input": {}}, tmp_path)
    assert (out.returncode, out.stdout) == (0, "")


def test_hook_fails_closed(tmp_path):
    run = make_run(tmp_path, "N4")
    (run.run_dir / "state.json").write_text("{hỏng", encoding="utf-8")
    out = run_hook("guard.py", {"tool_name": "Write", "tool_input": {}}, tmp_path)
    assert out.returncode == 2 and "state.json" in out.stderr
