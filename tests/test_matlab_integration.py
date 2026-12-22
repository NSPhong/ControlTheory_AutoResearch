"""Cần MATLAB thật: uv run pytest -m matlab"""
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

import sample_data as sd
from engine.matlab_runner import matlab_literal, verify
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
