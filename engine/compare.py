"""Cổng C3: so kết quả mô phỏng với tiêu chí đã duyệt."""

import csv
from pathlib import Path

import numpy as np

from engine.metrics import compute

NEAR_ZERO = 1e-9


class SignalProblem(Exception):
    pass


def load_signal(path: Path, signal: str) -> tuple[np.ndarray, np.ndarray]:
    if not path.exists():
        raise SignalProblem(f"không có file {path.parent.name}/{path.name}")
    with path.open(encoding="utf-8", newline="") as f:
        rows = list(csv.reader(f))
    header = [h.strip() for h in rows[0]] if rows else []
    if signal not in header:
        raise SignalProblem(f"không có tín hiệu '{signal}'")
    if len(rows) < 3:
        raise SignalProblem("tín hiệu rỗng")
    column = header.index(signal)
    t = np.array([float(r[0]) for r in rows[1:]])
    y = np.array([float(r[column]) for r in rows[1:]])
    if not (np.isfinite(t).all() and np.isfinite(y).all()):
        raise SignalProblem("tín hiệu có NaN hoặc Inf, mô phỏng có thể đã phân kỳ")
    return t, y


def signal_files(spec: dict, results: Path, scenario: str, signal: str) -> list[Path]:
    """Mỗi tín hiệu một file, vì mỗi tín hiệu có thể có mốc thời gian riêng."""
    seeds = next(s for s in spec["scenarios"] if s["id"] == scenario)["seeds"]
    names = [f"{signal}.seed{seed}.csv" for seed in seeds] or [f"{signal}.csv"]
    return [Path(results) / scenario / name for name in names]


def _measure(spec, results, scenario, signal, metric) -> float:
    values = [compute(metric, *load_signal(p, signal)) for p in signal_files(spec, results, scenario, signal)]
    value = float(np.mean(values))
    if not np.isfinite(value):
        raise SignalProblem(f"không tính được chỉ số {metric}")
    return value


def _scalar(c, spec, results) -> dict:
    actual = _measure(spec, results, c["scenario"], c["signal"], c["metric"])
    expected = c["expected"]
    if abs(expected) < NEAR_ZERO:
        error, limit = abs(actual - expected), c["abs_tolerance"]
    else:
        error, limit = abs(actual - expected) / abs(expected), c["tolerance"]
    return {"expected": expected, "actual": actual, "error": error, "tolerance": limit, "passed": error <= limit}


def _curve(c, spec, results) -> dict:
    ref_t, ref_y = np.array(c["points"], float).T
    runs = []
    for path in signal_files(spec, results, c["scenario"], c["signal"]):
        t, y = load_signal(path, c["signal"])
        slack = 1e-6 * max(1.0, abs(t[-1]))
        if ref_t.min() < t[0] - slack or ref_t.max() > t[-1] + slack:
            raise SignalProblem(
                f"thời gian mô phỏng chỉ tới {t[-1]:g} s, điểm tham chiếu tới {ref_t.max():g} s")
        runs.append(np.interp(ref_t, t, y))
    span = np.ptp(ref_y)
    if span == 0:
        raise SignalProblem("các điểm tham chiếu bằng nhau, hãy dùng tiêu chí scalar")
    error = float(np.sqrt(np.mean((np.mean(runs, axis=0) - ref_y) ** 2)) / span)
    return {"expected": None, "actual": None, "error": error, "tolerance": c["tolerance"],
            "passed": error <= c["tolerance"]}


def _ordering(c, spec, results) -> dict:
    low, high = (_measure(spec, results, c[k]["scenario"], c[k]["signal"], c["metric"]) for k in ("lower", "higher"))
    return {"expected": "lower < higher", "actual": [low, high], "error": None, "tolerance": None,
            "passed": low < high}


_KINDS = {"scalar": _scalar, "curve": _curve, "ordering": _ordering}


def compare_run(spec: dict, results_dir: Path) -> dict:
    rows = []
    for c in spec["criteria"]:
        row = {"id": c["id"], "type": c["type"], "required": c["required"],
               "read_from_figure": c["read_from_figure"], "expected": c.get("expected"), "actual": None,
               "error": None, "tolerance": c.get("tolerance"), "passed": False, "reason": ""}
        try:
            row.update(_KINDS[c["type"]](c, spec, Path(results_dir)))
            if not row["passed"]:
                row["reason"] = "vượt ngưỡng sai số" if c["type"] != "ordering" else "sai thứ tự"
        except (SignalProblem, ValueError) as problem:
            row["reason"] = str(problem)
        rows.append(row)
    required = [r["passed"] for r in rows if r["required"]]
    return {"passed": bool(required) and all(required), "criteria": rows}
