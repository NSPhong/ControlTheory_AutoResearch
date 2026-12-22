from types import SimpleNamespace

import numpy as np
import pytest

from engine.compare import compare_run


def write_csv(path, t, **signals):
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = np.column_stack([t, *signals.values()])
    np.savetxt(path, rows, delimiter=",", header=",".join(["time", *signals]), comments="")


T = np.linspace(0, 10, 101)


@pytest.fixture
def case(tmp_path):
    def run(criteria, seeds=()):
        spec = {"criteria": criteria, "scenarios": [
            {"id": s, "outputs": ["y"], "seeds": list(seeds)} for s in ("a", "b")]}
        return compare_run(spec, tmp_path)

    def scalar(expected, actual=1.0, corrupt=None, seed_values=(), required=True, **extra):
        if seed_values:
            for seed, v in enumerate(seed_values):
                write_csv(tmp_path / "a" / f"signals_{seed}.csv", T, y=np.full_like(T, v))
        elif corrupt == "empty":
            (tmp_path / "a").mkdir(exist_ok=True)
            (tmp_path / "a" / "signals.csv").write_text("time,y\n")
        elif corrupt == "missing_signal":
            write_csv(tmp_path / "a" / "signals.csv", T, z=T)
        elif corrupt != "missing_file":
            y = np.full_like(T, actual)
            if corrupt in ("nan", "inf"):
                y[50] = float(corrupt)
            write_csv(tmp_path / "a" / "signals.csv", T, y=y)
        c = {"id": "c", "type": "scalar", "required": required, "read_from_figure": False,
             "scenario": "a", "signal": "y", "metric": "final", "expected": expected, "tolerance": 0.05, **extra}
        return SimpleNamespace(**run([c], range(len(seed_values)))["criteria"][0])

    def curve(points, sim_until=10, offset=0.0):
        t = np.linspace(0, sim_until, 101)
        write_csv(tmp_path / "a" / "signals.csv", t, y=t / 10 + offset)
        c = {"id": "c", "type": "curve", "required": True, "read_from_figure": True, "scenario": "a",
             "signal": "y", "points": points, "tolerance": 0.10}
        return SimpleNamespace(**run([c])["criteria"][0])

    return SimpleNamespace(run=run, scalar=scalar, curve=curve, dir=tmp_path)


@pytest.mark.parametrize("actual,ok", [(104, True), (96, True), (106, False)])
def test_scalar(case, actual, ok):
    assert case.scalar(expected=100, actual=actual).passed is ok


def test_scalar_near_zero_uses_absolute(case):
    assert case.scalar(expected=0, actual=0.001, abs_tolerance=0.01).passed
    assert not case.scalar(expected=0, actual=0.1, abs_tolerance=0.01).passed


@pytest.mark.parametrize("bad", ["nan", "inf", "empty", "missing_file", "missing_signal"])
def test_bad_data_fails_with_reason(case, bad):
    r = case.scalar(expected=1, corrupt=bad)
    assert r.passed is False and r.reason


def test_curve(case):
    points = [[0, 0], [5, 0.5], [10, 1]]
    assert case.curve(points).passed
    assert not case.curve(points, offset=0.2).passed


def test_curve_beyond_simulated_time_fails(case):
    r = case.curve(points=[[0, 0], [20, 1]], sim_until=10)
    assert r.passed is False and "thời gian" in r.reason


@pytest.mark.parametrize("a,b,ok", [(1, 2, True), (2, 1, False), (1, 1, False)])
def test_ordering(case, a, b, ok):
    for name, v in (("a", a), ("b", b)):
        write_csv(case.dir / name / "signals.csv", T, y=np.full_like(T, v))
    c = {"id": "c", "type": "ordering", "required": True, "read_from_figure": False, "metric": "final",
         "lower": {"scenario": "a", "signal": "y"}, "higher": {"scenario": "b", "signal": "y"}}
    assert case.run([c])["passed"] is ok


def test_no_required_criteria_is_not_a_pass(case):
    assert case.run([])["passed"] is False


def test_optional_failure_does_not_block(case):
    write_csv(case.dir / "a" / "signals.csv", T, y=np.ones_like(T))
    base = {"type": "scalar", "read_from_figure": False, "scenario": "a", "signal": "y",
            "metric": "final", "tolerance": 0.05}
    good = {**base, "id": "g", "required": True, "expected": 1}
    bad = {**base, "id": "b", "required": False, "expected": 9}
    assert case.run([good, bad])["passed"] is True
    assert case.run([{**good, "required": False}])["passed"] is False


def test_seeds_are_averaged(case):
    assert case.scalar(expected=2, seed_values=[1, 3]).passed
