"""Cổng C1, kiểm tra đặc tả, và cổng C2."""


def check_c2(report: dict) -> dict:
    """Mô hình có đúng đặc tả và chạy được không."""
    errors = [f"Lỗi biên dịch: {e}" for e in report["errors"]]
    if not report["compile_ok"] and not errors:
        errors.append("Mô hình không biên dịch được")
    errors += [f"Cổng vào chưa nối: {b}" for b in report["unconnected"]]
    errors += [f"Tham số {p} có trong đặc tả nhưng không khối nào dùng; có thể đã viết thẳng số vào khối"
               for p in report["unused_params"]]
    errors += [f"Tham số {p} bị giá trị trong model workspace che mất" for p in report["shadowed_params"]]
    for s in report["scenarios"]:
        if s["timed_out"]:
            errors.append(f"Kịch bản {s['id']} chạy quá thời gian cho phép")
        elif not s["ok"]:
            errors.append(f"Kịch bản {s['id']} lỗi: {s['error']}")
    warnings = [f"Số viết thẳng trong khối: {x}" for x in report["literals"]]
    return {"passed": not errors, "errors": errors, "warnings": warnings}
