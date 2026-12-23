import contextlib
import io
import os
import subprocess
import sys
from types import SimpleNamespace
from unittest import mock

import pytest

from driver import FAIL, Driver
from engine import graph, state
from helpers import ROOT, make_run


def cli(root, *args):
    """Gọi main() ngay trong tiến trình test; nhanh hơn mở Python mới cho mỗi lệnh."""
    out, err = (io.TextIOWrapper(io.BytesIO(), encoding="gbk") for _ in range(2))
    with (mock.patch.dict(os.environ, CLAUDE_PROJECT_DIR=str(root)),
          contextlib.redirect_stdout(out), contextlib.redirect_stderr(err)):
        try:
            code = graph.main(list(args))
        except SystemExit as stop:
            code = stop.code
    for stream in (out, err):
        stream.flush()
    return SimpleNamespace(returncode=code, stdout=out.buffer.getvalue().decode("utf-8"),
                           stderr=err.buffer.getvalue().decode("utf-8"))


def test_real_process(tmp_path):
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(tmp_path), "PYTHONIOENCODING": "gbk"}
    r = subprocess.run([sys.executable, "-m", "engine.graph", "status"], cwd=ROOT, env=env,
                       capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
    assert r.returncode == 0 and "Chưa có lần chạy nào" in r.stdout.decode("utf-8")


def test_status_without_run(tmp_path):
    r = cli(tmp_path, "status")
    assert r.returncode == 0 and "Chưa có lần chạy nào" in r.stdout


def test_start_and_status(tmp_path):
    assert cli(tmp_path, "start", "--topic", "Điều khiển động cơ").returncode == 0
    out = cli(tmp_path, "status").stdout
    assert "N0" in out and "brief.json" in out and "Điều khiển động cơ" in out


def test_start_with_pdf(tmp_path):
    pdf = tmp_path / "a.pdf"
    pdf.write_bytes(b"%PDF-1")
    assert cli(tmp_path, "start", "--topic", "x", "--pdf", str(pdf)).returncode == 0
    assert "a.pdf" in cli(tmp_path, "status").stdout
    assert cli(tmp_path, "abandon").returncode == 0
    assert cli(tmp_path, "start", "--topic", "x", "--pdf", "khong_co.pdf").returncode != 0
    assert state.active_run(tmp_path) is None


def test_second_start_refused_while_active(tmp_path):
    cli(tmp_path, "start", "--topic", "x")
    assert cli(tmp_path, "start", "--topic", "y").returncode != 0


def test_status_from_new_process(tmp_path, monkeypatch):
    d = Driver(tmp_path, monkeypatch).at("N5")
    d.queue = [FAIL]
    d.work().advance()
    out = cli(tmp_path, "status").stdout
    assert "N5" in out and "còn 2" in out and "không khối nào dùng" in out


def test_status_lists_valid_commands(tmp_path):
    make_run(tmp_path, "G3")
    assert "G3 SỬA TIẾP" in cli(tmp_path, "status").stdout


def test_abandon_and_resume(tmp_path):
    run = make_run(tmp_path, "N4")
    assert run.run_dir.name in cli(tmp_path, "abandon").stdout
    assert state.active_run(tmp_path) is None and run.run_dir.exists()
    assert cli(tmp_path, "resume", run.run_dir.name).returncode == 0
    assert state.active_run(tmp_path).state == "N4"


def test_resume_refuses_unknown_and_finished(tmp_path):
    assert cli(tmp_path, "resume", "khong_co").returncode != 0
    assert cli(tmp_path, "resume", "../..").returncode != 0
    run = make_run(tmp_path, "DONE")
    state.set_active(tmp_path, None)
    assert cli(tmp_path, "resume", run.run_dir.name).returncode != 0


def test_revise_spec_needs_reason_and_n5(tmp_path):
    make_run(tmp_path, "N4")
    assert cli(tmp_path, "revise-spec").returncode != 0
    assert cli(tmp_path, "revise-spec", "--reason", "x").returncode != 0


def test_mermaid(tmp_path):
    assert "flowchart" in cli(tmp_path, "mermaid").stdout


def test_stats(tmp_path, monkeypatch):
    Driver(tmp_path, monkeypatch).at("DONE", verify=[FAIL])
    out = cli(tmp_path, "stats").stdout
    assert "N5" in out and "verify_fail: 1" in out and "reproduced" in out


@pytest.mark.parametrize("args", [(), ("khong_co",)])
def test_bad_usage(tmp_path, args):
    assert cli(tmp_path, *args).returncode != 0
