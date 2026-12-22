import numpy as np
import pytest

from engine.metrics import compute


def test_second_order_metrics():
    t = np.linspace(0, 10, 20001)
    z, w = 0.5, 2.0
    wd = w * np.sqrt(1 - z * z)
    y = 1 - np.exp(-z * w * t) * (np.cos(wd * t) + z * w / wd * np.sin(wd * t))
    assert compute("overshoot_pct", t, y) == pytest.approx(16.30, abs=0.05)


def test_first_order_times():
    t = np.linspace(0, 20, 20001)
    y = 3 * (1 - np.exp(-t))
    assert compute("settling_time_2pct", t, y) == pytest.approx(np.log(50), abs=0.01)
    assert compute("rise_time_10_90", t, y) == pytest.approx(np.log(9), abs=0.01)
    assert compute("overshoot_pct", t, y) == 0


def test_negative_step_overshoot():
    t = np.linspace(0, 1, 5)
    assert compute("overshoot_pct", t, np.array([0, -1.2, -1, -1, -1])) == pytest.approx(20)


def test_rms_and_thd():
    t = np.linspace(0, 1, 100001)
    y = np.sin(2 * np.pi * 50 * t) + 0.1 * np.sin(2 * np.pi * 150 * t)
    assert compute("thd_pct", t, y) == pytest.approx(10.0, abs=0.2)
    assert compute("rms", t, y) == pytest.approx(np.sqrt(0.5 * 1.01), rel=1e-3)


def test_nonuniform_time_mean():
    t, y = np.array([0, 0.1, 0.2, 1.0]), np.array([0, 0, 1, 1.0])
    assert compute("mean", t, y) == pytest.approx(0.85)


def test_ripple_ignores_transient():
    t = np.linspace(0, 1, 10001)
    y = np.where(t < 0.5, 9.0, 5 + 0.1 * np.sin(2 * np.pi * 100 * t))
    assert compute("ripple_pp", t, y) == pytest.approx(0.2, rel=0.01)


def test_unknown_metric():
    with pytest.raises(ValueError):
        compute("khong_co", np.array([0, 1]), np.array([0, 1]))
