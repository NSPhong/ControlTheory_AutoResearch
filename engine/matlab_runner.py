"""Chạy mô phỏng chính thức bằng một MATLAB riêng, rồi chấm C2 và C3."""

import shutil
import subprocess
import time
from pathlib import Path

from engine.checks import check_c2
from engine.compare import compare_run
from engine.schemas import validate
from engine.state import RunState, read_json, sha256, write_json

GE_RUN_DIR = Path(__file__).parent / "matlab"
STARTUP_ALLOWANCE_S = 300
MODEL_SUFFIXES = {".slx", ".mdl", ".sldd", ".m", ".mat"}


class InfraError(Exception):
    """MATLAB không chạy được. Không phải lỗi của mô hình, không trừ lượt sửa."""

    def __init__(self, message: str, log_path: Path | None = None):
        super().__init__(message)
        self.log_path = log_path


def matlab_literal(text) -> str:
    return "'" + str(text).replace("\\", "/").replace("'", "''") + "'"


def find_matlab() -> str:
    found = shutil.which("matlab")
    if not found:
        raise InfraError("Không tìm thấy MATLAB trong PATH")
    return found


def model_hashes(model_dir: Path) -> dict[str, str]:
    """Mã băm mọi file có thể đổi kết quả mô phỏng. params.m bị bỏ qua vì lần chạy chính thức không đọc nó."""
    files = [p for p in Path(model_dir).rglob("*") if p.suffix.lower() in MODEL_SUFFIXES and p.name != "params.m"]
    return {p.relative_to(model_dir).as_posix(): sha256(p) for p in sorted(files)}


def _launch(args: list[str], timeout: float, log: Path) -> int:
    with log.open("wb") as out:
        process = subprocess.Popen(args, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        try:
            return process.wait(timeout)
        except subprocess.TimeoutExpired:
            # matlab.exe chỉ là trình khởi động; phải dừng cả tiến trình con của chính nó.
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
            raise


def verify(run: RunState) -> dict:
    matlab = find_matlab()
    spec_path = run.run_dir / "spec.json"
    spec = validate("spec", spec_path)
    model_dir = run.run_dir / "model"
    run.attempt += 1
    run.save()
    out = run.run_dir / "results" / str(run.attempt)
    out.mkdir(parents=True, exist_ok=True)
    log = out / "matlab.log"
    hashes = model_hashes(model_dir)
    spec_hash = sha256(spec_path)
    limit = sum(s["timeout_s"] * max(1, len(s["seeds"])) for s in spec["scenarios"]) + STARTUP_ALLOWANCE_S
    command = (f"addpath({matlab_literal(GE_RUN_DIR)}); ge_run({matlab_literal(spec_path.resolve())}, "
               f"{matlab_literal(model_dir.resolve())}, {matlab_literal(out.resolve())})")
    started = time.monotonic()
    try:
        code = _launch([matlab, "-batch", command], limit, log)
    except subprocess.TimeoutExpired:
        raise InfraError(f"MATLAB không kết thúc sau {limit:.0f} giây", log) from None
    except OSError as error:
        raise InfraError(f"Không mở được MATLAB: {error}", log) from None
    report_path = out / "ge_report.json"
    if not report_path.exists():
        raise InfraError(f"MATLAB dừng với mã {code} mà không có báo cáo", log)
    c2 = check_c2(read_json(report_path))
    c3 = compare_run(spec, out) if c2["passed"] else None
    result = {"attempt": run.attempt, "spec_sha256": spec_hash, "model_sha256": hashes, "c2": c2, "c3": c3,
              "passed": bool(c2["passed"] and c3 and c3["passed"]),
              "duration_s": round(time.monotonic() - started, 1)}
    write_json(out / "verification.json", result)
    return result
