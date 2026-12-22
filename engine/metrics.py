"""Chỉ số tính từ một tín hiệu. Bước thời gian có thể không đều."""

import numpy as np


def _step(y):
    return y[-1] - y[0]


def _tail(t, y, share):
    keep = t >= t[-1] - share * (t[-1] - t[0])
    return t[keep], y[keep]


def _mean(t, y):
    return np.trapezoid(y, t) / (t[-1] - t[0])


def _overshoot(t, y):
    step = _step(y)
    return max(0.0, np.max((y - y[-1]) * np.sign(step)) / abs(step) * 100)


def _settling(t, y):
    outside = np.flatnonzero(np.abs(y - y[-1]) > 0.02 * abs(_step(y)))
    return t[min(outside[-1] + 1, len(t) - 1)] - t[0] if outside.size else 0.0


def _rise(t, y):
    progress = (y - y[0]) / _step(y)

    def crossing(level):
        i = int(np.argmax(progress >= level))
        return np.interp(level, progress[i - 1:i + 1], t[i - 1:i + 1])
    return crossing(0.9) - crossing(0.1)


def _ripple(t, y):
    return np.ptp(_tail(t, y, 0.2)[1])


def _thd(t, y):
    t, y = _tail(t, y, 0.5)
    n = 1 << 16
    grid = np.linspace(t[0], t[-1], n, endpoint=False)
    wave = np.interp(grid, t, y)
    spectrum = np.abs(np.fft.rfft((wave - wave.mean()) * np.hanning(n)))
    k = int(np.argmax(spectrum[1:-1])) + 1
    a, b, c = np.log(spectrum[k - 1:k + 2] + 1e-300)
    freq = (k + 0.5 * (a - c) / (a - 2 * b + c)) / (t[-1] - t[0])
    cycles = int((t[-1] - t[0]) * freq + 1e-6)
    if cycles < 1:
        return np.nan
    points = cycles * 256
    window = t[-1] - cycles / freq + np.arange(points) * (cycles / freq / points)
    lines = np.abs(np.fft.rfft(np.interp(window, t, y)))[cycles:cycles * 50 + 1:cycles]
    return np.sqrt(np.sum(lines[1:] ** 2)) / lines[0] * 100


_METRICS = {
    "final": lambda t, y: y[-1],
    "steady_mean": lambda t, y: _mean(*_tail(t, y, 0.1)),
    "overshoot_pct": _overshoot,
    "settling_time_2pct": _settling,
    "rise_time_10_90": _rise,
    "mean": _mean,
    "rms": lambda t, y: np.sqrt(_mean(t, y ** 2)),
    "min": lambda t, y: np.min(y),
    "max": lambda t, y: np.max(y),
    "ripple_pp": _ripple,
    "thd_pct": _thd,
}


def compute(name: str, t: np.ndarray, y: np.ndarray) -> float:
    if name not in _METRICS:
        raise ValueError(f"Không có chỉ số '{name}'")
    with np.errstate(all="ignore"):
        return float(_METRICS[name](np.asarray(t, float), np.asarray(y, float)))
