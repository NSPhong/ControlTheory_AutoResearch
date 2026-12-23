"""Cần MATLAB thật: uv run pytest -m matlab"""
import subprocess
from concurrent.futures import ThreadPoolExecutor

import pytest

from engine.matlab_runner import matlab_literal, verify
from helpers import ROOT, make_run, write

pytestmark = pytest.mark.matlab


def spec(params, scenarios, criteria):
    src = {"type": "assumption", "reason": "test"}
    return {
        "domain": "control", "main_paper": "p", "targets": [{"id": "t", "description": "x", "page": 1}],
        "model_forms": ["equations"], "equations": [],
        "parameters": [{"symbol": k, "matlab_name": k, "value": v, "unit": "", "alternatives": [], "source": src}
                       for k, v in params.items()],
        "scenarios": [{"id": m, "model": m, "stop_time": 10, "timeout_s": 60, "overrides": {}, "outputs": o, "seeds": []}
                      for m, o in scenarios.items()],
        "criteria": [{"id": f"{sc}_{sig}_{met}", "target": "t", "type": "scalar", "required": True,
                      "read_from_figure": False, "scenario": sc, "signal": sig, "metric": met, "expected": e,
                      "tolerance": 0.001} for sc, sig, met, e in criteria]}


CASES = {
    "good": spec({"A": [[0, 1], [0, 0]], "B": [[0], [1]], "C": [1, 0], "Vref": 1.5, "Ts": 1, "K": 3},
                 {"edge_ok": ["ref", "y", "held"], "edge_goodmask": ["y"]},
                 [("edge_ok", "ref", "final", 1.5), ("edge_ok", "y", "final", 75), ("edge_ok", "held", "mean", 4.5),
                  ("edge_ok", "held", "final", 10), ("edge_goodmask", "y", "final", 9)]),
    "bad": spec({"K": 2}, {"edge_mask": ["y"], "edge_stop": ["y"]}, [("edge_mask", "y", "final", 4)]),
}


@pytest.fixture(scope="module")
def results(tmp_path_factory):
    root = tmp_path_factory.mktemp("edge")
    runs = {}
    for name, data in CASES.items():
        runs[name] = make_run(root / name, "N5")
        write(runs[name], "spec.json", data)
        (runs[name].run_dir / "model").mkdir()
    calls = "; ".join(f"make_edge_cases({matlab_literal(r.run_dir / 'model')})" for r in runs.values())
    done = subprocess.run(["matlab", "-batch", f"addpath({matlab_literal(ROOT / 'tests' / 'matlab')}); {calls}"],
                          timeout=180, capture_output=True, stdin=subprocess.DEVNULL)
    assert done.returncode == 0, done.stdout.decode("utf-8", "replace")
    with ThreadPoolExecutor(2) as pool:
        return dict(zip(runs, pool.map(verify, runs.values())))


def test_columns_constants_and_discrete_signals(results):
    v = results["good"]
    assert v["passed"], v


def test_mask_that_hides_a_spec_value(results):
    errors = str(results["bad"]["c2"]["errors"])
    assert "Tham số K (mask" in errors
    assert "edge_mask/Sub/S" in errors


def test_early_stop(results):
    assert "edge_stop dừng trước" in str(results["bad"]["c2"]["errors"])
