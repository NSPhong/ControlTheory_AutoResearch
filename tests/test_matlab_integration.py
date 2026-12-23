"""Cần MATLAB thật: uv run pytest -m matlab"""
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

import sample_data as sd
from engine.compare import compare_run
from engine.matlab_runner import matlab_literal, verify
from engine.report_data import build
from helpers import ROOT, make_run, write

pytestmark = pytest.mark.matlab
VARIANTS = ["good", "literal_J", "flipped_feedback", "open_port", "slow"]


def prepare(root, variant):
    run = make_run(root / variant, "N5")
    spec = sd.fresh(sd.SPEC)
    if variant == "slow":
        for s in spec["scenarios"]:
            s.update(stop_time=1e7, timeout_s=3)
    write(run, "spec.json", spec)
    (run.run_dir / "model").mkdir()
    return run


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    root = tmp_path_factory.mktemp("dc")
    runs = {v: prepare(root, v) for v in VARIANTS}
    calls = "; ".join(f"make_dc_motor({matlab_literal(r.run_dir / 'model')}, '{v}')" for v, r in runs.items())
    subprocess.run(["matlab", "-batch", f"addpath({matlab_literal(ROOT / 'tests' / 'matlab')}); {calls}"],
                   check=True, timeout=180, capture_output=True, stdin=subprocess.DEVNULL)
    with ThreadPoolExecutor(3) as pool:
        return dict(zip(runs, pool.map(verify, runs.values())))


def actual(v, cid):
    return next(c["actual"] for c in v["c3"]["criteria"] if c["id"] == cid)


def test_good_model_matches_analytic(results):
    v = results["good"]
    assert v["passed"], v
    assert actual(v, "ol_final") == pytest.approx(0.0999001, rel=0.01)
    assert actual(v, "cl_overshoot") == pytest.approx(30.49, rel=0.01)
    assert actual(v, "cl_settle") == pytest.approx(0.774, rel=0.01)


def test_literal_parameter_caught_by_c2(results):
    v = results["literal_J"]
    assert not v["c2"]["passed"] and "Tham số J" in str(v["c2"]["errors"])
    assert "0.05" in str(v["c2"]["warnings"])


def test_flipped_feedback_caught_by_c3(results):
    v = results["flipped_feedback"]
    assert v["c2"]["passed"], v["c2"]
    assert v["c3"]["passed"] is False


def test_open_port_caught_by_c2(results):
    assert "chưa nối" in str(results["open_port"]["c2"]["errors"])


def test_timeout_reported(results):
    assert "quá thời gian" in str(results["slow"]["c2"]["errors"])


def test_deliverables_run_elsewhere(tmp_path):
    """Gói nộp chép sang máy khác, đường dẫn có dấu cách, vẫn chạy lại ra đúng số."""
    run = prepare(tmp_path, "good")
    batch = [f"addpath({matlab_literal(ROOT / 'tests' / 'matlab')})",
             f"make_dc_motor({matlab_literal(run.run_dir / 'model')}, 'good')"]
    subprocess.run(["matlab", "-batch", "; ".join(batch)], check=True, timeout=120, capture_output=True,
                   stdin=subprocess.DEVNULL)
    first = verify(run)
    for name, data in (("brief", sd.BRIEF), ("candidates", sd.CANDIDATES), ("evaluation", sd.EVALUATION),
                       ("open_issues", {"missing": [], "conflicts": [], "bad_equations": []})):
        write(run, f"{name}.json", data)
    run.main_paper, run.outcome = "dcmotor", "reproduced"
    assert len(build(run)["figures"]) == 2
    away = tmp_path / "may khac"
    shutil.copytree(run.run_dir / "deliverables", away)
    subprocess.run(["matlab", "-batch", f"run({matlab_literal(away / 'run_all.m')})"], check=True, timeout=120,
                   capture_output=True, stdin=subprocess.DEVNULL)
    again = compare_run(sd.SPEC, away / "results_rerun")
    assert [c["actual"] for c in again["criteria"]] == [c["actual"] for c in first["c3"]["criteria"]]
