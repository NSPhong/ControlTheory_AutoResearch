import json
import subprocess
from types import SimpleNamespace

import pytest

import sample_data as sd
from engine import matlab_runner
from engine.checks import check_c2
from engine.matlab_runner import InfraError, matlab_literal, verify
from helpers import make_run, write

GOOD = {"matlab_release": "R2025a", "compile_ok": True, "errors": [], "unconnected": [],
        "unused_params": [], "shadowed_params": [], "literals": [],
        "scenarios": [{"id": "ol", "ok": True, "error": "", "timed_out": False, "stopped_early": False},
                      {"id": "cl", "ok": True, "error": "", "timed_out": False, "stopped_early": False}]}


@pytest.fixture
def run_n5(tmp_path):
    run = make_run(tmp_path, "N5")
    write(run, "spec.json", sd.SPEC)
    for name in ("dc_open", "dc_closed"):
        (run.run_dir / "model").mkdir(exist_ok=True)
        (run.run_dir / "model" / f"{name}.slx").write_bytes(name.encode())
    return run


@pytest.fixture
def fake_matlab(monkeypatch, run_n5):
    fake = SimpleNamespace(args=None, timeout=None, report=GOOD, returncode=0, error=None)

    def launch(args, timeout, log):
        fake.args, fake.timeout = args, timeout
        log.write_text("nhật ký", encoding="utf-8")
        if fake.error:
            raise fake.error
        if fake.report is not None:
            write(run_n5, f"results/{run_n5.attempt}/ge_report.json", fake.report)
        return fake.returncode
    monkeypatch.setattr(matlab_runner, "_launch", launch)
    monkeypatch.setattr(matlab_runner, "find_matlab", lambda: "C:/x/matlab.exe")
    return fake


def test_no_report_is_infra_error(run_n5, fake_matlab):
    fake_matlab.report, fake_matlab.returncode = None, 1
    with pytest.raises(InfraError) as e:
        verify(run_n5)
    assert e.value.log_path.exists()


def test_hang_is_infra_error(run_n5, fake_matlab):
    fake_matlab.error = subprocess.TimeoutExpired("matlab", 1)
    with pytest.raises(InfraError):
        verify(run_n5)


def test_matlab_not_installed(run_n5, monkeypatch):
    monkeypatch.setattr(matlab_runner.shutil, "which", lambda _: None)
    with pytest.raises(InfraError, match="MATLAB"):
        verify(run_n5)


def test_command_is_argument_list(run_n5, fake_matlab):
    verify(run_n5)
    assert fake_matlab.args[0].lower().endswith("matlab.exe") and fake_matlab.args[1] == "-batch"
    assert "ge_run(" in fake_matlab.args[2]


def test_time_limit_covers_every_simulation(run_n5, fake_matlab):
    spec = sd.fresh(sd.SPEC)
    spec["scenarios"][0]["seeds"] = [1, 2, 3]
    write(run_n5, "spec.json", spec)
    verify(run_n5)
    assert fake_matlab.timeout == 4 * 600 + 300


def test_quote_in_path_is_escaped():
    assert matlab_literal("C:/a'b") == "'C:/a''b'"


@pytest.mark.parametrize("field", ["errors", "unconnected", "unused_params", "shadowed_params"])
def test_c2_fails(field):
    assert check_c2({**GOOD, field: ["x"]})["passed"] is False


def test_c2_fails_on_compile_and_scenario():
    assert not check_c2({**GOOD, "compile_ok": False})["passed"]
    bad = {**GOOD, "scenarios": [{"id": "ol", "ok": False, "error": "phân kỳ", "timed_out": False, "stopped_early": False}]}
    assert "phân kỳ" in check_c2(bad)["errors"][0]


def test_timeout_is_named():
    bad = {**GOOD, "scenarios": [{"id": "ol", "ok": False, "error": "", "timed_out": True, "stopped_early": False}]}
    assert "quá thời gian" in check_c2(bad)["errors"][0]


def test_literals_only_warn():
    r = check_c2({**GOOD, "literals": ["dc/Gain=5"]})
    assert r["passed"] and r["warnings"]


def test_c3_skipped_when_c2_fails(run_n5, fake_matlab):
    fake_matlab.report = {**GOOD, "unused_params": ["J"]}
    v = verify(run_n5)
    assert v["passed"] is False and v["c3"] is None


def test_c2_pass_without_signals_is_not_a_pass(run_n5, fake_matlab):
    v = verify(run_n5)
    assert v["c2"]["passed"] and v["passed"] is False


def test_verification_is_saved_with_hashes(run_n5, fake_matlab):
    v = verify(run_n5)
    saved = json.loads((run_n5.run_dir / "results/1/verification.json").read_text(encoding="utf-8"))
    assert saved == v and v["attempt"] == 1
    assert set(v["model_sha256"]) == {"dc_open.slx", "dc_closed.slx"} and len(v["spec_sha256"]) == 64


def test_attempts_do_not_overwrite(run_n5, fake_matlab):
    verify(run_n5)
    assert verify(run_n5)["attempt"] == 2
    assert (run_n5.run_dir / "results/1/verification.json").exists()


def test_early_stop_fails_c2():
    bad = {**GOOD, "scenarios": [{**GOOD["scenarios"][0], "stopped_early": True}]}
    assert "dừng trước" in check_c2(bad)["errors"][0]


@pytest.mark.parametrize("text", [
    "License checkout failed. License Manager Error -4 Maximum number of users for Simscape reached.",
    "[Simulink:Engine:LicenseCheckoutFailed] Unable to check out", "Simscape license is not available"])
@pytest.mark.parametrize("where", ["compile", "sim"])
def test_licence_refusal_is_infra_error(run_n5, fake_matlab, text, where):
    if where == "compile":
        fake_matlab.report = {**GOOD, "compile_ok": False, "errors": [text]}
    else:
        fake_matlab.report = {**GOOD, "scenarios": [{**GOOD["scenarios"][0], "ok": False, "error": text}]}
    with pytest.raises(InfraError, match="license"):
        verify(run_n5)


def test_simulation_cache_is_not_part_of_the_model(run_n5):
    before = matlab_runner.model_hashes(run_n5.run_dir / "model")
    cache = run_n5.run_dir / "model" / "slprj" / "sim" / "varInfo.mat"
    cache.parent.mkdir(parents=True)
    cache.write_bytes(b"x")
    assert matlab_runner.model_hashes(run_n5.run_dir / "model") == before


def test_matlab_gets_the_same_matrix_text_as_params_m(run_n5, fake_matlab):
    spec = sd.fresh(sd.SPEC)
    spec["parameters"][0]["value"] = [[0], [1]]
    spec["scenarios"][0]["overrides"] = {"K": [1, 2]}
    write(run_n5, "spec.json", spec)
    verify(run_n5)
    sent = json.loads((run_n5.run_dir / "results/1/run_spec.json").read_text(encoding="utf-8"))
    assert sent["parameters"][0]["value"] == "[0; 1]"
    assert sent["scenarios"][0]["overrides"] == {"K": "[1 2]"}
    assert "run_spec.json" in fake_matlab.args[2]
